"""Tests of the external comparison analyzer (scripts/analyze_xcomp.py).

Fixtures are synthetic windows written to temporary directories in the formats of
``results/ext-connectivity-v1.7.0/TOOLING.md``. They contain no measurement.
"""

from __future__ import annotations

import io
import json
import math
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from typing import Any, Dict, List, Optional

SCRIPTS = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SCRIPTS))
# Command-line paths are confined (cli_paths); the temporary directories are granted here.
os.environ["LIFECYCLE_QUALIFICATION_ROOTS"] = os.pathsep.join(
    filter(None, [os.environ.get("LIFECYCLE_QUALIFICATION_ROOTS"), tempfile.gettempdir()]))
import analyze_xcomp as ax  # noqa: E402

ABBA_BAAB = [["A", "B"], ["B", "A"], ["B", "A"], ["A", "B"],
             ["B", "A"], ["A", "B"], ["A", "B"], ["B", "A"]]
G1_ORDER = [["K-CF-D", "PG-CTE", "N4J-CY"], ["PG-CTE", "N4J-CY", "K-CF-D"],
            ["N4J-CY", "K-CF-D", "PG-CTE"], ["K-CF-D", "N4J-CY", "PG-CTE"],
            ["N4J-CY", "PG-CTE", "K-CF-D"], ["PG-CTE", "K-CF-D", "N4J-CY"]]


def write(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value))


def stage_files(obs_dir: Path, raw: str, scale: float, count: int, client_limited: bool,
                ended_early: bool = False, freshness: Optional[List[float]] = None,
                censored: int = 0, cls: str = "Q+s") -> Dict[str, Any]:
    """Summary, checks and resource entry of one stage; latencies scale with ``scale``,
    throughput with ``1 / scale``, resources with ``scale``."""
    lat = {"count": count, "p50": round(100 * scale), "p95": round(200 * scale),
           "p99": round(400 * scale) if count >= 1000 else "TAIL_LIMITED",
           "p99_descriptive": round(400 * scale), "max": round(900 * scale), "mean": 0.0}
    classes = {cls: {"latency_us": lat, "per_second": []}}
    if raw.startswith("U-"):
        classes["batch"] = {"latency_us": dict(lat), "per_second": []}
    summary = {"stage": raw, "kind": "pool",
               "window": {"start_ns": 0, "end_ns": 1, "seconds": 15.0,
                          "ended_early": ended_early},
               "requests": 1000, "ok_requests": 990, "ok_update_ops": 10,
               "throughput_ok_per_s": 1000.0 / scale, "update_ops_per_s": 50.0 / scale,
               "offered": 1000, "offered_per_s": 66.7, "retried": 0,
               "outcomes": {cls: {"ok": 990, "timeout": 10}},
               "classes": classes, "freshness": {"commits": 0, "censored": 0,
                                                 "max_lag_ms": 0.0}}
    write(obs_dir / "load" / f"{raw}.summary.json", summary)
    checks = {"stage": raw, "kind": "pool",
              "classes": {cls: {"answered": 990, "correct": 980, "wrong": 0, "ambiguous": 0,
                                "stale": 10, "unchecked": 0}},
              "not_equivalent": False}
    if raw == "U-bridge":
        checks["read_your_writes"] = {"after_cut_us": [50 * scale] * 5,
                                      "after_link_us": [60 * scale] * 5}
    write(obs_dir / "checks" / f"{raw}.json", checks)
    if freshness is not None:
        write(obs_dir / "load" / f"{raw}.freshness.json",
              {"commits": len(freshness) + censored, "censored": censored,
               "lags_ms": freshness})
    return {"seconds": 15.0, "stack_cpu_s": 15.0 * scale, "stack_cores_mean": 1.0 * scale,
            "load_cpu_s": 1.0, "load_cores_mean": 0.1,
            "stack_footprint_steady_bytes": int(1e9 * scale),
            "stack_rss_steady_bytes": int(1.2e9 * scale),
            "stack_total_steady_bytes": int(1e9 * scale), "stack_disk_written_bytes": 0,
            "file_cache_delta_bytes": 0, "client_limited": client_limited,
            "client_limited_reasons": ["load CPU"] if client_limited else []}


class Fixture:
    """A campaign directory under construction."""

    def __init__(self, root: Path):
        self.run = root / "run"
        (self.run / "windows").mkdir(parents=True)

    def window(self, name: str, block: str, dataset: str, arms: List[str],
               order: List[Any], obs: List[Dict[str, Any]],
               status: str = "CONFORMING", formal: bool = True,
               reference: Optional[str] = None, runner_form: bool = False) -> Path:
        """Write a window; ``runner_form`` writes ``window.json`` as the window runner does
        (status COMPLETE with ``conformity``, observations as objects with ``dir``)."""
        wdir = self.run / "windows" / name
        names = []
        for spec in obs:
            obs_name = f"{spec['arm']}-r{spec['round']}-a{spec.get('attempt', 0)}"
            names.append(obs_name)
            self.observation(wdir / "obs" / obs_name, name, block, dataset, spec)
        write(wdir / "window.json", {
            "window": name, "block": block, "dataset": dataset, "arms": arms,
            "reference_arm": reference or {"G1": "K-CF-D", "K": "K-CF-D", "V": "K-CF-D", "G2": "K-CF-M",
                                           "G3": "PGK-F"}.get(block),
            "order": order, "status": "COMPLETE" if runner_form else status,
            **({"conformity": status} if runner_form else {}),
            "formal": formal, "start_unix": 0.0, "end_unix": 1.0,
            "observations": [{"dir": n, "status": "OK"} for n in names] if runner_form
            else names})
        return wdir

    @staticmethod
    def observation(odir: Path, window: str, block: str, dataset: str,
                    spec: Dict[str, Any]) -> None:
        status = spec.get("status", "OK")
        stages = spec.get("stages", ["R16"])
        if status == "OK" or spec.get("files"):
            resources: Dict[str, Any] = {"stages": {}}
            for raw in stages:
                resources["stages"][raw] = stage_files(
                    odir, raw, spec.get("scales", {}).get(raw, spec.get("scale", 1.0)),
                    spec.get("count", 5000),
                    raw in spec.get("client_limited", ()),
                    ended_early=spec.get("ended_early", False),
                    freshness=spec.get("freshness"), censored=spec.get("censored", 0),
                    cls=spec.get("cls", "Q+s"))
            for raw in spec.get("short_stages", ()):
                # The runner's record of a stage shorter than one sampling interval (A1).
                resources["stages"][raw] = {"seconds": spec.get("short_seconds", 0.12),
                                            "samples": spec.get("short_samples", 1),
                                            "insufficient_samples": True}
            resources["observation"] = {
                "stack_total_peak_bytes": int(2e9 * spec.get("scale", 1.0)),
                "stack_rss_peak_bytes": 0, "load_rss_peak_bytes": 0,
                "exceeds_budget": spec.get("exceeds_budget", False),
                "jvm_heap_used_peak_bytes": None,
                **({"budget_status": spec["budget_status"]} if "budget_status" in spec else {})}
            resources["memory_method"] = "synthetic"
            resources["pg_memory_method_validated"] = spec.get("pg_memory_validated", True)
            if spec.get("freshness") is not None:
                for label in ("250ms", "literal"):
                    wrong = spec.get("sens_wrong", {}).get(label, 0)
                    for raw in stages:
                        write(odir / "checks" / f"{raw}.stale-{label}.json",
                              {"classes": {"Q+s": {"answered": 990, "correct": 980 - wrong,
                                                   "wrong": wrong, "ambiguous": 0, "stale": 10,
                                                   "unchecked": 0}}, "not_equivalent": wrong > 0})
            write(odir / "resources.json", resources)
            write(odir / "checks" / "final.json", {"not_equivalent": spec.get("ne", False)})
        if block == "I":
            write(odir / "import.json", spec["import"])
        write(odir / "observation.json", {
            "window": window, "block": block, "dataset": dataset, "arm": spec["arm"],
            "round": spec["round"], "position": 0, "attempt": spec.get("attempt", 0),
            "status": status, "invalid_reasons": spec.get("reasons", []),
            "failed_reason": spec.get("failed_reason"), "not_equivalent": spec.get("ne", False),
            "not_equivalent_stages": ["final"] if spec.get("ne") else [],
            "start_unix": 0.0, "end_unix": 1.0, "stages": ["warmup"] + stages,
            "formal": spec.get("obs_formal", True)})


