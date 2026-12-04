# v1.4.0 qualification: release decision record

Two separate statements, which should not be confused:

1. **Campaign: attempt 1, REPORTED** ([report](REPORT.md)). Candidate `be53ba3` was measured
   against v1.3.0 on one Apple M3 host on 2026-12-04, in a single conforming session of
   3 h 48 min under the 6.0 h cap. The preparatory freeze 56b1a622 (candidate `31fb2a8`)
   collected no data.
2. **Qualification for v1.4.0: PENDING.** Dispositions for items 1–5 are recorded below
   (a fix, then the targeted re-collection R1 on a new candidate; item 4 accepted by name). Items 6–11 are still
   open on [knotrel#188](https://github.com/knotrel/knotrel/issues/188).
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
| Measured candidate | knotrel `be53ba398906cd2793ebb2db258bd8157049a3a6` (main after knotrel#286) |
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

Item 4 no longer blocks the release, because it is accepted by name. Items 1–3 and 5 remain blocking until R1 is
collected and reported, or until the maintainer accepts an item by name.

## Release-level outcome

Pending. No tag and no publication follow from this record.
