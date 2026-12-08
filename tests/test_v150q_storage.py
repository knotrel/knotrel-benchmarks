"""Unit tests of the v1.5.0 storage runner's schedules and the storage analyzer's rules."""
import math
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import analyze_v150q_storage as an  # noqa: E402
import run_v150q_storage as run  # noqa: E402


class ScheduleTests(unittest.TestCase):
    def test_dreg_schedule_is_balanced_and_deterministic(self):
        sched = run.dreg_schedule(12, 2)
        self.assertEqual(sched, run.dreg_schedule(12, 2))
        self.assertEqual(len(sched), 14)
        warm = [u for u in sched if u["warmup"]]
        measured = [u for u in sched if not u["warmup"]]
        self.assertEqual([u["pair"] for u in warm], [0, 1])
        self.assertEqual(sorted(u["order"][0] for u in warm), ["cand", "ref"])
        self.assertEqual(sum(u["order"][0] == "cand" for u in measured), 6)
        self.assertEqual([u["measured_index"] for u in measured], list(range(12)))
        for unit in sched:
            self.assertEqual(sorted(unit["order"]), ["cand", "ref"])
        self.assertNotEqual(run.dreg_schedule(12, 2, seed=1), sched)

    def test_arm_order(self):
        self.assertEqual(sorted(run.arm_order()), ["cand", "ref"])
        self.assertEqual(run.arm_order(), run.arm_order(run.ARM_ORDER_SEED))

    def test_predicted_rss(self):
        # 1 MiB per extra graph from 100 MiB with 1 graph to 199 MiB with 100 graphs.
        kib = 1024
        predicted = run.c3_predicted_rss(100 * kib, 199 * kib, 100, 200)
        self.assertAlmostEqual(predicted, 299 * (1 << 20))


class ParsingTests(unittest.TestCase):
    def test_swap(self):
        self.assertEqual(run.parse_swapusage("total = 0.00M  used = 12.50M  free = 0.00M"), 12.5)
        self.assertEqual(run.parse_swapusage("total = 2.00G  used = 1.00G  free = 1.00G"), 1024)
        self.assertIsNone(run.parse_swapusage(""))
        text = "Pageins:                       4242.\nSwapins:                0.\nSwapouts:   7.\n"
        self.assertEqual(run.parse_vm_stat(text), {"pageins": 4242, "swapins": 0,
                                                   "swapouts": 7})
        delta = run.swap_delta({"pageins": 1, "swapins": 0, "swapouts": None},
                               {"pageins": 5, "swapins": 2, "swapouts": 3})
        self.assertEqual(delta, {"pageins": 4, "swapins": 2, "swapouts": None})

    def test_safety(self):
        ok = run.c3_safety({"swapins": 0, "swapouts": 0}, 1 << 30, 1.0, 2e6, 1.5e6, 0)
        self.assertTrue(ok["safe"])
        self.assertFalse(run.c3_safety({"swapins": 1, "swapouts": 0}, 1, 1.0, 1, 1, 0)["safe"])
        self.assertFalse(run.c3_safety({"swapins": 0, "swapouts": 0}, 9 << 30, 1.0, 1, 1,
                                       0)["safe"])
        self.assertFalse(run.c3_safety({"swapins": 0, "swapouts": 0}, 1, 31.0, 1, 1, 0)["safe"])
        self.assertFalse(run.c3_safety({"swapins": 0, "swapouts": 0}, 1, 1.0, 3, 1, 0)["safe"])
        self.assertFalse(run.c3_safety({"swapins": 0, "swapouts": 0}, 1, 1.0, 1, 1, 1)["safe"])
        # Startup not measured (standalone class): safe on the other four, labelled.
        unmeasured = run.c3_safety({"swapins": 0, "swapouts": 0}, 1, None, 1, 1, 0)
        self.assertTrue(unmeasured["safe"])
        self.assertFalse(unmeasured["startup_measured"])

    def test_checkpoints_and_removals(self):
        changes = [[0, ["store.lock"]], [10, ["s1.tmp", "store.lock"]], [20, ["s1", "store.lock"]],
                   [30, ["s1", "s2.tmp", "store.lock"]], [40, ["s1", "s2", "store.lock"]]]
        self.assertEqual(run.checkpoints_published(changes), [20, 40])
        self.assertEqual(an.checkpoint_publications(changes), [20, 40])
        self.assertEqual(an.checkpoint_windows(changes), [(10, 20), (30, 40)])
        delays = an.removal_delays([20, 40], [25, 100])
        self.assertEqual([d["delay_ns"] for d in delays], [5, 60])
        self.assertEqual([d["before_next_checkpoint"] for d in delays], [True, True])
        self.assertIsNone(an.removal_delays([20], [10])[0]["delay_ns"])


