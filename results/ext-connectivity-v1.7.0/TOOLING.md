# Tools of the external connectivity comparison (#15)

This page describes the tools that generate, run, check and analyze the comparison of Knotrel
1.7.0 with Neo4j and PostgreSQL ([PLAN.md](PLAN.md)). It also defines the formats of the evidence
they write. The tools contain no measured result. They have only been run in small functional
tests.

| Tool | What it does | Plan sections |
| --- | --- | --- |
| `xcomp gen` (`crates/xcomp`) | deterministic datasets and their statistics | 6 |
| `xcomp trace` | traces: query pools by class, update cycles, the bridge sequence, open-loop mixes, the G3 backlog | 7 |
| `xcomp load` | runs the stages of one observation against one arm, with adapters for Knotrel HTTP, PostgreSQL and Neo4j Bolt | 4, 5, 8 |
| `xcomp oracle` | checks answers, update counts and final states against an independent oracle | 10 |
| `xcomp import` | the initial batch load of a Knotrel durable or standalone graph (`/v1/batch`, 1 024 operations per request) | 5.2 |
| `scripts/run_xcomp_window.py` | prepares pristine data, starts and stops each stack, runs windows under the host rules, samples resources | 8.1, 9.2, 11.2, 15 |
| `scripts/analyze_xcomp.py` | estimates, intervals, classes and tables of the report | 12 |
| `scripts/xcomp_oracle_crosscheck.py` | a second, plain Python oracle that checks the Rust oracle on the 10k datasets | 10.1 |

## Independence of the oracle

`crates/xcomp` does not depend on `knotrel-core` or on any product's code. The oracle is a plain
adjacency-list graph with breadth-first search and union–find. Concurrent stages need an answer
for every query in two graph states. For that the oracle uses the classic offline algorithm for
dynamic connectivity: a segment tree over time, with a union–find that can be rolled back. This
algorithm differs from Knotrel's. A separate Python implementation cross-checks the datasets,
the labelled traces and the stage checks on every 10k dataset.

## How each observation keeps a known state

Every stage of an observation starts from the pristine dataset. After a stage that changes the
graph, `xcomp load` rewinds it outside the timed interval: it applies the inverse of the net change
the system acknowledged. Edges whose last update timed out are set to their initial state with
operations that succeed whatever the current state. This has three consequences:

- query pools labelled on the pristine state stay correct in every stage;
- every arm starts every stage from the same state;
- the final-state check after the last stage also checks every rewind.

The last stage is not rewound. Its final state is exported and compared with the oracle.

In open-loop stages the query pairs come from the pristine pools, so a query's class is its class
at the start of the stage. Updates change at most a few percent of the edges during one stage. The
correctness of every answer is still checked against the states the query could have observed
(below), whatever its class.

## Datasets: `xcomp gen`

```
xcomp gen --topology sparse-d4 --n 100000 --seed 1518 --out DIR
```

This writes `DIR/<topology>-<n>/`:

- `nodes.csv`: one node ID per line, sorted;
- `edges.csv`: `source,target` with `source < target`, sorted;
- `dataset.json`: the seed, the generator version (`xcomp-gen/1`), the SHA-256 of both files, and
  the statistics of section 6: components and their size histogram, degree percentiles and log2
  buckets, bridges, and a lower bound of the diameter.

The random number generator is implemented in the crate (`xoshiro256**`), so a frozen hash never
depends on a dependency's version.

## Real-world graphs: `xcomp real-import` (r4)

```
xcomp real-import --download FILE.gz --url URL --id ID --seed 1518 --published-nodes N \
  --published-edges M --published-kind undirected|arcs [--induced-nodes T] --out DIR
```

Protocol revision r4 (`REVISION-r4.md`, approved on 2026-12-19) adds three SNAP graphs. The
importer hashes the download, decompresses it with the system `gzip` (nothing in the download is
executed), and applies the steps of `REVISION-r4.md` section 3: a strict parse (a line that is not
a comment or exactly two non-negative integers fails the import), undirected pairs, self-loops and
duplicates dropped and counted, the induced BFS-prefix subgraph of rule 1.1 when
`--induced-nodes` is given, and the relabelling through the same seeded identifier draw as
`xcomp gen` (importer version `xcomp-real-import/1`). It writes `DIR/<id>/`:

- `nodes.csv` and `edges.csv`, canonical as for generated datasets;
- `idmap.csv`: `source_id,external_id`, sorted by source id (kept private with the downloads,
  R4-2);
- `dataset.json`: topology `real`, the download's URL, size and SHA-256, the decompressed size
  and SHA-256, the comment lines, the parse counts, whether the published counts are reproduced,
  the subgraph rule, the seed, the hashes of the three files and the statistics.

