#!/usr/bin/env python3
"""v1.7.0 qualification, Q3P: the paired Q3 window against v1.6.0, each side with its feeder.

Plan: results/v1.7.0-qualification/PLAN.md, section 4.2 (knotrel#191). This is
``run_v150q_q3pair.py`` (the frozen block Q runner with the Q3 cells and 12 pairs in ABBA
order), with one change approved by the maintainer on 2026-12-14: each side runs its own
release's feeder, because the feeder itself changes in 1.7.

- reference: ``ref-server`` (v1.6.0) with ``feeder-v160``;
- candidate: ``cand-server`` with the candidate's feeder, ``feeder-a`` or ``feeder-ab``
  (``--candidate-feeder``), whichever the candidate ships after the decision on B.

The load tool is the candidate's for both sides; ``LOAD_FIXED_SECS`` is removed.

Usage: run_v170q_q3pair.py CAMP OUT --candidate-feeder a|ab [--cap-s S] [--pairs N]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Optional, Sequence

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cli_paths import confined, confined_directory  # noqa: E402
import run_v100q_q as q  # noqa: E402
import run_v150q_q3pair as p  # noqa: E402
from run_v170q_feeders import SideFeederMixin  # noqa: E402


class Q3PairFeederRunner(SideFeederMixin, q.QRunner):
    def __init__(self, camp: Path, out: Path, cap_s: float, pairs: int, candidate_feeder: str) -> None:
        super().__init__(camp, out, cap_s)
        self.SIDES = {"candidate": ("cand-server", p.Q3_CELLS, f"feeder-{candidate_feeder}"),
                      "reference": ("ref-server", p.Q3_CELLS, "feeder-v160")}
        self.ROUNDS = p.abba(pairs)


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("camp", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--candidate-feeder", choices=("a", "ab"), required=True)
    parser.add_argument("--cap-s", type=float, default=p.CAP_S)
    parser.add_argument("--pairs", type=int, default=p.PAIRS)
    args = parser.parse_args(argv)
    camp = confined_directory(args.camp, "CAMP")
    out = confined(args.out, "OUT")
    if out.exists():
        parser.error(f"refusing to reuse {out}")
    if args.pairs != p.PAIRS:
        print(f"note: {args.pairs} pairs instead of the pre-registered {p.PAIRS} (smoke run only)", file=sys.stderr)
    return Q3PairFeederRunner(camp.resolve(), out.resolve(), args.cap_s, args.pairs, args.candidate_feeder).run()


if __name__ == "__main__":
    sys.exit(main())
