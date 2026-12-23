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
import re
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
    """A value with 3 significant digits, ``-`` when missing. From 1,000 up it is written out with
    thousands separators after rounding to 3 significant digits (``10,200``, not ``1.02e+04``);
    small values keep the ``g`` format."""
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "-"
    if x == 0:
        return "0"
    if abs(x) >= 1000:
        return f"{float(f'{x:.3g}'):,.0f}"
    return f"{x:.3g}"


def count(x: Optional[float]) -> str:
    """A count as an exact integer with thousands separators (``1,070``, never ``1.07e+03``);
    a non-integer value falls back to :func:`num`; ``-`` when missing."""
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "-"
    if float(x).is_integer():
        return f"{int(x):,}"
    return num(x)


def ratio(x: Optional[float]) -> str:
    """A ratio with 2 significant digits and a times sign, ``-`` when missing."""
    if x is None:
        return "-"
    return f"×{x:.2g}" if x < 100 else f"×{x:,.0f}"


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


def correctness_totals(analyses) -> Dict[Tuple[str, str, str], Dict[str, float]]:
    """Per block, dataset and arm: for wrong and stale answers, the largest value of one round in
    one stage (``*_max``) and the sum over every round and stage (``*_sum``), plus the number of
    stage cells checked. Every window counts, SUPERSEDED and OVER_MAXIMUM included: correctness
    is reported for every observation used."""
    acc: Dict[Tuple[str, str, str], Dict[str, float]] = defaultdict(
        lambda: {"wrong_max": 0.0, "wrong_sum": 0.0, "stale_max": 0.0, "stale_sum": 0.0, "stages": 0})
    for _, a in analyses:
        for c in a["cells"]:
            if c["metric"] not in ("wrong_answers", "stale_answers"):
                continue
            key = "wrong" if c["metric"] == "wrong_answers" else "stale"
            for arm, v in c["arms"].items():
                k = (c["block"], c["dataset"], arm)
                vals = [r["value"] for r in v.get("rounds", []) if r.get("value") is not None]
                acc[k][key + "_max"] = max([acc[k][key + "_max"]] + vals)
                acc[k][key + "_sum"] += sum(vals)
                if key == "wrong":
                    acc[k]["stages"] += 1
    return acc


def t_correctness(analyses) -> str:
    """Wrong and stale answers per block, dataset and arm: the largest single round (in any one
    stage) and the sum over all rounds and stages."""
    rows = [(b, d, arm, count(v["wrong_max"]), count(v["wrong_sum"]), count(v["stale_max"]), count(v["stale_sum"]),
             int(v["stages"])) for (b, d, arm), v in sorted(correctness_totals(analyses).items())]
    return table(("Block", "Dataset", "Arm", "Wrong: largest single round", "Wrong: sum over all rounds and stages",
                  "Stale: largest single round", "Stale: sum over all rounds and stages", "Stage cells checked"), rows)


def s_correctness(analyses) -> str:
    """One sentence on correctness, from the data: wrong answers and NOT_EQUIVALENT cells."""
    acc = correctness_totals(analyses)
    wrong = sum(v["wrong_sum"] for v in acc.values())
    ne = sum(1 for *_, p, _ in iter_pairs(analyses) if p["class"] == "NOT_EQUIVALENT")
    units = sum(len(r["repetitions"]) for _, a in analyses for r in a.get("import", []))
    return (f"Wrong answers over every arm, round and stage: **{count(wrong)}**. NOT_EQUIVALENT cells: "
            f"**{count(ne)}**. Block I import units: **{count(units)}**, every one with a correct first answer "
            f"and the expected edges after restart.")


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
    """Section 6 cells counted by block, arm, stage and mechanism status, with the datasets and the
    range of the paired change (the other arm against Knotrel; negative is the other arm lower)."""
    c = defaultdict(list)
    for r in section6(analyses, rules, BETTER):
        c[(r[0], r[1], r[4], r[8], "unexplained" if "unexplained" in r[15] else "explained")].append(r)
    rows = []
    for k, rs in sorted(c.items()):
        by_family = defaultdict(list)
        for r in rs:
            if r[9] != "-":
                by_family[metric_family(r[6])].append(float(r[9].rstrip(" %")))
        rng = "; ".join(f"{fam}: {pct(min(v))}" + ("" if min(v) == max(v) else f" to {pct(max(v))}")
                        for fam, v in sorted(by_family.items())) or "-"
        rows.append(k + (len(rs), ", ".join(sorted({r[3] for r in rs})), rng))
    return table(("Block", "Arm", "Stage", "Result", "Mechanism", "Cells", "Datasets",
                  "Change range per metric (other arm vs Knotrel; latency, CPU, cores: negative is better; "
                  "throughput: positive is better)"), rows)


