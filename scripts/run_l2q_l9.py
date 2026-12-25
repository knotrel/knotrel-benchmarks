#!/usr/bin/env python3
"""L9 of the v1.8.0 layout-2 qualification: host checks before and after a window (no gate).

Plan: ``results/v1.8.0-layout2-qualification/PLAN.md``, section 4, L9: "Before and after each
window: free disk, swap counters (``vm_stat``), Docker disk image size, no other campaign
process. A window with swap-outs above 100 MB is reported as non-conforming and its block
repeated once."

Usage::

    python3 scripts/run_l2q_l9.py before --out <window dir>/L9 [--allow-container <prefix>]...
    ... the window's blocks ...
    python3 scripts/run_l2q_l9.py after  --out <window dir>/L9 [--allow-container <prefix>]...

``before`` writes ``before.json``; ``after`` writes ``after.json`` and ``l9.json``, which says
whether the window conforms, with every reason. Each snapshot records:

* free and total space of ``/`` and of the evidence directory's file system;
* the ``vm_stat`` counters (page size, swap-ins, swap-outs) and ``sysctl vm.swapusage``;
* ``docker system df`` and the allocated size of Docker Desktop's disk image, when present;
* the campaign processes found: ``knotrel-server``, ``cargo``, ``rustc``, ``etcd``,
  ``cluster-probe`` and any benchmark driver (``scripts/run_*.py``). Only the run's own
  processes are left out, by process id: this script's process and its parents (the window's
  own shell and script), and any ``--exclude-pid``. Every process left out is listed with its
  command line in ``excluded_processes``;
* the Docker containers whose name does not start with an allowed prefix: running ones count,
  stopped ones are listed apart (they use no processor or memory).

The window is **non-conforming** when the swap-outs grew by more than 100 MB (the difference
of the swap-out counters times the page size), or when a campaign process or a running
foreign container is found in either snapshot. The script judges nothing else and never stops or
removes anything it finds.

Exit status: 0 the snapshot was written (and, for ``after``, the window conforms); 3 the window
does not conform; 1 a command it needs failed; 2 a wrong command line.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cli_paths  # noqa: E402

SWAP_LIMIT_BYTES = 100 * 1000 * 1000     # "above 100 MB" (decimal megabytes)
CAMPAIGN_COMMANDS = ("knotrel-server", "cargo", "rustc", "etcd", "cluster-probe")
DRIVER = re.compile(r"(^|[\s/])scripts/run_[a-z0-9_]+\.py(\s|$)")
DOCKER_IMAGE = Path.home() / "Library/Containers/com.docker.docker/Data/vms/0/data/Docker.raw"


def parse_vm_stat(text: str) -> Dict[str, int]:
    """Page size and the swap counters of ``vm_stat``'s output.

    >>> parse_vm_stat("Mach Virtual Memory Statistics: (page size of 16384 bytes)\\n"
    ...               "Swapins:  12.\\nSwapouts:  34.\\n")
    {'page_size': 16384, 'swapins': 12, 'swapouts': 34}
    """
    size = re.search(r"page size of (\d+) bytes", text)
    if not size:
        raise ValueError("vm_stat: no page size")
    out = {"page_size": int(size.group(1))}
    for name in ("Swapins", "Swapouts"):
        m = re.search(rf"^{name}:\s+(\d+)\.?\s*$", text, re.M)
        if not m:
            raise ValueError(f"vm_stat: no {name}")
        out[name.lower()] = int(m.group(1))
    return out


def pid_column(ps_text: str) -> Dict[int, str]:
    """Rows of ``ps -axo pid=,<column>=`` with one column after the process id, by process id.
    The column is kept whole, spaces included: on macOS ``ps`` cuts ``comm`` to 16
    characters unless it is the last column, so each column is read in its own call."""
    rows = {}
    for line in ps_text.splitlines():
        parts = line.strip().split(None, 1)
        if parts and parts[0].isdigit():
            rows[int(parts[0])] = parts[1] if len(parts) > 1 else ""
    return rows


def ps_rows(comm_text: str, args_text: str) -> Dict[int, Dict[str, Any]]:
    """The processes of ``ps -axo pid=,comm=`` and ``ps -axo pid=,args=`` (two calls) by
    process id; a process seen by only one call keeps an empty value for the other."""
    comms, args = pid_column(comm_text), pid_column(args_text)
    return {pid: {"pid": pid, "command": comms.get(pid, ""), "args": args.get(pid, "")}
            for pid in sorted(set(comms) | set(args))}


def campaign_processes(rows: Dict[int, Dict[str, Any]], exclude: Sequence[int]
                       ) -> List[Dict[str, Any]]:
    """The campaign processes among ``rows`` (``ps_rows``), except ``exclude``.

    A process counts when its command's base name is one of ``CAMPAIGN_COMMANDS`` or its
    arguments run a benchmark driver ``scripts/run_*.py``. O(processes).
    """
    return [row for pid, row in sorted(rows.items())
            if pid not in exclude and (os.path.basename(row["command"]) in CAMPAIGN_COMMANDS
                                       or DRIVER.search(row["args"]))]


def foreign_containers(names: Sequence[str], allowed: Sequence[str]) -> List[str]:
    """Container names that start with none of the ``allowed`` prefixes."""
    return sorted(n for n in names if n and not any(n.startswith(p) for p in allowed))


def judge(before: Dict[str, Any], after: Dict[str, Any]) -> Dict[str, Any]:
    """Whether the window conforms, and why not. No gate: the plan repeats a non-conforming
    window's block once."""
    page = after["vm_stat"]["page_size"]
    grown = (after["vm_stat"]["swapouts"] - before["vm_stat"]["swapouts"]) * page
    reasons = []
    if grown > SWAP_LIMIT_BYTES:
        reasons.append(f"swap-outs grew by {grown} bytes, above {SWAP_LIMIT_BYTES}")
    for name, snap in (("before", before), ("after", after)):
        if snap["campaign_processes"]:
            reasons.append(f"{len(snap['campaign_processes'])} campaign process(es) {name}")
        if snap["foreign_containers"]:
            reasons.append(f"foreign container(s) {name}: {', '.join(snap['foreign_containers'])}")
    return {"conforming": not reasons, "reasons": reasons, "swapout_bytes": grown,
            "free_bytes_before": before["disk"]["/"]["free"],
            "free_bytes_after": after["disk"]["/"]["free"]}


