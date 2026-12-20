"""Unit tests of the formal plan and specification generator (``xcomp_freeze_specs.py``)."""
import collections
import json
import sys
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import xcomp_freeze_specs as fs  # noqa: E402

S0 = json.loads(fs.RATES_S0.read_text())
R4 = json.loads(fs.RATES_R4.read_text())


class RateTests(unittest.TestCase):
    def test_every_published_rate_is_reproduced(self):
        rates = fs.load_rates(S0, R4)  # raises on any difference
        self.assertEqual(rates[("G1", "sparse-d4-100000")]["R_low_W2"], 28)  # 28.5 -> 28 (half to even)
        self.assertEqual(rates[("G1-R", "snap-roadpa-1m")]["R_low_W1"], 4)  # 4.5 -> 4

    def test_one_million_cells_use_the_arms_that_hold_a_rate(self):
        rates = fs.load_rates(S0, R4)
        # The S1 smoke of hub 1M ran these rates (NIGHT d1); PG-CTE holds none (r3, A5).
        self.assertEqual(rates[("G1", "hub-1000000")],
                         {"R_low_W1": 3500, "R_low_W2": 383, "R_low_u": 228, "R_high": 10208})
        self.assertEqual(rates[("G1", "sparse-d4-1000000")],
                         {"R_low_W1": 3500, "R_low_W2": 319, "R_low_u": 192, "R_high": 7244})

    def test_a_published_null_stays_null_outside_the_r3_case(self):
        rates = fs.load_rates(S0, R4)
        self.assertIsNone(rates[("G3", "hub-100000")]["R_high"])  # G3 has no MH stage
        self.assertEqual(rates[("G1", "hub-1000000")]["R_low_W1"], 3500)  # filled: PG-CTE holds none

    def test_a_changed_published_rate_is_refused(self):
        bad = json.loads(json.dumps(S0))
        bad["groups"]["G1"]["hub-100000"]["rates"]["R_low_W1"] = 13
        with self.assertRaises(SystemExit):
            fs.load_rates(bad, R4)

    def test_half_even(self):
        self.assertEqual(fs.half_even(Fraction(455, 2)), 228)
        self.assertEqual(fs.half_even(Fraction(9, 2)), 4)


class PlanTests(unittest.TestCase):
    rates = {"R_low_W1": 3500, "R_low_W2": 383, "R_low_u": 228, "R_high": 10208}

    def test_g1_pg_cte_matches_the_smoke_plan_but_for_the_open_loop_length(self):
        smoke = Path("/Users/rt/workspace/knotrel/evidence/ext-connectivity-v1.7.0/s1-2026-12-19/specs/"
                     "plan-smoke-g1-hub1m-PG-CTE.json")
        plan = fs.plan_for("G1", "PG-CTE", self.rates, 20)
        names = [s["name"] for s in plan["stages"]]
        self.assertEqual(names, ["warmup", "R1", "R1-P2", "R16", "R16-P2", "U-B1", "U-B16", "U-B256",
                                 "U-bridge", "M1", "M1-P2", "M2", "M3", "MH"])
        if smoke.is_file():  # on the qualification host only
            self.assertEqual(plan, json.loads(smoke.read_text()))

    def test_fallback_shortens_only_open_loop_stages(self):
        p20 = fs.plan_for("G1", "K-CF-D", self.rates, 20)["stages"]
        p15 = fs.plan_for("G1", "K-CF-D", self.rates, 15)["stages"]
        for a, b in zip(p20, p15):
            if a["mode"] == "open":
                self.assertEqual((a["duration_s"], b["duration_s"]), (20, 15))
            else:
                self.assertEqual(a, b)

    def test_other_blocks(self):
        g3 = fs.plan_for("G3", "PGK-F", {"R_low_W1": 4142, "R_low_W2": 629}, 20)["stages"]
        self.assertEqual([s["name"] for s in g3], ["warmup", "R16", "M1", "M2", "L"])
        self.assertTrue(g3[2]["markers"] and g3[3]["markers"])
        self.assertEqual((g3[4]["mode"], g3[4]["trace_stage"], g3[4]["duration_s"]), ("backlog", "L-queries", 60))
        k = fs.plan_for("K", "K-BFS-D", {"R_low_W2": 310}, 20)["stages"]
        self.assertEqual([s["name"] for s in k][-1], "M2")
        with self.assertRaises(SystemExit):  # a G1 cell without a rate
            fs.plan_for("G1", "K-CF-D", {"R_low_W1": None}, 20)


class GenerateTests(unittest.TestCase):
    files = fs.generate(S0, R4)

    def windows(self):
        return self.files["ORDER.json"]["windows"]

    def test_matrix_and_fallback_scope(self):
        w = self.windows()
        self.assertEqual(collections.Counter(x["matrix_block"] for x in w),
                         {"G1": 8, "G1-R": 3, "K": 3, "G2": 2, "G3": 4, "I": 3})
        self.assertEqual({x["status"] for x in w}, {"candidate"})
        for x in w:
            if x["matrix_block"] == "I":
                continue
            fifteen = (x["matrix_block"], x["dataset"]) in fs.FALLBACK_15S
            self.assertEqual(x["open_loop_s"], 15 if fifteen else 20)
            self.assertFalse(x["dataset"].endswith("-100000") and fifteen)  # A5, R5-3: 20 s at 100k

    def test_g1_orders_are_balanced(self):
        for x in self.windows():
            if x["matrix_block"] not in ("G1", "G1-R"):
                continue
            pos = collections.Counter((o["arm"], o["position"]) for o in x["order"])
            self.assertEqual(set(pos.values()), {2})  # each arm in each position twice
            self.assertEqual(len(x["order"]), 18)

    def test_two_arm_orders(self):
        for x in self.windows():
            if x["matrix_block"] in ("K", "G2", "G3"):
                arms = [o["arm"] for o in x["order"]]
                self.assertEqual(len(arms), x["rounds"])
                self.assertEqual(arms[0], arms[3])  # ABBA
                self.assertEqual(arms[1], arms[2])

    def test_block_i_windows(self):
        windows = [x for x in self.windows() if x["matrix_block"] == "I"]
        self.assertEqual([x["window"] for x in windows], ["f-i-rep1", "f-i-rep2", "f-i-rep3"])
        for r, x in enumerate(windows):
            spec = self.files[f"specs/{x['window']}.json"]
            self.assertEqual((spec["block"], spec["repetition"], spec["plans"]), ("I", r, {}))
            self.assertEqual(spec["datasets"], list(fs.IMPORT_DATASETS))
            self.assertEqual(len(fs.IMPORT_DATASETS), 8)
            self.assertEqual(len(x["order"]), 56)
            self.assertEqual(x["order"][0]["arm"], list(fs.rw.IMPORT_SYSTEMS)[r % 7])

    def test_seeds_differ_and_specs_point_at_their_plans(self):
        seeds = [x["seed"] for x in self.windows() if x["matrix_block"] != "I"]
        self.assertEqual(len(set(seeds)), len(seeds))
        for rel, v in self.files.items():
            if rel.startswith("specs/f-"):
                for arm, plan in v["plans"].items():
                    self.assertIn(plan, self.files)
                self.assertTrue(v["formal"])

    def test_output_is_deterministic(self):
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            self.assertEqual(fs.write(Path(a), fs.generate(S0, R4)), fs.write(Path(b), fs.generate(S0, R4)))


if __name__ == "__main__":
    unittest.main()
