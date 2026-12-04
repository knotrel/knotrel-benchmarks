#!/usr/bin/env python3
"""Descriptive blocks D, M2-M4, B and P of the v1.4.0 qualification (knotrel#188).

    run_v140q_storage.py --server-bin BIN --out DIR [--blocks D1,D2,...] [--trial | --smoke]

Plan: ``results/v1.4.0-qualification/PLAN.md`` section 4.3, classification D4: every time,
size and count is descriptive; the correctness checks of plan section 6 are decisive and a
failure stops the run (exit 3). ``--trial`` (one observation per configuration, full sizes:
the duration trial of plan section 8) and ``--smoke`` (small graphs, short windows) are
preparatory, marked in every output file and never analysed.

Blocks, in the session order (plan section 5):

* ``FS``  host sync microbenchmark: ``F_FULLFSYNC`` of a 4 KiB append, 1 000 syncs (D4).
* ``D1``  durable ack latency and throughput: closed-loop writers on ``/v1/batch``, batches
  of 1 and 64, 1/4/16 clients, 5 s warmup + 20 s window, 3 observations; plus a created
  durable graph (per-graph route) at 16 clients and batch 64.
* ``D2``  readers behind writers: 12 readers (``connected`` x 8) with and without 4 writers
  (batch 64), 20 s each, same durable graph, 3 observations, order alternated.
* ``D3``  crash recovery: build, on-demand checkpoint, a short tail (16 batches of 64) or a
  long tail (about 60 MiB of log, batches of 1 024), one batch in flight, ``SIGKILL``,
  restart; spawn to ``/ready``; 4 engines x 2 tails x 3 observations.
* ``D4``  WAL costs: ``KNOTREL_WAL_CHECKPOINT_BYTES`` 1 MiB and 0, 16 writers, batch 64,
  60 s, 1 observation each; data directory sampled every second, the checkpoint directory
  every 10 ms.
* ``M2``  cold loads: 128 durable ``bounded`` graphs of 10 000 nodes registered unloaded at
  start; K = 2, 16, 128 simultaneous first requests on K distinct graphs, 3 observations;
  then 5 cold loads of one graph of 100 000 nodes.
* ``M3``  working set above the budget: 40 graphs of 10 000 nodes, a budget for about 32;
  8 clients, cyclic then uniform random order, 180 s each; every 10th request of a client
  is a write of 8 operations with an ``Idempotency-Key`` (retried on ``request_timeout``).
* ``M4``  accounted bytes against RSS: (a) 100 and 1 000 graphs of 100 nodes; (b) one graph
  of 100 000 nodes per engine; (c) ``hdt`` and ``cluster-forest``, cut batches near a graph
  budget of 1.05 x the built graph's accounted bytes.
* ``B1``  backups of durable graphs of 100 000 (4 writers running, backup at mid-window)
  and 1 000 000 nodes, 5 observations each.
* ``B2``  restores of those backups into new graphs, ``replace`` in place (100 000), and the
  drill (kill, delete the data directory, start empty, restore with ``keep_graph_id``), 3x.
* ``P1``  snapshots of created ``source_managed``/``snapshot`` graphs, 4 engines x 3:
  snapshot wall time and size; restart to ``catching_up`` and to ready after the barrier.
* ``P2``  startup with 100 and 1 000 catalogued empty graphs, and 1 000 durable graphs of
  100 nodes with and without a memory budget, 3 restarts each.
* ``P2X`` startup with 10 000 catalogued empty graphs, 3 restarts (plan amendment A1: run
  after the session's closing swap reading, because the server holds about 9 GB of RSS
  with 10 000 empty source-managed graphs on this 16 GB host).

**Graphs.** The v1.2.0 ``sparse`` topology (``run_v130q_snapshot.sparse_graph``, B4 seed
5 000 001; the M graphs use seed 5 000 001 + i). Durable graphs are built with batches of
1 024 operations: every node with ``add_node``, then every edge with ``link``, so the commit
position after the build is ``n + edges``. Writers toggle edges of their own between base
nodes congruent to their index modulo the number of writers (never a base edge), so every
operation changes the graph and the commit position counts the acknowledged operations.

**Correctness gates** (plan section 6, decisive): after a kill and restart (D3), a restore
or replace (B2) and a residency reload (M2, M3): node and edge counts, the commit position
(``state_version``) and the ``connected`` answers to 2 000 seeded pairs plus one separation
pair per adjacent couple of components, against an independent union-find over the
acknowledged operations. A lost acknowledged write, a wrong commit position or wrong
answers, a ``/ready`` 200 (D3) or ``sync_status`` ``ready`` (P1) before the condition the
contract requires: GateFailure, exit 3. Any error code other than those a cell counts
(``memory_busy``, ``request_timeout``, ``memory_budget_exceeded``, ``graph_too_large``) also
stops the run. Amendment A5: in D1-D4 and B1 a ``503 busy`` (admission refusal, no effect) is
counted, reported and retried with the same request (``busy_retry``: at most 10 retries after
waits of 1, 2, 4 ... 64 ms, none started 2 s after the first attempt); each such record has
an ``a5`` field (logical requests, attempts, busy refusals, retries, exhausted retries, the
end-to-end latency of the requests that met a busy, and the busy refusals of the serial
requests). An exhausted logical request is not acknowledged and does not stop the run.

**Outputs** in ``DIR`` (must not exist): ``record.json``, ``raw.jsonl`` (one record per
observation), ``status.json``; per block a ``work`` directory removed after each
observation (server logs of failed observations are kept). Exit 0 complete (or incomplete at
the ``--deadline-epoch`` cap: ``status.json`` names the blocks not run), 3 gate,
1 infrastructure, 4 host (free disk below 10 GB before a block).
"""

from __future__ import annotations

import argparse
import fcntl
import hashlib
import http.client
import json
import multiprocessing as mp
import os
import random
import re
import shutil
import signal
import statistics
import subprocess
import sys
import threading
import time
from collections import Counter
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cli_paths import confined, confined_executable  # noqa: E402
import run_v130q_snapshot as n1  # noqa: E402

ENGINES = ("compact-bfs", "ett", "hdt", "cluster-forest")
# Engines run by the per-engine units of D3, M4(b), M4(c) and P1 (--engines, amendment R1 of
# PLAN section 15). Seeds stay indexed by ENGINES, so a selected engine gets the same writer
# seeds as in a full run. M4(a) uses no engine setting and runs only when every engine does.
SELECTED_ENGINES: List[str] = list(ENGINES)
BLOCKS = ("FS", "D1", "D2", "D3", "D4", "M2", "M3", "M4", "B1", "B2", "P1", "P2", "P2X")
GRAPH_SEED = n1.GRAPH_SEED
ORDER_SEED = 188_500
ORACLE_SEED = 188_501
WRITER_SEED = 188_510
MAX_BATCH = 1024
MIN_FREE_GB = 10
POLL_S = 0.002
START_TIMEOUT_S = 120.0
COUNTED_CODES = ("memory_busy", "request_timeout", "memory_budget_exceeded", "graph_too_large")
#: Amendment A5 (maintainer decision on #188): in blocks D1-D4 and B1, a ``503 busy`` (an
#: admission refusal, which precedes any effect; knotrel test
#: ``a_durable_write_refused_at_admission_has_no_effect_and_its_retry_applies_once``) is
#: counted, reported and retried with the same request body and the same headers (the same
#: ``Idempotency-Key`` where the request has one). At most ``BUSY_RETRY_LIMIT`` retries, after
#: the waits ``BUSY_BACKOFF_MS``, and none started once ``BUSY_RETRY_DEADLINE_S`` has passed
#: since the logical request's first attempt; then the logical request is "exhausted": not
#: acknowledged, reported (``busy_exhausted``), never a stop by itself. Latency is end to end
#: over all attempts, waits included. Every other code keeps the approved rules.
A5_BLOCKS = ("D1", "D2", "D3", "D4", "B1")
BUSY_RETRY_LIMIT = 10
BUSY_BACKOFF_MS = (1, 2, 4, 8, 16, 32, 64, 64, 64, 64)
BUSY_RETRY_DEADLINE_S = 2.0
A5_CODES = ("busy", "busy_exhausted")
#: Busy refusals of the serial requests (builds, D3 tail) of the current observation.
SERIAL_BUSY: Counter = Counter()
#: Whether the running block is an A5 block (D1-D4, the B1 part of ``block_b``).
A5_ACTIVE = [False]
ANSI = re.compile(r"\x1b\[[0-9;]*m")
MIB = 1 << 20

#: Sizes per profile; ``trial`` keeps the full sizes with one observation per configuration.
PROFILES: Dict[str, Dict[str, Any]] = {
    "full": {"n": 100_000, "n_big": 1_000_000, "obs": 3, "obs_b": 5, "obs_drill": 3,
             "warm_s": 5.0, "window_s": 20.0, "d4_s": 60.0, "long_tail": 60 * MIB,
             "m_graphs": 128, "m_n": 10_000, "m_ks": (2, 16, 128), "m_big_loads": 5,
             "m3_graphs": 40, "m3_fit": 32, "m3_s": 180.0, "m4_counts": (100, 1000),
             "m4_cut_batches": 200, "p2_counts": (100, 1000), "p2_x": 10_000, "p2_durable": 1000,
             "p2_restarts": 3, "fs_syncs": 1000, "b_window_s": 14.0},
    "trial": {},
    "smoke": {"n": 10_000, "n_big": 20_000, "obs": 1, "obs_b": 1, "obs_drill": 1,
              "warm_s": 1.0, "window_s": 2.0, "d4_s": 4.0, "long_tail": 2 * MIB,
              "m_graphs": 16, "m_n": 1_000, "m_ks": (2, 16), "m_big_loads": 1,
              "m3_graphs": 10, "m3_fit": 8, "m3_s": 8.0, "m4_counts": (10, 50),
              "m4_cut_batches": 20, "p2_counts": (10, 50), "p2_x": 100, "p2_durable": 20,
              "p2_restarts": 1, "fs_syncs": 50, "b_window_s": 4.0},
}
PROFILES["trial"] = {**PROFILES["full"], "obs": 1, "obs_b": 1, "obs_drill": 1,
                     "m_big_loads": 1, "p2_restarts": 1}


class GateFailure(Exception):
    """A decisive correctness check failed: the run stops (exit 3)."""


class InfrastructureFailure(Exception):
    """A process that does not start or answer: the run stops (exit 1)."""


class HostFailure(Exception):
    """A host check refused a block (free disk): exit 4."""


# --- Model and oracle -------------------------------------------------------------------------

def key(a: int, b: int) -> Tuple[int, int]:
    return (a, b) if a < b else (b, a)


