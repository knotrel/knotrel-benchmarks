# Benchmark methodology

## Deterministic trace contract

The preserved ordered `ReferenceGraph` remains the reference backend. `chain-split-rejoin-v1` preserves
its original initial edges and operation sequence for a given nodes/rounds/seed.
`generate(kind, config)` returns initial edges and an ordered operation vector,
independent of the measured backend. Initialize **all** vertices `0..nodes`
before loading the undirected edges. Every link and cut in these traces must
return `changed = true`; queries carry topology-derived expected booleans.

`--trace-out NEW_PATH` writes compact JSON (trace schema 1) before warmup. It
refuses to overwrite existing files. The envelope contains workload, config,
initial edges and operations (`op`, `source`, `target`, and query `expected`).
Integers are JSON numbers: consumers must parse u64 losslessly, especially seed;
this is a benchmark interchange format, not the string-ID HTTP protocol.
The CLI also accepts a distinct [validated import envelope](scenarios/topology-zoo.md)
through `--trace-in`. Historical generated exports are not that import format.

The report contains FNV-1a-64 of the exact compact export bytes (including config
and expected answers), starting at 0xcbf29ce484222325 and multiplying by
0x100000001b3 modulo 2^64 after XOR with each byte. This is a stable diagnostic
fingerprint, **not** a collision-resistant proof. The baseline manifest also
records SHA-256 checksums of saved files. Trace identities do not depend on
warmup, repetition count or timings. Selection uses the original wrapping LCG;
modulo selection is biased and is not a statistical sampling guarantee.

## Workload families

Let n = vertices, r = rounds and d = the selected leaf's original degree.
The four historical base traces are sparse, undirected, simple and have 50% queries. Every round
restores the initial graph. Density at any point is 2m/(n(n-1)); reports include
initial density, edge count and maximum degree. Operation counts in each
repetition make the actual update/query ratio observable.

| Versioned name | Initial topology and edge range | Operations per round | What it exercises |
| --- | --- | --- | --- |
| `chain-split-rejoin-v1` | Path; m ranges n-2 to n-1; max degree 2 (1 at n=2) | 1 cut, 1 link, 2 queries | Cut a seeded bridge; query endpoints false then true. Only bridges. |
| `cycle-alternatives-v1` | Ring; m ranges n-2 to n; max degree 2 | 2 cuts, 2 links, 4 queries | Remove both edges at a seeded vertex. First cut has an alternative path; second isolates it. Queries to the opposite vertex: true, false, true, true. |
| `components-join-split-v1` | Two paths of floor(n/2) and ceil(n/2); m ranges n-2 to n-1; initial max degree 2 | 1 link, 1 cut, 2 queries | Seeded cross-component bridge joins then splits the paths. Query 0 to n-1: true then false. |
| `hub-alternatives-v1` | Star plus a path through leaves; initial m=2n-3; minimum m=2n-3-d; initial max degree n-1 | d cuts, d links, 2d queries; d=2 at leaf-path endpoints, otherwise 3 | Cut spoke first, then remaining incident edges to isolate a seeded leaf; restore in reverse. Query hub to leaf after each mutation. One false query per round traverses the large source component. |

Chain needs n>=2, others n>=6; all require r>=1. Only chain accepts n=2.
The hub is deliberately degree-skewed, **not** a fitted power-law distribution.
Cycle and hub exercise alternate paths but do not guarantee which deleted edge
is a maintained tree edge in a future backend; each backend should instrument
replacement searches separately. These families do not establish performance
on dense graphs, long-lived randomized churn, different query/update ratios,
real datasets, concurrent traffic or worst-case adversarial sequences.

## Correctness

Expected answers are constructed from topology, never read from the timed
backend. All updates change state and every query is checked outside its timer.
Integration tests replay all four families for n=6,7,12 with seeds 0,42,u64::MAX,
checking each mutation and query against a separate adjacency matrix and
Floyd-Warshall transitive closure. This O(n^3)-time, O(n^2)-space oracle is test-only;
it independently validates the generator, while the runtime checks the engine.
Determinism, changed seeds, invalid/overflowing sizes, stable export, overwrite
protection and CLI sampling counts have separate tests.