class TrackerTests(unittest.TestCase):
    def test_tracker_counts_removed_segments_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            wal, snaps = Path(tmp) / "wal", Path(tmp) / "snapshots"
            wal.mkdir()
            snaps.mkdir()
            (wal / "segment-00000000000000000000.knrw").write_bytes(b"x" * 10)
            (wal / "segment-00000000000000000001.knrw.tmp").write_bytes(b"x")
            (wal / "wal.lock").write_bytes(b"")
            tracker = run.DirTracker(wal, snaps, 1.0)
            self.assertEqual(tracker.initial_bytes, 10)
            (wal / "segment-00000000000000000000.knrw").write_bytes(b"x" * 30)
            (wal / "segment-00000000000000000030.knrw").write_bytes(b"x" * 5)
            tracker.scan()
            (wal / "segment-00000000000000000000.knrw").unlink()
            (snaps / "snapshot-1.knrs").write_bytes(b"")
            tracker.scan()
            self.assertEqual(tracker.log_bytes(), 25)
            summary = tracker.summary()
            self.assertEqual((summary["seen"], summary["removed"], summary["live_end"]), (2, 1, 1))
            self.assertEqual([e[1] for e in tracker.segment_events], ["add", "remove"])
            self.assertEqual(len(tracker.checkpoint_changes), 2)


class ClassificationTests(unittest.TestCase):
    def test_order_interval(self):
        self.assertEqual(an.order_interval(list(range(12, 0, -1))), (3, 10))
        self.assertIsNone(an.order_interval([0.0] * 11))

    def test_classes(self):
        ref = [100.0] * 12
        # p99 (lower is better), margin 25 %: ln(1.25) = 0.223.
        same = an.classify_metric([100.0] * 12, ref, "lower_is_better", 0.25)
        self.assertEqual(same["class"], "PASS")
        worse = an.classify_metric([150.0] * 12, ref, "lower_is_better", 0.25)
        self.assertEqual(worse["class"], "REGRESSION")
        mixed = an.classify_metric([100.0] * 6 + [150.0] * 6, ref, "lower_is_better", 0.25)
        self.assertEqual(mixed["class"], "INCONCLUSIVE")
        # Throughput (higher is better): ln(ref / cand); 20 % fewer batches/s regresses.
        slower = an.classify_metric([80.0] * 12, ref, "higher_is_better", 0.10)
        self.assertEqual(slower["class"], "REGRESSION")
        self.assertAlmostEqual(slower["statistic"], math.log(100 / 80))
        faster = an.classify_metric([120.0] * 12, ref, "higher_is_better", 0.10)
        self.assertEqual(faster["class"], "PASS")
        # Boundary: r(10) exactly ln(1 + m) is PASS (analyze_cf5.regression uses <=).
        edge = an.classify_metric([125.0] * 12, ref, "lower_is_better", 0.25)
        self.assertEqual(edge["class"], "PASS")
        self.assertEqual(an.classify_metric([1.0] * 11, [1.0] * 11, "lower_is_better",
                                            0.25)["class"], "INCOMPLETE")
        self.assertEqual(an.classify_metric([1.0] * 12, [1.0] * 12, "lower_is_better",
                                            None)["class"], "DESCRIPTIVE")

    def test_timer_limited(self):
        ref = [100.0] * 12
        limited = an.classify_metric([100.0] * 12, ref, "lower_is_better", 0.25, limit_ns=60.0,
                                     kind="tail")
        self.assertEqual(limited["class"], "TIMER_LIMITED")
        self.assertEqual(limited["class_without_limit"], "PASS")
        clear = an.classify_metric([100.0] * 12, ref, "lower_is_better", 0.25, limit_ns=1.0,
                                   kind="tail")
        self.assertEqual(clear["class"], "PASS")

    def test_dreg_pairs(self):
        records = []
        for pair in range(14):
            for position, arm in enumerate(("cand", "ref")):
                records.append({"pair": pair, "warmup": pair < 2, "arm": arm,
                                "position": position, "batches_per_s": 100.0,
                                "ack_p99_ns": 2e7, "log_bytes_per_batch": 1264.0,
                                "checkpoints_published": 0, "segments": {"removed": 0},
                                "a5": {"busy": 0, "exhausted": 0}})
        out = an.analyze_dreg(records, None)
        self.assertEqual(out["pairs_complete"], 12)
        self.assertEqual(out["metrics"]["batches_per_s"]["class"], "PASS")
        self.assertFalse(out["non_pass_for_disposition"])
        records[-1]["a5"]["exhausted"] = 1
        self.assertTrue(an.analyze_dreg(records, None)["non_pass_for_disposition"])

    def test_gates_table(self):
        blocks = {"D3-gate": [{"gate": {"oracle_wrong": 0, "oracle_pairs": 10}}]}
        ok = an.gates_table(blocks, {"state": "complete"}, ["D3-gate"])
        self.assertEqual(ok["blocks"]["D3-gate"]["verdict"], "PASS")
        self.assertEqual(ok["blocks"]["B-gate"]["verdict"], "NOT_RUN")
        self.assertEqual(ok["overall"], "PASS")
        failed = an.gates_table(blocks, {"state": "failed", "failed_block": "D3-gate",
                                         "gate_failure": True, "end_cause": "x"}, ["D3-gate"])
        self.assertEqual(failed["blocks"]["D3-gate"]["verdict"], "FAIL")
        self.assertEqual(failed["overall"], "FAIL")
        wrong = an.gates_table({"B-gate": [{"gate": {"oracle_wrong": 1, "oracle_pairs": 5}}]},
                               {"state": "complete"}, ["B-gate"])
        self.assertEqual(wrong["overall"], "FAIL")


if __name__ == "__main__":
    unittest.main()
