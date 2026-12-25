#!/usr/bin/env python3
"""Block L7 of the v1.8.0 layout-2 qualification: the node limit and the start settings.

    run_l2q_l7.py --server-bin BIN --knotrel-dir DIR --out DIR [--base-port 26240]

Plan: ``results/v1.8.0-layout2-qualification/PLAN.md``, section 4, L7, on etcd 3.6.5 only,
read with the clarifications of the plan's L7–L9 section (not separately approved). Three etcd
clusters, one after another, each started by the candidate's ``scripts/etcd-layout2-check.sh``
(its ``KNOTREL_L2_MAX_TXN_OPS`` variables set the members' ``--max-txn-ops``; the driver checks
each member's flag with ``docker inspect`` and stops if a member runs another value):

1. **Members at 128.** ``cluster provision`` of ``n1`` to ``n41``: each exits 0 with
   ``limit: 41`` and ``members: <n>``, and has a ``warning:`` line exactly from ``n33`` (the
   plan's 80 %); ``n42`` is refused (exit 1, and the refusal names the limit, "at most 41 nodes"). Then ``n1`` starts and logs the guide's warning at
   80 % of the limit. Then each start the plan expects refused, with what its message must name
   (the guide's list, ``docs/cluster-deployment.md``, Starting a node on layout 2):

   * no signing key (``n1`` started without ``KNOTREL_CLUSTER_SIGNING_KEY_FILE``):
     ``KNOTREL_CLUSTER_SIGNING_KEY_FILE``;
   * a signing key not registered (``n2``, provisioned without ``--public-key``, started with a
     new key): the key id, ``KNOTREL_CLUSTER_SIGNING_KEY_FILE``, ``not registered`` and the step
     that registers it (``cluster provision n2`` with ``--public-key``);
   * ``KNOTREL_CLUSTER_ETCD_AUTH=none`` two ways: without a password file (the gate) and with
     it left set (the configuration refusal); both must exit and name the variable and
     ``password``; the gate's refusal must also name etcd's answer "user name is empty",
     ``KNOTREL_CLUSTER_ETCD_AUTH=none`` and ``KNOTREL_CLUSTER_ETCD_PASSWORD_FILE``;
   * a retired key (``n3``) and a revoked key (``n4``): the key id,
     ``KNOTREL_CLUSTER_SIGNING_KEY_FILE``, ``retired`` or ``revoked``, and what to do
     (``cluster generate-key``, ``cluster provision <node>`` with ``--public-key``). The key is
     registered by ``provision --public-key``; a second key is registered, then the first is
     put in its state with the operator tool's ``retire-key`` or ``revoke-key --yes``, and
     ``list-keys`` must then list it under that state (its own gate). A binary whose operator
     tool lacks ``list-keys``, ``retire-key`` or ``revoke-key`` (its ``help``) is a driver error:
     the candidate has them;
   * ``KNOTREL_CLUSTER_ETCD_AUTH=transition`` (``n1``): ``KNOTREL_CLUSTER_ETCD_AUTH=password``
     and ``transition``;
   * more nodes than the limit (``n1`` started with ``KNOTREL_CLUSTER_ETCD_MAX_TXN_OPS=64``,
     whose limit is 20, while 41 nodes are provisioned; the members accept 128, so the probe
     passes): the node count (``41 nodes``), the limit (``20``) and
     ``KNOTREL_CLUSTER_ETCD_MAX_TXN_OPS``.

   The guide's row "the node is not provisioned" is not checked: a node that is not
   provisioned has no etcd user, so etcd refuses it before the node can read the node list,
   and the operator tool cannot remove a provisioned node from the list.

2. **Members at 256**, operator and nodes with ``KNOTREL_CLUSTER_ETCD_MAX_TXN_OPS=256``:
   ``n1`` to ``n84`` provisioned (``limit: 84``, ``warning:`` exactly from ``n68``, 80 % by the
   guide), ``n85`` refused ("at most 84 nodes").

3. **One member at 64**, the two others at 128. The operator writes with
   ``KNOTREL_CLUSTER_ETCD_MAX_TXN_OPS=64`` (every writing command checks each member first, so
   it could not provision at 128; recorded); ``n1`` then starts at the default 128 and must
   refuse, naming that member's endpoint and ``KNOTREL_CLUSTER_ETCD_MAX_TXN_OPS``.

A refused start passes when the process exits by itself with a non-zero status within 60 s and
its log holds every expected fragment. ``gates.json`` holds one gate per check above; every
operator run and node log is kept. Exit 0 PASS, 3 FAIL, 1 infrastructure failure, 2 wrong
command line, 5 driver error.
"""

