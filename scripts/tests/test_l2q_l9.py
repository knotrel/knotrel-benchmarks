"""Unit tests of the L9 host checks (``run_l2q_l9.py``)."""

from __future__ import annotations

import doctest
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import run_l2q_l9 as l9  # noqa: E402

VM = "Mach Virtual Memory Statistics: (page size of 16384 bytes)\nPages free: 1.\nSwapins: 5.\nSwapouts: {}.\n"


def snap(swapouts, processes=(), foreign=(), free=10):
    return {"vm_stat": l9.parse_vm_stat(VM.format(swapouts)), "campaign_processes": list(processes),
            "foreign_containers": list(foreign), "disk": {"/": {"free": free, "total": 99}}}


class VmStat(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(l9.parse_vm_stat(VM.format(7)), {"page_size": 16384, "swapins": 5, "swapouts": 7})

    def test_missing_counters_raise(self):
        with self.assertRaises(ValueError):
            l9.parse_vm_stat("Swapouts: 1.\n")
        with self.assertRaises(ValueError):
            l9.parse_vm_stat("(page size of 4096 bytes)\nSwapins: 1.\n")


class Processes(unittest.TestCase):
    PS = ("  10 /usr/bin/zsh zsh\n"
          "  11 /x/target/release/knotrel-server knotrel-server\n"
          "  12 /usr/bin/python3 python3 scripts/run_l2q_l4.py --seed 1\n"
          "  13 /usr/bin/python3 python3 scripts/run_l2q_l9.py after --out x\n"
          "  14 cargo cargo build\n"
          "  15 /usr/local/bin/etcdctl etcdctl get\n"
          "header line\n")

    def test_campaign_processes_and_exclusions(self):
        got = [p["pid"] for p in l9.campaign_processes(self.PS, exclude=[13])]
        self.assertEqual(got, [11, 12, 14])

    def test_own_process_is_listed_when_not_excluded(self):
        self.assertIn(13, [p["pid"] for p in l9.campaign_processes(self.PS, exclude=[])])

    def test_ps_rows(self):
        rows = l9.ps_rows(self.PS)
        self.assertEqual(rows[12]["args"], "python3 scripts/run_l2q_l4.py --seed 1")
        self.assertNotIn("header", str(rows))

    def test_snapshot_lists_excluded_processes(self):
        ps = "  1 launchd launchd\n 500 /bin/zsh zsh w.sh\n 501 cargo cargo build\n 502 cargo cargo test\n"
        def fake(argv):
            if argv[0] == "ps" and argv[1] == "-axo":
                return ps
            if argv[0] == "vm_stat":
                return VM.format(1)
            return ""
        with mock.patch.object(l9, "run", side_effect=fake), \
                mock.patch.object(l9, "own_ancestry", return_value=[500]), \
                tempfile.TemporaryDirectory() as tmp:
            snap = l9.snapshot(Path(tmp), [], [501])
        self.assertEqual([p["pid"] for p in snap["campaign_processes"]], [502])
        self.assertEqual([p["pid"] for p in snap["excluded_processes"]], [500, 501])

    def test_foreign_containers(self):
        self.assertEqual(l9.foreign_containers(["knotrel-l2q-f8-1-e1", "other", ""], ["knotrel-l2q-"]),
                         ["other"])
        self.assertEqual(l9.foreign_containers(["a"], []), ["a"])


class Judge(unittest.TestCase):
    def test_conforming(self):
        v = l9.judge(snap(100), snap(100 + 6103))     # 6103 pages of 16 KiB = 99.99 MB
        self.assertTrue(v["conforming"], v)
        self.assertEqual(v["swapout_bytes"], 6103 * 16384)

    def test_swap_above_100_mb(self):
        v = l9.judge(snap(100), snap(100 + 6104))     # 100.01 MB
        self.assertFalse(v["conforming"])
        self.assertIn("swap-outs grew", v["reasons"][0])

    def test_processes_or_containers_before_or_after(self):
        self.assertFalse(l9.judge(snap(0, processes=[{"pid": 1}]), snap(0))["conforming"])
        v = l9.judge(snap(0), snap(0, foreign=["x"]))
        self.assertFalse(v["conforming"])
        self.assertIn("foreign container(s) after: x", v["reasons"])


def load_tests(loader, tests, ignore):
    tests.addTests(doctest.DocTestSuite(l9))
    return tests


if __name__ == "__main__":
    unittest.main()
