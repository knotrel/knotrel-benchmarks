#!/usr/bin/env python3
"""Second, plain-Python oracle for the #15 comparison (PLAN 10.1, 17 step 1).

    xcomp_oracle_crosscheck.py trace --dataset DIR/<id> --trace FILE [--out FILE]
    xcomp_oracle_crosscheck.py obs   --dataset DIR/<id> --trace FILE --obs DIR [--out FILE]
    xcomp_oracle_crosscheck.py import  --dataset DIR/<id> --download FILE.gz [--out FILE]
    xcomp_oracle_crosscheck.py restore --dataset DIR/<id> --trace FILE [--out FILE]

It shares no code with ``crates/xcomp``. It uses adjacency sets, breadth-first search and
union–find only, and replays histories step by step. It is quadratic where the Rust oracle is
not, so it is meant for the 10k datasets and short functional observations.

``trace`` checks the dataset and the trace from their files alone:
- both CSV hashes and the dataset statistics (components, largest component, bridges);
- the long-distance threshold, as max(q75 of BFS distances from the trace's threshold sources, 5).
  This only checks bounds: the sources are not repeated here;
- every pool query: ``Q+s``/``Q+l`` connected, below or at least the threshold, and negative
  classes disconnected with the right sides of the largest component (``Q-ss`` only, when no
  component is uniquely largest);
- every open-stage query: its class holds on the pristine graph (pool queries) or on the state
  reached by the stage's earlier updates in trace order (dynamic queries); a ``Q-br`` pair is an
  edge cut earlier in the stage; and the updates are valid in sequence;
- the expected answer of every ``pool`` and ``sequence`` operation, replayed;
- that every ``cycle`` stage returns the graph to the pristine state, and that every update is
  valid in sequence (no link of a present edge, no cut of an absent one).

``obs`` re-derives, from the raw records of one observation, every count the Rust oracle wrote in
``checks/<stage>.json``: correct, wrong and ambiguous, plus stale where a ``--lag-ms`` bound was
used, and intermediate (protocol r5, PLAN 10.3: an answer that differs from both agreeing states
but equals a state some valid linearization of the recorded intervals gives; see ``witness``). It
replays the acknowledged and sent orders with plain BFS, and compares the final export. It exits 1
on any disagreement.

``import`` (real-world graphs, protocol revision r4) recomputes an imported dataset from its
download alone, with Python's own gzip: the strict parse and its counts, the published-count
verdicts, the subgraph rule of ``REVISION-r4.md`` 1.1, that ``idmap.csv`` is a bijection from the
kept source ids, the three canonical files byte for byte (through their SHA-256), and every
statistic of ``dataset.json``. The identifier draw itself is not repeated: any bijection preserves
the graph, and the files are frozen by hash. Linear time; about 1 GB of memory for ``web-Google``.

``restore`` streams a trace of a real-world graph and checks the restore rule on every stage: no
update names an edge outside the real graph, a link only restores an edge cut earlier in the
stage, and at most 4 096 cuts are outstanding.
"""

from __future__ import annotations

import argparse
import bisect
import gzip
import hashlib
import json
import re
import struct
import sys
from collections import Counter, deque
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cli_paths import confined, confined_directory  # noqa: E402

Edge = Tuple[int, int]
REC = struct.Struct("<IBBHQQQ")
OUTCOMES = ["ok", "error", "timeout", "not_sent", "skipped", "mismatch"]


def canon(a: int, b: int) -> Edge:
    return (a, b) if a < b else (b, a)


def load_dataset(d: Path) -> Tuple[List[int], Set[Edge], Dict[str, Any]]:
    meta = json.loads((d / "dataset.json").read_text())
    for f, key in (("nodes.csv", "nodes_csv_sha256"), ("edges.csv", "edges_csv_sha256")):
        if hashlib.sha256((d / f).read_bytes()).hexdigest() != meta[key]:
            raise SystemExit(f"{f}: hash differs from dataset.json")
    nodes = [int(x) for x in (d / "nodes.csv").read_text().split()]
    edges = {canon(*map(int, ln.split(","))) for ln in (d / "edges.csv").read_text().split()}
    return nodes, edges, meta


