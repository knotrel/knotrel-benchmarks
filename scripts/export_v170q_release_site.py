#!/usr/bin/env python3
"""Exports the v1.7.0 release entry of the benchmark site from the v1.7.0 qualification.

The v1.7.0 qualification against the published v1.6.0 (``results/v1.7.0-qualification``) measured one
candidate, ``3b9ad2d``, on the only code that changed since v1.6.0: the PostgreSQL feeder. Optimization A
(knotrel#380) is in the candidate; optimization B (knotrel#381) was evaluated as a third arm and is not
in the release (maintainer, 2026-12-14). The release commit ``cc2883c`` (tag ``v1.7.0``) differs from
the candidate only by version numbers and documentation.

The maintainer decided every disposition on 2026-12-14 (``DECISION.md``, knotrel#191): Q3 PASS closes
the Q3 exception carried since v1.5.0; the query cost during the catch-up is accepted as the cost of
the shorter catch-up and disclosed; A ships alone. The site schema allows one comparison per reference
version, so the entry has one comparison against v1.6.0 with ``candidate_sha`` ``3b9ad2d``.

Rows, read only from the committed analyzer outputs; no class is recomputed or changed:

- **Q3, absolute rule** (``analysis/q3pair-evaluation.json``, the candidate's shares on the medians
  over the 12 pairs; PLAN section 4.2, rule 1): C=16 against 50 % and C=64 against 25 %, deciding.
- **Q3P** (same file): the paired C=16 class (deciding, PLAN section 4.2, rule 2) and C=0, C=64
  (descriptive).
- **Q5** (``analysis/f3-feeders-evaluation.json``, ``q5.a``): the frozen rule on the medians over 6
  rounds, query throughput and client p99 of A against the v1.6.0 feeder at 16 and 64 clients,
  deciding; each row carries the evaluator's Q5 verdict for A, which holds only if both cells meet.
- **Block F, A against v1.6.0** (same file, comparisons ``a/v160``): every metric and cell with its
  descriptive class (BETTER, WORSE, WITHIN, INCONCLUSIVE; PLAN section 4.1). The query metrics at C=0
  have no query clients, so the analyzer classes them INCOMPLETE with no observation; they are not
  rows. The comparisons of A+B (``ab/v160``, ``ab/a``) concern B, which is not in the release; the note
  states the registered result and the decision.

**Fail closed.** The export stops on a class unknown to the site schema, on an evaluation that is not
the expected one (a window that is incomplete or nonconforming, a failed correctness gate, a Q3, Q3P or
Q5 outcome other than the one the decision record names, a block F figure other than the one it
names, a WORSE row outside the query cost during the catch-up, an INCOMPLETE row that holds an
observation), on a deciding non-PASS row without a disposition and on a disposition on a PASS row.
The whole dataset is validated with ``build_site.validate``.

Takes no arguments. Writes ``docs/data/releases.json`` with the 1.7.0 entry replaced in place or
added first; every other entry is kept unchanged. Run ``build_site.py`` afterwards.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

SCRIPTS = Path(__file__).resolve().parent
REPO = SCRIPTS.parent
sys.path.insert(0, str(SCRIPTS))
import export_v100q_site as v100q  # noqa: E402
import export_v120q_release_site as v120q  # noqa: E402
from export_v120q_release_site import check_dispositions, load, merge, pct  # noqa: E402,F401
from export_v160q_release_site import conforming, one, signed  # noqa: E402

VERSION = '1.7.0'
CAMPAIGN_PAGE = 'v1.7.0-qualification'
CAMPAIGN = REPO / 'results/v1.7.0-qualification'
ANALYSIS = CAMPAIGN / 'analysis'
RELEASES = REPO / 'docs/data/releases.json'
CANDIDATE_SHA = '3b9ad2dd0e42d74f25beec79df8d2f28b52a3009'
#: Commit of tag v1.6.0.
REFERENCE_SHA = '33ee0d6838cd7e9eb263e81c3b705ebf4e0518b4'
#: Benchmarks commit holding the report, the decision record with the maintainer's dispositions and
#: the analyses (knotrel-benchmarks#112).
PUBLISHED = '086745cef56702ab87b3f994c148e3398f379941'
TREE = 'https://github.com/knotrel/knotrel-benchmarks/tree'
BLOB = 'https://github.com/knotrel/knotrel-benchmarks/blob'
CAMPAIGN_URL = f'{TREE}/{PUBLISHED}/results/v1.7.0-qualification'
ANALYSIS_URL = f'{CAMPAIGN_URL}/analysis'
DECISION_URL = f'{BLOB}/{PUBLISHED}/results/v1.7.0-qualification/DECISION.md'
#: Every deciding result passes and the Q3 exception is closed; the query cost during the catch-up is a
#: descriptive WORSE accepted by the maintainer, not an exception to a deciding rule.
DECISION = 'accepted'
ENVIRONMENT = ('Apple M3 (8 cores), 16 GB, internal SSD, macOS, toolchain 1.100.0; server, feeder, load tool and '
               'PostgreSQL 18 (Docker) on the same machine. Collected on 2026-12-14 on 3b9ad2d: block F in window '
               'F3, Q5 in its own window, Q3P in its own window; 240.0 minutes of collection in all, within the cap '
               'of 4 h 15 min. The windows that count are conforming under A15 (0 swap-outs, no growth of swap '
               'used): {f3}; {q5}; {q3p}. F3 started after a reboot with no swap in use (amendment A2). The '
               'earlier block F windows F1 (nonconforming) and F2 (stopped by the A1 rule after 2 of 12 rounds) '
               'decide nothing and are in the campaign report. In block F and Q5 the server and the load tool are '
               "the candidate's for every arm, so the feeder is the only difference; in Q3P each side runs its own "
               "release's server and feeder")
BASELINE_POLICY = ('Measured against v1.6.0 (33ee0d6), the latest release at campaign freeze, built from source and '
                   'measured again alongside the candidate, on the code that changed since v1.6.0: only the '
                   'PostgreSQL feeder (scope from the diff). Block F compares the v1.6.0 feeder and the 1.7.0 feeder '
                   '(optimization A) on the candidate server, 12 rounds, 20 s fixed interval, descriptive classes '
                   'against the release thresholds (10 %, 25 % for p99). Q5 (query cost in steady state) and Q3 '
                   '(feeder catch-up under query load, with the paired regression check Q3P against v1.6.0) decide. '
                   'The query metrics of block F at 0 query clients have no observation and are not rows. No '
                   'server, core, storage, cluster or client cells: their code is unchanged (exclusions E1-E4); '
                   'the v1.6.0 results and dispositions for them still apply.')
NOTE = ('Qualification complete, no exception (maintainer, 2026-12-14, decision record). Q3, feeder catch-up under '
        'query load, is PASS in a conforming window: the feeder kept {c16} % of its unloaded rate at 16 query clients '
        '(rule 50 %) and {c64} % at 64 (rule 25 %); {cand_pairs} of 12 pairs meet both rules. This closes the Q3 '
        'exception carried since v1.5.0. In the same window v1.6.0 kept {r16} %. Q3P regression check against '
        'v1.6.0 at 16 clients: PASS, {p16} % events/s [{p16lo}, {p16hi}] (median of 12 paired changes). Q5, the '
        'query cost in steady state, is PASS. Block F, the 1.7.0 feeder against the v1.6.0 feeder on the same '
        'server: feeder throughput {ev16} % at 16 query clients and {ev64} % at 64, catch-up time {cu16} % and '
        '{cu64} %; the queries completed by 2, 5 and 20 s are WITHIN 10 %. Cost during the catch-up, accepted by '
        'the maintainer as the cost of the shorter catch-up and disclosed in the release notes: at 16 clients '
        'query requests per second {rq16} % and request p95 {p95} % (median of paired changes; {p95m} % between '
        'the medians, {p95ref} to {p95cand} ms). Optimization B (knotrel#381), measured as a third arm, gave '
        '{b16} % [{b16lo}, {b16hi}] events/s against A at 16 clients: criterion B1 unresolved, so the registered '
        'result is UNRESOLVED; the maintainer decided to ship A alone and B is not in 1.7.0. Its rows are in the '
        'campaign report. The release commit is knotrel cc2883c (tag v1.7.0): it equals 3b9ad2d apart from version '
        'numbers and documentation.')
COLLECTION_F = 'window F3 of 3b9ad2d'
COLLECTION_Q5 = 'window Q5 of 3b9ad2d'
COLLECTION_Q3P = 'window Q3P of 3b9ad2d'
ON_F = 'measured on 3b9ad2d (window F3, 12 rounds, v1.6.0 feeder against the 1.7.0 feeder on the candidate server)'
ON_Q5 = 'measured on 3b9ad2d (window Q5, 6 rounds, v1.6.0 feeder against the 1.7.0 feeder on the candidate server)'
ON_Q3P = 'measured on 3b9ad2d (window Q3P, 12 ABBA pairs against v1.6.0, each side with its own feeder)'
DECIDED = 'Maintainer decision 2026-12-14 (knotrel#191, decision record): '
CATCH_UP_COST = (DECIDED + 'accepted as the cost of the faster catch-up, which is about a third shorter, so the '
                 'queries completed by 2, 5 and 20 s are unchanged; disclosed in the 1.7.0 release notes with the '
                 'figures and the measured configuration')
#: Block F metrics: unit, and whether the maintainer's catch-up disposition covers a WORSE class.
F_METRICS = {
    'feeder_events_per_s': ('events/s', False), 'catch_up_s': ('s', False),
    'catch_up_query_requests_per_s': ('requests/s', True), 'catch_up_request_p50_ms': ('ms', True),
    'catch_up_request_p95_ms': ('ms', True), 'catch_up_request_p99_ms': ('ms', True),
    'operations_at_2s': ('operations', False), 'operations_at_5s': ('operations', False),
    'operations_at_20s': ('operations', False), 'requests_at_2s': ('requests', False),
    'requests_at_5s': ('requests', False), 'requests_at_20s': ('requests', False),
    'operations_during_catch_up': ('operations', True), 'operations_after_ready': ('operations', False),
    'interval_request_p50_ms': ('ms', False), 'interval_request_p95_ms': ('ms', False),
    'interval_request_p99_ms': ('ms', False), 'cpu_s_server': ('CPU s', False), 'cpu_s_feeder': ('CPU s', False),
    'cpu_s_postgres': ('CPU s', False), 'cpu_s_load_tool': ('CPU s', False),
    'cpu_s_server_catch_up': ('CPU s', False), 'cpu_s_feeder_catch_up': ('CPU s', False),
    'peak_rss_mib_server': ('MiB', False), 'peak_rss_mib_feeder': ('MiB', False),
}
F_CELLS = ('L2 G100k C=0', 'L2 G100k C=16', 'L2 G100k C=64')
F_CLASSES = ('BETTER', 'WORSE', 'WITHIN', 'INCONCLUSIVE')
#: Block F figures the decision record names: (metric, cell) -> (class, paired change rounded to 0.1 %).
F_NAMED = {
    ('feeder_events_per_s', 'L2 G100k C=16'): ('BETTER', '+63.3'),
    ('feeder_events_per_s', 'L2 G100k C=64'): ('BETTER', '+48.5'),
    ('catch_up_s', 'L2 G100k C=16'): ('BETTER', '-38.7'),
    ('catch_up_s', 'L2 G100k C=64'): ('BETTER', '-32.7'),
    ('catch_up_query_requests_per_s', 'L2 G100k C=16'): ('WORSE', '-27.1'),
    ('catch_up_request_p95_ms', 'L2 G100k C=16'): ('WORSE', '+49.7'),
    ('catch_up_request_p95_ms', 'L2 G100k C=64'): ('WORSE', '+31.3'),
    ('catch_up_request_p99_ms', 'L2 G100k C=16'): ('WORSE', '+47.2'),
}
F_CI = ('distribution-free interval for the median of 12 per-round log ratios ln(1.7.0 feeder / v1.6.0 feeder): '
        'one-based order statistics [d(3), d(10)], coverage 96.14 %; not a 95 % interval; shown as the change of '
        'the metric')
Q5_CI = ('distribution-free interval for the median of 6 per-round log ratios ln(1.7.0 feeder / v1.6.0 feeder): '
         'one-based order statistics [d(1), d(6)], coverage 96.88 %; not a 95 % interval; shown as the change of the '
         'metric; the verdict is the frozen rule on the medians')
PAIR_CI = ('distribution-free interval for the median of 12 paired log ratios ln(reference/candidate): one-based '
           'order statistics [r(3), r(10)], coverage 96.14 %; not a 95 % interval; shown as the change in the '
           "candidate's events/s against v1.6.0")
Q3_RULE_CI = ('none: the absolute rule is evaluated on the medians over the 12 pairs of the window (PLAN section '
              '4.2, rule 1); no interval is defined for it')
Q3_RULE_REASON = 'the rule is evaluated on the medians over 12 pairs; no interval is defined for the shares'
MEDIANS = ('the change column is the ratio of the two medians; the class and the interval are those of the median '
           'of the {n} {per} changes, {median:+.1f} %, stated in the scenario')
#: Classes the decision record names for the Q3P window (C=16 deciding, others descriptive).
PAIR_EXPECTED = {16: 'PASS', 0: 'PASS', 64: 'PASS'}
#: B against A at C=16, as the decision record names it.
B_NAMED = {'b16': '+13.0', 'b16lo': '-8.9', 'b16hi': '+27.2'}
Q5_METRICS = (('requests_per_s', 'query throughput (median of 6 rounds)', 'requests/s', 'higher'),
              ('p99_ms', 'client p99 (median of 6 rounds)', 'ms', 'lower'))

#: The v1.2.0 exporter's error, shared so that a refusal from a reused helper has one type.
ExportError = v120q.ExportError


def interval(stats: Dict[str, Any], coverage: float, what: str) -> List[float]:
    """The paired interval as a percentage change, checked against the evaluator's own conversion."""
    if not math.isclose(stats['interval_coverage'], coverage, abs_tol=1e-4):
        raise ExportError(f'{what}: not the interval of the plan')
    lo, hi = stats['interval_log']
    ci = [pct(lo), pct(hi)]
    if not all(math.isclose(a, b, abs_tol=1e-9) for a, b in zip(ci, stats['interval_change_pct'])):
        raise ExportError(f'{what}: interval and its percentage disagree')
    return ci


