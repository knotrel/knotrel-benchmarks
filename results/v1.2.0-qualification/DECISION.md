# v1.2.0 qualification: release decision record

Two separate statements, which should not be confused:

1. **Campaign: attempt 4 and its K2/B4 supplement, FINAL**
   ([attempt 4 report](attempt4/REPORT.md),
   [supplement report](attempt4-supplement/REPORT.md)). Candidate `96c0689`
   against published v1.1.0 on one Apple M3 host, 2026-11-29.
2. **Qualification of candidate `96c0689` for v1.2.0: ACCEPTED WITH
   EXCEPTIONS** (maintainer, 2026-11-29, recorded on
   [knotrel#182](https://github.com/knotrel/knotrel/issues/182#issuecomment-7254911856)).
   - This is **not** "all gates PASS". Deciding items: 115 PASS, no
     REGRESSION, one FAIL, and 18 items without a PASS, each accepted with
     the disposition below.
   - Every original class, interval and threshold stands as computed.
     Nothing was converted into PASS and nothing was measured again.

The per-item verdicts, with their intervals, are on the
[1.2.0 page of the performance site](https://knotrel.github.io/knotrel-benchmarks/releases/1.2.0.html);
the user-facing summary is in
[performance by version](../../history/performance-by-version.md). This file
states only the release-level outcome; it changes no class.

## What was measured and what is released

| | |
|---|---|
| Measured candidate | knotrel `96c06892` (crate version 1.1.0 on `main`, never released as such) |
| Reference | published knotrel v1.1.0, tag `v1.1.0` = `57c35e8d4b17bfce2d9941419ef251a2a2a1d69c` |
| Released | knotrel v1.2.0, built from `main` after `96c0689` |
| Delta between the two in `crates/`, `Cargo.toml`, `Cargo.lock`, `rust-toolchain.toml` | the version bump to 1.2.0 (workspace version, `knotrel-core` dependency, two `Cargo.lock` lines) and documentation in the crate READMEs, which the code does not include. No change to measured behavior. |

## Dispositions (maintainer, 2026-11-29)

- **Q3.** `FAIL` stands for `KNOTREL_MAX_CONCURRENT_QUERIES=4` at 16 query
  clients: 48.9 % of the no-load rate against the 50 % threshold, on a single
  observation with no interval. At 64 clients `K=4` reaches 52.4 % and passes
  the 25 % threshold. The default configuration reaches 60.2 % and 47.7 % and
  is the recommended configuration for the qualified load. `K=4` stays
  experimental; knotrel `docs/http-api.md` states this. The observed limit
  stays open in [knotrel#87](https://github.com/knotrel/knotrel/issues/87).
- **K3.** The four `INCONCLUSIVE` results on long single-thread queries are
  accepted with disclosure, each with its median and interval (change of the
  query latency against v1.1.0):
  - L1 p50, 1 thread: +5.1 %, [+1.9, +12.0] %;
  - L2 p50, 1 thread: +5.2 %, [−3.2, +10.9] %;
  - L3 p50, 1 thread: +10.3 %, [+1.6, +19.7] %;
  - L3 p99, 1 thread: +1.3 %, [−6.1, +29.7] %.
- **TIMER_LIMITED.** The eleven metrics are accepted with disclosure. Each
  keeps its original class; the disclosure states the timer resolution limit
  (100 µs per aggregate; 57.7 ns for the K3 S2 p50 pair).
- **B4.** The descriptive disclosures for `import-high` sparse 10k
  (REGRESSION, +379 %) and `ops` sparse 100k (INCONCLUSIVE, +22 %), against
  their frozen non-equivalent reference arms, are confirmed. For hub 10k:
  `ops-atomic` is PASS on the measured trace, with isolation guaranteed to
  readers that go through the application reference. Hub 10k `events` stays
  unqualified.

Already recorded before the release decision:

- V1 `b1` and `b256`: UNRESOLVED at 24 pairs, accepted on their 48-pair PASS.
  The 24-pair class stays recorded.
- V1 lifecycle readiness (`compact-bfs` small): INCONCLUSIVE_DISCLOSED,
  accepted with disclosure.
