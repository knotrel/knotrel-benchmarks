#!/usr/bin/env python3
"""Analyzer of the external connectivity comparison (#15, ``ext-connectivity-v1.7.0``).

    analyze_xcomp.py --run DIR --out-json analysis.json --out-md analysis.md
        [--include-nonformal]

Protocol: ``results/ext-connectivity-v1.7.0/PLAN.md`` (sections 9, 11 and 12). Input
formats: ``results/ext-connectivity-v1.7.0/TOOLING.md`` (stage summary, checks,
``resources.json``, window directory). Pure offline analysis of JSON files: it runs no
measurement and starts no product. Standard library only.

Inputs
------
``--run DIR`` is a campaign evidence directory holding ``windows/<window>/``; each window has
``window.json`` and ``obs/<name>/`` directories as TOOLING.md describes. Block I
observations carry ``import.json`` instead of stage files.

Selection of observations (PLAN 9.4, 10.2, 11.2, 15)
---------------------------------------------------
* One unit is (window, arm, round). ``window.json`` ``order`` is either one list of arms per
  round (round ``r`` runs ``order[r - 1]``, rounds numbered from 1) or the window runner's
  list of ``{arm, round, position}`` objects. An observation outside the order is malformed
  input. ``observations`` lists directory names, or objects with ``dir`` (runner form).
  ``status`` is the TOOLING status, or the runner's ``COMPLETE`` with the conformity
  evaluation in ``conformity`` (see ``window_status``).
* An INVALID attempt 0 may be followed by attempt 1 of the same unit; the unit uses the one
  attempt whose status is OK. Two OK attempts of one unit are malformed input. Every
  attempt that is not used is listed with its status and reasons.
* INVALID and FAILED units are excluded and count as missing rounds. A unit of the order
  with no observation at all is listed as ``ABSENT``.
* An observation with ``not_equivalent`` is never used as a performance estimate (PLAN
  10.2). Conservative choice where the plan is silent: the whole observation is excluded,
  including the PG-BFS stages of a PG-CTE observation and its resources.
* PG-BFS (PLAN 5.3, 11.1): inside a PG-CTE observation, stages ``R1-P2``, ``R16-P2`` and
  ``M1-P2`` (every ``<stage>-P2``) form the arm ``PG-BFS`` with stage names ``R1``, ``R16``,
  ``M1``, paired by round with the other G1 arms. Their resources come from the same stage
  names in ``resources.json``. The observation-level peak memory belongs to the shared
  process and is not attributed to PG-BFS (conservative); PG-BFS inherits the
  observation's EXCEEDS_BUDGET flag.
* Addendum A1 (2026-12-21): a stage shorter than one resource sampling interval
  (``SAMPLE_INTERVAL_S``, 0.2 s), recorded by the runner as ``insufficient_samples``, has its
  resource metrics (``SHORT_STAGE_METRICS``) not available: ``None`` with ``SHORT_STAGE_REASON``, never 0; its ``client_limited`` is ``None``
  (not assessed). Every other metric of the stage is unchanged. Any other ``insufficient_samples``
  record is still malformed input.
* Addendum A3 (2026-12-21) extends A1 to every ``insufficient_samples`` stage with fewer than two
  samples, whatever its length, with the reason ``FEW_SAMPLES_REASON`` when the stage lasted at
  least ``SAMPLE_INTERVAL_S``. A record claiming two samples or more is still malformed input.
* Consistency checks (malformed input, nonzero exit): an OK observation whose stage ended
  early (it must be INVALID, PLAN 9.4); a check file saying ``not_equivalent`` for an
  observation that does not; missing files of an OK observation; values of the wrong type.
* Windows. Only ``CONFORMING`` formal windows give classes. Conservative choice where the
  plan is silent: a NONCONFORMING, STOPPED_NONCONFORMING, OVER_MAXIMUM or INCOMPLETE
  window is analyzed per window, descriptively, with its status in place of every class
  and no contribution to statements. Non-formal windows (SMOKE) are skipped unless
  ``--include-nonformal``; then they are analyzed the same way, labelled ``NONFORMAL``.
* Block G1-R (r4): a G1 window on a real-world graph (``snap-roadpa-1m``, ``snap-webgoogle``,
  ``snap-amazon``) is analysed, reported and given statements as block G1-R, never pooled with
  the generated datasets (the runner's specification says G1).
* Pooling: the cells of a block and dataset collect pairs from every conforming window of
  that block and dataset (from addendum A4, one window of four ABBA quartets per dataset for
  K, G2 and G3). A pair is always two observations of the same window and round (PLAN 11.2).
* Addendum A4: the windows of ``SUPERSEDED_WINDOWS`` (S4's K and G2 windows of two quartets,
  rerun with four) are analyzed per window, descriptively, with the class ``SUPERSEDED``; they
  never join a pool or a statement.

Metrics (PLAN 9.1-9.3)
----------------------
Per stage (``warmup`` is never reported) and query class (``classes`` of the summary,
including ``update`` and ``batch``, the commit latency per single update or per batch):

==========================  ==========  =========  =======  ==============================
metric                      kind        direction  margin   source
==========================  ==========  =========  =======  ==============================
latency_p50_us              time        lower      10 %     summary class ``latency_us``
latency_p95_us              time        lower      10 %     idem; TAIL_LIMITED below 200
latency_p99_us              tail        lower      25 %     ``p99_descriptive``; TAIL_LIMITED
latency_max_us              descriptive                     summary
throughput_ok_per_s         throughput  higher     10 %     summary (stage)
update_ops_per_s            throughput  higher     10 %     summary, ``U-*`` stages only
offered_per_s               context                         summary
failures_pct.<outcome>      descriptive                     outcomes / offered (or requests)
retried                     descriptive                     summary
wrong_answers, stale_answers descriptive                    checks (main G3 bound, 1 s)
wrong_/stale_answers_250ms,
wrong_/stale_answers_literal descriptive                    G3 sensitivity checks
success_pct                 descriptive                     ok_requests / offered
throughput_correct_per_s    descriptive                     throughput_ok x (ok - wrong) / ok
ambiguous_share             descriptive                     checks: ambiguous / answered
intermediate_answers        descriptive                     checks (r5): answers explained only by an
                                                            admissible intermediate state (PLAN 10.3)
stale_share                 descriptive                     checks: stale / answered
rw_after_cut_us, _link_us   time        lower      10 %     median of the U-bridge lists
stack_cores_mean            resource    lower      10 %     resources.json
stack_cpu_s_per_ok          resource    lower      10 %     stack_cpu_s / ok_requests
stack_total_steady_bytes    resource    lower      10 %     resources.json
stack_rss_steady_bytes,
stack_disk_written_bytes,
file_cache_delta_bytes,
load_cores_mean             descriptive                     resources.json
lag_p50_ms, lag_p95_ms      time        lower      10 %     G3 ``<stage>.freshness.json``
lag_p99_ms                  tail        lower      25 %     idem; TAIL_LIMITED below 1 000
lag_max_ms, lag_censored    descriptive                     idem
stack_total_peak_bytes      resource    lower      10 %     observation (stage ``observation``)
stack_rss_peak_bytes,
stack_total_upper_*_bytes,
load_rss_peak_bytes,
jvm_heap_used_peak_bytes    descriptive                     observation
==========================  ==========  =========  =======  ==============================

Freshness lags: nearest-rank percentiles (rank ``ceil(q * N)``) over the measured lags plus
the censored commits counted as larger than any lag (a censored commit was never seen before
the next toggle). A percentile that falls on a censored commit is unknown: that round has no
value. Conservative choice where the plan is silent; ``lag_max_ms`` is the largest measured
lag, published next to the censored count.

Estimands (PLAN 12.1)
---------------------
For each block, cell (dataset, stage, class), metric and pair of arms of the same group:

* absolute value per arm: the median over rounds, with the order-statistic interval
  ``[x(1), x(n)]`` and coverage ``1 - 2 * 0.5 ** n`` (96.9 % at 6, 99.2 % at 8). No interval
  with fewer than 2 rounds. Descriptive and context metrics get their median and range
  (minimum, maximum), labelled as a range;
* paired change: per round ``d = ln(X / Y)`` with Y the group's reference arm (K-CF-D for G1
  and K, K-CF-M for G2, PGK-F for G3); the median ``m`` is shown as ``exp(m) - 1`` and the
  interval ``[d(1), d(n)]`` as percentages. Resampling unit: rounds, never requests.
  Descriptive and context metrics have no paired change.

Classes (PLAN 12.2), from X's perspective relative to Y
-------------------------------------------------------
Margins: 10 % for time and throughput, 25 % for p99 (``tail``), 10 % for resources. The
class rule is the CF5 two-sided rule, imported from ``analyze_cf5.two_sided`` (CF5 PLAN
section 7): FASTER if ``hi < ln(1 - m)``, SLOWER if ``lo > ln(1 + m)``, EQUIVALENT if
``ln(1 - m) <= lo`` and ``hi <= ln(1 + m)``, otherwise INCONCLUSIVE, on the interval of
``ln(X / Y)`` for lower-is-better metrics and of ``ln(Y / X)`` for throughput (so FASTER is
always favourable to X). Resources use the same rule and are named SMALLER / LARGER /
SIMILAR. Then, in this order, a cell gets instead:

1. the window status (``NONCONFORMING``, ``STOPPED_NONCONFORMING``, ``OVER_MAXIMUM``,
   ``INCOMPLETE``, ``NONFORMAL`` or ``SUPERSEDED``) in a descriptive per-window analysis (values kept);
2. ``NOT_EQUIVALENT`` if X or Y has no usable round and at least one of its rounds is not
   equivalent (PLAN 15: a mismatch in every round of a cell);
2a. ``INSUFFICIENT_SAMPLE`` (r5, R5-4) for every metric of a negative query class (``Q-...``)
   of ``snap-amazon`` if any round of X or Y has fewer than 200 successful requests in it:
   values published, no interval, no paired change, no class, no part in any statement; the
   cells are listed (``insufficient_sample``). Correctness is never excluded: a wrong answer
   still makes the observation not equivalent;
3. ``CLIENT_LIMITED`` for time, tail and throughput metrics if any round of X or Y ran its
   stage CLIENT_LIMITED (PLAN 9.4): latencies are reported but not used in ratios or
   classes; throughput is reported as a lower bound with no class. No paired change;
4. ``TAIL_LIMITED`` for a tail metric if any round of X or Y has fewer than 1 000 successful
   observations: descriptive (the arm's p99 is a median of ``p99_descriptive`` with no
   interval), no paired change, no class (PLAN 9.1). The same for ``latency_p95_us`` below
   200 successful observations per round (approved condition 5: p95 is the compared tail where
   p99 is TAIL_LIMITED, only with a sufficient sample);
4a. ``TAIL_DESCRIPTIVE`` (r5, R5-3) for ``latency_p95_us`` and ``latency_p99_us`` of a query
   class in an M stage (M1, M2, M3, MH, PG-BFS's M1 included) on a 100k dataset, at any sample
   size: median and range with the successful requests per round and in total, no interval, no
   paired change, no class, no evidence in statements. Below the minimums the cell is
   TAIL_LIMITED (rule 4) and still carries the flag. The 1M and G1-R cells keep rule 4 alone;
4b. ``MEMORY_UNVALIDATED`` for the stack memory totals of an arm whose stack includes
   PostgreSQL (PG-CTE, PG-BFS, PG-CTE-U, PGK-F) while ``resources.json`` does not record
   ``pg_memory_method_validated`` true: no paired change, no class, no evidence in statements
   (approved condition 4: no compliance or superiority claim from that measurement);
5. ``INVALID`` if no paired round is usable and every missing unit of the cell is INVALID;
6. ``INCOMPLETE`` if fewer paired rounds than planned (6 for G1, 8 for K, G2, G3).
   Conservative choice where the plan is silent: the interval is still published with its
   actual coverage, but no margin class is given.

``EXCEEDS_BUDGET`` is a flag, never a replacement of the class: it marks every cell of an arm
having an observation whose ``resources.json`` records ``budget_status`` EXCEEDS (or, in older
files, ``exceeds_budget`` true). ``BUDGET_UNRESOLVED`` marks a PostgreSQL stack above the budget
by its upper bound while the memory method is not validated: neither a breach nor compliance. No
class is converted or merged; every unfavourable cell stays in the tables.

G3 stale bound (approved condition 1): the main bound (1 s) decides NOT_EQUIVALENT; the report
always publishes, per G3 arm, dataset and stage, the wrong and stale answers under 1 s, 250 ms and
the literal rule (the stage's largest marker lag), and the largest marker lag, with the
declaration that the bound was chosen after S0 and before formal measurement
(``g3_sensitivity``, ``g3_declaration``).

Statements and aggregates (PLAN 12.3)
-------------------------------------
* Multiple comparisons: no correction. The number of comparisons made (paired cells with an
  interval) and the number with a margin class are published.
* One statement per block (group), topology and non-reference arm against the reference
  arm, from the closed CF5 set, decided by ``analyze_cf5.family_statement`` (imported; CF5
  PLAN section 12). Conservative choices where the plan is silent: the topology is the
  dataset name without its size suffix, so one statement covers the sizes of a topology and
  lists their cells (no value is aggregated); the plan names no primary cells, so every class
  of every paired cell is both P and A; TAIL_LIMITED, CLIENT_LIMITED, NOT_EQUIVALENT, INVALID
  and INCOMPLETE count as "no evidence" (as TIMER_LIMITED and INCOMPLETE do in CF5); CF5's
  ``prefer cluster-forest`` (the favourable side of the arm under study) is written
  ``prefer <arm>``. Each statement names the cells that go against it, as CF5 does.
* No aggregate over topologies, sizes or groups.
* Trade-off view (PLAN 12.4): for each G3 dataset, PG-CTE (G1) beside PGK-F (G3) and N4J-CY
  (G1) beside N4J-GDS (G3), absolute medians only, with the G3 arm's freshness lag and stale
  share. Labelled "different contracts: not a like-for-like comparison": no ratio, no class,
  no pairing.
* Import and cold start (block I): median and range of the repetitions per system and
  dataset, with no interval, because three runs cannot support one.

Output
------
``--out-json``: every cell with per-round values, medians, intervals, coverage, class and
flags; every exclusion with its reason; the statements; the comparison counts; the
trade-off view; the import block. ``--out-md``: the report tables. Output files are never
overwritten (published analyses are evidence, as in ``analyze_cf5.py``). Exit status 2 on
malformed input, with the reason on standard error.
"""

