# Independent review of the #15 comparison (before the freeze)

| | |
| --- | --- |
| Required by | maintainer precision P4 (`PLAN.md`, section 0): independent review of the SQL and Cypher queries, the configurations and the fairness of the comparison |
| Reviewer | a fresh agent that had not seen the design discussion. It received the files (PLAN r1, `config/`, `exploration/`) and the questions, not the author's conclusions. It read files and documentation only, started no server and changed nothing. |
| Date | 2026-12-18 |
| Material reviewed | `PLAN.md` r1, `config/` as first drafted, `exploration/explore.py` and its outputs (`exploration/out/`, first run) |
| Resolution | `PLAN.md` r2 (proposed in the pre-freeze package), the `config/` files in this commit, and the rerun recorded in `exploration/RESULTS.md` |

Every finding is listed with the reviewer's severity, what was changed, and how the change was
checked. Nothing was dismissed. Where a finding was resolved differently from the reviewer's
suggestion, the reason is given.

## Findings and resolutions

| # | Severity | Finding (short) | Resolution | Checked by |
| --- | --- | --- | --- | --- |
| 1 | blocking | Q− pairs always started in the small component (194 of 200 `$1` endpoints isolated on `sparse-d4`), which favours PostgreSQL P1's one-directional traversal | Endpoint order randomized per pair (50/50), reported as two sub-classes Q−(small→large) and Q−(large→small). Endpoints drawn uniformly over nodes, so isolated nodes appear only in proportion to their share. PLAN 7.1; `explore.py` `queries()`. | rerun of `gen` and `pg` (RESULTS.md, rerun r2) |
| 2 | blocking | P2 subtracted the whole visited set at every level: quadratic on long paths (`ring` Q+l 44× slower than P1). Four G1 arms break the Williams design and the 75 min window | Function rewritten: `nxt = N(f_k) − (f_k ∪ f_{k−1})`, meeting tested against the other side's current frontier; correctness argument in the file header. The criterion was evaluated again on the fixed function, with its threshold unchanged. The four-arm problem was already resolved in r2 by running PG-BFS as extra stages inside each PG-CTE observation (PLAN 5.3, 11.1), so G1 keeps 3 arms × 6 permutations. | `pg` rerun (criterion, answers); `updates` phase (answers after churn) |
| 3 | blocking | `gds.wcc.write` is not atomic across nodes: a query can compare a new label with an old one | Refresher uses `gds.wcc.mutate` on a fresh in-memory graph per generation; the load tool switches its current generation atomically and drops a retired one once no query on it is in flight. Queries use `gds.util.nodeProperty`. The projection's lack of a snapshot is disclosed. PLAN 5.4; `config/neo4j/gds-refresh.cypher`. | `updates` phase: two generations queried against the oracle; no `comp` property in the store |
| 4 | blocking | Server-wide `db.transaction.timeout=2s` would cut index waits, refreshes, exports and backlog writes | Removed. The 2 s timeout is set per measured transaction by the driver. PLAN 5.4; `config/neo4j/neo4j-overrides.conf`. | `updates` phase runs S1 with the driver timeout |
| 5 | should fix | PostgreSQL had no statement timeout and Knotrel's request timeout was 30 s, while Neo4j stops at 2 s | `statement_timeout = 2s` set by the load tool on measured sessions only; `KNOTREL_REQUEST_TIMEOUT_MS=2000`. PLAN 5.2, 5.3. | `pg` and `updates` phases run with it |
| 6 | should fix | Knotrel's queue of 32 pending jobs answers `busy` where the others queue | `KNOTREL_MAX_PENDING_JOBS=256`, the load tool's limit in flight; `busy` reported apart. PLAN 5.2. | configuration; smoke window |
| 7 | should fix | Knotrel closes idle keep-alive connections after 5 s | `KNOTREL_HEADER_READ_TIMEOUT_MS=60000`. PLAN 5.2. | configuration; smoke window |
| 8 | should fix | No update path had been exercised; the Cypher `UNION` batch relied on undefined behaviour | New `updates` exploration phase: the same deterministic script (single links and cuts, then batches of 16 with each edge at most once) on PostgreSQL, Neo4j and Knotrel, with every affected-row count or update counter, the final edge set and the answers checked against the oracle. Cypher batch uses `CALL (o) { WHEN … THEN … ELSE … }`. PLAN 5.4, 10.5. | `updates` phase (RESULTS.md, rerun r2) |
| 9 | should fix | PostgreSQL batches were B statements, Neo4j's one | Set-based batch: one `INSERT … SELECT FROM unnest` and one `DELETE … USING unnest` per transaction. PLAN 5.3; `config/postgresql/updates.sql`. | `updates` phase |
| 10 | should fix | No retry policy for transient errors of concurrent writers | Predeclared: one immediate retry of an update after a documented transient error (Neo4j `TransientError`, PostgreSQL serialization failure or deadlock, Knotrel `busy`); latency from the first intended send; retries counted apart; queries never retried. PLAN 8.2. | protocol text |
| 11 | should fix | PostgreSQL relies on the OS file cache, which no stack budget counts; the recursive union's hash table does not spill | `shared_buffers` 2 GB; the OS file-cache change per stage is reported apart; the non-spilling hash table is stated, with peak memory showing its effect. PLAN 5.3, 9.2. | configuration; smoke window validates the memory method |
| 12 | should fix | Keys and indexes existed before `COPY`; `max_connections` had no room for monitoring | Bare tables, `COPY`, then `config/postgresql/constraints.sql`, then `VACUUM (ANALYZE)`; `max_connections = 80`. PLAN 5.3. | `pg` and `updates` phases use this load path |
| 13 | should fix | Fixed class and candidate order; the Cypher candidates were within 5–10 %, so "fastest median" would pick on noise | Tie rule: within 10 % of the fastest is a tie, which goes to S1. **Disclosed as added after the exploration data;** it does not change the outcome (S1 was the fastest). Classes interleaved in formal stages. PLAN 5.4, 7.1. | protocol text; outcome unchanged |
| 14 | should fix | The 1.5-core load-tool cap would mostly invalidate the fastest arm's stages | Such a stage is **CLIENT_LIMITED**: throughput reported as a lower bound, latencies reported but kept out of ratios and classes. INVALID is kept for interference and early ends. PLAN 9.4. | protocol text; calibrated in the smoke window |
| 15 | should fix | A back-to-back GDS refresh burns cores continuously | Declared as the arm's maximum-freshness operating point; CPU and freshness reported together. PLAN 5.4. | protocol text |
| 16 | minor | (a) Q+l definition differed from the code; (b) 20 sources only; (c) `forbid_exhaustive_shortestpath` is inert; (d) Java 21 or 25; (e) the harness leaked `KNOTREL_*` variables; (f) full `PROFILE` arguments; (g) Neo4j page-cache warm-up profiles | (a) PLAN 7.1 now states the code's rule, `≥ max(q75, 5)`. (b) formal traces draw a uniform source per pair. (c) setting removed and the reason stated. (d) kept Temurin 21: the distribution's `neo4j.conf` enables the Lucene vector provider up to Java feature version 25, so 21 and 25 are both in range; 21 is what was downloaded and verified; recorded at freeze. (e) `explore.py` builds the Knotrel environment without inherited `KNOTREL_*` variables. (f) the smoke window records full `PROFILE` output (rows, db hits) for S1; the exploration kept operator names only, which suffices for the selection rule. (g) page-cache warm-up on restart is not configured in Community; the runner records that the pristine copy has no warm-up profile, every arm gets the same 15 s warm-up stage, and no product-specific pre-load is used (PLAN 8.1). The OS cache is not purged between arms (`purge` needs administrator rights); cold-start costs are measured in block I instead. | (e) rerun phases; others protocol text |

