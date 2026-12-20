# Protocol revision r5 (approved): amendments before the freeze

**Status: approved on 2026-12-20.** The S1 freeze package
([`s1/FREEZE-PACKAGE.md`](s1/FREEZE-PACKAGE.md)) proposed D-CHK, D-PG1M, D-P95, D-AMZ and a
`.noindex` campaign directory. The maintainer approved all five with conditions, quoted below.
The changes to `PLAN.md` carry the label "r5" (sections 0, 8.1, 8.2, 9.1, 10.3, 12.2, 12.3, 15
and 16). Nothing is frozen. **The formal measurements (S2–S6) still need the maintainer's
explicit approval.**

## 1. Approval record

The maintainer's text, verbatim:

> Approvo D-CHK, D-PG1M, D-P95, D-AMZ e la cartella `.noindex`, con queste precisazioni.
>
> D-CHK
> * Considera ammissibili esclusivamente gli stati intermedi compatibili con l'ordine degli aggiornamenti e con l'intervallo temporale della richiesta, nel rispetto delle garanzie dichiarate da ciascun sistema.
> * Aggiungi test positivi e negativi che dimostrino che il controllo corretto continua a rilevare risposte realmente sbagliate.
> * Mantieni separati i controlli di correttezza e quelli di freschezza dei dati.
> * Documenta i tre falsi positivi che hanno motivato l'emendamento.
>
> D-PG1M
> * Approvo la cancellazione delle query alla scadenza dei 2 secondi, applicando una politica equivalente a tutti i sistemi.
> * Ogni timeout continua a essere conteggiato come fallimento.
> * Verifica che la cancellazione sia effettiva e che non rimangano query o connessioni accumulate.
> * Esegui una prova preliminare sul caso PostgreSQL che ha prodotto il sovraccarico.
>
> D-P95
> Approvo il trattamento descrittivo delle latenze di coda a 100k. Riporta comunque valori, numerosità dei campioni e limiti statistici, escludendo conclusioni comparative non supportate.
>
> D-AMZ
> Approvo il mantenimento della regola originale. Le celle Q− con campione insufficiente restano esplicitamente identificate ed escluse dalle conclusioni comparative.
>
> Host e disco
> * Approvo la cartella `.noindex` e l'attesa della fine delle attività di indicizzazione.
> * Autorizzo la compressione dei log e la rimozione della copia locale di S0, previa conferma che esista un'altra copia integra, verificata e recuperabile.
> * Presentami il calcolo aggiornato dello spazio necessario e disponibile. Le operazioni proposte sembrano insufficienti a recuperare i 28 GB aggiuntivi indicati.
>
> Prossimi passi
> Prepara le PR, esegui le verifiche preliminari che non richiedono la mia presenza e predisponi la sessione per il flush e la prova G1.
> Registra tutti gli emendamenti prima del freeze. Le misure formali restano subordinate alla mia approvazione esplicita.

| Item | Condition (translated) | Effect on this protocol |
| --- | --- | --- |
| R5-1 D-CHK | Only intermediate states consistent with the order of the updates and with the request's time interval are admissible, within each system's declared guarantees. Positive and negative tests must show that the fixed check still catches genuinely wrong answers. Correctness and freshness checks stay separate. The three false positives that motivated the amendment are documented. | 10.3 (section 2 below) |
| R5-2 D-PG1M | Queries are cancelled at the 2 s deadline, with an equivalent policy for every system. Every timeout still counts as a failure. It must be verified that cancellation takes effect and that no queries or connections pile up. A preliminary test runs on the PostgreSQL case that caused the overload. | 8.2 (section 3) |
| R5-3 D-P95 | Tail latencies at 100k are descriptive. Values, sample sizes and statistical limits are still reported, with no unsupported comparative conclusion. | 8.1, 9.1, 12.2, 12.3 (section 4) |
| R5-4 D-AMZ | The original rule is kept. Q− cells with an insufficient sample are explicitly identified and excluded from comparative conclusions. | 12.2, 12.3 (section 5) |
| R5-5 Host and disk | The `.noindex` directory and waiting for indexing to finish are approved. Compressing the logs and removing the local S0 copy are authorized, provided another intact, verified and recoverable copy exists. An updated calculation of the space needed and available is requested. | 15, 16 (section 6); [`s1/DISK-2026-12-20.md`](s1/DISK-2026-12-20.md) |

## 2. R5-1: the check of concurrent stages (PLAN 10.3)

### 2.1 The three false positives

In S1's non-formal R4-S4 smoke window on `snap-webgoogle` (night of 2026-12-20, window
`s1-smoke-r4-webgoogle`, observation `00-K-CF-D-r0`, stage MH), the oracle counted three Knotrel
answers as `wrong_answer`, and the observation was NOT_EQUIVALENT
([`s1/NIGHT-2026-12-20.md`](s1/NIGHT-2026-12-20.md), finding 5). All three are `Q-br` queries
that answered `false`. Times are ns from the observation's epoch, as recorded.

