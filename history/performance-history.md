> **Migrated from knotrel** `docs/performance-history.md` on 2026-11-29 (maintainer decision on knotrel#182: benchmark
> documentation lives only in knotrel-benchmarks). Maintained here from that date: it receives, unchanged, the comparison that
> `performance-by-version.md` replaces at each release.
>
> The text below is the last knotrel revision, [`57c35e8`](https://github.com/knotrel/knotrel/blob/57c35e8d4b17bfce2d9941419ef251a2a2a1d69c/docs/performance-history.md), unchanged except:
> - the relative links are absolute: to the migrated copy in this repository when the target moved too, otherwise to the knotrel file at `57c35e8`.
>
> Issue and pull request numbers written as a bare `#N` refer to knotrel (github.com/knotrel/knotrel).
>
> Every approved revision stays identifiable at its knotrel commit (newest first):

| Revision | Date | Commit |
|---|---|---|
| [`57c35e8`](https://github.com/knotrel/knotrel/blob/57c35e8d4b17bfce2d9941419ef251a2a2a1d69c/docs/performance-history.md) | 2026-11-25 | docs(release): prepare the v1.1.0 release commit (knotrel#192) |
| [`866d9a0`](https://github.com/knotrel/knotrel/blob/866d9a02ed1b1f617975ba1afa4c0c43a9363917/docs/performance-history.md) | 2026-11-25 | docs(engines): add the engine selection guide for 1.1.0 (knotrel#174) |
| [`896e565`](https://github.com/knotrel/knotrel/blob/896e5654c96f0533c8fd115ce45c71f9f96d871e/docs/performance-history.md) | 2026-11-22 | docs(performance): record the v0.9.0 qualification outcome (roadmap 0.9.6) |
| [`9f933a7`](https://github.com/knotrel/knotrel/blob/9f933a783b043f9f44fd5de014c3c8a93c7922c3/docs/performance-history.md) | 2026-11-20 | docs(performance): compare only v0.7.0 with v0.6.0; move earlier releases to a history page |

---

# Performance history (archive)

This page keeps the earlier release-to-release qualifications for the record.
For the current release, see [Performance by version](performance-by-version.md).
The release notes remain the authoritative statement for each release.

**These comparisons cannot be compared with each other.** Each section is one
campaign: one release against its predecessor, on its own day, with its own
binaries, rules and cells. Reading across sections, or chaining them (for
example v0.3.0 → v0.5.0 by multiplying two changes), compares different
things:
- **Decision rules differ.** v0.3.0 classified only the primary metric. From
  v0.4.0 on, every gated p99 and memory metric must PASS as well, so the same
  data can be PASS under one rule and UNRESOLVED under the other.
- **References differ.** v0.3.0 measured against a Rust 1.100.0 rebuild of
  v0.2.0; v0.4.0 and v0.5.0 against the predecessor rebuilt from its tag;
  v0.6.0 against published v0.5.0; v0.7.0 against published v0.6.0; v0.9.0
  against published v0.7.0; v1.0.0 against published v0.9.0; v1.1.0 against
  published v1.0.0; v1.2.0 against published v1.1.0; v1.3.0 against
  published v1.2.0; v1.4.0 against published v1.3.0; v1.5.0 against
  published v1.4.0; v1.6.0 against published v1.5.0.
- **Binaries and days differ.** Host noise, toolchain and code layout change
  between campaigns. v0.4.0's `compact-workspace` regression is a measured
  example of layout sensitivity.
- **Scope differs.** Lifecycle cells exist from v0.5.0 and are measured
  against references of different capability; contention cells exist from
  v0.6.0.

**Common method.** Paired runs in fresh processes, in balanced order. The
figure is the median paired change `exp(median(ln(new/old))) − 1` (positive
is slower or larger), with an order-statistic interval on the paired log
ratios. PASS means the upper bound is within tolerance: a regression
decision, not proof of a speedup. One Apple M3 host on macOS, Rust 1.100.0,
locally built release binaries, default `compact-bfs` server configuration.

**Measured candidates.** v0.4.0 `62c2cea` (release artifacts verified to
contain the same executed code); v0.5.0 `dcd8ccc`; v0.6.0 `48bc82f` (`main`
at `8d21f38` has the same executed code); v0.7.0 `fa5f3a9` (the release
commit's `crates/`, `Cargo.toml` and `Cargo.lock` are identical); v0.9.0
`e827b2a` (its release candidate, whose executed code is identical to the
release); v1.0.0 `0c49b2a` (`1.0.0-rc.1`, transferred to 1.0.0 under a
waiver, see below); v1.1.0 `02cba68` (CF5 regression checks, see below); v1.2.0
`96c0689` (attempt 4 and its supplement, see below); v1.3.0 `051afb7` (attempt
3, see below); v1.4.0 `15eb118` (re-collection R1, with the attempt 1
results on `be53ba3` carried over unchanged paths, see below); v1.5.0
`5a2d7fd` (window 3 of attempt 3 and the paired Q3 window, with the
single-node results of attempt 1 on `f361762` carried under amendment A16,
see below); v1.6.0 `3968757` (Q3 and Q3P, with the V2 results of the first
candidate `833d07a` transferred under amendment A2, see below).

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

## v1.3.0 compared with v1.2.0

v1.3.0 was released on 2026-12-02. These results were measured on candidate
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

## v1.0.0 compared with v0.9.0

v1.0.0 was released on 2026-11-24. These results were measured on candidate
`0c49b2a` (version `1.0.0-rc.1`, never published) against the published
v0.9.0 on 2026-11-23, and transferred to 1.0.0 under a maintainer waiver: the
release differs from the candidate only by its version lines. Binary identity
with the measured build is not claimed, and 1.0.0 was not measured again
([waiver](https://github.com/knotrel/knotrel/blob/57c35e8d4b17bfce2d9941419ef251a2a2a1d69c/docs/releases/v1.0.0-text-identity-waiver.md)).

**v1.0.0 is not demonstrated to be faster in general than v0.9.0.** No
deciding result is a regression; the exceptions are listed below.

Two statements, kept separate:
- **The campaign is valid.** Part 1 conformed to its time budget (77.6 of
  105 min) and the feeder block completed (27.5 of 30 min).
- **The release is accepted with exceptions, for v1.0.0 only.** This is not
  "all gates PASS":
  - four deciding results are not PASS (one unresolved, three
    inconclusive) and keep their classification;
  - two lifecycle requirements on a hub topology are not qualified by
    comparison;
  - feeder catch-up under query load (Q3) stays FAIL, a declared limitation
    with an operational envelope;
  - six RSS-retention cells exceed their budget, a disclosure category.

The same comparison, with every verdict as measured, is on the
[performance site](https://knotrel.github.io/knotrel-benchmarks/releases/1.0.0.html).

### How to read these numbers

- **Paired runs.** Every pair launches both versions back to back in fresh
  processes, in balanced order.
- **The figure** is the median paired change `exp(median(ln(new/old))) − 1`.
  Positive means v1.0.0 is slower or uses more memory.
- **The interval** is an order-statistic interval on the paired log ratios
  (97.73 % with 24 pairs, 96.14 % with 12). It is not a significance
  test.
- **PASS** means the interval's upper bound is within the tolerance. It is a
  regression decision, **not proof of a speedup or of no change**.
- **INCONCLUSIVE** and **UNRESOLVED** mean the data cannot rule out a
  regression beyond the tolerance.
- **Limits:** one Apple M3 host (16 GB) on macOS, with the server,
  PostgreSQL 18.7 and the load generator on the same machine, locally built
  release binaries and the default `compact-bfs` engine. Other hosts,
  engines, configurations and CI-built binaries were not measured.

### Results

- **PASS:** release cells 8 of 9; core rules B1–B3 37/37; lifecycle
  deciding cells 21 of 22; B5 2/2; lifecycle resource rules C1–C3 105/105;
  compaction pauses T5 6/6; flagged imports and churn 9 of 11 (one PASS
  (IMPROVED)); lifecycle memory 20/20 metrics; concurrency 6/6; feeder Q1, Q2,
  Q4 and Q5.
- **Accepted inconclusive results** (verdicts unchanged):
  - HTTP batch, size 256: **UNRESOLVED**. The primary metric is within
    tolerance; the sampled RSS interval [−7.1%, +22.4%] crosses the 20%
    tolerance. No RSS claim for this cell.
  - Metrics overhead on batch operations: **INCONCLUSIVE**. Enabling metrics
    increased batch-operation time by 5.4%, interval [+1.5%, +6.6%] against a
    6% budget.
  - Core imports with lifecycle, sparse and hub 10k: **INCONCLUSIVE**,
    neutral medians (−1.9%, −0.7%) with wide intervals. No equivalence claim
    at 10k.
- **Not qualified:** lifecycle batches and feeder events on the `hub` 10k
  graph have no equivalent reference; no performance claim.
- **Disclosed:** RSS retention under churn in six cells (C4); imports
  dominated by inactive entries (+402% within the candidate build, as in
  v0.9.0); lifecycle operations on sparse 100k, descriptive INCONCLUSIVE
  (+19.9%, interval up to +25.1% against 25%).

### Feeder under load

[Protocol](https://github.com/knotrel/knotrel/blob/57c35e8d4b17bfce2d9941419ef251a2a2a1d69c/docs/integrations/feeder-under-load.md), PostgreSQL 18.7, graph
G100k, loopback.

| Criterion | Outcome |
|---|---|
| Q1 freshness, Q2 no growing lag, Q4 time to `ready` | PASS |
| Q3 catch-up with 16 / 64 query clients, share of the no-query rate | 17.7 % / 9.4 % (required 50 % / 25 %): **FAIL**, declared limitation with an [operational envelope](https://github.com/knotrel/knotrel/blob/57c35e8d4b17bfce2d9941419ef251a2a2a1d69c/docs/integrations/feeder-under-load.md#v100-qualification-result-and-operational-envelope-2026-11-23) |
| Q5 query throughput against v0.9.0, 16 / 64 clients | ×1.07 / ×1.01, PASS |

No cause is claimed for Q3. Follow-up:
[knotrel/knotrel#87](https://github.com/knotrel/knotrel/issues/87).

### What this means for you

| If you… | What the evidence supports |
|---|---|
| Upgrade from v0.9.0 | The measured release, concurrency and lifecycle workloads stayed within their tolerances, except the accepted exceptions above. No speedup is claimed |
| Keep lifecycle off (the default) | Eight of nine release cells PASS. The size-256 batch's memory is not bounded at its tolerance |
| Enable `/metrics` on batch-heavy traffic | Overhead measured at about 5%; it is not bounded at the 6% budget |
| Send large lifecycle batches or feeder events on hub-like graphs | Not qualified against v0.9.0 |
| Run the PostgreSQL feeder with heavy query load | Freshness, lag and recovery passed. Catching up a large backlog is slow with many query clients (Q3 FAIL) |

## v0.9.0 compared with v0.7.0

v0.9.0 was released on 2026-11-22. These results were measured on its
release candidate, whose executed code is identical to the release.

**v0.9.0 is not demonstrated to be faster in general than v0.7.0 or v0.8.0.**
The measured workloads stayed within their tolerances, with the exceptions
below.

Two statements, kept separate:
- **The campaign is valid.** Attempt 2 conformed to the frozen protocol in
  its deciding and descriptive parts, and the feeder measurement completed.
  An earlier attempt did not conform (time budget exhausted) and is not used.
- **The release is accepted with exceptions, for v0.9.0 only.** This is not
  "all gates PASS":
  - five deciding results are not PASS (two release cells, one metrics
    budget, two lifecycle imports) and keep their classification;
  - two lifecycle requirements on a hub topology are not qualified by
    comparison;
  - feeder catch-up under query load (Q3) stays FAIL, a declared limitation;
  - six RSS-retention cells exceed their budget, a disclosure category.

Candidate `e827b2a` against published v0.7.0 (`9f933a7`), 2026-11-22, with
the v0.7.0 qualification-3 method and thresholds unchanged. The comparison
against published v0.8.0 (`e3fc736`) is descriptive. The release commit's
`crates/`, `Cargo.toml` and `Cargo.lock` must be identical to the measured
candidate; checked on `main` at `cd803e8`, and to be checked again on the
final commit.

v0.8.0 (released 2026-11-21) was released without a performance
qualification, by maintainer decision; see the
[v0.8.0 release notes](https://github.com/knotrel/knotrel/blob/57c35e8d4b17bfce2d9941419ef251a2a2a1d69c/docs/releases/v0.8.0-release-notes.md#performance-qualification).

### How to read these numbers

- **Paired runs.** Every pair launches both versions back to back in fresh
  processes, in balanced order.
- **The figure** is the median paired change `exp(median(ln(new/old))) − 1`.
  Positive means v0.9.0 is slower or uses more memory.
- **The interval** is an order-statistic interval on the paired log ratios.
  It is not a significance test.
- **PASS** means the interval's upper bound is within the tolerance. It is a
  regression decision, **not proof of a speedup or of no change**.
- **INCONCLUSIVE** and **UNRESOLVED** mean the data cannot rule out a
  regression beyond the tolerance.
- **Limits:**
  - one Apple M3 host on macOS, with Rust 1.100.0 and locally built release
    binaries;
  - the default server configuration with the `compact-bfs` engine, logs to
    `/dev/null`, and `/metrics` off.

  Other hosts, engines, configurations and CI-built binaries were not
  measured.

### Release cells, lifecycle off

The primary metric is 10%; p99 latency 25% and memory 20% must also pass.

| Workload | v0.7.0 → v0.9.0 |
|---|---|
| Core sparse traversal, `compact-bfs` | +5.06% [−2.65%, +13.80%] **INCONCLUSIVE**, accepted |
| Core sparse traversal, `compact-workspace` | −4.18% [−10.33%, +1.33%] PASS |
| Core sustained churn, `compact-bfs` | +1.98% [−3.24%, +7.08%] PASS |
| Core sustained churn, `compact-workspace` | +2.02% [−6.34%, +6.51%] PASS |
| HTTP batch, size 1 | +1.52% [−0.03%, +2.86%] PASS |
| HTTP batch, size 8 | −0.72% [−3.01%, +1.85%] PASS |
| HTTP batch, size 64 | +0.42% [−3.84%, +5.63%] PASS |
| HTTP batch, size 256 | −1.14% [−6.58%, +4.50%]; sampled RSS +1.2% [−2.3%, +23.0%] against 20%: **UNRESOLVED**, accepted |
| HTTP lifecycle, time to ready | −1.79% [−10.61%, +2.67%] PASS |

Both accepted cells were PASS in v0.7.0. Neither is a measured regression;
the data cannot rule one out.

### Concurrency

Contention cells: 10% throughput tolerance, 25% p99 tolerance.

| Workload | Throughput | p99 | Outcome |
|---|---|---|---|
| Read-heavy (95% queries), size 1, 4 clients, 10k | 30,966 → 31,019 req/s | 0.27 → 0.27 ms | PASS |
| Read-heavy, size 8, 16 clients, 100k | 349 → 350 req/s | 94.7 → 95.3 ms | PASS |
| Mixed 50%, size 64, 16 clients, 100k | 51 → 51 req/s | 346 → 346 ms | PASS |
| Lifecycle 50%, size 8, 16 clients, 100k | 397 → 395 req/s | 55.0 → 55.6 ms | PASS |
| Queries during a source import, 100k | 966 → 979 req/s | 82.9 → 82.3 ms | PASS |
| Queries during feeder events, 100k | 868 → 878 req/s | 58.2 → 53.0 ms | PASS, improved (+1.2% throughput) |

### Lifecycle on

- **Flagged imports and churn** (10% tolerance): 9 of 11 PASS. Two core
  imports at 10k (sparse −2.4%, hub −3.3%) are **INCONCLUSIVE**, accepted
  for v0.9.0 only, as in v0.7.0.
- **Memory:** import and churn memory 10/10 PASS.
- **Heap growth under churn (C3):** 15/15 PASS.
- **Compaction pauses (T5)**, against v0.7.0: 6/6 PASS, within ±2.4% (P_max
  at 100k sparse 15.58 → 15.59 ms).
- **Lifecycle cells against capability-equivalent references:** 58 deciding
  timing cells PASS. One is **INCONCLUSIVE**, accepted: metrics overhead on
  lifecycle batches, sparse 10k, +5.3% [+0.9%, +7.8%] against a 6% budget
  (also INCONCLUSIVE in v0.7.0).

**Not qualified, accepted for v0.9.0:** lifecycle batches and feeder events
on the `hub` 10k topology.
- v0.7.0 cannot offer the same atomicity there, so no equivalent reference
  exists.
- Comparisons against references that are not atomic are indicative only:
  +10.8% or −3.5% (batches), +5.0% or −5.9% (events).
- Roadmap: v1.2.0 (H2).

**Disclosed:**
- **RSS retention under churn:** 6 of 15 cells exceed the RSS budget, a
  disclosure category (the same six as in v0.7.0).
- **Imports dominated by inactive entries:**
  - about 5× an import of the effective graph only (+400%, recurring since
    v0.5.0);
  - +55% against a capability-equivalent reference, PASS at 100%.

### Compared with v0.8.0 (descriptive)

No verdict. This covers what changed after v0.8.0, the reserved feeder
admission lanes.
- **Feeder events (six lifecycle cells):** v0.9.0/v0.8.0 median ratios
  between 0.94 and 1.00. The two versions ran unpaired in the same session.
- **Concurrency (six cells):** throughput −1.3% to +0.5%, p99 −5.2% to
  +1.3%, within the tolerances.

On this host, for these cells, the measurements show no change beyond the
tolerances after v0.8.0. They do not cover other workloads, scales or
hosts.

### Feeder under load

[Protocol](https://github.com/knotrel/knotrel/blob/57c35e8d4b17bfce2d9941419ef251a2a2a1d69c/docs/integrations/feeder-under-load.md), PostgreSQL 18.7, graph
G100k, loopback.

| Criterion | Measured | Outcome |
|---|---|---|
| Q1 freshness, 16 query clients | p99 148 ms, max 247 ms | PASS |
| Q2 no growing lag, bounded WAL | 12/12 observations | PASS |
| Q3 catch-up with 16 / 64 query clients, share of the no-query rate | 18.0 % / 10.1 % (required 50 % / 25 %) | **FAIL**, declared limitation |
| Q4 time to `ready` with 64 query clients | 5.8 s | PASS |
| Q5 query cost against v0.8.0 | throughput 1.02 / 0.94, p99 0.98 / 0.86 | PASS |

No cause is claimed for Q3. Follow-up:
[knotrel/knotrel#87](https://github.com/knotrel/knotrel/issues/87).

### What the evidence supported for v0.9.0

| If you… | What the evidence supports |
|---|---|
| Upgrade from v0.7.0 or v0.8.0 | The measured release, concurrency and lifecycle workloads stayed within their tolerances, except the accepted exceptions above. No speedup is claimed |
| Keep lifecycle off (the default) | Seven of nine release cells PASS. Core sparse traversal (`compact-bfs`) and the size-256 batch's memory are not bounded at their tolerances |
| Send large lifecycle batches or feeder events on hub-like graphs | Not qualified against v0.7.0. Indicative medians are between −6% and +11% against non-atomic references |
| Run the PostgreSQL feeder with heavy query load | Freshness, lag and recovery passed. Catching up a large backlog is slow with many query clients (Q3 FAIL) |
| Import graphs dominated by inactive entries | Still about 5× the cost of importing only the effective graph |

## v0.7.0 compared with v0.6.0

**v0.7.0 (released 2026-11-20; qualification accepted with exceptions)
is not demonstrated to be faster in general than v0.6.0.**
- **Faster:**
  - read-heavy concurrent requests: about 2× the throughput with 4 clients,
    and 4.5–5.2× for queries during imports or feeder events at 100k nodes;
  - lifecycle HTTP imports: 16–20%;
  - compaction pauses: 6–11% shorter.
- **Fixed:** the v0.6.0 heap-growth failures under churn are resolved.
- **Not every gate passed.** Three inconclusive results and two unqualified
  lifecycle requirements on a hub topology are accepted by the maintainer
  for v0.7.0 only.

Candidate `fa5f3a9` against published v0.6.0 (`5db9ec4`), 2026-11-20,
qualification 3 attempt q3-3 (conforming). The release commit's `crates/`,
`Cargo.toml` and `Cargo.lock` are identical to the measured candidate.
**Outcome: accepted with exceptions.** This is not "all gates PASS".

The paired figure is `exp(median(ln(v0.7.0/v0.6.0))) − 1`; positive means v0.7.0 is slower or uses more memory.

### Release cells, lifecycle off

The primary metric is 10%; p99 latency 25% and memory 20% must also pass.

| Workload | v0.6.0 → v0.7.0 |
|---|---|
| Core sparse traversal, `compact-bfs` | +3.35% [−4.18%, +6.49%] PASS |
| Core sparse traversal, `compact-workspace` | +2.30% [−16.32%, +8.84%] PASS |
| Core sustained churn, `compact-bfs` | −1.94% [−4.98%, +4.25%] PASS |
| Core sustained churn, `compact-workspace` | −3.46% [−8.34%, +5.21%] PASS |
| HTTP batch, size 1 | −0.24% [−2.59%, +3.21%] PASS |
| HTTP batch, size 8 | +3.62% [−1.95%, +8.12%] PASS |
| HTTP batch, size 64 | −0.11% [−4.80%, +5.53%] PASS |
| HTTP batch, size 256 | +0.28% [−3.82%, +4.53%] PASS |
| HTTP lifecycle, time to ready | −3.08% [−7.24%, +1.17%] PASS |

### Concurrency

Contention cells: 10% throughput tolerance, 25% p99 tolerance.

| Workload | Throughput | p99 | Outcome |
|---|---|---|---|
| Read-heavy (95% queries), size 1, 4 clients, 10k | 15,289 → 32,232 req/s | 0.53 → 0.26 ms | PASS, improved |
| Read-heavy, size 8, 16 clients, 100k | 213 → 350 req/s | 91.1 → 90.7 ms | PASS, improved |
| Mixed 50%, size 64, 16 clients, 100k | 51 → 51 req/s | 346 → 353 ms | PASS |
| Lifecycle 50%, size 8, 16 clients, 100k | 399 → 399 req/s | 54.7 → 54.1 ms | PASS |
| Queries during a source import, 100k | 204 → 1,053 req/s | 92.2 → 77.0 ms | PASS, improved |
| Queries during feeder events, 100k | 206 → 938 req/s | 91.3 → 50.5 ms | PASS, improved |

### Lifecycle on

- **Flagged imports and churn** (10% tolerance):
  - HTTP imports: −16% to −20%, PASS, improved;
  - core imports at 100k: PASS;
  - fresh-ID churn: −4% to −5%, PASS, improved;
  - two core imports at 10k (sparse, hub) are **INCONCLUSIVE**, accepted
    for v0.7.0 only.
- **Memory:** import and churn memory 10/10 PASS; churn heap peaks 12–17%
  lower.
- **Heap growth under churn (C3):** 15/15 PASS. The three v0.6.0 failures
  are resolved by the catalog tombstone handling.
- **Compaction pauses (T5)** are new, with a 25% tolerance, measured against
  v0.7.0 without the tombstone handling. All 6/6 PASS, 6–11% shorter; P_max
  at 100k sparse is 17.3 → 15.6 ms.
- **Lifecycle cells against capability-equivalent references:** 58 deciding
  timing cells PASS. One is **INCONCLUSIVE**, accepted: metrics overhead on
  lifecycle batches, sparse 10k, +6.5% [+1.7%, +7.4%] against a 6% budget.

**Not qualified, accepted exception:** lifecycle batches and feeder events
on the `hub` 10k topology.
- v0.6.0 cannot offer the same atomicity there, so no equivalent reference
  exists.
- Comparisons against references that are not atomic are indicative only:
  +4.0% or −6.8% (batches), +5.0% or −6.4% (events).

**Disclosed:**
- **RSS retention under churn:** 6 of 15 cells exceed the RSS budget, a
  disclosure category.
- **Imports dominated by inactive entries:**
  - about 5× an import of the effective graph only (+408%, recurring since
    v0.5.0);
  - +58% against a capability-equivalent reference, PASS at 100%.

### What the evidence supported for v0.7.0

| If you… | What the evidence supports |
|---|---|
| Run many concurrent read-heavy clients | Query-only requests now run in parallel: about 2× the throughput with 4 clients at 10k nodes, and 4.5–5× for queries during imports or feeder events at 100k nodes, with lower p99 |
| Keep lifecycle off (the default) | No workload regressed against v0.6.0 in the nine release cells |
| Enable lifecycle with fresh-ID churn | Heap growth between compactions is within its rule, and compaction pauses are shorter. RSS can still grow through allocator retention |
| Send large lifecycle batches or feeder events on hub-like graphs | Not qualified against v0.6.0. Indicative medians are within ±7% of non-atomic references |
| Import graphs dominated by inactive entries | Still about 5× the cost of importing only the effective graph, a few ms per 10k-node import on the measured host |
| Expect v0.7.0 to be faster overall | Not supported for write-heavy or mixed workloads, which are unchanged within tolerance |

Sources: [v0.7.0 release notes](https://github.com/knotrel/knotrel/blob/57c35e8d4b17bfce2d9941419ef251a2a2a1d69c/docs/releases/v0.7.0-release-notes.md#performance-qualification); knotrel-benchmarks `results/v0.7.0-qualification-3/DECISIONS.md` and `results/v0.7.0-qualification-3/analysis/q3-3/`.

## v0.6.0 compared with v0.5.0

| Workload | v0.5.0 → v0.6.0 |
|---|---|
| Core sparse traversal, `compact-bfs` | −0.95% [−3.78%, +2.92%] PASS |
| Core sparse traversal, `compact-workspace` | +6.20% [−1.72%, +19.43%] INCONCLUSIVE, disclosed |
| Core sustained churn, `compact-bfs` | −0.34% [−1.17%, +0.09%] PASS |
| Core sustained churn, `compact-workspace` | −0.27% [−4.75%, +1.71%] PASS |
| HTTP batch, size 1 | +0.30% [−5.15%, +4.15%] **UNRESOLVED**¹ |
| HTTP batch, size 8 | +0.40% [−9.43%, +2.05%] PASS |
| HTTP batch, size 64 | −0.73% [−7.81%, +6.96%] PASS |
| HTTP batch, size 256 | −0.93% [−2.75%, +0.60%] **UNRESOLVED**² |
| HTTP lifecycle, time to ready | +7.18% [−18.30%, +24.15%] INCONCLUSIVE, disclosed |

¹ The primary metric passes. The request p99 is unresolved: −2.29% [−26.62%,
+52.03%] (120.4 → 131.2 µs).

² The primary metric passes. The sampled maximum RSS is unresolved: +1.15%
[+0.23%, +22.16%] against 20% (6.82 → 6.96 MB).

Candidate `48bc82f` against published v0.5.0 (`51e3b4d`), 2026-11-16. Full
report: `results/v0.6.0-qualification/COMPARISON-v0.5.0-v0.6.0.md` in
knotrel-benchmarks. The maintainer accepted the non-PASS results as
disclosed limitations ([v0.6.0 release notes](https://github.com/knotrel/knotrel/blob/57c35e8d4b17bfce2d9941419ef251a2a2a1d69c/docs/releases/v0.6.0-release-notes.md#performance-qualification)).

**Lifecycle off**: 5 PASS, 2 INCONCLUSIVE (disclosed),
2 UNRESOLVED, no REGRESSION.

**Lifecycle on, release to release** (new in v0.6.0; median change
[interval], 10% tolerance):

| Workload | v0.5.0 → v0.6.0 | Outcome |
|---|---|---|
| Core flagged import, 100k nodes, 20% inactive / 10% disabled | 15.60 → 13.53 ms, −13.6% [−14.9%, −12.0%] | PASS, improved |
| Core flagged import, 100k, 60/30 | −0.3% [−3.9%, +1.9%] | PASS |
| Core flagged import, 10k sparse / hub | −11.7% [−15.4%, −8.2%] / −5.6% [−10.6%, −4.1%] | PASS, improved |
| HTTP import, 100k, 20/10 | +0.7% [−0.3%, +1.7%] | PASS |
| HTTP import, 100k, 60/30 | 25.13 → 28.48 ms, **+13.4% [+12.6%, +14.0%]** | **REGRESSION** |
| HTTP import, 10k, 20/10 | +7.7% [+6.1%, +8.7%] | PASS |
| Fresh-ID churn, 100k sparse / hub | −5.8% [−7.3%, −3.2%] / −5.7% [−6.7%, −3.3%] | PASS, improved |
| Same-ID and toggle churn, 100k | −3.4% / +0.6% | PASS |
| HTTP import peak live heap, 100k (create 20/10, 60/30; replace) | 111 / 129 / 130 → 33 / 31 / 50 MiB | PASS (−61% to −76%) |
| Fresh-churn heap max / compaction peak, 100k sparse | 37.3 / 49.2 → 33.5 / 40.7 MiB | PASS |

**Recurring lifecycle failures** (cost against references, v0.5.0 rules):
- the import with 60% inactive nodes is still a REGRESSION (+420%);
- heap growth under fresh-ID churn still FAILs its check in three cells;
- metrics overhead on lifecycle batches is still INCONCLUSIVE.

**Contention:** no regression against v0.5.0 on the cells that measured what
they declared. With read-heavy work, the single graph lock dominates latency
from four clients on, and throughput does not grow with clients. v0.7.0
addresses this. Feeder catch-up overlapping queries was not measured at 100k
nodes (tooling defect, disclosed in the report).

## v0.5.0 compared with v0.4.0

| Workload | v0.4.0 → v0.5.0 |
|---|---|
| Core sparse traversal, `compact-bfs` | −7.23% [−33.47%, +2.83%] PASS |
| Core sparse traversal, `compact-workspace` | −1.94% [−9.87%, +6.00%] PASS¹ |
| Core sustained churn, `compact-bfs` | −1.02% [−3.67%, +0.64%] PASS |
| Core sustained churn, `compact-workspace` | +0.19% [−1.38%, +2.28%] PASS |
| HTTP batch, size 1 | +0.04% [−5.57%, +5.32%] **UNRESOLVED**² |
| HTTP batch, size 8 | −0.42% [−5.05%, +8.17%] PASS |
| HTTP batch, size 64 | −2.11% [−4.01%, +1.96%] **UNRESOLVED**³ |
| HTTP batch, size 256 | −1.72% [−3.13%, +6.84%] PASS |
| HTTP lifecycle, time to ready | +5.14% [−17.35%, +22.13%] INCONCLUSIVE |

¹ A PASS against v0.4.0 does not mean that the v0.4.0 regression against
v0.3.0 was recovered: releases cannot be chained (see the top of this page).

² The primary metric passes. The request p99 is unresolved: +6.04% [−27.84%,
+50.04%] (119.4 → 132.6 µs).

³ The primary metric passes. The sampled maximum RSS is unresolved: +0.11%
[−3.50%, +25.14%] against 20% (6.94 → 7.03 MB).

| Outcome | Cells |
|---|---|
| PASS | 6 of 9 |
| INCONCLUSIVE, disclosed | 1 (lifecycle, time to ready) |
| UNRESOLVED | 2 (HTTP batch size 1 p99, HTTP batch size 64 sampled RSS) |
| REGRESSION | none |

**Maintainer waivers:** the maintainer accepted both UNRESOLVED results for
v0.5.0 only. These waivers are not a pass of the regression gate, and the
v0.4.0 waivers did not carry forward. No improvement is claimed: no cell met
the criterion (a passing primary metric with an interval entirely below zero).

## v0.4.0 compared with v0.3.0

| Workload | v0.3.0 → v0.4.0 |
|---|---|
| Core sparse traversal, `compact-bfs` | +8.71% [−2.34%, +31.89%] **UNRESOLVED**¹ |
| Core sparse traversal, `compact-workspace` | **+28.90% [+15.44%, +35.73%] REGRESSION**² |
| Core sustained churn, `compact-bfs` | +1.08% [−1.72%, +5.18%] PASS |
| Core sustained churn, `compact-workspace` | +0.57% [−0.40%, +2.52%] PASS |
| HTTP batch, size 1 | +5.89% [−3.34%, +8.52%] **UNRESOLVED**³ |
| HTTP batch, size 8 | +1.47% [−7.64%, +14.12%] INCONCLUSIVE |
| HTTP batch, size 64 | +1.10% [−3.83%, +9.68%] PASS |
| HTTP batch, size 256 | −2.29% [−8.98%, +4.93%] PASS |
| HTTP lifecycle, time to ready | −12.86% [−21.83%, +23.21%] INCONCLUSIVE |

¹ The primary median is within tolerance, but the connectivity-query p99 is
unresolved: +2.02% [−4.97%, +28.53%].

² Library API `Graph::connected_with_workspace` only. The server does not use
it. See [what the evidence supported](#what-the-evidence-supported-at-each-release).

³ The primary metric passes. The request p99 is unresolved: −0.11% [−33.54%,
+57.62%].

| Outcome | Cells |
|---|---|
| PASS | 4 of 9 |
| INCONCLUSIVE, disclosed | 2 (HTTP batch size 8, lifecycle) |
| UNRESOLVED | 2 (`compact-bfs` sparse p99, HTTP batch size 1 p99) |
| REGRESSION | 1 (`compact-workspace` sparse traversal) |

**Maintainer waivers:** the maintainer accepted the REGRESSION and both
UNRESOLVED results for v0.4.0, with disclosure. These waivers are not a pass
of the regression gate. No v0.4.0 cell met the criterion for citing an
improvement, which is a passing primary metric with an interval entirely below
zero.

**Diagnosis of the regression,** which is diagnostic context, not acceptance
evidence:
- the measured function has identical machine instructions in both versions;
- the extra time is extra CPU cycles for the same instruction count;
- diagnostic builds that changed code alignment removed the difference, by
  slowing v0.3.0.

**What the diagnosis shows and does not show:**
- **It shows** sensitivity to binary layout.
- **It does not** identify the mechanism.
- **It does not** make the regression harmless.
- **It does not** predict the effect in other binaries.

## v0.3.0 compared with v0.2.0

| Workload | v0.2.0 → v0.3.0 |
|---|---|
| Core sparse traversal, `compact-bfs` | +0.10% [−21.95%, +6.14%] PASS |
| Core sparse traversal, `compact-workspace` | −2.26% [−11.13%, +9.41%] PASS |
| Core sustained churn, `compact-bfs` | −0.01% [−1.76%, +8.01%] PASS |
| Core sustained churn, `compact-workspace` | −0.46% [−5.30%, +0.76%] PASS |
| HTTP batch, size 1 | −0.71% [−7.37%, +7.69%] PASS |
| HTTP batch, size 8 | −1.42% [−15.63%, +12.09%] INCONCLUSIVE |
| HTTP batch, size 64 | −0.83% [−7.56%, +5.08%] PASS |
| HTTP batch, size 256 | +0.08% [−1.55%, +6.98%] PASS |
| HTTP lifecycle, time to ready | +8.02% [−11.46%, +21.97%] INCONCLUSIVE |

- **Outcome:** 7 PASS and 2 INCONCLUSIVE (HTTP batch size 8 and lifecycle),
  accepted with disclosure.
- **Improvement:** none claimed.

## v0.5.0 lifecycle cost (opt-in, not release-to-release)

These cells measure the cost of the opt-in node and edge lifecycle on
`compact-bfs` against semantically equivalent reference implementations. They
apply only when `KNOTREL_TOPOLOGY_LIFECYCLE=true` or `LifecycleGraph` is used,
and are **not** v0.5.0 vs v0.4.0 results. Tolerances are per cell, as stated
in the [release notes](https://github.com/knotrel/knotrel/blob/57c35e8d4b17bfce2d9941419ef251a2a2a1d69c/docs/releases/v0.5.0-release-notes.md#performance-qualification).

- **Timing, 61 cells:** 56 PASS, **2 REGRESSION**, 3 INCONCLUSIVE.
  - Core lifecycle operations, high-degree deactivation and removal, lifecycle
    HTTP batches and feeder events passed.
  - **REGRESSION:** importing with lifecycle flags, 100,000 nodes: +109.9%
    [+101.9%, +115.9%] (14.12 → 29.41 ms); 10,000 nodes with 60% inactive nodes
    and 30% disabled edges: +444.8% [+427.3%, +464.6%] (0.43 → 2.35 ms); both
    against a 100% tolerance. The reference imports only the effective graph and
    skips validation and atomic publication, which favors it.
  - **INCONCLUSIVE:** flagged import of 10,000 nodes (+100.8% against 100%),
    lifecycle batches with `/metrics` on (+6.5% against 6%) and `/metrics` on a
    lifecycle-disabled `ett` server (+4.0% against 6%).
- **Memory:** 2.45× the plain engine's heap after building 100,000 nodes
  (budget 3×). Under churn with fresh node IDs, **3 heap-growth checks failed**
  at 100,000 nodes (heap grew by 11.5 to 12.4 MiB, to 31.8–34.5 MiB, as
  retired slots accumulate until compaction). Engine slots stay within `2 × nodes + 1024`, but total
  heap, rebuild peaks and RSS have no hard bound.
- **Maintainer waivers:** both REGRESSIONs, the three heap-growth failures and
  the three INCONCLUSIVE cells are accepted for v0.5.0 only.
- **ETT and HDT:** lifecycle is not supported on them in v0.5.0; earlier
  candidates measured it there and their failures remain recorded.

## Other v0.4.0 measurements (not release-to-release)

These campaigns use different baselines or questions. They are **not** v0.4.0
vs v0.3.0 results and must not be read as such.

**Hot-path audit, against development commit `e1e1181`.** It measured the
v0.4.0 hot-path changes against `e1e1181` (a v0.3.0-era development commit,
not the v0.3.0 release), with a same-binary A/A arm
([campaign](https://github.com/knotrel/knotrel-benchmarks/blob/main/results/hot-path-audit-20261114/README.md)):
- **Allocations:** heap allocations per request fell by 16.7% (single query)
  to 75.0% (100,000-node import).
- **In-process router, no network:**
  - import −21%;
  - feeder batch of 1,024 events −14% to −19%;
  - batches of 1,024 queries or cut/link −6% to −9%;
  - single-request latency unchanged within noise.
- **Core bulk initialization:** `compact-bfs` −6% to −7%; `ett-scan` and
  `hdt` sustained churn −4%.
- **End-to-end peak RSS during import:** −4.7%, marginal.

**These numbers do not transfer to v0.3.0.** The release-to-release HTTP
batch results above did not show a corresponding end-to-end improvement
beyond noise.

**Prometheus metrics overhead (`/metrics` on vs off, v0.4.0 candidate).** In
six in-process router scenarios, the largest median cost was +1.24% [+0.63%,
+2.24%], and all six passed the pre-approved budget (median ≤ 3%, upper
bound ≤ 6%).
- **`single_connected`:** it measured about 11% faster with metrics on. Its
  cause is not established, and it is not a speedup claim.
- **Scope:** network and log-sink costs are not included.

**ETT and HDT engines.** The audit above covers some ETT/HDT core paths
against `e1e1181`. **No release-to-release comparison exists for ETT or HDT,
and the HTTP server with `KNOTREL_ENGINE=ett` or `hdt` has no performance
qualification.**

## What the evidence supported at each release

**v0.6.0 (released 2026-11-17; non-PASS results accepted as disclosed limitations):**

| If you… | What the evidence supports |
|---|---|
| Keep lifecycle off (the default) | No workload regressed against v0.5.0. Startup readiness and `compact-workspace` traversal are inconclusive; the size-1 batch p99 and the size-256 sampled RSS are not bounded at their tolerances |
| Enable lifecycle and import large graphs over HTTP | Peak import memory is much lower than in v0.5.0 (about the body, then the request plus the new graph, beside the old graph). Imports dominated by inactive entries take about 13% longer than in v0.5.0 |
| Remove nodes with fresh IDs under lifecycle | About 6% faster than v0.5.0, with lower heap peaks and shorter compaction pauses (about 18 ms at 100k nodes on the measured host). Heap still grows between compactions |
| Run many concurrent read-heavy clients | Throughput does not grow with clients: every query waits for the single graph lock |
| Expect v0.6.0 to be faster overall | Not supported by the evidence |

**v0.5.0:**

| If you… | What the evidence supports |
|---|---|
| Keep lifecycle off (the default) | No workload regressed against v0.4.0. Startup readiness is inconclusive; the size-1 batch p99 and the size-64 sampled RSS are not bounded at their tolerances |
| Enable lifecycle on `compact-bfs` | Operations and batches stayed within their budgets. Flagged imports can take about twice as long as importing only the effective graph, more with many inactive entries. Heap grows under churn with fresh IDs until compaction; plan memory headroom |
| Expect v0.5.0 to be faster overall | Not supported by the evidence |

**v0.4.0:**

| If you… | What the evidence supports |
|---|---|
| Run the server with defaults (`compact-bfs`) | Batch throughput windows at sizes 1, 64 and 256 stayed within the 10% tolerance against v0.3.0. Batch size 8 and startup readiness are inconclusive. The p99 for size-1 batches, and the core connectivity-query p99, are not bounded at 25% |
| Embed `knotrel-core` and call `Graph::connected_with_workspace` | A 28.9% slower result was measured in the benchmark binary. The size and direction in your binary are unknown. Measure your own workload before upgrading |
| Embed `knotrel-core` and call `Graph::connected` / `ConnectivityGraph` with the default engine | Throughput is within tolerance in sustained churn. Sparse traversal and its tail latency are unresolved |
| Enable `/metrics` | Overhead stayed within the approved budget in-process |
| Use ETT or HDT | Not qualified release to release |
| Expect v0.4.0 to be faster overall | Not supported by the evidence |

## Sources

- **v1.0.0:** [release notes](https://github.com/knotrel/knotrel/blob/57c35e8d4b17bfce2d9941419ef251a2a2a1d69c/docs/releases/v1.0.0-release-notes.md#performance-qualification)
  and knotrel-benchmarks [`results/v1.0.0-qualification/DECISION.md`](https://github.com/knotrel/knotrel-benchmarks/blob/main/results/v1.0.0-qualification/DECISION.md),
  the decision record.
- **v0.9.0:** [release notes](https://github.com/knotrel/knotrel/blob/57c35e8d4b17bfce2d9941419ef251a2a2a1d69c/docs/releases/v0.9.0-release-notes.md#performance-qualification)
  and knotrel-benchmarks `results/v0.9.0-qualification/DECISION.md`, the single
  decision record, with the analyses in `results/v0.9.0-qualification/analysis/`.
- **v0.7.0:** [release notes](https://github.com/knotrel/knotrel/blob/57c35e8d4b17bfce2d9941419ef251a2a2a1d69c/docs/releases/v0.7.0-release-notes.md#performance-qualification)
  and knotrel-benchmarks `results/v0.7.0-qualification-3/DECISIONS.md`, with
  the analyses in `results/v0.7.0-qualification-3/analysis/q3-3/`.
- **v0.6.0:** [release notes](https://github.com/knotrel/knotrel/blob/57c35e8d4b17bfce2d9941419ef251a2a2a1d69c/docs/releases/v0.6.0-release-notes.md#performance-qualification)
  and [knotrel-benchmarks `results/v0.6.0-qualification/COMPARISON-v0.5.0-v0.6.0.md`](https://github.com/knotrel/knotrel-benchmarks/blob/main/results/v0.6.0-qualification/COMPARISON-v0.5.0-v0.6.0.md).
- **v0.5.0:** [release notes](https://github.com/knotrel/knotrel/blob/57c35e8d4b17bfce2d9941419ef251a2a2a1d69c/docs/releases/v0.5.0-release-notes.md#performance-qualification)
  and [knotrel-benchmarks `results/lifecycle-qualification-v0.5.0`](https://github.com/knotrel/knotrel-benchmarks/blob/main/results/lifecycle-qualification-v0.5.0/README.md)
  (protocol, run reports, experiment A on `dcd8ccc` and the maintainer
  decision). Its raw evidence is kept in a private repository; see that
  directory's `evidence/INVENTORY.md`.
- **v0.4.0:** [release notes](https://github.com/knotrel/knotrel/blob/57c35e8d4b17bfce2d9941419ef251a2a2a1d69c/docs/releases/v0.4.0-release-notes.md#regression-qualification-against-v030).
  The qualification bundle is
  `v0.4.0-qualification-20261115T183151Z-62c2cea`, with its decision report
  and maintainer dispositions.
- **v0.3.0:** [release notes](https://github.com/knotrel/knotrel/blob/57c35e8d4b17bfce2d9941419ef251a2a2a1d69c/docs/releases/v0.3.0-release-notes.md#performance-qualification).
  The qualification bundle is `v0.3.0-qualification-20261112T224213Z-6a1267f`.
- **Hot-path audit:** [knotrel-benchmarks `results/hot-path-audit-20261114`](https://github.com/knotrel/knotrel-benchmarks/blob/main/results/hot-path-audit-20261114/README.md)
  and its [re-check](https://github.com/knotrel/knotrel-benchmarks/blob/main/results/hot-path-recheck-20261115/README.md).
- **Metrics overhead:** [knotrel-benchmarks `results/metrics-overhead-20261115`](https://github.com/knotrel/knotrel-benchmarks/blob/main/results/metrics-overhead-20261115/README.md)
  (M6.5). The release-candidate re-run is
  `results/metrics-overhead-rc-62c2cea-r2`.

**Publication status:** the qualification bundles, the release-candidate
metrics re-run and the decision-analysis tooling are kept as local evidence.
They are not yet published in knotrel-benchmarks.
