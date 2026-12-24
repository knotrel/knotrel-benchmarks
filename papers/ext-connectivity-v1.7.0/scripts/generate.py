#!/usr/bin/env python3
"""Generate the paper's tables, number macros and NUMBERS.md from the published campaign report.

Reads REPORT.md and CELLS.md with `git show <commit>:<path>` from a local checkout of
knotrel-benchmarks, which it never modifies. To move the paper to another campaign, change
COMMIT and CAMPAIGN and check the names in NUM.

    python3 scripts/generate.py            # write generated/ and NUMBERS.md
    python3 scripts/generate.py --check    # fail if they are out of date
"""
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parent.parent
# inside knotrel-benchmarks (papers/<campaign>/) the repository itself, otherwise a checkout next to the paper
REPO = ROOT.parent.parent if (ROOT.parent.parent / "results").is_dir() else ROOT.parent / "knotrel-benchmarks"
COMMIT = "186959c2"
CAMPAIGN = "results/ext-connectivity-v1.7.0"


def show(path):
    return subprocess.run(["git", "-C", str(REPO), "show", f"{COMMIT}:{CAMPAIGN}/{path}"],
                          check=True, capture_output=True, text=True).stdout


REPORT, CELLS, PLAN = show("report/REPORT.md"), show("report/CELLS.md"), show("PLAN.md")
ATTENDED = show("s1/ATTENDED-2026-12-20.md")


def rows(text):
    return [[c.strip() for c in line.strip().strip("|").split(" | ")]
            for line in text.splitlines() if line.startswith("| ") and not line.startswith("| ---")]


def gen_table(name):
    m = re.search(rf"<!-- table {name}, generated: do not edit -->\n((?:\|.*\n)+)", REPORT)
    if not m:
        raise SystemExit(f"table {name} not found")
    return rows(m.group(1))


# ---- CELLS.md: one dict per paired cell ------------------------------------------------------
GOOD_Y, GOOD_X = {"SLOWER", "LARGER"}, {"FASTER", "SMALLER"}
LEVEL = {"EQUIVALENT", "SIMILAR"}


def verdict(cls):
    """K: favours Knotrel, O: favours the other arm, =: level, ?: inconclusive, n: no class."""
    return ("K" if cls in GOOD_Y else "O" if cls in GOOD_X else "=" if cls in LEVEL
            else "?" if cls == "INCONCLUSIVE" else "n")


CELL, block = {}, None
ALL = []
for line in CELLS.splitlines():
    if line.startswith("## "):
        block, session = line[3:].split(", ")
    elif line.startswith("| ") and block and not line.startswith(("| Cell", "| ---")):
        c = [x.strip() for x in line.strip().strip("|").split(" | ")]
        name, x, y, unit, xm, ym, change, interval, rnds, cov, cls = c[:11]
        d = dict(block=block, session=session, name=name, x=x, y=y, unit=unit, xm=xm, ym=ym,
                 change=change, interval=interval, rounds=rnds, cls=cls)
        ALL.append(d)
        if not cls.startswith("SUPERSEDED"):
            CELL[(block, x, name)] = d


def med(s):
    return float(s.split(" [")[0].replace(",", ""))


def plain(v):
    """Three significant digits, never in exponent form."""
    return f"{float(f'{v:.3g}'):,.0f}" if v >= 1000 else f"{v:.3g}"


def fmt(v):
    if v >= 1e4:
        return f"{v / 1e3:.3g}\\,k"
    if v >= 1e3:
        return f"{v:,.0f}".replace(",", "{,}")
    return f"{v:.3g}"


# ---- cross-check: the class counts of the report equal a recount of CELLS.md -----------------
PAIRS = [("G1", "N4J-CY"), ("G1", "PG-CTE"), ("G1", "PG-BFS"), ("G1-R", "N4J-CY"),
         ("G1-R", "PG-CTE"), ("G1-R", "PG-BFS"), ("G2", "PG-CTE-U"), ("G3", "N4J-GDS")]