from __future__ import annotations

import argparse
import json
import math
import statistics
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze_cf5 import family_statement, two_sided  # noqa: E402
from cli_paths import confined, confined_directory  # noqa: E402

SCHEMA = "xcomp-analysis-2"  # 2: r5 rules R5-3, R5-4 and block G1-R
TRADEOFF_LABEL = "different contracts: not a like-for-like comparison"
IMPORT_NOTE = ("Median and range of the repetitions, with no interval: three runs cannot "
               "support one (PLAN 12.3).")

#: Group of each arm (PLAN 5.1); K-BFS-D is the internal control of block K, in G1.
GROUP_OF_ARM = {
    "K-CF-D": "G1", "K-CF-D-180": "G1", "PG-CTE": "G1", "PG-BFS": "G1", "N4J-CY": "G1", "K-BFS-D": "G1",
    "K-CF-M": "G2", "PG-CTE-U": "G2",
    "PGK-F": "G3", "N4J-GDS": "G3",
}
#: Reference (``cluster-forest``) arm per group (PLAN 12.1).
REFERENCE = {"G1": "K-CF-D", "G2": "K-CF-M", "G3": "PGK-F"}
#: Group of each block; SMOKE mixes every group (pairs then follow GROUP_OF_ARM).
BLOCK_GROUP = {"G1": "G1", "V": "G1", "G1-R": "G1", "K": "G1", "G2": "G2", "G3": "G3", "I": None,
               "SMOKE": None}
#: Planned paired rounds per block and dataset (PLAN 11.1, 11.3).
PLANNED_ROUNDS = {"G1": 6, "G1-R": 6, "V": 8, "K": 8, "G2": 8, "G3": 8, "SMOKE": 1}
#: Formal windows of two ABBA quartets, run in S4 before addendum A4 and rerun with four quartets
#: under new names: descriptive evidence only, reported apart from the formal collections.
SUPERSEDED_WINDOWS = frozenset({"f-k-sparse-d4-100000", "f-k-ring-100000", "f-k-hub-100000",
                                "f-g2-sparse-d4-100000"})
#: Real-world graphs (r4, PLAN 11.1): a G1 window on one of them is analysed as block G1-R, never
#: pooled with generated datasets. The runner's specification says block G1 for them.
REAL_WORLD = {"snap-roadpa-1m", "snap-webgoogle", "snap-amazon"}
#: Size suffix of the 100k datasets (r5, R5-3: their M-stage per-class tails are descriptive).
SIZE_100K = "-100000"
#: Tail metrics that R5-3 makes descriptive.
TAIL_METRICS = ("latency_p95_us", "latency_p99_us")
#: R5-4: dataset and query-class prefix whose cells need ``P95_MIN`` successful requests per round.
AMAZON = "snap-amazon"
NEGATIVE_PREFIX = "Q-"
WINDOW_STATUSES = {"CONFORMING", "NONCONFORMING", "STOPPED_NONCONFORMING", "OVER_MAXIMUM",
                   "INCOMPLETE"}
OBS_STATUSES = {"OK", "INVALID", "FAILED"}
#: Margins per metric kind (PLAN 12.2).
MARGINS = {"time": 0.10, "tail": 0.25, "throughput": 0.10, "resource": 0.10}
CLASSED_KINDS = set(MARGINS)
TAIL_MIN = 1000  # PLAN 9.1
#: Successful requests per round below which a stage-class p95 is TAIL_LIMITED too (approved
#: condition 5: p95 is the compared tail where p99 is TAIL_LIMITED, if its sample is sufficient):
#: 200 leaves at least 10 observations above the 95th percentile.
P95_MIN = 200
#: Resource sampling interval of the runner (``run_xcomp_window.SAMPLE_S``), in seconds. A stage
#: shorter than this may hold a single sample, from which no CPU, memory or client-limit figure can be
#: computed (addendum A1).
SAMPLE_INTERVAL_S = 0.2
#: Reason attached to a resource metric of a stage shorter than one sampling interval (addendum A1).
SHORT_STAGE_REASON = "stage shorter than one sampling interval: not available"
#: Reason for a stage of at least one sampling interval that still holds fewer than two samples
#: (addendum A3, extending A1: the sampler's spacing varies around ``SAMPLE_INTERVAL_S``).
FEW_SAMPLES_REASON = "fewer than two resource samples in the stage: not available"
#: Resource metrics of a stage that a short stage reports as not available (addendum A1).
SHORT_STAGE_METRICS = ("stack_cores_mean", "stack_cpu_s_per_ok", "stack_total_steady_bytes",
                       "stack_total_upper_steady_bytes", "stack_rss_steady_bytes",
                       "stack_disk_written_bytes", "file_cache_delta_bytes", "load_cores_mean",
                       "host_anon_increase_steady_bytes")
#: Arms whose stack includes PostgreSQL: their memory total uses the PostgreSQL method (PLAN 9.2).
PG_ARMS = {"PG-CTE", "PG-BFS", "PG-CTE-U", "PGK-F"}
#: G3 stale-bound sensitivity rules published next to the main 1 s bound (approved condition 1).
G3_SENSITIVITY = ("250ms", "literal")
G3_DECLARATION = ("The main G3 stale bound (1 s) was chosen after the S0 calibration and before any "
                  "formal measurement; the 250 ms bound and the literal rule of PLAN 10.4 are published "
                  "as sensitivity analysis, with the stale-answer counts and the largest marker lag.")
P2_SUFFIX = "-P2"
OBSERVATION_STAGE = "observation"
NO_CLASS = "-"
#: Names of the resource classes (the CF5 rule gives FASTER / SLOWER / EQUIVALENT).
RESOURCE_NAMES = {"FASTER": "SMALLER", "SLOWER": "LARGER", "EQUIVALENT": "SIMILAR"}
MARGIN_CLASSES = {"FASTER", "SLOWER", "EQUIVALENT", "SMALLER", "LARGER", "SIMILAR",
                  "INCONCLUSIVE"}
FAVOURABLE = {"FASTER", "SMALLER"}
UNFAVOURABLE = {"SLOWER", "LARGER"}
#: Classes that carry no evidence in a statement (mapped onto CF5's INCOMPLETE token).
NO_EVIDENCE = {"INCONCLUSIVE", "INCOMPLETE", "TAIL_LIMITED", "CLIENT_LIMITED",
               "NOT_EQUIVALENT", "INVALID", "MEMORY_UNVALIDATED", "TAIL_DESCRIPTIVE",
               "INSUFFICIENT_SAMPLE"}

