#!/usr/bin/env python3
"""Block L4 of the v1.8.0 layout-2 qualification: three nodes under load, with faults.

    run_l2q_l4.py --server-bin BIN --cluster-probe-bin BIN --knotrel-dir DIR --out DIR
        --etcd v3.6.5|v3.5.21 --scenario F1..F10|F11-S|F11-D --seed S [--profile full|smoke]
        [--base-port 25940] [--g5-amendment A1|none]
    run_l2q_l4.py --print-plan --scenario F3 --seed S

Plan: ``results/v1.8.0-layout2-qualification/PLAN.md``, section 4, L4, and amendment A1
(section 11: G5 windows, scenario F10) and A2 (section 12: scenario F11); gates G1 to G8
in ``l2q_oracle.py``. One invocation is one observation: one scenario, one seed, one etcd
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

**F10** (amendment A1.2, bulk import): six more durable graphs, never written and outside the
load, receive the same graph by ``POST /v1/graphs/{graph_id}/import`` (``l2q_import``): a
complete import (first to a non-owner, which answers 421 with the owner), an import while the
graph moves, the owner killed during the upload, during staging and after the swap (each
restarted after 5 s, then the graph read and the import sent again if it is empty), and an
import to an excluded node (``n4``, which owns the sixth graph). A sampler reads their stats on
their owner every 100 ms (``import-samples.jsonl``) for G8, all or nothing; ``imports.json``
records every step.

**F11** (amendment A2, a node lost during a move's cutover): one graph is moved from its
owner (the source) to another node (the destination) while a second load segment writes to
it. An etcd watch on the source's migration record (``move-watch.jsonl``, transfer token
dropped) triggers a SIGKILL as soon as the record enters ``cutover``: of the source in
F11-S, of the destination in F11-D. The kill counts only if it landed in the cutover
(``l2q_oracle.f11_landing``); otherwise the node is restarted and another graph is tried, at
most 3 times. F11-S then starts ``n4`` on the source's data, checks that ``adopt`` is refused
before any assignment, runs ``assign-adoption`` and ``adopt`` on ``n4`` (and for every other
graph of the source, as F8 does), and checks that a second ``adopt`` on the destination is
refused. F11-D runs no operator command and restarts the destination 15 s after the kill.

**Timeline**: warm-up, the fault schedule (``fault_plan``), healing, then the load stops,
G6 is checked, and every graph is verified on its owner. The poller (``l2q_cluster.Poller``)
runs from the end of the build to the end of verification.

**Third-party reproduction**: an observation is fully described by the candidate commit, the
etcd image digests (``etcd/images.json``), this repository's commit, the scenario and the
seed; ``COMMANDS.txt`` lists every command with its variables.
"""

from __future__ import annotations

import argparse
import base64
import csv
import json
import math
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
import l2q_import as imp  # noqa: E402
import l2q_oracle as o  # noqa: E402
from cli_paths import confined, confined_directory, confined_executable  # noqa: E402

SCENARIOS = ("F1", "F2", "F3", "F4", "F5", "F6", "F7", "F8", "F9", "F10", "F11-S", "F11-D")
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
#: F10: imported graphs, one per step (the sixth is created through ``n4`` in its step).
IMPORT_SLOTS = 6
#: F10: how long after a restart the driver waits for the imported graph to be readable.
IMPORT_READ_S = 60.0
#: F11: tries to land a kill in a cutover, each on another graph.
F11_TRIES = 3
#: F11-D: the destination is restarted this long after its kill (above the 12.2 s that the
#: abort and serve limits add up to).
F11D_RESTART_S = 15.0
#: F11: the extra load segment on the moved graph: clients and read share.
F11_EXTRA_CLIENTS, F11_EXTRA_READ_PCT = 2, 20