totals = {}
for r in gen_table("group-classes")[1:]:
    b, arm, _, classes, n = r
    t = Counter()
    for item in classes.split(", "):
        k, v = item.rsplit(" ", 1)
        t[verdict(k)] += int(v)
    assert sum(t.values()) == int(n)
    totals[(b, arm)] = t
for b, arm in PAIRS:
    # The report leaves whole superseded windows out of group-classes; so does CELL.
    t = Counter(verdict(d["cls"]) for d in ALL
                if d["block"] == b and d["x"] == arm and not d["cls"].startswith("SUPERSEDED ("))
    assert t == totals[(b, arm)], (b, arm, t, totals[(b, arm)])
favour_other = sum(totals[p]["O"] for p in PAIRS)
assert favour_other == 142, favour_other

# ---- Table 2: counts per topic and pair ------------------------------------------------------
KEYS = "KO=?n"
TOPICS = {"Queries only": "Queries only, latency", "Updates": "Updates, commit latency",
          "Moderate mixed": "Moderate mixed, latency", "High mixed": "High mixed, answered/s and latency",
          "Memory": "Steady memory", "CPU": "CPU per request"}
summary = gen_table("summary")
T1_PAIRS = [("G1", "N4J-CY"), ("G1", "PG-CTE"), ("G1", "PG-BFS"), ("G1-R", "N4J-CY"),
            ("G1-R", "PG-CTE"), ("G2", "PG-CTE-U"), ("G3", "N4J-GDS")]
for i, (b, arm) in enumerate(T1_PAIRS):
    assert summary[0][i + 1].startswith(f"{b}: {arm} vs"), summary[0][i + 1]


def counts(t):
    k, o, e, q, n = (t[c] for c in KEYS)
    if not k + o + e + q:
        return rf"\nocell{{{n}}}"
    return rf"\cnt{{{k}}}{{{o}}}{{{e}}}{{{q}}}{{{n}}}"


body = []
for r in summary[1:]:
    label = next(v for k, v in TOPICS.items() if r[0].startswith(f"**{k}"))
    cols = []
    for c in r[1:]:
        if c == "not measured":
            cols.append(r"\notrun")
        else:
            m = re.match(r"K (\d+) · O (\d+) · = (\d+) · \? (\d+) · n (\d+)", c)
            cols.append(counts(dict(zip(KEYS, map(int, m.groups())))))
    body.append(f"{label} & " + " & ".join(cols) + r" \\")
body.append(r"\midrule")
body.append("All cells of the pair & " + " & ".join(counts(totals[p]) for p in T1_PAIRS) + r" \\")
T1 = "\n".join(body) + "\n"

# ---- Table 3: absolute medians per dataset ---------------------------------------------------
MARK = {"K": r"\kbetter", "O": r"\obetter", "=": r"\level", "?": r"\unclear", "n": r"\noclass"}
DATA = [("G1", "sparse-d4-10000", "sparse-4, 10k"), ("G1", "sparse-d4-100000", "sparse-4, 100k"),
        ("G1", "sparse-d4-1000000", "sparse-4, 1M"), ("G1", "sparse-d16-100000", "sparse-16, 100k"),
        ("G1", "hub-100000", "hub, 100k"), ("G1", "hub-1000000", "hub, 1M"),
        ("G1", "ring-100000", "ring, 100k"), ("G1", "fragmented-100000", "fragmented, 100k"),
        ("G1-R", "snap-amazon", "com-Amazon"), ("G1-R", "snap-roadpa-1m", "roadNet-PA, 1M")]


def group(b, ds, cell, arms):
    ds_cells = [CELL[(b, a, f"{ds} {cell}")] for a in arms]
    assert len({d["ym"] for d in ds_cells}) == 1
    return [fmt(med(ds_cells[0]["ym"]))] + [
        fmt(med(d["xm"])) + MARK[verdict(d["cls"])] for d in ds_cells]


