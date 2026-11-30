"""Tests of the v1.2.0 release-qualification tooling (knotrel#182)."""

from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(Path(__file__).resolve().parent))
os.environ["LIFECYCLE_QUALIFICATION_ROOTS"] = os.pathsep.join(
    filter(None, [os.environ.get("LIFECYCLE_QUALIFICATION_ROOTS"), tempfile.gettempdir()]))
import analyze_lifecycle_qualification as an  # noqa: E402
import summarize_v120q as sm  # noqa: E402
import test_lifecycle_qualification as tl  # noqa: E402
import v120q_matrix as mx  # noqa: E402

SHA = "b" * 64


class MatrixTest(unittest.TestCase):
    def test_blocks_counts_and_order(self):
        m = mx.build()
        self.assertEqual(m["counts"], {"B4": 38, "K1": 16, "K2": 6, "Q": 5, "V1": 9, "V2": 6})
        self.assertEqual(m["rules"]["block_order"], [["V1", "V2"], ["Q", "B4", "K2", "K1"]])
        self.assertEqual(m["rules"]["second_session_cap_hours"], 0)
        self.assertEqual(m["reference"], "v1.1.0")
        self.assertEqual(len({c["id"] for c in m["cells"]}), len(m["cells"]))

    def test_paired_cells_are_regression_checks_candidate_against_v110(self):
        for cell in mx.build()["cells"]:
            if cell["kind"] != "paired":
                continue
            self.assertEqual(cell["rule"], "regression", cell["id"])
            self.assertEqual(cell["reference"], "v1.1.0")
            cf, ref = cell["arms"]["cf"], cell["arms"]["ref"]
            self.assertTrue(cf["tool"].endswith("_cand") and ref["tool"].endswith("_base"), cell["id"])
            self.assertEqual(cf["args"], ref["args"], cell["id"])
            self.assertIn("compact-bfs", " ".join(cf["args"]), cell["id"])
            for metric in cell["metrics"]:
                if metric["margin_kind"] in ("time", "tail"):
                    self.assertIn("measurement", metric, cell["id"])

    def test_b4_sets(self):
        b4 = next(c for c in mx.build()["cells"] if c["id"] == "B4")
        sets = b4["b4"]
        self.assertEqual(len(sets["all"]), 38)
        self.assertEqual(len(sets["deciding"]), 23)
        self.assertEqual(len(sets["descriptive"]), 15)
        self.assertIn(mx.ATOMIC_CELL, sets["deciding"])
        self.assertEqual(sets["atomic"], [mx.ATOMIC_CELL])
        self.assertTrue(set(sets["unqualified"]) <= set(sets["descriptive"]))
        self.assertFalse(set(sets["deciding"]) & set(sets["descriptive"]))
        self.assertEqual(b4["order_seed"], 182400)

    def test_window_multipliers_cover_every_timed_cell_of_the_scope(self):
        factors = mx.window_multipliers()
        b4 = next(c for c in mx.build()["cells"] if c["id"] == "B4")["b4"]
        self.assertTrue(set(b4["all"]) <= set(factors))
        self.assertEqual(len(factors), 75)
        self.assertEqual(factors[mx.ATOMIC_CELL], 1)
        committed = SCRIPTS.parent / "results" / "v1.2.0-qualification" / "window-multipliers.json"
        self.assertEqual(json.loads(committed.read_text()), factors)

    def test_cap_is_recorded_only_when_given(self):
        self.assertEqual(mx.build()["cap"], "unset")
        m = mx.build(cap_hours=6)
        self.assertEqual((m["cap"], m["rules"]["cap_hours"]), ("set", 6))
        for bad in (0, -1, 1_000):
            with self.assertRaises(SystemExit):
                mx.build(cap_hours=bad)


class B4OnlyAnalysisTest(unittest.TestCase):
    """``--expect-only B4`` (plan section 4.2): the complete B4 matrix of the compact-bfs
    scope with the equivalent and atomic references and the frozen multipliers."""

    def b4_cells(self):
        import run_lifecycle_qualification as rlq
        return [c for c in rlq.matrix("final", "compact-bfs", True, True) if c["experiment"] == "B4"]

    def records(self, cell):
        records = tl.pairs([1.0] * 12)
        if re.search(r"-(ops|ops-query|events)-(equivalent|atomic)-", cell["id"]):
            for r in records[2:]:
                r.update({"atomicity_equivalent": True, "reference_max_op_plain_ops": 1,
                          "reference_split_chunks": 0})
        if "-ops-atomic-" in cell["id"]:
            for r in records[2:]:
                r.update({"atomicity_mode": "application_gate", "gate_check": {"pass": True},
                          "reference_gated_chunks": 3, "reference_lifecycle_chunks": 3})
        return records

    def analyze(self, provenance=None, multipliers=SHA, plan=None):
        cells = self.b4_cells() if plan is None else plan
        prov = {"only": "B4", "lifecycle_engines": "compact-bfs", "equivalent_references": True,
                "atomic_references": True, "window_multipliers_sha256": SHA, "cells": len(cells)}
        prov.update(provenance or {})
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tl.write_run(root, cells, {c["id"]: self.records(c) for c in cells}, provenance=prov)
            out = root / "report.json"
            sys.argv = ["x", str(root), "--expect-knotrel-rev", tl.REV, "--expect-multipliers-sha256",
                        multipliers, "--expect-probes-rev", tl.PROBES, "--expect-lifecycle-engines",
                        "compact-bfs", "--expect-equivalent-references", "--expect-atomic-references",
                        "--expect-only", "B4", "--json", str(out)]
            code = an.main()
            return code, (json.loads(out.read_text()) if code == 0 else None)

    def test_complete_b4_run_is_accepted(self):
        code, report = self.analyze()
        self.assertEqual(code, 0)
        self.assertEqual(len(report["timing"]), 38)
        atomic = next(r for r in report["timing"] if r["id"] == mx.ATOMIC_CELL)
        self.assertEqual(atomic["atomicity_mode"], "application_gate")

    def test_b4_run_needs_the_frozen_multipliers(self):
        self.assertEqual(self.analyze(multipliers="none")[0], 3)
        self.assertEqual(self.analyze(provenance={"window_multipliers_sha256": None})[0], 3)

    def test_b4_run_needs_every_cell_and_the_recorded_filter(self):
        self.assertEqual(self.analyze(plan=self.b4_cells()[1:])[0], 3)
        self.assertEqual(self.analyze(provenance={"only": "B4,C"})[0], 3)
        self.assertEqual(self.analyze(provenance={"cells": 37})[0], 3)


