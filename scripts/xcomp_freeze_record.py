#!/usr/bin/env python3
"""Freeze record builder of the external connectivity comparison (#15, PLAN 17 step 8).

    xcomp_freeze_record.py --camp DIR --xcomp FILE --xcomp-commit SHA --out FREEZE.json
        --inputs-list FILE [--tools DIR] [--core DIR] [--session NAME=W1,W2,...]
        [--approval TEXT]
    xcomp_freeze_record.py verify --record FREEZE.json --camp DIR --xcomp FILE [--inputs]
        [--addenda FREEZE-ADDENDA.json]

``verify`` checks, before a formal session, that the record is ``FROZEN`` and that the running
copy matches it: every frozen script and configuration file under this script's own checkout
(the session's source copy), the load tool, and every specification under ``DIR/specs`` and
``DIR``'s ``ORDER.json``/``RATES.json`` copies when present; with ``--inputs``, the tree hash of
every dataset, trace and pristine copy too. It prints each difference and exits 1 if there is
any, 0 otherwise.

Addendum A5: a pristine copy recorded as the tree of a missing or empty directory
(``EMPTY_TREE``) is a difference, since every recorded copy is one a window clones. An addendum may
set a copy's tree hash with ``"pristine": {"<kind>/<dataset>": tree hash}``; the copy must then
match it. Addendum A6 adds ``"new_files"``: files of the checkout (scripts, configuration) that
no frozen record lists, with their SHA-256, checked like frozen files. Addenda A4 and later may also
list ``"campaign_files"``: new files of the session
directory with their SHA-256.

``--addenda`` (addendum A2) reads the approved freeze addenda: a JSON file naming the SHA-256 of
the freeze record it amends and, per addendum in approval order, the scripts or configuration
files it replaces as ``{"from": sha256, "to": sha256}``. ``FREEZE.json`` itself is never rewritten.
A file that differs from the record is accepted only if it equals the end of the chain of
replacements starting at its frozen hash (``addenda_chain``); an intermediate version is a
difference. The addenda applied are printed.

Builds ``FREEZE.json``: the identity of everything a formal window reads, so that a later reader
can check that the measured windows ran what was frozen. It runs no product and changes nothing
but the two output files. Without ``--approval`` the record is a **draft** (``status``
``DRAFT``); only a record carrying the maintainer's verbatim approval is ``FROZEN``, and the
freeze commit adds only that record (PLAN 17).

The record holds (PLAN 17 step 8, AGENTS.md):

- **protocol**: the SHA-256 of ``PLAN.md``, every ``REVISION-r*.md`` and the other top-level
  documents of the campaign, and the protocol revision;
- **repository** and **core**: the commit and dirty state of this checkout and of the sibling
  ``knotrel`` checkout;
- **scripts**: the SHA-256 of every Python module the runner, the analyzer, the settle wait and
  the generators load, found by following their imports inside ``scripts/`` (``import_closure``);
- **config**: the SHA-256 of every file under the campaign's ``config/``;
- **binaries** and **products**: the load tool (with the commit it was built from), Knotrel's
  server, the feeder, PostgreSQL's executables, and tree hashes of the PostgreSQL version
  directory, the Neo4j distribution and the Java home; the downloaded archives;
- **inputs**: per dataset, tree hashes of its dataset directory and of each pristine copy, and
  the SHA-256 of its trace and final sample. ``--inputs-list`` receives the per-file list (a host
  file, relative paths only), whose own SHA-256 the record holds. Files also listed in the S0
  ``INPUTS.sha256`` are compared with it, and any difference stops the build;
- **specifications**: every file of ``freeze-prep/SPECS.sha256``, checked, with the rates
  (``RATES.json``), the run order (``ORDER.json``) and every window with its seed;
- **rules**: the runner's thresholds (gate, disk, budget, stale bounds, retention, dispatcher
  class) read from the frozen runner, and the analyzer's output schema;
- **block I** with the status ``smoke pending``: a fix found by its non-formal smoke run is made
  by a recorded freeze addendum, with its own runner hash for the block I windows only;
- **sessions**: the windows assigned to each session given with ``--session``;
- **environment**: macOS version, hardware model, CPU, memory, Python.

A **tree hash** is the SHA-256 of the sorted lines ``<sha256>  <relative path>`` of every regular
file under a directory (symbolic links are followed once at the top only), which is what
``shasum -a 256`` over the same sorted list gives. Time: one read of every hashed byte (a few GB,
a few minutes); space: the per-file list.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import os
import platform
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

SCRIPTS = Path(__file__).resolve().parent
REPO = SCRIPTS.parent
sys.path.insert(0, str(SCRIPTS))
import run_xcomp_window as rw  # noqa: E402
from cli_paths import confined, confined_directory  # noqa: E402

SCHEMA = "xcomp-freeze-1"
CAMPAIGN_DIR = REPO / "results/ext-connectivity-v1.7.0"
FREEZE_PREP = CAMPAIGN_DIR / "freeze-prep"
PROTOCOL_REVISION = "r6"
#: Entry points whose import closure inside ``scripts/`` is frozen.
ENTRY_POINTS = ("run_xcomp_window.py", "analyze_xcomp.py", "xcomp_settle.py", "interference_monitor.py",
                "monitor_window_memory.py", "window_conformity.py", "host_preflight.py",
                "xcomp_freeze_specs.py", "xcomp_freeze_record.py")
#: Block I's status in this freeze (r6, R6-3; maintainer's choice of 2026-12-20).
BLOCK_I = {"status": "smoke pending",
           "rule": "Block I is frozen with the other blocks. Its procedure has not yet run against the "
                   "products; a non-formal smoke run comes first. A fix it requires is made by a recorded "
                   "freeze addendum, with its own runner hash for the block I windows only; the hashes of "
                   "every other window stay as frozen here."}


class FreezeError(Exception):
    """An input does not match what it must match; nothing is written."""


def sha256_file(path: Path) -> str:
    """SHA-256 of a file, read in 1 MiB chunks."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_text(text: str) -> str:
    """SHA-256 of a UTF-8 string."""
    return hashlib.sha256(text.encode()).hexdigest()


