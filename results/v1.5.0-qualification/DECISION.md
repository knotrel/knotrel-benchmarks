# v1.5.0 qualification: release decision record

Two separate statements, which should not be confused:

1. **Campaign: REPORTED** ([report](REPORT.md)). The candidate knotrel `5a2d7fd` was measured
   against v1.4.0 on one Apple M3 host on 2026-12-08 and 2026-12-09, in 2 h 36 min of the
   4.0 h cap.
   - Windows 1 and 2 ran on `f361762` (attempt 1) and are carried under A16.
   - Window 3 ran on `5a2d7fd` (attempt 3).
   - Attempts 1 and 2 each stopped in window 3 on a defect, fixed in knotrel #350 and #351.
2. **Qualification for v1.5.0: COMPLETE. Q3 is a declared exception; its verdict stays FAIL.**
   - There is no REGRESSION, and no correctness gate failed on the candidate.
   - On 2026-12-09 the maintainer took these decisions (section "Maintainer decisions"):
     - confirmed A13, A14 and A17;
     - accepted A15 and A16;
     - confirmed the dispositions of D-reg throughput, the two V1 classes and C2.
   - The maintainer accepted Q3 as a declared exception for v1.5.0. The official verdict stays
     **FAIL**: in the qualification window the feeder kept 47.3 % of its unloaded rate at 16
     query clients, under the 50 % target. The paired Q3 window is published as diagnostic
     evidence, and the supplementary measurement closes there, as pre-registered.