class SummaryTest(unittest.TestCase):
    def evaluation(self, c16, c64):
        status = "PASS" if c16 >= 0.5 and c64 >= 0.25 else "FAIL"
        criteria = {name: {"status": "PASS"} for name in ("Q1", "Q2", "Q4", "Q5")}
        criteria["Q3"] = {"status": status, "ratio_c16": c16, "ratio_c64": c64, "rule": "r"}
        return {"criteria": criteria, "run_status": "COMPLETE"}

    def inputs(self):
        m = mx.build(cap_hours=6)
        b4 = next(c for c in m["cells"] if c["id"] == "B4")["b4"]
        timing = [{"id": c, "status": "PASS", "interval_pct": [-1, 1]} for c in b4["all"]]
        timing[b4["all"].index(mx.ATOMIC_CELL)]["atomicity_mode"] = "application_gate"
        cf5 = {"cells": {"V2-x": {"block": "V2", "metrics": {"p99": {"class": "INCONCLUSIVE"}}},
                         "K2-y": {"block": "K2", "state": "NOT_RUN"}}}
        v1 = {"cells": [{"cell_id": "b1", "status": "PASS"}]}
        return m, cf5, v1, {"timing": timing}

    def test_q3_fail_names_the_b2_step(self):
        m, cf5, v1, b4 = self.inputs()
        s = sm.summarize(m, cf5, v1, self.evaluation(0.437, 0.384), b4)
        self.assertEqual(s["q3"]["status"], "FAIL")
        self.assertFalse(s["q3"]["c16_pass"])
        self.assertTrue(s["q3"]["c64_pass"])
        self.assertIn("B2", s["q3"]["next_step"])
        self.assertIn("Q3", s["not_passing_deciding"])
        self.assertIn("V2-x/p99", s["not_passing_deciding"])
        self.assertIn("K2-y", s["not_passing_deciding"])
        self.assertEqual(s["ops_atomic"]["outcome"], "PASS")
        self.assertIn("B2", sm.markdown(s))

    def test_q3_pass_and_unqualified_cells_carry_no_verdict(self):
        m, cf5, v1, b4 = self.inputs()
        s = sm.summarize(m, cf5, v1, self.evaluation(0.6, 0.3), b4)
        self.assertEqual(s["q3"]["status"], "PASS")
        self.assertIn("#87 can close", s["q3"]["next_step"])
        unq = [i for i in s["items"] if i.get("role") == "unqualified"]
        self.assertEqual(len(unq), 4)
        self.assertTrue(all(i["outcome"].startswith("no verdict") for i in unq))

    def test_missing_blocks_are_missing_evidence(self):
        m, _, _, _ = self.inputs()
        s = sm.summarize(m, None, None, None, None)
        self.assertEqual(len(s["missing_evidence"]), 4)
        self.assertIsNone(s["q3"])


class QEvaluatorLayoutTest(unittest.TestCase):
    """knotrel#182 attempt 1: run_q.sh writes block Q into ``{run}/Q`` (``{run}`` is run_cf5.py's
    ``delegated/Q-attempt<k>``), and the evaluator refused that name, so the session's own
    evaluation wrote an empty ``Q-evaluation.json``. The evaluator must accept the runner's
    layout with the same verdicts as the v1.0.0 ``part3`` layout, refuse any other name
    explicitly, and never leave a partial output file."""

    def run_q_at(self, root: Path, out: Path):
        import run_v100q_q as q
        import test_v100q as base
        r = q.QRunner(base.QTest().camp(root), out, 1800.0, clock=base.Clock(),
                      launch=base.FakeTool(), state=base.good_state)
        env = {"KNOTREL_PG_ADMIN_URL": "postgres://x", "LOAD_WINDOW_SECS": "5", "LOAD_BACKLOG": "10",
               "LOAD_ARM": "S", "LOAD_REMOTE_SSH": "h"}
        from unittest import mock
        with mock.patch.dict(os.environ, env), mock.patch("sys.stdout"):
            r.run()

    def test_runner_layout_evaluates_like_part3(self):
        import evaluate_v100q_q as ev
        with tempfile.TemporaryDirectory() as d:
            runner = Path(d) / "a" / "delegated" / "Q-attempt1" / "Q"
            legacy = Path(d) / "b" / "part3"
            self.run_q_at(Path(d) / "a", runner)
            self.run_q_at(Path(d) / "b", legacy)
            got, want = ev.evaluate(runner), ev.evaluate(legacy)
        self.assertEqual(got["final_attempt"], "Q-attempt1/Q")
        self.assertEqual(got["superseded_attempts"], [])
        self.assertEqual({k: v["status"] for k, v in got["criteria"].items()},
                         {k: v["status"] for k, v in want["criteria"].items()})

    def test_other_names_fail_explicitly_without_output(self):
        import evaluate_v100q_q as ev
        from unittest import mock
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "delegated" / "Q-attempt1" / "Qx"
            self.run_q_at(Path(d), out)
            target = Path(d) / "Q-evaluation.json"
            with mock.patch.dict(os.environ, {"LIFECYCLE_QUALIFICATION_ROOTS": d}), \
                    self.assertRaisesRegex(SystemExit, "unexpected Q directory name Qx"):
                ev.main([str(out), "--out", str(target)])
            self.assertFalse(target.exists())
            self.assertEqual(list(Path(d).glob("Q-evaluation*")), [])

    def test_out_is_written_only_after_success(self):
        import evaluate_v100q_q as ev
        from unittest import mock
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "delegated" / "Q-attempt1" / "Q"
            self.run_q_at(Path(d), out)
            target = Path(d) / "Q-evaluation.json"
            with mock.patch.dict(os.environ, {"LIFECYCLE_QUALIFICATION_ROOTS": d}), mock.patch("sys.stdout"):
                self.assertEqual(ev.main([str(out), "--out", str(target)]), 0)
            self.assertEqual(json.loads(target.read_text())["final_attempt"], "Q-attempt1/Q")

    def test_run_q_uses_the_out_option_and_records_failures(self):
        script = (SCRIPTS.parent / "results/v1.2.0-qualification/run_q.sh").read_text()
        self.assertNotIn('evaluate_v100q_q.py "$RUN/Q" > ', script)
        self.assertIn('--out "$RUN/Q-evaluation.json"', script)
        self.assertIn("Q-evaluation.error.txt", script)


