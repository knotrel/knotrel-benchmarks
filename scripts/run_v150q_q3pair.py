#!/usr/bin/env python3
"""v1.5.0 qualification, paired Q3 window: v1.4.0 against the candidate at the Q3 load levels.

Pre-registered in results/v1.5.0-qualification/Q3-PAIRED-PREREGISTRATION.md (knotrel#189,
maintainer authorization of 2026-12-09). This is the frozen block Q runner
(``run_v100q_q.QRunner``) with two changes only:

- **Cells:** both sides run the three Q3 cells, ``L2 G100k C=0``, ``C=16`` and ``C=64``, in the
  load tool's order, in one tool invocation per side and pair (``LOAD_REPS=1``).
- **Schedule:** 12 pairs in ABBA order. The candidate (A) goes first in odd pairs and the
  v1.4.0 reference (B) in even pairs, so both sides see the same drift.

Everything else is the frozen runner's: the environment it removes, the step and failure
records, the one infrastructure rerun per observation, the cap (``--cap-s``, here the
pre-registered 2 700 s) and the run record. The same feeder and load tool serve both sides,
so the servers are the only difference.

Usage: run_v150q_q3pair.py CAMP OUT [--cap-s S] [--pairs N]
       (``--pairs 1`` is the preparatory smoke run; its data is excluded from the analysis.)
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Optional, Sequence

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cli_paths import confined, confined_directory  # noqa: E402
import run_v100q_q as q  # noqa: E402

PAIRS = 12
CAP_S = 2700.0
Q3_CELLS = ("L2 G100k C=0", "L2 G100k C=16", "L2 G100k C=64")
SIDES = {"candidate": ("cand-server", Q3_CELLS), "reference": ("ref-server", Q3_CELLS)}


def abba(pairs: int):
    """Pair n runs the candidate first when n is odd, the reference first when n is even."""
    return tuple((n, ("candidate", "reference") if n % 2 else ("reference", "candidate"))
                 for n in range(1, pairs + 1))


class Q3PairRunner(q.QRunner):
    SIDES = SIDES

    def __init__(self, camp: Path, out: Path, cap_s: float, pairs: int) -> None:
        super().__init__(camp, out, cap_s)
        self.ROUNDS = abba(pairs)


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("camp", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--cap-s", type=float, default=CAP_S)
    parser.add_argument("--pairs", type=int, default=PAIRS)
    args = parser.parse_args(argv)
    camp = confined_directory(args.camp, "CAMP")
    out = confined(args.out, "OUT")
    if out.exists():
        parser.error(f"refusing to reuse {out}")
    if args.pairs != PAIRS:
        print(f"note: {args.pairs} pairs instead of the pre-registered {PAIRS} (smoke run only)", file=sys.stderr)
    return Q3PairRunner(camp.resolve(), out.resolve(), args.cap_s, args.pairs).run()


if __name__ == "__main__":
    sys.exit(main())