#: Metric table: name -> (kind, direction, unit). Kind ``descriptive`` and ``context`` have no
#: paired change and no class.
METRICS: Dict[str, Tuple[str, Optional[str], str]] = {
    "latency_p50_us": ("time", "lower", "µs"),
    "latency_p95_us": ("time", "lower", "µs"),
    "latency_p99_us": ("tail", "lower", "µs"),
    "latency_max_us": ("descriptive", "lower", "µs"),
    "throughput_ok_per_s": ("throughput", "higher", "requests/s"),
    "update_ops_per_s": ("throughput", "higher", "ops/s"),
    "offered_per_s": ("context", None, "requests/s"),
    "retried": ("descriptive", "lower", "count"),
    "wrong_answers": ("descriptive", "lower", "count"),
    "stale_answers": ("descriptive", "lower", "count"),
    "wrong_answers_250ms": ("descriptive", "lower", "count"),
    "stale_answers_250ms": ("descriptive", "lower", "count"),
    "wrong_answers_literal": ("descriptive", "lower", "count"),
    "stale_answers_literal": ("descriptive", "lower", "count"),
    "success_pct": ("descriptive", "higher", "%"),
    "throughput_correct_per_s": ("descriptive", "higher", "requests/s"),
    "ambiguous_share": ("descriptive", None, "%"),
    "intermediate_answers": ("descriptive", None, "count"),
    "stale_share": ("descriptive", "lower", "%"),
    "rw_after_cut_us": ("time", "lower", "µs"),
    "rw_after_link_us": ("time", "lower", "µs"),
    "stack_cores_mean": ("resource", "lower", "cores"),
    "stack_cpu_s_per_ok": ("resource", "lower", "CPU s/request"),
    "stack_total_steady_bytes": ("resource", "lower", "bytes"),
    "stack_rss_steady_bytes": ("descriptive", "lower", "bytes"),
    "stack_total_upper_steady_bytes": ("descriptive", "lower", "bytes"),
    "host_anon_increase_steady_bytes": ("descriptive", "lower", "bytes"),
    "stack_disk_written_bytes": ("descriptive", "lower", "bytes"),
    "file_cache_delta_bytes": ("descriptive", None, "bytes"),
    "load_cores_mean": ("descriptive", None, "cores"),
    "lag_p50_ms": ("time", "lower", "ms"),
    "lag_p95_ms": ("time", "lower", "ms"),
    "lag_p99_ms": ("tail", "lower", "ms"),
    "lag_max_ms": ("descriptive", "lower", "ms"),
    "lag_censored": ("descriptive", "lower", "count"),
    "stack_total_peak_bytes": ("resource", "lower", "bytes"),
    "stack_rss_peak_bytes": ("descriptive", "lower", "bytes"),
    "stack_total_upper_peak_bytes": ("descriptive", "lower", "bytes"),
    "host_anon_increase_peak_bytes": ("descriptive", "lower", "bytes"),
    "load_rss_peak_bytes": ("descriptive", None, "bytes"),
    "jvm_heap_used_peak_bytes": ("descriptive", "lower", "bytes"),
}
IMPORT_FIELDS = ("load_s", "index_s", "ready_s", "first_query_s", "restart_to_ready_s")
#: Metrics of the trade-off view (PLAN 12.4).
TRADEOFF_METRICS = ("latency_p50_us", "latency_p95_us", "latency_p99_us",
                    "throughput_ok_per_s", "stack_cores_mean", "stack_cpu_s_per_ok",
                    "stack_total_steady_bytes", "stack_total_peak_bytes")
TRADEOFF_FRESHNESS = ("lag_p50_ms", "lag_p95_ms", "lag_p99_ms", "lag_max_ms", "stale_share")
TRADEOFF_PAIRS = (("PG-CTE", "PGK-F"), ("N4J-CY", "N4J-GDS"))


class MalformedInput(Exception):
    """Input that does not follow TOOLING.md; the analyzer stops with exit status 2."""


# --------------------------------------------------------------------------- statistics


def metric_kind(metric: str) -> Tuple[str, Optional[str], str]:
    """Kind, direction and unit of a metric; ``failures_pct.<outcome>`` is descriptive."""
    if metric.startswith("failures_pct."):
        return ("descriptive", "lower", "% of offered")
    return METRICS[metric]


def coverage(n: int) -> Optional[float]:
    """Coverage of ``[x(1), x(n)]`` for the median of ``n`` independent rounds:
    ``1 - 2 * 0.5 ** n`` (PLAN 11.3); None below 2 rounds, where no interval exists."""
    if n < 2:
        return None
    return 1.0 - 2.0 * 0.5 ** n


def order_interval(values: Sequence[float]) -> Optional[List[float]]:
    """The order-statistic interval ``[x(1), x(n)]`` (minimum and maximum), or None below 2
    values. O(n)."""
    if len(values) < 2:
        return None
    return [min(values), max(values)]


def nearest_rank(values: Sequence[float], censored: int, q: float) -> Optional[float]:
    """Nearest-rank percentile ``q`` of ``values`` plus ``censored`` observations larger than
    any value. None when it falls on a censored observation or there is no observation.
    O(n log n)."""
    total = len(values) + censored
    if total == 0:
        return None
    rank = max(1, math.ceil(q * total))
    ordered = sorted(values)
    if rank > len(ordered):
        return None
    return ordered[rank - 1]


def margin_class(lo: float, hi: float, kind: str) -> str:
    """CF5 two-sided class of the interval ``[lo, hi]`` of the favourable-oriented log ratio
    (``ln(X/Y)`` for lower-is-better, ``ln(Y/X)`` for throughput) at the kind's margin;
    resources get SMALLER / LARGER / SIMILAR."""
    cls = two_sided(lo, hi, MARGINS[kind])
    return RESOURCE_NAMES.get(cls, cls) if kind == "resource" else cls


def statement_for(classes: List[str]) -> str:
    """CF5 statement over the classes of one family (P = A = every class): the xcomp
    no-evidence classes are passed to ``family_statement`` as CF5's INCOMPLETE."""
    mapped = ["INCOMPLETE" if c in NO_EVIDENCE else c for c in classes]
    return family_statement(mapped, mapped)


# --------------------------------------------------------------------------- reading


def read_json(path: Path) -> Any:
    """Parse a JSON file; a missing or unparsable file is malformed input."""
    try:
        return json.loads(path.read_text())
    except FileNotFoundError as error:
        raise MalformedInput(f"missing file {path}") from error
    except (OSError, ValueError) as error:
        raise MalformedInput(f"{path}: {error}") from error


def need(obj: Any, key: str, types: Any, where: str, nullable: bool = False) -> Any:
    """``obj[key]`` checked against ``types`` (booleans are never numbers)."""
    if not isinstance(obj, dict) or key not in obj:
        raise MalformedInput(f"{where}: missing {key!r}")
    value = obj[key]
    if value is None and nullable:
        return None
    numeric = types in (int, float, (int, float))
    if (numeric and isinstance(value, bool)) or not isinstance(value, types):
        raise MalformedInput(f"{where}: {key!r} has the wrong type ({value!r})")
    return value