## What the reviewer checked and found sound

- **P1 SQL:** `UNION` deduplication terminates on cycles; the `EXISTS` early exit is
  confirmed (the CTE scan stops at the match); index-only scans on both indexes with zero heap
  fetches and no sequential scan; the generic plan is safe.
- **P2 semantics:** `a = b`, isolated nodes, empty frontiers and termination are handled;
  `STABLE` makes one call read one snapshot.
- **PostgreSQL settings:** `fsync_writethrough` also applies to data-file flushes on Darwin and
  was verified active; the G2 rationale is right (`synchronous_commit` barely matters for
  unlogged-only commits); the G3 logical-decoding settings, `jit = off` and no parallel workers
  are sensible.
- **Neo4j:** all three candidates plan to a bidirectional `ShortestPath` with unique-index
  seeks and no path enumeration; the model and constraint are appropriate; a 2 GB heap plus a
  2 GB page cache fits the budget.
- **Oracle answers:** zero wrong answers across all arms and topologies in the first run;
  Knotrel's durable restart recovered correctly.
- **Statistics:** the order-statistic coverage figures (96.9 % for n = 6, 99.2 % for n = 8) and
  the Williams balance for three arms are correct.
- **Design choices:** the native layout and the reasons for it; keeping GDS seeding out
  because of deletions; the descriptive-only trade-off view across groups.
