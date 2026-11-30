#!/usr/bin/env python3
"""Block N1 of the v1.3.0 qualification: snapshot, restore and rebuild (knotrel#187).

    run_v130q_snapshot.py --server-bin BIN --out DIR [--engines E,..]          # 6 pairs
    run_v130q_snapshot.py --server-bin BIN --out DIR --trial [--engines E,..]  # 2 pairs
    run_v130q_snapshot.py --server-bin BIN --out DIR --smoke [--engines E,..]  # 1 pair, 10k

Plan: ``results/v1.3.0-qualification/PLAN.md`` section 4.3 (N1), classification D3
(descriptive). ``--trial`` (the duration trial of plan section 9) and ``--smoke`` are
preparatory: marked in every output file, never analyzed as N1.

**Graph.** One graph of 100 000 nodes (``--smoke``: 10 000) with the v1.2.0 ``sparse``
topology: the lifecycle probes' ``generate(Topology::Sparse, n, seed)`` (``tools/lifecycle-
probes/src/lib.rs``: SplitMix64, ``2n`` draws of ``(below(n), below(n))``, self-loops and
duplicates dropped) with the B4 seed 5 000 001 (``run_lifecycle_qualification.SEED``). Every
node ``0..n`` is imported, isolated ones included.

**Server.** knotrel ``KNOTREL_MODE=source_managed`` with ``KNOTREL_SNAPSHOT_DIR`` (persistence
``snapshot``, the ``external/snapshot`` mode of ADR 0016) and ``KNOTREL_ENGINE``, every other
setting at its default, environment cleared, loopback port. Feeder protocol (knotrel
``docs/http-api.md`` and ``docs/integration-contract.md`` sections 8 and 10), the request shapes
of ``tools/contention-probe`` (``session_body``, ``import_body``) with
``X-Knotrel-Instance-Id`` on every feeder request: ``GET /v1/info`` (instance), ``POST
/v1/feeder/session`` (epoch 1, lease 60 s), ``POST /v1/feeder/import``, ``POST
/v1/feeder/barrier`` at ``(delivery_sequence 0, source_position)``, ``GET /ready`` 200.

**One pair** (every process fresh, every directory new, removed after the pair):

1. *Snapshot process.* Start with an empty snapshot directory, import the graph
   (``create_only``, source position ``p0``), barrier, ready. Steady RSS: median of 5
   ``ps -o rss=`` samples over 0.5 s. Then ``POST /v1/snapshots``: wall time (client,
   ``perf_counter_ns``), the reported ``size_bytes``, the file's size and allocated blocks on
   disk, and the peak of ``ps`` RSS samples taken every 10 ms from just before the request to
   just after the reply (``rss_peak_kib``, also over the steady value). Stop (SIGTERM).
2. *Restore arm.* Start on that directory. ``restore_catching_up_ns``: spawn to the first
   ``GET /v1/stats`` (polled every 2 ms) with generation 1 and ``restored_snapshot`` set (sync
   status ``catching_up``, read as ``stale`` until a lease covers it); a fallback to
   ``uninitialized`` fails the gate. Then the feeder registers, reads ``/v1/stats`` and
   declares the barrier at ``(0, source_position)`` (integration contract 8.3, first row);
   ``restore_ready_ns``: spawn to ``GET /ready`` 200.
3. *Rebuild arm.* Start on a new empty snapshot directory (same settings, no snapshot). Wait
   for ``uninitialized`` (the empty restore attempt ended), then the full import of the same
   source graph and position, barrier, ready; ``rebuild_ready_ns``: spawn to ``/ready`` 200.
   The import is ``create_only``: knotrel refuses ``replace`` on a graph without a generation
   (412 ``precondition_failed``, "replacement requires an initialized graph (generation >
   0)"), so after a restart without a snapshot the full import is the bootstrap of contract
   8.1. The import body is serialized before the process starts, apart from the instance ID
   (two byte strings joined in the window).

The two arms run in the order of the frozen schedule: per engine, exactly half of the pairs
restore-first, shuffled by ``random.Random(ORDER_SEED)``; pairs run in rounds (pair ``k`` of
every engine, engines shuffled per round), so engines interleave. ``schedule.json`` is written
before the first process starts.

**Correctness gate** (outside every timed interval): the snapshot reply's ``node_count`` and
``edge_count`` equal the source graph's and its ``size_bytes`` the file's size; after each arm
is ready, ``/v1/stats`` has the snapshot's node and edge counts and the restore arm reports
``restored_snapshot.snapshot_id`` of that snapshot; and 2 000 seeded node pairs queried with
``connected`` (``/v1/batch``, 1 024 per request) agree with an independent union-find over the
source edges. Any failure, or a process that does not start or answer, stops the run: no
further pair starts, ``status.json`` names the failure, exit 3 (gate) or 1 (infrastructure).

**Outputs** in ``DIR`` (must not exist): ``record.json`` (server binary SHA-256, arguments,
host, graph fingerprint, seeds), ``schedule.json``, ``raw.jsonl`` (one record per snapshot,
arm and pair), ``summary.json`` and ``status.json``. The summary gives per engine, for every
metric, ``n``, the median and the range ``[r(1), r(n)]``; for the paired ratio
``restore_ready_ns / rebuild_ready_ns`` the range is the distribution-free interval for the
median ratio, coverage ``1 - 2^(1-n)`` (96.9 % at n = 6; none below n = 6). Descriptive only
(D3): no class.
"""

