#!/usr/bin/env python3
"""Durable, backup, snapshot and capacity blocks of the v1.5.0 qualification (knotrel#189).

    run_v150q_storage.py --server-bin CAND --ref-server-bin REF --out DIR
        [--blocks D-reg,D3-gate,D-reclaim,B-gate,P1-gate,C3] [--engines compact-bfs]
        [--etcd ENDPOINTS,CA,CERT,KEY [--etcd-wipe]] [--c3-skip-empty-over-limit]
        [--deadline-epoch T] [--smoke]

Plan: ``results/v1.5.0-qualification/PLAN.md`` sections 4.2, 4.3, 4.4, 4.5 (C3), 5 and 6.
Built from the frozen v1.4.0 runner ``run_v140q_storage.py``, imported, never copied or
changed: its ``Model`` and union-find oracle, ``Server``, writer client processes, the A5
``503 busy`` retry rule (v1.4.0 PLAN section 14), ``gate``, ``build_default``/``build_graph``,
and its D3 and P1 block functions run unchanged. ``--smoke`` (small graphs, short windows,
one pair) is preparatory, marked in every record and never analysed.

``--server-bin`` is the candidate (arm ``cand``); ``--ref-server-bin`` is v1.4.0 (arm
``ref``), needed by D-reg, D3-gate, D-reclaim and the C3 reference step.

Blocks (records in ``raw.jsonl``, one per observation, field ``block``):

* ``D-reg`` (deciding, paired): durable default graph (``KNOTREL_MODE=durable``), sparse
  topology seed 5 000 001, 100 000 nodes; 16 writer processes on ``/v1/batch``, batches of
  64, 3 s warmup + 15 s window, default ``KNOTREL_WAL_CHECKPOINT_BYTES``. 2 warmup + 12
  pairs; a pair is one observation per arm, each in a fresh process and data directory,
  in the order of ``dreg_schedule`` (seed ``DREG_SCHEDULE_SEED``): the 12 measured pairs
  are 6 candidate-first and 6 reference-first in a seeded shuffle, the 2 warmup pairs one
  of each. Both arms of a pair use the same writer seeds. Fields: ``pair``, ``warmup``,
  ``arm``, ``position``, ``batches_per_s``, ``ack_p99_ns`` (A5 end to end), ``window``,
  ``log_bytes``, ``log_bytes_per_batch``, ``segments``, ``checkpoints_published``,
  ``gate`` (counts, commit position and 2 000 seeded ``connected`` pairs plus separation
  pairs against a union-find over every acknowledged batch), ``a5``.
* ``D3-gate``: v1.4.0 D3 (``block_d3``), compact-bfs, 2 tails x 3 observations, both arms
  (arm order seeded). Added fields: ``segments_before_recovery`` and
  ``segments_after_recovery`` (WAL segment files after the kill and after the first
  ``/ready``), ``segments_removed_at_recovery`` and the server's own
  ``log_removed_segments`` (``reclaim_after_recovery``, candidate only). Gates as v1.4.0.
* ``D-reclaim`` (descriptive, both arms): ``KNOTREL_WAL_CHECKPOINT_BYTES=1048576``, 16
  writers, batch 64, 60 s; WAL segments (``graphs/default/wal/segment-*.knrw``) and the
  checkpoint directory (``graphs/default/snapshots``) sampled every 10 ms, the data
  directory every 1 s. Fields: ``segment_events`` ([t_ns, add|remove, name, bytes]),
  ``checkpoint_changes`` ([t_ns, names]), ``dir_samples``, ``write_samples``. Then on the
  candidate only (config ``backup-hold``): a created durable graph with the same setting
  and ``KNOTREL_BACKUP_DIR``, a backup (``POST /v1/graphs/{id}/backups``) in the middle
  of a 16-writer window; ``t_request_ns``, ``t_done_ns`` and the same event lists. The
  candidate's segment size is checkpoint_bytes / 4 clamped to [256 KiB, 64 MiB]
  (``durable.rs::log_options``); v1.4.0 always uses 64 MiB.
* ``B-gate`` (candidate): v1.4.0 B1/B2 at 100 000 nodes: 3 backups of a created durable
  graph, each requested in the middle of a 14 s window of 4 writers, then 3 restores into
  new graphs, each gated against the acknowledged state at the backup's end position.
  Then one in-place ``POST /v1/graphs/{id}/replace`` of an ``external/snapshot`` graph
  (knotrel #301): import, barrier, snapshot, backup, a replacement import that changes
  the graph, then the replace; gates: the new generation, ``state_version`` 0, the
  snapshot's source position, no ``ready`` before the feeder's barrier, then counts and
  oracle answers equal to the backed-up graph.
* ``P1-gate`` (candidate): v1.4.0 P1 (``block_p1``), compact-bfs, 3 observations.
* ``C3`` (descriptive, plan 4.5): one fresh server per step, cluster mode off, on the
  candidate: empty created graphs (``source_managed``, catalogued, the v1.4.0 P2X class)
  N = 1 000, 4 000, 10 000, and created ``standalone`` graphs of 10 000 nodes N = 128,
  512, 2 048 (a step is skipped when the previous step's RSS slope predicts more than
  8 GiB); v1.4.0 at 1 000 empty graphs; one confirmation step at 1 000 empty graphs in
  cluster mode (one node on the etcd given by ``--etcd``). Per step: steady RSS and RSS
  per graph, a 16-client probe for 10 s over random resident graphs (empty graphs:
  ``connected`` x 8 batches, which answer ``uninitialized`` per item; standalone: 95 %
  reads of 8 ``connected``, 5 % writes of 8 toggles) against the same probe on 1 graph
  measured first in the same step, errors, ``vm.swapusage`` and ``vm_stat``
  pageins/swapins/swapouts before and after, catalog size, and for the persisted (empty)
  class the restart: spawn to ``/health`` and ``/ready``, the graphs listed again, and in
  cluster mode the time until owner-only reads of 20 sampled graphs answer 200.
  Cluster mode accepts empty ``source_managed`` graphs (persistence ``snapshot``); its
  concurrent creations race on the etcd catalog and the losers answer 503
  ``graph_owner_unavailable``, so creation (setup) retries a 503 and counts it
  (``creation_retries``); ``--etcd-wipe`` deletes every etcd key before that step (plan
  4.5 setup), and the step deletes its graphs at the end.
  Standalone graphs are removed at a restart, so no restart is measured for them. The
  five safety conditions are evaluated per step (``safety``); graph creation is setup.

Every block and every observation refuses to start below 10 GB free disk (exit 4); data
directories are removed after each observation (server logs of failed observations are
kept). Exit 0 complete (or incomplete at ``--deadline-epoch``), 3 gate, 1 infrastructure,
4 host. Outputs in ``DIR`` (must not exist): ``record.json``, ``raw.jsonl``,
``status.json``.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import multiprocessing as mp
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from collections import Counter
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cli_paths import confined, confined_executable  # noqa: E402
import run_v130q_snapshot as n1  # noqa: E402
import run_v140q_storage as v14  # noqa: E402
from run_v140q_storage import (  # noqa: E402
    A5_CODES, GateFailure, HostFailure, InfrastructureFailure, Model, Server,
    apply_writer_ops, build_default, build_graph, check_batch, client_errors, create_graph,
    dir_bytes, durable_env, encode, free_gb, gate, list_graphs, percentiles, run_clients,
    steady_rss, timed_with_samples, window, writer_specs)


class SeededRng(n1.SplitMix64):
    """A deterministic generator for schedules and loads (SplitMix64, as the probes use):
    the same seed gives the same sequence. It never serves a security purpose."""

    def randrange(self, bound: int) -> int:
        return self.below(bound)

    def random(self) -> float:
        return (self.next_u64() >> 11) / float(1 << 53)

    def uniform(self, low: float, high: float) -> float:
        return low + (high - low) * self.random()

    def choice(self, items: Sequence[Any]) -> Any:
        return items[self.below(len(items))]

    def shuffle(self, items: list) -> None:
        for i in range(len(items) - 1, 0, -1):
            j = self.below(i + 1)
            items[i], items[j] = items[j], items[i]

    def sample(self, population: Sequence[Any], k: int) -> list:
        pool = list(population)
        if not 0 <= k <= len(pool):
            raise ValueError("sample larger than population")
        for i in range(k):
            j = i + self.below(len(pool) - i)
            pool[i], pool[j] = pool[j], pool[i]
        return pool[:k]

SCHEMA = "v150q-storage-record-1"
BLOCKS = ("D-reg", "D3-gate", "D-reclaim", "B-gate", "P1-gate", "C3")
#: Blocks in which a ``503 busy`` is retried as v1.4.0 amendment A5 says.
A5_BLOCKS = ("D-reg", "D3-gate", "D-reclaim", "B-gate")
GRAPH_SEED = v14.GRAPH_SEED          # 5 000 001, the v1.2.0 sparse topology seed
DREG_SCHEDULE_SEED = 189_500         # D-reg pair order
DREG_WRITER_SEED = 189_510           # D-reg writers: + 100 x pair + writer index
ARM_ORDER_SEED = 189_501             # arm order of D3-gate and D-reclaim
RECLAIM_WRITER_SEED = 189_530
B_WRITER_SEED = 189_540
C3_SEED = 189_520                    # C3 probe clients and graph sampling
MIN_FREE_GB = 10
MIB = 1 << 20
GIB = 1 << 30
RECLAIM_CHECKPOINT_BYTES = 1_048_576
C3_RSS_LIMIT = 8 * GIB
C3_STARTUP_LIMIT_S = 30.0
C3_P99_FACTOR = 2.0
C3_REJOIN_SAMPLE = 20
SEGMENT = re.compile(r"^segment-\d+\.knrw$")
REMOVED_AT_RECOVERY = re.compile(r"log segments removed after recovery.*?removed_segments=(\d+)"
                                 r"|removed_segments=(\d+).*?log segments removed after recovery")

PROFILES: Dict[str, Dict[str, Any]] = {
    "full": {"n": 100_000, "dreg_pairs": 12, "dreg_warmup": 2, "dreg_clients": 16,
             "dreg_batch": 64, "dreg_warm_s": 3.0, "dreg_window_s": 15.0,
             "d3_obs": 3, "long_tail": 60 * MIB,
             "reclaim_s": 60.0, "reclaim_backup_s": 20.0, "reclaim_clients": 16,
             "b_obs": 3, "b_window_s": 14.0, "p1_obs": 3,
             "c3_empty": (1000, 4000, 10000), "c3_standalone": (128, 512, 2048),
             "c3_standalone_n": 10_000, "c3_ref_empty": 1000, "c3_cluster_empty": 1000,
             "c3_probe_s": 10.0, "c3_clients": 16},
    "smoke": {"n": 10_000, "dreg_pairs": 1, "dreg_warmup": 0, "dreg_clients": 16,
              "dreg_batch": 64, "dreg_warm_s": 1.0, "dreg_window_s": 2.0,
              "d3_obs": 1, "long_tail": 2 * MIB,
              "reclaim_s": 6.0, "reclaim_backup_s": 6.0, "reclaim_clients": 16,
              "b_obs": 1, "b_window_s": 4.0, "p1_obs": 1,
              "c3_empty": (50, 200), "c3_standalone": (8, 32),
              "c3_standalone_n": 1000, "c3_ref_empty": 50, "c3_cluster_empty": 50,
              "c3_probe_s": 2.0, "c3_clients": 8},
}


# --- Schedules (pure, tested) -----------------------------------------------------------------

def dreg_schedule(pairs: int, warmup: int, seed: int = DREG_SCHEDULE_SEED
                  ) -> List[Dict[str, Any]]:
    """The D-reg run order: ``warmup`` warmup pairs, then ``pairs`` measured pairs. Measured
    pairs are half candidate-first and half reference-first (the odd one, if any,
    candidate-first) in an order shuffled by ``seed``; warmup pairs alternate from a seeded
    start. Deterministic: the same arguments give the same schedule."""
    rng = SeededRng(seed)
    warm = ["cand" if i % 2 == 0 else "ref" for i in range(warmup)]
    rng.shuffle(warm)
    measured = ["cand"] * ((pairs + 1) // 2) + ["ref"] * (pairs // 2)
    rng.shuffle(measured)
    out = []
    for index, first in enumerate(warm + measured):
        is_warm = index < warmup
        out.append({"pair": index, "warmup": is_warm,
                    "measured_index": None if is_warm else index - warmup,
                    "order": [first, "ref" if first == "cand" else "cand"]})
    return out


def arm_order(seed: int = ARM_ORDER_SEED) -> List[str]:
    """The arm order of the unpaired both-arm blocks (D3-gate, D-reclaim)."""
    order = ["cand", "ref"]
    SeededRng(seed).shuffle(order)
    return order


def c3_predicted_rss(rss_base_kib: int, rss_kib: int, count: int, next_count: int) -> float:
    """Bytes the next C3 step is predicted to reach, from the RSS slope of this step
    (``(rss - rss with 1 graph) / (count - 1)`` per graph)."""
    slope = (rss_kib - rss_base_kib) * 1024 / max(1, count - 1)
    return rss_kib * 1024 + slope * (next_count - count)


def c3_safety(swap_delta: Dict[str, Optional[int]], rss_bytes: Optional[int],
              ready_s: Optional[float], p99_ns: Optional[float], base_p99_ns: Optional[float],
              errors: int) -> Dict[str, Any]:
    """The five conditions of plan 4.5 C3 (D4). ``None`` = not measured (``ready_s`` for a
    class removed at restart); a step is safe when no measured condition fails and every
    condition but startup was measured."""
    swaps = [swap_delta.get("swapins"), swap_delta.get("swapouts")]
    conditions = {
        "no_swap": None if any(v is None for v in swaps) else all(v == 0 for v in swaps),
        "rss_le_8gib": None if rss_bytes is None else rss_bytes <= C3_RSS_LIMIT,
        "startup_le_30s": None if ready_s is None else ready_s <= C3_STARTUP_LIMIT_S,
        "probe_p99_le_2x_one_graph": None if p99_ns is None or not base_p99_ns
        else p99_ns <= C3_P99_FACTOR * base_p99_ns,
        "zero_errors": errors == 0,
    }
    required = [v for k, v in conditions.items() if k != "startup_le_30s"]
    safe = all(v is True for v in required) and conditions["startup_le_30s"] is not False
    return {"conditions": conditions, "safe": safe,
            "startup_measured": conditions["startup_le_30s"] is not None}


def parse_swapusage(text: str) -> Optional[float]:
    """MiB used from ``sysctl -n vm.swapusage``."""
    match = re.search(r"used\s*=\s*([\d.]+)([MG])", text or "")
    if not match:
        return None
    value = float(match.group(1))
    return value * 1024 if match.group(2) == "G" else value


def parse_vm_stat(text: str) -> Dict[str, Optional[int]]:
    out: Dict[str, Optional[int]] = {}
    for name, key in (("Pageins", "pageins"), ("Swapins", "swapins"), ("Swapouts", "swapouts")):
        match = re.search(rf"^{name}:\s*(\d+)\.?", text or "", re.M)
        out[key] = int(match.group(1)) if match else None
    return out


def swap_counters() -> Dict[str, Any]:
    def run(argv: List[str]) -> str:
        try:
            return subprocess.run(argv, capture_output=True, text=True, timeout=10).stdout
        except (OSError, subprocess.TimeoutExpired):
            return ""
    usage = run(["sysctl", "-n", "vm.swapusage"])
    return {"t": time.time(), "swapusage": usage.strip(), "swap_used_mib": parse_swapusage(usage),
            **parse_vm_stat(run(["vm_stat"]))}


def swap_delta(before: Dict[str, Any], after: Dict[str, Any]) -> Dict[str, Optional[int]]:
    return {k: None if before.get(k) is None or after.get(k) is None else after[k] - before[k]
            for k in ("pageins", "swapins", "swapouts")}


# --- WAL and checkpoint directory tracking ----------------------------------------------------

def list_segments(wal: Path) -> Dict[str, int]:
    """WAL segment files (``segment-<base>.knrw``, temporary names excluded) and sizes."""
    out: Dict[str, int] = {}
    try:
        entries = list(os.scandir(wal))
    except OSError:
        return out
    for entry in entries:
        if SEGMENT.match(entry.name):
            try:
                out[entry.name] = entry.stat().st_size
            except OSError:
                pass
    return out


def list_names(path: Path) -> List[str]:
    try:
        return sorted(os.listdir(path))
    except OSError:
        return []


class DirTracker:
    """Samples a WAL directory's segments and a checkpoint directory's names every
    ``period`` seconds in a thread. ``segment_events``: ``[t_ns, "add"|"remove", name,
    bytes]`` (a removed segment's last observed size, final since only sealed segments are
    removed); ``checkpoint_changes``: ``[t_ns, names]`` at every change."""

    def __init__(self, wal: Path, snapshots: Path, period: float) -> None:
        self.wal, self.snapshots, self.period = wal, snapshots, period
        self.sizes: Dict[str, int] = {}
        self.live: set = set()
        self.segment_events: List[List[Any]] = []
        self.checkpoint_changes: List[List[Any]] = []
        self.max_live = 0
        self._last_names: Optional[List[str]] = None
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self.initial = list_segments(wal)
        self.initial_bytes = sum(self.initial.values())
        self.sizes.update(self.initial)
        self.live.update(self.initial)
        self.max_live = len(self.live)

    def scan(self) -> None:
        segments = list_segments(self.wal)
        t = time.time_ns()
        for name, size in segments.items():
            if name not in self.live:
                self.segment_events.append([t, "add", name, size])
                self.live.add(name)
            self.sizes[name] = size
        for name in sorted(self.live - set(segments)):
            self.segment_events.append([t, "remove", name, self.sizes.get(name)])
            self.live.discard(name)
        self.max_live = max(self.max_live, len(self.live))
        names = list_names(self.snapshots)
        if names != self._last_names:
            self.checkpoint_changes.append([t, names])
            self._last_names = names

    def _run(self) -> None:
        while not self._stop.is_set():
            self.scan()
            self._stop.wait(self.period)

    def start(self) -> "DirTracker":
        self._thread.start()
        return self

    def stop(self) -> None:
        self._stop.set()
        self._thread.join()
        self.scan()

    def log_bytes(self) -> int:
        """Bytes appended to the log while tracked: every segment's last size, removed ones
        included, minus the size at the start."""
        return sum(self.sizes.values()) - self.initial_bytes

    def summary(self) -> Dict[str, Any]:
        removed = [e for e in self.segment_events if e[1] == "remove"]
        return {"initial": len(self.initial), "seen": len(self.sizes), "live_end": len(self.live),
                "max_live": self.max_live, "removed": len(removed),
                "first_removal_ns": removed[0][0] if removed else None,
                "segment_bytes_max": max(self.sizes.values()) if self.sizes else None}


def checkpoints_published(changes: Sequence[Sequence[Any]]) -> List[int]:
    """Times at which a new final (non ``.tmp``) checkpoint name appeared."""
    out, seen = [], None
    for t, names in changes:
        final = {n for n in names if not n.endswith(".tmp") and n != "store.lock"}
        if seen is not None and final - seen:
            out.append(t)
        seen = final
    return out


# --- Context -----------------------------------------------------------------------------------

class Ctx(v14.Ctx):
    """The v1.4.0 context with an arm (binary) per observation, v1.5.0 block names and the
    D3 segment listing around recovery."""

    RENAME = {"D3": "D3-gate", "P1": "P1-gate"}

    def __init__(self, bins: Dict[str, Path], shas: Dict[str, str], out: Path, profile: str,
                 raw) -> None:
        super().__init__(bins["cand"], out, profile, raw)
        self.bins, self.shas = bins, shas
        self.prof = PROFILES[profile]
        self.arm = "cand"
        self.block = ""
        self.failed_block: Optional[str] = None
        self._log: Optional[Path] = None
        self._wal: Optional[Path] = None
        self._before_recovery: Optional[Dict[str, int]] = None

    def set_arm(self, arm: str) -> None:
        self.arm = arm
        self.binary = self.bins[arm]

    def work(self, name: str) -> Path:
        if free_gb(self.out) < MIN_FREE_GB:
            raise HostFailure(f"free disk {free_gb(self.out):.1f} GB < {MIN_FREE_GB} GB "
                              f"before {name}")
        self._before_recovery = None
        return super().work(name)

    def server(self, log: Path, env: Dict[str, str]) -> Server:
        data = env.get("KNOTREL_DATA_DIR")
        self._log = log
        if data and self.block == "D3-gate":
            wal = Path(data) / "graphs" / "default" / "wal"
            self._wal = wal
            segments = list_segments(wal)
            if segments:
                self._before_recovery = segments
        return Server(self.binary, log, env)

    def emit(self, record: Dict[str, Any]) -> None:
        block = self.RENAME.get(record.get("block"), record.get("block"))
        record = {"schema": SCHEMA, "preparatory": self.profile != "full",
                  "profile": self.profile, **record, "block": block}
        record.setdefault("arm", self.arm)
        record.setdefault("server_sha256", self.shas.get(record["arm"]))
        if block in A5_BLOCKS and "a5" not in record:
            record["a5"] = {"serial": dict(v14.SERIAL_BUSY)}
        if block == "D3-gate" and self._wal is not None:
            after = list_segments(self._wal)
            before = self._before_recovery or {}
            removed_logged = 0
            for line in (self._log.read_text(errors="replace").splitlines()
                         if self._log and self._log.exists() else []):
                match = REMOVED_AT_RECOVERY.search(v14.ANSI.sub("", line))
                if match:
                    removed_logged += int(match.group(1) or match.group(2))
            record.update({"segments_before_recovery": before,
                           "segments_after_recovery": after,
                           "segments_removed_at_recovery": sorted(set(before) - set(after)),
                           "log_removed_segments": removed_logged})
        self.raw.write(json.dumps(record) + "\n")
        self.raw.flush()
        self.records += 1
        print(json.dumps({k: record[k] for k in ("block", "config", "arm", "obs", "pair")
                          if k in record}), flush=True)


# --- D-reg ---------------------------------------------------------------------------------------

def dreg_observation(ctx: Ctx, unit: Dict[str, Any], arm: str, position: int) -> None:
    p = ctx.prof
    n = p["n"]
    edges, base = ctx.graph(n)
    ctx.set_arm(arm)
    work = ctx.work(f"dreg-{unit['pair']}-{arm}")
    data = work / "data"
    data.mkdir()
    server = ctx.server(work / "server.log", durable_env(data))
    try:
        server.wait_health()
        model = build_default(server, n, edges, f"D-reg {arm} pair {unit['pair']}")
        gdir = data / "graphs" / "default"
        tracker = DirTracker(gdir / "wal", gdir / "snapshots", 0.05).start()
        duration = p["dreg_warm_s"] + p["dreg_window_s"]
        try:
            results = run_clients(writer_specs(
                server.port, "/v1/batch", p["dreg_clients"], p["dreg_batch"], n, base,
                duration, DREG_WRITER_SEED + 100 * unit["pair"], record_ops=True))
        finally:
            tracker.stop()
        client_errors(results, A5_CODES)
        t0 = results[0]["t_start"]
        stats = window(results, ("write",), t0 + int(p["dreg_warm_s"] * 1e9),
                       t0 + int(duration * 1e9))
        acked = sum(1 for r in results for rec in r["records"] if rec[2] == 200)
        final_model = apply_writer_ops(model, results)
        if final_model.version != model.version + acked * p["dreg_batch"]:
            raise GateFailure(f"D-reg {arm} pair {unit['pair']}: acknowledged batches reach "
                              f"{final_model.version}, expected "
                              f"{model.version + acked * p['dreg_batch']}")
        g = gate(server, None, final_model, f"D-reg {arm} pair {unit['pair']}")
        log_bytes = tracker.log_bytes()
        ctx.emit({"block": "D-reg", "config": "durable-default-c16-b64", "obs": unit["pair"],
                  "pair": unit["pair"], "warmup": unit["warmup"],
                  "measured_index": unit["measured_index"], "arm": arm, "position": position,
                  "clients": p["dreg_clients"], "batch": p["dreg_batch"], "n": n,
                  "window": stats, "batches_per_s": stats["ok_per_s"],
                  "ack_p99_ns": stats["latency_ns"].get("p99"),
                  "acked_batches_total": acked, "late_clients": sum(r["late"] for r in results),
                  "log_bytes": log_bytes,
                  "log_bytes_per_batch": log_bytes / acked if acked else None,
                  "segments": tracker.summary(),
                  "checkpoints_published": len(checkpoints_published(tracker.checkpoint_changes)),
                  "gate": g, "a5": v14.a5_summary(results)})
    finally:
        server.stop()
    ctx.done(work)


def block_dreg(ctx: Ctx) -> None:
    p = ctx.prof
    for unit in dreg_schedule(p["dreg_pairs"], p["dreg_warmup"]):
        for position, arm in enumerate(unit["order"]):
            dreg_observation(ctx, unit, arm, position)


# --- D3-gate ----------------------------------------------------------------------------------

def block_d3_gate(ctx: Ctx) -> None:
    p = ctx.prof
    ctx.p = {"n": p["n"], "obs": p["d3_obs"], "long_tail": p["long_tail"]}
    for arm in arm_order():
        ctx.set_arm(arm)
        ctx.rng = SeededRng(v14.ORDER_SEED)  # the same unit order in both arms
        v14.block_d3(ctx)


# --- D-reclaim --------------------------------------------------------------------------------

def reclaim_run(ctx: Ctx, server: Server, data: Path, gdir: Path, path: str, n: int,
                base: set, duration: float, seed: int, record_ops: bool,
                during: Optional[Callable[[], Dict[str, Any]]] = None) -> Dict[str, Any]:
    """Writers for ``duration`` with the 10 ms segment/checkpoint tracker and the 1 s data
    directory sampler; ``during`` (if any) runs at mid-window and its result is returned."""
    p = ctx.prof
    tracker = DirTracker(gdir / "wal", gdir / "snapshots", 0.01)
    slow: List[Dict[str, Any]] = []
    stop = threading.Event()

    def sample_slow() -> None:
        while not stop.is_set():
            slow.append({"t": time.time_ns(), "data": dir_bytes(data),
                         "wal_segments": len(list_segments(gdir / "wal")),
                         "wal": dir_bytes(gdir / "wal")})
            stop.wait(1.0)

    holder: Dict[str, Any] = {}
    lead = 3.0

    def writers() -> None:
        try:
            holder["results"] = run_clients(writer_specs(
                server.port, path, p["reclaim_clients"], 64, n, base, duration, seed,
                record_ops=record_ops), lead_s=lead)
        except BaseException as error:  # noqa: BLE001 - re-raised below
            holder["error"] = error

    sampler = threading.Thread(target=sample_slow, daemon=True)
    tracker.start()
    sampler.start()
    thread = threading.Thread(target=writers)
    thread.start()
    extra: Dict[str, Any] = {}
    try:
        if during is not None:
            time.sleep(lead + duration / 2)
            extra = during()
        thread.join()
        time.sleep(1.5)
    finally:
        stop.set()
        sampler.join()
        tracker.stop()
    if "error" in holder:
        raise holder["error"]
    return {"results": holder["results"], "tracker": tracker, "dir_samples": slow, **extra}


def block_d_reclaim(ctx: Ctx) -> None:
    p = ctx.prof
    n = p["n"]
    edges, base = ctx.graph(n)
    setting = str(RECLAIM_CHECKPOINT_BYTES)
    for arm in arm_order():
        ctx.set_arm(arm)
        work = ctx.work(f"reclaim-{arm}")
        data = work / "data"
        data.mkdir()
        env = durable_env(data, extra={"KNOTREL_WAL_CHECKPOINT_BYTES": setting})
        server = ctx.server(work / "server.log", env)
        try:
            server.wait_health()
            model = build_default(server, n, edges, f"D-reclaim {arm}")
            gdir = data / "graphs" / "default"
            run = reclaim_run(ctx, server, data, gdir, "/v1/batch", n, base, p["reclaim_s"],
                              RECLAIM_WRITER_SEED, record_ops=False)
            results, tracker = run["results"], run["tracker"]
            client_errors(results, A5_CODES)
            acked = sum(1 for r in results for rec in r["records"] if rec[2] == 200)
            final = int(server.req("GET", "/v1/stats")[2]["state_version"])
            if final != model.version + acked * 64:
                raise GateFailure(f"D-reclaim {arm}: commit position {final}, expected "
                                  f"{model.version + acked * 64}")
            t0 = results[0]["t_start"]
            writes = [(send, lat) for r in results for send, lat, status, _ in r["records"]
                      if status == 200]
            ctx.emit({"block": "D-reclaim", "config": f"checkpoint_bytes={setting}", "obs": 0,
                      "arm": arm, "duration_s": p["reclaim_s"],
                      "window": window(results, ("write",), t0, t0 + int(p["reclaim_s"] * 1e9)),
                      "acked_batches": acked, "t_start": t0, "commit_position": final,
                      "segments": tracker.summary(), "segment_events": tracker.segment_events,
                      "checkpoint_changes": tracker.checkpoint_changes,
                      "dir_samples": run["dir_samples"], "write_samples": writes,
                      "a5": v14.a5_summary(results)})
        finally:
            server.stop()
        ctx.done(work)
    reclaim_backup_hold(ctx)


def reclaim_backup_hold(ctx: Ctx) -> None:
    """Candidate only: a backup in the middle of a write window on a created durable graph,
    to time the removal of the segments the backup's hold kept."""
    p = ctx.prof
    n = p["n"]
    edges, _ = ctx.graph(n)
    ctx.set_arm("cand")
    work = ctx.work("reclaim-backup")
    data, backups = work / "data", work / "backups"
    data.mkdir()
    backups.mkdir()
    env = {"KNOTREL_DATA_DIR": str(data), "KNOTREL_BACKUP_DIR": str(backups),
           "KNOTREL_WAL_CHECKPOINT_BYTES": str(RECLAIM_CHECKPOINT_BYTES)}
    server = ctx.server(work / "server.log", env)
    try:
        server.wait_health()
        gid = create_graph(server, {"mode": "durable"})["id"]
        model = build_graph(server, gid, n, edges, "D-reclaim backup")
        gdir = data / "graphs" / gid

        def backup() -> Dict[str, Any]:
            side = n1.Client(server.port)
            try:
                segments_at_request = len(list_segments(gdir / "wal"))
                t_req = time.time_ns()
                status, _, reply = side.request("POST", f"/v1/graphs/{gid}/backups",
                                                json.dumps({"backup_id": "hold-0"}).encode())
                t_done = time.time_ns()
            finally:
                side.close()
            return {"backup_status": status, "backup": reply, "t_request_ns": t_req,
                    "t_done_ns": t_done, "segments_at_request": segments_at_request,
                    "segments_at_done": len(list_segments(gdir / "wal"))}

        run = reclaim_run(ctx, server, data, gdir, f"/v1/graphs/{gid}/batch", n,
                          set(model.edges), p["reclaim_backup_s"], RECLAIM_WRITER_SEED + 50,
                          record_ops=True, during=backup)
        results, tracker = run["results"], run["tracker"]
        client_errors(results, A5_CODES)
        if run["backup_status"] != 201:
            raise GateFailure(f"D-reclaim backup: {run['backup_status']} {run['backup']}")
        end = int(run["backup"]["end_position"])
        at_backup = apply_writer_ops(model, results, up_to=end)
        if at_backup.version != end:
            raise GateFailure(f"D-reclaim backup: acknowledged batches reach "
                              f"{at_backup.version}, backup end position {end}")
        final_model = apply_writer_ops(model, results)
        final = int(server.req("GET", f"/v1/graphs/{gid}/stats")[2]["state_version"])
        if final != final_model.version:
            raise GateFailure(f"D-reclaim backup: commit position {final} != "
                              f"{final_model.version}")
        removals_after = [e[0] for e in tracker.segment_events
                          if e[1] == "remove" and e[0] >= run["t_done_ns"]]
        ctx.emit({"block": "D-reclaim", "config": "backup-hold", "obs": 0, "arm": "cand",
                  "duration_s": p["reclaim_backup_s"],
                  "backup_status": run["backup_status"], "backup": run["backup"],
                  "t_request_ns": run["t_request_ns"], "t_done_ns": run["t_done_ns"],
                  "segments_at_request": run["segments_at_request"],
                  "segments_at_done": run["segments_at_done"],
                  "first_removal_after_done_ns": (removals_after[0] - run["t_done_ns"])
                  if removals_after else None,
                  "segments": tracker.summary(), "segment_events": tracker.segment_events,
                  "checkpoint_changes": tracker.checkpoint_changes,
                  "dir_samples": run["dir_samples"], "commit_position": final,
                  "a5": v14.a5_summary(results)})
    finally:
        server.stop()
    ctx.done(work)


