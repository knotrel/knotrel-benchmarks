# Independent review of `config/postgresql/updates-g3.sql` (deviation 5)

Date: 2026-12-19. Required by the maintainer's condition A8 (PLAN section 0, r3) before the freeze.

**Reviewer.** A separate reviewer agent that had not written the file. It received the SQL file, the
plan's sections on semantics, PostgreSQL configuration, updates and oracle rules, the feeder's
schema, publication and documentation, the G1 counterpart (`updates.sql`), and the load tool's
code that parses and runs the texts. It was given no conclusion. It read files only: it started no
database and ran no measurement.

**Verdict: ACCEPT WITH CHANGES.** The statements are correct against the feeder's schema, and the
feeder replicates each one as the intended single edge change. No change to the SQL statements was
required.

## What the review established

- **Schema.** Columns, types and constraints match the feeder's `knotrel_graph.edges`:
  - foreign keys to `nodes`;
  - `enabled` not null, default true;
  - primary key `(source, target)`;
  - `CHECK (source < target)`.

  Trace edges are canonical (s < t), and nodes are never added or removed, so no trace operation
  fails or silently does something else.
- **Replication.**
  - An INSERT with `enabled = true` becomes one link in the Knotrel index, and a DELETE becomes one
    cut.
  - The feeder accepts only replica identity DEFAULT or FULL; with DEFAULT, the old tuple carries
    the primary key, which is all the cut needs.
- **Batches.**
  - A batch is one transaction and set-based, mirroring the G1 statements.
  - Empty arrays and B = 1 are handled correctly; B = 1 uses the single statements, as the other
    arms do.
  - The order of INSERT and DELETE cannot matter, because a batch names each edge at most once.
- **Fairness.** The differences from G1 are the ones the plan mandates:
  - the feeder's schema is used unchanged;
  - `wal_level = logical` is counted as part of G3's cost;
  - commits wait for the local flush only, as in G1.

## Findings and their resolution

| # | Severity | Finding | Resolution |
| --- | --- | --- | --- |
| 1 | should fix | The header said the exploration ran these statements; it ran only the single link and cut, not the batch. | Header corrected: the batch is new and is checked against the oracle in S1. |
| 2 | should fix | The G3 batch path needs its oracle check (PLAN 10.5) before the freeze: row counts, final edge set in PostgreSQL and in the Knotrel index, answers after catch-up. | Added to S1 (`s1/PLAN.md`, check S1-7): B = 16 and B = 256, with an all-link batch and an all-cut batch. |
| 3 | should fix (load tool) | Row counts were compared after COMMIT, so a wrong batch became durable and replicated before being reported. A link of an existing edge (unique violation 23505) was reported as an error, not a mismatch. | Fixed in `xcomp load`, in the same pull request as this record: PostgreSQL batch counts are checked before COMMIT and a wrong batch is rolled back; 23505 on an update is a `mismatch`. The same applies to G1. A mismatch makes the observation NOT_EQUIVALENT, as before. |
| 4 | note | BEGIN and COMMIT in the file describe the transaction; the load tool opens and commits it itself. | Comment added to the file (and to `updates.sql`). |
| 5 | note | The secondary index differs: the feeder's schema has `(target)`, G1 has `(target, source)`. G3 maintains a slightly smaller index per update; G3 queries run in Knotrel. | To be stated in the report's limitations (PLAN 18). |
| 6 | note | The feeder applies a transaction's changes one by one, so Knotrel can briefly show part of a batch. | Query stages M1, M2 and MH send single updates only (checked on the traces). Stage L sends batches of 256 while its queries run: S1 checks stage L of PGK-F, and PLAN 10.4 (r3) states the rule. |
| 7 | note | The batch INSERT aliases the `unnest` columns where G1 uses `SELECT *`; harmless. | S1 records one `EXPLAIN` of both forms (check S1-7). |

Deviation 5 stays conditionally approved: findings 2, 6 and 7 are closed by S1.
