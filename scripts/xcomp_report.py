#!/usr/bin/env python3
"""Render the #15 comparison report's tables from the frozen analyzer's outputs.

The report (``results/ext-connectivity-v1.7.0/report/``) has a hand-written source,
``REPORT.src.md``. Every number in it comes from this generator: each line that is exactly
``<!-- generated:NAME -->`` is replaced by the table ``NAME``, built from the ``analysis.json``
files of the formal sessions. Nothing is copied by hand, and ``--check`` fails when a rendered
file differs from what the inputs give.

Inputs (``ANALYSES.json``): one entry per session, ``{"session", "path", "sha256"}``. ``path`` is
relative to ``--root``, the host's formal evidence directory. The generator refuses an input whose
SHA-256 differs from the recorded one, so a rendered report always names the exact analyses behind
it. The analyses stay off this repository (the evidence-retention rule); their checksums are here.

Rules this file implements (PLAN 12, REPORT_TEMPLATE):
- every class the analyzer emitted is shown as emitted; nothing is merged or converted;
- windows the analyzer marks SUPERSEDED (addendum A4) are counted apart and never enter the
  section-6 lists;
- section 6 lists every cell where a PostgreSQL or Neo4j arm is FASTER or SMALLER than its
  group's Knotrel arm, and every EQUIVALENT or SIMILAR one. A cell gets a mechanism only from a
  rule of ``MECHANISMS.json`` that cites evidence; otherwise it is **unexplained**;
- block I is descriptive: median and range of 3 repetitions, no interval, next to the scope of
  each system's timed step.

Time and space: one pass over every cell of every input, O(cells), and the rendered text.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, Iterable, Iterator, List, Optional, Sequence, Tuple

#: Schema of ``ANALYSES.json``.
INPUTS_SCHEMA = "xcomp-report-inputs-1"
#: Schema of ``MECHANISMS.json``.
MECHANISMS_SCHEMA = "xcomp-report-mechanisms-1"
#: Analyzer schema the generator reads.
ANALYSIS_SCHEMA = "xcomp-analysis-2"
#: Marker prefix of a generated table in the report source.
MARKER = "<!-- generated:"
#: Knotrel arms (the group references and the internal control). Section 6 is about the others.
KNOTREL_ARMS = frozenset({"K-CF-D", "K-BFS-D", "K-CF-M", "PGK-F"})
#: Classes that put a PostgreSQL or Neo4j arm ahead of Knotrel (REPORT_TEMPLATE section 6).
BETTER = ("FASTER", "SMALLER")
#: Classes listed beside them: a dedicated service with no benefit is a finding too.
LEVEL = ("EQUIVALENT", "SIMILAR")
#: The closed set of statements (PLAN 12.3). ``prefer <arm>`` is counted with ``prefer``.
STATEMENTS = ("prefer <arm>", "prefer reference", "mixed results", "insufficient evidence",
              "no difference beyond the margins", "isolated differences")
#: Block I: what each system's timed step covers (run_xcomp_window.py, import_unit). A table row
#: of an unknown system is an error, so this list cannot silently fall behind the matrix.
IMPORT_SCOPE: Dict[str, Dict[str, str]] = {
    "PG-L": {
        "start": "new cluster, server started, empty database (untimed)",
        "load": "schema, then COPY of nodes and edges from CSV (logged tables)",
        "index": "constraints, then VACUUM (ANALYZE)",
        "ready": "load + index + creating the P2 function",
        "restart": "server start on the loaded data directory",
    },
    "PG-U": {
        "start": "new cluster, server started, empty database (untimed)",
        "load": "schema, then COPY of nodes and edges from CSV (unlogged tables)",
        "index": "constraints, then VACUUM (ANALYZE)",
        "ready": "load + index + creating the P2 function",
        "restart": "server start on the loaded data directory",
    },
    "N4J": {
        "start": "empty Neo4j home (untimed)",
        "load": "offline neo4j-admin import from CSV",
        "index": "constraint creation",
        "ready": "import + server start + first client round trip + constraint",
        "restart": "JVM and server start on the imported store",
    },
    "K-D": {
        "start": "Knotrel started, empty, durable (untimed)",
        "load": "HTTP /v1/batch requests of 1,024 operations, durable writes",
        "index": "none",
        "ready": "= load",
        "restart": "recovery from the durable data",
    },
    "K-M": {
        "start": "Knotrel started, empty, memory only (untimed)",
        "load": "HTTP /v1/batch requests of 1,024 operations, memory only",
        "index": "none",
        "ready": "= load",
        "restart": "process start only; the graph is not kept (0 edges after restart, by design), "
                   "so this time is not comparable",
    },
    "PGK-F": {
        "start": "PostgreSQL ALREADY LOADED (pristine copy) and started, Knotrel started empty "
                 "(untimed)",
        "load": "only the feeder: replication slot, snapshot read, serialization, one "
                "POST /v1/feeder/import, barrier, until Knotrel reports sync_status ready",
        "index": "none",
        "ready": "= load",
        "restart": "PostgreSQL start + Knotrel start + a full feeder bootstrap again",
    },
    "N4J-GDS": {
        "start": "Neo4j store ALREADY IMPORTED (pristine copy) and server started (untimed)",
        "load": "only the GDS projection, from the load tool's start to its first stage",
        "index": "none",
        "ready": "= load",
        "restart": "Neo4j restart + the projection again",
    },
}


# -- inputs ---------------------------------------------------------------------------------
def sha256_file(path: Path) -> str:
    """SHA-256 of a file, read in 1 MiB blocks."""
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def load_inputs(spec: Dict[str, Any], root: Path) -> List[Tuple[str, Dict[str, Any]]]:
    """The analyses named by ``spec`` (``ANALYSES.json``), in its order, as ``(session, analysis)``.
    Refuses a wrong schema, a path that leaves ``root``, a checksum mismatch or an analysis of
    another analyzer schema."""
    if spec.get("schema") != INPUTS_SCHEMA:
        raise ValueError(f"inputs: schema is {spec.get('schema')!r}, expected {INPUTS_SCHEMA!r}")
    out = []
    for entry in spec["analyses"]:
        rel = entry["path"]
        if rel.startswith("/") or ".." in rel.split("/"):
            raise ValueError(f"inputs: {rel} leaves the evidence root")
        path = root / rel
        got = sha256_file(path)
        if got != entry["sha256"]:
            raise ValueError(f"inputs: {rel} has SHA-256 {got}, recorded {entry['sha256']}")
        analysis = json.loads(path.read_text())
        if analysis.get("schema") != ANALYSIS_SCHEMA:
            raise ValueError(f"inputs: {rel} has schema {analysis.get('schema')!r}")
        out.append((entry["session"], analysis))
    return out


def superseded_windows(analyses: Sequence[Tuple[str, Dict[str, Any]]]) -> frozenset:
    """Windows the analyzer reports as SUPERSEDED (addendum A4)."""
    return frozenset(w["window"] for _, a in analyses for w in a["windows"] if "SUPERSEDED" in w.get("use", ""))


def pair_windows(pair: Dict[str, Any]) -> frozenset:
    """Windows the rounds of a paired comparison come from."""
    return frozenset(r["window"] for r in pair.get("rounds", []))


def iter_pairs(analyses: Sequence[Tuple[str, Dict[str, Any]]]) -> Iterator[Tuple[str, Dict[str, Any], Dict[str, Any], bool]]:
    """Every paired comparison as ``(session, cell, pair, superseded)``, in input order."""
    gone = superseded_windows(analyses)
    for session, a in analyses:
        for cell in a["cells"]:
            for pair in cell["pairs"]:
                yield session, cell, pair, bool(pair_windows(pair) & gone)


# -- formatting -----------------------------------------------------------------------------
def num(x: Optional[float]) -> str:
    """A value with 3 significant digits, ``-`` when missing."""
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "-"
    if x == 0:
        return "0"
    return f"{x:.3g}"


def pct(x: Optional[float]) -> str:
    """A signed percentage with 3 significant digits."""
    if x is None:
        return "-"
    return ("+" if x > 0 else "") + f"{x:.3g} %"


def interval(lo_hi: Optional[Sequence[float]], fmt=num) -> str:
    """``[lo, hi]`` or ``-``."""
    if not lo_hi:
        return "-"
    return f"[{fmt(lo_hi[0])}, {fmt(lo_hi[1])}]"


def table(header: Sequence[str], rows: Iterable[Sequence[Any]]) -> str:
    """A Markdown table; an empty one says so instead of printing a header alone."""
    rows = [list(map(lambda v: str(v).replace("|", "\\|"), r)) for r in rows]
    if not rows:
        return "_None._"
    lines = ["| " + " | ".join(header) + " |", "| " + " | ".join("---" for _ in header) + " |"]
    lines += ["| " + " | ".join(r) + " |" for r in rows]
    return "\n".join(lines)


def rounds_of(pair: Dict[str, Any]) -> str:
    """``n/planned`` of a pair, ``-`` for what the analyzer did not give."""
    return f"{pair.get('n', '-')}/{pair.get('planned', '-')}"


def coverage_of(pair: Dict[str, Any]) -> str:
    """The interval's coverage as a percentage, ``-`` when the pair has no interval."""
    c = pair.get("coverage")
    return "-" if c is None else f"{c * 100:.1f} %"


