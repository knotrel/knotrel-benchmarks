#!/usr/bin/env python3
"""Cluster blocks C1b, C1c, C2 and C4 of the v1.5.0 qualification (knotrel#161).

    run_v150q_cluster.py --server-bin BIN --out DIR [--blocks C1b,C1c,C2,C4] [--smoke]
        [--cluster-probe-bin BIN] [--contention-bin BIN] [--knotrel-dir DIR]

Plan: ``results/v1.5.0-qualification/PLAN.md`` sections 2 ("Cluster figures on one host"),
4.5, 5, 6.1 and 7. Every figure is descriptive and a property of one host: the nodes, etcd
and the load generators share one machine, one disk and the loopback network, so no figure
contains network latency. The correctness checks of C2 and C4 are decisive: a failure stops
the run (exit 3). ``--smoke`` (small graphs, one observation, short windows) is preparatory,
marked in every output file and never analysed.

**Setup of every observation** (plan 4.5): a fresh etcd and fresh nodes. etcd 3.6.5 in Docker
with TLS client certificates: one member from knotrel's ``scripts/start-test-etcd.sh`` (C1b,
C1c, C2; container ``knotrel-test-etcd``, port 2379), three members from this repository's
``tools/etcd-cluster.sh`` (C4). The etcd keyspace is wiped by recreating the container (its
data lives in the container), with new certificates, for each observation. Up to three
``knotrel-server`` nodes ``n1``..``n3``, each with its own data directory, client and internal
ports, ``KNOTREL_STORAGE_FORMAT_UPGRADE=true``, the default cutover timeout (5 000 ms), and no
authentication (the ``/v1/cluster/*`` routes are then open; with authentication they need the
``cluster-admin`` role). Graphs are created ``durable`` with ``compact-bfs`` and built with
the v1.2.0 ``sparse`` topology (``run_v130q_snapshot.sparse_graph``, seed 5 000 001) in
batches of 1 024 operations, as ``run_v140q_storage.build_graph`` does, through their owner.

Blocks:

* ``C1b`` the 421 answer: a graph owned by ``n1``; ``read95-b8`` at 1 and 16 clients sent to
  ``n2`` (every answer must be 421 with a valid hint naming ``n1``) and to ``n1`` (200), 2 s
  warmup + 15 s window each, 3 observations (one fresh cluster per observation, the four
  loads in a rotated order). The load is ``contention-probe`` revision 8 (``--external-url``,
  ``--target-graph-id``, ``--expect-status``) when ``--contention-bin`` is given, otherwise
  ``cluster-probe load --no-follow``. Recorded: answers/s, latency by answer, and etcd's
  container CPU time (Docker Engine API one-shot stats, ``cpu_usage.total_usage``; summed over
  the members) per load and per answer.
* ``C1c`` hint-following: ``cluster-probe first-request`` over 200 fresh client instances and
  1 000 steady requests.
* ``C2`` moves: graphs of 10^5 (5 moves) and 10^6 nodes (3 moves) owned by ``n1``, moved to
  ``n2`` under 4 writers (batch 64) and 4 readers (``connected`` x 8) of ``cluster-probe
  load``. The admin route is polled every 50 ms. Gates (decisive): the destination's counts,
  commit position and 2 000 seeded ``connected`` answers match an independent union-find over
  every acknowledged batch (contiguous commit positions); no batch acknowledged by the source
  after the cutover position (the destination's ``graph moved here ... position=P`` log line;
  the clients' positions otherwise); no 200 from the destination before the catalog shows
  the move committed (the poller reads an owner-only route of the destination before each
  admin read, and the request log is checked against the polls). A pause above 5 s or an
  aborted move is reported as non-PASS for a disposition, not as a gate failure.
* ``C4`` 3-node check on the 3-member etcd: 30 durable graphs of 10 000 nodes created through
  ``n1``, ``n2``, ``n3`` in turn; ``cluster-probe load`` with 8 clients, 90 % reads, random
  graphs, random start nodes, following hints, for at least 60 s and through the phases: one
  move (after 10 s), a drain of ``n3`` to completion, a restart of ``n2`` and its rejoin
  (until it is listed and an owner-only read of each of its graphs answers 200 on it).
  Gates (decisive): no acknowledged write lost on any graph; exactly one owner per graph at
  the end (admin routes, and all three nodes probed: one 200, the others 421 naming it); no
  answer other than 200, 421 ``graph_not_owned``, 503 ``graph_moving`` and 503
  ``graph_owner_unavailable`` during the load (every exchange counted, intermediate ones
  included; others are listed).

Outputs in ``--out``: ``record.json`` (provenance), ``raw.jsonl`` (one record per load or
move), ``gates.json`` (every check with its verdict), ``status.json``, ``logs/`` (node and
probe logs). Data directories under ``work/`` are removed on exit, also on error; containers
and processes started by the runner are removed or stopped. The runner refuses to start (and
each observation refuses) below 10 GB of free disk.
"""

from __future__ import annotations

import argparse
import atexit
import csv
import hashlib
import json
import os
import random
import re
import shutil
import signal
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
import run_v140q_storage as st  # noqa: E402  (frozen: only imported)

REPO = Path(__file__).resolve().parent.parent
BLOCKS = ("C1b", "C1c", "C2", "C4")
GRAPH_SEED = n1.GRAPH_SEED
ORDER_SEED = 150_500
LOAD_SEED = 150_510
MIN_FREE_GB = 10
POLL_MOVE_S = 0.050
MOVE_TIMEOUT_S = 900.0
DRAIN_TIMEOUT_S = 900.0
PREFLIGHT_RETRY_S = 10.0       # amendment A17: C1b retries a 503 graph_owner_unavailable
PREFLIGHT_RETRY_EVERY_S = 0.5
OWNER_UNAVAILABLE = "graph_owner_unavailable"
CAPACITY_WAIT_S = 30.0   # after the catalog side of the drain; the advertisement is periodic
REJOIN_TIMEOUT_S = 180.0
JOIN_TIMEOUT_S = 90.0
ETCD_BUSY_WAIT_S = 900.0
CUTOVER_BOUND_S = 5.0
SINGLE_ETCD = "knotrel-test-etcd"
TRIPLE_ETCD = ("knotrel-q-etcd-1", "knotrel-q-etcd-2", "knotrel-q-etcd-3")
SHUTTING_DOWN = "503 shutting_down"
ALLOWED_C4 = ("200", "421 graph_not_owned", "503 graph_moving", "503 graph_owner_unavailable")
ANSI = re.compile(r"\x1b\[[0-9;]*m")
NODE_LOG_FILTER = "info,knotrel_server::api=warn"

PROFILES: Dict[str, Dict[str, Any]] = {
    "full": {"c1b_n": 100_000, "c1b_obs": 3, "c1b_warm_s": 2.0, "c1b_window_s": 15.0,
             "c1b_clients": (1, 16), "c1c_n": 100_000, "c1c_instances": 200,
             "c1c_steady": 1000, "c2_sizes": ((100_000, 5), (1_000_000, 3)), "c2_pre_s": 10.0,
             "c2_post_s": 10.0, "c4_graphs": 30, "c4_n": 10_000, "c4_load_min_s": 60.0,
             "c4_move_at_s": 10.0},
    "smoke": {"c1b_n": 2_000, "c1b_obs": 1, "c1b_warm_s": 0.5, "c1b_window_s": 3.0,
              "c1b_clients": (1, 16), "c1c_n": 2_000, "c1c_instances": 20, "c1c_steady": 100,
              "c2_sizes": ((5_000, 1),), "c2_pre_s": 3.0, "c2_post_s": 3.0, "c4_graphs": 6,
              "c4_n": 1_000, "c4_load_min_s": 15.0, "c4_move_at_s": 4.0},
}

GateFailure = st.GateFailure
InfrastructureFailure = st.InfrastructureFailure
HostFailure = st.HostFailure


# --- Processes and containers -----------------------------------------------------------------

def run(argv: Sequence[str], timeout: float = 300.0, check: bool = True,
        cwd: Optional[Path] = None) -> subprocess.CompletedProcess:
    done = subprocess.run([str(a) for a in argv], capture_output=True, text=True,
                          timeout=timeout, cwd=cwd)
    if check and done.returncode != 0:
        raise InfrastructureFailure(f"{' '.join(map(str, argv))[:200]}: exit {done.returncode}: "
                                    f"{(done.stderr or done.stdout)[-1500:]}")
    return done


