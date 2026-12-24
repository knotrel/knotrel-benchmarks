"""Unit tests of the plain-Python #15 oracle (``xcomp_oracle_crosscheck.py``)."""
import gzip
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import xcomp_oracle_crosscheck as xc  # noqa: E402


class AdjTests(unittest.TestCase):
    def test_bridges_components_and_distance(self):
        # Triangle 1-2-3 with a tail 3-4-5, and an isolated node 6: bridges 3-4 and 4-5.
        g = xc.Adj([1, 2, 3, 4, 5, 6], [(1, 2), (2, 3), (1, 3), (3, 4), (4, 5)])
        self.assertEqual(g.bridges(), 2)
        self.assertEqual(sorted(len(c) for c in g.components()), [1, 5])
        self.assertEqual(g.dist(1, 5), 3)
        self.assertIsNone(g.dist(1, 6))

    def test_invalid_updates_are_reported(self):
        g = xc.Adj([1, 2], [])
        self.assertFalse(g.apply("c", 1, 2))
        self.assertTrue(g.apply("l", 1, 2))
        self.assertFalse(g.apply("l", 2, 1))

    def test_replay_answers_by_prefix(self):
        events = [(10, [("l", 2, 3)]), (20, [("c", 1, 2)])]
        qs = [(1, 3, 0), (1, 3, 1), (1, 3, 2)]
        self.assertEqual(xc.replay_answers([1, 2, 3], {(1, 2)}, events, qs), [False, True, False])


class WitnessTests(unittest.TestCase):
    """Protocol r5 (PLAN 10.3): the admissible intermediate states, positive and negative."""

    PATH = ([1, 2, 3], {(1, 2), (2, 3)})  # (2, 3) is a bridge

    def w(self, intervals, s, d, a, b, answer, graph=None):
        nodes, edges = graph or self.PATH
        return xc.witness(nodes, set(edges), intervals, s, d, a, b, answer)

    def test_the_three_night_answers_are_explained(self):
        # Cut and restore of the queried bridge, both in flight (recorded times, ns).
        cut = (136_198_349_084, 136_201_335_875, 0, [("c", 2, 3)])
        restore = (136_201_336_000, 136_210_367_542, 2, [("l", 2, 3)])
        for s, d in ((136_199_509_667, 136_204_277_875), (136_200_375_792, 136_204_275_959)):
            self.assertEqual(self.w([cut, restore], s, d, 2, 3, False), "found")
        cut = (137_599_472_500, 137_605_306_334, 0, [("c", 2, 3)])
        restore = (137_605_306_417, 137_611_406_417, 2, [("l", 2, 3)])
        self.assertEqual(self.w([cut, restore], 137_601_520_500, 137_605_331_917, 3, 2, False), "found")

    def test_states_outside_the_query_interval_are_rejected(self):
        cut, restore = (10, 20, 0, [("c", 2, 3)]), (21, 30, 2, [("l", 2, 3)])
        for s, d in ((5, 9), (31, 35), (35, 40)):
            self.assertEqual(self.w([cut, restore], s, d, 2, 3, False), "none", (s, d))
        self.assertEqual(self.w([cut, restore], 5, 25, 2, 3, False), "found")

    def test_real_time_order_between_lanes(self):
        graph = ([1, 2, 3, 4], {(1, 2), (3, 4)})
        b_cut, a_link, c_cut = (10, 20, 0, [("c", 1, 2)]), (25, 30, 1, [("l", 2, 3)]), (31, 40, 2, [("c", 2, 3)])
        self.assertEqual(self.w([b_cut, a_link, c_cut], 5, 50, 1, 4, True, graph), "none")
        b_cut = (10, 26, 0, [("c", 1, 2)])
        self.assertEqual(self.w([b_cut, a_link, c_cut], 5, 50, 1, 4, True, graph), "found")

    def test_uncertain_updates_only_after_their_send(self):
        cut = (50, None, 0, [("c", 2, 3)])
        self.assertEqual(self.w([cut], 10, 40, 2, 3, False), "none")
        self.assertEqual(self.w([cut], 60, 70, 2, 3, False), "found")

    def test_limit_leaves_the_answer_unsearched(self):
        nodes = list(range(1, 31))
        links = [(1, None, k, [("l", 5 + 2 * k, 6 + 2 * k)]) for k in range(13)]
        self.assertEqual(self.w(links, 10, 20, 1, 4, True, (nodes, set())), "unsearched")