def load_trace(p: Path) -> Tuple[Dict[str, Any], Dict[str, Tuple[Dict[str, Any], List[Dict[str, Any]]]]]:
    lines = p.read_text().splitlines()
    header, stages, cur = json.loads(lines[0]), {}, None
    for ln in lines[1:]:
        j = json.loads(ln)
        if "stage" in j and "kind" in j:
            cur = j["stage"]
            stages[cur] = (j, [])
        else:
            stages[cur][1].append(j)
    return header, stages


class Adj:
    """Adjacency sets with BFS."""

    def __init__(self, nodes: Iterable[int], edges: Iterable[Edge]):
        self.adj: Dict[int, Set[int]] = {v: set() for v in nodes}
        for a, b in edges:
            self.adj[a].add(b)
            self.adj[b].add(a)

    def has(self, a: int, b: int) -> bool:
        return b in self.adj[a]

    def apply(self, kind: str, a: int, b: int) -> bool:
        """Applies one update; False if it is invalid in sequence."""
        if kind == "l":
            if b in self.adj[a]:
                return False
            self.adj[a].add(b)
            self.adj[b].add(a)
        else:
            if b not in self.adj[a]:
                return False
            self.adj[a].discard(b)
            self.adj[b].discard(a)
        return True

    def dist(self, a: int, b: int) -> Optional[int]:
        if a == b:
            return 0
        seen, q = {a: 0}, deque([a])
        while q:
            v = q.popleft()
            for w in self.adj[v]:
                if w not in seen:
                    seen[w] = seen[v] + 1
                    if w == b:
                        return seen[w]
                    q.append(w)
        return None

    def component(self, a: int) -> Set[int]:
        seen, st = {a}, [a]
        while st:
            v = st.pop()
            for w in self.adj[v]:
                if w not in seen:
                    seen.add(w)
                    st.append(w)
        return seen

    def components(self) -> List[Set[int]]:
        left, out = set(self.adj), []
        while left:
            c = self.component(next(iter(left)))
            left -= c
            out.append(c)
        return out

    def bridges(self) -> int:
        """Bridges by iterative low-link (simple graph)."""
        disc: Dict[int, int] = {}
        low: Dict[int, int] = {}
        count, t = 0, 0
        for root in self.adj:
            if root in disc:
                continue
            disc[root] = low[root] = t
            t += 1
            stack = [(root, None, iter(self.adj[root]))]
            while stack:
                v, parent, it = stack[-1]
                w = next(it, None)
                if w is None:
                    stack.pop()
                    if parent is not None:
                        low[parent] = min(low[parent], low[v])
                        if low[v] > disc[parent]:
                            count += 1
                    continue
                if w == parent:
                    continue
                if w in disc:
                    low[v] = min(low[v], disc[w])
                else:
                    disc[w] = low[w] = t
                    t += 1
                    stack.append((w, v, iter(self.adj[w])))
        return count


