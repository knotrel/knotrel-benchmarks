"""Unit tests of the plain-Python #15 oracle (``xcomp_oracle_crosscheck.py``)."""
import sys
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


if __name__ == "__main__":
    unittest.main()