class Attempt2MatrixTest(unittest.TestCase):
    """Plan section 13: the scope of attempt 2, from the diff v1.1.0..candidate."""

    def test_blocks_cells_and_order(self):
        m = mx.build(attempt=2)
        self.assertEqual(m["attempt"], 2)
        self.assertEqual(m["counts"], {"B4": 38, "Q": 10, "V1": 9, "V2": 6})
        self.assertEqual(m["rules"]["block_order"], [["V1", "V2"], ["Q", "B4"]])
        ids = [c["id"] for c in m["cells"]]
        self.assertFalse([i for i in ids if i.startswith(("K1-", "K2-"))])
        self.assertEqual(ids.index("Q") + 1, ids.index("Q-K4"))
        self.assertIn("section 13", m["plan"])

    def test_v1_roles_and_seeds(self):
        v1 = next(c for c in mx.build(attempt=2)["cells"] if c["id"] == "V1")
        self.assertEqual(sorted(v1["v1"]["deciding"]), sorted(mx.V1_HTTP_CELLS))
        self.assertEqual(len(v1["v1"]["descriptive"]), 4)
        self.assertTrue(all(c.startswith("core_") for c in v1["v1"]["descriptive"]))
        self.assertEqual(v1["seeds"], {"block1": [182210, 182211, 182212],
                                       "block2": [182220, 182221, 182222]})
        self.assertFalse(set(sum(v1["seeds"].values(), [])) & set(sum(mx.V1_SEEDS.values(), [])))

    def test_q_rules_follow_option_b(self):
        cells = {c["id"]: c for c in mx.build(attempt=2)["cells"]}
        self.assertEqual(cells["Q"]["q_rule"]["deciding"], ["Q1", "Q2", "Q4", "Q5"])
        self.assertEqual(cells["Q"]["q_rule"]["reported"], ["Q3"])
        self.assertEqual(cells["Q-K4"]["q_rule"]["deciding"], ["Q1", "Q2", "Q3", "Q4"])
        self.assertEqual(cells["Q-K4"]["q_rule"]["cost"], ["Q5"])
        self.assertIn("KNOTREL_MAX_CONCURRENT_QUERIES=4", cells["Q-K4"]["q_rule"]["mode"])

    def test_attempt1_matrix_is_unchanged(self):
        frozen = (SCRIPTS.parent / "results/v1.2.0-qualification/v120q-matrix.json").read_text()
        self.assertEqual(json.dumps(mx.build(cap_hours=5.0), indent=1, sort_keys=True) + "\n", frozen)


