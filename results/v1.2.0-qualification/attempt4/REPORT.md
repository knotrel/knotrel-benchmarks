# v1.2.0 release qualification, attempt 4: report (knotrel#182)

**Outcome: 96c0689 is not complete against v1.1.0. The session stopped on the plan's disk
condition before K2 and B4, so those seven cells are `NOT_RUN`. Among the cells that ran,
no deciding item is REGRESSION. One deciding item is FAIL: Q3 with K=4 at C=16, 48.9 %
against a 50 % rule. The release decision stays with #182.**

- **Attempt 3's seven REGRESSION items:**
  - none is REGRESSION on 96c0689;
  - two are PASS: the K3 S2 p99 tails, now 42–52 % *faster* than v1.1.0;
  - three are INCONCLUSIVE: K3 long single-thread p50;
  - one is TIMER_LIMITED: K1 churn-blocks 10⁵, [+4.9, +6.9] %;
  - one was not run: K2 d4 10⁶ (table below).
- **B4: not run.** The session stopped before B4 on the disk condition, so B4 has no class
  again. The provenance fix itself works: the frozen preparation's B4 analyzer smoke
  accepted `probes_rev` `ce9cf8b2` (not dirty), recorded by probes built with the frozen
  procedure, and the pre-freeze smoke accepted `90c5aec7`. What attempt 3 lacked is now
  checked, but no B4 measurement exists for 96c0689.
- **K2 (six cells): not run**, for the same reason.
- **Q3 with K=4: FAIL** at C=16: 48.9 % against the 50 % rule; C=64 52.4 %, PASS. It was
  PASS on 24c2602 (58.4 % / 62.3 %). The default mode is PASS for the first time: 60.2 % / 47.7 %.
- **M1 PASS:** at most 72.4 KiB of scratch kept per thread, against the 256 KiB cap; at
  most 3 allocations per thread after the first 100 short queries, against a bound of 25.
- **M2 PASS:** RSS intervals within [−13.4, +2.1] %.
- **V1:**
  - `b64` is PASS at n = 24.
  - `b1` and `b256` are UNRESOLVED at n = 24, and PASS in the pre-authorized FU-V1 at
    n = 48.
  - The lifecycle cell is INCONCLUSIVE_DISCLOSED. It is accepted with disclosure, as the
    maintainer directed (section "V1 lifecycle disclosure").
- No tag and no publication follow from this report.

## Run

