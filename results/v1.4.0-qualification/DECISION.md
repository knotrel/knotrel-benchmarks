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
2. **Qualification for v1.4.0: QUALIFIED AGAINST v1.3.0 WITH EXCEPTIONS** (maintainer,
   2026-12-04, on [knotrel#188](https://github.com/knotrel/knotrel/issues/188)). The
   candidate is **`15eb118`**. Every exception is accepted by name or with disclosure in
   [Dispositions](#dispositions), with its class, metric and interval or measurement limit.
   - **Items 1–3 and 5 are resolved** with PASS in R1. Of the 10 `cluster-forest` K cells on
     `15eb118`, **9 are PASS and 1 is TIMER_LIMITED** (`hub-alternatives`).
   - **Item 4 is a REGRESSION accepted by name** (+11.1 % in attempt 1). The +5.5 % of R1 is
     descriptive.
   - **No correctness gate failed** in attempt 1 or in R1.

   As measured in attempt 1, on `be53ba3` (the historical record, before the dispositions):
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
| Candidate confirmed | `15eb118`, by the maintainer on 2026-12-04 |
| Release commit | knotrel `4b82cdd89f3d8d4dbcde77cacc71435b006b2be5` (knotrel#288). Against `15eb118`, `crates/`, `Cargo.toml`, `Cargo.lock`, `integrations/` and `rust-toolchain.toml` differ only by the version bump 1.3.0 → 1.4.0 (version lines) and documentation (crate READMEs and `//!` lines, no doctest added), as plan §2 allows |
| Released | not yet: tag, signature and publication are a separate maintainer decision |

## Dispositions

From the maintainer on 2026-12-04, approving the recommended path on
[knotrel#188](https://github.com/knotrel/knotrel/issues/188) ("Sì, procedi"). The item
numbers 1–11 are those of the disposition request on knotrel#188, which split the report's
section "For the maintainer" (numbered 1–7) into single items.

| # | Item | Disposition |
|---|---|---|
| 1–3 | K1 `cluster-forest` `chain-split-rejoin`, `cycle-alternatives`, `sustained-churn-path`: REGRESSION | **(a) Fix in knotrel**: confirm the cause (#270's per-mutation `list_bytes` bookkeeping, not yet verified) and fix it. Then re-collect the K cells whose code path the fix changes, by amendment R1 ([PLAN §15](PLAN.md#15-amendment-r1-targeted-re-collection-after-attempt-1-2026-12-04-drafted-before-any-re-collection)). |
| 4 | V1 `core_sparse_traversal_10k_compact-workspace_warmed`: REGRESSION, +11.1 % [+6.3, +17.6] | **Accepted by name in the release notes, as a code-placement effect** (maintainer, 2026-12-04). The disposition was to accept it only if no cause in knotrel's code is found. The [investigation](R1-item4-investigation.md) found none: the hot query function compiles to identical code in both arms, only its alignment differs, and the difference disappears when both arms are aligned. The REGRESSION stays as measured. In R1 the cell's figure is reported next to attempt 1 and decides nothing (PLAN §15.3, case 3). **Open product question, not decided here:** whether knotrel pins hot-loop alignment in its release profile. |
| 5 | K1 `cluster-forest` `components-join-split`: INCONCLUSIVE | Follows items 1–3: it is re-collected with them in R1. |
| 6–11 | Other INCONCLUSIVE, TIMER_LIMITED, V1 UNRESOLVED and INCONCLUSIVE_DISCLOSED, B4, A5 | Decided on 2026-12-04: see [Final dispositions](#final-dispositions-2026-12-04). |
| | Release-note wording of the descriptive findings | Decided on 2026-12-04: see [Notes for operators](#notes-for-operators). |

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

**New item from R1:** V1 HTTP batch `b64` was PASS in attempt 1 and is UNRESOLVED in R1.
Its disposition is in the next section.

## Final dispositions (2026-12-04)

From the maintainer on 2026-12-04, on
[knotrel#188](https://github.com/knotrel/knotrel/issues/188): "Confermo `15eb118` come
candidato della v1.4.0 e accetto la qualifica contro v1.3.0 con eccezioni." Each result is
kept with its class, metric and interval or measurement limit. **Measured on** says which
candidate produced it: R1 on `15eb118`, or attempt 1 on `be53ba3`, carried to `15eb118` over
a path the diff `be53ba3..15eb118` leaves unchanged.

### Items 1–5

| Item | Measured on | Class, metric, interval | Disposition |
|---|---|---|---|
| 1–3, 5: K1 `cluster-forest` `chain-split-rejoin`, `cycle-alternatives`, `sustained-churn-path`, `components-join-split` | `15eb118` (R1) | PASS, `workload_wall_ns`: −0.1 % [−0.2, +0.3], −0.2 % [−0.6, +0.0], −0.2 % [−0.5, +0.1], −0.2 % [−0.7, +0.8] | **Resolved.** The 10 `cluster-forest` K cells on `15eb118`: **9 PASS, 1 TIMER_LIMITED** (`hub-alternatives`, +0.4 % [−1.1, +1.9], limit 60.1 µs on 0.95 ms) |
| 4: V1 `core_sparse_traversal_10k_compact-workspace_warmed` | `be53ba3` (attempt 1) | REGRESSION, `workload_wall_ns` +11.1 % [+6.3, +17.6] (tolerance 10 %) | **Accepted by name**, as a code-placement effect. R1 on `15eb118`: +5.5 % [+1.3, +9.8], **descriptive** |

### Uncertain outcomes and timer limits: accepted with disclosure

| Result | Measured on | Class, metric, interval or limit |
|---|---|---|
| K1 `compact-bfs` `chain-split-rejoin` | `be53ba3` | INCONCLUSIVE, `workload_wall_ns` −4.7 % [−45.2, +40.6] (threshold 10 %) |
| A1-rate throughput (rate limit never reached) | `be53ba3` | INCONCLUSIVE, `requests_per_s` cost +0.1 % [−14.6, +12.4] (threshold 10 %); its p99 is PASS, +1.6 % [−14.0, +17.0] (threshold 25 %) |
| K1 `ett` `chain-split-rejoin` | `be53ba3` | TIMER_LIMITED, −1.0 % [−2.4, −0.2], E = 20.1 µs on 0.34 ms |
| K1 `ett` `components-join-split` | `be53ba3` | TIMER_LIMITED, −0.5 % [−1.3, +1.4], E = 20.1 µs on 0.38 ms |
| K1 `ett` `cycle-alternatives` | `be53ba3` | TIMER_LIMITED, −0.2 % [−1.1, +0.6], E = 40.1 µs on 0.66 ms |
| K1 `ett` `hub-alternatives` | `be53ba3` | TIMER_LIMITED, −0.5 % [−2.5, +0.9], E = 60.1 µs on 0.71 ms |
| K1 `ett` `sustained-churn-path` | `be53ba3` | TIMER_LIMITED, −0.1 % [−2.1, +1.1], E = 100.1 µs on 1.72 ms |
| K1 `hdt` `hub-alternatives` | `be53ba3` | TIMER_LIMITED, +0.3 % [−2.3, +1.4], E = 60.1 µs on 0.77 ms |
| K1 `cluster-forest` `hub-alternatives` | `15eb118` (R1) | TIMER_LIMITED, +0.4 % [−1.1, +1.9], E = 60.1 µs on 0.95 ms (attempt 1 on `be53ba3`: +5.3 % [+3.5, +6.8]) |
| KL-R-churn-fresh-hub-100k | `be53ba3` | TIMER_LIMITED, +0.6 % [−0.3, +1.4], E = 12.0 ms on 184 ms |
| KL-R-churn-fresh-sparse-100k | `be53ba3` | TIMER_LIMITED, +0.7 % [+0.3, +1.0], E = 12.0 ms on 173 ms |
| KL-R-churn-same-sparse-100k | `be53ba3` | TIMER_LIMITED, +0.5 % [+0.2, +1.1], E = 12.0 ms on 110 ms |
| KL-R-churn-toggle-sparse-100k | `be53ba3` | TIMER_LIMITED, +0.3 % [−0.8, +0.8], E = 9.2 ms on 86 ms |
| V1 `http_standalone_batch_b1_compact_bfs` | `be53ba3` | UNRESOLVED: primary `window_duration_ns` PASS, +0.8 % [−6.0, +7.1]; request p99 INCONCLUSIVE, −1.2 % [−44.0, +65.4] |
| V1 `http_lifecycle_compact_bfs_small` | `be53ba3` | INCONCLUSIVE_DISCLOSED: `time_to_ready_ms` −6.4 % [−17.6, +17.1] |

The 11 TIMER_LIMITED metrics are the 7 K1 and 4 KL rows above, with no class counted (plan
§4.2a). The K1 `cluster-forest` `hub-alternatives` row is the one measured on `15eb118`.

### V1 `b64`

**Accepted as PLAN §15.3 provides; both outcomes are published.**
- **Attempt 1, on the unchanged path (`be53ba3`): PASS**, and this is the class. Peak RSS
  +7.9 % [+6.1, +10.9].
- **R1, the descriptive repetition (`15eb118`): UNRESOLVED.** The primary metric is PASS,
  −1.4 % [−8.0, +1.2], and request p99 is PASS, −2.5 % [−7.5, +3.9]. Sampled peak RSS has a
  median of +7.0 % and an interval of [+6.1, +25.4] %, against a +20 % threshold.

### B4 and A5

Both measured on `be53ba3`.
- **B4:** the 23 deciding cells are PASS, confirmed. The descriptive cells keep their
  disclosures against the frozen non-equivalent references:
  - `import-high` sparse 10k: REGRESSION, +379 % [+365, +391];
  - `ops` sparse 100k: INCONCLUSIVE, +20.5 % [+16.6, +26.9] against 25 %.
- **Hub 10k `events`:** stays outside the qualified scope. Its +5.5 % [+4.5, +7.1] is
  descriptive.
- **A5 retries:** accepted as recorded. In D4 with `KNOTREL_WAL_CHECKPOINT_BYTES=1 MiB`
  there were 73 `busy` refusals over 25 567 logical requests (25 640 attempts), each retried
  once, and no retry was exhausted. The report keeps the latency including the wait: for the
  38 requests that met a busy, p50 37.9 ms and p99 51.1 ms.

### Notes for operators

For the release notes, measured on `be53ba3` on the qualification host:
- **Durable writes.** On the host tested, disk sync limited durable writes, and no throughput
  gain from group commit was observed.
- **Memory per graph.** The fixed accounting share is 64 KiB per graph. The observed RSS is
  about 0.85–0.87 MiB per empty graph.
- **`hdt` budget.** `hdt` exceeded its observed graph budget by 1.1 % (at most 1.04 MB of
  94.1 MB), as ADR 0023 allows; it is reported, not gated.
- **WAL.** No segment removal was observed in the 60-second window. The time to reclaim the
  space is still to be quantified.

## Release-level outcome

**v1.4.0 is qualified against v1.3.0 with the exceptions above, on candidate `15eb118`.**
The maintainer authorised merging this record and preparing the release once review and CI
are green. The release commit may differ from `15eb118` only as plan §2 allows: version
strings, crate documentation and knotrel's own `Cargo.lock` lines. Signing, pushing the tags
and publishing are a separate maintainer decision.
