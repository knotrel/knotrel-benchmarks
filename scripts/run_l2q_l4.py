#!/usr/bin/env python3
"""Block L4 of the v1.8.0 layout-2 qualification: three nodes under load, with faults.

    run_l2q_l4.py --server-bin BIN --cluster-probe-bin BIN --knotrel-dir DIR --out DIR
        --etcd v3.6.5|v3.5.21 --scenario F1..F9 --seed S [--profile full|smoke]
        [--base-port 25940] [--g5-amendment A1|none]
    run_l2q_l4.py --print-plan --scenario F3 --seed S

Plan: ``results/v1.8.0-layout2-qualification/PLAN.md``, section 4, L4; gates G1 to G7 in
``l2q_oracle.py``. One invocation is one observation: one scenario, one seed, one etcd
version, on a fresh cluster. Outputs in ``--out``: ``COMMANDS.txt``, ``SEEDS.txt``,
``record.json`` (provenance, timeline, fault times), ``faults.json`` (the seeded schedule),
``load-*/`` (cluster-probe ack and request logs and summary), ``polls.jsonl``,
``hints.jsonl``, ``health.jsonl``, ``verification.json`` (each graph's state on its owner),
``gates.json`` (every verdict), ``logs/`` (nodes and etcd), ``SHA256SUMS``. Exit 0 when every
gate passes, 3 on a gate FAIL, 4 when a gate is INCONCLUSIVE, 1 on an infrastructure failure
(the observation is repeated once, plan section 6), 2 on a wrong command line, 5 on a driver
error (an exception in this script, repeated like 1 but recorded apart).

**Setup** (plan L4): etcd of the version under test (``l2q_cluster.Etcd``), authentication
on, ``cluster init``, ``generate-key`` and ``provision`` for ``n1``..``n4`` (``n5`` as well
in F9, the second adoption candidate), ``n1``..``n3`` started on layout 2 and ready on
``/ready/cluster``. 30 durable ``compact-bfs`` graphs created through ``n1``, ``n2``,
``n3`` in turn and built with the v1.2.0 ``sparse`` topology of n nodes (seed 5 000 001)
through their owner, as ``run_v150q_cluster`` C4 does. Load: ``cluster-probe load``, 8
mixed clients, 90 % reads, write batches of 64 toggles, ``connected`` batches of 8, random
graphs, random start node, following hints, with the seed of the observation.

**Timeline**: warm-up, the fault schedule (``fault_plan``), healing, then the load stops,
G6 is checked, and every graph is verified on its owner. The poller (``l2q_cluster.Poller``)
runs from the end of the build to the end of verification.

**Third-party reproduction**: an observation is fully described by the candidate commit, the
etcd image digests (``etcd/images.json``), this repository's commit, the scenario and the
seed; ``COMMANDS.txt`` lists every command with its variables.
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import shutil
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
import l2q_cluster as h  # noqa: E402
import l2q_oracle as o  # noqa: E402
from cli_paths import confined, confined_directory, confined_executable  # noqa: E402

SCENARIOS = ("F1", "F2", "F3", "F4", "F5", "F6", "F7", "F8", "F9")
GRAPH_SEED = 5_000_001
NODES = ("n1", "n2", "n3")
PROFILES = {
    "full": {"graphs": 30, "n": 10_000, "warmup_s": 30.0, "heal_s": 60.0, "clients": 8},
    "smoke": {"graphs": 6, "n": 1_000, "warmup_s": 5.0, "heal_s": 10.0, "clients": 4},
}
EXIT = {"PASS": 0, "FAIL": 3, "INCONCLUSIVE": 4}
#: Exit status of a driver error (an exception that is neither a verdict nor an infrastructure
#: failure): the observation is invalid and repeated once, like an infrastructure failure, but
#: the two are told apart in ``status.json``.
EXIT_DRIVER_ERROR = 5
#: How long a killed owner's claims stay live: the lease TTL times (1 + rho), the exclusion
#: wait of ADR 0045, plus one second.
LEASE_WAIT_S = 11.1
#: How long a catalog read may lag a change the driver just made (owner, claim).
CATALOG_SETTLE_S = 10.0
MIN_FREE_GB = 15


# --- Fault schedules (pure) -----------------------------------------------------------------

def fault_plan(scenario: str, seed: int, nodes: Sequence[str] = NODES) -> List[Dict[str, Any]]:
    """The seeded schedule of one scenario: steps ``{"at_s", "action", ...}`` relative to the
    end of the warm-up, in time order. The seed picks only targets and jitter; the shape of
    each scenario is the plan's. Deterministic for a given (scenario, seed)."""
    rng = random.Random(f"l2q-l4-{scenario}-{seed}")
    jitter = round(rng.uniform(0.0, 5.0), 3)
    if scenario == "F1":
        return [{"at_s": jitter + 10 * i, "action": "leader-move"} for i in range(5)]
    if scenario == "F2":
        return [{"at_s": jitter, "action": "leader-kill"}]
    if scenario == "F3":
        order = rng.sample([1, 2, 3], 3)
        steps = []
        for i, member in enumerate(order):
            steps.append({"at_s": jitter + 30 * i, "action": "partition", "member": member,
                          "state": "on"})
            steps.append({"at_s": jitter + 30 * i + 20, "action": "partition", "member": member,
                          "state": "off"})
        return steps
    if scenario == "F4":
        return [{"at_s": jitter, "action": "pause-leader", "seconds": 6.0}]
    if scenario == "F5":
        return [{"at_s": jitter, "action": "kill-node", "node": rng.choice(list(nodes)),
                 "restart_after_s": 5.0}]
    if scenario == "F6":
        return [{"at_s": jitter, "action": "pause-node", "node": rng.choice(list(nodes)),
                 "seconds": 15.0}]
    if scenario == "F7":
        drained = rng.choice(list(nodes))
        member = rng.choice([1, 2, 3])
        return [{"at_s": jitter, "action": "move", "graph_index": rng.randrange(1 << 30),
                 "avoid": drained},
                {"at_s": jitter + 1, "action": "drain", "node": drained},
                {"at_s": jitter + 2, "action": "leader-move"},
                {"at_s": jitter + 12, "action": "leader-move"},
                {"at_s": jitter + 14, "action": "partition", "member": member, "state": "on"},
                {"at_s": jitter + 34, "action": "partition", "member": member, "state": "off"},
                {"at_s": jitter + 40, "action": "wait-drain", "node": drained},
                {"at_s": jitter + 40, "action": "end-drain", "node": drained}]
    if scenario == "F8":
        return [{"at_s": jitter, "action": "exclude-and-adopt", "pick": rng.randrange(1 << 30),
                 "target": "n4"}]
    if scenario == "F9":
        return [{"at_s": jitter, "action": "adoption-race", "pick": rng.randrange(1 << 30),
                 "candidates": ["n4", "n5"]}]
    raise ValueError(f"unknown scenario {scenario!r}")


