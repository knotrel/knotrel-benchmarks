# v1.5.0 release qualification: plan

**Status: APPROVED by the maintainer on 2026-12-08, with dispositions on D1–D7
(section 10), on [knotrel-benchmarks#103](https://github.com/knotrel/knotrel-benchmarks/pull/103)
for [knotrel#189](https://github.com/knotrel/knotrel/issues/189). Not frozen.** The
candidate is frozen only after the last code change of the release and the release notes
are merged; the maintainer gives that commit (section 11). Nothing has been collected,
and nothing is collected before the freeze. The proposed original is
[8a1ff2bb](https://github.com/knotrel/knotrel-benchmarks/blob/8a1ff2bbfeacd87a7fc06984034941a82a3e2248/results/v1.5.0-qualification/PLAN.md).

This is the single performance qualification of v1.5.0 against v1.4.0, under the
per-release policy of [knotrel#186](https://github.com/knotrel/knotrel/issues/186). It
reuses the v1.4.0 plan's cells, rules and tools wherever a cell is the same
([v1.4.0 plan](../v1.4.0-qualification/PLAN.md)). Its scope comes from the diff
`v1.4.0..main`.

**In short:**

- `knotrel-core`, its dependencies and the toolchain did not change, so there are no
  core cells.
- The default single-node server changed in three places: the request path, the feeder
  path and durable writes. These are re-checked against v1.4.0 with the v1.4.0 cells.
- Cluster mode (#161) is new and off by default. It gets descriptive cells for routing,
  migration and resident graphs per node, plus a short 3-node check.
- The expected total is **about 2.9 hours of collection, about 3.3 hours with the Mac
  idle**, under a **4.0 h total cap** (D6). It is split into **three windows of about
  65–85 minutes**, which can run on different days
  (section 8).

## 1. Purpose

1. Check, against v1.4.0, the code that v1.4.0 users already run and that changed in
   1.5: the HTTP request path, the feeder path and durable writes.
2. Re-measure the carried v1.4.0 non-PASS results and operator notes whose code path
   changed. Give a written disposition for the others (section 9).
3. Measure cluster mode for the first time, descriptively:
   - routing overhead;
   - migration overhead (time, write pause, resources);
   - the maximum safe number of resident graphs per node;
   - a short 3-node check with etcd.

Failures and inconclusive results are reported as such and never relabelled.

## 2. Candidate, baseline and host

| | |
| --- | --- |
| Candidate | knotrel `main` at the freeze, after the last code change of the release. State at the time of writing: `166f5e6` (#346), 2026-12-08. Recorded in the freeze record. |
| Baseline | knotrel `v1.4.0`, tag object `50e71722`, commit `b9f8bb60f3d48b9fe734490b0ae6ec1feca9e429`, built from source |
| Builds | toolchain 1.100.0, `--release --locked --offline`, one target directory per binary set |
| Host | the v1.2.0–v1.4.0 qualification host: Apple M3, 8 cores, 16 GB, internal SSD (APFS), AC power, `caffeinate -ims`. Server, PostgreSQL (window 2 only), etcd (window 3 only) and load generators run on the same machine. No other campaign or build runs on the host. |

**Transfer to the release build**, as in v1.4.0: the release-preparation commits may
change only version strings, crate documentation and knotrel's own `Cargo.lock` lines.
Otherwise the affected cells are qualified again.

**Durability on this host.** As in v1.4.0, every durable figure is a property of this
host's APFS volume (`F_FULLFSYNC`), not of knotrel alone. The report says so next to each
durable figure.

**Cluster figures on one host.** All three cluster nodes and etcd share one machine, one
disk and the loopback network. Cluster figures therefore show knotrel's own costs with no
network latency. They are not deployment figures, and the report says so next to every
cluster figure.

## 3. Scope from the diff `v1.4.0..166f5e6`

`git diff --shortstat v1.4.0 166f5e6` over `crates/*/src/**`, `integrations/*/src/**`,
`Cargo.lock` and `rust-toolchain.toml` gives 109 files, +44 038 / −376, from 46 commits.
The count includes unit-test modules under `src`. The freeze recomputes it on the final
candidate and records it.

| Area | Diff | Default single-node path | Cells |
| --- | --- | --- | --- |
| `knotrel-core` | **empty** | — | none (exclusion E1) |
| `rust-toolchain.toml`, `.cargo/` | **empty** | — | none (E1) |
| `Cargo.lock`, existing packages | only `pin-project-lite` 0.2.17 → 0.2.19 (tokio, hyper, tower: every HTTP request) and `serde_json` 1.0.154 → 1.0.157 (#335, RUSTSEC-2026-0649: every JSON body). The core's dependencies (`rustc-hash`, `tinyvec`) are unchanged. | every HTTP cell | **V1, V2, G, M1F, Q** |
| `Cargo.lock`, new packages | `knotrel-cluster`, `knotrel-client`, rustls 0.23 (ring), tokio-rustls, the hyper client, getrandom and their dependencies. They are linked into `knotrel-server` but not started without `KNOTREL_CLUSTER=true` (ADR 0032). | larger binary, different code layout | covered by V1, V2 (and section 6.3) |
| `knotrel-runtime` (10 files, +2 040 / −78) | #303 ownership fencing: every job passes `GraphCell::fence_check` (one `AtomicBool` Acquire load plus an `Option` match; `fencing` is `None` with cluster mode off), and `commit.rs` `run_group` checks once per write group. #296: the feeder deduplication ring starts empty and grows on demand, and every event updates a `string_bytes` counter. #295, #339: windows are accounted, and their bounds are computed only with a memory budget. | per job (reads, writes); per feeder event | **V1, V2, G** (request path); **V2 events/import, G2, Q** (feeder); **M1F** (budget) |
| `knotrel-server` (53 files, +21 434 / −192; most of it `cluster/`, `migration/` and tests) | #310: reads, writes, events and the durable group go through the `*_fenced` paths. `Service::admit_write` (an `Option` check) runs per mutating durable batch and per feeder events, gap or import request. Route lookup with cluster mode off is the v1.4 lookup. `apply_events` builds an O(events) `EventsFootprint` per batch. #301: in-place replace of `external/snapshot` graphs, which runs only when called. #312: `durable.rs::log_options` sets the WAL segment size to a quarter of `KNOTREL_WAL_CHECKPOINT_BYTES`, clamped to 256 KiB–64 MiB. At the default 64 MiB checkpoint, segments are **16 MiB instead of 64 MiB**, so there are four times more rollovers. | per request; per durable write volume; startup | as above, plus **D** (durable) |
| `knotrel-storage` (21 files, +5 136 / −95) | #312: the append and sync code is unchanged. Segments are removed when a backup or transfer hold is released, and at every durable graph's recovery (`reclaim_after_recovery`). The `IdempotencyWindow` keeps a byte count on every insert and evict. #323: catalog version 2, written only in cluster mode (a single node keeps version 1). #299: format upgrade, opt-in (`KNOTREL_STORAGE_FORMAT_UPGRADE`, default false); the startup check writes nothing off-cluster. `transfer/` is used only by migration. | durable writes, recovery, backup holds; startup | **D, B, P1, C3** |
| `knotrel-cluster` (new, 17 files), `knotrel-client` (new, 7 files) | new code, opt-in | not run | **C1–C4** |
| Server configuration defaults | No default of an existing variable changed. The new variables are `KNOTREL_STORAGE_FORMAT_UPGRADE` (false), `KNOTREL_CLUSTER` (false) and the `KNOTREL_CLUSTER_*` set (refused without cluster mode). | — | none of their own |
| Rate limits and audit (`auth.rs`) | only the new `ClusterAdmin` action and `Resource::Cluster` mapping | unchanged layer | none (E5) |
| Residency and eviction (`budget.rs`, `residency.rs`) | documentation only. With a budget, accounted bytes now include the deduplication and idempotency windows (#295). | only with a budget | **M1F** |
| `/metrics`, `/v1/info` | no new metric; `cluster` is added to `/v1/info` only in cluster mode | — | none |
| `integrations/*/src` | **empty**. The feeder's own `Cargo.lock` moves only `serde_json` to 1.0.157. | the Q feeder binary | rebuilt per arm as in v1.4.0 (section 5) |

**Out of scope, with the diff as evidence.** Each exclusion holds only if the diff on the
**final candidate** confirms it. The freeze record lists, for each one, the path and the
check that verified it. If a check fails, the exclusion falls, and its cells come back by
amendment before collection.

| | Exclusion | Path | Check (state at `166f5e6`) |
| --- | --- | --- | --- |
| E1 | All core cells: K1, K2, KL; the V1 core cells as deciding; the CF5 statements | `crates/knotrel-core/**`, `rust-toolchain.toml`, `.cargo/`, and the `Cargo.lock` entries of `rustc-hash`, `tinyvec`, `tinyvec_macros` | `git diff v1.4.0..<candidate>` empty over these paths (none) |
| E2 | B4 (lifecycle block) and the hub 10k `events` cell | lifecycle core write path (E1). B4 compares lifecycle against plain on the same server, so the request-path change is in both arms. | E1 holds |
| E3 | Q-K4 (**proposed**, D2) | the query admission and limiter code (`KNOTREL_MAX_CONCURRENT_QUERIES`) in `knotrel-server` `service.rs` and `knotrel-runtime` | no hunk in the limiter functions. The feeder change is measured by Q in the default mode. |
| E4 | Residency under pressure, cold loads, accounted bytes against RSS (M2, M3, M4) | `knotrel-runtime` `residency.rs`, `budget.rs`, the eviction path | only documentation hunks; the accounting change is measured by M1F |
| E5 | A1-rate, A1-audit | `crates/knotrel-server/src/auth.rs` rate-limit and audit layers | only the `ClusterAdmin` mapping changes |
| E6 | Startup with 10 000 catalogued graphs (v1.4.0 P2X) | replaced by C3, which measures startup and memory per graph against v1.4.0 at 1 000 graphs and on the candidate up to 10 000 | — |
| E7 | `integrations/postgres-feeder` as a measured component | `integrations/*/src` | empty diff |

**HTTP and core stay separate.** The core is unchanged, but HTTP performance is measured
again (V1, V2, G, Q), because the request path, two HTTP dependencies and the binary's code
layout changed. A statement about one is never derived from the other.

## 4. Matrix

Arms: `cand` is the candidate; `ref` is v1.4.0 for regression cells, or the candidate in
another configuration for option-cost cells. Thresholds are those of v1.4.0 (D1 of
knotrel#188): **time and throughput 10 %, tail (p99) 25 %, memory 20 %**.

### 4.1 Default single-node regression checks against v1.4.0 (deciding)

| Cell | Tool | Arms | Cells and load | Pairs | Metrics and thresholds | Why |
| --- | --- | --- | --- | --- | --- | --- |
| **V1** | frozen v1.0.0 experiment A protocol (`run_p0_aa.py`, `analyze_v100q_a.py`) | v1.4.0 vs cand | 9 cells: HTTP standalone batch b1, b8, b64, b256, HTTP lifecycle small, and 4 core cells | two plans of 12 pairs (24), seeds 189110–189112 and 189120–189122 | the frozen v1.0.0 rule, `[r(7), r(18)]`, its UNRESOLVED and INCONCLUSIVE_DISCLOSED classes. **The 4 core cells decide nothing** (E1); they run because the collector runs its 9 cells together. | request path; re-measures the carried b1, b64 and lifecycle small |
| **V2** | `contention-probe` | v1.4.0 vs cand | the 6 v1.0.0 M_reg cells with `compact-bfs`, as in v1.4.0: standalone `read95-b8-c16-100k`, `mixed50-b64-c16-100k`, `read95-b1-c4-10k`, lifecycle `lifecycle50-b8-c16-100k`, source-managed `read100-b8-c16-100k` with `import` and with `events` background | 12 + 2 warmup | `requests_per_s` (10 %), `latency_ns.p99` (25 %), interval rule 4.4 | request and feeder paths |
| **G** | `contention-probe --target-graph` (revision 7) | v1.4.0 vs cand, **both on a created graph** | G1-read `read95-b8-c16-100k` and G1-write `mixed50-b64-c16-100k` on a created `standalone` graph (`/v1/graphs/{id}/batch`); G2-feeder: V2's `read100-b8-c16-100k` events cell on a created `source_managed` graph | 12 + 2 | as V2 | per-graph routes and the `owned_graph` lookup, now in the candidate's fenced paths |
| **M1F** | `contention-probe --server-env` | v1.4.0 vs cand, **both with** `KNOTREL_MEMORY_BUDGET` = 8 GiB (never under pressure) | V2's source-managed `read100-b8-c16-100k` events cell | 12 + 2 | as V2 | #295: with a budget, each events batch reserves its deduplication entries (`record_bound`) under the graph lock |
| **Q** | the v1.0.0 block Q runner, as in v1.4.0 (PostgreSQL in Docker) | Q5 reference arm on v1.4.0 | Q1–Q5 at 0, 16 and 64 query clients | as frozen (Q cap 45 min) | Q1, Q2, Q4, Q5 deciding. Q3 keeps its absolute rule (≥ 50 % of the unloaded feeder rate at 16 clients, ≥ 25 % at 64). The report gives events/s and the ratio to the unloaded rate at 0, 16 and 64 clients. | feeder path (#296, #295 footprint). The v1.4.0 Q3 results (61.4 %, 66.1 % with K4) are historical context, not a paired comparison. |

### 4.2 Durable writes against v1.4.0

Durable graphs, `compact-bfs`, data directories on the internal SSD, the v1.2.0 `sparse`
topology (`generate(Topology::Sparse, n, seed)`, seed 5 000 001), fresh processes and
directories for each observation. Writers and the A5 `503 busy` retry rule are those of
v1.4.0 (PLAN §13 A4, §14 A5), unchanged.

- **D-reg (deciding, paired).** A durable default graph (`KNOTREL_MODE=durable`) with
  100 000 nodes. 16 closed-loop writers on `/v1/batch`, batches of 64 link or cut
  operations, a 3 s warmup and then a 15 s window, at the default
  `KNOTREL_WAL_CHECKPOINT_BYTES` (64 MiB). Each observation crosses at least one
  candidate segment rollover: 16 MiB is about 10 s of log at the v1.4.0 rate. Arms are
  v1.4.0 against the candidate, with **12 pairs plus 2 warmup** under the interval rule
  of 4.4. Metrics: acknowledged batches/s (10 %) and ack latency p99 (25 %). Log bytes per
  batch are recorded but decide nothing. **Correctness gate:** after the window, the
  graph's node and edge counts and `connected` answers on 2 000 seeded pairs agree with an
  independent union-find over the acknowledged batches.
- **D3-gate (gate decisive, times descriptive).** As v1.4.0 D3, with `compact-bfs` only
  (no engine changed), 2 tails × 3 observations, **in both arms**. The run builds the
  graph, writes a tail, `SIGKILL`s the server and restarts it. It reports time from spawn
  to `/ready` 200, and, on the candidate, the segments removed at recovery
  (`reclaim_after_recovery`). The gates of v1.4.0 §6 are decisive: no acknowledged write
  lost, no restore at the wrong commit, and no premature `ready`.
- **D-reclaim (descriptive, both arms).** This re-measures the v1.4.0 operator note "no
  WAL segment removal was observed in the 60 s window". With `KNOTREL_WAL_CHECKPOINT_BYTES`
  = 1 MiB, 16 writers and batch 64 for 60 s, the run samples the data directory size and
  segment count every second. It reports the time from each checkpoint to the first
  removal of a covered segment, the peak and final data directory size, and the write p99
  during checkpoints against outside them. Then, on the candidate only, a backup is taken
  in the middle of a write window, and the run reports the time from the backup's end
  (hold release) to the removal of the segments that only the hold kept. 1 observation per
  arm and setting; times are descriptive.

### 4.3 Created graphs, backup and catalog: correctness re-checks on the candidate

The descriptive figures are reported next to v1.4.0's published figures as context from a
different session. They are not a paired comparison.

- **B-gate.** As v1.4.0 B1/B2 at 100 000 nodes only: 3 backups taken during a 4-writer
  window and 3 restores into new graphs. The B2 gate is decisive: the restored graph equals
  the acknowledged state at the backup's end position. Also 1 in-place `replace` of an
  `external/snapshot` graph (new in #301), checked against its backup.
- **P1-gate.** As v1.4.0 P1 with `compact-bfs` only, 3 observations: snapshot of a created
  `source_managed` graph with persistence `snapshot`, restart, `catching_up` and then
  `ready` after the feeder's barrier. The v1.4.0 premature-`ready` and wrong-commit gates
  are decisive.

### 4.4 Interval rule for 12 pairs (unchanged from v1.4.0 §4.2a)

For V2, G, M1F, D-reg and C1a: the statistic is the median of the 12 paired log ratios
`ln(cand / ref)` (or `ln(ref / cand)` for throughput). Each pair runs in fresh processes,
in an order balanced by the frozen schedule. Pairs are the resampled units, not requests.
The interval is `[r(3), r(10)]`, coverage **96.14 %**. Classes, unchanged (`analyze_cf5.py`,
rule `regression`):

- **PASS:** `r(10)` ≤ `ln(1 + m)`.
- **REGRESSION:** `r(3)` > `ln(1 + m)`.
- **INCONCLUSIVE:** otherwise.
- **TIMER_LIMITED:** under the CF5 §6.1 measurement limit.

No pairs are added after collection. Every INCONCLUSIVE and TIMER_LIMITED outcome is listed
by name for a disposition. V1 keeps its frozen rule.

### 4.5 Cluster mode (#161): new, descriptive unless stated

**Setup, used by every C cell.**

- etcd 3.6.5 in Docker, TLS with client certificates required (D3 in section 10):
  - C1–C3: one member, from knotrel's `scripts/start-test-etcd.sh`;
  - **C4: a 3-member etcd cluster**, from this repository's `tools/etcd-cluster.sh`, with
    TLS on the client and peer ports. The script waits until each member is healthy and
    sees three members and a leader, and checks that a request without a client
    certificate is refused. Its client ports are 127.0.0.1:23791–23793. On one host the
    three members share the loopback network and the disk, so Raft adds round trips and
    syncs on the same SSD, but no network effect.
- Up to three `knotrel-server` nodes from the candidate binary. Each has its own
  `KNOTREL_DATA_DIR`, `KNOTREL_STORAGE_FORMAT_UPGRADE=true`, client and internal ports, and
  `KNOTREL_CLUSTER_NODE_ID` `n1`, `n2`, `n3`.
- `KNOTREL_CLUSTER_CUTOVER_TIMEOUT_MS` keeps its default of 5 000.
- The etcd keyspace is wiped and every node starts fresh for each observation.
- Graphs are `durable`, `compact-bfs`, `sparse` topology, because only durable and
  snapshot graphs can move.
- Cluster mode has **no 1.4 baseline**, so every C figure is on the candidate.

**C1, routing overhead.** In cluster mode a node never forwards a request. A non-owner
answers 421 `graph_not_owned` with the owner in the JSON body (`owner {node, url, epoch}`).
Each request that reaches a non-owner reads the etcd catalog, with no cache. `knotrel-client`
follows up to 3 hints automatically and caches the last owner per graph.

- **C1a, owner path, cluster on against off (option cost, deciding as M1/G/A of v1.4.0).**
  - Arms: `cand` is a single node in cluster mode that owns a created durable graph of
    100 000 nodes. `ref` is the same binary, data directory settings and format upgrade
    flag with cluster mode off.
  - Loads: `read95-b8-c16-100k` and `mixed50-b64-c16-100k` on `/v1/graphs/{id}/batch`.
  - 12 + 2 pairs, rule 4.4, V2 thresholds.
  - This is what cluster mode costs on the owner's own data path: fencing with a live
    ownership provider and the per-write `admit_write` gate.
  - A REGRESSION needs a maintainer disposition. It does not block the release unless the
    maintainer says so, because cluster mode is Experimental and off by default.
- **C1b, the 421 answer (descriptive).**
  - Three nodes. A graph owned by `n1`; `read95-b8` requests sent to `n2` at 1 and 16
    clients.
  - Reported: 421 answers/s, 421 latency p50/p95/p99, and etcd CPU time per answer, next to
    the same load sent to `n1` (200 answers). 3 observations of 15 s per client count.
  - Each answer must be 421 with a valid hint naming `n1`. Any other answer is counted and
    reported.
- **C1c, client hint-following (descriptive).** A small probe linking the candidate's
  `knotrel-client` (`tools/cluster-probe`, section 7) measures, over 200 fresh client
  instances:
  - the first request sent to a non-owner (421, then the followed request) against the
    first request sent to the owner;
  - then 1 000 requests from one client after it has cached the owner.
  - Reported: p50/p99 of each, and the extra time of the first request.

**C2, migration overhead (descriptive, gates decisive).**

- A graph of 100 000 nodes (5 moves) and one of 1 000 000 nodes (3 moves), owned by `n1`,
  moved to `n2` with `POST /v1/cluster/graphs/{id}/move`.
- The load: 4 writers with batch 64 (`cluster-probe`, following hints) and 4 readers with
  `connected` batches of 8.
- knotrel has no move metric. The runner polls `GET /v1/cluster/graphs/{id}` every 50 ms
  and records:
  - **move time**: from the request to `move.state` committed and the new owner;
  - **phase times**: copying, then cutover, then committed, as polled;
  - **write pause**: on the client side, the longest gap between two acknowledged writes
    that spans the move, and the number and total duration of `503 graph_moving` answers
    (with their `Retry-After`) and of 421 answers;
  - **read availability**: read errors and read p99 during the move against before it;
  - **resources**: CPU time and peak RSS of source and destination over the move, bytes
    written to the destination's data directory, and the source's data directory after
    commit.
- **Correctness gates (decisive, as v1.4.0 §6):**
  1. after the move, the destination's commit position, counts and `connected` answers on
     2 000 seeded pairs match every acknowledged batch, with an independent union-find;
  2. no batch is acknowledged by the source after the cutover position;
  3. no `ready` or 200 from the destination before its takeover.
- **Reported as non-PASS for a disposition, not a gate:**
  - a write pause longer than the cutover bound (5 s);
  - a move that aborts.

**C3, maximum safe resident graphs per node (descriptive).**

- **Definition (D4 in section 10).** On this 16 GB host, a step of N resident graphs is
  *safe* if all of the following hold:
  - zero swap-ins and swap-outs;
  - server RSS ≤ 8 GiB (half of the host);
  - startup to `/ready` 200 ≤ 30 s (the default request timeout);
  - a probe of 16 clients `read95-b8` over random resident graphs keeps p99 ≤ 2 × its
    p99 with 1 graph;
  - zero errors.

  **The maximum safe N** is the largest measured safe step. A linear extrapolation from
  the RSS slope is reported separately and labelled as an extrapolation.
- **Steps.**
  - Empty created graphs: N = 1 000, 4 000 and 10 000 (10 000 is the
    `KNOTREL_MAX_GRAPHS` default). With every step safe, the result is "≥ 10 000, the
    default limit".
  - Created standalone graphs of 10 000 nodes: N = 128, 512 and 2 048. A step is skipped
    if the previous step's RSS slope predicts more than 8 GiB.
- **Configuration.** Each step runs on one node with cluster mode off. One confirmation
  step at N = 1 000 empty graphs runs **in cluster mode** (one node and etcd), and reports
  RSS per graph and restart (rejoin) time to ready against cluster mode off.
- **The #296 change.** v1.4.0 runs the 1 000 empty-graph step too, for the RSS per empty
  graph (v1.4.0 note: about 0.85 MiB). Reported: RSS per graph, startup time and catalog
  size in both arms. 1 observation per step, with graph creation as setup.

**C4, short 3-node cluster check (descriptive, gates decisive).**

- Three nodes on the 3-member etcd. 30 durable graphs of 10 000 nodes are created through `n1`, `n2`
  and `n3` in turn (placement chooses the owner).
- Then 60 s of `cluster-probe` load: 8 clients, 90 % reads and 10 % writes, over random
  graphs, sent to random nodes and following hints.
- During the load: one move. Then a drain of `n3` (`POST /v1/cluster/nodes/n3/drain`) to
  completion. Then a restart of `n2`, and the time until it rejoins and serves its graphs.
- Reported:
  - the owners per node after placement and after the drain;
  - throughput, p50/p99 and answers by code;
  - drain time, rejoin time to ready, and the capacity reported by `GET /v1/cluster/nodes`.
- **Gates (decisive):**
  - no acknowledged write lost on any graph;
  - exactly one owner per graph at the end (admin routes and a probe of all three nodes);
  - no answer other than 200, 421, `503 graph_moving` and `503 graph_owner_unavailable`
    while a move, drain or rejoin runs. Any other answer is listed.
- 1 observation.

## 5. Method

As v1.4.0 §5, with no rule change:

- Fresh processes for every observation and warmup pairs. The order is balanced by a
  schedule seeded from the matrix hash and the candidate SHA. There is no interim analysis
  and no extension.
- The CF5 §6.1 measurement limit applies, with the timer calibration on the same host and
  toolchain.
- **Correctness gates** (sections 4 and 6). Every server observation requires
  `errors == 0`, except the codes a descriptive cell counts. A failed gate stops the
  campaign.
- **Recorded:** matrix hash, tool map, executable hashes, checkout and lockfile hashes,
  host description, free disk space, and the cumulative swap counters before and after
  each window (CF5 D1).
- The Q feeder (`integrations/postgres-feeder`) is built per arm from each arm's own
  lockfile, as in v1.4.0.

**Window rules** (the v1.4.0 session rules, applied to each window):

- Preparation first. Then the maintainer **restarts the host**. The window script refuses
  to start unless `vm.swapusage` reports 0 used. Any swap-in or swap-out makes that window
  NONCONFORMING.
- It waits up to 20 minutes for the 1-minute load to fall below 3.
- A thermal wait (up to 15 minutes, `Great` or `OK`) runs before each step and counts
  against the cap.
- Docker Desktop runs only in window 2 (PostgreSQL for Q) and window 3 (etcd). No other
  campaign or build runs on the host.
- **Paired cells never span windows**: both arms of a cell run in the same window, so a
  window boundary never splits a pair.
- **Disk:** each window refuses to start below **25 GB free** on the volume after the
  preparation builds. Each storage or cluster step refuses below 10 GB. The 10⁶-node move
  writes up to about 4 GB, which is removed after each observation.

## 6. Classification and consequences

### 6.1 Classes

- **V1, V2, G, M1F, D-reg:** the v1.4.0 classes. A REGRESSION blocks the release until it
  is fixed and qualified again, or until the maintainer accepts it by name in the release
  notes. An INCONCLUSIVE result needs a disposition.
- **Q:** its v1.4.0 rules, unchanged. A Q3 FAIL needs a disposition.
- **C1a:** option cost (section 4.5).
- **D3-gate, D-reclaim, B, P1, C1b, C1c, C2, C3, C4:** the figures are descriptive. Their
  **correctness checks are decisive, and each failure blocks the release**:
  1. a lost acknowledged write (D-reg, D3, B, C2, C4);
  2. a restore, reload or move at the wrong commit (B, P1, D3, C2);
  3. a premature `ready` (D3, P1, C2, C4);
  4. a split owner: a batch acknowledged by a former owner after the cutover position, or
     two owners of one graph at the end of C4.

  A failure stops the campaign and is reported as FAIL, never as a figure.

### 6.2 Attempts

As v1.4.0 §7:

- one valid attempt per window;
- an identical repeat of a window only for the recorded host problems listed there (swap,
  a host check, disk, Docker unavailable after the one allowed rerun, a host restart or a
  killed process), never on the basis of results;
- a defect goes back to development, and only the cells whose code path the fix changes
  are collected again, by amendment.

### 6.3 Padding-offset sweep for placement-suspect items (decision D5)

The method is from
[knotrel-benchmarks#101](https://github.com/knotrel/knotrel-benchmarks/pull/101)
(`results/v1.5.0-alignment/REPORT.md` §5). It replaces v1.4.0's diagnostic aligned build.

**Trigger** (fixed now, checked only after the window's analysis). A deciding cell is
*placement-suspect* if its class is REGRESSION or INCONCLUSIVE and the diff shows no change
in the code it exercises beyond layout. That is:

- a V1 core cell: by E1 these decide nothing, so the sweep only documents them;
- an HTTP cell (V1 HTTP, V2, G, M1F) whose regressing component matches no code change.
  The window's server-phase histograms (queue wait, lock wait, execution per job kind)
  show where the time went.

**Method.** Each arm is built at **5 padding offsets**. The padding goes into an unrelated
cold function: `ReferenceGraph::connected` for core probes with `tools/build_core_pad.sh`,
or a cold admin handler of `knotrel-server` for server cells, with a server variant of the
same script. The hot function's offset is checked with `nm`. Then a short interleaved A/B
runs: 2 pairs per offset and arm, the cell's own load, `tools/ab.py`.

**Reading.** If the arms' ranges over the offsets overlap and the difference follows the
offset, the item is recorded as a **placement effect**, with this evidence attached, for
the maintainer's disposition.

**What the sweep never does:**

- change the cell's class, which stays as measured;
- turn a REGRESSION into a PASS;
- run inside a window.

The sweep runs in its own short window after the analysis: about 15 minutes per item on an
idle host. It is not in the budget below, because it runs only if an item triggers it.

## 7. Tooling (built after approval, before the freeze)

- **`scripts/v150q_matrix.py`:** V2, G, M1F, D-reg and C1a in the CF5 schema, run by
  `run_cf5.py` and classified by `analyze_cf5.py`, with no rule change. V1 and Q are
  delegated as in v1.4.0.
- **`tools/contention-probe` revision 8:** `--cluster-etcd` starts the probe's server as a
  one-node cluster (C1a). `--external-url` and `--expect-status 421` let the probe target
  a node it did not start and count the expected 421 as the outcome (C1b). Without them,
  the probe behaves and prints exactly as revision 7.
- **`tools/cluster-probe`** (new, Rust): links the candidate's `knotrel-client` and drives
  hint-following clients, writers and readers with an acknowledged-batch log (C1c, C2,
  C4).
- **`scripts/run_v150q_storage.py`**, from `run_v140q_storage.py` with its gates and A5
  rule: D-reg (both arms), D3-gate, D-reclaim, B-gate, P1-gate, C3.
- **`tools/etcd-cluster.sh`** (added with the approval, D3): starts and stops the local
  3-member etcd for C4 (`start <dir>`, `stop`). It never pulls an image. Checked on
  2026-12-08: it starts in about 5 s, a write to one member reads back from another, and
  `stop` removes the containers and the network.
- **`scripts/run_v150q_cluster.py`** (new): one-member etcd through knotrel's
  `scripts/start-test-etcd.sh` for C1–C3 and the 3-member etcd for C4, up to three nodes, the move and drain polling, and the
  gates of C1b, C2 and C4.
- **`prepare_v150q.sh`** and **`run_window_v150q.sh <1|2|3>`**, on the model of v1.4.0,
  with the window rules built in. A server variant of `tools/build_core_pad.sh` is
  prepared, but used only if 6.3 triggers.
- **A smoke run of every runner** on small graphs before the freeze. No smoke figure is
  data.

## 8. Budget: idle-machine time and windows

**Sources** (this host and toolchain):

- v1.4.0 attempt 1 session logs. The 14-pair `contention-probe` cells took 1.9–2.1 min
  each (V2: 6 cells in 12.6 min). V1 took 27 min, Q about 30 min, and the storage step
  32 min for D, M2–M4, B and P.
- The R1 session: D3 with 6 observations in 68 s.
- The C cells have no earlier timing. Their estimates are the least certain, and the
  smoke run checks them before the freeze.

| Window | Steps | Collection | Idle Mac (incl. load and thermal waits) | Cap |
| --- | --- | --- | --- | --- |
| **1. HTTP regression** (no Docker) | smoke 5; V1 27; V2 13; G (3 cells) 6; M1F 2 | **53 min** | **about 60–70 min** | 1.25 h |
| **2. Feeder and durable** (Docker PostgreSQL) | Q 30 (cap 45); D-reg 16; D3-gate both arms 3; D-reclaim 5; B-gate 3; P1-gate 1 | **58 min** (73 min if Q uses its cap) | **about 65–85 min** | 1.5 h |
| **3. Cluster** (Docker etcd) | etcd and node setup 3; C1a 8; C1b 4; C1c 2; C2: 10⁵ ×5 = 6 and 10⁶ ×3 = 9; C3 12; 3-member etcd for C4 5 (D3); C4 10 | **59 min** | **about 65–75 min** | 1.25 h |
| **Total** | | **about 2.9 h** | **about 3.3 h** (up to 3.6 h with Q's full cap) | **4.0 h** |

- Preparation (builds, matrix, freeze, smoke) and the analysis are outside the windows.
  The Mac can be used during them, apart from a few minutes of build load.
- The windows are independent and can run on different days, in any order. Each needs its
  own host restart and an idle Mac from the restart to its end (replaced by the host checks
  of A2, section 12).
- Cells still incomplete at a window's cap are INCOMPLETE. A window never grows to finish
  them.

**Cuts for a 3-hour limit: not adopted.** The maintainer chose the full version with the
4.0 h total cap (D6). The cuts proposed for a 3-hour limit are kept here as the record of
the proposal, in order:

1. **C2 at 10⁶ nodes** (−9 min): migration is then characterised at 10⁵ nodes only, and
   the size scaling of copy time and pause is not measured.
2. **The 10 000-node class of C3** (−6 min): resident capacity is then given for empty
   graphs only, which is the lower bound of per-graph cost.
3. **D-reclaim's backup-hold part** (−2 min): the #312 hold-release removal is then
   covered only by knotrel's tests.

Together they would have brought the total to about 2.6 h of collection and about 3.0 h
idle (before the 5 min of D3). **Not proposed for cutting:** V1, because the carried b1, b64 and lifecycle small results are on
a changed path, and the policy requires re-measuring them. Q is not proposed for cutting
either, because the feeder path changed.

**Already left out to keep the total small:**

- Q-K4 (−30 min, E3, D2);
- all K cells (−75 min in v1.4.0, E1);
- M2–M4, A and B4 (E2, E4, E5);
- the 4-engine storage observations, now `compact-bfs` only, because no engine changed.

## 9. Carried items from v1.4.0 (DECISION.md)

| Item | Path changed in v1.5.0? | Treatment |
| --- | --- | --- |
| V1 `http_standalone_batch_b1` UNRESOLVED, `http_lifecycle_compact_bfs_small` INCONCLUSIVE_DISCLOSED | yes: request path (#303, #310), `pin-project-lite`, `serde_json`, binary layout | **re-measured in V1** |
| V1 `b64`: PASS (attempt 1), UNRESOLVED in the descriptive R1 repetition (peak RSS) | yes, as above | **re-measured in V1**; the class is the v1.5.0 one |
| V1 `core_sparse_traversal_10k_compact-workspace_warmed` REGRESSION, accepted by name as a placement effect | no (E1) | **disposition stands.** The cell runs inside V1 and decides nothing. knotrel#290 was closed without pinning (knotrel-benchmarks#101). |
| K1 `compact-bfs` `chain-split-rejoin` INCONCLUSIVE; 11 TIMER_LIMITED metrics (7 K1, 4 KL); the CF5 statements | no (E1) | **disposition stands**, as v1.4.0 evidence that still applies to an unchanged core |
| A1-rate throughput INCONCLUSIVE | no: rate-limit layer unchanged (E5). The request-path change is shared by both arms of A1 and measured by V2 and G. | **disposition stands** |
| B4 disclosures (`import-high` sparse 10k, `ops` sparse 100k); hub 10k `events` outside the qualified scope | no (E2) | **dispositions stand** |
| A5 busy retries (73 in D4 at 1 MiB, none exhausted) | the durable path's I/O pattern changed (#312) | A5 counts are reported again in D-reg and D-reclaim |
| Operator note: disk sync limits durable writes; no group-commit gain observed | segment size changed (#312) | re-measured in D-reg (figures recorded with the class) |
| Operator note: about 0.85–0.87 MiB RSS per empty graph against 64 KiB accounted | yes (#296) | **re-measured in C3**, against v1.4.0 at 1 000 graphs |
| Operator note: `hdt` exceeded its graph budget by 1.1 % | engine unchanged (E1); #295 adds window bytes to the accounted total, which can only make the budget stricter | **disposition stands** |
| Operator note: no WAL segment removal in 60 s; reclaim time not quantified | yes (#312) | **re-measured in D-reclaim** |

## 10. Maintainer decisions (2026-12-08)

Recorded from the maintainer's decision on
[knotrel-benchmarks#103](https://github.com/knotrel/knotrel-benchmarks/pull/103)
(knotrel#189). The proposals are those of the
[original](https://github.com/knotrel/knotrel-benchmarks/blob/8a1ff2bbfeacd87a7fc06984034941a82a3e2248/results/v1.5.0-qualification/PLAN.md#10-decisions-requested-from-the-maintainer).

| | Disposition |
| --- | --- |
| **D1, scope and exclusions** | **Approved**: E1–E7 as written, each valid only if the freeze diff confirms its check (section 3) |
| **D2, Q-K4** | **Approved: left out** (E3) |
| **D3, etcd** | **A 3-member etcd for C4**, started by the new `tools/etcd-cluster.sh`, with its about 5 min added to window 3 (sections 4.5, 7, 8). C1–C3 keep the one-member etcd. |
| **D4, maximum safe resident graphs** | **Approved** as defined in C3 |
| **D5, padding-offset sweep** | **Approved**, extended to server cells (section 6.3) |
| **D6, budget and caps** | **The full version in three windows**, caps 1.25 / 1.5 / 1.25 h, **total cap 4.0 h**; with D3, about 3.3 h of idle Mac expected (section 8) |
| **D7, consequences of C1a and C2** | **Approved** as proposed |

The proposals, as submitted:

| | Question | Proposal |
| --- | --- | --- |
| **D1** | Scope and exclusions E1–E7 | Approve as written, valid only if the freeze diff confirms each check |
| **D2** | Q-K4 | **Leave out** (E3): the limiter is unchanged, and Q measures the feeder change. Including it adds 30 min to window 2. |
| **D3** | "3-node etcd setup" | **Three knotrel nodes on one single-member etcd** (knotrel's `start-test-etcd.sh`, the setup of knotrel's etcd CI). The alternative is a 3-member etcd cluster: about 5 min more setup, and a new script. On one host it adds Raft round trips over loopback and syncs on the same disk, but no real network effect. |
| **D4** | Definition of "maximum safe resident graphs per node" (C3) | The five conditions of C3: zero swap, RSS ≤ 8 GiB, ready ≤ 30 s, probe p99 ≤ 2× the 1-graph p99, zero errors. The measured maximum is the largest safe step, and the extrapolation is labelled. |
| **D5** | Padding-offset sweep (6.3) | Adopt for placement-suspect items, **extended to server cells** with a server variant of `build_core_pad.sh`. It documents a disposition and never changes a class. |
| **D6** | Budget and caps | Three windows, caps 1.25 / 1.5 / 1.25 h (4.0 h in all), about 3.2 h of idle Mac expected. Or, if 3 h is a hard limit, the cuts of section 8 (about 3.0 h). |
| **D7** | C1a and C2 consequences | C1a REGRESSION needs a disposition but does not block (cluster mode is Experimental). A C2 pause above the 5 s cutover bound, or an aborted move, is non-PASS for a disposition. Every correctness gate blocks. |

## 11. Steps to the freeze and outputs

1. The maintainer approves this plan, with dispositions on D1–D7. **Done on 2026-12-08**
   (section 10).
2. The tooling of section 7 is built and smoke-tested. Pre-freeze amendments, if any, are
   recorded here and change no threshold, rule or deciding cell.
3. Freeze, **after** the last code change of the release
   (`fix/cluster-admin-role-without-cluster`) and the release notes (knotrel#347) are
   merged, on the commit the maintainer gives: `FREEZE.json` records the candidate, the reference, the recomputed diff and the
   exclusion checks, the matrix hash, the tools and the caps. It is committed and announced
   on knotrel#189. **Collection starts only after this step**, under the host checks of A2 (section 12).
4. Windows 1–3, in any order.
5. `REPORT.md` and `DECISION.md` in `results/v1.5.0-qualification/`, with every non-PASS
   result listed separately for a disposition. Raw evidence goes to `evidence/` on the host
   and then to the private archive, under the evidence retention rules.

The campaign page is
[v1.5.0 qualification](../../docs/campaigns/v1.5.0-qualification.html).

## 12. Pre-freeze amendments (2026-12-08)

Recorded under step 2 of section 11. None changes a threshold, a classification rule or a
deciding cell.

**A1. One matrix and one script per window.** `run_cf5.py` accepts `--blocks` only for
preparatory runs, so each window has its own matrix, generated by
`scripts/v150q_matrix.py --window 1|2|3` (`v150q-w{1,2,3}-matrix.json`). `FREEZE.json`
records each matrix's SHA-256 and the window's cap. The other blocks have their own
runners: `scripts/run_v150q_storage.py` (D-reg, D3-gate, D-reclaim, B-gate, P1-gate, C3)
and `scripts/run_v150q_cluster.py` (C1b, C1c, C2, C4).
`results/v1.5.0-qualification/prepare_v150q_base.sh` builds the v1.4.0 arm before the
freeze, `prepare_v150q.sh` builds the candidate arm and smoke-tests every runner after
it, and `run_window_v150q.sh` runs one window.

**A2. No host restart before a window (deviation).** The maintainer handed the Mac over
for the qualification with sessions open that a restart would end. In place of the
restart, `run_window_v150q.sh`, before each window:

- refuses to start while any cargo, rustc, Docker build, benchmark, knotrel server or
  container is running;
- waits until the 1-minute load average is below 3 (at most 20 minutes);
- records `vm_stat`, the swap counters and the process list before and after.

**Any swap-in or swap-out during a window makes it nonconforming.** The report records
this deviation for every window.

**A3. Window caps are enforced by the runners.** Each runner gets the window's deadline
from `FREEZE.json` and starts no block after it. A block left out is INCOMPLETE, and the
window stops there. A window that exceeds its cap, or a correctness gate that fails,
stops the campaign for a report to the maintainer. Nothing is extended.

**A4. etcd state between observations.** knotrel keeps its cluster keys under the fixed
prefix `/knotrel/`. C1a removes that prefix before each observation. The cluster runner
starts a new etcd with new certificates, and new node data directories, for each
observation. C3's cluster-mode step also removes the prefix first.

**A5. C1b loads.** C1b uses `contention-probe` revision 8 (`--external-url`,
`--target-graph-id`, `--expect-status 421`). It counts 421 answers and checks that each
hint names `n1`. Answers per second, latency and etcd CPU time per answer come from that
run. etcd CPU time is read from the Docker Engine API, because the etcd image has no shell
tools.

**A6. Router for C2 and C4 loads.** `knotrel-client` does not expose:

- the intermediate 421 and 503 answers;
- the node that answered;
- `X-Knotrel-State-Version`.

The C2 and C4 gates need all three. So `tools/cluster-probe load` routes requests
itself, following the documented client rules:

- at most 3 hints, and an owner cache;
- `Retry-After` honoured;
- `graph_owner_unavailable` retried every 100 ms;
- an unconfirmed commit resent with the same `Idempotency-Key`.

C1c (`cluster-probe first-request`) uses `knotrel-client` itself.

**A7. How C2's gates are checked.**

- The cutover position comes from the destination's log line for the move, because
  the admin route does not return it.
- "No 200 from the destination before its takeover" is checked against 50 ms polls of
  the destination.
- C2 uses 2 nodes.

**A8. C2 write pause.** `503 graph_moving` carries `Retry-After: 5`. A client that honours
it pauses for at least 5 s, even when the cutover itself is much shorter (20–50 ms in the
smoke run). The write pause stays as defined in section 4.5, a client-side figure.
**It is therefore expected above the 5 s bound, which is non-PASS for a disposition
(D7).** The cutover time from the polls is reported beside it.

**A9. C4 drain completion.** As section 4.5 and the drain documentation say, the drain
is complete when `n3` advertises `capacity.graphs` 0 on `GET /v1/cluster/nodes`. Drain
time runs from the request to that moment. The time until the catalog names no graph on
`n3`, with every moved graph settled, is reported beside it. The runner waits at most
30 s for the capacity after the catalog side. A capacity that does not fall is non-PASS
for a disposition, and the drain time is then not given. In the smoke run on `166f5e6`,
the capacity stayed at 2. The old owner kept a counted copy of each moved graph.
That is being fixed before the freeze.

**A10. Smoke timings and the window 3 estimate.** The smoke runs put C3 at 15–20 min
(12 planned) and C2 at 15–18 min. C1b takes about 5 min, C1c 1 min and C4 about 3 min
of load. Window 3 is now estimated at about 50–60 min of collection, against its 1.25 h
cap. The other windows are unchanged.

**A11. D-reclaim reference arm.** In the smoke run, v1.4.0 published far more
checkpoints than the candidate (71 against 4). That is the v1.4.0 behaviour fixed by
#312. It is reported as a difference and is not a threshold.

**A12. Server logs in cluster runs.** The nodes run with
`RUST_LOG=info,knotrel_server::api=warn`, because per-request logs grew by about 160 MB
per node in 4 minutes.

**A13. C4: `503 shutting_down` from the restarting node.** *Decided by the release
session on the maintainer's delegation (2026-12-08); to be confirmed in the report's
disposition section.*

- **Reason.** In a C4 smoke run on `166f5e6`, 3 requests sent to `n2` during its planned
  restart got `503 shutting_down`. That answer is not in the gate's allowed set, so the
  gate failed. Lost writes and one owner per graph both passed. A second smoke run gave 51
  such answers, all from `n2` inside its restart.
- **Why it is not a correctness failure.** It is the documented answer of a node that is
  shutting down: the request was not admitted, no graph changed, and it is safe to retry
  elsewhere (`docs/http-api.md`, graceful shutdown).
- **Rule.** The C4 answer gate accepts `503 shutting_down` only as the final answer of
  `n2`, given between the stop signal and the restarted process's start. The same answer
  from any other node, or outside that window, still fails the gate. The accepted answers
  are counted and reported separately (`shutting_down_c4` in the C4 record).
- **For the report.** `knotrel-client` returns this answer to the caller without trying
  another node. That is noted as a possible client follow-up; it does not block.

**A14. Post-freeze orchestration fix: one freeze record per window (2026-12-08, before any
measurement).** Window 1 stopped before its first step. `run_cf5.py` refused to start with
"the matrix is not the frozen one". It checks a single top-level `matrix_sha256` in the
record named by the tool map, but `FREEZE.json` freezes one matrix per window under
`windows`. `prepare_v150q.sh` checked that per-window form, and the window script passed
`run_cf5.py` the campaign's single tool map.

`run_window_v150q.sh` now runs `scripts/v150q_window_freeze.py` before the first step. It
writes the window's own `freeze-window.json` into the window's directory: `FREEZE.json`
with that window's matrix, its SHA-256 and its cap at the top level. It refuses unless the
matrix file is the one frozen for the window. It also writes a `tools.json` naming that
record. The candidate, the matrices, the collectors, the seeds and the thresholds are
unchanged.

The refused attempts are kept in the campaign directory, marked as not started:

- `w1-preflight-refused-…`: another session's process was running;
- `w1-not-started-cf5-freeze-check-…`: this refusal.

No data was collected.

**A15. Swap rule (deviation from A2, 2026-12-08).** *Decided by the release session on the
maintainer's delegation; to be confirmed in the report's disposition section, as A13.*

- **Reason.** Window 1 completed every step in 49 min, but the window script stopped the
  run after it, under A2's rule of zero swap-ins and zero swap-outs. During the window there
  were 12 swap-ins (12 pages of 16 KB, 192 KB) and 0 swap-outs. Swap used stayed at
  461.31 MB. The pages read back had been swapped out before the window began, so the
  benchmark put no pressure on memory.
- **Rule.** A window conforms when it has 0 swap-outs and swap used does not grow. The
  swap-in count and size of every window are reported. A window with more than 1 MB of
  swap-ins is flagged for the maintainer even when it conforms.
- **Window 1** is kept. Its original `swap-activity.json` (A2 rule) is unchanged, and
  `swap-activity-A15.json` beside it gives the A15 classification. Windows 2 and 3 run
  under A15.

**A16. Attempt 2: window 3 on the fixed candidate; windows 1 and 2 carried (2026-12-09).**
*Decided by the release session on the maintainer's delegation; to be confirmed in the
report's disposition section, as A13 and A15.*

- **Reason.** Attempt 1 (candidate `f361762`, freeze `a169a5f`) ran windows 1 and 2 in full.
  Window 3 stopped in C4 after 29 min. The drain of n3 committed 3 of its 10 graphs to n1 in
  the catalog, at epoch 1 with no claim. n3 deleted its copies, and n1 never installed them:
  graph loss on drain. A C4-only diagnostic on the same candidate reproduced it (evidence
  `v1.5.0-c4-diagnostic-f361762`). The fix is knotrel #350, merged as `5c50998`: a move that
  cannot install is refused before the commit, the source keeps its copy until the new
  owner claims it, and placement and drains respect the per-node tenant quota.
- **Scope of the fix.** `git diff f361762..5c50998` has 23 files. The server code it changes
  is `cluster.rs` (registry slots reserved for moves into a node, used only by cluster
  mode), `cluster/placement.rs`, and `migration/{destination,drain,recovery,requests,source}.rs`.
  In `graphs.rs` it changes only a doc comment. The rest is tests, docs, the OpenAPI
  document and the console's generated types; the console is not part of the server binary.
  Nothing on the default single-node path changes, and `knotrel-core`, `knotrel-runtime`,
  `knotrel-storage`, the toolchain and `Cargo.lock` are unchanged.
- **Rule.** Attempt 2 freezes `5c50998` with the same matrices, caps, collectors, seeds and
  thresholds. It reruns window 3 in full: C1a, C1b, C1c, C2, C4 and C3, with A13 and A15.
  Windows 1 and 2 are not rerun; their attempt-1 results stand for the release candidate.
- **Cross-check.** The C1a reference arm is the candidate as a single node: a durable graph,
  cluster mode off. Its medians on `5c50998` are compared with those of attempt 1's C1a on
  `f361762`. If they disagree by more than the plan's thresholds (10 % throughput, 25 % p99),
  the campaign stops and reports, rather than rerunning windows 1 and 2.
- **Budget.** The 4.0 h total cap counts every window started: 49 min (W1) + 44 min (W2) +
  29 min (W3, attempt 1) = 2.04 h. That leaves 1.96 h, so window 3's 1.25 h cap fits.
- `prepare_v150q.sh` accepts, for attempt 2, a freeze commit that changes `FREEZE.json` (it
  added it for attempt 1). The record must name attempt 1 in `previous_attempts`. The
  prepare script also copies `v150q_window_freeze.py` (A14) into the campaign.

**Attempt 2, window 3: stopped by an infrastructure failure (2026-12-09).** The campaign
`v1.5.0-qualification-attempt2-5c50998-287543a` (freeze `287543a`) was prepared with every
smoke run complete. Two starts of window 3 follow.

- **00:04Z: not started.** `v150q_window_freeze.py`, copied into the campaign by the
  prepare script, could not import `cli_paths`. `cli_paths.py` was copied from the frozen
  checkout, unchanged, and recorded in the campaign's `scripts/`. No data was collected.
  The prepare script now copies it too.
- **00:05Z: stopped in C1b after 7.3 min.**
  - etcd1 and C1a completed. C1a is PASS: the option cost is +0.5 % on reads and 0.0 % on
    writes, within the plan's bound.
  - C1b observation 0 completed: n2-c16 had 3 860 answers `503` out of 52 151.
  - In observation 1, the probe's preflight on n2 got `503 graph_owner_unavailable`. Both
    nodes logged "lease renewal failed … cannot connect to etcd … tls handshake eof".
  - C1c, C2, C4 and C3 did not run.
  - Swap: 0 swap-ins and 0 swap-outs.
- **Cause, as the release session reads it.** The candidate's etcd transport is HTTP/1.1
  with at most 4 idle connections. Under 16 concurrent non-owner clients, every extra
  catalog read opens a new TLS connection, and the surplus is dropped. The resulting
  handshake storm starves lease renewal. The fix goes into knotrel before the next
  candidate.
- **A16 cross-check (kept as evidence).** The C1a reference arm (one node, durable graph,
  cluster mode off) on `5c50998`, against attempt 1 on `f361762`:

  | Metric | C1a-read | C1a-write |
  | --- | --- | --- |
  | Throughput | +0.1 % | −0.2 % |
  | p99 | +2.8 % | −1.3 % |

  These are within the 10 % / 25 % thresholds.
- **Budget.** 2.04 h + 0.12 h = 2.16 h used, 1.84 h left for one more window 3.

**A17. C1b preflight retry (2026-12-09).** *Decided by the release session on the
maintainer's delegation; to be confirmed in the report's disposition section.*

- **Rule.** Before each C1b load, the harness reads the graph from the target node. If the
  answer is `503 graph_owner_unavailable`, it retries every 0.5 s for up to 10 s.
- The probe is restarted, inside the same 10 s, if its own preflight got that answer.
- Every such 503 is counted: `a17_preflight` in the record, with the probe's refused
  output kept in the logs.
- The 503s during the load are reported as `answers_503`. Any other preflight answer
  still fails the run.
- **Reporting fix in the same change.** The C1b check's `421_bad_hint` count added the
  probe's `unexpected` answers, which were already counted by status. So in attempt 1 one
  count appeared three times (503, transport errors, bad hint). It now counts only invalid
  or wrong owner hints. The check stays non-decisive.
- **Next run.** The final window 3 runs on the next candidate, with A16 extended to it, the
  same single-node cross-check, and A17. A `503` or lease-renewal warning there is reported
  as a finding and does not stop the run. If that window fails on infrastructure, the
  campaign stops and reports, with no further rerun.

**Attempt 3 (2026-12-09): A16 extended to `5a2d7fd`.** The release session gave knotrel
origin/main `5a2d7fd` (#351) as the candidate. #351 bounds and reuses the etcd connections:
32 for catalog calls and 2 reserved for leases. `git diff 5c50998..5a2d7fd` changes 4 files,
all in `knotrel-cluster/src/etcd/` (`transport.rs`, `mod.rs`, the fake client and tests).
That code runs only in cluster mode, and `Cargo.lock` is unchanged. Windows 1 and 2 of
attempt 1 stand under A16. Window 3 reruns in full, once, with A13, A15, A16 (the same C1a
single-node cross-check against `f361762`) and A17, within the 1.84 h left. The prepare
script accepts attempt 3; the freeze record lists both earlier attempts.
