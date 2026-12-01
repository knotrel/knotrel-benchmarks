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

## v1.3.0 compared with v1.2.0

v1.3.0 was released on 2026-12-01. These results were measured on candidate
`051afb7`, whose release code v1.3.0 ships unchanged apart from the version
bump and documentation (`crates/`, `Cargo.toml`, `Cargo.lock`,
`rust-toolchain.toml`), against the published v1.2.0 built from source with the
same toolchain, on 2026-12-01: attempt 3 of the v1.3.0 qualification. Attempts 1
and 2 were nonconforming for host reasons and contribute no data
([campaign page](https://knotrel.github.io/knotrel-benchmarks/campaigns/v1.3.0-qualification.html)).

The qualification is **accepted with exceptions** (maintainer, 2026-12-01,
[knotrel#187](https://github.com/knotrel/knotrel/issues/187#issuecomment-7324787086)):
- no deciding result is a regression; one is a failure, Q3 in the default
  configuration, accepted;
- three V1 results without a PASS keep their class and are accepted with
  disclosure, each listed below with its interval. Their intervals leave open
  a relevant worsening of the metric concerned;
- hub 10k `events` stays unqualified.

One Apple M3 host (8 cores, 16 GB, macOS), toolchain 1.100.0; server, load
generator and PostgreSQL on the same machine; host restarted before the
session, no swap activity, AC power, no thermal warning. The system load was
still high from the restart when the session began (1-minute load 11.5); the
paired designs expose both arms to it, and no result is adjusted for it. The
results hold for this host, these workloads and these builds only.

### How to read these numbers

V1 and V2 run v1.2.0 and the candidate 24 times each in fresh processes; N2
and N3 compare two configurations of the candidate 12 times each. The interval
is the distribution-free interval of the median paired change (coverage
97.73 % for 24 pairs, 96.14 % for 12; not a 95 % interval); positive is slower
or larger. PASS means the interval lies within the tolerance approved before
the campaign: 10 % for times and throughput, 25 % for p99 latency, 20 % for
memory. It is a decision under a tolerance, not a significance test. Q and B4
are absolute criteria: Q on the feeder under query load, B4 on the lifecycle
cost within the candidate build. N1 (snapshots) is descriptive: it has no
threshold and no verdict.

### Results

| Check | Outcome |
|---|---|
| V2 server mixes against v1.2.0 (6 cells) | 12 of 12 metrics PASS, every interval within [−4.6 %, +3.0 %] |
| N2 gateway identity on against off (`read95-b8-c16-100k`) | 2 PASS: time per request [+0.6 %, +1.5 %], p99 [−0.6 %, +4.6 %] |
| N3 64 registered empty graphs against none | 2 PASS (throughput [−0.8 %, +0.2 %], p99 [−3.0 %, +1.5 %]); server RSS 35,560 → 88,528 KiB, about 828 KiB per empty graph (descriptive) |
| V1 HTTP batches b8 and b256 | 2 PASS |
| V1 HTTP batch b1 | **UNRESOLVED**, accepted with disclosure: window PASS [−4.8 %, +5.0 %], request p99 INCONCLUSIVE [−37.3 %, +64.6 %] (tolerance 25 %) |
| V1 HTTP batch b64 | **UNRESOLVED**, accepted with disclosure: window PASS [−3.2 %, +3.3 %], RSS INCONCLUSIVE [−3.0 %, +25.5 %] (tolerance 20 %) |
| V1 HTTP lifecycle, small | **INCONCLUSIVE_DISCLOSED**, accepted with disclosure: time to ready +4.0 % [−17.6 %, +32.8 %] (tolerance 10 %) |
| V1 core cells (descriptive under D1; no core function changed) | 3 PASS; `compact-workspace` sparse traversal INCONCLUSIVE_DISCLOSED [−6.3 %, +11.6 %] |
| Q, default configuration | Q1, Q2, Q4, Q5 PASS; **Q3 FAIL**, accepted: 47.9 % at 16 clients (threshold 50 %), 43.9 % at 64 (threshold 25 %), one observation each |
| Q with `KNOTREL_MAX_CONCURRENT_QUERIES=4` (experimental) | Q1 to Q5 PASS; Q3 53.9 % at 16 clients and 51.8 % at 64 |
| Q5 query load against v1.2.0, same session | default: throughput ×1.05 and ×1.00, p99 ×1.05 and ×0.99 (16 and 64 clients); with `4`: throughput ×1.07 and ×1.09, p99 ×0.74 and ×0.61 |
| B4 lifecycle cost, 23 deciding cells | 23 PASS, including the atomic hub 10k `ops` cell [−4.4 %, −2.8 %] |
| B4 hub 10k `events` (D2, no verdict on the requirement) | +5.7 % [+4.2 %, +6.5 %] against 25 %; the requirement stays unqualified, because the reference lets a direct reader see the state between two plain requests |
| B4 descriptive cells (no release verdict) | 9 PASS; `import-high` sparse 10k REGRESSION +393 %, `ops` sparse 100k INCONCLUSIVE +22 %, as in v1.0.0 and v1.2.0 |

**N1, snapshots (descriptive).** Source graph of 100,000 nodes and 199,994
edges, 6 pairs per engine, every pair checked against the source and an
independent union-find. Restore to ready (including catch-up of the feeder's
events) against a full rebuild, median and range of the paired ratios:
`compact-bfs` ×1.50 [1.47, 1.52], `ett` ×1.07 [1.06, 1.14], `hdt` ×1.03
[0.92, 1.10], `cluster-forest` ×1.20 [1.07, 1.25]. Snapshot files are
4.30 MB; taking one takes 67 to 71 ms.

The [1.3.0 page of the performance site](https://knotrel.github.io/knotrel-benchmarks/releases/1.3.0.html)
shows every classified metric with its interval, verdict and disposition as
measured.

### What this means for you

| If you | Then |
|---|---|
| Upgrade from v1.2.0 and keep the default configuration | The existing server workloads measured within tolerance. For HTTP batches of 1 and 64 operations and for lifecycle readiness, a relevant worsening of p99, RSS or time to ready is not excluded by the data |
| Run a source-managed feeder that must catch up a backlog under heavy query load | Try `KNOTREL_MAX_CONCURRENT_QUERIES=4`: on the candidate it met the catch-up thresholds, which the default missed at 16 clients. It can reduce query throughput; evaluate it on your deployment. For other loads keep the default |
| Enable `KNOTREL_AUTH=gateway-identity` | The authenticator added no overhead outside the tolerance on the measured cell |
| Create graph resources | Each empty graph costs about 828 KiB of server memory; the default graph's throughput and p99 did not change with 64 of them |
| Plan recovery with snapshots | In the loopback test with 100,000 nodes, reaching `ready` from a snapshot took 1.07 to 1.50 times a full rebuild on three of four engines; on `hdt` the two times were not distinguished. Measure both modes with your own data source and load |

## Sources

- [v1.3.0 release notes](https://github.com/knotrel/knotrel/blob/main/docs/releases/v1.3.0-release-notes.md#performance-qualification).
- The maintainer's decision on [knotrel#187](https://github.com/knotrel/knotrel/issues/187#issuecomment-7324787086).
- knotrel-benchmarks [`results/v1.3.0-qualification/REPORT.md`](https://github.com/knotrel/knotrel-benchmarks/blob/main/results/v1.3.0-qualification/REPORT.md)
  and the [decision record](https://github.com/knotrel/knotrel-benchmarks/blob/main/results/v1.3.0-qualification/DECISION.md).
- Earlier releases: [performance history](performance-history.md).
