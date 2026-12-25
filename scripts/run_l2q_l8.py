#!/usr/bin/env python3
"""Block L8 of the v1.8.0 layout-2 qualification: the operator guide's examples, run as written.

    run_l2q_l8.py --server-bin BIN --v170-bin BIN --knotrel-dir DIR --out DIR
        --etcd v3.6.5|v3.5.21 [--base-port 26340]

Plan: ``results/v1.8.0-layout2-qualification/PLAN.md``, section 4, L8, read with the
clarifications of the plan's L7–L9 section (not separately approved): "The examples of
``docs/cluster-operations.md`` at the candidate, run as written against the L4 setup, with
outputs saved. Gate: every command exits with the status the guide gives and prints the lines it
shows (values such as ids and digests aside)."

**The examples** are the guide's fenced ``bash`` blocks, read from ``--knotrel-dir`` (its
SHA-256 is recorded), in document order. A fenced ``text`` block right after a ``bash`` block is
the output of that block's last command. Commands that appear only in the prose (inline code)
are not run; ``record.json`` lists them.

**As written.** Each command line runs through ``bash -c`` exactly as the guide writes it, with
``knotrel-server`` resolving to ``--server-bin`` (a link of that name first on ``PATH``) and the
environment the guide's own ``export`` block sets. The only changes are the substitutions of
``SUBSTITUTIONS``: the guide's example hosts, file paths, keys, ids and ``<placeholders>``,
replaced by this run's values. The table with its values is saved as ``substitutions.json``.
The run fails, as a tool error (exit 5), when a ``<placeholder>`` or an unknown ``$variable``
is left in a command, or when an entry of the table is never used: a guide that changed must
change the table, never be adapted silently.

**New examples.** The examples are read from the candidate's guide at run time and must match
``MANIFEST`` (each example's section and number of command lines). An example added, removed or
changed in length stops the tool (exit 5) before anything runs, so a new example is never
skipped: its procedure, substitutions and expectation are added to the tool first.

**The procedures** run one after another, each on a fresh cluster (a reading of "against the
L4 setup": three nodes with the L4 settings), in document order. Steps the guide describes in
prose (starting nodes, creating a graph, the verified backup) are done by the tool and listed in
``record.json``:

1. *Commands* (``generate-key`` to ``assign-adoption``): an empty layout-2 etcd; before
   ``exclude``, ``n2`` is provisioned and ``n1`` and ``n2`` serve; before ``assign-adoption``,
   a graph is created on ``n1``, ``n1`` is stopped, and ``n3`` is provisioned and started on a
   copy of ``n1``'s data.
2. *The key commands* (``list-keys``, ``retire-key``, ``revoke-key``), on a cluster of their
   own: ``n1`` to ``n3`` serve; two graphs created on ``n1`` are moved to ``n2`` and ``n3``
   with real moves and taken, so ``n1``'s first key signed both handovers; a second key is
   registered for ``n1`` and ``n1`` restarts on it. ``list-keys`` shows the state after
   ``retire-key``, so it runs after the two ``retire-key`` examples; ``cluster exclude n3
   --yes`` runs between the ``revoke-key`` dry run and ``--yes``, as the shown output says.
3. *Adding a node*: layout 2 with ``n1`` to ``n3`` provisioned.
4. *Upgrading a cluster from layout 1*: L6's setup (100 graphs written by v1.7.0, the rolling
   upgrade, authentication on), nodes stopped; after ``run``, the nodes start on layout 2 and
   must serve (step 6, judged with the examples), a new verified backup is taken (step 7) and
   ``finalize`` runs with its digest.
5. *Rotating a node's signing key*: ``n1`` to ``n3`` serving, a graph moved from ``n1`` to
   ``n2`` under the first key; the tool restarts ``n1`` on the new file (step 2).
6. *When a signing key is exposed*: two graphs moved from ``n1`` to ``n2`` and ``n3`` under
   the first key; the tool does step 1 (new key, restart), step 3 (``n2``'s graph answers
   ``GET /v1/graphs/{graph_id}/stats`` with 200 and is confirmed; ``n3`` is excluded) and step
   5 (``n4`` started on a copy of ``n3``'s data, then ``assign-adoption``); the checks of
   steps 3 and 5 are judged with the examples.
7. *Aborting an upgrade*, 8. *Rolling back*: L6's setup, nodes stopped; 7 runs ``prepare``
   first, 8 runs ``prepare`` and ``run`` first.
9. *A lost node*: layout 2, ``n1`` to ``n3`` serving, a graph on ``n1``; ``n1`` is killed and
   ``n4`` is provisioned and started on a copy of its data.

**The gate**, per command: exit status 0 (the guide shows no example that fails), and for a
command with a shown output, every shown line present, with the same value unless the line's
name is one of ``VALUE_NAMES`` (ids, keys, digests, counts, revisions, attempts, lease numbers).
The guide's key ids and graph ids are substituted with the run's, so lines that hold them are
compared exactly; a comma-separated list is compared as a set, since its order follows the ids.
Extra lines are listed, not failed. Exit 0 PASS, 3 FAIL, 1 infrastructure failure, 2 wrong
command line, 5 driver error (a tool error such as a placeholder left).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
import l2q_cluster as h  # noqa: E402
from cli_paths import confined, confined_directory, confined_executable  # noqa: E402

GUIDE = Path("docs/cluster-operations.md")
#: Line names whose value is the run's own (ids, keys, digests, counts, revisions, attempts,
#: lease numbers), compared by presence only.
VALUE_NAMES = frozenset({
    "public_key", "kid", "layout_id", "members", "limit", "attempts", "exclusion_attempts",
    "record_attempts", "record_epoch", "leases_to_revoke", "leases_revoked", "revision",
    "layout1_graphs", "layout2_keys", "leased_keys", "backup_digest", "manifest_digest",
    "layout1_keys_to_delete"})
#: The guide's text replaced by this run's values: (guide text, name of the run's value). The
#: value names are filled by the driver (``Guide.values``); every entry must be used.
SUBSTITUTIONS: Tuple[Tuple[str, str], ...] = (
    ("https://etcd-1:2379,https://etcd-2:2379,https://etcd-3:2379", "endpoints"),
    ("/etc/knotrel/etcd-ca.pem", "ca_file"),
    ("$HOME/.knotrel/operator.pem", "operator_cert"),
    ("$HOME/.knotrel/operator-key.pem", "operator_key"),
    ("$HOME/.knotrel/etcd-root-password", "operator_password"),
    ("/secure/", "secure_dir"),
    ("927eec22128bc0e70bac630486617409e81e982c9427031fdee332dcb0ebd170", "n1_public_key"),
    ("g_85699ce2-4026-48e4-9f73-a0d2c035b4ea", "commands_graph"),
    ("<public_key printed above>", "printed_public_key"),
    ("<n1 public key>", "upgrade_n1_public_key"),
    ("<n2 public key>", "upgrade_n2_public_key"),
    ("<n3 public key>", "upgrade_n3_public_key"),
    ("<digest>", "backup_digest"),
    ("<graph_id>", "lost_graph"),
    ("<new node>", "new_node"),
    ("0802425bd6f43a5e0b6d8ef9ff63f1e1", "keys_old_kid"),
    ("13c7606e04999202d47e0378379f79d9", "keys_new_kid"),
    ("g_e4fc17fb-0afd-400c-a19e-fcc4c098e701", "keys_graph_confirmed"),
    ("g_985481bf-e02b-4be1-9d6b-59d0382f74d6", "keys_graph_stopped"),
    ("<old kid>", "old_kid"),
    ("<graph>=<holder>", "exposed_confirm"),
)
#: The examples the procedures know, in document order: (section, number of command lines).
#: An example the guide adds, removes or changes in length stops the tool (exit 5), so a new
#: example is never skipped: its procedure, substitutions and expectation are added here first.
MANIFEST: Tuple[Tuple[str, int], ...] = (
    ("The operator's credentials", 5),
    ("`generate-key <path>`", 1),
    ("`init [--dry-run]`", 1),
    ("`provision <node> --password-file <path> [--public-key <hex>] [--dry-run]`", 1),
    ("`exclude <node> (--yes | --dry-run)`", 1),
    ("`exclude <node> (--yes | --dry-run)`", 1),
    ("`assign-adoption <graph> <node> (--yes | --dry-run)`", 1),
    ("`list-keys <node>`", 1),
    ("`retire-key <node> <kid> (--yes | --dry-run)`", 1),
    ("`retire-key <node> <kid> (--yes | --dry-run)`", 1),
    ("`revoke-key <node> <kid> [--confirm <graph>=<holder>]... (--yes | --dry-run)`", 1),
    ("`revoke-key <node> <kid> [--confirm <graph>=<holder>]... (--yes | --dry-run)`", 1),
    ("Adding a node", 3),
    ("Upgrading a cluster from layout 1", 3),
    ("Upgrading a cluster from layout 1", 2),
    ("Upgrading a cluster from layout 1", 1),
    ("Upgrading a cluster from layout 1", 1),
    ("Rotating a node's signing key", 3),
    ("Rotating a node's signing key", 2),
    ("When a signing key is exposed", 1),
    ("When a signing key is exposed", 2),
    ("Aborting an upgrade", 2),
    ("Rolling back to layout 1", 2),
    ("A lost node: exclusion, then adoption", 2),
)
PLACEHOLDER = re.compile(r"<[^<>\s][^<>]*>")
VARIABLE = re.compile(r"\$\{?([A-Za-z_][A-Za-z0-9_]*)")
PROSE_COMMAND = re.compile(r"`((?:knotrel-server|etcdctl|etcdutl) [^`]*)`")


# --- Reading the guide (pure) ----------------------------------------------------------------

def examples(markdown: str) -> List[Dict[str, Any]]:
    """The fenced ``bash`` blocks in document order: section (the last ``###`` heading), first
    line number, command lines (continuations joined, blank lines dropped) and the ``text``
    block that follows it directly (separated by blank lines only), if any. O(lines)."""
    lines = markdown.splitlines()
    out: List[Dict[str, Any]] = []
    section, i = "", 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("### ") or line.startswith("## "):
            section = line.lstrip("#").strip()
        fence = re.match(r"^(\s*)```(\w*)\s*$", line)
        if fence and fence.group(2) == "bash":
            body, j = [], i + 1
            while not re.match(r"^\s*```\s*$", lines[j]):
                body.append(lines[j].strip())
                j += 1
            commands, pending = [], ""
            for text in body:
                if not text or text.startswith("#"):
                    continue
                if text.endswith("\\"):
                    pending += text[:-1].rstrip() + " "
                    continue
                commands.append(pending + text)
                pending = ""
            k = j + 1
            while k < len(lines) and not lines[k].strip():
                k += 1
            output = None
            if k < len(lines) and re.match(r"^\s*```text\s*$", lines[k]):
                shown, m = [], k + 1
                while not re.match(r"^\s*```\s*$", lines[m]):
                    shown.append(lines[m].strip())
                    m += 1
                output = "\n".join(shown)
            out.append({"section": section, "line": i + 1, "commands": commands,
                        "output": output})
            i = j
        i += 1
    return out


def prose_commands(markdown: str) -> List[str]:
    """Commands written only in the prose (inline code outside fenced blocks), not run."""
    found, inside = [], False
    for line in markdown.splitlines():
        if re.match(r"^\s*```", line):
            inside = not inside
            continue
        if not inside:
            found += PROSE_COMMAND.findall(line)
    return found


def manifest_problems(found: Sequence[Dict[str, Any]]) -> List[str]:
    """How the guide's examples differ from ``MANIFEST`` (empty when they match)."""
    got = [(e["section"], len(e["commands"])) for e in found]
    if got == list(MANIFEST):
        return []
    problems = [f"example {i + 1}: guide {g}, tool {w}"
                for i, (g, w) in enumerate(zip(got, MANIFEST)) if g != w]
    if len(got) != len(MANIFEST):
        problems.append(f"{len(got)} examples in the guide, {len(MANIFEST)} in the tool")
    return problems


def substitute(text: str, values: Dict[str, str], used: set) -> str:
    """``text`` with every table entry whose value is known replaced; records the entries used."""
    for guide, name in SUBSTITUTIONS:
        if guide in text and name in values:
            text = text.replace(guide, values[name])
            used.add(guide)
    return text


def leftovers(command: str, defined: Sequence[str]) -> List[str]:
    """Placeholders and undefined ``$variables`` left in a command after substitution."""
    left = PLACEHOLDER.findall(command)
    left += [f"${v}" for v in VARIABLE.findall(command) if v not in defined]
    return left


def compare(shown: str, printed: str) -> Dict[str, Any]:
    """The gate's output check: every shown ``name: value`` line is printed, with the same value
    unless ``name`` is in ``VALUE_NAMES``; extra printed lines are listed."""
    want = [m.groups() for m in (h.LINE.match(l) for l in shown.splitlines()) if m]
    got = {}
    for line in printed.splitlines():
        m = h.LINE.match(line)
        if m:
            got.setdefault(m.group(1), m.group(2))
    problems = []
    for name, value in want:
        if name not in got:
            problems.append(f"{name}: not printed")
        elif name not in VALUE_NAMES and not same_value(got[name], value):
            problems.append(f"{name}: printed {got[name]!r}, guide {value!r}")
    extra = sorted(set(got) - {n for n, _ in want})
    return {"ok": not problems, "problems": problems, "extra_lines": extra}


def same_value(printed: str, shown: str) -> bool:
    """Equal values; a comma-separated list (``g_1=n2,g_2=n3``) is compared as a set, since its
    order follows the ids, which are the run's own.

    >>> same_value("g_b=n2,g_a=n3", "g_a=n3,g_b=n2"), same_value("a", "b")
    (True, False)
    """
    if printed == shown:
        return True
    return "," in shown and sorted(printed.split(",")) == sorted(shown.split(","))


class ToolError(Exception):
    """The guide and the substitution table disagree: never a verdict about the product."""


# --- The block -----------------------------------------------------------------------------

class Guide:
    def __init__(self, args: argparse.Namespace) -> None:
        self.args = args
        self.ev = h.Evidence(args.out)
        h.provenance(self.ev, args.knotrel_dir, {"knotrel-server": args.server_bin,
                                                 "knotrel-server v1.7.0": args.v170_bin}, sys.argv)
        base = os.path.realpath(args.knotrel_dir)
        guide = os.path.realpath(os.path.join(base, GUIDE))
        if os.path.commonpath([base, guide]) != base:   # the guide stays inside the checkout
            raise ToolError(f"{GUIDE} resolves outside {base}")
        with open(guide, encoding="utf-8") as handle:
            self.markdown = handle.read()
        self.examples = examples(self.markdown)
        self.values: Dict[str, str] = {}
        self.used: set = set()
        self.results: List[Dict[str, Any]] = []
        self.steps: List[str] = []
        self.record: Dict[str, Any] = {
            "schema": "l2q-l8-record-1", "etcd": args.etcd, "guide": str(GUIDE),
            "guide_sha256": h.sha256_file(Path(guide)), "prose_commands_not_run": prose_commands(self.markdown),
            "examples": len(self.examples)}
        self.bin = self.ev.root / "work" / "bin"
        self.bin.mkdir(parents=True, exist_ok=True)
        (self.bin / "knotrel-server").symlink_to(Path(args.server_bin).resolve())
        self.secure = self.ev.root / "work" / "secure"
        self.cleanups: List[Callable[[], None]] = []
        self.next_example = 0
        self.shell_vars: Dict[str, str] = {}

    # Running the guide's commands.
    def run_examples(self, section: str, env: Dict[str, str]) -> None:
        """Runs every example of ``section`` (the next ones in document order) with ``env``."""
        while (self.next_example < len(self.examples)
               and self.examples[self.next_example]["section"] == section):
            example = self.examples[self.next_example]
            self.next_example += 1
            self.run_example(example, env)

    def run_example(self, example: Dict[str, Any], env: Dict[str, str]) -> None:
        """Runs one example's commands, each through ``bash -c``. A variable an example sets
        (``NAME="..."``) stays set for the later examples of the same procedure, as in the
        operator's terminal: the upgrade sets ``$NODES`` in step 3 and uses it in step 5."""
        shell_vars = self.shell_vars
        for n, raw in enumerate(example["commands"]):
            command = substitute(raw, self.values, self.used)
            assign = re.match(r"^([A-Z_][A-Z0-9_]*)=\"(.*)\"$", command)
            exported = re.match(r"^export ([A-Z_][A-Z0-9_]*)=(.*)$", command)
            left = leftovers(command, list(shell_vars) + list(env))
            if left:
                raise ToolError(f"line {example['line']}: {left} left in {command!r}")
            if exported:
                env[exported.group(1)] = exported.group(2)
                continue
            if assign:
                shell_vars[assign.group(1)] = assign.group(2)
                continue
            full_env = {"PATH": f"{self.bin}:{os.environ.get('PATH', '')}", **env, **shell_vars}
            self.ev.command(["bash", "-c", command], {k: v for k, v in full_env.items()
                                                       if k != "PATH"}, note=f"L8 guide line {example['line']}")
            done = subprocess.run(["bash", "-c", command], env=full_env, capture_output=True,
                                  text=True, timeout=600)
            last = n == len(example["commands"]) - 1
            result = {"section": example["section"], "line": example["line"], "guide": raw,
                      "command": command, "exit": done.returncode, "stdout": done.stdout,
                      "stderr": done.stderr, "ok": done.returncode == 0}
            if last and example["output"] is not None:
                shown = substitute(example["output"], self.values, self.used)
                result["shown"] = shown
                result["compare"] = compare(shown, done.stdout)
                result["ok"] = result["ok"] and result["compare"]["ok"]
            self.results.append(result)
            lines = h.parse_lines(done.stdout)
            if "generate-key" in command and "public_key" in lines:
                self.on_key(command, lines["public_key"])

    def on_key(self, command: str, public_key: str) -> None:
        """A key the guide generated is the value later examples name."""
        if "/n1-signing.pk8" in command:
            self.values["n1_public_key"] = public_key
        else:                                  # the key the next example names
            self.values["printed_public_key"] = public_key

    def step(self, text: str) -> None:
        self.steps.append(text)

    def operator_values(self, etcd: h.Etcd, root: Path) -> Dict[str, str]:
        self.values.update({
            "endpoints": etcd.vars["KNOTREL_TEST_L2_ENDPOINTS"],
            "ca_file": etcd.vars["KNOTREL_TEST_L2_CA"],
            "operator_cert": etcd.vars["KNOTREL_TEST_L2_CERT"],
            "operator_key": etcd.vars["KNOTREL_TEST_L2_KEY"],
            "operator_password": str(root),
            "secure_dir": str(self.secure) + "/"})
        return {}

    def guide_env(self) -> Dict[str, str]:
        """The environment of the guide's ``export`` block, run once more for each cluster."""
        env: Dict[str, str] = {}
        first = self.examples[0]
        if first["section"] != "The operator's credentials":
            raise ToolError("the guide's first example is not the operator's environment")
        for raw in first["commands"]:
            command = substitute(raw, self.values, self.used)
            m = re.match(r"^export ([A-Z_][A-Z0-9_]*)=(.*)$", command)
            if not m or leftovers(command, []):
                raise ToolError(f"not an export the table covers: {command!r}")
            env[m.group(1)] = m.group(2)
        return env

    # Fresh clusters.
    def layout2(self, name: str) -> Tuple[h.Etcd, h.Operator, Dict[str, str]]:
        etcd = h.Etcd(self.ev, self.args.knotrel_dir, self.args.etcd, self.args.base_port,
                      f"knotrel-l2q-l8-{name}", directory=f"etcd-{name}")
        self.cleanups.append(lambda: (etcd.logs(), etcd.stop()))
        etcd.start()
        root = etcd.enable_auth()
        self.operator_values(etcd, root)
        shutil.rmtree(self.secure, ignore_errors=True)
        self.secure.mkdir(parents=True)
        return etcd, h.Operator(self.ev, self.args.server_bin, etcd, root), self.guide_env()

    def node(self, etcd: h.Etcd, name: str, password: Path, key: Path, data: str) -> h.Node:
        node = h.Node(self.ev, self.args.server_bin, name, self.ev.root / "work" / data,
                      etcd.vars, h.layout2_env(password, key))
        self.cleanups.append(lambda: node.stop(signal.SIGKILL))
        return node.spawn()

    def graph(self, node: h.Node) -> str:
        body = json.dumps({"mode": "durable", "engine": "compact-bfs"}).encode()
        status, _, reply = node.req("POST", "/v1/graphs", body)
        if status != 201:
            raise h.InfrastructureFailure(f"graph on {node.name}: {status} {reply}")
        return reply["id"]

    def keygen(self, op: h.Operator, path: Path) -> Dict[str, str]:
        """``generate-key`` into ``path`` by the tool: the file, public key and key id."""
        _, lines, _ = op.run("generate-key", str(path))
        return {"path": str(path), "public_key": lines["public_key"], "kid": lines["kid"]}

    def serving_trio(self, etcd: h.Etcd, op: h.Operator, name: str
                     ) -> Tuple[Dict[str, h.Node], Dict[str, str]]:
        """``init``, then ``n1`` to ``n3`` provisioned and serving; ``n1``'s password and key
        are the files the guide names (``/secure/n1-etcd-password``, ``/secure/n1-signing.pk8``).
        Returns the nodes and ``n1``'s first key."""
        op.run("init")
        password1 = self.secure / "n1-etcd-password"
        password1.write_text(os.urandom(24).hex())
        first = self.keygen(op, self.secure / "n1-signing.pk8")
        op.run("provision", "n1", "--password-file", str(password1),
               "--public-key", first["public_key"])
        nodes = {"n1": self.node(etcd, "n1", password1, Path(first["path"]), f"{name}-n1")}
        for other in ("n2", "n3"):
            key, public = op.key(other)
            password, _ = op.provision(other, public)
            nodes[other] = self.node(etcd, other, password, key, f"{name}-{other}")
        for node in nodes.values():
            node.wait("/ready/cluster", 200, timeout=120)
        return nodes, first

    def move(self, nodes: Dict[str, h.Node], gid: str, source: str, destination: str) -> None:
        """A real move (``POST /v1/cluster/graphs/{gid}/move`` on the owner, as in L4), waited
        until the destination has taken the graph: it owns it and no move is open."""
        status, _, reply = nodes[source].req(
            "POST", f"/v1/cluster/graphs/{gid}/move",
            json.dumps({"destination": destination}).encode())
        if status != 202:
            raise h.InfrastructureFailure(f"move of {gid} to {destination}: {status} {reply}")
        deadline = time.monotonic() + 120
        while time.monotonic() < deadline:
            status, _, body = nodes[destination].try_req("GET", f"/v1/cluster/graphs/{gid}")
            if status == 200 and body.get("owner") == destination and not body.get("move"):
                return
            time.sleep(0.2)
        raise h.InfrastructureFailure(f"{destination} did not take {gid} within 120 s")

    def restart_on(self, node: h.Node, key: Path) -> None:
        """Restarts ``node`` with ``KNOTREL_CLUSTER_SIGNING_KEY_FILE`` naming ``key``."""
        node.stop()
        node.env["KNOTREL_CLUSTER_SIGNING_KEY_FILE"] = str(key)
        node.spawn()
        node.wait("/ready/cluster", 200, timeout=120)

    def tool_check(self, section: str, what: str, ok: bool, detail: Any) -> None:
        """A check of a prose step the tool performs, judged with the examples."""
        self.results.append({"section": section, "line": None, "guide": what, "ok": ok,
                             "detail": detail})

    def end_cluster(self) -> None:
        while self.cleanups:
            try:
                self.cleanups.pop()()
            except Exception:  # noqa: BLE001  (cleanup of a cluster already failed)
                pass

    def commands(self) -> None:
        etcd, op, env = self.layout2("commands")
        self.run_examples("The operator's credentials", {})
        self.run_examples("`generate-key <path>`", dict(env))
        self.run_examples("`init [--dry-run]`", dict(env))
        (self.secure / "n1-etcd-password").write_text(os.urandom(24).hex())
        self.step("commands: wrote the password file the provision example names")
        self.run_examples(self.examples[self.next_example]["section"], dict(env))  # provision
        key2, public2 = op.key("n2")
        password2, _ = op.provision("n2", public2)
        n1 = self.node(etcd, "n1", self.secure / "n1-etcd-password",
                       self.secure / "n1-signing.pk8", "data-n1")
        n2 = self.node(etcd, "n2", password2, key2, "data-n2")
        n1.wait("/ready/cluster", 200, timeout=120)
        n2.wait("/ready/cluster", 200, timeout=120)
        self.step("commands: provisioned n2 and started n1 and n2 (the exclude examples need a "
                  "running n2)")
        section = self.examples[self.next_example]["section"]
        self.run_examples(section, dict(env))  # exclude: dry run, then --yes
        self.values["commands_graph"] = self.graph(n1)
        n1.stop(signal.SIGKILL)
        shutil.copytree(self.ev.root / "work" / "data-n1", self.ev.root / "work" / "data-n3")
        key3, public3 = op.key("n3")
        password3, _ = op.provision("n3", public3)
        n3 = self.node(etcd, "n3", password3, key3, "data-n3")
        n3.wait("/health", 200, timeout=120)
        self.step("commands: created a graph on n1, killed n1, provisioned n3 and started it on "
                  "a copy of n1's data (assign-adoption's precondition)")
        self.run_examples(self.examples[self.next_example]["section"], dict(env))
        self.end_cluster()
        self.key_commands()

    def key_commands(self) -> None:
        """The key commands' examples (list-keys, retire-key, revoke-key) on their own cluster:
        they show a node ``n1`` whose old key signed two handovers that were taken, one to
        ``n2`` (confirmed) and one to ``n3`` (excluded between the dry run and ``--yes``).
        ``list-keys`` shows the state after ``retire-key``, so it runs after the two
        ``retire-key`` examples (recorded)."""
        etcd, op, env = self.layout2("keys")
        nodes, first = self.serving_trio(etcd, op, "keys")
        confirmed, stopped = self.graph(nodes["n1"]), self.graph(nodes["n1"])
        self.move(nodes, confirmed, "n1", "n2")
        self.move(nodes, stopped, "n1", "n3")
        second = self.keygen(op, self.secure / "n1-signing-2.pk8")
        op.run("provision", "n1", "--password-file", str(self.secure / "n1-etcd-password"),
               "--public-key", second["public_key"])
        self.restart_on(nodes["n1"], Path(second["path"]))
        self.values.update({"keys_old_kid": first["kid"], "keys_new_kid": second["kid"],
                            "keys_graph_confirmed": confirmed, "keys_graph_stopped": stopped})
        self.step("keys: n1 to n3 serving; two graphs on n1 moved to n2 and n3 (taken, signed "
                  "with n1's first key); a second key registered for n1 and n1 restarted on it")
        listing = self.examples[self.next_example]
        if listing["section"] != "`list-keys <node>`":
            raise ToolError("the list-keys example is no longer first among the key commands")
        self.next_example += 1
        self.run_examples("`retire-key <node> <kid> (--yes | --dry-run)`", dict(env))
        self.step("keys: list-keys run after the two retire-key examples, whose state it shows")
        self.run_example(listing, dict(env))
        revoke = "`revoke-key <node> <kid> [--confirm <graph>=<holder>]... (--yes | --dry-run)`"
        if [e["section"] for e in self.examples[self.next_example:self.next_example + 2]] \
                != [revoke] * 2:
            raise ToolError("the revoke-key examples are no longer the two next ones")
        self.run_example(self.examples[self.next_example], dict(env))   # dry run: refuse
        self.next_example += 1
        op.run("exclude", "n3", "--yes")
        self.step("keys: `cluster exclude n3 --yes` between the revoke-key dry run and --yes")
        self.run_example(self.examples[self.next_example], dict(env))   # --confirm ... --yes
        self.next_example += 1
        self.end_cluster()

    def adding(self) -> None:
        etcd, op, env = self.layout2("adding")
        op.run("init")
        for name in ("n1", "n2", "n3"):
            op.provision(name, op.key(name)[1])
        (self.secure / "n4-etcd-password").write_text(os.urandom(24).hex())
        self.step("adding: init, n1 to n3 provisioned, n4's password file written")
        self.run_examples("Adding a node", dict(env))
        self.end_cluster()

    def layout1(self, name: str, until: str) -> Tuple[Any, Dict[str, str]]:
        """L6's setup on its own etcd; nodes stopped and unleased; ``until`` is ``none``,
        ``prepare`` or ``run`` (done by the tool before the section's examples)."""
        import run_l2q_l6 as l6
        sub = argparse.Namespace(
            v170_bin=self.args.v170_bin, server_bin=self.args.server_bin,
            knotrel_dir=self.args.knotrel_dir, out=self.ev.root / f"setup-{name}",
            etcd=self.args.etcd, graphs=100, path="finalize", interrupt="none", seed=None,
            profile="smoke", base_port=self.args.base_port)
        up = l6.Upgrade(sub)
        self.cleanups.append(up.teardown)
        up.etcd.start()
        up.layout1_with_v170()
        up.rolling_upgrade()
        up.auth_on()
        up.stop_all()
        up.wait_unleased()
        self.operator_values(up.etcd, up.root)
        shutil.rmtree(self.secure, ignore_errors=True)
        self.secure.mkdir(parents=True)
        for node in ("n1", "n2", "n3"):
            up.keys[node] = up.op.key(node)
            self.values[f"upgrade_{node}_public_key"] = up.keys[node][1]
        self.step(f"{name}: L6 setup (100 graphs by v1.7.0, rolling upgrade, authentication on), "
                  "nodes stopped and unleased, keys generated (step 1)")
        flags = up.node_flags()
        if until in ("prepare", "run"):
            _, lines, _ = up.op.run("upgrade-layout", "prepare", *flags, "--yes")
            self.step(f"{name}: prepare --yes by the tool")
            if until == "run":
                up.op.run("upgrade-layout", "run", *flags, "--backup-digest",
                          lines["backup_digest"], "--yes")
                self.step(f"{name}: run --yes by the tool")
        return up, self.guide_env()

    def upgrading(self) -> None:
        up, env = self.layout1("upgrading", "none")
        first = self.examples[self.next_example:self.next_example + 2]
        if [e["section"] for e in first] != ["Upgrading a cluster from layout 1"] * 2:
            raise ToolError("the upgrade procedure no longer has its two examples next")
        self.next_example += 1
        self.run_example(first[0], env)        # prepare: dry run, then --yes
        printed = h.parse_lines(self.results[-1]["stdout"]).get("backup_digest")
        if printed is None:
            raise h.InfrastructureFailure("prepare printed no backup_digest")
        up.verified_backup(printed, "L8 step 4")
        self.values["backup_digest"] = printed
        self.step("upgrading: verified backup (step 4) by the tool; <digest> is prepare's")
        self.next_example += 1
        self.run_example(first[1], env)        # run: dry run, then --yes
        up.start_layout2()
        ok, detail = up.serving(up.graphs)
        self.tool_check("Upgrading a cluster from layout 1",
                        "step 6: the nodes started on layout 2 serve", ok, detail)
        _, now, _ = up.op.run("upgrade-layout", "status")
        second = now.get("backup_digest")
        if second is None:
            raise h.InfrastructureFailure("upgrade-layout status printed no backup_digest")
        up.verified_backup(second, "L8 step 7")
        self.values["backup_digest"] = second
        self.step("upgrading: nodes started on layout 2 and checked (step 6); a new verified "
                  "backup (step 7); <digest> is now its digest")
        for _ in range(2):                     # finalize: dry run, then --yes
            if self.examples[self.next_example]["section"] != "Upgrading a cluster from layout 1":
                raise ToolError("the upgrade procedure no longer ends with its finalize examples")
            self.run_example(self.examples[self.next_example], env)
            self.next_example += 1
        self.end_cluster()

    def rotating(self) -> None:
        """Rotating a node's signing key: n1 to n3 serving, a graph moved n1 to n2 under the
        first key; step 1 is the guide's, step 2 (restart on the new file) the tool's, step 3
        the guide's."""
        etcd, op, env = self.layout2("rotation")
        nodes, first = self.serving_trio(etcd, op, "rotation")
        self.move(nodes, self.graph(nodes["n1"]), "n1", "n2")
        self.values["old_kid"] = first["kid"]
        self.step("rotation: n1 to n3 serving, a graph moved from n1 to n2 (taken) under n1's "
                  "first key")
        section = "Rotating a node's signing key"
        self.run_example(self.examples[self.next_example], dict(env))   # step 1
        self.next_example += 1
        self.restart_on(nodes["n1"], self.secure / "n1-signing-2.pk8")
        self.step("rotation: n1 restarted on /secure/n1-signing-2.pk8 (step 2)")
        self.run_examples(section, dict(env))                           # step 3
        self.end_cluster()

    def exposed(self) -> None:
        """When a signing key is exposed: two graphs moved from n1 (to n2 and n3) under the
        exposed key; the tool does step 1 (new key, restart), step 3 (checks n2 holds its
        graph, excludes n3, which it cannot vouch for in this run) and step 5 (a node on n3's
        data, then ``assign-adoption``)."""
        section = "When a signing key is exposed"
        etcd, op, env = self.layout2("exposed")
        nodes, first = self.serving_trio(etcd, op, "exposed")
        kept, lost = self.graph(nodes["n1"]), self.graph(nodes["n1"])
        self.move(nodes, kept, "n1", "n2")
        self.move(nodes, lost, "n1", "n3")
        second = self.keygen(op, self.secure / "n1-signing-2.pk8")
        op.run("provision", "n1", "--password-file", str(self.secure / "n1-etcd-password"),
               "--public-key", second["public_key"])
        self.restart_on(nodes["n1"], Path(second["path"]))
        self.values.update({"old_kid": first["kid"], "exposed_confirm": f"{kept}=n2"})
        self.step("exposed: n1 to n3 serving, graphs moved from n1 to n2 and n3 (taken) under "
                  "n1's first key; a new key registered and n1 restarted on it (step 1)")
        self.run_example(self.examples[self.next_example], dict(env))   # step 2
        self.next_example += 1
        status, _, _ = nodes["n2"].try_req("GET", f"/v1/graphs/{kept}/stats")
        self.tool_check(section, "step 3: GET /v1/graphs/{graph_id}/stats on the holder "
                        "answers 200", status == 200, {"graph": kept, "status": status})
        op.run("exclude", "n3", "--yes")
        self.step("exposed: step 3, n2's graph checked (stats 200) and confirmed; "
                  "`cluster exclude n3 --yes`")
        self.run_examples(section, dict(env))                           # step 4
        nodes["n3"].stop(signal.SIGKILL)
        shutil.copytree(self.ev.root / "work" / "exposed-n3", self.ev.root / "work" / "exposed-n4")
        key4, public4 = op.key("n4")
        password4, _ = op.provision("n4", public4)
        self.node(etcd, "n4", password4, key4, "exposed-n4").wait("/health", 200, timeout=120)
        code, lines, _ = op.run("assign-adoption", lost, "n4", "--yes", expect=None)
        self.tool_check(section, "step 5: assign-adoption of the stopped graph to a node on the "
                        "excluded holder's data", code == 0, {"exit": code, "lines": lines})
        self.step("exposed: step 5, n3 stopped, n4 provisioned and started on a copy of its "
                  "data, `cluster assign-adoption <graph> n4 --yes`")
        self.end_cluster()

    def aborting(self) -> None:
        _, env = self.layout1("aborting", "prepare")
        self.run_examples("Aborting an upgrade", env)
        self.end_cluster()

    def rolling_back(self) -> None:
        _, env = self.layout1("rollback", "run")
        self.run_examples("Rolling back to layout 1", env)
        self.end_cluster()

    def lost_node(self) -> None:
        etcd, op, env = self.layout2("lost")
        op.run("init")
        nodes = {}
        for name in ("n1", "n2", "n3"):
            key, public = op.key(name)
            password, _ = op.provision(name, public)
            nodes[name] = self.node(etcd, name, password, key, f"lost-{name}")
        for node in nodes.values():
            node.wait("/ready/cluster", 200, timeout=120)
        self.values["lost_graph"] = self.graph(nodes["n1"])
        nodes["n1"].stop(signal.SIGKILL)
        shutil.copytree(self.ev.root / "work" / "lost-n1", self.ev.root / "work" / "lost-n4")
        key4, public4 = op.key("n4")
        password4, _ = op.provision("n4", public4)
        self.node(etcd, "n4", password4, key4, "lost-n4").wait("/health", 200, timeout=120)
        self.values["new_node"] = "n4"
        self.step("lost: n1 to n3 serving, a graph on n1, n1 killed, n4 provisioned and started "
                  "on a copy of n1's data")
        self.run_examples("A lost node: exclusion, then adoption", env)
        self.end_cluster()

    def run(self) -> str:
        problems = manifest_problems(self.examples)
        if problems:
            raise ToolError("the guide's examples changed: " + "; ".join(problems))
        for procedure in (self.commands, self.adding, self.upgrading, self.rotating,
                          self.exposed, self.aborting, self.rolling_back, self.lost_node):
            self.shell_vars = {}               # one terminal session per procedure
            procedure()
        if self.next_example != len(self.examples):
            raise ToolError(f"{len(self.examples) - self.next_example} examples not run, from "
                            f"line {self.examples[self.next_example]['line']}")
        unused = [g for g, _ in SUBSTITUTIONS if g not in self.used]
        if unused:
            raise ToolError(f"substitutions never used: {unused}")
        verdict = "PASS" if all(r["ok"] for r in self.results) else "FAIL"
        self.ev.json("gates.json", {"summary": {"verdict": verdict, "commands": len(self.results),
                                                "failed": [f"line {r['line']}: {r['guide']}"
                                                           for r in self.results if not r["ok"]]},
                                    "results": self.results})
        return verdict

    def teardown(self) -> None:
        try:
            self.end_cluster()
        finally:
            self.ev.json("substitutions.json", [{"guide": g, "value_name": n,
                                                 "value": self.values.get(n), "used": g in self.used}
                                                for g, n in SUBSTITUTIONS])
            self.record.update({"tool_steps": self.steps, "results": self.results})
            self.ev.json("record.json", self.record)
            shutil.rmtree(self.ev.root / "work", ignore_errors=True)
            self.ev.seal()


def parse(argv: Optional[List[str]]) -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--server-bin", required=True,
                   type=lambda v: confined_executable(v, "--server-bin"))
    p.add_argument("--v170-bin", required=True, type=lambda v: confined_executable(v, "--v170-bin"))
    p.add_argument("--knotrel-dir", required=True,
                   type=lambda v: confined_directory(v, "--knotrel-dir"))
    p.add_argument("--out", required=True, type=lambda v: confined(v, "--out"))
    p.add_argument("--etcd", choices=sorted(h.ETCD_IMAGES), default="v3.6.5")
    p.add_argument("--base-port", type=int, default=26340)
    args = p.parse_args(argv)
    if args.out.exists() and any(args.out.iterdir()):
        p.error("--out must be empty")
    return args


def main(argv: Optional[List[str]] = None) -> int:
    args = parse(argv)
    block = Guide(args)
    try:
        verdict = block.run()
    except h.InfrastructureFailure as failure:
        print(f"infrastructure failure: {failure}", file=sys.stderr)
        block.ev.json("status.json", {"status": "infrastructure failure", "reason": str(failure)})
        return 1
    except Exception as failure:  # a driver or tool error, never a verdict
        print(f"driver error: {type(failure).__name__}: {failure}", file=sys.stderr)
        block.ev.json("status.json", {"status": "driver error",
                                      "reason": f"{type(failure).__name__}: {failure}"})
        return 5
    finally:
        block.teardown()
    print(json.dumps({"block": "L8", "etcd": args.etcd, "verdict": verdict}))
    return 0 if verdict == "PASS" else 3


if __name__ == "__main__":
    sys.exit(main())