# --- B-gate -----------------------------------------------------------------------------------

def block_b_gate(ctx: Ctx) -> None:
    p = ctx.prof
    n = p["n"]
    edges, _ = ctx.graph(n)
    ctx.set_arm("cand")
    work = ctx.work("b-gate")
    data, backups = work / "data", work / "backups"
    data.mkdir()
    backups.mkdir()
    server = ctx.server(work / "server.log", v14.b_env(data, backups))
    try:
        server.wait_health()
        gid = create_graph(server, {"mode": "durable"})["id"]
        model = build_graph(server, gid, n, edges, "B-gate")
        rss_steady = steady_rss(server.proc.pid)
        taken: List[Tuple[str, Model, int]] = []
        for obs in range(p["b_obs"]):
            backup_id = f"b-100k-{obs}"
            body = json.dumps({"backup_id": backup_id}).encode()
            holder: Dict[str, Any] = {}
            current = model

            def writers() -> None:
                try:
                    holder["results"] = run_clients(writer_specs(
                        server.port, f"/v1/graphs/{gid}/batch", 4, 64, n, set(current.edges),
                        p["b_window_s"], B_WRITER_SEED + obs * 10, record_ops=True),
                        lead_s=3.0)
                except BaseException as error:  # noqa: BLE001
                    holder["error"] = error

            thread = threading.Thread(target=writers)
            thread.start()
            time.sleep(3.0 + p["b_window_s"] / 2)
            t_req = time.time_ns()
            result = timed_with_samples(server, lambda: server.req(
                "POST", f"/v1/graphs/{gid}/backups", body), [backups])
            t_done = time.time_ns()
            thread.join()
            if "error" in holder:
                raise holder["error"]
            results = holder["results"]
            client_errors(results, A5_CODES)
            if result["status"] != 201:
                raise GateFailure(f"B-gate backup {obs}: {result['status']} {result['reply']}")
            reply = result.pop("reply")
            end = int(reply["end_position"])
            at_backup = apply_writer_ops(model, results, up_to=end)
            if at_backup.version != end:
                raise GateFailure(f"B-gate backup {obs}: acknowledged batches reach "
                                  f"{at_backup.version}, backup end position {end}")
            model = apply_writer_ops(model, results)
            taken.append((backup_id, at_backup, end))
            during = [lat for r in results for send, lat, st, _ in r["records"]
                      if st == 200 and send < t_done and send + lat > t_req]
            outside = [lat for r in results for send, lat, st, _ in r["records"]
                       if st == 200 and not (send < t_done and send + lat > t_req)]
            ctx.emit({"block": "B-gate", "config": "backup-100k", "obs": obs,
                      "rss_steady_kib": rss_steady, **result, "backup": reply,
                      "size_bytes": reply.get("size_bytes"), "end_position": end,
                      "write_during_ns": percentiles(during),
                      "write_outside_ns": percentiles(outside), "a5": v14.a5_summary(results)})
        final = int(server.req("GET", f"/v1/graphs/{gid}/stats")[2]["state_version"])
        if final != model.version:
            raise GateFailure(f"B-gate: commit position {final} != {model.version}")
        v14.A5_ACTIVE[0] = False
        for obs, (backup_id, at_backup, end) in enumerate(taken):
            result = timed_with_samples(server, lambda: server.req(
                "POST", f"/v1/backups/{backup_id}/restore", b"{}"), [data])
            if result["status"] != 201:
                raise GateFailure(f"B-gate restore {backup_id}: {result['status']} "
                                  f"{result['reply']}")
            reply = result.pop("reply")
            new = reply["id"]
            g = gate(server, new, at_backup, f"B-gate restore {backup_id}", version=end)
            status, _, _ = server.req("DELETE", f"/v1/graphs/{new}")
            ctx.emit({"block": "B-gate", "config": "restore-100k", "obs": obs, **result,
                      "restore": reply.get("restore"), "gate": g, "delete_status": status})
        b_replace_snapshot(ctx, server, n, edges)
    finally:
        server.stop()
    ctx.done(work)


