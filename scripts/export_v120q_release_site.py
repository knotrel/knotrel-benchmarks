#!/usr/bin/env python3
"""Exports the v1.2.0 release entry of the benchmark site from the v1.2.0 qualification.

The qualification of candidate ``96c0689`` against the published v1.1.0 is attempt 4
(``results/v1.2.0-qualification/attempt4``) plus its K2/B4 supplement
(``attempt4-supplement``). This adapter turns the committed analyzer outputs into the 1.2.0 entry
of ``docs/data/releases.json`` (site schema 2). It reads only those outputs, never raw data, and
recomputes no class:

- **V1** (``attempt4/analysis/v1-analysis.json``, frozen experiment A protocol, n = 24): one row
  per cell for the primary metric and one per gated supporting metric, as
  ``export_v100q_site.a_rows``.
- **V2, K1-K4, M1 (latency), M2** (``attempt4-supplement/analysis/cf5-analysis.json``: session 1
  plus the supplement, ``analyze_cf5.py``): one row per metric with its class. A TIMER_LIMITED row
  carries ``class_without_limit`` (when the analyzer computed one) and the measurement limit.
- **M1 absolute rules** (``summary.json``): retained scratch and allocations, rule rows.
- **Q and Q-K4** (``attempt4/analysis/q-evaluation.json``, ``q-k4-evaluation.json``): the
  criteria Q1-Q5 per mode, with the role the matrix gives each (deciding, reported, cost).
- **B4** (``attempt4-supplement/analysis/b4-analysis.json``): the timing cells, with the
  deciding, descriptive and unqualified roles of the matrix, read from ``summary.json``. The
  reference of a B4 cell is an arm inside the candidate build, not v1.1.0. Unqualified cells
  carry no verdict and stay in the campaign report.

The maintainer's decision of 2026-11-29 (knotrel#182, accepted with exceptions) gives every
deciding non-PASS row a disposition, next to the class, never in place of it.

**Fail closed.** The export stops on a class unknown to the site schema, on an analysis that is
not the expected one (V1 not the n = 24 final decision, a paired cell that is not COMPLETE against
v1.1.0, a missing block), on a deciding non-PASS row without a disposition, and on a disposition
that matches no row. The whole dataset is validated with ``build_site.validate``.

Takes no arguments. Writes ``docs/data/releases.json`` with the 1.2.0 entry replaced in place or
added first; every other entry is kept unchanged. Run ``build_site.py`` afterwards.
"""

from __future__ import annotations

import copy
import json
import math
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

SCRIPTS = Path(__file__).resolve().parent
REPO = SCRIPTS.parent
sys.path.insert(0, str(SCRIPTS))
import build_site  # noqa: E402
import export_v100q_site as v100q  # noqa: E402

VERSION = '1.2.0'
CAMPAIGN_PAGE = 'v1.2.0-qualification'
A4 = REPO / 'results/v1.2.0-qualification/attempt4/analysis'
SUPP = REPO / 'results/v1.2.0-qualification/attempt4-supplement/analysis'
RELEASES = REPO / 'docs/data/releases.json'
CANDIDATE_SHA = '96c068936720be02ad0e106215d5fc998ec8c0c7'
REFERENCE_SHA = '57c35e8d4b17bfce2d9941419ef251a2a2a1d69c'  # tag v1.1.0
#: Squash commits on main that published the analyses: attempt 4 (#82) and the supplement (#85).
A4_COMMIT = 'b5c109d56c059298c62c1699a2e14fc23324c600'
SUPP_COMMIT = '142866ed5bb2ec388d6c1c0e2c01282b9f8f7f1f'
TREE = 'https://github.com/knotrel/knotrel-benchmarks/tree'
A4_URL = f'{TREE}/{A4_COMMIT}/results/v1.2.0-qualification/attempt4/analysis'
SUPP_URL = f'{TREE}/{SUPP_COMMIT}/results/v1.2.0-qualification/attempt4-supplement/analysis'
CAMPAIGN_URL = f'{TREE}/{SUPP_COMMIT}/results/v1.2.0-qualification'
DECISION_URL = 'https://github.com/knotrel/knotrel/issues/182#issuecomment-7254911856'
DECISION = 'accepted with exceptions'
ENVIRONMENT = ('Apple M3 (8 cores), 16 GB, macOS, toolchain 1.100.0; server, load generator and PostgreSQL on '
               'the same machine; no swap activity (swap-in and swap-out counters unchanged), AC power, no '
               'thermal warning')
