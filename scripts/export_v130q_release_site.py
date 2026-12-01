#!/usr/bin/env python3
"""Exports the v1.3.0 release entry of the benchmark site from the v1.3.0 qualification.

The qualification of candidate ``051afb7`` against the published v1.2.0 is attempt 3
(``results/v1.3.0-qualification/attempt3``). This adapter turns the committed analyzer outputs into
the 1.3.0 entry of ``docs/data/releases.json`` (site schema 2). It reads only those outputs, never
raw data, and recomputes no class:

- **V1** (``v1-analysis.json``, frozen experiment A protocol, n = 24): one row per cell for the
  primary metric and one per gated supporting metric, as ``export_v100q_site.a_rows``. The core
  cells are descriptive under decision D1 (no existing core function changed).
- **V2, N2, N3** (``cf5-analysis.json``, ``analyze_cf5.py``): one row per classified metric. V2 is
  paired against v1.2.0 (n = 24); N2 and N3 are paired arms inside the candidate build (n = 12).
  The N3 server RSS is descriptive in the plan and has no class the site knows, so it stays in the
  campaign report.
- **Q and Q-K4** (``q-evaluation.json``, ``q-k4-evaluation.json``): the criteria Q1-Q5 per mode.
  Q5's reference is the v1.2.0 server in the same session.
- **B4** (``b4-analysis.json``): the timing cells, with the deciding, descriptive and unqualified
  sets of the v1.2.0 matrix, which the v1.3.0 plan reuses unchanged (read from the v1.2.0
  supplement's ``summary.json``). The reference of a B4 cell is an arm inside the candidate build.
  Of the four unqualified cells only ``B4-http-events-compact-bfs-hub-10000`` is published, as a
  disclosure with no verdict on the requirement: decision D2 re-measured it, and the maintainer
  kept the requirement unqualified (knotrel#187). The other three stay in the campaign report.
- **N1** (snapshots) is descriptive (decision D3) and has no class; it stays in the campaign
  report and in ``history/performance-by-version.md``.

The maintainer's decision of 2026-12-01 (knotrel#187, accepted with exceptions) gives every
deciding non-PASS row a disposition, next to the class, never in place of it.

**Fail closed.** The export stops on a class unknown to the site schema, on an analysis that is
not the expected one, on a deciding non-PASS row without a disposition, and on a disposition on a
PASS row. The whole dataset is validated with ``build_site.validate``.

Takes no arguments. Writes ``docs/data/releases.json`` with the 1.3.0 entry replaced in place or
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

VERSION = '1.3.0'
CAMPAIGN_PAGE = 'v1.3.0-qualification'
A3 = REPO / 'results/v1.3.0-qualification/attempt3/analysis'
B4_ROLES = REPO / 'results/v1.2.0-qualification/attempt4-supplement/analysis/summary.json'
RELEASES = REPO / 'docs/data/releases.json'
CANDIDATE_SHA = '051afb7443eebac882af0a5b0709c525355ae9c1'
REFERENCE_SHA = '446253ad45d62f07cda1812746dac40e2d6661eb'  # tag v1.2.0
#: Squash commit on main that published the analyses of attempt 3 (#96).
A3_COMMIT = '5ca1b4fbdfd6ac1a4d36500d279078c61a5e7348'
TREE = 'https://github.com/knotrel/knotrel-benchmarks/tree'
A3_URL = f'{TREE}/{A3_COMMIT}/results/v1.3.0-qualification/attempt3/analysis'
CAMPAIGN_URL = f'{TREE}/{A3_COMMIT}/results/v1.3.0-qualification'
DECISION_URL = 'https://github.com/knotrel/knotrel/issues/187#issuecomment-7324787086'
DECISION = 'accepted with exceptions'
ENVIRONMENT = ('Apple M3 (8 cores), 16 GB, macOS, toolchain 1.100.0; server, load generator and PostgreSQL on '
               'the same machine; host restarted before the session, swap 0 MB at start and no swap activity '
               '(swap-in and swap-out counters unchanged), AC power, no thermal warning')
BASELINE_POLICY = ('Measured against v1.2.0 (446253a), the latest release at campaign freeze, built from source and '
                   'measured again alongside the candidate. Paired regression checks V1 and V2 against v1.2.0; '
                   'paired arms within the candidate for N2 (authentication) and N3 (64 empty graphs); absolute '
                   'criteria Q (default mode and KNOTREL_MAX_CONCURRENT_QUERIES=4) and B4 (lifecycle cost within '
                   'the candidate build). N1 (snapshots) is descriptive and stays in the campaign report.')
NOTE = ('Measured on candidate 051afb7 in attempt 3 (2026-12-01); attempts 1 and 2 were nonconforming for host '
        'reasons and contribute no data. The release commit equals the candidate in crates/, Cargo.toml, '
        'Cargo.lock and rust-toolchain.toml apart from the version bump to 1.3.0 and documentation. Every class '
        'is shown as measured; the maintainer\'s dispositions of 2026-12-01 are recorded next to the classes. '
        'Not on this page: the N3 server RSS (descriptive, about 828 KiB per empty graph) and N1 (snapshots, '
        'descriptive: restore to ready 1.07 to 1.50 times a full rebuild on three of four engines at 100,000 '
        'nodes); both are in the campaign report.')
HIGHER = ' (higher-is-better metric: analyzed as ln(reference/candidate), shown as candidate/reference)'
WITHIN = ('; the reference is an arm within the candidate build (lifecycle against its reference arm), '
          'not v1.2.0')
N_WITHIN = {'N2': '; the reference is the same candidate with the authenticator off, not v1.2.0',
            'N3': '; the reference is the same candidate with no additional graph, not v1.2.0'}
DECIDED = 'Maintainer disposition 2026-12-01 (knotrel#187): '
WORSENING = 'the interval leaves open a relevant worsening of this metric; no further measurement was taken'

V1_DISPOSITIONS = {
    'http_standalone_batch_b1_compact_bfs': DECIDED + 'accepted with disclosure; UNRESOLVED kept (primary PASS, '
                                            'request p99 [-37.3, +64.6] %); ' + WORSENING,
    'http_standalone_batch_b64_compact_bfs': DECIDED + 'accepted with disclosure; UNRESOLVED kept (primary PASS, '
                                             'RSS [-3.0, +25.5] %); ' + WORSENING,
    'http_lifecycle_compact_bfs_small': DECIDED + 'accepted with disclosure; INCONCLUSIVE_DISCLOSED kept '
                                        '([-17.6, +32.8] %); ' + WORSENING,
}
Q3_DEFAULT = (DECIDED + 'FAIL accepted (one observation, no interval); to catch up a backlog under a query load '
              'like the measured one, try KNOTREL_MAX_CONCURRENT_QUERIES=4 (Q3 PASS on the candidate) and evaluate '
              'it on the deployment, since it can reduce query throughput; otherwise the default stays; the limit '
              'stays tracked in knotrel#87')
B4_DESCRIPTIVE = DECIDED + 'descriptive disclosure, as in v1.0.0 and v1.2.0; no release verdict'
D2_CELL = 'B4-http-events-compact-bfs-hub-10000'
D2_ROLE = ('disclosure: re-measured under decision D2, no verdict on the hub 10k events requirement, which stays '
           'unqualified (the reference splits two hub chunks across two plain requests, so a direct reader can '
           'observe the state between them; maintainer decision 2026-12-01, knotrel#187)')


class ExportError(ValueError):
    """The inputs cannot be exported without changing a class or inventing a value."""


def load(path: Path) -> Dict[str, Any]:
    return json.loads(path.read_text())


def pct(log_value: float) -> float:
    return (math.exp(log_value) - 1.0) * 100.0


def v1_rows(a: Dict[str, Any]) -> List[Dict[str, Any]]:
    try:
        rows = v100q.a_rows(a, A3_URL)
    except v100q.ExportError as error:
        raise ExportError(str(error)) from error
    seen = set()
    for r in rows:
        r['experiment'] = 'V1'
        cell = r['scenario'].removesuffix(' (supporting)')
        if cell.startswith('core_'):
            r['category'] = v100q.DESCRIPTIVE
            r['role'] = 'descriptive under decision D1 (no existing core function changed; no release verdict)'
            continue
        if r['verdict'] != 'PASS':
            if cell not in V1_DISPOSITIONS:
                raise ExportError(f'{cell}: {r["verdict"]} with no recorded disposition')
            r['disposition'] = V1_DISPOSITIONS[cell]
            seen.add(cell)
    if seen != set(V1_DISPOSITIONS):
        raise ExportError(f'V1 dispositions without a matching non-PASS row: {set(V1_DISPOSITIONS) - seen}')
    return rows


def paired_rows(cells: Dict[str, Any]) -> List[Dict[str, Any]]:
    expected = {'V2': ('v1.2.0', 24), 'N2': ('authenticator off', 12), 'N3': ('no additional graph', 12)}
    rows = []
    for block, (reference, n) in expected.items():
        found = {k: c for k, c in sorted(cells.items()) if c.get('block') == block}
        if not found:
            raise ExportError(f'no {block} cell in the analysis')
        for key, cell in found.items():
            if cell.get('state') != 'COMPLETE' or cell.get('reference') != reference:
                raise ExportError(f'{key}: not a COMPLETE comparison against {reference}')
            for metric, m in sorted(cell['metrics'].items()):
                if m.get('n') != n:
                    raise ExportError(f'{key} {metric}: n = {m.get("n")}, not {n}')
                if m['class'] == 'DESCRIPTIVE':
                    if (block, metric) != ('N3', 'server_rss_kib'):
                        raise ExportError(f'{key} {metric}: unexpected descriptive metric')
                    continue  # no site class; reported in the campaign report
                if 'interval_log' not in m:
                    raise ExportError(f'{key} {metric}: no interval for class {m["class"]!r}')
                higher = metric == 'requests_per_s'
                lo, hi = m['interval_log']
                ci = [pct(-hi), pct(-lo)] if higher else [pct(lo), pct(hi)]
                method = (v100q.CI_24 if n == 24 else v100q.CI_12) + (HIGHER if higher else '')
                method += N_WITHIN.get(block, '')
                rows.append(v100q.row(key, metric, v100q.unit_of(metric), 'higher' if higher else 'lower',
                                      m['cf_median'], m['ref_median'], m['n'], m['class'], method, A3_URL, ci,
                                      experiment=block, role='deciding'))
    return rows


def q_rows(q: Dict[str, Any], mode: str) -> List[Dict[str, Any]]:
    """Q criteria of one mode. Q3 has two conditions; each row shows its own condition's outcome and
    the criterion's class as ``criterion_verdict``. Every criterion is deciding in both modes."""
    if q.get('q_status') != 'COMPLETE':
        raise ExportError(f'{mode}: Q evaluation is not COMPLETE')
    crit = q['criteria']
    label = 'default mode' if mode == 'Q' else 'KNOTREL_MAX_CONCURRENT_QUERIES=4'
    method = 'none: ' + v100q.Q_REASON
    rows: List[Dict[str, Any]] = []

    def add(name: str, scenario: str, metric: str, unit: str, direction: str, cand: float, ref: float,
            verdict: str, **extra: Any) -> None:
        if cand is None or ref in (None, 0):
            raise ExportError(f'{mode} {name}: missing value')
        rows.append(v100q.row(f'{mode} ({label}) {scenario}', metric, unit, direction, cand, ref, 3, verdict,
                              method, A3_URL, None, v100q.Q_REASON, v100q.DECISIVE, experiment=mode,
                              criterion=name, role='deciding', **extra))

    s1 = crit['Q1']['status']
    add('Q1', 'Q1 L1 G100k C=16 (reference = threshold)', 'marker lag p99 (median of observations)', 'ms', 'lower',
        crit['Q1']['marker_p99_ms'], 1000.0, s1, reference_kind='threshold')
    add('Q1', 'Q1 L1 G100k C=16 (reference = threshold)', 'marker lag max (median of observations)', 'ms', 'lower',
        crit['Q1']['marker_max_ms'], 3000.0, s1, reference_kind='threshold')
    rows.append(v100q.rule_row(f'{mode} ({label}) Q2 L1 (rule on every observation)',
                               'marker lag and retained WAL within limits', crit['Q2']['status'],
                               'a rule on every L1 observation (lag and retained WAL): no single estimate',
                               A3_URL, v100q.DECISIVE, experiment=mode, criterion='Q2', role='deciding',
                               reference_kind='threshold'))
    q3 = crit['Q3']
    if q['Q3']['status'] != q3['status']:
        raise ExportError(f'{mode} Q3: evaluation summary and criterion disagree')
    for cond, threshold in (('c16', 0.5), ('c64', 0.25)):
        ok = q3[f'ratio_{cond}'] >= threshold
        d3 = {'disposition': Q3_DEFAULT} if mode == 'Q' and not ok else {}
        add('Q3', f'Q3 L2 G100k C={cond[1:]} over C=0 (reference = threshold)', 'catch-up rate ratio', 'ratio',
            'higher', q3[f'ratio_{cond}'], threshold, 'PASS' if ok else 'FAIL', reference_kind='threshold',
            criterion_verdict=q3['status'], **d3)
    if (q3['status'] == 'PASS') != (q3['ratio_c16'] >= 0.5 and q3['ratio_c64'] >= 0.25):
        raise ExportError(f'{mode} Q3: class {q3["status"]} does not match its conditions')
    add('Q4', 'Q4 L2 G100k C=64 (reference = threshold)', 'time to ready (median of observations)', 's', 'lower',
        crit['Q4']['secs_to_ready_c64'], 60.0, crit['Q4']['status'], reference_kind='threshold')
    for key, cell in crit['Q5']['cells'].items():
        rps, p99 = cell['query_rps'], cell['query_p99_ms']
        add('Q5', f'Q5 {key} (reference = v1.2.0, same session)', 'query throughput (median)', 'requests/s',
            'higher', rps[1], rps[0], 'PASS' if cell['rps_pass'] else 'FAIL',
            threshold='candidate >= 90 % of reference')
        add('Q5', f'Q5 {key} (reference = v1.2.0, same session)', 'client p99 (median)', 'ms', 'lower', p99[1],
            p99[0], 'PASS' if cell['p99_pass'] else 'FAIL', threshold='candidate <= 125 % of reference')
    return rows


