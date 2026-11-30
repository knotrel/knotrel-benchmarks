#!/usr/bin/env python3
"""Generates the v1.3.0 release-qualification matrix for ``run_cf5.py`` (knotrel#187).

    v130q_matrix.py [--out results/v1.3.0-qualification/v130q-matrix.json] [--cap-hours H]

Plan: ``results/v1.3.0-qualification/PLAN.md`` (sections 4 and 5). The matrix uses the CF5
schema (``cf5_matrix.py``) like the v1.2.0 matrix (``v120q_matrix.py``), so ``run_cf5.py``
executes it and ``analyze_cf5.py`` classifies it, with no rule change:

- **V2** (tier 1, 24 pairs): the six v1.0.0 M_reg cells with ``compact-bfs``, exactly as in
  v1.2.0; arm ``cf`` is the candidate server (tool ``contention_cand``), arm ``ref`` the v1.2.0
  server (tool ``contention_base``); ``regression``, ``requests_per_s`` 10 % and
  ``latency_ns.p99`` 25 %.
- **N2** (tier 2, 12 pairs): V2's ``read95`` standalone cell (``Mreg-standalone-off-read95-b8-
  c16-100k-none``) on the candidate, gateway-identity authenticator on (``cf``,
  ``--server-env KNOTREL_AUTH=gateway-identity``) against off (``ref``). Both arms send the
  identity headers (``--identity-headers``), so they differ only by the server setting; each arm
  checks the ``authentication`` mode the server reports. ``regression``, V2's thresholds
  (decision D4).
- **N3** (tier 2, 12 pairs): the same cell and load on the default graph, with 64 additional
  graph resources registered but empty (``cf``, ``--idle-graphs 64``) against none (``ref``,
  ``--idle-graphs 0``: same server environment, nothing created). Before the windows the probe
  checks that the registry lists exactly the created records and that each reads back
  ``active``; the arm checks ``idle_graphs_created``, ``idle_graphs_listed`` and
  ``idle_graphs_verified``. ``regression`` on ``requests_per_s`` and ``latency_ns.p99`` with
  V2's thresholds; ``server_rss_kib`` (after the window) is a ``descriptive`` metric: absolute
  medians, their difference and the paired interval, no class.

**Removed cell (plan amendment 1):** the planned descriptive cell sending the load to one graph
resource through its own routes. knotrel 1.3 has no per-graph data route (knotrel
``docs/http-api.md``, "Graph resources": graph content per graph "is not part of this release
yet"), so graphs cannot be populated or addressed by data traffic. Qualification with populated
graphs and per-graph data routes is deferred to the release that exposes those operations.

Both arms of N2 and N3 run the same probe and the same candidate server (tool
``contention_cand``); they differ only by probe arguments. N2 and N3 cells carry their own
``pairs`` (12) and ``interval_order_statistics``: ``[r(3), r(10)]`` of 12 pairs, coverage
1 - 2 P(Bin(12, 1/2) <= 2) = 96.14 %, the order-statistic interval with coverage closest to
V2's 97.73 % ``[r(7), r(18)]`` of 24 pairs from above 95 % (the next one, ``[r(2), r(11)]``,
covers 99.37 %). Fixed by the maintainer before collection (plan amendment 1).

The order seed is derived by ``run_cf5.py`` from the matrix SHA-256 and the candidate SHA, as
in v1.2.0. V1, Q, B4 and N1 are run by their own collectors (``run_p0_aa.py``,
``run_v100q_q.py``, ``run_lifecycle_qualification.py``, ``run_v130q_snapshot.py``) and are not
in this matrix.

``--cap-hours`` records the budget; without it the matrix carries a placeholder (``cap: unset``).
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
DEFAULT_OUT = ROOT / "results" / "v1.3.0-qualification" / "v130q-matrix.json"
PLAN = "knotrel-benchmarks results/v1.3.0-qualification/PLAN.md"
REFERENCE = "v1.2.0"
ENGINE = "compact-bfs"
#: V2's read95 standalone cell (plan section 4.3), the base of N2 and N3.
N_CELL = "Mreg-standalone-off-read95-b8-c16-100k-none"
N_PAIRS = 12
#: One-based order statistics of the 12-pair interval (see the module docstring).
N_INTERVAL = (3, 10)
IDENTITY_SUBJECT = "knotrel-qualification"
IDLE_GRAPHS = 64
#: Process RSS after the window (KiB), reported per arm in N3 with no threshold.
RSS_METRIC = {"name": "server_rss_kib", "path": "server_rss_kib", "margin_kind": "memory",
              "margin": None, "direction": "lower_is_better", "descriptive": True}
MIN_FREE_DISK_GB = 2
PLACEHOLDER_CAP = 1_000


def order_statistic_coverage(n: int, lower: int, upper: int) -> float:
    """Coverage of ``[r(lower), r(upper)]`` for the median of ``n`` paired ratios."""
    below = sum(math.comb(n, k) for k in range(lower)) / 2 ** n
    above = sum(math.comb(n, k) for k in range(upper, n + 1)) / 2 ** n
    return 1 - below - above


def v2() -> List[Dict[str, Any]]:
    """The six v1.0.0 M_reg cells, as in v1.2.0 (``v120q_matrix.v2``)."""
    return [cf5.paired(f"V2-{cell['id']}", "V2", 1, None,
                       cf5.mreg_arm("contention_cand", cell, ENGINE),
                       cf5.mreg_arm("contention_base", cell, ENGINE), REFERENCE,
                       cf5.MREG_METRICS, rule="regression", check=cf5.MREG_CHECK)
            for cell in cf5.v100_cells("M_reg")]


def base_cell() -> Dict[str, Any]:
    cells = {c["id"]: c for c in cf5.v100_cells("M_reg")}
    cell = cells[N_CELL]
    assert cell["mode"] == "standalone" and cell["config"]["mix"] == "read95"
    return cell


def probe(extra: List[str], checks: List[Dict[str, Any]]) -> Dict[str, Any]:
    out = cf5.mreg_arm("contention_cand", base_cell(), ENGINE)
    out["args"] += [str(a) for a in extra]
    out["checks"] = out["checks"] + checks
    return out


def n_cell(cell_id: str, block: str, cf: Dict[str, Any], ref: Dict[str, Any], reference: str,
           metrics: List[Dict[str, Any]]) -> Dict[str, Any]:
    cell = cf5.paired(cell_id, block, 2, None, cf, ref, reference, metrics,
                      rule="regression", check=cf5.MREG_CHECK)
    cell["pairs"] = N_PAIRS
    cell["interval_order_statistics"] = list(N_INTERVAL)
    cell["coverage"] = round(order_statistic_coverage(N_PAIRS, *N_INTERVAL), 4)
    return cell


def setup_check(path: str, value: Any) -> Dict[str, Any]:
    return {"line": "kind=setup", "path": path, "equals": value}


def n2() -> List[Dict[str, Any]]:
    headers = ["--identity-headers", IDENTITY_SUBJECT]
    return [n_cell(f"N2-{N_CELL}-auth", "N2",
                   probe(headers + ["--server-env", "KNOTREL_AUTH=gateway-identity"],
                         [setup_check("server_authentication", "gateway-identity")]),
                   probe(headers, [setup_check("server_authentication", None)]),
                   "authenticator off", cf5.MREG_METRICS)]


def idle_arm(count: int) -> Dict[str, Any]:
    """An N3 arm: ``count`` empty graph records, verified in the registry before the windows."""
    return probe(["--idle-graphs", count],
                 [setup_check(name, count) for name in
                  ("idle_graphs_created", "idle_graphs_listed", "idle_graphs_verified")])


def n3() -> List[Dict[str, Any]]:
    return [n_cell(f"N3-{N_CELL}-idle{IDLE_GRAPHS}", "N3", idle_arm(IDLE_GRAPHS), idle_arm(0),
                   "no additional graph", cf5.MREG_METRICS + [RSS_METRIC])]


def build(cap_hours: Optional[float] = None) -> Dict[str, Any]:
    if cap_hours is not None and not 0 < cap_hours < PLACEHOLDER_CAP:
        raise SystemExit(f"--cap-hours must be in (0, {PLACEHOLDER_CAP}), got {cap_hours}")
    cells = v2() + n2() + n3()
    ids = [c["id"] for c in cells]
    assert len(ids) == len(set(ids)), "cell ids are unique"
    counts: Dict[str, int] = {}
    for cell in cells:
        counts[cell["block"]] = counts.get(cell["block"], 0) + 1
    return {
        "schema": "cf5-matrix-1",
        "plan": PLAN,
        "reference": REFERENCE,
        "cap": "set" if cap_hours is not None else "unset",
        "rules": {"pairs": 24, "warmup_pairs": 2, "interval_order_statistics": [7, 18],
                  "coverage": 0.9773, "margins": cf5.MARGINS,
                  "cell_pairs": {"N2": N_PAIRS, "N3": N_PAIRS},
                  "cap_hours": cap_hours if cap_hours is not None else PLACEHOLDER_CAP,
                  "second_session_cap_hours": 0,
                  "measurement_limit": {"calibration": str(cf5.CALIBRATION.relative_to(ROOT)),
                                        "tick_ns": cf5.TICK_NS,
                                        "clock_read_ns": cf5.CLOCK_READ_NS,
                                        "harness_gap_ns": cf5.HARNESS_GAP_NS},
                  "tiers": [1, 2],
                  "block_order": [["V2"], ["N2", "N3"]],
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