BASELINE_POLICY = ('Measured against v1.1.0 (57c35e8), the latest release at campaign freeze, built from source and '
                   'measured again alongside the candidate. Paired regression checks V1, V2, K1-K4, M1 and M2; '
                   'absolute criteria Q (default mode and KNOTREL_MAX_CONCURRENT_QUERIES=4) and B4 (lifecycle '
                   'cost within the candidate build).')
NOTE = ('Measured on candidate 96c0689 in attempt 4 (2026-11-29) and its K2/B4 supplement, with the frozen '
        'binaries of attempt 4. The release commit equals the candidate in crates/, Cargo.toml, Cargo.lock and '
        'rust-toolchain.toml apart from the version bump. Every class is shown as measured; the maintainer\'s '
        'dispositions of 2026-11-29 are recorded next to the classes.')
CI_48 = ('distribution-free interval for the median of 48 paired log ratios ln(C/B): one-based order statistics '
         '[r(16), r(33)], coverage 98.67 %; not a 95 % interval; converted to percent')
HIGHER = ' (higher-is-better metric: analyzed as ln(reference/candidate), shown as candidate/reference)'
WITHIN = ('; the reference is an arm within the candidate build (lifecycle against its reference arm), '
          'not v1.1.0')
PAIRED_BLOCKS = ('V2', 'K1', 'K2', 'K3', 'K4', 'M1', 'M2')
DECIDED = 'Maintainer disposition 2026-11-29 (knotrel#182): '

#: The maintainer's dispositions, keyed by (scenario prefix, metric or None for every metric).
TIMER = DECIDED + 'accepted with disclosure; class kept; the per-operation time is within the timer resolution limit'
K3 = DECIDED + 'accepted with disclosure; class kept; the median and interval show the slowdown compatible with the data'
V1_LIFECYCLE = (DECIDED + 'accepted with disclosure; class kept; the data neither show nor exclude a change above '
                'the 10 % tolerance')
Q3_K4 = (DECIDED + 'FAIL kept (one observation, no interval); KNOTREL_MAX_CONCURRENT_QUERIES=4 stays experimental; '
         'the default configuration is recommended for the qualified load; the limit stays open in knotrel#87')
B4_DESCRIPTIVE = DECIDED + 'descriptive disclosure confirmed, as in v1.0.0; no release verdict'


class ExportError(ValueError):
    """The inputs cannot be exported without changing a class or inventing a value."""


def load(path: Path) -> Dict[str, Any]:
    return json.loads(path.read_text())


def pct(log_value: float) -> float:
    return (math.exp(log_value) - 1.0) * 100.0


def v1_rows(a: Dict[str, Any], fu: Dict[str, Any]) -> List[Dict[str, Any]]:
    try:
        rows = v100q.a_rows(a, A4_URL)
    except v100q.ExportError as error:
        raise ExportError(str(error)) from error
    if fu.get('pairs_per_cell') != 48:
        raise ExportError('FU-V1 analysis is not the 48-pair follow-up')
    follow = {c['cell_id']: c for c in fu['cells']}
    for r in rows:
        r['experiment'] = 'V1'
        cell = r['scenario'].removesuffix(' (supporting)')
        if r['verdict'] == 'PASS':
            continue
        if cell == 'http_lifecycle_compact_bfs_small':
            r['disposition'] = V1_LIFECYCLE
        elif cell in follow:
            c = follow[cell]
            if c.get('status') != 'PASS':
                raise ExportError(f'{cell}: FU-V1 class {c.get("status")!r}, not PASS')
            lo, hi = c['primary']['interval_pct']
            r['disposition'] = (DECIDED + f'accepted on the 48-pair PASS of the pre-authorized follow-up FU-V1 '
                                f'(primary [{lo:+.1f}, {hi:+.1f}] %, {CI_48}); the 24-pair class stays recorded')
    return rows