from __future__ import annotations

import argparse
import hashlib
import http.client
import json
import os
import platform
import random
import shutil
import signal
import socket
import statistics
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cli_paths import confined, confined_executable  # noqa: E402

ENGINES = ("compact-bfs", "ett", "hdt", "cluster-forest")
PAIRS = {"full": 6, "trial": 2, "smoke": 1}
NODES = {"full": 100_000, "trial": 100_000, "smoke": 10_000}
#: The B4 seed of the v1.2.0 sparse cells (``run_lifecycle_qualification.SEED``).
GRAPH_SEED = 5_000_001
#: Frozen order seed of block N1 (knotrel#187).
ORDER_SEED = 187_130
ORACLE_SEED = 187_131
ORACLE_PAIRS = 2_000
MAX_BATCH = 1_024
SOURCE_ID, SOURCE_EPOCH, SOURCE_POSITION = "n1-source", "e1", "p0"
SESSION, EPOCH, LEASE_MS = "n1-feeder", 1, 60_000
START_TIMEOUT_S = 30.0
PHASE_TIMEOUT_S = 600.0
POLL_S = 0.002
RSS_PERIOD_S = 0.010
MASK = (1 << 64) - 1


class GateFailure(Exception):
    """A correctness-gate failure: the run stops (exit 3)."""


class InfrastructureFailure(Exception):
    """A process that does not start or answer: the run stops (exit 1)."""


# --- Graph and oracle -------------------------------------------------------------------------

class SplitMix64:
    """The lifecycle probes' ``Rng`` (``tools/lifecycle-probes/src/lib.rs``)."""

    def __init__(self, seed: int) -> None:
        self.state = seed & MASK

    def next_u64(self) -> int:
        self.state = (self.state + 0x9E3779B97F4A7C15) & MASK
        z = self.state
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & MASK
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & MASK
        return z ^ (z >> 31)

    def below(self, bound: int) -> int:
        return self.next_u64() % bound


def sparse_graph(n: int, seed: int) -> List[Tuple[int, int]]:
    """``generate(Topology::Sparse, n, seed)``: ``2n`` draws, self-loops and duplicates
    dropped, first occurrence order kept."""
    rng = SplitMix64(seed)
    seen = set()
    edges = []
    for _ in range(2 * n):
        a = rng.below(n)
        b = rng.below(n)
        key = (a, b) if a < b else (b, a)
        if a != b and key not in seen:
            seen.add(key)
            edges.append((a, b))
    return edges


