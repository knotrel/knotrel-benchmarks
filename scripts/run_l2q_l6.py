#!/usr/bin/env python3
"""Block L6 of the v1.8.0 layout-2 qualification: the upgrade from layout 1 written by v1.7.0.

    run_l2q_l6.py --v170-bin BIN --server-bin BIN --knotrel-dir DIR --out DIR
        --etcd v3.6.5|v3.5.21 --graphs 1000|10000 --path finalize|rollback|abort
        [--interrupt none|prepare|run-before-switch|run-after-switch|rollback|finalize|abort]
        [--kill-at first-write|last-write]
        [--seed S] [--profile full|smoke] [--base-port 25980]

Plan: ``results/v1.8.0-layout2-qualification/PLAN.md``, section 4, L6. One invocation is one
path on a fresh cluster:

1. Three v1.7.0 nodes on layout 1 with etcd authentication off create ``--graphs`` empty
   durable graphs (through ``n1``..``n3`` in turn) and 20 data graphs of 10 000 nodes (v1.2.0
   ``sparse`` topology, seed 5 000 001) with 50 seeded write batches of 64 toggles each,
   acknowledged one by one: the data oracle.
2. A rolling upgrade of the three nodes to the candidate, still on layout 1.
3. etcd authentication turned on as the deployment guide prescribes ("Turning authentication
   on in a running cluster": root, the shared roles, each node's user and roles, a rolling
   restart with ``transition``, ``auth enable``, a rolling restart with ``password``).
4. Every node stopped; ``upgrade-layout status`` until ``leased_keys: 0``; ``generate-key``
   for each node; ``prepare --dry-run`` then ``--yes``; the verified backup (the candidate's
   ``restore.sh`` hook: snapshot, ``etcdutl snapshot restore`` into a throwaway member, and
   ``status`` against it); ``run --dry-run`` then ``--yes``; nodes started on layout 2.
5. The path: ``finalize`` (a second verified backup, then ``finalize``), ``rollback`` (after
   the switch, then the nodes start on layout 1), or ``abort`` (after ``prepare``, then the
   nodes start on layout 1).

``--interrupt`` kills the operator command with ``SIGKILL`` at a seeded point, observed on
etcd's revision (``kill_target``), then runs the same command again. At the first write
the command runs in slices of ``SLICE_S`` and is stopped (``SIGSTOP``) between them, so etcd
is read while it cannot advance (``Upgrade.step_until``). At the last write and at the two
``run`` points around the switch, whose revisions the uninterrupted reference gives, the
answer to the write at the point is held back (``l2q_hold``), so the kill reaches a command
alive and waiting for it (``Upgrade.held_kill``). The
command counts as interrupted only if it ended by ``SIGKILL``; one that finished before the
kill is recorded as not interrupted, its rerun is still judged (a wrong exit or state is a
FAIL), and the run is repeated, at most ``MAX_TRIES`` runs in ``try-<n>/`` (try 1 uses ``--seed``, try n > 1
uses seed × 10 + n − 1)
(``tries.json``); with no try interrupted the case is INCONCLUSIVE, never PASS. Before the interrupted
command the hook snapshots etcd into the throwaway member, and the same command runs there
without interruption; the two final states are compared.

**Gates** (each in ``gates.json``):

* ``backup``: the digest of every restored member equals the one ``prepare`` (or the second
  backup) printed;
* ``catalog``: after the nodes start on layout 2, every graph keeps its id, tenant and owner,
  and its epoch is the layout-1 epoch E plus one (its first layout-2 claim); after a
  rollback or an abort, the layout-1 cluster lists every graph with its owner;
* ``data``: the 20 data graphs match their oracle (``run_v140q_storage.gate``: counts,
  commit position, 2 000 seeded ``connected`` answers) on their owner;
* ``rerun``: after an interruption, the rerun exits 0 and its state digest (the ``status``
  lines except ``revision`` and ``layout_id``, which differ by design) equals the
  uninterrupted run's on the restored member;
* ``early-node``: a node started while the upgrade is frozen, or switched and not finished,
  does not serve: ``/ready/cluster`` is not 200 and an owner-only read of one of its graphs
  is not 200, within 15 s;
* ``serve``: after the path, every node is ready and every graph answers an owner-only read
  on its owner.

Durations of ``prepare`` and ``run`` are recorded, descriptive. Exit 0 PASS, 3 FAIL, 4
INCONCLUSIVE (an interruption point was not reached), 1 infrastructure failure, 2 wrong
command line, 5 driver error (an exception in this script; repeated like 1).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
import l2q_cluster as h
import l2q_hold as hold_tool  # noqa: E402
from cli_paths import confined, confined_directory, confined_executable  # noqa: E402

GRAPH_SEED = 5_000_001
NODES = ("n1", "n2", "n3")
INTERRUPTS = ("none", "prepare", "run-before-switch", "run-after-switch", "rollback", "finalize",
              "abort")
#: ``--kill-at``: where a single-step command (prepare, abort, rollback, finalize) is killed.
#: ``first-write`` (default): one revision after it starts. ``last-write``: at its last write,
#: counted on the restored member where the same command runs uninterrupted first, so the
#: writes are done and the answer is lost (the operator never sees it). The last-write kill is
#: placed by holding back that write's answer (``l2q_hold``): the command, alive and waiting for
#: it, is killed ``l2q_hold.HOLD_KILL_S`` later. Stopping and polling the command instead raced
#: its own exit right after the last write.
KILL_AT = ("first-write", "last-write")
#: How long the operator command runs between two stops (``Upgrade.step_until``).
SLICE_S = 0.002
#: Wall time an interrupted command may take with its stops before the run is an
#: infrastructure failure (a command that hangs).
STEP_LIMIT_S = 600
#: Runs of one interrupted case at most, as for F11: a run whose command finished before
#: the kill is repeated with the next try's seed; with no try interrupted the case is
#: INCONCLUSIVE.
MAX_TRIES = 3
PROFILES = {"full": {"data_graphs": 20, "n": 10_000, "batches": 50},
            "smoke": {"data_graphs": 2, "n": 1_000, "batches": 5}}
STATE_LINES = ("layout", "operation", "layout1_graphs", "layout2_keys", "leased_keys",
               "backup_digest")


def state_digest(lines: Dict[str, str]) -> str:
    """SHA-256 of the ``status`` lines that describe the cluster's state (``STATE_LINES``)."""
    return hashlib.sha256(json.dumps({k: lines.get(k) for k in STATE_LINES},
                                     sort_keys=True).encode()).hexdigest()


