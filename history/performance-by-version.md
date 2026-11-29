> **Migrated from knotrel** `docs/performance-by-version.md` on 2026-11-29 (maintainer decision on knotrel#182: benchmark
> documentation lives only in knotrel-benchmarks). Maintained here from that date: each performance-qualified release adds its
> comparison first, and the previous one moves unchanged to `performance-history.md` (knotrel release
> procedure and release surfaces).
>
> The text below is the last knotrel revision, [`57c35e8`](https://github.com/knotrel/knotrel/blob/57c35e8d4b17bfce2d9941419ef251a2a2a1d69c/docs/performance-by-version.md), unchanged except:
> - the relative links are absolute: to the migrated copy in this repository when the target moved too, otherwise to the knotrel file at `57c35e8`.
>
> Issue and pull request numbers written as a bare `#N` refer to knotrel (github.com/knotrel/knotrel).
>
> Every approved revision stays identifiable at its knotrel commit (newest first):

| Revision | Date | Commit |
|---|---|---|
| [`57c35e8`](https://github.com/knotrel/knotrel/blob/57c35e8d4b17bfce2d9941419ef251a2a2a1d69c/docs/performance-by-version.md) | 2026-11-25 | docs(release): prepare the v1.1.0 release commit (knotrel#192) |
| [`866d9a0`](https://github.com/knotrel/knotrel/blob/866d9a02ed1b1f617975ba1afa4c0c43a9363917/docs/performance-by-version.md) | 2026-11-25 | docs(engines): add the engine selection guide for 1.1.0 (knotrel#174) |
| [`223f04c`](https://github.com/knotrel/knotrel/blob/223f04c10b0af663b54e269e0970ee10ac1dc6b2/docs/performance-by-version.md) | 2026-11-22 | docs(release): prepare the v0.9.0 release commit |
| [`896e565`](https://github.com/knotrel/knotrel/blob/896e5654c96f0533c8fd115ce45c71f9f96d871e/docs/performance-by-version.md) | 2026-11-22 | docs(performance): record the v0.9.0 qualification outcome (roadmap 0.9.6) |
| [`72bd95b`](https://github.com/knotrel/knotrel/blob/72bd95b551d12a778b964d5c84ac3303681f14ee/docs/performance-by-version.md) | 2026-11-21 | docs: mark v0.8.0 as released |
| [`e3fc736`](https://github.com/knotrel/knotrel/blob/e3fc7361caf2f29dcf6870e8018b96414ebd927b/docs/performance-by-version.md) | 2026-11-21 | docs(release): record the reduced v0.8.0 qualification decision |
| [`9f933a7`](https://github.com/knotrel/knotrel/blob/9f933a783b043f9f44fd5de014c3c8a93c7922c3/docs/performance-by-version.md) | 2026-11-20 | docs(performance): compare only v0.7.0 with v0.6.0; move earlier releases to a history page |
| [`551b83f`](https://github.com/knotrel/knotrel/blob/551b83fd25ba1827bc831ac4e1a5ed99976ca934/docs/performance-by-version.md) | 2026-11-20 | docs(release): record the v0.7.0 qualification as accepted with exceptions |
| [`1a3166b`](https://github.com/knotrel/knotrel/blob/1a3166b9ab82083bd8ea335eb3e21902e3695d3d/docs/performance-by-version.md) | 2026-11-17 | docs(release): record the v0.6.0 publication and update install references |
| [`5db9ec4`](https://github.com/knotrel/knotrel/blob/5db9ec4738a7f90bf06a83ea12f35c0dab9ab538/docs/performance-by-version.md) | 2026-11-17 | docs(release): record v0.6.0 acceptance, release gates and tag mapping |
| [`01b7512`](https://github.com/knotrel/knotrel/blob/01b7512b8639ec1f0b9c94c08b9fc5cb7011bf68/docs/performance-by-version.md) | 2026-11-17 | docs(release): add the v0.6.0 draft release notes and record the qualification outcome |
| [`83785d1`](https://github.com/knotrel/knotrel/blob/83785d1f1db0667c0f203da0a6aa462e239900e6/docs/performance-by-version.md) | 2026-11-16 | docs(performance): add the v0.5.0 candidate to performance by version |
| [`556683c`](https://github.com/knotrel/knotrel/blob/556683c8beb1ffe90fbf645bcf7955880690df2c/docs/performance-by-version.md) | 2026-11-15 | docs: add performance-by-version summary and update power-grid tutorial for v0.4.0 |

---

# Performance by version

This page summarizes, for users, what the release qualification measured when
comparing the current release with the latest qualified release. It is a
brief extracted from the evidence in
[knotrel-benchmarks](https://github.com/knotrel/knotrel-benchmarks). The
release notes remain the authoritative statement.

Earlier comparisons are kept in the [performance history](performance-history.md).
Each was a separate campaign with its own rules, references and binaries, so
those results cannot be compared with this page or chained into a trend.

## v1.2.0 compared with v1.1.0

v1.2.0 was released on 2026-11-29. These results were measured on candidate
`96c0689`, whose release code v1.2.0 ships unchanged apart from the version
bump (`crates/`, `Cargo.toml`, `Cargo.lock`, `rust-toolchain.toml`), against
the published v1.1.0 built from source with the same toolchain, on
2026-11-29: attempt 4 of the v1.2.0 qualification and its K2/B4 supplement,
with the same frozen binaries
([campaign page](https://knotrel.github.io/knotrel-benchmarks/campaigns/v1.2.0-qualification.html)).

The qualification is **accepted with exceptions** (maintainer, 2026-11-29,
[knotrel#182](https://github.com/knotrel/knotrel/issues/182#issuecomment-7254911856)):
- no deciding result is a regression; one is a failure, Q3 with the
  experimental `KNOTREL_MAX_CONCURRENT_QUERIES=4`;
- the results without a PASS keep their class and are accepted with
  disclosure, each listed below with its interval.

One Apple M3 host (8 cores, 16 GB, macOS), toolchain 1.100.0; server, load
generator and PostgreSQL on the same machine; no swap activity, AC power, no
thermal warning. The results hold for this host, these workloads and these
builds only.

### How to read these numbers

Each paired check runs v1.1.0 and the candidate 24 times each in fresh
processes. The interval is the distribution-free interval of the median paired
change (coverage 97.73 %, not a 95 % interval); positive is slower or larger.
PASS means the interval lies within the tolerance approved before the
campaign: 10 % for times and throughput, 25 % for p99 latency, 20 % for
memory. It is a decision under a tolerance, not a significance test.
TIMER_LIMITED means the per-operation time is close enough to the timer's
resolution that the class could change within the measurement limit; it is
neither a pass nor a regression. Q and B4 are absolute criteria: Q on the
feeder under query load, B4 on the lifecycle cost within the candidate build.

### Results

| Check | Outcome |
|---|---|
| K2 core `connected` queries, random graphs of degree 4 and 16, 10⁴ to 10⁶ vertices (6 cells) | 6 PASS: −97.3 % to −99.8 % (for example 95.6 s → 293 ms at 10⁶ vertices, degree 4) |
| K2 graph updates, the same 6 cells | 6 PASS, within [−0.3 %, +6.2 %] |
| M2 server under concurrent reads, 16 and 64 clients | 6 PASS; p99 95.8 ms → 1.43 ms and 314.9 ms → 6.14 ms (medians); RSS [−13.4 %, −3.4 %] and [−9.7 %, +2.1 %] |
| K3 small component next to a large one (S2), p99 at 1 and 16 threads | 2 PASS: [−49.8 %, −42.8 %] and [−52.3 %, −41.2 %] |
| K3 long paths and cycles at 16 threads, p50 and p99 | 6 PASS (L1 p50 −18.9 %, L3 p50 −15.0 %) |
| K3 short queries (S1), p50 and p99 at 1 and 16 threads | 4 PASS |
| K3 long paths, p99 at 1 thread (L1, L2) | 2 PASS |
| K3 long paths and cycles at 1 thread | **4 INCONCLUSIVE**, accepted with disclosure: L1 p50 +5.1 % [+1.9 %, +12.0 %]; L2 p50 +5.2 % [−3.2 %, +10.9 %]; L3 p50 +10.3 % [+1.6 %, +19.7 %]; L3 p99 +1.3 % [−6.1 %, +29.7 %] |
| K1 core churn workloads (16 cells) | 13 PASS (`cycle-alternatives` −19.6 %, `components-join-split` −26.7 % at 10⁵); **3 TIMER_LIMITED**: churn-blocks 10⁴ [−4.6 %, −2.4 %], churn-blocks 10⁵ [+4.9 %, +6.9 %], churn-path 10⁴ [−16.6 %, −15.8 %] |
| K4 ID patterns, all engines (20 cells) | 14 PASS; **6 TIMER_LIMITED**, all within [−4.7 %, +2.9 %] |
| K3 S2 p50 at 1 and 16 threads | **2 TIMER_LIMITED**: 250 ns and 333 ns on v1.1.0, 83 ns on 1.2.0, within twice the 57.7 ns limit |
| M1 reused query scratch, 16 and 64 threads | PASS: at most 72.4 KiB kept per thread (limit 256 KiB), at most 3 allocations after warm-up (limit 25) |
| V2 server mixes (6 cells) | 12 of 12 metrics PASS |
| V1 core (4 cells) and HTTP batches b8 and b64 | 6 PASS |
| V1 HTTP batches b1 and b256 | **UNRESOLVED** at 24 pairs; PASS at 48 pairs (b1 [−4.7 %, +1.0 %], b256 [−3.4 %, +1.8 %]), accepted on the 48-pair PASS |
| V1 HTTP lifecycle, small | **INCONCLUSIVE_DISCLOSED**: time to ready +4.2 % [−20.7 %, +24.4 %] |
| Q, default configuration (recommended) | Q1, Q2, Q4, Q5 PASS; Q3 60.2 % at 16 clients and 47.7 % at 64 (thresholds 50 % and 25 %), reported; query throughput under feeder load about 47 times v1.1.0's |
| Q with `KNOTREL_MAX_CONCURRENT_QUERIES=4` (experimental) | Q1, Q2, Q4 PASS; **Q3 FAIL**: 48.9 % at 16 clients (one observation, no interval), 52.4 % at 64 |
| B4 lifecycle cost, 23 deciding cells | 23 PASS, including `metrics-ops` sparse 10k and the atomic hub 10k `ops` cell |
| B4 descriptive cells (no release verdict) | 9 PASS; `import-high` sparse 10k REGRESSION +379 %, `ops` sparse 100k INCONCLUSIVE +22 %, as in v1.0.0 |

The [1.2.0 page of the performance site](https://knotrel.github.io/knotrel-benchmarks/releases/1.2.0.html)
shows every metric with its interval, verdict and disposition as measured.

### What this means for you

| If you | Then |
|---|---|
| Upgrade from v1.1.0 and keep the default `compact-bfs` | `connected` queries are much faster on most measured graphs, and server tail latency under concurrent reads is far lower. Updates cost up to about 6 % more |
| Run long single-threaded queries on path- or cycle-like graphs | A slowdown is not excluded: up to about +12 % (L1), +11 % (L2) and +20 % (L3) at the median stays compatible with the data |
| Run a source-managed feeder under heavy query load | Keep `KNOTREL_MAX_CONCURRENT_QUERIES` unset: the default met the catch-up thresholds; with `4` the catch-up failed at 16 clients |
| Use node IDs with shared high or low bits (shard prefixes, timestamps) | The engines no longer slow down on them (knotrel#210) |
| Use `ett`, `hdt` or `cluster-forest` | Their ID-pattern cells (K4) are PASS or at the timer's resolution; the CF5 engine comparison predates the faster `compact-bfs` queries |

## Sources

- [v1.2.0 release notes](https://github.com/knotrel/knotrel/blob/main/docs/releases/v1.2.0-release-notes.md#performance-qualification).
- The maintainer's decision on [knotrel#182](https://github.com/knotrel/knotrel/issues/182#issuecomment-7254911856).
- knotrel-benchmarks [`results/v1.2.0-qualification/attempt4/REPORT.md`](https://github.com/knotrel/knotrel-benchmarks/blob/main/results/v1.2.0-qualification/attempt4/REPORT.md)
  and the [supplement report](https://github.com/knotrel/knotrel-benchmarks/blob/main/results/v1.2.0-qualification/attempt4-supplement/REPORT.md).
- Earlier releases: [performance history](performance-history.md).
