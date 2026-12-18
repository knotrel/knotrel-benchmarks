#!/usr/bin/env python3
"""NON-FORMAL exploration of knotrel-benchmarks#15 (PLAN.md sections 5.3, 5.4 and 17, step 2).

Selects the PostgreSQL and Neo4j query strategies on tiny (10k-node) datasets and checks that every
arm's product starts and answers correctly. Nothing here is a measurement of the campaign: timings
are client round trips through Python drivers at one client, on a shared host, without the window
rules. They serve only to compare strategies *within* one product and to evaluate the preregistered
PG-BFS criterion (PLAN.md 5.3).

Phases (each waits for a quiet host first and holds the host lock directory while it runs):

- ``gen``: deterministic datasets (five topologies, 10k nodes) and query sets per class, labelled by a
  plain BFS oracle (this file; it shares no code with knotrel-core).
- ``pg``: PostgreSQL 18.7, P1 (recursive CTE) and P2 (PL/pgSQL bidirectional BFS): answers against the
  oracle, latency per class, ``EXPLAIN (ANALYZE, BUFFERS)`` of P1 per class, ``wal_sync_method`` check.
- ``neo4j``: Neo4j Community 2026.11.0, S1 (SHORTEST 1), S2 (ANY), S3 (shortestPath): answers,
  latency per class, ``PROFILE`` operators; GDS WCC refresh timing (project, write, drop).
- ``g3``: PostgreSQL (logical) -> feeder 1.7.0 -> Knotrel source-managed: initial sync, answers, visibility lag.
- ``updates``: link, cut and batch paths of PostgreSQL, Neo4j (and the GDS mutate refresh) and Knotrel
  checked against the oracle (affected rows, counters, final edge set, answers).
- ``knotrel``: Knotrel 1.7.0 release binary, cluster-forest and compact-bfs, durable and standalone:
  engine and mode as reported, load, answers, latency per class, and durable restart recovery.

Usage: ``explore.py --tools DIR --work DIR --out DIR {gen,pg,neo4j,knotrel,all}`` with the venv's
Python (psycopg 3 and the official neo4j driver). Time per phase: a few minutes.
"""

from __future__ import annotations

import argparse
import collections
import http.client
import json
import os
import random
import re
import shutil
import statistics
import subprocess
import sys
import time
from pathlib import Path

SEED = 1518
N = 10_000
TOPOLOGIES = ('sparse-d4', 'sparse-d16', 'ring', 'hub', 'fragmented')
CLASSES = ('Q+s', 'Q+l', 'Q-')
PER_CLASS = 200
WARMUP = 30
LOCK = Path('/Users/rt/workspace/knotrel/evidence/.qualification-host.lock')
BUSY = re.compile(r'(^|/)(cargo|rustc|cargo-clippy|clippy-driver|xcodebuild|swift-frontend)( |$)|'
                  r'knotrel-server|run_window_|run_v1[0-9]+q_|knotrel-pg-feeder')


# ---------------------------------------------------------------- host quietness and lock

def busy_processes() -> list[str]:
    """Command lines of build or benchmark processes, matched on the program and its arguments.

    Shells are skipped (a shell's command line can quote these names without running them), and so
    are this process and its ancestors."""
    rows = []
    for ln in subprocess.run(['ps', '-axo', 'pid=,ppid=,comm=,args='], capture_output=True, text=True).stdout.splitlines():
        parts = ln.split(None, 3)
        if len(parts) == 4:
            rows.append((int(parts[0]), int(parts[1]), parts[2], parts[3]))
    parent = {pid: ppid for pid, ppid, _, _ in rows}
    mine, pid = set(), os.getpid()
    while pid and pid not in mine:
        mine.add(pid)
        pid = parent.get(pid, 0)
    return [args[:120] for pid, _, comm, args in rows
            if pid not in mine and os.path.basename(comm).lstrip('-') not in ('zsh', 'bash', 'sh')
            and BUSY.search(args)]


def quiet(max_wait_s: int = 1800, max_load: float = 3.0) -> dict:
    """Wait until the 1-minute load is below ``max_load`` and no build or benchmark process runs.

    Returns the reading that passed; raises SystemExit after ``max_wait_s`` (the phase does not run)."""
    start = time.time()
    while True:
        load1 = os.getloadavg()[0]
        busy = busy_processes()
        if load1 < max_load and not busy:
            return {'load1': round(load1, 2), 'waited_s': int(time.time() - start)}
        if time.time() - start > max_wait_s:
            raise SystemExit(f'host not quiet after {max_wait_s} s: load {load1:.2f}, busy {busy[:3]}')
        time.sleep(30)


class HostLock:
    """The host lock of PLAN.md section 15: an atomic mkdir; never removed if held by someone else."""

    def __init__(self, phase: str):
        self.phase = phase

    def __enter__(self):
        try:
            LOCK.mkdir(parents=False)
        except FileExistsError:
            raise SystemExit(f'host lock held: {LOCK} -> {(LOCK / "owner.json").read_text() if (LOCK / "owner.json").exists() else "?"}')
        (LOCK / 'owner.json').write_text(json.dumps({'campaign': 'ext-connectivity-v1.7.0', 'what': f'non-formal exploration: {self.phase}',
                                                     'pid': os.getpid(), 'start': time.strftime('%Y-%m-%dT%H:%M:%S%z')}))
        return self

    def __exit__(self, *exc):
        (LOCK / 'owner.json').unlink(missing_ok=True)
        LOCK.rmdir()


# ---------------------------------------------------------------- datasets and oracle

