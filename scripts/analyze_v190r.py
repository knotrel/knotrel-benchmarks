"""Results of the v1.9.0 replication campaign, from ``runs.jsonl`` of ``run_v190r.py``.

    python3 scripts/analyze_v190r.py EVIDENCE [--json results.json] > RESULTS.md

Every value is the median over runs (C1 to C6, C10) or over repetitions (C7 to C9), with a
95 % percentile bootstrap interval of that median: 10,000 resamples of the runs, drawn from
the campaign's seed. Requests are never resampled. A load whose generator sent late, or with a
call that was not answered 200, is left out; with fewer than ``MIN_SHARE`` of the runs left
there is no result. ``write_not_sent`` counts the calls of a fixed rate that a slow server left
no time to send.

For G3, each pair of runs (1.8.0 and 1.9.0, same writes) gives one number: the geometric mean,
over the loads of C1, of the ratio of the median latencies.
"""

from __future__ import annotations

import argparse
import json
import math
import random
import statistics
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cli_paths  # noqa: E402

RESAMPLES = 10_000
MIN_SHARE = 0.8
G3_LIMIT = 1.05
IN_SYNC = ("sync-1", "sync-2")


def interval(values: Sequence[float], seed: str) -> Optional[Dict[str, float]]:
    """The median of ``values`` and its 95 % bootstrap interval; ``None`` without values."""
    if not values:
        return None
    rng = random.Random(seed)
    medians = sorted(statistics.median(rng.choices(values, k=len(values)))
                     for _ in range(RESAMPLES))
    return {"n": len(values), "median": statistics.median(values),
            "low": medians[int(0.025 * RESAMPLES)], "high": medians[int(0.975 * RESAMPLES) - 1]}


def p99(values: Sequence[float]) -> float:
    """Nearest rank: the largest value with fewer than 100 of them."""
    ordered = sorted(values)
    return ordered[math.ceil(0.99 * len(ordered)) - 1]


def usable(load: Dict[str, Any]) -> bool:
    """Whether the load was sent as it was meant to be, and every write was answered 200."""
    kinds = load["summary"]["kinds"].values()
    return not load["late"] and all(k["latency_ns"]["n"] and k["ok"] == k["calls"]
                                    for k in kinds)


def load_values(load: Dict[str, Any]) -> Dict[str, float]:
    """The numbers of one load; those of C6 are for each write committed during it."""
    out = {}
    for name, kind in load["summary"]["kinds"].items():
        out[f"{name}_p50_ms"] = kind["latency_ns"]["p50"] / 1e6
        out[f"{name}_p99_ms"] = kind["latency_ns"]["p99"] / 1e6
        out[f"{name}_per_s"] = kind["calls_per_s"]
        out[f"{name}_not_sent"] = kind["not_sent"]
    writes = load["check"]["acked"]
    if writes:
        out["cpu_ms_per_write"] = 1e3 * sum(u["cpu_s"] for u in load["usage"].values()) / writes
        out["disk_bytes_per_write"] = sum(u["disk_written"]
                                          for u in load["usage"].values()) / writes
        if "internal_bytes" in load:
            out["internal_bytes_per_write"] = load["internal_bytes"] / writes
    lag = load.get("lag")
    if lag and lag["records"]["n"]:
        for unit in ("records", "ms"):
            for name in ("p50", "p99", "max"):
                out[f"lag_{unit}_{name}"] = lag[unit][name]
    return out


