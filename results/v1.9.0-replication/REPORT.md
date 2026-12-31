# v1.9.0 graph replication: report

**Result: the three criteria are met.** The 1,100 rounds of the fault tests passed too. The campaign
also led to corrections made after the measurements: they are listed [apart](#after-the-measurements),
and no number here comes from a corrected build unless it says so.

| Criterion | Result |
| --- | --- |
| G1: no acknowledged write lost at `in_sync`, every fault history accepted | met: 0 of 55,301 lost over 120 forced promotions; 1,100 of 1,100 fault rounds passed |
| G2: at `leader`, the reported loss covers the real one, within 4 writes | met in 60 of 60 promotions |
| G3: without replicas, 1.9.0 is at most 5 % slower than 1.8.0 | met: ratio 0.995 [0.941, 1.04] with 100,000 nodes, 1.00 [0.977, 1.02] with 1,000,000 |

Candidate: knotrel `a3c92f6fb683d85e2f57268dd53b70b9a291f956`, measured on 2026-12-31 on etcd
3.6.5. Plan, frozen before the first run: [PLAN.md](PLAN.md).

## Read this first

Everything ran on **one Apple M3 Mac** (8 cores, 16 GB, macOS): the three nodes, the three etcd
members and the load generator. So the nodes compete for the same cores, the copies of a write are
synced on the same drive, and no real network is crossed. **These numbers compare configurations on
one machine. They do not predict the latency of a cluster of three machines.** Nothing was measured
on Linux.

Values are medians of 10 independent runs unless stated otherwise. In each cell the first value is
for a graph of 100,000 nodes, the second for one of 1,000,000, both of degree 4. The 95 % intervals
of every value are in [analysis/tables.md](analysis/tables.md).

## What replicas cost

Single writes, one client, and the most that 16 clients reach:

| Configuration | Median, ms | p99, ms | Single writes/s, 16 clients | Batches of 64/s, 16 clients |
| --- | ---: | ---: | ---: | ---: |
| no replicas | 3.07 / 3.05 | 4.43 / 4.45 | 2361 / 2349 | 1934 / 1883 |
| one replica, `leader` | 3.97 / 3.95 | 6.96 / 6.97 | 1772 / 1787 | 1319 / 1307 |
| one replica, `in_sync` | 6.46 / 7.00 | 10.1 / 10.9 | 1109 / 1132 | 1015 / 1004 |
| two replicas, `in_sync` | 7.63 / 8.23 | 13.7 / 15.0 | 957 / 930 | 810 / 794 |

At `in_sync` a write waits until a replica has it on disk too: here its median is a little over
twice that of a graph without replicas with one replica, and 2.5 to 2.7 times with two.

At a fixed 500 single writes/s:

| Configuration | Median, ms | p99, ms |
| --- | ---: | ---: |
| no replicas | 4.50 / 4.21 | 7.88 / 7.94 |
| one replica, `leader` | 6.49 / 6.46 | 12.4 / 12.3 |
| one replica, `in_sync` | 10.8 / 9.45 | 25.6 / 26.1 |
| two replicas, `in_sync` | 11.6 / 12.1 | 26.8 / 28.0 |

At `in_sync`, the p99 at the fixed rates is about twice that of one client writing without pause,
even at 50 writes/s (19 to 23 ms). We did not look for the cause.

**Reads.** The owner answers `connected` with a median of 0.36 / 0.51 ms without replicas and at most
0.41 / 0.55 ms with them, while 200 writes/s run. The p99 grows from 1.75 / 2.05 ms to 5.09 / 4.65 ms
with two replicas.

**Resources for each write**, 16 clients, all three nodes together:

| Configuration | CPU, ms | Written to disk, bytes | Between nodes, bytes |
| --- | ---: | ---: | ---: |
| no replicas | 0.18 / 0.18 | 2206 / 2195 | 0 |
| one replica, `leader` | 0.29 / 0.29 | 3453 / 3434 | 177 / 178 |
| one replica, `in_sync` | 0.39 / 0.39 | 4365 / 4351 | 285 / 287 |
| two replicas, `in_sync` | 0.59 / 0.60 | 6565 / 6556 | 573 / 575 |

**Memory.** A replica accounts for as much graph memory as the owner: 16 MB and 118 MB. Its log and
checkpoints on disk are as large as the owner's too.

**Lag.** At `in_sync` a replica was at most 8 single writes behind in the median run, and at `leader`
at most 73, with 16 clients. In time, every sample was caught up by the next one, so the lag was
**under the sampling period of 100 ms**: the zeros in the tables mean that, not zero.

## First copy

| Configuration | Time until in sync, ms | Copy, MB/s |
| --- | ---: | ---: |
| one replica, `leader` | 329 / 1333 | 13.5 / 32.4 |
| one replica, `in_sync` | 309 / 1126 | 14.4 / 38.3 |
| two replicas, `in_sync` | 526 / 1375 | 17.0 / 62.8 |

Medians of 5 copies, with writes going on. At `in_sync` the graph **refuses writes until the first copy
is ready** (503 `replication_unavailable`, nothing applied). At `leader` no write was refused. A graph
that must not stop can start at `leader` or be created with its replicas.

## Replacing and moving the owner

**Forced promotion.** The owner is killed with `SIGKILL`; 30 repetitions for each row and size.

| Configuration | From the request to the first write, ms | p99, ms | From the kill, s | Acknowledged writes | Lost | Reported |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| one replica, `leader` | 107 / 520 | 121 / 532 | 9.3 / 8.8 | 23,996 / 25,605 | 1723 / 1690 | 1784 / 1746 |
| one replica, `in_sync` | 724 / 1965 | 735 / 2170 | 9.2 / 11.9 | 14,566 / 14,851 | 0 / 0 | 0 / 0 |
| two replicas, `in_sync` | 323 / 736 | 342 / 758 | 8.8 / 10.4 | 12,744 / 13,140 | 0 / 0 | 0 / 0 |

Most of the time from the kill is the wait for the lost node's lease of 10 s to end. Promotion is
manual: here a script asks for it at once, an operator would take longer. With one replica at `in_sync`,
writes also wait until the old owner is back, because they need two copies; the driver restarts it
right after the promotion.

The losses at `leader` are provoked: in every second repetition the replica is paused for 0.2 s before
the kill. The most lost in one promotion was 186 writes. The old owner, once back, reported between 0
and 4 writes more than were missing: those that it had on disk and had not answered yet.

**Planned move.** 30 repetitions for each row and size, with writes going on. No write was lost.

| Configuration | Time without writes, ms | p99, ms |
| --- | ---: | ---: |
| no replicas | 346 / 841 | 604 / 1004 |
| one replica, `leader` | 287 / 722 | 359 / 779 |
| one replica, `in_sync` | 519 / 1352 | 710 / 1592 |
| two replicas, `in_sync` | 513 / 955 | 570 / 992 |

With 30 repetitions the p99 is the largest value.

**Drained node.** With 100 replicated graphs, the 50 to 59 replicas of the drained node were in sync
elsewhere after 14.3 s (median of 5, from 12.2 to 16.6 s).

## Fault tests

Eleven schedules ran 50 times each on etcd 3.6.5 and on 3.5.21: **1,100 valid rounds, and every one
passed its checks**. Each round starts three real nodes, with a proxy on every link. In nine schedules clients
write and read one graph meanwhile, 75,906 operations in all, and a checker decides whether what they
saw is possible for a single correct graph (linearizable). It refused no history.

| Schedule | 3.6.5 | 3.5.21 |
| --- | ---: | ---: |
| The owner is killed, replaced, and returns | 50 | 50 |
| The owner is paused, replaced, and wakes up | 50 | 50 |
| The owner loses etcd and is replaced | 50 | 50 |
| The owner loses its replicas | 50 | 50 |
| Replicas crash and come back | 50 | 50 |
| Planned switchover | 50 | 50 |
| Crash during a switchover | 50 | 50 |
| The owner's disk is full | 50 | 50 |
| A replica's disk is full | 50 | 50 |
| The owner is killed while it creates a graph with replicas | 50 | 50 |
| At `leader`: the reported loss is the real one | 50 | 50 |

A round counts only if its test ended well. The first run of the whole program did not end: its proxies
left threads behind until the process reached the limit of macOS, and the schedules after that could not
be driven. Seven schedules had ended before. The other four were run again from their first round, each in
its own process, and two that did one round at a time were repeated up to 50. The rounds of tests that
failed in the interrupted run are not counted (67 of them had themselves ended well), and its logs are kept.
Section 10 of the [plan](PLAN.md) has these changes with their date, and
[analysis/fault-rounds.json](analysis/fault-rounds.json) the count.

## Repeated runs

Seven of the 197 runs were repeated, all of them planned moves, and each second attempt succeeded. In
all seven the request for the move was refused with 409 `move_refused`, "the cluster changed meanwhile;
read it again and retry". Knotrel reads the destination's registration, then asks for the move on
condition that it has not changed. A node renews its registration when its free capacity changes, and
if that happens in between, the request is refused. Nothing is changed, and the same request can be sent
again. It happens without replicas too. We read this cause in the source and did not reproduce it
apart. The driver treats any refusal as a run that could not be driven, and the plan allows two
repetitions of those. The failed attempts are in the published data.

No run swapped memory, and no load was sent late.

## Defects found before the freeze

The dry run found two defects of the new replication, fixed in
[knotrel#536](https://github.com/knotrel/knotrel/pull/536) before the plan was frozen. The candidate has
both fixes, and no number above comes from the earlier build.

- Each read of the owner's log started from the beginning of a file of up to 64 MiB, which made
  replication slow and costly in CPU.
- At `leader`, a replica could stay out of sync for as long as writes went on.

## After the measurements

These corrections are **not** in the candidate measured above.

| Change | Defect | Effect on the candidate |
| --- | --- | --- |
| [knotrel#539](https://github.com/knotrel/knotrel/pull/539) | A move is refused when the destination registers again meanwhile | the seven refused moves above |
| [knotrel#541](https://github.com/knotrel/knotrel/pull/541) | A refused second adoption stops a graph that the node already leads | the graph answers 503 until the node leads it again; no write is lost. Found by reading the code; not seen in any run |
| [knotrel#542](https://github.com/knotrel/knotrel/pull/542) | A node that cannot open its internal listener could be promoted, and its replicas could not follow it | the graph takes no writes until the listener opens; no write is lost. Provoked on purpose, see below |
| [knotrel#543](https://github.com/knotrel/knotrel/pull/543) | No metric showed the lag of the replicas or blocked commits | none: three new gauges |
| [knotrel#538](https://github.com/knotrel/knotrel/pull/538), [knotrel#540](https://github.com/knotrel/knotrel/pull/540) | Four defects of the fault tests | none: test code only |

**One failure is not proven.** In the continuous integration of knotrel#539, on etcd 3.5.21, a graph
stayed unavailable for three minutes after a promotion that had succeeded. No write was lost. The most
likely cause is one of the defects of the tests: another process had taken the internal port of the new
owner, so its replicas could not reach it. With that port taken on purpose, the same test failed in the same
way on both versions of etcd. The log of the first failure is cut before the line that would prove it.
About 515 more rounds of the schedule did not show it again.

### What was run again

On knotrel `11a593c`, which has knotrel#538 to #541:

**Planned moves (C8), on the same Mac with the same settings and seed**: 24 runs of 10 moves, all at the
first attempt. **No request was refused** (7 for the candidate), and none of 283,951 acknowledged writes was
lost. The servers' logs show four requests that met the race and were repeated with success.

| Time without writes, ms, median | Candidate | Corrected |
| --- | ---: | ---: |
| no replicas | 346 / 841 | 330 / 761 |
| one replica, `leader` | 287 / 722 | 294 / 716 |
| one replica, `in_sync` | 519 / 1352 | 504 / 1329 |
| two replicas, `in_sync` | 513 / 955 | 506 / 930 |

The two builds ran at different times of the day, so small differences mean nothing. SHA-256 of the
program: `572640001dd307764e5a0a44f03cc5cedeb70c670713d0cacbcaa26afca81579`. The runs are in
[analysis/moves-after-11a593c.jsonl.gz](analysis/moves-after-11a593c.jsonl.gz).

**Fault tests**: 10 rounds of each of the eleven schedules on each version of etcd, on GitHub's Linux
runners ([run](https://github.com/knotrel/knotrel/actions/runs/52955091545)): 220 of 220 passed. The same
220 rounds were run again on knotrel `575fe74`, which also has knotrel#542 and #543
([run](https://github.com/knotrel/knotrel/actions/runs/52965266104)): 220 of 220 passed. They check
correctness and measure no time.

**Not measured again**, on either commit, because the corrections do not change what these cells run, as read in the code:
graphs without replicas (G3), the cost of replicas, reads, the first copy and the drain. The time of a
promotion was not measured again either: the corrections add only checks in memory to it.

## Check these numbers

- [analysis/runs.jsonl.gz](analysis/runs.jsonl.gz): every run with its seed, failed attempts included.
  Unpack it as `runs.jsonl` in an empty directory, copy [settings.json](settings.json) there, then
  `python3 scripts/analyze_v190r.py DIRECTORY` prints [analysis/tables.md](analysis/tables.md).
- [analysis/analysis.json](analysis/analysis.json): the same values for programs.
- [analysis/SHA256SUMS](analysis/SHA256SUMS): digests of the raw evidence kept on the measurement host.
- Section 10 of the [plan](PLAN.md): commits, digests of the programs, settings, seed and commands to
  measure again.
