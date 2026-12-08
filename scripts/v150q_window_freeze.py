#!/usr/bin/env python3
"""Derives the freeze record and tool map of one v1.5.0 qualification window (amendment A14,
results/v1.5.0-qualification/PLAN.md section 12).

``run_cf5.py`` checks a single frozen matrix: the top-level ``matrix_sha256`` of the record
named by the tool map's ``_freeze``. ``FREEZE.json`` freezes one matrix per window under
``windows``. This writes, into the window's output directory, ``freeze-window.json`` (the freeze
record with that window's matrix, SHA-256 and cap added at the top level) and ``tools.json``
(the campaign's tool map with ``_freeze`` naming it). It refuses (exit 1) unless the matrix file
is the one ``FREEZE.json`` froze for that window. It changes no collector, matrix or threshold.

Usage: v150q_window_freeze.py FREEZE_JSON MATRIX_JSON WINDOW CAMPAIGN_TOOLS_JSON OUT_DIR
"""

import hashlib
import json
import sys
from pathlib import Path


def main(argv: list) -> int:
    if len(argv) != 5:
        print(__doc__, file=sys.stderr)
        return 2
    freeze_path, matrix_path, window, tools_path, out = argv
    freeze = json.loads(Path(freeze_path).read_text())
    entry = freeze["windows"][window]
    sha = hashlib.sha256(Path(matrix_path).read_bytes()).hexdigest()
    if sha != entry["matrix_sha256"]:
        print(f"window {window}: {matrix_path} is not the frozen matrix", file=sys.stderr)
        return 1
    derived = dict(freeze, window=int(window), matrix=entry["matrix"], matrix_sha256=sha,
                   cap_hours=entry["cap_hours"], derived_from=freeze_path)
    record = Path(out) / "freeze-window.json"
    record.write_text(json.dumps(derived, indent=1, sort_keys=True) + "\n")
    tools = json.loads(Path(tools_path).read_text())
    tools["_freeze"] = str(record)
    (Path(out) / "tools.json").write_text(json.dumps(tools, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
