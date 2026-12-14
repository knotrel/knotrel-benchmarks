"""Tests of the v1.7.0 qualification tooling (knotrel#191): the feeder runners
(scripts/run_v170q_feeders.py, scripts/run_v170q_q3pair.py) without a server, and the
evaluator of blocks F and Q5 with the criteria B1-B5 (scripts/evaluate_v170q_feeders.py) on
synthetic windows."""

from __future__ import annotations

import json
import math
import os
import sys
import tempfile
import unittest
from itertools import permutations
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SCRIPTS))
os.environ["LIFECYCLE_QUALIFICATION_ROOTS"] = os.pathsep.join(
    filter(None, [os.environ.get("LIFECYCLE_QUALIFICATION_ROOTS"), tempfile.gettempdir()]))
import evaluate_v170q_feeders as ev  # noqa: E402
import run_v170q_feeders as rf  # noqa: E402
import run_v170q_q3pair as rq  # noqa: E402
import monitor_v170q_memory as mon  # noqa: E402

ROOT = SCRIPTS.parent
SEQ12 = [list(p) for p in permutations(rf.ARMS)] * 2
SEQ6 = [list(p) for p in permutations(rf.ARMS)]


class SequenceTest(unittest.TestCase):
    def test_balanced_sequences_pass(self):
        self.assertEqual(rf.check_sequence(SEQ12, 12), [])
        self.assertEqual(rf.check_sequence(SEQ6, 6), [])

    def test_unbalanced_or_short_sequences_fail(self):
        self.assertTrue(rf.check_sequence(SEQ12[:11], 12))
        bad = [list(SEQ6[0])] * 6
        self.assertTrue(rf.check_sequence(bad, 6))
        self.assertTrue(rf.check_sequence(SEQ6[:5] + [["a", "a", "ab"]], 6))

    def test_frozen_sequences_are_balanced(self):
        freeze = ROOT / "results" / "v1.7.0-qualification" / "FREEZE.json"
        if not freeze.exists():
            self.skipTest("no freeze record yet")
        f = json.loads(freeze.read_text())
        self.assertEqual(rf.check_sequence(f["block_f_order"], 12), [])
        self.assertEqual(rf.check_sequence(f["block_q5_order"], 6), [])


class RunnerEnvTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        os.environ["KNOTREL_PG_ADMIN_URL"] = "postgres://example"
        os.environ["LOAD_FIXED_SECS"] = "99"

    def tearDown(self):
        os.environ.pop("LOAD_FIXED_SECS", None)

    def env_for(self, runner, side):
        runner.current_side = side
        return runner.env(runner.binaries()[runner.SIDES[side][0]], ["x"], self.tmp)

    def test_block_f_sets_each_arm_feeder_and_the_fixed_interval(self):
        r = rf.FeederRunner(self.tmp, self.tmp / "out", "F", SEQ12, 10.0)
        for arm in rf.ARMS:
            env = self.env_for(r, arm)
            self.assertTrue(env["FEEDER_BIN"].endswith(f"targets/{rf.FEEDERS[arm]}/release/knotrel-pg-feeder"))
            self.assertTrue(env["KNOTREL_BIN"].endswith("targets/cand-server/release/knotrel-server"))
            self.assertEqual(env["LOAD_FIXED_SECS"], "20")
            self.assertEqual(env["LOAD_CELLS"], "x")
        self.assertEqual(len(r.ROUNDS), 12)
        self.assertTrue(str(r.binaries()["load"]).endswith("targets/feeder-a/release/examples/load"))

    def test_block_q5_removes_the_fixed_interval(self):
        r = rf.FeederRunner(self.tmp, self.tmp / "out", "Q5", SEQ6, 10.0)
        env = self.env_for(r, "ab")
        self.assertNotIn("LOAD_FIXED_SECS", env)
        self.assertEqual(r.SIDES["ab"][1], rf.Q5_CELLS)

    def test_q3pair_runs_each_release_with_its_feeder(self):
        r = rq.Q3PairFeederRunner(self.tmp, self.tmp / "out", 10.0, 12, "ab")
        ref, cand = self.env_for(r, "reference"), self.env_for(r, "candidate")
        self.assertTrue(ref["KNOTREL_BIN"].endswith("ref-server/release/knotrel-server"))
        self.assertTrue(ref["FEEDER_BIN"].endswith("feeder-v160/release/knotrel-pg-feeder"))
        self.assertTrue(cand["KNOTREL_BIN"].endswith("cand-server/release/knotrel-server"))
        self.assertTrue(cand["FEEDER_BIN"].endswith("feeder-ab/release/knotrel-pg-feeder"))
        self.assertNotIn("LOAD_FIXED_SECS", cand)
        self.assertEqual(r.ROUNDS[0][1], ("candidate", "reference"))
        self.assertEqual(r.ROUNDS[1][1], ("reference", "candidate"))

    def test_cells_check_on_the_candidate_load_tool(self):
        load = ROOT.parent / "knotrel" / "integrations" / "postgres-feeder" / "examples" / "load.rs"
        if not load.exists():
            self.skipTest("no sibling knotrel checkout")
        src = load.read_text()
        if "LOAD_FIXED_SECS" not in src:
            self.skipTest("sibling checkout predates knotrel#382")
        self.assertEqual(rf.check_cells(src), [])


