#!/usr/bin/env python3
"""Evaluates blocks F and Q5 of the v1.7.0 qualification and applies the criteria B1-B5.

Plan: results/v1.7.0-qualification/PLAN.md, sections 4.1, 4.3 and 4.4 (knotrel#191).

Inputs are two window directories of ``run_window_v170q.sh`` (``F`` and ``Q5``); each holds the
runner output ``Q/`` (``roundN-<arm>[-contK]/results.jsonl`` and the tool's feeder logs) and
``swap-activity.json`` (A15).

**Comparisons** (section 4.1). For two arms, a metric and a cell: per round
``r = ln(arm / reference)``; the median of the rounds and the order-statistic interval
``[r(3), r(10)]`` of 12 rounds (coverage 96.14 %) or ``[r(1), r(6)]`` of 6 (96.9 %). Each arm's
absolute values are reported as the median and the same order-statistic interval. Changes are
shown as percentages of the raw value (``exp(r) - 1``). For a metric where lower is better,
the *oriented* ratio ``-r`` is positive when the arm is better; classes and criteria use it:
BETTER (whole oriented interval above ``ln(1 + t)``), WORSE (below ``-ln(1 + t)``), WITHIN
(inside), INCONCLUSIVE otherwise, with ``t`` = 10 %, 25 % for p99. With any other number of
complete rounds there is no interval and the class is INCOMPLETE.

**Q3 share** per arm: the median C=16 (C=64) rate over the median C=0 rate (Q3P's "absolute
rule on the medians"); rule 50 % (25 %). Descriptive here; Q3 is decided by Q3P.

**Q5** (section 4.3), for ``a`` and ``ab`` against ``v160``: on the medians over the rounds of
``queries.requests_per_sec`` and ``queries.p99_ms`` in ``L1 G100k C=16`` and ``C=64``,
throughput >= 90 % and p99 <= 125 %. PASS if both cells meet both, FAIL if one misses, NOT
MEASURED if a round is missing or the window is nonconforming.

**Gates** (section 4.1), per F observation: ``secs_to_ready`` present; ``events`` equal for the
three arms of the round; no query error and no ``ERROR`` line in the observation's feeder log.

**B1-B5 and the recommendation** (section 4.4). Each criterion is met, contradicted or
unresolved; B is recommended if all five are met, not recommended if any is contradicted,
unresolved otherwise. ``--ab-ci`` records the result of knotrel#381's CI on the frozen head
(``pass``, ``fail`` or ``unknown``), part of B5.

Usage: evaluate_v170q_feeders.py F_WINDOW Q5_WINDOW --ab-ci pass|fail|unknown --out OUT.json
"""
from __future__ import annotations

import argparse
import json
import math
import re
import statistics
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

ARMS = ("v160", "a", "ab")
F_CELLS = ("L2 G100k C=0", "L2 G100k C=16", "L2 G100k C=64")
Q5_CELLS = ("L1 G100k C=16", "L1 G100k C=64")
#: The load tool's CELLS order; a feeder log is ``feeder-r<rep>-c<index>.log``.
TOOL_CELLS = ("L1 G100k C=0", "L1 G100k C=16", "L1 G100k C=64", "L1 G10k C=16",
              "L2 G100k C=0", "L2 G100k C=16", "L2 G100k C=64")
#: Order-statistic intervals (1-based ranks) and their coverage, by number of rounds.
ORDER_STATS = {12: (3, 10, 0.9614), 6: (1, 6, 0.9688)}