def check_trace(dataset: Path, trace: Path) -> Dict[str, Any]:
    nodes, edges, meta = load_dataset(dataset)
    header, stages = load_trace(trace)
    problems: List[str] = []
    g = Adj(nodes, edges)
    comps = sorted(g.components(), key=len, reverse=True)
    st = meta["stats"]
    if len(comps) != st["components"] or len(comps[0]) != st["largest_component"]:
        problems.append(f"components {len(comps)}/{len(comps[0])} vs {st['components']}/{st['largest_component']}")
    if g.bridges() != st["bridges"]:
        problems.append(f"bridges {g.bridges()} vs {st['bridges']}")
    # A unique largest component, or none (e.g. `fragmented`: equal blocks; every negative is Q-ss).
    giant = comps[0] if len(comps) == 1 or len(comps[0]) > len(comps[1]) else set()
    th = header["long_threshold"]
    if th < 5:
        problems.append(f"long_threshold {th} below 5")
    counts: Counter = Counter()
    for name, (sh, ops) in stages.items():
        if sh["kind"] == "pool":
            for o in ops:
                a, b = o["q"]
                d = g.dist(a, b)
                c = o["c"]
                counts[c] += 1
                ok = {"Q+s": d is not None and d < th, "Q+l": d is not None and d >= th,
                      "Q-l>s": d is None and a in giant and b not in giant,
                      "Q-s>l": d is None and b in giant and a not in giant,
                      "Q-ss": d is None and a not in giant and b not in giant}.get(c)
                if not ok:
                    problems.append(f"{name}: {c} ({a},{b}) distance {d}")
                if o.get("x") is not None and o["x"] != (d is not None):
                    problems.append(f"{name}: expected answer of ({a},{b}) is {o['x']}")
        elif sh["kind"] in ("cycle", "sequence"):
            h = Adj(nodes, edges)
            for i, o in enumerate(ops):
                for k, s, t in o.get("u") or []:
                    if not h.apply(k, s, t):
                        problems.append(f"{name}[{i}]: invalid update {k} {s} {t}")
                if o.get("q") and o.get("x") is not None:
                    if (h.dist(*o["q"]) is not None) != o["x"]:
                        problems.append(f"{name}[{i}]: expected answer differs")
            if sh["kind"] == "cycle":
                if {canon(a, b) for a in h.adj for b in h.adj[a]} != edges:
                    problems.append(f"{name}: a full cycle does not return to the pristine graph")
        elif sh["kind"] == "open":
            # Pool queries are labelled on the pristine graph; dynamic ones (ring negatives, Q-br)
            # on the state reached by the stage's earlier updates in trace order. Either must hold.
            # Q-br has no fixed answer (a later relink can reconnect the pair): its pair must be an
            # edge cut earlier in the stage, and its answers are checked through S_low/S_high.
            h = Adj(nodes, edges)
            cut: Set[Edge] = set()
            for i, o in enumerate(ops):
                for k, s_, t_ in o.get("u") or []:
                    if not h.apply(k, s_, t_):
                        problems.append(f"{name}[{i}]: invalid update {k} {s_} {t_}")
                    if k == "c":
                        cut.add(canon(s_, t_))
                c = o.get("c")
                if o.get("q") and c == "Q-br" and canon(*o["q"]) not in cut:
                    problems.append(f"{name}[{i}]: Q-br {o['q']} is not an edge cut earlier in the stage")
                elif o.get("q") and c in ("Q+s", "Q+l", "Q-l>s", "Q-s>l", "Q-ss"):
                    pos = c.startswith("Q+")
                    if (g.dist(*o["q"]) is not None) != pos and (h.dist(*o["q"]) is not None) != pos:
                        problems.append(f"{name}[{i}]: {c} {o['q']} matches neither the pristine nor the trace-order state")
    return {"dataset": meta["id"], "trace": str(trace), "pool_queries": dict(counts), "problems": problems[:50],
            "problem_count": len(problems)}


def records(p: Path) -> List[Tuple[int, ...]]:
    raw = p.read_bytes()
    if raw[:8] != b"XCREC1\0\0":
        raise SystemExit(f"{p}: not an xcomp record file")
    return [REC.unpack_from(raw, i) for i in range(8, len(raw), 32)]


def replay_answers(nodes: Sequence[int], edges: Set[Edge], events: List[Tuple[int, List[Tuple[str, int, int]]]],
                   queries: List[Tuple[int, int, int]]) -> List[bool]:
    """Answers of ``(a, b, prefix)`` queries: connectivity after the first ``prefix`` events."""
    order = sorted(range(len(queries)), key=lambda i: queries[i][2])
    out = [False] * len(queries)
    g = Adj(nodes, edges)
    applied = 0
    for i in order:
        a, b, p = queries[i]
        while applied < p:
            for k, s, t in events[applied][1]:
                g.apply(k, s, t)
            applied += 1
        out[i] = g.dist(a, b) is not None
    return out


