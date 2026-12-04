# v1.4.0 qualification: release decision record

Two separate statements, which should not be confused:

1. **Campaign: attempt 1, REPORTED** ([report](REPORT.md)). Candidate `be53ba3` was measured
   against v1.3.0 on one Apple M3 host on 2026-12-04, in a single conforming session of
   3 h 48 min under the 6.0 h cap. The preparatory freeze 56b1a622 (candidate `31fb2a8`)
   collected no data.
2. **Qualification of candidate `be53ba3` for v1.4.0: PENDING the maintainer's
   dispositions** on [knotrel#188](https://github.com/knotrel/knotrel/issues/188).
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

Pending. They will be recorded here, verbatim in substance, from knotrel#188, for every
item in the report's section "For the maintainer".

## Release-level outcome

Pending. No tag and no publication follow from this record.
