"""Unit tests of the r5 settle wait (``xcomp_settle.py``)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import xcomp_settle as xs  # noqa: E402


def samples(cpus, t0=1000.0, step=1.0, top=None):
    return [{"t": t0 + i * step, "ext_cpu": c, "top": top or [["mds_stores", c]]} for i, c in enumerate(cpus)]


class SettledTests(unittest.TestCase):
    def test_quiet_window_is_settled(self):
        s = samples([0.1] * 700)
        ok, reasons = xs.settled(s, s[-1]["t"] + 0.5, 600, 0.5)
        self.assertTrue(ok, reasons)

    def test_a_burst_inside_the_window_keeps_waiting(self):
        cpus = [0.1] * 700
        cpus[400:420] = [2.0] * 20  # 20 s of Spotlight indexing, 280 s before the end
        s = samples(cpus)
        ok, reasons = xs.settled(s, s[-1]["t"] + 0.5, 600, 0.5)
        self.assertFalse(ok)
        self.assertIn("external CPU 2.00 cores", reasons[0])
        self.assertIn("mds_stores", reasons[0])

    def test_a_burst_before_the_window_does_not_count(self):
        cpus = [2.0] * 50 + [0.1] * 650
        s = samples(cpus)
        self.assertTrue(xs.settled(s, s[-1]["t"] + 0.5, 600, 0.5)[0])

    def test_short_spike_below_the_trailing_mean_is_tolerated(self):
        cpus = [0.1] * 700
        cpus[500] = 3.0  # one second; the 10-s mean is 0.39
        s = samples(cpus)
        self.assertTrue(xs.settled(s, s[-1]["t"] + 0.5, 600, 0.5)[0])

    def test_too_little_or_stale_or_gappy_telemetry(self):
        s = samples([0.1] * 300)
        self.assertFalse(xs.settled(s, s[-1]["t"] + 0.5, 600, 0.5)[0])
        s = samples([0.1] * 700)
        self.assertEqual(xs.settled(s, s[-1]["t"] + 10, 600, 0.5)[1], ["telemetry not current"])
        s = samples([0.1] * 700)
        del s[300:305]
        ok, reasons = xs.settled(s, s[-1]["t"] + 0.5, 600, 0.5)
        self.assertFalse(ok)
        self.assertIn("telemetry gap", reasons[0])


class WaitTests(unittest.TestCase):
    class FakeGate:
        def __init__(self, rows):
            self.rows = rows

        def samples(self):
            return self.rows

    def test_wait_gives_up_at_the_limit_with_reasons(self):
        t = {"now": 1000.0}
        rows = []

        def sleep(d):
            for _ in range(int(d)):
                t["now"] += 1
                rows.append({"t": t["now"], "ext_cpu": 1.0, "top": [["XProtect", 1.0]]})

        rec = xs.wait(self.FakeGate(rows), 60, 120, 0.5, clock=lambda: t["now"], sleep=sleep)
        self.assertFalse(rec["settled"])
        self.assertGreaterEqual(rec["waited_s"], 120)
        self.assertEqual(rec["busiest_seen"][0][0], "XProtect")

    def test_wait_ends_once_quiet(self):
        t = {"now": 1000.0}
        rows = []

        def sleep(d):
            for _ in range(int(d)):
                t["now"] += 1
                rows.append({"t": t["now"], "ext_cpu": 0.05 if t["now"] > 1030 else 2.0, "top": []})

        rec = xs.wait(self.FakeGate(rows), 60, 600, 0.5, clock=lambda: t["now"], sleep=sleep)
        self.assertTrue(rec["settled"])
        self.assertLess(rec["waited_s"], 120)


if __name__ == "__main__":
    unittest.main()
