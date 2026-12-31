#!/usr/bin/env python3
"""Window runner of the external connectivity comparisons: 1.7.0 (#15, ``results/ext-connectivity-v1.7.0``,
whose PLAN and addenda the comments cite) and 1.9.0 (#181, ``results/ext-connectivity-v1.9.0``).

    run_xcomp_window.py prepare  --camp DIR --dataset ID [--arms A,B]          pristine data per arm
    run_xcomp_window.py window   --camp DIR --spec window.json                 one window (PLAN 8, 11, 15);
                                                                               block I: import and cold start
    run_xcomp_window.py observe  --camp DIR --arm ARM --dataset ID --plan P    one non-formal observation
    run_xcomp_window.py schedule --block G1 --arms A,B,C --seed S              print a balanced order

Every system under test runs natively, as a direct child of this process, on 127.0.0.1 (PLAN 3).
Exactly one stack runs at a time. The runner never deletes evidence: pristine data directories are
cloned (APFS ``clonefile``, ``cp -c``) into the observation's work directory, and the work directory
of the previous observation is replaced only after its checks finished. Work directories are
regenerable scratch, not evidence.

**Campaign layout** (``--camp``, on the host under ``evidence/``):

```
datasets/<id>/            xcomp gen output; traces/<id>.jsonl, plans/*.json
pristine/<kind>/<id>/     prepared data: pg-g1, pg-g2, pg-g3, neo4j, knotrel-durable
work/                     the running observation's copy (scratch)
windows/<window>/         evidence (TOOLING.md, "Window directory")
```

**Window** (``window`` subcommand). Spec: ``{"window", "block", "dataset", "arms", "rounds",
"seed", "plans": {arm: plan file}, "formal": bool, "max_minutes": 75, "retention": "all",
"knotrel_log": null}``. G3 answers are checked with the approved stale bound of 1 s and, as
sensitivity, with 250 ms and with the literal rule of PLAN 10.4 (the stage's largest marker lag); all
three results are kept. ``knotrel_log`` overrides Knotrel's ``RUST_LOG`` (``warn`` in
``config/knotrel/common.env``) for the non-formal logging A/B of S1 only; a formal window refuses it.
1. Take the host lock (an atomic ``mkdir``; a lock held by someone else, or stale, is reported and
   never removed).
2. Run the shared preflight with the campaign's thresholds and extended process pattern; stop if it
   fails. Take ``host-before.txt``. Start the memory sampler (stop rule A15) and the interference
   monitor.
3. For each observation of the balanced order: wait until the host is ready (gate), restore, start
   the stack, run ``xcomp load`` while sampling every stack process every 200 ms, stop the stack,
   assess the interval with the gate, then run every oracle check (untimed, after the stack stops).
   Before each step: the stop file (A15) and the 20 GB disk floor.
4. Repeat each INVALID observation once at the end of the window (PLAN 9.4), if the time allows
   (addendum A2, from S3): before the repeat, the time left before the maximum must cover the
   repeat and every ordinary observation still planned (planned stage durations plus
   ``OBS_ALLOWANCE_S`` each), ``CLOSE_ALLOWANCE_S`` and ``REPEAT_MARGIN_S``. A repeat that does not
   fit is recorded in ``skipped_repeats`` with its reason, and its round stays missing. Block I
   (addendum A6, after its smoke run) plans each unit at ``BLOCK_I_UNIT_S``.
5. ``host-after.txt``, ``window_conformity.py evaluate``, release the lock.

**Block I** (import and cold start, PLAN 11.1, 12.3). Spec: ``{"window", "block": "I", "dataset":
<label>, "datasets": [ids], "arms": [systems of IMPORT_SYSTEMS], "rounds": 1, "repetition": r, "seed":
r, "plans": {}, "formal": bool, "max_minutes": 75, "retention": "all"}``. One window is one
repetition over every dataset; ``dataset`` is a label, each unit's dataset is in its ``import.json``.
The units run dataset by dataset; for dataset ``i`` of repetition ``r`` the systems start at
position ``(r + i) mod 7`` of the frozen list (``import_schedule``), so every system leads equally
often. A unit (``import_unit``):

1. untimed setup: an empty data directory (``initdb`` for PostgreSQL, the distribution for Neo4j,
   an empty Knotrel directory) or, for the feeder and GDS, a clone of the arm's pristine copy; the
   server is started where the system loads into a running server, and its start is recorded;
2. ``load_s``: the bulk load (PostgreSQL schema and ``COPY``; ``neo4j-admin database import``;
   ``xcomp import``; the feeder's snapshot import until Knotrel holds every edge; the GDS initial
   projection and labelling, from the load tool's epoch to its first stage);
3. ``index_s``: PostgreSQL constraints and ``VACUUM (ANALYZE)``; the Neo4j constraint with
   ``db.awaitIndexes`` (``cypher-shell``, whose own start is recorded as ``client_baseline_s``);
   ``null`` where the load builds the index;
4. ``ready_s``: from the start of the load until the system answers its query path (Neo4j: the
   import, the start and the constraint);
5. ``first_query_s``: the first request of a one-client ``xcomp load`` on stage R1, from its
   intended to its completion time (``first.rec``); it must be ``ok`` (a correct answer);
6. ``restart_to_ready_s``: clean stop, start until ready on the same data (PGK-F: until the
   feeder has synced again; N4J-GDS: the start plus a new projection), and the edges held after
   the restart (``edges_after_restart``, ``data_kept``: Knotrel standalone keeps none).

The gate assesses each unit, and an INVALID unit runs once more at the end of the window.

**Retention** (PLAN 9.1, approved 2026-12-19): every raw record is kept. ``all`` compresses each
``.rec`` with zstd after its checks passed, verifies the archive by decompressing it and comparing its
SHA-256 with the original's, and only then removes the uncompressed copy; ``records.sha256`` keeps
the original hashes. The exported final edge set ``final-edges.csv`` (PostgreSQL, Neo4j) is treated
the same way after the final check has read it (r5, disk accounting of 2026-12-20). ``all-uncompressed``
keeps the plain files. No sampling or discarding: the former
``plan`` option (one round in four) is refused, since it needs a further authorization.

**Resource accounting** (PLAN 9.2): ``proc_pid_rusage`` (``RUSAGE_INFO_V2``) per process every
200 ms: user + system CPU, ``phys_footprint``, RSS, bytes written. Per stage, from the stage
windows the load tool records: mean cores, CPU seconds, steady memory (median of the last 10 s),
bytes written, and the change of file-backed memory (``vm_stat``). PostgreSQL's total counts
``shared_memory_size`` once plus each process's footprint (method to validate at the smoke run,
TOOLING.md). PostgreSQL's total counts the shared memory segment once: each process's footprint less
its resident pages of the segment, plus the largest such resident part (``proc_pidinfo``
``PROC_PIDREGIONINFO`` at the segment's address, the same in every forked backend). The former total
(``shared_memory_size`` + every footprint) is kept as an upper bound. Until the method is validated
(S1, against ``vmmap``), a PostgreSQL stack above the budget by the upper bound has an unresolved
budget status, never EXCEEDS_BUDGET or compliance. A stage is CLIENT_LIMITED above 1.5 load-tool
cores or 1 ms send-lateness p99 (open loop). An observation EXCEEDS_BUDGET above 6 GB of stack
memory.
"""

from __future__ import annotations

import argparse
import ctypes
import ctypes.util
import hashlib
import itertools
import json
import os
import random
import re
import shutil
import signal
import socket
import statistics
import subprocess
import sys
import threading
import time
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))
from cli_paths import confined, confined_directory  # noqa: E402
REPO = SCRIPTS.parent
CONFIG = REPO / "results/ext-connectivity-v1.7.0/config"
EVIDENCE = Path("/Users/rt/workspace/knotrel/evidence")
LOCK = EVIDENCE / ".qualification-host.lock"
CAMPAIGN = "ext-connectivity-v1.9.0"
#: The databases and their JVM are the ones of the 1.7.0 comparison, already on the host.
DATABASES = EVIDENCE / "ext-connectivity-v1.7.0" / "tools"

PG_PORT, NEO4J_BOLT, KNOTREL_PORT = 55432, 57687, 58080
#: Arm -> (stack kind, pristine kind, PostgreSQL group conf or None).
ARMS: Dict[str, Tuple[str, Optional[str], Optional[str]]] = {
    "K-CF-D": ("knotrel", "knotrel-durable", None),
    "K-CF-D-180": ("knotrel", "knotrel-durable-180", None),
    "K-BFS-D": ("knotrel", "knotrel-durable-bfs", None),
    "K-CF-M": ("knotrel", None, None),
    "PG-CTE": ("pg", "pg-g1", "g1"),
    "PG-CTE-U": ("pg", "pg-g2", "g2"),
    "PGK-F": ("pgk", "pg-g3", "g3"),
    "N4J-CY": ("neo4j", "neo4j", None),
    "N4J-GDS": ("neo4j", "neo4j-gds", None),
}
#: Block I systems (PLAN 11.1) in their frozen order: system -> (arm whose configuration and query
#: path it uses, procedure). The procedures are described in the module docstring.
IMPORT_SYSTEMS: Dict[str, Tuple[str, str]] = {
    "PG-L": ("PG-CTE", "pg-load"),
    "PG-U": ("PG-CTE-U", "pg-load"),
    "N4J": ("N4J-CY", "neo4j-import"),
    "K-D": ("K-CF-D", "knotrel-load"),
    "K-M": ("K-CF-M", "knotrel-load"),
    "PGK-F": ("PGK-F", "feeder-snapshot"),
    "N4J-GDS": ("N4J-GDS", "gds-projection"),
}
#: The first verified query of a block I unit: one client on stage R1 (W0 mix, expected answers).
FIRST_QUERY_PLAN = {"stages": [{"name": "first", "trace_stage": "R1", "mode": "closed", "clients": 1,
                                "duration_s": 1}]}
#: Knotrel version of an arm: the directory of its server under the campaign's tools. Only block V
#: compares two versions; every other arm runs the candidate.
KNOTREL_BUILD = {"K-CF-D-180": "knotrel-1.8.0"}
KNOTREL_CANDIDATE = "knotrel-1.9.0"
KNOTREL_ENV = {"K-CF-D": "k-cf-d.env", "K-CF-D-180": "k-cf-d.env", "K-BFS-D": "k-bfs-d.env", "K-CF-M": "k-cf-m.env", "PGK-F": "pgk-f.env"}
#: Added for PGK-F's block I units only, on the datasets whose feeder graph image exceeds Knotrel's
#: default import limit of 64 MiB (addendum A6, approved 2026-12-22): the limit those images need,
#: and (addendum A7) the product's default request time limit for their single-request import.
KNOTREL_IMPORT_ENV = {"PGK-F": "pgk-f-import.env"}
IMPORT_LIMIT_DATASETS = frozenset({"sparse-d4-1000000", "hub-1000000"})
#: Reference arm per block (PLAN 12.1).
REFERENCE = {"G1": "K-CF-D", "V": "K-CF-D", "K": "K-CF-D", "G2": "K-CF-M", "G3": "PGK-F"}

#: Free disk to start a window and to go on (1.9.0 plan: no window runs a container, so the 35 GB of
#: the 1.7.0 comparison, which left room for Docker, are not needed), and the extended process pattern.
MIN_DISK_GB, FLOOR_DISK_GB = 23.0, 20.0
#: Start threshold of block I windows.
MIN_DISK_GB_BLOCK_I = 23.0


def min_disk_gb(spec: Dict[str, Any]) -> float:
    """The free-space start threshold of a window (PLAN 15; block I: addendum A5)."""
    return MIN_DISK_GB_BLOCK_I if spec.get("block") == "I" else MIN_DISK_GB
EXTRA_PATTERN = (r"(^|/)postgres( |$)|java .*neo4j|(^|/)xcomp( |$)|(^|/)(xcodebuild|swift-frontend)( |$)|"
                 r"Runner\.(Listener|Worker)|knotrel-server|knotrel-pg-feeder|softwareupdated.*install")
