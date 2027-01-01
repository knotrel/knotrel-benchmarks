# Knotrel benchmarks

Reproducible workloads, measurement tools and recorded evidence for
[Knotrel](https://github.com/knotrel/knotrel), an in-memory engine for exact
connectivity in undirected graphs whose edges are inserted and deleted.

This repository answers three different questions, and its reports are kept
separate accordingly:

1. **Release regression qualification:** did a release candidate regress
   against the previous release on a fixed, pre-approved set of cells?
2. **Engine and competitor comparison:** how do Knotrel's engines compare with
   each other and with an external library on identical traces?
3. **Algorithm experiments and diagnostics:** did a specific code change or
   instrumentation behave as intended?

A result from one category does not answer another. Competitor rankings are
not release qualifications, and an algorithm experiment does not establish a
release-wide speedup.

## What is measured

- **Engines:** Knotrel `compact-bfs` (the default `Graph`), `compact-workspace`
  (opt-in caller-owned `BfsWorkspace`), experimental `ett-scan` (Euler-tour
  forest) and experimental `hdt` (Holm–de Lichtenberg–Thorup), compared with
  the external `petgraph-dfs` adapter. [Methodology](docs/methodology.md#embedded-comparisons-and-cache-protocol)
  lists further historical adapters.
- **Workloads:** deterministic synthetic families (chain, cycle, component and hub
  families; sustained churn on paths and blocks; dense and redundant bridge
  churn) and
  an imported Topology Zoo trace (Cogentco outages). See
  [scenarios](docs/scenarios/README.md), the
  [Topology Zoo adapter](docs/scenarios/topology-zoo.md) and
  [domain source selection](docs/research/2026-10-03-domain-scenarios.md).
- **Release qualification** additionally drives the `knotrel-server` HTTP
  service for batch and source-managed lifecycle cells.

### Important limitations

- Engine comparisons time **embedded library calls**, not HTTP requests or
  end-to-end service throughput.
- Each report covers its own host, scales and operation mixes. Results do not
  transfer automatically to other hardware, topologies or sizes.
- Warmups warm process and allocator caches; no hardware or OS cache flushing
  is performed. RSS covers the whole process, including the harness.
- Per-run percentiles are never pooled, and the fastest run is never selected.
  Very short operations can be timer-dominated.
- Every recorded report below was measured on macOS; each entry states the
  host details its report actually records.

See the [methodology](docs/methodology.md) for timing boundaries, correctness
checks, trace interchange and further limitations.

## Evidence by release and purpose

### v1.9.0: three campaigns, no performance qualification

v1.9.0 has no release performance qualification. It was measured side by side with
v1.8.0 inside the external comparison, and external comparisons never produce
qualification data ([methodology](docs/methodology.md)). Everything ran on one
Mac; nothing was measured on Linux. The campaigns measured development commits,
named in each report.

- **Comparison with v1.8.0, PostgreSQL and Neo4j:** no result shows v1.8.0 better
  beyond the margins, and queries that run during updates are much faster. This is
  not a general ranking of the three systems
  ([page](https://knotrel.github.io/knotrel-benchmarks/external/ext-connectivity-v1.9.0.html),
  [report](results/ext-connectivity-v1.9.0/report/REPORT.md)).
- **Replication:** none of 55,301 acknowledged writes was lost in 120 forced
  promotions at `in_sync`, and all 1,100 rounds of the fault tests passed
  ([campaign page](https://knotrel.github.io/knotrel-benchmarks/campaigns/v1.9.0-replication.html),
  [report](results/v1.9.0-replication/REPORT.md)).
- **TLS on the client listener:** what it costs on kept and on new connections
  ([campaign page](https://knotrel.github.io/knotrel-benchmarks/campaigns/v1.9.0-client-tls.html),
  [report](results/v1.9.0-client-tls/REPORT.md)).

### v1.8.0: correctness of cluster control-plane layout 2

v1.8.0 has no performance qualification. Its new cluster control-plane layout was qualified for **correctness**
on etcd 3.6.5 and 3.5.21, on one Mac, and every gate passed. In 48 runs with
faults under load, no acknowledged write was lost and no graph had two writers.
Nothing was measured on Linux
([campaign page](https://knotrel.github.io/knotrel-benchmarks/campaigns/v1.8.0-layout2-qualification.html),
[report](results/v1.8.0-layout2-qualification/REPORT.md),
[decision record](results/v1.8.0-layout2-qualification/DECISION.md)).

### Latest performance-qualified release: v1.7.0

v1.7.0 is compared with v1.6.0 on its candidate `3b9ad2d`; the release commit
`cc2883c` differs from it only by version numbers and documentation. Only the
PostgreSQL feeder changed. Q3, the feeder catch-up under query load, is
**PASS** in a conforming paired window against v1.6.0: the feeder keeps 82.4 %
of its unloaded rate at 16 query clients (target 50 %) and 67.6 % at 64
(target 25 %). This closes the Q3 exception carried since v1.5.0. Q5, the query
cost in steady state, is **PASS**. Against the v1.6.0 feeder, the 1.7.0 feeder
applies the backlog 63 % faster at 16 query clients and 49 % faster at 64, and
the catch-up is about a third shorter. The queries completed by 2, 5 and 20 s
are unchanged. While the catch-up lasts, the queries are slower (request p95
+40 % to +50 % at 16 clients); the maintainer accepted this as the cost of the
shorter catch-up. A second feeder optimization (knotrel#381) did not meet its
registered criterion at 16 clients and is not in 1.7.0; on 2026-12-17 the
maintainer closed it, keeping the first optimization as the default
(knotrel#399 tracks an opt-in fast catch-up mode). The qualification is
**complete, with no exception**
([campaign page](https://knotrel.github.io/knotrel-benchmarks/campaigns/v1.7.0-qualification.html),
[1.7.0 page](docs/releases/1.7.0.html),
[report](results/v1.7.0-qualification/REPORT.md),
[decision record](results/v1.7.0-qualification/DECISION.md)).

### Earlier evidence: v1.6.0 release qualification

v1.6.0 is compared with v1.5.0 on its final candidate `3968757`, on the code
paths that changed since v1.5.0. V2, the default request and feeder paths, is
**PASS** for 12 of 12 metrics; it was measured on the first candidate
`833d07a` and is transferred to `3968757` under amendment A2, because
`833d07a..3968757` changes only the owner-hint cache of cluster mode
(knotrel#376). Q3 in the default configuration, measured again on `3968757` in
a conforming window, is **FAIL** (49.5 % of the unloaded feeder rate kept at
16 query clients, target 50 %): the v1.5.0 exception continues and the verdict
is kept. The paired Q3P check against v1.5.0 at 16 clients is
**INCONCLUSIVE** (−3.7 % events/s [−13.6 %, +2.3 %]). C1b (descriptive) shows
cluster-mode 421 answers costing etcd about half the CPU of v1.5.0 at one
client and one sixteenth at 16; its correctness gates pass, 48 of 48. The two
v1.5.0 reference builds have different SHA-256, unexplained. The
qualification is **complete with one continuing exception**
([campaign page](https://knotrel.github.io/knotrel-benchmarks/campaigns/v1.6.0-qualification.html),
[1.6.0 page](docs/releases/1.6.0.html),
[decision record](results/v1.6.0-qualification/DECISION.md)).

### Earlier evidence: v1.5.0 release qualification

v1.5.0 is compared with v1.4.0 on its candidate `5a2d7fd`. Attempt 3 measured
cluster mode on `5a2d7fd` (window 3); every single-node result comes from
attempt 1 on `f361762` (windows 1 and 2) and is carried to `5a2d7fd` under
amendment A16, because `f361762..5a2d7fd` changes only server code that runs in
cluster mode (knotrel #350 and #351) and the single-node arm of C1a agrees
within 4 %. No comparison with v1.4.0 is REGRESSION and no correctness gate
failed. Q3 in the default configuration is **FAIL** (47.3 % of the unloaded
feeder rate kept at 16 query clients, target 50 %), accepted as a declared
exception with its verdict kept; a pre-registered paired Q3 window against
v1.4.0 is published as diagnostic evidence (INCONCLUSIVE at 16 and 64 clients,
NONCONFORMING under amendment A15). D-reg throughput INCONCLUSIVE, V1 `b1`
UNRESOLVED and the V1 lifecycle cell INCONCLUSIVE_DISCLOSED are accepted with
disclosure. The qualification is **complete with one declared exception**
([campaign page](https://knotrel.github.io/knotrel-benchmarks/campaigns/v1.5.0-qualification.html),
[1.5.0 page](docs/releases/1.5.0.html),
[decision record](results/v1.5.0-qualification/DECISION.md)).

### Earlier evidence: v1.4.0 release qualification

v1.4.0 is compared with v1.3.0 on its confirmed candidate `15eb118`, in two
collections: re-collection R1 measured the 10 `cluster-forest` K cells (9 PASS,
1 TIMER_LIMITED) and V1 on `15eb118`; every other result comes from attempt 1
on `be53ba3` and is carried to `15eb118` over paths the diff leaves unchanged
(knotrel#287 changes only `cluster_forest.rs`). One deciding result is
REGRESSION: V1 `compact-workspace` sparse traversal (+11.1 %), accepted by name
as a code-placement effect. INCONCLUSIVE, TIMER_LIMITED, UNRESOLVED and
INCONCLUSIVE_DISCLOSED results are accepted with disclosure; V1 `b64` is
published as attempt 1's PASS and R1's UNRESOLVED. No correctness gate failed.
The qualification is **accepted with exceptions**
([campaign page](https://knotrel.github.io/knotrel-benchmarks/campaigns/v1.4.0-qualification.html),
[1.4.0 page](docs/releases/1.4.0.html),
[decision record](results/v1.4.0-qualification/DECISION.md)).

### Earlier evidence: v1.3.0 release qualification

v1.3.0 is compared with v1.2.0 on its candidate `051afb7`, whose release code
it ships: attempt 3 of the v1.3.0 qualification. No deciding result is
REGRESSION; Q3 in the default configuration is FAIL at 16 clients (PASS with
the experimental `KNOTREL_MAX_CONCURRENT_QUERIES=4`), V1 `b1` and `b64` are
UNRESOLVED and the V1 lifecycle cell is INCONCLUSIVE_DISCLOSED, each kept with
the maintainer's disposition; hub 10k `events` stays unqualified. The
qualification is **accepted with exceptions**
([campaign page](https://knotrel.github.io/knotrel-benchmarks/campaigns/v1.3.0-qualification.html),
[1.3.0 page](docs/releases/1.3.0.html),
[decision record](results/v1.3.0-qualification/DECISION.md)).

### Earlier evidence: v1.2.0 release qualification

v1.2.0 is compared with v1.1.0 on its candidate `96c0689`, whose release code
it ships: attempt 4 of the v1.2.0 qualification and its K2/B4 supplement. No
deciding result is REGRESSION; Q3 with the experimental
`KNOTREL_MAX_CONCURRENT_QUERIES=4` is FAIL at 16 clients, and the results
without a PASS keep their classes with the maintainer's dispositions. The
qualification is **accepted with exceptions**
([campaign page](https://knotrel.github.io/knotrel-benchmarks/campaigns/v1.2.0-qualification.html),
[1.2.0 page](docs/releases/1.2.0.html),
[decision](https://github.com/knotrel/knotrel/issues/182#issuecomment-7254911856)).

### Earlier evidence: v1.1.0 regression qualification

v1.1.0 is compared with v1.0.0 by the regression checks of the existing
engines in the CF5 campaign (V1 under the frozen v1.0.0 experiment A protocol,
V2 under the CF5 rules): no result is REGRESSION or FAIL, and five checks are
left open with their original classes. The qualification is **accepted with
exceptions**; host swap activity was not verifiable and the results are
accepted by the maintainer with this limitation
([decision record](results/v1.1.0-cf5/DECISION.md),
[report](results/v1.1.0-cf5/REPORT.md)). The new `cluster-forest` engine,
opt-in and experimental, is compared with `compact-bfs`, ETT and HDT on the
[engine comparison page](https://knotrel.github.io/knotrel-benchmarks/engines/cluster-forest-cf5-02cba68.html).

### Earlier evidence: v0.3.0 regression qualification

The v0.3.0 release qualification
compared Knotrel `6a1267f` (candidate) with v0.2.0 sources `7e9becd` rebuilt
with Rust 1.100.0 (baseline), using one shared harness (`df635a1e`), HTTP
driver and collector (`580c7e44`: baseline/candidate mode of
[`run_p0_aa.py`](scripts/run_p0_aa.py), prepared by
[`prepare_bc_qualification.py`](scripts/prepare_bc_qualification.py); see
[collector validation](docs/collector-validation.md) for reader rules). It ran on a macOS 26.5.2
arm64 host, in nine cells covering `compact-bfs` and `compact-workspace`
core workloads, standalone HTTP batches and source-managed HTTP readiness.

Outcome: **7 PASS and 2 INCONCLUSIVE**, accepted with disclosure under the
release policy. HTTP batch B8 (median paired change −1.42%, interval −15.63%
to +12.09%) and HTTP lifecycle readiness (+8.02%, −11.46% to +21.97%) did not
pass and do not exclude regressions. PASS is a decision under a pre-approved
tolerance, not a significance test. No speedup is claimed.

The per-cell table is in the v0.3.0 release documentation
(`docs/releases/v0.3.0-release-notes.md` and `docs/performance-v0.3.0.md` in
Knotrel). The raw qualification reports are **not published** in either
repository. `ett` and `hdt` were not re-qualified.

### Hot-path audit after the v0.3.0 candidate

- **[Hot-path audit, 2026-11-15](https://github.com/knotrel/knotrel-benchmarks/blob/v0.4.0/results/hot-path-audit-20261114/README.md):**
  Knotrel `e1e1181` versus the audit's allocation and contention changes
  (unreleased; candidate code diff sha256 `8b579f7d…cc9d7`), Rust 1.100.0,
  Apple M3, 12 counterbalanced rounds with a same-binary A/A arm. Results are
  identical across arms; allocations per request fall 16.7–75.0%. 13 timing
  changes are confirmed faster, 1 is a marginal regression on an unchanged
  code path, 28 are inconclusive. It measures only this change set, not a
  release.
- **[Hot-path regression re-check, 2026-11-15](https://github.com/knotrel/knotrel-benchmarks/blob/v0.4.0/results/hot-path-recheck-20261115/README.md):**
  the one marginal regression above, re-measured with the same binaries over
  24 rounds, is inconclusive (+0.83% against a ±2.14% A/A bound) and does not
  reproduce.

### v0.4.0 candidate: observability overhead

- **[Metrics overhead (M6.5), 2026-11-15](https://github.com/knotrel/knotrel-benchmarks/blob/v0.4.0/results/metrics-overhead-20261115/README.md):**
  opt-in Prometheus metrics on versus off on the v0.4.0 candidate tree
  (unreleased), in-process router probe, Apple M3, 24 rounds with an A/A arm.
  All six scenarios pass the pre-approved budget (median ≤ 3%, 95% CI upper
  bound ≤ 6%); the largest cost is +1.28%. Logs are not measured by this
  campaign.

The hot-path and metrics-overhead campaigns above, and the v0.5.0–v0.7.0
qualifications, are kept at their release tags; the current release's
qualification is [`results/v1.7.0-qualification`](results/v1.7.0-qualification/DECISION.md).
See [results/README.md](results/README.md#earlier-release-evidence-at-tags).

### Historical engine and competitor comparison

- **[Five-engine ranking, 2026-10-09](results/ranking/README.md):** 74 cells,
  three process trials per engine, Knotrel engines versus `petgraph-dfs`.
  Recorded checkouts: core `d1cfb15` (before the v0.1.0 preview) and benchmarks
  `bf7ddb0`, plus the captured [lockfile patch](results/ranking/benchmarks.patch).
  The report records macOS but not the CPU model or Rust toolchain. Wins are
  split across all five engines (Compact Workspace 31, ETT 22, HDT 17, Compact
  BFS 2, petgraph 2), so **no engine wins universally** in this matrix. It does
  not measure v0.1.0, v0.2.0 or the v0.3.0 candidate.

### Historical algorithm experiments and diagnostics

- **[ETT scan-root hardware profile, 2026-10-12](results/hardware-profile/README.md):**
  72 paired before/after recordings of one ETT candidate on Apple M4 under
  Instruments CPU Counters, following its [protocol](results/hardware-profile/protocol.md).
  A dense positive control improved; path workloads reproduced variability, not
  a stable speedup or regression. The committed report does not record its own
  source revision or Rust toolchain: it reuses isolated builds whose provenance
  was kept outside Git. Its whole-process predecessor, kept in history at
  [`1567a4e2`](https://github.com/knotrel/knotrel-benchmarks/blob/1567a4e2adee8f3e35eae9923107505868b3f01d/results/2026-10-12-ett-hardware-profile-m4/builds.json),
  recorded core `86fb85a8` plus the candidate patch, benchmarks `a3504d6d`, and
  Rust 1.98.1 on `aarch64-apple-darwin`. The report keeps the ETT candidate isolated.
- **[Bulk initialization Phase 0](results/initialization/README.md):**
  instrumentation and calibration for `try_from_edges`; core `61a3556`, Rust
  1.98.1, Apple M4 with macOS 27.0.1. It **stopped after calibration**, so no
  initialization baseline is established.
- **[Automated evaluation snapshot](results/perf_evaluation_latest.json):**
  per-engine results for 13 workloads, committed 2026-10-13. The file records
  no source revision, host or toolchain; treat it as historical and do not use
  it as a release measurement.
- Experiment designs and policies: [before/after policy](docs/experiments/2026-10-04-before-after-policy.md),
  [connectivity campaign](docs/experiments/2026-10-04-connectivity-campaign.md),
  [HDT candidates](docs/experiments/2026-10-06-hdt-candidates.md),
  [bulk loading design](docs/experiments/2026-10-12-bulk-graph-loading-design.md)
  and [initialization methodology review](docs/experiments/2026-10-12-initialization-methodology-review.md).

Older runs, pilots and campaign traces remain in Git history; see
[results/README.md](results/README.md).

## Local layout

Keep both repositories in the same parent directory, named `knotrel` and `knotrel-benchmarks`. The workspace uses `../knotrel/crates/knotrel-core` as a path dependency, so edits in your local core are measured immediately.

Both workspaces pin Rust **1.100.0**, edition **2024** and resolver **3**. The sibling `knotrel-core` retains Rust **1.98.1** as its MSRV. Third-party dependencies are locked in Cargo.lock. The path dependency is intentionally not revision-pinned: record the exact core revision and diff with every result.

## Run

```sh
cargo run --release --locked -- --nodes 10000 --rounds 1000 --seed 42
```

Select a workload and save a reusable trace:

```sh
cargo run --release --locked -- --workload cycle-alternatives-v1 --nodes 4096 --rounds 200 --seed 42 --warmup 1 --repetitions 3 --trace-out cycle.trace.json
```

`--help` lists all families and flags. Defaults preserve the original chain sequence, with one warmup and one measured replay. Each repetition starts with a fresh graph. Trace output refuses to overwrite files. JSON report schema 2 stores latency summaries under `repetitions[i].measurements`, with separate cut/link/connected summaries; it also records topology and trace fingerprint.

See [methodology](docs/methodology.md) for topology, ratios, timing boundaries, trace interchange and limitations.

Reproduce a complete matrix:

```sh
python3 scripts/run_baseline.py results/NEW_RUN_DIRECTORY
```

## Development

```sh
cargo fmt --all -- --check
cargo clippy --workspace --all-targets --locked -- -D warnings
cargo test --workspace --locked
RUSTDOCFLAGS='-D warnings' cargo doc --workspace --no-deps --locked
```

All public items require English Rustdoc. Complex private code documents invariants and costs. See [methodology](docs/methodology.md) before comparing engines. CI checks out the sibling core repository; its Rust foundation must exist in the selected core revision first.

## Comparing backends

```sh
cargo run --release --locked -- --engine all --nodes 4096 --rounds 100 --query-repeats 1 --repetitions 3
```

Multiple engines produce schema 3 containing one schema-2 report per backend. Setup, original true/false queries and immediate repeated queries are reported separately. Repeats augment the workload; no hardware-cache flushing is implied.

For the full recorded protocol with independent process trials and rotated order:

```sh
python3 scripts/run_baseline.py results/NEW_COMPARISON --nodes 128 1024 4096 --rounds 100 --process-trials 4 --repetitions 3 --cache-regimes both --engines all --query-repeats 1
python3 scripts/summarize_comparison.py results/NEW_COMPARISON
```

`--engine compact-bfs` measures the default production `Graph`. The `all` selector includes all active backends. See the [historical engine ranking](results/ranking/README.md) for recorded numbers.

## Dynamic forest and scale workloads

`--engine ett-scan` selects the experimental maintained forest. For sustained churn and process memory measurements:

```sh
python3 scripts/run_scale.py results/NEW_SCALE_RUN --nodes 10000 100000 --query-percent 10 50 90 99 --rounds 20 --trials 2
python3 scripts/summarize_scale.py results/NEW_SCALE_RUN
```

One round is 100 operations for sustained families. RSS covers the whole process, including the harness.

## Experimental Knotrel HDT

`--engine hdt` selects `knotrel-core/hdt-sparse-levels-v3`, with separate `hdt_stats` promotion/search counters. HDT maintains multiple forests and uses more memory; its update bound is amortized. Dense stress families `dense-bridge-churn-v1` and `redundant-bridge-churn-v1` keep two cliques fixed and toggle one or two bridges.

```sh
python3 scripts/run_scale.py results/NEW_HDT_RUN --nodes 128 512 \
  --workloads dense-bridge-churn-v1 redundant-bridge-churn-v1 \
  --query-percent 50 99 --rounds 20 --trials 2 \
  --engines compact-bfs petgraph-dfs ett-scan hdt
python3 scripts/summarize_scale.py results/NEW_HDT_RUN
```

### HDT storage diagnostics

```sh
cargo run --release --locked --bin hdt-profile -- --engine hdt --nodes 512 --rounds 10 --workload dense-bridge-churn-v1 --query-percent 50
```

The JSON contains structural storage snapshots after registration, initial edges and replay, registration/loading stage durations, cumulative work counters and operation latency groups.

## Release archive checklist

Before each Knotrel release tag:

- Commit a versioned performance diff against the previous release, including
  absolute values, percentage changes, uncertainty, coverage gaps, original
  verdicts and explicit maintainer dispositions. Link the durable evidence and
  checksum manifest without exposing private archives.
- Record the product and benchmark release SHAs separately from the measured
  binary and tooling identities; document evidence applicability to the final SHA.
- After maintainer authorization, create and verify the same signed version tag
  in both repositories, pointing to their respective commits. Push the benchmark
  tag before the product publication tag and verify both remote references.
- Link the performance diff and both tags from the product release notes.

Follow the [product release procedure](https://github.com/knotrel/knotrel/blob/main/docs/releases/release-procedure.md)
for qualification and publication gates. A benchmark tag archives the report and
reproduction tooling; it does not change this crate's package version or turn
failed qualification results into passes.

## Performance website

The performance site lives in [`docs/`](docs/index.html) and is published at
https://knotrel.github.io/knotrel-benchmarks/. Its pages are generated from
validated JSON by `scripts/build_site.py`, never written by hand.

- **Release reports.** The series starts with **1.0.0 compared with v0.9.0**,
  the latest 0.9.x patch at campaign freeze. Its report is published: the
  qualification is **accepted with exceptions**, with every verdict shown as
  measured ([1.0.0 page](docs/releases/1.0.0.html),
  [decision record](results/v1.0.0-qualification/DECISION.md)). **1.1.0
  compared with v1.0.0** holds the regression checks of the existing engines
  from the CF5 campaign (V1, V2); its qualification is **accepted with
  exceptions** ([1.1.0 page](docs/releases/1.1.0.html),
  [decision record](results/v1.1.0-cf5/DECISION.md)), exported by
  `scripts/export_cf5_release_site.py`. **1.2.0 compared with v1.1.0** holds
  the v1.2.0 qualification of candidate `96c0689` (attempt 4 and its K2/B4
  supplement); its qualification is **accepted with exceptions**
  ([1.2.0 page](docs/releases/1.2.0.html),
  [decision record](results/v1.2.0-qualification/DECISION.md)), exported by
  `scripts/export_v120q_release_site.py`. **1.3.0 compared with v1.2.0** holds
  the v1.3.0 qualification of candidate `051afb7` (attempt 3); its
  qualification is **accepted with exceptions**
  ([1.3.0 page](docs/releases/1.3.0.html),
  [decision record](results/v1.3.0-qualification/DECISION.md)), exported by
  `scripts/export_v130q_release_site.py`. **1.4.0 compared with v1.3.0** holds
  the v1.4.0 qualification of the confirmed candidate `15eb118` (re-collection
  R1) with the results of attempt 1 on `be53ba3` carried over unchanged paths,
  each row naming its candidate; its qualification is **accepted with
  exceptions** ([1.4.0 page](docs/releases/1.4.0.html),
  [decision record](results/v1.4.0-qualification/DECISION.md)), exported by
  `scripts/export_v140q_release_site.py`. **1.5.0 compared with v1.4.0** holds
  the v1.5.0 qualification of the candidate `5a2d7fd` (window 3 of attempt 3
  and the paired Q3 window) with the single-node results of attempt 1 on
  `f361762` carried under amendment A16, each row naming its candidate; its
  qualification is complete with one declared exception, Q3, whose verdict
  stays FAIL (the entry's decision reads **accepted with exceptions**;
  [1.5.0 page](docs/releases/1.5.0.html),
  [decision record](results/v1.5.0-qualification/DECISION.md)), exported by
  `scripts/export_v150q_release_site.py`. **1.6.0 compared with v1.5.0**
  holds the v1.6.0 qualification of the final candidate `3968757` (Q3 and
  Q3P) with the V2 results of the first candidate `833d07a` transferred under
  amendment A2, each row naming its candidate; its qualification is complete
  with one continuing exception, Q3, whose verdict stays FAIL (the entry's
  decision reads **accepted with exceptions**;
  [1.6.0 page](docs/releases/1.6.0.html),
  [decision record](results/v1.6.0-qualification/DECISION.md)), exported by
  `scripts/export_v160q_release_site.py`. **1.7.0 compared with v1.6.0**
  holds the v1.7.0 qualification of the candidate `3b9ad2d`: Q3 and Q3P,
  which decide Q3 and close its exception, Q5, and block F, the 1.7.0 feeder
  against the v1.6.0 feeder on the same server with the descriptive classes
  BETTER, WORSE, WITHIN and INCONCLUSIVE; its qualification is complete with
  no exception (the entry's decision reads **accepted**;
  [1.7.0 page](docs/releases/1.7.0.html),
  [decision record](results/v1.7.0-qualification/DECISION.md)), exported by
  `scripts/export_v170q_release_site.py`. 1.7.0 is the
  latest published release.
- **Engine comparisons.** Engines measured on one build, not one release
  against another. The first is the v1.1.0 CF5 qualification of
  `cluster-forest` against `compact-bfs`, ETT and HDT on candidate `02cba68`
  ([page](docs/engines/cluster-forest-cf5-02cba68.html),
  [report](results/v1.1.0-cf5/REPORT.md)), exported by
  `scripts/export_cf5_site.py`.

- **Paper.** *Is a Dedicated Connectivity Service Worth It?* describes the
  comparison of Knotrel 1.7.0 with PostgreSQL and Neo4j
  ([PDF](docs/external/ext-connectivity-v1.7.0-paper.pdf),
  [LaTeX sources](papers/ext-connectivity-v1.7.0/),
  [data](https://doi.org/10.5281/zenodo.25598809)).

See [site maintenance and GitHub Pages setup](docs/SITE.md).

```sh
python3 scripts/build_site.py
python3 scripts/build_site.py --check
python3 -m http.server 8000 --directory docs
```
