# External comparison report: Knotrel 1.7.0, Neo4j and PostgreSQL for dynamic connectivity (DRAFT)

**Draft, not published, not approved.** This draft lives on a local branch. Publishing any result
of this campaign needs the maintainer's approval.

**Measurements are closed.** The maintainer closed them on 2026-12-23, after the core windows,
without the optional extended matrix (PLAN 11.1, decision D2). Section 1.3 has the decision.

`REPORT.md` is generated: `scripts/xcomp_report.py` renders it from `REPORT.src.md` and the frozen
analyzer's outputs, which `ANALYSES.json` names by SHA-256. No number in this report was typed by
hand. Every paired cell is in [`CELLS.md`](CELLS.md), generated the same way. The structure
follows [`REPORT_TEMPLATE.md`](../REPORT_TEMPLATE.md); every section of the template is present.

**How to read the results.**
- Sections 3, 4 and 6 are **formal** results: paired cells classified by the frozen analyzer.
- Section 5 is formal and **descriptive**: block I has 3 repetitions, so it gets a median and
  range, with no interval and no class.
- Section 7 and the material marked "descriptive" are never used for a claim. That covers the
  trade-off view, the windows superseded by addendum A4, the smoke runs and the retests.

## 1. Summary

### 1.1 What was compared

- **Knotrel 1.7.0:**
  - K-CF-D: durable, `cluster-forest`;
  - K-BFS-D: durable, BFS, the internal control of block K;
  - K-CF-M: memory only;
  - PGK-F: PostgreSQL feeding a standalone Knotrel.
- **PostgreSQL 18:**
  - PG-CTE: recursive CTE;
  - PG-BFS: a BFS function, in the same observations as PG-CTE;
  - PG-CTE-U: unlogged tables.
- **Neo4j Community 2026.11:**
  - N4J-CY: Cypher;
  - N4J-GDS: Graph Data Science projection.
- **Groups and datasets** (PLAN 11.1):
  - G1: durable, three arms, eight generated datasets;
  - G1-R: the G1 arms on three real-world graphs, analysed apart;
  - K: Knotrel's internal control;
  - G2: non-durable;
  - G3: derived service with freshness;
  - I: import and cold start.
- **Host:** one Apple M3 Mac (section 2). It is not a server, and nothing here extends beyond
  this host (section 9).

### 1.2 Conclusion

<!-- table prefer-sentence, generated: do not edit -->
No statement of the campaign is `prefer <arm>` or `prefer reference`: no "prefer" conclusion comes out of the formal collection.

Statements per topology and group come from the closed set of PLAN 12.3, applied by the frozen
analyzer. Counted over the whole campaign:

<!-- table statement-counts, generated: do not edit -->
| Statement (PLAN 12.3) | Count |
| --- | --- |
| prefer <arm> | 0 |
| prefer reference | 0 |
| mixed results | 18 |
| insufficient evidence | 16 |
| no difference beyond the margins | 0 |
| isolated differences | 0 |

The campaign makes no release decision and no claim of overall superiority (PLAN 12.3). A single
interval excluding zero is not a claim. There is no correction for multiple comparisons, and the
number of comparisons is given in 1.3.

**Where Neo4j or PostgreSQL is better** (section 6): every such cell is listed with its effect.
The evidence collected does not establish the mechanism of any of them, so all are marked
**unexplained**. None is omitted.

### 1.3 Completeness

<!-- table completeness, generated: do not edit -->
| Item | Count |
| --- | --- |
| windows, use: classified | 17 |
| windows, use: descriptive (OVER_MAXIMUM) | 1 |
| windows, use: descriptive (SUPERSEDED, addendum A4) | 4 |
| windows, use: import (descriptive) | 3 |
| windows, status: CONFORMING | 24 |
| windows, status: OVER_MAXIMUM | 1 |
| paired cells, all inputs | 4800 |
| paired cells in SUPERSEDED windows | 372 |
| NOT_EQUIVALENT paired cells | 0 |
| NOT_EQUIVALENT arm observations | 0 |
| observations not used (exclusions) | 26 |

**Every window of the plan's core matrix has a formal result.**
- G1: 8 windows.
- G1-R: 3.
- K, G2 and G3: the four-quartet `-q4` windows of addendum A4.
- I: 3.

**Windows not run, and why.**
- **Superseded by A4.** The S4 windows of K and of G2 sparse-d4 are analysed descriptively as
  SUPERSEDED. The one-quartet G2 hub and G3 windows were never run and were replaced.
- **Spares not needed.** The two spare windows exist only to replace a STOPPED_NONCONFORMING
  window, and none occurred.
- **One window over its maximum.** `f-g1-r-snap-webgoogle` ran 20 s over its 75-minute maximum.
  It is descriptive (OVER_MAXIMUM), as addendum A1 decided.

