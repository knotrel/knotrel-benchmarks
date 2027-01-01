# Knotrel 1.9.0, PostgreSQL and Neo4j: second round

Measured on 2027-01-01 on one Apple M3 Mac. All results are for macOS. The
[plan](../PLAN.md) was approved and frozen before the first run. For
[#181](https://github.com/knotrel/knotrel-benchmarks/issues/181).

The tables come from `scripts/xcomp_v190_report.py`, which reads the analysis named in
[`ANALYSES.json`](ANALYSES.json). [`CELLS.md`](CELLS.md) has every comparison. Knotrel's developer
ran this campaign.

## 1. Summary

**Against PostgreSQL and Neo4j.** The graphs were chosen because Knotrel 1.7.0 was weak on them: there
another system was better in 120 comparisons. Now, of those 120:

- Knotrel 1.9.0 is better in 87, all but 5 of them against Neo4j;
- 1 is level and 5 are inconclusive;
- PostgreSQL is still better in 7;
- 20 have no class, because one PostgreSQL run is missing (section 2).

Neo4j is better in 1 comparison that was level in 1.7.0. So another system is better than 1.9.0 in
8 classed comparisons, and section 3 lists them all. Two more, without a class, also favour
PostgreSQL in all five of their runs.

**High mixed load.** Knotrel 1.9.0 answered every request on all five graphs. On the four generated
ones, 1.7.0 had answered between 58 % and 98 %.

**Against 1.8.0.** No comparison shows 1.8.0 better beyond the margins. Queries that run during
updates are much faster in 1.9.0. Some CPU and update times are up to 8 % higher, within the margin
(section 4).

**Loading and restart.** Durable Knotrel was the first to be ready on all five graphs. After a
restart, PostgreSQL is ready sooner than Knotrel on the 100,000-node hub graph and on the graph of
1,000,000 nodes.

**Correctness.** Every answer was checked, and none was wrong in any system.

**This is not a general ranking.** The graphs were chosen for Knotrel's weak points, and the
comparisons are correlated: one graph gives dozens of them. Their counts are not a score, and they
cannot be compared with the totals of 1.7.0.

## 2. What ran

All ten windows are valid, and none was repeated.

<!-- table windows, generated: do not edit -->
| Session | Window | Block | Dataset | Status | Formal | Use | Observations |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1.9.0 | p-g1-fragmented-100000 | G1 | fragmented-100000 | CONFORMING | yes | classified | 20 |
| 1.9.0 | p-g1-hub-100000 | G1 | hub-100000 | CONFORMING | yes | classified | 19 |
| 1.9.0 | p-g1-snap-webgoogle | G1-R | snap-webgoogle | CONFORMING | yes | classified | 18 |
| 1.9.0 | p-g1-sparse-d4-10000 | G1 | sparse-d4-10000 | CONFORMING | yes | classified | 19 |
| 1.9.0 | p-g1-sparse-d4-1000000 | G1 | sparse-d4-1000000 | CONFORMING | yes | classified | 19 |
| 1.9.0 | p-i-rep1 | I | compared-datasets | CONFORMING | yes | import (descriptive) | 15 |
| 1.9.0 | p-i-rep2 | I | compared-datasets | CONFORMING | yes | import (descriptive) | 15 |
| 1.9.0 | p-i-rep3 | I | compared-datasets | CONFORMING | yes | import (descriptive) | 15 |
| 1.9.0 | p-v-fragmented-100000 | V | fragmented-100000 | CONFORMING | yes | classified | 16 |
| 1.9.0 | p-v-sparse-d4-1000000 | V | sparse-d4-1000000 | CONFORMING | yes | classified | 19 |

**Runs not used.** Nine runs were disturbed: eight by macOS services that used the CPU, and one because
the Mac was not on mains power for a moment. Eight were repeated successfully in the same window. The
ninth, PostgreSQL in round 5 on `fragmented-100000`, could not be repeated within the time limit of
the window. The other three units listed are PostgreSQL loads, explained in section 5.

<!-- table exclusions, generated: do not edit -->
| Session | Window | Observation | Arm | Round | Attempt | Status | Reasons | Replaced by attempt |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1.9.0 | p-g1-fragmented-100000 | 00-K-CF-D-r5 | K-CF-D | 5 | 0 | INVALID | not on AC power | 1 |
| 1.9.0 | p-g1-fragmented-100000 | 02-PG-CTE-r0 | PG-CTE | 0 | 0 | INVALID | external CPU 0.55 cores over 10 s > 0.5 (busiest: duetexpertd 0.99, locationd 0.02, BiomeAgent 0.01) | 1 |
| 1.9.0 | p-g1-fragmented-100000 | 01-PG-CTE-r5 | PG-CTE | 5 | 0 | INVALID | external CPU 0.52 cores over 10 s > 0.5 (busiest: fseventsd 0.19, Finder 0.09, mds_stores 0.01) | None |
| 1.9.0 | p-g1-hub-100000 | 02-N4J-CY-r5 | N4J-CY | 5 | 0 | INVALID | external CPU 0.56 cores over 10 s > 0.5 (busiest: amsengagementd 0.41, mds 0.31, amsondevicestoraged 0.07) | 1 |
| 1.9.0 | p-g1-sparse-d4-10000 | 02-K-CF-D-r5 | K-CF-D | 5 | 0 | INVALID | external CPU 0.57 cores over 10 s > 0.5 (busiest: duetexpertd 1.04, AppPredictionIntentsHelperService 0.07, BackgroundShortcutRunner 0.05) | 1 |
| 1.9.0 | p-g1-sparse-d4-1000000 | 02-K-CF-D-r5 | K-CF-D | 5 | 0 | INVALID | external CPU 0.52 cores over 10 s > 0.5 (busiest: BackgroundShortcutRunner 0.49, duetexpertd 0.18, contactsd 0.04) | 1 |
| 1.9.0 | p-v-sparse-d4-1000000 | 09-K-CF-D-r4 | K-CF-D | 4 | 0 | INVALID | external CPU 0.51 cores over 10 s > 0.5 (busiest: mobileassetd 0.38, WallpaperAerialsExtension 0.08, WindowServer 0.08) | 1 |
| 1.9.0 | p-v-sparse-d4-1000000 | 12-K-CF-D-r6 | K-CF-D | 6 | 0 | INVALID | external CPU 0.51 cores over 10 s > 0.5 (busiest: softwareupdated 0.52, WindowServer 0.09, WallpaperAerialsExtension 0.07) | 1 |
| 1.9.0 | p-v-sparse-d4-1000000 | 11-K-CF-D-180-r5 | K-CF-D-180 | 5 | 0 | INVALID | external CPU 0.57 cores over 10 s > 0.5 (busiest: duetexpertd 0.99, WallpaperAerialsExtension 0.09, WindowServer 0.08) | 1 |
| 1.9.0 | p-i-rep1 | 14-PG-L-r5 | PG-L | 5 | 0 | FAILED | RuntimeError: first query: timeout | None |
| 1.9.0 | p-i-rep2 | 13-PG-L-r5 | PG-L | 5 | 0 | FAILED | RuntimeError: first query: timeout | None |
| 1.9.0 | p-i-rep3 | 12-PG-L-r5 | PG-L | 5 | 0 | FAILED | RuntimeError: first query: timeout | None |

**What the missing run costs.** With 5 rounds of 6, the rules of the plan give no class to the
comparisons with PostgreSQL on `fragmented-100000`. The next table only describes them. "Whole
interval" means that all five runs are beyond the margin on the same side.

<!-- table missing-round, generated: do not edit -->
| Graph | Other system | Cells | Whole interval favours Knotrel | Favours the other system | Neither |
| --- | --- | --- | --- | --- | --- |
| fragmented-100000 | PG-BFS | 32 | 27 | 1 | 4 |
| fragmented-100000 | PG-CTE | 83 | 58 | 1 | 24 |

The two that favour PostgreSQL:

<!-- table missing-round-better, generated: do not edit -->
| Graph | Stage | Class of query | Metric | Other system | Its median | Knotrel median | Change | Interval | Rounds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| fragmented-100000 | R16 | Q+s | latency_p50_us | PG-BFS | 104 | 144 | -28.3 % | [-31.9 %, -26.9 %] | 5/6 |
| fragmented-100000 | R16 | Q+s | latency_p50_us | PG-CTE | 91 | 144 | -36.8 % | [-38.9 %, -36.6 %] | 5/6 |

## 3. Against PostgreSQL and Neo4j

**How the unfavourable comparisons of 1.7.0 look now.** This compares classes, not values: the two
campaigns ran on different days, and the state of the Mac differed.

<!-- table against-170, generated: do not edit -->
| Graph | Other system | Cells better than Knotrel 1.7.0 | Now: Knotrel better | Now: level | Now: inconclusive | Now: other system better | Now: no class |
| --- | --- | --- | --- | --- | --- | --- | --- |
| fragmented-100000 | N4J-CY | 15 | 14 | 1 | 0 | 0 | 0 |
| fragmented-100000 | PG-BFS | 5 | 0 | 0 | 0 | 0 | 5 |
| fragmented-100000 | PG-CTE | 15 | 0 | 0 | 0 | 0 | 15 |
| hub-100000 | N4J-CY | 7 | 5 | 0 | 2 | 0 | 0 |
| sparse-d4-10000 | N4J-CY | 30 | 28 | 0 | 2 | 0 | 0 |
| sparse-d4-10000 | PG-BFS | 3 | 0 | 0 | 0 | 3 | 0 |
| sparse-d4-10000 | PG-CTE | 8 | 5 | 0 | 1 | 2 | 0 |
| sparse-d4-1000000 | N4J-CY | 35 | 35 | 0 | 0 | 0 | 0 |
| sparse-d4-1000000 | PG-BFS | 1 | 0 | 0 | 0 | 1 | 0 |
| sparse-d4-1000000 | PG-CTE | 1 | 0 | 0 | 0 | 1 | 0 |
| **all** |  | 120 | 87 | 1 | 5 | 7 | 20 |

**Where another system is better than 1.9.0.** This is the complete list of classed comparisons.

<!-- table better, generated: do not edit -->
| Graph | Stage | Class of query | Metric | Better system | Unit | Its median [interval] | Knotrel median [interval] | Change | Interval | Class in 1.7.0 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| sparse-d4-10000 | R16 | Q+s | latency_p50_us | PG-BFS | µs | 120 [115, 125] | 144 [143, 146] | -16.7 % | [-20.1 %, -13.8 %] | FASTER |
| sparse-d4-10000 | R16 | Q-l>s | latency_p50_us | PG-BFS | µs | 64 [62, 67] | 144 [143, 146] | -55.6 % | [-56.6 %, -53.8 %] | FASTER |
| sparse-d4-10000 | R16 | Q-s>l | latency_p50_us | PG-BFS | µs | 45.5 [44, 48] | 144 [143, 146] | -68.4 % | [-69.4 %, -67.1 %] | FASTER |
| sparse-d4-10000 | U-B1 | - | stack_cpu_s_per_ok | PG-CTE | CPU s/request | 0.000118 [0.000114, 0.000122] | 0.000163 [0.00016, 0.000183] | -27.2 % | [-35.4 %, -24.2 %] | SMALLER |
| sparse-d4-10000 | U-bridge | - | rw_after_link_us | PG-CTE | µs | 64.4 [55.7, 66.1] | 106 [74.2, 121] | -40 % | [-50.5 %, -12.9 %] | FASTER |
| sparse-d4-1000000 | R16 | Q-s>l | latency_p50_us | PG-BFS | µs | 119 [111, 130] | 148 [147, 150] | -19.6 % | [-26 %, -12.2 %] | FASTER |
| sparse-d4-1000000 | U-B16 | - | stack_cores_mean | PG-CTE | cores | 0.155 [0.154, 0.161] | 0.182 [0.179, 0.184] | -14.2 % | [-16.7 %, -12 %] | SMALLER |
| sparse-d4-1000000 | U-B16 | batch | latency_p95_us | N4J-CY | µs | 4,100 [4,090, 4,130] | 4,680 [4,620, 4,720] | -12.2 % | [-12.9 %, -10.7 %] | EQUIVALENT |

- **PostgreSQL's search function (PG-BFS) with 16 clients** has a lower median for some queries on
  the two sparse graphs.
- **PostgreSQL uses less CPU** for single updates on the smallest graph, and for batches of 16 on
  the graph of 1,000,000 nodes. It also reads a just restored link sooner on the smallest graph.
- **Neo4j's 95th percentile for batches of 16** is 12 % lower on the graph of 1,000,000 nodes.

The campaign did not look for the cause of any of them.

**By topic.** K counts the comparisons in which Knotrel is better, O those in which the other system
is, `=` the level ones, `?` the inconclusive ones and n those without a class. The factor is the
median over the classed comparisons, with its range. It describes them and is not an overall effect.

<!-- table summary, generated: do not edit -->
| Topic | G1: N4J-CY vs K-CF-D | G1: PG-CTE vs K-CF-D | G1: PG-BFS vs K-CF-D | G1-R: N4J-CY vs K-CF-D | G1-R: PG-CTE vs K-CF-D |
| --- | --- | --- | --- | --- | --- |
| **Queries only (R1, R16)**<br>ratio: median latency, other ÷ Knotrel: above 1, Knotrel is faster | K 95 · O 0 · = 3 · ? 0 · n 0; ×2.5 (×0.93 to ×17, 30 cells) | K 42 · O 0 · = 0 · ? 1 · n 55; ×240 (×0.99 to ×26,430, 22 cells) | K 67 · O 4 · = 0 · ? 3 · n 24; ×3 (×0.31 to ×1,028, 24 cells) | K 24 · O 0 · = 2 · ? 0 · n 0; ×4.1 (×0.96 to ×22, 8 cells) | K 8 · O 0 · = 0 · ? 0 · n 18; ×305 (×3.3 to ×55,715, 6 cells) |
| **Updates (U)**<br>ratio: median commit latency, other ÷ Knotrel: above 1, Knotrel is faster | K 22 · O 1 · = 28 · ? 25 · n 16; ×1.2 (×0.8 to ×1.8, 20 cells) | K 24 · O 0 · = 5 · ? 28 · n 35; ×1.3 (×0.65 to ×1.5, 15 cells) | not measured | K 7 · O 0 · = 9 · ? 3 · n 4; ×1.3 (×0.98 to ×1.6, 5 cells) | K 15 · O 0 · = 0 · ? 4 · n 4; ×1.2 (×0.92 to ×1.6, 5 cells) |
| **Moderate mixed load (M1–M3)**<br>ratio: median latency, other ÷ Knotrel: above 1, Knotrel is faster | K 87 · O 0 · = 16 · ? 16 · n 100; ×1.6 (×0.98 to ×8.4, 69 cells) | K 41 · O 0 · = 7 · ? 10 · n 161; ×3.3 (×1 to ×2,691, 36 cells) | K 16 · O 0 · = 2 · ? 2 · n 53; ×1.9 (×1 to ×14, 12 cells) | K 35 · O 0 · = 6 · ? 2 · n 14; ×1.9 (×0.99 to ×11, 18 cells) | K 0 · O 0 · = 0 · ? 0 · n 57 |
| **High mixed load (MH)**<br>ratio: answered requests per second, other ÷ Knotrel: above 1, the other arm answers more | K 45 · O 0 · = 2 · ? 4 · n 22; ×1 (×0.89 to ×1, 4 cells) | K 0 · O 0 · = 0 · ? 0 · n 73 | not measured | K 18 · O 0 · = 1 · ? 0 · n 0; ×1 (×1 to ×1, 1 cells) | K 0 · O 0 · = 0 · ? 0 · n 19 |
| **Memory (whole stack, steady)**<br>ratio: steady memory, other ÷ Knotrel: above 1, Knotrel uses less | K 36 · O 0 · = 0 · ? 0 · n 4; ×42 (×6.9 to ×176, 36 cells) | K 0 · O 0 · = 0 · ? 0 · n 40 | K 0 · O 0 · = 0 · ? 0 · n 12 | K 9 · O 0 · = 0 · ? 0 · n 1; ×6.6 (×6.4 to ×7.3, 9 cells) | K 0 · O 0 · = 0 · ? 0 · n 10 |
| **CPU per successful request**<br>ratio: CPU seconds per request, other ÷ Knotrel: above 1, Knotrel uses less | K 36 · O 0 · = 0 · ? 0 · n 4; ×4.3 (×2 to ×13, 36 cells) | K 24 · O 1 · = 1 · ? 1 · n 13; ×155 (×0.73 to ×22,629, 27 cells) | K 9 · O 0 · = 0 · ? 0 · n 3; ×16 (×6.9 to ×336, 9 cells) | K 9 · O 0 · = 0 · ? 0 · n 1; ×7.6 (×2.7 to ×16, 9 cells) | K 9 · O 0 · = 0 · ? 0 · n 1; ×550 (×1.5 to ×54,428, 9 cells) |

PostgreSQL's memory has no class, because the method failed its validation in 1.7.0. This report
makes no statement about it.

**High mixed load.** The rate is fixed, and the same for every system. Each column is a separate
median over the rounds, and "not sent" counts only the rounds that have such requests, so the two
shares need not add up to 100 %. In the rows with CLIENT_LIMITED rounds the load tool sent late, so
they are not evidence for a comparison.

<!-- table mh-context, generated: do not edit -->
| Session | Block | Dataset | Arm | Offered/s | Answered % | Not sent % | Correct/s | CLIENT_LIMITED rounds | Q+s p50 µs (from intended send) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1.9.0 | G1 | fragmented-100000 | K-CF-D | 13,100 | 100 | 0 (none recorded) | 13,100 | 0/6 | 34 |
| 1.9.0 | G1 | fragmented-100000 | N4J-CY | 13,100 | 100 | 0 (none recorded) | 13,100 | 0/6 | 84.5 |
| 1.9.0 | G1 | fragmented-100000 | PG-CTE | 13,100 | 100 | 0 (none recorded) | 13,100 | 0/5 | 98 |
| 1.9.0 | G1 | hub-100000 | K-CF-D | 11,700 | 100 | 0 (none recorded) | 11,700 | 0/6 | 53 |
| 1.9.0 | G1 | hub-100000 | N4J-CY | 11,700 | 89.4 | 14.9 | 10,500 | 0/6 | 120 |
| 1.9.0 | G1 | hub-100000 | PG-CTE | 11,700 | 0.903 | 98.5 | 106 | 6/6 | 1,400,000 |
| 1.9.0 | G1 | sparse-d4-10000 | K-CF-D | 11,400 | 100 | 0 (none recorded) | 11,400 | 0/6 | 51 |
| 1.9.0 | G1 | sparse-d4-10000 | N4J-CY | 11,400 | 100 | 12.6 | 11,400 | 0/6 | 96 |
| 1.9.0 | G1 | sparse-d4-10000 | PG-CTE | 11,400 | 7.03 | 92.7 | 798 | 6/6 | 272,000 |
| 1.9.0 | G1 | sparse-d4-1000000 | K-CF-D | 7,270 | 100 | 0 (none recorded) | 7,270 | 0/6 | 56 |
| 1.9.0 | G1 | sparse-d4-1000000 | N4J-CY | 7,270 | 100 | 0 (none recorded) | 7,270 | 0/6 | 103 |
| 1.9.0 | G1 | sparse-d4-1000000 | PG-CTE | 7,270 | 1.87 | 97 | 136 | 6/6 | 267,000 |
| 1.9.0 | G1-R | snap-webgoogle | K-CF-D | 5,400 | 100 | 0 (none recorded) | 5,400 | 0/6 | 59 |
| 1.9.0 | G1-R | snap-webgoogle | N4J-CY | 5,400 | 100 | 0 (none recorded) | 5,400 | 0/6 | 321 |
| 1.9.0 | G1-R | snap-webgoogle | PG-CTE | 5,400 | 1.79 | 94.3 | 97 | 6/6 | 1,310,000 |

**Statements of the analyzer.** It gives one statement per kind of graph and pair. A comparison
without a class is enough for "insufficient evidence", even when all the others point one way. None
of the statements prefers a system.

<!-- table statements, generated: do not edit -->
| Block | Graphs | Arm | Reference | Statement | Cells | Classes |
| --- | --- | --- | --- | --- | --- | --- |
| G1 | fragmented | N4J-CY | K-CF-D | insufficient evidence | 140 | EQUIVALENT 16, INCOMPLETE 3, INCONCLUSIVE 7, LARGER 28, SLOWER 42, TAIL_DESCRIPTIVE 31, TAIL_LIMITED 13 |
| G1 | fragmented | PG-BFS | K-CF-D | insufficient evidence | 45 | INCOMPLETE 32, MEMORY_UNVALIDATED 3, TAIL_DESCRIPTIVE 10 |
| G1 | fragmented | PG-CTE | K-CF-D | insufficient evidence | 140 | INCOMPLETE 83, INVALID 3, MEMORY_UNVALIDATED 10, TAIL_DESCRIPTIVE 31, TAIL_LIMITED 13 |
| G1 | hub | N4J-CY | K-CF-D | insufficient evidence | 158 | EQUIVALENT 3, INCOMPLETE 3, INCONCLUSIVE 16, LARGER 28, SLOWER 56, TAIL_DESCRIPTIVE 15, TAIL_LIMITED 37 |
| G1 | hub | PG-BFS | K-CF-D | insufficient evidence | 54 | EQUIVALENT 1, INCONCLUSIVE 2, LARGER 5, MEMORY_UNVALIDATED 3, SIMILAR 1, SLOWER 30, TAIL_LIMITED 12 |
| G1 | hub | PG-CTE | K-CF-D | insufficient evidence | 158 | CLIENT_LIMITED 16, EQUIVALENT 3, INCOMPLETE 3, INCONCLUSIVE 14, LARGER 17, MEMORY_UNVALIDATED 11, SLOWER 37, TAIL_DESCRIPTIVE 5, TAIL_LIMITED 52 |
| G1 | sparse-d4 | N4J-CY | K-CF-D | mixed results | 316 | EQUIVALENT 30, FASTER 1, INCOMPLETE 6, INCONCLUSIVE 24, LARGER 56, SLOWER 157, TAIL_LIMITED 42 |
| G1 | sparse-d4 | PG-BFS | K-CF-D | mixed results | 108 | CLIENT_LIMITED 19, EQUIVALENT 1, FASTER 4, INCONCLUSIVE 3, LARGER 11, MEMORY_UNVALIDATED 6, SIMILAR 1, SLOWER 53, TAIL_LIMITED 10 |
| G1 | sparse-d4 | PG-CTE | K-CF-D | mixed results | 316 | CLIENT_LIMITED 83, EQUIVALENT 9, FASTER 1, INCOMPLETE 19, INCONCLUSIVE 32, LARGER 30, MEMORY_UNVALIDATED 22, SIMILAR 1, SLOWER 72, SMALLER 2, TAIL_LIMITED 45 |
| G1-R | snap-webgoogle | N4J-CY | K-CF-D | insufficient evidence | 158 | EQUIVALENT 18, INCOMPLETE 3, INCONCLUSIVE 5, LARGER 28, SLOWER 86, TAIL_LIMITED 18 |
| G1-R | snap-webgoogle | PG-BFS | K-CF-D | insufficient evidence | 54 | CLIENT_LIMITED 19, LARGER 6, MEMORY_UNVALIDATED 3, SLOWER 16, TAIL_LIMITED 10 |
| G1-R | snap-webgoogle | PG-CTE | K-CF-D | insufficient evidence | 158 | CLIENT_LIMITED 64, INCOMPLETE 17, INCONCLUSIVE 7, LARGER 17, MEMORY_UNVALIDATED 11, SLOWER 23, TAIL_LIMITED 19 |
| V | fragmented | K-CF-D-180 | K-CF-D | insufficient evidence | 140 | EQUIVALENT 44, INCOMPLETE 3, INCONCLUSIVE 8, LARGER 9, SIMILAR 16, SLOWER 16, TAIL_DESCRIPTIVE 31, TAIL_LIMITED 13 |
| V | sparse-d4 | K-CF-D-180 | K-CF-D | insufficient evidence | 158 | EQUIVALENT 58, INCOMPLETE 3, INCONCLUSIVE 15, LARGER 5, SIMILAR 15, SLOWER 44, TAIL_LIMITED 18 |

## 4. Against Knotrel 1.8.0

Both versions ran 8 times on each graph, in alternating order.

<!-- table versions, generated: do not edit -->
| Graph | Cells | 1.9.0 better | Level | Inconclusive | 1.8.0 better | No class |
| --- | --- | --- | --- | --- | --- | --- |
| fragmented-100000 | 140 | 25 | 60 | 8 | 0 | 47 |
| sparse-d4-1000000 | 158 | 49 | 73 | 15 | 0 | 21 |

**What improved.** 1.9.0 answers queries while an update is being synced to disk. Under mixed load the
95th percentile of the queries was 2.6 to 3.1 ms in 1.8.0, and is 0.08 to 0.15 ms in 1.9.0. Memory is
lower in most stages, by up to a quarter. Queries without updates, and the median time of an update,
are level.

Positive changes mean that 1.8.0 is higher. For every measure in this table, lower is better.

<!-- table versions-values, generated: do not edit -->
| Graph | Stage | Measure | Unit | 1.8.0 | 1.9.0 | 1.8.0 against 1.9.0 | Class |
| --- | --- | --- | --- | --- | --- | --- | --- |
| fragmented-100000 | M1 | short query, median | µs | 482 | 59 | +721 % | SLOWER |
| fragmented-100000 | M1 | short query, 95th percentile | µs | 2,680 | 83 | - | TAIL_DESCRIPTIVE |
| fragmented-100000 | M1 | update, median | µs | 3,650 | 3,590 | +1.36 % | EQUIVALENT |
| fragmented-100000 | M1 | CPU per request | CPU s/request | 3.35e-05 | 3.49e-05 | -4.08 % | SIMILAR |
| fragmented-100000 | M1 | steady memory | bytes | 79,300,000 | 69,100,000 | +14.4 % | LARGER |
| fragmented-100000 | M2 | short query, median | µs | 128 | 90 | +42 % | SLOWER |
| fragmented-100000 | M2 | short query, 95th percentile | µs | 2,690 | 119 | - | TAIL_DESCRIPTIVE |
| fragmented-100000 | M2 | update, median | µs | 3,490 | 3,520 | -1.41 % | EQUIVALENT |
| fragmented-100000 | M2 | CPU per request | CPU s/request | 5.96e-05 | 5.69e-05 | +4.81 % | SIMILAR |
| fragmented-100000 | M2 | steady memory | bytes | 83,100,000 | 69,300,000 | +19.4 % | LARGER |
| fragmented-100000 | M3 | short query, median | µs | 662 | 109 | +510 % | SLOWER |
| fragmented-100000 | M3 | short query, 95th percentile | µs | 2,780 | 139 | - | TAIL_DESCRIPTIVE |
| fragmented-100000 | M3 | update, median | µs | 4,170 | 4,190 | -0.282 % | INCONCLUSIVE |
| fragmented-100000 | M3 | CPU per request | CPU s/request | 7.01e-05 | 6.79e-05 | +2.26 % | SIMILAR |
| fragmented-100000 | M3 | steady memory | bytes | 84,600,000 | 69,100,000 | +21.3 % | LARGER |
| fragmented-100000 | MH | short query, median | µs | 1,320 | 34 | +3.79e+03 % | SLOWER |
| fragmented-100000 | MH | short query, 95th percentile | µs | 2,730 | 94 | - | TAIL_DESCRIPTIVE |
| fragmented-100000 | MH | update, median | µs | 5,280 | 5,150 | +2.72 % | INCONCLUSIVE |
| fragmented-100000 | MH | CPU per request | CPU s/request | 3e-05 | 2.6e-05 | +15.4 % | LARGER |
| fragmented-100000 | MH | steady memory | bytes | 94,400,000 | 69,900,000 | +35.9 % | LARGER |
| fragmented-100000 | R1 | short query, median | µs | 31 | 31 | 0 % | EQUIVALENT |
| fragmented-100000 | R1 | short query, 95th percentile | µs | 39 | 38.5 | 0 % | EQUIVALENT |
| fragmented-100000 | R1 | CPU per request | CPU s/request | 2.58e-05 | 2.57e-05 | +0.412 % | SIMILAR |
| fragmented-100000 | R1 | steady memory | bytes | 49,500,000 | 39,000,000 | +26.6 % | LARGER |
| fragmented-100000 | R16 | short query, median | µs | 146 | 146 | -0.00235 % | EQUIVALENT |
| fragmented-100000 | R16 | short query, 95th percentile | µs | 244 | 243 | -0.205 % | EQUIVALENT |
| fragmented-100000 | R16 | CPU per request | CPU s/request | 4.14e-05 | 4.12e-05 | +0.166 % | SIMILAR |
| fragmented-100000 | R16 | steady memory | bytes | 50,200,000 | 39,900,000 | +26 % | LARGER |
| fragmented-100000 | U-B1 | update, median | µs | 3,000 | 3,000 | +0.0333 % | EQUIVALENT |
| fragmented-100000 | U-B1 | CPU per request | CPU s/request | 0.000206 | 0.000205 | +0.562 % | SIMILAR |
| fragmented-100000 | U-B1 | steady memory | bytes | 52,400,000 | 47,000,000 | +11.3 % | INCONCLUSIVE |
| fragmented-100000 | U-B16 | CPU per request | CPU s/request | 0.000331 | 0.000325 | +3.36 % | SIMILAR |
| fragmented-100000 | U-B16 | steady memory | bytes | 59,000,000 | 55,300,000 | +6.95 % | INCONCLUSIVE |
| fragmented-100000 | U-B256 | CPU per request | CPU s/request | 0.000954 | 0.000885 | +6.27 % | INCONCLUSIVE |
| fragmented-100000 | U-B256 | steady memory | bytes | 64,300,000 | 67,200,000 | -3.37 % | SIMILAR |
| fragmented-100000 | U-bridge | update, median | µs | 2,910 | 2,920 | -0.274 % | EQUIVALENT |
| fragmented-100000 | U-bridge | CPU per request | CPU s/request | - | - | - | INCOMPLETE |
| fragmented-100000 | U-bridge | steady memory | bytes | - | - | - | INCOMPLETE |
| sparse-d4-1000000 | M1 | short query, median | µs | 85.5 | 67 | +27.6 % | SLOWER |
| sparse-d4-1000000 | M1 | short query, 95th percentile | µs | 2,630 | 89 | +2.86e+03 % | SLOWER |
| sparse-d4-1000000 | M1 | update, median | µs | 3,350 | 3,310 | +1.02 % | EQUIVALENT |
| sparse-d4-1000000 | M1 | CPU per request | CPU s/request | 3.76e-05 | 3.88e-05 | -3.34 % | SIMILAR |
| sparse-d4-1000000 | M1 | steady memory | bytes | 461,000,000 | 430,000,000 | +7.17 % | INCONCLUSIVE |
| sparse-d4-1000000 | M2 | short query, median | µs | 119 | 97 | +23.2 % | SLOWER |
| sparse-d4-1000000 | M2 | short query, 95th percentile | µs | 2,700 | 128 | +2.08e+03 % | SLOWER |
| sparse-d4-1000000 | M2 | update, median | µs | 3,400 | 3,420 | -0.205 % | EQUIVALENT |
| sparse-d4-1000000 | M2 | CPU per request | CPU s/request | 6.46e-05 | 6.35e-05 | +1.46 % | SIMILAR |
| sparse-d4-1000000 | M2 | steady memory | bytes | 462,000,000 | 431,000,000 | +7.67 % | INCONCLUSIVE |
| sparse-d4-1000000 | M3 | short query, median | µs | 152 | 119 | +27.3 % | SLOWER |
| sparse-d4-1000000 | M3 | short query, 95th percentile | µs | 2,880 | 151 | - | TAIL_LIMITED |
| sparse-d4-1000000 | M3 | update, median | µs | 3,480 | 3,480 | +0.318 % | EQUIVALENT |
| sparse-d4-1000000 | M3 | CPU per request | CPU s/request | 8.12e-05 | 8.08e-05 | +0.645 % | SIMILAR |
| sparse-d4-1000000 | M3 | steady memory | bytes | 463,000,000 | 432,000,000 | +7.74 % | INCONCLUSIVE |
| sparse-d4-1000000 | MH | short query, median | µs | 1,010 | 57 | +1.67e+03 % | SLOWER |
| sparse-d4-1000000 | MH | short query, 95th percentile | µs | 2,720 | 83 | +3.17e+03 % | SLOWER |
| sparse-d4-1000000 | MH | update, median | µs | 4,300 | 4,270 | +1.19 % | EQUIVALENT |
| sparse-d4-1000000 | MH | CPU per request | CPU s/request | 3.29e-05 | 3.57e-05 | -7.93 % | SIMILAR |
| sparse-d4-1000000 | MH | steady memory | bytes | 483,000,000 | 432,000,000 | +11.8 % | LARGER |
| sparse-d4-1000000 | R1 | short query, median | µs | 33 | 33 | 0 % | EQUIVALENT |
| sparse-d4-1000000 | R1 | short query, 95th percentile | µs | 41 | 41 | 0 % | EQUIVALENT |
| sparse-d4-1000000 | R1 | CPU per request | CPU s/request | 2.72e-05 | 2.7e-05 | +0.583 % | SIMILAR |
| sparse-d4-1000000 | R1 | steady memory | bytes | 407,000,000 | 307,000,000 | +32.4 % | LARGER |
| sparse-d4-1000000 | R16 | short query, median | µs | 150 | 149 | +0.335 % | EQUIVALENT |
| sparse-d4-1000000 | R16 | short query, 95th percentile | µs | 249 | 248 | +0.201 % | EQUIVALENT |
| sparse-d4-1000000 | R16 | CPU per request | CPU s/request | 4.29e-05 | 4.28e-05 | +0.278 % | SIMILAR |
| sparse-d4-1000000 | R16 | steady memory | bytes | 407,000,000 | 307,000,000 | +32.3 % | LARGER |
| sparse-d4-1000000 | U-B1 | update, median | µs | 3,020 | 3,090 | -2.24 % | EQUIVALENT |
| sparse-d4-1000000 | U-B1 | CPU per request | CPU s/request | 0.000343 | 0.000358 | -2.97 % | INCONCLUSIVE |
| sparse-d4-1000000 | U-B1 | steady memory | bytes | 423,000,000 | 364,000,000 | +16.4 % | LARGER |
| sparse-d4-1000000 | U-B16 | CPU per request | CPU s/request | 0.000712 | 0.000741 | -3.59 % | INCONCLUSIVE |
| sparse-d4-1000000 | U-B16 | steady memory | bytes | 440,000,000 | 397,000,000 | +10.8 % | INCONCLUSIVE |
| sparse-d4-1000000 | U-B256 | CPU per request | CPU s/request | 0.0018 | 0.00175 | +2.92 % | SIMILAR |
| sparse-d4-1000000 | U-B256 | steady memory | bytes | 459,000,000 | 428,000,000 | +7.58 % | INCONCLUSIVE |
| sparse-d4-1000000 | U-bridge | update, median | µs | 2,930 | 2,910 | +0.377 % | EQUIVALENT |
| sparse-d4-1000000 | U-bridge | CPU per request | CPU s/request | - | - | - | INCOMPLETE |
| sparse-d4-1000000 | U-bridge | steady memory | bytes | - | - | - | INCOMPLETE |

**What is slightly worse.** In these comparisons all eight pairs favour 1.8.0. Every median is within
the 10 % margin (25 % for the 99th percentile), so none is a regression under the plan. The largest is the CPU per
request under high mixed load on the graph of 1,000,000 nodes, 8 % lower in 1.8.0.

<!-- table versions-lower, generated: do not edit -->
| Graph | Stage | Class of query | Metric | 1.8.0 against 1.9.0 | Interval | Class |
| --- | --- | --- | --- | --- | --- | --- |
| fragmented-100000 | M1 | - | stack_cores_mean | -4.08 % | [-4.84 %, -3.67 %] | SIMILAR |
| fragmented-100000 | M1 | - | stack_cpu_s_per_ok | -4.08 % | [-4.86 %, -3.68 %] | SIMILAR |
| fragmented-100000 | U-B16 | batch | latency_p95_us | -0.635 % | [-0.979 %, -0.0489 %] | EQUIVALENT |
| fragmented-100000 | U-B16 | batch | latency_p99_us | -1.45 % | [-3.75 %, -0.927 %] | EQUIVALENT |
| fragmented-100000 | U-B256 | batch | latency_p95_us | -5.34 % | [-9.31 %, -4.24 %] | EQUIVALENT |
| sparse-d4-1000000 | M1 | - | stack_cores_mean | -3.25 % | [-3.88 %, -2.72 %] | SIMILAR |
| sparse-d4-1000000 | M1 | - | stack_cpu_s_per_ok | -3.34 % | [-4.42 %, -2.71 %] | SIMILAR |
| sparse-d4-1000000 | M1 | update | latency_p95_us | -3.15 % | [-4.04 %, -1.89 %] | EQUIVALENT |
| sparse-d4-1000000 | MH | - | stack_cores_mean | -7.91 % | [-8.36 %, -7.54 %] | SIMILAR |
| sparse-d4-1000000 | MH | - | stack_cpu_s_per_ok | -7.93 % | [-9.24 %, -6.5 %] | SIMILAR |
| sparse-d4-1000000 | U-B1 | update | latency_p50_us | -2.24 % | [-3.02 %, -1.69 %] | EQUIVALENT |
| sparse-d4-1000000 | U-B1 | update | latency_p95_us | -4.09 % | [-5.44 %, -1.64 %] | EQUIVALENT |
| sparse-d4-1000000 | U-B16 | - | stack_cores_mean | -3.86 % | [-6.93 %, -0.382 %] | SIMILAR |
| sparse-d4-1000000 | U-B16 | - | stack_cpu_s_per_ok | -3.59 % | [-11.1 %, -0.571 %] | INCONCLUSIVE |
| sparse-d4-1000000 | U-B256 | batch | latency_p50_us | -1.49 % | [-2.72 %, -1.18 %] | EQUIVALENT |

## 5. Loading and restart

Median and range of 3 repetitions, which are too few for an interval. Knotrel is durable and loads
with one `POST /v1/import`. PostgreSQL loads with `COPY`, then builds its indexes. Neo4j's time
includes its offline import and the start of its server.

<!-- table import, generated: do not edit -->
| Graph | System | Ready after, s | First answer, s | Ready again after a restart, s |
| --- | --- | --- | --- | --- |
| fragmented-100000 | K-D | 0.126 (0.121–0.135) | 0.00187 (0.00155–0.00208) | 0.058 (0.058–0.0581) |
| fragmented-100000 | N4J | 14.7 (14.6–15) | 0.3 (0.291–0.302) | 5.31 (5.18–5.4) |
| fragmented-100000 | PG-L | 0.314 (0.308–0.318) | 0.00078 (0.000764–0.000787) | 0.111 (0.102–0.112) |
| hub-100000 | K-D | 0.219 (0.218–0.236) | 0.000161 (0.000156–0.000162) | 0.114 (0.113–0.114) |
| hub-100000 | N4J | 14.7 (14.7–14.8) | 0.299 (0.293–0.302) | 5.27 (5.24–5.32) |
| hub-100000 | PG-L | 0.589 (0.551–0.605) | 0.115 (0.114–0.116) | 0.109 (0.0942–0.109) |
| snap-webgoogle | K-D | 1.9 (1.9–1.92) | 0.00192 (0.000164–0.00194) | 0.786 (0.786–0.786) |
| snap-webgoogle | N4J | 18.3 (18.1–18.4) | 0.323 (0.315–0.331) | 5.25 (5.21–5.48) |
| snap-webgoogle | PG-L | 6.2 (5.96–6.42) | no answer within 2 s | not measured |
| sparse-d4-10000 | K-D | 0.0555 (0.0541–0.0624) | 0.00017 (0.000162–0.00017) | 0.0581 (0.0575–0.0583) |
| sparse-d4-10000 | N4J | 13.7 (13.7–13.9) | 0.297 (0.289–0.302) | 5.27 (5.22–5.27) |
| sparse-d4-10000 | PG-L | 0.111 (0.108–0.115) | 0.00467 (0.00455–0.0047) | 0.171 (0.164–0.177) |
| sparse-d4-1000000 | K-D | 1.09 (1.06–1.1) | 0.0016 (0.000174–0.00191) | 0.5 (0.5–0.501) |
| sparse-d4-1000000 | N4J | 17.3 (17.2–17.3) | 0.317 (0.313–0.318) | 5.22 (5.21–5.24) |
| sparse-d4-1000000 | PG-L | 3.72 (3.21–4.27) | 1.51 (1.49–1.52) | 0.0942 (0.0896–0.105) |

- **PostgreSQL on `snap-webgoogle`.** The load succeeded in all 3 repetitions. The first query, with the
  recursive SQL query, got no answer within the limit of 2 s, so the restart was not measured.
- **First answer.** Knotrel's first answer takes between 0.2 and 2 ms. On `fragmented-100000`
  PostgreSQL's is faster.
- **Restart.** Knotrel's time grows with the size of the graph, PostgreSQL's does not.

## 6. Correctness

<!-- table correctness, generated: do not edit -->
| Block | Dataset | Arm | Wrong: largest single round | Wrong: sum over all rounds and stages | Stale: largest single round | Stale: sum over all rounds and stages | Stage cells checked |
| --- | --- | --- | --- | --- | --- | --- | --- |
| G1 | fragmented-100000 | K-CF-D | 0 | 0 | 0 | 0 | 10 |
| G1 | fragmented-100000 | N4J-CY | 0 | 0 | 0 | 0 | 10 |
| G1 | fragmented-100000 | PG-BFS | 0 | 0 | 0 | 0 | 3 |
| G1 | fragmented-100000 | PG-CTE | 0 | 0 | 0 | 0 | 10 |
| G1 | hub-100000 | K-CF-D | 0 | 0 | 0 | 0 | 10 |
| G1 | hub-100000 | N4J-CY | 0 | 0 | 0 | 0 | 10 |
| G1 | hub-100000 | PG-BFS | 0 | 0 | 0 | 0 | 3 |
| G1 | hub-100000 | PG-CTE | 0 | 0 | 0 | 0 | 10 |
| G1 | sparse-d4-10000 | K-CF-D | 0 | 0 | 0 | 0 | 10 |
| G1 | sparse-d4-10000 | N4J-CY | 0 | 0 | 0 | 0 | 10 |
| G1 | sparse-d4-10000 | PG-BFS | 0 | 0 | 0 | 0 | 3 |
| G1 | sparse-d4-10000 | PG-CTE | 0 | 0 | 0 | 0 | 10 |
| G1 | sparse-d4-1000000 | K-CF-D | 0 | 0 | 0 | 0 | 10 |
| G1 | sparse-d4-1000000 | N4J-CY | 0 | 0 | 0 | 0 | 10 |
| G1 | sparse-d4-1000000 | PG-BFS | 0 | 0 | 0 | 0 | 3 |
| G1 | sparse-d4-1000000 | PG-CTE | 0 | 0 | 0 | 0 | 10 |
| G1-R | snap-webgoogle | K-CF-D | 0 | 0 | 0 | 0 | 10 |
| G1-R | snap-webgoogle | N4J-CY | 0 | 0 | 0 | 0 | 10 |
| G1-R | snap-webgoogle | PG-BFS | 0 | 0 | 0 | 0 | 3 |
| G1-R | snap-webgoogle | PG-CTE | 0 | 0 | 0 | 0 | 10 |
| V | fragmented-100000 | K-CF-D | 0 | 0 | 0 | 0 | 10 |
| V | fragmented-100000 | K-CF-D-180 | 0 | 0 | 0 | 0 | 10 |
| V | sparse-d4-1000000 | K-CF-D | 0 | 0 | 0 | 0 | 10 |
| V | sparse-d4-1000000 | K-CF-D-180 | 0 | 0 | 0 | 0 | 10 |

## 7. Limits

- One Apple M3 Mac with 8 cores and 16 GB. Client and server share it, and there is no network
  between them. Nothing here extends to Linux or to server hardware.
- Knotrel 1.9.0 is the candidate at commit
  [`575fe74`](https://github.com/knotrel/knotrel/commit/575fe74366a539cbe910d84ab6036f23afbc32ae).
- One Knotrel node, the `cluster-forest` engine and durable graphs only. PostgreSQL ran with the
  same files and configuration as in 1.7.0, and so did Neo4j Community.
- The only question measured is whether two nodes are connected. PostgreSQL and Neo4j answer many
  questions that Knotrel cannot.
- There is no correction for the number of comparisons.

## 8. Reproducing these results

Section 7 of the [plan](../PLAN.md) has the commands. [`INPUTS.json`](../INPUTS.json) has the SHA-256
of every dataset, trace, program and script, and [`windows`](../windows) every rate, order and seed.
The raw files of the runs stay on the measurement host. `ANALYSES.json` records the SHA-256 of their
list of checksums. To check that this report follows from the analysis:

```bash
python3 scripts/xcomp_v190_report.py render --check
```
