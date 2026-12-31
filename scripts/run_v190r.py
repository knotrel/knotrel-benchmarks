"""Driver of the v1.9.0 replication campaign (plan: ``results/v1.9.0-replication/PLAN.md``).

    python3 scripts/run_v190r.py --settings results/v1.9.0-replication/settings.json \\
        --server-bin KNOTREL_1_9 --baseline-bin KNOTREL_1_8 --cluster-probe-bin PROBE \\
        --knotrel-dir CHECKOUT --out EVIDENCE [--etcd v3.6.5] [--only main,single,...]

The settings and their seed fix the whole schedule: the same file gives the same runs in the
same order. The kinds of run, and the plan's cells they give:

* ``main`` (C1, C2, C3, C5, C6): one new cluster and one graph in one configuration; every
  load of C1 in a drawn order, then the reads of C2. After each load its edges are cut, so
  every load starts from the same graph, and every acknowledged link is checked on the way.
* ``single`` (C10): the same loads on one node without a cluster, 1.8.0 or 1.9.0. The two
  versions alternate, and which one goes first alternates as well.
* ``copy`` (C4): replication turned on under C1's middle rate.
* ``promotion`` (C7): owner killed, replica promoted, every acknowledged write looked up. For
  ``leader-1``, in every second repetition the replica is paused for 0.2 s before the kill, so
  that there are writes to lose. For ``sync-1`` the old owner starts again right after the
  promotion: its second copy is the only one that lets the graph take writes. In the other
  configurations it stays away until the first write.
* ``move`` (C8): the graph moves while clients write.
* ``drain`` (C9): the replicas of a drained node move elsewhere.

Each run appends one line to ``runs.jsonl``. A run that could not be set up or driven is
recorded with its error and repeated at most twice; a failed check is a result and is never
repeated. Started again on the same ``--out``, the driver goes on after the last recorded run.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import random
import signal
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional, Sequence

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cli_paths  # noqa: E402
import host_memory  # noqa: E402
import l2q_cluster as h  # noqa: E402
import v190r_lab as lab  # noqa: E402

KINDS = ("main", "single", "copy", "promotion", "move", "drain")
ATTEMPTS = 3
PAUSE_S = 0.2


# --- The schedule ---------------------------------------------------------------------------

def loads(settings: Dict[str, Any]) -> List[Dict[str, Any]]:
    """The loads of C1: three rates and two closed loops, for single writes and batches."""
    out = []
    for batch in (1, 64):
        for level, rate in zip(("low", "middle", "high"), settings["rates"][str(batch)]):
            out.append({"name": f"b{batch}-{level}", "batch": batch, "rate": rate,
                        "writers": settings["writers"]})
        for clients in (1, 16):
            out.append({"name": f"b{batch}-loop{clients}", "batch": batch, "rate": None,
                        "writers": clients})
    return out


def schedule(settings: Dict[str, Any], kinds: Sequence[str] = KINDS) -> List[Dict[str, Any]]:
    """Every run of the campaign, in order. Each kind draws from its own seed, so leaving a
    kind out does not change the others."""
    out: List[Dict[str, Any]] = []

    def add(kind: str, rng: random.Random, **values: Any) -> None:
        name = "-".join([kind] + [str(value) for value in values.values()])
        out.append({"id": name, "kind": kind, "seed": rng.randrange(1, 2 ** 31), **values})
    for kind in kinds:
        rng = random.Random(f"{settings['seed']}-{kind}")
        replicated = [name for name, setting in lab.CONFIGS.items() if setting]
        blocks = settings[{"copy": "copy_runs", "promotion": "blocks", "move": "blocks",
                           "drain": "drain_runs"}.get(kind, "runs")]
        for run in range(1, blocks + 1):
            if kind == "drain":
                add(kind, rng, run=run)
                continue
            for size in settings["sizes"]:
                if kind == "single":
                    pair = ["1.8.0", "1.9.0"]
                    for version in pair if run % 2 else reversed(pair):
                        add(kind, rng, size=size, version=version, run=run)
                    continue
                names = replicated if kind in ("copy", "promotion") else list(lab.CONFIGS)
                rng.shuffle(names)
                for config in names:
                    add(kind, rng, size=size, config=config, run=run)
    return out


# --- Loads ----------------------------------------------------------------------------------

def rows(path: Path) -> Iterator[Dict[str, str]]:
    """The calls of a request log of cluster-probe."""
    with path.open() as handle:
        yield from csv.DictReader(handle)


class Campaign:
    def __init__(self, args: argparse.Namespace, settings: Dict[str, Any]) -> None:
        self.args, self.s = args, settings
        self.ev = h.Evidence(args.out)
        self.lab = lab.Lab(self.ev, args.server_bin, args.cluster_probe_bin, args.knotrel_dir,
                           args.etcd, args.base_port, "knotrel-v190r")
        self.lab.settings_env = {
            "KNOTREL_MEMORY_BUDGET": str(settings["memory_budget"]),
            "KNOTREL_CLUSTER_CUTOVER_TIMEOUT_MS": str(settings["cutover_timeout_ms"]),
            # C9 needs more graphs than a tenant may have by default.
            "KNOTREL_TENANT_MAX_GRAPHS": str(max(100, 2 * settings["drain_graphs"]))}
        self.scratch = self.ev.root / "load"

    def probe(self, nodes: Sequence[h.Node], graph: str, n: int, load: Dict[str, Any], seed: int,
              seconds: float, read_rate: Optional[float] = None) -> subprocess.Popen:
        self.scratch.mkdir(exist_ok=True)
        for name in ("ack.jsonl", "requests.csv", "stop"):
            (self.scratch / name).unlink(missing_ok=True)
        argv = [str(self.args.cluster_probe_bin), "load",
                "--nodes", ",".join(node.url for node in nodes), "--graphs", graph,
                "--n", str(n), "--seed", str(seed), "--graph-seed", str(lab.GRAPH_SEED),
                "--duration-s", str(seconds), "--warmup-s", str(self.s["warmup_s"]),
                "--writers", str(load["writers"]), "--batch", str(load["batch"]),
                "--ack-log", str(self.scratch / "ack.jsonl"),
                "--request-log", str(self.scratch / "requests.csv"),
                "--stop-file", str(self.scratch / "stop")]
        if load["rate"]:
            argv += ["--write-rate", str(load["rate"])]
        if read_rate:
            argv += ["--readers", str(self.s["readers"]), "--read-batch", "1",
                     "--read-rate", str(read_rate)]
        self.ev.command(argv, note=f"load {load['name']}")
        return subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

    def summary(self, process: subprocess.Popen, timeout: float) -> Dict[str, Any]:
        try:
            out, error = process.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            process.kill()
            process.communicate()
            raise lab.Failure("cluster-probe did not end") from None
        if process.returncode != 0:
            raise lab.Failure(f"cluster-probe: {process.returncode} {error[-500:]}")
        return json.loads(out.strip().splitlines()[-1])

    def measured(self, nodes: Sequence[h.Node], owner: h.Node, graph: str, n: int,
                 load: Dict[str, Any], seed: int, lag: bool = False,
                 read_rate: Optional[float] = None) -> Dict[str, Any]:
        """One load, the counters around it, and the check and removal of its writes."""
        seconds = self.s["warmup_s"] + self.s["seconds"]
        ordered = [owner] + [node for node in nodes if node is not owner]
        sampler = lab.LagSampler(owner, graph) if lag else None
        links = lab.InternalBytes(nodes) if len(nodes) > 1 else None
        before = {node.name: lab.usage(node.pid) for node in nodes}
        for thread in (sampler, links):
            if thread:
                thread.start()
        summary = self.summary(self.probe(ordered, graph, n, load, seed, seconds, read_rate),
                               seconds + 90)
        after = {node.name: lab.usage(node.pid) for node in nodes}
        out = {"load": load, "seed": seed, "summary": summary,
               "usage": {name: {key: after[name][key] - before[name][key]
                                for key in ("cpu_s", "disk_written")} for name in after}}
        if links:
            out["internal_bytes"] = links.finish()
        if sampler:
            out["lag"] = sampler.finish()
        out["check"] = lab.undo(owner, graph, self.scratch / "ack.jsonl")
        late = [kind["send_late_ns"]["p99"] / 1e6 for kind in summary["kinds"].values()
                if kind["send_late_ns"]["n"]]
        out["late"] = max(late, default=0.0) > self.s["max_send_late_p99_ms"]
        return out

    # The kinds of run.
    def main(self, run: Dict[str, Any]) -> Dict[str, Any]:
        n, replicated = run["size"], run["config"] != "none"
        self.lab.fresh()
        graph = self.lab.loaded(n)
        self.lab.replicate(graph, run["config"])
        owner, nodes = self.lab.owner(graph), list(self.lab.nodes.values())
        rng = random.Random(run["seed"])
        out: Dict[str, Any] = {"loads": []}
        plan = loads(self.s)
        rng.shuffle(plan)
        for load in plan:
            out["loads"].append(self.measured(nodes, owner, graph, n, load,
                                              rng.randrange(1, 2 ** 31), lag=replicated))
        # C5 before C2, whose reads could change what is in memory.
        members = self.lab.in_sync(graph) if replicated else {owner.name}
        out["nodes"] = {node.name: {
            "role": "owner" if node is owner else "replica" if node.name in members else "empty",
            "accounted": lab.accounted(node), "data_bytes": lab.tree_bytes(node.data),
            **{key: lab.usage(node.pid)[key] for key in ("resident", "footprint")}}
            for node in nodes}
        middle = next(load for load in plan if load["name"] == "b1-middle")
        out["reads"] = self.measured(nodes, owner, graph, n, {**middle, "name": "reads"},
                                     rng.randrange(1, 2 ** 31), read_rate=self.s["read_rate"])
        return out

    def single(self, run: Dict[str, Any]) -> Dict[str, Any]:
        binary = self.args.server_bin if run["version"] == "1.9.0" else self.args.baseline_bin
        node = self.lab.alone(binary)
        n = run["size"]
        graph = self.lab.loaded(n)
        plan = loads(self.s)
        # Both versions of a pair get the same order and the same writes.
        rng = random.Random(f"{self.s['seed']}-{n}-{run['run']}")
        rng.shuffle(plan)
        return {"loads": [self.measured([node], node, graph, n, load, rng.randrange(1, 2 ** 31))
                          for load in plan]}

    def copy(self, run: Dict[str, Any]) -> Dict[str, Any]:
        n = run["size"]
        self.lab.fresh()
        graph = self.lab.loaded(n)
        owner, nodes = self.lab.owner(graph), list(self.lab.nodes.values())
        middle = next(load for load in loads(self.s) if load["name"] == "b1-middle")
        process = self.probe([owner] + [x for x in nodes if x is not owner], graph, n, middle,
                             run["seed"], 600)
        time.sleep(self.s["warmup_s"] + 2)
        times = self.lab.replicate(graph, run["config"])
        time.sleep(1)
        (self.scratch / "stop").touch()
        summary = self.summary(process, 60)
        during: Dict[str, List[float]] = {}
        for row in rows(self.scratch / "requests.csv"):
            if times["t_request_ns"] <= int(row["t_start_ns"]) < times["t_in_sync_ns"]:
                during.setdefault(row["class"], []).append(int(row["lat_ns"]) / 1e6)
        members = self.lab.in_sync(graph)
        copied = [lab.tree_bytes(node.data) for node in nodes
                  if node.name in members and node is not owner]
        return {"times": times, "copied_bytes": copied, "summary": summary,
                "copy_ms": (times["t_in_sync_ns"] - times["t_request_ns"]) / 1e6,
                "during_ms": {name: lab.describe(values) for name, values in during.items()},
                "check": lab.undo(owner, graph, self.scratch / "ack.jsonl")}

    def promotion(self, run: Dict[str, Any]) -> Dict[str, Any]:
        graph, pairs, base = self.recovery(run)
        rng = random.Random(run["seed"])
        lossy = run["config"] == "leader-1"
        out = []
        for index in range(self.s["repetitions"]):
            old = self.lab.owner(graph)
            to = self.lab.nodes[rng.choice(sorted(self.lab.in_sync(graph) - {old.name}))]
            nodes = [old] + [x for x in self.lab.nodes.values() if x is not old]
            paused = lossy and index % 2 == 1
            writers = self.writers(nodes, graph, pairs, base, f"{run['seed']}-{index}")
            time.sleep(1.0)
            if paused:
                to.send(signal.SIGSTOP)
                time.sleep(PAUSE_S)
            t_kill = old.send(signal.SIGKILL)
            old.stop(signal.SIGKILL)
            if paused:
                to.send(signal.SIGCONT)
            promoted = self.lab.promote(graph, to, lossy)
            if run["config"] == "sync-1":
                old.spawn()
            first = lab.until("a write after the promotion", lambda: writers.first_ack(
                to.name, promoted["t_request_ns"]), 90)
            time.sleep(0.5)
            log = writers.stop()
            acked = [record["pair"] for record in log if record["acked"]]
            there = lab.present(to, graph, base, acked)
            missing = sorted(set(acked) - there)
            if not old.running():
                old.spawn()
            old.wait("/ready/cluster", 200)
            self.lab.wait_in_sync(graph, run["config"])
            reported = self.reported(old, len(missing))
            sent = [record["pair"] for record in log]
            self.cut(to, graph, base, sorted(lab.present(to, graph, base, sent)))
            self.lab.wait_in_sync(graph, run["config"])
            out.append({"from": old.name, "to": to.name, "paused": paused, "t_kill_ns": t_kill,
                        **promoted, "t_first_ack_ns": first, "acked": len(acked),
                        "acked_before_kill": sum(1 for r in log if r["acked"]
                                                 and r["t_ack_ns"] <= t_kill),
                        # Written by the old owner perhaps, but never acknowledged by it.
                        "unanswered_at_kill": sum(1 for r in log if r["t_send_ns"] <= t_kill
                                                  < r.get("t_ack_ns", t_kill + 1)),
                        "missing": len(missing), "reported": reported,
                        "ms": (first - promoted["t_request_ns"]) / 1e6,
                        "from_kill_ms": (first - t_kill) / 1e6})
        return {"repetitions": out}

    def move(self, run: Dict[str, Any]) -> Dict[str, Any]:
        graph, pairs, base = self.recovery(run)
        rng = random.Random(run["seed"])
        out = []
        for index in range(self.s["repetitions"]):
            old = self.lab.owner(graph)
            others = self.lab.in_sync(graph) if run["config"] != "none" else set(lab.NODES)
            to = self.lab.nodes[rng.choice(sorted(others - {old.name}))]
            nodes = [old] + [x for x in self.lab.nodes.values() if x is not old]
            writers = self.writers(nodes, graph, pairs, base, f"{run['seed']}-{index}")
            time.sleep(0.5)
            body = json.dumps({"destination": to.name}).encode()
            t_request = time.time_ns()
            status, _, reply = old.req("POST", f"/v1/cluster/graphs/{graph}/move", body)
            if status != 202:
                raise lab.Failure(f"move: {status} {reply}")
            first = lab.until("a write after the move", lambda: writers.first_ack(
                to.name, t_request), 120)
            time.sleep(0.5)
            log = writers.stop()
            last = max(r["t_ack_ns"] for r in log if r["acked"] and r["node"] == old.name)
            acked = [record["pair"] for record in log if record["acked"]]
            there = lab.present(to, graph, base, acked)
            self.lab.wait_in_sync(graph, run["config"])
            self.cut(to, graph, base, sorted(there))
            out.append({"from": old.name, "to": to.name, "t_request_ns": t_request,
                        "t_last_ack_ns": last, "t_first_ack_ns": first, "acked": len(acked),
                        "missing": len(set(acked) - there), "ms": (first - last) / 1e6,
                        "from_request_ms": (first - t_request) / 1e6})
        return {"repetitions": out}

    def drain(self, run: Dict[str, Any]) -> Dict[str, Any]:
        self.lab.fresh()
        n = self.s["drain_graph_nodes"]
        graphs = [self.lab.loaded(n) for _ in range(self.s["drain_graphs"])]
        for graph in graphs:
            self.lab.replicate(graph, "sync-1", wait=False)
        for graph in graphs:
            self.lab.wait_in_sync(graph, "sync-1")
        held = {graph: self.lab.in_sync(graph) for graph in graphs}
        owner = self.lab.owner(graphs[0]).name
        # The node with the most replicas.
        name = max((x for x in lab.NODES if x != owner),
                   key=lambda x: sum(x in members for members in held.values()))
        moved = [graph for graph in graphs if name in held[graph]]
        t_request = time.time_ns()
        status, _, reply = self.lab.nodes[name].req("POST", f"/v1/cluster/nodes/{name}/drain")
        if status != 202:
            raise lab.Failure(f"drain: {status} {reply}")
        left = list(moved)

        def done() -> bool:
            while left:
                members = self.lab.in_sync(left[-1])
                if name in members or len(members) != 2:
                    return False
                left.pop()
            return True
        lab.until("the drained node has no replica", done, 600, 0.05)
        t_done = time.time_ns()
        return {"drained": name, "replicas_moved": len(moved), "t_request_ns": t_request, "t_done_ns": t_done,
                "ms": (t_done - t_request) / 1e6,
                "data_bytes": {x.name: lab.tree_bytes(x.data) for x in self.lab.nodes.values()}}

    # Parts of the recovery runs.
    def recovery(self, run: Dict[str, Any]) -> Any:
        n = run["size"]
        self.lab.fresh()
        graph = self.lab.loaded(n)
        pairs = list(range(self.s["recovery_pairs"]))
        lab.add_vertices(self.lab.owner(graph), graph, n, pairs)
        self.lab.replicate(graph, run["config"])
        return graph, pairs, n

    def writers(self, nodes: Sequence[h.Node], graph: str, pairs: Sequence[int], base: int,
                tag: str) -> lab.Writers:
        return lab.Writers(nodes, graph, 0, pairs, base, self.s["recovery_writers"], tag)

    def cut(self, node: h.Node, graph: str, base: int, pairs: Sequence[int]) -> None:
        lab.batches(node, graph, [{"op": "cut", "source": str(base + 2 * pair),
                                   "target": str(base + 2 * pair + 1)} for pair in pairs])

    def reported(self, node: h.Node, expected: int) -> int:
        """The lost writes that the returned node reports. It is a new process, so its counter
        starts at 0; the count may appear a moment after the node is ready."""
        deadline = time.monotonic() + (20 if expected else 1)
        while True:
            value = int(h.metrics(node).get(lab.LOST, 0))
            if value or time.monotonic() > deadline:
                return value
            time.sleep(0.1)


# --- Running --------------------------------------------------------------------------------

def take_lock(out: Path) -> Path:
    """The host lock of the campaigns: one intensive run at a time on this machine."""
    lock = Path(os.environ.get("KNOTREL_QUAL_HOST_LOCK", str(h.HOST_LOCK)))
    try:
        lock.mkdir()
    except FileExistsError:
        raise SystemExit(f"{lock} is held: another run uses this machine") from None
    owner = {"pid": os.getpid(), "what": f"run_v190r {out}", "t": time.time()}
    (lock / "owner.json").write_text(json.dumps(owner))
    return lock


def free_lock(lock: Path) -> None:
    (lock / "owner.json").unlink(missing_ok=True)
    lock.rmdir()


def finished(path: Path) -> Dict[str, int]:
    """The runs that need no other attempt: recorded without an error, or out of attempts."""
    tries: Dict[str, int] = {}
    for record in h.read_jsonl(path):
        ended = "error" not in record
        tries[record["id"]] = ATTEMPTS if ended else tries.get(record["id"], 0) + 1
    return tries


def execute(campaign: Campaign, runs: Sequence[Dict[str, Any]], path: Path) -> int:
    tries, broken = finished(path), 0
    for run in runs:
        record: Dict[str, Any] = {"result": None}
        while tries.get(run["id"], 0) < ATTEMPTS:
            if h.free_gb(campaign.ev.root) < campaign.args.min_free_gb:
                raise SystemExit("too little free disk space: the campaign stops here")
            tries[run["id"]] = tries.get(run["id"], 0) + 1
            before = host_memory.snapshot_text(str(campaign.ev.root))
            record = {**run, "attempt": tries[run["id"]], "t_start_ns": time.time_ns()}
            try:
                record["result"] = getattr(campaign, run["kind"])(run)
                tries[run["id"]] = ATTEMPTS
            except (h.InfrastructureFailure, OSError, KeyError, subprocess.SubprocessError) as e:
                record["error"] = f"{type(e).__name__}: {e}"
            record["seconds"] = round((time.time_ns() - record["t_start_ns"]) / 1e9, 1)
            after = host_memory.snapshot_text(str(campaign.ev.root))
            record["host"] = host_memory.conformity(before, after)
            with path.open("a") as handle:
                handle.write(json.dumps(record, sort_keys=True) + "\n")
            print(f"{time.strftime('%H:%M:%S')} {run['id']} {record['seconds']} s "
                  f"{record.get('error', 'ok')}", flush=True)
            if "error" in record:
                campaign.lab.kill()
        broken += "error" in record
    return broken


def parse(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for name in ("settings", "server-bin", "baseline-bin", "cluster-probe-bin", "knotrel-dir",
                 "out"):
        parser.add_argument(f"--{name}", required=True,
                            type=lambda value, name=name: cli_paths.confined(value, name))
    parser.add_argument("--etcd", default="v3.6.5", choices=sorted(h.ETCD_IMAGES))
    parser.add_argument("--base-port", type=int, default=24960)
    parser.add_argument("--min-free-gb", type=float, default=10)
    parser.add_argument("--only", default=",".join(KINDS), type=lambda text: text.split(","))
    args = parser.parse_args(argv)
    if not set(args.only) <= set(KINDS):
        parser.error(f"--only takes some of {', '.join(KINDS)}")
    return args


def main(argv: Optional[List[str]] = None) -> int:
    args = parse(argv)
    settings = json.loads(args.settings.read_text())
    runs = schedule(settings, args.only)
    lock = take_lock(args.out)
    campaign = Campaign(args, settings)
    try:
        campaign.ev.json("settings.json", settings)
        campaign.ev.json("schedule.json", runs)
        campaign.ev.seed("campaign", settings["seed"])
        h.provenance(campaign.ev, args.knotrel_dir, {
            "knotrel-server": args.server_bin, "knotrel-server-1.8.0": args.baseline_bin,
            "cluster-probe": args.cluster_probe_bin}, sys.argv)
        campaign.lab.start()
        broken = execute(campaign, runs, campaign.ev.root / "runs.jsonl")
    finally:
        campaign.lab.close()
        free_lock(lock)
    campaign.ev.seal()
    return 1 if broken else 0


if __name__ == "__main__":
    sys.exit(main())
