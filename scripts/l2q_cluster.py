"""Harness of the v1.8.0 layout-2 qualification: etcd, the operator, nodes and the evidence.

Plan: ``results/v1.8.0-layout2-qualification/PLAN.md``, sections 4 (L4, L5, L6) and 5. Used
by ``run_l2q_l4.py``, ``run_l2q_l5.py`` and ``run_l2q_l6.py``.

* **etcd**: three members of one version, TLS with client certificates, ``--max-txn-ops
  128``, started by the candidate's own ``scripts/etcd-layout2-check.sh`` with
  ``KNOTREL_L2_KEEP=1`` (the members and fault hooks the knotrel CI uses), then authentication
  turned on with the ``root`` user. The hooks the script writes log in as ``root`` with the
  password ``root-test-password``, so that is root's password here: a throwaway cluster that
  listens on 127.0.0.1 only. Only the containers, network and volume of this run's id are
  ever removed.
* **The operator**: ``knotrel-server cluster ...`` of the binary under test, with the
  operator's own environment (``KNOTREL_OPERATOR_ETCD_*``); every run is logged.
* **Nodes**: ``knotrel-server`` processes with a cleared environment, as
  ``run_v150q_cluster.Node`` starts them, plus the etcd user, password file, signing key and
  ``KNOTREL_CLUSTER_ETCD_AUTH`` of layout 2.
* **Evidence**: every command as run, with its environment (paths of secret files, never
  their content) in ``COMMANDS.txt``; seeds in ``SEEDS.txt``; secrets generated under
  ``secrets/`` and listed by SHA-256 in ``secrets.sha256``; ``SHA256SUMS`` of every other file,
  written by ``Evidence.seal``.
"""

from __future__ import annotations

import hashlib
import http.client
import json
import os
import re
import secrets as pysecrets
import shlex
import shutil
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cli_paths  # noqa: E402
import run_v130q_snapshot as n1  # noqa: E402  (frozen: only imported)

ROOT_PASSWORD = "root-test-password"   # fixed by the hooks of etcd-layout2-check.sh
ETCD_IMAGES = {
    "v3.5.21": "gcr.io/etcd-development/etcd:v3.5.21",
    "v3.6.5": "gcr.io/etcd-development/etcd:v3.6.5",
}
NODE_LOG_FILTER = "info,knotrel_server::api=warn"
LINE = re.compile(r"^([a-z_0-9]+): (.*)$")
METRIC = re.compile(r"^(knotrel_cluster_[a-z0-9_]+)(\{[^}]*\})? ([0-9.eE+-]+|NaN)$")


class InfrastructureFailure(Exception):
    """The harness could not set up or drive the cluster: the observation is repeated or
    reported INCONCLUSIVE (plan, section 6), never PASS or FAIL."""


# --- Evidence -------------------------------------------------------------------------------

class Evidence:
    """The evidence directory of one block run."""

    def __init__(self, root: Path) -> None:
        # The drivers confine --out at parsing (cli_paths.confined); it is checked again here,
        # where the directory is created, so no caller can write outside the allowed roots.
        resolved = os.path.realpath(root)
        if not any(resolved == r or resolved.startswith(r + os.sep)
                   for r in cli_paths.allowed_roots()):
            raise InfrastructureFailure(f"evidence directory {root} is outside the allowed roots")
        self.root = Path(resolved)
        self.root.mkdir(parents=True, exist_ok=True)
        self.secrets = root / "secrets"
        self.secrets.mkdir(exist_ok=True)
        os.chmod(self.secrets, 0o700)
        self.commands = root / "COMMANDS.txt"
        self.lock = threading.Lock()

    def command(self, argv: Sequence[str], env: Optional[Dict[str, str]] = None,
                note: str = "") -> None:
        """Appends one command, with the variables it was given, as a shell line."""
        prefix = " ".join(f"{k}={shlex.quote(v)}" for k, v in sorted((env or {}).items()))
        line = (prefix + " " if prefix else "") + " ".join(shlex.quote(str(a)) for a in argv)
        with self.lock, self.commands.open("a") as handle:
            handle.write(f"# {time.strftime('%Y-%m-%dT%H:%M:%S%z')} {note}\n{line}\n")

    def seed(self, what: str, value: int) -> None:
        with self.lock, (self.root / "SEEDS.txt").open("a") as handle:
            handle.write(f"{what} {value}\n")

    def secret(self, name: str, content: Optional[bytes] = None) -> Path:
        """Writes a secret file (random 24-byte hex password unless ``content``), mode 600."""
        path = self.secrets / name
        data = content if content is not None else pysecrets.token_hex(24).encode()
        path.write_bytes(data)
        os.chmod(path, 0o600)
        return path

    def json(self, name: str, value: Any) -> Path:
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value, indent=1, sort_keys=True) + "\n")
        return path

    def seal(self) -> None:
        """``secrets.sha256`` for the secrets (kept out of the archive) and ``SHA256SUMS`` of
        every other file, in path order."""
        sums, secret_sums = [], []
        for path in sorted(p for p in self.root.rglob("*") if p.is_file()):
            rel = path.relative_to(self.root).as_posix()
            if rel in ("SHA256SUMS", "secrets.sha256"):
                continue
            digest = sha256_file(path)
            (secret_sums if rel.startswith("secrets/") else sums).append(f"{digest}  {rel}\n")
        (self.root / "secrets.sha256").write_text("".join(secret_sums))
        (self.root / "SHA256SUMS").write_text("".join(sums))


