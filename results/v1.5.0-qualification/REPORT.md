# v1.5.0 qualification: report

Plan: [PLAN.md](PLAN.md), approved on 2026-12-08, with amendments A1–A17 in section 12.
Release decision record: [DECISION.md](DECISION.md). Tracking issue: knotrel#189.

## Summary

- **The candidate is knotrel `5a2d7fd`.** It was measured against v1.4.0 (`b9f8bb6`) on one
  Apple M3 host on 2026-12-08 and 2026-12-09, in three attempts:
  - windows 1 and 2 ran on `f361762` (attempt 1);
  - window 3 ran on `5a2d7fd` (attempt 3).
  - Between `f361762` and `5a2d7fd` only cluster-mode code changed: knotrel #350 and #351.
    Windows 1 and 2 stand for the candidate under amendment A16. A cross-check of the
    single-node arm confirms it (within 4 %).
- **The qualification found two release blockers, both fixed before the final run:**
  1. **Graph loss on drain (attempt 1, `f361762`).** n3 committed 3 of its 10 graphs to n1
     in the catalog and deleted its copies, and n1 never installed them. A C4-only diagnostic
     reproduced it. Fixed in **knotrel #350**.
  2. **etcd connection storm (attempt 2, `5c50998`).** Under 16 concurrent clients on a
     non-owner node, every extra catalog call opened a new TLS connection, and lease renewal
     failed. Fixed in **knotrel #351** (bounded, reused connections, with lanes reserved for
     leases).
- **No correctness gate failed on the candidate.** No acknowledged write was lost (C2, C4,
  D-reg, D3, B), no restore or move landed at the wrong commit, there was no premature
  `ready`, and there was no split owner. The storage oracle found 0 wrong answers in 199 939 pairs.
- **Paired comparisons with v1.4.0 `b9f8bb6`.** These were measured on **`f361762`** (attempt 1)
  and carried to `5a2d7fd` under A16, on the basis of the diff.
  - **PASS:** V2 (6 cells, 12 metrics), G (3 cells), M1F, D-reg ack p99, Q5, and V1 `b8`,
    `b64`, `b256`. The 4 V1 core cells are also PASS, but decide nothing.
  - **Without a verdict, with the dispositions the maintainer confirmed:**
    - D-reg throughput: INCONCLUSIVE, −3.7 % [−9.8, +18.2];
    - V1 `b1`: UNRESOLVED;
    - V1 lifecycle small: INCONCLUSIVE_DISCLOSED, −5.9 % [−17.0, +23.2].
    - The two V1 classes are the same as in v1.3.0 and v1.4.0.
  - **No REGRESSION.**
- **Absolute-threshold checks on the candidate, measured on `f361762`.** These are not
  comparisons with v1.4.0.
  - Q1, Q2 and Q4: PASS.
  - **Q3: FAIL, accepted by the maintainer as a declared exception for v1.5.0.** The feeder
    kept 47.3 % of its unloaded rate at 16 query clients, against a rule of ≥ 50 %. Under
    this load the feeder can fall below half of its own rate.
  - The 61.4 % for v1.4.0 comes from the previous campaign, the v1.4.0 qualification
    (2026-12-04, `be53ba3`). It is not a paired comparison.
  - **Paired Q3 window (diagnostic evidence, pre-registered; this FAIL stays as recorded).** It
    ran v1.4.0 against `5a2d7fd` in one session, 12 ABBA pairs. The supplementary measurement
    closes here, as pre-registered.
    - At C=16 the candidate's events/s changed −1.0 % [−10.1, +12.7] %: INCONCLUSIVE at the
      10 % threshold. At C=64 it changed −5.8 % [−13.5, +1.8] %: INCONCLUSIVE.
    - On the medians, both versions kept 53.6 % at C=16 and met Q3's absolute rule.
    - **The window is NONCONFORMING under A15:** 2 268 swap-outs (37.2 MB), and swap used grew
      by 35.44 MB. It is reported with no rerun (section "Paired Q3 window").
- **Cluster-mode option cost on `5a2d7fd` (cluster on against off, same binary):** C1a PASS.
- **Cluster mode (descriptive):** C2's write pause exceeds the 5 s bound by 4–28 ms, the
  expected NON-PASS. The ownership handover itself took 41–88 ms (10⁵ nodes) and 697–743 ms
  (10⁶ nodes). Every other cluster check is PASS.