def feeder_import(feeder: "v14.GraphFeeder", n: int, edges, mode: str, position: str,
                  if_match: Optional[str] = None) -> Tuple[int, Any]:
    nodes = ",".join(f'"{v}"' for v in range(n))
    links = ",".join(f'{{"source":"{a}","target":"{b}"}}' for a, b in edges)
    body = (f'{{"mode":"{mode}","instance_id":"{feeder.instance}",'
            f'"graph_id":"{feeder.gid}","source_id":"{v14.P_SOURCE}",'
            f'"source_epoch":"{v14.P_EPOCH}","source_position":"{position}",'
            f'"feeder_session_id":"{v14.P_SESSION}","feeder_epoch":1,'
            f'"nodes":[{nodes}],"edges":[{links}]}}').encode()
    headers = dict(feeder.headers)
    if if_match:
        headers["if-match"] = if_match
    status, _, reply = feeder.server.req("POST", f"/v1/graphs/{feeder.gid}/feeder/import", body,
                                         headers)
    return status, reply


def b_replace_snapshot(ctx: Ctx, server: Server, n: int, edges) -> None:
    """In-place replace of an ``external/snapshot`` graph from its backup (knotrel #301)."""
    model = Model(n, edges)
    oracle = model.oracle()
    record: Dict[str, Any] = {"block": "B-gate", "config": "replace-external-snapshot-100k",
                              "obs": 0}
    gid = create_graph(server, {"mode": "source_managed", "persistence": "snapshot"})["id"]
    feeder = v14.GraphFeeder(server, gid)
    feeder.session()
    published = feeder.import_graph(n, edges)
    feeder.barrier(published["generation"], v14.P_POSITION)
    record["source_gate"] = v14.p1_gate(server, gid, model, oracle, "B-gate replace source")
    status, _, snap = server.req("POST", f"/v1/graphs/{gid}/snapshots", b"")
    if status != 200:
        raise GateFailure(f"B-gate replace: snapshot {status} {snap}")
    status, _, backup = server.req("POST", f"/v1/graphs/{gid}/backups",
                                   json.dumps({"backup_id": "snap-0"}).encode())
    if status != 201 or backup.get("kind") != "external_snapshot":
        raise GateFailure(f"B-gate replace: backup {status} {backup}")
    record["backup"] = backup
    # Change the graph after the backup: a replacement import of half the edges.
    _, headers, stats = server.req("GET", f"/v1/graphs/{gid}/stats")
    changed_edges = list(edges)[::2]
    status, reply = feeder_import(feeder, n, changed_edges, "replace", "p1", headers.get("etag"))
    if status != 201:
        raise GateFailure(f"B-gate replace: replacement import {status} {str(reply)[:300]}")
    feeder.barrier(int(reply["generation"]), "p1")
    _, _, changed = server.req("GET", f"/v1/graphs/{gid}/stats")
    if changed.get("edge_count") != len(changed_edges) or changed.get("sync_status") != "ready":
        raise GateFailure(f"B-gate replace: changed graph {changed}")
    generation_before = int(changed["generation"])
    record["changed_stats"] = changed
    result = timed_with_samples(server, lambda: server.req(
        "POST", f"/v1/graphs/{gid}/replace", json.dumps({"backup_id": "snap-0"}).encode()),
        [server_data_dir(server)])
    if result["status"] != 200:
        raise GateFailure(f"B-gate replace: {result['status']} {str(result['reply'])[:300]}")
    reply = result.pop("reply")
    _, _, after = server.req("GET", f"/v1/graphs/{gid}/stats")
    record["stats_after_replace"] = after
    expected = {"generation": generation_before + 1, "state_version": "0",
                "source_position": v14.P_POSITION}
    got = {k: after.get(k) for k in expected}
    if got != expected:
        raise GateFailure(f"B-gate replace: after replace {got}, expected {expected}")
    if after.get("sync_status") == "ready":
        raise GateFailure("B-gate replace: premature ready before the feeder's barrier")
    feeder.barrier(int(after["generation"]), v14.P_POSITION)
    record["gate"] = v14.p1_gate(server, gid, model, oracle, "B-gate replace restored")
    if record["gate"]["oracle_sha256"] != record["source_gate"]["oracle_sha256"]:
        raise GateFailure("B-gate replace: answers differ from the backed-up graph")
    record.update({**result, "restore": reply.get("restore"),
                   "restored_snapshot": after.get("restored_snapshot")})
    ctx.emit(record)


