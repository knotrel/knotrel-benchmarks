"""Is the latency of a new TLS connection computing or waiting? A check beside the measurement.

    python3 scripts/rates_v190t.py --server BIN --probe BIN --out DIR > rates.md

Sends requests with a full handshake each at six rates, 6 s each, and compares the median
latency with the CPU time that the server and the load generator used for a request. Where the
two agree, nothing waited. One run for each rate: a diagnosis, not a result with intervals.
"""

from __future__ import annotations

import argparse
import resource
import sys
import tempfile
from pathlib import Path
from typing import List, Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cli_paths  # noqa: E402
import run_v190t  # noqa: E402

RATES = (100, 200, 300, 400, 500, 650)
SEED = 7


def children_s() -> float:
    """CPU time of the processes that this one started and that have ended."""
    used = resource.getrusage(resource.RUSAGE_CHILDREN)
    return used.ru_utime + used.ru_stime


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for required in ("server", "probe", "out"):
        parser.add_argument(f"--{required}", required=True)
    args = parser.parse_args(argv)
    args.server = cli_paths.confined_executable(args.server, "server")
    args.probe = cli_paths.confined_executable(args.probe, "probe")
    out = cli_paths.confined(args.out, "out")
    out.mkdir(parents=True, exist_ok=True)
    print("| Connections/s | Median latency, µs | Server CPU, µs | Generator CPU, µs | Sum, µs |")
    print("| ---: | ---: | ---: | ---: | ---: |")
    with tempfile.TemporaryDirectory(prefix="v190t-") as temporary:
        certs = run_v190t.certificates(Path(temporary))
        for rate in RATES:
            settings = {"nodes": 10000, "warmup_s": 1, "seconds": 5, "workers": 8,
                        "cases": {"new-rate": {"pairs": 8, "rate": rate}}}
            run = {"case": "new-rate", "arm": "tls-full", "repetition": 0, "seed": SEED}
            before = children_s()
            done = run_v190t.execute(run, settings, args, certs, out / "server.log")
            if done["summary"]["wrong"]:
                raise ValueError(f"{rate}/s: wrong answers")
            # The set-up of both programs, a few ms in all, is counted with the generator.
            total = (children_s() - before) / done["requests"] * 1e6
            server = done["cpu_s"] / done["requests"] * 1e6
            median = done["summary"]["latency_ns"]["p50"] / 1e3
            print(f"| {rate} | {median:.0f} | {server:.0f} | {total - server:.0f} | {total:.0f} |",
                  flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