## Timing, warmup and repetitions

Defaults: one complete warmup replay and one measured repetition. Use
`--warmup 0` for no warmup; `--repetitions N` requires N>=1. Each replay builds a
fresh graph from the same trace. Warmups execute the same checks and timers and
discard their summaries. They warm process/allocator caches; they do not promise
steady-state CPU frequency or warm state inside the next graph instance.

Trace generation, export, initial graph construction and timing-buffer
allocation are excluded from operation and workload wall intervals. Each
operation interval includes the synchronous backend call, a compiler barrier and
clock overhead. Validation and sample insertion happen afterward. Wall time
also includes dispatch, checking and sample storage, but excludes final sorting
and graph destruction. It is not end-to-end service throughput. Each repetition
records `setup_ns` separately for vertex registration, backend construction and
initial edge loading; it is excluded from operation and workload wall intervals.

Report schema 2 replaces schema 1's single `measurements`/`workload_wall_ns` with
an ordered `repetitions` array. Each repetition retains separate cut/link/query
min, p50, p95, p99, max, count and total nanoseconds. Percentiles use nearest rank
ceil(p*n/100); samples are sorted after timing. Report all repetitions and their
variability; do not pool per-run percentiles or select the fastest run. No timer
overhead subtraction is applied. Very short updates can be timer dominated.

The harness retains O(n+r) trace storage and O(r) sample storage per replay;
report storage is O(repetitions). Export temporarily adds an O(n+r) JSON buffer.
There is no RSS measurement, memory budget estimator or engine-only allocation
accounting. Very large inputs can exhaust memory despite checked trace allocation.

## Initialization phase diagnostic

`cargo run --release --locked --bin initialization-profile -- --engine ett-scan
--workload chain-split-rejoin-v1 --nodes 100000` runs a separate, versioned
initialization-only report. The normal runner, trace fingerprints and existing
`setup_ns` output remain unchanged. The new runner reuses the same generated
workloads and adapter constructor; it does not implement bulk loading.

Each repetition generates and encodes its own input, then registers nodes and
inserts edges in original order. `total_initialization_ns` is a contiguous wall
interval from generation to ready graph. `setup_ns` retains the narrower
node-vector-through-edge-loading boundary (not identical instructions: initial
edge success is also checked). Dynamic replay is absent. `--validate` optionally
checks the dynamic suffix **after** all timestamps; use it for correctness only,
not build-only RSS. `--warmup` rebuilds both input and graph without reporting;
it is not the old full-replay warmup. Defaults are zero warmups, one repetition.

The phase fields partition the enclosing intervals exactly:

- `input_generation_ns`: generator including its inseparable validation/oracle
  work; not file parsing. Imported traces are not supported by this diagnostic.
- `trace_encoding_fingerprint_ns`: compact JSON encoding, FNV fingerprint and
  temporary byte-buffer disposal; no disk export.
- `node_vector_ns`: vertex-ID vector creation plus small timing bookkeeping.
- `adapter_validation_ns`: ordered ID-map construction and unique/nonempty
  checks, absent for the facade.
- `vertex_registration_ns`: empty backend construction, dispatch and node
  registration, not isolated `add_node` CPU time.
- `constructor_other_ns`: adapter wrapping/return and temporary validation-map
  destruction. Scratch creation for non-core adapters is also outside the
  registration loop; the diagnostic CLI restricts selection to BFS/ETT/HDT.
- `initial_edges_ns`: complete insertion loop, checks and final compiler barrier.
  ID lookup, allocation, connectivity classification, AVL links and incidence
  maintenance are **not** independently measurable here.
- `setup_other_ns`: checked residual for dispatch and timer/bookkeeping gaps;
  not a measured algorithmic phase or an estimate of total timer overhead.

Input-generation + encoding + setup equals total; all setup phases sum to
setup. No clock overhead is subtracted. `--timing whole` disables internal
phase clocks through the same construction path, retaining enclosing total and
setup timers; balanced independent process pairs assess instrumentation impact.
Do not assume exact arithmetic proves absence of measurement perturbation.

