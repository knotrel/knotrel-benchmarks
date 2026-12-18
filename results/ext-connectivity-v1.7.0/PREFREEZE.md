# Pre-freeze package for the maintainer (precision P7)

Campaign `ext-connectivity-v1.7.0`, [#15](https://github.com/knotrel/knotrel-benchmarks/issues/15),
protocol [PLAN.md](PLAN.md), revision r1 approved on 2026-12-18 and revision r2 proposed here.
Under P7, the maintainer receives four things before the freeze:
- the exploration results;
- the final configurations;
- the disk space needed;
- the proposed calendar.

**No smoke or formal window runs before the maintainer confirms this package.**

## 1. Exploration results (non-formal)

Full text: [exploration/RESULTS.md](exploration/RESULTS.md). Raw outputs and checksums are in
[exploration/out/](exploration/out/). The exploration used 10k datasets at one client and does
not compare products.

- **Correctness.** 0 wrong answers in every product and every candidate, in the first run and
  in the rerun after the review.
- **PG-BFS: the preregistered criterion is met**, also with the function corrected after the
  review (linear work per level). P2/P1 on long positive queries: 0.12 (`sparse-d4`), 0.17
  (`sparse-d16`) and 0.035 (`hub`), so 3 of 5 topologies pass. PG-BFS therefore joins G1 (P3).
  It is slower on `ring` (13.9×, one SQL statement per BFS level) and on `fragmented` (2.2×).
- **Update paths.** Single links and cuts and batches of 16 on PostgreSQL, Neo4j (with the GDS
  generations) and Knotrel: 0 counter mismatches, equal final edge sets, 0 wrong answers.
- **G3 feasible.** PostgreSQL 18.7 → feeder 1.7.0 → Knotrel: preflight passed, snapshot ready in
  0.19 s at 10k, 0 wrong answers, marker visibility lag 6.5–12.8 ms at one client.
- **Neo4j: S1 (`SHORTEST 1`) selected.** All three candidates plan the same bidirectional
  `ShortestPath` operator. After a fair warm-up, S1 was fastest in 7 of 13 cells; S2 was
  equal (1.003×) and S3 4.7 % slower.
- **Knotrel 1.7.0 release binary.**
  - Its engines and persistence report as configured.
  - Durable restart recovery verified.
  - The release metadata wrongly lists "no persistence or recovery".
- **Neo4j GDS 2026.11.** The free edition runs on Community: projection plus WCC write take
  under 0.5 s at 10k.

**Design changes proposed as revision r2** (PLAN.md, revisions table):

| # | Change | Why |
| --- | --- | --- |
| E1 | PG-BFS runs inside each PG-CTE observation (stages R1, R16, M1, in alternating order), not as a fourth arm | a fourth arm would need 16 G1 windows (about 30 h, above the cap) |
| E2 | A warm-up adequacy check per arm in the smoke windows | Neo4j's JIT needed far more than 30 queries |
| E3 | Q− endpoint order randomized, reported as two sub-classes | one-directional traversal reads the whole first component |
| E4 | Open-loop rates computed from the main G1 arms | PG-BFS is quadratic on `ring`, and would drive the rates to zero |
| E6 | Knotrel `max_pending_jobs` set to 256 | its default (32) is below the load tool's 256 in flight |
| R | The resolutions of the independent review (section 5) | see [REVIEW.md](REVIEW.md) |

## 2. Final configurations

Under [config/](config/), revision r2, after the independent review (section 5). Only the
tuning session S0 may still change a setting before the freeze, with the reason recorded and
the maintainer told.

| Arm | Files |
| --- | --- |
| K-CF-D, K-BFS-D, K-CF-M, PGK-F | `config/knotrel/common.env` + the arm's `.env` |
| PG-CTE, PG-BFS (G1) | `config/postgresql/postgresql-common.conf` + `postgresql-g1.conf`, `schema-g1.sql` + `constraints.sql`, `query-p1.sql`, `function-p2.sql`, `updates.sql` |
| PG-CTE-U (G2) | `postgresql-common.conf` + `postgresql-g2.conf`, `schema-g2.sql` (unlogged) + `constraints.sql`, `query-p1.sql` |
| PGK-F source (G3) | `postgresql-common.conf` + `postgresql-g3.conf`, the feeder's own schema and publication (`v1.7.0` tag) |
| N4J-CY | `config/neo4j/neo4j-overrides.conf`, `schema.cypher`, `query-s1-shortest.cypher` (selected), `updates.cypher` |
| N4J-GDS | the same, plus `gds-refresh.cypher`; GDS jar copied from `products/` into `plugins/` |

**Products** (provenance and checksums in `tools/*/PROVENANCE.json` on the host):

| Product | Version | Source | Checksum |
| --- | --- | --- | --- |
| Knotrel server | 1.7.0, binary `2e5fffed…` | GitHub release | matches `SHA256SUMS` |
| Knotrel PostgreSQL feeder | 1.7.0 | built from the `v1.7.0` tag (`git archive`), `--release --locked`; hash recorded at freeze | — |
| PostgreSQL | 18.7 | Postgres.app 2.9.7, notarized | matches the GitHub release digest |
| Neo4j Community | 2026.11.0, with GDS 2026.11.0 bundled | dist.neo4j.org | matches the published `.sha256` |
| Java | Temurin 21.0.13.1+2 | Adoptium | matches the API checksum |
| Python drivers (exploration only) | psycopg 3.3.10, neo4j 6.4.1 | PyPI | `REQUIREMENTS.lock` |

## 3. Disk space needed

| | |
| --- | --- |
| Peak on the host volume (PLAN.md section 16, r2) | **about 19 GB**: tools 2.1 GB, datasets and traces 1 GB, database copies 3.1 GB, PostgreSQL WAL 5 GB, Neo4j transaction logs 2 GB, feeder build 0.3 GB, evidence 4.6 GB |
| Start threshold / stop floor | 35 GB free / 20 GB |
| Free on 2026-12-18 after the downloads | 61 GB, so about 42 GB remain at the peak |
| Docker | none |

## 4. Proposed calendar

Every session is agreed with the maintainer (P6), starts after a reboot, and runs at most 5
windows. A Knotrel release qualification (for example v1.8.0) always has priority.

| Session | Content | Host time | Formal (26 h cap) |
| --- | --- | --- | --- |
| — | Tooling: load tool and adapters, oracle, trace generator, runner with host lock, analyzer; the 20 % driver gate (D7) | development, no windows | — |
| S0 | Flush check with the maintainer (`sudo fs_usage`); tuning and calibration of the rates; check of `max_pending_jobs` | ~4 h, non-formal | — |
| S1 | 2 smoke windows; then the freeze record, after the maintainer is told of any change | ~2 h | — |
| S2 | I (3 windows) + K (2 windows) | ~5.9 h | 5.9 h |
| S3 | G1 windows 1–4 | ~5.6 h | 5.6 h |
| S4 | G1 windows 5–8 | ~5.6 h | 5.6 h |
| S5 | G2 (2 windows) + G3 windows 1–2 | ~3.7 h | 3.7 h |
| S6 | G3 windows 3–4, plus any spare window | ~1.9 h (+ up to 2.8 h) | 1.9 h (+ ≤ 2.8 h) |
| **Total** | | | **≈ 22.6 h, ≤ 25.4 h with both spares** |

**Proposed dates, to be agreed:**
- Tooling: weeks of 2026-12-21 and 2026-12-28.
- S0 and S1: the first week of January 2027.
- S2–S6: the following two weeks, one session per working day, on days with no Knotrel CI
  or build work planned on this Mac.

## 5. Independent review

A fresh agent that had not seen the design discussion reviewed the SQL and Cypher, the
configurations and the fairness of the comparison (P4). It reported 4 blocking, 11 should-fix
and 1 group of minor findings. **All were addressed**; none was dismissed. Full table:
[REVIEW.md](REVIEW.md). The main changes:
- P2 was quadratic on long paths: rewritten, criterion evaluated again (still met);
- Q− pairs always started in the small component, favouring P1: order randomized, two sub-classes;
- GDS write-back was not atomic: labels now by `wcc.mutate` on generations switched atomically;
- a server-wide Neo4j timeout would cut untimed work: per-transaction 2 s for every product;
- Knotrel's queue (32) and keep-alive (5 s) limits would penalize it: raised to 256 and 60 s;
- PostgreSQL: load order, set-based batches, `shared_buffers` 2 GB, OS file cache reported;
- protocol: retries, CLIENT_LIMITED stages, a Cypher tie rule disclosed as added after the data.

## 6. Open items the maintainer should know

- **#121 was squash-merged as `365d371`.** This package's pull request points the campaign
  page links to that commit.
- **Flush check (PLAN.md 5.6).** It needs the maintainer, for `sudo fs_usage`, in session S0.
- **Driver gate (D7).** It runs when the Rust load tool's adapters exist, before the freeze.
- **The rest of the tooling is development work.** It runs in no window, and the maintainer
  sees its tests in a pull request.
