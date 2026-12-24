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

<!-- generated:summary -->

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
  interval). <!-- generated:kd-load-sentence --> Neo4j's times include starting its server, which
  dominates on the smaller graphs. After loading, Knotrel's arms give the first answer fastest on
  every graph. PostgreSQL's and Neo4j's first answers are slower, by orders of magnitude on the
  larger graphs. Knotrel durable's restart grows with the graph's size. Each table is in section 5.1.
  Two cautions: PGK-F and N4J-GDS time only a step on top of an already loaded database, and K-M's
  restart is not comparable, because it keeps nothing.
- **Correctness.** <!-- generated:correctness-sentence -->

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

<!-- generated:prefer-sentence -->

Statements per topology and group come from the closed set of PLAN 12.3, applied by the frozen
analyzer. Counted over the whole campaign:

<!-- generated:statement-counts -->

The campaign makes no release decision and no claim of overall superiority (PLAN 12.3). A single
interval excluding zero is not a claim. There is no correction for multiple comparisons, and the
number of comparisons is given in 1.3.

**Where Neo4j or PostgreSQL is better** (section 6): every such cell is listed with its effect.
The evidence collected does not establish the mechanism of any of them, so all are marked
**unexplained**. Section 6 also gives what the evidence does establish about them. None is
omitted.

### 1.3 Completeness

<!-- generated:completeness -->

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

<!-- generated:formal-total -->

No further measurement belongs to this campaign. This report covers the core matrix, and the
extended windows are listed in section 9 as not measured. The frozen binaries, configuration,
evidence and pristine copies are kept as they are.

**Formal time** (PLAN 14: host time from each window's start to its last record):

<!-- generated:formal-time -->

**Paired cells per class and session**, as the analyzer emitted them:

<!-- generated:classes -->

### 1.4 G1-R (real-world graphs)

The real-world graphs are kept apart from the generated datasets (PLAN 11.1, r4). web-Google is
descriptive only (1.3):

<!-- generated:statements-g1r -->

## 2. Identities and deviations

### 2.1 Identities

<!-- generated:identities -->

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

<!-- generated:correctness-sentence -->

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

<!-- generated:statements -->

**Paired cells per block, arm pair and class.** SUPERSEDED windows are left out here, and are
counted in 1.3.

<!-- generated:group-classes -->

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

<!-- generated:import-scope -->

**Time to ready** (`ready_s`, median seconds):

<!-- generated:import-ready -->

<!-- generated:kd-load-sentence -->

**Restart to ready** (`restart_to_ready_s`, median seconds):

<!-- generated:import-restart -->

**First answer after ready** (`first_query_s`, median seconds):

<!-- generated:import-first-query -->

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

<!-- generated:section6-summary -->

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

<!-- generated:mh-context -->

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

<!-- generated:level -->

**Scope.** Each cell holds for its dataset, stage, group and this host only (section 9).

## 7. Trade-off view across contracts (descriptive)

PLAN 12.4 puts the durable source of truth (G1) and the derived services (G3) side by side, on the
graphs and stages both groups ran. These are absolute medians only: no ratio, no class, no pairing.
They come from different windows and different contracts.
- **Each group's open-loop rate comes from its own arms** (PLAN 8.1), so M1 and M2 ran at very
  different offered rates in G1 and G3. The offered rate is the first row of each stage. A latency
  at a different rate is not a like-for-like comparison.
- R16 is closed loop with 16 clients in both groups.

<!-- generated:g1-g3 -->

Appendix E has the same view for every query class and every metric both groups share. It also
has the analyzer's own trade-off rows, which cover G3's stage L. Stage L does not exist in G1, so
the G1 side of those rows reads "not measured in G1".

## 8. Operating ranges

The counts below are observations within the measured scope, never general rules.
- No statement of the campaign prefers an arm (section 1.2), so no range is claimed in which one
  approach is better overall.
- The table counts, per dataset and arm pair, the classified cells that favour each side. It is a
  count of cells, not an average, and it carries no claim.

<!-- generated:ranges -->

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

<!-- generated:level-cells -->

## Appendix B. Every cell where a PostgreSQL or Neo4j arm is better (section 6)

<!-- generated:section6 -->

## Appendix C. Correctness in full (section 3)

### C.1 Wrong and stale answers

<!-- generated:correctness -->

### C.2 G3 stale-bound sensitivity

<!-- generated:g3-sensitivity -->

### C.3 Observations not used

<!-- generated:exclusions -->

### C.4 INSUFFICIENT_SAMPLE cells

<!-- generated:insufficient-sample -->

## Appendix D. Block I in full (section 5.1)

Median and range of the 3 repetitions, in seconds, with no interval.

<!-- generated:import -->

## Appendix E. Trade-off view in full (section 7)

### E.1 G1 and G3 side by side, every shared metric

<!-- generated:g1-g3-all -->

### E.2 The analyzer's trade-off rows (G3 stage L)

Values from G1 are labelled with their session.

<!-- generated:tradeoff -->

## Appendix F. Seeds and windows (section 10)

### F.1 Seeds

<!-- generated:seeds -->

### F.2 Windows

<!-- generated:windows -->
