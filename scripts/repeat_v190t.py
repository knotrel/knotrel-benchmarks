"""Finds the disturbed runs of the client TLS measurement (amendment 1 of its plan).

    python3 scripts/repeat_v190t.py DIR --host LOG [--host LOG ...] --next DIR

Reads when the runs of ``DIR`` took place and what else used the CPU of the host then; it never
reads a latency or a CPU time of a run. Copies to ``--next`` the runs of every case and
repetition without a disturbed run: ``run_v190t.py`` started there does the others again.

A host log is a list of samples: ``== <local time>``, then lines of ``ps -Ao pcpu,comm -r``.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cli_paths  # noqa: E402

#: The share of a core, in percent, from which another process disturbs a run.
LIMIT = 50.0
#: The programs of the measurement itself.
OWN = ("knotrel-server", "tls-probe")
#: How long a run takes at most after its load: the server's start, the graph and the stop.
MARGIN_S = 5.0

Sample = Tuple[float, float, str]


def samples(text: str) -> List[Sample]:
    """Time, CPU share and name of the busiest process of others in each sample."""
    out: List[Sample] = []
    for block in text.split("== ")[1:]:
        lines = block.splitlines()
        others = [(float(share), command) for share, command in
                  (line.split(None, 1) for line in lines[1:] if line.strip())
                  if not Path(command).name.startswith(OWN)]
        share, command = max(others, default=(0.0, ""))
        out.append((datetime.fromisoformat(lines[0].strip()).timestamp(), share, command))
    return sorted(out)


def disturbed(runs: List[Dict[str, Any]], host: List[Sample],
              seconds: float) -> Dict[Tuple[str, int], List[str]]:
    """The cases and repetitions with a disturbed run, and why.

    A run is judged by the samples taken during it and by the first one after it, because
    ``ps`` reports a share that decays over the last minute. A run without samples counts as
    disturbed.
    """
    out: Dict[Tuple[str, int], List[str]] = {}
    for run in runs:
        start, end = run["started"], run["started"] + seconds + MARGIN_S
        seen = [sample for sample in host if start <= sample[0] <= end]
        seen += [sample for sample in host if sample[0] > end][:1]
        why = [f"{run['arm']}: {share:.0f} % {Path(command).name}"
               for _, share, command in seen if share >= LIMIT]
        if not seen:
            why = [f"{run['arm']}: no sample"]
        if why:
            out.setdefault((run["case"], run["repetition"]), []).extend(why)
    return out


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("directory")
    parser.add_argument("--host", action="append", required=True)
    parser.add_argument("--next", required=True)
    args = parser.parse_args(argv)
    directory = cli_paths.confined_directory(args.directory, "directory")
    following = cli_paths.confined(args.next, "next")
    host = sorted(sample for log in args.host
                  for sample in samples(cli_paths.confined(log, "host").read_text()))
    inputs = (directory / "inputs.json").read_text()
    settings = json.loads(inputs)["settings"]
    lines = (directory / "runs.jsonl").read_text().splitlines()
    runs = [json.loads(line) for line in lines]
    found = disturbed(runs, host, settings["warmup_s"] + settings["seconds"])
    for (case, repetition), why in sorted(found.items()):
        print(f"{case}/{repetition}: {'; '.join(why)}")
    repeated: Set[Tuple[str, int]] = set(found)
    kept = [line for line, run in zip(lines, runs)
            if (run["case"], run["repetition"]) not in repeated]
    print(f"{len(runs) - len(kept)} of {len(runs)} runs to repeat")
    if repeated:
        following.mkdir(parents=True, exist_ok=False)
        (following / "inputs.json").write_text(inputs)
        (following / "runs.jsonl").write_text("".join(line + "\n" for line in kept))
    return 0


if __name__ == "__main__":
    sys.exit(main())