def number(value: Any, where: str) -> float:
    """A JSON number (not a boolean)."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise MalformedInput(f"{where}: expected a number, found {value!r}")
    return float(value)


def stage_names(obs: Dict[str, Any], where: str) -> List[str]:
    """Stage names of an observation (strings or objects with ``name``), warm-up excluded."""
    names = []
    for item in need(obs, "stages", list, where):
        name = item.get("name") if isinstance(item, dict) else item
        if not isinstance(name, str):
            raise MalformedInput(f"{where}: bad stage entry {item!r}")
        if name != "warmup":
            names.append(name)
    return names


def arm_stage(arm: str, raw: str) -> Tuple[str, str]:
    """The (arm, stage) a raw stage name belongs to: ``<stage>-P2`` of PG-CTE is PG-BFS."""
    if arm == "PG-CTE" and raw.endswith(P2_SUFFIX):
        return "PG-BFS", raw[: -len(P2_SUFFIX)]
    return arm, raw


def put(values: Dict[Tuple[str, str, str], Dict[str, Any]], stage: str, cls: str, metric: str,
        value: Optional[float], **extra: Any) -> None:
    """Record one metric value of one observation (``None`` with a ``reason``)."""
    values[(stage, cls, metric)] = {"value": value, **extra}


def short_stage(res: Dict[str, Any], where: str) -> Optional[str]:
    """The reason a stage has no resource figures, or None when it has them (addenda A1 and A3).

    The runner writes ``{"seconds", "samples", "insufficient_samples": true}`` and nothing else for a
    stage with fewer than two resource samples, from which no CPU, memory or client-limit figure can
    be computed. A1 covered stages shorter than ``SAMPLE_INTERVAL_S``; A3 extends it to every such
    stage, whatever its length. The reason says which case applies (``SHORT_STAGE_REASON`` under
    the interval, as in A1, ``FEW_SAMPLES_REASON`` otherwise). An ``insufficient_samples`` record
    claiming two samples or more, or with a malformed ``seconds`` or ``samples``, is still
    malformed input.
    """
    if res.get("insufficient_samples") is not True:
        return None
    seconds = need(res, "seconds", (int, float), where)
    samples = need(res, "samples", int, where)
    if samples >= 2 or samples < 0 or seconds < 0:
        raise MalformedInput(f"{where}: insufficient_samples on a stage of {seconds} s with {samples} "
                             "samples (addenda A1 and A3 cover only stages with fewer than two samples)")
    return SHORT_STAGE_REASON if seconds < SAMPLE_INTERVAL_S else FEW_SAMPLES_REASON


def stage_metrics(obs_dir: Path, raw: str, stage: str, resources: Dict[str, Any],
                  values: Dict[Tuple[str, str, str], Dict[str, Any]], pg: bool = False) -> None:
    """Extract every metric of one stage of one OK observation into ``values``. ``pg``: the stack
    includes PostgreSQL, so its memory total is MEMORY_UNVALIDATED until the method is validated."""
    where = f"{obs_dir}/{raw}"
    summary = read_json(obs_dir / "load" / f"{raw}.summary.json")
    checks = read_json(obs_dir / "checks" / f"{raw}.json")
    res_stages = need(resources, "stages", dict, f"{obs_dir}/resources.json")
    if raw not in res_stages:
        raise MalformedInput(f"{obs_dir}/resources.json: no stage {raw!r}")
    res = res_stages[raw]
    window = need(summary, "window", dict, where)
    if need(window, "ended_early", bool, where):
        raise MalformedInput(f"{where}: stage ended early in an OK observation (PLAN 9.4: "
                             "the observation is INVALID)")
    if need(checks, "not_equivalent", bool, f"{where} checks"):
        raise MalformedInput(f"{where}: the check says not_equivalent but the observation "
                             "does not")
    short = short_stage(res, f"{where} resources")
    # A1: a stage shorter than one sampling interval has no client-limit assessment. Its cells keep
    # ``client_limited`` None (not assessed), which no rule reads as limited, and say so.
    limited = None if short else need(res, "client_limited", bool, f"{where} resources")
    common: Dict[str, Any] = {"client_limited": limited}
    if short:
        common["client_limited_reason"] = short
    for cls, entry in need(summary, "classes", dict, where).items():
        lat = need(entry, "latency_us", dict, f"{where} {cls}")
        count = int(number(need(lat, "count", (int, float), f"{where} {cls}"), where))
        if count == 0:
            for metric in ("latency_p50_us", "latency_p95_us", "latency_p99_us",
                           "latency_max_us"):
                put(values, stage, cls, metric, None, reason="no successful request",
                    tail_n=0, sample_n=0, **common)
            continue
        p99 = need(lat, "p99", (int, float, str), f"{where} {cls}")
        if isinstance(p99, str) and p99 != "TAIL_LIMITED":
            raise MalformedInput(f"{where} {cls}: p99 is {p99!r}")
        sized = dict(common, sample_n=count)  # successful requests of the stage-class
        put(values, stage, cls, "latency_p50_us", number(lat.get("p50"), where), **sized)
        put(values, stage, cls, "latency_p95_us", number(lat.get("p95"), where),
            tail_n=count, tail_min=P95_MIN, **sized)
        put(values, stage, cls, "latency_p99_us", number(lat.get("p99_descriptive"), where),
            tail_n=0 if isinstance(p99, str) else count, **sized)
        put(values, stage, cls, "latency_max_us", number(lat.get("max"), where), **sized)
    put(values, stage, NO_CLASS, "throughput_ok_per_s",
        number(need(summary, "throughput_ok_per_s", (int, float), where), where), **common)
    if stage.startswith("U-"):
        put(values, stage, NO_CLASS, "update_ops_per_s",
            number(need(summary, "update_ops_per_s", (int, float), where), where), **common)
    if "offered_per_s" in summary:
        put(values, stage, NO_CLASS, "offered_per_s", number(summary["offered_per_s"], where))
    put(values, stage, NO_CLASS, "retried", number(summary.get("retried", 0), where))
    denominator = summary.get("offered") or need(summary, "requests", (int, float), where)
    totals: Dict[str, float] = {}
    for cls, outcomes in need(summary, "outcomes", dict, where).items():
        if not isinstance(outcomes, dict):
            raise MalformedInput(f"{where}: outcomes of {cls} are not an object")
        for outcome, n in outcomes.items():
            if outcome != "ok":
                totals[outcome] = totals.get(outcome, 0.0) + number(n, where)
    for outcome, n in sorted(totals.items()):
        put(values, stage, NO_CLASS, f"failures_pct.{outcome}",
            100.0 * n / denominator if denominator else None,
            **({} if denominator else {"reason": "nothing offered"}))
    answered = wrong = ambiguous = stale = intermediate = 0.0
    for cls, counts in need(checks, "classes", dict, f"{where} checks").items():
        answered += number(need(counts, "answered", (int, float), f"{where} {cls}"), where)
        wrong += number(counts.get("wrong", 0), where)
        ambiguous += number(counts.get("ambiguous", 0), where)
        stale += number(counts.get("stale", 0), where)
        intermediate += number(counts.get("intermediate", 0), where)
    put(values, stage, NO_CLASS, "wrong_answers", wrong)
    put(values, stage, NO_CLASS, "intermediate_answers", intermediate)
    put(values, stage, NO_CLASS, "stale_answers", stale)
    ok_requests = number(need(summary, "ok_requests", (int, float), where), where)
    if denominator:
        put(values, stage, NO_CLASS, "success_pct", 100.0 * ok_requests / denominator)
    thr = number(summary["throughput_ok_per_s"], where)
    put(values, stage, NO_CLASS, "throughput_correct_per_s",
        thr * (ok_requests - wrong) / ok_requests if ok_requests else 0.0)
    for label in G3_SENSITIVITY if (obs_dir / "load" / f"{raw}.freshness.json").exists() else ():
        path = obs_dir / "checks" / f"{raw}.stale-{label}.json"
        if not path.exists():
            for kind in ("wrong", "stale"):
                put(values, stage, NO_CLASS, f"{kind}_answers_{label}", None,
                    reason=f"no {label} sensitivity check")
            continue
        sens = need(read_json(path), "classes", dict, str(path))
        for kind in ("wrong", "stale"):
            put(values, stage, NO_CLASS, f"{kind}_answers_{label}",
                sum(number(c.get(kind, 0), str(path)) for c in sens.values()))
    if answered:
        put(values, stage, NO_CLASS, "ambiguous_share", 100.0 * ambiguous / answered)
        put(values, stage, NO_CLASS, "stale_share", 100.0 * stale / answered)
    rw = checks.get("read_your_writes")
    if stage == "U-bridge" and isinstance(rw, dict):
        for key, metric in (("after_cut_us", "rw_after_cut_us"),
                            ("after_link_us", "rw_after_link_us")):
            series = [number(v, where) for v in need(rw, key, list, f"{where} checks")]
            put(values, stage, NO_CLASS, metric,
                statistics.median(series) if series else None,
                **({} if series else {"reason": "no read-your-writes sample"}), **common)
    rwhere = f"{where} resources"
    unvalidated = pg and resources.get("pg_memory_method_validated") is not True
    if short:
        # A1: every resource metric is not available (None with a reason), never 0.
        for metric in SHORT_STAGE_METRICS:
            put(values, stage, NO_CLASS, metric, None, reason=short)
    else:
        put(values, stage, NO_CLASS, "stack_cores_mean",
            number(need(res, "stack_cores_mean", (int, float), rwhere), rwhere))
        ok = number(need(summary, "ok_requests", (int, float), where), where)
        cpu = number(need(res, "stack_cpu_s", (int, float), rwhere), rwhere)
        put(values, stage, NO_CLASS, "stack_cpu_s_per_ok", cpu / ok if ok else None,
            **({} if ok else {"reason": "no successful request"}))
        put(values, stage, NO_CLASS, "stack_total_steady_bytes",
            number(need(res, "stack_total_steady_bytes", (int, float), rwhere), rwhere),
            **({"memory_unvalidated": True} if unvalidated else {}))
    if res.get("stack_total_upper_steady_bytes") is not None:
        put(values, stage, NO_CLASS, "stack_total_upper_steady_bytes",
            number(res["stack_total_upper_steady_bytes"], rwhere))
    for key in ("stack_rss_steady_bytes", "stack_disk_written_bytes", "file_cache_delta_bytes",
                "load_cores_mean", "host_anon_increase_steady_bytes"):
        if res.get(key) is not None:
            put(values, stage, NO_CLASS, key, number(res[key], rwhere))
    fresh_path = obs_dir / "load" / f"{raw}.freshness.json"
    if fresh_path.exists():
        fresh = read_json(fresh_path)
        lags = [number(v, str(fresh_path)) for v in need(fresh, "lags_ms", list,
                                                          str(fresh_path))]
        censored = int(number(need(fresh, "censored", (int, float), str(fresh_path)),
                              str(fresh_path)))
        total = len(lags) + censored
        for q, metric in ((0.50, "lag_p50_ms"), (0.95, "lag_p95_ms"), (0.99, "lag_p99_ms")):
            value = nearest_rank(lags, censored, q)
            extra: Dict[str, Any] = {} if value is not None else {
                "reason": "the percentile falls on a censored commit" if total
                else "no marker commit"}
            if metric == "lag_p99_ms":
                extra["tail_n"] = total
            put(values, stage, NO_CLASS, metric, value, **extra, **common)
        put(values, stage, NO_CLASS, "lag_max_ms", max(lags) if lags else None,
            **({} if lags else {"reason": "no measured lag"}))
        put(values, stage, NO_CLASS, "lag_censored", float(censored))


def observation_metrics(obs_dir: Path, obs: Dict[str, Any]
                        ) -> Dict[str, Dict[Tuple[str, str, str], Dict[str, Any]]]:
    """Every metric of one usable observation, per arm (a PG-CTE observation also yields
    PG-BFS). Keys are (stage, class, metric)."""
    where = str(obs_dir / "observation.json")
    arm = obs["arm"]
    resources = read_json(obs_dir / "resources.json")
    out: Dict[str, Dict[Tuple[str, str, str], Dict[str, Any]]] = {arm: {}}
    for raw in stage_names(obs, where):
        target, stage = arm_stage(arm, raw)
        stage_metrics(obs_dir, raw, stage, resources, out.setdefault(target, {}), target in PG_ARMS)
    final = obs_dir / "checks" / "final.json"
    if final.exists() and read_json(final).get("not_equivalent") is True:
        raise MalformedInput(f"{final}: not_equivalent but the observation is not")
    whole = need(resources, "observation", dict, f"{obs_dir}/resources.json")
    unvalidated = arm in PG_ARMS and resources.get("pg_memory_method_validated") is not True
    put(out[arm], OBSERVATION_STAGE, NO_CLASS, "stack_total_peak_bytes",
        number(need(whole, "stack_total_peak_bytes", (int, float), where), where),
        **({"memory_unvalidated": True} if unvalidated else {}))
    for key in ("stack_rss_peak_bytes", "load_rss_peak_bytes", "jvm_heap_used_peak_bytes",
                "stack_total_upper_peak_bytes", "host_anon_increase_peak_bytes"):
        if whole.get(key) is not None:
            put(out[arm], OBSERVATION_STAGE, NO_CLASS, key, number(whole[key], where))
    return out


def budget_flag(obs_dir: Path) -> Optional[str]:
    """``EXCEEDS_BUDGET``, ``BUDGET_UNRESOLVED`` or None for one observation (``resources.json``).
    The runner's ``budget_status`` decides; older files carry only the boolean ``exceeds_budget``.
    UNRESOLVED (a PostgreSQL stack above the budget by its upper bound while the memory method is not
    validated, approved condition 4) is neither a breach nor compliance. None if absent."""
    path = obs_dir / "resources.json"
    if not path.exists():
        return None
    whole = read_json(path).get("observation")
    if not isinstance(whole, dict):
        raise MalformedInput(f"{path}: no observation object")
    status = whole.get("budget_status")
    if status is not None:
        if status not in ("WITHIN", "EXCEEDS", "UNRESOLVED"):
            raise MalformedInput(f"{path}: budget_status is {status!r}")
        return {"EXCEEDS": "EXCEEDS_BUDGET", "UNRESOLVED": "BUDGET_UNRESOLVED"}.get(status)
    flag = whole.get("exceeds_budget", False)
    if not isinstance(flag, bool):
        raise MalformedInput(f"{path}: exceeds_budget is not a boolean")
    return "EXCEEDS_BUDGET" if flag else None


def window_status(spec: Dict[str, Any], where: str) -> str:
    """Effective status of a window. The TOOLING form gives it directly (CONFORMING,
    NONCONFORMING, STOPPED_NONCONFORMING, OVER_MAXIMUM, INCOMPLETE). The runner form records
    the run's end (``COMPLETE``, ``NOT_STARTED`` or a stop status) in ``status`` and the
    conformity evaluation in ``conformity``: a COMPLETE window takes its conformity
    (``CONFORMITY_UNKNOWN`` when the evaluation gave no known value)."""
    status = need(spec, "status", str, where)
    if status in WINDOW_STATUSES:
        return status
    if status == "COMPLETE":
        conformity = spec.get("conformity")
        return conformity if conformity in ("CONFORMING", "NONCONFORMING", "OVER_MAXIMUM") \
            else "CONFORMITY_UNKNOWN"
    if status == "NOT_STARTED":
        return status
    raise MalformedInput(f"{where}: unknown status {status!r}")


def order_units(order: List[Any], where: str) -> set:
    """Planned units (arm, round) of a window. Two forms are accepted: one list of arms per
    round (rounds numbered from 1), or the runner's list of ``{arm, round, position}``
    objects (rounds as recorded)."""
    units = set()
    for index, row in enumerate(order):
        if isinstance(row, list) and all(isinstance(a, str) for a in row):
            units |= {(arm, index + 1) for arm in row}
        elif isinstance(row, dict) and isinstance(row.get("arm"), str) and \
                isinstance(row.get("round"), int) and not isinstance(row.get("round"), bool):
            units.add((row["arm"], row["round"]))
        else:
            raise MalformedInput(f"{where}: bad order entry {row!r}")
    return units


def load_window(directory: Path) -> Dict[str, Any]:
    """Read and validate one window: its specification and every observation listed."""
    spec = read_json(directory / "window.json")
    where = str(directory / "window.json")
    name = need(spec, "window", str, where)
    block = need(spec, "block", str, where)
    if block not in BLOCK_GROUP:
        raise MalformedInput(f"{where}: unknown block {block!r}")
    status = window_status(spec, where)
    need(spec, "formal", bool, where)
    dataset = need(spec, "dataset", str, where)
    arms = need(spec, "arms", list, where)
    expected_units = order_units(need(spec, "order", list, where), where)
    if block != "I":
        for arm in arms:
            if arm not in GROUP_OF_ARM:
                raise MalformedInput(f"{where}: unknown arm {arm!r}")
        group = BLOCK_GROUP[block]
        if group is not None:
            expected = REFERENCE[group]
            if spec.get("reference_arm") != expected:
                raise MalformedInput(f"{where}: reference_arm {spec.get('reference_arm')!r}, "
                                     f"the plan's is {expected}")
            for arm in arms:
                if GROUP_OF_ARM[arm] != group:
                    raise MalformedInput(f"{where}: arm {arm} is not in group {group}")
    observations = []
    for entry in need(spec, "observations", list, where):
        obs_name = entry.get("dir") if isinstance(entry, dict) else entry
        if not isinstance(obs_name, str) or "/" in obs_name or obs_name in ("", ".", ".."):
            raise MalformedInput(f"{where}: bad observation name {obs_name!r}")
        obs_dir = directory / "obs" / obs_name
        obs = read_json(obs_dir / "observation.json")
        owhere = str(obs_dir / "observation.json")
        for key, types in (("arm", str), ("round", int), ("attempt", int), ("status", str),
                           ("not_equivalent", bool), ("formal", bool),
                           ("invalid_reasons", list)):
            need(obs, key, types, owhere)
        if obs["status"] not in OBS_STATUSES:
            raise MalformedInput(f"{owhere}: unknown status {obs['status']!r}")
        if obs["attempt"] not in (0, 1):
            raise MalformedInput(f"{owhere}: attempt {obs['attempt']} (0 or 1)")
        if obs.get("window") != name or obs.get("block") != block or \
                obs.get("dataset") != dataset:
            raise MalformedInput(f"{owhere}: window, block or dataset differ from window.json")
        if block != "I" and (obs["arm"], obs["round"]) not in expected_units:
            raise MalformedInput(f"{owhere}: arm {obs['arm']} round {obs['round']} is not in "
                                 "the window's order")
        observations.append({"name": obs_name, "dir": obs_dir, "obs": obs})
    if block == "G1" and dataset in REAL_WORLD:
        block = "G1-R"  # analysed as its own block (r4), after the observations' block check
    return {"dir": directory, "name": name, "block": block, "dataset": dataset,
            "status": status, "formal": spec["formal"], "arms": arms,
            "expected_units": expected_units,
            "observations": observations, "start_unix": spec.get("start_unix"),
            "end_unix": spec.get("end_unix")}


def select_units(window: Dict[str, Any]) -> Tuple[Dict[Tuple[str, int], Dict[str, Any]],
                                                  List[Dict[str, Any]]]:
    """Units (arm, round) of a window with their state and chosen observation, and the
    exclusions. States: OK, NOT_EQUIVALENT, INVALID, FAILED, NONFORMAL, ABSENT."""
    grouped: Dict[Tuple[str, int], List[Dict[str, Any]]] = {}
    for item in window["observations"]:
        obs = item["obs"]
        grouped.setdefault((obs["arm"], obs["round"]), []).append(item)
    expected = set(grouped)
    if window["block"] != "I":
        expected |= window["expected_units"]
    units: Dict[Tuple[str, int], Dict[str, Any]] = {}
    exclusions: List[Dict[str, Any]] = []
    for key in sorted(expected):
        items = sorted(grouped.get(key, []), key=lambda i: i["obs"]["attempt"])
        if len({i["obs"]["attempt"] for i in items}) != len(items):
            raise MalformedInput(f"{window['name']}: duplicate attempt for {key}")
        ok = [i for i in items if i["obs"]["status"] == "OK"]
        if len(ok) > 1:
            raise MalformedInput(f"{window['name']}: two OK attempts for {key}")
        chosen = ok[0] if ok else None
        for item in items:
            if item is chosen:
                continue
            obs = item["obs"]
            exclusions.append({
                "window": window["name"], "block": window["block"],
                "dataset": window["dataset"], "observation": item["name"], "arm": key[0],
                "round": key[1], "attempt": obs["attempt"], "status": obs["status"],
                "reasons": list(obs.get("invalid_reasons") or []) +
                ([obs["failed_reason"]] if obs.get("failed_reason") else []),
                "replaced_by_attempt": chosen["obs"]["attempt"] if chosen else None})
        if chosen is None:
            state = items[-1]["obs"]["status"] if items else "ABSENT"
            if not items:
                exclusions.append({"window": window["name"], "block": window["block"],
                                   "dataset": window["dataset"], "observation": None,
                                   "arm": key[0], "round": key[1], "attempt": None,
                                   "status": "ABSENT", "reasons": ["not run"],
                                   "replaced_by_attempt": None})
            units[key] = {"state": state, "item": None}
            continue
        obs = chosen["obs"]
        state = "OK"
        if obs["not_equivalent"]:
            state = "NOT_EQUIVALENT"
            reasons = ["not equivalent: " + ", ".join(obs.get("not_equivalent_stages") or [])]
        elif window["formal"] and not obs["formal"]:
            state = "NONFORMAL"
            reasons = ["non-formal observation in a formal window"]
        if state != "OK":
            exclusions.append({"window": window["name"], "block": window["block"],
                               "dataset": window["dataset"], "observation": chosen["name"],
                               "arm": key[0], "round": key[1], "attempt": obs["attempt"],
                               "status": state, "reasons": reasons,
                               "replaced_by_attempt": None})
        units[key] = {"state": state, "item": chosen}
    return units, exclusions


# --------------------------------------------------------------------------- cells


def cell_rules(block: str, dataset: str, stage: str, cls: str, metric: str) -> Dict[str, bool]:
    """Which r5 rules apply to a cell. ``descriptive_tail`` (R5-3): a per-class p95 or p99 of an
    M stage (``M1``, ``M2``, ``M3``, ``MH``; PG-BFS's ``M1`` included) on a 100k dataset.
    ``sample_rule`` (R5-4): a negative-query class of ``snap-amazon``. O(1)."""
    return {"descriptive_tail": dataset.endswith(SIZE_100K) and metric in TAIL_METRICS
            and stage.startswith("M") and cls != NO_CLASS,
            "sample_rule": dataset == AMAZON and cls.startswith(NEGATIVE_PREFIX)}


def summarize_arm(rounds: List[Dict[str, Any]], kind: str,
                  rules: Optional[Dict[str, bool]] = None) -> Dict[str, Any]:
    """Absolute value of one arm in one cell: median over rounds with its order-statistic
    interval and coverage (classed kinds), or median and range (descriptive kinds).

    ``rules`` (``cell_rules``): ``descriptive_tail`` gives the flag TAIL_DESCRIPTIVE and a range
    instead of an interval, with the sample sizes (R5-3); ``sample_rule`` gives the flag
    INSUFFICIENT_SAMPLE when a round has fewer than ``P95_MIN`` successful requests (R5-4)."""
    rules = rules or {}
    usable = [r["value"] for r in rounds if r.get("value") is not None]
    out: Dict[str, Any] = {"rounds": rounds, "n": len(usable),
                           "median": statistics.median(usable) if usable else None}
    sizes = [r["sample_n"] for r in rounds if r.get("sample_n") is not None]
    if sizes:
        out["sample_n"] = {"per_round": sizes, "total": sum(sizes), "min": min(sizes)}
    descriptive = bool(rules.get("descriptive_tail"))
    insufficient = bool(rules.get("sample_rule")) and any(
        r.get("sample_n", 0) < P95_MIN for r in rounds)
    tail_limited = any(
        ("tail_min" in r and r.get("tail_n", 0) < r["tail_min"])
        or (kind == "tail" and r.get("tail_n", TAIL_MIN) < TAIL_MIN) for r in rounds)
    limited = any(r.get("client_limited") for r in rounds)
    flags = []
    if tail_limited:
        flags.append("TAIL_LIMITED")
    if descriptive:
        flags.append("TAIL_DESCRIPTIVE")
    if insufficient:
        flags.append("INSUFFICIENT_SAMPLE")
    if any(r.get("memory_unvalidated") for r in rounds):
        flags.append("MEMORY_UNVALIDATED")
    if limited and kind in ("time", "tail", "throughput"):
        flags.append("CLIENT_LIMITED")
        if kind == "throughput":
            flags.append("LOWER_BOUND")
    out["flags"] = flags
    if kind in CLASSED_KINDS and not (tail_limited or descriptive or insufficient):
        out["interval"] = order_interval(usable)
        out["coverage"] = coverage(len(usable))
    else:
        out["range"] = order_interval(usable)
    return out


def paired(x_rounds: List[Dict[str, Any]], y_rounds: List[Dict[str, Any]]
           ) -> List[Dict[str, Any]]:
    """Per-round ``d = ln(X / Y)`` over the rounds (window, round) both arms have, with
    positive values. O(n)."""
    y_by = {(r["window"], r["round"]): r for r in y_rounds}
    out = []
    for x in x_rounds:
        y = y_by.get((x["window"], x["round"]))
        if y is None or x.get("value") is None or y.get("value") is None:
            continue
        if x["value"] <= 0 or y["value"] <= 0:
            continue
        out.append({"window": x["window"], "round": x["round"],
                    "d": math.log(x["value"] / y["value"])})
    return out


def pair_cell(kind: str, x: str, y: str, arms: Dict[str, Dict[str, Any]],
              states: Dict[str, List[str]], planned: int, label: Optional[str]
              ) -> Dict[str, Any]:
    """Paired change of X against reference Y in one cell and its class (rules 1-6 of the
    module docstring)."""
    rounds = paired(arms[x]["rounds"], arms[y]["rounds"])
    ds = [r["d"] for r in rounds]
    out: Dict[str, Any] = {"x": x, "y": y, "rounds": rounds, "n": len(ds),
                           "planned": planned, "flags": []}
    flags_x, flags_y = arms[x]["flags"], arms[y]["flags"]
    client_limited = "CLIENT_LIMITED" in flags_x or "CLIENT_LIMITED" in flags_y
    tail_limited = "TAIL_LIMITED" in flags_x or "TAIL_LIMITED" in flags_y
    memory_unvalidated = "MEMORY_UNVALIDATED" in flags_x or "MEMORY_UNVALIDATED" in flags_y
    descriptive = "TAIL_DESCRIPTIVE" in flags_x or "TAIL_DESCRIPTIVE" in flags_y
    insufficient = "INSUFFICIENT_SAMPLE" in flags_x or "INSUFFICIENT_SAMPLE" in flags_y
    publish = not (client_limited or tail_limited or memory_unvalidated or descriptive
                   or insufficient)
    if publish and ds:
        m = statistics.median(ds)
        out["median_log"] = m
        out["change_pct"] = 100.0 * (math.exp(m) - 1.0)
        bounds = order_interval(ds)
        out["interval_log"] = bounds
        out["interval_pct"] = None if bounds is None else \
            [100.0 * (math.exp(b) - 1.0) for b in bounds]
        out["coverage"] = coverage(len(ds))
    not_equivalent = any(arms[a]["n"] == 0 and "NOT_EQUIVALENT" in states.get(a, [])
                         for a in (x, y))
    missing = [s for a in (x, y) for s in states.get(a, []) if s != "OK"]
    if label is not None:
        cls = label
    elif not_equivalent:
        cls = "NOT_EQUIVALENT"
    elif insufficient:
        cls = "INSUFFICIENT_SAMPLE"
    elif client_limited:
        cls = "CLIENT_LIMITED"
    elif tail_limited:
        cls = "TAIL_LIMITED"
    elif descriptive:
        cls = "TAIL_DESCRIPTIVE"
    elif memory_unvalidated:
        cls = "MEMORY_UNVALIDATED"
    elif not ds and missing and all(s == "INVALID" for s in missing):
        cls = "INVALID"
    elif len(ds) < planned or out.get("interval_log") is None:
        cls = "INCOMPLETE"
    elif len(ds) > planned:
        raise MalformedInput(f"{len(ds)} paired rounds for {x} against {y}, planned {planned}")
    else:
        lo, hi = out["interval_log"]
        if kind == "throughput":  # higher is better: classify ln(Y / X)
            lo, hi = -hi, -lo
        cls = margin_class(lo, hi, kind)
    out["class"] = cls
    if client_limited:
        out["flags"].append("CLIENT_LIMITED")
    if tail_limited:
        out["flags"].append("TAIL_LIMITED")
    if descriptive:
        out["flags"].append("TAIL_DESCRIPTIVE")
    if insufficient:
        out["flags"].append("INSUFFICIENT_SAMPLE")
    if memory_unvalidated:
        out["flags"].append("MEMORY_UNVALIDATED")
    if any(s == "NOT_EQUIVALENT" for a in (x, y) for s in states.get(a, [])):
        out["flags"].append("NOT_EQUIVALENT_ROUNDS_EXCLUDED")
    return out


def analyze_pool(windows: List[Dict[str, Any]], scope: str, label: Optional[str]
                 ) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Cells of one block and dataset over ``windows`` (all conforming and formal, or one
    window analyzed descriptively with ``label`` as its class). Returns cells and
    exclusions."""
    block, dataset = windows[0]["block"], windows[0]["dataset"]
    exclusions: List[Dict[str, Any]] = []
    #: arm -> list of (window, round, state)
    unit_states: Dict[str, List[Tuple[str, int, str]]] = {}
    #: arm -> set of declared stages
    declared: Dict[str, set] = {}
    #: arm -> exceeds budget
    budget: Dict[str, str] = {}
    #: (stage, class, metric) -> arm -> rounds
    data: Dict[Tuple[str, str, str], Dict[str, List[Dict[str, Any]]]] = {}
    arms_seen: set = set()
    for window in windows:
        units, excl = select_units(window)
        exclusions.extend(excl)
        arms_seen.update(window["arms"])
        for item in window["observations"]:
            obs = item["obs"]
            flag = budget_flag(item["dir"])
            if flag is not None:
                for a in [obs["arm"]] + (["PG-BFS"] if obs["arm"] == "PG-CTE" else []):
                    if budget.get(a) != "EXCEEDS_BUDGET":
                        budget[a] = flag
            for raw in stage_names(obs, str(item["dir"])):
                target, stage = arm_stage(obs["arm"], raw)
                declared.setdefault(target, set()).add(stage)
                arms_seen.add(target)
        for (arm, rnd), unit in units.items():
            targets = [arm] + (["PG-BFS"] if arm == "PG-CTE" and "PG-BFS" in declared else [])
            for target in targets:
                unit_states.setdefault(target, []).append((window["name"], rnd, unit["state"]))
            if unit["state"] != "OK":
                continue
            item = unit["item"]
            for target, values in observation_metrics(item["dir"], item["obs"]).items():
                for key, value in values.items():
                    data.setdefault(key, {}).setdefault(target, []).append(
                        {"window": window["name"], "round": rnd, **value})
    planned = PLANNED_ROUNDS[block]
    cells = []
    for key in sorted(data):
        stage, cls, metric = key
        kind, direction, unit = metric_kind(metric)
        arms: Dict[str, Dict[str, Any]] = {}
        for arm in sorted(arms_seen):
            if arm not in data[key] and stage != OBSERVATION_STAGE and \
                    stage not in declared.get(arm, {stage}):
                continue
            if stage == OBSERVATION_STAGE and arm == "PG-BFS":
                continue
            summary = summarize_arm(data[key].get(arm, []), kind,
                                    cell_rules(block, dataset, stage, cls, metric))
            summary["states"] = [s for _, _, s in unit_states.get(arm, [])]
            if budget.get(arm):
                summary["flags"].append(budget[arm])
            arms[arm] = summary
        pairs = []
        if kind in CLASSED_KINDS:
            for x in sorted(arms):
                ref = REFERENCE[GROUP_OF_ARM[x]]
                if x == ref or ref not in arms:
                    continue
                states = {a: arms[a]["states"] for a in (x, ref)}
                pair = pair_cell(kind, x, ref, arms, states, planned, label)
                for a in (x, ref):
                    for flag in ("EXCEEDS_BUDGET", "BUDGET_UNRESOLVED"):
                        if flag in arms[a]["flags"]:
                            pair["flags"].append(f"{flag}:{a}")
                pairs.append(pair)
        cells.append({"scope": scope, "block": block, "dataset": dataset, "stage": stage,
                      "query_class": cls, "metric": metric, "kind": kind, "direction": direction,
                      "unit": unit, "margin": MARGINS.get(kind), "arms": arms,
                      "pairs": pairs})
    return cells, exclusions


def topology(dataset: str) -> str:
    """Dataset name without its size suffix (``sparse-d4-100000`` -> ``sparse-d4``)."""
    head, _, tail = dataset.rpartition("-")
    return head if head and tail.isdigit() else dataset


def statements(cells: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """One CF5 statement per block, topology and non-reference arm over the pooled
    (classified) cells, naming the cells that go against it."""
    families: Dict[Tuple[str, str, str, str], List[Tuple[str, str]]] = {}
    for cell in cells:
        if cell["scope"] != "pooled":
            continue
        for pair in cell["pairs"]:
            if pair["class"] == "INSUFFICIENT_SAMPLE":
                continue  # R5-4: no part in any comparative statement
            key = (cell["block"], topology(cell["dataset"]), pair["x"], pair["y"])
            name = f"{cell['dataset']} {cell['stage']} {cell['query_class']} {cell['metric']}"
            families.setdefault(key, []).append((name, pair["class"]))
    out = []
    for (block, topo, x, y), members in sorted(families.items()):
        classes = [c for _, c in members]
        statement = statement_for(classes)
        against = {"prefer reference": FAVOURABLE, "prefer cluster-forest": UNFAVOURABLE,
                   "mixed results": FAVOURABLE | UNFAVOURABLE,
                   "isolated differences": FAVOURABLE | UNFAVOURABLE,
                   "insufficient evidence": NO_EVIDENCE}.get(statement, set())
        if statement == "prefer cluster-forest":
            statement = f"prefer {x}"
        out.append({"block": block, "group": BLOCK_GROUP.get(block) or GROUP_OF_ARM[x],
                    "topology": topo, "arm": x, "reference": y, "statement": statement,
                    "cells": len(members),
                    "classes": {c: classes.count(c) for c in sorted(set(classes))},
                    "named_cells": sorted(n for n, c in members if c in against)})
    return out


def insufficient_sample(cells: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Every cell with an INSUFFICIENT_SAMPLE arm (R5-4: the report lists them), with each arm's
    per-round successful requests. O(cells)."""
    out = []
    for cell in cells:
        arms = {a: s.get("sample_n") for a, s in cell["arms"].items()
                if "INSUFFICIENT_SAMPLE" in s["flags"]}
        if arms:
            out.append({"scope": cell["scope"], "block": cell["block"], "dataset": cell["dataset"],
                        "stage": cell["stage"], "query_class": cell["query_class"],
                        "metric": cell["metric"], "arms": arms})
    return out


def comparison_counts(cells: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Number of comparisons made (PLAN 12.3): pooled paired cells with an interval, and how
    many got a margin class."""
    pooled = [p for c in cells if c["scope"] == "pooled" for p in c["pairs"]]
    by_class: Dict[str, int] = {}
    for p in pooled:
        by_class[p["class"]] = by_class.get(p["class"], 0) + 1
    return {"paired_cells": len(pooled),
            "with_interval": sum(1 for p in pooled if p.get("interval_log") is not None),
            "with_margin_class": sum(1 for p in pooled if p["class"] in MARGIN_CLASSES),
            "by_class": dict(sorted(by_class.items())),
            "correction": "none (PLAN 12.3: no release decision, no overall claim)"}


def tradeoff(cells: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """PLAN 12.4: per G3 dataset, absolute medians of PG-CTE (G1) beside PGK-F (G3) and N4J-CY
    (G1) beside N4J-GDS (G3), with the G3 arm's freshness. No ratio, class or pairing."""
    index: Dict[Tuple[str, str, str, str, str], Dict[str, Any]] = {}
    for cell in cells:
        if cell["scope"] != "pooled":
            continue
        for arm, summary in cell["arms"].items():
            index[(cell["block"], cell["dataset"], cell["stage"], cell["query_class"],
                   cell["metric"], arm)] = summary  # type: ignore[index]
    datasets = sorted({c["dataset"] for c in cells if c["scope"] == "pooled"
                       and c["block"] == "G3"})
    out = []
    for dataset in datasets:
        for single, derived in TRADEOFF_PAIRS:
            rows = []
            keys = sorted({(k[2], k[3], k[4]) for k in index
                           if k[1] == dataset and k[0] == "G3" and k[5] == derived
                           and k[4] in TRADEOFF_METRICS + TRADEOFF_FRESHNESS})
            for stage, cls, metric in keys:
                a = index.get(("G1", dataset, stage, cls, metric, single))
                b = index.get(("G3", dataset, stage, cls, metric, derived))
                if metric in TRADEOFF_FRESHNESS:
                    a = None
                if a is None and b is None:
                    continue
                rows.append({"stage": stage, "query_class": cls, "metric": metric,
                             "unit": metric_kind(metric)[2],
                             single: None if a is None else {"median": a["median"],
                                                             "n": a["n"]},
                             derived: None if b is None else {"median": b["median"],
                                                              "n": b["n"]}})
            if rows:
                out.append({"dataset": dataset, "single": single, "derived": derived,
                            "label": TRADEOFF_LABEL, "rows": rows})
    return out


def import_block(windows: List[Dict[str, Any]]) -> Tuple[List[Dict[str, Any]],
                                                         List[Dict[str, Any]]]:
    """Block I (PLAN 12.3): median and range per system, dataset and field over the usable
    repetitions; no interval."""
    values: Dict[Tuple[str, str], Dict[str, List[float]]] = {}
    exclusions: List[Dict[str, Any]] = []
    for window in windows:
        for item in window["observations"]:
            obs = item["obs"]
            if obs["status"] != "OK" or obs["not_equivalent"]:
                exclusions.append({"window": window["name"], "block": "I",
                                   "dataset": window["dataset"], "observation": item["name"],
                                   "arm": obs["arm"], "round": obs["round"],
                                   "attempt": obs["attempt"],
                                   "status": "NOT_EQUIVALENT" if obs["status"] == "OK"
                                   else obs["status"],
                                   "reasons": list(obs.get("invalid_reasons") or []) +
                                   ([obs["failed_reason"]] if obs.get("failed_reason")
                                    else []),
                                   "replaced_by_attempt": None})
                continue
            path = item["dir"] / "import.json"
            record = read_json(path)
            system = need(record, "system", str, str(path))
            dataset = need(record, "dataset", str, str(path))
            entry = values.setdefault((system, dataset), {f: [] for f in IMPORT_FIELDS})
            entry.setdefault("_repetitions", [])
            entry["_repetitions"].append(need(record, "repetition", int, str(path)))
            for field in IMPORT_FIELDS:
                v = need(record, field, (int, float), str(path), nullable=True)
                if v is not None:
                    entry[field].append(float(v))
    out = []
    for (system, dataset), entry in sorted(values.items()):
        row: Dict[str, Any] = {"system": system, "dataset": dataset,
                               "repetitions": sorted(entry["_repetitions"]),
                               "note": IMPORT_NOTE}
        for field in IMPORT_FIELDS:
            series = entry[field]
            row[field] = {"n": len(series),
                          "median": statistics.median(series) if series else None,
                          "range": [min(series), max(series)] if series else None}
        out.append(row)
    return out, exclusions


def analyze(run: Path, include_nonformal: bool = False) -> Dict[str, Any]:
    """Analyze every window under ``run/windows`` (see the module docstring)."""
    root = run / "windows"
    if not root.is_dir():
        raise MalformedInput(f"{run}: no windows/ directory")
    windows = [load_window(d) for d in sorted(root.iterdir()) if d.is_dir()]
    if not windows:
        raise MalformedInput(f"{root}: no window")
    names = [w["name"] for w in windows]
    if len(set(names)) != len(names):
        raise MalformedInput("two windows have the same name")
    listing, skipped = [], []
    pools: Dict[Tuple[str, str], List[Dict[str, Any]]] = {}
    descriptive: List[Tuple[Dict[str, Any], str]] = []
    import_windows = []
    for w in windows:
        use = "classified"
        if not w["formal"] and not include_nonformal:
            use = "skipped (non-formal)"
            skipped.append(w["name"])
        elif w["block"] == "I":
            use = "import (descriptive)"
            import_windows.append(w)
        elif not w["formal"]:
            use = "descriptive (NONFORMAL)"
            descriptive.append((w, "NONFORMAL"))
        elif w["status"] != "CONFORMING":
            use = f"descriptive ({w['status']})"
            descriptive.append((w, w["status"]))
        elif w["name"] in SUPERSEDED_WINDOWS:
            use = "descriptive (SUPERSEDED, addendum A4)"
            descriptive.append((w, "SUPERSEDED"))
        else:
            pools.setdefault((w["block"], w["dataset"]), []).append(w)
        listing.append({"window": w["name"], "block": w["block"], "dataset": w["dataset"],
                        "status": w["status"], "formal": w["formal"], "use": use,
                        "observations": len(w["observations"])})
    cells: List[Dict[str, Any]] = []
    exclusions: List[Dict[str, Any]] = []
    for (_, _), pool in sorted(pools.items()):
        c, e = analyze_pool(pool, "pooled", None)
        cells += c
        exclusions += e
    for w, label in descriptive:
        c, e = analyze_pool([w], f"window:{w['name']}", label)
        cells += c
        exclusions += e
    imports, e = import_block(import_windows)
    exclusions += e
    return {"schema": SCHEMA, "run": str(run), "include_nonformal": include_nonformal,
            "windows": listing, "skipped_windows": skipped, "exclusions": exclusions,
            "cells": cells, "comparisons": comparison_counts(cells),
            "statements": statements(cells), "tradeoff": tradeoff(cells),
            "insufficient_sample": insufficient_sample(cells),
            "g3_sensitivity": g3_sensitivity(cells), "g3_declaration": G3_DECLARATION,
            "import": imports, "import_note": IMPORT_NOTE}


G3_ROWS = (("1 s (main)", "wrong_answers", "stale_answers"),
           ("250 ms", "wrong_answers_250ms", "stale_answers_250ms"),
           ("literal (largest marker lag)", "wrong_answers_literal", "stale_answers_literal"))


def g3_sensitivity(cells: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Per G3 arm, dataset and stage: wrong and stale answers under each stale bound (sum over
    rounds) and the largest marker lag (maximum over rounds), always all three rules (approved
    condition 1). A rule with wrong answers would make that stage NOT_EQUIVALENT under that rule;
    only the main rule decides. Values are counts and a maximum: no interval."""
    by: Dict[Tuple[str, str, str], Dict[str, Any]] = {}
    wanted = {m for _, w, st in G3_ROWS for m in (w, st)} | {"lag_max_ms"}
    for cell in cells:
        if cell["metric"] not in wanted:
            continue
        for arm, summary in cell["arms"].items():
            if GROUP_OF_ARM.get(arm) != "G3":
                continue
            key = (arm, cell["dataset"], cell["stage"])
            vals = [r["value"] for r in summary["rounds"] if r.get("value") is not None]
            if cell["metric"] == "lag_max_ms":
                by.setdefault(key, {})["lag_max_ms"] = max(vals) if vals else None
            else:
                by.setdefault(key, {})[cell["metric"]] = sum(vals) if vals else None
    out = []
    for (arm, dataset, stage), v in sorted(by.items()):
        if "wrong_answers" not in v or "lag_max_ms" not in v:
            continue
        out.append({"arm": arm, "dataset": dataset, "stage": stage, "lag_max_ms": v.get("lag_max_ms"),
                    "rules": [{"rule": label, "wrong": v.get(w), "stale": v.get(st),
                               "would_be_not_equivalent": None if v.get(w) is None else v[w] > 0}
                              for label, w, st in G3_ROWS]})
    return out


# --------------------------------------------------------------------------- markdown


def fmt(value: Optional[float], digits: int = 3) -> str:
    """Compact number: ``-`` for None, integers without decimals, otherwise ``digits``
    significant digits."""
    if value is None:
        return "-"
    if float(value).is_integer() and abs(value) < 1e15:
        return str(int(value))
    return f"{value:.{digits}g}"


def fmt_arm(summary: Optional[Dict[str, Any]]) -> str:
    """``median [lo, hi]`` (interval) or ``median (range lo-hi)``, with flags."""
    if summary is None:
        return "-"
    text = fmt(summary["median"])
    if summary.get("interval"):
        lo, hi = summary["interval"]
        text += f" [{fmt(lo)}, {fmt(hi)}]"
    elif summary.get("range"):
        lo, hi = summary["range"]
        text += f" (range {fmt(lo)}-{fmt(hi)})"
    text += f" n={summary['n']}"
    sizes = summary.get("sample_n")
    if sizes and {"TAIL_DESCRIPTIVE", "INSUFFICIENT_SAMPLE", "TAIL_LIMITED"} & set(summary["flags"]):
        text += f" requests={sizes['total']} (min {sizes['min']}/round)"  # R5-3: sample sizes
    if summary["flags"]:
        text += " " + ",".join(summary["flags"])
    return text


def fmt_change(pair: Dict[str, Any]) -> str:
    """Paired change ``+x % [lo %, hi %]``."""
    if pair.get("change_pct") is None:
        return "-"
    text = f"{pair['change_pct']:+.1f} %"
    if pair.get("interval_pct"):
        lo, hi = pair["interval_pct"]
        text += f" [{lo:+.1f} %, {hi:+.1f} %]"
    return text


def markdown(result: Dict[str, Any]) -> str:
    """Report tables of an analysis (see the module docstring)."""
    lines = ["# External connectivity comparison: analysis", "",
             f"Schema `{result['schema']}`. Protocol: `results/ext-connectivity-v1.7.0/"
             "PLAN.md`, sections 9, 11 and 12. Classes are written from X's perspective "
             "relative to the group's reference arm Y. Absolute values: median over rounds "
             "with the order-statistic interval [x(1), x(n)]; descriptive metrics: median and "
             "range. A latency percentile is a statistic of one observation, not an interval.",
             "", "## Windows", "", "| Window | Block | Dataset | Status | Formal | Use | "
             "Observations |", "| --- | --- | --- | --- | --- | --- | --- |"]
    for w in result["windows"]:
        lines.append(f"| {w['window']} | {w['block']} | {w['dataset']} | {w['status']} | "
                     f"{'yes' if w['formal'] else 'no'} | {w['use']} | {w['observations']} |")
    comp = result["comparisons"]
    lines += ["", "## Comparisons made", "",
              f"{comp['paired_cells']} paired cells, {comp['with_interval']} with an interval, "
              f"{comp['with_margin_class']} with a margin class. No correction for multiple "
              "comparisons (PLAN 12.3); one interval excluding zero is not a claim on its own.",
              "", "| Class | Cells |", "| --- | --- |"]
    lines += [f"| {k} | {v} |" for k, v in comp["by_class"].items()]
    lines += ["", "## Observations not used", "",
              "| Window | Observation | Arm | Round | Attempt | Status | Reasons | "
              "Replaced by attempt |", "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for e in result["exclusions"]:
        lines.append(f"| {e['window']} | {e['observation'] or '-'} | {e['arm']} | "
                     f"{e['round']} | {fmt(e['attempt'])} | {e['status']} | "
                     f"{'; '.join(e['reasons']) or '-'} | {fmt(e['replaced_by_attempt'])} |")
    if not result["exclusions"]:
        lines.append("| none | | | | | | | |")
    lines += ["", "## Statements per topology and group", "",
              "Closed CF5 set, every class of every paired cell of the topology (no average "
              "over cells). Named cells go against the statement.", "",
              "| Block | Topology | Arm | Reference | Statement | Cells | Classes | Named cells |",
              "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for s in result["statements"]:
        classes = ", ".join(f"{k} {v}" for k, v in s["classes"].items())
        lines.append(f"| {s['block']} | {s['topology']} | {s['arm']} | {s['reference']} | "
                     f"**{s['statement']}** | {s['cells']} | {classes} | "
                     f"{'; '.join(s['named_cells']) or '-'} |")
    lines += ["", "## Cells with an insufficient sample (R5-4)", "",
              "Negative-query classes of `snap-amazon` with fewer than 200 successful requests in "
              "a round: values and correctness published, no class, no part in any statement.", "",
              "| Scope | Stage | Class | Metric | Arm | Successful requests per round |",
              "| --- | --- | --- | --- | --- | --- |"]
    for c in result["insufficient_sample"]:
        for arm, sizes in sorted(c["arms"].items()):
            per_round = ", ".join(str(n) for n in (sizes or {}).get("per_round", [])) or "-"
            lines.append(f"| {c['scope']} | {c['stage']} | {c['query_class']} | {c['metric']} | "
                         f"{arm} | {per_round} |")
    if not result["insufficient_sample"]:
        lines.append("| none | | | | | |")
    scopes: Dict[Tuple[str, str, str], List[Dict[str, Any]]] = {}
    for cell in result["cells"]:
        scopes.setdefault((cell["scope"], cell["block"], cell["dataset"]), []).append(cell)
    for (scope, block, dataset), cells in sorted(scopes.items()):
        title = f"## {block} — {dataset}"
        if scope != "pooled":
            title += f" ({scope}, descriptive: no class)"
        lines += ["", title, "", "### Paired cells", "",
                  "| Stage | Query class | Metric | Unit | X | X: median [interval] | "
                  "Y: median [interval] | Change X vs Y [interval] | Rounds (coverage) | "
                  "Class | Flags |",
                  "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
        for cell in cells:
            for pair in cell["pairs"]:
                cov = pair.get("coverage")
                rounds = f"{pair['n']}/{pair['planned']}" + \
                    (f" ({100 * cov:.1f} %)" if cov is not None else "")
                lines.append(
                    f"| {cell['stage']} | {cell['query_class']} | {cell['metric']} | "
                    f"{cell['unit']} | "
                    f"{pair['x']} | {fmt_arm(cell['arms'].get(pair['x']))} | "
                    f"{pair['y']}: {fmt_arm(cell['arms'].get(pair['y']))} | "
                    f"{fmt_change(pair)} | {rounds} | **{pair['class']}** | "
                    f"{', '.join(pair['flags']) or '-'} |")
        lines += ["", "### Absolute values (descriptive and context metrics, and arms without "
                  "a pair)", "", "| Stage | Query class | Metric | Unit | Arm | Median "
                  "[interval] or (range) |", "| --- | --- | --- | --- | --- | --- |"]
        for cell in cells:
            paired_arms = {a for p in cell["pairs"] for a in (p["x"], p["y"])}
            for arm, summary in cell["arms"].items():
                if arm in paired_arms:
                    continue
                lines.append(f"| {cell['stage']} | {cell['query_class']} | {cell['metric']} | "
                             f"{cell['unit']} | {arm} | {fmt_arm(summary)} |")
    lines += ["", f"## Trade-off view across groups — {TRADEOFF_LABEL}", ""]
    if not result["tradeoff"]:
        lines.append("No G3 dataset was analyzed.")
    for t in result["tradeoff"]:
        lines += [f"### {t['dataset']}: {t['single']} (G1) and {t['derived']} (G3) — "
                  f"{t['label']}", "",
                  "Absolute medians only: no ratio, no class, no pairing.", "",
                  f"| Stage | Query class | Metric | Unit | {t['single']} | {t['derived']} |",
                  "| --- | --- | --- | --- | --- | --- |"]
        for row in t["rows"]:
            cells_text = []
            for arm in (t["single"], t["derived"]):
                v = row[arm]
                cells_text.append("-" if v is None else f"{fmt(v['median'])} n={v['n']}")
            lines.append(f"| {row['stage']} | {row['query_class']} | {row['metric']} | "
                         f"{row['unit']} | {cells_text[0]} | {cells_text[1]} |")
        lines.append("")
    lines += ["", "## G3 stale bound: main rule and sensitivity", "", result["g3_declaration"], ""]
    if not result.get("g3_sensitivity"):
        lines.append("No G3 stage was analyzed.")
    else:
        lines += ["| Arm | Dataset | Stage | Largest marker lag (ms) | Rule | Wrong answers | "
                  "Stale answers | Not equivalent under this rule |",
                  "| --- | --- | --- | --- | --- | --- | --- | --- |"]
        for row in result["g3_sensitivity"]:
            for r in row["rules"]:
                ne = "-" if r["would_be_not_equivalent"] is None else (
                    "yes" if r["would_be_not_equivalent"] else "no")
                lines.append(f"| {row['arm']} | {row['dataset']} | {row['stage']} | "
                             f"{fmt(row['lag_max_ms'])} | {r['rule']} | {fmt(r['wrong'])} | "
                             f"{fmt(r['stale'])} | {ne} |")
    lines += ["", "## Import and cold start (block I)", "", result["import_note"], ""]
    if result["import"]:
        lines += ["| System | Dataset | Repetitions | " + " | ".join(IMPORT_FIELDS) + " |",
                  "| --- | --- | --- | " + " | ".join("---" for _ in IMPORT_FIELDS) + " |"]
        for row in result["import"]:
            parts = []
            for field in IMPORT_FIELDS:
                v = row[field]
                parts.append("-" if v["median"] is None else
                             f"{fmt(v['median'])} (range {fmt(v['range'][0])}-"
                             f"{fmt(v['range'][1])}) n={v['n']}")
            lines.append(f"| {row['system']} | {row['dataset']} | "
                         f"{len(row['repetitions'])} | " + " | ".join(parts) + " |")
    else:
        lines.append("No import window was analyzed.")
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------------- command line


def main(argv: Optional[List[str]] = None) -> int:
    """Command line; returns the exit status (2 on malformed input)."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--run", required=True, help="campaign evidence directory")
    parser.add_argument("--out-json", required=True)
    parser.add_argument("--out-md", required=True)
    formal = parser.add_mutually_exclusive_group()
    formal.add_argument("--only-formal", dest="include_nonformal", action="store_false",
                        default=False, help="skip non-formal windows (default)")
    formal.add_argument("--include-nonformal", dest="include_nonformal", action="store_true",
                        help="analyze non-formal windows descriptively (NONFORMAL)")
    args = parser.parse_args(argv)
    run = confined_directory(args.run, "--run")
    outputs = []
    for value, what in ((args.out_json, "--out-json"), (args.out_md, "--out-md")):
        path = confined(value, what)
        if path.exists():
            parser.error(f"{path} already exists")
        if not path.parent.is_dir():
            parser.error(f"{path.parent} is not a directory")
        outputs.append(path)
    try:
        result = analyze(run, args.include_nonformal)
    except MalformedInput as error:
        print(f"analyze_xcomp: malformed input: {error}", file=sys.stderr)
        return 2
    with outputs[0].open("x") as handle:
        handle.write(json.dumps(result, indent=1, sort_keys=True, ensure_ascii=False) + "\n")
    with outputs[1].open("x") as handle:
        handle.write(markdown(result))
    print(json.dumps({"comparisons": result["comparisons"]["paired_cells"],
                      "statements": len(result["statements"]),
                      "exclusions": len(result["exclusions"])}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
