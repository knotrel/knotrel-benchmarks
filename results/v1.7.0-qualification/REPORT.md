# v1.7.0 release qualification: report

Candidate knotrel `3b9ad2dd0e42d74f25beec79df8d2f28b52a3009` (`3b9ad2d`, `main` after
[knotrel#380](https://github.com/knotrel/knotrel/pull/380), optimization A, and
[knotrel#382](https://github.com/knotrel/knotrel/pull/382), the load tool) against v1.6.0
(`33ee0d6838cd7e9eb263e81c3b705ebf4e0518b4`), with optimization B as the separate head
`b40bf1e0a3482da7de3714792552d4457fd18210` ([knotrel#381](https://github.com/knotrel/knotrel/pull/381),
draft). Qualification host: Apple M3, 8 cores, 16 GB, internal SSD, 2026-12-14. Plan:
[PLAN.md](PLAN.md), frozen in `6d9906b` ([FREEZE.json](FREEZE.json)), with amendments A1
(`106b3a2`) and A2 (`a0090c6`). Issue: [knotrel#191](https://github.com/knotrel/knotrel/issues/191).
Decisions: [DECISION.md](DECISION.md).

## Outcome

| Result | Window | Verdict |
| --- | --- | --- |
| **Q3**, feeder catch-up under 16 and 64 query clients (deciding) | Q3P, 12 pairs, conforming | **PASS**: 82.4 % at C=16 (rule ≥ 50 %), 67.6 % at C=64 (rule ≥ 25 %). **The Q3 exception carried since v1.5.0 is closed.** |
| Q3P regression check against v1.6.0 at C=16 (deciding) | Q3P | **PASS**, no regression: +52.9 % events/s [+21.2 %, +73.2 %] |
| **Q5**, query cost in steady state, A against v1.6.0 (deciding) | Q5, 6 rounds, conforming | **PASS**: throughput 99.8 % and 99.4 % (rule ≥ 90 %), p99 97.6 % and 101.0 % (rule ≤ 125 %) |
| Q5, A+B against v1.6.0 (criterion B4) | Q5 | **PASS**: throughput 100.2 % and 100.0 %, p99 98.1 % and 100.6 % |
| Block F, A against v1.6.0 | F3, 12 rounds, conforming | feeder **+63 %** events/s at C=16 and **+49 %** at C=64; catch-up **39 %** and **33 %** shorter; queries completed by 2, 5 and 20 s unchanged; query requests slower **during** the catch-up |
| Adoption of B (B1–B5) | F3 and Q5 | **UNRESOLVED**: B1 unresolved, B2–B5 met. **The maintainer decided on 2026-12-14 to ship A alone**; knotrel#381 stays in draft |
| Correctness gates (v1.6.0, A, A+B) | F3, Q5, Q3P | all pass |

### At a glance: A against v1.6.0

Block F (L2, backlog of 100 000 changes, 20 s fixed interval, 12 rounds, window F3). The paired
change is the median of the 12 per-round ratios, and decides the class. The change of medians
compares the two medians directly. The interval is `[r(3), r(10)]` of the 12 ratios (coverage
96.14 %).

| | 16 query clients | 64 query clients |
| --- | --- | --- |
| Feeder throughput | **+63.3 %** [+38.7, +73.0] (104.0 → 163.9 k events/s) | **+48.5 %** [+24.1, +75.3] (80.9 → 122.9 k) |
| Catch-up time | **−38.7 %** [−42.2, −27.9] (0.910 → 0.578 s) | **−32.7 %** [−43.0, −19.4] (1.169 → 0.770 s) |
| Query operations completed by 2 s / 5 s / 20 s | +1.2 % / +1.2 % / +0.6 % (WITHIN) | +0.7 % / +0.4 % / −0.3 % (WITHIN) |
| Request p99 over the 20 s | +1.5 % (WITHIN) | 0.0 % (WITHIN) |
| Query requests/s **during** the catch-up | **−27.1 %** [−33.8, −17.6] | −17.9 % [−20.2, −8.1] |
| Request p95 **during** the catch-up | **+49.7 %** paired; +40.0 % of medians (1.116 → 1.563 ms) | **+31.3 %** paired; +32.0 % of medians (2.172 → 2.868 ms) |
| Feeder CPU / peak RSS | −41.6 % / −16.1 % | −36.7 % / −16.5 % |
| Server CPU and peak RSS | unchanged (WITHIN) | unchanged (WITHIN) |

**What this means for queries.** A makes the feeder apply the backlog faster, and the queries
running at the same time pay for it while the catch-up lasts: fewer requests per second and
a higher p95 and p99. The catch-up is about a third shorter, so the queries completed by 2 s,
by 5 s and by 20 s are the same as with v1.6.0 within 2 %. Once the feeder is ready, the query
latency is unchanged (Q5, and the 20 s p99).

## Windows

Every window ran with the host checks of PLAN section 6 and A15 (0 swap-outs and no growth of
swap used). From amendment A1, each window also started a fresh Docker virtual machine and
sampled memory, and the A1 stop rule was armed. F3, Q3P-smoke and Q3P required no swap in use
at the start (amendment A2, after a reboot).

| Window | UTC | Duration | Swap-outs | Swap used at start → growth | Free memory start → end | State |
| --- | --- | --- | --- | --- | --- | --- |
| F-smoke (1 round, excluded) | 13:22–13:28 | 6.1 min | 0 | 3 920 MB, −8 MB | 59 % → 44 % | conforming, excluded by design |
| F1 (block F, 12 rounds) | 13:34–14:46 | 72.3 min | 85 636 | 3 912 MB, **+1 226 MB** | 57 % → 39 % | **NONCONFORMING** (A15); kept, decides nothing |
| F2 (block F, A1) | 17:20–17:33 | 12.2 min | 26 107 | 2 772 MB, −1 953 MB | 76 % → 83 % | **STOPPED_NONCONFORMING** after 2 of 12 rounds (A1 stop rule); kept, decides nothing |
| Q5 (6 rounds) | 17:34–18:23 | 48.3 min | 0 | 819 MB, 0 | 82 % → 83 % | conforming |
| F3 (block F, A2) | 19:35–20:47 | 71.8 min | 0 | 0 MB, 0 | 91 % → 85 % | conforming |
| Q3P-smoke (1 pair, excluded) | 21:10–21:12 | 2.4 min | 0 | 0 MB, 0 | 85 % → 84 % | conforming, excluded by design |
| Q3P (12 pairs ABBA) | 21:13–21:40 | 26.9 min | 0 | 0 MB, 0 | 84 % → 82 % | conforming |

**Collection time: 240.0 minutes**, within the cap of 4 h 15 min (255 minutes) set by the
maintainer, build time excluded.

**Why F1 and F2 failed, and what the memory samples show** (details and follow-up:
[knotrel-benchmarks#110](https://github.com/knotrel/knotrel-benchmarks/issues/110)):

- **F1** ended in real memory pressure. Free memory fell from 57 % to 39 % while the host was
  also running desktop applications, with 3.9 GB of swap already in use.
- **F2**: free memory was 70–74 % when the swap-outs came. At the same time swap in use fell
  from 2 772 to 827 MB and the swap total shrank from 4 to 2 GB: macOS was consolidating the swap
  left over from before the window, and counts those moves as swap-outs. The A1 stop rule ended
  the window after the step in progress.
- **The progressive memory growth of the campaigns is the Docker Desktop virtual machine.** Its
  RSS grows through a window together with the page cache inside it, which PostgreSQL fills with
  WAL and data. It is not returned to macOS between observations. In F3 it went from about 2 GB
  to 10.7 GB (`ps` RSS) while free memory stayed at 75 % or more.
- **Knotrel, the feeders and the load tool return to their baseline after each observation**:
  server peak 54–173 MB, load tool 10–104 MB. Databases and replication slots are dropped after
  each observation. No sign of a leak.
- With no swap in use at the start and heavy applications closed, F3, Q3P-smoke and Q3P had no
  swap activity at all.

## Q3P: paired Q3 window against v1.6.0 (deciding for Q3)

12 pairs in ABBA order, cells `L2 G100k C=0, 16, 64`, 60 s windows, without
`LOAD_FIXED_SECS`. **Each side runs its own release's feeder** (PLAN section 4.2): the v1.6.0
server with `feeder-v160`, the candidate server with `feeder-a`. Evaluation:
[`analysis/q3pair-evaluation.json`](analysis/q3pair-evaluation.json)
(`scripts/evaluate_v150q_q3pair.py`, unchanged).

| | v1.6.0 | 1.7.0 candidate (A) |
| --- | ---: | ---: |
| Median events/s at C=0 | 175 872 | 179 458 |
| Median events/s at C=16 | 100 036 | 147 828 |
| Median events/s at C=64 | 91 090 | 121 247 |
| **Q3 share at C=16** (rule ≥ 50 %) | 56.9 % | **82.4 %** |
| **Q3 share at C=64** (rule ≥ 25 %) | 51.8 % | **67.6 %** |
| Pairs meeting both rules | 9 of 12 | 12 of 12 |

**Q3 verdict: PASS.** The window is complete and conforming, and both shares meet the rule. By
the rule of PLAN section 4.2, a PASS closes the Q3 exception carried since v1.5.0.

The margin is wide: 82.4 % against a bound of 50 %, and all 12 pairs meet both rules. In the
same window v1.6.0 kept 56.9 % at C=16. In its own qualification it kept 49.5 % (official FAIL).
v1.6.0's result therefore sits close to the bound and moves across it between windows; the
candidate's does not.

**Regression check against v1.6.0** (per pair `ln(ref / cand)` in events/s):

| Cell | Paired change, candidate against v1.6.0 | Interval | Class |
| --- | ---: | --- | --- |
| C=16 (deciding) | **+52.9 %** | [+21.2 %, +73.2 %] | PASS |
| C=0 (descriptive) | +0.7 % | [−1.6 %, +14.0 %] | PASS |
| C=64 (descriptive) | +39.1 % | [+20.7 %, +61.4 %] | PASS |

## Q5: query cost in steady state (deciding for Q5)

Cells `L1 G100k C=16` and `C=64`: writer at 1 000 changes/s, 60 s, 6 rounds in a Williams
order, the three feeders on the candidate server. Medians over the 6 rounds. Rule: query
throughput ≥ 90 % and client p99 ≤ 125 % of v1.6.0. Each HTTP request carries 8 query
operations.

| Arm | Cell | Requests/s | Operations/s | v1.6.0 requests/s | Throughput ratio | p99 (ms) | v1.6.0 p99 (ms) | p99 ratio | Verdict |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| A | C=16 | 48 014 | 384 114 | 48 112 | 99.8 % | 1.453 | 1.489 | 97.6 % | meets |
| A | C=64 | 46 842 | 374 734 | 47 130 | 99.4 % | 3.160 | 3.129 | 101.0 % | meets |
| A+B | C=16 | 48 222 | 385 779 | 48 112 | 100.2 % | 1.460 | 1.489 | 98.1 % | meets |
| A+B | C=64 | 47 118 | 376 946 | 47 130 | 100.0 % | 3.149 | 3.129 | 100.6 % | meets |

**Q5: PASS for A, PASS for A+B.**

## Block F: three feeders on the candidate server (window F3)

Arms `v160`, `a` and `ab` (the feeder binaries of v1.6.0, of the candidate, and of the B head),
all against the candidate server, which is the same code as v1.6.0's server (exclusion E3).
Cells `L2 G100k C=0, 16, 64`, 20 s fixed interval, 12 rounds in the frozen Williams order.
Evaluation: [`analysis/f3-feeders-evaluation.json`](analysis/f3-feeders-evaluation.json)
(`scripts/evaluate_v170q_feeders.py`).

**How to read the tables.**

- **Paired change**: the median over the 12 rounds of the per-round ratio arm/reference, shown
  as a percentage, with the interval `[r(3), r(10)]`. It decides the class.
- **Change of medians**: the ratio of the two medians, shown for reference. The two can differ,
  because the median of the ratios is not the ratio of the medians. For example, the request
  p95 during the catch-up at C=16, A against v1.6.0: the medians give 1.116 → 1.563 ms,
  **+40.0 %**, while the median of the 12 paired ratios is **+49.7 %**.
- **Class**: BETTER or WORSE when the whole interval is beyond the threshold (10 %, or 25 % for
  p99) on that side; WITHIN when the whole interval is inside the threshold; INCONCLUSIVE
  otherwise.
- **HTTP requests and query operations are counted separately.** Each request carries 8
  operations. For example, at C=16 the candidate completed 1.22 M requests in 20 s, which is
  9.78 M operations.
- Query metrics do not exist at C=0, which has no query clients.

**Q3 shares inside block F** (descriptive; medians, events/s at C=16 and C=64 over C=0):
v1.6.0 feeder 56.2 % and 43.7 %, A 88.3 % and 66.2 %, A+B 94.7 % and 86.0 %.


#### A against v1.6.0

| Metric | Cell | v1.6.0 | A | Change of medians | Paired change [interval] | Class |
| --- | --- | ---: | ---: | ---: | --- | --- |
| Feeder throughput (events/s) | C=0 | 185 111 | 185 573 | +0.2 % | +0.7 % [−3.5 %, +12.9 %] | INCONCLUSIVE |
| Feeder throughput (events/s) | C=16 | 103 989 | 163 879 | +57.6 % | +63.3 % [+38.7 %, +73.0 %] | BETTER |
| Feeder throughput (events/s) | C=64 | 80 924 | 122 925 | +51.9 % | +48.5 % [+24.1 %, +75.3 %] | BETTER |
| Catch-up time (s) | C=0 | 0.511 | 0.510 | −0.3 % | −0.7 % [−11.4 %, +3.7 %] | INCONCLUSIVE |
| Catch-up time (s) | C=16 | 0.910 | 0.578 | −36.5 % | −38.7 % [−42.2 %, −27.9 %] | BETTER |
| Catch-up time (s) | C=64 | 1.169 | 0.770 | −34.2 % | −32.7 % [−43.0 %, −19.4 %] | BETTER |
| Query requests/s during the catch-up (req/s) | C=16 | 41 057 | 31 030 | −24.4 % | −27.1 % [−33.8 %, −17.6 %] | WORSE |
| Query requests/s during the catch-up (req/s) | C=64 | 44 589 | 37 679 | −15.5 % | −17.9 % [−20.2 %, −8.1 %] | INCONCLUSIVE |
| Request p50 during the catch-up (ms) | C=16 | 0.257 | 0.319 | +24.0 % | +23.3 % [+13.7 %, +47.7 %] | WORSE |
| Request p50 during the catch-up (ms) | C=64 | 0.869 | 0.917 | +5.5 % | +6.2 % [+4.2 %, +11.5 %] | INCONCLUSIVE |
| Request p95 during the catch-up (ms) | C=16 | 1.116 | 1.563 | +40.0 % | +49.7 % [+20.8 %, +63.5 %] | WORSE |
| Request p95 during the catch-up (ms) | C=64 | 2.172 | 2.868 | +32.0 % | +31.3 % [+22.0 %, +38.9 %] | WORSE |
| Request p99 during the catch-up (ms) | C=16 | 2.370 | 3.478 | +46.8 % | +47.2 % [+28.5 %, +56.6 %] | WORSE |
| Request p99 during the catch-up (ms) | C=64 | 4.740 | 5.642 | +19.1 % | +17.1 % [+8.6 %, +42.4 %] | INCONCLUSIVE |
| HTTP requests completed by 2 s (requests) | C=16 | 104 156 | 104 022 | −0.1 % | +1.2 % [−0.9 %, +4.1 %] | WITHIN |
| HTTP requests completed by 2 s (requests) | C=64 | 99 375 | 101 863 | +2.5 % | +0.7 % [−1.8 %, +3.6 %] | WITHIN |
| Query operations completed by 2 s (operations) | C=16 | 833 248 | 832 180 | −0.1 % | +1.2 % [−0.9 %, +4.1 %] | WITHIN |
| Query operations completed by 2 s (operations) | C=64 | 795 000 | 814 904 | +2.5 % | +0.7 % [−1.8 %, +3.6 %] | WITHIN |
| HTTP requests completed by 5 s (requests) | C=16 | 292 865 | 293 260 | +0.1 % | +1.2 % [−0.9 %, +4.5 %] | WITHIN |
| HTTP requests completed by 5 s (requests) | C=64 | 278 616 | 280 255 | +0.6 % | +0.4 % [−1.7 %, +3.3 %] | WITHIN |
| Query operations completed by 5 s (operations) | C=16 | 2 342 920 | 2 346 076 | +0.1 % | +1.2 % [−0.9 %, +4.5 %] | WITHIN |
| Query operations completed by 5 s (operations) | C=64 | 2 228 924 | 2 242 040 | +0.6 % | +0.4 % [−1.7 %, +3.3 %] | WITHIN |
| HTTP requests completed by 20 s (requests) | C=16 | 1 217 474 | 1 223 016 | +0.5 % | +0.6 % [−0.6 %, +1.8 %] | WITHIN |
| HTTP requests completed by 20 s (requests) | C=64 | 1 168 956 | 1 170 436 | +0.1 % | −0.3 % [−1.8 %, +1.5 %] | WITHIN |
| Query operations completed by 20 s (operations) | C=16 | 9 739 792 | 9 784 128 | +0.5 % | +0.6 % [−0.6 %, +1.8 %] | WITHIN |
| Query operations completed by 20 s (operations) | C=64 | 9 351 652 | 9 363 484 | +0.1 % | −0.3 % [−1.8 %, +1.5 %] | WITHIN |
| Query operations during the catch-up (operations) | C=16 | 288 936 | 131 904 | −54.3 % | −57.4 % [−65.4 %, −42.6 %] | WORSE |
| Query operations during the catch-up (operations) | C=64 | 400 788 | 222 860 | −44.4 % | −45.6 % [−55.5 %, −32.9 %] | WORSE |
| Query operations after ready (operations) | C=16 | 9 414 164 | 9 659 024 | +2.6 % | +2.7 % [+1.3 %, +4.0 %] | WITHIN |
| Query operations after ready (operations) | C=64 | 8 997 028 | 9 137 308 | +1.6 % | +2.0 % [−0.0 %, +4.0 %] | WITHIN |
| Request p50 over the 20 s (ms) | C=16 | 0.214 | 0.212 | −0.9 % | −0.6 % [−2.0 %, +0.1 %] | WITHIN |
| Request p50 over the 20 s (ms) | C=64 | 1.003 | 1.004 | +0.1 % | +0.7 % [−1.9 %, +4.4 %] | WITHIN |
| Request p95 over the 20 s (ms) | C=16 | 0.475 | 0.472 | −0.7 % | −1.2 % [−3.6 %, +1.6 %] | WITHIN |
| Request p95 over the 20 s (ms) | C=64 | 1.763 | 1.755 | −0.4 % | +0.4 % [−2.1 %, +3.1 %] | WITHIN |
| Request p99 over the 20 s (ms) | C=16 | 1.058 | 1.077 | +1.8 % | +1.5 % [−0.8 %, +2.9 %] | WITHIN |
| Request p99 over the 20 s (ms) | C=64 | 2.443 | 2.450 | +0.3 % | −0.0 % [−0.8 %, +1.8 %] | WITHIN |
| Server CPU over the 20 s (CPU s) | C=0 | 0.14 | 0.14 | +0.0 % | +0.0 % [−7.1 %, +7.7 %] | WITHIN |
| Server CPU over the 20 s (CPU s) | C=16 | 100.00 | 100.27 | +0.3 % | +0.2 % [−0.5 %, +1.8 %] | WITHIN |
| Server CPU over the 20 s (CPU s) | C=64 | 98.20 | 97.77 | −0.4 % | +1.2 % [−2.3 %, +3.2 %] | WITHIN |
| Feeder CPU over the 20 s (CPU s) | C=0 | 0.435 | 0.370 | −14.9 % | −13.6 % [−16.3 %, −11.4 %] | BETTER |
| Feeder CPU over the 20 s (CPU s) | C=16 | 0.540 | 0.330 | −38.9 % | −41.6 % [−46.6 %, −32.7 %] | BETTER |
| Feeder CPU over the 20 s (CPU s) | C=64 | 0.550 | 0.340 | −38.2 % | −36.7 % [−43.6 %, −28.3 %] | BETTER |
| PostgreSQL CPU over the 20 s (CPU s) | C=0 | 3.32 | 3.27 | −1.4 % | −1.4 % [−5.4 %, +3.8 %] | WITHIN |
| PostgreSQL CPU over the 20 s (CPU s) | C=16 | 2.19 | 2.41 | +10.0 % | +9.1 % [−4.0 %, +18.8 %] | INCONCLUSIVE |
| PostgreSQL CPU over the 20 s (CPU s) | C=64 | 1.88 | 1.99 | +5.6 % | +3.8 % [−3.8 %, +26.4 %] | INCONCLUSIVE |
| Load tool CPU over the 20 s (CPU s) | C=0 | 0.34 | 0.34 | +0.0 % | +1.4 % [−2.9 %, +3.0 %] | WITHIN |
| Load tool CPU over the 20 s (CPU s) | C=16 | 45.63 | 45.59 | −0.1 % | +1.5 % [−3.1 %, +2.9 %] | WITHIN |
| Load tool CPU over the 20 s (CPU s) | C=64 | 48.34 | 48.68 | +0.7 % | −3.0 % [−6.5 %, +5.8 %] | WITHIN |
| Server peak RSS (MiB) | C=0 | 69.2 | 70.4 | +1.7 % | +2.9 % [−5.6 %, +9.2 %] | WITHIN |
| Server peak RSS (MiB) | C=16 | 120.1 | 115.2 | −4.0 % | +1.7 % [−5.5 %, +5.2 %] | WITHIN |
| Server peak RSS (MiB) | C=64 | 149.6 | 151.2 | +1.1 % | +1.3 % [−7.7 %, +7.0 %] | WITHIN |
| Feeder peak RSS (MiB) | C=0 | 12.99 | 10.48 | −19.3 % | −18.7 % [−22.4 %, −17.7 %] | BETTER |
| Feeder peak RSS (MiB) | C=16 | 13.62 | 11.45 | −16.0 % | −16.1 % [−16.5 %, −15.8 %] | BETTER |
| Feeder peak RSS (MiB) | C=64 | 13.67 | 11.42 | −16.5 % | −16.5 % [−16.7 %, −16.2 %] | BETTER |

#### A+B against A

| Metric | Cell | A | A+B | Change of medians | Paired change [interval] | Class |
| --- | --- | ---: | ---: | ---: | --- | --- |
| Feeder throughput (events/s) | C=0 | 185 573 | 182 991 | −1.4 % | −1.0 % [−2.9 %, +6.6 %] | WITHIN |
| Feeder throughput (events/s) | C=16 | 163 879 | 173 240 | +5.7 % | +13.0 % [−8.9 %, +27.2 %] | INCONCLUSIVE |
| Feeder throughput (events/s) | C=64 | 122 925 | 157 430 | +28.1 % | +26.3 % [+9.2 %, +39.2 %] | INCONCLUSIVE |
| Catch-up time (s) | C=0 | 0.510 | 0.517 | +1.4 % | +1.0 % [−6.2 %, +3.0 %] | WITHIN |
| Catch-up time (s) | C=16 | 0.578 | 0.546 | −5.4 % | −11.5 % [−21.4 %, +9.7 %] | INCONCLUSIVE |
| Catch-up time (s) | C=64 | 0.770 | 0.601 | −21.9 % | −20.8 % [−28.2 %, −8.5 %] | INCONCLUSIVE |
| Query requests/s during the catch-up (req/s) | C=16 | 31 030 | 24 406 | −21.3 % | −17.2 % [−27.2 %, −4.6 %] | INCONCLUSIVE |
| Query requests/s during the catch-up (req/s) | C=64 | 37 679 | 31 891 | −15.4 % | −16.8 % [−20.6 %, −4.6 %] | INCONCLUSIVE |
| Request p50 during the catch-up (ms) | C=16 | 0.319 | 0.393 | +23.3 % | +27.3 % [+6.2 %, +33.0 %] | INCONCLUSIVE |
| Request p50 during the catch-up (ms) | C=64 | 0.917 | 1.130 | +23.2 % | +22.7 % [+6.4 %, +35.5 %] | INCONCLUSIVE |
| Request p95 during the catch-up (ms) | C=16 | 1.563 | 2.081 | +33.2 % | +29.8 % [+11.7 %, +59.4 %] | WORSE |
| Request p95 during the catch-up (ms) | C=64 | 2.868 | 3.697 | +28.9 % | +22.8 % [+14.7 %, +42.5 %] | WORSE |
| Request p99 during the catch-up (ms) | C=16 | 3.478 | 4.194 | +20.6 % | +20.5 % [−3.4 %, +49.7 %] | INCONCLUSIVE |
| Request p99 during the catch-up (ms) | C=64 | 5.642 | 6.431 | +14.0 % | +11.4 % [−0.6 %, +25.2 %] | INCONCLUSIVE |
| HTTP requests completed by 2 s (requests) | C=16 | 104 022 | 102 199 | −1.8 % | −1.8 % [−5.0 %, +1.6 %] | WITHIN |
| HTTP requests completed by 2 s (requests) | C=64 | 101 863 | 100 492 | −1.3 % | −1.0 % [−2.4 %, +1.6 %] | WITHIN |
| Query operations completed by 2 s (operations) | C=16 | 832 180 | 817 592 | −1.8 % | −1.8 % [−5.0 %, +1.6 %] | WITHIN |
| Query operations completed by 2 s (operations) | C=64 | 814 904 | 803 940 | −1.3 % | −1.0 % [−2.4 %, +1.6 %] | WITHIN |
| HTTP requests completed by 5 s (requests) | C=16 | 293 260 | 290 448 | −1.0 % | −1.5 % [−2.5 %, +0.3 %] | WITHIN |
| HTTP requests completed by 5 s (requests) | C=64 | 280 255 | 279 797 | −0.2 % | −0.7 % [−2.3 %, +1.8 %] | WITHIN |
| Query operations completed by 5 s (operations) | C=16 | 2 346 076 | 2 323 588 | −1.0 % | −1.5 % [−2.5 %, +0.3 %] | WITHIN |
| Query operations completed by 5 s (operations) | C=64 | 2 242 040 | 2 238 376 | −0.2 % | −0.7 % [−2.3 %, +1.8 %] | WITHIN |
| HTTP requests completed by 20 s (requests) | C=16 | 1 223 016 | 1 220 458 | −0.2 % | −0.5 % [−1.2 %, +1.7 %] | WITHIN |
| HTTP requests completed by 20 s (requests) | C=64 | 1 170 436 | 1 169 388 | −0.1 % | −0.4 % [−1.5 %, +1.0 %] | WITHIN |
| Query operations completed by 20 s (operations) | C=16 | 9 784 128 | 9 763 664 | −0.2 % | −0.5 % [−1.2 %, +1.7 %] | WITHIN |
| Query operations completed by 20 s (operations) | C=64 | 9 363 484 | 9 355 104 | −0.1 % | −0.4 % [−1.5 %, +1.0 %] | WITHIN |
| Query operations during the catch-up (operations) | C=16 | 131 904 | 96 196 | −27.1 % | −35.9 % [−45.3 %, +5.8 %] | INCONCLUSIVE |
| Query operations during the catch-up (operations) | C=64 | 222 860 | 142 048 | −36.3 % | −35.8 % [−43.1 %, −16.7 %] | WORSE |
| Query operations after ready (operations) | C=16 | 9 659 024 | 9 667 468 | +0.1 % | +0.1 % [−1.4 %, +0.9 %] | WITHIN |
| Query operations after ready (operations) | C=64 | 9 137 308 | 9 217 460 | +0.9 % | +0.4 % [−0.9 %, +1.9 %] | WITHIN |
| Request p50 over the 20 s (ms) | C=16 | 0.212 | 0.212 | +0.2 % | +0.4 % [−0.9 %, +1.6 %] | WITHIN |
| Request p50 over the 20 s (ms) | C=64 | 1.004 | 1.012 | +0.8 % | +0.1 % [−1.5 %, +3.6 %] | WITHIN |
| Request p95 over the 20 s (ms) | C=16 | 0.472 | 0.470 | −0.3 % | −0.4 % [−3.7 %, +1.1 %] | WITHIN |
| Request p95 over the 20 s (ms) | C=64 | 1.755 | 1.769 | +0.8 % | +0.5 % [−1.1 %, +2.9 %] | WITHIN |
| Request p99 over the 20 s (ms) | C=16 | 1.077 | 1.080 | +0.3 % | +1.0 % [−2.4 %, +2.0 %] | WITHIN |
| Request p99 over the 20 s (ms) | C=64 | 2.450 | 2.429 | −0.9 % | −0.5 % [−2.1 %, +4.5 %] | WITHIN |
| Server CPU over the 20 s (CPU s) | C=0 | 0.14 | 0.14 | +0.0 % | +0.0 % [+0.0 %, +7.7 %] | WITHIN |
| Server CPU over the 20 s (CPU s) | C=16 | 100.27 | 100.20 | −0.1 % | −0.0 % [−1.2 %, +1.6 %] | WITHIN |
| Server CPU over the 20 s (CPU s) | C=64 | 97.77 | 98.44 | +0.7 % | +0.6 % [−2.8 %, +4.1 %] | WITHIN |
| Feeder CPU over the 20 s (CPU s) | C=0 | 0.370 | 0.415 | +12.2 % | +10.7 % [+7.9 %, +13.9 %] | INCONCLUSIVE |
| Feeder CPU over the 20 s (CPU s) | C=16 | 0.330 | 0.315 | −4.5 % | −4.7 % [−13.5 %, +6.9 %] | INCONCLUSIVE |
| Feeder CPU over the 20 s (CPU s) | C=64 | 0.340 | 0.320 | −5.9 % | −4.4 % [−18.9 %, +6.5 %] | INCONCLUSIVE |
| PostgreSQL CPU over the 20 s (CPU s) | C=0 | 3.27 | 3.28 | +0.2 % | +0.0 % [−4.1 %, +2.8 %] | WITHIN |
| PostgreSQL CPU over the 20 s (CPU s) | C=16 | 2.41 | 2.75 | +13.9 % | +7.2 % [+3.9 %, +25.7 %] | INCONCLUSIVE |
| PostgreSQL CPU over the 20 s (CPU s) | C=64 | 1.99 | 2.19 | +10.6 % | +8.7 % [+2.3 %, +21.7 %] | INCONCLUSIVE |
| Load tool CPU over the 20 s (CPU s) | C=0 | 0.34 | 0.34 | +0.0 % | −1.4 % [−2.9 %, +3.0 %] | WITHIN |
| Load tool CPU over the 20 s (CPU s) | C=16 | 45.59 | 45.28 | −0.7 % | −0.7 % [−3.0 %, +1.5 %] | WITHIN |
| Load tool CPU over the 20 s (CPU s) | C=64 | 48.68 | 47.84 | −1.7 % | −1.3 % [−8.6 %, +4.1 %] | WITHIN |
| Server peak RSS (MiB) | C=0 | 70.4 | 70.3 | −0.1 % | −1.8 % [−6.1 %, +5.0 %] | WITHIN |
| Server peak RSS (MiB) | C=16 | 115.2 | 118.6 | +2.9 % | +2.6 % [−5.7 %, +6.0 %] | WITHIN |
| Server peak RSS (MiB) | C=64 | 151.2 | 151.6 | +0.3 % | −0.1 % [−0.6 %, +3.7 %] | WITHIN |
| Feeder peak RSS (MiB) | C=0 | 10.48 | 11.40 | +8.7 % | +8.5 % [+7.9 %, +9.6 %] | WITHIN |
| Feeder peak RSS (MiB) | C=16 | 11.45 | 12.47 | +8.9 % | +8.7 % [+2.6 %, +9.6 %] | WITHIN |
| Feeder peak RSS (MiB) | C=64 | 11.42 | 12.46 | +9.1 % | +9.2 % [+8.9 %, +9.5 %] | WITHIN |

## Adoption of B: criteria B1–B5 (window F3, Q5)

| | Criterion | Interval or verdict | State |
| --- | --- | --- | --- |
| B1 | at least +10 % feeder throughput at 16 clients, A+B against A | +13.0 % [−8.9 %, +27.2 %]; the lower bound is below +10 % | **unresolved** |
| B2 | no significant regression at 64 clients | events/s +26.3 % [+9.2, +39.2]; operations by 20 s −0.4 % [−1.5, +1.0]; 20 s p99 −0.5 % paired [−2.1, +4.5] | met |
| B3 | at most −5 % on operations completed by 20 s | C=16 −0.5 % [−1.2, +1.7]; C=64 −0.4 % [−1.5, +1.0] | met |
| B4 | Q5 PASS against v1.6.0 | PASS | met |
| B5 | correctness and fault-injection checks | gates of arm `ab` pass; knotrel#381 CI green on `b40bf1e` | met |

**Result: UNRESOLVED**, so by PLAN section 4.4 the report makes no recommendation of its own.

At C=16, A+B was faster than A in 9 of 12 rounds, **26–27 % slower** in rounds 7 and 8, and
9 % slower in round 10
(per-round ratios 1.10, 1.40, 1.18, 1.37, 1.14, 1.21, 0.73, 0.74, 1.12, 0.91, 1.27, 1.04). At
C=64, B adds +26 % throughput and 21 % shorter catch-ups. B also raises the request p95 during
the catch-up by a further 30 % at C=16 and 23 % at C=64, and the feeder's peak RSS by about
9 % (11.4 → 12.5 MiB).

**Maintainer's decision (2026-12-14): ship A alone.** knotrel#381 stays in draft for a later
evaluation, with its code, these results and the reasons for the decision.

**Fallback check, A alone** (PLAN section 4.4): Q5 PASS and every gate of arm `a` passes. The
candidate ships A, and Q3P ran with `feeder-a`.

## Nonconforming windows F1 and F2 (kept, decide nothing)

They are reported as collected, never replaced. Evaluations:
[`analysis/f1-feeders-evaluation-nonconforming.json`](analysis/f1-feeders-evaluation-nonconforming.json),
[`analysis/f2-feeders-evaluation-stopped.json`](analysis/f2-feeders-evaluation-stopped.json).

| Feeder throughput, paired change | F1 (12 rounds, NONCONFORMING) | F2 (2 rounds, STOPPED) | F3 (deciding) |
| --- | --- | --- | --- |
| A against v1.6.0, C=16 | +54.4 % [+41.3, +83.5] | 2 rounds, no interval | +63.3 % [+38.7, +73.0] |
| A against v1.6.0, C=64 | +47.4 % [+34.6, +60.7] | 2 rounds, no interval | +48.5 % [+24.1, +75.3] |
| A+B against A, C=16 | +32.1 % [−12.4, +45.4] | 2 rounds, no interval | +13.0 % [−8.9, +27.2] |
| A+B against A, C=64 | +22.4 % [+10.8, +34.2] | 2 rounds, no interval | +26.3 % [+9.2, +39.2] |
| B1–B5 | B1 unresolved, B2–B5 met | incomplete | B1 unresolved, B2–B5 met |

F1 agrees with F3 in direction and order of magnitude, and gives the same B1 state. F2's
evaluator reports failed gates and B5 contradicted only because rounds 3–12 are missing
("missing observation"). No correctness gate failed in any observation.

## Transfer to the release commit

On 2026-12-14 knotrel `main` has no commit after `3b9ad2d`. Later commits on the release branch
may change only documentation outside `crates/*/src`, `integrations/*/src`, `Cargo.lock`, the
`Cargo.toml` files and the toolchain (PLAN section 2). The release preparation repeats this
check on the release commit.

## Not measured, with the diff as evidence

Server, core, storage, runtime, cluster and client have an empty diff between v1.6.0 and the
candidate (exclusions E1–E4, verified in [FREEZE.json](FREEZE.json)). Their v1.6.0 results and
dispositions stand (PLAN section 7). #163 has no code on `main` and is out of this campaign.
#164 adds no cells.

## Evidence

- Raw campaign: `evidence/v1.7.0-qualification-3b9ad2d` on the qualification host. It will be
  archived in `knotrel/knotrel-qualification-evidence`.
- [`analysis/`](analysis/): the evaluations, the swap records and compressed memory samples of
  every window, the F2 stop record, the binary hashes, and the feeder diffs.
- Binaries (SHA-256, [`analysis/binaries-sha256.txt`](analysis/binaries-sha256.txt)):
  candidate server `21af4fd8…`, v1.6.0 server `a1a3df98…`, `feeder-v160` `18d2226d…`,
  `feeder-a` `0d39ff92…`, `feeder-ab` `aa1b7048…`, load tool `537bdc2b…`. Toolchain rustc
  1.100.0, built 2026-12-14T13:19:46Z.
