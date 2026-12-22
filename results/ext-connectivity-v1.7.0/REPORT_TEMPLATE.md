# External comparison report template: Knotrel 1.7.0, Neo4j, PostgreSQL

Template for `REPORT.md` of this campaign ([PLAN.md](PLAN.md), section 19). Every section is
required. A section with nothing to report says so and why. The report contains no
measurement until the frozen collection has produced it. This template contains none.

## 1. Summary

- What was compared: the systems, their versions, the groups, the datasets, the host.
- Completeness:
  - windows planned, run, STOPPED_NONCONFORMING and INVALID;
  - cells missing;
  - NOT_EQUIVALENT cells.
- For each group, one statement per topology from the closed set of the plan (section 12.3),
  with a link to its cells.
- The section-6 cells, in one line: where Neo4j or PostgreSQL is better.
- If block G1-R ran (r4): its statements per real-world graph, kept apart from the generated
  datasets.

## 2. Identities and deviations

- Frozen SHAs and artifact hashes, configuration hashes, seeds, dataset and trace hashes.
- Every deviation from the plan, with its amendment.
- For real-world graphs (r4): the source URL, the download's size and SHA-256, the citation, the
  conversion counts (self-loops, duplicates, arc direction dropped), the subgraph rule where one
  applies, and the published statistics beside those of the canonical dataset.

## 3. Correctness

- The oracle results per arm and cell: wrong answers, stale answers, the ambiguous share
  (concurrent stages), and final-state checks.
- Every NOT_EQUIVALENT observation and its cause.

## 4. Results by group

One subsection each for G1, K, G2 and G3, and G1-R if it ran (r4). For each dataset, stage, class and metric:

| Column | Content |
| --- | --- |
| Arm X, arm Y | absolute medians with their order-statistic interval, unit |
| Change | median paired change of X relative to Y with its interval (percent) |
| Rounds | n, and the interval's coverage |
| Class | as the analyzer emitted it (`FASTER`, `SLOWER`, `EQUIVALENT`, `INCONCLUSIVE`, `SMALLER`, `LARGER`, `SIMILAR`, `TAIL_LIMITED`, `EXCEEDS_BUDGET`, `NOT_EQUIVALENT`, `INVALID`) |

Every cell appears, including those where Knotrel loses. Failures, timeouts and `not_sent`
appear next to throughput. G3 tables always show freshness lag and the stale share next to
latency.

## 5. Import, cold start and resources

- Import and restart-to-ready per system and dataset: medians and ranges over 3
  repetitions, with no interval.
- CPU per successful operation and the stack's steady and peak memory per arm, with the
  heap/RSS distinction and the process boundaries.

## 6. Where Neo4j or PostgreSQL is better, and why

**Required.** List every cell where a PostgreSQL or Neo4j arm is `FASTER` or `SMALLER` than
the Knotrel arm of its group, without exception. For each cell, give:

| Item | Content |
| --- | --- |
| Cell | group, dataset, stage, class, metric |
| Size of the effect | the change and its interval |
| Mechanism | the explanation, from evidence: query plans and profiles, resource samples, flush behaviour, lock contention, cache residency, protocol overhead |
| Evidence | links to the plan, profile and samples |
| Scope | what the cell does and does not imply outside this host and dataset |

A cell whose mechanism the evidence cannot establish is listed as **unexplained**. It is
never omitted or explained away. Do not assume any advantage for Knotrel. Also list the
cells where an arm is `EQUIVALENT` or `SIMILAR` to Knotrel, since a dedicated service that
gives no benefit there is a finding too.

## 7. Trade-off view across contracts (descriptive)

The tables of plan section 12.4: PG-CTE beside PGK-F, and N4J-CY beside N4J-GDS. They show
absolute values only, labelled "different contracts: not a like-for-like comparison".

## 8. Operating ranges

For each approach, the ranges of topology, size, update share and offered load where the
measurements favour it. Write them as observations within the measured scope, never as
general rules.

## 9. Limitations

At least the items of plan section 18, plus anything found during collection. For G1-R (r4):
a result holds for that graph, not for its family; the road network is an induced subgraph with
an artificial boundary; the churn rule is our own choice (restore).

Required by addendum A6 (2026-12-22), in sections 2, 5 and 9:

- Knotrel's default `KNOTREL_MAX_IMPORT_BODY_BYTES` is 64 MiB. The PostgreSQL feeder sends its
  whole graph image in one import, so with the default it cannot bootstrap sparse-d4-1000000
  (142.5 MiB image) or hub-1000000 (264.1 MiB). The block I smoke run's PGK-F unit on
  sparse-d4-1000000 failed with HTTP 413 for this reason; the record of that failure is kept.
- PGK-F's block I units on those two datasets ran with the limit raised to 400 MiB (419430400),
  an approved deviation. Every other unit, arm, block and window kept the frozen configuration.
- A user whose graph image exceeds 64 MiB must raise the limit too (at most 512 MiB). Above
  512 MiB, the feeder cannot bootstrap the graph.

## 10. Reproducing these results

Follows [PLAN.md](PLAN.md) section 22. Every number in this report must be reproducible from what
this section publishes.

- **Identities:** the commit SHAs of this repository and of `knotrel`, with their dirty state;
  the toolchain; the SHA-256 of every measured binary (load tool and products); product versions,
  download URLs and SHA-256; configuration files, SQL, Cypher and plans, by commit permalink.
- **Inputs:** seeds, generator and importer versions, and the SHA-256 of every dataset, id map,
  trace and final-state sample. For real-world graphs: the source URLs, the downloads' SHA-256,
  the conversion script (`scripts/xcomp_r4_rebuild.sh`) and the checksum list
  ([`r4/SHA256SUMS`](r4/SHA256SUMS)).
- **Host:** the preflight reports of every window.
- **Steps from a clean checkout:** the build command, the input rebuild with its checksum check,
  `prepare`, and the exact `run_xcomp_window.py window` command of one window, with its
  specification and plan files.
- **Re-running the analysis from the archived raw data:**
  - the archive's name and location in `knotrel/knotrel-qualification-evidence`;
  - the manifest checks (`.PARTS.sha256` where split, `.tar.zst.sha256`, `.FILES.sha256`,
    `records.sha256`);
  - the analyzer command and the analyzer's SHA-256.
- **What is not reproduced exactly:** timing on another run or host. State the bounds that apply
  (independent runs, balanced order, rounds, order-statistic intervals, margins, the
  interference gate), and the observed spread over rounds.
- **Evidence:** where the raw evidence lies on the host and in the archive repository, with the
  checksums.

## 11. Follow-up

- Product issues opened for confirmed bottlenecks, by link.
- Proposed refresh conditions: a relevant minor release, or the quarterly review.
