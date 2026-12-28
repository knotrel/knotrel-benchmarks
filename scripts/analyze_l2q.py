#!/usr/bin/env python3
"""Tables of the v1.8.0 layout 2 qualification report, recomputed from the raw evidence.

    python3 scripts/analyze_l2q.py EVIDENCE_DIR [--first EVIDENCE_DIR] --out analysis.json

Reads the per-run files the collection tools wrote (gates.json, record.json, polls.jsonl, the
load summaries) and judges nothing again: verdicts are copied. The descriptive values are:

- time without an owner: for each graph, the longest stretch of consecutive catalog polls (one
  every 100 ms per graph) with no claim, from the first such poll to the next poll with a claim;
- 503 answers: exchanges the load tool saw, over all its calls (a call can see several);
- exclusion time: from the start of `exclude` to `excluded: complete`, and to the first 503 of
  the excluded node on /ready/cluster;
- before the fault: calls per second and the median latency of a write sent to its owner, from
  5 s after the load starts to the first fault (at most 25 s). No fault acts yet, so a change
  between runs is the host's.

Paths must be under this repository's parent directory, or under a root named in
LIFECYCLE_QUALIFICATION_ROOTS.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any, Dict

from cli_paths import confined

L4_NAME = re.compile(r"^(?P<scenario>F\d+(?:-[SD])?)-(?P<seed>\d+)$")


def load(path: Path) -> Any:
    return json.loads(path.read_text())


def longest_unowned_s(polls: Path) -> Dict[str, float]:
    """Longest stretch without a claim per graph; a stretch still open at the last poll counts."""
    since: Dict[str, int] = {}
    longest: Dict[str, int] = {}
    last: Dict[str, int] = {}
    with polls.open() as lines:
        for line in lines:
            row = json.loads(line)
            graph, t = row["graph"], row["t_ns"]
            last[graph] = t
            if row.get("claim") is None:
                since.setdefault(graph, t)
            elif graph in since:
                longest[graph] = max(longest.get(graph, 0), t - since.pop(graph))
    for graph, t in since.items():
        longest[graph] = max(longest.get(graph, 0), last[graph] - t)
    return {graph: ns / 1e9 for graph, ns in longest.items()}


def before_fault(run: Path, first_fault_ns: int) -> Dict[str, float]:
    calls, writes, start = 0, [], None
    with (run / "load-main" / "requests.csv").open() as lines:
        for row in csv.DictReader(lines):
            t = int(row["t_start_ns"])
            start = t if start is None else start
            end = min(first_fault_ns, start + 30 * 10**9)
            if start + 5 * 10**9 <= t <= end:
                calls += 1
                if row["kind"] == "write" and row["hops"] == "0":
                    writes.append(int(row["lat_ns"]))
    seconds = (end - start) / 1e9 - 5
    return {"calls_per_s": round(calls / seconds), "write_p50_ms": round(sorted(writes)[len(writes) // 2] / 1e6, 1)}


def l4_run(run: Path) -> Dict[str, Any]:
    name = L4_NAME.match(run.name)
    gates, record = load(run / "gates.json"), load(run / "record.json")
    g1 = [v["detail"] for v in gates["verdicts"] if v["gate"] == "G1" and isinstance(v["detail"], dict)]
    g5 = [v["detail"] for v in gates["verdicts"] if v["gate"] == "G5"]
    answers_503: Dict[str, int] = {}
    calls = ok = 0
    for summary in sorted(run.glob("load-*/summary.json")):
        part = load(summary)["all"]
        calls, ok = calls + part["calls"], ok + part["ok"]
        for label, value in part["exchanges"].items():
            if label.startswith("503"):
                answers_503[label] = answers_503.get(label, 0) + value["count"]
    unowned = longest_unowned_s(run / "polls.jsonl")
    out = {
        "etcd": run.parent.name, "scenario": name["scenario"], "seed": int(name["seed"]),
        "verdict": gates["summary"]["verdict"], "gates": gates["summary"]["gates"],
        "acknowledged_writes": record["acked"],
        "graphs_checked": len({d["graph"] for d in g1 if "graph" in d}),
        "unknown_outcomes": sum(d.get("unknown", 0) for d in g1),
        "unknown_applied": sum(d.get("unknown_applied", 0) for d in g1),
        "calls": calls, "calls_ok": ok, "answers_503": answers_503,
        "g5_transport_calls": sum(d.get("transport_calls", 0) for d in g5),
        "g5_commit_unconfirmed": sum(sum(d.get("commit_unconfirmed", {}).values()) for d in g5),
        "g5_not_allowed": sum(len(d.get("others", {})) for d in g5),
        "graphs_seen_without_owner": len(unowned),
        "longest_without_owner_s": round(max(unowned.values(), default=0.0), 1),
    }
    out["before_fault"] = before_fault(run, min(f["t_start_ns"] for f in record["faults"]))
    for fault in record["faults"]:
        if fault["action"] == "exclude-and-adopt":  # F8; F10's exclusion has no timing of its own
            start = fault["t_exclude_start_ns"]
            out["exclusion_s"] = round((fault["operator"]["t_end_ns"] - start) / 1e9, 1)
            out["excluded_node_first_503_s"] = round((fault["t_first_ready_503_ns"] - start) / 1e9, 1)
    return out


def l6_run(run: Path) -> Dict[str, Any]:
    gates, record = load(run / "gates.json"), load(run / "record.json")
    tries = run.parent / "tries.json"
    return {
        "tries": len(load(tries)) if tries.exists() else 1,
        "interruption_untested": any(t["interruption_untested"] for t in load(tries)) if tries.exists() else False,
        "etcd": record["etcd"], "graphs": record["graphs"], "path": record["path"],
        "interrupt": record["interrupt"], "seed": record["seed"], "verdict": gates["verdict"],
        "gates": {g["gate"]: g["verdict"] for g in gates["gates"]},
        "durations_s": {k: round(v, 2) for k, v in record["durations_s"].items()},
    }


def analyse(root: Path) -> Dict[str, Any]:
    out: Dict[str, Any] = {"L4": [], "L5": [], "L6": [], "L7": {}, "L8": {}}
    runs = [g.parent for g in sorted(root.glob("L4/*/*/gates.json")) if L4_NAME.match(g.parent.name)]
    with ProcessPoolExecutor() as pool:
        out["L4"] = list(pool.map(l4_run, runs))
    for record in sorted(root.glob("L5/*/record.json")):
        data = load(record)
        out["L5"].append({"etcd": data["etcd"], "gate": data["gate"], "attacks": sorted(data["attacks"]),
                          "residuals": sorted(data["residuals"])})
    for gates in sorted(root.glob("L6/**/gates.json")):
        out["L6"].append(l6_run(gates.parent))
    for gates in root.glob("L7/*/gates.json"):
        out["L7"][gates.parent.name] = load(gates)["summary"]
    for gates in root.glob("L8/*/gates.json"):
        results = load(gates)["results"]
        out["L8"][gates.parent.name] = {"commands": len(results), "ok": sum(1 for r in results if r["ok"])}
    out["windows"] = {p.parent.name: p.read_text().splitlines() for p in sorted(root.glob("W*/parts.txt"))}
    out["host"] = {p.parent.name: json.loads(p.read_text().strip().splitlines()[-1])
                   for p in sorted(root.glob("W*/L9-after.out"))}
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("--first", type=Path, help="evidence of the first candidate")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    out = confined(args.out, "--out")
    result = {"schema": "l2q-analysis-1", "second_candidate": analyse(confined(args.evidence, "evidence"))}
    if args.first:
        result["first_candidate"] = analyse(confined(args.first, "--first"))
    out.write_text(json.dumps(result, indent=1, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