def container_id(name: str) -> Optional[str]:
    done = run(["docker", "inspect", "-f", "{{.Id}}", name], check=False, timeout=30)
    return done.stdout.strip() or None if done.returncode == 0 else None


def docker_socket() -> str:
    host = run(["docker", "context", "inspect", "--format", "{{.Endpoints.docker.Host}}"],
               timeout=30).stdout.strip()
    if not host.startswith("unix://"):
        raise InfrastructureFailure(f"Docker endpoint {host!r} is not a Unix socket")
    return host[len("unix://"):]


def container_cpu_usec(name: str) -> Optional[int]:
    """The container's cumulative CPU time in microseconds (user and system), from the Docker
    Engine API's one-shot stats (``cpu_stats.cpu_usage.total_usage``, ns). The etcd image has
    no shell or ``cat``, so the cgroup file cannot be read with ``docker exec``."""
    done = run(["curl", "-sf", "--unix-socket", DOCKER_SOCKET[0] or docker_socket(),
                f"http://localhost/containers/{name}/stats?stream=false&one-shot=true"],
               check=False, timeout=30)
    try:
        return int(json.loads(done.stdout)["cpu_stats"]["cpu_usage"]["total_usage"]) // 1000
    except (ValueError, KeyError, TypeError):
        return None


DOCKER_SOCKET: List[str] = [""]


def ps_sample(pids: Sequence[int]) -> Dict[int, Tuple[Optional[int], Optional[float]]]:
    """RSS (KiB) and CPU time (s) of each pid, from one ``ps`` call."""
    out = run(["ps", "-o", "pid=,rss=,time=", "-p", ",".join(str(p) for p in pids)],
              check=False, timeout=30).stdout
    result: Dict[int, Tuple[Optional[int], Optional[float]]] = {}
    for line in out.splitlines():
        parts = line.split()
        if len(parts) != 3:
            continue
        total = 0.0
        for part in parts[2].split(":"):
            total = total * 60 + float(part)
        result[int(parts[0])] = (int(parts[1]), total)
    return result


class Etcd:
    """A fresh etcd for one observation: one member (knotrel's script) or three members
    (``tools/etcd-cluster.sh``). Only containers this object started are ever removed."""

    def __init__(self, kind: str, knotrel_dir: Path, directory: Path) -> None:
        self.kind, self.knotrel_dir, self.directory = kind, knotrel_dir, directory
        self.ids: Dict[str, str] = {}
        self.env: Dict[str, str] = {}

    def names(self) -> Tuple[str, ...]:
        return (SINGLE_ETCD,) if self.kind == "single" else TRIPLE_ETCD

    def wait_free(self) -> None:
        """Waits while a container of the same name exists that this run did not start."""
        deadline = time.monotonic() + ETCD_BUSY_WAIT_S
        while True:
            busy = [n for n in self.names() if container_id(n) is not None]
            if not busy:
                return
            if time.monotonic() > deadline:
                raise InfrastructureFailure(f"etcd containers {busy} exist and are not this "
                                            f"run's; not clobbering them")
            print(json.dumps({"waiting_for_foreign_etcd": busy}), flush=True)
            time.sleep(10)

    def start(self) -> Dict[str, str]:
        self.wait_free()
        if self.directory.exists():
            shutil.rmtree(self.directory)
        self.directory.mkdir(parents=True)
        t0 = time.monotonic()
        REGISTRY.etcds.append(self)
        if self.kind == "single":
            done = run(["bash", self.knotrel_dir / "scripts" / "start-test-etcd.sh",
                        self.directory], timeout=180)
            values = dict(line.split("=", 1) for line in done.stdout.splitlines() if "=" in line)
            self.env = {"KNOTREL_CLUSTER_ETCD_ENDPOINTS": values["KNOTREL_TEST_ETCD_ENDPOINTS"],
                        "KNOTREL_CLUSTER_ETCD_CA_FILE": values["KNOTREL_TEST_ETCD_CA"],
                        "KNOTREL_CLUSTER_ETCD_CERT_FILE": values["KNOTREL_TEST_ETCD_CERT"],
                        "KNOTREL_CLUSTER_ETCD_KEY_FILE": values["KNOTREL_TEST_ETCD_KEY"]}
        else:
            done = run(["bash", REPO / "tools" / "etcd-cluster.sh", "start", self.directory],
                       timeout=180)
            self.env = dict(line.split("=", 1) for line in done.stdout.splitlines()
                            if line.startswith("KNOTREL_CLUSTER_ETCD_"))
        for name in self.names():
            cid = container_id(name)
            if cid is None:
                raise InfrastructureFailure(f"etcd container {name} not running")
            self.ids[name] = cid
        self.start_s = time.monotonic() - t0
        return self.env

    def cpu_usec(self) -> Dict[str, Optional[int]]:
        return {name: container_cpu_usec(name) for name in self.names()}

    def stop(self) -> None:
        if not self.ids:
            return
        mine = all(container_id(n) == cid for n, cid in self.ids.items())
        if self.kind == "triple" and mine:
            run(["bash", REPO / "tools" / "etcd-cluster.sh", "stop"], check=False, timeout=120)
        else:
            for name, cid in self.ids.items():
                if container_id(name) == cid:
                    run(["docker", "rm", "-f", cid], check=False, timeout=60)
        self.ids = {}
        if self in REGISTRY.etcds:
            REGISTRY.etcds.remove(self)


class Node:
    """One ``knotrel-server`` in cluster mode, with a cleared environment."""

    def __init__(self, binary: Path, name: str, data: Path, log: Path,
                 etcd_env: Dict[str, str]) -> None:
        self.binary, self.name, self.data, self.log = binary, name, data, log
        self.port, self.iport = n1.free_port(), n1.free_port()
        self.url = f"http://127.0.0.1:{self.port}"
        data.mkdir(parents=True, exist_ok=True)
        self.env = {"KNOTREL_ADDR": f"127.0.0.1:{self.port}", "KNOTREL_DATA_DIR": str(data),
                    "KNOTREL_STORAGE_FORMAT_UPGRADE": "true", "KNOTREL_CLUSTER": "true",
                    "KNOTREL_CLUSTER_NODE_ID": name, "KNOTREL_CLUSTER_ADVERTISE_URL": self.url,
                    "KNOTREL_CLUSTER_INTERNAL_LISTEN": f"127.0.0.1:{self.iport}",
                    "KNOTREL_MAX_NODES": "unlimited", "KNOTREL_MAX_EDGES": "unlimited",
                    # Per-request access lines would write about 40 MB per node-minute.
                    "RUST_LOG": NODE_LOG_FILTER, **etcd_env}
        self.proc: Optional[subprocess.Popen] = None
        self.client: Optional[n1.Client] = None
        self.spawn()

    def spawn(self) -> None:
        self.handle = self.log.open("ab")
        self.t_spawn = time.monotonic()
        self.proc = subprocess.Popen([str(self.binary)], env=self.env, stdout=self.handle,
                                     stderr=subprocess.STDOUT)
        REGISTRY.nodes.append(self)
        self.client = n1.Client(self.port)

    @property
    def pid(self) -> int:
        assert self.proc is not None
        return self.proc.pid

    def alive(self) -> None:
        if self.proc is None or self.proc.poll() is not None:
            raise InfrastructureFailure(f"{self.name} exited: {self.log_tail()}")

    def req(self, method: str, path: str, body: Optional[bytes] = None,
            headers: Optional[Dict[str, str]] = None) -> Tuple[int, Dict[str, str], Any]:
        assert self.client is not None
        return self.client.request(method, path, body, headers)

    def try_req(self, method: str, path: str, body: Optional[bytes] = None
                ) -> Tuple[int, Dict[str, str], Any]:
        try:
            return self.req(method, path, body)
        except OSError:
            return 0, {}, None

    def wait_health(self, timeout: float = 120.0) -> float:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            self.alive()
            if self.try_req("GET", "/health")[0] == 200:
                return time.monotonic() - self.t_spawn
            time.sleep(0.01)
        raise InfrastructureFailure(f"{self.name} not healthy within {timeout} s")

    def log_text(self) -> str:
        try:
            return ANSI.sub("", self.log.read_text(errors="replace"))
        except OSError:
            return ""

    def log_tail(self) -> str:
        return self.log_text()[-1500:]

    def stop(self, sig: int = signal.SIGTERM) -> None:
        if self.client is not None:
            self.client.close()
        if self.proc is not None and self.proc.poll() is None:
            self.proc.send_signal(sig)
            try:
                self.proc.wait(timeout=60)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait()
        if self in REGISTRY.nodes:
            REGISTRY.nodes.remove(self)
        try:
            self.handle.close()
        except OSError:
            pass

    def restart(self) -> None:
        self.stop()
        self.spawn()