def edges_fingerprint(edges: Sequence[Tuple[int, int]]) -> str:
    """FNV-1a 64 over the little-endian bytes of every endpoint, in order."""
    h = 0xCBF29CE484222325
    for a, b in edges:
        for x in (a, b):
            for byte in x.to_bytes(8, "little"):
                h = ((h ^ byte) * 0x100000001B3) & MASK
    return f"{h:016x}"


def components(n: int, edges: Sequence[Tuple[int, int]]) -> List[int]:
    """Union-find root of every node (path halving, union by size)."""
    parent = list(range(n))
    size = [1] * n

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for a, b in edges:
        ra, rb = find(a), find(b)
        if ra != rb:
            if size[ra] < size[rb]:
                ra, rb = rb, ra
            parent[rb] = ra
            size[ra] += size[rb]
    return [find(v) for v in range(n)]


def oracle_pairs(n: int, roots: List[int], count: int = ORACLE_PAIRS,
                 seed: int = ORACLE_SEED) -> List[Tuple[int, int, bool]]:
    rng = random.Random(seed)
    out = []
    for _ in range(count):
        a, b = rng.randrange(n), rng.randrange(n)
        out.append((a, b, roots[a] == roots[b]))
    return out


# --- Schedule and summary ---------------------------------------------------------------------

