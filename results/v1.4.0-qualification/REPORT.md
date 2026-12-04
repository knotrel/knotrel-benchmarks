# v1.4.0 release qualification: report (knotrel#188)

> **Final status (2026-12-04).** This report records attempt 1 on `be53ba3` as measured. The
> cluster-forest items were fixed and re-collected on `15eb118` in [R1](REPORT-R1.md), and the
> maintainer accepted v1.4.0 against v1.3.0 with exceptions on candidate `15eb118`. The
> dispositions, and which results come from which candidate, are in [DECISION.md](DECISION.md).

**Outcome: four deciding items are REGRESSION against v1.3.0. Under plan §6 each one blocks
the release until it is fixed and re-qualified, or the maintainer accepts it by name in the
release notes.**

- **K1 `cluster-forest`, 3 cells:** `chain-split-rejoin` +15.3 %, `cycle-alternatives`
  +16.3 % and `sustained-churn-path` +18.4 % in core update time. Each interval lies entirely
  above the 10 % threshold. A fourth family, `components-join-split`, is INCONCLUSIVE at
  +16.3 %, with interval [+0.9, +18.0] %.
- **V1 `core_sparse_traversal_10k_compact-workspace_warmed`:** +11.1 %, interval
  [+6.3, +17.6] %. This is REGRESSION under V1's frozen v1.0.0 rule, because the median
  exceeds the 10 % tolerance.

**No correctness gate failed.**
- No acknowledged write was lost.
- No restore or reload landed at the wrong commit.
- No `ready` was reported too early.
- Every gate ran and passed: D3, B2, P1, M2, M3 and M4(c), with 0 wrong answers in
  374 666 oracle pairs and 518 residency reloads checked against their unload point.

**Other non-PASS items, each needing a maintainer disposition:**
- **INCONCLUSIVE:**
  - K1 `cluster-forest` `components-join-split`;
  - K1 `compact-bfs` `chain-split-rejoin`;
  - A1-rate throughput.
- **TIMER_LIMITED (no class counted):** 11 metrics.
  - 7 in K1: 5 `ett` families, `hdt` `hub-alternatives` and `cluster-forest`
    `hub-alternatives`.
  - The 4 KL lifecycle churn cells.
- **V1:** `http_standalone_batch_b1_compact_bfs` is UNRESOLVED, and
  `http_lifecycle_compact_bfs_small` is INCONCLUSIVE_DISCLOSED. Both have the same class
  as in v1.3.0.

**Passed:**
- V2: 12 of 12 metrics.
- K2: update time in all 8 cells, including 10⁶ vertices.
- K1: 20 of 32 cells.
- M1, G1 and G2: 10 of 10 metrics.
- A1-audit: 2 of 2 metrics; A1-rate p99.
- V1: `b8`, `b64`, `b256` and three of the four core cells.
- B4: all 23 deciding cells.
- Q1–Q5 in both the default mode and with `KNOTREL_MAX_CONCURRENT_QUERIES=4`.
- **The carried Q3 FAIL of v1.3.0 does not recur.** At 16 query clients the feeder keeps
  61.4 % of its no-load rate in the default mode (rule ≥ 50 %), and 66.1 % with K=4.

No tag and no publication follow from this report.

## Run

