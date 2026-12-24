#!/usr/bin/env python3
"""Window plans, specifications and run order of the formal matrix (#15, PLAN 8.1, 11, 14).

    xcomp_freeze_specs.py --out DIR [--rates-s0 FILE] [--rates-r4 FILE]

Writes, under ``DIR``:

- ``specs/plan-<window>-<arm>.json``: the stage plan of each arm of each window;
- ``specs/<window>.json``: the window specification that ``run_xcomp_window.py window`` reads, with
  ``plans`` relative to the campaign directory (``specs/...``);
- ``ORDER.json``: every window with its order seed and its run order (``schedule``);
- ``RATES.json``: the open-loop rates of every cell, recomputed from the calibrated saturations;
- ``SPECS.sha256``: the SHA-256 of every file above.

Nothing runs a product. The output is a pure function of the inputs and the constants below, so a
second run writes identical bytes.

**Rates** (PLAN 8.1 with the r3 rule): for each cell, over the arms that hold a rate for the mix,
``R_low`` = 50 % of the lowest M1 (W1) or M2 (W2) saturation, ``R_low_u`` = 50 % of the lowest M3
saturation, ``R_high`` = 80 % of the highest M1 saturation. An arm whose saturation is ``null`` holds
no rate and is left out (r3, A5). Values are rounded with Python's ``round`` (halves to even) on the
exact fraction, which reproduces every published rate of S0 and of R4-S3; the generator refuses to run
if a recomputed rate differs from a published one.

**Stages** (PLAN 8.1, 11.1): G1 and G1-R arms run warm-up, R1, R16, U (B=1, 16, 256, bridge), M1,
M2, M3 and MH; PG-CTE adds the PG-BFS stages R1-P2, R16-P2 and M1-P2 at PG-CTE's rates (r2). G2 runs
warm-up, U, M1, M2, M3 and MH; G3 warm-up, R16, M1 and M2 with freshness markers, and L; K warm-up,
R1, R16, U and M2. Open-loop stages last 20 s, or 15 s in the windows of ``FALLBACK_15S`` (the
PLAN 14 fallback where the smoke projects a window above 72 minutes; A5 and R5-3 keep 20 s at 100k).

**Block I** (r6, R6-3): three windows ``f-i-rep<r>``, one repetition each over the 8 G1 datasets and
the 7 systems of ``run_xcomp_window.IMPORT_SYSTEMS``, in the runner's ``import_schedule`` order (the
systems rotate by repetition and dataset); its ``seed`` is the repetition, which draws nothing.

**Order seeds**: each window's seed is the first 31 bits of SHA-256 of ``"1518:<window>"``, so each
window draws its own balanced order from the campaign seed 1518 (PLAN 11.2, 22.1).

Time and space: O(windows × stages); the output is a few hundred kilobytes.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from fractions import Fraction
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

SCRIPTS = Path(__file__).resolve().parent
REPO = SCRIPTS.parent
sys.path.insert(0, str(SCRIPTS))
import run_xcomp_window as rw  # noqa: E402
from cli_paths import confined  # noqa: E402

CAMPAIGN = REPO / "results/ext-connectivity-v1.7.0"
RATES_S0 = CAMPAIGN / "s0/data/rates-summary.json"
RATES_R4 = CAMPAIGN / "s1/data/r4-rates.json"

#: Campaign seed (PLAN 22.1): datasets, traces and the order seeds derive from it.
CAMPAIGN_SEED = 1518

#: Arms per group (PLAN 5.1, 11.1).
G1_ARMS = ("K-CF-D", "PG-CTE", "N4J-CY")
BLOCK_ARMS = {"G1": G1_ARMS, "G1-R": G1_ARMS, "K": ("K-CF-D", "K-BFS-D"),
              "G2": ("K-CF-M", "PG-CTE-U"), "G3": ("PGK-F", "N4J-GDS")}

#: Formal windows of the core matrix and G1-R: (matrix block, dataset, rounds, windows of it).
#: K has one window per dataset (r6, R6-1). Block I is generated separately (``import_windows``).
MATRIX: Tuple[Tuple[str, str, int, int], ...] = (
    ("G1", "sparse-d4-10000", 6, 1),
    ("G1", "sparse-d4-100000", 6, 1),
    ("G1", "sparse-d16-100000", 6, 1),
    ("G1", "ring-100000", 6, 1),
    ("G1", "hub-100000", 6, 1),
    ("G1", "fragmented-100000", 6, 1),
    ("G1", "sparse-d4-1000000", 6, 1),
    ("G1", "hub-1000000", 6, 1),
    ("G1-R", "snap-roadpa-1m", 6, 1),
    ("G1-R", "snap-webgoogle", 6, 1),
    ("G1-R", "snap-amazon", 6, 1),
    ("K", "sparse-d4-100000", 8, 1),
    ("K", "ring-100000", 8, 1),
    ("K", "hub-100000", 8, 1),
    ("G2", "sparse-d4-100000", 8, 1),
    ("G2", "hub-100000", 8, 1),
    ("G3", "sparse-d4-100000", 4, 2),
    ("G3", "hub-100000", 4, 2),
)

#: Windows whose open-loop stages last 15 s (PLAN 14 fallback, scope r6 R6-2): the 1M G1 windows and
#: the G1-R windows, whose smoke projects above 72 minutes. Every other window keeps 20 s.
FALLBACK_15S = frozenset({("G1", "sparse-d4-1000000"), ("G1", "hub-1000000"),
                          ("G1-R", "snap-roadpa-1m"), ("G1-R", "snap-webgoogle"), ("G1-R", "snap-amazon")})

#: Block I (r6, R6-3): repetitions, the 8 G1 datasets in the frozen order, and the label used as
#: the window's ``dataset`` (each unit's dataset is in its ``import.json``).
IMPORT_REPETITIONS = 3
IMPORT_DATASETS = tuple(ds for block, ds, _, _ in MATRIX if block == "G1")
IMPORT_LABEL = "g1-datasets"

RATE_KEYS = ("R_low_W1", "R_low_W2", "R_low_u", "R_high")
MIX_OF_RATE = {"R_low_W1": "M1", "R_low_W2": "M2", "R_low_u": "M3"}


def half_even(x: Fraction) -> int:
    """``round`` of an exact fraction: halves go to the even integer (the rule of the published rates)."""
    return round(x)


def cell_rates(saturation: Dict[str, Dict[str, Optional[float]]]) -> Dict[str, Optional[int]]:
    """Rates of one cell from its arms' saturations (module docstring). A rate whose mix no arm
    holds, or a mix absent from every arm (K has only M2), is ``None``."""
    out: Dict[str, Optional[int]] = {}
    for key, mix in MIX_OF_RATE.items():
        held = [Fraction(str(s[mix])) for s in saturation.values() if s.get(mix) is not None]
        out[key] = half_even(min(held) / 2) if held else None
    held = [Fraction(str(s["M1"])) for s in saturation.values() if s.get("M1") is not None]
    out["R_high"] = half_even(max(held) * Fraction(4, 5)) if held else None
    return out


def load_rates(s0: Dict[str, Any], r4: Dict[str, Any]) -> Dict[Tuple[str, str], Dict[str, Optional[int]]]:
    """Recompute the rates of every cell and check them against the published ones. A published
    ``null`` (the 1M G1 cells of S0, before the r3 rule) is filled by the recomputation; any other
    difference stops the generation."""
    cells: Dict[Tuple[str, str], Dict[str, Optional[int]]] = {}
    sources = [(group, ds, v) for group, ds_map in s0["groups"].items() for ds, v in ds_map.items()]
    sources += [("G1-R", ds, v) for ds, v in r4.items()]
    for group, ds, v in sources:
        mine = cell_rates(v["saturation"])
        # The r3 case: some arm holds no rate for a mix it was calibrated on.
        r3_case = any(s.get(m) is None for s in v["saturation"].values() for m in ("M1", "M2", "M3") if m in s)
        cell: Dict[str, Optional[int]] = {}
        for key, published in v.get("rates", {}).items():
            if published is not None and mine.get(key) != published:
                raise SystemExit(f"rate {group} {ds} {key}: recomputed {mine.get(key)}, published {published}")
            # A published null stays null (for example G3's R_high: G3 has no MH stage), except in
            # the r3 case, where the rule fills it from the arms that hold a rate.
            cell[key] = mine.get(key) if (published is not None or r3_case) else None
        cells[(group, ds)] = cell
    return cells


def stage(name: str, mode: str, trace_stage: Optional[str] = None, **kw: Any) -> Dict[str, Any]:
    """One plan stage in the runner's format (``arm_plan``, TOOLING.md)."""
    out: Dict[str, Any] = {"name": name, "trace_stage": trace_stage or name, "mode": mode}
    out.update(kw)
    return out