class Results:
    def __init__(self, records: Iterable[Dict[str, Any]], settings: Dict[str, Any]) -> None:
        self.settings, self.seed = settings, settings["seed"]
        self.records = list(records)
        self.runs = [r for r in self.records if "error" not in r]

    def of(self, kind: str) -> Dict[Tuple[int, str], List[Dict[str, Any]]]:
        """The runs of a kind by size and configuration, in the order of the settings."""
        out = defaultdict(list)
        for run in self.runs:
            if run["kind"] == kind:
                out[(run.get("size", 0), run.get("config", run.get("version", "")))].append(run)
        return dict(sorted(out.items(), key=lambda item: item[0][0]))

    def table(self, runs: Sequence[Dict[str, Any]], expected: int, what: str
              ) -> Dict[str, Dict[str, Any]]:
        """Each load of ``runs``: its values, each with its interval."""
        values: Dict[str, Dict[str, List[float]]] = defaultdict(lambda: defaultdict(list))
        for run in runs:
            result = run["result"]
            for load in result["loads"] + ([result["reads"]] if "reads" in result else []):
                name = load["load"]["name"]
                values[name]["used"].append(usable(load))
                if usable(load):
                    for key, value in load_values(load).items():
                        values[name][key].append(value)
        out: Dict[str, Dict[str, Any]] = {}
        for name, columns in sorted(values.items()):
            used = sum(columns.pop("used"))
            out[name] = {"used": used, "of": expected}
            if used >= MIN_SHARE * expected:
                out[name].update({key: interval(column, f"{self.seed}-{what}-{name}-{key}")
                                  for key, column in columns.items()})
        return out

    def pairs(self, size: int) -> Dict[str, Any]:
        """C10: 1.9.0 against 1.8.0 on one node."""
        runs: Dict[int, Dict[str, Dict[str, Any]]] = defaultdict(dict)
        for run in self.runs:
            if run["kind"] == "single" and run["size"] == size:
                runs[run["run"]][run["version"]] = {
                    load["load"]["name"]: load_values(load)["write_p50_ms"]
                    for load in run["result"]["loads"] if usable(load)}
        ratios: Dict[str, List[float]] = defaultdict(list)
        for pair in runs.values():
            if len(pair) == 2:
                both = {name: pair["1.9.0"][name] / value for name, value in pair["1.8.0"].items()
                        if name in pair["1.9.0"]}
                for name, ratio in both.items():
                    ratios[name].append(ratio)
                if len(both) >= MIN_SHARE * 10:
                    ratios["all"].append(statistics.geometric_mean(both.values()))
        expected = self.settings["runs"]
        return {name: interval(values, f"{self.seed}-pairs-{size}-{name}")
                for name, values in sorted(ratios.items())
                if len(values) >= MIN_SHARE * expected}

    def memory(self, runs: Sequence[Dict[str, Any]], what: str) -> Dict[str, Any]:
        """C5: for each role, the medians of what its nodes use."""
        values = defaultdict(list)
        for run in runs:
            for node in run["result"]["nodes"].values():
                for key in ("accounted", "resident", "footprint", "data_bytes"):
                    values[f"{node['role']}_{key}"].append(node[key])
        return {key: interval(column, f"{self.seed}-{what}-{key}")
                for key, column in sorted(values.items())}

    def repetitions(self, kind: str) -> Dict[str, Any]:
        """C7 and C8."""
        out = {}
        for (size, config), runs in self.of(kind).items():
            repeated = [q for run in runs for q in run["result"]["repetitions"]]
            times = [q["ms"] for q in repeated]
            out[f"{size} {config}"] = {
                "ms": interval(times, f"{self.seed}-{kind}-{size}-{config}"),
                "p99_ms": p99(times), "acked": sum(q["acked"] for q in repeated),
                "missing": sum(q["missing"] for q in repeated),
                **({"reported": sum(q["reported"] for q in repeated),
                    "from_kill_ms": interval([q["from_kill_ms"] for q in repeated],
                                             f"{self.seed}-kill-{size}-{config}")}
                   if kind == "promotion" else {})}
        return out

    def criteria(self) -> Dict[str, Any]:
        """G1 to G3. ``None``: not measured, or without a result."""
        checks: List[bool] = []
        for run in self.runs:
            if run["kind"] in ("main", "copy", "single") and run.get("config") != "leader-1":
                result = run["result"]
                parts = result.get("loads", [result]) + (
                    [result["reads"]] if "reads" in result else [])
                checks += [part["check"]["missing"] == 0 for part in parts]
        recovery = [(run, q) for run in self.runs if run["kind"] in ("promotion", "move")
                    for q in run["result"]["repetitions"]]
        checks += [q["missing"] == 0 for run, q in recovery
                   if run["config"] in IN_SYNC or run["kind"] == "move"]
        lossy = [q for run, q in recovery
                 if run["kind"] == "promotion" and run["config"] == "leader-1"]
        ratios = {size: self.pairs(size).get("all") for size in self.settings["sizes"]}
        return {
            "G1": all(checks) if checks else None,
            "G2": all(explained(q) for q in lossy) if lossy else None,
            "G3": all(r["high"] <= G3_LIMIT for r in ratios.values() if r)
            if all(ratios.values()) else None}

    def all(self) -> Dict[str, Any]:
        out: Dict[str, Any] = {"criteria": self.criteria(), "main": {}, "single": {},
                               "against_1_8": {}, "memory": {}, "copy": {}}
        for (size, config), runs in self.of("main").items():
            what = f"{size} {config}"
            out["main"][what] = self.table(runs, self.settings["runs"], what)
            out["memory"][what] = self.memory(runs, f"memory {what}")
        for (size, version), runs in self.of("single").items():
            what = f"{size} {version}"
            out["single"][what] = self.table(runs, self.settings["runs"], what)
        for size in self.settings["sizes"]:
            out["against_1_8"][str(size)] = self.pairs(size)
        for (size, config), runs in self.of("copy").items():
            results = [run["result"] for run in runs]
            what = f"{self.seed}-copy-{size}-{config}"
            during = [r["during_ms"].get("200", {}).get("p99") for r in results]
            out["copy"][f"{size} {config}"] = {
                "ms": interval([r["copy_ms"] for r in results], what),
                "mb_per_s": interval([sum(r["copied_bytes"]) / 1e3 / r["copy_ms"]
                                      for r in results], what + "-rate"),
                "write_p99_ms": interval([x for x in during if x is not None], what + "-p99"),
                "refused": sum(v["n"] for r in results for name, v in r["during_ms"].items()
                               if name != "200")}
        out["promotion"] = self.repetitions("promotion")
        out["move"] = self.repetitions("move")
        drains = [run["result"] for run in self.runs if run["kind"] == "drain"]
        out["drain"] = {"ms": interval([d["ms"] for d in drains], f"{self.seed}-drain"),
                        "replicas_moved": [d["replicas_moved"] for d in drains]}
        out["failed_attempts"] = [{key: r[key] for key in ("id", "attempt", "error")}
                                  for r in self.records if "error" in r]
        out["swapped"] = [r["id"] for r in self.records if r["host"]["nonconforming"]]
        return out


