"""Tests of the v1.3.0 qualification tooling: the matrix (scripts/v130q_matrix.py), the
per-cell pair counts of run_cf5.py and analyze_cf5.py, and the N1 runner
(scripts/run_v130q_snapshot.py) without a server."""

from __future__ import annotations

import copy
import json
import math
import os
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SCRIPTS))
os.environ["LIFECYCLE_QUALIFICATION_ROOTS"] = os.pathsep.join(
    filter(None, [os.environ.get("LIFECYCLE_QUALIFICATION_ROOTS"), tempfile.gettempdir()]))
import analyze_cf5 as an  # noqa: E402
import run_cf5  # noqa: E402
import run_v130q_snapshot as n1  # noqa: E402
import v130q_matrix as vm  # noqa: E402

ROOT = SCRIPTS.parent
V120_A4 = ROOT / "results" / "v1.2.0-qualification" / "attempt4" / "v120q-matrix.json"


class MatrixTest(unittest.TestCase):
    def setUp(self):
        self.matrix = vm.build()
        self.cells = {c["id"]: c for c in self.matrix["cells"]}

    def test_v2_cells_are_the_v120_cells_with_the_new_reference(self):
        old = [c for c in json.loads(V120_A4.read_text())["cells"] if c["block"] == "V2"]
        new = [c for c in self.matrix["cells"] if c["block"] == "V2"]
        self.assertEqual(len(new), 6)
        for a, b in zip(old, new):
            a, b = copy.deepcopy(a), copy.deepcopy(b)
            self.assertEqual(b.pop("reference"), "v1.2.0")
            a.pop("reference")
            self.assertEqual(a, b)
            self.assertNotIn("pairs", b)

    def test_n_cells_have_12_pairs_and_their_interval(self):
        n_cells = [c for c in self.matrix["cells"] if c["block"] in ("N2", "N3")]
        self.assertEqual([c["block"] for c in n_cells], ["N2", "N3"])
        for cell in n_cells:
            self.assertEqual(cell["pairs"], 12)
            self.assertEqual(cell["interval_order_statistics"], [3, 10])
            self.assertAlmostEqual(cell["coverage"], 0.9614, places=4)
            self.assertEqual(cell["check"], {"path": "errors", "equals": 0})
            self.assertEqual({a["tool"] for a in cell["arms"].values()}, {"contention_cand"})
            self.assertEqual(cell["rule"], "regression")
            self.assertEqual(cell["metrics"][:2], vm.cf5.MREG_METRICS)
        n2, n3 = n_cells
        self.assertEqual(len(n2["metrics"]), 2)
        # N3 reports RSS per arm, with no threshold (amendment 1).
        self.assertEqual(n3["metrics"][2]["path"], "server_rss_kib")
        self.assertTrue(n3["metrics"][2]["descriptive"])
        self.assertIsNone(n3["metrics"][2]["margin"])

    def test_no_cell_addresses_a_graph_resource(self):
        # Amendment 1: no per-graph data route in knotrel 1.3, so no route cell.
        text = json.dumps(self.matrix)
        self.assertNotIn("--target-graph", text)
        self.assertNotIn("graph-route", text)

    def test_coverage_formula(self):
        self.assertAlmostEqual(vm.order_statistic_coverage(24, 7, 18), 0.9773, places=4)
        self.assertAlmostEqual(vm.order_statistic_coverage(12, 2, 11), 0.9937, places=4)
        self.assertAlmostEqual(vm.order_statistic_coverage(6, 1, 6), 1 - 2 / 64)

    def test_arms_differ_only_by_the_declared_options(self):
        base = vm.cf5.mreg_arm("contention_cand", vm.base_cell(), "compact-bfs")["args"]
        n2 = next(c for c in self.matrix["cells"] if c["block"] == "N2")
        self.assertEqual(n2["arms"]["ref"]["args"],
                         base + ["--identity-headers", "knotrel-qualification"])
        self.assertEqual(n2["arms"]["cf"]["args"],
                         base + ["--identity-headers", "knotrel-qualification",
                                 "--server-env", "KNOTREL_AUTH=gateway-identity"])
        (idle,) = [c for c in self.matrix["cells"] if c["block"] == "N3"]
        self.assertEqual(idle["arms"]["cf"]["args"], base + ["--idle-graphs", "64"])
        self.assertEqual(idle["arms"]["ref"]["args"], base + ["--idle-graphs", "0"])
        for arm, count in (("cf", 64), ("ref", 0)):
            for name in ("idle_graphs_created", "idle_graphs_listed", "idle_graphs_verified"):
                self.assertIn({"line": "kind=setup", "path": name, "equals": count},
                              idle["arms"][arm]["checks"])
        # The arms check what the server ran with.
        self.assertIn({"line": "kind=setup", "path": "server_authentication",
                       "equals": "gateway-identity"}, n2["arms"]["cf"]["checks"])
        self.assertIn({"line": "kind=setup", "path": "server_authentication", "equals": None},
                      n2["arms"]["ref"]["checks"])

    def test_placeholder_cap_and_block_order(self):
        self.assertEqual(self.matrix["cap"], "unset")
        self.assertEqual(vm.build(3.5)["rules"]["cap_hours"], 3.5)
        self.assertEqual(self.matrix["rules"]["block_order"], [["V2"], ["N2", "N3"]])
        with self.assertRaises(SystemExit):
            vm.build(0)


