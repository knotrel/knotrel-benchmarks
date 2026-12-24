# External comparison report: Knotrel 1.7.0, Neo4j and PostgreSQL for dynamic connectivity

**Publication approved by the maintainer on 2026-12-23.** Relayed verbatim:
- Question: "Approvi la pubblicazione del rapporto, dopo i tre ritocchi, nel repository dei
  benchmark e sul sito pubblico?"
- Reply: "Approvo la pubblicazione del rapporto" ("I approve the publication of the report").

**Measurements are closed.** The maintainer closed them on 2026-12-23, after the core windows,
without the optional extended matrix (PLAN 11.1, decision D2). Section 1.3 has the decision.

**Corrected on 2026-12-23, after publication.** In section 6.1, the "CLIENT_LIMITED rounds" column
of the high-mixed-load table showed 0 for every arm, and the text above it said that no round was
CLIENT_LIMITED. Both were wrong; section 6.1 has the details. No other value, class or statement
changes. On 2026-12-24, section 1.1 gained a CLIENT_LIMITED caveat for the Neo4j results on
Amazon and the road network, and for PostgreSQL's share of requests answered.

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

### 1.1 In plain words

**Who was compared.** On one Apple M3 Mac, each arm answered the same question on the same
graphs: "are these two nodes connected?", while edges were added and removed. The arms:
- **K-CF-D**: Knotrel 1.7.0, durable (every update is on disk before it is acknowledged). It is
  Knotrel's arm in the main group, **G1**, against:
  - **PG-CTE**: PostgreSQL 18 with a recursive SQL query;
  - **PG-BFS**: PostgreSQL 18 with a breadth-first-search function, in the same runs as PG-CTE;
  - **N4J-CY**: Neo4j Community 2026.11 with a Cypher query.
- **G1-R** is the same three-way comparison on three real-world graphs.
- **G2** compares the non-durable versions: **K-CF-M** (Knotrel in memory) against **PG-CTE-U**
  (PostgreSQL with unlogged tables).
- **G3** compares two derived services that follow a database:
  - **PGK-F**: a Knotrel kept up to date from PostgreSQL by the feeder;
  - **N4J-GDS**: a Neo4j Graph Data Science projection.
- **Block K** compares two Knotrel engines (internal control). **Block I** times loading,
  restart and the first answer.

**How to read the table.** Each cell counts, for one topic and one pair, how many paired cells the
frozen analyzer classed in each direction (**formal** results):
- **K**: favour Knotrel;
- **O**: favour the other arm;
- **=**: level (EQUIVALENT or SIMILAR);
- **?**: INCONCLUSIVE;
- **n**: no class, for example a tail percentile that is descriptive only, memory that could not
  be validated, or a client-limited stage.

The factor that follows is the median, and the lowest and highest, of the other arm's median
divided by Knotrel's, over the cells that have a class. The topic row says which way is better. It
is a **descriptive** summary of where the cells lie, never an estimate of an overall effect
(PLAN 12.3 forbids aggregates). SUPERSEDED and OVER_MAXIMUM windows are left out. Every cell is
in [`CELLS.md`](CELLS.md).

<!-- table summary, generated: do not edit -->
| Topic | G1: N4J-CY vs K-CF-D | G1: PG-CTE vs K-CF-D | G1: PG-BFS vs K-CF-D | G1-R: N4J-CY vs K-CF-D | G1-R: PG-CTE vs K-CF-D | G2: PG-CTE-U vs K-CF-M | G3: N4J-GDS vs PGK-F |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **Queries only (R1, R16)**<br>ratio: median latency, other ÷ Knotrel: above 1, Knotrel is faster | K 147 · O 0 · = 1 · ? 2 · n 28; ×2.4 (×0.9 to ×638, 46 cells) | K 91 · O 1 · = 0 · ? 2 · n 84; ×216 (×0.63 to ×51,088, 46 cells) | K 148 · O 6 · = 2 · ? 4 · n 18; ×3.7 (×0.31 to ×1,067, 50 cells) | K 27 · O 0 · = 0 · ? 0 · n 13; ×9.9 (×1.7 to ×6,584, 12 cells) | K 14 · O 0 · = 0 · ? 0 · n 26; ×6.5 (×1.6 to ×50,496, 9 cells) | not measured | K 26 · O 0 · = 0 · ? 0 · n 0; ×2.1 (×2 to ×2.1, 8 cells) |
| **Updates (U)**<br>ratio: median commit latency, other ÷ Knotrel: above 1, Knotrel is faster | K 24 · O 0 · = 39 · ? 70 · n 51; ×1.1 (×0.73 to ×4.6, 35 cells) | K 53 · O 1 · = 18 · ? 61 · n 51; ×1.2 (×0.62 to ×1.4, 35 cells) | not measured | K 9 · O 0 · = 20 · ? 8 · n 9; ×1 (×0.84 to ×1.6, 9 cells) | K 18 · O 0 · = 4 · ? 15 · n 9; ×1.2 (×0.88 to ×1.3, 9 cells) | K 29 · O 0 · = 8 · ? 1 · n 8; ×1.8 (×0.96 to ×3.2, 10 cells) | not measured |
| **Moderate mixed load (M1–M3)**<br>ratio: median latency, other ÷ Knotrel: above 1, Knotrel is faster | K 55 · O 40 · = 33 · ? 35 · n 245; ×1.1 (×0.079 to ×102, 105 cells) | K 54 · O 14 · = 25 · ? 15 · n 300; ×1.9 (×0.061 to ×2,928, 77 cells) | K 21 · O 4 · = 5 · ? 6 · n 98; ×1.9 (×0.081 to ×50, 25 cells) | K 15 · O 0 · = 9 · ? 3 · n 63; ×2.6 (×0.97 to ×1,536, 20 cells) | K 12 · O 0 · = 7 · ? 4 · n 67; ×4.4 (×0.94 to ×6,448, 16 cells) | K 34 · O 0 · = 6 · ? 1 · n 70; ×4.7 (×1.1 to ×3,256, 35 cells) | K 21 · O 0 · = 5 · ? 2 · n 48; ×2.2 (×1 to ×3.6, 24 cells) |
| **High mixed load (MH)**<br>ratio: answered requests per second, other ÷ Knotrel: above 1, the other arm answers more | K 1 · O 58 · = 1 · ? 2 · n 75; ×1.6 (×1 to ×1.9, 6 cells) | K 0 · O 5 · = 0 · ? 1 · n 131; ×1.7 (×1.7 to ×1.7, 1 cells) | not measured | K 0 · O 0 · = 0 · ? 0 · n 38 | K 0 · O 0 · = 0 · ? 0 · n 38 | K 0 · O 0 · = 0 · ? 0 · n 38 | not measured |
| **Memory (whole stack, steady)**<br>ratio: steady memory, other ÷ Knotrel: above 1, Knotrel uses less | K 63 · O 0 · = 0 · ? 0 · n 17; ×42 (×6.4 to ×164, 63 cells) | K 0 · O 0 · = 0 · ? 0 · n 80 | K 0 · O 0 · = 0 · ? 0 · n 24 | K 18 · O 0 · = 0 · ? 0 · n 2; ×11 (×7.7 to ×17, 18 cells) | K 0 · O 0 · = 0 · ? 0 · n 20 | K 0 · O 0 · = 0 · ? 0 · n 16 | K 0 · O 0 · = 0 · ? 0 · n 8 |
| **CPU per successful request**<br>ratio: CPU seconds per request, other ÷ Knotrel: above 1, Knotrel uses less | K 63 · O 0 · = 0 · ? 0 · n 17; ×4.4 (×1.6 to ×634, 63 cells) | K 59 · O 1 · = 2 · ? 1 · n 17; ×133 (×0.73 to ×37,628, 63 cells) | K 21 · O 0 · = 0 · ? 0 · n 3; ×35 (×6.9 to ×319, 21 cells) | K 18 · O 0 · = 0 · ? 0 · n 2; ×29 (×2 to ×2,186, 18 cells) | K 18 · O 0 · = 0 · ? 0 · n 2; ×897 (×1.4 to ×25,619, 18 cells) | K 12 · O 2 · = 0 · ? 0 · n 2; ×200 (×0.6 to ×2,289, 14 cells) | K 8 · O 0 · = 0 · ? 0 · n 0; ×18 (×4.6 to ×29, 8 cells) |

**What the table shows, in both directions:**
- **Queries only (R1, R16).** Knotrel's arm is faster than every other system in almost every
  classified cell. The few exceptions, mostly PG-BFS with 16 clients, are listed in section 6.
- **Updates (U).** In G1 and G1-R, most cells are level or inconclusive, and the median factors stay
  close to ×1. Knotrel is ahead in the rest, apart from a few PostgreSQL cells. In G2, Knotrel in
  memory is ahead in most cells. PostgreSQL is ahead in two places (section 6): the
  bridge-sequence latency and read-your-writes on some G1 graphs, and the CPU per single update
  (G1 and G2).
- **Moderate mixed load (M1–M3).** In G1 it is split. Neo4j and PostgreSQL are faster than K-CF-D
  in many cells on some graphs, and Knotrel is faster on others; the factors span both directions.
  Section 6 lists every cell where the other arm is ahead, with its dataset. In G1-R, G2 and G3,
  no classified cell favours the other arm.
- **High mixed load (MH). Neo4j is better on most G1 graphs.** At the high rate, K-CF-D answered
  only part of the requests offered on most G1 graphs, while Neo4j answered all or nearly all.
  The share answered per graph is in section 6. PostgreSQL's recursive query answered a small
  share on most graphs; in all of those rounds the load tool sent its requests late (CLIENT_LIMITED),
  so this is descriptive too and is not evidence for a comparison. On the real-world graphs (G1-R) the MH cells have no class, and web-Google is
  descriptive only anyway (1.3). Described only, both ways: K-CF-D answered all or nearly all
  requests on all three. On the road network, Neo4j answered a small share. On Amazon and web-Google, Neo4j also
  answered every request, with a much lower median latency for short positive queries (Q+s) than
  K-CF-D. In every Neo4j round on Amazon and on the road network, the load tool sent its requests late
  (CLIENT_LIMITED). Those two results are descriptive and are not evidence for a comparison, in either
  direction. Section 6.1 has the values.
- **Memory.** Neo4j's whole stack used more memory than Knotrel's in every classified cell.
  **PostgreSQL's memory could not be measured reliably** (the method failed its validation in S1),
  so its memory cells have no class, and this report makes no memory claim about PostgreSQL. The
  same holds in G3, where the PGK-F stack includes PostgreSQL.
- **CPU per successful request.** Knotrel used less CPU per answered request in almost every
  classified cell.
- **Load, restart and first answer** (block I, **formal and descriptive**: 3 repetitions, no
  interval). K-D (Knotrel durable) has the slowest time to ready among the full loads (PG-L, PG-U, N4J, K-D, K-M) on **2 of 8** block I datasets, and is slower than both PostgreSQL arms (PG-L, PG-U) on **8 of 8**. On the 1M graphs: hub-1000000: K-D 28.3 s, fastest other full load PG-U 3.59 s (×7.9); sparse-d4-1000000: K-D 17.2 s, fastest other full load PG-U 1.96 s (×8.8). Neo4j's times include starting its server, which
  dominates on the smaller graphs. After loading, Knotrel's arms give the first answer fastest on
  every graph. PostgreSQL's and Neo4j's first answers are slower, by orders of magnitude on the
  larger graphs. Knotrel durable's restart grows with the graph's size. Each table is in section 5.1.
  Two cautions: PGK-F and N4J-GDS time only a step on top of an already loaded database, and K-M's
  restart is not comparable, because it keeps nothing.
- **Correctness.** Wrong answers over every arm, round and stage: **0**. NOT_EQUIVALENT cells: **0**. Block I import units: **168**, every one with a correct first answer and the expected edges after restart.

**Why "no prefer statement" does not mean "no differences".** The analyzer makes one statement per
graph, group and arm pair, from a closed set and in a fixed order (PLAN 12.3, the CF5 rule):
- **mixed results** comes first: at least one classified cell favours each side, whatever the
  other cells say;
- otherwise **insufficient evidence**, as soon as any cell of that graph has a class that carries no
  evidence: CLIENT_LIMITED, a descriptive tail, unvalidated memory, an incomplete cell. The other
  cells may all point one way;
- only after these come **prefer** one side, no difference beyond the margins, or isolated
  differences.

Every graph has both directions somewhere (for example, Knotrel faster on queries and the other
system faster under mixed load), or has a cell without evidence, so no statement reaches "prefer".
The differences are real and often large, and the table above shows them. They do not all favour
one system, and some cells cannot be classed.

### 1.2 Statements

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
**unexplained**. Section 6 also gives what the evidence does establish about them. None is
omitted.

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

**Every window of the plan's core matrix ran, and every one but one has a formal classified
result:**
- G1: 8 windows, all classified.
- G1-R: 3 windows. Two are classified. **`f-g1-r-snap-webgoogle` is descriptive only**: it ran over
  its 75-minute maximum (OVER_MAXIMUM, addendum A1). Its cells are published in
  [`CELLS.md`](CELLS.md) with that class and enter no statement, so web-Google has no formal result.
- K, G2 and G3: the four-quartet `-q4` windows of addendum A4, all classified.
- I: 3 repetitions, formal and descriptive (no interval).

**Windows not run, and why.**
- **Superseded by A4.** The S4 windows of K and of G2 sparse-d4 are analysed descriptively as
  SUPERSEDED. The one-quartet G2 hub and G3 windows were never run and were replaced.
- **Spares not needed.** The two spare windows exist only to replace a STOPPED_NONCONFORMING
  window, and none occurred.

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

The real-world graphs are kept apart from the generated datasets (PLAN 11.1, r4). web-Google is
descriptive only (1.3):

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

<!-- table correctness-sentence, generated: do not edit -->
Wrong answers over every arm, round and stage: **0**. NOT_EQUIVALENT cells: **0**. Block I import units: **168**, every one with a correct first answer and the expected edges after restart.

The oracle and final-state checks of every arm, round and stage are in the analyses. Appendix C has:
- per block, dataset and arm, the wrong and stale answers, both the largest single round in any one
  stage and the sum over all rounds and stages;
- the G3 stale-bound sensitivity (PLAN 12.3, A1). Only the 1 s bound decides. The 250 ms bound and
  the literal rule are shown for sensitivity, and their counts are sums over rounds per stage;
- the observations not used, with their reasons. Each INVALID observation was replaced by its
  repeat where one ran;
- the INSUFFICIENT_SAMPLE cells (R5-4). Their values and correctness are published, with no class
  and no part in any statement.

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

**Time to ready** (`ready_s`, median seconds):

<!-- table import-ready, generated: do not edit -->
| Dataset | PG-L | PG-U | N4J | K-D | K-M | PGK-F | N4J-GDS |
| --- | --- | --- | --- | --- | --- | --- | --- |
| fragmented-100000 | 0.3 | 0.196 | 13.6 | 1.32 | 0.253 | 0.301 | 0.925 |
| hub-100000 | 0.536 | 0.366 | 13.9 | 2.77 | 0.53 | 0.536 | 0.959 |
| hub-1000000 | 5.24 | 3.59 | 17.1 | 28.3 | 6.63 | 5.93 | 1.89 |
| ring-100000 | 0.242 | 0.16 | 13.6 | 1.05 | 0.209 | 0.238 | 0.919 |
| sparse-d16-100000 | 0.933 | 0.625 | 14.1 | 4.83 | 1.01 | 0.927 | 0.978 |
| sparse-d4-10000 | 0.115 | 0.0676 | 12.9 | 0.144 | 0.0439 | 0.336 | 0.756 |
| sparse-d4-100000 | 0.34 | 0.235 | 13.6 | 1.52 | 0.324 | 0.332 | 0.955 |
| sparse-d4-1000000 | 2.91 | 1.96 | 16.1 | 17.2 | 3.98 | 3.43 | 1.4 |

<!-- table kd-load-sentence, generated: do not edit -->
K-D (Knotrel durable) has the slowest time to ready among the full loads (PG-L, PG-U, N4J, K-D, K-M) on **2 of 8** block I datasets, and is slower than both PostgreSQL arms (PG-L, PG-U) on **8 of 8**. On the 1M graphs: hub-1000000: K-D 28.3 s, fastest other full load PG-U 3.59 s (×7.9); sparse-d4-1000000: K-D 17.2 s, fastest other full load PG-U 1.96 s (×8.8).

**Restart to ready** (`restart_to_ready_s`, median seconds):

<!-- table import-restart, generated: do not edit -->
| Dataset | PG-L | PG-U | N4J | K-D | K-M | PGK-F | N4J-GDS |
| --- | --- | --- | --- | --- | --- | --- | --- |
| fragmented-100000 | 0.105 | 0.175 | 4.8 | 0.063 | 0.0629 | 0.484 | 6.85 |
| hub-100000 | 0.11 | 0.175 | 4.78 | 0.184 | 0.0628 | 0.73 | 6.87 |
| hub-1000000 | 0.106 | 0.178 | 4.81 | 3.12 | 0.0635 | 6.13 | 7.64 |
| ring-100000 | 0.105 | 0.177 | 4.79 | 0.0628 | 0.0627 | 0.421 | 6.77 |
| sparse-d16-100000 | 0.104 | 0.164 | 4.79 | 0.278 | 0.0578 | 1.14 | 6.83 |
| sparse-d4-10000 | 0.163 | 0.154 | 4.8 | 0.0572 | 0.0572 | 0.494 | 6.56 |
| sparse-d4-100000 | 0.1 | 0.163 | 4.76 | 0.113 | 0.0577 | 0.678 | 6.78 |
| sparse-d4-1000000 | 0.107 | 0.175 | 4.78 | 1.6 | 0.0637 | 3.71 | 7.19 |

**First answer after ready** (`first_query_s`, median seconds):

<!-- table import-first-query, generated: do not edit -->
| Dataset | PG-L | PG-U | N4J | K-D | K-M | PGK-F | N4J-GDS |
| --- | --- | --- | --- | --- | --- | --- | --- |
| fragmented-100000 | 0.000708 | 0.000705 | 0.279 | 0.000137 | 0.00015 | 0.000118 | 0.00293 |
| hub-100000 | 0.113 | 0.11 | 0.264 | 0.000138 | 0.000136 | 0.000118 | 0.00331 |
| hub-1000000 | 0.548 | 0.553 | 0.276 | 0.000141 | 0.000138 | 0.000113 | 0.00405 |
| ring-100000 | 0.114 | 0.118 | 0.347 | 0.000139 | 0.000133 | 0.000111 | 0.00381 |
| sparse-d16-100000 | 0.0773 | 0.0775 | 0.289 | 0.000138 | 0.000133 | 0.000117 | 0.0031 |
| sparse-d4-10000 | 0.0045 | 0.00453 | 0.279 | 0.000147 | 0.000142 | 0.000112 | 0.00354 |
| sparse-d4-100000 | 0.0523 | 0.0534 | 0.281 | 0.000146 | 0.000145 | 0.000119 | 0.0036 |
| sparse-d4-1000000 | 1.48 | 1.47 | 0.287 | 0.000143 | 0.00014 | 0.000124 | 0.00335 |