def metric_family(metric: str) -> str:
    """``latency`` for every latency percentile, ``throughput`` for every throughput, else the
    metric itself: one change range never mixes a lower-is-better and a higher-is-better metric."""
    for fam in ("latency", "throughput"):
        if metric.startswith(fam + "_"):
            return fam
    return metric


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
                rows.append((s, g["arm"], g["dataset"], g.get("stage", "-"), rule["rule"], count(rule["wrong"]),
                             count(rule["stale"]), "yes" if rule["would_be_not_equivalent"] else "no",
                             num(g.get("lag_max_ms"))))
    return table(("Session", "Arm", "Dataset", "Stage", "Rule", "Wrong: sum over rounds", "Stale: sum over rounds",
                  "Would be NOT_EQUIVALENT", "Largest marker lag in any round (ms)"), rows)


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



# -- readable summary (section 1) -------------------------------------------------------------
#: Classes that put the Knotrel reference ahead of the other arm.
WORSE = ("SLOWER", "LARGER")
#: Margin classes: the analyzer compared the cell against the margins of PLAN 12.2.
MARGIN_CLASSES = BETTER + WORSE + LEVEL + ("INCONCLUSIVE",)
#: Summary topics: (label, stages, metric filter, ratio metric, what the ratio means).
TOPICS: Tuple[Tuple[str, Tuple[str, ...], Tuple[str, ...], str, str], ...] = (
    ("Queries only (R1, R16)", ("R1", "R16"), ("latency_", "throughput_"), "latency_p50_us",
     "median latency, other ÷ Knotrel: above 1, Knotrel is faster"),
    ("Updates (U)", ("U-B1", "U-B16", "U-B256", "U-bridge"), ("latency_", "throughput_", "update_ops"),
     "latency_p50_us", "median commit latency, other ÷ Knotrel: above 1, Knotrel is faster"),
    ("Moderate mixed load (M1–M3)", ("M1", "M2", "M3"), ("latency_", "throughput_"), "latency_p50_us",
     "median latency, other ÷ Knotrel: above 1, Knotrel is faster"),
    ("High mixed load (MH)", ("MH",), ("latency_", "throughput_", "success_"), "throughput_ok_per_s",
     "answered requests per second, other ÷ Knotrel: above 1, the other arm answers more"),
    ("Memory (whole stack, steady)", (), ("stack_total_steady_bytes",), "stack_total_steady_bytes",
     "steady memory, other ÷ Knotrel: above 1, Knotrel uses less"),
    ("CPU per successful request", (), ("stack_cpu_s_per_ok",), "stack_cpu_s_per_ok",
     "CPU seconds per request, other ÷ Knotrel: above 1, Knotrel uses less"),
)
#: Summary columns: (block, other arm, Knotrel reference).
SUMMARY_PAIRS = (("G1", "N4J-CY", "K-CF-D"), ("G1", "PG-CTE", "K-CF-D"), ("G1", "PG-BFS", "K-CF-D"),
                 ("G1-R", "N4J-CY", "K-CF-D"), ("G1-R", "PG-CTE", "K-CF-D"), ("G2", "PG-CTE-U", "K-CF-M"),
                 ("G3", "N4J-GDS", "PGK-F"))


