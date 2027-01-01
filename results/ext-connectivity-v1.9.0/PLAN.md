# Knotrel 1.9.0, PostgreSQL and Neo4j: measurement plan

**Status: approved and frozen on 2027-01-01**, before any formal run. Later changes are listed here
with their date. For
[#181](https://github.com/knotrel/knotrel-benchmarks/issues/181).

This is a smaller second round of the
[1.7.0 comparison](https://github.com/knotrel/knotrel-benchmarks/blob/7f05294a3472245e9b7376dcfed4116efcecb32a/results/ext-connectivity-v1.7.0/report/REPORT.md).
Its [protocol](https://github.com/knotrel/knotrel-benchmarks/blob/7f05294a3472245e9b7376dcfed4116efcecb32a/results/ext-connectivity-v1.7.0/PLAN.md)
applies here, with its addenda, except where this page says otherwise. The 1.7.0 results stay as
published.

## 1. Questions

1. Where Knotrel 1.7.0 was behind PostgreSQL or Neo4j, how does 1.9.0 compare?
2. Is 1.9.0 slower than 1.8.0 anywhere?
3. How long do the three systems take to load a durable graph, and to answer again after a restart?

Since 1.7.0, Knotrel writes several waiting updates with one disk sync, answers queries while a
sync is running, and loads a new durable graph with one request (`POST /v1/import`).

## 2. What is measured

| Block | Systems | Graphs | Runs |
| --- | --- | --- | --- |
| G1, comparison | Knotrel 1.9.0, PostgreSQL, Neo4j; all durable | all five | 6 rounds, each order of the three systems once |
| V, versions | Knotrel 1.9.0 and 1.8.0 | `fragmented-100000`, `sparse-d4-1000000` | 8 pairs, in ABBA order |
| I, load and restart | the same three systems as G1 | all five | 3 repetitions |

G1 and V run every stage of the 1.7.0 protocol: reads with 1 and 16 clients, updates in batches of
1, 16 and 256, bridge cuts, and the mixed loads M1, M2, M3 and MH.

**Choice of graphs.** In group G1, the 1.7.0 report lists 136 results in which another system was
better. The four generated graphs below hold 120 of them. The fifth graph is real.

| Graph | Results of 1.7.0 in which another system was better |
| --- | ---: |
| `sparse-d4-10000` | 41 |
| `sparse-d4-1000000` | 37 |
| `fragmented-100000` | 35 |
| `hub-100000` | 7 |
| `snap-webgoogle` | 0 |

Left out, with their counts: `sparse-d4-100000` (7), `sparse-d16-100000` (3), `hub-1000000` (3),
`ring-100000` (2), `snap-amazon` (1), `snap-roadpa-1m` (0). The report must say that this choice
favours the cases where Knotrel was weak, so its counts are not comparable with those of 1.7.0.

**Not measured:** the `compact-bfs` engine, graphs kept only in memory, and the PostgreSQL feeder
and Neo4j GDS arms. The report makes no statement about them.

## 3. What is the same as in 1.7.0

- The datasets, the traces of requests, and the prepared databases of PostgreSQL and Neo4j, file
  by file. [`INPUTS.json`](INPUTS.json) holds the hashes; the tool that writes it stops if one
  differs from the 1.7.0 freeze.
- PostgreSQL 18 and Neo4j Community 2026.11.0: the same files, with the same configuration. Newer
  releases may exist. Keeping these leaves Knotrel as the only system that changed.
- The request rates of the mixed loads. They were set from the 1.7.0 calibration and do not depend
  on the speed of 1.9.0.
- The independent check of every answer, and the rules for invalid runs and for late load tools.

## 4. What is different

| | 1.7.0 | Here | Reason |
| --- | --- | --- | --- |
| Knotrel | 1.7.0, release binary | commit [`575fe74`](https://github.com/knotrel/knotrel/commit/575fe74366a539cbe910d84ab6036f23afbc32ae) and tag `v1.8.0`, built from source with the same command | 1.9.0 is not released yet |
| Loading Knotrel | batches of 1,024 changes, one connection | one bulk import | the supported way for a new durable graph since 1.8.0 |
| Longest window | 75 min | 80 min for `snap-webgoogle`, 75 for the others | it took 75.3 min in 1.7.0 and lost its classes for that |
| Free disk to start a window | 35 GB, and 30 for loads | 23 GB; a window still stops below 20 | no containers; the compressed evidence of the whole campaign is estimated at 3 GB |

If the code of the server changes between `575fe74` and the release, the report names the change
and says which results it can affect.

## 5. Analysis

The analyzer and its classes are those of 1.7.0. A result is the median of the ratios within a
round. It is a difference only if its whole interval is beyond the margin: 10 % for time,
throughput and resources, 25 % for the 99th percentile. The intervals go from the smallest to the
largest ratio: 96.9 % coverage with 6 rounds, 99.2 % with 8.

- **G1:** the report lists every result in which another system is better, as in 1.7.0.
- **V:** any result in which 1.8.0 is better beyond the margin is a possible regression. It is
  listed, and explained or fixed before the release.
- **I:** median and range only. Three repetitions do not support an interval.
- Values of this campaign are not divided by those of 1.7.0: the days and the state of the host
  differ. The report may say that the class of a cell changed, and must call that descriptive.

There is no correction for the number of comparisons. One interval beyond a margin is not a claim
by itself.

## 6. Host and sessions

The qualification Mac: Apple M3, 8 cores, 16 GB, internal SSD. The load tool runs on the same
machine. All results are for macOS; no Linux or server hardware is measured.

| Session | Windows | Estimated time |
| --- | --- | ---: |
| 1 | the five G1 windows | 5.5 to 6.5 h |
| 2 | the two V windows, then the three I windows | 2 to 3 h |

Before each session the Mac is rebooted, Docker is closed, and nobody uses the Mac until the end.
The preflight refuses a window if memory has been swapped to disk.

A window that does not finish, or whose host conditions are not met, runs once more as a whole at
the end of its session. The status of the window decides this, never a measured value. The first
run is kept and listed. A graph without a valid window has descriptive values only.

## 7. Reproducing it

The [windows](windows) hold every plan, rate, order and seed, written by
`scripts/xcomp_v190_specs.py specs`. The 1.7.0 plan, section 22, explains how to rebuild the
datasets and traces and which files to download. Then:

```bash
cargo +1.100.0 build --release --locked -p xcomp
python3 scripts/run_xcomp_window.py prepare --camp DIR --dataset NAME --arms K-CF-D,K-CF-D-180,PG-CTE,N4J-CY
python3 scripts/xcomp_v190_specs.py inputs --camp DIR --out FILE
cp -R results/ext-connectivity-v1.9.0/windows/specs DIR/specs
python3 scripts/xcomp_v190_specs.py run --camp DIR --session 1
python3 scripts/analyze_xcomp.py --run DIR --out-json analysis.json --out-md analysis.md
```

Set `XCOMP_BIN` to the built `target/release/xcomp`, and `XCOMP_TOOLS` to the folder with the
databases. The servers are read from `evidence/ext-connectivity-v1.9.0/tools/knotrel-1.9.0` and
`knotrel-1.8.0`, next to the repository.

## 8. Trials before this plan

On 2026-12-31, to test the tools, each of the four arms ran once on `fragmented-100000` with stages
of 3 seconds, and each system loaded `sparse-d4-1000000` once. Every answer was correct. The Mac
was in use, so these values are not results, and they changed neither the graphs nor the rates.

## 9. After the freeze

- **2027-01-01, first start of session 1.** The session stopped before its first window: the plans in
  `windows/specs` had not been copied to the campaign folder. Nothing was measured. The copy was
  added, its hashes were checked, and the session started again without another reboot, because no
  memory had been swapped. Section 7 now has the missing command. No tool, plan or input changed.
