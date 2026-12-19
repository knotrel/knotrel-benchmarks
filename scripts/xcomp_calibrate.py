#!/usr/bin/env python3
"""Non-formal tuning steps S0b and S1 of the external connectivity comparison (#15): calibration of the
open-loop rates and the load tool's dispatcher, and the S1 diagnostics (``results/ext-connectivity-v1.7.0/PLAN.md`` 8.1 and 13 step 4).

    xcomp_calibrate.py ramp     --camp DIR --arm ARM --dataset ID --mixes M1,M2,M3 --out DIR [--markers]
    xcomp_calibrate.py dispatch --camp DIR --arm ARM --dataset ID --rates 300,1000 --spins 0,2000 --out DIR
    xcomp_calibrate.py rtt      --camp DIR --out DIR            (decision D7: Bolt, SQL and HTTP round trips)
    xcomp_calibrate.py pg-memory --camp DIR --arm PG-CTE --dataset ID --out DIR   (memory maps under load)
    xcomp_calibrate.py lateness --camp DIR --arm ARM --dataset ID --mix M1 --rates 412 --reps 3 --out DIR
                                [--renice]      (S1-2: cause of the late sends; renice is diagnostic only)
    xcomp_calibrate.py pg-memory-validate --camp DIR --arm PG-CTE --dataset ID --out DIR   (S1-3)

Nothing here is a formal measurement. It uses the window runner's restore, start, stop and sampler
(``run_xcomp_window.py``) and takes the host lock for each stack it starts.

**ramp.** One stack start per arm and dataset. After the plan's warm-up (closed loop, 16 clients, W0,
15 s) and a closed-loop read stage (W0, 16 clients, 10 s; its throughput sets the first rates), each
mix is ramped in one-stage runs of ``xcomp load --skip-final`` (every stage is rewound, so each step
starts from the pristine state). A step at rate r **holds** when, over its 10 s:

- successful requests are at least 99 % of the offered ones, with no ``not_sent`` and no ``timeout``;
- the median latency of its last 3 seconds is at most max(3 × the median of its first 3 seconds,
  that median + 10 ms): no growing queue;
- the load tool is not CLIENT_LIMITED (cores and send lateness, the runner's rule).

The first rate halves until a step holds (down to 5/s), then grows by ×1.4 until one fails, and one
step at the geometric mean of the last hold and the first failure tightens the bracket. The
saturation estimate is the highest holding rate. A rate above 20 000/s is not tried (the trace's
open-loop stages hold 400 000 operations; 20 s at the frozen rate must fit).

**dispatch.** One stack start; the open-loop stage at each rate × ``--dispatch-spin-us`` value,
reporting send lateness and the load tool's cores.

Output: one JSON line per step in ``steps.jsonl``, each step's load directory, samples and resources,
and ``summary.json``.
"""

from __future__ import annotations

import argparse
import json
import math
import statistics
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))
import run_xcomp_window as rw  # noqa: E402
from cli_paths import confined, confined_directory  # noqa: E402

STEP_S = 10
#: Dispatcher setting of the ramps: yield for the whole interval (S0 dispatcher study: the default
#: 2 000 us is CLIENT_LIMITED at 300/s; this one keeps the send-lateness p99 at or below 25 us).
RAMP_SPIN_US = 1_000_000
MAX_RATE = 20_000.0
MIN_RATE = 5.0
GROWTH = 1.4


def merged_per_second(summary: Dict[str, Any]) -> Dict[int, List[List[int]]]:
    """Per-second latency buckets merged over every class of a stage summary."""
    out: Dict[int, List[List[int]]] = {}
    for c in summary.get("classes", {}).values():
        for sec, buckets in c.get("per_second", []):
            out.setdefault(int(sec), []).extend(buckets)
    return out


def bucket_median(buckets: Sequence[Sequence[int]]) -> Optional[float]:
    total = sum(n for _, n in buckets)
    if not total:
        return None
    seen = 0
    for v, n in sorted(buckets):
        seen += n
        if seen * 2 >= total:
            return float(v)
    return None