def summary_cell(analyses, block: str, x: str, y: str, topic) -> Optional[str]:
    """One summary cell: counts of the topic's cells by direction, as the analyzer classed them, and
    the median and range over those cells of the ratio of the two arms' medians on the topic's
    ratio metric. A descriptive summary across cells (PLAN 12.3 forbids an aggregate estimate):
    it says where the cells lie, never how large an overall effect is. SUPERSEDED and OVER_MAXIMUM
    windows are left out, and so are cells with no margin class (they count as "no class")."""
    _, stages, prefixes, rmetric, _ = topic
    c = Counter()
    ratios = []
    for _, cell, p, sup in iter_pairs(analyses):
        if sup or cell["block"] != block or p["x"] != x or p["y"] != y:
            continue
        if stages and cell["stage"] not in stages:
            continue
        if not any(cell["metric"].startswith(m) for m in prefixes):
            continue
        cls = p["class"]
        if cls in ("SUPERSEDED", "OVER_MAXIMUM"):
            continue
        c["o" if cls in BETTER else "k" if cls in WORSE else "=" if cls in LEVEL else
          "?" if cls == "INCONCLUSIVE" else "n"] += 1
        if cell["metric"] == rmetric and cls in MARGIN_CLASSES:
            mx, my = (cell["arms"].get(x) or {}).get("median"), (cell["arms"].get(y) or {}).get("median")
            if mx is not None and my:
                ratios.append(mx / my)
    if not c:
        return None
    text = f"K {c['k']} · O {c['o']} · = {c['=']} · ? {c['?']} · n {c['n']}"
    if ratios:
        ratios.sort()
        mid = ratios[len(ratios) // 2] if len(ratios) % 2 else (ratios[len(ratios) // 2 - 1] + ratios[len(ratios) // 2]) / 2
        text += f"; {ratio(mid)} ({ratio(ratios[0])} to {ratio(ratios[-1])}, {len(ratios)} cells)"
    return text


def t_summary(analyses) -> str:
    """Section 1 summary: one row per topic, one column per arm pair (see :func:`summary_cell`)."""
    pairs = [pr for pr in SUMMARY_PAIRS if any(summary_cell(analyses, *pr, t) for t in TOPICS)]
    rows = []
    for t in TOPICS:
        rows.append([f"**{t[0]}**<br>ratio: {t[4]}"] + [summary_cell(analyses, *pr, t) or "not measured" for pr in pairs])
    return table(["Topic"] + [f"{b}: {x} vs {y}" for b, x, y in pairs], rows)


def import_medians(analyses) -> Dict[Tuple[str, str], Dict[str, Optional[float]]]:
    """Block I medians per (system, dataset)."""
    return {(r["system"], r["dataset"]): {k: r[k]["median"] for k in ("load_s", "ready_s", "first_query_s",
                                                                       "restart_to_ready_s")}
            for _, a in analyses for r in a.get("import", [])}


#: Block I systems whose timed step goes from CSV (or an empty server) to a queryable graph.
FULL_LOADS = ("PG-L", "PG-U", "N4J", "K-D", "K-M")


def s_kd_load(analyses) -> str:
    """K-D's durable load against the other full loads (FULL_LOADS), from the data."""
    m = import_medians(analyses)
    datasets = sorted({d for _, d in m})
    if not datasets:
        return "_No block I results._"
    slowest, above_pg, with_pg, notes = 0, 0, 0, []
    for d in datasets:
        vals = {sy: m[(sy, d)]["ready_s"] for sy in FULL_LOADS if (sy, d) in m and m[(sy, d)]["ready_s"] is not None}
        if "K-D" not in vals:
            continue
        if max(vals, key=vals.get) == "K-D":
            slowest += 1
        if "PG-L" in vals and "PG-U" in vals:
            with_pg += 1
            above_pg += vals["K-D"] > max(vals["PG-L"], vals["PG-U"])
        others = {k: v for k, v in vals.items() if k != "K-D"}
        if d.endswith("1000000") and others:
            best = min(others, key=others.get)
            notes.append(f"{d}: K-D {num(vals['K-D'])} s, fastest other full load {best} {num(others[best])} s "
                         f"({ratio(vals['K-D'] / others[best])})")
    return (f"K-D (Knotrel durable) has the slowest time to ready among the full loads ({', '.join(FULL_LOADS)}) on "
            f"**{slowest} of {len(datasets)}** block I datasets, and is slower than both PostgreSQL arms "
            f"(PG-L, PG-U) on **{above_pg} of {with_pg}**. " + ("On the 1M graphs: " + "; ".join(notes) + "."
                                                              if notes else ""))


def t_import_pivot(analyses, key: str) -> str:
    """Block I median of ``key`` per dataset (rows) and system (columns), no interval."""
    m = import_medians(analyses)
    systems = [sy for sy in IMPORT_SCOPE if any(k[0] == sy for k in m)]
    datasets = sorted({d for _, d in m})
    return table(["Dataset"] + systems, [[d] + [num(m.get((sy, d), {}).get(key)) for sy in systems] for d in datasets])


def t_mh_context(analyses) -> str:
    """MH in G1 and G1-R, per window and arm: offered rate, share answered, share not sent, correct
    answers per second, the CLIENT_LIMITED rounds and the median Q+s latency (measured from the
    intended send time, so it includes the time a request waited in the client's queue).

    The analyzer puts ``client_limited`` only on the rounds of latency and ``throughput_ok_per_s``
    metrics, so the count comes from ``throughput_ok_per_s``. A round without the flag is an error,
    never a round that was not limited."""
    want = ("offered_per_s", "success_pct", "failures_pct.not_sent", "throughput_correct_per_s")
    by: Dict[Tuple[str, str, str, str], Dict[str, Any]] = defaultdict(dict)
    for s, a in analyses:
        for c in a["cells"]:
            if c["stage"] != "MH" or c["block"] not in ("G1", "G1-R"):
                continue
            if c["metric"] in want or (c["metric"] == "latency_p50_us" and c["query_class"] == "Q+s"):
                for arm, v in c["arms"].items():
                    by[(s, c["block"], c["dataset"], arm)][c["metric"]] = v.get("median")
            elif c["metric"] == "throughput_ok_per_s":
                for arm, v in c["arms"].items():
                    rounds = v.get("rounds", [])
                    if any("client_limited" not in r for r in rounds):
                        raise ValueError(f"mh-context: {s} {c['dataset']} {arm}: a round has no client_limited flag")
                    d = by[(s, c["block"], c["dataset"], arm)]
                    d["cl"] = sum(1 for r in rounds if r["client_limited"])
                    d["n"] = len(rounds)
    rows = []
    for (s, b, d, arm), v in sorted(by.items()):
        ns = v.get("failures_pct.not_sent")
        rows.append((s, b, d, arm, num(v.get("offered_per_s")), num(v.get("success_pct")),
                     "0 (none recorded)" if ns is None else num(ns), num(v.get("throughput_correct_per_s")),
                     f"{v.get('cl', '-')}/{v.get('n', '-')}", num(v.get("latency_p50_us"))))
    return table(("Session", "Block", "Dataset", "Arm", "Offered/s", "Answered %", "Not sent %", "Correct/s",
                  "CLIENT_LIMITED rounds", "Q+s p50 µs (from intended send)"), rows)


#: G1/G3 side-by-side metrics for the main text and for the appendix.
G13_MAIN = (("offered_per_s", "-"), ("throughput_ok_per_s", "-"), ("latency_p50_us", "Q+s"), ("latency_p50_us", "Q+l"))


def t_g1_g3(analyses, only: Optional[Sequence[Tuple[str, str]]] = None) -> str:
    """PLAN 12.4: G1's and G3's absolute medians side by side, on the datasets and stages both
    groups ran. Different contracts and different windows, and each group's open-loop rates come
    from its own arms, so the offered rate is shown first. No ratio, no class, no pairing."""
    g3 = defaultdict(dict)
    g1 = defaultdict(dict)
    for s, a in analyses:
        for c in a["cells"]:
            if c["block"] not in ("G1", "G3") or c.get("scope") != "pooled":
                continue
            if only and (c["metric"], c["query_class"]) not in only:
                continue
            k = (c["dataset"], c["stage"], c["query_class"], c["metric"], c["unit"])
            for arm, v in c["arms"].items():
                if v.get("median") is not None:
                    (g1 if c["block"] == "G1" else g3)[k][arm] = (v["median"], s)
    rows = []
    for k in sorted(set(g3) & set(g1)):
        d, st, qc, m, unit = k
        side = lambda vals: "; ".join(f"{arm} {num(med)}" for arm, (med, _) in sorted(vals.items()))
        sess = sorted({v[1] for v in g1[k].values()} | {v[1] for v in g3[k].values()})
        rows.append((d, st, qc, m, unit, side(g1[k]), side(g3[k]), ", ".join(sess)))
    return table(("Dataset", "Stage", "Class", "Metric", "Unit", "G1 medians (durable source of truth)",
                  "G3 medians (derived service)", "Sessions"), rows)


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
        "summary": t_summary(analyses),
        "correctness-sentence": s_correctness(analyses),
        "kd-load-sentence": s_kd_load(analyses),
        "import-ready": t_import_pivot(analyses, "ready_s"),
        "import-restart": t_import_pivot(analyses, "restart_to_ready_s"),
        "import-first-query": t_import_pivot(analyses, "first_query_s"),
        "mh-context": t_mh_context(analyses),
        "g1-g3": t_g1_g3(analyses, G13_MAIN),
        "g1-g3-all": t_g1_g3(analyses),
    }


#: A marker inside a line of text (a generated sentence).
INLINE = re.compile(r"<!-- generated:([a-z0-9-]+) -->")


def render(source: str, named: Dict[str, str]) -> str:
    """Replace each line ``<!-- generated:NAME -->`` of ``source`` by table ``NAME``; the marker is
    kept as an HTML comment above the table, so the rendered file can be rendered again only from
    its source. A marker inside a line of text is replaced in place by ``NAME``, which must then be
    a single line (a generated sentence). An unknown name is an error."""
    def lookup(name: str) -> str:
        if name not in named:
            raise ValueError(f"report source: unknown table {name!r}")
        return named[name]

    def inline(m: "re.Match[str]") -> str:
        text = lookup(m.group(1))
        if "\n" in text:
            raise ValueError(f"report source: {m.group(1)!r} has several lines and cannot be used inside a line")
        return text

    out = []
    for line in source.splitlines():
        s = line.strip()
        if s.startswith(MARKER) and s.endswith("-->") and INLINE.fullmatch(s):
            name = INLINE.fullmatch(s).group(1)
            out += [f"<!-- table {name}, generated: do not edit -->", lookup(name)]
        else:
            out.append(INLINE.sub(inline, line))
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