- **Amendments:** the maintainer confirmed A13, A14 and A17, and accepted A15 and A16 (2026-12-09; see [DECISION.md](DECISION.md)).
- **Q3 decision (2026-12-09):** declared exception for v1.5.0, official verdict FAIL; the paired window is diagnostic evidence.

## Run

| | |
| --- | --- |
| Host | Apple M3, 16 GB, macOS (Darwin 25.5), no host restart (deviation A2) |
| Reference | v1.4.0, `b9f8bb6` (tag object `50e71722`) |
| Attempt 1 | candidate `f361762`, freeze `a169a5f`; campaign `v1.5.0-qualification-attempt1-f361762-a169a5f` |
| Attempt 2 | candidate `5c50998`, freeze `287543a`; campaign `v1.5.0-qualification-attempt2-5c50998-287543a` |
| Attempt 3 | candidate `5a2d7fd`, freeze `b23a852`; campaign `v1.5.0-qualification-attempt3-5a2d7fd-b23a852` |
| Matrices | unchanged across attempts (SHA-256 in [FREEZE.json](FREEZE.json)) |
| Tooling | as frozen, plus A14 (one freeze record per window) and A17 (C1b preflight retry) |

### Windows and budget (4.0 h total cap)

| Window | Attempt, candidate | Wall | Cap | Outcome | Swap-ins (A15) |
| --- | --- | --- | --- | --- | --- |
| 1: V1, V2, G, M1F | 1, `f361762` | 49 min | 1.25 h | complete | 12 pages, 0.19 MB |
| 2: Q, D-reg, D3, D-reclaim, B, P1 | 1, `f361762` | 44 min | 1.5 h | complete | 55 pages, 0.90 MB |
| 3 | 1, `f361762` | 29 min | 1.25 h | stopped in C4: graph loss on drain | 67 pages, **1.10 MB (flagged)** |
| 3 | 2, `5c50998` | 7.3 min | 1.25 h | stopped in C1b: etcd connection storm | 0 |
| 3: C1a, C1b, C1c, C2, C4, C3 | 3, `5a2d7fd` | 26 min | 1.25 h | complete | 56 pages, 0.92 MB |
| Paired Q3 (extra, authorized; outside the 4.0 h cap) | `5a2d7fd` and v1.4.0 `b9f8bb6` | 27 min | 60 min maximum | complete; **NONCONFORMING under A15**: 2 268 swap-outs, swap used +35.44 MB | 60 pages, 0.98 MB |

- **Total:** 2 h 36 min of the 4.0 h cap for the three windows. The paired Q3 window (27 min)
  was authorized by the maintainer beyond the cap.
- **Swap in the campaign windows:**
  - 461.31 MB of swap was already in use before window 1. It stayed there, and every window
    had 0 swap-outs.
  - Every campaign window conforms to A15, which the maintainer accepted as a documented
    exception for this campaign.
  - Attempt 1's window 3 went over the 1 MB swap-in flag (1.10 MB); attempts 2 and 3
    superseded it.
- **Swap in the paired Q3 window:** it started with 445.31 MB in use. It had 2 268 swap-outs,
  and swap used grew to 480.75 MB, so it is **NONCONFORMING** under A15. It is reported, not
  rerun.