class Model:
    """The client's view of a graph: nodes ``0..n`` and an edge set, plus the commit
    position the acknowledged operations imply (every operation changes the graph)."""

    def __init__(self, n: int, edges: Sequence[Tuple[int, int]], version: int = 0) -> None:
        self.n = n
        self.edges = {key(a, b) for a, b in edges}
        self.version = version

    def copy(self) -> "Model":
        other = Model(self.n, [], self.version)
        other.edges = set(self.edges)
        return other

    def apply(self, ops: Sequence[Tuple]) -> None:
        for op in ops:
            if op[0] == "l":
                self.edges.add(key(op[1], op[2]))
            elif op[0] == "c":
                self.edges.discard(key(op[1], op[2]))
        self.version += len(ops)

    def oracle(self, count: int = 2000) -> List[Tuple[int, int, bool]]:
        roots = n1.components(self.n, list(self.edges))
        return n1.oracle_pairs(self.n, roots, count, ORACLE_SEED) + n1.separation_pairs(roots)


def encode(ops: Sequence[Tuple]) -> bytes:
    parts = []
    for op in ops:
        if op[0] == "l":
            parts.append('{"op":"link","source":"%d","target":"%d"}' % (op[1], op[2]))
        elif op[0] == "c":
            parts.append('{"op":"cut","source":"%d","target":"%d"}' % (op[1], op[2]))
        elif op[0] == "n":
            parts.append('{"op":"add_node","node":"%d"}' % op[1])
        else:
            parts.append('{"op":"connected","source":"%d","target":"%d"}' % (op[1], op[2]))
    return ('{"operations":[' + ",".join(parts) + "]}").encode()


def build_ops(n: int, edges: Sequence[Tuple[int, int]]) -> List[Tuple]:
    return [("n", v) for v in range(n)] + [("l", a, b) for a, b in edges]


# --- HTTP, processes, sampling ----------------------------------------------------------------

def free_gb(path: Path) -> float:
    usage = shutil.disk_usage(path)
    return usage.free / 1e9


def dir_bytes(path: Path) -> Dict[str, int]:
    size = blocks = files = 0
    for root, _, names in os.walk(path):
        for name in names:
            try:
                st = os.lstat(os.path.join(root, name))
            except OSError:
                continue
            size += st.st_size
            blocks += st.st_blocks * 512
            files += 1
    return {"bytes": size, "allocated": blocks, "files": files}


def cpu_seconds(pid: int) -> Optional[float]:
    out = subprocess.run(["ps", "-o", "time=", "-p", str(pid)], capture_output=True,
                         text=True).stdout.strip()
    if not out:
        return None
    total = 0.0
    for part in out.split(":"):
        total = total * 60 + float(part)
    return total


def steady_rss(pid: int, samples: int = 5) -> Optional[int]:
    values = []
    for _ in range(samples):
        value = n1.rss_kib(pid)
        if value is not None:
            values.append(value)
        time.sleep(0.1)
    return int(statistics.median(values)) if values else None


def percentiles(values: Sequence[float]) -> Dict[str, Any]:
    if not values:
        return {"n": 0}
    ordered = sorted(values)
    count = len(ordered)

    def pick(q: float) -> float:
        return ordered[min(count - 1, max(0, int(q * count + 0.999999) - 1))]

    return {"n": count, "p50": pick(0.50), "p95": pick(0.95), "p99": pick(0.99),
            "min": ordered[0], "max": ordered[-1]}


class Server:
    """A knotrel-server process with a cleared environment and its own log file."""

    def __init__(self, binary: Path, log: Path, env: Dict[str, str]) -> None:
        self.port = n1.free_port()
        self.env = {"KNOTREL_ADDR": f"127.0.0.1:{self.port}", "KNOTREL_METRICS_ENABLED": "true",
                    "KNOTREL_MAX_NODES": "unlimited", "KNOTREL_MAX_EDGES": "unlimited",
                    "KNOTREL_TENANT_MAX_GRAPHS": "10000", **env}
        self.log = log
        self.handle = log.open("ab")
        self.t0 = time.perf_counter_ns()
        self.proc = subprocess.Popen([str(binary)], env=self.env, stdout=self.handle,
                                     stderr=subprocess.STDOUT)
        self.client = n1.Client(self.port)

    def elapsed(self) -> int:
        return time.perf_counter_ns() - self.t0

    def alive(self) -> None:
        if self.proc.poll() is not None:
            raise InfrastructureFailure(f"server exited {self.proc.returncode}: "
                                        f"{self.log_tail()}")

    def wait_health(self, timeout: float = START_TIMEOUT_S) -> int:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            self.alive()
            try:
                conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=2)
                conn.request("GET", "/health")
                if conn.getresponse().status == 200:
                    conn.close()
                    return self.elapsed()
                conn.close()
            except OSError:
                pass
            time.sleep(POLL_S)
        raise InfrastructureFailure(f"server not healthy within {timeout} s")

    def req(self, method: str, path: str, body: Optional[bytes] = None,
            headers: Optional[Dict[str, str]] = None) -> Tuple[int, Dict[str, str], Any]:
        return self.client.request(method, path, body, headers)

    def ready_ns(self, timeout: float = START_TIMEOUT_S) -> int:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            self.alive()
            try:
                status, _, _ = self.req("GET", "/ready")
            except OSError:
                status = 0
            if status == 200:
                return self.elapsed()
            time.sleep(POLL_S)
        raise InfrastructureFailure("not ready in time")

    def metrics(self) -> Dict[str, float]:
        status, _, text = self.req("GET", "/metrics")
        if status != 200 or not isinstance(text, str):
            raise InfrastructureFailure(f"GET /metrics: {status}")
        out = {}
        for line in text.splitlines():
            if line and not line.startswith("#"):
                name, _, value = line.rpartition(" ")
                try:
                    out[name] = float(value)
                except ValueError:
                    pass
        return out

    def log_tail(self) -> str:
        try:
            return ANSI.sub("", self.log.read_text(errors="replace"))[-1500:]
        except OSError:
            return ""

    def log_lines(self) -> List[str]:
        try:
            return ANSI.sub("", self.log.read_text(errors="replace")).splitlines()
        except OSError:
            return []

    def kill(self) -> None:
        self.client.close()
        if self.proc.poll() is None:
            self.proc.send_signal(signal.SIGKILL)
            self.proc.wait()
        self.handle.close()

    def stop(self) -> None:
        self.client.close()
        if self.proc.poll() is None:
            self.proc.send_signal(signal.SIGTERM)
            try:
                self.proc.wait(timeout=60)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait()
        self.handle.close()


def check_batch(status: int, reply: Any, count: int, what: str) -> None:
    results = reply.get("results") if status == 200 and isinstance(reply, dict) else None
    if not isinstance(results, list) or len(results) != count:
        raise GateFailure(f"{what}: batch {status} {str(reply)[:300]}")
    for item in results:
        if item.get("changed") is not True:
            raise GateFailure(f"{what}: an operation did not change the graph: {item}")


def busy_retry(send: Any) -> Tuple[int, Dict[str, str], Any, Dict[str, int]]:
    """Amendment A5: calls ``send()`` (one attempt, returning ``(status, headers, reply)``)
    and retries it on ``503 busy`` within ``BUSY_RETRY_LIMIT`` and ``BUSY_RETRY_DEADLINE_S``.
    Returns the last answer and ``{"attempts", "busy", "exhausted", "e2e_ns"}``."""
    t0 = time.perf_counter_ns()
    attempts = busy = 0
    while True:
        status, headers, reply = send()
        attempts += 1
        if not (status == 503 and isinstance(reply, dict) and reply.get("code") == "busy"):
            return status, headers, reply, {"attempts": attempts, "busy": busy, "exhausted": 0,
                                            "e2e_ns": time.perf_counter_ns() - t0}
        busy += 1
        retry = attempts - 1
        wait_ns = BUSY_BACKOFF_MS[min(retry, len(BUSY_BACKOFF_MS) - 1)] * 1_000_000
        if retry >= BUSY_RETRY_LIMIT or \
                time.perf_counter_ns() + wait_ns - t0 > BUSY_RETRY_DEADLINE_S * 1e9:
            return status, headers, reply, {"attempts": attempts, "busy": busy, "exhausted": 1,
                                            "e2e_ns": time.perf_counter_ns() - t0}
        time.sleep(wait_ns / 1e9)


def serial_req(server: Server, method: str, path: str, body: bytes
               ) -> Tuple[int, Dict[str, str], Any]:
    """A serial request: in an A5 block retried on ``503 busy`` (tallied in SERIAL_BUSY);
    elsewhere one attempt."""
    if not A5_ACTIVE[0]:
        return server.req(method, path, body)
    status, headers, reply, info = busy_retry(lambda: server.req(method, path, body))
    if info["busy"]:
        SERIAL_BUSY["busy"] += info["busy"]
        SERIAL_BUSY["busy_exhausted"] += info["exhausted"]
        SERIAL_BUSY["requests_with_busy"] += 1
    return status, headers, reply


def post_ops(server: Server, path: str, ops: Sequence[Tuple], what: str,
             chunk: int = MAX_BATCH) -> int:
    """Posts ``ops`` in batches; every operation must change the graph. Returns the commit
    position of the last answer. A ``503 busy`` is retried as amendment A5 says (only D and
    B1 can see one: elsewhere a single client builds the graphs)."""
    version = -1
    for start in range(0, len(ops), chunk):
        part = ops[start:start + chunk]
        status, headers, reply = serial_req(server, "POST", path, encode(part))
        check_batch(status, reply, len(part), what)
        version = int(headers.get("x-knotrel-state-version", "-1"))
    return version


def create_graph(server: Server, body: Dict[str, Any]) -> Dict[str, Any]:
    status, _, reply = server.req("POST", "/v1/graphs", json.dumps(body).encode())
    if status != 201 or not isinstance(reply, dict):
        raise InfrastructureFailure(f"POST /v1/graphs {body}: {status} {str(reply)[:300]}")
    return reply


def graph_resource(server: Server, gid: str) -> Dict[str, Any]:
    status, _, reply = server.req("GET", f"/v1/graphs/{gid}")
    if status != 200:
        raise InfrastructureFailure(f"GET /v1/graphs/{gid}: {status} {reply}")
    return reply


def list_graphs(server: Server) -> List[Dict[str, Any]]:
    out, after = [], None
    while True:
        path = "/v1/graphs?limit=100" + (f"&after={after}" if after else "")
        status, _, reply = server.req("GET", path)
        if status != 200:
            raise InfrastructureFailure(f"GET /v1/graphs: {status} {reply}")
        out.extend(reply["graphs"])
        after = reply.get("next_after")
        if not after:
            return out


def prefix(gid: Optional[str]) -> str:
    return "/v1" if gid is None else f"/v1/graphs/{gid}"