def cell_name(cell: Dict[str, Any]) -> str:
    """``dataset stage class metric`` of a cell."""
    return f"{cell['dataset']} {cell['stage']} {cell['query_class']} {cell['metric']}"


def arm_value(cell: Dict[str, Any], arm: str) -> str:
    """An arm's median with its interval (or range) in a cell."""
    a = cell["arms"].get(arm) or {}
    iv = a.get("interval") or a.get("range")
    return f"{num(a.get('median'))} {interval(iv)}"


# -- tables ---------------------------------------------------------------------------------
def t_windows(analyses) -> str:
    """Every window of every input: block, dataset, status, use and observations."""
    rows = [(s, w["window"], w["block"], w["dataset"], w["status"], "yes" if w["formal"] else "no",
             w["use"], w["observations"]) for s, a in analyses for w in a["windows"]]
    return table(("Session", "Window", "Block", "Dataset", "Status", "Formal", "Use", "Observations"), rows)


def t_completeness(analyses) -> str:
    """Windows per use, paired cells, and NOT_EQUIVALENT counts."""
    uses = Counter(w["use"] for _, a in analyses for w in a["windows"])
    statuses = Counter(w["status"] for _, a in analyses for w in a["windows"])
    ne_pairs = sum(1 for _, _, p, _ in iter_pairs(analyses) if p["class"] == "NOT_EQUIVALENT")
    ne_states = sum(1 for _, a in analyses for c in a["cells"] for arm in c["arms"].values()
                    for st in arm.get("states", []) if st == "NOT_EQUIVALENT")
    rows = [(f"windows, use: {k}", v) for k, v in sorted(uses.items())]
    rows += [(f"windows, status: {k}", v) for k, v in sorted(statuses.items())]
    rows += [("paired cells, all inputs", sum(1 for _ in iter_pairs(analyses))),
             ("paired cells in SUPERSEDED windows", sum(1 for *_, sup in iter_pairs(analyses) if sup)),
             ("NOT_EQUIVALENT paired cells", ne_pairs), ("NOT_EQUIVALENT arm observations", ne_states),
             ("observations not used (exclusions)", sum(len(a["exclusions"]) for _, a in analyses))]
    return table(("Item", "Count"), rows)