WITNESS_MAX_OPTIONAL = 12
WITNESS_MAX_QUERIES = 2000

Interval = Tuple[int, Optional[int], int, List[Tuple[str, int, int]]]  # sent, done or None, op, updates


def witness(nodes: Sequence[int], edges: Set[Edge], intervals: List[Interval], s: int, d: int,
            a: int, b: int, answer: bool) -> str:
    """Protocol r5 (PLAN 10.3): ``found`` if a state some linearization admits gives ``answer``.

    The query takes effect at one instant t in (s, d); each update at one instant in (sent, done),
    or, with an uncertain outcome (done None), after sent or never. For a t: acknowledged updates
    done before t are in, updates sent after t are out, the others are optional. Included updates
    apply in acknowledgement order, then optional ones in send order; an invalid sequence is not
    admissible. No freshness lag is used. Returns ``found``, ``none`` or ``unsearched`` (limit).

    Written apart from the Rust search: the state at each candidate t is rebuilt from the pristine
    graph, and the candidate instants are the midpoints between every recorded time in (s, d).
    """
    if d <= s:
        return "none"
    times = sorted({s, d} | {x for iv in intervals for x in (iv[0], iv[1]) if x is not None and s < x < d})
    unsearched = False
    for lo, hi in zip(times, times[1:]):
        t = (lo + hi) / 2
        must = sorted((iv for iv in intervals if iv[1] is not None and iv[1] < t), key=lambda iv: (iv[1], iv[2]))
        opt = sorted((iv for iv in intervals if iv[0] < t and (iv[1] is None or iv[1] > t)),
                     key=lambda iv: (iv[0], iv[2]))
        if len(opt) > WITNESS_MAX_OPTIONAL:
            unsearched = True
            continue
        for mask in range(1 << len(opt)):
            g = Adj(nodes, edges)
            ok = all(g.apply(k, x, y) for iv in must for k, x, y in iv[3])
            for j, iv in enumerate(opt):
                if ok and mask >> j & 1:
                    ok = all(g.apply(k, x, y) for k, x, y in iv[3])
            if ok and (g.dist(a, b) is not None) == answer:
                return "found"
    return "unsearched" if unsearched else "none"