class Registry:
    """Everything to clean up on exit."""

    def __init__(self) -> None:
        self.nodes: List[Node] = []
        self.etcds: List[Etcd] = []
        self.probes: List[subprocess.Popen] = []
        self.work: Optional[Path] = None

    def cleanup(self) -> None:
        for proc in list(self.probes):
            if proc.poll() is None:
                proc.kill()
                proc.wait()
        self.probes.clear()
        for node in list(self.nodes):
            node.stop(signal.SIGKILL)
        for etcd in list(self.etcds):
            etcd.stop()
        if self.work is not None:
            shutil.rmtree(self.work, ignore_errors=True)


REGISTRY = Registry()


# --- Cluster helpers --------------------------------------------------------------------------

class Cluster:
    """A fresh etcd and fresh nodes for one observation."""

    def __init__(self, ctx: "Ctx", name: str, nodes: int, etcd_kind: str = "single") -> None:
        self.ctx, self.name = ctx, name
        if ctx.etcd3_everywhere:
            etcd_kind = "triple"
        self.dir = ctx.work / name
        if self.dir.exists():
            shutil.rmtree(self.dir)
        self.dir.mkdir(parents=True)
        self.etcd = Etcd(etcd_kind, ctx.knotrel_dir, self.dir / "etcd")
        env = self.etcd.start()
        self.nodes: List[Node] = []
        for i in range(nodes):
            node_name = f"n{i + 1}"
            self.nodes.append(Node(ctx.binary, node_name, self.dir / f"data-{node_name}",
                                   ctx.logs / f"{name}-{node_name}.log", env))
        self.health_s = {node.name: round(node.wait_health(), 3) for node in self.nodes}
        self.wait_joined([node.name for node in self.nodes])

    def node(self, name: str) -> Node:
        return next(node for node in self.nodes if node.name == name)

    def index(self, name: str) -> int:
        return next(i for i, node in enumerate(self.nodes) if node.name == name)

    def admin(self, path: str, via: Optional[Node] = None) -> Any:
        status, _, reply = (via or self.nodes[0]).req("GET", path)
        if status != 200:
            raise InfrastructureFailure(f"GET {path}: {status} {str(reply)[:300]}")
        return reply

    def admin_any(self, path: str) -> Any:
        """An admin read from the first node that answers (one may be restarting)."""
        for node in self.nodes:
            status, _, reply = node.try_req("GET", path)
            if status == 200:
                return reply
        raise InfrastructureFailure(f"GET {path}: no node answered 200")

    def listed(self) -> Dict[str, Any]:
        return {item["node"]: item for item in self.admin_any("/v1/cluster/nodes")["nodes"]}

    def wait_joined(self, names: Sequence[str], timeout: float = JOIN_TIMEOUT_S) -> float:
        t0 = time.monotonic()
        while time.monotonic() - t0 < timeout:
            for node in self.nodes:
                node.alive()
            try:
                if set(names) <= set(self.listed()):
                    return time.monotonic() - t0
            except InfrastructureFailure:
                pass
            time.sleep(0.05)
        raise InfrastructureFailure(f"nodes {names} not listed within {timeout} s")

    def graphs(self) -> List[Dict[str, Any]]:
        out, after = [], None
        while True:
            path = "/v1/cluster/graphs?limit=1000" + (f"&after={after}" if after else "")
            reply = self.admin_any(path)
            out.extend(reply["graphs"])
            after = reply.get("next_after")
            if not after:
                return out

    def detail(self, gid: str) -> Dict[str, Any]:
        return self.admin_any(f"/v1/cluster/graphs/{gid}")

    def create(self, via: Node) -> str:
        body = json.dumps({"mode": "durable", "engine": "compact-bfs"}).encode()
        status, _, reply = via.req("POST", "/v1/graphs", body)
        if status != 201 or not isinstance(reply, dict):
            raise InfrastructureFailure(f"POST /v1/graphs via {via.name}: {status} {reply}")
        return reply["id"]

    def build(self, gid: str, n: int, edges: Sequence[Tuple[int, int]], what: str) -> st.Model:
        owner = self.node(self.detail(gid)["owner"])
        return st.build_graph(owner, gid, n, edges, what)

    def stop(self) -> None:
        for node in self.nodes:
            node.stop()
        self.etcd.stop()
        shutil.rmtree(self.dir, ignore_errors=True)


def wait_state(cluster: Cluster, gid: str, ready: Callable[[Dict[str, Any]], bool],
               timeout: float) -> Dict[str, Any]:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        detail = cluster.detail(gid)
        if ready(detail):
            return detail
        time.sleep(0.05)
    raise InfrastructureFailure(f"{gid}: state not reached within {timeout} s")


def settled(detail: Dict[str, Any]) -> bool:
    """A graph owned, claimed, active, with no move or request under way."""
    move = detail.get("move")
    return (detail.get("state") == "active" and detail.get("claim") is not None
            and detail["claim"]["node"] == detail["owner"] and detail.get("owner_registered")
            and (move is None or move.get("state") in ("committed", "aborted"))
            and detail.get("move_request") is None)


# --- Probe and logs ---------------------------------------------------------------------------

def last_json(text: str) -> Dict[str, Any]:
    for line in reversed(text.splitlines()):
        line = line.strip()
        if line.startswith("{"):
            return json.loads(line)
    raise InfrastructureFailure(f"no JSON line in probe output: {text[-500:]}")


class Load:
    """A ``cluster-probe load`` run in the background, stopped with a stop file."""

    def __init__(self, ctx: "Ctx", tag: str, argv: List[str], cap_s: float) -> None:
        self.dir = ctx.work / f"load-{tag}"
        self.dir.mkdir(parents=True, exist_ok=True)
        self.ack = self.dir / "ack.jsonl"
        self.requests = self.dir / "requests.csv"
        self.stop_file = self.dir / "stop"
        self.stderr = (ctx.logs / f"probe-{tag}.err").open("w")
        self.argv = [str(ctx.probe), "load", *argv, "--duration-s", str(cap_s),
                     "--ack-log", str(self.ack), "--request-log", str(self.requests),
                     "--stop-file", str(self.stop_file)]
        self.t_start_ns = time.time_ns()
        self.proc = subprocess.Popen(self.argv, stdout=subprocess.PIPE, stderr=self.stderr,
                                     text=True)
        REGISTRY.probes.append(self.proc)

    def finish(self, timeout: float = 120.0) -> Dict[str, Any]:
        self.stop_file.touch()
        try:
            out, _ = self.proc.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            raise InfrastructureFailure("cluster-probe load did not stop")
        finally:
            self.stderr.close()
            if self.proc in REGISTRY.probes:
                REGISTRY.probes.remove(self.proc)
        if self.proc.returncode != 0:
            raise InfrastructureFailure(f"cluster-probe load exit {self.proc.returncode}")
        return last_json(out)

    def acks(self) -> List[Dict[str, Any]]:
        with self.ack.open() as handle:
            return [json.loads(line) for line in handle if line.strip()]

    def calls(self) -> List[Dict[str, Any]]:
        with self.requests.open() as handle:
            rows = list(csv.DictReader(handle))
        for row in rows:
            for name in ("graph", "t_start_ns", "lat_ns", "status", "node", "hops", "moving",
                         "moving_wait_ns", "unavailable", "resends", "unreachable"):
                row[name] = int(row[name])
        return rows


def apply_acks(model: st.Model, acks: Sequence[Dict[str, Any]], what: str) -> st.Model:
    """Applies acknowledged batches in commit order; positions must be contiguous from the
    model's (every acknowledged operation changes the graph), which detects a lost, duplicated
    or reordered acknowledged write."""
    out = model.copy()
    for ack in sorted(acks, key=lambda a: a["version"] if a["version"] is not None else -1):
        ops = [tuple(op) for op in ack["ops"]]
        if ack["version"] is None or ack["version"] - len(ops) != out.version:
            raise GateFailure(f"{what}: acknowledged batches not contiguous at {out.version} "
                              f"(next {ack['version']} with {len(ops)} operations)")
        out.apply(ops)
    return out


