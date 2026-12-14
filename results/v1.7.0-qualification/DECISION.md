# v1.7.0 release qualification: decision record

Results in [REPORT.md](REPORT.md). Candidate `3b9ad2dd0e42d74f25beec79df8d2f28b52a3009`,
optimization B head `b40bf1e0a3482da7de3714792552d4457fd18210`, reference v1.6.0. Issue:
[knotrel#191](https://github.com/knotrel/knotrel/issues/191).

**State.** The maintainer decided on B on 2026-12-14. The other dispositions below are
**proposed**. The maintainer reviews them with the results before this record is merged and
before the release is prepared.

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
| **Q3**, feeder catch-up under query load (Q3P, conforming) | **PASS**: 82.4 % at C=16 (rule ≥ 50 %), 67.6 % at C=64 (rule ≥ 25 %); 12 of 12 pairs meet both | **The Q3 exception carried since v1.5.0 is closed**, by the rule of PLAN section 4.2: only a conforming PASS closes it. The 1.7.0 release notes say so, with the measured shares. | proposed |
| Q3P regression check against v1.6.0 at C=16 | PASS: +52.9 % events/s [+21.2 %, +73.2 %] | Reported. | proposed |
| Q3P at C=0 and C=64 (descriptive) | +0.7 % [−1.6, +14.0]; +39.1 % [+20.7, +61.4] | Reported. | — |
| **Q5**, A against v1.6.0 | **PASS**: throughput 99.8 % and 99.4 %, p99 97.6 % and 101.0 % | — | — |
| Q5, A+B against v1.6.0 (B4) | PASS | — | — |
| Block F, A against v1.6.0: feeder throughput and catch-up time at C=16 and C=64 | BETTER: +63.3 % and +48.5 % events/s; −38.7 % and −32.7 % catch-up time | Reported as the benefit of A. | proposed |
| Block F, A against v1.6.0: query operations completed by 2, 5 and 20 s; request p50 and p99 over 20 s | WITHIN, all within ±2 % | Reported: the overall query behaviour is unchanged. | proposed |
| Block F, A against v1.6.0: **query cost during the catch-up** | WORSE at C=16: requests/s −27.1 % [−33.8, −17.6], request p95 +49.7 % paired (+40.0 % of medians, 1.116 → 1.563 ms), p99 +47.2 %. C=64: p95 WORSE +31.3 %; requests/s and p99 INCONCLUSIVE | **Accepted as the cost of the faster catch-up**, which is about a third shorter, so the queries completed by 2, 5 and 20 s are unchanged. Disclosed in the 1.7.0 release notes, with the figures and the measured configuration. | proposed |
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
