"""Unit tests of the v1.9.0 replication campaign's driver and analysis."""

from __future__ import annotations

import doctest
import json
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import analyze_v190r as analysis  # noqa: E402
import run_v190r as driver  # noqa: E402
import v190r_lab as lab  # noqa: E402

SETTINGS = {"seed": 1, "sizes": [100, 1000], "runs": 10, "copy_runs": 5, "blocks": 3,
            "drain_runs": 5, "writers": 16, "rates": {"1": [1, 2, 3], "64": [1, 2, 3]}}


class Doctests(unittest.TestCase):
    def test_all(self):
        for module in (lab, driver, analysis):
            self.assertEqual(doctest.testmod(module).failed, 0)


class Schedule(unittest.TestCase):
    def test_every_run_is_there_once_and_the_seed_fixes_the_order(self):
        runs = driver.schedule(SETTINGS)
        self.assertEqual(Counter(run["kind"] for run in runs), {
            "main": 80, "single": 40, "copy": 30, "promotion": 18, "move": 24, "drain": 5})
        self.assertEqual(len({run["id"] for run in runs}), len(runs))
        self.assertEqual(runs, driver.schedule(SETTINGS))
        self.assertNotEqual(runs, driver.schedule({**SETTINGS, "seed": 2}))

    def test_a_kind_does_not_depend_on_the_others(self):
        every = [run for run in driver.schedule(SETTINGS) if run["kind"] == "move"]
        self.assertEqual(every, driver.schedule(SETTINGS, ["move"]))

    def test_the_versions_take_turns_to_go_first(self):
        runs = [run for run in driver.schedule(SETTINGS, ["single"]) if run["size"] == 100]
        first = [run["version"] for run in runs[::2]]
        self.assertEqual(first, ["1.8.0", "1.9.0"] * 5)

    def test_loads(self):
        names = [load["name"] for load in driver.loads(SETTINGS)]
        self.assertEqual(len(set(names)), 10)

    def test_attempts(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "runs.jsonl"
            path.write_text("".join(json.dumps(line) + "\n" for line in (
                {"id": "a", "error": "x"}, {"id": "a", "result": 1}, {"id": "b", "error": "x"})))
            self.assertEqual(driver.finished(path), {"a": driver.ATTEMPTS, "b": 1})


def load(name, p50, late=False, missing=0):
    kind = {"latency_ns": {"n": 9, "p50": p50 * 1e6, "p99": 2 * p50 * 1e6}, "calls_per_s": 5.0,
            "not_sent": 0, "calls": 9, "ok": 9}
    return {"load": {"name": name}, "late": late, "summary": {"kinds": {"write": kind}},
            "check": {"acked": 10, "missing": missing}, "internal_bytes": 1000,
            "usage": {"n1": {"cpu_s": 0.01, "disk_written": 100},
                      "n2": {"cpu_s": 0.01, "disk_written": 100}}}


def record(kind, run, result, **values):
    return {"kind": kind, "id": f"{kind}-{run}-{values}", "run": run, "result": result,
            "attempt": 1, "host": {"nonconforming": False}, **values}


def single(slower, late=()):
    names = [entry["name"] for entry in driver.loads(SETTINGS)]
    return [record("single", run, {"loads": [
        load(name, 2.0 * (slower if version == "1.9.0" else 1.0), late=name in late)
        for name in names]}, size=100, version=version)
        for run in range(1, 11) for version in ("1.8.0", "1.9.0")]


class Analysis(unittest.TestCase):
    one = {**SETTINGS, "sizes": [100]}

    def outcome(self, records):
        return analysis.Results(records, self.one).all()

    def test_interval(self):
        got = analysis.interval([1, 2, 3, 4, 5], "seed")
        self.assertEqual((got["n"], got["median"]), (5, 3))
        self.assertTrue(1 <= got["low"] <= 3 <= got["high"] <= 5)
        self.assertEqual(got, analysis.interval([1, 2, 3, 4, 5], "seed"))
        self.assertIsNone(analysis.interval([], "seed"))

    def test_g3(self):
        self.assertIs(self.outcome(single(1.04))["criteria"]["G3"], True)
        self.assertIs(self.outcome(single(1.06))["criteria"]["G3"], False)
        self.assertIsNone(self.outcome([])["criteria"]["G3"])

    def test_a_late_load_has_no_result(self):
        out = self.outcome(single(1.0, late=("b1-low",)))
        row = out["single"]["100 1.9.0"]["b1-low"]
        self.assertEqual(row, {"used": 0, "of": 10})
        self.assertNotIn("b1-low", out["against_1_8"]["100"])
        self.assertIs(out["criteria"]["G3"], True)

    def test_each_write_carries_the_cost_of_every_node(self):
        values = analysis.load_values(load("b1-low", 1.0))
        self.assertAlmostEqual(values["cpu_ms_per_write"], 2.0)
        self.assertEqual(values["internal_bytes_per_write"], 100)

    def promotions(self, config, **values):
        q = {"ms": 5.0, "from_kill_ms": 9.0, "acked": 10, "missing": 0, "reported": 0,
             "unanswered_at_kill": 4, **values}
        return [record("promotion", 1, {"repetitions": [q]}, size=100, config=config)]

    def test_g1(self):
        self.assertIs(self.outcome(self.promotions("sync-1"))["criteria"]["G1"], True)
        self.assertIs(self.outcome(self.promotions("sync-1", missing=1))["criteria"]["G1"],
                      False)
        # A forced promotion at level `leader` may lose writes: that is G2.
        self.assertIsNone(self.outcome(self.promotions("leader-1", missing=1))["criteria"]["G1"])

    def test_g2(self):
        for missing, reported, met in ((0, 0, True), (3, 3, True), (3, 7, True), (3, 8, False),
                                       (3, 2, False)):
            out = self.outcome(self.promotions("leader-1", missing=missing, reported=reported))
            self.assertIs(out["criteria"]["G2"], met, (missing, reported))

    def test_failed_attempts_are_listed_and_not_counted(self):
        broken = {**record("drain", 1, None), "error": "x"}
        out = self.outcome([broken])
        self.assertEqual(len(out["failed_attempts"]), 1)
        self.assertIsNone(out["drain"]["ms"])

    def test_text(self):
        text = analysis.markdown(self.outcome(single(1.0) + self.promotions("sync-1")))
        self.assertIn("| G3 | met |", text)


if __name__ == "__main__":
    unittest.main()