def schedule(engines: Sequence[str], pairs: int, seed: int = ORDER_SEED) -> List[Dict[str, Any]]:
    """Rounds of pairs; per engine exactly ``pairs // 2`` restore-first pairs (one extra
    rebuild-first pair when ``pairs`` is odd), shuffled; engines shuffled per round."""
    rng = random.Random(seed)
    flags: Dict[str, List[bool]] = {}
    for engine in engines:
        order = [True] * (pairs // 2) + [False] * (pairs - pairs // 2)
        rng.shuffle(order)
        flags[engine] = order
    steps = []
    for index in range(pairs):
        round_engines = list(engines)
        rng.shuffle(round_engines)
        for engine in round_engines:
            steps.append({"engine": engine, "pair": index,
                          "order": ["restore", "rebuild"] if flags[engine][index]
                          else ["rebuild", "restore"]})
    return steps


def describe(values: List[float]) -> Dict[str, Any]:
    if not values:
        return {"n": 0, "median": None, "range": None}
    ordered = sorted(values)
    return {"n": len(ordered), "median": statistics.median(ordered),
            "range": [ordered[0], ordered[-1]]}


SNAPSHOT_METRICS = ("snapshot_wall_ns", "size_bytes", "file_size_bytes", "file_allocated_bytes",
                    "rss_before_kib", "rss_peak_kib", "rss_peak_over_before_kib")


def summarize(records: List[Dict[str, Any]], engines: Sequence[str]) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    for engine in engines:
        mine = [r for r in records if r.get("engine") == engine]
        snaps = [r for r in mine if r["kind"] == "snapshot"]
        restores = {r["pair"]: r for r in mine if r["kind"] == "restore"}
        rebuilds = {r["pair"]: r for r in mine if r["kind"] == "rebuild"}
        paired = sorted(set(restores) & set(rebuilds))
        ratios = [restores[p]["ready_ns"] / rebuilds[p]["ready_ns"] for p in paired]
        entry: Dict[str, Any] = {m: describe([s[m] for s in snaps]) for m in SNAPSHOT_METRICS}
        entry["restore_catching_up_ns"] = describe(
            [restores[p]["catching_up_ns"] for p in paired])
        entry["restore_ready_ns"] = describe([restores[p]["ready_ns"] for p in paired])
        entry["rebuild_import_ns"] = describe([rebuilds[p]["import_ns"] for p in paired])
        entry["rebuild_ready_ns"] = describe([rebuilds[p]["ready_ns"] for p in paired])
        ratio = describe(ratios)
        n = len(ratios)
        ratio["interval"] = ratio["range"] if n >= 6 else None
        ratio["coverage"] = 1 - 2 ** (1 - n) if n >= 6 else None
        if n < 6:
            ratio["interval_note"] = f"no interval with {n} pairs (6 needed)"
        entry["restore_over_rebuild_ready"] = ratio
        entry["pairs"] = n
        out[engine] = entry
    return out


# --- HTTP and processes -----------------------------------------------------------------------

def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


class Client:
    """One keep-alive connection to the server (reconnects once on a broken connection)."""

    def __init__(self, port: int) -> None:
        self.port = port
        self.conn = http.client.HTTPConnection("127.0.0.1", port, timeout=PHASE_TIMEOUT_S)

    def request(self, method: str, path: str, body: Optional[bytes] = None,
                headers: Optional[Dict[str, str]] = None) -> Tuple[int, Dict[str, str], Any]:
        all_headers = dict(headers or {})
        if body is not None:
            all_headers["content-type"] = "application/json"
        for attempt in (0, 1):
            try:
                self.conn.request(method, path, body=body, headers=all_headers)
                response = self.conn.getresponse()
                raw = response.read()
                break
            except (ConnectionError, http.client.HTTPException, OSError):
                self.conn.close()
                self.conn = http.client.HTTPConnection("127.0.0.1", self.port,
                                                       timeout=PHASE_TIMEOUT_S)
                if attempt:
                    raise
        try:
            value = json.loads(raw) if raw else None
        except ValueError:
            value = raw.decode(errors="replace")
        return response.status, {k.lower(): v for k, v in response.getheaders()}, value

    def close(self) -> None:
        self.conn.close()


def rss_kib(pid: int) -> Optional[int]:
    done = subprocess.run(["ps", "-o", "rss=", "-p", str(pid)], capture_output=True, text=True)
    text = done.stdout.strip()
    return int(text) if text.isdigit() else None


class RssSampler:
    """Samples a process's RSS every ``RSS_PERIOD_S`` in a thread."""

    def __init__(self, pid: int) -> None:
        self.pid = pid
        self.samples: List[int] = []
        self.stop = threading.Event()
        self.thread = threading.Thread(target=self.run, daemon=True)

    def run(self) -> None:
        while not self.stop.is_set():
            value = rss_kib(self.pid)
            if value is not None:
                self.samples.append(value)
            self.stop.wait(RSS_PERIOD_S)

    def __enter__(self) -> "RssSampler":
        self.thread.start()
        return self

    def __exit__(self, *exc: Any) -> None:
        self.stop.set()
        self.thread.join()
        value = rss_kib(self.pid)
        if value is not None:
            self.samples.append(value)


class Server:
    """A knotrel-server process with a cleared environment."""

    def __init__(self, binary: Path, engine: str, snapshot_dir: Path, log: Path) -> None:
        self.port = free_port()
        env = {"KNOTREL_ADDR": f"127.0.0.1:{self.port}", "KNOTREL_MODE": "source_managed",
               "KNOTREL_ENGINE": engine, "KNOTREL_SNAPSHOT_DIR": str(snapshot_dir)}
        self.log = log
        self.handle = log.open("wb")
        self.t0 = time.perf_counter_ns()
        self.proc = subprocess.Popen([str(binary)], env=env, stdout=self.handle,
                                     stderr=subprocess.STDOUT)
        self.client = Client(self.port)

    def elapsed(self) -> int:
        return time.perf_counter_ns() - self.t0

    def wait_health(self) -> int:
        deadline = time.monotonic() + START_TIMEOUT_S
        while time.monotonic() < deadline:
            if self.proc.poll() is not None:
                raise InfrastructureFailure(f"server exited {self.proc.returncode} at start: "
                                            f"{self.log_tail()}")
            try:
                conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=1)
                conn.request("GET", "/health")
                if conn.getresponse().status == 200:
                    conn.close()
                    return self.elapsed()
                conn.close()
            except OSError:
                pass
            time.sleep(POLL_S)
        raise InfrastructureFailure("server not healthy within 30 s")

    def poll_stats(self, done) -> Tuple[int, Dict[str, Any]]:
        """Polls ``/v1/stats`` until ``done(stats)``; returns (elapsed ns, stats)."""
        deadline = time.monotonic() + PHASE_TIMEOUT_S
        while time.monotonic() < deadline:
            status, _, stats = self.client.request("GET", "/v1/stats")
            if status == 200 and done(stats):
                return self.elapsed(), stats
            time.sleep(POLL_S)
        raise InfrastructureFailure("phase timeout polling /v1/stats")

    def wait_ready(self) -> int:
        deadline = time.monotonic() + PHASE_TIMEOUT_S
        while time.monotonic() < deadline:
            status, _, _ = self.client.request("GET", "/ready")
            if status == 200:
                return self.elapsed()
            time.sleep(POLL_S)
        raise InfrastructureFailure("phase timeout waiting for /ready")

    def log_tail(self) -> str:
        try:
            return self.log.read_text(errors="replace")[-1500:]
        except OSError:
            return ""

    def stop(self) -> None:
        self.client.close()
        if self.proc.poll() is None:
            self.proc.send_signal(signal.SIGTERM)
            try:
                self.proc.wait(timeout=30)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait()
        self.handle.close()


