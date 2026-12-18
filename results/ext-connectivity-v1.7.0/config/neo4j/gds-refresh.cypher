// N4J-GDS refresher loop (PLAN.md 5.4), run back to back for as long as the arm runs.
// Labels live in GDS in-memory graphs, never written back to the store, so a refresh never exposes a
// half-written labelling (gds.wcc.write is not atomic across nodes; REVIEW.md 3). The refresher
// projects a new graph under a fresh name, mutates it, then the load tool switches its current-graph
// name atomically (one reference swap in the client). An old graph is dropped once no query that
// started on it is still in flight (reference count in the client).
// Disclosed: a Cypher projection reads the store while writers run, so one labelling is not a
// snapshot of a single committed state; its freshness is bounded by the projection's start and end.
// 1. project and label ($g = 'g<generation>')
CALL gds.graph.project($g, 'V', {E: {orientation: 'UNDIRECTED'}}) YIELD nodeCount, relationshipCount;
CALL gds.wcc.mutate($g, {mutateProperty: 'comp'}) YIELD componentCount, nodePropertiesWritten;
// 2. (client) current := $g
// 3. drop a retired generation
CALL gds.graph.drop($old) YIELD graphName;
// Query of the arm, on the current generation $g.
MATCH (a:V {id: $a}), (b:V {id: $b})
RETURN gds.util.nodeProperty($g, a, 'comp') = gds.util.nodeProperty($g, b, 'comp') AS connected;
