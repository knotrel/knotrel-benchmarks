#!/usr/bin/env python3
"""Analysis of the v1.5.0 qualification storage blocks (``run_v150q_storage.py``).

    analyze_v150q_storage.py --run DIR --out-json storage-analysis.json --out-md storage.md
        [--limit-ns E] [--allow-preparatory]

Plan ``results/v1.5.0-qualification/PLAN.md`` sections 4.2-4.5 and 6.

* **D-reg** (deciding). Per metric, the paired log ratios of the 12 measured pairs:
  ``ln(cand / ref)`` for ack latency p99, ``ln(ref / cand)`` for acknowledged batches/s
  (``analyze_cf5.log_ratio``). Statistic: their median. Interval ``[r(3), r(10)]`` of the
  sorted ratios (one-based; coverage 96.14 %, plan 4.4). Class by ``analyze_cf5.regression``
  (rule ``regression``, imported, not re-implemented) against ``ln(1 + m)``, m = 10 %
  (throughput) and 25 % (p99): PASS if ``r(10) <= ln(1 + m)``, REGRESSION if
  ``r(3) > ln(1 + m)``, otherwise INCONCLUSIVE. With ``--limit-ns E`` the p99 metric gets
  the CF5 section 6.1 TIMER_LIMITED rule: an arm median at most 2E, or a class that changes
  on ``[r(3) - d, r(10) + d]`` with ``d = ln(1 + E/(cand - E)) + ln(1 + E/(ref - E))`` over
  the arm medians (``class_without_limit`` published, never counted). Without 12 complete
  pairs a metric has no class (INCOMPLETE). Log bytes per batch is descriptive. An A5
  exhausted retry in any D-reg observation is listed as non-PASS for a disposition.
* **Descriptive blocks** (D3-gate, D-reclaim, B-gate, P1-gate, C3): medians and figures;
  C3's safety conditions, the maximum safe N per class and a separately labelled linear
  extrapolation of the RSS slope to 8 GiB.
* **Gates**: per gated block, the records, oracle pairs and wrong answers re-checked here,
  and the runner's own stop: a correctness-gate stop (exit 3) in a block, or any wrong
  answer, is FAIL; the overall gate verdict is FAIL if any block fails.
"""

from __future__ import annotations

import argparse
import json
import math
import statistics
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cli_paths import confined, confined_directory  # noqa: E402
from analyze_cf5 import log_ratio, regression  # noqa: E402

SCHEMA = "v150q-storage-analysis-1"
PAIRS = 12
LOWER, UPPER = 3, 10           # one-based order statistics at n = 12 (plan 4.4)
COVERAGE = 0.9614
DREG_METRICS = (
    # name, direction, margin (None: descriptive), kind
    ("batches_per_s", "higher_is_better", 0.10, "throughput"),
    ("ack_p99_ns", "lower_is_better", 0.25, "tail"),
    ("log_bytes_per_batch", "lower_is_better", None, "descriptive"),
)
GATED_BLOCKS = ("D-reg", "D3-gate", "D-reclaim", "B-gate", "P1-gate")
C3_RSS_LIMIT = 8 << 30


def load(path: Path) -> List[Dict[str, Any]]:
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def med(values: Sequence[Optional[float]]) -> Dict[str, Any]:
    values = [v for v in values if v is not None]
    if not values:
        return {"n": 0}
    return {"median": statistics.median(values), "min": min(values), "max": max(values),
            "n": len(values)}


def ms(ns: Optional[float]) -> Optional[float]:
    return None if ns is None else ns / 1e6


def mib(b: Optional[float]) -> Optional[float]:
    return None if b is None else b / 2 ** 20


def pct(values: Sequence[float], q: float) -> Optional[float]:
    if not values:
        return None
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, max(0, int(q * len(ordered) + 0.999999) - 1))]


# --- D-reg -------------------------------------------------------------------------------------

def order_interval(ratios: Sequence[float]) -> Optional[Tuple[float, float]]:
    """``[r(3), r(10)]`` of exactly 12 ratios; ``None`` otherwise."""
    if len(ratios) != PAIRS:
        return None
    ordered = sorted(ratios)
    return ordered[LOWER - 1], ordered[UPPER - 1]