| Query op | Query sent → answered | Cut (op): sent → acknowledged | Restore (op): sent → acknowledged |
| --- | --- | --- | --- |
| 1181 | 136 199 509 667 → 136 204 277 875 | 1170: 136 198 349 084 → 136 201 335 875 | 1182: 136 201 336 000 → 136 210 367 542 |
| 1185 | 136 200 375 792 → 136 204 275 959 | 1170 (the same) | 1182 (the same) |
| 8801 | 137 601 520 500 → 137 605 331 917 | 8793: 137 599 472 500 → 137 605 306 334 | 8820: 137 605 306 417 → 137 611 406 417 |

In each case the queried pair is the endpoints of an edge that is cut and then restored by the r4
restore rule, on the same writer lane. Both updates are in flight while the query is.
- **S_low**, the acknowledged updates before the send, contains neither: the edge is present, so
  the answer is `true`.
- **S_high**, the updates sent before the response, contains both: present again, so `true`.

The two states agree, but the edge is a bridge, so the state between the cut's acknowledgement
and the restore's application gives `false`. A query linearized there is correct. The rule
already called itself "necessary, not sufficient"; here it counted correct answers as wrong.

### 2.2 The amended rule

For an answered query sent at `s` and answered at `d`:
1. If S_low and S_high disagree, the query is `ambiguous`, as before.
2. If they agree and the answer equals them, it is `correct`, as before.
3. Otherwise the oracle searches the **admissible states**. An answer equal to one of them is
   `intermediate`: counted, published, and not wrong. Otherwise (G3) the freshness rule of 10.4
   applies (`stale`); anything else is `wrong_answer`.

**Admissible states** are exactly those that a linearization of the recorded intervals gives:
- the query takes effect at one instant `t` with `s < t < d`;
- each update takes effect at one instant inside its own interval, from its send to its
  acknowledgement;
- an update with an uncertain outcome (timeout, mismatch) takes effect at some instant after its
  send, or never;
- the query sees the updates that took effect before `t`, applied in real-time order;
- a sequence that is not a valid edge history (a link of a present edge) is not admissible.

So for each `t`:
- updates acknowledged before `t` are in;
- updates sent after `t` are out;
- only updates in flight at `t` may go either way.

Writer lanes are sequential, so that is at most one acknowledged update per lane.

**Within each system's declared guarantees.** Every G1 and G2 system declares that a query sees
a single state including every acknowledged write (read-your-writes after the acknowledgement).
Linearizations of the recorded intervals are exactly the states those guarantees allow:
- no system gets a state that breaks the order of the updates or the query's own interval;
- Neo4j's READ COMMITTED traversals, which may answer from no single state (section 4), get no
  mixed-state allowance; such an answer stays `wrong_answer` and is disclosed.

**Correctness and freshness stay separate.**
- The witness search uses no freshness lag.
- `stale` (10.4) is decided only for answers the search does not explain.
- The two are separate counters, and the G3 sensitivity table (12.3) is unchanged.

**Limits that never hide a wrong answer.** The search is exhaustive over the instants between
recorded times. It gives up in two cases:
- more than 12 updates are optional at one instant (4 096 states). Only uncertain outcomes can add
  more than one per lane;
- more than 2 000 answers of a stage need it.

The answer then stays `wrong_answer`, also counted as `wrong_unsearched`.

### 2.3 Tests and implementation

PR #142 implements the rule in the oracle (`crates/xcomp/src/check.rs`), and independently in the
Python cross-check (`scripts/xcomp_oracle_crosscheck.py`). Both have the same cases:

| Case | Expected |
| --- | --- |
| The three night answers, with their recorded times | `intermediate`; `true` answers stay `correct` |
| Query entirely before the cut was sent | `wrong` |
| Query sent after the restore was sent, or after it was acknowledged | `wrong` |
| Query reaching into the gap between the cut's acknowledgement and the restore | `intermediate` |
| An answer that needs update A linearized before B, when B was acknowledged before A was sent | `wrong`; `intermediate` once the intervals overlap |
| A timed-out update used before it was sent | `wrong` |
| An answer only a freshness lag explains | `stale` with the lag, `wrong` without, never `intermediate` |
| An answer the witness explains, with a lag set | `intermediate`, not `stale` |
| More optional updates than the limit | `wrong` and `wrong_unsearched` |

**Re-check of the night's records** with the fixed oracle, untimed:
- 47 open stages of the G1 hub-1M, R4 web-Google and logging A/B windows;
- every count is identical, except the three answers above: K-CF-D MH, `wrong` 3 → 0 and
  `intermediate` 3;
- the G3 window was not re-checked.