def paired_rows(cells: Dict[str, Any]) -> List[Dict[str, Any]]:
    rows = []
    for block in PAIRED_BLOCKS:
        found = {k: c for k, c in sorted(cells.items()) if c.get('block') == block}
        if not found:
            raise ExportError(f'no {block} cell in the analysis')
        for key, cell in found.items():
            if cell.get('state') != 'COMPLETE' or cell.get('reference') != 'v1.1.0':
                raise ExportError(f'{key}: not a COMPLETE comparison against v1.1.0')
            for metric, m in sorted(cell['metrics'].items()):
                if m.get('n') != 24:
                    raise ExportError(f'{key} {metric}: n = {m.get("n")}, not 24')
                higher = metric == 'requests_per_s'
                extra: Dict[str, Any] = {'experiment': block, 'role': 'deciding'}
                reason = None
                if 'interval_log' in m:
                    lo, hi = m['interval_log']
                    ci = [pct(-hi), pct(-lo)] if higher else [pct(lo), pct(hi)]
                else:
                    if m['class'] != 'TIMER_LIMITED':
                        raise ExportError(f'{key} {metric}: no interval for class {m["class"]!r}')
                    ci = None
                    reason = f'TIMER_LIMITED: {m.get("timer_limited_reason")}; no interval is published'
                if m['class'] == 'TIMER_LIMITED':
                    if 'class_without_limit' in m:
                        extra['class_without_limit'] = m['class_without_limit']
                    if 'limit_log' in m:
                        extra['measurement_limit_log'] = m['limit_log']
                    extra['measurement_limit_ns'] = m['measurement_limit_ns']
                    extra['disposition'] = (f'{TIMER} ({m.get("timer_limited_reason")}; measurement limit '
                                            f'{m["measurement_limit_ns"]:g} ns)')
                elif m['class'] == 'INCONCLUSIVE' and block == 'K3':
                    extra['disposition'] = K3
                rows.append(v100q.row(key, metric, v100q.unit_of(metric), 'higher' if higher else 'lower',
                                      m['cf_median'], m['ref_median'], m['n'], m['class'],
                                      v100q.CI_24 + (HIGHER if higher else ''), SUPP_URL, ci, reason, **extra))
    return rows


def m1_rule_rows(summary: Dict[str, Any]) -> List[Dict[str, Any]]:
    rows = []
    for item in summary['items']:
        if item['block'] == 'M1' and 'max' in item:
            cell, metric = item['item'].split('/')
            rows.append(v100q.rule_row(cell, metric, item['outcome'],
                                       f'absolute rule on the candidate: worst over 26 observations {item["worst"]}, '
                                       f'limit {item["max"]}', SUPP_URL, experiment='M1', role='deciding',
                                       reference_kind='threshold', worst=item['worst'], limit=item['max']))
    if len(rows) != 4:
        raise ExportError(f'expected 4 M1 rule rows, found {len(rows)}')
    return rows


