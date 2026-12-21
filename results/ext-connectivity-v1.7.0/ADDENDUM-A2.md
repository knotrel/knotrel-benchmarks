# Freeze addendum A2 of the #15 comparison (2026-12-21)

Status: **approved by the maintainer** on 2026-12-21. It applies **from session S3 onward**
and is not retroactive. `FREEZE.json` is not rewritten. The approved replacements of frozen
files are listed with their hashes in [`FREEZE-ADDENDA.json`](FREEZE-ADDENDA.json), which also
records addendum [A1](ADDENDUM-A1.md).

## The maintainer's decision, verbatim

As relayed by the coordinating session:

> Approvo l'opzione 1, con applicazione esclusivamente prospettica a partire da S3.
>
> * Prima di ogni ripetizione, verifica che il tempo residuo sia sufficiente per completarla,
>   incluse tutte le osservazioni ordinarie ancora previste, le operazioni di chiusura e un margine
>   prudenziale.
> * Definisci e registra preventivamente il metodo di stima del tempo necessario,
>   indipendentemente dal sistema misurato e dai risultati prestazionali.
> * Se il tempo è insufficiente, registra esplicitamente la ripetizione omessa e il motivo.
> * Mantieni la classificazione "prove insufficienti" per i soli confronti interessati dalle
>   osservazioni mancanti.
> * Conserva invariati il limite di 75 minuti, le fasi da 20 secondi e il tetto complessivo di 30
>   ore.
> * Nessuna modifica retroattiva alle finestre già raccolte, inclusa web-Google.
>
> Registra l'emendamento, gli hash delle due versioni dello script e aggiungi test di regressione
> per i casi al confine temporale.
> Procedi con la correzione e la preparazione di S3. Prima della raccolta mostrami comunque la
> tabella dei risultati di S2 appena disponibile.

In English: option 1 is approved, applied only prospectively from S3.
- Before each repeat, check that the time left is enough to complete it, including every
  ordinary observation still planned, the closing operations and a prudential margin.
- Define and record the method for estimating the time needed in advance. It must not depend on
  the system measured or on performance results.
- If the time is insufficient, record the skipped repeat and the reason explicitly.
- Keep the "insufficient evidence" classification only for the comparisons the missing
  observations affect.
- Keep the 75-minute maximum, the 20-second stages and the 30-hour cap unchanged.
- Make no retroactive change to windows already collected, web-Google included.
- Record the amendment and the hashes of both versions of the script, and add regression tests
  for the cases at the time boundary.

## Why

PLAN 9.4 says that an INVALID unit "is repeated once at the end of its window if the window's
time allows". The frozen runner repeated every INVALID observation without checking the time.
In S2, two windows needed two repeats each. One of them, web-Google, ended 20 s over the
75-minute maximum and became descriptive only (A1-2).

## The rule (`scripts/run_xcomp_window.py`)

When a repeat is next in the window's queue, the runner computes, before starting it:

    needed    = (P_repeat + A_obs) + Σ over ordinary observations still planned (P_i + A_obs)
                + A_close + M
    remaining = 75 min − (now − window start)

The repeat runs if `needed ≤ remaining`. Otherwise it is skipped. The window start is the same
instant the conformity check measures from.

| Term | Value | Definition |
| --- | --- | --- |
| `P` | from the frozen plan | planned stage time of the observation: the sum of the stage durations (`duration_s`) of its frozen plan, with the bridge sequence, which has no duration, counted as 0 (`planned_seconds`) |
| `A_obs` | 120 s | fixed allowance per observation for everything outside the stages: gate wait, restore, stack start and stop, oracle checks and records (`OBS_ALLOWANCE_S`) |
| `A_close` | 90 s | fixed allowance after the last observation: monitors, `host-after.txt`, conformity record (`CLOSE_ALLOWANCE_S`) |
| `M` | 120 s | prudential margin kept free under the maximum (`REPEAT_MARGIN_S`) |

**Independence from the system measured and from performance results.** The rule uses no
measured timing of the window being run and no figure that depends on the arm's behaviour.
- `P` comes from the frozen plans, the same stage list and durations the protocol prescribes.
- `A_obs`, `A_close` and `M` are constants, the same for every arm, dataset and block.
- They were set once, before S3, above the largest operational times recorded in S2:
  - S2 spent at most 111 s outside the planned stages in any observation slot, over all
    90 observations of every arm;
  - its closing took at most 53 s.

  These are operational durations (gate, restore, checks), not performance results. They are
  never recomputed during collection.

