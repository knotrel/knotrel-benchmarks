"""Byte size of the PostgreSQL feeder's import body (integrations/postgres-feeder/src/knotrel.rs,
`import`) for a G3 load of a dataset: serde_json compact; every node active (a JSON string), every edge
enabled ({"source","target"}); the nodes are nodes.csv plus the trace markers (pg_load_g3)."""
import json, sys
camp, ds = sys.argv[1], sys.argv[2]
markers = json.loads(open(f"{camp}/traces/{ds}.jsonl").readline())["markers"]
ids = open(f"{camp}/datasets/{ds}/nodes.csv").read().split() + [str(m) for m in markers]
assert all(i.isdigit() and (i == "0" or i[0] != "0") for i in ids)
nodes = sum(len(i) + 2 for i in ids) + max(len(ids) - 1, 0) + 2
edges, n = 2, 0
with open(f"{camp}/datasets/{ds}/edges.csv") as f:
    for ln in f.read().split():
        s, t = ln.split(",")
        edges += len('{"source":"","target":""}') + len(s) + len(t) + (1 if n else 0); n += 1
# Envelope: keys and the other fields (ids of at most ~100 bytes each; position at most 256 bytes).
envelope_max = 1024
body = nodes + edges
print(json.dumps({"dataset": ds, "nodes": len(ids), "edges": n, "nodes_bytes": nodes, "edges_bytes": edges,
                  "body_bytes_min": body, "body_bytes_max": body + envelope_max,
                  "MiB": round(body / 2**20, 2)}))
