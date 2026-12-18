// S1: SHORTEST 1 with an undirected quantified relationship (Cypher 25). $a <> $b.
CYPHER 25
MATCH (a:V {id: $a}), (b:V {id: $b})
RETURN EXISTS { MATCH p = SHORTEST 1 (a)-[:E]-+(b) RETURN p } AS connected