def t_classes(analyses) -> str:
    """Paired cells per class and session, as the analyzer emitted them, SUPERSEDED apart."""
    by = defaultdict(Counter)
    for s, _, p, sup in iter_pairs(analyses):
        by[s + (" (SUPERSEDED windows)" if sup else "")][p["class"]] += 1
    classes = sorted({c for v in by.values() for c in v})
    rows = [[k] + [by[k].get(c, 0) for c in classes] + [sum(by[k].values())] for k in by]
    return table(["Session"] + classes + ["Total"], rows)


def statement_kind(text: str) -> str:
    """The closed-set entry of a statement (``prefer <arm>`` for any arm)."""
    if text.startswith("prefer ") and text != "prefer reference":
        return "prefer <arm>"
    if text not in STATEMENTS:
        raise ValueError(f"statement {text!r} is not in the closed set of PLAN 12.3")
    return text


def t_statement_counts(analyses) -> str:
    """How many statements of each closed-set kind the campaign makes, zeros included."""
    c = Counter(statement_kind(st["statement"]) for _, a in analyses for st in a["statements"])
    return table(("Statement (PLAN 12.3)", "Count"), [(k, c.get(k, 0)) for k in STATEMENTS])


def s_prefer(analyses) -> str:
    """One sentence on whether any statement prefers an arm, from the data."""
    prefer = [st for _, a in analyses for st in a["statements"] if st["statement"].startswith("prefer")]
    if not prefer:
        return ("No statement of the campaign is `prefer <arm>` or `prefer reference`: no "
                "\"prefer\" conclusion comes out of the formal collection.")
    named = "; ".join(f"{st['block']} {st['topology']} {st['arm']} vs {st['reference']}: "
                      f"{st['statement']}" for st in prefer)
    return f"{len(prefer)} statements prefer an arm: {named}."


