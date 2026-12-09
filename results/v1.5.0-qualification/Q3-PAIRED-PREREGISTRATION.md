# v1.5.0 qualification: paired Q3 window, pre-registration

This document is committed and pushed before any collection. It is not changed after the
window starts.

The maintainer authorized this window on 2026-12-09 (knotrel#189, relayed by the release
session). It is one extra window beyond the campaign's 4.0 h cap, for Q3 only.

## Purpose

Q3 failed in window 2. The candidate kept 47.3 % of its unloaded feeder rate at 16 query
clients, against a rule of 50 %. That run had no v1.4.0 arm at the Q3 load. The 61.4 % for
v1.4.0 comes from the previous campaign, the v1.4.0 qualification, in a different session.

This window measures **v1.4.0 and the candidate in the same session, under the same
conditions, in interleaved pairs** at the Q3 load levels.

- It is an **added result**. The original Q3 FAIL stays in the report, unchanged.
- The disposition of Q3 is the maintainer's, with both results in front of them.

## What is compared

| Side | Version | Binary (SHA-256, campaign `binaries-sha256.txt`) |
| --- | --- | --- |
| A, candidate | knotrel `5a2d7fd7478a2f15f7abeb181abbe3b54f585344` | `targets/cand-server/release/knotrel-server` `eeef82f7…0b35f60` |
| B, reference | knotrel v1.4.0, `b9f8bb60f3d48b9fe734490b0ae6ec1feca9e429` | `targets/ref-server/release/knotrel-server` `10c03853…7e547880` |
| Both sides | feeder and load tool, built at the candidate | `targets/feeder/release/knotrel-pg-feeder` `3d5c81f8…66072c50d`, `targets/feeder/release/examples/load` `b33b5402…d553cabc` |

- **Binaries.** These are the binaries of the attempt 3 campaign
  `evidence/v1.5.0-qualification-attempt3-5a2d7fd-b23a852` (freeze `b23a852`), unchanged.
  The script checks every hash before it starts.
- **The servers are the only difference between the sides.** The same feeder and load tool
  serve both, as they did for the v1.4.0 arm in window 2.
  - PLAN §5 says the feeder is "built per arm". In practice the campaign builds one feeder,
    at the candidate (`prepare_v150q.sh`).
  - `integrations/*/src` has no change between v1.4.0 and the candidate. The feeder's own
    `Cargo.lock` moves only `serde_json` (PLAN §3, E7).
- **PostgreSQL.** The pinned PostgreSQL 18 image of the campaign:
  `postgres:18.7-alpine@sha256:ff64c9e3…876738ff`, with one container for the whole window.
  It is started and removed as in `run_q.sh`.
- **Cells.** The load tool's Q3 cells, with its defaults:
  - `L2 G100k C=0`, `L2 G100k C=16` and `L2 G100k C=64`;
  - backlog 100 000 changes, `compact-bfs`, 60 s window;
  - one observation each.
  The metric is `events_per_sec`, the field Q3 uses (`evaluate_v100q_q.py`).

## Schedule

- **12 pairs.** Each pair is one invocation of the load tool per side. Each invocation runs
  the three cells in the tool's order: C=0, then C=16, then C=64.
- **ABBA order.**
  - The candidate goes first in odd pairs: A B, B A, A B, B A, and so on.
  - Each version goes first in 6 pairs. Both see the same drift.