def gate(server: Server, gid: Optional[str], model: Model, what: str,
         version: Optional[int] = None, oracle: Optional[List] = None) -> Dict[str, Any]:
    """Counts, commit position and oracle answers of a graph against ``model``."""
    status, headers, stats = server.req("GET", prefix(gid) + "/stats")
    if status != 200:
        raise GateFailure(f"{what}: stats {status} {stats}")
    expected_version = model.version if version is None else version
    reached = {"node_count": stats.get("node_count"), "edge_count": stats.get("edge_count"),
               "state_version": stats.get("state_version")}
    wanted = {"node_count": model.n, "edge_count": len(model.edges),
              "state_version": str(expected_version)}
    if reached != wanted:
        raise GateFailure(f"{what}: state {reached}, expected {wanted}")
    pairs = oracle if oracle is not None else model.oracle()
    answers = []
    for start in range(0, len(pairs), MAX_BATCH):
        chunk = pairs[start:start + MAX_BATCH]
        status, _, reply = server.req("POST", prefix(gid) + "/batch",
                                      encode([("q", a, b) for a, b, _ in chunk]))
        results = reply.get("results") if status == 200 and isinstance(reply, dict) else None
        if not isinstance(results, list) or len(results) != len(chunk):
            raise GateFailure(f"{what}: oracle batch {status} {str(reply)[:300]}")
        answers.extend(item.get("connected") for item in results)
    wrong = sum(a != e for a, (_, _, e) in zip(answers, pairs))
    if wrong:
        raise GateFailure(f"{what}: {wrong} of {len(pairs)} connected answers differ")
    return {**reached, "oracle_pairs": len(pairs), "oracle_wrong": 0,
            "oracle_sha256": n1.answers_digest([bool(a) for a in answers])}


# --- Client processes (spawned) ---------------------------------------------------------------

def _own_nodes(n: int, w: int, k: int) -> int:
    return (n - w + k - 1) // k


def client_proc(spec: Dict[str, Any], queue: Any) -> None:
    """A closed-loop client in its own process. ``spec["kind"]``: ``write`` (toggles of its
    own edges, batch ``spec["batch"]``), ``read`` (``connected`` x ``spec["batch"]`` over
    ``spec["pairs"]``) or ``m3`` (residency reader with occasional writes)."""
    try:
        queue.put(_client(spec))
    except Exception as error:  # noqa: BLE001 - reported to the parent
        queue.put({"index": spec["index"], "error": repr(error)})


def _client(spec: Dict[str, Any]) -> Dict[str, Any]:
    rng = random.Random(spec["seed"])
    conn = n1.Client(spec["port"])
    kind, batch = spec["kind"], spec["batch"]
    n, w, k = spec.get("n", 0), spec.get("w", 0), spec.get("k", 1)
    base = spec.get("base") or set()
    own: List[Tuple[int, int]] = []
    ownset: set = set()
    count = _own_nodes(n, w, k) if kind == "write" else 0
    records: List[Tuple[int, int, int, int]] = []
    ops_log: List[Tuple[int, List[Tuple]]] = []
    codes: Counter = Counter()
    late = time.time_ns() > spec["t_start"]
    while time.time_ns() < spec["t_start"]:
        time.sleep(0.0005)
    path = spec["path"]
    m3_models: Dict[str, Dict[str, Any]] = {}
    sequence = 0
    a5: Counter = Counter()
    a5_lat: List[int] = []
    while True:
        now = time.time_ns()
        if now >= spec["t_end"]:
            break
        headers = None
        undo: List[Tuple[str, Tuple[int, int]]] = []
        if kind == "write" or (kind == "m3" and sequence % 10 == 9):
            if kind == "m3":
                gid = spec["order"][sequence % len(spec["order"])] if spec["cyclic"] else \
                    rng.choice(spec["graphs"])
                path = f"/v1/graphs/{gid}/batch"
                state = m3_models.setdefault(gid, {"own": [], "set": set()})
                own, ownset = state["own"], state["set"]
                n, base = spec["m_n"], spec["bases"][gid]
                count = _own_nodes(n, w, k)
                headers = {"idempotency-key": f"m3-{spec['phase']}-{w}-{sequence}"}
            ops = []
            for _ in range(batch):
                if own and rng.random() < 0.5:
                    idx = rng.randrange(len(own))
                    edge = own[idx]
                    own[idx] = own[-1]
                    own.pop()
                    ownset.discard(edge)
                    undo.append(("c", edge))
                    ops.append(("c", edge[0], edge[1]))
                else:
                    while True:
                        a = w + k * rng.randrange(count)
                        b = w + k * rng.randrange(count)
                        if a == b:
                            continue
                        edge = key(a, b)
                        if edge in base or edge in ownset:
                            continue
                        break
                    own.append(edge)
                    ownset.add(edge)
                    undo.append(("l", edge))
                    ops.append(("l", edge[0], edge[1]))
        else:
            if kind == "m3":
                gid = spec["order"][sequence % len(spec["order"])] if spec["cyclic"] else \
                    rng.choice(spec["graphs"])
                path = f"/v1/graphs/{gid}/batch"
                pairs = spec["pairs"][gid]
            else:
                pairs = spec["pairs"]
            ops = [("q",) + pairs[rng.randrange(len(pairs))] for _ in range(batch)]
        body = encode(ops)
        sequence += 1
        attempts = 0
        while True:
            t0 = time.perf_counter_ns()
            send = time.time_ns()

            def attempt() -> Tuple[int, Dict[str, str], Any]:
                try:
                    return conn.request("POST", path, body, headers)
                except (OSError, http.client.HTTPException) as error:
                    return 0, {}, {"code": f"transport:{type(error).__name__}"}

            if spec.get("busy_retry"):
                # A5: one record per logical request, end to end over its attempts.
                status, rh, reply, info = busy_retry(attempt)
                a5["logical"] += 1
                a5["attempts"] += info["attempts"]
                a5["busy"] += info["busy"]
                a5["retries"] += info["attempts"] - 1
                a5["exhausted"] += info["exhausted"]
                if info["busy"]:
                    codes["busy"] += info["busy"]
                    a5_lat.append(info["e2e_ns"])
            else:
                status, rh, reply = attempt()
            lat = time.perf_counter_ns() - t0
            code = reply.get("code") if isinstance(reply, dict) and status != 200 else None
            if code == "busy" and spec.get("busy_retry"):
                code = "busy_exhausted"
            records.append((send, lat, status, int(rh.get("x-knotrel-state-version", -1))))
            if status != 200:
                codes[code or str(status)] += 1
            # A write that timed out waiting for a load is retried with its key until it has
            # a definite outcome (durable idempotency); memory_busy applied nothing.
            if headers and code == "request_timeout" and attempts < 20:
                attempts += 1
                continue
            break
        is_write = ops and ops[0][0] in ("l", "c")
        if status == 200 and is_write:
            if kind == "m3":
                ops_log.append((gid, ops))  # type: ignore[arg-type]
            elif spec.get("record_ops"):
                ops_log.append((int(rh.get("x-knotrel-state-version", -1)), ops))
        elif is_write:
            for what, edge in reversed(undo):
                if what == "l":
                    own.remove(edge)
                    ownset.discard(edge)
                else:
                    own.append(edge)
                    ownset.add(edge)
            if code not in spec.get("counted", ()):
                break
        elif status != 200 and code not in spec.get("counted", ()):
            break
    conn.close()
    out = {"index": spec["index"], "kind": kind, "late": late, "records": records,
           "codes": dict(codes), "ops": ops_log}
    if spec.get("busy_retry"):
        out["a5"] = dict(a5, busy_e2e_ns=a5_lat)
    return out


def run_clients(specs: List[Dict[str, Any]], lead_s: float = 4.0) -> List[Dict[str, Any]]:
    """Runs every spec in its own spawned process from a common start instant."""
    ctx = mp.get_context("spawn")
    queue = ctx.Queue()
    t_start = time.time_ns() + int(lead_s * 1e9)
    procs = []
    for index, spec in enumerate(specs):
        spec = dict(spec, index=index, t_start=t_start,
                    t_end=t_start + int(spec["duration_s"] * 1e9))
        proc = ctx.Process(target=client_proc, args=(spec, queue), daemon=True)
        proc.start()
        procs.append(proc)
    longest = max(s["duration_s"] for s in specs)
    results = []
    for _ in specs:
        try:
            results.append(queue.get(timeout=lead_s + longest + 300))
        except Exception as error:  # noqa: BLE001
            raise InfrastructureFailure(f"client process did not report: {error!r}")
    for proc in procs:
        proc.join(timeout=30)
    results.sort(key=lambda r: r["index"])
    for result in results:
        if "error" in result:
            raise InfrastructureFailure(f"client {result['index']}: {result['error']}")
        result["t_start"] = t_start
    return results


def window(results: List[Dict[str, Any]], kinds: Sequence[str], t_from: int, t_to: int
           ) -> Dict[str, Any]:
    """Requests sent at or after ``t_from`` and answered by ``t_to`` (epoch ns)."""
    lats, ok, errors = [], 0, Counter()
    for result in results:
        if result["kind"] not in kinds:
            continue
        for send, lat, status, _ in result["records"]:
            if send >= t_from and send + lat <= t_to:
                lats.append(lat)
                if status == 200:
                    ok += 1
                else:
                    errors[status] += 1
    seconds = (t_to - t_from) / 1e9
    return {"requests": len(lats), "ok": ok, "errors": dict(errors),
            "ok_per_s": ok / seconds if seconds > 0 else None, "latency_ns": percentiles(lats)}


def client_errors(results: List[Dict[str, Any]], counted: Sequence[str] = ()) -> Dict[str, int]:
    total: Counter = Counter()
    for result in results:
        for code, value in result["codes"].items():
            total[code] += value
    unexpected = {c: v for c, v in total.items() if c not in counted}
    if unexpected:
        raise GateFailure(f"client errors {unexpected}")
    return dict(total)


def writer_specs(port: int, path: str, clients: int, batch: int, n: int, base: set,
                 duration: float, seed: int, record_ops: bool = False) -> List[Dict[str, Any]]:
    """Writers of the D and B1 blocks, which retry ``503 busy`` (amendment A5)."""
    return [{"kind": "write", "port": port, "path": path, "batch": batch, "n": n, "w": w,
             "k": clients, "base": base, "seed": seed + w, "duration_s": duration,
             "record_ops": record_ops, "busy_retry": True, "counted": A5_CODES}
            for w in range(clients)]