def t_statements(analyses, blocks: Optional[Sequence[str]] = None) -> str:
    """Every statement per block, topology and arm, with its classes."""
    rows = []
    for s, a in analyses:
        for st in a["statements"]:
            if blocks and st["block"] not in blocks:
                continue
            classes = ", ".join(f"{k} {v}" for k, v in sorted(st["classes"].items()))
            rows.append((s, st["block"], st["topology"], st["arm"], st["reference"],
                         f"**{st['statement']}**", st["cells"], classes, len(st.get("named_cells", []))))
    return table(("Session", "Block", "Topology", "Arm", "Reference", "Statement", "Cells", "Classes",
                  "Named cells"), rows)


def t_exclusions(analyses) -> str:
    """Observations the analyzer did not use, with their reasons."""
    rows = [(s, e["window"], e["observation"], e["arm"], e["round"], e["attempt"], e["status"],
             "; ".join(e["reasons"]), e.get("replaced_by_attempt", "-"))
            for s, a in analyses for e in a["exclusions"]]
    return table(("Session", "Window", "Observation", "Arm", "Round", "Attempt", "Status", "Reasons",
                  "Replaced by attempt"), rows)


def t_insufficient(analyses) -> str:
    """INSUFFICIENT_SAMPLE cells (R5-4): values published, no class."""
    rows = []
    for s, a in analyses:
        for c in a["insufficient_sample"]:
            for arm, v in sorted(c["arms"].items()):
                rows.append((s, c["block"], c["dataset"], c["stage"], c["query_class"], c["metric"], arm,
                             v["min"], v["total"]))
    return table(("Session", "Block", "Dataset", "Stage", "Class", "Metric", "Arm", "Fewest per round",
                  "Total"), rows)


def t_correctness(analyses) -> str:
    """Wrong and stale answers per block, dataset and arm: the largest round value over stages."""
    acc: Dict[Tuple[str, str, str], Dict[str, float]] = defaultdict(lambda: {"wrong_answers": 0.0, "stale_answers": 0.0, "stages": 0})
    for _, a in analyses:
        for c in a["cells"]:
            if c["metric"] not in ("wrong_answers", "stale_answers"):
                continue
            for arm, v in c["arms"].items():
                k = (c["block"], c["dataset"], arm)
                vals = [r["value"] for r in v.get("rounds", []) if r.get("value") is not None]
                acc[k][c["metric"]] = max([acc[k][c["metric"]]] + vals)
                if c["metric"] == "wrong_answers":
                    acc[k]["stages"] += 1
    rows = [(b, d, arm, num(v["wrong_answers"]), num(v["stale_answers"]), int(v["stages"]))
            for (b, d, arm), v in sorted(acc.items())]
    return table(("Block", "Dataset", "Arm", "Wrong answers (largest round)", "Stale answers (largest round)",
                  "Stage cells checked"), rows)


def mechanism_for(cell: Dict[str, Any], pair: Dict[str, Any], rules: Sequence[Dict[str, Any]]) -> Tuple[str, str]:
    """The first rule matching the cell, as ``(mechanism, evidence)``; ``unexplained`` otherwise.
    A rule matches on every key of its ``match`` (``block``, ``arm``, ``stage``, ``dataset``,
    ``query_class``, ``metric_prefix``). A rule without evidence is refused."""
    for rule in rules:
        m = rule["match"]
        if not rule.get("evidence"):
            raise ValueError(f"mechanism rule {rule.get('id')!r} cites no evidence")
        if all([m.get("block", cell["block"]) == cell["block"], m.get("arm", pair["x"]) == pair["x"],
                m.get("stage", cell["stage"]) == cell["stage"], m.get("dataset", cell["dataset"]) == cell["dataset"],
                m.get("query_class", cell["query_class"]) == cell["query_class"],
                cell["metric"].startswith(m.get("metric_prefix", ""))]):
            return rule["mechanism"], "; ".join(rule["evidence"])
    return "**unexplained**", "-"


def section6(analyses, rules, classes: Sequence[str]) -> List[Tuple[Any, ...]]:
    """Rows of the cells where a non-Knotrel arm has one of ``classes`` against its Knotrel
    reference, SUPERSEDED windows excluded, sorted by block, arm, dataset, stage and metric."""
    rows = []
    for s, cell, pair, sup in iter_pairs(analyses):
        if sup or pair["x"] in KNOTREL_ARMS or pair["class"] not in classes:
            continue
        mech, ev = mechanism_for(cell, pair, rules) if classes == BETTER else ("", "")
        rows.append((cell["block"], pair["x"], pair["y"], cell["dataset"], cell["stage"], cell["query_class"],
                     cell["metric"], cell["unit"], pair["class"], pct(pair.get("change_pct")),
                     interval(pair.get("interval_pct"), pct), rounds_of(pair),
                     coverage_of(pair), ", ".join(pair.get("flags", [])) or "-", s, mech, ev))
    return sorted(rows, key=lambda r: tuple(str(x) for x in r[:7]))