#: Gate rules of PLAN 15 item 3: a unit with more than 0.5 core of external CPU is INVALID.
GATE_RULES = {"invalid_cpu": 0.5, "ready_cpu": 0.3}
SAMPLE_S = 0.2
# Addendum A2 (repeat time check, from S3). Fixed allowances, the same for every arm and block,
# recorded before collection; they never use a measured timing of the window being run.
#: Per observation, beyond its planned stage durations: gate wait, restore, stack start and stop,
#: oracle checks and records (S2: at most 111 s over 90 observations of every arm).
OBS_ALLOWANCE_S = 120.0
#: Addendum A6: planned time of one block I unit in the A2 repeat check (block I has no stage plan).
#: The smoke run of 2026-12-22 took at most 35 s per unit (N4J, sparse-d4-1000000); 60 s leaves room
#: for hub-1000000's twice larger graph. With ``OBS_ALLOWANCE_S`` a unit counts 180 s.
BLOCK_I_UNIT_S = 60.0
#: After the last observation: stopping the monitors, ``host-after.txt`` and the conformity record
#: (S2: at most 53 s).
CLOSE_ALLOWANCE_S = 90.0
#: Prudential margin kept free under the window's maximum.
REPEAT_MARGIN_S = 120.0
CLIENT_CORES_LIMIT, CLIENT_LATENESS_US = 1.5, 1000
BUDGET_BYTES = 6 * 10**9
#: G3 stale bounds (PLAN 10.4, approved 2026-12-19, chosen after S0 and before formal measurement):
#: the main bound decides NOT_EQUIVALENT; the others are the published sensitivity analysis.
STALE_BOUND_MAIN_MS = 1000.0
STALE_SENSITIVITY: Tuple[Tuple[str, Optional[float]], ...] = (("250ms", 250.0), ("literal", None))
#: Set to True only after the S1 validation of the PostgreSQL memory method is recorded (PLAN 9.2).
PG_MEMORY_METHOD_VALIDATED = False
RETENTIONS = ("all", "all-uncompressed")
#: Thread QoS classes of the load tool's dispatcher (``xcomp load --dispatch-qos``). A window passes
#: one value to every arm; the frozen value is decided after the S1 re-check (maintainer, 2026-12-19).
DISPATCH_QOS = ("default", "user-initiated")


class Stop(Exception):
    """A rule stops the window; ``status`` is the window's status."""

    def __init__(self, status: str, reason: str):
        super().__init__(f"{status}: {reason}")
        self.status, self.reason = status, reason


# ---------------------------------------------------------------- tools on the host

@dataclass
class Tools:
    """Paths of the products and the load tool."""

    root: Path
    xcomp: Path
    builds: Path = EVIDENCE / CAMPAIGN / "tools"

    @property
    def pgbin(self) -> Path:
        return self.root / "postgres-app-2.9.7-18/x/Postgres.app/Contents/Versions/18/bin"

    @property
    def neo4j_dist(self) -> Path:
        return self.root / "neo4j-community-2026.11.0/x/neo4j-community-2026.11.0"

    @property
    def java_home(self) -> Path:
        return next((self.root / "temurin-21.0.13.1/x").glob("*/Contents/Home"))

    def knotrel(self, arm: str) -> Path:
        """The server that ``arm`` runs (``KNOTREL_BUILD``)."""
        return self.builds / KNOTREL_BUILD.get(arm, KNOTREL_CANDIDATE) / "knotrel-server"

    @property
    def feeder(self) -> Path:
        return self.root / "feeder-1.7.0/src/integrations/postgres-feeder/target/release/knotrel-pg-feeder"

    @property
    def feeder_sql(self) -> Path:
        return self.root / "feeder-1.7.0/src/integrations/postgres-feeder/sql"


def default_tools() -> Tools:
    root = Path(os.environ.get("XCOMP_TOOLS", DATABASES))
    xcomp = Path(os.environ.get("XCOMP_BIN", REPO / "target/release/xcomp"))
    return Tools(root, xcomp)


def env_file(path: Path) -> Dict[str, str]:
    return dict(ln.split("=", 1) for ln in path.read_text().splitlines() if ln and not ln.startswith("#"))


def clean_env() -> Dict[str, str]:
    """The caller's environment without ``KNOTREL_*``: only the arm's files configure Knotrel."""
    return {k: v for k, v in os.environ.items() if not k.startswith("KNOTREL_")}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def clone_tree(src: Path, dst: Path) -> None:
    """Copy ``src`` to ``dst`` with APFS clones (no extra space until written)."""
    if dst.exists():
        shutil.rmtree(dst)
    dst.parent.mkdir(parents=True, exist_ok=True)
    r = subprocess.run(["cp", "-c", "-R", str(src), str(dst)], capture_output=True, text=True)
    if r.returncode:
        shutil.copytree(src, dst, symlinks=True)


def feeder_synced(stats: Optional[Dict[str, Any]], edges: int) -> bool:
    """Whether Knotrel, fed by the PostgreSQL feeder, is synchronized with ``edges`` edges: every edge,
    a source position and ``sync_status`` ``ready``, which Knotrel sets only once the feeder's barrier
    is accepted (the condition of ``GET /ready``). Addendum A7: an import that times out may still
    complete in Knotrel, so edges and a position alone do not show that the feeder is synchronized."""
    return bool(stats) and stats.get("edge_count") == edges and bool(stats.get("source_position")) \
        and stats.get("sync_status") == "ready"


def wait_until(check: Callable[[], bool], limit_s: float, what: str, proc: Optional[subprocess.Popen] = None) -> float:
    t0 = time.monotonic()
    while time.monotonic() - t0 < limit_s:
        if proc is not None and proc.poll() is not None:
            raise RuntimeError(f"{what}: process exited with {proc.returncode}")
        try:
            if check():
                return time.monotonic() - t0
        except Exception:  # noqa: BLE001 - not ready yet
            pass
        time.sleep(0.05)
    raise RuntimeError(f"{what}: not ready after {limit_s} s")


def port_open(port: int) -> bool:
    with socket.socket() as s:
        s.settimeout(0.2)
        return s.connect_ex(("127.0.0.1", port)) == 0


def http_json(path: str, body: Optional[dict] = None, port: int = KNOTREL_PORT) -> Any:
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(f"http://127.0.0.1:{port}{path}", data=data,
                                 headers={"Content-Type": "application/json"} if data else {})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read() or b"null")


# ---------------------------------------------------------------- stacks

@dataclass
class Stack:
    """One running stack under test: its processes (direct children) and how to stop them."""

    arm: str
    logs: Path
    procs: List[Tuple[str, subprocess.Popen]] = field(default_factory=list)
    info: Dict[str, Any] = field(default_factory=dict)
    pg_shared_bytes: int = 0
    pg_segment_address: Optional[int] = None

    def spawn(self, role: str, argv: Sequence[Any], env: Dict[str, str], cwd: Optional[Path] = None) -> subprocess.Popen:
        self.logs.mkdir(parents=True, exist_ok=True)
        log = open(self.logs / f"{role}.log", "ab")
        p = subprocess.Popen([str(a) for a in argv], env=env, cwd=cwd, stdout=log, stderr=subprocess.STDOUT,
                             start_new_session=True)
        self.procs.append((role, p))
        return p

    def pids(self) -> Dict[int, str]:
        """Every live process of the stack: the children and their descendants (PostgreSQL backends)."""
        roots = {p.pid: role for role, p in self.procs if p.poll() is None}
        if not roots:
            return {}
        table = subprocess.run(["ps", "-axo", "pid=,ppid="], capture_output=True, text=True).stdout.split()
        parent = {int(table[i]): int(table[i + 1]) for i in range(0, len(table) - 1, 2)}
        out = dict(roots)
        for pid in parent:
            q, seen = pid, 0
            while q in parent and q not in roots and seen < 16:
                q, seen = parent[q], seen + 1
            if q in roots and pid not in out:
                out[pid] = roots[q]
        return out

    def stop(self, wait_s: float = 60) -> Dict[str, Optional[int]]:
        """Stop in reverse start order: SIGINT for PostgreSQL (fast shutdown), SIGTERM otherwise."""
        codes: Dict[str, Optional[int]] = {}
        for role, p in reversed(self.procs):
            if p.poll() is None:
                p.send_signal(signal.SIGINT if role == "postgres" else signal.SIGTERM)
                try:
                    p.wait(wait_s)
                except subprocess.TimeoutExpired:
                    os.killpg(p.pid, signal.SIGKILL)
                    p.wait()
            codes[role] = p.returncode
        return codes


