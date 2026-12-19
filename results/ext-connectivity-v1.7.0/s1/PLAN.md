# S1: checks before the freeze (#15, external connectivity comparison)

Status: **proposed, not run.** S1 starts only when the coordinating session says so, after the
maintainer has arranged a reboot window. Nothing in S1 is a formal measurement: every result is
labelled non-formal, and no comparison between systems is drawn from it.

Basis:
- [PLAN.md](../PLAN.md), revision r3: the maintainer's approval of 2026-12-19, conditions A1–A10;
- section 17, step 7 (smoke windows);
- [TOOLING.md](../TOOLING.md);
- [REVIEW-updates-g3.md](../REVIEW-updates-g3.md);
- [S0 report](../s0/REPORT.md).

## What S1 must establish

| Check | Condition | Question | Pass rule |
| --- | --- | --- | --- |
| S1-1 dispatcher at low rates | A2 | With full yield (`--dispatch-spin-us 1000000`, identical for every system), is the load tool's send lateness small at the lowest frozen rates? | for every arm, lateness p99 ≤ 1 ms and load-tool cores ≤ 1.5 at 12, 24, 36 and 100/s (the CLIENT_LIMITED rule of PLAN 9.4) |
| S1-2 cause of the late sends with PostgreSQL | A3 | S0 saw late sends with PostgreSQL at 1.8–5.5 stack cores (reliable steps), and not with Knotrel. Is the dispatcher thread losing the CPU to the backends? | descriptive. The result names the cause or says it was not found. If a QoS setting for the load tool removes the lateness, it goes to the maintainer as a candidate change before the freeze, applied to every system. |
| S1-3 PostgreSQL memory method | A4 | Does "segment once" match an independent measurement? | for three moments under load, the method's total is within 10 % of the host's anonymous memory increase over the idle baseline (`vm_stat`), and each process's segment resident part is at most its footprint. Then `PG_MEMORY_METHOD_VALIDATED` is set before the freeze. Otherwise the upper bound is reported and budget compliance stays unresolved (PLAN 9.2). |
| S1-4 Knotrel logging A/B | A6 | What does `RUST_LOG=info` cost against `warn`? | descriptive. The measured cost is published in the report (throughput, latency p50/p99, CPU, bytes written). `warn` stays frozen. |
| S1-5 stage L and deviation 6 | A8 | Does stage L run as designed: backlog written while the derived side runs, a marker after it, the drain measured? | the stage completes; the drain marker is seen; the oracle check of stage L passes with its history; a PGK-F answer that matches a state inside a backlog batch is accepted, not counted as wrong (PLAN 10.4) |
| S1-6 compression ratio | A7 | How large are the compressed raw records? | descriptive. `records` in each `observation.json` gives bytes before and after; the projection of PLAN 16 is updated. |
| S1-7 G3 batch path | A8, review findings 2, 6, 7 | Do the G3 batch statements give the oracle's edge set in PostgreSQL and in the Knotrel index? | `xcomp oracle final` passes after stages U-B16 and U-B256 of PGK-F on both systems' edge sets. The frozen traces' batches in U-B16, U-B256 and L-backlog all mix links and cuts (checked on hub 100k and 1M), so one non-formal step adds a links-only and a cuts-only batch at B = 16 and 256. `EXPLAIN` of the batch INSERT in both forms is recorded. |
| S1-8 sample sizes for p95 at 100k | A5 | Do the 100k cells' M stages give at least 200 successful requests per class? | computed below from the S0 rates, then confirmed from S1-9's summaries |
| S1-9 smoke windows (PLAN 17.7) | — | observation length, warm-up adequacy (R16 median of the first and last 5 s within 10 %), rewind time, oracle checks, balance of the run order, window length against the 75-minute cap | as in PLAN 17.7; a G1 window projected above 72 minutes moves its open-loop stages to 15 s (PLAN 14) |
| S1-10 flush check (PLAN 5.6) | — | Does each durable arm issue `F_FULLFSYNC` per acknowledged commit? | `sudo fs_usage -f filesys`, run by the maintainer or delegated explicitly |

### S1-8 computed from S0 (before running)

At the lowest frozen rates, a 20 s M1 stage with 95 % queries gives these successful requests per
class (class weights of PLAN 7.1; Q− has two sub-classes):

| Cell (R_low W1) | Stage queries | Q+s | Q+l | Q− each | Q-br |
| --- | --- | --- | --- | --- | --- |
| hub 100k, G1 and G2 (12/s) | 228 | 91 | 45 | 34 | 22 |
| ring 100k (14/s) | 266 | 106 | 53 | 39 | 26 |
| sparse-d4 100k (15/s) | 285 | 114 | 57 | 42 | 28 |
| sparse-d4 100k, G2 (20/s) | 380 | 152 | 76 | 57 | 38 |
| sparse-d16 100k (36/s) | 684 | 273 | 136 | 102 | 68 |

The stage aggregate reaches 200 in every cell, but **per-class p95 is TAIL_LIMITED in almost every
100k cell**: only Q+s at sparse-d16 passes. With the 20 s stages approved under A5, per-class tails
at 100k will be descriptive. Pooling rounds is not an option, because rounds are the independent
units. This needs the maintainer's attention at the pre-freeze review: either accept descriptive
per-class tails at 100k, or authorize longer M stages there (40 s gives 456–1 368 queries).

## Preconditions

