"""Memory and swap readings of the qualification host, shared by the window tools.

Used by ``host_preflight.py`` (checks before a window), ``monitor_window_memory.py`` (sampling
and the stop rule during a window) and the window runners (conformity after a window). The rules
they implement are in ``docs/qualification-host.md`` (knotrel-benchmarks#110).

Every function takes command output as text, so the tests run on any system; ``run`` is the only
function that starts a process.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

#: The ``vm_stat`` counters kept, by their label.
VM_STAT_KEYS = (("Swapins", "swapins"), ("Swapouts", "swapouts"), ("Pages free", "free"),
                ("Pages active", "active"), ("Pages inactive", "inactive"), ("Pages wired down", "wired"),
                ("Pages stored in compressor", "compressed_stored"),
                ("Pages occupied by compressor", "compressor_pages"))
#: Environment variable naming a window's stop file; runners check it before each step.
STOP_FILE_ENV = "WINDOW_STOP_FILE"
#: The conformity rule after a window (A15 of the v1.0.0 plan, kept by every later campaign).
A15 = "A15: 0 swap-outs and no growth of swap used"


def run(argv: Sequence[str], timeout: float = 15) -> str:
    """Standard output of ``argv``, or ``""`` if it cannot run or times out."""
    try:
        return subprocess.run(list(argv), capture_output=True, text=True, timeout=timeout).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def parse_vm_stat(text: str) -> Dict[str, int]:
    """The kept ``vm_stat`` counters and the page size."""
    out = {}
    for label, name in VM_STAT_KEYS:
        m = re.search(rf"^{re.escape(label)}:\s+(\d+)\.", text, re.M)
        if m:
            out[name] = int(m.group(1))
    m = re.search(r"page size of (\d+) bytes", text)
    if m:
        out["page_bytes"] = int(m.group(1))
    return out


def parse_swap_used(text: str) -> Optional[float]:
    """Swap in use in MB from ``sysctl vm.swapusage``."""
    m = re.search(r"used = *([0-9.]+)M", text)
    return float(m.group(1)) if m else None


def parse_memory_free(text: str) -> Optional[int]:
    """The system-wide free percentage from ``memory_pressure -Q``."""
    m = re.search(r"free percentage: *(\d+)%", text)
    return int(m.group(1)) if m else None


def parse_load_1m(text: str) -> Optional[float]:
    """The 1-minute load average from ``sysctl -n vm.loadavg`` (``{ 1.23 2.34 3.45 }``)."""
    fields = text.replace("{", " ").replace("}", " ").split()
    try:
        return float(fields[0])
    except (IndexError, ValueError):
        return None


def parse_thermal_level(text: str) -> Optional[str]:
    """The thermal level from ``pmset -g sysload`` (``Great``, ``OK``, ``Heavy``, ...)."""
    m = re.search(r"thermal level = *(\S+)", text)
    return m.group(1) if m else None


def on_ac_power(text: str) -> bool:
    """Whether ``pmset -g batt`` reports AC power."""
    return "AC Power" in text.splitlines()[0] if text.strip() else False


def parse_top(text: str) -> List[Dict[str, Any]]:
    """Rows of ``top -stats pid,command,mem``: PID first, footprint last (``123M``, ``1.5G``, with
    an optional ``+`` or ``-``), the command in between."""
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


def parse_rss(text: str, watched: Dict[str, str]) -> Dict[str, Dict[str, Any]]:
    """RSS in MiB per role (summed over its processes) from ``ps -A -o pid=,rss=,comm=``;
    ``watched`` maps an executable's base name to its role."""
    roles: Dict[str, Dict[str, Any]] = {}
    for line in text.splitlines():
        parts = line.split(None, 2)
        if len(parts) != 3 or not parts[0].isdigit() or not parts[1].isdigit():
            continue
        role = watched.get(parts[2].rsplit("/", 1)[-1])
        if role is None:
            continue
        entry = roles.setdefault(role, {"rss_mib": 0.0, "pids": []})
        entry["rss_mib"] += int(parts[1]) / 1024.0
        entry["pids"].append(int(parts[0]))
    return roles


def parse_meminfo(text: str) -> Dict[str, float]:
    """The memory of a Linux guest from its ``/proc/meminfo``, in MiB."""
    out = {}
    for key in ("MemTotal", "MemFree", "MemAvailable", "Cached", "Buffers", "Shmem"):
        m = re.search(rf"^{key}:\s+(\d+) kB", text, re.M)
        if m:
            out[key.lower() + "_mib"] = int(m.group(1)) / 1024.0
    return out


def swapped_out_since(start: Dict[str, int], now: Dict[str, int]) -> bool:
    """The stop rule: a swap-out since the window started is definitive (the counter never
    decreases), because A15 then makes the window nonconforming whatever follows."""
    return "swapouts" in start and "swapouts" in now and now["swapouts"] > start["swapouts"]


def stop_reason(environ: Optional[Dict[str, str]] = None) -> Optional[Dict[str, Any]]:
    """The content of the window's stop file if it exists (``WINDOW_STOP_FILE``), else ``None``.
    A runner calls it before each step and runs no further step once it returns a value."""
    path = (environ if environ is not None else os.environ).get(STOP_FILE_ENV)
    if not path or not Path(path).exists():
        return None
    text = Path(path).read_text().strip()
    try:
        return json.loads(text)
    except ValueError:
        return {"text": text}


def snapshot_text(disk_path: str) -> str:
    """The host record before or after a window: time, ``vm_stat``, swap, memory pressure, power,
    thermal state, load and the disk holding the campaign."""
    parts = [run(["date", "-u", "+%Y-%m-%dT%H:%M:%SZ"]), run(["vm_stat"]), run(["sysctl", "vm.swapusage"]),
             run(["memory_pressure", "-Q"]), run(["pmset", "-g", "batt"]), run(["pmset", "-g", "therm"]),
             run(["pmset", "-g", "sysload"]), run(["uptime"]), run(["df", "-Pk", disk_path])]
    return "".join(p if p.endswith("\n") or not p else p + "\n" for p in parts)


def conformity(before: str, after: str) -> Dict[str, Any]:
    """A15 from the host records before and after a window: the swap-in and swap-out deltas, the
    growth of swap in use, and whether the window is nonconforming."""
    b, a = parse_vm_stat(before), parse_vm_stat(after)
    for key in ("swapins", "swapouts", "page_bytes"):
        if key not in b or key not in a:
            raise ValueError(f"the host records have no {key}")
    delta = {"Swapins": a["swapins"] - b["swapins"], "Swapouts": a["swapouts"] - b["swapouts"]}
    used_b, used_a = parse_swap_used(before), parse_swap_used(after)
    if used_b is None or used_a is None:
        raise ValueError("the host records have no swap usage")
    growth = round(used_a - used_b, 2)
    return {"before": {"swapins": b["swapins"], "swapouts": b["swapouts"], "swap_used_mb": used_b,
                       "memory_free_percent": parse_memory_free(before)},
            "after": {"swapins": a["swapins"], "swapouts": a["swapouts"], "swap_used_mb": used_a,
                      "memory_free_percent": parse_memory_free(after)},
            "delta": delta, "page_bytes": b["page_bytes"], "swapin_bytes": delta["Swapins"] * b["page_bytes"],
            "swap_used_growth_mb": growth, "rule": A15,
            "nonconforming": delta["Swapouts"] > 0 or growth > 0}
