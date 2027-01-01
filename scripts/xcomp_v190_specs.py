"""Windows, inputs and sessions of the 1.9.0 comparison (#181, ``results/ext-connectivity-v1.9.0/PLAN.md``).

    xcomp_v190_specs.py specs  --out DIR                 specs/*.json, ORDER.json, SPECS.sha256
    xcomp_v190_specs.py inputs --camp DIR --out FILE     identity of every input, checked
    xcomp_v190_specs.py run    --camp DIR --session N    the windows of one session, in order

The windows reuse the datasets, traces, stage plans and request rates of the 1.7.0 comparison
(``xcomp_freeze_specs``). Every rate is the published one, so the load does not depend on how fast
Knotrel 1.9.0 is.

``inputs`` hashes the datasets, the traces, the prepared data of every arm, the programs and the
configuration. The datasets, the traces and the prepared data of PostgreSQL and Neo4j must equal
those frozen for 1.7.0 (``FREEZE.json``): any difference stops it. Time: one read of every hashed
byte (a few GB).

``run`` first computes the inputs again and compares them with the published ``INPUTS.json``, waits until
the host is quiet (``xcomp_settle.py``), and then runs the session's windows. A window that did not
finish, or whose host conditions were not met, runs once more as a whole at the end of the session,
with ``-b`` added to its name; the first run is kept. The decision reads the status of the window and
never a measured value.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))
import run_xcomp_window as rw  # noqa: E402
import xcomp_freeze_record as fr  # noqa: E402
import xcomp_freeze_specs as fs  # noqa: E402
from cli_paths import confined, confined_directory  # noqa: E402

FROZEN_170 = fs.CAMPAIGN / "FREEZE.json"
#: Block G1: dataset, matrix block of its rates, seconds of an open-loop stage, longest window.
#: web-Google took 75.3 minutes for 1.7.0, just over the 75 allowed, and lost its classes for it.
COMPARED: Tuple[Tuple[str, str, int, int], ...] = (
    ("fragmented-100000", "G1", 20, 75),
    ("sparse-d4-10000", "G1", 20, 75),
    ("hub-100000", "G1", 20, 75),
    ("sparse-d4-1000000", "G1", 15, 75),
    ("snap-webgoogle", "G1-R", 15, 80),
)
#: Block V: 1.9.0 against 1.8.0, four ABBA quartets (eight paired rounds).
VERSIONS = ("fragmented-100000", "sparse-d4-1000000")
VERSION_ARMS = ("K-CF-D", "K-CF-D-180")
VERSION_OBSERVATIONS = 16
#: Block I: the systems that load a durable graph, each through its fastest supported path.
LOADED = ("PG-L", "N4J", "K-D")
REPETITIONS = 3
RESULTS = SCRIPTS.parent / "results" / rw.CAMPAIGN
#: Blocks of each session. The host is rebooted before each one.
SESSIONS = {1: ("G1",), 2: ("V", "I")}


def generate(s0: Dict[str, Any], r4: Dict[str, Any]) -> Dict[str, Any]:
    """Every file to write, as ``{relative path: JSON value}``."""
    rates = fs.load_rates(s0, r4)
    files: Dict[str, Any] = {}
    windows: List[Dict[str, Any]] = []

    def add(name: str, block: str, dataset: str, arms: Sequence[str], rounds: int, seconds: int,
            minutes: int, cell: Dict[str, Optional[int]]) -> None:
        plans = {}
        for arm in arms:
            plans[arm] = f"specs/plan-{name}-{arm}.json"
            files[plans[arm]] = fs.plan_for("G1", arm, cell, seconds)
        spec = {"window": name, "block": block, "dataset": dataset, "arms": list(arms), "rounds": rounds,
                "seed": fs.order_seed(name), "plans": plans, "formal": True, "max_minutes": minutes,
                "retention": "all", "dispatch_qos": "default", "knotrel_log": None}
        check = rw.pairing_preflight(rw.validate_spec(spec))
        if not check["ok"]:
            raise SystemExit(f"{name}: {check['problem']}")
        files[f"specs/{name}.json"] = spec
        windows.append({"window": name, "block": block, "dataset": dataset, "rates": cell,
                        "order": rw.schedule(block, arms, rounds, spec["seed"])})

    for dataset, matrix, seconds, minutes in COMPARED:
        add(f"p-g1-{dataset}", "G1", dataset, fs.G1_ARMS, 6, seconds, minutes, rates[(matrix, dataset)])
    for dataset in VERSIONS:
        seconds = next(s for d, _, s, _ in COMPARED if d == dataset)
        add(f"p-v-{dataset}", "V", dataset, VERSION_ARMS, VERSION_OBSERVATIONS, seconds, 75,
            rates[("G1", dataset)])
    datasets = [d for d, _, _, _ in COMPARED]
    for repetition in range(REPETITIONS):
        name = f"p-i-rep{repetition + 1}"
        spec = {"window": name, "block": "I", "dataset": "compared-datasets", "datasets": datasets,
                "arms": list(LOADED), "rounds": 1, "repetition": repetition, "seed": repetition, "plans": {},
                "formal": True, "max_minutes": 75, "retention": "all", "dispatch_qos": "default",
                "knotrel_log": None}
        files[f"specs/{name}.json"] = rw.validate_spec(spec)
        windows.append({"window": name, "block": "I", "dataset": spec["dataset"], "rates": None,
                        "order": rw.import_schedule(LOADED, datasets, repetition)})
    files["ORDER.json"] = {"campaign_seed": fs.CAMPAIGN_SEED, "windows": windows}
    return files


def pristine_kinds() -> Dict[str, List[str]]:
    """The prepared data that the windows need, by dataset."""
    kinds = {d: {rw.ARMS[arm][1] for arm in fs.G1_ARMS} for d, _, _, _ in COMPARED}
    for dataset in VERSIONS:
        kinds[dataset] |= {rw.ARMS[arm][1] for arm in VERSION_ARMS}
    return {d: sorted(k) for d, k in kinds.items()}


def differences(now: Dict[str, Any], frozen: Dict[str, Any]) -> List[str]:
    """What is not as frozen for 1.7.0, apart from Knotrel's own prepared data."""
    out = []
    for dataset, entry in now.items():
        old = frozen[dataset]
        for key in ("dataset_tree", "trace", "final_sample"):
            if entry.get(key) != old.get(key):
                out.append(f"{dataset} {key}")
        out += [f"{dataset} {kind}" for kind, digest in entry["pristine"].items()
                if not kind.startswith("knotrel") and digest != old["pristine"].get(kind)]
    return out


