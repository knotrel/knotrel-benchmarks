# v1.4.0 release qualification: plan

**Status: approved by the maintainer on 2026-12-04, with dispositions on
D1–D7**
([knotrel#188](https://github.com/knotrel/knotrel/issues/188#issuecomment-7404114067)),
applied in this revision (section 11), **and a session cap of 6.0 host hours**
(maintainer, 2026-12-04, section 8). Nothing is collected before the freeze.
**Re-frozen on candidate `be53ba3` after the duration trial (section 14,
maintainer option A, amendments A5 and A6).**
**Attempt 1 reported; targeted re-collection R1 approved in principle and
drafted in section 15, not yet frozen** (maintainer, 2026-12-04).
The proposed original is
[8ce987ee](https://github.com/knotrel/knotrel-benchmarks/blob/8ce987ee233a0984808211e00f6b7483b09b26cf/results/v1.4.0-qualification/PLAN.md). This plan follows the
per-release policy of knotrel/knotrel#186 and reuses the v1.3.0 tooling and
session rules wherever a cell is the same
([v1.3.0 plan](../v1.3.0-qualification/PLAN.md), amendments 1–3).

The plan is sized to give valid answers in **one session of about 5.3 host
hours, with a cap of 6.0 host hours** (section 8). Release 1.4 adds more
new surfaces than 1.3 (durable writes, memory budgets and residency, backup,
per-graph routes, persisted catalog, rate limits and audit), so most new cells
are descriptive, short and single-configuration: they produce the first
figures, not a parameter sweep.

## 1. Purpose

1. Qualify v1.4.0 against v1.3.0 where the release changes code that v1.3.0
   users already run: the HTTP request path, the feeder path and the core
   update paths.
2. Measure the costs of the new opt-in features against the same candidate
   with the feature off, where a fair "off" arm exists (memory budget, rate
   limit, audit, per-graph routes).
3. Measure for the first time, descriptively, what has no baseline: durable
   writes, crash recovery, residency under pressure, backup and restore,
   snapshots of created graphs and startup with many catalogued graphs.

Failures and inconclusive results are reported as such and never relabelled.

## 2. Candidate, baseline and host

| | |
| --- | --- |
| Candidate | knotrel `main` at the freeze, after the last code change of the release. State at the time of writing: `31fb2a8` (#285). Recorded in the freeze record. |
| Baseline | knotrel `v1.3.0`, tag commit `63f2cba98f884bede6c739cf79f182f4d3331e5c` (release commit `3db99e5`), built from source |
| Builds | toolchain 1.100.0, `--release --locked --offline`, one target directory per binary set; probes that link `knotrel-core` or `knotrel-server` are built once against each arm from the same probe source |
| Host | the v1.2.0 and v1.3.0 qualification host: Apple M3, 8 cores, 16 GB, internal SSD (APFS), AC power, `caffeinate -ims`; server, PostgreSQL (block Q only) and load generator on the same machine; no other campaign or build on the host |

**Transfer to the release build**, as in v1.3.0: the release-preparation
commits may change only version strings, crate documentation and knotrel's own
`Cargo.lock` lines. Otherwise the affected cells are re-qualified.

**Durability on this host.** knotrel syncs with `File::sync_all`, which is
`F_FULLFSYNC` on macOS (`knotrel-storage` `fsio.rs`). Every durable figure in
this campaign is a property of this host's APFS volume and internal SSD, not of
knotrel alone. The report says so next to every durable figure.

## 3. Scope from the diff `v1.3.0..31fb2a8`

`git diff --stat v1.3.0 31fb2a8` over `crates/*/src`, `integrations/*/src`,
`Cargo.lock` and `rust-toolchain.toml`: 67 files under `crates/*/src` plus
`Cargo.lock`, +30 578 / −1 001 lines (36 commits; the count includes unit-test
modules kept under `src`). The freeze recomputes it on the final candidate and records it.

| Area | Change | Cells |
| --- | --- | --- |
| `knotrel-core` | #270 (974f288), the only core commit: running byte counters on the **write paths** of every engine (compact adjacency capacity in `link` and the cut path; `ett`, `hdt` incidence tallies and `hdt` spilled arcs; `cluster-forest` list bytes; lifecycle `incident_capacity` in insert, cut, remove and build); new `allocated_bytes()` and `growth_bound()`, called by the server only with a memory budget. **No query function changed.** Each engine struct grew by one field. | **K** (update workloads, every engine, against v1.3.0) and V1's core cells, deciding |
| `knotrel-server` request path (default configuration) | Every request: `MatchedPath` clone and request-ID extension in the logging middleware (#258). Reads: `Target` plumbing and a `make_resident` no-op without a loader (#256, #283). Mutating batches and feeder events: one new `Vec<BatchOp>` allocation per request (#281); growth reservation returns before any engine call without a budget. Feeder import: one zero-byte reservation through a fresh ledger (#281). Query admission and the query limiter: **unchanged** (only moved). | **V1**, **V2**, **Q**, **Q-K4** (D2) |
| `Cargo.lock` | only `hyper` 1.12.0 → 1.13.0 (#249), used by `knotrel-server` for HTTP: every HTTP cell | covered by V1, V2, Q |
| New, opt-in: durable writes (#158; ADR 0019; `mode: durable`, `KNOTREL_MODE=durable`, `KNOTREL_DATA_DIR`, `KNOTREL_WAL_CHECKPOINT_BYTES`) | no baseline; only the `always` sync policy with group commit exists | **D** |
| New, opt-in: memory budgets and residency (#159; ADR 0020, 0023; `KNOTREL_MEMORY_BUDGET*`, defaults 2 / 64 / 30 s / 90–80 % / 64 KiB) | off unless `KNOTREL_MEMORY_BUDGET` is set | **M** |
| New, opt-in: backup and restore (#160; ADR 0021; `KNOTREL_BACKUP_DIR`) | no baseline | **B** |
| New: per-graph data and feeder routes (#155; #256, #257) | no baseline; the single-graph routes are V1/V2 | **G** |
| New, opt-in: persisted catalog, snapshots of created graphs (#157; ADR 0022; #272, #274, #275) | no baseline | **P** |
| New, opt-in: rate limits and audit (#185; #258; `KNOTREL_RATE_LIMIT`, `KNOTREL_AUDIT`, both need `KNOTREL_AUTH=gateway-identity`) | off by default | **A** |
| Server configuration defaults | no default of an existing variable changed; every new variable is off or inert unless its feature is enabled | none of their own |
| Toolchain, `integrations/*/src` | unchanged (empty diff) | none |

**Out of scope, with the diff as evidence (D6).** Each exclusion holds only if
the diff on the **final candidate** confirms it. The freeze record lists, for
each, the verified path and the check that verified it; if the check fails,
the exclusion falls and the cells come back into the matrix by amendment
before collection.

| Exclusion | Verified path (checked at the freeze on the final candidate) | Check |
| --- | --- | --- |
| Core **query** cells (K3 query shapes; M1/M2 scratch cells of v1.2.0) | the `connected` functions and their helpers: `crates/knotrel-core/src/lib.rs` (`Graph::connected`), `workspace.rs` (`connected_with_workspace`), `dynamic.rs`, `hdt.rs`, `cluster_forest.rs`, `topology.rs`, `index.rs`, `configuration.rs` (`connected`), and the per-thread query scratch | `git diff -U0 v1.3.0..<candidate>` has no hunk inside these functions (state at `31fb2a8`: none) |
| **N1 on the default graph** (v1.3.0 snapshots) | `crates/knotrel-server/src/snapshot.rs` and `knotrel-storage` `local.rs`, `format.rs` for the default graph's snapshot and restore | at `31fb2a8`: `snapshot.rs` is parametrized by graph ID and tenant (#275), so the default graph and created graphs run the same snapshot and restore code; `format.rs` adds checkpoint format version 2 and an explicit version policy (#262, #284), and snapshots keep the 1.3 format. P1 measures that shared code on created graphs |
| `integrations/postgres-feeder` | `integrations/*/src` | empty diff |
| Toolchain | `rust-toolchain.toml` | empty diff |

**Core query time and HTTP performance are kept separate.** The exclusion
covers core query time only (no query function changed). HTTP query
performance is measured again by V1, V2, Q and Q-K4, because the request path
and hyper changed; a statement about one is never derived from the other.

## 4. Matrix

Arms: `cand` is the candidate, `ref` is v1.3.0 (regression cells) or the
candidate with the feature off (option-cost cells). Thresholds are those of
v1.2.0 and v1.3.0 unless stated: time and throughput 10 %, tail (p99) 25 %,
memory 20 %.

### 4.1 Regression checks against v1.3.0 (deciding)

- **V1 (delegated)**: the frozen v1.0.0 experiment A protocol, unchanged
  (`run_p0_aa.py`, `analyze_v100q_a.py`): 9 cells, HTTP standalone batch b1,
  b8, b64 and b256, HTTP lifecycle small and 4 core cells; two plans of 12
  pairs, seeds 188110–188112 and 188120–188122. The 4 core cells are
  **deciding** again, because the core write paths changed (as in v1.2.0
  attempt 3). This re-measures the carried V1 `b1`, `b64` and lifecycle-small
  results of v1.3.0.
- **V2 (paired)**: the 6 v1.0.0 M_reg cells with `compact-bfs`, as in v1.3.0:
  `requests_per_s` (10 %) and `latency_ns.p99` (25 %). **12 pairs** plus 2
  warmup, interval `[r(3), r(10)]` (96.14 %), as N2 and N3 in v1.3.0, instead
  of 24 (D3 disposition).
- **K (paired, core update paths)**: the same probe source built against each
  arm's `knotrel-core`, every engine through `ConnectivityGraph` or
  `LifecycleGraph`; 12 pairs plus 2 warmup, `[r(3), r(10)]`; metric
  `workload_wall_ns` or `observation_ns`, 10 %, with the CF5 measurement limit
  (`TIMER_LIMITED` as in CF5 §6.1):
  - **K1** (core update and query mix in-process; HTTP is never involved in
    K): the connectivity harness families at 100 000 nodes
    (`chain-split-rejoin`, `cycle-alternatives`, `components-join-split`,
    `hub-alternatives`, `sustained-churn-path`, `sustained-churn-blocks`) and
    the two dense families at 2 048 nodes, on `compact-bfs`, `ett`, `hdt` and
    `cluster-forest`: 8 × 4 = **32 cells**. Rounds, seed and warmup as CF5 K1.
    The 10 000-node and 512-node sizes are dropped: the change adds constant
    work per link or cut, which the larger size exercises the same way.
  - **K2**: `cf5-core staged` (inserts, then deletes, with interleaved
    queries), degree 4, **100 000 and 1 000 000 vertices** (D3 disposition),
    the 4 engines: **8 cells**; metrics: the update (insert and delete) phase
    times, 10 %. The query times `cf5-core` also reports are recorded but
    decide nothing (no query function changed; section 3). The 10⁴ size and
    degree 16 are dropped.
  - **KL**: the 4 v1.0.0 R lifecycle churn cells (`release-cells`,
    `R-churn-fresh-sparse-100k`, `R-churn-fresh-hub-100k`,
    `R-churn-same-sparse-100k`, `R-churn-toggle-sparse-100k`), `compact-bfs`
    lifecycle graph: **4 cells**.
- **Q (delegated)**: the v1.0.0 block Q runner, as in v1.3.0, Q5 reference
  arm on v1.3.0. Q1, Q2, Q4 and Q5 deciding; Q3 with its unchanged absolute
  rule (≥ 50 % of the no-load feeder rate at 16 clients, ≥ 25 % at 64). This
  re-measures the carried Q3 FAIL of v1.3.0, because the feeder path changed.
- **Q-K4 (delegated, D2 disposition)**: the same procedure with
  `KNOTREL_MAX_CONCURRENT_QUERIES=4` (the `variant-k4` wrapper of v1.3.0), at
  16 and 64 query clients, Q1–Q4 deciding as in v1.2.0 and v1.3.0, Q5
  published as the option's cost. For Q and Q-K4 the report gives, at 0, 16
  and 64 clients, the feeder's **events/s** (rows/s in the runner's output)
  and its **ratio to the unloaded rate**. The v1.3.0 results (Q3 47.9 % and
  53.9 % at 16 clients) stay the historical reference, shown as context from a
  different session, never as a paired comparison.
- **B4 (delegated)**: the lifecycle block with the equivalent and atomic
  references, unchanged (2 minutes; the absolute B4 rule against the plain arm
  on the candidate), including the hub 10k `events` cell (D2 of v1.3.0),
  because the lifecycle core write path changed.

### 4.2 Option costs on the candidate (deciding, V2 thresholds)

Same candidate in both arms, differing only in one setting or route, on V2's
cells (`contention-probe`). 12 pairs plus 2 warmup, `[r(3), r(10)]`. **Every
overhead is `cand` arm against `ref` arm, as named in the table** (D1
disposition): the percentage is `ln(cand / ref)`, so a positive time or p99
change is what the configuration in the `cand` column costs over the
configuration in the `ref` column, and nothing else. The report repeats both
arms next to every figure. Classified
like N2 and N3 of v1.3.0: PASS, REGRESSION (the option costs more than the
threshold), INCONCLUSIVE or TIMER_LIMITED. A REGRESSION needs a maintainer
disposition; it does not block the release unless the maintainer says so,
because the features are experimental and off by default.

| Cell | `cand` arm | `ref` arm | Load | Answers |
| --- | --- | --- | --- | --- |
| **M1-read** | `KNOTREL_MEMORY_BUDGET` = 8 GiB (every graph resident, never under pressure) | no budget | `read95-b8-c16-100k` standalone | #159: cost of accounting with budgets on |
| **M1-write** | as above | no budget | `mixed50-b64-c16-100k` standalone | #159: the growth reservation per batch under the graph lock |
| **G1-read** | the load on a created `standalone` graph through `/v1/graphs/{id}/batch` | the same load on the default graph through `/v1/batch` | `read95-b8-c16-100k` | #155: per-graph data route overhead |
| **G1-write** | as above | as above | `mixed50-b64-c16-100k` | #155 |
| **G2-feeder** | events to a created `source_managed` graph (persistence `none`) through `/v1/graphs/{id}/feeder/events` | events to the default graph of a source-managed server through `/v1/feeder/events` | V2's `read100-b8-c16-100k` events cell | #155: per-graph feeder route overhead |
| **A1-rate** | `KNOTREL_AUTH=gateway-identity`, `KNOTREL_RATE_LIMIT=1000000/s` (never reached) | gateway identity, no rate limit | `read95-b8-c16-100k` | #185: rate-limit layer cost when nothing is refused |
| **A1-audit** | gateway identity, `KNOTREL_AUDIT=all`, server log to a file on the same volume | gateway identity, audit off, same log destination | `mixed50-b64-c16-100k` | #185: audit cost (`all` records every read and write) |

Each arm checks the setting the server reports (memory budget in `/metrics`,
authentication mode, graph ID in `X-Knotrel-Graph-Id`, at least one audit line
per request class in the log, no `rate_limited` answer). The `/metrics` scrape
time with and without a budget is recorded descriptively in M1 (one scrape
before and after each window).

### 4.2a Interval rule for 12 pairs (fixed before collection, D3 disposition)

For every paired cell with 12 pairs (V2, K, M1, G, A): the statistic is the
median of the 12 paired log ratios `ln(cand / ref)` (pairs in fresh processes,
order balanced by the frozen schedule; pairs, not requests, are the resampled
units). The interval is `[r(3), r(10)]` of the 12 ordered log ratios, the
distribution-free order-statistic interval for the median, coverage
1 − 2·P(Bin(12, ½) ≤ 2) = **96.14 %** (the same rule as N2 and N3 in v1.3.0).
Classes, unchanged from v1.3.0 (`analyze_cf5.py`, rule `regression`),
against the threshold `m` of the metric; ratios are `ln(cand / ref)` for
lower-is-better metrics and `ln(ref / cand)` for throughput:

- PASS: the upper end `r(10)` is at most `ln(1 + m)`;
- REGRESSION: the lower end `r(3)` is above `ln(1 + m)`;
- INCONCLUSIVE: otherwise (the interval straddles `ln(1 + m)`);
- TIMER_LIMITED (time and tail metrics, CF5 §6.1): an arm's median is at most
  twice the calibrated measurement limit `E`, or the class would change if
  the interval were widened by the limit; no class is then counted. No pairs are added after collection to
resolve an INCONCLUSIVE result. Every INCONCLUSIVE and TIMER_LIMITED outcome is
listed by name in the report's outcome table and on the campaign page, with
its interval, and goes to the maintainer for a disposition. V1 keeps its
frozen v1.0.0 rule (24 pairs, `[r(7), r(18)]`).

### 4.3 New surfaces: descriptive (no threshold), with correctness gates

All on the candidate, `compact-bfs` unless stated, fresh processes and
directories per observation, data directories on the internal SSD. Graph:
the v1.2.0 `sparse` topology (`generate(Topology::Sparse, n, seed)`, B4 seed
5 000 001), as v1.3.0 N1. Reported: medians with the `[r(1), r(n)]` range,
p50/p95/p99 where the sample allows, and sample sizes. A percentile is never
called a confidence interval.

**D, durable writes (#158).** Compared only across durable configurations,
never against an in-memory graph (ADR 0019).

- **D1, acknowledgment latency and throughput.** A durable graph of 100 000
  nodes; closed-loop writers on `/v1/batch` with batches of 1 and 64 link or
  cut operations, at 1, 4 and 16 clients (group commit), 20 s window after a
  5 s warmup; 3 observations per configuration (6 configurations). Two
  equivalent durable configurations: the durable default graph
  (`KNOTREL_MODE=durable`) and a created durable graph (`mode: durable`,
  per-graph route), at 16 clients and batch 64 only. Reported: acknowledged
  batches/s and operations/s, ack latency p50/p95/p99 and log bytes per
  batch. The server exposes no sync counter, so the group-commit size is not
  reported; the effect of group commit shows as throughput against clients.
- **D2, readers behind writers.** The same graph with 4 writers (batch 64)
  and 12 readers (`connected` batches of 8), 20 s, 3 observations: read p99
  with and without the concurrent writers, on the same durable graph (ADR 0019:
  readers wait for a sync queued ahead of them).
- **D3, crash recovery to ready.** Build a durable graph of 100 000 nodes with
  automatic checkpoints at their default (64 MiB), write a log tail, then
  `SIGKILL` the server and restart: time from spawn to `/ready` 200, with a
  short tail (just after a checkpoint, on demand) and a long tail (about
  60 MiB of log after the last checkpoint). 4 engines × 2 tails × 3
  observations. **Correctness gate:** after restart, every acknowledged batch
  is present (node and edge counts, `connected` answers against an
  independent union-find on 2 000 seeded pairs), and the writer's last
  acknowledged batch is visible; any acknowledged write lost stops the
  campaign as a correctness failure (section 7). This is the measured process
  kill RPO (zero acknowledged writes lost, by the gate); power loss is out of
  scope (ADR 0019).
- **D4, disk usage, growth and WAL costs.** From D1 and D3: log bytes per
  batch and per operation, checkpoint size, data directory size over time,
  segment removal after a checkpoint (disk returns below a bound), checkpoint
  duration and the write p99 during a checkpoint compared with outside it, at
  `KNOTREL_WAL_CHECKPOINT_BYTES` = 1 MiB (frequent checkpoints) and 0
  (automatic checkpoints off), 16 clients, batch 64, 60 s, 1 observation
  each. These figures inform the deferred relaxed `interval` policy
  (ADR 0019, decision 4): the report gives the share of ack latency spent in
  the sync, from D1 and a host sync microbenchmark (`F_FULLFSYNC` of a 4 KiB
  append on the same volume, 1 000 syncs), and makes no recommendation by
  itself.

**M, memory budgets and residency (#159),** with the approved defaults
(2 concurrent loads, 64 queued, 30 s cooldown, watermarks 90/80 %, 64 KiB per
graph), `KNOTREL_DATA_DIR` set, durable graphs with `residency: bounded`.

- **M2, cold loads.** 128 durable graphs of 10 000 nodes, all unloaded (fresh
  start with a budget that admits them); K simultaneous first requests on K
  distinct graphs, K = 2, 16 and 128, 3 observations each; then one graph of
  100 000 nodes, 5 cold loads. Reported: first-request latency distribution,
  load time, `memory_busy` and `request_timeout` counts against the default
  30 s request timeout, `knotrel_graph_loads_total`.
- **M3, working set above the budget.** 40 durable graphs of 10 000 nodes,
  a budget that holds about 32 of them; 8 clients reading in a cyclic order,
  then in a uniform random order, 180 s each, 1 observation each. Reported:
  loads and unloads per minute, request p50/p99, `memory_busy` rate, time with
  `knotrel_memory_pressure` above the high watermark (sampled every second)
  and the eviction batch size (graphs unloaded per eviction pass).
- **M4, accounted bytes against RSS.** (a) 100 and 1 000 small durable graphs
  (100 nodes each), resident: server RSS against
  `knotrel_memory_accounted_bytes`, and RSS per graph against the fixed 64 KiB;
  (b) one graph of 100 000 nodes per engine: RSS above the empty server
  against the graph's accounted bytes (ratio per engine), to size the margin
  between a global budget and a cgroup limit; (c) `hdt` and `cluster-forest`
  after a cut-heavy batch sequence near the graph budget: accounted bytes
  after each batch against the upfront bound (overshoot reported, not gated,
  ADR 0023), and refusals (`memory_budget_exceeded`, `memory_busy`) per engine.
  1 observation per configuration (deterministic counts; RSS noted as a single
  observation).

**B, backup and restore (#160).** `KNOTREL_BACKUP_DIR` on the same volume.

- **B1, backup.** Durable `compact-bfs` graphs of 100 000 and 1 000 000
  nodes: `POST /v1/graphs/{id}/backups` wall time, backup size, peak RSS and
  CPU time of the server during it; and write p99 of 4 concurrent writers
  during the backup against outside it (100 000 nodes). 5 observations per size.
- **B2, restore drill.** From the B1 backups: `POST
  /v1/backups/{backup_id}/restore` into a new graph, time to ready, peak RSS,
  CPU time and temporary disk space; and `POST /v1/graphs/{id}/replace` in
  place for the 100 000-node graph. A full drill: kill the server, delete its
  data directory, start empty, restore, verify. 5 observations per size (3 for
  the drill). **Correctness gate:** the restored graph equals the backed-up
  state (counts and `connected` answers against the union-find).
- **B3, RPO and RTO.** Reported from B1, B2 and D3, with their definitions:
  process kill: RPO = acknowledged writes lost (0 by the D3 gate), RTO = D3
  time to ready; loss of the data directory: RPO = writes acknowledged after
  the backup's consistency point (bounded by the backup interval the operator
  chooses; the campaign measures the gap between the backup request and its
  consistency point), RTO = B2 drill time from start to ready.

**P, persisted catalog and created graphs (#157).**

- **P1, snapshots of created graphs.** A created `source_managed` graph with
  persistence `snapshot`, 100 000 nodes, the 4 engines, 3 observations: `POST
  /v1/graphs/{id}/snapshots` wall time and file size; restart: time to
  `catching_up` and to ready after the feeder's barrier. Same correctness gate
  as v1.3.0 N1. The v1.3.0 N1 figures for the default graph are cited as
  context, not compared (different campaign).
- **P2, startup with many catalogued graphs.** 100, 1 000 and 10 000 (the
  `KNOTREL_MAX_GRAPHS` default) catalogued empty `source_managed` graphs
  (persistence `none`), and 1 000 durable graphs of 100 nodes, with and without
  a memory budget (bounded residency loads them on demand): time from spawn to
  `/ready` 200, startup RSS, catalog size. 3 restarts per configuration; the
  creation of the graphs is setup, outside every timed interval.

## 5. Method

As v1.3.0 (its section 5), with no change to the rules:

- every paired observation runs in fresh processes; there are warmup pairs;
  the order is balanced by a seeded schedule derived from the matrix hash and
  the candidate SHA; there is no interim analysis and no extension;
- the measurement limit (CF5 §6.1) applies to V2, K, M1, G and A, with the
  v1.2.0 timer calibration on the same host and toolchain;
- **correctness gates**: every server observation requires `errors == 0`
  (except the codes a descriptive cell counts, such as `memory_busy` in M2
  and M3); K cells require equal trace fingerprints and answers equal to the
  union-find oracle; D3, B2 and P1 require the equivalence of section 4.3; a
  failed gate stops the campaign (section 7);
- **recorded**: matrix hash, tool map, executable hashes, checkout and lockfile
  hashes, host description, free disk space, and the cumulative swap counters
  before and after the session (CF5 D1).

**Session rules learnt from v1.3.0** (amendments 2 and 3, kept as rules here):

- the campaign is prepared first; the maintainer then **restarts the host**;
  the session script refuses to start unless `sysctl vm.swapusage` reports 0
  used. Any swap-in or swap-out during the session makes it NONCONFORMING (no
  class published);
- after the restart, the session waits up to 20 minutes for the 1-minute load
  to fall below 3 and records the load at start, without other conditions;
- **thermal wait** before each step: up to 15 minutes, polling every 15 s,
  until `pmset -g sysload` reads thermal level `Great` or `OK`; recorded and
  counted against the cap;
- Docker Desktop runs only during Q and Q-K4; no other campaign or build on
  the host;
- order: V1 first (rested host), then the paired blocks (V2, K, M1, G, A),
  Q, Q-K4, B4, then the descriptive blocks (D, M2–M4, B, P), smallest memory
  footprint first. Q directories follow the `<cell>-attempt<k>` layout.

**Disk.** D, B and P write up to about 8 GB at a time (1 000 000-node backups,
long log tails, 10 000 catalogued graphs), removed after each observation. The
session refuses to start below **25 GB free** on the volume after the
preparation builds (start threshold with margin for the Docker disk image, as
the v1.2.0 attempt 4 lesson requires), and each descriptive step refuses below
10 GB. Free space today: 54 GB.

## 6. Classification and consequences

- **V1, V2, K**: the v1.3.0 table (PASS, REGRESSION, INCONCLUSIVE,
  TIMER_LIMITED; V1 with its UNRESOLVED and INCONCLUSIVE_DISCLOSED classes). A
  REGRESSION blocks the release until it is fixed and re-qualified, or until
  the maintainer accepts it by name in the release notes. An INCONCLUSIVE
  result needs a maintainer disposition.
- **Q, B4**: their v1.3.0 rules, unchanged. A Q3 FAIL needs a disposition.
- **M1, G, A**: section 4.2 (option cost; a REGRESSION needs a disposition).
- **D, M2–M4, B, P**: the times, sizes and counts are descriptive (D4). Their
  correctness checks are **decisive, and each failure blocks the release**
  (D4 disposition):
  1. **a lost acknowledged write**: after a kill and restart (cell D3), a restore
     (B2) or a residency reload (M2, M3), a batch that was answered 200 is
     missing, judged against the client's log of acknowledged batches;
  2. **a restore at the wrong commit**: a restored or reloaded graph (B2, P1,
     M2, M3) whose commit position (`source_position` for snapshot graphs;
     the durable commit position for `wal` graphs), node and edge counts or
     `connected` answers differ from those recorded at the backup, snapshot or
     unload point;
  3. **a premature `ready`**: `/ready` 200, or `sync_status` `ready`, before
     the condition the contract requires: for a snapshot graph, before its
     feeder's barrier (P1); for a durable graph, before recovery replayed the
     log to its last synced record (cell D3); for a restored graph, before the
     restore completed (B2). The runners poll the state during recovery and
     record the first `ready` observation against these conditions.

  A failure stops the campaign and is reported as FAIL, never as a
  descriptive figure.

## 7. Attempts

There is **one session and one valid attempt** (D7 disposition). If a
correctness gate fails or a REGRESSION has a code cause, the defect goes back
to development; only the cells whose code path the fix changes are
re-collected on the new candidate, as an amendment to this plan. Nothing is
re-collected to improve an INCONCLUSIVE result.

**Identical repeat for a host problem, criteria fixed now.** The attempt is
invalid for host reasons, and is repeated once, identically (same frozen
candidate, matrix, tools, seeds, order and cap) after a fresh host restart,
only if one of these is recorded by the session script, and never on the basis
of the results:

1. any swap-in or swap-out between the before and after counters (or swap in
   use at start, which the script refuses);
2. a step refused or stopped by a host check (V1's thermal or power check, a
   thermal level other than `Great` or `OK` after the 15-minute wait, the
   machine leaving AC power, or a sleep recorded by `pmset -g log` during the
   session);
3. free disk space below the step threshold of section 5, or Docker or
   PostgreSQL unavailable for Q or Q-K4 after the one rerun the v1.3.0 script
   already allows (exit 4);
4. the host restarting or the session process being killed by something other
   than the session script.

The first attempt is then reported as NONCONFORMING with the recorded reason
and contributes no data; its results are not analyzed before the repeat is
decided. A correctness-gate failure, a REGRESSION or an INCONCLUSIVE result is
never a host problem. If the repeat is also invalid, collection stops and the
maintainer decides.

## 8. Budget and cap

**Recomputed after the D2 and D3 dispositions** (Q-K4 and K2 at 10⁶ added).
Sources, all on this host and toolchain:

- v1.3.0 attempt 3 (1 h 53 min for V1, V2 + N2 + N3, Q, Q-K4, D2 and N1): V1
  27 min, Q and Q-K4 about 25–30 min each, about 4 min per 12-pair
  `contention-probe` cell;
- the v1.2.0 duration trial: K2 `compact-bfs` 504 s for 2 pairs over six
  sizes, about 45 s per observation at 10⁶ vertices and degree 4; K1
  `compact-bfs` about 0.4 s per observation;
- the CF5 preparatory single-pair run (2026-11-24): at 10⁶ vertices and degree
  4, `ett` 8.6 s, `hdt` 26.8 s and `cluster-forest` 25.9 s per observation;
  K1 per observation about 4–5 s for `ett` (its slowest families), under
  0.5 s for the other engines.

| Block | Cells | Estimate |
| --- | --- | --- |
| V1 | 9 (frozen protocol, 108 pairs) | 27 min |
| V2 | 6 × 14 pairs | 12 min |
| K1 | 32 cells × 14 pairs | 41 min (`ett` about 35 of them) |
| K2 at 10⁵ | 4 cells × 14 pairs | 3 min |
| **K2 at 10⁶** | 4 cells × 14 pairs, about 213 s per pair over the 4 engines | **50 min** |
| KL | 4 cells × 14 pairs | 6 min |
| M1, G, A | 7 cells × 14 pairs | 28 min |
| Q | 1 | 30 min (Q cap 45 min) |
| **Q-K4** | 1 | **30 min** (Q cap 45 min) |
| B4 | 23 deciding + descriptive | 2 min |
| D1–D4 | | 25 min |
| M2–M4 | | 22 min |
| B1–B3 | | 12 min |
| P1–P2 | | 12 min (creating 10 000 graphs is setup, about 3 min) |
| Smoke, setup, thermal waits | | 15 min |
| **Total** | | **about 5.3 h** expected; **5.8 h** if Q and Q-K4 both use their full caps |

**The 4.0 h cap left no margin**: the expected duration exceeds it by 1.3 h.
**Cap: 6.0 host hours in a single session** (set by the maintainer on
2026-12-04, the minimum realistic value proposed): it covers the worst case of
both Q caps (5.8 h) with a small margin, and the expected duration with about
13 %. The K estimates come from
older candidates (CF5 and v1.2.0 code) and single or double pairs, so they are
the least certain part.

Cells still incomplete at the cap are `INCOMPLETE`, and the campaign does not
grow to finish them. Preparation (builds, matrix, freeze) is outside the
session. A duration trial of 2 pairs per block after the freeze decides
nothing; if it predicts more than the cap, collection does not start and the
maintainer decides, never by raising the cap without approval.

## 9. Tooling (built after approval, before the freeze)

- `scripts/v140q_matrix.py`: V2, K, M1, G, A in the CF5 schema, run by
  `run_cf5.py` and classified by `analyze_cf5.py`, with no rule change.
- `tools/contention-probe` revision 7: target a created graph by ID
  (`/v1/graphs/{id}/batch`, per-graph feeder routes), create it before the
  window; set the memory budget, rate limit and audit settings, and route the
  server log to a file; the arm checks of section 4.2.
- K: the CF5 harness and `cf5-core` (K1, K2), and `lifecycle-probes`
  `release-cells` (KL), each built against v1.3.0 and against the candidate;
  the lifecycle probes' lockfile updated offline for the candidate, refused
  unless only `knotrel-*` entries change (as in v1.3.0).
- A new descriptive runner, `scripts/run_v140q_storage.py`, for D, M2–M4, B and
  P, with the correctness gates of section 4.3, on the model of
  `run_v130q_snapshot.py`.
- `prepare_v140q.sh` and `run_session_v140q.sh`, on the model of v1.3.0, with
  the session rules of section 5 built in.
- A smoke run of every runner on a small graph before the freeze (no data
  used).

## 10. Carried items (knotrel#187 ledger)

| Item | Path changed in v1.4.0? | Treatment |
| --- | --- | --- |
| Q3 default mode FAIL (47.9 % at C = 16) | yes (feeder events and import path, hyper) | re-measured in Q |
| Q3 with `KNOTREL_MAX_CONCURRENT_QUERIES=4` (#87), PASS in v1.3.0 | admission and query limiter unchanged; feeder path changed | re-measured in Q-K4 (D2 disposition) at 16 and 64 clients; the v1.3.0 result stays the historical reference |
| V1 `b1` and `b64` UNRESOLVED, lifecycle small INCONCLUSIVE_DISCLOSED | yes (request path, hyper) | re-measured in V1 |
| Hub 10k `events`, unqualified | lifecycle core write path changed | re-measured in B4; the disposition (no adopted reference, M1/M2) stays unless the maintainer changes it |
| B4 descriptive cells (`import-high` sparse 10k, `ops` sparse 100k) | as in v1.3.0 | descriptive only, in B4 |
| K3 L1–L3 p50 and L3 p99 | no (`compact-bfs` query code unchanged) | disposition stands |
| 11 TIMER_LIMITED metrics (K1, K3 S2, K4 of CF5) and `ett` TIMER_LIMITED | K1: the update path changed; K3, K4: no | cross-engine statements of CF5, not release regressions. Presented as **v1.3.0 evidence that still applies to the unchanged paths**, within the scope K measures (D5 disposition). K measures each engine against its own v1.3.0 version on the same families; if K finds a REGRESSION in an engine, the affected CF5 conclusion is reopened |
| `cluster-forest` C3 / C4 limitations | update path changed | as above (D5) |
| N1 reading (no time-to-ready gain at 100 000 nodes) | dispatch only | context for P1, not re-measured (D6) |

## 11. Maintainer decisions (2026-12-04)

Recorded from
[knotrel#188](https://github.com/knotrel/knotrel/issues/188#issuecomment-7404114067).
The proposals are in the [original](https://github.com/knotrel/knotrel-benchmarks/blob/8ce987ee233a0984808211e00f6b7483b09b26cf/results/v1.4.0-qualification/PLAN.md#11-maintainer-decisions-requested).

| | Disposition | Where applied |
| --- | --- | --- |
| **D1, thresholds** | Approved: 10 % time and throughput, 25 % p99, 20 % memory. For M1, G and A, both arms of each comparison are stated explicitly. | §4.2 |
| **D2, Q-K4** | Included, with the procedure already defined, at 16 and 64 clients. The report gives the feeder's events/s and its ratio to the unloaded rate. The v1.3.0 result stays the historical reference. | §3, §4.1, §10 |
| **D3, pairs and matrix** | 12 pairs and the reduced matrix approved, **plus K2 updates at degree 4 and 10⁶ vertices**. The interval rule for 12 pairs is fixed before collection, and every inconclusive outcome stays visible. | §4.1, §4.2a |
| **D4, new surfaces** | Approved: recovery times, residency, backup and catalog startup are descriptive. The correctness checks are decisive: a lost acknowledged write, a restore at the wrong commit, or a premature `ready` blocks the release. | §6 |
| **D5, CF5 statements** | Approved within the measured scope: presented as v1.3.0 evidence that still applies to the unchanged paths. A regression reopens the affected conclusion. | §10 |
| **D6, exclusions** | Approved if the diff on the final candidate confirms it, with the verified path recorded for each exclusion; core query time is kept separate from HTTP performance, which this campaign measures again. | §3 |
| **D7, session** | One session and one valid attempt. An identical repeat only for a host problem that invalidates the collection, under criteria fixed beforehand. The duration is recomputed with Q-K4 and K2 at 10⁶; if 4 h leaves no margin, the minimum realistic cap goes to the maintainer before the freeze. | §7, §8: **cap 6.0 h**, set by the maintainer on 2026-12-04 after the recomputation |

## 12. Outputs

`results/v1.4.0-qualification/` in this repository holds the freeze record,
the matrix, the analyses, `REPORT.md` and the decision record, with every
non-PASS result listed separately. Raw evidence goes to the private archive
under the evidence retention rules. The campaign page is
[v1.4.0 qualification](../../docs/campaigns/v1.4.0-qualification.html).

## 13. Pre-freeze amendments (2026-12-04, before any collection)

Found while building and smoke-testing the tooling (section 9), before the
freeze. No smoke figure is used as data. None of these changes a threshold, a
rule, a deciding cell or the cap.

- **A1, P2 at 10 000 graphs runs after the session's closing swap reading
  (step `P2X`).** On the candidate, each catalogued empty `source_managed`
  graph holds about 880 KB of server RSS (smoke: 6 MB empty, 230 MB with 250
  graphs, 893 MB with 1 000, 1.77 GB with 2 000), so 10 000 graphs need
  about 9 GB on this 16 GB host. Run inside the session, a swap there would
  make the whole session NONCONFORMING (section 7). P2X runs once the session
  readings are closed, with its own swap counters, under the same cap and
  correctness checks; its figures are descriptive like P2, and any swap is
  reported against P2X only. The per-graph RSS itself is reported as a
  finding (descriptive): it is not covered by the 64 KiB fixed accounted
  amount (`docs/http-api.md`, memory budgets: the per-graph windows are not
  accounted yet).
- **A2, admission settings for M2 and M3.** `KNOTREL_TENANT_MAX_PENDING_JOBS`
  (default 64) would refuse K = 128 simultaneous first requests with `busy`
  before the loader sees them. M2 and M3 set it, and
  `KNOTREL_MAX_PENDING_JOBS`, to 1 024; every memory and residency setting
  stays at the approved default. The storage runner's servers also set
  `KNOTREL_MAX_NODES` and `KNOTREL_MAX_EDGES` to `unlimited` (10⁶-node
  backups) and `KNOTREL_TENANT_MAX_GRAPHS` to 10 000 (M, P).
- **A3, one collector order.** `run_cf5.py` runs the whole matrix, the
  delegated cells included, in the order of section 5: V1 first, then V2, K1,
  K2, KL, M1, G, A, then Q, Q-K4 and B4 (matrix `block_order`). The session
  steps are `cf5`, `storage` (D, M2–M4, B, P) and `P2X`; the thermal wait
  runs before each step, and V1 keeps its own thermal and power checks.
- **A4, method details of section 4.3**, as implemented in
  `scripts/run_v140q_storage.py`:
  - writer clients are separate processes (one per client), each toggling
    edges of its own between base nodes congruent to its index, so every
    acknowledged operation changes the graph and the commit position counts
    them;
  - D3 kills the server with one more batch in flight; the gate accepts that
    batch as applied or not only if it was not acknowledged;
  - M3 clients write every 10th request (8 operations, `Idempotency-Key`,
    retried on `request_timeout`), so reloads are checked against
    acknowledged writes;
  - M4(c) builds the graph without a graph budget and restarts the server
    with the budget at 1.05 times the built graph's accounted bytes, because
    the upfront growth reservation refuses a build that close to the budget;
  - B1 at 10⁵ nodes requests the backup in the middle of a 14 s window of 4
    writers; B2 checks each restore against the acknowledged writes up to the
    backup's end position.

## 14. Re-freeze after the duration trial (2026-12-04, before any collection)

The first freeze,
[56b1a622](https://github.com/knotrel/knotrel-benchmarks/commit/56b1a622456bb807b5c0558cf153ae3913b2980a)
(candidate `31fb2a8`), was prepared and given a duration trial. The trial
stopped on a candidate defect, so no session ran on it. The freeze, its
prepare log and the trial outputs are kept as **preparatory evidence**. They
are not data.

**Defect.** In M3's random-order phase, a graph worker panicked in eviction
("user-provided comparison function does not correctly implement a total
order"). The graph then refused all work (409 `graph_unavailable`). The
eviction sorted its candidates by a last-used time that other threads keep
updating. In D4, one request answered `503 busy`, and the frozen rules
treated that as a stop.

**Maintainer decision** (option A, on
[knotrel#188](https://github.com/knotrel/knotrel/issues/188)):

1. Fix the eviction in knotrel, re-checking each chosen graph before it is
   unloaded, with a concurrent regression test. Done in
   [knotrel#286](https://github.com/knotrel/knotrel/pull/286), merged as
   `be53ba3`.
2. Apply amendment A5 below.
3. Align the 409 that a created graph gave while it restored with the
   approved 503 `unavailable` (A6).
4. Re-freeze on the corrected candidate, prepare again, and run a short trial
   that takes D4 and M3 to completion. Then, after the agreed host restart,
   run the single session within the 6.0 h cap.

The preliminary RSS and group-commit figures stay observations, to be checked
in the formal campaign.

**New candidate: knotrel main `be53ba398906cd2793ebb2db258bd8157049a3a6`.**
It is `31fb2a8` plus #286, which touches only `knotrel-runtime` (eviction)
and `knotrel-server` (the Loading answer, tests).
- `git diff 31fb2a8..be53ba3` is empty over `crates/knotrel-core`,
  `Cargo.lock`, `integrations` and `rust-toolchain.toml`.
- The section 3 scope and the D6 exclusions therefore hold unchanged. The
  `v1.3.0..be53ba3` diff over the section 3 paths is 68 files,
  +30 745 / −1 003.
- Every cell is collected on the new candidate in the single session. The
  matrix, seeds, order, thresholds and cap are unchanged.

- **A5, `503 busy` in blocks D1–D4 and B1.**
  - **Scope.** It applies only to `503` with code `busy`, the admission
    refusal of a full lane (or a tenant's pending-job quota).
  - **Why a retry is safe.** That refusal precedes any effect.
    - In the server, `Service::admit_on` refuses before a job starts. On the
      durable path the only earlier steps encode the request and digest its
      key, which changes nothing.
    - The knotrel test
      `a_durable_write_refused_at_admission_has_no_effect_and_its_retry_applies_once`
      shows no log record, no change and no idempotency entry. A retry with
      the same key is applied once, and a further retry replays the stored
      outcome.
  - **Retry rule, fixed now.**
    - The same logical request is sent again with the same body and headers.
      D and B1 writers send no `Idempotency-Key`, and keyed requests keep
      theirs.
    - At most **10 retries**, after waits of **1, 2, 4, 8, 16, 32, 64, 64,
      64, 64 ms**.
    - No retry is started once **2 s** have passed since the logical
      request's first attempt.
    - The logical request is then **exhausted**: not acknowledged, and its
      writer's model unchanged.
  - **Reported per observation (`a5`).**
    - Logical requests, attempts, busy refusals, retries and exhausted
      retries.
    - The end-to-end latency of the requests that met a busy, waits included.
    - The busy refusals of the serial requests (builds, the D3 tail).
    - Latency windows count each logical request once, end to end over its
      attempts.
  - **Reporting rule.** An exhausted retry does not stop the run. Any cell
    with an exhausted retry is reported as non-PASS, for a disposition.
  - **Unchanged.** Every other error code, and every check on lost or
    duplicated acknowledged operations, keep the approved rules. M2–M4, B2,
    P and the cf5 blocks are unchanged.
- **A6, Loading answer of created graphs.** A created
  `external/snapshot` graph restored at startup now answers 503
  `unavailable`, as `docs/http-api.md` documents
  ([knotrel#286](https://github.com/knotrel/knotrel/pull/286), with a test).
  P1 records the status codes it sees while a graph restores; it was a
  descriptive finding and stays one.

## 15. Amendment R1: targeted re-collection after attempt 1 (2026-12-04, drafted before any re-collection)

**Status: draft, written after the attempt 1 report and before any new
collection. Nothing is collected until the knotrel fix is merged and this
amendment is frozen with the new candidate (step 6 below).**

**Why.** Attempt 1 ([REPORT](REPORT.md)) found four deciding REGRESSIONs
against v1.3.0, and no correctness-gate failure. The maintainer approved the
recommended path on
[knotrel#188](https://github.com/knotrel/knotrel/issues/188) on 2026-12-04
("Sì, procedi"):

- **Items 1–3 and 5 (K1 `cluster-forest`):** option (a). The likely cause,
  the per-mutation `list_bytes` bookkeeping of
  [knotrel#270](https://github.com/knotrel/knotrel/pull/270) in
  `cluster_forest.rs`, is confirmed and fixed in knotrel. The K cells whose
  code path the fix changes are then re-collected on the new candidate, as
  section 7 allows.
- **Item 4 (V1 `core_sparse_traversal_10k_compact-workspace_warmed`):**
  investigated with a profiler and a short A/B. It is re-collected in the
  same session. It is accepted by name only if no cause in knotrel's code is
  found.
- **Items 6–11 and the release-note wording:** still open with the
  maintainer. This amendment changes none of them (rule 7 below).

### 15.1 New candidate and scope (fixed by rule now, filled in at the freeze)

1. **Candidate.** The knotrel `main` merge commit that contains the
   `cluster-forest` fix (and the item 4 fix, if one is made), called `R1`
   below. The reference arm stays the published v1.3.0, tag `v1.3.0` =
   `63f2cba9`, built with the same toolchain. The v1.3.0 binaries must
   match the hashes recorded for attempt 1
   ([binaries-sha256.txt](binaries-sha256.txt)).
2. **The diff decides the scope, never the results.** At the freeze,
   `git diff be53ba3..R1` is recorded over the section 3 paths, with each
   changed file mapped to the cells whose code path it changes. The cells
   that follow from that mapping are re-collected, and only those:
   - a change confined to the `cluster-forest` engine (its module under
     `crates/knotrel-core` and its tests) selects **every `cluster-forest`
     K cell**: the 8 K1 cells (the 6 families at 100 000 nodes and the 2
     dense families at 2 048 nodes) and the 2 K2 cells (degree 4, 10⁵ and
     10⁶ vertices). This includes the cells that passed in attempt 1,
     because their path changes too;
   - a change to code shared by several engines (for example
     `ConnectivityGraph`, `LifecycleGraph`, the memory accounting the engines
     share) selects the K cells of every engine that runs that code, and KL
     if the lifecycle path changes;
   - a change to `knotrel-server`, `knotrel-runtime` or another request
     path selects the cells of section 4 that run it (V2, M1, G, A, Q,
     Q-K4, B4, D, M2–M4, B, P), as the section 3 mapping did for attempt 1;
   - a commit on `main` between `be53ba3` and `R1` that is not part of the
     fixes counts exactly like a fix: its paths select cells by the same
     mapping.

   If the mapping selects anything beyond the `cluster-forest` K cells and
   V1, the extended scope and its duration go to the maintainer before the
   freeze. Nothing beyond the mapping is added.
3. **V1 is re-collected in full** with its frozen v1.0.0 protocol (9 cells,
   the same two plans and seeds 188110–188112 and 188120–188122), because
   the delegated collector runs its 9 cells together. How each V1 cell is
   read is fixed in 15.3.
4. **Unchanged paths keep attempt 1's results.** Every cell outside the
   scope keeps its attempt 1 class, now stated for `R1` too, with the verified
   unchanged path recorded (as D6). Attempt 1 stays in the report as
   measured. A re-collected cell's new result replaces its attempt 1 class
   for the release decision, and both are shown side by side.

### 15.2 Method (unchanged from sections 4.2a, 5 and 6)

- **K cells:** the same matrix entries as attempt 1 (arguments, rounds,
  seeds, 2 warmup pairs, metrics, thresholds of 10 %), with only the `cf`
  arm rebuilt from `R1`. **12 pairs** in fresh processes, interval
  `[r(3), r(10)]` (96.14 %), the classes and the CF5 measurement limit of
  section 4.2a. The order comes from the seeded schedule derived from the new
  matrix hash and `R1`'s SHA, as before.
- **V1:** the frozen v1.0.0 rule, 24 pairs, `[r(7), r(18)]`, with its
  UNRESOLVED and INCONCLUSIVE_DISCLOSED classes.
- **Correctness gates are decisive:** equal trace fingerprints and answers
  equal to the union-find oracle in every K observation. A failure stops the
  re-collection and blocks the release.
- **Session rules as section 5:** prepare, then the host restart, swap 0 at
  start, the load wait, a thermal wait before each step, V1 first, no other
  campaign or build on the host, Docker not needed. The validity criteria
  and the single identical repeat for a host problem are those of section 7.
- **No interim analysis, no extension, one attempt.** Nothing is
  re-collected again to improve a result. No pairs are added to resolve an
  INCONCLUSIVE result.

### 15.3 How each result is read (fixed now)

1. **`cluster-forest` K cells (items 1–3 and 5).** The R1 class is the
   class for the release. Every non-PASS R1 class (REGRESSION, INCONCLUSIVE,
   TIMER_LIMITED) goes to the maintainer by name. The CF5 `cluster-forest`
   statements reopened under section 10 (D5) are restored for `R1` only if
   every `cluster-forest` K cell is PASS, or TIMER_LIMITED with no class
   counted (as `hub-alternatives` was in attempt 1). Otherwise they stay
   reopened, and the report says which statement and why.
2. **V1 item 4, if the investigation finds a cause in knotrel's code and
   `R1` contains its fix:** the cell's R1 class is the class for the
   release.
3. **V1 item 4, if no cause in knotrel's code is found** (for example code
   layout, or an effect that the short A/B cannot attribute): `R1` does not
   change the cell's path, so its R1 figure is reported next to attempt 1 and
   decides nothing. Attempt 1's REGRESSION stands as measured and goes to the
   maintainer for acceptance by name, with both figures and the investigation
   notes. A PASS on `R1` never turns it into a PASS.
4. **The other 8 V1 cells:** the R1 figures are reported next to attempt
   1's. Where `R1` does not change a cell's path, its attempt 1 class
   stands (b1 UNRESOLVED and lifecycle small INCONCLUSIVE_DISCLOSED included,
   item 9). A cell whose R1 class is worse than its attempt 1 class
   (REGRESSION, INCONCLUSIVE or UNRESOLVED where attempt 1 was PASS) is
   listed by name for a disposition, whatever the cause. A better R1 class
   replaces nothing.
5. **Gates:** any K correctness failure is reported as FAIL and blocks the
   release.

### 15.4 Item 4 investigation (decides nothing by itself)

Done before the freeze, on the host but outside any session, with the light
method of the earlier campaigns:

- a profile (`sample`, with symbols resolved by `llvm-nm -C`) of the V1
  core workload on v1.3.0 and on the candidate;
- a short A/B of a few pairs of that one cell, on v1.3.0, `be53ba3` and
  any candidate fix, reading the paired direction only. The code-layout
  noise seen in earlier A/B runs on this host is stated with the figures.

The notes, profiles and A/B figures are kept as preparatory evidence. They
are not data, and they never replace a class. The investigation reports one
of two outcomes: a cause in knotrel's code, with a proposed fix for knotrel
(15.3 case 2), or no cause found (15.3 case 3).

### 15.5 Budget and cap

From attempt 1's own timings on this host: the 8 K1 `cluster-forest` cells
took 1.1 min (both arms, 14 pairs), the 2 K2 `cluster-forest` cells
13.1 min, and V1 27 min. With setup, smoke and thermal waits, about
**50 minutes**. **Cap: 1.5 host hours** in a single session. Cells still
incomplete at the cap are INCOMPLETE. A wider scope from 15.1 rule 2 comes
with its own recomputed estimate and cap, for the maintainer.

### 15.6 Steps

1. The fix is merged in knotrel (the coordinating session gives the merge
   commit). If the item 4 investigation finds a cause, its fix is merged too
   before step 3.
2. The item 4 investigation (15.4), recorded before the freeze.
3. The diff and scope record of 15.1 for `be53ba3..R1`.
4. Tooling: the R1 matrix is generated by `v140q_matrix.py` restricted to
   the selected cells, unchanged otherwise. The R1 session script is built
   on `run_session_v140q.sh`, with only the steps that 15.1 selects. A smoke
   run is done, and none of it is used as data.
5. Preparation: the candidate arm builds from `R1`. The reference arm is
   verified against attempt 1's hashes.
6. The freeze record `FREEZE-R1.json` (candidate, scope, matrix hash, tools,
   cap) is committed and announced on knotrel#188. **Collection starts only
   after this step**, after the host restart.
7. The session, then `REPORT-R1` and an update of `DECISION.md` with
   attempt 1 and R1 together. Every non-PASS result is listed for the
   maintainer.

### 15.7 Scope approved before the freeze (2026-12-04)

The scope record ([R1-scope.json](R1-scope.json)) maps the `be53ba3..15eb118` diff, which is
only `cluster_forest.rs`
([knotrel#287](https://github.com/knotrel/knotrel/pull/287)), to two sets of cells:
- the 10 `cluster-forest` K cells;
- the storage runner's `cluster-forest` observations, which run the changed engine code. This
  is the extension that 15.1 rule 2 sends to the maintainer.

**Approved by the maintainer on 2026-12-04:**
- R1 on candidate `15eb118`, with:
  - the 8 K1 and 2 K2 `cluster-forest` cells;
  - V1 in full, which decides nothing;
  - the 11 `cluster-forest` storage observations: D3 ×6, P1 ×3 and M4 ×2 (parts b and c).
- The D3 and P1 correctness checks stay decisive (section 6), and M4 stays descriptive. The cap
  is 1.5 h.

The storage runner selects the observations with `--engines cluster-forest`, which was added for
R1. With no option it runs all engines, as in attempt 1. Each selected observation keeps
attempt 1's seeds. M4 (a) sets no engine, so it is not re-run. The report keeps the results
measured on `15eb118` apart from those carried from attempt 1 on `be53ba3`.
