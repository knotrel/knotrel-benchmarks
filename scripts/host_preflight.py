#!/usr/bin/env python3
"""Shared host preflight of a qualification window (knotrel-benchmarks#110).

One script for every window runner, instead of a copy of the checks in each campaign's window
script. The rules and their reasons are in ``docs/qualification-host.md``. Checks, in order:

1. **Immediate** (all evaluated, then the preflight fails if any failed):
   - AC power;
   - free space on the disk holding the campaign (``--min-disk-gb``, default 25);
   - no build, benchmark, server or feeder process (``--process-pattern``);
   - Docker Desktop not running (its virtual machine keeps the memory it grows into, so each
     window starts a fresh one), unless ``--allow-docker``;
   - swap in use at most ``--max-swap-mb`` (default 0: macOS moves swap left from before the
     window during it, and A15 counts those moves as swap-outs; in practice, reboot first).
2. **Waits** (each bounded; the preflight fails when the bound is reached):
   - 1-minute load average below ``--max-load`` (default 3), at most ``--wait-load-s`` (1200);
   - thermal level Great or OK, at most ``--wait-thermal-s`` (900);
   - system-wide free memory of at least ``--min-memory-free`` percent (default 50), at most
     ``--wait-memory-s`` (900).
3. **Reported, never failing:** the applications holding the most memory (footprint above
   ``--heavy-mib``, default 300) as a checklist of what to close, the space the Docker Desktop
   disk image takes on the host disk, and the memory configured for Docker Desktop's virtual
   machine (``MemoryMiB`` in its settings; absent means Docker's default, 8 GB on this host). The
   rules keep that default (``docs/qualification-host.md``, "Docker Desktop memory"); the
   reading records which value a window ran with.

Writes ``OUT/preflight.json`` (every check, its value and how long it waited), ``OUT/preflight-ps.txt``
and, on failure, ``OUT/PREFLIGHT-FAILED.txt``. Exit 0 when the host is ready, 3 when it is not.
``--checklist-only`` prints the readings and the checklist without waiting or failing, to prepare
the host before a session. Usage::

    host_preflight.py OUT --disk-path CAMP [options]
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence

sys.path.insert(0, str(Path(__file__).resolve().parent))
import host_memory as hm  # noqa: E402
from cli_paths import confined  # noqa: E402

#: Processes that must not run during a window: builds, other benchmark runners and collectors,
#: Knotrel servers and feeders.
PROCESS_PATTERN = (r"(^|/)(cargo|rustc|cargo-clippy|clippy-driver)( |$)|docker( |-)build|buildkitd|run_cf5\.py|"
                   r"run_p0_aa\.py|run_v1[0-9]+q_|run_q\.sh|run_window_|contention-probe|cluster-probe|"
                   r"knotrel-server|knotrel-benchmarks |cf5-core|release-cells|knotrel-pg-feeder")
#: Processes of a running Docker Desktop and its virtual machine.
DOCKER_PATTERN = (r"com\.docker\.backend|com\.docker\.virtualization|com\.docker\.krun|(^|/)vfkit( |$)|"
                  r"(^|/)krunkit( |$)|Docker Desktop\.app/Contents/MacOS/Docker Desktop")
#: Where Docker Desktop keeps its disk image on macOS.
DOCKER_RAW = Path.home() / "Library/Containers/com.docker.docker/Data/vms/0/data/Docker.raw"
#: Docker Desktop's settings on macOS (Docker Desktop 4.x); ``MemoryMiB`` bounds its virtual machine.
DOCKER_SETTINGS = Path.home() / "Library/Group Containers/group.com.docker/settings-store.json"
#: Footprints of these processes are the system's own and are not offered for closing.
SYSTEM_PROCESSES = ("kernel_task", "WindowServer", "launchd", "mds_stores", "mds", "top")


@dataclass
class Check:
    name: str
    ok: bool
    value: Any
    detail: str = ""
    waited_s: Optional[int] = None


@dataclass
class Preflight:
    """The checks, with the commands, the clock and the sleep injectable for the tests."""

    args: argparse.Namespace
    run: Callable[[Sequence[str]], str] = hm.run
    clock: Callable[[], float] = time.time
    sleep: Callable[[float], None] = time.sleep
    disk_image_bytes: Callable[[], Optional[int]] = field(default=lambda: allocated_bytes(DOCKER_RAW))
    docker_settings: Callable[[], Optional[str]] = field(default=lambda: read_text(DOCKER_SETTINGS))
    checks: List[Check] = field(default_factory=list)
    ps_text: str = ""

    def immediate(self) -> None:
        a = self.args
        batt = self.run(["pmset", "-g", "batt"])
        self.checks.append(Check("ac_power", hm.on_ac_power(batt), batt.splitlines()[0] if batt.strip() else None))
        free_gb = free_disk_gb(self.run(["df", "-Pk", a.disk_path]))
        self.checks.append(Check("disk_free_gb", free_gb is not None and free_gb >= a.min_disk_gb, free_gb,
                                 f"at least {a.min_disk_gb} GB"))
        self.ps_text = self.run(["ps", "-axo", "pid,ppid,etime,command"])
        busy = matching(self.ps_text, a.process_pattern, exclude=os.getpid())
        self.checks.append(Check("other_processes", not busy, busy, "no build, benchmark, server or feeder process"))
        docker = matching(self.ps_text, DOCKER_PATTERN, exclude=os.getpid())
        self.checks.append(Check("docker_stopped", a.allow_docker or not docker, docker,
                                 "Docker Desktop allowed" if a.allow_docker else
                                 "each window starts a fresh Docker virtual machine; quit Docker Desktop"))
        swap = hm.parse_swap_used(self.run(["sysctl", "vm.swapusage"]))
        self.checks.append(Check("swap_used_mb", swap is not None and swap <= a.max_swap_mb, swap,
                                 f"at most {a.max_swap_mb} MB; reboot the host to clear swap"))

    def wait(self, name: str, read: Callable[[], Any], good: Callable[[Any], bool], limit_s: int, detail: str) -> None:
        start = self.clock()
        while True:
            value = read()
            waited = int(self.clock() - start)
            if value is not None and good(value):
                self.checks.append(Check(name, True, value, detail, waited))
                return
            if waited >= limit_s:
                self.checks.append(Check(name, False, value, f"{detail}; still not met after {limit_s} s", waited))
                return
            self.sleep(self.args.poll_s)

    def waits(self) -> None:
        """The bounded waits, in order; after one fails, the others are not waited for."""
        a = self.args
        steps = (("load_1m", lambda: hm.parse_load_1m(self.run(["sysctl", "-n", "vm.loadavg"])),
                  lambda v: v < a.max_load, a.wait_load_s, f"below {a.max_load}"),
                 ("thermal_level", lambda: hm.parse_thermal_level(self.run(["pmset", "-g", "sysload"])),
                  lambda v: v in ("Great", "OK"), a.wait_thermal_s, "Great or OK"),
                 ("memory_free_percent", lambda: hm.parse_memory_free(self.run(["memory_pressure", "-Q"])),
                  lambda v: v >= a.min_memory_free, a.wait_memory_s, f"at least {a.min_memory_free} %"))
        for step in steps:
            self.wait(*step)
            if not self.checks[-1].ok:
                return

    def reported(self) -> Dict[str, Any]:
        top = hm.parse_top(self.run(["top", "-l", "1", "-o", "mem", "-n", "25", "-stats", "pid,command,mem"]))
        heavy = [r for r in top if r["footprint_mib"] >= self.args.heavy_mib and r["command"] not in SYSTEM_PROCESSES]
        image = self.disk_image_bytes()
        return {"heavy_applications": heavy,
                "docker_disk_image_gb": round(image / 1e9, 1) if image is not None else None,
                "docker_memory": docker_memory(self.docker_settings())}

    def failed(self) -> List[Check]:
        return [c for c in self.checks if not c.ok]


def allocated_bytes(path: Path) -> Optional[int]:
    """Bytes a (sparse) file takes on disk, or ``None`` if it does not exist."""
    try:
        return path.stat().st_blocks * 512
    except OSError:
        return None


def read_text(path: Path) -> Optional[str]:
    """The file's text, or ``None`` if it cannot be read."""
    try:
        return path.read_text()
    except OSError:
        return None