def toggles(rng: random.Random, n: int, edges: set, count: int) -> List[Tuple[str, int, int]]:
    """``count`` operations that each change the graph: link a pair that has no edge, or cut
    one of the pairs this writer linked. ``edges`` is updated."""
    ops = []
    while len(ops) < count:
        a, b = sorted(rng.sample(range(n), 2))
        if (a, b) in edges:
            continue
        ops.append(("l", a, b))
        edges.add((a, b))
    return ops


def kill_target(interrupt: str, seed: int, expected_txns: int) -> int:
    """How many etcd revisions after the command starts it is killed: k in ``[1,
    expected_txns]`` before the switch, 1 for the other points (the first write)."""
    if interrupt == "run-before-switch":
        return random.Random(f"l2q-l6-{seed}").randint(1, max(1, expected_txns))
    return 1


def check_args(args: argparse.Namespace) -> Optional[str]:
    """The combinations the plan defines."""
    if args.path == "abort" and args.interrupt not in ("none", "prepare", "abort"):
        return "--path abort accepts --interrupt none, prepare or abort"
    if args.interrupt == "abort" and args.path != "abort":
        return "--interrupt abort needs --path abort"
    if args.kill_at == "last-write" and args.interrupt not in ("prepare", "abort", "rollback",
                                                               "finalize"):
        return "--kill-at last-write is for prepare, abort, rollback and finalize"
    if args.interrupt == "rollback" and args.path != "rollback":
        return "--interrupt rollback needs --path rollback"
    if args.interrupt == "finalize" and args.path != "finalize":
        return "--interrupt finalize needs --path finalize"
    if args.interrupt != "none" and args.seed is None:
        return "--interrupt needs --seed"
    return None


