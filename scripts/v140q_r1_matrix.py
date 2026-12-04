#!/usr/bin/env python3
"""Derives the matrix of amendment R1 of the v1.4.0 qualification (knotrel#188).

    v140q_r1_matrix.py --base results/v1.4.0-qualification/v140q-matrix.json \\
        --scope results/v1.4.0-qualification/R1-scope.json \\
        --out results/v1.4.0-qualification/v140q-r1-matrix.json

Plan: ``results/v1.4.0-qualification/PLAN.md`` section 15. The R1 matrix is attempt 1's frozen
matrix restricted to the cells that the scope record selects (``selected_cells``), with the
amended cap. Every kept cell is copied unchanged: arguments, seeds, rounds, pairs, warmup,
metrics, margins and interval. ``run_cf5.py`` runs it and ``analyze_cf5.py`` classifies it with
no rule change. The order seed is derived by ``run_cf5.py`` from this matrix's SHA-256 and the
R1 candidate SHA, as in attempt 1.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cli_paths import confined  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base", type=Path, required=True)
    parser.add_argument("--scope", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.base = confined(args.base, "--base")
    args.scope = confined(args.scope, "--scope")
    args.out = confined(args.out, "--out")
    base_bytes = args.base.read_bytes()
    base = json.loads(base_bytes)
    scope = json.loads(args.scope.read_text())
    wanted = scope["selected_cells"]
    by_id = {c["id"]: c for c in base["cells"]}
    missing = [c for c in wanted if c not in by_id]
    if missing:
        parser.error(f"cells not in the base matrix: {missing}")
    cells = [c for c in base["cells"] if c["id"] in set(wanted)]
    counts = Counter(c["block"] for c in cells if c["kind"] == "paired")
    rules = dict(base["rules"])
    rules["cap_hours"] = scope["cap_hours"]
    rules["cell_pairs"] = {b: n for b, n in base["rules"]["cell_pairs"].items() if b in counts}
    matrix = {
        "amendment": "R1",
        "base_matrix": str(args.base),
        "base_matrix_sha256": hashlib.sha256(base_bytes).hexdigest(),
        "cap": base.get("cap"),
        "cells": cells,
        "counts": dict(sorted(counts.items())),
        "plan": base["plan"],
        "reference": base["reference"],
        "rules": rules,
        "schema": base["schema"],
        "total_comparisons": sum(counts.values()),
    }
    args.out.write_text(json.dumps(matrix, indent=1, sort_keys=True) + "\n")
    print(f"{len(cells)} cells, {matrix['counts']}, cap {rules['cap_hours']} h -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