mh = {(r[2], r[3]): r for r in gen_table("mh-context")[1:]}
body = []
for b, ds, label in DATA:
    if ds == "snap-amazon":
        body.append(r"\midrule")
    offered = fmt(float(mh[(ds, "K-CF-D")][4].replace(",", "")))
    cols = (group(b, ds, "R16 - throughput_ok_per_s", ["N4J-CY", "PG-BFS", "PG-CTE"])
            + group(b, ds, "M3 Q+s latency_p50_us", ["N4J-CY", "PG-CTE"]) + [offered]
            + group(b, ds, "MH - throughput_ok_per_s", ["N4J-CY", "PG-CTE"]))
    body.append(f"{label} & " + " & ".join(cols) + r" \\")
T2 = "\n".join(body) + "\n"

# ---- Table 4: load, restart, first answer on the 1M graphs -----------------------------------
ARMS3 = ["PG-L", "PG-U", "N4J", "K-D", "K-M"]
body = []
imp = {}
for table, title, scale in (("import-ready", "Load to ready (s)", 1),
                            ("import-restart", "Restart to ready (s)", 1),
                            ("import-first-query", "First answer (ms)", 1000)):
    t = gen_table(table)
    for r in t[1:]:
        for a, v in zip(t[0][1:], r[1:]):
            imp[(table, r[0], a)] = float(v) * scale
    for ds, short in (("sparse-d4-1000000", "sparse-4"), ("hub-1000000", "hub")):
        vals = [plain(imp[(table, ds, a)]) for a in ARMS3]
        if table == "import-restart":
            vals[-1] = r"\textit{n/a}"  # K-M keeps nothing: the report calls it not comparable
        body.append(f"{title if short == 'sparse-4' else ''} & {short} & " + " & ".join(vals) + r" \\")
T3 = "\n".join(body) + "\n"

# ---- Numbers used in the text ----------------------------------------------------------------
NUM = []  # (macro, tex value, plain value, file, where)


def num(name, value, file, where, tex=None):
    NUM.append((name, tex or str(value), str(value), file, where))


def quote(name, pattern, text, file, where, tex=None):
    """A number read from a sentence or table row of the source; the match must be unique."""
    found = {m if isinstance(m, str) else m[0] for m in re.findall(pattern, text)}
    if len(found) != 1:
        raise SystemExit(f"{name}: {len(found)} distinct matches for {pattern!r}")
    v = found.pop()
    num(name, v, file, where, (tex or (lambda s: s.replace(",", "{,}")))(v))


def cell(name, b, arm, key, side, how=fmt):
    d = CELL[(b, arm, key)]
    who = arm if side == "x" else d["y"]
    v = med(d[side + "m"])
    num(name, f"{v:g}", "report/CELLS.md",
        f"{b}, {d['session']}: `{key}`, {arm} vs {d['y']}, {who} median, class {d['cls']}", how(v))


def table1(name, topic, col, idx=None, rx=None):
    r = next(r for r in summary if r[0].startswith(f"**{topic}"))
    text = r[col + 1]
    v = re.search(rx, text).group(1)
    num(name, v, "report/REPORT.md", f"1.1, summary table: {topic}, {summary[0][col + 1]}", v.replace(",", "{,}"))


