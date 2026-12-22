# Freeze addendum A7 of the #15 comparison: PGK-F's 1M import time limit and feeder readiness

Status: **approved by the maintainer on 2026-12-22**, relayed verbatim by the coordinating session.
- Question: "Approvi tutti e tre i punti: l'emendamento con il tempo massimo a 30 secondi e il controllo corretto, la nuova prova non formale e l'apertura della issue su Knotrel?"
- Reply: "Approvo tutti e tre".

This addendum is the first point: changes (a) and (b) below. The second point is the retest
described under "Other block I systems on hub-1000000". The third is
[knotrel/knotrel#447](https://github.com/knotrel/knotrel/issues/447), opened by the coordinating
session, on the replication slots left by failed bootstraps; this addendum does not change that
behaviour.

**Timing of the approval.** The maintainer approved "il tempo massimo a 30 secondi e il controllo
corretto" before this draft was ready. The bounds on the import's duration and the 600 s failure
of a stuck feeder under the new check were reported afterwards.

The entry A7 of [`FREEZE-ADDENDA.json`](FREEZE-ADDENDA.json) records the approval and the new
hashes. `FREEZE.json` is not rewritten.

## The retest of 2026-12-22 (non-formal, addendum A6)

Window `retest-i-pgkf-1m`, commit `7e9c0171`. It took 3 min 3 s: COMPLETE, CONFORMING, 1 OK and
1 FAILED. The record is on the host: `retest-i-pgkf-2026-12-22/SESSION-RECORD.md`.

**PGK-F on sparse-d4-1000000: OK.**
- `load_s` 3.25 s, `restart_to_ready_s` 3.32 s.
- First answer correct; 2,000,000 edges after the restart.
- No HTTP 413: A6's 400 MiB limit works.

**PGK-F on hub-1000000: FAILED, for a second cause.**
- **Image accepted.** No HTTP 413.
- **Four imports timed out.** Each got HTTP 503 `request_timeout`, and `knotrel.log` reads
  "request exceeded its time limit limit_ms=2000".
- **The limit is the campaign's, not the product's.** It is `KNOTREL_REQUEST_TIMEOUT_MS=2000` from
  `config/knotrel/common.env`, set for the measured queries; the product default is 30000. Knotrel
  applies it to every request, body receipt included, so it also bounds the feeder's single-request
  import.
- **The imports still completed in Knotrel after the 503.** The feeder's next sessions saw
  generations 1 and 2.
- **Every attempt left a replication slot,** until PostgreSQL's 4 were used up. The feeder then
  failed 26 times with "all replication slots are in use". This build-up is
  [knotrel/knotrel#447](https://github.com/knotrel/knotrel/issues/447); this addendum does not
  change it.
- **The runner's readiness check passed anyway, at 10.5 s.** It looked only at Knotrel's edge count
  and source position.
- **The first query then failed.** It writes a marker in PostgreSQL and waits for Knotrel to show
  it, which needs the feeder streaming; it gave up after 120 s.

**sparse-d4-1000000 came close.** Its import request took between about 1.3 and 2.0 s, bounded
from the logs. Knotrel logs no request durations at `warn`. So a formal repetition could fail by
chance there too.

## (a) The product's request time limit for PGK-F's 1M imports

**Change.** [`config/knotrel/pgk-f-import.env`](config/knotrel/pgk-f-import.env), the A6 file,
adds `KNOTREL_REQUEST_TIMEOUT_MS=30000`, the product default.

**Scope.** As A6: only PGK-F's block I units on sparse-d4-1000000 and hub-1000000, for the
Knotrel server of the unit (import, and the re-import after the restart).

Unchanged, all at 2000 ms:
- every other unit, arm and block;
- the G3 windows;
- the collected windows.

**The first query.** The Knotrel process of those two units has the 30 s limit for every request,
the first query included. The first query's budget does not change: the load tool's client
deadline (`DEADLINE`, 2 s, `crates/xcomp/src/load/stages.rs`) bounds every measured request of
every system. A first query slower than 2 s is recorded as a timeout, as for every other system.
The server-side limit only decides when Knotrel stops working on a request that the client has
already counted as late.

**Fairness to the other systems.** No other system has a time limit on its import:
- **PG-L, PG-U:** `COPY`, the constraints and `VACUUM` run through `psql` with no
  `statement_timeout`. `postgresql-common.conf` sets none, on purpose: "so loads, VACUUM and
  checks are not cut".
- **PGK-F's PostgreSQL side:** loads through `psql` too, with no limit.
- **N4J:** `neo4j-admin` import and `cypher-shell` for the constraint. There is no server-wide
  `db.transaction.timeout`, on purpose: "it would also cut loads".
- **N4J-GDS:** its projection runs through the load tool's untimed Cypher calls.
- **K-D, K-M:** load through `/v1/batch` requests of 1,024 operations, each a few milliseconds
  long.

The measured queries of PostgreSQL and Neo4j carry 2 s on their measured sessions only. Knotrel's
2000 ms is server-wide, so only PGK-F's single-request import was cut. Restoring the product
default for that import removes an asymmetry; it gives PGK-F no advantage.

**Disclosure.** The final report states:
- the product default (30000 ms);
- the campaign's 2000 ms;
- why the two 1M PGK-F units ran with the default;
- that a user who sets a short request time limit must allow for the feeder's bootstrap import.

The import's duration is measured either way.

## (b) A feeder readiness check that needs Knotrel's barrier

**Change.** `feeder_sync` now requires `sync_status` = `ready` in `/v1/stats`, besides every edge
and a source position (`feeder_synced`). Knotrel sets `ready` only once it accepts the feeder's
synchronization barrier, which is the condition of `GET /ready` = 200. An import that completes
after a timeout leaves Knotrel `catching_up` until the feeder proves it current.

**What it changes.**
- **Block I.** PGK-F's `load_s`/`ready_s` and its `restart_to_ready_s` end at Knotrel's readiness,
  not at the import's visible completion. In the retest's OK unit, the barrier followed the import
  by 9 ms. The 50 ms poll adds up to 50 ms either way.
  - The re-import after the restart was stopped before the feeder logged its barrier. So the
    retest's `restart_to_ready_s` (3.32 s) ends before Knotrel was ready.
  - A stuck feeder now fails the unit after 600 s instead of passing at once.
- **G3.** `feeder_sync` runs in the untimed restore before the measured stages, and records
  `initial_sync_s` descriptively. No G3 measurement changes.
- **Collected units keep their values.** That covers the G3 windows of S3–S6, the smoke run's
  PGK-F unit on sparse-d4-100000 (`load_s` 0.28 s) and the retest. The smoke and the retest are
  non-formal and not reported as results. The formal block I windows would be the first under
  the new check.

## Other block I systems on hub-1000000

No block I unit has run on hub-1000000. Checked against the code:

| System | Import or start limited to 2 s? | Note |
| --- | --- | --- |
| PG-L, PG-U | no | `psql` with no `statement_timeout` |
| N4J | no | `neo4j-admin`, then `cypher-shell` with a 600 s limit per call |
| N4J-GDS | no | untimed projection |
| K-D, K-M | no | `/v1/batch` requests of 1,024 operations; the restart is a process start (120 s limit) |
| every system's first query | **yes, by design** | the 2 s client deadline, the same for all |

**The first query is a risk for PG-L and PG-U.** In the smoke run, their cold first query on
sparse-d4-1000000 took 1.41 s and 1.44 s. On hub-1000000, with twice the edges, it may pass 2 s.
That would be a measured timeout, the same budget as for every system, but it fails the unit and
loses its restart measurement.

N4J's first query took 0.28 s on sparse-d4-1000000, and K-D's and K-M's well under 1 ms.

**The next non-formal retest (approved).** It runs 8 units:
- all seven systems on hub-1000000;
- PGK-F on sparse-d4-1000000, because its import was close to the old limit and must be checked
  under the new settings.

It also exercises A5's hub-1000000 pristine copies, which no unit has used yet.

**The 2 s budget does not change.** A first query over 2 s for PG-L or PG-U on hub-1000000 is a
measured timeout, not a tooling fault. If it happens, the session record states it, and states
what a formal window would lose, so that the maintainer can decide before S7.

## Hashes (SHA-256)

| File | Before (A6) | After (A7) |
| --- | --- | --- |
| scripts/run_xcomp_window.py | `6b418d0fad3e9b6c5edf867aebf688cf2ffa67076716f69f8b5505ff78fcf59e` | `bb8f55e019b3926123c0c66a7c9ccf24ac3a2e8f111deef884a4c895b1f8b199` |
| config/knotrel/pgk-f-import.env | `1b0acbf826772b1cf9755ef5ecf9fbcedaa2cd9ae0823cc55475a898ddd7b9ae` | `8ac1145942e7341095551fd3e6b4572fb1983ba7e6ed14b1c934920dc5575058` |

## Tests

**`BlockIAddendumA7Tests`** (3 tests) checks that:
- the request limit is 30000 only for PGK-F on the two 1M datasets, and 2000 for PGK-F elsewhere
  and for every other Knotrel arm;
- `feeder_synced` needs the barrier, and rejects the retest's case (`catching_up`) as well as
  missing edges or a missing position;
- `feeder_sync` uses that check.

All 195 xcomp tests pass. No product runs in any test.