class StopRuleTest(unittest.TestCase):
    """Amendment A1: the memory sampler's stop rule and the runner's response to it."""

    def test_first_swap_out_is_definitive(self):
        self.assertFalse(mon.stop_reached({"swapouts": 10}, {"swapouts": 10}))
        self.assertTrue(mon.stop_reached({"swapouts": 10}, {"swapouts": 11}))
        self.assertFalse(mon.stop_reached({}, {"swapouts": 11}))

    def test_parsers(self):
        vm = mon.parse_vm_stat("Mach Virtual Memory Statistics: (page size of 16384 bytes)\n"
                               "Pages free:   97271.\nSwapins:  12.\nSwapouts:  0.\n"
                               "Pages occupied by compressor:   117360.\n")
        self.assertEqual(vm, {"free": 97271, "swapins": 12, "swapouts": 0, "compressor_pages": 117360,
                              "page_bytes": 16384})
        self.assertEqual(mon.parse_swap("vm.swapusage: total = 5120.00M  used = 3911.75M  free = 1208.25M"), 3911.75)
        self.assertEqual(mon.parse_pressure("System-wide memory free percentage: 57%"), 57)
        ps = mon.parse_ps("  10 20480 /x/knotrel-server\n 11 1024 /x/knotrel-pg-feeder\n"
                          " 12 2048 /S/com.apple.Virtualization.VirtualMachine\n 13 99 /bin/zsh\n")
        self.assertEqual(ps["knotrel_server"]["rss_mib"], 20.0)
        self.assertEqual(ps["docker_vm"]["pids"], [12])
        self.assertNotIn("zsh", json.dumps(ps))
        self.assertEqual(mon.parse_meminfo("MemTotal:  8000000 kB\nCached:  1024 kB\n"),
                         {"memtotal_mib": 8000000 / 1024, "cached_mib": 1.0})
        self.assertEqual(mon.parse_top("PID COMMAND MEM\n1220 Claude Helper (R 1351M\n405 WindowServer 1.5G\n"),
                         [{"pid": 1220, "command": "Claude Helper (R", "footprint_mib": 1351.0},
                          {"pid": 405, "command": "WindowServer", "footprint_mib": 1536.0}])

    def test_runner_runs_no_step_after_the_stop_file(self):
        tmp = Path(tempfile.mkdtemp())
        stop = tmp / "STOP-NONCONFORMING.json"
        os.environ["V170Q_STOP_FILE"] = str(stop)
        try:
            r = rf.FeederRunner(tmp, tmp / "out", "F", SEQ12, 10.0)
            (tmp / "out").mkdir()
            calls = []
            r.launch = lambda *a, **k: calls.append(a) or 0
            r.deadline = float("inf")
            stop.write_text(json.dumps({"utc": "x", "swapouts_start": 1, "swapouts_now": 2}))
            left = r.step("round1-a", "a", list(rf.F_CELLS))
            self.assertEqual(left, list(rf.F_CELLS))
            self.assertEqual(calls, [])
            self.assertIn("A1 stop", (tmp / "out" / "steps.jsonl").read_text())
        finally:
            os.environ.pop("V170Q_STOP_FILE", None)