class Upgrade:
    def __init__(self, args: argparse.Namespace) -> None:
        import run_v130q_snapshot as n1
        import run_v140q_storage as st
        self.n1, self.st = n1, st
        self.args, self.p = args, PROFILES[args.profile]
        self.untested = False
        self.ev = h.Evidence(args.out)
        h.provenance(self.ev, args.knotrel_dir, {"knotrel-server": args.server_bin, "knotrel-server v1.7.0": args.v170_bin}, sys.argv)
        self.etcd = h.Etcd(self.ev, args.knotrel_dir, args.etcd, args.base_port,
                           f"knotrel-l2q-l6-{args.etcd.replace('.', '-')}")
        self.nodes: Dict[str, h.Node] = {}
        self.gates: List[Dict[str, Any]] = []
        self.timeline: Dict[str, int] = {}
        self.durations: Dict[str, float] = {}
        self.passwords: Dict[str, Any] = {}
        self.keys: Dict[str, Tuple[Any, str]] = {}

    def gate(self, name: str, ok: Optional[bool], detail: Any) -> None:
        """Records one gate; ``ok`` None is INCONCLUSIVE (the run tested nothing there)."""
        word = "INCONCLUSIVE" if ok is None else ("PASS" if ok else "FAIL")
        self.gates.append({"gate": name, "verdict": word, "detail": detail})

    def mark(self, what: str) -> None:
        self.timeline[what] = time.time_ns()

    # Nodes.
    def node(self, name: str, binary: Path, extra: Dict[str, str]) -> h.Node:
        old = self.nodes.get(name)
        if old is not None:
            old.stop()
        # Up to 10,000 graphs over three nodes: the per-node limits are raised to the most
        # both releases accept, on every start alike.
        limits = {"KNOTREL_MAX_GRAPHS": "10000", "KNOTREL_TENANT_MAX_GRAPHS": "10000"}
        node = h.Node(self.ev, binary, name, self.ev.root / "work" / f"data-{name}",
                      self.etcd.vars, {**limits, **extra})
        self.nodes[name] = node
        return node.spawn()

    def stop_all(self) -> None:
        for node in self.nodes.values():
            node.stop()

    def catalog(self) -> Dict[str, Dict[str, Any]]:
        node = next(n for n in self.nodes.values() if n.running())
        out, after = {}, None
        while True:
            path = "/v1/cluster/graphs?limit=1000" + (f"&after={after}" if after else "")
            status, _, reply = node.req("GET", path)
            if status != 200:
                raise h.InfrastructureFailure(f"GET {path}: {status} {reply}")
            for g in reply["graphs"]:
                out[g["id"]] = {"owner": g.get("owner"), "tenant": g.get("tenant"),
                                "epoch": int(g.get("epoch", 0))}
            after = reply.get("next_after")
            if not after:
                return out

    def serving(self, graphs: Sequence[str], timeout: float = 180) -> Tuple[bool, Dict[str, Any]]:
        """Every graph answers an owner-only read on the owner the catalog names."""
        deadline = time.monotonic() + timeout
        missing = list(graphs)
        while missing and time.monotonic() < deadline:
            cat = self.catalog()
            still = []
            for gid in missing:
                owner = self.nodes.get(cat.get(gid, {}).get("owner") or "")
                if owner is None or owner.try_req("GET", f"/v1/graphs/{gid}/stats")[0] != 200:
                    still.append(gid)
            missing = still
            if missing:
                time.sleep(1)
        return not missing, {"not_serving": missing[:10], "count": len(missing)}

    def wait_joined(self, timeout: float = 90) -> None:
        """Until every node is listed by ``GET /v1/cluster/nodes`` (``/ready`` alone does not
        mean the node joined: v1.7.0 has no ``/ready/cluster``)."""
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            status, _, reply = self.nodes[NODES[0]].try_req("GET", "/v1/cluster/nodes")
            if status == 200 and {n["node"] for n in reply.get("nodes", [])} >= set(NODES):
                return
            time.sleep(0.2)
        raise h.InfrastructureFailure("the nodes did not all join")

    def create(self, node: h.Node, body: bytes, what: str) -> str:
        """One creation; a ``503 graph_owner_unavailable`` (applied nothing) is retried for up
        to 30 s, the setup's only retry."""
        deadline = time.monotonic() + 30
        while True:
            status, _, reply = node.req("POST", "/v1/graphs", body)
            if status == 201:
                return reply["id"]
            code = reply.get("code") if isinstance(reply, dict) else None
            if status != 503 or code != "graph_owner_unavailable" or time.monotonic() > deadline:
                raise h.InfrastructureFailure(f"create {what}: {status} {reply}")
            time.sleep(0.5)

    # Phases.
    def layout1_with_v170(self) -> None:
        for name in NODES:
            self.node(name, self.args.v170_bin, {})
        for node in self.nodes.values():
            node.wait("/ready", 200)
        self.wait_joined()
        body = json.dumps({"mode": "durable", "engine": "compact-bfs"}).encode()
        self.graphs: List[str] = []
        total = self.args.graphs + self.p["data_graphs"]
        for i in range(total):
            self.graphs.append(self.create(self.nodes[NODES[i % 3]], body, str(i)))
        self.data = self.graphs[-self.p["data_graphs"]:]
        n = self.p["n"]
        edges = self.n1.sparse_graph(n, GRAPH_SEED)
        cat = self.catalog()
        self.models = {}
        rng = random.Random(GRAPH_SEED + 1806)
        self.ev.seed("L6 writes", GRAPH_SEED + 1806)
        for gid in self.data:
            owner = self.nodes[cat[gid]["owner"]]
            model = self.st.build_graph(owner, gid, n, edges, f"L6 {gid}")
            linked = set(model.edges)
            for _ in range(self.p["batches"]):
                ops = toggles(rng, n, linked, 64)
                version = self.st.post_ops(owner, f"/v1/graphs/{gid}/batch", ops, f"L6 {gid}")
                model.apply(ops)
                if version != model.version:
                    raise h.InfrastructureFailure(f"{gid}: position {version}, model {model.version}")
            self.models[gid] = model
        self.mark("v170_written")

    def rolling_upgrade(self) -> None:
        for name in NODES:
            self.node(name, self.args.server_bin, {}).wait("/ready", 200)
        ok, detail = self.serving(self.graphs)
        self.gate("serve after the rolling upgrade (layout 1)", ok, detail)
        self.mark("rolling_upgrade_done")

    def auth_on(self) -> None:
        ctl = lambda *a: self.etcd.ctl(*a, user=False)  # noqa: E731  (authentication still off)
        ctl("user", "add", f"root:{h.ROOT_PASSWORD}")
        ctl("user", "grant-role", "root", "root")
        ctl("role", "add", "knotrel-read")
        ctl("role", "grant-permission", "knotrel-read", "--prefix", "read", "/knotrel/")
        ctl("role", "add", "knotrel-write")
        ctl("role", "grant-permission", "knotrel-write", "write", "/knotrel/", "/knotrel/admin/")
        ctl("role", "grant-permission", "knotrel-write", "write", "/knotrel/admin0", "/knotrel/nodes/")
        ctl("role", "grant-permission", "knotrel-write", "write", "/knotrel/nodes0", "/knotrel0")
        for name in NODES:
            password = self.ev.secret(f"{name}-etcd-password")
            self.passwords[name] = password
            secret = password.read_text().strip()
            argv = ["docker", "exec", f"{self.etcd.id}-e1", "etcdctl",
                    "--endpoints=https://e1:2379", "--cacert", "/tls/ca.pem", "--cert",
                    "/tls/client.pem", "--key", "/tls/client-key.pem", "user", "add", name,
                    "--interactive=false", f"--new-user-password={secret}"]
            self.ev.command([a.replace(secret, f"<password of {name}>") for a in argv],
                            note="etcdctl user add")
            if subprocess.run(argv, capture_output=True, text=True).returncode != 0:
                raise h.InfrastructureFailure(f"user add {name}")
            ctl("role", "add", f"knotrel-node-{name}")
            ctl("role", "grant-permission", f"knotrel-node-{name}", "write", f"/knotrel/nodes/{name}")
            for role in ("knotrel-read", "knotrel-write", f"knotrel-node-{name}"):
                ctl("user", "grant-role", name, role)
        for name in NODES:
            self.node(name, self.args.server_bin, {
                "KNOTREL_CLUSTER_ETCD_AUTH": "transition",
                "KNOTREL_CLUSTER_ETCD_PASSWORD_FILE": str(self.passwords[name])}).wait("/ready", 200)
        ctl("auth", "enable")
        ok, detail = self.serving(self.graphs)
        self.gate("serve after auth enable", ok, detail)
        for name in NODES:
            self.node(name, self.args.server_bin, h.layout2_env(self.passwords[name], None)
                      ).wait("/ready", 200)
        self.root = self.ev.secret("etcd-root-password", h.ROOT_PASSWORD.encode())
        self.op = h.Operator(self.ev, self.args.server_bin, self.etcd, self.root)
        self.mark("auth_on")

    def wait_unleased(self, timeout: float = 60) -> Dict[str, str]:
        deadline = time.monotonic() + timeout
        while True:
            _, lines, _ = self.op.run("upgrade-layout", "status")
            if lines.get("leased_keys") == "0" or time.monotonic() > deadline:
                return lines
            time.sleep(1)

    def revision(self) -> int:
        reply = json.loads(self.etcd.ctl("endpoint", "status", "-w", "json", check=False).stdout
                           or "[]")
        return max((int(e["Status"]["header"]["revision"]) for e in reply), default=0)

    def prefix_digest(self) -> str:
        """SHA-256 of every key under ``/knotrel/`` with its value and revisions, read as
        root: any write under the prefix changes it."""
        out = self.etcd.ctl("get", "/knotrel/", "--prefix", "-w", "json").stdout
        kvs = sorted((kv["key"], kv.get("value", ""), kv["create_revision"], kv["mod_revision"],
                      kv.get("lease", 0)) for kv in json.loads(out or "{}").get("kvs", []))
        return hashlib.sha256(json.dumps(kvs).encode()).hexdigest()

    def switch_state(self) -> Dict[str, Any]:
        """Whether ``admin/layout`` exists (written only by the switch) and the stage the
        tool's state record ``admin/upgrade`` names."""
        layout = self.etcd.ctl("get", "/knotrel/admin/layout", "--keys-only",
                               check=False).stdout.strip()
        record = self.etcd.ctl("get", "/knotrel/admin/upgrade", "--print-value-only",
                               check=False).stdout.strip()
        stage = next((w for w in ("frozen", "switched", "live", "finalizing", "aborting",
                                  "rolling_back") if w in record), None)
        return {"layout_key": bool(layout), "stage": stage}

    def step_until(self, proc: subprocess.Popen, interrupt: str, start: int, target: int
                   ) -> Dict[str, Any]:
        """Runs the operator command in slices of ``SLICE_S`` and stops it (``SIGSTOP``)
        between them; while it is stopped the tool reads etcd, however slowly, and when the
        point is reached sends ``SIGKILL`` to the stopped process, which cannot finish
        first. A request in flight when it is stopped may still be applied by etcd: that is
        the lost-answer case the rerun must handle. Returns the revisions seen at each stop
        and the revision the kill was sent at (absent if the command finished first)."""
        seen: List[int] = []
        t0 = time.monotonic()
        os.kill(proc.pid, signal.SIGSTOP)
        out: Dict[str, Any] = {}
        while True:
            if time.monotonic() - t0 > STEP_LIMIT_S:
                proc.kill()
                raise h.InfrastructureFailure(
                    f"the interrupted command neither finished nor reached its point within "
                    f"{STEP_LIMIT_S} s ({len(seen)} stops)")
            os.kill(proc.pid, signal.SIGCONT)
            time.sleep(SLICE_S)
            try:
                os.kill(proc.pid, signal.SIGSTOP)
            except ProcessLookupError:
                pass
            if proc.poll() is not None:        # finished during the slice: not interrupted
                break
            rev = self.revision()
            seen.append(rev)
            if interrupt == "run-after-switch":
                hit = bool(self.etcd.ctl("get", "/knotrel/admin/layout", "--keys-only",
                                         check=False).stdout.strip())
            else:
                hit = rev - start >= target
            if hit:
                proc.send_signal(signal.SIGKILL)
                out["killed_at_revision"] = rev
                break
        out["revisions_at_stops"] = sorted(set(seen))
        out["stops"] = len(seen)
        # Wall time (stops included) and the time the command could run, to compare with the
        # same command run without stops on the restored member (client timeouts).
        out["wall_ms"] = round((time.monotonic() - t0) * 1000)
        out["running_ms"] = round((len(seen) + 1) * SLICE_S * 1000)
        return out

    def switch_target(self, interrupt: str, seeded: int, before: int, restored: str,
                      reference: Dict[str, Any]) -> int:
        """Where a ``run`` point is held, from the uninterrupted reference on the restored
        member: the switch is the write of ``admin/layout``, at offset ``switch`` from the
        revision before the command. After the switch: hold at that write. Before it: the
        seeded k, at most ``switch - 1`` (the last copy batch), so the hold is always on the
        right side."""
        member = hold_tool.EtcdRevision(
            hold_tool.upstreams_of(restored), self.op.env["KNOTREL_CLUSTER_ETCD_CA_FILE"],
            self.op.env["KNOTREL_OPERATOR_ETCD_CERT_FILE"],
            self.op.env["KNOTREL_OPERATOR_ETCD_KEY_FILE"], root_password=h.ROOT_PASSWORD)
        switched = member.mod_revision(0, "/knotrel/admin/layout")
        if switched is None or switched <= before:
            raise h.InfrastructureFailure("the uninterrupted run wrote no switch")
        reference["switch"] = switched - before
        reference["seeded_k"] = seeded
        if interrupt == "run-after-switch":
            return reference["switch"]
        return min(seeded, reference["switch"] - 1)

    def held_kill(self, args: Sequence[str], start: int, target: int,
                  kill: Dict[str, Any]) -> subprocess.Popen:
        """The held kill (the last write, and the ``run`` points around the switch): the
        command runs through ``l2q_hold`` proxies that hold back
        the answer once a member's revision is ``start + target``, and is killed while it
        waits. Records the revision at the hold, the time from hold to kill, and the revision
        once the command is gone (``no_later_write`` when it is still the target)."""
        endpoints = self.op.env["KNOTREL_CLUSTER_ETCD_ENDPOINTS"]
        upstreams = hold_tool.upstreams_of(endpoints)
        revision = hold_tool.EtcdRevision(
            upstreams, self.op.env["KNOTREL_CLUSTER_ETCD_CA_FILE"],
            self.op.env["KNOTREL_OPERATOR_ETCD_CERT_FILE"],
            self.op.env["KNOTREL_OPERATOR_ETCD_KEY_FILE"], root_password=h.ROOT_PASSWORD)
        with hold_tool.AnswerHold(upstreams, revision, start + target) as answers:
            try:
                proc, out = hold_tool.hold_and_kill(
                    answers, lambda: self.op.popen(*args, endpoints=answers.endpoints()),
                    STEP_LIMIT_S)
            except TimeoutError as error:
                raise h.InfrastructureFailure(str(error)) from error
        record = out.pop("record")
        kill.update(out, hold=record)
        if out["held"]:
            kill["killed_at_revision"] = record["revision"]
        kill["revision_after"] = self.revision()
        kill["no_later_write"] = kill["revision_after"] == start + target
        return proc

    def interrupted(self, args: Sequence[str], interrupt: str, expected_txns: int
                    ) -> Tuple[Dict[str, Any], Dict[str, str]]:
        """Runs one operator command, killed with SIGKILL at the seeded point, then again; the
        same command also runs uninterrupted on a member restored from a snapshot taken just
        before. The gate passes when both runs end in the same state; it is INCONCLUSIVE when
        the command finished before the kill, or the kill landed on the wrong side of the
        switch (the point was not tested). Returns the kill record and the rerun's lines."""
        self.etcd.hook("restore.sh")
        restored = f"https://127.0.0.1:{self.args.base_port + 9}"
        target = kill_target(interrupt, self.args.seed, expected_txns)
        last_write = self.args.kill_at == "last-write"
        at_switch = interrupt in ("run-before-switch", "run-after-switch")
        held = last_write or at_switch
        uninterrupted: Optional[Tuple[int, Dict[str, str]]] = None
        reference: Dict[str, Any] = {}
        if held:
            # The same command uninterrupted on the restored member first: its writes, counted
            # by the revision `status` prints, give the point.
            _, before, _ = self.op.run("upgrade-layout", "status", endpoints=restored)
            code_there, _, _ = self.op.run(*args, endpoints=restored, expect=None)
            _, there, _ = self.op.run("upgrade-layout", "status", endpoints=restored)
            uninterrupted = (code_there, there)
            writes = int(there["revision"]) - int(before["revision"])
            reference = {"writes": writes}
            if last_write:
                target = writes
            else:
                target = self.switch_target(interrupt, target, int(before["revision"]),
                                            restored, reference)
            if target < 1:
                raise h.InfrastructureFailure(f"{' '.join(args)}: no point to hold at "
                                              f"({reference})")
        start = self.revision()
        kill = {"interrupt": interrupt, "kill_at": self.args.kill_at, "target_revisions": target,
                "start_revision": start}
        if reference:
            kill["reference"] = reference
        if held:
            proc = self.held_kill(args, start, target, kill)
        else:
            kill["slice_s"] = SLICE_S
            proc = self.op.popen(*args)
            kill.update(self.step_until(proc, interrupt, start, target))
        proc.communicate(timeout=60)
        kill["exit"] = proc.returncode
        # Interrupted means ended by the kill; a process that finished first was not.
        kill["killed"] = proc.returncode == -signal.SIGKILL
        kill["interrupted"] = kill["killed"]
        kill["after_kill"] = self.switch_state()
        where = kill["after_kill"]
        kill["point_ok"] = (
            (where["layout_key"] and where["stage"] == "switched")
            if interrupt == "run-after-switch" else
            (not where["layout_key"]) if interrupt == "run-before-switch" else True)
        if held:
            # held at its point: every write up to it landed before the kill, and none after it
            kill["point_ok"] = bool(kill["point_ok"]
                                    and kill.get("killed_at_revision", start) - start >= target
                                    and kill.get("no_later_write", False))
        if interrupt == "run-after-switch" and kill["killed"]:
            self.early_node("switched")
        code, rerun, _ = self.op.run(*args, expect=None)
        _, here, _ = self.op.run("upgrade-layout", "status")
        if uninterrupted is None:
            code_there, _, _ = self.op.run(*args, endpoints=restored, expect=None)
            _, there, _ = self.op.run("upgrade-layout", "status", endpoints=restored)
        else:
            code_there, there = uninterrupted
        ok: Optional[bool] = (code == 0 and code_there == 0
                              and state_digest(here) == state_digest(there))
        if ok and not (kill["interrupted"] and kill["point_ok"]):
            ok = None                          # the run did not test the interruption
        if not (kill["interrupted"] and kill["point_ok"]):
            self.untested = True
        self.gate(f"rerun after {interrupt}", ok,
                  {"kill": kill, "rerun_exit": code, "uninterrupted_exit": code_there,
                   "here": here, "uninterrupted": there})
        return kill, rerun

    def early_node(self, phase: str) -> None:
        """A node started now must not serve: no ``/ready/cluster`` 200, no 200 for an
        owner-only read of a graph it owned, and no write under ``/knotrel/`` (the prefix
        digest is the same before and after, so the interrupted run's comparison stays
        valid)."""
        name = NODES[0]
        digest_before = self.prefix_digest()
        node = self.node(name, self.args.server_bin, h.layout2_env(
            self.passwords[name], self.keys[name][0] if name in self.keys else None))
        cat_owner_graph = self.n1_graph
        deadline = time.monotonic() + 15
        served = False
        while time.monotonic() < deadline and node.running():
            if (h.ready_cluster(node)[0] == 200 or
                    node.try_req("GET", f"/v1/graphs/{cat_owner_graph}/stats")[0] == 200):
                served = True
                break
            time.sleep(0.2)
        node.stop()
        unchanged = self.prefix_digest() == digest_before
        self.gate(f"early node does not serve ({phase})", not served and unchanged,
                  {"node": name, "graph": cat_owner_graph, "served": served,
                   "store_unchanged": unchanged,
                   "exited": node.proc.returncode if node.proc else None})

    def verified_backup(self, digest: str, what: str) -> None:
        out = self.etcd.hook("restore.sh")
        restored = f"https://127.0.0.1:{self.args.base_port + 9}"
        _, lines, _ = self.op.run("upgrade-layout", "status", endpoints=restored)
        self.gate(f"backup digest ({what})", lines.get("backup_digest") == digest,
                  {"printed": digest, "restored": lines.get("backup_digest"), "hook": out[-300:]})

    def start_layout2(self) -> None:
        for name in NODES:
            self.node(name, self.args.server_bin,
                      h.layout2_env(self.passwords[name], self.keys[name][0]))
        for name in NODES:
            self.nodes[name].wait("/ready/cluster", 200, timeout=180)

    def start_layout1(self) -> None:
        for name in NODES:
            self.node(name, self.args.server_bin, h.layout2_env(self.passwords[name], None))
        for name in NODES:
            self.nodes[name].wait("/ready", 200, timeout=180)

    def check_after(self, before: Dict[str, Dict[str, Any]], layout: int) -> None:
        ok, detail = self.serving(self.graphs)
        self.gate(f"serve on layout {layout}", ok, detail)
        after = self.catalog()
        wrong = []
        for gid, row in before.items():
            now = after.get(gid)
            want_epoch = row["epoch"] + 1 if layout == 2 else None
            if (now is None or now["owner"] != row["owner"] or now["tenant"] != row["tenant"]
                    or (want_epoch is not None and now["epoch"] != want_epoch)):
                wrong.append({"graph": gid, "before": row, "after": now})
        self.gate(f"catalog carried (layout {layout})", not wrong,
                  {"graphs": len(before), "wrong": wrong[:10], "wrong_count": len(wrong)})
        cat = after
        bad = []
        for gid in self.data:
            try:
                self.st.gate(self.nodes[cat[gid]["owner"]], gid, self.models[gid], f"L6 {gid}")
            except Exception as failure:
                if type(failure).__name__ != "GateFailure":
                    raise
                bad.append({"graph": gid, "error": str(failure)[:300]})
        self.gate(f"data graphs match the oracle (layout {layout})", not bad, {"bad": bad})

    def node_flags(self) -> List[str]:
        out = []
        for name in NODES:
            out += ["--node", f"{name}={self.keys[name][1]}"]
        return out

    def run(self) -> str:
        self.etcd.start()
        self.layout1_with_v170()
        self.rolling_upgrade()
        self.auth_on()
        # The last rolling restart re-claims every graph; E is read once all serve again.
        ok, detail = self.serving(self.graphs)
        self.gate("serve with authentication on (password)", ok, detail)
        before = self.catalog()
        self.ev.json("catalog-before.json", before)
        self.n1_graph = next((g for g, row in sorted(before.items()) if row["owner"] == NODES[0]),
                             self.graphs[0])
        self.stop_all()
        status = self.wait_unleased()
        self.ev.json("status-before.json", status)
        for name in NODES:
            self.keys[name] = self.op.key(name)
        flags = self.node_flags()
        interrupt = self.args.interrupt
        self.op.run("upgrade-layout", "prepare", *flags, "--dry-run")
        t0 = time.monotonic()
        if interrupt == "prepare":
            _, lines = self.interrupted(["upgrade-layout", "prepare", *flags, "--yes"],
                                        interrupt, 1)
            if "backup_digest" not in lines:
                return self.finish()
        else:
            _, lines, _ = self.op.run("upgrade-layout", "prepare", *flags, "--yes")
        self.durations["prepare_s"] = time.monotonic() - t0
        digest = lines["backup_digest"]
        self.verified_backup(digest, "after prepare")
        self.early_node("frozen")
        if self.args.path == "abort":
            self.op.run("upgrade-layout", "abort", "--dry-run")
            if interrupt == "abort":
                self.interrupted(["upgrade-layout", "abort", "--yes"], interrupt, 1)
            else:
                self.op.run("upgrade-layout", "abort", "--yes")
            self.start_layout1()
            self.check_after(before, 1)
            return self.finish()
        _, dry, _ = self.op.run("upgrade-layout", "run", *flags, "--backup-digest", digest,
                                "--dry-run")
        keys = int(dry.get("layout2_keys_to_write", "100").split()[0])  # "211 of 211"
        run_args = ["upgrade-layout", "run", *flags, "--backup-digest", digest, "--yes"]
        t0 = time.monotonic()
        if interrupt in ("run-before-switch", "run-after-switch"):
            self.interrupted(run_args, interrupt, max(1, keys // 100))
        else:
            self.op.run(*run_args)
        self.durations["run_s"] = time.monotonic() - t0
        if self.args.path == "rollback":
            self.op.run("upgrade-layout", "rollback", "--dry-run")
            if interrupt == "rollback":
                self.interrupted(["upgrade-layout", "rollback", "--yes"], interrupt, 1)
            else:
                self.op.run("upgrade-layout", "rollback", "--yes")
            self.start_layout1()
            self.check_after(before, 1)
            return self.finish()
        self.start_layout2()
        self.check_after(before, 2)
        self.stop_all()
        self.wait_unleased()
        _, now, _ = self.op.run("upgrade-layout", "status")
        second = now["backup_digest"]
        self.verified_backup(second, "before finalize")
        fin = ["upgrade-layout", "finalize", "--backup-digest", second, "--yes"]
        if interrupt == "finalize":
            self.interrupted(fin, interrupt, 1)
        else:
            self.op.run(*fin)
        self.start_layout2()
        ok, detail = self.serving(self.graphs)
        self.gate("serve after finalize", ok, detail)
        return self.finish()

    def finish(self) -> str:
        words = {g["verdict"] for g in self.gates}
        word = "FAIL" if "FAIL" in words else ("INCONCLUSIVE" if "INCONCLUSIVE" in words
                                               else "PASS")
        self.ev.json("gates.json", {"verdict": word, "gates": self.gates})
        self.ev.json("record.json", {
            "schema": "l2q-l6-record-1", "etcd": self.args.etcd, "graphs": self.args.graphs,
            "path": self.args.path, "interrupt": self.args.interrupt, "seed": self.args.seed,
            "profile": self.args.profile, "preparatory": self.args.profile != "full",
            "timeline_ns": self.timeline, "durations_s": self.durations,
            "operator_runs": self.op.runs})
        return word

    def teardown(self) -> None:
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
    p.add_argument("--v170-bin", required=True, type=lambda v: confined_executable(v, "--v170-bin"))
    p.add_argument("--server-bin", required=True,
                   type=lambda v: confined_executable(v, "--server-bin"))
    p.add_argument("--knotrel-dir", required=True,
                   type=lambda v: confined_directory(v, "--knotrel-dir"))
    p.add_argument("--out", required=True, type=lambda v: confined(v, "--out"))
    p.add_argument("--etcd", choices=sorted(h.ETCD_IMAGES), default="v3.6.5")
    p.add_argument("--graphs", type=int, choices=(100, 1000, 10000), default=1000)
    p.add_argument("--path", choices=("finalize", "rollback", "abort"), default="finalize")
    p.add_argument("--interrupt", choices=INTERRUPTS, default="none")
    p.add_argument("--seed", type=int)
    p.add_argument("--kill-at", choices=KILL_AT, default="first-write")
    p.add_argument("--profile", choices=sorted(PROFILES), default="full")
    p.add_argument("--base-port", type=int, default=25980)
    args = p.parse_args(argv)
    problem = check_args(args)
    if problem:
        p.error(problem)
    if args.graphs == 100 and args.profile != "smoke":
        p.error("--graphs 100 is for --profile smoke only")
    if args.out.exists() and any(args.out.iterdir()):
        p.error("--out must be empty")
    return args


def attempt(args: argparse.Namespace) -> Tuple[str, bool]:
    """One run; returns its word (or the failure class) and whether it left its interruption
    untested (the command finished before the kill, or the kill landed on the wrong side of
    the switch)."""
    run = Upgrade(args)
    try:
        word = run.run()
    except h.InfrastructureFailure as failure:
        print(f"infrastructure failure: {failure}", file=sys.stderr)
        run.ev.json("status.json", {"status": "infrastructure failure", "reason": str(failure)})
        return "INFRASTRUCTURE", False
    except Exception as failure:  # a driver error, never a verdict
        print(f"driver error: {type(failure).__name__}: {failure}", file=sys.stderr)
        run.ev.json("status.json", {"status": "driver error",
                                    "reason": f"{type(failure).__name__}: {failure}"})
        return "DRIVER", False
    finally:
        run.teardown()
    return word, run.untested


def main(argv: Optional[List[str]] = None) -> int:
    args = parse(argv)
    tries: List[Dict[str, Any]] = []
    out = args.out
    for n in range(1, (MAX_TRIES if args.interrupt != "none" else 1) + 1):
        one = argparse.Namespace(**vars(args))
        if args.interrupt != "none":
            one.out = out / f"try-{n}"
            one.seed = args.seed * 10 + n - 1 if n > 1 else args.seed
        word, missed = attempt(one)
        tries.append({"try": n, "out": str(one.out), "seed": one.seed, "word": word,
                      "interruption_untested": missed})
        # Only a run that did not test the interruption is repeated; a FAIL never is.
        if not (word == "INCONCLUSIVE" and missed):
            break
    if args.interrupt != "none":
        (out / "tries.json").write_text(json.dumps(tries, indent=2) + "\n")
    word = tries[-1]["word"]
    if word in ("INFRASTRUCTURE", "DRIVER"):
        return {"INFRASTRUCTURE": 1, "DRIVER": 5}[word]
    print(json.dumps({"block": "L6", "path": args.path, "interrupt": args.interrupt,
                      "etcd": args.etcd, "graphs": args.graphs, "verdict": word,
                      "tries": len(tries)}))
    return {"PASS": 0, "FAIL": 3, "INCONCLUSIVE": 4}[word]


if __name__ == "__main__":
    sys.exit(main())