class Products:
    """Start, import and stop the products (procedures of ``exploration/explore.py``, PLAN 5)."""

    def __init__(self, tools: Tools, camp: Path, config: Path = CONFIG, knotrel_log: Optional[str] = None,
                 dispatch_qos: str = "default"):
        if dispatch_qos not in DISPATCH_QOS:
            raise ValueError(f"dispatch_qos: one of {DISPATCH_QOS}")
        self.t, self.camp, self.cfg = tools, camp, config
        self.knotrel_log = knotrel_log
        self.dispatch_qos = dispatch_qos

    def load_options(self) -> List[str]:
        """``xcomp load`` options that every arm gets alike (the dispatcher's thread class)."""
        return ["--dispatch-qos", self.dispatch_qos]

    # -- PostgreSQL ------------------------------------------------------------
    def psql(self, db: str, sql: str = "", stdin: Optional[Path] = None, user: str = "postgres") -> str:
        argv = [self.t.pgbin / "psql", "-X", "-q", "-At", "-v", "ON_ERROR_STOP=1", "-h", "127.0.0.1", "-p", str(PG_PORT),
                "-U", user, "-d", db]
        argv += ["-c", sql] if sql else []
        r = subprocess.run([str(a) for a in argv], input=stdin.read_bytes() if stdin else None, capture_output=True)
        if r.returncode:
            raise RuntimeError(f"psql: {r.stderr.decode()[-800:]}")
        return r.stdout.decode()

    def pg_init(self, data: Path, group: str) -> None:
        subprocess.run([str(self.t.pgbin / "initdb"), "-D", str(data), "-U", "postgres", "--auth=trust", "-E", "UTF8",
                        "--no-locale"], check=True, capture_output=True)
        shutil.copy(self.cfg / "postgresql/postgresql-common.conf", data / "common.conf")
        shutil.copy(self.cfg / f"postgresql/postgresql-{group}.conf", data / "group.conf")
        with open(data / "postgresql.conf", "a") as f:
            f.write("\ninclude 'common.conf'\ninclude 'group.conf'\n")
        if group == "g3":
            with open(data / "pg_hba.conf", "a") as f:
                f.write("host replication all 127.0.0.1/32 trust\n")

    def pg_start(self, st: Stack, data: Path) -> float:
        p = st.spawn("postgres", [self.t.pgbin / "postgres", "-D", data], clean_env())
        ready = wait_until(lambda: subprocess.run([str(self.t.pgbin / "pg_isready"), "-q", "-h", "127.0.0.1", "-p",
                                                   str(PG_PORT), "-U", "postgres"]).returncode == 0, 120, "postgres", p)
        st.pg_shared_bytes = int(self.psql("postgres", "SELECT setting::bigint * 1048576 FROM pg_settings "
                                                       "WHERE name = 'shared_memory_size'").strip() or 0)
        try:
            st.pg_segment_address = Regions().largest_near(p.pid, st.pg_shared_bytes)
        except (OSError, AttributeError):  # not macOS: the upper bound only
            st.pg_segment_address = None
        st.info["pg_segment_address"] = st.pg_segment_address
        return ready

    def pg_load_g12(self, data_dir: Path, group: str) -> Dict[str, Any]:
        """G1/G2: bare tables, COPY, constraints, VACUUM (ANALYZE), P2 function (PLAN 5.3)."""
        self.psql("postgres", "CREATE DATABASE xcomp")
        t0 = time.monotonic()
        self.psql("xcomp", (self.cfg / f"postgresql/schema-{group}.sql").read_text())
        self.psql("xcomp", "COPY nodes (id) FROM STDIN", stdin=data_dir / "nodes.csv")
        self.psql("xcomp", "COPY edges (source, target) FROM STDIN (FORMAT csv)", stdin=data_dir / "edges.csv")
        self.psql("xcomp", (self.cfg / "postgresql/constraints.sql").read_text())
        self.psql("xcomp", "VACUUM (ANALYZE) nodes, edges")
        load_s = time.monotonic() - t0
        self.psql("xcomp", (self.cfg / "postgresql/function-p2.sql").read_text())
        return {"load_s": load_s}

    def pg_load_g3(self, data_dir: Path, markers: Sequence[int]) -> Dict[str, Any]:
        """G3: the feeder's schema and publication, unchanged; nodes active, edges enabled."""
        self.psql("postgres", "CREATE DATABASE xcomp")
        self.psql("xcomp", (self.t.feeder_sql / "schema.sql").read_text())
        self.psql("xcomp", (self.t.feeder_sql / "publication.sql").read_text())
        self.psql("xcomp", "CREATE ROLE knotrel_feeder LOGIN REPLICATION; GRANT USAGE ON SCHEMA knotrel_graph TO "
                           "knotrel_feeder; GRANT SELECT ON knotrel_graph.nodes, knotrel_graph.edges TO knotrel_feeder")
        scratch = self.camp / "work/g3-load"
        scratch.mkdir(parents=True, exist_ok=True)
        ids = (data_dir / "nodes.csv").read_text().split() + [str(m) for m in markers]
        (scratch / "nodes.tsv").write_text("".join(f"{v}\ttrue\n" for v in ids))
        (scratch / "edges.tsv").write_text("".join(f"{ln.replace(',', chr(9))}\ttrue\n"
                                                   for ln in (data_dir / "edges.csv").read_text().split()))
        t0 = time.monotonic()
        self.psql("xcomp", "COPY knotrel_graph.nodes (id, active) FROM STDIN", stdin=scratch / "nodes.tsv")
        self.psql("xcomp", "COPY knotrel_graph.edges (source, target, enabled) FROM STDIN", stdin=scratch / "edges.tsv")
        self.psql("xcomp", "VACUUM (ANALYZE) knotrel_graph.nodes, knotrel_graph.edges")
        shutil.rmtree(scratch)
        return {"load_s": time.monotonic() - t0}

    # -- Neo4j -----------------------------------------------------------------
    def neo4j_env(self, home: Path) -> Dict[str, str]:
        return {**clean_env(), "JAVA_HOME": str(self.t.java_home), "NEO4J_HOME": str(home)}

    def neo4j_home(self, home: Path, gds: bool) -> None:
        """A copy of the distribution with the reviewed overrides, plus the GDS jar for N4J-GDS."""
        clone_tree(self.t.neo4j_dist, home)
        if gds:
            jar = next((home / "products").glob("neo4j-graph-data-science-*.jar"))
            shutil.copy(jar, home / "plugins/")
        with open(home / "conf/neo4j.conf", "a") as f:
            f.write("\n" + (self.cfg / "neo4j/neo4j-overrides.conf").read_text())

    def neo4j_start(self, st: Stack, home: Path) -> float:
        p = st.spawn("neo4j", [home / "bin/neo4j", "console"], self.neo4j_env(home), cwd=home)
        return wait_until(lambda: port_open(NEO4J_BOLT) and self.cypher(home, "RETURN 1") is not None, 300, "neo4j", p)

    def cypher(self, home: Path, query: str) -> str:
        r = subprocess.run([str(home / "bin/cypher-shell"), "-a", f"neo4j://127.0.0.1:{NEO4J_BOLT}", "--format", "plain",
                            query], env=self.neo4j_env(home), capture_output=True, text=True, timeout=600)
        if r.returncode:
            raise RuntimeError(f"cypher-shell: {r.stderr[-800:]}")
        return r.stdout

    def neo4j_import(self, home: Path, data_dir: Path, markers: Sequence[int]) -> Dict[str, Any]:
        scratch = self.camp / "work/neo4j-import"
        scratch.mkdir(parents=True, exist_ok=True)
        ids = (data_dir / "nodes.csv").read_text().split() + [str(m) for m in markers]
        (scratch / "nodes.csv").write_text("nodeid:ID(V),id:long\n" + "".join(f"{v},{v}\n" for v in ids))
        (scratch / "rels.csv").write_text(":START_ID(V),:END_ID(V)\n" + (data_dir / "edges.csv").read_text())
        t0 = time.monotonic()
        r = subprocess.run([str(home / "bin/neo4j-admin"), "database", "import", "full", "neo4j",
                            "--overwrite-destination", f"--nodes=V={scratch / 'nodes.csv'}",
                            f"--relationships=E={scratch / 'rels.csv'}"], env=self.neo4j_env(home), capture_output=True,
                           text=True)
        if r.returncode:
            raise RuntimeError(r.stdout[-1500:] + r.stderr[-1500:])
        shutil.rmtree(scratch)
        return {"import_s": time.monotonic() - t0}

    def neo4j_constraint(self, home: Path) -> float:
        t0 = time.monotonic()
        text = "\n".join(ln for ln in (self.cfg / "neo4j/schema.cypher").read_text().splitlines()
                         if ln.strip() and not ln.startswith("//"))
        self.cypher(home, text)
        self.cypher(home, "CALL db.awaitIndexes(600)")
        return time.monotonic() - t0

    # -- Knotrel ---------------------------------------------------------------
    def knotrel_env(self, arm: str, data: Optional[Path], import_dataset: Optional[str] = None) -> Dict[str, str]:
        """Knotrel's environment: ``common.env``, the arm's file and, for a block I unit
        (``import_dataset``) of an arm in ``KNOTREL_IMPORT_ENV`` on a dataset of
        ``IMPORT_LIMIT_DATASETS``, that file too (addendum A6)."""
        env = {**clean_env(), **env_file(self.cfg / "knotrel/common.env"), **env_file(self.cfg / "knotrel" / KNOTREL_ENV[arm])}
        if arm in KNOTREL_IMPORT_ENV and import_dataset in IMPORT_LIMIT_DATASETS:
            env.update(env_file(self.cfg / "knotrel" / KNOTREL_IMPORT_ENV[arm]))
        if data is not None:
            env["KNOTREL_DATA_DIR"] = str(data)
        if self.knotrel_log is not None:  # S1 logging A/B only; formal windows refuse it
            env["RUST_LOG"] = self.knotrel_log
        return env

    def knotrel_start(self, st: Stack, arm: str, data: Optional[Path], import_dataset: Optional[str] = None) -> float:
        p = st.spawn("knotrel", [self.t.knotrel(arm)], self.knotrel_env(arm, data, import_dataset))
        ready = wait_until(lambda: http_json("/v1/info") is not None, 120, "knotrel", p)
        st.info["knotrel_info"] = http_json("/v1/info")
        return ready

    def knotrel_import(self, data_dir: Path, markers: Optional[Sequence[int]] = None, bulk: bool = False
                       ) -> Dict[str, Any]:
        """Load a dataset: with ``bulk`` through the bulk import of a durable graph (new in 1.8), else
        in batches."""
        argv = [str(self.t.xcomp), "import", "--dataset", str(data_dir), "--knotrel", f"127.0.0.1:{KNOTREL_PORT}"]
        if bulk:
            argv.append("--bulk")
        if markers:
            argv += ["--markers", ",".join(map(str, markers))]
        r = subprocess.run(argv, capture_output=True, text=True)
        if r.returncode:
            raise RuntimeError(f"xcomp import: {r.stderr[-800:]}")
        return json.loads(r.stdout.strip().splitlines()[-1])

    def feeder_env(self) -> Dict[str, str]:
        return {**clean_env(), "KNOTREL_PG_HOST": "127.0.0.1", "KNOTREL_PG_PORT": str(PG_PORT),
                "KNOTREL_PG_USER": "knotrel_feeder", "KNOTREL_PG_DATABASE": "xcomp",
                "KNOTREL_URL": f"http://127.0.0.1:{KNOTREL_PORT}", "RUST_LOG": "info"}

    # -- per arm ---------------------------------------------------------------
    def prepare(self, arm: str, dataset: Path, markers: Sequence[int]) -> Dict[str, Any]:
        """Build the pristine data directory of ``arm`` on ``dataset`` (idempotent: kept if present)."""
        kind, pristine, group = ARMS[arm]
        if pristine is None:
            return {"arm": arm, "pristine": None}
        dst = self.camp / "pristine" / pristine / dataset.name
        if (dst / "PREPARED.json").exists():
            return json.loads((dst / "PREPARED.json").read_text())
        tmp = dst.with_name(dst.name + ".partial")
        if tmp.exists():
            shutil.rmtree(tmp)
        tmp.mkdir(parents=True)
        st = Stack(arm, self.camp / "work/prepare-logs" / f"{arm}-{dataset.name}")
        rec: Dict[str, Any] = {"arm": arm, "dataset": dataset.name, "dataset_json": json.loads((dataset / "dataset.json").read_text())}
        try:
            if kind in ("pg", "pgk"):
                self.pg_init(tmp / "pg", group)
                self.pg_start(st, tmp / "pg")
                rec.update(self.pg_load_g3(dataset, markers) if kind == "pgk" else self.pg_load_g12(dataset, group))
            elif kind == "neo4j":
                home = tmp / "home"
                self.neo4j_home(home, arm == "N4J-GDS")
                rec.update(self.neo4j_import(home, dataset, markers if arm == "N4J-GDS" else ()))
                self.neo4j_start(st, home)
                rec["constraint_s"] = self.neo4j_constraint(home)
            else:
                self.knotrel_start(st, arm, tmp / "knotrel")
                rec.update(self.knotrel_import(dataset, bulk=True))
        finally:
            rec["stop"] = st.stop()
        rec["prepared_unix"] = time.time()
        (tmp / "PREPARED.json").write_text(json.dumps(rec, indent=2) + "\n")
        tmp.rename(dst)
        return rec

    def start(self, arm: str, dataset: Path, work: Path, logs: Path, markers: Sequence[int]) -> Stack:
        """Restore the pristine copy into ``work`` and start the arm's stack; ``info`` gets ready times."""
        kind, pristine, _ = ARMS[arm]
        st = Stack(arm, logs)
        t0 = time.monotonic()
        if pristine is not None:
            clone_tree(self.camp / "pristine" / pristine / dataset.name, work)
        else:
            work.mkdir(parents=True, exist_ok=True)
        st.info["restore_s"] = time.monotonic() - t0
        t0 = time.monotonic()
        try:
            if kind == "pg":
                self.pg_start(st, work / "pg")
            elif kind == "neo4j":
                # GC files copied from the pristine data describe the import: set them aside, so the
                # heap figures (jvm_heap) describe this run only.
                old = work / "home" / "logs" / "prepare-gc"
                old.mkdir(parents=True, exist_ok=True)
                for f in (work / "home" / "logs").glob("gc.log*"):
                    f.rename(old / f.name)
                self.neo4j_start(st, work / "home")
            elif kind == "knotrel":
                self.knotrel_start(st, arm, work / "knotrel" if pristine else None)
                if pristine is None:
                    st.info["import"] = self.knotrel_import(dataset)
            else:  # PGK-F: PostgreSQL, then Knotrel source_managed, then the feeder's snapshot import
                self.pg_start(st, work / "pg")
                self.knotrel_start(st, arm, None)
                st.info["initial_sync_s"] = self.feeder_sync(st, dataset)
        except BaseException:
            st.stop()
            raise
        st.info["start_to_ready_s"] = time.monotonic() - t0
        return st

    def feeder_sync(self, st: Stack, dataset: Path) -> float:
        """Check the feeder, start it and wait for its snapshot import: Knotrel holds every edge of
        ``dataset`` and a source position. Returns the seconds from the feeder's start."""
        chk = subprocess.run([str(self.t.feeder), "check"], env=self.feeder_env(), capture_output=True, text=True)
        st.info["feeder_check"] = {"exit": chk.returncode, "tail": (chk.stdout + chk.stderr)[-600:]}
        if chk.returncode:
            raise RuntimeError(f"feeder check failed: {chk.stderr[-400:]}")
        edges = edge_lines(dataset)
        t0 = time.monotonic()
        p = st.spawn("feeder", [self.t.feeder], self.feeder_env())
        wait_until(lambda: feeder_synced(http_json("/v1/stats"), edges), 600, "feeder initial sync", p)
        return time.monotonic() - t0

    # -- block I ---------------------------------------------------------------
    def import_unit(self, system: str, dataset: Path, work: Path, logs: Path, markers: Sequence[int]
                    ) -> Tuple[Dict[str, Any], Stack]:
        """Steps 1-4 of a block I unit (module docstring) on an empty ``work``. Returns the timings
        and the running stack; ``load_s`` of N4J-GDS is filled from the first query's load run."""
        arm, procedure = IMPORT_SYSTEMS[system]
        kind, pristine, group = ARMS[arm]
        st = Stack(arm, logs)
        rec: Dict[str, Any] = {"system": system, "arm": arm, "procedure": procedure, "dataset": dataset.name,
                               "load_s": None, "index_s": None, "ready_s": None}
        if work.exists():
            shutil.rmtree(work)
        work.mkdir(parents=True)
        try:
            if procedure == "pg-load":
                self.pg_init(work / "pg", group)
                rec["server_start_s"] = self.pg_start(st, work / "pg")
                self.psql("postgres", "CREATE DATABASE xcomp")
                t0 = time.monotonic()
                self.psql("xcomp", (self.cfg / f"postgresql/schema-{group}.sql").read_text())
                self.psql("xcomp", "COPY nodes (id) FROM STDIN", stdin=dataset / "nodes.csv")
                self.psql("xcomp", "COPY edges (source, target) FROM STDIN (FORMAT csv)", stdin=dataset / "edges.csv")
                rec["load_s"] = time.monotonic() - t0
                t1 = time.monotonic()
                self.psql("xcomp", (self.cfg / "postgresql/constraints.sql").read_text())
                self.psql("xcomp", "VACUUM (ANALYZE) nodes, edges")
                rec["index_s"] = time.monotonic() - t1
                self.psql("xcomp", (self.cfg / "postgresql/function-p2.sql").read_text())
                rec["ready_s"] = time.monotonic() - t0
            elif procedure == "neo4j-import":
                home = work / "home"
                self.neo4j_home(home, gds=False)
                t0 = time.monotonic()
                rec["load_s"] = self.neo4j_import(home, dataset, ())["import_s"]
                rec["server_start_s"] = self.neo4j_start(st, home)
                c0 = time.monotonic()
                self.cypher(home, "RETURN 1")
                rec["client_baseline_s"] = time.monotonic() - c0
                rec["index_s"] = self.neo4j_constraint(home)
                rec["ready_s"] = time.monotonic() - t0
            elif procedure == "knotrel-load":
                rec["server_start_s"] = self.knotrel_start(st, arm, work / "knotrel" if pristine else None, import_dataset=dataset.name)
                t0 = time.monotonic()
                rec["import"] = self.knotrel_import(dataset, bulk=pristine is not None)
                rec["load_s"] = rec["ready_s"] = time.monotonic() - t0
            elif procedure == "feeder-snapshot":
                clone_tree(self.camp / "pristine" / pristine / dataset.name, work)
                rec["server_start_s"] = self.pg_start(st, work / "pg") + self.knotrel_start(st, arm, None, import_dataset=dataset.name)
                rec["load_s"] = rec["ready_s"] = self.feeder_sync(st, dataset)
            elif procedure == "gds-projection":
                clone_tree(self.camp / "pristine" / pristine / dataset.name, work)
                rec["server_start_s"] = self.neo4j_start(st, work / "home")
            else:
                raise ValueError(f"unknown procedure {procedure}")
        except BaseException:
            st.stop()
            raise
        return rec, st

    def restart(self, system: str, st: Stack, dataset: Path, work: Path, logs: Path) -> Tuple[float, Stack]:
        """Step 6 of a block I unit: clean stop, then start on the same data until ready. Returns the
        seconds from the start of the new processes and the new stack (N4J-GDS: without the
        projection, which the caller adds)."""
        arm, procedure = IMPORT_SYSTEMS[system]
        kind, pristine, _ = ARMS[arm]
        st.info["stop_before_restart"] = st.stop()
        new = Stack(arm, logs)
        t0 = time.monotonic()
        try:
            if kind == "pg":
                self.pg_start(new, work / "pg")
            elif kind == "neo4j":
                self.neo4j_start(new, work / "home")
            elif kind == "knotrel":
                self.knotrel_start(new, arm, work / "knotrel" if pristine else None, import_dataset=dataset.name)
            else:
                self.pg_start(new, work / "pg")
                self.knotrel_start(new, arm, None, import_dataset=dataset.name)
                self.feeder_sync(new, dataset)
        except BaseException:
            new.stop()
            raise
        return time.monotonic() - t0, new

    def edges_held(self, system: str, work: Path) -> Optional[int]:
        """Edges the running system holds (untimed): ``count(*)`` of PostgreSQL's edges, the Neo4j
        relationship count, or Knotrel's ``edge_count``."""
        arm, _ = IMPORT_SYSTEMS[system]
        kind = ARMS[arm][0]
        if kind == "pg":
            return int(self.psql("xcomp", "SELECT count(*) FROM edges").strip())
        if kind == "neo4j":
            out = self.cypher(work / "home", "MATCH ()-[r:E]->() RETURN count(r) AS n").split()
            return int(out[-1])
        return int(http_json("/v1/stats").get("edge_count"))

    def endpoints(self, arm: str) -> List[str]:
        return ["--knotrel", f"127.0.0.1:{KNOTREL_PORT}", "--pg",
                f"host=127.0.0.1 port={PG_PORT} user=postgres dbname=xcomp", "--neo4j", f"127.0.0.1:{NEO4J_BOLT}"]


