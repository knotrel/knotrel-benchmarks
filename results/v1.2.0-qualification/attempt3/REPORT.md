# v1.2.0 release qualification, attempt 3: report (knotrel#182)

**Outcome: 24c2602 is not clean against v1.1.0. Seven deciding items are REGRESSION, and
B4 has no class. The release decision stays with #182.**

The query path is much faster:
- query throughput is 44–110× higher on every server cell with 10⁵ vertices;
- K2 queries take 97–99.7 % less time;
- the identity-hash pathology is gone: 45–94 % less time on `shl16`/`shl32` IDs.

The costs are on specific workloads, all of them in the `compact-bfs` engine.

- **REGRESSION (7):**
  - K1 `sustained-churn-blocks` at 10⁵: +26 %;
  - K2 `update_ns` at degree 4, 10⁶ vertices: +13 %;
  - K3 long queries on one thread, p50 (chain, cycle, cut chain): medians +18 to +27 %. This is the
    known risk that §14.4 stated before any observation;
  - K3 short disconnected queries (S2), p99 at 1 and 16 threads: ×5.7 and ×4.8 (medians of the paired ratios), from 0.3 µs to
    1.7 µs and from 0.75 µs to 4.1 µs. Their p50 is 3–4× lower.
- **B4: no class.** The frozen analyzer refuses the B4 run as `INVALID RUN`: the probes were
  built from a copy of the frozen source that is not a git checkout, so they carry no source
  revision (Notes, B4). The B4 measurements exist but are not classed. Re-classing them
  would mean weakening the analyzer's provenance gate, which this report does not do.
- **Q3 is PASS with K=4** (58.4 % / 62.3 %). In the default mode it moves from 21.9 % / 11.6 %
  on 977e54d to 49.5 % / 40.9 %, still FAIL against the 50 % rule at C=16.
- **M1 PASS:**
  - at most 72 KiB of scratch kept per thread, against the 256 KiB cap;
  - at most 2 allocations per thread after the first 100 short queries, against a bound of 26.
- **M2 PASS:** server RSS is unchanged within ±7 %.
- **The four items of §14.9:**
  - the three V1 cells keep their 977e54d classes at n = 24;
  - FU-V1 at n = 48 gives `b1` PASS, `b256` PASS and the lifecycle cell INCONCLUSIVE_DISCLOSED again;
  - the B4 item has no class.
- No tag and no publication follow from this report.

## Run

