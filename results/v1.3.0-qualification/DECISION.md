# v1.3.0 qualification: release decision record

Two separate statements, which should not be confused:

1. **Campaign: attempt 3, FINAL** ([report](REPORT.md)). Candidate `051afb7`
   against published v1.2.0 on one Apple M3 host, 2026-12-01. Attempts 1 and 2
   were nonconforming for host reasons and contribute no data.
2. **Qualification of candidate `051afb7` for v1.3.0: ACCEPTED WITH
   EXCEPTIONS** (maintainer, 2026-12-01, recorded on
   [knotrel#187](https://github.com/knotrel/knotrel/issues/187#issuecomment-7324787086)).
   - This is **not** "all gates PASS". Deciding items: 41 PASS, no
     REGRESSION, one FAIL and three items without a verdict, each accepted
     with the disposition below. Q1, Q2, Q4 and Q5 are PASS in both
     query-limiter configurations.
   - Every original class, interval and threshold stands as computed.
     Nothing was converted into PASS and nothing was measured again.

The per-item verdicts, with their intervals, are on the
[1.3.0 page of the performance site](https://knotrel.github.io/knotrel-benchmarks/releases/1.3.0.html);
the user-facing summary is in
[performance by version](../../history/performance-by-version.md). This file
states only the release-level outcome; it changes no class.

## What was measured and what is released

| | |
|---|---|
| Measured candidate | knotrel `051afb74` (crate version 1.2.0 on `main`, never released as such) |
| Reference | published knotrel v1.2.0, tag `v1.2.0` = `446253ad45d62f07cda1812746dac40e2d6661eb` |
| Released | knotrel v1.3.0, release commit `3db99e5ba75acab03c33abb13f27d45b4058ad29` (knotrel#244, knotrel#245 and knotrel#251) |
| Delta between the two in `crates/`, `Cargo.toml`, `Cargo.lock`, `rust-toolchain.toml` | the version bump to 1.3.0 (workspace version, the three workspace dependency versions, four `Cargo.lock` lines), the crate READMEs and crate-level `//!` documentation comments, which compile to no code. No change to measured behavior. |

## Dispositions (maintainer, 2026-12-01)

- **Q3, default configuration.** `FAIL` is accepted: at 16 query clients the
  feeder keeps 47.9 % of its no-load rate against the 50 % threshold, on a
  single observation with no interval; at 64 clients 43.9 % against 25 %.
  With `KNOTREL_MAX_CONCURRENT_QUERIES=4`, Q3 is PASS (53.9 % and 51.8 %). For
  a feeder that must catch up a backlog under a query load similar to the
  measured one, knotrel recommends trying `KNOTREL_MAX_CONCURRENT_QUERIES=4`;
  for other loads the default stays. The bound can reduce query throughput and
  must be evaluated on the deployment (knotrel `docs/http-api.md`). The limit
  stays tracked in [knotrel#87](https://github.com/knotrel/knotrel/issues/87).
- **V1.** The three results are accepted with disclosure, without a new round
  of measurements. Each keeps its class:
  - `http_standalone_batch_b1_compact_bfs`: UNRESOLVED; primary PASS, request
    p99 [−37.3, +64.6] %;
  - `http_standalone_batch_b64_compact_bfs`: UNRESOLVED; primary PASS, RSS
    [−3.0, +25.5] %;
  - `http_lifecycle_compact_bfs_small`: INCONCLUSIVE_DISCLOSED,
    [−17.6, +32.8] %.

  These intervals leave open a relevant worsening of the metric concerned.
- **Hub 10k `events`.** Stays unqualified. Decision D2 re-measured
  `B4-http-events-compact-bfs-hub-10000`: +5.7 % [+4.2, +6.5] % against 25 %.
  In the frozen protocol the cell is outside the 23 deciding cells, with no
  verdict on the requirement, as in v1.0.0 and v1.2.0. Its reference sends the
  two hub chunks as two plain requests each (76 requests against the
  candidate's 74), so a reader querying the server directly can observe the
  state between them, and no atomic reference was adopted for `events`
  (knotrel `docs/design/hub-10k-lifecycle-reference.md`, decisions M1 and M2).
  The figure is published; the requirement keeps its disposition.
- **N1, snapshots** (descriptive, D3). Approved wording for users: in the
  loopback test with 100,000 nodes, the time to reach `ready`, including
  catching up the feeder's events, was 1.07 to 1.50 times that of a full
  rebuild on three of the four engines. On `hdt` the measurement did not
  distinguish the two times. To size recovery, measure both modes with your
  own data source and load.
- **B4 descriptive cells.** `import-high` sparse 10k (REGRESSION, +393 %) and
  `ops` sparse 100k (INCONCLUSIVE, +22 %), against their frozen non-equivalent
  reference arms, repeat the v1.0.0 and v1.2.0 disclosures. No release
  verdict.

## Release-level outcome

The maintainer's decision authorizes preparing the release. Tag and
publication are separate steps of the knotrel release procedure.