- **Starts that collected no data** are kept as records in the campaign directories:
  - attempt 1: a preflight refusal (another session's process was running), and the run_cf5
    freeze check (fixed by A14);
  - attempt 2: a missing `cli_paths.py` beside the A14 helper.

## Results

The convention follows the plan. Each statistic is the median of the paired log ratios with
the interval `[r(3), r(10)]`, coverage 96.14 %, shown as a percentage. **Positive means the
candidate is worse**: slower, or a higher p99. The thresholds are 10 % for time and
throughput and 25 % for p99.

### V2, G, M1F (window 1, 12 pairs, deciding; candidate measured on `f361762`, against v1.4.0 `b9f8bb6`)

| Cell | Throughput cost | p99 cost | Class |
| --- | --- | --- | --- |
| V2 standalone read95 b1 c4 10k | +0.0 % [−0.4, +0.6] | +0.2 % [−0.3, +1.1] | PASS |
| V2 standalone read95 b8 c16 100k | −0.5 % [−0.9, +0.0] | −0.2 % [−2.1, +1.0] | PASS |
| V2 standalone mixed50 b64 c16 100k | −1.1 % [−1.4, −0.9] | −0.9 % [−1.2, −0.1] | PASS |
| V2 standalone lifecycle50 b8 c16 100k | −0.9 % [−1.5, −0.4] | −0.6 % [−1.0, −0.3] | PASS |
| V2 source-managed read100, import | −1.2 % [−2.5, +0.3] | −1.6 % [−6.1, +1.4] | PASS |
| V2 source-managed read100, events | −0.5 % [−1.4, +1.0] | −1.7 % [−6.8, +4.0] | PASS |
| G1 per-graph read route | −0.4 % [−2.1, +0.8] | −0.6 % [−2.1, +1.2] | PASS |
| G1 per-graph write route | −1.2 % [−1.5, −1.0] | −1.1 % [−1.7, −0.7] | PASS |
| G2 feeder route | −0.3 % [−1.4, +0.9] | −0.9 % [−3.4, −0.2] | PASS |
| M1F memory budget, events | +0.6 % [+0.1, +2.7] | +1.7 % [+0.3, +6.5] | PASS |

### V1 (window 1, frozen v1.0.0 protocol, n = 24, B = v1.4.0 `b9f8bb6`, C = candidate measured on `f361762`)

| Cell | Primary metric | Class |
| --- | --- | --- |
| HTTP standalone b1 | `window_duration_ns` +3.6 % [−6.2, +8.9]; request p99 +29.1 % [−40.4, +73.1] | **UNRESOLVED** |
| HTTP standalone b8 | +2.5 % [−1.0, +6.3] | PASS |
| HTTP standalone b64 | −0.6 % [−2.3, +2.1] | PASS |
| HTTP standalone b256 | −0.3 % [−1.0, +0.9] | PASS |
| HTTP lifecycle small | `time_to_ready_ms` −5.9 % [−17.0, +23.2] | **INCONCLUSIVE_DISCLOSED** |
| 4 core cells (decide nothing, E1) | −1.9 % to +0.7 % | PASS |

- In V1 the sign is the change C against B.
- The core cells' peak RSS is 9.6–9.9 % lower on the candidate.
- b1 is UNRESOLVED because the request p99's interval is wider than its tolerance, while
  the primary metric is PASS.

### Q (window 2, absolute rules, Docker PostgreSQL; candidate measured on `f361762`)

| Criterion | Result | Class |
| --- | --- | --- |
| Q1: L1 G100k C=16, marker p99 ≤ 1 s, max ≤ 3 s | p99 57.7 ms, max 58.4 ms | PASS |
| Q2: no lag growth, retained WAL ≤ +16 MiB | 12 of 12 observations | PASS |
| Q3: L2 G100k, C=16 ≥ 50 % and C=64 ≥ 25 % of C=0 | C=0 179 631 events/s; C=16 85 019 (**47.3 %**); C=64 76 870 (42.8 %) | **FAIL** |
| Q4: time to ready at C=64 ≤ 60 s | 1.23 s | PASS |
| Q5: query rps ≥ 90 % and p99 ≤ 125 % of v1.4.0 | C=16 ×1.11 rps, ×0.83 p99; C=64 ×1.10, ×0.90 | PASS |

- **The three C=16 observations are bimodal:** 84 630, 85 019 and 143 640 events/s.
- **Earlier releases, from the previous campaigns:** the v1.4.0 qualification measured 61.4 %
  (2026-12-04, on `be53ba3`), and the v1.3.0 qualification measured 47.9 %. These are
  historical context, not paired comparisons. The paired window below measures v1.4.0 and
  the candidate in one session.

### Paired Q3 window (added result; NONCONFORMING under A15)

The maintainer authorized this window on 2026-12-09. It is one extra window beyond the 4.0 h
cap, for Q3 only. It was pre-registered in
[Q3-PAIRED-PREREGISTRATION.md](Q3-PAIRED-PREREGISTRATION.md) (commit `c10b4af`, pushed at
2026-12-09T06:23:39Z, before any collection). **The window 2 Q3 FAIL above stays as
recorded.** This result is added beside it.

| | |
| --- | --- |
| Sides | A: candidate `5a2d7fd` (server `eeef82f7…`). B: v1.4.0 `b9f8bb6` (server `10c03853…`). One feeder and one load tool for both (`3d5c81f8…`, `b33b5402…`). These are the attempt 3 campaign binaries, with hashes checked. |
| Cells | `L2 G100k` at C=0, 16 and 64, one invocation per side per pair. The metric is `events_per_sec`. |
| Schedule | 12 pairs, ABBA: the candidate went first in odd pairs. |
| Run | 2026-12-09T06:27:45Z–06:54:42Z: 1 617 s, against a 2 700 s runner cap and a 60 min window maximum. Runner status COMPLETE: 24 of 24 invocations, no failure, no rerun. |
| Preflight | Passed. No other build, benchmark or server process and no container. The 1-minute load average fell below 3 after 45 s (2.81). Thermal level Great. |
| Host, A15 | **NONCONFORMING.** 2 268 swap-outs (37.2 MB at 16 384-byte pages). Swap used grew from 445.31 MB to 480.75 MB (+35.44 MB). 60 swap-ins (0.98 MB). The compressor held 413 706 pages before and 217 307 after. The 1-minute load average was 6.03 at the end, with the benchmark running. Docker Desktop was already running, as in window 2. |
| Scripts as run | `run_q3pair_v150q.sh` and `run_v150q_q3pair.py` from `c10b4af`; `run_v100q_q.py` and `cli_paths.py` from the campaign's frozen checkout. SHA-256 in `CAMP/q3pair/scripts/SHA256SUMS`. |
| Smoke run | One pair, 06:24:29–06:26:46Z, conforming (8 swap-ins, 0 swap-outs). It only checked that both servers run the L2 cells. Preparatory: its figures were not looked at and are not used. |
| Analysis | [analysis/q3pair-evaluation.json](analysis/q3pair-evaluation.json), [analysis/q3pair-swap-activity.json](analysis/q3pair-swap-activity.json). |

**Per pair, events/s and the share kept against C=0.** The order column names the side that
went first.

| Pair | First | A C=0 | A C=16 (kept) | A C=64 (kept) | B C=0 | B C=16 (kept) | B C=64 (kept) | C=16 change, A vs B |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | A | 179 245 | 92 302 (51.5 %) | 78 899 (44.0 %) | 178 939 | 102 629 (57.4 %) | 87 785 (49.1 %) | −10.1 % |
| 2 | B | 163 483 | 102 377 (62.6 %) | 77 535 (47.4 %) | 183 451 | 104 452 (56.9 %) | 76 179 (41.5 %) | −2.0 % |
| 3 | A | 184 159 | 103 286 (56.1 %) | 92 624 (50.3 %) | 147 029 | 90 294 (61.4 %) | 90 920 (61.8 %) | +14.4 % |
| 4 | B | 144 737 | 84 190 (58.2 %) | 74 794 (51.7 %) | 182 975 | 133 269 (72.8 %) | 80 437 (44.0 %) | −36.8 % |
| 5 | A | 170 380 | 89 425 (52.5 %) | 77 273 (45.4 %) | 184 149 | 97 353 (52.9 %) | 95 783 (52.0 %) | −8.1 % |
| 6 | B | 179 388 | 87 777 (48.9 %) | 78 815 (43.9 %) | 166 894 | 122 769 (73.6 %) | 79 879 (47.9 %) | −28.5 % |
| 7 | A | 170 074 | 83 505 (49.1 %) | 103 456 (60.8 %) | 175 866 | 87 609 (49.8 %) | 80 837 (46.0 %) | −4.7 % |
| 8 | B | 174 413 | 90 246 (51.7 %) | 78 681 (45.1 %) | 178 764 | 85 627 (47.9 %) | 82 857 (46.3 %) | +5.4 % |
| 9 | A | 177 671 | 107 998 (60.8 %) | 77 495 (43.6 %) | 178 839 | 88 405 (49.4 %) | 89 618 (50.1 %) | +22.2 % |
| 10 | B | 160 829 | 105 998 (65.9 %) | 82 179 (51.1 %) | 173 909 | 105 981 (60.9 %) | 96 499 (55.5 %) | 0.0 % |
| 11 | A | 182 553 | 96 245 (52.7 %) | 92 964 (50.9 %) | 180 749 | 94 305 (52.2 %) | 99 380 (55.0 %) | +2.1 % |
| 12 | B | 178 914 | 98 658 (55.1 %) | 83 698 (46.8 %) | 179 376 | 87 532 (48.8 %) | 84 427 (47.1 %) | +12.7 % |

**Paired statistic.** This is the pre-registered rule, PLAN §4.4: the median of the 12 log
ratios `ln(ref / cand)`, interval `[r(3), r(10)]`, coverage 96.14 %, m = 10 %. It is shown
as the change in the candidate's events/s against v1.4.0, so negative means the candidate is
slower.

| Level | Median change | Interval | Class |
| --- | --- | --- | --- |
| **C=16 (primary)** | **−1.0 %** | **[−10.1, +12.7] %** | **INCONCLUSIVE** |
| C=0 (descriptive) | −1.5 % | [−7.5, +1.0] % | PASS |
| C=64 (descriptive) | −5.8 % | [−13.5, +1.8] % | INCONCLUSIVE |

- At C=16 the interval's slow end, −10.1 %, just passes the 10 % threshold
  (`r(10)` = 0.106 > ln 1.1 = 0.095). The fast end is +12.7 %.
- **Q3's absolute rule, descriptive, per version in this window:**

  | Version | Median events/s C=0 / 16 / 64 | Kept on medians, C=16 / C=64 | Rule on medians | Pairs meeting the rule |
  | --- | --- | --- | --- | --- |
  | candidate `5a2d7fd` | 176 042 / 94 273 / 78 857 | 53.6 % / 44.8 % | met | 10 of 12 |
  | v1.4.0 `b9f8bb6` | 178 889 / 95 829 / 86 106 | 53.6 % / 48.1 % | met | 8 of 12 |

- **Both versions vary widely at C=16** in this session: the candidate from 48.9 % to 65.9 %
  kept, v1.4.0 from 47.9 % to 73.6 %. The window 2 observations (84 630 / 85 019 / 143 640
  events/s) were bimodal in the same way.
- **This window is NONCONFORMING under A15.** Swap-outs occurred and swap used grew. The
  pre-registration requires reporting with no rerun. The ABBA order exposes both versions to
  the same host drift, but the window does not meet the campaign's host rule. Its class is
  reported as measured, for the maintainer's decision.

### Durable storage (window 2; candidate measured on `f361762`, against v1.4.0 `b9f8bb6`)

- **D-reg (paired, deciding):**

  | Metric | Result | Class |
  | --- | --- | --- |
  | Ack p99 | −0.2 % [−5.3, +6.0] | PASS |
  | Batches/s | −3.7 % [−9.8, +18.2] | **INCONCLUSIVE** |
  | Log bytes per batch | 1 264 in both arms | descriptive |

  The batches/s median favours the candidate, but the upper end of its interval exceeds the
  10 % threshold.
- **Gates:** D-reg, D3-gate, D-reclaim, B-gate and P1-gate are all PASS, with 0 wrong in
  199 939 oracle pairs (108 915 + 47 564 + 19 682 + 23 862).
- **D-reclaim (descriptive)**, with `checkpoint_bytes` = 1 MiB:

  | Arm | Checkpoints | Segment removals | Peak data dir |
  | --- | --- | --- | --- |
  | Candidate | 24 | 95 | 11.4 MiB |
  | v1.4.0 | 222 | 0 | 44.4 MiB |

  This is the #312 fix: reclamation now follows checkpoints. With 16 MiB segments, the
  candidate's write p99 is 63.2 ms against 52.9 ms for v1.4.0.
- **D3 recovery (descriptive):** ready in 302 ms (candidate) and 237 ms (v1.4.0) for the long
  log, and in 88 ms and 76 ms for the short one.
- Details: [analysis/w2-storage-analysis.md](analysis/w2-storage-analysis.md).

### Cluster mode (window 3, attempt 3, `5a2d7fd`)

- **C1a: option cost of cluster mode on the owner path (deciding, paired).**

  | Load | Throughput | p99 | Class |
  | --- | --- | --- | --- |
  | Read95 b8 c16 | −1.4 % [−2.6, +1.3] | −0.8 % [−2.4, +6.9] | PASS |
  | Mixed50 b64 c16 | −1.1 % [−2.9, +1.1] | −3.5 % [−13.4, +3.4] | PASS |

- **C1b: routing to a non-owner node (descriptive; 3 observations per configuration).**

  | Target, clients | Expected answers/s | p99 | etcd CPU per answer |
  | --- | --- | --- | --- |
  | n2 (421 + hint), 1 | 1 097–1 107 | 2.3–2.4 ms | 371–406 µs |
  | n2 (421 + hint), 16 | 5 364–5 530 | 6.7–6.9 ms | 340–352 µs |
  | n1 (owner, 200), 1 | 618–630 | 4.3–4.4 ms | 20–22 µs |
  | n1 (owner, 200), 16 | 1 083–1 125 | 28.1–28.7 ms | 12 µs |

  - Every answer was as expected, with no `503`.
  - The A17 preflight retry was never needed.
  - No node logged a lease-renewal failure.
  - Each 421 answer costs etcd about 350 µs of CPU: the non-owner reads the catalog for
    every misdirected request.
- **C1c, first request through the client:** 0.87 s.
- **C2, planned move under write load (descriptive):**

  | Graph size | Observations | Move | Cutover seen by polling | Write pause |
  | --- | --- | --- | --- | --- |
  | 10⁵ nodes | 5 | 1.02–1.18 s | 41–88 ms | 5.004–5.017 s |
  | 10⁶ nodes | 3 | 7.0–7.3 s | 697–743 ms | 5.016–5.028 s |

  - The write pause is what a writer sees. It follows the server's `Retry-After: 5`, so it
    exceeds the 5 s cutover bound by 4–28 ms in every observation: the expected NON-PASS
    (8 of 8).
  - Published as two figures, as the maintainer confirmed: the ownership handover seen by
    polling (41–88 ms at 10⁵ nodes, 697–743 ms at 10⁶), and the 5 s wait a client observes
    before it retries (`Retry-After: 5`).
  - No acknowledged write was lost, and no move landed at the wrong commit.
- **C4: 3 nodes on a 3-member etcd, 30 graphs of 10⁴ nodes, mixed load (descriptive, gates
  decisive).**
  - **Timings:**
    - One move took 1.01 s.
    - The drain of n3 took 9.02 s on the catalog side and 9.66 s until n3 advertised
      `capacity.graphs` = 0.
    - n2's restart and rejoin took 12.2 s.
    - Owners after the drain: n1 15, n2 15.
  - **Gates:** 15 676 acknowledged batches, 0 lost, 0 unknown outcomes. Exactly one owner
    per graph. No final answer outside the allowed set.
    - The load's router saw 850 intermediate `503 graph_owner_unavailable` and 16
      `503 graph_moving` exchanges, all retried.
    - No `shutting_down` answer occurred, so A13 was not needed.
  - **Finding (descriptive):** at the start of the drain, n3 logged "no node has room for a
    drained graph" for 3 of its 10 graphs. Every node had room for 10 000 graphs. The next
    drain round moved those 3 graphs, about 6 s later. The drain completed, but this warning
    lengthens it.
- **C3: resident capacity, candidate (descriptive).**

  | Step | RSS | Per graph | Probe p99 | Restart: ready / owned |
  | --- | --- | --- | --- | --- |
  | 1 000 empty graphs, cluster off | 39.7 MiB | 33 KiB | 3.0 ms | 27 / 30 ms |
  | 10 000 empty graphs, cluster off | 113.9 MiB | 11 KiB | 3.6 ms | 219 / 222 ms |
  | 2 048 standalone graphs (10⁴ nodes) | 1 923 MiB | 956 KiB | 3.6 ms | — |
  | 1 000 empty graphs, cluster on | 124.5 MiB | 117 KiB | 1.5 ms | 37 ms / **28.1 s** |
  | v1.4.0, 1 000 empty graphs | 881.5 MiB | 895 KiB | 2.8 ms | 83 / 87 ms |

  - Every measured step is safe: 10 000 empty and 2 048 standalone graphs, with no errors
    and no swap.
  - A linear extrapolation, not a measurement, gives about 766 000 empty or 8 800 standalone
    graphs at 8 GiB.
  - **1 000 empty graphs use 22× less memory than in v1.4.0.** The deduplication ring now
    starts empty (#296).
  - **In cluster mode a restarted node owns its graphs again only after 28 s.** Until then
    they are unavailable from it. This looks like the previous lease running out, but this
    report has not confirmed the cause.

## Findings

1. **Graph loss on drain, on `f361762` (fixed in knotrel #350).**
   - In attempt 1's window 3, the C4 drain of n3 timed out after 900 s. n3 logged "the move
     committed; the claim is released" for all 10 of its graphs and deleted its copies. Only
     7 graphs reached n1.
   - A C4-only diagnostic on the same candidate reproduced it, with
     `knotrel_server` / `knotrel_cluster` logs at debug and the etcd catalog kept. For each
     of the 3 lost graphs, the catalog showed:
     - owner n1 at epoch 1 (a completed move ends at epoch 2), and no claim;
     - a migration record n3 → n1 in state `committed`;
     - n1 answering `503 graph_moving` indefinitely.
   - The destination's request loop had treated a move whose installation failed after the
     catalog commit as complete.
   - Evidence:
     - [analysis/attempt1-w3-cluster-status.json](analysis/attempt1-w3-cluster-status.json);
     - [analysis/attempt1-c4-diagnostic-missing-graphs-etcd.txt](analysis/attempt1-c4-diagnostic-missing-graphs-etcd.txt);
     - the campaign directory and `v1.5.0-c4-diagnostic-f361762` on the host.
2. **etcd connection storm under non-owner load, on `5c50998` (fixed in knotrel #351).**
   - In attempt 2's window 3, C1b with 16 clients on the non-owner n2 led both nodes to log
     "lease renewal failed … tls handshake eof".
   - n2's catalog reads failed, and the probe's preflight got
     `503 graph_owner_unavailable`, which stopped the run.
   - Attempt 1 had shown the same warnings, with 6–27 % `503` answers in that
     configuration.
   - The transport kept at most 4 idle HTTP/1.1 connections, so every extra concurrent
     catalog call opened a new TLS connection.
   - On `5a2d7fd`, C1b had no `503` and no lease warning.
3. **Each 421 answer costs about 350 µs of etcd CPU** (C1b). A non-owner reads the catalog
   for every misdirected request. Caching the owner lookup would remove most of this cost.
   This is an observation for a later release.
4. **Transient "no node has room" during a drain** (C4): 3 graphs waited about 6 s for the
   next drain round while every node had ample room.
5. **28 s before a restarted cluster node owns its graphs again** (C3).
6. **`knotrel-client` does not retry `503 shutting_down` on another node** (A13). This is a
   possible client follow-up; it does not block.

## Cross-check for A16 (single-node arm)

C1a's reference arm is the candidate as a single node: a durable graph, cluster mode off.
It was measured on each candidate, in the same configuration.

| Metric | `f361762` (attempt 1) | `5c50998` (attempt 2) | `5a2d7fd` (attempt 3) | Attempt 3 against 1 |
| --- | --- | --- | --- | --- |
| C1a-read requests/s | 1 105 | 1 107 | 1 088 | −1.5 % |
| C1a-read p99 | 28.4 ms | 29.2 ms | 29.0 ms | +1.9 % |
| C1a-write requests/s | 208 | 208 | 206 | −1.2 % |
| C1a-write p99 | 83.3 ms | 82.2 ms | 86.5 ms | +3.9 % |

Every difference is within the plan's thresholds (10 % throughput, 25 % p99). With the diff
(only cluster-mode code), this is the basis for carrying windows 1 and 2.

## Scope of the candidate changes

| Diff | Files | What changes |
| --- | --- | --- |
| `f361762..5c50998` (#350) | 23 | `cluster.rs` (move slots, cluster mode only), `cluster/placement.rs`, `migration/{destination,drain,recovery,requests,source}.rs`; a doc comment in `graphs.rs`; tests, docs, OpenAPI, console types |
| `5c50998..5a2d7fd` (#351) | 4 | `knotrel-cluster/src/etcd/{transport,mod,fake,tests}.rs` |

- `knotrel-core`, `knotrel-runtime`, `knotrel-storage`, the toolchain and `Cargo.lock` are
  unchanged.
- knotrel #359 (test files only) may land on main before the tag. The tagged commit may then
  differ from the candidate `5a2d7fd` by test files only.

## Analysis outputs

All outputs are in [analysis/](analysis/):

- **Window 1:** `w1-cf5-analysis.json`, `w1-v1-analysis.json`.
- **Window 2:** `w2-cf5-analysis.json`, `w2-q-evaluation.json` and
  `w2-storage-analysis.{json,md}`.
- **Window 3 (attempt 3):** `w3-cf5-analysis.json`, `w3-cluster-gates.json`,
  `w3-cluster-records.jsonl` and `w3-storage-analysis.{json,md}`.
- **Earlier attempts and swap:** the attempt 1 and 2 records, and every window's
  swap-activity file.
- **Analyzers:** `analyze_cf5.py`, `analyze_v100q_a.py`, `analyze_v150q_storage.py`
  (`--limit-ns 57.7`), and the cluster runner's own gates.