def classify_metric(cand: Sequence[float], ref: Sequence[float], direction: str,
                    margin: Optional[float], limit_ns: Optional[float] = None,
                    kind: str = "") -> Dict[str, Any]:
    """The plan 4.4 rule on paired values (index i of ``cand`` and ``ref`` is pair i)."""
    ratios = [log_ratio(c, r, direction) for c, r in zip(cand, ref)]
    out: Dict[str, Any] = {"pairs": len(ratios), "log_ratios": ratios,
                           "cand_median": statistics.median(cand) if cand else None,
                           "ref_median": statistics.median(ref) if ref else None,
                           "statistic": statistics.median(ratios) if ratios else None,
                           "margin": margin,
                           "threshold": None if margin is None else math.log(1 + margin)}
    interval = order_interval(ratios)
    out["interval"] = list(interval) if interval else None
    out["interval_coverage"] = COVERAGE if interval else None
    if margin is None:
        out["class"] = "DESCRIPTIVE"
        return out
    if interval is None:
        out["class"] = "INCOMPLETE"
        return out
    lo, hi = interval
    verdict = regression(lo, hi, margin)
    if limit_ns is not None and kind == "tail":
        cm, rm = out["cand_median"], out["ref_median"]
        if cm <= 2 * limit_ns or rm <= 2 * limit_ns:
            out.update({"class": "TIMER_LIMITED", "class_without_limit": verdict,
                        "timer_limited_reason": "an arm median is at most 2E"})
            return out
        delta = math.log(1 + limit_ns / (cm - limit_ns)) + math.log(1 + limit_ns / (rm - limit_ns))
        widened = regression(lo - delta, hi + delta, margin)
        out["limit_delta"] = delta
        if widened != verdict:
            out.update({"class": "TIMER_LIMITED", "class_without_limit": verdict,
                        "timer_limited_reason": "the class changes within the limit"})
            return out
    out["class"] = verdict
    return out


def analyze_dreg(records: List[Dict[str, Any]], limit_ns: Optional[float]) -> Dict[str, Any]:
    by_pair: Dict[int, Dict[str, Dict[str, Any]]] = defaultdict(dict)
    warmups = 0
    for r in records:
        if r.get("warmup"):
            warmups += 1
            continue
        by_pair[r["pair"]][r["arm"]] = r
    complete = sorted(p for p, arms in by_pair.items() if {"cand", "ref"} <= set(arms))
    metrics = {}
    for name, direction, margin, kind in DREG_METRICS:
        usable = [p for p in complete if by_pair[p]["cand"].get(name) is not None
                  and by_pair[p]["ref"].get(name) is not None]
        metrics[name] = {"direction": direction, "kind": kind, **classify_metric(
            [by_pair[p]["cand"][name] for p in usable], [by_pair[p]["ref"][name] for p in usable],
            direction, margin, limit_ns, kind)}
    exhausted = [{"pair": r["pair"], "arm": r["arm"], "exhausted": r["a5"]["exhausted"]}
                 for r in records if (r.get("a5") or {}).get("exhausted")]
    order = [{"pair": p, "first": min(by_pair[p].values(), key=lambda r: r["position"])["arm"]}
             for p in complete]
    return {"pairs_complete": len(complete), "pairs_expected": PAIRS,
            "warmup_observations": warmups, "metrics": metrics, "order": order,
            "candidate_first": sum(o["first"] == "cand" for o in order),
            "a5_busy": sum((r.get("a5") or {}).get("busy", 0) for r in records),
            "a5_exhausted": exhausted, "non_pass_for_disposition": bool(exhausted) or any(
                m["class"] in ("REGRESSION", "INCONCLUSIVE", "TIMER_LIMITED", "INCOMPLETE")
                for m in metrics.values() if m["margin"] is not None),
            "per_arm": {arm: {"batches_per_s": med([r["batches_per_s"] for r in records
                                                    if r["arm"] == arm and not r.get("warmup")]),
                              "ack_p99_ms": med([ms(r["ack_p99_ns"]) for r in records
                                                 if r["arm"] == arm and not r.get("warmup")]),
                              "log_bytes_per_batch": med([r.get("log_bytes_per_batch")
                                                          for r in records if r["arm"] == arm
                                                          and not r.get("warmup")]),
                              "checkpoints_published": med([r.get("checkpoints_published")
                                                            for r in records if r["arm"] == arm]),
                              "segments_removed": med([r["segments"]["removed"] for r in records
                                                       if r["arm"] == arm])}
                        for arm in ("cand", "ref")}}


# --- Descriptive blocks ------------------------------------------------------------------------

