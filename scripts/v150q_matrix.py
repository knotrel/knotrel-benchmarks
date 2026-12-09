#!/usr/bin/env python3
"""Generates the v1.5.0 release-qualification matrices for ``run_cf5.py`` (knotrel#189).

    v150q_matrix.py --window 1|2|3 [--out PATH] [--cap-hours H]

Plan: ``results/v1.5.0-qualification/PLAN.md`` (sections 4.1, 4.4, 4.5 and 8). The plan runs
three independent windows, each with its own cap, so each window has its own matrix in the CF5
schema (``cf5_matrix.py``): ``run_cf5.py`` executes it and ``analyze_cf5.py`` classifies it with
no rule change. Every paired cell has 12 pairs plus 2 warmup pairs and the interval
``[r(3), r(10)]`` of the 12 ordered log ratios, coverage 96.14 % (plan section 4.4); rule
``regression`` (PASS / REGRESSION / INCONCLUSIVE, TIMER_LIMITED from the CF5 section 6.1
measurement limit).

Window 1 (HTTP regression against v1.4.0; arm ``cf`` the candidate, ``ref`` v1.4.0):

- **V1** (delegated, first): the frozen v1.0.0 experiment A procedure, 9 cells, n = 24; the 4
  core cells decide nothing (plan exclusion E1).
- **V2**: the six v1.0.0 M_reg cells with ``compact-bfs`` (``contention_cand`` against
  ``contention_base``), ``requests_per_s`` 10 % and ``latency_ns.p99`` 25 %.
- **G**: G1-read, G1-write on a created ``standalone`` graph and G2-feeder on a created
  ``source_managed`` graph, **both arms on a created graph** (``--target-graph``), candidate
  against v1.4.0.
- **M1F**: V2's source-managed events cell with ``KNOTREL_MEMORY_BUDGET`` = 8 GiB in **both**
  arms, candidate against v1.4.0.

Window 2: **Q** (delegated): the v1.0.0 block Q runner with the Q5 reference on v1.4.0. The
durable and storage blocks of window 2 run in ``run_v150q_storage.py`` after it.

Window 3: **C1a** (option cost, plan section 4.5): the candidate as a one-node cluster owning a
created durable graph (tool ``contention_cluster``, which carries the etcd endpoints and
certificates of the window's one-member etcd; a wrapper empties the etcd keyspace ``/knotrel/`` before
each observation, because the server has no key prefix) against the same binary with cluster mode off,
the same fresh data directory settings and ``KNOTREL_STORAGE_FORMAT_UPGRADE=true``
(``contention_cand --data-dir-temp true``); ``read95-b8-c16-100k`` and ``mixed50-b64-c16-100k`` on
``/v1/graphs/{id}/batch``. The interval is ``ln(cluster on / cluster off)``. The cluster blocks
of window 3 run in ``run_v150q_cluster.py`` and ``run_v150q_storage.py`` after it.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cf5_matrix as cf5  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
QDIR = ROOT / "results" / "v1.5.0-qualification"
PLAN = "knotrel-benchmarks results/v1.5.0-qualification/PLAN.md"
REFERENCE = "v1.4.0"
PAIRS = 12
#: One-based order statistics of the 12-pair interval (plan section 4.4).
INTERVAL = (3, 10)
READ_CELL = "Mreg-standalone-off-read95-b8-c16-100k-none"
WRITE_CELL = "Mreg-standalone-off-mixed50-b64-c16-100k-none"
EVENTS_CELL = "Mreg-source-managed-on-read100-b8-c16-100k-events"
MEMORY_BUDGET = 8 * 1024 ** 3
V1_SEEDS = {"block1": [189110, 189111, 189112], "block2": [189120, 189121, 189122]}
V1_HTTP_CELLS = ["http_standalone_batch_b1_compact_bfs", "http_standalone_batch_b8_compact_bfs",
                 "http_standalone_batch_b64_compact_bfs", "http_standalone_batch_b256_compact_bfs",
                 "http_lifecycle_compact_bfs_small"]
V1_CORE_CELLS = ["core_sparse_traversal_10k_compact-bfs_warmed",
                 "core_sparse_traversal_10k_compact-workspace_warmed",
                 "core_sustained_churn_10k_compact-bfs_warmed",
                 "core_sustained_churn_10k_compact-workspace_warmed"]
Q_CAP_S = 45 * 60
Q_RULE = {"mode": "default (KNOTREL_MAX_CONCURRENT_QUERIES unset)",
          "deciding": ["Q1", "Q2", "Q4", "Q5"], "reported": ["Q3"], "cost": []}
#: Window caps of plan section 8 (D6), in host hours.
WINDOW_CAPS = {1: 1.25, 2: 1.5, 3: 1.25}
MIN_FREE_DISK_GB = 25
PLACEHOLDER_CAP = 1_000


def order_statistic_coverage(n: int, lower: int, upper: int) -> float:
    """Coverage of ``[r(lower), r(upper)]`` for the median of ``n`` paired ratios."""
    below = sum(math.comb(n, k) for k in range(lower)) / 2 ** n
    above = sum(math.comb(n, k) for k in range(upper, n + 1)) / 2 ** n
    return 1 - below - above


def twelve(cell: Dict[str, Any]) -> Dict[str, Any]:
    """Applies the 12-pair rule of plan section 4.4 to a paired cell."""
    cell["pairs"] = PAIRS
    cell["interval_order_statistics"] = list(INTERVAL)
    cell["coverage"] = round(order_statistic_coverage(PAIRS, *INTERVAL), 4)
    return cell


def mreg(cell_id: str) -> Dict[str, Any]:
    """The v1.0.0 M_reg cell with this id."""
    return {c["id"]: c for c in cf5.v100_cells("M_reg")}[cell_id]


def setup_check(path: str, value: Any) -> Dict[str, Any]:
    """A check on the probe's ``kind=setup`` line."""
    return {"line": "kind=setup", "path": path, "equals": value}


