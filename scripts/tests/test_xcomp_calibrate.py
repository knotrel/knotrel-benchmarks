"""Tests of the S0 calibration helpers (``scripts/xcomp_calibrate.py``)."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import xcomp_calibrate as xc  # noqa: E402


def summary(per_second, outcomes, offered):
    return {"classes": {"Q+s": {"per_second": per_second}}, "outcomes": {"Q+s": outcomes}, "offered": offered,
            "throughput_ok_per_s": 100.0, "lateness_us": {"p99": 50}}


class AssessTests(unittest.TestCase):
    def test_steady_step_holds(self):
        per = [[s, [[200, 90], [400, 10]]] for s in range(10)]
        a = xc.assess(summary(per, {"ok": 1000}, 1000), {"stages": {"M1": {"client_limited": False}}})
        self.assertTrue(a["holds"], a["reasons"])
        self.assertEqual(a["median_first3_us"], 200)

    def test_growing_queue_fails(self):
        per = [[s, [[200 + s * 20_000, 100]]] for s in range(10)]
        a = xc.assess(summary(per, {"ok": 1000}, 1000), None)
        self.assertFalse(a["holds"])
        self.assertIn("queue grows", a["reasons"][0])

    def test_failures_and_client_limit_fail(self):
        per = [[s, [[200, 100]]] for s in range(10)]
        a = xc.assess(summary(per, {"ok": 980, "timeout": 5, "not_sent": 15}, 1000),
                      {"stages": {"M1": {"client_limited": True, "client_limited_reasons": ["lateness"]}}})
        self.assertFalse(a["holds"])
        self.assertEqual(len(a["reasons"]), 4)

    def test_bucket_median(self):
        self.assertEqual(xc.bucket_median([[5, 1], [1, 1], [9, 1]]), 5)
        self.assertIsNone(xc.bucket_median([]))


class HeapTests(unittest.TestCase):
    def test_gc_log_pause_lines(self):
        import tempfile
        import run_xcomp_window as rw
        with tempfile.TemporaryDirectory() as d:
            Path(d, "gc.log").write_text(
                "[0.5s][info ][gc          ] GC(0) Pause Young (Normal) (G1 Evacuation Pause) 121M->28M(2048M) 3.324ms\n"
                "[0.6s][info ][gc,heap     ] GC(1) Eden regions: 102->0(89)\n"
                "[0.7s][info ][gc          ] GC(2) Pause Remark 1G->900M(2G) 1.000ms\n")
            h = rw.jvm_heap(Path(d))
        self.assertEqual(h["heap_used_before_gc_peak_bytes"], 1 << 30)
        self.assertEqual(h["heap_live_after_gc_peak_bytes"], 900 << 20)
        self.assertEqual(h["gc_pauses"], 2)
        self.assertIsNone(rw.jvm_heap(Path("/nonexistent-dir")))


class VmStatTests(unittest.TestCase):
    def test_anonymous_bytes_adds_the_compressor(self):
        text = ("Mach Virtual Memory Statistics: (page size of 16384 bytes)\n"
                "Pages free:                               1000.\n"
                "Anonymous pages:                          200.\n"
                "Pages occupied by compressor:              50.\n")
        self.assertEqual(xc.anonymous_bytes(text), 250 * 16384)
        self.assertIsNone(xc.anonymous_bytes("Pages free: 3."))


class HostMemoryJudgementTests(unittest.TestCase):
    GB = 1 << 30

    def runs(self, k_inc=(2.0, 2.05, 1.98), k_fp=2.0, drift=0.01, pg=(3.0, 3.1, 3.05)):
        g = self.GB
        out = [{"arm": "K-CF-D", "increase": int(x * g), "sum_footprints": int(k_fp * g), "drift": int(drift * g)}
               for x in k_inc]
        out += [{"arm": "N4J-CY", "increase": int(x * g), "sum_footprints": int(2.6 * g), "drift": int(drift * g)}
                for x in (2.6, 2.65, 2.55)]
        out += [{"arm": "PG-CTE", "increase": int(x * g), "sum_footprints": int(6 * g), "drift": int(drift * g)}
                for x in pg]
        return out

    def idle(self, rng=0.02):
        return {"median": 5 * self.GB, "min": 5 * self.GB, "max": int((5 + rng) * self.GB)}

    def test_stable_comparable_quiet_runs_pass(self):
        j = xc.judge_host_memory(self.runs(), self.idle())
        self.assertEqual(j["verdict"], "PASS", j["reasons"])
        self.assertFalse(j["arms"]["PG-CTE"]["reference"])

    def test_each_criterion_can_fail_on_its_own(self):
        cases = {
            "repeatability": (self.runs(k_inc=(1.5, 2.0, 2.5)), self.idle()),
            "comparability": (self.runs(k_fp=1.5), self.idle()),
            "noise": (self.runs(), self.idle(rng=0.5)),
            "drift": (self.runs(drift=0.4), self.idle()),
        }
        for name, (runs, idle) in cases.items():
            j = xc.judge_host_memory(runs, idle)
            self.assertEqual(j["verdict"], "FAIL", name)
        # PostgreSQL's increase far from its (double-counting) footprints is not a failure.
        self.assertEqual(xc.judge_host_memory(self.runs(pg=(3.0, 3.0, 3.1)), self.idle())["verdict"], "PASS")

    def test_no_reference_arm_and_too_few_repeats_fail(self):
        pg_only = [r for r in self.runs() if r["arm"] == "PG-CTE"]
        self.assertIn("no reference arm (Knotrel or Neo4j)", xc.judge_host_memory(pg_only, self.idle())["reasons"])
        one = [r for r in self.runs() if r["arm"] != "K-CF-D"] + self.runs()[:1]
        self.assertEqual(xc.judge_host_memory(one, self.idle())["verdict"], "FAIL")


class LatenessPhaseTests(unittest.TestCase):
    def test_unknown_phase_is_refused_before_any_stack_starts(self):
        with self.assertRaises(SystemExit):
            xc.lateness(Path("/nonexistent"), "PG-CTE", "hub-100000", "M1", [12.0], 1, ["fast"], Path("/nonexistent/o"))


class FlushCheckTests(unittest.TestCase):
    def test_fs_usage_command_names_every_pid_and_never_runs_itself(self):
        cmd = xc.fs_usage_command([30, 10, 20], 40, Path("/e/fs_usage.txt"))
        self.assertEqual(cmd, "sudo -v && sudo fs_usage -w -f filesys -t 40 10 20 30 > /e/fs_usage.txt 2>&1")
        with self.assertRaises(SystemExit):
            xc.flush_check(Path("/nonexistent"), "K-CF-M", "hub-100000", 1, Path("/nonexistent/o"))


if __name__ == "__main__":
    unittest.main()