def b4_rows(b4: Dict[str, Any], roles: Dict[str, str]) -> List[Dict[str, Any]]:
    rows = []
    timing = {t['id']: t for t in b4['timing']}
    if set(timing) != set(roles):
        raise ExportError('B4 analysis and the v1.2.0 matrix roles name different cells')
    if roles.get(D2_CELL) != 'unqualified':
        raise ExportError(f'{D2_CELL} is not in the unqualified set')
    for cell_id, role in sorted(roles.items()):
        t = timing[cell_id]
        if role == 'unqualified' and cell_id != D2_CELL:
            continue
        deciding = role == 'deciding'
        if deciding:
            label, scenario, category = 'deciding', cell_id, v100q.DECISIVE
        elif role == 'descriptive':
            label = 'descriptive frozen counterpart (disclosure, no release verdict)'
            scenario, category = f'{cell_id} (descriptive)', v100q.DISCLOSURE
        else:
            label, scenario, category = D2_ROLE, f'{cell_id} (D2, no verdict on the requirement)', v100q.DISCLOSURE
        extra: Dict[str, Any] = {'experiment': 'B4', 'role': label}
        if role == 'descriptive' and t['status'] != 'PASS':
            extra['disposition'] = B4_DESCRIPTIVE
        rows.append(v100q.row(scenario, 'window_ns', 'ns', 'lower', t['C_median'], t['B_median'], t['pairs'],
                              t['status'], v100q.CI_12 + WITHIN, A3_URL, t['interval_pct'], category=category,
                              **extra))
    return rows


