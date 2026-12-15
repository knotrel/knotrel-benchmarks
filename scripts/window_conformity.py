#!/usr/bin/env python3
"""Host records around a qualification window and its A15 conformity (knotrel-benchmarks#110).

Two commands, shared by the window runners instead of a copy in each window script:

- ``snapshot FILE --disk-path CAMP`` writes the host record (time, ``vm_stat``, swap, memory
  pressure, power, thermal state, load, disk) immediately before the first and after the last
  measured observation;
- ``evaluate OUT --start S --end E --max-s M --runner-exit RC`` reads ``OUT/host-before.txt`` and
  ``OUT/host-after.txt`` and writes ``OUT/swap-activity.json``: the swap-in and swap-out deltas,
  the growth of swap in use, and A15 (0 swap-outs and no growth of swap used). Exit 7 when the
  window exceeded its maximum, 5 when it is nonconforming, 0 otherwise.

The rules are in ``docs/qualification-host.md``.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Optional, Sequence

sys.path.insert(0, str(Path(__file__).resolve().parent))
import host_memory as hm  # noqa: E402
from cli_paths import confined  # noqa: E402


def evaluate(out: Path, start: int, end: int, max_s: int, runner_exit: int) -> int:
    record = hm.conformity((out / "host-before.txt").read_text(), (out / "host-after.txt").read_text())
    record.update({"window_seconds": end - start, "over_max": end - start > max_s, "runner_exit": runner_exit,
                   "swapins_over_1mb": record["swapin_bytes"] > 1024 * 1024})
    (out / "swap-activity.json").write_text(json.dumps(record, indent=1) + "\n")
    print(json.dumps(record))
    return 7 if record["over_max"] else 5 if record["nonconforming"] else 0


def main(argv: Optional[Sequence[str]] = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="command", required=True)
    s = sub.add_parser("snapshot")
    s.add_argument("file", type=Path)
    s.add_argument("--disk-path", required=True)
    e = sub.add_parser("evaluate")
    e.add_argument("out", type=Path)
    for name in ("--start", "--end", "--max-s", "--runner-exit"):
        e.add_argument(name, type=int, required=True)
    a = p.parse_args(argv)
    if a.command == "snapshot":
        path = confined(a.file, "FILE")
        path.write_text(hm.snapshot_text(a.disk_path))
        return 0
    return evaluate(confined(a.out, "OUT"), a.start, a.end, a.max_s, a.runner_exit)


if __name__ == "__main__":
    sys.exit(main())
