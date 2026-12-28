# v1.8.0 control-plane layout 2: qualification plan

**Status: COMPLETE, 2026-12-28** ([report](REPORT.md), [decision record](DECISION.md)).
Frozen on 2026-12-26 ([freeze record](FREEZE.json), [second candidate](FREEZE-2.json), [seeds](SEEDS.txt), [addenda](FREEZE-ADDENDA.json)): candidate
knotrel `d22e07a`, tools at knotrel-benchmarks `f04314a`. Drafted 2026-12-20 for
[knotrel#409](https://github.com/knotrel/knotrel/issues/409) (work package W6) and
approved as written by the maintainer on 2026-12-24 (section 10), then amended by
amendment A1 of 2026-12-24 (section 11), amendment A2 of 2026-12-24 (section 12) and
amendment A3 of 2026-12-25 (section 13), amendment A4 of 2026-12-26 (section 15) and
amendment A5 of 2026-12-26 (section 16).
The maintainer approved the freeze on 2026-12-26. Amendment A6 of 2026-12-27 (section 17)
corrected the F11 driver after window W3b, and amendment A7 of 2026-12-27 (section 18) freezes a
**second candidate**, knotrel `1e0826f`, with the fix of
[knotrel#489](https://github.com/knotrel/knotrel/issues/489). Every time and disk figure here is an estimate from earlier runs,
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
- About **9.7 h of collection** (582 min) with amendment A1's scenario F10, amendment A2's
  scenario F11 and amendment A4, cap **10.5 h** (630 min, A4.4; 9.5 h before A4), in **nine
  windows of at most 80 min** (A2.3, with W1 split in two by A4.3),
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
  `503 cluster_unavailable`; any other answer is listed. Amended by A1 (section 11):
  `503 commit_unconfirmed`, and a call with no HTTP answer from the faulted node during
  its fault, are also accepted and listed apart.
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
| L4 F10 (amendment A1), 2 seeds × 5 min | 10 min | 20 min |
| L4 F11 (amendment A2), 2 cases × 2 seeds × 6 min | 24 min | 48 min |
| **Collection** | | **about 9.0 h** (538 min) |

Nine windows of at most 80 min: amendment A2's eight (A2.3; before A2: six windows of at
most 90 min), with W1 split into W1a and W1b by amendment A4.3. **Cap: 10.5 h** (630 min,
amendment A4.4; 9.5 h before it). With A4 the collection is about 582 min (A4.4). If the projected total passes the cap,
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
   here, seeds published. Done on 2026-12-26 with the maintainer's approval:
   [FREEZE.json](FREEZE.json) and [SEEDS.txt](SEEDS.txt).
5. Windows W1a, W1b and W2–W6, then the report and the campaign page.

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

## 11. Amendment A1 (2026-12-24)

**Approved by the maintainer on 2026-12-24**, in the release session for 1.8.0. The
question asked was "Approvi queste due modifiche al piano di qualifica della 1.8.0?",
about two proposals: (1) accepting the documented "write not confirmed" error and a
node's missing answer, the latter only for the node the test killed, paused or excluded
and only at that moment, both counted apart in every result; (2) one more scenario for the
bulk import, where the node is killed during the import and the graph must stay empty or
complete, never half. Answer: "Approvo entrambe". The approval does not cover the smoke, the
freeze or any collection window.

### A1.1 G5: two more classes, listed apart (approved)

G5 also accepts:

- **`503 commit_unconfirmed`**: the documented answer of an owner that lost its lease after
  applying a write (the outcome is unknown; the client retries with the same
  Idempotency-Key). An exclusion that catches a write in flight (F8) produces it.
- **A call that ended without an HTTP answer** (connection refused or reset, timeout, or the
  client's deadline after one of these), **only** when the call's last attempt went to the
  node the scenario took away, and the call's interval (from its start to its end, as the
  request log records them) meets that fault's window. The windows come from recorded
  events:

  | Scenario | Node | Window starts | Window ends |
  | --- | --- | --- | --- |
  | F5 | the killed node | the `SIGKILL` | the restarted node's first `GET /health` 200 |
  | F6 | the paused node | the `SIGSTOP` | the `SIGCONT` |
  | F8 | the excluded node | the start of `cluster exclude` | the end of the load segment that still sends to it (the next segment leaves it out) |
  | F9 | the lost owner | the `SIGKILL` | the end of the load segment that still sends to it |

  No other scenario has a window. A call with no answer from any other node, outside its
  window, or with no recorded node, fails G5. `cluster-probe` records the node of each call's
  last attempt (request log column `target`) for this.

Every G5 verdict lists the accepted `503 commit_unconfirmed` answers and the accepted calls
without an answer (by fault and node) apart from the other answers. D3 still applies: a G5
failure blocks layout 2 until the maintainer decides.

*Amendment A3 (section 13, approved 2026-12-25) adds one more accepted case for F8, F9 and
F11-S (A3.2).*

### A1.2 Scenario F10: bulk import (approved)

The bulk import of an empty durable graph ([ADR 0048](https://github.com/knotrel/knotrel/blob/5e08b1bbaf54eddfdc14cb9ec497c66d8b59675c/docs/architecture/0048-bulk-import-of-durable-graphs.md))
ships in 1.8.0 and runs on the graph's owner in cluster mode. F10 runs with L4's setup and
load, 2 seeds per etcd version:

- an import of a 10,000-node graph into an empty durable graph through its owner; the same
  request to a non-owner answers 421 with the owner;
- an import started while the graph moves is refused (`503 graph_moving`) and changes
  nothing;
- the owner killed (`SIGKILL`) during the upload, during staging and after the swap: after
  the restart the graph is empty (commit position 0) or complete (position = nodes +
  edges), never partial; a client that got no answer and reads position 0 can send it again;
- an import sent to an excluded node is refused.

Gates: G1 for the imported graph (its state and 2,000 `connected` answers against the
imported edge list), G2 and G5 as for writes, and **G8, all or nothing**: no read of the
graph, at any time, returns a commit position other than 0 or the complete one. The commands
are `run_l2q_l4.py --scenario F10` ([TOOLS.md](TOOLS.md#f10-bulk-import-amendment-a1)),
written against the import route as merged on knotrel's main branch (commit `cf10a0a`).

**Time:** about 20 more minutes of collection (2 seeds × 2 versions × about 5 min). The total
becomes about 8.2 h (490 min), within the unchanged **cap of 9.5 h** (section 7).

### A1.3 Clarifications (not separately approved)

The tools (`TOOLS.md`) read the gates as below. These clarifications were not put to the
maintainer one by one; they are shown again with the freeze request, and the maintainer may
change any of them before the freeze.

- **G1:** commit positions count only operations that change the graph (the server's rule).
  Writes whose outcome stayed unknown are tried as applied or not, at most 4,096
  combinations per graph; PASS only when one complete replay matches the graph, with every
  acknowledged batch in every replay. More combinations: INCONCLUSIVE, never PASS.
- **G2:** (a) a batch sent after another was acknowledged has a higher commit position, or
  the same one when it changed nothing; (b) a change of writer needs the new writer's claim
  at a higher epoch in between. Claims are read from the nodes' audit records (`claim`,
  `create`, `adoption`, `move_takeover`, outcome `applied`), on the same clock as the
  acknowledgments, not from the 100 ms catalog polls. A claim logged up to 50 ms after the
  acknowledgment makes G2 INCONCLUSIVE, never PASS.
- **G3:** monotonic per answering node (two nodes may read the catalog at different
  revisions).
- **G4:** in F6, judged against the paused node's own claim records; a write sent before the
  pause and answered after it is listed apart, not failed (it may have been applied while
  the lease was valid). In F8, `cluster exclude` must also exit 0 and print
  `excluded: complete`; the excluded node is then stopped before its data is copied to `n4`,
  so G4 covers it from the exclusion to that point.
- **G5:** judged over the whole load, which includes every fault. `deadline after <answer>`
  counts as that answer; `421 graph_not_owned (hint not followed)` as
  `421 graph_not_owned`; a malformed 200 is not allowed.
- **G6:** sampled during healing, while the load still runs.
- **G7:** in F8, every adoption's `assign-adoption` exits 0, its `adopt` answers 200, and the
  catalog names `n4` as owner and claim holder. In F9, a fifth node `n5` is provisioned as
  the second candidate; the lost owner's lease is waited out (11.1 s), both
  `assign-adoption` runs start together, then both candidates adopt together. "Exactly one
  holds the assignment" is judged by the adopts: exactly one answers 200, the other 409
  `adoption_not_assigned`, and the catalog names the winner (a second `assign-adoption` may
  re-assign rather than refuse).
- **G8 (F10):** besides "no read other than 0 or the complete one", read with its counts:
  (a) the first read after a restart must be empty after a cut upload, complete after a 201
  (staging or after the swap), and either after a staging kill that got no answer; a 201
  followed by an empty graph is a lost acknowledged import and FAILS, whatever a later
  resend shows, and the driver never resends after a 201; (b) once a 201 or a complete read
  was answered, a read sent later at position 0 FAILS (reads are ordered by their send and
  answer times, so two overlapping reads are not compared); (c) a state after a restart
  that could not be read, or a read without its send or answer time, makes G8
  INCONCLUSIVE, even if a later read succeeds. A step that did not test its case is
  INCONCLUSIVE; a G8 FAIL is never lowered by it.
- **F11 (amendment A2):** the adopter of F11-S is `n4`, started on a copy of the source's
  data, as in F8, because ADR 0051 adopts the lost owner's own data; `assign-adoption`
  itself excludes the source, so the check before the exclusion is an `adopt` before any
  assignment (409). F11-S also adopts the source's other graphs to `n4`, so every graph has
  an owner to verify. F11-D restarts the destination 15 s after the kill, so its other
  graphs serve again. The cutover's time is the watch's receipt of the transition, later
  than etcd's commit of it by the watch's delivery delay on the same host, so L-abort is
  lenient by that delay. A node killed outside the cutover is restarted as in F5 and its
  try is judged by G1 to G6 only. G7 also fails a read of the moved graph answered by a
  node that must not serve it (the request log's answering node), not only a write.
- **A fault that did not apply** (a move or drain refused, a drain not finished, a move with
  no takeover by its destination) makes the observation INCONCLUSIVE.
- **L5:** `backup_digest` of `upgrade-layout status` covers the layout-1 keys only, so it
  cannot show a change on layout 2. The state check uses instead the digest of every key
  under `/knotrel/admin/` and `/knotrel/n/n2/` (key, value, creation and modification
  revisions, read as root), `n2`'s lease and leftover attack keys. Residual R2 (binding a
  key under `/knotrel/n/n1/` to `n2`'s lease) was refused on etcd 3.5.21 and 3.6.5 in the
  tools' development checks: etcd checks the write permission of every key already attached
  to the lease. It is still recorded, not judged.
- **L6:** nodes run with `KNOTREL_MAX_GRAPHS=10000` and `KNOTREL_TENANT_MAX_GRAPHS=10000`
  (the defaults refuse 1,000 and 10,000 graphs). The layout-1 epoch E is read once every
  graph serves again after the last rolling restart. An interrupted command that finished
  before the kill, or a kill on the wrong side of the switch (checked against
  `admin/layout` and the stage of `admin/upgrade`), makes the run INCONCLUSIVE, to be
  repeated. The early node must also leave every key under `/knotrel/` unchanged.

## 12. Amendment A2 (2026-12-24)

**Approved by the maintainer on 2026-12-24**, in the release session for 1.8.0. The
question asked was "Approvi il testo della ADR 0051, la firma del nodo per gli spostamenti
e l'aggiunta della nuova prova con le 8 finestre al piano della 1.8.0?" ("Do you approve
the text of ADR 0051, the node's signature for moves, and adding the new test with the 8
windows to the 1.8.0 plan?"). Answer: "approvo". What the coordinator described with it:
scenario F11 with two repetitions per case, eight windows of at most 80 minutes each, about
9 hours in total within the unchanged 9.5-hour cap, and that the approval starts no
measurement. It does not cover the smoke, the freeze or any collection window.

The approval covers the scenario with its two cases, two seeds per case and etcd version,
the eight windows and the time total. The detailed rules below (how the kill is aimed, the
checks of each case, the limits of A2.2) are written from the proposal that went with the
question; like the clarifications of A1.3, they are shown again with the freeze request,
and the maintainer may change any of them before the freeze.

### A2.1 Scenario F11: a node lost during a move's cutover (approved; details shown again)

F8 and F9 adopt graphs whose owner was lost while it served. F11 loses a node while a move
of one of its graphs is in its **cutover**, the state that
[ADR 0051](https://github.com/knotrel/knotrel/blob/4c8fae8808c74e5f30ae549de2e346b8509cc81c/docs/architecture/0051-adoption-over-an-excluded-holders-cutover.md)
(adoption over an excluded holder's cutover) covers. L4's setup and load, plus `n4`. One
graph is moved from its owner (the source) to another node (the destination), while a
second load segment writes to it (2 clients, 20 % reads).

**Aiming the kill.** An etcd watch, as root, on the source's migration records records every
transition of the moved graph's record with its revision and its receipt time
(`move-watch.jsonl`; the record's transfer token is never stored). The node is killed
(`SIGKILL`) as soon as the watch reports the record in `cutover`. The kill counts only if it
landed in the cutover: the last transition received before the kill is `cutover`, the
record is still in `cutover` 1 s after the kill, and no node logged the graph's
`move_commit` or `move_takeover` before it. Otherwise the killed node is restarted and
another graph is tried, at most 3 times; with no try in the cutover the observation is
INCONCLUSIVE, never PASS. At least one write to the moved graph must also be acknowledged in
the 2 s before the cutover event, otherwise INCONCLUSIVE.

**F11-S, the source is lost** (ADR 0051's adoption):
1. The source is killed in the cutover. `n4` is started on a copy of its data.
2. `POST .../adopt` on `n4` before any assignment must be refused with 409.
3. `cluster assign-adoption <graph> n4 --yes` (which excludes the source, waits 10.1 s and
   writes the adoption record, per the final ADR 0051) must exit 0 with `lost_owner` the
   source and `excluded: complete`, and must take at least the 10.1 s wait on which ADR
   0051's safety rests; `adopt` on `n4` must answer 200; a second `adopt`, on
   the destination, must be refused with 409. The source's other graphs are adopted by `n4`
   as in F8.

Expected: **G1** on the adopted copy (every acknowledged write, including those of the 2 s
before the cutover and after the adoption); **G7**: `n4` alone owns and holds the graph, at
an epoch above the move's, with no move left in the catalog; no other node takes the graph
after the kill (no takeover by the destination); `n4` takes it only after the assignment
has ended; only the source (before the kill) and `n4` answer calls of the graph, reads
included, and `n4` only with an answer read after the assignment ended (judged by when the
answer was read, so a call first sent before the kill is covered too); no answered call of
the graph at all is INCONCLUSIVE; **G2, G3, G5, G6** as in L4,
G5's window for the source from the kill to the end of the load segment that still sends to
it.

**F11-D, the destination is lost** (no operator command): the destination is killed in the
cutover and restarted 15 s later. Expected: the source ends the move without a commit,
within **L-abort**, keeps the graph **at the move's epoch** (no new claim by any node), and
acknowledges a write within **L-serve** (A2.2); the destination acknowledges nothing and
answers no call of the graph; the catalog names the source as owner and claim holder with
no move left; no answered call of the graph at all is INCONCLUSIVE; **G1** on the
source; **G2, G3, G5, G6** as in L4, G5's window for the destination from the kill to its
first `/health` 200 after the restart.

*Amendment A3 (section 13, approved 2026-12-25) replaces F11-D's expectation: it is split at
the destination's restart (A3.1).*

**Seeds:** 1801 and 1802 for each case and each etcd version (D1), 8 observations.

### A2.2 F11-D's limits and where they come from (shown again with the freeze request)

Fixed now from the candidate's declared settings, read on `4c8fae8` (PR 467's head of
2026-12-24), never from a run. A value that changes on the frozen candidate changes the
limit before the freeze, never after a run.

| Term | Value | Source |
| --- | --- | --- |
| B, the cutover bound | 5.0 s | `KNOTREL_CLUSTER_CUTOVER_TIMEOUT_MS`, default 5000 (`ClusterSettings::DEFAULT_CUTOVER_TIMEOUT`); F11 does not set it. It starts when the source stops admitting writes, before the record reaches `cutover` ([ADR 0028](https://github.com/knotrel/knotrel/blob/4c8fae8808c74e5f30ae549de2e346b8509cc81c/docs/architecture/0028-planned-migration-and-bounded-cutover.md) decision 5) |
| The source's next read of the record after the bound | ≤ 0.2 s | `FOLLOW_EVERY` (200 ms), `migration/source.rs` |
| The abort and the clearing of the record on etcd, then the `move_abort` audit line | ≤ 1.0 s | Declared allowance: F11 runs no etcd fault, and each is one transaction |
| **L-abort** = B + 0.2 + 1.0 | **6.2 s** | from the watch's receipt of `cutover` to the source's applied `move_abort` |
| `Retry-After` of a write refused during the cutover | 5 s | `retry_after(bound)`: B rounded up to whole seconds, at least 1 (`cluster.rs`); cluster-probe waits exactly that long before resending |
| One write after the resend | ≤ 1.0 s | Declared allowance, as above |
| **L-serve** = 5 + 1.0 | **6.0 s** | from the `move_abort` line to the source's first write acknowledged after the cutover event that was sent after that event or first refused with `graph_moving`; a write admitted before the cutover and answered just after it does not count |

A commit, no abort, a later abort or a later first write fails F11-D. If no write was
acknowledged and the load had already stopped by then, F11-D is INCONCLUSIVE.

### A2.3 Time and the eight windows (approved)

About 6 min per observation (a move under load, the landing check, then the adoption or the
cutover bound): **48 min** for the 8 observations. Total collection about **9.0 h**
(538 min), within the unchanged **cap of 9.5 h** (570 min). L4 is split in two windows per
etcd version, so no window passes 80 min; each window holds whole scenarios for one etcd
version (or whole blocks), so it can be repeated on its own. Times are this plan's
estimates (section 7), not results.

| Window | Content | etcd | Time |
| --- | --- | --- | --- |
| W1 | L1: 3 × layout-2 suite + 3 × stall suite | both | 80 min |
| W2 | L2 model gate; L3 replay of 1,000 seeds per version | both | 70 min |
| W3a | L4 F1–F5 (2 seeds each, 4.5 min) and F10 (2 seeds, 5 min) | 3.6.5 | 55 min |
| W3b | L4 F6–F9 (2 seeds each, 4.5 min) and F11-S, F11-D (2 seeds each, 6 min) | 3.6.5 | 60 min |
| W4a | as W3a | 3.5.21 | 55 min |
| W4b | as W3b | 3.5.21 | 60 min |
| W5 | L6: 3.6.5 full, 3.5.21 short | both | 80 min |
| W6 | L5 (both versions), L7, L8, L9 host checks | both | 75 min |
| **Sum** | | | **535 min (8.9 h)** |

- Section 7's total of 538 min keeps its rounding of L4 (165 min for 162).
- Against the cap this leaves about 32 min for repetitions; a repetition is a whole window
  or goes into W6's remaining time.
- The builds and tooling check (45 min) stay outside the windows, as in section 7.
- F7 to F9 and F11 need `n4` and share W3b and W4b; F10 needs no adoption node and sits
  with F1 to F5.

### A2.4 Commands

`run_l2q_l4.py --scenario F11-S` and `--scenario F11-D`
([TOOLS.md](TOOLS.md#f11-a-node-lost-during-a-cutover-amendment-a2)), gates in
`l2q_oracle.py` (`f11_landing`, `f11_applied`, `g7_source_lost`, `g7_destination_lost`).
They are checked by a development run on the release candidate before the freeze; until
then F11 cannot be collected.

## 13. Amendment A3 (2026-12-25)

**Approved by the maintainer on 2026-12-25**, in the release session for 1.8.0. The
question asked was "Approvi le due modifiche al piano di prova della 1.8.0, cioè lo
spostamento ripreso dopo il riavvio della destinazione e le chiamate scadute mentre il grafo
non ha un proprietario?" ("Do you approve the two changes to the 1.8.0 test plan, the move
resumed after the destination's restart and the calls that ran out while the graph has no
owner?"). Answer: "Approvo entrambe, procedi" ("I approve both, go ahead"). What the
coordinator described with it: the two rules of A3.1 and A3.2 and the later tightening of
their checks, no product change, the original FAIL verdicts kept on record, and both F11
cases run again, one of them at the qualification profile to time it (A3.3), as development
runs. It approves no smoke, freeze or collection window. A3 replaces the parts of A1.1 and
A2.1 it names; the clarifications of A1.3 and A2's detailed rules are still shown with the
freeze request.

**Why.** The first development runs of F11 on knotrel `63019b9` (2026-12-25, etcd 3.6.5,
smoke profile, seed 11; development runs, not evidence) failed two rules although the
product did nothing unsafe:

- **F11-D failed G7.** The source aborted the move in 5.14 s and served again 0.86 s later,
  within A2.2's limits. The operator's move request was still pending, because the
  destination was killed before it could mark it failed. After its restart the destination
  carried the request out again and that move committed. Nothing was served twice: the destination answered its
  first call of the graph after its takeover. A2.1 expected the source to keep the graph
  for good.
- **F11-S failed G5.** Four calls in flight at the kill ran to the client's 30 s deadline,
  bouncing between the two live nodes, which pointed to the lost owner, while the graph had
  no owner until its adoption. A1.1 admits a call without an answer only if its last attempt
  went to the node taken away; these calls' last attempt went to a live node.

Both runs, judged again with the rules below, pass (A3.4). Their original FAIL verdicts stay
on record.

### A3.1 F11-D: the outcome after the destination's restart (approved)

Replaces F11-D's expectation in A2.1. The driver records when it starts the destination's
process again (the restart).

1. **From the kill to the restart:** A2.1 unchanged. The source ends the move without a
   commit within L-abort, keeps the graph at the move's epoch, and acknowledges a write
   within L-serve (A2.2); no other node claims the graph, and the destination acknowledges
   no write and answers no call of it.
2. **After the restart**, exactly one of two outcomes passes:
   - **kept:** the source still owns and holds the graph at the move's epoch, with no move
     left, and no node but the source answers a call of the graph;
   - **resumed:** the same pending request was carried out again, once: one new
     `move_start`, then the source's `move_commit`, then the destination's `move_takeover`
     at the move's epoch + 1, in that order, with no other claim, and the catalog names the
     destination as owner and claim holder with no move left. A call of the graph answered
     by the destination and read before its takeover fails (any answer by the destination,
     if it never took the graph over), as does a write acknowledged by the source and sent
     after its commit, and a call answered by the source whose first send came after the
     destination's takeover, reads included: the direct check that two nodes never serve
     at once (clients that reach the old owner after a move get 421 `graph_not_owned`,
     [cluster administration](https://github.com/knotrel/knotrel/blob/63019b96657435a70db8a283febd8c9e9ca4d017/docs/http-api.md#cluster-administration-cluster-mode-experimental)).

   In both, a claim or an answer by any other node fails. Anything else fails: a commit
   before the restart, two later moves, a second commit, a takeover without a commit, or a
   later move that ends without a commit (no fault is active by then, so it needs an
   explanation, not a pass). A move still open at the end is INCONCLUSIVE only when what
   was logged is the beginning of one correct sequence (a `move_start`, perhaps the
   source's commit) and nothing above failed.
3. **G1 and G2** apply to the whole run, on the final owner's copy.

Where the behaviour is described: the user documentation says that a move request stays
`pending` until the graph is on the destination and becomes `failed` when the move fails
([`move_request`](https://github.com/knotrel/knotrel/blob/63019b96657435a70db8a283febd8c9e9ca4d017/docs/http-api.md#cluster-administration-cluster-mode-experimental)),
and that after a begun move "the move ends on its own, moved or not". That a pending request
is carried out again when its destination returns after dying before it could mark the
request failed is stated only in the code
([`migration/requests.rs`](https://github.com/knotrel/knotrel/blob/63019b96657435a70db8a283febd8c9e9ca4d017/crates/knotrel-server/src/migration/requests.rs),
module comment), not in the user documentation. A3 does not ask for a product change in
1.8.0; whether the user documentation should say it is for the maintainer. Withdrawing the
request before the restart was considered and rejected: it would hide what an operator
sees.

### A3.2 G5: a call that runs out while its graph has no owner (approved)

Adds one case to A1.1. A call without an HTTP answer whose last attempt went to a **live**
node (a recorded node other than the one taken away; a call with no recorded node still
fails, as in A1.1) is also accepted, only if all of these hold:

- the scenario is F8, F9 or F11-S, where a graph has no owner from the loss of its node until
  an operator adopts it;
- the call ended at the client's deadline, not by a reset or a refusal;
- its interval meets the window (A1.1, A2.1) of the node taken away;
- that node was the graph's last owner and no other node had claimed the graph before the
  call ended, both read from the claim records (the applied ownership events of the node
  logs), never from the call's error text.

Everything else still fails. The G5 verdict lists these calls apart, by fault, last target,
owner and graph. F8 needs the case too: in an earlier development run of F8 (2026-12-24) a
read of a graph owned by the excluded node ran to the deadline through 268 `503` answers
and ended 21 s before the graph's adoption, as its claim records show. Earlier F9 runs had
such reads as well (171 and 186 `503` answers), but they predate the current claim records,
so their owner was not checked; F9 removes the owner the same way until an adoption.

### A3.3 Time (no change proposed)

A3 changes no window and no time. In the F11-S development run, 70 s passed from the kill to
the adoption: the two load segments that still send to the source are stopped one after the
other, and each stop waits for calls that run to the client's 30 s deadline (about 58 s
together); `assign-adoption` then took 10.4 s. Each further graph of the source needs its
own `assign-adoption`, about 10.5 s in that run. At the qualification profile (30 graphs, so
about 10 on the source), this is an estimate of about 2.5 to 3 minutes from the kill to the
last adoption, and of about 5.5 to 6 minutes per F11-S observation, at the limit of A2.3's
6 minutes; F11-D needs about 3 minutes. These are estimates from one smoke run, not results:
a development run at the qualification profile would measure them before the freeze.

### A3.4 The two recorded runs, judged again

Judged again from their recorded evidence (no new run) with the tools of this amendment's
pull request, before its approval; the original verdicts stay in their `gates.json`:

| Run (knotrel `63019b9`, seed 11, etcd 3.6.5) | Recorded | Judged again |
| --- | --- | --- |
| F11-S, G5 | FAIL (4 calls) | PASS: 4 calls listed apart (owner `n3`, last target `n1` or `n2`) |
| F11-D, G7 | FAIL | PASS, outcome *resumed*: abort 5.14 s, first write 0.86 s after it |

Judged again after the review changes of the same pull request (a recorded last target
required in A3.2; the unfinished-sequence, destination-answer and source-after-takeover
rules of A3.1), with the same result. That version of the driver did not record the
restart time; it was taken as the earliest
time the driver could start the process (kill + 15 s) and, separately, as the restarted
process's first log line (kill + 15.007 s), with the same result.


## 14. Clarifications of L7, L8 and L9 (2026-12-25, not separately approved)

The tools of L7, L8 and L9 (`TOOLS.md`) read those blocks as below. Like the clarifications
of A1.3, these were not put to the maintainer one by one; they are shown with the freeze
request, and the maintainer may change any of them before the freeze.

**L7**

- **etcd at 256 and 64.** The candidate's `scripts/etcd-layout2-check.sh` sets every member's
  `--max-txn-ops` from `KNOTREL_L2_MAX_TXN_OPS` (default 128), and one member's from
  `KNOTREL_L2_MAX_TXN_OPS_E<i>` (knotrel PR 474, test infrastructure, in the frozen commit).
  The member that `restore.sh` restores follows the cluster's value. The tool checks each
  member's flag with `docker inspect` and stops if one differs.
- **The refusal messages.** The deployment guide quoted none of them; knotrel PR 474 adds a
  table of what each refusal names. A refused start passes when the node exits by itself with a
  non-zero status within 60 s and its log names each item of that table for the case: the key
  id, `KNOTREL_CLUSTER_SIGNING_KEY_FILE` and the key's state, and for a key not registered also
  `admin/keys/<node>/<kid>` (the server is changing the advice for retired and revoked keys);
  `KNOTREL_CLUSTER_ETCD_AUTH=password` and the node's mode; the member's endpoint and
  `KNOTREL_CLUSTER_ETCD_MAX_TXN_OPS`. Recorded finding: before PR 474 the guide said only
  "each message names the setting or the operator step to fix".
- **"Provisioned"** means `cluster provision`, without starting the nodes: 41 at 128 (a
  `warning:` line exactly from the 33rd, the 42nd refused), 84 at 256 (a `warning:` line
  exactly from the 68th, 80 % of 84 by the guide, the 85th refused). A refusal passes with exit
  1 and the node limit in its text ("at most 41 nodes", "at most 84 nodes"). In addition, one node
  starts with 41 of 41 provisioned and must log the guide's warning at 80 % of the limit.
- **"A member at 64"** is one member, the two others at 128; the refusal must name that member.
  The operator writes on that cluster with `KNOTREL_CLUSTER_ETCD_MAX_TXN_OPS=64`, because every
  writing command first checks each member; the node starts at the default 128.
- **Retired and revoked keys.** The operator tool of 1.8.0 has no command to retire or revoke a
  key: the functions exist inside `knotrel-cluster` only, and the guides do not describe a key
  rotation or revocation (a product and documentation gap, reported to the release). So the key
  is registered by `provision --public-key`, then its record is set to `retired` or `revoked`
  **directly in etcd as root**, with the product's encoding (only the `state` field of the JSON
  record changes). Recorded as a deviation in `record.json`. "Not registered" is a node
  provisioned without `--public-key` and started with a new key.
  - *Note of 2026-12-26 (correction; the text above is kept as written on 2026-12-25).* The
    first two sentences no longer hold. Since knotrel PR 475 (ADR 0052) the operator tool has
    `list-keys`, `retire-key` and `revoke-key`, and `docs/cluster-operations.md` describes
    them. The L7 tool (knotrel-benchmarks PR 188) now reaches both states as the guide does: a
    second key registered, then `retire-key` or `revoke-key --yes` of the old one, and
    `list-keys` must list the old key in that state (a gate of its own). It writes nothing to
    etcd as root, and no deviation is recorded for this. Two limits remain, as the guide
    states them: a node signs with a new key only after a restart on that key, and
    `revoke-key` refuses until every holder of the node's graphs is confirmed by hand
    (`--confirm <graph>=<holder>`) or stopped. "Not registered" is unchanged.
- `KNOTREL_CLUSTER_ETCD_AUTH` "other than `password`" is tested with `transition` and `none`.
  `none` is read two ways, both recorded and judged. **The gate** starts the node without a
  password file, as an operator who runs without authentication would: within 60 s it must
  exit by itself, non-zero, and name `KNOTREL_CLUSTER_ETCD_AUTH` and `password`; a node that
  only retries is a FAIL, its log kept. **Also judged:** `none` with the password file left set,
  which the configuration refuses before any layout-2 check ("KNOTREL_CLUSTER_ETCD_PASSWORD_FILE
  requires KNOTREL_CLUSTER_ETCD_AUTH=password or transition"); it must exit and name the
  variable and `password`.

**L8**

- **Substitutions.** The guide's examples use example hosts, file paths, keys, ids and
  placeholders (`<digest>`, `<graph_id>`, `<new node>`, `$NODES`). They run with one declared
  table of substitutions, saved with the run (`substitutions.json`); everything else runs as
  written, through `bash -c`, with `knotrel-server` resolving to the binary under test. A
  placeholder left, an unknown variable, or an entry of the table never used stops the tool
  (exit 5): a guide that changed changes the table. An example that fails after only these
  substitutions is a finding about the guide, not something the tool adapts.
- **Every example** runs, including the upgrade procedures, which need a layout-1 cluster
  written by v1.7.0: they run on L6's setup (100 graphs).
- **"Against the L4 setup"** is read as one fresh cluster per procedure, with the L4 node
  settings, in document order: the commands section, adding a node, the upgrade, aborting,
  rolling back, and the lost node. Steps the guide gives in prose (starting nodes, creating a
  graph, the verified backup) are done by the tool and listed in `record.json`.
- **One terminal per procedure.** A variable an example sets (the upgrade's `NODES` in step 3)
  stays set for the later examples of the same procedure, as in the operator's terminal; each
  procedure starts with none.
- **"Values aside".** Every line name the guide shows must be printed, with the same value,
  except ids, keys, digests, counts, revisions, attempts and lease numbers
  (`VALUE_NAMES` in the tool). Extra lines are listed, not failed. The expected exit status is
  0 for every example, as none is shown failing. Commands that appear only in the prose are not
  run; `record.json` lists them.

**L6**

- **"Finished before the kill"** is decided from the command's own exit: it was interrupted
  only if it ended by `SIGKILL`. Found in the development runs of 25 December: the tool
  counted a kill it had sent after the command had already finished (finalize writes its three
  revisions faster than the tool read etcd), so two earlier `prepare` passes and one finalize
  run tested no interruption. The tool now runs the command in 2 ms slices, stopped between
  them, so etcd is read while the command cannot advance and the kill reaches a live process.
- **"To be repeated"**: at most 3 runs of the case, as for F11; try 1 uses the case's seed s,
  try n > 1 uses s × 10 + n − 1 (so seed 31 gives 31, 311, 312). A run
  that did not test its interruption still has its rerun judged (a wrong exit or state is a
  FAIL, never repeated away). With no run interrupted the case is INCONCLUSIVE. A command
  that neither finishes nor reaches its point within 600 s, stops included, is an
  infrastructure failure.
- **The six seeded kill points** (on etcd 3.6.5, 1,000 graphs) are six L6 runs, one interruption
  each, over the plan's five steps: `run` before the switch twice (two seeds, so two values of
  k), and `prepare`, `run` after the switch, `rollback` and `finalize` once each. `prepare` runs
  on the abort path, `rollback` on the rollback path, the other four on the finalize path. Each
  is killed at the plan's point ("during": the first write, or k writes in for `run` before
  the switch). The six seeds are named in the freeze request. Each may take up to 3 runs.
- **The point of a single-step command** (`prepare`, `rollback`, `finalize`) is its first write,
  as before. The tool can also kill it at its last write (`--kill-at last-write`): the same
  command runs uninterrupted on the restored member first, its writes are counted, and the kill
  lands once all of them are in etcd, so the operator never sees the answer. This is the case
  of the guide's "a lost answer", used in the development repeats after the finalize defect.
  The tool can also interrupt `abort` (`--interrupt abort`), which is not one of the plan's five
  interruption points: development only, shown with the freeze request as an optional sixth
  step for the maintainer to decide.
- **How the last-write kill and the two `run` points are placed.** The command reaches etcd
  through a TCP proxy on 127.0.0.1 that forwards every request but no answer once etcd's
  revision reaches the point; the command, alive and waiting for that answer, is killed 0.3 s
  later (inside its 5 s etcd request limit). The point comes from the same command run
  uninterrupted on the restored member first: its last write; for `run` after the switch, the
  write of `admin/layout`; for `run` before it, the seeded k, at most the write just before
  the switch. The run counts only with exit by `SIGKILL` and the revision still at the point
  once the command is gone; otherwise it is INCONCLUSIVE. Found on 26 December: stopping the
  command in slices raced its own exit right after the last write (`rollback` missed 3 times
  out of 3, `finalize` 2 out of 3). The first-write points keep the stepped kill.

**All drivers**

- A driver refuses to start etcd unless the host lock is held by it or by a parent process
  (the script that took it), and keeps the lock's owner record with the run. Found when a
  development run was started by hand without the lock on 25 December.

**L9**

- **"No other campaign process"**: any `knotrel-server`, `cargo`, `rustc`, `etcd`,
  `cluster-probe` or benchmark driver (`scripts/run_*.py`) process, or any running Docker
  container outside the window's own name prefixes, before or after the window. Only the run's
  own processes are left out, by process id (the script's own process and its parents, and any
  `--exclude-pid`), and they are listed. Stopped containers are listed apart and do not count.
- **Swap-outs** are the difference of `vm_stat`'s swap-out counter times the page size; above
  100 MB (decimal) the window is non-conforming. The script records the rest and judges
  nothing else.

## 15. Amendment A4 (2026-12-26)

**Status: approved by the maintainer on 2026-12-26**, in two steps.

1. **First question**, asked by the coordinator: "Approvi le tre modifiche al piano di prova
   della 1.8.0: il guasto in più con la regola di disponibilità, l'attesa tra un guasto e
   l'altro e la prima finestra divisa in due?" ("Do you approve the three changes to the
   1.8.0 test plan: the extra fault with the availability rule, the wait between one fault
   and the next, and the first window split in two?"). Answer: "approv", a yes to all three.
   Described with it: A4.1 about 6 min; A4.2 about 3 min, 8 at most; A4.3 W1a 55 and W1b
   25 min, the same total; 547 to 552 min of 570. That description of A4.3 counted the L1
   suites of one etcd version only, so A4.3's approval was not used (A4.3 below).
2. **Second question**, after the first development run of A4.1 failed the gate as first
   written (A4.1 below): "Approvi la regola di disponibilità corretta e i nuovi tempi delle
   finestre, con il limite totale a 10 ore e mezza?" ("Do you approve the corrected
   availability rule and the new window times, with the total cap at ten and a half
   hours?"). Answer: "ok, ma i 6 secondi sembrano arbitrari. se lo sono, andrebbe reso
   configurabile con un default." ("ok, but the 6 seconds look arbitrary. If they are, they
   should be made configurable with a default."). Described with it: a request already in
   flight may get one "retry later" within 6 s of the cut's start and must then succeed, or
   for a write end with an unknown outcome; anything else fails; the first run stays
   recorded as failed. W1a 65 and W1b 65 min, W2 55 min, cap 630 min. The 6 s is built from
   two declared parts, each a tool option with a default (A4.1).

Neither approval covers the freeze or any collection window. Times are estimates from
development runs, with their source; none is a result.

### A4.1 F3 and F7: a member that stops answering (approved)

Knotrel PR 478 (in the candidate) fixed a node that kept waiting on an etcd member that had
stopped answering until its lease ran out. F3 cuts each member off peers and clients
together, and no gate looks at availability while a member is cut: in both development
runs before PR 478, all three nodes lost their lease during the cut of e1 and F3 passed
every gate. F3 never cuts a member off its peers alone, the second case PR 478 fixes.

- **Added step (F3, in the same run, after the three whole cuts):** e1 cut off its peers
  only for 20 s (`partition.sh 1 peers`), twice: while e1 leads (`leader-move.sh 1` first),
  then while it follows (the leadership moved away first). Each cut is followed by the
  recovery wait of the whole cuts. The record names the leader when each peers-only cut
  began and each node's etcd member(s) when each cut began.
- **Added gate, `availability` (F3 and F7), per cut of one member:** from the start of the
  cut to 11.1 s after the reconnection (cut short where the next fault step, a leader move or
  another cut, begins), it fails for
  any `lease_lost` audit event, any `/ready` answer other than 200 (asked every 0.25 s), any
  `503 graph_owner_unavailable` and any final failure in the load, except the calls below.
- **Excused calls (the corrected rule, approved in the second step):** a call that got at
  most one `503 graph_owner_unavailable` and then ended with success, or for a write with an
  unknown outcome (G1 handles those), **within the limit of the cut's start**. The limit
  counts from the cut's start, not from the call's own send. Excused calls are listed in the
  verdict by cut, node, send time and wait. Why: a request whose etcd read uses the
  connection to the silent member waits for the etcd request timeout and is then refused with
  this "retry later" answer, which applied nothing; the deployment guide documents both.
- **The limit, and where its parts come from.** The limit is the sum of two driver options,
  never one written number. `--etcd-request-timeout-s`, default **5.0**: the candidate's
  etcd request timeout, `EtcdConfig::DEFAULT_REQUEST_TIMEOUT` in
  `crates/knotrel-cluster/src/etcd/mod.rs` (5 s at `0cac122`, read from the source as for
  A2.2); the server always uses it, no setting changes it, and the only override in the
  server's code is in a test. `--availability-allowance-s`, default **1.0**: a declared
  allowance, as in A2.2, for the client's retry and the time to read the answer. Both, and
  their sum, are recorded in `record.json` and in the verdict. Zero, negative or non-finite
  values are refused. **The qualification runs with the defaults:** a run with other values
  is recorded as non-conforming, so the limit cannot be tuned to a result.
- **Recorded, not judged:** in F3 and F7 each node also gets one graph read every 0.25 s
  (`GET /v1/graphs/{g}/stats` over the graphs in turn, allowed 10 s), with its wait, in
  `graph-reads.jsonl`. It shows how long requests sent during a cut wait; no gate judges it,
  and it is shown with the freeze request.
- **First development run (26 December, `0cac122`, F3 smoke, etcd 3.6.5, seed 1801):** FAIL
  under the gate as first written, which allowed no 503. In the cut of e1, the member all
  three nodes used, one call per node in flight sent 0.1 s into the cut got one 503 after
  5.1 s, and its retry answered 200. In the peers-only cut while e1 led, one read got the
  same answer after 1.45 s, when e2 won the election and etcd answered "leader changed". No
  lease was lost, `/ready` stayed 200, and no call failed in the end. That FAIL stays on
  record. Judged again from the kept files under the corrected rule: PASS, four calls
  excused.
- **Minutes:** about 1.5 min per F3 run (two cuts of 20 s and their recovery); 2 seeds × 2
  etcd versions = **+6 min**, in W3a and W4a.
- **Tools:** `run_l2q_l4.py` and `l2q_oracle.py` (TOOLS.md, "F3 and F7"). `Etcd.stop()`
  already removed the `<id>-peer` network before this amendment.

### A4.2 F3: the next cut waits until every member is heard (approved)

A member reconnected after a cut can stay unheard by its peers for up to about 25 s (Docker
drops the members' packets instead of closing their connections, and TCP retries only after
its backoff). The next cut, 10 s later, can then begin while the previous member is still
unheard, and only one of three members is heard: two members out, not one.

- **Change:** each later cut of F3, and the leader move before each peers-only cut, starts
  only once every member is heard (each answers a linearizable read and all three name one
  leader, the tools' `cluster_before`), checked every second, at most 60 s. Not heard within
  60 s: infrastructure failure (exit 1, repeated once, section 6). The first cut and F7 are
  unchanged.
- **How the gate treats a cut that began with a member not heard.** Such a cut is
  INCONCLUSIVE for the availability gate, never PASS and never FAIL (two members may then
  have been out, and losing a lease is then correct), and what happened in it is still
  listed. So is a cut with no record of whether every member was heard. With A4.2 only F3's
  first cut and F7's single cut can begin so: both are checked just before (F3 at the end of
  the warm-up), and an INCONCLUSIVE gate makes the run INCONCLUSIVE (section 6), which is
  repeated, never counted as a pass.
- **Minutes:** at most 2 waits per F3 run, 0 to about 25 s each, 60 s at the limit:
  **+3 min** in normal cases, **+8 min** at the limit, over 2 seeds × 2 versions, in W3a and
  W4a.

### A4.3 W1 split in two windows, one per etcd version (approved)

L1 runs 3 repetitions of each suite **per etcd version** (section 4). Since knotrel PR 478
the layout-2 suite waits after each reconnected member until all three members hear each
other. Measured: 13 layout-2 suites (10 on 3.6.5, 3 on 3.5.21), 732 to 786 s, median 749 s;
the smoke of 26 December, 772 s. A stall suite runs four test parts of 325 to 335 s in all
(41, 41, 51 and 201 s, four runs on 25 December), plus the cluster starts: about 6 min, not
the 5 planned. Per version: 3 × 12.5 to 13.1 + 3 × 6 = 55.5 to 57.3 min; both versions 111
to 115 min against W1's 80.

| Window | Content | etcd | Time |
| --- | --- | --- | --- |
| W1a | L1: 3 × layout-2 suite + 3 × stall suite | 3.6.5 | 65 min |
| W1b | L1: 3 × layout-2 suite + 3 × stall suite | 3.5.21 | 65 min |

Commands, as in section 4 with `<tag>` the window's version:

```bash
bash scripts/etcd-layout2-check.sh "$EV/L1/<tag>/run<i>" <tag> 24940    # i = 1, 2, 3
bash scripts/etcd-stall-check.sh   "$EV/L1/<tag>/stall<i>" <tag> 23940  # i = 1, 2, 3
```

The first approval's description of A4.3 (W1a 55 min of layout-2 suites, W1b 25 min of
stall suites, both versions, the same total) counted one version only; it was not used.

### A4.4 Windows and total (approved in the second step)

| Window | Before A4 | With A4 |
| --- | --- | --- |
| W1 / W1a + W1b | 80 min | 65 + 65 min |
| W2 | 70 min | 55 min |
| W3a, W4a | 55 min each | about 60 min each (A4.1 +3, A4.2 +1.5, at most +4) |
| Collection (section 7) | 538 min | **582 min**, 587 at A4.2's limit |
| Cap | 570 min | **630 min** (10.5 h) |

So 538 + 50 (W1) − 15 (W2) + 6 (A4.1) + 3 (A4.2) = 582 min, and 587 with A4.2's 8 min,
leaving 48 to 43 min for repetitions. Nine windows, none over 80 min.

**W2 from 70 to 55 min.** Development runs of 26 December on `d982ece`: L2, the 55 batches
of 2,000 seeds, 3 at a time, 997 s (16.6 min, the test binary built before); L3, 1,000
traces on etcd 3.6.5, 912 s (15.2 min, the replay alone; the cluster start comes on top),
just over section 7's 15 min. L3 on 3.5.21 was not run at 1,000 traces: 104 traces took 97 s
on 3.5.21 and 95 s on 3.6.5, so about 15.5 min. Together about 47.3 min, plus two cluster
starts. Section 7's L2 figure ("W1: 36 min") does not say how many batches ran at a time;
W2 runs L2 3 at a time, as measured (the ADR 0051 gate of 24 December ran 4 at a time: 61
batches in 19 min).

## 16. Amendment A5 (2026-12-26)

**Status: approved by the maintainer on 2026-12-26.** Question, asked by the coordinator:
"Approvi questa modifica al piano di prova della 1.8.0, cioè far capitare il cambio di leader
e l'isolamento di un server etcd mentre i grafi si stanno spostando?" ("Do you approve this
change to the 1.8.0 test plan, that is, making the leader change and the isolation of an etcd
server happen while the graphs are moving?"). Answer: "approvo la modifica" ("I approve the
change"). Described with it:
- the leader move starts as soon as a graph's move is accepted, not 2 s after the start;
- the member is cut as soon as a graph is seen moving, not at a fixed time;
- the second leader move goes to 10 s after the reconnection;
- if the records show that the fault did not fall during the moves, the run does not count
  and is repeated;
- no longer collection is expected, and the cap stays 630 min;
- about an hour of tool work and 12 minutes of runs;
- the margin is about 2 s, so some runs may need repeating.

The approval covers neither the freeze nor any collection window.

### A5.1 F7: the faults fall while the graphs move (approved)

Section 3 says F7 is "a move and a drain started, then F1 and F3 during them". No F7
development run before A5 had that. In all eight runs with readable audit events, from knotrel
`4c8fae8` to the merge build of 26 December, the move ended before the first leader move (2 s
after the start). The drain's graph moves (2 at the smoke profile, 10 at the full profile)
ended 6 to 11 s before the cut (+14 to +15 s). The run record at the cut, added on 26 December,
showed no graph moving. The records of those runs are kept unchanged.

- **Leader move during the move:** the first leader move starts as soon as the move request
  is accepted (`202`).
- **Cut during the drain:** after the drain is accepted, the catalog of the graphs the drained
  node owns is read every 0.25 s. The cut starts as soon as one of them, other than the
  scenario's own graph, has a move in progress, with the check of A4.2 just before it. If no
  move is seen within 30 s, the cut is made anyway, and the run does not count (below). The
  later steps move by the time waited.
  - *Clarification of 2026-12-26, not separately approved:* the record of what was still in
    progress (TOOLS.md, `in_progress`) is taken after the cut has started, not before. The
    approved text cuts the member as soon as a graph is seen moving. Reading 30 graphs for
    that record took about 0.5 s, and it is bookkeeping, not part of the check: the audit
    events prove the overlap. Nothing in how Knotrel is judged changes. The development runs
    made before this took the record before the cut and are kept as they are.
- **Second leader move:** 10 s after the reconnection, instead of at +12 s, which would now
  fall inside the cut. The drain ends 6 s after it, as it ended 6 s after the reconnection
  before.
- **Whether the faults fell during the moves** (verdict `faults applied`; this exact form is a
  clarification of 2026-12-26, not separately approved). From the nodes' audit events:
  - the first leader move started at or after the move's `202` and before the moved graph's
    `move_takeover`;
  - the cut started at or after the drain's first `move_start`, and the cut was in place (its
    hook ended) before the drain's last `move_takeover`. Any moment in between is either inside
    a graph move or in a gap that ends with the next `move_start`. So a graph move is in
    progress at some moment while the member is cut off, unless a gap outlasts the 20 s cut.
    A cut that begins in a short gap between two moves therefore counts. The drain moves
    graphs one at a time per destination, and the development runs showed gaps of 66 to
    102 ms between moves.

  If either condition fails, the verdict is INCONCLUSIVE, never PASS or FAIL, and the run is
  repeated under section 6.
  - *A FAIL stays a FAIL.* A run that misses the overlap is repeated only for that reason. A
    FAIL of any other gate in the same run stays a FAIL and is never repeated away: the run's
    verdict is its worst gate, FAIL over INCONCLUSIVE.
  - *If the repetition also misses the overlap:* section 6 allows one repetition, so F7 for
    that seed and etcd version ends INCONCLUSIVE. Section 6's PASS needs every gate met, so
    the qualification is then not complete, and the maintainer decides. There are four formal
    F7 runs (seeds 1801 and 1802 on both versions, D1), each with at most one repetition. The verdict also records, without judging them: the time from the
  cut to the drain's last `move_takeover`, the time at least one drain move was in progress
  while the member was cut off, and how many drain moves started or ended in that time.
- **Smoke profile:** it has only 2 drain moves within about 1 s, shorter than the time from
  seeing a move to the cut, so its F7 runs usually come out INCONCLUSIVE on `faults applied`.
  The smoke profile does not count as a check of the overlap; only the full profile does.
- **Minutes:** none. F7 keeps a 20 s cut. It now ends 16 s after the reconnection (6 s
  before A5), but its cut comes about 7 s earlier (after the drain's first move, about +6 s
  at the full profile, instead of +14 s), so it takes about as long as before. W3b and W4b and the 630-minute cap of A4.4 are unchanged.
- **Tools:** `run_l2q_l4.py` (`fault_plan`, `wait_for_moving`) and `l2q_oracle.py`
  (`f7_overlap`); TOOLS.md, "F7 (amendment A5)".

## 17. Amendment A6 (2026-12-27): two defects of the F11 driver, after the freeze

Approved by the maintainer on 2026-12-27, after window W3b and before any later window. It
changes the L4 driver only: the candidate, its binaries, the gates, the limits and the seeds
stay as frozen.

**What happened.** In W3b (etcd 3.6.5), F11-S with seed 1801 ended **FAIL**: G1 ("owner did
not answer") and G6 (no recovery within 30 s), both for graph
`g_fb874e41-bcc9-45bb-89e4-05d0db61f7ce`. The other 11 runs of the window passed. The night's
chain of windows stopped there, as agreed, so W4a, W4b, W5 and W6 have not run.

**Cause: two defects of the driver, `run_l2q_l4.py`.**

1. *A kill in the cutover was taken for a missed one.* The watch thread announced the cutover
   before it had recorded the kill. The main thread saw the announcement first, found no
   kill recorded, and skipped the read of the migration record 1 s after the kill. The try
   was judged "absent" and discarded, although the catalog polls show the record in
   `cutover` for the next 35 s.
2. *The next try did not wait for the first move to end.* The killed node was restarted. Its
   move ended without a commit, its request stayed `pending`, and the destination started the
   move again. The driver looked only at `move`, which is
   `null` between the two attempts, and began the second try there. It had listed the graphs
   of node n2 before n2 received the first graph, so when it lost n2 for good it had n2's ten
   other graphs adopted, and not that one. Nobody asked for its adoption, so it had no owner.

No sign of a defect of the candidate was found in this run. The first graph's last acknowledged write is at position
84583, and `n4` recovered its copy at position 84583. This is an explanation of the FAIL, not
a new verdict: the graph's answers were not checked against the oracle.

**What changes.**

- The cutover is announced after the kill is recorded.
- The next try waits until the graph has neither a move nor a `pending` request. If that
  takes more than 10 s, there is no next try, and the run ends INCONCLUSIVE, never PASS.
- The graphs to adopt are read from the catalog after the source is lost.

**Checked before the merge** with the frozen binaries (development runs, smoke profile, not
results): F11-S seeds 31 and 32 with the first try forced to count as missed, and F11-D seed
31, all PASS. In both F11-S runs the move that started again failed with "the migration
copy's directory already exists" and the graph stayed with its owner: a separate finding about
the candidate, reported to the maintainer. The driver waits correctly in that case too.

**What is run again.** The four F11 runs of W3b (F11-S and F11-D, seeds 1801 and 1802), under
new names, with the corrected driver. The first FAIL stays in the evidence and in the report.
A FAIL in a repeated run is a FAIL of the qualification and is not repeated. The other
scenarios do not use the changed code, and their results stand. Then the four remaining
windows run with the corrected driver, within the 630-minute cap of A4.4 (227 minutes used).

## 18. Amendment A7 (2026-12-27): a second candidate, with the fix of knotrel#489

Approved by the maintainer on 2026-12-27, before any further window. The question asked was
"Approvi l'opzione A, cioè bloccare la nuova versione con la correzione, registrare la modifica
nel piano di prova e rifare solo le misure che usano il codice cambiato, circa 5 ore e mezza,
quando mi dici che il Mac è libero?" ("Do you approve option A: freeze the new version with the
fix, record the change in the test plan, and repeat only the measurements that use the changed
code, about five and a half hours, when you tell me the Mac is free?"). Answer: "Approvo,
procedi" ("I approve, go ahead"). The alternative shown was to repeat every window, about eight
hours.

**Why.** Checking amendment A6 showed a defect of the first candidate, `d22e07a`: a move that
starts again after its source restarted could fail with "the migration copy's directory already
exists" ([knotrel#489](https://github.com/knotrel/knotrel/issues/489)). The graph stayed with
its owner and no data was lost. The maintainer chose to fix it in 1.8.0
([knotrel PR 491](https://github.com/knotrel/knotrel/pull/491)).

**The second candidate** is knotrel `1e0826f809859f90f3ae516744afa979a90949ac`. In the crates it
differs from `d22e07a` only in four files of `crates/knotrel-server`: `src/cluster.rs` and
`src/migration/destination.rs`, `requests.rs` and `requests_tests.rs`. The other crates and
`Cargo.lock` are identical (same Git trees and file hash, in the [freeze record of the second
candidate](FREEZE-2.json)). The rest of
the difference is documentation, examples and a CI step that runs them. The tools stay at
`be8410d` (amendment A6); the gates, limits, seeds, etcd images, v1.7.0 and `cluster-probe` do not
change.

**What stands and what runs again.** A result stands only if the code it ran is identical in the
two candidates.

| Block | First candidate | Second candidate |
| --- | --- | --- |
| L1, layout-2 suite of `knotrel-cluster` and stall suite (W1a, W1b) | **Stands**: these test binaries contain no code of `knotrel-server` | Not run again |
| L1, layout-2 suite of `knotrel-server` (17 tests; W1a, W1b) | Superseded | **Runs again**, 3 repetitions per etcd version (new window W1s) |
| L2 and L3 (W2) | **Stands**: `knotrel-cluster` only | Not run again |
| L4 on etcd 3.6.5 (W3a, W3b) | Superseded, kept in the evidence and in the report, the FAIL of F11-S 1801 included | **Runs again**, all 24 runs |
| L4 on etcd 3.5.21, L5, L6, L7, L8 (W4a, W4b, W5, W6) | Never run | **Runs** |

This departs from repeating everything after a code change. It is a judgement, not a
measurement: it rests on the identical sources of `knotrel-cluster`, and the report says so. The
four repeated F11 runs that amendment A6 planned are part of the new W3b and do not run apart.

**Windows**, in this order: W1s (40 min), W3a (60), W3b (60), W4a (60), W4b (60), W5 (80), W6
(75), after a reboot. W1s runs the second command of `etcd-layout2-check.sh` alone, on the members
that script starts, as L3 does. The cap stays 630 minutes and counts the windows that stand (W1a,
W1b and W2: 154 minutes) and every window of the second candidate; the superseded W3a and W3b
(74 minutes) are reported and not counted. The limits above add up to 435 minutes, which leaves 41
for repetitions. All other rules are unchanged: a FAIL stops the collection and is not repeated
away, and an INCONCLUSIVE L4 run is repeated once.

**Checked before the freeze** (development runs, smoke profile, not results), on builds of the
fix's branch: F11-S seeds 31, 32 and 33 with the first try forced to count as missed, and F11-D
seed 31, all PASS on etcd 3.6.5, and no move request failed.
