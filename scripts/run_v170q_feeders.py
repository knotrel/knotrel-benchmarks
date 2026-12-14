#!/usr/bin/env python3
"""v1.7.0 qualification, blocks F and Q5: three feeders on the candidate server.

Plan: results/v1.7.0-qualification/PLAN.md, sections 4.1, 4.3 and 5 (knotrel#191). This is the
frozen block Q runner (``run_v100q_q.QRunner``) with these changes only:

- **Sides are feeders.** The arms ``v160``, ``a`` and ``ab`` all run the candidate server
  (``targets/cand-server``); each names its own feeder binary (``targets/feeder-v160``,
  ``targets/feeder-a``, ``targets/feeder-ab``). One load tool, built at the candidate
  (``targets/feeder-a/release/examples/load``), serves every arm.
- **Cells.** Block F: ``L2 G100k C=0``, ``C=16`` and ``C=64`` with ``LOAD_FIXED_SECS=20``.
  Block Q5: ``L1 G100k C=16`` and ``C=64``, without it.
- **Schedule.** The rounds and their arm order come from ``FREEZE.json`` (``block_f_order``,
  ``block_q5_order``): 12 rounds for F, 6 for Q5. ``--rounds 1`` is the smoke run (the first
  round), excluded from the analysis.

Everything else is the frozen runner's: the environment it removes (plus ``LOAD_FIXED_SECS``,
set only by block F), the step and failure records, the one infrastructure rerun per
observation, the cap and the run record.

Usage: run_v170q_feeders.py CAMP OUT --block F|Q5 --freeze FREEZE.json [--cap-s S] [--rounds N]
       run_v170q_feeders.py --check-cells LOAD_RS
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cli_paths import confined, confined_directory  # noqa: E402
import run_v100q_q as q  # noqa: E402

ARMS = ("v160", "a", "ab")
FEEDERS = {"v160": "feeder-v160", "a": "feeder-a", "ab": "feeder-ab"}
F_CELLS = ("L2 G100k C=0", "L2 G100k C=16", "L2 G100k C=64")
Q5_CELLS = ("L1 G100k C=16", "L1 G100k C=64")
#: Block -> (cells, LOAD_FIXED_SECS or None, rounds in the plan, cap in seconds).
BLOCKS = {"F": (F_CELLS, "20", 12, 6900.0), "Q5": (Q5_CELLS, None, 6, 4200.0)}
FREEZE_KEYS = {"F": "block_f_order", "Q5": "block_q5_order"}


def balanced_orders(rounds: int) -> Tuple[Tuple[str, ...], ...]:
    """The plan's balanced schedule shape: each permutation of the three arms used
    ``rounds / 6`` times. The frozen sequence itself is in ``FREEZE.json``; this only checks
    a sequence has that shape."""
    from itertools import permutations
    perms = list(permutations(ARMS))
    assert rounds % len(perms) == 0, rounds
    return tuple(perms) * (rounds // len(perms))


def check_sequence(sequence: Sequence[Sequence[str]], rounds: int) -> List[str]:
    """Problems with a frozen arm sequence: ``rounds`` rounds, each a permutation of the arms,
    each permutation used equally often (so each arm is in each position equally often and
    each ordered pair of arms is adjacent equally often)."""
    problems = []
    if len(sequence) != rounds:
        problems.append(f"{len(sequence)} rounds instead of {rounds}")
    for i, order in enumerate(sequence, 1):
        if sorted(order) != sorted(ARMS):
            problems.append(f"round {i} is not a permutation of {ARMS}: {order}")
    if not problems and sorted(map(tuple, sequence)) != sorted(balanced_orders(rounds)):
        problems.append("the permutations are not used equally often")
    return problems


class SideFeederMixin:
    """Gives each side its own feeder binary; ``SIDES[side] = (server, cells, feeder)``."""

    fixed_secs: Optional[str] = None
    current_side: Optional[str] = None
    #: Amendment A1: set when the window's stop file (``V170Q_STOP_FILE``) appeared.
    stop_reason: Optional[str] = None

    def binaries(self) -> Dict[str, Path]:
        t = self.targets
        out = {"cand-server": t / "cand-server/release/knotrel-server",
               "ref-server": t / "ref-server/release/knotrel-server",
               "load": t / "feeder-a/release/examples/load"}
        for key in FEEDERS.values():
            out[key] = t / key / "release/knotrel-pg-feeder"
        # The frozen runner's env() reads "feeder"; env() below replaces it per side.
        out["feeder"] = out["feeder-a"]
        return out

    def env(self, server: Path, cells: Sequence[str], step_dir: Path) -> Dict[str, str]:
        env = super().env(server, cells, step_dir)
        env.pop("LOAD_FIXED_SECS", None)
        env["FEEDER_BIN"] = str(self.binaries()[self.SIDES[self.current_side][2]])
        if self.fixed_secs is not None:
            env["LOAD_FIXED_SECS"] = self.fixed_secs
        return env

    def step(self, name: str, side: str, cells: Sequence[str]) -> List[str]:
        """Amendment A1: once the memory sampler has written the stop file (a swap-out made the
        window definitively NONCONFORMING), no further step runs; its cells stay unobserved."""
        stop = os.environ.get("V170Q_STOP_FILE")
        if self.stop_reason is None and stop and Path(stop).exists():
            self.stop_reason = Path(stop).read_text().strip()
        if self.stop_reason is not None:
            self.append("steps.jsonl", {"step": name, "side": side, "cells": list(cells), "state": "NOT_RUN",
                                        "reason": "A1 stop: the window is definitively NONCONFORMING"})
            return list(cells)
        self.current_side = side
        return super().step(name, side, cells)

    def run(self) -> int:
        code = super().run()
        if self.stop_reason is not None:
            path = self.out / "run.json"
            record = json.loads(path.read_text())
            record.update({"status": "STOPPED_NONCONFORMING", "cap_reached": False,
                           "cause": "A1: a swap-out made the window definitively NONCONFORMING; the steps after it "
                                    "did not run and the collected data are kept",
                           "stop": json.loads(self.stop_reason)})
            path.write_text(json.dumps(record, indent=1) + "\n")
            print(f"Q STOPPED_NONCONFORMING: {self.stop_reason}")
            return 1
        return code


class FeederRunner(SideFeederMixin, q.QRunner):
    def __init__(self, camp: Path, out: Path, block: str, sequence: Sequence[Sequence[str]], cap_s: float) -> None:
        super().__init__(camp, out, cap_s)
        cells, self.fixed_secs, _, _ = BLOCKS[block]
        self.SIDES = {arm: ("cand-server", cells, FEEDERS[arm]) for arm in ARMS}
        self.ROUNDS = tuple((n, tuple(order)) for n, order in enumerate(sequence, 1))


def check_cells(load_rs: str) -> List[str]:
    keys = q.tool_cell_keys(load_rs)
    if not keys:
        return ["no CELLS table in the load tool source"]
    problems = []
    for block, (cells, *_rest) in BLOCKS.items():
        if any(c not in keys for c in cells) or list(cells) != [k for k in keys if k in cells]:
            problems.append(f"{block}: {cells} are not cells of the load tool in its order {keys}")
    if "LOAD_FIXED_SECS" not in load_rs:
        problems.append("the load tool has no LOAD_FIXED_SECS mode (knotrel#382)")
    return problems


def main(argv: Optional[Sequence[str]] = None) -> int:
    args_in = list(sys.argv[1:] if argv is None else argv)
    if args_in[:1] == ["--check-cells"] and len(args_in) == 2:
        problems = check_cells(confined(args_in[1], "LOAD_RS").read_text())
        for p in problems:
            print(p, file=sys.stderr)
        if not problems:
            print("v170q cells ok")
        return 1 if problems else 0
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("camp", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--block", choices=sorted(BLOCKS), required=True)
    parser.add_argument("--freeze", type=Path, required=True)
    parser.add_argument("--cap-s", type=float)
    parser.add_argument("--rounds", type=int)
    args = parser.parse_args(args_in)
    camp = confined_directory(args.camp, "CAMP")
    out = confined(args.out, "OUT")
    if out.exists():
        parser.error(f"refusing to reuse {out}")
    _, _, planned, cap = BLOCKS[args.block]
    sequence = json.loads(confined(args.freeze, "FREEZE").read_text())[FREEZE_KEYS[args.block]]
    problems = check_sequence(sequence, planned)
    if problems:
        parser.error(f"frozen {FREEZE_KEYS[args.block]}: {'; '.join(problems)}")
    rounds = args.rounds or planned
    if rounds != planned:
        print(f"note: {rounds} rounds instead of the planned {planned} (smoke run only)", file=sys.stderr)
    return FeederRunner(camp.resolve(), out.resolve(), args.block, sequence[:rounds], args.cap_s or cap).run()


if __name__ == "__main__":
    sys.exit(main())
