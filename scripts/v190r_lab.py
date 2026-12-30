"""Cluster, graphs, writers and samplers of the v1.9.0 replication campaign.

Plan: ``results/v1.9.0-replication/PLAN.md``. Used by ``run_v190r.py``. etcd, the operator,
the nodes and the evidence come from ``l2q_cluster``; this module adds internal mutual TLS,
replicated graphs, writers whose every write can be looked up afterwards, and the counters of
a process and of its internal connections on macOS.
"""

from __future__ import annotations

import ctypes
import json
import os
import random
import shutil
import signal
import subprocess
import threading
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Set, Tuple

import l2q_cluster as h
import l2q_import as imp
import run_v130q_snapshot as n1

NODES = ("n1", "n2", "n3")
GRAPH_SEED = 5_000_001
#: The configurations of the plan (section 2); ``None`` is a graph without replicas.
CONFIGS: Dict[str, Optional[Dict[str, Any]]] = {
    "none": None,
    "leader-1": {"replicas": 1, "ack": "leader"},
    "sync-1": {"replicas": 1, "ack": "in_sync", "min_in_sync": 2},
    "sync-2": {"replicas": 2, "ack": "in_sync", "min_in_sync": 2},
}
#: Operations in one maintenance batch (adding vertices, cutting edges, looking writes up).
BATCH = 1000
LOST = "knotrel_cluster_lost_acknowledged_writes_total"


class Failure(h.InfrastructureFailure):
    """The run could not be set up or driven: it is repeated, never counted."""


def until(what: str, attempt: Callable[[], Any], timeout: float = 120.0,
          pause: float = 0.02) -> Any:
    """The first true value of ``attempt``, or a :class:`Failure` after ``timeout``."""
    deadline = time.monotonic() + timeout
    while True:
        value = attempt()
        if value:
            return value
        if time.monotonic() > deadline:
            raise Failure(f"not within {timeout:.0f} s: {what}")
        time.sleep(pause)


# --- Counters of a process ------------------------------------------------------------------

class _Usage(ctypes.Structure):
    """``rusage_info_v2`` of ``<sys/resource.h>`` on macOS."""

    _fields_ = [("uuid", ctypes.c_uint8 * 16)] + [
        (name, ctypes.c_uint64) for name in (
            "user", "system", "idle_wakeups", "interrupt_wakeups", "pageins", "wired",
            "resident", "footprint", "start", "exit", "child_user", "child_system",
            "child_idle_wakeups", "child_interrupt_wakeups", "child_pageins", "child_elapsed",
            "disk_read", "disk_written")]


class _Timebase(ctypes.Structure):
    _fields_ = [("numerator", ctypes.c_uint32), ("denominator", ctypes.c_uint32)]


def usage(pid: int) -> Dict[str, float]:
    """CPU seconds, resident memory, footprint and bytes written of a process, now."""
    system = ctypes.CDLL("/usr/lib/libSystem.B.dylib", use_errno=True)
    value, base = _Usage(), _Timebase()
    if system.proc_pid_rusage(pid, 2, ctypes.byref(value)) != 0:
        raise Failure(f"proc_pid_rusage({pid}): {os.strerror(ctypes.get_errno())}")
    system.mach_timebase_info(ctypes.byref(base))
    to_seconds = base.numerator / base.denominator / 1e9
    return {"cpu_s": (value.user + value.system) * to_seconds, "resident": value.resident,
            "footprint": value.footprint, "disk_written": value.disk_written}


def parse_nettop(text: str, port: int) -> Dict[str, int]:
    """Bytes in both directions of each connection of a process to its own ``port``, from
    ``nettop -n -x -L 1 -m tcp -J bytes_in,bytes_out``.

    >>> parse_nettop(",bytes_in,bytes_out,\\nk.1,7,9,\\n"
    ...              "tcp4 127.0.0.1:70<->127.0.0.1:81,3,4,\\n"
    ...              "tcp4 127.0.0.1:71<->127.0.0.1:70,5,5,\\n", 70)
    {'tcp4 127.0.0.1:70<->127.0.0.1:81': 7}
    """
    out = {}
    for line in text.splitlines():
        fields = line.split(",")
        name = fields[0]
        if "<->" not in name or not name.split("<->")[0].endswith((f":{port}", f".{port}")):
            continue
        if len(fields) >= 3 and fields[1].isdigit() and fields[2].isdigit():
            out[name] = int(fields[1]) + int(fields[2])
    return out


