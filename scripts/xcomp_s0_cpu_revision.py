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
#: A step is unreliable when the CPU that cannot be recovered could change its stack cores by more
#: than this share (or 0.05 cores, whichever is larger): see ``missed_cpu_bound``.
UNRELIABLE_SHARE = 0.05


def missed_cpu_bound(samples: List[Dict[str, Any]], t0: float, t1: float) -> Dict[str, Any]:
    """Upper bound of the stack CPU the samples cannot recover in the window ``[t0, t1]``: a stack
    process that is in one sample and absent from the next exited in between, and its CPU after its
    last sample is lost. A PostgreSQL backend is single-threaded, so it used at most one core for at
    most one sampling interval: the bound is exits × interval CPU seconds. Multi-threaded stack
    processes (Knotrel, Neo4j, the feeder) do not exit inside a stage. O(samples × processes)."""
    inside = [s for s in samples if t0 <= s["t"] <= t1]
    exits, bound = 0, 0.0
    for a, b in zip(inside, inside[1:]):
        gone = [p for p, v in a["procs"].items() if v["role"] != "load" and p not in b["procs"]]
        exits += len(gone)
        bound += len(gone) * (b["t"] - a["t"])
    return {"exits": exits, "missed_cpu_upper_s": bound}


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
        (t0, t1), = windows.values()
        miss = missed_cpu_bound(samples, t0, t1)
        dt = max(t1 - t0, 1e-9)
        cores = new.get("stack_cores_mean") or 0.0
        row.update(miss)
        row["unreliable"] = miss["missed_cpu_upper_s"] / dt > max(0.05, UNRELIABLE_SHARE * cores)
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
           "unreliable_rule": "the CPU lost by processes that exit inside the stage (at most one core for "
                              "one sampling interval each) could change the stack cores by more than "
                              "max(0.05 cores, 5 %)",
           "steps_unreliable": sum(bool(r.get("unreliable")) for r in rows),
           "not_recomputed": "superseded-* calibration directories: superseded for other reasons and not "
                             "used by the report; their CPU figures are unreliable and are not recomputed",
           "changed_by_arm": {a: sum(r["arm"] == a for r in changed) for a in sorted({r["arm"] for r in rows})},
           "rows": rows}
    out.write_text(json.dumps(doc, indent=1) + "\n")
    print(json.dumps({k: doc[k] for k in ("steps", "not_recomputable", "steps_changed", "changed_by_arm",
                                          "steps_unreliable")}))


if __name__ == "__main__":
    main()
