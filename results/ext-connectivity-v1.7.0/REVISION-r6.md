# Revision r6 of the #15 protocol (2026-12-20)

Status: **approved by the maintainer** on 2026-12-20, before the freeze. Their answer, verbatim,
as relayed by the coordinating session: "Approvo tutte" ("I approve all of them"). It approves
the three recommendations of [`freeze-prep/FREEZE-PREP.md`](freeze-prep/FREEZE-PREP.md),
section 5. The campaign is not frozen. The freeze and the formal sessions each still need the
maintainer's explicit approval.

## R6-1 (D-K): block K in three windows

**Why.** PLAN 11.1 counted 2 windows for block K's three datasets (100k `sparse-d4`, `ring`,
`hub`). The precision record of section 15 also said "K: 2 windows of 2 quartets". A window
specification holds one dataset, and observations from two windows are never paired (PLAN 11.2).
Three datasets do not fit into two windows without breaking one of these rules.

**Rule.** Block K runs **3 windows, one per dataset**. Each window has 8 observations: two ABBA
quartets of K-CF-D and K-BFS-D, the order drawn from the window's seed. The stages are unchanged:
R1, R16, U and M2, with 20 s open-loop stages.

**Time.**
- About 32 minutes of observations per window: 8 observations of about 4 minutes, from the
  ~48 minutes PLAN 14 planned for 12 observations.
- About 47 minutes per window with overhead, so about 2.4 h for the block (2.1 h planned).
- The formal total grows by about 0.3 h. PLAN 14 is updated: 20 formal windows in the core
  matrix; about 27.1 h with G1-R and about 29.9 h with both spares, under the 30 h cap.
- The final freeze package projected about 24.7 h for the formal windows; it is now about
  25.0 h.

## R6-2 (D-15S): scope of the 15 s fallback

**Why.** PLAN 14's fallback is worded for G1 as a whole. A5 and R5-3 keep the M stages at 20 s at
100k, because there the per-class tails are already descriptive and shorter stages would leave
too few samples. The projection above 72 minutes (FREEZE-PACKAGE-FINAL, section 4: 73.8 min)
comes from the smoke window on 1M hub. The G1-R smoke window (web-Google) behaves the same.

**Rule.** Open-loop stages last **15 s in the two 1M G1 windows (`sparse-d4`, `hub`) and the
three G1-R windows**. Every other window keeps 20 s: the six G1 windows at 10k and 100k, K, G2
and G3.

**Disclosed estimate.** No G1 window at 100k has run from `.noindex` with the final plans. With
20 s stages, about 65–68 minutes per window are expected, under the 72-minute threshold:
- the stage durations are the same as at 1M;
- the restore and the oracle checks between observations are shorter on 100k graphs.

The first formal 100k G1 window checks this. If it projects above the 75-minute cap, the rules of
PLAN 14 and 15 apply unchanged (OVER_MAXIMUM is reported, never hidden). Only the maintainer can
decide to extend the fallback, as a new revision.

## R6-3 (D-I): block I before the freeze

**Why.** The window runner had no procedure for block I, and its specification validator refused
the block.

**Rule.** Block I runs through `run_xcomp_window.py window` with `"block": "I"`. The procedure is
in TOOLING.md and in the runner's docstring.
- **Windows.** One window is one repetition over the 8 G1 datasets and 7 systems. The systems are
  rotated by repetition and by dataset.
- **Timings.** Each unit records `load_s`, `index_s`, `ready_s`, `first_query_s` and
  `restart_to_ready_s`, plus the edges held after a restart.

PLAN 11.1 and 12.3 are otherwise unchanged. A non-formal smoke test of block I on one dataset
should check the procedure and its time per unit before the freeze, with the maintainer's
go-ahead.
