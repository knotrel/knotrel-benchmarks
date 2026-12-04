#!/usr/bin/env python3
"""Exports the v1.4.0 release entry of the benchmark site from the v1.4.0 qualification.

The v1.4.0 qualification against the published v1.3.0 has two collections on two candidates
(``results/v1.4.0-qualification``):

- **Attempt 1** (``analysis/``) on ``be53ba3``: the full plan.
- **Re-collection R1** (``R1-analysis/``) on ``15eb118`` = ``be53ba3`` + knotrel#287, which changes
  only ``crates/knotrel-core/src/cluster_forest.rs``. R1 measured the 10 ``cluster-forest`` K cells
  again (deciding) and V1 again (deciding nothing, PLAN section 15.3).

The maintainer confirmed ``15eb118`` as the v1.4.0 candidate (knotrel#188, 2026-12-04). The site
schema allows one comparison per reference version, so the entry has one comparison against v1.3.0
with ``candidate_sha`` ``15eb118``. Every row says where it was measured:

- ``measured_on`` (40-character SHA) and ``collection`` (``attempt 1`` or ``R1``) on every row;
- its ``evidence_url`` points at ``analysis/`` or ``R1-analysis/``;
- its ``role`` says ``measured on 15eb118 (R1)`` or ``measured on be53ba3 (attempt 1), carried to
  15eb118 over a path the diff be53ba3..15eb118 leaves unchanged``;
- R1 rows carry ``[R1, 15eb118]`` in the scenario, so the release page shows it; the entry's
  ``qualification_note`` explains the carry-over.

Rows, read only from the committed analyzer outputs; no class is recomputed or changed:

- **V1, attempt 1** (``analysis/v1-analysis.json``, frozen experiment A protocol, n = 24): every
  cell deciding (the core cells too, PLAN section 4.1), as ``export_v100q_site.a_rows``.
- **V1 ``b64``, R1** (``R1-analysis/v1-analysis.json``): the descriptive repetition, published
  next to attempt 1's PASS as the maintainer decided (both outcomes). The other R1 V1 figures
  decide nothing and stay in the R1 report; item 4's R1 figure is quoted in its disposition.
- **K1, K2 ``cluster-forest``, R1** (``R1-analysis/cf5-analysis.json``): the 10 cells, deciding.
  Attempt 1's figures for these cells (be53ba3, before the fix) are superseded under PLAN section
  15.3 rule 1 and stay in the attempt 1 report.
- **V2, K1, K2 (other engines), KL, M1, G, A, attempt 1** (``analysis/cf5-analysis.json``): one row
  per classified metric, n = 12. The K2 query time is DESCRIPTIVE, a class the site does not know;
  it stays in the campaign report.
- **Q and Q-K4, attempt 1**: the criteria Q1-Q5 per mode; Q5's reference is v1.3.0 in the same
  session.
- **B4, attempt 1**: the timing cells, with the deciding, descriptive and unqualified sets of the
  v1.2.0 matrix that the v1.3.0 and v1.4.0 plans reuse. Of the unqualified cells only hub 10k
  ``events`` is published, as a disclosure with no verdict on the requirement.

The storage observations (D, M2-M4, B, P; correctness gates and descriptive figures) have no site
class and stay in the campaign report.

**Fail closed.** The export stops on a class unknown to the site schema, on an analysis that is not
the expected one (R1 outside the ``cluster-forest`` K cells, a K cell set that differs between the
two collections), on a deciding non-PASS row without a disposition, on a disposition on a PASS row
and on a B4 set mismatch. The whole dataset is validated with ``build_site.validate``.

Takes no arguments. Writes ``docs/data/releases.json`` with the 1.4.0 entry replaced in place or
added first; every other entry is kept unchanged. Run ``build_site.py`` afterwards.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

SCRIPTS = Path(__file__).resolve().parent
REPO = SCRIPTS.parent
sys.path.insert(0, str(SCRIPTS))
import export_v100q_site as v100q  # noqa: E402
import export_v120q_release_site as v120q  # noqa: E402
from export_v120q_release_site import check_dispositions, load, merge, pct  # noqa: E402,F401

VERSION = '1.4.0'
CAMPAIGN_PAGE = 'v1.4.0-qualification'
CAMPAIGN = REPO / 'results/v1.4.0-qualification'
A1 = CAMPAIGN / 'analysis'
R1 = CAMPAIGN / 'R1-analysis'
B4_ROLES = REPO / 'results/v1.2.0-qualification/attempt4-supplement/analysis/summary.json'
RELEASES = REPO / 'docs/data/releases.json'
#: The confirmed candidate (R1) and the candidate of attempt 1.
CANDIDATE_SHA = '15eb1180b658e024b9fe7ae42a7b7a9f8e7a4bdb'
A1_SHA = 'be53ba398906cd2793ebb2db258bd8157049a3a6'
#: Commit of tag v1.3.0 (the tag object is 63f2cba), as the 1.3.0 entry names v1.2.0 by its commit.
REFERENCE_SHA = '3db99e5ba75acab03c33abb13f27d45b4058ad29'
#: Squash commit on main that published attempt 1, R1 and the decision record (#99).
PUBLISHED = '06dc7704bc819b3c2f4074cb36fdc75a6eacbf85'
TREE = 'https://github.com/knotrel/knotrel-benchmarks/tree'
A1_URL = f'{TREE}/{PUBLISHED}/results/v1.4.0-qualification/analysis'
R1_URL = f'{TREE}/{PUBLISHED}/results/v1.4.0-qualification/R1-analysis'
CAMPAIGN_URL = f'{TREE}/{PUBLISHED}/results/v1.4.0-qualification'
DECISION_URL = 'https://github.com/knotrel/knotrel/issues/188#issuecomment-7422837569'
DECISION = 'accepted with exceptions'
ENVIRONMENT = ('Apple M3 (8 cores), 16 GB, macOS, toolchain 1.100.0; server, load generator and PostgreSQL on '
               'the same machine; attempt 1 and R1 each in one session after a host restart, swap 0 MB at start '
               'and no swap activity (swap-in and swap-out counters unchanged), AC power, no thermal warning, no '
               'sleep')
BASELINE_POLICY = ('Measured against v1.3.0 (3db99e5), the latest release at campaign freeze, built from source and '
                   'measured again alongside the candidate. Paired regression checks V1, V2, K1, K2 and KL against '
                   'v1.3.0; paired option costs within the candidate for M1 (memory budget), G (per-graph routes) '
                   'and A (rate limit, audit); absolute criteria Q (default mode and '
                   'KNOTREL_MAX_CONCURRENT_QUERIES=4) and B4 (lifecycle cost within the candidate build). The '
                   'storage blocks (D, M2-M4, B, P) are correctness gates with descriptive figures and stay in the '
                   'campaign report.')
NOTE = ('Two collections on two candidates. Re-collection R1 (2026-12-04) measured the confirmed candidate 15eb118 '
        '(be53ba3 plus knotrel#287, which changes only cluster_forest.rs): the 10 cluster-forest K cells, deciding, '
        'and V1 again, deciding nothing. Every other row was measured in attempt 1 (2026-12-04) on be53ba3 and is '
        'carried to 15eb118 over paths the diff be53ba3..15eb118 leaves unchanged (PLAN section 15.1). Each row '
        'names its candidate (measured_on), its collection and its analysis; R1 rows are marked [R1, 15eb118]. '
        'Attempt 1 measured the cluster-forest K cells on be53ba3 before the fix (3 REGRESSION, 1 INCONCLUSIVE, '
        '1 TIMER_LIMITED); R1 supersedes them and they stay in the attempt 1 report. V1 b64 is published twice: '
        'attempt 1 PASS is the class, R1 UNRESOLVED is the descriptive repetition. The v1.4.0 release commit 4b82cdd '
        'equals 15eb118 in crates/, Cargo.toml, Cargo.lock and rust-toolchain.toml apart from the version bump '
        'to 1.4.0 and documentation (crate READMEs and //! comments). Every class is shown as measured; the maintainer\'s dispositions of 2026-12-04 '
        'are recorded next to the classes. Not on this page: the K2 query times (descriptive, within +-1.3 %) and '
        'the storage blocks (no correctness gate failed); both are in the campaign report.')
HIGHER = ' (higher-is-better metric: analyzed as ln(reference/candidate), shown as candidate/reference)'
B4_WITHIN = ('; the reference is an arm within the candidate build (lifecycle against its reference arm), '
             'not v1.3.0')
#: Reference of each paired block in the cf5 analysis; v1.3.0 or an arm of the candidate build.
BLOCKS = {
    'V2': 'v1.3.0', 'K1': 'v1.3.0', 'K2': 'v1.3.0', 'KL': 'v1.3.0',
    'M1': 'candidate, no memory budget, default graph',
    'G': ('candidate, default graph, /v1/batch',
          'candidate, default graph of a source-managed server, /v1/batch and /v1/feeder/*'),
    'A': ('candidate, gateway identity, no rate limit',
          'candidate, gateway identity, audit off, server log to a file'),
}
CF = 'cluster-forest'
ON_R1 = 'measured on 15eb118 (R1)'
ON_A1 = ('measured on be53ba3 (attempt 1), carried to 15eb118 over a path the diff be53ba3..15eb118 leaves '
         'unchanged')
R1_TAG = ' [R1, 15eb118]'
DECIDED = 'Maintainer disposition 2026-12-04 (knotrel#188): '
DISCLOSED = DECIDED + 'accepted with disclosure; '

ITEM4 = 'core_sparse_traversal_10k_compact-workspace_warmed'
B64 = 'http_standalone_batch_b64_compact_bfs'
V1_DISPOSITIONS = {
    ITEM4: DECIDED + ('accepted by name in the release notes, as a code-placement effect: the investigation found no '
                      'cause in knotrel\'s code (the hot query function compiles to identical code in both arms, '
                      'only its alignment differs, and the difference disappears when both arms are aligned); '
                      'REGRESSION kept as measured on be53ba3 (attempt 1), workload_wall_ns +11.1 % [+6.3, +17.6] '
                      '(tolerance 10 %); R1 on 15eb118: +5.5 % [+1.3, +9.8], descriptive, decides nothing (PLAN '
                      'section 15.3, case 3). Open product question, not decided here: whether knotrel pins '
                      'hot-loop alignment in its release profile'),
    'http_standalone_batch_b1_compact_bfs': DISCLOSED + ('UNRESOLVED kept: primary window_duration_ns PASS, +0.8 % '
                                                         '[-6.0, +7.1]; request p99 INCONCLUSIVE, -1.2 % '
                                                         '[-44.0, +65.4]'),
    'http_lifecycle_compact_bfs_small': DISCLOSED + 'INCONCLUSIVE_DISCLOSED kept: time_to_ready_ms -6.4 % [-17.6, +17.1]',
}
B64_R1 = DECIDED + ('accepted as PLAN section 15.3 provides; both outcomes are published. Attempt 1 on the '
                    'unchanged path (be53ba3) is PASS, and this is the class (peak RSS +7.9 % [+6.1, +10.9]). This '
                    'R1 repetition (15eb118) is descriptive and UNRESOLVED: primary PASS, -1.4 % [-8.0, +1.2]; '
                    'request p99 PASS, -2.5 % [-7.5, +3.9]; sampled peak RSS median +7.0 %, interval [+6.1, +25.4] % '
                    'against a +20 % threshold')
INCONCLUSIVE = {
    ('K1-compact-bfs-chain-split-rejoin-v1-100000', 'workload_wall_ns'): DISCLOSED + 'INCONCLUSIVE kept (threshold 10 %)',
    ('A1-rate', 'requests_per_s'): DISCLOSED + ('INCONCLUSIVE kept (rate limit never reached; threshold 10 %); the '
                                                'same cell\'s p99 is PASS'),
}
B4_DESCRIPTIVE = (DECIDED + 'descriptive disclosure against the frozen non-equivalent reference, as in v1.0.0 to '
                  'v1.3.0; no release verdict')
HUB_EVENTS = 'B4-http-events-compact-bfs-hub-10000'
HUB_ROLE = ('disclosure: hub 10k events stays outside the qualified scope; its figure is descriptive, with no '
            'verdict on the requirement (maintainer decision 2026-12-04, knotrel#188)')

#: The v1.2.0 exporter's error, shared so that a refusal from a reused helper has one type.
ExportError = v120q.ExportError


def where(collection: str) -> Dict[str, str]:
    """The provenance fields of a row: the measured candidate (40-character SHA) and the collection."""
    if collection == 'R1':
        return {'measured_on': CANDIDATE_SHA, 'collection': 'R1'}
    return {'measured_on': A1_SHA, 'collection': 'attempt 1'}


def v1_rows(a1: Dict[str, Any], r1: Dict[str, Any]) -> List[Dict[str, Any]]:
    try:
        first, again = v100q.a_rows(a1, A1_URL), v100q.a_rows(r1, R1_URL)
    except v100q.ExportError as error:
        raise ExportError(str(error)) from error
    seen = set()
    for r in first:
        cell = r['scenario'].removesuffix(' (supporting)')
        r.update(experiment='V1', role=f'{r["role"]}; {ON_A1}', **where('attempt 1'))
        if r['verdict'] != 'PASS':
            if cell not in V1_DISPOSITIONS:
                raise ExportError(f'{cell}: {r["verdict"]} with no recorded disposition')
            r['disposition'] = V1_DISPOSITIONS[cell]
            seen.add(cell)
    if seen != set(V1_DISPOSITIONS):
        raise ExportError(f'V1 dispositions without a matching non-PASS row: {set(V1_DISPOSITIONS) - seen}')
    if any(r['verdict'] != 'PASS' for r in first if r['scenario'].startswith(B64)):
        raise ExportError(f'{B64}: attempt 1 is not PASS, so the b64 disposition does not apply')
    repeat = [r for r in again if r['scenario'].startswith(B64)]
    if not repeat or repeat[0]['verdict'] != 'UNRESOLVED':
        raise ExportError(f'{B64}: the R1 repetition is not UNRESOLVED, so the b64 disposition does not apply')
    for r in repeat:
        r.update(scenario=r['scenario'].replace(B64, B64 + R1_TAG, 1), category=v100q.DESCRIPTIVE, experiment='V1',
                 role=f'descriptive repetition, decides nothing (PLAN section 15.3 rule 4); {ON_R1}', **where('R1'))
        if r['verdict'] != 'PASS':
            r['disposition'] = B64_R1
    return first + repeat


def duration(ns: float) -> str:
    """A measurement limit as the decision record writes it: µs below 1 ms, otherwise ms."""
    return f'{ns / 1e3:.1f} µs' if ns < 1e6 else f'{ns / 1e6:.1f} ms'


def metric_row(key: str, block: str, metric: str, m: Dict[str, Any], evidence: str, collection: str,
               before: Any = None) -> Dict[str, Any]:
    """One classified paired metric with its interval, and the measurement limit of a TIMER_LIMITED one.
    ``before`` is attempt 1's result for an R1 cell, quoted in a TIMER_LIMITED disposition."""
    if m.get('n') != 12 or 'interval_log' not in m:
        raise ExportError(f'{key} {metric}: not a 12-pair result with an interval')
    higher = metric == 'requests_per_s'
    lo, hi = m['interval_log']
    ci = [pct(-hi), pct(-lo)] if higher else [pct(lo), pct(hi)]
    method = v100q.CI_12 + (HIGHER if higher else '')
    if BLOCKS[block] != 'v1.3.0':
        method += '; the reference is an arm within the candidate build, not v1.3.0'
    on = ON_R1 if collection == 'R1' else ON_A1
    extra: Dict[str, Any] = {'experiment': block, 'role': f'deciding; {on}', **where(collection)}
    if m['class'] == 'TIMER_LIMITED':
        if 'class_without_limit' in m:
            extra['class_without_limit'] = m['class_without_limit']
        extra.update(measurement_limit_ns=m['measurement_limit_ns'], measurement_limit_log=m['limit_log'])
        extra['disposition'] = (DISCLOSED + f'TIMER_LIMITED kept, no class counted (plan section 4.2a): '
                                f'{m.get("timer_limited_reason")}; measurement limit E = '
                                f'{duration(m["measurement_limit_ns"])} on a v1.3.0 median of '
                                f'{m["ref_median"] / 1e6:.3g} ms')
        if before is not None:
            lo, hi = before['interval_log']
            extra['disposition'] += (f' (attempt 1 on be53ba3, before the fix: {pct(before["median_log"]):+.1f} % '
                                     f'[{pct(lo):+.1f}, {pct(hi):+.1f}], {before["class"]})')
    elif m['class'] == 'INCONCLUSIVE' and (key, metric) in INCONCLUSIVE:
        extra['disposition'] = INCONCLUSIVE[(key, metric)]
    scenario = key + (R1_TAG if collection == 'R1' else '')
    return v100q.row(scenario, metric, v100q.unit_of(metric), 'higher' if higher else 'lower', m['cf_median'],
                     m['ref_median'], m['n'], m['class'], method, evidence, ci, **extra)


