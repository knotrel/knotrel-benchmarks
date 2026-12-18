-- G3 (PGK-F) updates on the feeder's reference schema (knotrel_graph, unchanged), the same statements
-- the exploration used (exploration/explore.py, phases g3 and updates). Every link names an absent
-- edge and every cut a present one; s < t; all nodes stay active and all edges enabled (PLAN.md 4).
-- The load tool checks the affected-row count of every statement, as for updates.sql.
-- link
INSERT INTO knotrel_graph.edges (source, target, enabled) VALUES ($1, $2, true);
-- cut
DELETE FROM knotrel_graph.edges WHERE source = $1 AND target = $2;
-- Batch of B updates in one transaction, set-based, as in updates.sql.
BEGIN;
INSERT INTO knotrel_graph.edges (source, target, enabled)
SELECT s, t, true FROM unnest($1::bigint[], $2::bigint[]) AS l(s, t);
DELETE FROM knotrel_graph.edges e USING unnest($3::bigint[], $4::bigint[]) AS c(s, t)
 WHERE e.source = c.s AND e.target = c.t;
COMMIT;