def check_obs(dataset: Path, trace: Path, obs: Path) -> Dict[str, Any]:
    nodes, edges, _ = load_dataset(dataset)
    header, stages = load_trace(trace)
    plan = json.loads((obs / "plan.json").read_text())
    disagreements, report = [], {}
    for ps in plan["stages"]:
        name, ts = ps["name"], ps["trace_stage"]
        sh, ops = stages[ts]
        chk = json.loads((obs / "checks" / f"{name}.json").read_text())
        rec_path = obs / "load" / f"{name}.rec"
        if sh["kind"] not in ("open",) or not rec_path.exists():
            continue
        recs = records(rec_path)
        hist: List[Tuple[Dict[str, Any], List[Tuple[int, ...]]]] = []
        if ps["mode"] == "backlog":
            hist.append((stages["L-backlog"][1], records(obs / "load" / "L-backlog.rec")))
        acked, sent, intervals = [], [], []
        for hops, hrecs in hist + [(ops, recs)]:
            for r in hrecs:
                o = hops[r[0]]
                if not o.get("u"):
                    continue
                outcome = OUTCOMES[r[1]]
                if outcome == "ok":
                    acked.append((r[6], r[0], o["u"]))
                if outcome in ("ok", "timeout", "mismatch"):
                    sent.append((r[5], r[0], o["u"]))
                    intervals.append((r[5], r[6] if outcome == "ok" else None, r[0], o["u"]))
        acked.sort(key=lambda x: (x[0], x[1]))
        sent.sort(key=lambda x: (x[0], x[1]))
        at, st = [x[0] for x in acked], [x[0] for x in sent]
        bound = None
        stale_bounds = json.loads((obs / "observation.json").read_text()).get("stale_bound_ms") or {}
        if name in stale_bounds:
            bound = int(stale_bounds[name] * 1e6)
        qs = [(r, ops[r[0]]) for r in recs if ops[r[0]].get("q") and OUTCOMES[r[1]] == "ok" and r[2] & 4]
        lowq, highq, olderq = [], [], []
        for r, o in qs:
            a, b = o["q"]
            p_low = bisect.bisect_left(at, r[5])
            lowq.append((a, b, p_low))
            highq.append((a, b, bisect.bisect_left(st, r[6])))
            if bound is not None:
                p_lag = bisect.bisect_left(at, max(0, r[5] - bound))
                olderq.append([(a, b, p) for p in range(p_lag, p_low)])
        low = replay_answers(nodes, edges, [(x[0], x[2]) for x in acked], lowq)
        high = replay_answers(nodes, edges, [(x[0], x[2]) for x in sent], highq)
        flat = [q for group in olderq for q in group]
        older_ans = replay_answers(nodes, edges, [(x[0], x[2]) for x in acked], flat) if flat else []
        suspects = sorted((i for i in range(len(qs)) if low[i] == high[i] and bool(qs[i][0][2] & 2) != high[i]),
                          key=lambda i: (qs[i][0][5], i))
        found: Dict[int, str] = {i: "unsearched" for i in suspects[WITNESS_MAX_QUERIES:]}
        for i in suspects[:WITNESS_MAX_QUERIES]:
            r, o = qs[i]
            found[i] = witness(nodes, edges, intervals, r[5], r[6], o["q"][0], o["q"][1], bool(r[2] & 2))
        counts: Dict[str, Counter] = {}
        k = 0
        for i, (r, o) in enumerate(qs):
            ans = bool(r[2] & 2)
            c = counts.setdefault(o.get("c") or "", Counter())
            c["answered"] += 1
            olds = older_ans[k:k + len(olderq[i])] if bound is not None else []
            k += len(olderq[i]) if bound is not None else 0
            if low[i] != high[i]:
                c["ambiguous"] += 1
            elif ans == high[i]:
                c["correct"] += 1
            elif found.get(i) == "found":
                c["intermediate"] += 1
            elif ans in olds:
                c["stale"] += 1
            else:
                c["wrong"] += 1
                c["wrong_unsearched"] += found.get(i) == "unsearched"
        for cls, c in counts.items():
            rust = chk["classes"].get(cls, {})
            for key in ("answered", "correct", "wrong", "ambiguous", "stale", "intermediate", "wrong_unsearched"):
                if rust.get(key, 0) != c[key]:
                    disagreements.append(f"{name} {cls} {key}: python {c[key]} rust {rust.get(key, 0)}")
        report[name] = {cls: dict(c) for cls, c in counts.items()}
    return {"obs": str(obs), "stages": report, "disagreements": disagreements}


# ------------------------------------------------------------------ real-world graphs (r4)

DIGITS = re.compile(r"[0-9]+\Z")


def _bfs_order(adj: List[List[int]], src: int, limit: Optional[int] = None) -> Tuple[List[int], List[int]]:
    """BFS order and distances from ``src``, neighbours in list order (ascending)."""
    dist = [-1] * len(adj)
    dist[src] = 0
    order = [src]
    head = 0
    while head < len(order) and (limit is None or len(order) < limit):
        v = order[head]
        head += 1
        for w in adj[v]:
            if dist[w] < 0:
                dist[w] = dist[v] + 1
                order.append(w)
    return order, dist


