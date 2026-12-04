#!/usr/bin/env python3
"""Summary of the v1.4.0 qualification storage blocks (plan section 4.3, A1, A5).

Reads the storage runner's ``raw.jsonl`` and ``status.json`` (and the P2X step's) and writes
one JSON summary: descriptive figures per block, the correctness gates that ran, and the A5
busy-retry counts. It classifies nothing: the blocks are descriptive (plan section 6, D4) and
the runner itself stops on a failed gate (exit 3), so a complete run means every gate passed.
This script re-checks that every gated record carries ``oracle_wrong == 0``.

    analyze_v140q_storage.py --storage DIR --p2x DIR --out storage-summary.json
"""
from __future__ import annotations

import argparse
import json
import statistics
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cli_paths import confined, confined_directory  # noqa: E402


def load(path: Path) -> List[Dict[str, Any]]:
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def med(values: List[float]) -> Dict[str, Any]:
    values = [v for v in values if v is not None]
    if not values:
        return {"n": 0}
    return {"median": statistics.median(values), "min": min(values), "max": max(values), "n": len(values)}


def ms(ns: float | None) -> float | None:
    return None if ns is None else ns / 1e6


def by_config(records: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
    out: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for r in records:
        out[r["config"]].append(r)
    return dict(out)


def gate_check(records: List[Dict[str, Any]]) -> Dict[str, Any]:
    gated = wrong = pairs = 0
    for r in records:
        for key in ("gate", "source_gate"):
            g = r.get(key)
            if isinstance(g, dict) and "oracle_wrong" in g:
                gated += 1
                wrong += g["oracle_wrong"]
                pairs += g["oracle_pairs"]
    return {"gated_records": gated, "oracle_pairs": pairs, "oracle_wrong": wrong}


def a5_total(records: List[Dict[str, Any]]) -> Dict[str, Any]:
    keys = ("logical", "attempts", "busy", "retries", "exhausted")
    total = {k: 0 for k in keys}
    serial_busy = 0
    for r in records:
        a = r.get("a5") or {}
        for k in keys:
            total[k] += a.get(k, 0)
        serial_busy += sum(v.get("busy", 0) if isinstance(v, dict) else 0 for v in a.get("serial", {}).values())
    total["serial_busy"] = serial_busy
    return total


def summarize(storage: Path, p2x: Path) -> Dict[str, Any]:
    raw = load(storage / "raw.jsonl")
    raw_p2x = load(p2x / "raw.jsonl")
    blocks: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for r in raw + raw_p2x:
        if r.get("preparatory"):
            raise SystemExit("preparatory record in the formal run")
        blocks[r["block"]].append(r)
    s: Dict[str, Any] = {"schema": "v140q-storage-summary-1",
                         "status": json.loads((storage / "status.json").read_text()),
                         "status_p2x": json.loads((p2x / "status.json").read_text())}

    fs = blocks["FS"][0]
    s["FS"] = {"syncs": fs["syncs"], "latency_ms": {k: ms(v) for k, v in fs["latency_ns"].items() if k != "n"}}

    d1 = {}
    for cfg, rs in by_config(blocks["D1"]).items():
        d1[cfg] = {"target": rs[0]["target"], "clients": rs[0]["clients"], "batch": rs[0]["batch"],
                   "batches_per_s": med([r["batches_per_s"] for r in rs]),
                   "ops_per_s": med([r["ops_per_s"] for r in rs]),
                   "p50_ms": med([ms(r["window"]["latency_ns"]["p50"]) for r in rs]),
                   "p95_ms": med([ms(r["window"]["latency_ns"]["p95"]) for r in rs]),
                   "p99_ms": med([ms(r["window"]["latency_ns"]["p99"]) for r in rs]),
                   "log_bytes_per_batch": med([r.get("log_bytes_per_batch") for r in rs]),
                   "log_bytes_per_op": med([r.get("log_bytes_per_op") for r in rs]),
                   "errors": sum(sum(r["window"]["errors"].values()) for r in rs)}
    s["D1"] = d1

    d2 = {}
    for cfg, rs in by_config(blocks["D2"]).items():
        d2[cfg] = {"read_p50_ms": med([ms(r["reads"]["latency_ns"]["p50"]) for r in rs]),
                   "read_p99_ms": med([ms(r["reads"]["latency_ns"]["p99"]) for r in rs]),
                   "reads_per_s": med([r["reads"]["ok_per_s"] for r in rs]),
                   "writes_per_s": med([r["writes"]["ok_per_s"] for r in rs]),
                   "errors": sum(sum(r["reads"]["errors"].values()) + sum(r["writes"]["errors"].values())
                                 for r in rs)}
    s["D2"] = d2

    d3 = {}
    for cfg, rs in by_config(blocks["D3"]).items():
        d3[cfg] = {"ready_ms": med([ms(r["ready_ns"]) for r in rs]),
                   "tail_log_mib": med([r["tail_log_bytes"] / 2 ** 20 for r in rs]),
                   "replayed_records": med([r["recovery"]["replayed"] for r in rs]),
                   "final_acked_all": all(r["final_acked"] for r in rs),
                   **gate_check(rs)}
    s["D3"] = d3

    d4 = {}
    for r in blocks["D4"]:
        samples = r["write_samples"]
        changes = r["snapshot_dir_changes"]
        # checkpoint windows: while a snapshot .tmp file exists in the snapshots directory
        windows, start = [], None
        for t, names in changes:
            tmp = any(n.endswith(".tmp") for n in names)
            if tmp and start is None:
                start = t
            elif not tmp and start is not None:
                windows.append((start, t))
                start = None
        during = [lat for t, lat in samples if any(a <= t <= b for a, b in windows)]
        outside = [lat for t, lat in samples if not any(a <= t <= b for a, b in windows)]

        def p(vals: List[float], q: float) -> float | None:
            if not vals:
                return None
            vals = sorted(vals)
            return ms(vals[min(len(vals) - 1, int(q * len(vals)))])
        data = [d["data"]["bytes"] for d in r["dir_samples"]]
        wal = [d["wal"]["bytes"] for d in r["dir_samples"]]
        d4[r["config"]] = {"batches_per_s": r["window"]["ok_per_s"],
                           "p50_ms": ms(r["window"]["latency_ns"]["p50"]),
                           "p99_ms": ms(r["window"]["latency_ns"]["p99"]),
                           "checkpoints": len(windows),
                           "checkpoint_ms": med([ms(b - a) for a, b in windows]),
                           "write_p99_during_checkpoint_ms": p(during, 0.99), "n_during": len(during),
                           "write_p99_outside_checkpoint_ms": p(outside, 0.99), "n_outside": len(outside),
                           "data_dir_mib": {"first": data[0] / 2 ** 20, "max": max(data) / 2 ** 20,
                                            "last": data[-1] / 2 ** 20},
                           "wal_mib": {"max": max(wal) / 2 ** 20, "last": wal[-1] / 2 ** 20},
                           "a5": r["a5"], "errors": sum(r["window"]["errors"].values())}
    s["D4"] = d4

    m2 = {}
    for cfg, rs in by_config(blocks["M2"]).items():
        if cfg.startswith("big"):
            m2[cfg] = {"first_request_ms": med([ms(r["first_request"]["latency_ns"]) for r in rs]),
                       "statuses": sorted({r["first_request"]["status"] for r in rs}), **gate_check(rs)}
        else:
            m2[cfg] = {"k": rs[0]["k"], "p50_ms": med([ms(r["latency_ns"]["p50"]) for r in rs]),
                       "p99_ms": med([ms(r["latency_ns"]["p99"]) for r in rs]),
                       "max_ms": med([ms(r["latency_ns"]["max"]) for r in rs]),
                       "codes": [r["codes"] for r in rs],
                       "gated_graphs": sum(r["gated_graphs"] for r in rs)}
    s["M2"] = m2

    m3 = {}
    for r in blocks["M3"]:
        samp = r["metric_samples"]
        dur_min = (samp[-1]["t"] - samp[0]["t"]) / 6e10
        loads = samp[-1]['knotrel_graph_loads_total{outcome="success"}'] - samp[0]['knotrel_graph_loads_total{outcome="success"}']
        unloads = samp[-1]["knotrel_graph_unloads_total"] - samp[0]["knotrel_graph_unloads_total"]
        above = sum(1 for x in samp if x["knotrel_memory_pressure"] >= 0.9)
        # eviction batch: unload stamps closer than 5 ms belong to one pass
        stamps = sorted(r["unloading_stamps"])
        from datetime import datetime
        ts = [datetime.fromisoformat(x.replace("Z", "+00:00")).timestamp() for x in stamps]
        batches, cur = [], 1
        for a, b in zip(ts, ts[1:]):
            if b - a <= 0.005:
                cur += 1
            else:
                batches.append(cur)
                cur = 1
        if ts:
            batches.append(cur)
        m3[r["config"]] = {"requests_per_s": r["requests"]["ok_per_s"],
                           "p50_ms": ms(r["requests"]["latency_ns"]["p50"]),
                           "p99_ms": ms(r["requests"]["latency_ns"]["p99"]),
                           "loads_per_min": loads / dur_min, "unloads_per_min": unloads / dur_min,
                           "codes": r["codes"],
                           "seconds_above_high_watermark": above, "samples": len(samp),
                           "eviction_batch": med(batches), "gated_graphs": r["gated_graphs"]}
    s["M3"] = m3

    m4 = {}
    for r in blocks["M4"]:
        keep = {k: v for k, v in r.items() if k in (
            "graphs", "rss_kib", "rss_empty_kib", "accounted_bytes", "rss_per_graph_bytes", "engine",
            "graph_accounted_bytes", "rss_over_empty_per_accounted", "built_accounted_bytes", "graph_budget",
            "codes", "max_overshoot_bytes")}
        m4[r["config"]] = keep
    s["M4"] = m4

    b1 = {}
    for cfg, rs in by_config(blocks["B1"]).items():
        b1[cfg] = {"wall_ms": med([ms(r["wall_ns"]) for r in rs]),
                   "size_mib": med([r["size_bytes"] / 2 ** 20 for r in rs]),
                   "rss_peak_mib": med([r["rss_peak_kib"] / 1024 for r in rs]),
                   "cpu_s": med([r["cpu_s"] for r in rs]),
                   "statuses": sorted({r["status"] for r in rs})}
        if "write_during_ns" in rs[0]:
            b1[cfg]["write_p99_during_ms"] = med([ms(r["write_during_ns"]["p99"]) for r in rs])
            b1[cfg]["write_p99_outside_ms"] = med([ms(r["write_outside_ns"]["p99"]) for r in rs])
            b1[cfg]["gap_positions"] = med([r["gap_positions"] for r in rs])
    s["B1"] = b1

    b2 = {}
    for cfg, rs in by_config(blocks["B2"]).items():
        b2[cfg] = {"wall_ms": med([ms(r.get("wall_ns")) for r in rs]),
                   "spawn_to_restored_ms": med([ms(r.get("spawn_to_restored_ns")) for r in rs]),
                   "rss_peak_mib": med([r.get("rss_peak_kib", 0) / 1024 for r in rs]),
                   "temp_disk_mib": med([(r["dir_bytes_peak"] - r["dir_bytes_first"]) / 2 ** 20 for r in rs
                                         if "dir_bytes_peak" in r]),
                   "statuses": sorted({r.get("status") for r in rs if r.get("status")}), **gate_check(rs)}
    s["B2"] = b2

    p1 = {}
    for cfg, rs in by_config(blocks["P1"]).items():
        p1[cfg] = {"snapshot_ms": med([ms(r["snapshot_wall_ns"]) for r in rs]),
                   "size_mib": med([r["size_bytes"] / 2 ** 20 for r in rs]),
                   "catching_up_ms": med([ms(r["catching_up_ns"]) for r in rs]),
                   "ready_ms": med([ms(r["ready_ns"]) for r in rs]),
                   "status_sequences": sorted({json.dumps(r["status_sequence"]) for r in rs}), **gate_check(rs)}
    s["P1"] = p1

    p2 = {}
    for b in ("P2", "P2X"):
        for cfg, rs in by_config(blocks[b]).items():
            rs = [r for r in rs if "ready_ns" in r]
            if not rs:
                continue
            p2[f"{b}/{cfg}"] = {"graphs": rs[0].get("graphs"), "ready_ms": med([ms(r["ready_ns"]) for r in rs]),
                                "rss_mib": med([r["rss_kib"] / 1024 for r in rs]),
                                "catalog_kib": med([r.get("catalog_bytes", 0) / 1024 for r in rs]),
                                "listed_ok": (None if any(r.get("listed") is None for r in rs)
                                              else all(r["listed"] == r.get("graphs") for r in rs))}
    s["P2"] = p2

    s["gates"] = {b: gate_check(blocks[b]) for b in ("D3", "M2", "M4", "B2", "P1")}
    s["gates"]["M2_gated_graphs"] = sum(r.get("gated_graphs", 0) for r in blocks["M2"])
    s["gates"]["M3_gated_graphs"] = sum(r.get("gated_graphs", 0) for r in blocks["M3"])
    s["gates"]["oracle_wrong_total"] = sum(v["oracle_wrong"] for k, v in s["gates"].items() if isinstance(v, dict))
    s["a5"] = {b: a5_total(blocks[b]) for b in ("D1", "D2", "D3", "D4", "B1")}
    return s


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--storage", type=Path, required=True)
    ap.add_argument("--p2x", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    a.storage = confined_directory(a.storage, "--storage")
    a.p2x = confined_directory(a.p2x, "--p2x")
    a.out = confined(a.out, "--out")
    s = summarize(a.storage, a.p2x)
    a.out.write_text(json.dumps(s, indent=1, sort_keys=True) + "\n")
    print(json.dumps({"gates": s["gates"], "a5": s["a5"]}, indent=1))


if __name__ == "__main__":
    main()