class Attempt2SummaryTest(unittest.TestCase):
    def evaluation(self, c16, c64, q5="PASS"):
        return {"criteria": {**{n: {"status": "PASS"} for n in ("Q1", "Q2", "Q4")},
                             "Q5": {"status": q5},
                             "Q3": {"status": "PASS" if c16 >= 0.5 and c64 >= 0.25 else "FAIL",
                                    "ratio_c16": c16, "ratio_c64": c64, "rule": "r"}},
                "run_status": "COMPLETE"}

    def inputs(self):
        m = mx.build(cap_hours=3, attempt=2)
        b4 = next(c for c in m["cells"] if c["id"] == "B4")["b4"]
        timing = [{"id": c, "status": "PASS", "interval_pct": [-1, 1]} for c in b4["all"]]
        cf5 = {"cells": {"V2-x": {"block": "V2", "metrics": {"p99": {"class": "PASS"}}}}}
        v1 = {"cells": [{"cell_id": c, "status": "PASS"} for c in mx.V1_HTTP_CELLS]
              + [{"cell_id": mx.V1_CORE_CELLS[1], "status": "REGRESSION"}]}
        return m, cf5, v1, {"timing": timing}

    def test_roles_decide_and_q3_comes_from_k4(self):
        m, cf5, v1, b4 = self.inputs()
        s = sm.summarize(m, cf5, v1, self.evaluation(0.16, 0.09), b4,
                         q_k4=self.evaluation(0.56, 0.55, q5="FAIL"))
        self.assertEqual(s["not_passing_deciding"], [])
        self.assertEqual(s["q3"]["status"], "PASS")
        self.assertIn("=4", s["q3_mode"])
        self.assertEqual(s["q3_default_mode"]["status"], "FAIL")
        roles = {i["item"]: (i.get("role"), i["outcome"]) for i in s["items"]}
        self.assertEqual(roles["Q/Q3"], ("reported", "FAIL"))
        self.assertEqual(roles["Q-K4/Q5"], ("cost", "FAIL"))
        self.assertEqual(roles[mx.V1_CORE_CELLS[1]], ("descriptive", "REGRESSION"))
        text = sm.markdown(s)
        self.assertIn("Default mode (reported, not deciding)", text)
        self.assertIn("| `Q-K4/Q5` | cost | FAIL |", text)

    def test_deciding_failures_are_listed(self):
        m, cf5, v1, b4 = self.inputs()
        s = sm.summarize(m, cf5, v1, self.evaluation(0.16, 0.09, q5="FAIL"), b4,
                         q_k4=self.evaluation(0.45, 0.30))
        self.assertEqual(sorted(s["not_passing_deciding"]), ["Q-K4/Q3", "Q/Q5"])

    def test_tool_error_is_missing_evidence_not_a_failure(self):
        m, cf5, v1, b4 = self.inputs()
        status = {"cells": {"Q-K4": {"state": "TOOL_ERROR"}}}
        s = sm.summarize(m, cf5, v1, self.evaluation(0.16, 0.09), b4, q_k4=None, status=status)
        self.assertEqual(s["tool_errors"], ["Q-K4"])
        self.assertTrue(any("tool error" in x for x in s["missing_evidence"]))
        self.assertNotIn("Q-K4/Q3", s["not_passing_deciding"])
        self.assertIsNone(s["q3"])


class Attempt2RunnerTest(unittest.TestCase):
    def test_runner_check_passes(self):
        import check_v120q_q_runner as chk
        from unittest import mock
        with mock.patch("sys.stdout"):
            self.assertEqual(chk.main([]), 0)

    def test_run_q_tool_error_branch_and_variant(self):
        script = (SCRIPTS.parent / "results/v1.2.0-qualification/run_q.sh").read_text()
        self.assertIn("exit 6", script)
        self.assertIn('run_v100q_q.py "$QCAMP"', script)
        self.assertIn('"$CAMP/binaries-sha256.txt"', script)

    def test_prepare_attempt2_wiring(self):
        script = (SCRIPTS.parent / "results/v1.2.0-qualification/prepare_v120q.sh").read_text()
        for needle in ("variant-k4", "KNOTREL_MAX_CONCURRENT_QUERIES=4", "check_v120q_q_runner.py",
                       "MIN_FREE_GB", "182210 182211 182212", '"tool_error_exit"'):
            self.assertIn(needle, script)


class Attempt3MatrixTest(unittest.TestCase):
    """Plan section 14: candidate 24c2602 (#209, #210, #211) against v1.1.0."""

    def test_blocks_counts_and_order(self):
        m = mx.build(attempt=3)
        self.assertEqual(m["attempt"], 3)
        self.assertEqual(m["counts"], {"B4": 38, "K1": 16, "K2": 6, "K3": 10, "K4": 20,
                                       "M1": 2, "M2": 2, "Q": 10, "V1": 9, "V2": 6})
        self.assertEqual(m["rules"]["block_order"][1][-1], "K2")
        self.assertEqual(m["rules"]["block_order"],
                         [["V1", "V2"], ["K1", "K3", "M1", "M2", "K4", "Q", "B4", "K2"]])
        self.assertEqual(m["rules"]["min_free_disk_gb"], 2)
        self.assertIn("section 14", m["plan"])

    def test_every_v1_cell_decides_with_fresh_seeds(self):
        v1 = next(c for c in mx.build(attempt=3)["cells"] if c["id"] == "V1")
        self.assertEqual(sorted(v1["v1"]["deciding"]), sorted(mx.V1_HTTP_CELLS + mx.V1_CORE_CELLS))
        self.assertEqual(v1["v1"]["descriptive"], [])
        seeds = set(sum(v1["seeds"].values(), []))
        self.assertEqual(seeds, {182310, 182311, 182312, 182320, 182321, 182322})
        self.assertFalse(seeds & set(sum(mx.V1_SEEDS.values(), []) + sum(mx.V1_SEEDS_A2.values(), [])))

    def test_chains_and_cycles_decide_in_k1_and_k3(self):
        cells = {c["id"]: c for c in mx.build(attempt=3)["cells"]}
        for cid in ("K1-chain-split-rejoin-v1-10000", "K1-cycle-alternatives-v1-100000",
                    "K3-l1-t1", "K3-l2-t16", "K3-l3-t16", "K3-s2-t1"):
            self.assertEqual(cells[cid]["rule"], "regression", cid)
        k3 = cells["K3-l2-t16"]
        self.assertEqual([m["margin_kind"] for m in k3["metrics"]], ["time", "tail"])
        self.assertEqual(k3["metrics"][0]["measurement"]["category"], "percentile")
        self.assertEqual(k3["check"], {"same_trace": "input_fingerprint_fnv1a64",
                                       "path": "wrong_answers", "equals": 0})
        self.assertEqual(k3["arms"]["cf"]["tool"], "qsp_cand")
        self.assertEqual(k3["arms"]["ref"]["tool"], "qsp_base")

    def test_k4_covers_every_engine_and_pattern(self):
        k4 = [c for c in mx.build(attempt=3)["cells"] if c["block"] == "K4"]
        pairs = {(c["arms"]["cf"]["args"][c["arms"]["cf"]["args"].index("--engine") + 1],
                  c["arms"]["cf"]["args"][-1]) for c in k4}
        self.assertEqual(len(pairs), 20)
        self.assertEqual({p for _, p in pairs}, {"sequential", "random", "shl16", "shl32"})
        self.assertTrue(all(c["timeout_s"] == 300 for c in k4))
        self.assertTrue(all(c["check"]["same_trace"] == "trace_fingerprint_fnv1a64" for c in k4))

    def test_m1_absolute_rules_and_m2_memory_metric(self):
        cells = {c["id"]: c for c in mx.build(attempt=3)["cells"]}
        m1 = cells["M1-large-then-small-t64"]
        rules = {r["name"]: r for r in m1["absolute"]}
        self.assertEqual(rules["retained_scratch_max_bytes"]["max"], 256 * 1024)
        self.assertEqual(rules["small_query_allocations_max"]["max"], 26)
        self.assertTrue(all(r["arm"] == "cf" for r in rules.values()))
        m2 = [c for c in cells.values() if c["block"] == "M2"]
        self.assertEqual(len(m2), 2)
        for cell in m2:
            self.assertIn("--prelude", cell["arms"]["cf"]["args"])
            self.assertEqual([m["name"] for m in cell["metrics"]][-1], "server_rss_kib")
            self.assertEqual(cell["metrics"][-1]["margin"], 0.20)
            config = json.loads(cell["arms"]["cf"]["args"][cell["arms"]["cf"]["args"].index("--configs-json") + 1])
            self.assertEqual(config["measure_ms"], 15_000)
        self.assertEqual(sorted(json.loads(c["arms"]["cf"]["args"][c["arms"]["cf"]["args"].index("--configs-json") + 1])["clients"] for c in m2), [16, 64])

    def test_attempt2_matrix_is_unchanged(self):
        frozen = (SCRIPTS.parent / "results/v1.2.0-qualification/attempt2/v120q-matrix.json").read_text()
        self.assertEqual(json.dumps(mx.build(cap_hours=3.5, attempt=2), indent=1, sort_keys=True) + "\n", frozen)


