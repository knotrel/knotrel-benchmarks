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
