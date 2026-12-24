#!/usr/bin/env python3
"""Count the update requests of the high mixed load, per round, from the evidence package.

Reads the K-CF-D observations of the G1 and G1-R windows in the package archives, after checking
each archive against the package's SHA256SUMS, and writes scripts/mh-updates.json. As in the frozen
analyzer, a unit uses its one attempt with status OK. Nothing is written into the package.

Run it from the package directory:

    python3 -I <paper directory>/scripts/mh_counts.py
"""
import hashlib
import json
import re
import subprocess
import sys
import tarfile
from pathlib import Path

pkg = Path.cwd()
sums = dict(reversed(line.split()) for line in (pkg / "SHA256SUMS").read_text().splitlines())
NAMES = ("formal-s2-2026-12-20.tar.zst", "formal-s3-2026-12-21.tar.zst", "formal-s4-2026-12-21.tar.zst")
WANT = re.compile(r"windows/f-g1-(?:r-)?([\w-]+)/obs/\d+-K-CF-D-r(\d)(?:-a(\d))?/(observation|load/MH\.summary|load/U-B1\.summary)\.json$")
units = {}
for name in NAMES:
    path = pkg / "data" / name
    if hashlib.sha256(path.read_bytes()).hexdigest() != sums[f"data/{name}"]:
        sys.exit(f"{name}: checksum differs")
    with path.open("rb") as archive, subprocess.Popen(["zstd", "-dc"], stdin=archive, stdout=subprocess.PIPE) as p, tarfile.open(fileobj=p.stdout, mode="r|") as tar:
        for member in tar:
            m = WANT.search(member.name)
            if m and member.isfile():
                units.setdefault((m[1], int(m[2]), int(m[3] or 0)), {})[m[4].split("/")[-1]] = json.load(tar.extractfile(member))
        p.stdout.read()
graphs = {}
for (ds, rnd, attempt), u in sorted(units.items()):
    if u["observation"]["status"] != "OK":
        continue
    s, out = u["MH.summary"], u["MH.summary"]["outcomes"]
    row = {"round": rnd, "attempt": attempt, "seconds": s["window"]["seconds"], "requests": s["requests"],
           "not_sent": sum(o.get("not_sent", 0) for o in out.values()), "skipped": sum(o.get("skipped", 0) for o in out.values()),
           "ok": s["ok_requests"], "updates": sum(out["update"].values()), "updates_ok": out["update"]["ok"],
           "one_writer_updates_per_s": u["U-B1.summary"]["update_ops_per_s"]}
    assert s["ok_update_ops"] == row["updates_ok"] and row["requests"] == row["ok"] + row["not_sent"] + row["skipped"], (ds, rnd)
    graphs.setdefault(ds, []).append(row)
assert len(graphs) == 11 and all([r["round"] for r in g] == list(range(6)) for g in graphs.values())
(Path(__file__).parent / "mh-updates.json").write_text(json.dumps(
    {"archives": {n: sums[f"data/{n}"] for n in NAMES}, "arm": "K-CF-D", "stage": "MH", "graphs": graphs}, indent=1) + "\n")