def git_state(directory: Path) -> Dict[str, Any]:
    """The commit checked out in ``directory`` and whether its tracked files differ from it.
    ``None`` values when ``directory`` is not a git checkout (recorded, never guessed)."""
    def git(*argv: str) -> Optional[str]:
        try:
            out = subprocess.run(["git", "-C", str(directory), *argv], capture_output=True,
                                 text=True, timeout=30, check=True)
        except (OSError, subprocess.SubprocessError):
            return None
        return out.stdout.strip()
    commit = git("rev-parse", "HEAD")
    status = git("status", "--porcelain", "--untracked-files=no") if commit else None
    return {"commit": commit, "dirty": None if status is None else bool(status)}


def provenance(ev: "Evidence", knotrel_dir: Path, binaries: Dict[str, Path],
               argv: Sequence[str]) -> Path:
    """Writes ``provenance.json`` at the start of a run: the knotrel commit of
    ``knotrel_dir`` (whose scripts start etcd), the tools commit of this repository, the
    SHA-256 of every binary the run executes, of every tool script and of cluster-probe's
    ``Cargo.lock`` (with the knotrel commit it is pinned to), the Python version and the
    driver's command line. A run folder then names what it ran without outside notes."""
    here = Path(__file__).resolve().parent
    lock = here.parent / "tools" / "cluster-probe" / "Cargo.lock"
    pin = here.parent / "tools" / "cluster-probe" / "KNOTREL_COMMIT"
    scripts = sorted(here.glob("l2q_*.py")) + sorted(here.glob("run_l2q_*.py")) \
        + sorted(here.glob("*v190r*.py")) + [here / "cli_paths.py"]
    return ev.json("provenance.json", {
        "argv": [str(a) for a in argv],
        "binaries": {name: {"path": str(path), "sha256": sha256_file(Path(path))}
                     for name, path in sorted(binaries.items())},
        "knotrel": dict(git_state(Path(knotrel_dir)), dir=str(knotrel_dir)),
        "python": sys.version.split()[0],
        "scripts": {s.name: sha256_file(s) for s in scripts if s.is_file()},
        "cluster_probe_cargo_lock": {
            "sha256": sha256_file(lock) if lock.is_file() else None,
            "knotrel_commit": pin.read_text().strip() if pin.is_file() else None},
        "tools": git_state(here),
    })