**Order.** Ordinary observations always run first, because repeats are queued at the end of the
window. When a repeat is considered, the ordinary observations still planned normally number 0.
The rule counts them all the same, as the decision requires.

**Skipped repeat.** A skipped repeat is recorded in the window's `window.json` under
`skipped_repeats`. The entry gives the arm, the round, the position, `needed_s`, `remaining_s`,
the ordinary observations still planned, and the reason, for example "repeat skipped
(addendum A2): needs 450 s, 400 s left before the 75-minute maximum". The window also records the
constants under `repeat_rule`. The INVALID observation stays in the evidence. Its round is
missing, exactly as after a second INVALID (PLAN 15).

**Which comparisons become insufficient evidence.** Only the affected ones, through the
unchanged analyzer (A1). A missing round makes INCOMPLETE only the paired cells of the arm that
lacks it, so only that arm's statement for that dataset can become insufficient evidence. Every
comparison of a window is against its reference arm (K-CF-D in G1), so a missing reference round
affects every comparison of that dataset. That follows from the pairing, not from A2.

**Unchanged.** The 75-minute maximum, the 20 s stages at 100k, the 15 s scope of R6-2, the 30 h
cap, the rule of one repeat per INVALID observation, the gate and every validity criterion.

**Block I** is outside A2. Its units have no stage plan, so the rule has no planned time to use.
Block I is frozen as "smoke pending". Its time estimate is set with the addendum that follows
its non-formal smoke run, before any block I window. Until then, the rule does not change its
behaviour.

**Latest start of a repeat under A2.** These follow from the frozen plans and the constants:

| Windows | P (planned stage time) | A repeat runs if it starts by |
| --- | --- | --- |
| G1 100k and 10k (6 windows) | K-CF-D, N4J-CY 155 s; PG-CTE 205 s | 66.9 min; PG-CTE 66.1 min |
| G1 1M and G1-R (already collected; for reference only) | 135 s; PG-CTE 180 s | 67.2 min; PG-CTE 66.5 min |
| K (3 windows) | 95 s | 67.9 min |
| G2 (2 windows) | 125 s | 67.4 min |
| G3 (4 windows) | 130 s | 67.3 min |

Applied to S2, A2 would have skipped the second repeat of the hub-1M and web-Google windows.
It is not applied to S2: those windows keep their status and their validity criteria (A1-2).

## Verification of the frozen record (`scripts/xcomp_freeze_record.py`)

`verify --addenda FREEZE-ADDENDA.json` accepts a frozen script or configuration file that differs
from the record only when the file equals the end of its chain of approved replacements: frozen
hash, then A1, then A2, in approval order. An intermediate version is still a difference.
- The addenda file must name the SHA-256 of `FREEZE.json`.
- Each addendum must carry its verbatim approval.
- Without `--addenda`, verify behaves as before.

S3 and later sessions run `verify --inputs --addenda`.

## Script versions (SHA-256)

| File | Frozen (`FREEZE.json`) | After this addendum |
| --- | --- | --- |
| `scripts/run_xcomp_window.py` | `038657857a234290e97b4788ea259336051db619f78c1b5142a4109e2f0a7add` | `eb1f88eb679b…` (full hash in `FREEZE-ADDENDA.json`) |
| `scripts/xcomp_freeze_record.py` | `744baa374197…` | `16865658091f…` (idem) |
| `scripts/analyze_xcomp.py` (A1, unchanged here) | `c75839c71a50…` | `f0cfb7ce4922…` |

## Regression tests

`scripts/tests/test_xcomp_runner.py`, class `RepeatTimeCheckTests`:
- just enough time (`remaining = needed`): the repeat runs;
- just short (10 ms less): it is skipped;
- the margin edge: time for the repeat and the closing but 1 s short of the margin, skipped, and
  exactly the margin, run;
- ordinary observations still planned are counted;
- past the maximum, a repeat never runs;
- the frozen plans give the expected planned times;
- the allowances are fixed constants.

`scripts/tests/test_xcomp_freeze_record.py`, class `AddendaTests`: the latest approved version is
accepted, an intermediate version is refused, a replaced file without addenda differs, the addenda
must name this freeze record, and the chain ignores an addendum written for another version.

The analyzer reads the new `window.json` fields without change. On the A1 synthetic campaign,
adding `skipped_repeats` and `repeat_rule` leaves its output byte-identical.
