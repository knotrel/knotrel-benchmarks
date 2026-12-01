# v1.3.0 release qualification: report (knotrel#187)

**Outcome: no deciding item is REGRESSION against v1.2.0. Four deciding items are not
PASS and each needs a maintainer disposition:**

- Q3 in the default mode is FAIL: at C=16 the feeder keeps 47.9 % of its no-load rate, below
  the 50 % rule. With `KNOTREL_MAX_CONCURRENT_QUERIES=4` (Q-K4), Q3 is PASS at 53.9 % / 51.8 %;
- V1 `b1` is UNRESOLVED: its request p99 is INCONCLUSIVE;
- V1 `b64` is UNRESOLVED: its RSS is INCONCLUSIVE;
- V1 lifecycle small is INCONCLUSIVE_DISCLOSED, as in every v1.2.0 run.

**What passed and what is descriptive:**

- PASS: V2 (12 metrics), N2 (2), N3 (2), all 23 deciding B4 cells, V1 `b8` and `b256`, D2 (hub 10k `events`),
  Q1, Q2, Q4 and Q5 in both modes.
- N1 (snapshots) is descriptive (D3). Every pair passed the equivalence gate.
  - At 100 000 nodes, restoring a snapshot reached ready more slowly than a full rebuild on
    `compact-bfs` (×1.50), `ett` (×1.07) and `cluster-forest` (×1.20).
  - On `hdt` the interval includes 1.

No tag and no publication follow from this report.

Attempts 1 and 2 were NONCONFORMING for host reasons (section "Attempts"). Only attempt 3 is
analyzed.

## Run (attempt 3)