def docker_memory(settings_text: Optional[str]) -> str:
    """The memory configured for Docker Desktop's virtual machine, from its settings file:
    ``"<n> MiB"`` when ``MemoryMiB`` is set, ``"default"`` when it is absent, ``"unknown"`` when
    the file is missing or unreadable."""
    if settings_text is None:
        return "unknown"
    try:
        settings = json.loads(settings_text)
    except ValueError:
        return "unknown"
    if not isinstance(settings, dict):
        return "unknown"
    value = settings.get("MemoryMiB")
    return "default" if value is None else f"{value} MiB"


def free_disk_gb(df_text: str) -> Optional[float]:
    """Free GB (GiB) of the file system in ``df -Pk`` output."""
    lines = [line for line in df_text.splitlines() if line.strip()]
    if len(lines) < 2:
        return None
    fields = lines[1].split()
    if len(fields) < 4 or not fields[3].isdigit():
        return None
    return round(int(fields[3]) / 1024 / 1024, 1)


def matching(ps_text: str, pattern: str, exclude: Optional[int] = None) -> List[str]:
    """Lines of ``ps -axo pid,ppid,etime,command`` whose command matches ``pattern``, without the
    excluded PID (the preflight itself) and the commands that only search for the pattern."""
    regex = re.compile(pattern)
    out = []
    for line in ps_text.splitlines()[1:]:
        fields = line.split(None, 3)
        if len(fields) < 4:
            continue
        if exclude is not None and fields[0] == str(exclude):
            continue
        command = fields[3]
        if command.startswith(("grep ", "pgrep ")) or "host_preflight.py" in command:
            continue
        if regex.search(command):
            out.append(line.strip())
    return out