def t_section6(analyses, rules) -> str:
    """REPORT_TEMPLATE section 6: every FASTER or SMALLER cell of a PostgreSQL or Neo4j arm."""
    return table(("Block", "Arm", "Knotrel arm", "Dataset", "Stage", "Class", "Metric", "Unit", "Result",
                  "Change", "Interval", "Rounds", "Coverage", "Flags", "Session", "Mechanism", "Evidence"),
                 section6(analyses, rules, BETTER))


def t_section6_summary(analyses, rules) -> str:
    """Section 6 cells counted by block, arm, stage and mechanism status."""
    c = Counter()
    for r in section6(analyses, rules, BETTER):
        c[(r[0], r[1], r[4], r[8], "unexplained" if "unexplained" in r[15] else "explained")] += 1
    return table(("Block", "Arm", "Stage", "Result", "Mechanism", "Cells"), [k + (v,) for k, v in sorted(c.items())])


def t_level(analyses) -> str:
    """EQUIVALENT or SIMILAR cells of a PostgreSQL or Neo4j arm against Knotrel, counted."""
    c = Counter()
    for r in section6(analyses, [], LEVEL):
        c[(r[0], r[1], r[3], r[8])] += 1
    return table(("Block", "Arm", "Dataset", "Result", "Cells"), [k + (v,) for k, v in sorted(c.items())])


def t_level_cells(analyses) -> str:
    """Every EQUIVALENT or SIMILAR cell of a PostgreSQL or Neo4j arm against Knotrel."""
    return table(("Block", "Arm", "Knotrel arm", "Dataset", "Stage", "Class", "Metric", "Unit", "Result",
                  "Change", "Interval", "Rounds", "Coverage", "Flags", "Session"),
                 [r[:15] for r in section6(analyses, [], LEVEL)])


def t_group_classes(analyses) -> str:
    """Paired cells per block, arm pair and class (SUPERSEDED windows excluded)."""
    c = Counter()
    for _, cell, p, sup in iter_pairs(analyses):
        if not sup:
            c[(cell["block"], p["x"], p["y"], p["class"])] += 1
    by = defaultdict(dict)
    for (b, x, y, cl), v in c.items():
        by[(b, x, y)][cl] = v
    rows = [(b, x, y, ", ".join(f"{k} {v}" for k, v in sorted(cls.items())), sum(cls.values()))
            for (b, x, y), cls in sorted(by.items())]
    return table(("Block", "Arm", "Reference", "Classes", "Cells"), rows)


def t_ranges(analyses) -> str:
    """Per block, dataset and arm pair: how many classified cells favour X (FASTER, SMALLER), favour
    the reference (SLOWER, LARGER), are level (EQUIVALENT, SIMILAR) or neither (INCONCLUSIVE).
    SUPERSEDED windows and cells with no margin class are left out. A count, never an average."""
    c = defaultdict(Counter)
    for _, cell, p, sup in iter_pairs(analyses):
        if sup:
            continue
        cls = p["class"]
        bucket = ("x" if cls in BETTER else "ref" if cls in ("SLOWER", "LARGER") else
                  "level" if cls in LEVEL else "inconclusive" if cls == "INCONCLUSIVE" else None)
        if bucket:
            c[(cell["block"], cell["dataset"], p["x"], p["y"])][bucket] += 1
    rows = [(b, d, x, y, v["x"], v["ref"], v["level"], v["inconclusive"]) for (b, d, x, y), v in sorted(c.items())]
    return table(("Block", "Dataset", "Arm X", "Reference Y", "Cells favouring X", "Cells favouring Y",
                  "Level", "Inconclusive"), rows)


def t_import(analyses) -> str:
    """Block I: median and range of the repetitions per system and dataset, with no interval."""
    rows = []
    for _, a in analyses:
        for r in a.get("import", []):
            if r["system"] not in IMPORT_SCOPE:
                raise ValueError(f"block I system {r['system']!r} has no scope entry")
            cells = []
            for k in ("load_s", "index_s", "ready_s", "first_query_s", "restart_to_ready_s"):
                v = r[k]
                cells.append("-" if v["median"] is None else f"{num(v['median'])} ({num(v['range'][0])}–{num(v['range'][1])})")
            rows.append((r["system"], r["dataset"], len(r["repetitions"]), *cells))
    return table(("System", "Dataset", "Repetitions", "load_s", "index_s", "ready_s", "first_query_s",
                  "restart_to_ready_s"), sorted(rows))