class Feeder:
    """The feeder side of one server process (contention-probe request shapes)."""

    def __init__(self, server: Server) -> None:
        self.server = server
        status, _, info = server.client.request("GET", "/v1/info")
        if status != 200 or not isinstance(info, dict) or "instance_id" not in info:
            raise InfrastructureFailure(f"GET /v1/info: {status} {info}")
        if info.get("persistence") != "snapshot":
            raise GateFailure(f"persistence is {info.get('persistence')!r}, not 'snapshot'")
        self.instance = info["instance_id"]
        self.headers = {"x-knotrel-instance-id": self.instance}

    def post(self, path: str, body: bytes) -> Tuple[int, Dict[str, str], Any]:
        return self.server.client.request("POST", path, body, self.headers)

    def session(self) -> None:
        body = json.dumps({"instance_id": self.instance, "feeder_session_id": SESSION,
                           "feeder_epoch": EPOCH, "lease_duration_ms": LEASE_MS}).encode()
        status, _, reply = self.post("/v1/feeder/session", body)
        if status != 200:
            raise GateFailure(f"feeder session: {status} {reply}")

    def import_graph(self, parts: Tuple[bytes, bytes]) -> Dict[str, Any]:
        status, _, reply = self.post("/v1/feeder/import",
                                     parts[0] + self.instance.encode() + parts[1])
        if status != 201:
            raise GateFailure(f"import: {status} {reply}")
        return reply

    def barrier(self, generation: int, sequence: int, position: str) -> None:
        body = json.dumps({"instance_id": self.instance, "graph_id": "default",
                           "generation": generation, "feeder_session_id": SESSION,
                           "feeder_epoch": EPOCH, "barrier_delivery_sequence": sequence,
                           "barrier_source_position": position}).encode()
        status, _, reply = self.post("/v1/feeder/barrier", body)
        if status != 200 or not isinstance(reply, dict) or reply.get("status") != "ready":
            raise GateFailure(f"barrier: {status} {reply}")


def import_parts(n: int, edges: Sequence[Tuple[int, int]]) -> Tuple[bytes, bytes]:
    """The ``create_only`` import body split around the instance ID."""
    head = ('{"mode":"create_only","instance_id":"').encode()
    nodes = ",".join(f'"{v}"' for v in range(n))
    links = ",".join(f'{{"source":"{a}","target":"{b}"}}' for a, b in edges)
    tail = (f'","graph_id":"default","source_id":"{SOURCE_ID}","source_epoch":"{SOURCE_EPOCH}",'
            f'"source_position":"{SOURCE_POSITION}","feeder_session_id":"{SESSION}",'
            f'"feeder_epoch":{EPOCH},"nodes":[{nodes}],"edges":[{links}]}}').encode()
    return head, tail


