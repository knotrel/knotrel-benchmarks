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

<!-- generated:prefer-sentence -->

Statements per topology and group come from the closed set of PLAN 12.3, applied by the frozen
analyzer. Counted over the whole campaign:

<!-- generated:statement-counts -->

The campaign makes no release decision and no claim of overall superiority (PLAN 12.3). A single
interval excluding zero is not a claim. There is no correction for multiple comparisons, and the
number of comparisons is given in 1.3.

**Where Neo4j or PostgreSQL is better** (section 6): every such cell is listed with its effect.
The evidence collected does not establish the mechanism of any of them, so all are marked
**unexplained**. None is omitted.

### 1.3 Completeness

<!-- generated:completeness -->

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

<!-- generated:formal-total -->

No further measurement belongs to this campaign. This report covers the core matrix, and the
extended windows are listed in section 9 as not measured. The frozen binaries, configuration,
evidence and pristine copies are kept as they are.

**Formal time** (PLAN 14: host time from each window's start to its last record):

<!-- generated:formal-time -->

**Paired cells per class and session**, as the analyzer emitted them:

<!-- generated:classes -->

### 1.4 G1-R (real-world graphs)

The real-world graphs are kept apart from the generated datasets (PLAN 11.1, r4):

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

The oracle and final-state checks of every arm and cell are in the analyses. The largest wrong
and stale counts over rounds and stages are:

<!-- generated:correctness -->

G3 stale-bound sensitivity (PLAN 12.3, A1): only the 1 s bound decides. The 250 ms bound and the
literal rule are shown for sensitivity.

<!-- generated:g3-sensitivity -->

**Observations not used**, with their reasons. Each INVALID observation was replaced by its
repeat where one ran.

<!-- generated:exclusions -->

**INSUFFICIENT_SAMPLE cells** (R5-4). Their values and correctness are published, with no class
and no part in any statement.

<!-- generated:insufficient-sample -->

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

<!-- generated:import -->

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

<!-- generated:section6-summary -->

**Every cell:**

<!-- generated:section6 -->

**Cells where a PostgreSQL or Neo4j arm is EQUIVALENT or SIMILAR to Knotrel.** A dedicated
service that gives no benefit there is a finding too. Counted per dataset here, and listed in
full in Appendix A.

<!-- generated:level -->

**Scope.** Each cell holds for its dataset, stage, group and this host only (section 9).

## 7. Trade-off view across contracts (descriptive)

These are absolute medians only: no ratio, no class, no pairing, since the values come from
different windows (PLAN 12.4). Values from G1 are labelled with their session.

The frozen analyzer emits these rows for G3's stage L only. Stage L does not exist in G1, so the
G1 side of each row reads "not measured in G1". PLAN 12.4 also asks for query latency and
throughput side by side. Those are the absolute medians of G1's and G3's own cells in
[`CELLS.md`](CELLS.md), placed side by side here with no pairing. A table built from those cells
would be a generator addition, not an analyzer change.

<!-- generated:tradeoff -->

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

<!-- generated:seeds -->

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

<!-- generated:windows -->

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