def gate_count(records: Sequence[Dict[str, Any]]) -> Dict[str, int]:
    gated = wrong = pairs = 0
    for r in records:
        for key in ("gate", "source_gate"):
            g = r.get(key)
            if isinstance(g, dict) and "oracle_wrong" in g:
                gated += 1
                wrong += g["oracle_wrong"]
                pairs += g["oracle_pairs"]
    return {"gated_records": gated, "oracle_pairs": pairs, "oracle_wrong": wrong}


def analyze_d3(records: List[Dict[str, Any]]) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    groups: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for r in records:
        groups[f"{r['arm']}/{r['config']}"].append(r)
    for name, rs in sorted(groups.items()):
        out[name] = {"ready_ms": med([ms(r["ready_ns"]) for r in rs]),
                     "tail_log_mib": med([mib(r["tail_log_bytes"]) for r in rs]),
                     "replayed_records": med([(r.get("recovery") or {}).get("replayed")
                                              for r in rs]),
                     "segments_before_recovery": med([len(r.get("segments_before_recovery", {}))
                                                      for r in rs]),
                     "segments_after_recovery": med([len(r.get("segments_after_recovery", {}))
                                                     for r in rs]),
                     "segments_removed_at_recovery": med([len(r.get(
                         "segments_removed_at_recovery", [])) for r in rs]),
                     "log_removed_segments": med([r.get("log_removed_segments") for r in rs]),
                     "final_acked_all": all(r["final_acked"] for r in rs),
                     **gate_count(rs)}
    return out


def checkpoint_publications(changes: Sequence[Sequence[Any]]) -> List[int]:
    out, seen = [], None
    for t, names in changes:
        final = {n for n in names if not n.endswith(".tmp") and n != "store.lock"}
        if seen is not None and final - seen:
            out.append(t)
        seen = final
    return out


def checkpoint_windows(changes: Sequence[Sequence[Any]]) -> List[Tuple[int, int]]:
    """Intervals while a ``.tmp`` checkpoint file exists (as the v1.4.0 D4 analysis)."""
    windows, start = [], None
    for t, names in changes:
        tmp = any(n.endswith(".tmp") for n in names)
        if tmp and start is None:
            start = t
        elif not tmp and start is not None:
            windows.append((start, t))
            start = None
    return windows


def removal_delays(publications: Sequence[int], removals: Sequence[int]
                   ) -> List[Dict[str, Any]]:
    """For each checkpoint publication, the delay to the first segment removal at or after
    it, and whether another publication came first."""
    out = []
    removals = sorted(removals)
    for i, t in enumerate(publications):
        nxt = next((r for r in removals if r >= t), None)
        following = publications[i + 1] if i + 1 < len(publications) else None
        out.append({"t": t, "delay_ns": None if nxt is None else nxt - t,
                    "before_next_checkpoint": None if nxt is None else
                    (following is None or nxt < following)})
    return out