def paired(cells: Dict[str, Any], keep: Any, evidence: str, collection: str,
           earlier: Any = None) -> List[Dict[str, Any]]:
    rows = []
    for key, cell in sorted(cells.items()):
        block = cell.get('block')
        if block not in BLOCKS or not keep(key):
            continue
        refs = BLOCKS[block] if isinstance(BLOCKS[block], tuple) else (BLOCKS[block],)
        if cell.get('state') != 'COMPLETE' or cell.get('reference') not in refs:
            raise ExportError(f'{key}: not a COMPLETE comparison against {refs}')
        for metric, m in sorted(cell['metrics'].items()):
            if m['class'] == 'DESCRIPTIVE':
                if (block, metric) != ('K2', 'query_ns'):
                    raise ExportError(f'{key} {metric}: unexpected descriptive metric')
                continue  # no site class; reported in the campaign report
            before = earlier[key]['metrics'][metric] if earlier is not None else None
            rows.append(metric_row(key, block, metric, m, evidence, collection, before))
    return rows


def is_cf_k(key: str) -> bool:
    return key.startswith((f'K1-{CF}-', f'K2-{CF}-'))


def cf5_rows(a1: Dict[str, Any], r1: Dict[str, Any]) -> List[Dict[str, Any]]:
    for name, cf5 in (('attempt 1', a1), ('R1', r1)):
        if cf5.get('campaign_failed'):
            raise ExportError(f'the {name} cf5 analysis reports a failed campaign')
    r1_keys = {k for k, c in r1['cells'].items() if c.get('block') in BLOCKS}
    if not r1_keys or not all(is_cf_k(k) for k in r1_keys):
        raise ExportError(f'R1 measured cells outside the {CF} K cells: {sorted(k for k in r1_keys if not is_cf_k(k))}')
    a1_cf = {k for k in a1['cells'] if is_cf_k(k)}
    if r1_keys != a1_cf or len(r1_keys) != 10:
        raise ExportError(f'R1 and attempt 1 name different {CF} K cells')
    for block in BLOCKS:
        if not any(c.get('block') == block for c in a1['cells'].values()):
            raise ExportError(f'no {block} cell in the attempt 1 analysis')
    return (paired(a1['cells'], lambda k: not is_cf_k(k), A1_URL, 'attempt 1')
            + paired(r1['cells'], is_cf_k, R1_URL, 'R1', a1['cells']))


