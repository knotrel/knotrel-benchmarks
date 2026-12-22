"""Addendum A5: build the pristine copies block I needs and the freeze recorded as empty trees.

Usage (from the repository root, with ``LIFECYCLE_QUALIFICATION_ROOTS`` covering the evidence):

    python3 -I results/ext-connectivity-v1.7.0/addendum-a5/build_pristine.py \\
        --record results/ext-connectivity-v1.7.0/FREEZE.json --s0 <S0 directory> \\
        --out <new directory> --xcomp <frozen load tool> [--dry-run]

1. ``missing_copies``: from the freeze record, every (kind, dataset) pristine copy whose tree hash
   is ``EMPTY_TREE``. For revision r6 these are the feeder's (``pg-g3``) and GDS's (``neo4j-gds``)
   copies of fragmented-100000, ring-100000, sparse-d16-100000, sparse-d4-1000000 and
   hub-1000000; the script refuses any other list.
2. A new directory ``--out`` (it must not exist): ``datasets`` and ``traces`` link to S0;
   ``pristine/<kind>`` is a real directory for the two kinds, and a link to S0's for every other
   kind. The copies S0 holds of the two kinds are cloned in (APFS clones, no extra space) and
   their tree hashes must equal the freeze record. S0 is never written.
3. Under the host lock, ``Products.prepare`` (the runner's own procedure, as S0 used it) builds
   each missing copy: the arm's PostgreSQL G3 load with the trace markers, or the Neo4j import
   with the GDS plugin home, the constraint, a clean stop. Each build is timed.
4. ``PRISTINE-A5.json``: the tree hash of every copy of the two kinds (built and cloned), with
   the per-file list ``PRISTINE-A5.FILES.sha256``. The built copies' hashes go into the addendum
   that completes A5; a session for block I links its ``pristine`` to ``<out>/pristine``.

The procedure is reproducible; the bytes of a PostgreSQL or Neo4j data directory are not (they
hold timestamps and store identifiers), so the hashes are recorded once, after the build.
``--dry-run`` checks steps 1 and 2 without building and without creating ``--out``.
"""
import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "scripts"))
import run_xcomp_window as rw  # noqa: E402
import xcomp_freeze_record as fr  # noqa: E402
from cli_paths import confined  # noqa: E402

#: Copies addendum A5 builds, as approved (option A): the two block I kinds of the five datasets.
KINDS = ("pg-g3", "neo4j-gds")
DATASETS = ("fragmented-100000", "ring-100000", "sparse-d16-100000", "sparse-d4-1000000", "hub-1000000")
#: Pristine kind -> arm whose ``prepare`` builds it.
ARM_OF_KIND = {"pg-g3": "PGK-F", "neo4j-gds": "N4J-GDS"}


def missing_copies(record: Dict[str, Any]) -> List[Tuple[str, str]]:
    """(kind, dataset) of every pristine copy the record holds as an empty tree, sorted."""
    return sorted((kind, ds) for ds, entry in record["inputs"]["datasets"].items()
                  for kind, h in entry["pristine"].items() if h == fr.EMPTY_TREE)


def expected_missing() -> List[Tuple[str, str]]:
    """The list option A approved."""
    return sorted((k, d) for k in KINDS for d in DATASETS)


def present_copies(record: Dict[str, Any]) -> List[Tuple[str, str, str]]:
    """(kind, dataset, tree hash) of every non-empty copy of the two kinds in the record."""
    return sorted((kind, ds, h) for ds, entry in record["inputs"]["datasets"].items()
                  for kind, h in entry["pristine"].items() if kind in KINDS and h != fr.EMPTY_TREE)


def copy_hash(root: Path, kind: str, ds: str) -> Tuple[str, List[str]]:
    lines = fr.file_lines(root / "pristine" / kind / ds, f"pristine/{kind}/{ds}/")
    return fr.tree_hash(lines), lines