def latency_window(calls: Sequence[Dict[str, Any]], kind: str, t_from: int, t_to: int
                   ) -> Dict[str, Any]:
    picked = [c for c in calls if c["kind"] == kind and t_from <= c["t_start_ns"] < t_to]
    lats = [c["lat_ns"] for c in picked]
    errors = Counter(c["class"] for c in picked if c["status"] != 200)
    seconds = max((t_to - t_from) / 1e9, 1e-9)
    return {"calls": len(picked), "ok": sum(c["status"] == 200 for c in picked),
            "ok_per_s": sum(c["status"] == 200 for c in picked) / seconds,
            "errors": dict(errors), "latency_ns": st.percentiles(lats)}


# --- Context ----------------------------------------------------------------------------------

class Ctx:
    def __init__(self, args: argparse.Namespace, out: Path, profile: str, raw) -> None:
        self.binary: Path = args.server_bin
        self.probe: Path = args.cluster_probe_bin
        self.contention: Optional[Path] = args.contention_bin
        self.knotrel_dir: Path = args.knotrel_dir
        self.etcd3_everywhere: bool = args.etcd3_everywhere
        self.out, self.profile, self.raw = out, profile, raw
        self.p = PROFILES[profile]
        self.work = out / "work"
        self.logs = out / "logs"
        self.work.mkdir(parents=True, exist_ok=True)
        self.logs.mkdir(parents=True, exist_ok=True)
        REGISTRY.work = self.work
        self.rng = random.Random(ORDER_SEED)
        self.records = 0
        self.gates: List[Dict[str, Any]] = []
        self.edges: Dict[int, List[Tuple[int, int]]] = {}

    def graph_edges(self, n: int) -> List[Tuple[int, int]]:
        if n not in self.edges:
            self.edges[n] = n1.sparse_graph(n, GRAPH_SEED)
        return self.edges[n]

    def disk(self, what: str) -> None:
        free = st.free_gb(self.out)
        if free < MIN_FREE_GB:
            raise HostFailure(f"free disk {free:.1f} GB < {MIN_FREE_GB} GB before {what}")

    def emit(self, record: Dict[str, Any]) -> None:
        record = {"schema": "v150q-cluster-record-1", "preparatory": self.profile != "full",
                  "profile": self.profile, **record}
        self.raw.write(json.dumps(record) + "\n")
        self.raw.flush()
        self.records += 1
        print(json.dumps({k: record[k] for k in ("block", "config", "obs") if k in record}),
              flush=True)

    def check(self, block: str, config: str, obs: int, name: str, ok: bool, detail: Any,
              decisive: bool) -> None:
        """Records one check; a failed decisive check raises GateFailure."""
        verdict = "PASS" if ok else ("FAIL" if decisive else "NON-PASS")
        self.gates.append({"block": block, "config": config, "obs": obs, "check": name,
                           "decisive": decisive, "verdict": verdict, "detail": detail})
        if not ok and decisive:
            raise GateFailure(f"{block} {config} obs {obs}: {name}: {detail}")


# --- C1b --------------------------------------------------------------------------------------

def c1b_load(ctx: Ctx, cluster: Cluster, gid: str, target: Node, clients: int, n: int,
             seed: int, tag: str) -> Tuple[str, Dict[str, Any], Optional[int]]:
    """One read95-b8 load to ``target``. Returns the tool, its result and etcd's CPU time
    (microseconds) over the measured window: sampled when the warmup ends and when the
    load process exits."""
    expect_421 = target.name != "n1"
    warm, window = ctx.p["c1b_warm_s"], ctx.p["c1b_window_s"]
    if ctx.contention is not None:
        configs = ctx.work / f"{tag}.configs"
        configs.write_text(json.dumps({
            "id": tag, "mix": "read95", "batch": 8, "clients": clients,
            "warmup_ms": int(warm * 1000), "measure_ms": int(window * 1000),
            "open_rate": None, "background": "none"}) + "\n")
        argv = [ctx.contention, "--external-url", target.url, "--target-graph-id", gid,
                "--expect-status", "421" if expect_421 else "200", "--mode", "standalone",
                "--lifecycle", "false", "--nodes", str(n), "--seed", str(seed),
                "--configs", configs]
        tool = "contention-probe"
    else:
        argv = [ctx.probe, "load", "--nodes", target.url, "--graphs", gid, "--mixed",
                str(clients), "--read-pct", "95", "--batch", "8", "--read-batch", "8",
                "--n", str(n), "--graph-seed", str(GRAPH_SEED), "--seed", str(seed),
                "--duration-s", str(warm + window), "--warmup-s", str(warm),
                "--ack-log", ctx.work / f"{tag}.ack.jsonl"]
        if expect_421:
            argv += ["--no-follow", "--expect-owner", "n1"]
        tool = "cluster-probe"
    # Amendment A17 (PLAN.md section 12): a 503 graph_owner_unavailable before the load (the
    # node cannot read the catalog now) is retried for up to PREFLIGHT_RETRY_S, first by the
    # harness's own GET of the graph, then by restarting a probe whose preflight got it.
    # Every such 503 is counted and reported; any other preflight answer still fails.
    preflight = {"harness_503": 0, "probe_preflight_503": 0, "waited_s": 0.0}
    want = 421 if expect_421 else 200
    t_first = time.monotonic()
    deadline = t_first + PREFLIGHT_RETRY_S
    while True:
        status, _, body = target.try_req("GET", f"/v1/graphs/{gid}/stats")
        if status == want or not (status == 503 and isinstance(body, dict)
                                  and body.get("code") == OWNER_UNAVAILABLE) \
                or time.monotonic() > deadline:
            break
        preflight["harness_503"] += 1
        time.sleep(PREFLIGHT_RETRY_EVERY_S)
    while True:
        proc = subprocess.Popen([str(a) for a in argv], stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, text=True)
        REGISTRY.probes.append(proc)
        try:
            time.sleep(warm)
            cpu0 = etcd_cpu(cluster)
            out, err = proc.communicate(timeout=warm + window + 300)
            cpu1 = etcd_cpu(cluster)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()
            REGISTRY.probes.remove(proc)
        retry = (proc.returncode != 0 and "target graph preflight" in err
                 and OWNER_UNAVAILABLE in err and time.monotonic() <= deadline)
        if not retry:
            break
        preflight["probe_preflight_503"] += 1
        (ctx.logs / f"{tag}.{tool}.preflight-503-{preflight['probe_preflight_503']}.out") \
            .write_text(out + err)
        time.sleep(PREFLIGHT_RETRY_EVERY_S)
    preflight["waited_s"] = round(time.monotonic() - t_first, 3)
    (ctx.logs / f"{tag}.{tool}.out").write_text(out + err)
    if proc.returncode != 0:
        raise InfrastructureFailure(f"{tool} exit {proc.returncode}: {err[-1000:]}")
    usec = cpu1 - cpu0 if cpu0 is not None and cpu1 is not None else None
    result = last_json(out)
    result["a17_preflight"] = preflight
    return tool, result, usec


def etcd_cpu(cluster: Cluster) -> Optional[int]:
    """etcd's CPU time in microseconds, summed over its members."""
    values = list(cluster.etcd.cpu_usec().values())
    return None if any(v is None for v in values) else sum(values)  # type: ignore[arg-type]