def server_data_dir(server: Server) -> Path:
    return Path(server.env["KNOTREL_DATA_DIR"])


# --- P1-gate ----------------------------------------------------------------------------------

def block_p1_gate(ctx: Ctx) -> None:
    p = ctx.prof
    ctx.p = {"n": p["n"], "obs": p["p1_obs"]}
    ctx.set_arm("cand")
    ctx.rng = SeededRng(v14.ORDER_SEED)
    v14.block_p1(ctx)


# --- C3 ---------------------------------------------------------------------------------------

class PortServer(Server):
    """``Server`` on a given port (cluster mode needs the client URL before the start)."""

    def __init__(self, binary: Path, log: Path, env: Dict[str, str], port: int) -> None:
        self.port = port
        self.env = {"KNOTREL_ADDR": f"127.0.0.1:{port}", "KNOTREL_METRICS_ENABLED": "true",
                    "KNOTREL_MAX_NODES": "unlimited", "KNOTREL_MAX_EDGES": "unlimited",
                    "KNOTREL_TENANT_MAX_GRAPHS": "10000", **env}
        self.log = log
        self.handle = log.open("ab")
        self.t0 = time.perf_counter_ns()
        self.proc = subprocess.Popen([str(binary)], env=self.env, stdout=self.handle,
                                     stderr=subprocess.STDOUT)
        self.client = n1.Client(port)


