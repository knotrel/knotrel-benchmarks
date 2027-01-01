#!/usr/bin/env python3
"""Render the report of the 1.9.0 comparison (#181) from the analyzer's output.

    xcomp_v190_report.py render [--check]
    xcomp_v190_report.py timeouts --camp DIR

``render`` writes ``results/ext-connectivity-v1.9.0/report/REPORT.md`` and ``CELLS.md``. The text is
``REPORT.src.md``; every line that is exactly ``<!-- generated:NAME -->`` becomes table ``NAME``,
with the renderer of the 1.7.0 report (``xcomp_report.render``). The analysis is read from the
evidence folder next to the repository and refused when its SHA-256 is not the one recorded in
``ANALYSES.json``. ``--check`` fails when a rendered file differs from what the inputs give.

The comparison with 1.7.0 reads the classes published in that campaign's ``CELLS.md``, so it needs
nothing that is not in this repository. It compares classes, never values.

``timeouts`` writes ``IMPORT-TIMEOUTS.json``: the times of the load units whose first query got no
answer in time. The analyzer leaves such a unit out as a whole, although its load succeeded.

Time and space: O(cells) for the analysis and for the published cells of 1.7.0.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median
from typing import Any, Dict, Iterator, List, Optional, Sequence, Tuple

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))
import xcomp_report as xr  # noqa: E402
from cli_paths import confined_directory  # noqa: E402

RESULTS = SCRIPTS.parent / "results"
REPORT = RESULTS / "ext-connectivity-v1.9.0/report"
#: The published cells of the 1.7.0 comparison.
OLD_CELLS = RESULTS / "ext-connectivity-v1.7.0/report/CELLS.md"
#: Host folder the path in ``ANALYSES.json`` is relative to.
EVIDENCE = SCRIPTS.parent.parent / "evidence/ext-connectivity-v1.9.0"
#: The arm of Knotrel 1.8.0, compared with 1.9.0 in block V.
PREVIOUS = "K-CF-D-180"
#: Blocks that compare Knotrel with another system.
SYSTEM_BLOCKS = ("G1", "G1-R")
#: Metrics where a higher value is better; for every other one, lower is better.
HIGHER = ("throughput_", "update_ops")
#: What a class says about Knotrel 1.9.0, in the order of the tables.
OUTCOMES = ("Knotrel better", "level", "inconclusive", "other system better", "no class")

Pair = Tuple[Dict[str, Any], Dict[str, Any]]


def outcome(cls: str) -> str:
    """The :data:`OUTCOMES` entry of an analyzer class (classes are written from the other arm)."""
    if cls in xr.WORSE:
        return OUTCOMES[0]
    if cls in xr.LEVEL:
        return OUTCOMES[1]
    if cls == "INCONCLUSIVE":
        return OUTCOMES[2]
    return OUTCOMES[3] if cls in xr.BETTER else OUTCOMES[4]


def pairs(analyses, blocks: Sequence[str]) -> Iterator[Pair]:
    """The paired cells of ``blocks`` as ``(cell, pair)``."""
    for _, cell, pair, _ in xr.iter_pairs(analyses):
        if cell["block"] in blocks:
            yield cell, pair


def side(cell: Dict[str, Any], pair: Dict[str, Any]) -> Optional[str]:
    """Which arm the whole interval favours beyond the cell's margin: ``x`` (the other arm), ``y``
    (the reference), or None. Used only to describe cells the analyzer gave no class for lack of a
    round. A lower-is-better ratio counts from ``1/(1 + margin)`` down and from ``1 + margin`` up,
    as in the analyzer, which works on logarithms."""
    iv = pair.get("interval_pct")
    if iv is None or not cell.get("margin"):
        return None
    up = 1 + cell["margin"]
    low, high = (1 + v / 100 for v in iv)
    above, below = low > up, high < 1 / up
    if cell["metric"].startswith(HIGHER):
        above, below = below, above
    return "y" if above else "x" if below else None


def old_classes(text: str) -> Dict[Tuple[str, str], str]:
    """Class per ``(cell name, arm)`` of the 1.7.0 comparison's G1 and G1-R, from its ``CELLS.md``."""
    out: Dict[Tuple[str, str], str] = {}
    block = ""
    for line in text.splitlines():
        if line.startswith("## "):
            block = line[3:].split(",")[0]
        elif line.startswith("| ") and block in SYSTEM_BLOCKS and not line.startswith(("| Cell |", "| --- ")):
            f = [x.strip() for x in line.strip("| ").split(" | ")]
            out[(f[0], f[1])] = f[10]
    return out


# -- tables ---------------------------------------------------------------------------------
def t_against_170(analyses, old: Dict[Tuple[str, str], str]) -> str:
    """The cells in which another system was better than 1.7.0, by their outcome now."""
    c: Dict[Tuple[str, str], Counter] = defaultdict(Counter)
    for cell, pair in pairs(analyses, SYSTEM_BLOCKS):
        if old.get((xr.cell_name(cell), pair["x"])) in xr.BETTER:
            c[(cell["dataset"], pair["x"])][outcome(pair["class"])] += 1
    rows = [(d, arm, sum(v.values()), *(v[o] for o in OUTCOMES)) for (d, arm), v in sorted(c.items())]
    rows.append(("**all**", "", *(sum(r[i] for r in rows) for i in range(2, 3 + len(OUTCOMES)))))
    return xr.table(("Graph", "Other system", "Cells better than Knotrel 1.7.0", *(f"Now: {o}" for o in OUTCOMES)), rows)


