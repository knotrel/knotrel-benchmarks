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

## v1.4.0 compared with v1.3.0

v1.4.0 ships candidate `15eb118`. Its release commit `4b82cdd` equals the
candidate in `crates/`, `Cargo.toml`, `Cargo.lock` and `rust-toolchain.toml`
apart from the version bump to 1.4.0 and documentation; its release date is
still open. The results come from
two collections against the published v1.3.0 (`3db99e5`), built from source
with the same toolchain, on 2026-12-04
([campaign page](https://knotrel.github.io/knotrel-benchmarks/campaigns/v1.4.0-qualification.html)):
- **R1 on `15eb118`**: the 10 `cluster-forest` K cells, measured again after the
  fix of knotrel#287 (deciding), and V1 again (deciding nothing);
- **attempt 1 on `be53ba3`**: every other result. `15eb118` is `be53ba3` plus
  knotrel#287, which changes only `cluster_forest.rs`, so these results are
  carried to `15eb118` over paths the diff leaves unchanged.

The qualification is **accepted with exceptions** (maintainer, 2026-12-04,
[knotrel#188](https://github.com/knotrel/knotrel/issues/188#issuecomment-7422837569)):
- one deciding result is a regression, V1 `compact-workspace` sparse traversal,
  accepted by name as a code-placement effect;
- the three `cluster-forest` K1 regressions of attempt 1 were fixed (knotrel#287)
  and are PASS in R1;
- the results without a PASS keep their class and are accepted with
  disclosure, each listed below with its interval;
- hub 10k `events` stays outside the qualified scope.

One Apple M3 host (8 cores, 16 GB, macOS), toolchain 1.100.0; server, load
generator and PostgreSQL on the same machine; each collection in one session
after a host restart, no swap activity, AC power, no thermal warning, no sleep.
The results hold for this host, these workloads and these builds only.

### How to read these numbers

V1 runs v1.3.0 and the candidate 24 times each in fresh processes; V2, K1, K2
and KL 12 times each; M1, G and A compare two configurations of the candidate
12 times each. The interval is the distribution-free interval of the median
paired change (coverage 97.73 % for 24 pairs, 96.14 % for 12; not a 95 %
interval); positive is slower or larger. PASS means the interval lies within the
tolerance approved before the campaign: 10 % for times and throughput, 25 % for
p99 latency, 20 % for memory. It is a decision under a tolerance, not a
significance test. TIMER_LIMITED means the class could change within the
calibrated measurement limit; it is neither a pass nor a regression. Q and B4
are absolute criteria: Q on the feeder under query load, B4 on the lifecycle
cost within the candidate build.

### Results

| Check | Measured on | Outcome |
|---|---|---|
| K1 `cluster-forest` core churn (8 cells) | `15eb118` (R1) | 7 PASS, every interval within [−0.8 %, +3.3 %] (attempt 1 on `be53ba3`, before the fix: `chain-split-rejoin` +15.3 %, `cycle-alternatives` +16.3 %, `sustained-churn-path` +18.4 % REGRESSION, `components-join-split` INCONCLUSIVE); **`hub-alternatives` TIMER_LIMITED**, +0.4 % [−1.1 %, +1.9 %], limit 60.1 µs on 0.95 ms |
| K2 `cluster-forest` updates, 10⁵ and 10⁶ vertices | `15eb118` (R1) | 2 PASS, within [−0.6 %, +0.8 %] |
| K1 `compact-bfs`, `ett`, `hdt` core churn (24 cells) | `be53ba3` | 17 PASS; **`compact-bfs` `chain-split-rejoin` INCONCLUSIVE**, −4.7 % [−45.2 %, +40.6 %]; **6 TIMER_LIMITED** (5 `ett` families, `hdt` `hub-alternatives`), every median within ±1 % |
| K2 updates, `compact-bfs`, `ett`, `hdt` (6 cells) | `be53ba3` | 6 PASS, within [−0.2 %, +2.2 %]; query times descriptive, within ±1.3 % |
| KL lifecycle churn (4 cells) | `be53ba3` | **4 TIMER_LIMITED**, medians +0.3 % to +0.7 %, limits 9.2 to 12.0 ms on 86 to 184 ms |
| V2 server mixes against v1.3.0 (6 cells) | `be53ba3` | 12 of 12 metrics PASS |
| M1 memory budget of 8 GiB against none | `be53ba3` | 4 PASS; mixed writes cost about 5 % of throughput (+5.2 % [+5.1 %, +5.4 %]) and p99 +4.9 % |
| G per-graph routes against the default graph | `be53ba3` | 6 PASS; p99 lower on the per-graph read (−39.7 %) and feeder routes (−24.8 %) |
| A gateway identity: audit, rate limit (never reached) | `be53ba3` | 3 PASS; **A1-rate throughput INCONCLUSIVE**, cost +0.1 % [−14.6 %, +12.4 %] (p99 PASS) |
| V1 core cells and HTTP batches b8 and b256 | `be53ba3` | 5 PASS |
| V1 `core_sparse_traversal_10k_compact-workspace_warmed` | `be53ba3` | **REGRESSION**, +11.1 % [+6.3 %, +17.6 %] (tolerance 10 %), accepted by name as a code-placement effect: the hot query function compiles to identical code, only its alignment differs. R1 on `15eb118`: +5.5 % [+1.3 %, +9.8 %], descriptive |
| V1 HTTP batch b64 | `be53ba3`; R1 on `15eb118` | PASS in attempt 1 (the class), peak RSS +7.9 % [+6.1 %, +10.9 %]; **UNRESOLVED** in the descriptive R1 repetition: window and p99 PASS, peak RSS +7.0 % [+6.1 %, +25.4 %] against 20 %. Both are published |
| V1 HTTP batch b1 | `be53ba3` | **UNRESOLVED**, accepted with disclosure: window PASS [−6.0 %, +7.1 %], request p99 INCONCLUSIVE [−44.0 %, +65.4 %] |
| V1 HTTP lifecycle, small | `be53ba3` | **INCONCLUSIVE_DISCLOSED**, accepted with disclosure: time to ready −6.4 % [−17.6 %, +17.1 %] |
| Q, default configuration | `be53ba3` | Q1 to Q5 PASS; Q3 61.4 % at 16 clients (threshold 50 %) and 45.9 % at 64 (threshold 25 %): the v1.3.0 Q3 FAIL does not recur |
| Q with `KNOTREL_MAX_CONCURRENT_QUERIES=4` | `be53ba3` | Q1 to Q5 PASS; Q3 66.1 % and 44.4 % |
| Q5 query load against v1.3.0, same session | `be53ba3` | default: throughput ×1.32 and ×1.12, p99 ×0.84 (16 and 64 clients); with `4`: throughput ×1.28 and ×1.17, p99 ×0.60 and ×0.54 |
| B4 lifecycle cost, 23 deciding cells | `be53ba3` | 23 PASS |
| B4 hub 10k `events` (outside the qualified scope) | `be53ba3` | +5.5 % [+4.5 %, +7.1 %] against 25 %, descriptive |
| B4 descriptive cells (no release verdict) | `be53ba3` | 9 PASS; `import-high` sparse 10k REGRESSION +379 %, `ops` sparse 100k INCONCLUSIVE +20.5 %, as in v1.0.0 to v1.3.0 |

**Storage (correctness gates decisive, figures descriptive).** No gate failed:
no acknowledged write was lost, no restore or reload landed at the wrong
commit, no `ready` came too early, and 0 of 374,666 oracle pairs were wrong in
attempt 1. The 11 `cluster-forest` observations were measured again on
`15eb118` in R1 and passed every gate (0 of 52,111 oracle pairs wrong); the
others are from attempt 1. On the host tested, disk
sync limited durable writes and no throughput gain from group commit was
observed. The fixed accounting share is 64 KiB per graph; the observed RSS is
about 0.85 to 0.87 MiB per empty graph.

The [1.4.0 page of the performance site](https://knotrel.github.io/knotrel-benchmarks/releases/1.4.0.html)
shows every classified metric with its interval, verdict, disposition and the
candidate it was measured on.

### What this means for you

| If you | Then |
|---|---|
| Upgrade from v1.3.0 and keep the default configuration | Most server workloads, feeder catch-up and core updates measured within tolerance; the results without a PASS are listed above. One core query cell measured +11.1 % on a layout-sensitive binary (+5.5 % on the released candidate). For HTTP batches of 1 operation and for lifecycle readiness, a relevant worsening of p99 or time to ready is not excluded by the data |
| Use `cluster-forest` | After knotrel#287 its update workloads measured within ±1 % of v1.3.0 on the released candidate |
| Run a source-managed feeder under heavy query load | The default configuration now meets the catch-up thresholds; `KNOTREL_MAX_CONCURRENT_QUERIES=4` remains an option |
| Enable `KNOTREL_MEMORY_BUDGET` | Expect about 5 % less mixed-write throughput on the measured cell; reads are unaffected |
| Need durable writes | On the host tested, the disk sync bounded the durable write rate; measure on your storage |

## Sources

- [v1.4.0 release notes](https://github.com/knotrel/knotrel/blob/main/docs/releases/v1.4.0-release-notes.md#performance-qualification).
- The maintainer's decision on [knotrel#188](https://github.com/knotrel/knotrel/issues/188#issuecomment-7422837569).
- knotrel-benchmarks [`results/v1.4.0-qualification/REPORT.md`](https://github.com/knotrel/knotrel-benchmarks/blob/main/results/v1.4.0-qualification/REPORT.md),
  the [R1 report](https://github.com/knotrel/knotrel-benchmarks/blob/main/results/v1.4.0-qualification/REPORT-R1.md)
  and the [decision record](https://github.com/knotrel/knotrel-benchmarks/blob/main/results/v1.4.0-qualification/DECISION.md).
- Earlier releases: [performance history](performance-history.md).
