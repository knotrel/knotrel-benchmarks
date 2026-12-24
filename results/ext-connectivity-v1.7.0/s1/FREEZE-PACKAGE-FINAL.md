# Final freeze package for the maintainer (#15), 2026-12-20

Status: **for the maintainer; not frozen.** It follows the first freeze package
([FREEZE-PACKAGE.md](FREEZE-PACKAGE.md)), which stays unchanged as a record. Every blocker that
package named is now resolved by an approved amendment and a check on the host. The items A10 and
P7 ask for come first: the results of the checks, the final configurations, the time budget, the
disk space and a calendar. Then the record of every amendment and the decisions still open.

**Nothing in this package starts a formal window.** The freeze record (`FREEZE.json`) and the
formal sessions S2–S6 each need the maintainer's explicit approval (PLAN 17, step 8).

## 1. Where the campaign stands

| Item of the first package | Now | Evidence |
| --- | --- | --- |
| Blocker 1: checker fix (D-CHK) | approved (r5 R5-1) and implemented with positive and negative tests (#142). The night's three false positives are re-checked as admissible intermediate states. One more such answer occurred on web-Google today and was classified correctly. | [REVISION-r5.md](../REVISION-r5.md) §2; [SMOKE-NOINDEX-2026-12-20.md](SMOKE-NOINDEX-2026-12-20.md) |
| Blocker 2: background activity (D-BG) | approved (r5 R5-5): `.noindex` directory and settle wait. **8 of 8 smoke observations valid at the first attempt** (the night before: 12 of 15 attempts INVALID, and one FAILED). | [ATTENDED-2026-12-20.md](ATTENDED-2026-12-20.md); SMOKE-NOINDEX |
| D-PG1M: PostgreSQL overload at 1M | approved (R5-2), implemented (#143). The preliminary test passed. In both 1M-class smoke windows, PostgreSQL refused no connection and no observation failed. | [PRE-PGCANCEL-2026-12-20.md](PRE-PGCANCEL-2026-12-20.md); ATTENDED; SMOKE-NOINDEX |
| D-P95, D-AMZ | approved (R5-3, R5-4); rules in PLAN 8.1, 9.1, 12.2, 12.3 | REVISION-r5 §4–5 |
| S1-7 G3 batch path | **pass**: links-only and cuts-only batches at 16 and 256 on both systems; `EXPLAIN` of both forms recorded | ATTENDED |
| S1-10 flush check | **pass**: every durable G1 arm issues one `F_FULLFSYNC` per acknowledged commit. No G1-w split. | ATTENDED |
| Disk (A10, R5-5) | updated accounting; logs compressed and archived; final exports compressed (#147). 56 GB free. | [DISK-2026-12-20.md](DISK-2026-12-20.md); section 5 below |

### Results of the S1 checks

| Check | Result |
| --- | --- |
| S1-1 dispatcher at low rates | pass, except N4J-GDS (1 of 24 steps client-limited) and PostgreSQL late sends at 24–100/s. The lower-bound rule (A3) applies. |
| S1-2 PostgreSQL late sends | cause not found; the thread QoS changes nothing. `--dispatch-qos default` for every arm. Such cells are CLIENT_LIMITED (lower bounds, outside ratios). |
| S1-3 PostgreSQL memory method | FAIL. Upper bound reported; budget compliance `UNRESOLVED` (A4). The method reads 30–31 GB in today's 1M-class PG-CTE observations, while host anonymous memory grows by 4.5–4.9 GB. Nothing is claimed from it. |
| Host-anonymous memory method | FAIL (night): not adopted. Descriptive only. |
| S1-4 logging A/B | `info` costs 15.7 % of R16 throughput. `warn` stays (A6); the cost is published. |
| S1-5 stage L | pass (night and today: drained within the stage, 0 wrong) |
| S1-6 compression | records about 2.8× with zstd; final export about 3.4× (today) |
| S1-7 G3 batch path | pass (above) |
| S1-8 p95 sample at 100k | per-class tails descriptive (R5-3) |
| S1-9 smoke windows | G1 hub 1M, G3 hub 100k, R4-S4 web-Google: COMPLETE, CONFORMING, every answer correct, 0 INVALID from `.noindex`. Warm-up adequate where assessable (night: 1.1–4 %). |
| S1-10 flush check | pass (above) |
| R4-S1 to R4-S4 | pass ([R4-IMPORT.md](R4-IMPORT.md), NIGHT section e, SMOKE-NOINDEX) |

## 2. Final configurations

These are the candidates for the freeze record. The freeze commit records their hashes.

| Item | Value | Since |
| --- | --- | --- |
| Product configuration files | `results/ext-connectivity-v1.7.0/config/`, git tree `3a1231f3ea77b043da887f85a9ce116a22624408`, unchanged | r3 (#130, `2b575769`) |
| Query texts | Cypher `query-s1-shortest.cypher` (S1, `SHORTEST 1`, selected by PLAN 5.4; S2 and S3 kept as exploration records); PostgreSQL `query-p1.sql` (CTE) and `function-p2.sql` (PG-BFS); update paths `updates.sql`, `updates-g3.sql` and `updates.cypher`, all in that tree | r2 review |
| Products | Knotrel 1.7.0 release artifact (aarch64-apple-darwin, `v1.7.0` = `cc2883c7`); feeder 1.7.0 built from the tag; PostgreSQL 18.7 (Postgres.app 2.9.7); Neo4j Community 2026.11.0 with GDS 2026.11.0; Temurin 21.0.13.1+2. Checksums in [PREFREEZE.md](../PREFREEZE.md) §2. | S0 |
| Load tool | `xcomp` built with `--locked` from the freeze commit. Today's smokes used `main` at `8ed6d4b5` (SHA-256 `6fa71ea1…`). No change to `crates/xcomp` or `Cargo.lock` since then. | r5 |
| Load tool settings, one value for every system | `--dispatch-spin-us 1000000`; `--dispatch-qos default`; 2 s deadline with cancel (PostgreSQL `CancelRequest` and Bolt `RESET`, connection kept; Knotrel HTTP/1.1 connection closed and reopened); retries as in TOOLING | r3, r5 |
| Knotrel | `RUST_LOG=warn`; sync policy `always` (`F_FULLFSYNC`) | A6 |
| Check of concurrent stages | admissible intermediate states (PLAN 10.3) | R5-1 |
| G3 stale bound | 1 s, with 250 ms and the literal rule as sensitivity, all published | A1 |
| Retention | `all`, raw records and the final export compressed with zstd, SHA-256 kept | A7, #147 |
| Open-loop rates | generated datasets: S0 rates summary (PLAN 8.1, r3 rule for 1M cells); SNAP graphs: NIGHT section e | r3, r4 |
| G1 open-loop stage length | **15 s** (the PLAN 14 fallback; projection in section 4) | PLAN 14 |
| Campaign directory | a new directory under `evidence/ext-connectivity-v1.7.0-formal.noindex/`; inputs read through symlinks to `s0-2026-12-19/` (section 6, D-IN) | R5-5 |
| Session start | reboot, then `xcomp_settle.py` (600 s at or below 0.5 core, bounded at 3 600 s, outside the cap), then the preflight | R5-5 |
| Window specifications | generated at the freeze from the matrix (PLAN 11) and the seed, with the run order | PLAN 11 |

## 3. Record of amendments

| Revision | Date | Status | Content |
| --- | --- | --- | --- |
| r0 | 2026-12-17 | superseded | first draft |
| r1 | 2026-12-18 | approved (D1–D10, P1–P7) | scope, groups, cap 26 h, review required, pre-freeze package |
| **r2** | 2026-12-18 | **proposed; `PLAN.md` and the campaign page still say "pending the maintainer's confirmation"** | PG-BFS in G1; Q− sub-classes; rates from the G1 main arms; window-length fallback; the resolutions of the independent review (REVIEW.md) |
| r3 | 2026-12-19 | approved (A1–A10) | stale bound, dispatcher, CLIENT_LIMITED, PostgreSQL memory, rate rule, logging, retention, deviations, CPU accounting, archive |
| r4 | 2026-12-19 | approved (R4-1 to R4-5) | SNAP block G1-R, cap 30 h, downloads, restore churn rule |
| r4 (documentation) | 2026-12-20 | no rule changed | section 22, reproduction |
| r5 | 2026-12-20 | approved (R5-1 to R5-5) | admissible intermediate states, cancel at the deadline, tails at 100k, Amazon Q−, `.noindex` and settle wait |

Report revisions, each keeping its previous version:
- `s0/REPORT.md` revision 2 (CPU accounting);
- NIGHT revision r5 (re-check of finding 5);
- ATTENDED revision 1 (only the filtered `fs_usage` trace is cited);
- SMOKE-NOINDEX corrects one figure of ATTENDED (G1 PG-CTE peak 0.19, not 0.18).

Tooling changes since S0, each with tests:
- #128: CPU of processes that start or exit during a stage;
- #132: dispatcher QoS and the host memory method;
- #135: r4 importer and restore rule;
- #137 and #139: preflight;
- #142: R5-1;
- #143: R5-2;
- #145: settle wait and S1-7;
- #147: compressed export;
- #149: `explain` literal arrays.

The six deviations approved under A8 are in TOOLING.md. Deviation 5 had its independent SQL review
(REVIEW-updates-g3.md), and deviation 6 was validated by S1-5.

## 4. Time budget

From today's smoke windows from `.noindex`. Gaps include the untimed oracle checks and the restore.

| Window type | Observations per round (min) | Gaps | Smoke window |
| --- | --- | --- | --- |
| G1, hub 1M | K-CF-D 2.78, PG-CTE 4.00, N4J-CY 3.03: 9.81 min | 41–54 s (29 s gate wait before the first) | 12.8 min for one round |
| G1-R, web-Google | 2.76, 4.05, 3.04: 9.85 min | 39–59 s | 13.2 min |
| G3, hub 100k | PGK-F 2.73, N4J-GDS 2.91: 5.64 min | 16–29 s | 6.8 min |

**G1 projection (6 rounds, 18 observations):**
- with 20 s stages: 58.9 min of observations + 18 gaps × about 0.8 min + about 0.5 min of start
  ≈ **73.8 min**, above the 72-minute threshold;
- so the fallback applies: open-loop stages of 15 s. That saves 5 s on each of the 4 open-loop
  stages (5 for PG-CTE, with M1-P2), about 21 s per observation and about 6.3 min per window,
  giving **about 67.5 min**;
- that leaves about 7.5 min of the 75-minute cap, enough for one INVALID repeat of a PG-CTE
  observation (about 4.8 min with its gap);
- the INVALID rate from `.noindex` was 0 of 8 today.

G1-R windows behave the same. G3 windows (2 rounds, 4 observations) take about 13 min, against
the plan's 40.

| Block | Windows | Planned host time with overhead (PLAN 14) | Projection |
| --- | --- | --- | --- |
| G1 | 8 | 11.2 h | about 67.5 + 15 min per window: about 11.0 h |
| G1-R | 3 | 4.2 h | about 4.1 h |
| K, G2 | 4 | 3.9 h | not re-measured |
| G3 | 4 | 3.7 h | about 1.9 h |
| I | 3 | 3.8 h | not re-measured |
| **Formal total** | **22** | **≈ 26.8 h** (≈ 29.6 h with both spares) | about 24.7 h, under the 30 h cap |

The settle wait (10–60 min per session) is outside the cap (R5-5). It took 28 min after
today's reboot and 10 min (the minimum) later in the day.

## 5. Disk space

Measured today: **56 GB free** on the volume (start threshold 35 GB, stop floor 20 GB). The
campaign's own data:
- `ext-connectivity-v1.7.0/`: 21 GB (12 GB of S0 inputs, kept);
- `-formal.noindex/`: 2.0 GB.

| Block | Observations | Per observation (today, with the export compressed) | Estimate |
| --- | --- | --- | --- |
| G1, 1M | 2 × 18 | 55–71 MB | ≈ 2.3 GB |
| G1, 10k and 100k | 6 × 18 | at most ~50 MB (the 100k export is ~15 MB before compression) | ≈ 5.4 GB |
| G1-R | 3 × 18 | 52–74 MB (web-Google, the largest graph by edges) | ≈ 3.5 GB |
| G3 | 4 × 4 | 50–64 MB | ≈ 0.9 GB |
| K, G2, I | from DISK-2026-12-20 | — | ≈ 4.6 GB |
| **Formal total** | | | **≈ 17 GB, ≈ 19 GB with both spares** |

DISK-2026-12-20 projected about 30 GB before #147.
- With 56 GB free, the campaign ends near 37 GB even without archiving, above the 35 GB start
  threshold.
- The worst session, five 1M-class windows, writes about 6 GB.
- Docker Desktop's disk image and OS updates can still grow on the same volume (AGENTS.md). The
  start check measures the whole volume before each session.

## 6. Decisions still open

| # | Question | Options | Recommendation |
| --- | --- | --- | --- |
| D-R2 | Revision r2 is still recorded as "proposed, pending confirmation" | (a) confirm r2 explicitly; (b) leave it | **(a).** Everything after r2 builds on it: PG-BFS in G1, Q− sub-classes, the review's fixes and the 15 s fallback. The freeze record must not rest on an unconfirmed revision. With the confirmation, `PLAN.md`'s status line, its revision table and the campaign page are updated in the freeze-preparation PR. |
| D-VER | "Latest patch at freeze" (P1, PLAN 2) for PostgreSQL 18, Neo4j 2026.11, GDS and Temurin | (a) check the vendors at the freeze; if a newer patch exists, adopt it and re-run the pristine preparation and one smoke window per affected arm; (b) keep the S0 versions and record why | **(a)**, checked from the vendors' pages on the day of the freeze, with checksums. A newer patch costs about 1–2 h of non-formal preparation. A recorded reason is needed to keep an older patch. |
| D-IN | Inputs (datasets, traces, pristine copies) of the formal directory | (a) read through symlinks to `s0-2026-12-19/`, as today; (b) clone them into the `.noindex` directory | **(a).** Spotlight indexes written files; the inputs are only read, and the work copies are written under `.noindex`. Today's 8 valid observations used (a). It costs no space and keeps one verified copy of the inputs. |
| D-CAL | Calendar (P7) | about 5 sessions of at most 5 windows: S2 G1 1M (2) + G1-R (3); S3 G1 10k/100k (5); S4 G1 100k (1) + G3 (4); S5 K, G2 (4); S6 I (3) + spares if needed | the maintainer sets the dates. Each session: reboot, settle, host lock, no other campaign, heavy build or Docker on the host (the W5/W6 session of knotrel 1.8.0 is told beforehand). |
| D-FS | The two `fs_usage` traces of the flush check (unfiltered 121.6 MB; filtered 121.3 MB, which still holds home-directory paths) | keep on the host only, or delete, or a redacted copy for the archive | the maintainer's call. Neither is published or archived today. |
| D-CORE | The sibling `knotrel` checkout has one untracked path: a symlink `knotrel -> ../knotrel`, created 2026-12-20 01:24, not by this campaign's tools | (a) the owner removes it before the freeze; (b) record it as dirty state | **(a)** if its owner confirms that it is not needed; otherwise (b). AGENTS.md requires recording both revisions and dirty state. |
| D-FREEZE | Approve the freeze record, then the formal sessions | — | after D-R2 and D-VER |

Decided by approved rules (no decision needed): the dispatcher QoS, the host memory method, the
PostgreSQL memory compliance (`UNRESOLVED`), logging, the G1 15 s fallback and the descriptive
tails at 100k.

## 7. Path to the freeze

1. The maintainer answers D-R2, D-VER, D-IN, D-CAL, D-FS and D-CORE.
2. Freeze-preparation PR, with no measurement:
   - the r2 status;
   - the versions checked and, if any changed, the new checksums;
   - the 15 s G1 plans;
   - the generated window specifications and run order.
3. If a product patch changed, its pristine preparation and one smoke window per affected arm
   run (non-formal).
4. The freeze commit adds only `FREEZE.json`:
   - SHAs and artifact hashes;
   - configuration hashes, query texts and plans;
   - seeds and every dataset and trace hash;
   - rates, run order and windows;
   - the analysis script's hash (`analyze_xcomp.py`).
5. The formal sessions S2–S6 start only on the maintainer's explicit approval.
