# v1.2.0 release qualification: summary

Reference: v1.1.0. Plan: knotrel docs/releases/v1.2.0-qualification-plan.md, section 15 (attempt 4).

## Deciding items by outcome

| Outcome | Count | Items |
|---|---|---|
| DELEGATED_DONE | 3 | `Q`, `Q-K4`, `V1` |
| FAIL | 1 | `Q-K4/Q3` |
| INCONCLUSIVE | 4 | `K3-l1-t1/latency_p50_ns`, `K3-l2-t1/latency_p50_ns`, `K3-l3-t1/latency_p50_ns`, `K3-l3-t1/latency_p99_ns` |
| INCONCLUSIVE_DISCLOSED | 1 | `http_lifecycle_compact_bfs_small` |
| NOT_RUN | 7 | `B4`, `K2-d16-10000`, `K2-d16-100000`, `K2-d16-1000000`, `K2-d4-10000`, `K2-d4-100000`, `K2-d4-1000000` |
| PASS | 80 | — |
| TIMER_LIMITED | 11 | `K1-sustained-churn-blocks-v1-10000/workload_wall_ns`, `K1-sustained-churn-blocks-v1-100000/workload_wall_ns`, `K1-sustained-churn-path-v1-10000/workload_wall_ns`, `K3-s2-t1/latency_p50_ns`, `K3-s2-t16/latency_p50_ns`, `K4-compact-workspace-random/workload_wall_ns`, `K4-compact-workspace-sequential/workload_wall_ns`, `K4-connectivity-compact-bfs-random/workload_wall_ns`, `K4-connectivity-compact-bfs-sequential/workload_wall_ns`, `K4-connectivity-ett-random/workload_wall_ns`, `K4-connectivity-ett-sequential/workload_wall_ns` |
| UNRESOLVED | 2 | `http_standalone_batch_b1_compact_bfs`, `http_standalone_batch_b256_compact_bfs` |

## Q3 (feeder catch-up under query load)

Mode: KNOTREL_MAX_CONCURRENT_QUERIES=4.

**FAIL**. C=16 share 48.9% against 50% (fail); C=64 share 52.4% against 25% (pass).

Next step: #87 step B2: bounded concurrent query execution, designed and measured as an impact estimate against Q1-Q5 with unchanged thresholds (plan section 6.3).

Default mode (reported, not deciding): **PASS**, C=16 60.2%, C=64 47.7%.

## Reported, cost and descriptive items (not deciding)

| Item | Role | Outcome |
|---|---|---|
| `Q/Q3` | reported | PASS |
| `Q-K4/Q5` | cost | PASS |

## Feeder recovery and query cost (plan section 14.8)

| Mode | Candidate | Q3 share C=16 / C=64 | Q5 throughput ratio C=16 / C=64 | Q5 p99 ratio C=16 / C=64 |
|---|---|---|---|---|
| Q | 96c0689 | 60.2% / 47.7% | 47.257 / 45.051 | 0.017 / 0.020 |
| Q | 24c2602 | 49.5% / 40.9% | 44.227 / 45.646 | 0.018 / 0.019 |
| Q | 977e54d | 21.9% / 11.6% | 1.072 / 1.013 | 1.035 / 1.031 |
| Q-K4 | 96c0689 | 48.9% / 52.4% | 46.484 / 47.694 | 0.013 / 0.012 |
| Q-K4 | 24c2602 | 58.4% / 62.3% | 43.133 / 45.873 | 0.012 / 0.011 |
| Q-K4 | 977e54d | 55.5% / 54.9% | 0.851 / 0.880 | 0.294 / 0.292 |

## Attempt 3's seven REGRESSION items, against v1.1.0 (plan section 15.1)

| Item | 24c2602 | 96c0689 | Interval on 96c0689 |
|---|---|---|---|
| `K1-sustained-churn-blocks-v1-100000/workload_wall_ns` | REGRESSION [+26.1, +27.2] % | TIMER_LIMITED | [+4.9, +6.9] % |
| `K2-d4-1000000/update_ns` | REGRESSION [+12.7, +13.4] % | MISSING | — |
| `K3-l1-t1/latency_p50_ns` | REGRESSION [+17.3, +27.0] % | INCONCLUSIVE | [+1.9, +12.0] % |
| `K3-l2-t1/latency_p50_ns` | REGRESSION [+13.0, +31.9] % | INCONCLUSIVE | [-3.2, +10.9] % |
| `K3-l3-t1/latency_p50_ns` | REGRESSION [+16.2, +21.2] % | INCONCLUSIVE | [+1.6, +19.7] % |
| `K3-s2-t1/latency_p99_ns` | REGRESSION [+470.9, +499.3] % | PASS | [-49.8, -42.8] % |
| `K3-s2-t16/latency_p99_ns` | REGRESSION [+347.5, +461.1] % | PASS | [-52.3, -41.2] % |

## Items without a verdict on 24c2602 (plan section 15.4)

| Item | 24c2602 | 96c0689 |
|---|---|---|
| `B4-http-metrics-ops-compact-bfs-sparse-10000` | no class (B4 run refused: probes without a source revision) | MISSING |
| `http_lifecycle_compact_bfs_small` | INCONCLUSIVE_DISCLOSED (n = 24 and n = 48) | INCONCLUSIVE_DISCLOSED |
| `http_standalone_batch_b1_compact_bfs` | UNRESOLVED (n = 24), PASS (n = 48) | UNRESOLVED |
| `http_standalone_batch_b64_compact_bfs` | UNRESOLVED (n = 24) | PASS |
| `http_standalone_batch_b256_compact_bfs` | UNRESOLVED (n = 24), PASS (n = 48) | UNRESOLVED |

## Missing evidence

- B4 (analyze_lifecycle_qualification.py output)