# --- Load -----------------------------------------------------------------------------------

class Load:
    """One segment of ``cluster-probe load``, stopped with its stop file."""

    def __init__(self, ev: h.Evidence, probe: Path, tag: str, nodes: Sequence[h.Node],
                 graphs: Sequence[str], n: int, seed: int, clients: int) -> None:
        self.dir = ev.root / f"load-{tag}"
        self.dir.mkdir(parents=True, exist_ok=True)
        self.ack, self.requests = self.dir / "ack.jsonl", self.dir / "requests.csv"
        self.stop_file = self.dir / "stop"
        self.names = [node.name for node in nodes]
        argv = [str(probe), "load", "--nodes", ",".join(node.url for node in nodes),
                "--graphs", ",".join(graphs), "--n", str(n), "--seed", str(seed),
                "--duration-s", "3600", "--ack-log", str(self.ack),
                "--request-log", str(self.requests), "--stop-file", str(self.stop_file),
                "--mixed", str(clients), "--read-pct", "90", "--batch", "64",
                "--read-batch", "8", "--graph-seed", str(GRAPH_SEED), "--start", "random"]
        ev.command(argv, note=f"load segment {tag}")
        self.stderr = (self.dir / "stderr.txt").open("w")
        self.proc = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=self.stderr, text=True)

    def finish(self, timeout: float = 120.0) -> Dict[str, Any]:
        self.stop_file.touch()
        try:
            out, _ = self.proc.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            raise h.InfrastructureFailure("cluster-probe load did not stop")
        finally:
            self.stderr.close()
        (self.dir / "summary.json").write_text(out)
        if self.proc.returncode != 0:
            raise h.InfrastructureFailure(f"cluster-probe load exit {self.proc.returncode}")
        line = next((l for l in reversed(out.splitlines()) if l.strip().startswith("{")), None)
        if line is None:
            raise h.InfrastructureFailure("cluster-probe printed no summary")
        return json.loads(line)

    def acks(self) -> List[Dict[str, Any]]:
        """The acknowledgments, with ``node`` rewritten from this segment's index to a name."""
        out = []
        for ack in h.read_jsonl(self.ack):
            if ack.get("node") is not None:
                ack["node_name"] = self.names[ack["node"]]
            out.append(ack)
        return out