Appendix D gives every time with its range over the 3 repetitions, `load_s` and `index_s` included.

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

**Count by arm, stage and result.** Every cell is listed in Appendix B with its effect, interval,
rounds, flags and session.

<!-- table section6-summary, generated: do not edit -->
| Block | Arm | Stage | Result | Mechanism | Cells | Datasets | Change range per metric (other arm vs Knotrel; latency, CPU, cores: negative is better; throughput: positive is better) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| G1 | N4J-CY | M1 | FASTER | unexplained | 15 | fragmented-100000, sparse-d4-10000, sparse-d4-1000000 | latency: -97.1 % to -82.1 % |
| G1 | N4J-CY | M2 | FASTER | unexplained | 15 | fragmented-100000, sparse-d4-10000, sparse-d4-1000000 | latency: -96.7 % to -54.1 % |
| G1 | N4J-CY | M3 | FASTER | unexplained | 10 | fragmented-100000, ring-100000, sparse-d4-10000, sparse-d4-1000000 | latency: -92 % to -56.4 % |
| G1 | N4J-CY | MH | FASTER | unexplained | 58 | fragmented-100000, hub-100000, sparse-d16-100000, sparse-d4-10000, sparse-d4-100000, sparse-d4-1000000 | latency: -99.7 % to -60.3 %; throughput: +53.8 % to +86.7 % |
| G1 | PG-BFS | M1 | FASTER | unexplained | 4 | fragmented-100000 | latency: -91.9 % to -36.8 % |
| G1 | PG-BFS | R16 | FASTER | unexplained | 6 | fragmented-100000, sparse-d4-10000, sparse-d4-100000, sparse-d4-1000000 | latency: -68.8 % to -17.9 % |
| G1 | PG-CTE | M1 | FASTER | unexplained | 5 | fragmented-100000, sparse-d4-10000 | latency: -93.9 % to -39.9 % |
| G1 | PG-CTE | M2 | FASTER | unexplained | 3 | fragmented-100000, sparse-d4-10000 | latency: -46.1 % to -25.5 % |
| G1 | PG-CTE | M3 | FASTER | unexplained | 6 | fragmented-100000, sparse-d4-10000 | latency: -92.2 % to -29.4 % |
| G1 | PG-CTE | MH | FASTER | unexplained | 5 | fragmented-100000 | latency: -99.8 % to -98.9 %; throughput: +70.9 % |
| G1 | PG-CTE | R16 | FASTER | unexplained | 1 | fragmented-100000 | latency: -37.2 % |
| G1 | PG-CTE | U-B1 | SMALLER | unexplained | 2 | sparse-d4-10000 | stack_cores_mean: -27.5 %; stack_cpu_s_per_ok: -27.2 % |
| G1 | PG-CTE | U-B16 | SMALLER | unexplained | 1 | sparse-d4-1000000 | stack_cores_mean: -13.2 % |
| G1 | PG-CTE | U-bridge | FASTER | unexplained | 4 | hub-1000000, sparse-d4-10000 | latency: -37.1 %; rw_after_cut_us: -38.7 %; rw_after_link_us: -40 % to -36.9 % |
| G1-R | PG-CTE | U-bridge | FASTER | unexplained | 1 | snap-amazon | rw_after_link_us: -23.7 % |
| G2 | PG-CTE-U | U-B1 | SMALLER | unexplained | 4 | hub-100000, sparse-d4-100000 | stack_cores_mean: -38.7 % to -38.1 %; stack_cpu_s_per_ok: -39.9 % to -37.7 % |
| G2 | PG-CTE-U | U-B16 | SMALLER | unexplained | 2 | hub-100000, sparse-d4-100000 | stack_cores_mean: -15.5 % to -13.4 % |

### 6.1 What the evidence does establish, apart from any mechanism

**High mixed load (MH).** Most section 6 cells are N4J-CY in MH. "Unexplained" refers to the
cause. Three facts about these cells are established by the evidence:
- **K-CF-D did not answer every offered request.** MH runs open loop at a fixed rate. The load tool
  allows at most 256 requests in flight. A request that finds 256 outstanding is recorded as
  `not_sent`, and counts as a failure (PLAN 8.2). On most G1 graphs, K-CF-D left a large share of
  the offered requests `not_sent`, while N4J-CY answered all or nearly all of them (table below).
- **Latency runs from the intended send time** (PLAN 8.2). The time a request waits in the client's
  queue counts against the system. K-CF-D's MH percentiles therefore include that client-side
  backlog. They describe what a client would see at that rate, not the server's processing time
  alone.
- **The load tool was not the limit in these cells.** On every graph where N4J-CY or PG-CTE is
  FASTER in MH, no round of that arm or of K-CF-D was CLIENT_LIMITED (table below). The same 64
  connections, in-flight budget and dispatcher served every arm.

**CLIENT_LIMITED rounds in MH.** Other rows of the table do have them: every PG-CTE round except on
fragmented-100000, and every N4J-CY round on snap-amazon, snap-roadpa-1m and ring-100000. The
recorded reason is always a send-time lateness p99 above 1 ms, never the load tool's CPU limit
(PLAN 9.4). For those rows the throughput is a lower bound, and the latency is reported but not
used in any ratio, class or statement. This includes N4J-CY on snap-amazon: its lower Q+s latency,
which section 1.1 describes, is not evidence for a comparison.

**Correction (2026-12-23).** The first published version of this report showed 0 in the
"CLIENT_LIMITED rounds" column for every arm, and said here that no round of these stages was
CLIENT_LIMITED. The report generator read the flag from a metric whose rounds do not carry it. The
analyzer's classes used the right flag, so [`CELLS.md`](CELLS.md), every class and every statement
of section 1.2 are unchanged.

<!-- table mh-context, generated: do not edit -->
| Session | Block | Dataset | Arm | Offered/s | Answered % | Not sent % | Correct/s | CLIENT_LIMITED rounds | Q+s p50 µs (from intended send) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| S2 | G1 | hub-1000000 | K-CF-D | 10,200 | 70.1 | 29.9 | 7,160 | 0/6 | 31,400 |
| S2 | G1 | hub-1000000 | N4J-CY | 10,200 | 100 | 0 (none recorded) | 10,200 | 0/5 | 178 |
| S2 | G1 | hub-1000000 | PG-CTE | 10,200 | 0.521 | 98.4 | 53.2 | 6/6 | 1,360,000 |
| S2 | G1 | sparse-d4-1000000 | K-CF-D | 7,270 | 98.3 | 1.72 | 7,140 | 0/6 | 6,830 |
| S2 | G1 | sparse-d4-1000000 | N4J-CY | 7,270 | 100 | 0 (none recorded) | 7,270 | 0/6 | 102 |
| S2 | G1 | sparse-d4-1000000 | PG-CTE | 7,270 | 1.88 | 97 | 137 | 6/6 | 289,000 |
| S2 | G1-R | snap-amazon | K-CF-D | 4,740 | 100 | 0 (none recorded) | 4,740 | 0/6 | 1,250 |
| S2 | G1-R | snap-amazon | N4J-CY | 4,740 | 100 | 0 (none recorded) | 4,740 | 6/6 | 266 |
| S2 | G1-R | snap-amazon | PG-CTE | 4,740 | 1.88 | 93.7 | 89 | 6/6 | 1,850,000 |
| S2 | G1-R | snap-roadpa-1m | K-CF-D | 5,620 | 100 | 0.335 | 5,620 | 0/6 | 1,900 |
| S2 | G1-R | snap-roadpa-1m | N4J-CY | 5,620 | 3.65 | 92.9 | 206 | 6/6 | 381,000 |
| S2 | G1-R | snap-roadpa-1m | PG-CTE | 5,620 | 2.3 | 93.8 | 129 | 6/6 | 292,000 |
| S2 | G1-R | snap-webgoogle | K-CF-D | 5,400 | 100 | 0 (none recorded) | 5,400 | 0/6 | 1,680 |
| S2 | G1-R | snap-webgoogle | N4J-CY | 5,400 | 100 | 0 (none recorded) | 5,400 | 0/6 | 320 |
| S2 | G1-R | snap-webgoogle | PG-CTE | 5,400 | 1.79 | 94.3 | 96.7 | 6/6 | 1,300,000 |
| S3 | G1 | hub-100000 | K-CF-D | 11,700 | 62.1 | 37.8 | 7,270 | 0/6 | 32,500 |
| S3 | G1 | hub-100000 | N4J-CY | 11,700 | 100 | 0 (none recorded) | 11,700 | 0/6 | 122 |
| S3 | G1 | hub-100000 | PG-CTE | 11,700 | 0.895 | 98.5 | 105 | 6/6 | 1,420,000 |
| S3 | G1 | ring-100000 | K-CF-D | 5,580 | 100 | 4.74 | 5,580 | 0/6 | 2,060 |
| S3 | G1 | ring-100000 | N4J-CY | 5,580 | 96.1 | 3.77 | 5,360 | 6/6 | 338 |
| S3 | G1 | ring-100000 | PG-CTE | 5,580 | 48.9 | 49.6 | 2,730 | 5/5 | 46,700 |
| S3 | G1 | sparse-d16-100000 | K-CF-D | 10,300 | 60.9 | 39.1 | 6,280 | 0/6 | 37,600 |
| S3 | G1 | sparse-d16-100000 | N4J-CY | 10,300 | 97.3 | 8.87 | 10,000 | 0/6 | 128 |
| S3 | G1 | sparse-d16-100000 | PG-CTE | 10,300 | 1.42 | 98.3 | 146 | 6/6 | 1,370,000 |
| S3 | G1 | sparse-d4-10000 | K-CF-D | 11,400 | 65 | 34.8 | 7,390 | 0/6 | 31,400 |
| S3 | G1 | sparse-d4-10000 | N4J-CY | 11,400 | 100 | 0 (none recorded) | 11,400 | 0/6 | 94.5 |
| S3 | G1 | sparse-d4-10000 | PG-CTE | 11,400 | 7.14 | 92.6 | 811 | 6/6 | 268,000 |
| S3 | G1 | sparse-d4-100000 | K-CF-D | 14,200 | 51.2 | 48.7 | 7,300 | 0/6 | 32,800 |
| S3 | G1 | sparse-d4-100000 | N4J-CY | 14,200 | 95.6 | 4.42 | 13,600 | 0/6 | 96.5 |
| S3 | G1 | sparse-d4-100000 | PG-CTE | 14,200 | 1.05 | 98.5 | 149 | 6/6 | 1,040,000 |
| S4 | G1 | fragmented-100000 | K-CF-D | 13,100 | 58.5 | 41.3 | 7,640 | 0/6 | 30,400 |
| S4 | G1 | fragmented-100000 | N4J-CY | 13,100 | 100 | 0 (none recorded) | 13,100 | 0/6 | 84.5 |
| S4 | G1 | fragmented-100000 | PG-CTE | 13,100 | 100 | 0 (none recorded) | 13,100 | 0/6 | 98.5 |

Each column is a separate median over the rounds, computed by the analyzer for that metric alone.
The shares of one row, answered and not sent, therefore need not add up to 100 %.