class InternalBytes(threading.Thread):
    """The bytes on the internal listeners of ``nodes``, read every second. Every internal
    connection ends at one listener, so none is counted twice. A connection that opens and
    closes between two readings is missed."""

    def __init__(self, nodes: Sequence[h.Node]) -> None:
        super().__init__(daemon=True)
        self.nodes, self.halt = list(nodes), threading.Event()
        self.first: Dict[Tuple[str, str], int] = {}
        self.last: Dict[Tuple[str, str], int] = {}
        self.read(self.first)

    def read(self, into: Dict[Tuple[str, str], int]) -> None:
        for node in self.nodes:
            done = subprocess.run(["nettop", "-n", "-x", "-L", "1", "-m", "tcp", "-J",
                                   "bytes_in,bytes_out", "-p", str(node.pid)],
                                  capture_output=True, text=True, timeout=30)
            for name, count in parse_nettop(done.stdout, node.iport).items():
                into[(node.name, name)] = max(count, into.get((node.name, name), 0))

    def run(self) -> None:
        while not self.halt.wait(1.0):
            self.read(self.last)

    def finish(self) -> int:
        self.halt.set()
        self.join()
        self.read(self.last)
        return sum(count - self.first.get(key, 0) for key, count in self.last.items())


def accounted(node: h.Node) -> int:
    """The accounted bytes of all graphs of a node (its own measure, not resident memory)."""
    _, _, text = node.req("GET", "/metrics")
    for line in text.splitlines():
        if line.startswith("knotrel_memory_accounted_bytes "):
            return int(float(line.split()[1]))
    raise Failure(f"{node.name} reports no accounted bytes")


def tree_bytes(path: Path) -> int:
    """Allocated bytes of the files under ``path``; files that vanish meanwhile count 0."""
    total = 0
    for root, _, files in os.walk(path):
        for name in files:
            try:
                total += os.lstat(os.path.join(root, name)).st_blocks * 512
            except FileNotFoundError:
                pass
    return total


# --- Lag ------------------------------------------------------------------------------------

def lag_ms(samples: Sequence[Dict[str, Any]], node: str) -> List[float]:
    """For each sample, how long ago the owner's log first passed what ``node`` has synced; 0
    when the replica has everything. The resolution is the sampling period.

    >>> s = [{"t_ns": i * 10**8, "position": p, "synced": {"b": q}}
    ...      for i, (p, q) in enumerate([(5, 5), (9, 5), (9, 5), (9, 9)])]
    >>> lag_ms(s, "b")
    [0.0, 0.0, 100.0, 0.0]
    """
    out, first = [], 0
    for sample in samples:
        synced = sample["synced"].get(node)
        if synced is None:
            continue
        while samples[first]["position"] <= synced and samples[first] is not sample:
            first += 1
        behind = sample["position"] > synced
        out.append((sample["t_ns"] - samples[first]["t_ns"]) / 1e6 if behind else 0.0)
    return out


class LagSampler(threading.Thread):
    """Reads the replicas' positions from the owner every 100 ms."""

    def __init__(self, owner: h.Node, graph: str) -> None:
        super().__init__(daemon=True)
        self.client = h.ShortClient(owner.port)
        self.path = f"/v1/cluster/graphs/{graph}"
        self.halt = threading.Event()
        self.samples: List[Dict[str, Any]] = []

    def run(self) -> None:
        started = time.monotonic()
        while not self.halt.wait(max(0.0, started - time.monotonic())):
            started += 0.1
            t = time.time_ns()
            status, body = self.client.get(self.path)
            replication = (body or {}).get("replication") if status == 200 else None
            if replication and replication.get("position") is not None:
                synced = {r["node"]: int(r["synced"]) for r in replication["replicas"]
                          if r.get("synced") is not None}
                self.samples.append({"t_ns": t, "position": int(replication["position"]),
                                     "synced": synced})

    def finish(self) -> Dict[str, Any]:
        self.halt.set()
        self.join()
        self.client.close()
        nodes = sorted({name for s in self.samples for name in s["synced"]})
        records = [s["position"] - s["synced"][n] for n in nodes for s in self.samples
                   if n in s["synced"]]
        times = [value for n in nodes for value in lag_ms(self.samples, n)]
        return {"samples": len(self.samples), "records": describe(records), "ms": describe(times)}


