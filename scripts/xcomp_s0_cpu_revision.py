#!/usr/bin/env python3
"""Recompute the CPU and disk-write figures of the S0 calibration with the corrected accounting.

S0's stage figures were computed by differencing the per-process counters of the first and last
samples of a stage, over the processes present in both. That loses every process that starts or
exits inside the stage (PostgreSQL backends replaced during a stage). The runner now sums
per-interval increments (``run_xcomp_window.counter_increase``). This script reruns
``run_xcomp_window.resources`` on the samples and stage windows that S0 already recorded, with no
new measurement, and writes, per step, the figures as published and as recomputed.

Usage: ``xcomp_s0_cpu_revision.py CALIBRATION_DIR OUT.json``. It reads, in every ``ramp-*`` directory and in ``dispatch/``, ``samples.jsonl``,
``ramp-*/steps.jsonl`` and each step's ``load/run.json`` and ``load/<stage>.summary.json``; it writes
nothing into the evidence. Both paths must lie under the allowed roots (``cli_paths``; set
``LIFECYCLE_QUALIFICATION_ROOTS`` to the evidence root when running from a worktree). A step whose inputs are missing is listed as ``not_recomputable`` with
the reason. Time O(steps × samples × processes).
"""

import json
import sys
from pathlib import Path
from typing import Any, Dict, List

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_xcomp_window as rw  # noqa: E402
from cli_paths import confined, confined_directory  # noqa: E402

FIELDS = ("stack_cores_mean", "load_cores_mean", "stack_disk_written_bytes")


def ramp_rows(ramp: Path) -> List[Dict[str, Any]]:
    """One row per step of one ramp directory: published and recomputed figures."""
    samples = [json.loads(ln) for ln in open(ramp / "samples.jsonl") if ln.strip()]
    samples.sort(key=lambda s: s["t"])
    rows = []
    for ln in open(ramp / "steps.jsonl"):
        if not ln.strip():
            continue
        step = json.loads(ln)
        stage = step["stage"]
        row: Dict[str, Any] = {"ramp": ramp.name, "step": step["step"], "arm": step["arm"],
                               "dataset": step["dataset"], "stage": stage["name"], "mode": stage["mode"],
                               "holds": step.get("holds")}
        old = step.get("resources_stage") or {}
        sdir = ramp / f"step-{step['step']:03d}-{stage['name']}" / "load"
        run, summ = sdir / "run.json", sdir / f"{stage['name']}.summary.json"
        if not (run.exists() and summ.exists() and old):
            row["not_recomputable"] = "missing step files (failed step)"
            rows.append(row)
            continue
        epoch = json.loads(run.read_text())["result"]["epoch_unix_ns"]
        windows = rw.stage_intervals(sdir, epoch, [stage["name"]])
        res = rw.resources(samples, windows, rw.ARMS[step["arm"]][0] in ("pg", "pgk"), {}, [])
        new = res["stages"].get(stage["name"], {})
        if new.get("insufficient_samples"):
            row["not_recomputable"] = "fewer than two samples in the stage window"
            rows.append(row)
            continue
        for f in FIELDS:
            row[f] = {"published": old.get(f), "recomputed": new.get(f)}
        rows.append(row)
    return rows


def main() -> None:
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    cal = confined_directory(sys.argv[1], "CALIBRATION_DIR")
    out = confined(sys.argv[2], "OUT")
    dirs = sorted(cal.glob("ramp-*")) + [cal / "dispatch"]
    rows = [r for d in dirs if (d / "steps.jsonl").exists() for r in ramp_rows(d)]
    changed = [r for r in rows if "stack_cores_mean" in r and r["stack_cores_mean"]["published"] is not None
               and abs(r["stack_cores_mean"]["recomputed"] - r["stack_cores_mean"]["published"])
               > max(0.05, 0.05 * r["stack_cores_mean"]["published"])]
    doc = {"method": "run_xcomp_window.resources with counter_increase (per-interval increments), on the "
                     "samples and stage windows recorded in S0; no new measurement",
           "change_threshold": "stack cores differ by more than max(0.05, 5 %)",
           "steps": len(rows), "not_recomputable": sum("not_recomputable" in r for r in rows),
           "steps_changed": len(changed),
           "changed_by_arm": {a: sum(r["arm"] == a for r in changed) for a in sorted({r["arm"] for r in rows})},
           "rows": rows}
    out.write_text(json.dumps(doc, indent=1) + "\n")
    print(json.dumps({k: doc[k] for k in ("steps", "not_recomputable", "steps_changed", "changed_by_arm")}))


if __name__ == "__main__":
    main()
