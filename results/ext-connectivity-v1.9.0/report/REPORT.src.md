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

<!-- generated:windows -->

**Runs not used.** Nine runs were disturbed: eight by macOS services that used the CPU, and one because
the Mac was not on mains power for a moment. Eight were repeated successfully in the same window. The
ninth, PostgreSQL in round 5 on `fragmented-100000`, could not be repeated within the time limit of
the window. The other three units listed are PostgreSQL loads, explained in section 5.

<!-- generated:exclusions -->

**What the missing run costs.** With 5 rounds of 6, the rules of the plan give no class to the
comparisons with PostgreSQL on `fragmented-100000`. The next table only describes them. "Whole
interval" means that all five runs are beyond the margin on the same side.

<!-- generated:missing-round -->

The two that favour PostgreSQL:

<!-- generated:missing-round-better -->

## 3. Against PostgreSQL and Neo4j

**How the unfavourable comparisons of 1.7.0 look now.** This compares classes, not values: the two
campaigns ran on different days, and the state of the Mac differed.

<!-- generated:against-170 -->

**Where another system is better than 1.9.0.** This is the complete list of classed comparisons.

<!-- generated:better -->

- **PostgreSQL's search function (PG-BFS) with 16 clients** has a lower median for some queries on
  the two sparse graphs.
- **PostgreSQL uses less CPU** for single updates on the smallest graph, and for batches of 16 on
  the graph of 1,000,000 nodes. It also reads a just restored link sooner on the smallest graph.
- **Neo4j's 95th percentile for batches of 16** is 12 % lower on the graph of 1,000,000 nodes.

The campaign did not look for the cause of any of them.

**By topic.** K counts the comparisons in which Knotrel is better, O those in which the other system
is, `=` the level ones, `?` the inconclusive ones and n those without a class. The factor is the
median over the classed comparisons, with its range. It describes them and is not an overall effect.

<!-- generated:summary -->

PostgreSQL's memory has no class, because the method failed its validation in 1.7.0. This report
makes no statement about it.

**High mixed load.** The rate is fixed, and the same for every system. Each column is a separate
median over the rounds, and "not sent" counts only the rounds that have such requests, so the two
shares need not add up to 100 %. In the rows with CLIENT_LIMITED rounds the load tool sent late, so
they are not evidence for a comparison.

<!-- generated:mh-context -->

**Statements of the analyzer.** It gives one statement per kind of graph and pair. A comparison
without a class is enough for "insufficient evidence", even when all the others point one way. None
of the statements prefers a system.

<!-- generated:statements -->

## 4. Against Knotrel 1.8.0

Both versions ran 8 times on each graph, in alternating order.

<!-- generated:versions -->

**What improved.** 1.9.0 answers queries while an update is being synced to disk. Under mixed load the
95th percentile of the queries was 2.6 to 3.1 ms in 1.8.0, and is 0.08 to 0.15 ms in 1.9.0. Memory is
lower in most stages, by up to a quarter. Queries without updates, and the median time of an update,
are level.

Positive changes mean that 1.8.0 is higher. For every measure in this table, lower is better.

<!-- generated:versions-values -->

**What is slightly worse.** In these comparisons all eight pairs favour 1.8.0. Every median is within
the 10 % margin (25 % for the 99th percentile), so none is a regression under the plan. The largest is the CPU per
request under high mixed load on the graph of 1,000,000 nodes, 8 % lower in 1.8.0.

<!-- generated:versions-lower -->

## 5. Loading and restart

Median and range of 3 repetitions, which are too few for an interval. Knotrel is durable and loads
with one `POST /v1/import`. PostgreSQL loads with `COPY`, then builds its indexes. Neo4j's time
includes its offline import and the start of its server.

<!-- generated:import -->

- **PostgreSQL on `snap-webgoogle`.** The load succeeded in all 3 repetitions. The first query, with the
  recursive SQL query, got no answer within the limit of 2 s, so the restart was not measured.
- **First answer.** Knotrel's first answer takes between 0.2 and 2 ms. On `fragmented-100000`
  PostgreSQL's is faster.
- **Restart.** Knotrel's time grows with the size of the graph, PostgreSQL's does not.

## 6. Correctness

<!-- generated:correctness -->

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