R, C, P = "report/REPORT.md", "report/CELLS.md", "PLAN.md"
quote("nPrefer", r"\| prefer <arm> \| (\d+) \|", REPORT, R, "1.2, statement counts")
quote("nPreferRef", r"\| prefer reference \| (\d+) \|", REPORT, R, "1.2, statement counts")
quote("nMixed", r"\| mixed results \| (\d+) \|", REPORT, R, "1.2, statement counts")
quote("nInsufficient", r"\| insufficient evidence \| (\d+) \|", REPORT, R, "1.2, statement counts")
num("nStatements", int(NUM[0][2]) + int(NUM[1][2]) + int(NUM[2][2]) + int(NUM[3][2]), R, "1.2, sum of the statement counts")
num("nFavourOther", favour_other, R, "4, paired cells per block, arm pair and class: FASTER + SMALLER, block K excluded; equals the rows of Appendix B")
num("nFavourNeo", totals[("G1", "N4J-CY")]["O"], R, "4, group-classes: G1 N4J-CY FASTER + SMALLER")
num("nFavourPG", sum(totals[p]["O"] for p in PAIRS if p[1].startswith("PG")), R, "4, group-classes: FASTER + SMALLER over PG-CTE, PG-BFS (G1, G1-R) and PG-CTE-U (G2)")
quote("nNeoMH", r"\| G1 \| N4J-CY \| MH \| FASTER \| unexplained \| (\d+) \|", REPORT, R, "6, count by arm, stage and result")
quote("nCells", r"\| paired cells, all inputs \| (\d+) \|", REPORT, R, "1.3, completeness", lambda s: f"{int(s):,}".replace(",", "{,}"))
quote("nWrong", r"Wrong answers over every arm, round and stage: \*\*(\d+)\*\*", REPORT, R, "3, correctness")
quote("nImport", r"Block I import units: \*\*(\d+)\*\*", REPORT, R, "3, correctness")
quote("hoursUsed", r"Formal time used when the measurements closed: \*\*([\d.]+) h", REPORT, R, "1.3, formal time")
quote("nWindows", r"\| \*\*total\*\* \| (\d+) \|", REPORT, R, "1.3, formal time")
# ranges of the published summary table: median, lowest and highest factor
for macro, topic, col in (("qNeo", "Queries only", 0), ("qCte", "Queries only", 1), ("qBfs", "Queries only", 2),
                          ("cpuNeo", "CPU", 0), ("memNeo", "Memory", 0), ("mixNeo", "Moderate mixed", 0),
                          ("updNeo", "Updates", 0), ("updCte", "Updates", 1), ("updU", "Updates", 5),
                          ("qGds", "Queries only", 6), ("mixU", "Moderate mixed", 5)):
    table1(macro + "Med", topic, col, rx=r"; ×([\d.,]+) \(")
    table1(macro + "Lo", topic, col, rx=r"\(×([\d.,]+) to")
    table1(macro + "Hi", topic, col, rx=r"to ×([\d.,]+), ")
for macro, topic, col, k in (("mixNeoK", "Moderate mixed", 0, "K"), ("mixNeoO", "Moderate mixed", 0, "O"),
                             ("mixCteK", "Moderate mixed", 1, "K"), ("mixCteO", "Moderate mixed", 1, "O"),
                             ("updNeoK", "Updates", 0, "K"), ("updCteK", "Updates", 1, "K"),
                             ("updCteO", "Updates", 1, "O"),
                             ("mhNeoK", "High mixed", 0, "K"), ("mhNeoO", "High mixed", 0, "O"),
                             ("qNeoK", "Queries only", 0, "K"), ("qNeoO", "Queries only", 0, "O"),
                             ("qBfsO", "Queries only", 2, "O")):
    table1(macro, topic, col, rx=rf"\b{k} (\d+) ·")
# single cells
F, S = "fragmented-100000", "sparse-d4-100000"
cell("roneK", "G1", "N4J-CY", f"{S} R1 Q+s latency_p50_us", "y")
cell("roneNeo", "G1", "N4J-CY", f"{S} R1 Q+s latency_p50_us", "x")
cell("roneCte", "G1", "PG-CTE", f"{S} R1 Q+s latency_p50_us", "x")
cell("fragMoneK", "G1", "N4J-CY", f"{F} M1 Q+s latency_p50_us", "y")
cell("fragMoneNeo", "G1", "N4J-CY", f"{F} M1 Q+s latency_p50_us", "x")
cell("fragMoneCte", "G1", "PG-CTE", f"{F} M1 Q+s latency_p50_us", "x")
cell("fragRsK", "G1", "PG-CTE", f"{F} R16 Q+s latency_p50_us", "y")
cell("fragRsCte", "G1", "PG-CTE", f"{F} R16 Q+s latency_p50_us", "x")
cell("fragRsBfs", "G1", "PG-BFS", f"{F} R16 Q+s latency_p50_us", "x")
cell("fragMH", "G1", "PG-CTE", f"{F} MH - throughput_ok_per_s", "x")
cell("fragMHK", "G1", "PG-CTE", f"{F} MH - throughput_ok_per_s", "y")
cell("updK", "G1", "N4J-CY", f"{S} U-B1 update latency_p50_us", "y", lambda v: f"{v / 1e3:.2f}")
cell("updNeo", "G1", "N4J-CY", f"{S} U-B1 update latency_p50_us", "x", lambda v: f"{v / 1e3:.2f}")
cell("updCte", "G1", "PG-CTE", f"{S} U-B1 update latency_p50_us", "x", lambda v: f"{v / 1e3:.2f}")
for ds, tag in ((S, "S"), ("hub-100000", "H")):
    cell(f"gthrRsK{tag}", "G3", "N4J-GDS", f"{ds} R16 - throughput_ok_per_s", "y")
    cell(f"gthrRsGds{tag}", "G3", "N4J-GDS", f"{ds} R16 - throughput_ok_per_s", "x")
    cell(f"gthrLagK{tag}", "G3", "N4J-GDS", f"{ds} M1 - lag_p50_ms", "y")
    cell(f"gthrLagGds{tag}", "G3", "N4J-GDS", f"{ds} M1 - lag_p50_ms", "x")
