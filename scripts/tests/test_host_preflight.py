"""Tests of the shared window tools of knotrel-benchmarks#110: the host preflight
(scripts/host_preflight.py), the memory sampler with the stop rule
(scripts/monitor_window_memory.py), the A15 conformity (scripts/window_conformity.py) and their
shared readings (scripts/host_memory.py). Every command is replaced by canned output, so the tests
run on any system."""

from __future__ import annotations

import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SCRIPTS))
os.environ["LIFECYCLE_QUALIFICATION_ROOTS"] = os.pathsep.join(
    filter(None, [os.environ.get("LIFECYCLE_QUALIFICATION_ROOTS"), tempfile.gettempdir()]))
import host_memory as hm  # noqa: E402
import host_preflight as hp  # noqa: E402
import monitor_window_memory as mw  # noqa: E402
import window_conformity as wc  # noqa: E402

VM_STAT = ("Mach Virtual Memory Statistics: (page size of 16384 bytes)\nPages free:   97271.\n"
           "Swapins:  {si}.\nSwapouts:  {so}.\nPages occupied by compressor:   117360.\n")
PS_IDLE = ("  PID  PPID     ELAPSED COMMAND\n    1     0    01:00:00 /sbin/launchd\n"
           "  500     1       10:00 /Applications/Editor.app/Contents/MacOS/Editor\n")
TOP = ("PID COMMAND MEM\n1220 Browser Helper (R 1351M\n405 WindowServer 1.5G\n77 Editor 250M\n")


def host(**over):
    """Canned outputs of a ready host; ``over`` replaces some of them."""
    outputs = {
        "pmset -g batt": "Now drawing from 'AC Power'\n -InternalBattery-0 100%\n",
        "df -Pk": "Filesystem 1024-blocks Used Available Capacity Mounted on\n/dev/disk3s5 239 1 52428800 50% /\n",
        "ps -axo": PS_IDLE,
        "sysctl vm.swapusage": "vm.swapusage: total = 0.00M  used = 0.00M  free = 0.00M  (encrypted)\n",
        "sysctl -n vm.loadavg": "{ 1.20 1.50 1.80 }\n",
        "pmset -g sysload": "System Load:\n  thermal level = Great\n",
        "memory_pressure -Q": "System-wide memory free percentage: 72%\n",
        "top -l": TOP,
        "vm_stat": VM_STAT.format(si=12, so=0),
        "ps -A": "  10 20480 /x/knotrel-server\n 12 2048 /S/com.apple.Virtualization.VirtualMachine\n",
    }
    outputs.update(over)

    def run(argv):
        line = " ".join(argv)
        for key, value in outputs.items():
            if line.startswith(key):
                return value() if callable(value) else value
        return ""
    return run


class Clock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


def preflight(tmp, run, extra=()):
    clock = Clock()
    pf = hp.Preflight(hp.parse_args([str(tmp), "--disk-path", str(tmp), *extra]), run=run, clock=clock,
                      sleep=clock.sleep)
    with redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()):
        rc = hp.main([str(tmp), "--disk-path", str(tmp), *extra], preflight=pf)
    record = json.loads((tmp / "preflight.json").read_text())
    return rc, record, {c["name"]: c for c in record["checks"]}, out.getvalue()


