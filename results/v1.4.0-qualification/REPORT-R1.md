# v1.4.0 qualification: targeted re-collection R1

Amendment R1 ([PLAN §15](PLAN.md#15-amendment-r1-targeted-re-collection-after-attempt-1-2026-12-04-drafted-before-any-re-collection)),
frozen at [FREEZE-R1.json](FREEZE-R1.json) with the scope record
[R1-scope.json](R1-scope.json). Attempt 1 is reported in [REPORT.md](REPORT.md).

## Outcome

- **Candidate `15eb118` (knotrel#287): of the 10 `cluster-forest` K cells, 9 are PASS and 1
  is TIMER_LIMITED (`hub-alternatives`).**
  - The three REGRESSIONs of attempt 1 (items 1–3) and its INCONCLUSIVE result (item 5) are
    now PASS. Each change is between −0.2 % and −0.1 %, and every interval lies within ±1 %.
  - `hub-alternatives` is TIMER_LIMITED again, at +0.4 % [−1.1, +1.9], with no class counted.
- **No correctness gate failed.**
  - The 11 `cluster-forest` storage observations (D3 ×6, P1 ×3, M4 ×2) passed every check:
    13 gate records, 52 111 oracle pairs, 0 wrong. That is the same oracle set as attempt 1,
    because the seeds are the same.
  - No acknowledged write was lost in D3, no restore landed at the wrong commit, and no
    `ready` came too early in D3 or P1. The storage runner exited 0.
  - Every K cell is COMPLETE under its check: equal trace fingerprints in every K1 pair, and
    the `cf5-core --verify` oracle check in the smoke step.
- **V1 decides nothing (PLAN 15.3, rules 3 and 4).** No V1 cell runs `cluster-forest` code.
  - **Item 4**, already accepted by name, measured +5.5 % [+1.3, +9.8] (PASS) on `15eb118`.
    Attempt 1's REGRESSION stays as measured.
  - **One cell is worse than in attempt 1**, so it is listed for a disposition: HTTP batch
    `b64` was PASS in attempt 1 and is UNRESOLVED in R1.
    - Its primary metric is PASS (−1.4 % [−8.0, +1.2]), and request p99 is PASS
      (−2.5 % [−7.5, +3.9]).
    - Its sampled peak RSS is +7.0 % at the median, with an interval of [+6.1, +25.4] %. That
      interval crosses the 20 % memory threshold.
    - Attempt 1 measured +7.9 % [+6.1, +10.9]. The server's request path is unchanged
      (15.1), so attempt 1's PASS stands as the class.

## Session and validity (PLAN §5, §7)

| | |
|---|---|
| Candidate | knotrel `15eb1180b658e024b9fe7ae42a7b7a9f8e7a4bdb`: `be53ba3` + #287, which changes only `cluster_forest.rs` (+13/−6) |
| Reference | v1.3.0 `3db99e5`; the 4 binaries are attempt 1's, with their SHA-256 checked ([reference-from-attempt1.txt](R1-analysis/reference-from-attempt1.txt)) |
| Session | 2026-12-04, 18:59–19:42 CET, after the maintainer restarted the host: **43 min** against the 1.5 h cap |
| Steps | cf5 exit 0 (V1, then 10 K cells, all COMPLETE); storage exit 0 (D3 68 s, M4 7 s, P1 1 s) |
| Swap | 0 at start; 0 swap-ins and 0 swap-outs during the session |
| Sleep | no Sleep or Wake event (the fixed filter; the log is empty) |
| Thermal | Great before each step; no wait |
| Load | the session waited 256 s, and the 1-minute load was 2.86 at start |

The session is conforming. No criterion of §7 for a host problem applies.

## K: `cluster-forest`, measured on `15eb118` (deciding)

The metric is `workload_wall_ns` for K1 and the update phase for K2, with 12 pairs, interval
`[r(3), r(10)]` (96.14 %) and a 10 % threshold. Each cell is shown with v1.3.0 → candidate, then
the change and its interval.

| Cell | Attempt 1 (`be53ba3`) | R1 (`15eb118`) |
|---|---|---|
| K1 `chain-split-rejoin` (item 1) | 114.4 → 131.9 ms, +15.3 % [+14.4, +15.8] **REGRESSION** | 111.0 → 110.9 ms, −0.1 % [−0.2, +0.3] **PASS** |
| K1 `cycle-alternatives` (item 2) | 130.9 → 152.1 ms, +16.3 % [+15.6, +17.1] **REGRESSION** | 128.8 → 128.5 ms, −0.2 % [−0.6, +0.0] **PASS** |
| K1 `sustained-churn-path` (item 3) | 117.5 → 139.2 ms, +18.4 % [+17.8, +18.7] **REGRESSION** | 118.0 → 117.6 ms, −0.2 % [−0.5, +0.1] **PASS** |
| K1 `components-join-split` (item 5) | 18.7 → 21.8 ms, +16.3 % [+0.9, +18.0] INCONCLUSIVE | 18.6 → 18.7 ms, −0.2 % [−0.7, +0.8] **PASS** |
| K1 `hub-alternatives` | 1.0 → 1.0 ms, +5.3 % [+3.5, +6.8] TIMER_LIMITED | 0.9 → 0.9 ms, +0.4 % [−1.1, +1.9] TIMER_LIMITED |
| K1 `sustained-churn-blocks` | +0.4 % [+0.1, +1.8] PASS | 134.9 → 135.2 ms, −0.0 % [−0.2, +0.6] PASS |
| K1 `dense-bridge-churn` (2 048) | +4.4 % [+4.0, +6.2] PASS | 57.3 → 57.8 ms, +0.9 % [+0.2, +3.3] PASS |
| K1 `redundant-bridge-churn` (2 048) | +5.3 % [+3.2, +7.6] PASS | 58.2 → 59.5 ms, +1.6 % [−0.8, +2.8] PASS |
| K2 update, 10⁵ | +0.5 % [+0.1, +0.9] PASS | 1 219 → 1 219 ms, +0.1 % [−0.6, +0.6] PASS |
| K2 update, 10⁶ | +0.4 % [−0.1, +0.8] PASS | 25.89 → 25.93 s, +0.4 % [−0.4, +0.8] PASS |

K2 query times are descriptive: +0.4 % (10⁵) and −1.0 % (10⁶). Two small effects in attempt 1,
on the dense families (+4–5 %) and `hub-alternatives` (+5 %), are also gone. This fits a cost
paid on every push.

**CF5 statements (PLAN §10, D5; §15.3 rule 1).** Every `cluster-forest` K cell is PASS, or
TIMER_LIMITED with no class counted. So the CF5 `cluster-forest` statements that attempt 1
reopened are restored for `15eb118`, within the measured scope.

## Storage: `cluster-forest` observations on `15eb118` (gates decisive, figures descriptive)

| | Attempt 1 (`be53ba3`) | R1 (`15eb118`) |
|---|---|---|
| Observations | D3 6, P1 3, M4 2 | D3 6, P1 3, M4 2 |
| Gate records / oracle pairs / wrong | 13 / 52 111 / 0 | 13 / 52 111 / 0 |
| D3 recovery to ready, median (short tail / long tail) | 133.9 / 400.3 ms | 126.9 / 392.9 ms |
| P1 snapshot time, median / size | 43.8 ms / 4 300 102 B | 50.5 ms / 4 300 102 B |
| P1 restart to ready, median | 91.7 ms | 81.8 ms |
| M4 (b) accounted bytes, 10⁵ nodes | 39 361 632 | 39 361 632 |
| M4 (b) RSS over empty / accounted | 1.34 | 1.51 |
| M4 (c) accounted, built / after restart | 39 361 632 / 39 361 632 | 39 361 632 / 39 361 632 |

The accounted bytes are identical to the byte. The fix changes when the list counter is updated,
not what it counts. The M4 RSS ratio comes from one sampled observation per release (57.9 MB and
64.7 MB of RSS), so it is descriptive and not a comparison. Details:
[storage-comparison.json](R1-analysis/storage-comparison.json).

## V1, re-collected on `15eb118` (decides nothing)

The frozen v1.0.0 protocol: 24 pairs, `[r(7), r(18)]`.

| Cell | Attempt 1 | R1 | Reading |
|---|---|---|---|
| core sparse traversal, `compact-bfs` | −2.0 % [−4.7, +2.2] PASS | +0.1 % [−5.5, +6.1] PASS | stands |
| core sparse traversal, `compact-workspace` (item 4) | +11.1 % [+6.3, +17.6] **REGRESSION** | +5.5 % [+1.3, +9.8] PASS | attempt 1 stands; accepted by name |
| core sustained churn, `compact-bfs` | −0.0 % PASS | +0.4 % PASS | stands |
| core sustained churn, `compact-workspace` | +0.2 % PASS | −0.3 % PASS | stands |
| HTTP lifecycle small | −6.4 % [−17.6, +17.1] INCONCLUSIVE_DISCLOSED | −5.0 % [−16.5, +17.2] INCONCLUSIVE_DISCLOSED | stands (item 9) |
| HTTP batch b1 | UNRESOLVED (p99 [−44.0, +65.4]) | UNRESOLVED (p99 [−45.5, +79.5]) | stands (item 9) |
| HTTP batch b8 | +3.4 % PASS | +4.2 % PASS | stands |
| HTTP batch b64 | PASS (RSS [+6.1, +10.9]) | **UNRESOLVED** (RSS [+6.1, +25.4]) | **worse: listed for a disposition** |
| HTTP batch b256 | +1.5 % PASS | +0.8 % PASS | stands |

Under 15.3 rule 4, a better R1 class replaces nothing. The figures for item 4 fit the
code-placement finding ([investigation](R1-item4-investigation.md)): the `15eb118` binary is
another layout, and it measures +5.5 % where `be53ba3` measured +11.1 %.

## Results carried from attempt 1 on `be53ba3`

These paths are unchanged by `be53ba3..15eb118`, so their attempt 1 results stand for `15eb118`
(15.1 rule 4; see [REPORT.md](REPORT.md)):
- V2;
- K1 and K2 of `compact-bfs`, `ett` and `hdt`;
- KL, M1, G, A1;
- Q and Q-K4;
- B4;
- D1, D2, D4, M2, M3, B1, B2, P2, P2X;
- the D3, M4 and P1 observations of the other engines, and M4 (a).

They include items 6–11, decided by the maintainer on 2026-12-04 ([DECISION.md](DECISION.md#final-dispositions-2026-12-04)).

## Dispositions (maintainer, 2026-12-04)

The maintainer confirmed `15eb118` as the v1.4.0 candidate and accepted the qualification
against v1.3.0 with exceptions. The full record is in [DECISION.md](DECISION.md#final-dispositions-2026-12-04).
For R1:
1. **Items 1–3 and 5:** resolved with PASS in R1.
2. **Item 4:** the REGRESSION of attempt 1 (+11.1 %) stays, accepted by name. The +5.5 % of
   R1 is descriptive.
3. **V1 `b64`:** accepted as §15.3 provides. Attempt 1's PASS on the unchanged path is the
   class, the R1 UNRESOLVED is the descriptive repetition, and both are published.
4. **Items 6–11 and the release-note wording:** decided; see DECISION.md.

## Analysis

- **Analyzers** (frozen, unchanged): `analyze_cf5.py` on the R1 matrix, and `analyze_v100q_a.py`
  for V1. The storage gates are the runner's own (exit 0), re-counted in
  `storage-comparison.json`.
- **Outputs:** [R1-analysis/](R1-analysis/).
- **Raw evidence:** `evidence/v1.4.0-qualification-R1-15eb118-6ee8d99/` in the private archive.
