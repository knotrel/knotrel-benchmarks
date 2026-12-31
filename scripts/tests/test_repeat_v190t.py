"""Tests of ``repeat_v190t.py``: which runs count as disturbed."""

import sys
import unittest
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import repeat_v190t as repeat  # noqa: E402

START = datetime.fromisoformat("2026-12-31T17:00:00").timestamp()


def run(offset, arm="plain", case="kept-1000"):
    return {"case": case, "arm": arm, "repetition": 0, "started": START + offset}


class Repeat(unittest.TestCase):
    def test_a_sample_names_the_busiest_process_of_others(self):
        text = "== 2026-12-31T17:00:00\n 90.0 /x/knotrel-server-575fe74\n 60.5 /usr/a b\n 3.0 /c\n"
        self.assertEqual(repeat.samples(text), [(START, 60.5, "/usr/a b")])

    def test_a_busy_host_disturbs_the_runs_it_overlaps(self):
        host = [(START + 5, 10.0, "a"), (START + 25, 50.0, "b"), (START + 65, 1.0, "c")]
        runs = [run(0), run(20, "tls"), run(60, case="new-200")]
        found = repeat.disturbed(runs, host, 12)
        # The sample at 25 s falls in the second run and is the first one after the first run.
        self.assertEqual(found, {("kept-1000", 0): ["plain: 50 % b", "tls: 50 % b"]})

    def test_a_run_without_samples_is_repeated(self):
        self.assertEqual(repeat.disturbed([run(0)], [], 12),
                         {("kept-1000", 0): ["plain: no sample"]})


if __name__ == "__main__":
    unittest.main()