class PerCellPairsTest(unittest.TestCase):
    def test_schedule_gives_each_cell_its_pairs_balanced(self):
        matrix = vm.build()
        counts = run_cf5.cell_pair_counts(matrix["cells"], None)
        steps = run_cf5.schedule(matrix["cells"], 42, 24, 2, run_cf5.block_order(matrix),
                                 counts)
        for cell in matrix["cells"]:
            measured = [s for s in steps if s.get("cell") == cell["id"] and not s["warmup"]]
            warm = [s for s in steps if s.get("cell") == cell["id"] and s["warmup"]]
            self.assertEqual(len(measured), cell.get("pairs", 24))
            self.assertEqual(sum(s["cf_first"] for s in measured), cell.get("pairs", 24) // 2)
            self.assertEqual(len(warm), 2)

    def test_preparatory_pairs_override_every_cell(self):
        self.assertEqual(set(run_cf5.cell_pair_counts(vm.build()["cells"], 1).values()), {1})

    def test_without_cell_pairs_the_schedule_is_unchanged(self):
        matrix = json.loads(V120_A4.read_text())
        order = run_cf5.block_order(matrix)
        counts = run_cf5.cell_pair_counts(matrix["cells"], None)
        self.assertEqual(set(counts.values()), {24})
        self.assertEqual(run_cf5.schedule(matrix["cells"], 9, 24, 2, order),
                         run_cf5.schedule(matrix["cells"], 9, 24, 2, order, counts))

    def test_analyzer_uses_the_cell_interval_and_descriptive_metric(self):
        cell = {"id": "N", "rule": "regression", "pairs": 12,
                "interval_order_statistics": [3, 10],
                "metrics": [{"name": "rps", "margin_kind": "throughput", "margin": 0.10,
                             "direction": "higher_is_better"},
                            dict(vm.RSS_METRIC, name="rss")]}
        pairs = [{"cf": {"metrics": {"rps": 100.0, "rss": 2000 + i}},
                  "ref": {"metrics": {"rps": 100.0 + i, "rss": 1000}}} for i in range(12)]
        out = an.classify_paired(cell, pairs)
        result = out["rps"]
        ratios = sorted(math.log((100.0 + i) / 100.0) for i in range(12))
        self.assertEqual(result["interval_log"], [ratios[2], ratios[9]])
        self.assertEqual(result["class"], "PASS")
        self.assertEqual(result["median_difference"], 100.0 - 105.5)
        rss = out["rss"]
        self.assertEqual(rss["class"], "DESCRIPTIVE")
        self.assertEqual((rss["cf_median"], rss["ref_median"]), (2005.5, 1000))
        self.assertEqual(rss["median_difference"], 1005.5)
        self.assertIn("interval_log", rss)
        self.assertEqual(an.classify_paired(cell, pairs[:11])["rps"]["class"], "INCOMPLETE")
        # A cell without its own pairs keeps the 24-pair rule and publishes no difference.
        del cell["pairs"]
        out = an.classify_paired(cell, pairs)
        self.assertEqual(out["rps"]["class"], "INCOMPLETE")
        self.assertNotIn("median_difference", out["rps"])


class SnapshotRunnerTest(unittest.TestCase):
    def test_sparse_graph_matches_the_lifecycle_probes_generator(self):
        # Reference values from tools/lifecycle-probes `generate(Topology::Sparse, n, seed)`
        # (same algorithm compiled in Rust, FNV-1a 64 of the endpoints in order).
        edges = n1.sparse_graph(10_000, n1.GRAPH_SEED)
        self.assertEqual(len(edges), 19_991)
        self.assertEqual(n1.edges_fingerprint(edges), "a8b0ba46d6b3413f")
        edges = n1.sparse_graph(100_000, n1.GRAPH_SEED)
        self.assertEqual(len(edges), 199_994)
        self.assertEqual(n1.edges_fingerprint(edges), "2e8aab0047a9bbe3")

    def test_oracle_follows_components(self):
        roots = n1.components(5, [(0, 1), (1, 2), (3, 4)])
        self.assertEqual(roots[0], roots[2])
        self.assertNotEqual(roots[0], roots[3])
        for a, b, connected in n1.oracle_pairs(5, roots, 50, 1):
            self.assertEqual(connected, ({a, b} <= {0, 1, 2}) or ({a, b} <= {3, 4}))

    def test_schedule_is_balanced_and_frozen(self):
        steps = n1.schedule(n1.ENGINES, 6)
        self.assertEqual(steps, n1.schedule(n1.ENGINES, 6))
        self.assertEqual(len(steps), 24)
        for engine in n1.ENGINES:
            mine = [s for s in steps if s["engine"] == engine]
            self.assertEqual([s["pair"] for s in mine], list(range(6)))
            self.assertEqual(sum(s["order"][0] == "restore" for s in mine), 3)
        for index in range(6):
            self.assertEqual(sorted(s["engine"] for s in steps if s["pair"] == index),
                             sorted(n1.ENGINES))

    def test_separation_pairs_detect_merged_components(self):
        roots = n1.components(6, [(0, 1), (2, 3)])  # {0,1} {2,3} {4} {5}
        self.assertEqual(n1.separation_pairs(roots), [(0, 2, False), (2, 4, False),
                                                      (4, 5, False)])

    def test_equivalence_gate_compares_every_arm_with_the_source(self):
        oracle = [(0, 1, True), (0, 2, False)]
        source = dict(n1.expected_state(3, 1, oracle), oracle_pairs=2)
        same = {"gate": dict(source)}
        n1.gate_equivalence(source, {"restore": same, "rebuild": same}, "t")
        for key, value in (("source_position", "p1"), ("edge_count", 0),
                           ("oracle_sha256", n1.answers_digest([True, True])),
                           ("sync_status", "catching_up")):
            other = {"gate": dict(source, **{key: value})}
            with self.assertRaises(n1.GateFailure):
                n1.gate_equivalence(source, {"restore": same, "rebuild": other}, "t")

    def test_import_body_is_valid_json(self):
        head, tail = n1.import_parts(3, [(0, 1)])
        body = json.loads(head + b"srv-x" + tail)
        self.assertEqual(body["mode"], "create_only")
        self.assertEqual(body["instance_id"], "srv-x")
        self.assertEqual(body["nodes"], ["0", "1", "2"])
        self.assertEqual(body["edges"], [{"source": "0", "target": "1"}])
        self.assertEqual(body["source_position"], n1.SOURCE_POSITION)

    def test_summary_ranges_and_ratio_interval(self):
        records = []
        for pair in range(6):
            records.append({"engine": "ett", "pair": pair, "kind": "snapshot",
                            **{m: 10 + pair for m in n1.SNAPSHOT_METRICS}})
            records.append({"engine": "ett", "pair": pair, "kind": "restore",
                            "catching_up_ns": 5, "ready_ns": 100 + pair,
                            "equivalent_to_source": True})
            records.append({"engine": "ett", "pair": pair, "kind": "rebuild",
                            "import_ns": 1, "ready_ns": 200, "equivalent_to_source": True})
        out = n1.summarize(records, ["ett"])["ett"]
        self.assertEqual(out["snapshot_wall_ns"], {"n": 6, "median": 12.5, "range": [10, 15]})
        ratio = out["restore_over_rebuild_ready"]
        self.assertEqual(ratio["interval"], [0.5, 105 / 200])
        self.assertAlmostEqual(ratio["coverage"], 1 - 2 / 64)
        unverified = [dict(r, equivalent_to_source=False) if r["pair"] == 0 else r
                      for r in records]
        self.assertEqual(n1.summarize(unverified, ["ett"])["ett"]["pairs"], 5)
        short = n1.summarize(records[:6], ["ett"])["ett"]["restore_over_rebuild_ready"]
        self.assertIsNone(short["interval"])
        self.assertEqual(short["n"], 2)


if __name__ == "__main__":
    unittest.main()
