#!/usr/bin/env python3
"""FU-V1 of the v1.2.0 qualification: listed V1 cells re-run with n = 48 (knotrel#182, plan 14.9).

The maintainer pre-authorized this follow-up with plan section 14.9 (approved 2026-11-28):
each listed V1 cell that is not PASS on the candidate runs once more with 48 pairs, the
interval is ``[r(16), r(33)]`` (coverage 98.67 %), and the rules are the frozen A rules.

The 48 pairs come from four blocks, each a v0.4.0 extension plan of 12 balanced pairs per
cell (three sessions, two B->C and two C->B pairs per session). Nothing is analyzed between
blocks; this analyzer runs once, on all 48 pairs of each cell.

What it reuses from the frozen analyzer (``analyze_bc_qualification``) unchanged:
- ``load_pairs``, ``_check_consistency`` and ``_check_design`` (provenance, identity,
  fingerprint, timeline and per-block balance checks);
- ``evaluate_cell(..., final=False)`` for the metrics, the tolerances (primary 10 %, query
  tail 25 %, RSS 20 %) and the report-only metrics.

What is specific to this follow-up:
- the interval ranks for n = 48, ``(16, 33)``, added to the frozen table at import;
- the final v0.4.0 class. The frozen ``evaluate_cell(final=True)`` treats only n = 24 as an
  extended sample, so the final ladder is applied here with n = 48 as the final fixed
  sample: REGRESSION if any gated metric is REGRESSION; PASS if all are PASS; otherwise
  REGRESSION if the primary is INCONCLUSIVE with its median above tolerance,
  INCONCLUSIVE_DISCLOSED if the primary is INCONCLUSIVE and every gated supporting metric
  is PASS, and UNRESOLVED in every other case.

A follow-up's class replaces nothing: the n = 24 class of the session stands next to it.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))
import analyze_bc_qualification as frozen  # noqa: E402
from cli_paths import confined, confined_directory  # noqa: E402

RULES = "v0.4.0"
BLOCKS = 4
PAIRS_PER_BLOCK = frozen.MAIN_PAIRS_PER_CELL  # 12
PAIRS_PER_CELL = BLOCKS * PAIRS_PER_BLOCK  # 48
INTERVAL_RANKS = (16, 33)
frozen.INTERVAL_RANKS.setdefault(PAIRS_PER_CELL, INTERVAL_RANKS)
if frozen.INTERVAL_RANKS[PAIRS_PER_CELL] != INTERVAL_RANKS:  # pragma: no cover - import-time guard
    raise RuntimeError("frozen interval table disagrees on n = 48")

# Plan 14.9: the V1 cells that may enter FU-V1 (only those not PASS on the candidate do).
LISTED_CELLS = (
    "http_lifecycle_compact_bfs_small",
    "http_standalone_batch_b1_compact_bfs",
    "http_standalone_batch_b256_compact_bfs",
)


def coverage(n: int, k: int) -> float:
    """Coverage of ``[r(k), r(n+1-k)]`` for the median: ``1 - 2 P(Bin(n, 1/2) <= k - 1)``."""
    return 1.0 - 2.0 * sum(math.comb(n, i) for i in range(k)) / 2 ** n


def final_status(cell: Dict[str, Any]) -> str:
    """The frozen v0.4.0 final ladder, with n = 48 as the final fixed sample."""
    primary = cell["primary"]
    gated = [m for m in cell["supporting"] if m["status"] != frozen.REPORT_ONLY_STATUS]
    statuses = [primary["status"]] + [m["status"] for m in gated]
    if frozen.REGRESSION in statuses:
        return frozen.REGRESSION
    if all(s == frozen.PASS for s in statuses):
        return frozen.PASS
    if primary["status"] == frozen.INCONCLUSIVE and primary["median_exceeds_tolerance"]:
        return frozen.REGRESSION
    if primary["status"] == frozen.INCONCLUSIVE and all(m["status"] == frozen.PASS for m in gated):
        return frozen.INCONCLUSIVE_DISCLOSED
    return frozen.UNRESOLVED


def _block(pairs: List[Dict[str, Any]], name: str, cells: Sequence[str]) -> Dict[str, List[Dict[str, Any]]]:
    grouped = frozen._group(pairs)
    if sorted(grouped) != sorted(cells):
        raise frozen.AnalysisError(f"{name} cells {sorted(grouped)} are not the follow-up cells {sorted(cells)}")
    for cell_id, cell_pairs in grouped.items():
        if len(cell_pairs) != PAIRS_PER_BLOCK:
            raise frozen.AnalysisError(f"{name} {cell_id}: {len(cell_pairs)} pairs, expected {PAIRS_PER_BLOCK}")
    frozen._check_design(grouped, name)
    return grouped


def analyze(blocks: Sequence[Path], cells: Sequence[str]) -> Dict[str, Any]:
    """The FU-V1 decision on 48 pairs per cell; raises ``AnalysisError`` on any problem."""
    if len(blocks) != BLOCKS:
        raise frozen.AnalysisError(f"{len(blocks)} blocks given, expected {BLOCKS}")
    if len({Path(b).resolve() for b in blocks}) != BLOCKS:
        raise frozen.AnalysisError("a block directory is given twice")
    cells = list(dict.fromkeys(cells))
    if not cells or any(c not in LISTED_CELLS for c in cells):
        raise frozen.AnalysisError(f"follow-up cells {cells} must be a non-empty subset of {list(LISTED_CELLS)}")
    loaded = [frozen.load_pairs(b, "extension") for b in blocks]
    for index in range(1, BLOCKS):
        if min(min(p["launches"]) for p in loaded[index]) <= max(max(p["completions"]) for p in loaded[index - 1]):
            raise frozen.AnalysisError(f"block {index + 1} observations were launched before block {index} ended")
    frozen._check_consistency([p for block in loaded for p in block])
    grouped = [_block(block, f"block{i + 1}", cells) for i, block in enumerate(loaded)]
    decided = []
    for cell_id in sorted(cells):
        pairs = [p for g in grouped for p in g[cell_id]]
        cell = frozen.evaluate_cell(cell_id, pairs, RULES, final=False)
        if cell["pairs"] != PAIRS_PER_CELL:
            raise frozen.AnalysisError(f"{cell_id}: {cell['pairs']} pairs, expected {PAIRS_PER_CELL}")
        cell.pop("extension_required", None)
        cell.pop("extension_disposition", None)
        cell["status"] = final_status(cell)
        cell["blocks"] = {f"block{i + 1}": len(g[cell_id]) for i, g in enumerate(grouped)}
        decided.append(cell)
    low, high = INTERVAL_RANKS
    return {
        "analysis": "knotrel-v1.2.0-qualification-FU-V1",
        "design": "fixed n = 48 per cell in four blocks of 12, no interim look (plan section 14.9)",
        "rules": RULES,
        "interval_definition": f"paired log ratios ln(C/B); one-based order statistics n=48 r({low}),r({high})",
        "interval_coverage": coverage(PAIRS_PER_CELL, low),
        "tolerances": frozen.TOLERANCES,
        "pairs_per_cell": PAIRS_PER_CELL,
        "pairs": sum(len(b) for b in loaded),
        "inputs": {"script_sha256": frozen._sha256(Path(__file__).read_bytes()),
                   "frozen_analyzer_sha256": frozen._sha256(Path(frozen.__file__).read_bytes()),
                   "blocks": [frozen._inputs_digest(b, d, "extension") for b, d in zip(loaded, blocks)]},
        "phase": "final",
        "cells": decided,
    }


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--block", type=Path, action="append", required=True,
                        help="Raw directory of one block (give it four times, in launch order).")
    parser.add_argument("--cells", nargs="+", required=True, help="The follow-up cells.")
    parser.add_argument("--output", type=Path, required=True, help="Output JSON file (must not exist).")
    args = parser.parse_args(argv)
    args.block = [confined_directory(b, "--block") for b in args.block]
    args.output = confined(args.output, "--output")
    if args.output.exists():
        parser.error(f"{args.output} already exists")
    if not args.output.parent.is_dir():
        parser.error(f"{args.output.parent} is not a directory")
    try:
        report = analyze(args.block, args.cells)
    except frozen.AnalysisError as error:
        print(f"analysis refused: {error}", file=sys.stderr)
        return 2
    except (TypeError, AttributeError, KeyError, ValueError, ArithmeticError, RecursionError) as error:
        print(f"analysis refused: malformed input ({type(error).__name__}: {error})", file=sys.stderr)
        return 2
    try:
        text = json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n"
    except ValueError as error:
        print(f"analysis refused: non-finite value in the report ({error})", file=sys.stderr)
        return 2
    with args.output.open("x") as handle:
        handle.write(text)
    print("FU-V1 decision (v0.4.0, n = 48): " + ", ".join(f"{c['cell_id']}={c['status']}" for c in report["cells"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
