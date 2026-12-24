# Freeze package for the maintainer (#15, A10), 2026-12-20

Status: **prepared, not frozen.** Approved condition A10 asks for these items before the final
freeze: the results of the S1 checks, the final configurations, the time budget and the disk space
needed. The formal measurements (S2–S6) wait for the maintainer's approval. This package also
lists the decisions still open, each with a recommendation.

**Revision (2026-12-20, after the maintainer's answer).** The maintainer approved D-CHK, D-PG1M,
D-P95, D-AMZ and the `.noindex` directory with conditions (protocol r5,
[`REVISION-r5.md`](../REVISION-r5.md)). Section 5 below is superseded by
[`DISK-2026-12-20.md`](DISK-2026-12-20.md), which corrects three of its figures:
- the formal output is about 25–30 GB, not 20 GB;
- the transient space is under 1 GB, not 8 GB;
- the 12 GB of S0 data on the host are the S0 inputs, with no other copy, not an archived copy
  that could be removed.

The text below is unchanged.

Sources:
- S1 session A of 2026-12-19, summarized here; its raw evidence is on the host;
- the night run of 2026-12-20 ([NIGHT-2026-12-20.md](NIGHT-2026-12-20.md));
- the r4 import ([R4-IMPORT.md](R4-IMPORT.md));
- [PLAN.md](../PLAN.md) (r4, with section 22).

## 1. Blockers before the freeze

Neither can be decided by a rule already approved.

1. **Checker fix (night finding 5).**
   - The oracle's open-loop check compares two states:
     - the acknowledged updates before the send;
     - the updates sent before the response.
   - That is not sound when two updates in flight during one query can produce an intermediate
     state that differs from both. It happened three times on snap-webgoogle in MH:
     - the r4 restore rule cut and re-linked one edge within milliseconds;
     - the store answered correctly from the state between the two updates;
     - the checker counted the answer as wrong, making the observation NOT_EQUIVALENT.
   - The same can happen with a cut and a link on different lanes, on any dataset.
   - **Recommendation:** implement the linearization-based rule:
     - an answer is wrong only if no state made of the acknowledged prefix plus a prefix of each
       lane's in-flight updates gives it;
     - otherwise the answer is ambiguous;
     - apply the same rule in the independent Python cross-check;
     - test it on the three recorded cases;
     - re-evaluate the night's observation by an explicit revision.

   **This changes a rule, so it needs the maintainer's approval.** PLAN 10.3 defines the two-state
   check and already says it is "necessary, not sufficient":
   - connectivity is not monotone, so an intermediate state can differ from both;
   - every unexplained `wrong_answer` is investigated and disclosed.

   Under 10.3 as written, the three answers count as `wrong_answer` and the observation stays
   NOT_EQUIVALENT. They are now investigated and explained: each one matches the state between the
   cut and the restore. The amendment would make that explanation part of the check, applied the
   same way to every arm, instead of a manual investigation of each case.
2. **Background activity of macOS (night findings 1 and 6).**
   - The interference gate (more than 0.5 external cores over 10 s, unchanged) made 9 of 10
     attempts of the G1, G3 and R4 smoke windows INVALID, and 5 of their repeats too.
   - In a formal window, those units would be missing rounds.
   - **Recommendation:**
     - put the formal campaign directory under a `*.noindex` path, which Spotlight skips (verified
       on this host); this needs no code change;
     - the maintainer sets a static wallpaper;
     - after the reboot that precedes each session, wait for XProtect and mobileassetd to finish
       their first scans;
     - then run one G1 smoke window to measure the INVALID rate again before the freeze.
   - The gate's threshold stays as approved.

## 2. Results of the S1 checks

| Check | Result | Status / decision |
| --- | --- | --- |
| S1-1 dispatcher at low rates | session A: pass for K-CF-D, K-BFS-D, K-CF-M, PGK-F, N4J-CY. N4J-GDS: 1 of 24 steps client-limited. PostgreSQL: late at 24–100/s | the lower-bound rule (A3) for client-limited cells |
| S1-2 cause of PostgreSQL's late sends | not found (session A). Night: the dispatcher's thread QoS changes nothing | **decided by the approved rule:** `--dispatch-qos default` for every arm. PostgreSQL cells with late sends are CLIENT_LIMITED, reported as lower bounds, outside ratios. |
| S1-3 PostgreSQL memory method | session A: **FAIL** (the region API reports the whole shared object for every process) | the upper bound is reported. Budget compliance is `UNRESOLVED` above the budget (A4). |
| Host-anonymous memory method (approved 2026-12-19) | night: **FAIL**. Repeatability passes; background noise and Knotrel comparability fail. | **decided by the approved rule:** not adopted. Descriptive figures only. |
| S1-4 logging A/B | night: `info` costs 15.7 % of R16 throughput, +15 % p50, +30 % p99, 0.7 GB per 20 s R16 stage | `warn` stays (A6). The cost is published. |
| S1-5 stage L | night: pass (drain measured, 0 wrong among 248 796 answers, partial batches accepted) | — |
| S1-6 compression | night: raw records compress about 2.8× (zstd) | used in section 5 |
| S1-7 G3 batch path | night: U-B16, U-B256 and final checks pass for PGK-F on both systems. Links-only and cuts-only batches and the `EXPLAIN` of the batch INSERT were not run. | about 15 min, unattended, before the freeze |
| S1-8 p95 sample at 100k | computed from S0: per-class p95 is TAIL_LIMITED in almost every 100k cell | decision D-P95 |
| S1-9 smoke windows | night: G1 hub 1M, G3 hub 100k and R4-S4 web-Google all COMPLETE and CONFORMING. Warm-up adequate where assessable (1.1–4 %). Rewind and checks take 42–54 s per observation at 1M. Run order as designed. | the window length projects above 72 min (section 4); blockers 1 and 2 |
| S1-10 flush check | **not run**: needs `sudo` with the maintainer | about 16 min with the maintainer |
| R4-S1 import, R4-S2 traces | pass (R4-IMPORT.md); rebuilt identically twice from the downloads | — |
| R4-S3 rate calibration | night: done (NIGHT, section e) | the rates of NIGHT section e are the candidates |
| R4-S4 smoke on web-Google | night: done; 3 correct answers flagged by the two-state check (NOT_EQUIVALENT under 10.3 as written), and PG-CTE's overload failure | blockers 1, D-PG1M |

## 3. Final configurations (candidates)

- **Product configuration files:** `results/ext-connectivity-v1.7.0/config/`, unchanged since r3
  (#130, `2b575769`), git tree `3a1231f3ea77b043da887f85a9ce116a22624408`. The SHA-256 of each
  file is in `night/SPECS.sha256` and in the freeze record to come.
- **Load tool settings, one value for every system:**
  - `--dispatch-spin-us 1000000` (full yield, r3 A2);
  - `--dispatch-qos default` (S1-2 above);
  - 2 s client deadline, retries as in TOOLING.
- **Knotrel:** `RUST_LOG=warn` (A6).
- **Retention:** `all`, every raw record kept and compressed with zstd (A7).
- **G3 stale bound:** 1 s, with 250 ms and the literal rule as sensitivity (A1).
- **Open-loop rates:**
  - generated datasets: S0 rates-summary (PLAN 8.1 with the r3 rule for 1M cells);
  - the three SNAP graphs: NIGHT section e.
- **Window specifications:** generated at the freeze from the approved matrix (PLAN 11) and the
  seed. The smoke specifications are in `specs/` on the host.
- **Products:** as frozen for S0 (PREFREEZE section 2): Knotrel 1.7.0, PostgreSQL 18.7, Neo4j
  Community 2026.11.0 with GDS, Temurin 21.0.13.1.

## 4. Time budget

From the hub-1M G1 smoke:

| Item | Measured |
| --- | --- |
| observation length: K-CF-D, PG-CTE with PG-BFS, N4J-CY | 2.78, 3.98, 3.03 min |
| gap between observations (untimed oracle checks and restore) | 42–54 s |
| window start (preflight, host records, sampler start) | about 2 min |

- **G1 window projection:**
  - 6 rounds × 9.79 min = 58.7 min of observations;
  - 18 gaps, about 15 min;
  - start, 2 min;
  - total **75.6 min**, above the 72-minute threshold of PLAN 14.
- **The approved fallback applies:** the G1 open-loop stages last 15 s instead of 20 s. That saves
  about 6.5 min per window, giving **about 69 min**. It leaves about 6 minutes of the 75-minute cap
  for INVALID repeats: one repeat of a PG-CTE observation takes 4.7 min with its gap.
- **G3 windows** (4 observations): about 14 min of observations and gaps, well inside the plan's
  40 min.

| Block | Windows | Planned host time with overhead (PLAN 14) | Smoke projection |
| --- | --- | --- | --- |
| G1 | 8 | 11.2 h | about 69 min plus about 15 min overhead per window: about 11.2 h, no margin for repeats |
| G1-R (r4) | 3 | 4.2 h | web-Google observations: 2.76, 4.07, 3.02 min. The same as G1. |
| K, G2 | 4 | 3.9 h | not re-measured |
| G3 | 4 | 3.7 h | about 1.2 h by the smoke (shorter windows) |
| I | 3 | 3.8 h | not re-measured |
| **Formal total** | **22** | **≈ 26.8 h** (≈ 29.6 h with both spares) | under the 30 h cap; G3 is shorter, G1 is at its limit |

The formal total stays under the 30 h cap (R4-3). The risk is in each G1 window: two INVALID
repeats exceed the 75-minute cap. Blocker 2 is therefore also a budget matter.

## 5. Disk space

| Item | Size |
| --- | --- |
| free on the volume, 2026-12-20 03:45 | 41 GB (start threshold 35 GB, floor 20 GB) |
| G1 smoke window at 1M (6 observations, compressed records and exports) | 811 MB, about 135 MB per observation |
| R4-S4 window (5 observations) | 608 MB |
| G3 smoke window (4 observations) | 272 MB |
| projected formal output, compressed | about 20 GB: 8 G1 windows ≈ 10 GB, G1-R ≈ 6.5 GB, G3 ≈ 1 GB, K, G2 and I ≈ 3 GB |
| transient per window (PostgreSQL WAL, Neo4j logs, work copies) | up to about 8 GB, freed after each window |

Starting at 41 GB with about 28 GB of growth, the last sessions would fall below the 35 GB start
threshold. **Recommendation:**
- archive closed windows between sessions (AGENTS.md cycle);
- with the maintainer's confirmation, delete the local copy of the verified S0 archive (12 GB on
  the host);
- with the maintainer's confirmation, compress the two `info` logs of S1-4 with zstd (2.6 GB).

Nothing is deleted without that confirmation.

## 6. Decisions open, with recommendations

| # | Question | Options | Recommendation |
| --- | --- | --- | --- |
| D-P95 | 100k cells: per-class p95 lacks samples (S1-8) | (a) descriptive per-class tails, TAIL_LIMITED under the r3 rule; (b) 40 s M stages at 100k | **(a).** Option (b) adds about 26 min per 100k G1 window. That takes windows to about 95 min, above the 75-minute cap, and a window may not be split (PLAN 14). It would also add about 2.2 h, above the 30 h cap with spares. A5 asked to keep the 20 s stages. |
| D-PG1M | PG-CTE where it holds no rate (hub and sparse-d4 1M, roadNet-PA, web-Google) | (a) as approved: same offered load, report timeouts, success rate and correct throughput; (b) (a) plus a load-tool fix: on the 2 s deadline, cancel the PostgreSQL statement (`cancel_token`) and keep the connection, instead of abandoning it; (c) closed-loop stages only for PG-CTE in those cells (a protocol change) | **(b).** Today, abandoned backends pile up: 11 192 "too many clients" refusals, about 14 GB of stack memory, and one FAILED observation (night finding 2). That is client-side work no production client would cause, and it risks swap, which stops the whole window (A15). Cancelling on the deadline is what drivers do with a query timeout. It applies to every system whose protocol supports it (Bolt `RESET` for Neo4j), with one rule for all. A short re-smoke checks it. |
| D-AMZ | snap-amazon: almost no Q− under the approved restore rule (R4-IMPORT) | (a) keep the rule; publish each graph's class shares; Q− cells of Amazon reported as insufficient sample; (b) change the churn rule | **(a).** Changing the rule invalidates the frozen traces and R4-S2, and needs a new revision. |
| D-QOS | dispatcher QoS | — | decided by the approved rule: `default` |
| D-MEM | host-anonymous memory | — | decided by the approved rule: not adopted; PostgreSQL compliance `UNRESOLVED` |
| D-BG | background activity (blocker 2) | see section 1 | `.noindex` campaign path; static wallpaper; settle after the reboot; one re-smoke |
| D-CHK | checker (blocker 1): amend PLAN 10.3 | (a) keep 10.3; investigate every flagged answer by hand, as tonight; (b) amend 10.3 with the linearization rule, applied in the oracle and the Python cross-check | **(b)**, with tests on the three recorded cases. Under (a), any arm can lose observations to correct answers at high rates. |
| D-FLUSH | S1-10 flush check | — | one 16-minute slot with the maintainer at the keyboard |

## 7. Proposed path to the freeze

1. If D-CHK and D-PG1M are approved: a protocol amendment of 10.3, and PRs with tests for the
   checker, the PostgreSQL deadline cancel and the S1-7 remainder. They use no measurement windows.
2. One short session with the maintainer:
   - the flush check (16 min);
   - one G1 smoke window from a `.noindex` campaign directory, with PG-CTE on hub 1M;
   - re-evaluation of the R4-S4 K-CF-D observation with the fixed checker.
3. The freeze record `FREEZE.json`, then the formal sessions, at the maintainer's approval.
