#!/usr/bin/env python3
"""Light memory sampler for the v1.7.0 qualification windows, with the stop rule of amendment A1.

Plan: results/v1.7.0-qualification/PLAN.md, section 9, A1 (knotrel#191). It runs next to a
window and appends one JSON line per sample to ``OUT/memory.jsonl``:

- every ``--interval`` seconds (default 10): the ``vm_stat`` counters (swap-ins, swap-outs,
  free, active, inactive, wired, compressor pages), ``vm.swapusage``, the ``memory_pressure``
  free percentage, and the RSS of the measured processes (``knotrel-server``,
  ``knotrel-pg-feeder``, ``load``) and of Docker (its virtual machine and backend), from one
  ``ps`` call;
- every ``--slow-interval`` seconds (default 60): the memory footprint of the 12 largest
  processes (``top -l 1``), and the Linux memory of the Docker virtual machine as the
  PostgreSQL container sees it (``/proc/meminfo``: total, free, available, page cache).

**Stop rule (A1).** A15 makes a window NONCONFORMING on any swap-out. The swap-out counter
never decreases, so the first sample whose swap-out count exceeds the window's starting count
makes the window definitively nonconforming. The sampler then writes ``--stop-file`` once
(the time and the counters) and keeps sampling until it is stopped. The runner checks that
file before each step and runs no further step; the data already collected are kept.

Cost: one ``vm_stat``, ``sysctl``, ``memory_pressure`` and ``ps`` call per interval, plus one
``top`` and one ``docker exec`` per slow interval.

Usage: monitor_v170q_memory.py OUT --stop-file PATH [--interval 10] [--slow-interval 60]
       [--container knotrel-pg-test-18]
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cli_paths import confined  # noqa: E402

#: Docker container names: letters, digits, '_', '.', '-' (validated before use as an argument).
CONTAINER = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}")
WATCHED = {"knotrel-server": "knotrel_server", "knotrel-pg-feeder": "feeder", "load": "load_tool",
           "com.apple.Virtualization.VirtualMachine": "docker_vm", "com.docker.backend": "docker_backend"}


def run(argv, timeout=15) -> str:
    try:
        return subprocess.run(argv, capture_output=True, text=True, timeout=timeout).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def parse_vm_stat(text: str) -> Dict[str, int]:
    out = {}
    for key, name in (("Swapins", "swapins"), ("Swapouts", "swapouts"), ("Pages free", "free"),
                      ("Pages active", "active"), ("Pages inactive", "inactive"), ("Pages wired down", "wired"),
                      ("Pages stored in compressor", "compressed_stored"),
                      ("Pages occupied by compressor", "compressor_pages")):
        m = re.search(rf"^{re.escape(key)}:\s+(\d+)\.", text, re.M)
        if m:
            out[name] = int(m.group(1))
    m = re.search(r"page size of (\d+) bytes", text)
    if m:
        out["page_bytes"] = int(m.group(1))
    return out


def parse_swap(text: str) -> Optional[float]:
    m = re.search(r"used = *([0-9.]+)M", text)
    return float(m.group(1)) if m else None


def parse_pressure(text: str) -> Optional[int]:
    m = re.search(r"free percentage: *(\d+)%", text)
    return int(m.group(1)) if m else None


def parse_ps(text: str) -> Dict[str, Dict[str, Any]]:
    """RSS in MiB per watched role (summed over its processes) from ``ps -A -o pid=,rss=,comm=``."""
    roles: Dict[str, Dict[str, Any]] = {}
    for line in text.splitlines():
        parts = line.split(None, 2)
        if len(parts) != 3 or not parts[0].isdigit() or not parts[1].isdigit():
            continue
        name = parts[2].rsplit("/", 1)[-1]
        role = WATCHED.get(name)
        if role is None:
            continue
        r = roles.setdefault(role, {"rss_mib": 0.0, "pids": []})
        r["rss_mib"] += int(parts[1]) / 1024.0
        r["pids"].append(int(parts[0]))
    return roles


def parse_meminfo(text: str) -> Dict[str, float]:
    out = {}
    for key in ("MemTotal", "MemFree", "MemAvailable", "Cached", "Buffers", "Shmem"):
        m = re.search(rf"^{key}:\s+(\d+) kB", text, re.M)
        if m:
            out[key.lower() + "_mib"] = int(m.group(1)) / 1024.0
    return out


def parse_top(text: str):
    """Rows of ``top -stats pid,command,mem``: the first field is the PID, the last the footprint
    (``123M``, ``1.5G``, optionally followed by ``+`` or ``-``); the command is in between."""
    rows = []
    for line in text.splitlines():
        fields = line.split()
        if len(fields) < 3 or not fields[0].isdigit():
            continue
        mem = fields[-1].rstrip("+-")
        unit, number = mem[-1:], mem[:-1]
        if unit not in ("K", "M", "G") or not number.replace(".", "", 1).isdigit():
            continue
        rows.append({"pid": int(fields[0]), "command": " ".join(fields[1:-1]),
                     "footprint_mib": float(number) * {"K": 1 / 1024, "M": 1, "G": 1024}[unit]})
    return rows


def stop_reached(start: Dict[str, int], now: Dict[str, int]) -> bool:
    """A1: any swap-out since the window started is definitive (the counter never decreases)."""
    return "swapouts" in start and "swapouts" in now and now["swapouts"] > start["swapouts"]


def main(argv: Optional[list] = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("out", type=Path)
    p.add_argument("--stop-file", type=Path, required=True)
    p.add_argument("--interval", type=float, default=10.0)
    p.add_argument("--slow-interval", type=float, default=60.0)
    p.add_argument("--container", default="knotrel-pg-test-18")
    a = p.parse_args(argv)
    if not CONTAINER.fullmatch(a.container):
        p.error(f"invalid container name {a.container!r}")
    a.out = confined(a.out, "OUT")
    a.stop_file = confined(a.stop_file, "STOP_FILE")
    a.out.mkdir(parents=True, exist_ok=True)
    start = parse_vm_stat(run(["vm_stat"]))
    last_slow = 0.0
    with open(a.out / "memory.jsonl", "a") as f:
        while True:
            t = time.time()
            vm = parse_vm_stat(run(["vm_stat"]))
            rec: Dict[str, Any] = {"t": round(t, 1), "vm": vm, "swap_used_mb": parse_swap(run(["sysctl", "vm.swapusage"])),
                                   "memory_free_percent": parse_pressure(run(["memory_pressure", "-Q"])),
                                   "processes": parse_ps(run(["ps", "-A", "-o", "pid=,rss=,comm="]))}
            if t - last_slow >= a.slow_interval:
                last_slow = t
                rec["top"] = parse_top(run(["top", "-l", "1", "-o", "mem", "-n", "12", "-stats", "pid,command,mem"]))[:12]
                rec["docker_vm_meminfo"] = parse_meminfo(run(["docker", "exec", a.container, "cat", "/proc/meminfo"]))
            if stop_reached(start, vm) and not a.stop_file.exists():
                a.stop_file.write_text(json.dumps({"utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t)),
                                                   "rule": "A1: a swap-out during the window makes it definitively "
                                                           "NONCONFORMING (A15); no further step runs",
                                                   "swapouts_start": start.get("swapouts"),
                                                   "swapouts_now": vm.get("swapouts")}) + "\n")
                rec["stop_written"] = True
            f.write(json.dumps(rec) + "\n")
            f.flush()
            time.sleep(max(0.0, a.interval - (time.time() - t)))


if __name__ == "__main__":
    sys.exit(main())