def transport_calls(path: Path, names: Sequence[str]) -> List[Dict[str, Any]]:
    """The calls of one segment's request log that ended without an HTTP answer, with the
    node of their last attempt by name (``target`` column; None when the probe recorded no
    attempt)."""
    if not path.exists():
        return []
    out = []
    with path.open() as handle:
        for row in csv.DictReader(handle):
            if o.answer_class(row["class"]) != "transport":
                continue
            target = int(row.get("target") or -1)
            start = int(row["t_start_ns"])
            out.append({"class": row["class"], "kind": row["kind"], "t_start_ns": start,
                        "t_end_ns": start + int(row["lat_ns"]),
                        "node": names[target] if 0 <= target < len(names) else None})
    return out


def fault_windows(faults: Sequence[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Amendment A1's windows, from recorded events: the node a fault took away and the
    interval during which a call to it may end without an HTTP answer.

    * ``kill-node`` (F5): from the SIGKILL to the restarted node's first ``/health`` 200.
    * ``pause-node`` (F6): from SIGSTOP to SIGCONT.
    * ``exclude-and-adopt`` (F8): from the start of ``cluster exclude`` to the end of the load
      segment that still sent to the node (later segments leave it out).
    * ``adoption-race`` (F9): from the SIGKILL to the end of that load segment.
    """
    out = []
    for f in faults:
        a = f["action"]
        if a == "kill-node":
            end = f.get("t_back_ns")
            out.append({"fault": a, "node": f["node"], "start_ns": f["t_kill_ns"],
                        "end_ns": end if end is not None else f["t_end_ns"]})
        elif a == "pause-node":
            out.append({"fault": a, "node": f["node"], "start_ns": f["t_pause_ns"],
                        "end_ns": f["t_resume_ns"]})
        elif a == "exclude-and-adopt":
            out.append({"fault": a, "node": f["node"], "start_ns": f["t_exclude_start_ns"],
                        "end_ns": f["t_segment_end_ns"]})
        elif a == "adoption-race":
            out.append({"fault": a, "node": f["node"], "start_ns": f["t_kill_ns"],
                        "end_ns": f["t_segment_end_ns"]})
    return out


def merge_counts(tables: Sequence[Dict[str, Any]]) -> Dict[str, int]:
    out: Dict[str, int] = {}
    for table in tables:
        for label, value in table.items():
            out[label] = out.get(label, 0) + (value["count"] if isinstance(value, dict)
                                              else int(value))
    return out


# --- One observation ------------------------------------------------------------------------

class Observation:
    def __init__(self, args: argparse.Namespace) -> None:
        self.args = args
        self.p = PROFILES[args.profile]
        self.ev = h.Evidence(args.out)
        self.names = list(NODES) + ["n4"] + (["n5"] if args.scenario == "F9" else [])
        self.timeline: Dict[str, int] = {}
        self.faults: List[Dict[str, Any]] = []
        self.loads: List[Load] = []
        self.summaries: List[Dict[str, Any]] = []
        self.nodes: Dict[str, h.Node] = {}
        self.models: Dict[str, Any] = {}
        self.extra: Dict[str, Any] = {}
        run_id = f"knotrel-l2q-{args.scenario.lower()}-{args.seed}"
        self.etcd = h.Etcd(self.ev, args.knotrel_dir, args.etcd, args.base_port, run_id)

    def mark(self, what: str) -> int:
        self.timeline[what] = time.time_ns()
        return self.timeline[what]

    # Setup.
    def setup(self) -> None:
        import run_v130q_snapshot as n1
        import run_v140q_storage as st
        self.st = st
        vars_ = self.etcd.start()
        root = self.etcd.enable_auth()
        self.op = h.Operator(self.ev, self.args.server_bin, self.etcd, root)
        self.op.run("init")
        for name in self.names:
            key, public = self.op.key(name)
            password, _ = self.op.provision(name, public)
            self.nodes[name] = h.Node(self.ev, self.args.server_bin, name,
                                      self.ev.root / "work" / f"data-{name}", vars_,
                                      h.layout2_env(password, key))
        for name in NODES:
            self.nodes[name].spawn()
        for name in NODES:
            self.nodes[name].wait("/ready/cluster", 200)
        self.mark("nodes_ready")
        n = self.p["n"]
        self.edges = n1.sparse_graph(n, GRAPH_SEED)
        self.graphs = []
        body = json.dumps({"mode": "durable", "engine": "compact-bfs"}).encode()
        for i in range(self.p["graphs"]):
            via = self.nodes[NODES[i % 3]]
            status, _, reply = via.req("POST", "/v1/graphs", body)
            if status != 201:
                raise h.InfrastructureFailure(f"create via {via.name}: {status} {reply}")
            self.graphs.append(reply["id"])
        for gid in self.graphs:
            owner = self.owner(gid)
            self.models[gid] = st.build_graph(self.nodes[owner], gid, n, self.edges, f"L4 {gid}")
        self.mark("built")

    def detail(self, gid: str) -> Dict[str, Any]:
        """The graph's catalog entry, from the first running node that is not excluded."""
        for name in self.names:
            node = self.nodes[name]
            if node.running() and name != self.extra.get("excluded") \
                    and not getattr(node, "paused", False):
                status, _, body = node.try_req("GET", f"/v1/cluster/graphs/{gid}")
                if status == 200:
                    return body
        raise h.InfrastructureFailure(f"no node answered the catalog of {gid}")

    def owner(self, gid: str) -> str:
        return self.detail(gid)["owner"]

    def settled(self, gid: str, done: Callable[[Dict[str, Any]], bool]) -> Dict[str, Any]:
        """The catalog entry once ``done`` holds, or the last one read after
        ``CATALOG_SETTLE_S`` (the gate then judges what it shows)."""
        deadline = time.monotonic() + CATALOG_SETTLE_S
        while True:
            d = self.detail(gid)
            if done(d) or time.monotonic() > deadline:
                return d
            time.sleep(0.1)

    def running(self, exclude: Sequence[str] = ()) -> List[h.Node]:
        return [self.nodes[n] for n in self.names if self.nodes[n].running() and n not in exclude]

    def start_load(self, tag: str, nodes: Sequence[h.Node]) -> None:
        seed = self.args.seed * 100 + len(self.loads)
        self.ev.seed(f"load-{tag}", seed)
        self.loads.append(Load(self.ev, self.args.cluster_probe_bin, tag, nodes, self.graphs,
                               self.p["n"], seed, self.p["clients"]))

    def stop_load(self) -> None:
        if self.loads and self.loads[-1].proc.poll() is None:
            self.summaries.append(self.loads[-1].finish())

    # Faults.
    def step(self, s: Dict[str, Any]) -> None:
        action = s["action"]
        record = {**s, "t_start_ns": time.time_ns()}
        if action == "leader-move":
            record["out"] = self.etcd.hook("leader-move.sh")
        elif action == "leader-kill":
            record["out"] = self.etcd.hook("leader-kill.sh")
        elif action == "partition":
            record["out"] = self.etcd.hook("partition.sh", str(s["member"]), s["state"])
        elif action == "pause-leader":
            record["member"] = self.etcd.pause_leader(s["seconds"])
        elif action == "kill-node":
            node = self.nodes[s["node"]]
            record["t_kill_ns"] = node.send(signal.SIGKILL)
            node.stop(signal.SIGKILL)
            time.sleep(s["restart_after_s"])
            node.spawn()
            record["t_restart_ns"] = node.t_spawn_ns
            record["t_back_ns"] = node.wait("/health", 200)
        elif action == "pause-node":
            node = self.nodes[s["node"]]
            record["epoch_before"] = {g: int(self.detail(g)["epoch"]) for g in self.graphs}
            record["t_pause_ns"] = node.send(signal.SIGSTOP)
            time.sleep(s["seconds"])
            record["t_resume_ns"] = node.send(signal.SIGCONT)
        elif action == "move":
            gid = self.graphs[s["graph_index"] % len(self.graphs)]
            source = self.owner(gid)
            destination = next(n for n in NODES if n not in (source, s["avoid"]))
            # Layout 2: only the owner accepts a move of its graph (421 wrong_node elsewhere).
            body = json.dumps({"destination": destination}).encode()
            status, _, reply = self.nodes[source].try_req("POST",
                                                          f"/v1/cluster/graphs/{gid}/move", body)
            record.update({"graph": gid, "source": source, "destination": destination,
                           "status": status, "reply": reply})
        elif action == "drain":
            # Layout 2: only the node itself accepts its drain.
            status, _, reply = self.nodes[s["node"]].try_req(
                "POST", f"/v1/cluster/nodes/{s['node']}/drain")
            record.update({"status": status, "reply": reply})
        elif action == "wait-drain":
            deadline = time.monotonic() + 300
            while time.monotonic() < deadline and any(self.owner(g) == s["node"]
                                                      for g in self.graphs):
                time.sleep(0.5)
            record["drained"] = not any(self.owner(g) == s["node"] for g in self.graphs)
        elif action == "end-drain":
            status, _, _ = self.nodes[s["node"]].try_req(
                "DELETE", f"/v1/cluster/nodes/{s['node']}/drain")
            record["status"] = status
        elif action == "exclude-and-adopt":
            self.exclude_and_adopt(s, record)
        elif action == "adoption-race":
            self.adoption_race(s, record)
        else:
            raise ValueError(action)
        record["t_end_ns"] = time.time_ns()
        self.faults.append(record)

    def pick_owner(self, pick: int) -> Tuple[str, List[str]]:
        owners = {g: self.owner(g) for g in self.graphs}
        counts = {n: sum(1 for o in owners.values() if o == n) for n in NODES}
        candidates = sorted((n for n in NODES if counts[n]), key=lambda n: (abs(counts[n] - 10), n))
        best = [n for n in candidates if abs(counts[n] - 10) == abs(counts[candidates[0]] - 10)]
        victim = best[pick % len(best)]
        return victim, [g for g, o in owners.items() if o == victim]

    def adopt_all(self, graphs: Sequence[str], target: str, lost: str,
                  record: Dict[str, Any]) -> None:
        for gid in graphs:
            code, lines, err = self.op.run("assign-adoption", gid, target, "--yes", expect=None)
            status, _, reply = self.nodes[target].try_req("POST",
                                                          f"/v1/cluster/graphs/{gid}/adopt")
            record.setdefault("adoptions", []).append(
                {"graph": gid, "exit": code, "lines": lines, "stderr": err[-500:],
                 "adopt_status": status,
                 "adopt_code": reply.get("code") if isinstance(reply, dict) else None,
                 "t_ns": time.time_ns()})

    def exclude_and_adopt(self, s: Dict[str, Any], record: Dict[str, Any]) -> None:
        victim, graphs = self.pick_owner(s["pick"])
        record.update({"node": victim, "graphs": graphs,
                       "epoch_before": {g: self.detail(g)["epoch"] for g in graphs}})
        record["t_exclude_start_ns"] = time.time_ns()
        code, lines, err = self.op.run("exclude", victim, "--yes", expect=None)
        run = self.op.runs[-1]
        record["operator"] = {"exit": code, "lines": lines, "stderr": err[-500:],
                              "t_end_ns": run["t_end_ns"]}
        self.extra["excluded"] = victim
        node = self.nodes[victim]
        ready_deadline = time.monotonic() + 15
        while time.monotonic() < ready_deadline and node.try_req("GET", "/ready")[0] != 503:
            time.sleep(0.1)
        record["t_first_ready_503_ns"] = time.time_ns() if time.monotonic() < ready_deadline \
            else None
        record["ready_reasons"] = h.ready_cluster(node)[1]
        record["excluded_metric"] = h.metrics(node).get("knotrel_cluster_excluded")
        # The excluded node is stopped before its data is copied, so the copy is consistent;
        # G4 covers its answers from the exclusion until this point.
        record["t_victim_stopped_ns"] = node.send(signal.SIGKILL)
        node.stop(signal.SIGKILL)
        target = self.nodes[s["target"]]
        self.ev.command(["cp", "-R", str(node.data), str(target.data)], note="F8 copy")
        shutil.rmtree(target.data, ignore_errors=True)
        shutil.copytree(node.data, target.data, ignore=shutil.ignore_patterns("*.lock", "LOCK"))
        target.spawn().wait("/health", 200)
        self.stop_load()
        record["t_segment_end_ns"] = time.time_ns()
        self.adopt_all(graphs, s["target"], victim, record)
        self.start_load("after-adoption", self.running(exclude=[victim]))

    def adoption_race(self, s: Dict[str, Any], record: Dict[str, Any]) -> None:
        victim, graphs = self.pick_owner(s["pick"])
        raced = graphs[s["pick"] % len(graphs)]
        record.update({"node": victim, "graph": raced, "graphs": graphs,
                       "epoch_before": self.detail(raced)["epoch"]})
        node = self.nodes[victim]
        record["t_kill_ns"] = node.send(signal.SIGKILL)
        node.stop(signal.SIGKILL)
        self.extra["excluded"] = victim
        for name in s["candidates"]:
            target = self.nodes[name]
            shutil.rmtree(target.data, ignore_errors=True)
            shutil.copytree(node.data, target.data, ignore=shutil.ignore_patterns("*.lock", "LOCK"))
            target.spawn().wait("/health", 200)
        self.stop_load()
        record["t_segment_end_ns"] = time.time_ns()
        # The lost owner's lease must have expired before an adoption can be assigned.
        time.sleep(max(0.0, LEASE_WAIT_S - (time.time_ns() - record["t_kill_ns"]) / 1e9))
        record["t_race_ns"] = time.time_ns()
        procs = [(name, self.op.popen("assign-adoption", raced, name, "--yes"))
                 for name in s["candidates"]]
        runs = []
        for name, proc in procs:
            out, err = proc.communicate(timeout=600)
            runs.append({"candidate": name, "exit": proc.returncode, "lines": h.parse_lines(out),
                         "stderr": err[-500:]})
        # Both candidates adopt at the same time: exactly one may hold the assignment.
        adopts: Dict[str, Dict[str, Any]] = {}

        def adopt(name: str) -> None:
            status, _, reply = self.nodes[name].try_req("POST",
                                                        f"/v1/cluster/graphs/{raced}/adopt")
            adopts[name] = {"status": status, "t_ns": time.time_ns(),
                            "code": reply.get("code") if isinstance(reply, dict) else None}

        threads = [threading.Thread(target=adopt, args=(n,)) for n in s["candidates"]]
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=120)
        won = [n for n, a in adopts.items() if a["status"] == 200]
        detail = self.settled(raced, lambda d: len(won) == 1 and d.get("owner") == won[0]
                              and (d.get("claim") or {}).get("node") == won[0])
        record.update({"runs": runs, "adopts": adopts, "owner_after": detail.get("owner"),
                       "claim_after": (detail.get("claim") or {}).get("node"),
                       "epoch_after": detail.get("epoch")})
        winner = won[0] if len(won) == 1 else s["candidates"][0]
        self.adopt_all([g for g in graphs if g != raced], winner, victim, record)
        self.start_load("after-adoption", self.running(exclude=[victim]))

    # Run.
    def run(self) -> str:
        if h.free_gb(self.ev.root) < MIN_FREE_GB:
            raise h.InfrastructureFailure(f"less than {MIN_FREE_GB} GB free")
        self.ev.seed(f"scenario {self.args.scenario}", self.args.seed)
        plan = fault_plan(self.args.scenario, self.args.seed)
        self.ev.json("faults.json", plan)
        self.setup()
        poller = h.Poller([self.nodes[n] for n in self.names], self.graphs, self.ev.root)
        poller.start()
        try:
            self.start_load("main", self.running())
            time.sleep(self.p["warmup_s"])
            t0 = self.mark("faults_start")
            for s in plan:
                wait = t0 + int(s["at_s"] * 1e9) - time.time_ns()
                if wait > 0:
                    time.sleep(wait / 1e9)
                self.step(s)
            self.mark("healed")
            progress: Dict[str, Any] = {"t_healed_ns": self.timeline["healed"]}

            def watch() -> None:
                try:
                    progress.update(self.progress())
                except Exception as failure:  # G6 is then INCONCLUSIVE, with the reason
                    progress["error"] = f"{type(failure).__name__}: {failure}"

            watcher = threading.Thread(target=watch, daemon=True)
            watcher.start()
            time.sleep(self.p["heal_s"])
            watcher.join(timeout=60)
            self.stop_load()
            self.mark("load_stopped")
            verification = self.verify()
        finally:
            poller.stop()
        return self.judge(progress, verification)

    def progress(self, bound_s: float = 31.0) -> Dict[str, Any]:
        """G6 data, sampled from the end of healing for ``bound_s`` while the load still runs:
        the first 200 of an owner-only read of each graph on the owner the catalog names, and
        the first ``/ready/cluster`` 200 of each running node not excluded (None if not seen)."""
        healed = self.timeline["healed"]
        reads: Dict[str, Optional[int]] = {g: None for g in self.graphs}
        ready: Dict[str, Optional[int]] = {n.name: None for n in self.running(
            exclude=[self.extra.get("excluded", "")])}
        deadline = time.monotonic() + bound_s
        while time.monotonic() < deadline and (None in reads.values() or None in ready.values()):
            for g in [g for g, t in reads.items() if t is None]:
                try:
                    owner = self.nodes[self.owner(g)]
                except (h.InfrastructureFailure, KeyError, TypeError):
                    continue
                if owner.try_req("GET", f"/v1/graphs/{g}/stats")[0] == 200:
                    reads[g] = time.time_ns()
            for name in [n for n, t in ready.items() if t is None]:
                if h.ready_cluster(self.nodes[name])[0] == 200:
                    ready[name] = time.time_ns()
            time.sleep(0.1)
        return {"t_healed_ns": healed, "reads": reads, "ready": ready}

    def verify(self) -> Dict[str, Any]:
        out = {}
        for gid in self.graphs:
            owner = self.owner(gid)
            status, stats = 0, {}
            if owner in self.nodes:
                status, _, stats = self.nodes[owner].try_req("GET", f"/v1/graphs/{gid}/stats")
            out[gid] = {"owner": owner, "status": status,
                        "state_version": int(stats["state_version"]) if status == 200 else None,
                        "node_count": stats.get("node_count") if status == 200 else None,
                        "edge_count": stats.get("edge_count") if status == 200 else None}
        self.ev.json("verification.json", out)
        return out

    def matcher(self, gid: str, owner: str) -> Callable[[Any], bool]:
        def matches(model: Any) -> bool:
            try:
                self.st.gate(self.nodes[owner], gid, model, f"L4 {gid}")
                return True
            except Exception as failure:  # the frozen module's GateFailure
                if type(failure).__name__ != "GateFailure":
                    raise
                return False
        return matches

    def judge(self, progress: Dict[str, Any], verification: Dict[str, Any]) -> str:
        acks = [a for load in self.loads for a in load.acks()]
        names = self.names
        for a in acks:
            a["node"] = names.index(a["node_name"]) if "node_name" in a else a.get("node")
        verdicts: List[Dict[str, Any]] = []
        events = [e for node in self.nodes.values() if node.log.exists()
                  for e in o.claims_from_log(node.log.read_text(errors="replace"))]
        self.ev.json("claims.json", events)
        rows = o.claim_rows(events)
        g1_by_graph = {}
        for gid in self.graphs:
            mine = [a for a in acks if a["graph"] == gid]
            v = verification[gid]
            if v["state_version"] is None or v["owner"] not in self.nodes:
                g1 = o.verdict("G1", False, {"graph": gid, "reason": "owner did not answer"})
            else:
                g1 = o.g1_graph(gid, self.models[gid], self.models[gid].version, mine,
                                v["state_version"], self.matcher(gid, v["owner"]))
            g1_by_graph[gid] = g1
            verdicts.append(g1)
            verdicts.append(o.g2_graph(gid, mine, rows.get(gid, []), names))
        verdicts.append(o.g3(h.read_jsonl(self.ev.root / "polls.jsonl"),
                             h.read_jsonl(self.ev.root / "hints.jsonl")))
        calls = [c for load in self.loads for c in transport_calls(load.requests, load.names)]
        exchanges = merge_counts([s["all"]["exchanges"] for s in self.summaries])
        finals = merge_counts([s["all"]["final"] for s in self.summaries])
        verdicts.append(o.g5(exchanges, finals, calls, fault_windows(self.faults),
                             amendment=self.args.g5_amendment == "A1"))
        healed = progress["t_healed_ns"]
        if "reads" in progress:
            verdicts.append(o.g6(healed, progress["reads"], progress["ready"]))
        else:
            verdicts.append(o.verdict("G6", None, {"reason": progress.get(
                "error", "progress sampling did not finish")}))
        poller_errors = self.ev.root / "poller-errors.txt"
        if poller_errors.exists():
            verdicts.append(o.verdict("G2", None, {"reason": "the poller lost rounds",
                                                   "file": "poller-errors.txt"}))
        for f in self.faults:
            if f["action"] == "pause-node":
                verdicts.append(o.g4_paused(acks, names.index(f["node"]), f["node"],
                                            f["t_pause_ns"], f["t_resume_ns"], rows))
            if f["action"] == "exclude-and-adopt":
                verdicts.append(o.g4_excluded(acks, names.index(f["node"]), f["node"],
                                              f["operator"], f["ready_reasons"],
                                              f["excluded_metric"]))
                runs = {a["graph"]: a for a in f.get("adoptions", [])}
                adopted = {}
                for g in f["graphs"]:
                    d = self.settled(g, lambda d: d.get("owner") == f["target"])
                    a = runs.get(g, {})
                    adopted[g] = {"exit": a.get("exit"), "adopt_status": a.get("adopt_status"),
                                  "owner": d.get("owner"),
                                  "claim": (d.get("claim") or {}).get("node"),
                                  "epoch": d.get("epoch"), "epoch_before": f["epoch_before"][g]}
                verdicts.append(o.g7_adoption(adopted, f["target"], g1_by_graph))
            if f["action"] == "adoption-race":
                verdicts.append(o.g7_race(f["runs"], f["adopts"], f["owner_after"],
                                          f["claim_after"]))
        not_applied = [{"action": f["action"], "status": f.get("status")} for f in self.faults
                       if (f["action"] in ("move", "drain") and f.get("status") != 202)
                       or (f["action"] == "end-drain" and f.get("status") != 204)
                       or (f["action"] == "wait-drain" and not f.get("drained"))
                       or (f["action"] == "move" and not any(
                           e["event"] == "move_takeover" and e["graph"] == f.get("graph")
                           and e["node"] == f.get("destination") for e in events))]
        if not_applied:
            # The schedule was not applied: the observation tested less than the plan says.
            verdicts.append(o.verdict("faults applied", None, {"not_applied": not_applied}))
        result = o.summary(verdicts)
        self.ev.json("gates.json", {"summary": result, "verdicts": verdicts,
                                    "g5_amendment": self.args.g5_amendment})
        self.ev.json("record.json", {
            "schema": "l2q-l4-record-1", "scenario": self.args.scenario, "seed": self.args.seed,
            "etcd": self.args.etcd, "profile": self.args.profile,
            "preparatory": self.args.profile != "full", "timeline_ns": self.timeline,
            "faults": self.faults, "summaries": self.summaries, "progress": progress,
            "acked": sum(a["status"] == "acked" for a in acks),
            "unknown": sum(a["status"] == "unknown" for a in acks),
            "operator_runs": self.op.runs})
        return result["verdict"]

    def teardown(self) -> None:
        for load in self.loads:
            if load.proc.poll() is None:
                load.proc.kill()
        for node in self.nodes.values():
            node.stop(signal.SIGKILL)
        try:
            self.etcd.logs()
        finally:
            self.etcd.stop()
        shutil.rmtree(self.ev.root / "work", ignore_errors=True)
        self.ev.seal()


def parse(argv: Optional[List[str]]) -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--server-bin", type=lambda v: confined_executable(v, "--server-bin"))
    p.add_argument("--cluster-probe-bin", type=lambda v: confined_executable(v, "--cluster-probe-bin"))
    p.add_argument("--knotrel-dir", type=lambda v: confined_directory(v, "--knotrel-dir"))
    p.add_argument("--out", type=lambda v: confined(v, "--out"))
    p.add_argument("--etcd", choices=sorted(h.ETCD_IMAGES), default="v3.6.5")
    p.add_argument("--scenario", choices=SCENARIOS)
    p.add_argument("--seed", type=int)
    p.add_argument("--profile", choices=sorted(PROFILES), default="full")
    p.add_argument("--base-port", type=int, default=25940)
    p.add_argument("--g5-amendment", choices=("A1", "none"), default="A1",
                   help="A1: the plan as amended on 2026-12-24 (default); none: the plan as "
                        "first approved")
    p.add_argument("--print-plan", action="store_true")
    args = p.parse_args(argv)
    if args.print_plan:
        if args.scenario is None or args.seed is None:
            p.error("--print-plan needs --scenario and --seed")
        return args
    missing = [k for k in ("server_bin", "cluster_probe_bin", "knotrel_dir", "out", "scenario",
                           "seed") if getattr(args, k) is None]
    if missing:
        p.error("required: " + ", ".join("--" + m.replace("_", "-") for m in missing))
    if args.out.exists() and any(args.out.iterdir()):
        p.error("--out must be empty: an observation is never written over another")
    return args


def main(argv: Optional[List[str]] = None) -> int:
    args = parse(argv)
    if args.print_plan:
        print(json.dumps(fault_plan(args.scenario, args.seed), indent=1))
        return 0
    obs = Observation(args)
    try:
        word = obs.run()
    except h.InfrastructureFailure as failure:
        print(f"infrastructure failure: {failure}", file=sys.stderr)
        obs.ev.json("status.json", {"status": "infrastructure failure", "reason": str(failure)})
        return 1
    except Exception as failure:  # a driver error, never a verdict
        print(f"driver error: {type(failure).__name__}: {failure}", file=sys.stderr)
        obs.ev.json("status.json", {"status": "driver error",
                                    "reason": f"{type(failure).__name__}: {failure}"})
        return EXIT_DRIVER_ERROR
    finally:
        obs.teardown()
    print(json.dumps({"scenario": args.scenario, "seed": args.seed, "etcd": args.etcd,
                      "verdict": word}))
    return EXIT[word]


if __name__ == "__main__":
    sys.exit(main())