def q_rows(q: Dict[str, Any], mode: str, roles: Dict[str, str], q3: Dict[str, Any], evidence: str = A4_URL,
           reference: str = 'v1.1.0', q3_disposition: Any = None) -> List[Dict[str, Any]]:
    """Q criteria of one mode. Q3 has two conditions; each row shows its own condition's outcome
    (``summary.json`` ``c16_pass``/``c64_pass``) and the criterion's class as ``criterion_verdict``.

    ``evidence``, ``reference`` (Q5's reference version) and ``q3_disposition`` (``(mode, ok, role)``
    to the extra fields of a Q3 row) let a later release reuse the builder; the defaults are v1.2.0's."""
    crit = q['criteria']
    label = 'default mode' if mode == 'Q' else 'KNOTREL_MAX_CONCURRENT_QUERIES=4'
    method = 'none: ' + v100q.Q_REASON
    rows: List[Dict[str, Any]] = []

    def category(name: str) -> str:
        role = roles[f'{mode}/{name}']
        return v100q.DECISIVE if role == 'deciding' else v100q.DESCRIPTIVE

    def add(name: str, scenario: str, metric: str, unit: str, direction: str, cand: float, ref: float,
            verdict: str, **extra: Any) -> None:
        if cand is None or ref in (None, 0):
            raise ExportError(f'{mode} {name}: missing value')
        rows.append(v100q.row(f'{mode} ({label}) {scenario}', metric, unit, direction, cand, ref, 3, verdict,
                              method, evidence, None, v100q.Q_REASON, category(name), experiment=mode,
                              criterion=name, role=roles[f'{mode}/{name}'], **extra))

    s1 = crit['Q1']['status']
    add('Q1', 'Q1 L1 G100k C=16 (reference = threshold)', 'marker lag p99 (median of observations)', 'ms', 'lower',
        crit['Q1']['marker_p99_ms'], 1000.0, s1, reference_kind='threshold')
    add('Q1', 'Q1 L1 G100k C=16 (reference = threshold)', 'marker lag max (median of observations)', 'ms', 'lower',
        crit['Q1']['marker_max_ms'], 3000.0, s1, reference_kind='threshold')
    rows.append(v100q.rule_row(f'{mode} ({label}) Q2 L1 (rule on every observation)',
                               'marker lag and retained WAL within limits', crit['Q2']['status'],
                               'a rule on every L1 observation (lag and retained WAL): no single estimate',
                               evidence, category('Q2'), experiment=mode, criterion='Q2',
                               role=roles[f'{mode}/Q2'], reference_kind='threshold'))
    s3 = crit['Q3']['status']
    if q3['status'] != s3 or q3['c16_share'] != crit['Q3']['ratio_c16'] or q3['c64_share'] != crit['Q3']['ratio_c64']:
        raise ExportError(f'{mode} Q3: summary and evaluation disagree')
    for cond, threshold in (('c16', 0.5), ('c64', 0.25)):
        ok = q3[f'{cond}_pass']
        if q3_disposition is None:
            d3 = {'disposition': Q3_K4} if mode == 'Q-K4' and not ok and roles[f'{mode}/Q3'] == 'deciding' else {}
        else:
            d3 = q3_disposition(mode, ok, roles[f'{mode}/Q3'])
        add('Q3', f'Q3 L2 G100k C={cond[1:]} over C=0 (reference = threshold)', 'catch-up rate ratio', 'ratio',
            'higher', crit['Q3'][f'ratio_{cond}'], threshold, 'PASS' if ok else 'FAIL', reference_kind='threshold',
            criterion_verdict=s3, **d3)
    add('Q4', 'Q4 L2 G100k C=64 (reference = threshold)', 'time to ready (median of observations)', 's', 'lower',
        crit['Q4']['secs_to_ready_c64'], 60.0, crit['Q4']['status'], reference_kind='threshold')
    for key, cell in crit['Q5']['cells'].items():
        rps, p99 = cell['query_rps'], cell['query_p99_ms']
        add('Q5', f'Q5 {key} (reference = {reference}, same session)', 'query throughput (median)', 'requests/s',
            'higher', rps[1], rps[0], 'PASS' if cell['rps_pass'] else 'FAIL',
            threshold='candidate >= 90 % of reference')
        add('Q5', f'Q5 {key} (reference = {reference}, same session)', 'client p99 (median)', 'ms', 'lower', p99[1],
            p99[0], 'PASS' if cell['p99_pass'] else 'FAIL', threshold='candidate <= 125 % of reference')
    return rows


