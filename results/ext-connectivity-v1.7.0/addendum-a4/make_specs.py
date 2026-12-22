"""Addendum A4: write the window specifications of four ABBA quartets (K, G2, G3).

Usage: python3 make_specs.py <repository root> <output directory>

Each new window copies the frozen specification of the same block and dataset (for G3, the
``-1`` window; its plans equal the ``-2`` window's), with a new name ending in ``-q4``,
``rounds`` 16 (four quartets, 8 paired rounds per arm), the order seed of its name drawn as the
freeze drew every seed (``xcomp_freeze_specs.order_seed``) and copies of the frozen per-arm plans
under the new name. It writes ``specs/``, ``ORDER-A4.json`` (run order, frozen ORDER fields) and
``SPECS-A4.sha256``. Deterministic: the same inputs give the same bytes.
"""
import hashlib
import json
import sys
from pathlib import Path

#: (new window, frozen window it replaces or completes), in the planned run order.
WINDOWS = (
    ("f-g2-hub-100000-q4", "f-g2-hub-100000"),
    ("f-g3-sparse-d4-100000-q4", "f-g3-sparse-d4-100000-1"),
    ("f-g3-hub-100000-q4", "f-g3-hub-100000-1"),
    ("f-k-sparse-d4-100000-q4", "f-k-sparse-d4-100000"),
    ("f-k-ring-100000-q4", "f-k-ring-100000"),
    ("f-k-hub-100000-q4", "f-k-hub-100000"),
    ("f-g2-sparse-d4-100000-q4", "f-g2-sparse-d4-100000"),
)
QUARTETS = 4


def main(repo: Path, out: Path) -> int:
    sys.path.insert(0, str(repo / "scripts"))
    import run_xcomp_window as rw  # noqa: E402
    import xcomp_freeze_specs as fs  # noqa: E402
    prep = repo / "results/ext-connectivity-v1.7.0/freeze-prep"
    frozen_order = {w["window"]: w for w in json.loads((prep / "ORDER.json").read_text())["windows"]}
    files, order = {}, []
    for name, base in WINDOWS:
        spec = json.loads((prep / "specs" / f"{base}.json").read_text())
        plans = {}
        for arm, rel in spec["plans"].items():
            new_rel = f"specs/plan-{name}-{arm}.json"
            files[new_rel] = json.loads((prep / rel).read_text())
            plans[arm] = new_rel
        spec.update(window=name, rounds=4 * QUARTETS, seed=fs.order_seed(name), plans=plans)
        rw.validate_spec(spec)
        check = rw.pairing_preflight(spec)
        assert check["ok"], check
        files[f"specs/{name}.json"] = spec
        entry = dict(frozen_order[base])
        entry.update(window=name, rounds=spec["rounds"], seed=spec["seed"], status="addendum A4", replaces=base,
                     order=rw.schedule(spec["block"], spec["arms"], spec["rounds"], spec["seed"]))
        order.append(entry)
    files["ORDER-A4.json"] = {"campaign_seed": fs.CAMPAIGN_SEED, "addendum": "A4", "windows": order}
    sums = []
    for rel in sorted(files):
        data = fs.dump(files[rel])
        path = out / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        sums.append(f"{hashlib.sha256(data).hexdigest()}  {rel}\n")
    (out / "SPECS-A4.sha256").write_text("".join(sums))
    print(f"{len(files)} files written to {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()))
