"""Unit tests of the 1.9.0 comparison's report (``xcomp_v190_report.py``), on synthetic cells."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import xcomp_report as xr  # noqa: E402
import xcomp_v190_report as r  # noqa: E402


def cell(block, x, cls, interval, metric="latency_p50_us", y="K-CF-D", n=6, qc="Q+s"):
    arm = {"median": 1.0, "interval": [1.0, 1.0]}
    return {"block": block, "dataset": "d", "stage": "M1", "query_class": qc, "metric": metric, "unit": "us",
            "margin": 0.1, "scope": "pooled", "arms": {x: arm, y: arm},
            "pairs": [{"x": x, "y": y, "class": cls, "change_pct": sum(interval) / 2, "interval_pct": interval, "n": n,
                       "planned": 6, "coverage": 0.9, "flags": [], "rounds": []}]}


def analyses(*cells):
    return [("S", {"cells": list(cells), "windows": []})]


class Side(unittest.TestCase):
    def check(self, interval, expected, metric="latency_p50_us"):
        c = cell("G1", "PG-CTE", "INCOMPLETE", interval, metric)
        self.assertEqual(r.side(c, c["pairs"][0]), expected)

    def test_the_whole_interval_must_be_beyond_the_margin(self):
        self.check([-30, -20], "x")
        self.check([20, 30], "y")
        self.check([-30, -5], None)
        self.check([5, 30], None)
        self.check([-9.5, -9.2], "x")  # below 1/1.1 = -9.09 %

    def test_more_throughput_is_better(self):
        self.check([20, 30], "x", "throughput_ok_per_s")
        self.check([-30, -20], "y", "update_ops_per_s")


class Tables(unittest.TestCase):
    OLD = {("d M1 Q+s latency_p50_us", "N4J-CY"): "FASTER", ("d M1 Q+s latency_p50_us", "PG-CTE"): "SLOWER"}

    def test_only_cells_unfavourable_to_1_7_0_are_followed(self):
        text = r.t_against_170(analyses(cell("G1", "N4J-CY", "SLOWER", [20, 30]), cell("G1", "PG-CTE", "FASTER", [-30, -20])),
                               self.OLD)
        self.assertIn("| d | N4J-CY | 1 | 1 | 0 | 0 | 0 | 0 |", text)
        self.assertNotIn("PG-CTE", text)

    def test_every_better_cell_is_listed_and_versions_are_apart(self):
        text = r.t_better(analyses(cell("G1", "PG-CTE", "FASTER", [-30, -20]),
                                   cell("V", r.PREVIOUS, "FASTER", [-30, -20])), self.OLD)
        self.assertEqual(text.count("latency_p50_us"), 1)
        self.assertIn("| SLOWER |", text)

    def test_a_regression_would_be_counted_and_listed(self):
        a = analyses(cell("V", r.PREVIOUS, "FASTER", [-30, -20]), cell("V", r.PREVIOUS, "SLOWER", [20, 30]))
        self.assertIn("| d | 2 | 1 | 0 | 0 | 1 | 0 |", r.t_versions(a))
        self.assertEqual(r.t_versions_lower(a).count("FASTER"), 1)

    def test_cells_without_a_round_are_described(self):
        a = analyses(cell("G1", "PG-CTE", "INCOMPLETE", [-30, -20], n=5))
        self.assertIn("| d | PG-CTE | 1 | 0 | 1 | 0 |", r.t_missing_round(a))
        self.assertIn("5/6", r.t_missing_round_better(a))


class Inputs(unittest.TestCase):
    def test_the_published_cells_of_1_7_0_are_read(self):
        old = r.old_classes(r.OLD_CELLS.read_text())
        self.assertEqual(sum(c in xr.BETTER for c in old.values()), 136)

    def test_a_load_whose_first_query_timed_out_is_recorded(self):
        with tempfile.TemporaryDirectory() as d:
            for i, outcome in enumerate(("timeout", "ok")):
                unit = Path(d) / f"windows/p-i-rep1/obs/{i}"
                unit.mkdir(parents=True)
                (unit / "import.json").write_text(json.dumps({
                    "system": "PG-L", "dataset": "g", "load_s": 1, "index_s": 2, "ready_s": 3,
                    "first_query": {"outcome": outcome, "latency_s": 2.0}}))
            units = r.collect_timeouts(Path(d))["units"]
        self.assertEqual([u["source"] for u in units], ["windows/p-i-rep1/obs/0/import.json"])
        self.assertIn("no answer within 2 s", r.t_import([("S", {"import": []})], {"units": units}))


if __name__ == "__main__":
    unittest.main()
