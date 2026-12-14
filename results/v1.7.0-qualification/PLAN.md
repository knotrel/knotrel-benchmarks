# v1.7.0 release qualification: plan

**Status: draft, not frozen.** The maintainer approves this plan before any collection; the
freeze commit then adds only `FREEZE.json`. After the freeze, this document changes only
through amendments (section 9). Sections marked **[at freeze]** are completed from the diff
against v1.6.0 when the last change of the release is merged.

This is the single performance qualification of v1.7.0 against v1.6.0
([knotrel#191](https://github.com/knotrel/knotrel/issues/191)), under the per-release policy of
[knotrel#186](https://github.com/knotrel/knotrel/issues/186). It reuses the v1.6.0 and v1.5.0
cells, rules and tools without change wherever a cell is the same
([v1.6.0 plan](../v1.6.0-qualification/PLAN.md)).

**In short:**

- The feeder path changes in 1.7. Change **A**
  ([knotrel#378](https://github.com/knotrel/knotrel/issues/378), merged in knotrel#380): the
  feeder serializes events directly into the request body. Change **B**
  ([knotrel#379](https://github.com/knotrel/knotrel/issues/379), knotrel#381): one events
  request in flight while the feeder keeps reading the stream. B is adopted only if this
  campaign shows an incremental benefit over A, with delivery correctness shown by its tests.
- **F**, new: three feeders on the same candidate server, **v1.6.0**, **A** and **A+B**, at 0,
  16 and 64 query clients. It reports what the maintainer asked for on 2026-12-14: feeder
  throughput, catch-up time, query throughput and latency during the catch-up, total queries
  in a fixed interval that covers the catch-up and the return to steady state, CPU and memory.
- **Q3P**, the paired Q3 window of v1.5.0 and v1.6.0, unchanged: the deciding Q3 verdict on the
  candidate and the regression check against v1.6.0.
- **Q5** on the three feeders, with its frozen tolerances.
- The Q1–Q5 rules and thresholds are unchanged. The fixed-interval figures are new and
  descriptive: they inform the decision on B and decide no criterion.
- Cells for the other stories of the release (#163, and #164 if it adopts a backend) are set
  from the diff at freeze (section 3).
- Expected collection for the feeder blocks: **about 2 h 40 min** in three windows (section 6),
  plus the windows of section 3.

## 1. Purpose

1. Measure the effect of A and of A+B on the feeder under query load, and on the queries
   themselves, against the v1.6.0 feeder, on the same server, with the metrics of the
   maintainer's decision (section 4.1).
2. Give the deciding Q3 verdict on the candidate in a conforming window paired with v1.6.0,
   which can close the Q3 exception carried since v1.5.0 (section 4.2).
3. Check Q5, the query cost of the feeder change in steady state, for A and for A+B
   (section 4.3).
4. Measure the other changed paths of the release, as set from the diff at freeze
   (section 3), and give a written disposition for each carried non-PASS result (section 7).

Failures and inconclusive results are reported as such and never relabelled.

## 2. Candidate, baseline and host

| | |
| --- | --- |
| Candidate | **[at freeze]** knotrel `main` at the last code change of the release plus the release commit, recorded in `FREEZE.json`. |
| Baseline | knotrel `v1.6.0`, commit `33ee0d6838cd7e9eb263e81c3b705ebf4e0518b4`, built from source. |
| Feeders of block F and Q5 | `feeder-v160`: `integrations/postgres-feeder` at `v1.6.0`. `feeder-a`: the candidate's feeder without B. `feeder-ab`: the candidate's feeder with B. See section 4.1 for how each is built. |
| Load tool | `integrations/postgres-feeder/examples/load` built at the candidate, which includes the fixed-interval mode (knotrel#382). One binary for every arm and block. |
| Builds | toolchain 1.100.0, `--release --locked --offline`, one target directory per binary (`prepare_v170q.sh`). |
| Host | the v1.2.0–v1.6.0 qualification host: Apple M3, 8 cores, 16 GB, internal SSD (APFS), AC power, `caffeinate -ims`. Server, PostgreSQL and load generators run on the same machine. No other campaign or build runs during a window. |

**Transfer to the release commit.** As in v1.6.0: later commits on the release branch may
change only documentation outside `crates/*/src`, `integrations/*/src`, `Cargo.lock`, the
`Cargo.toml` files and the toolchain. Otherwise the affected cells are measured again.

## 3. Scope from the diff `v1.6.0..<candidate>` [at freeze]

The table is completed at freeze from `git diff --shortstat v1.6.0 <candidate>` over
`crates/*/src/**`, `integrations/*/src/**`, `Cargo.lock` and `rust-toolchain.toml`, with one
row per area, as in the v1.6.0 plan. The rows known today:

| Area | Diff | Default single-node path | Cells |
| --- | --- | --- | --- |
| `integrations/postgres-feeder` | knotrel#380 (A, merged): `knotrel.rs`, `mapping.rs`, the request body is serialized from typed structs. knotrel#381 (B, if merged): `feeder.rs`, `fault.rs`, one request in flight. knotrel#382: the load tool only (`examples/`, not shipped). | the feeder binary | **F, Q3P, Q5** |
| #163, scale-out and safe scale-in | **[at freeze]** | **[at freeze]** | **[at freeze]**: resource and recovery cost of scale-out and safe scale-in, behaviour under load ramps, with their own cells added to this plan by a revision before the freeze |
| #164, storage backend | **[at freeze]**: only if its evaluation adopts a backend in this release | **[at freeze]** | **[at freeze]** |
| `knotrel-core`, `knotrel-storage`, toolchain, `Cargo.lock` | **[at freeze]** | **[at freeze]** | none if empty (exclusions as E1–E5 of v1.6.0) |

**Out of scope, with the diff as evidence.** The freeze record lists every unchanged area and
repeats each check on the candidate. Core cells run only if the core, its dependencies or the
toolchain changed.

## 4. Cells

Thresholds are those of v1.5.0 and v1.6.0: **time and throughput 10 %, tail (p99) 25 %**. The
Q1–Q5 rules are those of `docs/integrations/feeder-under-load.md` in knotrel, unchanged.

### 4.1 F: three feeders on the candidate server (descriptive; decision input for B)

**What is compared.** Three arms. The server and the load tool are the candidate's for every
arm, so the feeder is the only difference.

| Arm | Feeder | Built from |
| --- | --- | --- |
| `v160` | v1.6.0 | knotrel `v1.6.0`, `integrations/postgres-feeder` |
| `a` | A | the candidate, with B's squash commit reverted if B is merged before the freeze |
| `ab` | A+B | the candidate if B is merged; otherwise the candidate with knotrel#381's head merged in |

`prepare_v170q.sh` records each feeder's source tree and the `git diff` that separates `a`
from `ab`, which must touch only `integrations/postgres-feeder/src/{feeder,fault}.rs` and the
feeder's documentation and tests. The two feeders between `v160` and `a` differ by A and by
any other feeder commit of the release, listed in the freeze record.

**Cells.** `L2 G100k C=0`, `C=16` and `C=64`, with the load tool's defaults: backlog 100 000
changes, `compact-bfs`. One invocation of the load tool per arm and round
(`LOAD_REPS=1`), cells in the tool's order. Each L2 observation adds a **fixed interval of
20 s** (`LOAD_FIXED_SECS=20`): the query clients keep running for 20 s from the feeder's
start, through the catch-up and after `ready`.

The 20 s are chosen before collection. The slowest v1.6.0 catch-up of these cells took
about 1.3 s (C=64 at 44 % of an unloaded rate near 170 000 events/s), so the interval leaves
more than 15 s of steady state after `ready` in every arm. If `ready` is not reached within
the interval, the observation reports it (`ready_within_interval: false`) and the catch-up
figures still come from the full catch-up.

**Schedule.** **12 rounds**, each running the three arms once. The order is the six
permutations of the three arms, each used twice, in the fixed sequence of `FREEZE.json`. Each
arm runs first, second and third in 4 rounds, and each ordered pair of arms is adjacent equally
often (a Williams design). No round is added, removed or reordered after the window starts.
One PostgreSQL container for the window (pinned PostgreSQL 18 image of the v1.6.0 campaign).

**Metrics, per observation** (load tool fields):

| Maintainer's metric | Field | Direction |
| --- | --- | --- |
| Feeder throughput at 0, 16, 64 clients | `events_per_sec` | higher is better |
| Total catch-up time for the same backlog | `secs_to_ready` | lower is better |
| Query throughput during the catch-up | `queries.requests_per_sec` (8 queries per request) | descriptive (see below) |
| Query latency during the catch-up | `queries.p50_ms`, `p95_ms`, `p99_ms` | lower is better |
| Total queries in the fixed interval | `fixed_interval.operations_completed`, split into `…_during_catch_up` and `…_after_ready` | higher is better |
| Query latency over the fixed interval | `fixed_interval.latency_ms.p50/p95/p99` | lower is better |
| CPU | `fixed_interval.process_cpu.{catch_up,after_ready,interval}`: CPU seconds of the server, the feeder, PostgreSQL and the load tool | descriptive |
| Memory | `fixed_interval.peak_rss_mib.{knotrel,feeder}` | descriptive |
| Q3 share | `events_per_sec` at C=16 and C=64 over C=0, per arm | rule ≥ 50 % and ≥ 25 % |

Query throughput *during* the catch-up is expected to fall when the feeder gets faster,
because the server spends a larger share of a shorter catch-up applying events (prototype:
39 700 → 28 500 → 25 200 requests/s for `v160`, `a`, `ab` at C=16). It is reported, but the
total in the fixed interval is the measure of the overall cost or benefit to the queries.

**Correctness gates** (each observation; a failure makes the observation NOT_EQUIVALENT and is
reported):

1. `ready` is reached through the restarted feeder's barrier (`secs_to_ready` present);
2. `events`, the applied count of the catch-up, is equal for the three arms of a round (the
   backlog writer is deterministic; the smoke run checks this before the window, and a
   difference not caused by the arm is an amendment before collection);
3. no query error and no feeder error line in the observation's feeder log.

The delivery correctness of B (ordering, retry, duplicates, lost events, timeouts, crash and
restart) is shown by knotrel's fault-injection tests (knotrel#381, `pipelined_delivery_under_faults`,
in CI on PostgreSQL 15–19), not by this block.

**Analysis.** For each metric with a direction, cell and arm comparison, the per-round log
ratio (`ln(arm / reference)`, sign so that positive means better), the median of the 12, and
the interval `[r(3), r(10)]` of the ordered 12 (coverage 96.14 %), as in the Q3P evaluator.
Absolute values are reported as the median and the same interval over rounds.

- **Primary comparisons** (stated in advance; no correction applied, the others are
  descriptive):
  1. `a` against `v160`, `events_per_sec` at C=16;
  2. `ab` against `a`, `events_per_sec` at C=16 (B's incremental benefit);
  3. `ab` against `a`, `fixed_interval.operations_completed` at C=16 (B's effect on the queries).
- **Classes**, with the release threshold of 10 % (25 % for p99): BETTER if `r(3)` > `ln(1.1)`
  (or `ln(1.25)`), WORSE if `r(10)` < −`ln(1.1)`, WITHIN if the interval lies inside ±threshold,
  INCONCLUSIVE otherwise.
- **For the maintainer's decision on B**, the report sets side by side, without a verdict of
  its own: comparison 2 and 3, the same at C=64, the latency classes of `ab` against `a`, the
  Q3 shares of each arm, Q5 for `ab` (section 4.3), and the result of B's fault tests on the
  frozen commit.

### 4.2 Q3P: paired Q3 window against v1.6.0 (deciding for Q3)

The paired Q3 window of v1.6.0
([pre-registration](../v1.5.0-qualification/Q3-PAIRED-PREREGISTRATION.md), PLAN v1.6.0
section 4.2), unchanged except for the sides: **v1.6.0 is the reference** and the 1.7.0
candidate the candidate. Same cells (`L2 G100k C=0, 16, 64`), 12 pairs in ABBA order, the same
runner, script and evaluator, a one-pair smoke run excluded from the analysis.

**One difference from v1.6.0, forced by the release.** In the frozen runner both sides use the
same feeder, built at the candidate. In 1.7 the feeder itself changes, so each side runs **its
own release's feeder**: the v1.6.0 server with `feeder-v160`, the candidate server with the
candidate's feeder (`feeder-a` or `feeder-ab`, whichever the candidate ships). This is the
release-to-release comparison. The servers' share of the difference is shown by block F, where
the server is fixed. Without `LOAD_FIXED_SECS`, as before.

**Rules,** unchanged from v1.6.0 section 4.2:

1. **Q3 verdict for v1.7.0 (deciding).** At C=16 the feeder keeps at least 50 % of its unloaded
   rate, and at C=64 at least 25 %, on the medians over the 12 pairs. PASS only if the window is
   complete, conforming (A15) and both shares meet the rule; FAIL if complete and conforming and
   a share misses; NOT MEASURED otherwise. Only a PASS closes the Q3 exception.
2. **Regression check against v1.6.0 (deciding).** Paired C=16 class: per pair
   `ln(ref / cand)` in events/s, median of the 12, interval `[r(3), r(10)]`, threshold 10 %.
   C=0 and C=64 are descriptive.

**Order.** Q3P runs on the final candidate, after B's adoption is decided. If B is not adopted,
the candidate ships `feeder-a`.

### 4.3 Q5: query cost in steady state (deciding for Q5)

Q5 as frozen in knotrel's feeder-under-load protocol: **query throughput ≥ 90 % and client
p99 ≤ 125 % of the baseline**, cells `L1 G100k C=16` and `C=64` (writer 1 000 changes/s, 60 s
window). The baseline is the `v160` arm.

- Arms `v160`, `a`, `ab` on the candidate server, as in block F.
- **6 rounds**, one per permutation of the three arms (each arm in each position twice).
- Q5 is evaluated for `a` and for `ab` separately, on the medians over the 6 rounds of
  `queries.requests_per_sec` and `queries.p99_ms`, as the protocol's evaluator computes it on
  repetitions. PASS if both cells meet both tolerances; FAIL if a cell misses one; NOT MEASURED
  if a round is missing or the window is nonconforming.
- Q1 and Q2 are computed on the same L1 observations and reported per arm, with their frozen
  rules. They are descriptive here: Q1–Q2 are not carried non-PASS results.

## 5. Tooling

All runners and evaluators of v1.6.0 are reused unchanged. New in this directory:

- `prepare_v170q.sh`: builds `ref-server` (v1.6.0), `cand-server`, the three feeders and the
  load tool (section 2), runs knotrel's release-binary smoke test on both servers, writes
  `binaries-sha256.txt` and the tool map. It never measures.
- `scripts/run_v170q_feeders.py`: the frozen block Q runner (`run_v100q_q.QRunner`) with the
  arms of section 4.1 as sides, each side naming its feeder binary instead of its server, the
  round sequence of `FREEZE.json`, and the extra variable `LOAD_FIXED_SECS` for block F.
  Everything else is the frozen runner's: environment, step and failure records, the one
  infrastructure rerun per observation, the cap and the run record.
- `scripts/evaluate_v170q_feeders.py`: the analysis of section 4.1 and the Q5 evaluation of
  section 4.3. Unit-tested on synthetic inputs before the freeze.
- `scripts/run_v170q_q3pair.py`: `run_v150q_q3pair.py` with one feeder per side (section 4.2).
- `run_window_v170q.sh`: the windows of section 6 with their host checks.

Before the first window the campaign's benchmark checkout is moved to the freeze commit; the
window scripts refuse to start unless it is clean, at a commit whose `FREEZE.json` names the
candidate, the three feeders, the round sequence and the matrices' SHA-256.

## 6. Windows, host conditions and budget

| Window | Steps | Expected | Cap |
| --- | --- | --- | --- |
| F (Docker PostgreSQL) | smoke (1 round), then F: 12 rounds × 3 arms × 3 cells | about 3 + 80 min | 120 min |
| Q5 (Docker PostgreSQL) | 6 rounds × 3 arms × 2 L1 cells | about 40 min | 60 min |
| Q3P (Docker PostgreSQL) | smoke (1 pair), then 12 pairs, on the final candidate | about 3 + 35 min | 60 min (runner cap 45 min) |
| [at freeze] | the cells of section 3 | | |

F and Q5 can run before B's adoption is decided; Q3P runs after it, on the final candidate.

Host checks before each window, as in v1.6.0: AC power; at least 25 GB free after the
preparation builds; every binary unchanged; no cargo, rustc, docker build, benchmark, knotrel
server or feeder process; no running container; 1-minute load average below 3 (waiting at most
20 minutes); thermal level Great or OK (waiting at most 15 minutes). `vm_stat`,
`vm.swapusage`, `pmset` and `uptime` are recorded before and after. **A15** after each window:
a swap-out or growth of swap used makes it NONCONFORMING. No host restart.

A preflight failure stops before any measurement. A window that is stopped, over its cap or
nonconforming is reported as such. A window may be run once more only after a preflight
failure, with the reason recorded; a window that collected data is never rerun to replace its
result.

## 7. Carried v1.6.0 results

| Item (v1.6.0 DECISION.md) | Path changed in 1.7? | Treatment |
| --- | --- | --- |
| Q3, feeder catch-up with 16 query clients: official FAIL at 49.5 %, exception continuing | **yes**: the feeder path changes (A, and B if adopted) | **re-measured in Q3P** (section 4.2), with block F as the explanation |
| Q3P regression check against v1.5.0 at C=16: INCONCLUSIVE, −3.7 % [−13.6, +2.3] | yes, as above | superseded by the Q3P check against v1.6.0 |
| Durable write throughput not resolved; durable p99 with 1 MiB checkpoints, recovery time | **[at freeze]** | **[at freeze]** |
| V1: HTTP batches of 1 operation, request p99 not resolved; small graph time to ready not resolved | **[at freeze]** | **[at freeze]** |
| Core dispositions (V1 placement REGRESSION, K1, KL) | **[at freeze]** | **[at freeze]** |

## 8. Outputs

- `REPORT.md`: every cell with its class, the Q3 and Q5 verdicts, the block F tables (one per
  maintainer metric, with absolute values and paired comparisons), the host records, and the
  transfer check of section 2.
- `DECISION.md`: one row per result, the maintainer's decision on B, and the maintainer's
  disposition of any non-PASS result.
- `analysis/`: the evaluations and swap records copied from the campaign.
- The raw campaign stays in `evidence/v1.7.0-qualification-<candidate>` on the qualification
  host and is archived in `knotrel/knotrel-qualification-evidence` when the qualification
  closes.
- The campaign page on the public site (`docs/data/campaigns.json`) is updated with the plan,
  each report and the decision record.

## 9. Amendments after the freeze

None yet.
