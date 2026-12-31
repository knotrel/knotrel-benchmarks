"""Results of the client TLS cost measurement, from ``runs.jsonl`` of ``run_v190t.py``.

    python3 scripts/analyze_v190t.py DIR [--json results.json] > RESULTS.md

Each value is a median over the runs, with a 95 % percentile bootstrap interval (10,000
resamples of the runs). The added cost of TLS is the median of the differences between the two
runs of one repetition, which sent the same requests. A run whose generator sent late is left
out with its pair; with fewer than ``MIN_SHARE`` of the pairs left there is no result. A wrong
answer, or an arm that did not connect as it should, stops the analysis.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cli_paths  # noqa: E402
from analyze_v190r import MIN_SHARE, interval  # noqa: E402

METRICS = {"p50_us": "median latency, µs", "p99_us": "p99 latency, µs",
           "cpu_us": "server CPU per request, µs"}


def values(run: Dict[str, Any]) -> Dict[str, float]:
    latency = run["summary"]["latency_ns"]
    return {"p50_us": latency["p50"] / 1e3, "p99_us": latency["p99"] / 1e3,
            "cpu_us": run["cpu_s"] / run["requests"] * 1e6}


def check(run: Dict[str, Any], settings: Dict[str, Any]) -> None:
    """Raises if ``run`` got a wrong answer or did not connect as its arm says."""
    summary, arm = run["summary"], run["arm"]
    what = f"{run['case']}/{arm}/{run['repetition']}"
    expected = settings["cases"][run["case"]]["rate"] * settings["seconds"]
    if summary["wrong"] or summary["calls"] != expected:
        raise ValueError(f"{what}: {summary['wrong']} wrong, {summary['calls']} calls")
    if (summary["protocol"] is None) != (arm == "plain"):
        raise ValueError(f"{what}: protocol {summary['protocol']}")
    opened, resumed = summary["connections_opened"], summary["connections_resumed"]
    if opened != (expected if run["case"].startswith("new-") else 0):
        raise ValueError(f"{what}: {opened} connections opened")
    if resumed != (opened if arm == "tls-resumed" else 0):
        raise ValueError(f"{what}: {resumed} of {opened} connections resumed")


def analyse(runs: List[Dict[str, Any]], settings: Dict[str, Any]) -> Dict[str, Any]:
    late = settings["max_send_late_p99_ms"] * 1e6
    kept = {}
    for run in runs:
        check(run, settings)
        if run["summary"]["send_late_ns"]["p99"] <= late:
            kept[run["case"], run["arm"], run["repetition"]] = values(run)
    out: Dict[str, Any] = {}
    for case, spec in settings["cases"].items():
        out[case] = {}
        for arm in spec["arms"]:
            pairs = [(kept[case, "plain", r], kept[case, arm, r])
                     for r in range(settings["repetitions"])
                     if (case, "plain", r) in kept and (case, arm, r) in kept]
            entry: Dict[str, Any] = {"pairs": len(pairs)}
            if len(pairs) >= MIN_SHARE * settings["repetitions"]:
                for metric in METRICS:
                    seed = f"{settings['seed']}/{case}/{arm}/{metric}"
                    entry[metric] = interval([tls[metric] for _, tls in pairs], seed)
                    if arm != "plain":
                        entry[f"added_{metric}"] = interval(
                            [tls[metric] - plain[metric] for plain, tls in pairs], seed + "/added")
            out[case][arm] = entry
    return out


def cell(value: Optional[Dict[str, float]]) -> str:
    if value is None:
        return "—"
    return f"{value['median']:.0f} ({value['low']:.0f} to {value['high']:.0f})"


def report(results: Dict[str, Any]) -> str:
    lines = []
    for metric, title in METRICS.items():
        lines += [f"### {title[0].upper()}{title[1:]}", "",
                  "| Case | Arm | Pairs | Value | Added by TLS |", "| --- | --- | --- | --- | --- |"]
        for case, arms in results.items():
            for arm, entry in arms.items():
                lines.append(f"| {case} | {arm} | {entry['pairs']} | {cell(entry.get(metric))} | "
                             f"{cell(entry.get(f'added_{metric}'))} |")
        lines.append("")
    return "\n".join(lines)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("directory",
                        type=lambda value: cli_paths.confined_directory(value, "directory"))
    parser.add_argument("--json", type=lambda value: cli_paths.confined(value, "json"))
    args = parser.parse_args(argv)
    settings = json.loads((args.directory / "inputs.json").read_text())["settings"]
    runs = [json.loads(line) for line in
            (args.directory / "runs.jsonl").read_text().splitlines()]
    results = analyse(runs, settings)
    if args.json:
        args.json.write_text(json.dumps(results, indent=1) + "\n")
    print(report(results))
    return 0


if __name__ == "__main__":
    sys.exit(main())
