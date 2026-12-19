#!/usr/bin/env python3
"""Summary of the S0 rate calibration of the external comparison (#15): from the ramps written by
``xcomp_calibrate.py ramp`` to the candidate open-loop rates of PLAN 8.1, per group and cell.

    xcomp_s0_summary.py --calibration DIR --out FILE.json [--markdown FILE.md]

Rules (PLAN 8.1, applied to the ramps' saturation estimates, which are within a factor ~1.18 of the
true value because of the ramp grid):

- ``R_low`` (W1 and W2 stages) = 50 % of the lowest saturation among the group's arms, per mix;
- ``R_high`` (MH) = 80 % of the highest W1 saturation among the group's arms;
- ``R_low_u`` (W3) = 50 % of the lowest W3 saturation.

A cell with a missing ramp, or an arm with no holding rate, gets no rate and is listed as such.
These are candidates for the freeze, not frozen values.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))
from cli_paths import confined, confined_directory  # noqa: E402

GROUPS: Dict[str, Dict[str, Any]] = {
    "G1": {"arms": ["K-CF-D", "PG-CTE", "N4J-CY"], "mixes": ["M1", "M2", "M3"],
           "cells": ["sparse-d4-10000", "sparse-d4-100000", "sparse-d16-100000", "ring-100000", "hub-100000",
                     "fragmented-100000", "sparse-d4-1000000", "hub-1000000"]},
    "K": {"arms": ["K-CF-D", "K-BFS-D"], "mixes": ["M2"], "cells": ["sparse-d4-100000", "ring-100000", "hub-100000"]},
    "G2": {"arms": ["K-CF-M", "PG-CTE-U"], "mixes": ["M1", "M2", "M3"], "cells": ["sparse-d4-100000", "hub-100000"]},
    "G3": {"arms": ["PGK-F", "N4J-GDS"], "mixes": ["M1", "M2"], "cells": ["sparse-d4-100000", "hub-100000"]},
}


def load(cal: Path, arm: str, cell: str) -> Optional[Dict[str, Any]]:
    p = cal / f"ramp-{arm}-{cell}" / "summary.json"
    return json.loads(p.read_text()) if p.exists() else None


def summarize(cal: Path) -> Dict[str, Any]:
    out: Dict[str, Any] = {"rules": __doc__.split("Rules")[1].split("These are")[0].strip(), "groups": {}}
    for g, spec in GROUPS.items():
        cells: Dict[str, Any] = {}
        for cell in spec["cells"]:
            sat: Dict[str, Dict[str, Optional[float]]] = {}
            missing: List[str] = []
            for arm in spec["arms"]:
                r = load(cal, arm, cell)
                if r is None:
                    missing.append(arm)
                    continue
                sat[arm] = {m: (r["mixes"].get(m) or {}).get("saturation_rate") for m in spec["mixes"]}
                sat[arm]["R16"] = r.get("r16_throughput_ok_per_s")

            def low(m: str) -> Optional[float]:
                v = [s[m] for s in sat.values()]
                return None if missing or not v or any(x is None for x in v) else round(0.5 * min(v))

            rates: Dict[str, Optional[float]] = {}
            if "M1" in spec["mixes"]:
                rates["R_low_W1"] = low("M1")
                v = [s["M1"] for s in sat.values() if s.get("M1")]
                rates["R_high"] = round(0.8 * max(v)) if v and not missing and g != "G3" else None
            if "M2" in spec["mixes"]:
                rates["R_low_W2"] = low("M2")
            if "M3" in spec["mixes"]:
                rates["R_low_u"] = low("M3")
            cells[cell] = {"saturation": sat, "missing": missing, "rates": rates}
        out["groups"][g] = cells
    return out


def markdown(s: Dict[str, Any]) -> str:
    lines = []
    for g, cells in s["groups"].items():
        lines.append(f"### {g}\n")
        arms = GROUPS[g]["arms"]
        mixes = GROUPS[g]["mixes"]
        head = ["Cell"] + [f"{a} {m}" for a in arms for m in mixes] + list(next(iter(cells.values()))["rates"])
        lines.append("| " + " | ".join(head) + " |")
        lines.append("|" + " --- |" * len(head))
        for cell, c in cells.items():
            row = [cell]
            for a in arms:
                for m in mixes:
                    v = c["saturation"].get(a, {}).get(m)
                    row.append("missing" if a in c["missing"] else ("none" if v is None else f"{v:,.0f}"))
            row += ["—" if v is None else f"{v:,.0f}" for v in c["rates"].values()]
            lines.append("| " + " | ".join(row) + " |")
        lines.append("")
    return "\n".join(lines)


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--calibration", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--markdown", type=Path)
    a = p.parse_args()
    s = summarize(confined_directory(a.calibration, "CALIBRATION"))
    confined(a.out, "OUT").write_text(json.dumps(s, indent=2) + "\n")
    if a.markdown:
        confined(a.markdown, "MARKDOWN").write_text(markdown(s) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