def c3_probe_proc(spec: Dict[str, Any], queue: Any) -> None:
    try:
        queue.put(_c3_probe(spec))
    except Exception as error:  # noqa: BLE001 - reported to the parent
        queue.put({"index": spec["index"], "error": repr(error)})


def _c3_probe(spec: Dict[str, Any]) -> Dict[str, Any]:
    """A closed-loop probe client over random graphs. ``empty``: ``connected`` x 8 on nodes
    0 and 1 (the per-item answer ``uninitialized`` is the expected outcome of an empty
    source-managed graph). ``standalone``: 95 % ``connected`` x 8 on random nodes, 5 %
    writes of 8 toggles of this client's own edges (nodes congruent to its index)."""
    rng = SeededRng(spec["seed"])
    conn = n1.Client(spec["port"])
    graphs, n, w, k = spec["graphs"], spec["n"], spec["index"], spec["clients"]
    own: Dict[str, set] = {}
    lats: List[int] = []
    codes: Counter = Counter()
    items: Counter = Counter()
    expected_item = spec.get("expected_item")
    while time.time_ns() < spec["t_start"]:
        time.sleep(0.0005)
    while time.time_ns() < spec["t_end"]:
        gid = graphs[rng.randrange(len(graphs))]
        if spec["class"] == "standalone" and rng.random() < 0.05:
            mine = own.setdefault(gid, set())
            count = (n - w + k - 1) // k
            ops = []
            for _ in range(8):
                a = b = 0
                while a == b:
                    a, b = w + k * rng.randrange(count), w + k * rng.randrange(count)
                edge = v14.key(a, b)
                if edge in mine:
                    mine.discard(edge)
                    ops.append(("c", edge[0], edge[1]))
                else:
                    mine.add(edge)
                    ops.append(("l", edge[0], edge[1]))
        elif spec["class"] == "standalone":
            ops = [("q", rng.randrange(n), rng.randrange(n)) for _ in range(8)]
        else:
            ops = [("q", 0, 1)] * 8
        body = encode(ops)
        t0 = time.perf_counter_ns()
        try:
            status, _, reply = conn.request("POST", f"/v1/graphs/{gid}/batch", body)
        except Exception as error:  # noqa: BLE001
            status, reply = 0, {"code": f"transport:{type(error).__name__}"}
        lats.append(time.perf_counter_ns() - t0)
        if status != 200:
            codes[(reply.get("code") if isinstance(reply, dict) else None) or str(status)] += 1
            continue
        for item in reply.get("results", []):
            if item.get("result") == "error" and item.get("code") != expected_item:
                items[item.get("code")] += 1
    conn.close()
    return {"index": spec["index"], "latencies": lats, "codes": dict(codes),
            "item_errors": dict(items)}


