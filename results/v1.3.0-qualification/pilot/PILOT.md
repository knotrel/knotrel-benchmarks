# v1.3.0 qualification: pilot of the new blocks (preparatory)

**Preparatory, not part of the verdict.** This pilot was run to build and check the
tooling and to size the budget (plan section 7, amendment 1). It measured a development
state, not the frozen candidate, with one or two observations per arm, no warmup and no
balanced schedule. It decides nothing. The campaign's analyses and `REPORT.md` never use
these numbers, and the duration trial of plan section 9 is still run after the freeze.

| | |
| --- | --- |
| Server | knotrel `3d27e5a8bef32ed4f42688a99251a46a029708ca` (development state, not the candidate), `--release`, SHA-256 `ea08bfe5e39f63909cd47cf4819162c5b7d8c0b7317cc9b89342d51648fc9792` |
| Tools | this pull request's `tools/contention-probe` (revision 6) and `scripts/run_v130q_snapshot.py` |
| Host | the qualification host (Apple M3, 8 cores, 16 GB), not under campaign conditions |
| Date | 2026-11-30 |

## N1, snapshots (`--trial`: 2 pairs per engine, 100 000 nodes)

The whole run took 8.0 s. In every pair, the restore arm (restore plus catch-up) and the
rebuild arm reached the source's state and position: counts, `source_id`, `source_epoch`,
`source_position` `p0`, `sync_status` `ready`, and 3 977 oracle answers (2 000 sampled
pairs and 1 977 separation pairs). Only after that check were their times compared.

| Engine | Snapshot wall time, median | Restore-to-ready / rebuild-to-ready, median of 2 | Range |
| --- | --- | --- | --- |
| `compact-bfs` | 84 ms | 1.48 | 1.38–1.57 |
| `ett` | 79 ms | 1.08 | 1.01–1.16 |
| `hdt` | 76 ms | 1.03 | 0.98–1.09 |
| `cluster-forest` | 77 ms | 1.17 | 1.11–1.23 |

With 2 pairs there is no interval (6 are needed). On loopback at this size, restore plus
catch-up was not faster than the rebuild on any engine. That is an observation only:
N1 is descriptive (D3) and is measured with 6 pairs on the candidate.

Checksums of the trial files (on the host, `evidence/v130q-n1-trial-amend1/`, not
committed):

```text
3c648d2fffa2f4c5510bb09ad7cdbc5cae1cf4017294212e635f92ce381a0667  summary.json
fbd261924a871cf0176b14fb9d8bc713f31ceaca6b1faa192b63213d2126b762  raw.jsonl
3fee95309837f380d7fc7da8d240358052d77fd0ed19f57898214007f890b34c  record.json
fc690bffc70d0a208c53ec25846f3476e75acb89a56c0358e5c74908d56d83bd  schedule.json
08e579dd8222ae05c0b618598ebe1b447e00db5f18063fb97778333bfb872dd7  status.json
```

## N2 and N3, one observation per arm

The cell is `Mreg-standalone-off-read95-b8-c16-100k-none`, 1 s warmup and 3 s measured.
Each probe run took about 4.3 s.

| Arm | Check before the window | Throughput (req/s) | p99 | Server RSS after the window |
| --- | --- | --- | --- | --- |
| N2 authenticator off | `authentication` = `null` | 34 035 | 1.317 ms | — |
| N2 authenticator on | `authentication` = `gateway-identity` | 34 066 | 1.309 ms | — |
| N3 0 graphs | 0 created, 0 listed, 0 read back `active` | 34 465 | 1.334 ms | 35 440 KiB |
| N3 64 empty graphs | 64 created, 64 listed, 64 read back `active` | 34 072 | 1.334 ms | 88 496 KiB |

After setup, with the 64 empty graphs, the server RSS was 77 552 KiB, against 25 168 KiB
with none. That is about 0.8 MB per empty graph record. Single observations carry no
uncertainty estimate, and this figure is a smoke-test observation, not a result.