def two_arm(x_arm: str, y_arm: str, x_scale: float = 1.0, rounds: int = 8,
            first_round: int = 1, **extra: Any) -> List[Dict[str, Any]]:
    """Observations of a two-arm window: X at ``x_scale`` (with a small round-to-round
    spread), Y at 1; ``x=`` and ``y=`` add fields to every observation of that arm."""
    obs = []
    for r in range(first_round, first_round + rounds):
        jitter = 1.0 + 0.01 * (r % 3)
        obs.append({"arm": y_arm, "round": r, "scale": 1.0, **extra.get("y", {})})
        obs.append({"arm": x_arm, "round": r, "scale": x_scale * jitter,
                    **extra.get("x", {})})
    return obs


def order_for(x: str, y: str, rounds: int = 8) -> List[List[str]]:
    return [[{"A": y, "B": x}[a] for a in row] for row in ABBA_BAAB[:rounds]]


def find(result: Dict[str, Any], stage: str, cls: str, metric: str, x: str,
         scope: str = "pooled") -> Dict[str, Any]:
    for cell in result["cells"]:
        if (cell["scope"], cell["stage"], cell["query_class"], cell["metric"]) == \
                (scope, stage, cls, metric):
            for pair in cell["pairs"]:
                if pair["x"] == x:
                    return pair
    raise AssertionError(f"no pair {scope} {stage} {cls} {metric} {x}")


def find_cell(result: Dict[str, Any], stage: str, cls: str, metric: str,
              scope: str = "pooled", block: Optional[str] = None) -> Dict[str, Any]:
    for cell in result["cells"]:
        if (cell["scope"], cell["stage"], cell["query_class"], cell["metric"]) == \
                (scope, stage, cls, metric) and block in (None, cell["block"]):
            return cell
    raise AssertionError(f"no cell {stage} {cls} {metric}")