| | |
|---|---|
| Candidate | knotrel `be53ba3` (`be53ba398906cd2793ebb2db258bd8157049a3a6`): main after [knotrel#286](https://github.com/knotrel/knotrel/pull/286) |
| Reference | v1.3.0, tag `63f2cba98f884bede6c739cf79f182f4d3331e5c`, built from source |
| Freeze | knotrel-benchmarks fea4f718 (`FREEZE.json`), tooling ed339ffc, matrix SHA-256 `b821e95a…5b49`. Preparatory freeze 56b1a622 (candidate `31fb2a8`) kept as evidence (plan §14) |
| Plan | [`PLAN.md`](PLAN.md), with the D1–D7 dispositions, pre-freeze amendments A1–A4 (§13), the re-freeze, A5 and A6 (§14) |
| Campaign | `v1.4.0-qualification-attempt1-be53ba3-fea4f71`, prepared with `prepare_v140q.sh` |
| Session | One session on 2026-12-04, 11:52–15:40 CET: 3 h 48 min against the 6.0 h cap. Steps `cf5` 3 h 10 min, `storage` 32 min and `P2X` 4 min. All exited 0 (`analysis/steps.jsonl`) |
| Duration trial | storage blocks D4 and M3 run to completion on the corrected candidate before the restart (preparatory, not data) |
| Host conformance | See the checklist below |
| Binaries | The campaign's own hashes (`binaries-sha256.txt`). Candidate server `62202e91…`, built in the campaign checkout. The freeze's `d9607e8d…` is a scratch build of the same commit; builds embed their paths (v1.3.0 amendment 2, "Binary identity") |

**Host conformance (plan §7):**
- The host was restarted before the session.
- Swap was 0 MB at start.
- The Swapins and Swapouts deltas were 0 for the session (`analysis/swap-activity.json`) and
  separately for P2X (`analysis/P2X-swap.json`).
- The host stayed on AC power throughout.
- Thermal level was `Great` before every step, with 0 s of waiting
  (`analysis/thermal-waits.jsonl`).
- `pmset -g log` records no sleep or wake in the session window, only power assertions,
  with `caffeinate` holding the system awake.
- Free disk space was about 48 GB at every step.

**Tooling defect, no effect on validity.** The session's `sleep-log.txt` holds 20 pmset
header lines ("Sleep/Wakes since boot …") from older log files. They are not events. The
script's awk filter compares the timestamp lexically, and those lines sort after any date.
The session window was checked directly with `pmset -g log`, as reported above. The filter
should be fixed before the next campaign reuses the script.

**Load at start.** The session waited 181 s for the 1-minute load to fall below 3, then started
at 2.66 (`analysis/load-wait.json`).

## Deciding items, by outcome (plan §4, §6; nothing pooled)

| Block | PASS | REGRESSION | INCONCLUSIVE | TIMER_LIMITED | Other |
|---|---|---|---|---|---|
| V1 (9 cells, v1.0.0 rule) | 6 | 1 | — | — | 1 UNRESOLVED, 1 INCONCLUSIVE_DISCLOSED |
| V2 (12 metrics) | 12 | — | — | — | — |
| K1 (32 cells) | 20 | 3 | 2 | 7 | — |
| K2 (8 cells, update time) | 8 | — | — | — | query time descriptive, ±1.3 % |
| KL (4 cells) | — | — | — | 4 | — |
| M1, G (10 metrics, option cost) | 10 | — | — | — | — |
| A (4 metrics, option cost) | 3 | — | 1 | — | — |
| Q, default mode (Q1–Q5) | 5 | — | — | — | — |
| Q-K4 (Q1–Q5) | 5 | — | — | — | — |
| B4 (23 deciding cells) | 23 | — | — | — | 2 descriptive cells not PASS (below) |

Plan §4.2a: no pairs are added to resolve an INCONCLUSIVE result. Plan §7: nothing is
re-collected to improve one.

### REGRESSION: K1 `cluster-forest` (core update paths, against v1.3.0)

Metric `workload_wall_ns`, 12 pairs, interval `[r(3), r(10)]` (96.14 %), threshold 10 %.

| Cell (100 000 nodes) | v1.3.0 median | Candidate median | Median change | Interval | Class |
|---|---|---|---|---|---|
| `chain-split-rejoin` | 114.40 ms | 131.89 ms | +15.3 % | [+14.4, +15.8] % | **REGRESSION** |
| `cycle-alternatives` | 130.93 ms | 152.13 ms | +16.3 % | [+15.6, +17.1] % | **REGRESSION** |
| `sustained-churn-path` | 117.49 ms | 139.20 ms | +18.4 % | [+17.8, +18.7] % | **REGRESSION** |
| `components-join-split` | 18.70 ms | 21.83 ms | +16.3 % | [+0.9, +18.0] % | INCONCLUSIVE |
| `hub-alternatives` | 0.961 ms | 1.005 ms | +5.3 % | [+3.5, +6.8] % | TIMER_LIMITED |
| `sustained-churn-blocks`, `dense-bridge-churn`, `redundant-bridge-churn` | | | | | PASS |

The other engines (`compact-bfs`, `ett`, `hdt`) have no K1 REGRESSION. K2 `cluster-forest`
update time is PASS at 10⁵ (+0.5 %) and 10⁶ vertices (+0.4 %).

**Likely cause (not verified by measurement).**
- #270 (974f288) is the only `knotrel-core` change in the release.
- In `crates/knotrel-core/src/cluster_forest.rs` it keeps a running `list_bytes` counter.
  Every list push and removal on the update path computes `vec_bytes` before and after the
  mutation.
- The K1 families that regress are the ones dominated by link and cut churn on level lists.
- This report does not profile the cause. Plan §7: if the regression has a code cause, the
  fix goes back to development, and only the cells whose code path it changes are
  re-collected, by amendment.

**CF5 statements (plan §10, D5).** A REGRESSION in an engine reopens the affected CF5
conclusion. The `cluster-forest` C3/C4 limitations and any CF5 statement on `cluster-forest`
update cost therefore no longer carry as v1.3.0 evidence for 1.4.0 until this is resolved.

### REGRESSION: V1 `core_sparse_traversal_10k_compact-workspace_warmed`

Frozen v1.0.0 experiment A rule, 24 pairs, `[r(7), r(18)]`, tolerance 10 %.

| Metric | v1.3.0 median | Candidate median | Median change | Interval | Status |
|---|---|---|---|---|---|
| `workload_wall_ns` (primary) | 5.228 ms | 5.766 ms | **+11.1 %** | [+6.3, +17.6] % | INCONCLUSIVE interval, median above tolerance → cell **REGRESSION** |
| `connected_p99_ns` | | | +6.7 % | [0.0, +9.5] % | PASS |
| `peak_rss_bytes` | | | −0.3 % | [−0.3, +0.3] % | PASS |

The `compact-bfs` counterpart of the same workload is PASS (−2.0 %, [−4.7, +2.2] %). Both
`core_sustained_churn_10k` cells are PASS.

The plan made the core cells deciding again because the core write paths changed (§4.1).
The diff confirms that no `connected` function or the query scratch changed: the D6
exclusion holds, and section 3's check passed at the freeze. The traversal workload's query
code is therefore unchanged. The remaining differences in this binary are the extra engine
field and the counters on the build path. Code layout is a known source of noise in A/B runs
on this host. This report does not separate the two.

### INCONCLUSIVE (paired, 12 pairs)

| Cell | Metric | `ref` arm | `cand` arm | Median | Interval | Threshold |
|---|---|---|---|---|---|---|
| K1-cluster-forest-components-join-split-v1-100000 | `workload_wall_ns` | v1.3.0, 18.70 ms | candidate, 21.83 ms | +16.3 % | [+0.9, +18.0] % | 10 % |
| K1-compact-bfs-chain-split-rejoin-v1-100000 | `workload_wall_ns` | v1.3.0, 60.39 ms | candidate, 49.36 ms | −4.7 % | [−45.2, +40.6] % | 10 % |
| A1-rate | `requests_per_s` (cost = `ln(ref/cand)`) | gateway identity, no rate limit, 29 375/s | gateway identity, `KNOTREL_RATE_LIMIT=1000000/s`, 32 077/s | +0.1 % | [−14.6, +12.4] % | 10 % |

- **`compact-bfs` `chain-split-rejoin`** varies between pairs on both arms. Its interval
  spans ±45 %, so the run says nothing in either direction.
- **A1-rate throughput** varies between pairs on both arms, and the arm medians differ in
  the direction of a gain. The same cell's p99 is PASS: +1.6 %, [−14.0, +17.0] %, against a
  25 % threshold. No `rate_limited` answer was seen (arm check, plan §4.2).

### TIMER_LIMITED (no class counted, plan §4.2a)

In each case the class would change if the interval were widened by the calibrated
measurement limit `E`. Every median change is within ±1 %, except `cluster-forest`
`hub-alternatives` at +5.3 %.

| Cell | Median | Interval | `E` |
|---|---|---|---|
| K1-ett-chain-split-rejoin | −1.0 % | [−2.4, −0.2] % | 20.1 µs on 0.34 ms |
| K1-ett-components-join-split | −0.5 % | [−1.3, +1.4] % | 20.1 µs on 0.38 ms |
| K1-ett-cycle-alternatives | −0.2 % | [−1.1, +0.6] % | 40.1 µs on 0.66 ms |
| K1-ett-hub-alternatives | −0.5 % | [−2.5, +0.9] % | 60.1 µs on 0.71 ms |
| K1-ett-sustained-churn-path | −0.1 % | [−2.1, +1.1] % | 100.1 µs on 1.72 ms |
| K1-hdt-hub-alternatives | +0.3 % | [−2.3, +1.4] % | 60.1 µs on 0.77 ms |
| K1-cluster-forest-hub-alternatives | +5.3 % | [+3.5, +6.8] % | 60.1 µs on 0.96 ms |
| KL-R-churn-fresh-hub-100k | +0.6 % | [−0.3, +1.4] % | 12.0 ms on 184 ms |
| KL-R-churn-fresh-sparse-100k | +0.7 % | [+0.3, +1.0] % | 12.0 ms on 173 ms |
| KL-R-churn-same-sparse-100k | +0.5 % | [+0.2, +1.1] % | 12.0 ms on 110 ms |
| KL-R-churn-toggle-sparse-100k | +0.3 % | [−0.8, +0.8] % | 9.2 ms on 86 ms |

The `ett` K1 families were TIMER_LIMITED in CF5 and v1.3.0 too (carried item, plan §10).

### V1: UNRESOLVED and INCONCLUSIVE_DISCLOSED (same classes as v1.3.0)

| Cell | Primary | Supporting metric without a verdict |
|---|---|---|
| `http_standalone_batch_b1_compact_bfs`: UNRESOLVED | `window_duration_ns` PASS, +0.8 % [−6.0, +7.1] % | request p99 INCONCLUSIVE, −1.2 % [−44.0, +65.4] % |
| `http_lifecycle_compact_bfs_small`: INCONCLUSIVE_DISCLOSED | `time_to_ready_ms` INCONCLUSIVE, −6.4 % [−17.6, +17.1] % | (query p99 PASS, RSS PASS +8.0 % [+5.7, +10.2] %) |

`b64` is PASS this time. Its v1.3.0 UNRESOLVED came from RSS.

### Option costs on the candidate (M1, G, A; plan §4.2, all PASS but A1-rate throughput)

The percentage is the cost of the `cand` configuration over the `ref` configuration. For p99
it is `ln(cand/ref)`, and for throughput `ln(ref/cand)`. Thresholds are 10 % for throughput
and 25 % for p99.

| Cell | `ref` arm → `cand` arm | Throughput cost | p99 cost |
|---|---|---|---|
| M1-read | no budget → `KNOTREL_MEMORY_BUDGET=8 GiB` | +0.1 % [−0.0, +0.8] | −1.2 % [−2.0, +0.9] |
| M1-write | no budget → 8 GiB budget | **+5.2 %** [+5.1, +5.4] | +4.9 % [+4.4, +5.2] |
| G1-read | `/v1/batch` default graph → `/v1/graphs/{id}/batch` created graph | +1.9 % [+1.1, +3.5] | −39.7 % [−40.6, −39.0] |
| G1-write | same | +0.1 % [−0.1, +0.3] | −0.2 % [−0.9, +0.1] |
| G2-feeder | `/v1/feeder/events` default graph → `/v1/graphs/{id}/feeder/events` | +2.4 % [+0.1, +3.6] | −24.8 % [−31.1, −21.3] |
| A1-rate | gateway identity → plus rate limit (never reached) | +0.1 % [−14.6, +12.4] **INCONCLUSIVE** | +1.6 % [−14.0, +17.0] |
| A1-audit | gateway identity, audit off → `KNOTREL_AUDIT=all` | +0.8 % [+0.7, +1.1] | +0.8 % [+0.4, +1.3] |

The memory budget costs about 5 % of mixed-write throughput: the growth reservation per batch
under the graph lock (#159). This is within the threshold. The lower p99 on the per-graph
read and feeder routes is a measured difference between the two arms. This report does not
explain it.

### Q and Q-K4 (absolute rules, unchanged)

| Mode | C=0 (rows/s) | C=16 | Share (≥ 50 %) | C=64 | Share (≥ 25 %) | Q3 |
|---|---|---|---|---|---|---|
| default | 163 842 | 100 656 | **61.4 %** | 75 242 | 45.9 % | **PASS** |
| `KNOTREL_MAX_CONCURRENT_QUERIES=4` | 174 835 | 115 554 | 66.1 % | 77 621 | 44.4 % | PASS |

- Q1, Q2, Q4 and Q5 are PASS in both modes.
- Q5 compares query throughput and p99 against the v1.3.0 server in the same session.
  - Default mode: the candidate's throughput is ×1.32 (C=16) and ×1.12 (C=64), and its p99 is
    ×0.84 at both.
  - K=4: ×1.28 and ×1.17, with p99 ×0.60 and ×0.54 (`analysis/q-evaluation.json`,
    `analysis/q-k4-evaluation.json`).
- The v1.3.0 figures (47.9 % default and 53.9 % K=4 at C=16) remain the historical
  reference from a different session. They are not a paired comparison.

### B4 (lifecycle, absolute rule against the plain arm on the candidate)

All 23 deciding cells are PASS (`analysis/b4-analysis.md`). The hub 10k `events` cell (D2 of
v1.3.0) is +5.5 % [+4.5, +7.1] % against 25 %. It stays outside the deciding set, with no
verdict on the requirement. The two descriptive cells repeat the v1.0.0–v1.3.0 disclosures,
against their frozen non-equivalent references:
- `import-high` sparse 10k: REGRESSION, +379 % [+365, +391] %;
- `ops` sparse 100k: INCONCLUSIVE, +20.5 % [+16.6, +26.9] % against 25 %.

## New surfaces: descriptive figures with correctness gates (plan §4.3)

All figures come from one host. **Every durable figure is a property of this host's APFS
volume and internal SSD** (`F_FULLFSYNC`), not of knotrel alone. Medians are over the
observations, with sample sizes in `analysis/storage-summary.json`. A percentile is not a
confidence interval.

**Host sync (FS):** 1 000 `F_FULLFSYNC` of a 4 KiB append took p50 3.01 ms, p99 4.04 ms and
max 23.1 ms.

### Correctness gates: all passed

| Gate | Where | Checked |
|---|---|---|
| No lost acknowledged write; recovery to the last synced record before `ready` | D3: 4 engines × 2 tails × 3 | 24 restarts after `SIGKILL`. Counts, commit position and 95 045 `connected` answers equal the union-find over acknowledged batches. The in-flight batch was never acknowledged, and was accepted as applied or not (A4) |
| Restore at the right commit; `ready` only after the restore | B2: restore, replace and drill | 18 restores. Commit position equals the backup's end position. 155 717 answers correct |
| Snapshot restore at the right position; no `ready` before the feeder's barrier | P1: 4 engines × 3 | 12 restarts. `source_position` and answers equal the snapshot process (same oracle SHA-256). `sync_status` was not `ready` before the barrier |
| Reload equals the state at unload | M2, M3 | 438 M2 reloads (K = 2, 16, 128, plus 5 of the 100 000-node graph) and 80 M3 reloads, against the client's acknowledged writes |
| Accounting gate after restart | M4(c) | `hdt`, `cluster-forest` |

No A5 retry was exhausted. `503 busy` occurred only in D4 with
`KNOTREL_WAL_CHECKPOINT_BYTES=1 MiB`: 73 busy refusals over 25 567 logical requests (25 640
attempts), each retried once. For the 38 requests that met a busy, end-to-end latency
including the wait was p50 37.9 ms and p99 51.1 ms. D1 (183 001 logical requests), D2
(2.6 M), the other D4 configuration and B1 (26 108) had no busy refusal.

### D, durable writes

**D1, acknowledgment latency and throughput** (100 000 nodes, 20 s window, 3 observations,
0 errors):

| Target | Clients | Batch | Batches/s | Ops/s | p50 | p95 | p99 | Log bytes/op |
|---|---|---|---|---|---|---|---|---|
| default | 1 | 1 | 324 | 324 | 3.31 ms | 4.16 ms | 4.52 ms | 67 |
| default | 4 | 1 | 337 | 337 | 11.87 ms | 13.14 ms | 16.26 ms | 67 |
| default | 16 | 1 | 347 | 347 | 47.98 ms | 52.78 ms | 56.07 ms | 67 |
| default | 1 | 64 | 294 | 18 832 | 2.73 ms | 4.48 ms | 4.79 ms | 19.75 |
| default | 4 | 64 | 329 | 21 066 | 11.41 ms | 12.97 ms | 14.06 ms | 19.75 |
| default | 16 | 64 | 407 | 26 067 | 39.56 ms | 49.59 ms | 52.81 ms | 19.75 |
| created (`mode: durable`) | 16 | 64 | 344 | 22 032 | 45.70 ms | 55.60 ms | 58.13 ms | 19.75 |

- **Writes are serialized at about one sync per batch.** The acknowledged batch rate stays at
  about 300–400/s from 1 to 16 clients, near the host's sync rate (1 / 3.0 ms). Latency grows
  roughly in proportion to the number of clients.
- **Group commit is not visible in throughput on this host.** At 16 clients the batch rate is
  1.07× (batch 1) and 1.38× (batch 64) the single-client rate. Larger batches are the
  effective lever: 26 067 ops/s at batch 64.
- **Share of acknowledgment latency in the sync.** At 1 client and batch 1, p50 3.31 ms
  against a host sync p50 of 3.01 ms, so about 91 %.
- This confirms, as a measured figure, the preliminary group-commit observation of the
  duration trial (plan §14).
- These figures inform ADR 0019 decision 4 (the deferred `interval` policy). The report makes
  no recommendation by itself.

**D2, readers behind writers** (12 readers with `connected` batches of 8; 3 observations):
- Without writers: read p50 0.22 ms, p99 1.76 ms, 33 414 reads/s.
- With 4 writers at batch 64: read p50 10.45 ms, p99 18.13 ms, 1 136 reads/s, alongside
  330 writes/s.

Readers wait for the sync queued ahead of them (ADR 0019). On this host that costs about
×10 in read p99 and ×0.03 in read throughput.

**D3, crash recovery to ready** (`SIGKILL`, spawn to `/ready` 200, 3 observations):

| Engine | Short tail (17 records) | Long tail (60.1 MiB, 43 records) |
|---|---|---|
| `compact-bfs` | 76 ms | 239 ms |
| `ett` | 172 ms | 335 ms |
| `hdt` | 200 ms | 373 ms |
| `cluster-forest` | 134 ms | 400 ms |

Process-kill RPO is 0 acknowledged writes lost, by the gate. RTO is the time above.

**D4, WAL and checkpoints** (16 clients, batch 64, 60 s):

| `KNOTREL_WAL_CHECKPOINT_BYTES` | Batches/s | p50 | p99 | Checkpoints | Checkpoint duration (median) | Write p99 during / outside a checkpoint | Data directory |
|---|---|---|---|---|---|---|---|
| 1 MiB | 426 | 39.85 ms | 52.62 ms | 238 | 90 ms | 54.6 / 50.0 ms | 11.8 → 43.9 MiB (max 46.3) |
| 0 (automatic off) | 436 | 36.01 ms | 48.75 ms | 0 | — | — / 48.8 ms | 4.7 → 36.3 MiB, all log |

- **Checkpoint cost.** At 1 MiB a checkpoint runs about every 0.25 s. It adds about 4 ms to
  write p99 while it runs, and costs about 2 % of throughput against no checkpoints.
- **Checkpoint windows.** These come from the snapshot directory's temporary file, sampled
  by the runner.
- **WAL retention.** In both configurations the WAL kept 2 files and grew steadily, to
  35.5 MiB and 36.3 MiB; it never shrank.
- **Disk bound.** No log segment was removed within 60 s, so this run did not exercise
  segment removal after a checkpoint, or disk returning below a bound. Recorded as an
  observation for #158; no gate is attached to it.

### M, memory budgets and residency (approved defaults)

**M2, cold loads** (128 durable graphs of 10 000 nodes, all unloaded):

| Simultaneous first requests | p50 | p99 | Max | `memory_busy` / `request_timeout` |
|---|---|---|---|---|
| K = 2 | 7.6 ms | 7.7 ms | 7.7 ms | 0 / 0 |
| K = 16 | 25.7 ms | 50.2 ms | 50.2 ms | 0 / 0 |
| K = 128 | 198 ms | 400 ms | 401 ms | 0 / 0 |

The first request to the 100 000-node graph took 42 ms (5 cold loads). Loads proceed 2 at a
time, as configured, and queue the rest well within the 30 s request timeout.

**M3, working set above the budget** (40 graphs, budget for about 32, 8 clients, 180 s each):

| Order | Requests/s | p50 | p99 | Loads/min | Unloads/min | Seconds above the high watermark | Eviction batch (median) | Refusals |
|---|---|---|---|---|---|---|---|---|
| cyclic | 1 072 | 6.10 ms | 18.27 ms | 7 881 | 7 870 | 179 of 183 | 1 | none |
| random | 1 873 | 0.39 ms | 29.39 ms | 11 524 | 11 553 | 180 of 184 | 2 | 2 `memory_busy`, 3 `memory_budget_exceeded` |

The eviction defect found in the duration trial (plan §14) did not recur: both phases served
every client to the end, with 80 reloads checked. Pressure stays above the high watermark
for practically the whole run, and the server evicts and reloads about 130–190 graphs per
second. A cyclic order defeats LRU, as expected. The 3 `memory_budget_exceeded` refusals in
the random phase are counted codes (A2; the runner's `COUNTED_CODES`) on writes, which were
not acknowledged.

**M4, accounted bytes against RSS:**
- **(a) Small graphs:**
  - 100 graphs of 100 nodes: RSS 95.8 MiB against 7.2 MiB accounted.
  - 1 000 graphs: RSS 871 MiB against 71.7 MiB accounted.
  - That is about **0.9 MB of RSS per graph** against the fixed 64 KiB per graph. This
    confirms the preliminary RSS observation (A1, P2): the per-graph windows are not
    accounted yet (`docs/http-api.md`).
- **(b) One graph of 100 000 nodes:** RSS above the empty server, divided by the graph's
  accounted bytes:
  - `compact-bfs` 2.13;
  - `ett` 1.35;
  - `hdt` 1.44;
  - `cluster-forest` 1.34.
  Size the margin between a global budget and a cgroup limit accordingly.
- **(c) Cut-heavy sequence near the graph budget:**
  - `hdt` overshot the upfront bound by at most 1.04 MB (1.1 % of its 94.1 MB budget) and
    refused 192 batches with `memory_budget_exceeded`.
  - `cluster-forest` had no overshoot and no refusal.
  - The overshoot is reported, not gated (ADR 0023).

### B, backup and restore

**B1, backup** (5 observations, all `201`):

| Size | Wall time | Backup size | Peak RSS | Server CPU |
|---|---|---|---|---|
| 100 000 nodes, with 4 writers | 706 ms | 16.7 MiB | 66 MiB | 0.26 s |
| 1 000 000 nodes, quiescent | 852 ms | 41.0 MiB | 313 MiB | 0.82 s |

At 100 000 nodes, the write p99 of the 4 concurrent writers was 20.3 ms during the backup,
against 14.8 ms outside it. The median gap between the backup request and its consistency
point is 2 688 commit positions. That is the loss-of-data-directory RPO component that
knotrel adds to the operator's backup interval. At 10⁶ nodes there is no concurrent writer,
by design (A4).

**B2, restore** (5 observations; drill 3):

| Operation | Wall time | Peak RSS | Temporary disk |
|---|---|---|---|
| Restore into a new graph, 100 000 nodes | 473 ms | 114 MiB | 16.7 MiB |
| Restore into a new graph, 1 000 000 nodes | 1 852 ms | 450 MiB | 41.0 MiB |
| Replace in place, 100 000 nodes | 647 ms | 157 MiB | 16.7 MiB |
| Drill (kill, delete the data directory, start empty, restore), 100 000 nodes | 163 ms from spawn to restored | | |

**B3, RPO and RTO** (definitions as in plan §4.3):
- **Process kill:** RPO 0 acknowledged writes (D3 gate). RTO 76–400 ms, by engine and tail
  (D3).
- **Loss of the data directory:** RPO is the writes acknowledged after the backup's
  consistency point (operator's interval, plus a median gap of 2 688 positions under 4
  writers). RTO is 163 ms (drill) for 100 000 nodes.

### P, persisted catalog and created graphs

**P1, snapshots of created `source_managed` graphs** (100 000 nodes, 3 observations): the
snapshot took 44 ms for every engine and is 4.1 MiB.

Restart, time to `catching_up` and to ready after the barrier:

| Engine | Time to `catching_up` | Time to ready |
|---|---|---|
| `compact-bfs` | 51 ms | 52 ms |
| `ett` | 136 ms | 137 ms |
| `hdt` | 155 ms | 156 ms |
| `cluster-forest` | 91 ms | 92 ms |

While the graph restored, the runner saw `200` with `sync_status` `stale` and `503
unavailable`, as amendment A6 aligns (knotrel#286). It never saw `409`. The v1.3.0 N1
figures for the default graph are context only.

**P2, startup with many catalogued graphs** (3 restarts each; creation is setup):

| Catalog | Spawn to `/ready` | Startup RSS | Catalog size |
|---|---|---|---|
| 100 empty `source_managed` | 40 ms | 92 MiB | 10 KiB |
| 1 000 empty `source_managed` | 87 ms | 856 MiB | 104 KiB |
| 10 000 empty `source_managed` (P2X, after the closing swap reading) | 707 ms | 8.30 GiB | 1.0 MiB |
| 1 000 durable graphs of 100 nodes, no budget | 3 327 ms | 867 MiB | 97 KiB |
| 1 000 durable graphs of 100 nodes, with a budget (loaded on demand) | 18.5 ms | 12 MiB | 97 KiB |

- **P2X swap.** P2X recorded no swap activity of its own.
- **RSS per catalogued graph.** About 0.85–0.87 MiB at every size (A1). The `KNOTREL_MAX_GRAPHS`
  default of 10 000 needs about 8.3 GiB of RSS when every graph is empty.
- **Effect of a memory budget.** With a budget, bounded residency makes startup ×180
  faster and RSS ×70 smaller for durable graphs.

## For the maintainer (dispositions requested on knotrel#188)

1. **K1 `cluster-forest`, 3 REGRESSIONs (+15 to +18 %), plus the INCONCLUSIVE fourth family
   (+16.3 %).** Plan §6 and §7 offer two paths:
   - fix it, re-qualifying only the cells whose code path the fix changes, by amendment;
   - accept it by name in the release notes.
   The likely cause is #270's list-byte bookkeeping in `cluster_forest.rs`. This is
   unverified.
2. **V1 `core_sparse_traversal_10k_compact-workspace_warmed`, REGRESSION (+11.1 %
   [+6.3, +17.6] %).** It runs unchanged query code: fix or accept by name.
3. **INCONCLUSIVE:** K1 `compact-bfs` `chain-split-rejoin` and A1-rate throughput.
4. **TIMER_LIMITED:** 11 metrics (7 K1, 4 KL), all within the measurement limit, with no
   class.
5. **V1 `b1` UNRESOLVED and lifecycle small INCONCLUSIVE_DISCLOSED.** Accept with disclosure
   as in v1.3.0, or not.
6. **B4 descriptive cells and hub 10k `events`.** These repeat the v1.3.0 dispositions; is
   that confirmed?
7. **Descriptive findings for the release notes:**
   - durable write rate is bounded by the host sync, and group commit is not visible in
     throughput;
   - about 0.9 MB of RSS per graph is not covered by the 64 KiB accounting;
   - no WAL segment was removed within 60 s even with 1 MiB checkpoints, so segment removal
    is not yet measured;
   - `hdt` overshoots its graph budget by 1.1 % (ADR 0023).

## Notes on the analysis

- **Analyzers.** All are the frozen tools of ed339ffc, run once after the session:
  - `analyze_cf5.py`: V2, K1, K2, KL, M1, G, A;
  - `analyze_v100q_a.py`: V1;
  - `analyze_lifecycle_qualification.py` for B4. It was run with `--expect-only B4`, the
    equivalent and atomic references and `compact-bfs`. The expected multipliers SHA-256
    were `a81664bd…03ec`, knotrel rev `be53ba3` and probes rev `fea4f718`. It accepted the
    run.
  - Q and Q-K4 were evaluated by `run_q.sh` inside the session.
- **New script.** `scripts/analyze_v140q_storage.py` (added with this report) summarizes the
  storage runner's records into `analysis/storage-summary.json`.
  - It classifies nothing.
  - It re-checks `oracle_wrong == 0` on every gated record.
  - It derives D4 checkpoint windows from the snapshot directory and M3 eviction batches from
    unload timestamps (≤ 5 ms apart = one pass).
- **Raw evidence** stays on the host under the campaign directory until archiving
  (AGENTS.md, evidence retention). That covers the session, the preparatory freeze 56b1a622,
  its prepare log and trial outputs, and the trial on `be53ba3`.
