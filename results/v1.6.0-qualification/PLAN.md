# v1.6.0 release qualification: plan

**Status: frozen before any collection.** The maintainer asked on 2026-12-11 for the scope of
[knotrel#190](https://github.com/knotrel/knotrel/issues/190) to be set from the diff against
v1.5.0, with a paired Q3 check on the final candidate. The release session wrote this plan
under that instruction. The maintainer reviews it with the results on the release pull
request. This document is committed before the freeze and not changed after collection starts.

This is the single performance qualification of v1.6.0 against v1.5.0, under the
per-release policy of [knotrel#186](https://github.com/knotrel/knotrel/issues/186). It reuses
the v1.5.0 cells, rules and tools without change wherever a cell is the same
([v1.5.0 plan](../v1.5.0-qualification/PLAN.md)).

**In short:**

- v1.6.0 contains the fixes merged after v1.5.0: cluster mode (#369, #371, #372, #374), the
  Rust client (#370), and three dependency updates in `Cargo.lock`. No storage, core or feeder
  code changed.
- The only change on the default single-node path is the dependency updates `http` 1.6.0 and
  `bytes` 1.12.2, which every HTTP request uses. **V2** re-checks the request and feeder paths
  against v1.5.0.
- **Q3P**, the paired Q3 window of v1.5.0, is repeated with v1.5.0 as the reference. It is the
  regression check of the feeder under query load, and the conforming measurement that can
  close the v1.5.0 Q3 exception.
- **C1b** measures the 421 answer of cluster mode (#372) on v1.5.0 and on the candidate.
- Expected collection: **about 70 minutes** in three windows (section 6).

## 1. Purpose

1. Check, against v1.5.0, the default single-node paths that changed in 1.6: the HTTP request
   path and the feeder path, through `http` and `bytes`.
2. Measure the feeder under query load on the candidate against Q3's absolute rule, in a
   conforming window paired with v1.5.0.
3. Measure the etcd cost of a 421 answer before and after the owner-hint cache (#372).
4. Give a written disposition for each carried v1.5.0 non-PASS result whose code path did not
   change (section 7).

Failures and inconclusive results are reported as such and never relabelled.

## 2. Candidate, baseline and host

| | |
| --- | --- |
| Candidate | knotrel `833d07a597fddd173643fa2dd169458fc4909fab`: `main` at `98de243` (#373, the last code change of the release) plus the release commit that sets every component to 1.6.0 (branch `docs/v1.6.0-release`, knotrel#375). Recorded in `FREEZE.json`. |
| Baseline | knotrel `v1.5.0`, commit `0eba04dc446c557c33fe46b329eb36a4614882a8`, built from source |
| Builds | toolchain 1.100.0, `--release --locked --offline`, one target directory per binary (`prepare_v160q.sh`) |
| Host | the v1.2.0–v1.5.0 qualification host: Apple M3, 8 cores, 16 GB, internal SSD (APFS), AC power, `caffeinate -ims`. Server, PostgreSQL (window 2), etcd (window 3) and load generators run on the same machine. No other campaign or build runs during a window. |

**Transfer to the release commit.** Later commits on the release branch may change only
documentation outside `crates/*/src`, `integrations/*/src`, `Cargo.lock`, the `Cargo.toml`
files and the toolchain. The report shows `git diff` between the measured candidate and the
release commit over those paths. If it is not empty, the affected cells are measured again.

## 3. Scope from the diff `v1.5.0..833d07a`

`git diff --shortstat v1.5.0 833d07a` over `crates/*/src/**`, `integrations/*/src/**`,
`Cargo.lock` and `rust-toolchain.toml` gives 23 files, +1 607 / −96, from 15 commits. The count
includes unit-test modules under `src`.

| Area | Diff | Default single-node path | Cells |
| --- | --- | --- | --- |
| `knotrel-core` | **empty** | — | none (E1) |
| `knotrel-storage`, `knotrel-cluster` | **empty** | — | none (E2) |
| `rust-toolchain.toml`, `.cargo/` | **empty** | — | none (E1) |
| `Cargo.lock` | `http` 1.5.0 → 1.6.0 (header map size, URI parsing, header value validation), `bytes` 1.12.1 → 1.12.2 (`BytesMut` write paths inlined, `Chain` fix); both used by hyper, axum and the server on every request. `rustc-hash` 2.1.3 → 2.1.4: only the 32-bit `finish` changes, so the code on the 64-bit release targets is the same (E1). Versions of the workspace crates. | every HTTP request | **V2, Q3P** |
| `knotrel-runtime` (1 file, +26 / −1) | `CatalogTxn::publish_ownerships` (#374), called only by cluster mode | not run | none |
| `knotrel-server` (17 files, +1 498 / −77; most of it tests and `cluster/`) | #372: the owner-hint cache (`cluster/owners.rs`) and its catalog watch, used only by `ClusterNode::locate`, which answers requests for graphs the node does not own. #374: `Lifecycle::drained` calls `ClusterNode::leave` after a graceful drain, a no-op without a cluster; bulk epoch recording at adoption. #369, #371: move requests and drain rounds. | `serve.rs`: one call to `Lifecycle::drained` at the end of a graceful shutdown, after the last request | **C1b** (cluster) |
| `knotrel-client` (4 files, +71 / −6) | #370: retry of `503 shutting_down` on another endpoint | not part of the server | none (E4) |
| `integrations/*` | only the feeder's version in `Cargo.toml` and its `Cargo.lock` | the Q3 feeder binary | rebuilt at the candidate, as in v1.5.0 (section 4.2) |
| Server configuration defaults | no default changed and no variable added | — | none |

**Out of scope, with the diff as evidence.** The freeze record repeats each check on the
candidate.

| | Exclusion | Path | Check |
| --- | --- | --- | --- |
| E1 | All core cells (K1, K2, KL, the V1 core cells) | `crates/knotrel-core/**`, `rust-toolchain.toml`, `.cargo/`, the core's dependencies | empty diff; `rustc-hash` 2.1.4 changes only `#[cfg(target_pointer_width = "32")]` code |
| E2 | Durable writes, recovery, backup, storage formats (D-reg, D3, D-reclaim, B, P1, C3) | `crates/knotrel-storage/**`, the durable commit path of `knotrel-runtime` | empty diff. The HTTP layer in front of durable writes is covered by V2's write cells. |
| E3 | G (per-graph routes), M1F (memory budget), V1 (A protocol) | route lookup, `owned_graph`, budget accounting, the A cells' request path | no hunk outside `cluster/`, `migration/`, `lifecycle.rs` and one line of `serve.rs` and `lib.rs`. The shared HTTP dependencies are measured by V2, including a batch-of-1 cell. |
| E4 | `knotrel-client` as a measured component | `crates/knotrel-client/**` | not linked into the server (`cargo tree -i knotrel-client -p knotrel-server` is empty) |
| E5 | C1a (owner path, cluster on against off), C2 (moves), C4 (3-node drain) | owner path of cluster mode; migration | the cache is not consulted on the owner path. #371 and #374 change drain and restart behaviour, covered by knotrel's tests and by the local restart observations of knotrel#374 (reported as such in the release notes), not by a measurement here. |

**HTTP and core stay separate.** The core is unchanged, but HTTP performance is measured again
because two HTTP dependencies changed. A statement about one is never derived from the other.

## 4. Cells

Thresholds are those of v1.5.0: **time and throughput 10 %, tail (p99) 25 %**.

### 4.1 V2: default request and feeder paths against v1.5.0 (deciding)

The six v1.5.0 V2 cells, unchanged (`v160q-w1-matrix.json`: the v1.5.0 window-1 matrix
restricted to V2, with v1.5.0 as the reference): `contention-probe`, standalone
`read95-b8-c16-100k`, `mixed50-b64-c16-100k`, `read95-b1-c4-10k`, lifecycle
`lifecycle50-b8-c16-100k`, source-managed `read100-b8-c16-100k` with `import` and with
`events` background. 12 pairs and 2 warm-up pairs per cell, `requests_per_s` (10 %) and
`latency_ns.p99` (25 %), the v1.5.0 interval rule (median of the 12 log ratios, interval
`[r(3), r(10)]`, coverage 96.14 %; PASS, REGRESSION, INCONCLUSIVE). Runner: `run_cf5.py`
(unchanged).

### 4.2 Q3P: paired Q3 window against v1.5.0 (deciding for Q3)

The v1.5.0 paired Q3 window
([pre-registration](../v1.5.0-qualification/Q3-PAIRED-PREREGISTRATION.md)), unchanged except
for the sides: **v1.5.0 is the reference** and the 1.6.0 candidate is the candidate.

- Cells `L2 G100k C=0`, `C=16` and `C=64` (backlog 100 000 changes, `compact-bfs`, 60 s
  window), one invocation of the load tool per side and pair, **12 pairs in ABBA order**
  (candidate first in odd pairs).
- The same feeder and load tool, built at the candidate, serve both sides; the servers are the
  only difference.
- Pinned PostgreSQL 18 image of the v1.5.0 campaign, one container for the window.
- Runner and script: `scripts/run_v150q_q3pair.py` and
  `results/v1.5.0-qualification/run_q3pair_v150q.sh CAMP q3pair`, unchanged, with their host
  checks (section 6), a 60-minute maximum and a 2 700 s runner cap. A one-pair smoke run
  (`q3pair-smoke`) precedes the window and is excluded from the analysis.
- Evaluator: `scripts/evaluate_v150q_q3pair.py`, unchanged.

**Rules.**

1. **Q3 verdict for v1.6.0 (deciding).** Q3's absolute rule on the candidate: at C=16 the
   feeder keeps **at least 50 %** of its unloaded rate, and at C=64 **at least 25 %**, on the
   medians over the 12 pairs, as the evaluator computes it ("absolute rule on the medians").
   - **PASS** only if the window is complete (12 pairs), conforming (A15: no swap-out and no
     growth of swap used, no preflight bypass) and both shares meet the rule.
   - **FAIL** if the window is complete and conforming and a share misses the rule.
   - **NOT MEASURED** otherwise (incomplete or nonconforming window): the v1.5.0 exception
     then stays in force unchanged.
   - Only a PASS closes the v1.5.0 Q3 exception. The count of pairs that meet the rule is
     reported next to it for each version.
2. **Regression check against v1.5.0 (deciding).** The paired C=16 class of the
   pre-registration: per pair `ln(ref / cand)` in events/s, median of the 12, interval
   `[r(3), r(10)]`, threshold 10 %: **PASS** if `r(10)` ≤ `ln(1.1)`, **REGRESSION** if `r(3)` >
   `ln(1.1)`, **INCONCLUSIVE** otherwise. C=0 and C=64 are descriptive.
3. The v1.5.0 shares of this window are reported. They do not change the v1.5.0 record.

### 4.3 C1b: the 421 answer, v1.5.0 against the candidate (descriptive)

The v1.5.0 C1b block, unchanged (`run_v150q_cluster.py --blocks C1b`, full profile): a
one-member etcd 3.6.5 with TLS, three nodes from one binary, a durable graph of 100 000 nodes
owned by `n1`, `read95-b8` requests sent to `n2` (421) and to `n1` (200) at 1 and 16 clients,
3 observations of 15 s per configuration. It runs four times, alternating the binaries:
candidate, v1.5.0, v1.5.0, candidate.

Reported for each binary: 421 answers per second, 421 latency p50/p95/p99, and etcd CPU time
per answer, next to the 200 answers on `n1`; and the number of answers that are not a 421
with a valid hint naming `n1` (must be 0).

What the code predicts, stated before the measurement: in v1.5.0 every 421 makes two
linearizable reads (the catalog entry, then the owner's registration). With the cache, a 421
makes one linearizable read of the current revision, shared by the requests that arrive while
it is pending (at most one in flight per node), and no catalog read while the hint is cached.

## 5. Tooling

All runners and evaluators are the v1.5.0 ones, unchanged. New in this directory:

- `prepare_v160q.sh`: builds `ref-server` (v1.5.0), `cand-server`, `contention-probe`,
  `cluster-probe` (linking the candidate's `knotrel-client`, required by the cluster runner)
  and the feeder with its load tool, runs knotrel's release-binary smoke test on both servers,
  writes `binaries-sha256.txt` and the tool map. It never measures.
- `run_window_v160q.sh`: windows 1 and 3, with the host checks of section 6.
- `v160q-w1-matrix.json`: the V2 matrix.

Before window 1, the campaign's benchmark checkout is moved to the freeze commit; the window
scripts refuse to start unless it is clean, at a commit whose `FREEZE.json` names the
candidate and the matrix's SHA-256.

## 6. Windows, host conditions and budget

| Window | Steps | Expected | Cap |
| --- | --- | --- | --- |
| 1 (no Docker) | V2: 6 cells × 14 pairs | about 13 min | 30 min |
| 2 (Docker PostgreSQL) | Q3P smoke (1 pair), then Q3P (12 pairs) | about 3 + 35 min | 60 min (runner cap 45 min) |
| 3 (Docker etcd) | C1b × 4 | about 15 min | 45 min |

Host checks before each window, as the v1.5.0 paired Q3 window: AC power; at least 25 GB free;
every binary unchanged; no cargo, rustc, docker build, benchmark, knotrel server or feeder
process; no running container; 1-minute load average below 3 (waiting at most 20 minutes,
then the preflight fails); thermal level Great or OK (waiting at most 15 minutes, then it
fails). `vm_stat`, `vm.swapusage`, `pmset` and `uptime` are recorded before and after. **A15**
after each window: a swap-out or growth of swap used makes it NONCONFORMING. No host restart.

A preflight failure stops before any measurement. A window that is stopped, over its cap or
nonconforming is reported as such. A window may be run once more only after a preflight
failure, with the reason recorded; a window that collected data is never rerun to replace its
result.

## 7. Carried v1.5.0 results

| Item (v1.5.0 DECISION.md) | Path changed in 1.6? | Treatment |
| --- | --- | --- |
| Q3, feeder catch-up with 16 query clients: FAIL at 47.3 %, declared exception | the feeder path is unchanged; the HTTP dependencies changed | **re-measured in Q3P** (section 4.2) |
| Durable write throughput not resolved (−3.7 % [−9.8, +18.2]); durable p99 with 1 MiB checkpoints, recovery time (descriptive) | no: storage and the durable commit path are unchanged (E2); the HTTP layer is covered by V2 | **disposition stands** |
| V1: HTTP batches of 1 operation, request p99 not resolved; small graph lifecycle, time to ready not resolved | the A cells' own code is unchanged (E3); the shared HTTP dependencies changed | **disposition stands**; the dependency change is measured by V2, including `read95-b1-c4-10k` |
| V1 `core_sparse_traversal_10k_compact-workspace_warmed` REGRESSION accepted as a placement effect; K1 and KL dispositions | no (E1) | **disposition stands** |
| Operator notes on restarted cluster nodes (#362), drains (#361), misdirected requests (#360), shutdown of a node (#363) | yes, fixed in 1.6 | #360 is measured by C1b; the others are covered by knotrel's tests, and #362 by the local observations of knotrel#374 |

## 8. Outputs

- `REPORT.md`: every cell with its class, the Q3 verdict, the C1b figures, the host records,
  and the transfer check of section 2.
- `DECISION.md`: one row per result, with the maintainer's disposition of any non-PASS result.
- `analysis/`: the evaluations and swap records copied from the campaign.
- The raw campaign stays in `evidence/v1.6.0-qualification-833d07a` on the qualification host,
  as for earlier releases.

## 9. Amendments after the freeze

- **A1 (2026-12-11, before window 3 collected anything).** The first run of window 3 stopped
  in its first step: `run_v150q_cluster.py` refused the server binary because
  `run_window_v160q.sh` did not pass `LIFECYCLE_QUALIFICATION_ROOTS` (the campaign directory)
  to it, as the v1.5.0 window script did. No observation was collected. The script now passes
  it; nothing else changes. The stopped run is kept as `w3-tool-error-1` in the campaign, and
  window 3 runs once more. Windows 1 and 2 had already run and are not affected.
- **A2 (2026-12-12, after windows 1–3 of `833d07a`, before any window of the new candidate).**
  Window 3 of `833d07a` showed that the shared confirmation read was not shared: with 16
  clients a node answered 421 at about half the v1.5.0 rate (REPORT.md, finding F1). The
  maintainer chose to fix it before the release. The fix, knotrel#376, changes only
  `crates/knotrel-server/src/cluster/owners.rs` (the owner-hint cache, created only in cluster
  mode); it was merged into `main` and then into the release branch. **The candidate becomes
  `39687577c729abc4a7ab6f9a7f7872671145661c`** (`3968757`); `git diff 833d07a 3968757` over the paths of section 2 is that file only.
  Following the transfer rule of section 2:
  - **C1b is measured again** on the new candidate (window 3, unchanged, in a new campaign
    `evidence/v1.6.0-qualification-3968757` built by the unchanged `prepare_v160q.sh`).
  - **Q3P is measured again** on the new candidate (window 2, unchanged: smoke pair, then 12
    pairs), because the Q3 check must run on the final candidate; it runs before window 3.
  - **V2 is not measured again.** Its cells run single-node servers, which never create the
    owner-hint cache; its result for `833d07a` transfers, with the diff above as evidence.
  - The results of `833d07a` stay in the report as they were collected and are not replaced:
    its Q3P window stays NONCONFORMING and its C1b figures stay reported, now as the state
    before the fix. The new windows follow the same host checks and A15.
  `FREEZE.json` names the new candidate and keeps the first one under `amendments`.

