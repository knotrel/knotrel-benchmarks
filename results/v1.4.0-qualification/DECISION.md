# v1.4.0 qualification: release decision record

Two separate statements, which should not be confused:

1. **Campaign: attempt 1 and re-collection R1, both REPORTED.**
   - **Attempt 1** ([report](REPORT.md)): candidate `be53ba3` was measured against v1.3.0 on
     one Apple M3 host on 2026-12-04, in a single conforming session of 3 h 48 min under the
     6.0 h cap. The preparatory freeze 56b1a622 (candidate `31fb2a8`) collected no data.
   - **R1** ([report](REPORT-R1.md)): candidate `15eb118` (`be53ba3` + knotrel#287), measured
     on 2026-12-04 in a conforming session of 43 min under the 1.5 h cap. It covered the 10
     `cluster-forest` K cells, the 11 `cluster-forest` storage observations, and V1, which
     decides nothing.
2. **Qualification for v1.4.0: PENDING.** Items 6–11, the new V1 `b64` item from R1, and the
   release-note wording are still open on
   [knotrel#188](https://github.com/knotrel/knotrel/issues/188).
   - **Items 1–3 and 5 are resolved.** All 10 `cluster-forest` K cells are PASS on
     `15eb118`, except `hub-alternatives`, which stays TIMER_LIMITED.
   - **Item 4 is accepted by name.**
   - **No correctness gate failed** in attempt 1 or in R1.

   As measured in attempt 1, on `be53ba3`:
   - **Not "all gates PASS".** Four deciding items are REGRESSION against v1.3.0:
     - K1 `cluster-forest` `chain-split-rejoin`, `cycle-alternatives` and
       `sustained-churn-path`;
     - V1 `core_sparse_traversal_10k_compact-workspace_warmed`.
   - **These block the release under plan §6** until each one is fixed and re-qualified, or
     accepted by name in the release notes.
   - **Without a verdict:** 3 INCONCLUSIVE items, 11 TIMER_LIMITED metrics, 1 V1 UNRESOLVED
     and 1 V1 INCONCLUSIVE_DISCLOSED.
   - **No correctness gate failed.** No acknowledged write was lost, no restore landed at
     the wrong commit, and no `ready` was reported too early.

Every class, interval and threshold stands as computed. Nothing is converted into PASS and
nothing is measured again to improve a result (plan §4.2a, §7).

## What was measured

| | |
|---|---|
| Measured candidate, attempt 1 | knotrel `be53ba398906cd2793ebb2db258bd8157049a3a6` (main after knotrel#286) |
| Measured candidate, R1 | knotrel `15eb1180b658e024b9fe7ae42a7b7a9f8e7a4bdb` (`be53ba3` + knotrel#287, `cluster_forest.rs` only). Every result outside R1's scope is carried from attempt 1, over paths the diff leaves unchanged ([REPORT-R1](REPORT-R1.md#results-carried-from-attempt-1-on-be53ba3)) |
| Reference | published knotrel v1.3.0, tag `v1.3.0` = `63f2cba98f884bede6c739cf79f182f4d3331e5c` |
| Released | not yet. The release commit may differ from the candidate only as plan §2 allows (version strings, crate documentation, knotrel's own `Cargo.lock` lines) |

## Dispositions

From the maintainer on 2026-12-04, approving the recommended path on
[knotrel#188](https://github.com/knotrel/knotrel/issues/188) ("Sì, procedi"). The item
numbers are those of the report's section "For the maintainer" and of the disposition
request.

| # | Item | Disposition |
|---|---|---|
| 1–3 | K1 `cluster-forest` `chain-split-rejoin`, `cycle-alternatives`, `sustained-churn-path`: REGRESSION | **(a) Fix in knotrel**: confirm the cause (#270's per-mutation `list_bytes` bookkeeping, not yet verified) and fix it. Then re-collect the K cells whose code path the fix changes, by amendment R1 ([PLAN §15](PLAN.md#15-amendment-r1-targeted-re-collection-after-attempt-1-2026-12-04-drafted-before-any-re-collection)). |
| 4 | V1 `core_sparse_traversal_10k_compact-workspace_warmed`: REGRESSION, +11.1 % [+6.3, +17.6] | **Accepted by name in the release notes, as a code-placement effect** (maintainer, 2026-12-04). The disposition was to accept it only if no cause in knotrel's code is found. The [investigation](R1-item4-investigation.md) found none: the hot query function compiles to identical code in both arms, only its alignment differs, and the difference disappears when both arms are aligned. The REGRESSION stays as measured. In R1 the cell's figure is reported next to attempt 1 and decides nothing (PLAN §15.3, case 3). **Open product question, not decided here:** whether knotrel pins hot-loop alignment in its release profile. |
| 5 | K1 `cluster-forest` `components-join-split`: INCONCLUSIVE | Follows items 1–3: it is re-collected with them in R1. |
| 6–11 | Other INCONCLUSIVE, TIMER_LIMITED, V1 UNRESOLVED and INCONCLUSIVE_DISCLOSED, B4, A5 | **Open** with the maintainer. Their attempt 1 results stand as measured. |
| | Release-note wording of the descriptive findings | **Open** with the maintainer. |

Item 4 no longer blocks the release, because it is accepted by name.

**R1 outcome for items 1–3 and 5** ([REPORT-R1](REPORT-R1.md), 2026-12-04, candidate `15eb118`):

| # | Item | Attempt 1 (`be53ba3`) | R1 (`15eb118`) |
|---|---|---|---|
| 1 | K1 `cluster-forest` `chain-split-rejoin` | +15.3 % [+14.4, +15.8] REGRESSION | −0.1 % [−0.2, +0.3] **PASS** |
| 2 | K1 `cluster-forest` `cycle-alternatives` | +16.3 % [+15.6, +17.1] REGRESSION | −0.2 % [−0.6, +0.0] **PASS** |
| 3 | K1 `cluster-forest` `sustained-churn-path` | +18.4 % [+17.8, +18.7] REGRESSION | −0.2 % [−0.5, +0.1] **PASS** |
| 5 | K1 `cluster-forest` `components-join-split` | +16.3 % [+0.9, +18.0] INCONCLUSIVE | −0.2 % [−0.7, +0.8] **PASS** |

- Items 1–3 and 5 are resolved by the fix and no longer block the release.
- The other 6 `cluster-forest` K cells are PASS, or TIMER_LIMITED (`hub-alternatives`).
- The 11 `cluster-forest` storage observations passed every gate.
- The CF5 `cluster-forest` statements are restored for `15eb118` (PLAN §15.3 rule 1).

**New item from R1 (needs a disposition):** V1 HTTP batch `b64` was PASS in attempt 1 and is
UNRESOLVED in R1. Its primary metric and p99 are PASS. Its sampled peak RSS is +7.0 % at the
median, with an interval of [+6.1, +25.4] % against the 20 % threshold. Its path is unchanged,
so attempt 1's PASS stands as the class, and the item is listed under PLAN §15.3 rule 4.

## Release-level outcome

Pending. No tag and no publication follow from this record.