def block_c1b(ctx: Ctx) -> None:
    n = ctx.p["c1b_n"]
    edges = ctx.graph_edges(n)
    loads = [(c, t) for c in ctx.p["c1b_clients"] for t in ("n2", "n1")]
    for obs in range(ctx.p["c1b_obs"]):
        ctx.disk(f"C1b obs {obs}")
        cluster = Cluster(ctx, f"c1b-{obs}", 3)
        try:
            gid = cluster.create(cluster.node("n1"))
            detail = wait_state(cluster, gid, settled, 60)
            if detail["owner"] != "n1":
                raise InfrastructureFailure(f"C1b graph placed on {detail['owner']}, not n1")
            cluster.build(gid, n, edges, f"C1b obs {obs} build")
            order = loads[obs % len(loads):] + loads[:obs % len(loads)]
            for clients, target_name in order:
                target = cluster.node(target_name)
                config = f"{target_name}-c{clients}"
                ps0 = ps_sample([target.pid])
                t0 = time.time_ns()
                tool, result, etcd_usec = c1b_load(ctx, cluster, gid, target, clients, n,
                                                   LOAD_SEED + obs * 100 + clients,
                                                   f"c1b-{obs}-{config}")
                t1 = time.time_ns()
                ps1 = ps_sample([target.pid])
                answers = None
                valid = None
                other: Dict[str, Any] = {}
                if tool == "cluster-probe":
                    finals = result["all"]["final"]
                    answers = result["all"]["calls"]
                    want = "421 graph_not_owned" if target_name == "n2" else "200"
                    valid = finals.get(want, {}).get("count", 0)
                    other = {k: v["count"] for k, v in finals.items() if k != want}
                    measured_s = result["measured_s"]
                else:
                    # contention-probe revision 8: answers by status over the measured
                    # window, and for 421 the hint check (`expect`).
                    statuses = {k: int(v) for k, v in result["statuses"].items()}
                    want = "421" if target_name == "n2" else "200"
                    answers = sum(statuses.values()) + int(result["errors"])
                    other = {k: v for k, v in statuses.items() if k != want}
                    if result["errors"]:
                        other["transport_errors"] = int(result["errors"])
                    valid = statuses.get(want, 0)
                    if want == "421":
                        expect = result.get("expect") or {}
                        # Answers other than 421 (`unexpected`) are already counted by
                        # status above; only invalid or wrong hints are added here.
                        bad = int(expect.get("hint_invalid", 0))
                        wrong_owner = sum(c for o, c in (expect.get("hint_owners") or {}).items()
                                          if o != "n1")
                        if bad or wrong_owner or not expect:
                            other["421_bad_hint"] = bad + wrong_owner if expect else valid
                        valid -= other.get("421_bad_hint", 0)
                    measured_s = result["config"]["measure_ms"] / 1000
                record = {"block": "C1b", "config": config, "obs": obs, "tool": tool,
                          "graph": gid, "n": n, "clients": clients, "target": target_name,
                          "expected": "421" if target_name == "n2" else "200",
                          "wall_ns": t1 - t0, "etcd_cpu_usec_measured_window": etcd_usec,
                          "etcd_cpu_usec_per_answer": (etcd_usec / answers
                                                       if etcd_usec is not None and answers
                                                       else None),
                          "target_cpu_s_whole_load": (ps1.get(target.pid, (None, None))[1] or 0)
                          - (ps0.get(target.pid, (None, None))[1] or 0),
                          "answers": answers, "expected_answers": valid,
                          "expected_answers_per_s": (valid / measured_s
                                                     if valid is not None else None),
                          "other_answers": other,
                          "answers_503": (int((result.get("statuses") or {}).get("503", 0))
                                          if tool == "contention-probe" else
                                          sum(v["count"] for k, v in
                                              result["all"]["final"].items()
                                              if k.startswith("503"))),
                          "a17_preflight": result.get("a17_preflight"), "result": result}
                ctx.emit(record)
                if tool == "contention-probe":
                    ctx.check("C1b", config, obs, "every answer as expected (421 with a valid "
                              "hint naming n1 from n2, 200 from n1)", not other,
                              {"other": other, "expect": result.get("expect")}, decisive=False)
                else:
                    ctx.check("C1b", config, obs, "every answer as expected (421 with a valid "
                              "hint naming n1 from n2, 200 from n1)",
                              not other and result["noop_writes"] == 0,
                              {"other": other, "noop_writes": result["noop_writes"],
                               "unexpected": result["unexpected"][:5]}, decisive=False)
        finally:
            cluster.stop()


# --- C1c --------------------------------------------------------------------------------------

def block_c1c(ctx: Ctx) -> None:
    n = ctx.p["c1c_n"]
    ctx.disk("C1c")
    cluster = Cluster(ctx, "c1c-0", 3)
    try:
        gid = cluster.create(cluster.node("n1"))
        detail = wait_state(cluster, gid, settled, 60)
        if detail["owner"] != "n1":
            raise InfrastructureFailure(f"C1c graph placed on {detail['owner']}, not n1")
        cluster.build(gid, n, ctx.graph_edges(n), "C1c build")
        t0 = time.time_ns()
        done = run([ctx.probe, "first-request", "--nodes",
                    ",".join(node.url for node in cluster.nodes), "--graph", gid,
                    "--owner-index", "0", "--non-owner-index", "1",
                    "--instances", str(ctx.p["c1c_instances"]),
                    "--steady", str(ctx.p["c1c_steady"]), "--n", str(n), "--read-batch", "8",
                    "--seed", str(LOAD_SEED)], timeout=1800)
        result = last_json(done.stdout)
        ctx.emit({"block": "C1c", "config": "first-request", "obs": 0, "graph": gid, "n": n,
                  "wall_ns": time.time_ns() - t0, "result": result})
        ctx.check("C1c", "first-request", 0, "one hint per first request to the non-owner, "
                  "none otherwise", result["first_requests_with_wrong_hint_count"] == 0
                  and result["steady_hints_followed"] == 0,
                  {"wrong": result["first_requests_with_wrong_hint_count"],
                   "steady_hints": result["steady_hints_followed"]}, decisive=False)
    finally:
        cluster.stop()


# --- C2 ---------------------------------------------------------------------------------------

def moved_position(node: Node, gid: str) -> Optional[int]:
    for line in node.log_text().splitlines():
        if "graph moved here" in line and gid in line:
            found = re.search(r"position=(\d+)", line)
            if found:
                return int(found.group(1))
    return None


def poll_move(cluster: Cluster, gid: str, source: Node, destination: Node,
              watch: Sequence[Node]) -> Dict[str, Any]:
    """Polls the move every 50 ms until it commits or fails. Each poll reads an owner-only
    route of the destination first, then the admin route, and samples RSS and CPU time of
    ``watch``."""
    polls: List[Dict[str, Any]] = []
    premature: List[Dict[str, Any]] = []
    samples: List[Dict[str, Any]] = []
    pids = [node.pid for node in watch]
    t_end = time.monotonic() + MOVE_TIMEOUT_S
    next_tick = time.monotonic()
    while True:
        if time.monotonic() > t_end:
            raise InfrastructureFailure(f"{gid}: move not finished within {MOVE_TIMEOUT_S} s")
        t0 = time.time_ns()
        dest_status = destination.try_req("GET", f"/v1/graphs/{gid}/stats")[0]
        t1 = time.time_ns()
        detail = cluster.detail(gid)
        t2 = time.time_ns()
        sample = ps_sample(pids)
        samples.append({"t_ns": t2, **{node.name: sample.get(node.pid, (None, None))
                                       for node in watch}})
        move = detail.get("move") or {}
        request = detail.get("move_request") or {}
        poll = {"t0_ns": t0, "t1_ns": t1, "t2_ns": t2, "dest_status": dest_status,
                "owner": detail["owner"], "epoch": detail["epoch"],
                "move": move.get("state"), "request": request.get("state")}
        polls.append(poll)
        committed = detail["owner"] == destination.name and \
            move.get("state") in (None, "committed")
        if dest_status == 200 and not committed:
            premature.append(poll)
        if committed and not request:
            break
        if move.get("state") == "aborted" or request.get("state") == "failed":
            break
        next_tick += POLL_MOVE_S
        time.sleep(max(0.0, next_tick - time.monotonic()))
    return {"polls": polls, "premature": premature, "samples": samples, "final": detail}


def phases(polls: Sequence[Dict[str, Any]], t_request: int) -> Dict[str, Any]:
    """First poll time of each observed state, relative to the move request (ns)."""
    first: Dict[str, int] = {}
    for poll in polls:
        state = poll["move"] or (poll["request"] and f"request-{poll['request']}")
        if state and state not in first:
            first[state] = poll["t2_ns"] - t_request
    return first


def cutover_polled(first: Dict[str, int]) -> Optional[int]:
    """From the first poll showing ``cutover`` to the first showing ``committed`` (an upper
    bound of the cutover within the 50 ms polling period); None if either was not seen."""
    if "cutover" in first and "committed" in first:
        return first["committed"] - first["cutover"]
    return None