#: Block F metrics: (name, path, direction, threshold, role). Direction +1: higher is better.
F_METRICS: Tuple[Tuple[str, Tuple[str, ...], int, float, str], ...] = (
    ("feeder_events_per_s", ("events_per_sec",), +1, 0.10, "measured"),
    ("catch_up_s", ("secs_to_ready",), -1, 0.10, "measured"),
    ("catch_up_query_requests_per_s", ("queries", "requests_per_sec"), +1, 0.10, "descriptive"),
    ("catch_up_request_p50_ms", ("queries", "p50_ms"), -1, 0.10, "measured"),
    ("catch_up_request_p95_ms", ("queries", "p95_ms"), -1, 0.10, "measured"),
    ("catch_up_request_p99_ms", ("queries", "p99_ms"), -1, 0.25, "measured"),
    ("operations_at_2s", ("fixed_interval", "cumulative", "2", "operations"), +1, 0.10, "measured"),
    ("operations_at_5s", ("fixed_interval", "cumulative", "5", "operations"), +1, 0.10, "measured"),
    ("operations_at_20s", ("fixed_interval", "cumulative", "20", "operations"), +1, 0.10, "measured"),
    ("requests_at_2s", ("fixed_interval", "cumulative", "2", "requests"), +1, 0.10, "measured"),
    ("requests_at_5s", ("fixed_interval", "cumulative", "5", "requests"), +1, 0.10, "measured"),
    ("requests_at_20s", ("fixed_interval", "cumulative", "20", "requests"), +1, 0.10, "measured"),
    ("operations_during_catch_up", ("fixed_interval", "completed_during_catch_up", "operations"), +1, 0.10,
     "descriptive"),
    ("operations_after_ready", ("fixed_interval", "completed_after_ready", "operations"), +1, 0.10, "descriptive"),
    ("interval_request_p50_ms", ("fixed_interval", "request_latency_ms", "p50"), -1, 0.10, "measured"),
    ("interval_request_p95_ms", ("fixed_interval", "request_latency_ms", "p95"), -1, 0.10, "measured"),
    ("interval_request_p99_ms", ("fixed_interval", "request_latency_ms", "p99"), -1, 0.25, "measured"),
    ("cpu_s_server", ("fixed_interval", "process_cpu", "interval", "groups", "knotrel", "cpu_secs"), -1, 0.10,
     "descriptive"),
    ("cpu_s_feeder", ("fixed_interval", "process_cpu", "interval", "groups", "feeder", "cpu_secs"), -1, 0.10,
     "descriptive"),
    ("cpu_s_postgres", ("fixed_interval", "process_cpu", "interval", "groups", "postgres", "cpu_secs"), -1, 0.10,
     "descriptive"),
    ("cpu_s_load_tool", ("fixed_interval", "process_cpu", "interval", "groups", "load_tool", "cpu_secs"), -1, 0.10,
     "descriptive"),
    ("cpu_s_server_catch_up", ("fixed_interval", "process_cpu", "catch_up", "groups", "knotrel", "cpu_secs"), -1,
     0.10, "descriptive"),
    ("cpu_s_feeder_catch_up", ("fixed_interval", "process_cpu", "catch_up", "groups", "feeder", "cpu_secs"), -1,
     0.10, "descriptive"),
    ("peak_rss_mib_server", ("fixed_interval", "peak_rss_mib", "knotrel"), -1, 0.10, "descriptive"),
    ("peak_rss_mib_feeder", ("fixed_interval", "peak_rss_mib", "feeder"), -1, 0.10, "descriptive"),
)
Q5_METRICS = (("query_requests_per_s", ("queries", "requests_per_sec"), +1, 0.10, "Q5"),
              ("query_request_p99_ms", ("queries", "p99_ms"), -1, 0.25, "Q5"))
PAIRS = (("a", "v160"), ("ab", "v160"), ("ab", "a"))


def get(record: Dict[str, Any], path: Sequence[str]) -> Optional[float]:
    value: Any = record.get("metrics", {})
    for key in path:
        if not isinstance(value, dict) or key not in value:
            return None
        value = value[key]
    return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def cell_key(record: Dict[str, Any]) -> str:
    return f"{record['scenario']} {record['graph']} C={record['clients']}"


def load_window(window: Path) -> Dict[str, Any]:
    """Observations ``obs[round][arm][cell] = (record, feeder log text or None)``, the rounds
    planned by the runner, and the window's A15 state."""
    runner = window / "Q"
    run = json.loads((runner / "run.json").read_text()) if (runner / "run.json").exists() else {}
    obs: Dict[int, Dict[str, Dict[str, Tuple[Dict[str, Any], Optional[str]]]]] = {}
    for step in sorted(runner.glob("round*")):
        m = re.fullmatch(r"round(\d+)-(v160|a|ab)(-cont\d+)?", step.name)
        if not m or not (step / "results.jsonl").exists():
            continue
        rnd, arm = int(m.group(1)), m.group(2)
        for line in (step / "results.jsonl").read_text().splitlines():
            if not line.strip():
                continue
            rec = json.loads(line)
            key = cell_key(rec)
            log_path = step / f"feeder-r{rec.get('rep', 1)}-c{TOOL_CELLS.index(key)}.log" if key in TOOL_CELLS else None
            log = log_path.read_text(errors="replace") if log_path and log_path.exists() else None
            obs.setdefault(rnd, {}).setdefault(arm, {})[key] = (rec, log)
    swap_path = window / "swap-activity.json"
    swap = json.loads(swap_path.read_text()) if swap_path.exists() else None
    return {"obs": obs, "rounds": [r["round"] for r in run.get("rounds", [])], "run_status": run.get("status"),
            "swap": swap, "nonconforming": bool(swap is None or swap.get("nonconforming"))}