def run(argv: Sequence[str]) -> str:
    return subprocess.run(list(argv), capture_output=True, text=True, timeout=60,
                          check=True).stdout


def own_ancestry() -> List[int]:
    """This process and its parents, which are the caller's and never count as campaign
    processes."""
    pids, pid = [], os.getpid()
    while pid > 1 and pid not in pids:
        pids.append(pid)
        try:
            pid = int(run(["ps", "-o", "ppid=", "-p", str(pid)]).strip())
        except (subprocess.SubprocessError, ValueError):
            break
    return pids


def disk(path: Path) -> Dict[str, int]:
    usage = shutil.disk_usage(path)
    return {"free": usage.free, "total": usage.total}


def snapshot(out: Path, allowed: Sequence[str], extra_pids: Sequence[int] = ()) -> Dict[str, Any]:
    rows = ps_rows(run(["ps", "-axo", "pid=,comm="]), run(["ps", "-axo", "pid=,args="]))
    own = own_ancestry()
    excluded = own + [pid for pid in extra_pids if pid not in own]
    running = run(["docker", "ps", "--format", "{{.Names}}"]).split()
    every = run(["docker", "ps", "-a", "--format", "{{.Names}}"]).split()
    image = None
    if DOCKER_IMAGE.exists():
        image = {"path": str(DOCKER_IMAGE), "allocated_bytes": DOCKER_IMAGE.stat().st_blocks * 512,
                 "apparent_bytes": DOCKER_IMAGE.stat().st_size}
    return {
        "time": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "disk": {"/": disk(Path("/")), str(out): disk(out)},
        "vm_stat": parse_vm_stat(run(["vm_stat"])),
        "swapusage": run(["sysctl", "vm.swapusage"]).strip(),
        "docker_system_df": run(["docker", "system", "df"]),
        "docker_disk_image": image,
        "campaign_processes": campaign_processes(rows, excluded),
        "excluded_processes": [rows[pid] for pid in excluded if pid in rows],
        "containers": sorted(every),
        "foreign_containers": foreign_containers(running, allowed),
        "foreign_stopped_containers": foreign_containers(sorted(set(every) - set(running)), allowed),
        "allowed_container_prefixes": list(allowed),
    }


def write(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, indent=1, sort_keys=True) + "\n")


def parse(argv: Optional[List[str]]) -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("when", choices=("before", "after"))
    p.add_argument("--out", required=True, type=lambda v: cli_paths.confined(v, "--out"))
    p.add_argument("--allow-container", action="append", default=[],
                   help="a container name prefix of this window (repeatable)")
    p.add_argument("--exclude-pid", action="append", type=int, default=[],
                   help="a process id of this run, left out of the campaign processes (repeatable)")
    return p.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse(argv)
    # --out is confined at parsing (cli_paths.confined) and checked again here, where the
    # directory is created, in the form l2q_cluster.Evidence uses.
    out = os.path.realpath(args.out)
    if not any(out == r or out.startswith(r + os.sep) for r in cli_paths.allowed_roots()):
        print(f"run_l2q_l9: --out {out} is outside the allowed roots", file=sys.stderr)
        return 2
    args.out = Path(out)
    args.out.mkdir(parents=True, exist_ok=True)
    try:
        snap = snapshot(args.out, args.allow_container, args.exclude_pid)
    except (subprocess.SubprocessError, OSError, ValueError) as error:
        print(f"run_l2q_l9: {error}", file=sys.stderr)
        return 1
    write(args.out / f"{args.when}.json", snap)
    if args.when == "before":
        return 0
    before_path = args.out / "before.json"
    if not before_path.exists():
        print("run_l2q_l9: no before.json in --out", file=sys.stderr)
        return 1
    verdict = judge(json.loads(before_path.read_text()), snap)
    write(args.out / "l9.json", verdict)
    print(json.dumps(verdict, sort_keys=True))
    return 0 if verdict["conforming"] else 3


if __name__ == "__main__":
    sys.exit(main())
