"""Unit tests of the client TLS cost measurement's driver and analysis."""

from __future__ import annotations

import copy
import json
import sys
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import analyze_v190t as analysis  # noqa: E402
import run_v190t as driver  # noqa: E402

SETTINGS = json.loads(driver.SETTINGS.read_text())


def run(case, arm, repetition, p50=100_000, cpu=1.0, late=0):
    """A run that did what its arm says, with the given numbers."""
    calls = SETTINGS["cases"][case]["rate"] * SETTINGS["seconds"]
    opened = calls if case.startswith("new-") else 0
    return {"case": case, "arm": arm, "repetition": repetition, "requests": 1_000_000,
            "cpu_s": cpu, "summary": {
                "wrong": 0, "calls": calls, "connections_opened": opened,
                "connections_resumed": opened if arm == "tls-resumed" else 0,
                "protocol": None if arm == "plain" else "TLSv1_3",
                "latency_ns": {"p50": p50, "p99": 2 * p50}, "send_late_ns": {"p99": late}}}


def every(**tls):
    return [run(r["case"], r["arm"], r["repetition"], **({} if r["arm"] == "plain" else tls))
            for r in driver.schedule(SETTINGS)]


class Schedule(unittest.TestCase):
    def test_every_arm_runs_once_in_each_repetition_with_the_requests_of_its_case(self):
        runs = driver.schedule(SETTINGS)
        self.assertEqual(len({driver.name(r) for r in runs}), len(runs))
        self.assertEqual(Counter(r["repetition"] for r in runs),
                         {r: 12 for r in range(SETTINGS["repetitions"])})
        seeds = {}
        for r in runs:
            seeds.setdefault((r["case"], r["repetition"]), set()).add(r["seed"])
        self.assertTrue(all(len(s) == 1 for s in seeds.values()))
        self.assertEqual(runs, driver.schedule(SETTINGS))

    def test_a_part_of_the_schedule_keeps_its_seeds(self):
        whole = [r for r in driver.schedule(SETTINGS)
                 if r["case"] == "new-200" and r["repetition"] < 2]
        self.assertEqual(whole, driver.schedule(SETTINGS, ["new-200"], 2))


class Analysis(unittest.TestCase):
    def test_the_added_cost_is_the_paired_difference(self):
        results = analysis.analyse(every(p50=150_000, cpu=1.5), SETTINGS)
        tls = results["kept-1000"]["tls"]
        self.assertAlmostEqual(tls["added_p50_us"]["median"], 50)
        self.assertAlmostEqual(tls["added_cpu_us"]["median"], 0.5)
        self.assertNotIn("added_p50_us", results["kept-1000"]["plain"])
        self.assertIn("50 (50 to 50)", analysis.report(results))

    def test_a_late_generator_leaves_no_result(self):
        limit = SETTINGS["max_send_late_p99_ms"] * 1_000_000
        self.assertIn("p50_us", analysis.analyse(every(late=limit), SETTINGS)["new-400"]["tls-full"])
        entry = analysis.analyse(every(late=limit + 1), SETTINGS)["new-400"]["tls-full"]
        self.assertEqual(entry, {"pairs": 0})

    def test_a_run_that_did_something_else_stops_the_analysis(self):
        good = run("new-200", "tls-resumed", 0)
        analysis.check(good, SETTINGS)
        for field, value in (("wrong", 1), ("calls", 1), ("protocol", None),
                             ("connections_opened", 1), ("connections_resumed", 1)):
            bad = copy.deepcopy(good)
            bad["summary"][field] = value
            with self.assertRaises(ValueError, msg=field):
                analysis.check(bad, SETTINGS)


if __name__ == "__main__":
    unittest.main()
