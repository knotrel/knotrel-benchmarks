# Freeze preparation (#15), 2026-12-20

Status: **preparation, not the freeze.** This directory holds what the freeze record will cite:
- the maintainer's decisions;
- the product version check with checksums;
- the open-loop rates;
- the stage plans, including the 15 s G1 plans;
- the window specifications with their run order.

No `FREEZE.json` is committed here. The freeze and the formal sessions S2–S6 each need the
maintainer's explicit approval.

**Revision 1 (same day).** The maintainer approved the three open decisions (section 5) as
revision r6 of the protocol ([`../REVISION-r6.md`](../REVISION-r6.md)):
- D-K: block K runs 3 windows, one per dataset;
- D-15S: 15 s stages only for the 1M G1 and the G1-R windows;
- D-I: block I gets runner support before the freeze.

The specifications are regenerated: K is a candidate, and block I has its three windows. Still
open:
- two tooling PRs await review: the analyzer's r5 rules (knotrel-benchmarks#156), and block I's
  runner support (knotrel-benchmarks#157), which this branch includes so that its specifications
  validate;
- the session calendar;
- a non-formal block I smoke test, to be proposed.

## 1. Maintainer's decisions

The final freeze package ([`../s1/FREEZE-PACKAGE-FINAL.md`](../s1/FREEZE-PACKAGE-FINAL.md),
section 6) recommended D-R2, D-VER, D-IN, D-FS and D-CORE. The maintainer answered, verbatim, as
relayed by the coordinating session on 2026-12-20:

> Approvo tutte

("I approve all of them.")

| Item | Decision | Done |
| --- | --- | --- |
| D-R2 | Revision r2 is confirmed. | `PLAN.md`: status line, section 0, revisions; campaign page |
| D-VER | Check the vendors for the latest patch on the day of the freeze. A newer patch is adopted, then its pristine preparation and one non-formal smoke window per affected arm run. | checked today (section 2): **no patch changed**, so no smoke window is needed. The check is repeated on the day of the freeze. |
| D-IN | Inputs read through symlinks to `s0-2026-12-19/`; work copies and outputs under `.noindex` | the layout of every 2026-12-20 smoke window |
| D-FS | Both `fs_usage` traces stay on the host only. | not published, not archived, in no repository |
| D-CORE | Remove the stray `knotrel -> ../knotrel` symlink from the sibling core checkout. | removed by the coordinating session; `knotrel` at `6dc8887e` is clean |

D-CAL (the session calendar) is still with the maintainer.

## 2. Product version check (D-VER), 2026-12-20

Sources read on 2026-12-20, without downloading any binary:
- `postgresql.org/versions.json` and the 18.7 release notes;
- the Postgres.app, GDS and Adoptium release APIs;
- the Neo4j release notes, deployment center and `dist.neo4j.org` checksum files.

The local hashes were computed on the host the same day.

| Product | Latest patch of the series at the vendor | In use | Published checksum | Local SHA-256 | Result |
| --- | --- | --- | --- | --- | --- |
| PostgreSQL 18 | 18.7 (released 2026-11-12) | 18.7 | — | — | same |
| Postgres.app | 3.0 (2026-11-19) adds PostgreSQL 19; its release notes say the PostgreSQL 14–18 binaries are identical to 2.9.7 | 2.9.7, `Postgres-2.9.7-18.dmg` | GitHub asset digest `e00a4a45e322bb966253bab691c83fac06ec8eacf6833da27c98d4179f5052f6` | `e00a4a45…52f6` | same PostgreSQL build; kept (PLAN pins PostgreSQL 18, not the app) |
| Neo4j Community 2026.11 | 2026.11.0 (2026-12-10); `2026.11.1` and `2026.11.2` checksum files return 404 | 2026.11.0 | `dist.neo4j.org` `.sha256`: `ad9ba8daaa74258e7d7d41e0dc82e388e90f802829ee1c7121bff370914188fb` | `ad9ba8da…88fb` | same |
| Neo4j GDS 2026.11 | 2026.11.0 (2026-12-11) | 2026.11.0, the jar bundled in `products/` | GitHub asset digest `f3c297b7d2af7aa1c4db35692ebea5f4e12dde627dbe0d9e084c3644b265e98c` | `f3c297b7…e98c` | same |
| Temurin 21, macOS aarch64 | 21.0.13.1+2 | 21.0.13.1+2 | Adoptium API `48067f2b7c958ed104a9d8a5749be7d25220b0a356b4d2d1bcfaab3e16ad0b14` | `48067f2b…0b14` | same |
| Knotrel server | 1.7.0 release (the reference, not "latest") | 1.7.0 | release `SHA256SUMS`: archive `f9c6bee1…18dc`; binary `2e5fffed…5d9f` (metadata) | archive `f9c6bee1…18dc`; executed binary `2e5fffed61d10280b1419e54030efbda71234e66775af9d1c075fb76283a5d9f` | same |
| Knotrel feeder | built from `v1.7.0` | 1.7.0 | recorded at the build (2026-12-18) | `3a6deb6299f14871a86247ce819702f0d9cc901705da158e1e306dd7547689a4` | same as recorded |

For information only: PostgreSQL 19 was released on 2026-11-19. No Neo4j 2026.12 release is
visible. Neither is in scope, because the protocol pins PostgreSQL 18 and Neo4j 2026.11.

## 3. Rates

[`RATES.json`](RATES.json) holds the open-loop rates of every cell. The generator recomputes them
from the calibrated saturations with PLAN 8.1 and the r3 rule:
- S0: [`../s0/data/rates-summary.json`](../s0/data/rates-summary.json), SHA-256 `39cbd186…`;
- R4-S3: [`../s1/data/r4-rates.json`](../s1/data/r4-rates.json), `db8e3e90…`, which this PR adds.
  It holds derived numbers only, and R4-2 allows publishing derived statistics.

Every published rate is reproduced exactly, with Python's `round` (halves to even). The generator
refuses to run if one differs. Two cells were null in S0 and are now filled by the r3 rule:
the 1M G1 cells, where PG-CTE holds no rate.
- hub 1M: 3 500 / 383 / 228 and R_high 10 208, the rates of the smoke windows;
- sparse-d4 1M: 3 500 / 319 / 192 and R_high 7 244.

## 4. Plans, specifications and run order

`scripts/xcomp_freeze_specs.py`, with 14 unit tests, writes:
- `specs/plan-<window>-<arm>.json`, the stage plan of each arm (PLAN 8.1, 11.1);
- `specs/<window>.json`, the window specifications, each checked by the runner's `validate_spec`;
- [`ORDER.json`](ORDER.json), every window's seed, rates, open-loop length, status and run order;
- `SPECS.sha256`, with 76 files.

The output is deterministic, and a test writes it twice and compares.
- **Plans.** The generated hub-1M G1 plans equal the plans of the 2026-12-20 smoke windows,
  except the open-loop stage length.
- **Run order.** Each window's seed is the first 31 bits of SHA-256 of `"1518:<window>"`, from
  the campaign seed 1518 (PLAN 11.2, 22.1).
  - G1 and G1-R: the six permutations of the three arms, each arm in each position twice.
  - Two-arm blocks: ABBA, with arm A drawn from the seed.

| Window | Block | Dataset | Rounds | Open-loop stages | Status |
| --- | --- | --- | --- | --- | --- |
| `f-g1-sparse-d4-10000` | G1 | sparse-d4 10k | 6 | 20 s | candidate |
| `f-g1-sparse-d4-100000`, `-sparse-d16-100000`, `-ring-100000`, `-hub-100000`, `-fragmented-100000` | G1 | 100k | 6 | 20 s (A5, R5-3) | candidate |
| `f-g1-sparse-d4-1000000`, `f-g1-hub-1000000` | G1 | 1M | 6 | **15 s** | candidate (r6, R6-2) |
| `f-g1-r-snap-roadpa-1m`, `-snap-webgoogle`, `-snap-amazon` | G1-R (runner block G1, `matrix_block` G1-R) | SNAP | 6 | **15 s** | candidate (r6, R6-2) |
| `f-g2-sparse-d4-100000`, `f-g2-hub-100000` | G2 | 100k | 8 | 20 s | candidate |
| `f-g3-sparse-d4-100000-1`, `-2`, `f-g3-hub-100000-1`, `-2` | G3 | 100k | 4 (one quartet per window) | 20 s | candidate |
| `f-k-sparse-d4-100000`, `f-k-ring-100000`, `f-k-hub-100000` | K | 100k | 8 | 20 s | candidate (r6, R6-1) |
| `f-i-rep1`, `f-i-rep2`, `f-i-rep3` | I | the 8 G1 datasets, 7 systems (56 units per window) | 1 repetition per window | — | candidate (r6, R6-3); the systems rotate by repetition and dataset |

The 1M hub window's order, for example, runs these rounds:
1. K-CF-D, N4J-CY, PG-CTE;
2. PG-CTE, N4J-CY, K-CF-D;
3. N4J-CY, K-CF-D, PG-CTE;
4. PG-CTE, K-CF-D, N4J-CY;
5. K-CF-D, PG-CTE, N4J-CY;
6. N4J-CY, PG-CTE, K-CF-D.

## 5. Open before the freeze

Revision 1: D-K, D-I and D-15S are decided (r6). The table keeps the recommendations as they were
submitted. The D-K estimate there (about 25 min per window) is revised in `REVISION-r6.md` to
about 32 min, or 2.4 h with overhead.

| # | Item | Why | Recommendation |
| --- | --- | --- | --- |
| D-K | Block K's window layout | PLAN 11.1 counts **2 windows for 3 datasets**, but a window specification holds one dataset, and a window never pairs observations across windows. | **3 windows**, one per dataset, 8 observations each: about 25 min per window, about 1.3 h with overhead, against the 2.1 h planned. Generated as such, pending the decision. |
| D-I | Block I (import and cold start) | The runner has no subcommand for its procedure (TOOLING.md, "Block I's procedure … is not yet a subcommand"), and `validate_spec` refuses block I. | A tooling PR with tests before the freeze, so that the frozen tool covers every block. The alternative is that the maintainer defers block I to a later campaign. |
| D-15S | Scope of the PLAN 14 fallback | The fallback is worded per block. A5 and R5-3 keep 20 s M stages at 100k. Only the 1M-class windows project above 72 minutes (FREEZE-PACKAGE-FINAL, section 4). | **15 s for the 1M G1 and the G1-R windows; 20 s everywhere else**, as generated. |
| A-R5 | Analyzer | `analyze_xcomp.py`, whose hash the freeze record holds, does not yet apply R5-3 (descriptive per-class tails at 100k) or R5-4 (`INSUFFICIENT_SAMPLE` for Amazon Q− cells). It does not label G1-R as its own block either, although the SNAP datasets form their own topology families and are never pooled with generated ones. | A tooling PR with tests. No decision needed. |
| D-CAL | Session calendar | — | the maintainer's dates |

After these items:
1. The specifications are regenerated if a decision changes them (done in revision 1).
2. On the day of the freeze, the version check is repeated.
3. The freeze commit adds only `FREEZE.json`, on the maintainer's explicit approval.
