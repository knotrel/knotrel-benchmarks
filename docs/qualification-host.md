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

**Reported only.** These never fail the preflight: the applications above `--heavy-mib`
(default 300) and the space Docker Desktop's disk image takes on the host disk.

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
> not rerun.

## Not adopted yet

Two proposals of #110 change the measured environment or a campaign's design. Each needs a
measurement or a maintainer decision before adoption:

- **Bounding the Docker virtual machine:** a fixed memory limit for Docker Desktop during
  qualification, or a PostgreSQL configuration that bounds the guest's page cache. Either would
  stop the growth, but both change the environment of the feeder cells. Their effect on those
  cells must be measured first.
- **Shorter windows:** for example, two windows of 6 rounds instead of one of 12, so that one
  memory event loses less. This is decided plan by plan.
