# v1.6.0 release qualification: decision record

Results in [REPORT.md](REPORT.md). Final candidate `39687577c729abc4a7ab6f9a7f7872671145661c`
(amendment A2). **Dispositions: decided by the maintainer on 2026-12-12** (knotrel#190,
knotrel#375). The maintainer approved amendment A2 and the dispositions below for the final
candidate.

## Official results of the final candidate

- **Q3: official FAIL at 49.5 %.** In the conforming window 2 of the final candidate, the
  feeder kept 49.5 % of its unloaded rate at C=16, below the absolute rule of 50 %. At C=64 it
  kept 44.0 %, which meets its rule of 25 %. The result stays a FAIL; the exception does not
  turn it into a PASS.
- **Q3P regression check against v1.5.0 at C=16: INCONCLUSIVE, −3.7 % events/s
  [−13.6 %, +2.3 %]** (median of 12 paired differences, interval `[r(3), r(10)]`). In the same
  window v1.5.0 kept 56.5 % at C=16.
- **The v1.5.0 Q3 exception continues for v1.6.0.** Only a conforming PASS of the absolute
  rule closes it.
- **Scope of the operator note on `KNOTREL_MAX_CONCURRENT_QUERIES`.** This campaign measured
  only the default configuration, with the variable unset, at C=0, C=16 and C=64 (backlog
  100 000 changes, `compact-bfs`, 100 000-node graph, 60 s window, one host). No other value
  was measured on v1.6.0. The note gives the measured share for that configuration only and
  draws no conclusion about any other setting.
- **V2 transferred.** The 12 V2 metrics measured on `833d07a` transfer to the final candidate
  on the basis of the corrected diff (REPORT, "Transfer to the release commit"). The report
  keeps V2 (transferred) apart from Q3P and C1b (re-measured on the final candidate).
- **Results of `833d07a`** are kept as historical evidence, unchanged; they decide nothing.
- **Reference builds of v1.5.0.** The SHA-256 difference between the two v1.5.0 reference
  builds stays visible in the report, still unexplained.

## Table

| Result | Class | Disposition | Maintainer |
| --- | --- | --- | --- |
| V2, 6 cells, 12 metrics (run on `833d07a`, transferred) | PASS | Transfer accepted on the corrected diff. | approved 2026-12-12 |
| Q3, feeder catch-up at 16 query clients | **FAIL** in a conforming window: 49.5 % at C=16 (rule ≥ 50 %); C=64 44.0 % meets its rule | Official FAIL. The v1.5.0 exception continues, disclosed in the v1.6.0 release notes with the measured share and an operator note limited to the measured configuration (`KNOTREL_MAX_CONCURRENT_QUERIES` unset). | approved 2026-12-12 |
| Q3P regression check at C=16 | INCONCLUSIVE: −3.7 % [−13.6 %, +2.3 %] | Disclosed in the notes; the query and feeder code is unchanged from `833d07a`, whose nonconforming window gave +3.0 % [−11.8, +31.1]. | approved 2026-12-12 |
| Q3P at C=64 (descriptive) | INCONCLUSIVE: −2.9 % [−16.7, +9.3] | Reported. | approved 2026-12-12 |
| C1b: 421 answers | descriptive: etcd CPU per answer about half of v1.5.0 at 1 client and about one sixteenth at 16; at 16 clients about four times as many answers per second | — | — |
| C1b finding F1 of `833d07a` (throttled concurrent 421 answers) | resolved by knotrel#376 in the final candidate | Fixed before the release, as the maintainer chose on 2026-12-11. | decided: fix |
| C1b correctness gates | PASS, 48 of 48 | — | — |
| Results of `833d07a` (Q3P NOT MEASURED, C1b before the fix) | kept as collected | Historical evidence; superseded by the final candidate's windows; they decide nothing. | approved 2026-12-12 |
| SHA-256 of the two v1.5.0 reference builds differ | unexplained | Kept visible in the report. | approved 2026-12-12 |
