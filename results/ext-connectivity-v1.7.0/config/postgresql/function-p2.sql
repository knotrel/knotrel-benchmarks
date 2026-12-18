-- P2: bidirectional BFS in PL/pgSQL (PLAN.md 5.3, conditional arm PG-BFS).
-- Expands the smaller frontier first. Each level is one set-oriented statement: neighbours of the
-- frontier by the two indexes, minus the side's current and previous frontiers, then a hash-join test
-- against the other side's current frontier. Stops when the sides meet (true) or a frontier empties
-- (false).
--
-- Correctness (undirected graph, BFS layers L_k of one side): N(L_k) is contained in
-- L_{k-1} U L_k U L_{k+1}, so removing the current and previous layers yields exactly L_{k+1}; no full
-- visited set is needed. The two visited sets stay disjoint: a node of the new layer that the other
-- side had reached at an older layer j would have a neighbour in this side's frontier lying in the
-- other side's layers j-1..j+1, i.e. a node already shared, which the earlier checks exclude by
-- induction. Hence testing the new layer against the other side's current frontier detects every
-- meeting.
--
-- Cost per level is O(|frontier| + |previous frontier| + edges scanned), so the total is
-- O(nodes + edges) of the explored region; revision r1 of this file subtracted the whole visited set
-- at every level, which is quadratic on long paths (independent review, REVIEW.md finding 2).
CREATE OR REPLACE FUNCTION connected_bibfs(a bigint, b bigint) RETURNS boolean
LANGUAGE plpgsql STABLE AS $$
DECLARE
    fa bigint[] := ARRAY[a];   -- current frontier of side a
    fb bigint[] := ARRAY[b];
    pa bigint[] := '{}';       -- previous frontier of side a
    pb bigint[] := '{}';
    nxt bigint[];
    met boolean;
BEGIN
    IF a = b THEN
        RETURN true;
    END IF;
    LOOP
        IF cardinality(fa) = 0 OR cardinality(fb) = 0 THEN
            RETURN false;
        END IF;
        IF cardinality(fa) <= cardinality(fb) THEN
            SELECT coalesce(array_agg(n), '{}') INTO nxt FROM (
                SELECT e.target AS n FROM edges e WHERE e.source = ANY (fa)
                UNION
                SELECT e.source FROM edges e WHERE e.target = ANY (fa)
                EXCEPT
                SELECT unnest(fa || pa)
            ) s;
            SELECT EXISTS (SELECT 1 FROM unnest(nxt) x JOIN unnest(fb) y ON x = y) INTO met;
            IF met THEN RETURN true; END IF;
            pa := fa;
            fa := nxt;
        ELSE
            SELECT coalesce(array_agg(n), '{}') INTO nxt FROM (
                SELECT e.target AS n FROM edges e WHERE e.source = ANY (fb)
                UNION
                SELECT e.source FROM edges e WHERE e.target = ANY (fb)
                EXCEPT
                SELECT unnest(fb || pb)
            ) s;
            SELECT EXISTS (SELECT 1 FROM unnest(nxt) x JOIN unnest(fa) y ON x = y) INTO met;
            IF met THEN RETURN true; END IF;
            pb := fb;
            fb := nxt;
        END IF;
    END LOOP;
END;
$$;
