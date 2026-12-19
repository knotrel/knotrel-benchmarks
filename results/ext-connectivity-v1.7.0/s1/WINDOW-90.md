# S1: one 90-minute window (#15, external connectivity comparison)

Plan, not run. Prepared on 2026-12-19 after S1 session A, for the maintainer's decisions of the same
day:

- **Dispatcher QoS.** A crate limited to the benchmark tool may be tried. The final dispatcher
  configuration must be identical for every system. If client-side lateness persists, the
  lower-bound rule applies.
- **Memory.** The host's incremental anonymous memory may be tried. Before it becomes the method,
  its repeatability, background noise and comparability with Knotrel and Neo4j must be checked.
  If it is not reliable enough, PostgreSQL budget compliance stays unresolved.
- **One 90-minute window.** S1-4 and session B are prepared for a single window. W3 and W4 are
  paused only immediately before collection and resumed at its end.

Nothing here is formal measurement. Every step is a non-formal diagnostic (PLAN 13), and its
output goes to the S1 campaign directory on the host, never to this repository.

## What does not fit

The four steps add up to about 120 minutes. The window holds steps 1 to 3 (about 80 minutes plus
margin) and **leaves out step 4, S1-4 (logging A/B, about 40 minutes)**.

S1-4 needs neither the maintainer nor `sudo`. It can run unattended in a later window, together
with the session B smoke windows that were never part of this window: G1 on hub 1M, G3 with
stages L and U, and the G3 `EXPLAIN` (S1-5, S1-7, S1-9; about 95 minutes). Its scripts are ready
(`s1-4.sh`, specs `logab2-*.json`).

## Priority order

| # | Step | Why this rank | Arms, data | Time |
| --- | --- | --- | --- | --- |
| 1 | **S1-10 flush check** (`xcomp_calibrate.py flush-check`) | needs the maintainer at the keyboard for `sudo`; nothing else can replace it | K-CF-D, PG-CTE, N4J-CY, then K-BFS-D, hub 100k | 4 × 4 min ≈ 16 min |
| 2 | **QoS re-check** (`lateness --phases default,thread-qos`) | decides the frozen dispatcher configuration, which every formal window depends on | PG-CTE (24, 28, 36, 100/s), PG-CTE-U (24, 36, 100/s), N4J-GDS (36, 100/s), K-CF-D control (36, 100/s); M1, hub 100k, 3 repetitions | ≈ 20 min |
| 3 | **Host-memory validation** (`host-memory-validate`) | decides whether PostgreSQL budget compliance can be resolved | idle 120 s, then K-CF-D, N4J-CY, PG-CTE × 3 rounds, hub 1M | ≈ 34 min |
| 4 | S1-4 logging A/B | left out (see above) | K-CF-D, sparse-d4 100k, 4 SMOKE windows | ≈ 40 min |

Fixed costs: preflight 5 min, quiet start after the pause 4 min, records and resume 3 min.
**Total for steps 1–3: about 82 minutes**, which leaves 8 minutes of margin.

**If the window runs late,** cut in this order and record each cut:

1. K-BFS-D in the flush check. Its configuration differs from K-CF-D only in the engine
   (`config/knotrel/k-bfs-d.env`), so its durability path is the same.
2. Rate 36/s of N4J-GDS in the QoS re-check.
3. The third round of the memory validation. With two repeats, the verdict is reported as
   provisional.

At minute 90 the window stops whatever is running. The coordinating session then resumes W3 and
W4.

## Before the window (not counted in the 90 minutes)

