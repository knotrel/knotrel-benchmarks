# Docker Desktop memory bound: short A/B (2026-12-17)

This is a profiling measurement for point 4 of
[#110](https://github.com/knotrel/knotrel-benchmarks/issues/110). It is not a qualification
window and decides no release. The outcome and the rule it supports are in
[`docs/qualification-host.md`](../../docs/qualification-host.md), section "Docker Desktop
memory".

- [`ANALYSIS.md`](ANALYSIS.md): the generated tables. Per step: Docker VM RSS and guest page
  cache. Per arm: the feeder metrics for steps 1–5 and 6–9, the spread within each block, and
  the memory and A15 swap activity of each block.
- [`FILES.sha256`](FILES.sha256): SHA-256 of every raw file, taken on the host. The raw data
  (1.4 MB) stays on the qualification host in `evidence/i110-docker-memory-ab-2026-12-17/`,
  pending archival in `knotrel/knotrel-qualification-evidence`.
- `ANALYSIS.md` SHA-256:
  `451543250e1aa0c3711c397709eb295b1f5fe41af8de65714120d6fe2c010235`.

## Protocol

| | |
|---|---|
| Host | Apple M3, 16 GB, AC power. Not rebooted: 402 MB of swap in use and 82–84 % free memory at the start of each block |
| Docker | Docker Desktop, engine 29.1.2, 8 CPUs. Block A: default memory (no `MemoryMiB`, guest 7 837 MiB). Block B: `MemoryMiB` 6144 (guest 5 925 MiB). The original settings were restored afterwards and checked against a copy |
| Order | A then B, each a fresh virtual machine (Docker quit before and after) |
| PostgreSQL | `start-test-postgres.sh 18` (pinned `postgres:18.7-alpine`) at Knotrel v1.7.0 |
| Load | 9 steps per block. Each step is one invocation of the v1.7.0 load tool with `LOAD_REPS=1`, `LOAD_FIXED_SECS=20` and `LOAD_CELLS=L2 G100k C=0,L2 G100k C=16,L2 G100k C=64`. Every observation uses a fresh database, server and feeder |
| Binaries | Knotrel `v1.7.0` (`cc2883c`), release builds: `knotrel-server` `53d4f05e…`, `knotrel-pg-feeder` `b0e895b9…`, `examples/load` `a9446b66…` |
| Tools | `scripts/monitor_window_memory.py` (no stop file, so both blocks ran to the end) and `scripts/window_conformity.py`, at knotrel-benchmarks `185be46b` |
| Duration | 18.2 and 18.0 minutes. A 1-step smoke block and a block A stopped after a change of design are kept on the host and excluded |

## Limits

- **One block per arm**, run in a fixed order, so block and order effects cannot be separated
  from the bound. Steps 1–5 serve as the control: there, the guest page cache stayed below
  2.3 GB in both blocks, and the bound cannot act.
- **The bound barely binds within 18 minutes.** The VM's RSS reached 6.3 GB in both arms.
- **The noise is large.** Step-to-step and block-to-block differences reach 20–28 % on C=16 and
  C=64. Effects below that cannot be detected.
- **Host side effect: none left.** Right after the blocks, Docker Desktop's disk image took
  8.1 GB on the host disk, up from 2.3 GB. When Docker was next started, it had no volume and
  no container from the blocks. Its disk image was back to 2.2 GB after Docker trimmed it.
  Nothing had to be removed.

## Revisions

- 2026-12-17, after #119: the "Limits" section first said that the blocks left four anonymous
  PostgreSQL volumes, waiting for removal. That was an inference from the v1.7.0
  `stop-test-postgres.sh`, not a check. The check found none, so the text above replaces it.