The recorded verdict of the night is kept, and the re-check is recorded as a revision of the
night report.

## 3. R5-2: cancel at the deadline (PLAN 8.2)

**The policy, for every system.** A request still in flight at its deadline, 2 s after its
intended time, counts as `timeout`; every timeout is a failure, as before. The load tool then:
1. cancels the request with the product's own mechanism;
2. waits up to 2 s, the products' own server-side timeout, for it to end;
3. keeps the connection if it ended, and closes it otherwise.

| System | Cancel | Connection |
| --- | --- | --- |
| PostgreSQL | protocol cancel request (`CancelRequest`, as `pg_cancel_backend`); the statement ends with SQLSTATE 57014 | kept |
| Neo4j | Bolt `RESET` on the same connection, which interrupts the running transaction | kept |
| Knotrel | HTTP/1.1 has no in-band cancel: the connection is closed, the only cancel an HTTP/1.1 client has | reopened before the next request |

Before r5, the tool abandoned the connection with its request still running and opened a new one.
At overload, PostgreSQL then kept the abandoned backends until `statement_timeout`. In S1 that
meant:
- up to 100 postgres processes for 64 connections;
- 11 192 "too many clients" refusals;
- about 14 GB of stack memory by the method;
- one FAILED observation.

That is client-side work no production client causes.

**Verification.**
- Every record says whether it was cancelled and whether its connection was closed. Each stage
  summary counts both (`deadline_cancel`).
- The preliminary test (R5-2, last condition) runs PG-CTE on 1M `hub`, the S1 overload case,
  with the same plan. It passes if:
  - the summaries show the cancels reused their connections;
  - no "too many clients" error occurs;
  - the number of postgres processes in the runner's 0.2 s samples never exceeds the baseline
    plus the 64 connections of the load tool, plus a few cancel connections, and returns to the
    baseline after each stage.

  Its result is recorded in `s1/` before the freeze. It ran on 2026-12-20 and passed:
  [`s1/PRE-PGCANCEL-2026-12-20.md`](s1/PRE-PGCANCEL-2026-12-20.md).

PR #143 implements the policy, with tests against fake Bolt and HTTP servers. PostgreSQL is
checked by the preliminary test.

## 4. R5-3: tail latencies at 100k (PLAN 8.1, 9.1, 12.2, 12.3)

At 100k, per-class p95 and p99 of the M stages are **descriptive only**, for any sample size:
- the report gives each value with its sample size (successful requests per stage-class and per
  round, and in total);
- the report gives the statistical limit: TAIL_LIMITED below the r3 minimum (200 for p95, 1 000
  for p99);
- they get no class and no interval, and no comparative statement rests on them.

The M stages stay at 20 s. p50, throughput, failures and the closed-loop stages are unchanged,
and the 1M and G1-R cells keep the r3 rules.

## 5. R5-4: negative queries on `snap-amazon` (PLAN 12.2, 12.3)

The restore rule of r4 is kept. On `snap-amazon` it leaves almost no Q− queries
([`s1/R4-IMPORT.md`](s1/R4-IMPORT.md)). A Q− stage-class of `snap-amazon` with fewer than 200
successful requests in a round (the r3 p95 minimum) is labelled **`INSUFFICIENT_SAMPLE`**:
- its counts, latencies and correctness are still published;
- it gets no class;
- it takes no part in any comparative statement;
- the report lists every such cell.

A wrong answer in such a cell still makes the observation NOT_EQUIVALENT: correctness is never
excluded.

## 6. R5-5: host and disk (PLAN 15, 16)

- **Campaign directory.** The formal campaign directory is under a path ending in `.noindex`,
  which Spotlight does not index. This was checked on the host on 2026-12-20: a file under a
  plain directory was found by `mdfind` after 45 s; one under `*.noindex` was not. The proposed
  name is `evidence/ext-connectivity-v1.7.0-formal.noindex/`.
- **Waiting for indexing to finish.** After the reboot that starts each session, the first
  preflight runs only once the background activity has settled:
  - the interference monitor's external CPU (the same measure as the window gate) stays below
    0.5 cores for 10 consecutive minutes;
  - the wait is bounded at 60 minutes, recorded in the session log, and outside the formal cap;
  - if it does not settle, the session does not start, and the maintainer decides.
- **Disk.** The updated accounting is [`s1/DISK-2026-12-20.md`](s1/DISK-2026-12-20.md):
  - the formal output is about 25 GB (30 GB with both spares), against 41.6 GB free;
  - the transient space is under 1 GB;
  - the 12 GB of S0 data on the host are the S0 inputs, which have no other copy and are kept;
  - closed windows are archived between sessions, so that each session starts above 35 GB.

  The thresholds are unchanged.
- **The authorized compression and removal** happen only once a second verified copy exists and
  its evidence has been shown.