def explained(q: Dict[str, Any]) -> bool:
    """G2: the old owner reports every missing write, and beyond them at most the writes that
    it may have had on disk without having answered them."""
    return q["missing"] <= q["reported"] <= q["missing"] + q["unanswered_at_kill"]


# --- Text -----------------------------------------------------------------------------------

def shown(value: Any, scale: float = 1.0) -> str:
    """``median [low, high]`` with three significant digits.

    >>> shown({"median": 1234.5, "low": 1.0, "high": 0.12345})
    '1234 [1.00, 0.123]'
    >>> shown(None)
    '–'
    """
    def digits(x: float) -> str:
        x /= scale
        return f"{x:.0f}" if abs(x) >= 100 else f"{x:.3g}" if abs(x) < 1 else f"{x:#.3g}"
    if value is None:
        return "–"
    if not isinstance(value, dict):
        return digits(value)
    return f"{digits(value['median'])} [{digits(value['low'])}, {digits(value['high'])}]"


def lines(head: Sequence[str], body: Iterable[Sequence[str]]) -> str:
    out = ["| " + " | ".join(head) + " |", "|" + " --- |" * len(head)]
    return "\n".join(out + ["| " + " | ".join(row) + " |" for row in body]) + "\n"


def markdown(out: Dict[str, Any]) -> str:
    text = ["Medians over runs, with 95 % intervals in brackets. `–`: no result.\n"]
    verdict = {True: "met", False: "**NOT met**", None: "no result"}
    text.append(lines(["Criterion", "Outcome"],
                      [[name, verdict[value]] for name, value in out["criteria"].items()]))

    def loads(tables: Dict[str, Any], keys: Sequence[str]) -> str:
        return lines(["Graph", "Load", "Runs", *keys], [
            [what, name, f"{row['used']}/{row['of']}", *(shown(row.get(key)) for key in keys)]
            for what, table in tables.items() for name, row in table.items()])
    write = ("write_p50_ms", "write_p99_ms", "write_per_s", "write_not_sent")
    text += ["## Writes and reads (C1, C2)\n", loads(out["main"], [
        *write, "read_p50_ms", "read_p99_ms"])]
    text += ["## Lag (C3)\n", loads(out["main"], [
        f"lag_{unit}_{name}" for unit in ("records", "ms") for name in ("p50", "p99", "max")])]
    text += ["## CPU, disk and network for each write (C6)\n", loads(out["main"], [
        "cpu_ms_per_write", "disk_bytes_per_write", "internal_bytes_per_write"])]
    text += ["## First copy (C4)\n", lines(
        ["Graph", "ms", "MB/s", "write p99 ms", "refused"],
        [[what, shown(row["ms"]), shown(row["mb_per_s"]), shown(row["write_p99_ms"]),
          str(row["refused"])] for what, row in out["copy"].items()])]
    text += ["## Memory and disk of a node, MB (C5)\n", lines(
        ["Graph", "Value", "MB"], [[what, name, shown(value, 1e6)]
                                   for what, row in out["memory"].items()
                                   for name, value in row.items()])]
    for title, kind in (("Promotion (C7)", "promotion"), ("Planned move (C8)", "move")):
        text += [f"## {title}\n", lines(
            ["Graph", "Repetitions", "ms", "p99 ms", "from the kill, ms", "acknowledged",
             "missing", "reported"],
            [[what, str(row["ms"]["n"]), shown(row["ms"]), shown(row["p99_ms"]),
              shown(row.get("from_kill_ms")), str(row["acked"]), str(row["missing"]),
              str(row.get("reported", "–"))] for what, row in out[kind].items()])]
    text += ["## Drained node (C9)\n", f"{shown(out['drain']['ms'])} ms; replicas moved: "
             f"{', '.join(map(str, out['drain']['replicas_moved'])) or '–'}\n"]
    text += ["## 1.9.0 against 1.8.0, one node, ratio of median latencies (C10)\n", lines(
        ["Nodes", "Load", "Ratio"], [[size, name, shown(value)]
                                     for size, row in out["against_1_8"].items()
                                     for name, value in row.items()])]
    text += [f"Failed attempts: {len(out['failed_attempts'])}. Runs during which the machine "
             f"swapped: {len(out['swapped'])}.\n"]
    return "\n".join(text)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("evidence", type=lambda value: cli_paths.confined(value, "evidence"))
    parser.add_argument("--json", type=lambda value: cli_paths.confined(value, "json"))
    args = parser.parse_args(argv)
    settings = json.loads((args.evidence / "settings.json").read_text())
    with (args.evidence / "runs.jsonl").open() as handle:
        out = Results((json.loads(line) for line in handle), settings).all()
    if args.json:
        args.json.write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
    print(markdown(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