**Product issues.** The behaviour is tracked in two product issues, which diagnose it outside the
campaign:
- [knotrel/knotrel#446](https://github.com/knotrel/knotrel/issues/446): saturation under high mixed
  load in durable mode (requests not sent at `R_high`);
- [knotrel/knotrel#445](https://github.com/knotrel/knotrel/issues/445): query latency and CPU under
  concurrent durable updates, seen on fragmented graphs. Most of the M1–M3 cells above are on the
  graphs where the offered rate was highest.

**Hypothesis, not a finding:** durable updates hold the graph's exclusive lock through the log
sync, so the durable write path serializes the queries behind it. This would fit the pattern: a
ceiling on answered requests whatever the graph, and the in-memory engine (K-CF-M, G2) showing no
such loss. **The campaign's evidence does not test it.** It is to be confirmed or refuted by the
profiling in knotrel#446 and #445, and until then every cell stays **unexplained**.

**Other section 6 cells.** PG-BFS with 16 clients (R16), PostgreSQL in single updates and the
bridge sequence (U), and PG-CTE-U in single updates (G2) have no established context beyond their
cells.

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

PLAN 12.4 puts the durable source of truth (G1) and the derived services (G3) side by side, on the
graphs and stages both groups ran. These are absolute medians only: no ratio, no class, no pairing.
They come from different windows and different contracts.
- **Each group's open-loop rate comes from its own arms** (PLAN 8.1), so M1 and M2 ran at very
  different offered rates in G1 and G3. The offered rate is the first row of each stage. A latency
  at a different rate is not a like-for-like comparison.
- R16 is closed loop with 16 clients in both groups.

<!-- table g1-g3, generated: do not edit -->
| Dataset | Stage | Class | Metric | Unit | G1 medians (durable source of truth) | G3 medians (derived service) | Sessions |
| --- | --- | --- | --- | --- | --- | --- | --- |
| hub-100000 | M1 | - | offered_per_s | requests/s | K-CF-D 11.8; N4J-CY 11.8; PG-BFS 11.8; PG-CTE 11.8 | N4J-GDS 4,160; PGK-F 4,160 | S3, S5a4 |
| hub-100000 | M1 | - | throughput_ok_per_s | requests/s | K-CF-D 11.8; N4J-CY 11.8; PG-BFS 11.8; PG-CTE 11.8 | N4J-GDS 4,160; PGK-F 4,160 | S3, S5a4 |
| hub-100000 | M1 | Q+l | latency_p50_us | µs | K-CF-D 143; N4J-CY 391; PG-BFS 2,020; PG-CTE 279,000 | N4J-GDS 202; PGK-F 60 | S3, S5a4 |
| hub-100000 | M1 | Q+s | latency_p50_us | µs | K-CF-D 134; N4J-CY 294; PG-BFS 1,510; PG-CTE 29,100 | N4J-GDS 202; PGK-F 60 | S3, S5a4 |
| hub-100000 | M2 | - | offered_per_s | requests/s | K-CF-D 21.6; N4J-CY 21.6; PG-CTE 21.6 | N4J-GDS 629; PGK-F 629 | S3, S5a4 |
| hub-100000 | M2 | - | throughput_ok_per_s | requests/s | K-CF-D 21.6; N4J-CY 21.6; PG-CTE 21.6 | N4J-GDS 629; PGK-F 629 | S3, S5a4 |
| hub-100000 | M2 | Q+l | latency_p50_us | µs | K-CF-D 130; N4J-CY 304; PG-CTE 203,000 | N4J-GDS 174; PGK-F 79.5 | S3, S5a4 |
| hub-100000 | M2 | Q+s | latency_p50_us | µs | K-CF-D 128; N4J-CY 272; PG-CTE 16,100 | N4J-GDS 172; PGK-F 80 | S3, S5a4 |
| hub-100000 | R16 | - | throughput_ok_per_s | requests/s | K-CF-D 107,000; N4J-CY 41,900; PG-BFS 10,700; PG-CTE 55.5 | N4J-GDS 31,000; PGK-F 103,000 | S3, S5a4 |
| hub-100000 | R16 | Q+l | latency_p50_us | µs | K-CF-D 143; N4J-CY 328; PG-BFS 1,500; PG-CTE 540,000 | N4J-GDS 308; PGK-F 148 | S3, S5a4 |
| hub-100000 | R16 | Q+s | latency_p50_us | µs | K-CF-D 144; N4J-CY 310; PG-BFS 874; PG-CTE 37,600 | N4J-GDS 308; PGK-F 148 | S3, S5a4 |
| sparse-d4-100000 | M1 | - | offered_per_s | requests/s | K-CF-D 14.9; N4J-CY 14.9; PG-BFS 14.9; PG-CTE 14.9 | N4J-GDS 4,160; PGK-F 4,160 | S3, S5a4 |
| sparse-d4-100000 | M1 | - | throughput_ok_per_s | requests/s | K-CF-D 14.9; N4J-CY 14.9; PG-BFS 14.9; PG-CTE 14.9 | N4J-GDS 4,160; PGK-F 4,160 | S3, S5a4 |
| sparse-d4-100000 | M1 | Q+l | latency_p50_us | µs | K-CF-D 126; N4J-CY 380; PG-BFS 5,300; PG-CTE 134,000 | N4J-GDS 154; PGK-F 60 | S3, S5a4 |
| sparse-d4-100000 | M1 | Q+s | latency_p50_us | µs | K-CF-D 131; N4J-CY 236; PG-BFS 480; PG-CTE 451 | N4J-GDS 154; PGK-F 60 | S3, S5a4 |
| sparse-d4-100000 | M2 | - | offered_per_s | requests/s | K-CF-D 26.2; N4J-CY 26.2; PG-CTE 26.2 | N4J-GDS 626; PGK-F 626 | S3, S5a4 |
| sparse-d4-100000 | M2 | - | throughput_ok_per_s | requests/s | K-CF-D 26.2; N4J-CY 26.2; PG-CTE 26.2 | N4J-GDS 626; PGK-F 626 | S3, S5a4 |
| sparse-d4-100000 | M2 | Q+l | latency_p50_us | µs | K-CF-D 125; N4J-CY 390; PG-CTE 109,000 | N4J-GDS 146; PGK-F 80 | S3, S5a4 |
| sparse-d4-100000 | M2 | Q+s | latency_p50_us | µs | K-CF-D 124; N4J-CY 214; PG-CTE 515 | N4J-GDS 146; PGK-F 80 | S3, S5a4 |
| sparse-d4-100000 | R16 | - | throughput_ok_per_s | requests/s | K-CF-D 107,000; N4J-CY 41,600; PG-BFS 4,780; PG-CTE 72 | N4J-GDS 31,600; PGK-F 103,000 | S3, S5a4 |
| sparse-d4-100000 | R16 | Q+l | latency_p50_us | µs | K-CF-D 144; N4J-CY 460; PG-BFS 6,910; PG-CTE 335,000 | N4J-GDS 302; PGK-F 149 | S3, S5a4 |
| sparse-d4-100000 | R16 | Q+s | latency_p50_us | µs | K-CF-D 144; N4J-CY 258; PG-BFS 236; PG-CTE 606 | N4J-GDS 302; PGK-F 149 | S3, S5a4 |

Appendix E has the same view for every query class and every metric both groups share. It also
has the analyzer's own trade-off rows, which cover G3's stage L. Stage L does not exist in G1, so
the G1 side of those rows reads "not measured in G1".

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
- **Knotrel durable under mixed load:** query latency under concurrent durable updates, and the
  ceiling on answered requests at the high rate (section 6.1;
  [knotrel/knotrel#445](https://github.com/knotrel/knotrel/issues/445),
  [knotrel/knotrel#446](https://github.com/knotrel/knotrel/issues/446)). The mechanism is not
  established.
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

**Seeds.** The campaign seed and every window's order seed are in Appendix F. A4's seeds are the
first 31 bits of SHA-256 of `"1518:<window>"`.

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

**Evidence.** The raw evidence is kept on the qualification host, under
`evidence/ext-connectivity-v1.7.0-formal.noindex/`, one directory per session, each with its
session record and checksums. It is **not archived yet**, and no date is set. When it is archived,
it goes to `knotrel/knotrel-qualification-evidence`, a **private** repository, so the raw records
will not be public either. What is public is this repository: the plan, the freeze record and its
addenda with every hash, the specifications and seeds, the scripts, the analyses' checksums, this
report and [`CELLS.md`](CELLS.md).

**What a third party can rebuild from what is public:**
- the generated datasets and traces, from the generators and seeds, checked against the hashes in
  FREEZE.json;
- the real-world graphs, from the original SNAP downloads with `scripts/xcomp_r4_rebuild.sh`,
  checked against [`r4/SHA256SUMS`](../r4/SHA256SUMS);
- the load tool and the feeder, from the recorded commits and toolchain. Their recorded SHA-256
  identify the measured binaries; a rebuild matches them only where the build is reproducible;
- a new run of any window on their own host, with the same specifications, and its analysis with
  the same analyzer.

**What a third party cannot rebuild or check:**
- **the raw records of this campaign** (per-request records, resource samples, logs, final
  states) and the analyses behind this report. They are on the host, not public. The analyses'
  SHA-256 are in [`ANALYSES.json`](ANALYSES.json), so a later archive can be matched to this report,
  but the values cannot be re-derived without the records;
- **the pristine copies, byte for byte** (PostgreSQL data directories, Neo4j stores, Knotrel durable
  data). They can be rebuilt from the datasets with the recorded procedure, but those files carry
  timestamps, identifiers and page layouts, so their hashes would not match the recorded ones;
- **the product binaries, if a vendor withdraws them**: Neo4j Community 2026.11.0 and its GDS
  plugin, Postgres.app 2.9.7-18, Temurin 21.0.13.1 and the Knotrel v1.7.0 release. Their hashes are
  in FREEZE.json; the files come from the vendors;
- **the exact timings**, which no rerun reproduces (below).

**What is not reproduced exactly.** Timings on another run or host are not reproduced exactly.
They are bounded by:
- independent process runs;
- balanced orders (Williams designs, ABBA quartets, rotated block I order);
- the rounds and their order-statistic intervals (96.9 % for 6, 99.2 % for 8);
- the margins of PLAN 12.2;
- the interference gate that marks an observation INVALID.

The spread over rounds is in every cell of [`CELLS.md`](CELLS.md).

The windows behind this report, with their status and use, are in Appendix F.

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

## Appendix B. Every cell where a PostgreSQL or Neo4j arm is better (section 6)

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

## Appendix C. Correctness in full (section 3)

### C.1 Wrong and stale answers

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
| G1 | hub-1000000 | K-CF-D | 0 | 0 | 0 | 0 | 10 |
| G1 | hub-1000000 | N4J-CY | 0 | 0 | 0 | 0 | 10 |
| G1 | hub-1000000 | PG-BFS | 0 | 0 | 0 | 0 | 3 |
| G1 | hub-1000000 | PG-CTE | 0 | 0 | 0 | 0 | 10 |
| G1 | ring-100000 | K-CF-D | 0 | 0 | 0 | 0 | 10 |
| G1 | ring-100000 | N4J-CY | 0 | 0 | 0 | 0 | 10 |
| G1 | ring-100000 | PG-BFS | 0 | 0 | 0 | 0 | 3 |
| G1 | ring-100000 | PG-CTE | 0 | 0 | 0 | 0 | 10 |
| G1 | sparse-d16-100000 | K-CF-D | 0 | 0 | 0 | 0 | 10 |
| G1 | sparse-d16-100000 | N4J-CY | 0 | 0 | 0 | 0 | 10 |
| G1 | sparse-d16-100000 | PG-BFS | 0 | 0 | 0 | 0 | 3 |
| G1 | sparse-d16-100000 | PG-CTE | 0 | 0 | 0 | 0 | 10 |
| G1 | sparse-d4-10000 | K-CF-D | 0 | 0 | 0 | 0 | 10 |
| G1 | sparse-d4-10000 | N4J-CY | 0 | 0 | 0 | 0 | 10 |
| G1 | sparse-d4-10000 | PG-BFS | 0 | 0 | 0 | 0 | 3 |
| G1 | sparse-d4-10000 | PG-CTE | 0 | 0 | 0 | 0 | 10 |
| G1 | sparse-d4-100000 | K-CF-D | 0 | 0 | 0 | 0 | 10 |
| G1 | sparse-d4-100000 | N4J-CY | 0 | 0 | 0 | 0 | 10 |
| G1 | sparse-d4-100000 | PG-BFS | 0 | 0 | 0 | 0 | 3 |
| G1 | sparse-d4-100000 | PG-CTE | 0 | 0 | 0 | 0 | 10 |
| G1 | sparse-d4-1000000 | K-CF-D | 0 | 0 | 0 | 0 | 10 |
| G1 | sparse-d4-1000000 | N4J-CY | 0 | 0 | 0 | 0 | 10 |
| G1 | sparse-d4-1000000 | PG-BFS | 0 | 0 | 0 | 0 | 3 |
| G1 | sparse-d4-1000000 | PG-CTE | 0 | 0 | 0 | 0 | 10 |
| G1-R | snap-amazon | K-CF-D | 0 | 0 | 0 | 0 | 10 |
| G1-R | snap-amazon | N4J-CY | 0 | 0 | 0 | 0 | 10 |
| G1-R | snap-amazon | PG-BFS | 0 | 0 | 0 | 0 | 3 |
| G1-R | snap-amazon | PG-CTE | 0 | 0 | 0 | 0 | 10 |
| G1-R | snap-roadpa-1m | K-CF-D | 0 | 0 | 0 | 0 | 10 |
| G1-R | snap-roadpa-1m | N4J-CY | 0 | 0 | 0 | 0 | 10 |
| G1-R | snap-roadpa-1m | PG-BFS | 0 | 0 | 0 | 0 | 3 |
| G1-R | snap-roadpa-1m | PG-CTE | 0 | 0 | 0 | 0 | 10 |
| G1-R | snap-webgoogle | K-CF-D | 0 | 0 | 0 | 0 | 10 |
| G1-R | snap-webgoogle | N4J-CY | 0 | 0 | 0 | 0 | 10 |
| G1-R | snap-webgoogle | PG-BFS | 0 | 0 | 0 | 0 | 3 |
| G1-R | snap-webgoogle | PG-CTE | 0 | 0 | 0 | 0 | 10 |
| G2 | hub-100000 | K-CF-M | 0 | 0 | 0 | 0 | 8 |
| G2 | hub-100000 | PG-CTE-U | 0 | 0 | 0 | 0 | 8 |
| G2 | sparse-d4-100000 | K-CF-M | 0 | 0 | 0 | 0 | 16 |
| G2 | sparse-d4-100000 | PG-CTE-U | 0 | 0 | 0 | 0 | 16 |
| G3 | hub-100000 | N4J-GDS | 0 | 0 | 156 | 1,140 | 4 |
| G3 | hub-100000 | PGK-F | 0 | 0 | 44 | 361 | 4 |
| G3 | sparse-d4-100000 | N4J-GDS | 0 | 0 | 171 | 1,267 | 4 |
| G3 | sparse-d4-100000 | PGK-F | 0 | 0 | 63 | 510 | 4 |
| K | hub-100000 | K-BFS-D | 0 | 0 | 0 | 0 | 14 |
| K | hub-100000 | K-CF-D | 0 | 0 | 0 | 0 | 14 |
| K | ring-100000 | K-BFS-D | 0 | 0 | 0 | 0 | 14 |
| K | ring-100000 | K-CF-D | 0 | 0 | 0 | 0 | 14 |
| K | sparse-d4-100000 | K-BFS-D | 0 | 0 | 0 | 0 | 14 |
| K | sparse-d4-100000 | K-CF-D | 0 | 0 | 0 | 0 | 14 |

### C.2 G3 stale-bound sensitivity

<!-- table g3-sensitivity, generated: do not edit -->
| Session | Arm | Dataset | Stage | Rule | Wrong: sum over rounds | Stale: sum over rounds | Would be NOT_EQUIVALENT | Largest marker lag in any round (ms) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| S5a4 | N4J-GDS | hub-100000 | M1 | 1 s (main) | 0 | 1,070 | no | 107 |
| S5a4 | N4J-GDS | hub-100000 | M1 | 250 ms | 0 | 1,070 | no | 107 |
| S5a4 | N4J-GDS | hub-100000 | M1 | literal (largest marker lag) | 92 | 978 | yes | 107 |
| S5a4 | N4J-GDS | hub-100000 | M2 | 1 s (main) | 0 | 70 | no | 99 |
| S5a4 | N4J-GDS | hub-100000 | M2 | 250 ms | 0 | 70 | no | 99 |
| S5a4 | N4J-GDS | hub-100000 | M2 | literal (largest marker lag) | 0 | 70 | no | 99 |
| S5a4 | N4J-GDS | sparse-d4-100000 | M1 | 1 s (main) | 0 | 1,220 | no | 117 |
| S5a4 | N4J-GDS | sparse-d4-100000 | M1 | 250 ms | 0 | 1,220 | no | 117 |
| S5a4 | N4J-GDS | sparse-d4-100000 | M1 | literal (largest marker lag) | 38 | 1,182 | yes | 117 |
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

### C.3 Observations not used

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

### C.4 INSUFFICIENT_SAMPLE cells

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

## Appendix D. Block I in full (section 5.1)

Median and range of the 3 repetitions, in seconds, with no interval.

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

## Appendix E. Trade-off view in full (section 7)

### E.1 G1 and G3 side by side, every shared metric

<!-- table g1-g3-all, generated: do not edit -->
| Dataset | Stage | Class | Metric | Unit | G1 medians (durable source of truth) | G3 medians (derived service) | Sessions |
| --- | --- | --- | --- | --- | --- | --- | --- |
| hub-100000 | M1 | - | ambiguous_share | % | K-CF-D 0; N4J-CY 0; PG-BFS 0; PG-CTE 0 | N4J-GDS 0.0215; PGK-F 0.0165 | S3, S5a4 |
| hub-100000 | M1 | - | file_cache_delta_bytes | bytes | K-CF-D 98,300; N4J-CY -28,200,000; PG-BFS 1,060,000; PG-CTE 1,100,000 | N4J-GDS -20,800,000; PGK-F 35,100,000 | S3, S5a4 |
| hub-100000 | M1 | - | host_anon_increase_steady_bytes | bytes | K-CF-D 121,000,000; N4J-CY 2,890,000,000; PG-BFS 422,000,000; PG-CTE 1,240,000,000 | N4J-GDS 2,920,000,000; PGK-F 1,020,000,000 | S3, S5a4 |
| hub-100000 | M1 | - | intermediate_answers | count | K-CF-D 0; N4J-CY 0; PG-BFS 0; PG-CTE 0 | N4J-GDS 0; PGK-F 0 | S3, S5a4 |
| hub-100000 | M1 | - | load_cores_mean | cores | K-CF-D 0.998; N4J-CY 0.998; PG-BFS 0.999; PG-CTE 0.997 | N4J-GDS 0.917; PGK-F 1.02 | S3, S5a4 |
| hub-100000 | M1 | - | offered_per_s | requests/s | K-CF-D 11.8; N4J-CY 11.8; PG-BFS 11.8; PG-CTE 11.8 | N4J-GDS 4,160; PGK-F 4,160 | S3, S5a4 |
| hub-100000 | M1 | - | retried | count | K-CF-D 0; N4J-CY 0; PG-BFS 0; PG-CTE 0 | N4J-GDS 0; PGK-F 0 | S3, S5a4 |
| hub-100000 | M1 | - | stack_cores_mean | cores | K-CF-D 0.000948; N4J-CY 0.00852; PG-BFS 0.0152; PG-CTE 1.55 | N4J-GDS 3.43; PGK-F 0.197 | S3, S5a4 |
| hub-100000 | M1 | - | stack_cpu_s_per_ok | CPU s/request | K-CF-D 7.99e-05; N4J-CY 0.000717; PG-BFS 0.00128; PG-CTE 0.131 | N4J-GDS 0.000817; PGK-F 4.7e-05 | S3, S5a4 |
| hub-100000 | M1 | - | stack_disk_written_bytes | bytes | K-CF-D 197,000; N4J-CY 180,000; PG-BFS 238,000; PG-CTE 205,000 | N4J-GDS 62,400,000; PGK-F 94,600,000 | S3, S5a4 |
| hub-100000 | M1 | - | stack_rss_steady_bytes | bytes | K-CF-D 87,400,000; N4J-CY 2,920,000,000; PG-BFS 2,070,000,000; PG-CTE 5,610,000,000 | N4J-GDS 2,970,000,000; PGK-F 1,290,000,000 | S3, S5a4 |
| hub-100000 | M1 | - | stack_total_steady_bytes | bytes | K-CF-D 71,000,000; N4J-CY 2,840,000,000; PG-BFS 1,720,000,000; PG-CTE 5,310,000,000 | N4J-GDS 2,880,000,000; PGK-F 686,000,000 | S3, S5a4 |
| hub-100000 | M1 | - | stack_total_upper_steady_bytes | bytes | K-CF-D 71,000,000; N4J-CY 2,840,000,000; PG-BFS 3,960,000,000; PG-CTE 7,560,000,000 | N4J-GDS 2,880,000,000; PGK-F 2,930,000,000 | S3, S5a4 |
| hub-100000 | M1 | - | stale_answers | count | K-CF-D 0; N4J-CY 0; PG-BFS 0; PG-CTE 0 | N4J-GDS 134; PGK-F 42 | S3, S5a4 |
| hub-100000 | M1 | - | stale_share | % | K-CF-D 0; N4J-CY 0; PG-BFS 0; PG-CTE 0 | N4J-GDS 0.17; PGK-F 0.0532 | S3, S5a4 |
| hub-100000 | M1 | - | success_pct | % | K-CF-D 100; N4J-CY 100; PG-BFS 100; PG-CTE 100 | N4J-GDS 100; PGK-F 100 | S3, S5a4 |
| hub-100000 | M1 | - | throughput_correct_per_s | requests/s | K-CF-D 11.8; N4J-CY 11.8; PG-BFS 11.8; PG-CTE 11.8 | N4J-GDS 4,160; PGK-F 4,160 | S3, S5a4 |
| hub-100000 | M1 | - | throughput_ok_per_s | requests/s | K-CF-D 11.8; N4J-CY 11.8; PG-BFS 11.8; PG-CTE 11.8 | N4J-GDS 4,160; PGK-F 4,160 | S3, S5a4 |
| hub-100000 | M1 | - | wrong_answers | count | K-CF-D 0; N4J-CY 0; PG-BFS 0; PG-CTE 0 | N4J-GDS 0; PGK-F 0 | S3, S5a4 |
| hub-100000 | M1 | Q+l | latency_max_us | µs | K-CF-D 220; N4J-CY 674; PG-BFS 4,930; PG-CTE 442,000 | N4J-GDS 27,400; PGK-F 231 | S3, S5a4 |
| hub-100000 | M1 | Q+l | latency_p50_us | µs | K-CF-D 143; N4J-CY 391; PG-BFS 2,020; PG-CTE 279,000 | N4J-GDS 202; PGK-F 60 | S3, S5a4 |
| hub-100000 | M1 | Q+l | latency_p95_us | µs | K-CF-D 198; N4J-CY 593; PG-BFS 4,560; PG-CTE 412,000 | N4J-GDS 644; PGK-F 88 | S3, S5a4 |
| hub-100000 | M1 | Q+l | latency_p99_us | µs | K-CF-D 220; N4J-CY 674; PG-BFS 4,930; PG-CTE 442,000 | N4J-GDS 2,970; PGK-F 107 | S3, S5a4 |
| hub-100000 | M1 | Q+s | latency_max_us | µs | K-CF-D 254; N4J-CY 746; PG-BFS 4,680; PG-CTE 228,000 | N4J-GDS 28,300; PGK-F 430 | S3, S5a4 |
| hub-100000 | M1 | Q+s | latency_p50_us | µs | K-CF-D 134; N4J-CY 294; PG-BFS 1,510; PG-CTE 29,100 | N4J-GDS 202; PGK-F 60 | S3, S5a4 |
| hub-100000 | M1 | Q+s | latency_p95_us | µs | K-CF-D 208; N4J-CY 610; PG-BFS 3,310; PG-CTE 138,000 | N4J-GDS 659; PGK-F 88 | S3, S5a4 |
| hub-100000 | M1 | Q+s | latency_p99_us | µs | K-CF-D 238; N4J-CY 682; PG-BFS 4,470; PG-CTE 214,000 | N4J-GDS 2,960; PGK-F 106 | S3, S5a4 |
| hub-100000 | M1 | Q-br | latency_max_us | µs | K-CF-D 342; N4J-CY 938; PG-BFS 583; PG-CTE 380,000 | N4J-GDS 24,000; PGK-F 332 | S3, S5a4 |
| hub-100000 | M1 | Q-br | latency_p50_us | µs | K-CF-D 146; N4J-CY 250; PG-BFS 282; PG-CTE 269 | N4J-GDS 202; PGK-F 57 | S3, S5a4 |
| hub-100000 | M1 | Q-br | latency_p95_us | µs | K-CF-D 342; N4J-CY 938; PG-BFS 583; PG-CTE 380,000 | N4J-GDS 643; PGK-F 86 | S3, S5a4 |
| hub-100000 | M1 | Q-br | latency_p99_us | µs | K-CF-D 342; N4J-CY 938; PG-BFS 583; PG-CTE 380,000 | N4J-GDS 2,610; PGK-F 105 | S3, S5a4 |
| hub-100000 | M1 | Q-l>s | latency_max_us | µs | K-CF-D 230; N4J-CY 552; PG-BFS 1,800; PG-CTE 517,000 | N4J-GDS 26,800; PGK-F 347 | S3, S5a4 |
| hub-100000 | M1 | Q-l>s | latency_p50_us | µs | K-CF-D 136; N4J-CY 266; PG-BFS 342; PG-CTE 397,000 | N4J-GDS 203; PGK-F 58.5 | S3, S5a4 |
| hub-100000 | M1 | Q-l>s | latency_p95_us | µs | K-CF-D 211; N4J-CY 498; PG-BFS 1,500; PG-CTE 508,000 | N4J-GDS 637; PGK-F 87 | S3, S5a4 |
| hub-100000 | M1 | Q-l>s | latency_p99_us | µs | K-CF-D 230; N4J-CY 552; PG-BFS 1,800; PG-CTE 517,000 | N4J-GDS 2,790; PGK-F 104 | S3, S5a4 |
| hub-100000 | M1 | Q-s>l | latency_max_us | µs | K-CF-D 216; N4J-CY 602; PG-BFS 1,490; PG-CTE 984 | N4J-GDS 21,500; PGK-F 263 | S3, S5a4 |
| hub-100000 | M1 | Q-s>l | latency_p50_us | µs | K-CF-D 135; N4J-CY 252; PG-BFS 279; PG-CTE 271 | N4J-GDS 202; PGK-F 59 | S3, S5a4 |
| hub-100000 | M1 | Q-s>l | latency_p95_us | µs | K-CF-D 206; N4J-CY 516; PG-BFS 1,450; PG-CTE 608 | N4J-GDS 640; PGK-F 87.5 | S3, S5a4 |
| hub-100000 | M1 | Q-s>l | latency_p99_us | µs | K-CF-D 216; N4J-CY 602; PG-BFS 1,490; PG-CTE 984 | N4J-GDS 2,700; PGK-F 106 | S3, S5a4 |
| hub-100000 | M1 | update | latency_max_us | µs | K-CF-D 4,540; N4J-CY 5,050; PG-BFS 4,990; PG-CTE 5,040 | N4J-GDS 69,900; PGK-F 20,000 | S3, S5a4 |
| hub-100000 | M1 | update | latency_p50_us | µs | K-CF-D 3,480; N4J-CY 3,890; PG-BFS 4,060; PG-CTE 3,620 | N4J-GDS 4,380; PGK-F 3,600 | S3, S5a4 |
| hub-100000 | M1 | update | latency_p95_us | µs | K-CF-D 4,540; N4J-CY 5,050; PG-BFS 4,990; PG-CTE 5,040 | N4J-GDS 9,860; PGK-F 8,280 | S3, S5a4 |
| hub-100000 | M1 | update | latency_p99_us | µs | K-CF-D 4,540; N4J-CY 5,050; PG-BFS 4,990; PG-CTE 5,040 | N4J-GDS 15,000; PGK-F 11,300 | S3, S5a4 |
| hub-100000 | M2 | - | ambiguous_share | % | K-CF-D 0; N4J-CY 0; PG-CTE 0 | N4J-GDS 0; PGK-F 0 | S3, S5a4 |
| hub-100000 | M2 | - | file_cache_delta_bytes | bytes | K-CF-D 81,900; N4J-CY -6,820,000; PG-CTE 1,110,000 | N4J-GDS -11,600,000; PGK-F 9,190,000 | S3, S5a4 |
| hub-100000 | M2 | - | host_anon_increase_steady_bytes | bytes | K-CF-D 123,000,000; N4J-CY 2,890,000,000; PG-CTE 1,150,000,000 | N4J-GDS 2,940,000,000; PGK-F 1,050,000,000 | S3, S5a4 |
| hub-100000 | M2 | - | intermediate_answers | count | K-CF-D 0; N4J-CY 0; PG-CTE 0 | N4J-GDS 0; PGK-F 0 | S3, S5a4 |
| hub-100000 | M2 | - | load_cores_mean | cores | K-CF-D 0.998; N4J-CY 0.998; PG-CTE 0.998 | N4J-GDS 0.982; PGK-F 0.995 | S3, S5a4 |
| hub-100000 | M2 | - | offered_per_s | requests/s | K-CF-D 21.6; N4J-CY 21.6; PG-CTE 21.6 | N4J-GDS 629; PGK-F 629 | S3, S5a4 |
| hub-100000 | M2 | - | retried | count | K-CF-D 0; N4J-CY 0; PG-CTE 0 | N4J-GDS 0; PGK-F 0 | S3, S5a4 |
| hub-100000 | M2 | - | stack_cores_mean | cores | K-CF-D 0.00195; N4J-CY 0.015; PG-CTE 1.15 | N4J-GDS 2.07; PGK-F 0.0711 | S3, S5a4 |
| hub-100000 | M2 | - | stack_cpu_s_per_ok | CPU s/request | K-CF-D 8.93e-05; N4J-CY 0.000686; PG-CTE 0.0528 | N4J-GDS 0.00325; PGK-F 0.000112 | S3, S5a4 |
| hub-100000 | M2 | - | stack_disk_written_bytes | bytes | K-CF-D 3,770,000; N4J-CY 3,830,000; PG-CTE 6,020,000 | N4J-GDS 93,400,000; PGK-F 96,100,000 | S3, S5a4 |
| hub-100000 | M2 | - | stack_rss_steady_bytes | bytes | K-CF-D 88,100,000; N4J-CY 2,920,000,000; PG-CTE 5,180,000,000 | N4J-GDS 2,990,000,000; PGK-F 1,300,000,000 | S3, S5a4 |
| hub-100000 | M2 | - | stack_total_steady_bytes | bytes | K-CF-D 71,800,000; N4J-CY 2,840,000,000; PG-CTE 4,880,000,000 | N4J-GDS 2,900,000,000; PGK-F 700,000,000 | S3, S5a4 |
| hub-100000 | M2 | - | stack_total_upper_steady_bytes | bytes | K-CF-D 71,800,000; N4J-CY 2,840,000,000; PG-CTE 7,120,000,000 | N4J-GDS 2,900,000,000; PGK-F 2,940,000,000 | S3, S5a4 |
| hub-100000 | M2 | - | stale_answers | count | K-CF-D 0; N4J-CY 0; PG-CTE 0 | N4J-GDS 9; PGK-F 4 | S3, S5a4 |
| hub-100000 | M2 | - | stale_share | % | K-CF-D 0; N4J-CY 0; PG-CTE 0 | N4J-GDS 0.142; PGK-F 0.0632 | S3, S5a4 |
| hub-100000 | M2 | - | success_pct | % | K-CF-D 100; N4J-CY 100; PG-CTE 100 | N4J-GDS 100; PGK-F 100 | S3, S5a4 |
| hub-100000 | M2 | - | throughput_correct_per_s | requests/s | K-CF-D 21.6; N4J-CY 21.6; PG-CTE 21.6 | N4J-GDS 629; PGK-F 629 | S3, S5a4 |
| hub-100000 | M2 | - | throughput_ok_per_s | requests/s | K-CF-D 21.6; N4J-CY 21.6; PG-CTE 21.6 | N4J-GDS 629; PGK-F 629 | S3, S5a4 |
| hub-100000 | M2 | - | wrong_answers | count | K-CF-D 0; N4J-CY 0; PG-CTE 0 | N4J-GDS 0; PGK-F 0 | S3, S5a4 |
| hub-100000 | M2 | Q+l | latency_max_us | µs | K-CF-D 2,290; N4J-CY 862; PG-CTE 427,000 | N4J-GDS 6,120; PGK-F 173 | S3, S5a4 |
| hub-100000 | M2 | Q+l | latency_p50_us | µs | K-CF-D 130; N4J-CY 304; PG-CTE 203,000 | N4J-GDS 174; PGK-F 79.5 | S3, S5a4 |
| hub-100000 | M2 | Q+l | latency_p95_us | µs | K-CF-D 220; N4J-CY 531; PG-CTE 366,000 | N4J-GDS 359; PGK-F 108 | S3, S5a4 |
| hub-100000 | M2 | Q+l | latency_p99_us | µs | K-CF-D 2,290; N4J-CY 862; PG-CTE 427,000 | N4J-GDS 489; PGK-F 128 | S3, S5a4 |
| hub-100000 | M2 | Q+s | latency_max_us | µs | K-CF-D 1,860; N4J-CY 637; PG-CTE 286,000 | N4J-GDS 9,040; PGK-F 428 | S3, S5a4 |
| hub-100000 | M2 | Q+s | latency_p50_us | µs | K-CF-D 128; N4J-CY 272; PG-CTE 16,100 | N4J-GDS 172; PGK-F 80 | S3, S5a4 |
| hub-100000 | M2 | Q+s | latency_p95_us | µs | K-CF-D 174; N4J-CY 514; PG-CTE 150,000 | N4J-GDS 354; PGK-F 108 | S3, S5a4 |
| hub-100000 | M2 | Q+s | latency_p99_us | µs | K-CF-D 1,860; N4J-CY 637; PG-CTE 286,000 | N4J-GDS 494; PGK-F 128 | S3, S5a4 |
| hub-100000 | M2 | Q-br | latency_max_us | µs | K-CF-D 188; N4J-CY 468; PG-CTE 268,000 | N4J-GDS 3,100; PGK-F 164 | S3, S5a4 |
| hub-100000 | M2 | Q-br | latency_p50_us | µs | K-CF-D 127; N4J-CY 218; PG-CTE 436 | N4J-GDS 174; PGK-F 79 | S3, S5a4 |
| hub-100000 | M2 | Q-br | latency_p95_us | µs | K-CF-D 188; N4J-CY 468; PG-CTE 268,000 | N4J-GDS 360; PGK-F 106 | S3, S5a4 |
| hub-100000 | M2 | Q-br | latency_p99_us | µs | K-CF-D 188; N4J-CY 468; PG-CTE 268,000 | N4J-GDS 523; PGK-F 124 | S3, S5a4 |
| hub-100000 | M2 | Q-l>s | latency_max_us | µs | K-CF-D 3,390; N4J-CY 1,140; PG-CTE 460,000 | N4J-GDS 5,340; PGK-F 158 | S3, S5a4 |
| hub-100000 | M2 | Q-l>s | latency_p50_us | µs | K-CF-D 128; N4J-CY 243; PG-CTE 253,000 | N4J-GDS 172; PGK-F 79 | S3, S5a4 |
| hub-100000 | M2 | Q-l>s | latency_p95_us | µs | K-CF-D 1,170; N4J-CY 519; PG-CTE 447,000 | N4J-GDS 368; PGK-F 108 | S3, S5a4 |
| hub-100000 | M2 | Q-l>s | latency_p99_us | µs | K-CF-D 3,390; N4J-CY 1,140; PG-CTE 460,000 | N4J-GDS 509; PGK-F 125 | S3, S5a4 |
| hub-100000 | M2 | Q-s>l | latency_max_us | µs | K-CF-D 184; N4J-CY 478; PG-CTE 665 | N4J-GDS 6,810; PGK-F 168 | S3, S5a4 |
| hub-100000 | M2 | Q-s>l | latency_p50_us | µs | K-CF-D 123; N4J-CY 206; PG-CTE 403 | N4J-GDS 170; PGK-F 79 | S3, S5a4 |
| hub-100000 | M2 | Q-s>l | latency_p95_us | µs | K-CF-D 158; N4J-CY 444; PG-CTE 604 | N4J-GDS 352; PGK-F 108 | S3, S5a4 |
| hub-100000 | M2 | Q-s>l | latency_p99_us | µs | K-CF-D 184; N4J-CY 478; PG-CTE 665 | N4J-GDS 482; PGK-F 130 | S3, S5a4 |
| hub-100000 | M2 | update | latency_max_us | µs | K-CF-D 5,540; N4J-CY 6,150; PG-CTE 6,020 | N4J-GDS 31,700; PGK-F 30,700 | S3, S5a4 |
| hub-100000 | M2 | update | latency_p50_us | µs | K-CF-D 3,160; N4J-CY 3,380; PG-CTE 3,300 | N4J-GDS 5,030; PGK-F 4,490 | S3, S5a4 |
| hub-100000 | M2 | update | latency_p95_us | µs | K-CF-D 3,720; N4J-CY 4,420; PG-CTE 4,180 | N4J-GDS 13,300; PGK-F 11,700 | S3, S5a4 |
| hub-100000 | M2 | update | latency_p99_us | µs | K-CF-D 5,400; N4J-CY 4,800; PG-CTE 4,570 | N4J-GDS 19,500; PGK-F 17,400 | S3, S5a4 |
| hub-100000 | R16 | - | ambiguous_share | % | K-CF-D 0; N4J-CY 0; PG-BFS 0; PG-CTE 0 | N4J-GDS 0; PGK-F 0 | S3, S5a4 |
| hub-100000 | R16 | - | file_cache_delta_bytes | bytes | K-CF-D 98,300; N4J-CY 213,000; PG-BFS 287,000; PG-CTE 336,000 | N4J-GDS -811,000; PGK-F 3,880,000 | S3, S5a4 |
| hub-100000 | R16 | - | host_anon_increase_steady_bytes | bytes | K-CF-D 64,500,000; N4J-CY 2,840,000,000; PG-BFS 251,000,000; PG-CTE 591,000,000 | N4J-GDS 2,880,000,000; PGK-F 957,000,000 | S3, S5a4 |
| hub-100000 | R16 | - | intermediate_answers | count | K-CF-D 0; N4J-CY 0; PG-BFS 0; PG-CTE 0 | N4J-GDS 0; PGK-F 0 | S3, S5a4 |
| hub-100000 | R16 | - | load_cores_mean | cores | K-CF-D 1.36; N4J-CY 0.953; PG-BFS 0.165; PG-CTE 0.00274 | N4J-GDS 0.712; PGK-F 1.36 | S3, S5a4 |
| hub-100000 | R16 | - | retried | count | K-CF-D 0; N4J-CY 0; PG-BFS 0; PG-CTE 0 | N4J-GDS 0; PGK-F 0 | S3, S5a4 |
| hub-100000 | R16 | - | stack_cores_mean | cores | K-CF-D 4.8; N4J-CY 6.31; PG-BFS 7.38; PG-CTE 7.75 | N4J-GDS 6.67; PGK-F 4.76 | S3, S5a4 |
| hub-100000 | R16 | - | stack_cpu_s_per_ok | CPU s/request | K-CF-D 4.45e-05; N4J-CY 0.000146; PG-BFS 0.00068; PG-CTE 0.136 | N4J-GDS 0.000213; PGK-F 4.54e-05 | S3, S5a4 |
| hub-100000 | R16 | - | stack_disk_written_bytes | bytes | K-CF-D 0; N4J-CY 0; PG-BFS 0; PG-CTE 0 | N4J-GDS 0; PGK-F 565,000 | S3, S5a4 |
| hub-100000 | R16 | - | stack_rss_steady_bytes | bytes | K-CF-D 78,900,000; N4J-CY 2,880,000,000; PG-BFS 901,000,000; PG-CTE 1,210,000,000 | N4J-GDS 2,930,000,000; PGK-F 1,040,000,000 | S3, S5a4 |
| hub-100000 | R16 | - | stack_total_steady_bytes | bytes | K-CF-D 58,800,000; N4J-CY 2,790,000,000; PG-BFS 800,000,000; PG-CTE 1,130,000,000 | N4J-GDS 2,840,000,000; PGK-F 427,000,000 | S3, S5a4 |
| hub-100000 | R16 | - | stack_total_upper_steady_bytes | bytes | K-CF-D 58,800,000; N4J-CY 2,790,000,000; PG-BFS 3,040,000,000; PG-CTE 3,370,000,000 | N4J-GDS 2,840,000,000; PGK-F 2,670,000,000 | S3, S5a4 |
| hub-100000 | R16 | - | stale_answers | count | K-CF-D 0; N4J-CY 0; PG-BFS 0; PG-CTE 0 | N4J-GDS 0; PGK-F 0 | S3, S5a4 |
| hub-100000 | R16 | - | stale_share | % | K-CF-D 0; N4J-CY 0; PG-BFS 0; PG-CTE 0 | N4J-GDS 0; PGK-F 0 | S3, S5a4 |
| hub-100000 | R16 | - | success_pct | % | K-CF-D 100; N4J-CY 100; PG-BFS 100; PG-CTE 100 | N4J-GDS 100; PGK-F 100 | S3, S5a4 |
| hub-100000 | R16 | - | throughput_correct_per_s | requests/s | K-CF-D 107,000; N4J-CY 41,900; PG-BFS 10,700; PG-CTE 55.5 | N4J-GDS 31,000; PGK-F 103,000 | S3, S5a4 |
| hub-100000 | R16 | - | throughput_ok_per_s | requests/s | K-CF-D 107,000; N4J-CY 41,900; PG-BFS 10,700; PG-CTE 55.5 | N4J-GDS 31,000; PGK-F 103,000 | S3, S5a4 |
| hub-100000 | R16 | - | wrong_answers | count | K-CF-D 0; N4J-CY 0; PG-BFS 0; PG-CTE 0 | N4J-GDS 0; PGK-F 0 | S3, S5a4 |
| hub-100000 | R16 | Q+l | latency_max_us | µs | K-CF-D 3,830; N4J-CY 116,000; PG-BFS 133,000; PG-CTE 972,000 | N4J-GDS 129,000; PGK-F 3,120 | S3, S5a4 |
| hub-100000 | R16 | Q+l | latency_p50_us | µs | K-CF-D 143; N4J-CY 328; PG-BFS 1,500; PG-CTE 540,000 | N4J-GDS 308; PGK-F 148 | S3, S5a4 |
| hub-100000 | R16 | Q+l | latency_p95_us | µs | K-CF-D 242; N4J-CY 770; PG-BFS 4,800; PG-CTE 912,000 | N4J-GDS 1,050; PGK-F 248 | S3, S5a4 |
| hub-100000 | R16 | Q+l | latency_p99_us | µs | K-CF-D 306; N4J-CY 1,660; PG-BFS 11,300; PG-CTE 952,000 | N4J-GDS 2,750; PGK-F 312 | S3, S5a4 |
| hub-100000 | R16 | Q+s | latency_max_us | µs | K-CF-D 3,180; N4J-CY 102,000; PG-BFS 129,000; PG-CTE 530,000 | N4J-GDS 142,000; PGK-F 4,040 | S3, S5a4 |
| hub-100000 | R16 | Q+s | latency_p50_us | µs | K-CF-D 144; N4J-CY 310; PG-BFS 874; PG-CTE 37,600 | N4J-GDS 308; PGK-F 148 | S3, S5a4 |
| hub-100000 | R16 | Q+s | latency_p95_us | µs | K-CF-D 242; N4J-CY 728; PG-BFS 3,450; PG-CTE 248,000 | N4J-GDS 1,050; PGK-F 248 | S3, S5a4 |
| hub-100000 | R16 | Q+s | latency_p99_us | µs | K-CF-D 306; N4J-CY 1,620; PG-BFS 8,920; PG-CTE 405,000 | N4J-GDS 2,820; PGK-F 312 | S3, S5a4 |
| hub-100000 | R16 | Q-l>s | latency_max_us | µs | K-CF-D 3,470; N4J-CY 109,000; PG-BFS 126,000; PG-CTE 1,020,000 | N4J-GDS 126,000; PGK-F 3,200 | S3, S5a4 |
| hub-100000 | R16 | Q-l>s | latency_p50_us | µs | K-CF-D 143; N4J-CY 278; PG-BFS 182; PG-CTE 931,000 | N4J-GDS 308; PGK-F 148 | S3, S5a4 |
| hub-100000 | R16 | Q-l>s | latency_p95_us | µs | K-CF-D 242; N4J-CY 638; PG-BFS 2,610; PG-CTE 990,000 | N4J-GDS 1,050; PGK-F 248 | S3, S5a4 |
| hub-100000 | R16 | Q-l>s | latency_p99_us | µs | K-CF-D 305; N4J-CY 1,470; PG-BFS 7,370; PG-CTE 1,010,000 | N4J-GDS 2,890; PGK-F 312 | S3, S5a4 |
| hub-100000 | R16 | Q-s>l | latency_max_us | µs | K-CF-D 2,900; N4J-CY 116,000; PG-BFS 126,000; PG-CTE 26,500 | N4J-GDS 130,000; PGK-F 2,940 | S3, S5a4 |
| hub-100000 | R16 | Q-s>l | latency_p50_us | µs | K-CF-D 143; N4J-CY 276; PG-BFS 130; PG-CTE 2,010 | N4J-GDS 308; PGK-F 148 | S3, S5a4 |
| hub-100000 | R16 | Q-s>l | latency_p95_us | µs | K-CF-D 242; N4J-CY 630; PG-BFS 2,570; PG-CTE 16,000 | N4J-GDS 1,040; PGK-F 248 | S3, S5a4 |
| hub-100000 | R16 | Q-s>l | latency_p99_us | µs | K-CF-D 305; N4J-CY 1,480; PG-BFS 7,340; PG-CTE 20,000 | N4J-GDS 2,800; PGK-F 312 | S3, S5a4 |
| hub-100000 | observation | - | host_anon_increase_peak_bytes | bytes | K-CF-D 180,000,000; N4J-CY 3,010,000,000; PG-CTE 2,260,000,000 | N4J-GDS 3,070,000,000; PGK-F 1,100,000,000 | S3, S5a4 |
| hub-100000 | observation | - | jvm_heap_used_peak_bytes | bytes | N4J-CY 1,360,000,000 | N4J-GDS 1,730,000,000 | S3, S5a4 |
| hub-100000 | observation | - | load_rss_peak_bytes | bytes | K-CF-D 617,000,000; N4J-CY 560,000,000; PG-CTE 503,000,000 | N4J-GDS 574,000,000; PGK-F 595,000,000 | S3, S5a4 |
| hub-100000 | observation | - | stack_rss_peak_bytes | bytes | K-CF-D 104,000,000; N4J-CY 2,970,000,000; PG-CTE 5,880,000,000 | N4J-GDS 3,020,000,000; PGK-F 1,330,000,000 | S3, S5a4 |
| hub-100000 | observation | - | stack_total_peak_bytes | bytes | K-CF-D 88,700,000; N4J-CY 2,880,000,000; PG-CTE 5,570,000,000 | N4J-GDS 2,930,000,000; PGK-F 728,000,000 | S3, S5a4 |
| hub-100000 | observation | - | stack_total_upper_peak_bytes | bytes | K-CF-D 88,700,000; N4J-CY 2,880,000,000; PG-CTE 7,820,000,000 | N4J-GDS 2,930,000,000; PGK-F 2,970,000,000 | S3, S5a4 |
| sparse-d4-100000 | M1 | - | ambiguous_share | % | K-CF-D 0; N4J-CY 0; PG-BFS 0; PG-CTE 0 | N4J-GDS 0.0108; PGK-F 0.00697 | S3, S5a4 |
| sparse-d4-100000 | M1 | - | file_cache_delta_bytes | bytes | K-CF-D 90,100; N4J-CY -6,410,000; PG-BFS 1,140,000; PG-CTE 1,060,000 | N4J-GDS -32,800,000; PGK-F 26,000,000 | S3, S5a4 |
| sparse-d4-100000 | M1 | - | host_anon_increase_steady_bytes | bytes | K-CF-D 124,000,000; N4J-CY 2,870,000,000; PG-BFS 382,000,000; PG-CTE 1,030,000,000 | N4J-GDS 2,900,000,000; PGK-F 632,000,000 | S3, S5a4 |
| sparse-d4-100000 | M1 | - | intermediate_answers | count | K-CF-D 0; N4J-CY 0; PG-BFS 0; PG-CTE 0 | N4J-GDS 0; PGK-F 0 | S3, S5a4 |
| sparse-d4-100000 | M1 | - | load_cores_mean | cores | K-CF-D 0.999; N4J-CY 0.998; PG-BFS 0.999; PG-CTE 0.998 | N4J-GDS 0.937; PGK-F 1.02 | S3, S5a4 |
| sparse-d4-100000 | M1 | - | offered_per_s | requests/s | K-CF-D 14.9; N4J-CY 14.9; PG-BFS 14.9; PG-CTE 14.9 | N4J-GDS 4,160; PGK-F 4,160 | S3, S5a4 |
| sparse-d4-100000 | M1 | - | retried | count | K-CF-D 0; N4J-CY 0; PG-BFS 0; PG-CTE 0 | N4J-GDS 0; PGK-F 0 | S3, S5a4 |
| sparse-d4-100000 | M1 | - | stack_cores_mean | cores | K-CF-D 0.00103; N4J-CY 0.0111; PG-BFS 0.0221; PG-CTE 1.07 | N4J-GDS 2.77; PGK-F 0.195 | S3, S5a4 |
| sparse-d4-100000 | M1 | - | stack_cpu_s_per_ok | CPU s/request | K-CF-D 6.85e-05; N4J-CY 0.000733; PG-BFS 0.00147; PG-CTE 0.0708 | N4J-GDS 0.00066; PGK-F 4.64e-05 | S3, S5a4 |
| sparse-d4-100000 | M1 | - | stack_disk_written_bytes | bytes | K-CF-D 131,000; N4J-CY 262,000; PG-BFS 295,000; PG-CTE 270,000 | N4J-GDS 68,200,000; PGK-F 86,700,000 | S3, S5a4 |
| sparse-d4-100000 | M1 | - | stack_rss_steady_bytes | bytes | K-CF-D 74,900,000; N4J-CY 2,920,000,000; PG-BFS 1,920,000,000; PG-CTE 3,710,000,000 | N4J-GDS 2,970,000,000; PGK-F 875,000,000 | S3, S5a4 |
| sparse-d4-100000 | M1 | - | stack_total_steady_bytes | bytes | K-CF-D 67,700,000; N4J-CY 2,830,000,000; PG-BFS 1,570,000,000; PG-CTE 3,410,000,000 | N4J-GDS 2,870,000,000; PGK-F 532,000,000 | S3, S5a4 |
| sparse-d4-100000 | M1 | - | stack_total_upper_steady_bytes | bytes | K-CF-D 67,700,000; N4J-CY 2,830,000,000; PG-BFS 3,810,000,000; PG-CTE 5,660,000,000 | N4J-GDS 2,870,000,000; PGK-F 2,770,000,000 | S3, S5a4 |
| sparse-d4-100000 | M1 | - | stale_answers | count | K-CF-D 0; N4J-CY 0; PG-BFS 0; PG-CTE 0 | N4J-GDS 150; PGK-F 61 | S3, S5a4 |
| sparse-d4-100000 | M1 | - | stale_share | % | K-CF-D 0; N4J-CY 0; PG-BFS 0; PG-CTE 0 | N4J-GDS 0.191; PGK-F 0.0773 | S3, S5a4 |
| sparse-d4-100000 | M1 | - | success_pct | % | K-CF-D 100; N4J-CY 100; PG-BFS 100; PG-CTE 100 | N4J-GDS 100; PGK-F 100 | S3, S5a4 |
| sparse-d4-100000 | M1 | - | throughput_correct_per_s | requests/s | K-CF-D 15; N4J-CY 15; PG-BFS 15; PG-CTE 15 | N4J-GDS 4,160; PGK-F 4,160 | S3, S5a4 |
| sparse-d4-100000 | M1 | - | throughput_ok_per_s | requests/s | K-CF-D 14.9; N4J-CY 14.9; PG-BFS 14.9; PG-CTE 14.9 | N4J-GDS 4,160; PGK-F 4,160 | S3, S5a4 |
| sparse-d4-100000 | M1 | - | wrong_answers | count | K-CF-D 0; N4J-CY 0; PG-BFS 0; PG-CTE 0 | N4J-GDS 0; PGK-F 0 | S3, S5a4 |
| sparse-d4-100000 | M1 | Q+l | latency_max_us | µs | K-CF-D 292; N4J-CY 886; PG-BFS 14,100; PG-CTE 267,000 | N4J-GDS 21,700; PGK-F 879 | S3, S5a4 |
| sparse-d4-100000 | M1 | Q+l | latency_p50_us | µs | K-CF-D 126; N4J-CY 380; PG-BFS 5,300; PG-CTE 134,000 | N4J-GDS 154; PGK-F 60 | S3, S5a4 |
| sparse-d4-100000 | M1 | Q+l | latency_p95_us | µs | K-CF-D 184; N4J-CY 668; PG-BFS 11,800; PG-CTE 250,000 | N4J-GDS 502; PGK-F 88 | S3, S5a4 |
| sparse-d4-100000 | M1 | Q+l | latency_p99_us | µs | K-CF-D 292; N4J-CY 886; PG-BFS 14,100; PG-CTE 267,000 | N4J-GDS 2,150; PGK-F 108 | S3, S5a4 |
| sparse-d4-100000 | M1 | Q+s | latency_max_us | µs | K-CF-D 227; N4J-CY 674; PG-BFS 1,950; PG-CTE 2,120 | N4J-GDS 20,300; PGK-F 1,130 | S3, S5a4 |
| sparse-d4-100000 | M1 | Q+s | latency_p50_us | µs | K-CF-D 131; N4J-CY 236; PG-BFS 480; PG-CTE 451 | N4J-GDS 154; PGK-F 60 | S3, S5a4 |
| sparse-d4-100000 | M1 | Q+s | latency_p95_us | µs | K-CF-D 188; N4J-CY 502; PG-BFS 1,640; PG-CTE 1,180 | N4J-GDS 497; PGK-F 88 | S3, S5a4 |
| sparse-d4-100000 | M1 | Q+s | latency_p99_us | µs | K-CF-D 224; N4J-CY 603; PG-BFS 1,830; PG-CTE 1,840 | N4J-GDS 2,170; PGK-F 108 | S3, S5a4 |
| sparse-d4-100000 | M1 | Q-l>s | latency_max_us | µs | K-CF-D 207; N4J-CY 634; PG-BFS 1,560; PG-CTE 338,000 | N4J-GDS 17,200; PGK-F 886 | S3, S5a4 |
| sparse-d4-100000 | M1 | Q-l>s | latency_p50_us | µs | K-CF-D 130; N4J-CY 233; PG-BFS 310; PG-CTE 287,000 | N4J-GDS 154; PGK-F 59 | S3, S5a4 |
| sparse-d4-100000 | M1 | Q-l>s | latency_p95_us | µs | K-CF-D 190; N4J-CY 510; PG-BFS 1,310; PG-CTE 330,000 | N4J-GDS 517; PGK-F 88 | S3, S5a4 |
| sparse-d4-100000 | M1 | Q-l>s | latency_p99_us | µs | K-CF-D 207; N4J-CY 634; PG-BFS 1,560; PG-CTE 338,000 | N4J-GDS 2,100; PGK-F 107 | S3, S5a4 |
| sparse-d4-100000 | M1 | Q-s>l | latency_max_us | µs | K-CF-D 228; N4J-CY 712; PG-BFS 1,450; PG-CTE 608 | N4J-GDS 17,900; PGK-F 760 | S3, S5a4 |
| sparse-d4-100000 | M1 | Q-s>l | latency_p50_us | µs | K-CF-D 140; N4J-CY 310; PG-BFS 260; PG-CTE 248 | N4J-GDS 155; PGK-F 59 | S3, S5a4 |
| sparse-d4-100000 | M1 | Q-s>l | latency_p95_us | µs | K-CF-D 208; N4J-CY 565; PG-BFS 1,330; PG-CTE 538 | N4J-GDS 498; PGK-F 88 | S3, S5a4 |
| sparse-d4-100000 | M1 | Q-s>l | latency_p99_us | µs | K-CF-D 228; N4J-CY 712; PG-BFS 1,450; PG-CTE 608 | N4J-GDS 1,960; PGK-F 108 | S3, S5a4 |
| sparse-d4-100000 | M1 | update | latency_max_us | µs | K-CF-D 4,520; N4J-CY 4,960; PG-BFS 5,290; PG-CTE 4,880 | N4J-GDS 76,600; PGK-F 17,900 | S3, S5a4 |
| sparse-d4-100000 | M1 | update | latency_p50_us | µs | K-CF-D 3,430; N4J-CY 3,660; PG-BFS 3,560; PG-CTE 3,520 | N4J-GDS 4,180; PGK-F 3,590 | S3, S5a4 |
| sparse-d4-100000 | M1 | update | latency_p95_us | µs | K-CF-D 4,520; N4J-CY 4,960; PG-BFS 5,290; PG-CTE 4,880 | N4J-GDS 9,750; PGK-F 8,480 | S3, S5a4 |
| sparse-d4-100000 | M1 | update | latency_p99_us | µs | K-CF-D 4,520; N4J-CY 4,960; PG-BFS 5,290; PG-CTE 4,880 | N4J-GDS 15,700; PGK-F 12,000 | S3, S5a4 |
| sparse-d4-100000 | M2 | - | ambiguous_share | % | K-CF-D 0; N4J-CY 0; PG-CTE 0 | N4J-GDS 0.0158; PGK-F 0.0158 | S3, S5a4 |
| sparse-d4-100000 | M2 | - | file_cache_delta_bytes | bytes | K-CF-D 65,500; N4J-CY -72,500,000; PG-CTE 967,000 | N4J-GDS -19,700,000; PGK-F 3,790,000 | S3, S5a4 |
| sparse-d4-100000 | M2 | - | host_anon_increase_steady_bytes | bytes | K-CF-D 124,000,000; N4J-CY 2,870,000,000; PG-CTE 1,090,000,000 | N4J-GDS 2,920,000,000; PGK-F 658,000,000 | S3, S5a4 |
| sparse-d4-100000 | M2 | - | intermediate_answers | count | K-CF-D 0; N4J-CY 0; PG-CTE 0 | N4J-GDS 0; PGK-F 0 | S3, S5a4 |
| sparse-d4-100000 | M2 | - | load_cores_mean | cores | K-CF-D 0.998; N4J-CY 0.998; PG-CTE 0.998 | N4J-GDS 0.981; PGK-F 0.995 | S3, S5a4 |
| sparse-d4-100000 | M2 | - | offered_per_s | requests/s | K-CF-D 26.2; N4J-CY 26.2; PG-CTE 26.2 | N4J-GDS 626; PGK-F 626 | S3, S5a4 |
| sparse-d4-100000 | M2 | - | retried | count | K-CF-D 0; N4J-CY 0; PG-CTE 0 | N4J-GDS 0; PGK-F 0 | S3, S5a4 |
| sparse-d4-100000 | M2 | - | stack_cores_mean | cores | K-CF-D 0.00231; N4J-CY 0.0141; PG-CTE 1 | N4J-GDS 1.57; PGK-F 0.0679 | S3, S5a4 |
| sparse-d4-100000 | M2 | - | stack_cpu_s_per_ok | CPU s/request | K-CF-D 8.7e-05; N4J-CY 0.000531; PG-CTE 0.0378 | N4J-GDS 0.00248; PGK-F 0.000107 | S3, S5a4 |
| sparse-d4-100000 | M2 | - | stack_disk_written_bytes | bytes | K-CF-D 4,450,000; N4J-CY 4,540,000; PG-CTE 5,910,000 | N4J-GDS 86,300,000; PGK-F 89,500,000 | S3, S5a4 |
| sparse-d4-100000 | M2 | - | stack_rss_steady_bytes | bytes | K-CF-D 75,700,000; N4J-CY 2,920,000,000; PG-CTE 3,820,000,000 | N4J-GDS 2,990,000,000; PGK-F 864,000,000 | S3, S5a4 |
| sparse-d4-100000 | M2 | - | stack_total_steady_bytes | bytes | K-CF-D 68,600,000; N4J-CY 2,830,000,000; PG-CTE 3,520,000,000 | N4J-GDS 2,890,000,000; PGK-F 522,000,000 | S3, S5a4 |
| sparse-d4-100000 | M2 | - | stack_total_upper_steady_bytes | bytes | K-CF-D 68,600,000; N4J-CY 2,830,000,000; PG-CTE 5,760,000,000 | N4J-GDS 2,890,000,000; PGK-F 2,760,000,000 | S3, S5a4 |
| sparse-d4-100000 | M2 | - | stale_answers | count | K-CF-D 0; N4J-CY 0; PG-CTE 0 | N4J-GDS 5.5; PGK-F 3 | S3, S5a4 |
| sparse-d4-100000 | M2 | - | stale_share | % | K-CF-D 0; N4J-CY 0; PG-CTE 0 | N4J-GDS 0.0869; PGK-F 0.0474 | S3, S5a4 |
| sparse-d4-100000 | M2 | - | success_pct | % | K-CF-D 100; N4J-CY 100; PG-CTE 100 | N4J-GDS 100; PGK-F 100 | S3, S5a4 |
| sparse-d4-100000 | M2 | - | throughput_correct_per_s | requests/s | K-CF-D 26.2; N4J-CY 26.2; PG-CTE 26.2 | N4J-GDS 626; PGK-F 626 | S3, S5a4 |
| sparse-d4-100000 | M2 | - | throughput_ok_per_s | requests/s | K-CF-D 26.2; N4J-CY 26.2; PG-CTE 26.2 | N4J-GDS 626; PGK-F 626 | S3, S5a4 |
| sparse-d4-100000 | M2 | - | wrong_answers | count | K-CF-D 0; N4J-CY 0; PG-CTE 0 | N4J-GDS 0; PGK-F 0 | S3, S5a4 |
| sparse-d4-100000 | M2 | Q+l | latency_max_us | µs | K-CF-D 2,820; N4J-CY 763; PG-CTE 255,000 | N4J-GDS 5,180; PGK-F 200 | S3, S5a4 |
| sparse-d4-100000 | M2 | Q+l | latency_p50_us | µs | K-CF-D 125; N4J-CY 390; PG-CTE 109,000 | N4J-GDS 146; PGK-F 80 | S3, S5a4 |
| sparse-d4-100000 | M2 | Q+l | latency_p95_us | µs | K-CF-D 198; N4J-CY 612; PG-CTE 218,000 | N4J-GDS 328; PGK-F 108 | S3, S5a4 |
| sparse-d4-100000 | M2 | Q+l | latency_p99_us | µs | K-CF-D 2,820; N4J-CY 763; PG-CTE 255,000 | N4J-GDS 460; PGK-F 129 | S3, S5a4 |
| sparse-d4-100000 | M2 | Q+s | latency_max_us | µs | K-CF-D 2,780; N4J-CY 540; PG-CTE 2,920 | N4J-GDS 12,700; PGK-F 235 | S3, S5a4 |
| sparse-d4-100000 | M2 | Q+s | latency_p50_us | µs | K-CF-D 124; N4J-CY 214; PG-CTE 515 | N4J-GDS 146; PGK-F 80 | S3, S5a4 |
| sparse-d4-100000 | M2 | Q+s | latency_p95_us | µs | K-CF-D 178; N4J-CY 442; PG-CTE 1,330 | N4J-GDS 316; PGK-F 108 | S3, S5a4 |
| sparse-d4-100000 | M2 | Q+s | latency_p99_us | µs | K-CF-D 2,780; N4J-CY 540; PG-CTE 2,920 | N4J-GDS 446; PGK-F 129 | S3, S5a4 |
| sparse-d4-100000 | M2 | Q-br | latency_max_us | µs | K-CF-D 183; N4J-CY 457; PG-CTE 351,000 | N4J-GDS 3,080; PGK-F 212 | S3, S5a4 |
| sparse-d4-100000 | M2 | Q-br | latency_p50_us | µs | K-CF-D 124; N4J-CY 218; PG-CTE 596 | N4J-GDS 146; PGK-F 79 | S3, S5a4 |
| sparse-d4-100000 | M2 | Q-br | latency_p95_us | µs | K-CF-D 160; N4J-CY 437; PG-CTE 330,000 | N4J-GDS 322; PGK-F 110 | S3, S5a4 |
| sparse-d4-100000 | M2 | Q-br | latency_p99_us | µs | K-CF-D 183; N4J-CY 457; PG-CTE 351,000 | N4J-GDS 421; PGK-F 129 | S3, S5a4 |
| sparse-d4-100000 | M2 | Q-l>s | latency_max_us | µs | K-CF-D 3,300; N4J-CY 596; PG-CTE 350,000 | N4J-GDS 3,830; PGK-F 200 | S3, S5a4 |
| sparse-d4-100000 | M2 | Q-l>s | latency_p50_us | µs | K-CF-D 124; N4J-CY 208; PG-CTE 237,000 | N4J-GDS 144; PGK-F 79 | S3, S5a4 |
| sparse-d4-100000 | M2 | Q-l>s | latency_p95_us | µs | K-CF-D 708; N4J-CY 432; PG-CTE 332,000 | N4J-GDS 317; PGK-F 106 | S3, S5a4 |
| sparse-d4-100000 | M2 | Q-l>s | latency_p99_us | µs | K-CF-D 3,300; N4J-CY 596; PG-CTE 350,000 | N4J-GDS 438; PGK-F 128 | S3, S5a4 |
| sparse-d4-100000 | M2 | Q-s>l | latency_max_us | µs | K-CF-D 3,220; N4J-CY 508; PG-CTE 530 | N4J-GDS 4,230; PGK-F 190 | S3, S5a4 |
| sparse-d4-100000 | M2 | Q-s>l | latency_p50_us | µs | K-CF-D 125; N4J-CY 208; PG-CTE 286 | N4J-GDS 146; PGK-F 80 | S3, S5a4 |
| sparse-d4-100000 | M2 | Q-s>l | latency_p95_us | µs | K-CF-D 1,510; N4J-CY 474; PG-CTE 504 | N4J-GDS 318; PGK-F 108 | S3, S5a4 |
| sparse-d4-100000 | M2 | Q-s>l | latency_p99_us | µs | K-CF-D 3,220; N4J-CY 508; PG-CTE 530 | N4J-GDS 466; PGK-F 128 | S3, S5a4 |
| sparse-d4-100000 | M2 | update | latency_max_us | µs | K-CF-D 5,910; N4J-CY 5,940; PG-CTE 6,580 | N4J-GDS 34,700; PGK-F 34,600 | S3, S5a4 |
| sparse-d4-100000 | M2 | update | latency_p50_us | µs | K-CF-D 3,130; N4J-CY 3,240; PG-CTE 3,200 | N4J-GDS 4,950; PGK-F 4,720 | S3, S5a4 |
| sparse-d4-100000 | M2 | update | latency_p95_us | µs | K-CF-D 3,720; N4J-CY 3,880; PG-CTE 3,770 | N4J-GDS 13,000; PGK-F 12,100 | S3, S5a4 |
| sparse-d4-100000 | M2 | update | latency_p99_us | µs | K-CF-D 5,190; N4J-CY 5,270; PG-CTE 5,360 | N4J-GDS 19,300; PGK-F 17,500 | S3, S5a4 |
| sparse-d4-100000 | R16 | - | ambiguous_share | % | K-CF-D 0; N4J-CY 0; PG-BFS 0; PG-CTE 0 | N4J-GDS 0; PGK-F 0 | S3, S5a4 |
| sparse-d4-100000 | R16 | - | file_cache_delta_bytes | bytes | K-CF-D 32,800; N4J-CY 164,000; PG-BFS 279,000; PG-CTE 295,000 | N4J-GDS 4,540,000; PGK-F 3,900,000 | S3, S5a4 |
| sparse-d4-100000 | R16 | - | host_anon_increase_steady_bytes | bytes | K-CF-D 58,400,000; N4J-CY 2,820,000,000; PG-BFS 184,000,000; PG-CTE 561,000,000 | N4J-GDS 2,870,000,000; PGK-F 581,000,000 | S3, S5a4 |
| sparse-d4-100000 | R16 | - | intermediate_answers | count | K-CF-D 0; N4J-CY 0; PG-BFS 0; PG-CTE 0 | N4J-GDS 0; PGK-F 0 | S3, S5a4 |
| sparse-d4-100000 | R16 | - | load_cores_mean | cores | K-CF-D 1.36; N4J-CY 0.934; PG-BFS 0.0772; PG-CTE 0.00268 | N4J-GDS 0.738; PGK-F 1.37 | S3, S5a4 |
| sparse-d4-100000 | R16 | - | retried | count | K-CF-D 0; N4J-CY 0; PG-BFS 0; PG-CTE 0 | N4J-GDS 0; PGK-F 0 | S3, S5a4 |
| sparse-d4-100000 | R16 | - | stack_cores_mean | cores | K-CF-D 4.81; N4J-CY 6.34; PG-BFS 7.6; PG-CTE 7.75 | N4J-GDS 6.64; PGK-F 4.73 | S3, S5a4 |
| sparse-d4-100000 | R16 | - | stack_cpu_s_per_ok | CPU s/request | K-CF-D 4.45e-05; N4J-CY 0.000147; PG-BFS 0.00157; PG-CTE 0.105 | N4J-GDS 0.000207; PGK-F 4.52e-05 | S3, S5a4 |
| sparse-d4-100000 | R16 | - | stack_disk_written_bytes | bytes | K-CF-D 0; N4J-CY 0; PG-BFS 0; PG-CTE 0 | N4J-GDS 0; PGK-F 524,000 | S3, S5a4 |
| sparse-d4-100000 | R16 | - | stack_rss_steady_bytes | bytes | K-CF-D 65,200,000; N4J-CY 2,870,000,000; PG-BFS 624,000,000; PG-CTE 1,000,000,000 | N4J-GDS 2,930,000,000; PGK-F 655,000,000 | S3, S5a4 |
| sparse-d4-100000 | R16 | - | stack_total_steady_bytes | bytes | K-CF-D 48,700,000; N4J-CY 2,790,000,000; PG-BFS 522,000,000; PG-CTE 911,000,000 | N4J-GDS 2,830,000,000; PGK-F 326,000,000 | S3, S5a4 |
| sparse-d4-100000 | R16 | - | stack_total_upper_steady_bytes | bytes | K-CF-D 48,700,000; N4J-CY 2,790,000,000; PG-BFS 2,770,000,000; PG-CTE 3,150,000,000 | N4J-GDS 2,830,000,000; PGK-F 2,570,000,000 | S3, S5a4 |
| sparse-d4-100000 | R16 | - | stale_answers | count | K-CF-D 0; N4J-CY 0; PG-BFS 0; PG-CTE 0 | N4J-GDS 0; PGK-F 0 | S3, S5a4 |
| sparse-d4-100000 | R16 | - | stale_share | % | K-CF-D 0; N4J-CY 0; PG-BFS 0; PG-CTE 0 | N4J-GDS 0; PGK-F 0 | S3, S5a4 |
| sparse-d4-100000 | R16 | - | success_pct | % | K-CF-D 100; N4J-CY 100; PG-BFS 100; PG-CTE 100 | N4J-GDS 100; PGK-F 100 | S3, S5a4 |
| sparse-d4-100000 | R16 | - | throughput_correct_per_s | requests/s | K-CF-D 107,000; N4J-CY 41,600; PG-BFS 4,780; PG-CTE 72 | N4J-GDS 31,600; PGK-F 103,000 | S3, S5a4 |
| sparse-d4-100000 | R16 | - | throughput_ok_per_s | requests/s | K-CF-D 107,000; N4J-CY 41,600; PG-BFS 4,780; PG-CTE 72 | N4J-GDS 31,600; PGK-F 103,000 | S3, S5a4 |
| sparse-d4-100000 | R16 | - | wrong_answers | count | K-CF-D 0; N4J-CY 0; PG-BFS 0; PG-CTE 0 | N4J-GDS 0; PGK-F 0 | S3, S5a4 |
| sparse-d4-100000 | R16 | Q+l | latency_max_us | µs | K-CF-D 3,000; N4J-CY 102,000; PG-BFS 145,000; PG-CTE 843,000 | N4J-GDS 128,000; PGK-F 3,320 | S3, S5a4 |
| sparse-d4-100000 | R16 | Q+l | latency_p50_us | µs | K-CF-D 144; N4J-CY 460; PG-BFS 6,910; PG-CTE 335,000 | N4J-GDS 302; PGK-F 149 | S3, S5a4 |
| sparse-d4-100000 | R16 | Q+l | latency_p95_us | µs | K-CF-D 241; N4J-CY 934; PG-BFS 42,200; PG-CTE 715,000 | N4J-GDS 1,040; PGK-F 248 | S3, S5a4 |
| sparse-d4-100000 | R16 | Q+l | latency_p99_us | µs | K-CF-D 304; N4J-CY 2,200; PG-BFS 75,800; PG-CTE 815,000 | N4J-GDS 2,700; PGK-F 311 | S3, S5a4 |
| sparse-d4-100000 | R16 | Q+s | latency_max_us | µs | K-CF-D 3,630; N4J-CY 121,000; PG-BFS 117,000; PG-CTE 28,200 | N4J-GDS 129,000; PGK-F 3,450 | S3, S5a4 |
| sparse-d4-100000 | R16 | Q+s | latency_p50_us | µs | K-CF-D 144; N4J-CY 258; PG-BFS 236; PG-CTE 606 | N4J-GDS 302; PGK-F 149 | S3, S5a4 |
| sparse-d4-100000 | R16 | Q+s | latency_p95_us | µs | K-CF-D 240; N4J-CY 652; PG-BFS 4,300; PG-CTE 14,600 | N4J-GDS 1,030; PGK-F 248 | S3, S5a4 |
| sparse-d4-100000 | R16 | Q+s | latency_p99_us | µs | K-CF-D 303; N4J-CY 1,690; PG-BFS 23,100; PG-CTE 21,600 | N4J-GDS 2,720; PGK-F 310 | S3, S5a4 |
| sparse-d4-100000 | R16 | Q-l>s | latency_max_us | µs | K-CF-D 2,680; N4J-CY 85,600; PG-BFS 121,000; PG-CTE 898,000 | N4J-GDS 127,000; PGK-F 3,090 | S3, S5a4 |
| sparse-d4-100000 | R16 | Q-l>s | latency_p50_us | µs | K-CF-D 144; N4J-CY 256; PG-BFS 134; PG-CTE 814,000 | N4J-GDS 302; PGK-F 148 | S3, S5a4 |
| sparse-d4-100000 | R16 | Q-l>s | latency_p95_us | µs | K-CF-D 241; N4J-CY 641; PG-BFS 4,130; PG-CTE 868,000 | N4J-GDS 1,030; PGK-F 248 | S3, S5a4 |
| sparse-d4-100000 | R16 | Q-l>s | latency_p99_us | µs | K-CF-D 302; N4J-CY 1,710; PG-BFS 22,400; PG-CTE 885,000 | N4J-GDS 2,770; PGK-F 309 | S3, S5a4 |
| sparse-d4-100000 | R16 | Q-s>l | latency_max_us | µs | K-CF-D 4,170; N4J-CY 75,300; PG-BFS 114,000; PG-CTE 29,000 | N4J-GDS 128,000; PGK-F 2,780 | S3, S5a4 |
| sparse-d4-100000 | R16 | Q-s>l | latency_p50_us | µs | K-CF-D 143; N4J-CY 256; PG-BFS 102; PG-CTE 123 | N4J-GDS 300; PGK-F 148 | S3, S5a4 |
| sparse-d4-100000 | R16 | Q-s>l | latency_p95_us | µs | K-CF-D 241; N4J-CY 644; PG-BFS 4,210; PG-CTE 15,700 | N4J-GDS 1,020; PGK-F 247 | S3, S5a4 |
| sparse-d4-100000 | R16 | Q-s>l | latency_p99_us | µs | K-CF-D 304; N4J-CY 1,700; PG-BFS 21,500; PG-CTE 23,900 | N4J-GDS 2,780; PGK-F 310 | S3, S5a4 |
| sparse-d4-100000 | observation | - | host_anon_increase_peak_bytes | bytes | K-CF-D 157,000,000; N4J-CY 2,970,000,000; PG-CTE 2,000,000,000 | N4J-GDS 3,050,000,000; PGK-F 710,000,000 | S3, S5a4 |
| sparse-d4-100000 | observation | - | jvm_heap_used_peak_bytes | bytes | N4J-CY 1,360,000,000 | N4J-GDS 1,790,000,000 | S3, S5a4 |
| sparse-d4-100000 | observation | - | load_rss_peak_bytes | bytes | K-CF-D 610,000,000; N4J-CY 547,000,000; PG-CTE 502,000,000 | N4J-GDS 538,000,000; PGK-F 592,000,000 | S3, S5a4 |
| sparse-d4-100000 | observation | - | stack_rss_peak_bytes | bytes | K-CF-D 91,300,000; N4J-CY 2,950,000,000; PG-CTE 4,700,000,000 | N4J-GDS 3,010,000,000; PGK-F 889,000,000 | S3, S5a4 |
| sparse-d4-100000 | observation | - | stack_total_peak_bytes | bytes | K-CF-D 83,400,000; N4J-CY 2,870,000,000; PG-CTE 4,390,000,000 | N4J-GDS 2,920,000,000; PGK-F 548,000,000 | S3, S5a4 |
| sparse-d4-100000 | observation | - | stack_total_upper_peak_bytes | bytes | K-CF-D 83,400,000; N4J-CY 2,870,000,000; PG-CTE 6,630,000,000 | N4J-GDS 2,920,000,000; PGK-F 2,790,000,000 | S3, S5a4 |

### E.2 The analyzer's trade-off rows (G3 stage L)

Values from G1 are labelled with their session.

<!-- table tradeoff, generated: do not edit -->
| Session | Dataset | Derived arm | Stage | Class | Metric | Unit | Absolute medians (different contracts: not a like-for-like comparison) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| S5a4 | hub-100000 | PGK-F | L | - | stack_cores_mean | cores | PG-CTE - (not measured in G1); PGK-F 0.162 |
| S5a4 | hub-100000 | PGK-F | L | - | stack_cpu_s_per_ok | CPU s/request | PG-CTE - (not measured in G1); PGK-F 3.9e-05 |
| S5a4 | hub-100000 | PGK-F | L | - | stack_total_steady_bytes | bytes | PG-CTE - (not measured in G1); PGK-F 516,000,000 |
| S5a4 | hub-100000 | PGK-F | L | - | stale_share | % | PG-CTE - (not measured in G1); PGK-F 0 |
| S5a4 | hub-100000 | PGK-F | L | - | throughput_ok_per_s | requests/s | PG-CTE - (not measured in G1); PGK-F 4,150 |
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
| S5a4 | hub-100000 | PGK-F | M1 | - | stack_total_steady_bytes | bytes | PG-CTE 5,310,000,000 (G1, S3); PGK-F 686,000,000 |
| S5a4 | hub-100000 | PGK-F | M1 | - | stale_share | % | PG-CTE 0 (G1, S3); PGK-F 0.0532 |
| S5a4 | hub-100000 | PGK-F | M1 | - | throughput_ok_per_s | requests/s | PG-CTE 11.8 (G1, S3); PGK-F 4,160 |
| S5a4 | hub-100000 | PGK-F | M1 | Q+l | latency_p50_us | µs | PG-CTE 279,000 (G1, S3); PGK-F 60 |
| S5a4 | hub-100000 | PGK-F | M1 | Q+l | latency_p95_us | µs | PG-CTE 412,000 (G1, S3); PGK-F 88 |
| S5a4 | hub-100000 | PGK-F | M1 | Q+l | latency_p99_us | µs | PG-CTE 442,000 (G1, S3); PGK-F 107 |
| S5a4 | hub-100000 | PGK-F | M1 | Q+s | latency_p50_us | µs | PG-CTE 29,100 (G1, S3); PGK-F 60 |
| S5a4 | hub-100000 | PGK-F | M1 | Q+s | latency_p95_us | µs | PG-CTE 138,000 (G1, S3); PGK-F 88 |
| S5a4 | hub-100000 | PGK-F | M1 | Q+s | latency_p99_us | µs | PG-CTE 214,000 (G1, S3); PGK-F 106 |
| S5a4 | hub-100000 | PGK-F | M1 | Q-br | latency_p50_us | µs | PG-CTE 269 (G1, S3); PGK-F 57 |
| S5a4 | hub-100000 | PGK-F | M1 | Q-br | latency_p95_us | µs | PG-CTE 380,000 (G1, S3); PGK-F 86 |
| S5a4 | hub-100000 | PGK-F | M1 | Q-br | latency_p99_us | µs | PG-CTE 380,000 (G1, S3); PGK-F 105 |
| S5a4 | hub-100000 | PGK-F | M1 | Q-l>s | latency_p50_us | µs | PG-CTE 397,000 (G1, S3); PGK-F 58.5 |
| S5a4 | hub-100000 | PGK-F | M1 | Q-l>s | latency_p95_us | µs | PG-CTE 508,000 (G1, S3); PGK-F 87 |
| S5a4 | hub-100000 | PGK-F | M1 | Q-l>s | latency_p99_us | µs | PG-CTE 517,000 (G1, S3); PGK-F 104 |
| S5a4 | hub-100000 | PGK-F | M1 | Q-s>l | latency_p50_us | µs | PG-CTE 271 (G1, S3); PGK-F 59 |
| S5a4 | hub-100000 | PGK-F | M1 | Q-s>l | latency_p95_us | µs | PG-CTE 608 (G1, S3); PGK-F 87.5 |
| S5a4 | hub-100000 | PGK-F | M1 | Q-s>l | latency_p99_us | µs | PG-CTE 984 (G1, S3); PGK-F 106 |
| S5a4 | hub-100000 | PGK-F | M1 | update | latency_p50_us | µs | PG-CTE 3,620 (G1, S3); PGK-F 3,600 |
| S5a4 | hub-100000 | PGK-F | M1 | update | latency_p95_us | µs | PG-CTE 5,040 (G1, S3); PGK-F 8,280 |
| S5a4 | hub-100000 | PGK-F | M1 | update | latency_p99_us | µs | PG-CTE 5,040 (G1, S3); PGK-F 11,300 |
| S5a4 | hub-100000 | PGK-F | M2 | - | lag_max_ms | ms | PG-CTE - (not measured in G1); PGK-F 55.8 |
| S5a4 | hub-100000 | PGK-F | M2 | - | lag_p50_ms | ms | PG-CTE - (not measured in G1); PGK-F 19.2 |
| S5a4 | hub-100000 | PGK-F | M2 | - | lag_p95_ms | ms | PG-CTE - (not measured in G1); PGK-F 50 |
| S5a4 | hub-100000 | PGK-F | M2 | - | lag_p99_ms | ms | PG-CTE - (not measured in G1); PGK-F 54 |
| S5a4 | hub-100000 | PGK-F | M2 | - | stack_cores_mean | cores | PG-CTE 1.15 (G1, S3); PGK-F 0.0711 |
| S5a4 | hub-100000 | PGK-F | M2 | - | stack_cpu_s_per_ok | CPU s/request | PG-CTE 0.0528 (G1, S3); PGK-F 0.000112 |
| S5a4 | hub-100000 | PGK-F | M2 | - | stack_total_steady_bytes | bytes | PG-CTE 4,880,000,000 (G1, S3); PGK-F 700,000,000 |
| S5a4 | hub-100000 | PGK-F | M2 | - | stale_share | % | PG-CTE 0 (G1, S3); PGK-F 0.0632 |
| S5a4 | hub-100000 | PGK-F | M2 | - | throughput_ok_per_s | requests/s | PG-CTE 21.6 (G1, S3); PGK-F 629 |
| S5a4 | hub-100000 | PGK-F | M2 | Q+l | latency_p50_us | µs | PG-CTE 203,000 (G1, S3); PGK-F 79.5 |
| S5a4 | hub-100000 | PGK-F | M2 | Q+l | latency_p95_us | µs | PG-CTE 366,000 (G1, S3); PGK-F 108 |
| S5a4 | hub-100000 | PGK-F | M2 | Q+l | latency_p99_us | µs | PG-CTE 427,000 (G1, S3); PGK-F 128 |
| S5a4 | hub-100000 | PGK-F | M2 | Q+s | latency_p50_us | µs | PG-CTE 16,100 (G1, S3); PGK-F 80 |
| S5a4 | hub-100000 | PGK-F | M2 | Q+s | latency_p95_us | µs | PG-CTE 150,000 (G1, S3); PGK-F 108 |
| S5a4 | hub-100000 | PGK-F | M2 | Q+s | latency_p99_us | µs | PG-CTE 286,000 (G1, S3); PGK-F 128 |
| S5a4 | hub-100000 | PGK-F | M2 | Q-br | latency_p50_us | µs | PG-CTE 436 (G1, S3); PGK-F 79 |
| S5a4 | hub-100000 | PGK-F | M2 | Q-br | latency_p95_us | µs | PG-CTE 268,000 (G1, S3); PGK-F 106 |
| S5a4 | hub-100000 | PGK-F | M2 | Q-br | latency_p99_us | µs | PG-CTE 268,000 (G1, S3); PGK-F 124 |
| S5a4 | hub-100000 | PGK-F | M2 | Q-l>s | latency_p50_us | µs | PG-CTE 253,000 (G1, S3); PGK-F 79 |
| S5a4 | hub-100000 | PGK-F | M2 | Q-l>s | latency_p95_us | µs | PG-CTE 447,000 (G1, S3); PGK-F 108 |
| S5a4 | hub-100000 | PGK-F | M2 | Q-l>s | latency_p99_us | µs | PG-CTE 460,000 (G1, S3); PGK-F 125 |
| S5a4 | hub-100000 | PGK-F | M2 | Q-s>l | latency_p50_us | µs | PG-CTE 403 (G1, S3); PGK-F 79 |
| S5a4 | hub-100000 | PGK-F | M2 | Q-s>l | latency_p95_us | µs | PG-CTE 604 (G1, S3); PGK-F 108 |
| S5a4 | hub-100000 | PGK-F | M2 | Q-s>l | latency_p99_us | µs | PG-CTE 665 (G1, S3); PGK-F 130 |
| S5a4 | hub-100000 | PGK-F | M2 | update | latency_p50_us | µs | PG-CTE 3,300 (G1, S3); PGK-F 4,490 |
| S5a4 | hub-100000 | PGK-F | M2 | update | latency_p95_us | µs | PG-CTE 4,180 (G1, S3); PGK-F 11,700 |
| S5a4 | hub-100000 | PGK-F | M2 | update | latency_p99_us | µs | PG-CTE 4,570 (G1, S3); PGK-F 17,400 |
| S5a4 | hub-100000 | PGK-F | R16 | - | stack_cores_mean | cores | PG-CTE 7.75 (G1, S3); PGK-F 4.76 |
| S5a4 | hub-100000 | PGK-F | R16 | - | stack_cpu_s_per_ok | CPU s/request | PG-CTE 0.136 (G1, S3); PGK-F 4.54e-05 |
| S5a4 | hub-100000 | PGK-F | R16 | - | stack_total_steady_bytes | bytes | PG-CTE 1,130,000,000 (G1, S3); PGK-F 427,000,000 |
| S5a4 | hub-100000 | PGK-F | R16 | - | stale_share | % | PG-CTE 0 (G1, S3); PGK-F 0 |
| S5a4 | hub-100000 | PGK-F | R16 | - | throughput_ok_per_s | requests/s | PG-CTE 55.5 (G1, S3); PGK-F 103,000 |
| S5a4 | hub-100000 | PGK-F | R16 | Q+l | latency_p50_us | µs | PG-CTE 540,000 (G1, S3); PGK-F 148 |
| S5a4 | hub-100000 | PGK-F | R16 | Q+l | latency_p95_us | µs | PG-CTE 912,000 (G1, S3); PGK-F 248 |
| S5a4 | hub-100000 | PGK-F | R16 | Q+l | latency_p99_us | µs | PG-CTE 952,000 (G1, S3); PGK-F 312 |
| S5a4 | hub-100000 | PGK-F | R16 | Q+s | latency_p50_us | µs | PG-CTE 37,600 (G1, S3); PGK-F 148 |
| S5a4 | hub-100000 | PGK-F | R16 | Q+s | latency_p95_us | µs | PG-CTE 248,000 (G1, S3); PGK-F 248 |
| S5a4 | hub-100000 | PGK-F | R16 | Q+s | latency_p99_us | µs | PG-CTE 405,000 (G1, S3); PGK-F 312 |
| S5a4 | hub-100000 | PGK-F | R16 | Q-l>s | latency_p50_us | µs | PG-CTE 931,000 (G1, S3); PGK-F 148 |
| S5a4 | hub-100000 | PGK-F | R16 | Q-l>s | latency_p95_us | µs | PG-CTE 990,000 (G1, S3); PGK-F 248 |
| S5a4 | hub-100000 | PGK-F | R16 | Q-l>s | latency_p99_us | µs | PG-CTE 1,010,000 (G1, S3); PGK-F 312 |
| S5a4 | hub-100000 | PGK-F | R16 | Q-s>l | latency_p50_us | µs | PG-CTE 2,010 (G1, S3); PGK-F 148 |
| S5a4 | hub-100000 | PGK-F | R16 | Q-s>l | latency_p95_us | µs | PG-CTE 16,000 (G1, S3); PGK-F 248 |
| S5a4 | hub-100000 | PGK-F | R16 | Q-s>l | latency_p99_us | µs | PG-CTE 20,000 (G1, S3); PGK-F 312 |
| S5a4 | hub-100000 | PGK-F | observation | - | stack_total_peak_bytes | bytes | PG-CTE 5,570,000,000 (G1, S3); PGK-F 728,000,000 |
| S5a4 | hub-100000 | N4J-GDS | L | - | stack_cores_mean | cores | N4J-CY - (not measured in G1); N4J-GDS 3.74 |
| S5a4 | hub-100000 | N4J-GDS | L | - | stack_cpu_s_per_ok | CPU s/request | N4J-CY - (not measured in G1); N4J-GDS 0.0009 |
| S5a4 | hub-100000 | N4J-GDS | L | - | stack_total_steady_bytes | bytes | N4J-CY - (not measured in G1); N4J-GDS 2,900,000,000 |
| S5a4 | hub-100000 | N4J-GDS | L | - | stale_share | % | N4J-CY - (not measured in G1); N4J-GDS 0 |
| S5a4 | hub-100000 | N4J-GDS | L | - | throughput_ok_per_s | requests/s | N4J-CY - (not measured in G1); N4J-GDS 4,150 |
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
| S5a4 | hub-100000 | N4J-GDS | M1 | - | stack_total_steady_bytes | bytes | N4J-CY 2,840,000,000 (G1, S3); N4J-GDS 2,880,000,000 |
| S5a4 | hub-100000 | N4J-GDS | M1 | - | stale_share | % | N4J-CY 0 (G1, S3); N4J-GDS 0.17 |
| S5a4 | hub-100000 | N4J-GDS | M1 | - | throughput_ok_per_s | requests/s | N4J-CY 11.8 (G1, S3); N4J-GDS 4,160 |
| S5a4 | hub-100000 | N4J-GDS | M1 | Q+l | latency_p50_us | µs | N4J-CY 391 (G1, S3); N4J-GDS 202 |
| S5a4 | hub-100000 | N4J-GDS | M1 | Q+l | latency_p95_us | µs | N4J-CY 593 (G1, S3); N4J-GDS 644 |
| S5a4 | hub-100000 | N4J-GDS | M1 | Q+l | latency_p99_us | µs | N4J-CY 674 (G1, S3); N4J-GDS 2,970 |
| S5a4 | hub-100000 | N4J-GDS | M1 | Q+s | latency_p50_us | µs | N4J-CY 294 (G1, S3); N4J-GDS 202 |
| S5a4 | hub-100000 | N4J-GDS | M1 | Q+s | latency_p95_us | µs | N4J-CY 610 (G1, S3); N4J-GDS 659 |
| S5a4 | hub-100000 | N4J-GDS | M1 | Q+s | latency_p99_us | µs | N4J-CY 682 (G1, S3); N4J-GDS 2,960 |
| S5a4 | hub-100000 | N4J-GDS | M1 | Q-br | latency_p50_us | µs | N4J-CY 250 (G1, S3); N4J-GDS 202 |
| S5a4 | hub-100000 | N4J-GDS | M1 | Q-br | latency_p95_us | µs | N4J-CY 938 (G1, S3); N4J-GDS 643 |
| S5a4 | hub-100000 | N4J-GDS | M1 | Q-br | latency_p99_us | µs | N4J-CY 938 (G1, S3); N4J-GDS 2,610 |
| S5a4 | hub-100000 | N4J-GDS | M1 | Q-l>s | latency_p50_us | µs | N4J-CY 266 (G1, S3); N4J-GDS 203 |
| S5a4 | hub-100000 | N4J-GDS | M1 | Q-l>s | latency_p95_us | µs | N4J-CY 498 (G1, S3); N4J-GDS 637 |
| S5a4 | hub-100000 | N4J-GDS | M1 | Q-l>s | latency_p99_us | µs | N4J-CY 552 (G1, S3); N4J-GDS 2,790 |
| S5a4 | hub-100000 | N4J-GDS | M1 | Q-s>l | latency_p50_us | µs | N4J-CY 252 (G1, S3); N4J-GDS 202 |
| S5a4 | hub-100000 | N4J-GDS | M1 | Q-s>l | latency_p95_us | µs | N4J-CY 516 (G1, S3); N4J-GDS 640 |
| S5a4 | hub-100000 | N4J-GDS | M1 | Q-s>l | latency_p99_us | µs | N4J-CY 602 (G1, S3); N4J-GDS 2,700 |
| S5a4 | hub-100000 | N4J-GDS | M1 | update | latency_p50_us | µs | N4J-CY 3,890 (G1, S3); N4J-GDS 4,380 |
| S5a4 | hub-100000 | N4J-GDS | M1 | update | latency_p95_us | µs | N4J-CY 5,050 (G1, S3); N4J-GDS 9,860 |
| S5a4 | hub-100000 | N4J-GDS | M1 | update | latency_p99_us | µs | N4J-CY 5,050 (G1, S3); N4J-GDS 15,000 |
| S5a4 | hub-100000 | N4J-GDS | M2 | - | lag_max_ms | ms | N4J-CY - (not measured in G1); N4J-GDS 94.4 |
| S5a4 | hub-100000 | N4J-GDS | M2 | - | lag_p50_ms | ms | N4J-CY - (not measured in G1); N4J-GDS 44.6 |
| S5a4 | hub-100000 | N4J-GDS | M2 | - | lag_p95_ms | ms | N4J-CY - (not measured in G1); N4J-GDS 78.3 |
| S5a4 | hub-100000 | N4J-GDS | M2 | - | lag_p99_ms | ms | N4J-CY - (not measured in G1); N4J-GDS 90.1 |
| S5a4 | hub-100000 | N4J-GDS | M2 | - | stack_cores_mean | cores | N4J-CY 0.015 (G1, S3); N4J-GDS 2.07 |
| S5a4 | hub-100000 | N4J-GDS | M2 | - | stack_cpu_s_per_ok | CPU s/request | N4J-CY 0.000686 (G1, S3); N4J-GDS 0.00325 |
| S5a4 | hub-100000 | N4J-GDS | M2 | - | stack_total_steady_bytes | bytes | N4J-CY 2,840,000,000 (G1, S3); N4J-GDS 2,900,000,000 |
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
| S5a4 | hub-100000 | N4J-GDS | M2 | Q-l>s | latency_p99_us | µs | N4J-CY 1,140 (G1, S3); N4J-GDS 509 |
| S5a4 | hub-100000 | N4J-GDS | M2 | Q-s>l | latency_p50_us | µs | N4J-CY 206 (G1, S3); N4J-GDS 170 |
| S5a4 | hub-100000 | N4J-GDS | M2 | Q-s>l | latency_p95_us | µs | N4J-CY 444 (G1, S3); N4J-GDS 352 |
| S5a4 | hub-100000 | N4J-GDS | M2 | Q-s>l | latency_p99_us | µs | N4J-CY 478 (G1, S3); N4J-GDS 482 |
| S5a4 | hub-100000 | N4J-GDS | M2 | update | latency_p50_us | µs | N4J-CY 3,380 (G1, S3); N4J-GDS 5,030 |
| S5a4 | hub-100000 | N4J-GDS | M2 | update | latency_p95_us | µs | N4J-CY 4,420 (G1, S3); N4J-GDS 13,300 |
| S5a4 | hub-100000 | N4J-GDS | M2 | update | latency_p99_us | µs | N4J-CY 4,800 (G1, S3); N4J-GDS 19,500 |
| S5a4 | hub-100000 | N4J-GDS | R16 | - | stack_cores_mean | cores | N4J-CY 6.31 (G1, S3); N4J-GDS 6.67 |
| S5a4 | hub-100000 | N4J-GDS | R16 | - | stack_cpu_s_per_ok | CPU s/request | N4J-CY 0.000146 (G1, S3); N4J-GDS 0.000213 |
| S5a4 | hub-100000 | N4J-GDS | R16 | - | stack_total_steady_bytes | bytes | N4J-CY 2,790,000,000 (G1, S3); N4J-GDS 2,840,000,000 |
| S5a4 | hub-100000 | N4J-GDS | R16 | - | stale_share | % | N4J-CY 0 (G1, S3); N4J-GDS 0 |
| S5a4 | hub-100000 | N4J-GDS | R16 | - | throughput_ok_per_s | requests/s | N4J-CY 41,900 (G1, S3); N4J-GDS 31,000 |
| S5a4 | hub-100000 | N4J-GDS | R16 | Q+l | latency_p50_us | µs | N4J-CY 328 (G1, S3); N4J-GDS 308 |
| S5a4 | hub-100000 | N4J-GDS | R16 | Q+l | latency_p95_us | µs | N4J-CY 770 (G1, S3); N4J-GDS 1,050 |
| S5a4 | hub-100000 | N4J-GDS | R16 | Q+l | latency_p99_us | µs | N4J-CY 1,660 (G1, S3); N4J-GDS 2,750 |
| S5a4 | hub-100000 | N4J-GDS | R16 | Q+s | latency_p50_us | µs | N4J-CY 310 (G1, S3); N4J-GDS 308 |
| S5a4 | hub-100000 | N4J-GDS | R16 | Q+s | latency_p95_us | µs | N4J-CY 728 (G1, S3); N4J-GDS 1,050 |
| S5a4 | hub-100000 | N4J-GDS | R16 | Q+s | latency_p99_us | µs | N4J-CY 1,620 (G1, S3); N4J-GDS 2,820 |
| S5a4 | hub-100000 | N4J-GDS | R16 | Q-l>s | latency_p50_us | µs | N4J-CY 278 (G1, S3); N4J-GDS 308 |
| S5a4 | hub-100000 | N4J-GDS | R16 | Q-l>s | latency_p95_us | µs | N4J-CY 638 (G1, S3); N4J-GDS 1,050 |
| S5a4 | hub-100000 | N4J-GDS | R16 | Q-l>s | latency_p99_us | µs | N4J-CY 1,470 (G1, S3); N4J-GDS 2,890 |
| S5a4 | hub-100000 | N4J-GDS | R16 | Q-s>l | latency_p50_us | µs | N4J-CY 276 (G1, S3); N4J-GDS 308 |
| S5a4 | hub-100000 | N4J-GDS | R16 | Q-s>l | latency_p95_us | µs | N4J-CY 630 (G1, S3); N4J-GDS 1,040 |
| S5a4 | hub-100000 | N4J-GDS | R16 | Q-s>l | latency_p99_us | µs | N4J-CY 1,480 (G1, S3); N4J-GDS 2,800 |
| S5a4 | hub-100000 | N4J-GDS | observation | - | stack_total_peak_bytes | bytes | N4J-CY 2,880,000,000 (G1, S3); N4J-GDS 2,930,000,000 |
| S5a4 | sparse-d4-100000 | PGK-F | L | - | stack_cores_mean | cores | PG-CTE - (not measured in G1); PGK-F 0.164 |
| S5a4 | sparse-d4-100000 | PGK-F | L | - | stack_cpu_s_per_ok | CPU s/request | PG-CTE - (not measured in G1); PGK-F 3.95e-05 |
| S5a4 | sparse-d4-100000 | PGK-F | L | - | stack_total_steady_bytes | bytes | PG-CTE - (not measured in G1); PGK-F 339,000,000 |
| S5a4 | sparse-d4-100000 | PGK-F | L | - | stale_share | % | PG-CTE - (not measured in G1); PGK-F 0 |
| S5a4 | sparse-d4-100000 | PGK-F | L | - | throughput_ok_per_s | requests/s | PG-CTE - (not measured in G1); PGK-F 4,150 |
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
| S5a4 | sparse-d4-100000 | PGK-F | M1 | - | stack_total_steady_bytes | bytes | PG-CTE 3,410,000,000 (G1, S3); PGK-F 532,000,000 |
| S5a4 | sparse-d4-100000 | PGK-F | M1 | - | stale_share | % | PG-CTE 0 (G1, S3); PGK-F 0.0773 |
| S5a4 | sparse-d4-100000 | PGK-F | M1 | - | throughput_ok_per_s | requests/s | PG-CTE 14.9 (G1, S3); PGK-F 4,160 |
| S5a4 | sparse-d4-100000 | PGK-F | M1 | Q+l | latency_p50_us | µs | PG-CTE 134,000 (G1, S3); PGK-F 60 |
| S5a4 | sparse-d4-100000 | PGK-F | M1 | Q+l | latency_p95_us | µs | PG-CTE 250,000 (G1, S3); PGK-F 88 |
| S5a4 | sparse-d4-100000 | PGK-F | M1 | Q+l | latency_p99_us | µs | PG-CTE 267,000 (G1, S3); PGK-F 108 |
| S5a4 | sparse-d4-100000 | PGK-F | M1 | Q+s | latency_p50_us | µs | PG-CTE 451 (G1, S3); PGK-F 60 |
| S5a4 | sparse-d4-100000 | PGK-F | M1 | Q+s | latency_p95_us | µs | PG-CTE 1,180 (G1, S3); PGK-F 88 |
| S5a4 | sparse-d4-100000 | PGK-F | M1 | Q+s | latency_p99_us | µs | PG-CTE 1,840 (G1, S3); PGK-F 108 |
| S5a4 | sparse-d4-100000 | PGK-F | M1 | Q-br | latency_p50_us | µs | PG-CTE - (not measured in G1); PGK-F 57 |
| S5a4 | sparse-d4-100000 | PGK-F | M1 | Q-br | latency_p95_us | µs | PG-CTE - (not measured in G1); PGK-F 87 |
| S5a4 | sparse-d4-100000 | PGK-F | M1 | Q-br | latency_p99_us | µs | PG-CTE - (not measured in G1); PGK-F 106 |
| S5a4 | sparse-d4-100000 | PGK-F | M1 | Q-l>s | latency_p50_us | µs | PG-CTE 287,000 (G1, S3); PGK-F 59 |
| S5a4 | sparse-d4-100000 | PGK-F | M1 | Q-l>s | latency_p95_us | µs | PG-CTE 330,000 (G1, S3); PGK-F 88 |
| S5a4 | sparse-d4-100000 | PGK-F | M1 | Q-l>s | latency_p99_us | µs | PG-CTE 338,000 (G1, S3); PGK-F 107 |
| S5a4 | sparse-d4-100000 | PGK-F | M1 | Q-s>l | latency_p50_us | µs | PG-CTE 248 (G1, S3); PGK-F 59 |
| S5a4 | sparse-d4-100000 | PGK-F | M1 | Q-s>l | latency_p95_us | µs | PG-CTE 538 (G1, S3); PGK-F 88 |
| S5a4 | sparse-d4-100000 | PGK-F | M1 | Q-s>l | latency_p99_us | µs | PG-CTE 608 (G1, S3); PGK-F 108 |
| S5a4 | sparse-d4-100000 | PGK-F | M1 | update | latency_p50_us | µs | PG-CTE 3,520 (G1, S3); PGK-F 3,590 |
| S5a4 | sparse-d4-100000 | PGK-F | M1 | update | latency_p95_us | µs | PG-CTE 4,880 (G1, S3); PGK-F 8,480 |
| S5a4 | sparse-d4-100000 | PGK-F | M1 | update | latency_p99_us | µs | PG-CTE 4,880 (G1, S3); PGK-F 12,000 |
| S5a4 | sparse-d4-100000 | PGK-F | M2 | - | lag_max_ms | ms | PG-CTE - (not measured in G1); PGK-F 58.1 |
| S5a4 | sparse-d4-100000 | PGK-F | M2 | - | lag_p50_ms | ms | PG-CTE - (not measured in G1); PGK-F 25.1 |
| S5a4 | sparse-d4-100000 | PGK-F | M2 | - | lag_p95_ms | ms | PG-CTE - (not measured in G1); PGK-F 53.5 |
| S5a4 | sparse-d4-100000 | PGK-F | M2 | - | lag_p99_ms | ms | PG-CTE - (not measured in G1); PGK-F 56.5 |
| S5a4 | sparse-d4-100000 | PGK-F | M2 | - | stack_cores_mean | cores | PG-CTE 1 (G1, S3); PGK-F 0.0679 |
| S5a4 | sparse-d4-100000 | PGK-F | M2 | - | stack_cpu_s_per_ok | CPU s/request | PG-CTE 0.0378 (G1, S3); PGK-F 0.000107 |
| S5a4 | sparse-d4-100000 | PGK-F | M2 | - | stack_total_steady_bytes | bytes | PG-CTE 3,520,000,000 (G1, S3); PGK-F 522,000,000 |
| S5a4 | sparse-d4-100000 | PGK-F | M2 | - | stale_share | % | PG-CTE 0 (G1, S3); PGK-F 0.0474 |
| S5a4 | sparse-d4-100000 | PGK-F | M2 | - | throughput_ok_per_s | requests/s | PG-CTE 26.2 (G1, S3); PGK-F 626 |
| S5a4 | sparse-d4-100000 | PGK-F | M2 | Q+l | latency_p50_us | µs | PG-CTE 109,000 (G1, S3); PGK-F 80 |
| S5a4 | sparse-d4-100000 | PGK-F | M2 | Q+l | latency_p95_us | µs | PG-CTE 218,000 (G1, S3); PGK-F 108 |
| S5a4 | sparse-d4-100000 | PGK-F | M2 | Q+l | latency_p99_us | µs | PG-CTE 255,000 (G1, S3); PGK-F 129 |
| S5a4 | sparse-d4-100000 | PGK-F | M2 | Q+s | latency_p50_us | µs | PG-CTE 515 (G1, S3); PGK-F 80 |
| S5a4 | sparse-d4-100000 | PGK-F | M2 | Q+s | latency_p95_us | µs | PG-CTE 1,330 (G1, S3); PGK-F 108 |
| S5a4 | sparse-d4-100000 | PGK-F | M2 | Q+s | latency_p99_us | µs | PG-CTE 2,920 (G1, S3); PGK-F 129 |
| S5a4 | sparse-d4-100000 | PGK-F | M2 | Q-br | latency_p50_us | µs | PG-CTE 596 (G1, S3); PGK-F 79 |
| S5a4 | sparse-d4-100000 | PGK-F | M2 | Q-br | latency_p95_us | µs | PG-CTE 330,000 (G1, S3); PGK-F 110 |
| S5a4 | sparse-d4-100000 | PGK-F | M2 | Q-br | latency_p99_us | µs | PG-CTE 351,000 (G1, S3); PGK-F 129 |
| S5a4 | sparse-d4-100000 | PGK-F | M2 | Q-l>s | latency_p50_us | µs | PG-CTE 237,000 (G1, S3); PGK-F 79 |
| S5a4 | sparse-d4-100000 | PGK-F | M2 | Q-l>s | latency_p95_us | µs | PG-CTE 332,000 (G1, S3); PGK-F 106 |
| S5a4 | sparse-d4-100000 | PGK-F | M2 | Q-l>s | latency_p99_us | µs | PG-CTE 350,000 (G1, S3); PGK-F 128 |
| S5a4 | sparse-d4-100000 | PGK-F | M2 | Q-s>l | latency_p50_us | µs | PG-CTE 286 (G1, S3); PGK-F 80 |
| S5a4 | sparse-d4-100000 | PGK-F | M2 | Q-s>l | latency_p95_us | µs | PG-CTE 504 (G1, S3); PGK-F 108 |
| S5a4 | sparse-d4-100000 | PGK-F | M2 | Q-s>l | latency_p99_us | µs | PG-CTE 530 (G1, S3); PGK-F 128 |
| S5a4 | sparse-d4-100000 | PGK-F | M2 | update | latency_p50_us | µs | PG-CTE 3,200 (G1, S3); PGK-F 4,720 |
| S5a4 | sparse-d4-100000 | PGK-F | M2 | update | latency_p95_us | µs | PG-CTE 3,770 (G1, S3); PGK-F 12,100 |
| S5a4 | sparse-d4-100000 | PGK-F | M2 | update | latency_p99_us | µs | PG-CTE 5,360 (G1, S3); PGK-F 17,500 |
| S5a4 | sparse-d4-100000 | PGK-F | R16 | - | stack_cores_mean | cores | PG-CTE 7.75 (G1, S3); PGK-F 4.73 |
| S5a4 | sparse-d4-100000 | PGK-F | R16 | - | stack_cpu_s_per_ok | CPU s/request | PG-CTE 0.105 (G1, S3); PGK-F 4.52e-05 |
| S5a4 | sparse-d4-100000 | PGK-F | R16 | - | stack_total_steady_bytes | bytes | PG-CTE 911,000,000 (G1, S3); PGK-F 326,000,000 |
| S5a4 | sparse-d4-100000 | PGK-F | R16 | - | stale_share | % | PG-CTE 0 (G1, S3); PGK-F 0 |
| S5a4 | sparse-d4-100000 | PGK-F | R16 | - | throughput_ok_per_s | requests/s | PG-CTE 72 (G1, S3); PGK-F 103,000 |
| S5a4 | sparse-d4-100000 | PGK-F | R16 | Q+l | latency_p50_us | µs | PG-CTE 335,000 (G1, S3); PGK-F 149 |
| S5a4 | sparse-d4-100000 | PGK-F | R16 | Q+l | latency_p95_us | µs | PG-CTE 715,000 (G1, S3); PGK-F 248 |
| S5a4 | sparse-d4-100000 | PGK-F | R16 | Q+l | latency_p99_us | µs | PG-CTE 815,000 (G1, S3); PGK-F 311 |
| S5a4 | sparse-d4-100000 | PGK-F | R16 | Q+s | latency_p50_us | µs | PG-CTE 606 (G1, S3); PGK-F 149 |
| S5a4 | sparse-d4-100000 | PGK-F | R16 | Q+s | latency_p95_us | µs | PG-CTE 14,600 (G1, S3); PGK-F 248 |
| S5a4 | sparse-d4-100000 | PGK-F | R16 | Q+s | latency_p99_us | µs | PG-CTE 21,600 (G1, S3); PGK-F 310 |
| S5a4 | sparse-d4-100000 | PGK-F | R16 | Q-l>s | latency_p50_us | µs | PG-CTE 814,000 (G1, S3); PGK-F 148 |
| S5a4 | sparse-d4-100000 | PGK-F | R16 | Q-l>s | latency_p95_us | µs | PG-CTE 868,000 (G1, S3); PGK-F 248 |
| S5a4 | sparse-d4-100000 | PGK-F | R16 | Q-l>s | latency_p99_us | µs | PG-CTE 885,000 (G1, S3); PGK-F 309 |
| S5a4 | sparse-d4-100000 | PGK-F | R16 | Q-s>l | latency_p50_us | µs | PG-CTE 123 (G1, S3); PGK-F 148 |
| S5a4 | sparse-d4-100000 | PGK-F | R16 | Q-s>l | latency_p95_us | µs | PG-CTE 15,700 (G1, S3); PGK-F 247 |
| S5a4 | sparse-d4-100000 | PGK-F | R16 | Q-s>l | latency_p99_us | µs | PG-CTE 23,900 (G1, S3); PGK-F 310 |
| S5a4 | sparse-d4-100000 | PGK-F | observation | - | stack_total_peak_bytes | bytes | PG-CTE 4,390,000,000 (G1, S3); PGK-F 548,000,000 |
| S5a4 | sparse-d4-100000 | N4J-GDS | L | - | stack_cores_mean | cores | N4J-CY - (not measured in G1); N4J-GDS 3.03 |
| S5a4 | sparse-d4-100000 | N4J-GDS | L | - | stack_cpu_s_per_ok | CPU s/request | N4J-CY - (not measured in G1); N4J-GDS 0.000729 |
| S5a4 | sparse-d4-100000 | N4J-GDS | L | - | stack_total_steady_bytes | bytes | N4J-CY - (not measured in G1); N4J-GDS 2,890,000,000 |
| S5a4 | sparse-d4-100000 | N4J-GDS | L | - | stale_share | % | N4J-CY - (not measured in G1); N4J-GDS 0 |
| S5a4 | sparse-d4-100000 | N4J-GDS | L | - | throughput_ok_per_s | requests/s | N4J-CY - (not measured in G1); N4J-GDS 4,150 |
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
| S5a4 | sparse-d4-100000 | N4J-GDS | M1 | - | stack_total_steady_bytes | bytes | N4J-CY 2,830,000,000 (G1, S3); N4J-GDS 2,870,000,000 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M1 | - | stale_share | % | N4J-CY 0 (G1, S3); N4J-GDS 0.191 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M1 | - | throughput_ok_per_s | requests/s | N4J-CY 14.9 (G1, S3); N4J-GDS 4,160 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M1 | Q+l | latency_p50_us | µs | N4J-CY 380 (G1, S3); N4J-GDS 154 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M1 | Q+l | latency_p95_us | µs | N4J-CY 668 (G1, S3); N4J-GDS 502 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M1 | Q+l | latency_p99_us | µs | N4J-CY 886 (G1, S3); N4J-GDS 2,150 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M1 | Q+s | latency_p50_us | µs | N4J-CY 236 (G1, S3); N4J-GDS 154 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M1 | Q+s | latency_p95_us | µs | N4J-CY 502 (G1, S3); N4J-GDS 497 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M1 | Q+s | latency_p99_us | µs | N4J-CY 603 (G1, S3); N4J-GDS 2,170 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M1 | Q-br | latency_p50_us | µs | N4J-CY - (not measured in G1); N4J-GDS 153 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M1 | Q-br | latency_p95_us | µs | N4J-CY - (not measured in G1); N4J-GDS 487 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M1 | Q-br | latency_p99_us | µs | N4J-CY - (not measured in G1); N4J-GDS 1,940 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M1 | Q-l>s | latency_p50_us | µs | N4J-CY 233 (G1, S3); N4J-GDS 154 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M1 | Q-l>s | latency_p95_us | µs | N4J-CY 510 (G1, S3); N4J-GDS 517 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M1 | Q-l>s | latency_p99_us | µs | N4J-CY 634 (G1, S3); N4J-GDS 2,100 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M1 | Q-s>l | latency_p50_us | µs | N4J-CY 310 (G1, S3); N4J-GDS 155 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M1 | Q-s>l | latency_p95_us | µs | N4J-CY 565 (G1, S3); N4J-GDS 498 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M1 | Q-s>l | latency_p99_us | µs | N4J-CY 712 (G1, S3); N4J-GDS 1,960 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M1 | update | latency_p50_us | µs | N4J-CY 3,660 (G1, S3); N4J-GDS 4,180 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M1 | update | latency_p95_us | µs | N4J-CY 4,960 (G1, S3); N4J-GDS 9,750 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M1 | update | latency_p99_us | µs | N4J-CY 4,960 (G1, S3); N4J-GDS 15,700 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M2 | - | lag_max_ms | ms | N4J-CY - (not measured in G1); N4J-GDS 111 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M2 | - | lag_p50_ms | ms | N4J-CY - (not measured in G1); N4J-GDS 49.3 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M2 | - | lag_p95_ms | ms | N4J-CY - (not measured in G1); N4J-GDS 82.5 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M2 | - | lag_p99_ms | ms | N4J-CY - (not measured in G1); N4J-GDS 101 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M2 | - | stack_cores_mean | cores | N4J-CY 0.0141 (G1, S3); N4J-GDS 1.57 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M2 | - | stack_cpu_s_per_ok | CPU s/request | N4J-CY 0.000531 (G1, S3); N4J-GDS 0.00248 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M2 | - | stack_total_steady_bytes | bytes | N4J-CY 2,830,000,000 (G1, S3); N4J-GDS 2,890,000,000 |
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
| S5a4 | sparse-d4-100000 | N4J-GDS | M2 | update | latency_p50_us | µs | N4J-CY 3,240 (G1, S3); N4J-GDS 4,950 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M2 | update | latency_p95_us | µs | N4J-CY 3,880 (G1, S3); N4J-GDS 13,000 |
| S5a4 | sparse-d4-100000 | N4J-GDS | M2 | update | latency_p99_us | µs | N4J-CY 5,270 (G1, S3); N4J-GDS 19,300 |
| S5a4 | sparse-d4-100000 | N4J-GDS | R16 | - | stack_cores_mean | cores | N4J-CY 6.34 (G1, S3); N4J-GDS 6.64 |
| S5a4 | sparse-d4-100000 | N4J-GDS | R16 | - | stack_cpu_s_per_ok | CPU s/request | N4J-CY 0.000147 (G1, S3); N4J-GDS 0.000207 |
| S5a4 | sparse-d4-100000 | N4J-GDS | R16 | - | stack_total_steady_bytes | bytes | N4J-CY 2,790,000,000 (G1, S3); N4J-GDS 2,830,000,000 |
| S5a4 | sparse-d4-100000 | N4J-GDS | R16 | - | stale_share | % | N4J-CY 0 (G1, S3); N4J-GDS 0 |
| S5a4 | sparse-d4-100000 | N4J-GDS | R16 | - | throughput_ok_per_s | requests/s | N4J-CY 41,600 (G1, S3); N4J-GDS 31,600 |
| S5a4 | sparse-d4-100000 | N4J-GDS | R16 | Q+l | latency_p50_us | µs | N4J-CY 460 (G1, S3); N4J-GDS 302 |
| S5a4 | sparse-d4-100000 | N4J-GDS | R16 | Q+l | latency_p95_us | µs | N4J-CY 934 (G1, S3); N4J-GDS 1,040 |
| S5a4 | sparse-d4-100000 | N4J-GDS | R16 | Q+l | latency_p99_us | µs | N4J-CY 2,200 (G1, S3); N4J-GDS 2,700 |
| S5a4 | sparse-d4-100000 | N4J-GDS | R16 | Q+s | latency_p50_us | µs | N4J-CY 258 (G1, S3); N4J-GDS 302 |
| S5a4 | sparse-d4-100000 | N4J-GDS | R16 | Q+s | latency_p95_us | µs | N4J-CY 652 (G1, S3); N4J-GDS 1,030 |
| S5a4 | sparse-d4-100000 | N4J-GDS | R16 | Q+s | latency_p99_us | µs | N4J-CY 1,690 (G1, S3); N4J-GDS 2,720 |
| S5a4 | sparse-d4-100000 | N4J-GDS | R16 | Q-l>s | latency_p50_us | µs | N4J-CY 256 (G1, S3); N4J-GDS 302 |
| S5a4 | sparse-d4-100000 | N4J-GDS | R16 | Q-l>s | latency_p95_us | µs | N4J-CY 641 (G1, S3); N4J-GDS 1,030 |
| S5a4 | sparse-d4-100000 | N4J-GDS | R16 | Q-l>s | latency_p99_us | µs | N4J-CY 1,710 (G1, S3); N4J-GDS 2,770 |
| S5a4 | sparse-d4-100000 | N4J-GDS | R16 | Q-s>l | latency_p50_us | µs | N4J-CY 256 (G1, S3); N4J-GDS 300 |
| S5a4 | sparse-d4-100000 | N4J-GDS | R16 | Q-s>l | latency_p95_us | µs | N4J-CY 644 (G1, S3); N4J-GDS 1,020 |
| S5a4 | sparse-d4-100000 | N4J-GDS | R16 | Q-s>l | latency_p99_us | µs | N4J-CY 1,700 (G1, S3); N4J-GDS 2,780 |
| S5a4 | sparse-d4-100000 | N4J-GDS | observation | - | stack_total_peak_bytes | bytes | N4J-CY 2,870,000,000 (G1, S3); N4J-GDS 2,920,000,000 |

## Appendix F. Seeds and windows (section 10)

### F.1 Seeds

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

### F.2 Windows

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
