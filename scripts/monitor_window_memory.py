#!/usr/bin/env python3
"""Light memory sampler of a qualification window, with the registered stop rule (knotrel-benchmarks#110).

The generic form of the v1.7.0 sampler (amendment A1, ``monitor_v170q_memory.py``), for every
later campaign. It runs next to a window and appends one JSON line per sample to
``OUT/memory.jsonl``:

- every ``--interval`` seconds (default 10): the ``vm_stat`` counters, ``vm.swapusage``, the
  ``memory_pressure`` free percentage, and the RSS of the watched processes (Knotrel servers,
  feeders, the load tool, the Docker virtual machine and backend, and any ``--watch NAME=ROLE``),
  from one ``ps`` call;
- every ``--slow-interval`` seconds (default 60): the footprint of the 12 largest processes
  (``top -l 1``) and, with ``--docker-container``, the guest memory as that container sees it
  (``/proc/meminfo``: total, free, available, page cache).

**Stop rule.** With ``--stop-file``, the first sample whose swap-out count exceeds the window's
starting count writes the stop file once (time and counters). A15 already makes the window
nonconforming at that point, so the runner runs no further step (``host_memory.stop_reason``,
environment ``WINDOW_STOP_FILE``) and keeps the data collected. The sampler keeps sampling until
it is stopped.

Cost: one ``vm_stat``, ``sysctl``, ``memory_pressure`` and ``ps`` call per interval, plus one
``top`` and at most one ``docker exec`` per slow interval.

Usage: monitor_window_memory.py OUT [--stop-file PATH] [--docker-container NAME] [--watch NAME=ROLE]
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any, Callable, Dict, Optional, Sequence

sys.path.insert(0, str(Path(__file__).resolve().parent))
import host_memory as hm  # noqa: E402
from cli_paths import confined  # noqa: E402

WATCHED = {"knotrel-server": "knotrel_server", "knotrel-pg-feeder": "feeder", "load": "load_tool",
           "com.apple.Virtualization.VirtualMachine": "docker_vm", "com.docker.backend": "docker_backend"}
STOP_RULE = ("a swap-out during the window makes it definitively NONCONFORMING (A15); no further step runs "
             "(docs/qualification-host.md)")


def sample(run: Callable[[Sequence[str]], str], watched: Dict[str, str], slow: bool,
           container: Optional[str]) -> Dict[str, Any]:
    rec: Dict[str, Any] = {"vm": hm.parse_vm_stat(run(["vm_stat"])),
                           "swap_used_mb": hm.parse_swap_used(run(["sysctl", "vm.swapusage"])),
                           "memory_free_percent": hm.parse_memory_free(run(["memory_pressure", "-Q"])),
                           "processes": hm.parse_rss(run(["ps", "-A", "-o", "pid=,rss=,comm="]), watched)}
    if slow:
        rec["top"] = hm.parse_top(run(["top", "-l", "1", "-o", "mem", "-n", "12", "-stats", "pid,command,mem"]))[:12]
        if container:
            rec["docker_vm_meminfo"] = hm.parse_meminfo(run(["docker", "exec", container, "cat", "/proc/meminfo"]))
    return rec


def stop_record(t: float, start: Dict[str, int], now: Dict[str, int]) -> Dict[str, Any]:
    return {"utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t)), "rule": STOP_RULE,
            "swapouts_start": start.get("swapouts"), "swapouts_now": now.get("swapouts")}


def parse_watch(values: Sequence[str]) -> Dict[str, str]:
    watched = dict(WATCHED)
    for value in values:
        name, sep, role = value.partition("=")
        if not sep or not name or not role:
            raise SystemExit(f"--watch expects NAME=ROLE, not {value!r}")
        watched[name] = role
    return watched


def main(argv: Optional[Sequence[str]] = None, run: Callable[[Sequence[str]], str] = hm.run,
         samples: Optional[int] = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("out", type=Path)
    p.add_argument("--stop-file", type=Path)
    p.add_argument("--docker-container")
    p.add_argument("--watch", action="append", default=[])
    p.add_argument("--interval", type=float, default=10.0)
    p.add_argument("--slow-interval", type=float, default=60.0)
    a = p.parse_args(argv)
    out = confined(a.out, "OUT")
    stop_file = confined(a.stop_file, "STOP_FILE") if a.stop_file else None
    watched = parse_watch(a.watch)
    out.mkdir(parents=True, exist_ok=True)
    start = hm.parse_vm_stat(run(["vm_stat"]))
    last_slow = float("-inf")
    taken = 0
    with open(out / "memory.jsonl", "a") as f:
        while samples is None or taken < samples:
            t = time.time()
            slow = t - last_slow >= a.slow_interval
            if slow:
                last_slow = t
            rec = {"t": round(t, 1), **sample(run, watched, slow, a.docker_container)}
            if stop_file and not stop_file.exists() and hm.swapped_out_since(start, rec["vm"]):
                stop_file.write_text(json.dumps(stop_record(t, start, rec["vm"])) + "\n")
                rec["stop_written"] = True
            f.write(json.dumps(rec) + "\n")
            f.flush()
            taken += 1
            if samples is None or taken < samples:
                time.sleep(max(0.0, a.interval - (time.time() - t)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
