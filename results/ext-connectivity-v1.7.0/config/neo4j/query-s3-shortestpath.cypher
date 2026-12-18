// S3: legacy shortestPath() function (bidirectional BFS), still supported. $a <> $b.
MATCH (a:V {id: $a}), (b:V {id: $b})
OPTIONAL MATCH p = shortestPath((a)-[:E*]-(b))
RETURN p IS NOT NULL AS connected
