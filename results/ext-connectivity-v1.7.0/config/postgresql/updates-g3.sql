-- G3 (PGK-F) updates on the feeder's reference schema (knotrel_graph, unchanged). The single link and
-- cut match the statements the exploration ran (exploration/explore.py, phase g3); the batch is new in
-- this revision and is checked against the oracle in S1 (independent review, 2026-12-19). Every link names an absent
-- edge and every cut a present one; s < t; all nodes stay active and all edges enabled (PLAN.md 4).
-- The load tool checks the affected-row count of every statement, as for updates.sql.
-- link
INSERT INTO knotrel_graph.edges (source, target, enabled) VALUES ($1, $2, true);
-- cut
DELETE FROM knotrel_graph.edges WHERE source = $1 AND target = $2;
-- Batch of B updates in one transaction, set-based, as in updates.sql. BEGIN and COMMIT describe the
-- transaction: the load tool opens and commits it itself (READ COMMITTED, as in every arm) and checks
-- the affected-row counts before COMMIT.
BEGIN;
INSERT INTO knotrel_graph.edges (source, target, enabled)
SELECT s, t, true FROM unnest($1::bigint[], $2::bigint[]) AS l(s, t);
DELETE FROM knotrel_graph.edges e USING unnest($3::bigint[], $4::bigint[]) AS c(s, t)
 WHERE e.source = c.s AND e.target = c.t;
COMMIT;