def _labels(adj: List[List[int]]) -> Tuple[List[int], Dict[int, int]]:
    """Component label of each index (its smallest index) and the size of each label."""
    label = [-1] * len(adj)
    sizes: Dict[int, int] = {}
    for s in range(len(adj)):
        if label[s] >= 0:
            continue
        label[s] = s
        st, size = [s], 0
        while st:
            v = st.pop()
            size += 1
            for w in adj[v]:
                if label[w] < 0:
                    label[w] = s
                    st.append(w)
        sizes[s] = size
    return label, sizes


def _bridge_count(adj: List[List[int]]) -> int:
    n = len(adj)
    disc = [-1] * n
    low = [0] * n
    t = count = 0
    for root in range(n):
        if disc[root] >= 0:
            continue
        disc[root] = low[root] = t
        t += 1
        stack = [(root, -1, 0)]
        while stack:
            v, parent, i = stack[-1]
            if i < len(adj[v]):
                stack[-1] = (v, parent, i + 1)
                w = adj[v][i]
                if w == parent:
                    continue
                if disc[w] >= 0:
                    low[v] = min(low[v], disc[w])
                else:
                    disc[w] = low[w] = t
                    t += 1
                    stack.append((w, v, 0))
            else:
                stack.pop()
                if parent >= 0:
                    low[parent] = min(low[parent], low[v])
                    if low[v] > disc[parent]:
                        count += 1
    return count


def _stats(adj: List[List[int]], m: int) -> Dict[str, Any]:
    """The statistics of ``Stats::of`` recomputed (same definitions, independent code)."""
    n = len(adj)
    label, sizes = _labels(adj)
    comp = sorted(sizes.values(), reverse=True)
    hist: List[List[int]] = []
    for s in comp:
        if hist and hist[-1][0] == s:
            hist[-1][1] += 1
        else:
            hist.append([s, 1])
    deg = sorted(len(a) for a in adj)
    q = lambda p: deg[min(int(p * n), n - 1)]  # noqa: E731
    buckets: List[List[int]] = []
    for d in deg:
        lo = 0 if d == 0 else 1 << (d.bit_length() - 1)
        if buckets and buckets[-1][0] == lo:
            buckets[-1][1] += 1
        else:
            buckets.append([lo, 1])
    # Double sweep from the smallest index of the largest component (the last label among equal
    # sizes, as the Rust oracle picks it), then from the last node of that BFS order.
    best = max(sizes.values())
    start = max(lbl for lbl, s in sizes.items() if s == best)
    order, _ = _bfs_order(adj, start)
    order2, dist2 = _bfs_order(adj, order[-1])
    return {"nodes": n, "edges": m, "components": len(comp), "largest_component": comp[0],
            "component_size_histogram": hist, "degree_min": deg[0], "degree_p50": q(0.5),
            "degree_p99": q(0.99), "degree_max": deg[-1], "degree_log2_buckets": buckets,
            "bridges": _bridge_count(adj), "diameter_lower_bound": dist2[order2[-1]]}


