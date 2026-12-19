# S0, first tranche: preparation and calibration (non-formal)

Campaign: external connectivity comparison of Knotrel 1.7.0 with Neo4j and PostgreSQL
([#15](https://github.com/knotrel/knotrel-benchmarks/issues/15), [PLAN.md](../PLAN.md),
[TOOLING.md](../TOOLING.md)).

**Revision 2 (2026-12-19).** The runner lost the CPU of processes that start or exit during a stage,
which undercounted PostgreSQL's CPU. Finding 2's explanation of PostgreSQL's late sends relied on
it and is corrected; the figures are recomputed from the samples already collected (finding 9).
The rates, the hold decisions and every other finding are unchanged. Revision 1 is kept in the
history of this file (commit 95ae89b).

**Revision 3 (2026-12-19).** Following the maintainer's condition A9 (PLAN section 0, r3), the
S0 figures that cannot be recovered from the original data are now identified explicitly as
unreliable: 34 PostgreSQL steps whose CPU could be understated (finding 9), and every
`superseded-*` directory. Finding 2 now rests on the reliable steps only, and its conclusion is
unchanged. The open decisions of revision 2 were approved with conditions (PLAN r3).

**This is not a measurement.** S0 is the tuning phase of PLAN.md section 13 (steps 2–4). Its numbers
are used to choose the open-loop rates and to settle the tools' open items before the freeze. They
were taken without window rules, at 10 s per step, and must not be quoted as results of the
comparison.

Date: 2026-12-19, 09:50–13:00 (Europe/Rome), on the qualification Mac (Apple M3, 8 cores, 16 GB),
unattended. The maintainer had closed every application except Claude and Docker.

## What ran

| Part | Duration | Status |
| --- | --- | --- |
| Wait for a quiet host (another session's build and test containers) | 09:28–09:49 | done; S0 started only with no build and no container other than two idle etcd containers |
| Datasets (8 G1 cells, seed 1518) and traces (trace seed 1518, tool defaults) | 11 min | done |
| Pristine data: every arm that each block needs, on the 8 datasets (7 arms on 10k sparse-d4 and 100k sparse-d4 and hub; G1 and K arms on the others) | 6.5 min | done |
| D7: round trip of the trivial request, own Bolt client against Neo4j's official Java driver | 1 min | done |
| Dispatcher study (`--dispatch-spin-us`) | 3 min | done |
| Rate calibration: 35 ramps (G1 24, K 3, G2 4, G3 4) | 10:19–12:41 | done (G3 rerun after a fix, below) |
| PostgreSQL memory maps under load | 1 min | done |
| Flush check (`sudo fs_usage`, PLAN 5.6) | — | **not run**: it needs the maintainer |
| S1 (smoke windows), freeze, S2–S6 | — | not run, not authorized |

The tools ran from the merged revision 21c0cd4 plus the changes in this pull request. Environment:
[`data/environment.txt`](data/environment.txt). Host watch, once a minute during the ramps: no
foreign container, no build except one of this campaign's own tool builds at 11:49 (during a G3 ramp
that was rerun anyway). Swap use did not grow (703 MB before, 695 MB after). The two idle etcd
containers `knotrel-test-etcd` and `knotrel-test-etcd-auth` belong to other work and ran throughout.

### How a ramp works

`scripts/xcomp_calibrate.py ramp` starts one stack per arm and dataset. It runs the plan's warm-up,
a closed-loop read stage of 16 clients (its throughput sets the first rate), then each mix in
10 s open-loop steps: halving until a step holds, then ×1.4 until one fails, then one step in
between. A step **holds** when at least 99 % of offered requests succeed, none is unsent or timed
out, the median latency of the last 3 s is not above 3× that of the first 3 s (+10 ms), and the
load tool is not CLIENT_LIMITED. Each step starts from the pristine state (every stage is rewound).
The estimates are therefore within about ×1.18 of the saturation point.

## Findings

### 1. Tools: three defects found and fixed

1. **Rewind after unsent updates (affects formal runs).** When an update could not be sent
   (256 requests in flight), later updates on the same edge still went out and failed as
   `mismatch`; the rewind then took the edge's start state from the wrong operation and left the
   graph off its pristine state. Fixed in `xcomp load`: the dispatcher skips the later updates of
   an edge whose update was not sent (as the writer lanes already did after a failed update), and
   the rewind takes each edge's start state from the trace. In formal runs this would have hit MH,
   which runs slower arms past saturation: a `mismatch` makes the observation NOT_EQUIVALENT.
   Regression test added.
2. **Default dispatcher setting.** See finding 2.
3. **`--skip-final` with G3 markers** (new in this pull request, used only by calibration): the
   marker edge was reset before the final catch-up, which toggled it back. The first G3 ramps
   failed or alternated and were rerun; their outputs are kept as `superseded-marker-bug-*`.

Path confinement also refused the campaign directory when the tools run from a worktree; the runs
set `LIFECYCLE_QUALIFICATION_ROOTS` to the evidence root. The first ramp, run with the old
dispatcher setting, and one interrupted ramp are kept as `superseded-*`.

### 2. Client limits: the dispatcher's default must change

Send lateness (intended to actual dispatch) on K-CF-M, 100k sparse-d4, W1
([`data/dispatcher.json`](data/dispatcher.json)):

| Rate (/s) | spin 0 µs | spin 2 000 µs (current default) | spin 10 000 µs | full yield (1 000 000 µs) |
| --- | --- | --- | --- | --- |
| 300 | p99 6 235 µs, 0.03 cores | p99 5 971 µs, 0.18 cores | p99 250 µs, 0.82 cores | p99 25 µs, 0.96 cores |
| 1 000 | p99 1 125 µs | p99 363 µs | p99 8 µs | p99 7 µs, 1.00 cores |
| 3 000 | p99 1 µs | p99 16 µs | p99 37 µs | p99 16 µs, 1.01 cores |
| 10 000 | p99 1 µs | p99 23 µs | p99 21 µs | p99 21 µs, 1.04 cores |

- With the current default, every open-loop stage at about 500/s or less is CLIENT_LIMITED (the
  rule is p99 above 1 ms). Many frozen rates will be that low (finding 3).
- Yielding for the whole interval keeps p99 at or below 25 µs at every rate. The load tool then
  uses about 1 core: under the 1.5-core limit, but it is one core taken from the 8 that the stack
  under test shares. The ramps used this setting.
- **Proposal for the freeze:** make full yield the default of `xcomp load`. Report the load tool's
  core use per stage, as the runner already does.
- **Remaining limit:** with full yield, steps still failed on send lateness, almost only with
  PostgreSQL: 27 of 135 open PG-CTE steps and 10 of 36 PG-CTE-U steps, against 5 of 155 for
  N4J-CY and 2 of 175 for K-CF-D. Example: PG-CTE on 10k at 412/s, p99 2.9 ms.
  - *Corrected in revision 2:* revision 1 said that PostgreSQL's backends took every core. With
    the corrected CPU accounting, PostgreSQL's late steps ran at 1.8–6.4 stack cores of 8, and its
    steps without lateness reached 3.9. Neo4j's late steps ran at 0.4–3.0 cores.
  - *Revision 3:* counting only the steps whose CPU is reliable (finding 9), PG-CTE's 21 late
    steps ran at 1.8–4.8 cores and PG-CTE-U's 8 at 1.9–5.5. The 8 unreliable late steps could
    be understated by at most 0.3–1.3 cores.
  - So core saturation does not explain the lateness, and S0 does not show the cause. One
    hypothesis, not tested: PostgreSQL's many backend processes waking together compete with the
    dispatcher thread for the 4 performance cores.
  - PostgreSQL stages near or past saturation (MH at `R_high`) will be flagged CLIENT_LIMITED. The
    protocol should say how such stages are reported. Decision for the maintainer.

### 3. Candidate open-loop rates

Saturation estimates (successful requests per second at the highest holding step) and the rates
that PLAN 8.1's rules give. Full table and per-step data:
[`data/rates-summary.json`](data/rates-summary.json), [`data/ramps.json`](data/ramps.json).

**G1** (K-CF-D, PG-CTE, N4J-CY; W1 = M1 and MH, W2 = M2, W3 = M3):

| Cell | K-CF-D W1 / W2 / W3 | PG-CTE W1 / W2 / W3 | N4J-CY W1 / W2 / W3 | R_low W1 | R_high | R_low W2 | R_low_u |
| --- | --- | --- | --- | --- | --- | --- | --- |
| sparse-d4 10k | 8 283 / 1 128 / 455 | 341 / 749 / 753 | 14 192 / 1 714 / 636 | 170 | 11 354 | 374 | 228 |
| sparse-d4 100k | 7 000 / 650 / 455 | 30 / 57 / 324 | 17 778 / 2 258 / 753 | 15 | 14 222 | 28 | 162 |
| sparse-d16 100k | 7 000 / 910 / 384 | 73 / 137 / 538 | 12 888 / 1 288 / 636 | 36 | 10 310 | 68 | 192 |
| ring 100k | 7 000 / 648 / 455 | 29 / 91 / 384 | 87 / 82 / 636 | 14 | 5 600 | 41 | 192 |
| hub 100k | 7 000 / 1 060 / 538 | 24 / 48 / 196 | 14 618 / 2 131 / 891 | 12 | 11 694 | 24 | 98 |
| fragmented 100k | 9 800 / 762 / 636 | 16 321 / 1 379 / 753 | 12 950 / 1 322 / 636 | 4 900 | 13 057 | 381 | 318 |
| sparse-d4 1M | 7 000 / 638 / 384 | none / none / none | 9 055 / 1 267 / 636 | — | 7 244 | — | — |
| hub 1M | 7 000 / 766 / 455 | none / none / none | 12 760 / 1 302 / 1 054 | — | 10 208 | — | — |

**K** (W2 only): R_low W2 = 303 (sparse-d4 100k), 324 (ring), 310 (hub); K-BFS-D saturates W2 at
606, 1 578 and 620.

**G2** (K-CF-M, PG-CTE-U): R_low W1 20 / 12, R_low W2 24 / 28, R_low_u 162 / 98, R_high 16 000
(sparse-d4 100k / hub 100k). K-CF-M did not saturate W1 at 20 000/s, the ramp's cap. Its R_high is a
lower bound.

**G3** (PGK-F, N4J-GDS; markers on): R_low W1 4 142, R_low W2 628 / 629 (sparse-d4 / hub 100k).
PGK-F saturates W1 at 8 283 and W2 at about 1 255; N4J-GDS at 15 575 / 11 826 and 1 557 / 1 399.

What this shows, for the maintainer:

- **PG-CTE at 1M answers no step without timeouts**, not even at 5/s. The long-distance queries
  exceed the 2 s timeout at any load, so "50 % of the lowest saturation" is undefined for the two
  1M cells. The protocol needs a rule for an arm with no holding rate: for example, rates from the
  other arms, with PG-CTE's timeouts as its result. Decision for the maintainer.
- **Very low R_low where PG-CTE saturates early.** In 100k cells R_low W1 is 12–36/s. A 20 s stage
  then has 240–720 requests, so its p99 is TAIL_LIMITED (fewer than 1 000 successes) for every
  arm, and per-class figures are thinner still. Options: longer M stages, or reporting p95 as the
  tail at those rates. Decision for the maintainer.
- **K-CF-D's W1 limit comes from writes.** At about 8 300/s, the 5 % of updates is about 415
  synced updates/s, which matches its W3 ceiling (about 410/s). The query path ran at 0.3–0.6
  stack cores. This is the flush bound that PLAN 8.1 expected.
- **N4J-CY on the ring fills its heap.** The live heap reached 2 044 MB of 2 048 MB, with 5.8 s of
  GC pauses in one ramp, which explains its 87/s. This is a Neo4j result, not a tool problem;
  the frozen configuration (2 GB heap, PLAN 5.4) applies.

### 4. Decision D7: the load tool's own Bolt client stays

Median of three alternating runs of 20 000 sequential `RETURN 1` auto-commit transactions after
2 000 warm-up calls, on N4J-CY with 10k sparse-d4 ([`data/d7-round-trips.json`](data/d7-round-trips.json)):

| Client | Median of the three runs' medians (runs) | p99 (runs) |
| --- | --- | --- |
| `xcomp` Bolt client | 68 µs (98, 61, 68) | 436, 96, 141 µs |
| Neo4j Java driver 6.3.0 (from Neo4j's `lib/`) | 113 µs (113, 114, 113) | 507, 306, 344 µs |

Ratio 0.60. The gate (PLAN 13 step 2) moves to the official driver above 1.20, so the load tool's
client stays. For reference: PostgreSQL `SELECT 1` 31 µs, Knotrel `GET /v1/info` 24 µs.

### 5. PostgreSQL memory total: the current method over-counts

During a closed-loop stage on 1M sparse-d4, a busy backend's memory map shows
([`data/pg-memory-vmmap-excerpt.txt`](data/pg-memory-vmmap-excerpt.txt)):

- footprint 214 MB, of which 128 MB is the shared-buffer segment (`VM_ALLOCATE`, 2.1 GB virtual,
  resident and dirty) and about 80 MB the backend's own allocations;
- so `phys_footprint` counts the shared pages that each backend has touched, and a sum of
  footprints counts those pages once per backend.

The current method (`shared_memory_size` + sum of footprints) therefore over-counts twice:
the whole 2.1 GB segment, touched or not, plus its touched pages again in every process. In the
ramps it put five PostgreSQL cells above the 6 GB budget, up to 12.7 GB on 1M hub. That is
impossible on this 16 GB host without swapping, and swap did not grow
([`data/memory-summary.json`](data/memory-summary.json)). As it stands, formal PostgreSQL
observations would be wrongly marked EXCEEDS_BUDGET.

Candidate methods, for the maintainer's decision before the freeze:

- (a) sum over processes of (footprint − resident part of the shared segment), plus the largest
  resident part of the shared segment in any process. It needs `vmmap` per process, which takes
  about 0.3 s each, so it would run at a slower cadence, such as every 5 s for the busiest
  backends, next to the 200 ms CPU samples.
- (b) keep the sum of footprints, label it an upper bound, and do not apply the 6 GB stop rule to
  it.

### 6. Neo4j heap: now reported

The runner now reads the unified GC log of each Neo4j run: the largest heap in use before a pause,
the largest live set after one, the committed heap, and the pauses. The GC files copied from the
pristine data are set aside first, so that only the current run is counted. Neo4j's heap peaked at
about 1.3 GB in use (N4J-CY) and 1.7 GB (N4J-GDS), with live sets of 84–282 MB, except on the ring
(above). Stack totals for Neo4j were 2.8–3.1 GB, below the budget.

### 7. G3 stale bound: what the calibration shows

The oracle checked every holding G3 step with four bounds for a stale answer
([`data/g3-stale-bound.json`](data/g3-stale-bound.json)). The literal rule of PLAN 10.4 uses the
stage's largest marker lag.

| | PGK-F (10 steps) | N4J-GDS (11 steps) |
| --- | --- | --- |
| Largest marker lag per step | 51–65 ms | 91–192 ms |
| Wrong answers, literal rule | 0 | 15, in one step (hub, W1 at 11 826/s) |
| Wrong answers, fixed 100 ms | 0 | 37–286 in 5 W1 steps |
| Wrong answers, fixed 250 ms or 1 s | 0 | 0 |
| Stale answers (all rules) | 5–136 per step | 10–1 009 per step |

With the literal rule, that N4J-GDS cell would be NOT_EQUIVALENT because the 200 ms marker
schedule saw a smaller lag than the derived side had at another moment. Every answer was equal to
some acknowledged state within 250 ms. The decision stays open; this table is its evidence.

### 8. Logging and disk

- **Knotrel logs every request at INFO by default.** That is 3.6 million lines, about 1.5 GB, in one
  100k G2 ramp, and about 19 GB over the tranche. PostgreSQL logs no statements by default
  (`log_statement` is `none`), and Neo4j Community has no query log, which is an Enterprise
  feature. The Knotrel arms therefore write a log line per request inside the measured interval,
  and the other systems do not. Setting Knotrel's log level to `warn` for the measured arms is a
  configuration point for the review before the freeze. Nothing was changed here.
- **Disk.** The tranche wrote 31 GB:
  - raw calibration output 22 GB, mostly the Knotrel logs above (request records 2.1 GB);
  - pristine data 6.4 GB;
  - traces 1.4 GB (8 × 186 MB, above the plan's 1 GB estimate);
  - datasets 0.3 GB.

  Free space went from 60 GB to 41 GB, so the 20 GB floor was never near. With the Knotrel log
  level unchanged and full retention, the formal windows would need more disk than planned.

### 9. CPU accounting (revision 2)

The runner computed a stage's CPU as the difference between the first and last samples, over
the processes present in both. A process that starts or exits inside the stage lost its CPU.

- **Affected:** PostgreSQL backends, which are replaced during a stage. In 37 of 701 steps (PG-CTE
  29, PG-CTE-U 8) the stack cores differ by more than 5 % once recomputed. Examples:
  - PG-CTE closed stages at 1M: published 0.003–0.004 cores, recomputed 6.9–7.4;
  - PG-CTE, hub 100k, W1 at 28/s: 0.10 → 2.6 cores.
- **The load tool:** its published 0.000 cores in 8 PostgreSQL steps, where its process was
  missing from a stage's first sample, are about 0.97 recomputed.
- **Not affected:** Knotrel and Neo4j, whose stacks are one process: differences of at most 0.002
  cores.
- **Unchanged:** the rates and the hold decisions. The hold rule uses the load tool's cores, and no
  recomputed value reaches its 1.5-core limit. The dispatcher study is unchanged.
- **Fix:** the runner now sums each process's increase interval by interval, so a process that
  exits keeps what it accrued up to its last sample. Only its CPU after that sample (at most
  200 ms of activity) is missed. Regression test in `scripts/tests/test_xcomp_runner.py`.
- **Recomputed figures,** published and corrected per step:
  [`data/cpu-revision.json`](data/cpu-revision.json), produced by
  `scripts/xcomp_s0_cpu_revision.py` from the samples and stage windows that S0 recorded. No
  figure needed to be withdrawn: every step could be recomputed.
- **The raw `resources.json` and `steps.jsonl` in the evidence keep the published (wrong) values.**
  This file and `data/cpu-revision.json` are the correction.
- **What cannot be recovered (revision 3).** A process that exits inside a stage loses the CPU it
  used after its last 200 ms sample. A PostgreSQL backend is single-threaded, so each exit
  understates the stage by at most one core for one sampling interval.
  - **Unreliable: 34 steps**, all PostgreSQL (PG-CTE and PG-CTE-U, 100k and 1M cells). In each,
    this bound could change the stack cores by more than max(0.05 cores, 5 %). They are marked
    `unreliable` in `data/cpu-revision.json`, with the number of exits and the bound in
    CPU-seconds.
  - Most of these steps show 62–64 exits: that matches the load tool's 64 connections closing at
    the end of the stage, when their backends are probably idle. The bound is therefore a worst
    case, but the data cannot show the true value.
  - In those steps the recomputed stack cores are a lower bound. No rate, hold decision or other
    finding depends on them.
  - **Also unreliable:** every CPU figure in the `superseded-*` calibration directories. They were
    not recomputed: they were superseded for other reasons, and the report uses none of them.

## Open decisions (none was taken here)

1. G3 stale bound (finding 7).
2. The six deviations in TOOLING.md: S0 changes none of them.
   - D7 confirms deviation 2 (the own Bolt client).
   - The rewind (deviation 3) needed the fix of finding 1.
3. New from S0:
   - the dispatcher default (finding 2);
   - how CLIENT_LIMITED stages past saturation are reported (finding 2);
   - the rate rule for an arm with no holding rate, and stage length at very low rates
     (finding 3);
   - the PostgreSQL memory method (finding 5);
   - Knotrel's log level (finding 8).
4. Retention: everything was kept (`all`). The `plan` option was not used.

## Evidence

Raw output stays on the host under `evidence/ext-connectivity-v1.7.0/s0-2026-12-19/`:

- `datasets/`, `traces/` (SHA-256 in [`data/inputs.sha256`](data/inputs.sha256));
- `pristine/`;
- `calibration/` (one directory per ramp, with steps, records, samples and logs; `superseded-*` kept);
- `logs/`;
- the driver scripts ([`data/s0.sh`](data/s0.sh), [`data/s0-g3.sh`](data/s0-g3.sh)).

Nothing was deleted. The directory `work/` (0.5 GB) is the last stack's regenerable copy.