**Extended matrix (D2): not run, by the maintainer's choice.** D2 was the optional G1 windows on 1M
ring, 1M fragmented, 1M sparse-d16 and three more 10k datasets. The maintainer decided on
2026-12-23, after the core windows. Relayed verbatim:
- Question: "Chiudiamo qui le misure della campagna, senza la parte facoltativa?"
- Reply: "Sì, chiudiamo qui le misure. Potremo misurare di nuovo quando saranno risolti i problemi trovati." ("Yes, we close the measurements here. We can measure again once the problems found
  are fixed.")

<!-- table formal-total, generated: do not edit -->
Formal time used when the measurements closed: **18.90 h of the 30 h cap**.

No further measurement belongs to this campaign. This report covers the core matrix, and the
extended windows are listed in section 9 as not measured. The frozen binaries, configuration,
evidence and pristine copies are kept as they are.

**Formal time** (PLAN 14: host time from each window's start to its last record):

<!-- table formal-time, generated: do not edit -->
| Session | Formal windows | Minutes |
| --- | --- | --- |
| s2-2026-12-20 | 5 | 335.6 |
| s3-2026-12-21 | 5 | 332.0 |
| s4-2026-12-21 | 5 | 131.2 |
| s5a4-2026-12-22 | 5 | 210.3 |
| s6-2026-12-22 | 2 | 77.4 |
| s7-2026-12-23 | 3 | 47.4 |
| **total** | 25 | 1133.8 (18.90 h of the 30 h cap; 11.10 h left) |

**Paired cells per class and session**, as the analyzer emitted them:

<!-- table classes, generated: do not edit -->
| Session | CLIENT_LIMITED | EQUIVALENT | FASTER | INCOMPLETE | INCONCLUSIVE | INSUFFICIENT_SAMPLE | INVALID | LARGER | MEMORY_UNVALIDATED | OVER_MAXIMUM | SIMILAR | SLOWER | SMALLER | SUPERSEDED | TAIL_DESCRIPTIVE | TAIL_LIMITED | Total |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| S2 | 256 | 71 | 40 | 214 | 68 | 30 | 3 | 176 | 56 | 370 | 2 | 237 | 1 | 0 | 0 | 230 | 1754 |
| S3 | 128 | 77 | 58 | 100 | 137 | 0 | 5 | 229 | 70 | 0 | 3 | 431 | 2 | 0 | 67 | 354 | 1661 |
| S4 | 0 | 17 | 35 | 6 | 39 | 0 | 0 | 51 | 13 | 0 | 1 | 65 | 0 | 12 | 72 | 26 | 337 |
| S4 (SUPERSEDED windows) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 372 | 0 | 0 | 372 |
| S5a4 | 16 | 59 | 8 | 9 | 22 | 0 | 0 | 40 | 19 | 0 | 6 | 136 | 22 | 0 | 62 | 62 | 461 |
| S6 | 19 | 47 | 0 | 5 | 18 | 0 | 0 | 11 | 9 | 0 | 6 | 32 | 14 | 0 | 11 | 43 | 215 |

### 1.4 G1-R (real-world graphs)

The real-world graphs are kept apart from the generated datasets (PLAN 11.1, r4):

<!-- table statements-g1r, generated: do not edit -->
| Session | Block | Topology | Arm | Reference | Statement | Cells | Classes | Named cells |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| S2 | G1-R | snap-amazon | N4J-CY | K-CF-D | **insufficient evidence** | 110 | CLIENT_LIMITED 13, EQUIVALENT 19, INCOMPLETE 3, INCONCLUSIVE 2, LARGER 28, SLOWER 26, TAIL_LIMITED 19 | 37 |
| S2 | G1-R | snap-amazon | PG-BFS | K-CF-D | **insufficient evidence** | 33 | EQUIVALENT 1, INCONCLUSIVE 1, LARGER 6, MEMORY_UNVALIDATED 3, SLOWER 10, TAIL_LIMITED 12 | 16 |
| S2 | G1-R | snap-amazon | PG-CTE | K-CF-D | **mixed results** | 110 | CLIENT_LIMITED 13, EQUIVALENT 8, FASTER 1, INCOMPLETE 2, INCONCLUSIVE 10, LARGER 18, MEMORY_UNVALIDATED 11, SLOWER 20, TAIL_LIMITED 27 | 39 |
| S2 | G1-R | snap-roadpa-1m | N4J-CY | K-CF-D | **insufficient evidence** | 155 | CLIENT_LIMITED 38, EQUIVALENT 10, INCOMPLETE 3, INCONCLUSIVE 9, LARGER 28, SLOWER 29, TAIL_LIMITED 38 | 88 |
| S2 | G1-R | snap-roadpa-1m | PG-BFS | K-CF-D | **insufficient evidence** | 51 | INCOMPLETE 7, INCONCLUSIVE 1, LARGER 6, MEMORY_UNVALIDATED 3, SLOWER 13, TAIL_LIMITED 21 | 32 |
| S2 | G1-R | snap-roadpa-1m | PG-CTE | K-CF-D | **insufficient evidence** | 155 | CLIENT_LIMITED 26, EQUIVALENT 3, INCOMPLETE 25, INCONCLUSIVE 12, LARGER 18, MEMORY_UNVALIDATED 11, SLOWER 24, TAIL_LIMITED 36 | 110 |

## 2. Identities and deviations

### 2.1 Identities

<!-- table identities, generated: do not edit -->
| Item | Value |
| --- | --- |
| campaign | ext-connectivity-v1.7.0 |
| freeze status | FROZEN |
| repository commit at freeze | fde131a9dbd4bd613e3baf9513366d0aa0250acb (dirty: False) |
| knotrel core commit | 6dc8887e16e2e4476b27da3cf9ca0864945ed98c (dirty: False) |
| load tool | built from 8ed6d4b519fa24d0981f2235fc47d6574e5eda41, SHA-256 6fa71ea19adcfc8ce729bf21ac441295134cdb04f96f65875df8ed46d5a5b7e3 |
| campaign seed | 1518 |
| host | cpu Apple M3, hardware_model Mac15,12, machine arm64, macos 26.5.2, macos_build 25F84, memory_bytes 17179869184, python 3.12.10 |
| product archive knotrel-1.7.0/knotrel-server-v1.7.0-aarch64-apple-darwin.tar.gz | f9c6bee15161f43d56be0cb3de0e7f3d56b113e62ad79043dbeb40e79a4918dc |
| product archive neo4j-community-2026.11.0/neo4j-community-2026.11.0-unix.tar.gz | ad9ba8daaa74258e7d7d41e0dc82e388e90f802829ee1c7121bff370914188fb |
| product archive neo4j-products/neo4j-graph-data-science-2026.11.0.jar | f3c297b7d2af7aa1c4db35692ebea5f4e12dde627dbe0d9e084c3644b265e98c |
| product archive postgres-app-2.9.7-18/Postgres-2.9.7-18.dmg | e00a4a45e322bb966253bab691c83fac06ec8eacf6833da27c98d4179f5052f6 |
| product archive temurin-21.0.13.1/OpenJDK21U-jdk_aarch64_mac_hotspot_21.0.13.1_2.tar.gz | 48067f2b7c958ed104a9d8a5749be7d25220b0a356b4d2d1bcfaab3e16ad0b14 |
| addendum A1 (2026-12-21) | results/ext-connectivity-v1.7.0/ADDENDUM-A1.md; scripts/analyze_xcomp.py → f0cfb7ce4922… |
| addendum A2 (2026-12-21) | results/ext-connectivity-v1.7.0/ADDENDUM-A2.md; scripts/run_xcomp_window.py → eb1f88eb679b…, scripts/xcomp_freeze_record.py → 16865658091f… |
| addendum A3 (2026-12-21) | results/ext-connectivity-v1.7.0/ADDENDUM-A3.md; scripts/analyze_xcomp.py → 4901c6684007… |
| addendum A4 (2026-12-22) | results/ext-connectivity-v1.7.0/ADDENDUM-A4.md; scripts/analyze_xcomp.py → d6fc87b4fd8c…, scripts/run_xcomp_window.py → 242737f486d6…, scripts/xcomp_freeze_record.py → cf5407bd2031… |
| addendum A5 (2026-12-22) | results/ext-connectivity-v1.7.0/ADDENDUM-A5.md; scripts/xcomp_freeze_record.py → c27aef5e20ac… |
| addendum A5.1 (2026-12-22) | results/ext-connectivity-v1.7.0/ADDENDUM-A5.md; scripts/run_xcomp_window.py → 06ee0154b48c… |
| addendum A6 (2026-12-22) | results/ext-connectivity-v1.7.0/ADDENDUM-A6.md; REPORT_TEMPLATE.md → 67f72a8f1cd3…, scripts/run_xcomp_window.py → 6b418d0fad3e…, scripts/xcomp_freeze_record.py → 795f81648ec4… |
| addendum A7 (2026-12-22) | results/ext-connectivity-v1.7.0/ADDENDUM-A7.md; scripts/run_xcomp_window.py → bb8f55e019b3… |

The full freeze record, with every configuration, dataset, trace and pristine-copy hash, is
[`FREEZE.json`](../FREEZE.json). Its approved changes are in
[`FREEZE-ADDENDA.json`](../FREEZE-ADDENDA.json).

### 2.2 Deviations, each with its approved addendum

- **A1, A3:** the analyzer's handling of stages shorter than one sampling interval; decisions on
  the S2 windows, including the OVER_MAXIMUM window. See [ADDENDUM-A1](../ADDENDUM-A1.md) and
  [ADDENDUM-A3](../ADDENDUM-A3.md).
- **A2:** a time check before each repeat of an INVALID observation
  ([ADDENDUM-A2](../ADDENDUM-A2.md)).
- **A4:** four ABBA quartets per window for K, G2 and G3. The four S4 windows of K and G2
  sparse-d4 are superseded ([ADDENDUM-A4](../ADDENDUM-A4.md)).
- **A5, A5.1:** the missing pristine copies of block I were built and recorded; block I's start
  threshold ([ADDENDUM-A5](../ADDENDUM-A5.md)).
- **A6:** Knotrel's import body limit raised to 400 MiB for PGK-F's block I units on
  sparse-d4-1000000 and hub-1000000 only; a late repeat in block I only if time remains
  ([ADDENDUM-A6](../ADDENDUM-A6.md)).
- **A7:** Knotrel's request time limit set to the product default (30 s) for those same units, and
  the feeder's readiness waits for Knotrel's synchronization barrier
  ([ADDENDUM-A7](../ADDENDUM-A7.md)).

**Disclosure required by addendum A6** (sections 2, 5 and 9):
- Knotrel's default `KNOTREL_MAX_IMPORT_BODY_BYTES` is 64 MiB. The PostgreSQL feeder sends its
  whole graph image in one import, so with the default it cannot bootstrap sparse-d4-1000000
  (142.5 MiB image) or hub-1000000 (264.1 MiB).
- The block I smoke run's PGK-F unit on sparse-d4-1000000 failed with HTTP 413 for this reason.
  The record of that failure is kept.
- PGK-F's block I units on those two datasets ran with the limit raised to 400 MiB (419430400), an
  approved deviation. Every other unit, arm, block and window kept the frozen configuration.
- A user whose graph image exceeds 64 MiB must raise the limit too, to at most 512 MiB. Above
  512 MiB, the feeder cannot bootstrap the graph.

**Disclosure for addendum A7.**
- The campaign sets `KNOTREL_REQUEST_TIMEOUT_MS=2000` for the measured queries. Knotrel applies it
  to every request, including the feeder's single-request import.
- With it, PGK-F's import of hub-1000000 timed out in a non-formal retest, so the two 1M PGK-F
  block I units ran with the product default, 30000 ms.
- The measured first query kept the load tool's 2 s client deadline, the same for every system.
- No other system has a time limit on its import.
- A user who sets a short request limit must allow for the feeder's bootstrap import.

**Retests before the formal block I windows** (non-formal, outside the cap): retest 1 (A6) and
retest 2 (A7, passed). Their session records are with the evidence (section 10).

## 3. Correctness

The oracle and final-state checks of every arm and cell are in the analyses. The largest wrong
and stale counts over rounds and stages are:

<!-- table correctness, generated: do not edit -->
| Block | Dataset | Arm | Wrong answers (largest round) | Stale answers (largest round) | Stage cells checked |
| --- | --- | --- | --- | --- | --- |
| G1 | fragmented-100000 | K-CF-D | 0 | 0 | 10 |
| G1 | fragmented-100000 | N4J-CY | 0 | 0 | 10 |
| G1 | fragmented-100000 | PG-BFS | 0 | 0 | 3 |
| G1 | fragmented-100000 | PG-CTE | 0 | 0 | 10 |
| G1 | hub-100000 | K-CF-D | 0 | 0 | 10 |
| G1 | hub-100000 | N4J-CY | 0 | 0 | 10 |
| G1 | hub-100000 | PG-BFS | 0 | 0 | 3 |
| G1 | hub-100000 | PG-CTE | 0 | 0 | 10 |
| G1 | hub-1000000 | K-CF-D | 0 | 0 | 10 |
| G1 | hub-1000000 | N4J-CY | 0 | 0 | 10 |
| G1 | hub-1000000 | PG-BFS | 0 | 0 | 3 |
| G1 | hub-1000000 | PG-CTE | 0 | 0 | 10 |
| G1 | ring-100000 | K-CF-D | 0 | 0 | 10 |
| G1 | ring-100000 | N4J-CY | 0 | 0 | 10 |
| G1 | ring-100000 | PG-BFS | 0 | 0 | 3 |
| G1 | ring-100000 | PG-CTE | 0 | 0 | 10 |
| G1 | sparse-d16-100000 | K-CF-D | 0 | 0 | 10 |
| G1 | sparse-d16-100000 | N4J-CY | 0 | 0 | 10 |
| G1 | sparse-d16-100000 | PG-BFS | 0 | 0 | 3 |
| G1 | sparse-d16-100000 | PG-CTE | 0 | 0 | 10 |
| G1 | sparse-d4-10000 | K-CF-D | 0 | 0 | 10 |
| G1 | sparse-d4-10000 | N4J-CY | 0 | 0 | 10 |
| G1 | sparse-d4-10000 | PG-BFS | 0 | 0 | 3 |
| G1 | sparse-d4-10000 | PG-CTE | 0 | 0 | 10 |
| G1 | sparse-d4-100000 | K-CF-D | 0 | 0 | 10 |
| G1 | sparse-d4-100000 | N4J-CY | 0 | 0 | 10 |
| G1 | sparse-d4-100000 | PG-BFS | 0 | 0 | 3 |
| G1 | sparse-d4-100000 | PG-CTE | 0 | 0 | 10 |
| G1 | sparse-d4-1000000 | K-CF-D | 0 | 0 | 10 |
| G1 | sparse-d4-1000000 | N4J-CY | 0 | 0 | 10 |
| G1 | sparse-d4-1000000 | PG-BFS | 0 | 0 | 3 |
| G1 | sparse-d4-1000000 | PG-CTE | 0 | 0 | 10 |
| G1-R | snap-amazon | K-CF-D | 0 | 0 | 10 |
| G1-R | snap-amazon | N4J-CY | 0 | 0 | 10 |
| G1-R | snap-amazon | PG-BFS | 0 | 0 | 3 |
| G1-R | snap-amazon | PG-CTE | 0 | 0 | 10 |
| G1-R | snap-roadpa-1m | K-CF-D | 0 | 0 | 10 |
| G1-R | snap-roadpa-1m | N4J-CY | 0 | 0 | 10 |
| G1-R | snap-roadpa-1m | PG-BFS | 0 | 0 | 3 |
| G1-R | snap-roadpa-1m | PG-CTE | 0 | 0 | 10 |
| G1-R | snap-webgoogle | K-CF-D | 0 | 0 | 10 |
| G1-R | snap-webgoogle | N4J-CY | 0 | 0 | 10 |
| G1-R | snap-webgoogle | PG-BFS | 0 | 0 | 3 |
| G1-R | snap-webgoogle | PG-CTE | 0 | 0 | 10 |
| G2 | hub-100000 | K-CF-M | 0 | 0 | 8 |
| G2 | hub-100000 | PG-CTE-U | 0 | 0 | 8 |
| G2 | sparse-d4-100000 | K-CF-M | 0 | 0 | 16 |
| G2 | sparse-d4-100000 | PG-CTE-U | 0 | 0 | 16 |
| G3 | hub-100000 | N4J-GDS | 0 | 156 | 4 |
| G3 | hub-100000 | PGK-F | 0 | 44 | 4 |
| G3 | sparse-d4-100000 | N4J-GDS | 0 | 171 | 4 |
| G3 | sparse-d4-100000 | PGK-F | 0 | 63 | 4 |
| K | hub-100000 | K-BFS-D | 0 | 0 | 14 |
| K | hub-100000 | K-CF-D | 0 | 0 | 14 |
| K | ring-100000 | K-BFS-D | 0 | 0 | 14 |
| K | ring-100000 | K-CF-D | 0 | 0 | 14 |
| K | sparse-d4-100000 | K-BFS-D | 0 | 0 | 14 |
| K | sparse-d4-100000 | K-CF-D | 0 | 0 | 14 |

G3 stale-bound sensitivity (PLAN 12.3, A1): only the 1 s bound decides. The 250 ms bound and the
literal rule are shown for sensitivity.

<!-- table g3-sensitivity, generated: do not edit -->
| Session | Arm | Dataset | Stage | Rule | Wrong | Stale | Would be NOT_EQUIVALENT | Largest marker lag (ms) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| S5a4 | N4J-GDS | hub-100000 | M1 | 1 s (main) | 0 | 1.07e+03 | no | 107 |
| S5a4 | N4J-GDS | hub-100000 | M1 | 250 ms | 0 | 1.07e+03 | no | 107 |
| S5a4 | N4J-GDS | hub-100000 | M1 | literal (largest marker lag) | 92 | 978 | yes | 107 |
| S5a4 | N4J-GDS | hub-100000 | M2 | 1 s (main) | 0 | 70 | no | 99 |
| S5a4 | N4J-GDS | hub-100000 | M2 | 250 ms | 0 | 70 | no | 99 |
| S5a4 | N4J-GDS | hub-100000 | M2 | literal (largest marker lag) | 0 | 70 | no | 99 |
| S5a4 | N4J-GDS | sparse-d4-100000 | M1 | 1 s (main) | 0 | 1.22e+03 | no | 117 |
| S5a4 | N4J-GDS | sparse-d4-100000 | M1 | 250 ms | 0 | 1.22e+03 | no | 117 |
| S5a4 | N4J-GDS | sparse-d4-100000 | M1 | literal (largest marker lag) | 38 | 1.18e+03 | yes | 117 |
| S5a4 | N4J-GDS | sparse-d4-100000 | M2 | 1 s (main) | 0 | 47 | no | 126 |
| S5a4 | N4J-GDS | sparse-d4-100000 | M2 | 250 ms | 0 | 47 | no | 126 |
| S5a4 | N4J-GDS | sparse-d4-100000 | M2 | literal (largest marker lag) | 0 | 47 | no | 126 |
| S5a4 | PGK-F | hub-100000 | M1 | 1 s (main) | 0 | 332 | no | 50.2 |
| S5a4 | PGK-F | hub-100000 | M1 | 250 ms | 0 | 332 | no | 50.2 |
| S5a4 | PGK-F | hub-100000 | M1 | literal (largest marker lag) | 0 | 332 | no | 50.2 |
| S5a4 | PGK-F | hub-100000 | M2 | 1 s (main) | 0 | 29 | no | 57.3 |
| S5a4 | PGK-F | hub-100000 | M2 | 250 ms | 0 | 29 | no | 57.3 |
| S5a4 | PGK-F | hub-100000 | M2 | literal (largest marker lag) | 0 | 29 | no | 57.3 |
| S5a4 | PGK-F | sparse-d4-100000 | M1 | 1 s (main) | 0 | 487 | no | 56.9 |
| S5a4 | PGK-F | sparse-d4-100000 | M1 | 250 ms | 0 | 487 | no | 56.9 |
| S5a4 | PGK-F | sparse-d4-100000 | M1 | literal (largest marker lag) | 0 | 487 | no | 56.9 |
| S5a4 | PGK-F | sparse-d4-100000 | M2 | 1 s (main) | 0 | 23 | no | 71.6 |
| S5a4 | PGK-F | sparse-d4-100000 | M2 | 250 ms | 0 | 23 | no | 71.6 |
| S5a4 | PGK-F | sparse-d4-100000 | M2 | literal (largest marker lag) | 0 | 23 | no | 71.6 |

**Observations not used**, with their reasons. Each INVALID observation was replaced by its
repeat where one ran.

<!-- table exclusions, generated: do not edit -->
| Session | Window | Observation | Arm | Round | Attempt | Status | Reasons | Replaced by attempt |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| S2 | f-g1-hub-1000000 | 02-N4J-CY-r4 | N4J-CY | 4 | 0 | INVALID | external CPU 0.54 cores over 10 s > 0.5 (busiest: duetexpertd 0.90, BiomeAgent 0.01) | 1 |
| S2 | f-g1-hub-1000000 | 00-N4J-CY-r5 | N4J-CY | 5 | 0 | INVALID | external CPU 0.51 cores over 10 s > 0.5 (busiest: amsengagementd 0.43, mds 0.29, ReportMemoryException 0.11) | None |
| S2 | f-g1-hub-1000000 | 00-N4J-CY-r5-a1 | N4J-CY | 5 | 1 | INVALID | external CPU 0.55 cores over 10 s > 0.5 (busiest: triald 0.97, symptomsd 0.01, lsd 0.01) | None |
| S2 | f-g1-r-snap-amazon | 00-K-CF-D-r0 | K-CF-D | 0 | 0 | INVALID | external CPU 0.58 cores over 10 s > 0.5 (busiest: duetexpertd 0.99, audioclocksyncd 0.01) | 1 |
| S2 | f-g1-r-snap-webgoogle | 00-N4J-CY-r2 | N4J-CY | 2 | 0 | INVALID | external CPU 0.52 cores over 10 s > 0.5 (busiest: mobileassetd 0.36, fseventsd 0.03, mds_stores 0.03) | 1 |
| S2 | f-g1-r-snap-webgoogle | 02-PG-CTE-r2 | PG-CTE | 2 | 0 | INVALID | external CPU 0.51 cores over 10 s > 0.5 (busiest: duetexpertd 1.05, BackgroundShortcutRunner 0.26, AppPredictionIntentsHelperService 0.07) | 1 |
| S3 | f-g1-hub-100000 | 00-PG-CTE-r1 | PG-CTE | 1 | 0 | INVALID | external CPU 0.51 cores over 10 s > 0.5 (busiest: mobileassetd 0.89, deleted 0.47, mds 0.33) | 1 |
| S3 | f-g1-ring-100000 | 00-K-CF-D-r1 | K-CF-D | 1 | 0 | INVALID | external CPU 0.55 cores over 10 s > 0.5 (busiest: mobileassetd 1.01, fseventsd 0.01, mds_stores 0.01) | 1 |
| S3 | f-g1-ring-100000 | 00-K-CF-D-r2 | K-CF-D | 2 | 0 | INVALID | external CPU 0.57 cores over 10 s > 0.5 (busiest: mobileassetd 0.88, deleted 0.59, cloudd 0.39) | 1 |
| S3 | f-g1-ring-100000 | 00-PG-CTE-r4 | PG-CTE | 4 | 0 | INVALID | external CPU 0.50 cores over 10 s > 0.5 (busiest: duetexpertd 0.96, BackgroundShortcutRunner 0.10, AppPredictionIntentsHelperService 0.07) | None |
| S3 | f-g1-sparse-d16-100000 | 02-K-CF-D-r2 | K-CF-D | 2 | 0 | INVALID | external CPU 0.62 cores over 10 s > 0.5 (busiest: mobileassetd 0.98, mds 0.40, deleted 0.30) | 1 |
| S3 | f-g1-sparse-d16-100000 | 02-PG-CTE-r0 | PG-CTE | 0 | 0 | INVALID | external CPU 0.53 cores over 10 s > 0.5 (busiest: mobileassetd 0.42, fseventsd 0.02, mds_stores 0.02) | 1 |
| S3 | f-g1-sparse-d4-10000 | 01-K-CF-D-r0 | K-CF-D | 0 | 0 | INVALID | external CPU 0.53 cores over 10 s > 0.5 (busiest: duetexpertd 0.89, AppPredictionIntentsHelperService 0.14, launchd 0.05) | 1 |
| S3 | f-g1-sparse-d4-10000 | 02-N4J-CY-r3 | N4J-CY | 3 | 0 | INVALID | external CPU 0.59 cores over 10 s > 0.5 (busiest: mobileassetd 0.98, mds 0.30, locationd 0.01) | 1 |
| S3 | f-g1-sparse-d4-100000 | 01-N4J-CY-r5 | N4J-CY | 5 | 0 | INVALID | external CPU 0.59 cores over 10 s > 0.5 (busiest: duetexpertd 1.04, AppPredictionIntentsHelperService 0.08, BackgroundShortcutRunner 0.03) | 1 |
| S4 | f-k-hub-100000 | 06-K-BFS-D-r3 | K-BFS-D | 3 | 0 | INVALID | external CPU 0.53 cores over 10 s > 0.5 (busiest: mobileassetd 0.54, deleted 0.02, notifyd 0.01) | 1 |
| S5a4 | f-g2-hub-100000-q4 | 12-K-CF-M-r6 | K-CF-M | 6 | 0 | INVALID | external CPU 0.53 cores over 10 s > 0.5 (busiest: duetexpertd 1.00, mds_stores 0.01) | 1 |
| S5a4 | f-g3-hub-100000-q4 | 06-N4J-GDS-r3 | N4J-GDS | 3 | 0 | INVALID | external CPU 0.52 cores over 10 s > 0.5 (busiest: duetexpertd 0.85, BiomeAgent 0.01, biomesyncd 0.01) | 1 |
| S5a4 | f-g3-hub-100000-q4 | 13-N4J-GDS-r6 | N4J-GDS | 6 | 0 | INVALID | external CPU 0.52 cores over 10 s > 0.5 (busiest: triald 0.91, TrialArchivingService 0.01) | 1 |
| S5a4 | f-g3-hub-100000-q4 | 04-PGK-F-r2 | PGK-F | 2 | 0 | INVALID | external CPU 0.59 cores over 10 s > 0.5 (busiest: mobileassetd 0.96, installcoordinationd 0.07, cloudd 0.06) | 1 |
| S5a4 | f-k-sparse-d4-100000-q4 | 10-K-BFS-D-r5 | K-BFS-D | 5 | 0 | INVALID | external CPU 0.54 cores over 10 s > 0.5 (busiest: mobileassetd 0.36, mds_stores 0.04, fseventsd 0.02) | 1 |
| S5a4 | f-k-sparse-d4-100000-q4 | 03-K-CF-D-r1 | K-CF-D | 1 | 0 | INVALID | external CPU 0.52 cores over 10 s > 0.5 (busiest: triald 0.95, launchd 0.01, TrialArchivingService 0.01) | 1 |
| S5a4 | f-k-sparse-d4-100000-q4 | 06-K-CF-D-r3 | K-CF-D | 3 | 0 | INVALID | external CPU 0.51 cores over 10 s > 0.5 (busiest: duetexpertd 1.07, audioclocksyncd 0.01, corespotlightd 0.01) | 1 |
| S6 | f-g2-sparse-d4-100000-q4 | 03-K-CF-M-r1 | K-CF-M | 1 | 0 | INVALID | external CPU 0.54 cores over 10 s > 0.5 (busiest: duetexpertd 1.03, spotlightknowledged.updater 0.02, airportd 0.02) | 1 |
| S6 | f-k-hub-100000-q4 | 04-K-BFS-D-r2 | K-BFS-D | 2 | 0 | INVALID | external CPU 0.52 cores over 10 s > 0.5 (busiest: WindowServer 0.40, spindump 0.15, corebrightnessd 0.06) | 1 |
| S6 | f-k-hub-100000-q4 | 05-K-CF-D-r2 | K-CF-D | 2 | 0 | INVALID | external CPU 0.52 cores over 10 s > 0.5 (busiest: mobileassetd 0.53, mds 0.03, mds_stores 0.03) | 1 |

**INSUFFICIENT_SAMPLE cells** (R5-4). Their values and correctness are published, with no class
and no part in any statement.

<!-- table insufficient-sample, generated: do not edit -->
| Session | Block | Dataset | Stage | Class | Metric | Arm | Fewest per round | Total |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| S2 | G1-R | snap-amazon | M2 | Q-br | latency_max_us | K-CF-D | 1 | 6 |
| S2 | G1-R | snap-amazon | M2 | Q-br | latency_max_us | N4J-CY | 1 | 6 |
| S2 | G1-R | snap-amazon | M2 | Q-br | latency_max_us | PG-CTE | 1 | 6 |
| S2 | G1-R | snap-amazon | M2 | Q-br | latency_p50_us | K-CF-D | 1 | 6 |
| S2 | G1-R | snap-amazon | M2 | Q-br | latency_p50_us | N4J-CY | 1 | 6 |
| S2 | G1-R | snap-amazon | M2 | Q-br | latency_p50_us | PG-CTE | 1 | 6 |
| S2 | G1-R | snap-amazon | M2 | Q-br | latency_p95_us | K-CF-D | 1 | 6 |
| S2 | G1-R | snap-amazon | M2 | Q-br | latency_p95_us | N4J-CY | 1 | 6 |
| S2 | G1-R | snap-amazon | M2 | Q-br | latency_p95_us | PG-CTE | 1 | 6 |
| S2 | G1-R | snap-amazon | M2 | Q-br | latency_p99_us | K-CF-D | 1 | 6 |
| S2 | G1-R | snap-amazon | M2 | Q-br | latency_p99_us | N4J-CY | 1 | 6 |
| S2 | G1-R | snap-amazon | M2 | Q-br | latency_p99_us | PG-CTE | 1 | 6 |
| S2 | G1-R | snap-amazon | M3 | Q-br | latency_max_us | K-CF-D | 2 | 12 |
| S2 | G1-R | snap-amazon | M3 | Q-br | latency_max_us | N4J-CY | 2 | 12 |
| S2 | G1-R | snap-amazon | M3 | Q-br | latency_max_us | PG-CTE | 2 | 12 |
| S2 | G1-R | snap-amazon | M3 | Q-br | latency_p50_us | K-CF-D | 2 | 12 |
| S2 | G1-R | snap-amazon | M3 | Q-br | latency_p50_us | N4J-CY | 2 | 12 |
| S2 | G1-R | snap-amazon | M3 | Q-br | latency_p50_us | PG-CTE | 2 | 12 |
| S2 | G1-R | snap-amazon | M3 | Q-br | latency_p95_us | K-CF-D | 2 | 12 |
| S2 | G1-R | snap-amazon | M3 | Q-br | latency_p95_us | N4J-CY | 2 | 12 |
| S2 | G1-R | snap-amazon | M3 | Q-br | latency_p95_us | PG-CTE | 2 | 12 |
| S2 | G1-R | snap-amazon | M3 | Q-br | latency_p99_us | K-CF-D | 2 | 12 |
| S2 | G1-R | snap-amazon | M3 | Q-br | latency_p99_us | N4J-CY | 2 | 12 |
| S2 | G1-R | snap-amazon | M3 | Q-br | latency_p99_us | PG-CTE | 2 | 12 |
| S2 | G1-R | snap-amazon | MH | Q-l>s | latency_max_us | K-CF-D | 6 | 36 |
| S2 | G1-R | snap-amazon | MH | Q-l>s | latency_max_us | N4J-CY | 6 | 36 |
| S2 | G1-R | snap-amazon | MH | Q-l>s | latency_p50_us | K-CF-D | 6 | 36 |
| S2 | G1-R | snap-amazon | MH | Q-l>s | latency_p50_us | N4J-CY | 6 | 36 |
| S2 | G1-R | snap-amazon | MH | Q-l>s | latency_p95_us | K-CF-D | 6 | 36 |
| S2 | G1-R | snap-amazon | MH | Q-l>s | latency_p95_us | N4J-CY | 6 | 36 |
| S2 | G1-R | snap-amazon | MH | Q-l>s | latency_p99_us | K-CF-D | 6 | 36 |
| S2 | G1-R | snap-amazon | MH | Q-l>s | latency_p99_us | N4J-CY | 6 | 36 |
| S2 | G1-R | snap-amazon | MH | Q-s>l | latency_max_us | K-CF-D | 2 | 12 |
| S2 | G1-R | snap-amazon | MH | Q-s>l | latency_max_us | N4J-CY | 2 | 12 |
| S2 | G1-R | snap-amazon | MH | Q-s>l | latency_p50_us | K-CF-D | 2 | 12 |
| S2 | G1-R | snap-amazon | MH | Q-s>l | latency_p50_us | N4J-CY | 2 | 12 |
| S2 | G1-R | snap-amazon | MH | Q-s>l | latency_p95_us | K-CF-D | 2 | 12 |
| S2 | G1-R | snap-amazon | MH | Q-s>l | latency_p95_us | N4J-CY | 2 | 12 |
| S2 | G1-R | snap-amazon | MH | Q-s>l | latency_p99_us | K-CF-D | 2 | 12 |
| S2 | G1-R | snap-amazon | MH | Q-s>l | latency_p99_us | N4J-CY | 2 | 12 |
| S2 | G1-R | snap-amazon | U-bridge | Q-br | latency_max_us | K-CF-D | 40 | 240 |
| S2 | G1-R | snap-amazon | U-bridge | Q-br | latency_max_us | N4J-CY | 40 | 240 |
| S2 | G1-R | snap-amazon | U-bridge | Q-br | latency_max_us | PG-CTE | 40 | 240 |
| S2 | G1-R | snap-amazon | U-bridge | Q-br | latency_p50_us | K-CF-D | 40 | 240 |
| S2 | G1-R | snap-amazon | U-bridge | Q-br | latency_p50_us | N4J-CY | 40 | 240 |
| S2 | G1-R | snap-amazon | U-bridge | Q-br | latency_p50_us | PG-CTE | 40 | 240 |
| S2 | G1-R | snap-amazon | U-bridge | Q-br | latency_p95_us | K-CF-D | 40 | 240 |
| S2 | G1-R | snap-amazon | U-bridge | Q-br | latency_p95_us | N4J-CY | 40 | 240 |
| S2 | G1-R | snap-amazon | U-bridge | Q-br | latency_p95_us | PG-CTE | 40 | 240 |
| S2 | G1-R | snap-amazon | U-bridge | Q-br | latency_p99_us | K-CF-D | 40 | 240 |
| S2 | G1-R | snap-amazon | U-bridge | Q-br | latency_p99_us | N4J-CY | 40 | 240 |
| S2 | G1-R | snap-amazon | U-bridge | Q-br | latency_p99_us | PG-CTE | 40 | 240 |

## 4. Results by group (formal)

**Every statement**, with its classes and the number of cells that go against it:

<!-- table statements, generated: do not edit -->
| Session | Block | Topology | Arm | Reference | Statement | Cells | Classes | Named cells |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| S2 | G1 | hub | N4J-CY | K-CF-D | **insufficient evidence** | 158 | INCOMPLETE 137, INVALID 3, TAIL_LIMITED 18 | 158 |
| S2 | G1 | hub | PG-BFS | K-CF-D | **insufficient evidence** | 54 | CLIENT_LIMITED 19, LARGER 6, MEMORY_UNVALIDATED 3, SLOWER 26 | 22 |
| S2 | G1 | hub | PG-CTE | K-CF-D | **mixed results** | 158 | CLIENT_LIMITED 64, FASTER 3, INCOMPLETE 17, INCONCLUSIVE 2, LARGER 18, MEMORY_UNVALIDATED 11, SLOWER 24, TAIL_LIMITED 19 | 45 |
| S2 | G1 | sparse-d4 | N4J-CY | K-CF-D | **mixed results** | 158 | EQUIVALENT 25, FASTER 35, INCOMPLETE 3, INCONCLUSIVE 20, LARGER 28, SLOWER 29, TAIL_LIMITED 18 | 92 |
| S2 | G1 | sparse-d4 | PG-BFS | K-CF-D | **mixed results** | 54 | CLIENT_LIMITED 19, EQUIVALENT 1, FASTER 1, LARGER 6, MEMORY_UNVALIDATED 3, SLOWER 20, TAIL_LIMITED 4 | 27 |
| S2 | G1 | sparse-d4 | PG-CTE | K-CF-D | **mixed results** | 158 | CLIENT_LIMITED 64, EQUIVALENT 4, INCOMPLETE 17, INCONCLUSIVE 11, LARGER 14, MEMORY_UNVALIDATED 11, SIMILAR 2, SLOWER 16, SMALLER 1, TAIL_LIMITED 18 | 31 |
| S2 | G1-R | snap-amazon | N4J-CY | K-CF-D | **insufficient evidence** | 110 | CLIENT_LIMITED 13, EQUIVALENT 19, INCOMPLETE 3, INCONCLUSIVE 2, LARGER 28, SLOWER 26, TAIL_LIMITED 19 | 37 |
| S2 | G1-R | snap-amazon | PG-BFS | K-CF-D | **insufficient evidence** | 33 | EQUIVALENT 1, INCONCLUSIVE 1, LARGER 6, MEMORY_UNVALIDATED 3, SLOWER 10, TAIL_LIMITED 12 | 16 |
| S2 | G1-R | snap-amazon | PG-CTE | K-CF-D | **mixed results** | 110 | CLIENT_LIMITED 13, EQUIVALENT 8, FASTER 1, INCOMPLETE 2, INCONCLUSIVE 10, LARGER 18, MEMORY_UNVALIDATED 11, SLOWER 20, TAIL_LIMITED 27 | 39 |
| S2 | G1-R | snap-roadpa-1m | N4J-CY | K-CF-D | **insufficient evidence** | 155 | CLIENT_LIMITED 38, EQUIVALENT 10, INCOMPLETE 3, INCONCLUSIVE 9, LARGER 28, SLOWER 29, TAIL_LIMITED 38 | 88 |
| S2 | G1-R | snap-roadpa-1m | PG-BFS | K-CF-D | **insufficient evidence** | 51 | INCOMPLETE 7, INCONCLUSIVE 1, LARGER 6, MEMORY_UNVALIDATED 3, SLOWER 13, TAIL_LIMITED 21 | 32 |
| S2 | G1-R | snap-roadpa-1m | PG-CTE | K-CF-D | **insufficient evidence** | 155 | CLIENT_LIMITED 26, EQUIVALENT 3, INCOMPLETE 25, INCONCLUSIVE 12, LARGER 18, MEMORY_UNVALIDATED 11, SLOWER 24, TAIL_LIMITED 36 | 110 |
| S3 | G1 | hub | N4J-CY | K-CF-D | **mixed results** | 158 | EQUIVALENT 7, FASTER 7, INCOMPLETE 3, INCONCLUSIVE 12, LARGER 28, SLOWER 49, TAIL_DESCRIPTIVE 15, TAIL_LIMITED 37 | 84 |
| S3 | G1 | hub | PG-BFS | K-CF-D | **insufficient evidence** | 54 | EQUIVALENT 1, INCONCLUSIVE 2, LARGER 5, MEMORY_UNVALIDATED 3, SIMILAR 1, SLOWER 30, TAIL_LIMITED 12 | 17 |
| S3 | G1 | hub | PG-CTE | K-CF-D | **insufficient evidence** | 158 | CLIENT_LIMITED 16, EQUIVALENT 4, INCOMPLETE 3, INCONCLUSIVE 15, LARGER 18, MEMORY_UNVALIDATED 11, SLOWER 34, TAIL_DESCRIPTIVE 5, TAIL_LIMITED 52 | 102 |
| S3 | G1 | ring | N4J-CY | K-CF-D | **mixed results** | 134 | CLIENT_LIMITED 32, EQUIVALENT 2, FASTER 2, INCOMPLETE 3, INCONCLUSIVE 18, LARGER 28, SLOWER 23, TAIL_DESCRIPTIVE 2, TAIL_LIMITED 24 | 53 |
| S3 | G1 | ring | PG-BFS | K-CF-D | **insufficient evidence** | 39 | CLIENT_LIMITED 16, INCOMPLETE 11, INVALID 3, MEMORY_UNVALIDATED 3, TAIL_LIMITED 6 | 39 |
| S3 | G1 | ring | PG-CTE | K-CF-D | **insufficient evidence** | 134 | CLIENT_LIMITED 16, INCOMPLETE 65, INVALID 2, MEMORY_UNVALIDATED 11, TAIL_DESCRIPTIVE 3, TAIL_LIMITED 37 | 134 |
| S3 | G1 | sparse-d16 | N4J-CY | K-CF-D | **mixed results** | 110 | EQUIVALENT 3, FASTER 3, INCOMPLETE 3, INCONCLUSIVE 24, LARGER 28, SLOWER 21, TAIL_DESCRIPTIVE 14, TAIL_LIMITED 14 | 52 |
| S3 | G1 | sparse-d16 | PG-BFS | K-CF-D | **insufficient evidence** | 33 | EQUIVALENT 1, INCONCLUSIVE 1, LARGER 6, MEMORY_UNVALIDATED 3, SLOWER 16, TAIL_DESCRIPTIVE 2, TAIL_LIMITED 4 | 10 |
| S3 | G1 | sparse-d16 | PG-CTE | K-CF-D | **insufficient evidence** | 110 | CLIENT_LIMITED 10, EQUIVALENT 3, INCOMPLETE 2, INCONCLUSIVE 20, LARGER 17, MEMORY_UNVALIDATED 11, SLOWER 22, TAIL_DESCRIPTIVE 8, TAIL_LIMITED 17 | 68 |
| S3 | G1 | sparse-d4 | N4J-CY | K-CF-D | **mixed results** | 313 | EQUIVALENT 26, FASTER 36, INCOMPLETE 6, INCONCLUSIVE 25, LARGER 56, SLOWER 90, TAIL_DESCRIPTIVE 15, TAIL_LIMITED 59 | 182 |
| S3 | G1 | sparse-d4 | PG-BFS | K-CF-D | **mixed results** | 105 | EQUIVALENT 3, FASTER 4, INCONCLUSIVE 5, LARGER 11, MEMORY_UNVALIDATED 6, SIMILAR 1, SLOWER 59, TAIL_LIMITED 16 | 74 |
| S3 | G1 | sparse-d4 | PG-CTE | K-CF-D | **mixed results** | 313 | CLIENT_LIMITED 38, EQUIVALENT 27, FASTER 6, INCOMPLETE 4, INCONCLUSIVE 15, LARGER 32, MEMORY_UNVALIDATED 22, SIMILAR 1, SLOWER 87, SMALLER 2, TAIL_DESCRIPTIVE 3, TAIL_LIMITED 76 | 127 |
| S4 | G1 | fragmented | N4J-CY | K-CF-D | **mixed results** | 140 | EQUIVALENT 11, FASTER 15, INCOMPLETE 3, INCONCLUSIVE 13, LARGER 28, SLOWER 26, TAIL_DESCRIPTIVE 31, TAIL_LIMITED 13 | 69 |
| S4 | G1 | fragmented | PG-BFS | K-CF-D | **mixed results** | 45 | EQUIVALENT 1, FASTER 5, INCONCLUSIVE 2, LARGER 5, MEMORY_UNVALIDATED 3, SIMILAR 1, SLOWER 18, TAIL_DESCRIPTIVE 10 | 28 |
| S4 | G1 | fragmented | PG-CTE | K-CF-D | **mixed results** | 140 | EQUIVALENT 5, FASTER 15, INCOMPLETE 3, INCONCLUSIVE 24, LARGER 18, MEMORY_UNVALIDATED 10, SLOWER 21, TAIL_DESCRIPTIVE 31, TAIL_LIMITED 13 | 54 |
| S5a4 | G2 | hub | PG-CTE-U | K-CF-M | **mixed results** | 126 | CLIENT_LIMITED 16, EQUIVALENT 7, INCOMPLETE 3, LARGER 11, MEMORY_UNVALIDATED 9, SLOWER 35, SMALLER 3, TAIL_DESCRIPTIVE 5, TAIL_LIMITED 37 | 49 |
| S5a4 | G3 | hub | N4J-GDS | PGK-F | **insufficient evidence** | 83 | EQUIVALENT 3, INCONCLUSIVE 3, LARGER 8, MEMORY_UNVALIDATED 5, SLOWER 38, TAIL_DESCRIPTIVE 21, TAIL_LIMITED 5 | 34 |
| S5a4 | G3 | sparse-d4 | N4J-GDS | PGK-F | **insufficient evidence** | 83 | EQUIVALENT 4, LARGER 8, MEMORY_UNVALIDATED 5, SLOWER 40, TAIL_DESCRIPTIVE 21, TAIL_LIMITED 5 | 31 |
| S5a4 | K | ring | K-BFS-D | K-CF-D | **mixed results** | 77 | EQUIVALENT 7, FASTER 8, INCOMPLETE 3, INCONCLUSIVE 6, LARGER 13, SLOWER 20, SMALLER 6, TAIL_DESCRIPTIVE 7, TAIL_LIMITED 7 | 47 |
| S5a4 | K | sparse-d4 | K-BFS-D | K-CF-D | **mixed results** | 92 | EQUIVALENT 38, INCOMPLETE 3, INCONCLUSIVE 13, SIMILAR 6, SLOWER 3, SMALLER 13, TAIL_DESCRIPTIVE 8, TAIL_LIMITED 8 | 16 |
| S6 | G2 | sparse-d4 | PG-CTE-U | K-CF-M | **mixed results** | 123 | CLIENT_LIMITED 19, EQUIVALENT 7, INCOMPLETE 2, INCONCLUSIVE 2, LARGER 11, MEMORY_UNVALIDATED 9, SLOWER 32, SMALLER 3, TAIL_DESCRIPTIVE 3, TAIL_LIMITED 35 | 46 |
| S6 | K | hub | K-BFS-D | K-CF-D | **insufficient evidence** | 92 | EQUIVALENT 40, INCOMPLETE 3, INCONCLUSIVE 16, SIMILAR 6, SMALLER 11, TAIL_DESCRIPTIVE 8, TAIL_LIMITED 8 | 35 |

**Paired cells per block, arm pair and class.** SUPERSEDED windows are left out here, and are
counted in 1.3.

<!-- table group-classes, generated: do not edit -->
| Block | Arm | Reference | Classes | Cells |
| --- | --- | --- | --- | --- |
| G1 | N4J-CY | K-CF-D | CLIENT_LIMITED 32, EQUIVALENT 74, FASTER 98, INCOMPLETE 158, INCONCLUSIVE 112, INVALID 3, LARGER 196, SLOWER 238, TAIL_DESCRIPTIVE 77, TAIL_LIMITED 183 | 1171 |
| G1 | PG-BFS | K-CF-D | CLIENT_LIMITED 54, EQUIVALENT 7, FASTER 10, INCOMPLETE 11, INCONCLUSIVE 10, INVALID 3, LARGER 39, MEMORY_UNVALIDATED 24, SIMILAR 3, SLOWER 169, TAIL_DESCRIPTIVE 12, TAIL_LIMITED 42 | 384 |
| G1 | PG-CTE | K-CF-D | CLIENT_LIMITED 208, EQUIVALENT 43, FASTER 24, INCOMPLETE 111, INCONCLUSIVE 87, INVALID 2, LARGER 117, MEMORY_UNVALIDATED 87, SIMILAR 3, SLOWER 204, SMALLER 3, TAIL_DESCRIPTIVE 50, TAIL_LIMITED 232 | 1171 |
| G1-R | N4J-CY | K-CF-D | CLIENT_LIMITED 51, EQUIVALENT 29, INCOMPLETE 6, INCONCLUSIVE 11, INSUFFICIENT_SAMPLE 15, LARGER 56, OVER_MAXIMUM 158, SLOWER 55, TAIL_LIMITED 57 | 438 |
| G1-R | PG-BFS | K-CF-D | EQUIVALENT 1, INCOMPLETE 7, INCONCLUSIVE 2, LARGER 12, MEMORY_UNVALIDATED 6, OVER_MAXIMUM 54, SLOWER 23, TAIL_LIMITED 33 | 138 |
| G1-R | PG-CTE | K-CF-D | CLIENT_LIMITED 39, EQUIVALENT 11, FASTER 1, INCOMPLETE 27, INCONCLUSIVE 22, INSUFFICIENT_SAMPLE 15, LARGER 36, MEMORY_UNVALIDATED 22, OVER_MAXIMUM 158, SLOWER 44, TAIL_LIMITED 63 | 438 |
| G2 | PG-CTE-U | K-CF-M | CLIENT_LIMITED 35, EQUIVALENT 14, INCOMPLETE 5, INCONCLUSIVE 2, LARGER 22, MEMORY_UNVALIDATED 18, SLOWER 67, SMALLER 6, SUPERSEDED 3, TAIL_DESCRIPTIVE 8, TAIL_LIMITED 72 | 252 |
| G3 | N4J-GDS | PGK-F | EQUIVALENT 7, INCONCLUSIVE 3, LARGER 16, MEMORY_UNVALIDATED 10, SLOWER 78, TAIL_DESCRIPTIVE 42, TAIL_LIMITED 10 | 166 |
| K | K-BFS-D | K-CF-D | EQUIVALENT 85, FASTER 8, INCOMPLETE 9, INCONCLUSIVE 35, LARGER 13, SIMILAR 12, SLOWER 23, SMALLER 30, SUPERSEDED 9, TAIL_DESCRIPTIVE 23, TAIL_LIMITED 23 | 270 |

Every paired cell, with both arms' medians and intervals, the paired change and its interval, the
rounds and coverage, the class and its flags, is listed in [`CELLS.md`](CELLS.md). That includes
every cell where Knotrel loses.

**Classes that carry no evidence** (PLAN 12.3):
- CLIENT_LIMITED;
- MEMORY_UNVALIDATED and BUDGET_UNRESOLVED. S1's validation of the PostgreSQL memory method
  failed, so PostgreSQL memory compliance with the 6 GB budget stays **unresolved**;
- TAIL_LIMITED and TAIL_DESCRIPTIVE;
- INSUFFICIENT_SAMPLE.

No statement rests on them.

## 5. Import, cold start and resources

### 5.1 Import and cold start (block I, formal, descriptive)

These are the median and range of 3 independent repetitions, in seconds. There is **no interval**,
because three runs cannot support one (PLAN 12.3). All 168 units passed their checks: a correct
first answer, and the expected edges after restart.

**What each time covers.** Read this table before comparing two systems' times:

<!-- table import-scope, generated: do not edit -->
| System | Starting state | load_s covers | index_s covers | ready_s covers | restart_to_ready_s covers |
| --- | --- | --- | --- | --- | --- |
| K-D | Knotrel started, empty, durable (untimed) | HTTP /v1/batch requests of 1,024 operations, durable writes | none | = load | recovery from the durable data |
| K-M | Knotrel started, empty, memory only (untimed) | HTTP /v1/batch requests of 1,024 operations, memory only | none | = load | process start only; the graph is not kept (0 edges after restart, by design), so this time is not comparable |
| N4J | empty Neo4j home (untimed) | offline neo4j-admin import from CSV | constraint creation | import + server start + first client round trip + constraint | JVM and server start on the imported store |
| N4J-GDS | Neo4j store ALREADY IMPORTED (pristine copy) and server started (untimed) | only the GDS projection, from the load tool's start to its first stage | none | = load | Neo4j restart + the projection again |
| PG-L | new cluster, server started, empty database (untimed) | schema, then COPY of nodes and edges from CSV (logged tables) | constraints, then VACUUM (ANALYZE) | load + index + creating the P2 function | server start on the loaded data directory |
| PG-U | new cluster, server started, empty database (untimed) | schema, then COPY of nodes and edges from CSV (unlogged tables) | constraints, then VACUUM (ANALYZE) | load + index + creating the P2 function | server start on the loaded data directory |
| PGK-F | PostgreSQL ALREADY LOADED (pristine copy) and started, Knotrel started empty (untimed) | only the feeder: replication slot, snapshot read, serialization, one POST /v1/feeder/import, barrier, until Knotrel reports sync_status ready | none | = load | PostgreSQL start + Knotrel start + a full feeder bootstrap again |

<!-- table import, generated: do not edit -->
| System | Dataset | Repetitions | load_s | index_s | ready_s | first_query_s | restart_to_ready_s |
| --- | --- | --- | --- | --- | --- | --- | --- |
| K-D | fragmented-100000 | 3 | 1.32 (1.31–1.34) | - | 1.32 (1.31–1.34) | 0.000137 (0.000135–0.000144) | 0.063 (0.0629–0.063) |
| K-D | hub-100000 | 3 | 2.77 (2.75–2.8) | - | 2.77 (2.75–2.8) | 0.000138 (0.000135–0.000147) | 0.184 (0.183–0.184) |
| K-D | hub-1000000 | 3 | 28.3 (27.9–28.4) | - | 28.3 (27.9–28.4) | 0.000141 (0.00014–0.000143) | 3.12 (3.11–3.12) |
| K-D | ring-100000 | 3 | 1.05 (1.03–1.05) | - | 1.05 (1.03–1.05) | 0.000139 (0.000139–0.000147) | 0.0628 (0.0628–0.0629) |
| K-D | sparse-d16-100000 | 3 | 4.83 (4.76–5.06) | - | 4.83 (4.76–5.06) | 0.000138 (0.000134–0.000141) | 0.278 (0.276–0.302) |
| K-D | sparse-d4-10000 | 3 | 0.144 (0.144–0.152) | - | 0.144 (0.144–0.152) | 0.000147 (0.000142–0.000526) | 0.0572 (0.0524–0.0575) |
| K-D | sparse-d4-100000 | 3 | 1.52 (1.5–1.6) | - | 1.52 (1.5–1.6) | 0.000146 (0.00014–0.000167) | 0.113 (0.109–0.113) |
| K-D | sparse-d4-1000000 | 3 | 17.2 (17.2–17.2) | - | 17.2 (17.2–17.2) | 0.000143 (0.00014–0.000145) | 1.6 (1.59–1.61) |
| K-M | fragmented-100000 | 3 | 0.253 (0.252–0.265) | - | 0.253 (0.252–0.265) | 0.00015 (0.000131–0.000155) | 0.0629 (0.0628–0.0629) |
| K-M | hub-100000 | 3 | 0.53 (0.528–0.55) | - | 0.53 (0.528–0.55) | 0.000136 (0.000126–0.000137) | 0.0628 (0.0627–0.0629) |
| K-M | hub-1000000 | 3 | 6.63 (6.61–6.68) | - | 6.63 (6.61–6.68) | 0.000138 (0.000136–0.000145) | 0.0635 (0.0622–0.0637) |
| K-M | ring-100000 | 3 | 0.209 (0.206–0.209) | - | 0.209 (0.206–0.209) | 0.000133 (0.000132–0.00014) | 0.0627 (0.0627–0.0628) |
| K-M | sparse-d16-100000 | 3 | 1.01 (1.01–1.01) | - | 1.01 (1.01–1.01) | 0.000133 (0.000109–0.000138) | 0.0578 (0.0549–0.058) |
| K-M | sparse-d4-10000 | 3 | 0.0439 (0.0417–0.0463) | - | 0.0439 (0.0417–0.0463) | 0.000142 (0.000137–0.000148) | 0.0572 (0.0572–0.0574) |
| K-M | sparse-d4-100000 | 3 | 0.324 (0.322–0.327) | - | 0.324 (0.322–0.327) | 0.000145 (0.00014–0.000151) | 0.0577 (0.0573–0.0579) |
| K-M | sparse-d4-1000000 | 3 | 3.98 (3.97–4.01) | - | 3.98 (3.97–4.01) | 0.00014 (0.000134–0.000142) | 0.0637 (0.0634–0.0637) |
| N4J | fragmented-100000 | 3 | 3.93 (3.91–4.01) | 2.69 (2.65–2.69) | 13.6 (13.6–13.8) | 0.279 (0.261–0.279) | 4.8 (4.77–4.8) |
| N4J | hub-100000 | 3 | 4.23 (4.17–4.24) | 2.65 (2.62–2.69) | 13.9 (13.8–13.9) | 0.264 (0.261–0.279) | 4.78 (4.76–4.79) |
| N4J | hub-1000000 | 3 | 6.81 (6.78–6.85) | 3.05 (3.04–3.07) | 17.1 (17–17.2) | 0.276 (0.269–0.282) | 4.81 (4.78–4.86) |
| N4J | ring-100000 | 3 | 3.97 (3.9–4.02) | 2.68 (2.64–2.69) | 13.6 (13.6–13.7) | 0.347 (0.333–0.35) | 4.79 (4.79–4.8) |
| N4J | sparse-d16-100000 | 3 | 4.47 (4.36–4.51) | 2.66 (2.6–2.67) | 14.1 (14–14.2) | 0.289 (0.286–0.293) | 4.79 (4.75–5.09) |
| N4J | sparse-d4-10000 | 3 | 3.37 (3.35–3.52) | 2.53 (2.52–2.55) | 12.9 (12.8–13.1) | 0.279 (0.268–0.286) | 4.8 (4.76–4.97) |
| N4J | sparse-d4-100000 | 3 | 3.91 (3.9–3.91) | 2.64 (2.63–2.67) | 13.6 (13.5–13.6) | 0.281 (0.263–0.283) | 4.76 (4.72–4.77) |
| N4J | sparse-d4-1000000 | 3 | 5.77 (5.64–5.81) | 3.07 (3.04–3.2) | 16.1 (16–16.1) | 0.287 (0.285–0.3) | 4.78 (4.76–5.02) |
| N4J-GDS | fragmented-100000 | 3 | 0.925 (0.892–0.927) | - | 0.925 (0.892–0.927) | 0.00293 (0.00254–0.0039) | 6.85 (6.79–6.95) |
| N4J-GDS | hub-100000 | 3 | 0.959 (0.947–0.984) | - | 0.959 (0.947–0.984) | 0.00331 (0.00256–0.00433) | 6.87 (6.84–6.92) |
| N4J-GDS | hub-1000000 | 3 | 1.89 (1.88–1.9) | - | 1.89 (1.88–1.9) | 0.00405 (0.00301–0.00412) | 7.64 (7.58–7.64) |
| N4J-GDS | ring-100000 | 3 | 0.919 (0.873–0.945) | - | 0.919 (0.873–0.945) | 0.00381 (0.00292–0.00472) | 6.77 (6.74–6.87) |
| N4J-GDS | sparse-d16-100000 | 3 | 0.978 (0.958–0.996) | - | 0.978 (0.958–0.996) | 0.0031 (0.00243–0.00332) | 6.83 (6.82–7.03) |
| N4J-GDS | sparse-d4-10000 | 3 | 0.756 (0.658–0.762) | - | 0.756 (0.658–0.762) | 0.00354 (0.00217–0.00455) | 6.56 (6.55–6.56) |
| N4J-GDS | sparse-d4-100000 | 3 | 0.955 (0.842–0.995) | - | 0.955 (0.842–0.995) | 0.0036 (0.00244–0.0047) | 6.78 (6.73–6.96) |
| N4J-GDS | sparse-d4-1000000 | 3 | 1.4 (1.39–1.89) | - | 1.4 (1.39–1.89) | 0.00335 (0.00294–0.0048) | 7.19 (7.18–7.56) |
| PG-L | fragmented-100000 | 3 | 0.139 (0.137–0.142) | 0.151 (0.149–0.152) | 0.3 (0.297–0.301) | 0.000708 (0.000704–0.000785) | 0.105 (0.0963–0.106) |
| PG-L | hub-100000 | 3 | 0.221 (0.215–0.222) | 0.307 (0.305–0.31) | 0.536 (0.535–0.539) | 0.113 (0.11–0.12) | 0.11 (0.101–0.11) |
| PG-L | hub-1000000 | 3 | 1.76 (1.74–1.84) | 3.48 (3.47–3.81) | 5.24 (5.23–5.66) | 0.548 (0.538–0.604) | 0.106 (0.102–0.109) |
| PG-L | ring-100000 | 3 | 0.0855 (0.0844–0.0913) | 0.146 (0.143–0.212) | 0.242 (0.237–0.312) | 0.114 (0.114–0.115) | 0.105 (0.103–0.106) |
| PG-L | sparse-d16-100000 | 3 | 0.385 (0.373–0.397) | 0.534 (0.525–0.554) | 0.933 (0.918–0.95) | 0.0773 (0.077–0.0799) | 0.104 (0.0996–0.109) |
| PG-L | sparse-d4-10000 | 3 | 0.0472 (0.0449–0.053) | 0.0571 (0.055–0.0579) | 0.115 (0.113–0.117) | 0.0045 (0.00448–0.00457) | 0.163 (0.151–0.169) |
| PG-L | sparse-d4-100000 | 3 | 0.163 (0.158–0.167) | 0.168 (0.149–0.171) | 0.34 (0.327–0.34) | 0.0523 (0.0523–0.0532) | 0.1 (0.0997–0.102) |
| PG-L | sparse-d4-1000000 | 3 | 1.06 (0.99–1.07) | 1.84 (1.74–1.85) | 2.91 (2.75–2.93) | 1.48 (1.46–1.5) | 0.107 (0.0941–0.109) |
| PG-U | fragmented-100000 | 3 | 0.0769 (0.0748–0.0776) | 0.112 (0.111–0.113) | 0.196 (0.194–0.197) | 0.000705 (0.000676–0.000732) | 0.175 (0.17–0.18) |
| PG-U | hub-100000 | 3 | 0.14 (0.138–0.141) | 0.218 (0.217–0.227) | 0.366 (0.362–0.374) | 0.11 (0.11–0.113) | 0.175 (0.173–0.178) |
| PG-U | hub-1000000 | 3 | 1.2 (1.2–1.22) | 2.38 (2.34–2.4) | 3.59 (3.56–3.61) | 0.553 (0.545–0.558) | 0.178 (0.172–0.181) |
| PG-U | ring-100000 | 3 | 0.0653 (0.0651–0.0669) | 0.0876 (0.0875–0.088) | 0.16 (0.16–0.161) | 0.118 (0.114–0.118) | 0.177 (0.174–0.179) |
| PG-U | sparse-d16-100000 | 3 | 0.245 (0.243–0.248) | 0.375 (0.373–0.509) | 0.625 (0.625–0.764) | 0.0775 (0.0773–0.0847) | 0.164 (0.162–0.17) |
| PG-U | sparse-d4-10000 | 3 | 0.0312 (0.0294–0.0336) | 0.0301 (0.0298–0.033) | 0.0676 (0.0661–0.0736) | 0.00453 (0.00451–0.00454) | 0.154 (0.147–0.161) |
| PG-U | sparse-d4-100000 | 3 | 0.0872 (0.0866–0.0912) | 0.141 (0.135–0.145) | 0.235 (0.233–0.239) | 0.0534 (0.0504–0.0537) | 0.163 (0.159–0.163) |
| PG-U | sparse-d4-1000000 | 3 | 0.711 (0.694–0.824) | 1.26 (1.23–1.33) | 1.96 (1.95–2.16) | 1.47 (1.44–1.48) | 0.175 (0.172–0.176) |
| PGK-F | fragmented-100000 | 3 | 0.301 (0.299–0.301) | - | 0.301 (0.299–0.301) | 0.000118 (0.000112–0.000126) | 0.484 (0.467–0.484) |
| PGK-F | hub-100000 | 3 | 0.536 (0.526–0.537) | - | 0.536 (0.526–0.537) | 0.000118 (0.000104–0.000129) | 0.73 (0.723–0.731) |
| PGK-F | hub-1000000 | 3 | 5.93 (5.84–6.24) | - | 5.93 (5.84–6.24) | 0.000113 (0.000112–0.00129) | 6.13 (6.12–6.21) |
| PGK-F | ring-100000 | 3 | 0.238 (0.236–0.239) | - | 0.238 (0.236–0.239) | 0.000111 (0.000102–0.000118) | 0.421 (0.414–0.424) |
| PGK-F | sparse-d16-100000 | 3 | 0.927 (0.927–0.937) | - | 0.927 (0.927–0.937) | 0.000117 (0.000115–0.000121) | 1.14 (1.13–1.14) |
| PGK-F | sparse-d4-10000 | 3 | 0.336 (0.328–0.336) | - | 0.336 (0.328–0.336) | 0.000112 (0.000111–0.000113) | 0.494 (0.491–0.505) |
| PGK-F | sparse-d4-100000 | 3 | 0.332 (0.331–0.333) | - | 0.332 (0.331–0.333) | 0.000119 (0.000113–0.000123) | 0.678 (0.677–0.68) |
| PGK-F | sparse-d4-1000000 | 3 | 3.43 (3.39–3.49) | - | 3.43 (3.39–3.49) | 0.000124 (0.000122–0.000124) | 3.71 (3.68–3.77) |

**Comparing these times.**
- **PGK-F and N4J-GDS time a derived step on top of an existing store.** Their `load_s` is not the
  cost of going from CSV to a queryable system.
  - PGK-F's full cost is PostgreSQL's own load (as PG-L's) plus the feeder's import.
  - N4J-GDS's is Neo4j's import (as N4J's) plus the projection.
  - The analyzer never adds the two, and neither does this report.
- **K-M's restart is not comparable.** It keeps nothing across a restart, by design.
- **PGK-F's restart includes a full feeder bootstrap**, because the standalone Knotrel keeps
  nothing.

### 5.2 Resources

CPU per successful operation, and the stack's steady and peak memory per arm, are cells of section
4 ([`CELLS.md`](CELLS.md)). They use these metrics:
- `stack_cpu_s_per_ok` and `stack_cores_mean`;
- `stack_total_steady_bytes` and `stack_total_peak_bytes`;
- descriptive `stack_rss_*`, the upper bounds `stack_total_upper_*`, `jvm_heap_used_peak_bytes`
  and `host_anon_increase_*`.

The process boundaries and the heap/RSS distinction are those of PLAN 9.2. PostgreSQL memory totals
are MEMORY_UNVALIDATED (section 4).

## 6. Where Neo4j or PostgreSQL is better, and why

**The rule.** This section lists every cell where a PostgreSQL or Neo4j arm is FASTER or SMALLER
than the Knotrel arm of its group, without exception. SUPERSEDED windows are left out. Block K
compares two Knotrel arms, so it has no such cell.
- **No mechanism is established yet.** A mechanism is given only when evidence already collected
  establishes it: query plans, profiles, resource samples. The plans and samples collected so far
  do not establish the mechanism of any cell, so every cell is marked **unexplained**.
- **Rules and evidence.** A mechanism would be added as a rule of
  [`MECHANISMS.json`](MECHANISMS.json), with its evidence; the generator refuses a rule without
  evidence.
- **What would establish one.** Per-request profiles of the stages concerned would. Most cells
  are mixed read-write stages (M1–M3, MH). Profiles would need non-formal runs, and those need the
  maintainer's approval.

**Count by arm, stage and result:**

<!-- table section6-summary, generated: do not edit -->
| Block | Arm | Stage | Result | Mechanism | Cells |
| --- | --- | --- | --- | --- | --- |
| G1 | N4J-CY | M1 | FASTER | unexplained | 15 |
| G1 | N4J-CY | M2 | FASTER | unexplained | 15 |
| G1 | N4J-CY | M3 | FASTER | unexplained | 10 |
| G1 | N4J-CY | MH | FASTER | unexplained | 58 |
| G1 | PG-BFS | M1 | FASTER | unexplained | 4 |
| G1 | PG-BFS | R16 | FASTER | unexplained | 6 |
| G1 | PG-CTE | M1 | FASTER | unexplained | 5 |
| G1 | PG-CTE | M2 | FASTER | unexplained | 3 |
| G1 | PG-CTE | M3 | FASTER | unexplained | 6 |
| G1 | PG-CTE | MH | FASTER | unexplained | 5 |
| G1 | PG-CTE | R16 | FASTER | unexplained | 1 |
| G1 | PG-CTE | U-B1 | SMALLER | unexplained | 2 |
| G1 | PG-CTE | U-B16 | SMALLER | unexplained | 1 |
| G1 | PG-CTE | U-bridge | FASTER | unexplained | 4 |
| G1-R | PG-CTE | U-bridge | FASTER | unexplained | 1 |
| G2 | PG-CTE-U | U-B1 | SMALLER | unexplained | 4 |
| G2 | PG-CTE-U | U-B16 | SMALLER | unexplained | 2 |

**Every cell:**

<!-- table section6, generated: do not edit -->
| Block | Arm | Knotrel arm | Dataset | Stage | Class | Metric | Unit | Result | Change | Interval | Rounds | Coverage | Flags | Session | Mechanism | Evidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| G1 | N4J-CY | K-CF-D | fragmented-100000 | M1 | Q+l | latency_p50_us | µs | FASTER | -90.8 % | [-91.2 %, -90.4 %] | 6/6 | 96.9 % | - | S4 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | fragmented-100000 | M1 | Q+s | latency_p50_us | µs | FASTER | -91.3 % | [-91.5 %, -90.9 %] | 6/6 | 96.9 % | - | S4 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | fragmented-100000 | M1 | Q-br | latency_p50_us | µs | FASTER | -91.4 % | [-91.9 %, -90.9 %] | 6/6 | 96.9 % | - | S4 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | fragmented-100000 | M1 | Q-ss | latency_p50_us | µs | FASTER | -86.8 % | [-87.3 %, -86.4 %] | 6/6 | 96.9 % | - | S4 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | fragmented-100000 | M2 | Q+l | latency_p50_us | µs | FASTER | -67.7 % | [-73.4 %, -64.7 %] | 6/6 | 96.9 % | - | S4 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | fragmented-100000 | M2 | Q-ss | latency_p50_us | µs | FASTER | -54.1 % | [-62.9 %, -45.3 %] | 6/6 | 96.9 % | - | S4 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | fragmented-100000 | M3 | Q+l | latency_p50_us | µs | FASTER | -92 % | [-93.1 %, -89.7 %] | 6/6 | 96.9 % | - | S4 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | fragmented-100000 | M3 | Q+s | latency_p50_us | µs | FASTER | -89.9 % | [-90.7 %, -87.7 %] | 6/6 | 96.9 % | - | S4 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | fragmented-100000 | M3 | Q-br | latency_p50_us | µs | FASTER | -91.3 % | [-92.9 %, -90.4 %] | 6/6 | 96.9 % | - | S4 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | fragmented-100000 | M3 | Q-ss | latency_p50_us | µs | FASTER | -88.7 % | [-89.5 %, -87.8 %] | 6/6 | 96.9 % | - | S4 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | fragmented-100000 | MH | - | throughput_ok_per_s | requests/s | FASTER | +70.9 % | [+69.8 %, +73.1 %] | 6/6 | 96.9 % | - | S4 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | fragmented-100000 | MH | Q+l | latency_p50_us | µs | FASTER | -99.7 % | [-99.7 %, -99.7 %] | 6/6 | 96.9 % | - | S4 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | fragmented-100000 | MH | Q+s | latency_p50_us | µs | FASTER | -99.7 % | [-99.7 %, -99.7 %] | 6/6 | 96.9 % | - | S4 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | fragmented-100000 | MH | Q-br | latency_p50_us | µs | FASTER | -99.7 % | [-99.7 %, -99.7 %] | 6/6 | 96.9 % | - | S4 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | fragmented-100000 | MH | Q-ss | latency_p50_us | µs | FASTER | -99.6 % | [-99.6 %, -99.5 %] | 6/6 | 96.9 % | - | S4 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | hub-100000 | MH | - | throughput_ok_per_s | requests/s | FASTER | +60.9 % | [+58.4 %, +65.4 %] | 6/6 | 96.9 % | - | S3 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | hub-100000 | MH | Q+l | latency_p50_us | µs | FASTER | -99.6 % | [-99.6 %, -99.6 %] | 6/6 | 96.9 % | - | S3 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | hub-100000 | MH | Q+s | latency_p50_us | µs | FASTER | -99.6 % | [-99.6 %, -99.6 %] | 6/6 | 96.9 % | - | S3 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | hub-100000 | MH | Q-br | latency_p50_us | µs | FASTER | -99.7 % | [-99.7 %, -99.7 %] | 6/6 | 96.9 % | - | S3 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | hub-100000 | MH | Q-l>s | latency_p50_us | µs | FASTER | -99.7 % | [-99.7 %, -99.7 %] | 6/6 | 96.9 % | - | S3 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | hub-100000 | MH | Q-s>l | latency_p50_us | µs | FASTER | -99.7 % | [-99.8 %, -99.7 %] | 6/6 | 96.9 % | - | S3 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | hub-100000 | MH | update | latency_p50_us | µs | FASTER | -93.7 % | [-95.5 %, -93 %] | 6/6 | 96.9 % | - | S3 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | ring-100000 | M3 | Q+s | latency_p50_us | µs | FASTER | -80.7 % | [-92.8 %, -75.4 %] | 6/6 | 96.9 % | - | S3 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | ring-100000 | M3 | Q-br | latency_p50_us | µs | FASTER | -56.4 % | [-91.9 %, -53.8 %] | 6/6 | 96.9 % | - | S3 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d16-100000 | MH | - | throughput_ok_per_s | requests/s | FASTER | +61 % | [+29.1 %, +92.2 %] | 6/6 | 96.9 % | - | S3 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d16-100000 | MH | Q+l | latency_p50_us | µs | FASTER | -99.5 % | [-99.6 %, -99.4 %] | 6/6 | 96.9 % | - | S3 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d16-100000 | MH | Q+s | latency_p50_us | µs | FASTER | -99.7 % | [-99.7 %, -99.6 %] | 6/6 | 96.9 % | - | S3 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-10000 | M1 | Q+s | latency_p99_us | µs | FASTER | -82.1 % | [-84.1 %, -79.1 %] | 6/6 | 96.9 % | - | S3 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-10000 | M2 | Q+l | latency_p95_us | µs | FASTER | -95.7 % | [-95.8 %, -95.5 %] | 6/6 | 96.9 % | - | S3 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-10000 | M2 | Q+s | latency_p50_us | µs | FASTER | -57.1 % | [-61.7 %, -47.9 %] | 6/6 | 96.9 % | - | S3 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-10000 | M2 | Q+s | latency_p95_us | µs | FASTER | -96.2 % | [-96.3 %, -96 %] | 6/6 | 96.9 % | - | S3 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-10000 | M2 | Q+s | latency_p99_us | µs | FASTER | -96.7 % | [-96.8 %, -96.5 %] | 6/6 | 96.9 % | - | S3 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-10000 | M2 | Q-br | latency_p95_us | µs | FASTER | -96.3 % | [-96.6 %, -96.2 %] | 6/6 | 96.9 % | - | S3 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-10000 | M2 | Q-l>s | latency_p95_us | µs | FASTER | -96.3 % | [-96.4 %, -96.1 %] | 6/6 | 96.9 % | - | S3 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-10000 | M2 | Q-s>l | latency_p95_us | µs | FASTER | -96.4 % | [-96.4 %, -96 %] | 6/6 | 96.9 % | - | S3 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-10000 | M3 | Q+s | latency_p50_us | µs | FASTER | -66.2 % | [-83 %, -61.2 %] | 6/6 | 96.9 % | - | S3 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-10000 | M3 | Q-br | latency_p50_us | µs | FASTER | -89.6 % | [-91.8 %, -76.2 %] | 6/6 | 96.9 % | - | S3 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-10000 | M3 | Q-l>s | latency_p50_us | µs | FASTER | -83.8 % | [-86.6 %, -79.7 %] | 6/6 | 96.9 % | - | S3 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-10000 | MH | - | throughput_ok_per_s | requests/s | FASTER | +53.8 % | [+53.1 %, +55.2 %] | 6/6 | 96.9 % | - | S3 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-10000 | MH | Q+l | latency_p50_us | µs | FASTER | -99.6 % | [-99.6 %, -99.6 %] | 6/6 | 96.9 % | - | S3 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-10000 | MH | Q+l | latency_p95_us | µs | FASTER | -99.5 % | [-99.5 %, -99.5 %] | 6/6 | 96.9 % | - | S3 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-10000 | MH | Q+l | latency_p99_us | µs | FASTER | -99.3 % | [-99.3 %, -99.3 %] | 6/6 | 96.9 % | - | S3 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-10000 | MH | Q+s | latency_p50_us | µs | FASTER | -99.7 % | [-99.7 %, -99.7 %] | 6/6 | 96.9 % | - | S3 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-10000 | MH | Q+s | latency_p95_us | µs | FASTER | -99.5 % | [-99.5 %, -99.5 %] | 6/6 | 96.9 % | - | S3 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-10000 | MH | Q+s | latency_p99_us | µs | FASTER | -99.4 % | [-99.4 %, -99.4 %] | 6/6 | 96.9 % | - | S3 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-10000 | MH | Q-br | latency_p50_us | µs | FASTER | -99.7 % | [-99.8 %, -99.7 %] | 6/6 | 96.9 % | - | S3 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-10000 | MH | Q-br | latency_p95_us | µs | FASTER | -99.6 % | [-99.6 %, -99.5 %] | 6/6 | 96.9 % | - | S3 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-10000 | MH | Q-br | latency_p99_us | µs | FASTER | -99.4 % | [-99.4 %, -99.4 %] | 6/6 | 96.9 % | - | S3 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-10000 | MH | Q-l>s | latency_p50_us | µs | FASTER | -99.7 % | [-99.7 %, -99.7 %] | 6/6 | 96.9 % | - | S3 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-10000 | MH | Q-l>s | latency_p95_us | µs | FASTER | -99.5 % | [-99.5 %, -99.5 %] | 6/6 | 96.9 % | - | S3 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-10000 | MH | Q-l>s | latency_p99_us | µs | FASTER | -99.4 % | [-99.4 %, -99.4 %] | 6/6 | 96.9 % | - | S3 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-10000 | MH | Q-s>l | latency_p50_us | µs | FASTER | -99.7 % | [-99.7 %, -99.7 %] | 6/6 | 96.9 % | - | S3 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-10000 | MH | Q-s>l | latency_p95_us | µs | FASTER | -99.5 % | [-99.5 %, -99.5 %] | 6/6 | 96.9 % | - | S3 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-10000 | MH | Q-s>l | latency_p99_us | µs | FASTER | -99.4 % | [-99.4 %, -99.3 %] | 6/6 | 96.9 % | - | S3 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-10000 | MH | update | latency_p50_us | µs | FASTER | -86.8 % | [-95 %, -73.4 %] | 6/6 | 96.9 % | - | S3 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-10000 | MH | update | latency_p95_us | µs | FASTER | -83.7 % | [-97.3 %, -61.3 %] | 6/6 | 96.9 % | - | S3 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-10000 | MH | update | latency_p99_us | µs | FASTER | -82.1 % | [-96.8 %, -54.3 %] | 6/6 | 96.9 % | - | S3 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-100000 | MH | - | throughput_ok_per_s | requests/s | FASTER | +86.7 % | [+83.1 %, +89.7 %] | 6/6 | 96.9 % | - | S3 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-100000 | MH | Q+l | latency_p50_us | µs | FASTER | -99.3 % | [-99.3 %, -99.3 %] | 6/6 | 96.9 % | - | S3 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-100000 | MH | Q+s | latency_p50_us | µs | FASTER | -99.7 % | [-99.7 %, -99.7 %] | 6/6 | 96.9 % | - | S3 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-100000 | MH | Q-br | latency_p50_us | µs | FASTER | -99.7 % | [-99.7 %, -99.7 %] | 6/6 | 96.9 % | - | S3 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-100000 | MH | Q-l>s | latency_p50_us | µs | FASTER | -99.7 % | [-99.7 %, -99.7 %] | 6/6 | 96.9 % | - | S3 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-100000 | MH | Q-s>l | latency_p50_us | µs | FASTER | -99.7 % | [-99.7 %, -99.7 %] | 6/6 | 96.9 % | - | S3 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-1000000 | M1 | Q+l | latency_p95_us | µs | FASTER | -82.6 % | [-83.2 %, -82.2 %] | 6/6 | 96.9 % | - | S2 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-1000000 | M1 | Q+l | latency_p99_us | µs | FASTER | -86.2 % | [-87.1 %, -85.1 %] | 6/6 | 96.9 % | - | S2 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-1000000 | M1 | Q+s | latency_p95_us | µs | FASTER | -96.9 % | [-97 %, -96.8 %] | 6/6 | 96.9 % | - | S2 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-1000000 | M1 | Q+s | latency_p99_us | µs | FASTER | -96.8 % | [-97.1 %, -96.5 %] | 6/6 | 96.9 % | - | S2 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-1000000 | M1 | Q-br | latency_p95_us | µs | FASTER | -97 % | [-97.1 %, -96.9 %] | 6/6 | 96.9 % | - | S2 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-1000000 | M1 | Q-br | latency_p99_us | µs | FASTER | -97 % | [-97.4 %, -96.6 %] | 6/6 | 96.9 % | - | S2 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-1000000 | M1 | Q-l>s | latency_p95_us | µs | FASTER | -97 % | [-97.1 %, -96.9 %] | 6/6 | 96.9 % | - | S2 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-1000000 | M1 | Q-l>s | latency_p99_us | µs | FASTER | -97 % | [-97.2 %, -96.5 %] | 6/6 | 96.9 % | - | S2 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-1000000 | M1 | Q-s>l | latency_p95_us | µs | FASTER | -97.1 % | [-97.1 %, -97 %] | 6/6 | 96.9 % | - | S2 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-1000000 | M1 | Q-s>l | latency_p99_us | µs | FASTER | -97 % | [-97.2 %, -96.8 %] | 6/6 | 96.9 % | - | S2 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-1000000 | M2 | Q+l | latency_p95_us | µs | FASTER | -78.3 % | [-79.4 %, -78 %] | 6/6 | 96.9 % | - | S2 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-1000000 | M2 | Q+s | latency_p95_us | µs | FASTER | -95.9 % | [-96.1 %, -95.7 %] | 6/6 | 96.9 % | - | S2 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-1000000 | M2 | Q+s | latency_p99_us | µs | FASTER | -96.5 % | [-97 %, -96.3 %] | 6/6 | 96.9 % | - | S2 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-1000000 | M2 | Q-br | latency_p95_us | µs | FASTER | -96.6 % | [-96.8 %, -96 %] | 6/6 | 96.9 % | - | S2 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-1000000 | M2 | Q-l>s | latency_p95_us | µs | FASTER | -95.5 % | [-95.9 %, -95.2 %] | 6/6 | 96.9 % | - | S2 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-1000000 | M2 | Q-s>l | latency_p95_us | µs | FASTER | -96.2 % | [-96.3 %, -95.8 %] | 6/6 | 96.9 % | - | S2 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-1000000 | M3 | Q-br | latency_p50_us | µs | FASTER | -77.6 % | [-83.2 %, -18.7 %] | 6/6 | 96.9 % | - | S2 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-1000000 | MH | Q+l | latency_p50_us | µs | FASTER | -91.8 % | [-92.1 %, -90.9 %] | 6/6 | 96.9 % | - | S2 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-1000000 | MH | Q+l | latency_p95_us | µs | FASTER | -97.5 % | [-97.6 %, -97.4 %] | 6/6 | 96.9 % | - | S2 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-1000000 | MH | Q+l | latency_p99_us | µs | FASTER | -97.2 % | [-97.3 %, -97.1 %] | 6/6 | 96.9 % | - | S2 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-1000000 | MH | Q+s | latency_p50_us | µs | FASTER | -98.5 % | [-98.6 %, -98.3 %] | 6/6 | 96.9 % | - | S2 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-1000000 | MH | Q+s | latency_p95_us | µs | FASTER | -99.4 % | [-99.4 %, -99.4 %] | 6/6 | 96.9 % | - | S2 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-1000000 | MH | Q+s | latency_p99_us | µs | FASTER | -99 % | [-99.1 %, -99 %] | 6/6 | 96.9 % | - | S2 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-1000000 | MH | Q-br | latency_p50_us | µs | FASTER | -98.6 % | [-98.6 %, -98.3 %] | 6/6 | 96.9 % | - | S2 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-1000000 | MH | Q-br | latency_p95_us | µs | FASTER | -99.4 % | [-99.5 %, -99.4 %] | 6/6 | 96.9 % | - | S2 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-1000000 | MH | Q-br | latency_p99_us | µs | FASTER | -99.1 % | [-99.1 %, -99 %] | 6/6 | 96.9 % | - | S2 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-1000000 | MH | Q-l>s | latency_p50_us | µs | FASTER | -98.6 % | [-98.7 %, -98.4 %] | 6/6 | 96.9 % | - | S2 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-1000000 | MH | Q-l>s | latency_p95_us | µs | FASTER | -99.4 % | [-99.5 %, -99.4 %] | 6/6 | 96.9 % | - | S2 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-1000000 | MH | Q-l>s | latency_p99_us | µs | FASTER | -99 % | [-99.1 %, -99 %] | 6/6 | 96.9 % | - | S2 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-1000000 | MH | Q-s>l | latency_p50_us | µs | FASTER | -98.5 % | [-98.6 %, -98.4 %] | 6/6 | 96.9 % | - | S2 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-1000000 | MH | Q-s>l | latency_p95_us | µs | FASTER | -99.4 % | [-99.5 %, -99.4 %] | 6/6 | 96.9 % | - | S2 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-1000000 | MH | Q-s>l | latency_p99_us | µs | FASTER | -99.1 % | [-99.1 %, -99 %] | 6/6 | 96.9 % | - | S2 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-1000000 | MH | update | latency_p50_us | µs | FASTER | -60.3 % | [-63.7 %, -53.9 %] | 6/6 | 96.9 % | - | S2 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-1000000 | MH | update | latency_p95_us | µs | FASTER | -87.8 % | [-89 %, -86.6 %] | 6/6 | 96.9 % | - | S2 | **unexplained** | - |
| G1 | N4J-CY | K-CF-D | sparse-d4-1000000 | MH | update | latency_p99_us | µs | FASTER | -85.9 % | [-88.7 %, -84.4 %] | 6/6 | 96.9 % | - | S2 | **unexplained** | - |
| G1 | PG-BFS | K-CF-D | fragmented-100000 | M1 | Q+l | latency_p50_us | µs | FASTER | -83.5 % | [-84 %, -83.1 %] | 6/6 | 96.9 % | - | S4 | **unexplained** | - |
| G1 | PG-BFS | K-CF-D | fragmented-100000 | M1 | Q+s | latency_p50_us | µs | FASTER | -87.7 % | [-87.9 %, -87.3 %] | 6/6 | 96.9 % | - | S4 | **unexplained** | - |
| G1 | PG-BFS | K-CF-D | fragmented-100000 | M1 | Q-br | latency_p50_us | µs | FASTER | -91.9 % | [-92.1 %, -91.3 %] | 6/6 | 96.9 % | - | S4 | **unexplained** | - |
| G1 | PG-BFS | K-CF-D | fragmented-100000 | M1 | Q-ss | latency_p50_us | µs | FASTER | -36.8 % | [-38.4 %, -34 %] | 6/6 | 96.9 % | - | S4 | **unexplained** | - |
| G1 | PG-BFS | K-CF-D | fragmented-100000 | R16 | Q+s | latency_p50_us | µs | FASTER | -32.4 % | [-33.8 %, -28.7 %] | 6/6 | 96.9 % | - | S4 | **unexplained** | - |
| G1 | PG-BFS | K-CF-D | sparse-d4-10000 | R16 | Q+s | latency_p50_us | µs | FASTER | -17.9 % | [-20.4 %, -12 %] | 6/6 | 96.9 % | - | S3 | **unexplained** | - |
| G1 | PG-BFS | K-CF-D | sparse-d4-10000 | R16 | Q-l>s | latency_p50_us | µs | FASTER | -56.2 % | [-57.1 %, -52.8 %] | 6/6 | 96.9 % | - | S3 | **unexplained** | - |
| G1 | PG-BFS | K-CF-D | sparse-d4-10000 | R16 | Q-s>l | latency_p50_us | µs | FASTER | -68.8 % | [-69.3 %, -66.2 %] | 6/6 | 96.9 % | - | S3 | **unexplained** | - |
| G1 | PG-BFS | K-CF-D | sparse-d4-100000 | R16 | Q-s>l | latency_p50_us | µs | FASTER | -29.3 % | [-30.3 %, -26.6 %] | 6/6 | 96.9 % | BUDGET_UNRESOLVED:PG-BFS | S3 | **unexplained** | - |
| G1 | PG-BFS | K-CF-D | sparse-d4-1000000 | R16 | Q-s>l | latency_p50_us | µs | FASTER | -25.6 % | [-26.4 %, -15.4 %] | 6/6 | 96.9 % | BUDGET_UNRESOLVED:PG-BFS | S2 | **unexplained** | - |
| G1 | PG-CTE | K-CF-D | fragmented-100000 | M1 | Q+l | latency_p50_us | µs | FASTER | -83.3 % | [-83.9 %, -83 %] | 6/6 | 96.9 % | - | S4 | **unexplained** | - |
| G1 | PG-CTE | K-CF-D | fragmented-100000 | M1 | Q+s | latency_p50_us | µs | FASTER | -90.6 % | [-90.8 %, -90.4 %] | 6/6 | 96.9 % | - | S4 | **unexplained** | - |
| G1 | PG-CTE | K-CF-D | fragmented-100000 | M1 | Q-br | latency_p50_us | µs | FASTER | -93.9 % | [-94.1 %, -93.6 %] | 6/6 | 96.9 % | - | S4 | **unexplained** | - |
| G1 | PG-CTE | K-CF-D | fragmented-100000 | M1 | Q-ss | latency_p50_us | µs | FASTER | -69.8 % | [-70.6 %, -68.5 %] | 6/6 | 96.9 % | - | S4 | **unexplained** | - |
| G1 | PG-CTE | K-CF-D | fragmented-100000 | M2 | Q+l | latency_p50_us | µs | FASTER | -46.1 % | [-56.2 %, -40.3 %] | 6/6 | 96.9 % | - | S4 | **unexplained** | - |
| G1 | PG-CTE | K-CF-D | fragmented-100000 | M3 | Q+l | latency_p50_us | µs | FASTER | -82.2 % | [-83.8 %, -77.6 %] | 6/6 | 96.9 % | - | S4 | **unexplained** | - |
| G1 | PG-CTE | K-CF-D | fragmented-100000 | M3 | Q+s | latency_p50_us | µs | FASTER | -86.1 % | [-87.5 %, -83 %] | 6/6 | 96.9 % | - | S4 | **unexplained** | - |
| G1 | PG-CTE | K-CF-D | fragmented-100000 | M3 | Q-br | latency_p50_us | µs | FASTER | -92.2 % | [-93.6 %, -91 %] | 6/6 | 96.9 % | - | S4 | **unexplained** | - |
| G1 | PG-CTE | K-CF-D | fragmented-100000 | M3 | Q-ss | latency_p50_us | µs | FASTER | -66.1 % | [-68.9 %, -63.8 %] | 6/6 | 96.9 % | - | S4 | **unexplained** | - |
| G1 | PG-CTE | K-CF-D | fragmented-100000 | MH | - | throughput_ok_per_s | requests/s | FASTER | +70.9 % | [+69.8 %, +73.1 %] | 6/6 | 96.9 % | - | S4 | **unexplained** | - |
| G1 | PG-CTE | K-CF-D | fragmented-100000 | MH | Q+l | latency_p50_us | µs | FASTER | -99.4 % | [-99.4 %, -99.4 %] | 6/6 | 96.9 % | - | S4 | **unexplained** | - |
| G1 | PG-CTE | K-CF-D | fragmented-100000 | MH | Q+s | latency_p50_us | µs | FASTER | -99.7 % | [-99.7 %, -99.7 %] | 6/6 | 96.9 % | - | S4 | **unexplained** | - |
| G1 | PG-CTE | K-CF-D | fragmented-100000 | MH | Q-br | latency_p50_us | µs | FASTER | -99.8 % | [-99.8 %, -99.8 %] | 6/6 | 96.9 % | - | S4 | **unexplained** | - |
| G1 | PG-CTE | K-CF-D | fragmented-100000 | MH | Q-ss | latency_p50_us | µs | FASTER | -98.9 % | [-99 %, -98.9 %] | 6/6 | 96.9 % | - | S4 | **unexplained** | - |
| G1 | PG-CTE | K-CF-D | fragmented-100000 | R16 | Q+s | latency_p50_us | µs | FASTER | -37.2 % | [-39.9 %, -34.3 %] | 6/6 | 96.9 % | - | S4 | **unexplained** | - |
| G1 | PG-CTE | K-CF-D | hub-1000000 | U-bridge | - | rw_after_cut_us | µs | FASTER | -38.7 % | [-46 %, -17.9 %] | 6/6 | 96.9 % | BUDGET_UNRESOLVED:PG-CTE | S2 | **unexplained** | - |
| G1 | PG-CTE | K-CF-D | hub-1000000 | U-bridge | - | rw_after_link_us | µs | FASTER | -36.9 % | [-41.9 %, -27.4 %] | 6/6 | 96.9 % | BUDGET_UNRESOLVED:PG-CTE | S2 | **unexplained** | - |
| G1 | PG-CTE | K-CF-D | hub-1000000 | U-bridge | Q-br | latency_p50_us | µs | FASTER | -37.1 % | [-42.5 %, -23.9 %] | 6/6 | 96.9 % | BUDGET_UNRESOLVED:PG-CTE | S2 | **unexplained** | - |
| G1 | PG-CTE | K-CF-D | sparse-d4-10000 | M1 | Q+s | latency_p99_us | µs | FASTER | -39.9 % | [-49.3 %, -31.3 %] | 6/6 | 96.9 % | - | S3 | **unexplained** | - |
| G1 | PG-CTE | K-CF-D | sparse-d4-10000 | M2 | Q+s | latency_p50_us | µs | FASTER | -32.4 % | [-39.7 %, -17.9 %] | 6/6 | 96.9 % | - | S3 | **unexplained** | - |
| G1 | PG-CTE | K-CF-D | sparse-d4-10000 | M2 | Q-s>l | latency_p50_us | µs | FASTER | -25.5 % | [-54 %, -12 %] | 6/6 | 96.9 % | - | S3 | **unexplained** | - |
| G1 | PG-CTE | K-CF-D | sparse-d4-10000 | M3 | Q+s | latency_p50_us | µs | FASTER | -29.4 % | [-63.4 %, -18.5 %] | 6/6 | 96.9 % | - | S3 | **unexplained** | - |
| G1 | PG-CTE | K-CF-D | sparse-d4-10000 | M3 | Q-br | latency_p50_us | µs | FASTER | -85.7 % | [-88.4 %, -66.6 %] | 6/6 | 96.9 % | - | S3 | **unexplained** | - |
| G1 | PG-CTE | K-CF-D | sparse-d4-10000 | U-B1 | - | stack_cores_mean | cores | SMALLER | -27.5 % | [-31.9 %, -22.7 %] | 6/6 | 96.9 % | - | S3 | **unexplained** | - |
| G1 | PG-CTE | K-CF-D | sparse-d4-10000 | U-B1 | - | stack_cpu_s_per_ok | CPU s/request | SMALLER | -27.2 % | [-32.1 %, -22.9 %] | 6/6 | 96.9 % | - | S3 | **unexplained** | - |
| G1 | PG-CTE | K-CF-D | sparse-d4-10000 | U-bridge | - | rw_after_link_us | µs | FASTER | -40 % | [-52.2 %, -21.4 %] | 6/6 | 96.9 % | - | S3 | **unexplained** | - |
| G1 | PG-CTE | K-CF-D | sparse-d4-1000000 | U-B16 | - | stack_cores_mean | cores | SMALLER | -13.2 % | [-15.5 %, -10.8 %] | 6/6 | 96.9 % | BUDGET_UNRESOLVED:PG-CTE | S2 | **unexplained** | - |
| G1-R | PG-CTE | K-CF-D | snap-amazon | U-bridge | - | rw_after_link_us | µs | FASTER | -23.7 % | [-39.2 %, -10.1 %] | 6/6 | 96.9 % | BUDGET_UNRESOLVED:PG-CTE | S2 | **unexplained** | - |
| G2 | PG-CTE-U | K-CF-M | hub-100000 | U-B1 | - | stack_cores_mean | cores | SMALLER | -38.1 % | [-38.6 %, -37.3 %] | 8/8 | 99.2 % | BUDGET_UNRESOLVED:PG-CTE-U | S5a4 | **unexplained** | - |
| G2 | PG-CTE-U | K-CF-M | hub-100000 | U-B1 | - | stack_cpu_s_per_ok | CPU s/request | SMALLER | -37.7 % | [-38.3 %, -36.9 %] | 8/8 | 99.2 % | BUDGET_UNRESOLVED:PG-CTE-U | S5a4 | **unexplained** | - |
| G2 | PG-CTE-U | K-CF-M | hub-100000 | U-B16 | - | stack_cores_mean | cores | SMALLER | -13.4 % | [-13.8 %, -13.1 %] | 8/8 | 99.2 % | BUDGET_UNRESOLVED:PG-CTE-U | S5a4 | **unexplained** | - |
| G2 | PG-CTE-U | K-CF-M | sparse-d4-100000 | U-B1 | - | stack_cores_mean | cores | SMALLER | -38.7 % | [-39.2 %, -38.4 %] | 8/8 | 99.2 % | BUDGET_UNRESOLVED:PG-CTE-U | S6 | **unexplained** | - |
| G2 | PG-CTE-U | K-CF-M | sparse-d4-100000 | U-B1 | - | stack_cpu_s_per_ok | CPU s/request | SMALLER | -39.9 % | [-40.5 %, -39.6 %] | 8/8 | 99.2 % | BUDGET_UNRESOLVED:PG-CTE-U | S6 | **unexplained** | - |
| G2 | PG-CTE-U | K-CF-M | sparse-d4-100000 | U-B16 | - | stack_cores_mean | cores | SMALLER | -15.5 % | [-15.9 %, -15.1 %] | 8/8 | 99.2 % | BUDGET_UNRESOLVED:PG-CTE-U | S6 | **unexplained** | - |

**Cells where a PostgreSQL or Neo4j arm is EQUIVALENT or SIMILAR to Knotrel.** A dedicated
service that gives no benefit there is a finding too. Counted per dataset here, and listed in
full in Appendix A.

<!-- table level, generated: do not edit -->
| Block | Arm | Dataset | Result | Cells |
| --- | --- | --- | --- | --- |
| G1 | N4J-CY | fragmented-100000 | EQUIVALENT | 11 |
| G1 | N4J-CY | hub-100000 | EQUIVALENT | 7 |
| G1 | N4J-CY | ring-100000 | EQUIVALENT | 2 |
| G1 | N4J-CY | sparse-d16-100000 | EQUIVALENT | 3 |
| G1 | N4J-CY | sparse-d4-10000 | EQUIVALENT | 12 |
| G1 | N4J-CY | sparse-d4-100000 | EQUIVALENT | 14 |
| G1 | N4J-CY | sparse-d4-1000000 | EQUIVALENT | 25 |
| G1 | PG-BFS | fragmented-100000 | EQUIVALENT | 1 |
| G1 | PG-BFS | fragmented-100000 | SIMILAR | 1 |
| G1 | PG-BFS | hub-100000 | EQUIVALENT | 1 |
| G1 | PG-BFS | hub-100000 | SIMILAR | 1 |
| G1 | PG-BFS | sparse-d16-100000 | EQUIVALENT | 1 |
| G1 | PG-BFS | sparse-d4-10000 | EQUIVALENT | 1 |
| G1 | PG-BFS | sparse-d4-10000 | SIMILAR | 1 |
| G1 | PG-BFS | sparse-d4-100000 | EQUIVALENT | 2 |
| G1 | PG-BFS | sparse-d4-1000000 | EQUIVALENT | 1 |
| G1 | PG-CTE | fragmented-100000 | EQUIVALENT | 5 |
| G1 | PG-CTE | hub-100000 | EQUIVALENT | 4 |
| G1 | PG-CTE | sparse-d16-100000 | EQUIVALENT | 3 |
| G1 | PG-CTE | sparse-d4-10000 | EQUIVALENT | 18 |
| G1 | PG-CTE | sparse-d4-100000 | EQUIVALENT | 9 |
| G1 | PG-CTE | sparse-d4-100000 | SIMILAR | 1 |
| G1 | PG-CTE | sparse-d4-1000000 | EQUIVALENT | 4 |
| G1 | PG-CTE | sparse-d4-1000000 | SIMILAR | 2 |
| G1-R | N4J-CY | snap-amazon | EQUIVALENT | 19 |
| G1-R | N4J-CY | snap-roadpa-1m | EQUIVALENT | 10 |
| G1-R | PG-BFS | snap-amazon | EQUIVALENT | 1 |
| G1-R | PG-CTE | snap-amazon | EQUIVALENT | 8 |
| G1-R | PG-CTE | snap-roadpa-1m | EQUIVALENT | 3 |
| G2 | PG-CTE-U | hub-100000 | EQUIVALENT | 7 |
| G2 | PG-CTE-U | sparse-d4-100000 | EQUIVALENT | 7 |
| G3 | N4J-GDS | hub-100000 | EQUIVALENT | 3 |
| G3 | N4J-GDS | sparse-d4-100000 | EQUIVALENT | 4 |

**Scope.** Each cell holds for its dataset, stage, group and this host only (section 9).

## 7. Trade-off view across contracts (descriptive)

These are absolute medians only: no ratio, no class, no pairing, since the values come from
different windows (PLAN 12.4). Values from G1 are labelled with their session.

The frozen analyzer emits these rows for G3's stage L only. Stage L does not exist in G1, so the
G1 side of each row reads "not measured in G1". PLAN 12.4 also asks for query latency and
throughput side by side. Those are the absolute medians of G1's and G3's own cells in
[`CELLS.md`](CELLS.md), placed side by side here with no pairing. A table built from those cells
would be a generator addition, not an analyzer change.

<!-- table tradeoff, generated: do not edit -->
| Session | Dataset | Derived arm | Stage | Class | Metric | Unit | Absolute medians (different contracts: not a like-for-like comparison) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| S5a4 | hub-100000 | PGK-F | L | - | stack_cores_mean | cores | PG-CTE - (not measured in G1); PGK-F 0.162 |
| S5a4 | hub-100000 | PGK-F | L | - | stack_cpu_s_per_ok | CPU s/request | PG-CTE - (not measured in G1); PGK-F 3.9e-05 |
| S5a4 | hub-100000 | PGK-F | L | - | stack_total_steady_bytes | bytes | PG-CTE - (not measured in G1); PGK-F 5.16e+08 |
| S5a4 | hub-100000 | PGK-F | L | - | stale_share | % | PG-CTE - (not measured in G1); PGK-F 0 |
| S5a4 | hub-100000 | PGK-F | L | - | throughput_ok_per_s | requests/s | PG-CTE - (not measured in G1); PGK-F 4.15e+03 |
| S5a4 | hub-100000 | PGK-F | L | Q+l | latency_p50_us | µs | PG-CTE - (not measured in G1); PGK-F 67 |
| S5a4 | hub-100000 | PGK-F | L | Q+l | latency_p95_us | µs | PG-CTE - (not measured in G1); PGK-F 98.5 |
| S5a4 | hub-100000 | PGK-F | L | Q+l | latency_p99_us | µs | PG-CTE - (not measured in G1); PGK-F 116 |
| S5a4 | hub-100000 | PGK-F | L | Q+s | latency_p50_us | µs | PG-CTE - (not measured in G1); PGK-F 67 |
| S5a4 | hub-100000 | PGK-F | L | Q+s | latency_p95_us | µs | PG-CTE - (not measured in G1); PGK-F 99 |
| S5a4 | hub-100000 | PGK-F | L | Q+s | latency_p99_us | µs | PG-CTE - (not measured in G1); PGK-F 116 |
| S5a4 | hub-100000 | PGK-F | L | Q-l>s | latency_p50_us | µs | PG-CTE - (not measured in G1); PGK-F 66 |
| S5a4 | hub-100000 | PGK-F | L | Q-l>s | latency_p95_us | µs | PG-CTE - (not measured in G1); PGK-F 98 |
| S5a4 | hub-100000 | PGK-F | L | Q-l>s | latency_p99_us | µs | PG-CTE - (not measured in G1); PGK-F 116 |
| S5a4 | hub-100000 | PGK-F | L | Q-s>l | latency_p50_us | µs | PG-CTE - (not measured in G1); PGK-F 66 |
| S5a4 | hub-100000 | PGK-F | L | Q-s>l | latency_p95_us | µs | PG-CTE - (not measured in G1); PGK-F 98 |
| S5a4 | hub-100000 | PGK-F | L | Q-s>l | latency_p99_us | µs | PG-CTE - (not measured in G1); PGK-F 116 |
| S5a4 | hub-100000 | PGK-F | M1 | - | lag_max_ms | ms | PG-CTE - (not measured in G1); PGK-F 46.2 |
| S5a4 | hub-100000 | PGK-F | M1 | - | lag_p50_ms | ms | PG-CTE - (not measured in G1); PGK-F 15.1 |
| S5a4 | hub-100000 | PGK-F | M1 | - | lag_p95_ms | ms | PG-CTE - (not measured in G1); PGK-F 37.3 |
| S5a4 | hub-100000 | PGK-F | M1 | - | lag_p99_ms | ms | PG-CTE - (not measured in G1); PGK-F 44.5 |
| S5a4 | hub-100000 | PGK-F | M1 | - | stack_cores_mean | cores | PG-CTE 1.55 (G1, S3); PGK-F 0.197 |
| S5a4 | hub-100000 | PGK-F | M1 | - | stack_cpu_s_per_ok | CPU s/request | PG-CTE 0.131 (G1, S3); PGK-F 4.7e-05 |
| S5a4 | hub-100000 | PGK-F | M1 | - | stack_total_steady_bytes | bytes | PG-CTE 5.31e+09 (G1, S3); PGK-F 6.86e+08 |
| S5a4 | hub-100000 | PGK-F | M1 | - | stale_share | % | PG-CTE 0 (G1, S3); PGK-F 0.0532 |
| S5a4 | hub-100000 | PGK-F | M1 | - | throughput_ok_per_s | requests/s | PG-CTE 11.8 (G1, S3); PGK-F 4.16e+03 |
| S5a4 | hub-100000 | PGK-F | M1 | Q+l | latency_p50_us | µs | PG-CTE 2.79e+05 (G1, S3); PGK-F 60 |
| S5a4 | hub-100000 | PGK-F | M1 | Q+l | latency_p95_us | µs | PG-CTE 4.12e+05 (G1, S3); PGK-F 88 |
| S5a4 | hub-100000 | PGK-F | M1 | Q+l | latency_p99_us | µs | PG-CTE 4.42e+05 (G1, S3); PGK-F 107 |
| S5a4 | hub-100000 | PGK-F | M1 | Q+s | latency_p50_us | µs | PG-CTE 2.91e+04 (G1, S3); PGK-F 60 |
| S5a4 | hub-100000 | PGK-F | M1 | Q+s | latency_p95_us | µs | PG-CTE 1.38e+05 (G1, S3); PGK-F 88 |
| S5a4 | hub-100000 | PGK-F | M1 | Q+s | latency_p99_us | µs | PG-CTE 2.14e+05 (G1, S3); PGK-F 106 |
| S5a4 | hub-100000 | PGK-F | M1 | Q-br | latency_p50_us | µs | PG-CTE 269 (G1, S3); PGK-F 57 |
| S5a4 | hub-100000 | PGK-F | M1 | Q-br | latency_p95_us | µs | PG-CTE 3.8e+05 (G1, S3); PGK-F 86 |
| S5a4 | hub-100000 | PGK-F | M1 | Q-br | latency_p99_us | µs | PG-CTE 3.8e+05 (G1, S3); PGK-F 105 |
| S5a4 | hub-100000 | PGK-F | M1 | Q-l>s | latency_p50_us | µs | PG-CTE 3.97e+05 (G1, S3); PGK-F 58.5 |
| S5a4 | hub-100000 | PGK-F | M1 | Q-l>s | latency_p95_us | µs | PG-CTE 5.08e+05 (G1, S3); PGK-F 87 |
| S5a4 | hub-100000 | PGK-F | M1 | Q-l>s | latency_p99_us | µs | PG-CTE 5.17e+05 (G1, S3); PGK-F 104 |
| S5a4 | hub-100000 | PGK-F | M1 | Q-s>l | latency_p50_us | µs | PG-CTE 271 (G1, S3); PGK-F 59 |
| S5a4 | hub-100000 | PGK-F | M1 | Q-s>l | latency_p95_us | µs | PG-CTE 608 (G1, S3); PGK-F 87.5 |
| S5a4 | hub-100000 | PGK-F | M1 | Q-s>l | latency_p99_us | µs | PG-CTE 984 (G1, S3); PGK-F 106 |
| S5a4 | hub-100000 | PGK-F | M1 | update | latency_p50_us | µs | PG-CTE 3.62e+03 (G1, S3); PGK-F 3.6e+03 |
| S5a4 | hub-100000 | PGK-F | M1 | update | latency_p95_us | µs | PG-CTE 5.04e+03 (G1, S3); PGK-F 8.28e+03 |
| S5a4 | hub-100000 | PGK-F | M1 | update | latency_p99_us | µs | PG-CTE 5.04e+03 (G1, S3); PGK-F 1.13e+04 |
| S5a4 | hub-100000 | PGK-F | M2 | - | lag_max_ms | ms | PG-CTE - (not measured in G1); PGK-F 55.8 |
| S5a4 | hub-100000 | PGK-F | M2 | - | lag_p50_ms | ms | PG-CTE - (not measured in G1); PGK-F 19.2 |
| S5a4 | hub-100000 | PGK-F | M2 | - | lag_p95_ms | ms | PG-CTE - (not measured in G1); PGK-F 50 |
| S5a4 | hub-100000 | PGK-F | M2 | - | lag_p99_ms | ms | PG-CTE - (not measured in G1); PGK-F 54 |
| S5a4 | hub-100000 | PGK-F | M2 | - | stack_cores_mean | cores | PG-CTE 1.15 (G1, S3); PGK-F 0.0711 |
| S5a4 | hub-100000 | PGK-F | M2 | - | stack_cpu_s_per_ok | CPU s/request | PG-CTE 0.0528 (G1, S3); PGK-F 0.000112 |
| S5a4 | hub-100000 | PGK-F | M2 | - | stack_total_steady_bytes | bytes | PG-CTE 4.88e+09 (G1, S3); PGK-F 7e+08 |
| S5a4 | hub-100000 | PGK-F | M2 | - | stale_share | % | PG-CTE 0 (G1, S3); PGK-F 0.0632 |
| S5a4 | hub-100000 | PGK-F | M2 | - | throughput_ok_per_s | requests/s | PG-CTE 21.6 (G1, S3); PGK-F 629 |
| S5a4 | hub-100000 | PGK-F | M2 | Q+l | latency_p50_us | µs | PG-CTE 2.03e+05 (G1, S3); PGK-F 79.5 |
| S5a4 | hub-100000 | PGK-F | M2 | Q+l | latency_p95_us | µs | PG-CTE 3.66e+05 (G1, S3); PGK-F 108 |
| S5a4 | hub-100000 | PGK-F | M2 | Q+l | latency_p99_us | µs | PG-CTE 4.27e+05 (G1, S3); PGK-F 128 |
| S5a4 | hub-100000 | PGK-F | M2 | Q+s | latency_p50_us | µs | PG-CTE 1.61e+04 (G1, S3); PGK-F 80 |
| S5a4 | hub-100000 | PGK-F | M2 | Q+s | latency_p95_us | µs | PG-CTE 1.5e+05 (G1, S3); PGK-F 108 |
| S5a4 | hub-100000 | PGK-F | M2 | Q+s | latency_p99_us | µs | PG-CTE 2.86e+05 (G1, S3); PGK-F 128 |
| S5a4 | hub-100000 | PGK-F | M2 | Q-br | latency_p50_us | µs | PG-CTE 436 (G1, S3); PGK-F 79 |
| S5a4 | hub-100000 | PGK-F | M2 | Q-br | latency_p95_us | µs | PG-CTE 2.68e+05 (G1, S3); PGK-F 106 |
| S5a4 | hub-100000 | PGK-F | M2 | Q-br | latency_p99_us | µs | PG-CTE 2.68e+05 (G1, S3); PGK-F 124 |
| S5a4 | hub-100000 | PGK-F | M2 | Q-l>s | latency_p50_us | µs | PG-CTE 2.53e+05 (G1, S3); PGK-F 79 |
| S5a4 | hub-100000 | PGK-F | M2 | Q-l>s | latency_p95_us | µs | PG-CTE 4.47e+05 (G1, S3); PGK-F 108 |
| S5a4 | hub-100000 | PGK-F | M2 | Q-l>s | latency_p99_us | µs | PG-CTE 4.6e+05 (G1, S3); PGK-F 125 |
| S5a4 | hub-100000 | PGK-F | M2 | Q-s>l | latency_p50_us | µs | PG-CTE 403 (G1, S3); PGK-F 79 |
| S5a4 | hub-100000 | PGK-F | M2 | Q-s>l | latency_p95_us | µs | PG-CTE 604 (G1, S3); PGK-F 108 |
| S5a4 | hub-100000 | PGK-F | M2 | Q-s>l | latency_p99_us | µs | PG-CTE 665 (G1, S3); PGK-F 130 |
| S5a4 | hub-100000 | PGK-F | M2 | update | latency_p50_us | µs | PG-CTE 3.3e+03 (G1, S3); PGK-F 4.49e+03 |
| S5a4 | hub-100000 | PGK-F | M2 | update | latency_p95_us | µs | PG-CTE 4.18e+03 (G1, S3); PGK-F 1.17e+04 |
| S5a4 | hub-100000 | PGK-F | M2 | update | latency_p99_us | µs | PG-CTE 4.57e+03 (G1, S3); PGK-F 1.74e+04 |
| S5a4 | hub-100000 | PGK-F | R16 | - | stack_cores_mean | cores | PG-CTE 7.75 (G1, S3); PGK-F 4.76 |
| S5a4 | hub-100000 | PGK-F | R16 | - | stack_cpu_s_per_ok | CPU s/request | PG-CTE 0.136 (G1, S3); PGK-F 4.54e-05 |
| S5a4 | hub-100000 | PGK-F | R16 | - | stack_total_steady_bytes | bytes | PG-CTE 1.13e+09 (G1, S3); PGK-F 4.27e+08 |
| S5a4 | hub-100000 | PGK-F | R16 | - | stale_share | % | PG-CTE 0 (G1, S3); PGK-F 0 |
| S5a4 | hub-100000 | PGK-F | R16 | - | throughput_ok_per_s | requests/s | PG-CTE 55.5 (G1, S3); PGK-F 1.03e+05 |
| S5a4 | hub-100000 | PGK-F | R16 | Q+l | latency_p50_us | µs | PG-CTE 5.4e+05 (G1, S3); PGK-F 148 |
| S5a4 | hub-100000 | PGK-F | R16 | Q+l | latency_p95_us | µs | PG-CTE 9.12e+05 (G1, S3); PGK-F 248 |
| S5a4 | hub-100000 | PGK-F | R16 | Q+l | latency_p99_us | µs | PG-CTE 9.52e+05 (G1, S3); PGK-F 312 |
| S5a4 | hub-100000 | PGK-F | R16 | Q+s | latency_p50_us | µs | PG-CTE 3.76e+04 (G1, S3); PGK-F 148 |
| S5a4 | hub-100000 | PGK-F | R16 | Q+s | latency_p95_us | µs | PG-CTE 2.48e+05 (G1, S3); PGK-F 248 |
| S5a4 | hub-100000 | PGK-F | R16 | Q+s | latency_p99_us | µs | PG-CTE 4.05e+05 (G1, S3); PGK-F 312 |
| S5a4 | hub-100000 | PGK-F | R16 | Q-l>s | latency_p50_us | µs | PG-CTE 9.31e+05 (G1, S3); PGK-F 148 |
| S5a4 | hub-100000 | PGK-F | R16 | Q-l>s | latency_p95_us | µs | PG-CTE 9.9e+05 (G1, S3); PGK-F 248 |
| S5a4 | hub-100000 | PGK-F | R16 | Q-l>s | latency_p99_us | µs | PG-CTE 1.01e+06 (G1, S3); PGK-F 312 |
| S5a4 | hub-100000 | PGK-F | R16 | Q-s>l | latency_p50_us | µs | PG-CTE 2.01e+03 (G1, S3); PGK-F 148 |
| S5a4 | hub-100000 | PGK-F | R16 | Q-s>l | latency_p95_us | µs | PG-CTE 1.6e+04 (G1, S3); PGK-F 248 |
| S5a4 | hub-100000 | PGK-F | R16 | Q-s>l | latency_p99_us | µs | PG-CTE 2e+04 (G1, S3); PGK-F 312 |
| S5a4 | hub-100000 | PGK-F | observation | - | stack_total_peak_bytes | bytes | PG-CTE 5.57e+09 (G1, S3); PGK-F 7.28e+08 |
| S5a4 | hub-100000 | N4J-GDS | L | - | stack_cores_mean | cores | N4J-CY - (not measured in G1); N4J-GDS 3.74 |
| S5a4 | hub-100000 | N4J-GDS | L | - | stack_cpu_s_per_ok | CPU s/request | N4J-CY - (not measured in G1); N4J-GDS 0.0009 |
| S5a4 | hub-100000 | N4J-GDS | L | - | stack_total_steady_bytes | bytes | N4J-CY - (not measured in G1); N4J-GDS 2.9e+09 |
| S5a4 | hub-100000 | N4J-GDS | L | - | stale_share | % | N4J-CY - (not measured in G1); N4J-GDS 0 |
| S5a4 | hub-100000 | N4J-GDS | L | - | throughput_ok_per_s | requests/s | N4J-CY - (not measured in G1); N4J-GDS 4.15e+03 |
| S5a4 | hub-100000 | N4J-GDS | L | Q+l | latency_p50_us | µs | N4J-CY - (not measured in G1); N4J-GDS 206 |
| S5a4 | hub-100000 | N4J-GDS | L | Q+l | latency_p95_us | µs | N4J-CY - (not measured in G1); N4J-GDS 322 |
| S5a4 | hub-100000 | N4J-GDS | L | Q+l | latency_p99_us | µs | N4J-CY - (not measured in G1); N4J-GDS 837 |
| S5a4 | hub-100000 | N4J-GDS | L | Q+s | latency_p50_us | µs | N4J-CY - (not measured in G1); N4J-GDS 206 |
| S5a4 | hub-100000 | N4J-GDS | L | Q+s | latency_p95_us | µs | N4J-CY - (not measured in G1); N4J-GDS 322 |
| S5a4 | hub-100000 | N4J-GDS | L | Q+s | latency_p99_us | µs | N4J-CY - (not measured in G1); N4J-GDS 836 |
| S5a4 | hub-100000 | N4J-GDS | L | Q-l>s | latency_p50_us | µs | N4J-CY - (not measured in G1); N4J-GDS 206 |
| S5a4 | hub-100000 | N4J-GDS | L | Q-l>s | latency_p95_us | µs | N4J-CY - (not measured in G1); N4J-GDS 320 |
| S5a4 | hub-100000 | N4J-GDS | L | Q-l>s | latency_p99_us | µs | N4J-CY - (not measured in G1); N4J-GDS 840 |
| S5a4 | hub-100000 | N4J-GDS | L | Q-s>l | latency_p50_us | µs | N4J-CY - (not measured in G1); N4J-GDS 206 |
| S5a4 | hub-100000 | N4J-GDS | L | Q-s>l | latency_p95_us | µs | N4J-CY - (not measured in G1); N4J-GDS 319 |
| S5a4 | hub-100000 | N4J-GDS | L | Q-s>l | latency_p99_us | µs | N4J-CY - (not measured in G1); N4J-GDS 828 |
| S5a4 | hub-100000 | N4J-GDS | M1 | - | lag_max_ms | ms | N4J-CY - (not measured in G1); N4J-GDS 88.2 |
| S5a4 | hub-100000 | N4J-GDS | M1 | - | lag_p50_ms | ms | N4J-CY - (not measured in G1); N4J-GDS 39.5 |
| S5a4 | hub-100000 | N4J-GDS | M1 | - | lag_p95_ms | ms | N4J-CY - (not measured in G1); N4J-GDS 73.1 |
| S5a4 | hub-100000 | N4J-GDS | M1 | - | lag_p99_ms | ms | N4J-CY - (not measured in G1); N4J-GDS 88.2 |
| S5a4 | hub-100000 | N4J-GDS | M1 | - | stack_cores_mean | cores | N4J-CY 0.00852 (G1, S3); N4J-GDS 3.43 |
| S5a4 | hub-100000 | N4J-GDS | M1 | - | stack_cpu_s_per_ok | CPU s/request | N4J-CY 0.000717 (G1, S3); N4J-GDS 0.000817 |
| S5a4 | hub-100000 | N4J-GDS | M1 | - | stack_total_steady_bytes | bytes | N4J-CY 2.84e+09 (G1, S3); N4J-GDS 2.88e+09 |
| S5a4 | hub-100000 | N4J-GDS | M1 | - | stale_share | % | N4J-CY 0 (G1, S3); N4J-GDS 0.17 |
| S5a4 | hub-100000 | N4J-GDS | M1 | - | throughput_ok_per_s | requests/s | N4J-CY 11.8 (G1, S3); N4J-GDS 4.16e+03 |
| S5a4 | hub-100000 | N4J-GDS | M1 | Q+l | latency_p50_us | µs | N4J-CY 391 (G1, S3); N4J-GDS 202 |
| S5a4 | hub-100000 | N4J-GDS | M1 | Q+l | latency_p95_us | µs | N4J-CY 593 (G1, S3); N4J-GDS 644 |
| S5a4 | hub-100000 | N4J-GDS | M1 | Q+l | latency_p99_us | µs | N4J-CY 674 (G1, S3); N4J-GDS 2.97e+03 |
| S5a4 | hub-100000 | N4J-GDS | M1 | Q+s | latency_p50_us | µs | N4J-CY 294 (G1, S3); N4J-GDS 202 |
| S5a4 | hub-100000 | N4J-GDS | M1 | Q+s | latency_p95_us | µs | N4J-CY 610 (G1, S3); N4J-GDS 659 |
| S5a4 | hub-100000 | N4J-GDS | M1 | Q+s | latency_p99_us | µs | N4J-CY 682 (G1, S3); N4J-GDS 2.96e+03 |
| S5a4 | hub-100000 | N4J-GDS | M1 | Q-br | latency_p50_us | µs | N4J-CY 250 (G1, S3); N4J-GDS 202 |
| S5a4 | hub-100000 | N4J-GDS | M1 | Q-br | latency_p95_us | µs | N4J-CY 938 (G1, S3); N4J-GDS 643 |
| S5a4 | hub-100000 | N4J-GDS | M1 | Q-br | latency_p99_us | µs | N4J-CY 938 (G1, S3); N4J-GDS 2.61e+03 |
| S5a4 | hub-100000 | N4J-GDS | M1 | Q-l>s | latency_p50_us | µs | N4J-CY 266 (G1, S3); N4J-GDS 203 |
| S5a4 | hub-100000 | N4J-GDS | M1 | Q-l>s | latency_p95_us | µs | N4J-CY 498 (G1, S3); N4J-GDS 637 |
| S5a4 | hub-100000 | N4J-GDS | M1 | Q-l>s | latency_p99_us | µs | N4J-CY 552 (G1, S3); N4J-GDS 2.79e+03 |
| S5a4 | hub-100000 | N4J-GDS | M1 | Q-s>l | latency_p50_us | µs | N4J-CY 252 (G1, S3); N4J-GDS 202 |
| S5a4 | hub-100000 | N4J-GDS | M1 | Q-s>l | latency_p95_us | µs | N4J-CY 516 (G1, S3); N4J-GDS 640 |
| S5a4 | hub-100000 | N4J-GDS | M1 | Q-s>l | latency_p99_us | µs | N4J-CY 602 (G1, S3); N4J-GDS 2.7e+03 |
| S5a4 | hub-100000 | N4J-GDS | M1 | update | latency_p50_us | µs | N4J-CY 3.89e+03 (G1, S3); N4J-GDS 4.38e+03 |
| S5a4 | hub-100000 | N4J-GDS | M1 | update | latency_p95_us | µs | N4J-CY 5.05e+03 (G1, S3); N4J-GDS 9.86e+03 |
| S5a4 | hub-100000 | N4J-GDS | M1 | update | latency_p99_us | µs | N4J-CY 5.05e+03 (G1, S3); N4J-GDS 1.5e+04 |
| S5a4 | hub-100000 | N4J-GDS | M2 | - | lag_max_ms | ms | N4J-CY - (not measured in G1); N4J-GDS 94.4 |
| S5a4 | hub-100000 | N4J-GDS | M2 | - | lag_p50_ms | ms | N4J-CY - (not measured in G1); N4J-GDS 44.6 |
| S5a4 | hub-100000 | N4J-GDS | M2 | - | lag_p95_ms | ms | N4J-CY - (not measured in G1); N4J-GDS 78.3 |
| S5a4 | hub-100000 | N4J-GDS | M2 | - | lag_p99_ms | ms | N4J-CY - (not measured in G1); N4J-GDS 90.1 |
| S5a4 | hub-100000 | N4J-GDS | M2 | - | stack_cores_mean | cores | N4J-CY 0.015 (G1, S3); N4J-GDS 2.07 |
| S5a4 | hub-100000 | N4J-GDS | M2 | - | stack_cpu_s_per_ok | CPU s/request | N4J-CY 0.000686 (G1, S3); N4J-GDS 0.00325 |
| S5a4 | hub-100000 | N4J-GDS | M2 | - | stack_total_steady_bytes | bytes | N4J-CY 2.84e+09 (G1, S3); N4J-GDS 2.9e+09 |
| S5a4 | hub-100000 | N4J-GDS | M2 | - | stale_share | % | N4J-CY 0 (G1, S3); N4J-GDS 0.142 |
| S5a4 | hub-100000 | N4J-GDS | M2 | - | throughput_ok_per_s | requests/s | N4J-CY 21.6 (G1, S3); N4J-GDS 629 |
| S5a4 | hub-100000 | N4J-GDS | M2 | Q+l | latency_p50_us | µs | N4J-CY 304 (G1, S3); N4J-GDS 174 |
| S5a4 | hub-100000 | N4J-GDS | M2 | Q+l | latency_p95_us | µs | N4J-CY 531 (G1, S3); N4J-GDS 359 |
| S5a4 | hub-100000 | N4J-GDS | M2 | Q+l | latency_p99_us | µs | N4J-CY 862 (G1, S3); N4J-GDS 489 |
| S5a4 | hub-100000 | N4J-GDS | M2 | Q+s | latency_p50_us | µs | N4J-CY 272 (G1, S3); N4J-GDS 172 |
| S5a4 | hub-100000 | N4J-GDS | M2 | Q+s | latency_p95_us | µs | N4J-CY 514 (G1, S3); N4J-GDS 354 |
| S5a4 | hub-100000 | N4J-GDS | M2 | Q+s | latency_p99_us | µs | N4J-CY 637 (G1, S3); N4J-GDS 494 |
| S5a4 | hub-100000 | N4J-GDS | M2 | Q-br | latency_p50_us | µs | N4J-CY 218 (G1, S3); N4J-GDS 174 |
| S5a4 | hub-100000 | N4J-GDS | M2 | Q-br | latency_p95_us | µs | N4J-CY 468 (G1, S3); N4J-GDS 360 |
| S5a4 | hub-100000 | N4J-GDS | M2 | Q-br | latency_p99_us | µs | N4J-CY 468 (G1, S3); N4J-GDS 523 |
| S5a4 | hub-100000 | N4J-GDS | M2 | Q-l>s | latency_p50_us | µs | N4J-CY 243 (G1, S3); N4J-GDS 172 |
| S5a4 | hub-100000 | N4J-GDS | M2 | Q-l>s | latency_p95_us | µs | N4J-CY 519 (G1, S3); N4J-GDS 368 |
| S5a4 | hub-100000 | N4J-GDS | M2 | Q-l>s | latency_p99_us | µs | N4J-CY 1.14e+03 (G1, S3); N4J-GDS 509 |
| S5a4 | hub-100000 | N4J-GDS | M2 | Q-s>l | latency_p50_us | µs | N4J-CY 206 (G1, S3); N4J-GDS 170 |
| S5a4 | hub-100000 | N4J-GDS | M2 | Q-s>l | latency_p95_us | µs | N4J-CY 444 (G1, S3); N4J-GDS 352 |
| S5a4 | hub-100000 | N4J-GDS | M2 | Q-s>l | latency_p99_us | µs | N4J-CY 478 (G1, S3); N4J-GDS 482 |
| S5a4 | hub-100000 | N4J-GDS | M2 | update | latency_p50_us | µs | N4J-CY 3.38e+03 (G1, S3); N4J-GDS 5.03e+03 |
| S5a4 | hub-100000 | N4J-GDS | M2 | update | latency_p95_us | µs | N4J-CY 4.42e+03 (G1, S3); N4J-GDS 1.33e+04 |
| S5a4 | hub-100000 | N4J-GDS | M2 | update | latency_p99_us | µs | N4J-CY 4.8e+03 (G1, S3); N4J-GDS 1.95e+04 |
| S5a4 | hub-100000 | N4J-GDS | R16 | - | stack_cores_mean | cores | N4J-CY 6.31 (G1, S3); N4J-GDS 6.67 |
| S5a4 | hub-100000 | N4J-GDS | R16 | - | stack_cpu_s_per_ok | CPU s/request | N4J-CY 0.000146 (G1, S3); N4J-GDS 0.000213 |
| S5a4 | hub-100000 | N4J-GDS | R16 | - | stack_total_steady_bytes | bytes | N4J-CY 2.79e+09 (G1, S3); N4J-GDS 2.84e+09 |
| S5a4 | hub-100000 | N4J-GDS | R16 | - | stale_share | % | N4J-CY 0 (G1, S3); N4J-GDS 0 |
| S5a4 | hub-100000 | N4J-GDS | R16 | - | throughput_ok_per_s | requests/s | N4J-CY 4.19e+04 (G1, S3); N4J-GDS 3.1e+04 |
| S5a4 | hub-100000 | N4J-GDS | R16 | Q+l | latency_p50_us | µs | N4J-CY 328 (G1, S3); N4J-GDS 308 |
| S5a4 | hub-100000 | N4J-GDS | R16 | Q+l | latency_p95_us | µs | N4J-CY 770 (G1, S3); N4J-GDS 1.05e+03 |
| S5a4 | hub-100000 | N4J-GDS | R16 | Q+l | latency_p99_us | µs | N4J-CY 1.66e+03 (G1, S3); N4J-GDS 2.75e+03 |
| S5a4 | hub-100000 | N4J-GDS | R16 | Q+s | latency_p50_us | µs | N4J-CY 310 (G1, S3); N4J-GDS 308 |
| S5a4 | hub-100000 | N4J-GDS | R16 | Q+s | latency_p95_us | µs | N4J-CY 728 (G1, S3); N4J-GDS 1.05e+03 |
| S5a4 | hub-100000 | N4J-GDS | R16 | Q+s | latency_p99_us | µs | N4J-CY 1.62e+03 (G1, S3); N4J-GDS 2.82e+03 |
| S5a4 | hub-100000 | N4J-GDS | R16 | Q-l>s | latency_p50_us | µs | N4J-CY 278 (G1, S3); N4J-GDS 308 |
| S5a4 | hub-100000 | N4J-GDS | R16 | Q-l>s | latency_p95_us | µs | N4J-CY 638 (G1, S3); N4J-GDS 1.05e+03 |
| S5a4 | hub-100000 | N4J-GDS | R16 | Q-l>s | latency_p99_us | µs | N4J-CY 1.47e+03 (G1, S3); N4J-GDS 2.89e+03 |
| S5a4 | hub-100000 | N4J-GDS | R16 | Q-s>l | latency_p50_us | µs | N4J-CY 276 (G1, S3); N4J-GDS 308 |
| S5a4 | hub-100000 | N4J-GDS | R16 | Q-s>l | latency_p95_us | µs | N4J-CY 630 (G1, S3); N4J-GDS 1.04e+03 |
| S5a4 | hub-100000 | N4J-GDS | R16 | Q-s>l | latency_p99_us | µs | N4J-CY 1.48e+03 (G1, S3); N4J-GDS 2.8e+03 |
| S5a4 | hub-100000 | N4J-GDS | observation | - | stack_total_peak_bytes | bytes | N4J-CY 2.88e+09 (G1, S3); N4J-GDS 2.93e+09 |
| S5a4 | sparse-d4-100000 | PGK-F | L | - | stack_cores_mean | cores | PG-CTE - (not measured in G1); PGK-F 0.164 |
| S5a4 | sparse-d4-100000 | PGK-F | L | - | stack_cpu_s_per_ok | CPU s/request | PG-CTE - (not measured in G1); PGK-F 3.95e-05 |
| S5a4 | sparse-d4-100000 | PGK-F | L | - | stack_total_steady_bytes | bytes | PG-CTE - (not measured in G1); PGK-F 3.39e+08 |
| S5a4 | sparse-d4-100000 | PGK-F | L | - | stale_share | % | PG-CTE - (not measured in G1); PGK-F 0 |
| S5a4 | sparse-d4-100000 | PGK-F | L | - | throughput_ok_per_s | requests/s | PG-CTE - (not measured in G1); PGK-F 4.15e+03 |
| S5a4 | sparse-d4-100000 | PGK-F | L | Q+l | latency_p50_us | µs | PG-CTE - (not measured in G1); PGK-F 67 |
| S5a4 | sparse-d4-100000 | PGK-F | L | Q+l | latency_p95_us | µs | PG-CTE - (not measured in G1); PGK-F 99 |
| S5a4 | sparse-d4-100000 | PGK-F | L | Q+l | latency_p99_us | µs | PG-CTE - (not measured in G1); PGK-F 117 |
| S5a4 | sparse-d4-100000 | PGK-F | L | Q+s | latency_p50_us | µs | PG-CTE - (not measured in G1); PGK-F 67 |
| S5a4 | sparse-d4-100000 | PGK-F | L | Q+s | latency_p95_us | µs | PG-CTE - (not measured in G1); PGK-F 99 |
| S5a4 | sparse-d4-100000 | PGK-F | L | Q+s | latency_p99_us | µs | PG-CTE - (not measured in G1); PGK-F 116 |
| S5a4 | sparse-d4-100000 | PGK-F | L | Q-l>s | latency_p50_us | µs | PG-CTE - (not measured in G1); PGK-F 66 |
| S5a4 | sparse-d4-100000 | PGK-F | L | Q-l>s | latency_p95_us | µs | PG-CTE - (not measured in G1); PGK-F 98 |
| S5a4 | sparse-d4-100000 | PGK-F | L | Q-l>s | latency_p99_us | µs | PG-CTE - (not measured in G1); PGK-F 116 |
| S5a4 | sparse-d4-100000 | PGK-F | L | Q-s>l | latency_p50_us | µs | PG-CTE - (not measured in G1); PGK-F 66 |
| S5a4 | sparse-d4-100000 | PGK-F | L | Q-s>l | latency_p95_us | µs | PG-CTE - (not measured in G1); PGK-F 98 |
| S5a4 | sparse-d4-100000 | PGK-F | L | Q-s>l | latency_p99_us | µs | PG-CTE - (not measured in G1); PGK-F 116 |
| S5a4 | sparse-d4-100000 | PGK-F | M1 | - | lag_max_ms | ms | PG-CTE - (not measured in G1); PGK-F 54.6 |
| S5a4 | sparse-d4-100000 | PGK-F | M1 | - | lag_p50_ms | ms | PG-CTE - (not measured in G1); PGK-F 15.7 |
| S5a4 | sparse-d4-100000 | PGK-F | M1 | - | lag_p95_ms | ms | PG-CTE - (not measured in G1); PGK-F 37.7 |
| S5a4 | sparse-d4-100000 | PGK-F | M1 | - | lag_p99_ms | ms | PG-CTE - (not measured in G1); PGK-F 44 |
| S5a4 | sparse-d4-100000 | PGK-F | M1 | - | stack_cores_mean | cores | PG-CTE 1.07 (G1, S3); PGK-F 0.195 |
| S5a4 | sparse-d4-100000 | PGK-F | M1 | - | stack_cpu_s_per_ok | CPU s/request | PG-CTE 0.0708 (G1, S3); PGK-F 4.64e-05 |
| S5a4 | sparse-d4-100000 | PGK-F | M1 | - | stack_total_steady_bytes | bytes | PG-CTE 3.41e+09 (G1, S3); PGK-F 5.32e+08 |
| S5a4 | sparse-d4-100000 | PGK-F | M1 | - | stale_share | % | PG-CTE 0 (G1, S3); PGK-F 0.0773 |
| S5a4 | sparse-d4-100000 | PGK-F | M1 | - | throughput_ok_per_s | requests/s | PG-CTE 14.9 (G1, S3); PGK-F 4.16e+03 |
| S5a4 | sparse-d4-100000 | PGK-F | M1 | Q+l | latency_p50_us | µs | PG-CTE 1.34e+05 (G1, S3); PGK-F 60 |
| S5a4 | sparse-d4-100000 | PGK-F | M1 | Q+l | latency_p95_us | µs | PG-CTE 2.5e+05 (G1, S3); PGK-F 88 |
| S5a4 | sparse-d4-100000 | PGK-F | M1 | Q+l | latency_p99_us | µs | PG-CTE 2.67e+05 (G1, S3); PGK-F 108 |
| S5a4 | sparse-d4-100000 | PGK-F | M1 | Q+s | latency_p50_us | µs | PG-CTE 451 (G1, S3); PGK-F 60 |
| S5a4 | sparse-d4-100000 | PGK-F | M1 | Q+s | latency_p95_us | µs | PG-CTE 1.18e+03 (G1, S3); PGK-F 88 |
| S5a4 | sparse-d4-100000 | PGK-F | M1 | Q+s | latency_p99_us | µs | PG-CTE 1.84e+03 (G1, S3); PGK-F 108 |
| S5a4 | sparse-d4-100000 | PGK-F | M1 | Q-br | latency_p50_us | µs | PG-CTE - (not measured in G1); PGK-F 57 |
| S5a4 | sparse-d4-100000 | PGK-F | M1 | Q-br | latency_p95_us | µs | PG-CTE - (not measured in G1); PGK-F 87 |
| S5a4 | sparse-d4-100000 | PGK-F | M1 | Q-br | latency_p99_us | µs | PG-CTE - (not measured in G1); PGK-F 106 |
| S5a4 | sparse-d4-100000 | PGK-F | M1 | Q-l>s | latency_p50_us | µs | PG-CTE 2.87e+05 (G1, S3); PGK-F 59 |
| S5a4 | sparse-d4-100000 | PGK-F | M1 | Q-l>s | latency_p95_us | µs | PG-CTE 3.3e+05 (G1, S3); PGK-F 88 |
| S5a4 | sparse-d4-100000 | PGK-F | M1 | Q-l>s | latency_p99_us | µs | PG-CTE 3.38e+05 (G1, S3); PGK-F 107 |
| S5a4 | sparse-d4-100000 | PGK-F | M1 | Q-s>l | latency_p50_us | µs | PG-CTE 248 (G1, S3); PGK-F 59 |
| S5a4 | sparse-d4-100000 | PGK-F | M1 | Q-s>l | latency_p95_us | µs | PG-CTE 538 (G1, S3); PGK-F 88 |
| S5a4 | sparse-d4-100000 | PGK-F | M1 | Q-s>l | latency_p99_us | µs | PG-CTE 608 (G1, S3); PGK-F 108 |
| S5a4 | sparse-d4-100000 | PGK-F | M1 | update | latency_p50_us | µs | PG-CTE 3.52e+03 (G1, S3); PGK-F 3.59e+03 |
| S5a4 | sparse-d4-100000 | PGK-F | M1 | update | latency_p95_us | µs | PG-CTE 4.88e+03 (G1, S3); PGK-F 8.48e+03 |
| S5a4 | sparse-d4-100000 | PGK-F | M1 | update | latency_p99_us | µs | PG-CTE 4.88e+03 (G1, S3); PGK-F 1.2e+04 |
| S5a4 | sparse-d4-100000 | PGK-F | M2 | - | lag_max_ms | ms | PG-CTE - (not measured in G1); PGK-F 58.1 |
| S5a4 | sparse-d4-100000 | PGK-F | M2 | - | lag_p50_ms | ms | PG-CTE - (not measured in G1); PGK-F 25.1 |
| S5a4 | sparse-d4-100000 | PGK-F | M2 | - | lag_p95_ms | ms | PG-CTE - (not measured in G1); PGK-F 53.5 |
| S5a4 | sparse-d4-100000 | PGK-F | M2 | - | lag_p99_ms | ms | PG-CTE - (not measured in G1); PGK-F 56.5 |
| S5a4 | sparse-d4-100000 | PGK-F | M2 | - | stack_cores_mean | cores | PG-CTE 1 (G1, S3); PGK-F 0.0679 |
| S5a4 | sparse-d4-100000 | PGK-F | M2 | - | stack_cpu_s_per_ok | CPU s/request | PG-CTE 0.0378 (G1, S3); PGK-F 0.000107 |
| S5a4 | sparse-d4-100000 | PGK-F | M2 | - | stack_total_steady_bytes | bytes | PG-CTE 3.52e+09 (G1, S3); PGK-F 5.22e+08 |
| S5a4 | sparse-d4-100000 | PGK-F | M2 | - | stale_share | % | PG-CTE 0 (G1, S3); PGK-F 0.0474 |
| S5a4 | sparse-d4-100000 | PGK-F | M2 | - | throughput_ok_per_s | requests/s | PG-CTE 26.2 (G1, S3); PGK-F 626 |
| S5a4 | sparse-d4-100000 | PGK-F | M2 | Q+l | latency_p50_us | µs | PG-CTE 1.09e+05 (G1, S3); PGK-F 80 |
| S5a4 | sparse-d4-100000 | PGK-F | M2 | Q+l | latency_p95_us | µs | PG-CTE 2.18e+05 (G1, S3); PGK-F 108 |
| S5a4 | sparse-d4-100000 | PGK-F | M2 | Q+l | latency_p99_us | µs | PG-CTE 2.55e+05 (G1, S3); PGK-F 129 |
| S5a4 | sparse-d4-100000 | PGK-F | M2 | Q+s | latency_p50_us | µs | PG-CTE 515 (G1, S3); PGK-F 80 |
| S5a4 | sparse-d4-100000 | PGK-F | M2 | Q+s | latency_p95_us | µs | PG-CTE 1.33e+03 (G1, S3); PGK-F 108 |
| S5a4 | sparse-d4-100000 | PGK-F | M2 | Q+s | latency_p99_us | µs | PG-CTE 2.92e+03 (G1, S3); PGK-F 129 |
| S5a4 | sparse-d4-100000 | PGK-F | M2 | Q-br | latency_p50_us | µs | PG-CTE 596 (G1, S3); PGK-F 79 |
| S5a4 | sparse-d4-100000 | PGK-F | M2 | Q-br | latency_p95_us | µs | PG-CTE 3.3e+05 (G1, S3); PGK-F 110 |
| S5a4 | sparse-d4-100000 | PGK-F | M2 | Q-br | latency_p99_us | µs | PG-CTE 3.51e+05 (G1, S3); PGK-F 129 |
| S5a4 | sparse-d4-100000 | PGK-F | M2 | Q-l>s | latency_p50_us | µs | PG-CTE 2.37e+05 (G1, S3); PGK-F 79 |
| S5a4 | sparse-d4-100000 | PGK-F | M2 | Q-l>s | latency_p95_us | µs | PG-CTE 3.32e+05 (G1, S3); PGK-F 106 |
| S5a4 | sparse-d4-100000 | PGK-F | M2 | Q-l>s | latency_p99_us | µs | PG-CTE 3.5e+05 (G1, S3); PGK-F 128 |
| S5a4 | sparse-d4-100000 | PGK-F | M2 | Q-s>l | latency_p50_us | µs | PG-CTE 286 (G1, S3); PGK-F 80 |
| S5a4 | sparse-d4-100000 | PGK-F | M2 | Q-s>l | latency_p95_us | µs | PG-CTE 504 (G1, S3); PGK-F 108 |
| S5a4 | sparse-d4-100000 | PGK-F | M2 | Q-s>l | latency_p99_us | µs | PG-CTE 530 (G1, S3); PGK-F 128 |
| S5a4 | sparse-d4-100000 | PGK-F | M2 | update | latency_p50_us | µs | PG-CTE 3.2e+03 (G1, S3); PGK-F 4.72e+03 |
| S5a4 | sparse-d4-100000 | PGK-F | M2 | update | latency_p95_us | µs | PG-CTE 3.77e+03 (G1, S3); PGK-F 1.21e+04 |
| S5a4 | sparse-d4-100000 | PGK-F | M2 | update | latency_p99_us | µs | PG-CTE 5.36e+03 (G1, S3); PGK-F 1.75e+04 |
| S5a4 | sparse-d4-100000 | PGK-F | R16 | - | stack_cores_mean | cores | PG-CTE 7.75 (G1, S3); PGK-F 4.73 |
| S5a4 | sparse-d4-100000 | PGK-F | R16 | - | stack_cpu_s_per_ok | CPU s/request | PG-CTE 0.105 (G1, S3); PGK-F 4.52e-05 |
| S5a4 | sparse-d4-100000 | PGK-F | R16 | - | stack_total_steady_bytes | bytes | PG-CTE 9.11e+08 (G1, S3); PGK-F 3.26e+08 |
| S5a4 | sparse-d4-100000 | PGK-F | R16 | - | stale_share | % | PG-CTE 0 (G1, S3); PGK-F 0 |
| S5a4 | sparse-d4-100000 | PGK-F | R16 | - | throughput_ok_per_s | requests/s | PG-CTE 72 (G1, S3); PGK-F 1.03e+05 |
| S5a4 | sparse-d4-100000 | PGK-F | R16 | Q+l | latency_p50_us | µs | PG-CTE 3.35e+05 (G1, S3); PGK-F 149 |
| S5a4 | sparse-d4-100000 | PGK-F | R16 | Q+l | latency_p95_us | µs | PG-CTE 7.15e+05 (G1, S3); PGK-F 248 |
| S5a4 | sparse-d4-100000 | PGK-F | R16 | Q+l | latency_p99_us | µs | PG-CTE 8.15e+05 (G1, S3); PGK-F 311 |
| S5a4 | sparse-d4-100000 | PGK-F | R16 | Q+s | latency_p50_us | µs | PG-CTE 606 (G1, S3); PGK-F 149 |
| S5a4 | sparse-d4-100000 | PGK-F | R16 | Q+s | latency_p95_us | µs | PG-CTE 1.46e+04 (G1, S3); PGK-F 248 |
| S5a4 | sparse-d4-100000 | PGK-F | R16 | Q+s | latency_p99_us | µs | PG-CTE 2.16e+04 (G1, S3); PGK-F 310 |
| S5a4 | sparse-d4-100000 | PGK-F | R16 | Q-l>s | latency_p50_us | µs | PG-CTE 8.14e+05 (G1, S3); PGK-F 148 |
| S5a4 | sparse-d4-100000 | PGK-F | R16 | Q-l>s | latency_p95_us | µs | PG-CTE 8.68e+05 (G1, S3); PGK-F 248 |
| S5a4 | sparse-d4-100000 | PGK-F | R16 | Q-l>s | latency_p99_us | µs | PG-CTE 8.85e+05 (G1, S3); PGK-F 309 |
| S5a4 | sparse-d4-100000 | PGK-F | R16 | Q-s>l | latency_p50_us | µs | PG-CTE 123 (G1, S3); PGK-F 148 |
| S5a4 | sparse-d4-100000 | PGK-F | R16 | Q-s>l | latency_p95_us | µs | PG-CTE 1.57e+04 (G1, S3); PGK-F 247 |
| S5a4 | sparse-d4-100000 | PGK-F | R16 | Q-s>l | latency_p99_us | µs | PG-CTE 2.39e+04 (G1, S3); PGK-F 310 |
| S5a4 | sparse-d4-100000 | PGK-F | observation | - | stack_total_peak_bytes | bytes | PG-CTE 4.39e+09 (G1, S3); PGK-F 5.48e+08 |
| S5a4 | sparse-d4-100000 | N4J-GDS | L | - | stack_cores_mean | cores | N4J-CY - (not measured in G1); N4J-GDS 3.03 |
| S5a4 | sparse-d4-100000 | N4J-GDS | L | - | stack_cpu_s_per_ok | CPU s/request | N4J-CY - (not measured in G1); N4J-GDS 0.000729 |
| S5a4 | sparse-d4-100000 | N4J-GDS | L | - | stack_total_steady_bytes | bytes | N4J-CY - (not measured in G1); N4J-GDS 2.89e+09 |
| S5a4 | sparse-d4-100000 | N4J-GDS | L | - | stale_share | % | N4J-CY - (not measured in G1); N4J-GDS 0 |
| S5a4 | sparse-d4-100000 | N4J-GDS | L | - | throughput_ok_per_s | requests/s | N4J-CY - (not measured in G1); N4J-GDS 4.15e+03 |
| S5a4 | sparse-d4-100000 | N4J-GDS | L | Q+l | latency_p50_us | µs | N4J-CY - (not measured in G1); N4J-GDS 178 |
| S5a4 | sparse-d4-100000 | N4J-GDS | L | Q+l | latency_p95_us | µs | N4J-CY - (not measured in G1); N4J-GDS 306 |
| S5a4 | sparse-d4-100000 | N4J-GDS | L | Q+l | latency_p99_us | µs | N4J-CY - (not measured in G1); N4J-GDS 807 |
| S5a4 | sparse-d4-100000 | N4J-GDS | L | Q+s | latency_p50_us | µs | N4J-CY - (not measured in G1); N4J-GDS 178 |
| S5a4 | sparse-d4-100000 | N4J-GDS | L | Q+s | latency_p95_us | µs | N4J-CY - (not measured in G1); N4J-GDS 307 |
| S5a4 | sparse-d4-100000 | N4J-GDS | L | Q+s | latency_p99_us | µs | N4J-CY - (not measured in G1); N4J-GDS 802 |
| S5a4 | sparse-d4-100000 | N4J-GDS | L | Q-l>s | latency_p50_us | µs | N4J-CY - (not measured in G1); N4J-GDS 178 |
| S5a4 | sparse-d4-100000 | N4J-GDS | L | Q-l>s | latency_p95_us | µs | N4J-CY - (not measured in G1); N4J-GDS 306 |
| S5a4 | sparse-d4-100000 | N4J-GDS | L | Q-l>s | latency_p99_us | µs | N4J-CY - (not measured in G1); N4J-GDS 803 |
| S5a4 | sparse-d4-100000 | N4J-GDS | L | Q-s>l | latency_p50_us | µs | N4J-CY - (not measured in G1); N4J-GDS 177 |
| S5a4 | sparse-d4-100000 | N4J-GDS | L | Q-s>l | latency_p95_us | µs | N4J-CY - (not measured in G1); N4J-GDS 306 |
| S5a4 | sparse-d4-100000 | N4J-GDS | L | Q-s>l | latency_p99_us | µs | N4J-CY - (not measured in G1); N4J-GDS 787 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M1 | - | lag_max_ms | ms | N4J-CY - (not measured in G1); N4J-GDS 94.5 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M1 | - | lag_p50_ms | ms | N4J-CY - (not measured in G1); N4J-GDS 37.3 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M1 | - | lag_p95_ms | ms | N4J-CY - (not measured in G1); N4J-GDS 68.7 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M1 | - | lag_p99_ms | ms | N4J-CY - (not measured in G1); N4J-GDS 94.5 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M1 | - | stack_cores_mean | cores | N4J-CY 0.0111 (G1, S3); N4J-GDS 2.77 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M1 | - | stack_cpu_s_per_ok | CPU s/request | N4J-CY 0.000733 (G1, S3); N4J-GDS 0.00066 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M1 | - | stack_total_steady_bytes | bytes | N4J-CY 2.83e+09 (G1, S3); N4J-GDS 2.87e+09 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M1 | - | stale_share | % | N4J-CY 0 (G1, S3); N4J-GDS 0.191 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M1 | - | throughput_ok_per_s | requests/s | N4J-CY 14.9 (G1, S3); N4J-GDS 4.16e+03 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M1 | Q+l | latency_p50_us | µs | N4J-CY 380 (G1, S3); N4J-GDS 154 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M1 | Q+l | latency_p95_us | µs | N4J-CY 668 (G1, S3); N4J-GDS 502 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M1 | Q+l | latency_p99_us | µs | N4J-CY 886 (G1, S3); N4J-GDS 2.15e+03 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M1 | Q+s | latency_p50_us | µs | N4J-CY 236 (G1, S3); N4J-GDS 154 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M1 | Q+s | latency_p95_us | µs | N4J-CY 502 (G1, S3); N4J-GDS 497 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M1 | Q+s | latency_p99_us | µs | N4J-CY 603 (G1, S3); N4J-GDS 2.17e+03 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M1 | Q-br | latency_p50_us | µs | N4J-CY - (not measured in G1); N4J-GDS 153 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M1 | Q-br | latency_p95_us | µs | N4J-CY - (not measured in G1); N4J-GDS 487 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M1 | Q-br | latency_p99_us | µs | N4J-CY - (not measured in G1); N4J-GDS 1.94e+03 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M1 | Q-l>s | latency_p50_us | µs | N4J-CY 233 (G1, S3); N4J-GDS 154 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M1 | Q-l>s | latency_p95_us | µs | N4J-CY 510 (G1, S3); N4J-GDS 517 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M1 | Q-l>s | latency_p99_us | µs | N4J-CY 634 (G1, S3); N4J-GDS 2.1e+03 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M1 | Q-s>l | latency_p50_us | µs | N4J-CY 310 (G1, S3); N4J-GDS 155 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M1 | Q-s>l | latency_p95_us | µs | N4J-CY 565 (G1, S3); N4J-GDS 498 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M1 | Q-s>l | latency_p99_us | µs | N4J-CY 712 (G1, S3); N4J-GDS 1.96e+03 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M1 | update | latency_p50_us | µs | N4J-CY 3.66e+03 (G1, S3); N4J-GDS 4.18e+03 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M1 | update | latency_p95_us | µs | N4J-CY 4.96e+03 (G1, S3); N4J-GDS 9.75e+03 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M1 | update | latency_p99_us | µs | N4J-CY 4.96e+03 (G1, S3); N4J-GDS 1.57e+04 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M2 | - | lag_max_ms | ms | N4J-CY - (not measured in G1); N4J-GDS 111 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M2 | - | lag_p50_ms | ms | N4J-CY - (not measured in G1); N4J-GDS 49.3 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M2 | - | lag_p95_ms | ms | N4J-CY - (not measured in G1); N4J-GDS 82.5 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M2 | - | lag_p99_ms | ms | N4J-CY - (not measured in G1); N4J-GDS 101 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M2 | - | stack_cores_mean | cores | N4J-CY 0.0141 (G1, S3); N4J-GDS 1.57 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M2 | - | stack_cpu_s_per_ok | CPU s/request | N4J-CY 0.000531 (G1, S3); N4J-GDS 0.00248 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M2 | - | stack_total_steady_bytes | bytes | N4J-CY 2.83e+09 (G1, S3); N4J-GDS 2.89e+09 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M2 | - | stale_share | % | N4J-CY 0 (G1, S3); N4J-GDS 0.0869 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M2 | - | throughput_ok_per_s | requests/s | N4J-CY 26.2 (G1, S3); N4J-GDS 626 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M2 | Q+l | latency_p50_us | µs | N4J-CY 390 (G1, S3); N4J-GDS 146 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M2 | Q+l | latency_p95_us | µs | N4J-CY 612 (G1, S3); N4J-GDS 328 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M2 | Q+l | latency_p99_us | µs | N4J-CY 763 (G1, S3); N4J-GDS 460 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M2 | Q+s | latency_p50_us | µs | N4J-CY 214 (G1, S3); N4J-GDS 146 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M2 | Q+s | latency_p95_us | µs | N4J-CY 442 (G1, S3); N4J-GDS 316 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M2 | Q+s | latency_p99_us | µs | N4J-CY 540 (G1, S3); N4J-GDS 446 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M2 | Q-br | latency_p50_us | µs | N4J-CY 218 (G1, S3); N4J-GDS 146 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M2 | Q-br | latency_p95_us | µs | N4J-CY 437 (G1, S3); N4J-GDS 322 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M2 | Q-br | latency_p99_us | µs | N4J-CY 457 (G1, S3); N4J-GDS 421 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M2 | Q-l>s | latency_p50_us | µs | N4J-CY 208 (G1, S3); N4J-GDS 144 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M2 | Q-l>s | latency_p95_us | µs | N4J-CY 432 (G1, S3); N4J-GDS 317 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M2 | Q-l>s | latency_p99_us | µs | N4J-CY 596 (G1, S3); N4J-GDS 438 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M2 | Q-s>l | latency_p50_us | µs | N4J-CY 208 (G1, S3); N4J-GDS 146 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M2 | Q-s>l | latency_p95_us | µs | N4J-CY 474 (G1, S3); N4J-GDS 318 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M2 | Q-s>l | latency_p99_us | µs | N4J-CY 508 (G1, S3); N4J-GDS 466 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M2 | update | latency_p50_us | µs | N4J-CY 3.24e+03 (G1, S3); N4J-GDS 4.95e+03 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M2 | update | latency_p95_us | µs | N4J-CY 3.88e+03 (G1, S3); N4J-GDS 1.3e+04 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M2 | update | latency_p99_us | µs | N4J-CY 5.27e+03 (G1, S3); N4J-GDS 1.93e+04 |
| S5a4 | sparse-d4-100000 | N4J-GDS | R16 | - | stack_cores_mean | cores | N4J-CY 6.34 (G1, S3); N4J-GDS 6.64 |
| S5a4 | sparse-d4-100000 | N4J-GDS | R16 | - | stack_cpu_s_per_ok | CPU s/request | N4J-CY 0.000147 (G1, S3); N4J-GDS 0.000207 |
| S5a4 | sparse-d4-100000 | N4J-GDS | R16 | - | stack_total_steady_bytes | bytes | N4J-CY 2.79e+09 (G1, S3); N4J-GDS 2.83e+09 |
| S5a4 | sparse-d4-100000 | N4J-GDS | R16 | - | stale_share | % | N4J-CY 0 (G1, S3); N4J-GDS 0 |
| S5a4 | sparse-d4-100000 | N4J-GDS | R16 | - | throughput_ok_per_s | requests/s | N4J-CY 4.16e+04 (G1, S3); N4J-GDS 3.16e+04 |
| S5a4 | sparse-d4-100000 | N4J-GDS | R16 | Q+l | latency_p50_us | µs | N4J-CY 460 (G1, S3); N4J-GDS 302 |
| S5a4 | sparse-d4-100000 | N4J-GDS | R16 | Q+l | latency_p95_us | µs | N4J-CY 934 (G1, S3); N4J-GDS 1.04e+03 |
| S5a4 | sparse-d4-100000 | N4J-GDS | R16 | Q+l | latency_p99_us | µs | N4J-CY 2.2e+03 (G1, S3); N4J-GDS 2.7e+03 |
| S5a4 | sparse-d4-100000 | N4J-GDS | R16 | Q+s | latency_p50_us | µs | N4J-CY 258 (G1, S3); N4J-GDS 302 |
| S5a4 | sparse-d4-100000 | N4J-GDS | R16 | Q+s | latency_p95_us | µs | N4J-CY 652 (G1, S3); N4J-GDS 1.03e+03 |
| S5a4 | sparse-d4-100000 | N4J-GDS | R16 | Q+s | latency_p99_us | µs | N4J-CY 1.69e+03 (G1, S3); N4J-GDS 2.72e+03 |
| S5a4 | sparse-d4-100000 | N4J-GDS | R16 | Q-l>s | latency_p50_us | µs | N4J-CY 256 (G1, S3); N4J-GDS 302 |
| S5a4 | sparse-d4-100000 | N4J-GDS | R16 | Q-l>s | latency_p95_us | µs | N4J-CY 641 (G1, S3); N4J-GDS 1.03e+03 |
| S5a4 | sparse-d4-100000 | N4J-GDS | R16 | Q-l>s | latency_p99_us | µs | N4J-CY 1.71e+03 (G1, S3); N4J-GDS 2.77e+03 |
| S5a4 | sparse-d4-100000 | N4J-GDS | R16 | Q-s>l | latency_p50_us | µs | N4J-CY 256 (G1, S3); N4J-GDS 300 |
| S5a4 | sparse-d4-100000 | N4J-GDS | R16 | Q-s>l | latency_p95_us | µs | N4J-CY 644 (G1, S3); N4J-GDS 1.02e+03 |
| S5a4 | sparse-d4-100000 | N4J-GDS | R16 | Q-s>l | latency_p99_us | µs | N4J-CY 1.7e+03 (G1, S3); N4J-GDS 2.78e+03 |
| S5a4 | sparse-d4-100000 | N4J-GDS | observation | - | stack_total_peak_bytes | bytes | N4J-CY 2.87e+09 (G1, S3); N4J-GDS 2.92e+09 |

## 8. Operating ranges

The counts below are observations within the measured scope, never general rules.
- No statement of the campaign prefers an arm (section 1.2), so no range is claimed in which one
  approach is better overall.
- The table counts, per dataset and arm pair, the classified cells that favour each side. It is a
  count of cells, not an average, and it carries no claim.

<!-- table ranges, generated: do not edit -->
| Block | Dataset | Arm X | Reference Y | Cells favouring X | Cells favouring Y | Level | Inconclusive |
| --- | --- | --- | --- | --- | --- | --- | --- |
| G1 | fragmented-100000 | N4J-CY | K-CF-D | 15 | 54 | 11 | 13 |
| G1 | fragmented-100000 | PG-BFS | K-CF-D | 5 | 23 | 2 | 2 |
| G1 | fragmented-100000 | PG-CTE | K-CF-D | 15 | 39 | 5 | 24 |
| G1 | hub-100000 | N4J-CY | K-CF-D | 7 | 77 | 7 | 12 |
| G1 | hub-100000 | PG-BFS | K-CF-D | 0 | 35 | 2 | 2 |
| G1 | hub-100000 | PG-CTE | K-CF-D | 0 | 52 | 4 | 15 |
| G1 | hub-1000000 | PG-BFS | K-CF-D | 0 | 32 | 0 | 0 |
| G1 | hub-1000000 | PG-CTE | K-CF-D | 3 | 42 | 0 | 2 |
| G1 | ring-100000 | N4J-CY | K-CF-D | 2 | 51 | 2 | 18 |
| G1 | sparse-d16-100000 | N4J-CY | K-CF-D | 3 | 49 | 3 | 24 |
| G1 | sparse-d16-100000 | PG-BFS | K-CF-D | 0 | 22 | 1 | 1 |
| G1 | sparse-d16-100000 | PG-CTE | K-CF-D | 0 | 39 | 3 | 20 |
| G1 | sparse-d4-10000 | N4J-CY | K-CF-D | 30 | 71 | 12 | 18 |
| G1 | sparse-d4-10000 | PG-BFS | K-CF-D | 3 | 36 | 2 | 4 |
| G1 | sparse-d4-10000 | PG-CTE | K-CF-D | 8 | 69 | 18 | 4 |
| G1 | sparse-d4-100000 | N4J-CY | K-CF-D | 6 | 75 | 14 | 7 |
| G1 | sparse-d4-100000 | PG-BFS | K-CF-D | 1 | 34 | 2 | 1 |
| G1 | sparse-d4-100000 | PG-CTE | K-CF-D | 0 | 50 | 10 | 11 |
| G1 | sparse-d4-1000000 | N4J-CY | K-CF-D | 35 | 57 | 25 | 20 |
| G1 | sparse-d4-1000000 | PG-BFS | K-CF-D | 1 | 26 | 1 | 0 |
| G1 | sparse-d4-1000000 | PG-CTE | K-CF-D | 1 | 30 | 6 | 11 |
| G1-R | snap-amazon | N4J-CY | K-CF-D | 0 | 54 | 19 | 2 |
| G1-R | snap-amazon | PG-BFS | K-CF-D | 0 | 16 | 1 | 1 |
| G1-R | snap-amazon | PG-CTE | K-CF-D | 1 | 38 | 8 | 10 |
| G1-R | snap-roadpa-1m | N4J-CY | K-CF-D | 0 | 57 | 10 | 9 |
| G1-R | snap-roadpa-1m | PG-BFS | K-CF-D | 0 | 19 | 0 | 1 |
| G1-R | snap-roadpa-1m | PG-CTE | K-CF-D | 0 | 42 | 3 | 12 |
| G2 | hub-100000 | PG-CTE-U | K-CF-M | 3 | 46 | 7 | 0 |
| G2 | sparse-d4-100000 | PG-CTE-U | K-CF-M | 3 | 43 | 7 | 2 |
| G3 | hub-100000 | N4J-GDS | PGK-F | 0 | 46 | 3 | 3 |
| G3 | sparse-d4-100000 | N4J-GDS | PGK-F | 0 | 48 | 4 | 0 |
| K | hub-100000 | K-BFS-D | K-CF-D | 11 | 0 | 46 | 16 |
| K | ring-100000 | K-BFS-D | K-CF-D | 14 | 33 | 7 | 6 |
| K | sparse-d4-100000 | K-BFS-D | K-CF-D | 13 | 3 | 44 | 13 |

## 9. Limitations

**From PLAN 18.** This comparison does not show:
- performance on Linux, on server hardware, over a network, or with clustering or replication;
- Neo4j Enterprise, or any GDS edition other than the free one;
- graphs above 1M nodes, or lifecycle scenarios. The road network is an induced 1M-node subgraph
  of `roadNet-PA`;
- other graphs of the same family: a G1-R result holds for that graph;
- workloads other than Boolean pairwise connectivity;
- operational costs;
- a general ranking.

**Found during collection.**
- **PostgreSQL memory:** the method failed validation in S1, so totals are upper bounds and
  6 GB compliance is unresolved.
- **The disclosures of A6 and A7** (section 2.2).
- **Block I PGK-F and N4J-GDS times are derived steps** (section 5.1).
- **Replication slots:** a feeder bootstrap that fails leaves a replication slot behind, and
  repeated failures exhaust PostgreSQL's slots
  ([knotrel/knotrel#447](https://github.com/knotrel/knotrel/issues/447)). It was seen in a
  non-formal retest, not in a formal window.
- **Durable bulk load:** Knotrel's durable bulk load is the slowest block I load on the 1M graphs
  ([knotrel/knotrel#455](https://github.com/knotrel/knotrel/issues/455)).
- **The extended matrix (D2) is not measured,** by the maintainer's choice (section 1.3). G1 on 1M
  ring, 1M fragmented and 1M sparse-d16, and on 10k ring, hub and fragmented, has no result.
- **G1-R:** a result holds for that graph, not its family. The road network has an artificial
  boundary. The churn rule (restore) is the campaign's own choice.
- **Section 6 mechanisms are unexplained.**

## 10. Reproducing these results

This section follows PLAN section 22.

**Identities.** See section 2.1, and FREEZE.json for the configuration, product binaries and
toolchain. Analyzer: `scripts/analyze_xcomp.py`, SHA-256
`d6fc87b4fd8c37bf1fcd257771a43cf78a8c606d676d32addf9d780859eb0143` (A4; no later addendum changes
it).

**Seeds.** These are the campaign seed and the per-window order seeds. A4's seeds are the first 31
bits of SHA-256 of `"1518:<window>"`.

<!-- table seeds, generated: do not edit -->
| Window | Block | Dataset | Rounds | Seed | Source |
| --- | --- | --- | --- | --- | --- |
| f-g1-sparse-d4-10000 | G1 | sparse-d4-10000 | 6 | 1606262333 | FREEZE.json |
| f-g1-sparse-d4-100000 | G1 | sparse-d4-100000 | 6 | 1892975732 | FREEZE.json |
| f-g1-sparse-d16-100000 | G1 | sparse-d16-100000 | 6 | 1241032834 | FREEZE.json |
| f-g1-ring-100000 | G1 | ring-100000 | 6 | 1726251980 | FREEZE.json |
| f-g1-hub-100000 | G1 | hub-100000 | 6 | 1107659703 | FREEZE.json |
| f-g1-fragmented-100000 | G1 | fragmented-100000 | 6 | 1311898352 | FREEZE.json |
| f-g1-sparse-d4-1000000 | G1 | sparse-d4-1000000 | 6 | 2015953017 | FREEZE.json |
| f-g1-hub-1000000 | G1 | hub-1000000 | 6 | 243875254 | FREEZE.json |
| f-g1-r-snap-roadpa-1m | G1-R | snap-roadpa-1m | 6 | 1074217030 | FREEZE.json |
| f-g1-r-snap-webgoogle | G1-R | snap-webgoogle | 6 | 1009018222 | FREEZE.json |
| f-g1-r-snap-amazon | G1-R | snap-amazon | 6 | 1436972970 | FREEZE.json |
| f-k-sparse-d4-100000 | K | sparse-d4-100000 | 8 | 896776250 | FREEZE.json |
| f-k-ring-100000 | K | ring-100000 | 8 | 1417430504 | FREEZE.json |
| f-k-hub-100000 | K | hub-100000 | 8 | 1938248879 | FREEZE.json |
| f-g2-sparse-d4-100000 | G2 | sparse-d4-100000 | 8 | 1479656201 | FREEZE.json |
| f-g2-hub-100000 | G2 | hub-100000 | 8 | 1933468820 | FREEZE.json |
| f-g3-sparse-d4-100000-1 | G3 | sparse-d4-100000 | 4 | 434924614 | FREEZE.json |
| f-g3-sparse-d4-100000-2 | G3 | sparse-d4-100000 | 4 | 353119537 | FREEZE.json |
| f-g3-hub-100000-1 | G3 | hub-100000 | 4 | 1992669850 | FREEZE.json |
| f-g3-hub-100000-2 | G3 | hub-100000 | 4 | 1659402068 | FREEZE.json |
| f-i-rep1 | I | g1-datasets | 1 | 0 | FREEZE.json |
| f-i-rep2 | I | g1-datasets | 1 | 1 | FREEZE.json |
| f-i-rep3 | I | g1-datasets | 1 | 2 | FREEZE.json |
| f-g2-hub-100000-q4 | G2 | hub-100000 | 16 | 1688166187 | ORDER-A4.json |
| f-g3-sparse-d4-100000-q4 | G3 | sparse-d4-100000 | 16 | 532262467 | ORDER-A4.json |
| f-g3-hub-100000-q4 | G3 | hub-100000 | 16 | 424848409 | ORDER-A4.json |
| f-k-sparse-d4-100000-q4 | K | sparse-d4-100000 | 16 | 1267808758 | ORDER-A4.json |
| f-k-ring-100000-q4 | K | ring-100000 | 16 | 1465566725 | ORDER-A4.json |
| f-k-hub-100000-q4 | K | hub-100000 | 16 | 1566384614 | ORDER-A4.json |
| f-g2-sparse-d4-100000-q4 | G2 | sparse-d4-100000 | 16 | 1283354438 | ORDER-A4.json |

**Deterministic inputs.** The generated datasets and traces come from the campaign's generators
and seeds. The real-world graphs come from `scripts/xcomp_r4_rebuild.sh`, checked against
[`r4/SHA256SUMS`](../r4/SHA256SUMS). Every dataset, trace, final-state sample and pristine copy is
checked against FREEZE.json and FREEZE-ADDENDA.json by `xcomp_freeze_record.py verify --inputs
--addenda`. That check ran before every formal session.

**From a clean checkout** (PLAN 22.2 and 22.3):
1. Build the load tool at the frozen commit, and check its SHA-256.
2. Rebuild the inputs and check them.
3. Prepare the pristine copies.
4. Run one window:

       python3 scripts/run_xcomp_window.py window --spec <campaign>/specs/<window>.json

   Each session's launch script and README records its exact command.

**Re-running the analysis** (PLAN 22.4), for each session directory:

    LIFECYCLE_QUALIFICATION_ROOTS=<session> python3 -I scripts/analyze_xcomp.py --run <session> \
        --out-json <session>/analysis-a4/analysis.json --out-md <session>/analysis-a4/analysis.md

The analyses behind this report and their SHA-256 are in [`ANALYSES.json`](ANALYSES.json). Each
was produced twice, byte-identical. S2's and S3's are byte-identical to their earlier analyses.

**Regenerating this report:**

    python3 scripts/xcomp_report.py --inputs results/ext-connectivity-v1.7.0/report/ANALYSES.json \
        --root <formal evidence directory> --campaign results/ext-connectivity-v1.7.0 \
        --source results/ext-connectivity-v1.7.0/report/REPORT.src.md \
        --mechanisms results/ext-connectivity-v1.7.0/report/MECHANISMS.json \
        --out-report results/ext-connectivity-v1.7.0/report/REPORT.md \
        --out-cells results/ext-connectivity-v1.7.0/report/CELLS.md [--check]

**Evidence.** The raw evidence is on the qualification host, under
`evidence/ext-connectivity-v1.7.0-formal.noindex/`, one directory per session, each with its
session record and checksums. It will be archived in the private repository
`knotrel/knotrel-qualification-evidence` as
`ext-connectivity-v1.7.0/<campaign>/<campaign>.tar.zst`, split above 95 MB. The archive comes with
its `.tar.zst.sha256` and `.FILES.sha256`, and is verified from a fresh clone before any local
copy is removed. Removal needs the maintainer's confirmation. *Archive pending: its size and
destination are reported to the maintainer before upload.*

**What is not reproduced exactly.** Timings on another run or host are not reproduced exactly.
They are bounded by:
- independent process runs;
- balanced orders (Williams designs, ABBA quartets, rotated block I order);
- the rounds and their order-statistic intervals (96.9 % for 6, 99.2 % for 8);
- the margins of PLAN 12.2;
- the interference gate that marks an observation INVALID.

The spread over rounds is in every cell of [`CELLS.md`](CELLS.md).

**Windows behind this report:**

<!-- table windows, generated: do not edit -->
| Session | Window | Block | Dataset | Status | Formal | Use | Observations |
| --- | --- | --- | --- | --- | --- | --- | --- |
| S2 | f-g1-hub-1000000 | G1 | hub-1000000 | CONFORMING | yes | classified | 20 |
| S2 | f-g1-r-snap-amazon | G1-R | snap-amazon | CONFORMING | yes | classified | 19 |
| S2 | f-g1-r-snap-roadpa-1m | G1-R | snap-roadpa-1m | CONFORMING | yes | classified | 18 |
| S2 | f-g1-r-snap-webgoogle | G1-R | snap-webgoogle | OVER_MAXIMUM | yes | descriptive (OVER_MAXIMUM) | 20 |
| S2 | f-g1-sparse-d4-1000000 | G1 | sparse-d4-1000000 | CONFORMING | yes | classified | 18 |
| S3 | f-g1-hub-100000 | G1 | hub-100000 | CONFORMING | yes | classified | 19 |
| S3 | f-g1-ring-100000 | G1 | ring-100000 | CONFORMING | yes | classified | 20 |
| S3 | f-g1-sparse-d16-100000 | G1 | sparse-d16-100000 | CONFORMING | yes | classified | 20 |
| S3 | f-g1-sparse-d4-10000 | G1 | sparse-d4-10000 | CONFORMING | yes | classified | 20 |
| S3 | f-g1-sparse-d4-100000 | G1 | sparse-d4-100000 | CONFORMING | yes | classified | 19 |
| S4 | f-g1-fragmented-100000 | G1 | fragmented-100000 | CONFORMING | yes | classified | 18 |
| S4 | f-g2-sparse-d4-100000 | G2 | sparse-d4-100000 | CONFORMING | yes | descriptive (SUPERSEDED, addendum A4) | 8 |
| S4 | f-k-hub-100000 | K | hub-100000 | CONFORMING | yes | descriptive (SUPERSEDED, addendum A4) | 9 |
| S4 | f-k-ring-100000 | K | ring-100000 | CONFORMING | yes | descriptive (SUPERSEDED, addendum A4) | 8 |
| S4 | f-k-sparse-d4-100000 | K | sparse-d4-100000 | CONFORMING | yes | descriptive (SUPERSEDED, addendum A4) | 8 |
| S5a4 | f-g2-hub-100000-q4 | G2 | hub-100000 | CONFORMING | yes | classified | 17 |
| S5a4 | f-g3-hub-100000-q4 | G3 | hub-100000 | CONFORMING | yes | classified | 19 |
| S5a4 | f-g3-sparse-d4-100000-q4 | G3 | sparse-d4-100000 | CONFORMING | yes | classified | 16 |
| S5a4 | f-k-ring-100000-q4 | K | ring-100000 | CONFORMING | yes | classified | 16 |
| S5a4 | f-k-sparse-d4-100000-q4 | K | sparse-d4-100000 | CONFORMING | yes | classified | 19 |
| S6 | f-g2-sparse-d4-100000-q4 | G2 | sparse-d4-100000 | CONFORMING | yes | classified | 17 |
| S6 | f-k-hub-100000-q4 | K | hub-100000 | CONFORMING | yes | classified | 18 |
| S7 | f-i-rep1 | I | g1-datasets | CONFORMING | yes | import (descriptive) | 56 |
| S7 | f-i-rep2 | I | g1-datasets | CONFORMING | yes | import (descriptive) | 56 |
| S7 | f-i-rep3 | I | g1-datasets | CONFORMING | yes | import (descriptive) | 56 |

## 11. Follow-up

**Product issues opened from this campaign:**
- [knotrel/knotrel#445](https://github.com/knotrel/knotrel/issues/445): query latency and CPU
  under concurrent durable updates (seen on fragmented graphs).
- [knotrel/knotrel#446](https://github.com/knotrel/knotrel/issues/446): saturation under high
  mixed load in durable mode (requests not sent at `R_high`).
- [knotrel/knotrel#447](https://github.com/knotrel/knotrel/issues/447): failed feeder snapshot
  imports leave replication slots behind until none are free.
- [knotrel/knotrel#455](https://github.com/knotrel/knotrel/issues/455): slow initial load of
  durable graphs.

**Refresh conditions:**
- **Measure again once the problems found are fixed**, as the maintainer said on closing the
  measurements: knotrel#445, #446, #447 and #455. A new measurement is a new campaign with its own
  plan and freeze, compared with this one only as AGENTS.md allows (same host class and contract,
  historical values descriptive).
- A relevant Knotrel minor release, or the quarterly review.

**Section 6 mechanisms.** Non-formal profiling runs of the cells concerned, if the maintainer
approves them. They would explain cells and change no result.

## Appendix A. Every EQUIVALENT or SIMILAR cell of a PostgreSQL or Neo4j arm against Knotrel

<!-- table level-cells, generated: do not edit -->
| Block | Arm | Knotrel arm | Dataset | Stage | Class | Metric | Unit | Result | Change | Interval | Rounds | Coverage | Flags | Session |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| G1 | N4J-CY | K-CF-D | fragmented-100000 | M1 | - | throughput_ok_per_s | requests/s | EQUIVALENT | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | - | S4 |
| G1 | N4J-CY | K-CF-D | fragmented-100000 | M2 | - | throughput_ok_per_s | requests/s | EQUIVALENT | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | - | S4 |
| G1 | N4J-CY | K-CF-D | fragmented-100000 | M3 | - | throughput_ok_per_s | requests/s | EQUIVALENT | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | - | S4 |
| G1 | N4J-CY | K-CF-D | fragmented-100000 | U-B1 | update | latency_p50_us | µs | EQUIVALENT | +0.633 % | [+0.199 %, +1.33 %] | 6/6 | 96.9 % | - | S4 |
| G1 | N4J-CY | K-CF-D | fragmented-100000 | U-B1 | update | latency_p99_us | µs | EQUIVALENT | +15.1 % | [+7.32 %, +21.9 %] | 6/6 | 96.9 % | - | S4 |
| G1 | N4J-CY | K-CF-D | fragmented-100000 | U-B16 | - | throughput_ok_per_s | requests/s | EQUIVALENT | +3.24 % | [-1.62 %, +5.36 %] | 6/6 | 96.9 % | - | S4 |
| G1 | N4J-CY | K-CF-D | fragmented-100000 | U-B16 | - | update_ops_per_s | ops/s | EQUIVALENT | +3.24 % | [-1.62 %, +5.36 %] | 6/6 | 96.9 % | - | S4 |
| G1 | N4J-CY | K-CF-D | fragmented-100000 | U-B16 | batch | latency_p50_us | µs | EQUIVALENT | -1.17 % | [-9.78 %, +0.331 %] | 6/6 | 96.9 % | - | S4 |
| G1 | N4J-CY | K-CF-D | fragmented-100000 | U-B16 | batch | latency_p95_us | µs | EQUIVALENT | +0.247 % | [-0.0989 %, +0.496 %] | 6/6 | 96.9 % | - | S4 |
| G1 | N4J-CY | K-CF-D | fragmented-100000 | U-B16 | batch | latency_p99_us | µs | EQUIVALENT | +20 % | [+3.67 %, +21.9 %] | 6/6 | 96.9 % | - | S4 |
| G1 | N4J-CY | K-CF-D | fragmented-100000 | U-B256 | batch | latency_p99_us | µs | EQUIVALENT | +8.82 % | [+6.3 %, +17.3 %] | 6/6 | 96.9 % | - | S4 |
| G1 | N4J-CY | K-CF-D | hub-100000 | M1 | - | throughput_ok_per_s | requests/s | EQUIVALENT | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | - | S3 |
| G1 | N4J-CY | K-CF-D | hub-100000 | M2 | - | throughput_ok_per_s | requests/s | EQUIVALENT | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | - | S3 |
| G1 | N4J-CY | K-CF-D | hub-100000 | M3 | - | throughput_ok_per_s | requests/s | EQUIVALENT | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | - | S3 |
| G1 | N4J-CY | K-CF-D | hub-100000 | U-B1 | - | throughput_ok_per_s | requests/s | EQUIVALENT | -7.14 % | [-8.16 %, -4.31 %] | 6/6 | 96.9 % | - | S3 |
| G1 | N4J-CY | K-CF-D | hub-100000 | U-B1 | - | update_ops_per_s | ops/s | EQUIVALENT | -7.14 % | [-8.16 %, -4.31 %] | 6/6 | 96.9 % | - | S3 |
| G1 | N4J-CY | K-CF-D | hub-100000 | U-B1 | update | latency_p50_us | µs | EQUIVALENT | +0.933 % | [+0.4 %, +1.33 %] | 6/6 | 96.9 % | - | S3 |
| G1 | N4J-CY | K-CF-D | hub-100000 | U-B1 | update | latency_p99_us | µs | EQUIVALENT | +19.5 % | [+5.55 %, +21.9 %] | 6/6 | 96.9 % | - | S3 |
| G1 | N4J-CY | K-CF-D | ring-100000 | M1 | - | throughput_ok_per_s | requests/s | EQUIVALENT | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | - | S3 |
| G1 | N4J-CY | K-CF-D | ring-100000 | M3 | - | throughput_ok_per_s | requests/s | EQUIVALENT | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | - | S3 |
| G1 | N4J-CY | K-CF-D | sparse-d16-100000 | M1 | - | throughput_ok_per_s | requests/s | EQUIVALENT | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | - | S3 |
| G1 | N4J-CY | K-CF-D | sparse-d16-100000 | M2 | - | throughput_ok_per_s | requests/s | EQUIVALENT | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | - | S3 |
| G1 | N4J-CY | K-CF-D | sparse-d16-100000 | M3 | - | throughput_ok_per_s | requests/s | EQUIVALENT | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | - | S3 |
| G1 | N4J-CY | K-CF-D | sparse-d4-10000 | M1 | - | throughput_ok_per_s | requests/s | EQUIVALENT | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | - | S3 |
| G1 | N4J-CY | K-CF-D | sparse-d4-10000 | M2 | - | throughput_ok_per_s | requests/s | EQUIVALENT | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | - | S3 |
| G1 | N4J-CY | K-CF-D | sparse-d4-10000 | M3 | - | throughput_ok_per_s | requests/s | EQUIVALENT | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | - | S3 |
| G1 | N4J-CY | K-CF-D | sparse-d4-10000 | U-B1 | - | throughput_ok_per_s | requests/s | EQUIVALENT | -3.13 % | [-5.31 %, -2.65 %] | 6/6 | 96.9 % | - | S3 |
| G1 | N4J-CY | K-CF-D | sparse-d4-10000 | U-B1 | - | update_ops_per_s | ops/s | EQUIVALENT | -3.13 % | [-5.31 %, -2.65 %] | 6/6 | 96.9 % | - | S3 |
| G1 | N4J-CY | K-CF-D | sparse-d4-10000 | U-B1 | update | latency_p50_us | µs | EQUIVALENT | +0.2 % | [+0.133 %, +0.333 %] | 6/6 | 96.9 % | - | S3 |
| G1 | N4J-CY | K-CF-D | sparse-d4-10000 | U-B1 | update | latency_p99_us | µs | EQUIVALENT | +10.8 % | [+4.2 %, +17.9 %] | 6/6 | 96.9 % | - | S3 |
| G1 | N4J-CY | K-CF-D | sparse-d4-10000 | U-B16 | - | throughput_ok_per_s | requests/s | EQUIVALENT | -2.23 % | [-5.89 %, +1.75 %] | 6/6 | 96.9 % | - | S3 |
| G1 | N4J-CY | K-CF-D | sparse-d4-10000 | U-B16 | - | update_ops_per_s | ops/s | EQUIVALENT | -2.23 % | [-5.89 %, +1.75 %] | 6/6 | 96.9 % | - | S3 |
| G1 | N4J-CY | K-CF-D | sparse-d4-10000 | U-B16 | batch | latency_p50_us | µs | EQUIVALENT | +0.199 % | [-0.331 %, +0.466 %] | 6/6 | 96.9 % | - | S3 |
| G1 | N4J-CY | K-CF-D | sparse-d4-10000 | U-B16 | batch | latency_p95_us | µs | EQUIVALENT | +1.07 % | [+0.149 %, +2.06 %] | 6/6 | 96.9 % | - | S3 |
| G1 | N4J-CY | K-CF-D | sparse-d4-10000 | U-B256 | batch | latency_p99_us | µs | EQUIVALENT | +6.98 % | [+3.83 %, +21.8 %] | 6/6 | 96.9 % | - | S3 |
| G1 | N4J-CY | K-CF-D | sparse-d4-100000 | M1 | - | throughput_ok_per_s | requests/s | EQUIVALENT | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | - | S3 |
| G1 | N4J-CY | K-CF-D | sparse-d4-100000 | M2 | - | throughput_ok_per_s | requests/s | EQUIVALENT | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | - | S3 |
| G1 | N4J-CY | K-CF-D | sparse-d4-100000 | M3 | - | throughput_ok_per_s | requests/s | EQUIVALENT | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | - | S3 |
| G1 | N4J-CY | K-CF-D | sparse-d4-100000 | M3 | update | latency_p50_us | µs | EQUIVALENT | -2.01 % | [-2.66 %, -1.43 %] | 6/6 | 96.9 % | - | S3 |
| G1 | N4J-CY | K-CF-D | sparse-d4-100000 | U-B1 | - | throughput_ok_per_s | requests/s | EQUIVALENT | -2.03 % | [-3.51 %, -0.555 %] | 6/6 | 96.9 % | - | S3 |
| G1 | N4J-CY | K-CF-D | sparse-d4-100000 | U-B1 | - | update_ops_per_s | ops/s | EQUIVALENT | -2.03 % | [-3.51 %, -0.555 %] | 6/6 | 96.9 % | - | S3 |
| G1 | N4J-CY | K-CF-D | sparse-d4-100000 | U-B1 | update | latency_p50_us | µs | EQUIVALENT | +0.133 % | [0 %, +0.267 %] | 6/6 | 96.9 % | - | S3 |
| G1 | N4J-CY | K-CF-D | sparse-d4-100000 | U-B1 | update | latency_p99_us | µs | EQUIVALENT | +3.44 % | [+2.86 %, +9.89 %] | 6/6 | 96.9 % | - | S3 |
| G1 | N4J-CY | K-CF-D | sparse-d4-100000 | U-B16 | - | throughput_ok_per_s | requests/s | EQUIVALENT | +3.52 % | [+0.468 %, +4.55 %] | 6/6 | 96.9 % | - | S3 |
| G1 | N4J-CY | K-CF-D | sparse-d4-100000 | U-B16 | - | update_ops_per_s | ops/s | EQUIVALENT | +3.52 % | [+0.468 %, +4.55 %] | 6/6 | 96.9 % | - | S3 |
| G1 | N4J-CY | K-CF-D | sparse-d4-100000 | U-B16 | batch | latency_p50_us | µs | EQUIVALENT | -0.495 % | [-0.985 %, +0.132 %] | 6/6 | 96.9 % | - | S3 |
| G1 | N4J-CY | K-CF-D | sparse-d4-100000 | U-B16 | batch | latency_p95_us | µs | EQUIVALENT | -0.0247 % | [-0.297 %, +0.247 %] | 6/6 | 96.9 % | - | S3 |
| G1 | N4J-CY | K-CF-D | sparse-d4-100000 | U-B16 | batch | latency_p99_us | µs | EQUIVALENT | +19 % | [+10.1 %, +19.4 %] | 6/6 | 96.9 % | - | S3 |
| G1 | N4J-CY | K-CF-D | sparse-d4-100000 | U-B256 | batch | latency_p99_us | µs | EQUIVALENT | +5.3 % | [+3.93 %, +7.67 %] | 6/6 | 96.9 % | - | S3 |
| G1 | N4J-CY | K-CF-D | sparse-d4-1000000 | M1 | - | throughput_ok_per_s | requests/s | EQUIVALENT | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | - | S2 |
| G1 | N4J-CY | K-CF-D | sparse-d4-1000000 | M1 | Q+s | latency_p50_us | µs | EQUIVALENT | +2.5 % | [-0.962 %, +6.19 %] | 6/6 | 96.9 % | - | S2 |
| G1 | N4J-CY | K-CF-D | sparse-d4-1000000 | M1 | Q-br | latency_p50_us | µs | EQUIVALENT | +3.72 % | [-2 %, +6.59 %] | 6/6 | 96.9 % | - | S2 |
| G1 | N4J-CY | K-CF-D | sparse-d4-1000000 | M1 | Q-s>l | latency_p50_us | µs | EQUIVALENT | +1.56 % | [-3.92 %, +4.3 %] | 6/6 | 96.9 % | - | S2 |
| G1 | N4J-CY | K-CF-D | sparse-d4-1000000 | M1 | update | latency_p50_us | µs | EQUIVALENT | -0.481 % | [-1.95 %, +0.601 %] | 6/6 | 96.9 % | - | S2 |
| G1 | N4J-CY | K-CF-D | sparse-d4-1000000 | M1 | update | latency_p95_us | µs | EQUIVALENT | -5.31 % | [-7.95 %, -0.203 %] | 6/6 | 96.9 % | - | S2 |
| G1 | N4J-CY | K-CF-D | sparse-d4-1000000 | M1 | update | latency_p99_us | µs | EQUIVALENT | -9.94 % | [-16.1 %, -4.88 %] | 6/6 | 96.9 % | - | S2 |
| G1 | N4J-CY | K-CF-D | sparse-d4-1000000 | M2 | - | throughput_ok_per_s | requests/s | EQUIVALENT | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | - | S2 |
| G1 | N4J-CY | K-CF-D | sparse-d4-1000000 | M2 | update | latency_p50_us | µs | EQUIVALENT | -1.27 % | [-3.03 %, +0.118 %] | 6/6 | 96.9 % | - | S2 |
| G1 | N4J-CY | K-CF-D | sparse-d4-1000000 | M2 | update | latency_p95_us | µs | EQUIVALENT | -8.61 % | [-9.65 %, -6.72 %] | 6/6 | 96.9 % | - | S2 |
| G1 | N4J-CY | K-CF-D | sparse-d4-1000000 | M2 | update | latency_p99_us | µs | EQUIVALENT | -5.06 % | [-10.7 %, -2.93 %] | 6/6 | 96.9 % | - | S2 |
| G1 | N4J-CY | K-CF-D | sparse-d4-1000000 | M3 | - | throughput_ok_per_s | requests/s | EQUIVALENT | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | - | S2 |
| G1 | N4J-CY | K-CF-D | sparse-d4-1000000 | M3 | update | latency_p50_us | µs | EQUIVALENT | -2.07 % | [-2.76 %, +0.289 %] | 6/6 | 96.9 % | - | S2 |
| G1 | N4J-CY | K-CF-D | sparse-d4-1000000 | M3 | update | latency_p95_us | µs | EQUIVALENT | -5.31 % | [-9.42 %, -3.54 %] | 6/6 | 96.9 % | - | S2 |
| G1 | N4J-CY | K-CF-D | sparse-d4-1000000 | M3 | update | latency_p99_us | µs | EQUIVALENT | -3.52 % | [-12.7 %, -2.19 %] | 6/6 | 96.9 % | - | S2 |
| G1 | N4J-CY | K-CF-D | sparse-d4-1000000 | MH | - | throughput_ok_per_s | requests/s | EQUIVALENT | +1.75 % | [+1.54 %, +2.09 %] | 6/6 | 96.9 % | - | S2 |
| G1 | N4J-CY | K-CF-D | sparse-d4-1000000 | R16 | Q+s | latency_p50_us | µs | EQUIVALENT | -6.71 % | [-7.33 %, -4.03 %] | 6/6 | 96.9 % | - | S2 |
| G1 | N4J-CY | K-CF-D | sparse-d4-1000000 | U-B1 | - | throughput_ok_per_s | requests/s | EQUIVALENT | -1.4 % | [-2.73 %, +1.3 %] | 6/6 | 96.9 % | - | S2 |
| G1 | N4J-CY | K-CF-D | sparse-d4-1000000 | U-B1 | - | update_ops_per_s | ops/s | EQUIVALENT | -1.4 % | [-2.73 %, +1.3 %] | 6/6 | 96.9 % | - | S2 |
| G1 | N4J-CY | K-CF-D | sparse-d4-1000000 | U-B1 | update | latency_p50_us | µs | EQUIVALENT | +0.397 % | [-0.0662 %, +0.661 %] | 6/6 | 96.9 % | - | S2 |
| G1 | N4J-CY | K-CF-D | sparse-d4-1000000 | U-B1 | update | latency_p95_us | µs | EQUIVALENT | +1.68 % | [+1.13 %, +6.74 %] | 6/6 | 96.9 % | - | S2 |
| G1 | N4J-CY | K-CF-D | sparse-d4-1000000 | U-B1 | update | latency_p99_us | µs | EQUIVALENT | -0.239 % | [-1.03 %, +1.83 %] | 6/6 | 96.9 % | - | S2 |
| G1 | N4J-CY | K-CF-D | sparse-d4-1000000 | U-B16 | batch | latency_p95_us | µs | EQUIVALENT | -1.75 % | [-6.43 %, -0.557 %] | 6/6 | 96.9 % | - | S2 |
| G1 | N4J-CY | K-CF-D | sparse-d4-1000000 | U-B256 | batch | latency_p99_us | µs | EQUIVALENT | -10.4 % | [-15.4 %, -9.19 %] | 6/6 | 96.9 % | - | S2 |
| G1 | N4J-CY | K-CF-D | sparse-d4-1000000 | U-bridge | update | latency_p50_us | µs | EQUIVALENT | -0.997 % | [-2.45 %, -0.691 %] | 6/6 | 96.9 % | - | S2 |
| G1 | PG-BFS | K-CF-D | fragmented-100000 | M1 | - | throughput_ok_per_s | requests/s | EQUIVALENT | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | - | S4 |
| G1 | PG-BFS | K-CF-D | fragmented-100000 | R1 | - | stack_cores_mean | cores | SIMILAR | -4.32 % | [-4.48 %, -4.15 %] | 6/6 | 96.9 % | - | S4 |
| G1 | PG-BFS | K-CF-D | hub-100000 | M1 | - | throughput_ok_per_s | requests/s | EQUIVALENT | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | BUDGET_UNRESOLVED:PG-BFS | S3 |
| G1 | PG-BFS | K-CF-D | hub-100000 | R1 | - | stack_cores_mean | cores | SIMILAR | +6.86 % | [+6.57 %, +7.14 %] | 6/6 | 96.9 % | BUDGET_UNRESOLVED:PG-BFS | S3 |
| G1 | PG-BFS | K-CF-D | sparse-d16-100000 | M1 | - | throughput_ok_per_s | requests/s | EQUIVALENT | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | BUDGET_UNRESOLVED:PG-BFS | S3 |
| G1 | PG-BFS | K-CF-D | sparse-d4-10000 | M1 | - | throughput_ok_per_s | requests/s | EQUIVALENT | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | - | S3 |
| G1 | PG-BFS | K-CF-D | sparse-d4-10000 | R1 | - | stack_cores_mean | cores | SIMILAR | -0.782 % | [-1.69 %, -0.375 %] | 6/6 | 96.9 % | - | S3 |
| G1 | PG-BFS | K-CF-D | sparse-d4-100000 | M1 | - | throughput_ok_per_s | requests/s | EQUIVALENT | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | BUDGET_UNRESOLVED:PG-BFS | S3 |
| G1 | PG-BFS | K-CF-D | sparse-d4-100000 | R16 | Q-l>s | latency_p50_us | µs | EQUIVALENT | -6.27 % | [-8.39 %, -5.56 %] | 6/6 | 96.9 % | BUDGET_UNRESOLVED:PG-BFS | S3 |
| G1 | PG-BFS | K-CF-D | sparse-d4-1000000 | R16 | Q-l>s | latency_p50_us | µs | EQUIVALENT | -1.67 % | [-3.38 %, +8.78 %] | 6/6 | 96.9 % | BUDGET_UNRESOLVED:PG-BFS | S2 |
| G1 | PG-CTE | K-CF-D | fragmented-100000 | M1 | - | throughput_ok_per_s | requests/s | EQUIVALENT | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | - | S4 |
| G1 | PG-CTE | K-CF-D | fragmented-100000 | M2 | - | throughput_ok_per_s | requests/s | EQUIVALENT | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | - | S4 |
| G1 | PG-CTE | K-CF-D | fragmented-100000 | M3 | - | throughput_ok_per_s | requests/s | EQUIVALENT | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | - | S4 |
| G1 | PG-CTE | K-CF-D | fragmented-100000 | U-B256 | batch | latency_p99_us | µs | EQUIVALENT | +17.4 % | [+5.02 %, +24.5 %] | 6/6 | 96.9 % | - | S4 |
| G1 | PG-CTE | K-CF-D | fragmented-100000 | U-bridge | update | latency_p50_us | µs | EQUIVALENT | +0.826 % | [+0.345 %, +4.02 %] | 6/6 | 96.9 % | - | S4 |
| G1 | PG-CTE | K-CF-D | hub-100000 | M1 | - | throughput_ok_per_s | requests/s | EQUIVALENT | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | BUDGET_UNRESOLVED:PG-CTE | S3 |
| G1 | PG-CTE | K-CF-D | hub-100000 | M2 | - | throughput_ok_per_s | requests/s | EQUIVALENT | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | BUDGET_UNRESOLVED:PG-CTE | S3 |
| G1 | PG-CTE | K-CF-D | hub-100000 | M2 | update | latency_p50_us | µs | EQUIVALENT | +2.5 % | [+0.0642 %, +6.3 %] | 6/6 | 96.9 % | BUDGET_UNRESOLVED:PG-CTE | S3 |
| G1 | PG-CTE | K-CF-D | hub-100000 | M3 | - | throughput_ok_per_s | requests/s | EQUIVALENT | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | BUDGET_UNRESOLVED:PG-CTE | S3 |
| G1 | PG-CTE | K-CF-D | sparse-d16-100000 | M1 | - | throughput_ok_per_s | requests/s | EQUIVALENT | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | BUDGET_UNRESOLVED:PG-CTE | S3 |
| G1 | PG-CTE | K-CF-D | sparse-d16-100000 | M2 | - | throughput_ok_per_s | requests/s | EQUIVALENT | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | BUDGET_UNRESOLVED:PG-CTE | S3 |
| G1 | PG-CTE | K-CF-D | sparse-d16-100000 | M3 | - | throughput_ok_per_s | requests/s | EQUIVALENT | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | BUDGET_UNRESOLVED:PG-CTE | S3 |
| G1 | PG-CTE | K-CF-D | sparse-d4-10000 | M1 | - | throughput_ok_per_s | requests/s | EQUIVALENT | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | - | S3 |
| G1 | PG-CTE | K-CF-D | sparse-d4-10000 | M1 | Q-s>l | latency_p50_us | µs | EQUIVALENT | +3.92 % | [+0.971 %, +5.94 %] | 6/6 | 96.9 % | - | S3 |
| G1 | PG-CTE | K-CF-D | sparse-d4-10000 | M1 | update | latency_p50_us | µs | EQUIVALENT | +0.208 % | [-6.6 %, +8.91 %] | 6/6 | 96.9 % | - | S3 |
| G1 | PG-CTE | K-CF-D | sparse-d4-10000 | M2 | - | throughput_ok_per_s | requests/s | EQUIVALENT | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | - | S3 |
| G1 | PG-CTE | K-CF-D | sparse-d4-10000 | M2 | update | latency_p50_us | µs | EQUIVALENT | -1.26 % | [-6.22 %, -0.344 %] | 6/6 | 96.9 % | - | S3 |
| G1 | PG-CTE | K-CF-D | sparse-d4-10000 | M2 | update | latency_p99_us | µs | EQUIVALENT | -2.38 % | [-4.25 %, +4.41 %] | 6/6 | 96.9 % | - | S3 |
| G1 | PG-CTE | K-CF-D | sparse-d4-10000 | M3 | - | throughput_ok_per_s | requests/s | EQUIVALENT | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | - | S3 |
| G1 | PG-CTE | K-CF-D | sparse-d4-10000 | M3 | update | latency_p50_us | µs | EQUIVALENT | -2.23 % | [-2.49 %, -0.888 %] | 6/6 | 96.9 % | - | S3 |
| G1 | PG-CTE | K-CF-D | sparse-d4-10000 | M3 | update | latency_p95_us | µs | EQUIVALENT | -7.04 % | [-8.09 %, -3.72 %] | 6/6 | 96.9 % | - | S3 |
| G1 | PG-CTE | K-CF-D | sparse-d4-10000 | M3 | update | latency_p99_us | µs | EQUIVALENT | -6.24 % | [-9.75 %, -3.16 %] | 6/6 | 96.9 % | - | S3 |
| G1 | PG-CTE | K-CF-D | sparse-d4-10000 | U-B1 | - | throughput_ok_per_s | requests/s | EQUIVALENT | +0.000182 % | [-0.572 %, +0.516 %] | 6/6 | 96.9 % | - | S3 |
| G1 | PG-CTE | K-CF-D | sparse-d4-10000 | U-B1 | - | update_ops_per_s | ops/s | EQUIVALENT | +0.000182 % | [-0.572 %, +0.516 %] | 6/6 | 96.9 % | - | S3 |
| G1 | PG-CTE | K-CF-D | sparse-d4-10000 | U-B1 | update | latency_p50_us | µs | EQUIVALENT | +0.0333 % | [0 %, +0.133 %] | 6/6 | 96.9 % | - | S3 |
| G1 | PG-CTE | K-CF-D | sparse-d4-10000 | U-B1 | update | latency_p95_us | µs | EQUIVALENT | +0.649 % | [-0.45 %, +1.68 %] | 6/6 | 96.9 % | - | S3 |
| G1 | PG-CTE | K-CF-D | sparse-d4-10000 | U-B1 | update | latency_p99_us | µs | EQUIVALENT | +1.78 % | [-0.2 %, +10.4 %] | 6/6 | 96.9 % | - | S3 |
| G1 | PG-CTE | K-CF-D | sparse-d4-10000 | U-B16 | batch | latency_p95_us | µs | EQUIVALENT | +1.47 % | [+0.694 %, +2.21 %] | 6/6 | 96.9 % | - | S3 |
| G1 | PG-CTE | K-CF-D | sparse-d4-10000 | U-B16 | batch | latency_p99_us | µs | EQUIVALENT | +1.75 % | [+0.585 %, +2.75 %] | 6/6 | 96.9 % | - | S3 |
| G1 | PG-CTE | K-CF-D | sparse-d4-10000 | U-B256 | batch | latency_p99_us | µs | EQUIVALENT | +18.5 % | [+3.02 %, +19.6 %] | 6/6 | 96.9 % | - | S3 |
| G1 | PG-CTE | K-CF-D | sparse-d4-100000 | M1 | - | throughput_ok_per_s | requests/s | EQUIVALENT | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | BUDGET_UNRESOLVED:PG-CTE | S3 |
| G1 | PG-CTE | K-CF-D | sparse-d4-100000 | M2 | - | throughput_ok_per_s | requests/s | EQUIVALENT | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | BUDGET_UNRESOLVED:PG-CTE | S3 |
| G1 | PG-CTE | K-CF-D | sparse-d4-100000 | M2 | update | latency_p50_us | µs | EQUIVALENT | +2.73 % | [-1.53 %, +5.68 %] | 6/6 | 96.9 % | BUDGET_UNRESOLVED:PG-CTE | S3 |
| G1 | PG-CTE | K-CF-D | sparse-d4-100000 | M3 | - | throughput_ok_per_s | requests/s | EQUIVALENT | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | BUDGET_UNRESOLVED:PG-CTE | S3 |
| G1 | PG-CTE | K-CF-D | sparse-d4-100000 | M3 | update | latency_p50_us | µs | EQUIVALENT | -1.95 % | [-2.07 %, -1.19 %] | 6/6 | 96.9 % | BUDGET_UNRESOLVED:PG-CTE | S3 |
| G1 | PG-CTE | K-CF-D | sparse-d4-100000 | U-B1 | - | stack_cores_mean | cores | SIMILAR | +0.966 % | [-2.36 %, +9.2 %] | 6/6 | 96.9 % | BUDGET_UNRESOLVED:PG-CTE | S3 |
| G1 | PG-CTE | K-CF-D | sparse-d4-100000 | U-B1 | update | latency_p50_us | µs | EQUIVALENT | +0.7 % | [+0.2 %, +0.8 %] | 6/6 | 96.9 % | BUDGET_UNRESOLVED:PG-CTE | S3 |
| G1 | PG-CTE | K-CF-D | sparse-d4-100000 | U-B1 | update | latency_p99_us | µs | EQUIVALENT | +11.7 % | [+6.81 %, +23.8 %] | 6/6 | 96.9 % | BUDGET_UNRESOLVED:PG-CTE | S3 |
| G1 | PG-CTE | K-CF-D | sparse-d4-100000 | U-B16 | batch | latency_p95_us | µs | EQUIVALENT | +0.767 % | [+0.445 %, +0.99 %] | 6/6 | 96.9 % | BUDGET_UNRESOLVED:PG-CTE | S3 |
| G1 | PG-CTE | K-CF-D | sparse-d4-100000 | U-B16 | batch | latency_p99_us | µs | EQUIVALENT | +2.9 % | [-0.289 %, +20.1 %] | 6/6 | 96.9 % | BUDGET_UNRESOLVED:PG-CTE | S3 |
| G1 | PG-CTE | K-CF-D | sparse-d4-1000000 | U-B1 | - | stack_cpu_s_per_ok | CPU s/request | SIMILAR | +0.148 % | [-6.14 %, +5.57 %] | 6/6 | 96.9 % | BUDGET_UNRESOLVED:PG-CTE | S2 |
| G1 | PG-CTE | K-CF-D | sparse-d4-1000000 | U-B1 | update | latency_p99_us | µs | EQUIVALENT | +0.437 % | [+0.317 %, +1.11 %] | 6/6 | 96.9 % | BUDGET_UNRESOLVED:PG-CTE | S2 |
| G1 | PG-CTE | K-CF-D | sparse-d4-1000000 | U-B16 | - | stack_cpu_s_per_ok | CPU s/request | SIMILAR | -4.51 % | [-8.56 %, -1.12 %] | 6/6 | 96.9 % | BUDGET_UNRESOLVED:PG-CTE | S2 |
| G1 | PG-CTE | K-CF-D | sparse-d4-1000000 | U-B16 | batch | latency_p99_us | µs | EQUIVALENT | +0.427 % | [-8.89 %, +15.1 %] | 6/6 | 96.9 % | BUDGET_UNRESOLVED:PG-CTE | S2 |
| G1 | PG-CTE | K-CF-D | sparse-d4-1000000 | U-B256 | batch | latency_p95_us | µs | EQUIVALENT | +1.39 % | [+0.655 %, +2.54 %] | 6/6 | 96.9 % | BUDGET_UNRESOLVED:PG-CTE | S2 |
| G1 | PG-CTE | K-CF-D | sparse-d4-1000000 | U-bridge | update | latency_p50_us | µs | EQUIVALENT | +2.14 % | [+0.953 %, +3.03 %] | 6/6 | 96.9 % | BUDGET_UNRESOLVED:PG-CTE | S2 |
| G1-R | N4J-CY | K-CF-D | snap-amazon | M1 | - | throughput_ok_per_s | requests/s | EQUIVALENT | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | - | S2 |
| G1-R | N4J-CY | K-CF-D | snap-amazon | M2 | - | throughput_ok_per_s | requests/s | EQUIVALENT | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | - | S2 |
| G1-R | N4J-CY | K-CF-D | snap-amazon | M2 | update | latency_p50_us | µs | EQUIVALENT | +2.52 % | [-5.2 %, +5.47 %] | 6/6 | 96.9 % | - | S2 |
| G1-R | N4J-CY | K-CF-D | snap-amazon | M3 | - | throughput_ok_per_s | requests/s | EQUIVALENT | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | - | S2 |
| G1-R | N4J-CY | K-CF-D | snap-amazon | M3 | update | latency_p50_us | µs | EQUIVALENT | -2.03 % | [-3.5 %, +2.53 %] | 6/6 | 96.9 % | - | S2 |
| G1-R | N4J-CY | K-CF-D | snap-amazon | M3 | update | latency_p95_us | µs | EQUIVALENT | +3.26 % | [-7.27 %, +7.97 %] | 6/6 | 96.9 % | - | S2 |
| G1-R | N4J-CY | K-CF-D | snap-amazon | U-B1 | - | throughput_ok_per_s | requests/s | EQUIVALENT | -5.88 % | [-6.58 %, -3.76 %] | 6/6 | 96.9 % | - | S2 |
| G1-R | N4J-CY | K-CF-D | snap-amazon | U-B1 | - | update_ops_per_s | ops/s | EQUIVALENT | -5.88 % | [-6.58 %, -3.76 %] | 6/6 | 96.9 % | - | S2 |
| G1-R | N4J-CY | K-CF-D | snap-amazon | U-B1 | update | latency_p50_us | µs | EQUIVALENT | +0.799 % | [+0.532 %, +0.999 %] | 6/6 | 96.9 % | - | S2 |
| G1-R | N4J-CY | K-CF-D | snap-amazon | U-B1 | update | latency_p99_us | µs | EQUIVALENT | +10.8 % | [+0.0802 %, +22.6 %] | 6/6 | 96.9 % | - | S2 |
| G1-R | N4J-CY | K-CF-D | snap-amazon | U-B16 | - | throughput_ok_per_s | requests/s | EQUIVALENT | +0.347 % | [-2.34 %, +2.97 %] | 6/6 | 96.9 % | - | S2 |
| G1-R | N4J-CY | K-CF-D | snap-amazon | U-B16 | - | update_ops_per_s | ops/s | EQUIVALENT | +0.347 % | [-2.34 %, +2.97 %] | 6/6 | 96.9 % | - | S2 |
| G1-R | N4J-CY | K-CF-D | snap-amazon | U-B16 | batch | latency_p50_us | µs | EQUIVALENT | -0.928 % | [-1.87 %, +1.63 %] | 6/6 | 96.9 % | - | S2 |
| G1-R | N4J-CY | K-CF-D | snap-amazon | U-B16 | batch | latency_p99_us | µs | EQUIVALENT | +6.37 % | [+1.33 %, +19.7 %] | 6/6 | 96.9 % | - | S2 |
| G1-R | N4J-CY | K-CF-D | snap-amazon | U-B256 | batch | latency_p95_us | µs | EQUIVALENT | +1.68 % | [+1.49 %, +5.99 %] | 6/6 | 96.9 % | - | S2 |
| G1-R | N4J-CY | K-CF-D | snap-amazon | U-B256 | batch | latency_p99_us | µs | EQUIVALENT | +0.0975 % | [-3.19 %, +2.69 %] | 6/6 | 96.9 % | - | S2 |
| G1-R | N4J-CY | K-CF-D | snap-amazon | U-bridge | - | throughput_ok_per_s | requests/s | EQUIVALENT | -1.59 % | [-5.24 %, +2.17 %] | 6/6 | 96.9 % | - | S2 |
| G1-R | N4J-CY | K-CF-D | snap-amazon | U-bridge | - | update_ops_per_s | ops/s | EQUIVALENT | -1.59 % | [-5.24 %, +2.17 %] | 6/6 | 96.9 % | - | S2 |
| G1-R | N4J-CY | K-CF-D | snap-amazon | U-bridge | update | latency_p50_us | µs | EQUIVALENT | -1.59 % | [-2.87 %, -0.829 %] | 6/6 | 96.9 % | - | S2 |
| G1-R | N4J-CY | K-CF-D | snap-roadpa-1m | M1 | - | throughput_ok_per_s | requests/s | EQUIVALENT | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | - | S2 |
| G1-R | N4J-CY | K-CF-D | snap-roadpa-1m | M3 | - | throughput_ok_per_s | requests/s | EQUIVALENT | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | - | S2 |
| G1-R | N4J-CY | K-CF-D | snap-roadpa-1m | M3 | update | latency_p50_us | µs | EQUIVALENT | -1.39 % | [-3.23 %, +6.68 %] | 6/6 | 96.9 % | - | S2 |
| G1-R | N4J-CY | K-CF-D | snap-roadpa-1m | U-B1 | update | latency_p50_us | µs | EQUIVALENT | +0.832 % | [+0.466 %, +1.07 %] | 6/6 | 96.9 % | - | S2 |
| G1-R | N4J-CY | K-CF-D | snap-roadpa-1m | U-B16 | - | throughput_ok_per_s | requests/s | EQUIVALENT | +6.45 % | [+2.65 %, +8.08 %] | 6/6 | 96.9 % | - | S2 |
| G1-R | N4J-CY | K-CF-D | snap-roadpa-1m | U-B16 | - | update_ops_per_s | ops/s | EQUIVALENT | +6.45 % | [+2.65 %, +8.08 %] | 6/6 | 96.9 % | - | S2 |
| G1-R | N4J-CY | K-CF-D | snap-roadpa-1m | U-B256 | batch | latency_p99_us | µs | EQUIVALENT | +2.37 % | [-7.8 %, +10 %] | 6/6 | 96.9 % | - | S2 |
| G1-R | N4J-CY | K-CF-D | snap-roadpa-1m | U-bridge | - | throughput_ok_per_s | requests/s | EQUIVALENT | -2.12 % | [-5.58 %, +1.83 %] | 6/6 | 96.9 % | - | S2 |
| G1-R | N4J-CY | K-CF-D | snap-roadpa-1m | U-bridge | - | update_ops_per_s | ops/s | EQUIVALENT | -2.12 % | [-5.58 %, +1.83 %] | 6/6 | 96.9 % | - | S2 |
| G1-R | N4J-CY | K-CF-D | snap-roadpa-1m | U-bridge | update | latency_p50_us | µs | EQUIVALENT | -1.49 % | [-2.76 %, -0.83 %] | 6/6 | 96.9 % | - | S2 |
| G1-R | PG-BFS | K-CF-D | snap-amazon | M1 | - | throughput_ok_per_s | requests/s | EQUIVALENT | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | BUDGET_UNRESOLVED:PG-BFS | S2 |
| G1-R | PG-CTE | K-CF-D | snap-amazon | M1 | - | throughput_ok_per_s | requests/s | EQUIVALENT | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | BUDGET_UNRESOLVED:PG-CTE | S2 |
| G1-R | PG-CTE | K-CF-D | snap-amazon | M2 | - | throughput_ok_per_s | requests/s | EQUIVALENT | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | BUDGET_UNRESOLVED:PG-CTE | S2 |
| G1-R | PG-CTE | K-CF-D | snap-amazon | M2 | update | latency_p50_us | µs | EQUIVALENT | +0.345 % | [-0.925 %, +1.41 %] | 6/6 | 96.9 % | BUDGET_UNRESOLVED:PG-CTE | S2 |
| G1-R | PG-CTE | K-CF-D | snap-amazon | M3 | - | throughput_ok_per_s | requests/s | EQUIVALENT | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | BUDGET_UNRESOLVED:PG-CTE | S2 |
| G1-R | PG-CTE | K-CF-D | snap-amazon | M3 | update | latency_p50_us | µs | EQUIVALENT | -5.94 % | [-7.22 %, +1.71 %] | 6/6 | 96.9 % | BUDGET_UNRESOLVED:PG-CTE | S2 |
| G1-R | PG-CTE | K-CF-D | snap-amazon | U-B1 | update | latency_p99_us | µs | EQUIVALENT | +11.3 % | [+0.722 %, +22.6 %] | 6/6 | 96.9 % | BUDGET_UNRESOLVED:PG-CTE | S2 |
| G1-R | PG-CTE | K-CF-D | snap-amazon | U-B256 | batch | latency_p99_us | µs | EQUIVALENT | +11.7 % | [+6.95 %, +18 %] | 6/6 | 96.9 % | BUDGET_UNRESOLVED:PG-CTE | S2 |
| G1-R | PG-CTE | K-CF-D | snap-amazon | U-bridge | update | latency_p50_us | µs | EQUIVALENT | +1.62 % | [+0.62 %, +5.13 %] | 6/6 | 96.9 % | BUDGET_UNRESOLVED:PG-CTE | S2 |
| G1-R | PG-CTE | K-CF-D | snap-roadpa-1m | M3 | - | throughput_ok_per_s | requests/s | EQUIVALENT | -2.83 % | [-2.83 %, -2.83 %] | 6/6 | 96.9 % | BUDGET_UNRESOLVED:PG-CTE | S2 |
| G1-R | PG-CTE | K-CF-D | snap-roadpa-1m | M3 | update | latency_p50_us | µs | EQUIVALENT | -4.29 % | [-6.43 %, -0.127 %] | 6/6 | 96.9 % | BUDGET_UNRESOLVED:PG-CTE | S2 |
| G1-R | PG-CTE | K-CF-D | snap-roadpa-1m | U-B256 | batch | latency_p99_us | µs | EQUIVALENT | +12 % | [+1.17 %, +12.4 %] | 6/6 | 96.9 % | BUDGET_UNRESOLVED:PG-CTE | S2 |
| G2 | PG-CTE-U | K-CF-M | hub-100000 | M1 | - | throughput_ok_per_s | requests/s | EQUIVALENT | 0 % | [0 %, 0 %] | 8/8 | 99.2 % | BUDGET_UNRESOLVED:PG-CTE-U | S5a4 |
| G2 | PG-CTE-U | K-CF-M | hub-100000 | M2 | - | throughput_ok_per_s | requests/s | EQUIVALENT | 0 % | [0 %, 0 %] | 8/8 | 99.2 % | BUDGET_UNRESOLVED:PG-CTE-U | S5a4 |
| G2 | PG-CTE-U | K-CF-M | hub-100000 | M3 | - | throughput_ok_per_s | requests/s | EQUIVALENT | 0 % | [0 %, 0 %] | 8/8 | 99.2 % | BUDGET_UNRESOLVED:PG-CTE-U | S5a4 |
| G2 | PG-CTE-U | K-CF-M | hub-100000 | U-B1 | - | throughput_ok_per_s | requests/s | EQUIVALENT | -0.702 % | [-1.33 %, -0.411 %] | 8/8 | 99.2 % | BUDGET_UNRESOLVED:PG-CTE-U | S5a4 |
| G2 | PG-CTE-U | K-CF-M | hub-100000 | U-B1 | - | update_ops_per_s | ops/s | EQUIVALENT | -0.702 % | [-1.33 %, -0.411 %] | 8/8 | 99.2 % | BUDGET_UNRESOLVED:PG-CTE-U | S5a4 |
| G2 | PG-CTE-U | K-CF-M | hub-100000 | U-B1 | update | latency_p50_us | µs | EQUIVALENT | 0 % | [-2.86 %, 0 %] | 8/8 | 99.2 % | BUDGET_UNRESOLVED:PG-CTE-U | S5a4 |
| G2 | PG-CTE-U | K-CF-M | hub-100000 | U-B1 | update | latency_p99_us | µs | EQUIVALENT | +7.62 % | [+7.55 %, +9.62 %] | 8/8 | 99.2 % | BUDGET_UNRESOLVED:PG-CTE-U | S5a4 |
| G2 | PG-CTE-U | K-CF-M | sparse-d4-100000 | M1 | - | throughput_ok_per_s | requests/s | EQUIVALENT | 0 % | [0 %, 0 %] | 8/8 | 99.2 % | BUDGET_UNRESOLVED:PG-CTE-U | S6 |
| G2 | PG-CTE-U | K-CF-M | sparse-d4-100000 | M2 | - | throughput_ok_per_s | requests/s | EQUIVALENT | 0 % | [0 %, 0 %] | 8/8 | 99.2 % | BUDGET_UNRESOLVED:PG-CTE-U | S6 |
| G2 | PG-CTE-U | K-CF-M | sparse-d4-100000 | M3 | - | throughput_ok_per_s | requests/s | EQUIVALENT | 0 % | [0 %, 0 %] | 8/8 | 99.2 % | BUDGET_UNRESOLVED:PG-CTE-U | S6 |
| G2 | PG-CTE-U | K-CF-M | sparse-d4-100000 | U-B1 | - | throughput_ok_per_s | requests/s | EQUIVALENT | +2.11 % | [+1.75 %, +2.23 %] | 8/8 | 99.2 % | BUDGET_UNRESOLVED:PG-CTE-U | S6 |
| G2 | PG-CTE-U | K-CF-M | sparse-d4-100000 | U-B1 | - | update_ops_per_s | ops/s | EQUIVALENT | +2.11 % | [+1.75 %, +2.23 %] | 8/8 | 99.2 % | BUDGET_UNRESOLVED:PG-CTE-U | S6 |
| G2 | PG-CTE-U | K-CF-M | sparse-d4-100000 | U-B1 | update | latency_p50_us | µs | EQUIVALENT | -2.9 % | [-5.71 %, -2.86 %] | 8/8 | 99.2 % | BUDGET_UNRESOLVED:PG-CTE-U | S6 |
| G2 | PG-CTE-U | K-CF-M | sparse-d4-100000 | U-B1 | update | latency_p99_us | µs | EQUIVALENT | 0 % | [0 %, +1.85 %] | 8/8 | 99.2 % | BUDGET_UNRESOLVED:PG-CTE-U | S6 |
| G3 | N4J-GDS | PGK-F | hub-100000 | L | - | throughput_ok_per_s | requests/s | EQUIVALENT | 0 % | [0 %, 0 %] | 8/8 | 99.2 % | - | S5a4 |
| G3 | N4J-GDS | PGK-F | hub-100000 | M1 | - | throughput_ok_per_s | requests/s | EQUIVALENT | 0 % | [0 %, 0 %] | 8/8 | 99.2 % | - | S5a4 |
| G3 | N4J-GDS | PGK-F | hub-100000 | M2 | - | throughput_ok_per_s | requests/s | EQUIVALENT | 0 % | [0 %, 0 %] | 8/8 | 99.2 % | - | S5a4 |
| G3 | N4J-GDS | PGK-F | sparse-d4-100000 | L | - | throughput_ok_per_s | requests/s | EQUIVALENT | 0 % | [0 %, 0 %] | 8/8 | 99.2 % | - | S5a4 |
| G3 | N4J-GDS | PGK-F | sparse-d4-100000 | M1 | - | throughput_ok_per_s | requests/s | EQUIVALENT | 0 % | [0 %, 0 %] | 8/8 | 99.2 % | - | S5a4 |
| G3 | N4J-GDS | PGK-F | sparse-d4-100000 | M2 | - | throughput_ok_per_s | requests/s | EQUIVALENT | 0 % | [0 %, 0 %] | 8/8 | 99.2 % | - | S5a4 |
| G3 | N4J-GDS | PGK-F | sparse-d4-100000 | M2 | update | latency_p50_us | µs | EQUIVALENT | +4.55 % | [+2.85 %, +9.97 %] | 8/8 | 99.2 % | - | S5a4 |