A dataset of topology `real` is never regenerated: `xcomp trace` and the oracle read it from its
files and check both hashes. Node index `i` is line `i` of `nodes.csv`, and edges enter in file
order, so a trace is a function of the files' bytes and the trace parameters. The oracle
subcommands take `--dataset DIR/<id>` for such a trace.

**Restore rule (churn of real graphs, our own choice).** An update cuts a uniform present edge or
restores a uniform outstanding cut, with probability 1/2 each; with no cut outstanding it cuts,
and with 4 096 outstanding it restores. Every state is a subgraph of the real graph. A real graph
with no negative pair on its pristine state (`snap-amazon`) follows the ring rule of section 7.1:
in open stages Q− is drawn from the current state's components (recomputed only after a cut that
may split a component or a link that joins two), and otherwise its weight goes to Q+l, counted in
the stage header. Traces of generated datasets are unchanged byte for byte.

**Independent check.** `scripts/xcomp_oracle_crosscheck.py import --dataset DIR/<id> --download
FILE.gz` recomputes everything from the download with Python's own gzip: the counts, the
published-count verdicts, the subgraph rule, the id map as a bijection, the three files through
their SHA-256, and every statistic. `... restore --dataset DIR/<id> --trace FILE` streams a trace
and checks the restore rule on every stage.

## Traces: `xcomp trace`

```
xcomp trace --dataset DIR/<id> --out FILE [--trace-seed S] [--open-ops N] ...
```

The trace generator rebuilds the dataset from its seed and checks both hashes. Then it writes one
JSON-lines file (`xcomp-trace/1`). The first line is the header: the dataset, the parameters, the
long-distance threshold max(q75, 5), two marker node IDs for G3, and the pool sizes. Each stage
follows as a header line and then its operation lines.

| Stage | Kind | Content |
| --- | --- | --- |
| `warmup`, `R1`, `R16` | `pool` | read-only queries of the W0 mix (40 % Q+s, 20 % Q+l, 30 % Q−) with their expected answers; clients wrap around |
| `U-B1`, `U-B16`, `U-B256` | `cycle` | K batches under the churn rule, then their inverses in reverse order; valid when repeated, and a full cycle returns to the pristine state |
| `U-bridge` | `sequence` | 20 times: cut a bridge, query its endpoints (expected false), relink, query (expected true). A ring has no bridge, so it gets setup cuts first. |
| `M1`, `M2`, `M3`, `MH` | `open` | W1 (5 % updates), W2 (50 %), W3 (90 %), W1; offsets in units of 1/rate; updates carry a writer lane |
| `L-backlog`, `L-queries` | `sequence`, `open` | 100 000 changes in batches of 256, and queries at R_low (stage L, G3) |

Query classes: `Q+s`, `Q+l`, and the negative sub-classes `Q-l>s` (the first endpoint is in the
largest component), `Q-s>l` (the second endpoint is) and `Q-ss` (neither is, for example in
`fragmented`), plus `Q-br` (across a bridge just cut). A class that cannot exist moves its weight
as section 7.1 states: for example, in `ring` without cuts, Q− goes to Q+l. The stage header
counts these moves (`"Q-->Q+l"`).

## Running an observation: `xcomp load`

```
xcomp load --arm PG-CTE --trace FILE --plan plan.json --config results/ext-connectivity-v1.7.0/config \
  --out DIR [--knotrel HOST:PORT] [--pg DSN] [--neo4j HOST:PORT] [--final-sample FILE] \
  [--dispatch-spin-us N] [--skip-final]
```

`--skip-final` (calibration only) rewinds the last stage too, leaves the G3 marker edge absent and
skips the final export, so that the next run against the same running stack starts from the
pristine state. GDS graph names are unique per run, and the last generation is dropped at the end.

- Every query and update text is read from `config/`: the reviewed texts, unchanged. G3 updates
  on the feeder's schema are in `config/postgresql/updates-g3.sql`.
- Knotrel goes over HTTP/1.1 with keep-alive. PostgreSQL uses `tokio-postgres` with prepared
  statements and `statement_timeout = '2s'` on every load-tool session.
- Neo4j uses a small Bolt 5 client in the crate: each request is one pipelined `RUN` + `PULL`
  exchange, with `tx_timeout` of 2 s. No official Rust driver exists. The round-trip comparison
  with the official Java driver (decision D7, `xcomp rtt` against `scripts/xcomp_d7/D7Rtt.java`)
  ran in S0: ratio 0.60, so this client stays ([S0 report](s0/REPORT.md), finding 4). The PostgreSQL batch
  delete reads parameters `$3` and `$4` of the reviewed transaction; it is prepared with all four
  parameters declared, so its text stays the reviewed one.
