"""Tests of the #15 report generator (scripts/xcomp_report.py). Synthetic analyses only: no
evidence and no product is needed."""

import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import xcomp_report as xr  # noqa: E402

REPO = Path(__file__).resolve().parents[2]


def pair(x, y, cls, window="w1", change=-20.0):
    return {"x": x, "y": y, "class": cls, "change_pct": change, "interval_pct": [change - 5, change + 5],
            "n": 6, "planned": 6, "coverage": 0.969, "flags": [],
            "rounds": [{"round": i, "window": window, "d": 0.0} for i in range(6)]}


def cell(block, dataset, stage, metric, pairs, arms=None, kind="time", scope="pooled", qc="Q+s"):
    return {"block": block, "dataset": dataset, "stage": stage, "query_class": qc, "metric": metric,
            "unit": "us", "kind": kind, "scope": scope, "direction": None, "margin": 0.1,
            "arms": arms or {}, "pairs": pairs}


def analysis(cells, windows=None, statements=None, imports=None, tradeoff=None):
    return {"schema": "xcomp-analysis-2", "cells": cells, "exclusions": [], "insufficient_sample": [],
            "statements": statements or [], "import": imports or [], "g3_sensitivity": [],
            "tradeoff": tradeoff or [],
            "windows": windows or [{"window": "w1", "block": "G1", "dataset": "d", "status": "CONFORMING",
                                    "formal": True, "use": "classified", "observations": 18}]}


def imp(system, dataset="d"):
    v = {"median": 1.0, "n": 3, "range": [0.9, 1.1]}
    return {"system": system, "dataset": dataset, "repetitions": [0, 1, 2], "load_s": v,
            "index_s": {"median": None, "n": 0, "range": None}, "ready_s": v, "first_query_s": v,
            "restart_to_ready_s": v}


