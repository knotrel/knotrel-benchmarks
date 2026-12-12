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

## v1.6.0 compared with v1.5.0

v1.6.0 ships the final candidate `3968757`
([`39687577`](https://github.com/knotrel/knotrel/commit/39687577c729abc4a7ab6f9a7f7872671145661c));
the release commit
[`33ee0d6`](https://github.com/knotrel/knotrel/commit/33ee0d6838cd7e9eb263e81c3b705ebf4e0518b4)
(knotrel#375, #377) differs from it only by documentation. It was released on
2026-12-12 (tags `v1.6.0` in both repositories). The results were measured
against the published v1.5.0 (`0eba04d`), built from source with the same
toolchain, on 2026-12-11 and 2026-12-12, on the code paths that changed since
v1.5.0
([campaign page](https://knotrel.github.io/knotrel-benchmarks/campaigns/v1.6.0-qualification.html)):
- **the final candidate `3968757`**: feeder catch-up under query load (Q3),
  side by side with v1.5.0 in 12 pairs (Q3P), and the cluster-mode answer to
  requests sent to a node that does not own the graph (C1b);
- **the first candidate `833d07a`**: the request and feeder paths against
  v1.5.0 (V2). `3968757` is `833d07a` plus knotrel#376, which changes only
  the owner-hint cache of cluster mode
  (`crates/knotrel-server/src/cluster/owners.rs`); the V2 servers run
  single-node and never create that cache, so these results are transferred
  to `3968757` (amendment A2).

The first candidate was measured in full first. Its cluster-mode window found
that a node answered concurrent requests for a graph it does not own (421) at
about half the v1.5.0 rate (finding F1). It was fixed before the release, and
Q3P and C1b were measured again on `3968757`. The other results of `833d07a`
are kept in the report as historical evidence and decide nothing.

No storage, core or feeder code changed, and `knotrel-core`,
`knotrel-storage`, `knotrel-cluster` and the toolchain are unchanged, so those
paths were not measured again; the v1.5.0 results and dispositions for them
still apply.

The qualification is **complete with one continuing exception** (maintainer,
2026-12-12,
[decision record](https://github.com/knotrel/knotrel-benchmarks/blob/0c2d6da9b1fc2b9f1a026efaa2e3ee8cf60f563f/results/v1.6.0-qualification/DECISION.md)):
- the request and feeder paths pass against v1.5.0, 12 of 12 metrics, and no
  correctness gate failed;
- Q3, feeder catch-up under query load, is an official **FAIL**, measured in
  a conforming window: the v1.5.0 Q3 exception continues for v1.6.0, and the
  verdict stays FAIL;
- the side-by-side comparison of the feeder with v1.5.0 under 16 query
  clients is **INCONCLUSIVE**, and is disclosed.

One Apple M3 host (8 cores, 16 GB, macOS), toolchain 1.100.0; server, load
generators, PostgreSQL (Q3P) and etcd (C1b) on the same machine. The three
windows that count had no swap-out and no growth of swap used (rule A15):
V2 on `833d07a`, and Q3P and C1b on `3968757`. The v1.5.0 server was built
again for the `3968757` windows from the same commit, toolchain and flags,
and the two v1.5.0 builds have **different SHA-256**
(`7ab963135da6…` and `44aaa4c82cff…`); the cause is not explained. The v1.5.0
figures of Q3P and C1b come from the second build. The results hold for this
host, these workloads and these builds only.

### How to read these numbers

V2 runs v1.5.0 and the candidate 12 times each in fresh processes, in
balanced order; Q3P runs 12 pairs in ABBA order. The interval is the
distribution-free interval of the median paired change (coverage 96.14 % for
12 pairs; not a 95 % interval). For V2, PASS means the interval lies within
the tolerance approved before the campaign: 10 % for throughput, 25 % for p99
latency; it is a decision under a tolerance, not a significance test. Q3 is
an absolute threshold on the candidate, computed on the medians of the 12
pairs: at least 50 % of the unloaded feeder rate kept with 16 query clients,
at least 25 % with 64. Q3P compares the candidate's events per second with
v1.5.0 pair by pair; at 16 clients it is PASS if the interval stays within
10 % of v1.5.0.

### Results

| Check | Measured on | Outcome |
|---|---|---|
| V2 request and feeder paths against v1.5.0 (6 cells) | `833d07a`, transferred | 12 of 12 metrics PASS; every median throughput and p99 change within 1.5 % of v1.5.0, except one p99 that improved by 2.9 % (source-managed reads with `events` background: −2.9 % [−10.0 %, +0.0 %]) |
| Q3 feeder catch-up under query load (absolute threshold, default configuration) | `3968757` | **FAIL**, the v1.5.0 exception continues: 49.5 % of the unloaded rate kept at 16 clients (threshold 50 %), 44.0 % at 64 (threshold 25 %, met). 7 of the 12 pairs met the rule, against 10 of 12 for v1.5.0 in the same window. Only the default configuration was measured, with `KNOTREL_MAX_CONCURRENT_QUERIES` unset |
| Q3P feeder under 16 query clients, against v1.5.0 in the same window | `3968757` | **INCONCLUSIVE**: −3.7 % events/s [−13.6 %, +2.3 %]. In the same window v1.5.0 kept 56.5 % of its unloaded rate at 16 clients (47.3 % in its own qualification) |
| Q3P at 0 and 64 clients (descriptive) | `3968757` | 0 clients: PASS, +1.0 % [−4.2 %, +6.5 %]. 64 clients: **INCONCLUSIVE**, −2.9 % [−16.7 %, +9.3 %] |
| C1b correctness gates | `3968757` | PASS, 48 of 48 |

In the Q3P window the candidate kept 55 to 59 % of its unloaded rate at 16
clients in pairs 1 to 4, and 44 to 52 % in pairs 8 to 12; v1.5.0 did not
show that trend. The window does not say whether this is a difference between
the versions or drift of the host. The query and feeder code did not change
since v1.5.0, and is the same in `833d07a` and `3968757`.

**Cluster mode (descriptive; `3968757`).** Three nodes and a one-member etcd
on the same host, a durable graph of 100,000 nodes, 6 observations of 15 s
per case, the two versions run alternately:

| Requests sent to | Clients | Version | Answers/s | Median latency | etcd CPU per answer |
|---|---|---|---|---|---|
| a node that does not own the graph (421) | 1 | v1.5.0 | 1,063–1,094 | 866–888 µs | 382–418 µs |
| a node that does not own the graph (421) | 1 | v1.6.0 | 2,047–2,070 | 465–471 µs | 172–186 µs |
| a node that does not own the graph (421) | 16 | v1.5.0 | 5,327–5,480 | 2.43–2.48 ms | 343–362 µs |
| a node that does not own the graph (421) | 16 | v1.6.0 | 21,168–21,721 | 653–659 µs | 22 µs |

Every answer was a 421 with a valid hint naming the owner, and none was a
503. Requests sent to the graph's owner (200) are unchanged within the spread
between observations. Finding F1 of `833d07a` (2,678–2,740 answers per second
at 16 clients) is resolved. These are single-host figures with no network
latency, not deployment figures.

The [1.6.0 page of the performance site](https://knotrel.github.io/knotrel-benchmarks/releases/1.6.0.html)
shows every classified metric with its interval, verdict, disposition and the
candidate it was measured on; the C1b figures and the results of `833d07a`
are in the campaign report.

### What this means for you

| If you | Then |
|---|---|
| Upgrade from v1.5.0 and keep the default configuration | The request and feeder paths pass against v1.5.0; nothing else on the default single-node path changed |
| Run a source-managed feeder under heavy query load | As in v1.5.0, with 16 concurrent query clients on a 100,000-node graph the feeder can fall below half of its own unloaded rate (Q3 FAIL, the continuing exception): 49.5 % was measured with `KNOTREL_MAX_CONCURRENT_QUERIES` unset. Other values of that setting were not measured on v1.6.0, so these results say nothing about them; if you set it to catch up a backlog, evaluate it on your deployment, since it can reduce query throughput |
| Need durable writes, or use the core library | Storage and core are unchanged; the v1.5.0 results and dispositions still apply |
| Try cluster mode (experimental) | A request sent to a node that does not own the graph costs etcd about half the CPU of v1.5.0 with one client and about one sixteenth with 16, and about four times as many such answers are served with 16 clients |

## Sources

- [v1.6.0 release notes](https://github.com/knotrel/knotrel/blob/main/docs/releases/v1.6.0-release-notes.md#performance-qualification).
- knotrel-benchmarks [`results/v1.6.0-qualification/REPORT.md`](https://github.com/knotrel/knotrel-benchmarks/blob/0c2d6da9b1fc2b9f1a026efaa2e3ee8cf60f563f/results/v1.6.0-qualification/REPORT.md),
  the [decision record](https://github.com/knotrel/knotrel-benchmarks/blob/0c2d6da9b1fc2b9f1a026efaa2e3ee8cf60f563f/results/v1.6.0-qualification/DECISION.md)
  and the [plan](https://github.com/knotrel/knotrel-benchmarks/blob/0c2d6da9b1fc2b9f1a026efaa2e3ee8cf60f563f/results/v1.6.0-qualification/PLAN.md).
- Earlier releases: [performance history](performance-history.md).