def gate_graph(server: Server, n: int, edge_count: int,
               oracle: List[Tuple[int, int, bool]], what: str) -> Dict[str, Any]:
    """Counts from ``/v1/stats`` and the sampled connectivity oracle (after ready)."""
    status, _, stats = server.client.request("GET", "/v1/stats")
    if status != 200:
        raise GateFailure(f"{what}: /v1/stats {status}")
    if stats.get("node_count") != n or stats.get("edge_count") != edge_count:
        raise GateFailure(f"{what}: counts {stats.get('node_count')}/{stats.get('edge_count')}"
                          f", expected {n}/{edge_count}")
    wrong = 0
    for start in range(0, len(oracle), MAX_BATCH):
        chunk = oracle[start:start + MAX_BATCH]
        body = json.dumps({"operations": [{"op": "connected", "source": str(a),
                                           "target": str(b)} for a, b, _ in chunk]}).encode()
        status, _, reply = server.client.request("POST", "/v1/batch", body)
        results = reply.get("results") if status == 200 and isinstance(reply, dict) else None
        if not isinstance(results, list) or len(results) != len(chunk):
            raise GateFailure(f"{what}: oracle batch {status} {str(reply)[:300]}")
        for (_, _, expected), item in zip(chunk, results):
            if item.get("result") != "connected" or item.get("connected") is not expected:
                wrong += 1
    if wrong:
        raise GateFailure(f"{what}: {wrong} of {len(oracle)} oracle answers differ")
    return {"node_count": n, "edge_count": edge_count, "oracle_pairs": len(oracle),
            "oracle_connected": sum(e for _, _, e in oracle), "oracle_wrong": 0}


# --- One pair ---------------------------------------------------------------------------------

def take_snapshot(binary: Path, engine: str, work: Path, n: int, edges, parts,
                  oracle) -> Dict[str, Any]:
    snap_dir = work / "snapshots"
    snap_dir.mkdir()
    server = Server(binary, engine, snap_dir, work / "snapshot-server.log")
    try:
        server.wait_health()
        feeder = Feeder(server)
        feeder.session()
        t = time.perf_counter_ns()
        published = feeder.import_graph(parts)
        load_ns = time.perf_counter_ns() - t
        feeder.barrier(published["generation"], 0, SOURCE_POSITION)
        server.wait_ready()
        gate_graph(server, n, len(edges), oracle, f"{engine} snapshot process")
        steady = []
        for _ in range(5):
            value = rss_kib(server.proc.pid)
            if value is not None:
                steady.append(value)
            time.sleep(0.1)
        with RssSampler(server.proc.pid) as sampler:
            t = time.perf_counter_ns()
            status, _, reply = server.client.request("POST", "/v1/snapshots", b"")
            wall = time.perf_counter_ns() - t
        if status != 200:
            raise GateFailure(f"{engine}: POST /v1/snapshots {status} {reply}")
        if reply.get("node_count") != n or reply.get("edge_count") != len(edges):
            raise GateFailure(f"{engine}: snapshot counts {reply.get('node_count')}/"
                              f"{reply.get('edge_count')}, expected {n}/{len(edges)}")
        files = sorted(snap_dir.glob("snapshot-*.knrs"))
        if len(files) != 1:
            raise GateFailure(f"{engine}: {len(files)} snapshot files, expected 1")
        stat = files[0].stat()
        if stat.st_size != reply.get("size_bytes"):
            raise GateFailure(f"{engine}: file size {stat.st_size} != size_bytes "
                              f"{reply.get('size_bytes')}")
        before = int(statistics.median(steady))
        peak = max(sampler.samples) if sampler.samples else None
        return {"kind": "snapshot", "snapshot_wall_ns": wall, "snapshot_id": reply["snapshot_id"],
                "size_bytes": reply["size_bytes"], "file_size_bytes": stat.st_size,
                "file_allocated_bytes": stat.st_blocks * 512, "rss_before_kib": before,
                "rss_steady_samples_kib": steady, "rss_peak_kib": peak,
                "rss_peak_over_before_kib": None if peak is None else peak - before,
                "rss_samples": len(sampler.samples), "load_import_ns": load_ns,
                "reply": reply, "snapshot_dir": snap_dir}
    finally:
        server.stop()