def t_import_scope(analyses) -> str:
    """What each block I system's times cover; only systems present in the inputs."""
    present = sorted({r["system"] for _, a in analyses for r in a.get("import", [])})
    return table(("System", "Starting state", "load_s covers", "index_s covers", "ready_s covers",
                  "restart_to_ready_s covers"),
                 [(s, *(IMPORT_SCOPE[s][k] for k in ("start", "load", "index", "ready", "restart"))) for s in present])


def t_g3_sensitivity(analyses) -> str:
    """G3 stale-bound sensitivity (PLAN 12.3, A1)."""
    rows = []
    for s, a in analyses:
        for g in a.get("g3_sensitivity", []):
            for rule in g["rules"]:
                rows.append((s, g["arm"], g["dataset"], g.get("stage", "-"), rule["rule"], num(rule["wrong"]),
                             num(rule["stale"]), "yes" if rule["would_be_not_equivalent"] else "no",
                             num(g.get("lag_max_ms"))))
    return table(("Session", "Arm", "Dataset", "Stage", "Rule", "Wrong", "Stale", "Would be NOT_EQUIVALENT",
                  "Largest marker lag (ms)"), rows)


def g1_median(analyses, arm: str, dataset: str, stage: str, query_class: str, metric: str) -> Optional[Tuple[float, str]]:
    """The pooled G1 median of ``arm`` in the cell, with its session, or ``None``. The analyzer
    runs per session, so the trade-off rows of a G3 session cannot see G1's values (PLAN 12.4
    takes PG-CTE and N4J-CY from G1); this fills them from whichever input holds that cell."""
    for s, a in analyses:
        for c in a["cells"]:
            if (c["block"], c["dataset"], c["stage"], c["query_class"], c["metric"], c["scope"]) == \
                    ("G1", dataset, stage, query_class, metric, "pooled") and arm in c["arms"]:
                med = c["arms"][arm].get("median")
                if med is not None:
                    return med, s
    return None


def t_tradeoff(analyses) -> str:
    """PLAN 12.4: absolute medians side by side, different contracts, no ratio or class. A G1
    value missing from the G3 session's row is taken from the G1 session and labelled with it."""
    rows = []
    for s, a in analyses:
        for t in a.get("tradeoff", []):
            for r in t["rows"]:
                vals = [(k, v) for k, v in r.items() if k not in ("metric", "query_class", "stage", "unit")]
                parts = []
                for k, v in sorted(vals):
                    if v:
                        parts.append(f"{k} {num(v['median'])}")
                        continue
                    found = g1_median(analyses, k, t["dataset"], r["stage"], r["query_class"], r["metric"])
                    parts.append(f"{k} {num(found[0])} (G1, {found[1]})" if found else f"{k} - (not measured in G1)")
                rows.append((s, t["dataset"], t["derived"], r["stage"], r["query_class"], r["metric"], r["unit"],
                             "; ".join(parts)))
    return table(("Session", "Dataset", "Derived arm", "Stage", "Class", "Metric", "Unit",
                  "Absolute medians (different contracts: not a like-for-like comparison)"), rows)


def cells_document(analyses) -> str:
    """Every paired cell of every input, per block and session, for REPORT_TEMPLATE section 4."""
    out = ["# Every paired cell of the #15 comparison (generated)", "",
           "Generated by `scripts/xcomp_report.py` from the analyses in `ANALYSES.json`. Classes as the "
           "frozen analyzer emitted them. SUPERSEDED marks a window replaced by addendum A4: descriptive, "
           "never in a statement.", ""]
    groups = defaultdict(list)
    for s, cell, p, sup in iter_pairs(analyses):
        groups[(cell["block"], s)].append((cell_name(cell), p["x"], p["y"], cell["unit"], arm_value(cell, p["x"]),
                                           arm_value(cell, p["y"]), pct(p.get("change_pct")),
                                           interval(p.get("interval_pct"), pct), rounds_of(p),
                                           coverage_of(p), p["class"] + (" (SUPERSEDED)" if sup else ""),
                                           ", ".join(p.get("flags", [])) or "-"))
    for (block, s) in sorted(groups):
        out += [f"## {block}, {s}", "", table(("Cell", "X", "Y", "Unit", "X median [interval]", "Y median [interval]",
                                               "Change X vs Y", "Interval", "Rounds", "Coverage", "Class", "Flags"),
                                              groups[(block, s)]), ""]
    return "\n".join(out)