def q_rows(q: Dict[str, Any], mode: str) -> List[Dict[str, Any]]:
    """Q criteria of one mode through the v1.2.0 builder; every criterion is deciding in both modes and
    Q5's reference is v1.3.0. No Q row is non-PASS, so none carries a disposition."""
    if q.get('q_status') != 'COMPLETE':
        raise ExportError(f'{mode}: Q evaluation is not COMPLETE')
    crit = q['criteria']['Q3']
    if q['Q3']['status'] != crit['status']:
        raise ExportError(f'{mode} Q3: evaluation summary and criterion disagree')
    q3 = {'status': crit['status'], 'c16_share': crit['ratio_c16'], 'c64_share': crit['ratio_c64'],
          'c16_pass': crit['ratio_c16'] >= 0.5, 'c64_pass': crit['ratio_c64'] >= 0.25}
    if (crit['status'] == 'PASS') != (q3['c16_pass'] and q3['c64_pass']):
        raise ExportError(f'{mode} Q3: class {crit["status"]} does not match its conditions')
    roles = {f'{mode}/Q{i}': 'deciding' for i in range(1, 6)}
    try:
        rows = v120q.q_rows(q, mode, roles, q3, evidence=A1_URL, reference='v1.3.0',
                            q3_disposition=lambda m, ok, role: {})
    except v120q.ExportError as error:
        raise ExportError(str(error)) from error
    for r in rows:
        r.update(role=f'deciding; {ON_A1}', **where('attempt 1'))
    return rows


