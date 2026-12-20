#!/usr/bin/env python3
"""Settle wait before a session of the #15 comparison (protocol r5, R5-5; PLAN 15).

    xcomp_settle.py --dir DIR [--window-s 600] [--limit-s 3600] [--cpu 0.5]

After the reboot that starts a session, macOS runs background work (Spotlight, XProtect,
mobileassetd, fseventsd) that S1 found invalidating most observations. Before the session's first
preflight, this script waits until that activity has settled: every telemetry sample of the last
``--window-s`` seconds has a trailing 10-s mean external CPU of at most ``--cpu`` cores (the
window gate's measure and threshold, ``run_xcomp_window.GATE_RULES``), with no telemetry gap
above 2.5 s. The wait is bounded by ``--limit-s``.

It starts ``interference_monitor.py monitor`` with itself as the campaign root, so only the
monitor and this script count as campaign CPU. It writes ``DIR/settle.json`` (outcome, waited
seconds, the reasons still holding when it gave up, and the busiest external processes seen) and
``DIR/telemetry.jsonl`` (the monitor's samples). Exit 0 when settled, 1 when the limit passed
(the session does not start; the maintainer decides), 2 on a usage or monitor error.

The wait happens before the first window and outside the formal cap. It measures nothing that a
result depends on.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))
import interference_gate as ig  # noqa: E402
from cli_paths import confined  # noqa: E402

#: The gate's trailing window and telemetry gap (``interference_gate.RULES``).
TRAILING_S = ig.RULES["invalid_window_s"]
GAP_S = ig.RULES["gap_s"]


def settled(samples: Sequence[Dict[str, Any]], now: float, window_s: float, cpu: float,
            gap_s: float = GAP_S) -> Tuple[bool, List[str]]:
    """Whether the last ``window_s`` seconds of ``samples`` are quiet; otherwise the reasons.

    Quiet means: telemetry covers the whole window (a sample within ``gap_s`` of its start and of
    ``now``), no two consecutive samples in it are more than ``gap_s`` apart, and every sample's
    trailing ``TRAILING_S`` mean external CPU is at most ``cpu``. O(n) in the samples kept.
    """
    if not samples or now - samples[-1]["t"] > gap_s:
        return False, ["telemetry not current"]
    start = now - window_s
    idx = [i for i, s in enumerate(samples) if s["t"] > start]
    if not idx or samples[idx[0]]["t"] > start + gap_s:
        return False, [f"less than {window_s:.0f} s of telemetry"]
    reasons = []
    beats = [samples[i]["t"] for i in idx]
    worst_gap = max((b - a for a, b in zip(beats, beats[1:])), default=0.0)
    if worst_gap > gap_s:
        reasons.append(f"telemetry gap {worst_gap:.1f} s")
    worst = max(idx, key=lambda i: ig.trailing_mean(samples, i, TRAILING_S))
    mean = ig.trailing_mean(samples, worst, TRAILING_S)
    if mean > cpu:
        top = ", ".join(f"{n} {c:.2f}" for n, c in samples[worst].get("top", []))
        reasons.append(f"external CPU {mean:.2f} cores over {TRAILING_S:.0f} s > {cpu} "
                       f"{now - samples[worst]['t']:.0f} s ago (busiest: {top})")
    return not reasons, reasons


def wait(gate: ig.Gate, window_s: float, limit_s: float, cpu: float, poll_s: float = 5.0,
         clock=time.time, sleep=time.sleep) -> Dict[str, Any]:
    """Polls ``gate``'s telemetry until :func:`settled` or ``limit_s``; returns the record."""
    start = clock()
    busiest: Dict[str, float] = {}
    reasons: List[str] = ["no telemetry yet"]
    while True:
        samples = gate.samples()
        for s in samples[-int(poll_s * 2):]:
            for name, c in s.get("top", []):
                busiest[name] = max(busiest.get(name, 0.0), c)
        now = clock()
        ok, reasons = settled(samples, now, window_s, cpu)
        waited = now - start
        if ok or waited >= limit_s:
            top = sorted(busiest.items(), key=lambda x: -x[1])[:10]
            return {"settled": ok, "waited_s": round(waited, 1), "window_s": window_s, "cpu": cpu,
                    "limit_s": limit_s, "reasons": reasons, "busiest_seen": top,
                    "start": start, "end": now}
        sleep(poll_s)


def main(argv: Optional[Sequence[str]] = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--dir", required=True)
    p.add_argument("--window-s", type=float, default=600.0)
    p.add_argument("--limit-s", type=float, default=3600.0)
    p.add_argument("--cpu", type=float, default=0.5)
    a = p.parse_args(argv)
    a.dir = confined(a.dir, "--dir")
    a.dir.mkdir(parents=True, exist_ok=True)
    if (a.dir / "telemetry.jsonl").exists():
        print(f"{a.dir}: already holds telemetry; use a new directory", file=sys.stderr)
        return 2
    mon = subprocess.Popen([sys.executable, str(SCRIPTS / "interference_monitor.py"), "monitor",
                            "--root", str(os.getpid()), "--dir", str(a.dir)],
                           stdout=subprocess.DEVNULL, stderr=open(a.dir / "monitor.stderr", "w"))
    try:
        rec = wait(ig.Gate(a.dir), a.window_s, a.limit_s, a.cpu)
    finally:
        mon.terminate()
        mon.wait(timeout=30)
    rec["started"] = time.strftime("%Y-%m-%dT%H:%M:%S%z", time.localtime(rec["start"]))
    (a.dir / "settle.json").write_text(json.dumps(rec, indent=2) + "\n")
    print(("settled" if rec["settled"] else "NOT settled") + f" after {rec['waited_s']:.0f} s"
          + ("" if rec["settled"] else ": " + "; ".join(rec["reasons"])))
    return 0 if rec["settled"] else 1


if __name__ == "__main__":
    sys.exit(main())