def file_lines(root: Path, prefix: str = "") -> List[str]:
    """``<sha256>  <prefix><relative path>`` for every regular file under ``root`` (``root``
    itself may be a symbolic link; links below it are not followed), sorted by path."""
    root = root.resolve()
    out = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames.sort()
        for name in sorted(filenames):
            p = Path(dirpath) / name
            if p.is_symlink() or not p.is_file():
                continue
            out.append((prefix + p.relative_to(root).as_posix(), sha256_file(p)))
    return [f"{h}  {rel}" for rel, h in sorted(out)]


def tree_hash(lines: Sequence[str]) -> str:
    """The tree hash of a file list (module docstring)."""
    return sha256_text("".join(ln + "\n" for ln in lines))


#: Tree hash of a missing or empty directory. A required pristine copy never has it (addendum A5).
EMPTY_TREE = tree_hash([])


def import_closure(entry_points: Iterable[str], scripts: Path = SCRIPTS) -> List[str]:
    """Every module file under ``scripts`` reachable from ``entry_points`` by ``import`` or
    ``from ... import`` statements anywhere in a module (function-level imports included).
    O(modules + imports)."""
    seen: set = set()
    todo = list(entry_points)
    while todo:
        name = todo.pop()
        if name in seen:
            continue
        path = scripts / name
        if not path.is_file():
            continue
        seen.add(name)
        for node in ast.walk(ast.parse(path.read_text(), str(path))):
            mods: List[str] = []
            if isinstance(node, ast.Import):
                mods = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
                mods = [node.module]
            for m in mods:
                candidate = m.split(".")[0] + ".py"
                if (scripts / candidate).is_file():
                    todo.append(candidate)
    return sorted(seen)


def git_state(path: Path) -> Dict[str, Any]:
    """Commit and dirty state of a checkout (``git status --porcelain`` non-empty)."""
    def run(*args: str) -> str:
        r = subprocess.run(["git", "-C", str(path), *args], capture_output=True, text=True)
        if r.returncode:
            raise FreezeError(f"git {' '.join(args)} in {path}: {r.stderr.strip()}")
        return r.stdout.strip()
    status = run("status", "--porcelain")
    return {"commit": run("rev-parse", "HEAD"), "dirty": bool(status),
            "dirty_paths": [ln[3:] for ln in status.splitlines()]}