def windows(evaluation: Dict[str, Any], f3_swap: Dict[str, Any], q5_swap: Dict[str, Any],
            q3p_swap: Dict[str, Any]) -> Dict[str, str]:
    for block in ('block_f', 'block_q5'):
        b = evaluation[block]
        if b['run_status'] != 'COMPLETE' or b['nonconforming']:
            raise ExportError(f'{block}: not a complete, conforming window')
    if len(evaluation['block_f']['rounds']) != 12 or len(evaluation['block_q5']['rounds']) != 6:
        raise ExportError('not the 12 block F rounds and 6 Q5 rounds of the plan')
    if f3_swap['swap_used_growth_mb'] != 0 or evaluation['block_f']['swap']['before']['swap_used_mb'] != 0:
        raise ExportError('F3 did not start with no swap in use (amendment A2)')
    if any(not g['pass'] or g['failures'] for g in evaluation['gates'].values()):
        raise ExportError('a correctness gate failed')
    return {'f3': conforming(f3_swap, 'F3'), 'q5': conforming(q5_swap, 'Q5'), 'q3p': conforming(q3p_swap, 'Q3P')}


def q3_figures(pair: Dict[str, Any]) -> Dict[str, Any]:
    """The Q3 and Q3P figures the decision record names, read from the evaluation; refuses any other outcome."""
    if pair.get('run_status') != 'COMPLETE' or len(pair['pairs']) != 12:
        raise ExportError('the Q3P window is not 12 complete pairs')
    cand, ref = pair['versions']['candidate'], pair['versions']['reference']
    c16, c64 = cand['q3_on_medians']['kept_c16'], cand['q3_on_medians']['kept_c64']
    if (cand['q3_on_medians']['pass'], c16 >= 0.5, c64 >= 0.25) != (True, True, True):
        raise ExportError('Q3: not the PASS that the decision record names')
    stats = pair['primary_c16']
    lo, hi = stats['interval_log']
    ci = [pct(-hi), pct(-lo)]
    figures = {'c16': one(100 * c16), 'c64': one(100 * c64), 'r16': one(100 * ref['q3_on_medians']['kept_c16']),
               'p16': signed(stats['median_change_pct']), 'p16lo': signed(ci[0]), 'p16hi': signed(ci[1]),
               'cand_pairs': cand['q3_pass_pairs'], 'ref_pairs': ref['q3_pass_pairs']}
    named = {'c16': '82.4', 'c64': '67.6', 'r16': '56.9', 'p16': '+52.9', 'p16lo': '+21.2', 'p16hi': '+73.2',
             'cand_pairs': 12}
    for key, value in named.items():
        if figures[key] != value:
            raise ExportError(f'Q3: {key} is {figures[key]}, not the {value} the decision record names')
    return figures