def run_restore(binary: Path, engine: str, work: Path, snap: Dict[str, Any], n: int, edges,
                oracle) -> Dict[str, Any]:
    server = Server(binary, engine, snap["snapshot_dir"], work / "restore-server.log")
    try:
        health = server.wait_health()

        def settled(stats: Dict[str, Any]) -> bool:
            return stats.get("sync_status") not in ("loading", None)

        catching_up, stats = server.poll_stats(settled)
        restored = stats.get("restored_snapshot")
        if stats.get("generation") != 1 or not restored:
            raise GateFailure(f"{engine} restore: no restored generation ({stats})")
        if restored.get("snapshot_id") != snap["snapshot_id"]:
            raise GateFailure(f"{engine} restore: snapshot {restored.get('snapshot_id')}, "
                              f"expected {snap['snapshot_id']}")
        feeder = Feeder(server)
        feeder.session()
        status, _, stats2 = server.client.request("GET", "/v1/stats")
        position = stats2.get("source_position")
        if (stats2.get("source_id"), stats2.get("source_epoch"), position) != (
                SOURCE_ID, SOURCE_EPOCH, SOURCE_POSITION):
            raise GateFailure(f"{engine} restore: source {stats2}")
        feeder.barrier(1, 0, position)
        ready = server.wait_ready()
        graph = gate_graph(server, n, len(edges), oracle, f"{engine} restore")
        return {"kind": "restore", "health_ns": health, "catching_up_ns": catching_up,
                "status_at_restore": stats.get("sync_status"), "ready_ns": ready,
                "restored_snapshot": restored, "gate": graph}
    finally:
        server.stop()


def run_rebuild(binary: Path, engine: str, work: Path, n: int, edges, parts,
                oracle) -> Dict[str, Any]:
    empty = work / "empty-snapshots"
    empty.mkdir()
    server = Server(binary, engine, empty, work / "rebuild-server.log")
    try:
        health = server.wait_health()
        settled, stats = server.poll_stats(lambda s: s.get("sync_status") == "uninitialized")
        feeder = Feeder(server)
        feeder.session()
        t = time.perf_counter_ns()
        published = feeder.import_graph(parts)
        import_ns = time.perf_counter_ns() - t
        feeder.barrier(published["generation"], 0, SOURCE_POSITION)
        ready = server.wait_ready()
        graph = gate_graph(server, n, len(edges), oracle, f"{engine} rebuild")
        return {"kind": "rebuild", "health_ns": health, "uninitialized_ns": settled,
                "import_ns": import_ns, "ready_ns": ready, "gate": graph}
    finally:
        server.stop()


# --- Main -------------------------------------------------------------------------------------