# ---------------------------------------------------------------- resource sampling

class RusageInfoV2(ctypes.Structure):
    """``struct rusage_info_v2`` of ``<sys/resource.h>``."""

    _fields_ = [("uuid", ctypes.c_uint8 * 16)] + [(n, ctypes.c_uint64) for n in (
        "user_time", "system_time", "pkg_idle_wkups", "interrupt_wkups", "pageins", "wired_size", "resident_size",
        "phys_footprint", "proc_start_abstime", "proc_exit_abstime", "child_user_time", "child_system_time",
        "child_pkg_idle_wkups", "child_interrupt_wkups", "child_pageins", "child_elapsed_abstime",
        "diskio_bytesread", "diskio_byteswritten")]


class MachTimebase(ctypes.Structure):
    _fields_ = [("numer", ctypes.c_uint32), ("denom", ctypes.c_uint32)]


class Rusage:
    """``proc_pid_rusage`` through ctypes; CPU times converted from Mach units to ns."""

    def __init__(self) -> None:
        self.lib = ctypes.CDLL(ctypes.util.find_library("proc") or "/usr/lib/libSystem.B.dylib", use_errno=True)
        tb = MachTimebase()
        ctypes.CDLL("/usr/lib/libSystem.B.dylib").mach_timebase_info(ctypes.byref(tb))
        self.ns_per_tick = tb.numer / tb.denom

    def read(self, pid: int) -> Optional[Dict[str, int]]:
        info = RusageInfoV2()
        if self.lib.proc_pid_rusage(ctypes.c_int(pid), ctypes.c_int(2), ctypes.byref(info)) != 0:
            return None
        return {"cpu_ns": int((info.user_time + info.system_time) * self.ns_per_tick),
                "footprint": info.phys_footprint, "rss": info.resident_size, "written": info.diskio_byteswritten}


class RegionInfo(ctypes.Structure):
    """``struct proc_regioninfo`` of ``<sys/proc_info.h>`` (natural alignment, as in C)."""

    _fields_ = [("protection", ctypes.c_uint32), ("max_protection", ctypes.c_uint32),
                ("inheritance", ctypes.c_uint32), ("flags", ctypes.c_uint32), ("offset", ctypes.c_uint64)] + [
        (n, ctypes.c_uint32) for n in (
            "behavior", "user_wired_count", "user_tag", "pages_resident", "pages_shared_now_private",
            "pages_swapped_out", "pages_dirtied", "ref_count", "shadow_depth", "share_mode",
            "private_pages_resident", "shared_pages_resident", "obj_id", "depth")] + [
        ("address", ctypes.c_uint64), ("size", ctypes.c_uint64)]


PROC_PIDREGIONINFO = 7
PAGE_BYTES = os.sysconf("SC_PAGE_SIZE") if hasattr(os, "sysconf") else 16384


class Regions:
    """Memory regions of a process through ``proc_pidinfo(PROC_PIDREGIONINFO)``. For a process of the
    same user no privilege is needed. One call per region, O(1) each."""

    def __init__(self) -> None:
        self.lib = ctypes.CDLL(ctypes.util.find_library("proc") or "/usr/lib/libSystem.B.dylib", use_errno=True)

    def at(self, pid: int, address: int) -> Optional[RegionInfo]:
        """The region that contains ``address``, or the next one above it; None if there is none."""
        info = RegionInfo()
        n = self.lib.proc_pidinfo(ctypes.c_int(pid), ctypes.c_int(PROC_PIDREGIONINFO), ctypes.c_uint64(address),
                                  ctypes.byref(info), ctypes.c_int(ctypes.sizeof(info)))
        return info if n == ctypes.sizeof(info) else None

    def resident_in(self, pid: int, address: int) -> int:
        """Resident bytes of the region that starts at ``address`` in ``pid`` (0 if it has none there)."""
        r = self.at(pid, address)
        return r.pages_resident * PAGE_BYTES if r is not None and r.address == address else 0

    def largest_near(self, pid: int, expected: int, limit: int = 100_000) -> Optional[int]:
        """Start address of the region of ``pid`` whose size is closest to ``expected`` bytes, among
        regions of at least half that size: PostgreSQL's main shared memory segment, found once per
        start in the postmaster. O(regions)."""
        best, addr = None, 0
        for _ in range(limit):
            r = self.at(pid, addr)
            if r is None or r.size == 0:
                break
            if r.size >= expected // 2 and (best is None or abs(r.size - expected) < abs(best[1] - expected)):
                best = (r.address, r.size)
            addr = r.address + r.size
        return best[0] if best else None


def vm_stat_bytes(text: Optional[str] = None) -> Dict[str, Optional[int]]:
    """Host memory from one ``vm_stat`` call, in bytes: ``file_backed`` (the OS file cache, PLAN 9.2)
    and ``anonymous``, the anonymous pages plus the pages the compressor holds (process memory of
    every process on the host, file cache excluded). ``text`` replaces the call (tests)."""
    out = subprocess.run(["vm_stat"], capture_output=True, text=True).stdout if text is None else text
    page = int(re.search(r"page size of (\d+)", out).group(1)) if "page size of" in out else 16384

    def pages(key: str) -> Optional[int]:
        m = re.search(re.escape(key) + r":\s+(\d+)", out)
        return int(m.group(1)) if m else None

    anon, comp, fb = pages("Anonymous pages"), pages("Pages occupied by compressor"), pages("File-backed pages")
    return {"file_backed": fb * page if fb is not None else None,
            "anonymous": (anon + comp) * page if None not in (anon, comp) else None}


def file_backed_bytes() -> Optional[int]:
    """File-backed pages of ``vm_stat`` in bytes (the OS file cache, PLAN 9.2)."""
    return vm_stat_bytes()["file_backed"]


#: Idle baseline of the host-anonymous method: samples before the stack starts and after it stops.
HOST_BASELINE_S = 6.0
HOST_BASELINE_INTERVAL_S = 0.5


def idle_baseline(seconds: float = HOST_BASELINE_S, interval: float = HOST_BASELINE_INTERVAL_S,
                  read: Callable[[], Optional[int]] = lambda: vm_stat_bytes()["anonymous"],
                  sleep: Callable[[float], None] = time.sleep) -> Dict[str, Any]:
    """The host's anonymous memory while no stack runs: median, range and every sample, over
    ``seconds`` (S1 experiment approved on 2026-12-19). The median is the zero of the
    host-anonymous method; the range is the background noise of that zero. O(seconds/interval)."""
    xs = []
    for i in range(max(1, int(round(seconds / interval)))):
        if i:
            sleep(interval)
        v = read()
        if v is not None:
            xs.append(v)
    if not xs:
        return {"median": None, "min": None, "max": None, "samples": []}
    return {"median": int(statistics.median(xs)), "min": min(xs), "max": max(xs), "samples": xs}


class Sampler(threading.Thread):
    """Samples the stack and the load tool every 200 ms into ``samples.jsonl``."""

    def __init__(self, stack: Stack, load_pid: Callable[[], Optional[int]], out: Path, interval: float = SAMPLE_S):
        super().__init__(daemon=True)
        self.stack, self.load_pid, self.out, self.interval = stack, load_pid, out, interval
        self.halt = threading.Event()
        self.ru = Rusage()
        self.regions = Regions() if stack.pg_segment_address is not None else None

    def sample(self) -> Dict[str, Any]:
        procs = {}
        pids = self.stack.pids()
        lp = self.load_pid()
        if lp:
            pids[lp] = "load"
        for pid, role in pids.items():
            r = self.ru.read(pid)
            if r:
                procs[str(pid)] = {"role": role, **r}
                if self.regions is not None and role != "load":
                    procs[str(pid)]["shared_resident"] = self.regions.resident_in(pid, self.stack.pg_segment_address)
        host = vm_stat_bytes()
        return {"t": time.time(), "procs": procs, "file_backed": host["file_backed"], "host_anon": host["anonymous"],
                "pg_shared": self.stack.pg_shared_bytes}

    def run(self) -> None:
        with open(self.out, "a") as f:
            nxt = time.monotonic()
            while not self.halt.is_set():
                f.write(json.dumps(self.sample()) + "\n")
                f.flush()
                nxt += self.interval
                self.halt.wait(max(0.0, nxt - time.monotonic()))

    def stop(self) -> None:
        self.halt.set()
        self.join(10)


def stack_total(sample: Dict[str, Any], pg: bool) -> Tuple[int, int, int]:
    """(total, sum of footprints, sum of RSS) of the stack in one sample (PLAN 9.2).

    A process's ``phys_footprint`` includes the pages of PostgreSQL's shared segment that it has
    touched, so summing footprints counts those pages once per backend (S0 report, finding 5).
    PostgreSQL's total is Σ(footprint − resident part of the segment) + the largest resident part:
    every touched shared page once, every private page once. Samples without per-process segment data
    (not macOS, or recorded before this method) fall back to :func:`stack_total_upper`."""
    stack = [p for p in sample["procs"].values() if p["role"] != "load"]
    fp = sum(p["footprint"] for p in stack)
    rss = sum(p["rss"] for p in stack)
    if not pg:
        return fp, fp, rss
    if not stack or any("shared_resident" not in p for p in stack):
        return stack_total_upper(sample, pg), fp, rss
    shared = [min(p["shared_resident"], p["footprint"]) for p in stack]
    return fp - sum(shared) + max(shared), fp, rss


def stack_total_upper(sample: Dict[str, Any], pg: bool) -> int:
    """The former total: ``shared_memory_size`` + every footprint for PostgreSQL. It counts the whole
    segment, touched or not, plus its touched pages again in every process: an upper bound."""
    fp = sum(p["footprint"] for p in sample["procs"].values() if p["role"] != "load")
    return fp + (sample.get("pg_shared") or 0) if pg else fp


def budget_status(peak: int, upper_peak: int, pg: bool, validated: bool = PG_MEMORY_METHOD_VALIDATED) -> str:
    """``WITHIN``, ``EXCEEDS`` or ``UNRESOLVED`` against the 6 GB budget (PLAN 9.2, approved condition 4).
    A PostgreSQL stack whose method is not validated is decided by its upper bound only when that bound
    is within the budget; otherwise its status is UNRESOLVED, never EXCEEDS or WITHIN."""
    if pg and not validated:
        return "WITHIN" if upper_peak <= BUDGET_BYTES else "UNRESOLVED"
    return "EXCEEDS" if peak > BUDGET_BYTES else "WITHIN"