def config_check(path: str, value: Any) -> Dict[str, Any]:
    """A check on each of the probe's ``kind=config`` lines."""
    return {"line": "kind=config", "path": path, "equals": value}


def probe(tool: str, cell_id: str, extra: List[Any], checks: List[Dict[str, Any]]) -> Dict[str, Any]:
    """An M_reg arm on ``tool`` with extra probe arguments and checks."""
    out = cf5.mreg_arm(tool, mreg(cell_id), "compact-bfs")
    out["args"] += [str(a) for a in extra]
    out["checks"] = out["checks"] + checks
    return out


def compared(cell_id: str, block: str, base: str, cf: Dict[str, Any], ref: Dict[str, Any],
             cf_label: str, ref_label: str) -> Dict[str, Any]:
    """A 12-pair cell on the M_reg metrics, with both arms described."""
    cell = twelve(cf5.paired(cell_id, block, 2, None, cf, ref, ref_label, cf5.MREG_METRICS,
                             rule="regression", check=cf5.MREG_CHECK))
    cell["load"] = base
    cell["arms_described"] = {"cf": cf_label, "ref": ref_label}
    return cell


def v2() -> List[Dict[str, Any]]:
    """V2: the six M_reg cells, candidate against v1.4.0."""
    return [twelve(cf5.paired(f"V2-{cell['id']}", "V2", 1, None,
                              cf5.mreg_arm("contention_cand", cell, "compact-bfs"),
                              cf5.mreg_arm("contention_base", cell, "compact-bfs"), REFERENCE,
                              cf5.MREG_METRICS, rule="regression", check=cf5.MREG_CHECK))
            for cell in cf5.v100_cells("M_reg")]


def g() -> List[Dict[str, Any]]:
    """G: per-graph routes on a created graph, candidate against v1.4.0."""
    cells = []
    for suffix, base in (("read", READ_CELL), ("write", WRITE_CELL)):
        checks = [setup_check("target_graph_mode", "standalone"),
                  config_check("graph_target", "created")]
        cells.append(compared(
            f"G1-{suffix}", "G", base,
            probe("contention_cand", base, ["--target-graph", "standalone"], checks),
            probe("contention_base", base, ["--target-graph", "standalone"], checks),
            "candidate, created standalone graph, /v1/graphs/{id}/batch",
            "v1.4.0, created standalone graph, /v1/graphs/{id}/batch"))
    checks = [setup_check("target_graph_mode", "source_managed"),
              config_check("graph_target", "created")]
    cells.append(compared(
        "G2-feeder", "G", EVENTS_CELL,
        probe("contention_cand", EVENTS_CELL, ["--target-graph", "source_managed"], checks),
        probe("contention_base", EVENTS_CELL, ["--target-graph", "source_managed"], checks),
        "candidate, created source_managed graph, /v1/graphs/{id}/batch and feeder routes",
        "v1.4.0, created source_managed graph, /v1/graphs/{id}/batch and feeder routes"))
    return cells


def m1f() -> List[Dict[str, Any]]:
    """M1F: feeder events with a memory budget in both arms, candidate against v1.4.0."""
    extra = ["--report-memory", "true", "--server-env", f"KNOTREL_MEMORY_BUDGET={MEMORY_BUDGET}"]
    checks = [setup_check("memory_budget_bytes", float(MEMORY_BUDGET))]
    return [compared(
        "M1F-events", "M1F", EVENTS_CELL,
        probe("contention_cand", EVENTS_CELL, extra, checks),
        probe("contention_base", EVENTS_CELL, extra, checks),
        "candidate, KNOTREL_MEMORY_BUDGET=8 GiB, default graph of a source-managed server",
        "v1.4.0, KNOTREL_MEMORY_BUDGET=8 GiB, default graph of a source-managed server")]


