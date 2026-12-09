# v1.5.0 qualification: storage blocks

Run state: `complete` (all blocks ran).

## Gates

| Block | Observations | Gated records | Oracle pairs | Wrong | Verdict |
| --- | --- | --- | --- | --- | --- |
| D-reg | 0 | 0 | 0 | 0 | **NOT_RUN** |
| D3-gate | 0 | 0 | 0 | 0 | **NOT_RUN** |
| D-reclaim | 0 | 0 | 0 | 0 | **NOT_RUN** |
| B-gate | 0 | 0 | 0 | 0 | **NOT_RUN** |
| P1-gate | 0 | 0 | 0 | 0 | **NOT_RUN** |

Overall gates: **PASS**.

## C3 resident capacity (descriptive)

| Step | RSS MiB | KiB/graph | probe p99 ms (1 graph) | errors | swapins/outs | restart ready ms | owned ms | catalog KiB | safe |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| empty-1000-cand-cluster_off | 39.7 | 33.4 | 2.996 (2.692) | 0 | 0/0 | 27.33 | 30.17 | 103.6 | yes |
| empty-4000-cand-cluster_off | 87.5 | 20.6 | 2.778 (2.807) | 0 | 0/0 | 85.89 | 88.83 | 414.1 | yes |
| empty-10000-cand-cluster_off | 113.9 | 10.9 | 3.593 (2.795) | 0 | 0/0 | 219.40 | 221.71 | 1035.2 | yes |
| standalone-128-cand-cluster_off | 189.8 | 1437.7 | 3.743 (3.336) | 0 | 0/0 | — | — | — | yes |
| standalone-512-cand-cluster_off | 542.3 | 1065.2 | 3.752 (3.316) | 0 | 0/0 | — | — | — | yes |
| standalone-2048-cand-cluster_off | 1923.4 | 956.4 | 3.615 (3.171) | 0 | 0/0 | — | — | — | yes |
| empty-1000-ref-cluster_off | 881.5 | 895.3 | 2.799 (2.457) | 0 | 0/0 | 83.45 | 87.12 | 103.6 | yes |
| empty-1000-cand-cluster_on | 124.5 | 117.4 | 1.501 (2.200) | 0 | 0/0 | 37.05 | 28111.86 | 127.0 | yes |

Maximum safe N (measured): empty 10000, standalone 2048

- EXTRAPOLATION (linear in the RSS slope of the largest measured step; not a measurement): empty, 766429 graphs at 8 GiB (from N = 10000)
- EXTRAPOLATION (linear in the RSS slope of the largest measured step; not a measurement): standalone, 8758 graphs at 8 GiB (from N = 2048)