`--surface adapter` retains the historical raw-engine + temporary ordered-map
path. `facade` measures the existing `ConnectivityGraph` reference loop without
limits; `facade-limited` sets max_nodes=V and max_edges=initial E+1, including
presence/limit checks. These are separate baselines, not optimization arms.
Neither changes graph algorithms or public core APIs.

For peak memory use one engine, one repetition, warmup zero, no `--validate`,
in a fresh process under the platform time tool. The graph is live through
the timestamp; whole-process peak also includes generation/JSON, runtime and
reporting, **not** just graph heap. Do not infer per-phase memory or subtract
unrelated RSS peaks. No structural allocator/root-step instrumentation is
provided: conclusions stop at these phase boundaries.

The bounded Phase-0 collector uses only existing Python standard-library helpers:

```sh
python3 scripts/run_initialization.py results/NEW/calibration --stage calibration
python3 scripts/run_initialization.py results/NEW/baseline --stage baseline --calibration results/NEW/calibration
python3 scripts/run_initialization.py results/NEW/limits --stage limits --calibration results/NEW/calibration
```

Calibration is six balanced adjacent whole/phases pairs per backend on the
512-vertex dense graph (36 processes). Continue only if each backend's median
paired setup change is within +/-5%, its exploratory paired bootstrap 95%
interval is within +/-10%, and the largest unassigned setup residual is below
1%. This establishes suitability for coarse phase attribution, not equivalence
for sub-percent optimization claims. Failure stops collection without reruns.
Baseline is six independent trials per backend/topology: 100k path, 100k cycle,
100k two-component paths, and 512-vertex clique bridge (72 processes).
Limits is six balanced default/configured facade pairs per backend on the
100k path (36 processes). All use seed 42, one round, deterministic case shuffle,
one fresh process per observation, no warmup, and no dynamic replay. This is
not a warmed baseline or a broad scaling campaign.

The collector preserves raw JSON/stderr, commands, failures, source/binary
hashes, revisions, tracked patches and new Rust source snapshots. It checks
source/binary identity against calibration and rejects overwriting results.
Reports retain medians, min/max, quartiles and each paired delta; six trials
remain exploratory. No failed or unfavorable record is selectively rerun.

### Approved identical-path A/A validation

The separate `run_initialization_aa.py` implements **only Stage A** of the
[methodological review](experiments/2026-10-12-initialization-methodology-review.md).
It uses the existing reviewed executable without rebuilding it. Both members
of each pair use identical whole-mode arguments, environment, working directory,
and output handling; A/A-prime labels appear only in collector metadata.

```sh
python3 scripts/run_initialization_aa.py results/NEW_AA_DIRECTORY --prevent-idle-sleep
```

Use the sleep-prevention flag only with user approval. It holds a temporary
idle-sleep assertion and removes it on exit; it changes neither power settings
nor QoS. AC power remains mandatory. Source/binary/methodology identity, the
fixed schedule, and known host preconditions are checked before observations.
The collector stops on detected power/sleep/priority changes, known concurrent
build/test workloads, integrity failures, or child errors.

The sample count and all statistical thresholds are fixed in the approved
review: 24 pairs per backend, three sessions, 144 children. The first session
has 60 quiet seconds beforehand. Each later session follows a fixed 300-second
quiet gap, whose final 60 seconds satisfy its pre-session quiet requirement.
Records are buffered between the two children and written after the pair.
The complete schedule is archived before collection. All first/slow observations
are retained; criteria are evaluated once after the complete stage, separately
for setup and total initialization. Raw process diagnostics, host checks,
individual observations, distributions, and full-order SVG plots are retained.
Unavailable core-residency/frequency/QoS-class indicators are not inferred.

Tests use synthetic records and mocked child launches:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s scripts/tests -p 'test_initialization*.py' -v
```

Stage B is neither implemented nor automatically authorized, even if A/A passes.

### Optional bulk initialization mode

`initialization-profile` accepts `--init-mode incremental|bulk`. `incremental`
is the default and is exactly the historical behavior: reports from before this
option existed are unchanged, and their JSON schema is unchanged. `bulk` builds
the facade with the core's
[`ConnectivityGraph::try_from_edges`](../../knotrel/crates/knotrel-core/src/configuration.rs)
over the same ordered node vector and initial-edge list. It is a correctness
integration point for future bulk-versus-incremental experiments, **not a
demonstrated optimization**: the core call performs the same ordered
`add_node`/`link` work, and no timing comparison between the modes has been made.

```sh
cargo run --release --locked --bin initialization-profile -- \
  --engine hdt --surface facade --init-mode bulk --timing whole --validate