def c1a() -> List[Dict[str, Any]]:
    """C1a: cluster mode on against off, the candidate on a created durable graph."""
    cells = []
    for suffix, base in (("read", READ_CELL), ("write", WRITE_CELL)):
        cells.append(compared(
            f"C1a-{suffix}", "C1a", base,
            probe("contention_cluster", base, ["--target-graph", "durable"],
                  [setup_check("target_graph_mode", "durable"),
                   config_check("graph_target", "created")]),
            probe("contention_cand", base, ["--target-graph", "durable", "--data-dir-temp", "true"],
                  [setup_check("target_graph_mode", "durable"),
                   config_check("graph_target", "created")]),
            "candidate, one-node cluster (KNOTREL_CLUSTER=true, one-member etcd), "
            "created durable graph, /v1/graphs/{id}/batch",
            "candidate, cluster mode off, same data directory settings and "
            "KNOTREL_STORAGE_FORMAT_UPGRADE=true, created durable graph, /v1/graphs/{id}/batch"))
    return cells


def v1() -> Dict[str, Any]:
    """V1, delegated to the frozen v1.0.0 A procedure."""
    return {"id": "V1", "block": "V1", "tier": 1, "kind": "delegated", "comparisons": 9,
            "seeds": V1_SEEDS,
            "v1": {"deciding": V1_HTTP_CELLS, "descriptive": V1_CORE_CELLS,
                   "deciding_reason": "request path changed; knotrel-core unchanged, so the "
                                      "core cells decide nothing (plan section 4.1, E1)"},
            "collector": "run_p0_aa.py --execute on the two plans of prepare_bc_qualification.py "
                         "(B = v1.4.0, C = candidate), n = 24 fixed; analyze_v100q_a.py rules"}


def q() -> Dict[str, Any]:
    """Q, delegated to the v1.0.0 block Q runner."""
    return {"id": "Q", "block": "Q", "tier": 1, "kind": "delegated", "comparisons": 5,
            "cap_s": Q_CAP_S, "q_rule": Q_RULE,
            "collector": "run_q.sh (Docker Desktop and the pinned PostgreSQL container exist "
                         "only while Q runs) -> run_v100q_q.py (candidate: seven cells on the "
                         "candidate server; Q5 reference on the v1.4.0 server; 3 rounds) -> "
                         "evaluate_v100q_q.py: Q1-Q5; events/s and the ratio to the unloaded "
                         "rate at 0, 16 and 64 clients reported (plan section 4.1)"}


def build(window: int, cap_hours: Optional[float] = None) -> Dict[str, Any]:
    """The matrix of one window."""
    if cap_hours is not None and not 0 < cap_hours < PLACEHOLDER_CAP:
        raise SystemExit(f"--cap-hours must be in (0, {PLACEHOLDER_CAP}), got {cap_hours}")
    if window == 1:
        paired, delegated, order = v2() + g() + m1f(), [v1()], [["V1", "V2"], ["G", "M1F"]]
    elif window == 2:
        paired, delegated, order = [], [q()], [["Q"]]
    elif window == 3:
        paired, delegated, order = c1a(), [], [["C1a"]]
    else:
        raise SystemExit(f"--window must be 1, 2 or 3, got {window}")
    cells = delegated + paired
    ids = [c["id"] for c in cells]
    assert len(ids) == len(set(ids)), "cell ids are unique"
    counts: Dict[str, int] = {}
    for cell in paired:
        counts[cell["block"]] = counts.get(cell["block"], 0) + 1
    blocks = sorted(counts)
    return {
        "schema": "cf5-matrix-1",
        "plan": PLAN,
        "window": window,
        "reference": REFERENCE,
        "cap": "set" if cap_hours is not None else "unset",
        "rules": {"pairs": PAIRS, "warmup_pairs": 2,
                  "interval_order_statistics": list(INTERVAL),
                  "coverage": round(order_statistic_coverage(PAIRS, *INTERVAL), 4),
                  "margins": cf5.MARGINS,
                  "cell_pairs": {b: PAIRS for b in blocks},
                  "cap_hours": cap_hours if cap_hours is not None else PLACEHOLDER_CAP,
                  "second_session_cap_hours": 0,
                  "measurement_limit": {"calibration": str(cf5.CALIBRATION.relative_to(ROOT)),
                                        "tick_ns": cf5.TICK_NS,
                                        "clock_read_ns": cf5.CLOCK_READ_NS,
                                        "harness_gap_ns": cf5.HARNESS_GAP_NS},
                  "tiers": [1, 2],
                  "block_order": order,
                  "min_free_disk_gb": MIN_FREE_DISK_GB},
        "counts": dict(sorted(counts.items())),
        "total_comparisons": sum(counts.values()),
        "cells": cells,
    }


def main(argv: Optional[List[str]] = None) -> int:
    """Writes one window's matrix."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--window", type=int, required=True, choices=(1, 2, 3))
    parser.add_argument("--out", type=Path)
    parser.add_argument("--cap-hours", type=float)
    args = parser.parse_args(argv)
    from cli_paths import confined  # noqa: PLC0415
    out = confined(args.out or QDIR / f"v150q-w{args.window}-matrix.json", "--out")
    cap = float(args.cap_hours) if args.cap_hours is not None else None
    matrix = build(args.window, cap)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(matrix, indent=1, sort_keys=True) + "\n")
    print(json.dumps({"out": str(out), "window": args.window, "counts": matrix["counts"],
                      "total": matrix["total_comparisons"], "cap": matrix["cap"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
