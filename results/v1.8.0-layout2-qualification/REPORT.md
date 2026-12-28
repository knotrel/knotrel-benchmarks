# v1.8.0 control-plane layout 2: qualification report

**Result: PASS.** Every gate of the plan passed on the second candidate, knotrel
`1e0826f809859f90f3ae516744afa979a90949ac`, on etcd 3.6.5 and 3.5.21. The first candidate,
`d22e07a`, failed one run. That failure came from the test driver; while explaining it we found a
real defect of Knotrel ([knotrel#489](https://github.com/knotrel/knotrel/issues/489)), which the
second candidate fixes. Both are [reported below](#the-first-candidate-and-its-failure).

This is a **correctness** qualification of an experimental feature, not a performance one. It ran on
**one Apple M3 Mac** (8 cores, 16 GB, macOS), with the etcd members in Docker and every node on the
same machine. Nothing was measured on Linux or over a real network. Plan: [PLAN.md](PLAN.md), with
amendments A1 to A7. Freeze: [FREEZE-2.json](FREEZE-2.json). Decisions: [DECISION.md](DECISION.md).

## Outcome

| Block | What it checks | Candidate | Result |
| --- | --- | --- | --- |
| L1 | etcd test suites of knotrel, 3 repetitions per etcd version | second for the server suite, first for the others | PASS, every test in every repetition |
| L2 | Protocol model: 55 batches of random histories | first (stands) | PASS, 0 violations |
| L3 | 80 707 model transactions replayed on each etcd version | first (stands) | PASS, every outcome corresponds |
| L4 | Three-node cluster under load, 12 fault scenarios | second | PASS, 48 of 48 runs |
| L5 | What a stolen node's etcd credentials can do | second | PASS on both versions, 6 of 6 attacks refused |
| L6 | Upgrade from layout 1 written by v1.7.0 | second | PASS, 11 of 11 runs, up to 10 000 graphs |
| L7 | Node limit and refused settings (etcd 3.6.5) | second | PASS, 16 of 16 checks |
| L8 | Commands of the operator guide (etcd 3.6.5) | second | PASS, 37 of 37 |
| L9 | Host checks around each window | both | conforming in every window |

**Why results of the first candidate stand.** L2, L3 and the `knotrel-cluster` suites run no code of
`knotrel-server`, the only crate the fix changed. The other crates and `Cargo.lock` are identical in
the two candidates ([FREEZE-2.json](FREEZE-2.json)). This is a judgement from identical sources, not
a new measurement.

## Faults under load (L4)

Each run has three nodes, 30 durable graphs of 10 000 nodes, and 8 clients sending 90 % reads and
10 % writes. Each scenario ran with 2 seeds on each etcd version. After each run, an independent
check compares every graph with all its acknowledged writes.

| | Fault | Runs | Acknowledged writes | 503 answers | Longest time a graph had no owner |
| --- | --- | --- | ---: | ---: | --- |
| F1 | etcd leader moved 5 times | 4 of 4 PASS | 217 794 | 0 | 0 |
| F2 | etcd leader killed | 4 of 4 PASS | 174 692 | 0 | 0 |
| F3 | one etcd member cut off, each in turn | 4 of 4 PASS | 392 029 | 0 | 0 |
| F4 | etcd leader paused 6 s | 4 of 4 PASS | 175 527 | 0 | 0 |
| F5 | node killed and restarted | 4 of 4 PASS | 155 058 | 1 392 | 1.3–1.9 s |
| F6 | node paused 15 s | 4 of 4 PASS | 163 660 | 958 | 7.0–8.9 s |
| F7 | moves and a drain while etcd changes leader and loses a member | 4 of 4 PASS | 133 449 | 67 | 0.4–2.5 s |
| F8 | node excluded, its 10 graphs adopted | 4 of 4 PASS | 170 337 | 8 812 | 134.5–136.9 s |
| F9 | two operators assign the same graph | 4 of 4 PASS | 145 501 | 6 000 | 123.9–125.7 s |
| F10 | bulk imports cut by a kill, a pause or an exclusion | 4 of 4 PASS | 325 936 | 4 245 | 1.9–2.7 s |
| F11-S | source node lost during the cutover of a move | 4 of 4 PASS | 129 318 | 11 764 | 155.6–156.9 s |
| F11-D | destination node lost during the cutover of a move | 4 of 4 PASS | 137 368 | 1 863 | 6.1–7.2 s |

- **No acknowledged write was lost**: 2 320 669 writes in 48 runs. 11 writes ended with an
  unknown outcome for the client; 8 of them had been applied and 3 had not. Both are allowed.
- **No graph had two writers**, and no ownership epoch went back.
- **Every graph answered again** within 30 s of the end of each run's faults.
- **Only allowed answers.** Of 22 789 423 calls, 118 did not succeed before the client's 30 s
  deadline, all in F8, F9 and F11-S, where graphs stay without an owner until the operator acts.
  Listed apart, as amendment A1 asks: 24 calls ended without an HTTP answer, and 7 answers
  were `commit_unconfirmed`. No other answer was seen.
- **Exclusion takes 10.2 s** in all four F8 runs, until the command reports `excluded: complete`. The
  node stops being ready at the same moment.

**How to read the last column.** It comes from catalog polls every 100 ms. In F8, F9 and F11-S it
is mostly the operator's procedure, not recovery time. The driver waits first, then adopts the
graphs one by one. Each `assign-adoption` waits about 10 s for the lost node, even if that node is
already excluded, so ten graphs take about 100 s. In the other scenarios nobody intervenes, and the
values are the time the cluster took by itself.

**The disk had two speeds.** In 10 of the 48 runs, writes were about twice as slow
(median 11.8–12.0 ms, against 5.1–6.0 ms in the others) before any fault was injected. They
fall in two stretches of the night, on both etcd versions, and the first candidate shows the same in
three of its runs. We attribute it to the
host's disk and did not look for the cause. It lowers the number of writes in those runs, and no gate
depends on it. Do not compare write counts between scenarios or candidates.

## Stolen credentials (L5)

With the etcd user, password and certificate of node `n1`, six attacks were tried: writing under
another node's keys, writing under the operator's keys, hiding such a write in a branch that does not
run, ending another node's lease, deleting another graph's catalog key, and registering a signing key.
etcd refused all six with `permission denied` on both versions, and the state did not change.

Two known limits were confirmed, as the threat model says: `n1` can keep another node's lease alive,
and can bind its own key to that lease, so that a graceful stop of the other node falls back to the
lease's expiry.

## Upgrade from layout 1 (L6)

Data written by v1.7.0, upgraded with the operator commands. In six runs the command was killed at a
seeded point and run again.

| etcd | Graphs | Path | Interrupted at | Seed | Gates | Result |
| --- | ---: | --- | --- | --- | ---: | --- |
| 3.6.5 | 1 000 | prepare, then abort | — | — | 8 | PASS |
| 3.6.5 | 1 000 | upgrade, then finalize | — | — | 10 | PASS |
| 3.6.5 | 1 000 | upgrade, then rollback | — | — | 8 | PASS |
| 3.6.5 | 10 000 | upgrade, then finalize | — | — | 10 | PASS |
| 3.6.5 | 1 000 | upgrade, then finalize | `run`, before the switch | 6101 | 11 | PASS |
| 3.6.5 | 1 000 | upgrade, then finalize | `run`, before the switch | 6102 | 11 | PASS |
| 3.6.5 | 1 000 | prepare, then abort | `prepare` | 6103 | 9 | PASS |
| 3.6.5 | 1 000 | upgrade, then finalize | `run`, after the switch | 6104 | 12 | PASS |
| 3.6.5 | 1 000 | upgrade, then rollback | `rollback` | 6105 | 9 | PASS |
| 3.6.5 | 1 000 | upgrade, then finalize | `finalize` | 6106 | 11 | PASS |
| 3.5.21 | 1 000 | upgrade, then finalize | — | — | 10 | PASS |

With 10 000 graphs, `prepare` took 0.7 s and `run` 11.4 s, 10.1 s of which is a fixed wait. These
times are descriptive. All nodes are stopped during these steps.

## The first candidate and its failure

Windows W1a, W1b, W2 and W3a passed on `d22e07a`. In W3b, 11 of 12 runs passed and **one failed**:
F11-S with seed 1801, gates G1 and G6. One graph had no owner at the end, so its writes could not be
checked. The collection stopped there.

- **Cause of the failure:** two defects of the test driver (plan, section 17). The driver lost a node
  for good while one of its graphs was still to be moved, and never asked for that graph's adoption.
- **The defect of Knotrel found on the way (#489):** a move that started again after its source
  restarted could fail with "the migration copy's directory already exists". The graph stayed with its
  owner and no data was lost.
- **What followed:** the fix ([knotrel PR 491](https://github.com/knotrel/knotrel/pull/491)), a second
  candidate, and amendment A7, approved before any further window. All 24 runs of L4 on etcd 3.6.5
  were run again, not only the failed one. F11-S with seed 1801 passes on both etcd versions.

**The qualification did not run the path of #489 again.** It needs a kill that misses the cutover, and
all eight F11 kills landed at the first try. That path was checked by unit tests, which fail without
the fix, and by three development runs with a forced second try. Those are not results of this
qualification.

## Windows

| Window | Content | Observations | Duration | Swap written | Result |
| --- | --- | ---: | ---: | ---: | --- |
| W1s | L1, server suite | 6 | 27.7 min | 0 MB | PASS |
| W3a | L4, etcd 3.6.5: F1–F5, F10 | 12 | 33.5 min | 0 MB | PASS |
| W3b | L4, etcd 3.6.5: F6–F9, F11 | 12 | 39.4 min | 0 MB | PASS |
| W4a | L4, etcd 3.5.21: F1–F5, F10 | 12 | 33.5 min | 0 MB | PASS |
| W4b | L4, etcd 3.5.21: F6–F9, F11 | 12 | 39.4 min | 7 MB | PASS |
| W5 | L6 | 11 | 43.0 min | 0 MB | PASS |
| W6 | L5, L7, L8 | 4 | 5.0 min | 0 MB | PASS |

- **Order and time:** 2026-12-27 22:28 to 2026-12-28 02:18 UTC, after a reboot. Collection took
  376.6 minutes in all, first candidate's standing windows included, within the cap of 630.
- **One interruption.** The chain stopped before W5, because its start check found 29 GB free and the
  plan asks for 30. W5 had not begun. Regenerable build output was removed and W5 started two
  minutes later. No observation was repeated, in any window.
- **No repetition and no inconclusive run.**

## Limits

- One Mac, with all nodes and etcd members on it. No Linux host, no real network, no second disk.
- Two seeds per scenario and etcd version. The runs show no violation; they do not prove there is none.
- L7 and L8 ran on etcd 3.6.5 only, as planned.
- Performance is not covered. It is planned for 1.9.0.

## Reproduce

Each run is defined by the candidate commit, the tools commit
(`be8410d3284f2aa4acb2406a862311db541dae4e`), the etcd image digests and the seed, all in
[FREEZE-2.json](FREEZE-2.json) and [SEEDS.txt](SEEDS.txt). The commands are in [TOOLS.md](TOOLS.md).
Fault times and targets follow from the seed; write counts and times vary from run to run.

[`analysis/analysis.json`](analysis/analysis.json) holds the values of this page, computed from the raw
evidence by `python3 scripts/analyze_l2q.py EVIDENCE_DIR --first FIRST_EVIDENCE_DIR --out analysis.json`.
Evidence outside this repository's parent directory needs `LIFECYCLE_QUALIFICATION_ROOTS`.
The raw evidence is on the qualification host. The SHA-256 of every file is in
[`analysis/evidence-second-candidate.sha256`](analysis/evidence-second-candidate.sha256) and
[`analysis/evidence-first-candidate.sha256`](analysis/evidence-first-candidate.sha256).