def b4_rows(b4: Dict[str, Any], roles: Dict[str, str]) -> List[Dict[str, Any]]:
    rows = []
    timing = {t['id']: t for t in b4['timing']}
    if set(timing) != set(roles):
        raise ExportError('B4 analysis and matrix roles name different cells')
    for cell_id, role in sorted(roles.items()):
        t = timing[cell_id]
        if role == 'unqualified':
            continue
        deciding = role == 'deciding'
        extra: Dict[str, Any] = {'experiment': 'B4', 'role': 'deciding' if deciding
                                 else 'descriptive frozen counterpart (disclosure, no release verdict)'}
        if not deciding and t['status'] != 'PASS':
            extra['disposition'] = B4_DESCRIPTIVE
        rows.append(v100q.row(cell_id if deciding else f'{cell_id} (descriptive)', 'window_ns', 'ns', 'lower',
                              t['C_median'], t['B_median'], t['pairs'], t['status'], v100q.CI_12 + WITHIN, SUPP_URL,
                              t['interval_pct'], category=v100q.DECISIVE if deciding else v100q.DISCLOSURE,
                              **extra))
    return rows


def check_dispositions(rows: List[Dict[str, Any]]) -> None:
    for r in rows:
        if r['category'] == v100q.DECISIVE and r['verdict'] != 'PASS' and 'disposition' not in r:
            raise ExportError(f'{r["scenario"]} {r["metric"]}: {r["verdict"]} without a recorded disposition')
        if r.get('disposition') and r['verdict'] == 'PASS':
            raise ExportError(f'{r["scenario"]} {r["metric"]}: a disposition on a PASS row')


def build(a: Dict[str, Any], fu: Dict[str, Any], cf5: Dict[str, Any], summary: Dict[str, Any],
          q: Dict[str, Any], qk4: Dict[str, Any], b4: Dict[str, Any]) -> Dict[str, Any]:
    if summary.get('missing_evidence'):
        raise ExportError(f'missing evidence: {summary["missing_evidence"]}')
    q_roles = {i['item']: i['role'] for i in summary['items'] if i['block'] == 'Q' and '/' in i['item']}
    b4_roles = {i['item']: i['role'] for i in summary['items'] if i['block'] == 'B4' and i['item'] != 'B4'}
    if summary['q3_mode'] != 'KNOTREL_MAX_CONCURRENT_QUERIES=4':
        raise ExportError(f'unexpected Q3 mode {summary["q3_mode"]!r}')
    rows = (v1_rows(a, fu) + paired_rows(cf5['cells']) + m1_rule_rows(summary)
            + q_rows(q, 'Q', q_roles, summary['q3_default_mode']) + q_rows(qk4, 'Q-K4', q_roles, summary['q3'])
            + b4_rows(b4, b4_roles))
    check_dispositions(rows)
    comparison = {'candidate_sha': CANDIDATE_SHA, 'reference_version': '1.1.0', 'reference_sha': REFERENCE_SHA,
                  'campaign_url': CAMPAIGN_URL, 'environment': ENVIRONMENT, 'results': rows}
    return {'version': VERSION, 'status': 'published', 'release_label': VERSION,
            'qualification_decision': DECISION, 'decision_url': DECISION_URL, 'qualification_note': NOTE,
            'baseline_policy': BASELINE_POLICY, 'comparisons': [comparison], 'schema_version': 2,
            'campaign_page': CAMPAIGN_PAGE}


def merge(data: Dict[str, Any], entry: Dict[str, Any]) -> Dict[str, Any]:
    out = copy.deepcopy(data)
    out['schema_version'] = max(out['schema_version'], 2)
    versions = [r['version'] for r in out['releases']]
    if entry['version'] in versions:  # replaced in place, so other entries keep their order
        out['releases'][versions.index(entry['version'])] = entry
    else:
        out['releases'] = [entry] + out['releases']
    campaigns = REPO / 'docs/data/campaigns.json'
    build_site.validate(out, build_site.validate_campaigns(json.loads(campaigns.read_text())))
    return out


def inputs() -> Tuple[Dict[str, Any], ...]:
    return (load(A4 / 'v1-analysis.json'), load(A4 / 'fu-v1-analysis.json'), load(SUPP / 'cf5-analysis.json'),
            load(SUPP / 'summary.json'), load(A4 / 'q-evaluation.json'), load(A4 / 'q-k4-evaluation.json'),
            load(SUPP / 'b4-analysis.json'))


def main() -> int:
    try:
        entry = build(*inputs())
        data = merge(load(RELEASES), entry)
    except (ExportError, AssertionError, KeyError, TypeError) as error:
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