def counter_increase(samples: Sequence[Dict[str, Any]], i0: int, i1: int,
                     field: str, keep: Callable[[Dict[str, Any]], bool]) -> int:
    """Increase of a cumulative per-process counter (``cpu_ns``, ``written``) between samples ``i0``
    and ``i1`` of ``samples``, summed over every process that ``keep`` selects.

    The increase is summed interval by interval: a process seen in both samples of an interval adds
    its difference; a process first seen in the later sample was born inside the interval and adds
    its whole counter; a counter that went down (PID reused) restarts the same way. A process that
    exits keeps what it accrued up to its last sample, so only its activity after that sample (at
    most one sampling interval) is missed. Differencing the totals of the first and last samples
    instead loses every process that starts or exits inside the stage, as PostgreSQL backends do
    when connections are replaced (S0 report, revision 2). O(samples × processes) time."""
    total = 0
    for j in range(i0 + 1, i1 + 1):
        before, after = samples[j - 1]["procs"], samples[j]["procs"]
        for pid, p in after.items():
            if not keep(p):
                continue
            prev = before.get(pid)
            now = p[field]
            total += now - prev[field] if prev is not None and now >= prev[field] else now
    return total


def host_increase(samples: Sequence[Dict[str, Any]], baseline: Optional[int]) -> Optional[int]:
    """Host-anonymous method, in bytes: the median over ``samples`` of the host's anonymous memory
    minus the load tool's ``phys_footprint`` (the load tool runs on the same host but is not part of
    the stack), minus the idle ``baseline`` taken before the stack and the load tool started.
    None without a baseline or a host reading. Every product is measured the same way."""
    xs = [s["host_anon"] - sum(p["footprint"] for p in s["procs"].values() if p["role"] == "load")
          for s in samples if s.get("host_anon") is not None]
    return int(statistics.median(xs)) - baseline if xs and baseline is not None else None


def resources(samples: List[Dict[str, Any]], stages: Dict[str, Tuple[float, float]], pg: bool,
              lateness_p99_us: Dict[str, Optional[float]], open_stages: Sequence[str],
              host_before: Optional[Dict[str, Any]] = None, host_after: Optional[Dict[str, Any]] = None
              ) -> Dict[str, Any]:
    """Per-stage resource figures from samples and stage intervals (unix seconds).

    ``host_before`` and ``host_after`` are the idle baselines of the host-anonymous method
    (``idle_baseline``): its figures are the increase of the host's anonymous memory over
    ``host_before``, the same measurement for every product (experimental until S1 validates it)."""
    base = (host_before or {}).get("median")

    def is_load(p: Dict[str, Any]) -> bool:
        return p["role"] == "load"

    def is_stack(p: Dict[str, Any]) -> bool:
        return p["role"] != "load"

    out: Dict[str, Any] = {"stages": {}, "memory_method": (
        "PostgreSQL: sum of (phys_footprint - resident part of the shared segment) + the largest resident part "
        "(shared segment once); upper bound: shared_memory_size + sum of phys_footprint. Others: sum of "
        "phys_footprint."), "pg_memory_method_validated": PG_MEMORY_METHOD_VALIDATED}
    for name, (t0, t1) in stages.items():
        idx = [i for i, s in enumerate(samples) if t0 <= s["t"] <= t1]
        inside = [samples[i] for i in idx]
        if len(inside) < 2:
            out["stages"][name] = {"seconds": t1 - t0, "samples": len(inside), "insufficient_samples": True}
            continue
        a, b = inside[0], inside[-1]
        dt = b["t"] - a["t"]
        st_cpu = counter_increase(samples, idx[0], idx[-1], "cpu_ns", is_stack) / 1e9
        ld_cpu = counter_increase(samples, idx[0], idx[-1], "cpu_ns", is_load) / 1e9
        tail = [s for s in inside if s["t"] >= t1 - 10]
        totals = [stack_total(s, pg) for s in tail]
        reasons = []
        if dt > 0 and ld_cpu / dt > CLIENT_CORES_LIMIT:
            reasons.append(f"load tool {ld_cpu / dt:.2f} cores > {CLIENT_CORES_LIMIT}")
        lat = lateness_p99_us.get(name)
        if name in open_stages and lat is not None and lat > CLIENT_LATENESS_US:
            reasons.append(f"send lateness p99 {lat} us > {CLIENT_LATENESS_US}")
        fb = [s["file_backed"] for s in (a, b)]
        out["stages"][name] = {
            "seconds": t1 - t0, "samples": len(inside),
            "stack_cpu_s": st_cpu, "stack_cores_mean": st_cpu / dt if dt else None,
            "load_cpu_s": ld_cpu, "load_cores_mean": ld_cpu / dt if dt else None,
            "stack_total_steady_bytes": int(statistics.median(t[0] for t in totals)),
            "stack_footprint_steady_bytes": int(statistics.median(t[1] for t in totals)),
            "stack_rss_steady_bytes": int(statistics.median(t[2] for t in totals)),
            "stack_total_upper_steady_bytes": int(statistics.median(stack_total_upper(s, pg) for s in tail)),
            "host_anon_increase_steady_bytes": host_increase(tail, base),
            "stack_disk_written_bytes": counter_increase(samples, idx[0], idx[-1], "written", is_stack),
            "file_cache_delta_bytes": fb[1] - fb[0] if None not in fb else None,
            "client_limited": bool(reasons), "client_limited_reasons": reasons}
    peaks = [stack_total(s, pg) for s in samples] or [(0, 0, 0)]
    load_rss = [p["rss"] for s in samples for p in s["procs"].values() if p["role"] == "load"] or [0]
    peak = max(t[0] for t in peaks)
    upper = max((stack_total_upper(s, pg) for s in samples), default=0)
    status = budget_status(peak, upper, pg)
    out["observation"] = {"stack_total_peak_bytes": peak, "stack_total_upper_peak_bytes": upper,
                          "stack_rss_peak_bytes": max(t[2] for t in peaks),
                          "load_rss_peak_bytes": max(load_rss), "budget_status": status,
                          "exceeds_budget": {"EXCEEDS": True, "WITHIN": False}.get(status),
                          "jvm_heap_used_peak_bytes": None, "samples": len(samples)}
    peak_inc = max((v for v in (host_increase([s], base) for s in samples) if v is not None), default=None)
    after = (host_after or {}).get("median")
    out["host_anonymous"] = {
        "method": "increase of the host's anonymous + compressed memory (vm_stat), less the load tool's "
                  "footprint, over the idle median before the stack started; experimental (S1)",
        "baseline_before": host_before, "baseline_after": host_after,
        "drift_bytes": after - base if None not in (after, base) else None}
    out["observation"]["host_anon_increase_peak_bytes"] = peak_inc
    return out


GC_PAUSE = re.compile(r"\]\[gc +\] GC\(\d+\) Pause .*? (\d+)([KMG])->(\d+)([KMG])\((\d+)([KMG])\) ([0-9.]+)ms")
UNIT = {"K": 1 << 10, "M": 1 << 20, "G": 1 << 30}


def jvm_heap(logs: Path) -> Optional[Dict[str, Any]]:
    """Heap figures of one Neo4j run from its unified GC log (``logs/gc.log*``): the largest heap
    in use before a pause (an upper estimate of the peak in use, at 1 MB region granularity), the
    largest live set after a pause, the committed heap, and the pauses. None without a GC log."""
    files = sorted(logs.glob("gc.log*"))
    if not files:
        return None
    before, after, committed, pauses, pause_ms = 0, 0, 0, 0, 0.0
    for f in files:
        for ln in f.read_text(errors="replace").splitlines():
            m = GC_PAUSE.search(ln)
            if m:
                before = max(before, int(m[1]) * UNIT[m[2]])
                after = max(after, int(m[3]) * UNIT[m[4]])
                committed = max(committed, int(m[5]) * UNIT[m[6]])
                pauses += 1
                pause_ms += float(m[7])
    return {"heap_used_before_gc_peak_bytes": before, "heap_live_after_gc_peak_bytes": after,
            "heap_committed_bytes": committed, "gc_pauses": pauses, "gc_pause_total_ms": round(pause_ms, 3),
            "method": "unified GC log, pause lines: before->after(committed); observation-level"}


# ---------------------------------------------------------------- schedules (PLAN 11.2)

def g1_order(arms: Sequence[str], seed: int) -> List[List[str]]:
    """The six permutations of three arms, each once, in an order drawn from ``seed``. Each arm is
    first, second and third twice; each ordered pair of arms is adjacent within a round twice."""
    perms = [list(p) for p in itertools.permutations(arms)]
    random.Random(seed).shuffle(perms)
    return perms


def abba_order(arms: Sequence[str], quartets: int, seed: int) -> List[List[str]]:
    """Two-arm blocks: quartet 1 ABBA, quartet 2 BAAB; which arm is A is drawn from ``seed``.
    Each element is one round (a single observation)."""
    a, b = list(arms)
    if random.Random(seed).random() < 0.5:
        a, b = b, a
    seq = []
    for q in range(quartets):
        seq += [a, b, b, a] if q % 2 == 0 else [b, a, a, b]
    return [[x] for x in seq]


def import_order(systems: Sequence[str], repetition: int) -> List[str]:
    """Block I: repetition r starts at system r mod len(systems) of the frozen list."""
    k = repetition % len(systems)
    return list(systems[k:]) + list(systems[:k])


def import_schedule(systems: Sequence[str], datasets: Sequence[str], repetition: int) -> List[Dict[str, Any]]:
    """Block I units of one repetition in run order: dataset by dataset in the frozen order, the
    systems of dataset ``i`` rotated to start at ``(repetition + i) mod len(systems)``. Round
    ``i + 1`` identifies the dataset in the analyzer's units."""
    out = []
    for i, ds in enumerate(datasets):
        for sysname in import_order(systems, repetition + i):
            out.append({"arm": sysname, "round": i + 1, "dataset": ds, "position": len(out)})
    return out