def check_import(dataset: Path, download: Path) -> Dict[str, Any]:
    """Recomputes an imported dataset (REVISION-r4.md section 3) from the download alone."""
    meta = json.loads((dataset / "dataset.json").read_text())
    problems: List[str] = []
    raw = download.read_bytes()
    if hashlib.sha256(raw).hexdigest() != meta["source"]["sha256"] or len(raw) != meta["source"]["bytes"]:
        problems.append("download: size or SHA-256 differs from dataset.json")
    text = gzip.decompress(raw)
    if hashlib.sha256(text).hexdigest() != meta["source"]["decompressed_sha256"]:
        problems.append("decompressed SHA-256 differs")
    comments = data = loops = 0
    pairs: Set[int] = set()
    named: Set[int] = set()
    kept_lines = 0
    for i, ln in enumerate(text.decode("ascii").splitlines()):
        if ln.startswith("#"):
            comments += 1
            continue
        tok = ln.split()
        if len(tok) != 2 or not DIGITS.match(tok[0]) or not DIGITS.match(tok[1]):
            raise SystemExit(f"{download}: line {i + 1} is not two non-negative integers")
        u, v = int(tok[0]), int(tok[1])
        data += 1
        named.add(u)
        named.add(v)
        if u == v:
            loops += 1
            continue
        kept_lines += 1
        pairs.add((min(u, v) << 32) | max(u, v))
    mine = {"comment_lines": comments, "data_lines": data, "self_loops": loops,
            "duplicates": kept_lines - len(pairs), "nodes": len(named), "edges": len(pairs)}
    if mine != meta["parse"]:
        problems.append(f"parse counts {mine} vs {meta['parse']}")
    pub = meta["published"]
    nodes_ok = len(named) == pub["nodes"]
    edges_ok = (len(pairs) if pub["edges_kind"] == "undirected" else data) == pub["edges"]
    if (nodes_ok, edges_ok) != (pub["nodes_reproduced"], pub["edges_reproduced"]):
        problems.append("published-count verdicts differ")
    ids = sorted(named)
    del named
    index = {v: i for i, v in enumerate(ids)}
    adj: List[List[int]] = [[] for _ in ids]
    for k in pairs:
        a, b = index[k >> 32], index[k & 0xFFFFFFFF]
        adj[a].append(b)
        adj[b].append(a)
    del pairs, index
    for lst in adj:
        lst.sort()
    sub = meta.get("subgraph")
    if sub:
        label, sizes = _labels(adj)
        best = max(sizes.values())
        roots = [lbl for lbl, s in sizes.items() if s == best]
        root = roots[0]
        outside = len(ids) - best
        order, _ = _bfs_order(adj, root, limit=sub["target_nodes"] - outside)
        keep = [label[v] != root for v in range(len(ids))]
        for v in order[: sub["target_nodes"] - outside]:
            keep[v] = True
        if len(roots) != 1 or outside != sub["outside_largest"]:
            problems.append(f"subgraph: {len(roots)} largest components, {outside} nodes outside")
        new = {}
        for v in range(len(ids)):
            if keep[v]:
                new[v] = len(new)
        adj = [[new[w] for w in adj[v] if keep[w]] for v in range(len(ids)) if keep[v]]
        ids = [ids[v] for v in range(len(keep)) if keep[v]]
    # The id map must be a bijection from the kept source ids onto nodes.csv.
    idmap = [tuple(map(int, ln.split(","))) for ln in (dataset / "idmap.csv").read_text().split()]
    if [s for s, _ in idmap] != ids:
        problems.append("idmap.csv: source ids differ from the recomputed node set")
    ext = [e for _, e in idmap]
    if len(set(ext)) != len(ext) or min(ext) < 1 or max(ext) >= 1 << 63:
        problems.append("idmap.csv: external ids not distinct or out of range")
    files = {"idmap.csv": "".join(f"{s},{e}\n" for s, e in idmap),
             "nodes.csv": "".join(f"{e}\n" for e in sorted(ext))}
    edges = sorted((min(ext[a], ext[b]), max(ext[a], ext[b])) for a in range(len(adj)) for b in adj[a] if a < b)
    files["edges.csv"] = "".join(f"{x},{y}\n" for x, y in edges)
    for name, body in files.items():
        key = name.replace(".", "_") + "_sha256"
        if hashlib.sha256(body.encode()).hexdigest() != meta[key]:
            problems.append(f"{name}: recomputed SHA-256 differs from dataset.json")
        if hashlib.sha256((dataset / name).read_bytes()).hexdigest() != meta[key]:
            problems.append(f"{name}: file SHA-256 differs from dataset.json")
    # Statistics on the canonical graph: index = position in nodes.csv.
    order_ext = sorted(ext)
    pos = {e: i for i, e in enumerate(order_ext)}
    cadj: List[List[int]] = [[] for _ in order_ext]
    for x, y in edges:
        cadj[pos[x]].append(pos[y])
        cadj[pos[y]].append(pos[x])
    for lst in cadj:
        lst.sort()
    st = _stats(cadj, len(edges))
    for k, v in st.items():
        if meta["stats"].get(k) != v:
            problems.append(f"stats.{k}: {v} vs {meta['stats'].get(k)}")
    return {"dataset": meta["id"], "download": download.name, "parse": mine,
            "published": {"nodes": nodes_ok, "edges": edges_ok}, "stats": st,
            "problems": problems, "problem_count": len(problems)}