def c2_observation(ctx: Ctx, n: int, obs: int, edges: Sequence[Tuple[int, int]]) -> None:
    config = f"n{n}"
    ctx.disk(f"C2 {config} obs {obs}")
    cluster = Cluster(ctx, f"c2-{n}-{obs}", 2)
    try:
        src, dst = cluster.node("n1"), cluster.node("n2")
        gid = cluster.create(src)
        detail = wait_state(cluster, gid, settled, 60)
        if detail["owner"] != "n1":
            raise InfrastructureFailure(f"C2 graph placed on {detail['owner']}, not n1")
        t_build = time.monotonic()
        model = cluster.build(gid, n, edges, f"C2 {config} obs {obs} build")
        build_s = time.monotonic() - t_build
        dst_before = st.dir_bytes(dst.data)
        src_before = st.dir_bytes(src.data)
        load = Load(ctx, f"c2-{n}-{obs}", [
            "--nodes", f"{src.url},{dst.url}", "--graphs", gid, "--writers", "4",
            "--readers", "4", "--batch", "64", "--read-batch", "8", "--n", str(n),
            "--graph-seed", str(GRAPH_SEED), "--seed", str(LOAD_SEED + obs)], cap_s=3600)
        time.sleep(ctx.p["c2_pre_s"])
        ps0 = ps_sample([src.pid, dst.pid])
        t_request = time.time_ns()
        status, _, reply = src.req("POST", f"/v1/cluster/graphs/{gid}/move",
                                   json.dumps({"destination": "n2"}).encode())
        if status != 202:
            load.finish()
            raise InfrastructureFailure(f"move request: {status} {reply}")
        polled = poll_move(cluster, gid, src, dst, [src, dst])
        t_done = polled["polls"][-1]["t2_ns"]
        ps1 = ps_sample([src.pid, dst.pid])
        dst_after = st.dir_bytes(dst.data)
        src_after_commit = st.dir_bytes(src.data)
        time.sleep(ctx.p["c2_post_s"])
        summary = load.finish()
        src_end = st.dir_bytes(src.data)
        final = polled["final"]
        aborted = final["owner"] != "n2"
        acks = [a for a in load.acks() if a["status"] == "acked" and a["graph"] == gid]
        unknown = [a for a in load.acks() if a["status"] == "unknown"]
        calls = load.calls()
        t0 = load.t_start_ns

        # Write pause: the longest gap between acknowledged writes that spans the move.
        times = sorted(a["t_ack_ns"] for a in acks)
        spanning = [(b - a, a, b) for a, b in zip(times, times[1:])
                    if b >= t_request and a <= t_done]
        pause = max(spanning) if spanning else None
        writes_in_move = [c for c in calls if c["kind"] == "write"
                          and t_request <= c["t_start_ns"] <= t_done]
        rss = {name: max((s[name][0] or 0) for s in polled["samples"]) for name in ("n1", "n2")}
        cpu = {name: (ps1.get(node.pid, (None, None))[1] or 0)
               - (ps0.get(node.pid, (None, None))[1] or 0)
               for name, node in (("n1", src), ("n2", dst))}
        position = moved_position(dst, gid) if not aborted else None
        record = {
            "block": "C2", "config": config, "obs": obs, "graph": gid, "n": n,
            "edges": len(edges), "build_s": build_s, "build_version": model.version,
            "aborted": aborted, "final": final,
            "move_time_ns": t_done - t_request,
            "phases_ns": phases(polled["polls"], t_request), "polls": len(polled["polls"]),
            "cutover_position": position,
            "write_pause_ns": pause[0] if pause else None,
            "write_pause_at_ns": [pause[1] - t_request, pause[2] - t_request] if pause else None,
            "writes_during_move": {
                "calls": len(writes_in_move),
                "graph_moving": sum(c["moving"] for c in writes_in_move),
                "graph_moving_wait_ns": sum(c["moving_wait_ns"] for c in writes_in_move),
                "hints_followed": sum(c["hops"] for c in writes_in_move)},
            "read_before": latency_window(calls, "read", t0, t_request),
            "read_during": latency_window(calls, "read", t_request, t_done),
            "write_before": latency_window(calls, "write", t0, t_request),
            "write_during": latency_window(calls, "write", t_request, t_done),
            "cpu_s_during_move": cpu, "peak_rss_kib_during_move": rss,
            "dest_dir_before": dst_before, "dest_dir_after_commit": dst_after,
            "dest_bytes_written": dst_after["bytes"] - dst_before["bytes"],
            "source_dir_before": src_before, "source_dir_after_commit": src_after_commit,
            "source_dir_end": src_end, "acked_batches": len(acks),
            "unknown_outcomes": len(unknown),
            "graph_moving_retry_after_s": summary["kinds"].get("write", {}).get("retry_after_s"),
            "cutover_polled_ns": cutover_polled(phases(polled["polls"], t_request)),
            "probe": summary}

        # Gate 1: destination state against every acknowledged batch.
        try:
            expected = apply_acks(model, acks, f"C2 {config} obs {obs}")
            owner = dst if not aborted else src
            state = st.gate(owner, gid, expected, f"C2 {config} obs {obs} {owner.name}")
            ok1, detail1 = True, state
        except GateFailure as failure:
            ok1, detail1 = False, str(failure)
        record["gate_state"] = detail1
        # Gate 2: no batch acknowledged by the source after the cutover position.
        method = "destination log"
        cut = position
        if cut is None and not aborted:
            dest_starts = [a["version"] - len(a["ops"]) for a in acks if a["node"] == 1]
            cut = min(dest_starts) if dest_starts else None
            method = "first destination acknowledgement"
        late = [a for a in acks if a["node"] == 0 and cut is not None and a["version"] > cut]
        early = [a for a in acks if a["node"] == 1 and cut is not None
                 and a["version"] - len(a["ops"]) < cut]
        ok2 = aborted or (cut is not None and not late and not early)
        record["gate_split_owner"] = {"cutover_position": cut, "method": method,
                                      "source_acks_after": len(late),
                                      "destination_acks_before": len(early)}
        # Gate 3: no 200 from the destination before the catalog shows the move committed.
        uncommitted = [p["t1_ns"] for p in polled["polls"]
                       if not (p["owner"] == "n2" and p["move"] in (None, "committed"))]
        last_uncommitted = max(uncommitted) if uncommitted else t_request
        early_200 = [c for c in calls if c["node"] == 1 and c["status"] == 200
                     and c["t_start_ns"] + c["lat_ns"] < last_uncommitted]
        ok3 = not polled["premature"] and not early_200
        record["gate_premature"] = {"poller": polled["premature"][:5],
                                    "client_200_before_commit": len(early_200)}
        ctx.emit(record)
        ctx.check("C2", config, obs, "pause within the cutover bound (5 s)",
                  pause is not None and pause[0] <= CUTOVER_BOUND_S * 1e9,
                  record["write_pause_ns"], decisive=False)
        ctx.check("C2", config, obs, "move committed (not aborted)", not aborted,
                  final, decisive=False)
        ctx.check("C2", config, obs, "no 4xx/5xx other than graph_moving/graph_not_owned and "
                  "no no-op write", not summary["unexpected"] and summary["noop_writes"] == 0,
                  {"unexpected": summary["unexpected"][:5], "noop": summary["noop_writes"]},
                  decisive=False)
        ctx.check("C2", config, obs, "destination state equals every acknowledged batch",
                  ok1, detail1, decisive=True)
        ctx.check("C2", config, obs, "no batch acknowledged by the source after the cutover "
                  "position", ok2, record["gate_split_owner"], decisive=True)
        ctx.check("C2", config, obs, "no 200 from the destination before takeover", ok3,
                  record["gate_premature"], decisive=True)
    finally:
        cluster.stop()


def block_c2(ctx: Ctx) -> None:
    for n, moves in ctx.p["c2_sizes"]:
        edges = ctx.graph_edges(n)
        for obs in range(moves):
            c2_observation(ctx, n, obs, edges)
        ctx.edges.pop(n, None)


# --- C4 ---------------------------------------------------------------------------------------

def owners(cluster: Cluster, gids: Sequence[str]) -> Dict[str, str]:
    listed = {g["id"]: g["owner"] for g in cluster.graphs()}
    return {gid: listed.get(gid, "?") for gid in gids}