def generate(topology: str, n: int, seed: int):
    """Return (ids, edges) with random 63-bit ids and edges (s, t), s < t, simple and loop-free."""
    rng = random.Random(f'{seed}:{topology}:{n}')
    ids = rng.sample(range(1, 2 ** 63), n)
    pairs: set[tuple[int, int]] = set()

    def add(i: int, j: int):
        if i != j:
            pairs.add((min(i, j), max(i, j)))

    if topology in ('sparse-d4', 'sparse-d16'):
        m = n * (2 if topology == 'sparse-d4' else 8)
        while len(pairs) < m:
            add(rng.randrange(n), rng.randrange(n))
    elif topology == 'ring':
        for i in range(n):
            add(i, (i + 1) % n)
    elif topology == 'hub':
        # Chung-Lu: expected degree w_i ~ i^(-1/(gamma-1)), gamma 2.2, mean 8, capped at sqrt(2m).
        gamma, mean = 2.2, 8.0
        w = [(i + 1) ** (-1.0 / (gamma - 1)) for i in range(n)]
        scale = mean * n / sum(w)
        m = int(mean * n / 2)
        cap = (2 * m) ** 0.5
        w = [min(x * scale, cap) for x in w]
        cum, total = [], 0.0
        for x in w:
            total += x
            cum.append(total)
        import bisect
        while len(pairs) < m:
            add(bisect.bisect(cum, rng.random() * total), bisect.bisect(cum, rng.random() * total))
    elif topology == 'fragmented':
        size = 100
        for c in range(n // size):
            base = c * size
            for k in range(1, size):  # random spanning tree
                add(base + k, base + rng.randrange(k))
            extra = 0
            while extra < size // 2:
                before = len(pairs)
                add(base + rng.randrange(size), base + rng.randrange(size))
                extra += len(pairs) > before
    else:
        raise ValueError(topology)
    edges = sorted((min(ids[i], ids[j]), max(ids[i], ids[j])) for i, j in pairs)
    return ids, edges


class Oracle:
    """Adjacency sets with BFS; components by repeated BFS. Independent of every product."""

    def __init__(self, ids, edges):
        self.adj = {v: set() for v in ids}
        for s, t in edges:
            self.adj[s].add(t)
            self.adj[t].add(s)
        self.comp = {}
        for v in ids:
            if v not in self.comp:
                for u in self.bfs(v):
                    self.comp[u] = v

    def bfs(self, src):
        dist = {src: 0}
        queue = collections.deque([src])
        while queue:
            v = queue.popleft()
            for u in self.adj[v]:
                if u not in dist:
                    dist[u] = dist[v] + 1
                    queue.append(u)
        return dist

    def connected(self, a, b):
        return self.comp[a] == self.comp[b]

    def stats(self):
        sizes = collections.Counter(collections.Counter(self.comp.values()).values())
        degrees = sorted(len(x) for x in self.adj.values())
        largest = max(collections.Counter(self.comp.values()).values())
        q = lambda p: degrees[min(len(degrees) - 1, int(p * len(degrees)))]
        return {'nodes': len(self.adj), 'edges': sum(degrees) // 2, 'components': sum(sizes.values()),
                'largest_component': largest, 'degree_min': degrees[0], 'degree_p50': q(0.5), 'degree_p99': q(0.99),
                'degree_max': degrees[-1], 'component_sizes_top': sorted(sizes.items(), key=lambda x: -x[0])[:5]}


def queries(oracle: Oracle, ids, seed: int, topology: str):
    """PER_CLASS pairs per class: Q+s (distance <= 4), Q+l (top quartile of sampled distances in the
    largest component), Q- (different components). A class that cannot exist is empty, and recorded."""
    rng = random.Random(f'{seed}:{topology}:queries')
    by_comp = collections.defaultdict(list)
    for v, c in oracle.comp.items():
        by_comp[c].append(v)
    giant = max(by_comp.values(), key=len)
    out = {k: [] for k in CLASSES}
    # Distance samples from a few sources in the giant component define the long-distance threshold.
    samples, sources = [], [rng.choice(giant) for _ in range(20)]
    dists = {s: oracle.bfs(s) for s in sources}
    for s in sources:
        samples.extend(dists[s].values())
    threshold = sorted(samples)[int(0.75 * len(samples))]
    for s in sources:
        d = dists[s]
        near = [v for v, x in d.items() if 1 <= x <= 4]
        far = [v for v, x in d.items() if x >= max(threshold, 5)]
        for _ in range(PER_CLASS // len(sources)):
            if near:
                out['Q+s'].append((s, rng.choice(near), True))
            if far:
                out['Q+l'].append((s, rng.choice(far), True))
    if len(by_comp) > 1:
        # Endpoints are drawn uniformly over nodes, not over components, so the share of isolated
        # endpoints equals their share of nodes instead of dominating the class (review finding 1).
        # Outside the fragmented topology one endpoint is in the giant component. The order of the
        # two endpoints is randomized, because a search from the small side ends at once while a
        # search from the giant side does not (exploration finding E3); the order is reported as
        # two sub-classes in the formal analysis.
        nodes = list(oracle.comp)
        while len(out['Q-']) < PER_CLASS:
            u = rng.choice(giant) if topology != 'fragmented' else rng.choice(nodes)
            v = rng.choice(nodes)
            if oracle.comp[u] == oracle.comp[v]:
                continue
            out['Q-'].append((u, v, False) if rng.random() < 0.5 else (v, u, False))
    for k in out:
        rng.shuffle(out[k])
        out[k] = out[k][:PER_CLASS]
    return out, threshold


def phase_gen(args):
    meta = {}
    for topo in TOPOLOGIES:
        ids, edges = generate(topo, N, SEED)
        o = Oracle(ids, edges)
        qs, threshold = queries(o, ids, SEED, topo)
        d = args.work / 'datasets' / topo
        d.mkdir(parents=True, exist_ok=True)
        (d / 'nodes.csv').write_text(''.join(f'{v}\n' for v in sorted(ids)))
        (d / 'edges.csv').write_text(''.join(f'{s},{t}\n' for s, t in edges))
        (d / 'queries.json').write_text(json.dumps(qs))
        meta[topo] = {**o.stats(), 'long_distance_threshold': threshold, 'queries': {k: len(v) for k, v in qs.items()}}
        print(topo, meta[topo], flush=True)
    (args.out / 'datasets.json').write_text(json.dumps(meta, indent=2))


def load_dataset(args, topo):
    d = args.work / 'datasets' / topo
    return d, json.loads((d / 'queries.json').read_text())


def summarize(lat_s, answers, expected):
    lat = sorted(x * 1e6 for x in lat_s)
    q = lambda p: round(lat[min(len(lat) - 1, int(p * len(lat)))], 1)
    wrong = sum(a != e for a, e in zip(answers, expected))
    return {'n': len(lat), 'p50_us': q(0.5), 'p95_us': q(0.95), 'p99_us': q(0.99), 'max_us': round(lat[-1], 1),
            'mean_us': round(statistics.fmean(lat), 1), 'wrong': wrong}


def run_class(fn, pairs):
    """WARMUP untimed calls, then each pair once at one client; returns (latencies, answers)."""
    for a, b, _ in pairs[:WARMUP]:
        fn(a, b)
    lat, ans = [], []
    for a, b, _ in pairs:
        t0 = time.perf_counter()
        r = fn(a, b)
        lat.append(time.perf_counter() - t0)
        ans.append(bool(r))
    return lat, ans


# ---------------------------------------------------------------- PostgreSQL

def clean_env():
    """The caller's environment without KNOTREL_* variables, so that only the arm's file configures a
    Knotrel process (the server rejects unknown KNOTREL_* names; review finding 16)."""
    return {k: v for k, v in os.environ.items() if not k.startswith('KNOTREL_')}


def phase_pg(args):
    import psycopg
    pgbin = args.tools / 'postgres-app-2.9.7-18/x/Postgres.app/Contents/Versions/18/bin'
    cfg = args.config / 'postgresql'
    data = args.work / 'pg'
    if data.exists():
        shutil.rmtree(data)  # exploration scratch cluster, regenerated every run (not evidence)
    subprocess.run([pgbin / 'initdb', '-D', data, '-U', 'postgres', '--auth=trust', '-E', 'UTF8', '--no-locale'],
                   check=True, capture_output=True)
    shutil.copy(cfg / 'postgresql-common.conf', data / 'common.conf')
    shutil.copy(cfg / 'postgresql-g1.conf', data / 'group.conf')
    with open(data / 'postgresql.conf', 'a') as f:
        f.write("\ninclude 'common.conf'\ninclude 'group.conf'\n")
    subprocess.run([pgbin / 'pg_ctl', '-D', data, '-l', data / 'server.log', '-w', 'start'], check=True, capture_output=True)
    out = {'version': None, 'settings': {}, 'topologies': {}}
    try:
        base = 'host=127.0.0.1 port=55432 user=postgres'
        with psycopg.connect(base + ' dbname=postgres', autocommit=True) as c:
            out['version'] = c.execute('select version()').fetchone()[0]
            for s in ('wal_sync_method', 'fsync', 'synchronous_commit', 'shared_buffers', 'jit', 'work_mem'):
                out['settings'][s] = c.execute(f'show {s}').fetchone()[0]
        p1 = (cfg / 'query-p1.sql').read_text()
        p1 = '\n'.join(ln for ln in p1.splitlines() if not ln.startswith('--')).replace('$1', '%s').replace('$2', '%s')
        for topo in TOPOLOGIES:
            d, qs = load_dataset(args, topo)
            db = topo.replace('-', '_')
            with psycopg.connect(base + ' dbname=postgres', autocommit=True) as c:
                c.execute(f'create database {db}')
            with psycopg.connect(base + f' dbname={db}', autocommit=True) as c:
                c.execute((cfg / 'schema-g1.sql').read_text())
                c.execute((cfg / 'function-p2.sql').read_text())
                t0 = time.time()
                with c.cursor().copy('copy nodes (id) from stdin') as cp:
                    cp.write((d / 'nodes.csv').read_text())
                with c.cursor().copy('copy edges (source, target) from stdin (format csv)') as cp:
                    cp.write((d / 'edges.csv').read_text())
                c.execute((cfg / 'constraints.sql').read_text())
                c.execute('vacuum (analyze) nodes, edges')
                res = {'load_s': round(time.time() - t0, 2), 'P1': {}, 'P2': {}, 'plans_P1': {}}
                c.prepare_threshold = 0
                c.execute("set statement_timeout = '2s'")  # measured session only (REVIEW.md 5)
                for cls in CLASSES:
                    pairs = qs[cls]
                    if not pairs:
                        continue
                    exp = [e for _, _, e in pairs]
                    lat, ans = run_class(lambda a, b: c.execute(p1, (a, b), prepare=True).fetchone()[0], pairs)
                    res['P1'][cls] = summarize(lat, ans, exp)
                    lat, ans = run_class(lambda a, b: c.execute('select connected_bibfs(%s, %s)', (a, b), prepare=True).fetchone()[0], pairs)
                    res['P2'][cls] = summarize(lat, ans, exp)
                    a, b, _ = pairs[0]
                    plan = c.execute('explain (analyze, buffers, costs off) ' + p1.replace('%s', str(a), 1).replace('%s', str(b), 1)).fetchall()
                    res['plans_P1'][cls] = [r[0] for r in plan]
                out['topologies'][topo] = res
                print('pg', topo, {k: {c2: (v['p50_us'], v['wrong']) for c2, v in res[k].items()} for k in ('P1', 'P2')}, flush=True)
    finally:
        subprocess.run([pgbin / 'pg_ctl', '-D', data, '-m', 'fast', 'stop'], capture_output=True)
    out['criterion_pg_bfs'] = pg_bfs_criterion(out)
    (args.out / 'pg.json').write_text(json.dumps(out, indent=2))


def pg_bfs_criterion(out):
    """PLAN.md 5.3: met if P2's median Q+l latency is at most half of P1's on at least 3 of the 5
    topologies at 10k, and every answer of both equals the oracle's."""
    rows, wins, all_correct = {}, 0, True
    for topo, r in out['topologies'].items():
        for k in ('P1', 'P2'):
            all_correct &= all(v['wrong'] == 0 for v in r[k].values())
        if 'Q+l' in r['P1']:
            ratio = r['P2']['Q+l']['p50_us'] / r['P1']['Q+l']['p50_us']
            rows[topo] = round(ratio, 3)
            wins += ratio <= 0.5
    return {'p2_over_p1_median_q_long': rows, 'topologies_with_ratio_at_most_0_5': wins, 'all_answers_correct': all_correct,
            'met': wins >= 3 and all_correct}


# ---------------------------------------------------------------- Neo4j and GDS

def phase_neo4j(args):
    from neo4j import GraphDatabase
    home_src = args.tools / 'neo4j-community-2026.11.0/x/neo4j-community-2026.11.0'
    java = next((args.tools / 'temurin-21.0.13.1/x').glob('*/Contents/Home'))
    cfg = args.config / 'neo4j'
    home = args.work / 'neo4j-home'
    if home.exists():
        shutil.rmtree(home)  # exploration scratch copy of the distribution (not evidence)
    shutil.copytree(home_src, home, symlinks=True)
    shutil.copy(home / 'products/neo4j-graph-data-science-2026.11.0.jar', home / 'plugins/')
    with open(home / 'conf/neo4j.conf', 'a') as f:
        f.write('\n' + (cfg / 'neo4j-overrides.conf').read_text())
    env = {**os.environ, 'JAVA_HOME': str(java), 'NEO4J_HOME': str(home)}
    queries_text = {s: '\n'.join(ln for ln in (cfg / f).read_text().splitlines() if not ln.startswith('//'))
                    for s, f in (('S1', 'query-s1-shortest.cypher'), ('S2', 'query-s2-any.cypher'), ('S3', 'query-s3-shortestpath.cypher'))}
    queries_text = {k: queries_text[k] for k in args.neo4j_order.split(',')}  # run order (warm-up check)
    out = {'topologies': {}}
    for topo in TOPOLOGIES:
        d, qs = load_dataset(args, topo)
        imp = args.work / 'neo4j-import' / topo
        imp.mkdir(parents=True, exist_ok=True)
        (imp / 'nodes.csv').write_text('nodeid:ID(V),id:long\n' + ''.join(f'{v},{v}\n' for v in (d / 'nodes.csv').read_text().split()))
        (imp / 'rels.csv').write_text(':START_ID(V),:END_ID(V)\n' + (d / 'edges.csv').read_text())
        t0 = time.time()
        r = subprocess.run([home / 'bin/neo4j-admin', 'database', 'import', 'full', 'neo4j', '--overwrite-destination',
                            f'--nodes=V={imp / "nodes.csv"}', f'--relationships=E={imp / "rels.csv"}'], env=env, capture_output=True, text=True)
        if r.returncode:
            raise SystemExit(r.stdout[-2000:] + r.stderr[-2000:])
        res = {'import_s': round(time.time() - t0, 2)}
        t0 = time.time()
        subprocess.run([home / 'bin/neo4j', 'start'], env=env, check=True, capture_output=True)
        drv = GraphDatabase.driver('bolt://127.0.0.1:57687', auth=None)
        try:
            for _ in range(240):
                try:
                    drv.verify_connectivity()
                    break
                except Exception:
                    time.sleep(0.5)
            res['start_to_bolt_s'] = round(time.time() - t0, 2)
            with drv.session(database='neo4j') as s:
                if not out.get('version'):
                    out['version'] = s.run('CALL dbms.components() YIELD name, versions, edition RETURN name, versions, edition').data()
                t0 = time.time()
                s.run((cfg / 'schema.cypher').read_text().split('\n', 2)[-1]).consume()
                s.run('CALL db.awaitIndexes(300)').consume()
                res['constraint_s'] = round(time.time() - t0, 2)
                if args.neo4j_prewarm:
                    # Fair comparison: warm every candidate first, then two measured passes in opposite orders.
                    for _ in range(args.neo4j_prewarm):
                        for name, q in queries_text.items():
                            for cls in CLASSES:
                                for x, y, _ in qs[cls][:50]:
                                    s.run(q, a=x, b=y).single()
                    passes = [list(queries_text), list(reversed(queries_text))]
                else:
                    passes = [list(queries_text)]
                for pi, order in enumerate(passes):
                    for name in order:
                        q = queries_text[name]
                        key = name if len(passes) == 1 else f'{name}/pass{pi + 1}'
                        res[key] = {}
                        for cls in CLASSES:
                            pairs = qs[cls]
                            if not pairs:
                                continue
                            lat, ans = run_class(lambda a, b: s.run(q, a=a, b=b).single()[0], pairs)
                            res[key][cls] = summarize(lat, ans, [e for _, _, e in pairs])
                for name in queries_text:
                    if len(passes) > 1:
                        res[name] = {cls: {'p50_us': round((res[f'{name}/pass1'][cls]['p50_us'] + res[f'{name}/pass2'][cls]['p50_us']) / 2, 1),
                                           'wrong': res[f'{name}/pass1'][cls]['wrong'] + res[f'{name}/pass2'][cls]['wrong']}
                                     for cls in res[f'{name}/pass1']}
                    a, b, _ = (qs['Q+l'] or qs['Q+s'])[0]
                    summary = s.run('PROFILE ' + q if not q.startswith('CYPHER') else q.replace('CYPHER 25', 'CYPHER 25 PROFILE', 1), a=a, b=b).consume()
                    res[f'plan_{name}'] = operators(summary.profile)
                # GDS: three full refreshes; times of project, write, drop.
                refresh = []
                for _ in range(3):
                    t = {}
                    t0 = time.time(); s.run("CALL gds.graph.project('g', 'V', {E: {orientation: 'UNDIRECTED'}})").consume(); t['project_s'] = round(time.time() - t0, 3)
                    t0 = time.time(); rr = s.run("CALL gds.wcc.write('g', {writeProperty: 'comp'}) YIELD componentCount RETURN componentCount").single(); t['wcc_write_s'] = round(time.time() - t0, 3)
                    t['components'] = rr[0]
                    t0 = time.time(); s.run("CALL gds.graph.drop('g') YIELD graphName").consume(); t['drop_s'] = round(time.time() - t0, 3)
                    refresh.append(t)
                res['gds_refresh'] = refresh
                res['gds_edition'] = s.run('CALL gds.license.state() YIELD isLicensed, details RETURN isLicensed, details').data()
                lat, ans = run_class(lambda a, b: s.run('MATCH (a:V {id: $a}), (b:V {id: $b}) RETURN a.comp = b.comp', a=a, b=b).single()[0],
                                     qs['Q+l'] or qs['Q+s'])
                res['gds_label_query'] = summarize(lat, ans, [e for _, _, e in (qs['Q+l'] or qs['Q+s'])])
        finally:
            drv.close()
            subprocess.run([home / 'bin/neo4j', 'stop'], env=env, capture_output=True)
        out['topologies'][topo] = res
        print('neo4j', topo, {k: {c2: (v['p50_us'], v['wrong']) for c2, v in res[k].items()} for k in ('S1', 'S2', 'S3')}, flush=True)
    out['order'] = args.neo4j_order
    out['prewarm_rounds'] = args.neo4j_prewarm
    (args.out / f'neo4j-{args.neo4j_order.replace(",", "")}{"-prewarm" if args.neo4j_prewarm else ""}.json').write_text(json.dumps(out, indent=2))


def operators(profile):
    """Operator names of a PROFILE tree, depth first."""
    if not profile:
        return []
    names = [profile.get('operatorType')]
    for child in profile.get('children', []):
        names += operators(child)
    return names


# ---------------------------------------------------------------- Knotrel

class Knotrel:
    def __init__(self, port):
        self.c = http.client.HTTPConnection('127.0.0.1', port, timeout=30)

    def post(self, path, body):
        self.c.request('POST', path, body=json.dumps(body), headers={'Content-Type': 'application/json'})
        r = self.c.getresponse()
        data = r.read()
        return r.status, json.loads(data) if data else None, dict(r.getheaders())

    def get(self, path):
        self.c.request('GET', path)
        r = self.c.getresponse()
        return r.status, json.loads(r.read())

    def connected(self, a, b):
        st, body, _ = self.post('/v1/operations', {'op': 'connected', 'source': str(a), 'target': str(b)})
        if st != 200:
            raise RuntimeError(f'{st} {body}')
        return body['connected']


def phase_knotrel(args):
    binary = next((args.tools / 'knotrel-1.7.0/x').glob('*/knotrel-server'))
    common = dict(ln.split('=', 1) for ln in (args.config / 'knotrel/common.env').read_text().splitlines() if ln and not ln.startswith('#'))
    port = int(common['KNOTREL_ADDR'].rsplit(':', 1)[1])
    arms = {'K-CF-D': 'k-cf-d.env', 'K-BFS-D': 'k-bfs-d.env', 'K-CF-M': 'k-cf-m.env'}
    out = {'binary': str(binary), 'arms': {}}
    for arm, f in arms.items():
        env_arm = dict(ln.split('=', 1) for ln in (args.config / 'knotrel' / f).read_text().splitlines() if ln and not ln.startswith('#'))
        out['arms'][arm] = {}
        for topo in TOPOLOGIES:
            d, qs = load_dataset(args, topo)
            data = args.work / 'knotrel' / arm / topo
            if data.exists():
                shutil.rmtree(data)  # exploration scratch data (not evidence)
            data.mkdir(parents=True)
            env = {**clean_env(), **common, **env_arm}
            if env_arm.get('KNOTREL_MODE') == 'durable':
                env['KNOTREL_DATA_DIR'] = str(data)

            def start():
                p = subprocess.Popen([binary], env=env, stdout=open(data / 'server.log', 'a'), stderr=subprocess.STDOUT)
                t0 = time.time()
                while time.time() - t0 < 60:
                    try:
                        k = Knotrel(port)
                        k.get('/v1/info')
                        return p, k, time.time() - t0
                    except OSError:
                        time.sleep(0.05)
                p.kill()
                raise SystemExit(f'{arm} did not start: ' + (data / 'server.log').read_text()[-2000:])

            p, k, ready = start()
            res = {'ready_s': round(ready, 2)}
            try:
                res['info'] = k.get('/v1/info')[1]
                nodes = (d / 'nodes.csv').read_text().split()
                edges = [ln.split(',') for ln in (d / 'edges.csv').read_text().split()]
                ops = [{'op': 'add_node', 'node': v} for v in nodes] + [{'op': 'link', 'source': s, 'target': t} for s, t in edges]
                t0 = time.time()
                for i in range(0, len(ops), 1024):
                    st, body, _ = k.post('/v1/batch', {'operations': ops[i:i + 1024]})
                    if st != 200 or any('error' in r.get('result', '') for r in body['results']):
                        raise SystemExit(f'{arm} load failed: {st} {str(body)[:300]}')
                res['load_s'] = round(time.time() - t0, 2)
                st, stats = k.get('/v1/stats')
                res['stats_after_load'] = stats
                for cls in CLASSES:
                    pairs = qs[cls]
                    if pairs:
                        lat, ans = run_class(k.connected, pairs)
                        res[cls] = summarize(lat, ans, [e for _, _, e in pairs])
            finally:
                p.terminate()
                p.wait(30)
            if env_arm.get('KNOTREL_MODE') == 'durable':
                p, k, ready = start()
                try:
                    pairs = qs['Q+l'] or qs['Q+s']
                    ans = [k.connected(a, b) for a, b, _ in pairs[:50]]
                    res['restart'] = {'ready_s': round(ready, 2), 'wrong_after_restart': sum(a != e for a, (_, _, e) in zip(ans, pairs))}
                finally:
                    p.terminate()
                    p.wait(30)
            out['arms'][arm][topo] = res
            print('knotrel', arm, topo, {c2: (res[c2]['p50_us'], res[c2]['wrong']) for c2 in CLASSES if c2 in res}, res.get('restart'), flush=True)
    (args.out / 'knotrel.json').write_text(json.dumps(out, indent=2, default=str))


# ---------------------------------------------------------------- G3 feasibility: PostgreSQL -> feeder -> Knotrel

def phase_g3(args, topo='hub'):
    """PGK-F feasibility on one 10k dataset: initial sync time, answers against the oracle, and the
    visibility lag of 20 marker-edge link/cut pairs (commit return to first answer reflecting it)."""
    import psycopg
    pgbin = args.tools / 'postgres-app-2.9.7-18/x/Postgres.app/Contents/Versions/18/bin'
    feeder = args.tools / 'feeder-1.7.0/src/integrations/postgres-feeder/target/release/knotrel-pg-feeder'
    sqldir = args.tools / 'feeder-1.7.0/src/integrations/postgres-feeder/sql'
    binary = next((args.tools / 'knotrel-1.7.0/x').glob('*/knotrel-server'))
    cfg = args.config
    data = args.work / 'pg-g3'
    if data.exists():
        shutil.rmtree(data)  # exploration scratch cluster (not evidence)
    subprocess.run([pgbin / 'initdb', '-D', data, '-U', 'postgres', '--auth=trust', '-E', 'UTF8', '--no-locale'], check=True, capture_output=True)
    shutil.copy(cfg / 'postgresql/postgresql-common.conf', data / 'common.conf')
    shutil.copy(cfg / 'postgresql/postgresql-g3.conf', data / 'group.conf')
    with open(data / 'postgresql.conf', 'a') as f:
        f.write("\ninclude 'common.conf'\ninclude 'group.conf'\n")
    with open(data / 'pg_hba.conf', 'a') as f:
        f.write('host replication all 127.0.0.1/32 trust\n')
    subprocess.run([pgbin / 'pg_ctl', '-D', data, '-l', data / 'server.log', '-w', 'start'], check=True, capture_output=True)
    d, qs = load_dataset(args, topo)
    procs = []
    out = {'topology': topo}
    try:
        base = 'host=127.0.0.1 port=55432 user=postgres'
        with psycopg.connect(base + ' dbname=postgres', autocommit=True) as c:
            c.execute('create database feed')
        with psycopg.connect(base + ' dbname=feed', autocommit=True) as c:
            c.execute((sqldir / 'schema.sql').read_text())
            c.execute((sqldir / 'publication.sql').read_text())
            c.execute('create role knotrel_feeder login replication')
            c.execute('grant usage on schema knotrel_graph to knotrel_feeder')
            c.execute('grant select on knotrel_graph.nodes, knotrel_graph.edges to knotrel_feeder')
            with c.cursor().copy('copy knotrel_graph.nodes (id, active) from stdin') as cp:
                cp.write(''.join(f'{v}\ttrue\n' for v in (d / 'nodes.csv').read_text().split()))
            with c.cursor().copy('copy knotrel_graph.edges (source, target, enabled) from stdin') as cp:
                cp.write(''.join(f'{ln.replace(",", chr(9))}\ttrue\n' for ln in (d / 'edges.csv').read_text().split()))
            out['server_version'] = c.execute('show server_version').fetchone()[0]
            out['wal_level'] = c.execute('show wal_level').fetchone()[0]
        common = dict(ln.split('=', 1) for ln in (cfg / 'knotrel/common.env').read_text().splitlines() if ln and not ln.startswith('#'))
        arm = dict(ln.split('=', 1) for ln in (cfg / 'knotrel/pgk-f.env').read_text().splitlines() if ln and not ln.startswith('#'))
        port = int(common['KNOTREL_ADDR'].rsplit(':', 1)[1])
        log = open(data / 'knotrel.log', 'w')
        procs.append(subprocess.Popen([binary], env={**clean_env(), **common, **arm}, stdout=log, stderr=subprocess.STDOUT))
        for _ in range(200):
            try:
                k = Knotrel(port)
                k.get('/v1/info')
                break
            except OSError:
                time.sleep(0.05)
        out['info'] = k.get('/v1/info')[1]
        fenv = {**clean_env(), 'KNOTREL_PG_HOST': '127.0.0.1', 'KNOTREL_PG_PORT': '55432',
                'KNOTREL_PG_USER': 'knotrel_feeder', 'KNOTREL_PG_DATABASE': 'feed', 'KNOTREL_URL': f'http://127.0.0.1:{port}', 'RUST_LOG': 'info'}
        chk = subprocess.run([feeder, 'check'], env=fenv, capture_output=True, text=True)
        out['feeder_check'] = {'exit': chk.returncode, 'tail': (chk.stdout + chk.stderr)[-600:]}
        flog = open(data / 'feeder.log', 'w')
        t0 = time.time()
        procs.append(subprocess.Popen([feeder], env=fenv, stdout=flog, stderr=subprocess.STDOUT))
        edges_expected = len((d / 'edges.csv').read_text().split())
        stats = {}
        while time.time() - t0 < 120:
            try:
                st, stats = k.get('/v1/stats')
                if stats.get('edge_count') == edges_expected and stats.get('source_position'):
                    break
            except Exception:
                k = Knotrel(port)
            time.sleep(0.05)
        out['initial_sync_s'] = round(time.time() - t0, 2)
        out['stats_after_sync'] = stats
        res = {}
        for cls in CLASSES:
            pairs = qs[cls]
            if pairs:
                lat, ans = run_class(k.connected, pairs)
                res[cls] = summarize(lat, ans, [e for _, _, e in pairs])
        out['queries'] = res
        # Visibility lag: link then cut an absent edge between a Q- pair, polling every 2 ms.
        lags = []
        with psycopg.connect(base + ' dbname=feed', autocommit=True) as c:
            for a, b, _ in qs['Q-'][:20]:
                s_, t_ = min(a, b), max(a, b)
                for sql, want in (('insert into knotrel_graph.edges (source, target, enabled) values (%s, %s, true)', True),
                                  ('delete from knotrel_graph.edges where source = %s and target = %s', False)):
                    c.execute(sql, (s_, t_))
                    t1 = time.perf_counter()
                    while k.connected(a, b) != want:
                        if time.perf_counter() - t1 > 10:
                            raise SystemExit('change not visible after 10 s')
                        time.sleep(0.002)
                    lags.append((time.perf_counter() - t1) * 1000)
        lags.sort()
        out['visibility_lag_ms'] = {'n': len(lags), 'p50': round(lags[len(lags) // 2], 2), 'max': round(lags[-1], 2), 'min': round(lags[0], 2)}
    finally:
        for p in reversed(procs):
            p.terminate()
            try:
                p.wait(30)
            except subprocess.TimeoutExpired:
                p.kill()
        subprocess.run([pgbin / 'pg_ctl', '-D', data, '-m', 'fast', 'stop'], capture_output=True)
    print('g3', json.dumps({x: out.get(x) for x in ('initial_sync_s', 'visibility_lag_ms', 'feeder_check')})[:600], flush=True)
    print('g3 queries', {c2: (v['p50_us'], v['wrong']) for c2, v in out.get('queries', {}).items()}, flush=True)
    (args.out / 'g3.json').write_text(json.dumps(out, indent=2, default=str))


# ---------------------------------------------------------------- update paths against the oracle

def update_script(d, seed=SEED, n_single=100, n_batched=192, batch=16):
    """A deterministic mix of cuts (of present edges) and links (of absent pairs), s < t, on dataset
    ``d``. The first ``n_single`` operations run one per transaction, the rest in batches of ``batch``
    in which no edge appears twice. Returns (initial edges, ops, batches, final edges, check pairs)."""
    rng = random.Random(f'{seed}:updates')
    ids = [int(v) for v in (d / 'nodes.csv').read_text().split()]
    edges = {tuple(sorted(map(int, ln.split(',')))) for ln in (d / 'edges.csv').read_text().split()}
    initial = set(edges)
    ops, touched = [], set()
    present = sorted(edges)
    while len(ops) < n_single + n_batched:
        if len(ops) == n_single or (len(ops) > n_single and (len(ops) - n_single) % batch == 0):
            touched = set()  # a new batch starts
        if rng.random() < 0.5:
            e = present[rng.randrange(len(present))]
            if e not in edges or e in touched:
                continue
            edges.discard(e)
            ops.append(('cut', *e))
        else:
            e = tuple(sorted(rng.sample(ids, 2)))
            if e in edges or e in touched:
                continue
            edges.add(e)
            ops.append(('link', *e))
        if len(ops) > n_single:
            touched.add(e)
    batches = [ops[i:i + batch] for i in range(n_single, len(ops), batch)]
    pairs = [(s, t) for _, s, t in ops] + [tuple(rng.sample(ids, 2)) for _ in range(200)]
    return ids, initial, ops[:n_single], batches, edges, pairs


def check_answers(oracle, pairs, fn):
    """Number of pairs whose answer differs from the oracle's."""
    return sum(bool(fn(a, b)) != (oracle.comp[a] == oracle.comp[b]) for a, b in pairs)


def phase_updates(args, topo='sparse-d4'):
    """Applies the same update script (single link/cut statements, then batches) to PostgreSQL G1,
    Neo4j (including the GDS mutate refresh) and Knotrel K-CF-M; checks every affected-row or
    update counter, the final edge set where the product can list it, and connectivity answers on
    the touched endpoints and random pairs against an oracle built from the final edge set."""
    import psycopg
    from neo4j import GraphDatabase, Query
    d, _ = load_dataset(args, topo)
    ids, initial, singles, batches, final, pairs = update_script(d)
    oracle = Oracle(ids, final)
    out = {'topology': topo, 'singles': len(singles), 'batches': len(batches), 'batch_size': len(batches[0]),
           'links': sum(o[0] == 'link' for o in singles) + sum(o[0] == 'link' for b in batches for o in b),
           'check_pairs': len(pairs)}
    # PostgreSQL G1: COPY into bare tables, constraints, VACUUM; single statements; set-based batches.
    pgbin = args.tools / 'postgres-app-2.9.7-18/x/Postgres.app/Contents/Versions/18/bin'
    cfg = args.config / 'postgresql'
    data = args.work / 'pg-updates'
    if data.exists():
        shutil.rmtree(data)  # exploration scratch cluster (not evidence)
    subprocess.run([pgbin / 'initdb', '-D', data, '-U', 'postgres', '--auth=trust', '-E', 'UTF8', '--no-locale'], check=True, capture_output=True)
    shutil.copy(cfg / 'postgresql-common.conf', data / 'common.conf')
    shutil.copy(cfg / 'postgresql-g1.conf', data / 'group.conf')
    with open(data / 'postgresql.conf', 'a') as f:
        f.write("\ninclude 'common.conf'\ninclude 'group.conf'\n")
    subprocess.run([pgbin / 'pg_ctl', '-D', data, '-l', data / 'server.log', '-w', 'start'], check=True, capture_output=True)
    try:
        with psycopg.connect('host=127.0.0.1 port=55432 user=postgres dbname=postgres', autocommit=True) as c:
            c.execute((cfg / 'schema-g1.sql').read_text())
            with c.cursor().copy('copy nodes (id) from stdin') as cp:
                cp.write(''.join(f'{v}\n' for v in ids))
            with c.cursor().copy('copy edges (source, target) from stdin') as cp:
                cp.write(''.join(f'{s}\t{t}\n' for s, t in sorted(initial)))
            c.execute((cfg / 'constraints.sql').read_text())
            c.execute('vacuum (analyze) nodes, edges')
            c.execute((cfg / 'function-p2.sql').read_text())
            c.execute("set statement_timeout = '2s'")
            bad = 0
            for op, s_, t in singles:
                if op == 'link':
                    bad += c.execute('insert into edges (source, target) values (%s, %s)', (s_, t)).rowcount != 1
                else:
                    bad += c.execute('delete from edges where source = %s and target = %s', (s_, t)).rowcount != 1
            for b in batches:
                L = [o for o in b if o[0] == 'link']
                C = [o for o in b if o[0] == 'cut']
                with c.transaction():
                    bad += c.execute('insert into edges (source, target) select * from unnest(%s::bigint[], %s::bigint[])',
                                     ([o[1] for o in L], [o[2] for o in L])).rowcount != len(L)
                    bad += c.execute('delete from edges e using unnest(%s::bigint[], %s::bigint[]) as x(s, t) '
                                     'where e.source = x.s and e.target = x.t', ([o[1] for o in C], [o[2] for o in C])).rowcount != len(C)
            got = {tuple(r) for r in c.execute('select source, target from edges').fetchall()}
            p1 = '\n'.join(ln for ln in (cfg / 'query-p1.sql').read_text().splitlines() if not ln.startswith('--')).replace('$1', '%s').replace('$2', '%s')
            out['PG-G1'] = {'counter_mismatches': bad, 'edge_set_equal': got == final,
                            'wrong_P1': check_answers(oracle, pairs, lambda a, b: c.execute(p1, (a, b)).fetchone()[0]),
                            'wrong_P2': check_answers(oracle, pairs, lambda a, b: c.execute('select connected_bibfs(%s, %s)', (a, b)).fetchone()[0])}
    finally:
        subprocess.run([pgbin / 'pg_ctl', '-D', data, '-m', 'fast', 'stop'], capture_output=True)
    print('updates PG-G1', out['PG-G1'], flush=True)
    # Neo4j: import, single statements, WHEN batches, S1 answers, then GDS mutate on two generations.
    home_src = args.tools / 'neo4j-community-2026.11.0/x/neo4j-community-2026.11.0'
    java = next((args.tools / 'temurin-21.0.13.1/x').glob('*/Contents/Home'))
    ncfg = args.config / 'neo4j'
    home = args.work / 'neo4j-home-updates'
    if home.exists():
        shutil.rmtree(home)  # exploration scratch copy (not evidence)
    shutil.copytree(home_src, home, symlinks=True)
    shutil.copy(home / 'products/neo4j-graph-data-science-2026.11.0.jar', home / 'plugins/')
    with open(home / 'conf/neo4j.conf', 'a') as f:
        f.write('\n' + (ncfg / 'neo4j-overrides.conf').read_text())
    env = {**os.environ, 'JAVA_HOME': str(java), 'NEO4J_HOME': str(home)}
    imp = args.work / 'neo4j-import-updates'
    imp.mkdir(parents=True, exist_ok=True)
    (imp / 'nodes.csv').write_text('nodeid:ID(V),id:long\n' + ''.join(f'{v},{v}\n' for v in ids))
    (imp / 'rels.csv').write_text(':START_ID(V),:END_ID(V)\n' + ''.join(f'{s_},{t}\n' for s_, t in sorted(initial)))
    r = subprocess.run([home / 'bin/neo4j-admin', 'database', 'import', 'full', 'neo4j', '--overwrite-destination',
                        f'--nodes=V={imp / "nodes.csv"}', f'--relationships=E={imp / "rels.csv"}'], env=env, capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(r.stdout[-2000:] + r.stderr[-2000:])
    subprocess.run([home / 'bin/neo4j', 'start'], env=env, check=True, capture_output=True)
    drv = GraphDatabase.driver('bolt://127.0.0.1:57687', auth=None)
    strip = lambda t: '\n'.join(ln for ln in t.splitlines() if not ln.startswith('//'))
    stmts = [x.strip() for x in strip((ncfg / 'updates.cypher').read_text()).split(';') if x.strip()]
    link_q, cut_q, batch_q = stmts
    s1 = strip((ncfg / 'query-s1-shortest.cypher').read_text())
    try:
        for _ in range(240):
            try:
                drv.verify_connectivity()
                break
            except Exception:
                time.sleep(0.5)
        with drv.session(database='neo4j') as s:
            s.run(strip((ncfg / 'schema.cypher').read_text())).consume()
            s.run('CALL db.awaitIndexes(300)').consume()
            bad = 0
            for op, a, b in singles:
                c_ = s.run(link_q if op == 'link' else cut_q, s=a, t=b).consume().counters
                bad += (c_.relationships_created if op == 'link' else c_.relationships_deleted) != 1
            for b in batches:
                c_ = s.run(batch_q, ops=[{'op': o, 's': x, 't': y} for o, x, y in b]).consume().counters
                bad += (c_.relationships_created, c_.relationships_deleted) != (sum(o[0] == 'link' for o in b), sum(o[0] == 'cut' for o in b))
            got = {tuple(sorted((r['s'], r['t']))) for r in s.run('MATCH (a:V)-[:E]->(b:V) RETURN a.id AS s, b.id AS t')}
            res = {'counter_mismatches': bad, 'edge_set_equal': got == final,
                   'wrong_S1': check_answers(oracle, pairs, lambda a, b: s.run(Query(s1, timeout=2.0), a=a, b=b).single()[0])}
            # GDS: generation g1 then g2 (with one more link in between), queried by node property.
            gq = ('MATCH (a:V {id: $a}), (b:V {id: $b}) '
                  'RETURN gds.util.nodeProperty($g, a, "comp") = gds.util.nodeProperty($g, b, "comp") AS connected')
            for g in ('g1', 'g2'):
                s.run("CALL gds.graph.project($g, 'V', {E: {orientation: 'UNDIRECTED'}})", g=g).consume()
                s.run("CALL gds.wcc.mutate($g, {mutateProperty: 'comp'}) YIELD componentCount", g=g).consume()
                res[f'wrong_GDS_{g}'] = check_answers(oracle, pairs, lambda a, b: s.run(gq, g=g, a=a, b=b).single()[0])
            s.run("CALL gds.graph.drop('g1') YIELD graphName").consume()
            res['store_has_comp_property'] = s.run('MATCH (v:V) WHERE v.comp IS NOT NULL RETURN count(v) AS n').single()[0]
            out['N4J'] = res
    finally:
        drv.close()
        subprocess.run([home / 'bin/neo4j', 'stop'], env=env, capture_output=True)
    print('updates N4J', out['N4J'], flush=True)
    # Knotrel K-CF-M: single link/cut operations, then /v1/batch.
    binary = next((args.tools / 'knotrel-1.7.0/x').glob('*/knotrel-server'))
    common = dict(ln.split('=', 1) for ln in (args.config / 'knotrel/common.env').read_text().splitlines() if ln and not ln.startswith('#'))
    arm = dict(ln.split('=', 1) for ln in (args.config / 'knotrel/k-cf-m.env').read_text().splitlines() if ln and not ln.startswith('#'))
    port = int(common['KNOTREL_ADDR'].rsplit(':', 1)[1])
    logp = args.work / 'knotrel-updates.log'
    proc = subprocess.Popen([binary], env={**clean_env(), **common, **arm}, stdout=open(logp, 'w'), stderr=subprocess.STDOUT)
    try:
        for _ in range(400):
            try:
                k = Knotrel(port)
                k.get('/v1/info')
                break
            except OSError:
                time.sleep(0.05)
        info = k.get('/v1/info')[1]
        load = [{'op': 'add_node', 'node': str(v)} for v in ids] + [{'op': 'link', 'source': str(a), 'target': str(b)} for a, b in sorted(initial)]
        for i in range(0, len(load), 1024):
            st, body, _ = k.post('/v1/batch', {'operations': load[i:i + 1024]})
            assert st == 200, body
        bad, sample = 0, None
        for op, a, b in singles:
            st, body, _ = k.post('/v1/operations', {'op': op, 'source': str(a), 'target': str(b)})
            sample = sample or body
            bad += st != 200 or 'error' in json.dumps(body)
        for b in batches:
            st, body, _ = k.post('/v1/batch', {'operations': [{'op': o, 'source': str(x), 'target': str(y)} for o, x, y in b]})
            bad += st != 200 or len(body['results']) != len(b) or any('error' in json.dumps(r) for r in body['results'])
        stats = k.get('/v1/stats')[1]
        out['K-CF-M'] = {'info_engine': {x: info.get(x) for x in ('engine', 'mode')}, 'op_errors': bad, 'sample_reply': sample,
                         'stats': stats, 'wrong': check_answers(oracle, pairs, k.connected)}
    finally:
        proc.terminate()
        proc.wait(30)
    print('updates K-CF-M', {x: out['K-CF-M'][x] for x in ('op_errors', 'wrong')}, out['K-CF-M']['stats'], flush=True)
    out['final_edges_expected'] = len(final)
    (args.out / 'updates.json').write_text(json.dumps(out, indent=2, default=str))


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--tools', type=Path, required=True)
    ap.add_argument('--work', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--config', type=Path, default=Path(__file__).resolve().parents[1] / 'config')
    ap.add_argument('--neo4j-order', default='S1,S2,S3', help='order of the Cypher candidates in each session')
    ap.add_argument('--neo4j-prewarm', type=int, default=0, help='rounds of 50 queries per class and candidate before timing')
    ap.add_argument('phase', choices=('gen', 'pg', 'neo4j', 'knotrel', 'g3', 'updates', 'all'))
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    phases = ['gen', 'pg', 'neo4j', 'knotrel', 'g3', 'updates'] if args.phase == 'all' else [args.phase]
    for ph in phases:
        reading = quiet()
        with HostLock(ph):
            t0 = time.time()
            globals()[f'phase_{ph}'](args)
            with open(args.out / 'host.jsonl', 'a') as f:
                f.write(json.dumps({'phase': ph, 'quiet_check': reading, 'start': t0, 'end': time.time(),
                                    'load1_end': round(os.getloadavg()[0], 2)}) + '\n')


if __name__ == '__main__':
    sys.exit(main())
