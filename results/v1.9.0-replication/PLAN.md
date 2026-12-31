# v1.9.0 graph replication: measurement plan

**Status: FROZEN on 2026-12-31, before the first formal run** (section 10). The maintainer
approved the plan on 2026-12-30, with the measurements on the Mac and the 5 % limit of G3,
and on 2026-12-31 told the formal measurements to follow the dry run without another
approval. For [knotrel#162](https://github.com/knotrel/knotrel/issues/162).

Knotrel 1.9.0 can keep copies of a durable graph on other nodes of a cluster. This
plan says how to measure what the copies cost and how long the graph is away when an
operator replaces its owner. The cells come from the design records of the product
(knotrel ADRs 0038, 0039, 0041 and 0042).

## 1. Questions

1. How much slower are writes with replicas, at each acknowledgement level?
2. What do replicas cost in memory, disk, CPU and network?
3. How long do writes stop when an operator promotes a replica or moves the graph?
4. Is any acknowledged write lost? At `in_sync` the answer must be no.
5. Is a graph without replicas as fast in 1.9.0 as in 1.8.0?

**Out of scope:** automatic failover (planned for 1.10.0), reads from replicas (not in
1.9.0), and any comparison with another database.

## 2. Configurations

| Name | `replicas` | `ack` |
| --- | --- | --- |
| `none` | 0 | – |
| `leader-1` | 1 | `leader` |
| `sync-1` | 1 | `in_sync`, `min_in_sync` 2 |
| `sync-2` | 2 | `in_sync`, `min_in_sync` 2 |

All of them run on the same cluster of three nodes with three etcd members, control-plane
layout 2, etcd authentication and internal mutual TLS, so that only replication differs.

Graphs: two sizes, 100,000 and 1,000,000 nodes, average degree 4, generated from a
recorded seed. Engine: `compact-bfs`, the default.

## 3. Cells

| Cell | What is measured | Reported |
| --- | --- | --- |
| C1 write latency | single writes and batches of 64, at three fixed rates and closed loop with 1 and 16 clients | median, p99, throughput |
| C2 reads during writes | `connected` at a fixed rate while C1's middle rate runs | median, p99 |
| C3 lag | position of each replica against the owner's, every 100 ms during C1 | median, p99, maximum, in records and ms |
| C4 first copy | time from the `PATCH` until the replicas are in sync, and C1's middle rate meanwhile | time, MB/s, write p99 |
| C5 memory and disk | accounted bytes, resident memory and data directory of each node after C1 | bytes for each replica |
| C6 CPU and network | CPU seconds of each node and bytes on the internal links during C1's middle rate | for each committed write |
| C7 promotion | owner killed with `SIGKILL`; time from the promotion request to the first acknowledged write, once the lease has ended | median, p99 |
| C8 planned move | time without writes while the graph moves to a replica | median, p99; next to the move of `none` |
| C9 drained node | time until every replica of a drained node is in sync elsewhere, 100 graphs | time |
| C10 against 1.8.0 | C1 for `none` in single-node mode, 1.8.0 and 1.9.0 in alternating pairs | ratio with its 95 % interval |

C1, C2, C6 and C10: 10 independent runs for each configuration and size, each with a new
process and data directory. The order of the configurations is drawn from the seed within
each block of runs. C7 and C8: 30 repetitions. C4 and C9: 5.

Intervals are 95 % bootstrap intervals over runs, never over single requests.

## 4. Correctness

- **Faults.** knotrel's `replication_faults` tests, with real processes and a real etcd:
  50 rounds of each schedule on etcd 3.5.21 and on 3.6.5. Each checks the clients' whole
  history.
- **Loss at a forced promotion.** During C7, each acknowledged write is looked up after
  the promotion. For `leader-1`, the number missing is reported next to the number that
  the old owner reports.

## 5. Criteria

Declared now, before any measurement:

- **G1:** no acknowledged write is lost in `sync-1` and `sync-2`, and every history of
  section 4 is accepted. One failure blocks the release until it is explained.
- **G2:** in `leader-1`, the measured loss equals the reported one in every repetition.
  Reworded in section 9 before the freeze.
- **G3:** for C10, the upper end of the interval of the ratio of median latencies is at
  most 1.05. Section 9 says which ratio.

The other cells have no threshold: there is no earlier version to compare them with. They
are published as they are, with their limits. A failed or inconclusive cell is reported
as such.

## 6. Where

**On the Mac used so far**, as the maintainer decided on 2026-12-30: Apple M3 (4
performance and 4 efficiency cores), 16 GB of memory, one internal drive, macOS 26.5.2.
Nothing else runs during a measurement.

The three nodes, the three etcd members and the load generator share this machine. The
report repeats these limits next to the results:

- **Shared cores.** With replicas, three nodes work on eight cores, and macOS cannot
  reserve cores for a process. Three machines would have more processor for each node.
- **One drive.** The copies of a write are synced on the same drive, so they compete.
  Three machines would each have their own.
- **No network.** The nodes talk over loopback, so the delay of a real network is missing.
- **macOS only.** Nothing is measured on Linux.

The numbers therefore compare configurations on one machine. They do not predict the
latency of a cluster of three, and are never presented as such. Memory, disk use, bytes
sent for each write and the checks of section 4 do not depend on the drive being shared.

A cell in which the load generator sends late is reported without a result, as in earlier
campaigns.

## 7. To do before the freeze

- The driver for C1 to C10: `scripts/run_v190r.py`, with its analysis in
  `scripts/analyze_v190r.py`. Written and tried on small runs, which are not results.
- A dry run of an hour, not used as a result, to fix the three rates of C1 and to
  estimate the total time, memory and disk space. If the larger graph does not fit with
  two replicas, its size is changed before the freeze, for every configuration.
- Record commits, binary hashes, seeds, etcd image digests, settings and the host. The
  driver, the seeds and the raw data are published, so that others can repeat every number.

## 8. Decisions for the maintainer

1. The machine: decided on 2026-12-30, the Mac. No server is rented.
2. The 5 % limit of G3: approved on 2026-12-30.
3. This plan: approved on 2026-12-30.
4. The freeze: section 10.

## 9. Details added before the freeze

Found while writing and trying the driver. Two change the wording of a criterion of
section 5. The maintainer was told of both before the dry run:

- **G2.** The old owner reports the writes that *may* have been acknowledged. That includes
  writes that it had on disk and had not answered yet when it was killed, which the clients
  do not count as lost. So the two numbers cannot be equal. So the number reported must be
  at least the measured loss, and at most the measured loss plus the writes without an
  answer at the kill (4, one for each client).
- **G3.** C1 has ten loads, and testing each against 5 % would fail by chance. So each
  pair of runs gives one ratio for each graph size, the geometric mean of the ratios of the
  median latencies of its loads. G3 judges the interval of the median of these ratios. The
  ratio of each load is published too.

The others complete the plan:

- **Lateness.** A load has no result if the 99th percentile of the delay with which the
  generator sends is over 5 ms. A value needs at least 8 of 10 runs. The latency of a request
  counts from the moment it was due if its client was still busy, and leaves out the time
  that the generator takes to wake up.
- **C7 at `sync-1`.** After the promotion one copy is left, and writes need two. The old owner
  therefore starts again right after the promotion. In the other configurations it stays away
  until the first write.
- **C7 at `leader-1`.** In every second repetition the replica is paused for 0.2 s before the
  kill, so that there is something to lose.
- **C7 and C8.** With 30 repetitions the 99th percentile is the largest value.
- **C3 in time.** Positions are read every 100 ms, so a shorter lag shows as 0.
- **C9.** All graphs belong to one node, and the drained node is the one with the most replicas.

## 10. Freeze

**What the dry run found.** It ran on 2026-12-31 with `settings-dry.json`, on knotrel
`f042d28`, and its numbers are not results. It found two defects of the product: reading a
few records of the log went through its whole segment, so a replicated write cost more the
longer the log was; and at level `leader` a replica joined the in-sync set only by chance
while clients wrote. Both were fixed before the freeze
([knotrel#536](https://github.com/knotrel/knotrel/pull/536)), and the fixed build was tried
again. The driver also needed a higher quota of graphs for C9.

**What is measured.**

| | |
| --- | --- |
| knotrel 1.9.0 candidate | commit `a3c92f6fb683d85e2f57268dd53b70b9a291f956`, `cargo build --release --locked`, SHA-256 `106f2503e9dec0b55a5e88203f5df59c5aa87b35c387071b7e8eff73c40ad0d2` |
| knotrel 1.8.0 | commit `5975a8752c849f2dd444afd3834152a71073897e` (tag `v1.8.0`), same command, SHA-256 `4af2f8c1c45d37f6ec978954d845139604018a56dd67fab3eab914d143e48a9c` |
| `cluster-probe` | `tools/cluster-probe` of this repository, SHA-256 `0e8745476eb3ae250da13d0ab46ff129b9c7fe7dde17bbac2be3babf22a71963` |
| Rust | 1.100.0 (`0ef1bc386`) |
| etcd 3.6.5 | `sha256:042ef9c02799eb9303abf1aa99b09f09d94b8ee3ba0c2dd3f42dc4e1d3dce534` |
| etcd 3.5.21 (section 4 only) | `sha256:fd158fbe55240e252947bbd2e8dddc217997ff43978071fac2bd202b6ad15c03` |
| Settings and seed | `settings.json`, seed 162190, SHA-256 `a19140693a153e4bc1d7cec6191a2ab2b78ff40176ee84853c09ec3bc883b71e` |
| Host | that of section 6, macOS 26.5.2 (25F84), on mains power; Docker Desktop runs only the etcd members |

The candidate's version still reads 1.8.0, because the version changes with the release.

**Loads.** 10 s after 2 s of warm-up, 16 clients. Single writes at 50, 200 and 500 calls/s,
batches at 20, 100 and 300. In the trials of the fixed build the slowest configuration
reached 1,007 single writes/s and 857 batches/s with 16 clients, so the highest rates are
at most half of what it can do.

**Commands.** From the root of this repository, with the programs above:

```sh
python3 scripts/run_v190r.py --settings results/v1.9.0-replication/settings.json \
    --server-bin knotrel-server-1.9.0 --baseline-bin knotrel-server-1.8.0 \
    --cluster-probe-bin cluster-probe --knotrel-dir KNOTREL_CHECKOUT --out EVIDENCE
python3 scripts/analyze_v190r.py EVIDENCE
```

Section 4, in the knotrel checkout, once for each version of etcd:

```sh
KNOTREL_L2_KEEP=1 bash scripts/etcd-layout2-check.sh DIRECTORY v3.6.5 24960 > l2.env
source l2.env
TEST_REPLICATION_ROUNDS=50 cargo test -p knotrel-server --locked --features test-support \
    --test replication_faults -- --ignored --test-threads=1 --nocapture
```

**A run is repeated** only if it could not be set up or driven, at most twice, as the
driver does by itself. A failed check is a result. Anything else that changes after this
point is written here with its date.

**Changes after the freeze**

- **2026-12-31, section 4: one process for each test.** The first run of the command above stopped
  being valid in its eighth schedule, on both versions of etcd. The proxies of `replication_faults`
  leave threads behind in every round, and after about 330 rounds the test process reached the macOS
  limit of 4,096 threads. The proxies then died and the remaining schedules could not be driven. The
  seven schedules that had ended before count. The other four were run again from their first
  round, each in a process of its own, with the same program. The logs of both runs are kept.
- **2026-12-31, section 4: two tests that ignore `TEST_REPLICATION_ROUNDS`.**
  `at_level_leader_the_reported_loss_is_the_measured_one` and
  `a_creation_with_replicas_is_all_or_nothing` do one round, the second with six kills. Each is
  repeated until it has 50 rounds on each version of etcd, so that the eleven schedules have
  1,100 valid rounds. A round counts only if its test passed.
- **2026-12-31, section 4: the test program.** Both defects are corrected in
  [knotrel#538](https://github.com/knotrel/knotrel/pull/538), which changes test code only. The rounds
  of this campaign ran with the program of the candidate, not with the corrected one.
- **2026-12-31, section 4: two more defects of the test program, found after the freeze** in the
  continuous integration of knotrel, not in this campaign's rounds. A node could lose its internal
  port to another process before it listened on it, and a promotion that was done but answered
  `request_timeout` was asked for again until the test gave up. Both can only make a round fail, and
  a failed round does not count. They are corrected in
  [knotrel#540](https://github.com/knotrel/knotrel/pull/540), which changes test code only.