def block_c4(ctx: Ctx) -> None:
    count, n = ctx.p["c4_graphs"], ctx.p["c4_n"]
    edges = ctx.graph_edges(n)
    ctx.disk("C4")
    cluster = Cluster(ctx, "c4-0", 3, etcd_kind="triple")
    try:
        gids = []
        for i in range(count):
            via = cluster.nodes[i % 3]
            gid = cluster.create(via)
            wait_state(cluster, gid, settled, 60)
            gids.append(gid)
        models = {gid: cluster.build(gid, n, edges, f"C4 build {gid}") for gid in gids}
        placed = owners(cluster, gids)
        capacity_placed = cluster.listed()
        load = Load(ctx, "c4-0", [
            "--nodes", ",".join(node.url for node in cluster.nodes), "--graphs", ",".join(gids),
            "--mixed", "8", "--read-pct", "90", "--batch", "8", "--read-batch", "8",
            "--n", str(n), "--graph-seed", str(GRAPH_SEED), "--seed", str(LOAD_SEED),
            "--start", "random"], cap_s=3600)
        t_load = load.t_start_ns
        timeline: Dict[str, int] = {}
        time.sleep(ctx.p["c4_move_at_s"])
        # One move: the first graph on n1, to n2.
        moved = next((g for g in gids if placed[g] == "n1"), gids[0])
        destination = "n2" if placed[moved] != "n2" else "n1"
        timeline["move_request"] = time.time_ns()
        status, _, reply = cluster.node("n1").req(
            "POST", f"/v1/cluster/graphs/{moved}/move",
            json.dumps({"destination": destination}).encode())
        if status != 202:
            raise InfrastructureFailure(f"C4 move request: {status} {reply}")
        wait_state(cluster, moved, lambda d: d["owner"] == destination and settled(d)
                   or (d.get("move_request") or {}).get("state") == "failed", MOVE_TIMEOUT_S)
        timeline["move_done"] = time.time_ns()
        # Drain n3 to completion.
        timeline["drain_request"] = time.time_ns()
        status, _, reply = cluster.node("n1").req("POST", "/v1/cluster/nodes/n3/drain")
        if status != 202:
            raise InfrastructureFailure(f"C4 drain request: {status} {reply}")
        deadline = time.monotonic() + DRAIN_TIMEOUT_S
        while True:
            if time.monotonic() > deadline:
                raise InfrastructureFailure("C4 drain not complete in time")
            # The catalog side: no graph on n3, and every graph that was there settled on
            # its new owner.
            now = owners(cluster, gids)
            if "n3" not in now.values() and \
                    all(settled(cluster.detail(g)) for g in gids if placed[g] == "n3"):
                break
            time.sleep(0.2)
        timeline["drain_catalog_done"] = time.time_ns()
        # The documented completion: n3's capacity.graphs falls to 0 on GET
        # /v1/cluster/nodes. Waited for at most CAPACITY_WAIT_S after the catalog side; if it
        # does not fall, the check below is non-PASS and the run goes on.
        n3_capacity_at_done = None
        capacity_deadline = time.monotonic() + CAPACITY_WAIT_S
        while True:
            n3_capacity_at_done = ((cluster.listed().get("n3", {}).get("capacity") or {})
                                   .get("graphs"))
            if n3_capacity_at_done == 0 or time.monotonic() > capacity_deadline:
                break
            time.sleep(0.2)
        timeline["drain_done"] = time.time_ns()
        after_drain = owners(cluster, gids)
        capacity_drained = cluster.listed()
        # Restart n2 and wait until it serves its graphs again.
        n2 = cluster.node("n2")
        timeline["restart_stop"] = time.time_ns()
        n2.restart()
        timeline["restart_spawn"] = time.time_ns()
        n2.wait_health()
        timeline["restart_health"] = time.time_ns()
        its = [g for g, o in after_drain.items() if o == "n2"]
        deadline = time.monotonic() + REJOIN_TIMEOUT_S
        while True:
            if time.monotonic() > deadline:
                raise InfrastructureFailure("C4 n2 did not rejoin in time")
            if "n2" in cluster.listed() and all(
                    n2.try_req("GET", f"/v1/graphs/{g}/stats")[0] == 200 for g in its):
                break
            time.sleep(0.05)
        timeline["rejoin_done"] = time.time_ns()
        left = ctx.p["c4_load_min_s"] - (time.time_ns() - t_load) / 1e9
        if left > 0:
            time.sleep(left)
        timeline["load_stop"] = time.time_ns()
        summary = load.finish()
        acks = load.acks()
        calls = load.calls()
        final = owners(cluster, gids)

        # Gate: exactly one owner per graph (admin and a probe of all three nodes).
        split = []
        for gid in gids:
            detail = cluster.detail(gid)
            answers = {}
            for node in cluster.nodes:
                status, _, body = node.try_req("GET", f"/v1/graphs/{gid}/stats")
                hint = (body or {}).get("owner", {}).get("node") if isinstance(body, dict) \
                    else None
                answers[node.name] = (status, hint)
            serving = [name for name, (s, _) in answers.items() if s == 200]
            hints = {h for s, h in answers.values() if s == 421}
            if not settled(detail) or serving != [detail["owner"]] or \
                    hints - {detail["owner"]} or \
                    any(s not in (200, 421) for s, _ in answers.values()):
                split.append({"graph": gid, "detail": detail, "answers": answers})
        # Gate: no acknowledged write lost on any graph.
        lost = []
        states = {}
        for gid in gids:
            mine = [a for a in acks if a["status"] == "acked" and a["graph"] == gid]
            try:
                expected = apply_acks(models[gid], mine, f"C4 {gid}")
                owner = cluster.node(final[gid])
                states[gid] = st.gate(owner, gid, expected, f"C4 {gid}")["state_version"]
            except (GateFailure, StopIteration) as failure:
                lost.append({"graph": gid, "error": str(failure)})
        # Gate: answers during the load.
        exchanges = summary["all"]["exchanges"]
        # Amendment A13 (PLAN.md section 12): `503 shutting_down` is accepted only as the
        # final answer of n2, answered inside its planned restart (from the stop signal to
        # the process's exit and respawn). The router never retries it, so every such
        # exchange is a final answer with its node and time in the request log. Any other
        # shutting_down answer still fails the gate.
        n2_index = [node.name for node in cluster.nodes].index("n2")
        lo, hi = timeline["restart_stop"], timeline["restart_spawn"]
        shutting = [c for c in calls if c["class"] == SHUTTING_DOWN]
        in_restart = [c for c in shutting if c["node"] == n2_index
                      and lo <= c["t_start_ns"] + c["lat_ns"] <= hi]
        accepted = len(in_restart) if len(in_restart) == len(shutting) and \
            exchanges.get(SHUTTING_DOWN, {}).get("count", 0) == len(shutting) else 0
        finals = Counter(c["class"] for c in calls)
        others = {k: v["count"] for k, v in exchanges.items() if k not in ALLOWED_C4}
        others.update({f"final {k}": v for k, v in finals.items() if k not in ALLOWED_C4})
        if accepted:
            others.pop(SHUTTING_DOWN, None)
            others.pop(f"final {SHUTTING_DOWN}", None)
        shutting_report = {
            "accepted_from_n2_in_restart": accepted,
            "shutting_down_total": len(shutting),
            "outside_rule": [{"node": c["node"], "t_answer_ns": c["t_start_ns"] + c["lat_ns"],
                              "kind": c["kind"]} for c in shutting
                             if c not in in_restart][:10],
            "restart_window_ns": [lo, hi]}

        def window(a: str, b: str) -> Dict[str, Any]:
            t_a, t_b = timeline[a], timeline[b]
            return {"all": latency_window([dict(c, kind="x") for c in calls], "x", t_a, t_b),
                    "classes": dict(Counter(c["class"] for c in calls
                                            if t_a <= c["t_start_ns"] < t_b))}

        timeline_rel = {k: (v - t_load) / 1e9 for k, v in timeline.items()}
        record = {
            "block": "C4", "config": "3-node", "obs": 0, "graphs": len(gids), "n": n,
            "owners_after_placement": dict(Counter(placed.values())),
            "owners_after_drain": dict(Counter(after_drain.values())),
            "owners_final": dict(Counter(final.values())),
            "capacity_after_placement": capacity_placed, "capacity_after_drain": capacity_drained,
            "capacity_final": cluster.listed(), "moved_graph": moved,
            "n3_capacity_graphs_at_drain_done": n3_capacity_at_done,
            "move_destination": destination, "timeline_s": timeline_rel,
            "move_time_ns": timeline["move_done"] - timeline["move_request"],
            "drain_time_ns": (timeline["drain_done"] - timeline["drain_request"]
                              if n3_capacity_at_done == 0 else None),
            "drain_catalog_time_ns": timeline["drain_catalog_done"] - timeline["drain_request"],
            "rejoin_time_ns": timeline["rejoin_done"] - timeline["restart_stop"],
            "rejoin_from_spawn_ns": timeline["rejoin_done"] - timeline["restart_spawn"],
            "health_from_spawn_ns": timeline["restart_health"] - timeline["restart_spawn"],
            "phase_move": window("move_request", "move_done"),
            "phase_drain": window("drain_request", "drain_done"),
            "phase_rejoin": window("restart_stop", "rejoin_done"),
            "acked_batches": sum(a["status"] == "acked" for a in acks),
            "unknown_outcomes": sum(a["status"] == "unknown" for a in acks),
            "final_state_versions": states, "probe": summary,
            "answers_by_class": exchanges, "final_classes": dict(finals),
            "other_answers": others, "shutting_down_c4": shutting_report,
            "split_owner": split[:5], "lost": lost[:5]}
        ctx.emit(record)
        ctx.check("C4", "3-node", 0, "n3 advertises capacity.graphs 0 once drained (the "
                  "documented drain completion), within 30 s of the catalog side", n3_capacity_at_done == 0,
                  {"n3_capacity_graphs": n3_capacity_at_done,
                   "owned_after_drain": dict(Counter(after_drain.values()))}, decisive=False)
        ctx.check("C4", "3-node", 0, "no acknowledged write lost on any graph", not lost,
                  lost[:5], decisive=True)
        ctx.check("C4", "3-node", 0, "exactly one owner per graph at the end", not split,
                  split[:5], decisive=True)
        ctx.check("C4", "3-node", 0, "no answer other than 200, 421 graph_not_owned, 503 "
                  "graph_moving, 503 graph_owner_unavailable (and, under A13, 503 shutting_down from "
                  "n2 inside its restart)", not others,
                  {"others": others, "shutting_down": shutting_report},
                  decisive=True)
    finally:
        cluster.stop()