def schedule(block: str, arms: Sequence[str], rounds: int, seed: int) -> List[Dict[str, Any]]:
    """Observations of a window in run order: ``{arm, round, position}``."""
    if block == "G1":
        if len(arms) != 3 or rounds != 6:
            raise ValueError("G1 has three arms and six rounds")
        order = g1_order(arms, seed)
        return [{"arm": arm, "round": r, "position": i} for r, perm in enumerate(order) for i, arm in enumerate(perm)]
    if block in ("V", "K", "G2", "G3"):
        if len(arms) != 2 or rounds % 4:
            raise ValueError(f"{block} has two arms and whole quartets")
        seq = abba_order(arms, rounds // 4, seed)
        # A "round" pairs one observation of each arm inside a quartet: AB|BA -> rounds 2q, 2q+1.
        out, seen = [], {}
        for i, (arm,) in enumerate(seq):
            q = i // 4
            k = seen.get((q, arm), 0)
            seen[(q, arm)] = k + 1
            out.append({"arm": arm, "round": 2 * q + k, "position": i})
        return out
    if block == "SMOKE":
        return [{"arm": arm, "round": 0, "position": i} for i, arm in enumerate(arms)]
    raise ValueError(f"unknown block {block}")


#: Raw files compressed after the checks, besides every ``*.rec``: the exported final edge set, the
#: largest file of a PostgreSQL or Neo4j observation (about 70 MB at 1M nodes, PLAN 16).
COMPRESSED_EXTRA = ("final-edges.csv",)


def compress_records(load: Path, zstd: str = "zstd") -> Dict[str, Any]:
    """Compress every ``*.rec`` of ``load``, and each file of :data:`COMPRESSED_EXTRA` that exists, with
    zstd, keeping all the data (PLAN 9.1, approved condition 7).

    For each file: hash it, write ``<name>.zst``, decompress that archive to a stream and hash it, and
    remove the original only if both hashes are equal. ``records.sha256`` lists the originals' hashes.
    A file whose check fails keeps its original and is reported. O(total bytes) time."""
    out: Dict[str, Any] = {"compressed": [], "kept_uncompressed": [], "bytes_before": 0, "bytes_after": 0}
    lines = []
    files = sorted(load.glob("*.rec")) + [load / n for n in COMPRESSED_EXTRA if (load / n).is_file()]
    for rec in files:
        digest = sha256(rec)
        zst = rec.with_name(rec.name + ".zst")
        r = subprocess.run([zstd, "-q", "-f", "-T1", str(rec), "-o", str(zst)], capture_output=True, text=True)
        ok = r.returncode == 0
        if ok:
            d = subprocess.Popen([zstd, "-q", "-dc", str(zst)], stdout=subprocess.PIPE)
            h = hashlib.sha256()
            for chunk in iter(lambda: d.stdout.read(1 << 20), b""):
                h.update(chunk)
            ok = d.wait() == 0 and h.hexdigest() == digest
        lines.append(f"{digest}  {rec.name}")
        size = rec.stat().st_size
        out["bytes_before"] += size
        if ok:
            out["bytes_after"] += zst.stat().st_size
            rec.unlink()
            out["compressed"].append(rec.name)
        else:
            zst.unlink(missing_ok=True)
            out["bytes_after"] += size
            out["kept_uncompressed"].append(rec.name)
    (load / "records.sha256").write_text("".join(ln + "\n" for ln in lines))
    return out


def g3_bounds(lags_ms: Sequence[float]) -> List[Tuple[str, float]]:
    """The G3 stale bounds checked for one stage: the main bound first (it decides NOT_EQUIVALENT),
    then the sensitivity bounds; ``literal`` is the stage's largest marker lag (PLAN 10.4)."""
    largest = max(lags_ms) if lags_ms else 0.0
    return [("main", STALE_BOUND_MAIN_MS)] + [(label, b if b is not None else largest) for label, b in STALE_SENSITIVITY]


def pg_bfs_first(rnd: int) -> bool:
    """PLAN 5.3: P1's stages come first in odd rounds (1-based), P2's in even rounds."""
    return (rnd + 1) % 2 == 0


def planned_seconds(plan: Dict[str, Any]) -> float:
    """Planned stage time of one observation: the sum of the plan's ``duration_s`` (a ``sequence``
    stage, which has none, counts 0). It depends only on the frozen plan. O(stages)."""
    return float(sum(s.get("duration_s", 0) for s in plan["stages"]))


def repeat_decision(elapsed_s: float, max_s: float, repeat_s: float,
                    ordinary_s: Sequence[float]) -> Dict[str, Any]:
    """Addendum A2: whether a repeat of an INVALID observation fits in the window.

    The time needed is the repeat (its planned stage time plus ``OBS_ALLOWANCE_S``), every ordinary
    observation still planned (each the same way), ``CLOSE_ALLOWANCE_S`` and ``REPEAT_MARGIN_S``. The
    repeat runs if that is at most the time left before ``max_s`` (``elapsed_s`` counts from the
    window's start, as the conformity check does). Only the planned stage durations and the fixed
    allowances enter: no measured timing, no arm-specific figure. O(len(ordinary_s))."""
    needed = (repeat_s + OBS_ALLOWANCE_S + sum(o + OBS_ALLOWANCE_S for o in ordinary_s)
              + CLOSE_ALLOWANCE_S + REPEAT_MARGIN_S)
    remaining = max_s - elapsed_s
    return {"run": needed <= remaining, "needed_s": round(needed, 3), "remaining_s": round(remaining, 3),
            "ordinary_pending": len(ordinary_s)}


def unit_cost(spec: Dict[str, Any], plans: Dict[str, Any], unit: Dict[str, Any]) -> float:
    """Planned time of one observation in the A2 repeat check: its planned stage time, or
    ``BLOCK_I_UNIT_S`` for a block I unit (addendum A6). O(stages)."""
    if spec["block"] == "I":
        return BLOCK_I_UNIT_S
    return planned_seconds(arm_plan(plans[unit["arm"]], unit["arm"], unit["round"]))


def arm_plan(plan: Dict[str, Any], arm: str, rnd: int) -> Dict[str, Any]:
    """The plan of one observation. For PG-CTE, the P2 stages (``query: p2``) are ordered after or
    before their P1 counterparts by round (PLAN 5.3)."""
    stages = list(plan["stages"])
    if arm != "PG-CTE" or not any(s.get("query") == "p2" for s in stages):
        return {"stages": stages}
    p2 = {s["trace_stage"]: s for s in stages if s.get("query") == "p2"}
    out = []
    for s in stages:
        if s.get("query") == "p2":
            continue
        pair = p2.get(s["trace_stage"])
        if pair and s["mode"] in ("closed", "open"):
            out += [pair, s] if pg_bfs_first(rnd) else [s, pair]
        else:
            out.append(s)
    return {"stages": out}


# ---------------------------------------------------------------- host lock (PLAN 15 item 1)

class HostLock:
    """``evidence/.qualification-host.lock/``, created atomically. Never removed if held by another
    process, live or not: a stale lock is reported and left to the maintainer."""

    def __init__(self, what: str, window: str, path: Path = LOCK):
        self.what, self.window, self.path = what, window, path

    def holder(self) -> Dict[str, Any]:
        try:
            owner = json.loads((self.path / "owner.json").read_text())
        except (OSError, ValueError):
            return {"owner": None}
        pid = int(owner.get("pid", 0))
        alive = True
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            alive = False
        except PermissionError:
            pass
        return {"owner": owner, "stale": not alive}

    def __enter__(self) -> "HostLock":
        try:
            self.path.mkdir()
        except FileExistsError:
            h = self.holder()
            raise Stop("NOT_STARTED", f"host lock held{' (STALE: holder gone; the maintainer removes it)' if h.get('stale') else ''}: "
                                      f"{self.path} {json.dumps(h.get('owner'))}")
        (self.path / "owner.json").write_text(json.dumps({
            "campaign": CAMPAIGN, "what": self.what, "window": self.window, "pid": os.getpid(),
            "start": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "session": os.environ.get("XCOMP_SESSION", "")}) + "\n")
        return self

    def __exit__(self, *exc: Any) -> None:
        owner = self.holder().get("owner") or {}
        if owner.get("pid") == os.getpid():
            (self.path / "owner.json").unlink(missing_ok=True)
            self.path.rmdir()


def free_gb(path: Path) -> float:
    return shutil.disk_usage(path).free / 1e9


# ---------------------------------------------------------------- one observation

@dataclass
class Observation:
    """Paths and identity of one observation."""

    camp: Path
    dir: Path
    arm: str
    dataset: str
    round: int
    plan: Dict[str, Any]

    @property
    def trace(self) -> Path:
        return self.camp / "traces" / f"{self.dataset}.jsonl"

    @property
    def data(self) -> Path:
        return self.camp / "datasets" / self.dataset

    @property
    def oracle_dataset(self) -> List[str]:
        """``--dataset`` for the oracle when the dataset is a real-world graph (r4): it is read from
        its files, not regenerated from a seed."""
        meta = self.data / "dataset.json"
        if meta.exists() and json.loads(meta.read_text()).get("topology") == "real":
            return ["--dataset", str(self.data)]
        return []


def trace_header(path: Path) -> Dict[str, Any]:
    with open(path) as f:
        return json.loads(f.readline())


def edge_lines(dataset: Path) -> int:
    """Edges of a dataset: the lines of its ``edges.csv``."""
    with open(dataset / "edges.csv") as f:
        return sum(1 for _ in f)


#: ``.rec`` layout (``crates/xcomp/src/record.rs``): magic, then 32-byte little-endian records.
REC_MAGIC = b"XCREC1\0\0"
REC_FORMAT = "<IBBHQQQ"
REC_OUTCOMES = ("ok", "error", "timeout", "not_sent", "skipped", "mismatch")


def first_request(path: Path) -> Dict[str, Any]:
    """The earliest request of a ``.rec`` file (smallest intended time): its outcome and its latency
    ``done - intended`` in seconds. O(records)."""
    import struct
    data = path.read_bytes()
    if data[:8] != REC_MAGIC or (len(data) - 8) % 32:
        raise ValueError(f"{path}: not a record file")
    best = None
    for off in range(8, len(data), 32):
        op, outcome, flags, client, intended, sent, done = struct.unpack_from(REC_FORMAT, data, off)
        if best is None or intended < best[4]:
            best = (op, outcome, flags, client, intended, sent, done)
    if best is None:
        raise ValueError(f"{path}: no request")
    op, outcome, _, _, intended, _, done = best
    name = REC_OUTCOMES[outcome] if outcome < len(REC_OUTCOMES) else f"outcome-{outcome}"
    return {"op": op, "outcome": name, "latency_s": (done - intended) / 1e9}


def run_xcomp(tools: Tools, argv: Sequence[str], out: Optional[Path] = None) -> subprocess.CompletedProcess:
    r = subprocess.run([str(tools.xcomp), *argv], capture_output=True, text=True)
    if out is not None:
        out.write_text(r.stdout + r.stderr)
    return r


def stage_intervals(load_dir: Path, epoch_unix_ns: int, names: Sequence[str]) -> Dict[str, Tuple[float, float]]:
    out = {}
    for n in names:
        p = load_dir / f"{n}.summary.json"
        if p.exists():
            w = json.loads(p.read_text())["window"]
            out[n] = ((epoch_unix_ns + w["start_ns"]) / 1e9, (epoch_unix_ns + w["end_ns"]) / 1e9)
    return out


def checks(tools: Tools, obs: Observation, retention: str = "all") -> Dict[str, Any]:
    """Every oracle check of one observation (untimed, after the stack stopped). G3 stages are
    checked with the main stale bound and with each sensitivity bound; all results are kept."""
    load, chk = obs.dir / "load", obs.dir / "checks"
    chk.mkdir(exist_ok=True)
    result: Dict[str, Any] = {"stages": {}, "not_equivalent": False, "errors": []}
    stages = obs.plan["stages"]
    for s in stages:
        rec = load / f"{s['name']}.rec"
        if not rec.exists():
            result["errors"].append(f"{s['name']}: no records")
            continue
        base = ["oracle", "check", "--trace", str(obs.trace), *obs.oracle_dataset, "--stage", s["trace_stage"],
                "--records", str(rec)]
        if s["mode"] == "backlog":
            base += ["--history", str(load / "L-backlog.rec"), "--history-stage", "L-backlog"]
        argv = [*base, "--out", str(chk / f"{s['name']}.json")]
        fresh = load / f"{s['name']}.freshness.json"
        if fresh.exists():
            lags = json.loads(fresh.read_text()).get("lags_ms") or []
            g3 = {"max_lag_ms": max(lags) if lags else None, "marker_lags": len(lags), "rules": {}}
            for label, bound in g3_bounds(lags):
                out = chk / (f"{s['name']}.json" if label == "main" else f"{s['name']}.stale-{label}.json")
                r = run_xcomp(tools, [*base, "--out", str(out), "--lag-ms", str(bound)])
                if r.returncode:
                    result["errors"].append(f"{s['name']} ({label}): {r.stderr.strip()[-300:]}")
                    continue
                cl = json.loads(out.read_text()).get("classes", {}).values()
                g3["rules"][label] = {"bound_ms": bound, "wrong": sum(c.get("wrong", 0) for c in cl),
                                      "stale": sum(c.get("stale", 0) for c in cl),
                                      "answered": sum(c.get("answered", 0) for c in cl)}
            result.setdefault("g3", {})[s["name"]] = g3
            if not (chk / f"{s['name']}.json").exists():
                continue
            c = json.loads((chk / f"{s['name']}.json").read_text())
            result["stages"][s["name"]] = {"not_equivalent": c.get("not_equivalent", False)}
            result["not_equivalent"] |= bool(c.get("not_equivalent"))
            continue
        r = run_xcomp(tools, argv)
        if r.returncode:
            result["errors"].append(f"{s['name']}: {r.stderr.strip()[-300:]}")
            continue
        c = json.loads((chk / f"{s['name']}.json").read_text())
        result["stages"][s["name"]] = {"not_equivalent": c.get("not_equivalent", False)}
        result["not_equivalent"] |= bool(c.get("not_equivalent"))
    last = stages[-1]
    base = ["oracle", "final", "--trace", str(obs.trace), *obs.oracle_dataset, "--stage", last["trace_stage"], "--records",
            str(load / f"{last['name']}.rec")]
    if obs.arm in ("PGK-F", "N4J-GDS"):
        base.append("--ignore-markers")
    finals = []
    if (load / "final-edges.csv").exists():  # the store (PostgreSQL, Neo4j)
        finals.append(("final", ["--edges", str(load / "final-edges.csv")]))
    if (load / "final-sample-answers.jsonl").exists():  # the query path (Knotrel, GDS)
        extra = ["--sample", str(load / "final-sample-answers.jsonl")]
        stats = load / "final-stats.json"
        ec = json.loads(stats.read_text()).get("edge_count") if stats.exists() else None
        if ec is not None:
            extra += ["--edge-count", str(ec)]
        finals.append(("final-sample" if finals else "final", extra))
    if not finals:
        result["errors"].append("final state: nothing exported")
    for label, extra in finals:
        r = run_xcomp(tools, [*base, *extra, "--out", str(chk / f"{label}.json")])
        if r.returncode:
            result["errors"].append(f"{label}: {r.stderr.strip()[-300:]}")
            continue
        f = json.loads((chk / f"{label}.json").read_text())
        result[f"{label}_not_equivalent"] = bool(f.get("not_equivalent"))
        result["not_equivalent"] |= bool(f.get("not_equivalent"))
    if retention == "all" and not result["errors"]:
        result["records"] = compress_records(load)
    return result


def observe(tools: Tools, products: Products, obs: Observation, gate: Any = None,
            retention: str = "all") -> Dict[str, Any]:
    """Restore, start, load, stop, assess and check one observation. Returns ``observation.json``."""
    obs.dir.mkdir(parents=True, exist_ok=False)
    (obs.dir / "plan.json").write_text(json.dumps(obs.plan, indent=2) + "\n")
    header = trace_header(obs.trace)
    markers = header["markers"]
    rec: Dict[str, Any] = {"arm": obs.arm, "dataset": obs.dataset, "round": obs.round, "status": "OK",
                           "invalid_reasons": [], "failed_reason": None, "stages": [s["name"] for s in obs.plan["stages"]]}
    work = obs.camp / "work" / "obs"
    waited = gate.ready(obs.dir.name) if gate else 0.0
    rec["gate_waited_s"] = waited
    stack: Optional[Stack] = None
    sampler: Optional[Sampler] = None
    load_proc: Dict[str, Optional[subprocess.Popen]] = {"p": None}
    rec["start_unix"] = time.time()
    rec["host_anon_before"] = idle_baseline()
    try:
        stack = products.start(obs.arm, obs.data, work, obs.dir / "logs", markers)
        rec["stack"] = stack.info
        sampler = Sampler(stack, lambda: load_proc["p"].pid if load_proc["p"] else None, obs.dir / "samples.jsonl")
        sampler.start()
        argv = [str(tools.xcomp), "load", "--arm", obs.arm, "--trace", str(obs.trace), "--plan", str(obs.dir / "plan.json"),
                "--config", str(products.cfg), "--out", str(obs.dir / "load"), *products.endpoints(obs.arm),
                *products.load_options()]
        sample = obs.camp / "traces" / f"{obs.dataset}.final-sample.jsonl"
        if sample.exists():
            argv += ["--final-sample", str(sample)]
        with open(obs.dir / "logs" / "load.log", "wb") as log:
            load_proc["p"] = subprocess.Popen(argv, stdout=log, stderr=subprocess.STDOUT)
            code = load_proc["p"].wait()
        rec["load_exit"] = code
        if code:
            rec["status"], rec["failed_reason"] = "FAILED", f"xcomp load exited {code} (logs/load.log)"
    except Exception as e:  # noqa: BLE001 - a product crash or hang fails the observation (PLAN 15)
        rec["status"], rec["failed_reason"] = "FAILED", f"{type(e).__name__}: {e}"
    finally:
        rec["end_unix"] = time.time()
        if sampler:
            sampler.stop()
        if stack:
            rec["stop_codes"] = stack.stop()
            rec["host_anon_after"] = idle_baseline()
    if gate and rec["status"] == "OK":
        reasons = gate.assess(rec["start_unix"], rec["end_unix"])
        if reasons:
            rec["status"], rec["invalid_reasons"] = "INVALID", reasons
    run = obs.dir / "load" / "run.json"
    if run.exists():
        rj = json.loads(run.read_text())
        epoch = rj.get("result", {}).get("epoch_unix_ns")
        names = [s["name"] for s in obs.plan["stages"]]
        ended_early = []
        lateness: Dict[str, Optional[float]] = {}
        for n in names:
            p = obs.dir / "load" / f"{n}.summary.json"
            if p.exists():
                sj = json.loads(p.read_text())
                if sj.get("window", {}).get("ended_early"):
                    ended_early.append(n)
                lat = sj.get("lateness_us") or {}
                # Below 1 000 sends the p99 is TAIL_LIMITED; its descriptive value is used for the rule.
                lateness[n] = lat.get("p99") if isinstance(lat.get("p99"), (int, float)) else lat.get("p99_descriptive")
        if ended_early and rec["status"] == "OK":
            rec["status"], rec["invalid_reasons"] = "INVALID", [f"stage ended early: {', '.join(ended_early)}"]
        if epoch and (obs.dir / "samples.jsonl").exists():
            samples = [json.loads(ln) for ln in open(obs.dir / "samples.jsonl") if ln.strip()]
            open_stages = [s["name"] for s in obs.plan["stages"] if s["mode"] in ("open", "backlog")]
            res = resources(samples, stage_intervals(obs.dir / "load", epoch, names), ARMS[obs.arm][0] in ("pg", "pgk"),
                            lateness, open_stages, rec.get("host_anon_before"), rec.get("host_anon_after"))
            if ARMS[obs.arm][0] == "neo4j":
                heap = jvm_heap(work / "home" / "logs")
                res["observation"]["jvm_heap"] = heap
                res["observation"]["jvm_heap_used_peak_bytes"] = heap and heap["heap_used_before_gc_peak_bytes"]
            (obs.dir / "resources.json").write_text(json.dumps(res, indent=2) + "\n")
            rec["exceeds_budget"] = res["observation"]["exceeds_budget"]
    if rec["status"] != "FAILED":
        c = checks(tools, obs, retention)
        if c.get("g3"):
            rec["g3_freshness"] = c["g3"]
        if c.get("records"):
            rec["records"] = c["records"]
        rec["not_equivalent"] = c["not_equivalent"]
        rec["not_equivalent_stages"] = [k for k, v in c["stages"].items() if v["not_equivalent"]]
        rec["check_errors"] = c["errors"]
        if c["errors"]:
            rec["status"], rec["failed_reason"] = "FAILED", "oracle checks incomplete: " + "; ".join(c["errors"])
    (obs.dir / "observation.json").write_text(json.dumps(rec, indent=2) + "\n")
    return rec


def first_query(tools: Tools, products: Products, arm: str, trace: Path, out: Path) -> Dict[str, Any]:
    """Step 5 of a block I unit: one-client ``xcomp load`` of ``FIRST_QUERY_PLAN`` into ``out``
    (``--skip-final``: no export). Returns the first request, the mismatches of the stage and the
    time from the load tool's epoch to the stage start (N4J-GDS: its initial projection)."""
    out.mkdir(parents=True, exist_ok=False)
    plan = out / "plan.json"
    plan.write_text(json.dumps(FIRST_QUERY_PLAN, indent=2) + "\n")
    argv = ["load", "--arm", arm, "--trace", str(trace), "--plan", str(plan), "--config", str(products.cfg),
            "--out", str(out), "--skip-final", *products.endpoints(arm), *products.load_options()]
    r = run_xcomp(tools, argv, out / "load.log")
    if r.returncode:
        raise RuntimeError(f"xcomp load exited {r.returncode} ({out.name}/load.log)")
    summary = json.loads((out / "first.summary.json").read_text())
    mismatches = sum(int(v.get("mismatch", 0)) for v in summary.get("outcomes", {}).values() if isinstance(v, dict))
    return {**first_request(out / "first.rec"), "mismatches": mismatches,
            "epoch_to_stage_s": summary["window"]["start_ns"] / 1e9}


def import_observe(tools: Tools, products: Products, camp: Path, odir: Path, system: str, dataset: str,
                   repetition: int, gate: Any = None) -> Dict[str, Any]:
    """Run one block I unit (module docstring) and write ``import.json`` and ``observation.json``.
    A crash or hang fails the unit; a wrong first answer makes it not equivalent; the gate can make
    it INVALID."""
    odir.mkdir(parents=True, exist_ok=False)
    data = camp / "datasets" / dataset
    trace = camp / "traces" / f"{dataset}.jsonl"
    arm, procedure = IMPORT_SYSTEMS[system]
    rec: Dict[str, Any] = {"arm": system, "system_arm": arm, "import_dataset": dataset, "status": "OK",
                           "invalid_reasons": [], "failed_reason": None, "not_equivalent": False, "stages": []}
    imp: Dict[str, Any] = {"system": system, "dataset": dataset, "repetition": repetition, "arm": arm,
                           "procedure": procedure, "load_s": None, "index_s": None, "ready_s": None,
                           "first_query_s": None, "restart_to_ready_s": None}
    work = camp / "work" / "obs"
    rec["gate_waited_s"] = gate.ready(odir.name) if gate else 0.0
    rec["start_unix"] = time.time()
    stack: Optional[Stack] = None
    try:
        timing, stack = products.import_unit(system, data, work, odir / "logs", trace_header(trace)["markers"])
        imp.update(timing)
        first = first_query(tools, products, arm, trace, odir / "load")
        imp["first_query"] = first
        if procedure == "gds-projection":
            imp["load_s"] = imp["ready_s"] = first["epoch_to_stage_s"]
        if first["outcome"] == "ok" and not first["mismatches"]:
            imp["first_query_s"] = first["latency_s"]
        elif first["outcome"] == "mismatch" or first["mismatches"]:
            rec["not_equivalent"] = True
        else:
            raise RuntimeError(f"first query: {first['outcome']}")
        expected = edge_lines(data)
        restart_s, stack = products.restart(system, stack, data, work, odir / "logs" / "restart")
        if procedure == "gds-projection":
            again = first_query(tools, products, arm, trace, odir / "load-restart")
            imp["restart_query"] = again
            restart_s += again["epoch_to_stage_s"]
            if again["outcome"] == "mismatch" or again["mismatches"]:
                rec["not_equivalent"] = True
        imp["restart_to_ready_s"] = restart_s
        held = products.edges_held(system, work)
        imp.update(edges_expected=expected, edges_after_restart=held, data_kept=held == expected)
    except Exception as e:  # noqa: BLE001 - a product crash or hang fails the unit (PLAN 15)
        rec["status"], rec["failed_reason"] = "FAILED", f"{type(e).__name__}: {e}"
    finally:
        rec["end_unix"] = time.time()
        if stack:
            rec["stop_codes"] = stack.stop()
    if gate and rec["status"] == "OK":
        reasons = gate.assess(rec["start_unix"], rec["end_unix"])
        if reasons:
            rec["status"], rec["invalid_reasons"] = "INVALID", reasons
    (odir / "import.json").write_text(json.dumps(imp, indent=2) + "\n")
    (odir / "observation.json").write_text(json.dumps(rec, indent=2) + "\n")
    return rec


# ---------------------------------------------------------------- window

NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,80}$")


