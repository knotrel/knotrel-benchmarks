## Constants written directly in the text

These are protocol settings, not results. Paths are under `results/ext-connectivity-v1.7.0/` in `knotrel-benchmarks` at the commit above, unless they start with `knotrel/`.

| Constant | Where in the paper | Source |
| --- | --- | --- |
| Versions: Knotrel 1.7.0, PostgreSQL 18, Neo4j Community 2026.11 | abstract, availability | `PLAN.md` (products table, line 1336 area; line 174) |
| Batches of up to 1,024 operations | design, results (loading) | `knotrel/docs/http-api.md`, `/v1/batch` |
| O(log n) query, O(log² n) amortized update (own derivation) | design | `knotrel` ADR 0014 |
| Mean degree 4 and 16; 10k to 1M nodes; five generators | method | `PLAN.md` section 6 |
| 1M-node subgraph of roadNet-PA | method, results | `PLAN.md` line 566; `REVISION-r4.md` 1.1 |
| 1 and 16 closed-loop clients | method, results | `PLAN.md` section 8 (stages R1, R16) |
| Update shares 5, 50, 90 % (M1, M2, M3) and 5 % (MH) | method, results | `PLAN.md` section 8 |
| Rates: 50 % of the lowest, 80 % of the highest saturation | method | `PLAN.md` lines 662-664 |
| 2 s time limit | method | `PLAN.md` 5.2-5.4; `REVIEW.md` finding 5 |
| Six rounds (G1), eight pairs (two arms) | method | `PLAN.md` 11.1; `ADDENDUM-A4.md` |
| Margins 10 % and 25 % (p99) | method | `PLAN.md` section 12 |
| Seven addenda (A1-A7) | method | `ADDENDUM-A1.md` to `ADDENDUM-A7.md` |
| Neo4j heap 2 GB, page cache 2 GB | results | `PLAN.md` lines 452-453 |
| Eight cores, 16 GB, Apple M3, macOS | introduction, limits | `PLAN.md` (host) |
| MacBook Air 13-inch, Mac15,12, macOS 26.5.2; 4+4 cores; no fan | method, limits | `report/REPORT.md` section 2.1 (model identifier, macOS); `system_profiler` on the host; Apple's specifications |
| AC power, swap, thermal level, reboot | method | `PLAN.md` section 15; reboot times checked against the settle records on 2026-12-24 |
| PostgreSQL shared buffers 2 GB | method | `PLAN.md` line 390 |
| macOS is a development platform for Neo4j | limits | `PLAN.md` line 215 |
| Four writers | method, diagnosis | `PLAN.md` 8.1 (4 writer lanes) |
| Three repetitions, loading | Table 4 | `report/REPORT.md` section 5.1 |

## Diagnostic runs (section 7 and Table 5): not campaign results

These numbers do not come from the published report. They come from the project's diagnostic runs of 2026-12-23. The raw data are in the evidence package, `diagnosis/post-campaign-diagnosis.tar.zst` ("part" below), https://doi.org/10.5281/zenodo.25598809. On 2026-12-24 `tools/recompute_diag.py` recomputed every figure of Table 5, and the prototype's 2.8 %, from a fresh extraction, with result PASS.

| Constant | Source | In the package? |
| --- | --- | --- |
| 1.08 and 1.97 writes per sync, 330 syncs/s, lock held 97 % | part, "group commit check", one instrumented run each (329.8 and 332.6 syncs/s; 97.1 % is the run with the 1.7.0 commit code) | yes |
| 359-363 updates/s, 7,041-7,238 correct requests/s, 49.2-50.5 % not sent (3 runs) | the same, server built from `knotrel` `2a1c4fa` | yes |
| 645-658 updates/s, 8.7-9.9 % not sent (3 runs) | the same, `2a1c4fa` plus the change of pull request 457 only | yes |
| 653-658 and 719.5 updates/s, 8.4-8.9 and 0 % not sent (6 runs each) | `knotrel` ADR 0050 (main at `c0a9b86` against the change of pull request 459); part, "group wait" | yes; summary already public |
| Early prototype with a fixed 0.3 ms limit: 2.8 % unsent in one of three rounds (0.0, 0.0, 2.8) | `knotrel` ADR 0050; part, "ADR 0049 prototype", setting "wait", build `082a7f7` | yes; summary already public |
| Wait of at most a tenth of the last commit, at most 1 ms | `knotrel` ADR 0050, decision 3 | not a measurement; public in the ADR |

Checks made on 2026-12-24: the crates `knotrel-runtime` and `knotrel-storage` and the file `cluster_forest.rs` have no commit between tag `v1.7.0` and `2a1c4fa`; the trace hash of the runs equals the one in `FREEZE.json`. The package's `SHA256SUMS` covers the archive. Per-request latencies cannot be recomputed (records not kept); the paper cites none.

## Numbers quoted from other papers

| Number | Source |
| --- | --- |
| 5.7-19.7 times less memory, 1.4-6.2 times faster updates than HDT | De Man et al., arXiv 2411.11781, section 8 (union of the CF-Root and CF-LCA ranges) |