def q3_rule_rows(pair: Dict[str, Any], figures: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Q3's absolute rule on the candidate: the shares on the medians against their thresholds."""
    shares = pair['versions']['candidate']['q3_on_medians']
    rows = []
    for level, key, threshold in ((16, 'kept_c16', 0.5), (64, 'kept_c64', 0.25)):
        if shares[key] < threshold:
            raise ExportError(f'Q3 C={level}: below its threshold')
        extra: Dict[str, Any] = {'experiment': 'Q3', 'criterion': 'Q3', 'role': f'deciding; {ON_Q3P}',
                                 'reference_kind': 'threshold', 'criterion_verdict': 'PASS',
                                 'measured_on': CANDIDATE_SHA, 'collection': COLLECTION_Q3P}
        rows.append(v100q.row(f'Q3 (default configuration) L2 G100k C={level} over C=0 (reference = threshold), '
                              f'{figures["cand_pairs"]} of 12 pairs meet the rule', 'catch-up rate ratio (on the '
                              'medians of 12 pairs)', 'ratio', 'higher', shares[key], threshold, 12, 'PASS',
                              Q3_RULE_CI, ANALYSIS_URL, None, Q3_RULE_REASON, **extra))
    return rows


def q3p_rows(pair: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Q3P against v1.6.0: C=16 deciding (regression check), C=0 and C=64 descriptive."""
    medians = {side: pair['versions'][side]['median_events_per_sec'] for side in ('candidate', 'reference')}
    rows = []
    for level, stats in ((16, pair['primary_c16']), (0, pair['descriptive']['c0']), (64, pair['descriptive']['c64'])):
        if stats['level'] != level or stats['complete_pairs'] != 12 or stats['class'] != PAIR_EXPECTED[level]:
            raise ExportError(f'Q3P C={level}: not the class the decision record names')
        if not math.isclose(stats['interval_coverage'], 0.9614, abs_tol=1e-9):
            raise ExportError(f'Q3P C={level}: not the 12-pair interval')
        lo, hi = stats['interval_log']
        ci = [pct(-hi), pct(-lo)]
        if not all(math.isclose(a, b, abs_tol=1e-9) for a, b in zip(ci, stats['interval_change_pct'])):
            raise ExportError(f'Q3P C={level}: interval and its percentage disagree')
        primary = level == 16
        label = 'primary, regression check' if primary else 'descriptive'
        scenario = (f'Q3P L2 G100k C={level} ({label}), paired median change {signed(stats["median_change_pct"])} % '
                    f'[{signed(ci[0])}, {signed(ci[1])}]')
        role = ('deciding' if primary else 'descriptive, decides nothing') + f'; {ON_Q3P}; ' + MEDIANS.format(
            n=12, per='paired', median=stats['median_change_pct'])
        rows.append(v100q.row(scenario, 'events_per_sec (median)', 'events/s', 'higher',
                              medians['candidate'][str(level)], medians['reference'][str(level)], 12,
                              stats['class'], PAIR_CI, ANALYSIS_URL, ci,
                              category=v100q.DECISIVE if primary else v100q.DESCRIPTIVE, experiment='Q3P',
                              role=role, measured_on=CANDIDATE_SHA, collection=COLLECTION_Q3P))
    return rows


def q5_rows(evaluation: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Q5 of A against the v1.6.0 feeder: the frozen rule on the medians, both cells."""
    q5 = evaluation['q5']['a']
    if q5['verdict'] != 'PASS' or q5['missing'] or q5['nonconforming'] or evaluation['fallback']['a_q5'] != 'PASS':
        raise ExportError('Q5: not the PASS for A that the decision record names')
    rows = []
    for cell in ('L1 G100k C=16', 'L1 G100k C=64'):
        c = q5['cells'][cell]
        if not c['meets']:
            raise ExportError(f'Q5 {cell}: the cell does not meet the rule')
        by_direction = {cmp['direction']: cmp for cmp in c['comparisons']}
        for key, metric, unit, direction in Q5_METRICS:
            stats = by_direction[direction]
            if stats['complete_rounds'] != 6 or stats['cell'] != cell or stats['reference'] != 'v160':
                raise ExportError(f'Q5 {cell} {key}: not 6 complete rounds against v1.6.0')
            if not (math.isclose(stats['abs_arm']['median'], c[key]) and
                    math.isclose(stats['abs_reference']['median'], c[f'{key}_v160'])):
                raise ExportError(f'Q5 {cell} {key}: the rule and the comparison disagree on the medians')
            ci = interval(stats, 0.9688, f'Q5 {cell} {key}')
            scenario = (f'Q5 {cell} (rule: throughput >= 90 % and p99 <= 125 % of v1.6.0), paired median change '
                        f'{signed(stats["change_pct"])} % [{signed(ci[0])}, {signed(ci[1])}]')
            role = (f'deciding; {ON_Q5}; the verdict is the Q5 rule on the medians over 6 rounds for both cells; the '
                    f'paired class over the rounds is {stats["class"]} (descriptive); ' +
                    MEDIANS.format(n=6, per='per-round', median=stats['change_pct']))
            rows.append(v100q.row(scenario, metric, unit, direction, c[key], c[f'{key}_v160'], 6, q5['verdict'],
                                  Q5_CI, ANALYSIS_URL, ci, experiment='Q5', role=role, measured_on=CANDIDATE_SHA,
                                  collection=COLLECTION_Q5))
    return rows


def f_rows(evaluation: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Block F, the 1.7.0 feeder (A) against the v1.6.0 feeder: every metric and cell, descriptive."""
    rows = []
    seen = set()
    for key, c in evaluation['comparisons'].items():
        if not key.endswith('|a/v160'):
            continue
        metric, cell = c['metric'], c['cell']
        if metric not in F_METRICS or cell not in F_CELLS or c['arm'] != 'a' or c['reference'] != 'v160':
            raise ExportError(f'{key}: unexpected comparison')
        seen.add((metric, cell))
        if c['class'] == 'INCOMPLETE':
            if cell != 'L2 G100k C=0' or c['complete_rounds'] != 0:
                raise ExportError(f'{key}: INCOMPLETE with an observation')
            continue
        if c['class'] not in F_CLASSES or c['complete_rounds'] != 12:
            raise ExportError(f'{key}: {c["class"]} is not a 12-round class of plan section 4.1')
        unit, covered = F_METRICS[metric]
        if c['class'] == 'WORSE' and not covered:
            raise ExportError(f'{key}: WORSE outside the query cost during the catch-up')
        change = signed(c['change_pct'])
        named = F_NAMED.get((metric, cell))
        if named and named != (c['class'], change):
            raise ExportError(f'{key}: {c["class"]} {change} %, not the {named} the decision record names')
        ci = interval(c, 0.9614, key)
        extra: Dict[str, Any] = {
            'experiment': 'F',
            'role': f'descriptive, decides nothing; {ON_F}; ' + MEDIANS.format(n=12, per='per-round',
                                                                               median=c['change_pct']),
            'measured_on': CANDIDATE_SHA, 'collection': COLLECTION_F}
        if c['class'] == 'WORSE':
            extra['disposition'] = CATCH_UP_COST
        scenario = f'F {cell}, 1.7.0 feeder against v1.6.0 feeder, paired median change {change} % ' \
                   f'[{signed(ci[0])}, {signed(ci[1])}]'
        rows.append(v100q.row(scenario, metric, unit, c['direction'], c['abs_arm']['median'],
                              c['abs_reference']['median'], 12, c['class'], F_CI, ANALYSIS_URL, ci,
                              category=v100q.DESCRIPTIVE, **extra))
    if not set(F_NAMED) <= seen:
        raise ExportError('block F: the comparisons the decision record names are missing')
    return rows


def b_figures(evaluation: Dict[str, Any]) -> Dict[str, str]:
    """B's registered result, for the note: UNRESOLVED with B1 unresolved, as the decision record names it."""
    adoption = evaluation['adoption']
    states = {k: v['state'] for k, v in adoption['criteria'].items()}
    if adoption['recommendation'] != 'UNRESOLVED' or states != {'B1': 'unresolved', 'B2': 'met', 'B3': 'met',
                                                                 'B4': 'met', 'B5': 'met'}:
        raise ExportError('B: not the UNRESOLVED result with B1 unresolved that the decision record names')
    if not evaluation['fallback']['a_ships']:
        raise ExportError('A does not ship under the fallback')
    stats = evaluation['comparisons']['feeder_events_per_s|L2 G100k C=16|ab/a']
    ci = interval(stats, 0.9614, 'B against A at C=16')
    figures = {'b16': signed(stats['change_pct']), 'b16lo': signed(ci[0]), 'b16hi': signed(ci[1])}
    for key, value in B_NAMED.items():
        if figures[key] != value:
            raise ExportError(f'B: {key} is {figures[key]}, not the {value} the decision record names')
    return figures


def f_figures(evaluation: Dict[str, Any]) -> Dict[str, str]:
    c = evaluation['comparisons']

    def change(metric: str, level: int) -> str:
        return signed(c[f'{metric}|L2 G100k C={level}|a/v160']['change_pct'])

    p95 = c['catch_up_request_p95_ms|L2 G100k C=16|a/v160']
    figures = {'ev16': change('feeder_events_per_s', 16), 'ev64': change('feeder_events_per_s', 64),
               'cu16': change('catch_up_s', 16), 'cu64': change('catch_up_s', 64),
               'rq16': change('catch_up_query_requests_per_s', 16), 'p95': change('catch_up_request_p95_ms', 16),
               'p95m': signed(100 * (p95['abs_arm']['median'] / p95['abs_reference']['median'] - 1)),
               'p95ref': f'{p95["abs_reference"]["median"]:.3f}', 'p95cand': f'{p95["abs_arm"]["median"]:.3f}'}
    if (figures['p95m'], figures['p95ref'], figures['p95cand']) != ('+40.0', '1.116', '1.563'):
        raise ExportError('F: the p95 medians are not the 1.116 to 1.563 ms the decision record names')
    for level in (16, 64):
        for metric in ('operations_at_2s', 'operations_at_5s', 'operations_at_20s'):
            if c[f'{metric}|L2 G100k C={level}|a/v160']['class'] != 'WITHIN':
                raise ExportError(f'F {metric} C={level}: not WITHIN, as the note states')
    return figures


def build(evaluation: Dict[str, Any], pair: Dict[str, Any], f3_swap: Dict[str, Any], q5_swap: Dict[str, Any],
          q3p_swap: Dict[str, Any]) -> Dict[str, Any]:
    records = windows(evaluation, f3_swap, q5_swap, q3p_swap)
    figures = q3_figures(pair)
    rows = q3_rule_rows(pair, figures) + q3p_rows(pair) + q5_rows(evaluation) + f_rows(evaluation)
    check_dispositions(rows)
    comparison = {'candidate_sha': CANDIDATE_SHA, 'reference_version': '1.6.0', 'reference_sha': REFERENCE_SHA,
                  'campaign_url': CAMPAIGN_URL, 'environment': ENVIRONMENT.format(**records), 'results': rows}
    return {'version': VERSION, 'status': 'published', 'release_label': VERSION,
            'qualification_decision': DECISION, 'decision_url': DECISION_URL,
            'qualification_note': NOTE.format(**figures, **f_figures(evaluation), **b_figures(evaluation)),
            'baseline_policy': BASELINE_POLICY, 'comparisons': [comparison], 'schema_version': 2,
            'campaign_page': CAMPAIGN_PAGE}


def inputs() -> Tuple[Any, ...]:
    return (load(ANALYSIS / 'f3-feeders-evaluation.json'), load(ANALYSIS / 'q3pair-evaluation.json'),
            load(ANALYSIS / 'f3-swap-activity.json'), load(ANALYSIS / 'q5-swap-activity.json'),
            load(ANALYSIS / 'q3p-swap-activity.json'))


def main() -> int:
    try:
        entry = build(*inputs())
        data = merge(load(RELEASES), entry)
    except (ExportError, AssertionError, KeyError, TypeError, ValueError) as error:
        print(f'export refused: {error!r}', file=sys.stderr)
        return 2
    RELEASES.write_text(json.dumps(data, indent=1) + '\n')
    counts: Dict[str, int] = {}
    for r in entry['comparisons'][0]['results']:
        counts[r['verdict']] = counts.get(r['verdict'], 0) + 1
    print(f'{VERSION}: {sum(counts.values())} rows {counts}; written to docs/data/releases.json')
    return 0


if __name__ == '__main__':
    sys.exit(main())