def updates() -> List[Dict[str, Any]]:
    """Stage U (PLAN 8.1): B=1, 16 and 256 for 10 s each, then the bridge sequence."""
    return [stage(f"U-B{b}", "cycle", duration_s=10) for b in (1, 16, 256)] + [stage("U-bridge", "sequence")]


def plan_for(block: str, arm: str, rates: Dict[str, Optional[int]], open_s: int) -> Dict[str, Any]:
    """The stage plan of one arm in one cell (module docstring)."""
    warm = stage("warmup", "closed", clients=16, duration_s=15)
    r1 = stage("R1", "closed", clients=1, duration_s=15)
    r16 = stage("R16", "closed", clients=16, duration_s=15)

    def m(name: str, key: str, **kw: Any) -> Dict[str, Any]:
        if rates.get(key) is None:
            raise SystemExit(f"no rate {key} for a {block} cell")
        return stage(name, "open", trace_stage=kw.pop("trace_stage", name), rate=rates[key], duration_s=open_s, **kw)

    if block in ("G1", "G1-R"):
        p2 = arm == "PG-CTE"
        stages = [warm, r1] + ([dict(r1, name="R1-P2", query="p2")] if p2 else [])
        stages += [r16] + ([dict(r16, name="R16-P2", query="p2")] if p2 else [])
        stages += updates() + [m("M1", "R_low_W1")]
        stages += [m("M1-P2", "R_low_W1", trace_stage="M1", query="p2")] if p2 else []
        stages += [m("M2", "R_low_W2"), m("M3", "R_low_u"), m("MH", "R_high", trace_stage="MH")]
    elif block == "G2":
        stages = [warm] + updates() + [m("M1", "R_low_W1"), m("M2", "R_low_W2"), m("M3", "R_low_u"),
                                       m("MH", "R_high")]
    elif block == "G3":
        stages = [warm, r16, m("M1", "R_low_W1", markers=True), m("M2", "R_low_W2", markers=True),
                  stage("L", "backlog", trace_stage="L-queries", rate=rates["R_low_W1"], duration_s=60)]
    elif block == "K":
        stages = [warm, r1, r16] + updates() + [m("M2", "R_low_W2")]
    else:
        raise SystemExit(f"unknown block {block}")
    return {"stages": stages}


