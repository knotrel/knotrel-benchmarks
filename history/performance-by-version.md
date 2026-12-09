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

## v1.5.0 compared with v1.4.0

v1.5.0 ships candidate `5a2d7fd`: its release commit
[`0eba04d`](https://github.com/knotrel/knotrel/commit/0eba04dc446c557c33fe46b329eb36a4614882a8) (knotrel#366, knotrel#367)
differs from it only by tests, version numbers, documentation and the files
the `knotrel-cluster` package includes. It was released on 2026-12-09 (tags `v1.5.0` in both repositories). The results were measured against the published v1.4.0
(`b9f8bb6`), built from source with the same toolchain, on 2026-12-08 and
2026-12-09
([campaign page](https://knotrel.github.io/knotrel-benchmarks/campaigns/v1.5.0-qualification.html)):
- **attempt 3 on `5a2d7fd`** (window 3): cluster mode, including the cost of
  turning it on (C1a);
- **attempt 1 on `f361762`** (windows 1 and 2): every single-node result.
  `f361762..5a2d7fd` changes only server code that runs in cluster mode
  (knotrel #350 and #351); `knotrel-core`, `knotrel-runtime`,
  `knotrel-storage`, the toolchain and `Cargo.lock` are unchanged. These
  results are carried to `5a2d7fd` under amendment A16, and the single-node
  arm of C1a on `5a2d7fd` agrees with `f361762` within 4 %;
- **a paired Q3 window on `5a2d7fd`**, v1.4.0 and the candidate in one session:
  diagnostic evidence only.

The qualification is **complete with one declared exception** (maintainer,
2026-12-09,
[knotrel#189](https://github.com/knotrel/knotrel/issues/189#issuecomment-7551199766)):
- no comparison with v1.4.0 is a regression, and no correctness gate failed;
- Q3, feeder catch-up under query load, is accepted as a declared exception;
  its official verdict stays **FAIL**;
- the results without a PASS keep their class and are accepted with
  disclosure, each listed below with its interval;
- the C2 write pause is recorded as expected, and both of its figures are
  published.

One Apple M3 host (8 cores, 16 GB, macOS), toolchain 1.100.0; server, load
generator, PostgreSQL (window 2) and etcd (window 3) on the same machine. The
host was not restarted before the windows (deviation A2, approved with the
plan). 461.31 MB of swap was in use before window 1 and did not change; every
window had 0 swap-outs, which conforms to amendment A15, accepted as a
documented exception for this campaign. The results hold for this host, these
workloads and these builds only.

### How to read these numbers

V1 runs v1.4.0 and the candidate 24 times each in fresh processes; V2, G,
M1F and D-reg 12 times each; C1a compares cluster mode on against off on the
candidate 12 times. The interval is the distribution-free interval of the
median paired change (coverage 97.73 % for 24 pairs, 96.14 % for 12; not a
95 % interval); positive is slower, larger or, for throughput, a cost. PASS
means the interval lies within the tolerance approved before the campaign:
10 % for times and throughput, 25 % for p99 latency, 20 % for memory. It is a
decision under a tolerance, not a significance test. Q1 to Q4 are absolute
thresholds on the candidate, not comparisons with v1.4.0; Q5 compares the
query load with v1.4.0 in the same session.

### Results

| Check | Measured on | Outcome |
|---|---|---|
| V2 server mixes against v1.4.0 (6 cells) | `f361762` | 12 of 12 metrics PASS |
| G per-graph routes against v1.4.0 (3 cells) | `f361762` | 6 PASS |
| M1F memory budget, events, against v1.4.0 | `f361762` | 2 PASS: throughput cost +0.6 % [+0.1 %, +2.7 %], p99 +1.7 % [+0.3 %, +6.5 %] |
| V1 HTTP batches b8, b64 and b256 | `f361762` | 3 PASS |
| V1 HTTP batch b1 | `f361762` | **UNRESOLVED**, accepted with disclosure: window PASS +3.6 % [−6.2 %, +8.9 %], request p99 +29.1 % [−40.4 %, +73.1 %] (tolerance 25 %) |
| V1 HTTP lifecycle, small | `f361762` | **INCONCLUSIVE_DISCLOSED**, accepted with disclosure: time to ready −5.9 % [−17.0 %, +23.2 %] (tolerance 10 %) |
| V1 core cells (4, decide nothing) | `f361762` | 4 PASS, −1.9 % to +0.7 %; peak RSS 9.6 to 9.9 % lower |
| D-reg durable writes against v1.4.0 | `f361762` | ack p99 PASS, −0.2 % [−5.3 %, +6.0 %]; **batches/s INCONCLUSIVE**, accepted with disclosure: cost −3.7 % [−9.8 %, +18.2 %] (threshold 10 %). The median favours the candidate; only the upper end of the interval exceeds the threshold |
| Q1, Q2, Q4 (absolute thresholds) | `f361762` | PASS: Q1 marker p99 57.7 ms; Q2 12 of 12 observations; Q4 ready in 1.23 s at 64 clients |
| Q3 feeder catch-up under query load (absolute threshold) | `f361762` | **FAIL**, accepted as a declared exception: 47.3 % of the unloaded rate kept at 16 clients (threshold 50 %), 42.8 % at 64 (threshold 25 %, met); the three 16-client observations are 84,630, 85,019 and 143,640 events/s. v1.4.0 kept 61.4 % at 16 clients in its own qualification (2026-12-04, on `be53ba3`): not a paired comparison |
| Q3 paired window, v1.4.0 against the candidate in one session (diagnostic) | `5a2d7fd` | 16 clients: −1.0 % events/s [−10.1 %, +12.7 %], **INCONCLUSIVE**; both versions kept 53.6 % of their unloaded rate (on the medians). 64 clients: −5.8 % [−13.5 %, +1.8 %], **INCONCLUSIVE**. The window is **NONCONFORMING under A15** (2,268 swap-outs, 37.2 MB; swap used +35.44 MB): published as diagnostic evidence, not rerun |
| Q5 query load against v1.4.0, same session | `f361762` | PASS: throughput ×1.11 and ×1.10, p99 ×0.83 and ×0.90 (16 and 64 clients) |
| C1a cluster mode on against off (owner path) | `5a2d7fd` | 4 PASS: throughput cost −1.4 % [−2.6 %, +1.3 %] (reads) and −1.1 % [−2.9 %, +1.1 %] (mixed writes); p99 −0.8 % [−2.4 %, +6.9 %] and −3.5 % [−13.4 %, +3.4 %] |

**Storage (correctness gates decisive, figures descriptive; `f361762`).** The
D-reg, D3, D-reclaim, backup and snapshot gates passed: 0 wrong of 199,939
oracle pairs. With checkpoints every 1 MiB, log segments are now removed after
checkpoints: the data directory peaked at 11.4 MiB, against 44.4 MiB for
v1.4.0, and the candidate's write p99 was 63.2 ms against 52.9 ms. Recovery to
ready took 302 ms against 237 ms for the long log, and 88 ms against 76 ms for
the short one.

**Cluster mode (descriptive unless stated; `5a2d7fd`).** In a planned move
under write load, ownership passed to the new node in 41 to 88 ms for a graph
of 10⁵ nodes (697 to 743 ms for 10⁶), but a writer waits the 5 s of
`Retry-After: 5` before it retries, so it sees writes pause for 5.004 to
5.028 s: NON-PASS against the 5 s bound in 8 of 8 observations, recorded as
expected; no acknowledged write was lost. On 3 nodes with a 3-member etcd,
draining a node took 9.66 s, and none of 15,676 acknowledged batches was lost
through moves, the drain and a node restart.
Each request answered with 421 by a node that does not own the graph costs
etcd about 350 µs of CPU. 1,000 empty graphs use 39.7 MiB of RSS, against
881.5 MiB in v1.4.0 (124.5 MiB with cluster mode on). A restarted cluster node
owned its graphs again only after 28 s.

The [1.5.0 page of the performance site](https://knotrel.github.io/knotrel-benchmarks/releases/1.5.0.html)
shows every classified metric with its interval, verdict, disposition and the
candidate it was measured on; the cluster checks and the storage gates are in
the campaign report.

### What this means for you

| If you | Then |
|---|---|
| Upgrade from v1.4.0 and keep the default configuration | No comparison with v1.4.0 is a regression; the results without a PASS are listed above. For HTTP batches of 1 operation and for lifecycle readiness, a relevant worsening of p99 or time to ready is not excluded by the data, as in v1.3.0 and v1.4.0 |
| Run a source-managed feeder under heavy query load | With 16 concurrent query clients on a 100,000-node graph, the feeder can fall below half of its own unloaded rate (Q3 FAIL, the declared exception). `KNOTREL_MAX_CONCURRENT_QUERIES` bounds query concurrency (with `4`, the v1.4.0 qualification measured 66.1 %); evaluate it on your deployment, since it can reduce query throughput |
| Need durable writes | The throughput change is not resolved (cost −3.7 % [−9.8 %, +18.2 %]); with 1 MiB checkpoints, log segments are removed after checkpoints. Measure on your storage |
| Create many graphs | 1,000 empty graphs used 39.7 MiB of RSS, against 881.5 MiB in v1.4.0 |
| Try cluster mode (experimental) | A writer that meets a planned move waits the 5 s of `Retry-After`, although ownership passes in 41 to 88 ms (10⁵ nodes); a restarted node owned its graphs again only after about 28 s |

## Sources

- [v1.5.0 release notes](https://github.com/knotrel/knotrel/blob/main/docs/releases/v1.5.0-release-notes.md#performance-qualification).
- The maintainer's decision on [knotrel#189](https://github.com/knotrel/knotrel/issues/189#issuecomment-7551199766).
- knotrel-benchmarks [`results/v1.5.0-qualification/REPORT.md`](https://github.com/knotrel/knotrel-benchmarks/blob/main/results/v1.5.0-qualification/REPORT.md),
  the [decision record](https://github.com/knotrel/knotrel-benchmarks/blob/main/results/v1.5.0-qualification/DECISION.md)
  and the [paired Q3 pre-registration](https://github.com/knotrel/knotrel-benchmarks/blob/main/results/v1.5.0-qualification/Q3-PAIRED-PREREGISTRATION.md).
- Earlier releases: [performance history](performance-history.md).
