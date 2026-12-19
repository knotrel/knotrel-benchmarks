#!/usr/bin/env python3
"""Non-formal tuning steps S0b and S1 of the external connectivity comparison (#15): calibration of the
open-loop rates and the load tool's dispatcher, and the S1 diagnostics (``results/ext-connectivity-v1.7.0/PLAN.md`` 8.1 and 13 step 4).

    xcomp_calibrate.py ramp     --camp DIR --arm ARM --dataset ID --mixes M1,M2,M3 --out DIR [--markers]
    xcomp_calibrate.py dispatch --camp DIR --arm ARM --dataset ID --rates 300,1000 --spins 0,2000 --out DIR
    xcomp_calibrate.py rtt      --camp DIR --out DIR            (decision D7: Bolt, SQL and HTTP round trips)
    xcomp_calibrate.py pg-memory --camp DIR --arm PG-CTE --dataset ID --out DIR   (memory maps under load)
    xcomp_calibrate.py lateness --camp DIR --arm ARM --dataset ID --mix M1 --rates 12,28 --reps 3 --out DIR
                                [--phases default,thread-qos,load-qos,reniced]   (S1-2 and its re-check)
    xcomp_calibrate.py pg-memory-validate --camp DIR --arm PG-CTE --dataset ID --out DIR   (S1-3)
    xcomp_calibrate.py host-memory-validate --camp DIR --arms K-CF-D,N4J-CY,PG-CTE --dataset ID
                                [--repeats 3] [--idle-s 120] --out DIR   (host-anonymous method)
    xcomp_calibrate.py flush-check --camp DIR --arm K-CF-D --dataset ID [--wait-s 120] --out DIR
                                (PLAN 5.6; prints the sudo fs_usage command for the maintainer)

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

    def __init__(self, camp: Path, arm: str, dataset: str, out: Path, dispatch_qos: str = "default"):
        self.camp, self.arm, self.dataset, self.out = camp, arm, dataset, out
        self.tools = rw.default_tools()
        self.products = rw.Products(self.tools, camp, dispatch_qos=dispatch_qos)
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
                *self.products.endpoints(self.arm), *self.products.load_options()]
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


#: Phases of ``lateness``: the load tool's setting for each step (``reniced`` lowers the stack instead).
LATENESS_PHASES = ("default", "load-qos", "thread-qos", "reniced")


def lateness(camp: Path, arm: str, dataset: str, mix: str, rates: Sequence[float], reps: int,
             phases: Sequence[str], out: Path) -> None:
    """S1-2 and its re-check (PLAN r3, A3): send lateness of open-loop steps, ``reps`` times per
    rate and phase. Phases:

    - ``default``: the load tool as in every window;
    - ``load-qos``: the load tool under ``taskpolicy -t 0 -l 0`` (process throughput and latency
      tiers; no privilege, no unsafe code);
    - ``thread-qos``: ``xcomp load --dispatch-qos user-initiated``, the dispatcher thread's QoS class
      through the ``qos-threads`` crate (maintainer decision of 2026-12-19);
    - ``reniced``: every stack process at nice +10, inherited by the backends PostgreSQL forks later.

    Within each repetition the phases other than ``reniced`` alternate (A B, A B, ...), so drift
    during the session does not favour one. A renice cannot be undone without privileges, so its
    steps run after all the others and the stack is then stopped. Each step records the stack's
    cores, the host load average and the process count. Diagnostics only, never a formal window."""
    import os
    unknown = [x for x in phases if x not in LATENESS_PHASES]
    if unknown or not phases:
        raise SystemExit(f"--phases: from {LATENESS_PHASES}")
    rows: List[Dict[str, Any]] = []
    with rw.HostLock(f"S1 lateness {arm} {dataset}", "s1-lateness"), Session(camp, arm, dataset, out) as s:
        s.step({"name": "warmup", "trace_stage": "warmup", "mode": "closed", "clients": 16, "duration_s": 15})

        def run(label: str, rep_: int) -> None:
            s.products.dispatch_qos = "user-initiated" if label == "thread-qos" else "default"
            prefix = LOAD_QOS if label == "load-qos" else ()
            for r in rates:
                rec = s.step({"name": f"{mix}-r{int(r)}-{label}-{rep_}", "trace_stage": mix, "mode": "open",
                              "rate": r, "duration_s": STEP_S}, prefix=prefix)
                rows.append({"phase": label, "rep": rep_, "rate": r, "dispatch_qos": s.products.dispatch_qos,
                             "lateness_us": rec.get("lateness_us"), "stack_cores_mean": rec.get("stack_cores_mean"),
                             "load_cores_mean": rec.get("load_cores_mean"), "holds": rec.get("holds"),
                             "reasons": rec.get("reasons"), "host_loadavg": rec.get("host_loadavg"),
                             "stack_processes": len(s.stack.pids())})
                print(json.dumps(rows[-1], default=str), flush=True)

        for rep_ in range(reps):
            for label in (x for x in phases if x != "reniced"):
                run(label, rep_)
        if "reniced" in phases:
            for pid in s.stack.pids():
                try:
                    os.setpriority(os.PRIO_PROCESS, pid, 10)
                except OSError as e:
                    rows.append({"renice_error": f"{pid}: {e}"})
            for rep_ in range(reps):
                run("reniced", rep_)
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


#: Predeclared criteria of the host-anonymous method (S1; maintainer decision of 2026-12-19:
#: repeatability, background noise and comparability with Knotrel and Neo4j before adoption).
HOST_CV_MAX = 0.10          # repeatability: stdev / mean of an arm's increases across repeats
HOST_NOISE_SHARE_MAX = 0.10  # idle noise (range) and every run's drift, as a share of the smallest arm mean
HOST_COMPARE_MAX = 0.10      # |increase - sum of footprints| / sum of footprints, arms without shared memory
#: Arms whose processes share no memory, so the sum of their footprints is an independent reference.
HOST_REFERENCE_ARMS = ("K-CF-D", "K-BFS-D", "K-CF-M", "N4J-CY", "N4J-GDS")


def judge_host_memory(runs: Sequence[Dict[str, Any]], idle: Dict[str, Any]) -> Dict[str, Any]:
    """Verdict on the host-anonymous memory method from validation runs.

    ``runs``: one dict per stack start with ``arm``, ``increase`` (median host increase during the
    loaded step, bytes), ``sum_footprints`` (median sum of the stack's ``phys_footprint``) and
    ``drift`` (idle median after the stop minus before the start). ``idle``: ``idle_baseline`` of
    the host with no stack. Three predeclared criteria, all required:

    - repeatability: for each arm, stdev/mean of its increases is at most ``HOST_CV_MAX``;
    - background noise: the idle range and every run's |drift| are at most ``HOST_NOISE_SHARE_MAX``
      of the smallest arm mean;
    - comparability: for every run of an arm in ``HOST_REFERENCE_ARMS``, the increase is within
      ``HOST_COMPARE_MAX`` of the sum of footprints (those stacks share no memory, so that sum is
      exact up to the method's noise). PostgreSQL runs are reported, not judged: they are what the
      method is for.

    O(runs)."""
    reasons: List[str] = []
    by_arm: Dict[str, List[Dict[str, Any]]] = {}
    for r in runs:
        by_arm.setdefault(r["arm"], []).append(r)
    arms: Dict[str, Any] = {}
    for arm, rs in sorted(by_arm.items()):
        inc = [r["increase"] for r in rs if r.get("increase") is not None]
        mean = statistics.mean(inc) if inc else None
        cv = statistics.stdev(inc) / mean if len(inc) >= 2 and mean else None
        rel = [abs(r["increase"] - r["sum_footprints"]) / r["sum_footprints"] for r in rs
               if r.get("increase") is not None and r.get("sum_footprints")]
        arms[arm] = {"repeats": len(rs), "increase_mean": mean, "increase_cv": cv,
                     "sum_footprints_mean": statistics.mean([r["sum_footprints"] for r in rs if r.get("sum_footprints")])
                     if any(r.get("sum_footprints") for r in rs) else None,
                     "relative_to_footprints_max": max(rel) if rel else None,
                     "reference": arm in HOST_REFERENCE_ARMS}
        if len(inc) < 2:
            reasons.append(f"{arm}: fewer than 2 repeats with a measured increase")
        elif cv is None or cv > HOST_CV_MAX:
            reasons.append(f"{arm}: repeatability CV {cv} > {HOST_CV_MAX}")
        if arm in HOST_REFERENCE_ARMS and (not rel or max(rel) > HOST_COMPARE_MAX):
            reasons.append(f"{arm}: comparability {max(rel) if rel else None} > {HOST_COMPARE_MAX}")
    means = [a["increase_mean"] for a in arms.values() if a["increase_mean"]]
    floor = HOST_NOISE_SHARE_MAX * min(means) if means else None
    noise = (idle["max"] - idle["min"]) if idle.get("max") is not None else None
    drifts = [abs(r["drift"]) for r in runs if r.get("drift") is not None]
    if floor is None or noise is None or noise > floor:
        reasons.append(f"idle noise {noise} bytes > {floor}")
    if floor is None or len(drifts) < len(runs) or (drifts and max(drifts) > floor):
        reasons.append(f"drift {max(drifts) if drifts else None} bytes > {floor} (or missing)")
    if not any(a["reference"] for a in arms.values()):
        reasons.append("no reference arm (Knotrel or Neo4j)")
    return {"verdict": "PASS" if not reasons else "FAIL", "reasons": reasons, "arms": arms,
            "idle_noise_bytes": noise, "noise_floor_bytes": floor, "drift_max_bytes": max(drifts) if drifts else None,
            "criteria": {"cv_max": HOST_CV_MAX, "noise_share_max": HOST_NOISE_SHARE_MAX,
                         "compare_max": HOST_COMPARE_MAX}}


def host_memory_validate(camp: Path, arms: Sequence[str], dataset: str, repeats: int, idle_s: float,
                         out: Path) -> Dict[str, Any]:
    """S1 validation of the host-anonymous memory method. First ``idle_s`` seconds of the host with
    no stack (background noise); then ``repeats`` rounds, each starting every arm once in a rotated
    order: idle baseline, start, warm-up (closed, 16 clients, 15 s), R16 (closed, 16 clients, 30 s),
    stop, idle baseline. Per run: the median host increase and the median sum of footprints over
    the last 20 s of R16. ``judge_host_memory`` gives the verdict."""
    out.mkdir(parents=True, exist_ok=False)
    with rw.HostLock(f"S1 host-memory validation {dataset}", "s1-host-memory"):
        idle = rw.idle_baseline(seconds=idle_s)
    runs: List[Dict[str, Any]] = []
    for k in range(repeats):
        order = list(arms[k % len(arms):]) + list(arms[:k % len(arms)])
        for arm in order:
            before = rw.idle_baseline()
            sub = out / f"r{k}-{arm}"
            with rw.HostLock(f"S1 host-memory validation {arm} {dataset}", "s1-host-memory"), \
                    Session(camp, arm, dataset, sub) as s:
                s.step({"name": "warmup", "trace_stage": "warmup", "mode": "closed", "clients": 16, "duration_s": 15})
                t0 = time.time()
                s.step({"name": "R16", "trace_stage": "R16", "mode": "closed", "clients": 16, "duration_s": 30})
                t1 = time.time()
            after = rw.idle_baseline()
            smp = [json.loads(ln) for ln in open(sub / "samples.jsonl") if ln.strip()]
            tail = [x for x in smp if t1 - 20 <= x["t"] <= t1]
            fps = [rw.stack_total(x, pg=False)[1] for x in tail]
            run = {"round": k, "arm": arm, "increase": rw.host_increase(tail, before["median"]),
                   "sum_footprints": int(statistics.median(fps)) if fps else None,
                   "upper_bound": int(statistics.median(rw.stack_total_upper(x, rw.ARMS[arm][0] in ("pg", "pgk"))
                                                        for x in tail)) if tail else None,
                   "drift": after["median"] - before["median"]
                   if None not in (after["median"], before["median"]) else None,
                   "baseline_before": before, "baseline_after": after, "r16": [t0, t1], "samples": len(tail)}
            runs.append(run)
            print(json.dumps({k2: v for k2, v in run.items() if not k2.startswith("baseline")}), flush=True)
    result = {"idle": idle, "runs": runs, "judgement": judge_host_memory(runs, idle)}
    (out / "summary.json").write_text(json.dumps(result, indent=2) + "\n")
    return result


#: Arms of the flush check (PLAN 5.6): the durable arms of G1.
FLUSH_ARMS = ("K-CF-D", "K-BFS-D", "PG-CTE", "N4J-CY")


def fs_usage_command(pids: Sequence[int], seconds: int, out: Path) -> str:
    """The command the maintainer runs with ``sudo`` (PLAN 5.6): file-system calls of the stack's
    processes for ``seconds``, wide output, into ``out``. ``sudo -v`` asks for the password first,
    so ``out`` is created only when ``fs_usage`` starts (the tool waits for that file)."""
    return (f"sudo -v && sudo fs_usage -w -f filesys -t {int(seconds)} " + " ".join(str(p) for p in sorted(pids))
            + f" > {out} 2>&1")


def flush_check(camp: Path, arm: str, dataset: str, wait_s: float, out: Path) -> None:
    """PLAN 5.6 with the maintainer: starts ``arm``, writes ``fs_usage-command.txt`` (the ``sudo``
    command with the stack's PIDs, 40 s), waits ``wait_s`` seconds or until ``fs_usage.txt``
    appears in ``out``, then runs U-B1 (single-update commits, cycle mode, one client) for 30 s
    while ``fs_usage`` records. The commit latencies are in the step's load directory; the
    maintainer's ``fs_usage.txt`` lists the stack's ``fsync`` and ``fcntl`` calls, from which the
    report counts flushes per commit and the kind of flush. This tool never runs ``sudo`` itself.
    Without ``fs_usage.txt`` after ``wait_s`` the step still runs and the record says so."""
    if arm not in FLUSH_ARMS:
        raise SystemExit(f"--arm: one of {FLUSH_ARMS}")
    with rw.HostLock(f"S1 flush check {arm} {dataset}", "s1-flush"), Session(camp, arm, dataset, out) as s:
        cmd = fs_usage_command(s.stack.pids(), 40, out / "fs_usage.txt")
        (out / "fs_usage-command.txt").write_text(cmd + "\n")
        print(f"MAINTAINER: run now, in a terminal:\n  {cmd}", flush=True)
        t_end = time.time() + wait_s
        while time.time() < t_end and not (out / "fs_usage.txt").exists():
            time.sleep(1)
        recorded = (out / "fs_usage.txt").exists()
        (out / "fs_usage-status.json").write_text(json.dumps({"fs_usage_started": recorded,
                                                              "waited_s": round(wait_s - (t_end - time.time()), 1)}) + "\n")
        time.sleep(2)
        s.step({"name": "U-B1", "trace_stage": "U-B1", "mode": "cycle", "duration_s": 30})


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
    for name in ("ramp", "dispatch", "rtt", "pg-memory", "lateness", "pg-memory-validate", "host-memory-validate",
                 "flush-check"):
        s = sub.add_parser(name)
        s.add_argument("--camp", type=Path, required=True)
        s.add_argument("--out", type=Path, required=True)
        if name == "host-memory-validate":
            s.add_argument("--arms", default="K-CF-D,N4J-CY,PG-CTE")
            s.add_argument("--dataset", required=True)
            s.add_argument("--repeats", type=int, default=3)
            s.add_argument("--idle-s", type=float, default=120.0)
        elif name != "rtt":
            s.add_argument("--arm", required=True, choices=sorted(rw.ARMS))
            s.add_argument("--dataset", required=True)
    sub.choices["ramp"].add_argument("--mixes", default="M1,M2,M3")
    sub.choices["ramp"].add_argument("--markers", action="store_true")
    sub.choices["dispatch"].add_argument("--rates", default="300,1000,3000")
    sub.choices["dispatch"].add_argument("--spins", default="0,2000,10000")
    sub.choices["flush-check"].add_argument("--wait-s", type=float, default=120.0)
    sub.choices["lateness"].add_argument("--mix", default="M1", choices=("M1", "M2", "M3", "MH"))
    sub.choices["lateness"].add_argument("--rates", required=True)
    sub.choices["lateness"].add_argument("--reps", type=int, default=3)
    sub.choices["lateness"].add_argument("--phases", default="default,load-qos",
                                         help=f"comma-separated, from {','.join(LATENESS_PHASES)}")
    a = p.parse_args(argv)
    # SIGTERM (and SIGINT, ignored in background jobs) stop the stack and release the lock cleanly.
    rw.signal.signal(rw.signal.SIGTERM, rw.signal.default_int_handler)
    rw.signal.signal(rw.signal.SIGINT, rw.signal.default_int_handler)
    camp = confined_directory(a.camp, "CAMP")
    out = confined(a.out, "OUT")
    if a.cmd == "rtt":
        rtt(camp, out)
        return 0
    if a.cmd == "host-memory-validate":
        arms = a.arms.split(",")
        if any(x not in rw.ARMS for x in arms) or not rw.NAME.fullmatch(a.dataset) or a.repeats < 2:
            raise SystemExit("--arms: known arms; --dataset: a plain name; --repeats: at least 2")
        print(json.dumps(host_memory_validate(camp, arms, a.dataset, a.repeats, a.idle_s, out)["judgement"]))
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
    if a.cmd == "flush-check":
        flush_check(camp, a.arm, a.dataset, a.wait_s, out)
        return 0
    if a.cmd == "lateness":
        lateness(camp, a.arm, a.dataset, a.mix, [float(x) for x in a.rates.split(",")], a.reps,
                 a.phases.split(","), out)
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