def check_restore(dataset: Path, trace: Path, bound: int = 4096) -> Dict[str, Any]:
    """The restore rule (REVISION-r4.md section 4) on every stage of a trace, streamed."""
    meta = json.loads((dataset / "dataset.json").read_text())
    pristine = set()
    for ln in (dataset / "edges.csv").read_text().split():
        a, b = ln.split(",")
        pristine.add((int(a), int(b)))
    problems: List[str] = []
    per_stage: Dict[str, Dict[str, Any]] = {}
    out: Set[Edge] = set()
    stage = None
    with trace.open() as f:
        header = json.loads(f.readline())
        if header["dataset"]["edges_csv_sha256"] != meta["edges_csv_sha256"]:
            raise SystemExit("trace: not this dataset's trace")
        for ln in f:
            j = json.loads(ln)
            if "stage" in j and "kind" in j:
                stage, out = j["stage"], set()
                per_stage[stage] = {"cuts": 0, "links": 0, "max_outstanding": 0, "counts": j.get("counts", {})}
                continue
            for k, s, t in j.get("u") or []:
                e = (s, t)
                rec = per_stage[stage]
                if e not in pristine:
                    problems.append(f"{stage}: edge {e} outside the real graph")
                if k == "c":
                    if e in out:
                        problems.append(f"{stage}: cut of an absent edge {e}")
                    out.add(e)
                    rec["cuts"] += 1
                else:
                    if e not in out:
                        problems.append(f"{stage}: link of an edge not cut before {e}")
                    out.discard(e)
                    rec["links"] += 1
                rec["max_outstanding"] = max(rec["max_outstanding"], len(out))
                if len(out) > bound:
                    problems.append(f"{stage}: {len(out)} cuts outstanding")
    return {"dataset": meta["id"], "trace": str(trace), "bound": bound, "stages": per_stage,
            "problems": problems[:50], "problem_count": len(problems)}


def main(argv: Optional[Sequence[str]] = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("mode", choices=["trace", "obs", "import", "restore"])
    p.add_argument("--dataset", type=Path, required=True)
    p.add_argument("--trace", type=Path)
    p.add_argument("--download", type=Path)
    p.add_argument("--obs", type=Path)
    p.add_argument("--out", type=Path)
    a = p.parse_args(argv)
    a.dataset = confined_directory(a.dataset, "--dataset")
    a.trace = confined(a.trace, "--trace") if a.trace else None
    a.download = confined(a.download, "--download") if a.download else None
    if a.mode == "import":
        if a.download is None:
            p.error("import needs --download")
    elif a.trace is None:
        p.error(f"{a.mode} needs --trace")
    a.obs = confined_directory(a.obs, "--obs") if a.obs else None
    a.out = confined(a.out, "--out") if a.out else None
    if a.mode == "import":
        res = check_import(a.dataset, a.download)
        bad = res["problem_count"]
    elif a.mode == "restore":
        res = check_restore(a.dataset, a.trace)
        bad = res["problem_count"]
    elif a.mode == "trace":
        res = check_trace(a.dataset, a.trace)
        bad = res["problem_count"]
    else:
        if a.obs is None:
            p.error("obs needs --obs")
        res = check_obs(a.dataset, a.trace, a.obs)
        bad = len(res["disagreements"])
    text = json.dumps(res, indent=2)
    if a.out:
        a.out.write_text(text + "\n")
    print(text if bad else json.dumps({k: v for k, v in res.items() if k not in ("stages",)}))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