# --- Main -------------------------------------------------------------------------------------

def default_knotrel_dir(server_bin: Path) -> Path:
    for candidate in (server_bin.parent.parent.parent, REPO.parent / "knotrel"):
        if (candidate / "scripts" / "start-test-etcd.sh").is_file():
            return candidate
    raise SystemExit("--knotrel-dir: no knotrel checkout with scripts/start-test-etcd.sh found")


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--server-bin", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--blocks", default=",".join(BLOCKS))
    parser.add_argument("--cluster-probe-bin",
                        default=str(REPO / "target-cluster-probe" / "release" / "cluster-probe"))
    parser.add_argument("--contention-bin",
                        help="contention-probe revision 8 for C1b; without it C1b uses "
                             "cluster-probe load --no-follow")
    parser.add_argument("--knotrel-dir",
                        help="knotrel checkout holding scripts/start-test-etcd.sh (default: "
                             "the checkout of --server-bin, else ../knotrel)")
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--deadline-epoch", type=float,
                        help="Unix time of the window's cap: a block not started by then is "
                             "left out and the run ends as incomplete (exit 6)")
    parser.add_argument("--etcd3-everywhere", action="store_true",
                        help="smoke only: use the 3-member etcd for every block (when the "
                             "single-member container name is taken by another user)")
    args = parser.parse_args(argv)
    if args.etcd3_everywhere and not args.smoke:
        parser.error("--etcd3-everywhere is for --smoke only")
    profile = "smoke" if args.smoke else "full"
    args.server_bin = confined_executable(args.server_bin, "--server-bin")
    args.cluster_probe_bin = confined_executable(args.cluster_probe_bin, "--cluster-probe-bin")
    args.contention_bin = (confined_executable(args.contention_bin, "--contention-bin")
                           if args.contention_bin else None)
    args.knotrel_dir = (confined(args.knotrel_dir, "--knotrel-dir") if args.knotrel_dir
                        else default_knotrel_dir(args.server_bin))
    out = confined(args.out, "--out")
    blocks = args.blocks.split(",")
    if any(b not in BLOCKS for b in blocks) or len(set(blocks)) != len(blocks):
        parser.error(f"--blocks must be distinct names among {', '.join(BLOCKS)}")
    out.mkdir(parents=True, exist_ok=False)
    if st.free_gb(out) < MIN_FREE_GB:
        print(json.dumps({"state": "nonconforming",
                          "end_cause": f"free disk {st.free_gb(out):.1f} GB < {MIN_FREE_GB} GB"}))
        return 4
    sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()  # noqa: E731
    record = {"schema": "v150q-cluster-record-1", "preparatory": profile != "full",
              "profile": profile, "argv": sys.argv, "blocks": blocks,
              "server_bin": str(args.server_bin), "server_sha256": sha(args.server_bin),
              "cluster_probe_bin": str(args.cluster_probe_bin),
              "cluster_probe_sha256": sha(args.cluster_probe_bin),
              "contention_bin": str(args.contention_bin) if args.contention_bin else None,
              "contention_sha256": sha(args.contention_bin) if args.contention_bin else None,
              "c1b_tool": "contention-probe" if args.contention_bin else "cluster-probe",
              "etcd3_everywhere": args.etcd3_everywhere,
              "knotrel_dir": str(args.knotrel_dir), "sizes": PROFILES[profile],
              "graph_seed": GRAPH_SEED, "order_seed": ORDER_SEED, "load_seed": LOAD_SEED,
              "cutover_timeout_ms": "default (5000)", "auth": "off",
              "host": n1.host(), "free_gb": st.free_gb(out), "start": time.time()}
    (out / "record.json").write_text(json.dumps(record, indent=1, default=list) + "\n")
    atexit.register(REGISTRY.cleanup)
    DOCKER_SOCKET[0] = docker_socket()

    def on_signal(signum: int, _frame: Any) -> None:
        raise KeyboardInterrupt(f"signal {signum}")

    signal.signal(signal.SIGTERM, on_signal)
    signal.signal(signal.SIGHUP, on_signal)
    state, cause, code = "complete", "all blocks ran", 0
    timings: Dict[str, float] = {}
    started = time.monotonic()
    functions = {"C1b": block_c1b, "C1c": block_c1c, "C2": block_c2, "C4": block_c4}
    with (out / "raw.jsonl").open("w") as raw:
        ctx = Ctx(args, out, profile, raw)
        try:
            for block in blocks:
                if args.deadline_epoch is not None and time.time() >= args.deadline_epoch:
                    state, cause, code = "incomplete", f"window cap reached before {block}", 6
                    break
                ctx.disk(block)
                t = time.monotonic()
                functions[block](ctx)
                timings[block] = round(time.monotonic() - t, 1)
                print(json.dumps({"block": block, "wall_s": timings[block]}), flush=True)
        except GateFailure as failure:
            state, cause, code = "failed", f"correctness gate: {failure}", 3
        except HostFailure as failure:
            state, cause, code = "nonconforming", f"host: {failure}", 4
        except InfrastructureFailure as failure:
            state, cause, code = "failed", f"infrastructure: {failure}", 1
        except KeyboardInterrupt as interrupt:
            state, cause, code = "nonconforming", f"interrupted {interrupt}", 1
        finally:
            REGISTRY.cleanup()
        records = ctx.records
        gates = ctx.gates
    verdicts = Counter(g["verdict"] for g in gates)
    (out / "gates.json").write_text(json.dumps(
        {"preparatory": profile != "full", "summary": dict(verdicts),
         "decisive_failures": [g for g in gates if g["verdict"] == "FAIL"],
         "non_pass": [g for g in gates if g["verdict"] == "NON-PASS"], "checks": gates},
        indent=1, default=str) + "\n")
    (out / "status.json").write_text(json.dumps(
        {"state": state, "end_cause": cause, "preparatory": profile != "full",
         "records": records, "block_wall_s": timings, "gates": dict(verdicts),
         "wall_s": round(time.monotonic() - started, 1), "free_gb_end": st.free_gb(out),
         "end": time.time()}, indent=1) + "\n")
    print(json.dumps({"state": state, "end_cause": cause, "gates": dict(verdicts),
                      "out": str(out)}))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