def record(cell, *, events=100_000, eps=150_000.0, secs=0.7, rps=30_000.0, p99=2.0, ops20=8_000_000,
           ops2=700_000, ops5=2_000_000, ip99=1.0, errors=0):
    scenario, graph, c = cell.split()
    m = {"events": events, "events_per_sec": eps, "secs_to_ready": secs,
         "queries": {"requests_per_sec": rps, "p50_ms": 0.3, "p95_ms": 1.0, "p99_ms": p99, "errors": errors},
         "fixed_interval": {
             "cumulative": {"2": {"requests": ops2 // 8, "operations": ops2},
                            "5": {"requests": ops5 // 8, "operations": ops5},
                            "20": {"requests": ops20 // 8, "operations": ops20}},
             "completed_during_catch_up": {"requests": 1, "operations": 8},
             "completed_after_ready": {"requests": 2, "operations": 16},
             "request_latency_ms": {"p50": 0.2, "p95": 0.5, "p99": ip99},
             "process_cpu": {"interval": {"groups": {"knotrel": {"cpu_secs": 90.0}, "feeder": {"cpu_secs": 1.0},
                                                     "postgres": {"cpu_secs": 1.0}, "load_tool": {"cpu_secs": 40.0}}},
                             "catch_up": {"groups": {"knotrel": {"cpu_secs": 3.0}, "feeder": {"cpu_secs": 0.5}}}},
             "peak_rss_mib": {"knotrel": 110.0, "feeder": 11.0}}}
    return {"scenario": scenario, "graph": graph, "clients": int(c[2:]), "rep": 1, "metrics": m}


def write_window(root: Path, sequence, cells, values, *, nonconforming=False, log_error=None, drop=None):
    """``values(round, arm, cell) -> kwargs for record``."""
    q = root / "Q"
    q.mkdir(parents=True)
    (q / "run.json").write_text(json.dumps({"status": "COMPLETE",
                                            "rounds": [{"round": n, "order": o} for n, o in enumerate(sequence, 1)]}))
    for n, order in enumerate(sequence, 1):
        for arm in order:
            step = q / f"round{n}-{arm}"
            step.mkdir()
            lines = []
            for cell in cells:
                if drop == (n, arm, cell):
                    continue
                lines.append(json.dumps(record(cell, **values(n, arm, cell))))
                text = "2026-12-14T00:00:00Z  INFO caught up: barrier accepted applied=1\n"
                if log_error == (n, arm, cell):
                    text += "2026-12-14T00:00:01Z ERROR events request failed\n"
                (step / f"feeder-r1-c{ev.TOOL_CELLS.index(cell)}.log").write_text(text)
            (step / "results.jsonl").write_text("\n".join(lines) + "\n")
    (root / "swap-activity.json").write_text(json.dumps({"nonconforming": nonconforming}))
    return root


# Deterministic per-round noise: 12 multipliers whose ordered 3rd and 10th values are known.
NOISE12 = [0.97, 1.03, 0.99, 1.01, 0.98, 1.02, 1.0, 1.0, 0.995, 1.005, 0.96, 1.04]
NOISE6 = [0.99, 1.01, 1.0, 1.0, 0.995, 1.005]


def f_values(gain_ab=1.15, ops_ab=1.0, p99_ab=1.0, noise=NOISE12, events_ab=100_000):
    def values(n, arm, cell):
        k = noise[(n - 1) % len(noise)]
        base = {"v160": 1.0, "a": 1.6, "ab": 1.6 * gain_ab}[arm]
        c = int(cell.split("C=")[1])
        eps = 170_000.0 * (1.0 if c == 0 else 0.5) * base * (k if arm == "ab" else 1.0)
        return {"eps": eps, "secs": 100_000 / eps,
                "ops20": int(8_000_000 * (ops_ab * (k if arm == "ab" else 1.0) if arm == "ab" else 1.0)),
                "ip99": 1.0 * (p99_ab if arm == "ab" else 1.0),
                "events": events_ab if arm == "ab" else 100_000}
    return values


def q5_values(rps_ab=1.0, p99_ab=1.0, rps_a=1.0):
    def values(n, arm, cell):
        mult = {"v160": 1.0, "a": rps_a, "ab": rps_ab}[arm]
        return {"rps": 1300.0 * mult, "p99": 75.0 * (p99_ab if arm == "ab" else 1.0)}
    return values


class EvaluatorTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def windows(self, f=None, q=None, **kw):
        fw = write_window(self.tmp / "F", SEQ12, rf.F_CELLS, f or f_values(), **kw.get("fkw", {}))
        qw = write_window(self.tmp / "Q5", SEQ6, rf.Q5_CELLS, q or q5_values(), **kw.get("qkw", {}))
        return ev.load_window(fw), ev.load_window(qw)

    def test_comparison_reports_absolutes_change_and_interval(self):
        fw, qw = self.windows()
        r = ev.evaluate(fw, qw, "pass")
        c = r["comparisons"]["feeder_events_per_s|L2 G100k C=16|ab/a"]
        self.assertEqual(c["complete_rounds"], 12)
        self.assertAlmostEqual(c["change_pct"], 15.0, delta=0.5)
        s = sorted(NOISE12)
        self.assertAlmostEqual(c["interval_change_pct"][0], 100 * (1.15 * s[2] - 1), places=6)
        self.assertAlmostEqual(c["interval_change_pct"][1], 100 * (1.15 * s[9] - 1), places=6)
        self.assertEqual(c["abs_arm"]["n"], 12)
        self.assertEqual(c["class"], "BETTER")
        # Lower is better: a shorter catch-up is an oriented gain.
        t = r["comparisons"]["catch_up_s|L2 G100k C=16|ab/a"]
        self.assertLess(t["change_pct"], 0)
        self.assertGreater(t["oriented_interval_log"][0], 0)
        self.assertNotIn("catch_up_request_p99_ms|L2 G100k C=0|a/v160", r["comparisons"])

    def test_all_met_recommends_b(self):
        fw, qw = self.windows()
        r = ev.evaluate(fw, qw, "pass")
        self.assertEqual({k: v["state"] for k, v in r["adoption"]["criteria"].items()},
                         dict.fromkeys(("B1", "B2", "B3", "B4", "B5"), "met"))
        self.assertEqual(r["adoption"]["recommendation"], "RECOMMEND B")
        self.assertEqual(r["q5"]["ab"]["verdict"], "PASS")
        self.assertTrue(r["q3_shares"]["ab"]["share_c16"]["meets"])

    def test_b1_unresolved_when_the_interval_crosses_10_percent(self):
        fw, qw = self.windows(f=f_values(gain_ab=1.11))
        r = ev.evaluate(fw, qw, "pass")
        self.assertEqual(r["adoption"]["criteria"]["B1"]["state"], "unresolved")
        self.assertEqual(r["adoption"]["recommendation"], "UNRESOLVED")

    def test_b1_contradicted_when_the_whole_interval_is_below_10_percent(self):
        fw, qw = self.windows(f=f_values(gain_ab=1.03))
        r = ev.evaluate(fw, qw, "pass")
        self.assertEqual(r["adoption"]["criteria"]["B1"]["state"], "contradicted")
        self.assertEqual(r["adoption"]["recommendation"], "DO NOT RECOMMEND B")

    def test_b3_contradicted_by_a_query_loss_over_5_percent(self):
        fw, qw = self.windows(f=f_values(ops_ab=0.90))
        r = ev.evaluate(fw, qw, "pass")
        self.assertEqual(r["adoption"]["criteria"]["B3"]["state"], "contradicted")
        # A 10 % loss is also outside B2's 10 % at C=64 only at the worst bound.
        self.assertIn(r["adoption"]["criteria"]["B2"]["state"], ("unresolved", "contradicted"))

    def test_b2_contradicted_by_a_p99_regression_over_25_percent(self):
        fw, qw = self.windows(f=f_values(p99_ab=1.40))
        r = ev.evaluate(fw, qw, "pass")
        self.assertEqual(r["adoption"]["criteria"]["B2"]["state"], "contradicted")

    def test_b4_follows_q5(self):
        fw, qw = self.windows(q=q5_values(rps_ab=0.85))
        r = ev.evaluate(fw, qw, "pass")
        self.assertEqual(r["q5"]["ab"]["verdict"], "FAIL")
        self.assertEqual(r["adoption"]["criteria"]["B4"]["state"], "contradicted")
        self.assertEqual(r["fallback"]["trade_off_required_for"], ["ab"])

    def test_q5_not_measured_when_nonconforming_or_missing(self):
        fw, qw = self.windows(qkw={"nonconforming": True})
        r = ev.evaluate(fw, qw, "pass")
        self.assertEqual(r["q5"]["ab"]["verdict"], "NOT MEASURED")
        self.assertEqual(r["adoption"]["criteria"]["B4"]["state"], "unresolved")

    def test_q5_missing_round(self):
        fw, qw = self.windows(qkw={"drop": (3, "ab", "L1 G100k C=64")})
        r = ev.evaluate(fw, qw, "pass")
        self.assertEqual(r["q5"]["ab"]["verdict"], "NOT MEASURED")
        self.assertEqual(r["q5"]["a"]["verdict"], "PASS")

    def test_q5_p99_failure(self):
        fw, qw = self.windows(q=q5_values(p99_ab=1.30))
        self.assertEqual(ev.evaluate(fw, qw, "pass")["q5"]["ab"]["verdict"], "FAIL")

    def test_b5_gates_and_ci(self):
        fw, qw = self.windows(fkw={"log_error": (2, "ab", "L2 G100k C=16")})
        r = ev.evaluate(fw, qw, "pass")
        self.assertFalse(r["gates"]["ab"]["pass"])
        self.assertTrue(r["gates"]["a"]["pass"])
        self.assertEqual(r["adoption"]["criteria"]["B5"]["state"], "contradicted")

    def test_b5_ci_unknown_is_unresolved_and_fail_contradicts(self):
        fw, qw = self.windows()
        self.assertEqual(ev.evaluate(fw, qw, "unknown")["adoption"]["criteria"]["B5"]["state"], "unresolved")
        self.assertEqual(ev.evaluate(fw, qw, "fail")["adoption"]["criteria"]["B5"]["state"], "contradicted")

    def test_gate_2_applied_events_must_match(self):
        fw, qw = self.windows(f=f_values(events_ab=99_999))
        g = ev.evaluate(fw, qw, "pass")["gates"]
        self.assertFalse(g["ab"]["pass"])
        self.assertFalse(g["v160"]["pass"])  # the round is not equivalent for every arm

    def test_incomplete_block_gives_no_interval(self):
        fw, qw = self.windows(fkw={"drop": (5, "a", "L2 G100k C=16")})
        r = ev.evaluate(fw, qw, "pass")
        c = r["comparisons"]["feeder_events_per_s|L2 G100k C=16|ab/a"]
        self.assertEqual(c["class"], "INCOMPLETE")
        self.assertEqual(r["adoption"]["criteria"]["B1"]["state"], "unresolved")
        self.assertFalse(r["gates"]["a"]["pass"])

    def test_classes(self):
        b = math.log(1.1)
        self.assertEqual(ev.classify((b + 0.01, b + 0.1), 0.1), "BETTER")
        self.assertEqual(ev.classify((-b - 0.1, -b - 0.01), 0.1), "WORSE")
        self.assertEqual(ev.classify((-0.01, 0.01), 0.1), "WITHIN")
        self.assertEqual(ev.classify((-0.01, b + 0.01), 0.1), "INCONCLUSIVE")
        self.assertEqual(ev.classify(None, 0.1), "INCOMPLETE")


if __name__ == "__main__":
    unittest.main()