def order_interval(values: List[float]) -> Optional[Tuple[float, float, float]]:
    rule = ORDER_STATS.get(len(values))
    if rule is None:
        return None
    s = sorted(values)
    return s[rule[0] - 1], s[rule[1] - 1], rule[2]


def absolute(values: List[float]) -> Dict[str, Any]:
    iv = order_interval(values)
    return {"n": len(values), "median": statistics.median(values) if values else None,
            "interval": [iv[0], iv[1]] if iv else None}


def classify(oriented: Optional[Tuple[float, float]], threshold: float) -> str:
    if oriented is None:
        return "INCOMPLETE"
    lo, hi = oriented
    b = math.log(1 + threshold)
    if lo > b:
        return "BETTER"
    if hi < -b:
        return "WORSE"
    if lo >= -b and hi <= b:
        return "WITHIN"
    return "INCONCLUSIVE"


def compare(obs, rounds: Sequence[int], cell: str, arm: str, ref: str, path: Sequence[str], direction: int,
            threshold: float) -> Dict[str, Any]:
    """One paired comparison (section 4.1): both arms' absolute values, the per-round log
    ratios, their median and interval as raw percentages, and the oriented interval and class."""
    rows, logs, va, vr = [], [], [], []
    for rnd in rounds:
        x = obs.get(rnd, {}).get(arm, {}).get(cell)
        y = obs.get(rnd, {}).get(ref, {}).get(cell)
        a = get(x[0], path) if x else None
        r = get(y[0], path) if y else None
        if a is not None:
            va.append(a)
        if r is not None:
            vr.append(r)
        if a is None or r is None or a <= 0 or r <= 0:
            rows.append({"round": rnd, "complete": False, "arm": a, "reference": r})
            continue
        lr = math.log(a / r)
        logs.append(lr)
        rows.append({"round": rnd, "complete": True, "arm": a, "reference": r, "log_ratio": lr})
    out: Dict[str, Any] = {"cell": cell, "arm": arm, "reference": ref, "direction": "higher" if direction > 0 else "lower",
                           "threshold": threshold, "abs_arm": absolute(va), "abs_reference": absolute(vr),
                           "rounds": rows, "complete_rounds": len(logs)}
    if logs:
        med = statistics.median(logs)
        out["median_log_ratio"] = med
        out["change_pct"] = 100 * (math.exp(med) - 1)
    iv = order_interval(logs) if len(logs) == len(rounds) else None
    oriented = None
    if iv:
        lo, hi, cov = iv
        out["interval_log"] = [lo, hi]
        out["interval_coverage"] = cov
        out["interval_change_pct"] = [100 * (math.exp(lo) - 1), 100 * (math.exp(hi) - 1)]
        oriented = (lo, hi) if direction > 0 else (-hi, -lo)
        out["oriented_interval_log"] = list(oriented)
    out["class"] = classify(oriented, threshold)
    return out


def q3_shares(obs, rounds: Sequence[int], arm: str) -> Dict[str, Any]:
    rates = {c: [get(obs[r][arm][f"L2 G100k C={c}"][0], ("events_per_sec",)) for r in rounds
                 if f"L2 G100k C={c}" in obs.get(r, {}).get(arm, {})] for c in (0, 16, 64)}
    rates = {c: [v for v in vs if v is not None] for c, vs in rates.items()}
    med = {c: statistics.median(vs) if vs else None for c, vs in rates.items()}
    out: Dict[str, Any] = {"median_events_per_s": med}
    for c, rule in ((16, 0.50), (64, 0.25)):
        share = med[c] / med[0] if med[c] is not None and med[0] else None
        per_round = []
        for r in rounds:
            o = obs.get(r, {}).get(arm, {})
            if "L2 G100k C=0" in o and f"L2 G100k C={c}" in o:
                z, x = get(o["L2 G100k C=0"][0], ("events_per_sec",)), get(o[f"L2 G100k C={c}"][0], ("events_per_sec",))
                if z and x is not None:
                    per_round.append(x / z)
        out[f"share_c{c}"] = {"share": share, "rule": rule, "meets": share is not None and share >= rule,
                              "rounds_meeting": sum(1 for s in per_round if s >= rule), "rounds": len(per_round)}
    return out


