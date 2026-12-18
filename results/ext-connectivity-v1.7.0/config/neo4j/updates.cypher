// Updates (PLAN.md 7.2). Every link names an absent edge and every cut a present one; s < t.
// The load tool checks the update counters of every statement: 1 relationship created per link,
// 1 deleted per cut (REVIEW.md 8).
// link
MATCH (a:V {id: $s}), (b:V {id: $t}) CREATE (a)-[:E]->(b);
// cut
MATCH (:V {id: $s})-[r:E]->(:V {id: $t}) DELETE r;
// Batch of B updates in one transaction: $ops = [{op: 'link'|'cut', s, t}, ...], applied in list
// order. A batch names each edge at most once, so order inside a batch cannot change the result.
// Conditional subquery (Cypher 25 WHEN), one branch per row.
UNWIND $ops AS o
CALL (o) {
  WHEN o.op = 'link' THEN
    MATCH (a:V {id: o.s}), (b:V {id: o.t}) CREATE (a)-[:E]->(b)
  ELSE
    MATCH (:V {id: o.s})-[r:E]->(:V {id: o.t}) DELETE r
};