def read_sums(path: Path) -> Dict[str, str]:
    """A ``shasum`` file as ``{relative path: sha256}``."""
    out = {}
    for ln in path.read_text().splitlines():
        if ln.strip():
            h, rel = ln.split(None, 1)
            out[rel.strip().lstrip("*")] = h
    return out


def check_specs(prep: Path) -> Dict[str, str]:
    """Verify every file of ``SPECS.sha256`` under ``prep``; return them."""
    sums = read_sums(prep / "SPECS.sha256")
    for rel, h in sums.items():
        actual = sha256_file(prep / rel)
        if actual != h:
            raise FreezeError(f"{rel}: {actual}, SPECS.sha256 says {h}")
    return sums


def inputs(camp: Path, datasets: Sequence[str], pristine_kinds: Dict[str, List[str]],
           s0_sums: Optional[Dict[str, str]]) -> Tuple[Dict[str, Any], List[str]]:
    """Identity of every input a window reads (module docstring). Returns the per-dataset record
    and the per-file list."""
    record: Dict[str, Any] = {}
    every: List[str] = []
    for ds in datasets:
        entry: Dict[str, Any] = {}
        lines = file_lines(camp / "datasets" / ds, f"datasets/{ds}/")
        entry["dataset_tree"] = tree_hash(lines)
        every += lines
        for suffix in (".jsonl", ".final-sample.jsonl"):
            p = camp / "traces" / f"{ds}{suffix}"
            if p.is_file():
                h = sha256_file(p)
                entry["trace" if suffix == ".jsonl" else "final_sample"] = h
                every.append(f"{h}  traces/{ds}{suffix}")
        entry["pristine"] = {}
        for kind in pristine_kinds.get(ds, []):
            plines = file_lines(camp / "pristine" / kind / ds, f"pristine/{kind}/{ds}/")
            entry["pristine"][kind] = tree_hash(plines)
            every += plines
        record[ds] = entry
    every.sort(key=lambda ln: ln.split("  ", 1)[1])
    if s0_sums:
        mismatches = [ln for ln in every
                      if (lambda h, rel: rel in s0_sums and s0_sums[rel] != h)(*ln.split("  ", 1))]
        if mismatches:
            raise FreezeError(f"{len(mismatches)} input files differ from the S0 INPUTS.sha256, e.g. {mismatches[0]}")
    return record, every


def pristine_kinds_for(windows: Sequence[Dict[str, Any]], specs: Dict[str, Any]) -> Dict[str, List[str]]:
    """Pristine copies each dataset needs: the pristine kind of every arm of every window on it
    (block I: the feeder's and GDS's copies, the others load from scratch)."""
    need: Dict[str, set] = {}
    for w in windows:
        spec = specs[w["window"]]
        if spec["block"] == "I":
            for system in spec["arms"]:
                arm, procedure = rw.IMPORT_SYSTEMS[system]
                if procedure in ("feeder-snapshot", "gds-projection"):
                    for ds in spec["datasets"]:
                        need.setdefault(ds, set()).add(rw.ARMS[arm][1])
            continue
        for arm in spec["arms"]:
            kind = rw.ARMS[arm][1]
            if kind:
                need.setdefault(spec["dataset"], set()).add(kind)
    return {ds: sorted(k) for ds, k in need.items()}


def environment() -> Dict[str, Any]:
    """Host identity (no user data): macOS, hardware model, CPU, memory, Python."""
    def cmd(*argv: str) -> Optional[str]:
        try:
            return subprocess.run(argv, capture_output=True, text=True, timeout=10).stdout.strip() or None
        except (OSError, subprocess.TimeoutExpired):
            return None
    mem = cmd("sysctl", "-n", "hw.memsize")
    return {"macos": cmd("sw_vers", "-productVersion"), "macos_build": cmd("sw_vers", "-buildVersion"),
            "hardware_model": cmd("sysctl", "-n", "hw.model"), "cpu": cmd("sysctl", "-n", "machdep.cpu.brand_string"),
            "memory_bytes": int(mem) if mem and mem.isdigit() else None, "python": platform.python_version(),
            "machine": platform.machine()}