class ReadingsTest(unittest.TestCase):
    def test_parsers(self):
        self.assertEqual(hm.parse_vm_stat(VM_STAT.format(si=3, so=4)),
                         {"free": 97271, "swapins": 3, "swapouts": 4, "compressor_pages": 117360, "page_bytes": 16384})
        self.assertEqual(hm.parse_swap_used("vm.swapusage: total = 5120.00M  used = 3911.75M  free = 1208.25M"), 3911.75)
        self.assertEqual(hm.parse_memory_free("System-wide memory free percentage: 57%"), 57)
        self.assertEqual(hm.parse_load_1m("{ 2.75 1.00 0.50 }"), 2.75)
        self.assertIsNone(hm.parse_load_1m(""))
        self.assertEqual(hm.parse_thermal_level("  thermal level = OK\n"), "OK")
        self.assertTrue(hm.on_ac_power("Now drawing from 'AC Power'\n"))
        self.assertFalse(hm.on_ac_power("Now drawing from 'Battery Power'\n"))
        self.assertFalse(hm.on_ac_power(""))
        self.assertEqual(hm.parse_top(TOP)[1], {"pid": 405, "command": "WindowServer", "footprint_mib": 1536.0})
        roles = hm.parse_rss("  10 20480 /x/knotrel-server\n 11 1024 /x/knotrel-server\n 13 99 /bin/zsh\n",
                             {"knotrel-server": "server"})
        self.assertEqual(roles, {"server": {"rss_mib": 21.0, "pids": [10, 11]}})
        self.assertEqual(hm.parse_meminfo("MemTotal:  8192 kB\nCached:  1024 kB\n"),
                         {"memtotal_mib": 8.0, "cached_mib": 1.0})

    def test_stop_rule_and_stop_reason(self):
        self.assertFalse(hm.swapped_out_since({"swapouts": 10}, {"swapouts": 10}))
        self.assertTrue(hm.swapped_out_since({"swapouts": 10}, {"swapouts": 11}))
        self.assertFalse(hm.swapped_out_since({}, {"swapouts": 11}))
        tmp = Path(tempfile.mkdtemp())
        stop = tmp / "STOP.json"
        env = {hm.STOP_FILE_ENV: str(stop)}
        self.assertIsNone(hm.stop_reason(env))
        self.assertIsNone(hm.stop_reason({}))
        stop.write_text('{"swapouts_now": 2}')
        self.assertEqual(hm.stop_reason(env), {"swapouts_now": 2})
        stop.write_text("not json")
        self.assertEqual(hm.stop_reason(env), {"text": "not json"})

    def test_conformity(self):
        swap = "vm.swapusage: total = 1024.00M  used = {u}M  free = 0.00M\n"
        before = VM_STAT.format(si=10, so=5) + swap.format(u="100.00")
        clean = hm.conformity(before, VM_STAT.format(si=12, so=5) + swap.format(u="100.00"))
        self.assertFalse(clean["nonconforming"])
        self.assertEqual(clean["delta"], {"Swapins": 2, "Swapouts": 0})
        self.assertEqual(clean["swapin_bytes"], 2 * 16384)
        self.assertTrue(hm.conformity(before, VM_STAT.format(si=10, so=6) + swap.format(u="100.00"))["nonconforming"])
        self.assertTrue(hm.conformity(before, VM_STAT.format(si=10, so=5) + swap.format(u="100.50"))["nonconforming"])
        with self.assertRaises(ValueError):
            hm.conformity("", before)
        with self.assertRaises(ValueError):
            hm.conformity(VM_STAT.format(si=1, so=1), VM_STAT.format(si=1, so=1))


class PreflightTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def test_ready_host_passes_and_reports_the_checklist(self):
        rc, record, checks, out = preflight(self.tmp, host())
        self.assertEqual(rc, 0)
        self.assertTrue(record["ready"])
        self.assertEqual(set(checks), {"ac_power", "disk_free_gb", "other_processes", "docker_stopped",
                                       "swap_used_mb", "load_1m", "thermal_level", "memory_free_percent"})
        self.assertTrue(all(c["ok"] for c in checks.values()))
        self.assertEqual(checks["disk_free_gb"]["value"], 50.0)
        self.assertEqual([r["command"] for r in record["heavy_applications"]], ["Browser Helper (R"])
        self.assertEqual(record["docker_disk_image_gb"], hp.NOT_READ)
        self.assertEqual(record["docker_memory"], hp.NOT_READ + "; Docker Desktop is not running")
        self.assertIn("Docker Desktop virtual machine memory setting: not read", out)
        self.assertIn("Browser Helper (R (pid 1220): 1351 MiB", out)
        self.assertFalse((self.tmp / "PREFLIGHT-FAILED.txt").exists())

    def test_docker_memory_setting(self):
        self.assertEqual(hp.docker_memory("8217473024\n"), "7836 MiB")
        self.assertEqual(hp.docker_memory(""), "unknown")
        self.assertEqual(hp.docker_memory("Cannot connect"), "unknown")

    def test_never_reads_other_apps_containers(self):
        # Reading Docker Desktop's app containers raises a macOS privacy prompt; the preflight
        # must not name them, and must take the memory from `docker info` when Docker runs.
        src = Path(hp.__file__).read_text()
        self.assertNotIn("Library/Containers", src)
        self.assertNotIn("Group Containers", src)
        ps = PS_IDLE + "  900     1       10:00 /Applications/Docker.app/Contents/MacOS/com.docker.backend\n"
        rc, record, _, _ = preflight(self.tmp, host(**{"ps -axo": ps, "docker info": "4294967296\n"}),
                                     extra=("--allow-docker",))
        self.assertEqual(record["docker_memory"], "4096 MiB")
        self.assertEqual(record["docker_disk_image_gb"], hp.NOT_READ)

    def test_benchmark_binary_matches_only_as_the_executable(self):
        # An agent session whose arguments name the repository directory is not a benchmark run
        # (S1 night of 2026-12-20: every window refused by its own coordinating session).
        session = ("/Applications/Claude.app/Contents/MacOS/claude --config-root "
                   "/Users/x/knotrel/knotrel-benchmarks --settings {}")
        ps = PS_IDLE + f" 3692   636 11:02:51 {session}\n"
        self.assertEqual(hp.matching(ps, hp.PROCESS_PATTERN), [])
        for cmd in ("/Users/x/knotrel-benchmarks/target/release/knotrel-benchmarks run --profile p",
                    "knotrel-benchmarks", "./knotrel-benchmarks bench"):
            self.assertEqual(len(hp.matching(PS_IDLE + f"  800     1       00:10 {cmd}\n", hp.PROCESS_PATTERN)), 1, cmd)

    def test_immediate_failures_are_all_reported_and_nothing_waits(self):
        ps = PS_IDLE + ("  700     1       00:10 /Users/x/.cargo/bin/cargo build --release\n"
                        "  701     1       05:00 /Applications/Docker.app/Contents/MacOS/com.docker.backend\n")
        rc, record, checks, _ = preflight(self.tmp, host(**{
            "pmset -g batt": "Now drawing from 'Battery Power'\n",
            "df -Pk": "Filesystem 1024-blocks Used Available Capacity Mounted on\n/dev/x 1 1 1048576 99% /\n",
            "ps -axo": ps, "sysctl vm.swapusage": "vm.swapusage: total = 2048.00M  used = 827.25M  free = 1.00M\n"}))
        self.assertEqual(rc, 3)
        self.assertFalse(record["ready"])
        self.assertEqual({n for n, c in checks.items() if not c["ok"]},
                         {"ac_power", "disk_free_gb", "other_processes", "docker_stopped", "swap_used_mb"})
        self.assertNotIn("load_1m", checks)
        self.assertEqual(len(checks["other_processes"]["value"]), 1)
        self.assertIn("reboot", (self.tmp / "PREFLIGHT-FAILED.txt").read_text())

    def test_allowances(self):
        ps = PS_IDLE + "  701     1       05:00 /Applications/Docker.app/Contents/MacOS/com.docker.backend\n"
        swap = "vm.swapusage: total = 1024.00M  used = 200.00M  free = 1.00M\n"
        rc, _, checks, _ = preflight(self.tmp, host(**{"ps -axo": ps, "sysctl vm.swapusage": swap}),
                                     ["--allow-docker", "--max-swap-mb", "256"])
        self.assertEqual(rc, 0)
        self.assertTrue(checks["docker_stopped"]["ok"])

    def test_waits_until_memory_frees_up(self):
        readings = iter(["System-wide memory free percentage: 41%\n"] * 3 + ["System-wide memory free percentage: 63%\n"])
        rc, _, checks, _ = preflight(self.tmp, host(**{"memory_pressure -Q": lambda: next(readings)}))
        self.assertEqual(rc, 0)
        self.assertEqual(checks["memory_free_percent"]["value"], 63)
        self.assertEqual(checks["memory_free_percent"]["waited_s"], 45)

    def test_a_wait_fails_at_its_bound(self):
        rc, _, checks, _ = preflight(self.tmp, host(**{"pmset -g sysload": "  thermal level = Heavy\n"}),
                                     ["--wait-thermal-s", "60"])
        self.assertEqual(rc, 3)
        self.assertFalse(checks["thermal_level"]["ok"])
        self.assertEqual(checks["thermal_level"]["waited_s"], 60)
        self.assertNotIn("memory_free_percent", checks)

    def test_checklist_only_never_fails_or_waits(self):
        rc, record, checks, out = preflight(self.tmp, host(**{"pmset -g batt": "Now drawing from 'Battery Power'\n"}),
                                            ["--checklist-only"])
        self.assertEqual(rc, 0)
        self.assertTrue(record["checklist_only"])
        self.assertFalse(checks["ac_power"]["ok"])
        self.assertNotIn("load_1m", checks)
        self.assertIn("[FAIL] ac_power", out)

    def test_matching_skips_itself_and_searches(self):
        ps = ("  PID  PPID ELAPSED COMMAND\n  9 1 00:01 grep -E knotrel-server\n"
              " 10 1 00:01 python3 host_preflight.py out --process-pattern knotrel-server\n"
              " 11 1 00:01 /x/knotrel-server --port 8080\n")
        self.assertEqual(hp.matching(ps, "knotrel-server"), ["11 1 00:01 /x/knotrel-server --port 8080"])
        self.assertEqual(hp.matching(ps, "knotrel-server", exclude=11), [])
        self.assertIsNone(hp.free_disk_gb("only a header\n"))
        self.assertIsNone(hp.free_disk_gb("h\n/dev/x 1 2 nope\n"))