def t_better(analyses, old: Dict[Tuple[str, str], str]) -> str:
    """Every cell in which another system is better than 1.9.0."""
    rows = []
    for cell, pair in pairs(analyses, SYSTEM_BLOCKS):
        if pair["class"] in xr.BETTER:
            rows.append((cell["dataset"], cell["stage"], cell["query_class"], cell["metric"], pair["x"], cell["unit"],
                         xr.arm_value(cell, pair["x"]), xr.arm_value(cell, pair["y"]), xr.pct(pair["change_pct"]),
                         xr.interval(pair["interval_pct"], xr.pct),
                         old.get((xr.cell_name(cell), pair["x"]), "not measured")))
    return xr.table(("Graph", "Stage", "Class of query", "Metric", "Better system", "Unit", "Its median [interval]",
                     "Knotrel median [interval]", "Change", "Interval", "Class in 1.7.0"), sorted(rows))


def missing_round(analyses) -> List[Pair]:
    """Cells without a class because a round is missing, and with an interval over the others."""
    return [(c, p) for c, p in pairs(analyses, SYSTEM_BLOCKS) if p["class"] == "INCOMPLETE" and p.get("interval_pct")]


def t_missing_round(analyses) -> str:
    """Those cells counted by what their interval shows, per graph and arm. Descriptive."""
    c: Dict[Tuple[str, str], Counter] = defaultdict(Counter)
    for cell, pair in missing_round(analyses):
        c[(cell["dataset"], pair["x"])][side(cell, pair)] += 1
    return xr.table(("Graph", "Other system", "Cells", "Whole interval favours Knotrel", "Favours the other system",
                     "Neither"),
                    [(d, x, sum(v.values()), v["y"], v["x"], v[None]) for (d, x), v in sorted(c.items())])


def t_missing_round_better(analyses) -> str:
    """The cells of :func:`missing_round` whose whole interval favours the other system."""
    return xr.table(("Graph", "Stage", "Class of query", "Metric", "Other system", "Its median", "Knotrel median",
                     "Change", "Interval", "Rounds"),
                    [(c["dataset"], c["stage"], c["query_class"], c["metric"], p["x"],
                      xr.num(c["arms"][p["x"]]["median"]), xr.num(c["arms"][p["y"]]["median"]),
                      xr.pct(p["change_pct"]), xr.interval(p["interval_pct"], xr.pct), xr.rounds_of(p))
                     for c, p in missing_round(analyses) if side(c, p) == "x"])


def t_statements(analyses) -> str:
    """The analyzer's statements, without the long lists of cells."""
    return xr.table(("Block", "Graphs", "Arm", "Reference", "Statement", "Cells", "Classes"),
                    [(s["block"], s["topology"], s["arm"], s["reference"], s["statement"], sum(s["classes"].values()),
                      ", ".join(f"{k} {v}" for k, v in sorted(s["classes"].items())))
                     for _, a in analyses for s in a["statements"]])


def t_versions(analyses) -> str:
    """Block V: cells per graph, by what the class says about 1.9.0."""
    c: Dict[str, Counter] = defaultdict(Counter)
    for cell, pair in pairs(analyses, ("V",)):
        c[cell["dataset"]][outcome(pair["class"])] += 1
    return xr.table(("Graph", "Cells", "1.9.0 better", "Level", "Inconclusive", "1.8.0 better", "No class"),
                    [(d, sum(v.values()), *(v[o] for o in OUTCOMES)) for d, v in sorted(c.items())])


def t_versions_values(analyses) -> str:
    """Block V medians of the main metrics, 1.8.0 beside 1.9.0."""
    want = {("latency_p50_us", "Q+s"): 0, ("latency_p95_us", "Q+s"): 1, ("latency_p50_us", "update"): 2,
            ("stack_cpu_s_per_ok", "-"): 3, ("stack_total_steady_bytes", "-"): 4}
    label = ("short query, median", "short query, 95th percentile", "update, median", "CPU per request", "steady memory")
    rows = []
    for cell, pair in pairs(analyses, ("V",)):
        k = (cell["metric"], cell["query_class"])
        if k in want:
            rows.append((cell["dataset"], cell["stage"], want[k], label[want[k]], cell["unit"],
                         xr.num(cell["arms"][PREVIOUS]["median"]), xr.num(cell["arms"][pair["y"]]["median"]),
                         xr.pct(pair.get("change_pct")), pair["class"]))
    return xr.table(("Graph", "Stage", "Measure", "Unit", "1.8.0", "1.9.0", "1.8.0 against 1.9.0", "Class"),
                    [r[:2] + r[3:] for r in sorted(rows)])


