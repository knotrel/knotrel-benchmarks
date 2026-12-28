"""analyze_l2q.py: the descriptive values it derives itself (verdicts are only copied)."""
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import analyze_l2q as a  # noqa: E402

S = 10**9


def polls(path: Path, rows) -> Path:
    path.write_text("".join(json.dumps({"graph": g, "t_ns": t, "claim": c}) + "\n" for g, t, c in rows))
    return path


def test_longest_stretch_without_owner(tmp_path):
    rows = [("g", 0, "n1"), ("g", 1 * S, None), ("g", 2 * S, None), ("g", 3 * S, "n2"),
            ("g", 5 * S, None), ("g", 6 * S, "n1"), ("h", 0, "n1"), ("h", 9 * S, "n1")]
    assert a.longest_unowned_s(polls(tmp_path / "p", rows)) == {"g": 2.0}


def test_a_stretch_open_at_the_last_poll_counts(tmp_path):
    assert a.longest_unowned_s(polls(tmp_path / "p", [("g", 0, None), ("g", 4 * S, None)])) == {"g": 4.0}


def test_before_fault_leaves_out_warm_up_faults_and_forwarded_writes(tmp_path):
    (tmp_path / "load-main").mkdir()
    rows = [("read", 0, 1, 0), ("write", 6, 2, 0), ("write", 7, 4, 0), ("write", 8, 6, 0),
            ("write", 9, 90, 1), ("write", 16, 99, 0)]
    with (tmp_path / "load-main" / "requests.csv").open("w", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(["kind", "t_start_ns", "lat_ns", "hops"])
        writer.writerows((k, t * S, ms * 10**6, hops) for k, t, ms, hops in rows)
    assert a.before_fault(tmp_path, 15 * S) == {"calls_per_s": 0, "write_p50_ms": 4.0}