class RealGraphTests(unittest.TestCase):
    """Real-world graphs (r4): the Python statistics, and the Rust import checked end to end."""

    def test_bridges_and_stats_of_adjacency_lists(self):
        # Triangle 0-1-2, tail 2-3-4, isolated 5.
        adj = [[1, 2], [0, 2], [0, 1, 3], [2, 4], [3], []]
        self.assertEqual(xc._bridge_count(adj), 2)
        st = xc._stats(adj, 5)
        self.assertEqual((st["components"], st["largest_component"], st["bridges"]), (2, 5, 2))
        self.assertEqual(st["component_size_histogram"], [[5, 1], [1, 1]])
        self.assertEqual(st["degree_log2_buckets"], [[0, 1], [1, 1], [2, 4]])
        self.assertEqual(st["diameter_lower_bound"], 3)

    def binary(self):
        root = Path(__file__).resolve().parents[2]
        for sub in ("release", "debug"):
            b = root / "target" / sub / "xcomp"
            if b.exists():
                return b
        self.skipTest("xcomp is not built")

    def test_import_and_restore_agree_with_rust(self):
        xcomp = self.binary()
        # A grid-like toy with a pendant path and two small components, listed in both directions.
        lines = ["# Directed graph (each unordered pair of nodes is saved once): toy", "# Nodes: 0 Edges: 0"]
        # 40 x 40 grid: enough edges for a batch of 256 distinct updates.
        for r in range(40):
            for c in range(40):
                v = r * 40 + c
                if c < 39:
                    lines += [f"{v}\t{v + 1}", f"{v + 1}\t{v}"]
                if r < 39:
                    lines.append(f"{v}\t{v + 40}")
        lines += ["1599\t5000", "5000\t5001", "9000\t9001", "9500\t9501", "9501\t9502", "7\t7"]
        with tempfile.TemporaryDirectory() as tmp:
            os.environ["LIFECYCLE_QUALIFICATION_ROOTS"] = tmp
            gz = Path(tmp, "toy.txt.gz")
            gz.write_bytes(gzip.compress(("\n".join(lines) + "\n").encode()))
            nodes = 1600 + 2 + 2 + 3
            edges = 2 * 40 * 39 + 2 + 1 + 2
            out = subprocess.run(
                [str(xcomp), "real-import", "--download", str(gz), "--url", "https://example.invalid/toy",
                 "--id", "toy", "--seed", "3", "--published-nodes", str(nodes), "--published-edges",
                 str(edges), "--published-kind", "undirected", "--induced-nodes", "1500", "--out", tmp],
                check=True, capture_output=True, text=True)
            rec = json.loads(out.stdout)
            self.assertTrue(rec["published"]["nodes_reproduced"] and rec["published"]["edges_reproduced"])
            ds = Path(tmp, "toy")
            res = xc.check_import(ds, gz)
            self.assertEqual(res["problems"], [])
            self.assertEqual(res["stats"]["nodes"], 1500)
            self.assertEqual(res["parse"]["self_loops"], 1)
            trace = Path(tmp, "toy.jsonl")
            subprocess.run(
                [str(xcomp), "trace", "--dataset", str(ds), "--out", str(trace), "--pool-short", "50",
                 "--pool-long", "20", "--pool-negative", "50", "--closed-ops", "100", "--cycle-b1", "20",
                 "--cycle-b16", "4", "--cycle-b256", "1", "--bridge-sequences", "3", "--open-ops", "500",
                 "--backlog", "300"], check=True, capture_output=True)
            res = xc.check_restore(ds, trace)
            self.assertEqual(res["problems"], [])
            self.assertGreater(res["stages"]["M3"]["links"], 0)
            # A tampered canonical file is caught.
            p = ds / "nodes.csv"
            p.write_text(p.read_text() + "1\n")
            self.assertTrue(any("nodes.csv" in x for x in xc.check_import(ds, gz)["problems"]))


if __name__ == "__main__":
    unittest.main()
