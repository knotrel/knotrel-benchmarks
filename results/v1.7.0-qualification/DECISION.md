# v1.7.0 release qualification: decision record

Results in [REPORT.md](REPORT.md). Candidate `3b9ad2dd0e42d74f25beec79df8d2f28b52a3009`,
optimization B head `b40bf1e0a3482da7de3714792552d4457fd18210`, reference v1.6.0. Issue:
[knotrel#191](https://github.com/knotrel/knotrel/issues/191).

**State.** Decided by the maintainer on 2026-12-14: the decision on B, and, after reviewing the
results, every disposition below.

## Decision on B

- **Ship A alone in 1.7.0** (decided by the maintainer on 2026-12-14). The registered
  criteria gave **UNRESOLVED**. B1 (at least +10 % feeder throughput at 16 clients) is unresolved,
  at +13.0 % [−8.9 %, +27.2 %], with 2 of 12 rounds 26–27 % slower than A. B2–B5 are met.
  Under PLAN section 4.4, without a decision to adopt B, the release ships A.
- **knotrel#381 stays in draft** for a later evaluation. Its code, these results and the
  reasons for the decision are kept:
  - the gain at 16 clients is not stable across rounds;
  - B raises the query p95 during the catch-up by a further 30 % at 16 clients and 23 % at 64,
    on top of A;
  - the clear gain is at 64 clients, +26.3 % [+9.2 %, +39.2 %].

  A later evaluation would need more rounds at 16 clients.

## Table

| Result | Class | Disposition | Maintainer |
| --- | --- | --- | --- |
| **Q3**, feeder catch-up under query load (Q3P, conforming) | **PASS**: 82.4 % at C=16 (rule ≥ 50 %), 67.6 % at C=64 (rule ≥ 25 %); 12 of 12 pairs meet both | **The Q3 exception carried since v1.5.0 is closed**, by the rule of PLAN section 4.2: only a conforming PASS closes it. The 1.7.0 release notes say so, with the measured shares. | approved 2026-12-14 |
| Q3P regression check against v1.6.0 at C=16 | PASS: +52.9 % events/s [+21.2 %, +73.2 %] | Reported. | approved 2026-12-14 |
| Q3P at C=0 and C=64 (descriptive) | +0.7 % [−1.6, +14.0]; +39.1 % [+20.7, +61.4] | Reported. | — |
| **Q5**, A against v1.6.0 | **PASS**: throughput 99.8 % and 99.4 %, p99 97.6 % and 101.0 % | — | — |
| Q5, A+B against v1.6.0 (B4) | PASS | — | — |
| Block F, A against v1.6.0: feeder throughput and catch-up time at C=16 and C=64 | BETTER: +63.3 % and +48.5 % events/s; −38.7 % and −32.7 % catch-up time | Reported as the benefit of A. | approved 2026-12-14 |
| Block F, A against v1.6.0: query operations completed by 2, 5 and 20 s; request p50 and p99 over 20 s | WITHIN, all within ±2 % | Reported: the overall query behaviour is unchanged. | approved 2026-12-14 |
| Block F, A against v1.6.0: **query cost during the catch-up** | WORSE at C=16: requests/s −27.1 % [−33.8, −17.6], request p95 +49.7 % paired (+40.0 % of medians, 1.116 → 1.563 ms), p99 +47.2 %. C=64: p95 WORSE +31.3 %; requests/s and p99 INCONCLUSIVE | **Accepted as the cost of the faster catch-up**, which is about a third shorter, so the queries completed by 2, 5 and 20 s are unchanged. Disclosed in the 1.7.0 release notes, with the figures and the measured configuration. | approved 2026-12-14 |
| Block F, A against v1.6.0: feeder CPU and peak RSS | BETTER: CPU −42 % and −37 %; peak RSS −16 % | Reported. | — |
| Block F, A against v1.6.0: server and PostgreSQL CPU, server peak RSS | WITHIN or INCONCLUSIVE, no WORSE | Reported. | — |
| Adoption criteria B1–B5 | B1 unresolved; B2–B5 met → UNRESOLVED | See "Decision on B". | decided 2026-12-14: A alone |
| Correctness gates, arms v1.6.0, A and A+B (F3, Q5, Q3P) | PASS | — | — |
| Window F1 (block F, 12 rounds) | **NONCONFORMING** (A15: 85 636 swap-outs, +1 226 MB) | Kept as collected; decides nothing (amendment A1). | approved 2026-12-14 (A1) |
| Window F2 (block F, 2 of 12 rounds) | **STOPPED_NONCONFORMING** (A1 stop rule: 26 107 swap-outs from swap consolidation) | Kept as collected; decides nothing (amendment A2). | approved 2026-12-14 (A2) |
| Memory growth during campaigns | the Docker Desktop virtual machine; Knotrel, feeders and load tool return to baseline | Followed up in knotrel-benchmarks#110. | — |
| Collection time | 240.0 min, within the cap of 4 h 15 min | — | — |
| v1.6.0 results outside the diff (E1–E4) | carried | Dispositions stand (PLAN section 7). | — |
| #163 and #164 | no code on `main` (#163); no cells (#164) | Out of this campaign. The decision on the functional scope of 1.7.0 is separate. | — |

## Update 2026-12-17: B closed

The record above is kept as decided on 2026-12-14. On 2026-12-17 the maintainer took the later
decision on B:

- **A stays the default behaviour** of the feeder.
- **B is closed**: [knotrel#381](https://github.com/knotrel/knotrel/pull/381) is closed without
  merge and [knotrel#379](https://github.com/knotrel/knotrel/issues/379) is closed. The branch
  `feature/feeder-pipelined-events` is kept.
- **B is not in the scope of 1.8.0.** Its incremental benefit comes with a cost to the queries
  served during the catch-up, which the maintainer prefers to keep out of the default behaviour.
- **Backlog:** [knotrel#399](https://github.com/knotrel/knotrel/issues/399), no milestone, to
  evaluate an opt-in fast catch-up mode for operators who prefer draining large backlogs over
  query latency, with catch-ups of at least one million events.

### Supporting analysis (window F3, block F, 12 rounds)

Recomputed from the archived per-round `summary.json` of arms `a` and `ab`. Query requests/s are
measured over the catch-up interval only.

| Cell | Metric | A, median | A+B, median | Ratio of medians | Median of paired ratios |
| --- | --- | --- | --- | --- | --- |
| C=16 | feeder events/s | 163,879 | 173,240 | +5.7 % | +13.0 % [−8.9 %, +27.2 %] |
| C=16 | query requests/s during the catch-up | 31,030 | 24,406 | −21.3 % | −17.2 % |
| C=64 | feeder events/s | 122,925 | 157,430 | +28.1 % | +26.3 % [+9.2 %, +39.2 %] |
| C=64 | query requests/s during the catch-up | 37,679 | 31,891 | −15.4 % | −16.8 % |

**+6 % and +13 % at C=16.** Both come from the same 12 rounds. The +13.0 % is the registered
statistic of B1: the median of the 12 per-round ratios A+B / A, each taken within one round, with
its interval. The +5.7 % compares the median of the 12 A+B values with the median of the 12 A
values, ignoring which values come from the same round. With round-to-round variation this
large, the two need not agree, and the medians of the two arms come from different rounds. Only
the paired figure and its interval decide; the +5.7 % is descriptive. Neither is
precise: the paired interval spans −8.9 % to +27.2 %.

**What was observed (correlations).**

- Each catch-up was 94,600 events and lasted 0.46–0.76 s for A+B at C=16.
- Within each arm, rounds with a faster feeder had fewer query requests/s during the catch-up. At
  C=16 the correlation between the two over the 12 rounds is −0.82 for A+B, −0.51 for A and −0.76
  for the v1.6.0 feeder; at C=64 it is −0.29, −0.40 and −0.33.
- The two rounds where A+B was 26–27 % slower than A at C=16 (rounds 7 and 8) are the two A+B
  rounds with the most query requests/s (30,800 and 32,400, against 20,700–26,900 in the other
  ten). The v1.6.0 feeder ran at its usual rate in those rounds (109,400 and 103,500 events/s).
- Across arms, A+B had a faster feeder and fewer query requests/s than A in both cells.

**What is not demonstrated (causes).**

- That the feeder and the queries competing for the CPU explain the correlation. It is
  consistent with it, but no per-round CPU profile or scheduler trace was taken, and the
  direction cannot be read from the data: a faster feeder may take CPU from the queries, more
  query traffic may slow the feeder, or both may follow a third factor.
- That rounds 7 and 8 reflect noise rather than a behaviour of B. The data do not point to a
  defect of B (no 503 refusals, no correctness gate failed), but 12 rounds of sub-second
  catch-ups cannot rule one out.
- That B itself lowers the query rate. The lower query requests/s of A+B are measured, paired
  within rounds; the mechanism is not.

These limits are the reason [knotrel#399](https://github.com/knotrel/knotrel/issues/399) asks for
catch-ups of at least one million events.