| | |
|---|---|
| Candidate | knotrel 96c0689: 24c2602 plus #215 (ramped round floor, one shared 2-bit mark array for the query scratch, `IdHasher` for the `Graph` ID map, `fixedbitset` moved to dev-dependencies) |
| Reference | v1.1.0 (57c35e8) |
| Freeze | knotrel-benchmarks ce9cf8b2 (`FREEZE.json`, #81), tooling 90c5aec7 (#80), matrix SHA-256 `481d8208…1e68`, 119 comparisons |
| Plan | knotrel `docs/releases/v1.2.0-qualification-plan.md` §15 (#216), approved by the maintainer 2026-11-29 with the 9.0 h cap and the §15.5 follow-ups |
| Session | single session, 2026-11-29, 00:31–03:56 UTC (3 h 24 min). `campaign: incomplete`, `end_cause: disk: less than 2 GB free`, checked before B4 |
| Cells | 59/66 ran: 56 `COMPLETE` with 24 pairs, plus V1, Q and Q-K4 `DELEGATED_DONE` (one attempt each, exit 0). 7 `NOT_RUN`: B4 and K2 ×6 |
| Host conformance | Swapins and Swapouts delta 0 (`analysis/swap-activity.json`); AC power; no thermal warning in any snapshot |
| Disk | 8.0 GiB free before the builds (threshold 8 GB), 6.0 GiB after preparation; campaign 2.1 GB. Below 2 GB before B4 |

### Disk stop

The session's own output during collection was about 13 MB, so the free space went outside the
campaign directory. The likely causes were not measured:
- the Docker VM disk image grew while the Q and Q-K4 collectors ran Postgres (about 27 min
  each). `Docker.raw` holds about 42 GB on disk and was last written during the run; a sparse
  image does not shrink by itself;
- the macOS update staging: the volume holds `com.apple.os.update-MSUPrepareUpdate`
  snapshots.

Plan §15.7 budgeted 2.2 GB per campaign and did not account for growth outside the campaign
directory. Under §14.11 (carried by §15.7) the remaining cells are `NOT_RUN`. There is no second
session (`second_session_cap_hours` 0), and `run_cf5.py` admits a second session only after a
stop at the cap. Nothing was re-run.

Analyses in `analysis/`:
- `cf5-analysis.json`: V2, K1, K3, K4, M1, M2;
- `v1-analysis.json`;
- `q-evaluation.json` and `q-k4-evaluation.json`;
- `summary.json` and `summary.md`;
- `status.json`, `record.json`, `swap-activity.json`;
- `fu-v1-analysis.json` and `fu-v1-swap-activity.json`: the follow-up.

There is no `b4-analysis.*`, because B4 did not run.

Raw evidence stays on the host, under
`evidence/v1.2.0-qualification-attempt4-96c0689-ce9cf8b/`.

Intervals are candidate against v1.1.0, as a % change of time (positive means slower), at
n = 24 with `[r(7), r(18)]` unless stated otherwise.

## Attempt 3's seven REGRESSION items, against v1.1.0 (§15.1)

| Item | 24c2602 (attempt 3) | 96c0689 (attempt 4) | Interval on 96c0689 |
|---|---|---|---|
| `K1-sustained-churn-blocks-v1-100000/workload_wall_ns` | REGRESSION [+26.1, +27.2] % | **TIMER_LIMITED** (median +5.5 %) | [+4.9, +6.9] % |
| `K2-d4-1000000/update_ns` | REGRESSION [+12.7, +13.4] % | **NOT_RUN** (disk stop) | — |
| `K3-l1-t1/latency_p50_ns` | REGRESSION [+17.3, +27.0] % | **INCONCLUSIVE** | [+1.9, +12.0] % |
| `K3-l2-t1/latency_p50_ns` | REGRESSION [+13.0, +31.9] % | **INCONCLUSIVE** | [−3.2, +10.9] % |
| `K3-l3-t1/latency_p50_ns` | REGRESSION [+16.2, +21.2] % | **INCONCLUSIVE** | [+1.6, +19.7] % |
| `K3-s2-t1/latency_p99_ns` | REGRESSION [+470.9, +499.3] % | **PASS** | [−49.8, −42.8] % |
| `K3-s2-t16/latency_p99_ns` | REGRESSION [+347.5, +461.1] % | **PASS** | [−52.3, −41.2] % |

Notes on the rows:
- **K1 churn-blocks 10⁵ (TIMER_LIMITED).** The class is not a pass. Its interval of +4.9 to
  +6.9 % lies inside the 10 % margin, but per-operation times are close to the calibrated
  measurement limit.
- **K3 L1 and L3 (INCONCLUSIVE).** Their intervals still reach above the 10 % margin.
- **K2 d4 10⁶.** The scratch A/B before the freeze measured +4–5 % on 10⁶ updates. That
  figure was indicative only; this report gives K2 no class.

## Deciding items, by outcome (plan §6.4, nothing pooled)

| Outcome | Count | Items |
|---|---|---|
| PASS | 80 | — |
| REGRESSION | 0 | — |
| FAIL | 1 | `Q-K4/Q3` |
| INCONCLUSIVE | 4 | `K3-l1-t1`, `K3-l2-t1`, `K3-l3-t1` p50; `K3-l3-t1` p99 [−6.1, +29.7] % |
| TIMER_LIMITED | 11 | K1 churn-blocks 10⁴ [−4.6, −2.4] %, churn-blocks 10⁵ [+4.9, +6.9] %, churn-path 10⁴ [−16.6, −15.8] %; K3 S2 p50 at 1 and 16 threads; K4 six cells, all within [−4.7, +2.9] % |
| UNRESOLVED (V1, n = 24) | 2 | `b1`, `b256` (PASS at n = 48, below) |
| INCONCLUSIVE_DISCLOSED (V1) | 1 | `http_lifecycle_compact_bfs_small` |
| NOT_RUN | 7 | `B4`; `K2-d4-{10⁴,10⁵,10⁶}`, `K2-d16-{10⁴,10⁵,10⁶}` |

## Items without a verdict on 24c2602 (§15.4)

| Item | 24c2602 | 96c0689 (n = 24) | 96c0689 FU (n = 48) |
|---|---|---|---|
| B4 `B4-http-metrics-ops-compact-bfs-sparse-10000` | no class (B4 run refused: probes without a source revision) | **NOT_RUN** (disk stop; the analyzer smoke accepted the frozen probes' revision) | FU-B4 not applicable: there is no n = 24 result |
| V1 `http_lifecycle_compact_bfs_small` | INCONCLUSIVE_DISCLOSED (n = 24 and 48) | **INCONCLUSIVE_DISCLOSED**, [−20.7, +24.4] % | not run: accepted with disclosure, as directed |
| V1 `http_standalone_batch_b1_compact_bfs` | UNRESOLVED (24), PASS (48) | UNRESOLVED: primary [−5.1, +7.9] % PASS, p99 [−40.5, +68.8] % INCONCLUSIVE | **PASS**: [−4.7, +1.0] %, p99 [−3.4, +1.0] %, RSS [+0.8, +1.9] % |
| V1 `http_standalone_batch_b64_compact_bfs` | UNRESOLVED (24) | **PASS**: [−0.9, +5.3] %, p99 [−1.3, +7.8] %, RSS [−19.8, +5.8] % | not needed |
| V1 `http_standalone_batch_b256_compact_bfs` | UNRESOLVED (24), PASS (48) | UNRESOLVED: primary [−5.6, +3.3] % PASS, RSS [−19.4, +26.6] % INCONCLUSIVE | **PASS**: [−3.4, +1.8] %, p99 [−5.5, +5.2] %, RSS [−6.5, +1.8] % |

### FU-V1 (pre-authorized, §15.5)

| | |
|---|---|
| Cells | `b1` and `b256`, the listed V1 cells not PASS at n = 24. `b64` is PASS, and lifecycle is INCONCLUSIVE_DISCLOSED, accepted with disclosure |
| Design | 48 pairs per cell in four v0.4.0 extension blocks of 12. Seeds 182430–182441. Frozen A rules. Interval `[r(16), r(33)]`, coverage 98.67 % |
| Binaries | the campaign's own `A/identities.json`, the same builds as the session's V1 |
| Tooling | knotrel-benchmarks ce9cf8b2, clean worktree (`FU-V1/tooling-rev.txt`) |
| Run | 2026-11-29, 04:02–04:55 UTC, after the session. Every plan was dry-run first. Swapins and Swapouts delta 0 (`analysis/fu-v1-swap-activity.json`) |

The follow-up replaces nothing; both classes stand. At n = 24, `b1` and `b256` are UNRESOLVED;
at n = 48 they are PASS.

### V1 lifecycle disclosure

Directed by the maintainer, for this class and this cell only:
- **Cell:** `http_lifecycle_compact_bfs_small`.
- **Metric:** primary `time_to_ready_ms`.
- **Values:** median B 4.35 ms, median C 4.39 ms; median paired change +4.2 %.
- **Interval:** [−20.7, +24.4] % (n = 24, `[r(7), r(18)]`), against a 10 % tolerance.
- **Supporting metrics:** query p99 [−15.4, +0.4] % PASS; RSS [−0.6, +2.0] % PASS.

Limit of the conclusion: the data neither show a regression above 10 % nor exclude one. Single
values spread from about 3.0 to 5.3 ms on both arms, so the interval stays about ±20 % wide. It has had that width in six runs, across three candidates and n = 48. The cell is
accepted with this disclosure; it is not a PASS.

## M1 and M2 (reported apart)

### M1: scratch kept per thread (core, counting allocator)

| | T = 16 | T = 64 |
|---|---|---|
| Scratch kept after the short queries, max over threads; median / worst over 26 observations | 74 152 B / 74 152 B (72.4 KiB) | 74 152 B / 74 152 B (72.4 KiB) |
| Rule: ≤ 262 144 B (256 KiB) | **PASS**, 0 over | **PASS**, 0 over |
| Allocations after the first 100 short queries, max over threads; median / worst | 2 / 2 | 3 / 3 |
| Rule: ≤ 25 (§15.3) | **PASS** | **PASS** |
| Short-query p50 against v1.1.0 | PASS | PASS |

### M2: server process RSS

Same design as attempt 3.

| | 16 clients | 64 clients |
|---|---|---|
| Throughput | PASS | PASS |
| p99 | PASS (v1.1.0 95.8 ms → 1.43 ms, medians) | PASS (314.9 → 6.14 ms) |
| RSS interval, rule 20 % | [−13.4, −3.4] %, **PASS** | [−9.7, +2.1] %, **PASS** |

## Q: feeder under query load (§14.8)

| Mode | Candidate | Q3 share, C=16 / C=64 | Q5 throughput ratio, C=16 / C=64 | Q5 p99 ratio, C=16 / C=64 |
|---|---|---|---|---|
| Default (`Q`) | **96c0689** | 60.2 % / 47.7 % (reported: PASS) | 47.3 / 45.1 | 0.017 / 0.020 |
| Default (`Q`) | 24c2602 | 49.5 % / 40.9 % (FAIL) | 44.2 / 45.6 | 0.018 / 0.019 |
| Default (`Q`) | 977e54d | 21.9 % / 11.6 % (FAIL) | 1.072 / 1.013 | 1.035 / 1.031 |
| K=4 (`Q-K4`) | **96c0689** | **48.9 % / 52.4 % (deciding: FAIL)** | 46.5 / 47.7 | 0.013 / 0.012 |
| K=4 (`Q-K4`) | 24c2602 | 58.4 % / 62.3 % (PASS) | 43.1 / 45.9 | 0.012 / 0.011 |
| K=4 (`Q-K4`) | 977e54d | 55.5 % / 54.9 % (PASS) | 0.851 / 0.880 | 0.294 / 0.292 |

| Criterion | Default (`Q`) | K=4 (`Q-K4`) |
|---|---|---|
| Q1: marker p99 / max, L1 G100k C=16 (≤ 1000 / 3000 ms) | PASS, 57.5 / 57.9 ms | PASS, 57.5 / 59.5 ms |
| Q2: lag and WAL bounded | PASS | PASS |
| Q3: C=0 → C=16 / C=64 rows/s | 156 454 → 94 148 / 74 674 (reported) | 175 437 → 85 755 / 91 866, **FAIL** |
| Q4: time to ready, L2 G100k C=64 (≤ 60 s) | PASS, 1.27 s | PASS, 1.03 s |
| Q5 | PASS (deciding) | PASS (cost) |

About the Q-K4 Q3 FAIL:
- The C=16 share misses the rule by 1.1 points.
- Q3 is one observation per level, with no interval.
- With K=4, the C=16 rate (85.8k rows/s) is below the C=64 rate (91.9k rows/s), and the C=0
  rate is 4.7 % above attempt 3's.
- That pattern fits run-to-run variation as well as a real effect of cheaper queries
  competing with the feeder. This run cannot tell them apart.
- Per §14.8 and §8, a Q3 that is not PASS needs a disposition and a documented operational
  envelope. It is listed below for the maintainer.

## §15.3 known risks against what was measured

The risks come from the short pre-collection A/B (#215), which decided nothing.

| Cell | Indicative change (§15.3) | Class it could take | Measured on 96c0689 |
|---|---|---|---|
| K1 `sustained-churn-blocks` 10⁵ | +5 to +6 % | PASS, or INCONCLUSIVE | median +5.5 %, [+4.9, +6.9] %, **TIMER_LIMITED** |
| K2 d4 / d16 10⁶ `update_ns` | +4 to +5 % | PASS, or INCONCLUSIVE | **not measured** (NOT_RUN) |
| K3 L2 p50, 1 thread | +4 to +5 % | PASS, or INCONCLUSIVE | median +5.2 %, [−3.2, +10.9] %, **INCONCLUSIVE** |
| K3 L1 p50, 1 thread | −4 to +4 % | PASS | median +5.1 %, [+1.9, +12.0] %, **INCONCLUSIVE**: outside the stated range |
| K1 `cycle-alternatives` / `components-join-split` 10⁵ | −14 % / −25 % | PASS | −19.6 % / −26.7 %, **PASS** |

Not listed as a risk:
- K3 L3 p50 at one thread: median +10.3 %, [+1.6, +19.7] %, INCONCLUSIVE.
- At 16 threads, L1, L2 and L3 p50 are PASS: −18.9 %, −2.7 % and −15.0 %.

## Open for the maintainer (#182)

1. **K2 and B4 are NOT_RUN.** Under the approved plan, attempt 4 ends here. K2 holds one of
   attempt 3's seven regressions, and B4 is a §15.4 item. Measuring them needs a decision
   outside §15:
   - a written amendment for a supplementary collection of exactly the seven `NOT_RUN` cells.
     It would use the campaign's frozen binaries and the frozen matrix rules. Disk would be
     freed first (for example, trimming Docker's VM image), and the disk floor checked with a
     margin for the Q collectors. The current `run_cf5.py` refuses this second session because
     the stop was not at the cap, so it also needs a tooling change and its own freeze.
   - or a new attempt;
   - or accepting K2 and B4 as not measured.
2. **Q-K4 Q3 FAIL** at C=16, 48.9 % against 50 %. It needs a disposition and an operational
   envelope (§8), or a re-measurement that the plan does not include.
3. **K3 L1–L3 INCONCLUSIVE** and the **TIMER_LIMITED** items: their disposition, with the
   intervals above.
4. **V1 `b1` and `b256`:** UNRESOLVED at n = 24, PASS at n = 48. Whether the n = 48 class
   settles them is the maintainer's call, as in attempt 3.
5. The release decision for v1.2.0.

## Notes on the analysis

- **Commands:** `LIFECYCLE_QUALIFICATION_ROOTS=<campaign>:<checkout>`, then:
  - `analyze_cf5.py --matrix attempt4/v120q-matrix.json --run session1`;
  - `analyze_v100q_a.py` on `V1-attempt1/raw-main` and `extension/raw-extension`;
  - the Q evaluations copied from the delegated runs;
  - `summarize_v120q.py` with the attempt-4 matrix;
  - `analyze_v120q_fu.py` on the four FU blocks.
- **Summary wording:** `summary.md` labels K2 and B4 as `MISSING` in the item tables. The
  status file records them as `NOT_RUN`, and its "Missing evidence" line names B4.
- **B4 smoke:** in `logs/B4-smoke-analysis.*` of the campaign. It is a check of the provenance
  gate, not a classification: two pairs, a preparatory run.