def assess(summary: Dict[str, Any], res: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """The hold rule of the module docstring, with its inputs."""
    outcomes: Dict[str, int] = {}
    for c in summary.get("outcomes", {}).values():
        for k, n in c.items():
            outcomes[k] = outcomes.get(k, 0) + n
    offered = summary.get("offered") or 0
    ok = outcomes.get("ok", 0)
    per = merged_per_second(summary)
    secs = sorted(per)
    first = [b for s in secs[:3] for b in per[s]]
    last = [b for s in secs[-3:] for b in per[s]]
    m_first, m_last = bucket_median(first), bucket_median(last)
    reasons = []
    if offered and ok < 0.99 * offered:
        reasons.append(f"ok {ok} < 99 % of offered {offered}")
    for k in ("not_sent", "timeout"):
        if outcomes.get(k):
            reasons.append(f"{k} {outcomes[k]}")
    if m_first is not None and m_last is not None and m_last > max(3 * m_first, m_first + 10_000):
        reasons.append(f"queue grows: median {m_first:.0f} us -> {m_last:.0f} us")
    stage_res = next(iter((res or {}).get("stages", {}).values()), {})
    if stage_res.get("client_limited"):
        reasons.append("CLIENT_LIMITED: " + "; ".join(stage_res.get("client_limited_reasons", [])))
    return {"holds": not reasons, "reasons": reasons, "offered": offered, "outcomes": outcomes,
            "median_first3_us": m_first, "median_last3_us": m_last,
            "throughput_ok_per_s": summary.get("throughput_ok_per_s"), "lateness_us": summary.get("lateness_us"),
            "load_cores_mean": stage_res.get("load_cores_mean"), "stack_cores_mean": stage_res.get("stack_cores_mean"),
            "client_limited": stage_res.get("client_limited")}


class Session:
    """One running stack and its step runs."""

    def __init__(self, camp: Path, arm: str, dataset: str, out: Path):
        self.camp, self.arm, self.dataset, self.out = camp, arm, dataset, out
        self.tools = rw.default_tools()
        self.products = rw.Products(self.tools, camp)
        self.trace = camp / "traces" / f"{dataset}.jsonl"
        self.markers = rw.trace_header(self.trace)["markers"]
        self.stack: Optional[rw.Stack] = None
        self.sampler: Optional[rw.Sampler] = None
        self.load: Dict[str, Optional[subprocess.Popen]] = {"p": None}
        self.n = 0
        self.steps = out / "steps.jsonl"

    def __enter__(self) -> "Session":
        self.out.mkdir(parents=True, exist_ok=False)
        work = self.camp / "work" / "calibrate"
        if work.exists():
            rw.shutil.rmtree(work)
        self.t_start = time.time()
        self.stack = self.products.start(self.arm, self.camp / "datasets" / self.dataset, work, self.out / "logs",
                                         self.markers)
        (self.out / "stack.json").write_text(json.dumps(self.stack.info, indent=2, default=str) + "\n")
        self.sampler = rw.Sampler(self.stack, lambda: self.load["p"].pid if self.load["p"] else None,
                                  self.out / "samples.jsonl")
        self.sampler.start()
        return self

    def __exit__(self, *exc: Any) -> None:
        if self.sampler:
            self.sampler.stop()
        if self.stack:
            if rw.ARMS[self.arm][0] in ("pg", "pgk"):
                self.vmmap("postgres")
            codes = self.stack.stop()
            heap = (rw.jvm_heap(self.camp / "work" / "calibrate" / "home" / "logs")
                    if rw.ARMS[self.arm][0] == "neo4j" else None)
            (self.out / "stop.json").write_text(json.dumps({"stop_codes": codes, "seconds": time.time() - self.t_start,
                                                            "jvm_heap": heap}, default=str) + "\n")

    def vmmap(self, role: str) -> None:
        """``vmmap -summary`` of the stack's first process with ``role`` (PostgreSQL memory method)."""
        pid = next((p for p, r in self.stack.pids().items() if r == role), None)
        if pid:
            r = subprocess.run(["vmmap", "-summary", str(pid)], capture_output=True, text=True)
            (self.out / f"vmmap-{role}-{pid}.txt").write_text(r.stdout + r.stderr)

    def step(self, stage: Dict[str, Any], spin_us: Optional[int] = None,
             prefix: Sequence[str] = ()) -> Dict[str, Any]:
        """Runs one stage with ``xcomp load --skip-final`` (behind ``prefix``, a program that execs it,
        such as ``taskpolicy``); returns its assessment."""
        if rw.free_gb(self.camp) < rw.FLOOR_DISK_GB:
            raise SystemExit(f"disk floor: under {rw.FLOOR_DISK_GB} GB free")
        self.n += 1
        d = self.out / f"step-{self.n:03d}-{stage['name']}"
        d.mkdir()
        (d / "plan.json").write_text(json.dumps({"stages": [stage]}, indent=1) + "\n")
        argv = [*prefix, str(self.tools.xcomp), "load", "--arm", self.arm, "--trace", str(self.trace), "--plan",
                str(d / "plan.json"), "--config", str(self.products.cfg), "--out", str(d / "load"), "--skip-final",
                *self.products.endpoints(self.arm)]
        if spin_us is not None:
            argv += ["--dispatch-spin-us", str(spin_us)]
        with open(d / "load.log", "wb") as log:
            self.load["p"] = subprocess.Popen(argv, stdout=log, stderr=subprocess.STDOUT)
            code = self.load["p"].wait()
        self.load["p"] = None
        rec: Dict[str, Any] = {"step": self.n, "arm": self.arm, "dataset": self.dataset, "stage": stage,
                               "spin_us": spin_us, "exit": code, "host_loadavg": list(rw.os.getloadavg())}
        sp = d / "load" / f"{stage['name']}.summary.json"
        run = d / "load" / "run.json"
        if code or not sp.exists():
            rec.update(holds=False, reasons=[f"xcomp load exited {code}"], failed=True)
        else:
            summary = json.loads(sp.read_text())
            epoch = json.loads(run.read_text())["result"]["epoch_unix_ns"]
            time.sleep(0.5)  # the sampler's next tick covers the stage end
            samples = [json.loads(ln) for ln in open(self.out / "samples.jsonl") if ln.strip()]
            lat = summary.get("lateness_us") or {}
            p99 = lat.get("p99") if isinstance(lat.get("p99"), (int, float)) else lat.get("p99_descriptive")
            res = rw.resources(samples, rw.stage_intervals(d / "load", epoch, [stage["name"]]),
                               rw.ARMS[self.arm][0] in ("pg", "pgk"), {stage["name"]: p99},
                               [stage["name"]] if stage["mode"] == "open" else [])
            (d / "resources.json").write_text(json.dumps(res, indent=2) + "\n")
            rec.update(assess(summary, res) if stage["mode"] == "open" else {
                "throughput_ok_per_s": summary.get("throughput_ok_per_s"),
                "stack_cores_mean": next(iter(res["stages"].values()), {}).get("stack_cores_mean")})
            rec["resources_stage"] = next(iter(res["stages"].values()), {})
        with open(self.steps, "a") as f:
            f.write(json.dumps(rec, default=str) + "\n")
        print(json.dumps({k: rec.get(k) for k in ("step", "arm", "dataset", "holds", "throughput_ok_per_s",
                                                  "load_cores_mean", "reasons")} | {"rate": stage.get("rate")},
                         default=str), flush=True)
        return rec


def ramp(camp: Path, arm: str, dataset: str, mixes: Sequence[str], out: Path, markers: bool) -> Dict[str, Any]:
    result: Dict[str, Any] = {"arm": arm, "dataset": dataset, "mixes": {}, "rule": "xcomp_calibrate.py docstring"}
    with rw.HostLock(f"S0 calibration {arm} {dataset}", "s0-calibration"), Session(camp, arm, dataset, out) as s:
        s.step({"name": "warmup", "trace_stage": "warmup", "mode": "closed", "clients": 16, "duration_s": 15})
        r16 = s.step({"name": "R16", "trace_stage": "R16", "mode": "closed", "clients": 16, "duration_s": STEP_S})
        t16 = r16.get("throughput_ok_per_s") or 100.0
        result["r16_throughput_ok_per_s"] = t16
        for mix in mixes:
            first = {"M1": 0.5 * t16, "M2": 0.2 * t16, "M3": 100.0}[mix]
            rate = max(MIN_RATE, min(MAX_RATE, round(first)))
            tried: Dict[float, bool] = {}

            def run(r: float) -> bool:
                st = {"name": f"{mix}-r{int(r)}", "trace_stage": mix, "mode": "open", "rate": r, "duration_s": STEP_S}
                if markers:
                    st["markers"] = True
                tried[r] = bool(s.step(st, spin_us=RAMP_SPIN_US).get("holds"))
                return tried[r]

            while not run(rate) and rate > MIN_RATE:
                rate = max(MIN_RATE, round(rate / 2))
            hold = rate if tried.get(rate) else None
            fail = None
            if hold is not None:
                r = hold
                while r < MAX_RATE:
                    r = min(MAX_RATE, round(r * GROWTH))
                    if run(r):
                        hold = r
                    else:
                        fail = r
                        break
                if fail is not None:
                    mid = round(math.sqrt(hold * fail))
                    if hold < mid < fail and run(mid):
                        hold = mid
            result["mixes"][mix] = {"saturation_rate": hold, "first_failure": fail, "capped": fail is None and hold == MAX_RATE,
                                    "steps": {str(k): v for k, v in sorted(tried.items())}}
    (out / "summary.json").write_text(json.dumps(result, indent=2) + "\n")
    return result


def dispatch(camp: Path, arm: str, dataset: str, rates: Sequence[float], spins: Sequence[int], out: Path) -> None:
    rows = []
    with rw.HostLock(f"S0 dispatcher {arm} {dataset}", "s0-dispatch"), Session(camp, arm, dataset, out) as s:
        s.step({"name": "warmup", "trace_stage": "warmup", "mode": "closed", "clients": 16, "duration_s": 15})
        for r in rates:
            for sp in spins:
                rec = s.step({"name": f"M1-r{int(r)}-s{sp}", "trace_stage": "M1", "mode": "open", "rate": r,
                              "duration_s": STEP_S}, spin_us=sp)
                rows.append({"rate": r, "spin_us": sp, "lateness_us": rec.get("lateness_us"),
                             "load_cores_mean": rec.get("load_cores_mean"), "holds": rec.get("holds")})
    (out / "summary.json").write_text(json.dumps(rows, indent=2) + "\n")


def lateness(camp: Path, arm: str, dataset: str, mix: str, rates: Sequence[float], reps: int, renice: bool,
             out: Path) -> None:
    """S1-2 (PLAN r3, A3): send lateness of open-loop steps, ``reps`` times per rate, in three phases:

    1. ``default``: the load tool as in every window;
    2. ``load-qos``: the load tool under ``taskpolicy -t 0 -l 0`` (highest throughput and latency
       tiers, a macOS QoS setting that needs no privilege and no unsafe code);
    3. with ``renice``, ``reniced``: every stack process at nice +10, inherited by the backends
       PostgreSQL forks later.

    If the lateness disappears in phase 2 or 3, the dispatcher thread was losing the CPU to the
    stack's processes, and a QoS setting for the load tool is a candidate fix for the maintainer.
    Both are diagnostics, never used in a formal window. A renice cannot be undone without
    privileges, so its steps run last and the stack is then stopped. Each step records the stack's
    cores, the host load average and the process count."""
    import os
    rows = []
    with rw.HostLock(f"S1 lateness {arm} {dataset}", "s1-lateness"), Session(camp, arm, dataset, out) as s:
        s.step({"name": "warmup", "trace_stage": "warmup", "mode": "closed", "clients": 16, "duration_s": 15})
        phases = [("default", False, ()), ("load-qos", False, LOAD_QOS)] + \
            ([("reniced", True, ())] if renice else [])
        for label, nice, prefix in phases:
            if nice:
                for pid in s.stack.pids():
                    try:
                        os.setpriority(os.PRIO_PROCESS, pid, 10)
                    except OSError as e:
                        rows.append({"renice_error": f"{pid}: {e}"})
            for rep_ in range(reps):
                for r in rates:
                    rec = s.step({"name": f"{mix}-r{int(r)}-{label}-{rep_}", "trace_stage": mix, "mode": "open",
                                  "rate": r, "duration_s": STEP_S}, prefix=prefix)
                    rows.append({"phase": label, "rep": rep_, "rate": r, "lateness_us": rec.get("lateness_us"),
                                 "stack_cores_mean": rec.get("stack_cores_mean"),
                                 "load_cores_mean": rec.get("load_cores_mean"), "holds": rec.get("holds"),
                                 "reasons": rec.get("reasons"), "host_loadavg": rec.get("host_loadavg"),
                                 "stack_processes": len(s.stack.pids())})
                    print(json.dumps(rows[-1], default=str), flush=True)
    (out / "summary.json").write_text(json.dumps(rows, indent=2, default=str) + "\n")


#: Highest throughput and latency QoS tiers for the load tool (S1-2 diagnostic, ``taskpolicy(8)``).
LOAD_QOS = ("/usr/sbin/taskpolicy", "-t", "0", "-l", "0")
VM_STAT_PAGE = __import__("re").compile(r"page size of (\d+)")


def anonymous_bytes(vm_stat_text: str) -> Optional[int]:
    """Host anonymous memory from ``vm_stat`` text: ``Anonymous pages`` plus ``Pages occupied by
    compressor``, in bytes (an independent, host-level view of process memory, file cache excluded)."""
    import re
    m = VM_STAT_PAGE.search(vm_stat_text)
    page = int(m.group(1)) if m else 16384
    vals = {}
    for key in ("Anonymous pages", "Pages occupied by compressor"):
        mm = re.search(re.escape(key) + r":\s+(\d+)", vm_stat_text)
        if not mm:
            return None
        vals[key] = int(mm.group(1))
    return sum(vals.values()) * page


def pg_memory_validate(camp: Path, arm: str, dataset: str, out: Path) -> None:
    """S1-3 (PLAN 9.2, r3, A4): validation of the PostgreSQL memory method. Before the stack starts
    and at three moments of a closed-loop R16 step, it records the host's anonymous memory
    (``vm_stat``), the sampler's total (segment once), the upper bound, and ``vmmap -summary`` of
    every PostgreSQL process. The method passes if its total is within 10 % of the increase of the
    host's anonymous memory over the idle baseline (a quiet host is required; the residual is other
    processes) and every process's segment resident part is at most its footprint."""
    import threading
    base = anonymous_bytes(subprocess.run(["vm_stat"], capture_output=True, text=True).stdout)
    snaps: List[Dict[str, Any]] = []
    with rw.HostLock(f"S1 PostgreSQL memory validation {arm} {dataset}", "s1-pg-memory"), \
            Session(camp, arm, dataset, out) as s:
        s.step({"name": "warmup", "trace_stage": "warmup", "mode": "closed", "clients": 16, "duration_s": 15})

        def snap(k: int) -> None:
            time.sleep(3)
            smp = s.sampler.sample()
            total, fp, _ = rw.stack_total(smp, pg=True)
            anon = anonymous_bytes(subprocess.run(["vm_stat"], capture_output=True, text=True).stdout)
            procs = {}
            for pid, p in smp["procs"].items():
                if p["role"] == "load":
                    continue
                r = subprocess.run(["vmmap", "-summary", pid], capture_output=True, text=True)
                (out / f"vmmap-{k}-{pid}.txt").write_text(r.stdout + r.stderr)
                procs[pid] = {"footprint": p["footprint"], "shared_resident": p.get("shared_resident")}
            snaps.append({"moment": k, "method_total": total, "upper_bound": rw.stack_total_upper(smp, True),
                          "sum_footprints": fp, "host_anonymous_increase": None if None in (anon, base) else anon - base,
                          "segment_found": s.stack.pg_segment_address is not None,
                          "shared_le_footprint": all((v["shared_resident"] or 0) <= v["footprint"]
                                                     for v in procs.values()),
                          "processes": procs})

        def snaps_during() -> None:
            for k in range(3):
                snap(k)

        t = threading.Thread(target=snaps_during)
        t.start()
        s.step({"name": "R16", "trace_stage": "R16", "mode": "closed", "clients": 16, "duration_s": 15})
        t.join()
    verdicts = []
    for sn in snaps:
        inc = sn["host_anonymous_increase"]
        rel = None if not inc else abs(sn["method_total"] - inc) / inc
        verdicts.append({"moment": sn["moment"], "relative_difference": rel,
                         "passes": bool(rel is not None and rel <= 0.10 and sn["shared_le_footprint"]
                                        and sn["segment_found"])})
    (out / "summary.json").write_text(json.dumps({"baseline_anonymous_bytes": base, "snapshots": snaps,
                                                  "verdicts": verdicts,
                                                  "passes": bool(verdicts) and all(v["passes"] for v in verdicts)},
                                                 indent=2) + "\n")


def pg_memory(camp: Path, arm: str, dataset: str, out: Path) -> None:
    """PostgreSQL memory method (TOOLING.md, S0): during a closed-loop R16 step, ``vmmap -summary`` of
    the postmaster and of the two backends with the largest RSS, to see whether a backend's
    ``phys_footprint`` includes the shared-buffer pages it touched (then a sum of footprints counts
    those pages once per backend)."""
    import threading
    with rw.HostLock(f"S0 PostgreSQL memory {arm} {dataset}", "s0-pg-memory"), Session(camp, arm, dataset, out) as s:
        s.step({"name": "warmup", "trace_stage": "warmup", "mode": "closed", "clients": 16, "duration_s": 15})

        def snap() -> None:
            time.sleep(6)
            pids = s.stack.pids()
            rus = {p: rw.Rusage().read(p) for p in pids}
            top = sorted((p for p in pids if rus.get(p)), key=lambda p: -rus[p]["rss"])[:3]
            for p in top:
                r = subprocess.run(["vmmap", "-summary", str(p)], capture_output=True, text=True)
                (out / f"vmmap-during-R16-{p}.txt").write_text(json.dumps(rus[p]) + "\n" + r.stdout + r.stderr)

        t = threading.Thread(target=snap)
        t.start()
        s.step({"name": "R16", "trace_stage": "R16", "mode": "closed", "clients": 16, "duration_s": STEP_S})
        t.join()


def rtt(camp: Path, out: Path) -> None:
    """D7: round trips of each adapter, and of Neo4j's official Java driver, on the smallest dataset."""
    tools = rw.default_tools()
    out.mkdir(parents=True, exist_ok=False)
    rows = []
    java = tools.java_home / "bin" / "java"
    src = SCRIPTS / "xcomp_d7" / "D7Rtt.java"
    cases = [("N4J-CY", "neo4j"), ("PG-CTE", "pg"), ("K-CF-D", "knotrel")]
    for arm, system in cases:
        with rw.HostLock(f"S0 D7 round trips {arm}", "s0-d7"), Session(camp, arm, "sparse-d4-10000", out / arm) as s:
            addr = {"neo4j": f"127.0.0.1:{rw.NEO4J_BOLT}", "pg": f"host=127.0.0.1 port={rw.PG_PORT} user=postgres dbname=xcomp",
                    "knotrel": f"127.0.0.1:{rw.KNOTREL_PORT}"}[system]
            # Alternate the clients three times each, so drift does not favour one.
            for rep in range(3):
                r = subprocess.run([str(tools.xcomp), "rtt", "--system", system, "--addr", addr],
                                   capture_output=True, text=True)
                rows.append({"rep": rep, **(json.loads(r.stdout) if r.returncode == 0 else {"system": system, "error": r.stderr[-400:]})})
                if system == "neo4j":
                    j = subprocess.run([str(java), "-cp", str(tools.neo4j_dist / "lib") + "/*", str(src),
                                        f"bolt://127.0.0.1:{rw.NEO4J_BOLT}", "20000", "2000"],
                                       capture_output=True, text=True, env={**rw.clean_env(), "JAVA_HOME": str(tools.java_home)})
                    rows.append({"rep": rep, **(json.loads(j.stdout.strip().splitlines()[-1]) if j.returncode == 0
                                                else {"system": "neo4j", "client": "java-driver", "error": j.stderr[-800:]})})
                print(json.dumps(rows[-1]), flush=True)
    med = {c: statistics.median(r["median_us"] for r in rows if r.get("client") == c and r.get("system") == "neo4j"
                                and "median_us" in r) for c in ("xcomp", "java-driver")
           if any(r.get("client") == c and "median_us" in r for r in rows)}
    verdict = None
    if len(med) == 2:
        ratio = med["xcomp"] / med["java-driver"]
        verdict = {"xcomp_median_us": med["xcomp"], "java_median_us": med["java-driver"], "ratio": ratio,
                   "gate": "the load tool's client stays" if ratio <= 1.2 else "move to the official driver (D7)"}
    (out / "summary.json").write_text(json.dumps({"rows": rows, "d7": verdict}, indent=2) + "\n")


def main(argv: Optional[Sequence[str]] = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("ramp", "dispatch", "rtt", "pg-memory", "lateness", "pg-memory-validate"):
        s = sub.add_parser(name)
        s.add_argument("--camp", type=Path, required=True)
        s.add_argument("--out", type=Path, required=True)
        if name != "rtt":
            s.add_argument("--arm", required=True, choices=sorted(rw.ARMS))
            s.add_argument("--dataset", required=True)
    sub.choices["ramp"].add_argument("--mixes", default="M1,M2,M3")
    sub.choices["ramp"].add_argument("--markers", action="store_true")
    sub.choices["dispatch"].add_argument("--rates", default="300,1000,3000")
    sub.choices["dispatch"].add_argument("--spins", default="0,2000,10000")
    sub.choices["lateness"].add_argument("--mix", default="M1", choices=("M1", "M2", "M3", "MH"))
    sub.choices["lateness"].add_argument("--rates", required=True)
    sub.choices["lateness"].add_argument("--reps", type=int, default=3)
    sub.choices["lateness"].add_argument("--renice", action="store_true")
    a = p.parse_args(argv)
    # SIGTERM (and SIGINT, ignored in background jobs) stop the stack and release the lock cleanly.
    rw.signal.signal(rw.signal.SIGTERM, rw.signal.default_int_handler)
    rw.signal.signal(rw.signal.SIGINT, rw.signal.default_int_handler)
    camp = confined_directory(a.camp, "CAMP")
    out = confined(a.out, "OUT")
    if a.cmd == "rtt":
        rtt(camp, out)
        return 0
    if not rw.NAME.fullmatch(a.dataset):
        raise SystemExit("--dataset: not a plain name")
    if a.cmd == "pg-memory":
        pg_memory(camp, a.arm, a.dataset, out)
        return 0
    if a.cmd == "pg-memory-validate":
        if rw.ARMS[a.arm][0] not in ("pg", "pgk"):
            raise SystemExit("--arm: a PostgreSQL arm")
        pg_memory_validate(camp, a.arm, a.dataset, out)
        return 0
    if a.cmd == "lateness":
        lateness(camp, a.arm, a.dataset, a.mix, [float(x) for x in a.rates.split(",")], a.reps, a.renice, out)
        return 0
    if a.cmd == "ramp":
        mixes = a.mixes.split(",")
        if any(m not in ("M1", "M2", "M3") for m in mixes):
            raise SystemExit("--mixes: M1, M2 or M3")
        print(json.dumps(ramp(camp, a.arm, a.dataset, mixes, out, a.markers)["mixes"], default=str))
    else:
        dispatch(camp, a.arm, a.dataset, [float(x) for x in a.rates.split(",")], [int(x) for x in a.spins.split(",")], out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