- **Fixed in advance.** No pair is added, removed or reordered after the window starts.
- **Runner.** `scripts/run_v150q_q3pair.py`. It is the frozen block Q runner
  (`run_v100q_q.QRunner`, from the campaign's own checkout), with only these cells and this
  schedule.
- **Failures.** The runner keeps its frozen failure handling: an observation lost to an
  infrastructure failure, as its closed evidence list classifies it, is rerun once. That is
  part of the runner, recorded in `failures.jsonl`, and reported. Nothing else is rerun.
- **Smoke run first, excluded from the analysis.** A one-pair smoke run
  (`run_q3pair_v150q.sh CAMP q3pair-smoke 1`) precedes the window. It only checks that the
  tooling and the v1.4.0 server run the L2 cells. Its figures are kept in
  `CAMP/q3pair-smoke`, reported as preparatory, and not used in any result. This document is
  committed before the smoke run, so the smoke run cannot influence the rule below.

## Maximum duration

- **The window lasts at most 60 minutes**, from its start (`window.json`) to the end of its
  last step. That includes Docker and PostgreSQL start and stop.
- **The runner's own cap is 2 700 s (45 min).** It starts no observation after that.
- **The expected duration is about 30–35 minutes.** In window 2, an L2 cell took about 22 s,
  and a three-cell invocation is about 70 s with server start.
- **If the window goes over 60 minutes, it stops and is reported, with no rerun.** The script
  exits 7. So does any observation the cap leaves out: the run is then INCOMPLETE.

## Host conditions

These are the same preflight checks as the campaign windows (`run_window_v150q.sh`), with two
checks made stricter. They run in `results/v1.5.0-qualification/run_q3pair_v150q.sh`.

1. AC power; at least 25 GB free; every campaign binary unchanged.
2. No cargo, rustc, docker build, benchmark collector, knotrel server or feeder process
   (`preflight-processes.txt`).
3. **No running container (stricter):** a running container fails the preflight.
4. **1-minute load average below 3, waiting at most 20 minutes (stricter):** if it is still
   at 3 or above after 20 minutes, the preflight fails. The windows started anyway after 20
   minutes.
5. Thermal level Great or OK, waiting at most 15 minutes. Otherwise the preflight fails.
6. `vm_stat`, `vm.swapusage`, `pmset` and `uptime` are recorded before and after
   (`host-before.txt`, `host-after.txt`). The swap already in use at the start is recorded.
7. **A15 rule after the window.**
   - A swap-out, or growth of swap used, makes the window NONCONFORMING (exit 5).
   - Swap-ins are recorded with their size, and flagged above 1 MB.
8. No host restart, as in every window of this campaign (A2).

**A preflight failure stops before any measurement and is reported, with no rerun.**

## Evaluation rule

Evaluator: `scripts/evaluate_v150q_q3pair.py`.

1. **Per pair and per version.**
   - `events_per_sec` at C=0, C=16 and C=64.
   - The share kept at C=16 and at C=64, against the same version's C=0 in the same pair.
2. **Primary result: C=16 between the versions.** This is the plan's paired rule for
   throughput (PLAN §4.4, as for V2, G, M1F, D-reg and C1a).
   - Per pair: the change `100 × (cand / ref − 1)` in events/s, and the log ratio
     `ln(ref / cand)`. A positive log ratio means the candidate is slower.
   - Median of the 12 log ratios, with the interval `[r(3), r(10)]` (coverage 96.14 %).
   - Threshold m = 10 %:
     - **PASS:** `r(10)` ≤ `ln(1.1)`;
     - **REGRESSION:** `r(3)` > `ln(1.1)`;
     - **INCONCLUSIVE:** otherwise.
   - The interval and the class are defined only for 12 complete pairs. With fewer, the
     result is **INCOMPLETE**: the per-pair changes and their median are reported, with no
     interval and no class.
3. **Descriptive.**
   - The same paired statistic at C=0 and at C=64.
   - Q3's absolute rule (C=16 ≥ 50 % and C=64 ≥ 25 % of C=0), for each version:
     - on the medians over the pairs, as `evaluate_v100q_q.py` computes it;
     - as a count of the pairs that meet it.
4. **What this window does not change.**
   - Q3's absolute rule and the window 2 FAIL stand as recorded.
   - The paired class says whether the candidate's feeder rate under 16 query clients is
     lower than v1.4.0's in the same session, by the plan's 10 % throughput threshold.
   - The disposition of Q3 remains the maintainer's.

## Outputs

- **Raw.** `CAMP/q3pair/`: the window record, the host readings, `swap-activity.json`, the
  runner's `Q/` (`run.json`, `steps.jsonl`, `failures.jsonl`, `round{n}-{side}/results.jsonl`)
  and the scripts as run, with their SHA-256 and this commit.
- **In this repository.** `analysis/q3pair-evaluation.json` and `analysis/q3pair-swap-activity.json`.
- **Results.** A section in REPORT.md, and the Q3 row of DECISION.md, which gives both
  results side by side.