def t_versions_lower(analyses) -> str:
    """Block V cells whose whole interval is on the side of 1.8.0. All are within the margin,
    otherwise the analyzer would have classed them FASTER or SMALLER."""
    rows = []
    for cell, pair in pairs(analyses, ("V",)):
        iv = pair.get("interval_pct")
        if iv and (iv[0] > 0 if cell["metric"].startswith(HIGHER) else iv[1] < 0):
            rows.append((cell["dataset"], cell["stage"], cell["query_class"], cell["metric"],
                         xr.pct(pair["change_pct"]), xr.interval(iv, xr.pct), pair["class"]))
    return xr.table(("Graph", "Stage", "Class of query", "Metric", "1.8.0 against 1.9.0", "Interval", "Class"), sorted(rows))


def t_import(analyses, timeouts: Dict[str, Any]) -> str:
    """Block I with the units of ``IMPORT-TIMEOUTS.json``, as median and range."""
    def show(v: Sequence[float]) -> str:
        return f"{xr.num(median(v))} ({xr.num(min(v))}–{xr.num(max(v))})" if v else "-"
    rows = []
    for _, a in analyses:
        for r in a["import"]:
            rows.append((r["dataset"], r["system"], *("-" if r[k]["median"] is None else
                         f"{xr.num(r[k]['median'])} ({xr.num(r[k]['range'][0])}–{xr.num(r[k]['range'][1])})"
                         for k in ("ready_s", "first_query_s", "restart_to_ready_s"))))
    by: Dict[Tuple[str, str], List[Dict[str, Any]]] = defaultdict(list)
    for u in timeouts["units"]:
        by[(u["dataset"], u["system"])].append(u)
    for (d, s), us in by.items():
        rows.append((d, s, show([u["ready_s"] for u in us]),
                     f"no answer within {xr.num(min(u['first_query_latency_s'] for u in us))} s", "not measured"))
    return xr.table(("Graph", "System", "Ready after, s", "First answer, s", "Ready again after a restart, s"), sorted(rows))


def tables(analyses, old: Dict[Tuple[str, str], str], timeouts: Dict[str, Any]) -> Dict[str, str]:
    """Every table ``REPORT.src.md`` may name."""
    return {
        "windows": xr.t_windows(analyses), "summary": xr.t_summary(analyses), "ranges": xr.t_ranges(analyses),
        "mh-context": xr.t_mh_context(analyses), "exclusions": xr.t_exclusions(analyses),
        "correctness": xr.t_correctness(analyses), "statements": t_statements(analyses),
        "against-170": t_against_170(analyses, old), "better": t_better(analyses, old),
        "missing-round": t_missing_round(analyses), "missing-round-better": t_missing_round_better(analyses),
        "versions": t_versions(analyses), "versions-values": t_versions_values(analyses),
        "versions-lower": t_versions_lower(analyses), "import": t_import(analyses, timeouts),
    }


def cells(analyses) -> str:
    """Every paired cell, with the heading of this campaign."""
    body = xr.cells_document(analyses).split("\n## ", 1)[1]
    return ("# Every paired cell of the 1.9.0 comparison (generated)\n\nWritten by `scripts/xcomp_v190_report.py` from the "
            "analysis named in `ANALYSES.json`. Classes as the analyzer gave them, from the point of view of X.\n\n## "
            + body + "\n")


def collect_timeouts(camp: Path) -> Dict[str, Any]:
    """The load units whose first query timed out, from their ``import.json``."""
    units = []
    for path in sorted(camp.glob("windows/p-i-rep*/obs/*/import.json")):
        d = json.loads(path.read_text())
        if (d.get("first_query") or {}).get("outcome") == "timeout":
            units.append({"source": str(path.relative_to(camp)), "sha256": xr.sha256_file(path), "system": d["system"],
                          "dataset": d["dataset"], "load_s": d["load_s"], "index_s": d["index_s"],
                          "ready_s": d["ready_s"], "first_query_latency_s": d["first_query"]["latency_s"]})
    return {"units": units}


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Command line (module docstring)."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("render").add_argument("--check", action="store_true")
    commands.add_parser("timeouts").add_argument("--camp", required=True)
    args = parser.parse_args(argv)
    if args.command == "timeouts":
        record = collect_timeouts(confined_directory(args.camp, "--camp"))
        (REPORT / "IMPORT-TIMEOUTS.json").write_text(json.dumps(record, indent=1) + "\n")
        return 0
    analyses = xr.load_inputs(json.loads((REPORT / "ANALYSES.json").read_text()), EVIDENCE)
    named = tables(analyses, old_classes(OLD_CELLS.read_text()),
                   json.loads((REPORT / "IMPORT-TIMEOUTS.json").read_text()))
    stale = []
    for name, text in (("REPORT.md", xr.render((REPORT / "REPORT.src.md").read_text(), named)), ("CELLS.md", cells(analyses))):
        path = REPORT / name
        if args.check:
            if not path.exists() or path.read_text() != text:
                stale.append(name)
        else:
            path.write_text(text)
    if stale:
        print("out of date: " + ", ".join(stale), file=sys.stderr)
    return 1 if stale else 0


if __name__ == "__main__":
    sys.exit(main())