def inputs(camp: Path, tools: rw.Tools) -> Dict[str, Any]:
    """The identity of every input; stops if one that 1.7.0 also used has changed."""
    frozen = json.loads(FROZEN_170.read_text())
    record, every = fr.inputs(camp, [d for d, _, _, _ in COMPARED], pristine_kinds(), None)
    wrong = differences(record, frozen["inputs"]["datasets"])
    config = {ln.split("  ", 1)[1]: ln.split("  ", 1)[0]
              for ln in fr.file_lines(rw.CONFIG, "results/ext-connectivity-v1.7.0/config/")}
    wrong += [path for path, digest in frozen["config"].items() if config.get(path) != digest]
    databases = {"postgres": tools.pgbin / "postgres", "java": tools.java_home / "bin/java"}
    programs = {name: fr.sha256_file(path) for name, path in databases.items()}
    wrong += [name for name, digest in programs.items() if frozen["products"]["binaries"][name] != digest]
    trees = {"postgresql-18": fr.tree_hash(fr.file_lines(tools.pgbin.parent)),
             "neo4j-community": fr.tree_hash(fr.file_lines(tools.neo4j_dist))}
    wrong += [name for name, digest in trees.items() if frozen["products"]["trees"][name] != digest]
    if wrong:
        raise SystemExit(f"not as frozen for 1.7.0: {', '.join(wrong)}")
    programs.update({f"knotrel-server {arm}": fr.sha256_file(tools.knotrel(arm)) for arm in VERSION_ARMS},
                    xcomp=fr.sha256_file(tools.xcomp))
    scripts = fr.import_closure(("run_xcomp_window.py", "analyze_xcomp.py", "xcomp_v190_specs.py",
                                 "interference_monitor.py", "monitor_window_memory.py", "window_conformity.py",
                                 "host_preflight.py", "xcomp_settle.py"))
    return {"campaign": rw.CAMPAIGN, "datasets": record, "files": len(every),
            "list_sha256": fr.tree_hash(every), "same_as_1_7_0": True, "programs": programs, "trees": trees,
            "config": config, "scripts": {f"scripts/{n}": fr.sha256_file(SCRIPTS / n) for n in scripts},
            "environment": fr.environment()}


