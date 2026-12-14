# v1.7.0 release qualification: plan

**Status: approved, not yet frozen.** The maintainer approved this plan on 2026-12-14
(knotrel-benchmarks#107), including the criteria B1–B5, the uncertainty rules and the
fallback to A. The approval covers the scripts, the preliminary checks, the freeze of the
current scope and the collection, within a total cap of 4 h 15 min plus build time. The freeze
commit adds only `FREEZE.json`. After the freeze, this document changes only through
amendments (section 9).

This is the single performance qualification of v1.7.0 against v1.6.0
([knotrel#191](https://github.com/knotrel/knotrel/issues/191)), under the per-release policy of
[knotrel#186](https://github.com/knotrel/knotrel/issues/186). It reuses the v1.6.0 and v1.5.0
cells, rules and tools without change wherever a cell is the same
([v1.6.0 plan](../v1.6.0-qualification/PLAN.md)).

**In short:**

- The feeder path changes in 1.7. Change **A**
  ([knotrel#378](https://github.com/knotrel/knotrel/issues/378), merged in knotrel#380): the
  feeder serializes events directly into the request body. Change **B**
  ([knotrel#379](https://github.com/knotrel/knotrel/issues/379), knotrel#381, kept in draft):
  one events request in flight while the feeder keeps reading the stream.
- **F**: three feeders on the same candidate server, **v1.6.0**, **A** and **A+B**, at 0, 16
  and 64 query clients. It reports feeder throughput, catch-up time, query throughput and
  latency during the catch-up, and the queries completed at 2 s, 5 s and 20 s after the
  feeder's start. It also reports CPU and memory.
- **Q3P**: the paired Q3 window against v1.6.0, each side with its own release's feeder. It
  gives the deciding Q3 verdict on the final candidate.
- **Q5** on the three feeders, with its frozen tolerances, against the v1.6.0 feeder.
- **B is recommended only if five criteria registered here all hold** (section 4.4). Otherwise
  A alone is evaluated. If A also fails Q5, the measured trade-off goes to the maintainer
  before any adoption decision.
- The Q1–Q5 rules and thresholds are unchanged.
- Scope from the diff against v1.6.0: today only the feeder changed. #163 and #164 have no
  code on `main`. #164 contributes no cells to this release by its own scope (section 3).
- Expected collection: **about 2 h 45 min** in three windows (section 6). This is the whole
  qualification while the diff stays as it is.

**Requests and operations.** The query clients send HTTP requests to `/v1/batch`. Each
request carries **8 connectivity queries** (operations). Every count in this plan and its
report says which of the two it is; latencies are always per request. Example, from the load
tool's smoke run (knotrel#382): at 16 clients, 593 278 requests completed in 10 s, that is
4 746 224 query operations (593 278 × 8).

## 1. Purpose

1. Measure the effect of A and of A+B on the feeder under query load, and on the queries
   themselves, against the v1.6.0 feeder, on the same server (section 4.1).
2. Give the deciding Q3 verdict on the candidate in a conforming window paired with v1.6.0. A
   PASS closes the Q3 exception carried since v1.5.0 (section 4.2).
3. Check Q5, the query cost of the feeder change in steady state, for A and for A+B
   (section 4.3).
4. Apply the registered criteria for adopting B, and the fallback to A alone (section 4.4).
5. Give a written disposition for each carried non-PASS result (section 7).

Failures and inconclusive results are reported as such and never relabelled.

## 2. Candidate, baseline and host

| | |
| --- | --- |
| Candidate | knotrel `main` at the last code change of the release plus the release commit, recorded in `FREEZE.json`. |
| Baseline | knotrel `v1.6.0`, commit `33ee0d6838cd7e9eb263e81c3b705ebf4e0518b4`, built from source. |
| Feeders of block F and Q5 | `feeder-v160`, `feeder-a`, `feeder-ab`: see section 4.1. |
| Load tool | `integrations/postgres-feeder/examples/load` built at the candidate, with the fixed-interval mode of knotrel#382. One binary for every arm and block. |
| Builds | toolchain 1.100.0, `--release --locked --offline`, one target directory per binary (`prepare_v170q.sh`). |
| Host | the v1.2.0–v1.6.0 qualification host: Apple M3, 8 cores, 16 GB, internal SSD (APFS), AC power, `caffeinate -ims`. Server, PostgreSQL and load generators run on the same machine. No other campaign or build runs during a window. |

**Transfer to the release commit.** As in v1.6.0: later commits on the release branch may
change only documentation outside `crates/*/src`, `integrations/*/src`, `Cargo.lock`, the
`Cargo.toml` files and the toolchain. Otherwise the affected cells are measured again.

## 3. Scope from the diff `v1.6.0..main`

State of 2026-12-14, `main` at `2d3a1d0`. `git diff --stat v1.6.0 2d3a1d0` over
`crates/*/src/**`, `integrations/*/src/**`, `Cargo.lock`, `integrations/postgres-feeder/Cargo.lock`,
the `Cargo.toml` files, `rust-toolchain.toml` and `.cargo/` gives 2 files, +212 / −57, from one
commit (knotrel#380). The freeze record repeats the diff on the final candidate.

| Area | Diff | Default single-node path | Cells |
| --- | --- | --- | --- |
| `integrations/postgres-feeder/src` | `knotrel.rs`, `mapping.rs` (A, knotrel#380). If merged before the freeze: `feeder.rs`, `fault.rs` (B, knotrel#381). | the feeder binary | **F, Q3P, Q5** |
| Feeder load tool | `examples/load.rs` (knotrel#382): not shipped, a measurement tool | — | used by F |
| `knotrel-core`, toolchain, `.cargo/` | **empty** | — | none (E1) |
| `knotrel-storage`, `knotrel-cluster`, `knotrel-runtime` | **empty** | — | none (E2) |
| `knotrel-server` | **empty** | — | none (E3) |
| `knotrel-client` | **empty** | — | none (E4) |
| `Cargo.lock` (workspace and feeder) | **empty** | — | none |
| #163, autoscaling and safe scale-in | **no code on `main`, no pull request** | — | none; see below |
| #164, oversized graph backends | **no code on `main`, no pull request** | — | none; see below |

**#163.** Its acceptance asks for resource and recovery cost measurements of scale-out and
scale-in, and behaviour under load ramps. None of its code is merged. If it is merged before
the freeze, its cells are added by a revision of this plan. The maintainer approves that
revision, with its budget, before the freeze. Indicative size, from the cluster blocks of
earlier campaigns: about 45 to 90 minutes. If #163 is not merged, it is out of this release
and of this campaign.

**#164.** Its v1.7.0 target is a feasibility study and a go/no-go decision. "Any
implementation, new public guarantees or breaking changes require a subsequent scoped
ADR/release decision" (#164). The study is an impact estimate under #186, not a cell of this
campaign. So #164 adds no cells to the v1.7.0 qualification, whatever its outcome.

**Exclusions, with the diff as evidence.** The freeze record repeats each check on the
candidate.

| | Exclusion | Path | Check |
| --- | --- | --- | --- |
| E1 | All core cells (K1, K2, KL, V1 core cells) | `crates/knotrel-core/**`, `rust-toolchain.toml`, `.cargo/`, the core's dependencies | empty diff |
| E2 | Durable writes, recovery, backup, storage formats, cluster (D-reg, D3, D-reclaim, B, P1, C1–C4) | `crates/knotrel-storage/**`, `crates/knotrel-runtime/**`, `crates/knotrel-cluster/**` | empty diff |
| E3 | V2, G, M1F, V1 A protocol | `crates/knotrel-server/**`, the HTTP dependencies in `Cargo.lock` | empty diff. The server binary is the same code as v1.6.0. |
| E4 | `knotrel-client` | `crates/knotrel-client/**` | empty diff, and not linked into the server |

If the final diff touches any of these paths, the affected exclusion is dropped. Its cells are
then added by a revision approved before the freeze.

## 4. Cells

Release thresholds, as in v1.5.0 and v1.6.0: **time and throughput 10 %, tail (p99) 25 %**.
The Q1–Q5 rules are those of `docs/integrations/feeder-under-load.md` in knotrel, unchanged.

### 4.1 F: three feeders on the candidate server

**Arms.** The server and the load tool are the candidate's for every arm, so the feeder is the
only difference.

| Arm | Feeder | Built from |
| --- | --- | --- |
| `v160` | v1.6.0 | knotrel `v1.6.0`, `integrations/postgres-feeder` |
| `a` | A | the candidate. If B is merged before the freeze, the candidate with B's squash commit reverted. |
| `ab` | A+B | the candidate if B is merged; otherwise the candidate with the frozen head of knotrel#381 merged in |

`prepare_v170q.sh` records each feeder's source tree. It also records the `git diff` that
separates `a` from `ab`, which must touch only `integrations/postgres-feeder/src/{feeder,fault}.rs`
and the feeder's documentation and tests.

**Cells.** `L2 G100k C=0`, `C=16` and `C=64`, with the load tool's defaults: backlog 100 000
changes, `compact-bfs`. One invocation of the load tool per arm and round (`LOAD_REPS=1`), with
the cells in the tool's order.

**Fixed interval of 20 s** (`LOAD_FIXED_SECS=20`). The query clients keep running for 20 s from
the feeder's start, through the catch-up and after `ready`. From the same run, the tool counts
the requests and operations completed **cumulatively at 2 s, 5 s and 20 s** from the feeder's
start. The 2 s and 5 s counts show the immediate effect of the catch-up. The 20 s count shows
the effect over the catch-up and the return to steady state.

The slowest v1.6.0 catch-up of these cells took about 1.3 s: C=64, at 44 % of an unloaded rate
near 170 000 events/s. So the interval leaves more than 15 s of steady state after `ready` in
every arm. If `ready` is not reached within the interval, the observation says so
(`ready_within_interval: false`), and the catch-up figures still come from the full catch-up.

**Schedule.** **12 rounds**; each round runs the three arms once. The order is the six
permutations of the three arms, each used twice, in the fixed sequence of `FREEZE.json`. Each
arm runs first, second and third in 4 rounds, and each ordered pair of arms is adjacent 4 times
(a Williams design). No round is added, removed or reordered after the window starts. One
PostgreSQL container serves the window: the pinned PostgreSQL 18 image of the v1.6.0 campaign.

**Metrics, per observation** (load tool fields):

| Metric | Field | Unit | Direction |
| --- | --- | --- | --- |
| Feeder throughput | `events_per_sec` | events/s | higher is better |
| Catch-up time for the same backlog | `secs_to_ready` | s | lower is better |
| Query throughput during the catch-up | `queries.requests_per_sec` | requests/s; operations/s = 8 × | descriptive (below) |
| Query latency during the catch-up | `queries.p50_ms`, `p95_ms`, `p99_ms` | ms per request | lower is better |
| Completed at 2 s, 5 s, 20 s | `fixed_interval.cumulative."2"`, `"5"`, `"20"` | `.requests` and `.operations` | higher is better |
| Completed during the catch-up / after `ready` | `fixed_interval.completed_during_catch_up`, `completed_after_ready` | `.requests` and `.operations` | descriptive |
| Query latency over the 20 s | `fixed_interval.request_latency_ms.p50/p95/p99` | ms per request | lower is better |
| CPU | `fixed_interval.process_cpu.{catch_up,after_ready,interval}` | CPU s and mean cores per process group: server, feeder, PostgreSQL, load tool | descriptive |
| Memory | `fixed_interval.peak_rss_mib.{knotrel,feeder}` | MiB, peak RSS, 200 ms sampling | descriptive |
| Q3 share | `events_per_sec` at C=16 and C=64 over C=0, per arm | % | rule ≥ 50 % and ≥ 25 % |

Query throughput *during* the catch-up is expected to fall when the feeder gets faster. The
server spends a larger share of a shorter catch-up applying events. Prototype at C=16, on the
v1.6.0 server: 39 700, 28 500 and 25 200 requests/s for `v160`, `a` and `ab`, that is 318 000,
228 000 and 202 000 operations/s. This figure is reported, but the counts at 2 s, 5 s and 20 s
measure the overall cost or benefit to the queries.

**Correctness gates**, per observation. A failure makes the observation NOT_EQUIVALENT, and
it is reported.

1. `ready` is reached through the restarted feeder's barrier (`secs_to_ready` present).
2. `events`, the applied count of the catch-up, is equal for the three arms of a round. The
   backlog writer is deterministic. The smoke run checks this before the window; a difference
   not caused by the arm becomes an amendment before collection.
3. The observation has no query error and no feeder error line in its feeder log.

**Analysis and reporting.** Every comparison of two arms, for each metric with a direction and
each cell, is reported in the same way:

- **absolute values of both arms**: the median over the 12 rounds, with the order-statistic
  interval `[x(3), x(10)]`;
- **the observed change**: per round `d = ln(arm / reference)`, the median `m` of the 12, shown
  as a percentage `exp(m) − 1`;
- **its interval**: `[d(3), d(10)]` of the 12 ordered values (coverage 96.14 %, the Q3P
  method), shown as `[exp(d(3)) − 1, exp(d(10)) − 1]`.

For latency and time, "better" means lower; their classes use the reciprocal ratio. Classes
against the release thresholds (10 %, 25 % for p99), descriptive:
- **BETTER**: the whole interval is above +threshold;
- **WORSE**: the whole interval is below −threshold;
- **WITHIN**: the whole interval is inside ±threshold;
- **INCONCLUSIVE**: otherwise.

The comparisons reported are `a`/`v160`, `ab`/`v160` and `ab`/`a`, at C=0, 16 and 64. The
decision on B uses only the registered criteria of section 4.4.

The delivery correctness of B is shown by knotrel's fault-injection tests:
`pipelined_delivery_under_faults` in knotrel#381, run in CI on PostgreSQL 15–19. They cover
ordering, retry, duplicates, lost events, timeouts, crash and restart. Their result on the
frozen head is part of criterion B5.

### 4.2 Q3P: paired Q3 window against v1.6.0 (deciding for Q3)

The paired Q3 window of v1.6.0
([pre-registration](../v1.5.0-qualification/Q3-PAIRED-PREREGISTRATION.md), PLAN v1.6.0
section 4.2), unchanged except for the sides. **v1.6.0 is the reference**, and the 1.7.0
candidate the candidate. Same cells (`L2 G100k C=0, 16, 64`), 12 pairs in ABBA order, the same
runner, script and evaluator, and a one-pair smoke run excluded from the analysis. It runs
without `LOAD_FIXED_SECS`.

**Each side runs its own release's feeder.** The maintainer approved this on 2026-12-14. In the
v1.6.0 window both sides used one feeder, built at the candidate. In 1.7 the feeder itself
changes. So the v1.6.0 server runs with `feeder-v160`, and the candidate server with the
candidate's feeder: `feeder-ab` if B is adopted, `feeder-a` otherwise. This is the
release-to-release comparison. Block F shows the feeder's share, with the server fixed.

**Rules,** unchanged from v1.6.0 section 4.2:

1. **Q3 verdict for v1.7.0 (deciding).** At C=16 the feeder keeps at least 50 % of its unloaded
   rate, and at C=64 at least 25 %, on the medians over the 12 pairs.
   - **PASS** only if the window is complete, conforming (A15) and both shares meet the rule.
   - **FAIL** if the window is complete and conforming and a share misses.
   - **NOT MEASURED** otherwise.
   - Only a PASS closes the Q3 exception.
2. **Regression check against v1.6.0 (deciding).** The paired C=16 class: per pair
   `ln(ref / cand)` in events/s, the median of the 12, the interval `[r(3), r(10)]`, threshold
   10 %. C=0 and C=64 are descriptive.

**Order.** Q3P runs on the final candidate, after the decision on B.

### 4.3 Q5: query cost in steady state (deciding for Q5)

Q5 as frozen in knotrel's feeder-under-load protocol: **query throughput ≥ 90 % and client p99
≤ 125 % of the baseline**. Cells `L1 G100k C=16` and `C=64`: writer at 1 000 changes/s, 60 s
window. The baseline is the `v160` arm.

- Arms `v160`, `a` and `ab` on the candidate server, as in block F.
- **6 rounds**, one per permutation of the three arms: each arm runs in each position twice.
- Q5 is evaluated for `a` and for `ab` separately, on the medians over the 6 rounds of
  `queries.requests_per_sec` and `queries.p99_ms`, as the protocol's evaluator computes it on
  repetitions. Requests/s and operations/s give the same ratio.
  - **PASS** if both cells meet both tolerances.
  - **FAIL** if a cell misses one.
  - **NOT MEASURED** if a round is missing or the window is nonconforming.
- Reported with each verdict: the absolute medians, the observed change, and the interval
  `[d(1), d(6)]` of the 6 paired log ratios (coverage 96.9 %). The verdict itself stays the
  frozen rule on medians.
- Q1 and Q2 are computed on the same L1 observations and reported per arm, with their frozen
  rules. They are descriptive here.

### 4.4 Adopting B: registered criteria and fallback

These criteria are registered before collection. They produce a recommendation to the
maintainer, who decides. Each criterion has one of three states, set by its interval (section
4.1) or verdict:

- **met**: the whole interval is on the right side of the bound;
- **contradicted**: the whole interval is on the wrong side;
- **unresolved**: otherwise.

| | Criterion | Comparison, cell | Met | Contradicted |
| --- | --- | --- | --- | --- |
| B1 | at least 10 % more feeder throughput at 16 clients | `ab`/`a`, `events_per_sec`, C=16 | `d(3)` ≥ ln 1.10 | `d(10)` < ln 1.10 |
| B2 | no significant regression at 64 clients | `ab`/`a`, C=64: `events_per_sec` and `cumulative."20".operations` (threshold 10 %), `fixed_interval.request_latency_ms.p99` (threshold 25 %) | for each of the three, `d(3)` ≥ −ln(1 + threshold) | for any of the three, `d(10)` < −ln(1 + threshold) |
| B3 | at most 5 % fewer queries completed at 20 s | `ab`/`a`, `cumulative."20".operations`, at C=16 and at C=64 | at both, `d(3)` ≥ ln 0.95 | at either, `d(10)` < ln 0.95 |
| B4 | Q5 passed against v1.6.0 | `ab`/`v160`, section 4.3 | Q5 PASS | Q5 FAIL |
| B5 | all correctness and fault-injection checks passed | arm `ab`: the gates of section 4.1; knotrel#381's CI on the frozen head, fault-injection tests included | all pass | any fails |

For latency, `d` is `ln(a / ab)`, so that a positive value means `ab` is better, as for the
other metrics.

**How the uncertainty enters the recommendation.** The criteria are a conjunction: B needs
all five. The rule therefore uses each interval on its own, with no correction for multiple
comparisons. Each criterion's chance of being met by error is bounded by its interval.

- **Recommend B** if all five are **met**.
- **Do not recommend B** if any criterion is **contradicted**.
- **Unresolved** otherwise. The report gives the figures, says which criteria are unresolved,
  and makes no recommendation; the decision is the maintainer's. Without a decision to adopt,
  the release ships A alone.

An unresolved result is never rounded to met. A median on the right side of a bound with an
interval that crosses it is reported as unresolved.

**Fallback: A alone.** If B is not recommended, or is unresolved and not adopted, A is
evaluated alone against v1.6.0. A is already on `main`.

1. **Q5 for `a`** against `v160` (section 4.3), and the correctness gates of arm `a`.
2. If `a` passes Q5 and its gates, the candidate ships A, and Q3P runs with `feeder-a`.
3. **If `a` fails Q5,** no adoption decision is taken, and nothing is reverted or kept by
   default. Before any decision, the maintainer receives the measured trade-off of `a` against
   `v160`, with the absolute values, the observed changes and the intervals:
   - feeder gain at 0, 16 and 64 clients: events/s and catch-up time;
   - query cost: Q5's throughput and p99 at 16 and 64 clients;
   - the counts at 2 s, 5 s and 20 s, and request p95 and p99 during the catch-up;
   - CPU and memory.

The same trade-off is reported for `ab` whenever B4 is contradicted.

## 5. Tooling

All runners and evaluators of v1.6.0 are reused unchanged. New in this directory:

- `prepare_v170q.sh` builds:
  - `ref-server` (v1.6.0) and `cand-server`;
  - the three feeders and the load tool (section 2).

  It runs knotrel's release-binary smoke test on both servers, writes `binaries-sha256.txt`
  and the tool map, and records the feeder diff of section 4.1. It never measures.
- `scripts/run_v170q_feeders.py`: the frozen block Q runner (`run_v100q_q.QRunner`), with the
  arms of section 4.1 as sides. Each side names its feeder binary instead of its server. It
  takes the round sequence from `FREEZE.json` and adds the variable `LOAD_FIXED_SECS=20` for
  block F. Everything else is the frozen runner's: environment, step and failure records, the
  one infrastructure rerun per observation, the cap and the run record.
- `scripts/evaluate_v170q_feeders.py`: the analysis of section 4.1, the Q5 evaluation of section
  4.3 and the criteria of section 4.4. It is unit-tested on synthetic inputs before the freeze,
  including each met, contradicted and unresolved case of B1–B5.
- `scripts/run_v170q_q3pair.py`: `run_v150q_q3pair.py` with one feeder per side (section 4.2).
- `run_window_v170q.sh`: the windows of section 6, with their host checks.

Before the first window, the campaign's benchmark checkout is moved to the freeze commit. The
window scripts refuse to start unless it is clean, at a commit whose `FREEZE.json` names:
- the candidate;
- the three feeders and the frozen head of knotrel#381;
- the round sequences;
- the matrices' SHA-256.

## 6. Windows, host conditions and budget

Estimates from the v1.6.0 Q3P window of the final candidate: 1 623 s for 72 L2 observations,
about 22.5 s each. A block F observation adds the 20 s interval, less the catch-up and the 1.1 s
tail it overlaps, so about 42 s. An L1 observation lasts about 85 s: 15 s warm-up, 60 s window,
and setup.

| Window | Steps | Observations | Expected | Cap |
| --- | --- | --- | --- | --- |
| F (Docker PostgreSQL) | smoke (1 round, excluded), then F: 12 rounds × 3 arms × 3 cells | 9 + 108 | about 7 + 76 min | 120 min |
| Q5 (Docker PostgreSQL) | 6 rounds × 3 arms × 2 L1 cells | 36 | about 51 min | 75 min |
| Q3P (Docker PostgreSQL) | smoke (1 pair, excluded), then 12 pairs, on the final candidate | 6 + 72 | about 2.5 + 27 min | 60 min (runner cap 45 min) |
| **Total** | | **231** | **about 2 h 45 min** | **4 h 15 min** |

- **Not collection:** the preparation builds (about 25 minutes, five binaries) and the
  preflight waits (at most 35 minutes per window).
- **If #163 is merged before the freeze,** its revision adds its own window (indicatively 45 to
  90 minutes), for a total of about 3 h 30 min to 4 h 15 min.
- **Order:** F and Q5 run first, on the candidate and the frozen head of knotrel#381. Then come
  the decision on B and Q3P.
- **Disk:** at least 25 GB must be free before each window, after the preparation builds. The
  host had about 22 GiB free on 2026-12-14. Worktrees and cargo intermediates are cleaned
  before the preparation; Docker data only with the maintainer's confirmation.

Host checks before each window, as in v1.6.0:
- AC power;
- at least 25 GB free;
- every binary unchanged;
- no cargo, rustc, docker build, benchmark, knotrel server or feeder process;
- no running container;
- 1-minute load average below 3 (waiting at most 20 minutes);
- thermal level Great or OK (waiting at most 15 minutes);
- system-wide free memory of at least 50 % (`memory_pressure`, waiting at most 15 minutes).
  Added at the maintainer's request of 2026-12-14, to avoid the swap-outs that made a v1.6.0
  window nonconforming.

`vm_stat`, `vm.swapusage`, `memory_pressure`, `pmset` and `uptime` are recorded before and
after. **A15** after
each window: a swap-out or growth of swap used makes it NONCONFORMING. No host restart.

A preflight failure stops before any measurement. A window that is stopped, over its cap or
nonconforming is reported as such. A window may be run once more only after a preflight
failure, with the reason recorded. A window that collected data is never rerun to replace its
result.

## 7. Carried v1.6.0 results

| Item (v1.6.0 DECISION.md) | Path changed in 1.7? | Treatment |
| --- | --- | --- |
| Q3, feeder catch-up with 16 query clients: official FAIL at 49.5 %, exception continuing | **yes**: the feeder changes (A, and B if adopted) | **re-measured in Q3P** (section 4.2); block F explains it |
| Q3P regression check against v1.5.0 at C=16: INCONCLUSIVE, −3.7 % [−13.6, +2.3] | yes, as above | superseded by the Q3P check against v1.6.0 |
| Durable write throughput not resolved; durable p99 with 1 MiB checkpoints, recovery time (descriptive) | no: storage, runtime and server unchanged (E2, E3) | **disposition stands** |
| V1: HTTP batches of 1 operation, request p99 not resolved; small graph lifecycle, time to ready not resolved | no: server and HTTP dependencies unchanged (E3) | **disposition stands** |
| V1 placement REGRESSION accepted; K1 and KL dispositions | no (E1) | **disposition stands** |
| C1b (cluster 421 answer) figures, descriptive | no (E2, E3) | stand as reported |

## 8. Outputs

- `REPORT.md` contains:
  - every cell with its class;
  - the Q3 and Q5 verdicts;
  - the block F tables: one per metric, with absolute values, observed changes and intervals,
    requests and operations shown separately;
  - the state of B1–B5 and the resulting recommendation, or the trade-off of section 4.4;
  - the host records and the transfer check of section 2.
- `DECISION.md`: one row per result, the maintainer's decision on B, and the maintainer's
  disposition of any non-PASS result.
- `analysis/`: the evaluations and swap records, copied from the campaign.
- The raw campaign stays in `evidence/v1.7.0-qualification-<candidate>` on the qualification
  host. It is archived in `knotrel/knotrel-qualification-evidence` when the qualification
  closes.
- The campaign page on the public site (`docs/data/campaigns.json`) is updated with the plan,
  each report and the decision record.

## 9. Amendments after the freeze

- **A1 (2026-12-14, after window F, before any other window).** Window F (12 rounds, 108
  observations, 4 337 s) completed every observation and passed every correctness gate, but A15
  made it **NONCONFORMING**: 85 636 swap-outs and +1 226 MB of swap used. Free memory fell from
  57 % to 39 % during the window. The maintainer authorized, on 2026-12-14:
  - **F1 is kept unchanged** as nonconforming evidence (campaign directory `F/`). It is reported
    as such, never replaced and never deleted. The criteria and thresholds of sections 4.1 and
    4.4 do not change.
  - **A second window F2** runs block F again with the same arms, cells, rounds and order
    (`block_f_order` of `FREEZE.json`), the same scripts and the same caps. The decision on B
    (B1–B3, the gates of B5) uses F2. If F2 is not conforming, B1–B3 are computed from F2 and
    reported with its state, and none of them can be **met**: the recommendation is then at best
    unresolved.
  - **The total collection cap stays 4 h 15 min.** Used so far: F-smoke 6 min, F1 72 min.
    Planned: F2 about 75 min, Q5 about 51 min, Q3P about 30 min, about 3 h 55 min in all.
  - **Before each remaining window:**
    - Docker Desktop must not be running. The window starts a fresh virtual machine and quits it
      afterwards.
    - The maintainer closes heavy applications.
    - The memory check of section 6 applies.
  - **Light memory sampling during each remaining window** (`scripts/monitor_v170q_memory.py`,
    `memory.jsonl` in the window directory):
    - every 10 s: the swap counters, swap used, the memory-pressure free percentage, and the RSS
      of the server, the feeder, the load tool and Docker;
    - every 60 s: the 12 largest memory footprints, and the Linux memory of the Docker virtual
      machine.
    The samples serve the investigation of the memory growth seen in recent campaigns; they
    decide nothing.
  - **Stop rule, registered before F2.** A swap-out makes a window nonconforming under A15, and
    the swap-out counter never decreases. So the first sample with a swap-out count above the
    window's starting count makes the window **definitively NONCONFORMING**. The sampler then
    writes `STOP-NONCONFORMING.json`, and the runner runs no further step: the step in progress
    finishes, at most one tool invocation, about 2 to 3 minutes. The window is
    `STOPPED_NONCONFORMING`, its collected data are kept and reported, and the time saved stays
    within the cap. Growth of swap used alone does not stop a window, because it can reverse
    before the end. A15 still judges the window at its end, unchanged.
- **A2 (2026-12-14, after windows F2 and Q5, before F3).**
  - **What happened.**
    - The A1 stop rule ended window F2 after 12 minutes and 2 of its 12 rounds, with 26 107
      swap-outs. Its data are kept as `STOPPED_NONCONFORMING`.
    - The memory samples show that free memory was 70–74 % when the swap-outs happened. At the
      same moment, swap in use fell from 2 772 to 827 MB. These were macOS consolidating the
      swap left over from before the window, not memory pressure.
    - Window Q5 then completed and was conforming: 0 swap-outs.
    - Investigation: knotrel/knotrel-benchmarks#110.
  - **What the maintainer authorized** on 2026-12-14:
    - **A third window F3** runs block F again, with the same arms, cells, rounds, order, scripts
      and caps. The decision on B (B1–B3, the gates of B5) uses F3.
    - F1 and F2 stay in the report as nonconforming, unchanged. The criteria and thresholds do
      not change.
    - The A1 rules apply to F3: a fresh Docker virtual machine, memory sampling and the stop
      rule.
    - **F3 must also start with no swap in use**, so the host is rebooted first. The window
      script refuses to start F3 otherwise.
    - If F3 is not conforming, B1–B3 cannot be met, and the recommendation on B is at best
      unresolved.
  - **The total collection cap stays 4 h 15 min.**
    - Used before F3: F-smoke 6 min, F1 72, F2 12, Q5 48, so 138 min.
    - Planned: F3 about 75 min and Q3P about 30 min, about 4 h 3 min in all.
    - If the remaining time does not cover the whole of Q3P, its pairs stop at the cap and the
      pairs collected are reported.
