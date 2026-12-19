-- Updates (PLAN.md 7.2). Every link names an absent edge and every cut a present one; s < t.
-- The load tool checks the affected-row count of every statement: 1 per link, 1 per cut (REVIEW.md 8).
-- link
INSERT INTO edges (source, target) VALUES ($1, $2);
-- cut
DELETE FROM edges WHERE source = $1 AND target = $2;
-- Batch of B updates in one transaction, set-based (REVIEW.md 9). A batch names each edge at most
-- once, so links and cuts commute inside it. $1/$2 are the links' endpoint arrays, $3/$4 the cuts'.
-- The affected-row counts must equal the array lengths; the load tool checks them before COMMIT.
BEGIN;
INSERT INTO edges (source, target) SELECT * FROM unnest($1::bigint[], $2::bigint[]);
DELETE FROM edges e USING unnest($3::bigint[], $4::bigint[]) AS c(s, t)
 WHERE e.source = c.s AND e.target = c.t;
COMMIT;
