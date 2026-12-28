# v1.8.0 control-plane layout 2: decision record

Results: [REPORT.md](REPORT.md). Plan: [PLAN.md](PLAN.md). Issue:
[knotrel#409](https://github.com/knotrel/knotrel/issues/409).

**State.** The qualification is complete on the second candidate, knotrel
`1e0826f809859f90f3ae516744afa979a90949ac`: every gate passed, so no result needs an exception. The
release itself waits for the maintainer's separate go-ahead.

| Subject | Decision of the maintainer | Date |
| --- | --- | --- |
| Defect found while explaining the first candidate's failure ([knotrel#489](https://github.com/knotrel/knotrel/issues/489)) | Fix it in 1.8.0, not in a later 1.8.1 | 2026-12-27 |
| What to measure again after the fix | Amendment A7: freeze a second candidate and repeat only the measurements that use the changed code. The alternative was to repeat every window. | 2026-12-27 |
| Performance of 1.8.0 | Not qualified in this release. Performance is measured for 1.9.0. | 2026-12-27 |
| Open performance issues [#445](https://github.com/knotrel/knotrel/issues/445), [#446](https://github.com/knotrel/knotrel/issues/446) and [#455](https://github.com/knotrel/knotrel/issues/455) | Moved to 1.9.0 | 2026-12-28 |

## Results kept and how they count

| Result | Class | How it counts |
| --- | --- | --- |
| Second candidate, windows W1s, W3a, W3b, W4a, W4b, W5 and W6 | PASS | Decide |
| First candidate, L2, L3 and the `knotrel-cluster` suites of L1 | PASS | Decide: the code they ran is identical in the two candidates |
| First candidate, the `knotrel-server` suite of L1, and W3a | PASS | Superseded, kept |
| First candidate, W3b | **FAIL** in 1 of 12 runs (F11-S, seed 1801), caused by the test driver | Superseded, kept as FAIL |

## Limits to state wherever this result is quoted

- One Mac, with every node and etcd member on it. Nothing was measured on Linux.
- Layout 2 and cluster mode remain Experimental.
- The exact path of knotrel#489 was checked by unit tests and development runs, not by a run of the
  qualification.
