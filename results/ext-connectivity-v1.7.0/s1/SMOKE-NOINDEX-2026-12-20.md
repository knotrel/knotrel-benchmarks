# G3 and R4-S4 smoke windows from `.noindex`, 2026-12-20

The maintainer approved repeating the two remaining smoke windows from the `.noindex` campaign
directory ("Sì, rifalle"). They are non-formal SMOKE windows. Nothing is frozen, and no formal
S2–S6 window ran.

| Window | Night of 2026-12-20, plain directory | This run, `.noindex` |
| --- | --- | --- |
| G1, hub 1M ([`ATTENDED-2026-12-20.md`](ATTENDED-2026-12-20.md)) | 5 of 6 attempts INVALID | 0 of 3 INVALID |
| **G3, hub 100k** | 4 of 4 attempts INVALID | **0 of 2 INVALID** |
| **R4-S4, web-Google** | 3 of 5 attempts INVALID, 1 FAILED, 1 NOT_EQUIVALENT | **0 of 3 INVALID, 0 FAILED, 0 NOT_EQUIVALENT** |

**All 8 smoke observations of 2026-12-20 from `.noindex` are OK on their first attempt.** Every
answer was correct, every final state equal to the oracle's, and no window swapped.

## What ran

| Item | Value |
| --- | --- |
| Campaign directory | `evidence/ext-connectivity-v1.7.0-formal.noindex/s1b-2026-12-20/`, the same as the attended session. Work copies, records and outputs are written under `.noindex`. Inputs are read through symlinks to `s0-2026-12-19/`. |
| Specs | the night's plans, byte-identical: G3 `plan-smoke-g3-hub100k.json` (SHA-256 `49ab88d3…`); R4 `plan-smoke-r4-webgoogle-{K-CF-D,N4J-CY}.json` (`5217ee3c…`) and `-PG-CTE.json` (`3cc32f23…`). The window specs differ from the night's only in the window name (`smoke-g3-hub100k.json` `120505e9…`, `smoke-r4-webgoogle.json` `f367fb2b…`). Seed 1518, one round, retention `all`. Hashes in `SPECS.sha256`. |
| Load tool | `xcomp` from `main` at `8ed6d4b5`, SHA-256 `6fa71ea19adcfc8ce729bf21ac441295134cdb04f96f65875df8ed46d5a5b7e3`. It has the r5 check of admissible intermediate states (#142), the cancel at the 2 s deadline (#143) and the compressed final export (#147). |
| Runner | `run_xcomp_window.py` SHA-256 `727d4037…`, unchanged since the attended session |
| Core | `knotrel` at `6dc8887e`, clean except one untracked path |
| Host | Docker Desktop not running; the W5/W6 session idle; host lock held by the runner for each window |
| Settle wait (R5-5) | 17:29:01–17:39:03: settled after 601 s, which is the minimum (600 s window). The host was already quiet. |
| Windows | G3 17:39:03–17:45:53 (6.8 min); R4-S4 17:45:53–17:59:07 (13.2 min) |

## G3 smoke, hub 100k

Window `s1b-smoke-g3-hub100k`: one round of PGK-F and N4J-GDS. Stages: warm-up, R16, U-B16,
U-B256, M1 at 4 142/s and M2 at 629/s with markers, then L (a backlog of 100 000 changes, queries
at 4 142/s for 60 s).

- **Status:** COMPLETE, CONFORMING, 6.8 min. The night took 14.0 min, with repeats.
- **Validity:** both observations OK at the first attempt.
- **Correctness:**
  - 0 wrong and 0 intermediate answers;
  - `not_equivalent` false in every stage;
  - final source states equal to the oracle's (400 000 edges, none missing or unexpected);
  - 10 000 sampled answers of each derived index (Knotrel for PGK-F, the GDS labels for
    N4J-GDS) correct.

| Arm | Peak external CPU, trailing 10 s | Mean | R16 ok/s | Stale answers M1 / M2 (same under 1 s, 250 ms and the literal rule) | Max marker lag M1 / M2 (ms) | L: backlog written in | L: drained after the backlog | Stack memory peak |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| PGK-F | 0.29 | 0.10 | 100 774 | 43 / 4 | 50 / 54 | 2.04 s | 11 ms | 0.73 GB |
| N4J-GDS | 0.26 | 0.12 | 37 584 | 85 / 11 | 83 / 106 | 2.90 s | 32 ms | 2.97 GB |

- M1 offered 83 104 queries and M2 12 578, and every one succeeded. In L, all 248 796 queries
  succeeded; the L check found 0 wrong among them.
- The largest marker lag, 106 ms, is below the 250 ms sensitivity bound, so all three stale rules
  count the same answers.
- Night for comparison (descriptive): PGK-F 41–44 stale in M1 and N4J-GDS 87–92; drains of 11 ms
  and 38 ms.
- The one-second peaks reached 1.04 cores twice: `spindump` (0.89) during PGK-F and `fseventsd`
  during N4J-GDS. The trailing 10-s mean stayed below 0.3.

## R4-S4 smoke, web-Google

Window `s1b-smoke-r4-webgoogle`: one round of K-CF-D, PG-CTE (with the PG-BFS stages) and N4J-CY,
at the rates of the night (W1 2 958, W2 438 and W3 228/s, R_high 5 378/s).

- **Status:** COMPLETE, CONFORMING, 13.2 min. The night took 22.0 min, with repeats and a failure.
- **Validity:** all three observations OK at the first attempt.
- **Correctness:**
  - 0 wrong answers;
  - `not_equivalent` false everywhere;
  - final states equal to the oracle's.

| Arm | Peak external CPU, trailing 10 s | R16 ok/s | M1 ok/s (offered 2 958) | MH ok/s (offered 5 378) | Deadline cancels (closed) | Stack memory peak |
| --- | --- | --- | --- | --- | --- | --- |
| K-CF-D | 0.20 | 101 553 | 2 969 | 5 394 | 0 | 0.56 GB, WITHIN |
| PG-CTE | 0.18 | 15.1 (140 timeouts) | 95.9 (1 515 timeouts, 54 570 not sent) | 94.5 (1 519 timeouts, 101 845 not sent) | 4 716 (0) | 31.4 GB by the unvalidated method (upper bound 33.6 GB); UNRESOLVED |
| PG-CTE, PG-BFS stages | R16-P2 230 | M1-P2 328 (257 timeouts, 51 272 not sent) | — | 257 (0) | (same stack) |
| N4J-CY | 0.25 | 12 689 | 2 969 | 5 394 | 0 | 4.05 GB, WITHIN |

- **K-CF-D: one answer accepted as an admissible intermediate state** (r5 R5-1): a Q-br query in
  MH. It is the pattern behind the night's three false positives: an edge cut and restored while
  the query was in flight. Under the rule of r5 the answer matches a state that a linearization of
  the recorded intervals admits, so it is `intermediate`, not `wrong`. The observation is
  equivalent. The night's observation was NOT_EQUIVALENT under the two-state rule, and the r5
  re-check classified the same three answers this way (NIGHT, revision r5).
- **PG-CTE no longer fails.** The night's repeat FAILED, because connection slots were still held
  by abandoned backends. With the cancel at the deadline:
  - PostgreSQL logged 0 "too many clients", 4 651 `canceling statement due to user request` and
    341 `statement timeout` lines;
  - the only FATAL was the readiness probe's `the database system is starting up`;
  - every timeout still counts as a failure (R5-2).
- **`skipped`** updates (1 298 in M1-P2, 1 374 in M1, 566 in M2, 2 631 in MH) are the updates
  that a writer lane drops after a failed one (TOOLING, "Outcomes"). They occur only in PG-CTE's
  timed-out stages.
- **PG-CTE memory:** as on hub 1M, the unvalidated method gives about 31 GB, while the host's
  anonymous memory grew by 4.9 GB. Under A4, budget compliance is UNRESOLVED and nothing is
  claimed from that figure.

## Background activity

Over the three windows from `.noindex`, `mds`, `mds_stores` and `mdworker_shared` reached at most
0.09 core in one second, against up to 1.05 cores in the night. The remaining short peaks come
from `fseventsd`, XProtect, `spindump` and `WindowServer`. No trailing 10-s mean came within
0.2 core of the 0.5 limit.

| Observation | Peak external CPU, trailing 10 s | Mean | Largest 1-s sample |
| --- | --- | --- | --- |
| G1 K-CF-D / PG-CTE / N4J-CY | 0.16 / 0.19 / 0.29 | 0.09 / 0.10 / 0.10 | 0.28 / 0.43 / 0.52 |
| G3 PGK-F / N4J-GDS | 0.29 / 0.26 | 0.10 / 0.12 | 1.04 / 1.04 |
| R4 K-CF-D / PG-CTE / N4J-CY | 0.20 / 0.18 / 0.25 | 0.09 / 0.09 / 0.11 | 0.49 / 0.44 / 0.43 |

**Correction to [`ATTENDED-2026-12-20.md`](ATTENDED-2026-12-20.md):** its peak for the G1 PG-CTE
observation reads 0.18. Recomputed with every gate sample of the trailing 10 s, it is 0.19. The
first computation used only the samples inside the observation, so the first seconds had a
shorter window. The other G1 figures and every verdict are unchanged: the gate itself always
used all samples.

## Sizes and lengths (for the freeze package)

| Window | On disk | Per observation | Window length | Gaps between observations |
| --- | --- | --- | --- | --- |
| G1 hub 1M | 192 MB | 55 (K-CF-D), 67 (PG-CTE), 71 (N4J-CY) MB | 12.8 min | 29, 41, 54 s, then 54 s tail |
| G3 hub 100k | 114 MB | 50 (PGK-F), 64 (N4J-GDS) MB | 6.8 min | 29, 16 s, then 26 s tail |
| R4-S4 web-Google | 192 MB | 52 (K-CF-D), 66 (PG-CTE), 74 (N4J-CY) MB | 13.2 min | 59, 39, 52 s, then 53 s tail |

With the final export compressed (#147), a PG-CTE or N4J-CY observation at 1M takes 66–74 MB. It
took 172–186 MB in the night ([`DISK-2026-12-20.md`](DISK-2026-12-20.md)). The compressed export
is 45 MB, a ratio of about 3.4 to 1 against the 152 MB plain file.

## Evidence

On the host, under `evidence/ext-connectivity-v1.7.0-formal.noindex/s1b-2026-12-20/`:
- `settle-pre-g3r4/`;
- `windows/s1b-smoke-g3-hub100k/` and `windows/s1b-smoke-r4-webgoogle/`: window records, gate
  telemetry, preflight, memory and observations;
- `logs/chain2.out`, `logs/smoke-g3.log` and `logs/smoke-r4.log`;
- `specs/` with `SPECS.sha256`.

The `fs_usage` traces of the flush check stay on the host only (ATTENDED, revision 1).
