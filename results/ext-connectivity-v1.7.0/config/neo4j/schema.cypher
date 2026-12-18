// Neo4j model (PLAN.md 5.4): (:V {id}) nodes, one [:E] relationship per undirected edge from the
// lower id to the higher, traversed in both directions. Created after neo4j-admin import.
CREATE CONSTRAINT v_id IF NOT EXISTS FOR (v:V) REQUIRE v.id IS UNIQUE;