class AbsoluteRuleTest(unittest.TestCase):
    """analyze_cf5 absolute rules (attempt 3, M1): a criterion, never a gate."""

    def line(self, retained):
        return {"cf": {"object": {"retained_after_small_bytes": {"max": retained}}}, "ref": {"object": {}}}

    def test_pass_fail_and_incomplete(self):
        import analyze_cf5 as ac
        cell = {"absolute": [{"name": "r", "path": "retained_after_small_bytes.max",
                              "max": 262144, "arm": "cf"}]}
        self.assertEqual(ac.classify_absolute(cell, [self.line(57000)] * 3, True)["r"]["class"], "PASS")
        self.assertEqual(ac.classify_absolute(cell, [self.line(57000)] * 3, False)["r"]["class"],
                         "INCOMPLETE")
        result = ac.classify_absolute(cell, [self.line(57000), self.line(262145)], False)["r"]
        self.assertEqual((result["class"], result["over_max"], result["worst"]), ("FAIL", 1, 262145))


class Attempt3SummaryTest(unittest.TestCase):
    def evaluation(self, c16, c64, rps=(1.0, 1.0), p99=(1.0, 1.0)):
        q5 = {"status": "PASS", "cells": {f"L1 G100k C={c}": {"rps_ratio": r, "p99_ratio": p}
                                          for c, r, p in zip((16, 64), rps, p99)}}
        return {"criteria": {**{n: {"status": "PASS"} for n in ("Q1", "Q2", "Q4")}, "Q5": q5,
                             "Q3": {"status": "PASS" if c16 >= 0.5 and c64 >= 0.25 else "FAIL",
                                    "ratio_c16": c16, "ratio_c64": c64, "rule": "r"}},
                "run_status": "COMPLETE"}

    def test_joint_table_open_items_and_absolute_items(self):
        m = mx.build(cap_hours=8, attempt=3)
        b4 = next(c for c in m["cells"] if c["id"] == "B4")["b4"]
        timing = [{"id": c, "status": "PASS", "interval_pct": [-1, 1]} for c in b4["all"]]
        cf5 = {"cells": {
            "M1-large-then-small-t16": {"block": "M1", "state": "COMPLETE",
                                        "metrics": {"small_latency_p50_ns": {"class": "PASS"}},
                                        "absolute": {"retained_scratch_max_bytes": {"class": "PASS", "worst": 57000, "max": 262144}}},
            "M1-large-then-small-t64": {"block": "M1", "state": "INCOMPLETE",
                                        "absolute": {"small_query_allocations_max": {"class": "FAIL", "worst": 3, "max": 0}}}}}
        v1 = {"cells": [{"cell_id": c, "status": "PASS"} for c in mx.V1_HTTP_CELLS + mx.V1_CORE_CELLS]}
        v1["cells"][0]["status"] = "UNRESOLVED"  # b1
        s = sm.summarize(m, cf5, v1, self.evaluation(0.3, 0.2), {"timing": timing},
                         q_k4=self.evaluation(0.6, 0.6, rps=(0.9, 0.92), p99=(0.3, 0.3)))
        self.assertEqual(s["schema"], "v120q-summary-3")
        self.assertIn("M1-large-then-small-t64/small_query_allocations_max", s["not_passing_deciding"])
        self.assertIn("M1-large-then-small-t64", s["not_passing_deciding"])
        self.assertNotIn("M1-large-then-small-t16/retained_scratch_max_bytes", s["not_passing_deciding"])
        self.assertIn("http_standalone_batch_b1_compact_bfs", s["not_passing_deciding"])
        open_items = {o["item"]: o for o in s["open_items"]}
        self.assertEqual(open_items["http_standalone_batch_b1_compact_bfs"]["outcome_24c2602"], "UNRESOLVED")
        self.assertEqual(open_items["B4-http-metrics-ops-compact-bfs-sparse-10000"]["outcome_24c2602"], "PASS")
        joint = {r["cell"]: r for r in s["q_joint"]}
        self.assertEqual(joint["Q-K4"]["24c2602"]["q5_rps"], [0.9, 0.92])
        self.assertEqual(joint["Q"]["977e54d"]["q3"], [0.219, 0.116])
        text = sm.markdown(s)
        self.assertIn("Feeder recovery and query cost", text)
        self.assertIn("| Q-K4 | 24c2602 | 60.0% / 60.0% | 0.900 / 0.920 | 0.300 / 0.300 |", text)
        self.assertIn("Items without a verdict on 977e54d", text)