#: Schema of ``WINDOW-TIMES.json``.
TIMES_SCHEMA = "xcomp-report-window-times-1"


def collect_times(root: Path, sessions: Sequence[str]) -> Dict[str, Any]:
    """Start, end and duration of every window of ``sessions`` (directories under ``root``), with
    the SHA-256 of its ``window.json``. Formal windows count toward the cap (PLAN 14: host time
    from the window's start to its last record). Sorted by session and window."""
    rows = []
    for session in sessions:
        for wj in sorted((root / session / "windows").glob("*/window.json")):
            w = json.loads(wj.read_text())
            rows.append({"session": session, "window": wj.parent.name, "status": w.get("status"),
                         "formal": wj.parent.name.startswith("f-"), "start_unix": w["start_unix"],
                         "end_unix": w["end_unix"], "minutes": round((w["end_unix"] - w["start_unix"]) / 60, 2),
                         "window_json_sha256": sha256_file(wj)})
    return {"schema": TIMES_SCHEMA, "windows": rows}


def t_formal_time(times: Optional[Dict[str, Any]], cap_h: float = 30.0) -> str:
    """Formal minutes per session, the total against the cap, from ``WINDOW-TIMES.json``."""
    if not times:
        return "_No window times given._"
    per = defaultdict(lambda: [0, 0.0])
    for w in times["windows"]:
        if w["formal"]:
            per[w["session"]][0] += 1
            per[w["session"]][1] += (w["end_unix"] - w["start_unix"]) / 60
    total = sum(v[1] for v in per.values()) / 60
    rows = [(s, n, f"{m:.1f}") for s, (n, m) in sorted(per.items())]
    rows.append(("**total**", sum(v[0] for v in per.values()), f"{total * 60:.1f} ({total:.2f} h of the {cap_h:g} h cap; "
                 f"{cap_h - total:.2f} h left)"))
    return table(("Session", "Formal windows", "Minutes"), rows)


def s_formal_total(times: Optional[Dict[str, Any]], cap_h: float = 30.0) -> str:
    """One line: formal hours used against the cap, from ``WINDOW-TIMES.json``."""
    if not times:
        return "_No window times given._"
    total = sum(w["end_unix"] - w["start_unix"] for w in times["windows"] if w["formal"]) / 3600
    return f"Formal time used when the measurements closed: **{total:.2f} h of the {cap_h:g} h cap**."


def t_identities(freeze: Optional[Dict[str, Any]], addenda: Optional[Dict[str, Any]]) -> str:
    """Frozen identities (FREEZE.json) and the approved addenda chain (FREEZE-ADDENDA.json)."""
    if not freeze:
        return "_No freeze record given._"
    rows = [("campaign", freeze["campaign"]), ("freeze status", freeze["status"]),
            ("repository commit at freeze", f"{freeze['repository']['commit']} (dirty: {freeze['repository']['dirty']})"),
            ("knotrel core commit", f"{freeze['core']['commit']} (dirty: {freeze['core']['dirty']})"),
            ("load tool", f"built from {freeze['load_tool']['built_from_commit']}, SHA-256 {freeze['load_tool']['sha256']}"),
            ("campaign seed", freeze["specifications"]["campaign_seed"]),
            ("host", ", ".join(f"{k} {v}" for k, v in sorted(freeze["environment"].items())))]
    rows += [(f"product archive {k}", v) for k, v in sorted(freeze["products"]["archives"].items())]
    for a in (addenda or {}).get("addenda", []):
        files = ", ".join(f"{k} → {v['to'][:12]}…" for k, v in sorted(a.get("files", {}).items())) or "no script change"
        rows.append((f"addendum {a['id']} ({a.get('approved', '-')})", f"{a.get('document', '-')}; {files}"))
    return table(("Item", "Value"), rows)


def t_seeds(freeze: Optional[Dict[str, Any]], order_a4: Optional[Dict[str, Any]]) -> str:
    """Per-window seeds: the frozen windows and those added by addendum A4."""
    rows = [(w["window"], w["block"], w["dataset"], w["rounds"], w["seed"], "FREEZE.json") for w in (freeze or {}).get("windows", [])]
    rows += [(w["window"], w["matrix_block"], w["dataset"], w["rounds"], w["seed"], "ORDER-A4.json")
             for w in (order_a4 or {}).get("windows", [])]
    return table(("Window", "Block", "Dataset", "Rounds", "Seed", "Source"), rows)


