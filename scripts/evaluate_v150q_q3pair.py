#!/usr/bin/env python3
"""Evaluates the v1.5.0 paired Q3 window (pre-registration
results/v1.5.0-qualification/Q3-PAIRED-PREREGISTRATION.md, section "Evaluation rule").

Input: the runner's output directory (``run_v150q_q3pair.py`` OUT, which holds
``round{n}-{candidate,reference}[-contK]/results.jsonl``). Output: one JSON document.

- Per pair and version: ``events_per_sec`` at L2 G100k C=0, 16 and 64, and the share kept at
  C=16 and C=64 against the same version's C=0 in the same pair.
- Primary result, C=16 between versions: per pair, the change ``100 * (cand / ref - 1)`` and the
  log ratio ``ln(ref / cand)`` (positive means the candidate is slower). With 12 complete
  pairs: the median of the 12 log ratios, the interval ``[r(3), r(10)]`` (coverage 96.14 %),
  and the plan's classes for throughput (section 4.4, m = 10 %): PASS when ``r(10) <= ln(1.1)``,
  REGRESSION when ``r(3) > ln(1.1)``, INCONCLUSIVE otherwise. With fewer complete pairs:
  the per-pair values and their median, class INCOMPLETE.
- The same statistic, descriptive, at C=0 and C=64.
- Q3's absolute rule (C=16 >= 50 %, C=64 >= 25 % of C=0), descriptive, per version: on the
  medians over pairs (as evaluate_v100q_q.py does), and per pair.

Usage: evaluate_v150q_q3pair.py OUT [--out FILE]
"""
from __future__ import annotations

import argparse
import json
import math
import re
import statistics
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

LEVELS = (0, 16, 64)
SIDES = ("candidate", "reference")
M = 0.10
PAIRS = 12


def read_side(out: Path, pair: int, side: str) -> Dict[int, float]:
    rates: Dict[int, float] = {}
    for step in sorted(out.glob(f"round{pair}-{side}*")):
        if not re.fullmatch(rf"round{pair}-{side}(-cont\d+)?", step.name):
            continue
        path = step / "results.jsonl"
        if not path.exists():
            continue
        for line in path.read_text().splitlines():
            if not line.strip():
                continue
            rec = json.loads(line)
            if rec.get("scenario") == "L2" and rec.get("graph") == "G100k":
                rate = rec.get("metrics", {}).get("events_per_sec")
                if rate is not None:
                    rates[int(rec["clients"])] = float(rate)
    return rates


def share(rates: Dict[int, float], level: int) -> Optional[float]:
    if 0 in rates and level in rates and rates[0] > 0:
        return rates[level] / rates[0]
    return None


def paired(per_pair: List[Dict[str, Any]], level: int) -> Dict[str, Any]:
    rows, logs = [], []
    for p in per_pair:
        c, r = p["candidate"]["events_per_sec"].get(level), p["reference"]["events_per_sec"].get(level)
        if c is None or r is None:
            rows.append({"pair": p["pair"], "complete": False})
            continue
        lr = math.log(r / c)
        logs.append(lr)
        rows.append({"pair": p["pair"], "complete": True, "candidate": c, "reference": r,
                     "change_pct": 100 * (c / r - 1), "log_ratio_ref_over_cand": lr})
    result: Dict[str, Any] = {"level": level, "pairs": rows, "complete_pairs": len(logs)}
    if logs:
        med = statistics.median(logs)
        result["median_log_ratio"] = med
        result["median_change_pct"] = 100 * (math.exp(-med) - 1)
    if len(logs) == PAIRS:
        s = sorted(logs)
        lo, hi = s[2], s[9]
        bound = math.log(1 + M)
        cls = "PASS" if hi <= bound else "REGRESSION" if lo > bound else "INCONCLUSIVE"
        result.update({"interval_log": [lo, hi], "interval_coverage": 0.9614,
                       "interval_change_pct": [100 * (math.exp(-hi) - 1), 100 * (math.exp(-lo) - 1)],
                       "threshold": M, "class": cls})
    else:
        result["class"] = "INCOMPLETE"
    return result


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("out", type=Path)
    parser.add_argument("--out", dest="dest", type=Path)
    args = parser.parse_args(argv)
    run = json.loads((args.out / "run.json").read_text())
    pairs = [r["round"] for r in run["rounds"]]
    per_pair = []
    for n in pairs:
        entry: Dict[str, Any] = {"pair": n, "order": next(r["order"] for r in run["rounds"] if r["round"] == n)}
        for side in SIDES:
            rates = read_side(args.out, n, side)
            entry[side] = {"events_per_sec": rates,
                           "kept_c16": share(rates, 16), "kept_c64": share(rates, 64)}
        per_pair.append(entry)
    versions = {}
    for side in SIDES:
        med = {lv: statistics.median(v) if v else None for lv in LEVELS
               for v in [[p[side]["events_per_sec"][lv] for p in per_pair if lv in p[side]["events_per_sec"]]]}
        k16 = med[16] / med[0] if med[0] and med[16] else None
        k64 = med[64] / med[0] if med[0] and med[64] else None
        versions[side] = {
            "median_events_per_sec": med,
            "q3_on_medians": {"kept_c16": k16, "kept_c64": k64,
                              "pass": None if k16 is None or k64 is None else (k16 >= 0.5 and k64 >= 0.25)},
            "q3_pass_pairs": sum(1 for p in per_pair if p[side]["kept_c16"] is not None and p[side]["kept_c64"] is not None
                                 and p[side]["kept_c16"] >= 0.5 and p[side]["kept_c64"] >= 0.25),
            "median_kept_c16": statistics.median([p[side]["kept_c16"] for p in per_pair if p[side]["kept_c16"] is not None] or [math.nan]),
            "median_kept_c64": statistics.median([p[side]["kept_c64"] for p in per_pair if p[side]["kept_c64"] is not None] or [math.nan]),
        }
    doc = {"run_status": run["status"], "run_cause": run["cause"], "started_utc": run["started_utc"],
           "ended_utc": run["ended_utc"], "binaries": run["binaries"], "pairs": per_pair,
           "versions": versions,
           "primary_c16": paired(per_pair, 16),
           "descriptive": {"c0": paired(per_pair, 0), "c64": paired(per_pair, 64)}}
    text = json.dumps(doc, indent=1) + "\n"
    if args.dest:
        args.dest.write_text(text)
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