- A batch is one PostgreSQL transaction, one Cypher `UNWIND` statement, or one Knotrel
  `/v1/batch` call. A single update is one statement or one `/v1/operations` call.
- Every update checks its affected-row count or update counter. A wrong count is a `mismatch`,
  which makes the observation NOT_EQUIVALENT.
- **Closed loop:** C connections take the next operation from a shared cursor.
- **Open loop:** a dedicated thread sends each operation at its intended time to 60 query
  connections or to one of 4 writer lanes. Latency runs from the intended time. An operation
  that finds 256 requests outstanding is `not_sent`; the later updates of an edge with an unsent
  update are `skipped`, as the writer lanes skip them after a failed one. The deadline is 2 s after
  the intended time.
- **Deadline (r5, PR #143).** This applies in every stage. A request still in flight at its
  deadline is a `timeout`, and the tool cancels it:
  - PostgreSQL: a cancel request;
  - Neo4j: Bolt `RESET`;
  - Knotrel: a connection close.

  The tool then waits up to 2 s for the request to end, keeping the connection if it does. The
  record's `done` is the deadline. Flags 8 (`cancelled`) and 16 (`connection closed`) are set, and
  the summary's `deadline_cancel` counts `{cancelled, reused, closed}`.
  Before each send the thread yields until the send time for the last `--dispatch-spin-us` of
  the interval and sleeps before that. The default, 1 000 000 µs, yields for the whole interval
  (approved after S0, [S0 report](s0/REPORT.md), finding 2); the same value applies to every arm.
- **Retries:** an update that gets a retryable transient error is retried once. Queries never
  are.
- **G3:**
  - A marker edge is toggled in the store every 200 ms. A probe on the query path polls it every
    2 ms. Lags are written to `<stage>.freshness.json`.
  - N4J-GDS runs its refresher back to back: project, mutate, switch the current graph name,
    drop the retired graph when no query on it is in flight.
  - Before each stage, the tool waits until the derived side has caught up.

### Plan file

```json
{"stages": [
  {"name": "warmup", "trace_stage": "warmup", "mode": "closed", "clients": 16, "duration_s": 15},
  {"name": "R1",     "trace_stage": "R1", "mode": "closed", "clients": 1, "duration_s": 15},
  {"name": "R1-P2",  "trace_stage": "R1", "mode": "closed", "clients": 1, "duration_s": 15, "query": "p2"},
  {"name": "U-B16",  "trace_stage": "U-B16", "mode": "cycle", "duration_s": 10},
  {"name": "U-bridge", "trace_stage": "U-bridge", "mode": "sequence"},
  {"name": "M1", "trace_stage": "M1", "mode": "open", "rate": 800, "duration_s": 20, "markers": true},
  {"name": "L", "trace_stage": "L-queries", "mode": "backlog", "rate": 800, "duration_s": 60}
]}
```

### Output of one observation

| File | Content |
| --- | --- |
| `<stage>.rec` | one 32-byte record per request: operation index, outcome, flags, client, intended, sent and done times in ns since the observation's epoch (`crates/xcomp/src/record.rs`) |
| `<stage>.summary.json` | stage summary, below |
| `<stage>.freshness.json` | G3: marker commits, probes, lags in ms, censored commits |
| `final-edges.csv` | PostgreSQL and Neo4j: the exported edge set after the last stage (`final-edges.csv.zst` after the checks, retention `all`) |
| `final-sample-answers.jsonl`, `final-stats.json` | Knotrel and GDS query paths: answers on 10 000 deterministic pairs, and Knotrel's stats |
| `gds-refresh.json` | N4J-GDS: start and end of each generation |
| `run.json` | arm, trace, plan, `result.epoch_unix_ns`, product information, failure if any |

Outcomes: `ok`, `error` (nothing applied), `timeout` (unknown outcome), `not_sent`, `skipped` (a
later update on an edge whose earlier update failed), `mismatch`.

Stage summary (`<stage>.summary.json`):

```json
{"stage": "M1", "kind": "open",
 "window": {"start_ns": 1, "end_ns": 2, "seconds": 20.0, "ended_early": false},
 "requests": 0, "ok_requests": 0, "ok_update_ops": 0,
 "throughput_ok_per_s": 0.0, "update_ops_per_s": 0.0, "offered": 0, "offered_per_s": 0.0,
 "retried": 0,
 "outcomes": {"Q+s": {"ok": 0, "timeout": 0}, "update": {"ok": 0}},
 "classes": {"Q+s": {"latency_us": {"count": 0, "p50": 0, "p95": 0, "p99": 0, "p99_descriptive": 0,
                                    "max": 0, "mean": 0.0},
                     "per_second": [[0, [[value_us, count]]]]}},
 "lateness_us": {"count": 0, "p50": 0, "p99": 0},
 "freshness": {"commits": 0, "censored": 0, "max_lag_ms": 0.0},
 "rewind": {"operations": 0, "tolerant": 0, "seconds": 0.0},
 "plan": {"mode": "open", "rate": 800, "duration_s": 20}}
```

- Classes are the query classes, plus `update` (single updates) and `batch` (batches).
- Latencies are in µs, from HDR histograms (1 µs to 60 s, 3 significant digits).
- `p99` is the string `TAIL_LIMITED` below 1 000 successful requests. `p99_descriptive` always
  holds the value.
- `per_second` holds sparse histograms (`[value, count]` pairs), so seconds and rounds merge
  exactly.

## Checks: `xcomp oracle`

```
xcomp oracle check --trace FILE --stage NAME --records FILE [--lag-ms X] --out FILE
xcomp oracle final --trace FILE --stage NAME --records FILE (--edges CSV | --sample JSONL [--edge-count N]) --out FILE
xcomp oracle sample --trace FILE --out FILE
xcomp oracle stats --trace FILE --edges CSV --out FILE
```

- **`pool` and `sequence` stages:** each answer is compared with the trace's expected answer. In
  a sequence, answers that follow a failed update are `unchecked`.
- **`open` stages:** for every query, the oracle computes the answer in two states:
  - S_low, made of the updates acknowledged before the query was sent;
  - S_high, made of the updates sent before its response arrived.

  If they differ, the query is `ambiguous`. If they agree, an equal answer is `correct`. A
  differing answer is checked against the admissible intermediate states (r5, PLAN 10.3, PR #142):
  the states a linearization of the recorded intervals gives. If one gives the answer, it is
  `intermediate`; otherwise it is `stale` (G3, below) or `wrong`. When the search limits are
  reached, the answer stays `wrong` and is also counted in `wrong_unsearched`. A timed-out update
  is in S_high from its send time on, and never in S_low; the search treats it as taking effect
  at any time after its send, or never.
- **G3** (with `--lag-ms`): an answer that differs from the current state but equals some
  acknowledged state within that bound before the send is `stale` (section 10.4). The runner
  checks each G3 stage with 1 s (main), 250 ms and the stage's largest marker lag (PLAN 10.4, r3).
- **Stage L** (`--history L-backlog.rec --history-stage L-backlog`): the backlog's updates come
  before the queries in both orders.
- **Final state:** the expected edge set after the last stage, with the edges of timed-out updates
  as wildcards, compared with the export; for Knotrel, with the sampled answers and the edge count.

Check output (`checks/<stage>.json`):

```json
{"stage": "M1", "kind": "open",
 "classes": {"Q+s": {"answered": 0, "correct": 0, "wrong": 0, "ambiguous": 0, "stale": 0, "unchecked": 0}},
 "updates": {"outcomes": {"ok": 0}, "retried": 0}, "query_outcomes": {"ok": 0},
 "invalid_history": null, "bad_records": 0, "not_equivalent": false,
 "read_your_writes": {"after_cut_us": [], "after_link_us": []}}
```

`read_your_writes` appears only for `U-bridge`. Final check (`checks/final.json`):
`expected_edges`, `exported_edges`, `wildcard_edges`, `missing`, `unexpected`, `sample_checked`,
`sample_ambiguous`, `sample_wrong`, `bad_lines`, `not_equivalent`, `marker_lines_ignored`.

- The store's export is checked in `checks/final.json`. The query path's sample (Knotrel, GDS) is
  checked in `checks/final-sample.json` when both exist (G3).
- In G3, `--ignore-markers` leaves out the marker edge. The edge count of the query path may then
  exceed the expected one by that edge.

## Windows: `scripts/run_xcomp_window.py`

Its documentation is in the script. Paths on its command line must lie inside the repository,
its parent or the sibling `evidence/` checkout (`scripts/cli_paths.py`); names in a window
specification must be plain identifiers. In short:

- `prepare` builds the pristine data directory of each arm and dataset, with the import of
  section 5.
- `window` runs one window. Before it starts, the runner:
  - takes the host lock `evidence/.qualification-host.lock/`;
  - runs the shared preflight with the campaign's thresholds and extended process pattern;
  - takes the host snapshots;
  - starts the memory sampler and the interference monitor.

  Then it runs the observations in the frozen order. For each observation it:
  - restores the pristine copy and starts the stack;
  - samples every process of the stack and the load tool every 200 ms;
  - runs `xcomp load`, stops the stack and runs every oracle check.

  An observation that the interference monitor flags is repeated once at the end of the window. From S3 (addendum A2, [`ADDENDUM-A2.md`](ADDENDUM-A2.md)) the repeat runs only if
  the time left before the 75-minute maximum covers it and every ordinary observation still
  planned: their planned stage time plus 120 s each, 90 s of closing and a 120 s margin.
  Otherwise it is recorded in `skipped_repeats` with its reason, and the round stays missing.
- `observe` runs one non-formal observation, with any plan. It serves the functional tests and
  the tuning phase's rate calibration.
- `schedule` prints the balanced order of a block.
- Block I (import and cold start) runs through `window` with `"block": "I"`. One window is one
  repetition over the 8 G1 datasets, with 7 systems per dataset: PostgreSQL logged (`PG-L`) and
  unlogged (`PG-U`) load, the Neo4j admin import with the constraint (`N4J`), Knotrel durable
  (`K-D`) and standalone (`K-M`) batch load, the feeder's snapshot import (`PGK-F`) and the GDS
  projection (`N4J-GDS`). For each dataset, the order of the systems rotates by repetition and
  by dataset (`import_schedule`). Each unit writes `import.json` with these fields:
  - `load_s`, `index_s`, `ready_s`;
  - `first_query_s`, the first request of a one-client `xcomp load` on R1, which must be a
    correct answer;
  - `restart_to_ready_s`;
  - `edges_after_restart` and `data_kept`.

  The procedure of each system, and what each timing includes, is in the runner's docstring.
  The Neo4j index time goes through `cypher-shell`, so the unit also records the client's own
  start (`client_baseline_s`) next to it. The gate assesses each unit, and an INVALID unit runs
  once more. The analyzer reports medians and ranges over the 3 repetitions.

### Window directory

`window.json` holds the specification plus:
- `order`: a list of `{arm, round, position}`, rounds from 0;
- `status`: COMPLETE, INCOMPLETE, STOPPED_NONCONFORMING, NOT_STARTED or INTERRUPTED (stop a window with SIGINT, so the lock is released);
- `conformity`: CONFORMING, NONCONFORMING, OVER_MAXIMUM or UNKNOWN (`window_conformity.py`);
- `observations`: a list of `{dir, status, not_equivalent}`;
- `reference_arm`, and the hashes of the runner and the load tool.

```
windows/<window>/
  window.json            specification, order, start and end, conformity, status, units
  preflight/, memory.jsonl, host-before.txt, host-after.txt, swap-activity.json, gate/
  obs/<nn>-<arm>-r<round>[-a<attempt>]/
    observation.json     status (OK, INVALID, FAILED), reasons, not_equivalent, times
    load/                output of xcomp load (raw .rec kept per the retention rule)
    checks/<stage>.json, checks/final.json
    resources.json       per stage: CPU, memory, disk, file cache, CLIENT_LIMITED
    samples.jsonl        raw resource samples
    logs/                product logs
```

`resources.json`:

```json
{"stages": {"R16": {"seconds": 15.0,
   "stack_cpu_s": 0.0, "stack_cores_mean": 0.0, "load_cpu_s": 0.0, "load_cores_mean": 0.0,
   "stack_footprint_steady_bytes": 0, "stack_rss_steady_bytes": 0, "stack_total_steady_bytes": 0,
   "stack_disk_written_bytes": 0, "file_cache_delta_bytes": 0,
   "client_limited": false, "client_limited_reasons": []}},
 "observation": {"stack_total_peak_bytes": 0, "stack_rss_peak_bytes": 0, "load_rss_peak_bytes": 0,
                 "exceeds_budget": false, "jvm_heap_used_peak_bytes": null},
 "memory_method": "..."}
```

- `stack_total_*` uses the method of section 9.2. For PostgreSQL, it counts the shared memory
  segment once plus each process's private footprint. For other stacks, it sums `phys_footprint`.
  S1 validates the method (check S1-3, `s1/PLAN.md`).
- A stage is CLIENT_LIMITED if the load tool used more than 1.5 cores on average, or if its send
  lateness p99 exceeded 1 ms in an open-loop stage.
- The observation EXCEEDS_BUDGET if the stack's peak total memory is above 6 GB.

## Tuning phase: `scripts/xcomp_calibrate.py`, `scripts/xcomp_s0_summary.py`

Non-formal (PLAN 13 steps 2–4). `xcomp_calibrate.py` runs, against one stack started by the runner:
`ramp` (the open-loop rate ramps of one arm and dataset, rule in the script), `dispatch` (send
lateness against `--dispatch-spin-us`), `rtt` (decision D7) and `pg-memory` (PostgreSQL memory
maps under load). S1 added:

- `lateness`: send lateness by phase. `--phases` takes `default`, `load-qos` (`taskpolicy`),
  `thread-qos` (`xcomp load --dispatch-qos user-initiated`) and `reniced`.
- `pg-memory-validate`: the S1-3 per-process method, which failed.
- `host-memory-validate`: the host-anonymous method, judged by `judge_host_memory`.
- `flush-check`: PLAN 5.6. It prints the `sudo fs_usage` command for the maintainer and never runs
  `sudo` itself.

The 90-minute S1 window that uses them is planned in [`s1/WINDOW-90.md`](s1/WINDOW-90.md). `xcomp_s0_summary.py` turns the ramps into the candidate rates of PLAN 8.1. The
first tranche is reported in [`s0/REPORT.md`](s0/REPORT.md).

## Formal plans and specifications: `scripts/xcomp_freeze_specs.py`

`xcomp_freeze_specs.py --out DIR` writes the stage plans and window specifications of the formal
matrix, their run order (`ORDER.json`, through `schedule`), the rates of every cell (`RATES.json`)
and `SPECS.sha256`. It recomputes the rates from the S0 and R4-S3 saturations with PLAN 8.1 and
the r3 rule, and stops if a published rate differs. The output is deterministic. The first run is
recorded in [`freeze-prep/FREEZE-PREP.md`](freeze-prep/FREEZE-PREP.md). Revision r6 adds block K as
one window per dataset and block I's three windows (one repetition each, `import_schedule`).

## Freeze record: `scripts/xcomp_freeze_record.py`

`xcomp_freeze_record.py` builds `FREEZE.json` (PLAN 17 step 8). Without the maintainer's
verbatim approval (`--approval`) the record is a `DRAFT`. It records:
- the hashes of the protocol documents;
- the commit and dirty state of this repository and of `knotrel`;
- every script the runner, the analyzer and the settle wait load (their import closure);
- every configuration file;
- the load tool, with the commit it was built from;
- the products: executables, tree hashes and downloaded archives;
- tree hashes of every dataset, trace and pristine copy, checked against the S0 `INPUTS.sha256`;
- every frozen specification, the run order and each window's seed;
- the runner's thresholds and the analyzer's schema;
- block I as `smoke pending`;
- the session plan and the host's identity.

The per-file input list stays on the host, and the record holds its hash.

`xcomp_freeze_record.py verify` runs before a formal session. It refuses a record that is not
`FROZEN`, and lists every script, configuration file, load tool, specification or input that
differs from the record. With `--addenda FREEZE-ADDENDA.json` (addendum A2), a file replaced by
approved addenda is accepted only at the end of its chain of replacements. `FREEZE.json` is never
rewritten.

## Analysis: `scripts/analyze_xcomp.py`

It reads the windows and computes the estimands of section 12:

- per arm, the median over rounds and the order-statistic interval;
- per pair of arms, the median of the per-round log ratio against the group's reference arm,
  with the interval `[d(1), d(n)]`;
- the classes against the margins (10 % for time, throughput and resources, 25 % for p99), with
  TAIL_LIMITED, EXCEEDS_BUDGET, NOT_EQUIVALENT, INVALID and missing kept apart;
- the closed set of statements per topology and group;
- the descriptive import and cold-start block, and the trade-off tables across groups.

The r5 rules and the r4 block G1-R, from schema `xcomp-analysis-2`:

- **R5-3.** At 100k, the per-class p95 and p99 of the M stages are `TAIL_DESCRIPTIVE`. Each is
  published with its median, its range and its successful requests per round and in total. It
  gets no interval, paired change or class, and counts as no evidence in a statement. Below the
  r3 minimums the cell is `TAIL_LIMITED` and keeps the flag.
- **R5-4.** A negative query class (`Q-...`) of `snap-amazon` with fewer than 200 successful
  requests in a round of either arm is `INSUFFICIENT_SAMPLE`. Its values are published, it gets
  no class, and it takes no part in any statement. The cells are listed in
  `insufficient_sample` and in their own report table. A wrong answer still makes the
  observation not equivalent.
- **G1-R.** A G1 window on a real-world graph is analysed and given statements as block G1-R,
  never pooled with the generated datasets.
- **Addendum A1** ([`ADDENDUM-A1.md`](ADDENDUM-A1.md), 2026-12-21). The runner records a stage
  shorter than one 0.2 s sampling interval as `insufficient_samples`. Its resource metrics are
  not available (`null` with a reason, never 0), and its `client_limited` is `null`. Any other
  `insufficient_samples` record is still malformed input.
- **Addendum A3** ([`ADDENDUM-A3.md`](ADDENDUM-A3.md), 2026-12-21) extends A1 to every stage with
  fewer than two samples, whatever its length. A record claiming two samples or more is still
  malformed input.
- **Addendum A4** ([`ADDENDUM-A4.md`](ADDENDUM-A4.md), 2026-12-22): K, G2 and G3 windows have four
  ABBA quartets (16 observations, 8 paired rounds); the new specifications are in `addendum-a4/`
  and are copied into the session directory's `specs/`, with `ORDER-A4.json`. Before the settle
  wait, every launch script runs `run_xcomp_window.py preflight --spec ...` over its windows, and
  the runner refuses a formal window whose schedule cannot give the paired rounds required. S4's
  K and G2 windows of two quartets are analyzed descriptively as SUPERSEDED.
- **Addendum A5** ([`ADDENDUM-A5.md`](ADDENDUM-A5.md), 2026-12-22): `verify --inputs` refuses a
  pristine copy recorded as an empty tree, and accepts a copy whose tree hash an addendum sets.
  `addendum-a5/build_pristine.py` builds block I's missing feeder and GDS copies of five datasets
  in a new directory, under the host lock, and records their hashes. Entry A5.1 records the ten built copies' hashes and
  a 30 GB start threshold for block I windows only (35 GB stays for every other block).
- **Addendum A6** ([`ADDENDUM-A6.md`](ADDENDUM-A6.md), approved 2026-12-22, after block I's smoke
  run): PGK-F's block I units on sparse-d4-1000000 and hub-1000000 only add
  `config/knotrel/pgk-f-import.env` (400 MiB import limit; Knotrel's default 64 MiB refused the
  feeder's 142 MiB graph image); block I enters the A2 repeat check at `BLOCK_I_UNIT_S` = 60 s per
  unit; verify checks files an addendum adds (`new_files`).

## Verification without measurement

- `cargo test -p xcomp`: unit tests of the generator, traces, oracle (against breadth-first search
  on random histories, including history stages and stale answers), records, summaries, Bolt
  encoding and the HTTP client.
- `python3 -m unittest discover -s scripts/tests -p 'test_xcomp*.py'`: runner schedules, the host
  lock, resource accounting, the analyzer's rules, and the plain-Python oracle.
- `scripts/xcomp_oracle_crosscheck.py trace` on every 10k dataset, and `obs` on functional
  observations: the plain-Python oracle must agree with every count of the Rust oracle.
- **Functional runs** (`run_xcomp_window.py prepare` and `observe`) against the installed products
  on a 2 000-node `sparse-d4` dataset, every stage for one to three seconds. These runs check
  answers, update counts, rewinds and final states. They are not measurements, and their timings
  are not results.

## Deviations from the plan

The maintainer approved the six deviations conditionally on 2026-12-19 (PLAN section 0, A8): the
fifth needs the independent SQL review, and the sixth its validation in S1, before the freeze.

1. **Crate.** The tools are a new workspace crate, `crates/xcomp`, with one binary and
   subcommands. The plan names `crates/knotrel-benchmarks` with `xcomp-*` binaries. The new crate
   does not depend on `knotrel-core`, so the oracle shares no code with any system. *Approved.*
2. **Neo4j client.** The plan names a pinned community Bolt driver. The load tool uses its own
   small Bolt 5.0–5.8 client instead, because it needs `tx_timeout` per statement and nothing
   else. Decision D7: S0 measured a median round trip of 68 µs against 113 µs for Neo4j's Java
   driver (ratio 0.60, gate 1.20), so it stays. *Approved.*
3. **Pristine state between stages.** Stages that change the graph are rewound outside the timed
   interval, so every stage starts from the pristine state and its query pools stay correct. S0
   found and fixed a rewind defect after unsent updates. *Approved.*
4. **Ring batches** keep at most max(8, B) edges cut at once, because a batch cannot cut and
   relink the same edge. *Approved.*
5. **G3 updates.** The G3 update statements on the feeder's schema are a new file,
   `config/postgresql/updates-g3.sql`. *Conditionally approved:* the independent review
   ([`REVIEW-updates-g3.md`](REVIEW-updates-g3.md)) accepted it with changes, which are made; its
   oracle check of the batch path runs in S1 (check S1-7).
6. **Stage L** writes its backlog while the derived side runs, so the derived side falls behind;
   it does not pause it. The drain is measured with a marker written after the backlog.
   *Conditionally approved:* S0 did not run stage L; S1 validates it (check S1-5), including
   batches seen partly applied by PGK-F (PLAN 10.4).

## Approved rules after S0 (r3)

The open items of S0 were decided by the maintainer on 2026-12-19 (PLAN section 0, A1–A10). How
the tools apply them:

- **G3 stale bound (A1).** `run_xcomp_window.py` checks every G3 stage three times: with 1 s
  (`<stage>.json`, which decides NOT_EQUIVALENT), 250 ms (`<stage>.stale-250ms.json`) and the
  literal rule, the stage's largest marker lag (`<stage>.stale-literal.json`). `observation.json`
  keeps `g3_freshness` with the wrong and stale counts of each rule and the largest lag. The
  analyzer publishes the three rules per G3 arm, dataset and stage, with the declaration that the
  bound was chosen after S0 and before formal measurement. A window spec can no longer set the
  bound.
- **Dispatcher (A2).** `xcomp load` defaults to `--dispatch-spin-us 1000000` (full yield) for every
  arm; the runner passes no per-arm value.
- **CLIENT_LIMITED (A3).** As before in the analyzer: latencies take no part in ratios or classes,
  throughput is labelled a lower bound, and the cell counts as no evidence in statements.
- **PostgreSQL memory (A4).** The sampler reads, for each PostgreSQL process, the resident pages
  of the main shared segment (`proc_pidinfo(PROC_PIDREGIONINFO)` at the address found once in the
  postmaster). `stack_total` counts the segment once; `stack_total_upper_*` keeps the former total.
  Until `PG_MEMORY_METHOD_VALIDATED` is set after the S1 validation, `resources.json` records
  `pg_memory_method_validated: false`, `budget_status` is `UNRESOLVED` for a PostgreSQL stack above
  6 GB by its upper bound, and the analyzer gives PostgreSQL memory totals the class
  `MEMORY_UNVALIDATED` (no change, no class, no evidence).
- **Rates and sample sizes (A5).** The analyzer publishes `success_pct`, `throughput_correct_per_s`
  and `failures_pct.timeout` for every stage. A p95 with fewer than 200 successful requests per
  stage-class and round is TAIL_LIMITED. The rule for an arm with no holding rate is applied when
  the rates are frozen.
- **Logging (A6).** `config/knotrel/common.env` sets `RUST_LOG=warn` for every Knotrel arm. The
  runner's `knotrel_log` (window spec) and `--knotrel-log` (`observe`) override it for the S1 A/B
  only; a formal window refuses it. The feeder keeps `info`, which writes no line per change.
- **Retention (A7).** Retention `all` (the default) compresses each `.rec` with zstd after its
  checks, verifies the archive by decompressing it and comparing SHA-256, and only then removes
  the plain file; `records.sha256` keeps the original hashes. Since r5, `final-edges.csv` is
  handled the same way, after the final check has read it: it becomes `final-edges.csv.zst`, its
  hash is in `records.sha256`, and a later re-check decompresses it with `zstd -dc`. Nothing is
  sampled or discarded. `all-uncompressed` keeps the plain files. The former `plan` option is
  refused.
- **Load-tool update checks (SQL review, finding 3).** A PostgreSQL batch's row counts are checked
  before COMMIT, and a wrong batch is rolled back; a unique violation on an update is a
  `mismatch`.
- **CPU accounting (A9).** Done in revision 2 of the S0 report.
- **Not run yet:** the flush check (PLAN 5.6) needs the maintainer for `sudo fs_usage`.

## S1 experiments approved on 2026-12-19

Maintainer decisions after S1 session A. Neither experiment changes a formal rule until it has
been checked and adopted.

- **Dispatcher thread QoS.**
  - `xcomp load --dispatch-qos default|user-initiated` (default `default`) sets the class of the
    open-loop dispatcher thread through the `qos-threads` crate (0.1.3, pinned;
    `pthread_set_qos_class_self_np`, no privilege, no unsafe code in this workspace). The crate is
    a dependency of the benchmark tool only.
  - If the OS refuses the class, the run fails rather than record a class it did not have.
  - `run.json` records `dispatch_qos`.
  - The runner passes one value to every arm (`dispatch_qos` in a window spec, `--dispatch-qos`
    in `observe`). The final configuration must be identical for all systems. If client-side
    lateness persists, the lower-bound rule (A3) applies.
- **Host-anonymous memory.**
  - Each sample records `host_anon`: the anonymous pages plus the compressor's pages of
    `vm_stat`, in bytes.
  - Each observation takes an idle baseline (6 s) before the stack starts and another after it
    stops.
  - `resources.json` adds:
    - `host_anon_increase_steady_bytes` per stage: the median host increase over the baseline,
      less the load tool's footprint;
    - `host_anon_increase_peak_bytes` per observation;
    - `host_anonymous`, with both baselines and the drift.
  - The analyzer publishes the two figures as descriptive metrics.
  - `host-memory-validate` and `judge_host_memory` check repeatability, background noise and
    comparability with Knotrel and Neo4j against predeclared limits
    ([`s1/WINDOW-90.md`](s1/WINDOW-90.md)).
  - Until the maintainer adopts the method, budget compliance keeps the A4 rules, and PostgreSQL
    stays `UNRESOLVED` above the budget by its upper bound.
