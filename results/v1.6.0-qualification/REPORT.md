# v1.6.0 release qualification: report

Candidate knotrel `833d07a597fddd173643fa2dd169458fc4909fab` (release branch of
[knotrel#375](https://github.com/knotrel/knotrel/pull/375)) against v1.5.0
(`0eba04dc446c557c33fe46b329eb36a4614882a8`), on the qualification host (Apple M3, 8 cores,
16 GB, internal SSD), 2026-12-11. Plan: [PLAN.md](PLAN.md), frozen in `ca341a5d`, with
amendment A1 (`1904edfa`). Issue: [knotrel#190](https://github.com/knotrel/knotrel/issues/190).

## Outcome

| Result | Class |
| --- | --- |
| V2, default request and feeder paths against v1.5.0 (6 cells, 12 metrics) | **PASS**, 12 of 12 |
| Q3, feeder catch-up under 16 query clients (absolute rule) | **NOT MEASURED**: the paired window was complete but **nonconforming** (A15: 49 832 swap-outs, swap used +778.6 MB). The v1.5.0 Q3 exception stays in force. |
| Q3P regression check against v1.5.0 at C=16 | **INCONCLUSIVE** in a nonconforming window: +3.0 % events/s [−11.8, +31.1] |
| C1b, 421 answers, v1.5.0 against the candidate (descriptive) | etcd CPU per 421 answer halved at 1 and 16 clients; 421 answers per second **lower at 16 clients** (finding F1, below). Window nonconforming (swap used +449.6 MB). |
| Correctness gates of C1b (every answer a 421 with a valid hint naming the owner; no 503) | **PASS**, 48 of 48 |

No result was relabelled. Two of the three windows are nonconforming under A15: the host
ran out of free memory during the Docker windows (swap used rose from 722.6 MB to
1 950.8 MB of 2 048 MB over windows 2 and 3, with the desktop applications of the
session open). Window 1, without Docker, is conforming.

## Windows

| Window | Steps | Duration | A15 | State |
| --- | --- | --- | --- | --- |
| Preflight 1 | all windows | 0 s | — | stopped at the process check before any measurement: the launching shell's own command line contained `knotrel-server`. Relaunched (PLAN section 6). Kept in `preflight-failed-1/`. |
| 1 | V2 | 812 s | conforming (16 swap-ins, 256 KiB; no swap-out) | complete |
| 2 smoke | Q3P, 1 pair (excluded) | 141 s | conforming | complete |
| 2 | Q3P, 12 pairs | 1 619 s | **NONCONFORMING**: 49 832 swap-outs, swap used +778.6 MB | complete |
| 3 (first run) | C1b | 0 s | — | tool error before any observation (A1); kept as `w3-tool-error-1/` |
| 3 | C1b × 4 | 861 s | **NONCONFORMING**: 29 796 swap-outs, swap used +449.6 MB, 17.2 MB swapped in | complete |

## V2 (window 1, 12 pairs, deciding)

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

## Q3P (window 2, 12 pairs ABBA, nonconforming)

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

## C1b (window 3, descriptive, nonconforming)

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
hint and caches the owner, so it sends few such requests. The cause is not diagnosed here.

The window was nonconforming (swap used +449.6 MB). Both binaries ran alternately in the
same window, and the 421 differences are far larger than the spread between observations.
They are still single-host figures with no network latency, not deployment figures.
Summary: `analysis/w3-c1b-summary.txt`; records: `analysis/w3-c1b-records.jsonl`.

## Transfer to the release commit

`git diff 833d07a <release branch head>` over `crates/*/src`, `integrations/*/src`,
`Cargo.lock`, the `Cargo.toml` files, `rust-toolchain.toml` and `.cargo/` is empty: the
later commits of the release branch change only documentation.

## Not measured, with the diff as evidence

Core (E1), storage and durable writes (E2), G, M1F and V1 (E3), `knotrel-client` (E4), C1a,
C2 and C4 (E5): PLAN section 3. Carried v1.5.0 results: PLAN section 7. The restart times of
knotrel#374 are local observations from that pull request, not results of this campaign.

## Evidence

The raw campaign is `evidence/v1.6.0-qualification-833d07a` on the qualification host:
build logs, binaries and their SHA-256 (`analysis/binaries-sha256.txt`), the window
records, host readings before and after each window, and the runners' raw output.
`analysis/cluster-probe-lock-derivation.diff` records the only change to a tool's lockfile
(the `knotrel-client` version in `tools/cluster-probe`).
