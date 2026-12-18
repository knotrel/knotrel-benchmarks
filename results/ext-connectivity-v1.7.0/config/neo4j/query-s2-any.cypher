// S2: ANY path selector, documented as a reachability test equivalent to SHORTEST 1. $a <> $b.
CYPHER 25
MATCH (a:V {id: $a}), (b:V {id: $b})
RETURN EXISTS { MATCH p = ANY (a)-[:E]-+(b) RETURN p } AS connected
