# Freeze addendum A4 of the #15 comparison (2026-12-22): four ABBA quartets per two-arm window

Status: **approved by the maintainer** on 2026-12-22, after session S4 and before any further
measurement. It applies from session S5. `FREEZE.json` is not rewritten. The chain in
[`FREEZE-ADDENDA.json`](FREEZE-ADDENDA.json) gains the A4 entry: three scripts at their new
version, and the new window specifications as campaign files.

## The maintainer's decision, verbatim

As relayed by the coordinating session:

> Approvo l'opzione 1.
>
> * Quattro quartetti per finestra per K, G2 e G3, mantenendo le 8 coppie e l'intervallo di
>   confidenza del 99,2%.
> * Autorizzo la ripetizione delle quattro finestre K e G2 di S4. Le misure originali restano
>   pubblicate come descrittive, separate dalle nuove raccolte formali.
> * Registra l'emendamento prima delle nuove misure, documentando la discrepanza tra piano, script
>   e analizzatore.
> * Aggiungi un controllo automatico preliminare che verifichi la compatibilità tra numero di
>   osservazioni, coppie e requisiti statistici per tutte le finestre rimanenti.
> * Mantieni il tetto complessivo di 30 ore.
>
> Procedi quindi con S5 e con le finestre integrative.

In English:
- Four quartets per window for K, G2 and G3, keeping the 8 pairs and the 99.2 % interval.
- The four K and G2 windows of S4 may be repeated. The original measurements stay published as
  descriptive, apart from the new formal collections.
- Record the amendment before the new measurements, documenting the discrepancy between the plan,
  the scripts and the analyzer.
- Add an automatic preflight check that the number of observations, the pairs and the statistical
  requirement agree, for every remaining window.
- Keep the overall cap of 30 hours.

## The discrepancy

Three frozen sources disagreed about the two-arm blocks (K, G2, G3):

| Source | What it says | Paired rounds per arm per dataset |
| --- | --- | --- |
| PLAN 11.3 and 12.1 | "Two-arm blocks: 8 rounds (two quartets), with the interval `[d(1), d(8)]` (99.2 %)" | 8 |
| PLAN 11.1, R6-1 (r6) and the frozen specifications | K and G2: one window per dataset of "8 observations (two ABBA quartets)"; G3: two windows per dataset of one quartet each | K, G2: 4; G3: 2 per window, 4 per dataset |
| Runner `schedule` | two observations of each arm per quartet, so a quartet gives 2 paired rounds | as in the specifications |
| Analyzer `PLANNED_ROUNDS` | 8 for K, G2 and G3; fewer paired rounds is INCOMPLETE | 8 |

