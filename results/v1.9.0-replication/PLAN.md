# v1.9.0 graph replication: measurement plan

**Status: PROPOSED, 2026-12-30.** Not approved and not frozen: nothing has been
measured. For [knotrel#162](https://github.com/knotrel/knotrel/issues/162). The
maintainer approves the plan, then the freeze.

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
- **G3:** for C10, the upper end of the interval of the ratio of median latencies is at
  most 1.05.

The other cells have no threshold: there is no earlier version to compare them with. They
are published as they are, with their limits. A failed or inconclusive cell is reported
as such.

## 6. Where

**Proposed: the Linux server rented for the 1.9.0 campaign**
([#181](https://github.com/knotrel/knotrel-benchmarks/issues/181)), three nodes on
separate groups of cores and, if the server has them, separate drives.

On one machine the nodes share the drive and the loopback network. The network delay of
a real cluster is missing, and copies compete for the same drive. To show what the network
adds, C1 for `sync-1` is repeated with 0.5 ms and 2 ms of added delay (`tc netem`).
Results are never presented as those of three separate machines.

If no server is rented, the plan can run on the Mac used so far, without the added delay.
The report then says so next to each number.

## 7. To do before the freeze

- A driver for C1 to C9. `tools/cluster-probe` follows owner hints and generates the
  load, but does not set replication, promote or read lag.
- A dry run of an hour, not used as a result, to fix the three rates of C1 and to
  estimate the total time and disk space.
- Record commits, binary hashes, seeds, etcd image digests, settings and the host. The
  driver, the seeds and the raw data are published, so that others can repeat every number.

## 8. Decisions for the maintainer

1. The rented server or the Mac.
2. The 5 % limit of G3.
3. The approval of this plan, and later of the freeze.