class Attempt3RunnerTest(unittest.TestCase):
    def test_prepare_attempt3_wiring(self):
        script = (SCRIPTS.parent / "results/v1.2.0-qualification/prepare_v120q.sh").read_text()
        for needle in ("182310 182311 182312", "182320 182321 182322", "$X-qsp", "derive_arm_lock.py",
                       "tools/query-shape-probe/Cargo.lock", '"qsp_cand"', '"qsp_base"',
                       'LABEL=prefreeze-a$SCOPE'):
            self.assertIn(needle, script)

    def test_runner_honours_cell_timeout_and_disk_floor(self):
        text = (SCRIPTS / "run_cf5.py").read_text()
        self.assertIn('cell.get("timeout_s", OBSERVATION_TIMEOUT_S)', text)
        self.assertIn("min_free_disk_gb", text)


#: The root lockfile of the v1.2.0 attempt 4 tooling (knotrel-benchmarks 90c5aec7, knotrel-core
#: 1.1.0 path entry), the lockfile these checks were written against. The root ``Cargo.lock``
#: has followed knotrel-core 1.2.0 since #88, so reading it would test a moving file.
#: Reproduce: ``git show 90c5aec7:Cargo.lock | shasum -a 256``.
A4_TOOLING_LOCK = SCRIPTS / "tests" / "fixtures" / "v120q-attempt4-tooling-Cargo.lock"
A4_TOOLING_LOCK_SHA256 = "3e48d4f8b0708d5ccbe910cd9a87016a41db0e333d6aa0948f19d77efe73f637"


def a4_tooling_lock() -> str:
    data = A4_TOOLING_LOCK.read_bytes()
    assert hashlib.sha256(data).hexdigest() == A4_TOOLING_LOCK_SHA256, "historical lock changed"
    return data.decode()


class ArmLockTest(unittest.TestCase):
    """derive_arm_lock.py and the V1 lock check (v1.2.0 attempt 3, knotrel#210)."""

    def test_fixture_is_the_attempt4_tooling_lock(self):
        lock = a4_tooling_lock()
        core = lock.split('name = "knotrel-core"')[1].split("]")[0]
        self.assertIn('version = "1.1.0"', core)

    def test_nohash_is_the_only_extra_allowed_difference(self):
        import run_p0_aa as p0
        import derive_arm_lock as dl
        lock = a4_tooling_lock()
        with_nohash = dl.derive(lock, "1.1.0", True)
        without = dl.derive(with_nohash, "1.1.0", False)
        self.assertEqual(without, dl.derive(lock, "1.1.0", False))
        self.assertIn('name = "nohash-hasher"', with_nohash)
        self.assertNotIn('name = "nohash-hasher"', without)
        self.assertEqual(p0.derived_lock_disallowed_differences(with_nohash, without), [])
        tampered = with_nohash.replace('version = "0.2.0"\nsource = "registry+https://github.com/rust-lang/crates.io-index"\nchecksum = "2bf5',
                                       'version = "0.2.1"\nsource = "registry+https://github.com/rust-lang/crates.io-index"\nchecksum = "2bf5')
        self.assertTrue(p0.derived_lock_disallowed_differences(tampered, without))

    def test_core_dependency_list_follows_the_arm(self):
        """Attempt 4 (knotrel#215): the candidate's core drops fixedbitset; its stanza goes
        only where nothing else references it, and V1's check disregards only the core line."""
        import run_p0_aa as p0
        import derive_arm_lock as dl
        base_deps = {"fixedbitset", "nohash-hasher", "rustc-hash", "tinyvec"}
        cand_deps = {"rustc-hash", "tinyvec"}
        qsp = (SCRIPTS.parent / "tools/query-shape-probe/Cargo.lock").read_text()
        cand = dl.derive(qsp, "1.1.0", False, cand_deps)
        self.assertNotIn('name = "fixedbitset"', cand)
        self.assertNotIn('name = "nohash-hasher"', cand)
        self.assertEqual(dl.derive(qsp, "1.1.0", True, base_deps), qsp)
        root = a4_tooling_lock()
        base, cand = dl.derive(root, "1.1.0", True, base_deps), dl.derive(root, "1.1.0", False, cand_deps)
        self.assertIn('name = "fixedbitset"', cand)  # petgraph still uses it
        core = cand.split('name = "knotrel-core"')[1].split("]")[0]
        self.assertNotIn('"fixedbitset"', core)
        # The attempt 4 tooling lock follows the candidate; v1.1.0's arm gets fixedbitset back.
        self.assertEqual(cand, root)
        base_core = base.split('name = "knotrel-core"')[1].split("]")[0]
        self.assertIn(' "fixedbitset",', base_core)
        with self.assertRaises(SystemExit):
            dl.derive(root, "1.1.0", False, cand_deps | {"no-such-crate"})
        self.assertEqual(p0.derived_lock_disallowed_differences(base, cand), [])
        bumped = cand.replace('name = "fixedbitset"\nversion = "', 'name = "fixedbitset"\nversion = "9')
        self.assertTrue(p0.derived_lock_disallowed_differences(base, bumped))
        with tempfile.TemporaryDirectory() as tmp:
            manifest = Path(tmp) / "crates" / "knotrel-core"
            manifest.mkdir(parents=True)
            (manifest / "Cargo.toml").write_text(
                "[package]\nname = \"knotrel-core\"\n\n[dependencies]\nrustc-hash.workspace = true\n"
                "tinyvec = \"1\"\n\n[dev-dependencies]\nfixedbitset.workspace = true\n")
            self.assertEqual(dl.core_dependencies(Path(tmp)), cand_deps)


