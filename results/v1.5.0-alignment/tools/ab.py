"""Interleaved short A/B: python3 ab.py OUT.json ROUNDS REF VAR1 VAR2 ... -- CELLSPEC...
Variant names map to bins/{h|c}-<name>. CELLSPEC: 'h|metric_path|args...' entries separated by ';;'."""
import json, math, random, subprocess, sys, os, statistics
S = os.path.join(os.path.dirname(os.path.abspath(__file__)), "work")
out, rounds, ref = sys.argv[1], int(sys.argv[2]), sys.argv[3]
i = sys.argv.index('--'); variants = [ref] + sys.argv[4:i]
cells = [c.split('|') for c in ' '.join(sys.argv[i+1:]).split(';;')]
rng = random.Random(20261208)
data = {}
for name, tool, path, args in [(c[0].strip(), c[1].strip(), c[2].strip(), c[3].split()) for c in cells]:
    data[name] = {v: [] for v in variants}; fps = set()
    for r in range(rounds + 1):
        order = variants[:]; rng.shuffle(order)
        for v in order:
            p = subprocess.run([f"{S}/bins/{tool}-{v}"] + args, capture_output=True, text=True, check=True)
            d = json.loads(p.stdout); fps.add(d.get('trace_fingerprint_fnv1a64') or d.get('edges_fingerprint'))
            x = d
            for k in path.split('.'): x = x[int(k)] if k.isdigit() else x[k]
            if r > 0: data[name][v].append(x)   # round 0 = warmup
    assert len(fps) == 1, (name, fps)
    print(f"## {name} ({rounds} rounds, fingerprint {fps.pop()})")
    for v in variants:
        med = statistics.median(data[name][v])
        if v == ref: print(f"  {v:10s} median {med/1e6:9.3f} ms"); continue
        lr = sorted(math.log(a / b) for a, b in zip(data[name][v], data[name][ref]))
        n = len(lr); lo, hi = lr[max(0, n//4 - 1)], lr[min(n-1, n - n//4)]
        f = lambda z: f"{(math.exp(z)-1)*100:+.1f}%"
        print(f"  {v:10s} median {med/1e6:9.3f} ms  vs {ref}: {f(statistics.median(lr))} [{f(lo)}, {f(hi)}]")
    sys.stdout.flush()
json.dump(data, open(out, 'w'))