def b4_rows(b4: Dict[str, Any], roles: Dict[str, str]) -> List[Dict[str, Any]]:
    rows = []
    timing = {t['id']: t for t in b4['timing']}
    if set(timing) != set(roles):
        raise ExportError('B4 analysis and the v1.2.0 matrix roles name different cells')
    if roles.get(HUB_EVENTS) != 'unqualified':
        raise ExportError(f'{HUB_EVENTS} is not in the unqualified set')
    for cell_id, role in sorted(roles.items()):
        t = timing[cell_id]
        if role == 'unqualified' and cell_id != HUB_EVENTS:
            continue
        if role == 'deciding':
            label, scenario, category = 'deciding', cell_id, v100q.DECISIVE
        elif role == 'descriptive':
            label = 'descriptive frozen counterpart (disclosure, no release verdict)'
            scenario, category = f'{cell_id} (descriptive)', v100q.DISCLOSURE
        else:
            label, scenario, category = HUB_ROLE, f'{cell_id} (outside the qualified scope)', v100q.DISCLOSURE
        extra: Dict[str, Any] = {'experiment': 'B4', 'role': f'{label}; {ON_A1}', **where('attempt 1')}
        if role == 'descriptive' and t['status'] != 'PASS':
            extra['disposition'] = B4_DESCRIPTIVE
        rows.append(v100q.row(scenario, 'window_ns', 'ns', 'lower', t['C_median'], t['B_median'], t['pairs'],
                              t['status'], v100q.CI_12 + B4_WITHIN, A1_URL, t['interval_pct'], category=category,
                              **extra))
    return rows


