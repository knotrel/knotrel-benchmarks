# Freeze addendum A1 of the #15 comparison (2026-12-21)

Status: **approved by the maintainer** on 2026-12-21, after session S2 and before any analysis
of it. This addendum changes no frozen file. `FREEZE.json` (merged in #159) stays as it was. Each
formal collection session still checks its source against it with `xcomp_freeze_record.py
verify`, and the runner is unchanged. A1 changes only the analyzer that reads the windows, and
it records the S2 decisions taken with it.

## The maintainer's decision, verbatim

As relayed by the coordinating session:

> Approvo tutte e tre le disposizioni.
>
> 1. Analizzatore. Autorizzo l'emendamento e la correzione, limitatamente alle fasi di durata
>    inferiore all'intervallo di campionamento. I valori mancanti devono essere indicati come non
>    disponibili, mai come zero. Aggiungi un test di regressione e verifica che le metriche già
>    calcolabili rimangano invariate. Registra la modifica e gli hash delle due versioni
>    dell'analizzatore.
> 2. web-Google. Accetto la finestra come esclusivamente descrittiva, dichiarando lo sforamento di
>    20 secondi. Nessuna ripetizione e nessuna conclusione comparativa basata su questa finestra.
> 3. Hub 1M Neo4j/Cypher. Lascia mancante il giro invalidato due volte. Mantieni la
>    classificazione di prove insufficienti prevista dal protocollo, senza recuperi straordinari.
>
> Per le prossime sessioni verifica preventivamente il margine temporale disponibile per le
> ripetizioni. Se altre finestre rischiano di superare il limite, proponimi un eventuale
> emendamento prima della raccolta, mantenendo invariati i criteri di validità delle finestre già
> eseguite.

In English: all three dispositions are approved.
1. The analyzer amendment and fix are authorized, limited to stages shorter than the sampling
   interval. Missing values must be shown as not available, never as zero. Add a regression
   test, check that the metrics already computable are unchanged, and record the change with the
   hashes of both analyzer versions.
2. The web-Google window is accepted as descriptive only, with its 20-second overrun declared.
   It gets no repeat and supports no comparative conclusion.
3. On hub 1M, the Neo4j/Cypher round that was invalidated twice stays missing. The protocol's
   "insufficient evidence" classification stands, with no extraordinary recovery.

Before the next sessions, the time margin left for repeats is checked in advance. If other
windows risk exceeding the limit, an amendment goes to the maintainer before collection. The
validity criteria of windows already run stay unchanged.

## A1-1: stages shorter than one sampling interval

**Defect.** The runner samples resources every 0.2 s (`run_xcomp_window.SAMPLE_S`). A stage with
fewer than two samples gets the record `{"seconds", "samples", "insufficient_samples": true}` and
no resource figure. The frozen analyzer requires `client_limited` and the resource fields on
every stage of an OK observation, so it stops with malformed input. In S2 the U-bridge stage
lasts 0.10–0.13 s for Knotrel and PostgreSQL, and this record occurs in 64 stages of S2's
observations, 59 of them OK. Neither the smoke windows nor the analyzer's tests had this case.

**Change** (`scripts/analyze_xcomp.py`, function `short_stage` and the resource block of
`stage_metrics`):
- The amendment applies only to an `insufficient_samples` record of a stage shorter than
  `SAMPLE_INTERVAL_S` (0.2 s) with fewer than two samples. Any other such record is still
  malformed input.
- Every resource metric of that stage (`SHORT_STAGE_METRICS`: CPU, CPU per successful request,
  memory, RSS, disk written, file cache, load-tool CPU, host anonymous increase) is
  **not available**. It is stored as `null` with the reason "stage shorter than one sampling
  interval: not available", never as 0. Its cells have no value, no interval and no class.
- The stage's `client_limited` is `null`, with the same reason. The client-limit check cannot be
  made without samples, so no rule reads the stage as limited. The check has two parts:
  - load-tool CPU above 1.5 cores, which cannot be reached in 0.1 s by a load tool that issues
    a few batches;
  - send lateness, which applies only to open-loop stages, and U-bridge is not one.
- Every other metric of the stage is unchanged: latency, throughput, failures, correctness and
  read-your-writes.

**Analyzer versions (SHA-256 of `scripts/analyze_xcomp.py`):**

| Version | Source | SHA-256 |
| --- | --- | --- |
| frozen | `fde131a9`, recorded in `FREEZE.json` | `c75839c71a50956fe0ef4d3ea3da4b1e8ae8959eb3266a4936fff8959c3e2c23` |
| A1 | this pull request | `f0cfb7ce49222ee876f2e1d7334acaa96c98c29686b3f4db450708496c86f0a0` |

The output schema stays `xcomp-analysis-2`: no field is added or removed, and an output is tied
to its analyzer by the hash recorded with the run.

**Regression tests** (`scripts/tests/test_xcomp_analyze.py`, class `AddendumA1Test`):
- the resource metrics of a short stage are `null` with the reason, never 0, and have no class;
- every other cell equals the same campaign with full resource records;
- a stage of 0.2 s or more without samples is still malformed input;
- `SAMPLE_INTERVAL_S` equals the runner's `SAMPLE_S`.

**Equivalence of the metrics already computable.** Both checks can be rerun with the two
scripts in [`addendum-a1/`](addendum-a1/):
- **A campaign the frozen analyzer accepts.** `make_fixture.py` writes a synthetic campaign with
  the test fixture: G1 hub 1M with U-bridge, G1 100k, G1-R Amazon with a small negative-query
  sample, a G2 window, an OVER_MAXIMUM window, client-limited rounds and an INVALID observation
  with a repeat. It contains no measurement. Both analyzers give byte-identical outputs:
  JSON SHA-256 `21c2209fb1102ffdf1ae5c4e230016e8f7f391f715efb3403e9dc2a4b10f6275`,
  Markdown `e5a266248345ca993dbbc8c6876c86f37eb59fdb25ac241a84030f11b2a63513`.
- **S2.** The frozen analyzer cannot read S2, so it ran on a scratch copy of S2's windows in
  which only the 64 short-stage records were given placeholder resource fields (0 and
  `client_limited` false). The A1 analyzer ran on S2 itself. `compare.py` compares every cell
  except the resource metrics of the U-bridge stage, with the rounds' client-limit annotation
  set aside:
  - 1,649 cells compared, none only in one output, **0 differ**;
  - the 45 cells set aside are the U-bridge resource cells, which are `null` under A1;
  - the exclusions, the window table, the insufficient-sample list, the skipped windows, the
    block I, G3 and trade-off sections, and all 12 statements are identical;
  - no round of a short stage was client-limited in the placeholder run.

  The placeholder values exist only in that scratch copy. They are never part of an analysis.

**Collection is unchanged.** The runner, its outputs and the windows' validity criteria do not
change. Formal sessions keep running from a source archive of the frozen commit, which `verify`
accepts. Analyses run from the A1 commit, recorded with the analyzer's hash.

## A1-2: the S2 windows

- **`f-g1-r-snap-webgoogle`** ran 75.34 minutes, 20 s over its 75-minute maximum (OVER_MAXIMUM,
  `window_conformity.py` exit 7). Two repeated INVALID observations caused the overrun. The
  window is kept as **descriptive only**: its values are published with the declared overrun,
  with no class, no part in statements, no comparative conclusion and no repeat. The frozen
  analyzer already treats an OVER_MAXIMUM window this way.
- **`f-g1-hub-1000000`, arm N4J-CY, round 5**: INVALID twice (external CPU above 0.5 cores),
  so it **stays missing** (PLAN 9.4 and 15). The hub-1M Neo4j cells have 5 of 6 paired rounds,
  so they are INCOMPLETE and the statement is **insufficient evidence**, as frozen. There is no
  recovery.

## A1-3: repeat margin before later sessions

Before each later session, the time margin each window leaves for repeats is checked. A window
at risk of exceeding its maximum gets an amendment proposal to the maintainer before collection.
Windows already run keep their validity criteria.