def products(tools: rw.Tools) -> Dict[str, Any]:
    """Executables, tree hashes and downloaded archives of the products (module docstring)."""
    root = tools.root
    out: Dict[str, Any] = {"binaries": {}, "trees": {}, "archives": {}}
    for name, path in (("knotrel-server", tools.knotrel("K-CF-D")), ("knotrel-pg-feeder", tools.feeder),
                       ("postgres", tools.pgbin / "postgres"), ("psql", tools.pgbin / "psql"),
                       ("initdb", tools.pgbin / "initdb"), ("pg_isready", tools.pgbin / "pg_isready"),
                       ("java", tools.java_home / "bin/java")):
        out["binaries"][name] = sha256_file(path)
    for name, path in (("postgresql-18", tools.pgbin.parent), ("neo4j-community", tools.neo4j_dist),
                       ("java-home", tools.java_home), ("feeder-sql", tools.feeder_sql)):
        out["trees"][name] = tree_hash(file_lines(path))
    for p in sorted(root.glob("*/*")):
        if p.is_file() and p.suffix in (".dmg", ".gz", ".jar"):
            out["archives"][p.relative_to(root).as_posix()] = sha256_file(p)
    gds = sorted((tools.neo4j_dist / "products").glob("neo4j-graph-data-science-*.jar"))
    for p in gds:
        out["archives"][f"neo4j-products/{p.name}"] = sha256_file(p)
    return out


def build(camp: Path, tools: rw.Tools, xcomp_commit: str, core: Path, sessions: Dict[str, List[str]],
          approval: Optional[str], prep: Path = FREEZE_PREP) -> Tuple[Dict[str, Any], List[str]]:
    """The freeze record and the per-file input list (module docstring)."""
    specs_sums = check_specs(prep)
    order = json.loads((prep / "ORDER.json").read_text())
    specs = {json.loads((prep / rel).read_text())["window"]: json.loads((prep / rel).read_text())
             for rel in specs_sums if rel.startswith("specs/f-")}
    windows = order["windows"]
    names = {w["window"] for w in windows}
    for session, members in sessions.items():
        unknown = [w for w in members if w not in names]
        if unknown:
            raise FreezeError(f"session {session}: unknown windows {unknown}")
    datasets = sorted({specs[w["window"]]["dataset"] for w in windows if specs[w["window"]]["block"] != "I"}
                      | {d for w in windows if specs[w["window"]]["block"] == "I" for d in specs[w["window"]]["datasets"]})
    s0_list = camp / "datasets"
    s0_sums_path = s0_list.resolve().parent / "INPUTS.sha256"
    s0_sums = read_sums(s0_sums_path) if s0_sums_path.is_file() else None
    record_inputs, every = inputs(camp, datasets, pristine_kinds_for(windows, specs), s0_sums)
    scripts = import_closure(ENTRY_POINTS)
    config_root = rw.CONFIG
    record: Dict[str, Any] = {
        "schema": SCHEMA, "campaign": rw.CAMPAIGN, "status": "FROZEN" if approval else "DRAFT",
        "approval": approval, "built_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "protocol": {"revision": PROTOCOL_REVISION,
                     "files": {p.name: sha256_file(p) for p in sorted(CAMPAIGN_DIR.glob("*.md"))}},
        "repository": git_state(REPO), "core": git_state(core),
        "scripts": {f"scripts/{n}": sha256_file(SCRIPTS / n) for n in scripts},
        "config": {ln.split("  ", 1)[1]: ln.split("  ", 1)[0]
                   for ln in file_lines(config_root, "results/ext-connectivity-v1.7.0/config/")},
        "load_tool": {"sha256": sha256_file(tools.xcomp), "built_from_commit": xcomp_commit},
        "products": products(tools),
        "inputs": {"datasets": record_inputs, "files": len(every), "list_sha256": tree_hash(every),
                   "checked_against_s0_inputs": s0_sums is not None},
        "specifications": {"files": specs_sums, "specs_sha256_file": sha256_file(prep / "SPECS.sha256"),
                           "campaign_seed": order["campaign_seed"]},
        "windows": [{"window": w["window"], "block": w["matrix_block"], "dataset": w["dataset"],
                     "rounds": w["rounds"], "seed": w["seed"], "open_loop_s": w["open_loop_s"],
                     "status": "smoke pending" if w["matrix_block"] == "I" else "frozen"} for w in windows],
        "rules": {"gate": rw.GATE_RULES, "min_disk_gb": rw.MIN_DISK_GB, "floor_disk_gb": rw.FLOOR_DISK_GB,
                  "budget_bytes": rw.BUDGET_BYTES, "client_limits": {"cores": rw.CLIENT_CORES_LIMIT,
                                                                     "lateness_us": rw.CLIENT_LATENESS_US},
                  "stale_bound_main_ms": rw.STALE_BOUND_MAIN_MS,
                  "stale_sensitivity": [list(x) for x in rw.STALE_SENSITIVITY],
                  "pg_memory_method_validated": rw.PG_MEMORY_METHOD_VALIDATED,
                  "retention": "all", "dispatch_qos": "default", "max_minutes": 75,
                  "invalid_rerun": "once, at the end of the window (PLAN 9.4)",
                  "analysis_schema": __import__("analyze_xcomp").SCHEMA,
                  "estimands_and_classes": "PLAN 12 (median over rounds, order-statistic interval, CF5 rule)"},
        "block_I": BLOCK_I,
        "sessions": sessions,
        "environment": environment(),
    }
    return record, every


