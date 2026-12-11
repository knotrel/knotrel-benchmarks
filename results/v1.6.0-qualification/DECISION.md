# v1.6.0 release qualification: decision record

Results in [REPORT.md](REPORT.md). Every non-PASS result needs a maintainer disposition before
the release is tagged. **Dispositions: pending** (knotrel#190, knotrel#375).

| Result | Class | Proposed disposition | Maintainer |
| --- | --- | --- | --- |
| V2, 6 cells, 12 metrics | PASS | — | — |
| Q3, feeder catch-up at 16 query clients | NOT MEASURED (nonconforming window) | The v1.5.0 exception stays in force, disclosed in the v1.6.0 release notes. A new conforming Q3P window can be run before the tag to close it. | pending |
| Q3P regression check at C=16 | INCONCLUSIVE (nonconforming window): +3.0 % [−11.8, +31.1] | Reported as diagnostic. | pending |
| C1b: etcd CPU per 421 answer | descriptive: about half of v1.5.0 | — | — |
| C1b finding F1: 421 answers per second at 16 clients | descriptive: 2 678–2 740 against 4 479–5 430 for v1.5.0, p50 5.5 ms against 2.5 ms | Either fix before v1.6.0 (a change to `cluster/owners.rs`, then C1b again), or release with the result disclosed in the notes and an issue for 1.6.x. | pending |
| C1b correctness gates | PASS, 48 of 48 | — | — |
