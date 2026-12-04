#!/usr/bin/env python3
"""Generates the v1.4.0 release-qualification matrix for ``run_cf5.py`` (knotrel#188).

    v140q_matrix.py [--out results/v1.4.0-qualification/v140q-matrix.json] [--cap-hours H]

Plan: ``results/v1.4.0-qualification/PLAN.md`` (sections 4.1, 4.2 and 4.2a). The matrix uses
the CF5 schema (``cf5_matrix.py``), as v1.2.0 and v1.3.0, so ``run_cf5.py`` executes it and
``analyze_cf5.py`` classifies it with no rule change. Every paired cell has 12 pairs (plus the
matrix's 2 warmup pairs) and the interval ``[r(3), r(10)]`` of the 12 ordered log ratios,
coverage 1 - 2 P(Bin(12, 1/2) <= 2) = 96.14 % (plan section 4.2a, fixed before collection);
rule ``regression`` (PASS / REGRESSION / INCONCLUSIVE, with TIMER_LIMITED from the CF5
section 6.1 measurement limit).

Regression checks against v1.3.0 (arm ``cf`` the candidate, arm ``ref`` v1.3.0):

- **V2**: the six v1.0.0 M_reg cells with ``compact-bfs`` (``contention_cand`` against
  ``contention_base``), ``requests_per_s`` 10 % and ``latency_ns.p99`` 25 %.
- **K1**: the connectivity harness families at 100 000 nodes (one-shot and sustained) and
  2 048 nodes (dense), on ``compact-bfs``, ``ett``, ``hdt`` and ``cluster-forest``; the same
  harness source built against each arm (``harness_cand``, ``harness_base``);
  ``workload_wall_ns`` 10 %.
- **K2**: ``cf5-core staged``, degree 4, 10^5 and 10^6 vertices, the four engines
  (``cf5_core_cand``, ``cf5_core_base``); ``update_ns`` 10 % deciding, ``query_ns`` recorded as
  a descriptive metric (no query function changed; plan section 3).
- **KL**: the four v1.0.0 R lifecycle churn cells, ``release-cells`` of the lifecycle probes
  built against each arm (``release_cells_cand``, ``release_cells_base``), ``compact-bfs``;
  ``observation_ns`` 10 %.

Option costs on the candidate (both arms the candidate server, tool ``contention_cand``;
plan section 4.2). The arm ``cf`` is the configuration named first, ``ref`` the second, and
every interval is ``ln(cf / ref)``:

- **M1-read**, **M1-write**: ``KNOTREL_MEMORY_BUDGET`` = 8 GiB against no budget, on
  ``read95-b8-c16-100k`` and ``mixed50-b64-c16-100k``; both arms ``--report-memory true``, the
  arm checks the reported budget (8 GiB, ``null``).
- **G1-read**, **G1-write**: the same loads on a created ``standalone`` graph through its
  ``/v1/graphs/{id}`` routes (``--target-graph standalone``) against the default graph through
  ``/v1/batch``; the arm checks ``target_graph_mode``.
- **G2-feeder**: V2's ``read100-b8-c16-100k`` events cell (lifecycle on) on a created
  ``source_managed`` graph through its per-graph data and feeder routes (standalone server)
  against the default graph of a source-managed server.
- **A1-rate**: gateway identity with ``KNOTREL_RATE_LIMIT=1000000/s`` against gateway identity
  without a rate limit, ``read95-b8-c16-100k``.
- **A1-audit**: gateway identity with ``KNOTREL_AUDIT=all`` against gateway identity with audit
  off, ``mixed50-b64-c16-100k``, the server log written to a file on the same volume in both
  arms (``--server-log``); the arm checks ``audit_seen`` (true, false).

``--server-log`` names a file relative to the probe's working directory. Each audit arm has
its own file, appended across observations: the ``cf`` arm's ``audit_seen`` must be true
(audit lines were written), the ``ref`` arm's false (none ever were).

V1, Q, Q-K4 and B4 are delegated cells: ``run_cf5.py`` runs their own collectors through the
tool map's ``_delegated`` entries (``prepare_v140q.sh``), in the plan's order (section 5): V1
first, then the paired blocks, then Q, Q-K4 and B4.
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
DEFAULT_OUT = ROOT / "results" / "v1.4.0-qualification" / "v140q-matrix.json"
PLAN = "knotrel-benchmarks results/v1.4.0-qualification/PLAN.md"
REFERENCE = "v1.3.0"
ENGINES = ("compact-bfs", "ett", "hdt", "cluster-forest")
PAIRS = 12
#: One-based order statistics of the 12-pair interval (plan section 4.2a).
INTERVAL = (3, 10)
K1_LARGE = 100_000
K1_DENSE = 2_048
K2_SIZES = (100_000, 1_000_000)
K2_DEGREE = 4
KL_CELLS = ("R-churn-fresh-sparse-100k", "R-churn-fresh-hub-100k",
            "R-churn-same-sparse-100k", "R-churn-toggle-sparse-100k")
READ_CELL = "Mreg-standalone-off-read95-b8-c16-100k-none"
WRITE_CELL = "Mreg-standalone-off-mixed50-b64-c16-100k-none"
EVENTS_CELL = "Mreg-source-managed-on-read100-b8-c16-100k-events"
MEMORY_BUDGET = 8 * 1024 ** 3
IDENTITY_SUBJECT = "knotrel-qualification"
RATE_LIMIT = "1000000/s"
V1_SEEDS = {"block1": [188110, 188111, 188112], "block2": [188120, 188121, 188122]}
V1_HTTP_CELLS = ["http_standalone_batch_b1_compact_bfs", "http_standalone_batch_b8_compact_bfs",
                 "http_standalone_batch_b64_compact_bfs", "http_standalone_batch_b256_compact_bfs",
                 "http_lifecycle_compact_bfs_small"]
V1_CORE_CELLS = ["core_sparse_traversal_10k_compact-bfs_warmed",
                 "core_sparse_traversal_10k_compact-workspace_warmed",
                 "core_sustained_churn_10k_compact-bfs_warmed",
                 "core_sustained_churn_10k_compact-workspace_warmed"]
Q_LIMIT = 4
Q_CAP_S = 45 * 60
Q_RULES = {
    "Q": {"mode": "default (KNOTREL_MAX_CONCURRENT_QUERIES unset)",
          "deciding": ["Q1", "Q2", "Q4", "Q5"], "reported": ["Q3"], "cost": []},
    "Q-K4": {"mode": f"KNOTREL_MAX_CONCURRENT_QUERIES={Q_LIMIT}",
             "deciding": ["Q1", "Q2", "Q3", "Q4"], "reported": [], "cost": ["Q5"]},
}
B4_ORDER_SEED = 188400
MIN_FREE_DISK_GB = 25
PLACEHOLDER_CAP = 1_000


def order_statistic_coverage(n: int, lower: int, upper: int) -> float:
    """Coverage of ``[r(lower), r(upper)]`` for the median of ``n`` paired ratios."""
    below = sum(math.comb(n, k) for k in range(lower)) / 2 ** n
    above = sum(math.comb(n, k) for k in range(upper, n + 1)) / 2 ** n
    return 1 - below - above


def twelve(cell: Dict[str, Any]) -> Dict[str, Any]:
    """Applies the 12-pair rule of plan section 4.2a to a paired cell."""
    cell["pairs"] = PAIRS
    cell["interval_order_statistics"] = list(INTERVAL)
    cell["coverage"] = round(order_statistic_coverage(PAIRS, *INTERVAL), 4)
    return cell


def mreg(cell_id: str) -> Dict[str, Any]:
    return {c["id"]: c for c in cf5.v100_cells("M_reg")}[cell_id]


def v2() -> List[Dict[str, Any]]:
    return [twelve(cf5.paired(f"V2-{cell['id']}", "V2", 1, None,
                              cf5.mreg_arm("contention_cand", cell, "compact-bfs"),
                              cf5.mreg_arm("contention_base", cell, "compact-bfs"), REFERENCE,
                              cf5.MREG_METRICS, rule="regression", check=cf5.MREG_CHECK))
            for cell in cf5.v100_cells("M_reg")]


def k1() -> List[Dict[str, Any]]:
    cells = []
    for engine in ENGINES:
        key = cf5.CONNECTIVITY[engine]
        for workload in cf5.ONE_SHOT + cf5.SUSTAINED + cf5.DENSE:
            nodes = K1_DENSE if workload in cf5.DENSE else K1_LARGE
            rounds = 20 if workload in cf5.SUSTAINED else 100

            def harness(name: str) -> Dict[str, Any]:
                return cf5.arm(name, ["--workload", workload, "--nodes", nodes, "--rounds",
                                      rounds, "--seed", cf5.SEED, "--engine", key,
                                      "--warmup", 1, "--repetitions", 1],
                               checks=cf5.engine_check("engine", cf5.HARNESS_IDENTITY[engine]))
            cells.append(twelve(cf5.paired(
                f"K1-{engine}-{workload}-{nodes}", "K1", 2, None,
                harness("harness_cand"), harness("harness_base"), REFERENCE,
                [cf5.metric("workload_wall_ns", "repetitions.0.workload_wall_ns", "time",
                            measurement=cf5.wall(workload, "harness"))],
                rule="regression", check={"same_trace": "trace_fingerprint_fnv1a64"})))
    return cells


def k2() -> List[Dict[str, Any]]:
    agg = cf5.measurement("aggregate", intervals=20)
    query = cf5.metric("query_ns", "result.query_ns", "time", measurement=agg)
    query["descriptive"] = True
    query["margin"] = None
    metrics = [cf5.metric("update_ns", "result.update_ns", "time", measurement=agg), query]
    cells = []
    for engine in ENGINES:
        key = cf5.CONNECTIVITY[engine]
        for vertices in K2_SIZES:
            def tool(name: str) -> Dict[str, Any]:
                return cf5.arm(name, ["staged", "--engine", key, "--vertices", vertices,
                                      "--degree", K2_DEGREE, "--seed", cf5.SEED],
                               checks=cf5.engine_check("engine", key))
            cells.append(twelve(cf5.paired(
                f"K2-{engine}-d{K2_DEGREE}-{vertices}", "K2", 2, None,
                tool("cf5_core_cand"), tool("cf5_core_base"), REFERENCE, metrics,
                rule="regression", check={"same_trace": "edges_fingerprint"})))
    return cells


def kl() -> List[Dict[str, Any]]:
    by_id = {c["id"]: c for c in cf5.v100_cells("R")}
    cells = []
    for cell_id in KL_CELLS:
        cell = by_id[cell_id]
        args = cf5.with_engine(cell["args"], "compact-bfs")

        def tool(name: str) -> Dict[str, Any]:
            return cf5.arm(name, args, "last", cf5.engine_check("engine", "compact-bfs"))
        cells.append(twelve(cf5.paired(
            f"KL-{cell_id}", "KL", 2, None, tool("release_cells_cand"),
            tool("release_cells_base"), REFERENCE,
            [cf5.metric("observation_ns", "observation_ns", "time",
                        measurement=cf5.l3_measurement(cell))],
            rule="regression", check={"same_trace": "operations"})))
    return cells


def setup_check(path: str, value: Any) -> Dict[str, Any]:
    return {"line": "kind=setup", "path": path, "equals": value}


def config_check(path: str, value: Any) -> Dict[str, Any]:
    return {"line": "kind=config", "path": path, "equals": value}


def probe(cell_id: str, extra: List[Any], checks: List[Dict[str, Any]]) -> Dict[str, Any]:
    cell = mreg(cell_id)
    out = cf5.mreg_arm("contention_cand", cell, "compact-bfs")
    out["args"] += [str(a) for a in extra]
    out["checks"] = out["checks"] + checks
    return out


def option(cell_id: str, block: str, base: str, cf: Dict[str, Any], ref: Dict[str, Any],
           cf_label: str, ref_label: str) -> Dict[str, Any]:
    cell = twelve(cf5.paired(cell_id, block, 2, None, cf, ref, ref_label, cf5.MREG_METRICS,
                             rule="regression", check=cf5.MREG_CHECK))
    cell["load"] = base
    cell["arms_described"] = {"cf": cf_label, "ref": ref_label}
    return cell


def m1() -> List[Dict[str, Any]]:
    cells = []
    for suffix, base in (("read", READ_CELL), ("write", WRITE_CELL)):
        budget = ["--report-memory", "true"]
        cells.append(option(
            f"M1-{suffix}", "M1", base,
            probe(base, budget + ["--server-env", f"KNOTREL_MEMORY_BUDGET={MEMORY_BUDGET}"],
                  [setup_check("memory_budget_bytes", float(MEMORY_BUDGET))]),
            probe(base, budget, [setup_check("memory_budget_bytes", None)]),
            f"candidate, KNOTREL_MEMORY_BUDGET={MEMORY_BUDGET} (8 GiB), default graph",
            "candidate, no memory budget, default graph"))
    return cells


def g() -> List[Dict[str, Any]]:
    cells = []
    for suffix, base in (("read", READ_CELL), ("write", WRITE_CELL)):
        cells.append(option(
            f"G1-{suffix}", "G", base,
            probe(base, ["--target-graph", "standalone"],
                  [setup_check("target_graph_mode", "standalone"),
                   config_check("graph_target", "created")]),
            probe(base, ["--report-memory", "true"],
                  [config_check("graph_target", "default")]),
            "candidate, created standalone graph, /v1/graphs/{id}/batch",
            "candidate, default graph, /v1/batch"))
    cells.append(option(
        "G2-feeder", "G", EVENTS_CELL,
        probe(EVENTS_CELL, ["--target-graph", "source_managed"],
              [setup_check("target_graph_mode", "source_managed"),
               config_check("graph_target", "created")]),
        probe(EVENTS_CELL, ["--report-memory", "true"],
              [config_check("graph_target", "default")]),
        "candidate, created source_managed graph on a standalone server, "
        "/v1/graphs/{id}/batch and /v1/graphs/{id}/feeder/*",
        "candidate, default graph of a source-managed server, /v1/batch and /v1/feeder/*"))
    return cells


def a() -> List[Dict[str, Any]]:
    identity = ["--identity-headers", IDENTITY_SUBJECT]
    gateway_env = "KNOTREL_AUTH=gateway-identity"
    gate = [setup_check("server_authentication", "gateway-identity")]
    rate = option(
        "A1-rate", "A", READ_CELL,
        probe(READ_CELL, identity + ["--report-memory", "true", "--server-env",
                                     f"{gateway_env},KNOTREL_RATE_LIMIT={RATE_LIMIT}"], gate),
        probe(READ_CELL, identity + ["--report-memory", "true", "--server-env", gateway_env], gate),
        f"candidate, gateway identity, KNOTREL_RATE_LIMIT={RATE_LIMIT} (never reached)",
        "candidate, gateway identity, no rate limit")
    audit = option(
        "A1-audit", "A", WRITE_CELL,
        probe(WRITE_CELL, identity + ["--server-log", "server-audit-on.log", "--server-env",
                                      f"{gateway_env},KNOTREL_AUDIT=all"],
              gate + [config_check("audit_seen", True)]),
        probe(WRITE_CELL, identity + ["--server-log", "server-audit-off.log", "--server-env",
                                      gateway_env],
              gate + [config_check("audit_seen", False)]),
        "candidate, gateway identity, KNOTREL_AUDIT=all, server log to a file",
        "candidate, gateway identity, audit off, server log to a file")
    return [rate, audit]


def delegated() -> List[Dict[str, Any]]:
    q_collector = ("run_q.sh (Docker Desktop and the pinned PostgreSQL container exist only "
                   "while Q runs) -> run_v100q_q.py (candidate: seven cells on the candidate "
                   "server{variant}; Q5 reference on the v1.3.0 server; 3 rounds) -> "
                   "evaluate_v100q_q.py: Q1-Q5; events/s and the ratio to the unloaded rate "
                   "at 0, 16 and 64 clients reported (plan section 4.1)")
    return [
        {"id": "V1", "block": "V1", "tier": 1, "kind": "delegated", "comparisons": 9,
         "seeds": V1_SEEDS,
         "v1": {"deciding": V1_HTTP_CELLS + V1_CORE_CELLS, "descriptive": [],
                "deciding_reason": "core write paths changed (#270), plan section 4.1"},
         "collector": "run_p0_aa.py --execute on the two plans of prepare_bc_qualification.py "
                      "(B = v1.3.0, C = candidate), n = 24 fixed; analyze_v100q_a.py rules"},
        {"id": "Q", "block": "Q", "tier": 2, "kind": "delegated", "comparisons": 5,
         "cap_s": Q_CAP_S, "q_rule": Q_RULES["Q"], "collector": q_collector.format(variant="")},
        {"id": "Q-K4", "block": "Q", "tier": 2, "kind": "delegated", "comparisons": 5,
         "cap_s": Q_CAP_S, "q_rule": Q_RULES["Q-K4"],
         "collector": q_collector.format(
             variant=f" started with KNOTREL_MAX_CONCURRENT_QUERIES={Q_LIMIT} (variant-k4)")},
        {"id": "B4", "block": "B4", "tier": 2, "kind": "delegated", "order_seed": B4_ORDER_SEED,
         "collector": "run_lifecycle_qualification.py --profile final --only B4 "
                      "--lifecycle-engines compact-bfs --equivalent-references "
                      "--atomic-references --window-multipliers "
                      "results/v1.2.0-qualification/window-multipliers.json; "
                      "analyze_lifecycle_qualification.py --expect-only B4"},
    ]


def build(cap_hours: Optional[float] = None) -> Dict[str, Any]:
    if cap_hours is not None and not 0 < cap_hours < PLACEHOLDER_CAP:
        raise SystemExit(f"--cap-hours must be in (0, {PLACEHOLDER_CAP}), got {cap_hours}")
    paired = v2() + k1() + k2() + kl() + m1() + g() + a()
    cells = paired + delegated()
    ids = [c["id"] for c in cells]
    assert len(ids) == len(set(ids)), "cell ids are unique"
    counts: Dict[str, int] = {}
    for cell in paired:
        counts[cell["block"]] = counts.get(cell["block"], 0) + 1
    blocks = sorted(counts)
    return {
        "schema": "cf5-matrix-1",
        "plan": PLAN,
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
                  "block_order": [["V1", "V2"], ["K1", "K2", "KL", "M1", "G", "A", "Q", "B4"]],
                  "min_free_disk_gb": MIN_FREE_DISK_GB},
        "counts": dict(sorted(counts.items())),
        "total_comparisons": sum(counts.values()),
        "cells": cells,
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path)
    parser.add_argument("--cap-hours", type=float)
    args = parser.parse_args(argv)
    from cli_paths import confined  # noqa: PLC0415
    out = confined(args.out or DEFAULT_OUT, "--out")
    matrix = build(float(args.cap_hours) if args.cap_hours is not None else None)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(matrix, indent=1, sort_keys=True) + "\n")
    print(json.dumps({"out": str(out), "counts": matrix["counts"],
                      "total": matrix["total_comparisons"], "cap": matrix["cap"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