1. **macOS privacy prompt first.** After the reboot, `host_preflight.py` and the window runner's
   preflight read `~/Library/Group Containers/group.com.docker/settings-store.json`. macOS asks
   whether the terminal may access data from other apps, and the read blocks until someone
   answers. In session A this left a window hung in its preflight.

   macOS attributes the request to the application responsible for the process. That is the
   application that will start the window (the Claude app, for a window started by a session), not
   a terminal the maintainer opens. So the session that will run the window starts this command in
   the background, with a 10-minute timeout, while the maintainer is at the screen:

   ```bash
   python3 scripts/host_preflight.py $C/preflight-prompt-check.json --disk-path /Users/rt/workspace/knotrel/evidence --allow-docker --max-load 100 --wait-load-s 0 --wait-thermal-s 0 --wait-memory-s 0
   ```

   The maintainer answers the dialog themselves, Allow or Don't Allow. Either answer unblocks the
   read; with Don't Allow, the preflight records the Docker settings as unreadable. No session
   answers a macOS prompt on the maintainer's behalf. The window does not start until this command
   has returned.
2. **Host lock free:** no `evidence/.qualification-host.lock`. A stale lock is left to the
   maintainer.
3. **Tools:** `xcomp` built from the merged revision of this plan's PR and copied to the campaign
   directory as `bin/xcomp-s1w`, with its SHA-256 recorded. Docker running with no container
   (`docker ps -q` empty). Disk: at least 35 GB free on the volume (S1 start threshold); stop at
   20 GB.
4. **Maintainer present** for step 1, with a second terminal open for `sudo`.

## Quiet host

**Start of collection.** The coordinating session pauses W3 and W4 and confirms it. Collection
then starts when all of these hold:

- the 1-minute load average is below 2 in two readings 30 s apart;
- no `cargo`, `rustc` or `ld` process;
- Spotlight processes use less than 10 % CPU;
- no container is running;
- the host lock is free.

The 5-minute average is not used here. It falls by a factor of e every 5 minutes, so after a
build at load 20 it needs about 12 minutes to drop below 3. In session A, waiting for it cost
14 minutes at the start and 11–13 minutes after each PostgreSQL step.

**Between steps.** The same rules, except that the load average is replaced by an instantaneous
reading: CPU idle of at least 85 % in the second sample of `top -l 2 -n 0`. The 1-minute load
average still carries the run queue of the step that just ended (16 closed clients), which is
our own load, not interference. The wait between steps is capped at 2 minutes, and its readings
are recorded either way.

**During steps,** the runner's samples and each step's record keep the host load average, the
stack's cores and the load tool's cores, as in session A.

## Steps

`$C` is the S1 campaign directory on the host. The window runs from one script kept with the S1
evidence (`s1w90.sh`, off this repository). It implements the quiet-host rules, the time cuts and
the stop at minute 90 exactly as written here, and logs every wait, cut and step to
`logs/s1w90.log`.

### 1. S1-10 flush check, with the maintainer (≈ 16 min)

```bash
python3 scripts/xcomp_calibrate.py flush-check --camp $C --arm K-CF-D --dataset hub-100000 --wait-s 180 --out $C/calibration/s1w-flush-K-CF-D
```

1. The tool starts the arm.
2. It prints and saves (`fs_usage-command.txt`) a command of the form
   `sudo -v && sudo fs_usage -w -f filesys -t 40 PID… > …/fs_usage.txt 2>&1`, with the stack's
   process IDs.
3. The maintainer runs it in the second terminal. `sudo -v` asks for the password first, so the
   output file appears only once `fs_usage` is recording.
4. The tool waits for that file (at most `--wait-s`), then runs U-B1 for 30 s: single-update
   commits, in cycle mode.
5. `fs_usage-status.json` records whether `fs_usage` had started.

The same runs for PG-CTE, N4J-CY and K-BFS-D. The report counts, per commit, the `fsync` and
`fcntl` calls and the kind of flush (PLAN 5.6, S1-10). This tool never runs `sudo` itself.

### 2. QoS re-check (≈ 20 min)

```bash
python3 scripts/xcomp_calibrate.py lateness --camp $C --arm PG-CTE --dataset hub-100000 --mix M1 --rates 24,28,36,100 --reps 3 --phases default,thread-qos --out $C/calibration/s1w-qos-PG-CTE
```