def sha256_file(path: Path) -> str:
    """SHA-256 of a file the run executes or ships (a binary, a tool script, a lock file);
    refused outside the allowed roots (``cli_paths``)."""
    real = os.path.realpath(path)
    if not any(os.path.commonpath([root, real]) == root for root in cli_paths.allowed_roots()):
        raise InfrastructureFailure(f"{real} is outside the allowed roots")
    digest = hashlib.sha256()
    with open(real, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def parse_lines(text: str) -> Dict[str, str]:
    """The ``name: value`` lines of an operator command (the last value wins)."""
    out = {}
    for line in text.splitlines():
        match = LINE.match(line.strip())
        if match:
            out[match.group(1)] = match.group(2)
    return out


def parse_metrics(text: str) -> Dict[str, float]:
    """The ``knotrel_cluster_*`` samples of a ``/metrics`` answer, labels folded into the key."""
    out = {}
    for line in text.splitlines():
        match = METRIC.match(line.strip())
        if match:
            out[match.group(1) + (match.group(2) or "")] = float(match.group(3))
    return out


# --- etcd -----------------------------------------------------------------------------------

#: The campaign's host lock (``RUNBOOK``): a directory taken with an atomic ``mkdir`` and an
#: ``owner.json`` naming the process that holds it. ``KNOTREL_QUAL_HOST_LOCK`` overrides the
#: path (the unit tests).
HOST_LOCK = Path("/Users/rt/workspace/knotrel/evidence/.qualification-host.lock")


def ancestors(pid: int) -> List[int]:
    """``pid`` and its parent processes up to ``init``, from ``ps``."""
    chain = []
    while pid > 1 and pid not in chain:
        chain.append(pid)
        out = subprocess.run(["ps", "-o", "ppid=", "-p", str(pid)], capture_output=True,
                             text=True).stdout.strip()
        if not out.isdigit():
            break
        pid = int(out)
    return chain


def require_host_lock() -> Dict[str, Any]:
    """Refuses Docker work unless the host lock is held by this process or one of its
    parents (the script that took it): a driver started by hand, outside the lock, stops
    here before any container starts. Returns the lock's owner record, kept with the run."""
    lock = Path(os.environ.get("KNOTREL_QUAL_HOST_LOCK", str(HOST_LOCK)))
    try:
        owner = json.loads((lock / "owner.json").read_text())
    except (OSError, ValueError) as missing:
        raise InfrastructureFailure(
            f"the host lock {lock} is not held ({missing}): take it before a run "
            "(atomic mkdir with owner.json naming the process that runs the driver)") from None
    holder = owner.get("pid")
    mine = ancestors(os.getpid())
    if not isinstance(holder, int) or holder not in mine:
        raise InfrastructureFailure(
            f"the host lock {lock} is held by process {holder} ({owner.get('what')}), "
            f"not by this driver or its parents {mine}")
    return {"lock": str(lock), "owner": owner, "driver_ancestors": mine}


class Etcd:
    """Three etcd members of one version, from the candidate's etcd-layout2-check.sh."""

    def __init__(self, evidence: Evidence, knotrel_dir: Path, tag: str, base: int,
                 run_id: str, script_env: Optional[Dict[str, str]] = None,
                 directory: str = "etcd") -> None:
        """``script_env``: more variables for the script (L7's ``KNOTREL_L2_MAX_TXN_OPS``
        and ``KNOTREL_L2_MAX_TXN_OPS_E<i>``); ``directory``: its folder in the evidence, for a
        block that starts several clusters one after another."""
        if tag not in ETCD_IMAGES:
            raise InfrastructureFailure(f"etcd {tag} is not one of {sorted(ETCD_IMAGES)}")
        self.ev, self.knotrel_dir, self.tag, self.base = evidence, knotrel_dir, tag, base
        self.id = run_id
        self.script_env = dict(script_env or {})
        self.dir = evidence.root / directory
        self.vars: Dict[str, str] = {}

    @property
    def containers(self) -> List[str]:
        return [f"{self.id}-e{i}" for i in (1, 2, 3)]

    def run(self, argv: Sequence[str], check: bool = True, timeout: float = 120,
            note: str = "") -> subprocess.CompletedProcess:
        self.ev.command(argv, note=note)
        done = subprocess.run(list(argv), capture_output=True, text=True, timeout=timeout)
        if check and done.returncode != 0:
            raise InfrastructureFailure(f"{argv[:3]}: {done.returncode} {done.stderr[-800:]}")
        return done

    def start(self) -> Dict[str, str]:
        self.ev.json("host-lock.json", require_host_lock())
        script = self.knotrel_dir / "scripts" / "etcd-layout2-check.sh"
        env = {"KNOTREL_L2_KEEP": "1", "KNOTREL_L2_ID": self.id, **self.script_env}
        self.ev.command(["bash", str(script), str(self.dir), self.tag, str(self.base)], env,
                        note="etcd: three members, TLS, --max-txn-ops "
                             + ("128" if not self.script_env else "as the variables set"))
        done = subprocess.run(["bash", str(script), str(self.dir), self.tag, str(self.base)],
                              env={**os.environ, **env}, capture_output=True, text=True,
                              timeout=300)
        if done.returncode != 0:
            raise InfrastructureFailure(f"etcd-layout2-check.sh: {done.stderr[-1500:]}")
        for line in done.stdout.splitlines():
            match = re.match(r"^export (KNOTREL_TEST_L2_[A-Z_]+)=(.*)$", line.strip())
            if match:
                self.vars[match.group(1)] = match.group(2).strip("'\"")
        if "KNOTREL_TEST_L2_ENDPOINTS" not in self.vars:
            raise InfrastructureFailure("etcd-layout2-check.sh printed no endpoints")
        self.digests = {c: self.image_digest(c) for c in self.containers}
        self.ev.json(f"{self.dir.name}/images.json", {"tag": self.tag, "containers": self.digests})
        return self.vars

    def max_txn_ops(self) -> Dict[str, Optional[int]]:
        """Each member's ``--max-txn-ops`` as its container was started (``docker
        inspect``), ``None`` when the flag is absent."""
        out = {}
        for name in self.containers:
            args = json.loads(self.run(["docker", "inspect", "--format", "{{json .Args}}",
                                        name]).stdout)
            value = next((args[i + 1] for i, a in enumerate(args[:-1]) if a == "--max-txn-ops"),
                         None)
            out[name] = int(value) if value is not None else None
        return out

    def image_digest(self, container: str) -> str:
        done = self.run(["docker", "inspect", "--format", "{{.Image}}", container])
        return done.stdout.strip()

    def ctl(self, *args: str, member: int = 1, user: bool = True, check: bool = True,
            timeout: float = 60) -> subprocess.CompletedProcess:
        """``etcdctl`` inside a member, as root once authentication is on."""
        return self.run(self.ctl_argv(*args, member=member, user=user), check=check,
                        timeout=timeout, note="etcdctl")

    def ctl_argv(self, *args: str, member: int = 1, user: bool = True) -> List[str]:
        """The command line of ``ctl``, for a long-running command such as a watch."""
        flags = ["--endpoints=https://e1:2379,https://e2:2379,https://e3:2379",
                 "--cacert", "/tls/ca.pem", "--cert", "/tls/client.pem",
                 "--key", "/tls/client-key.pem"]
        if user:
            flags += ["--user", f"root:{ROOT_PASSWORD}"]
        return ["docker", "exec", f"{self.id}-e{member}", "etcdctl", *flags, *args]

    def enable_auth(self) -> Path:
        """Creates ``root`` and turns authentication on; returns root's password file."""
        self.ctl("user", "add", f"root:{ROOT_PASSWORD}", user=False)
        self.ctl("auth", "enable", user=False)
        return self.ev.secret("etcd-root-password", ROOT_PASSWORD.encode())

    def hook(self, *args: str, timeout: float = 120) -> str:
        """Runs one of the script's fault hooks (``leader-move.sh``, ``leader-kill.sh``,
        ``partition.sh <i> on|off``, ``restore.sh``)."""
        done = self.run(["bash", str(self.dir / args[0]), *args[1:]], timeout=timeout,
                        note="etcd fault hook")
        return done.stdout.strip()

    def leader(self) -> str:
        """The container suffix (``e1``..``e3``) of the current leader. No leader is an
        infrastructure failure: a fault aimed at the leader must not pass as injected."""
        words = self.hook("leader.sh").split()
        if not words:
            raise InfrastructureFailure("leader.sh found no leader")
        return words[0]

    def heard(self, timeout: float = 10) -> Dict[str, Any]:
        """Whether the whole cluster is heard now: a linearizable read through each member
        succeeds (``endpoint health``) and all three members name the same leader. Records
        only, never waits or fails: a member reconnected after a cut can keep stale
        connections to its peers for up to about 25 s (Docker drops their packets during the
        cut instead of closing them, and TCP retries only after its retransmission backoff),
        so a fault that follows soon after may meet a cluster in which two members are not
        heard. See :func:`cluster_heard`. ``timeout``: the most each of its two ``etcdctl``
        calls may take, in seconds (``subprocess.TimeoutExpired`` beyond it)."""
        t0 = time.time_ns()
        health = self.ctl("endpoint", "health", "--command-timeout=2s", check=False,
                          timeout=timeout)
        status = self.ctl("endpoint", "status", "-w", "json", "--command-timeout=2s",
                          check=False, timeout=timeout)
        return {"t_ns": t0, **cluster_heard(health.returncode, status.stdout),
                "health": (health.stdout + health.stderr)[-600:]}

    def pause_leader(self, seconds: float) -> str:
        member = self.leader()
        self.run(["docker", "pause", f"{self.id}-{member}"], note="F4 pause")
        time.sleep(seconds)
        self.run(["docker", "unpause", f"{self.id}-{member}"], note="F4 unpause")
        return member

    def logs(self) -> None:
        for name in self.containers:
            done = subprocess.run(["docker", "logs", name], capture_output=True, text=True)
            (self.dir / f"{name}.log").write_text(done.stdout + done.stderr)

    def stop(self) -> None:
        for name in self.containers + [f"{self.id}-restore"]:
            subprocess.run(["docker", "rm", "-f", "-v", name], capture_output=True)
        subprocess.run(["docker", "volume", "rm", f"{self.id}-restore"], capture_output=True)
        subprocess.run(["docker", "network", "rm", self.id], capture_output=True)
        # etcd-layout2-check.sh carries traffic between members on a second network.
        subprocess.run(["docker", "network", "rm", f"{self.id}-peer"], capture_output=True)


def cluster_heard(health_exit: int, status_json: str) -> Dict[str, Any]:
    """Pure part of :meth:`Etcd.heard`: ``heard`` is true when every member answered a
    linearizable read (``endpoint health`` exit 0) and ``endpoint status`` lists three members
    that name the same, non-zero leader. ``leaders`` maps each endpoint to the leader it names
    (hexadecimal member ID)."""
    try:
        entries = json.loads(status_json) if status_json.strip() else []
    except ValueError:
        entries = []
    leaders = {e.get("Endpoint", "?"): format(int(e.get("Status", {}).get("leader", 0)), "x")
               for e in entries if isinstance(e, dict)}
    agreed = len(leaders) == 3 and len(set(leaders.values())) == 1 and "0" not in leaders.values()
    return {"heard": health_exit == 0 and agreed, "health_exit": health_exit, "leaders": leaders}


# --- The operator ---------------------------------------------------------------------------

class Operator:
    """``knotrel-server cluster`` with the operator's own credentials."""

    def __init__(self, evidence: Evidence, binary: Path, etcd: Etcd, password_file: Path,
                 max_txn_ops: Optional[int] = None) -> None:
        self.ev, self.binary = evidence, binary
        self.env = {
            "KNOTREL_CLUSTER_ETCD_ENDPOINTS": etcd.vars["KNOTREL_TEST_L2_ENDPOINTS"],
            "KNOTREL_CLUSTER_ETCD_CA_FILE": etcd.vars["KNOTREL_TEST_L2_CA"],
            "KNOTREL_OPERATOR_ETCD_CERT_FILE": etcd.vars["KNOTREL_TEST_L2_CERT"],
            "KNOTREL_OPERATOR_ETCD_KEY_FILE": etcd.vars["KNOTREL_TEST_L2_KEY"],
            "KNOTREL_OPERATOR_ETCD_PASSWORD_FILE": str(password_file),
        }
        if max_txn_ops is not None:
            self.env["KNOTREL_CLUSTER_ETCD_MAX_TXN_OPS"] = str(max_txn_ops)
        self.runs: List[Dict[str, Any]] = []

    def run(self, *args: str, endpoints: Optional[str] = None, timeout: float = 600,
            expect: Optional[int] = 0) -> Tuple[int, Dict[str, str], str]:
        """Runs one command; returns its exit status, its ``name: value`` lines and stderr.
        ``expect``: the exit status required (None accepts any)."""
        env = dict(self.env)
        if endpoints is not None:
            env["KNOTREL_CLUSTER_ETCD_ENDPOINTS"] = endpoints
        argv = [str(self.binary), "cluster", *args]
        self.ev.command(argv, env, note="operator")
        t0 = time.time_ns()
        done = subprocess.run(argv, env={"PATH": os.environ.get("PATH", ""), **env},
                              capture_output=True, text=True, timeout=timeout)
        lines = parse_lines(done.stdout)
        self.runs.append({"args": list(args), "exit": done.returncode, "stdout": done.stdout,
                          "stderr": done.stderr, "t_start_ns": t0, "t_end_ns": time.time_ns()})
        if expect is not None and done.returncode != expect:
            raise InfrastructureFailure(f"cluster {' '.join(args[:2])}: exit {done.returncode}"
                                        f" (wanted {expect}): {done.stderr.strip()[-500:]}")
        return done.returncode, lines, done.stderr

    def popen(self, *args: str, endpoints: Optional[str] = None) -> subprocess.Popen:
        """Starts one command without waiting (F9, the L6 interruptions); ``endpoints``
        replaces the etcd endpoints (L6's answer hold)."""
        env = dict(self.env)
        if endpoints is not None:
            env["KNOTREL_CLUSTER_ETCD_ENDPOINTS"] = endpoints
        argv = [str(self.binary), "cluster", *args]
        self.ev.command(argv, env, note="operator (background)")
        return subprocess.Popen(argv, env={"PATH": os.environ.get("PATH", ""), **env},
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

    def key(self, name: str) -> Tuple[Path, str]:
        """``generate-key`` into the secrets directory; returns the file and public key."""
        path = self.ev.secrets / f"{name}-signing.pk8"
        if path.exists():                     # generate-key never replaces a key file
            path = self.ev.secrets / f"{name}-signing-{time.time_ns()}.pk8"
        _, lines, _ = self.run("generate-key", str(path))
        return path, lines["public_key"]

    def provision(self, name: str, public_key: Optional[str]) -> Tuple[Path, Dict[str, str]]:
        """``provision``; a node provisioned again (to register a key) keeps its password
        file, since ``provision`` keeps the etcd user's existing password."""
        existing = self.ev.secrets / f"{name}-etcd-password"
        password = existing if existing.exists() else self.ev.secret(f"{name}-etcd-password")
        args = ["provision", name, "--password-file", str(password)]
        if public_key:
            args += ["--public-key", public_key]
        return password, self.run(*args)[1]


# --- Nodes ----------------------------------------------------------------------------------

class Node:
    """One ``knotrel-server`` on layout 2 (or layout 1 for L6), with a cleared environment."""

    def __init__(self, evidence: Evidence, binary: Path, name: str, data: Path,
                 etcd_vars: Dict[str, str], extra: Dict[str, str]) -> None:
        self.ev, self.binary, self.name, self.data = evidence, binary, name, data
        self.port, self.iport = n1.free_port(), n1.free_port()
        self.url = f"http://127.0.0.1:{self.port}"
        self.log = evidence.root / "logs" / f"{name}.log"
        self.log.parent.mkdir(parents=True, exist_ok=True)
        data.mkdir(parents=True, exist_ok=True)
        self.env = {
            "KNOTREL_ADDR": f"127.0.0.1:{self.port}", "KNOTREL_DATA_DIR": str(data),
            "KNOTREL_STORAGE_FORMAT_UPGRADE": "true", "KNOTREL_CLUSTER": "true",
            "KNOTREL_CLUSTER_NODE_ID": name, "KNOTREL_CLUSTER_ADVERTISE_URL": self.url,
            "KNOTREL_CLUSTER_INTERNAL_LISTEN": f"127.0.0.1:{self.iport}",
            "KNOTREL_CLUSTER_ETCD_ENDPOINTS": etcd_vars["KNOTREL_TEST_L2_ENDPOINTS"],
            "KNOTREL_CLUSTER_ETCD_CA_FILE": etcd_vars["KNOTREL_TEST_L2_CA"],
            "KNOTREL_CLUSTER_ETCD_CERT_FILE": etcd_vars["KNOTREL_TEST_L2_CERT"],
            "KNOTREL_CLUSTER_ETCD_KEY_FILE": etcd_vars["KNOTREL_TEST_L2_KEY"],
            "KNOTREL_MAX_NODES": "unlimited", "KNOTREL_MAX_EDGES": "unlimited",
            "RUST_LOG": NODE_LOG_FILTER, **extra}
        self.proc: Optional[subprocess.Popen] = None
        self.client: Optional[n1.Client] = None
        self.handle = None

    def spawn(self) -> "Node":
        self.handle = self.log.open("ab")
        self.ev.command([str(self.binary)], self.env, note=f"node {self.name}")
        self.t_spawn_ns = time.time_ns()
        self.proc = subprocess.Popen([str(self.binary)], env=self.env, stdout=self.handle,
                                     stderr=subprocess.STDOUT)
        self.client = n1.Client(self.port)
        return self

    @property
    def pid(self) -> int:
        assert self.proc is not None
        return self.proc.pid

    def running(self) -> bool:
        return self.proc is not None and self.proc.poll() is None

    def req(self, method: str, path: str, body: Optional[bytes] = None,
            headers: Optional[Dict[str, str]] = None) -> Tuple[int, Dict[str, str], Any]:
        assert self.client is not None
        return self.client.request(method, path, body, headers)

    def try_req(self, method: str, path: str, body: Optional[bytes] = None
                ) -> Tuple[int, Dict[str, str], Any]:
        """``req``, with status 0 when the node does not answer or answers garbage."""
        try:
            return self.req(method, path, body)
        except (OSError, http.client.HTTPException, ValueError):
            return 0, {}, None

    def wait(self, path: str = "/health", status: int = 200, timeout: float = 120) -> int:
        """Waits until ``path`` answers ``status``; returns the time, Unix ns."""
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if not self.running():
                raise InfrastructureFailure(f"{self.name} exited: {self.tail()}")
            if self.try_req("GET", path)[0] == status:
                return time.time_ns()
            time.sleep(0.02)
        raise InfrastructureFailure(f"{self.name}: {path} not {status} within {timeout} s")

    def wait_exit(self, timeout: float = 30) -> Optional[int]:
        """Waits for the process to exit by itself (a refused start); returns its status."""
        assert self.proc is not None
        try:
            return self.proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            return None

    def send(self, sig: int) -> int:
        """Sends ``sig`` to the process; returns the time, Unix ns, taken right after the
        signal (the command is logged afterwards, so F11's kill follows its trigger with no
        file write in between)."""
        assert self.proc is not None
        self.proc.send_signal(sig)
        t = time.time_ns()
        if sig == signal.SIGSTOP:
            self.paused = True
        elif sig in (signal.SIGCONT, signal.SIGKILL):
            self.paused = False
        self.ev.command(["kill", f"-{signal.Signals(sig).name}", str(self.pid)],
                        note=f"node {self.name}")
        return t

    def tail(self, size: int = 1500) -> str:
        try:
            return self.log.read_text(errors="replace")[-size:]
        except OSError:
            return ""

    def stop(self, sig: int = signal.SIGTERM) -> None:
        if self.client is not None:
            self.client.close()
        if self.proc is not None and self.proc.poll() is None:
            if sig != signal.SIGKILL:
                self.proc.send_signal(signal.SIGCONT)
            self.proc.send_signal(sig)
            try:
                self.proc.wait(timeout=60)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait()
        if self.handle is not None:
            self.handle.close()
            self.handle = None

    def restart(self, sig: int = signal.SIGTERM) -> "Node":
        self.stop(sig)
        return self.spawn()


def layout2_env(password: Path, signing_key: Optional[Path]) -> Dict[str, str]:
    """The variables a node needs on layout 2 (and on layout 1 with etcd authentication), plus
    ``GET /metrics`` for the ``knotrel_cluster_*`` samples the gates read."""
    env = {"KNOTREL_CLUSTER_ETCD_AUTH": "password",
           "KNOTREL_CLUSTER_ETCD_PASSWORD_FILE": str(password),
           "KNOTREL_METRICS_ENABLED": "true"}
    if signing_key is not None:
        env["KNOTREL_CLUSTER_SIGNING_KEY_FILE"] = str(signing_key)
    return env


def ready_cluster(node: Node) -> Tuple[int, List[str]]:
    """``/ready/cluster``: status and reasons (status 0 when the node does not answer)."""
    status, _, body = node.try_req("GET", "/ready/cluster")
    reasons = body.get("reasons", []) if isinstance(body, dict) else []
    return status, list(reasons)


def metrics(node: Node) -> Dict[str, float]:
    status, _, body = node.try_req("GET", "/metrics")
    return parse_metrics(body) if status == 200 and isinstance(body, str) else {}


# --- Poller ---------------------------------------------------------------------------------

class ShortClient:
    """A GET-only client with a short timeout, for the poller: a slow or paused node must not
    stall the other records (the drivers' own client waits up to ``PHASE_TIMEOUT_S``)."""

    def __init__(self, port: int, timeout: float = 1.0) -> None:
        self.port, self.timeout = port, timeout
        self.conn: Optional[http.client.HTTPConnection] = None

    def get(self, path: str) -> Tuple[int, Any]:
        """Status and decoded body (JSON, else text); ``(0, None)`` on any failure."""
        try:
            if self.conn is None:
                self.conn = http.client.HTTPConnection("127.0.0.1", self.port,
                                                       timeout=self.timeout)
            self.conn.request("GET", path)
            response = self.conn.getresponse()
            raw = response.read().decode("utf-8", "replace")
        except (OSError, http.client.HTTPException):
            self.close()
            return 0, None
        try:
            return response.status, json.loads(raw)
        except ValueError:
            return response.status, raw

    def close(self) -> None:
        if self.conn is not None:
            self.conn.close()
            self.conn = None


class Poller(threading.Thread):
    """Reads the catalog of every graph every ``period`` from one node (the first that
    answers, in a fixed order), one 421 owner hint per period (round robin over the graphs,
    from a node the catalog does not name as owner), and every second ``/ready/cluster`` and
    the ``knotrel_cluster_*`` metrics of every node. Records go to JSON-lines files.

    Requests time out after 1 s and skip a node the driver paused, so one round stays near
    ``period``; the actual start of every catalog read is recorded (``t_ns``), and a round
    that raises is recorded in ``errors`` instead of stopping the thread. The catalog serves
    G3; G2 and G4 judge the nodes' own claim records (``l2q_oracle.claims_from_log``)."""

    def __init__(self, nodes: List[Node], graphs: List[str], out: Path,
                 period: float = 0.1) -> None:
        super().__init__(daemon=True)
        self.nodes, self.graphs, self.out, self.period = nodes, graphs, out, period
        self.halt = threading.Event()
        self.files = {k: (out / f"{k}.jsonl").open("a") for k in ("polls", "hints", "health")}
        self.last_owner: Dict[str, Optional[str]] = {}
        self.clients: Dict[str, ShortClient] = {}
        self.errors: List[str] = []

    def get(self, node: Node, path: str) -> Tuple[int, Any]:
        if node.name not in self.clients:
            self.clients[node.name] = ShortClient(node.port)
        return self.clients[node.name].get(path)

    def live(self) -> List[Node]:
        return [n for n in self.nodes if n.running() and not getattr(n, "paused", False)]

    def write(self, kind: str, record: Dict[str, Any]) -> None:
        self.files[kind].write(json.dumps(record) + "\n")

    def round(self, index: int) -> None:
        live = self.live()
        for graph in self.graphs:
            for node in live:
                t = time.time_ns()
                status, body = self.get(node, f"/v1/cluster/graphs/{graph}")
                if status == 200 and isinstance(body, dict):
                    claim = body.get("claim") or {}
                    self.last_owner[graph] = body.get("owner")
                    self.write("polls", {"t_ns": t, "graph": graph, "source": node.name,
                                         "owner": body.get("owner"), "epoch": body.get("epoch"),
                                         "claim": claim.get("node"), "state": body.get("state"),
                                         "move": body.get("move")})
                    break
        graph = self.graphs[index % len(self.graphs)]
        owner = self.last_owner.get(graph)
        others = [n for n in live if n.name != owner]
        if others:
            node = others[index % len(others)]
            t = time.time_ns()
            status, body = self.get(node, f"/v1/graphs/{graph}/stats")
            if status == 421 and isinstance(body, dict) and isinstance(body.get("owner"), dict):
                self.write("hints", {"t_ns": t, "graph": graph, "source": node.name,
                                     "owner": body["owner"].get("node"),
                                     "epoch": body["owner"].get("epoch")})
        if index % max(1, int(round(1 / self.period))) == 0:
            for node in live:
                t = time.time_ns()
                status, body = self.get(node, "/ready/cluster")
                reasons = list(body.get("reasons", [])) if isinstance(body, dict) else []
                m_status, m_body = self.get(node, "/metrics")
                values = parse_metrics(m_body) if m_status == 200 and isinstance(m_body, str) \
                    else {}
                self.write("health", {"t_ns": t, "node": node.name, "ready": status,
                                      "reasons": reasons, "metrics": values})

    def run(self) -> None:
        index = 0
        while not self.halt.is_set():
            started = time.monotonic()
            try:
                self.round(index)
            except Exception as failure:  # recorded; the poller must keep recording
                self.errors.append(f"round {index}: {type(failure).__name__}: {failure}")
            index += 1
            self.halt.wait(max(0.0, self.period - (time.monotonic() - started)))

    def stop(self) -> None:
        self.halt.set()
        self.join(timeout=30)
        if self.errors:
            (self.out / "poller-errors.txt").write_text("\n".join(self.errors[:1000]) + "\n")
        for handle in self.files.values():
            handle.close()
        for client in self.clients.values():
            client.close()


def read_jsonl(path: Path) -> List[Dict[str, Any]]:
    if not path.exists():
        return []
    with path.open() as handle:
        return [json.loads(line) for line in handle if line.strip()]


def free_gb(path: Path) -> float:
    return shutil.disk_usage(path).free / 1e9
