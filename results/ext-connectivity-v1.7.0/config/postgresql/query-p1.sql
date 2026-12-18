-- P1: connectivity by indexed recursive CTE (PLAN.md 5.3). $1 = a, $2 = b, a <> b.
-- UNION deduplicates reached nodes, so the recursion stops on cycles; EXISTS stops at the first
-- match because a WITH query is evaluated only as far as its parent fetches rows.
WITH RECURSIVE reach(n) AS (
    SELECT $1::bigint
  UNION
    SELECT nb.n
    FROM reach r
    CROSS JOIN LATERAL (
        SELECT e.target FROM edges e WHERE e.source = r.n
        UNION ALL
        SELECT e.source FROM edges e WHERE e.target = r.n
    ) AS nb(n)
)
SELECT EXISTS (SELECT 1 FROM reach WHERE n = $2::bigint);