The other three runs use the same command:

| Arm | Rates (/s) |
| --- | --- |
| PG-CTE-U | 24, 36, 100 |
| N4J-GDS | 36, 100 |
| K-CF-D (control) | 36, 100 |

`thread-qos` runs `xcomp load --dispatch-qos user-initiated`. The dispatcher thread gets
`QOS_CLASS_USER_INITIATED` through the `qos-threads` crate (0.1.3, pinned; it calls
`pthread_set_qos_class_self_np` and needs no privilege). This is a setting of the benchmark tool
only. Within each repetition the two phases alternate, so drift during the window does not favour
either.

**Pass rule** (the existing S1-1 rule):

- At every rate where PostgreSQL holds its other criteria, the send-lateness p99 is at most 1 ms
  in every repetition.
- The K-CF-D control shows no worse lateness and no more load-tool cores with `thread-qos` than
  with `default`.

**Decision proposed to the maintainer:**

- **If `thread-qos` passes,** freeze `--dispatch-qos user-initiated` for every arm and every
  window.
- **If it does not,** keep `default` for every arm and apply the lower-bound rule to the
  client-limited cells.

Either way, one value applies to all systems.

### 3. Host-memory validation (≈ 34 min)

```bash
python3 scripts/xcomp_calibrate.py host-memory-validate --camp $C --arms K-CF-D,N4J-CY,PG-CTE --dataset hub-1000000 --repeats 3 --idle-s 120 --out $C/calibration/s1w-host-memory
```

**The method.** The runner reads `vm_stat` in every sample: anonymous pages plus the pages the
compressor holds, in bytes. A stack's memory is the increase of that figure over an idle median
taken just before the stack starts (6 s, 12 readings), less the load tool's own `phys_footprint`.
It is the same measurement for PostgreSQL, Knotrel and Neo4j. Shared memory is counted once,
because the host has only one copy of it. Another idle median after the stop gives each run's
drift.

From now on every observation records:

- `host_anon_increase_steady_bytes` per stage;
- `host_anon_increase_peak_bytes` per observation;
- the two baselines and the drift.

The analyzer reports them as descriptive metrics. The budget verdict keeps using the existing
figures until the maintainer adopts the method.

**The validation.**

1. 120 s of the idle host, with no stack running, for background noise.
2. Three rounds. Each round starts every arm once, in an order rotated from round to round.
3. For each run: idle baseline, start, warm-up (16 clients, 15 s), R16 (16 clients, 30 s), stop,
   idle baseline.
4. It is measured over the last 20 s of R16.

Hub 1M is used because K-CF-D occupies only about 64 MB at 100k (S1-1), below any plausible host
noise.

**Criteria, all required** (predeclared in `xcomp_calibrate.judge_host_memory`):

| Criterion | Rule |
| --- | --- |
| repeatability | for each arm, standard deviation / mean of its increases ≤ 10 % |
| background noise | the idle range, and every run's absolute drift, ≤ 10 % of the smallest arm mean |
| comparability | for K-CF-D and N4J-CY, whose processes share no memory, \|increase − Σ `phys_footprint`\| / Σ `phys_footprint` ≤ 10 % in every run |

PostgreSQL runs are reported but not judged against their footprints. That they disagree is the
double counting the method exists to remove (S1-3).

**Proposed outcome:**

- **If the verdict is PASS,** the maintainer may adopt the method for PostgreSQL budget compliance
  (`PG_MEMORY_METHOD_VALIDATED` set in a reviewed change).
- **If it is FAIL,** budget compliance for PostgreSQL stays unresolved and the upper bound is
  reported (A4).

## After the window

1. The coordinating session resumes W3 and W4.
2. Records, hashes and the tool revision go to the S1 campaign directory.
3. A short S1 report to the maintainer, with each verdict shown as it came out.