def order_seed(window: str) -> int:
    """The window's order seed (module docstring)."""
    return int.from_bytes(hashlib.sha256(f"{CAMPAIGN_SEED}:{window}".encode()).digest()[:4], "big") >> 1


def window_name(block: str, dataset: str, index: int, count: int) -> str:
    """A plain identifier accepted by the runner: ``f-<block>-<dataset>[-<n>]``."""
    base = f"f-{block.lower()}-{dataset}"
    return base if count == 1 else f"{base}-{index + 1}"


def generate(s0: Dict[str, Any], r4: Dict[str, Any]) -> Dict[str, Any]:
    """Every file to write, as ``{relative path: JSON value}``, plus the index."""
    rates = load_rates(s0, r4)
    files: Dict[str, Any] = {}
    order: List[Dict[str, Any]] = []
    for block, dataset, rounds, count in MATRIX:
        group = "G1-R" if block == "G1-R" else ("G1" if block == "G1" else block)
        cell = rates[(group, dataset)]
        open_s = 15 if (block, dataset) in FALLBACK_15S else 20
        for i in range(count):
            name = window_name(block, dataset, i, count)
            plans = {}
            for arm in BLOCK_ARMS[block]:
                rel = f"specs/plan-{name}-{arm}.json"
                files[rel] = plan_for(block, arm, cell, open_s)
                plans[arm] = rel
            spec = {"window": name, "block": "G1" if block == "G1-R" else block, "matrix_block": block,
                    "dataset": dataset, "arms": list(BLOCK_ARMS[block]), "rounds": rounds,
                    "seed": order_seed(name), "plans": plans, "formal": True, "max_minutes": 75,
                    "retention": "all", "dispatch_qos": "default", "knotrel_log": None}
            rw.validate_spec(spec)
            files[f"specs/{name}.json"] = spec
            order.append({"window": name, "matrix_block": block, "dataset": dataset, "rounds": rounds,
                          "open_loop_s": open_s, "status": "candidate",
                          "seed": spec["seed"], "rates": cell,
                          "order": rw.schedule(spec["block"], spec["arms"], rounds, spec["seed"])})
    for r in range(IMPORT_REPETITIONS):
        name = f"f-i-rep{r + 1}"
        spec = {"window": name, "block": "I", "matrix_block": "I", "dataset": IMPORT_LABEL,
                "datasets": list(IMPORT_DATASETS), "arms": list(rw.IMPORT_SYSTEMS), "rounds": 1,
                "repetition": r, "seed": r, "plans": {}, "formal": True, "max_minutes": 75,
                "retention": "all", "dispatch_qos": "default", "knotrel_log": None}
        rw.validate_spec(spec)
        files[f"specs/{name}.json"] = spec
        order.append({"window": name, "matrix_block": "I", "dataset": IMPORT_LABEL, "rounds": 1,
                      "open_loop_s": None, "status": "candidate", "seed": r, "rates": None,
                      "order": rw.import_schedule(spec["arms"], spec["datasets"], r)})
    files["ORDER.json"] = {"campaign_seed": CAMPAIGN_SEED, "windows": order}
    files["RATES.json"] = {f"{g}/{d}": r for (g, d), r in sorted(rates.items())}
    return files


def dump(value: Any) -> bytes:
    """Canonical JSON bytes (sorted keys, two-space indent, final newline)."""
    return (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()


def write(out: Path, files: Dict[str, Any]) -> List[str]:
    """Write every file under ``out`` and ``SPECS.sha256``; return the checksum lines."""
    lines = []
    for rel in sorted(files):
        data = dump(files[rel])
        path = out / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        lines.append(f"{hashlib.sha256(data).hexdigest()}  {rel}")
    (out / "SPECS.sha256").write_text("".join(ln + "\n" for ln in lines))
    return lines


def main(argv: Optional[Sequence[str]] = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--out", required=True)
    p.add_argument("--rates-s0", default=str(RATES_S0))
    p.add_argument("--rates-r4", default=str(RATES_R4))
    a = p.parse_args(argv)
    out = confined(a.out, "--out")
    s0 = json.loads(confined(a.rates_s0, "--rates-s0").read_text())
    r4 = json.loads(confined(a.rates_r4, "--rates-r4").read_text())
    lines = write(out, generate(s0, r4))
    print(f"{len(lines)} files written to {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
