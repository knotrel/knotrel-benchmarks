# v1.5.0 qualification: release decision record

Two separate statements, which should not be confused:

1. **Campaign: REPORTED** ([report](REPORT.md)). The candidate knotrel `5a2d7fd` was measured
   against v1.4.0 on one Apple M3 host on 2026-12-08 and 2026-12-09, in 2 h 36 min of the
   4.0 h cap.
   - Windows 1 and 2 ran on `f361762` (attempt 1) and are carried under A16.
   - Window 3 ran on `5a2d7fd` (attempt 3).
   - Attempts 1 and 2 each stopped in window 3 on a defect, fixed in knotrel #350 and #351.
2. **Qualification for v1.5.0: AWAITING THE MAINTAINER.**
   - There is no REGRESSION, and no correctness gate failed on the candidate.
   - The following need a disposition below:
     - one Q3 FAIL;
     - one INCONCLUSIVE (D-reg throughput);
     - the two V1 classes carried from v1.3.0 and v1.4.0;
     - the descriptive C2 NON-PASS.
   - Amendments A13–A17 need confirmation.

Every class, interval and threshold stands as computed. Nothing is converted into PASS and
nothing is measured again to improve a result (plan §6).

## What was measured

| Result | Candidate | Class |
| --- | --- | --- |
| V2 (6 cells), G (3 cells), M1F | `f361762` (A16) | 20 of 20 metrics PASS |
| V1 b8, b64, b256; 4 core cells (decide nothing) | `f361762` (A16) | PASS |
| V1 `http_standalone_batch_b1_compact_bfs` | `f361762` (A16) | UNRESOLVED |
| V1 `http_lifecycle_compact_bfs_small` | `f361762` (A16) | INCONCLUSIVE_DISCLOSED |
| Q1, Q2, Q4, Q5 | `f361762` (A16) | PASS |
| Q3 | `f361762` (A16) | FAIL |
| D-reg ack p99 | `f361762` (A16) | PASS |
| D-reg batches/s | `f361762` (A16) | INCONCLUSIVE |
| D-reg, D3, D-reclaim, B, P1 gates | `f361762` (A16) | PASS (0 wrong of 199 939 oracle pairs) |
| C1a read and write (option cost, 4 metrics) | `5a2d7fd` | PASS |
| C1b, C1c, C2, C4 checks | `5a2d7fd` | 57 PASS, 8 NON-PASS (all C2 write pause), 0 decisive failures |
| C3 resident capacity | `5a2d7fd` | descriptive; every measured step safe |

## Dispositions

These are proposed by the qualification. Each needs the maintainer's decision.

| Item | Class, metric, interval | Proposed disposition |
| --- | --- | --- |
| **Q3**, feeder rate under query load | FAIL: 47.3 % of the C=0 rate at C=16 (rule ≥ 50 %); 42.8 % at C=64 (rule ≥ 25 %, met). C=16 observations 84 630, 85 019 and 143 640 events/s. | **Accept with disclosure** and a documented operating envelope (plan §6.1): at 16 concurrent query clients the feeder kept 47–80 % of its unloaded rate. The plan left Q3 at its v1.4.0 rule and did not measure Q-K4 (D2). `KNOTREL_MAX_CONCURRENT_QUERIES` bounds query concurrency (66.1 % with K = 4 in v1.4.0). The feeder change in 1.5 is the deduplication ring and its footprint (#296, #295). The bimodal observations suggest scheduling variance rather than a fixed cost. |
| **D-reg batches/s** | INCONCLUSIVE: cost −3.7 % [−9.8, +18.2] (threshold 10 %). Ack p99 PASS. | **Accept with disclosure.** The median favours the candidate; only the interval's upper end exceeds the threshold. The durable path changed on purpose (#312, 16 MiB segments, reclamation after checkpoints), and D-reclaim shows the intended effect. |
| **V1 b1** | UNRESOLVED: primary `window_duration_ns` +3.6 % [−6.2, +8.9] PASS; request p99 +29.1 % [−40.4, +73.1] | **Accept with disclosure**, as in v1.3.0 and v1.4.0: same class, and the p99 interval at batch size 1 is too wide to decide. |
| **V1 lifecycle small** | INCONCLUSIVE_DISCLOSED: `time_to_ready_ms` −5.9 % [−17.0, +23.2] | **Accept with disclosure**, as in v1.3.0 and v1.4.0. |
| **C2 write pause** | NON-PASS, descriptive: 5.004–5.028 s against the 5 s bound (8 of 8). Cutover seen by polling: 41–88 ms (10⁵ nodes), 697–743 ms (10⁶). | **Record as expected.** The pause is the writer's `Retry-After: 5` wait, not the cutover; no write was lost or misplaced. |

## Amendments for the maintainer's confirmation

All five were decided by the release session on the maintainer's delegation.

| | Amendment | Effect on results |
| --- | --- | --- |
| **A13** | C4 accepts `503 shutting_down` only from n2, inside its planned restart, counted separately. `knotrel-client` does not retry it on another node: a possible client follow-up. | None on `5a2d7fd`: no `shutting_down` answer occurred. |
| **A14** | One freeze record per window (`v150q_window_freeze.py`), because `run_cf5.py` checks one matrix. Orchestration only. Attempt 1 ran the helper from `273a4ca`; `6bc5482` only adds path confinement. | None |
| **A15** | Swap rule: a window conforms with 0 swap-outs and no growth of swap used. Swap-ins are reported, and above 1 MB flagged. Deviation from A2. | Window 1 kept: 12 swap-ins, 0.19 MB. Flagged: attempt 1's window 3 (1.10 MB), superseded. |
| **A16** | Window 3 reran on the fixed candidates; windows 1 and 2 of `f361762` stand. The diffs touch only cluster-mode code. The single-node C1a arm agrees within 4 %. The 4.0 h cap counts every window started. | Windows 1 and 2 are carried for `5a2d7fd`. |
| **A17** | C1b's preflight retries `503 graph_owner_unavailable` for up to 10 s and counts every 503. Same change: `421_bad_hint` no longer recounts non-421 answers. | None on `5a2d7fd`: no retry was needed, and no 503 occurred. |

Deviation **A2** (no host restart, preflight checks instead) was approved with the plan.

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
