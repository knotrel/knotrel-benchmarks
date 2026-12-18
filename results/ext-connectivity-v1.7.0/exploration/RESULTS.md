# Preliminary exploration, 2026-12-18 (NON-FORMAL)

**Non-formal.** These are not campaign measurements. They were taken at one client through Python
drivers, on 10k-node datasets, on a shared host, outside the window rules. Other sessions
were building at times: `out/host.jsonl` shows a 1-minute load up to 6.4. **They do not
compare products and must not be read or quoted as such.** They serve only to:

- select a query strategy within each product (PLAN.md 5.3, 5.4);
- evaluate the preregistered PG-BFS criterion (PLAN.md 5.3);
- check that every product starts, loads and answers correctly;
- find design issues before the freeze.

Authorized by the maintainer on 2026-12-18 (PLAN.md section 0, P5).

| | |
| --- | --- |
| Harness | [`explore.py`](explore.py), phases `gen`, `pg`, `neo4j`, `knotrel` (first run); `gen`, `pg`, `updates`, `g3` (rerun r2, below). Each phase waited for a load below 3 with no build process, and held the host lock directory while it ran. |
| Tools | `/Users/rt/workspace/knotrel/evidence/ext-connectivity-v1.7.0/tools/`, each with a `PROVENANCE.json` (source, published checksum, SHA-256) |
| Raw outputs | [`out/`](out/), checksums in [`out/SHA256SUMS`](out/SHA256SUMS). The working data (database directories) stay on the host under `evidence/ext-connectivity-v1.7.0/exploration-2026-12-18/work/`. |
| Datasets | five topologies at n = 10 000, seed 1518 ([`out/datasets.json`](out/datasets.json)). 200 queries per class, 30 warm-up calls per class. |
| Correctness | every answer of every candidate in every product equals the oracle's: **0 wrong answers** across all phases. |

## Datasets

| Topology | Edges | Components | Largest | Degree p50 / p99 / max | Classes available |
| --- | --- | --- | --- | --- | --- |
| sparse-d4 | 20 000 | 202 | 9 791 | 4 / 9 / 14 | Q+s, Q+l, Q− |
| sparse-d16 | 80 000 | 1 | 10 000 | 16 / 26 / 36 | Q+s, Q+l (no negative pair exists) |
| ring | 10 000 | 1 | 10 000 | 2 / 2 / 2 | Q+s, Q+l (no negative pair without cuts) |
| hub | 40 000 | 468 | 9 525 | 4 / 90 / 316 | Q+s, Q+l, Q− |
| fragmented | 14 900 | 100 | 100 | 3 / 8 / 13 | Q+s, Q+l, Q− |

## PostgreSQL: P1 (recursive CTE) and P2 (PL/pgSQL bidirectional BFS)

PostgreSQL 18.7 ran the G1 settings. `wal_sync_method` was confirmed as `fsync_writethrough`.
Median client latency in µs, one client:

| Topology | Class | P1 | P2 |
| --- | --- | --- | --- |
| sparse-d4 | Q+s / Q+l / Q− | 125 / 5 161 / 63 | 185 / 684 / 58 |
| sparse-d16 | Q+s / Q+l | 1 326 / 10 862 | 386 / 2 255 |
| ring | Q+s / Q+l | 65 / 10 789 | 158 / 476 698 |
| hub | Q+s / Q+l / Q− | 1 227 / 10 079 / 67 | 265 / 420 / 78 |
| fragmented | Q+s / Q+l / Q− | 83 / 103 / 163 | 171 / 228 / 494 |

**PG-BFS criterion (PLAN.md 5.3): met.** It required P2's median Q+l latency at most half
of P1's on at least 3 of the 5 topologies, with every answer correct:

| Topology | P2 / P1, median Q+l | At most 0.5? |
| --- | --- | --- |
| sparse-d4 | 0.133 | yes |
| sparse-d16 | 0.208 | yes |
| ring | 44.2 | no |
| hub | 0.042 | yes |
| fragmented | 2.23 | no |

3 of 5 topologies pass and every answer is correct, so under precision P3, **PG-BFS joins
G1.** P2 is much slower than P1 on `ring`: its visited-set difference costs O(levels ×
visited). The formal results will show that.

**P1 plans** (`out/pg.json`, `plans_P1`):
- index-only scans on both indexes, with `Heap Fetches: 0`;
- no sequential scan;
- early exit at the granularity of one BFS level. On hub Q+l, 8 528 of 9 525 nodes were
  reached before the match.

## Neo4j: S1 (`SHORTEST 1`), S2 (`ANY`), S3 (`shortestPath`)

Neo4j Community 2026.11.0 on Java 21.0.13.1. **All three plans use the `ShortestPath`
operator** (bidirectional BFS) after two `NodeUniqueIndexSeek` operators. None enumerates
paths, and none falls back to an exhaustive search.