| | |
|---|---|
| Candidate | knotrel 24c2602: v1.1.0 plus #209 (bidirectional `Graph::connected`), #210 (FxHash ID maps) and #211 (thread-local reused scratch, at most 256 KiB per thread), plus #207 from attempt 2 |
| Reference | v1.1.0 (57c35e8) |
| Freeze | knotrel-benchmarks 4b71eb92 (`FREEZE.json`), tooling 9cc83065, matrix SHA-256 `2e44ec3d…3652`, 119 comparisons. A first freeze, 5a02d25, was superseded before any build (`FREEZE-superseded-5a02d25.json`, #76) |
| Plan | knotrel `docs/releases/v1.2.0-qualification-plan.md` §14 (#213), amendment 1 (#214): M1 allocation bound 26, cap 9.0 h |
| Session | single session, 2026-11-28, 5 h 16 min, under the 9.0 h cap (estimate 5.7 h). `campaign: complete`, `end_cause: all steps ran` |
| Cells | 66/66: 62 `COMPLETE` with 24 pairs; V1, Q, Q-K4 and B4 `DELEGATED_DONE`, one attempt each, exit 0 |
| Host conformance | Swapins and Swapouts delta 0 (`analysis/swap-activity.json`); AC power; no thermal warning in any snapshot |
| Disk | 18.9 GB free before the builds, 16.9 GB after preparation (threshold 8 GB); campaign 2.1 GB |

Analyses in `analysis/`:
- `cf5-analysis.json`: V2, K1–K4, M1, M2;
- `v1-analysis.json`;
- `q-evaluation.json` and `q-k4-evaluation.json`;
- `summary.json` and `summary.md`;
- `status.json`, `record.json`, `swap-activity.json`;
- `fu-v1-analysis.json`: the follow-up.

There is no `b4-analysis.*`: the analyzer refused the run (Notes, B4).

Raw evidence stays on the host, under
`evidence/v1.2.0-qualification-attempt3-24c2602-4b71eb9/`.

Intervals are candidate against v1.1.0, as a % change of time, with positive meaning slower.
Throughput and RSS are given as candidate/v1.1.0 ratios where that reads more directly.

## Deciding items, by outcome (plan §6.4, nothing pooled)

| Outcome | Count |
|---|---|
| PASS | 87 |
| REGRESSION | 7 |
| INCONCLUSIVE | 5 |
| TIMER_LIMITED | 8 |
| UNRESOLVED (V1) | 3 |
| INCONCLUSIVE_DISCLOSED (V1) | 1 |
| No class (B4, 23 deciding cells) | — |

### REGRESSION

| Item | Change | v1.1.0 → 24c2602 (median) | Median paired change | Interval | Tolerance |
|---|---|---|---|---|---|
| K1 `sustained-churn-blocks-v1-100000` / `workload_wall_ns` | #209, #211 | 6.43 → 8.15 ms | +26.7 % | [+26.1, +27.2] % | 10 % |
| K2 `d4-1000000` / `update_ns` | #209, #210, #211 | 634.5 → 719.1 ms | +13.1 % | [+12.7, +13.4] % | 10 % |
| K3 `l1-t1` (chain ends) / p50 | #209 | 251.6 → 310.0 µs | +19.1 % | [+17.3, +27.0] % | 10 % |
| K3 `l2-t1` (cycle, opposite) / p50 | #209 | 252.4 → 322.6 µs | +26.5 % | [+13.0, +31.9] % | 10 % |
| K3 `l3-t1` (cut chain) / p50 | #209 | 132.4 → 156.7 µs | +18.4 % | [+16.2, +21.2] % | 10 % |
| K3 `s2-t1` (small → giant) / p99 | #209, #211 | 0.29 → 1.73 µs | ×5.71 | [+470.9, +499.3] % | 25 % |
| K3 `s2-t16` (small → giant) / p99 | #209, #211 | 0.75 → 4.06 µs | ×4.76 | [+347.5, +461.1] % | 25 % |

What the shape of the data shows (not a diagnosis):
- **Long queries.** All three REGRESSION cells are single-threaded.
  - At 16 threads, L1 and L3 p50 are 24–32 % **faster**, and L2 p50 is INCONCLUSIVE.
  - p99 is PASS on L1 and L3, at 1 and 16 threads.
  - This matches the #209 A/B already on #182: 0.55–1.35× on paths, 1.1–1.3× on cycles.
- **S2.** The p50 is 3–4× faster: 250 → 83 ns, and 334 → 84 ns, at the timer limit.
  - The p99 is several times slower in absolute terms, at 1.7 and 4.1 µs.
  - Each observation has 10 000 queries, so p99 is set by about the slowest 100 of them.
  - What makes those 100 slow is not established here.
- **K1 churn-blocks and K2 updates.** Both are churn-heavy.
  - `sustained-churn-blocks` 10⁴ is INCONCLUSIVE, [+9.9, +11.1] %.
  - K4 `compact-bfs` `sequential` runs the same 10⁴ workload and is INCONCLUSIVE too,
    [+9.4, +11.2] %.
  - K2 `update_ns` passes at 10⁴ and 10⁵, at +2 to +5 %. It moves to +10 to +13 % only at
    10⁶ vertices.
  - K2 queries on the same cells are 97–99.7 % faster.

### INCONCLUSIVE (5)

| Item | Median change | Interval | Tolerance |
|---|---|---|---|
| K1 `sustained-churn-blocks-v1-10000` | +10.4 % | [+9.9, +11.1] % | 10 % |
| K2 `d16-1000000` / `update_ns` | +9.9 % | [+9.5, +10.3] % | 10 % |
| K3 `l2-t1` / p99 | +22.3 % | [+14.7, +31.6] % | 25 % |
| K3 `l2-t16` / p50 | +12.5 % | [+8.5, +20.4] % | 10 % |
| K4 `connectivity-compact-bfs-sequential` | +10.2 % | [+9.4, +11.2] % | 10 % |

### TIMER_LIMITED (8)

Under the CF5 rules (§6.1), these get no regression class: a median is within twice the
measurement limit. The values are reported as measured.

| Item | v1.1.0 → 24c2602 (median) | Interval |
|---|---|---|
| K1 `sustained-churn-path-v1-10000` | 728 → 641 µs | [−12.6, −11.6] % |
| K3 `s2-t1` / p50 | 250 → 83 ns | — |
| K3 `s2-t16` / p50 | 334 → 84 ns | — |
| K4 `compact-workspace-random` | 757 → 760 µs | [+0.1, +1.3] % |
| K4 `compact-workspace-sequential` | 737 → 753 µs | [+1.8, +3.4] % |
| K4 `connectivity-compact-bfs-random` | 1.18 → 1.29 ms | [+8.6, +9.8] % |
| K4 `connectivity-ett-random` | 1.12 → 1.11 ms | [−1.1, +0.1] % |
| K4 `connectivity-ett-sequential` | 1.10 → 1.11 ms | [−0.1, +1.9] % |

### V1 (frozen v1.0.0 A rules; all nine cells deciding)

| Cell | Class | Primary interval | Cause |
|---|---|---|---|
| `core_sparse_traversal_10k_compact-bfs_warmed` | PASS | [−16.1, −9.9] % | |
| `core_sparse_traversal_10k_compact-workspace_warmed` | PASS | [−8.8, −0.5] % | |
| `core_sustained_churn_10k_compact-bfs_warmed` | PASS | [−10.7, −9.7] % | |
| `core_sustained_churn_10k_compact-workspace_warmed` | PASS | [+0.9, +3.3] % | |
| `http_standalone_batch_b8_compact_bfs` | PASS | [−9.3, +4.3] % | |
| `http_lifecycle_compact_bfs_small` | INCONCLUSIVE_DISCLOSED | `time_to_ready_ms` [−19.0, +22.5] % | supporting PASS |
| `http_standalone_batch_b1_compact_bfs` | UNRESOLVED | [−1.2, +7.8] % (PASS) | `request_latency_p99_ns` [−33.1, +72.1] %, tolerance 25 % |
| `http_standalone_batch_b256_compact_bfs` | UNRESOLVED | [−1.5, +1.3] % (PASS) | `sampled_max_rss_bytes` [0.0, +23.2] %, tolerance 20 %; medians 6.18 → 7.41 MB |
| `http_standalone_batch_b64_compact_bfs` | **UNRESOLVED** (PASS on 977e54d) | [−3.3, +3.3] % (PASS) | `sampled_max_rss_bytes` [+0.7, +23.7] %, tolerance 20 %; medians 7.09 → 7.35 MB |

- The core `connected_p99_ns` metrics are PASS. On `compact-bfs` sparse traversal they are
  [−23.3, −18.8] %; on sustained churn they are [+6.6, +11.7] %, within 25 %.
- `b64` is **not** a §14.9 item, so FU-V1 does not cover it (§14.9: no follow-up outside the
  listed cells). Its supporting RSS moved, and so did b256's.
- These servers hold about 7 MB, so the upper bounds near +23 % are 1–1.6 MB. That is the
  order of a few threads × 256 KiB of #211 scratch, but this is not established.

### PASS (87)

- **V2, all 12 metrics.** Throughput is many times v1.1.0's, and p99 is a small fraction of it.

  | M_reg cell | Throughput v1.1.0 → 24c2602 (req/s) | p99 interval |
  |---|---|---|
  | source-managed off read100 b8 c16 100k import | 1 017 → 54 358 | [−98.4, −98.2] % |
  | source-managed on read100 b8 c16 100k events | 900 → 47 626 | [−98.3, −98.2] % |
  | standalone off mixed50 b64 c16 100k | 51.5 → 5 752 | [−99.1, −99.1] % |
  | standalone off read95 b1 c4 10k | 31 545 → 70 486 | [−59.8, −58.8] % |
  | standalone off read95 b8 c16 100k | 349 → 31 152 | [−98.5, −98.4] % |
  | standalone on lifecycle50 b8 c16 100k | 400 → 32 319 | [−97.5, −97.5] % |

- **K1, 13 of 16 cells. The chain and cycle cells are PASS.**

  | Family | 10⁴ (or 512) | 10⁵ (or 2048) |
  |---|---|---|
  | `chain-split-rejoin` | [−25.0, −18.9] % | [−33.7, −27.1] % |
  | `cycle-alternatives` | [−16.9, −15.1] % | [−24.6, −23.1] % |
  | `components-join-split` | [−30.6, −29.2] % | [−44.6, −43.5] % |
  | `hub-alternatives` | [−99.0, −99.0] % | [−99.2, −99.2] % |
  | `dense-bridge-churn` | [−58.3, −57.9] % | [−60.5, −60.4] % |
  | `redundant-bridge-churn` | [−76.2, −76.0] % | [−81.5, −81.5] % |
  | `sustained-churn-path` | TIMER_LIMITED | [+4.2, +4.9] % |

  Attempt 1's #196 search had regressed the chain and cycle cells by 59–213 %. That does not
  recur.
- **K2:**
  - `query_ns`, all six cells: [−96.8, −99.7] %;
  - `update_ns` at 10⁴ and 10⁵: +2.0 to +4.9 %.
- **K3:**
  - S1 at 1 and 16 threads, p50 and p99: 99.1–99.9 % faster;
  - L1 and L3 at 16 threads, p50 and p99, and L1 and L3 p99 at 1 thread;
  - L2 p99 at 16 threads.
- **K4:**
  - all `shl16`/`shl32` cells: `compact-bfs` −90 %, `compact-workspace` −94 %, `ett` −91.5 %,
    `hdt` −45 %, `cluster-forest` −51 %;
  - `hdt` `random`/`sequential`: −15 %;
  - `cluster-forest` `random`/`sequential`: within +1 %.
- **M1 and M2:** all 14 metrics (next section).
- **Q:**
  - Q1, Q2, Q4 and Q5 in the default mode;
  - Q1, Q2, Q3 and Q4 with K=4.

## M1 and M2: reused scratch and process memory (#211, reported apart)

### M1: scratch kept per thread (core, counting allocator)

Each thread runs one query across a chain of 10⁶ vertices, then 10 000 short S1 queries.
There are 24 pairs plus 2 warmup pairs per cell.

| | T = 16 | T = 64 |
|---|---|---|
| Scratch kept after the short queries, max over threads; median / worst over 26 observations | 57 776 B / 57 776 B (56.4 KiB) | 74 160 B / 74 160 B (72.4 KiB) |
| Rule: ≤ 262 144 B (256 KiB) | **PASS**, 0 over | **PASS**, 0 over |
| Allocations after the first 100 short queries, max over threads; median / worst | 2 / 2 | 2 / 2 |
| Rule: ≤ 26 (amendment 1) | **PASS** | **PASS** |
| v1.1.0: scratch kept / allocations after query 100 | 0 B / about 155 000 | 0 B / about 155 000 |
| Short-query p50, v1.1.0 → 24c2602 | 898 → 6.6 µs, PASS | 934 → 7.6 µs, PASS |
| Short-query p99, v1.1.0 → 24c2602 | 22.9 ms → 27.5 µs, PASS | 113.8 ms → 27.5 µs, PASS |

Reference figures, which decide nothing:
- the prototype measured 56 KiB per thread, and T = 16 here matches it;
- the code caps the scratch at 256 KiB per thread;
- about 28 MiB at 512 threads is a projection that holds only if every thread keeps 56 KiB;
- 128 MiB at 512 threads is the theoretical bound, never observed.

At T = 64 the worst thread kept 72 KiB, so the 56 KiB figure is not a per-thread maximum.

### M2: server process RSS (`ps`, never compared with the 256 KiB cap)

Standalone `compact-bfs`, lifecycle off. The graph is 10⁵ random vertices plus a separate
chain of 6 × 10⁵ vertices. Each client queries across the chain once, then runs read95 b8
for 15 s.

| | 16 clients | 64 clients |
|---|---|---|
| Throughput v1.1.0 → 24c2602 (req/s) | 344 → 24 831, PASS | 213 → 12 982, PASS |
| p99 v1.1.0 → 24c2602 | 96.5 → 1.46 ms, PASS | 331.6 → 7.21 ms, PASS |
| Server RSS after the window, v1.1.0 → 24c2602 (median) | 236.0 → 226.5 MiB | 461.2 → 465.5 MiB |
| RSS interval, rule 20 % | [−6.8, +4.2] %, **PASS** | [−6.6, +4.4] %, **PASS** |
| Server threads after the window, median (range) | 25 (25–31) → 29 (26–36) | 44 (42–46) → 55 (54–60) |
| RSS difference (median) next to *candidate threads × 256 KiB* | −9.6 MiB vs 7.3 MiB | +4.3 MiB vs 13.8 MiB |

## Q: feeder under query load (§14.8)

### Joint table: feeder recovery next to query cost

| Mode | Candidate | Q3 share, C=16 / C=64 | Q5 throughput ratio, C=16 / C=64 | Q5 p99 ratio, C=16 / C=64 |
|---|---|---|---|---|
| Default (`Q`) | **24c2602** | 49.5 % / 40.9 % (reported: FAIL) | 44.2 / 45.6 | 0.018 / 0.019 |
| Default (`Q`) | 977e54d (attempt 2) | 21.9 % / 11.6 % (FAIL) | 1.072 / 1.013 | 1.035 / 1.031 |
| K=4 (`Q-K4`) | **24c2602** | **58.4 % / 62.3 % (deciding: PASS)** | 43.1 / 45.9 | 0.012 / 0.011 |
| K=4 (`Q-K4`) | 977e54d (attempt 2) | 55.5 % / 54.9 % (PASS) | 0.851 / 0.880 | 0.294 / 0.292 |

- Q5 is measured against the **v1.1.0 server in the same session**: 1 099 → 48 597 req/s at
  C=16, and 971 → 44 345 req/s at C=64.
- In attempt 2 the same reference ran at 1 189 and 1 115 req/s.
- The change is on the candidate side. The evaluator's rule text still says "v0.9.0" (as
  noted in attempt 2).
- With K=4, the cost that attempt 2 published (throughput 85–88 % of v1.1.0's) no longer
  shows: Q5 of `Q-K4` is PASS.

| Criterion | Default (`Q`) | K=4 (`Q-K4`) |
|---|---|---|
| Q1: marker p99 / max, L1 G100k C=16 (≤ 1000 / 3000 ms) | PASS, 57.3 / 58.6 ms | PASS, 57.5 / 57.9 ms |
| Q2: lag and WAL bounded | PASS | PASS |
| Q3: C=0 → C=16 / C=64 rows/s | 177 737 → 88 055 / 72 655 (reported) | 167 597 → 97 840 / 104 451, **PASS** |
| Q4: time to ready, L2 G100k C=64 (≤ 60 s) | PASS, 1.30 s | PASS, 0.91 s |
| Q5 | PASS (deciding) | PASS (cost, not deciding) |

Per §13.4, #87 can close with the #180 ledger row. Q3 passes with
`KNOTREL_MAX_CONCURRENT_QUERIES=4` on the qualification host.

## The four items of §14.9, each tied to its candidate

| Item | 977e54d (attempt 2, n = 24) | 24c2602 (attempt 3, n = 24) | 24c2602 FU (n = 48) |
|---|---|---|---|
| B4 `B4-http-metrics-ops-compact-bfs-sparse-10000` | INCONCLUSIVE, window time [+1.58, +7.08] %, tolerance 6 % | **no class** (B4 run refused, provenance) | not run: FU-B4 would reuse the same probes and be refused the same way |
| V1 `http_lifecycle_compact_bfs_small` | INCONCLUSIVE_DISCLOSED, [−20.2, +23.6] % | INCONCLUSIVE_DISCLOSED, [−19.0, +22.5] % | **INCONCLUSIVE_DISCLOSED**, [−11.1, +22.5] %; supporting PASS |
| V1 `http_standalone_batch_b1_compact_bfs` | UNRESOLVED, p99 [−42.1, +78.3] % | UNRESOLVED, p99 [−33.1, +72.1] % | **PASS**, [−4.8, +6.5] %; p99 [−44.5, +3.6] % |
| V1 `http_standalone_batch_b256_compact_bfs` | UNRESOLVED, RSS [−0.23, +22.47] % | UNRESOLVED, RSS [0.0, +23.2] % | **PASS**, [−2.1, +2.3] %; RSS [−17.7, +2.0] % |

### FU-V1 (pre-authorized, §14.9)

| | |
|---|---|
| Cells | the three listed V1 cells, all not PASS on 24c2602 at n = 24 |
| Design | 48 pairs per cell in four v0.4.0 extension blocks of 12. Seeds 182330–182341. Frozen A rules. Interval `[r(16), r(33)]`, coverage 98.67 % |
| Binaries | the campaign's own `A/identities.json`: the same candidate and v1.1.0 builds as the session's V1 |
| Tooling | knotrel-benchmarks d93bfed1 (#78), clean worktree (`FU-V1/tooling-rev.txt`) |
| Run | 2026-11-28, after the session. 144/144 pairs verified; every plan was dry-run first; Swapins and Swapouts delta 0 (`analysis/fu-v1-swap-activity.json`); no thermal warning |
| Analysis | `analysis/fu-v1-analysis.json` |

| Cell | Class (n = 48) | Primary | Supporting |
|---|---|---|---|
| `http_lifecycle_compact_bfs_small` | INCONCLUSIVE_DISCLOSED | `time_to_ready_ms` +4.8 %, [−11.1, +22.5] % | query p99 [−10.6, +10.4] % PASS; RSS [−0.4, +1.5] % PASS |
| `http_standalone_batch_b1_compact_bfs` | PASS | +0.8 %, [−4.8, +6.5] % | request p99 [−44.5, +3.6] % PASS; RSS [0.0, +1.9] % PASS |
| `http_standalone_batch_b256_compact_bfs` | PASS | +0.6 %, [−2.1, +2.3] % | request p99 [−3.7, +1.4] % PASS; RSS [−17.7, +2.0] % PASS |

The follow-up replaces nothing. On 24c2602 both classes stand:
- n = 24: UNRESOLVED / UNRESOLVED / INCONCLUSIVE_DISCLOSED;
- n = 48: PASS / PASS / INCONCLUSIVE_DISCLOSED.

The lifecycle cell's `time_to_ready_ms` has now had an interval about ±20 % wide in five
runs. It needs a maintainer disposition: accept it with disclosure, as the frozen rules
allow for INCONCLUSIVE_DISCLOSED, or something else.

## Dispositions (§14.12), unchanged

| Item | Disposition |
|---|---|
| `ett`, `hdt`, `cluster-forest` | unchanged. Their ID lookup is measured by K4 (above). The CF5 dispositions stand |
| `compact-bfs` lifecycle sustained resources (C) | not re-measured. The scratch bound is checked by M1 and process memory by M2, and both PASS |
| Hub 10k `events` (B4) | not qualified (§7) |
| B2 opt-in mode beyond Q | not qualified: only `Q-K4` measures it |

## Open for the maintainer (#182)

1. **The seven REGRESSION items.** Plan §5/§6 sends a regression back to development. Two of
   them, K3 L1/L2/L3 at one thread, were stated before collection as a known risk of #209.
   The choice is the maintainer's:
   - accept them with disclosure;
   - change the candidate (for example, the #209 search on long paths, the S2 tail, the churn
     path) and run a new attempt.
2. **B4 has no class.** Classing B4 on 24c2602 needs two things. The first is a tooling fix:
   the probes must carry their source revision when built from the derived-lock copy, for
   example by passing it to `build.rs`. The second is a new B4 collection, about 2 minutes of
   measurement plus the build. That run is outside the approved plan and needs approval.
3. **V1 `b64` UNRESOLVED,** with supporting RSS [+0.7, +23.7] %. It is not a §14.9 item, so the
   options are an owner disposition or a follow-up that needs approval.
4. **V1 `http_lifecycle_compact_bfs_small`:** INCONCLUSIVE_DISCLOSED at n = 24 and at n = 48. It needs a disposition; acceptance with disclosure is what the frozen rules allow. `b1` and `b256` are PASS at n = 48 and UNRESOLVED at n = 24. Both classes are reported, and whether the n = 48 class settles them is the maintainer's call.
5. The release decision for v1.2.0.

## Notes on the analysis

- **B4 provenance.** `analyze_lifecycle_qualification.py` with `--expect-probes-rev 4b71eb92`
  and `--expect-knotrel-rev 24c2602` stops at
  `INVALID RUN: B4-http-optin-mutation-compact-bfs-sparse-10000: probes built from unknown dirty=True`.
  - The cause is in the attempt-3 tooling. To give each arm its own derived lockfile (#74),
    `prepare_v120q.sh` builds the probes from `build-inputs/cand/knotrel-benchmarks`, a copy
    of the frozen source with no `.git`.
  - `build.rs` asks git for `PROBES_REV` and gets nothing, so the build is stamped
    `unknown, dirty`.
  - A diff of that copy against the frozen checkout `src/cand/knotrel-benchmarks`
    (4b71eb92, clean) shows only the derived `Cargo.lock` files. The lifecycle-probes lock
    drops the `nohash-hasher` 0.2.0 stanza, as `logs/` records.
  - So the B4 input is the frozen code. The analyzer still requires a recorded revision, and
    this report leaves that gate as it is: B4 has no class.
  - The other blocks are unaffected:
    - V1's provenance comes from `run_p0_aa.py`'s own identities;
    - K, M and V2 come from `run_cf5.py`'s binary hashes;
    - Q and Q-K4 come from the session's evaluations.
- **Summary rows.** `summary.json` lists V1, Q, Q-K4 and B4 under `DELEGATED_DONE`. Those are
  block markers, and the counts above leave them out. Its `missing_evidence` names B4.
- **FU-V1 seeds.** §14.9 gives the seeds as 182330–182335, which covers two blocks of 12 pairs.
  The four blocks that 48 pairs need use 182330–182341, three per block (#78). The seeds only
  shuffle the slot order.
- **FU-V1 analyzer.** `scripts/analyze_v120q_fu.py` (#78) reuses the frozen loaders, the
  design and consistency checks, the tolerances and the report-only metrics. It applies the
  frozen v0.4.0 final ladder, with n = 48 as the final sample, because the frozen
  `evaluate_cell` treats only n = 24 as extended.