ADDENDA_SCHEMA = "xcomp-freeze-addenda-1"


def addenda_chain(frozen: str, rel: str, addenda: Optional[Dict[str, Any]]) -> Tuple[str, List[str]]:
    """The approved version of ``rel``: its frozen hash carried through every addendum, in order,
    whose ``files[rel]["from"]`` is the current hash. Returns the final hash and the addenda applied.
    An addendum naming ``rel`` with another ``from`` does not apply (it amends another version).
    O(addenda)."""
    current, applied = frozen, []
    for entry in (addenda or {}).get("addenda", []):
        change = entry.get("files", {}).get(rel)
        if change and change.get("from") == current:
            current = change["to"]
            applied.append(entry["id"])
    return current, applied


def check_addenda(addenda: Dict[str, Any], record_sha256: str) -> List[str]:
    """Problems with an addenda file: its schema, the freeze record it amends, and each entry's id,
    approval and file changes."""
    problems = []
    if addenda.get("schema") != ADDENDA_SCHEMA:
        problems.append(f"addenda: schema is {addenda.get('schema')!r}, expected {ADDENDA_SCHEMA!r}")
    if addenda.get("freeze_record_sha256") != record_sha256:
        problems.append("addenda: they amend another freeze record")
    for entry in addenda.get("addenda", []):
        if not entry.get("id") or not entry.get("approval") or not isinstance(entry.get("files"), dict):
            problems.append(f"addenda: entry {entry.get('id')!r} lacks an id, an approval or its files")
        copies = entry.get("pristine", {})
        if not isinstance(copies, dict) or any(not isinstance(k, str) or k.count("/") != 1 or ".." in k
                                               or not isinstance(v, str) for k, v in copies.items()):
            problems.append(f"addenda: entry {entry.get('id')!r} has malformed pristine hashes")
        added = entry.get("new_files", {})
        if not isinstance(added, dict) or any(not isinstance(k, str) or k.startswith("/") or ".." in k.split("/")
                                              or not isinstance(v, str) for k, v in added.items()):
            problems.append(f"addenda: entry {entry.get('id')!r} has malformed new_files")
        extra = entry.get("campaign_files", {})
        if not isinstance(extra, dict) or any(not isinstance(k, str) or k.startswith("/") or ".." in k.split("/")
                                              or not isinstance(v, str) for k, v in extra.items()):
            problems.append(f"addenda: entry {entry.get('id')!r} has malformed campaign_files")
    return problems