def validate_spec(spec: Dict[str, Any]) -> Dict[str, Any]:
    """Refuse a window specification whose names could leave the campaign directory or reach a
    command line as an option: names are plain identifiers, arms are known, numbers are numbers."""
    for key in ("window", "dataset"):
        if not isinstance(spec.get(key), str) or not NAME.match(spec[key]):
            raise SystemExit(f"spec: invalid {key} {spec.get(key)!r}")
    if spec.get("block") not in ("G1", "V", "K", "G2", "G3", "SMOKE", "I"):
        raise SystemExit(f"spec: invalid block {spec.get('block')!r}")
    if spec["block"] == "I":
        if not spec.get("arms") or any(a not in IMPORT_SYSTEMS for a in spec["arms"]) or \
                len(set(spec["arms"])) != len(spec["arms"]) or spec.get("plans", {}):
            raise SystemExit("spec: block I arms are distinct systems of IMPORT_SYSTEMS, with no plans")
        datasets = spec.get("datasets")
        if not isinstance(datasets, list) or not datasets or len(set(datasets)) != len(datasets) or \
                any(not isinstance(d, str) or not NAME.match(d) for d in datasets):
            raise SystemExit("spec: block I needs distinct plain dataset names in datasets")
        rep = spec.get("repetition")
        if not isinstance(rep, int) or isinstance(rep, bool) or rep < 0:
            raise SystemExit("spec: block I needs an integer repetition >= 0")
    elif not spec.get("arms") or any(a not in ARMS for a in spec["arms"]) or set(spec.get("plans", {})) != set(spec["arms"]):
        raise SystemExit("spec: arms must be known arms, each with a plan")
    for key in ("rounds", "seed"):
        if not isinstance(spec.get(key), int) or isinstance(spec.get(key), bool):
            raise SystemExit(f"spec: {key} must be an integer")
    if not isinstance(spec.get("max_minutes", 75), (int, float)):
        raise SystemExit("spec: max_minutes must be a number")
    if spec.get("retention", "all") not in RETENTIONS:
        raise SystemExit("spec: retention is all (zstd) or all-uncompressed; sampling or discarding raw records "
                         "(the former 'plan') needs a further authorization of the maintainer")
    if "stale_bound_ms" in spec:
        raise SystemExit("spec: stale_bound_ms is fixed by the protocol (1 s, with 250 ms and literal sensitivity)")
    if spec.get("knotrel_log") is not None and spec.get("formal"):
        raise SystemExit("spec: knotrel_log is for the non-formal logging A/B only")
    if spec.get("dispatch_qos", "default") not in DISPATCH_QOS:
        raise SystemExit(f"spec: dispatch_qos is one of {DISPATCH_QOS} (one value for every arm)")
    return spec


#: Paired rounds a formal window must give each arm (addendum A4): the analyzer's planned rounds
#: (``analyze_xcomp.PLANNED_ROUNDS``; a test keeps the two equal), each round pairing one
#: observation of every arm of the window. Blocks absent here (I, SMOKE) have no paired analysis.
PAIRS_REQUIRED = {"G1": 6, "V": 8, "K": 8, "G2": 8, "G3": 8}
#: Smallest coverage of the order-statistic interval ``[d(1), d(n)]`` of a median over ``n``
#: paired rounds, ``1 - 2 * 0.5**n`` (PLAN 11.3, 12.1): 95 %.
MIN_COVERAGE = 0.95