def analyze_reclaim(records: List[Dict[str, Any]]) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    for r in records:
        events = r.get("segment_events", [])
        removals = [e[0] for e in events if e[1] == "remove"]
        pubs = checkpoint_publications(r.get("checkpoint_changes", []))
        data = [d["data"]["bytes"] for d in r.get("dir_samples", [])]
        segs = [d["wal_segments"] for d in r.get("dir_samples", [])]
        name = f"{r['arm']}/{r['config']}"
        item: Dict[str, Any] = {
            "segments": r.get("segments"), "checkpoints_published": len(pubs),
            "segment_removal_events": len(removals),
            "data_dir_mib": {"first": mib(data[0]) if data else None,
                             "peak": mib(max(data)) if data else None,
                             "final": mib(data[-1]) if data else None},
            "wal_segments": {"max": max(segs) if segs else None,
                             "final": segs[-1] if segs else None},
            "a5": r.get("a5")}
        if r["config"] != "backup-hold":
            delays = removal_delays(pubs, removals)
            first_delays = [d["delay_ns"] for d in delays if d["delay_ns"] is not None]
            windows = checkpoint_windows(r.get("checkpoint_changes", []))
            samples = r.get("write_samples", [])
            during = [lat for t, lat in samples if any(a <= t <= b for a, b in windows)]
            outside = [lat for t, lat in samples if not any(a <= t <= b for a, b in windows)]
            item.update({
                "batches_per_s": r["window"]["ok_per_s"],
                "write_p99_ms": ms(r["window"]["latency_ns"].get("p99")),
                "checkpoint_to_first_removal_ms": med([ms(d) for d in first_delays]),
                "checkpoints_without_later_removal": sum(d["delay_ns"] is None for d in delays),
                "removal_before_next_checkpoint": sum(bool(d["before_next_checkpoint"])
                                                      for d in delays),
                "write_p99_during_checkpoint_ms": ms(pct(during, 0.99)), "n_during": len(during),
                "write_p99_outside_checkpoint_ms": ms(pct(outside, 0.99)),
                "n_outside": len(outside),
                "errors": sum(r["window"]["errors"].values())})
        else:
            t_req, t_done = r["t_request_ns"], r["t_done_ns"]
            in_backup = [t for t in removals if t_req <= t <= t_done]
            after = sorted(t for t in removals if t > t_done)
            live = 0
            counts = []
            for e in sorted(events, key=lambda e: e[0]):
                live += 1 if e[1] == "add" else -1
                counts.append((e[0], live))
            base = r["segments"]["initial"]

            def live_at(t: int) -> int:
                last = [c for tt, c in counts if tt <= t]
                return base + (last[-1] if last else 0)
            during_max = max([base + c for tt, c in counts if t_req <= tt <= t_done] or
                             [live_at(t_req)])
            item.update({
                "backup_ms": ms(t_done - t_req),
                "backup_duration_ms": (r.get("backup") or {}).get("duration_ms"),
                "segments_at_request": live_at(t_req), "segments_max_during": during_max,
                "segments_at_done": live_at(t_done),
                "segments_1s_after_done": live_at(t_done + 1_000_000_000),
                "removals_during_backup": len(in_backup),
                "first_removal_after_done_ms": ms(after[0] - t_done) if after else None,
                "removals_within_1s_after_done": sum(1 for t in after
                                                     if t <= t_done + 1_000_000_000),
                "checkpoints_during_backup": sum(1 for t in pubs if t_req <= t <= t_done),
                "first_checkpoint_after_done_ms": next((ms(t - t_done) for t in pubs
                                                        if t > t_done), None)})
        out[name] = item
    return out


def analyze_b(records: List[Dict[str, Any]]) -> Dict[str, Any]:
    groups: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for r in records:
        groups[r["config"]].append(r)
    out: Dict[str, Any] = {}
    for cfg, rs in groups.items():
        item: Dict[str, Any] = {"observations": len(rs), "wall_ms": med([ms(r.get("wall_ns"))
                                                                         for r in rs]),
                                "rss_peak_mib": med([None if r.get("rss_peak_kib") is None
                                                     else r["rss_peak_kib"] / 1024 for r in rs]),
                                "statuses": sorted({r.get("status") for r in rs
                                                    if r.get("status") is not None}),
                                **gate_count(rs)}
        if cfg == "backup-100k":
            item.update({"size_mib": med([mib(r.get("size_bytes")) for r in rs]),
                         "write_p99_during_ms": med([ms(r["write_during_ns"].get("p99"))
                                                     for r in rs]),
                         "write_p99_outside_ms": med([ms(r["write_outside_ns"].get("p99"))
                                                      for r in rs]),
                         "a5_exhausted": sum((r.get("a5") or {}).get("exhausted", 0)
                                             for r in rs)})
        out[cfg] = item
    return out


def analyze_p1(records: List[Dict[str, Any]]) -> Dict[str, Any]:
    return {"observations": len(records),
            "snapshot_ms": med([ms(r["snapshot_wall_ns"]) for r in records]),
            "size_mib": med([mib(r["size_bytes"]) for r in records]),
            "catching_up_ms": med([ms(r["catching_up_ns"]) for r in records]),
            "ready_ms": med([ms(r["ready_ns"]) for r in records]),
            "status_sequences": sorted({json.dumps(r["status_sequence"]) for r in records}),
            **gate_count(records)}


