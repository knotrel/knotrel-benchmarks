#!/usr/bin/env python3
"""The remainder of S1 check S1-7 (#15, G3 batch path; ``results/ext-connectivity-v1.7.0/s1/PLAN.md``).

    xcomp_s17.py trace   --dataset DIR/<id> --trace FILE --out FILE [--seed N]
    xcomp_s17.py explain --camp DIR --dataset ID --out FILE

S1 checked PGK-F's batch statements with the frozen traces' U-B16 and U-B256 stages, whose
batches all mix links and cuts. Two cases were left:

1. **Links-only and cuts-only batches.** ``trace`` writes a copy of a frozen trace with two more
   ``cycle`` stages, ``U-L16`` and ``U-L256``. Their forward batches are links only, of node pairs
   absent from the dataset, drawn deterministically from ``--seed``. A cycle replays the inverse of
   every forward batch in reverse order, so the second half consists of cuts-only batches and the
   stage returns to the pristine state. One non-formal observation of PGK-F with a plan of these
   two stages runs every batch through the load tool, which checks the affected-row count of every
   statement. The runner's final check then compares both edge sets, PostgreSQL's export and
   Knotrel's sampled answers, with the oracle. The frozen trace itself is not changed: the output
   is a new file with its own SHA-256, used only for this step.
2. **``EXPLAIN`` of the batch INSERT in both forms** (independent review of the G3 updates,
   finding 7): the G3 form, which aliases the ``unnest`` columns, on the feeder schema (pristine
   ``pg-g3``), and the G1 form (``SELECT *``) on the G1 schema (pristine ``pg-g1``). For each, the
   batch DELETE too, and the plans with 16 and 256 elements (custom plans) and the generic plan.
   ``EXPLAIN`` without ``ANALYZE`` executes nothing. ``explain`` starts each pristine copy's
   PostgreSQL from a clone under ``--out``'s directory, writes the plans to ``--out`` (JSON),
   and stops it.

Neither step is a measurement. ``explain`` takes the host lock like every runner step that
starts a product.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))
from cli_paths import confined, confined_directory  # noqa: E402

#: (stage name, batch size, forward batches). 8 × 16 and 2 × 256 forward updates.
STAGES: Tuple[Tuple[str, int, int], ...] = (("U-L16", 16, 8), ("U-L256", 256, 2))


def read_dataset(d: Path) -> Tuple[List[int], Set[Tuple[int, int]]]:
    nodes = [int(x) for x in (d / "nodes.csv").read_text().split()]
    edges = set()
    for line in (d / "edges.csv").read_text().split():
        a, b = map(int, line.split(","))
        edges.add((min(a, b), max(a, b)))
    return nodes, edges


def absent_pairs(nodes: Sequence[int], edges: Set[Tuple[int, int]], count: int, seed: int) -> List[Tuple[int, int]]:
    """``count`` distinct node pairs (s < t) that are not edges, drawn with ``random.Random(seed)``."""
    rng = random.Random(seed)
    out: List[Tuple[int, int]] = []
    seen: Set[Tuple[int, int]] = set()
    while len(out) < count:
        a, b = rng.choice(nodes), rng.choice(nodes)
        if a == b:
            continue
        e = (min(a, b), max(a, b))
        if e in edges or e in seen:
            continue
        seen.add(e)
        out.append(e)
    return out


def links_only_stages(nodes: Sequence[int], edges: Set[Tuple[int, int]], seed: int) -> List[List[Dict[str, Any]]]:
    """The JSONL lines (header first, then ops) of each stage of :data:`STAGES`."""
    total = sum(b * k for _, b, k in STAGES)
    pairs = absent_pairs(nodes, edges, total, seed)
    out, i = [], 0
    for name, b, k in STAGES:
        forward = []
        for _ in range(k):
            forward.append([["l", s, t] for s, t in pairs[i:i + b]])
            i += b
        inverse = [[["c", s, t] for _, s, t in batch] for batch in reversed(forward)]
        ops = [{"u": batch} for batch in forward + inverse]
        out.append([{"stage": name, "kind": "cycle", "ops": len(ops), "batch": b, "counts": {}}] + ops)
    return out


def write_trace(dataset: Path, trace: Path, out: Path, seed: int) -> Dict[str, Any]:
    nodes, edges = read_dataset(dataset)
    lines = trace.read_text().splitlines()
    header = json.loads(lines[0])
    if header.get("dataset", {}).get("id") != dataset.name:
        raise SystemExit(f"{trace} is not a trace of {dataset.name}")
    stages = links_only_stages(nodes, edges, seed)
    header["stages"] = list(header["stages"]) + [s[0]["stage"] for s in stages]
    header["s1_7"] = {"derived_from_sha256": hashlib.sha256(trace.read_bytes()).hexdigest(), "seed": seed,
                      "added_stages": [s[0]["stage"] for s in stages]}
    body = [json.dumps(header, separators=(",", ":"))] + lines[1:]
    for s in stages:
        body += [json.dumps(x, separators=(",", ":")) for x in s]
    out.write_text("\n".join(body) + "\n")
    return {"out": str(out), "sha256": hashlib.sha256(out.read_bytes()).hexdigest(),
            "stages": {s[0]["stage"]: {"ops": s[0]["ops"], "batch": s[0]["batch"]} for s in stages}}


def statements(sql: str) -> List[str]:
    text = "\n".join(line for line in sql.splitlines() if not line.lstrip().startswith("--"))
    return [s.strip() for s in text.split(";") if s.strip()]


def explain_sql(insert: str, delete: str, sizes: Sequence[int] = (16, 256)) -> List[Tuple[str, str]]:
    """``(label, SQL)`` pairs that EXPLAIN the batch statements without executing them."""
    out = [("prepare", f"PREPARE ins(bigint[], bigint[]) AS {insert}"),
           ("prepare", f"PREPARE del(bigint[], bigint[], bigint[], bigint[]) AS {delete}")]
    for n in sizes:
        # EXECUTE takes no subquery as a parameter, so the array is a literal constant.
        arr = "'{" + ",".join(str(g) for g in range(1, n + 1)) + "}'::bigint[]"
        empty = "ARRAY[]::bigint[]"
        out.append((f"insert, {n} links, custom plan", f"EXPLAIN (VERBOSE, COSTS) EXECUTE ins({arr}, {arr})"))
        out.append((f"delete, {n} cuts, custom plan",
                    f"EXPLAIN (VERBOSE, COSTS) EXECUTE del({empty}, {empty}, {arr}, {arr})"))
    out.append(("generic plans", "SET plan_cache_mode = force_generic_plan"))
    arr = "ARRAY[1]::bigint[]"
    out.append(("insert, generic plan", f"EXPLAIN (VERBOSE, COSTS) EXECUTE ins({arr}, {arr})"))
    out.append(("delete, generic plan", f"EXPLAIN (VERBOSE, COSTS) EXECUTE del({arr}, {arr}, {arr}, {arr})"))
    return out


def explain(camp: Path, dataset: str, out: Path) -> Dict[str, Any]:
    import run_xcomp_window as rw  # starts products; imported only here

    tools = rw.default_tools()
    products = rw.Products(tools, camp)
    result: Dict[str, Any] = {"dataset": dataset, "forms": {}}
    forms = (("G3 (feeder schema, aliased unnest)", "pg-g3", rw.CONFIG / "postgresql/updates-g3.sql", "xcomp"),
             ("G1 (SELECT *)", "pg-g1", rw.CONFIG / "postgresql/updates.sql", "xcomp"))
    with rw.HostLock(f"S1-7 EXPLAIN {dataset}", "s1-7-explain"):
        for label, pristine, sql_file, db in forms:
            st_ = statements(sql_file.read_text())
            if len(st_) != 6 or st_[2] != "BEGIN" or st_[5] != "COMMIT":
                raise SystemExit(f"{sql_file}: expected link, cut, BEGIN, insert, delete, COMMIT")
            work = out.parent / f"explain-{pristine}"
            rw.clone_tree(camp / "pristine" / pristine / dataset, work)
            st = rw.Stack(f"explain-{pristine}", out.parent / "logs")
            try:
                products.pg_start(st, work / "pg")
                dbs = products.psql("postgres", "SELECT datname FROM pg_database WHERE NOT datistemplate").split()
                target = db if db in dbs else next(d for d in dbs if d != "postgres")
                script = ";\n".join(sql for _, sql in explain_sql(st_[3], st_[4])) + ";\n"
                tmp = out.parent / f"explain-{pristine}.sql"
                tmp.write_text(script)
                text = products.psql(target, stdin=tmp)
                result["forms"][label] = {"pristine": pristine, "database": target,
                                          "insert": st_[3], "delete": st_[4], "plans": text}
            finally:
                st.stop()
    out.write_text(json.dumps(result, indent=2) + "\n")
    return result


def main(argv: Optional[Sequence[str]] = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("trace")
    t.add_argument("--dataset", required=True)
    t.add_argument("--trace", required=True)
    t.add_argument("--out", required=True)
    t.add_argument("--seed", type=int, default=1507)
    e = sub.add_parser("explain")
    e.add_argument("--camp", required=True)
    e.add_argument("--dataset", required=True)
    e.add_argument("--out", required=True)
    a = p.parse_args(argv)
    if a.cmd == "trace":
        print(json.dumps(write_trace(confined_directory(a.dataset, "--dataset"), confined(a.trace, "--trace"),
                                     confined(a.out, "--out"), a.seed), indent=1))
        return 0
    res = explain(confined_directory(a.camp, "--camp"), a.dataset, confined(a.out, "--out"))
    print(json.dumps({k: v["database"] for k, v in res["forms"].items()}))
    return 0 if len(res["forms"]) == 2 else 1


if __name__ == "__main__":
    sys.exit(main())