**Warm-up dominated the first two runs.** With 30 warm-up calls, whichever candidate ran
first was 2–4× slower than the others. That happened with S1 first (`out/neo4j-S1S2S3.json`)
and with S3 first (`out/neo4j-S3S2S1.json`). The fair run pre-warms all candidates (10 rounds
of 50 queries per class), then measures two passes in opposite orders and averages them
(`out/neo4j-S2S3S1-prewarm.json`). Median µs:

| Topology | Class | S1 | S2 | S3 |
| --- | --- | --- | --- | --- |
| sparse-d4 | Q+s / Q+l / Q− | 248 / 279 / 237 | 247 / 284 / 240 | 261 / 294 / 252 |
| sparse-d16 | Q+s / Q+l | 274 / 297 | 275 / 297 | 286 / 310 |
| ring | Q+s / Q+l | 291 / 2 760 | 290 / 2 493 | 281 / 2 620 |
| hub | Q+s / Q+l / Q− | 238 / 233 / 248 | 249 / 248 / 246 | 265 / 275 / 236 |
| fragmented | Q+s / Q+l / Q− | 229 / 233 / 300 | 226 / 246 / 289 | 262 / 261 / 290 |

**Selection (PLAN.md 5.4 rule): S1.** It is fastest at the median in 7 of 13 cells, against
S2 in 4 and S3 in 2. Geometric mean against S1: S2 1.003×, S3 1.047×. S1 and S2 are
practically equal. S1 is also the current GQL-conformant form, which the Cypher manual
documents as the replacement for `shortestPath()`.

**GDS 2026.11 (free edition, shipped in `products/`).** It runs on Community:
`gds.license.state` reports no licence, so the free edition's limits apply. A full refresh at
10k takes about 0.02–0.23 s to project and 0.05–0.22 s for `wcc.write` (the first refresh
after a start is the slowest). Every label query answered correctly.

**Import and start.**
- `neo4j-admin database import full`: about 3.2–3.6 s.
- Start to Bolt: about 5–6 s.
- Uniqueness constraint: under 1 s.

## Knotrel 1.7.0 release binary

The binary hash matches the release metadata. Engine and persistence as reported by
`/v1/info`:

| Arm | Engine | Persistence | Load of 10k nodes + edges via `/v1/batch` | Restart |
| --- | --- | --- | --- | --- |
| K-CF-D | `cluster-forest` (experimental) | `wal` | 0.09–0.47 s | ready in 0.05–0.06 s; 50 answers after restart all correct |
| K-BFS-D | `compact-bfs` | `wal` | 0.09–0.45 s | same |
| K-CF-M | `cluster-forest` | none (standalone) | 0.02–0.08 s | — |

Median µs, one client, Python `http.client` on a kept-alive connection:

| Topology | Class | K-CF-D | K-BFS-D | K-CF-M |
| --- | --- | --- | --- | --- |
| sparse-d4 | Q+s / Q+l / Q− | 134 / 85 / 71 | 128 / 83 / 70 | 95 / 75 / 74 |
| sparse-d16 | Q+s / Q+l | 133 / 80 | 135 / 84 | 98 / 77 |
| ring | Q+s / Q+l | 112 / 78 | 122 / 160 | 97 / 76 |
| hub | Q+s / Q+l / Q− | 128 / 80 / 70 | 134 / 82 / 70 | 98 / 78 / 76 |
| fragmented | Q+s / Q+l / Q− | 123 / 78 / 71 | 122 / 79 / 75 | 90 / 74 / 74 |

Q+s ran first in every session and was the slowest class: the client and connection warm
up too. The latencies are close to the client's floor, so they say little about the engine.

## Findings that change the design (proposed in PLAN.md revision r2)

| # | Finding | Proposed change |
| --- | --- | --- |
| E1 | The PG-BFS criterion is met: PG-BFS joins G1 (P3). As a fourth G1 arm on its own process starts, G1 would need 16 windows. That exceeds the 26 h cap (about 30 h). | P2 runs **inside each PG-CTE observation**, in the same PostgreSQL process and on the same tables, for stages R1, R16 and M1. The order of P1 and P2 alternates by round. G1 stays a 3-arm Williams design with 8 windows. A round grows from about 10.5 to about 11.5 minutes, and a window to about 69 minutes. |
| E2 | Warm-up matters: Neo4j's JIT needed far more than 30 queries, and the first class run in a session was slower in every product. | The smoke windows check that warm-up is adequate for every arm: the R16 median in its first and last 5 s within 10 %. If it is not, the warm-up stage is lengthened before the freeze. Classes are interleaved within a stage (the trace already mixes them), never run in blocks. |
| E3 | Q− cost depends on which endpoint is first for one-directional traversal (P1). Starting in a small component returns at once; starting in the giant component reads all of it. | The trace draws the endpoint order at random, and Q− is reported in two sub-classes, Q−(small→large) and Q−(large→small). |
| E4 | Q+l on `ring` made P2 quadratic (fixed after the review, see the rerun below: now linear, still 14× slower than P1 on `ring` because every BFS level is one SQL statement). | The open-loop rates are computed from the G1 main arms (K-CF-D, PG-CTE, N4J-CY). PG-BFS runs at PG-CTE's rates, and its timeouts are results. |
| E5 | The Knotrel 1.7.0 release metadata still lists "in-memory ephemeral state (no persistence or recovery)", but durable mode works in the binary (restart recovery verified). | The report quotes the metadata and the verification. A product documentation issue may be opened (the measured binary is not changed). |
| E6 | Knotrel's default `max_pending_jobs` is 32, while the load tool allows up to 256 requests in flight. | Set to 256 after the independent review (REVIEW.md 6); `busy` answers are reported apart. |
| E7 | The distribution's JVM flags include `-XX:+AlwaysPreTouch`, so Neo4j's RSS includes the whole 2 GB heap from the start. | Memory accounting reports the heap in use (GC log) next to RSS, as planned. No change. |

