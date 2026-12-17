# Qualification host: preflight, memory sampling and the stop rule

Rules for every measurement window on the qualification host (Apple M3, 16 GB), adopted after
[#110](https://github.com/knotrel/knotrel-benchmarks/issues/110). They replace the copies of
host checks in each campaign's window script with three shared tools:

| Tool | When | What |
|---|---|---|
| `scripts/host_preflight.py` | before the window | refuses to start on a host that is not ready |
| `scripts/monitor_window_memory.py` | during the window | samples memory and applies the stop rule |
| `scripts/window_conformity.py` | before and after the window | host records and A15 conformity |

Campaigns frozen before these tools keep their own scripts. The v1.7.0 window script
(`results/v1.7.0-qualification/run_window_v170q.sh`) is the origin of these tools, and the
v1.7.0 evidence stays tied to it.

## Why

Three windows collected all their data and then became nonconforming under A15 (any swap-out, or
any growth of swap in use, during the window):

| Campaign | Window | Swap-outs | Swap used |
|---|---|---|---|
| v1.6.0, `833d07a` | Q3P, 12 pairs | 49 832 | +778.6 MB |
| v1.6.0, `833d07a` | C1b × 4 | 29 796 | +449.6 MB |
| v1.7.0, `3b9ad2d` | F, 12 rounds | 85 636 | +1 226 MB |

The v1.7.0 memory samples identified two causes:

- **Swap left in use before the window.** macOS consolidates it during the window, even with
  70–74 % of memory free, and counts the moves as swap-outs. In window F2 this alone made the
  window nonconforming. After a reboot (no swap in use), windows F3, Q3P-smoke and Q3P had no
  swap activity at all.
- **The Docker Desktop virtual machine grows during a window.** The guest page cache fills with
  PostgreSQL's WAL and data, and the virtual machine does not give that memory back to macOS
  (about 10.7 GB of RSS by the end of window F3). Knotrel, the feeders and the load tool return
  to their baseline after every observation.

The test PostgreSQL also left its data volume in Docker after each window, 25 GB over the v1.7.0
qualification. `stop-test-postgres.sh` removes it since knotrel/knotrel#385.

## Before a session

1. Reboot the host, so that no swap is in use.
2. Run `scripts/host_preflight.py OUT --disk-path CAMP --checklist-only`. It prints every
   reading and the applications holding more than 300 MiB, and it never fails. Close those
   applications.
3. Quit Docker Desktop. Each window starts a fresh virtual machine and quits it afterwards.

## Preflight (before each window)

`scripts/host_preflight.py OUT --disk-path CAMP` writes `OUT/preflight.json` and exits 3 if the
host is not ready, before any measurement. On failure it also writes `OUT/PREFLIGHT-FAILED.txt`
with the reasons.

**Immediate checks.** All of them are evaluated, then the preflight fails if any failed:

| Check | Default | Option |
|---|---|---|
| AC power | required | |
| Free space on the campaign's disk | 25 GB | `--min-disk-gb` |
| No build, benchmark, server or feeder process | none allowed | `--process-pattern` |
| Docker Desktop not running | required | `--allow-docker` |
| Swap in use | 0 MB | `--max-swap-mb` |

**Bounded waits.** In this order. After one fails, the others are not waited for:

| Wait | Condition | Bound | Option |
|---|---|---|---|
| Load | 1-minute load average below 3 | 20 min | `--max-load`, `--wait-load-s` |
| Thermal | level Great or OK | 15 min | `--wait-thermal-s` |
| Memory | system-wide free memory at least 50 % | 15 min | `--min-memory-free`, `--wait-memory-s` |

**Reported only.** These never fail the preflight:
- the applications above `--heavy-mib` (default 300);
- the space Docker Desktop's disk image takes on the host disk;
- the memory setting of Docker Desktop's virtual machine (`default`, or the `MemoryMiB` value).

A campaign plan may change a default only before its freeze, and the plan records the value.

## During the window

`scripts/monitor_window_memory.py OUT --stop-file OUT/STOP-NONCONFORMING.json --docker-container NAME`
appends one line per sample to `OUT/memory.jsonl`. The file is kept with the window, so every
campaign records how memory evolved.

- **Every 10 s:** the `vm_stat` counters, swap in use, the free-memory percentage, and the RSS
  of Knotrel servers, feeders, the load tool and the Docker virtual machine.
- **Every 60 s:** the 12 largest footprints and the guest's `/proc/meminfo`. Use `--watch NAME=ROLE`
  to add other processes.

**Stop rule.** The first swap-out after the window started makes the window definitively
nonconforming under A15. At that point:

1. The sampler writes the stop file once.
2. The runner, which checks `host_memory.stop_reason()` before each step, runs no further step.
   The runner finds the stop file through the environment variable `WINDOW_STOP_FILE`.
3. The window is reported as STOPPED_NONCONFORMING, and the data already collected are kept.

## After the window

`scripts/window_conformity.py snapshot OUT/host-before.txt --disk-path CAMP` is taken immediately
before the first measured observation. The same command with `OUT/host-after.txt` is taken after
the last one.

Then `scripts/window_conformity.py evaluate OUT --start S --end E --max-s M --runner-exit RC`
writes `OUT/swap-activity.json`. It exits with:
- **7** if the window exceeded its maximum;
- **5** if the window is nonconforming under A15;
- **0** otherwise.

## Text for a campaign plan

Copy this section into the plan and adjust only the values, before the freeze:

> **Host conditions (registered before collection).** Every window runs the shared preflight
> (`scripts/host_preflight.py`, defaults of `docs/qualification-host.md`: AC power, 25 GB free,
> no other build, benchmark, server or feeder process, Docker Desktop not running, no swap in
> use, load below 3, thermal level Great or OK, at least 50 % free memory), and does not start
> if it fails. The host is rebooted before each session. Memory is sampled during every window
> (`scripts/monitor_window_memory.py`, kept as `memory.jsonl`). A15: a window with any swap-out
> or any growth of swap in use is NONCONFORMING. Stop rule: the first swap-out stops the window
> after the step in progress; the window is STOPPED_NONCONFORMING, its data are kept, and it is
> not rerun. Docker Desktop keeps its default memory (recorded by the preflight). Windows:
> BLOCK, N windows of R rounds, at most M minutes each (`docs/qualification-host.md`, "Window
> length"), spare window: none / replaces window K; analysis: window as a block / pooled.

## Docker Desktop memory

**Rule: keep Docker Desktop's default memory** (no `MemoryMiB` in its settings, an 8 GB guest on
this host). Do not bound the virtual machine as a qualification-host rule. The preflight records
the setting each window ran with (`docker_memory` in `preflight.json`). This closes point 4 of
[#110](https://github.com/knotrel/knotrel-benchmarks/issues/110), based on the A/B below.

**A/B measurement (2026-12-17).** Analysis and checksums:
[`results/host-docker-memory-2026-12-17/`](../results/host-docker-memory-2026-12-17/README.md).
- **Arms:** block A ran the default VM (guest 7 837 MiB); block B ran `MemoryMiB` 6144 (guest
  5 925 MiB).
- **Load:** each block is a fresh VM and the pinned PostgreSQL 18, then 9 steps of the v1.7.0
  block F cells: `L2 G100k C=0, 16, 64`, `LOAD_FIXED_SECS=20`, Knotrel v1.7.0 server, feeder and
  load tool.
- **Duration:** 18 minutes per block, run as A then B, sampled with
  `monitor_window_memory.py` and evaluated with `window_conformity.py`.
- **Host:** not rebooted, with 402 MB of swap in use and 82–84 % free memory at the start. This
  is a profiling run, not a qualification window.

| | A, default (8 GB) | B, 6 GB |
|---|---|---|
| Docker VM RSS, maximum | 6 338 MiB | 6 302 MiB |
| Guest page cache, maximum | 2 839 MiB | 2 789 MiB |
| Free memory, start → minimum | 82 → 77 % | 84 → 79 % |
| Swap-outs, swap growth (A15) | 0, 0 MB (conforming) | 0, 0 MB (conforming) |

| Cell, metric (median) | B/A, steps 1–5 (bound not binding) | B/A, steps 6–9 |
|---|---|---|
| C=0 events/s | 1.09 | 1.03 |
| C=16 events/s | 0.78 | 0.81 |
| C=16 catch-up time | 1.28 | 1.23 |
| C=16 request p99 over 20 s | 1.04 | 1.00 |
| C=64 events/s | 0.93 | 0.94 |
| C=64 catch-up time | 1.08 | 1.06 |
| C=64 request p99 over 20 s | 1.19 | 1.14 |

**What it shows.**

1. **The bound does not bind in a window of this length.** Both VMs grew the same way, to the
   same RSS and page cache. B's RSS ended about 0.4 GB above its guest size, so a 6 GB setting
   caps the VM near 6.3–6.5 GB. The default VM passes that only after about 20 minutes of
   block F (F3: 8.3 GB at 30 minutes, 10.7 GB at 72 minutes).
2. **No swap activity in either arm**, even with swap in use at the start. The bound is not
   needed to remove swap activity in a window of this length. Since the preflight requires no
   swap in use, the 72-minute F3 window was conforming too, with the default VM at 10.7 GB.
3. **The noise is larger than any effect this run could show.** In steps 1–5 both guests used
   the same memory (at most 2.3 GB of page cache), so the bound cannot explain differences
   there. Even so, B differed from A by up to 22 % in C=16 events/s, 28 % in its catch-up time
   and 19 % in the C=64 request p99. Steps 6–9 show the same ratios. Within one block, C=16
   events/s ranged from 130 to 185 k events/s. A short A/B cannot detect an effect of the
   bound below about 25 %. The v1.7.0 F3 intervals for these cells were of a similar width.

**Why not adopt it.**
- The swap activity it was meant to remove is already prevented by the preflight's no-swap
  check.
- It would change the environment of every feeder cell, for a benefit this measurement could
  not show.
- It would break the continuity of the default-VM environment used by every campaign so far.

**When a plan may bound it anyway.** A plan may set a bound only before its freeze, and only
if both of these hold:
- one of its container windows must exceed the 75-minute length of "Window length" below;
- its smoke window shows free memory falling below 60 %.

The plan then records the value, runs every arm under the same bound in the same campaign,
and labels any comparison with earlier default-VM campaigns as descriptive.

## Window length

Each campaign plan chooses its window lengths. This section gives the criteria, and the plan
records its choice before the freeze.

**Why length matters.** The stop rule ends a window at its first swap-out, and a stopped window
decides nothing. So a long window can lose more data to one memory event. The Docker virtual
machine also grows with the work done in a window, not with the time since the host started:

| v1.7.0 window, default VM | Length | Docker VM RSS at start → 10 min → 30 min → end | Free memory |
|---|---|---|---|
| F2, block F | 12 min (stopped) | 2.1 → 4.8 GB → – → 4.9 GB | 75 → 70 % |
| Q3P, 12 pairs | 27 min | 2.2 → 6.0 GB → – → 10.5 GB | 84 → 80 % |
| Q5, 6 rounds | 48 min | 2.2 → 4.7 → 5.5 → 6.0 GB | 82 → 80 % |
| F3, block F | 72 min | 2.2 → 5.3 → 8.3 → 10.7 GB | 91 → 75 % |

A short window has costs too:
- Every window pays for its own preflight (bounded waits of up to 50 minutes), a Docker start
  and quit, and its host records.
- A fresh VM starts cold, so the first observations run on an empty guest page cache.
- Every window boundary adds a block effect that the analysis must carry.

Since the swap-in-use check of the preflight, no window has stopped. F3, Q5 and Q3P were
conforming at 27 to 72 minutes. The F1 and F2 failures started with 3.9 and 2.8 GB of swap
in use.

**Criteria.**

1. **A window is a complete balanced unit.** Its rounds use every arm order equally often: for
   three arms, a multiple of 6 rounds (each permutation once); for two arms, whole ABBA
   quartets. If a later window stops, the windows already finished stay balanced. A pair or a
   round never spans two windows.
2. **Planned length of a window that runs containers: at most 75 minutes.** This is the longest
   conforming container window measured (F3, 72 minutes, free memory 91 → 75 %), plus a small
   margin. Split a block above that into several complete units. A plan may go above it only
   if a smoke window of the same block, run on the rebooted host, keeps free memory at or above
   60 % at the projected end. The projection extends the smoke's own decline, read from its
   `memory.jsonl`, linearly to the planned length.
3. **No window shorter than one balanced unit or 15 minutes**, whichever is longer. Below
   that, the preflight, the Docker start and the VM warm-up dominate.
4. **Size the number of windows for one stop.** Count the rounds or pairs that every deciding
   comparison needs. If one stopped window would leave a deciding comparison short of that
   count, declare **one spare window** before the freeze. The spare runs only to replace a
   STOPPED_NONCONFORMING window, never to add observations, and the plan says which window it
   replaces. A stopped window is not rerun in any other way, as the stop rule says.
5. **The analysis declares how windows combine.** Either the window is a block in the model,
   or the windows are pooled because the plan said so before collection. Resampling uses
   windows and rounds, never requests. A comparison never pairs observations from two
   windows.
6. **Windows without containers** (no PostgreSQL) choose their length from the statistics
   alone. Knotrel, the feeders and the load tool return to their baseline after each
   observation. Criteria 1, 4 and 5 still apply.

The plan records, per block: the number of windows, the rounds per window, the planned and
maximum minutes, any spare window, and how windows combine in the analysis.