for ds, tag in ((S, "S"), ("hub-100000", "H")):
    cell(f"gtwoK{tag}", "G2", "PG-CTE-U", f"{ds} M1 Q+s latency_p50_us", "y")
    cell(f"gtwoPg{tag}", "G2", "PG-CTE-U", f"{ds} M1 Q+s latency_p50_us", "x")
# high mixed load: share answered by Knotrel over the generated graphs
gen = [d for b, d, _ in DATA if b == "G1"]
share = {d: float(mh[(d, "K-CF-D")][5]) for d in gen}
low = sorted(share.values())
num("mhShareLo", low[0], R, "6.1, high mixed load table: K-CF-D answered %, lowest of the generated graphs (sparse-d4-100000)")
num("mhShareHiSix", low[5], R, "6.1, high mixed load table: K-CF-D answered %, sixth lowest of the eight generated graphs (hub-1000000)")
num("mhShareM", share["sparse-d4-1000000"], R, "6.1, high mixed load table: K-CF-D, sparse-d4-1000000")
six = [d for d in gen if share[d] <= low[5]]
assert all(mh[(d, a)][8].startswith("0/") for d in six for a in ("K-CF-D", "N4J-CY"))  # no CLIENT_LIMITED round
num("mhShareNeoLo", min(float(mh[(d, "N4J-CY")][5]) for d in six), R, "6.1, high mixed load table: N4J-CY answered %, lowest of those six graphs")
vals = sorted(float(mh[(d, "K-CF-D")][6 + 1].replace(",", "")) for d in six)
num("mhKLo", vals[0], R, "6.1, high mixed load table: K-CF-D correct/s, lowest of those six graphs", fmt(vals[0]))
num("mhKHi", vals[-1], R, "6.1, high mixed load table: K-CF-D correct/s, highest of those six graphs", fmt(vals[-1]))
# commit-rate test: update requests counted per round in the evidence package (scripts/mh_counts.py),
# against the commits/s of one writer (stage U-B1) in the same round
E = "scripts/mh-updates.json (evidence package)"
UPD = json.loads((ROOT / "scripts/mh-updates.json").read_text())["graphs"]
cap, sig3 = [], lambda v: float(f"{v:.3g}")
for ds, rs in UPD.items():
    r, one = mh[(ds, "K-CF-D")], median(x["one_writer_updates_per_s"] for x in rs)
    # the counts must reproduce the published medians
    assert sig3(median(x["requests"] / x["seconds"] for x in rs)) == float(r[4].replace(",", "")), ds
    assert sig3(median(x["ok"] / x["seconds"] for x in rs)) == float(r[7].replace(",", "")), ds
    assert sig3(one) == med(CELL[(r[1], "N4J-CY", f"{ds} U-B1 - update_ops_per_s")]["ym"]), ds
    cap.append((ds, median(x["updates"] / x["seconds"] for x in rs), median(x["updates_ok"] / x["seconds"] for x in rs), one,
                [x["updates_ok"] / x["seconds"] / x["one_writer_updates_per_s"] for x in rs]))