## Not done in this exploration

- **Flush check (PLAN.md 5.6).** It needs `sudo fs_usage` by the maintainer.
- **The 20 % driver gate (D7).** The Rust load tool does not exist yet. The gate runs when its
  adapters do, before the freeze.
- **G3 at load.** The feasibility check below ran one dataset at one client. The feeder under
  load (freshness, backlog) is measured only in the formal G3 windows.

## Rerun r2 after the independent review (same day)

The independent review ([`../REVIEW.md`](../REVIEW.md)) changed the P2 function, the Q− sampling,
the PostgreSQL load path and timeouts, the Neo4j batch and GDS method, and the Knotrel limits. The
affected phases ran again with the r2 configuration, on a quiet host (load below 3, no build;
`out-r2/host.jsonl`). The harness's quiet check was also fixed: it had matched its own parent
shell's command line, so the first G3 attempt waited without running and was stopped. Raw
outputs: [`out-r2/`](out-r2/), checksums in [`out-r2/SHA256SUMS`](out-r2/SHA256SUMS). The
first-run outputs in `out/` are kept unchanged.

**Datasets.** Graphs and Q+s/Q+l pairs are identical to the first run (same seed and draw
order). Q− pairs are new: endpoints uniform over nodes, order randomized (REVIEW.md 1).

**PG-BFS criterion with the corrected P2 (linear work per level): met again.**

| Topology | P1 Q+l median (µs) | P2 Q+l median (µs) | P2/P1 | first run |
| --- | --- | --- | --- | --- |
| `sparse-d4` | 4 994 | 603 | 0.121 | 0.133 |
| `sparse-d16` | 11 168 | 1 949 | 0.174 | 0.208 |
| `ring` | 9 928 | 138 024 | 13.9 | 44.2 |
| `hub` | 10 218 | 355 | 0.035 | 0.042 |
| `fragmented` | 100 | 218 | 2.19 | 2.23 |

3 of 5 topologies at most 0.5, every answer correct: **met**, with the threshold unchanged.
On `ring`, P2 now does linear work but still runs one SQL statement per BFS level (about 3 750
levels for a Q+l pair), so it remains slower than P1 there; E4's rule (rates from the main arms)
still applies. Every P1 and P2 answer was correct in every class, with the per-session
`statement_timeout` of 2 s and the new load order (bare tables, `COPY`, constraints, `VACUUM`).

**Update paths against the oracle (new `updates` phase, REVIEW.md 8).** One deterministic script on
`sparse-d4`: 100 single operations, then 12 batches of 16 (each edge at most once per batch),
mixing links of absent pairs and cuts of present edges; then 492 connectivity checks (every
touched pair and 200 random pairs) against an oracle built from the final edge set (19 994 edges).

| Product | Counters / errors | Final edge set | Wrong answers |
| --- | --- | --- | --- |
| PostgreSQL G1 (single `INSERT`/`DELETE`, set-based `unnest` batches) | 0 mismatches | equal | P1 0, P2 0 |
| Neo4j (single statements, `CALL (o) { WHEN … }` batches) | 0 mismatches | equal | S1 0 (driver timeout 2 s) |
| Neo4j GDS (`wcc.mutate` on two generations, `gds.util.nodeProperty`) | — | — | generation 1: 0, generation 2: 0; no `comp` property in the store |
| Knotrel K-CF-M (`/v1/operations`, `/v1/batch`) | 0 errors | edge count 19 994 | 0 |

**G3 feasibility (PostgreSQL 18.7 logical → feeder 1.7.0 → Knotrel `source_managed`, `hub` 10k).**
`feeder check` passed. The snapshot import reached all 10 000 nodes and 40 000 edges with
`sync_status` `ready` 0.19 s after the feeder started. Queries: 0 wrong answers (Q+s, Q+l, Q−).
Visibility lag of 40 marker changes (20 links and 20 cuts, polled every 2 ms): median 9.6 ms,
range 6.5–12.8 ms. One client, idle source: this is a feasibility check, not the G3 freshness
result.