def check_dispositions(rows: List[Dict[str, Any]]) -> None:
    for r in rows:
        if r['category'] == v100q.DECISIVE and r['verdict'] != 'PASS' and 'disposition' not in r:
            raise ExportError(f'{r["scenario"]} {r["metric"]}: {r["verdict"]} without a recorded disposition')
        if r.get('disposition') and r['verdict'] == 'PASS':
            raise ExportError(f'{r["scenario"]} {r["metric"]}: a disposition on a PASS row')


def build(a: Dict[str, Any], cf5: Dict[str, Any], q: Dict[str, Any], qk4: Dict[str, Any], b4: Dict[str, Any],
          v120_summary: Dict[str, Any]) -> Dict[str, Any]:
    if cf5.get('campaign_failed'):
        raise ExportError('the cf5 analysis reports a failed campaign')
    roles = {i['item']: i['role'] for i in v120_summary['items'] if i['block'] == 'B4' and i['item'] != 'B4'}
    rows = v1_rows(a) + paired_rows(cf5['cells']) + q_rows(q, 'Q') + q_rows(qk4, 'Q-K4') + b4_rows(b4, roles)
    check_dispositions(rows)
    comparison = {'candidate_sha': CANDIDATE_SHA, 'reference_version': '1.2.0', 'reference_sha': REFERENCE_SHA,
                  'campaign_url': CAMPAIGN_URL, 'environment': ENVIRONMENT, 'results': rows}
    return {'version': VERSION, 'status': 'published', 'release_label': VERSION,
            'qualification_decision': DECISION, 'decision_url': DECISION_URL, 'qualification_note': NOTE,
            'baseline_policy': BASELINE_POLICY, 'comparisons': [comparison], 'schema_version': 2,
            'campaign_page': CAMPAIGN_PAGE}


def merge(data: Dict[str, Any], entry: Dict[str, Any]) -> Dict[str, Any]:
    out = copy.deepcopy(data)
    out['schema_version'] = max(out['schema_version'], 2)
    versions = [r['version'] for r in out['releases']]
    if VERSION in versions:  # replaced in place, so other entries keep their order
        out['releases'][versions.index(VERSION)] = entry
    else:
        out['releases'] = [entry] + out['releases']
    campaigns = REPO / 'docs/data/campaigns.json'
    build_site.validate(out, build_site.validate_campaigns(json.loads(campaigns.read_text())))
    return out


def inputs() -> Tuple[Dict[str, Any], ...]:
    return (load(A3 / 'v1-analysis.json'), load(A3 / 'cf5-analysis.json'), load(A3 / 'q-evaluation.json'),
            load(A3 / 'q-k4-evaluation.json'), load(A3 / 'b4-analysis.json'), load(B4_ROLES))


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