def session_windows(session: int, order: Dict[str, Any]) -> List[str]:
    """The windows of a session, in the order of ``ORDER.json``."""
    return [w["window"] for w in order["windows"] if w["block"] in SESSIONS[session]]


def to_repeat(record: Dict[str, Any]) -> bool:
    """Whether a window runs again: it is incomplete or its host conditions were not met. A window that
    only took too long is not repeated, because it would take as long again."""
    return record["status"] != "COMPLETE" or record.get("conformity") == "NONCONFORMING"


def run(camp: Path, session: int) -> int:
    """Run one session (module docstring). Returns the number of windows left without a valid run."""
    tools = rw.default_tools()
    frozen = json.loads((RESULTS / "INPUTS.json").read_text())
    now = inputs(camp, tools)
    changed = sorted(k for k in frozen if k != "environment" and frozen[k] != now[k])
    if changed:
        raise SystemExit(f"not as in INPUTS.json: {', '.join(changed)}")
    logs = camp / "sessions" / f"{session}-{time.strftime('%Y%m%d-%H%M%S')}"
    logs.mkdir(parents=True)
    (logs / "environment.json").write_bytes(fs.dump(now["environment"]))
    settle = subprocess.run([sys.executable, str(SCRIPTS / "xcomp_settle.py"), "--dir", str(logs / "settle")])
    if settle.returncode:
        raise SystemExit("the host did not become quiet; nothing was measured")

    def window(name: str, suffix: str = "") -> bool:
        spec = json.loads((RESULTS / "windows/specs" / f"{name}.json").read_text())
        spec["window"] = name + suffix
        rw.window(tools, camp, spec)
        record = json.loads((camp / "windows" / spec["window"] / "window.json").read_text())
        print(json.dumps({k: record.get(k) for k in ("window", "status", "conformity", "reason")}), flush=True)
        return not to_repeat(record)

    again = [name for name in session_windows(session, json.loads((RESULTS / "windows/ORDER.json").read_text()))
             if not window(name)]
    left = [name for name in again if not window(name, "-b")]
    print(json.dumps({"session": session, "repeated": again, "without_a_valid_run": left}))
    return len(left)


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("specs").add_argument("--out", required=True)
    identity = commands.add_parser("inputs")
    identity.add_argument("--camp", required=True)
    identity.add_argument("--out", required=True)
    session = commands.add_parser("run")
    session.add_argument("--camp", required=True)
    session.add_argument("--session", type=int, choices=sorted(SESSIONS), required=True)
    args = parser.parse_args(argv)
    if args.command == "run":
        return 1 if run(confined_directory(args.camp, "--camp"), args.session) else 0
    out = confined(args.out, "--out")
    if args.command == "specs":
        lines = fs.write(out, generate(json.loads(fs.RATES_S0.read_text()), json.loads(fs.RATES_R4.read_text())))
        print(f"{len(lines)} files written to {out}")
    else:
        record = inputs(confined_directory(args.camp, "--camp"), rw.default_tools())
        out.write_bytes(fs.dump(record))
        print(f"{record['files']} input files, all shared ones as frozen for 1.7.0")
    return 0


if __name__ == "__main__":
    sys.exit(main())
