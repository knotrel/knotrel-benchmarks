# v1.3.0 release qualification: plan

**Status: approved by the maintainer on 2026-11-30, with decisions D1–D5 as
proposed** (knotrel/knotrel#187, knotrel/knotrel-benchmarks#90), **revised by
amendment 1, approved on 2026-11-30** (section 13), **and by amendment 2,
approved on 2026-12-01** (section 14: attempt 2 after a host-nonconforming
attempt 1), **and by amendment 3, approved on 2026-12-01** (section 15: attempt
3 on a freshly restarted host after a host-nonconforming attempt 2). Nothing is collected before
the freeze. The approved original is
[37672463](https://github.com/knotrel/knotrel-benchmarks/blob/37672463/results/v1.3.0-qualification/PLAN.md). This plan follows the per-release policy
of knotrel/knotrel#186 and reuses the v1.2.0 tooling wherever the cells are the
same.

The plan is deliberately small: one session with a hard cap of **3.5 host
hours** (section 7) and a single attempt. A defect found by the campaign goes
back to development, and only its affected cells are re-collected (section 8).

## 1. Purpose

Qualify v1.3.0 against v1.2.0 in the areas the release changes. Measure for the
first time the three new surfaces that have no baseline: snapshots, the
authentication extension and the graph registry. Failures and inconclusive
results are reported as such and never relabelled.

## 2. Candidate, baseline and host

| | |
| --- | --- |
| Candidate | knotrel `main` at the freeze, after the last code change of the release (#233 and the console work, #226 and #238, touch no `crates/*/src` path measured here). Recorded in the freeze record. Development state at the time of writing: `3d27e5a`. |
| Baseline | knotrel `v1.2.0`, commit `446253ad45d62f07cda1812746dac40e2d6661eb`, built from source |
| Builds | toolchain 1.100.0, `--release --locked --offline`, one target directory per binary set |
| Host | the v1.2.0 qualification host: Apple M3, 8 cores, 16 GB, AC power, `caffeinate -ims`; server, PostgreSQL (block Q only) and load generator on the same machine; no other campaign on the host |

**Transfer to the release build**, as in v1.2.0: the release-preparation
commits may change only version strings and knotrel's own `Cargo.lock` lines
under `crates/*/src`. Otherwise the affected cells are re-qualified.

## 3. Scope from the diff `v1.2.0..3d27e5a`

`git diff --stat v1.2.0 3d27e5a` over `crates/*/src`, `integrations/*/src`,
`Cargo.lock` and the toolchain: 33 source files, +12 252 / −1 269 lines. The
freeze recomputes it on the final candidate.

| Area | Change | Cells |
| --- | --- | --- |
| `knotrel-core` | Additive only (ADR 0018): new `for_each_node` / `for_each_edge` on `ConnectivityGraph` and `LifecycleGraph`; three private fields and one struct made `pub(crate)` in `dynamic.rs` and `hdt.rs`. No existing function body changes. | None of its own (D1). V1's fixed core cells are reported. |
| `knotrel-server` request path | `service.rs` rewritten around the runtime (registry, per-graph admission, `GraphSync`); `api.rs`, `serve.rs`, `metrics.rs` changed | **V1** HTTP cells, **V2** |
| Source-managed mode and feeder path | synchronization state, sessions, lease and dedup window moved to `knotrel-runtime` (`sync.rs`) | **Q** |
| Startup and lifecycle | default graph created through the registry; optional restore at startup | **V1** lifecycle small (`time_to_ready_ms`) |
| New: snapshots (`knotrel-storage`, `server/snapshot.rs`) | no baseline | **N1** |
| New: authentication extension (`server/auth.rs`) | off by default; no baseline | **N2** |
| New: graph resources and registry (`server/graphs.rs`, `runtime/registry.rs`) | no baseline | **N3** |
| `Cargo.lock` | adds the two new crates; their only new dependencies are `getrandom`, `parking_lot` and `tokio` (`sync`), all already in the lockfile | No separate cells |
| Toolchain, `integrations/*/src` | unchanged | No |

## 4. Matrix

### 4.1 Regression checks against v1.2.0

- **V1 (delegated)**: the frozen v1.0.0 experiment A protocol, unchanged from
  v1.2.0 (`run_p0_aa.py`, `analyze_v100q_a.py`). There are 9 cells: 4 core
  cells, HTTP standalone batch b1, b8, b64 and b256, and HTTP lifecycle small.
  Two plans of 12 pairs, seeds 187110–187112 and 187120–187122. The 4 core
  cells are part of the protocol's fixed set and are reported; under D1 they
  decide nothing about the core.
- **V2 (paired)**: the 6 v1.0.0 M_reg cells, as in v1.2.0 (contention
  probe, `compact-bfs`, lifecycle off in 4 cells and on in 2, standalone and
  source-managed variants). Metrics: `requests_per_s` (10 %) and
  `latency_ns.p99` (25 %).

### 4.2 Absolute criterion on the candidate

- **Q**: the v1.0.0 block Q runner (`run_v100q_q.py`), as in v1.2.0: the
  seven cells of the approved feeder-under-load protocol and the Q5 reference
  arm on v1.2.0. The feeder path changed, so the carried **Q3 with
  `KNOTREL_MAX_CONCURRENT_QUERIES=4`** (#87, FAIL at 48.9 % in v1.2.0) is
  re-measured in its single cell. The default mode is measured as in v1.2.0.

### 4.3 New surfaces (no baseline)

- **N1, snapshots** (ADR 0016), `external/snapshot` mode, one graph of 100 000
  nodes and the v1.2.0 sparse topology, on each of `compact-bfs`, `ett`, `hdt`
  and `cluster-forest`:
  - `POST /v1/snapshots`: wall time and the file size on disk;
  - process peak RSS during the snapshot, against the steady RSS before it;
  - restart with restore until `catching_up`, then to ready after the feeder's
    barrier. This is paired with a restart on a clean server (empty snapshot
    directory) that rebuilds the same graph by a full `create_only` import from
    the same source and position, then the same barrier (ADR 0016 consequence
    1). *Amendment 1:* `create_only`, because knotrel refuses `replace` on a
    graph without a generation (412) and the full import after a restart
    without a snapshot is the bootstrap of the integration contract (8.1).
  - **equivalence before timing** (amendment 1): a pair's times are compared
    only after both arms reached the same state and position as the source
    (section 5, correctness gate).

  6 paired observations per engine, each pair in fresh processes, order
  balanced by the frozen schedule. Reported: medians with the `[r(1), r(6)]`
  range, and the restore/rebuild ratio with its interval. Classification: D3.
- **N2, authentication overhead**: V2's `read95` standalone cell
  (`Mreg-standalone-off-read95-b8-c16-100k-none`) on the candidate, with the
  gateway-identity authenticator off and on. The probe sends the identity
  headers in both arms, and each arm checks the authentication mode the server
  reports. Thresholds as V2 (10 % throughput, 25 % p99).
- **N3, registry with many graphs** (revised by amendment 1): the same cell
  and the identical `read95-b8-c16-100k` load on the default graph, on the same
  candidate, with **0 and with 64 additional graphs registered but empty**,
  created through `POST /v1/graphs` before the measured window. Before the
  window the probe verifies the registry: `GET /v1/graphs` lists exactly the 64
  created IDs (0 in the other arm) and each `GET /v1/graphs/{id}` reads back
  with status `active`; a failed check stops the campaign like any correctness
  gate. Reported for both configurations: absolute throughput, p99 and server
  RSS (after the window), and the differences (median of the paired ratios
  with its interval, and the difference of the medians). Throughput and p99 are
  classified with V2's thresholds; RSS is descriptive (no threshold). The
  smoke test's figure of about 0.8 MB of RSS per empty graph is an observation
  only (section 13).

  *Removed by amendment 1:* the descriptive cell that sent the load to one
  graph through its own `/v1/graphs/{id}` routes. knotrel 1.3 has no per-graph
  data route (knotrel `docs/http-api.md`, "Graph resources": a graph's content
  per graph "is not part of this release yet"), so graphs can be neither
  populated nor addressed by data traffic. Qualification with populated graphs
  and per-graph data routes is deferred to the release that exposes those
  operations.
- **N2 and N3, sample and interval** (fixed by amendment 1 before
  collection): 12 pairs per cell, plus 2 warmup pairs; the interval for the
  median of the paired differences is `[r(3), r(10)]` of the 12 ordered log
  ratios, coverage 1 − 2·P(Bin(12, ½) ≤ 2) = 96.14 %, the order-statistic
  interval closest to V2's 97.73 % from above 95 %.

## 5. Method

As v1.2.0 (sections 5 and 6 of its plan, executed by `run_cf5.py` for the
paired blocks), with no change to the rules:

- every observation runs in fresh processes; there are warmup pairs; the
  order is balanced by a seeded schedule derived from the matrix hash and the
  candidate SHA; there is no interim analysis and no extension;
- the measurement limit (CF5 §6.1) applies to V2, N2 and N3, using the v1.2.0
  timer calibration on the same host and toolchain;
- **correctness gate**: every server observation requires `errors == 0`, and
  every N3 arm the registry check of section 4.3. In N1 the snapshot process,
  the restore arm (restore plus catch-up) and the rebuild arm must each reach
  the source's state after ready: node and edge counts, `source_id`,
  `source_epoch`, `source_position` and `sync_status` `ready` from
  `/v1/stats`, and `connected` answers equal to an independent union-find on
  2 000 seeded node pairs plus one separation pair per adjacent couple of
  components. A pair's times are recorded as comparable only when both arms
  match the source's state, position and answers (amendment 1). A failed gate
  stops the campaign (section 8);
- **recorded**: matrix hash, tool map, executable hashes, checkout and
  lockfile hashes, host description, and the cumulative swap counters before
  and after the session (CF5 D1).

## 6. Classification and consequences

- **V1, V2, N2, N3**: the v1.2.0 table (PASS, REGRESSION, INCONCLUSIVE,
  TIMER_LIMITED). A REGRESSION blocks the release until it is fixed and
  re-qualified, or until the maintainer accepts it by name in the release
  notes. An INCONCLUSIVE result needs a maintainer disposition.
- **Q**: the v1.2.0 Q3 criterion, unchanged.
- **N1**: D3.

## 7. Budget and cap

The estimates come from v1.2.0 for the reused blocks, and from the pilot of the
new ones (amendment 1, [pilot/PILOT.md](pilot/PILOT.md)) on the development
state `3d27e5a`. The duration trial of section 9 confirms them after the freeze:

| Block | Estimate |
| --- | --- |
| V1 | 27 min (v1.2.0 measured) |
| V2 | about 45 min (6 cells, 24 pairs) |
| Q | 45 min (v1.2.0 cap) |
| D2, hub 10k `events` | about 2 min |
| N1 | about 5 min (pilot: 8 s for 2 pairs on 4 engines, so about 25 s for 6; the rest is margin) |
| N2 + N3 | about 10 min (pilot: about 4.3 s per observation, 28 per cell with warmup, so about 4 min; the rest is margin) |
| Smoke and setup | 10 min |
| **Total** | **about 2.4 h** |

**Cap: 3.5 host hours in a single session.** Cells still incomplete at the cap
are `INCOMPLETE`, and the campaign does not grow to finish them.

## 8. Attempts

There is one attempt. If a correctness gate fails or a REGRESSION has a code
cause, the defect is fixed in knotrel. Only the cells whose code path the fix
changes are then re-collected, on the new candidate, as an amendment to this
plan. Nothing is re-collected to improve an INCONCLUSIVE result.

## 9. Tooling (built after approval, before the freeze)

- `run_cf5.py`: the v1.3.0 matrix (V2, N2, N3), with no rule changes.
- `tools/contention-probe` revision 6: options to set server settings and to
  send the gateway identity headers (N2), and to create the empty graphs
  through `/v1/graphs` and verify the registry before the window (N3). No
  option targets a graph by ID (amendment 1).
- A new N1 runner (`scripts/run_v130q_snapshot.py`) for the snapshot, restore
  and rebuild pairs, with the correctness gate and the equivalence check.
- A duration trial of 2 pairs for N1, N2 and N3 only. It decides nothing and
  confirms the cap.

## 10. Carried items (knotrel#187 ledger)

| Item | Path changed in v1.3.0? | Treatment |
| --- | --- | --- |
| Q3 with `KNOTREL_MAX_CONCURRENT_QUERIES=4` (#87) | yes (feeder and query admission) | re-measured in Q |
| Hub 10k `events` lifecycle (B4) | yes (lifecycle request path) | D2 |
| K3 L1–L3 p50 and L3 p99 | no (`compact-bfs` query code unchanged) | disposition stands |
| 11 TIMER_LIMITED metrics (K1, K3 S2, K4) | no (engines and ID maps unchanged) | disposition stands |
| V1 lifecycle readiness, `compact-bfs` small | yes (startup) | re-measured in V1 |
| B4 descriptive arms | as in v1.2.0 | descriptive only |
| `cluster-forest` C3 / C4 limitations | no | disposition stands |
| `ett` TIMER_LIMITED | no | disposition stands |

## 11. Maintainer decisions (approved 2026-11-30 as proposed)

- **D1, core:** no core cells beyond V1's fixed set, because no existing core
  function changed (only additions and `pub(crate)` visibility). *Proposed:
  yes.*
- **D2, hub 10k `events` (B4):** re-measure it (about 2 min, absolute B4
  rule), or keep the v1.2.0 disposition M1(b) with the diff cited. *Proposed:
  re-measure, because the rule requires it when the path changes.*
- **D3, N1 classification:** descriptive only (recovery time, size, memory,
  ratio with interval), or a gate that "restore plus catch-up is faster than
  the full rebuild" on each engine. *Proposed: descriptive*, as ADR 0016
  states that the gain is measured, not promised.
- **D4, thresholds for N2 and N3:** V2's thresholds (10 % throughput, 25 %
  p99). *Proposed: yes.*
- **D5, cap:** 3.5 host hours, one session, one attempt. *Proposed: yes.*

## 12. Outputs

`results/v1.3.0-qualification/` in this repository holds the freeze record,
the matrix, the analyses and `REPORT.md`, with every non-PASS result listed
separately. Raw evidence goes to the private archive under the evidence
retention rules. The campaign page is
[v1.3.0 qualification](../../docs/campaigns/v1.3.0-qualification.html).

## 13. Amendment 1 (approved by the maintainer on 2026-11-30)

Made after the tooling was built and before the freeze, on the maintainer's
instructions in knotrel/knotrel#187. Nothing had been collected.

| Change | Reason |
| --- | --- |
| N3 compares 0 and 64 graphs **registered but empty** on the same candidate, with the identical `read95-b8-c16-100k` load on the default graph; the 64 records are verified in the registry before the window; throughput, p99 and RSS are reported in absolute terms for both configurations, with their differences | knotrel 1.3 has no route to load data into a graph resource, so graphs of 10 000 nodes cannot be built |
| The descriptive cell with traffic addressed to one graph through `/v1/graphs/{id}` routes is removed from the v1.3.0 matrix | no per-graph data route in 1.3; populated graphs and per-graph routes are qualified in the release that exposes those operations |
| N1's rebuild arm is a full `create_only` import on a clean server; both arms must reach the source's state and position before their times are compared | knotrel answers 412 to `replace` on a graph without a generation; a time comparison is only meaningful between equivalent end states |
| N2 and N3: 12 pairs and the interval `[r(3), r(10)]` (96.14 %) for the median of the paired differences, fixed before collection | it was stated in the tooling only, pending confirmation |
| Budget revised from the pilot: N1 about 5 min, N2 + N3 about 10 min, total about 2.4 h; the cap stays 3.5 h | the pilot ran the new blocks much faster than the estimate |
| The pilot's results are kept in [pilot/PILOT.md](pilot/PILOT.md), separate from the campaign's analyses | they are preparatory: measured on a development state, with too few pairs, and they decide nothing |

The matrix (`scripts/v130q_matrix.py`) and the tools are frozen with the
freeze record, before formal collection, at the commit that merges this
amendment.

## 14. Amendment 2 (approved by the maintainer on 2026-12-01)

Made after attempt 1 stopped, on the maintainer's instructions in
knotrel/knotrel#187. The results of attempt 1 were not analyzed before this
decision.

**Attempt 1** (campaign `v1.3.0-qualification-attempt1-051afb7-0a89fdf`, frozen
candidate, matrix and tools):

- the first start was refused by `run_cf5.py` before any observation, because
  the session script passed `--cap-hours`, which is a preparatory-only option;
- the session then ran `run_cf5.py` first: V2, N2 and N3 completed all their
  pairs with no correctness failure, in 28 minutes;
- V1 came next and `run_p0_aa.py` refused to start before any observation: its
  host check read `pmset -g sysload` thermal level `Bad` right after that
  block. The level read `OK` again a few minutes later. Q, Q-K4, D2 and N1 did
  not run;
- the swap counters rose by 312 swap-ins (0 swap-outs) over the session, so
  the session is NONCONFORMING under the v1.2.0 rule (section 5): no class is
  published from it.

Attempt 1 is reported as nonconforming for host reasons, and none of its data
enters the verdict. It was neither a correctness failure nor a code defect, so
section 8 does not apply to it.

| Change | Reason |
| --- | --- |
| **Attempt 2**: a new campaign, `v1.3.0-qualification-attempt2-051afb7-0a89fdf`, with the same frozen candidate, matrix, tools, seeds and cap (3.5 h, one session) | attempt 1 is nonconforming |
| **Order**: V1 first, then `run_cf5.py` (smoke, V2, N2, N3), Q, Q-K4, D2, N1 | v1.2.0's order (smoke, V1, V2, then Q, Q-K4, B4) ran V1 on a rested host. In attempt 1, V1 after 28 minutes of continuous load met a `Bad` thermal level |
| **Thermal wait**: before each step, a wait of at most 15 minutes, polling every 15 s, until `pmset -g sysload` reads thermal level `Great` or `OK` (the levels `run_p0_aa.py` accepts). The wait counts against the cap, and each wait is recorded | a host-state precondition, not a measurement rule. If the level does not recover, the step runs and its own host checks decide |
| **Host**: Docker Desktop is stopped before the session when it runs no container, so that it exists only while Q runs (`run_q.sh` starts and stops it); no other campaign or build runs on the host | to reduce memory pressure and the risk of swap activity |

**Orchestration scripts.** The plan leaves V1, Q, D2 and N1 to their own
collectors (section 4), but no script tied them into one session.
[`prepare_v130q.sh`](prepare_v130q.sh) and
[`run_session_v130q.sh`](run_session_v130q.sh) were written after the freeze for
that purpose. They call only the frozen collectors, runners and analyzers, with
the arguments declared before collection:

- V1 seeds 187110–187112 and 187120–187122;
- B4 order seed 187400 and the v1.2.0 window multipliers;
- Q cap 2700 s, with the `variant-k4` wrapper for Q-K4;
- `run_cf5.py`'s derived order seed.

The lifecycle probes link `knotrel-server`, whose candidate depends on
`knotrel-runtime` and `knotrel-storage`, while the probes' lockfile predates
them. The preparation updates that lockfile offline for the candidate, and
refuses the update unless only `knotrel-*` entries change (it also drops
`nohash-hasher`, which the candidate no longer references). The campaign
records the derivation.

**Binary identity.** The campaign builds the candidate server from its own
checkout. Its bytes differ from the freeze record's `ea08bfe5…`, which was built
in another directory, because the build embeds source paths. The campaign
records its own hashes (`binaries-sha256.txt`).

## 15. Amendment 3 (approved by the maintainer on 2026-12-01)

Made after attempt 2 ended, on the maintainer's instructions in
knotrel/knotrel#187. The results of attempt 2 were not analyzed before this
decision.

**Attempt 2** (campaign `v1.3.0-qualification-attempt2-051afb7-0a89fdf`, same
frozen inputs, amendment 2's order and thermal wait):

- every step ran within the cap (1 h 53 min of 3.5 h): V1, `run_cf5.py`
  (smoke, V2, N2, N3), Q, Q-K4, D2 and N1. Every thermal wait ended at level
  `Great` or `OK`, the longest after 15 s;
- the swap counters rose by 79 swap-ins (0 swap-outs) over the session, so the
  session is NONCONFORMING under the v1.2.0 rule (section 5): no class is
  published from it. Swap usage fell over the session (203.56 MB to 195.56 MB):
  the swap-ins read back pages swapped out before the session, on a host that
  had been up for 5 days;
- Q and Q-K4 completed every planned observation, then exited 6 (tool error
  after the measurement, never a verdict): `evaluate_v100q_q.py` refused the
  directory layout, because the session script passed `session1/Q` as
  `run_q.sh`'s run directory instead of a `Q-attempt<k>` name.

Attempt 2 is reported as nonconforming for host reasons, and none of its data
enters the verdict. It was neither a correctness failure nor a code defect, so
section 8 does not apply to it.

| Change | Reason |
| --- | --- |
| **Attempt 3**: a new campaign, `v1.3.0-qualification-attempt3-051afb7-0a89fdf`, with the same frozen candidate, matrix, tools, seeds and cap (3.5 h, one session), and amendment 2's order and thermal wait | attempt 2 is nonconforming |
| **Host restart**: the campaign is prepared first; the maintainer then restarts the host, and the session starts after the restart with Docker Desktop stopped and no other campaign or build running. The session script refuses to start unless `sysctl vm.swapusage` reports 0 used (recorded in `host-before.txt`) | after a restart the swap is empty, so a swap-in can follow only a swap-out during the session: the rule then detects only memory pressure the session itself causes. The rule is unchanged |
| **Q directories**: the session script passes `session1/Q-attempt1` and `session1/Q-K4-attempt1` (a rerun after exit 4: `-attempt2`) as `run_q.sh`'s run directory | the layout `evaluate_v100q_q.py` accepts, as in v1.2.0 (`delegated/<cell>-attempt<k>`) |