class ReportTests(unittest.TestCase):
    def test_section6_keeps_pg_and_neo4j_better_cells_and_drops_knotrel_and_superseded(self):
        a = analysis([
            cell("G1", "d", "M1", "latency_p50_us", [pair("N4J-CY", "K-CF-D", "FASTER"),
                                                    pair("PG-CTE", "K-CF-D", "SLOWER")]),
            cell("K", "d", "R1", "latency_p50_us", [pair("K-BFS-D", "K-CF-D", "FASTER")]),
            cell("G2", "d", "U-B1", "stack_cores_mean", [pair("PG-CTE-U", "K-CF-M", "SMALLER", window="old")]),
        ], windows=[{"window": "w1", "block": "G1", "dataset": "d", "status": "CONFORMING", "formal": True,
                     "use": "classified", "observations": 18},
                    {"window": "old", "block": "G2", "dataset": "d", "status": "CONFORMING", "formal": True,
                     "use": "descriptive (SUPERSEDED, addendum A4)", "observations": 8}])
        rows = xr.section6([("S", a)], [], xr.BETTER)
        self.assertEqual([(r[0], r[1], r[8]) for r in rows], [("G1", "N4J-CY", "FASTER")])
        self.assertIn("unexplained", rows[0][15])

    def test_a_mechanism_needs_a_matching_rule_with_evidence(self):
        a = analysis([cell("G1", "d", "MH", "latency_p95_us", [pair("N4J-CY", "K-CF-D", "FASTER")])])
        rule = {"id": "r", "match": {"arm": "N4J-CY", "stage": "MH", "metric_prefix": "latency"},
                "mechanism": "m", "evidence": ["e"]}
        self.assertEqual(xr.section6([("S", a)], [rule], xr.BETTER)[0][15:], ("m", "e"))
        other = dict(rule, match={"arm": "PG-CTE"})
        self.assertIn("unexplained", xr.section6([("S", a)], [other], xr.BETTER)[0][15])
        with self.assertRaises(ValueError):
            xr.section6([("S", a)], [dict(rule, evidence=[])], xr.BETTER)

    def test_prefer_sentence_comes_from_the_statements(self):
        st = {"block": "G1", "topology": "hub", "arm": "PG-CTE", "reference": "K-CF-D", "cells": 3,
              "classes": {"SLOWER": 3}, "statement": "mixed results"}
        self.assertIn("No statement", xr.s_prefer([("S", analysis([], statements=[st]))]))
        pref = dict(st, statement="prefer reference")
        self.assertIn("1 statements prefer", xr.s_prefer([("S", analysis([], statements=[pref]))]))
        with self.assertRaises(ValueError):
            xr.statement_kind("probably faster")
        counts = xr.t_statement_counts([("S", analysis([], statements=[st]))])
        for kind in xr.STATEMENTS:
            self.assertIn(kind, counts)

    def test_every_class_is_shown_as_emitted(self):
        classes = ["FASTER", "INCONCLUSIVE", "TAIL_LIMITED", "MEMORY_UNVALIDATED", "NOT_EQUIVALENT"]
        a = analysis([cell("G1", "d", "M1", f"m{i}", [pair("PG-CTE", "K-CF-D", c)]) for i, c in enumerate(classes)])
        out = xr.t_classes([("S", a)])
        for c in classes:
            self.assertIn(c, out)
        self.assertIn("| NOT_EQUIVALENT paired cells | 1 |", xr.t_completeness([("S", a)]))

    def test_block_i_table_has_a_scope_for_every_system_and_refuses_an_unknown_one(self):
        a = analysis([], imports=[imp(s) for s in xr.IMPORT_SCOPE])
        scope = xr.t_import_scope([("S", a)])
        self.assertIn("ALREADY LOADED", scope)
        self.assertIn("ALREADY IMPORTED", scope)
        self.assertIn("not comparable", scope)
        self.assertIn("1 (0.9–1.1)", xr.t_import([("S", a)]))
        with self.assertRaises(ValueError):
            xr.t_import([("S", analysis([], imports=[imp("X")]))])

    def test_tradeoff_fills_g1_values_from_another_session_and_labels_them(self):
        g1 = analysis([cell("G1", "d", "R16", "latency_p50_us", [], arms={"PG-CTE": {"median": 5.0}})])
        g3 = analysis([], tradeoff=[{"dataset": "d", "derived": "PGK-F", "rows": [
            {"PG-CTE": None, "PGK-F": {"median": 2.0, "n": 8}, "metric": "latency_p50_us", "query_class": "Q+s",
             "stage": "R16", "unit": "us"},
            {"PG-CTE": None, "PGK-F": {"median": 1.0, "n": 8}, "metric": "lag_p50_ms", "query_class": "-",
             "stage": "L", "unit": "ms"}]}])
        out = xr.t_tradeoff([("S3", g1), ("S5", g3)])
        self.assertIn("PG-CTE 5 (G1, S3)", out)
        self.assertIn("not measured in G1", out)
        self.assertIn("not a like-for-like comparison", out)

    def test_mh_context_counts_client_limited_rounds_from_the_metric_that_carries_the_flag(self):
        def arms(flags):
            return {"PG-CTE": {"median": 5.0, "rounds": [
                {"round": i, "value": 5.0, "window": "w1", **({} if f is None else {"client_limited": f})}
                for i, f in enumerate(flags)]}}

        def mh(ok_flags):
            # As the analyzer emits them: the rounds of throughput_correct_per_s have no flag.
            return [("S", analysis([
                cell("G1", "d", "MH", "throughput_correct_per_s", [], arms=arms([None] * 3), qc="-"),
                cell("G1", "d", "MH", "throughput_ok_per_s", [], arms=arms(ok_flags), qc="-")]))]

        self.assertIn("| 5 | 2/3 |", xr.t_mh_context(mh([True, True, False])))
        self.assertIn("| 5 | 0/3 |", xr.t_mh_context(mh([False] * 3)))
        with self.assertRaises(ValueError):
            xr.t_mh_context(mh([True, None, False]))

    def test_a_pair_without_an_interval_is_rendered(self):
        bare = {"x": "PG-CTE", "y": "K-CF-D", "class": "CLIENT_LIMITED",
                "rounds": [{"round": 0, "window": "w1"}]}
        doc = xr.cells_document([("S", analysis([cell("G1", "d", "M1", "latency_p50_us", [bare])]))])
        self.assertIn("| -/- | - | CLIENT_LIMITED | - |", doc)

    def test_counts_are_exact_integers_and_large_values_readable(self):
        self.assertEqual(xr.count(1070.0), "1,070")
        self.assertEqual(xr.count(None), "-")
        self.assertEqual(xr.num(10223.4), "10,200")
        self.assertEqual(xr.num(1.36e6), "1,360,000")
        self.assertEqual(xr.num(0.0676), "0.0676")

    def test_correctness_reports_largest_round_and_sum(self):
        c = {"block": "G3", "dataset": "d", "stage": "M1", "query_class": "-", "metric": "stale_answers",
             "unit": "count", "pairs": [],
             "arms": {"N4J-GDS": {"rounds": [{"value": 156.0}, {"value": 900.0}, {"value": 14.0}]}}}
        w = dict(c, metric="wrong_answers", arms={"N4J-GDS": {"rounds": [{"value": 0.0}]}})
        out = xr.t_correctness([("S", analysis([c, w]))])
        self.assertIn("| G3 | d | N4J-GDS | 0 | 0 | 900 | 1,070 | 1 |", out)

    def test_summary_counts_directions_and_ratio_of_medians(self):
        def pc(stage, metric, cls, mx, my):
            p = {"x": "N4J-CY", "y": "K-CF-D", "class": cls, "rounds": [{"round": 0, "window": "w1"}]}
            c = cell("G1", "d", stage, metric, [p])
            c["arms"] = {"N4J-CY": {"median": mx}, "K-CF-D": {"median": my}}
            return c
        a = analysis([pc("R1", "latency_p50_us", "SLOWER", 300.0, 100.0),
                      pc("R16", "latency_p50_us", "FASTER", 50.0, 100.0),
                      pc("R16", "latency_p95_us", "TAIL_DESCRIPTIVE", 1.0, 1.0)])
        got = xr.summary_cell([("S", a)], "G1", "N4J-CY", "K-CF-D", xr.TOPICS[0])
        self.assertEqual(got, "K 1 · O 1 · = 0 · ? 0 · n 1; ×1.8 (×0.5 to ×3, 2 cells)")
        self.assertIsNone(xr.summary_cell([("S", a)], "G2", "PG-CTE-U", "K-CF-M", xr.TOPICS[0]))

    def test_render_replaces_an_inline_sentence_and_refuses_a_table_inside_a_line(self):
        self.assertEqual(xr.render("- a <!-- generated:s --> b", {"s": "X."}), "- a X. b\n")
        with self.assertRaises(ValueError):
            xr.render("- a <!-- generated:t --> b", {"t": "| h |\n| --- |"})
        with self.assertRaises(ValueError):
            xr.render("- a <!-- generated:nope --> b", {})

    def test_metric_family_keeps_directions_apart(self):
        self.assertEqual(xr.metric_family("latency_p99_us"), "latency")
        self.assertEqual(xr.metric_family("throughput_ok_per_s"), "throughput")
        self.assertEqual(xr.metric_family("stack_cores_mean"), "stack_cores_mean")

    def test_kd_load_sentence_counts_datasets_slower_than_both_postgresql_arms(self):
        def r(system, d, v):
            x = imp(system, d)
            x["ready_s"] = {"median": v, "n": 3, "range": [v, v]}
            return x
        a = analysis([], imports=[r("K-D", "a", 2.0), r("PG-L", "a", 1.0), r("PG-U", "a", 0.5),
                                  r("K-D", "b", 1.0), r("PG-L", "b", 1.5), r("PG-U", "b", 0.5)])
        out = xr.s_kd_load([("S", a)])
        self.assertIn("on **1 of 2** block I datasets", out)
        self.assertIn("(PG-L, PG-U) on **1 of 2**", out)

    def test_render_replaces_markers_and_refuses_unknown_ones(self):
        self.assertEqual(xr.render("a\n<!-- generated:x -->\nb", {"x": "T"}),
                         "a\n<!-- table x, generated: do not edit -->\nT\nb\n")
        with self.assertRaises(ValueError):
            xr.render("<!-- generated:y -->", {"x": "T"})

    def test_inputs_are_checked_by_hash_and_stay_under_the_root(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "s").mkdir()
            body = json.dumps(analysis([])).encode()
            (root / "s/a.json").write_bytes(body)
            good = {"schema": xr.INPUTS_SCHEMA, "analyses": [
                {"session": "S", "path": "s/a.json", "sha256": hashlib.sha256(body).hexdigest()}]}
            self.assertEqual(xr.load_inputs(good, root)[0][0], "S")
            with self.assertRaises(ValueError):
                xr.load_inputs({**good, "analyses": [dict(good["analyses"][0], sha256="0" * 64)]}, root)
            with self.assertRaises(ValueError):
                xr.load_inputs({**good, "analyses": [dict(good["analyses"][0], path="../a.json")]}, root)

    def test_rendering_is_deterministic_and_check_detects_drift(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            body = json.dumps(analysis([cell("G1", "d", "M1", "latency_p50_us",
                                             [pair("N4J-CY", "K-CF-D", "FASTER")])],
                                       imports=[imp("PG-L")])).encode()
            (root / "a.json").write_bytes(body)
            (root / "in.json").write_text(json.dumps({"schema": xr.INPUTS_SCHEMA, "analyses": [
                {"session": "S", "path": "a.json", "sha256": hashlib.sha256(body).hexdigest()}]}))
            (root / "m.json").write_text(json.dumps({"schema": xr.MECHANISMS_SCHEMA, "rules": []}))
            (root / "src.md").write_text("# R\n<!-- generated:section6 -->\n<!-- generated:import -->\n")
            argv = ["--inputs", str(root / "in.json"), "--root", str(root), "--source", str(root / "src.md"),
                    "--mechanisms", str(root / "m.json"), "--out-report", str(root / "R.md"),
                    "--out-cells", str(root / "C.md")]
            self.assertEqual(xr.main(argv), 0)
            first = (root / "R.md").read_text()
            self.assertEqual(xr.main(argv + ["--check"]), 0)
            self.assertEqual(xr.main(argv), 0)
            self.assertEqual((root / "R.md").read_text(), first)
            (root / "R.md").write_text(first + "edit\n")
            self.assertEqual(xr.main(argv + ["--check"]), 1)

    def test_formal_time_sums_formal_windows_only(self):
        times = {"windows": [
            {"session": "S2", "window": "f-a", "formal": True, "start_unix": 0, "end_unix": 3600},
            {"session": "S2", "window": "smoke", "formal": False, "start_unix": 0, "end_unix": 7200},
            {"session": "S3", "window": "f-b", "formal": True, "start_unix": 0, "end_unix": 1800}]}
        out = xr.t_formal_time(times)
        self.assertIn("1.50 h of the 30 h cap; 28.50 h left", out)
        self.assertIn("**1.50 h of the 30 h cap**", xr.s_formal_total(times))
        with tempfile.TemporaryDirectory() as d:
            w = Path(d) / "S" / "windows" / "f-x"
            w.mkdir(parents=True)
            (w / "window.json").write_text(json.dumps({"status": "COMPLETE", "start_unix": 10, "end_unix": 70}))
            got = xr.collect_times(Path(d), ["S"])["windows"][0]
            self.assertEqual((got["window"], got["formal"], got["minutes"]), ("f-x", True, 1.0))

    def test_identities_and_seeds_come_from_the_records(self):
        camp = REPO / "results/ext-connectivity-v1.7.0"
        freeze = json.loads((camp / "FREEZE.json").read_text())
        addenda = json.loads((camp / "FREEZE-ADDENDA.json").read_text())
        order = json.loads((camp / "addendum-a4/ORDER-A4.json").read_text())
        ids = xr.t_identities(freeze, addenda)
        self.assertIn(freeze["core"]["commit"], ids)
        self.assertIn("addendum A7", ids)
        seeds = xr.t_seeds(freeze, order)
        self.assertIn(str(freeze["windows"][0]["seed"]), seeds)
        self.assertIn("f-k-hub-100000-q4", seeds)

    def test_the_repository_mechanism_rules_cite_evidence(self):
        path = REPO / "results/ext-connectivity-v1.7.0/report/MECHANISMS.json"
        if not path.exists():
            self.skipTest("no report directory on this branch")
        rules = json.loads(path.read_text())
        self.assertEqual(rules["schema"], xr.MECHANISMS_SCHEMA)
        for rule in rules["rules"]:
            self.assertTrue(rule.get("evidence"), rule.get("id"))


if __name__ == "__main__":
    unittest.main()