assert len(cap) == len([k for k in mh if k[1] == "K-CF-D"]) == 11
over = [c for c in cap if c[1] > c[3] * 1.05]
under = [c for c in cap if c not in over]
lost = lambda x: x["requests"] - x["ok"]
assert all(c[1] < c[3] for c in under) and all(lost(x) for c in over for x in UPD[c[0]])
assert [(c[0], x["round"]) for c in under for x in UPD[c[0]] if lost(x)] == [("ring-100000", 0), ("snap-roadpa-1m", 0)]
num("capOver", {7: "seven"}[len(over)], E, "graphs whose offered updates/s exceed one writer's commits/s (medians)")
num("capUnder", {4: "four"}[len(under)], E, "the other graphs")
num("capRounds", str(sum(len(c[4]) for c in over)), E, "rounds on the graphs above the rate")
num("capRatioLo", f"{min(min(c[4]) for c in over):.2f}", E, "completed updates/s over one writer's commits/s of the same round, lowest round of those graphs")
num("capRatioHi", f"{max(max(c[4]) for c in over):.2f}", E, "the same, highest round")
num("capOneLo", f"{min(c[3] for c in cap):.0f}", E, "one writer's commits/s (U-B1), lowest median of the eleven graphs; equal to report/CELLS.md, `U-B1 - update_ops_per_s`")
num("capOneHi", f"{max(c[3] for c in cap):.0f}", E, "the same, highest")
num("capDoneLo", f"{min(c[2] for c in over):.0f}", E, "completed updates/s, lowest median of the graphs above the rate")
num("capDoneHi", f"{max(c[2] for c in over):.0f}", E, "the same, highest")
ring0, road0 = UPD["ring-100000"][0], UPD["snap-roadpa-1m"][0]
num("ringLost", f"{100 * lost(ring0) / ring0['requests']:.1f}", E, "ring-100000, round 0: % of requests not sent or skipped")
num("roadLost", f"{100 * lost(road0) / road0['requests']:.1f}", E, "snap-roadpa-1m, round 0: % of requests not sent or skipped")
num("ringOne", f"{ring0['one_writer_updates_per_s']:.0f}", E, "ring-100000, round 0: one writer's commits/s")
num("ringOff", f"{ring0['updates'] / ring0['seconds']:.0f}", E, "ring-100000, round 0: offered updates/s")
sp = [x["ok"] / x["seconds"] for x in UPD[S]]
num("spMH", fmt(sig3(median(sp))), E, "sparse-d4-100000: correct requests/s, median; equal to report/REPORT.md, 6.1")
num("spMHLo", f"{min(sp):,.0f}", E, "the same, lowest round")
num("spMHHi", f"{max(sp):,.0f}", E, "the same, highest round")
cell("memMH", "G2", "PG-CTE-U", f"{S} MH - throughput_ok_per_s", "y")
FIG = "% Generated by scripts/generate.py: offered and completed updates/s, in units of 100.\n" + "".join(
    f"\\cappoint{{{'over' if c in over else 'under'}}}{{{c[1] / 100:.3f}}}{{{c[2] / 100:.3f}}}\n" for c in cap)
for name, table, ds, arm in (("loadHubK", "import-ready", "hub-1000000", "K-D"), ("loadHubU", "import-ready", "hub-1000000", "PG-U"),
                             ("loadHubL", "import-ready", "hub-1000000", "PG-L"),
                             ("loadSpK", "import-ready", "sparse-d4-1000000", "K-D"), ("loadSpU", "import-ready", "sparse-d4-1000000", "PG-U"),
                             ("restHubK", "import-restart", "hub-1000000", "K-D"), ("restHubL", "import-restart", "hub-1000000", "PG-L")):
    num(name, f"{imp[(table, ds, arm)]:.3g}", R, f"5.1, {table}: {ds}, {arm}")
quote("kdSlowerPG", r"slower than both PostgreSQL arms \(PG-L, PG-U\) on \*\*(\d) of 8\*\*", REPORT, R, "5.1, load sentence")
for arm, macro in (("K-CF-D", "flushK"), ("PG-CTE", "flushPg"), ("N4J-CY", "flushNeo")):
    quote(macro, rf"\| {arm}[^|]*\| `[\w-]+` \| [\d ]+ \| [\d ]+ \| ([\d.]+) \|", ATTENDED, "s1/ATTENDED-2026-12-20.md", "flush check table, ratio of F_FULLFSYNC calls to commits (non-formal)")