```

Supported and unsupported combinations are explicit; nothing is emulated:

| Request | Result |
| --- | --- |
| `bulk` with `--surface facade` or `facade-limited`, engines `compact-bfs`, `ett-scan`, `hdt` | Supported for distinct, non-self-loop initial edges (see the contract below). Limits are derived exactly as for incremental construction. |
| `bulk` with `--surface adapter` | Rejected. Adapter engines are raw/benchmark backends with no `try_from_edges`; bulk loading is not emulated. |
| `bulk` with `--timing phases` (the default timing) | Rejected. Registration and edge insertion are one core call, so those phases cannot be isolated without inventing a measurement. Use `--timing whole`. |
| `bulk` with other engines (reference, frozen baselines, third-party) | Rejected, as for incremental facade runs. |

Reports from `bulk` add `"initialization": "bulk"`; the field is absent in
incremental reports. The fingerprint, `initial_edges`, `config`, engine and
surface identities are unchanged, and `--validate` replays the same dynamic
suffix and oracle. The main `knotrel-benchmarks` dynamic runner has no
initialization-mode option: it measures only adapter surfaces.

Limitations and the exact compatibility contract:

- **Precondition.** Bulk loading is guaranteed equivalent to incremental loading
  only for initial edges that are pairwise distinct as undirected pairs and
  contain no self-loop. Every generated workload family satisfies this (tested).
  The core ordered loop steps over duplicate edges, while the incremental harness
  stops at the first duplicate, so the two would otherwise report different errors
  when a duplicate precedes a self-loop or a node/edge-limit failure.
- **Conforming inputs.** Both modes either succeed with the same graph or fail
  with the same core error (for example the node limit on `facade-limited` for
  an endpoint outside the node vector). Success versus failure is identical for
  *every* input, including violating ones; only the error identity can differ.
- **Violating inputs.** Bulk rejects them with an explicit error naming the first
  violation in input order, for example `bulk initialization requires distinct
  initial edges without self-loops: initial edge 1 (1, 0) duplicates edge 0`.
  This does not depend on the order of any later self-loop or limit error. Incremental
  mode is unchanged and still reports whichever failure it meets first (the
  duplicate-edge oracle error, a self-loop, or a limit error). Neither mode
  produces a report for such input, and they can disagree on the message.
- **Cost.** The precondition scan runs only after a failed bulk construction, never
  on the successful path, which performs the core call and one edge-count
  comparison. No per-edge validation was added to the construction being measured.
  Generated workloads cannot trigger the rejection; it is exercised by unit tests.
- Edge-limit failures cannot arise from the harness: `facade-limited` sets the
  edge ceiling to the initial edge count plus one. Edge-limit precedence is
  covered by the core and library-level differential tests.
- Endpoints outside the node vector are not rejected by either mode, so that
  existing behavior is unchanged; on `facade` both create them identically.
- Allocation failure is not a recoverable error in either mode (see the core
  documentation). Internal ETT/HDT diagnostic counters are not compared.
- Phase breakdowns, peak-memory attribution and any timing comparison are not
  provided for `bulk`. The closed Phase 0 measurement investigation is not
  reopened: its recorded executable and evidence were built from the earlier
  source, and this source change means the frozen A/A collector's source
  preflight would (correctly) refuse to run again.

Correctness tests (no timing) live in
[`tests/bulk_initialization.rs`](../crates/knotrel-benchmarks/tests/bulk_initialization.rs)
and in the binary's unit tests: differential construction for every workload
family and engine, degenerate/duplicate/self-loop inputs, node and edge limit
failures with error precedence, identical dynamic continuations, CLI report and
schema compatibility, explicit rejection of unsupported combinations, and
regressions for duplicates before and after self-loops and limit errors.

## Reproducing the recorded local baseline

```sh
python3 scripts/run_baseline.py results/NEW_RUN_DIRECTORY
```

The standard-library-only script builds release with `--locked`, then runs all
four families sequentially at n=128,1024,4096, r=200, seed=42, one warmup and three
measured repetitions. One process handles each workload/size pair. It preserves
raw JSON, exported traces, source hashes, both revisions and dirty states,
tracked diffs, untracked Rust files, compiler, OS, CPU, RAM, build environment,
commands and executable checksum. It rejects changed source inputs during runs.
Use a new output directory. The script takes the executable path from Cargo build output, including custom
target directories, and requires the sibling checkout layout.

These in-process repetitions are not independent process trials. Run the script
again on a quiet machine to study process-level and scheduling variability.
The source manifest covers workspace Rust/build files, manifests, lockfiles,
toolchain and workspace Cargo configuration. It does not attest to every global
Cargo configuration, compiler environment override or external tool. Record
those separately if customized. Runtime Git state alone never attests to compiled
code. See [local results](../results/2026-09-26-macos/README.md).

## Future comparison adapters

Before comparing with GraphScope or another dynamic-connectivity engine:

1. Load identical graphs and replay the exact same exported update/query trace.
2. Match undirected semantics, duplicate handling and vertex lifetime.
3. Require every answer to see all preceding updates, including synchronization
   or waiting for incremental maintenance. Stale answers are not exact parity.
4. Validate answers independently before interpreting performance.
5. Distinguish a boolean connectivity query from materializing all component labels.
6. Report loading, update, state maintenance, compaction, synchronization and query
   costs separately, plus total lifecycle cost and memory.
7. Record software versions, workers, threads, hardware and monetary costs.

No validated live HTTP or GraphScope comparison is available. A deferred
GraphScope probe exists but has not been executed against a live engine. GraphScope's incremental
capabilities must be verified in an actual comparable experiment; do not assume
full recomputation. Beating this BFS alone establishes no commercial advantage.

## Embedded comparisons and cache protocol

`--engine` selects `reference-bfs` (default), `compact-bfs`, `dense-bfs`, `petgraph-dfs`,
`outils-hdt`, `all`, or an ordered comma-separated list. Multiple backends return
schema 3 with a `comparisons` array of schema-2 reports sharing one trace.
The `dense-bfs` and petgraph adapters reuse scratch storage but reset traversal
state each query. Outils maintains a connectivity index. The production compact core uses local per-call scratch and supports growing
vertices. All experimental indexed adapters
pre-register a fixed vertex universe; this does not test growing-node API parity.
ID translation and edge-handle bookkeeping are inside operation intervals.

`--query-repeats N` adds N immediate checked calls after each original query.
Their distributions appear separately in `repeated_queries`; original true/false
queries also have separate summaries. Repeats affect later cache state, so base
operation totals from these runs are not a separate unaugmented experiment.
With N repeats the executed query fraction is (N+1)/(N+2), versus 50% in the base
trace. Sample storage becomes O(r*(N+1)).

The collector supports `--process-trials`, `--cache-regimes fresh|warmed|both`,
`--engines`, and `--query-repeats`, as well as sizes/rounds/repetitions. Fresh means
zero deliberate replay warmups; warmed means one. Neither flushes hardware or
OS caches. Cases are shuffled deterministically and backend order rotates across
process trials. Four trials balance the positions of four backends, not every
cache interaction. Reports preserve all repetitions and process identities.
See the [comparison results](../results/2026-09-26-competitors/README.md) and
[adoption-based candidate selection](research/2026-09-26-competitive-landscape.md).

## Host swap activity

Swap occupancy (for example `sysctl vm.swapusage`) shows how much swap is in use, not
whether the host paged during a measurement. Campaigns frozen after v1.1.0 CF5
attempt 1 also record the system's cumulative swap counters (`vm_stat` `Swapins` and
`Swapouts` on macOS, `pswpin` and `pswpout` in `/proc/vmstat` on Linux) immediately
before the first and after the last measured observation, so that the delta covers the
whole measurement window. Per-process counters such as `ru_nswap` from
`/usr/bin/time -l` cover only the processes observed and do not replace them. CF5
attempt 1 recorded occupancy only; its report carries that limitation
(`results/v1.1.0-cf5/REPORT.md`, D1).

From the campaigns after v1.7.0, every window also runs the shared host preflight, samples
memory during the window and stops at the first swap-out, under the rules of
[Qualification host](qualification-host.md) ([#110](https://github.com/knotrel/knotrel-benchmarks/issues/110)).

## Per-release measurement policy

Adopted 2026-11-25 for releases after v1.1.0 ([knotrel/knotrel#186](https://github.com/knotrel/knotrel/issues/186)).
Performance is measured **per release, not per feature**. There are two kinds of
measurement campaign:

1. **Release qualification.** One campaign per release, run on the release
   candidate against the previous release. Its scope is the set of areas changed
   since the previous release tag: code under `crates/*/src`, `Cargo.lock`, the
   toolchain and server configuration defaults. Areas with no change get no cells;
   the freeze record lists them with the diff evidence ("no code change since
   vX.Y.Z"). A toolchain or dependency change puts every area it can affect in
   scope.
2. **Impact estimate.** A before/after comparison of one specific change, run only
   when its result decides whether the change is adopted (performance
   optimizations, alternative designs). It is scoped to the cells the change can
   affect. It informs adoption and does not qualify the release. An adopted change
   puts its areas in the scope of the release qualification.

These are not measurement campaigns under this policy and never produce
qualification data: **profiling** (diagnostic), **research experiments**, and
**external comparisons** with other systems, which use the candidate frozen by a
release qualification ([issue #15](https://github.com/knotrel/knotrel-benchmarks/issues/15)).
Feature stories do not carry measurement protocols of their own: a measurement item
in a story becomes a set of cells contributed to its release's qualification and
declared in that campaign's frozen protocol.

Rules:

- Criteria and thresholds are fixed before collection.
- The scope of a release qualification is derived from the diff against the
  previous release tag at freeze time and recorded in the freeze record.
- A carried non-PASS result (exception, INCONCLUSIVE, TIMER_LIMITED, documented
  limitation) is re-measured only inside a release qualification, and only if its
  code path changed. Otherwise it gets a written disposition citing the diff.
- Campaigns that share a host run serially, never concurrently. This covers impact
  estimates and release qualifications.
- Host swap activity is recorded with cumulative counters before and after the
  window ([Host swap activity](#host-swap-activity)).

**Sentinel set: none.** A release qualification does not add a fixed set of core or
server regression cells for areas the diff leaves unchanged. Indirect causes
(toolchain, dependencies, configuration defaults) are already changes under the
scope rule above. Recorded on 2026-11-25 under the maintainer's delegation for the
v1.2.0 plan; a later release may revisit it before its freeze, never after.

## Sustained scale experiments

`sustained-churn-path-v1` toggles seeded path edges; an ordered set of absent
boundaries answers queries independently. `sustained-churn-blocks-v1` connects
16-vertex cycles with bridges, toggles bridges and removes/restores one internal
cycle edge per selected block. Blocks stay internally connected. The oracle uses
missing bridge boundaries, not a measured engine. State persists across rounds.
Each round is 100 operations and `--query-percent 1..99` gives the exact query
count per round; the remainder are changed updates. A short trace may have no
links, in which case its latency field is null, not zero. Fixed operation counts
mean different numbers of updates and different fragmentation at different ratios.

`ett-scan` measures the opt-in deterministic AVL Euler-tour forest with an
exhaustive smaller-side replacement scan. It is not HDT. Reports include
`forest_stats` only for this backend: tree cuts, enumerated vertices, examined
non-tree incidences and replacements. Counters reset after setup and include
measured mutation work. Queries allocate no scratch; maintained connectivity is
valid state, not a cache to disable. The compact default remains unchanged.

`run_scale.py` runs one engine per fresh process, deterministically shuffling
cases. `fresh`/`warmed` remain replay policies, not CPU-cache states. The platform
time tool records whole-process peak RSS including generation, trace JSON export,
harness buffers, engine and any warmup. This cannot be called engine heap usage.
The collector normalizes macOS bytes / Linux KiB, saves stderr and commands, and
kills the entire measurement process group on timeout. Failed cases remain in
partial metadata and are not silently dropped. `summarize_scale.py` preserves one
row per process, including null operation categories and replacement counters.

## Candidate-pruned forest version

`ett-scan` now reports `knotrel-core/ett-pruned-v2`. A frozen benchmark-only copy
of the previous implementation is selectable as `ett-scan-v1`, preserving its
`knotrel-core/ett-scan-v1` identity and original token representation. Both run in
the same executable with the same adapter registration and timing boundaries.
Historical reports continue to identify v1, not the current ForestGraph.

For v1, `scanned_vertices` counts all vertices eagerly enumerated before checking
edges. For v2 it counts candidate-bearing vertices yielded before success or
exhaustion. It does not count AVL tokens traversed or ancestor repairs, so counter
ratios are not runtime speedups. The other replacement counters keep their
semantics. Pruning preserves the relative enumeration order of candidate vertices.
The `all` selector now contains seven backends; explicit lists preserve old suites.


## Dense bridge churn workloads

`dense-bridge-churn-v1` and `redundant-bridge-churn-v1` split n>=4 vertices
into fixed cliques of floor(n/2) and ceil(n/2) vertices. Internal edges load
before cross-clique edges. The first family starts with one bridge `(0, n/2)`;
the second starts with that bridge and `(1, n/2+1)`. Every update toggles one
bridge, selected by the seeded generator, and changes graph state. The redundant
family tracks its two bridges independently. State persists across rounds,
including when an odd update count leaves a bridge absent at a round boundary.

Each round contains exactly 100 operations with `--query-percent 1..99` queries
(default 50), using the sustained families' operation scheduling. Queries select
seeded random vertex pairs. Their topology oracle answers true exactly when the
vertices share a clique or at least one bridge remains. Small odd/even fixtures
with several seeds and ratios are validated by independent transitive closure.
The sparse and historical versioned traces retain their generation contracts.

With a=floor(n/2) and b=ceil(n/2), initial edge count is
`a*(a-1)/2 + b*(b-1)/2 + bridges`. These are explicitly synthetic **dense** stress
cases: generation and retained trace storage take O(n² + operations), with
checked edge/operation arithmetic and fallible vector reservations. Export and
backend setup also retain or process quadratic edge data. Large sparse-workload
node counts are unsuitable defaults here. The single-bridge family targets
repeated failed replacement searches; the second also exercises redundant
cross-clique connectivity. This is workload intent, not a performance result or
a guarantee about a backend's selected forest. The cases do not model production
distributions, and generation/setup are outside timed operation intervals.


### Knotrel HDT diagnostics

`hdt` records `knotrel-core/hdt-sparse-levels-v3`, a growing-node HDT implementation with
separate exact-level tree/non-tree aggregates. Each report's optional `hdt_stats`
contains tree_cuts, candidate_edges, replacements, tree_promotions,
non_tree_promotions and levels_visited. Setup counters are reset before replay.
The scale CSV prefixes these with `hdt_`; ETT fields stay unchanged, and absent
backend-specific counters remain empty. Optional diagnostics extend schema 2
without changing the trace format or old workload fingerprints. Interpret each
counter by its algorithm; equal values are not required between ETT and HDT.

Sparse HDT v3 materializes only touched upper-level vertices. Frozen `hdt-v2`
preserves the prior algorithm/layout under `knotrel-core/hdt-levels-v2`.
`hdt-profile` is a separate instrumented diagnostic binary; it reports structural
storage after registration, load and replay and groups cuts by promotion-counter
deltas. It must not contribute to normal timing tables. Vector capacities and
live ordered payload exclude B-tree/allocator overhead and are not RSS. See the
[v3 report](../results/2026-09-28-hdt-v3-sparse/README.md) for the measured tradeoff.

## Domain workloads

The [domain adapter contracts](scenarios/README.md) specify source provenance,
projection, timestamp batching, independent validation and cache experiments for
telecom, contacts and AML. Telecom import/replay is implemented and has a small
integration run; contacts and AML remain prospective contracts.