class FollowUpV1Test(unittest.TestCase):
    """FU-V1 (plan 14.9): n = 48 in four extension blocks, interval [r(16), r(33)]."""

    CELLS = ["http_lifecycle_compact_bfs_small", "http_standalone_batch_b256_compact_bfs"]

    def setUp(self):
        import test_analyze_bc_qualification as afix
        self.afix = afix
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def blocks(self, ratios=None, cells=None):
        dirs = []
        for block in range(4):
            d = self.root / f"raw-b{block + 1}"
            for index, cell_id in enumerate(cells or self.CELLS):
                per = (ratios or {}).get(cell_id)
                r = {k: v[12 * block:12 * block + 12] for k, v in per.items()} if per else {self.afix.primary(cell_id): [1.0] * 12}
                self.afix.write_cell(d, cell_id, r, first_pair_id=1000 * (block + 1) + 12 * index, phase="extension")
            dirs.append(d)
        return dirs

    def test_n48_interval_and_coverage(self):
        import math
        import analyze_v120q_fu as fu
        self.assertEqual(fu.PAIRS_PER_CELL, 48)
        self.assertEqual(fu.INTERVAL_RANKS, (16, 33))
        self.assertAlmostEqual(fu.coverage(48, 16), 0.9867, places=4)
        cell = self.CELLS[0]
        values = [1.0 + 0.004 * ((7 * i) % 48 - 24) / 24 for i in range(48)]
        report = fu.analyze(self.blocks({cell: {self.afix.primary(cell): values}}), self.CELLS)
        decided = self.afix.cell_of(report, cell)
        logs = sorted(math.log(v) for v in values)
        self.assertEqual(decided["pairs"], 48)
        self.assertEqual(decided["blocks"], {"block1": 12, "block2": 12, "block3": 12, "block4": 12})
        self.assertAlmostEqual(decided["primary"]["interval_log"][0], logs[15])
        self.assertAlmostEqual(decided["primary"]["interval_log"][1], logs[32])
        self.assertEqual(decided["status"], "PASS")
        self.assertNotIn("extension_required", decided)

    def test_final_ladder(self):
        import analyze_v120q_fu as fu
        cell = self.CELLS[0]
        wide = [1.0 + 0.5 * ((7 * i) % 48 - 24) / 24 for i in range(48)]
        decided = self.afix.cell_of(fu.analyze(self.blocks({cell: {self.afix.primary(cell): wide}}), self.CELLS), cell)
        self.assertEqual(decided["status"], "INCONCLUSIVE_DISCLOSED")
        high = [v * 1.2 for v in wide]
        decided = self.afix.cell_of(fu.analyze(self.blocks({cell: {self.afix.primary(cell): high}}), self.CELLS), cell)
        self.assertEqual(decided["status"], "REGRESSION")
        base = {"primary": {"status": "PASS", "median_exceeds_tolerance": False},
                "supporting": [{"status": "INCONCLUSIVE"}, {"status": "REPORT_ONLY"}]}
        self.assertEqual(fu.final_status(base), "UNRESOLVED")
        base["supporting"][0]["status"] = "PASS"
        self.assertEqual(fu.final_status(base), "PASS")

    def test_refusals(self):
        import analyze_bc_qualification as bc
        import analyze_v120q_fu as fu
        dirs = self.blocks()
        with self.assertRaisesRegex(bc.AnalysisError, "expected 4"):
            fu.analyze(dirs[:3], self.CELLS)
        with self.assertRaisesRegex(bc.AnalysisError, "given twice"):
            fu.analyze([dirs[0], dirs[0], dirs[2], dirs[3]], self.CELLS)
        with self.assertRaisesRegex(bc.AnalysisError, "subset"):
            fu.analyze(dirs, ["http_standalone_batch_b8_compact_bfs"])
        with self.assertRaisesRegex(bc.AnalysisError, "not the follow-up cells"):
            fu.analyze(dirs, self.CELLS[:1])
        with self.assertRaisesRegex(bc.AnalysisError, "launched before block"):
            fu.analyze([dirs[1], dirs[0], dirs[2], dirs[3]], self.CELLS)

    def test_cli_writes_once(self):
        import analyze_v120q_fu as fu
        from unittest import mock
        dirs = self.blocks()
        out = self.root / "fu.json"
        argv = [a for d in dirs for a in ("--block", str(d))] + ["--cells", *self.CELLS, "--output", str(out)]
        with mock.patch.dict(os.environ, {"LIFECYCLE_QUALIFICATION_ROOTS": str(self.root)}), mock.patch("sys.stdout"):
            self.assertEqual(fu.main(argv), 0)
            with self.assertRaises(SystemExit), mock.patch("sys.stderr"):
                fu.main(argv)
        self.assertEqual(json.loads(out.read_text())["pairs_per_cell"], 48)

    def test_collector_seeds_and_cells(self):
        text = (SCRIPTS.parent / "results" / "v1.2.0-qualification" / "run_fu_v1.sh").read_text()
        self.assertIn("3) SEED=182330", text)
        self.assertIn("4) SEED=182430", text)
        self.assertIn("--phase extension", text)
        self.assertIn("for N in 1 2 3 4", text)
        self.assertIn('v1.2.0-RQ$ATTEMPT-FU-V1-Block$N', text)
        # b64 is listed only in attempt 4 (plan section 15.5).
        self.assertIn('[ "$ATTEMPT" = 4 ] || { echo "$C is listed only in attempt 4', text)