from __future__ import annotations

import argparse
import json
import shutil
import signal
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

sys.path.insert(0, str(Path(__file__).resolve().parent))
import l2q_cluster as h  # noqa: E402
from cli_paths import confined, confined_directory, confined_executable  # noqa: E402

ETCD = "v3.6.5"
#: --max-txn-ops: (node limit, first node with a warning line). 41 and 33 are the plan's; 84 is
#: the plan's and 68 is 80 % of 84 rounded up, as the guide sets the warning.
LIMITS = {128: (41, 33), 256: (84, 68)}
NODE_WARNING = "has reached 80 % of the node limit"
REFUSE_TIMEOUT_S = 60.0


def first_warning(limit: int) -> int:
    """The first node count with a warning: 80 % of ``limit``, rounded up (``5n >= 4 limit``).

    >>> first_warning(41), first_warning(84)
    (33, 68)
    """
    return -(-4 * limit // 5)


def provision_gate(runs: Sequence[Dict[str, Any]], limit: int, warn_from: int) -> Dict[str, Any]:
    """Provisions 1..limit: each exits 0 with ``limit`` and ``members`` right, and a
    ``warning:`` line exactly from ``warn_from``. ``runs`` are the operator runs in order."""
    problems = []
    for n, run in enumerate(runs, start=1):
        lines = h.parse_lines(run["stdout"])
        want_warn = n >= warn_from
        if run["exit"] != 0:
            problems.append(f"n{n}: exit {run['exit']}")
        elif lines.get("limit") != str(limit) or lines.get("members") != str(n):
            problems.append(f"n{n}: limit {lines.get('limit')} members {lines.get('members')}")
        elif ("warning" in lines) != want_warn:
            problems.append(f"n{n}: warning {'missing' if want_warn else 'early'}")
    if len(runs) != limit:
        problems.append(f"{len(runs)} provisions, not {limit}")
    return {"verdict": "FAIL" if problems else "PASS", "problems": problems,
            "warnings_from": next((n for n, r in enumerate(runs, 1)
                                   if "warning" in h.parse_lines(r["stdout"])), None)}


def refused_gate(exit_status: Optional[int], log: str, fragments: Sequence[str]) -> Dict[str, Any]:
    """A start refused as the guide says: the process exited by itself, non-zero, and its log
    names every fragment."""
    missing = [f for f in fragments if f not in log]
    exited = exit_status is not None and exit_status != 0
    return {"verdict": "PASS" if exited and not missing else "FAIL", "exit": exit_status,
            "missing": missing, "fragments": list(fragments)}


class Block:
    def __init__(self, args: argparse.Namespace) -> None:
        self.args = args
        self.ev = h.Evidence(args.out)
        h.provenance(self.ev, args.knotrel_dir, {"knotrel-server": args.server_bin}, sys.argv)
        self.gates: Dict[str, Dict[str, Any]] = {}
        self.record: Dict[str, Any] = {"schema": "l2q-l7-record-1", "etcd": ETCD,
                                       "deviations": [], "clusters": {}}
        self.etcd: Optional[h.Etcd] = None
        self.nodes: List[h.Node] = []

    # --- helpers ----------------------------------------------------------------------------

    def cluster(self, name: str, script_env: Dict[str, str], want: Dict[str, int],
                max_txn_ops: Optional[int]) -> h.Operator:
        self.stop_cluster()
        self.etcd = h.Etcd(self.ev, self.args.knotrel_dir, ETCD, self.args.base_port,
                           f"knotrel-l2q-l7-{name}", script_env, directory=f"etcd-{name}")
        self.etcd.start()
        flags = self.etcd.max_txn_ops()
        expected = {f"{self.etcd.id}-e{i}": v for i, v in want.items()}
        self.record["clusters"][name] = {"script_env": script_env, "members": flags}
        if flags != expected:
            raise h.InfrastructureFailure(
                f"members run --max-txn-ops {flags}, not {expected}: the candidate's "
                "etcd-layout2-check.sh must support KNOTREL_L2_MAX_TXN_OPS")
        root = self.etcd.enable_auth()
        op = h.Operator(self.ev, self.args.server_bin, self.etcd, root, max_txn_ops)
        op.run("init")
        return op

    def stop_cluster(self) -> None:
        for node in self.nodes:
            node.stop(signal.SIGKILL)
        self.nodes = []
        if self.etcd is not None:
            try:
                self.etcd.logs()
            finally:
                self.etcd.stop()
            self.etcd = None

    def key(self, op: h.Operator, name: str) -> Dict[str, Any]:
        path = self.ev.secrets / f"{name}-signing.pk8"
        if path.exists():
            path = self.ev.secrets / f"{name}-signing-{time.time_ns()}.pk8"
        _, lines, _ = op.run("generate-key", str(path))
        return {"path": path, "public_key": lines["public_key"], "kid": lines["kid"]}

    def node(self, name: str, password: Path, key: Optional[Path], tag: str,
             extra: Optional[Dict[str, str]] = None) -> h.Node:
        assert self.etcd is not None
        env = {**h.layout2_env(password, key), **(extra or {})}
        env = {k: v for k, v in env.items() if v is not None}   # None removes a variable
        node = h.Node(self.ev, self.args.server_bin, f"{name}-{tag}",
                      self.ev.root / "work" / f"data-{name}-{tag}", self.etcd.vars, env)
        node.env["KNOTREL_CLUSTER_NODE_ID"] = name
        self.nodes.append(node)
        return node.spawn()

    def refused(self, gate: str, node: h.Node, fragments: Sequence[str]) -> None:
        status = node.wait_exit(REFUSE_TIMEOUT_S)
        if status is None:
            node.stop(signal.SIGKILL)
        self.gates[gate] = refused_gate(status, node.tail(20000), fragments)

    def require_key_commands(self, op: h.Operator) -> None:
        """The candidate's operator tool has ``list-keys``, ``retire-key`` and ``revoke-key``
        (from its ``help``); without them L7 cannot put a key in a state, a driver error."""
        op.run("help", expect=None)
        usage = op.runs[-1]["stdout"] + op.runs[-1]["stderr"]
        missing = [c for c in ("list-keys", "retire-key", "revoke-key") if c not in usage]
        if missing:
            raise RuntimeError(f"the operator tool has no {', '.join(missing)}")

    def make_key_state(self, op: h.Operator, node: str, old: Dict[str, Any], state: str) -> None:
        """Puts ``node``'s key ``old`` (registered and active) in ``state`` as the guide does:
        a second key registered, then ``retire-key`` or ``revoke-key --yes`` of the old one;
        ``list-keys`` must then list the old key under ``state`` (a gate)."""
        new = self.key(op, f"{node}-second")
        op.provision(node, new["public_key"])
        command = "retire-key" if state == "retired" else "revoke-key"
        op.run(command, node, old["kid"], "--yes")
        _, lines, _ = op.run("list-keys", node)
        listed = lines.get(state, "").split(",")
        self.gates[f"128: list-keys shows {node}'s key {state}"] = {
            "verdict": "PASS" if old["kid"] in listed and new["kid"] in
            lines.get("active", "").split(",") else "FAIL",
            "kid": old["kid"], "list_keys": lines}

    def provision_all(self, op: h.Operator, count: int, keyed: Dict[str, Any]
                      ) -> Dict[str, Path]:
        passwords = {}
        first = len(op.runs)
        for n in range(1, count + 1):
            name = f"n{n}"
            public = keyed[name]["public_key"] if name in keyed else None
            passwords[name], _ = op.provision(name, public)
        self.provisions = [r for r in op.runs[first:] if r["args"][0] == "provision"]
        return passwords

    # --- the three clusters -----------------------------------------------------------------

    def at_128(self) -> None:
        op = self.cluster("128", {}, {1: 128, 2: 128, 3: 128}, None)
        limit, warn_from = LIMITS[128]
        keyed = {"n1": self.key(op, "n1")}
        passwords = self.provision_all(op, limit, keyed)
        self.gates["128: n1 to n41 provisioned, warning from n33"] = provision_gate(
            self.provisions, limit, warn_from)
        status, _, stderr = op.run("provision", f"n{limit + 1}", "--password-file",
                                   str(self.ev.secret(f"n{limit + 1}-etcd-password")), expect=None)
        want = "at most 41 nodes"           # the refusal names the node limit
        self.gates["128: n42 refused"] = {
            "verdict": "PASS" if status == 1 and want in stderr else "FAIL",
            "exit": status, "stderr": stderr.strip(), "names": want}

        n1 = self.node("n1", passwords["n1"], keyed["n1"]["path"], "warning")
        n1.wait("/ready/cluster", 200, timeout=120)
        deadline = time.monotonic() + 30
        while NODE_WARNING not in n1.tail(200000) and time.monotonic() < deadline:
            time.sleep(0.2)
        self.gates["128: n1 at 41 of 41 logs the 80 % warning"] = {
            "verdict": "PASS" if NODE_WARNING in n1.tail(200000) else "FAIL",
            "fragment": NODE_WARNING}
        n1.stop()

        node = self.node("n1", passwords["n1"], None, "no-key")
        self.refused("128: no signing key", node, ["KNOTREL_CLUSTER_SIGNING_KEY_FILE"])
        fresh = self.key(op, "n2")
        node = self.node("n2", passwords["n2"], fresh["path"], "unregistered")
        self.refused("128: key not registered", node,
                     [fresh["kid"], "KNOTREL_CLUSTER_SIGNING_KEY_FILE", "not registered",
                      "cluster provision n2", "--public-key"])
        self.require_key_commands(op)
        for name, state in (("n3", "retired"), ("n4", "revoked")):
            key = self.key(op, name)
            op.provision(name, key["public_key"])          # registers it, active
            self.make_key_state(op, name, key, state)
            node = self.node(name, passwords[name], key["path"], state)
            self.refused(f"128: key {state}", node,
                         [key["kid"], "KNOTREL_CLUSTER_SIGNING_KEY_FILE", state,
                          "cluster generate-key", f"cluster provision {name}", "--public-key"])
        node = self.node("n1", passwords["n1"], keyed["n1"]["path"], "auth-transition",
                         {"KNOTREL_CLUSTER_ETCD_AUTH": "transition"})
        self.refused("128: KNOTREL_CLUSTER_ETCD_AUTH=transition", node,
                     ["KNOTREL_CLUSTER_ETCD_AUTH=password", "transition"])
        # `none`, read two ways (plan section 14). The gate: no password file, as an operator
        # without authentication runs it; within REFUSE_TIMEOUT_S the node must exit and name
        # the variable and `password` (a node that only retries is a FAIL, its log kept).
        node = self.node("n1", passwords["n1"], keyed["n1"]["path"], "auth-none",
                         {"KNOTREL_CLUSTER_ETCD_AUTH": "none",
                          "KNOTREL_CLUSTER_ETCD_PASSWORD_FILE": None})
        self.refused("128: KNOTREL_CLUSTER_ETCD_AUTH=none, no password file", node,
                     ["KNOTREL_CLUSTER_ETCD_AUTH", "password", "user name is empty",
                      "KNOTREL_CLUSTER_ETCD_AUTH=none", "KNOTREL_CLUSTER_ETCD_PASSWORD_FILE"])
        # Also recorded and judged: `none` with the password file left set, which the
        # configuration refuses before any layout-2 check.
        node = self.node("n1", passwords["n1"], keyed["n1"]["path"], "auth-none-with-password",
                         {"KNOTREL_CLUSTER_ETCD_AUTH": "none"})
        self.refused("128: KNOTREL_CLUSTER_ETCD_AUTH=none with a password file (configuration)",
                     node, ["KNOTREL_CLUSTER_ETCD_AUTH", "password"])
        # More nodes than the limit: 41 provisioned, the node's limit at 64 is 20; every member
        # accepts 128, so the node's probe of 64 operations passes and the count is what fails.
        node = self.node("n1", passwords["n1"], keyed["n1"]["path"], "over-limit",
                         {"KNOTREL_CLUSTER_ETCD_MAX_TXN_OPS": "64"})
        self.refused("128: more nodes than the limit (node at 64)", node,
                     [f"{limit} nodes", "20", "KNOTREL_CLUSTER_ETCD_MAX_TXN_OPS"])
        self.record["operator_runs_128"] = op.runs

    def at_256(self) -> None:
        op = self.cluster("256", {"KNOTREL_L2_MAX_TXN_OPS": "256"}, {1: 256, 2: 256, 3: 256}, 256)
        limit, warn_from = LIMITS[256]
        self.provision_all(op, limit, {})
        self.gates["256: n1 to n84 provisioned, warning from n68"] = provision_gate(
            self.provisions, limit, warn_from)
        status, _, stderr = op.run("provision", f"n{limit + 1}", "--password-file",
                                   str(self.ev.secret(f"n{limit + 1}-etcd-password-256")),
                                   expect=None)
        want = "at most 84 nodes"           # the refusal names the node limit
        self.gates["256: n85 refused"] = {
            "verdict": "PASS" if status == 1 and want in stderr else "FAIL",
            "exit": status, "stderr": stderr.strip(), "names": want}
        self.record["operator_runs_256"] = op.runs

    def at_64(self) -> None:
        op = self.cluster("64", {"KNOTREL_L2_MAX_TXN_OPS_E3": "64"}, {1: 128, 2: 128, 3: 64}, 64)
        self.record["deviations"].append(
            "cluster 64: the operator ran with KNOTREL_CLUSTER_ETCD_MAX_TXN_OPS=64, because "
            "every writing command checks each member first; the node started at the default 128")
        assert self.etcd is not None
        key = self.key(op, "n1")
        password, _ = op.provision("n1", key["public_key"])
        endpoint = self.etcd.vars["KNOTREL_TEST_L2_ENDPOINTS"].split(",")[2]
        node = self.node("n1", password, key["path"], "member-64")
        self.refused("64: a member below 128 is named", node,
                     [endpoint, "KNOTREL_CLUSTER_ETCD_MAX_TXN_OPS"])
        self.record["operator_runs_64"] = op.runs

    def run(self) -> Dict[str, Any]:
        self.at_128()
        self.at_256()
        self.at_64()
        verdict = "PASS" if all(g["verdict"] == "PASS" for g in self.gates.values()) else "FAIL"
        result = {"verdict": verdict, "gates": self.gates}
        self.ev.json("gates.json", {"summary": {"verdict": verdict,
                                                "gates": {k: v["verdict"]
                                                          for k, v in self.gates.items()}},
                                    "gates": self.gates})
        return result

    def teardown(self) -> None:
        try:
            self.stop_cluster()
        finally:
            self.ev.json("record.json", self.record)
            shutil.rmtree(self.ev.root / "work", ignore_errors=True)
            self.ev.seal()


def parse(argv: Optional[List[str]]) -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--server-bin", required=True,
                   type=lambda v: confined_executable(v, "--server-bin"))
    p.add_argument("--knotrel-dir", required=True,
                   type=lambda v: confined_directory(v, "--knotrel-dir"))
    p.add_argument("--out", required=True, type=lambda v: confined(v, "--out"))
    p.add_argument("--base-port", type=int, default=26240)
    args = p.parse_args(argv)
    if args.out.exists() and any(args.out.iterdir()):
        p.error("--out must be empty")
    return args


def main(argv: Optional[List[str]] = None) -> int:
    args = parse(argv)
    block = Block(args)
    try:
        result = block.run()
    except h.InfrastructureFailure as failure:
        print(f"infrastructure failure: {failure}", file=sys.stderr)
        block.ev.json("status.json", {"status": "infrastructure failure", "reason": str(failure)})
        return 1
    except Exception as failure:  # a driver error, never a verdict
        print(f"driver error: {type(failure).__name__}: {failure}", file=sys.stderr)
        block.ev.json("status.json", {"status": "driver error",
                                      "reason": f"{type(failure).__name__}: {failure}"})
        return 5
    finally:
        block.teardown()
    print(json.dumps({"block": "L7", "etcd": ETCD, "verdict": result["verdict"]}))
    return 0 if result["verdict"] == "PASS" else 3


if __name__ == "__main__":
    sys.exit(main())