def gates(obs, rounds: Sequence[int], arm: str) -> Dict[str, Any]:
    failures = []
    for r in rounds:
        for cell in F_CELLS:
            x = obs.get(r, {}).get(arm, {}).get(cell)
            if x is None:
                failures.append({"round": r, "cell": cell, "gate": "missing observation"})
                continue
            rec, log = x
            if get(rec, ("secs_to_ready",)) is None:
                failures.append({"round": r, "cell": cell, "gate": "1: ready not reached"})
            counts = {a: get(obs[r][a][cell][0], ("events",)) for a in ARMS if cell in obs.get(r, {}).get(a, {})}
            if len(counts) != len(ARMS) or len(set(counts.values())) != 1:
                failures.append({"round": r, "cell": cell, "gate": "2: applied events differ between arms",
                                 "events": counts})
            if (get(rec, ("queries", "errors")) or 0) > 0:
                failures.append({"round": r, "cell": cell, "gate": "3: query errors",
                                 "errors": get(rec, ("queries", "errors"))})
            if log is None:
                failures.append({"round": r, "cell": cell, "gate": "3: feeder log missing"})
            elif re.search(r"\sERROR\s", log):
                failures.append({"round": r, "cell": cell, "gate": "3: ERROR line in the feeder log"})
    return {"pass": not failures, "failures": failures}


def q5(win: Dict[str, Any], arm: str) -> Dict[str, Any]:
    obs, rounds = win["obs"], win["rounds"]
    cells: Dict[str, Any] = {}
    missing = [(r, a, c) for r in rounds for a in (arm, "v160") for c in Q5_CELLS if c not in obs.get(r, {}).get(a, {})]
    ok = True
    for cell in Q5_CELLS:
        def meds(a, path):
            vs = [get(obs[r][a][cell][0], path) for r in rounds if cell in obs.get(r, {}).get(a, {})]
            vs = [v for v in vs if v is not None]
            return statistics.median(vs) if vs else None
        rps, rps0 = meds(arm, ("queries", "requests_per_sec")), meds("v160", ("queries", "requests_per_sec"))
        p99, p990 = meds(arm, ("queries", "p99_ms")), meds("v160", ("queries", "p99_ms"))
        tr = rps / rps0 if rps is not None and rps0 else None
        pr = p99 / p990 if p99 is not None and p990 else None
        meets = tr is not None and pr is not None and tr >= 0.90 and pr <= 1.25
        ok = ok and meets
        cells[cell] = {"requests_per_s": rps, "requests_per_s_v160": rps0, "operations_per_s": rps * 8 if rps else None,
                       "throughput_ratio": tr, "p99_ms": p99, "p99_ms_v160": p990, "p99_ratio": pr, "meets": meets,
                       "comparisons": [compare(obs, rounds, cell, arm, "v160", path, d, t)
                                       for _, path, d, t, _ in Q5_METRICS]}
    if missing or win["nonconforming"] or len(rounds) != 6:
        verdict = "NOT MEASURED"
    else:
        verdict = "PASS" if ok else "FAIL"
    return {"arm": arm, "verdict": verdict, "cells": cells, "missing": missing,
            "nonconforming": win["nonconforming"], "rule": "throughput >= 90 % and p99 <= 125 % of v160, both cells"}


def state(met: bool, contradicted: bool) -> str:
    return "contradicted" if contradicted else "met" if met else "unresolved"