#: etcd faults before which the run records whether the whole cluster was heard
#: (``Etcd.heard``): a reconnected member can stay unheard by its peers for up to about 25 s.
ETCD_FAULTS = ("leader-move", "leader-kill", "partition", "pause-leader")
#: How long before such a fault the probe starts; it takes at most two 2 s etcdctl calls.
HEARD_PROBE_LEAD_S = 6.0
#: Amendment A4.2 (approved 2026-12-26): a step marked ``wait_heard`` starts only once every
#: member is heard, checked every ``HEARD_WAIT_PERIOD_S``; not heard within
#: ``HEARD_WAIT_LIMIT_S`` is an infrastructure failure. Later steps move by the wait.
HEARD_WAIT_PERIOD_S = 1.0
HEARD_WAIT_LIMIT_S = 60.0
#: F7's cut (A4.2: "checked just before"; how, a clarification of 2026-12-26, not separately
#: approved): it comes 2 s after a leader move, too soon for the probe above, so a step marked
#: ``probe_before`` gets one probe right before it, and that step and every later one move by
#: the time the probe and the in-progress record take (the slip, recorded). Each of the probe's
#: two ``etcdctl`` calls may take at most ``CUT_PROBE_CALL_S``, so the probe adds at most
#: about 4 s. A probe that fails or times out records the cut as not heard, never as heard.
CUT_PROBE_CALL_S = 2.0
#: Amendment A5: F7's cut waits until a graph of the drained node is seen moving in the
#: catalog, read every ``F7_MOVE_SEEN_PERIOD_S``, at most ``F7_MOVE_SEEN_LIMIT_S``; none seen
#: and the cut is made anyway, and ``faults applied`` is INCONCLUSIVE (``o.f7_overlap``).
F7_MOVE_SEEN_PERIOD_S = 0.25
F7_MOVE_SEEN_LIMIT_S = 30.0
#: Scenarios judged by the availability gate of amendment A4.1 (both cut one member).
AVAILABILITY_SCENARIOS = ("F3", "F7")
#: How often the ``/ready`` sampler of those scenarios asks each node.
READY_PERIOD_S = 0.25
#: The availability gate's limit for an excused call (A4.1) is built from two parts, never
#: written as one number: the etcd request timeout of the candidate, which the server always
#: uses and no setting changes (``EtcdConfig::DEFAULT_REQUEST_TIMEOUT`` in
#: ``crates/knotrel-cluster/src/etcd/mod.rs``, 5 s at 0cac122), and a declared allowance,
#: as in A2.2. The qualification runs with these defaults; a run with other values is
#: recorded as non-conforming.
ETCD_REQUEST_TIMEOUT_S = 5.0
AVAILABILITY_ALLOWANCE_S = 1.0
#: The record-only graph reads of F3 and F7 (A4.1): one per node every ``period``, each
#: allowed this long, so a wait of several seconds is measured rather than cut short.
GRAPH_READ_PERIOD_S = 0.25
GRAPH_READ_TIMEOUT_S = 10.0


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
        steps: List[Dict[str, Any]] = []
        for i, member in enumerate(order):
            on: Dict[str, Any] = {"at_s": jitter + 30 * i, "action": "partition",
                                  "member": member, "state": "on"}
            if i:
                on["wait_heard"] = True  # A4.2: the first cut is unchanged
            steps.append(on)
            steps.append({"at_s": jitter + 30 * i + 20, "action": "partition", "member": member,
                          "state": "off"})
        # A4.1: e1 cut off its peers only, first while it leads, then while it follows; each
        # cut is followed by the whole cuts' 10 s before the next step.
        base = jitter + 90
        for j, role in enumerate(("leader", "follower")):
            at = base + 32 * j
            steps.append({"at_s": at, "action": "leader-move" if role == "leader"
                          else "leader-away", "member": 1, "wait_heard": True})
            steps.append({"at_s": at + 2, "action": "partition", "member": 1,
                          "state": "peers", "role": role, "wait_heard": True})
            steps.append({"at_s": at + 22, "action": "partition", "member": 1,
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
        # Amendment A5 (approved 2026-12-26): the first leader move starts as soon as the move
        # is accepted (same time as the move, so right after its 202); the cut starts once a
        # graph of the drained node is seen moving (``during: drain``, ``F7_MOVE_SEEN_*``),
        # with the check of A4.2 just before it, and later steps move by that wait; the second
        # leader move comes 10 s after the reconnection. The seed draws the same targets.
        drained = rng.choice(list(nodes))
        member = rng.choice([1, 2, 3])
        return [{"at_s": jitter, "action": "move", "graph_index": rng.randrange(1 << 30),
                 "avoid": drained},
                {"at_s": jitter, "action": "leader-move", "during": "move"},
                {"at_s": jitter + 1, "action": "drain", "node": drained},
                {"at_s": jitter + 1, "action": "partition", "member": member, "state": "on",
                 "probe_before": True, "during": "drain"},
                {"at_s": jitter + 21, "action": "partition", "member": member, "state": "off"},
                {"at_s": jitter + 31, "action": "leader-move"},
                {"at_s": jitter + 37, "action": "wait-drain", "node": drained},
                {"at_s": jitter + 37, "action": "end-drain", "node": drained}]
    if scenario == "F8":
        return [{"at_s": jitter, "action": "exclude-and-adopt", "pick": rng.randrange(1 << 30),
                 "target": "n4"}]
    if scenario == "F9":
        return [{"at_s": jitter, "action": "adoption-race", "pick": rng.randrange(1 << 30),
                 "candidates": ["n4", "n5"]}]
    if scenario in ("F11-S", "F11-D"):
        return [{"at_s": jitter, "action": "cutover-kill", "case": scenario[-1],
                 "picks": [rng.randrange(1 << 30) for _ in range(F11_TRIES)]}]
    if scenario == "F10":
        return [{"at_s": jitter, "action": "import", "slot": 0},
                {"at_s": jitter + 10, "action": "import-moving", "slot": 1},
                {"at_s": jitter + 25, "action": "import-kill", "slot": 2, "phase": "upload",
                 "fraction": round(rng.uniform(0.2, 0.8), 3)},
                {"at_s": jitter + 55, "action": "import-kill", "slot": 3, "phase": "staging"},
                {"at_s": jitter + 85, "action": "import-kill", "slot": 4, "phase": "after-swap"},
                {"at_s": jitter + 115, "action": "import-excluded", "slot": 5}]
    raise ValueError(f"unknown scenario {scenario!r}")


# --- Load -----------------------------------------------------------------------------------

class Load:
    """One segment of ``cluster-probe load``, stopped with its stop file."""

    def __init__(self, ev: h.Evidence, probe: Path, tag: str, nodes: Sequence[h.Node],
                 graphs: Sequence[str], n: int, seed: int, clients: int,
                 read_pct: int = 90, extra: bool = False) -> None:
        self.extra = extra
        self.dir = ev.root / f"load-{tag}"
        self.dir.mkdir(parents=True, exist_ok=True)
        self.ack, self.requests = self.dir / "ack.jsonl", self.dir / "requests.csv"
        self.stop_file = self.dir / "stop"
        self.names = [node.name for node in nodes]
        self.graphs = list(graphs)
        argv = [str(probe), "load", "--nodes", ",".join(node.url for node in nodes),
                "--graphs", ",".join(graphs), "--n", str(n), "--seed", str(seed),
                "--duration-s", "3600", "--ack-log", str(self.ack),
                "--request-log", str(self.requests), "--stop-file", str(self.stop_file),
                "--mixed", str(clients), "--read-pct", str(read_pct), "--batch", "64",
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


def transport_calls(path: Path, names: Sequence[str],
                    graphs: Sequence[str] = ()) -> List[Dict[str, Any]]:
    """The calls of one segment's request log that ended without an HTTP answer, with the
    node of their last attempt by name (``target`` column; None when the probe recorded no
    attempt) and their graph by identifier (the log's index in the segment's ``--graphs``;
    None when ``graphs`` is not given)."""
    if not path.exists():
        return []
    out = []
    with path.open() as handle:
        for row in csv.DictReader(handle):
            if o.answer_class(row["class"]) != "transport":
                continue
            target = int(row.get("target") or -1)
            index = int(row.get("graph") or -1)
            start = int(row["t_start_ns"])
            out.append({"class": row["class"], "kind": row["kind"], "t_start_ns": start,
                        "t_end_ns": start + int(row["lat_ns"]),
                        "node": names[target] if 0 <= target < len(names) else None,
                        "graph": graphs[index] if 0 <= index < len(graphs) else None})
    return out


def request_calls(path: Path, names: Sequence[str],
                  graphs: Sequence[str]) -> List[Dict[str, Any]]:
    """A4.1: every call of one segment's request log: final ``class``, ``unavailable`` (its
    ``503 graph_owner_unavailable`` answers), start and end (Unix ns), the node of its last
    attempt by name, and its graph by identifier."""
    if not path.exists():
        return []
    out = []
    with path.open() as handle:
        for row in csv.DictReader(handle):
            target = int(row.get("target") or -1)
            index = int(row.get("graph") or -1)
            start = int(row["t_start_ns"])
            out.append({"class": row["class"], "kind": row["kind"], "t_start_ns": start,
                        "t_end_ns": start + int(row["lat_ns"]),
                        "unavailable": int(row.get("unavailable") or 0),
                        "node": names[target] if 0 <= target < len(names) else None,
                        "graph": graphs[index] if 0 <= index < len(graphs) else None})
    return out


def served_calls(path: Path, names: Sequence[str], graphs: Sequence[str],
                 graph: str) -> List[Dict[str, Any]]:
    """F11: the calls of one segment's request log for ``graph`` answered 200 (reads and
    writes), with the answering node by name. The log names a graph by its index in the
    segment's ``--graphs`` and a node by its index in ``--nodes``, so both are mapped through
    the segment's own lists; ``t_start_ns`` is the call's first send, ``t_end_ns`` when its
    answer was read."""
    if not path.exists() or graph not in graphs:
        return []
    index = str(list(graphs).index(graph))
    out = []
    with path.open() as handle:
        for row in csv.DictReader(handle):
            node = int(row.get("node") or -1)
            if row["graph"] != index or row["status"] != "200" or not 0 <= node < len(names):
                continue
            start = int(row["t_start_ns"])
            out.append({"kind": row["kind"], "node": names[node], "t_start_ns": start,
                        "t_end_ns": start + int(row["lat_ns"])})
    return out


def fault_windows(faults: Sequence[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Amendment A1's windows, from recorded events: the node a fault took away and the
    interval during which a call to it may end without an HTTP answer.

    * ``kill-node`` (F5): from the SIGKILL to the restarted node's first ``/health`` 200.
    * ``pause-node`` (F6): from SIGSTOP to SIGCONT.
    * ``exclude-and-adopt`` (F8): from the start of ``cluster exclude`` to the end of the load
      segment that still sent to the node (later segments leave it out).
    * ``adoption-race`` (F9): from the SIGKILL to the end of that load segment.
    * ``import-kill`` (F10): from the SIGKILL of the owner to its first ``/health`` 200.
    * ``cutover-kill`` (F11), per try: from the SIGKILL to the restarted node's first
      ``/health`` 200, or, for the source of F11-S, to the end of the load segment that still
      sent to it.
    """
    out = []
    for f in faults:
        a = f["action"]
        if a in ("kill-node", "import-kill") and "t_kill_ns" in f:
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
        elif a == "cutover-kill":
            for t in f.get("tries", []):
                if t.get("t_kill_ns") is not None:
                    end = t.get("t_window_end_ns") or f["t_end_ns"]
                    out.append({"fault": a, "node": t["killed"], "start_ns": t["t_kill_ns"],
                                "end_ns": end})
    return out


def members_from_lsof(text: str, endpoints: Sequence[str]) -> List[str]:
    """The members (``e1``..``e3``, in endpoint order) that ``lsof -Fn`` output shows
    connections to (``n127.0.0.1:52011->127.0.0.1:24941``), sorted, without repeats."""
    ports = {e.rsplit(":", 1)[1].strip("/"): f"e{i + 1}" for i, e in enumerate(endpoints)}
    found = set()
    for line in text.splitlines():
        if line.startswith("n") and "->" in line:
            port = line.rsplit(":", 1)[1]
            if port in ports:
                found.add(ports[port])
    return sorted(found)


def probe_cut(heard: Callable[[], Dict[str, Any]]) -> Dict[str, Any]:
    """One probe right before a cut (``probe_before``, F7): calls ``heard`` (``Etcd.heard``)
    once and returns its start and end (Unix ns), its duration, and ``heard``. ``heard`` is
    true only when the probe answered and found every member heard; a probe that raised (an
    ``etcdctl`` call past its timeout, a Docker error) records ``heard`` false with the error,
    so the availability gate judges the cut INCONCLUSIVE, never PASS."""
    t_start = time.time_ns()
    try:
        check = heard()
        out: Dict[str, Any] = {"heard": check.get("heard") is True,
                               "check": {k: check.get(k) for k in
                                         ("t_ns", "heard", "health_exit", "leaders")}}
    except Exception as error:  # any failure leaves the cut not heard
        out = {"heard": False, "error": f"{type(error).__name__}: {error}"[:400]}
    t_end = time.time_ns()
    return {"t_start_ns": t_start, "t_end_ns": t_end,
            "duration_s": round((t_end - t_start) / 1e9, 3), **out}


def wait_for_moving(read: Callable[[], Dict[str, Dict[str, Any]]], drained: str,
                    exclude: Optional[str], period_s: float = F7_MOVE_SEEN_PERIOD_S,
                    limit_s: float = F7_MOVE_SEEN_LIMIT_S,
                    sleep: Callable[[float], None] = time.sleep,
                    clock: Callable[[], float] = time.monotonic) -> Dict[str, Any]:
    """A5: reads the catalog (``read``: graph -> catalog entry) every ``period_s`` until a
    graph that ``drained`` owns, other than ``exclude`` (the scenario's own move), has a
    ``move`` in progress; returns ``seen`` with those graphs, the time waited and the number of
    reads. Not seen within ``limit_s``: ``seen`` false. At most ``limit_s / period_s + 1``
    reads."""
    start = clock()
    reads = 0
    while True:
        entries = read()
        reads += 1
        moving = sorted(g for g, d in entries.items() if g != exclude
                        and d.get("owner") == drained and d.get("move"))
        waited = round(clock() - start, 3)
        if moving:
            return {"seen": True, "graphs": moving, "waited_s": waited, "reads": reads}
        if waited >= limit_s:
            return {"seen": False, "graphs": [], "waited_s": waited, "reads": reads}
        sleep(period_s)


def cut_in_order(s: Dict[str, Any], seen: Callable[[], Dict[str, Any]],
                 probe: Callable[[], Dict[str, Any]],
                 cut: Callable[[Dict[str, Any]], Dict[str, Any]],
                 record: Callable[[], Dict[str, Any]]) -> Dict[str, Any]:
    """F7's cut, in this order (A5, and its clarification of 2026-12-26): for the cut marked
    ``during: drain``, ``seen`` waits until a graph of the drained node is seen moving; then
    ``probe`` (the check of A4.2, ``probe_cut``); then ``cut`` makes the cut and returns its
    fault record; only then ``record`` (``in_progress``) is taken, so that bookkeeping never
    delays the cut. The record is stored in the cut's fault record, marked as taken after the
    cut's start, with its own times. Returns the cut's fault record."""
    step = dict(s)
    if s.get("during") == "drain":
        step["trigger"] = seen()
    checked = probe()
    step["cut_probe"] = checked
    step["cluster_before"] = {**checked.get("check", {}), "heard": checked["heard"]}
    done = cut(step)
    running = record()
    done["in_progress"] = {**running, "taken": "after the cut's start",
                           "cut_start_ns": done.get("t_start_ns")}
    return done


def availability_cuts(faults: Sequence[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """A4.1: the cuts of one member (``partition`` ``on`` or ``peers``) paired with the
    reconnection that follows, with what was recorded before each: ``heard_at_start`` from
    the A4.2 wait when the step had one, else from the probe ``HEARD_PROBE_LEAD_S`` before
    it, else None. A cut never reconnected is closed at the end of the record. After its
    reconnection, a cut's tail ends where the next fault step starts (``t_until_ns``): a
    leader move or another cut is not that cut's."""
    cuts: List[Dict[str, Any]] = []
    open_cut: Optional[Dict[str, Any]] = None
    ended: Optional[Dict[str, Any]] = None
    for f in faults:
        if ended is not None and "t_start_ns" in f:
            # The next fault step (a leader move, another cut) ends the reconnected cut's tail.
            ended["t_until_ns"] = f["t_start_ns"]
            ended = None
        if f.get("action") != "partition":
            continue
        if f["state"] in ("on", "peers"):
            wait = f.get("heard_wait") or {}
            before = f.get("cluster_before") or {}
            heard = wait.get("heard") if wait else before.get("heard")
            open_cut = {"member": f["member"], "kind": "whole" if f["state"] == "on"
                        else "peers", "role": f.get("role"), "leader": f.get("leader"),
                        "t_on_ns": f["t_start_ns"], "t_cut_ns": f["t_end_ns"],
                        "t_off_ns": f["t_end_ns"], "heard_at_start": heard,
                        "connections": f.get("connections") or {}}
            cuts.append(open_cut)
        elif f["state"] == "off" and open_cut is not None:
            open_cut["t_off_ns"] = f["t_end_ns"]
            ended, open_cut = open_cut, None
    return cuts


def merge_counts(tables: Sequence[Dict[str, Any]]) -> Dict[str, int]:
    out: Dict[str, int] = {}
    for table in tables:
        for label, value in table.items():
            out[label] = out.get(label, 0) + (value["count"] if isinstance(value, dict)
                                              else int(value))
    return out


# --- One observation ------------------------------------------------------------------------

def watch_events(line: str) -> List[Dict[str, Any]]:
    """The migration transitions in one line of ``etcdctl watch -w json``: ``{"revision",
    "key", "state", "graph", "source", "destination", "epoch", "position"}`` per event,
    ``state`` ``None`` for a deletion. The value goes through ``l2q_oracle.migration_view``,
    so the transfer token is never kept. Lines that are not JSON give nothing."""
    try:
        doc = json.loads(line)
    except ValueError:
        return []
    out = []
    for event in doc.get("Events") or doc.get("events") or []:
        kv = event.get("kv") or {}
        key = base64.b64decode(kv.get("key", "")).decode("utf-8", "replace")
        revision = kv.get("mod_revision")
        if event.get("type") in (1, "DELETE"):
            out.append({"revision": revision, "key": key, "state": None})
            continue
        try:
            value = json.loads(base64.b64decode(kv.get("value", "")))
        except ValueError:
            value = None
        view = o.migration_view(value)
        if view is not None:
            out.append({"revision": revision, "key": key, **view})
    return out


class MoveWatch(threading.Thread):
    """F11: ``etcdctl watch`` as root on the source's migration records, from the revision
    read just before the move. Every transition of the moved graph's record is appended to
    ``move-watch.jsonl`` with its receipt time; ``on_cutover()`` runs once, in this thread,
    as soon as the record reaches ``cutover``, and ``fired`` is set once it has returned: a
    caller that sees ``fired`` sees what ``on_cutover`` recorded."""

    def __init__(self, etcd: h.Etcd, out: Path, source: str, graph: str,
                 on_cutover: Callable[[], None]) -> None:
        super().__init__(daemon=True)
        prefix = f"/knotrel/n/{source}/migrations/"
        done = etcd.ctl("get", prefix, "--prefix", "--keys-only", "-w", "json")
        head = json.loads(done.stdout or "{}")
        revision = int((head.get("header") or head.get("Header") or {}).get("revision", 0))
        argv = etcd.ctl_argv("watch", prefix, "--prefix", "--rev", str(revision + 1),
                             "-w", "json")
        etcd.ev.command(argv, note="F11 move watch")
        self.proc = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                     text=True)
        self.graph, self.on_cutover, self.file = graph, on_cutover, out.open("a")
        self.events: List[Dict[str, Any]] = []
        self.fired = threading.Event()
        self.ended = threading.Event()

    def run(self) -> None:
        assert self.proc.stdout is not None
        for line in self.proc.stdout:
            t = time.time_ns()
            for e in watch_events(line):
                if e.get("graph") not in (None, self.graph) or \
                        (e["state"] is None and not e["key"].endswith(self.graph)):
                    continue
                record = {"t_ns": t, **e}
                self.events.append(record)
                self.file.write(json.dumps(record) + "\n")
                self.file.flush()
                if e["state"] == "cutover" and not self.fired.is_set():
                    self.on_cutover()
                    self.fired.set()
                if e["state"] in ("committed", "aborted", None):
                    self.ended.set()

    def stop(self) -> None:
        self.proc.terminate()
        try:
            self.proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            self.proc.kill()
        self.join(timeout=10)
        self.file.close()


def move_settled(detail: Dict[str, Any]) -> bool:
    """Whether a catalog entry shows no move and none to come. A request stays ``pending``
    after a move that ended without a commit, and the destination then starts the move again,
    so ``move`` alone is ``null`` for a moment between the two."""
    return not detail.get("move") and \
        (detail.get("move_request") or {}).get("state") != "pending"


class ImportSampler(threading.Thread):
    """F10: reads the stats of every imported graph on its owner every ``period`` (G8). The
    owner is the last one a 421 hint named, tried first; any running node that is not excluded
    is tried next. Only 200 answers are recorded, to ``import-samples.jsonl``; requests time out
    after 1 s, like the poller's."""

    def __init__(self, obs: "Observation", out: Path, period: float = 0.1) -> None:
        super().__init__(daemon=True)
        self.obs, self.period = obs, period
        self.halt = threading.Event()
        self.file = out.open("a")
        self.owner: Dict[str, str] = {}
        self.clients: Dict[str, h.ShortClient] = {}
        self.samples: List[Dict[str, Any]] = []

    def get(self, name: str, path: str) -> Tuple[int, Any]:
        node = self.obs.nodes[name]
        if name not in self.clients or self.clients[name].port != node.port:
            self.clients[name] = h.ShortClient(node.port)
        return self.clients[name].get(path)

    def read(self, graph: str) -> None:
        live = [n for n in self.obs.names if self.obs.nodes[n].running()
                and n != self.obs.extra.get("excluded")]
        order = ([self.owner[graph]] if self.owner.get(graph) in live else []) + live
        for name in order:
            t = time.time_ns()
            status, body = self.get(name, f"/v1/graphs/{graph}/stats")
            t_answer = time.time_ns()
            if status == 200 and isinstance(body, dict):
                self.owner[graph] = name
                sample = {"t_ns": t, "t_send_ns": t, "t_answer_ns": t_answer, "graph": graph,
                          "node": name,
                          "state_version": int(body["state_version"]),
                          "node_count": body.get("node_count"),
                          "edge_count": body.get("edge_count")}
                self.samples.append(sample)
                self.file.write(json.dumps(sample) + "\n")
                return
            if status == 421 and isinstance(body, dict) and isinstance(body.get("owner"), dict):
                hinted = body["owner"].get("node")
                if hinted in live and hinted != name:
                    self.owner[graph] = hinted

    def run(self) -> None:
        while not self.halt.is_set():
            started = time.monotonic()
            for graph in list(self.obs.import_graphs):
                try:
                    self.read(graph)
                except Exception:  # noqa: BLE001 - one lost read; G8 judges what was read
                    pass
            self.halt.wait(max(0.0, self.period - (time.monotonic() - started)))

    def stop(self) -> None:
        self.halt.set()
        self.join(timeout=30)
        self.file.close()


class ReadySampler(threading.Thread):
    """A4.1: ``GET /ready`` of every running node every ``period``, one JSON line each
    (``t_ns``, ``node``, ``status``; status 0 when the node does not answer within 1 s). Its
    own connections, so it never shares the driver's client between threads."""

    def __init__(self, obs: "Observation", out: Path, period: float = READY_PERIOD_S) -> None:
        super().__init__(daemon=True)
        self.obs, self.out, self.period = obs, out, period
        self.halt = threading.Event()
        self.clients: Dict[str, h.ShortClient] = {}

    def run(self) -> None:
        with self.out.open("a") as handle:
            while not self.halt.is_set():
                for node in self.obs.running():
                    client = self.clients.setdefault(node.name, h.ShortClient(node.port))
                    t = time.time_ns()
                    status = client.get("/ready")[0]
                    handle.write(json.dumps({"t_ns": t, "node": node.name,
                                             "status": status}) + "\n")
                handle.flush()
                self.halt.wait(self.period)

    def stop(self) -> None:
        self.halt.set()
        self.join(timeout=10)


class GraphReadSampler(threading.Thread):
    """A4.1, recorded and not judged: one node's ``GET /v1/graphs/{g}/stats`` every
    ``period``, over the graphs in turn (the owner answers 200, any other node 421; both
    locate the graph through the catalog). One JSON line each: ``t_ns`` (sent), ``node``,
    ``graph``, ``status`` (0 when no answer within ``timeout``), ``wait_ms``. One thread per
    node, so a read that waits never delays another node's."""

    def __init__(self, node: h.Node, graphs: Sequence[str], out: Path,
                 period: float = GRAPH_READ_PERIOD_S,
                 timeout: float = GRAPH_READ_TIMEOUT_S) -> None:
        super().__init__(daemon=True)
        self.node, self.graphs, self.out = node, list(graphs), out
        self.period, self.client = period, h.ShortClient(node.port, timeout=timeout)
        self.halt = threading.Event()

    def run(self) -> None:
        index = 0
        with self.out.open("a") as handle:
            while not self.halt.is_set():
                graph = self.graphs[index % len(self.graphs)]
                index += 1
                t = time.time_ns()
                status = self.client.get(f"/v1/graphs/{graph}/stats")[0] \
                    if self.node.running() else 0
                handle.write(json.dumps({"t_ns": t, "node": self.node.name, "graph": graph,
                                         "status": status,
                                         "wait_ms": round((time.time_ns() - t) / 1e6, 3)})
                             + "\n")
                handle.flush()
                self.halt.wait(self.period)

    def stop(self) -> None:
        self.halt.set()
        self.join(timeout=GRAPH_READ_TIMEOUT_S + 5)


class Observation:
    def __init__(self, args: argparse.Namespace) -> None:
        self.args = args
        self.p = PROFILES[args.profile]
        self.ev = h.Evidence(args.out)
        h.provenance(self.ev, args.knotrel_dir, {"knotrel-server": args.server_bin, "cluster-probe": args.cluster_probe_bin}, sys.argv)
        self.names = list(NODES) + ["n4"] + (["n5"] if args.scenario == "F9" else [])
        self.timeline: Dict[str, int] = {}
        self.faults: List[Dict[str, Any]] = []
        self.loads: List[Load] = []
        self.summaries: List[Dict[str, Any]] = []
        self.nodes: Dict[str, h.Node] = {}
        self.models: Dict[str, Any] = {}
        self.extra: Dict[str, Any] = {}
        self.import_graphs: List[str] = []
        self.import_steps: List[Dict[str, Any]] = []
        self.sampler: Optional[ImportSampler] = None
        self.ready_sampler: Optional[ReadySampler] = None
        self.graph_samplers: List[GraphReadSampler] = []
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
        if self.args.scenario == "F10":
            self.import_lines = imp.body_lines(n, self.edges)
            self.import_total = (n, len(self.edges))
            for i in range(IMPORT_SLOTS - 1):
                via = self.nodes[NODES[i % 3]]
                status, _, reply = via.req("POST", "/v1/graphs", body)
                if status != 201:
                    raise h.InfrastructureFailure(f"create via {via.name}: {status} {reply}")
                self.import_graphs.append(reply["id"])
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
        """Stops the last segment of the main load (an F11 extra segment is left alone)."""
        main = [load for load in self.loads if not load.extra]
        if main and main[-1].proc.poll() is None:
            self.summaries.append(main[-1].finish())

    def start_extra(self, tag: str, gid: str, nodes: Sequence[h.Node]) -> None:
        """F11: a write-heavy segment on the moved graph alone, so writes are acknowledged
        just before the cutover and refused writes wait during it."""
        seed = self.args.seed * 100 + len(self.loads)
        self.ev.seed(f"load-{tag}", seed)
        self.loads.append(Load(self.ev, self.args.cluster_probe_bin, tag, nodes, [gid],
                               self.p["n"], seed, F11_EXTRA_CLIENTS, F11_EXTRA_READ_PCT,
                               extra=True))

    def stop_extra(self) -> None:
        for load in self.loads:
            if load.extra and load.proc.poll() is None:
                self.summaries.append(load.finish())

    # Faults.
    def step(self, s: Dict[str, Any]) -> Dict[str, Any]:
        action = s["action"]
        record = {**s, "t_start_ns": time.time_ns()}
        if action == "leader-move":
            # With ``member``, the leadership moves to that member (A4.1).
            member = [str(s["member"])] if "member" in s else []
            record["out"] = self.etcd.hook("leader-move.sh", *member)
        elif action == "leader-away":
            # A4.1: the member must not lead; moved away only when it leads.
            lead = self.etcd.leader()
            record["leader_before"] = lead
            record["out"] = (self.etcd.hook("leader-move.sh") if lead == f"e{s['member']}"
                             else f"e{s['member']} does not lead")
        elif action == "leader-kill":
            record["out"] = self.etcd.hook("leader-kill.sh")
        elif action == "partition":
            if s["state"] in ("on", "peers"):
                if s["state"] == "peers":
                    record["leader"] = self.etcd.leader()
                record["connections"] = self.connections()
                record["t_start_ns"] = time.time_ns()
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
        elif action.startswith("import"):
            self.import_step(s, record)
        elif action == "cutover-kill":
            self.cutover_kill(s, record)
        else:
            raise ValueError(action)
        record["t_end_ns"] = time.time_ns()
        self.faults.append(record)
        return record

    def connections(self) -> Dict[str, Optional[str]]:
        """A4.1: the etcd member each running node is connected to now (``e1``..``e3``), from
        its established TCP connections; None when it has none to a member."""
        endpoints = self.etcd.vars["KNOTREL_TEST_L2_ENDPOINTS"].split(",")
        out: Dict[str, Optional[str]] = {}
        for node in self.running():
            done = subprocess.run(["lsof", "-nP", "-a", "-p", str(node.pid), "-iTCP",
                                   "-sTCP:ESTABLISHED", "-Fn"],
                                  capture_output=True, text=True, timeout=10)
            members = members_from_lsof(done.stdout, endpoints)
            out[node.name] = members[0] if len(members) == 1 else (
                ",".join(members) if members else None)
        return out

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

    # F10: bulk import (amendment A1.2).
    def import_answer(self, a: Dict[str, Any]) -> Dict[str, Any]:
        """``{"status", "code"}`` of one import request; a 201 whose counts are not the
        import's gets the code ``wrong counts`` (never allowed)."""
        n, e = self.import_total
        code = a.get("code")
        if a["status"] == 201:
            body = a.get("body") if isinstance(a.get("body"), dict) else {}
            got = (body.get("node_count"), body.get("edge_count"), body.get("state_version"))
            code = None if got == (n, e, str(n + e)) else f"wrong counts {list(got)}"
        return {"status": a["status"], "code": code, "t_send_ns": a["t_start_ns"],
                "t_answer_ns": a.get("t_answer_ns"), "lines_sent": a.get("lines_sent")}

    def read_imported(self, gid: str, timeout: float = IMPORT_READ_S) -> Optional[Dict[str, Any]]:
        """The imported graph's stats on the owner the catalog names, once it answers 200."""
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            try:
                owner = self.nodes[self.owner(gid)]
            except (h.InfrastructureFailure, KeyError, TypeError):
                time.sleep(0.2)
                continue
            t_send = time.time_ns()
            status, _, stats = owner.try_req("GET", f"/v1/graphs/{gid}/stats")
            t_answer = time.time_ns()
            if status == 200 and isinstance(stats, dict):
                return {"t_ns": t_send, "t_send_ns": t_send, "t_answer_ns": t_answer,
                        "graph": gid, "node": owner.name,
                        "state_version": int(stats["state_version"]),
                        "node_count": stats.get("node_count"),
                        "edge_count": stats.get("edge_count")}
            time.sleep(0.2)
        return None

    def kill_restart(self, node: h.Node, record: Dict[str, Any]) -> None:
        """SIGKILL, a restart after 5 s, and the first ``/health`` 200, as F5 does."""
        record["node"] = node.name
        record["t_kill_ns"] = node.send(signal.SIGKILL)
        node.stop(signal.SIGKILL)
        time.sleep(5.0)
        node.spawn()
        record["t_restart_ns"] = node.t_spawn_ns
        record["t_back_ns"] = node.wait("/health", 200)

    def import_step(self, s: Dict[str, Any], record: Dict[str, Any]) -> None:
        if s["action"] == "import-excluded":
            self.import_excluded(s, record)
            return
        gid = self.import_graphs[s["slot"]]
        path = f"/v1/graphs/{gid}/import"
        owner = self.owner(gid)
        node = self.nodes[owner]
        step: Dict[str, Any] = {"graph": gid, "action": s["action"], "phase": s.get("phase"),
                                "owner": owner, "answers": [], "allowed": [[201, None]],
                                "expect": "complete"}
        record.update({"graph": gid, "owner": owner})
        if s["action"] == "import":
            other = self.nodes[next(n for n in NODES if n != owner)]
            a = imp.upload(other.port, path, self.import_lines)
            body = a.get("body") if isinstance(a.get("body"), dict) else {}
            hint = body.get("owner", {}).get("node") if isinstance(body.get("owner"), dict) \
                else None
            answer = self.import_answer(a)
            if a["status"] == 421 and hint != owner:
                answer["code"] = f"{answer['code']} (hint {hint})"
            step["answers"].append({**answer, "node": other.name})
            step["allowed"].append([421, "graph_not_owned"])
            step["answers"].append({**self.import_answer(imp.upload(node.port, path,
                                                                    self.import_lines)),
                                    "node": owner})
            step["staging_ms"] = imp.staging_ms(node.log.read_text(errors="replace"), gid)
            self.extra["staging_ms"] = step["staging_ms"]
            step["applied"] = a["status"] == 421 and step["answers"][-1]["status"] == 201
        elif s["action"] == "import-moving":
            destination = next(n for n in NODES if n != owner)
            status, _, reply = node.try_req("POST", f"/v1/cluster/graphs/{gid}/move",
                                            json.dumps({"destination": destination}).encode())
            step["move"] = {"destination": destination, "status": status, "reply": reply}
            seen, deadline = None, time.monotonic() + 5.0
            while seen is None and time.monotonic() < deadline:
                seen = self.detail(gid).get("move")
                if seen is None:
                    time.sleep(0.05)
            step["move_seen"] = seen
            a = imp.upload(node.port, path, self.import_lines)
            answer = self.import_answer(a)
            step["answers"].append({**answer, "node": owner})
            # Only the refusal tests the plan's case; a move that had not opened yet, or had
            # already ended, gives 201 or 421 and the step did not apply.
            step["allowed"] = [[503, "graph_moving"], [201, None], [421, "graph_not_owned"]]
            step["applied"] = (answer["status"], answer["code"]) == (503, "graph_moving")
            step["expect"] = {503: "empty", 201: "complete"}.get(answer["status"], "either")
            self.settled(gid, lambda d: not d.get("move"))
            time.sleep(2.0)
        else:  # import-kill
            phase = s["phase"]
            if phase == "upload":
                cut = max(1, int(len(self.import_lines) * s["fraction"]))
                a = imp.upload(node.port, path, self.import_lines, cut_after=cut,
                               on_cut=lambda: self.kill_restart(node, record))
                step["applied"] = a["lines_sent"] < len(self.import_lines) and "t_kill_ns" in record
                step["allowed"] = [[0, None]]
            elif phase == "staging":
                delay = (self.extra.get("staging_ms") or 0) / 2000.0

                def kill_in_staging(sock: Any) -> None:
                    time.sleep(delay)
                    step["landed"] = not imp.answered(sock)
                    self.kill_restart(node, record)

                a = imp.upload(node.port, path, self.import_lines, after_send=kill_in_staging)
                step["staging_delay_s"] = delay
                step["applied"] = bool(step.get("landed"))
                step["allowed"] = [[0, None], [201, None]]
            else:  # after-swap
                a = imp.upload(node.port, path, self.import_lines)
                if a["status"] == 201:
                    self.kill_restart(node, record)
                step["applied"] = a["status"] == 201
            step["answers"].append({**self.import_answer(a), "node": owner})
            after = self.read_imported(gid) if "t_kill_ns" in record else None
            if "t_kill_ns" in record:
                # Judged by G8 against the phase (l2q_oracle.after_restart_expect); None, when
                # it could not be read, is inconclusive whatever a later read shows.
                step["after_restart"] = after
            if after is not None and after["state_version"] == 0 and a["status"] != 201:
                # The client got no answer and reads position 0: it sends the import again.
                # After a 201 it never does: an empty graph then is a lost import (G8).
                again = self.nodes[after["node"]]
                if [201, None] not in step["allowed"]:
                    step["allowed"].append([201, None])
                step["answers"].append({**self.import_answer(imp.upload(
                    again.port, path, self.import_lines)), "node": again.name, "resent": True})
        step["final"] = self.read_imported(gid)
        record["import"] = step
        self.import_steps.append(step)

    def import_excluded(self, s: Dict[str, Any], record: Dict[str, Any]) -> None:
        """``n4`` joins, creates the sixth graph (so it owns it), is excluded, and receives
        its import: refused, and no node publishes it. ``n4`` is then stopped, as F8 stops
        its excluded node, so it serves no stale catalog."""
        n4 = self.nodes["n4"]
        n4.spawn().wait("/ready/cluster", 200)
        status, _, reply = n4.req("POST", "/v1/graphs",
                                  json.dumps({"mode": "durable", "engine": "compact-bfs"}).encode())
        if status != 201:
            raise h.InfrastructureFailure(f"create via n4: {status} {reply}")
        gid = reply["id"]
        self.import_graphs.append(gid)
        owner = self.settled(gid, lambda d: d.get("owner") == "n4").get("owner")
        record.update({"graph": gid, "owner": owner, "t_exclude_start_ns": time.time_ns()})
        code, lines, err = self.op.run("exclude", "n4", "--yes", expect=None)
        record["operator"] = {"exit": code, "lines": lines, "stderr": err[-500:]}
        self.extra["excluded"] = "n4"
        a = imp.upload(n4.port, f"/v1/graphs/{gid}/import", self.import_lines)
        record["t_victim_stopped_ns"] = n4.send(signal.SIGKILL)
        n4.stop(signal.SIGKILL)
        published = any(imp.imported(n.log.read_text(errors="replace"), gid)
                        for n in self.nodes.values() if n.log.exists())
        step = {"graph": gid, "action": s["action"], "owner": owner,
                "answers": [{**self.import_answer(a), "node": "n4"}],
                "allowed": [["refused", None]], "expect": "unread", "final": None,
                "published": published, "applied": owner == "n4" and code == 0}
        record["import"] = step
        self.import_steps.append(step)

    def import_verdicts(self, rows: Dict[str, Any]) -> List[Dict[str, Any]]:
        """G1 (state and oracle answers of every imported graph that should be complete, on
        its owner), G2 (each import answered 201 is an acknowledged write at its position)
        and G8 for F10, plus ``faults applied`` for a step that did not test its case."""
        n, e = self.import_total
        model = self.st.Model(n, self.edges, n + e)
        out: List[Dict[str, Any]] = []
        for step in self.import_steps:
            gid = step["graph"]
            final = step.get("final")
            if step["expect"] == "complete" or (final and final["state_version"]):
                if final is None:
                    out.append(o.verdict("G1", False, {"graph": gid, "reason": "not readable"}))
                elif self.matcher(gid, final["node"])(model):
                    out.append(o.verdict("G1", True, {"graph": gid, "import": step["action"]}))
                else:
                    out.append(o.verdict("G1", False, {"graph": gid, "import": step["action"],
                                                       "final": final}))
            acks = [{"graph": gid, "status": "acked", "version": n + e, "key": f"import-{i}",
                     "node": self.names.index(a["node"]), "t_send_ns": a["t_send_ns"],
                     "t_ack_ns": a["t_answer_ns"]}
                    for i, a in enumerate(step["answers"]) if a["status"] == 201]
            out.append(o.g2_graph(gid, acks, rows.get(gid, []), self.names))
        # The oracle adds each step's after-restart and final reads itself.
        samples = list(self.sampler.samples) if self.sampler else []
        totals = {g: self.import_total for g in self.import_graphs}
        steps = [{**st, "allowed": st["allowed"]} for st in self.import_steps]
        out.append(o.g8(samples, totals, steps))
        not_applied = [{"action": st["action"], "phase": st.get("phase"), "graph": st["graph"]}
                       for st in self.import_steps if not st.get("applied")]
        if not_applied:
            out.append(o.verdict("faults applied", None, {"not_applied": not_applied}))
        self.ev.json("imports.json", {"total": list(self.import_total),
                                      "steps": self.import_steps})
        return out

    # F11: a node lost during a cutover (amendment A2).
    def migration_record(self, source: str, gid: str) -> Optional[Dict[str, Any]]:
        """The source's migration record of ``gid`` read as root (``migration_view``: no
        token), or None when absent."""
        done = self.etcd.ctl("get", f"/knotrel/n/{source}/migrations/{gid}", "-w", "json")
        kvs = json.loads(done.stdout or "{}").get("kvs") or []
        if not kvs:
            return None
        try:
            return o.migration_view(json.loads(base64.b64decode(kvs[0]["value"])))
        except ValueError:
            return None

    def node_events(self) -> List[Dict[str, Any]]:
        return [e for node in self.nodes.values() if node.log.exists()
                for e in o.move_events_from_log(node.log.read_text(errors="replace"))]

    def restart(self, node: h.Node, t: Dict[str, Any]) -> None:
        node.stop(signal.SIGKILL)
        time.sleep(5.0)
        node.spawn()
        t["t_window_end_ns"] = node.wait("/health", 200)
        node.wait("/ready/cluster", 200)

    def cutover_kill(self, s: Dict[str, Any], record: Dict[str, Any]) -> None:
        case = s["case"]
        record.update({"case": case, "tries": []})
        tried: List[str] = []
        for pick in s["picks"]:
            owners = {g: self.owner(g) for g in self.graphs}
            free = [g for g in self.graphs if g not in tried]
            gid = free[pick % len(free)]
            tried.append(gid)
            source = owners[gid]
            others = [n for n in NODES if n != source]
            destination = others[(pick >> 8) % len(others)]
            killed = self.nodes[source if case == "S" else destination]
            t: Dict[str, Any] = {"graph": gid, "source": source, "destination": destination,
                                 "killed": killed.name,
                                 "epoch_move": int(self.detail(gid)["epoch"])}
            record["tries"].append(t)
            self.start_extra(f"extra-{len(record['tries'])}", gid, self.running())
            time.sleep(2.0)

            def kill(node: h.Node = killed, t: Dict[str, Any] = t) -> None:
                t["t_kill_ns"] = node.send(signal.SIGKILL)

            watch = MoveWatch(self.etcd, self.ev.root / "move-watch.jsonl", source, gid, kill)
            watch.start()
            status, _, reply = self.nodes[source].try_req(
                "POST", f"/v1/cluster/graphs/{gid}/move",
                json.dumps({"destination": destination}).encode())
            t["move"] = {"status": status, "code": reply.get("code")
                         if isinstance(reply, dict) else None, "t_ns": time.time_ns()}
            # A refused move never reaches the cutover: the try ends at once.
            deadline = time.monotonic() + (60 if status == 202 else 0)
            while time.monotonic() < deadline and not watch.fired.is_set() \
                    and not watch.ended.is_set():
                time.sleep(0.01)
            if "t_kill_ns" in t:
                killed.stop(signal.SIGKILL)
                time.sleep(1.0)
                t["after"] = self.migration_record(source, gid)
            watch.stop()
            t["watch"] = watch.events
            t["landing"] = o.f11_landing(watch.events, t.get("t_kill_ns", 0), t.get("after"),
                                         self.node_events(), gid) if "t_kill_ns" in t else \
                {"landed": False, "reasons": ["the record never reached cutover"],
                 "t_cutover_ns": None, "revision": None}
            if t["landing"]["landed"]:
                record["graph"], record["landed"] = gid, t
                if case == "S":
                    self.source_lost(t)
                else:
                    self.destination_lost(t)
                return
            # Not in the cutover: the node comes back, the move ends, and another graph is
            # tried (the observation stays INCONCLUSIVE if no try lands). The move may start
            # again after the restart, so the next try waits for its request to end too; if it
            # does not end in time, there is no next try.
            self.stop_extra()
            if "t_kill_ns" in t:
                self.restart(killed, t)
            t["settled"] = move_settled(self.settled(gid, move_settled))
            if not t["settled"]:
                return

    def source_lost(self, t: Dict[str, Any]) -> None:
        """F11-S after a kill in the cutover: ``n4`` on the source's data; ``adopt`` before
        any assignment must be refused; then ``assign-adoption`` and ``adopt``; a second
        ``adopt`` on the destination must be refused; the source's other graphs follow."""
        source, gid = self.nodes[t["source"]], t["graph"]
        n4 = self.nodes["n4"]
        self.ev.command(["cp", "-R", str(source.data), str(n4.data)], note="F11-S copy")
        shutil.rmtree(n4.data, ignore_errors=True)
        shutil.copytree(source.data, n4.data, ignore=shutil.ignore_patterns("*.lock", "LOCK"))
        n4.spawn().wait("/health", 200)
        status, _, reply = n4.try_req("POST", f"/v1/cluster/graphs/{gid}/adopt")
        t["early_adopt"] = {"status": status, "t_ns": time.time_ns(),
                            "code": reply.get("code") if isinstance(reply, dict) else None}
        self.stop_extra()
        self.stop_load()
        t["t_window_end_ns"] = time.time_ns()
        self.extra["excluded"] = source.name
        t_start = time.time_ns()
        code, lines, err = self.op.run("assign-adoption", gid, "n4", "--yes", expect=None)
        t["assign"] = {"exit": code, "lines": lines, "stderr": err[-500:],
                       "t_start_ns": t_start, "t_end_ns": time.time_ns()}
        status, _, reply = n4.try_req("POST", f"/v1/cluster/graphs/{gid}/adopt")
        t["adopt"] = {"status": status, "t_ns": time.time_ns(),
                      "code": reply.get("code") if isinstance(reply, dict) else None}
        status, _, reply = self.nodes[t["destination"]].try_req(
            "POST", f"/v1/cluster/graphs/{gid}/adopt")
        t["second_adopt"] = {"status": status, "node": t["destination"],
                             "code": reply.get("code") if isinstance(reply, dict) else None}
        rest: Dict[str, Any] = {}
        # Every graph the catalog gives the lost source now, not when the try began.
        t["source_graphs"] = [g for g in self.graphs if self.owner(g) == source.name]
        self.adopt_all(t["source_graphs"], "n4", source.name, rest)
        t["other_adoptions"] = rest.get("adoptions", [])
        survivors = self.running(exclude=[source.name])
        self.start_load("after-adoption", survivors)
        self.start_extra("extra-after-adoption", gid, survivors)

    def destination_lost(self, t: Dict[str, Any]) -> None:
        """F11-D after a kill in the cutover: no operator command; the destination is
        restarted ``F11D_RESTART_S`` after the kill, once the abort and serve limits passed."""
        time.sleep(max(0.0, F11D_RESTART_S - (time.time_ns() - t["t_kill_ns"]) / 1e9))
        destination = self.nodes[t["destination"]]
        t["t_restart_ns"] = time.time_ns()
        destination.spawn()
        t["t_window_end_ns"] = destination.wait("/health", 200)
        destination.wait("/ready/cluster", 200)

    def f11_verdicts(self, acks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """``faults applied`` (a try landed, writes just before the cutover) and G7 for the
        landed try, F11-S or F11-D (``l2q_oracle``)."""
        f = next(f for f in self.faults if f["action"] == "cutover-kill")
        t = f.get("landed")
        out = [o.f11_applied(f"F11-{f['case']}", f["tries"], acks,
                             t["graph"] if t else None,
                             t["landing"]["t_cutover_ns"] if t else None)]
        if t is None:
            return out
        gid = t["graph"]
        events = self.node_events()
        detail = self.settled(gid, lambda d: not d.get("move"))
        final = {"owner": detail.get("owner"), "claim": (detail.get("claim") or {}).get("node"),
                 "epoch": detail.get("epoch"), "move": detail.get("move")}
        served = [c for load in self.loads for c in served_calls(load.requests, load.names, load.graphs, gid)]
        base = {"graph": gid, "source": t["source"], "destination": t["destination"],
                "epoch_move": t["epoch_move"], "t_kill_ns": t["t_kill_ns"], "events": events,
                "final": final, "served": served}
        if f["case"] == "S":
            status, _, _ = self.nodes[t["destination"]].try_req("GET", f"/v1/graphs/{gid}/stats")
            out.append(o.g7_source_lost({**base, "adopter": "n4",
                                         "early_adopt": t.get("early_adopt"),
                                         "assign": t.get("assign"), "adopt": t.get("adopt"),
                                         "second_adopt": t.get("second_adopt"),
                                         "destination_stats": status}))
        else:
            out.append(o.g7_destination_lost({
                **base, "t_cutover_ns": t["landing"]["t_cutover_ns"], "watch": t["watch"],
                "t_restart_ns": t.get("t_restart_ns"),
                "acks": [a for a in acks if a["graph"] == gid],
                "t_load_end_ns": self.timeline.get("load_stopped", time.time_ns())}))
        self.ev.json("f11.json", {"case": f["case"], "tries": f["tries"], "final": final})
        return out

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
        if self.args.scenario == "F10":
            self.sampler = ImportSampler(self, self.ev.root / "import-samples.jsonl")
            self.sampler.start()
        if self.args.scenario in AVAILABILITY_SCENARIOS:
            self.ready_sampler = ReadySampler(self, self.ev.root / "ready.jsonl")
            self.ready_sampler.start()
            self.graph_samplers = [GraphReadSampler(self.nodes[n], self.graphs,
                                                    self.ev.root / "graph-reads.jsonl")
                                   for n in NODES]
            for sampler in self.graph_samplers:
                sampler.start()
        try:
            self.start_load("main", self.running())
            time.sleep(self.p["warmup_s"])
            # A4.1: whether every member is heard before a first cut that comes too soon for
            # the probe below (F3's first cut, 0 to 5 s after the warm-up); records only.
            first = self.etcd.heard() if self.args.scenario in AVAILABILITY_SCENARIOS else None
            t0 = self.mark("faults_start")
            for index, s in enumerate(plan):
                if index == 0 and first is not None:
                    s = {**s, "cluster_before": first}
                wait = t0 + int(s["at_s"] * 1e9) - time.time_ns()
                if s.get("probe_before"):
                    # F7's cut (cut_in_order): a move seen (A5), the probe, the cut, then the
                    # in-progress record; the schedule moves by the time before the cut.
                    if wait > 0:
                        time.sleep(wait / 1e9)
                    due = t0 + int(s["at_s"] * 1e9)

                    def cut(st: Dict[str, Any]) -> Dict[str, Any]:
                        nonlocal t0
                        slip = max(0, time.time_ns() - due)
                        t0 += slip
                        return self.step({**st, "slip_s": round(slip / 1e9, 3)})

                    cut_in_order(s, self.drain_move_seen,
                                 lambda: probe_cut(lambda: self.etcd.heard(
                                     timeout=CUT_PROBE_CALL_S)),
                                 cut, self.in_progress)
                    continue
                if s.get("wait_heard"):
                    if wait > 0:
                        time.sleep(wait / 1e9)
                    s = {**s, "heard_wait": self.wait_heard()}
                    # The schedule moves by the wait (A4.2).
                    t0 += int(s["heard_wait"]["waited_s"] * 1e9)
                    self.step(s)
                    continue
                if s["action"] in ETCD_FAULTS and wait > HEARD_PROBE_LEAD_S * 1e9:
                    # Recorded in the wait, so the schedule does not move.
                    time.sleep(wait / 1e9 - HEARD_PROBE_LEAD_S)
                    s = {**s, "cluster_before": self.etcd.heard()}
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
            self.stop_extra()
            self.stop_load()
            self.mark("load_stopped")
            verification = self.verify()
        finally:
            poller.stop()
            if self.sampler is not None:
                self.sampler.stop()
            if self.ready_sampler is not None:
                self.ready_sampler.stop()
            for sampler in self.graph_samplers:
                sampler.stop()
        return self.judge(progress, verification)

    def drain_move_seen(self) -> Dict[str, Any]:
        """A5: waits until a graph of the drained node is seen moving (``wait_for_moving``),
        reading only the graphs the drained node owned when the wait began (one catalog read
        each per poll). An unreadable catalog counts as nothing seen in that poll."""
        moved = next((f.get("graph") for f in self.faults if f["action"] == "move"), None)
        drained = next(f["node"] for f in self.faults if f["action"] == "drain")
        def owned() -> Dict[str, Dict[str, Any]]:
            out = {}
            for g in self.graphs:
                try:
                    out[g] = self.detail(g)
                except h.InfrastructureFailure:
                    pass
            return out
        candidates = [g for g, d in owned().items() if d.get("owner") == drained and g != moved]
        def read() -> Dict[str, Dict[str, Any]]:
            out = {}
            for g in candidates:
                try:
                    out[g] = self.detail(g)
                except h.InfrastructureFailure:
                    pass
            return out
        result = wait_for_moving(read, drained, moved)
        return {**result, "drained": drained, "candidates": len(candidates)}

    def in_progress(self) -> Dict[str, Any]:
        """F7, right after the cut has started (``cut_in_order``): what is still in progress. Records only, never fails the
        run (an unreadable part is recorded as an error):

        * ``move_open``: the scenario's move still has a ``move`` in its graph's catalog entry;
        * ``moving``: every graph whose catalog entry has a ``move`` (the drain's moves too),
          with its owner;
        * ``drained_owns``: the graphs the drained node still owns;
        * ``drain``: the drained node's drain state from ``GET /v1/cluster/nodes`` (null once
          the drain ended).

        One catalog read per graph and one node list: O(graphs) requests."""
        out: Dict[str, Any] = {"t_start_ns": time.time_ns()}
        moved = next((f.get("graph") for f in self.faults if f["action"] == "move"), None)
        drained = next((f["node"] for f in self.faults if f["action"] == "drain"), None)
        try:
            entries = {g: self.detail(g) for g in self.graphs}
            out["moving"] = {g: {"owner": d.get("owner"), "move": d.get("move")}
                             for g, d in entries.items() if d.get("move")}
            out["move_open"] = moved in out["moving"] if moved else None
            out["drained_owns"] = sorted(g for g, d in entries.items()
                                         if drained and d.get("owner") == drained)
        except h.InfrastructureFailure as error:
            out["catalog_error"] = str(error)[:400]
        if drained:
            out["drained"] = drained
            listed = None
            for name in self.names:
                if self.nodes[name].running():
                    status, _, body = self.nodes[name].try_req("GET", "/v1/cluster/nodes")
                    if status == 200 and isinstance(body, dict):
                        listed = body
                        break
            if listed is None:
                out["nodes_error"] = "no node listed the cluster nodes"
            else:
                row = next((n for n in listed.get("nodes", []) if n.get("node") == drained), {})
                out["drain"] = row.get("drain")
                out["drained_graphs"] = (row.get("capacity") or {}).get("graphs")
        out["t_end_ns"] = time.time_ns()
        return out

    def wait_heard(self) -> Dict[str, Any]:
        """A4.2: checks every ``HEARD_WAIT_PERIOD_S`` until every member is heard
        (``Etcd.heard``) and returns the checks; not heard within ``HEARD_WAIT_LIMIT_S`` is an
        infrastructure failure (the window is repeated once, section 6)."""
        start = time.monotonic()
        checks = []
        while True:
            check = self.etcd.heard()
            checks.append({k: check[k] for k in ("t_ns", "heard", "health_exit", "leaders")})
            waited = time.monotonic() - start
            if check["heard"]:
                return {"heard": True, "waited_s": round(waited, 3), "checks": checks}
            if waited >= HEARD_WAIT_LIMIT_S:
                self.faults.append({"action": "heard-wait", "heard": False, "checks": checks,
                                    "t_end_ns": time.time_ns()})
                raise h.InfrastructureFailure(
                    f"the etcd cluster was not heard within {HEARD_WAIT_LIMIT_S:.0f} s")
            time.sleep(HEARD_WAIT_PERIOD_S)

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
        calls = [c for load in self.loads
                 for c in transport_calls(load.requests, load.names, load.graphs)]
        calls_all = [c for load in self.loads
                     for c in request_calls(load.requests, load.names, load.graphs)]
        exchanges = merge_counts([s["all"]["exchanges"] for s in self.summaries])
        finals = merge_counts([s["all"]["final"] for s in self.summaries])
        verdicts.append(o.g5(exchanges, finals, calls, fault_windows(self.faults),
                             amendment=self.args.g5_amendment == "A1",
                             ownerless=self.args.scenario in o.G5_OWNERLESS_SCENARIOS,
                             claims=events))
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
        not_applied = [{"action": f["action"], "status": f.get("status"), "role": f.get("role"),
                        "leader": f.get("leader")} for f in self.faults
                       if (f["action"] in ("move", "drain") and f.get("status") != 202)
                       or (f["action"] == "end-drain" and f.get("status") != 204)
                       or (f["action"] == "wait-drain" and not f.get("drained"))
                       or (f["action"] == "partition" and f.get("role") is not None
                           and (f.get("leader") == f"e{f['member']}") != (f["role"] == "leader"))
                       or (f["action"] == "move" and not any(
                           e["event"] == "move_takeover" and e["graph"] == f.get("graph")
                           and e["node"] == f.get("destination") for e in events))]
        if not_applied:
            # The schedule was not applied: the observation tested less than the plan says.
            verdicts.append(o.verdict("faults applied", None, {"not_applied": not_applied}))
        if self.args.scenario == "F7":
            # A5: the leader move fell during the move and the cut during the drain's moves.
            verdicts.append(o.f7_overlap(self.faults, self.node_events()))
        if self.args.scenario in AVAILABILITY_SCENARIOS:
            verdicts.append(self.availability_verdict(calls_all))
        if self.args.scenario == "F10":
            verdicts.extend(self.import_verdicts(rows))
        if self.args.scenario in ("F11-S", "F11-D"):
            verdicts.extend(self.f11_verdicts(acks))
        result = o.summary(verdicts)
        self.ev.json("gates.json", {"summary": result, "verdicts": verdicts,
                                    "g5_amendment": self.args.g5_amendment,
                                    "availability_limit": availability_limit(self.args)})
        self.ev.json("record.json", {
            "schema": "l2q-l4-record-1", "scenario": self.args.scenario, "seed": self.args.seed,
            "etcd": self.args.etcd, "profile": self.args.profile,
            "preparatory": self.args.profile != "full", "timeline_ns": self.timeline,
            "faults": self.faults, "summaries": self.summaries, "progress": progress,
            "acked": sum(a["status"] == "acked" for a in acks),
            "unknown": sum(a["status"] == "unknown" for a in acks),
            "availability_limit": availability_limit(self.args),
            "operator_runs": self.op.runs})
        return result["verdict"]

    def availability_verdict(self, calls: List[Dict[str, Any]]) -> Dict[str, Any]:
        """A4.1's gate over this run's cuts (``availability_cuts``)."""
        cuts = availability_cuts(self.faults)
        self.ev.json("cuts.json", cuts)
        lost = [e for node in self.nodes.values() if node.log.exists()
                for e in o.lease_lost_from_log(node.log.read_text(errors="replace"))]
        unknown = [a for load in self.loads for a in h.read_jsonl(load.ack)
                   if a.get("status") == "unknown"]
        verdict = o.availability(cuts, lost, h.read_jsonl(self.ev.root / "ready.jsonl"), calls,
                                 unknown, list(NODES), limit_ns=availability_limit_ns(self.args))
        verdict["detail"]["limit"] = availability_limit(self.args)
        return verdict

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


def positive_seconds(value: str) -> float:
    """A finite, strictly positive number of seconds (argparse type)."""
    try:
        seconds = float(value)
    except ValueError:
        raise argparse.ArgumentTypeError(f"not a number: {value!r}")
    if not math.isfinite(seconds) or seconds <= 0:
        raise argparse.ArgumentTypeError(f"must be finite and above zero: {value!r}")
    return seconds


def availability_limit(args: argparse.Namespace) -> Dict[str, Any]:
    """A4.1's limit for an excused call, with its two parts and whether they are the
    qualification's defaults (a run with other values is non-conforming)."""
    timeout, allowance = args.etcd_request_timeout_s, args.availability_allowance_s
    return {"etcd_request_timeout_s": timeout, "allowance_s": allowance,
            "limit_s": round(timeout + allowance, 9),
            "conforming": (timeout, allowance) == (ETCD_REQUEST_TIMEOUT_S,
                                                   AVAILABILITY_ALLOWANCE_S)}


def availability_limit_ns(args: argparse.Namespace) -> int:
    return round((args.etcd_request_timeout_s + args.availability_allowance_s) * 1e9)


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
    p.add_argument("--etcd-request-timeout-s", type=positive_seconds,
                   default=ETCD_REQUEST_TIMEOUT_S,
                   help="A4.1: the candidate's etcd request timeout, part of the availability "
                        "limit (default 5.0, from the source; other values are recorded as "
                        "non-conforming)")
    p.add_argument("--availability-allowance-s", type=positive_seconds,
                   default=AVAILABILITY_ALLOWANCE_S,
                   help="A4.1: the declared allowance added to it (default 1.0; other values "
                        "are recorded as non-conforming)")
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