def addenda_pristine(addenda: Optional[Dict[str, Any]]) -> Dict[Tuple[str, str], Tuple[str, str]]:
    """Pristine copies whose tree hash an approved addendum sets (addendum A5: copies the freeze
    recorded as empty trees, built afterwards), as ``{(dataset, kind): (tree hash, addendum id)}``.
    Entries are ``"<kind>/<dataset>": hash``; a later addendum naming the same copy replaces it."""
    out: Dict[Tuple[str, str], Tuple[str, str]] = {}
    for entry in (addenda or {}).get("addenda", []):
        for key, h in entry.get("pristine", {}).items():
            kind, _, ds = key.partition("/")
            out[(ds, kind)] = (h, entry["id"])
    return out


def addenda_new_files(addenda: Optional[Dict[str, Any]]) -> Dict[str, Tuple[str, str]]:
    """Files of the checkout (scripts, configuration) added by approved addenda (addendum A6: the
    block I import configuration of PGK-F), as ``{path relative to the checkout: (sha256, addendum
    id)}``. Verify checks each like a frozen file. A later addendum naming the same path replaces it."""
    out: Dict[str, Tuple[str, str]] = {}
    for entry in (addenda or {}).get("addenda", []):
        for rel, h in entry.get("new_files", {}).items():
            out[rel] = (h, entry["id"])
    return out


def addenda_campaign_files(addenda: Optional[Dict[str, Any]]) -> Dict[str, Tuple[str, str]]:
    """Campaign-directory files added by approved addenda (addendum A4: new window specifications,
    their plans and run order), as ``{relative path: (sha256, addendum id)}``. A later addendum
    naming the same path replaces the earlier hash."""
    out: Dict[str, Tuple[str, str]] = {}
    for entry in (addenda or {}).get("addenda", []):
        for rel, h in entry.get("campaign_files", {}).items():
            out[rel] = (h, entry["id"])
    return out


def verify(record: Dict[str, Any], camp: Path, xcomp: Path, check_inputs: bool = False,
           root: Path = REPO, addenda: Optional[Dict[str, Any]] = None,
           applied: Optional[Dict[str, List[str]]] = None) -> List[str]:
    """Differences between ``record`` and the files a session will use (module docstring).
    ``addenda`` (already checked with ``check_addenda``) lets a file match its approved version;
    ``applied`` receives, per file, the addenda that version carries."""
    problems: List[str] = []
    if record.get("status") != "FROZEN" or not record.get("approval"):
        problems.append(f"record status is {record.get('status')!r}: a formal session needs a FROZEN record "
                        "with the maintainer's approval")
    for group in ("scripts", "config"):
        for rel, h in record.get(group, {}).items():
            path = root / rel
            expected, chain = addenda_chain(h, rel, addenda)
            if not path.is_file():
                problems.append(f"{rel}: missing")
            elif sha256_file(path) != expected:
                problems.append(f"{rel}: differs from the freeze record"
                                + (f" and its addenda ({', '.join(chain)})" if chain else ""))
            elif chain and applied is not None:
                applied[rel] = chain
    for rel, (h, aid) in addenda_new_files(addenda).items():
        path = root / rel
        if not path.is_file():
            problems.append(f"{rel}: missing (added by addendum {aid})")
        elif sha256_file(path) != h:
            problems.append(f"{rel}: differs from addendum {aid}")
        elif applied is not None:
            applied[rel] = [aid]
    if sha256_file(xcomp) != record["load_tool"]["sha256"]:
        problems.append(f"{xcomp}: load tool differs from the freeze record")
    for rel, h in record["specifications"]["files"].items():
        path = camp / rel
        if rel.startswith("specs/") or path.exists():
            if not path.is_file():
                problems.append(f"{rel}: missing in the campaign directory")
            elif sha256_file(path) != h:
                problems.append(f"{rel}: differs from the freeze record")
    for rel, (h, aid) in addenda_campaign_files(addenda).items():
        path = camp / rel
        if rel.startswith("specs/") or path.exists():
            if not path.is_file():
                problems.append(f"{rel}: missing in the campaign directory (addendum {aid})")
            elif sha256_file(path) != h:
                problems.append(f"{rel}: differs from addendum {aid}")
            elif applied is not None:
                applied[rel] = [aid]
    if check_inputs:
        replaced = addenda_pristine(addenda)
        for ds, entry in record["inputs"]["datasets"].items():
            if tree_hash(file_lines(camp / "datasets" / ds, f"datasets/{ds}/")) != entry["dataset_tree"]:
                problems.append(f"datasets/{ds}: differs from the freeze record")
            for suffix, key in ((".jsonl", "trace"), (".final-sample.jsonl", "final_sample")):
                if key in entry and sha256_file(camp / "traces" / f"{ds}{suffix}") != entry[key]:
                    problems.append(f"traces/{ds}{suffix}: differs from the freeze record")
            for kind, h in entry["pristine"].items():
                h, source = replaced.get((ds, kind), (h, None))
                rel = f"pristine/{kind}/{ds}"
                if h == EMPTY_TREE:
                    problems.append(f"{rel}: recorded as an empty tree; a window that clones it would fail "
                                    "(addendum A5: a required pristine copy is never empty)")
                elif tree_hash(file_lines(camp / "pristine" / kind / ds, f"{rel}/")) != h:
                    problems.append(f"{rel}: differs from " + (f"addendum {source}" if source else "the freeze record"))
                elif source and applied is not None:
                    applied[rel] = [source]
    return problems