**Release commit:** knotrel `0eba04dc446c557c33fe46b329eb36a4614882a8` (knotrel#366; the reproducible-build section of the notes, knotrel#367). Against `5a2d7fd`, `crates/`,
`Cargo.toml`, `Cargo.lock`, `integrations/`, `rust-toolchain.toml` and `console/src` differ only by
the version bump 1.4.0 → 1.5.0, documentation (crate READMEs and `//!` lines), three
`#[cfg(test)]` migration test modules (knotrel #359) and the `include` list of the
`knotrel-cluster` package, which leaves its integration tests and test-only TLS keys out of the
published crate.

Every class, interval and threshold stands as computed. Nothing is converted into PASS and
nothing is measured again to improve a result (plan §6).

## Maintainer decisions (2026-12-09)

The release session relayed these decisions. They are recorded as given.

| Item | Decision |
| --- | --- |
| **A13** | **Confirmed.** The exception covers only `503 shutting_down` from `n2` during its planned restart. On `5a2d7fd` there were none. |
| **A14** | **Confirmed.** One freeze record per window, with the matrix hashes frozen in [FREEZE.json](FREEZE.json): window 1 `bd101dfb…2154957b8`, window 2 `75a67a60…2cca5443`, window 3 `76dd8ce8…f8d41744` (SHA-256 of `v150q-w{1,2,3}-matrix.json`). They are unchanged across the three attempts. |
| **A15** | **Accepted as a documented exception for this campaign.** 461.31 MB of swap was already in use before window 1. Every window had zero swap-outs. Swap-ins per window are in the table below. Attempt 1's window 3 went over the 1 MB flag (1.10 MB) and was superseded by attempts 2 and 3. |
| **A16** | **Accepted** as a carry of the single-node results from `f361762` to `5a2d7fd`, on the basis of the diff. The tables name `f361762` as the commit actually measured. The evidence for each cell is in the A16 table below. Q3 also has a direct paired measurement (the paired Q3 window). |
| **A17** | **Confirmed.** Attempt 2's stop stays visible. The three C1b counts are reported separately (table below). |
| **D-reg batches/s** | **Disposition confirmed:** accept with disclosure. INCONCLUSIVE, −3.7 % [−9.8, +18.2] % (threshold 10 %). Ack p99 PASS. |
| **V1 `b1`** | **Disposition confirmed:** accept with disclosure. UNRESOLVED: primary `window_duration_ns` +3.6 % [−6.2, +8.9] PASS; request p99 +29.1 % [−40.4, +73.1]. |
| **V1 lifecycle small** | **Disposition confirmed:** accept with disclosure. INCONCLUSIVE_DISCLOSED: `time_to_ready_ms` −5.9 % [−17.0, +23.2]. |
| **C2** | **Disposition confirmed:** record as expected. Both figures are published: the ownership handover seen by polling, 41–88 ms at 10⁵ nodes (697–743 ms at 10⁶), and the 5 s wait the client observes before it retries (`Retry-After: 5`; write pause 5.004–5.028 s). |
| **Q3** | **Accepted as a declared exception for v1.5.0. The official verdict stays FAIL:** in the qualification window the feeder kept **47.3 %** of its unloaded rate at 16 query clients, under the 50 % target. The release notes tell operators that under this load the feeder can fall below half of its own rate. The paired window ([Q3-PAIRED-PREREGISTRATION.md](Q3-PAIRED-PREREGISTRATION.md), `c10b4af`; run 2026-12-09, 06:27:45–06:54:42Z) is published as **diagnostic evidence**: at 16 clients **−1.0 % events/s** [−10.1, +12.7] %, with **53.6 %** of the unloaded rate kept by both versions; at 64 clients **−5.8 %** [−13.5, +1.8] %. Both comparisons are `INCONCLUSIVE`. The window is **NONCONFORMING under A15** (37.2 MB of swap-outs). The supplementary measurement closes here, as pre-registered. |
| **Summary** | Q1–Q4 are absolute-threshold checks, not comparisons with v1.4.0. The 61.4 % for v1.4.0 comes from the previous campaign, the v1.4.0 qualification. Both are corrected in the report. |

### A15: swap per window (documented exception)

| Window | Swap in use at start and end | Swap-outs | Swap-ins |
| --- | --- | --- | --- |
| W1, attempt 1 (`f361762`) | 461.31 MB | 0 | 12 pages, 0.20 MB |
| W2, attempt 1 (`f361762`) | 461.31 MB | 0 | 55 pages, 0.90 MB |
| W3, attempt 1 (`f361762`) | 461.31 MB | 0 | 67 pages, **1.10 MB: over the 1 MB flag; superseded by attempts 2 and 3** |
| W3, attempt 2 (`5c50998`) | 461.31 MB | 0 | 0 (stopped in C1b) |
| W3, attempt 3 (`5a2d7fd`) | 461.31 MB | 0 | 56 pages, 0.92 MB |
| Paired Q3 window (extra, 2026-12-09; `5a2d7fd` and v1.4.0) | 445.31 MB at start, 480.75 MB at end | **2 268** | 60 pages, 0.98 MB. **NONCONFORMING under A15** (swap-outs and +35.44 MB of swap used); reported, not rerun |

### A16: evidence for each carried cell

Every cell below was measured on `f361762`.

- **C1a gives experimental support** where the cell exercises the same path. C1a is the
  candidate as a single node, cluster mode off, on a created durable graph of 100 000 nodes,
  under `read95-b8-c16-100k` and `mixed50-b64-c16-100k` on `/v1/graphs/{id}/batch`. It agrees
  between `f361762` and `5a2d7fd` within 4 %: −1.5 %, +1.9 %, −1.2 %, +3.9 %.
- **Elsewhere the diff is the only evidence.** The diff leaves `knotrel-core`,
  `knotrel-runtime`, `knotrel-storage`, `integrations/`, the toolchain and `Cargo.lock`
  unchanged, and changes only server code used in cluster mode.

| Cell | Path exercised | Evidence that it holds for `5a2d7fd` |
| --- | --- | --- |
| V2 standalone `read95-b8-c16-100k`, `mixed50-b64-c16-100k`, `read95-b1-c4-10k` | single-node HTTP request path (reads, batch writes) | diff, **and C1a** |
| V2 lifecycle `lifecycle50-b8-c16-100k` | HTTP request path with lifecycle operations | diff, and C1a for the request path only |
| V2 source-managed `read100-b8-c16-100k`, import and events background | feeder path | **diff only** |
| G1-read, G1-write (created graph, `/v1/graphs/{id}/batch`) | single-node HTTP request path, same route as C1a | diff, **and C1a** |
| G2-feeder | feeder path | **diff only** |
| M1F (events cell with a memory budget) | feeder path | **diff only** |
| V1 HTTP standalone batch `b1`, `b8`, `b64`, `b256` | single-node HTTP request path | diff, **and C1a** |
| V1 HTTP lifecycle small | graph lifecycle (time to ready) | **diff only** |
| V1 core cells (4, decide nothing) | engine only, no HTTP | **diff only** |
| Q1, Q2, Q4, Q5 | feeder path under query load | **diff only** |
| Q3 | feeder path under query load | diff, **and the direct paired Q3 window on `5a2d7fd`** |
| D-reg (ack p99, batches/s) | durable batch writes | diff, and C1a's durable write load (`mixed50-b64` on a durable graph) |
| D3-gate (recovery), D-reclaim, B-gate (backup), P1-gate (snapshot and reload) | durable recovery, reclamation, backup, snapshot | **diff only** |

### A17: the three C1b counts, per attempt

Source: the cluster records of each attempt's window 3, `gates.json` and `raw.jsonl`. In the
table, "n2 non-owner" means the C1b configuration with 16 clients sent to `n2`, which does
not own the graph.

| Attempt | Preflight `503 graph_owner_unavailable` | Non-421 answers during the load (n2 non-owner) | 421 with a wrong or invalid owner hint |
| --- | --- | --- | --- |
| 1, `f361762` (superseded) | 0 (no preflight check then) | 3 289, 10 763, 11 250 in the three 16-client observations (all `503`); 0 at 1 client | 0 (`hint_invalid` 0 in every record) |
| 2, `5c50998` (**stopped**) | **1: the probe's preflight in observation 1, which stopped the run** (no retry existed then) | 3 860 `503` of 52 151 answers in observation 0 (16 clients); 0 at 1 client | 0 |
| 3, `5a2d7fd` | 0 (`harness_503` and `probe_preflight_503` 0 in every record; no retry used) | 0 (`unexpected` 0, `answers_503` 0) | 0 |

Before A17, the tooling's `421_bad_hint` figure added the non-421 answers to the hint count.
In attempts 1 and 2 it therefore showed the 503 counts again. The column above gives the
true hint count, `hint_invalid`, from the same records.

## What was measured

| Result | Measured on | Class |
| --- | --- | --- |
| V2 (6 cells), G (3 cells), M1F | `f361762` (A16) | 20 of 20 metrics PASS |
| V1 b8, b64, b256; 4 core cells (decide nothing) | `f361762` (A16) | PASS |
| V1 `http_standalone_batch_b1_compact_bfs` | `f361762` (A16) | UNRESOLVED |
| V1 `http_lifecycle_compact_bfs_small` | `f361762` (A16) | INCONCLUSIVE_DISCLOSED |
| Q1, Q2, Q4: absolute thresholds, no v1.4.0 arm | `f361762` (A16) | PASS |
| Q5: against v1.4.0 `b9f8bb6` in the same window | `f361762` (A16) | PASS |
| Q3: absolute threshold, no v1.4.0 arm | `f361762` (A16) | FAIL (stays as recorded) |
| Q3 paired window: v1.4.0 `b9f8bb6` against the candidate, same session (added result) | `5a2d7fd` | C=16: −1.0 % [−10.1, +12.7] %, **INCONCLUSIVE**. The window is **NONCONFORMING** (A15: 2 268 swap-outs, swap used +35.44 MB). |
| D-reg ack p99 | `f361762` (A16) | PASS |
| D-reg batches/s | `f361762` (A16) | INCONCLUSIVE |
| D-reg, D3, D-reclaim, B, P1 gates | `f361762` (A16) | PASS (0 wrong of 199 939 oracle pairs) |
| C1a read and write (option cost, 4 metrics) | `5a2d7fd` | PASS |
| C1b, C1c, C2, C4 checks | `5a2d7fd` | 57 PASS, 8 NON-PASS (all C2 write pause), 0 decisive failures |
| C3 resident capacity | `5a2d7fd` | descriptive; every measured step safe |

## Dispositions

These were proposed by the qualification. On 2026-12-09 the maintainer confirmed the dispositions of D-reg throughput, the two V1 classes and C2 (section "Maintainer decisions"). On the same day the maintainer accepted Q3 as a declared exception with its verdict kept as FAIL.

| Item | Class, metric, interval | Proposed disposition |
| --- | --- | --- |
| **Q3**, feeder rate under query load | **Window 2 (stays as recorded):** FAIL: 47.3 % of the C=0 rate at C=16 (rule ≥ 50 %); 42.8 % at C=64 (rule ≥ 25 %, met). C=16 observations 84 630, 85 019 and 143 640 events/s. **Paired window (added, 2026-12-09):** 12 ABBA pairs, v1.4.0 `b9f8bb6` against `5a2d7fd` in one session. C=16 change −1.0 % [−10.1, +12.7] %, INCONCLUSIVE (m = 10 %). C=0 −1.5 % [−7.5, +1.0] % PASS; C=64 −5.8 % [−13.5, +1.8] % INCONCLUSIVE. Kept at C=16 on the medians: 53.6 % for both versions; Q3's rule met by the candidate in 10 of 12 pairs and by v1.4.0 in 8 of 12. **NONCONFORMING under A15** (2 268 swap-outs, swap used +35.44 MB), reported with no rerun. | **Decided 2026-12-09: declared exception for v1.5.0, official verdict FAIL;** the paired window is diagnostic evidence (NONCONFORMING under A15, 37.2 MB of swap-outs). Proposed before the decision: **accept with disclosure** and a documented operating envelope (plan §6.1): at 16 concurrent query clients the feeder kept 47–80 % of its unloaded rate. The plan left Q3 at its v1.4.0 rule and did not measure Q-K4 (D2). `KNOTREL_MAX_CONCURRENT_QUERIES` bounds query concurrency (66.1 % with K = 4 in the v1.4.0 qualification). The feeder change in 1.5 is the deduplication ring and its footprint (#296, #295). The bimodal observations suggest scheduling variance rather than a fixed cost. |
| **D-reg batches/s** | INCONCLUSIVE: cost −3.7 % [−9.8, +18.2] (threshold 10 %). Ack p99 PASS. | **Accept with disclosure.** The median favours the candidate; only the interval's upper end exceeds the threshold. The durable path changed on purpose (#312, 16 MiB segments, reclamation after checkpoints), and D-reclaim shows the intended effect. |
| **V1 b1** | UNRESOLVED: primary `window_duration_ns` +3.6 % [−6.2, +8.9] PASS; request p99 +29.1 % [−40.4, +73.1] | **Accept with disclosure**, as in v1.3.0 and v1.4.0: same class, and the p99 interval at batch size 1 is too wide to decide. |
| **V1 lifecycle small** | INCONCLUSIVE_DISCLOSED: `time_to_ready_ms` −5.9 % [−17.0, +23.2] | **Accept with disclosure**, as in v1.3.0 and v1.4.0. |
| **C2 write pause** | NON-PASS, descriptive: 5.004–5.028 s against the 5 s bound (8 of 8). Cutover seen by polling: 41–88 ms (10⁵ nodes), 697–743 ms (10⁶). | **Record as expected.** The pause is the writer's `Retry-After: 5` wait, not the cutover; no write was lost or misplaced. |

## Amendments A13–A17: the record the maintainer decided on

All five were decided by the release session on the maintainer's delegation. On 2026-12-09
the maintainer confirmed A13, A14 and A17, and accepted A15 and A16 (section "Maintainer
decisions"). Every entry
comes from recorded evidence; nothing is recomputed. Times are UTC.

- Decision times are the commit times of the amendment on this branch.
- Data times are the window start and end recorded in each window's `window.json` and
  `steps.jsonl`.
- No analysis of any campaign data existed before 2026-12-08T22:33:20Z. That is when the
  first analysis files (windows 1 and 2) were written in the attempt 1 campaign's
  `analysis/`.

| Amendment | 1. Previous rule (plan text before the amendment) | 2. Change | 3. Reason | 4. Decided, and data it applies to (UTC) | 5. Changes the comparison with v1.4.0? | 6. Changes a verdict or conformance? Old rule / new rule |
| --- | --- | --- | --- | --- | --- | --- |
| **A13** | §4.5 C4 gate: "no answer other than 200, 421, `503 graph_moving` and `503 graph_owner_unavailable` while a move, drain or rejoin runs. Any other answer is listed." | Also accept `503 shutting_down`, but only as `n2`'s final answer between its stop signal and its restart. These answers are counted separately. | Pre-freeze C4 smoke runs on `166f5e6` got 3 and 51 such answers, all from `n2` in its restart. This is the documented answer of a node that is shutting down: not admitted, safe to retry. | `fd1e89a1`, 2026-12-08T15:21:31Z, before freeze `a169a5f` (20:12:16Z). Applies to C4 in attempt 1's W3 (22:01:45–22:30:56Z; never reached its gates) and attempt 3's W3 (2026-12-09T01:24:17–01:50:31Z). No campaign data had been collected or seen. | No. C4 is candidate-only. | No. On `5a2d7fd`, `shutting_down_total` is 0. The C4 answer gate is PASS under both rules. |
| **A14** | §12 A1: "`FREEZE.json` records each matrix's SHA-256 and the window's cap." `run_cf5.py` got the campaign tool map and checks one top-level `matrix_sha256`. | The window script derives a per-window `freeze-window.json` (that window's matrix, SHA-256 and cap) and `tools.json`, and refuses a matrix that is not frozen. Nothing measured changes. | W1 refused to start: "the matrix is not the frozen one". | `273a4cab`, 2026-12-08T20:26:06Z. Applies to every window from W1 (20:26:19Z). The refused start at 20:24Z collected nothing. No data existed. | No. | No. Orchestration only. Under the old orchestration, no window could start. |
| **A15** | §12 A2: "Any swap-in or swap-out during a window makes it nonconforming." | Conforming means 0 swap-outs and no growth of swap used. Swap-ins are reported; more than 1 MB is flagged. | W1 completed but stopped the chain on 12 swap-ins (192 KB), 0 swap-outs, swap used unchanged at 461.31 MB. The pages had been swapped out before the window. | `f4b7dcce`, 2026-12-08T21:16:30Z. **W1 (20:26:19–21:15:05Z) was already collected.** Its execution state (exits, wall times) and swap counters had been read. No measurement or verdict had been read: the first analysis was written at 22:33:20Z. W2 and every W3 started after the decision. | No. | Conformance only; no value or verdict changes. Old / new:<br>W1 (12 pages): nonconforming / conforming.<br>W2 (55): nonconforming / conforming.<br>W3 attempt 1 (67, 1.10 MB): nonconforming / conforming, flagged, superseded.<br>W3 attempt 2 (0): conforming / conforming.<br>W3 attempt 3 (56): nonconforming / conforming.<br>**Under A2, no window whose results are used conforms, so no cell has a conforming measurement.** The §6.2 swap repeat of W1–W3 needs 4.0 h of caps against 1 h 24 min left, so there is no verdict within the cap. In practice the chain stopped after W1. |
| **A16** | §2: candidate = "knotrel `main` at the freeze" (`f361762`). §6.2: "one valid attempt per window; an identical repeat … only for the recorded host problems … never on the basis of results; a defect goes back to development, and only the cells whose code path the fix changes are collected again, by amendment." | The candidate becomes `5c50998`, then `5a2d7fd`. W3 reruns in full; W1 and W2 of `f361762` stand. Single-node C1a cross-check against `f361762` (10 % / 25 %, else stop). The 4.0 h cap counts every window started. | Graph loss on drain (attempt 1) was fixed in #350. The etcd storm (attempt 2) was fixed in #351. `f361762..5a2d7fd` changes only server code used in cluster mode. Core, runtime, storage, the toolchain and `Cargo.lock` are unchanged. | `352abcac`, 2026-12-08T23:57:39Z. Extended to `5a2d7fd` by `658efffa`, 2026-12-09T01:17:08Z. **W1 and W2 (20:26:19–22:01:43Z) were collected and analysed before both decisions** (analyses at 22:33:20–22:34:30Z, including Q3 FAIL and D-reg INCONCLUSIVE). Attempt 1's W3 (22:01:45–22:30:56Z) was seen: it is the reason. Collected after: attempt 2's W3 (00:05:01–00:12:16Z) and attempt 3's W3 (01:24:17–01:50:31Z). | **Yes.** V1, V2, G, M1F, Q1–Q5, D-reg, D3, D-reclaim, B and P1 compare **`f361762`** with v1.4.0 `b9f8bb6`. C1a compares `5a2d7fd` on/off, with no v1.4.0 arm. C3 compares `5a2d7fd` with v1.4.0. C1b, C1c, C2 and C4 are `5a2d7fd` only. Cross-check, `5a2d7fd` against `f361762`: −1.5 %, +1.9 %, −1.2 %, +3.9 %. | **Yes, for `5a2d7fd`.**<br>New rule: the W1 and W2 verdicts stand for `5a2d7fd`. PASS: V2, G, M1F, Q1, Q2, Q4, Q5, D-reg ack p99, V1 b8/b64/b256, storage gates. Q3 FAIL. D-reg batches/s INCONCLUSIVE. V1 b1 UNRESOLVED. V1 lifecycle INCONCLUSIVE_DISCLOSED.<br>Old rule: every one of these cells is unmeasured on `5a2d7fd`; the verdicts hold for `f361762` only. Repeating W1 and W2 needs 2.75 h of caps against 1 h 24 min left.<br>The W3 cells are on `5a2d7fd` under both rules. |
| **A17** | §4.5 C1b: "Each answer must be 421 with a valid hint naming `n1`. Any other answer is counted and reported." There was no preflight retry: a failed preflight ended the step. The tooling at `287543a` set `421_bad_hint` = `hint_invalid` + `unexpected`. | Preflight retries `503 graph_owner_unavailable` every 0.5 s for up to 10 s and restarts the probe on that answer. The counts are `a17_preflight` and `answers_503`. `421_bad_hint` counts only invalid or wrong-owner hints. Non-decisive. | Attempt 2's W3 stopped on that preflight 503 during the etcd storm. On attempt 1 one count appeared three times (503, transport errors, bad hint). | `0e1c3198`, 2026-12-09T00:15:00Z. Attempt 2's W3 had stopped at 00:12:16Z and was seen. Attempt 1's C1b records had been seen. Applies only to attempt 3's W3 (01:24:17–01:50:31Z), collected after. | No. C1b is candidate-only. | **No change on `5a2d7fd`.** All six `n2` records have `hint_invalid` 0 and `unexpected` 0. Every record has `answers_503`, `harness_503` and `probe_preflight_503` at 0. Old and new `421_bad_hint` are both 0, and all 12 C1b checks are PASS.<br>For reference (superseded attempt 1): `n2-c16` is NON-PASS under both rules; `421_bad_hint` would go from 3 289 / 10 763 / 11 250 to 0. |

### Supporting evidence for A15, A16 and Q3

Everything below is read from recorded evidence. Each source is named in the subsection that
uses it. Nothing is recomputed.

#### A15: swap at each window's start and during the window

**Source.** Each window's `host-before.txt` and `host-after.txt`: `vm_stat` and
`sysctl vm.swapusage`, read before the first step and after the last. The A15
classification is in `swap-activity.json` (`swap-activity-A15.json` for W1). Copies are in
`analysis/*swap-activity*.json`.

- The page size is 16 384 bytes.
- MB means 10⁶ bytes, as in the report.
- The swap file is 2 048 MB in every reading.

| Window | Swap used at start | Swap used at end | Swapins counter, start → end | Swap-ins in the window | Swapouts counter, start → end | Swap-outs in the window |
| --- | --- | --- | --- | --- | --- | --- |
| W1, attempt 1 (`f361762`) | 461.31 MB | 461.31 MB | 143 195 → 143 207 | 12 pages, 196 608 B (0.20 MB) | 331 366 → 331 366 | 0 |
| W2, attempt 1 (`f361762`) | 461.31 MB | 461.31 MB | 143 207 → 143 262 | 55 pages, 901 120 B (0.90 MB) | 331 366 → 331 366 | 0 |
| W3, attempt 1 (`f361762`, superseded) | 461.31 MB | 461.31 MB | 143 266 → 143 333 | 67 pages, 1 097 728 B (1.10 MB, flagged) | 331 366 → 331 366 | 0 |
| W3, attempt 2 (`5c50998`, stopped) | 461.31 MB | 461.31 MB | 143 397 → 143 397 | 0 | 331 366 → 331 366 | 0 |
| W3, attempt 3 (`5a2d7fd`) | 461.31 MB | 461.31 MB | 143 462 → 143 518 | 56 pages, 917 504 B (0.92 MB) | 331 366 → 331 366 | 0 |

- **The swap in use, 461.31 MB, was already there before W1 and never changed.**
- The cumulative Swapouts counter stayed at 331 366 from W1's start to the end of attempt 3:
  nothing was swapped out during any window.
- The counter also did not move between windows. That stretch includes the builds and smoke
  runs of attempts 2 and 3.
- Every swap-in read back a page that had been swapped out before the campaign.
- The report's earlier "0.19 MB" for W1 is 196 608 bytes, which is 0.19 MiB or 0.20 MB.
  It is the same measurement.

#### A16: which commit each single-node result was measured on, and what it was compared against

**Source.**
- The freeze records `a169a5f` and `b23a852` (`candidate`, `reference`).
- PLAN §4.1–4.3 for the arms.
- The window 1 and 2 analyses in `analysis/`.

| Comparison | Window | Candidate measurements collected on | Compared against |
| --- | --- | --- | --- |
| V1 (9 cells, `run_p0_aa.py`, 24 pairs) | W1, attempt 1 | `f361762` (freeze `a169a5f`) | v1.4.0 `b9f8bb6`, built from source, in the same window, paired |
| V2 (6 cells), G (3 cells), M1F | W1, attempt 1 | `f361762` | v1.4.0 `b9f8bb6`, same window, 12 pairs |
| Q1, Q2, Q3, Q4 | W2, attempt 1 | `f361762` | none: absolute rules on the candidate |
| Q5 | W2, attempt 1 | `f361762` | v1.4.0 `b9f8bb6` reference arm in the same window (L1 G100k, C=16 and C=64) |
| D-reg | W2, attempt 1 | `f361762` | v1.4.0 `b9f8bb6`, same window, 12 pairs |
| D3-gate, D-reclaim | W2, attempt 1 | `f361762` | both arms run (`b9f8bb6` too). The gates are judged on the candidate; the times are descriptive. |
| B-gate, P1-gate | W2, attempt 1 | `f361762` | none: candidate-only gates, with v1.4.0's published figures as context |

**None of these was measured on `5a2d7fd`.** They apply to `5a2d7fd` on two grounds.

1. **The diff.**
   - `git diff f361762..5a2d7fd` has no change under any of these paths:
     - `Cargo.lock`;
     - `rust-toolchain.toml`;
     - `crates/knotrel-core`, `crates/knotrel-runtime`, `crates/knotrel-storage`;
     - `integrations/`.
     I checked this read-only in the knotrel checkout.
   - The non-test source it changes:
     - `knotrel-cluster/src/etcd/{transport,mod,fake}.rs` (#351);
     - `knotrel-server/src/cluster.rs` and `cluster/placement.rs`;
     - `knotrel-server/src/migration/{destination,drain,recovery,requests,source}.rs` (#350);
     - `graphs.rs`, a doc comment only (PLAN A16).
   - These modules run only with cluster mode on. Every single-node comparison above runs
     with cluster mode off.
2. **The C1a single-node cross-check.**
   - The C1a reference arm is the candidate as a single node with cluster mode off. It owns a
     created durable graph of 100 000 nodes, under `read95-b8-c16-100k` and
     `mixed50-b64-c16-100k`.
   - It ran in each attempt's W3, in the same configuration.
   - Medians (REPORT, "A16 cross-check"):

   | Metric | `f361762` (attempt 1, freeze `a169a5f`) | `5c50998` (attempt 2, freeze `287543a`) | `5a2d7fd` (attempt 3, freeze `b23a852`) | `5a2d7fd` against `f361762` | A16 bound |
   | --- | --- | --- | --- | --- | --- |
   | C1a-read requests/s | 1 105 | 1 107 | 1 088 | −1.5 % | 10 % |
   | C1a-read p99 | 28.4 ms | 29.2 ms | 29.0 ms | +1.9 % | 25 % |
   | C1a-write requests/s | 208 | 208 | 206 | −1.2 % | 10 % |
   | C1a-write p99 | 83.3 ms | 82.2 ms | 86.5 ms | +3.9 % | 25 % |

**Limits of the cross-check.**
- It compares medians from different windows. It is not a paired comparison.
- It exercises the single-node request path on a created durable graph. It does not exercise
  the feeder path (Q, G2, M1F events), the V1 core cells or the durable recovery, reclaim and
  backup paths.
- For those, the carry rests on the diff alone.

#### Q3: v1.4.0's feeder rate under the same load

- **Not available from this campaign.**
  - The v1.4.0 reference arm in W2 ran only Q5's L1 cells (`L1 G100k C=16` and `C=64`). L1
    uses a fixed writer at about 1 000 changes/s, so it does not measure the feeder rate.
  - Q3's rate comes from the L2 cells (`L2 G100k`, C=0/16/64), which ran on the candidate
    only (`analysis/w2-q-evaluation.json`, `observations`).
  - So no v1.4.0 feeder rate at C=16 or C=64 was measured in the same session.
- **The nearest source is the v1.4.0 qualification**, attempt 1, 2026-12-04
  (`results/v1.4.0-qualification/analysis/q-evaluation.json`, `criteria.Q3`, and
  `candidate_cells`).
  - Its candidate was knotrel `be53ba3`, not the v1.4.0 tag. The v1.4.0 records connect
    them:
    - R1 confirmed `15eb118`, which is `be53ba3` plus knotrel#287 (`cluster_forest.rs` only;
      Q carried).
    - The release commit `4b82cdd` differs from `15eb118` only by the version bump and docs
      (v1.4.0 DECISION.md).
    - The v1.4.0 tag `b9f8bb6` is `4b82cdd` plus two `docs(release)` commits, according to
      the knotrel git log.
  - The figures are `events_per_sec`, which the v1.4.0 report labels rows/s. Each is the
    median of 3 observations, with min–max in brackets:

| L2 G100k | v1.4.0 qualification (`be53ba3`, 2026-12-04) | v1.5.0 W2 (`f361762`, 2026-12-08) |
| --- | --- | --- |
| C=0 | 163 842 [161 343–181 752] | 179 631 [177 927–181 369] |
| C=16 | 100 656 [87 199–119 781], **61.4 %** of C=0 | 85 019 [84 630–143 640], **47.3 %** of C=0 |
| C=64 | 75 242 [56 718–77 582], 45.9 % of C=0 | 76 870 [76 374–81 088], 42.8 % of C=0 |

**Conditions.** Several conditions match:
- the host: the same Apple M3 with 16 GB, per PLAN §2;
- the Q runner and the rule;
- the L2 G100k load, the client counts and 3 observations per cell.

They differ in four ways:
- **Different sessions**, four days apart, so this is not a paired comparison. PLAN §4.1
  calls the v1.4.0 figures historical context.
- **The v1.4.0 session followed a host restart** and had 0 swap-ins and 0 swap-outs. v1.5.0's
  W2 had no restart (A2) and 55 swap-ins.
- **The v1.4.0 build was `be53ba3`**, connected to the tag by the records above.
- **Both releases' C=16 observations vary widely.** Across the two sessions, C=16 ranges
  from 84 630 to 143 640 events/s.

Details for each amendment follow the window times.

Windows that collected data:

| Window | Candidate | Start | End |
| --- | --- | --- | --- |
| W1, attempt 1 | `f361762` | 2026-12-08T20:26:19Z | 21:15:05Z |
| W2, attempt 1 | `f361762` | 2026-12-08T21:17:21Z | 22:01:43Z |
| W3, attempt 1 | `f361762` | 2026-12-08T22:01:45Z | 22:30:56Z (stopped in C4) |
| W3, attempt 2 | `5c50998` | 2026-12-09T00:05:01Z | 00:12:16Z (stopped in C1b) |
| W3, attempt 3 | `5a2d7fd` | 2026-12-09T01:24:17Z | 01:50:31Z |

The two starts before W1 collected nothing: the preflight refusal at 20:23Z and the
`run_cf5` freeze check at 20:24Z. Freeze `a169a5f` was committed at 2026-12-08T20:12:16Z.

### A13: C4 `503 shutting_down` from the restarting node

1. **Previous rule** (PLAN §4.5, C4 gates): "no answer other than 200, 421, `503 graph_moving`
   and `503 graph_owner_unavailable` while a move, drain or rejoin runs. Any other answer is
   listed."
2. **Change.** `503 shutting_down` is also accepted, but only as the final answer of `n2`,
   between its stop signal and the restarted process's start. These answers are counted
   separately (`shutting_down_c4`). The answer from any other node, or outside that interval,
   still fails the gate.
3. **Reason.** Two C4 smoke runs on `166f5e6` (pre-freeze, not campaign data) got 3 and 51
   such answers, all from `n2` inside its planned restart. This is the documented answer of
   a node that is shutting down: the request was not admitted, so it is safe to retry
   elsewhere.
4. **When decided.** `fd1e89a1`, 2026-12-08T15:21:31Z. That is before freeze `a169a5f` and
   before any campaign data.
   - The rule applies to C4 in W3 of attempt 1 (C4 never reached its gates) and of attempt 3
     (C4 ran in 2026-12-09T01:24:17Z–01:50:31Z).
   - No campaign data had been collected or looked at.
5. **Comparison with v1.4.0.** Unchanged. C4 is a candidate-only check.
6. **Effect on measured cells.** None. On `5a2d7fd`, `w3-cluster-gates.json` records
   `shutting_down_total` 0 and `accepted_from_n2_in_restart` 0. The C4 answer gate is PASS
   under both the old and the new rule.

### A14: one freeze record per window

1. **Previous rule** (PLAN §12, A1): "`FREEZE.json` records each matrix's SHA-256 and the
   window's cap."
   - Implemented as one campaign tool map for `run_cf5.py`, which checks a single top-level
     `matrix_sha256`.
2. **Change.** Before its first step, `run_window_v150q.sh` runs `v150q_window_freeze.py`.
   That derives the window's own `freeze-window.json`, with the window's matrix, its SHA-256
   and its cap at the top level, and a `tools.json` naming it. It refuses unless the matrix
   is the frozen one. The candidate, matrices, collectors, seeds and thresholds are
   unchanged.
3. **Reason.** W1 stopped before its first step. `run_cf5.py` refused with "the matrix is
   not the frozen one", because `FREEZE.json` freezes one matrix per window under `windows`.
4. **When decided.** `273a4cab`, 2026-12-08T20:26:06Z.
   - The rule applies to every window of every attempt, from W1 at 20:26:19Z.
   - No data had been collected: the refused start at 20:24Z collected nothing.
   - `6bc54824` (20:29:52Z) only confines the helper's paths. Attempt 1 ran the copy from
     `273a4ca`.
5. **Comparison with v1.4.0.** Unchanged.
6. **Effect on measured cells.** None. It is orchestration only. Under the old
   orchestration, no window could start.

### A15: swap rule (deviation from A2)

1. **Previous rule** (PLAN §12, A2): "**Any swap-in or swap-out during a window makes it
   nonconforming.**"
2. **Change.** A window conforms when it has 0 swap-outs and swap used does not grow.
   Swap-ins are reported for every window, and a window with more than 1 MB of them is
   flagged.
3. **Reason.** W1 completed every step, but the window script stopped the chain on 12
   swap-ins (192 KB) with 0 swap-outs, and swap used stayed at 461.31 MB. The pages read
   back had been swapped out before the window began.
4. **When decided.** `f4b7dcce`, 2026-12-08T21:16:30Z.
   - W1's data was collected before the decision: 20:26:19Z–21:15:05Z.
   - Before the decision, the session read W1's execution state (`cf5/status.json`: exits
     and wall times), its swap counters and the window script's verdict.
   - It read no measurement and no verdict: the first analysis was written at 22:33:20Z.
   - W2 and every W3 started after the decision.
5. **Comparison with v1.4.0.** Unchanged. The rule decides whether a window conforms, not
   what is compared.
6. **Effect on measured windows.** No value or verdict changes; only conformance does.

   | Window | Swap-ins, swap-outs | A2 (old) | A15 (new) |
   | --- | --- | --- | --- |
   | W1, attempt 1 | 12 pages (0.19 MB), 0 | nonconforming | conforming |
   | W2, attempt 1 | 55 pages (0.90 MB), 0 | nonconforming | conforming |
   | W3, attempt 1 | 67 pages (1.10 MB), 0 | nonconforming | conforming, flagged (superseded) |
   | W3, attempt 2 | 0, 0 | conforming | conforming (stopped in C1b) |
   | W3, attempt 3 | 56 pages (0.92 MB), 0 | nonconforming | conforming |

   **Implication under A2.**
   - No window whose results are used would conform: W1, W2 and attempt 3's W3.
   - So no cell of the campaign would have a conforming measurement.
   - PLAN §6.2 allows an identical repeat for swap. Repeating W1, W2 and W3 needs
     1.25 + 1.5 + 1.25 = 4.0 h of caps, against the 1 h 24 min left of the 4.0 h total
     (2 h 36 min used). The campaign could not reach a verdict within its cap.
   - In practice, under A2 the chain stopped after W1 at 21:15Z, and W2 would not have
     started.

### A16: window 3 rerun on the fixed candidates; windows 1 and 2 carried

1. **Previous rule.**
   - PLAN §2: the candidate is "knotrel `main` at the freeze, after the last code change of
     the release", which was `f361762` at freeze `a169a5f`.
   - PLAN §6.2: "one valid attempt per window; an identical repeat of a window only for the
     recorded host problems listed there … never on the basis of results; a defect goes
     back to development, and only the cells whose code path the fix changes are collected
     again, by amendment."
2. **Change.**
   - The candidate becomes `5c50998` (attempt 2, freeze `287543a`), then `5a2d7fd`
     (attempt 3, freeze `b23a852`).
   - W3 (C1a, C1b, C1c, C2, C4, C3) reruns in full. W1 and W2 of attempt 1 on `f361762`
     stand for the candidate.
   - Cross-check: the single-node C1a arm must agree with `f361762` within 10 % (throughput)
     and 25 % (p99), or the campaign stops. The 4.0 h cap counts every window started.
3. **Reason.**
   - Attempt 1's W3 stopped in C4 on graph loss on drain, fixed in knotrel #350
     (`5c50998`).
   - Attempt 2's W3 stopped on the etcd connection storm, fixed in knotrel #351
     (`5a2d7fd`).
   - `git diff f361762..5a2d7fd` changes only server code used in cluster mode
     (`cluster.rs`, `cluster/placement.rs`, `migration/*`, `knotrel-cluster/src/etcd/*`), a
     doc comment in `graphs.rs`, tests, docs, OpenAPI and console types.
   - `knotrel-core`, `knotrel-runtime`, `knotrel-storage`, the toolchain and `Cargo.lock`
     are unchanged.
4. **When decided.** `352abcac`, 2026-12-08T23:57:39Z, for attempt 2. Extended to
   `5a2d7fd` by `658efffa`, 2026-12-09T01:17:08Z.
   - **W1 and W2 data (20:26:19Z–22:01:43Z) was collected, analysed and known before both
     decisions.** Their analyses were written at 22:33:20Z–22:34:30Z, including Q3 FAIL,
     D-reg INCONCLUSIVE and the V1 classes.
   - Attempt 1's W3 data (22:01:45Z–22:30:56Z) was collected and examined: it is the
     reason.
   - Data collected after the decisions: attempt 2's W3 (00:05:01Z–00:12:16Z) and attempt
     3's W3 (01:24:17Z–01:50:31Z).
   - The choice not to repeat W1 and W2 was therefore made with their results known. §6.2's
     "never on the basis of results" governs repeats for host problems. §6.2's own
     defect-fix path ("only the cells whose code path the fix changes … by amendment") is
     the one A16 follows.
5. **Comparison with v1.4.0. Yes, it changes which data is compared.**
   - V1, V2, G, M1F, Q1–Q5, D-reg, D3, D-reclaim, B and P1 compare **`f361762`** against
     v1.4.0 `b9f8bb6`.
   - C1a compares `5a2d7fd` with cluster mode on against `5a2d7fd` with it off; there is no
     v1.4.0 arm.
   - C1b, C1c, C2 and C4 are `5a2d7fd` only.
   - C3 compares `5a2d7fd` with v1.4.0 for 1 000 empty graphs.
   - Cross-check: `5a2d7fd` single-node arm against `f361762`. Requests/s −1.5 % (read) and
     −1.2 % (write); p99 +1.9 % (read) and +3.9 % (write). REPORT, A16 cross-check.
6. **Effect on measured cells.**
   - **New rule:** the W1 and W2 verdicts stand for `5a2d7fd`:
     - V2, G, M1F (20 of 20 metrics), Q1, Q2, Q4, Q5, D-reg ack p99, V1 b8, b64 and b256:
       PASS;
     - Q3: FAIL;
     - D-reg batches/s: INCONCLUSIVE;
     - V1 b1: UNRESOLVED;
     - V1 lifecycle small: INCONCLUSIVE_DISCLOSED;
     - the storage gates: PASS.
   - **Old rule (no A16):** none of these cells has a window on `5a2d7fd`. Their verdicts
     hold for `f361762` only; for `5a2d7fd` every one is unmeasured.
   - Repeating W1 and W2 needs 1.25 + 1.5 = 2.75 h of caps, against the 1 h 24 min left.
   - The W3 cells (C1a, C1b, C1c, C2, C4, C3) were measured on `5a2d7fd` under either rule.
   - Without A16, the campaign could not qualify `5a2d7fd`'s single-node path within the
     4.0 h cap.

### A17: C1b preflight retry and the `421_bad_hint` recount

1. **Previous rule.**
   - PLAN §4.5, C1b: "Each answer must be 421 with a valid hint naming `n1`. Any other
     answer is counted and reported."
   - There was no preflight retry. A failed probe preflight ended the cluster step with
     exit 1.
   - The tooling at `287543a` reported `421_bad_hint` as `hint_invalid + unexpected`.
2. **Change.**
   - Before each C1b load, the harness retries `503 graph_owner_unavailable` every 0.5 s for
     up to 10 s, and restarts the probe if the probe's own preflight got that answer.
   - Every such 503 is counted (`a17_preflight`), and the 503s during the load are reported
     as `answers_503`. Any other preflight answer still fails.
   - `421_bad_hint` now counts only invalid or wrong-owner hints. The check stays
     non-decisive.
3. **Reason.**
   - Attempt 2's W3 stopped in C1b: the probe preflight on n2 got `503
     graph_owner_unavailable` during the etcd connection storm.
   - Separately, on attempt 1, one count of non-421 answers appeared three times: as 503,
     as transport errors, and as bad hints.
4. **When decided.** `0e1c3198`, 2026-12-09T00:15:00Z.
   - Attempt 2's W3 had stopped at 00:12:16Z, and its C1b data had been looked at: it is the
     reason.
   - Attempt 1's C1b records (22:01:45Z–22:30:56Z) had been looked at.
   - The only data collected under A17 is attempt 3's W3, 01:24:17Z–01:50:31Z, after the
     decision.
5. **Comparison with v1.4.0.** Unchanged. C1b is a candidate-only check.
6. **Effect on measured cells.** None on `5a2d7fd`.
   - In `w3-cluster-records.jsonl`, all six `n2` C1b records have `hint_invalid` 0 and
     `unexpected` 0.
   - Every C1b record has `answers_503` 0, `harness_503` 0 and `probe_preflight_503` 0, so
     no retry was used.
   - The old and the new `421_bad_hint` are both 0, and the 12 C1b checks are PASS under
     both rules.
   - For reference only (superseded), on attempt 1 the three `n2-c16` observations were
     NON-PASS under either rule.
     - The old count put 3 289, 10 763 and 11 250 in each of 503, transport errors and
       `421_bad_hint`.
     - The new count would put 0 in `421_bad_hint`, with the 503 and transport counts
       unchanged.

Deviation **A2** (no host restart, preflight checks instead) was approved with the plan,
before the freeze.

## Findings

These came from the qualification:

1. **Graph loss on drain** (`f361762`). It is a release blocker, fixed in **knotrel #350**. It
   was found in attempt 1's window 3 and reproduced by a C4-only diagnostic. On
   `5a2d7fd`, C4 lost no write and drained completely.
2. **etcd connection storm under non-owner load** (`5c50998`). It is a release blocker, fixed
   in **knotrel #351**. On `5a2d7fd`, C1b had no `503` and no lease warning.
3. **For a later release:**
   - each 421 answer costs about 350 µs of etcd CPU, with no cached owner lookup;
   - drain rounds log a transient "no node has room" (3 graphs waited about 6 s);
   - a restarted cluster node owns its graphs again only after 28 s;
   - `knotrel-client` does not retry `503 shutting_down` (A13).

## Tag

knotrel #359 (test files only) may land on main before the tag. The tagged commit may then
differ from the candidate `5a2d7fd` by test files only.

No tag and no publication follow from this record.