def build(a1_v1: Dict[str, Any], r1_v1: Dict[str, Any], a1_cf5: Dict[str, Any], r1_cf5: Dict[str, Any],
          q: Dict[str, Any], qk4: Dict[str, Any], b4: Dict[str, Any], v120_summary: Dict[str, Any]) -> Dict[str, Any]:
    roles = {i['item']: i['role'] for i in v120_summary['items'] if i['block'] == 'B4' and i['item'] != 'B4'}
    rows = (v1_rows(a1_v1, r1_v1) + cf5_rows(a1_cf5, r1_cf5) + q_rows(q, 'Q') + q_rows(qk4, 'Q-K4')
            + b4_rows(b4, roles))
    check_dispositions(rows)
    comparison = {'candidate_sha': CANDIDATE_SHA, 'reference_version': '1.3.0', 'reference_sha': REFERENCE_SHA,
                  'campaign_url': CAMPAIGN_URL, 'environment': ENVIRONMENT, 'results': rows}
    return {'version': VERSION, 'status': 'published', 'release_label': VERSION,
            'qualification_decision': DECISION, 'decision_url': DECISION_URL, 'qualification_note': NOTE,
            'baseline_policy': BASELINE_POLICY, 'comparisons': [comparison], 'schema_version': 2,
            'campaign_page': CAMPAIGN_PAGE}


def inputs() -> Tuple[Dict[str, Any], ...]:
    return (load(A1 / 'v1-analysis.json'), load(R1 / 'v1-analysis.json'), load(A1 / 'cf5-analysis.json'),
            load(R1 / 'cf5-analysis.json'), load(A1 / 'q-evaluation.json'), load(A1 / 'q-k4-evaluation.json'),
            load(A1 / 'b4-analysis.json'), load(B4_ROLES))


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