def parse_sessions(values: Sequence[str]) -> Dict[str, List[str]]:
    """``NAME=W1,W2`` options as ``{NAME: [W1, W2]}``."""
    out: Dict[str, List[str]] = {}
    for v in values:
        name, _, members = v.partition("=")
        if not name or not members:
            raise SystemExit(f"--session: expected NAME=W1,W2, got {v!r}")
        out[name] = members.split(",")
    return out


def main_verify(argv: Sequence[str]) -> int:
    """``verify`` subcommand (module docstring)."""
    p = argparse.ArgumentParser(prog="xcomp_freeze_record.py verify")
    p.add_argument("--record", required=True)
    p.add_argument("--camp", required=True)
    p.add_argument("--xcomp", required=True)
    p.add_argument("--inputs", action="store_true")
    p.add_argument("--addenda")
    a = p.parse_args(argv)
    record_path = confined(a.record, "--record")
    record = json.loads(record_path.read_text())
    problems: List[str] = []
    addenda = None
    applied: Dict[str, List[str]] = {}
    if a.addenda:
        addenda = json.loads(confined(a.addenda, "--addenda").read_text())
        problems += check_addenda(addenda, sha256_file(record_path))
    problems += verify(record, confined_directory(a.camp, "--camp"), confined(a.xcomp, "--xcomp"), a.inputs,
                       addenda=addenda, applied=applied)
    for line in problems:
        print(f"freeze verify: {line}", file=sys.stderr)
    print(json.dumps({"verified": not problems, "problems": len(problems), "inputs_checked": a.inputs,
                      "addenda_applied": applied}))
    return 1 if problems else 0


def main(argv: Optional[Sequence[str]] = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv[:1] == ["verify"]:
        return main_verify(argv[1:])
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--camp", required=True)
    p.add_argument("--xcomp", required=True)
    p.add_argument("--xcomp-commit", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--inputs-list", required=True)
    p.add_argument("--tools", default=str(rw.EVIDENCE / rw.CAMPAIGN / "tools"))
    p.add_argument("--core", default=str(REPO.parent / "knotrel"))
    p.add_argument("--session", action="append", default=[])
    p.add_argument("--approval")
    a = p.parse_args(argv)
    out, listing = confined(a.out, "--out"), confined(a.inputs_list, "--inputs-list")
    for path in (out, listing):
        if path.exists():
            raise SystemExit(f"{path} exists: a freeze record is never overwritten")
    tools = rw.Tools(confined_directory(a.tools, "--tools"), confined(a.xcomp, "--xcomp"))
    try:
        record, every = build(confined_directory(a.camp, "--camp"), tools, a.xcomp_commit,
                              Path(a.core).resolve(), parse_sessions(a.session), a.approval)
    except FreezeError as e:
        print(f"freeze: {e}", file=sys.stderr)
        return 2
    listing.write_text("".join(ln + "\n" for ln in every))
    out.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
    print(json.dumps({"status": record["status"], "windows": len(record["windows"]), "input_files": len(every),
                      "inputs_list_sha256": record["inputs"]["list_sha256"], "out": str(out)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
