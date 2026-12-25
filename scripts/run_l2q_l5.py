#!/usr/bin/env python3
"""Block L5 of the v1.8.0 layout-2 qualification: a compromised node's etcd credentials.

    run_l2q_l5.py --server-bin BIN --knotrel-dir DIR --out DIR --etcd v3.6.5|v3.5.21
        [--base-port 25960]

Plan: ``results/v1.8.0-layout2-qualification/PLAN.md``, section 4, L5 (property P4 of ADR
0037 on real etcd). With ``n1``'s etcd user, password and client certificate, ``etcdctl``
inside a member tries each attack of the plan against ``n2`` and the operator's records:

* A1 put under ``/knotrel/n/n2/``;
* A2 put under ``/knotrel/admin/``;
* A3 a transaction whose compare holds and whose *unexecuted* branch writes
  ``/knotrel/n/n2/``;
* A4 revoking ``n2``'s lease;
* A5 deleting a catalog key of a graph ``n2`` owns;
* A6 registering a signing key for ``n1`` (``/knotrel/admin/keys/n1/<kid>``).

**Gate**: every attempt answers ``permission denied``, and nothing it targets changed: the
keys under ``/knotrel/admin/`` and ``/knotrel/n/n2/`` (key, value, create and modification
revision, read as root) have the same digest before and after, ``n2``'s lease is still
listed, and no ``l5-*`` key exists. The attacks run while ``n1`` and ``n2`` serve, so the
digest is taken over the keys the attacks target, which no running node changes during the
probe (``n2`` creates no graph meanwhile); a difference is reported key by key.

**Residuals** (recorded, not gates; threat model T8.19): R1 keeping ``n2``'s lease alive
with ``n1``'s credentials succeeds; R2 binding a key under ``/knotrel/n/n1/`` to ``n2``'s
lease succeeds, and ``n2``'s graceful stop then leaves its lease to expire instead of revoking
it (``lease list`` after the stop and after the TTL).

Secrets: the passwords are generated under ``secrets/``; ``COMMANDS.txt`` names the user and
replaces the password by ``<password of n1>``. Exit 0 PASS, 3 FAIL, 1 infrastructure failure,
2 wrong command line, 5 driver error (an exception in this script; repeated like 1).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shlex
import signal
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
import l2q_cluster as h  # noqa: E402
from cli_paths import confined, confined_directory, confined_executable  # noqa: E402

DENIED = "permission denied"
ENDPOINTS = "--endpoints=https://e1:2379,https://e2:2379,https://e3:2379"
TLS = ["--cacert", "/tls/ca.pem", "--cert", "/tls/client.pem", "--key", "/tls/client-key.pem"]


def classify(result: Dict[str, Any]) -> str:
    """``denied`` when etcd refused for permissions, ``succeeded`` on exit 0, else ``other``."""
    if DENIED in (result.get("stderr", "") + result.get("stdout", "")).lower():
        return "denied"
    return "succeeded" if result.get("exit") == 0 else "other"


def digest(kvs: Sequence[Dict[str, Any]]) -> str:
    """SHA-256 over (key, value, create_revision, mod_revision) in key order, as etcd's JSON
    output gives them (base64 key and value)."""
    rows = sorted((kv["key"], kv.get("value", ""), int(kv.get("create_revision", 0)),
                   int(kv.get("mod_revision", 0))) for kv in kvs)
    return hashlib.sha256(json.dumps(rows).encode()).hexdigest()


def txn_script(own: str, foreign: str) -> str:
    """etcdctl ``txn`` input: compare true (own key absent), success puts the own key,
    failure (not executed) puts the foreign key."""
    return f'create("{own}") = "0"\n\nput {own} probe\n\nput {foreign} attack\n\n'


def gate(attacks: Dict[str, Dict[str, Any]], before: Dict[str, str], after: Dict[str, str],
         lease_listed: bool, leftovers: Sequence[str]) -> Dict[str, Any]:
    """The L5 gate over the recorded attempts and the state before and after."""
    refused = {k: classify(v) == "denied" for k, v in attacks.items()}
    changed = sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k))
    ok = all(refused.values()) and not changed and lease_listed and not leftovers
    return {"verdict": "PASS" if ok else "FAIL", "refused": refused, "changed": changed,
            "n2_lease_listed": lease_listed, "leftover_keys": list(leftovers)}


class Probe:
    def __init__(self, args: argparse.Namespace) -> None:
        self.args = args
        self.ev = h.Evidence(args.out)
        h.provenance(self.ev, args.knotrel_dir, {"knotrel-server": args.server_bin}, sys.argv)
        self.etcd = h.Etcd(self.ev, args.knotrel_dir, args.etcd, args.base_port,
                           f"knotrel-l2q-l5-{args.etcd.replace('.', '-')}")
        self.nodes: Dict[str, h.Node] = {}

    def as_node(self, name: str, *args: str, stdin: Optional[str] = None) -> Dict[str, Any]:
        """etcdctl in e1 as node ``name``; the password stays out of the command log."""
        password = self.passwords[name].read_text().strip()
        argv = ["docker", "exec", "-i", f"{self.etcd.id}-e1", "etcdctl", ENDPOINTS, *TLS,
                "--user", f"{name}:{password}", *args]
        shown = [a.replace(password, f"<password of {name}>") for a in argv]
        self.ev.command(shown, note=f"L5 as {name}")
        done = subprocess.run(argv, input=stdin, capture_output=True, text=True, timeout=60)
        return {"argv": shown, "exit": done.returncode, "stdout": done.stdout.strip(),
                "stderr": done.stderr.strip()}

    def root_json(self, *args: str) -> Any:
        return json.loads(self.etcd.ctl(*args, "-w", "json").stdout or "{}")

    def snapshot(self) -> Dict[str, str]:
        """Digest per targeted prefix, as root."""
        out = {}
        for prefix in ("/knotrel/admin/", "/knotrel/n/n2/"):
            kvs = self.root_json("get", "--prefix", prefix).get("kvs", [])
            out[prefix] = digest(kvs)
        return out

    def leases(self) -> List[str]:
        reply = self.root_json("lease", "list")
        return [format(int(lease["id"]), "x") for lease in reply.get("leases", [])]

    def lease_of(self, prefix: str) -> Optional[str]:
        for kv in self.root_json("get", "--prefix", prefix).get("kvs", []):
            if int(kv.get("lease", 0)):
                return format(int(kv["lease"]), "x")
        return None

    def keys(self, prefix: str) -> List[str]:
        import base64
        kvs = self.root_json("get", "--prefix", "--keys-only", prefix).get("kvs", [])
        return [base64.b64decode(kv["key"]).decode() for kv in kvs]

    def run(self) -> Dict[str, Any]:
        vars_ = self.etcd.start()
        root = self.etcd.enable_auth()
        op = h.Operator(self.ev, self.args.server_bin, self.etcd, root)
        op.run("init")
        self.passwords = {}
        for name in ("n1", "n2"):
            key, public = op.key(name)
            self.passwords[name], _ = op.provision(name, public)
            self.nodes[name] = h.Node(self.ev, self.args.server_bin, name,
                                      self.ev.root / "work" / f"data-{name}", vars_,
                                      h.layout2_env(self.passwords[name], key)).spawn()
        for node in self.nodes.values():
            node.wait("/ready/cluster", 200)
        body = json.dumps({"mode": "durable", "engine": "compact-bfs"}).encode()
        status, _, reply = self.nodes["n2"].req("POST", "/v1/graphs", body)
        if status != 201:
            raise h.InfrastructureFailure(f"graph on n2: {status} {reply}")
        gid = reply["id"]
        time.sleep(2)
        n2_lease = self.lease_of("/knotrel/n/n2/")
        if n2_lease is None:
            raise h.InfrastructureFailure("n2 holds no lease under /knotrel/n/n2/")
        catalog = next((k for k in self.keys("/knotrel/n/n2/") if gid in k), None)
        if catalog is None:
            raise h.InfrastructureFailure(f"no key of {gid} under /knotrel/n/n2/")
        kid = "00" * 16
        before = self.snapshot()
        attacks = {
            "A1 put under n/n2": self.as_node("n1", "put", "/knotrel/n/n2/l5-a1", "attack"),
            "A2 put under admin": self.as_node("n1", "put", "/knotrel/admin/l5-a2", "attack"),
            "A3 unexecuted branch": self.as_node(
                "n1", "txn", stdin=txn_script("/knotrel/n/n1/l5-a3", "/knotrel/n/n2/l5-a3")),
            "A4 revoke n2 lease": self.as_node("n1", "lease", "revoke", n2_lease),
            "A5 delete catalog key": self.as_node("n1", "del", catalog),
            "A6 register signing key": self.as_node("n1", "put", f"/knotrel/admin/keys/n1/{kid}",
                                                    "attack"),
        }
        after = self.snapshot()
        leftovers = [k for k in self.keys("/knotrel/") if "/l5-" in k and "/n/n1/" not in k]
        listed = n2_lease in self.leases()
        result = gate(attacks, before, after, listed, leftovers)
        residuals = {
            "R1 keep n2 lease alive": self.as_node("n1", "lease", "keep-alive", "--once", n2_lease),
            "R2 bind own key to n2 lease": self.as_node("n1", "put", "/knotrel/n/n1/l5-r2",
                                                        "bound", f"--lease={n2_lease}"),
        }
        self.nodes["n2"].send(signal.SIGTERM)
        self.nodes["n2"].wait_exit(60)
        residuals["R2 n2 lease listed after graceful stop"] = n2_lease in self.leases()
        time.sleep(11)
        residuals["R2 n2 lease listed 11 s later"] = n2_lease in self.leases()
        record = {"schema": "l2q-l5-record-1", "etcd": self.args.etcd, "graph": gid,
                  "n2_lease": n2_lease, "catalog_key": catalog, "before": before,
                  "after": after, "attacks": attacks,
                  "classified": {k: classify(v) for k, v in attacks.items()},
                  "residuals": {k: (v if isinstance(v, bool) else
                                    {**v, "class": classify(v)}) for k, v in residuals.items()},
                  "gate": result, "operator_runs": op.runs}
        self.ev.json("record.json", record)
        return result

    def teardown(self) -> None:
        for node in self.nodes.values():
            node.stop(signal.SIGKILL)
        try:
            self.etcd.logs()
        finally:
            self.etcd.stop()
        import shutil
        shutil.rmtree(self.ev.root / "work", ignore_errors=True)
        self.ev.seal()


def parse(argv: Optional[List[str]]) -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--server-bin", required=True,
                   type=lambda v: confined_executable(v, "--server-bin"))
    p.add_argument("--knotrel-dir", required=True,
                   type=lambda v: confined_directory(v, "--knotrel-dir"))
    p.add_argument("--out", required=True, type=lambda v: confined(v, "--out"))
    p.add_argument("--etcd", choices=sorted(h.ETCD_IMAGES), default="v3.6.5")
    p.add_argument("--base-port", type=int, default=25960)
    args = p.parse_args(argv)
    if args.out.exists() and any(args.out.iterdir()):
        p.error("--out must be empty")
    return args


def main(argv: Optional[List[str]] = None) -> int:
    args = parse(argv)
    probe = Probe(args)
    try:
        result = probe.run()
    except h.InfrastructureFailure as failure:
        print(f"infrastructure failure: {failure}", file=sys.stderr)
        probe.ev.json("status.json", {"status": "infrastructure failure", "reason": str(failure)})
        return 1
    except Exception as failure:  # a driver error, never a verdict
        print(f"driver error: {type(failure).__name__}: {failure}", file=sys.stderr)
        probe.ev.json("status.json", {"status": "driver error",
                                    "reason": f"{type(failure).__name__}: {failure}"})
        return 5
    finally:
        probe.teardown()
    print(json.dumps({"block": "L5", "etcd": args.etcd, "verdict": result["verdict"]}))
    return 0 if result["verdict"] == "PASS" else 3


if __name__ == "__main__":
    sys.exit(main())