def analyze_c3(records: List[Dict[str, Any]]) -> Dict[str, Any]:
    steps = []
    for r in records:
        if r.get("skipped"):
            steps.append({"config": r["config"], "class": r["class"], "graphs": r["graphs"],
                          "arm": r["arm"], "cluster": r["cluster"], "skipped": True,
                          "reason": r.get("reason"),
                          "predicted_rss_gib": None if r.get("predicted_rss_bytes") is None
                          else r["predicted_rss_bytes"] / 2 ** 30})
            continue
        rs = r["restart"]
        steps.append({
            "config": r["config"], "class": r["class"], "graphs": r["graphs"], "arm": r["arm"],
            "cluster": r["cluster"], "skipped": False,
            "rss_mib": r["rss_kib"] / 1024 if r.get("rss_kib") else None,
            "rss_one_graph_mib": r["rss_one_graph_kib"] / 1024 if r.get("rss_one_graph_kib")
            else None,
            "rss_per_graph_kib": None if r.get("rss_per_graph_bytes") is None
            else r["rss_per_graph_bytes"] / 1024,
            "probe_p99_ms": ms(r["probe"]["latency_ns"].get("p99")),
            "probe_one_graph_p99_ms": ms(r["probe_one_graph"]["latency_ns"].get("p99")),
            "probe_requests_per_s": r["probe"]["requests_per_s"],
            "errors": r["errors"], "swap_delta": r["swap_delta"],
            "catalog_kib": None if r.get("catalog_bytes") is None else r["catalog_bytes"] / 1024,
            "restart_measured": rs.get("measured", False),
            "restart_ready_ms": ms(rs.get("ready_ns")),
            "restart_owned_ms": ms(rs.get("owned_ns")),
            "restart_rss_mib": rs["rss_kib"] / 1024 if rs.get("rss_kib") else None,
            "restart_note": rs.get("reason"), "setup_s": r.get("setup_s"),
            "creation_retries": r.get("creation_retries"),
            "safety": r["safety"]})
    max_safe: Dict[str, Any] = {}
    extrapolation: Dict[str, Any] = {}
    for cls in ("empty", "standalone"):
        own = [s for s in steps if s["class"] == cls and s["arm"] == "cand" and not s["cluster"]
               and not s["skipped"]]
        safe = [s["graphs"] for s in own if s["safety"]["safe"]]
        max_safe[cls] = {"max_safe_graphs": max(safe) if safe else None,
                         "steps_measured": [s["graphs"] for s in own],
                         "unsafe_steps": [s["graphs"] for s in own if not s["safety"]["safe"]],
                         "startup_condition_measured": all(s["safety"]["startup_measured"]
                                                           for s in own) if own else None}
        if own and own[-1].get("rss_per_graph_kib"):
            last = own[-1]
            slope = last["rss_per_graph_kib"] * 1024
            base = last["rss_one_graph_mib"] * 2 ** 20
            extrapolation[cls] = {
                "label": "EXTRAPOLATION (linear in the RSS slope of the largest measured step; "
                         "not a measurement)",
                "from_step": last["graphs"], "bytes_per_graph": slope,
                "graphs_at_8gib": int((C3_RSS_LIMIT - base) / slope) if slope > 0 else None}
    pick = {s["config"]: s for s in steps if not s["skipped"]}

    def find(cls: str, graphs: int, arm: str, cluster: bool) -> Optional[Dict[str, Any]]:
        return next((s for s in pick.values() if s["class"] == cls and s["graphs"] == graphs
                     and s["arm"] == arm and s["cluster"] == cluster), None)
    comparisons = {}
    refs = [s for s in steps if s["arm"] == "ref" and not s["skipped"]]
    for ref in refs:
        cand = find(ref["class"], ref["graphs"], "cand", False)
        if cand:
            comparisons[f"v1.4.0 vs candidate, {ref['class']} {ref['graphs']}"] = {
                k: {"ref": ref[k], "cand": cand[k]} for k in
                ("rss_per_graph_kib", "rss_mib", "restart_ready_ms", "catalog_kib")}
    for cl in [s for s in steps if s["cluster"] and not s["skipped"]]:
        off = find(cl["class"], cl["graphs"], "cand", False)
        if off:
            comparisons[f"cluster on vs off, {cl['class']} {cl['graphs']}"] = {
                k: {"off": off[k], "on": cl[k]} for k in
                ("rss_per_graph_kib", "rss_mib", "restart_ready_ms", "restart_owned_ms",
                 "catalog_kib")}
    return {"steps": steps, "max_safe": max_safe, "extrapolation": extrapolation,
            "comparisons": comparisons}


# --- Gates and report --------------------------------------------------------------------------