def run_probe(port: int, graphs: List[str], cls: str, n: int, clients: int, duration: float,
              seed: int, lead_s: float = 2.0) -> Dict[str, Any]:
    ctx = mp.get_context("spawn")
    queue = ctx.Queue()
    t_start = time.time_ns() + int(lead_s * 1e9)
    procs = []
    for index in range(clients):
        spec = {"index": index, "port": port, "graphs": graphs, "class": cls, "n": n,
                "clients": clients, "seed": seed + index, "t_start": t_start,
                "t_end": t_start + int(duration * 1e9),
                "expected_item": "uninitialized" if cls == "empty" else None}
        proc = ctx.Process(target=c3_probe_proc, args=(spec, queue), daemon=True)
        proc.start()
        procs.append(proc)
    results = []
    for _ in range(clients):
        try:
            results.append(queue.get(timeout=lead_s + duration + 120))
        except Exception as error:  # noqa: BLE001
            raise InfrastructureFailure(f"probe process did not report: {error!r}")
    for proc in procs:
        proc.join(timeout=30)
    for result in results:
        if "error" in result:
            raise InfrastructureFailure(f"probe client {result['index']}: {result['error']}")
    lats = [lat for r in results for lat in r["latencies"]]
    codes: Counter = Counter()
    items: Counter = Counter()
    for r in results:
        codes.update(r["codes"])
        items.update(r["item_errors"])
    return {"graphs": len(graphs), "clients": clients, "duration_s": duration,
            "requests": len(lats), "requests_per_s": len(lats) / duration,
            "latency_ns": percentiles(lats), "codes": dict(codes), "item_errors": dict(items),
            "errors": sum(codes.values()) + sum(items.values())}


def c3_create(server: Server, bodies: List[Dict[str, Any]], threads: int = 8
              ) -> Tuple[List[str], Counter]:
    """Creates the graphs with ``threads`` clients (setup, untimed). A ``503`` creation
    refusal (in cluster mode, concurrent creations race on the etcd catalog and the losers
    answer ``graph_owner_unavailable``, "retry later") is retried after 10 ms, up to 100
    times per graph; the retries are counted and reported."""
    ids: List[Optional[str]] = [None] * len(bodies)
    errors: List[str] = []
    retries: Counter = Counter()

    def worker(offset: int) -> None:
        client = n1.Client(server.port)
        try:
            for index in range(offset, len(bodies), threads):
                for _ in range(101):
                    status, _, reply = client.request("POST", "/v1/graphs",
                                                      json.dumps(bodies[index]).encode())
                    if status == 503 and isinstance(reply, dict):
                        retries[reply.get("code")] += 1
                        time.sleep(0.01)
                        continue
                    break
                if status != 201:
                    errors.append(f"{status} {reply}")
                    return
                ids[index] = reply["id"]
        finally:
            client.close()

    pool = [threading.Thread(target=worker, args=(i,)) for i in range(threads)]
    for thread in pool:
        thread.start()
    for thread in pool:
        thread.join()
    if errors:
        raise InfrastructureFailure(f"graph creation: {errors[0]}")
    return [i for i in ids if i], retries


def c3_build(server: Server, gids: List[str], bodies: List[bytes], counts: List[int],
             threads: int = 8) -> None:
    """Builds every graph in ``gids`` from the same pre-encoded batch bodies (setup)."""
    errors: List[str] = []

    def worker(offset: int) -> None:
        client = n1.Client(server.port)
        try:
            for index in range(offset, len(gids), threads):
                for body, count in zip(bodies, counts):
                    status, _, reply = client.request("POST", f"/v1/graphs/{gids[index]}/batch",
                                                      body)
                    try:
                        check_batch(status, reply, count, "C3 build")
                    except GateFailure as error:
                        errors.append(str(error))
                        return
        finally:
            client.close()

    pool = [threading.Thread(target=worker, args=(i,)) for i in range(threads)]
    for thread in pool:
        thread.start()
    for thread in pool:
        thread.join()
    if errors:
        raise InfrastructureFailure(errors[0])


def catalog_bytes(data: Path) -> Optional[int]:
    catalogs = sorted(data.glob("catalog-*"))
    return catalogs[-1].stat().st_size if catalogs else None


def cluster_env(etcd: Dict[str, str], port: int, internal: int, node: str) -> Dict[str, str]:
    return {"KNOTREL_CLUSTER": "true", "KNOTREL_STORAGE_FORMAT_UPGRADE": "true",
            "KNOTREL_CLUSTER_NODE_ID": node,
            "KNOTREL_CLUSTER_ADVERTISE_URL": f"http://127.0.0.1:{port}",
            "KNOTREL_CLUSTER_INTERNAL_LISTEN": f"127.0.0.1:{internal}",
            "KNOTREL_CLUSTER_INTERNAL_ADVERTISE_URL": f"http://127.0.0.1:{internal}",
            "KNOTREL_CLUSTER_ETCD_ENDPOINTS": etcd["endpoints"],
            "KNOTREL_CLUSTER_ETCD_CA_FILE": etcd["ca"],
            "KNOTREL_CLUSTER_ETCD_CERT_FILE": etcd["cert"],
            "KNOTREL_CLUSTER_ETCD_KEY_FILE": etcd["key"]}