def a5_summary(results: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Amendment A5 report of one observation: logical requests, attempts, busy refusals,
    retries, exhausted retries, the end-to-end latency of the requests that met a busy, and
    the busy refusals of the serial requests (builds, D3 tail)."""
    total: Counter = Counter()
    lats: List[int] = []
    for result in results:
        a5 = result.get("a5") or {}
        for name in ("logical", "attempts", "busy", "retries", "exhausted"):
            total[name] += a5.get(name, 0)
        lats.extend(a5.get("busy_e2e_ns", ()))
    out = {name: total[name] for name in ("logical", "attempts", "busy", "retries", "exhausted")}
    out["busy_e2e_ns"] = percentiles(lats)
    out["serial"] = dict(SERIAL_BUSY)
    return out


def apply_writer_ops(model: Model, results: List[Dict[str, Any]],
                     up_to: Optional[int] = None) -> Model:
    """Applies the acknowledged batches in commit order (up to commit position ``up_to``);
    the positions must be contiguous from the model's."""
    batches = sorted((v, ops) for r in results if r["kind"] == "write" for v, ops in r["ops"])
    out = model.copy()
    for version, ops in batches:
        if up_to is not None and version > up_to:
            break
        if version - len(ops) != out.version:
            raise GateFailure(f"acknowledged batches not contiguous at {out.version} "
                              f"(next ends at {version} with {len(ops)} operations)")
        out.apply(ops)
    return out


# --- Shared setup -----------------------------------------------------------------------------

class Ctx:
    def __init__(self, binary: Path, out: Path, profile: str, raw) -> None:
        self.binary, self.out, self.profile, self.raw = binary, out, profile, raw
        self.p = PROFILES[profile]
        self.rng = random.Random(ORDER_SEED)
        self.graphs: Dict[Tuple[int, int], Tuple[List[Tuple[int, int]], set]] = {}
        self.records = 0

    def graph(self, n: int, seed: int = GRAPH_SEED) -> Tuple[List[Tuple[int, int]], set]:
        if (n, seed) not in self.graphs:
            edges = n1.sparse_graph(n, seed)
            self.graphs[(n, seed)] = (edges, {key(a, b) for a, b in edges})
        return self.graphs[(n, seed)]

    def work(self, name: str) -> Path:
        SERIAL_BUSY.clear()
        path = self.out / "work" / name
        if path.exists():
            shutil.rmtree(path)
        path.mkdir(parents=True)
        return path

    def done(self, path: Path) -> None:
        shutil.rmtree(path, ignore_errors=True)

    def emit(self, record: Dict[str, Any]) -> None:
        record = {"preparatory": self.profile != "full", "profile": self.profile, **record}
        if record.get("block") in A5_BLOCKS and "a5" not in record:
            record["a5"] = {"serial": dict(SERIAL_BUSY)}
        self.raw.write(json.dumps(record) + "\n")
        self.raw.flush()
        self.records += 1
        print(json.dumps({k: record[k] for k in ("block", "config", "obs") if k in record}),
              flush=True)

    def server(self, log: Path, env: Dict[str, str]) -> Server:
        return Server(self.binary, log, env)


def durable_env(data: Path, engine: str = "compact-bfs", default: bool = True,
                extra: Optional[Dict[str, str]] = None) -> Dict[str, str]:
    env = {"KNOTREL_DATA_DIR": str(data), "KNOTREL_ENGINE": engine}
    if default:
        env["KNOTREL_MODE"] = "durable"
    env.update(extra or {})
    return env


def build_default(server: Server, n: int, edges, what: str) -> Model:
    model = Model(n, [])
    ops = build_ops(n, edges)
    version = post_ops(server, "/v1/batch", ops, what)
    model.apply(ops)
    if version != model.version:
        raise GateFailure(f"{what}: commit position {version} after the build, "
                          f"expected {model.version}")
    return model


def build_graph(server: Server, gid: str, n: int, edges, what: str) -> Model:
    model = Model(n, [])
    ops = build_ops(n, edges)
    version = post_ops(server, f"/v1/graphs/{gid}/batch", ops, what)
    model.apply(ops)
    if version != model.version:
        raise GateFailure(f"{what}: commit position {version} after the build, "
                          f"expected {model.version}")
    return model


# --- FS ---------------------------------------------------------------------------------------

def block_fs(ctx: Ctx) -> None:
    work = ctx.work("fs")
    lats = []
    with open(work / "sync.bin", "ab") as handle:
        chunk = os.urandom(4096)
        for _ in range(ctx.p["fs_syncs"]):
            t = time.perf_counter_ns()
            handle.write(chunk)
            handle.flush()
            fcntl.fcntl(handle.fileno(), fcntl.F_FULLFSYNC)
            lats.append(time.perf_counter_ns() - t)
    ctx.emit({"block": "FS", "config": "f_fullfsync_4k_append", "obs": 0,
              "syncs": len(lats), "latency_ns": percentiles(lats),
              "median_ns": statistics.median(lats)})
    ctx.done(work)


# --- D ----------------------------------------------------------------------------------------

def block_d1(ctx: Ctx) -> None:
    p = ctx.p
    n = p["n"]
    edges, base = ctx.graph(n)
    configs = [("default", c, b) for b in (1, 64) for c in (1, 4, 16)] + [("created", 16, 64)]
    units = [(cfg, obs) for cfg in configs for obs in range(p["obs"])]
    ctx.rng.shuffle(units)
    for (target, clients, batch), obs in units:
        name = f"{target}-c{clients}-b{batch}"
        work = ctx.work(f"d1-{name}-{obs}")
        data = work / "data"
        data.mkdir()
        server = ctx.server(work / "server.log", durable_env(data, default=target == "default"))
        try:
            server.wait_health()
            if target == "default":
                model = build_default(server, n, edges, f"D1 {name}")
                path, wal = "/v1/batch", data / "graphs" / "default" / "wal"
            else:
                gid = create_graph(server, {"mode": "durable"})["id"]
                model = build_graph(server, gid, n, edges, f"D1 {name}")
                path, wal = f"/v1/graphs/{gid}/batch", data / "graphs" / gid / "wal"
            snaps = wal.parent / "snapshots"
            wal_before, snaps_before = dir_bytes(wal), dir_bytes(snaps)
            duration = p["warm_s"] + p["window_s"]
            results = run_clients(writer_specs(server.port, path, clients, batch, n, base,
                                               duration, WRITER_SEED + obs * 100))
            client_errors(results, A5_CODES)
            t0 = results[0]["t_start"]
            stats = window(results, ("write",), t0 + int(p["warm_s"] * 1e9),
                           t0 + int(duration * 1e9))
            acked = sum(1 for r in results for rec in r["records"] if rec[2] == 200)
            wal_after, snaps_after = dir_bytes(wal), dir_bytes(snaps)
            checkpointed = snaps_after["files"] != snaps_before["files"]
            log_bytes = wal_after["bytes"] - wal_before["bytes"]
            final = int(server.req("GET", prefix(None if target == "default" else gid)
                                   + "/stats")[2]["state_version"])
            if final != model.version + acked * batch:
                raise GateFailure(f"D1 {name}: commit position {final}, expected "
                                  f"{model.version + acked * batch}")
            ctx.emit({"block": "D1", "config": name, "obs": obs, "target": target,
                      "clients": clients, "batch": batch, "window": stats,
                      "batches_per_s": stats["ok_per_s"],
                      "ops_per_s": None if stats["ok_per_s"] is None
                      else stats["ok_per_s"] * batch,
                      "acked_batches_total": acked, "late_clients": sum(r["late"] for r in results),
                      "log_bytes": None if checkpointed else log_bytes,
                      "log_bytes_per_batch": None if checkpointed or not acked
                      else log_bytes / acked,
                      "log_bytes_per_op": None if checkpointed or not acked
                      else log_bytes / (acked * batch),
                      "checkpoint_during_run": checkpointed, "wal_after": wal_after,
                      "commit_position": final, "a5": a5_summary(results)})
        finally:
            server.stop()
        ctx.done(work)


def block_d2(ctx: Ctx) -> None:
    p = ctx.p
    n = p["n"]
    edges, base = ctx.graph(n)
    model0 = Model(n, edges, 0)
    for obs in range(p["obs"]):
        work = ctx.work(f"d2-{obs}")
        data = work / "data"
        data.mkdir()
        server = ctx.server(work / "server.log", durable_env(data))
        try:
            server.wait_health()
            build_default(server, n, edges, "D2")
            pairs = [(a, b) for a, b, _ in model0.oracle()]
            order = ["readers", "readers+writers"] if obs % 2 == 0 else \
                ["readers+writers", "readers"]
            duration = p["warm_s"] + p["window_s"]
            for phase in order:
                specs = [{"kind": "read", "port": server.port, "path": "/v1/batch", "batch": 8,
                          "pairs": pairs, "seed": WRITER_SEED + 1000 + obs * 50 + r,
                          "duration_s": duration, "busy_retry": True, "counted": A5_CODES}
                         for r in range(12)]
                if phase == "readers+writers":
                    specs += writer_specs(server.port, "/v1/batch", 4, 64, n, base, duration,
                                          WRITER_SEED + 2000 + obs * 50)
                results = run_clients(specs)
                client_errors(results, A5_CODES)
                t0 = results[0]["t_start"]
                lo, hi = t0 + int(p["warm_s"] * 1e9), t0 + int(duration * 1e9)
                ctx.emit({"block": "D2", "config": phase, "obs": obs, "position": order.index(phase),
                          "reads": window(results, ("read",), lo, hi),
                          "writes": window(results, ("write",), lo, hi),
                          "late_clients": sum(r["late"] for r in results),
                          "a5": a5_summary(results)})
        finally:
            server.stop()
        ctx.done(work)


RECOVERED = re.compile(r'durable graph recovered graph_id="?(\S+?)"? report=RecoveryReport '
                       r'\{ checkpoint: (.*?), skipped_checkpoints: .*?, replayed: (\d+), '
                       r'position: CommitPosition\((\d+)\) \}')


def tail_ops(rng: random.Random, model: Model, base: set, own: List, ownset: set,
             count: int) -> List[Tuple]:
    ops = []
    n = model.n
    for _ in range(count):
        if own and rng.random() < 0.5:
            idx = rng.randrange(len(own))
            edge = own[idx]
            own[idx] = own[-1]
            own.pop()
            ownset.discard(edge)
            ops.append(("c", edge[0], edge[1]))
        else:
            while True:
                a, b = rng.randrange(n), rng.randrange(n)
                edge = key(a, b)
                if a != b and edge not in base and edge not in ownset:
                    break
            own.append(edge)
            ownset.add(edge)
            ops.append(("l", edge[0], edge[1]))
    return ops


def block_d3(ctx: Ctx) -> None:
    p = ctx.p
    n = p["n"]
    edges, base = ctx.graph(n)
    units = [(e, t, obs) for e in SELECTED_ENGINES for t in ("short", "long")
             for obs in range(p["obs"])]
    ctx.rng.shuffle(units)
    for engine, tail, obs in units:
        name = f"{engine}-{tail}"
        work = ctx.work(f"d3-{name}-{obs}")
        data = work / "data"
        data.mkdir()
        wal = data / "graphs" / "default" / "wal"
        rng = random.Random(WRITER_SEED + 3000 + obs * 10 + ENGINES.index(engine))
        server = ctx.server(work / "server.log", durable_env(data, engine))
        record: Dict[str, Any] = {"block": "D3", "config": name, "obs": obs, "engine": engine,
                                  "tail": tail}
        try:
            server.wait_health()
            model = build_default(server, n, edges, f"D3 {name}")
            t = time.perf_counter_ns()
            status, _, snap = server.req("POST", "/v1/snapshots", b"")
            record["checkpoint_ns"] = time.perf_counter_ns() - t
            if status != 200 or snap.get("state_version") != str(model.version):
                raise GateFailure(f"D3 {name}: checkpoint {status} {snap}")
            record["checkpoint_bytes"] = snap.get("size_bytes")
            wal_base = dir_bytes(wal)["bytes"]
            own: List = []
            ownset: set = set()
            batch = 64 if tail == "short" else MAX_BATCH
            batches = 0
            while True:
                if tail == "short" and batches >= 16:
                    break
                if tail == "long" and batches % 32 == 0 and \
                        dir_bytes(wal)["bytes"] - wal_base >= p["long_tail"]:
                    break
                ops = tail_ops(rng, model, base, own, ownset, batch)
                status, headers, reply = serial_req(server, "POST", "/v1/batch", encode(ops))
                check_batch(status, reply, len(ops), f"D3 {name} tail")
                model.apply(ops)
                if int(headers.get("x-knotrel-state-version", -1)) != model.version:
                    raise GateFailure(f"D3 {name}: commit position {headers} != {model.version}")
                batches += 1
            record["tail_batches"] = batches
            record["tail_ops"] = batches * batch
            record["tail_log_bytes"] = dir_bytes(wal)["bytes"] - wal_base
            # One more batch in flight when the process is killed.
            final = tail_ops(rng, model, base, own, ownset, batch)
            outcome: Dict[str, Any] = {}

            def send() -> None:
                client = n1.Client(server.port)
                try:
                    outcome["reply"] = client.request("POST", "/v1/batch", encode(final))
                except Exception as error:  # noqa: BLE001
                    outcome["error"] = repr(error)
                finally:
                    client.close()

            sender = threading.Thread(target=send)
            sender.start()
            time.sleep(rng.uniform(0.0, 0.003))
            server.kill()
            sender.join()
            acked_final = "reply" in outcome and outcome["reply"][0] == 200
            record["final_acked"] = acked_final
            record["data_dir"] = dir_bytes(data)
        except BaseException:
            server.kill()
            raise
        # Restart: spawn to /ready; the first ready answer must show every acknowledged write.
        server = ctx.server(work / "server.log", durable_env(data, engine))
        try:
            health = server.wait_health()
            ready = server.ready_ns()
            status, _, stats = server.req("GET", "/v1/stats")
            got = int(stats.get("state_version", -1))
            with_final = model.copy()
            with_final.apply(final)
            allowed = [with_final.version] if acked_final else [model.version,
                                                                with_final.version]
            if got not in allowed:
                kind = "premature ready or lost acknowledged write" if got < model.version \
                    else "wrong commit position"
                raise GateFailure(f"D3 {name}: {kind}: commit position {got} at the first "
                                  f"ready, allowed {allowed}")
            expect = with_final if got == with_final.version else model
            record["final_applied"] = got == with_final.version
            record["gate"] = gate(server, None, expect, f"D3 {name} after restart")
            matches = [RECOVERED.search(line) for line in server.log_lines()]
            matches = [m for m in matches if m and m.group(1) == "default"]
            if matches:
                last = matches[-1]
                record["recovery"] = {"checkpoint": last.group(2),
                                      "replayed": int(last.group(3)),
                                      "position": int(last.group(4))}
                if int(last.group(4)) != got:
                    raise GateFailure(f"D3 {name}: recovered position {last.group(4)} != {got}")
            record.update({"health_ns": health, "ready_ns": ready})
            ctx.emit(record)
        finally:
            server.stop()
        ctx.done(work)


def block_d4(ctx: Ctx) -> None:
    p = ctx.p
    n = p["n"]
    edges, base = ctx.graph(n)
    for setting in ("1048576", "0"):
        work = ctx.work(f"d4-{setting}")
        data = work / "data"
        data.mkdir()
        env = durable_env(data, extra={"KNOTREL_WAL_CHECKPOINT_BYTES": setting})
        server = ctx.server(work / "server.log", env)
        try:
            server.wait_health()
            model = build_default(server, n, edges, "D4")
            gdir = data / "graphs" / "default"
            slow: List[Dict[str, Any]] = []
            fast: List[Tuple[int, List[str]]] = []
            stop = threading.Event()

            def sample_slow() -> None:
                while not stop.is_set():
                    slow.append({"t": time.time_ns(), "wal": dir_bytes(gdir / "wal"),
                                 "snapshots": dir_bytes(gdir / "snapshots"),
                                 "data": dir_bytes(data)})
                    stop.wait(1.0)

            def sample_fast() -> None:
                last: Optional[List[str]] = None
                while not stop.is_set():
                    try:
                        names = sorted(os.listdir(gdir / "snapshots"))
                    except OSError:
                        names = []
                    if names != last:
                        fast.append((time.time_ns(), names))
                        last = names
                    stop.wait(0.01)

            threads = [threading.Thread(target=f, daemon=True) for f in (sample_slow,
                                                                          sample_fast)]
            for thread in threads:
                thread.start()
            results = run_clients(writer_specs(server.port, "/v1/batch", 16, 64, n, base,
                                               p["d4_s"], WRITER_SEED + 4000))
            time.sleep(1.5)
            stop.set()
            for thread in threads:
                thread.join()
            client_errors(results, A5_CODES)
            acked = sum(1 for r in results for rec in r["records"] if rec[2] == 200)
            final = int(server.req("GET", "/v1/stats")[2]["state_version"])
            if final != model.version + acked * 64:
                raise GateFailure(f"D4: commit position {final}, expected "
                                  f"{model.version + acked * 64}")
            t0 = results[0]["t_start"]
            writes = [(send, lat) for r in results for send, lat, status, _ in r["records"]
                      if status == 200]
            ctx.emit({"block": "D4", "config": f"checkpoint_bytes={setting}", "obs": 0,
                      "window": window(results, ("write",), t0, t0 + int(p["d4_s"] * 1e9)),
                      "acked_batches": acked, "t_start": t0,
                      "write_samples": writes, "dir_samples": slow,
                      "snapshot_dir_changes": fast, "commit_position": final,
                      "a5": a5_summary(results)})
        finally:
            server.stop()
        ctx.done(work)


# --- M ----------------------------------------------------------------------------------------

M_ENV = {"KNOTREL_TENANT_MAX_PENDING_JOBS": "1024", "KNOTREL_MAX_PENDING_JOBS": "1024"}


def m_server(ctx: Ctx, work: Path, data: Path, budget: int,
             extra: Optional[Dict[str, str]] = None) -> Server:
    env = {"KNOTREL_DATA_DIR": str(data), "KNOTREL_MEMORY_BUDGET": str(budget), **M_ENV,
           **(extra or {})}
    return ctx.server(work / "server.log", env)


def make_bounded(ctx: Ctx, server: Server, count: int, n: int, what: str,
                 residency: str = "bounded") -> Dict[str, Tuple[Model, int]]:
    """Creates ``count`` durable graphs of ``n`` nodes (seed GRAPH_SEED + i)."""
    out = {}
    for i in range(count):
        edges, _ = ctx.graph(n, GRAPH_SEED + i)
        gid = create_graph(server, {"mode": "durable", "residency": residency})["id"]
        out[gid] = (build_graph(server, gid, n, edges, f"{what} graph {i}"), i)
    return out


def load_counts(metrics: Dict[str, float]) -> Dict[str, float]:
    return {k: v for k, v in metrics.items() if k.startswith(("knotrel_graph_loads",
                                                               "knotrel_graph_unloads",
                                                               "knotrel_memory_"))}


def first_requests(server: Server, gids: List[str], pairs: Dict[str, List]) -> List[Dict]:
    barrier = threading.Barrier(len(gids))
    out: List[Dict] = [{} for _ in gids]

    def one(index: int, gid: str) -> None:
        client = n1.Client(server.port)
        body = encode([("q", a, b) for a, b, _ in pairs[gid][:8]])
        barrier.wait()
        t = time.perf_counter_ns()
        status, _, reply = client.request("POST", f"/v1/graphs/{gid}/batch", body)
        out[index] = {"graph": gid, "latency_ns": time.perf_counter_ns() - t, "status": status,
                      "code": reply.get("code") if isinstance(reply, dict) and status != 200
                      else None}
        client.close()

    threads = [threading.Thread(target=one, args=(i, g)) for i, g in enumerate(gids)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    return out


def check_unloaded(server: Server, gids: Sequence[str], what: str) -> None:
    states = {g["id"]: g.get("residency_state") for g in list_graphs(server)}
    wrong = {g: states.get(g) for g in gids if states.get(g) != "unloaded"}
    if wrong:
        raise InfrastructureFailure(f"{what}: graphs not unloaded at start: "
                                    f"{list(wrong.items())[:3]} ({len(wrong)})")


def block_m2(ctx: Ctx) -> None:
    p = ctx.p
    work = ctx.work("m2")
    data = work / "data"
    data.mkdir()
    budget = 8 << 30
    server = m_server(ctx, work, data, budget)
    try:
        server.wait_health()
        graphs = make_bounded(ctx, server, p["m_graphs"], p["m_n"], "M2")
        big_edges, _ = ctx.graph(p["n"])
        big = create_graph(server, {"mode": "durable", "residency": "bounded"})["id"]
        big_model = build_graph(server, big, p["n"], big_edges, "M2 big")
    finally:
        server.stop()
    pairs = {gid: model.oracle() for gid, (model, _) in graphs.items()}
    big_pairs = big_model.oracle()
    units = [(k, obs) for k in p["m_ks"] for obs in range(p["obs"])]
    ctx.rng.shuffle(units)
    gids = sorted(graphs)
    for k, obs in units:
        server = m_server(ctx, work, data, budget)
        try:
            ready = (server.wait_health(), server.ready_ns())
            check_unloaded(server, gids, "M2")
            before = load_counts(server.metrics())
            chosen = random.Random(ORDER_SEED + k * 10 + obs).sample(gids, k)
            t = time.perf_counter_ns()
            firsts = first_requests(server, chosen, pairs)
            wall = time.perf_counter_ns() - t
            after = load_counts(server.metrics())
            codes = Counter(f["code"] or str(f["status"]) for f in firsts if f["status"] != 200)
            unexpected = {c: v for c, v in codes.items() if c not in COUNTED_CODES}
            if unexpected:
                raise GateFailure(f"M2 K={k}: errors {unexpected}")
            gates = {}
            for gid in chosen:
                model, _ = graphs[gid]
                gates[gid] = gate(server, gid, model, f"M2 K={k} reload {gid}",
                                  oracle=pairs[gid])["state_version"]
            ctx.emit({"block": "M2", "config": f"K={k}", "obs": obs, "k": k,
                      "first_requests": firsts, "wall_ns": wall, "codes": dict(codes),
                      "latency_ns": percentiles([f["latency_ns"] for f in firsts]),
                      "metrics_before": before, "metrics_after": after,
                      "start_ns": ready, "gate": "reloads equal at their unload point",
                      "gated_graphs": len(gates)})
        finally:
            server.stop()
    for obs in range(p["m_big_loads"]):
        server = m_server(ctx, work, data, budget)
        try:
            server.wait_health()
            server.ready_ns()
            check_unloaded(server, [big], "M2 big")
            firsts = first_requests(server, [big], {big: big_pairs})
            if firsts[0]["status"] != 200:
                raise GateFailure(f"M2 big load: {firsts[0]}")
            loaded = [line for line in server.log_lines() if "graph loaded" in line]
            g = gate(server, big, big_model, "M2 big reload", oracle=big_pairs)
            ctx.emit({"block": "M2", "config": "big-100k", "obs": obs,
                      "first_request": firsts[0], "load_log": loaded[-1:], "gate": g,
                      "metrics": load_counts(server.metrics())})
        finally:
            server.stop()
    ctx.done(work)


UNLOADING = re.compile(r"^(\S+)\s.*graph unloading")


def block_m3(ctx: Ctx) -> None:
    p = ctx.p
    work = ctx.work("m3")
    data = work / "data"
    data.mkdir()
    server = m_server(ctx, work, data, 8 << 30)
    try:
        server.wait_health()
        graphs = make_bounded(ctx, server, p["m3_graphs"], p["m_n"], "M3")
        per_graph = max(int(graph_resource(server, gid)["accounted_bytes"]) for gid in graphs)
    finally:
        server.stop()
    budget = int(p["m3_fit"] * per_graph / 0.9)
    gids = sorted(graphs)
    models = {gid: graphs[gid][0] for gid in gids}
    pairs = {gid: [(a, b) for a, b, _ in models[gid].oracle(200)] for gid in gids}
    for phase in ("cyclic", "random"):
        # Writers never touch an edge present at the start of the phase.
        bases = {gid: set(models[gid].edges) for gid in gids}
        log = work / f"server-{phase}.log"
        server = Server(ctx.binary, log, {"KNOTREL_DATA_DIR": str(data),
                                          "KNOTREL_MEMORY_BUDGET": str(budget), **M_ENV})
        try:
            server.wait_health()
            server.ready_ns()
            check_unloaded(server, gids, f"M3 {phase}")
            samples: List[Dict[str, Any]] = []
            stop = threading.Event()

            def sample() -> None:
                client = n1.Client(server.port)
                while not stop.is_set():
                    status, _, text = client.request("GET", "/metrics")
                    if status == 200 and isinstance(text, str):
                        values = {}
                        for line in text.splitlines():
                            if line.startswith(("knotrel_memory_", "knotrel_graph_loads",
                                                "knotrel_graph_unloads")):
                                name, _, value = line.rpartition(" ")
                                values[name] = float(value)
                        samples.append({"t": time.time_ns(), **values})
                    stop.wait(1.0)
                client.close()

            sampler = threading.Thread(target=sample, daemon=True)
            sampler.start()
            specs = [{"kind": "m3", "port": server.port, "path": "", "batch": 8, "w": c,
                      "k": 8, "m_n": p["m_n"], "graphs": gids, "bases": bases, "pairs": pairs,
                      "order": gids[c * 5 % len(gids):] + gids[:c * 5 % len(gids)],
                      "cyclic": phase == "cyclic", "phase": phase,
                      "seed": WRITER_SEED + 5000 + c + (100 if phase == "random" else 0),
                      "duration_s": p["m3_s"], "counted": COUNTED_CODES} for c in range(8)]
            results = run_clients(specs)
            stop.set()
            sampler.join()
            codes = client_errors(results, COUNTED_CODES)
            # Writes in client order per graph: clients own disjoint edges, so the order
            # between clients does not change the final edge set.
            for result in results:
                for gid, ops in result["ops"]:
                    models[gid].apply(ops)
            gated = 0
            for gid in gids:
                gate(server, gid, models[gid], f"M3 {phase} {gid}")
                gated += 1
            stamps = [m.group(1) for m in (UNLOADING.match(line) for line in
                                           server.log_lines()) if m]
            t0 = results[0]["t_start"]
            ctx.emit({"block": "M3", "config": phase, "obs": 0, "budget": budget,
                      "graph_accounted_bytes": per_graph,
                      "requests": window(results, ("m3",), t0, t0 + int(p["m3_s"] * 1e9)),
                      "codes": codes, "metric_samples": samples, "unloading_stamps": stamps,
                      "gated_graphs": gated})
        finally:
            server.stop()
    ctx.done(work)


def block_m4(ctx: Ctx) -> None:
    p = ctx.p
    budget = 8 << 30
    for count in (p["m4_counts"] if SELECTED_ENGINES == list(ENGINES) else ()):
        work = ctx.work(f"m4a-{count}")
        data = work / "data"
        data.mkdir()
        server = m_server(ctx, work, data, budget)
        try:
            server.wait_health()
            empty = steady_rss(server.proc.pid)
            empty_accounted = server.metrics().get("knotrel_memory_accounted_bytes")
            make_bounded(ctx, server, count, 100, f"M4a {count}", residency="resident")
            time.sleep(1.0)
            rss = steady_rss(server.proc.pid)
            accounted = server.metrics().get("knotrel_memory_accounted_bytes")
            ctx.emit({"block": "M4", "config": f"a-{count}-graphs", "obs": 0, "graphs": count,
                      "rss_empty_kib": empty, "rss_kib": rss,
                      "accounted_empty_bytes": empty_accounted, "accounted_bytes": accounted,
                      "rss_per_graph_bytes": None if rss is None or empty is None
                      else (rss - empty) * 1024 / count})
        finally:
            server.stop()
        ctx.done(work)
    n = p["n"]
    edges, base = ctx.graph(n)
    for engine in SELECTED_ENGINES:
        work = ctx.work(f"m4b-{engine}")
        data = work / "data"
        data.mkdir()
        server = m_server(ctx, work, data, budget)
        try:
            server.wait_health()
            empty = steady_rss(server.proc.pid)
            gid = create_graph(server, {"mode": "durable", "engine": engine})["id"]
            build_graph(server, gid, n, edges, f"M4b {engine}")
            time.sleep(1.0)
            rss = steady_rss(server.proc.pid)
            accounted = int(graph_resource(server, gid)["accounted_bytes"])
            ctx.emit({"block": "M4", "config": f"b-{engine}", "obs": 0, "engine": engine,
                      "rss_empty_kib": empty, "rss_kib": rss, "graph_accounted_bytes": accounted,
                      "rss_over_empty_per_accounted": None if rss is None or empty is None
                      else (rss - empty) * 1024 / accounted})
        finally:
            server.stop()
        ctx.done(work)
    for engine in [e for e in ("hdt", "cluster-forest") if e in SELECTED_ENGINES]:
        work = ctx.work(f"m4c-{engine}")
        data = work / "data"
        data.mkdir()
        # Built without a graph budget (a build near the budget is refused by the upfront
        # growth reservation), then restarted with a graph budget of 1.05 times the built
        # graph's accounted bytes: the cut batches run near that budget.
        server = m_server(ctx, work, data, budget)
        try:
            server.wait_health()
            gid = create_graph(server, {"mode": "durable", "engine": engine})["id"]
            model = build_graph(server, gid, n, edges, f"M4c {engine}")
            built = int(graph_resource(server, gid)["accounted_bytes"])
        finally:
            server.stop()
        graph_budget = int(built * 1.05)
        server = m_server(ctx, work, data, budget,
                          {"KNOTREL_GRAPH_MEMORY_BUDGET": str(graph_budget)})
        try:
            server.wait_health()
            server.ready_ns()
            restarted = int(graph_resource(server, gid)["accounted_bytes"])
            gate(server, gid, model, f"M4c {engine} after restart")
            order = sorted(model.edges)
            random.Random(ORDER_SEED + 7).shuffle(order)
            series, codes = [], Counter()
            for index in range(p["m4_cut_batches"]):
                part = order[index * 64:(index + 1) * 64]
                if not part:
                    break
                ops = [("c", a, b) for a, b in part]
                status, _, reply = server.req("POST", f"/v1/graphs/{gid}/batch", encode(ops))
                if status == 200:
                    check_batch(status, reply, len(ops), f"M4c {engine}")
                    model.apply(ops)
                else:
                    code = reply.get("code") if isinstance(reply, dict) else str(status)
                    if code not in COUNTED_CODES:
                        raise GateFailure(f"M4c {engine}: {status} {reply}")
                    codes[code] += 1
                series.append({"batch": index, "status": status,
                               "accounted_bytes": int(graph_resource(server, gid)
                                                      ["accounted_bytes"])})
            g = gate(server, gid, model, f"M4c {engine}")
            ctx.emit({"block": "M4", "config": f"c-{engine}", "obs": 0, "engine": engine,
                      "built_accounted_bytes": built, "graph_budget": graph_budget,
                      "restarted_accounted_bytes": restarted,
                      "series": series, "codes": dict(codes),
                      "max_overshoot_bytes": max(0, max(s["accounted_bytes"] for s in series)
                                                 - graph_budget) if series else 0,
                      "gate": g})
        finally:
            server.stop()
        ctx.done(work)


# --- B ----------------------------------------------------------------------------------------

def b_env(data: Path, backups: Path) -> Dict[str, str]:
    return {"KNOTREL_DATA_DIR": str(data), "KNOTREL_BACKUP_DIR": str(backups)}


def timed_with_samples(server: Server, call: Callable[[], Tuple[int, Dict, Any]],
                       dirs: Sequence[Path]) -> Dict[str, Any]:
    """Runs ``call`` with RSS (10 ms) and directory-size (50 ms) sampling and the server's
    CPU time around it."""
    sizes: List[int] = []
    stop = threading.Event()

    def sample_dirs() -> None:
        while not stop.is_set():
            sizes.append(sum(dir_bytes(d)["bytes"] for d in dirs))
            stop.wait(0.05)

    cpu0 = cpu_seconds(server.proc.pid)
    thread = threading.Thread(target=sample_dirs, daemon=True)
    thread.start()
    with n1.RssSampler(server.proc.pid) as rss:
        t = time.perf_counter_ns()
        status, headers, reply = call()
        wall = time.perf_counter_ns() - t
    stop.set()
    thread.join()
    cpu1 = cpu_seconds(server.proc.pid)
    return {"status": status, "reply": reply, "wall_ns": wall,
            "rss_peak_kib": max(rss.samples) if rss.samples else None,
            "cpu_s": None if cpu0 is None or cpu1 is None else cpu1 - cpu0,
            "dir_bytes_first": sizes[0] if sizes else None,
            "dir_bytes_peak": max(sizes) if sizes else None}


def block_b(ctx: Ctx, blocks: Sequence[str]) -> None:
    """B1 and B2 share their graphs and backups."""
    p = ctx.p
    for size_name, n in (("100k", p["n"]), ("1m", p["n_big"])):
        edges, base = ctx.graph(n)
        work = ctx.work(f"b-{size_name}")
        data, backups = work / "data", work / "backups"
        data.mkdir()
        backups.mkdir()
        server = ctx.server(work / "server.log", b_env(data, backups))
        try:
            server.wait_health()
            A5_ACTIVE[0] = "B1" in blocks
            gid = create_graph(server, {"mode": "durable"})["id"]
            model = build_graph(server, gid, n, edges, f"B {size_name}")
            rss_steady = steady_rss(server.proc.pid)
            taken: List[Tuple[str, Model, int]] = []
            for obs in range(p["obs_b"]):
                backup_id = f"b-{size_name}-{obs}"
                body = json.dumps({"backup_id": backup_id}).encode()
                record: Dict[str, Any] = {"block": "B1", "config": size_name, "obs": obs,
                                          "rss_steady_kib": rss_steady}
                if size_name == "100k":
                    # 4 writers; the backup is requested at mid-window.
                    holder: Dict[str, Any] = {}

                    def writers() -> None:
                        holder["results"] = run_clients(writer_specs(
                            server.port, f"/v1/graphs/{gid}/batch", 4, 64, n,
                            set(model.edges),
                            p["b_window_s"], WRITER_SEED + 6000 + obs * 10, record_ops=True),
                            lead_s=3.0)

                    thread = threading.Thread(target=writers)
                    thread.start()
                    time.sleep(3.0 + p["b_window_s"] / 2)
                    side = n1.Client(server.port)
                    version_at_request = int(side.request("GET", f"/v1/graphs/{gid}/stats")[2]
                                             ["state_version"])
                    side.close()
                    t_req = time.time_ns()
                    result = timed_with_samples(server, lambda: server.req(
                        "POST", f"/v1/graphs/{gid}/backups", body), [backups])
                    t_done = time.time_ns()
                    thread.join()
                    results = holder["results"]
                    client_errors(results, A5_CODES)
                    during = [lat for r in results for send, lat, st, _ in r["records"]
                              if st == 200 and send < t_done and send + lat > t_req]
                    outside = [lat for r in results for send, lat, st, _ in r["records"]
                               if st == 200 and not (send < t_done and send + lat > t_req)]
                    record.update({"write_during_ns": percentiles(during),
                                   "write_outside_ns": percentiles(outside),
                                   "version_at_request": version_at_request})
                else:
                    results = []
                    result = timed_with_samples(server, lambda: server.req(
                        "POST", f"/v1/graphs/{gid}/backups", body), [backups])
                if result["status"] != 201:
                    raise GateFailure(f"B1 {size_name}: backup {result['status']} "
                                      f"{result['reply']}")
                reply = result.pop("reply")
                end = int(reply["end_position"])
                at_backup = apply_writer_ops(model, results, up_to=end)
                if at_backup.version != end:
                    raise GateFailure(f"B1 {size_name}: acknowledged batches reach "
                                      f"{at_backup.version}, backup end position {end}")
                model = apply_writer_ops(model, results)
                taken.append((backup_id, at_backup, end))
                record["a5"] = a5_summary(results)
                record.update({**result, "backup": reply, "size_bytes": reply.get("size_bytes"),
                               "end_position": end,
                               "gap_positions": None if "version_at_request" not in record
                               else end - record["version_at_request"]})
                ctx.emit(record)
            final = int(server.req("GET", f"/v1/graphs/{gid}/stats")[2]["state_version"])
            if final != model.version:
                raise GateFailure(f"B {size_name}: commit position {final} != {model.version}")
            A5_ACTIVE[0] = False
            if "B2" in blocks:
                for obs, (backup_id, at_backup, end) in enumerate(taken):
                    result = timed_with_samples(server, lambda: server.req(
                        "POST", f"/v1/backups/{backup_id}/restore", b"{}"), [data])
                    if result["status"] != 201:
                        raise GateFailure(f"B2 {size_name}: restore {result['status']} "
                                          f"{result['reply']}")
                    reply = result.pop("reply")
                    new = reply["id"]
                    g = gate(server, new, at_backup, f"B2 restore {backup_id}", version=end)
                    status, _, _ = server.req("DELETE", f"/v1/graphs/{new}")
                    ctx.emit({"block": "B2", "config": f"restore-{size_name}", "obs": obs,
                              **result, "restore": reply.get("restore"), "gate": g,
                              "delete_status": status})
                if size_name == "100k":
                    for obs, (backup_id, at_backup, end) in enumerate(taken):
                        before = int(server.req("GET", f"/v1/graphs/{gid}/stats")[2]
                                     ["state_version"])
                        result = timed_with_samples(server, lambda: server.req(
                            "POST", f"/v1/graphs/{gid}/replace",
                            json.dumps({"backup_id": backup_id}).encode()), [data])
                        if result["status"] != 200:
                            raise GateFailure(f"B2 replace: {result['status']} "
                                              f"{result['reply']}")
                        reply = result.pop("reply")
                        g = gate(server, gid, at_backup, f"B2 replace {backup_id}",
                                 version=end + before + 1)
                        ctx.emit({"block": "B2", "config": "replace-100k", "obs": obs,
                                  **result, "restore": reply.get("restore"), "gate": g,
                                  "position_before": before})
        finally:
            server.stop()
        ctx.done(work)
    if "B2" in blocks:
        block_b2_drill(ctx)


def block_b2_drill(ctx: Ctx) -> None:
    p = ctx.p
    n = p["n"]
    edges, _ = ctx.graph(n)
    for obs in range(p["obs_drill"]):
        work = ctx.work(f"b2-drill-{obs}")
        data, backups = work / "data", work / "backups"
        data.mkdir()
        backups.mkdir()
        server = ctx.server(work / "server.log", b_env(data, backups))
        try:
            server.wait_health()
            gid = create_graph(server, {"mode": "durable"})["id"]
            model = build_graph(server, gid, n, edges, "B2 drill")
            backup_id = f"drill-{obs}"
            status, _, reply = server.req("POST", f"/v1/graphs/{gid}/backups",
                                          json.dumps({"backup_id": backup_id}).encode())
            if status != 201:
                raise GateFailure(f"B2 drill backup: {status} {reply}")
        finally:
            server.kill()
        shutil.rmtree(data)
        data.mkdir()
        server = ctx.server(work / "server.log", b_env(data, backups))
        try:
            health = server.wait_health()
            status, _, reply = server.req("POST", f"/v1/backups/{backup_id}/restore",
                                          json.dumps({"keep_graph_id": True}).encode())
            restored = server.elapsed()
            if status != 201 or reply.get("id") != gid:
                raise GateFailure(f"B2 drill restore: {status} {reply}")
            g = gate(server, gid, model, "B2 drill", version=model.version)
            ctx.emit({"block": "B2", "config": "drill-100k", "obs": obs, "health_ns": health,
                      "spawn_to_restored_ns": restored, "restore": reply.get("restore"),
                      "gate": g})
        finally:
            server.stop()
        ctx.done(work)


# --- P ----------------------------------------------------------------------------------------

P_SOURCE, P_EPOCH, P_POSITION, P_SESSION = "p1-source", "e1", "p0", "p1-feeder"


class GraphFeeder:
    """Per-graph feeder routes on a created ``source_managed`` graph."""

    def __init__(self, server: Server, gid: str) -> None:
        self.server, self.gid = server, gid
        status, headers, _ = server.req("GET", f"/v1/graphs/{gid}/stats")
        self.instance = headers.get("x-knotrel-instance-id")
        if not self.instance:
            status, headers, _ = server.req("GET", "/v1/stats")
            self.instance = headers.get("x-knotrel-instance-id")
        if not self.instance:
            raise InfrastructureFailure("no instance ID")
        self.headers = {"x-knotrel-instance-id": self.instance}

    def post(self, route: str, body: bytes) -> Tuple[int, Dict[str, str], Any]:
        return self.server.req("POST", f"/v1/graphs/{self.gid}/feeder/{route}", body,
                               self.headers)

    def session(self) -> None:
        status, _, reply = self.post("session", json.dumps(
            {"instance_id": self.instance, "feeder_session_id": P_SESSION, "feeder_epoch": 1,
             "lease_duration_ms": 60_000}).encode())
        if status != 200:
            raise GateFailure(f"P1 feeder session: {status} {reply}")

    def import_graph(self, n: int, edges) -> Dict[str, Any]:
        nodes = ",".join(f'"{v}"' for v in range(n))
        links = ",".join(f'{{"source":"{a}","target":"{b}"}}' for a, b in edges)
        body = (f'{{"mode":"create_only","instance_id":"{self.instance}",'
                f'"graph_id":"{self.gid}","source_id":"{P_SOURCE}",'
                f'"source_epoch":"{P_EPOCH}","source_position":"{P_POSITION}",'
                f'"feeder_session_id":"{P_SESSION}","feeder_epoch":1,'
                f'"nodes":[{nodes}],"edges":[{links}]}}').encode()
        status, _, reply = self.post("import", body)
        if status != 201:
            raise GateFailure(f"P1 import: {status} {str(reply)[:300]}")
        return reply

    def barrier(self, generation: int, position: str) -> None:
        status, _, reply = self.post("barrier", json.dumps(
            {"instance_id": self.instance, "graph_id": self.gid, "generation": generation,
             "feeder_session_id": P_SESSION, "feeder_epoch": 1,
             "barrier_delivery_sequence": 0, "barrier_source_position": position}).encode())
        if status != 200 or not isinstance(reply, dict) or reply.get("status") != "ready":
            raise GateFailure(f"P1 barrier: {status} {reply}")


def p1_gate(server: Server, gid: str, model: Model, oracle, what: str) -> Dict[str, Any]:
    status, _, stats = server.req("GET", f"/v1/graphs/{gid}/stats")
    want = {"source_id": P_SOURCE, "source_epoch": P_EPOCH, "source_position": P_POSITION,
            "sync_status": "ready"}
    got = {k: stats.get(k) for k in want}
    if got != want:
        raise GateFailure(f"{what}: {got}, expected {want}")
    version = stats.get("state_version")
    return {**got, **gate(server, gid, model, what, version=int(version), oracle=oracle)}


def block_p1(ctx: Ctx) -> None:
    p = ctx.p
    n = p["n"]
    edges, _ = ctx.graph(n)
    model = Model(n, edges)
    oracle = model.oracle()
    units = [(e, obs) for e in SELECTED_ENGINES for obs in range(p["obs"])]
    ctx.rng.shuffle(units)
    for engine, obs in units:
        work = ctx.work(f"p1-{engine}-{obs}")
        data = work / "data"
        data.mkdir()
        env = {"KNOTREL_DATA_DIR": str(data)}
        server = ctx.server(work / "server.log", env)
        record: Dict[str, Any] = {"block": "P1", "config": engine, "obs": obs}
        try:
            server.wait_health()
            gid = create_graph(server, {"mode": "source_managed", "persistence": "snapshot",
                                        "engine": engine})["id"]
            feeder = GraphFeeder(server, gid)
            feeder.session()
            published = feeder.import_graph(n, edges)
            feeder.barrier(published["generation"], P_POSITION)
            record["source_gate"] = p1_gate(server, gid, model, oracle, f"P1 {engine} source")
            with n1.RssSampler(server.proc.pid) as rss:
                t = time.perf_counter_ns()
                status, _, snap = server.req("POST", f"/v1/graphs/{gid}/snapshots", b"")
                record["snapshot_wall_ns"] = time.perf_counter_ns() - t
            if status != 200 or snap.get("node_count") != n or \
                    snap.get("edge_count") != len(edges):
                raise GateFailure(f"P1 {engine}: snapshot {status} {snap}")
            record.update({"snapshot": snap, "size_bytes": snap.get("size_bytes"),
                           "rss_peak_kib": max(rss.samples) if rss.samples else None})
        finally:
            server.stop()
        server = ctx.server(work / "server.log", env)
        try:
            record["health_ns"] = server.wait_health()
            seen: List[Tuple[int, int, Optional[str], Optional[str]]] = []
            deadline = time.monotonic() + START_TIMEOUT_S
            while True:
                status, _, stats = server.req("GET", f"/v1/graphs/{gid}/stats")
                state = stats.get("sync_status") if status == 200 else None
                seen.append((server.elapsed(), status, state,
                             stats.get("code") if isinstance(stats, dict) and status != 200
                             else None))
                if state == "ready":
                    raise GateFailure(f"P1 {engine}: premature ready before the barrier")
                if status == 200 and state in ("catching_up", "stale"):
                    break
                if time.monotonic() > deadline:
                    raise InfrastructureFailure(f"P1 {engine}: restore not settled: {seen[-3:]}")
                time.sleep(POLL_S)
            record["catching_up_ns"] = seen[-1][0]
            record["status_sequence"] = sorted(set((s, st or "", c or "") for _, s, st, c in seen))
            restored = stats.get("restored_snapshot")
            feeder = GraphFeeder(server, gid)
            feeder.session()
            status, _, stats2 = server.req("GET", f"/v1/graphs/{gid}/stats")
            if stats2.get("sync_status") == "ready":
                raise GateFailure(f"P1 {engine}: premature ready before the barrier")
            feeder.barrier(int(stats2["generation"]), stats2.get("source_position"))
            record["ready_ns"] = server.elapsed()
            record["restored_snapshot"] = restored
            record["gate"] = p1_gate(server, gid, model, oracle, f"P1 {engine} restore")
            if record["gate"]["oracle_sha256"] != record["source_gate"]["oracle_sha256"]:
                raise GateFailure(f"P1 {engine}: answers differ from the snapshot process")
            ctx.emit(record)
        finally:
            server.stop()
        ctx.done(work)


def create_many(server: Server, bodies: List[Dict[str, Any]], threads: int = 8) -> List[str]:
    ids: List[Optional[str]] = [None] * len(bodies)
    errors: List[str] = []

    def worker(offset: int) -> None:
        client = n1.Client(server.port)
        for index in range(offset, len(bodies), threads):
            status, _, reply = client.request("POST", "/v1/graphs",
                                              json.dumps(bodies[index]).encode())
            if status != 201:
                errors.append(f"{status} {reply}")
                break
            ids[index] = reply["id"]
        client.close()

    pool = [threading.Thread(target=worker, args=(i,)) for i in range(threads)]
    for thread in pool:
        thread.start()
    for thread in pool:
        thread.join()
    if errors:
        raise InfrastructureFailure(f"graph creation: {errors[0]}")
    return [i for i in ids if i]


def p2_restarts(ctx: Ctx, work: Path, data: Path, config: str, env: Dict[str, str],
                graphs: int, setup_s: float, block: str = "P2") -> None:
    for obs in range(ctx.p["p2_restarts"]):
        server = ctx.server(work / "server.log", env)
        try:
            health = server.wait_health(600)
            ready = server.ready_ns(600)
            rss = steady_rss(server.proc.pid)
            catalogs = sorted(data.glob("catalog-*"))
            listed = len(list_graphs(server)) if graphs <= 1000 else None
            ctx.emit({"block": block, "config": config, "obs": obs, "graphs": graphs,
                      "health_ns": health, "ready_ns": ready, "rss_kib": rss,
                      "catalog_bytes": catalogs[-1].stat().st_size if catalogs else None,
                      "data_dir": dir_bytes(data), "listed": listed,
                      "setup_s": setup_s})
            if listed is not None and listed != graphs:
                raise GateFailure(f"P2 {config}: {listed} graphs listed, expected {graphs}")
        finally:
            server.stop()


def block_p2x(ctx: Ctx) -> None:
    work = ctx.work("p2x")
    data = work / "data"
    data.mkdir()
    env = {"KNOTREL_DATA_DIR": str(data)}
    count = ctx.p["p2_x"]
    server = ctx.server(work / "server.log", env)
    try:
        server.wait_health(600)
        t = time.monotonic()
        create_many(server, [{"mode": "source_managed"}] * count)
        setup = time.monotonic() - t
        rss_created = steady_rss(server.proc.pid)
    finally:
        server.stop()
    ctx.emit({"block": "P2X", "config": f"empty-{count}-setup", "obs": 0, "graphs": count,
              "setup_s": setup, "rss_after_creation_kib": rss_created})
    p2_restarts(ctx, work, data, f"empty-{count}", env, count, setup, block="P2X")
    ctx.done(work)


def block_p2(ctx: Ctx) -> None:
    p = ctx.p
    work = ctx.work("p2-empty")
    data = work / "data"
    data.mkdir()
    env = {"KNOTREL_DATA_DIR": str(data)}
    have = 0
    for count in p["p2_counts"]:
        server = ctx.server(work / "server.log", env)
        try:
            server.wait_health(600)
            t = time.monotonic()
            create_many(server, [{"mode": "source_managed"}] * (count - have))
            setup = time.monotonic() - t
        finally:
            server.stop()
        have = count
        p2_restarts(ctx, work, data, f"empty-{count}", env, count, setup)
    ctx.done(work)
    work = ctx.work("p2-durable")
    data = work / "data"
    data.mkdir()
    count = p["p2_durable"]
    edges, _ = ctx.graph(100)
    server = ctx.server(work / "server.log", {"KNOTREL_DATA_DIR": str(data)})
    try:
        server.wait_health()
        t = time.monotonic()
        gids = create_many(server, [{"mode": "durable", "residency": "bounded"}] * count)
        ops = build_ops(100, edges)
        for gid in gids:
            post_ops(server, f"/v1/graphs/{gid}/batch", ops, "P2 durable")
        setup = time.monotonic() - t
    finally:
        server.stop()
    p2_restarts(ctx, work, data, f"durable-{count}", {"KNOTREL_DATA_DIR": str(data)},
                count, setup)
    p2_restarts(ctx, work, data, f"durable-{count}-budget",
                {"KNOTREL_DATA_DIR": str(data), "KNOTREL_MEMORY_BUDGET": str(8 << 30)},
                count, setup)
    ctx.done(work)


# --- Main -------------------------------------------------------------------------------------

def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--server-bin", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--blocks", default=",".join(BLOCKS))
    parser.add_argument("--engines", default=",".join(ENGINES),
                        help="engines of the per-engine units of D3, M4 and P1 (amendment R1)")
    parser.add_argument("--deadline-epoch", type=float,
                        help="the session cap: no block starts after this Unix time")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--trial", action="store_true")
    mode.add_argument("--smoke", action="store_true")
    args = parser.parse_args(argv)
    profile = "trial" if args.trial else "smoke" if args.smoke else "full"
    binary = confined_executable(args.server_bin, "--server-bin")
    out = confined(args.out, "--out")
    blocks = args.blocks.split(",")
    if any(b not in BLOCKS for b in blocks) or len(set(blocks)) != len(blocks):
        parser.error(f"--blocks must be distinct names among {', '.join(BLOCKS)}")
    engines = args.engines.split(",")
    if not engines or any(e not in ENGINES for e in engines) or len(set(engines)) != len(engines):
        parser.error(f"--engines must be distinct names among {', '.join(ENGINES)}")
    SELECTED_ENGINES[:] = [e for e in ENGINES if e in engines]
    out.mkdir(parents=True, exist_ok=False)
    record = {"schema": "v140q-storage-record-1", "preparatory": profile != "full",
              "profile": profile, "server_bin": str(binary),
              "server_sha256": hashlib.sha256(binary.read_bytes()).hexdigest(),
              "argv": sys.argv, "blocks": blocks, "engines": SELECTED_ENGINES,
              "sizes": PROFILES[profile],
              "graph_seed": GRAPH_SEED, "order_seed": ORDER_SEED, "oracle_seed": ORACLE_SEED,
              "writer_seed": WRITER_SEED, "m_env": M_ENV,
              "a5": {"blocks": A5_BLOCKS, "retry_limit": BUSY_RETRY_LIMIT,
                     "backoff_ms": BUSY_BACKOFF_MS, "deadline_s": BUSY_RETRY_DEADLINE_S},
              "host": n1.host(),
              "free_gb": free_gb(out), "start": time.time()}
    (out / "record.json").write_text(json.dumps(record, indent=1, default=list) + "\n")
    state, cause, code = "complete", "all blocks ran", 0
    timings: Dict[str, float] = {}
    started = time.monotonic()
    with (out / "raw.jsonl").open("w") as raw:
        ctx = Ctx(binary, out, profile, raw)
        functions: Dict[str, Callable[[Ctx], None]] = {
            "FS": block_fs, "D1": block_d1, "D2": block_d2, "D3": block_d3, "D4": block_d4,
            "M2": block_m2, "M3": block_m3, "M4": block_m4, "P1": block_p1, "P2": block_p2,
            "P2X": block_p2x}
        try:
            ran_b = False
            for block in blocks:
                if args.deadline_epoch is not None and time.time() >= args.deadline_epoch:
                    state, cause = "incomplete", f"cap: {block} and later blocks not run"
                    break
                if free_gb(out) < MIN_FREE_GB:
                    raise HostFailure(f"free disk {free_gb(out):.1f} GB < {MIN_FREE_GB} GB "
                                      f"before {block}")
                t = time.monotonic()
                try:
                    if block in ("B1", "B2"):
                        if ran_b:
                            continue
                        ran_b = True
                        block_b(ctx, blocks)
                    else:
                        A5_ACTIVE[0] = block in A5_BLOCKS
                        functions[block](ctx)
                finally:
                    A5_ACTIVE[0] = False
                timings[block] = round(time.monotonic() - t, 1)
                print(json.dumps({"block": block, "wall_s": timings[block]}), flush=True)
        except GateFailure as failure:
            state, cause, code = "failed", f"correctness gate: {failure}", 3
        except HostFailure as failure:
            state, cause, code = "nonconforming", f"host: {failure}", 4
        except InfrastructureFailure as failure:
            state, cause, code = "failed", f"infrastructure: {failure}", 1
        except KeyboardInterrupt:
            state, cause, code = "nonconforming", "interrupted", 1
        records = ctx.records
    (out / "status.json").write_text(json.dumps(
        {"state": state, "end_cause": cause, "preparatory": profile != "full",
         "records": records, "block_wall_s": timings,
         "wall_s": round(time.monotonic() - started, 1), "free_gb_end": free_gb(out),
         "end": time.time()}, indent=1) + "\n")
    if state == "complete":
        shutil.rmtree(out / "work", ignore_errors=True)
    print(json.dumps({"state": state, "end_cause": cause, "out": str(out)}))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