def layout(record: Dict[str, Any], s0: Path, out: Path, dry_run: bool) -> List[str]:
    """Steps 1-2. Returns the problems (none for a valid layout)."""
    problems = []
    missing = missing_copies(record)
    if missing != expected_missing():
        problems.append(f"missing copies in the record are {missing}, expected {expected_missing()}")
    for kind, ds, h in present_copies(record):
        if copy_hash(s0, kind, ds)[0] != h:
            problems.append(f"S0 pristine/{kind}/{ds} differs from the freeze record")
    for kind, ds in missing:
        if (s0 / "pristine" / kind / ds).exists():
            problems.append(f"S0 already holds pristine/{kind}/{ds}: not built by A5")
    if out.exists():
        problems.append(f"{out} exists")
    if problems or dry_run:
        return problems
    out.mkdir(parents=True)
    for name in ("datasets", "traces"):
        (out / name).symlink_to(s0 / name)
    (out / "pristine").mkdir()
    for kind in sorted(os.listdir(s0 / "pristine")):
        if kind in KINDS:
            (out / "pristine" / kind).mkdir()
        else:
            (out / "pristine" / kind).symlink_to(s0 / "pristine" / kind)
    for kind, ds, h in present_copies(record):
        rw.clone_tree(s0 / "pristine" / kind / ds, out / "pristine" / kind / ds)
        if copy_hash(out, kind, ds)[0] != h:
            problems.append(f"clone of pristine/{kind}/{ds} differs from the freeze record")
    return problems


def build(out: Path, missing: Sequence[Tuple[str, str]]) -> List[Dict[str, Any]]:
    """Step 3, under the host lock."""
    products = rw.Products(rw.default_tools(), out)
    done = []
    with rw.HostLock("addendum A5: pristine copies for block I", "prepare"):
        for kind, ds in missing:
            markers = rw.trace_header(out / "traces" / f"{ds}.jsonl")["markers"]
            t0 = time.monotonic()
            rec = products.prepare(ARM_OF_KIND[kind], out / "datasets" / ds, markers)
            done.append({"kind": kind, "dataset": ds, "seconds": round(time.monotonic() - t0, 1),
                         "prepared": {k: v for k, v in rec.items() if k != "dataset_json"}})
            print(json.dumps(done[-1])[:400], flush=True)
    return done


def record_hashes(out: Path, record: Dict[str, Any], builds: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Step 4."""
    copies, every = {}, []
    for kind in KINDS:
        for ds in sorted(os.listdir(out / "pristine" / kind)):
            h, lines = copy_hash(out, kind, ds)
            if h == fr.EMPTY_TREE:
                raise SystemExit(f"pristine/{kind}/{ds} is empty after the build")
            copies[f"{kind}/{ds}"] = h
            every += lines
    (out / "PRISTINE-A5.FILES.sha256").write_text("".join(ln + "\n" for ln in every))
    built = {f"{k}/{d}" for k, d in missing_copies(record)}
    result = {"addendum": "A5", "built": {k: v for k, v in copies.items() if k in built},
              "cloned_unchanged": {k: v for k, v in copies.items() if k not in built},
              "files_sha256": fr.sha256_file(out / "PRISTINE-A5.FILES.sha256"), "builds": builds,
              "repository": subprocess.run(["git", "-C", str(REPO), "rev-parse", "HEAD"], capture_output=True,
                                           text=True).stdout.strip()}
    (out / "PRISTINE-A5.json").write_text(json.dumps(result, indent=2) + "\n")
    return result


def main(argv: Sequence[str] = ()) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--record", required=True)
    p.add_argument("--s0", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--xcomp", required=True)
    p.add_argument("--dry-run", action="store_true")
    a = p.parse_args(argv or None)
    record = json.loads(confined(a.record, "--record").read_text())
    s0 = confined(a.s0, "--s0")
    out = Path(os.path.abspath(a.out))
    confined(out.parent, "--out")
    xcomp = confined(a.xcomp, "--xcomp")
    if fr.sha256_file(xcomp) != record["load_tool"]["sha256"]:
        raise SystemExit("--xcomp: not the frozen load tool")
    os.environ["XCOMP_BIN"] = str(xcomp)
    problems = layout(record, s0, out, a.dry_run)
    for line in problems:
        print(f"build_pristine: {line}", file=sys.stderr)
    if problems:
        return 1
    if a.dry_run:
        print(json.dumps({"dry_run": True, "to_build": [f"{k}/{d}" for k, d in missing_copies(record)],
                          "to_clone": [f"{k}/{d}" for k, d, _ in present_copies(record)]}))
        return 0
    result = record_hashes(out, record, build(out, missing_copies(record)))
    print(json.dumps({k: result[k] for k in ("built", "files_sha256")}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
