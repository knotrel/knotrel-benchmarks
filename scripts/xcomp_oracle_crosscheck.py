#!/usr/bin/env python3
"""Second, plain-Python oracle for the #15 comparison (PLAN 10.1, 17 step 1).

    xcomp_oracle_crosscheck.py trace --dataset DIR/<id> --trace FILE [--out FILE]
    xcomp_oracle_crosscheck.py obs   --dataset DIR/<id> --trace FILE --obs DIR [--out FILE]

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
used. It replays the acknowledged and sent orders with plain BFS, and compares the final export.
It exits 1 on any disagreement.
"""

from __future__ import annotations

import argparse
import bisect
import hashlib
import json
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
        acked, sent = [], []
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
            elif ans in olds:
                c["stale"] += 1
            else:
                c["wrong"] += 1
        for cls, c in counts.items():
            rust = chk["classes"].get(cls, {})
            for key in ("answered", "correct", "wrong", "ambiguous", "stale"):
                if rust.get(key, 0) != c[key]:
                    disagreements.append(f"{name} {cls} {key}: python {c[key]} rust {rust.get(key, 0)}")
        report[name] = {cls: dict(c) for cls, c in counts.items()}
    return {"obs": str(obs), "stages": report, "disagreements": disagreements}


def main(argv: Optional[Sequence[str]] = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("mode", choices=["trace", "obs"])
    p.add_argument("--dataset", type=Path, required=True)
    p.add_argument("--trace", type=Path, required=True)
    p.add_argument("--obs", type=Path)
    p.add_argument("--out", type=Path)
    a = p.parse_args(argv)
    a.dataset = confined_directory(a.dataset, "--dataset")
    a.trace = confined(a.trace, "--trace")
    a.obs = confined_directory(a.obs, "--obs") if a.obs else None
    a.out = confined(a.out, "--out") if a.out else None
    if a.mode == "trace":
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