def etcd_wipe(etcd: Dict[str, str]) -> Optional[int]:
    """Deletes every key of the etcd given by ``--etcd`` (plan 4.5 setup: "the etcd keyspace
    is wiped ... for each observation"), through etcd's JSON gateway
    (``/v3/kv/deleterange`` from ``\\0`` to the end). Returns the number deleted."""
    import http.client
    import ssl
    from urllib.parse import urlsplit
    url = urlsplit(etcd["endpoints"].split(",")[0])
    context = ssl.create_default_context(cafile=etcd["ca"])
    context.load_cert_chain(etcd["cert"], etcd["key"])
    conn = http.client.HTTPSConnection(url.hostname, url.port or 2379, context=context,
                                       timeout=10)
    try:
        conn.request("POST", "/v3/kv/deleterange",
                     json.dumps({"key": "AA==", "range_end": "AA=="}),
                     {"content-type": "application/json"})
        response = conn.getresponse()
        reply = json.loads(response.read() or b"{}")
    finally:
        conn.close()
    if response.status != 200:
        raise InfrastructureFailure(f"etcd wipe: {response.status} {reply}")
    return int(reply.get("deleted", 0))


def listed_own(server: Server, gids: Sequence[str]) -> Tuple[int, int]:
    """(graphs of ``gids`` listed, all graphs listed): in cluster mode the list is the
    cluster's catalog, which may hold other nodes' graphs."""
    listed = {g["id"] for g in list_graphs(server)}
    return len(listed & set(gids)), len(listed)


def wait_owned(server: Server, gids: List[str], timeout: float = 120.0) -> Optional[int]:
    """Spawn-relative ns at which every graph of ``gids`` answers an owner-only read 200."""
    pending = list(gids)
    deadline = time.monotonic() + timeout
    while pending and time.monotonic() < deadline:
        server.alive()
        still = []
        for gid in pending:
            try:
                status, _, _ = server.req("GET", f"/v1/graphs/{gid}/stats")
            except OSError:
                status = 0
            if status != 200:
                still.append(gid)
        pending = still
        if pending:
            time.sleep(0.02)
    return None if pending else server.elapsed()


def delete_all(server: Server, gids: List[str], threads: int = 8) -> int:
    failures = []

    def worker(offset: int) -> None:
        client = n1.Client(server.port)
        for index in range(offset, len(gids), threads):
            for _ in range(101):
                status, _, _ = client.request("DELETE", f"/v1/graphs/{gids[index]}")
                if status != 503:
                    break
                time.sleep(0.01)
            if status not in (200, 204):
                failures.append(status)
        client.close()

    pool = [threading.Thread(target=worker, args=(i,)) for i in range(threads)]
    for thread in pool:
        thread.start()
    for thread in pool:
        thread.join()
    return len(failures)