class MonitorTest(unittest.TestCase):
    def test_samples_and_writes_the_stop_file_once(self):
        tmp = Path(tempfile.mkdtemp())
        counts = iter([5, 5, 6, 7])
        run = host(**{"vm_stat": lambda: VM_STAT.format(si=1, so=next(counts)),
                      "docker exec": "MemTotal:  8192 kB\nCached:  4096 kB\n"})
        stop = tmp / "STOP-NONCONFORMING.json"
        mw.main([str(tmp), "--stop-file", str(stop), "--docker-container", "pg", "--interval", "0",
                 "--watch", "postgres=postgres"], run=run, samples=3)
        lines = [json.loads(line) for line in (tmp / "memory.jsonl").read_text().splitlines()]
        self.assertEqual(len(lines), 3)
        self.assertEqual(lines[0]["processes"]["knotrel_server"]["rss_mib"], 20.0)
        self.assertEqual(lines[0]["docker_vm_meminfo"]["cached_mib"], 4.0)
        self.assertEqual([bool(r.get("stop_written")) for r in lines], [False, True, False])
        record = json.loads(stop.read_text())
        self.assertEqual((record["swapouts_start"], record["swapouts_now"]), (5, 6))

    def test_without_stop_file_or_container(self):
        tmp = Path(tempfile.mkdtemp())
        counts = iter([5, 9])
        mw.main([str(tmp), "--interval", "0"], run=host(**{"vm_stat": lambda: VM_STAT.format(si=1, so=next(counts))}),
                samples=1)
        line = json.loads((tmp / "memory.jsonl").read_text())
        self.assertNotIn("docker_vm_meminfo", line)
        self.assertNotIn("stop_written", line)
        with self.assertRaises(SystemExit):
            mw.parse_watch(["no-role"])


class ConformityCommandTest(unittest.TestCase):
    def test_evaluate_exit_codes(self):
        tmp = Path(tempfile.mkdtemp())
        swap = "vm.swapusage: total = 0.00M  used = 0.00M  free = 0.00M\n"
        (tmp / "host-before.txt").write_text(VM_STAT.format(si=1, so=0) + swap)
        (tmp / "host-after.txt").write_text(VM_STAT.format(si=200, so=0) + swap)
        with redirect_stdout(io.StringIO()):
            self.assertEqual(wc.main(["evaluate", str(tmp), "--start", "0", "--end", "60", "--max-s", "120",
                                      "--runner-exit", "0"]), 0)
            record = json.loads((tmp / "swap-activity.json").read_text())
            self.assertTrue(record["swapins_over_1mb"])
            self.assertEqual(wc.main(["evaluate", str(tmp), "--start", "0", "--end", "200", "--max-s", "120",
                                      "--runner-exit", "0"]), 7)
            (tmp / "host-after.txt").write_text(VM_STAT.format(si=1, so=3) + swap)
            self.assertEqual(wc.main(["evaluate", str(tmp), "--start", "0", "--end", "60", "--max-s", "120",
                                      "--runner-exit", "0"]), 5)


if __name__ == "__main__":
    unittest.main()