def gates_table(blocks: Dict[str, List[Dict[str, Any]]], status: Dict[str, Any],
                ran: Sequence[str]) -> Dict[str, Any]:
    rows = {}
    for block in GATED_BLOCKS:
        rs = blocks.get(block, [])
        counts = gate_count(rs)
        failed_here = status.get("failed_block") == block and status.get("gate_failure")
        if failed_here or counts["oracle_wrong"]:
            verdict = "FAIL"
        elif block not in ran:
            verdict = "NOT_RUN"
        elif status.get("state") != "complete" and (status.get("failed_block") == block
                                                    or not rs):
            verdict = "INCOMPLETE"
        else:
            verdict = "PASS"
        rows[block] = {"observations": len(rs), **counts, "verdict": verdict,
                       "cause": status.get("end_cause") if failed_here else None}
    overall = "FAIL" if any(r["verdict"] == "FAIL" for r in rows.values()) else \
        "INCOMPLETE" if any(r["verdict"] == "INCOMPLETE" for r in rows.values()) else "PASS"
    return {"blocks": rows, "overall": overall}


def summarize(run: Path, limit_ns: Optional[float], allow_preparatory: bool) -> Dict[str, Any]:
    raw = load(run / "raw.jsonl")
    status = json.loads((run / "status.json").read_text())
    meta = json.loads((run / "record.json").read_text())
    preparatory = bool(meta.get("preparatory")) or any(r.get("preparatory") for r in raw)
    if preparatory and not allow_preparatory:
        raise SystemExit("preparatory run (--smoke): pass --allow-preparatory to summarize it")
    blocks: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for r in raw:
        blocks[r["block"]].append(r)
    s: Dict[str, Any] = {"schema": SCHEMA, "preparatory": preparatory,
                         "server_sha256": meta.get("server_sha256"),
                         "status": status, "blocks_run": meta.get("blocks")}
    if blocks.get("D-reg"):
        s["D-reg"] = analyze_dreg(blocks["D-reg"], limit_ns)
    if blocks.get("D3-gate"):
        s["D3-gate"] = analyze_d3(blocks["D3-gate"])
    if blocks.get("D-reclaim"):
        s["D-reclaim"] = analyze_reclaim(blocks["D-reclaim"])
    if blocks.get("B-gate"):
        s["B-gate"] = analyze_b(blocks["B-gate"])
    if blocks.get("P1-gate"):
        s["P1-gate"] = analyze_p1(blocks["P1-gate"])
    if blocks.get("C3"):
        s["C3"] = analyze_c3(blocks["C3"])
    s["gates"] = gates_table(blocks, status, meta.get("blocks", []))
    return s


def fmt(value: Any, digits: int = 2) -> str:
    if value is None:
        return "—"
    if isinstance(value, dict) and "median" in value:
        return fmt(value["median"], digits)
    if isinstance(value, dict) and value.get("n") == 0:
        return "—"
    if isinstance(value, dict):
        return "{" + ", ".join(f"{k} {fmt(v, digits)}" for k, v in value.items()) + "}"
    if isinstance(value, float):
        return f"{value:.{digits}f}"
    return str(value)