class Attempt4Test(unittest.TestCase):
    """Plan section 15: candidate 96c0689 (#215) against v1.1.0, attempt 3's matrix."""

    def test_matrix_differs_from_attempt3_only_in_m1_bound_v1_seeds_and_plan(self):
        a3, a4 = mx.build(cap_hours=9.0, attempt=3), mx.build(cap_hours=9.0, attempt=4)
        self.assertEqual(a4["attempt"], 4)
        self.assertIn("section 15", a4["plan"])
        self.assertEqual((a4["counts"], a4["rules"]), (a3["counts"], a3["rules"]))
        changed = [c4["id"] for c3, c4 in zip(a3["cells"], a4["cells"]) if c3 != c4]
        self.assertEqual(changed, ["M1-large-then-small-t16", "M1-large-then-small-t64", "V1"])
        for cell in a4["cells"]:
            if cell["block"] == "M1":
                rules = {r["name"]: r["max"] for r in cell["absolute"]}
                self.assertEqual(rules, {"retained_scratch_max_bytes": 262144,
                                         "small_query_allocations_max": 25})
        v1 = next(c for c in a4["cells"] if c["id"] == "V1")
        self.assertEqual(v1["seeds"], {"block1": [182410, 182411, 182412],
                                       "block2": [182420, 182421, 182422]})

    def test_attempt3_matrix_is_unchanged(self):
        frozen = (SCRIPTS.parent / "results/v1.2.0-qualification/attempt3/v120q-matrix.json").read_text()
        self.assertEqual(json.dumps(mx.build(cap_hours=9.0, attempt=3), indent=1, sort_keys=True) + "\n", frozen)

    def test_prepare_scope4_stamps_probes_and_smokes_b4(self):
        script = (SCRIPTS.parent / "results/v1.2.0-qualification/prepare_v120q.sh").read_text()
        for needle in ("4) SCOPE=4", "182410 182411 182412", "182420 182421 182422",
                       'PROBES_ENV="PROBES_REV=$TOOLING PROBES_DIRTY=false"',
                       "src/cand/knotrel-benchmarks is dirty",
                       '--out "$CAMP/B4-smoke"', '--expect-probes-rev "$TOOLING"',
                       '--expect-knotrel-rev "$CAND"', "the analyzer refused the probes",
                       'if scope in ("3", "4"):', 'if scope in ("2", "3", "4"):'):
            self.assertIn(needle, script)
        # The smoke runs before the delegated collectors are written, and exits non-zero.
        self.assertLess(script.index('"$CAMP/B4-smoke"'), script.index("# --- Tool map ---"))
        self.assertIn("exit 4", script[script.index('"$CAMP/B4-smoke"'):script.index("# --- Tool map ---")])

    def test_probes_build_takes_the_revision_from_the_environment_only_without_git(self):
        build = (SCRIPTS.parent / "tools/lifecycle-probes/build.rs").read_text()
        body = build[build.index("fn probes_source"):build.index("fn main")]
        self.assertLess(body.index('bench_git(&["rev-parse", "HEAD"])'), body.index('std::env::var("PROBES_REV")'))
        self.assertIn('if rev != "unknown"', body)
        self.assertIn('_ => ("unknown".to_owned(), true)', body)
        self.assertIn("env_rev.len() == 40", body)
        self.assertIn("cargo:rerun-if-env-changed=PROBES_REV", build)

    def test_summary_lists_the_seven_regressions_and_open_items(self):
        m = mx.build(cap_hours=9.0, attempt=4)
        b4 = next(c for c in m["cells"] if c["id"] == "B4")["b4"]
        timing = [{"id": c, "status": "PASS", "interval_pct": [-1, 1]} for c in b4["all"]]
        cf5 = {"cells": {"K3-s2-t1": {"block": "K3", "state": "COMPLETE", "metrics": {
            "latency_p99_ns": {"class": "PASS", "interval_log": [-0.5, -0.4]}}}}}
        v1 = {"cells": [{"cell_id": c, "status": "PASS"} for c in mx.V1_HTTP_CELLS + mx.V1_CORE_CELLS]}
        ev = Attempt3SummaryTest().evaluation(0.6, 0.6)
        s = sm.summarize(m, cf5, v1, ev, {"timing": timing}, q_k4=ev)
        self.assertEqual(s["schema"], "v120q-summary-4")
        regs = {r["item"]: r for r in s["regressions_24c2602"]}
        self.assertEqual(len(regs), 7)
        self.assertEqual(regs["K3-s2-t1/latency_p99_ns"]["outcome_96c0689"], "PASS")
        self.assertEqual(regs["K3-s2-t1/latency_p99_ns"]["interval_96c0689"], [-39.3, -33.0])
        self.assertEqual(regs["K2-d4-1000000/update_ns"]["outcome_96c0689"], "MISSING")
        opens = {o["item"]: o for o in s["open_items_24c2602"]}
        self.assertEqual(len(opens), 5)
        self.assertEqual(opens["B4-http-metrics-ops-compact-bfs-sparse-10000"]["outcome_96c0689"], "PASS")
        self.assertEqual(list(s["q_joint"][0])[:4], ["cell", "96c0689", "24c2602", "977e54d"])
        md = sm.markdown(s)
        self.assertIn("seven REGRESSION items", md)
        self.assertIn("| 96c0689 |", md)


if __name__ == "__main__":
    unittest.main()
