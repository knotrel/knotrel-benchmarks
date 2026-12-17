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

## v1.7.0 compared with v1.6.0

v1.7.0 ships the candidate `3b9ad2d`
([`3b9ad2dd`](https://github.com/knotrel/knotrel/commit/3b9ad2dd0e42d74f25beec79df8d2f28b52a3009));
the release commit
[`cc2883c`](https://github.com/knotrel/knotrel/commit/cc2883c71f28af699dd45ea18f1ef30774f205d4)
(knotrel#383, #384) differs from it only by version numbers and
documentation. It was released on 2026-12-15 (tags `v1.7.0` in both
repositories). The results were measured against the published v1.6.0
(`33ee0d6`), built from source with the same toolchain, on 2026-12-14
([campaign page](https://knotrel.github.io/knotrel-benchmarks/campaigns/v1.7.0-qualification.html)).

Only the PostgreSQL feeder changed since v1.6.0 (knotrel#380), so only the
feeder was measured:
- **Q3 and Q3P**: feeder catch-up under query load, v1.7.0 side by side with
  v1.6.0 in 12 pairs, each version with its own server and feeder;
- **Q5**: the query cost in steady state, with the feeder applying 1,000
  changes per second, the 1.7.0 feeder against the v1.6.0 feeder on the same
  server;
- **block F**: the catch-up and the queries running during it, the 1.7.0
  feeder against the v1.6.0 feeder on the same server, 12 rounds of a fixed
  20 s interval.

The server, core, storage and cluster code, `knotrel-core`,
`knotrel-storage`, `knotrel-cluster` and the toolchain are unchanged, so
those paths were not measured again; the v1.6.0 results and dispositions for
them still apply.

The qualification is **complete, with no exception** (maintainer,
2026-12-14,
[decision record](https://github.com/knotrel/knotrel-benchmarks/blob/086745cef56702ab87b3f994c148e3398f379941/results/v1.7.0-qualification/DECISION.md)):
- Q3 is **PASS**: the Q3 exception carried since v1.5.0 is closed;
- the side-by-side comparison with v1.6.0 under 16 query clients is
  **PASS**, and Q5 is **PASS**;
- no correctness gate failed;
- the query cost during the catch-up (block F, descriptive) is accepted as
  the cost of the shorter catch-up, and disclosed in the release notes.

A second feeder optimization (knotrel#381) was measured as a third arm of
block F. Against the first it gave +13.0 % events/s at 16 query clients
[−8.9 %, +27.2 %], with 2 of 12 rounds 26–27 % slower, so its registered
criterion is unresolved; the maintainer decided to ship the first
optimization alone. On 2026-12-17 the maintainer closed #381 without merge:
the first optimization stays the default, and an opt-in fast catch-up mode
is in the backlog as knotrel#399.

One Apple M3 host (8 cores, 16 GB, macOS), toolchain 1.100.0; server, feeder,
query clients and PostgreSQL 18 (Docker) on the same machine. The three
windows that count had no swap-out and no growth of swap used (rule A15).
Two earlier block F windows did not meet that rule; they are kept in the
report and decide nothing. The results hold for this host, these workloads
and these builds only.

### How to read these numbers

Every comparison is paired: Q3P runs 12 pairs in ABBA order, block F 12
rounds and Q5 6 rounds, each round running every feeder once in balanced
order. The figure is the median of the paired changes, with the
distribution-free interval of that median (coverage 96.14 % for 12 pairs or
rounds, 96.88 % for 6; not a 95 % interval). The median of the paired changes
can differ from the change between the two medians: for the query p95 during
the catch-up at 16 clients it is +49.7 %, while the medians go from 1.116 to
1.563 ms, +40.0 %.

Q3 is an absolute threshold on v1.7.0, computed on the medians of the 12
pairs: at least 50 % of the unloaded feeder rate kept with 16 query clients,
at least 25 % with 64. Q3P is PASS at 16 clients if the interval stays within
10 % of v1.6.0 or is better. Q5 requires query throughput of at least 90 % and
client p99 of at most 125 % of the v1.6.0 feeder, on the medians. The block F
classes are descriptive, against the release thresholds (10 %, 25 % for p99):
**BETTER** or **WORSE** when the whole interval is beyond the threshold,
**WITHIN** when it lies inside it, **INCONCLUSIVE** otherwise.

### Results

| Check | Outcome |
|---|---|
| Q3 feeder catch-up under query load (absolute threshold, default configuration) | **PASS**, the exception carried since v1.5.0 is closed: 82.4 % of the unloaded rate kept at 16 clients (threshold 50 %), 67.6 % at 64 (threshold 25 %). All 12 pairs met the rule, against 9 of 12 for v1.6.0 in the same window (56.9 % and 51.8 %) |
| Q3P feeder under 16 query clients, against v1.6.0 in the same window | **PASS**: +52.9 % events/s [+21.2 %, +73.2 %] |
| Q3P at 0 and 64 clients (descriptive) | 0 clients: PASS, +0.7 % [−1.6 %, +14.0 %]. 64 clients: PASS, +39.1 % [+20.7 %, +61.4 %] |
| Q5 query cost in steady state, 16 and 64 clients | **PASS**: query throughput 99.8 % and 99.4 % of the v1.6.0 feeder, client p99 97.6 % and 101.0 % |
| Correctness gates (block F, Q5, Q3P) | PASS |

**Catch-up and queries (block F, descriptive).** A backlog of 100,000
changes on a 100,000-node graph, `compact-bfs`, the same server for both
feeders, 12 rounds:

| | 16 query clients | 64 query clients |
|---|---|---|
| Feeder rate | **BETTER**, +63.3 % [+38.7 %, +73.0 %] | **BETTER**, +48.5 % [+24.1 %, +75.3 %] |
| Catch-up time | **BETTER**, −38.7 %, 0.91 → 0.58 s | **BETTER**, −32.7 %, 1.17 → 0.77 s |
| Queries completed by 2 s, 5 s and 20 s | WITHIN, within ±1.2 % | WITHIN, within ±0.7 % |
| Query p50, p95 and p99 over the 20 s | WITHIN, within ±1.5 % | WITHIN, within ±0.7 % |
| Query requests per second during the catch-up | **WORSE**, −27.1 % [−33.8 %, −17.6 %] | INCONCLUSIVE, −17.9 % [−20.2 %, −8.1 %] |
| Query p95 during the catch-up | **WORSE**, +49.7 % [+20.8 %, +63.5 %] | **WORSE**, +31.3 % [+22.0 %, +38.9 %] |
| Query p99 during the catch-up | **WORSE**, +47.2 % [+28.5 %, +56.6 %] | INCONCLUSIVE, +17.1 % [+8.6 %, +42.4 %] |
| Feeder CPU, feeder peak memory | BETTER, −41.6 %, −16.1 % | BETTER, −36.7 %, −16.5 % |
| Server CPU and peak memory | WITHIN | WITHIN |
| PostgreSQL CPU | INCONCLUSIVE, +9.1 % [−4.0 %, +18.8 %] | INCONCLUSIVE, +3.8 % [−3.8 %, +26.4 %] |

The faster feeder makes the server spend a larger share of a shorter
catch-up applying events, so the queries running during it are fewer and
slower; because the catch-up ends about a third sooner, the queries completed
over the first 2, 5 and 20 seconds are the same.

The [1.7.0 page of the performance site](https://knotrel.github.io/knotrel-benchmarks/releases/1.7.0.html)
shows every classified metric with its interval, class and disposition; the
results of the second optimization are in the campaign report.

### What this means for you

| If you | Then |
|---|---|
| Run a source-managed feeder under query load | The feeder catches up faster: with 16 query clients on a 100,000-node graph it keeps 82.4 % of its unloaded rate (Q3 PASS), and a backlog is applied about a third sooner than with v1.6.0. Measured with `KNOTREL_MAX_CONCURRENT_QUERIES` unset; other values were not measured on v1.7.0 |
| Have tight query latency targets during large catch-ups | While the feeder applies a backlog, the queries running at the same time are slower: with 16 query clients, about 27 % fewer requests per second and a p95 latency about 40–50 % higher, until the catch-up ends. Check this on your deployment |
| Run queries once the feeder is ready | Unchanged: query throughput and p99 within 3 % of v1.6.0 |
| Need durable writes, use the core library or try cluster mode | Unchanged since v1.6.0; the v1.6.0 results and dispositions still apply |

## Sources

- [v1.7.0 release notes](https://github.com/knotrel/knotrel/blob/main/docs/releases/v1.7.0-release-notes.md#performance-qualification).
- knotrel-benchmarks [`results/v1.7.0-qualification/REPORT.md`](https://github.com/knotrel/knotrel-benchmarks/blob/086745cef56702ab87b3f994c148e3398f379941/results/v1.7.0-qualification/REPORT.md),
  the [decision record](https://github.com/knotrel/knotrel-benchmarks/blob/086745cef56702ab87b3f994c148e3398f379941/results/v1.7.0-qualification/DECISION.md)
  and the [plan](https://github.com/knotrel/knotrel-benchmarks/blob/086745cef56702ab87b3f994c148e3398f379941/results/v1.7.0-qualification/PLAN.md).
- Earlier releases: [performance history](performance-history.md).