class Base(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.fx = Fixture(Path(self.tmp.name))

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def g2_again(self, obs: List[Dict[str, Any]]) -> Dict[str, Any]:
        """A second, independent G2 campaign directory (for a contrast inside one test)."""
        fx = Fixture(Path(self.tmp.name) / "again")
        fx.window("g2-sparse", "G2", "sparse-d4-100000", ["K-CF-M", "PG-CTE-U"],
                  order_for("PG-CTE-U", "K-CF-M"), obs)
        return ax.analyze(fx.run)

    def g2(self, x_scale: float = 1.0, obs: Optional[List[Dict[str, Any]]] = None,
           **kwargs: Any) -> Dict[str, Any]:
        self.fx.window("g2-sparse", "G2", "sparse-d4-100000", ["K-CF-M", "PG-CTE-U"],
                       order_for("PG-CTE-U", "K-CF-M"),
                       obs if obs is not None else two_arm("PG-CTE-U", "K-CF-M", x_scale),
                       **kwargs)
        return ax.analyze(self.fx.run)


class StatisticsTest(unittest.TestCase):
    def test_order_statistic_interval_and_coverage(self) -> None:
        self.assertAlmostEqual(ax.coverage(6), 0.96875)
        self.assertAlmostEqual(ax.coverage(8), 0.9921875)
        self.assertAlmostEqual(ax.coverage(7), 1 - 2 / 128)
        self.assertIsNone(ax.coverage(1))
        self.assertEqual(ax.order_interval([3.0, 1.0, 2.0]), [1.0, 3.0])
        self.assertIsNone(ax.order_interval([1.0]))

    def test_margin_classes_time(self) -> None:
        self.assertEqual(ax.margin_class(math.log(0.5), math.log(0.8), "time"), "FASTER")
        self.assertEqual(ax.margin_class(math.log(1.2), math.log(2.0), "time"), "SLOWER")
        self.assertEqual(ax.margin_class(math.log(0.95), math.log(1.05), "time"), "EQUIVALENT")
        self.assertEqual(ax.margin_class(math.log(0.8), math.log(1.05), "time"),
                         "INCONCLUSIVE")

    def test_p99_margin_is_25_percent(self) -> None:
        lo, hi = math.log(1.15), math.log(1.2)
        self.assertEqual(ax.margin_class(lo, hi, "time"), "SLOWER")
        self.assertEqual(ax.margin_class(lo, hi, "tail"), "EQUIVALENT")
        self.assertEqual(ax.margin_class(math.log(1.3), math.log(1.5), "tail"), "SLOWER")
        self.assertEqual(ax.margin_class(math.log(0.6), math.log(0.7), "tail"), "FASTER")

    def test_resource_names(self) -> None:
        self.assertEqual(ax.margin_class(math.log(0.5), math.log(0.6), "resource"), "SMALLER")
        self.assertEqual(ax.margin_class(math.log(1.5), math.log(1.6), "resource"), "LARGER")
        self.assertEqual(ax.margin_class(-0.01, 0.01, "resource"), "SIMILAR")

    def test_nearest_rank_with_censored(self) -> None:
        self.assertEqual(ax.nearest_rank([1.0, 2.0, 3.0, 4.0], 0, 0.5), 2.0)
        self.assertEqual(ax.nearest_rank([1.0, 2.0, 3.0], 1, 0.5), 2.0)
        self.assertIsNone(ax.nearest_rank([1.0, 2.0, 3.0], 1, 0.99))
        self.assertIsNone(ax.nearest_rank([], 0, 0.5))

    def test_statements(self) -> None:
        self.assertEqual(ax.statement_for(["FASTER", "EQUIVALENT"]), "prefer cluster-forest")
        self.assertEqual(ax.statement_for(["SLOWER", "LARGER"]), "prefer reference")
        self.assertEqual(ax.statement_for(["FASTER", "LARGER"]), "mixed results")
        self.assertEqual(ax.statement_for(["EQUIVALENT", "TAIL_LIMITED"]),
                         "insufficient evidence")
        self.assertEqual(ax.statement_for(["EQUIVALENT", "CLIENT_LIMITED"]),
                         "insufficient evidence")
        self.assertEqual(ax.statement_for(["EQUIVALENT", "SIMILAR"]),
                         "no difference beyond the margins")
        self.assertEqual(ax.statement_for(["FASTER", "EQUIVALENT", "EQUIVALENT"]),
                         "isolated differences")
        self.assertEqual(ax.topology("sparse-d4-100000"), "sparse-d4")
        self.assertEqual(ax.topology("ring"), "ring")


class PairedClassesTest(Base):
    def test_slower_larger_and_prefer_reference(self) -> None:
        result = self.g2(2.0)
        p50 = find(result, "R16", "Q+s", "latency_p50_us", "PG-CTE-U")
        self.assertEqual(p50["class"], "SLOWER")
        self.assertEqual(p50["n"], 8)
        self.assertAlmostEqual(p50["coverage"], 0.9921875)
        self.assertGreater(p50["change_pct"], 99.0)
        self.assertEqual(find(result, "R16", "-", "throughput_ok_per_s", "PG-CTE-U")["class"],
                         "SLOWER")
        self.assertLess(find(result, "R16", "-", "throughput_ok_per_s",
                             "PG-CTE-U")["change_pct"], 0)
        self.assertEqual(find(result, "R16", "-", "stack_cores_mean", "PG-CTE-U")["class"],
                         "LARGER")
        self.assertEqual(find(result, "observation", "-", "stack_total_peak_bytes",
                              "PG-CTE-U")["class"], "LARGER")
        cell = find_cell(result, "R16", "Q+s", "latency_p50_us")
        arm = cell["arms"]["K-CF-M"]
        self.assertEqual(arm["median"], 100)
        self.assertEqual(arm["interval"], [100, 100])
        self.assertEqual(arm["coverage"], 0.9921875)
        [s] = result["statements"]
        self.assertEqual(s["statement"], "prefer reference")
        self.assertEqual((s["arm"], s["reference"], s["topology"]),
                         ("PG-CTE-U", "K-CF-M", "sparse-d4"))
        self.assertEqual(s["named_cells"], [])  # nothing favourable goes against it

    def test_faster_smaller_and_prefer_arm(self) -> None:
        result = self.g2(0.5)
        self.assertEqual(find(result, "R16", "Q+s", "latency_p95_us", "PG-CTE-U")["class"],
                         "FASTER")
        self.assertEqual(find(result, "R16", "-", "throughput_ok_per_s", "PG-CTE-U")["class"],
                         "FASTER")
        self.assertEqual(find(result, "R16", "-", "stack_total_steady_bytes",
                              "PG-CTE-U")["class"], "SMALLER")
        self.assertEqual(result["statements"][0]["statement"], "prefer PG-CTE-U")

    def test_equivalent_and_similar(self) -> None:
        result = self.g2(1.0)
        self.assertEqual(find(result, "R16", "Q+s", "latency_p50_us", "PG-CTE-U")["class"],
                         "EQUIVALENT")
        self.assertEqual(find(result, "R16", "-", "stack_cores_mean", "PG-CTE-U")["class"],
                         "SIMILAR")
        self.assertEqual(result["statements"][0]["statement"],
                         "no difference beyond the margins")

    def test_p99_uses_25_percent_margin_in_pipeline(self) -> None:
        result = self.g2(1.17)
        self.assertEqual(find(result, "R16", "Q+s", "latency_p50_us", "PG-CTE-U")["class"],
                         "SLOWER")
        self.assertEqual(find(result, "R16", "Q+s", "latency_p99_us", "PG-CTE-U")["class"],
                         "EQUIVALENT")

    def test_descriptive_metrics_have_no_pair(self) -> None:
        result = self.g2(2.0)
        cell = find_cell(result, "R16", "-", "failures_pct.timeout")
        self.assertEqual(cell["pairs"], [])
        self.assertAlmostEqual(cell["arms"]["K-CF-M"]["median"], 1.0)
        self.assertIn("range", cell["arms"]["K-CF-M"])
        self.assertEqual(find_cell(result, "R16", "-", "stale_share")["pairs"], [])

    def test_counts_of_comparisons(self) -> None:
        result = self.g2(2.0)
        comp = result["comparisons"]
        self.assertEqual(comp["paired_cells"], comp["with_margin_class"])
        self.assertGreater(comp["paired_cells"], 5)


class RulesTest(Base):
    def test_tail_limited(self) -> None:
        result = self.g2(2.0, obs=two_arm("PG-CTE-U", "K-CF-M", 2.0, x={"count": 500}))
        p99 = find(result, "R16", "Q+s", "latency_p99_us", "PG-CTE-U")
        self.assertEqual(p99["class"], "TAIL_LIMITED")
        self.assertNotIn("change_pct", p99)
        arm = find_cell(result, "R16", "Q+s", "latency_p99_us")["arms"]["PG-CTE-U"]
        self.assertIn("TAIL_LIMITED", arm["flags"])
        self.assertNotIn("interval", arm)
        self.assertEqual(find(result, "R16", "Q+s", "latency_p50_us", "PG-CTE-U")["class"],
                         "SLOWER")
        self.assertEqual(result["statements"][0]["statement"], "insufficient evidence")

    def test_p95_needs_a_sufficient_sample(self) -> None:
        """Approved condition 5: p95 is compared only with at least P95_MIN successes per round."""
        result = self.g2(2.0, obs=two_arm("PG-CTE-U", "K-CF-M", 2.0, x={"count": 150}))
        self.assertEqual(find(result, "R16", "Q+s", "latency_p95_us", "PG-CTE-U")["class"],
                         "TAIL_LIMITED")
        self.assertEqual(find(result, "R16", "Q+s", "latency_p50_us", "PG-CTE-U")["class"],
                         "SLOWER")
        ok = self.g2_again(two_arm("PG-CTE-U", "K-CF-M", 2.0, x={"count": ax.P95_MIN}))
        self.assertEqual(find(ok, "R16", "Q+s", "latency_p95_us", "PG-CTE-U")["class"], "SLOWER")

    def test_unvalidated_pg_memory_gives_no_class_and_no_evidence(self) -> None:
        """Approved condition 4: no memory claim on PostgreSQL until its method is validated."""
        result = self.g2(2.0, obs=two_arm("PG-CTE-U", "K-CF-M", 2.0,
                                          x={"pg_memory_validated": False}))
        for stage, metric in (("R16", "stack_total_steady_bytes"),
                              ("observation", "stack_total_peak_bytes")):
            pair = find(result, stage, "-", metric, "PG-CTE-U")
            self.assertEqual(pair["class"], "MEMORY_UNVALIDATED")
            self.assertNotIn("change_pct", pair)
        self.assertEqual(find(result, "R16", "-", "stack_cores_mean", "PG-CTE-U")["class"],
                         "LARGER")
        statement = result["statements"][0]
        self.assertIn("MEMORY_UNVALIDATED", statement["classes"])

    def test_budget_unresolved_is_neither_breach_nor_compliance(self) -> None:
        result = self.g2(2.0, obs=two_arm("PG-CTE-U", "K-CF-M", 2.0,
                                          x={"budget_status": "UNRESOLVED", "exceeds_budget": None}))
        p50 = find(result, "R16", "Q+s", "latency_p50_us", "PG-CTE-U")
        self.assertIn("BUDGET_UNRESOLVED:PG-CTE-U", p50["flags"])
        self.assertNotIn("EXCEEDS_BUDGET:PG-CTE-U", p50["flags"])

    def test_success_rate_and_correct_throughput_are_published(self) -> None:
        """Approved condition 5: timeouts, success rate and throughput of correct answers."""
        result = self.g2(2.0)
        arm = find_cell(result, "R16", "-", "success_pct")["arms"]["PG-CTE-U"]
        self.assertEqual(arm["median"], 99.0)
        self.assertIn("PG-CTE-U", find_cell(result, "R16", "-", "throughput_correct_per_s")["arms"])
        self.assertIn("PG-CTE-U", find_cell(result, "R16", "-", "failures_pct.timeout")["arms"])

    def test_invalid_attempt_replaced_by_retry(self) -> None:
        obs = two_arm("PG-CTE-U", "K-CF-M", 2.0)
        obs.append({"arm": "PG-CTE-U", "round": 3, "attempt": 0, "status": "INVALID",
                    "reasons": ["interference"]})
        for o in obs:
            if o["arm"] == "PG-CTE-U" and o["round"] == 3 and o.get("status") != "INVALID":
                o["attempt"] = 1
        result = self.g2(obs=obs)
        p50 = find(result, "R16", "Q+s", "latency_p50_us", "PG-CTE-U")
        self.assertEqual(p50["n"], 8)
        self.assertEqual(p50["class"], "SLOWER")
        [ex] = result["exclusions"]
        self.assertEqual((ex["status"], ex["replaced_by_attempt"], ex["reasons"]),
                         ("INVALID", 1, ["interference"]))

    def test_invalid_without_retry_is_incomplete(self) -> None:
        obs = [o for o in two_arm("PG-CTE-U", "K-CF-M", 2.0)
               if not (o["arm"] == "PG-CTE-U" and o["round"] == 5)]
        obs.append({"arm": "PG-CTE-U", "round": 5, "status": "INVALID",
                    "reasons": ["stage ended early"]})
        result = self.g2(obs=obs)
        p50 = find(result, "R16", "Q+s", "latency_p50_us", "PG-CTE-U")
        self.assertEqual((p50["n"], p50["class"]), (7, "INCOMPLETE"))
        self.assertAlmostEqual(p50["coverage"], 1 - 2 / 128)
        self.assertIsNotNone(p50["interval_pct"])

    def test_absent_round_is_incomplete(self) -> None:
        obs = [o for o in two_arm("PG-CTE-U", "K-CF-M", 2.0) if o["round"] != 8]
        result = self.g2(obs=obs)
        p50 = find(result, "R16", "Q+s", "latency_p50_us", "PG-CTE-U")
        self.assertEqual((p50["n"], p50["class"]), (7, "INCOMPLETE"))
        self.assertEqual({e["status"] for e in result["exclusions"]}, {"ABSENT"})
        self.assertEqual(result["statements"][0]["statement"], "insufficient evidence")

    def test_not_equivalent_round_excluded(self) -> None:
        obs = two_arm("PG-CTE-U", "K-CF-M", 2.0)
        for o in obs:
            if o["arm"] == "PG-CTE-U" and o["round"] == 2:
                o["ne"] = True
        result = self.g2(obs=obs)
        p50 = find(result, "R16", "Q+s", "latency_p50_us", "PG-CTE-U")
        self.assertEqual((p50["n"], p50["class"]), (7, "INCOMPLETE"))
        self.assertIn("NOT_EQUIVALENT_ROUNDS_EXCLUDED", p50["flags"])
        self.assertEqual(result["exclusions"][0]["status"], "NOT_EQUIVALENT")

    def test_whole_cell_not_equivalent(self) -> None:
        result = self.g2(obs=two_arm("PG-CTE-U", "K-CF-M", 2.0, x={"ne": True}))
        p50 = find(result, "R16", "Q+s", "latency_p50_us", "PG-CTE-U")
        self.assertEqual((p50["n"], p50["class"]), (0, "NOT_EQUIVALENT"))
        self.assertEqual(len(result["exclusions"]), 8)

    def test_client_limited_excluded_from_classes(self) -> None:
        obs = two_arm("PG-CTE-U", "K-CF-M", 2.0)
        obs[0]["client_limited"] = ["R16"]  # K-CF-M round 1
        result = self.g2(obs=obs)
        for metric, cls in (("latency_p50_us", "Q+s"), ("latency_p99_us", "Q+s"),
                            ("throughput_ok_per_s", "-")):
            pair = find(result, "R16", cls, metric, "PG-CTE-U")
            self.assertEqual(pair["class"], "CLIENT_LIMITED")
            self.assertNotIn("change_pct", pair)
        thr = find_cell(result, "R16", "-", "throughput_ok_per_s")["arms"]["K-CF-M"]
        self.assertIn("LOWER_BOUND", thr["flags"])
        self.assertEqual(thr["median"], 1000.0)
        self.assertEqual(find(result, "R16", "-", "stack_cores_mean", "PG-CTE-U")["class"],
                         "LARGER")

    def test_exceeds_budget_flag(self) -> None:
        result = self.g2(obs=two_arm("PG-CTE-U", "K-CF-M", 2.0,
                                     x={"exceeds_budget": True}))
        p50 = find(result, "R16", "Q+s", "latency_p50_us", "PG-CTE-U")
        self.assertEqual(p50["class"], "SLOWER")
        self.assertIn("EXCEEDS_BUDGET:PG-CTE-U", p50["flags"])

    def test_nonconforming_window_is_descriptive(self) -> None:
        result = self.g2(2.0, status="STOPPED_NONCONFORMING")
        p50 = find(result, "R16", "Q+s", "latency_p50_us", "PG-CTE-U",
                   scope="window:g2-sparse")
        self.assertEqual(p50["class"], "STOPPED_NONCONFORMING")
        self.assertEqual(result["statements"], [])
        self.assertEqual(result["comparisons"]["paired_cells"], 0)

    def test_superseded_window_is_descriptive_and_apart(self) -> None:
        # Addendum A4: S4's two-quartet window stays descriptive; the four-quartet rerun is pooled alone.
        self.fx.window("f-g2-sparse-d4-100000", "G2", "sparse-d4-100000", ["K-CF-M", "PG-CTE-U"],
                       order_for("PG-CTE-U", "K-CF-M", 4), two_arm("PG-CTE-U", "K-CF-M", 2.0, rounds=4))
        self.fx.window("f-g2-sparse-d4-100000-q4", "G2", "sparse-d4-100000", ["K-CF-M", "PG-CTE-U"],
                       order_for("PG-CTE-U", "K-CF-M"), two_arm("PG-CTE-U", "K-CF-M", 2.0))
        result = ax.analyze(self.fx.run)
        old = find(result, "R16", "Q+s", "latency_p50_us", "PG-CTE-U", scope="window:f-g2-sparse-d4-100000")
        self.assertEqual(old["class"], "SUPERSEDED")
        new = find(result, "R16", "Q+s", "latency_p50_us", "PG-CTE-U")
        self.assertEqual((new["class"], new["n"], new["planned"]), ("SLOWER", 8, 8))
        uses = {w["window"]: w["use"] for w in result["windows"]}
        self.assertEqual(uses["f-g2-sparse-d4-100000"], "descriptive (SUPERSEDED, addendum A4)")
        self.assertEqual(uses["f-g2-sparse-d4-100000-q4"], "classified")

    def test_runner_form_conformity(self) -> None:
        self.fx.window("g2-sparse", "G2", "sparse-d4-100000", ["K-CF-M", "PG-CTE-U"],
                       order_for("PG-CTE-U", "K-CF-M"), two_arm("PG-CTE-U", "K-CF-M", 2.0),
                       status="OVER_MAXIMUM", runner_form=True)
        result = ax.analyze(self.fx.run)
        p50 = find(result, "R16", "Q+s", "latency_p50_us", "PG-CTE-U",
                   scope="window:g2-sparse")
        self.assertEqual(p50["class"], "OVER_MAXIMUM")
        self.assertEqual(result["exclusions"], [])

    def test_nonformal_skipped_by_default(self) -> None:
        self.fx.window("smoke", "SMOKE", "hub-100000", ["K-CF-M", "PG-CTE-U"],
                       [["K-CF-M", "PG-CTE-U"]], two_arm("PG-CTE-U", "K-CF-M", 2.0, rounds=1),
                       formal=False, reference="K-CF-D")
        result = ax.analyze(self.fx.run)
        self.assertEqual(result["skipped_windows"], ["smoke"])
        self.assertEqual(result["cells"], [])
        result = ax.analyze(self.fx.run, include_nonformal=True)
        p50 = find(result, "R16", "Q+s", "latency_p50_us", "PG-CTE-U", scope="window:smoke")
        self.assertEqual(p50["class"], "NONFORMAL")

    def test_u_stage_metrics(self) -> None:
        result = self.g2(2.0, obs=two_arm("PG-CTE-U", "K-CF-M", 2.0,
                                          x={"stages": ["U-B16", "U-bridge"]},
                                          y={"stages": ["U-B16", "U-bridge"]}))
        self.assertEqual(find(result, "U-B16", "-", "update_ops_per_s", "PG-CTE-U")["class"],
                         "SLOWER")
        self.assertEqual(find(result, "U-B16", "batch", "latency_p50_us", "PG-CTE-U")["class"],
                         "SLOWER")
        rw = find(result, "U-bridge", "-", "rw_after_cut_us", "PG-CTE-U")
        self.assertEqual(rw["class"], "SLOWER")
        self.assertEqual(find_cell(result, "U-bridge", "-", "rw_after_link_us")
                         ["arms"]["K-CF-M"]["median"], 60.0)


class AddendumA1Test(Base):
    """Addendum A1: a stage shorter than one sampling interval has no resource figures."""

    RESOURCE = set(ax.SHORT_STAGE_METRICS)

    def run_u(self, short: bool, seconds: float = 0.12, samples: int = 1) -> Dict[str, Any]:
        extra = {"stages": ["U-B16", "U-bridge"]}
        if short:
            extra.update(short_stages=["U-bridge"], short_seconds=seconds, short_samples=samples)
        fx = Fixture(Path(self.tmp.name) / f"{short}-{seconds}-{samples}")
        fx.window("g2-sparse", "G2", "sparse-d4-100000", ["K-CF-M", "PG-CTE-U"],
                  order_for("PG-CTE-U", "K-CF-M"),
                  two_arm("PG-CTE-U", "K-CF-M", 2.0, x=dict(extra), y=dict(extra)))
        return ax.analyze(fx.run)

    @staticmethod
    def strip(cell: Dict[str, Any]) -> Dict[str, Any]:
        """A cell without the client-limit annotations of its rounds (A1 sets them to None)."""
        text = json.dumps(cell, sort_keys=True)
        out = json.loads(text)
        for arm in out.get("arms", {}).values():
            for r in arm.get("rounds", []):
                r.pop("client_limited", None)
                r.pop("client_limited_reason", None)
        return out

    def test_short_stage_resources_are_not_available_never_zero(self) -> None:
        result = self.run_u(short=True)
        for metric in sorted(self.RESOURCE):
            cell = find_cell(result, "U-bridge", "-", metric)
            for arm in cell["arms"].values():
                self.assertIsNone(arm["median"])
                self.assertEqual(arm["n"], 0)
                for r in arm["rounds"]:
                    self.assertIsNone(r["value"])
                    self.assertEqual(r["reason"], ax.SHORT_STAGE_REASON)
            for pair in cell["pairs"]:
                self.assertNotIn(pair["class"], ("SMALLER", "LARGER", "SIMILAR"))
        lat = find_cell(result, "U-bridge", "batch", "latency_p50_us")
        for arm in lat["arms"].values():
            for r in arm["rounds"]:
                self.assertIsNone(r["client_limited"])
                self.assertEqual(r["client_limited_reason"], ax.SHORT_STAGE_REASON)

    def test_every_other_metric_is_unchanged(self) -> None:
        full, short = self.run_u(short=False), self.run_u(short=True)
        key = lambda c: (c["scope"], c["stage"], c["query_class"], c["metric"])  # noqa: E731
        a = {key(c): c for c in full["cells"]}
        b = {key(c): c for c in short["cells"]}
        # The short stage adds explicit not-available cells for resource keys the full record
        # carries only when present; nothing else appears or disappears.
        extra = {("pooled", "U-bridge", "-", m) for m in self.RESOURCE}
        self.assertEqual(set(a) - extra, set(b) - extra)
        self.assertTrue(set(b) >= extra)
        changed = [k for k in a if k not in extra and self.strip(a[k]) != self.strip(b[k])]
        self.assertEqual(changed, [])
        self.assertEqual(full["statements"] and len(full["statements"]),
                         short["statements"] and len(short["statements"]))

    def test_stage_of_one_interval_or_more_with_one_sample_is_not_available(self) -> None:
        # A3: the sampler's spacing varies, so a stage of 0.2 s or more can hold one sample.
        for seconds in (ax.SAMPLE_INTERVAL_S, 0.343):
            result = self.run_u(short=True, seconds=seconds)
            for metric in sorted(self.RESOURCE):
                for arm in find_cell(result, "U-bridge", "-", metric)["arms"].values():
                    self.assertIsNone(arm["median"])
                    for r in arm["rounds"]:
                        self.assertIsNone(r["value"])
                        self.assertEqual(r["reason"], ax.FEW_SAMPLES_REASON)
            lat = find_cell(result, "U-bridge", "batch", "latency_p50_us")
            for arm in lat["arms"].values():
                for r in arm["rounds"]:
                    self.assertIsNone(r["client_limited"])
                    self.assertEqual(r["client_limited_reason"], ax.FEW_SAMPLES_REASON)

    def test_a3_keeps_every_other_metric(self) -> None:
        full, long = self.run_u(short=False), self.run_u(short=True, seconds=0.343)
        key = lambda c: (c["scope"], c["stage"], c["query_class"], c["metric"])  # noqa: E731
        a, b = {key(c): c for c in full["cells"]}, {key(c): c for c in long["cells"]}
        extra = {("pooled", "U-bridge", "-", m) for m in self.RESOURCE}
        self.assertEqual(set(a) - extra, set(b) - extra)
        self.assertEqual([k for k in a if k not in extra and self.strip(a[k]) != self.strip(b[k])], [])

    def test_two_samples_or_more_is_still_malformed(self) -> None:
        for seconds in (0.12, 0.5):
            with self.assertRaises(ax.MalformedInput):
                self.run_u(short=True, seconds=seconds, samples=2)

    def test_malformed_sample_count_is_still_rejected(self) -> None:
        with self.assertRaises(ax.MalformedInput):
            ax.short_stage({"insufficient_samples": True, "seconds": 0.1, "samples": "1"}, "x")
        with self.assertRaises(ax.MalformedInput):
            ax.short_stage({"insufficient_samples": True, "seconds": 0.1, "samples": -1}, "x")
        self.assertIsNone(ax.short_stage({"client_limited": False}, "x"))

    def test_sampling_interval_matches_the_runner(self) -> None:
        import run_xcomp_window as rw
        self.assertEqual(ax.SAMPLE_INTERVAL_S, rw.SAMPLE_S)


class BlocksTest(Base):
    def g1(self, p2: bool = True) -> Dict[str, Any]:
        obs = []
        for r in range(1, 7):
            obs.append({"arm": "K-CF-D", "round": r, "scale": 1.0, "stages": ["R1", "U-B1"]})
            obs.append({"arm": "N4J-CY", "round": r, "scale": 3.0 + 0.1 * r,
                        "stages": ["R1", "U-B1"]})
            stages = ["R1", "R1-P2", "U-B1"] if p2 else ["R1", "U-B1"]
            obs.append({"arm": "PG-CTE", "round": r, "scale": 2.0, "stages": stages,
                        "scales": {"R1-P2": 0.95}})
        self.fx.window("g1-sparse", "G1", "sparse-d4-100000", ["K-CF-D", "PG-CTE", "N4J-CY"],
                       G1_ORDER, obs)
        return ax.analyze(self.fx.run)

    def test_pg_bfs_mapping(self) -> None:
        result = self.g1()
        bfs = find(result, "R1", "Q+s", "latency_p50_us", "PG-BFS")
        self.assertEqual((bfs["y"], bfs["n"], bfs["planned"]), ("K-CF-D", 6, 6))
        self.assertEqual(bfs["class"], "EQUIVALENT")
        self.assertAlmostEqual(bfs["coverage"], 0.96875)
        self.assertEqual(find(result, "R1", "Q+s", "latency_p50_us", "PG-CTE")["class"],
                         "SLOWER")
        self.assertEqual(find(result, "R1", "Q+s", "latency_p50_us", "N4J-CY")["class"],
                         "SLOWER")
        u_cell = find_cell(result, "U-B1", "-", "update_ops_per_s")
        self.assertNotIn("PG-BFS", u_cell["arms"])
        peak = find_cell(result, "observation", "-", "stack_total_peak_bytes")
        self.assertNotIn("PG-BFS", peak["arms"])
        self.assertFalse(any(c["stage"].endswith("-P2") for c in result["cells"]))
        arms = {s["arm"] for s in result["statements"]}
        self.assertEqual(arms, {"PG-BFS", "PG-CTE", "N4J-CY"})

    def test_g3_pooled_over_two_windows_and_tradeoff(self) -> None:
        self.g1()
        lags = [float(v) for v in range(1, 101)]
        extra = {"x": {"stages": ["R16", "M1"], "freshness": lags},
                 "y": {"stages": ["R16", "M1"], "freshness": lags}}
        # One window in the TOOLING form (rounds 1-4), one in the runner's form (order
        # objects, rounds from 0, status COMPLETE with its conformity).
        self.fx.window("g3-a", "G3", "sparse-d4-100000", ["PGK-F", "N4J-GDS"],
                       order_for("N4J-GDS", "PGK-F", 4),
                       two_arm("N4J-GDS", "PGK-F", 4.0, rounds=4, **extra))
        runner_order = [{"arm": arm, "round": r, "position": 2 * r + i}
                        for r in range(4) for i, arm in enumerate(("PGK-F", "N4J-GDS"))]
        self.fx.window("g3-b", "G3", "sparse-d4-100000", ["PGK-F", "N4J-GDS"], runner_order,
                       two_arm("N4J-GDS", "PGK-F", 4.0, rounds=4, first_round=0, **extra),
                       runner_form=True)
        result = ax.analyze(self.fx.run)
        p50 = find(result, "R16", "Q+s", "latency_p50_us", "N4J-GDS")
        self.assertEqual((p50["n"], p50["planned"], p50["class"]), (8, 8, "SLOWER"))
        self.assertEqual({r["window"] for r in p50["rounds"]}, {"g3-a", "g3-b"})
        lag50 = find(result, "M1", "-", "lag_p50_ms", "N4J-GDS")
        self.assertEqual(lag50["class"], "EQUIVALENT")
        lag99 = find(result, "M1", "-", "lag_p99_ms", "N4J-GDS")
        self.assertEqual(lag99["class"], "TAIL_LIMITED")
        self.assertEqual(find_cell(result, "M1", "-", "lag_p50_ms")["arms"]["PGK-F"]["median"],
                         50.0)
        views = {(t["single"], t["derived"]): t for t in result["tradeoff"]}
        self.assertEqual(set(views), {("PG-CTE", "PGK-F"), ("N4J-CY", "N4J-GDS")})
        view = views[("PG-CTE", "PGK-F")]
        self.assertEqual(view["label"], ax.TRADEOFF_LABEL)
        rows = {(r["stage"], r["query_class"], r["metric"]): r for r in view["rows"]}
        self.assertIn(("M1", "-", "lag_p50_ms"), rows)
        self.assertIsNone(rows[("M1", "-", "lag_p50_ms")]["PG-CTE"])
        self.assertEqual(set(rows[("R16", "Q+s", "latency_p50_us")]),
                         {"stage", "query_class", "metric", "unit", "PG-CTE", "PGK-F"})

    def test_g3_publishes_all_three_stale_rules(self) -> None:
        """Approved condition 1: 1 s decides; 250 ms and literal, stale counts and the largest
        lag are always published, with the declaration of when the bound was chosen."""
        lags = [float(v) for v in range(1, 101)]
        extra = {"x": {"stages": ["M1"], "freshness": lags, "sens_wrong": {"literal": 15}},
                 "y": {"stages": ["M1"], "freshness": lags}}
        self.fx.window("g3-a", "G3", "hub-100000", ["PGK-F", "N4J-GDS"],
                       order_for("N4J-GDS", "PGK-F", 8),
                       two_arm("N4J-GDS", "PGK-F", 1.0, rounds=8, **extra))
        result = ax.analyze(self.fx.run)
        rows = {(r["arm"], r["stage"]): r for r in result["g3_sensitivity"]}
        gds = rows[("N4J-GDS", "M1")]
        self.assertEqual(gds["lag_max_ms"], 100.0)
        rules = {r["rule"]: r for r in gds["rules"]}
        self.assertEqual(set(rules), {"1 s (main)", "250 ms", "literal (largest marker lag)"})
        self.assertEqual(rules["literal (largest marker lag)"]["wrong"], 8 * 15)
        self.assertTrue(rules["literal (largest marker lag)"]["would_be_not_equivalent"])
        self.assertFalse(rules["1 s (main)"]["would_be_not_equivalent"])
        self.assertEqual(rules["1 s (main)"]["stale"], 80.0)
        md = ax.markdown(result)
        self.assertIn(ax.G3_DECLARATION, md)
        self.assertIn("literal (largest marker lag)", md)

    def test_censored_lag_percentile_has_no_value(self) -> None:
        lags = [float(v) for v in range(1, 99)]
        result = self.g2(obs=two_arm("PG-CTE-U", "K-CF-M", 1.0,
                                     x={"freshness": lags, "censored": 2},
                                     y={"freshness": lags}))
        cell = find_cell(result, "R16", "-", "lag_p99_ms")
        self.assertIsNone(cell["arms"]["PG-CTE-U"]["median"])
        self.assertEqual(cell["arms"]["PG-CTE-U"]["rounds"][0]["reason"],
                         "the percentile falls on a censored commit")
        self.assertEqual(find_cell(result, "R16", "-", "lag_censored")
                         ["arms"]["PG-CTE-U"]["median"], 2.0)

    def test_import_block(self) -> None:
        obs = []
        for rep, (load, ready) in enumerate(((10.0, 20.0), (12.0, 21.0), (11.0, None)), 1):
            obs.append({"arm": "PG-CTE", "round": rep, "stages": [],
                        "import": {"system": "PG-CTE", "dataset": "hub-100000",
                                   "repetition": rep, "load_s": load, "index_s": 1.0,
                                   "ready_s": ready, "first_query_s": 0.1,
                                   "restart_to_ready_s": 2.0}})
        obs.append({"arm": "PG-CTE", "round": 4, "status": "FAILED", "stages": [],
                    "failed_reason": "crash", "import": {}})
        self.fx.window("i-1", "I", "hub-100000", ["PG-CTE"], [], obs)
        result = ax.analyze(self.fx.run)
        [row] = result["import"]
        self.assertEqual(row["repetitions"], [1, 2, 3])
        self.assertEqual(row["load_s"], {"n": 3, "median": 11.0, "range": [10.0, 12.0]})
        self.assertEqual(row["ready_s"], {"n": 2, "median": 20.5, "range": [20.0, 21.0]})
        self.assertNotIn("interval", row["load_s"])
        self.assertEqual(result["exclusions"][0]["reasons"], ["crash"])


class RevisionFiveTest(Base):
    """r5 rules R5-3 (descriptive tails at 100k), R5-4 (insufficient sample on snap-amazon) and
    the G1-R block of r4."""

    def g1(self, dataset: str, stages: List[str], count: int = 5000, cls: str = "Q+s",
           name: str = "g1") -> Dict[str, Any]:
        obs = []
        for r in range(1, 7):
            obs.append({"arm": "K-CF-D", "round": r, "scale": 1.0, "stages": stages,
                        "count": count, "cls": cls})
            obs.append({"arm": "N4J-CY", "round": r, "scale": 3.0 + 0.1 * r, "stages": stages,
                        "count": count, "cls": cls})
            obs.append({"arm": "PG-CTE", "round": r, "scale": 2.0, "stages": stages,
                        "count": count, "cls": cls})
        self.fx.window(name, "G1", dataset, ["K-CF-D", "PG-CTE", "N4J-CY"], G1_ORDER, obs)
        return ax.analyze(self.fx.run)

    def test_m_stage_tails_at_100k_are_descriptive(self) -> None:
        result = self.g1("hub-100000", ["M1", "R16"])
        for metric in ("latency_p95_us", "latency_p99_us"):
            pair = find(result, "M1", "Q+s", metric, "N4J-CY")
            self.assertEqual(pair["class"], "TAIL_DESCRIPTIVE")
            self.assertNotIn("interval_log", pair)
            arm = find_cell(result, "M1", "Q+s", metric)["arms"]["N4J-CY"]
            self.assertIn("TAIL_DESCRIPTIVE", arm["flags"])
            self.assertNotIn("interval", arm)
            self.assertEqual(arm["sample_n"], {"per_round": [5000] * 6, "total": 30000,
                                               "min": 5000})
        # p50 of the M stage, and every tail of a closed-loop stage, keep their class.
        self.assertEqual(find(result, "M1", "Q+s", "latency_p50_us", "N4J-CY")["class"], "SLOWER")
        self.assertEqual(find(result, "R16", "Q+s", "latency_p99_us", "N4J-CY")["class"], "SLOWER")
        statement = [s for s in result["statements"] if s["arm"] == "N4J-CY"][0]
        self.assertEqual(statement["classes"].get("TAIL_DESCRIPTIVE"), 2)

    def test_small_samples_at_100k_are_tail_limited_and_descriptive(self) -> None:
        result = self.g1("hub-100000", ["M2"], count=150)
        pair = find(result, "M2", "Q+s", "latency_p95_us", "N4J-CY")
        self.assertEqual(pair["class"], "TAIL_LIMITED")
        self.assertIn("TAIL_DESCRIPTIVE", pair["flags"])

    def test_one_million_and_real_world_tails_keep_the_r3_rules(self) -> None:
        result = self.g1("hub-1000000", ["M1"])
        self.assertEqual(find(result, "M1", "Q+s", "latency_p99_us", "N4J-CY")["class"], "SLOWER")

    def test_real_world_graph_is_block_g1_r(self) -> None:
        self.g1("hub-100000", ["R16"], name="g1-gen")
        result = self.g1("snap-webgoogle", ["M1"], name="g1-web")
        blocks = {(w["window"], w["block"]) for w in result["windows"]}
        self.assertEqual(blocks, {("g1-gen", "G1"), ("g1-web", "G1-R")})
        self.assertEqual(find_cell(result, "M1", "Q+s", "latency_p99_us", block="G1-R")["dataset"],
                         "snap-webgoogle")
        self.assertEqual(find(result, "M1", "Q+s", "latency_p99_us", "N4J-CY")["class"], "SLOWER")
        self.assertEqual({s["block"] for s in result["statements"]}, {"G1", "G1-R"})
        self.assertEqual({s["group"] for s in result["statements"]}, {"G1"})

    def test_amazon_negative_class_with_a_small_sample(self) -> None:
        result = self.g1("snap-amazon", ["M1"], count=150, cls="Q-l>s")
        for metric in ("latency_p50_us", "latency_p95_us", "latency_p99_us"):
            pair = find(result, "M1", "Q-l>s", metric, "N4J-CY")
            self.assertEqual(pair["class"], "INSUFFICIENT_SAMPLE")
            self.assertNotIn("interval_log", pair)
        cell = find_cell(result, "M1", "Q-l>s", "latency_p50_us")
        self.assertEqual(cell["arms"]["N4J-CY"]["median"], 335.0)  # values still published
        listed = {(c["metric"], tuple(sorted(c["arms"]))) for c in result["insufficient_sample"]}
        self.assertIn(("latency_p50_us", ("K-CF-D", "N4J-CY", "PG-CTE")), listed)
        for s in result["statements"]:
            self.assertFalse(any("Q-l>s" in n for n in s["named_cells"]))
            self.assertNotIn("INSUFFICIENT_SAMPLE", s["classes"])
        self.assertIn("Cells with an insufficient sample (R5-4)", ax.markdown(result))

    def test_amazon_rule_needs_a_negative_class_and_a_small_sample(self) -> None:
        result = self.g1("snap-amazon", ["M1"], count=150)  # Q+s: TAIL_LIMITED, not R5-4
        self.assertEqual(find(result, "M1", "Q+s", "latency_p50_us", "N4J-CY")["class"], "SLOWER")
        self.assertEqual(result["insufficient_sample"], [])

    def test_amazon_negative_class_with_enough_requests_is_classed(self) -> None:
        result = self.g1("snap-amazon", ["M1"], count=5000, cls="Q-l>s")
        self.assertEqual(find(result, "M1", "Q-l>s", "latency_p50_us", "N4J-CY")["class"], "SLOWER")

    def test_amazon_wrong_answer_still_not_equivalent(self) -> None:
        obs = []
        for r in range(1, 7):
            for arm, scale in (("K-CF-D", 1.0), ("N4J-CY", 3.0), ("PG-CTE", 2.0)):
                obs.append({"arm": arm, "round": r, "scale": scale, "stages": ["M1"],
                            "count": 150, "cls": "Q-l>s", "ne": arm == "N4J-CY"})
        self.fx.window("g1", "G1", "snap-amazon", ["K-CF-D", "PG-CTE", "N4J-CY"], G1_ORDER, obs)
        result = ax.analyze(self.fx.run)
        self.assertEqual(find(result, "M1", "Q-l>s", "latency_p50_us", "PG-CTE")["class"],
                         "INSUFFICIENT_SAMPLE")
        self.assertEqual(find(result, "M1", "Q-l>s", "latency_p50_us", "N4J-CY")["class"],
                         "NOT_EQUIVALENT")


class CommandLineTest(Base):
    def run_main(self, *extra: str) -> tuple:
        out_json = Path(self.tmp.name) / "a.json"
        out_md = Path(self.tmp.name) / "a.md"
        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = ax.main(["--run", str(self.fx.run), "--out-json", str(out_json),
                            "--out-md", str(out_md), *extra])
        return code, out_json, out_md, stderr.getvalue()

    def test_markdown_generation(self) -> None:
        self.fx.window("g2-sparse", "G2", "sparse-d4-100000", ["K-CF-M", "PG-CTE-U"],
                       order_for("PG-CTE-U", "K-CF-M"), two_arm("PG-CTE-U", "K-CF-M", 2.0))
        code, out_json, out_md, _ = self.run_main()
        self.assertEqual(code, 0)
        result = json.loads(out_json.read_text())
        self.assertEqual(result["schema"], ax.SCHEMA)
        text = out_md.read_text()
        for needle in ("## Observations not used", "## Statements per topology and group",
                       "**prefer reference**", "## G2 — sparse-d4-100000", "**SLOWER**",
                       ax.TRADEOFF_LABEL, "## Import and cold start", "## Comparisons made"):
            self.assertIn(needle, text)
        # Outputs are evidence: never overwritten.
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            self.run_main()

    def test_malformed_window(self) -> None:
        wdir = self.fx.window("g2-sparse", "G2", "sparse-d4-100000", ["K-CF-M", "PG-CTE-U"],
                              order_for("PG-CTE-U", "K-CF-M"),
                              two_arm("PG-CTE-U", "K-CF-M", 2.0))
        spec = json.loads((wdir / "window.json").read_text())
        del spec["status"]
        (wdir / "window.json").write_text(json.dumps(spec))
        code, out_json, _, err = self.run_main()
        self.assertEqual(code, 2)
        self.assertIn("missing 'status'", err)
        self.assertFalse(out_json.exists())

    def test_malformed_inputs_raise(self) -> None:
        cases = {
            "ended early": two_arm("PG-CTE-U", "K-CF-M", 2.0, x={"ended_early": True}),
            "two OK": two_arm("PG-CTE-U", "K-CF-M", 2.0) +
            [{"arm": "PG-CTE-U", "round": 1, "attempt": 1}],
            "out of order": two_arm("PG-CTE-U", "K-CF-M", 2.0) +
            [{"arm": "PG-CTE-U", "round": 9}],
        }
        for label, obs in cases.items():
            with self.subTest(label), tempfile.TemporaryDirectory() as tmp:
                fx = Fixture(Path(tmp))
                fx.window("g2", "G2", "sparse-d4-100000", ["K-CF-M", "PG-CTE-U"],
                          order_for("PG-CTE-U", "K-CF-M"), obs)
                with self.assertRaises(ax.MalformedInput):
                    ax.analyze(fx.run)

    def test_wrong_reference_arm(self) -> None:
        self.fx.window("g2", "G2", "sparse-d4-100000", ["K-CF-M", "PG-CTE-U"],
                       order_for("PG-CTE-U", "K-CF-M"), two_arm("PG-CTE-U", "K-CF-M"),
                       reference="PG-CTE-U")
        with self.assertRaises(ax.MalformedInput):
            ax.analyze(self.fx.run)


class VersionBlock(Base):
    def test_1_8_0_is_compared_with_the_candidate_over_eight_rounds(self):
        for scale, expected in ((2.0, "SLOWER"), (0.5, "FASTER")):
            fx = Fixture(Path(self.tmp.name) / expected)
            fx.window("v", "V", "sparse-d4-1000000", ["K-CF-D", "K-CF-D-180"],
                      order_for("K-CF-D-180", "K-CF-D"), two_arm("K-CF-D-180", "K-CF-D", scale))
            pair = find(ax.analyze(fx.run), "R16", "Q+s", "latency_p50_us", "K-CF-D-180")
            self.assertEqual(pair["class"], expected)


if __name__ == "__main__":
    unittest.main()