def markdown(s: Dict[str, Any]) -> str:
    lines = ["# v1.5.0 qualification: storage blocks", ""]
    if s["preparatory"]:
        lines += ["**PREPARATORY (smoke) run: no figure here is data.**", ""]
    lines += [f"Run state: `{s['status'].get('state')}` ({s['status'].get('end_cause')}).", ""]
    lines += ["## Gates", "", "| Block | Observations | Gated records | Oracle pairs | Wrong | "
              "Verdict |", "| --- | --- | --- | --- | --- | --- |"]
    for block, row in s["gates"]["blocks"].items():
        lines.append(f"| {block} | {row['observations']} | {row['gated_records']} | "
                     f"{row['oracle_pairs']} | {row['oracle_wrong']} | **{row['verdict']}** |")
    lines += ["", f"Overall gates: **{s['gates']['overall']}**.", ""]
    if "D-reg" in s:
        d = s["D-reg"]
        lines += ["## D-reg (deciding, paired, plan 4.4)", "",
                  f"Complete pairs: {d['pairs_complete']} of {d['pairs_expected']} "
                  f"(candidate first in {d['candidate_first']}); interval [r(3), r(10)], "
                  "coverage 96.14 %.", "",
                  "| Metric | cand median | ref median | median log ratio | interval | "
                  "threshold | Class |", "| --- | --- | --- | --- | --- | --- | --- |"]
        for name, m in d["metrics"].items():
            interval = "—" if not m["interval"] else \
                f"[{m['interval'][0]:+.4f}, {m['interval'][1]:+.4f}]"
            lines.append(f"| {name} | {fmt(m['cand_median'])} | {fmt(m['ref_median'])} | "
                         f"{fmt(m['statistic'], 4)} | {interval} | {fmt(m['threshold'], 4)} | "
                         f"**{m['class']}** |")
        if d["a5_exhausted"]:
            lines += ["", f"A5 exhausted retries (non-PASS, for a disposition): "
                          f"{d['a5_exhausted']}"]
        lines.append("")
    if "D3-gate" in s:
        lines += ["## D3-gate (times descriptive)", "", "| Arm/config | ready ms | replayed | "
                  "segments before/after recovery | removed (server log) |",
                  "| --- | --- | --- | --- | --- |"]
        for name, d in s["D3-gate"].items():
            lines.append(f"| {name} | {fmt(d['ready_ms'])} | {fmt(d['replayed_records'])} | "
                         f"{fmt(d['segments_before_recovery'])}/"
                         f"{fmt(d['segments_after_recovery'])} | "
                         f"{fmt(d['log_removed_segments'])} |")
        lines.append("")
    if "D-reclaim" in s:
        lines += ["## D-reclaim (descriptive)", ""]
        for name, d in s["D-reclaim"].items():
            lines.append(f"- **{name}**: " + ", ".join(
                f"{k} {fmt(v)}" for k, v in d.items() if k not in ("a5", "segments")))
        lines.append("")
    if "B-gate" in s:
        lines += ["## B-gate", ""]
        for name, d in s["B-gate"].items():
            lines.append(f"- **{name}**: " + ", ".join(f"{k} {fmt(v)}" for k, v in d.items()))
        lines.append("")
    if "P1-gate" in s:
        lines += ["## P1-gate", "", "- " + ", ".join(
            f"{k} {fmt(v)}" for k, v in s["P1-gate"].items() if k != "status_sequences"), ""]
    if "C3" in s:
        c = s["C3"]
        lines += ["## C3 resident capacity (descriptive)", "",
                  "| Step | RSS MiB | KiB/graph | probe p99 ms (1 graph) | errors | swapins/outs | "
                  "restart ready ms | owned ms | catalog KiB | safe |",
                  "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
        for st in c["steps"]:
            if st["skipped"]:
                lines.append(f"| {st['config']} | skipped: {st['reason']} | | | | | | | | |")
                continue
            sw = st["swap_delta"]
            lines.append(
                f"| {st['config']} | {fmt(st['rss_mib'], 1)} | {fmt(st['rss_per_graph_kib'], 1)} | "
                f"{fmt(st['probe_p99_ms'], 3)} ({fmt(st['probe_one_graph_p99_ms'], 3)}) | "
                f"{st['errors']} | {sw.get('swapins')}/{sw.get('swapouts')} | "
                f"{fmt(st['restart_ready_ms'])} | {fmt(st['restart_owned_ms'])} | "
                f"{fmt(st['catalog_kib'], 1)} | {'yes' if st['safety']['safe'] else 'no'} |")
        lines += ["", "Maximum safe N (measured): " + ", ".join(
            f"{cls} {fmt(v['max_safe_graphs'])}" for cls, v in c["max_safe"].items()), ""]
        for cls, e in c["extrapolation"].items():
            lines.append(f"- {e['label']}: {cls}, {fmt(e['graphs_at_8gib'])} graphs at 8 GiB "
                         f"(from N = {e['from_step']})")
        lines.append("")
    return "\n".join(lines) + "\n"


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run", required=True)
    ap.add_argument("--out-json", required=True)
    ap.add_argument("--out-md")
    ap.add_argument("--limit-ns", type=float,
                    help="CF5 section 6.1 measurement limit E for the D-reg p99 metric")
    ap.add_argument("--allow-preparatory", action="store_true")
    args = ap.parse_args(argv)
    run = confined_directory(args.run, "--run")
    s = summarize(run, args.limit_ns, args.allow_preparatory)
    confined(args.out_json, "--out-json").write_text(json.dumps(s, indent=1, sort_keys=True)
                                                     + "\n")
    if args.out_md:
        confined(args.out_md, "--out-md").write_text(markdown(s))
    print(json.dumps({"gates": s["gates"]["overall"],
                      "d_reg": {k: v["class"] for k, v in s.get("D-reg", {}).get("metrics",
                                                                                 {}).items()}}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
