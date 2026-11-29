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

## v1.1.0 compared with v1.0.0

v1.1.0 was released on 2026-11-25. These results are the regression checks of
the CF5 campaign: the existing engines of build `02cba68` (crate version 1.0.0
on `main`, never released) measured against the published v1.0.0, built from
source with the same toolchain, on 2026-11-24 and 2026-11-25. 1.1.0 differs
from the measured build by documentation, CI, release checks, version lines,
the console's development tooling and one server dependency patch update
(`sonic-rs` 0.5.11 to 0.5.12); whether the results transfer to the 1.1.0
build is a separate maintainer decision. Binary identity with the measured
build and a new measurement of 1.1.0 are not claimed
([decision record](https://github.com/knotrel/knotrel-benchmarks/blob/main/results/v1.1.0-cf5/DECISION.md)).

The qualification of these results is **accepted with exceptions**:
- no check is a regression or a failure;
- five checks are left open: each keeps its class, and none is a regression
  or a pass;
- **host swap activity was not verifiable; the results are accepted by the
  maintainer with this limitation.** It applies to every result below, PASS
  included.

One Apple M3 host (8 cores, 16 GB, macOS 26.5.2), toolchain 1.100.0; server and
load generator on the same machine. The results hold for this host, these
workloads and these builds only.

### How to read these numbers

Each check pairs 24 runs of v1.0.0 and of the candidate in fresh processes.
The interval is the distribution-free interval of the median paired change
(coverage 97.73 %, not a 95 % interval); positive is slower or larger. PASS
means the interval lies within the tolerance approved before the campaign:
10 % for primary times and throughput, 25 % for p99 latency, 20 % for memory.
It is a decision under a tolerance, not a significance test, and not proof of
a speedup. V1 follows the frozen v1.0.0 protocol. V2 also applies the timer
rule: TIMER_LIMITED means the class could change within the measurement
limit, and it is handled as inconclusive.

### Results

| Check | Outcome |
|---|---|
| V1 core, sparse traversal and sustained churn, 10 000 nodes, `compact-bfs` and `compact-workspace` (4 cells) | 4 PASS |
| V1 HTTP standalone batches b8 and b256 | 2 PASS |
| V1 HTTP batch b1 | **UNRESOLVED**: window time PASS [−6.2 %, +9.0 %]; p99 request latency inconclusive [−41.9 %, +73.8 %] |
| V1 HTTP batch b64 | **UNRESOLVED**: window time PASS [−4.2 %, +3.4 %]; sampled peak memory inconclusive [0.0 %, +22.1 %] |
| V1 HTTP lifecycle, small | **INCONCLUSIVE_DISCLOSED**: time to ready [−18.3 %, +25.9 %] |
| V2 server mixes (6 cells, `compact-bfs`, lifecycle off and on) | 12 of 12 metrics PASS (throughput and p99 latency) |
| V2 `hdt`, `chain-split-rejoin` and `sustained-churn-path`, 100 000 nodes | 2 PASS |
| V2 `ett` (scan), the same two workloads | **TIMER_LIMITED** [−2.2 %, +1.8 %] and [−3.5 %, +2.6 %]; the class without the limit (PASS) is not counted |

The [1.1.0 page of the performance site](https://knotrel.github.io/knotrel-benchmarks/releases/1.1.0.html)
shows every metric with its interval and verdict as measured.

### What this means for you

| If you | Then |
|---|---|
| Upgrade from v1.0.0 and keep the default `compact-bfs` | The measured core and server workloads stayed within their tolerances, except the open checks below. No speedup is claimed |
| Serve HTTP batches of size 1 and depend on p99 latency | Not bounded against v1.0.0 (inconclusive) |
| Depend on peak memory with HTTP batches of size 64 | Not bounded against v1.0.0 (inconclusive) |
| Depend on the time to ready of a small lifecycle server | Not bounded against v1.0.0 (inconclusive) |
| Use `ett` | Two core workloads are at the timer's resolution: no regression was found, and none is excluded |
| Want to try `cluster-forest` | See below; it is new, so it has no release-to-release comparison |

### `cluster-forest` (an engine comparison, not a release comparison)

v1.1.0 adds the experimental `cluster-forest` engine; `compact-bfs` stays the
default. CF5 compared it with `compact-bfs`, ETT and HDT **on one build**: it
is faster on some workload families and slower on others. Two lifecycle
memory checks fail on the sparse 1 000-node graph (projected heap growth over
30 cycles +20.2 % and +14.6 %), accepted as a documented limitation. See
[Choosing an engine](https://github.com/knotrel/knotrel/blob/57c35e8d4b17bfce2d9941419ef251a2a2a1d69c/docs/choosing-an-engine.md) and the
[engine comparison](https://knotrel.github.io/knotrel-benchmarks/engines/cluster-forest-cf5-02cba68.html).

## Sources

- [v1.1.0 release notes](https://github.com/knotrel/knotrel/blob/57c35e8d4b17bfce2d9941419ef251a2a2a1d69c/docs/releases/v1.1.0-release-notes.md#performance-qualification).
- knotrel-benchmarks [`results/v1.1.0-cf5/DECISION.md`](https://github.com/knotrel/knotrel-benchmarks/blob/main/results/v1.1.0-cf5/DECISION.md),
  the decision record, and [`REPORT.md`](https://github.com/knotrel/knotrel-benchmarks/blob/main/results/v1.1.0-cf5/REPORT.md),
  the campaign report.
- Earlier releases: [performance history](performance-history.md).
