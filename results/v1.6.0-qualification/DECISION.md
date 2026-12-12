# v1.6.0 release qualification: decision record

Results in [REPORT.md](REPORT.md). Final candidate `39687577c729abc4a7ab6f9a7f7872671145661c`
(amendment A2). Every non-PASS result needs a maintainer disposition before the release is
tagged. **Dispositions: pending** (knotrel#190, knotrel#375).

| Result | Class | Proposed disposition | Maintainer |
| --- | --- | --- | --- |
| V2, 6 cells, 12 metrics (run on `833d07a`, transferred) | PASS | — | — |
| Q3, feeder catch-up at 16 query clients | FAIL in a conforming window: 49.5 % at C=16 (rule ≥ 50 %); C=64 44.0 % meets its rule | The v1.5.0 exception stays in force, disclosed in the v1.6.0 release notes with the measured share and the operator note on `KNOTREL_MAX_CONCURRENT_QUERIES`. | pending |
| Q3P regression check at C=16 | INCONCLUSIVE: −3.7 % [−13.6, +2.3] | Disclosed in the notes; the query and feeder code is unchanged from `833d07a`, whose nonconforming window gave +3.0 % [−11.8, +31.1]. | pending |
| Q3P at C=64 (descriptive) | INCONCLUSIVE: −2.9 % [−16.7, +9.3] | Reported. | pending |
| C1b: 421 answers | descriptive: etcd CPU per answer about half of v1.5.0 at 1 client and about one sixteenth at 16; at 16 clients about four times as many answers per second | — | — |
| C1b finding F1 of `833d07a` (throttled concurrent 421 answers) | resolved by knotrel#376 in the final candidate | Fixed before the release, as the maintainer chose on 2026-12-11. | decided: fix |
| C1b correctness gates | PASS, 48 of 48 | — | — |
| Results of `833d07a` (Q3P NOT MEASURED, C1b before the fix) | kept as collected | Superseded by the final candidate's windows; they decide nothing. | pending |