def host() -> Dict[str, Any]:
    def out(argv: List[str]) -> Optional[str]:
        try:
            return subprocess.run(argv, capture_output=True, text=True, timeout=10).stdout.strip()
        except (OSError, subprocess.TimeoutExpired):
            return None
    return {"platform": platform.platform(), "machine": platform.machine(),
            "python": sys.version.split()[0], "cores": os.cpu_count(),
            "cpu": out(["sysctl", "-n", "machdep.cpu.brand_string"]),
            "memory_bytes": out(["sysctl", "-n", "hw.memsize"]),
            "swap": out(["sysctl", "-n", "vm.swapusage"]),
            "power": out(["pmset", "-g", "batt"])}


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--server-bin", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--engines", default=",".join(ENGINES))
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--trial", action="store_true", help="duration trial: 2 pairs")
    mode.add_argument("--smoke", action="store_true", help="1 pair on a 10 000-node graph")
    args = parser.parse_args(argv)
    profile = "trial" if args.trial else "smoke" if args.smoke else "full"
    binary = confined_executable(args.server_bin, "--server-bin")
    out = confined(args.out, "--out")
    engines = args.engines.split(",")
    if not engines or any(e not in ENGINES for e in engines) or len(set(engines)) != len(engines):
        parser.error(f"--engines must be distinct names among {', '.join(ENGINES)}")
    n, pairs = NODES[profile], PAIRS[profile]
    out.mkdir(parents=True, exist_ok=False)
    edges = sparse_graph(n, GRAPH_SEED)
    roots = components(n, edges)
    oracle = oracle_pairs(n, roots)
    parts = import_parts(n, edges)
    steps = schedule(engines, pairs)
    record = {"schema": "v130q-n1-record-1", "preparatory": profile != "full",
              "profile": profile, "server_bin": str(binary),
              "server_sha256": hashlib.sha256(binary.read_bytes()).hexdigest(),
              "argv": sys.argv, "engines": engines, "pairs": pairs, "nodes": n,
              "edges": len(edges), "topology": "sparse", "graph_seed": GRAPH_SEED,
              "edges_fingerprint_fnv1a64": edges_fingerprint(edges),
              "components": len(set(roots)), "order_seed": ORDER_SEED,
              "oracle_seed": ORACLE_SEED, "oracle_pairs": len(oracle),
              "import_body_bytes": len(parts[0]) + len(parts[1]), "host": host(),
              "start": time.time()}
    (out / "record.json").write_text(json.dumps(record, indent=1) + "\n")
    (out / "schedule.json").write_text(json.dumps(steps, indent=1) + "\n")
    records: List[Dict[str, Any]] = []
    state, cause, code = "complete", "all pairs ran", 0
    raw = (out / "raw.jsonl").open("w")
    work_root = out / "work"
    started = time.monotonic()
    try:
        for step in steps:
            engine, index = step["engine"], step["pair"]
            work = work_root / f"{engine}-pair{index}"
            work.mkdir(parents=True)
            base = {"engine": engine, "pair": index, "order": step["order"],
                    "preparatory": profile != "full"}
            snap = take_snapshot(binary, engine, work, n, edges, parts, oracle)
            snap_record = {**base, **{k: v for k, v in snap.items() if k != "snapshot_dir"}}
            raw.write(json.dumps(snap_record) + "\n")
            records.append(snap_record)
            for arm in step["order"]:
                if arm == "restore":
                    result = run_restore(binary, engine, work, snap, n, edges, oracle)
                else:
                    result = run_rebuild(binary, engine, work, n, edges, parts, oracle)
                result = {**base, **result}
                raw.write(json.dumps(result) + "\n")
                records.append(result)
            raw.flush()
            shutil.rmtree(work)
            print(json.dumps({"engine": engine, "pair": index, "elapsed_s":
                              round(time.monotonic() - started, 1)}), flush=True)
    except GateFailure as failure:
        state, cause, code = "failed", f"correctness gate: {failure}", 3
    except InfrastructureFailure as failure:
        state, cause, code = "failed", f"infrastructure: {failure}", 1
    except KeyboardInterrupt:
        state, cause, code = "nonconforming", "interrupted", 1
    finally:
        raw.close()
        summary = {"schema": "v130q-n1-summary-1", "preparatory": profile != "full",
                   "profile": profile, "nodes": n, "engines": summarize(records, engines),
                   "wall_s": round(time.monotonic() - started, 1)}
        (out / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
        (out / "status.json").write_text(json.dumps(
            {"state": state, "end_cause": cause, "preparatory": profile != "full",
             "records": len(records), "end": time.time()}, indent=1) + "\n")
        if state == "complete":
            shutil.rmtree(work_root, ignore_errors=True)
    print(json.dumps({"state": state, "end_cause": cause, "out": str(out)}))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