k = {(r[1], r[2]): r for r in gen_table("ranges")[1:] if r[0] == "K"}
for ds, tag in (("ring-100000", "Ring"), ("sparse-d4-100000", "Sparse"), ("hub-100000", "Hub")):
    num(f"blk{tag}Bfs", k[(ds, "K-BFS-D")][4], R, f"8, operating ranges: K, {ds}, cells favouring K-BFS-D")
    num(f"blk{tag}Cf", k[(ds, "K-BFS-D")][5], R, f"8, operating ranges: K, {ds}, cells favouring K-CF-D")
# protocol constants
for name, pat, where in (("inflight", r"at most (256) requests in flight", "8.1"), ("conns", r"at most (64)\s+connections", "8.1"),
                         ("covSix", r"coverage of at least 95 % \(([\d.]+) %\)", "11.3"), ("covEight", r"`\[d\(1\), d\(8\)\]` \(([\d.]+) %\)", "11.3")):
    quote(name, pat, PLAN, P, where)

macros = "% Generated by scripts/generate.py: do not edit.\n" + "".join(
    f"\\newcommand{{\\{n}}}{{{t}}}\n" for n, t, *_ in NUM)
assert len({n for n, *_ in NUM}) == len(NUM)
assert all(re.fullmatch(r"[A-Za-z]+", n) for n, *_ in NUM)

text = "".join(p.read_text() for p in sorted((ROOT / "sections").glob("*.tex")))
used = [n for n in NUM if re.search(rf"\\{n[0]}(?![A-Za-z])", text)]
base = f"https://github.com/knotrel/knotrel-benchmarks/blob/{COMMIT}/{CAMPAIGN}/"
md = [f"""# Where every number comes from

Generated by `scripts/generate.py`; do not edit. Source: `knotrel-benchmarks` at commit
`{COMMIT}`, directory [`{CAMPAIGN}`]({base}). "report/REPORT.md, 1.1" means section 1.1 of
that file. The analysis JSON files are in the evidence package, not in the repository, where
`report/ANALYSES.json` holds only their hashes, so the tables are built from the published `REPORT.md` and `CELLS.md`.

The script recounts every class from `CELLS.md` and stops if the counts differ from `REPORT.md`.

## Tables

| Table | Built from |
| --- | --- |
| 2 (counts) | report/REPORT.md, 1.1 summary table; last row: section 4, "Paired cells per block, arm pair and class" |
| 3 (medians) | report/CELLS.md, cells `R16 - throughput_ok_per_s`, `M3 Q+s latency_p50_us`, `MH - throughput_ok_per_s`; offered rate: report/REPORT.md, 6.1 |
| Figure: commit ceiling | scripts/mh-updates.json: update requests offered and answered per round, counted in the evidence package by scripts/mh_counts.py; the script checks that the same counts give the published medians |
| 4 (load) | report/REPORT.md, 5.1, tables of time to ready, restart to ready and first answer |

## Numbers in the text

| Macro | Value | File | Section or cell |
| --- | --- | --- | --- |
"""]
md += [f"| `\\{n}` | {v} | {f} | {w} |\n" for n, _, v, f, w in used]
md.append("\n## Constants written directly in the text\n\n" + (ROOT / "scripts/constants.md").read_text())

out = {"generated/table-counts.tex": T1, "generated/table-medians.tex": T2,
       "generated/table-load.tex": T3, "generated/figure-cap.tex": FIG, "generated/numbers.tex": macros, "NUMBERS.md": "".join(md)}
stale = [p for p, t in out.items() if not (ROOT / p).exists() or (ROOT / p).read_text() != t]
if "--check" in sys.argv:
    sys.exit(f"out of date: {stale}" if stale else 0)
for p, t in out.items():
    (ROOT / p).write_text(t)
print(f"{len(used)} of {len(NUM)} macros used; wrote {len(stale)} changed file(s)")
