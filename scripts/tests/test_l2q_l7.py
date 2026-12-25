"""Unit tests of the L7 driver (``run_l2q_l7.py``): its gates and the key-state encoding."""

from __future__ import annotations

import doctest
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import l2q_cluster as h  # noqa: E402
import run_l2q_l7 as l7  # noqa: E402


def provision(n, limit, warn=False, exit=0):
    out = f"node: n{n}\nattempts: 1\nmembers: {n}\nlimit: {limit}\n"
    if warn:
        out += f"warning: {n} of the {limit} nodes that --max-txn-ops=128 allows\n"
    return {"args": ["provision", f"n{n}"], "exit": exit, "stdout": out, "stderr": ""}


def runs(limit, warn_from):
    return [provision(n, limit, n >= warn_from) for n in range(1, limit + 1)]


class Limits(unittest.TestCase):
    def test_plan_values_are_eighty_percent(self):
        for ops, (limit, warn_from) in l7.LIMITS.items():
            self.assertEqual(l7.first_warning(limit), warn_from, ops)
            self.assertEqual(limit, (ops - 4) // 3, ops)   # the guide's formula from 16 up


class ProvisionGate(unittest.TestCase):
    def test_pass(self):
        g = l7.provision_gate(runs(41, 33), 41, 33)
        self.assertEqual(g["verdict"], "PASS", g)
        self.assertEqual(g["warnings_from"], 33)

    def test_warning_early_or_missing(self):
        r = runs(41, 33)
        r[31] = provision(32, 41, warn=True)
        self.assertIn("n32: warning early", l7.provision_gate(r, 41, 33)["problems"])
        r = runs(41, 33)
        r[40] = provision(41, 41, warn=False)
        self.assertIn("n41: warning missing", l7.provision_gate(r, 41, 33)["problems"])

    def test_wrong_limit_members_exit_or_count(self):
        r = runs(41, 33)
        r[0] = provision(1, 40)
        self.assertEqual(l7.provision_gate(r, 41, 33)["verdict"], "FAIL")
        r = runs(41, 33)
        r[5] = provision(6, 41, exit=1)
        self.assertIn("n6: exit 1", l7.provision_gate(r, 41, 33)["problems"])
        self.assertIn("40 provisions, not 41", l7.provision_gate(runs(41, 33)[:40], 41, 33)["problems"])


class RefusedGate(unittest.TestCase):
    LOG = ("Error: this node's signing key abc (KNOTREL_CLUSTER_SIGNING_KEY_FILE) is retired: "
           "the operator registers it as active at admin/keys/n3/abc")
    FRAGMENTS = ["abc", "KNOTREL_CLUSTER_SIGNING_KEY_FILE", "retired", "admin/keys/n3/abc"]

    def test_pass(self):
        self.assertEqual(l7.refused_gate(1, self.LOG, self.FRAGMENTS)["verdict"], "PASS")

    def test_still_running_or_clean_exit_fails(self):
        self.assertEqual(l7.refused_gate(None, self.LOG, self.FRAGMENTS)["verdict"], "FAIL")
        self.assertEqual(l7.refused_gate(0, self.LOG, self.FRAGMENTS)["verdict"], "FAIL")

    def test_missing_fragment_fails(self):
        g = l7.refused_gate(1, self.LOG.replace("retired", "revoked"), self.FRAGMENTS)
        self.assertEqual(g["missing"], ["retired"])


class KeyState(unittest.TestCase):
    RECORD = json.dumps({"v": 1, "kind": "key", "alg": "ed25519", "public_key": "AA==",
                         "state": "active"}).encode()

    def test_only_the_state_changes(self):
        out = json.loads(l7.with_state(self.RECORD, "revoked"))
        self.assertEqual(out, {**json.loads(self.RECORD), "state": "revoked"})

    def test_refuses_another_record(self):
        with self.assertRaises(h.InfrastructureFailure):
            l7.with_state(b'{"kind":"members","nodes":[]}', "retired")
        with self.assertRaises(h.InfrastructureFailure):
            l7.with_state(b'{"kind":"key","state":"lost"}', "retired")


class CommandLine(unittest.TestCase):
    def test_out_must_be_empty(self):
        import os, tempfile
        from unittest import mock
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(
                os.environ, {"LIFECYCLE_QUALIFICATION_ROOTS": tmp}):
            binary = Path(tmp) / "knotrel-server"
            binary.write_text("#!/bin/sh\n")
            binary.chmod(0o755)
            out = Path(tmp) / "out"
            out.mkdir()
            (out / "x").write_text("1")
            with self.assertRaises(SystemExit):
                l7.parse(["--server-bin", str(binary), "--knotrel-dir", tmp, "--out", str(out)])


def load_tests(loader, tests, ignore):
    tests.addTests(doctest.DocTestSuite(l7))
    return tests


if __name__ == "__main__":
    unittest.main()
