# v1.3.0 release qualification: plan

**Status: approved by the maintainer on 2026-11-30, with decisions D1–D5 as
proposed** (knotrel/knotrel#187, knotrel/knotrel-benchmarks#90). Nothing is
collected before the freeze. This plan follows the per-release policy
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
    barrier. This is paired with a restart that rebuilds the same graph by a
    full replace import from the same source (ADR 0016 consequence 1).

  6 paired observations per engine, each pair in fresh processes, order
  balanced by the frozen schedule. Reported: medians with the `[r(1), r(6)]`
  range, and the restore/rebuild ratio with its interval. Classification: D3.
- **N2, authentication overhead**: V2's `read95` standalone cell on the
  candidate, with the gateway-identity authenticator off and on. The probe
  sends the identity headers in both arms. 12 pairs, interval and thresholds
  as V2 (10 % throughput, 25 % p99).
- **N3, registry with many graphs**: V2's `read95` standalone cell on the
  default graph, with 0 and with 64 additional idle tenant graphs of 10 000
  nodes each, created through `/v1/graphs` before the measured window. 12
  pairs, thresholds as V2. One further cell sends the same load to one of the
  64 graphs through its `/v1/graphs/{id}` routes and is reported against the
  default-graph arm (descriptive).

## 5. Method

As v1.2.0 (sections 5 and 6 of its plan, executed by `run_cf5.py` for the
paired blocks), with no change to the rules:

- every observation runs in fresh processes; there are warmup pairs; the
  order is balanced by a seeded schedule derived from the matrix hash and the
  candidate SHA; there is no interim analysis and no extension;
- the measurement limit (CF5 §6.1) applies to V2, N2 and N3, using the v1.2.0
  timer calibration on the same host and toolchain;
- **correctness gate**: every server observation requires `errors == 0`, and
  every N1 restore must equal the snapshot's graph (node and edge counts and a
  sampled connectivity oracle). A failed gate stops the campaign (section 8);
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

The estimates come from v1.2.0 for the reused blocks, and from a duration trial
of 2 pairs for the new ones (section 9) before the freeze:

| Block | Estimate |
| --- | --- |
| V1 | 27 min (v1.2.0 measured) |
| V2 | about 45 min (6 cells, 24 pairs) |
| Q | 45 min (v1.2.0 cap) |
| N1 | about 30 min (4 engines × 6 pairs) |
| N2 + N3 | about 25 min |
| Smoke and setup | 10 min |
| **Total** | **about 3.0 h** |

**Cap: 3.5 host hours in a single session.** Cells still incomplete at the cap
are `INCOMPLETE`, and the campaign does not grow to finish them.

## 8. Attempts

There is one attempt. If a correctness gate fails or a REGRESSION has a code
cause, the defect is fixed in knotrel. Only the cells whose code path the fix
changes are then re-collected, on the new candidate, as an amendment to this
plan. Nothing is re-collected to improve an INCONCLUSIVE result.

## 9. Tooling (built after approval, before the freeze)

- `run_cf5.py`: the v1.3.0 matrix (V2, N2, N3), with no rule changes.
- `tools/contention-probe`: options to send the gateway identity headers
  (N2), to create the idle graphs through `/v1/graphs` before the window, and
  to target a graph by ID (N3).
- A new N1 runner (`scripts/run_v130q_snapshot.py`) for the snapshot, restore
  and rebuild pairs, with the correctness gate.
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
