# Preliminary PostgreSQL cancel test (R5-2), 2026-12-20

**Verdict: PASS** under the criteria fixed in [`REVISION-r5.md`](../REVISION-r5.md) section 3,
before the test ran. This is a non-formal check of the cancel mechanism. It is not a
measurement: both attempts are INVALID under the interference gate, and their latencies and
throughputs support no conclusion.

## What ran

| Item | Value |
| --- | --- |
| Window | `s1-pre-pgcancel-hub1m`, block SMOKE, non-formal, 08:56–09:07 CET (655 s) |
| Arm, dataset | PG-CTE, `hub-1000000`: the S1 overload case ([`NIGHT-2026-12-20.md`](NIGHT-2026-12-20.md)) |
| Plan | the night's `specs/plan-smoke-g1-hub1m-PG-CTE.json` (SHA-256 `caff2efa…`), unchanged; spec `specs/pre-pgcancel-hub1m.json` (`206fdc57…`), 1 round, seed 1518 |
| Load tool | `xcomp` built from PR #143 head `20145d33`, SHA-256 `a02976b6a651f89aef3a541b17c2aee701e2fdac103947c2b93d0d9737695d34` |
| Runner | `run_xcomp_window.py` SHA-256 `9035dc56…` (benchmarks at `20145d33`); core `knotrel` at `6dc8887e`, clean except one untracked path |
| Host | Docker Desktop quit, and the W5 session idle on request (only the system helper `com.docker.vmnetd` running; it does not match the preflight's Docker rule). Host lock held by this window. Preflight passed. Conformity CONFORMING, 0 swap-outs. |

Both the attempt `00-PG-CTE-r0` and its rerun `00-PG-CTE-r0-a1` are INVALID. The gate's trailing
10-s external CPU reached 0.74 and 0.68 cores (limit 0.5), and in both the busiest processes were
Spotlight's `mds`, `mds_stores` and `mdworker_shared`. The campaign directory is not yet under
`.noindex` (R5-5). Evidence: `evidence/ext-connectivity-v1.7.0/s1-2026-12-19/windows/s1-pre-pgcancel-hub1m/`
on the host, with log `logs/pre-pgcancel.log`.

## Criteria and results

| Criterion (REVISION-r5 section 3) | r0 | r0-a1 | Result |
| --- | --- | --- | --- |
| Cancels reuse their connections (summaries' `deadline_cancel`) | 6 446 cancelled, 6 446 reused, 0 closed | 6 482 cancelled, 6 481 reused, 1 closed | pass |
| No "too many clients" error (`postgres.log`) | 0 | 0 | pass |
| postgres processes ≤ baseline + 64 + a few (0.2 s samples) | max 74 (baseline 9, + 64, + 1) | max 74 | pass |
| Processes return to the baseline after each stage | 9–11 between stages* | 9–11* | pass |

\* Within 5 s of each stage's end, the count falls to 9–11 before the next stage opens its own
connections. The exceptions are stages followed at once by a stage with as many or more
connections: R1-P2 → R16 holds 25 = 9 + 16, and U-bridge → M1 rises to 73.

PostgreSQL logged 6 014 and 6 031 `canceling statement due to user request` lines, plus 440 and
451 `statement timeout`. The cancel request and the 2 s `statement_timeout` race, and some
cancels arrive after the statement has already ended. Apart from those, the log holds one FATAL,
`the database system is starting up`, from the readiness probe.

Every final check passes:
- final edges equal the oracle's: 3 999 992 in r0, 4 000 016 in r0-a1;
- `not_equivalent` false in every stage.

## Compared with the night (descriptive only)

The night's PG-CTE observations on hub 1M ran without the cancel. The comparison below is
descriptive only: both nights' observations are INVALID or non-formal, and they ran under
different host conditions.

| | night r0 / r0-a1 | this test r0 / r0-a1 |
| --- | --- | --- |
| "too many clients" in `postgres.log` | 11 058 / 11 192 | 0 / 0 |
| Max postgres processes | 100 | 74 / 74 |
| MH: errors | 4 411 / 4 496 | 0 / 0 |
| MH: timeouts | 917 / 905 | 2 008 / 2 030 |
| MH: successful queries | 396 / 364 | 890 / 841 |

With the cancel, requests that used to fail with a refused connection now wait until their
deadline and then fail as timeouts. Every one still counts as a failure (R5-2). In both runs, the
offered rate on 1M hub is far above what PG-CTE can serve. That is the purpose of stage MH, and
it is not a finding of this test.

## Limits

- One round. The behaviour under Neo4j (Bolt `RESET`) and Knotrel (HTTP close) is covered by
  PR #143's tests against fake servers, not by a product run. The G1 smoke window from the
  `.noindex` directory exercises all three before the freeze.
- The gate marked both attempts INVALID. That status concerns timing validity; the cancel counts,
  the process counts and the oracle checks do not depend on it.