| | |
|---|---|
| Candidate | knotrel 051afb7 (`051afb7443eebac882af0a5b0709c525355ae9c1`), main after #242 |
| Reference | v1.2.0 (`446253ad45d62f07cda1812746dac40e2d6661eb`), built from source |
| Freeze | knotrel-benchmarks 0a89fdf3 (`FREEZE.json`), tooling 2972811 (#92), matrix SHA-256 `d160fc54…4a60` |
| Plan | [`PLAN.md`](PLAN.md) with amendments 1–3 (sections 13–15) |
| Campaign | `v1.3.0-qualification-attempt3-051afb7-0a89fdf`, prepared with `prepare_v130q.sh` at ce16a7bc (#95) |
| Session | single session, 2026-12-01 14:22–16:15 UTC (1 h 53 min of the 3.5 h cap). All six steps exited 0: V1, `run_cf5.py` (smoke, V2, N2, N3), Q, Q-K4, D2, N1 (`attempt3/analysis/steps.jsonl`) |
| Host conformance | host restarted before the session; swap 0 MB at start; Swapins and Swapouts delta 0 (`attempt3/analysis/swap-activity.json`); AC power; no thermal or performance warning recorded |
| Thermal waits | level `Great` or `OK` before every step; waits of 0–30 s (`attempt3/analysis/thermal-waits.jsonl`) |
| Binaries | the campaign's own hashes (`attempt3/binaries-sha256.txt`); candidate server `da4007e4…`, built in the campaign checkout (amendment 2, "Binary identity") |

**Host load at start.** After the restart, the session waited for the 1-minute load to fall
below 3, for up to 20 minutes. The load did not fall that far: it was 11.5 when the session
started, 24 minutes after boot (15-minute average 13.3). That is the operating system's
work after a restart, not another campaign. The plan sets no load condition, and V1's own
host checks accepted the host. The paired, interleaved designs expose both arms to the same
background. This report does not adjust any result for it.

## Deciding items, by outcome (plan §6, nothing pooled)

| Outcome | Count | Items |
|---|---|---|
| PASS | 41 | V2 ×12; N2 ×2; N3 ×2 (throughput, p99); B4 ×23 deciding; V1 `b8`, `b256` (and Q1, Q2, Q4, Q5 in both modes, below) |
| REGRESSION | 0 | — |
| FAIL | 1 | Q3, default mode |
| UNRESOLVED (V1) | 2 | `http_standalone_batch_b1_compact_bfs`, `http_standalone_batch_b64_compact_bfs` |
| INCONCLUSIVE_DISCLOSED (V1) | 1 | `http_lifecycle_compact_bfs_small` |

Plan §8: nothing is re-collected to improve a result without a verdict. The plan
pre-authorizes no follow-up at more pairs, unlike v1.2.0's FU-V1.

### Q3: feeder catch-up under query load (FAIL in the default mode)

| Mode | C=0 (rows/s) | C=16 | Share | C=64 | Share | Q3 |
|---|---|---|---|---|---|---|
| default | 176 704 | 84 637 | **47.9 %** (≥ 50 %) | 77 654 | 43.9 % (≥ 25 %) | **FAIL** |
| `KNOTREL_MAX_CONCURRENT_QUERIES=4` | 175 454 | 94 519 | 53.9 % | 90 919 | 51.8 % | **PASS** |

Thresholds unchanged. Q1, Q2, Q4 and Q5 are PASS in both modes. Q5 is measured against the
v1.2.0 server in the same session. In both modes the candidate's query throughput is at
least 100 % of v1.2.0's, and its p99 is at most 105 % (`q-evaluation.json`,
`q-k4-evaluation.json`).

**History.** These values come from different candidates and sessions, so they are context,
not a trend:

| Run | Default, C=16 | K=4, C=16 |
|---|---|---|
| v1.2.0 attempt 1 | 48.5 % | — |
| v1.2.0 attempt 4 (the released candidate) | 60.2 % | 48.9 % (FAIL) |
| v1.3.0 (this run) | 47.9 % (FAIL) | 53.9 % (PASS) |

At C=16 both modes sit within a few points of the 50 % line. In v1.3.0 the feeder path
moved to `knotrel-runtime` (plan §3). This report does not establish whether the drop in the
default mode comes from the code or from run-to-run spread.

### V1 (frozen v1.0.0 A rules, n = 24, `[r(7), r(18)]`)

Intervals are candidate against v1.2.0, as a % change (positive means slower or larger).

| Cell | Class | Primary | Supporting |
|---|---|---|---|
| `http_standalone_batch_b1_compact_bfs` | **UNRESOLVED** | window PASS [−4.8, +5.0] % | request p99 **INCONCLUSIVE** [−37.3, +64.6] % (25 %); RSS PASS [+2.8, +4.9] % |
| `http_standalone_batch_b64_compact_bfs` | **UNRESOLVED** | window PASS [−3.2, +3.3] % | request p99 PASS [−3.4, +4.2] %; RSS **INCONCLUSIVE** [−3.0, +25.5] % (20 %) |
| `http_lifecycle_compact_bfs_small` | **INCONCLUSIVE_DISCLOSED** | `time_to_ready_ms` INCONCLUSIVE [−17.6, +32.8] % (10 %); medians B 4.78 ms, C 5.13 ms; median paired change +4.0 % | query p99 PASS [+0.3, +18.5] %; RSS PASS [+2.2, +4.4] % |
| `http_standalone_batch_b8_compact_bfs` | PASS | window [−10.6, +6.3] % | p99 [−8.0, +12.7] %; RSS [+1.8, +4.7] % |
| `http_standalone_batch_b256_compact_bfs` | PASS | window [−2.7, +5.2] % | p99 [−0.4, +9.5] %; RSS [−7.6, +5.1] % |

None of these intervals lies wholly above its tolerance. In v1.2.0, `b1` was also
UNRESOLVED at n = 24 on the p99 tail, and PASS at n = 48. The lifecycle cell had the same
interval width of about ±20 % in six earlier runs.

**V1 core cells (descriptive under D1; they decide nothing about the core):**
- `core_sparse_traversal_10k`: `compact-bfs` PASS [−2.6, +5.1] %; `compact-workspace`
  INCONCLUSIVE_DISCLOSED [−6.3, +11.6] %;
- `core_sustained_churn_10k`: `compact-bfs` PASS [−0.5, +0.0] %; `compact-workspace` PASS
  [−1.0, +0.6] %.

The core's existing functions are unchanged in v1.3.0 (plan §3).

## PASS

### V2: the six M_reg cells against v1.2.0 (n = 24)

| Cell | Throughput | p99 |
|---|---|---|
| source-managed, lifecycle off, read100 b8 c16 100k import | [−0.1, +2.7] % | [−0.9, +2.4] % |
| source-managed, lifecycle on, read100 b8 c16 100k events | [−1.7, +0.9] % | [−4.6, +3.0] % |
| standalone, off, mixed50 b64 c16 100k | [+0.0, +0.4] % | [−0.2, +0.5] % |
| standalone, off, read95 b1 c4 10k | [+0.5, +1.4] % | [+0.3, +1.5] % |
| standalone, off, read95 b8 c16 100k | [−0.5, +0.7] % | [−1.8, +1.6] % |
| standalone, on, lifecycle50 b8 c16 100k | [−0.3, +0.7] % | [−0.4, +0.3] % |

The intervals are % change of time per request (throughput) or of p99 (positive means
slower). The tolerances are 10 % and 25 %. All 12 metrics are PASS.

### N2: authentication overhead (n = 12, `[r(3), r(10)]`, coverage 96.14 %)

The gateway-identity authenticator is on in one arm and off in the other, on the
`read95-b8-c16-100k` cell.

| Metric | Off | On | Interval | Class |
|---|---|---|---|---|
| Throughput (req/s) | 32 152 | 31 926 | [+0.6, +1.5] % | PASS |
| p99 (ms) | 1.382 | 1.403 | [−0.6, +4.6] % | PASS |

### N3: registry with 64 empty graphs (n = 12)

| Metric | 0 graphs | 64 graphs | Interval | Class |
|---|---|---|---|---|
| Throughput (req/s) | 32 260 | 32 315 | [−0.8, +0.2] % | PASS |
| p99 (ms) | 1.377 | 1.380 | [−3.0, +1.5] % | PASS |
| Server RSS after the window (KiB) | 35 560 | 88 528 | [+144.0, +156.9] % | descriptive |

The registry check held in every observation: `GET /v1/graphs` listed exactly the created
IDs, and each one read back `active`. The median RSS difference is 52 968 KiB, about
828 KiB per empty graph, consistent with the smoke test's figure of about 0.8 MB
(section 13).

### B4 and D2 (lifecycle, absolute rule against the plain arm on the candidate)

All 23 deciding cells are PASS (`attempt3/analysis/b4-analysis.md`), including:
- `ops-atomic` hub 10k, [−4.4, −2.8] % against 25 %;
- the three `metrics-legacy` cells, at most [−0.0, +5.4] % against 6 %.

**D2, hub 10k `events`** (`B4-http-events-compact-bfs-hub-10000`): **PASS**, +5.7 %
[+4.2, +6.5] % against 25 %. Under decision D2, this cell was re-measured with the absolute
B4 rule because the lifecycle request path changed. In v1.2.0 it measured [+4.1, +6.7] % and
stayed unqualified, because it had no adopted reference (M7). Whether this PASS replaces
that disposition is the maintainer's call (section "Decisions needed").

**B4 descriptive cells, not passing (no release verdict):** they repeat the v1.0.0 and v1.2.0
disclosures:
- `import-high` sparse 10 000: REGRESSION, [+376.9, +413.0] % (v1.2.0: [+385.8, +441.0] %);
- `ops` sparse 100 000: INCONCLUSIVE, [+18.8, +25.8] % (v1.2.0: [+17.0, +26.3] %).

## N1: snapshots (descriptive, D3)

The source graph has 100 000 nodes and 199 994 edges. Each engine ran 6 pairs in fresh
processes. All 72 records passed the correctness gate:
- node and edge counts, source, epoch, position and `sync_status` `ready` match the source;
- 3 977 `connected` answers agree with the independent union-find (0 wrong).

| Engine | Snapshot | File | RSS peak over steady | Restore to ready | Rebuild to ready | Restore / rebuild |
|---|---|---|---|---|---|---|
| `compact-bfs` | 66.9 ms [63.4, 77.6] | 4.30 MB | +14.3 MiB | 45.4 ms [45.1, 45.6] | 30.2 ms [29.9, 31.0] | **1.50** [1.47, 1.52] |
| `ett` | 70.6 ms [68.2, 79.3] | 4.30 MB | +2.5 MiB | 130.5 ms [129.9, 133.7] | 121.2 ms [117.4, 122.9] | **1.07** [1.06, 1.14] |
| `hdt` | 70.5 ms [69.1, 89.8] | 4.30 MB | +3.0 MiB | 151.1 ms [149.6, 157.6] | 146.2 ms [143.2, 163.2] | **1.03** [0.92, 1.10] |
| `cluster-forest` | 70.3 ms [66.2, 78.3] | 4.30 MB | +10.6 MiB | 85.8 ms [85.5, 88.5] | 72.8 ms [70.5, 80.3] | **1.20** [1.07, 1.25] |

Each cell gives the median with the `[r(1), r(6)]` range. The ratio's interval is the range
of the 6 paired ratios (coverage 96.9 %).

**Reading.** At this size, a restart that restores the snapshot and then catches up reaches
ready more slowly than a clean restart that imports the whole graph from the source:
- clearly on `compact-bfs`, `ett` and `cluster-forest`;
- not distinguishably on `hdt`.

ADR 0016 says the gain is measured, not promised. This result says that at 100 000 nodes
with a local source there is no gain in time to ready. It says nothing about larger graphs,
remote sources or sources that cannot replay from position 0. It is descriptive, as D3
decided.

## Attempts

| Attempt | Campaign | Outcome |
|---|---|---|
| 1 | `…-attempt1-051afb7-0a89fdf` | **NONCONFORMING.** V1 was refused before any observation (thermal level `Bad` after the cf5 block); 312 swap-ins (0 swap-outs). Not analyzed. (`attempt1/`; amendment 2) |
| 2 | `…-attempt2-051afb7-0a89fdf` | **NONCONFORMING.** All steps ran; 79 swap-ins (0 swap-outs), read back from swap filled before the session. Q and Q-K4 exited 6 on the run-directory layout. Not analyzed. (`attempt2/`; amendment 3) |
| 3 | `…-attempt3-051afb7-0a89fdf` | **Conforming, complete.** This report. |

All three attempts use the same frozen candidate, matrix, tools, seeds and cap. Attempts 1
and 2 contribute no data to any verdict.

## Decisions needed (maintainer, knotrel#187)

1. **Q3 default mode FAIL** (47.9 % at C=16). A disposition is needed, with the operational
   envelope (evaluator note, plan §6). With K=4, Q3 is PASS in this run.
2. **V1 `b1` and `b64` UNRESOLVED.** Their primary metrics are PASS. The plan has no
   follow-up at more pairs, so any re-collection would be a new amendment.
3. **V1 lifecycle small INCONCLUSIVE_DISCLOSED.** Accept with disclosure, as in v1.2.0, or
   not.
4. **Hub 10k `events`.** Does the D2 PASS supersede the v1.2.0 "not qualified" disposition?
5. **N1 reading** for the release notes: no time-to-ready gain at 100 000 nodes.

## Notes on the analysis

- **Analyzers.** All are the frozen tools of 0a89fdf3, run once after the session:
  - `analyze_cf5.py` (V2, N2, N3);
  - `analyze_v100q_a.py` (V1);
  - `analyze_lifecycle_qualification.py`, with `--expect-only B4`, the equivalent and atomic
    references, `compact-bfs`, multipliers SHA-256 `a81664bd…03ec`, knotrel rev 051afb7 and
    probes rev 0a89fdf3. It accepted the run.

  Q and Q-K4 were evaluated by `run_q.sh` inside the session (`Q-attempt1/Q`,
  `Q-K4-attempt1/Q`). N1 is the runner's `summary.json`.
- **Q cap.** `run_q.sh` uses 2 700 s, as in v1.2.0. The runner prints a note that this
  differs from its own default of 1 800 s. Both Q runs completed every planned observation
  within that cap.
- **Raw evidence** stays on the host under the three campaign directories until archiving
  (AGENTS.md, evidence retention). Pending archival: attempts 1–3, plus the preparatory
  `v130q-n1-smoke-amend1`, `v130q-n1-trial-amend1` and `v130q-duration-trial`.