PLAN 11.3 counted 8 *observations* as 8 *rounds*. Each paired round needs one observation of each
arm, so two quartets give 4 paired rounds. The precision record of r5 ("K: 2 windows of 2
quartets", pooled over 2 windows) gave 8. R6-1 moved K to one window per dataset, and G2 and G3
already had the shortfall.

Effect in S4: every K and G2 comparison was INCOMPLETE, so "insufficient evidence", although no
round was missing. With 4 pairs, no order-statistic interval reaches 95 %: `[d(1), d(4)]` covers
87.5 %.

## The change

**Windows.** Each new window has four ABBA quartets: 16 observations, 8 paired rounds per arm,
interval `[d(1), d(8)]` with 99.2 % coverage, unchanged. G3 becomes one window per dataset, like
K and G2, so that it has four quartets per window and 8 pairs per dataset.

| New window (`-q4`) | Replaces | Block | Observations |
| --- | --- | --- | --- |
| f-g2-hub-100000-q4 | f-g2-hub-100000 (never run) | G2 | 16 |
| f-g3-sparse-d4-100000-q4 | f-g3-sparse-d4-100000-1 and -2 (never run) | G3 | 16 |
| f-g3-hub-100000-q4 | f-g3-hub-100000-1 and -2 (never run) | G3 | 16 |
| f-k-sparse-d4-100000-q4 | f-k-sparse-d4-100000 (S4, now descriptive) | K | 16 |
| f-k-ring-100000-q4 | f-k-ring-100000 (S4, now descriptive) | K | 16 |
| f-k-hub-100000-q4 | f-k-hub-100000 (S4, now descriptive) | K | 16 |
| f-g2-sparse-d4-100000-q4 | f-g2-sparse-d4-100000 (S4, now descriptive) | G2 | 16 |

[`addendum-a4/make_specs.py`](addendum-a4/make_specs.py) writes the specifications. Each copies
the frozen specification of its block and dataset, including the per-arm plans with their stages
and rates, unchanged. Only these change:
- the window name;
- `rounds`, now 16;
- the order seed. It is drawn from the new name exactly as the freeze drew every seed, as the
  first 31 bits of SHA-256 of `"1518:<window>"`.

The script is deterministic, and a test regenerates its output and compares the bytes. Outputs:
`addendum-a4/specs/`, `ORDER-A4.json` (`97f9803c…`) and `SPECS-A4.sha256` (`1c190f1a…`).

**Runner** (`scripts/run_xcomp_window.py`):
- `pairing_preflight(spec)` takes the frozen schedule and counts the rounds in which every arm
  has an observation. It refuses a formal window of a paired block (G1, K, G2, G3) when that count
  is below `PAIRS_REQUIRED` (6 for G1, 8 otherwise), or when the coverage `1 − 2·0.5ⁿ` is under
  95 %.
- `window` runs this check before it creates the window directory, so a refused window leaves
  nothing behind.
- The `preflight --spec …` subcommand prints one JSON line per window and exits 1 if any fails.
  From S5, each launch script runs it over all its windows before the settle wait.
- A test keeps `PAIRS_REQUIRED` equal to the analyzer's `PLANNED_ROUNDS`.

**Analyzer** (`scripts/analyze_xcomp.py`):
- The S4 windows f-k-sparse-d4-100000, f-k-ring-100000, f-k-hub-100000 and f-g2-sparse-d4-100000
  are in `SUPERSEDED_WINDOWS`.
- They are analyzed per window and descriptively, with the class `SUPERSEDED`. They never join a
  pool or a statement, so they are reported apart from the formal `-q4` collections.

**Verify** (`scripts/xcomp_freeze_record.py`):
- An addendum may list `campaign_files`: paths in the session directory, with their SHA-256.
- Verify checks each one: a specification must be present, and any listed file that is present
  must match its hash.
- `check_addenda` refuses absolute paths and paths that climb out with `..`.

## Script versions (SHA-256)

| File | Before (A3 / A2) | After (A4) |
| --- | --- | --- |
| scripts/analyze_xcomp.py | `4901c6684007f7b1a6ae242cd6fd31af709b778029521ae2720d3d51c98ddc4e` | `d6fc87b4fd8c37bf1fcd257771a43cf78a8c606d676d32addf9d780859eb0143` |
| scripts/run_xcomp_window.py | `eb1f88eb679be172db928bde07377b7a81d7d6c6e6c00cf2cae712e8d93295fe` | `242737f486d6bfc8ea69d0d19c11f4315052cc216577b2a7580aca91bb960fd4` |
| scripts/xcomp_freeze_record.py | `16865658091f0753f25ebef1dbd03921ee820744372c42a25606b44a1f3d3c6b` | `cf5407bd20313766e6ee592bc83c6ccf10a2cdffc7fb8c0ca0c3f80ef4bf66dd` |

## Preflight over every window

[`addendum-a4/PREFLIGHT.txt`](addendum-a4/PREFLIGHT.txt) holds the full output.

| Windows | Result |
| --- | --- |
| The 7 `-q4` windows | pass: 16 observations, 8 paired rounds, coverage 99.2 % |
| The 3 block I windows | not checked: block I has no paired analysis |
| The 9 frozen K, G2 and G3 windows of one or two quartets | refused: 4 or 2 paired rounds, coverage 87.5 % or 50 % |
| The 11 G1 windows, all collected | pass: 6 paired rounds, coverage 96.9 % |

## Effect on the evidence already collected

- **S2 and S3:** the A4 analyzer gives outputs byte-identical to their recorded A3 analyses.
- **S4, G1 window:**
  - all 316 cells and the 3 statements of f-g1-fragmented-100000 are identical;
  - the exclusions are identical.
- **S4, K and G2 windows:**
  - their 872 cells move from pooled INCOMPLETE to per-window SUPERSEDED;
  - every per-arm median is unchanged;
  - the 4 "insufficient evidence" statements are no longer made.

## Time budget (cap: 30 h of formal windows, P6/R4-3)

Formal windows already run, counted from each window's start to its last record:
- S2: 335.6 min
- S3: 332.0 min
- S4: 131.2 min
- Total: **13.31 h**. The S1b smoke windows are outside the cap.

Remaining windows:

| Windows | Estimate | Upper bound |
| --- | --- | --- |
| K `-q4` ×3 | 33 min each, from S4's 16 min for 8 observations | 75 min each |
| G2 `-q4` ×2 | 42 min each, from S4's 20.4 min for 8 | 75 min each |
| G3 `-q4` ×2 | 48 min each: 34.8 min of stages, plus about 45 s per observation | 75 min each |
| I ×3 | 60 min each (PLAN 14) | 75 min each |
| Spares ×2, only to replace a STOPPED_NONCONFORMING window | 0 | 75 min each |

| Total | Hours | Margin under the cap |
| --- | --- | --- |
| Estimate, without spares | 13.31 + 4.65 + 3.0 = **≈ 21.0 h** | |
| Estimate, with both spares at their maximum | **≈ 23.5 h** | |
| Every remaining window at its 75-minute maximum, both spares included | 13.31 + 12 × 1.25 = **28.3 h** | 1.7 h |

## Tests

| File | Tests |
| --- | --- |
| `test_xcomp_runner.py`, `PairingPreflightTests` | 8 |
| `test_xcomp_analyze.py` | 1 (superseded window apart, `-q4` window pooled alone with n = 8) |
| `test_xcomp_freeze_record.py` | 1 (campaign files: missing, matching, differing, malformed) |

`PairingPreflightTests` covers:
- four quartets pass;
- one or two quartets fail;
- G1 passes;
- unpaired and non-formal windows are not checked;
- a refused schedule;
- refusal before the window directory exists;
- the requirement equals the analyzer's;
- the specifications are reproducible and all pass.

All 174 xcomp tests pass.