def describe(values: Sequence[float]) -> Dict[str, Any]:
    """Count, median, p99 (nearest rank) and maximum.

    >>> describe([3, 1, 2])
    {'n': 3, 'p50': 2, 'p99': 3, 'max': 3}
    """
    if not values:
        return {"n": 0}
    ordered = sorted(values)

    def pick(percent: int) -> float:
        return ordered[max(1, -(-percent * len(ordered) // 100)) - 1]
    return {"n": len(ordered), "p50": pick(50), "p99": pick(99), "max": ordered[-1]}


# --- Writers --------------------------------------------------------------------------------

class Writers:
    """Closed-loop writers of single links between two vertices of their own, so that a lookup
    of ``connected`` later tells whether that write is there. A write is sent again with its
    ``Idempotency-Key`` until it is answered 200, after a refusal to the node a hint names,
    else to the next one. ``tag`` makes the keys of one use of the same pairs distinct."""

    def __init__(self, nodes: Sequence[h.Node], graph: str, start: int, pairs: Sequence[int],
                 base: int, threads: int, tag: str) -> None:
        self.nodes, self.graph, self.tag = list(nodes), graph, tag
        self.pairs, self.base = list(pairs), base
        self.current = start
        self.halt = threading.Event()
        self.lock = threading.Lock()
        self.next = 0
        self.log: List[Dict[str, Any]] = []
        self.threads = [threading.Thread(target=self.work, daemon=True) for _ in range(threads)]
        for thread in self.threads:
            thread.start()

    def vertices(self, pair: int) -> Tuple[str, str]:
        return str(self.base + 2 * pair), str(self.base + 2 * pair + 1)

    def work(self) -> None:
        clients: Dict[int, Any] = {}
        path = f"/v1/graphs/{self.graph}/operations"
        while not self.halt.is_set():
            with self.lock:
                if self.next == len(self.pairs):
                    return
                pair = self.pairs[self.next]
                self.next += 1
            source, target = self.vertices(pair)
            body = json.dumps({"op": "link", "source": source, "target": target}).encode()
            headers = {"content-type": "application/json", "idempotency-key": f"{self.tag}-{pair}"}
            record = {"pair": pair, "t_send_ns": time.time_ns(), "refused": 0, "acked": False}
            while True:
                index = self.current
                status, answer = self.send(clients, index, path, body, headers)
                if status == 200:
                    record.update(acked=True, t_ack_ns=time.time_ns(),
                                  node=self.nodes[index].name)
                    break
                record["refused"] += 1
                record["last"] = [status, (answer or {}).get("code")]
                if self.halt.is_set():
                    break
                self.redirect(index, answer)
                time.sleep(0.002)
            with self.lock:
                self.log.append(record)

    def send(self, clients: Dict[int, Any], index: int, path: str, body: bytes,
             headers: Dict[str, str]) -> Tuple[int, Any]:
        """One request, never repeated by itself; status 0 without an answer."""
        import http.client
        connection = clients.get(index) or http.client.HTTPConnection(
            "127.0.0.1", self.nodes[index].port, timeout=10)
        clients[index] = connection
        try:
            connection.request("POST", path, body, headers)
            response = connection.getresponse()
            raw = response.read()
            return response.status, json.loads(raw) if raw else None
        except (OSError, http.client.HTTPException, ValueError):
            connection.close()
            clients.pop(index, None)
            return 0, None

    def redirect(self, index: int, answer: Any) -> None:
        owner = answer.get("owner") if isinstance(answer, dict) else None
        urls = [node.url for node in self.nodes]
        if isinstance(owner, dict) and owner.get("url") in urls:
            self.current = urls.index(owner["url"])
        elif not isinstance(answer, dict) or answer.get("code") != "graph_moving":
            self.current = (index + 1) % len(self.nodes)

    def first_ack(self, node: str, after_ns: int) -> Optional[int]:
        """When ``node`` first acknowledged a write after ``after_ns``."""
        with self.lock:
            return min((r["t_ack_ns"] for r in self.log if r["acked"] and r["node"] == node
                        and r["t_ack_ns"] > after_ns), default=None)

    def stop(self) -> List[Dict[str, Any]]:
        self.halt.set()
        for thread in self.threads:
            thread.join()
        return self.log


# --- The cluster ----------------------------------------------------------------------------

class Lab:
    """One etcd cluster and three nodes, started again on empty directories for each run."""

    def __init__(self, evidence: h.Evidence, binary: Path, probe: Path, knotrel_dir: Path,
                 tag: str, base_port: int, run_id: str) -> None:
        self.ev, self.binary, self.probe = evidence, binary, probe
        self.etcd = h.Etcd(evidence, knotrel_dir, tag, base_port, run_id)
        self.work = evidence.root / "work"
        self.nodes: Dict[str, h.Node] = {}
        self.edges: Dict[int, List[Tuple[int, int]]] = {}
        self.graph_ids: List[str] = []
        #: More settings of every node.
        self.settings_env: Dict[str, str] = {}

    def start(self) -> None:
        self.vars = self.etcd.start()
        self.op = h.Operator(self.ev, self.binary, self.etcd, self.etcd.enable_auth())
        self.op.run("init")
        self.identity = {}
        for name in NODES:
            key, public = self.op.key(name)
            password, _ = self.op.provision(name, public)
            self.identity[name] = (password, key)

    def close(self) -> None:
        for node in self.nodes.values():
            node.stop(signal.SIGKILL)
        self.etcd.logs()
        self.etcd.stop()

    def internal_env(self, node: h.Node) -> Dict[str, str]:
        certificates = Path(self.vars["KNOTREL_TEST_L2_HOOKS"]) / "internal"
        return {"KNOTREL_CLUSTER_INTERNAL_TLS": "mutual",
                "KNOTREL_CLUSTER_INTERNAL_ADVERTISE_URL":
                    f"https://{node.name}.localhost:{node.iport}",
                "KNOTREL_CLUSTER_INTERNAL_CA_FILE": str(certificates / "ca.pem"),
                "KNOTREL_CLUSTER_INTERNAL_CERT_FILE": str(certificates / f"{node.name}.pem"),
                "KNOTREL_CLUSTER_INTERNAL_KEY_FILE": str(certificates / f"{node.name}-key.pem"),
                **self.settings_env}

    def fresh(self, names: Sequence[str] = NODES) -> None:
        """New processes on empty data directories; the earlier graphs are deleted first."""
        self.clear()
        for name in NODES:
            password, key = self.identity[name]
            node = h.Node(self.ev, self.binary, name, self.work / name, self.vars,
                          h.layout2_env(password, key))
            node.env.update(self.internal_env(node))
            self.nodes[name] = node
        for name in names:
            self.nodes[name].spawn()
        for name in names:
            self.nodes[name].wait("/ready/cluster", 200)
        # A drain outlives the process of its node.
        for name in names:
            status, _, reply = self.nodes[name].req("DELETE", f"/v1/cluster/nodes/{name}/drain")
            if status != 204:
                raise Failure(f"end the drain of {name}: {status} {reply}")

    def alone(self, binary: Path) -> h.Node:
        """One new process of ``binary`` without a cluster, on an empty data directory."""
        self.clear()
        node = h.Node(self.ev, binary, "alone", self.work / "alone", self.vars, {
            "KNOTREL_MEMORY_BUDGET": self.settings_env["KNOTREL_MEMORY_BUDGET"],
            "KNOTREL_METRICS_ENABLED": "true"})
        node.env = {name: value for name, value in node.env.items()
                    if not name.startswith("KNOTREL_CLUSTER")}
        self.nodes = {"alone": node}
        node.spawn().wait("/ready", 200)
        return node

    def kill(self) -> None:
        """Ends every process after a failed run; the next one starts from nothing. The graphs
        stay in the catalog without an owner, which no later run reads."""
        for node in self.nodes.values():
            node.stop(signal.SIGKILL)
        self.nodes, self.graph_ids = {}, []

    def clear(self) -> None:
        for graph in self.graph_ids if "alone" not in self.nodes else []:
            until(f"{graph} deleted", lambda g=graph: self.delete(g), pause=0.2)
        self.graph_ids = []
        for node in self.nodes.values():
            node.stop()
        self.nodes = {}
        shutil.rmtree(self.work, ignore_errors=True)

    def delete(self, graph: str) -> bool:
        detail = self.detail(graph)
        if detail is None:
            return True
        owner = self.nodes[detail["owner"]]
        return owner.try_req("DELETE", f"/v1/graphs/{graph}")[0] in (200, 204, 404)

    def running(self) -> List[h.Node]:
        return [node for node in self.nodes.values() if node.running()]

    def detail(self, graph: str, on: Optional[h.Node] = None) -> Optional[Dict[str, Any]]:
        """The graph's catalog entry; ``None`` once it is gone."""
        for node in [on] if on else self.running():
            status, _, body = node.try_req("GET", f"/v1/cluster/graphs/{graph}")
            if status == 200:
                return body
            if status == 404:
                return None
        raise Failure(f"no node answered the catalog of {graph}")

    def owner(self, graph: str) -> h.Node:
        if "alone" in self.nodes:
            return self.nodes["alone"]
        detail = self.detail(graph)
        if detail is None:
            raise Failure(f"{graph} is not in the catalog")
        return self.nodes[detail["owner"]]

    def in_sync(self, graph: str) -> Set[str]:
        """The nodes in sync, as the owner sees them."""
        detail = self.detail(graph, self.owner(graph))
        return set(((detail or {}).get("replication") or {}).get("in_sync") or [])

    def create(self, body: Dict[str, Any]) -> str:
        """A durable graph on the first node."""
        node = next(iter(self.nodes.values()))
        text = json.dumps({"mode": "durable", "engine": "compact-bfs", **body}).encode()
        status, _, reply = node.req("POST", "/v1/graphs", text)
        if status != 201:
            raise Failure(f"create on {node.name}: {status} {reply}")
        self.graph_ids.append(reply["id"])
        return reply["id"]

    def graph_edges(self, n: int) -> List[Tuple[int, int]]:
        if n not in self.edges:
            self.edges = {n: n1.sparse_graph(n, GRAPH_SEED)}
        return self.edges[n]

    def loaded(self, n: int) -> str:
        """A durable graph of ``n`` vertices and the seeded edges, without replicas."""
        graph = self.create({})
        load_graph(self.owner(graph), graph, n, self.graph_edges(n))
        return graph

    def replicate(self, graph: str, config: str, wait: bool = True) -> Dict[str, int]:
        """Turns replication on; returns the times of the request, of its answer and, with
        ``wait``, of the moment every replica was seen in sync."""
        setting = CONFIGS[config]
        times = {"t_request_ns": time.time_ns()}
        if setting is None:
            return times
        owner = self.owner(graph)
        body = json.dumps({"replication": setting}).encode()
        status, _, reply = owner.req("PATCH", f"/v1/graphs/{graph}", body)
        if status != 200:
            raise Failure(f"replicate {graph}: {status} {reply}")
        times["t_answer_ns"] = time.time_ns()
        if wait:
            times["t_in_sync_ns"] = self.wait_in_sync(graph, config)
        return times

    def wait_in_sync(self, graph: str, config: str, timeout: float = 300.0) -> int:
        setting = CONFIGS[config]
        members = 1 + (setting["replicas"] if setting else 0)
        if setting:
            until(f"{members} copies in sync", lambda: len(self.in_sync(graph)) == members,
                  timeout)
        return time.time_ns()

    def promote(self, graph: str, to: h.Node, lossy: bool) -> Dict[str, Any]:
        """Assigns and asks for the promotion of the replica on ``to``. The operator's command
        is refused until the lost owner's lease has ended, so it is repeated until then."""
        consent = ["--accept-data-loss"] if lossy else []
        refused = 0
        while True:
            exit_status, _, error = self.op.run("assign-promotion", graph, to.name, *consent,
                                                "--yes", expect=None)
            if exit_status == 0:
                break
            refused += 1
            if refused > 200:
                raise Failure(f"assign-promotion: {error[-400:]}")
            time.sleep(0.1)
        detail = self.detail(graph, to)
        body = json.dumps({"node": to.name, "expected_epoch": detail["epoch"],
                           "accept_data_loss": lossy}).encode()
        t_request = time.time_ns()
        status, _, reply = to.req("POST", f"/v1/cluster/graphs/{graph}/promote", body)
        if status != 200:
            raise Failure(f"promote on {to.name}: {status} {reply}")
        return {"t_request_ns": t_request, "t_answer_ns": time.time_ns(), "answer": reply,
                "assign_refused": refused}


def load_graph(node: h.Node, graph: str, n: int, edges: Sequence[Tuple[int, int]]) -> None:
    answer = imp.upload(node.port, f"/v1/graphs/{graph}/import", imp.body_lines(n, edges),
                        timeout=600.0)
    if answer["status"] not in (200, 201):
        raise Failure(f"import: {answer['status']} {answer['body']} {answer['send_error']}")


def batches(node: h.Node, graph: str, operations: Sequence[Dict[str, Any]]) -> List[Any]:
    """Runs ``operations`` in batches; returns their results. For set-up and checks only."""
    out = []
    for start in range(0, len(operations), BATCH):
        part = operations[start:start + BATCH]
        body = json.dumps({"operations": part}).encode()

        def send() -> Any:
            status, _, reply = node.try_req("POST", f"/v1/graphs/{graph}/batch", body)
            if status == 200:
                return reply["results"]
            if status not in (0, 421, 503):
                raise Failure(f"batch: {status} {reply}")
            return None
        out.extend(until("a batch is answered", send, 60))
    return out


def add_vertices(node: h.Node, graph: str, base: int, pairs: Sequence[int]) -> None:
    """The vertices of the writes of :class:`Writers`."""
    batches(node, graph, [{"op": "add_node", "node": str(base + 2 * pair + end)}
                          for pair in pairs for end in (0, 1)])


def present(node: h.Node, graph: str, base: int, pairs: Sequence[int]) -> Set[int]:
    """The writes of :class:`Writers` among ``pairs`` that the graph has."""
    results = batches(node, graph, [
        {"op": "connected", "source": str(base + 2 * pair), "target": str(base + 2 * pair + 1)}
        for pair in pairs])
    return {pair for pair, result in zip(pairs, results) if result["connected"]}


def undo(node: h.Node, graph: str, acks: Path) -> Dict[str, int]:
    """Cuts every edge that a load left, from its log of acknowledged writes, so the next load
    starts from the same graph. Every cut must change the graph: an acknowledged link that is
    not there is a failed check, not a failed run."""
    left: Dict[Tuple[int, int], None] = {}
    writes = unknown = 0
    with acks.open() as lines:
        for line in lines:
            ack = json.loads(line)
            if ack["status"] != "acked":
                unknown += 1
                continue
            writes += 1
            for kind, a, b in ack["ops"]:
                if kind == "l":
                    left[(a, b)] = None
                else:
                    left.pop((a, b), None)
    results = batches(node, graph, [{"op": "cut", "source": str(a), "target": str(b)}
                                    for a, b in left])
    missing = sum(1 for result in results if not result["changed"])
    return {"acked": writes, "unknown": unknown, "left": len(left), "missing": missing}


def shuffled(items: Sequence[Any], seed: int) -> List[Any]:
    out = list(items)
    random.Random(seed).shuffle(out)
    return out
