"""Unit tests of the 1.9.0 comparison's windows (``xcomp_v190_specs.py``)."""
import collections
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import run_xcomp_window as rw  # noqa: E402
import xcomp_freeze_specs as fs  # noqa: E402
import xcomp_v190_specs as v  # noqa: E402

FILES = v.generate(json.loads(fs.RATES_S0.read_text()), json.loads(fs.RATES_R4.read_text()))
SPECS = {k[len("specs/"):-len(".json")]: s for k, s in FILES.items() if k.startswith("specs/p-")}


class Windows(unittest.TestCase):
    def test_the_blocks(self):
        self.assertEqual(collections.Counter(s["block"] for s in SPECS.values()), {"G1": 5, "V": 2, "I": 3})

    def test_plans_and_rates_are_those_of_1_7_0(self):
        old = fs.CAMPAIGN / "freeze-prep/specs"
        for dataset, matrix, _, _ in v.COMPARED:
            for arm in fs.G1_ARMS:
                frozen = json.loads((old / f"plan-f-{matrix.lower()}-{dataset}-{arm}.json").read_text())
                self.assertEqual(FILES[f"specs/plan-p-g1-{dataset}-{arm}.json"], frozen)

    def test_both_versions_get_the_same_load_eight_times(self):
        for dataset in v.VERSIONS:
            plans = [FILES[f"specs/plan-p-v-{dataset}-{arm}.json"] for arm in v.VERSION_ARMS]
            self.assertEqual(plans[0], plans[1])
            check = rw.pairing_preflight(SPECS[f"p-v-{dataset}"])
            self.assertEqual((check["ok"], check["paired_rounds"]), (True, 8))

    def test_each_loading_system_goes_first_equally_often(self):
        first = collections.Counter()
        for repetition in range(v.REPETITIONS):
            order = next(w for w in FILES["ORDER.json"]["windows"] if w["window"] == f"p-i-rep{repetition + 1}")
            first.update(u["arm"] for u in order["order"] if u["position"] % 3 == 0)
        self.assertEqual(first, {"PG-L": 5, "N4J": 5, "K-D": 5})


class Identity(unittest.TestCase):
    def test_a_changed_shared_input_is_named_and_knotrels_own_data_is_not(self):
        frozen = {"d": {"dataset_tree": "a", "trace": "b", "final_sample": "c",
                        "pristine": {"neo4j": "n", "knotrel-durable": "old"}}}
        now = {"d": {**frozen["d"], "pristine": {"neo4j": "n", "knotrel-durable": "new"}}}
        self.assertEqual(v.differences(now, frozen), [])
        now["d"].update(trace="x", pristine={"neo4j": "y"})
        self.assertEqual(v.differences(now, frozen), ["d trace", "d neo4j"])


class Sessions(unittest.TestCase):
    def test_every_window_is_in_one_session(self):
        names = [n for s in v.SESSIONS for n in v.session_windows(s, FILES["ORDER.json"])]
        self.assertEqual(sorted(names), sorted(SPECS))

    def test_only_the_status_decides_a_repeat(self):
        self.assertFalse(v.to_repeat({"status": "COMPLETE", "conformity": "CONFORMING"}))
        self.assertFalse(v.to_repeat({"status": "COMPLETE", "conformity": "OVER_MAXIMUM"}))
        self.assertTrue(v.to_repeat({"status": "COMPLETE", "conformity": "NONCONFORMING"}))
        self.assertTrue(v.to_repeat({"status": "NOT_STARTED"}))


class Builds(unittest.TestCase):
    def test_only_the_version_arm_runs_1_8_0(self):
        tools = rw.Tools(Path("/t"), Path("/x"), Path("/b"))
        self.assertEqual(tools.knotrel("K-CF-D-180"), Path("/b/knotrel-1.8.0/knotrel-server"))
        for arm in ("K-CF-D", "K-BFS-D", "K-CF-M", "PGK-F"):
            self.assertEqual(tools.knotrel(arm), Path("/b/knotrel-1.9.0/knotrel-server"))


if __name__ == "__main__":
    unittest.main()
