# v1.6.0 release qualification: report

Final candidate knotrel `39687577c729abc4a7ab6f9a7f7872671145661c` (`3968757`, release
branch of [knotrel#375](https://github.com/knotrel/knotrel/pull/375)) against v1.5.0
(`0eba04dc446c557c33fe46b329eb36a4614882a8`), on the qualification host (Apple M3, 8 cores,
16 GB, internal SSD), 2026-12-11 and 2026-12-12. Plan: [PLAN.md](PLAN.md), frozen in
`ca341a5d`, with amendments A1 (`1904edfa`) and A2 (`ca892faa`). Issue:
[knotrel#190](https://github.com/knotrel/knotrel/issues/190).

The first candidate, `833d07a`, was measured in full. Its C1b window found that concurrent
421 answers were throttled (finding F1). The maintainer chose to fix it before the release:
[knotrel#376](https://github.com/knotrel/knotrel/pull/376) changes only
`crates/knotrel-server/src/cluster/owners.rs`. Under amendment A2, Q3P and C1b ran again on
the final candidate `3968757`, and V2 transfers. The results of `833d07a` are kept below as
they were collected.

## Outcome (final candidate `3968757`)

V2 was not run again on the final candidate: its result is **transferred** from `833d07a`,
because the corrected diff shows that the fix of knotrel#376 does not touch the paths V2
measures (amendment A2; see [Transfer](#transfer-to-the-release-commit)). Q3P and C1b were
**re-measured** on `3968757`.

| Result | Measured on | Class |
| --- | --- | --- |
| V2, default request and feeder paths against v1.5.0 (6 cells, 12 metrics) | `833d07a`, **transferred** | **PASS**, 12 of 12 |
| Q3, feeder catch-up under 16 query clients (absolute rule) | `3968757`, **re-measured** | **FAIL**, conforming window: the candidate kept **49.5 %** of its unloaded rate at C=16 (rule ≥ 50 %) and 44.0 % at C=64 (rule ≥ 25 %). The v1.5.0 Q3 exception stays in force. |
| Q3P regression check against v1.5.0 at C=16 | `3968757`, **re-measured** | **INCONCLUSIVE**: −3.7 % events/s [−13.6, +2.3] |
| C1b, 421 answers, v1.5.0 against the candidate (descriptive) | `3968757`, **re-measured** | etcd CPU per 421 answer about half of v1.5.0 at one client and one sixteenth at 16 clients; at 16 clients **about four times as many** 421 answers per second as v1.5.0. F1 is resolved. |
| Correctness gates of C1b | `3968757`, **re-measured** | **PASS**, 48 of 48 |

All Q3 cells ran in the default configuration, with `KNOTREL_MAX_CONCURRENT_QUERIES` unset;
no other query-concurrency setting was measured in this campaign.

No result was relabelled. All windows of the final candidate are conforming under A15.

## Windows

| Campaign | Window | Steps | Duration | A15 | State |
| --- | --- | --- | --- | --- | --- |
| `833d07a` | Preflight 1 | all windows | 0 s | — | stopped at the process check before any measurement: the launching shell's own command line contained `knotrel-server`. Relaunched (PLAN section 6). Kept in `preflight-failed-1/`. |
| `833d07a` | 1 | V2 | 812 s | conforming (16 swap-ins, 256 KiB; no swap-out) | complete |
| `833d07a` | 2 smoke | Q3P, 1 pair (excluded) | 141 s | conforming | complete |
| `833d07a` | 2 | Q3P, 12 pairs | 1 619 s | **NONCONFORMING**: 49 832 swap-outs, swap used +778.6 MB | complete |
| `833d07a` | 3 (first run) | C1b | 0 s | — | tool error before any observation (A1); kept as `w3-tool-error-1/` |
| `833d07a` | 3 | C1b × 4 | 861 s | **NONCONFORMING**: 29 796 swap-outs, swap used +449.6 MB, 17.2 MB swapped in | complete |
| `3968757` | 2 smoke | Q3P, 1 pair (excluded) | 137 s | conforming (4 swap-ins, 64 KiB) | complete |
| `3968757` | 2 | Q3P, 12 pairs | 1 623 s | conforming: no swap-out, swap used −8 MB; 204 swap-ins (3.2 MiB), recorded | complete |
| `3968757` | 3 | C1b × 4 | 860 s | conforming (28 swap-ins, 448 KiB) | complete |

The windows of `833d07a` ran out of free memory during the Docker windows, with the
desktop applications of the session open. Before the windows of `3968757`, about 1 GB of
swap was in use and stayed constant.

## V2 (window 1 of `833d07a`, 12 pairs, deciding; transferred to the final candidate)

Throughput is the candidate's change in requests per second (positive is faster); p99 is
the change in p99 latency (positive is slower). Median and interval `[r(3), r(10)]`.

| Cell | Throughput | p99 latency | Class |
| --- | --- | --- | --- |
| V2 standalone read95 b1 c4 10k | +0.8 % [+0.4, +2.1] | −1.0 % [−2.6, +0.1] | PASS |
| V2 standalone read95 b8 c16 100k | +0.1 % [−0.8, +0.7] | +0.3 % [−0.9, +2.4] | PASS |
| V2 standalone mixed50 b64 c16 100k | +0.1 % [−0.3, +0.4] | +0.2 % [−0.7, +4.8] | PASS |
| V2 standalone lifecycle50 b8 c16 100k | +0.8 % [−0.4, +1.6] | −0.8 % [−1.2, +1.3] | PASS |
| V2 source-managed read100, import | +0.9 % [−0.3, +2.9] | +0.1 % [−3.5, +5.9] | PASS |
| V2 source-managed read100, events | +1.4 % [−0.1, +3.7] | −2.9 % [−10.0, +0.0] | PASS |

The `http` 1.6.0 and `bytes` 1.12.2 updates cost no measurable throughput or tail latency
on the default request and feeder paths. Analysis: `analysis/w1-v2-analysis.json`
(`scripts/analyze_cf5.py`, unchanged).

V2 ran on `833d07a`. The final candidate differs from it only in
`crates/knotrel-server/src/cluster/owners.rs`, the owner-hint cache, which is created only
in cluster mode (`config.cluster()`); the V2 servers are single-node. The result transfers
(amendment A2).

## Q3P (final candidate, window 2, 12 pairs ABBA, conforming)

| | v1.6.0 `3968757` | v1.5.0 |
| --- | --- | --- |
| Median events/s at C=0 / C=16 / C=64 | 178 069 / 88 063 / 78 399 | 173 452 / 97 961 / 80 766 |
| Share kept on the medians, C=16 (rule ≥ 50 %) | **49.5 %** | 56.5 % |
| Share kept on the medians, C=64 (rule ≥ 25 %) | 44.0 % | 46.6 % |
| Pairs meeting the absolute rule | 7 of 12 | 10 of 12 |
| Share kept at C=16, range over the pairs | 44–59 % | 47–62 % |

Paired, candidate against v1.5.0 (events/s; positive is faster):

| Level | Median change | Interval | Class |
| --- | --- | --- | --- |
| C=16 (primary) | −3.7 % | [−13.6, +2.3] | INCONCLUSIVE |
| C=0 | +1.0 % | [−4.2, +6.5] | PASS |
| C=64 | −2.9 % | [−16.7, +9.3] | INCONCLUSIVE |

**Q3 verdict: FAIL.** The window is complete and conforming, and the candidate's share at
C=16 on the medians, 49.5 %, misses the 50 % rule (PLAN section 4.2, rule 1). The v1.5.0
exception therefore stays in force: under 16 query clients the feeder can fall below half
of its unloaded rate. The C=64 share meets its rule.

The regression check against v1.5.0 is inconclusive: the median pair is 3.7 % slower, the
interval reaches 13.6 % slower, and it includes no change. In the same window v1.5.0 kept
56.5 %; in its own qualification it kept 47.3 %, and in the nonconforming window of
`833d07a` it kept 53.6 % against the first candidate's 54.0 %. The query and feeder code is
the same in `833d07a` and `3968757` (the only change is in cluster mode). The candidate's
share was lower in the last pairs of the window (55–59 % in pairs 1–4, 44–52 % in pairs
8–12), which v1.5.0 did not show; the window does not say whether that is a difference
between the versions or drift of the host. Evaluation: `analysis/3968757/q3pair-evaluation.json`
(`scripts/evaluate_v150q_q3pair.py`, unchanged).

## C1b (final candidate, window 3, descriptive, conforming)

Three nodes and a one-member etcd on this host, a durable graph of 100 000 nodes owned by
`n1`, `read95-b8` requests for 15 s per observation, 6 observations per binary and
configuration (two runs of 3, in the order candidate, v1.5.0, v1.5.0, candidate). Ranges
over the 6 observations.

| Target and clients | Version | Answers/s | p50 | p99 | etcd CPU per answer |
| --- | --- | --- | --- | --- | --- |
| `n2` (421), 1 | v1.5.0 | 1 063–1 094 | 866–888 µs | 2.37–2.43 ms | 382–418 µs |
| `n2` (421), 1 | `3968757` | 2 047–2 070 | 465–471 µs | 1.33–1.61 ms | 172–186 µs |
| `n2` (421), 16 | v1.5.0 | 5 327–5 480 | 2.43–2.48 ms | 6.86–7.34 ms | 343–362 µs |
| `n2` (421), 16 | `3968757` | 21 168–21 721 | 653–659 µs | 2.03–2.25 ms | 22 µs |
| `n1` (200), 1 | v1.5.0 | 965–1 014 | 492–518 µs | 2.98–3.71 ms | 11–13 µs |
| `n1` (200), 1 | `3968757` | 957–1 032 | 482–520 µs | 2.85–3.89 ms | 11–13 µs |
| `n1` (200), 16 | v1.5.0 | 1 680–1 834 | 8.47–9.31 ms | 18.6–20.9 ms | 6–9 µs |
| `n1` (200), 16 | `3968757` | 1 611–1 755 | 8.93–9.32 ms | 18.6–25.7 ms | 7–9 µs |

Every answer from `n2` was a 421 with a valid hint naming `n1`, and no answer was a 503.

**What matches the prediction (PLAN section 4.3).** At one client, a 421 costs etcd about
half the CPU of v1.5.0 (one linearizable read instead of two), the p50 falls by 47 % and
twice as many answers are served. At 16 clients the confirmation read is now shared: etcd
CPU per answer falls to 22 µs, about one sixteenth of v1.5.0, and the node serves about four
times as many 421 answers, with a p50 of 0.65 ms against 2.4 ms. Finding F1 of `833d07a`
(2 678–2 740 answers per second at 16 clients) is resolved. The owner's path (200) is
unchanged within the spread between observations.

These are single-host figures with no network latency, not deployment figures. Summary:
`analysis/3968757/w3-c1b-summary.txt`; records: `analysis/3968757/w3-c1b-records.jsonl`.

## Transfer to the release commit

`git diff 3968757 <release branch head>` over `crates/*/src/**`, `integrations/*/src/**`,
every `Cargo.lock` and `Cargo.toml`, `rust-toolchain.toml` and `.cargo/` is empty when the
release commit is recorded in knotrel#375; later commits of the release branch change only
documentation. (The first version of this report gave the same check for `833d07a` with a
pathspec, `crates/*/src`, that matches no file below `src/`. Rerun with the pathspecs above,
the diff from `833d07a` to the documentation-only head before the fix is empty, so that
statement held.)

## Not measured, with the diff as evidence

Core (E1), storage and durable writes (E2), G, M1F and V1 (E3), `knotrel-client` (E4), C1a,
C2 and C4 (E5): PLAN section 3. Carried v1.5.0 results: PLAN section 7. The restart times of
knotrel#374 are local observations from that pull request, not results of this campaign.

## First candidate `833d07a`

The two windows below were collected on `833d07a`, before the fix of knotrel#376. They are
kept unchanged; they do not decide anything for the release.

### Q3P of `833d07a` (window 2, 12 pairs ABBA, nonconforming)

| | v1.6.0 candidate | v1.5.0 |
| --- | --- | --- |
| Median events/s at C=0 / C=16 / C=64 | 178 835 / 96 545 / 78 898 | 170 628 / 91 464 / 78 355 |
| Share kept on the medians, C=16 (rule ≥ 50 %) | 54.0 % | 53.6 % |
| Share kept on the medians, C=64 (rule ≥ 25 %) | 44.1 % | 45.9 % |
| Pairs meeting the absolute rule | 9 of 12 | 10 of 12 |

Paired, candidate against v1.5.0 (events/s; positive is faster):

| Level | Median change | Interval | Class |
| --- | --- | --- | --- |
| C=16 (primary) | +3.0 % | [−11.8, +31.1] | INCONCLUSIVE |
| C=0 | +4.5 % | [+1.2, +13.6] | PASS |
| C=64 | −1.0 % | [−8.3, +8.0] | PASS |

**Q3 verdict: NOT MEASURED.** The shares meet the absolute rule on the medians for both
versions, but PLAN section 4.2 counts them as a verdict only from a conforming window, and
this window swapped out 778.6 MB. The figures are reported as diagnostic evidence. They do
not close the v1.5.0 exception. As in v1.5.0, the share kept at C=16 varies widely between
pairs (42–85 % for the candidate). Evaluation: `analysis/q3pair-evaluation.json`
(`scripts/evaluate_v150q_q3pair.py`, unchanged).

### C1b of `833d07a` (window 3, descriptive, nonconforming): before the fix

Three nodes and a one-member etcd on this host, a durable graph of 100 000 nodes owned by
`n1`, `read95-b8` requests for 15 s per observation, 6 observations per binary and
configuration (two runs of 3, in the order candidate, v1.5.0, v1.5.0, candidate). Ranges
over the 6 observations.

| Target and clients | Version | Answers/s | p50 | p99 | etcd CPU per answer |
| --- | --- | --- | --- | --- | --- |
| `n2` (421), 1 | v1.5.0 | 1 081–1 201 | 755–874 µs | 2.30–2.44 ms | 379–405 µs |
| `n2` (421), 1 | candidate | 2 038–2 151 | 458–472 µs | 1.48–1.65 ms | 175–184 µs |
| `n2` (421), 16 | v1.5.0 | 4 479–5 430 | 2.45–2.61 ms | 6.8–14.4 ms | 345–469 µs |
| `n2` (421), 16 | candidate | 2 678–2 740 | 5.54–5.62 ms | 8.98–9.39 ms | 166–172 µs |
| `n1` (200), 1 | v1.5.0 | 610–651 | 589–654 µs | 4.39–5.50 ms | 20–25 µs |
| `n1` (200), 1 | candidate | 612–687 | 583–614 µs | 4.35–4.60 ms | 19–22 µs |
| `n1` (200), 16 | v1.5.0 | 1 084–1 301 | 12.0–14.4 ms | 26.5–29.5 ms | 8–15 µs |
| `n1` (200), 16 | candidate | 1 078–1 202 | 13.1–14.4 ms | 27.8–30.4 ms | 11–14 µs |

Every answer from `n2` was a 421 with a valid hint naming `n1`, and no answer was a 503.

**What matches the prediction (PLAN section 4.3).** A 421 answer costs etcd about half the
CPU of v1.5.0, about 170–180 µs instead of 345–405 µs: one linearizable read instead of
two. At one client, the answer is also faster (p50 −40 %) and twice as many are served.
The owner's path (200) is unchanged.

**Finding F1: concurrent 421 answers are slower.** With 16 clients, the candidate served
2 678–2 740 421 answers per second against 4 479–5 430 for v1.5.0, with a p50 of 5.5 ms
against 2.5 ms. The etcd CPU per answer is the same at 16 clients as at one client, so the
shared confirmation read is not shared in practice: each answer seems to wait for its own
read, and those reads run one at a time per node. This is consistent with a throughput
ceiling of about one read round trip per answer. It affects only requests sent to a node
that does not own the graph, in cluster mode (Experimental). `knotrel-client` follows the
hint and caches the owner, so it sends few such requests. The cause was then found and fixed: see the C1b section of the final candidate.

The window was nonconforming (swap used +449.6 MB). Both binaries ran alternately in the
same window, and the 421 differences are far larger than the spread between observations.
They are still single-host figures with no network latency, not deployment figures.
Summary: `analysis/w3-c1b-summary.txt`; records: `analysis/w3-c1b-records.jsonl`.

## Evidence

Two raw campaigns on the qualification host: `evidence/v1.6.0-qualification-833d07a`
(windows 1–3 of the first candidate) and `evidence/v1.6.0-qualification-3968757` (windows 2
and 3 of the final candidate), each with build logs, binaries and their SHA-256, the window
records, host readings before and after each window, and the runners' raw output. Copies:
`analysis/` (first candidate) and `analysis/3968757/` (final candidate).
`cluster-probe-lock-derivation.diff` records the only change to a tool's lockfile (the
`knotrel-client` version in `tools/cluster-probe`). The feeder and `contention-probe` are
byte-identical across the two campaigns.

### Unexplained difference between the two v1.5.0 reference builds

The v1.5.0 server was rebuilt for the second campaign from the same commit (`0eba04d`) with
the same toolchain and flags, but the two binaries differ:

| Campaign | v1.5.0 reference server, SHA-256 |
| --- | --- |
| `833d07a` | `7ab963135da681cdd71a863be68d5e422d5b22283dbbcc008c943be036116d4a` |
| `3968757` | `44aaa4c82cffe45e9a8601bf97de4f2ef1ec427d62ef91ee0c01064ca6c9a3a3` |

The cause is **not explained**. It was not investigated beyond checking that neither binary
contains its campaign path. Both builds pass knotrel's release-binary smoke test. The
reference results of the final candidate's windows come from the second build only.