def report_lines(checks: List[Check], reported: Dict[str, Any]) -> List[str]:
    lines = []
    for c in checks:
        waited = f", waited {c.waited_s} s" if c.waited_s else ""
        value = c.value if not isinstance(c.value, list) else f"{len(c.value)} found"
        lines.append(f"[{'ok' if c.ok else 'FAIL'}] {c.name}: {value} ({c.detail}{waited})")
    heavy = reported["heavy_applications"]
    lines.append("Applications to close before the window (footprint):" if heavy else
                 "No application above the footprint threshold.")
    lines.extend(f"  - {r['command']} (pid {r['pid']}): {r['footprint_mib']:.0f} MiB" for r in heavy)
    if reported["docker_disk_image_gb"] is not None:
        lines.append(f"Docker Desktop disk image on the host disk: {reported['docker_disk_image_gb']} GB")
    lines.append(f"Docker Desktop virtual machine memory setting: {reported['docker_memory']}")
    return lines


def parse_args(argv: Optional[Sequence[str]]) -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("out", type=Path)
    p.add_argument("--disk-path", required=True)
    p.add_argument("--min-disk-gb", type=float, default=25)
    p.add_argument("--process-pattern", default=PROCESS_PATTERN)
    p.add_argument("--allow-docker", action="store_true")
    p.add_argument("--max-swap-mb", type=float, default=0)
    p.add_argument("--max-load", type=float, default=3)
    p.add_argument("--min-memory-free", type=int, default=50)
    p.add_argument("--wait-load-s", type=int, default=1200)
    p.add_argument("--wait-thermal-s", type=int, default=900)
    p.add_argument("--wait-memory-s", type=int, default=900)
    p.add_argument("--poll-s", type=float, default=15)
    p.add_argument("--heavy-mib", type=float, default=300)
    p.add_argument("--checklist-only", action="store_true")
    return p.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None, preflight: Optional[Preflight] = None) -> int:
    a = parse_args(argv)
    a.out = confined(a.out, "OUT")
    a.out.mkdir(parents=True, exist_ok=True)
    pf = preflight or Preflight(a)
    pf.args = a
    pf.immediate()
    if not a.checklist_only and not pf.failed():
        pf.waits()
    reported = pf.reported()
    (a.out / "preflight-ps.txt").write_text(pf.ps_text)
    ready = not pf.failed()
    record = {"ready": ready or a.checklist_only, "checklist_only": a.checklist_only,
              "checks": [c.__dict__ for c in pf.checks], **reported,
              "rules": "docs/qualification-host.md (knotrel-benchmarks#110)"}
    (a.out / "preflight.json").write_text(json.dumps(record, indent=1) + "\n")
    print("\n".join(report_lines(pf.checks, reported)))
    if a.checklist_only or ready:
        return 0
    reasons = "; ".join(f"{c.name}: {c.detail}" for c in pf.failed())
    (a.out / "PREFLIGHT-FAILED.txt").write_text(reasons + "\n")
    print(f"preflight failed: {reasons}", file=sys.stderr)
    return 3


if __name__ == "__main__":
    sys.exit(main())