- Reboot, then a quiet host: no other campaign, no heavy build or test, and W2 paused, confirmed by
  the coordinating session. The window runner's preflight and interference monitor apply as in
  every window.
- Disk: at least 35 GB free on the volume (PLAN 16), after the S0 cleanup.
- Products, traces, datasets and binaries of S0, unchanged except the tools rebuilt from the merged
  revision that records r3. Their hashes are recorded in each step's directory.
- The `xcomp` binary built from the merged tools, so that the dispatcher default is 1 000 000 µs,
  the PostgreSQL batch counts are checked before COMMIT, and the records are compressed.

## Run order and time budget

Two sessions, each after a reboot. Times are host time, from the S0 timings (stack start and
restore 1–3 min at 100k, about 5 min at 1M; a 10 s step plus rewind about 12 s).

**Session A, about 2.8 h** (diagnostics, `xcomp_calibrate.py`):

| Step | Command (non-formal) | Arms and data | Time |
| --- | --- | --- | --- |
| S1-1 | `lateness --mix M1 --rates 12,24,36,100 --reps 3` (phases `default` and `load-qos`) | K-CF-D, K-BFS-D, K-CF-M, PG-CTE, PG-CTE-U, PGK-F, N4J-CY, N4J-GDS on hub 100k | 8 × 8 min ≈ 65 min |
| S1-2 | `lateness --mix M1 --rates 12,14,28 --reps 3 --renice` | PG-CTE and PG-CTE-U, hub 100k; PG-CTE `--mix M3 --rates 50,100` on sparse-d4 1M | 3 × 10 min ≈ 30 min |
| S1-3 | `pg-memory-validate` | PG-CTE on hub 1M, PG-CTE-U and PGK-F on hub 100k | 3 × 8 min ≈ 25 min |
| S1-4 | four one-arm SMOKE windows of K-CF-D on sparse-d4 100k, order `info, warn, warn, info` (`knotrel_log` in the spec) | K-CF-D | 4 × 9 min ≈ 35 min |
| | preflight, quiet-host check, records | | ≈ 15 min |

In S1-1, `load-qos` runs the load tool under `taskpolicy -t 0 -l 0` (highest throughput and
latency tiers of macOS; no privilege, no unsafe code). In S1-2, `reniced` sets nice +10 on every
stack process, as a diagnostic; it runs last, and the stack is then stopped.

**Session B, about 2.7 h** (smoke windows, `run_xcomp_window.py`, block SMOKE):

| Step | Window | Time |
| --- | --- | --- |
| S1-9 G1 | K-CF-D, PG-CTE, N4J-CY on hub 1M, the frozen G1 plan (both arms' PG-BFS stages included) | ≈ 50 min |
| S1-5, S1-7, S1-9 G3 | PGK-F, N4J-GDS on hub 100k, the G3 plan with stage L and stage U; then `EXPLAIN` of the batch INSERT | ≈ 45 min |
| S1-10 | flush check, with the maintainer for `sudo` | ≈ 30 min |
| S1-6, S1-8 | from the windows' outputs; no host time | — |
| | preflight, quiet-host check, records | ≈ 15 min |

**Total: about 5.5 h of host time in two sessions**, about 6 h with margin. PLAN 14 budgeted
2 h for the smoke windows and 6 h for the preparation before the formal windows: S0 used about
5 h of that preparation, so S1 sits within the remaining budget plus the smoke budget, about 3 h.
Neither session counts toward the 26 h cap of the formal windows.

## R4 additions (real-world graphs, approved 2026-12-19)

R4-S1 (import) and R4-S2 (traces) ran without any product on 2026-12-19 and pass
([`R4-IMPORT.md`](R4-IMPORT.md)). R4-S3 (rates on the three graphs) and R4-S4 (one SMOKE round on
`snap-webgoogle`) start products. They wait until the maintainer has answered the macOS privacy
prompt once, and then run unattended, about 2.6 h with the pristine copies, in the session that
holds S1-4 and the session B windows or in one of their own (`R4-IMPORT.md`, last section).

## Disk

| Item | Peak |
| --- | --- |
| PostgreSQL WAL during a window (`max_wal_size` 4 GB) | 5 GB, transient |
| Neo4j transaction logs | 2 GB, transient |
| working copies of a 1M dataset | 1.5 GB, transient |
| Knotrel logs of the two `info` windows of S1-4 (1.2 GB per observation in S0) | 2.5 GB, compressed after the session |
| raw records and other output (records compressed after their checks) | about 2 GB |
| **S1 peak** | **about 13 GB** |

Free space is 41 GB on 2026-12-19. After the S0 archive, deleting the local copy of the S0
calibration output frees about 22 GB. S1 then starts with about 60 GB free, well above the 35 GB
start threshold, and ends with about 55 GB. The stop floor stays at 20 GB.

## What goes to the maintainer before the freeze (A10)

- the results of S1-1 to S1-10, with the pass rules above and every failure shown as it is;
- the final configurations: the hashes of `config/` and the window specs;
- the time budget of the formal windows, recomputed from the smoke windows (PLAN 14);
- the disk needed, from S1-6's compression ratio (PLAN 16);
- the open points:
  - S1-8: per-class tails at 100k;
  - S1-2: a possible QoS change, if the diagnostic shows one is needed;
  - S1-3: if the memory method fails, PostgreSQL budget compliance stays unresolved.

Formal measurement stays subject to the maintainer's approval.
