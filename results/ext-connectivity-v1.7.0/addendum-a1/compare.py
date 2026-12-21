"""Addendum A1 equivalence check: compare two analyzer outputs on every cell except the resource
metrics of the short stage (default U-bridge). Usage: compare.py OLD.json NEW.json [STAGE]."""
import json, sys
RES = {"stack_cores_mean", "stack_cpu_s_per_ok", "stack_total_steady_bytes", "stack_total_upper_steady_bytes",
       "stack_rss_steady_bytes", "stack_disk_written_bytes", "file_cache_delta_bytes", "load_cores_mean",
       "host_anon_increase_steady_bytes"}
a, b = (json.load(open(p)) for p in sys.argv[1:3])
short = sys.argv[3] if len(sys.argv) > 3 else "U-bridge"
key = lambda c: (c["scope"], c["block"], c["dataset"], c["stage"], c["query_class"], c["metric"])
def strip(c):
    c = json.loads(json.dumps(c))
    for arm in c.get("arms", {}).values():
        for r in arm.get("rounds", []):
            r.pop("client_limited", None); r.pop("client_limited_reason", None)
    return c
A = {key(c): c for c in a["cells"]}; B = {key(c): c for c in b["cells"]}
excl = lambda k: k[3] == short and k[5] in RES
ka = {k for k in A if not excl(k)}; kb = {k for k in B if not excl(k)}
print("cells compared:", len(ka & kb), "| only old:", len(ka - kb), "| only new:", len(kb - ka))
diff = [k for k in ka & kb if strip(A[k]) != strip(B[k])]
print("cells that differ:", len(diff))
for k in diff[:10]: print("  ", k)
cl = sum(1 for k in ka & kb if k[3] == short for arm in A[k].get("arms", {}).values()
         for r in arm.get("rounds", []) if r.get("client_limited"))
print("short-stage rounds the old run flagged client_limited:", cl)
for top in ("exclusions", "windows", "insufficient_sample", "skipped_windows", "import", "g3_sensitivity", "tradeoff"):
    print(f"{top}: {'identical' if a.get(top) == b.get(top) else 'DIFFERENT'}")
sa = {(s['block'], s.get('topology'), s['group'], s['arm'], s['cells']): s for s in a['statements']}
sb = {(s['block'], s.get('topology'), s['group'], s['arm'], s['cells']): s for s in b['statements']}
for k in sorted(sa, key=str):
    x, y = sa[k], sb.get(k)
    if x != y:
        print("statement", k, x.get("statement"), x.get("classes"), "->", y and y.get("statement"), y and y.get("classes"))
print("statements identical:", sum(1 for k in sa if sa[k] == sb.get(k)), "of", len(sa))