def tables(analyses, rules, extra: Optional[Dict[str, Any]] = None) -> Dict[str, str]:
    """Every named table the report source may reference. ``extra`` holds the optional
    ``freeze``, ``addenda``, ``order_a4`` and ``times`` records."""
    extra = extra or {}
    return {
        "formal-time": t_formal_time(extra.get("times")),
        "formal-total": s_formal_total(extra.get("times")),
        "identities": t_identities(extra.get("freeze"), extra.get("addenda")),
        "seeds": t_seeds(extra.get("freeze"), extra.get("order_a4")),
        "windows": t_windows(analyses),
        "completeness": t_completeness(analyses),
        "classes": t_classes(analyses),
        "statement-counts": t_statement_counts(analyses),
        "prefer-sentence": s_prefer(analyses),
        "statements": t_statements(analyses),
        "statements-g1r": t_statements(analyses, ["G1-R"]),
        "group-classes": t_group_classes(analyses),
        "exclusions": t_exclusions(analyses),
        "insufficient-sample": t_insufficient(analyses),
        "correctness": t_correctness(analyses),
        "section6": t_section6(analyses, rules),
        "section6-summary": t_section6_summary(analyses, rules),
        "level": t_level(analyses),
        "level-cells": t_level_cells(analyses),
        "ranges": t_ranges(analyses),
        "import": t_import(analyses),
        "import-scope": t_import_scope(analyses),
        "g3-sensitivity": t_g3_sensitivity(analyses),
        "tradeoff": t_tradeoff(analyses),
    }


def render(source: str, named: Dict[str, str]) -> str:
    """Replace each line ``<!-- generated:NAME -->`` of ``source`` by table ``NAME``. An unknown
    name is an error. The marker is kept as an HTML comment above the table, so the rendered file
    can be rendered again only from its source."""
    out = []
    for line in source.splitlines():
        s = line.strip()
        if s.startswith(MARKER) and s.endswith("-->"):
            name = s[len(MARKER):-3].strip()
            if name not in named:
                raise ValueError(f"report source: unknown table {name!r}")
            out += [f"<!-- table {name}, generated: do not edit -->", named[name]]
        else:
            out.append(line)
    return "\n".join(out) + "\n"


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Render (or ``--check``) the report and the cell list."""
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--inputs", type=Path, help="ANALYSES.json")
    p.add_argument("--root", required=True, type=Path, help="host directory the input paths are relative to")
    p.add_argument("--source", type=Path, help="REPORT.src.md")
    p.add_argument("--mechanisms", type=Path, help="MECHANISMS.json")
    p.add_argument("--out-report", type=Path)
    p.add_argument("--out-cells", type=Path)
    p.add_argument("--campaign", type=Path, help="campaign directory: FREEZE.json, FREEZE-ADDENDA.json, "
                   "addendum-a4/ORDER-A4.json and report/WINDOW-TIMES.json")
    p.add_argument("--check", action="store_true", help="fail if a rendered file differs")
    p.add_argument("--collect-times", nargs="+", metavar="SESSION_DIR",
                   help="instead of rendering: write WINDOW-TIMES.json for these session directories under --root")
    args = p.parse_args(argv)
    if args.collect_times:
        out = args.campaign / "report" / "WINDOW-TIMES.json"
        out.write_text(json.dumps(collect_times(args.root, args.collect_times), indent=2) + "\n")
        return 0
    extra: Dict[str, Any] = {}
    if args.campaign:
        for key, rel in (("freeze", "FREEZE.json"), ("addenda", "FREEZE-ADDENDA.json"),
                         ("order_a4", "addendum-a4/ORDER-A4.json"), ("times", "report/WINDOW-TIMES.json")):
            if (args.campaign / rel).exists():
                extra[key] = json.loads((args.campaign / rel).read_text())
    analyses = load_inputs(json.loads(args.inputs.read_text()), args.root)
    mech = json.loads(args.mechanisms.read_text())
    if mech.get("schema") != MECHANISMS_SCHEMA:
        raise ValueError(f"mechanisms: schema is {mech.get('schema')!r}")
    report = render(args.source.read_text(), tables(analyses, mech["rules"], extra))
    cells = cells_document(analyses) + "\n"
    stale = []
    for path, text in ((args.out_report, report), (args.out_cells, cells)):
        if args.check:
            if not path.exists() or path.read_text() != text:
                stale.append(str(path))
        else:
            path.write_text(text)
    if stale:
        print("out of date: " + ", ".join(stale), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