def criteria(f: Dict[str, Any], comps: Dict[str, Dict[str, Any]], q5ab: Dict[str, Any], gates_ab: Dict[str, Any],
             ab_ci: str) -> Dict[str, Any]:
    def oi(name: str, cell: str) -> Optional[List[float]]:
        return comps[f"{name}|{cell}|ab/a"].get("oriented_interval_log")

    out: Dict[str, Any] = {}
    b1 = oi("feeder_events_per_s", "L2 G100k C=16")
    out["B1"] = {"rule": "ab/a events/s at C=16: d(3) >= ln 1.10", "interval": b1,
                 "state": state(bool(b1) and b1[0] >= math.log(1.10), bool(b1) and b1[1] < math.log(1.10))}
    b2 = [(n, t, oi(n, "L2 G100k C=64")) for n, t in (("feeder_events_per_s", 0.10), ("operations_at_20s", 0.10),
                                                      ("interval_request_p99_ms", 0.25))]
    met2 = all(iv and iv[0] >= -math.log(1 + t) for _, t, iv in b2)
    con2 = any(iv and iv[1] < -math.log(1 + t) for _, t, iv in b2)
    out["B2"] = {"rule": "ab/a at C=64: events/s and operations at 20 s (10 %), interval p99 (25 %): "
                         "worst bound within the threshold", "intervals": {n: iv for n, _, iv in b2},
                 "state": state(met2, con2)}
    b3 = [oi("operations_at_20s", c) for c in ("L2 G100k C=16", "L2 G100k C=64")]
    out["B3"] = {"rule": "ab/a operations at 20 s, C=16 and C=64: d(3) >= ln 0.95", "intervals": b3,
                 "state": state(all(iv and iv[0] >= math.log(0.95) for iv in b3),
                                any(iv and iv[1] < math.log(0.95) for iv in b3))}
    out["B4"] = {"rule": "Q5 PASS for ab against v160", "q5": q5ab["verdict"],
                 "state": state(q5ab["verdict"] == "PASS", q5ab["verdict"] == "FAIL")}
    out["B5"] = {"rule": "arm ab passes every gate; knotrel#381 CI on the frozen head passes", "gates_pass": gates_ab["pass"],
                 "ci": ab_ci, "state": state(gates_ab["pass"] and ab_ci == "pass", (not gates_ab["pass"]) or ab_ci == "fail")}
    states = [c["state"] for c in out.values()]
    if all(s == "met" for s in states):
        rec = "RECOMMEND B"
    elif any(s == "contradicted" for s in states):
        rec = "DO NOT RECOMMEND B"
    else:
        rec = "UNRESOLVED"
    return {"criteria": out, "recommendation": rec}


def evaluate(fwin: Dict[str, Any], qwin: Dict[str, Any], ab_ci: str) -> Dict[str, Any]:
    obs, rounds = fwin["obs"], fwin["rounds"]
    comps: Dict[str, Dict[str, Any]] = {}
    for name, path, d, t, role in F_METRICS:
        for cell in F_CELLS:
            if cell == "L2 G100k C=0" and path[0] == "queries":
                continue  # no query clients at C=0
            for arm, ref in PAIRS:
                c = compare(obs, rounds, cell, arm, ref, path, d, t)
                c.update({"metric": name, "role": role})
                comps[f"{name}|{cell}|{arm}/{ref}"] = c
    q5s = {arm: q5(qwin, arm) for arm in ("a", "ab")}
    g = {arm: gates(obs, rounds, arm) for arm in ARMS}
    decision = criteria(fwin, comps, q5s["ab"], g["ab"], ab_ci)
    fallback = {"a_q5": q5s["a"]["verdict"], "a_gates_pass": g["a"]["pass"],
                "a_ships": q5s["a"]["verdict"] == "PASS" and g["a"]["pass"],
                "trade_off_required_for": [arm for arm in ("a", "ab") if q5s[arm]["verdict"] == "FAIL"]}
    return {"schema": "v170q-feeders-1",
            "block_f": {"rounds": rounds, "run_status": fwin["run_status"], "nonconforming": fwin["nonconforming"],
                        "swap": fwin["swap"]},
            "block_q5": {"rounds": qwin["rounds"], "run_status": qwin["run_status"],
                         "nonconforming": qwin["nonconforming"], "swap": qwin["swap"]},
            "comparisons": comps, "q3_shares": {arm: q3_shares(obs, rounds, arm) for arm in ARMS},
            "q5": q5s, "gates": g, "adoption": decision, "fallback": fallback}


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("f_window", type=Path)
    parser.add_argument("q5_window", type=Path)
    parser.add_argument("--ab-ci", choices=("pass", "fail", "unknown"), required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    result = evaluate(load_window(args.f_window), load_window(args.q5_window), args.ab_ci)
    args.out.write_text(json.dumps(result, indent=1) + "\n")
    a = result["adoption"]
    print(json.dumps({"recommendation": a["recommendation"],
                      "criteria": {k: v["state"] for k, v in a["criteria"].items()},
                      "q5": {k: v["verdict"] for k, v in result["q5"].items()}, "fallback": result["fallback"]}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