def pairing_preflight(spec: Dict[str, Any]) -> Dict[str, Any]:
    """Whether a window's schedule can meet the statistical requirement (addendum A4).

    For a formal window of a paired block, the frozen schedule must give each arm at least
    ``PAIRS_REQUIRED[block]`` rounds in which every arm of the window has an observation, and the
    interval ``[d(1), d(n)]`` over those ``n`` rounds must cover the median with probability at
    least ``MIN_COVERAGE``. A window that fails is refused before it starts: observations are
    paired only inside one window (PLAN 11.2), so a short window can never be classified.
    Non-formal windows and blocks without pairing (I, SMOKE) are reported as not checked.
    O(observations) time."""
    out: Dict[str, Any] = {"window": spec.get("window"), "block": spec.get("block"), "checked": False,
                           "ok": True}
    if not spec.get("formal") or spec.get("block") not in PAIRS_REQUIRED:
        out["reason"] = "not a formal window of a paired block"
        return out
    out["checked"] = True
    required = PAIRS_REQUIRED[spec["block"]]
    try:
        order = schedule(spec["block"], spec["arms"], spec["rounds"], spec["seed"])
    except ValueError as e:
        out.update(ok=False, problem=f"schedule refused: {e}")
        return out
    rounds: Dict[str, set] = {arm: set() for arm in spec["arms"]}
    for unit in order:
        rounds[unit["arm"]].add(unit["round"])
    n = len(set.intersection(*rounds.values())) if rounds else 0
    coverage = 1 - 2 * 0.5 ** n if n else 0.0
    out.update(observations=len(order), paired_rounds=n, required=required, coverage=round(coverage, 6))
    if n < required or coverage < MIN_COVERAGE:
        out.update(ok=False, problem=f"{n} paired rounds per arm (coverage {coverage:.1%}); the block needs "
                   f"{required} and at least {MIN_COVERAGE:.0%} coverage (addendum A4)")
    return out


def window(tools: Tools, camp: Path, spec: Dict[str, Any]) -> int:
    """Run one window (module docstring). Returns the process exit code."""
    spec = validate_spec(spec)
    check = pairing_preflight(spec)
    if not check["ok"]:
        raise SystemExit(f"window {spec['window']} refused before it starts: {check['problem']}")
    max_s = 60 * float(spec.get("max_minutes", 75))
    sys.path.insert(0, str(SCRIPTS))
    import host_memory as hm  # noqa: E402
    import host_preflight as hp  # noqa: E402
    import interference_gate as ig  # noqa: E402
    import window_conformity as wc  # noqa: E402

    name = spec["window"]
    wdir = camp / "windows" / name
    wdir.mkdir(parents=True, exist_ok=False)
    status, reason, units = "INCOMPLETE", None, []
    plans = {arm: json.loads(confined(camp / p, f"plan of {arm}").read_text()) for arm, p in spec["plans"].items()}
    order = import_schedule(spec["arms"], spec["datasets"], spec["repetition"]) if spec["block"] == "I" \
        else schedule(spec["block"], spec["arms"], spec["rounds"], spec["seed"])
    wj: Dict[str, Any] = {**spec, "order": order, "reference_arm": REFERENCE.get(spec["block"]),
                          "runner_sha256": sha256(Path(__file__)), "xcomp_sha256": sha256(tools.xcomp)}
    procs: List[subprocess.Popen] = []
    skipped_repeats: List[Dict[str, Any]] = []
    wj["repeat_rule"] = {"addendum": "A2", "obs_allowance_s": OBS_ALLOWANCE_S,
                         "close_allowance_s": CLOSE_ALLOWANCE_S, "margin_s": REPEAT_MARGIN_S,
                         "applies_to": "every block; block I with block_i_unit_s per unit (addendum A6)",
                         "block_i_unit_s": BLOCK_I_UNIT_S}
    start = time.time()
    retention = spec.get("retention", "all")
    try:
        with HostLock(f"window {name} ({'formal' if spec.get('formal') else 'non-formal'})", name):
            # The shared host tools run in this process (their own code, their own rules).
            code = hp.main([str(wdir / "preflight"), f"--disk-path={camp}", f"--min-disk-gb={min_disk_gb(spec)}",
                            f"--process-pattern={PROCESS_PATTERN()}"])
            if code:
                failed = wdir / "preflight" / "PREFLIGHT-FAILED.txt"
                raise Stop("NOT_STARTED", f"preflight failed (exit {code}): "
                                          f"{failed.read_text()[-400:] if failed.exists() else ''}")
            (wdir / "host-before.txt").write_text(hm.snapshot_text(str(camp)))
            stop_file = wdir / "STOP-NONCONFORMING.json"
            os.environ[hm.STOP_FILE_ENV] = str(stop_file)
            procs.append(subprocess.Popen([sys.executable, str(SCRIPTS / "monitor_window_memory.py"), str(wdir),
                                           "--stop-file", str(stop_file), "--watch", "postgres=pg", "--watch", "java=neo4j",
                                           "--watch", "knotrel-server=knotrel", "--watch", "knotrel-pg-feeder=feeder",
                                           "--watch", "xcomp=load"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
            gate_dir = wdir / "gate"
            gate_dir.mkdir()
            (gate_dir / "limits.json").write_text(json.dumps({"deadline": start + 2 * max_s,
                                                              "rules": {**ig.RULES, **GATE_RULES}}))
            procs.append(subprocess.Popen(["/usr/bin/caffeinate", "-dimsu", "-w", str(os.getpid())]))
            procs.append(subprocess.Popen([sys.executable, str(SCRIPTS / "interference_monitor.py"), "monitor", "--root",
                                           str(os.getpid()), "--dir", str(gate_dir)], stdout=subprocess.DEVNULL,
                                          stderr=open(wdir / "monitor.stderr", "w")))
            gate = ig.Gate(gate_dir, rules={**ig.RULES, **GATE_RULES})
            products = Products(tools, camp, knotrel_log=spec.get("knotrel_log"),
                                dispatch_qos=spec.get("dispatch_qos", "default"))
            pending = [dict(o, attempt=0) for o in order]
            retried: set = set()
            while pending:
                o = pending.pop(0)
                if o["attempt"]:
                    # A2: a repeat runs only if the time left covers it, the ordinary observations
                    # still planned, the closing and the margin; otherwise it is recorded as skipped.
                    # Block I (addendum A6): each unit is planned at BLOCK_I_UNIT_S.
                    def cost(u: Dict[str, Any]) -> float:
                        return unit_cost(spec, plans, u)
                    decision = repeat_decision(time.time() - start, max_s, cost(o),
                                               [cost(u) for u in pending if not u["attempt"]])
                    if not decision["run"]:
                        skipped_repeats.append({
                            "arm": o["arm"], "round": o["round"], "position": o["position"], **decision,
                            "reason": f"repeat skipped (addendum A2): needs {decision['needed_s']:.0f} s, "
                                      f"{decision['remaining_s']:.0f} s left before the {max_s / 60:.0f}-minute "
                                      "maximum"})
                        continue
                stop = hm.stop_reason()
                if stop:
                    raise Stop("STOPPED_NONCONFORMING", json.dumps(stop))
                if free_gb(camp) < FLOOR_DISK_GB:
                    raise Stop("INCOMPLETE", f"free disk {free_gb(camp):.1f} GB below the {FLOOR_DISK_GB} GB floor")
                odir = wdir / "obs" / f"{o['position']:02d}-{o['arm']}-r{o['round']}{'-a1' if o['attempt'] else ''}"
                if spec["block"] == "I":
                    rec = import_observe(tools, products, camp, odir, o["arm"], o["dataset"], spec["repetition"], gate)
                    rec.update(round=o["round"], dataset=spec["dataset"])
                else:
                    obs = Observation(camp, odir, o["arm"], spec["dataset"], o["round"],
                                      arm_plan(plans[o["arm"]], o["arm"], o["round"]))
                    rec = observe(tools, products, obs, gate, retention)
                rec.update(window=name, block=spec["block"], position=o["position"], attempt=o["attempt"],
                           formal=bool(spec.get("formal")))
                (odir / "observation.json").write_text(json.dumps(rec, indent=2) + "\n")
                units.append({"dir": odir.name, "status": rec["status"], "not_equivalent": rec.get("not_equivalent")})
                key = (o["arm"], o["round"])
                if rec["status"] == "INVALID" and key not in retried:
                    retried.add(key)
                    pending.append(dict(o, attempt=1))
            status = "COMPLETE"
    except Stop as s:
        status, reason = s.status, s.reason
    except (ig.Blocked, ig.MonitorLost, ig.BudgetExhausted) as e:
        status, reason = "INCOMPLETE", f"{type(e).__name__}: {e}"
    except KeyboardInterrupt:
        status, reason = "INTERRUPTED", "interrupted by the operator (SIGINT); the lock is released"
    finally:
        end = time.time()
        for p in reversed(procs):
            if p.poll() is None:
                p.terminate()
                try:
                    p.wait(15)
                except subprocess.TimeoutExpired:
                    p.kill()
        if (wdir / "host-before.txt").exists():
            (wdir / "host-after.txt").write_text(hm.snapshot_text(str(camp)))
            code = wc.evaluate(wdir, int(start), int(end) + 1, int(max_s), 0 if status == "COMPLETE" else 1)
            wj["conformity_exit"] = code
            wj["conformity"] = {0: "CONFORMING", 5: "NONCONFORMING", 7: "OVER_MAXIMUM"}.get(code, "UNKNOWN")
        wj.update(status=status, reason=reason, start_unix=start, end_unix=end, observations=units,
                  skipped_repeats=skipped_repeats)
        (wdir / "window.json").write_text(json.dumps(wj, indent=2) + "\n")
    print(json.dumps({"window": name, "status": status, "reason": reason, "observations": len(units)}))
    return 0 if status == "COMPLETE" else 3


def PROCESS_PATTERN() -> str:  # noqa: N802 - mirrors the preflight constant
    sys.path.insert(0, str(SCRIPTS))
    import host_preflight as hp  # noqa: E402
    return f"{hp.PROCESS_PATTERN}|{EXTRA_PATTERN}"


# ---------------------------------------------------------------- CLI

def main(argv: Optional[Sequence[str]] = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    pr = sub.add_parser("prepare")
    pr.add_argument("--camp", type=Path, required=True)
    pr.add_argument("--dataset", required=True)
    pr.add_argument("--arms", default=",".join(a for a, v in ARMS.items() if v[1]))
    w = sub.add_parser("window")
    w.add_argument("--camp", type=Path, required=True)
    w.add_argument("--spec", type=Path, required=True)
    o = sub.add_parser("observe", help="one non-formal observation (functional tests, calibration)")
    o.add_argument("--camp", type=Path, required=True)
    o.add_argument("--arm", required=True, choices=list(ARMS))
    o.add_argument("--dataset", required=True)
    o.add_argument("--plan", type=Path, required=True)
    o.add_argument("--out", type=Path, required=True)
    o.add_argument("--round", type=int, default=0)
    o.add_argument("--retention", choices=RETENTIONS, default="all")
    o.add_argument("--knotrel-log", help="Knotrel RUST_LOG override for the non-formal logging A/B (S1)")
    o.add_argument("--dispatch-qos", choices=DISPATCH_QOS, default="default")
    pf = sub.add_parser("preflight", help="addendum A4: refuse windows that cannot give the paired rounds required")
    pf.add_argument("--spec", type=Path, required=True, action="append")
    s = sub.add_parser("schedule")
    s.add_argument("--block", required=True)
    s.add_argument("--arms", required=True)
    s.add_argument("--rounds", type=int, required=True)
    s.add_argument("--seed", type=int, required=True)
    a = p.parse_args(argv)
    if a.cmd == "preflight":
        results = [pairing_preflight(validate_spec(json.loads(confined(sp, "--spec").read_text()))) for sp in a.spec]
        for r in results:
            print(json.dumps(r))
        return 0 if all(r["ok"] for r in results) else 1
    for key in ("camp", "spec", "plan", "out"):
        if getattr(a, key, None) is not None:
            setattr(a, key, (confined_directory if key == "camp" else confined)(getattr(a, key), f"--{key}"))
    for key in ("dataset",):
        if getattr(a, key, None) is not None and not NAME.match(getattr(a, key)):
            raise SystemExit(f"--{key}: invalid name")
    if getattr(a, "arms", None) and a.cmd == "prepare" and any(x not in ARMS for x in a.arms.split(",")):
        raise SystemExit("--arms: unknown arm")
    if a.cmd == "schedule":
        print(json.dumps(schedule(a.block, a.arms.split(","), a.rounds, a.seed), indent=1))
        return 0
    tools = default_tools()
    if a.cmd == "prepare":
        products = Products(tools, a.camp)
        markers = trace_header(a.camp / "traces" / f"{a.dataset}.jsonl")["markers"]
        for arm in a.arms.split(","):
            print(json.dumps(products.prepare(arm, a.camp / "datasets" / a.dataset, markers))[:400], flush=True)
        return 0
    if a.cmd == "window":
        return window(tools, a.camp, json.loads(a.spec.read_text()))
    obs = Observation(a.camp, a.out, a.arm, a.dataset, a.round, arm_plan(json.loads(a.plan.read_text()), a.arm, a.round))
    with HostLock(f"non-formal observation {a.arm} {a.dataset}", "observe"):
        rec = observe(tools, Products(tools, a.camp, knotrel_log=a.knotrel_log, dispatch_qos=a.dispatch_qos), obs,
                      retention=a.retention)
    print(json.dumps({k: rec.get(k) for k in ("status", "failed_reason", "not_equivalent", "not_equivalent_stages")}))
    return 0 if rec["status"] == "OK" and not rec.get("not_equivalent") else 4


if __name__ == "__main__":
    sys.exit(main())