def c3_step(ctx: Ctx, arm: str, cls: str, count: int,
            etcd: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
    p = ctx.prof
    ctx.set_arm(arm)
    mode = "on" if etcd else "off"
    config = f"{cls}-{count}-{arm}-cluster_{mode}"
    work = ctx.work(f"c3-{config}")
    data = work / "data"
    data.mkdir()
    env: Dict[str, str] = {"KNOTREL_DATA_DIR": str(data)}
    port, internal = n1.free_port(), n1.free_port()
    node = f"c3-{os.getpid()}-{count}" if etcd else None
    if etcd:
        env.update(cluster_env(etcd, port, internal, node))
        if etcd.get("wipe"):
            record_wiped: Optional[int] = etcd_wipe(etcd)
        else:
            record_wiped = None
    n = p["c3_standalone_n"] if cls == "standalone" else 0
    body = {"mode": "standalone"} if cls == "standalone" else {"mode": "source_managed"}
    seed = C3_SEED + count + (7 if arm == "ref" else 0) + (13 if etcd else 0)
    record: Dict[str, Any] = {"block": "C3", "config": config, "obs": 0, "arm": arm,
                              "class": cls, "graphs": count, "cluster": bool(etcd),
                              "node_id": node, "create_body": body, "graph_nodes": n,
                              "swap_before": swap_counters(), "free_gb": free_gb(ctx.out)}
    if etcd:
        record["etcd_wiped_keys"] = record_wiped
    bodies: List[bytes] = []
    counts: List[int] = []
    if cls == "standalone":
        edges, _ = ctx.graph(n)
        ops = v14.build_ops(n, edges)
        for start in range(0, len(ops), v14.MAX_BATCH):
            part = ops[start:start + v14.MAX_BATCH]
            bodies.append(encode(part))
            counts.append(len(part))
        record["graph_edges"] = len(edges)
    gids: List[str] = []
    server = PortServer(ctx.binary, work / "server.log", env, port)
    try:
        record["health_ns_first_start"] = server.wait_health(600)
        record["rss_empty_kib"] = steady_rss(server.proc.pid)
        first = create_graph(server, body)
        gids.append(first["id"])
        record["graph_resource"] = {k: first.get(k) for k in ("mode", "authority",
                                                              "persistence", "residency")}
        if cls == "standalone":
            c3_build(server, gids[:1], bodies, counts, threads=1)
        record["rss_one_graph_kib"] = steady_rss(server.proc.pid)
        record["probe_one_graph"] = run_probe(port, gids[:1], cls, n, p["c3_clients"],
                                              p["c3_probe_s"], seed)
        t = time.monotonic()
        rest, retries = c3_create(server, [body] * (count - 1))
        record["creation_retries"] = dict(retries)
        if cls == "standalone":
            c3_build(server, rest, bodies, counts)
        gids += rest
        record["setup_s"] = round(time.monotonic() - t, 1)
        time.sleep(2.0)
        rss = steady_rss(server.proc.pid)
        record["rss_kib"] = rss
        record["rss_per_graph_bytes"] = None if rss is None or record["rss_one_graph_kib"] is None \
            else (rss - record["rss_one_graph_kib"]) * 1024 / max(1, count - 1)
        record["cpu_s_after_setup"] = v14.cpu_seconds(server.proc.pid)
        record["probe"] = run_probe(port, gids, cls, n, p["c3_clients"], p["c3_probe_s"],
                                    seed + 1000)
        record["rss_after_probe_kib"] = steady_rss(server.proc.pid)
        record["catalog_bytes"] = catalog_bytes(data)
        record["data_dir"] = dir_bytes(data)
        record["listed"], record["listed_total"] = listed_own(server, gids)
    finally:
        server.stop()
    restart: Dict[str, Any] = {"measured": False}
    if cls == "empty":
        server = PortServer(ctx.binary, work / "server.log", env, port)
        try:
            restart = {"measured": True, "health_ns": server.wait_health(600),
                       "ready_ns": server.ready_ns(600)}
            sample = SeededRng(seed).sample(gids, min(C3_REJOIN_SAMPLE, len(gids)))
            restart["owned_sample"] = len(sample)
            restart["owned_ns"] = wait_owned(server, sample, 180.0 if etcd else 60.0)
            restart["rss_kib"] = steady_rss(server.proc.pid)
            restart["listed"], restart["listed_total"] = listed_own(server, gids)
            restart["catalog_bytes"] = catalog_bytes(data)
            if etcd:
                restart["delete_failures"] = delete_all(server, gids)
        finally:
            server.stop()
    else:
        restart["reason"] = ("standalone graphs are removed at a restart (docs/"
                             "cluster-deployment.md, Rolling restarts): no persisted class")
    record["restart"] = restart
    record["swap_after"] = swap_counters()
    delta = swap_delta(record["swap_before"], record["swap_after"])
    record["swap_delta"] = delta
    errors = record["probe"]["errors"] + record["probe_one_graph"]["errors"]
    if record["listed"] != count:
        errors += abs(record["listed"] - count)
    if restart.get("measured"):
        if restart.get("listed") != count:
            errors += abs(restart["listed"] - count)
        if restart.get("owned_ns") is None:
            errors += 1
    record["errors"] = errors
    rss_values = [v for v in (record.get("rss_kib"), record.get("rss_after_probe_kib"),
                              restart.get("rss_kib")) if v is not None]
    ready_s = None
    if restart.get("measured"):
        ends = [restart["ready_ns"]] + ([restart["owned_ns"]] if etcd and restart["owned_ns"]
                                        else [])
        ready_s = max(ends) / 1e9
    record["startup_s_for_safety"] = ready_s
    record["safety"] = c3_safety(delta, max(rss_values) * 1024 if rss_values else None,
                                 ready_s, record["probe"]["latency_ns"].get("p99"),
                                 record["probe_one_graph"]["latency_ns"].get("p99"), errors)
    ctx.emit(record)
    ctx.done(work)
    return record


def block_c3(ctx: Ctx, etcd: Optional[Dict[str, str]], skip_empty_over_limit: bool) -> None:
    p = ctx.prof
    for cls, steps in (("empty", p["c3_empty"]), ("standalone", p["c3_standalone"])):
        previous: Optional[Dict[str, Any]] = None
        for count in steps:
            if previous is not None and (cls == "standalone" or skip_empty_over_limit):
                predicted = c3_predicted_rss(previous["rss_one_graph_kib"],
                                             previous["rss_kib"], previous["graphs"], count)
                if predicted > C3_RSS_LIMIT:
                    ctx.emit({"block": "C3", "config": f"{cls}-{count}-cand-cluster_off",
                              "obs": 0, "arm": "cand", "class": cls, "graphs": count,
                              "cluster": False, "skipped": True,
                              "predicted_rss_bytes": predicted,
                              "reason": "previous step's RSS slope predicts more than 8 GiB"})
                    continue
            previous = c3_step(ctx, "cand", cls, count)
    c3_step(ctx, "ref", "empty", p["c3_ref_empty"])
    if etcd is None:
        ctx.emit({"block": "C3", "config": f"empty-{p['c3_cluster_empty']}-cand-cluster_on",
                  "obs": 0, "arm": "cand", "class": "empty", "graphs": p["c3_cluster_empty"],
                  "cluster": True, "skipped": True, "reason": "no --etcd given"})
    else:
        c3_step(ctx, "cand", "empty", p["c3_cluster_empty"], etcd)


# --- Main -------------------------------------------------------------------------------------

def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--server-bin", required=True, help="the candidate knotrel-server")
    parser.add_argument("--ref-server-bin", help="the v1.4.0 knotrel-server (reference arm)")
    parser.add_argument("--out", required=True)
    parser.add_argument("--blocks", default=",".join(BLOCKS))
    parser.add_argument("--engines", default="compact-bfs",
                        help="engines of D3-gate and P1-gate (plan: compact-bfs only)")
    parser.add_argument("--etcd", help="ENDPOINTS,CA,CERT,KEY of the one-member etcd for the "
                                       "C3 cluster-mode step")
    parser.add_argument("--etcd-wipe", action="store_true",
                        help="delete every key of that etcd before the C3 cluster step "
                             "(only on an etcd no one else uses)")
    parser.add_argument("--c3-skip-empty-over-limit", action="store_true",
                        help="also apply the 8 GiB predicted-RSS skip to the empty class")
    parser.add_argument("--deadline-epoch", type=float,
                        help="the window cap: no block starts after this Unix time")
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args(argv)
    profile = "smoke" if args.smoke else "full"
    blocks = args.blocks.split(",")
    if any(b not in BLOCKS for b in blocks) or len(set(blocks)) != len(blocks):
        parser.error(f"--blocks must be distinct names among {', '.join(BLOCKS)}")
    engines = args.engines.split(",")
    if not engines or any(e not in v14.ENGINES for e in engines) or len(set(engines)) != len(engines):
        parser.error(f"--engines must be distinct names among {', '.join(v14.ENGINES)}")
    v14.SELECTED_ENGINES[:] = [e for e in v14.ENGINES if e in engines]
    bins = {"cand": confined_executable(args.server_bin, "--server-bin")}
    if args.ref_server_bin:
        bins["ref"] = confined_executable(args.ref_server_bin, "--ref-server-bin")
    elif any(b in blocks for b in ("D-reg", "D3-gate", "D-reclaim", "C3")):
        parser.error("--ref-server-bin is required by D-reg, D3-gate, D-reclaim and C3")
    etcd = None
    if args.etcd:
        parts = args.etcd.split(",")
        if len(parts) != 4:
            parser.error("--etcd takes ENDPOINTS,CA,CERT,KEY (one endpoint)")
        etcd = {"endpoints": parts[0], "ca": parts[1], "cert": parts[2], "key": parts[3],
                "wipe": args.etcd_wipe}
    out = confined(args.out, "--out")
    out.mkdir(parents=True, exist_ok=False)
    shas = {arm: sha256(path) for arm, path in bins.items()}
    p = PROFILES[profile]
    record = {"schema": "v150q-storage-run-1", "preparatory": profile != "full",
              "profile": profile, "argv": sys.argv, "blocks": blocks,
              "engines": v14.SELECTED_ENGINES,
              "server_bins": {k: str(v) for k, v in bins.items()}, "server_sha256": shas,
              "sizes": p, "graph_seed": GRAPH_SEED, "oracle_seed": v14.ORACLE_SEED,
              "d3_p1_order_seed": v14.ORDER_SEED, "d3_writer_seed": v14.WRITER_SEED,
              "dreg_schedule_seed": DREG_SCHEDULE_SEED, "dreg_writer_seed": DREG_WRITER_SEED,
              "dreg_schedule": dreg_schedule(p["dreg_pairs"], p["dreg_warmup"]),
              "arm_order_seed": ARM_ORDER_SEED, "arm_order": arm_order(),
              "reclaim_writer_seed": RECLAIM_WRITER_SEED, "b_writer_seed": B_WRITER_SEED,
              "c3_seed": C3_SEED, "etcd": etcd,
              "a5": {"blocks": A5_BLOCKS, "retry_limit": v14.BUSY_RETRY_LIMIT,
                     "backoff_ms": v14.BUSY_BACKOFF_MS, "deadline_s": v14.BUSY_RETRY_DEADLINE_S},
              "host": n1.host(), "swap_start": swap_counters(),
              "free_gb": free_gb(out), "start": time.time()}
    (out / "record.json").write_text(json.dumps(record, indent=1, default=list) + "\n")
    state, cause, code = "complete", "all blocks ran", 0
    timings: Dict[str, float] = {}
    started = time.monotonic()
    functions: Dict[str, Callable[[Ctx], None]] = {
        "D-reg": block_dreg, "D3-gate": block_d3_gate, "D-reclaim": block_d_reclaim,
        "B-gate": block_b_gate, "P1-gate": block_p1_gate,
        "C3": lambda c: block_c3(c, etcd, args.c3_skip_empty_over_limit)}
    with (out / "raw.jsonl").open("w") as raw:
        ctx = Ctx(bins, shas, out, profile, raw)
        try:
            for block in BLOCKS:
                if block not in blocks:
                    continue
                if args.deadline_epoch is not None and time.time() >= args.deadline_epoch:
                    state, cause = "incomplete", f"cap: {block} and later blocks not run"
                    break
                if free_gb(out) < MIN_FREE_GB:
                    raise HostFailure(f"free disk {free_gb(out):.1f} GB < {MIN_FREE_GB} GB "
                                      f"before {block}")
                ctx.block = block
                ctx.failed_block = block
                t = time.monotonic()
                try:
                    v14.A5_ACTIVE[0] = block in A5_BLOCKS
                    functions[block](ctx)
                finally:
                    v14.A5_ACTIVE[0] = False
                ctx.failed_block = None
                timings[block] = round(time.monotonic() - t, 1)
                print(json.dumps({"block": block, "wall_s": timings[block]}), flush=True)
        except GateFailure as failure:
            state, cause, code = "failed", f"correctness gate: {failure}", 3
        except HostFailure as failure:
            state, cause, code = "nonconforming", f"host: {failure}", 4
        except InfrastructureFailure as failure:
            state, cause, code = "failed", f"infrastructure: {failure}", 1
        except KeyboardInterrupt:
            state, cause, code = "nonconforming", "interrupted", 1
        records = ctx.records
        failed_block = ctx.failed_block if state != "complete" else None
    (out / "status.json").write_text(json.dumps(
        {"state": state, "end_cause": cause, "failed_block": failed_block,
         "gate_failure": code == 3, "preparatory": profile != "full", "records": records,
         "block_wall_s": timings, "wall_s": round(time.monotonic() - started, 1),
         "swap_end": swap_counters(), "free_gb_end": free_gb(out), "end": time.time()},
        indent=1) + "\n")
    if state == "complete":
        shutil.rmtree(out / "work", ignore_errors=True)
    print(json.dumps({"state": state, "end_cause": cause, "out": str(out)}))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
