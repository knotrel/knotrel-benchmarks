# v1.2.0 release qualification: summary

Reference: v1.1.0. Plan: knotrel docs/releases/v1.2.0-qualification-plan.md, section 14 (attempt 3).

## Deciding items by outcome

| Outcome | Count | Items |
|---|---|---|
| DELEGATED_DONE | 4 | `B4`, `Q`, `Q-K4`, `V1` |
| INCONCLUSIVE | 5 | `K1-sustained-churn-blocks-v1-10000/workload_wall_ns`, `K2-d16-1000000/update_ns`, `K3-l2-t1/latency_p99_ns`, `K3-l2-t16/latency_p50_ns`, `K4-connectivity-compact-bfs-sequential/workload_wall_ns` |
| INCONCLUSIVE_DISCLOSED | 1 | `http_lifecycle_compact_bfs_small` |
| PASS | 87 | — |
| REGRESSION | 7 | `K1-sustained-churn-blocks-v1-100000/workload_wall_ns`, `K2-d4-1000000/update_ns`, `K3-l1-t1/latency_p50_ns`, `K3-l2-t1/latency_p50_ns`, `K3-l3-t1/latency_p50_ns`, `K3-s2-t1/latency_p99_ns`, `K3-s2-t16/latency_p99_ns` |
| TIMER_LIMITED | 8 | `K1-sustained-churn-path-v1-10000/workload_wall_ns`, `K3-s2-t1/latency_p50_ns`, `K3-s2-t16/latency_p50_ns`, `K4-compact-workspace-random/workload_wall_ns`, `K4-compact-workspace-sequential/workload_wall_ns`, `K4-connectivity-compact-bfs-random/workload_wall_ns`, `K4-connectivity-ett-random/workload_wall_ns`, `K4-connectivity-ett-sequential/workload_wall_ns` |
| UNRESOLVED | 3 | `http_standalone_batch_b1_compact_bfs`, `http_standalone_batch_b256_compact_bfs`, `http_standalone_batch_b64_compact_bfs` |

## Q3 (feeder catch-up under query load)

Mode: KNOTREL_MAX_CONCURRENT_QUERIES=4.

**PASS**. C=16 share 58.4% against 50% (pass); C=64 share 62.3% against 25% (pass).

Next step: #87 can close with the #180 ledger row (plan section 6.3).

Default mode (reported, not deciding): **FAIL**, C=16 49.5%, C=64 40.9%.

## Reported, cost and descriptive items (not deciding)

| Item | Role | Outcome |
|---|---|---|
| `Q/Q3` | reported | FAIL |
| `Q-K4/Q5` | cost | PASS |

## Feeder recovery and query cost (plan section 14.8)

| Mode | Candidate | Q3 share C=16 / C=64 | Q5 throughput ratio C=16 / C=64 | Q5 p99 ratio C=16 / C=64 |
|---|---|---|---|---|
| Q | 24c2602 | 49.5% / 40.9% | 44.227 / 45.646 | 0.018 / 0.019 |
| Q | 977e54d | 21.9% / 11.6% | 1.072 / 1.013 | 1.035 / 1.031 |
| Q-K4 | 24c2602 | 58.4% / 62.3% | 43.133 / 45.873 | 0.012 / 0.011 |
| Q-K4 | 977e54d | 55.5% / 54.9% | 0.851 / 0.880 | 0.294 / 0.292 |

## Items without a verdict on 977e54d (plan section 14.9)

| Item | 977e54d | Cause on 977e54d | 24c2602 |
|---|---|---|---|
| `B4-http-metrics-ops-compact-bfs-sparse-10000` | INCONCLUSIVE | window time [+1.58, +7.08] %, tolerance 6 % | MISSING |
| `http_lifecycle_compact_bfs_small` | INCONCLUSIVE_DISCLOSED | primary time_to_ready_ms [-20.2, +23.6] %, tolerance 10 % | INCONCLUSIVE_DISCLOSED |
| `http_standalone_batch_b1_compact_bfs` | UNRESOLVED | supporting request_latency_p99_ns [-42.1, +78.3] %, tolerance 25 % | UNRESOLVED |
| `http_standalone_batch_b256_compact_bfs` | UNRESOLVED | supporting sampled_max_rss_bytes [-0.23, +22.47] %, tolerance 20 % | UNRESOLVED |

## Missing evidence

- B4 (analyze_lifecycle_qualification.py output)
