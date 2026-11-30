#!/usr/bin/env python3
"""CF5 analyzer (knotrel ``docs/releases/v1.1.0-cf5-qualification-plan.md``, sections 6-8, 12).

    analyze_cf5.py --matrix M --run DIR [--run DIR2] [--out analysis.json]

Run once, after collection (and after the second session, passed as a second ``--run``;
its cells replace only INCOMPLETE and NOT_RUN cells of the first, never combining pairs).
Refuses preparatory runs and runs whose recorded matrix hash differs from ``--matrix``.

- Paired cells: per metric, the 24 log ratios ``ln(cf / ref)`` (``ln(ref / cf)`` for
  higher-is-better metrics), interval ``[r(7), r(18)]`` (coverage 97.73 %).
  ``two_sided``: FASTER / SLOWER / EQUIVALENT / INCONCLUSIVE; ``regression`` (V2):
  PASS / REGRESSION / INCONCLUSIVE, never merged. A cell with its own ``pairs`` (v1.3.0 N2
  and N3) uses its ``interval_order_statistics`` and also publishes, per metric, the
  difference of the arm medians (``median_difference``, ``cf - ref`` in the metric's unit). A
  metric marked ``descriptive`` (v1.3.0 N3 ``server_rss_kib``) publishes medians, the
  difference and the interval with class DESCRIPTIVE, never a verdict.
- Measurement limit (section 6.1), time metrics (margin kind ``time`` or ``tail``): each
  carries ``measurement.limit_ns`` E (matrix, from the instrument calibration).
  E is a calibrated estimate, not a guaranteed bound. TIMER_LIMITED (no class, values
  kept) when an arm's median is at most 2E, or when the class computed on
  ``[lo - delta, hi + delta]``, ``delta = ln(1 + E/(cf - E)) + ln(1 + E/(ref - E))``,
  differs from the class on ``[lo, hi]`` (``class_without_limit`` is then published,
  never counted). So no class, PASS and EQUIVALENT included, stands if a shift within the
  limit would change it. Effects outside E are listed per metric in ``not_in_limit``.
  Applies only to the paired cells of this analyzer (K1, K2, K2x, K3, L1, L3, S1, V2, V3);
  V1, L2 and S3 keep their own protocols (section 6.1).
- Deterministic cells: ``q = cf / ref``: SMALLER / LARGER / SIMILAR; UNDEFINED (no class)
  when the reference value is not positive.
- INCOMPLETE cells are published with their pairs' medians and no class; session-1
  partial pairs of a cell completed in session 2 are kept, labelled, and not combined.
- Family statements (section 12), per family and reference engine, from the matrix's
  ``family`` and ``role``: P = the first-metric class (or state) of each primary cell,
  A = every metric class (or state) of every cell. In order: mixed results, insufficient
  evidence, prefer cluster-forest, prefer the reference, no difference beyond the margins,
  isolated differences. Named cells: those against a preference; for mixed results, every
  cell with a favourable or unfavourable class; for insufficient evidence, every cell
  without evidence. No statement is produced when a session failed the correctness gate.
- Refused: a NONCONFORMING session (interrupted or runner error, section 9); a second run
  that is not the session 2 resumed from the first run.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import statistics
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cli_paths import confined, confined_directory  # noqa: E402

LOWER, UPPER = 7, 18  # one-based order statistics at n = 24
N = 24
#: Shown next to the delegated results in the CF5 report (plan sections 6.1 and 14, item 9).
PROTOCOL_NOTES = {
    "V1": "V1 follows the frozen v1.0.0 experiment A protocol (rule set v0.4.0, REPORT_ONLY "
          "link/cut p99 of the core cells). Its PASS is a PASS under that protocol: the "
          "section 6.1 TIMER_LIMITED rule is not applied, and it is no general guarantee on "
          "measurement error.",
    "S3": "S3 follows the feeder protocol: absolute Q1-Q4 thresholds and Q5-style ratios of "
          "medians over 3 observations per side. No interval, no TIMER_LIMITED class; the "
          "section 6.1 rule does not apply.",
    "L2": "L2 runs only the C rules (sustained resources), which contain no time metric.",
}
#: Shown with every CF5 report (plan section 6.1).
REPORT_NOTES = (
    "The measurement limit E is a calibration estimate (one host, one day; only the tick term "
    "is guaranteed), not a mathematical upper bound. A class that stands was not changed by "
    "the calibrated limit; it is not immune to every measurement error.",
    "Per-operation timing (K1, V2, V3 workload_wall_ns; L3 churn) also removes overlap "
    "between consecutive operations; the effect depends on the operation and is not "
    "quantified (listed per metric in not_in_limit).",
    "Preemption, interrupts, frequency changes and client scheduling or wake-up delays are "
    "not bounded by E; they act on both arms and enter the pair dispersion.",
)
#: Section 6.1: effects the calibrated limit does not include, published with each metric.
NOT_IN_LIMIT = {
    "instrumented_aggregate": ("per-operation timing: loss of overlap between consecutive "
                               "operations (operation-dependent, not quantified)",),
    "per_op_sum": ("per-operation timing: loss of overlap between consecutive operations "
                   "(operation-dependent, not quantified)",),
    "http_percentile": ("client thread scheduling and wake-up delays inside the request "
                        "interval (part of the measured latency of both arms)",),
    "percentile": ("thread scheduling inside the operation interval (part of the measured "
                   "latency of both arms)",),
}
NOT_IN_LIMIT_ALWAYS = ("preemption and interrupts inside an interval (random, both arms; "
                       "in the pair dispersion, not bounded)",
                       "clock-read and harness-gap constants are calibrated maxima, "
                       "not guaranteed bounds")
FAVOURABLE = {"FASTER", "SMALLER"}
UNFAVOURABLE = {"SLOWER", "LARGER"}
NEUTRAL = {"EQUIVALENT", "SIMILAR"}
NO_EVIDENCE = {"INCONCLUSIVE", "INCOMPLETE", "NOT_RUN", "TIMER_LIMITED", "FAILED", "UNDEFINED"}
TIME_KINDS = {"time", "tail"}


def interval(ratios: List[float], cell: Optional[Dict[str, Any]] = None
             ) -> Optional[List[float]]:
    """The order-statistic interval: [7, 18] of 24 pairs, or a cell's own ``pairs`` and
    ``interval_order_statistics`` (v1.3.0, N2 and N3)."""
    n, lower, upper = N, LOWER, UPPER
    if cell is not None and "pairs" in cell:
        n = cell["pairs"]
        lower, upper = cell["interval_order_statistics"]
    if len(ratios) != n:
        return None
    ordered = sorted(ratios)
    return [ordered[lower - 1], ordered[upper - 1]]


def two_sided(lo: float, hi: float, margin: float) -> str:
    if hi < math.log(1 - margin):
        return "FASTER"
    if lo > math.log(1 + margin):
        return "SLOWER"
    if math.log(1 - margin) <= lo and hi <= math.log(1 + margin):
        return "EQUIVALENT"
    return "INCONCLUSIVE"


def regression(lo: float, hi: float, margin: float) -> str:
    if hi <= math.log(1 + margin):
        return "PASS"
    if lo > math.log(1 + margin):
        return "REGRESSION"
    return "INCONCLUSIVE"


def deterministic(cf: float, ref: float, margin: float) -> str:
    if ref <= 0:
        return "UNDEFINED"
    q = cf / ref
    if q <= 1 - margin:
        return "SMALLER"
    if q >= 1 + margin:
        return "LARGER"
    return "SIMILAR"


def log_ratio(cf: float, ref: float, direction: str) -> float:
    return math.log(ref / cf) if direction == "higher_is_better" else math.log(cf / ref)


def medians(cell: Dict[str, Any], pairs: List[Dict[str, Any]]) -> Dict[str, Any]:
    out = {m["name"]: {"cf_median": statistics.median(p["cf"]["metrics"][m["name"]]
                                                      for p in pairs),
                       "ref_median": statistics.median(p["ref"]["metrics"][m["name"]]
                                                       for p in pairs), "n": len(pairs)}
           for m in cell["metrics"]} if pairs else {}
    if "pairs" in cell:
        # v1.3.0 N2 and N3: the absolute difference next to the absolute values.
        for result in out.values():
            result["median_difference"] = result["cf_median"] - result["ref_median"]
    return out


def classify_paired(cell: Dict[str, Any], pairs: List[Dict[str, Any]]) -> Dict[str, Any]:
    out = medians(cell, pairs)
    for metric in cell["metrics"]:
        name = metric["name"]
        result = out[name]
        delta = 0.0
        if metric.get("margin_kind") in TIME_KINDS:
            spec = metric.get("measurement")
            if spec is None:
                raise SystemExit(f"{cell.get('id')} {name}: time metric without a measurement "
                                 "limit (plan section 6.1)")
            limit = spec["limit_ns"]
            result["measurement_limit_ns"] = limit
            result["measurement_category"] = spec["category"]
            # Reported separately, never folded into the limit (section 6.1).
            result["not_in_limit"] = list(NOT_IN_LIMIT.get(spec["category"], ())) + \
                list(NOT_IN_LIMIT_ALWAYS)
            low = min(result["cf_median"], result["ref_median"])
            if low <= 2 * limit:
                result["class"] = "TIMER_LIMITED"
                result["timer_limited_reason"] = "a median is at most twice the measurement limit"
                continue
            delta = limit_log(limit, result["cf_median"], result["ref_median"])
            result["limit_log"] = delta
        ratios = [log_ratio(p["cf"]["metrics"][name], p["ref"]["metrics"][name],
                            metric["direction"]) for p in pairs]
        bounds = interval(ratios, cell)
        if bounds is None:
            result["class"] = "INCOMPLETE"
            continue
        result["interval_log"] = bounds
        result["median_log"] = statistics.median(ratios)
        if metric.get("descriptive"):
            # v1.3.0 N3 RSS: medians, difference and interval, no class (plan section 4.3).
            result["class"] = "DESCRIPTIVE"
            continue
        rule = regression if cell["rule"] == "regression" else two_sided
        margin = metric["margin"]
        cls = rule(bounds[0], bounds[1], margin)
        if delta > 0 and rule(bounds[0] - delta, bounds[1] + delta, margin) != cls:
            result["class"] = "TIMER_LIMITED"
            result["class_without_limit"] = cls
            result["timer_limited_reason"] = "the class changes within the measurement limit"
            continue
        result["class"] = cls
    return out


def classify_absolute(cell: Dict[str, Any], lines: List[Dict[str, Any]],
                      complete: bool) -> Dict[str, Any]:
    """Absolute criteria on one arm (v1.2.0 attempt 3, M1): ``{"name", "path", "max", "arm"}``.
    Every recorded observation of that arm counts, warmup pairs included. One value above
    ``max`` is a FAIL, whatever the cell's state; otherwise PASS when the cell is COMPLETE and
    INCOMPLETE before. Never a gate: the campaign continues."""
    out: Dict[str, Any] = {}
    for rule in cell.get("absolute", []):
        values = [dig(l[rule["arm"]]["object"], rule["path"]) for l in lines
                  if rule["arm"] in l and "object" in l[rule["arm"]]]
        over = [v for v in values if v > rule["max"]]
        if over:
            cls = "FAIL"
        else:
            cls = "PASS" if complete and values else "INCOMPLETE"
        out[rule["name"]] = {"arm": rule["arm"], "path": rule["path"], "max": rule["max"],
                             "observations": len(values),
                             "worst": max(values) if values else None,
                             "median": statistics.median(values) if values else None,
                             "over_max": len(over), "class": cls}
    return out


def dig(value: Any, path: str) -> Any:
    for part in path.split("."):
        value = value[int(part)] if isinstance(value, list) else value[part]
    return value


def limit_log(limit: float, cf: float, ref: float) -> float:
    """Section 6.1: the largest shift of ``ln(cf / ref)`` that an additive error of at most
    ``limit`` ns on each arm can cause (medians above twice the limit)."""
    return math.log(1 + limit / (cf - limit)) + math.log(1 + limit / (ref - limit))


def family_statement(primary: List[str], every: List[str]) -> str:
    """Section 12. ``primary``: first-metric class (or state) of each primary cell;
    ``every``: every metric class (or state) of every cell of the family."""
    favourable = any(c in FAVOURABLE for c in every)
    unfavourable = any(c in UNFAVOURABLE for c in every)
    if favourable and unfavourable:
        return "mixed results"
    if any(c in NO_EVIDENCE for c in every):
        return "insufficient evidence"
    if not primary:
        return "insufficient evidence"
    if favourable and all(c in FAVOURABLE | NEUTRAL for c in primary) and \
            2 * sum(c in FAVOURABLE for c in primary) >= len(primary):
        return "prefer cluster-forest"
    if unfavourable and all(c in UNFAVOURABLE | NEUTRAL for c in primary) and \
            2 * sum(c in UNFAVOURABLE for c in primary) >= len(primary):
        return "prefer reference"
    if all(c in NEUTRAL for c in every):
        return "no difference beyond the margins"
    return "isolated differences"


def load_run(run: Path, matrix_sha: Optional[str] = None) -> Dict[str, Any]:
    status = json.loads((run / "status.json").read_text())
    record = json.loads((run / "record.json").read_text())
    if status.get("preparatory") or record.get("preparatory"):
        raise SystemExit(f"{run} is a preparatory run; it is never classified")
    if matrix_sha and record.get("matrix_sha256") != matrix_sha:
        raise SystemExit(f"{run} was collected with another matrix")
    if status.get("campaign") == "nonconforming":
        raise SystemExit(f"{run} is NONCONFORMING ({status.get('end_cause')}): no classes")
    raw = [json.loads(line) for line in (run / "raw.jsonl").read_text().splitlines() if line]
    return {"status": status, "record": record, "raw": raw, "path": run.resolve()}


def check_sessions(runs: List[Dict[str, Any]]) -> None:
    """The first run is a session 1; a second run is the session 2 resumed from it."""
    if runs[0]["record"].get("session") != 1:
        raise SystemExit("the first --run must be a session 1")
    if len(runs) == 2:
        second = runs[1]["record"]
        resumed = second.get("resume_from")
        if second.get("session") != 2 or not resumed or \
                Path(resumed).resolve() != runs[0]["path"]:
            raise SystemExit("the second --run must be the session 2 resumed from the first")


def analyze(matrix: Dict[str, Any], runs: List[Dict[str, Any]]) -> Dict[str, Any]:
    states: Dict[str, Dict[str, Any]] = {}
    lines_by_cell: Dict[str, List[Dict[str, Any]]] = {}
    partial_session1: Dict[str, List[Dict[str, Any]]] = {}
    for index, run in enumerate(runs):
        for cell_id, state in run["status"]["cells"].items():
            if index > 0 and states.get(cell_id, {}).get("state") not in ("INCOMPLETE",
                                                                          "NOT_RUN"):
                continue
            if index > 0 and cell_id in lines_by_cell:
                partial_session1[cell_id] = lines_by_cell.pop(cell_id)
            states[cell_id] = state
            lines_by_cell[cell_id] = [l for l in run["raw"] if l.get("cell") == cell_id
                                      and "failed_observation" not in l]
    failed = any(r["status"]["campaign"] == "failed" for r in runs)
    cells_out: Dict[str, Dict[str, Any]] = {}
    for cell in matrix["cells"]:
        state = states.get(cell["id"], {"state": "NOT_RUN"})
        entry: Dict[str, Any] = {"block": cell["block"], "family": cell.get("family"),
                                 "role": cell.get("role"), "reference": cell.get("reference"),
                                 "state": state["state"]}
        lines = lines_by_cell.get(cell["id"], [])
        if cell["kind"] == "paired":
            measured = [l for l in lines if not l.get("warmup")]
            if state["state"] == "COMPLETE":
                entry["metrics"] = classify_paired(cell, measured)
            elif measured:
                entry["incomplete_medians"] = medians(cell, measured)
            if cell.get("absolute"):
                entry["absolute"] = classify_absolute(cell, lines,
                                                      state["state"] == "COMPLETE")
            if cell["id"] in partial_session1:
                old = [l for l in partial_session1[cell["id"]] if not l.get("warmup")]
                entry["session_1_partial"] = {"label": "INCOMPLETE-session-1",
                                              "medians": medians(cell, old)}
        elif cell["kind"] == "deterministic" and state["state"] == "COMPLETE":
            arms = {l["arm"]: l["metrics"] for l in lines}
            entry["metrics"] = {m["name"]: {"cf": arms["cf"][m["name"]],
                                            "ref": arms["ref"][m["name"]],
                                            "class": deterministic(arms["cf"][m["name"]],
                                                                   arms["ref"][m["name"]],
                                                                   m["margin"])}
                                for m in cell["metrics"]}
        if cell["id"] in PROTOCOL_NOTES:
            entry["protocol_note"] = PROTOCOL_NOTES[cell["id"]]
        cells_out[cell["id"]] = entry
    statements: Dict[str, Dict[str, Any]] = {}
    if failed:
        statements = {"not_produced": "a session failed the correctness gate"}
    else:
        groups: Dict[tuple, List[tuple]] = {}
        for cell_id, entry in cells_out.items():
            if entry["family"] is None:
                continue
            groups.setdefault((entry["family"], entry["reference"]), []).append((cell_id, entry))
        for (family, reference), members in groups.items():
            primary, every, directions = [], [], {}
            for cell_id, entry in members:
                if "metrics" in entry:
                    classes = [m["class"] for m in entry["metrics"].values()]
                else:
                    classes = [entry["state"]]
                every.extend(classes)
                if entry["role"] == "primary":
                    primary.append(classes[0])
                directions[cell_id] = classes
            statement = family_statement(primary, every)
            named_classes = {"prefer reference": FAVOURABLE,
                             "prefer cluster-forest": UNFAVOURABLE,
                             "mixed results": FAVOURABLE | UNFAVOURABLE,
                             "isolated differences": FAVOURABLE | UNFAVOURABLE,
                             "insufficient evidence": NO_EVIDENCE}.get(statement, set())
            named = sorted(cid for cid, classes in directions.items()
                           if any(c in named_classes for c in classes))
            statements.setdefault(family, {})[reference] = {"statement": statement,
                                                            "named_cells": named}
    return {"schema": "cf5-analysis-2", "campaign_failed": failed, "cells": cells_out,
            "family_statements": statements, "report_notes": list(REPORT_NOTES)}


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--matrix", type=Path, required=True)
    parser.add_argument("--run", type=Path, action="append", required=True)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args(argv)
    if len(args.run) > 2:
        parser.error("at most two sessions")
    # Command-line paths must lie inside the allowed roots (cli_paths, as every analyzer).
    args.matrix = confined(args.matrix, "--matrix")
    args.run = [confined_directory(r, "--run") for r in args.run]
    if args.out:
        # As analyze_v100q_a.py: a confined, new file in an existing directory, never
        # overwritten (published analyses are evidence).
        args.out = confined(args.out, "--out")
        if args.out.exists():
            parser.error(f"{args.out} already exists")
        if not args.out.parent.is_dir():
            parser.error(f"{args.out.parent} is not a directory")
    text = args.matrix.read_bytes()
    sha = hashlib.sha256(text).hexdigest()
    runs = [load_run(r, sha) for r in args.run]
    check_sessions(runs)
    result = analyze(json.loads(text), runs)
    out = json.dumps(result, indent=1, sort_keys=True)
    if args.out:
        with args.out.open("x") as handle:
            handle.write(out + "\n")
    else:
        print(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
