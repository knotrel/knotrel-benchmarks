# v1.5.0 qualification: storage blocks

Run state: `complete` (all blocks ran).

## Gates

| Block | Observations | Gated records | Oracle pairs | Wrong | Verdict |
| --- | --- | --- | --- | --- | --- |
| D-reg | 28 | 28 | 108915 | 0 | **PASS** |
| D3-gate | 12 | 12 | 47564 | 0 | **PASS** |
| D-reclaim | 3 | 0 | 0 | 0 | **PASS** |
| B-gate | 7 | 5 | 19682 | 0 | **PASS** |
| P1-gate | 3 | 6 | 23862 | 0 | **PASS** |

Overall gates: **PASS**.

## D-reg (deciding, paired, plan 4.4)

Complete pairs: 12 of 12 (candidate first in 6); interval [r(3), r(10)], coverage 96.14 %.

| Metric | cand median | ref median | median log ratio | interval | threshold | Class |
| --- | --- | --- | --- | --- | --- | --- |
| batches_per_s | 376.87 | 378.33 | -0.0374 | [-0.1028, +0.1670] | 0.0953 | **INCONCLUSIVE** |
| ack_p99_ns | 54051687.50 | 53935437.50 | -0.0017 | [-0.0540, +0.0579] | 0.2231 | **PASS** |
| log_bytes_per_batch | 1264.00 | 1264.00 | 0.0000 | [+0.0000, +0.0000] | — | **DESCRIPTIVE** |

## D3-gate (times descriptive)

| Arm/config | ready ms | replayed | segments before/after recovery | removed (server log) |
| --- | --- | --- | --- | --- |
| cand/compact-bfs-long | 301.57 | 43 | 5/5 | 0 |
| cand/compact-bfs-short | 87.97 | 17 | 1/1 | 0 |
| ref/compact-bfs-long | 237.01 | 43 | 2/2 | 0 |
| ref/compact-bfs-short | 76.06 | 17 | 1/1 | 0 |

## D-reclaim (descriptive)

- **ref/checkpoint_bytes=1048576**: checkpoints_published 222, segment_removal_events 0, data_dir_mib {first 12.21, peak 44.43, final 41.22}, wal_segments {max 1, final 1}, batches_per_s 390.13, write_p99_ms 52.92, checkpoint_to_first_removal_ms —, checkpoints_without_later_removal 222, removal_before_next_checkpoint 0, write_p99_during_checkpoint_ms 53.99, n_during 7677, write_p99_outside_checkpoint_ms 52.26, n_outside 15747, errors 0
- **cand/checkpoint_bytes=1048576**: checkpoints_published 24, segment_removal_events 95, data_dir_mib {first 8.10, peak 11.41, final 9.90}, wal_segments {max 9, final 7}, batches_per_s 330.90, write_p99_ms 63.23, checkpoint_to_first_removal_ms 75.61, checkpoints_without_later_removal 0, removal_before_next_checkpoint 24, write_p99_during_checkpoint_ms 56.44, n_during 805, write_p99_outside_checkpoint_ms 63.39, n_outside 19065, errors 0
- **cand/backup-hold**: checkpoints_published 8, segment_removal_events 30, data_dir_mib {first 8.11, peak 10.28, final 10.21}, wal_segments {max 9, final 8}, backup_ms 376.75, backup_duration_ms 339, segments_at_request 8, segments_max_during 9, segments_at_done 5, segments_1s_after_done 7, removals_during_backup 4, first_removal_after_done_ms 2543.64, removals_within_1s_after_done 0, checkpoints_during_backup 1, first_checkpoint_after_done_ms 2457.66

## B-gate

- **backup-100k**: observations 3, wall_ms 651.48, rss_peak_mib 55.64, statuses [201], gated_records 0, oracle_pairs 0, oracle_wrong 0, size_mib 11.32, write_p99_during_ms 23.26, write_p99_outside_ms 13.07, a5_exhausted 0
- **restore-100k**: observations 3, wall_ms 345.77, rss_peak_mib 85.86, statuses [201], gated_records 3, oracle_pairs 11728, oracle_wrong 0
- **replace-external-snapshot-100k**: observations 1, wall_ms 141.11, rss_peak_mib 129.25, statuses [200], gated_records 2, oracle_pairs 7954, oracle_wrong 0

## P1-gate

- observations 3, snapshot_ms 43.51, size_mib 4.10, catching_up_ms 44.19, ready_ms 44.88, gated_records 6, oracle_pairs 23862, oracle_wrong 0

