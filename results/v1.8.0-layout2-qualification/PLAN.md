# v1.8.0 control-plane layout 2: qualification plan

**Status: APPROVED, 2026-12-24, not frozen.** Drafted 2026-12-20 for
[knotrel#409](https://github.com/knotrel/knotrel/issues/409) (work package W6) and
approved as written by the maintainer on 2026-12-24 (section 10). Nothing has been
collected. The smoke, the freeze and each collection window still need their own
go-ahead (section 9). Every time and disk figure here is an estimate from earlier runs,
labelled with its source; none is a result.

This is a **correctness qualification** of control-plane layout 2 on real etcd. It has
no performance cells. The few durations it records (upgrade time, exclusion time) are
descriptive, on one host, and are never compared with another release or another
consistency contract.

**In short:**

- The model gate (W1) checked the protocol on the in-memory control plane. This plan
  checks the implementation (W2 etcd backend, W3 server, W4 operator commands) on a
  three-member etcd **3.5 and 3.6**, with fault injection, under client load, and
  through the upgrade from layout 1 written by v1.7.0.
- Ten blocks, L0 to L9. Every gate is declared below before any collection.
- About **7.8 h of collection**, cap **9.5 h**, in **six windows of at most 90 min**,
  on any days before the gate deadline of 2027-01-21 (section 7).
- About **14 GB peak** extra disk, start threshold **30 GB free**, stop floor **15 GB**
  (section 8).

## 1. Purpose

1. Check, on real etcd and on the candidate binary, the guarantees the model gate
   proved on the model: P1a–P1c (one owner, the claim at the catalog epoch, no service
   past the lease deadline), P2 (monotonic epochs), P3 (no lost acknowledged write),
   P4 (isolation of a compromised node, apart from the residuals of ADR 0037 decision 6
   and ADR 0045 decision 8) and P5 (progress after faults heal).
2. Check that the guarantees hold through etcd leader changes, leader loss, member
   partitions, write stalls, node crashes and pauses, operator exclusion and adoption.
3. Check the offline upgrade from a layout-1 cluster written by **v1.7.0**, its
   interruption at every phase, abort, rollback and finalize.
4. Check that every operator-command example of the user guide runs as written.

Failures and inconclusive results are reported as such and never relabelled. A failed
gate is a release blocker for layout 2 until the maintainer decides otherwise.

## 2. Candidate, versions and host

| | |
| --- | --- |
| Candidate | knotrel `main` at the freeze, after the last layout-2 code change. At the time of writing: `1159ca0dc684d45f5253159c0b87b5c665469b69` (#441, W4). Recorded in the freeze record |
| Upgrade source | knotrel `v1.7.0`, commit `cc2883c71f28af699dd45ea18f1ef30774f205d4`, built from source |
| Builds | Rust 1.100.0, `--release --locked`; test binaries with `--features test-support`; one target directory per binary set |
| etcd | `gcr.io/etcd-development/etcd:v3.5.21` and `:v3.6.5`, the versions of knotrel's CI; pinned **by image digest** in the freeze record |
| etcd topology | three members in Docker, TLS client certificates required, `--max-txn-ops 128`, authentication on, as in knotrel's `scripts/etcd-layout2-check.sh` |
| Host | the qualification host: Apple M3, 8 cores, 16 GB, internal SSD (APFS), AC power, `caffeinate -ims`. Holds `evidence/.qualification-host.lock/` for each window. No other campaign or build runs during a window |

**One host.** etcd members, knotrel nodes and load clients share one machine, its disk
and the loopback network. Fault timings (leader election, lease expiry) are this host's.
The report says so next to every timing.

## 3. Scope

From the diff `v1.7.0..candidate`, the layout-2 code: `crates/knotrel-cluster/src/layout2/`
(shared guards), `etcd/layout2/` (backend, operator, upgrade, CLI, probe, watch),
`crates/knotrel-server/src/cluster/layout.rs` and the layout-2 paths of the HTTP API
(421 `wrong_node`, 421 `graph_not_owned` on PATCH/DELETE, 409 `adoption_not_assigned`).

**Out of scope:** performance (no throughput or latency claim; the release
qualification of v1.8.0 decides whether any layout-2 performance cell is needed);
layout 1 behaviour, which the other v1.8.0 cells cover; automatic failover and
promotion (#412, #428), which layout 2 does not ship in 1.8.0.

## 4. Matrix

Every block runs on **both** etcd versions unless stated. "Seed" means a 64-bit value
from which the block derives its fault schedule and workload; seeds are listed in the
freeze record before collection.

### L0. Freeze and provenance (no gate)

Record, before any window: candidate and v1.7.0 commits, `Cargo.lock` SHA-256,
`rustc -Vv`, `cargo -V`, SHA-256 of every binary used (server, test binaries,
`cluster-probe`, the L4 driver), Docker and Docker Desktop versions, both etcd image
digests, `sw_vers`, `sysctl hw.model hw.memsize`, free disk, and the seed list.

### L1. The etcd suites of knotrel CI, repeated

```bash
bash scripts/etcd-layout2-check.sh "$EV/L1/<tag>/run<i>" <tag> 24940
bash scripts/etcd-stall-check.sh   "$EV/L1/<tag>/stall<i>" <tag> 23940
```

- The layout-2 suite (31 cluster tests and 2 server tests on the candidate at the time
  of writing, among them `lifecycle_handover_and_isolation`, `exclusion_then_adoption`,
  `forty_one_nodes_fit_the_default_limit`, `admissions_race_to_the_default_limit_of_41`,
  `writes_survive_leader_changes_and_partitions`, `model_traces_replay_identically`
  and the upgrade and CLI tests), and the stall suite.
- **3 repetitions** per version, test binaries built once at the freeze and run as built
  (no rebuild between repetitions).
- **Gate:** every test passes in every repetition. A failure is reported with its log and
  investigated; it is never retried away. A failure that the investigation shows to be
  a test harness defect is reported as such, and the block is repeated in full after the
  fix only with the maintainer's agreement.

### L2. Model gate on the candidate

The W1 sweep (`docs/design/layout2-model-gate.md`, section 3) on the frozen sources:
8 classes × 10,000 seeds (batches of 2,000), the 5 interleaved classes × 2,000 seeds and
the KeyCompromise responses, exactly as W1's `run.sh`. Runs once (no etcd).

- **Gate:** zero violations of P1a–P1c, P2–P5 in every class.
- **Check:** the `gate.tsv` rows equal those of the W1 evidence for every class whose
  model code did not change since W1; any difference is listed with the commit that
  explains it.

### L3. Model-to-etcd trace replay, extended

`model_traces_replay_identically` (W2 correspondence, `docs/design/layout2-etcd-correspondence.md`)
with its seed count raised from 80 to **1,000** through its seed-count variable (to be
confirmed at the smoke, section 9; if the test has none, a test-only parameter is added
before the freeze and reviewed in knotrel).

- **Gate:** every replayed transaction has the same outcome on etcd as in the model, on
  both versions. Reported: seeds, transactions, divergences (expected 0).

### L4. Three-node cluster under load with fault injection (new driver)

**Setup.** Three-member etcd of the version under test; layout 2 set up with the
candidate's `knotrel-server cluster init`, `generate-key` and `provision` for `n1`–`n4`
(`n4` is the adoption target, stopped at first); `n1`–`n3` started on layout 2.
30 `durable` `compact-bfs` graphs of 10,000 nodes created through `n1`–`n3` in turn.
Load: `cluster-probe` (this repository's `tools/cluster-probe`), 8 clients, 90 % reads
and 10 % writes (batch 64), random graphs, random entry node, following hints. Each
observation: 30 s warm-up, the fault schedule, 60 s of healing, then verification.

**Fault scenarios** (each with **2 seeds** per version; a seed picks targets and times):

| | Fault | Injected with |
| --- | --- | --- |
| F1 | etcd leader moved 5 times, 10 s apart | `leader-move.sh` of `etcd-layout2-check.sh` |
| F2 | etcd leader killed, restarted after 3 s | `leader-kill.sh` |
| F3 | one etcd member partitioned for 20 s, each member in turn | `partition.sh <i> on/off` |
| F4 | etcd write stall: the leader paused 6 s (above the 5 s request timeout) | `docker pause` / `unpause` |
| F5 | a knotrel node killed (`SIGKILL`), restarted after 5 s | process signal |
| F6 | a knotrel node paused 15 s (`SIGSTOP`, above TTL × (1 + ρ) = 10.1 s), then resumed | process signal |
| F7 | a move and a drain started, then F1 and F3 during them | admin routes |
| F8 | operator exclusion of the owner of 10 graphs under load, then `n4` started on a copy of its data directory taken after `excluded: complete`, `cluster assign-adoption` for each graph and `POST .../adopt` on `n4` | operator commands |
| F9 | two operators run `assign-adoption` for the same graph and different candidates at once | operator commands |

**Recorded:** every request with send and answer times, entry node, answering node,
status, error code, and for acknowledged writes the graph, batch and commit position;
`GET /v1/cluster/graphs/{id}` of every graph every 100 ms from one node; `/ready/cluster`
and the `knotrel_cluster_*` metrics of every node every second; the cluster audit log
(`knotrel::audit::cluster`) of every node; etcd logs; the exact fault times.

**Gates (each decisive):**

- **G1, no lost acknowledged write (P3):** after verification, each graph's commit
  position, node and edge counts and `connected` answers on 2,000 seeded pairs match
  every acknowledged batch, by an independent union-find.
- **G2, one writer at a time (P1a):** for each graph, no write is acknowledged by node
  A after a write to that graph acknowledged by another node B was sent, unless the
  ownership history shows the graph back on A at a higher epoch in between.
- **G3, monotonic epochs (P2):** every graph's epoch, as polled and as returned in owner
  hints, never decreases.
- **G4, no service past the deadline (P1c):** in F6, the paused node acknowledges no
  write between its resumption and its next successful claim; in F8, the excluded node
  acknowledges nothing after `excluded: complete`, and reports `excluded` on
  `/ready/cluster` and `knotrel_cluster_excluded 1`.
- **G5, allowed answers only:** during a fault, only 200, 421 (`graph_not_owned`,
  `wrong_node`), `503 graph_moving`, `503 graph_owner_unavailable` and
  `503 cluster_unavailable`; any other answer is listed.
- **G6, progress (P5):** within 30 s of the last fault healing, every graph answers an
  owner-only read 200 on its owner and every node not excluded is ready.
- **G7, adoption:** in F8, every adopted graph is owned by `n4` at a higher epoch and
  passes G1 against the writes acknowledged before the exclusion; in F9, exactly one
  candidate holds the assignment and adopts.

**Descriptive:** per scenario, time without an owner per graph, number of 503 answers,
exclusion time from the command to `excluded: complete` and to the node's first
`/ready` 503.

### L5. A compromised node's credentials (P4 on etcd)

With `n1`'s etcd user, password and certificate, `etcdctl` and raw gateway requests try:
a put under `/knotrel/n/n2/`; a put under `/knotrel/admin/`; a transaction whose
unexecuted branch writes `/knotrel/n/n2/…`; revoking `n2`'s lease; deleting another
graph's catalog key; registering a signing key for `n1`.

- **Gate:** every attempt is refused with `permission denied`, and the cluster state
  digest (`upgrade-layout status`, `backup_digest`) is unchanged.
- **Residuals, recorded, not gates:** keeping `n2`'s lease alive succeeds; binding a key
  under `/knotrel/n/n1/` to `n2`'s lease succeeds and `n2`'s graceful revocation then
  falls back to expiry. Both are the documented residuals (threat model T8.19).

### L6. Upgrade from layout 1 written by v1.7.0

**Setup.** Three v1.7.0 nodes (etcd authentication off, as v1.7.0 runs), N graphs
created through them (descriptive sizes **1,000** and **10,000** empty durable graphs,
plus 20 durable graphs of 10,000 nodes with writes, kept as the data oracle). Then the
path the user guide prescribes, because `upgrade-layout` creates no etcd user: a rolling
upgrade of the three nodes to the candidate on layout 1, etcd authentication turned on
by the deployment guide's procedure (`transition`, `auth enable`, `password`), every
node stopped. Then the upgrade procedure with the candidate binary:
`upgrade-layout status`, `prepare --dry-run`, `prepare --yes`, the verified backup
(snapshot, `etcdutl snapshot restore` into a throwaway member, `status` against it),
`run --dry-run`, `run --yes`, nodes started on layout 2.

**Interruptions** (on etcd 3.6.5, 1,000 graphs; 6 seeded kill points): the operator
command killed with `SIGKILL` during `prepare`, during `run` before the switch (after k
of the rewrite transactions, k from the seed), during `run` after the switch and before
the roles, during `rollback` and during `finalize`; then the same command run again.

**Paths:** abort before the switch, then v1.7.0-compatible layout-1 start with the
candidate binary; rollback after the switch, then start on layout 1; finalize after a
second verified backup.

- **Gates:**
  - the backup digest of the restored member equals the one `prepare` printed;
  - after `run`, every graph has the same id, tenant and owner, and the epoch carried
    unchanged; its first layout-2 claim is at epoch E + 1;
  - the 20 data graphs pass G1 against the writes acknowledged before the upgrade;
  - after each interruption, the rerun ends with exit 0 and the same final state digest
    as an uninterrupted run from the same snapshot;
  - while the upgrade runs, a node started early refuses to serve (no lease, frozen
    roles), checked once per phase;
  - after rollback or abort, the layout-1 cluster serves every graph with G1.
- **Descriptive:** duration of `prepare` and `run` at 1,000 and 10,000 graphs (W4
  measured 1.3 s and 13.1 s on etcd 3.6.5 without the 10.1 s wait; not a result here).
- On etcd 3.5.21 the uninterrupted path at 1,000 graphs only.

### L7. Node limit and settings

- 41 nodes provisioned at `--max-txn-ops 128`; the 42nd refused; a warning line from 33
  (80 %). With every member at `--max-txn-ops 256`, `KNOTREL_CLUSTER_ETCD_MAX_TXN_OPS=256`:
  84 admitted, the 85th refused. One node started at 128 against a member at 64:
  refused with the member named.
- A node with a signing key not registered, revoked or retired, and a node with
  `KNOTREL_CLUSTER_ETCD_AUTH` other than `password`: each refuses to start with the
  message the guide quotes.
- **Gate:** each outcome as stated. On etcd 3.6.5 only; 3.5.21 is covered by L1's limit
  tests.

### L8. Operator command examples

The examples of `docs/cluster-operations.md` at the candidate, run as written against
the L4 setup, with outputs saved. **Gate:** every command exits with the status the guide
gives and prints the lines it shows (values such as ids and digests aside).

### L9. Host checks (no gate)

Before and after each window: free disk, swap counters (`vm_stat`), Docker disk image
size, no other campaign process. A window with swap-outs above 100 MB is reported as
non-conforming and its block repeated once.

## 5. Evidence

Everything needed to reproduce each numeric result is recorded:

- `evidence/v1.8.0-layout2-qualification/` on the host (raw), with `FREEZE.json` (L0),
  `SEEDS.txt`, `COMMANDS.txt` (every command as run, with its environment minus
  secrets), one directory per block, version and observation, and `SHA256SUMS` of every
  file, computed at the end of each window.
- Secrets (passwords, signing keys, the operator's key) are generated per run under the
  evidence directory's `secrets/`, kept out of the archive and replaced by their SHA-256.
- This repository gets the analysis, the report, the per-block result tables and the
  checksums; the campaign page links the plan, the report and the evidence archive by
  commit permalinks.
- **Reproduction by third parties:** the L4 driver, the L5 probe script and the L6
  upgrade script are committed here before the freeze; each run is fully described by
  the candidate commit, the image digests, the driver commit and the seed.

## 6. Classification

- **PASS:** every gate of the block met on both versions.
- **FAIL:** any gate missed once. Reported with the seed, the logs and a reproduction.
- **INCONCLUSIVE:** a run that could not complete for a host reason (L9) after one
  repetition.
- Durations are descriptive and have no verdict.

## 7. Time budget

Estimates; sources in brackets.

| Block | Per version | Total |
| --- | --- | --- |
| Builds and tooling check (not in a window) | | 45 min |
| L1, 3 × layout-2 suite + 3 × stall suite | 3 × 8 + 3 × 5 min [CI: 10.5 min a version including build] | 80 min |
| L2, model gate | | 40 min [W1: 36 min] |
| L3, replay of 1,000 seeds | 15 min [estimate; calibrated at the smoke] | 30 min |
| L4, 9 scenarios × 2 seeds × 4.5 min | 81 min | 165 min |
| L5 | 10 min | 20 min |
| L6, 3.6.5 full, 3.5.21 short (with the rolling upgrade and authentication steps) | 60 / 20 min | 80 min |
| L7 | | 15 min |
| L8 | 10 min | 20 min |
| L9 and setup between blocks | | 20 min |
| **Collection** | | **about 7.8 h** (470 min) |

Six windows of at most 90 min (W1: L1; W2: L2 and L3; W3 and W4: L4, one version each;
W5: L6; W6: L5, L7, L8 and any repetition). **Cap: 9.5 h.** If the projected total passes the cap,
collection stops and the maintainer decides. Windows yield to the benchmark campaign's
scheduled windows (knotrel-benchmarks#15) through the host lock.

## 8. Disk budget

| Item | Peak |
| --- | --- |
| Candidate release and test target directories | 6 GB |
| v1.7.0 release build | 2.5 GB |
| `cluster-probe` and the L4 driver | 1 GB |
| Knotrel data directories (L4: 30 × 10,000-node graphs; L6: 10,000 empty graphs) | 2 GB |
| etcd members, snapshots and restored members | 1 GB |
| Docker Desktop disk image growth | 1.5 GB |
| Evidence (logs, request records, metrics) | 0.5 GB |
| **Peak** | **about 14 GB** |

Start threshold **30 GB free** on the volume, stop floor **15 GB**. Free today:
42 GiB. After the campaign, target directories and data directories are removed
(regenerable); evidence and measured binaries (about 0.8 GB) stay until archived.

## 9. Steps to the freeze

1. Maintainer approval of this plan: given on 2026-12-24 (section 10).
2. The L4 driver, L5 probe and L6 script written and reviewed here; the L3 seed-count
   parameter confirmed (section 4, L3).
3. A smoke of at most 20 minutes under the host lock: L1 once on 3.6.5, one L4 scenario,
   one L6 path, to calibrate the time budget. Not evidence.
4. Freeze: candidate commit after the last layout-2 change, freeze record committed
   here, seeds published.
5. Windows W1–W6, then the report and the campaign page.

## 10. Approval and open choices

The maintainer approved this plan as written on 2026-12-24, in the release session
for 1.8.0 (asked: "Piano di qualifica (knotrel-benchmarks#148): va approvato prima di
iniziare le prove."; answer: "1. ok"). The approval covers the plan; it does not cover
the smoke, the freeze or any collection window, which each need their own go-ahead.

The four choices below were not put to the maintainer one by one, so they are not
recorded as answered. The approved text stands for each, and the maintainer may still
change any of them before the freeze (section 9, step 4):

- D1, seeds: two seeds per L4 scenario and version, F6 and F8 included.
- D2, upgrade source: L6 starts from data written by v1.7.0 only, through the
  candidate's layout 1 with etcd authentication; no cluster created on the candidate's
  layout 1 is upgraded separately.
- D3, unexpected status codes: L4 G5 stays a decisive gate. A G5 failure blocks layout 2
  until the maintainer decides, even without data loss.
- D4, campaign page: this campaign has a page of its own on the benchmark site, apart
  from the v1.8.0 release qualification.
