#!/usr/bin/env python3
"""Exports the v1.5.0 release entry of the benchmark site from the v1.5.0 qualification.

The v1.5.0 qualification against the published v1.4.0 (``results/v1.5.0-qualification``) measured
two candidates and added one diagnostic window:

- **Attempt 1, windows 1 and 2** on ``f361762``: every single-node result (V1, V2, G, M1F, Q, D-reg).
- **Attempt 3, window 3** on ``5a2d7fd`` = ``f361762`` + knotrel #350 and #351, which change only
  server code that runs in cluster mode: cluster mode, including its option cost C1a.
- **The paired Q3 window** on ``5a2d7fd``: v1.4.0 and the candidate in one session, 12 ABBA pairs,
  pre-registered; NONCONFORMING under amendment A15 and published as diagnostic evidence.

The maintainer accepted amendment A16 (the windows 1 and 2 results carried to ``5a2d7fd`` on the
basis of the diff, with the single-node C1a cross-check) and declared Q3 an exception for v1.5.0
whose official verdict stays FAIL (knotrel#189, 2026-12-09). The site schema allows one comparison
per reference version, so the entry has one comparison against v1.4.0 with ``candidate_sha``
``5a2d7fd``. As in the 1.4.0 entry, every row says where it was measured:

- ``measured_on`` (40-character SHA) and ``collection`` (``attempt 1``, ``attempt 3`` or
  ``paired Q3 window``) on every row;
- its ``evidence_url`` points at ``analysis/`` of the published campaign;
- its ``role`` says ``measured on 5a2d7fd (...)`` or ``measured on f361762 (attempt 1), carried to
  5a2d7fd under A16 ...``;
- rows measured on ``5a2d7fd`` carry a tag in the scenario, so the release page shows it; the
  entry's ``qualification_note`` explains the carry-over.

Rows, read only from the committed analyzer outputs; no class is recomputed or changed:

- **V1** (``analysis/w1-v1-analysis.json``, frozen v1.0.0 experiment A protocol, n = 24), as
  ``export_v100q_site.a_rows``. The HTTP cells are deciding; the 4 core cells decide nothing
  (exclusion E1: ``knotrel-core`` and the toolchain are unchanged) and are descriptive.
- **V2, G, M1F** (``analysis/w1-cf5-analysis.json``): one row per classified metric, n = 12, against
  v1.4.0.
- **C1a** (``analysis/w3-cf5-analysis.json``): cluster mode on against off within the candidate,
  n = 12.
- **Q** (``analysis/w2-q-evaluation.json``): the criteria Q1-Q5, default mode only (the plan did not
  measure Q-K4); Q5's reference is v1.4.0 in the same session. The failing Q3 condition carries the
  maintainer's declared exception.
- **D-reg** (``analysis/w2-storage-analysis.json``): ack p99 and batches/s, n = 12, against
  v1.4.0. Log bytes per batch is DESCRIPTIVE, a class the site does not have; it stays in the report.
- **Paired Q3 window** (``analysis/q3pair-evaluation.json``): C=16 (primary) and C=0, C=64
  (descriptive), category disclosure, classes as measured; its A15 nonconformity is read from
  ``analysis/q3pair-swap-activity.json`` and stated in every row.

The storage gates (D3, D-reclaim, B, P1) and the cluster checks (C1b, C1c, C2, C3, C4) have no site
class and stay in the campaign report; the note says so, and the export refuses if a gate failed.

**Fail closed.** The export stops on a class unknown to the site schema, on an analysis that is not
the expected one (a block outside the expected set, a reference other than the recorded one, a
failed gate, a Q3 or paired-window outcome other than the one the maintainer decided on), on a
deciding non-PASS row without a disposition and on a disposition on a PASS row. The whole dataset is
validated with ``build_site.validate``.

Takes no arguments. Writes ``docs/data/releases.json`` with the 1.5.0 entry replaced in place or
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

VERSION = '1.5.0'
CAMPAIGN_PAGE = 'v1.5.0-qualification'
CAMPAIGN = REPO / 'results/v1.5.0-qualification'
ANALYSIS = CAMPAIGN / 'analysis'
RELEASES = REPO / 'docs/data/releases.json'
#: The candidate (attempt 3) and the candidate of attempt 1, whose windows 1 and 2 are carried (A16).
CANDIDATE_SHA = '5a2d7fd7478a2f15f7abeb181abbe3b54f585344'
A1_SHA = 'f361762477f2db1a4e1d167a0395be7e3e86b9e9'
#: Commit of tag v1.4.0 (the tag object is 50e71722), as the 1.4.0 entry names v1.3.0 by its commit.
REFERENCE_SHA = 'b9f8bb60f3d48b9fe734490b0ae6ec1feca9e429'
#: Squash commit on main that published the report, the decision record and the analyses (#103).
PUBLISHED = 'cf8add132f7b7915f9f7b0a1f53bdb2d0a581217'
TREE = 'https://github.com/knotrel/knotrel-benchmarks/tree'
ANALYSIS_URL = f'{TREE}/{PUBLISHED}/results/v1.5.0-qualification/analysis'
CAMPAIGN_URL = f'{TREE}/{PUBLISHED}/results/v1.5.0-qualification'
DECISION_URL = 'https://github.com/knotrel/knotrel/issues/189#issuecomment-7551199766'
#: The closest term of the site's closed set (docs/SITE.md) for "complete, with one declared exception".
DECISION = 'accepted with exceptions'
ENVIRONMENT = ('Apple M3 (8 cores), 16 GB, internal SSD, macOS, toolchain 1.100.0; server, load generator, '
               'PostgreSQL (window 2, Docker) and etcd (window 3) on the same machine; no host restart before the '
               'windows (deviation A2, approved with the plan); 461.31 MB of swap in use before window 1 and '
               'unchanged, 0 swap-outs in every campaign window, swap-ins reported (amendment A15, accepted as a '
               'documented exception); the paired Q3 window is NONCONFORMING under A15')
BASELINE_POLICY = ('Measured against v1.4.0 (b9f8bb6), the latest release at campaign freeze, built from source and '
                   'measured again alongside the candidate. Paired regression checks V1, V2, G, M1F and D-reg '
                   'against v1.4.0; paired option cost within the candidate for C1a (cluster mode on against off); '
                   'absolute criteria Q1-Q4 on the candidate and Q5 against v1.4.0 in the same session. No core '
                   'cells (K, KL): knotrel-core, its dependencies and the toolchain are unchanged (exclusion E1). '
                   'The storage gates (D3, D-reclaim, B, P1) and the cluster checks (C1b, C1c, C2, C3, C4) are '
                   'correctness gates with descriptive figures and stay in the campaign report.')
NOTE = ('Qualification complete with one declared exception (maintainer, 2026-12-09): Q3, feeder catch-up under '
        'query load, is accepted as a declared exception for v1.5.0 and its official verdict stays FAIL (47.3 % of '
        'the unloaded rate kept at 16 query clients, target 50 %); "accepted with exceptions" is the closest term of '
        'the site\'s closed set. Two candidates. Windows 1 and 2 ran in attempt 1 on f361762 (2026-12-08): every '
        'single-node row (V1, V2, G, M1F, Q, D-reg) was measured there and is carried to the candidate 5a2d7fd under '
        'amendment A16: f361762..5a2d7fd changes only server code that runs in cluster mode (knotrel #350 and #351), '
        'and the single-node arm of C1a on 5a2d7fd agrees with f361762 within 4 % (-1.5 %, +1.9 %, -1.2 %, '
        '+3.9 %). Window 3 ran in attempt 3 on 5a2d7fd (2026-12-09): the C1a rows, marked [attempt 3, 5a2d7fd]. '
        'Each row names its candidate (measured_on), its collection and its analysis. The paired Q3 window '
        '(2026-12-09, 12 ABBA pairs, v1.4.0 and 5a2d7fd in one session, pre-registered) is diagnostic evidence, '
        'category disclosure: -1.0 % events/s [-10.1, +12.7] at 16 clients, with 53.6 % of the unloaded rate kept '
        'by both versions, and -5.8 % [-13.5, +1.8] at 64, both INCONCLUSIVE; the window is NONCONFORMING under A15 '
        '(2 268 swap-outs, 37.2 MB), so its classes are shown as measured and decide nothing. The 61.4 % that v1.4.0 '
        'kept at 16 clients comes from the v1.4.0 qualification (2026-12-04, be53ba3) and is not a paired '
        'comparison. Every class is shown as measured; the maintainer\'s decisions of 2026-12-09 are recorded next '
        'to the classes. Not on this page: the storage gates (D-reg, D3, D-reclaim, B, P1: no gate failed, 0 wrong of '
        '199 939 oracle pairs) and D-reg log bytes per batch (descriptive); the cluster checks C1b, C1c, C2, C3 and '
        'C4 (57 PASS, 8 NON-PASS, all of them the C2 write pause, recorded as expected: ownership passed in 41-88 ms '
        'at 10^5 nodes, and a writer waits the 5 s of Retry-After before it retries; 1 000 empty graphs use 39.7 MiB '
        'against 881.5 MiB in v1.4.0); all are in the campaign report. The release commit is knotrel 0eba04d '
        '(knotrel#366, #367): against 5a2d7fd it changes only tests (knotrel #359), version numbers, documentation and '
        'the files the knotrel-cluster package includes.')
HIGHER = ' (higher-is-better metric: analyzed as ln(reference/candidate), shown as candidate/reference)'
WITHIN = '; the reference is an arm within the candidate build (cluster mode off), not v1.4.0'
#: Reference of each paired block in the cf5 analyses, as the analyzer records it.
W1_BLOCKS = {
    'V2': ('v1.4.0',),
    'G': ('v1.4.0, created standalone graph, /v1/graphs/{id}/batch',
          'v1.4.0, created source_managed graph, /v1/graphs/{id}/batch and feeder routes'),
    'M1F': ('v1.4.0, KNOTREL_MEMORY_BUDGET=8 GiB, default graph of a source-managed server',),
}
W3_BLOCKS = {
    'C1a': ('candidate, cluster mode off, same data directory settings and KNOTREL_STORAGE_FORMAT_UPGRADE=true, '
            'created durable graph, /v1/graphs/{id}/batch',),
}
ON_A1 = ('measured on f361762 (attempt 1), carried to 5a2d7fd under A16: f361762..5a2d7fd changes only server code '
         'that runs in cluster mode')
ON_A3 = 'measured on 5a2d7fd (attempt 3)'
ON_PAIR = 'measured on 5a2d7fd and v1.4.0 in one session (paired Q3 window)'
A3_TAG = ' [attempt 3, 5a2d7fd]'
PAIR_LABEL = 'NONCONFORMING — diagnostic only: '
PAIR_TAG = ' [paired Q3 window, 5a2d7fd, NONCONFORMING under A15]'
DECIDED = 'Maintainer decision 2026-12-09 (knotrel#189): '
DISCLOSED = DECIDED + 'disposition confirmed, accepted with disclosure; '

V1_CORE = 'core_'
V1_DISPOSITIONS = {
    'http_standalone_batch_b1_compact_bfs': DISCLOSED + ('UNRESOLVED kept, as in v1.3.0 and v1.4.0: primary '
                                                         'window_duration_ns PASS, +3.6 % [-6.2, +8.9]; request p99 '
                                                         'INCONCLUSIVE, +29.1 % [-40.4, +73.1]; the p99 interval at '
                                                         'batch size 1 is too wide to decide'),
    'http_lifecycle_compact_bfs_small': DISCLOSED + ('INCONCLUSIVE_DISCLOSED kept, as in v1.3.0 and v1.4.0: '
                                                     'time_to_ready_ms -5.9 % [-17.0, +23.2]'),
}
Q3_EXCEPTION = (DECIDED + 'declared exception for v1.5.0; the official verdict stays FAIL: the feeder kept 47.3 % of '
                'its unloaded rate at 16 query clients, under the 50 % target (median of 3 observations: 84 630, '
                '85 019 and 143 640 events/s; 42.8 % at 64 clients, target 25 %, met). Under this load the '
                'feeder can fall below half of its own rate; KNOTREL_MAX_CONCURRENT_QUERIES bounds query '
                'concurrency (66.1 % with 4 in the v1.4.0 qualification). The 61.4 % for v1.4.0 comes from the v1.4.0 '
                'qualification (2026-12-04, be53ba3), not a paired comparison; the paired Q3 window is published '
                'as diagnostic evidence')
D_REG_DISPOSITION = (DISCLOSED + 'INCONCLUSIVE kept: cost -3.7 % [-9.8, +18.2] (threshold 10 %); the median favours '
                     'the candidate and only the upper end of the interval exceeds the threshold. The durable path '
                     'changed on purpose (#312: 16 MiB segments, reclamation after checkpoints). Ack p99 PASS')
PAIR_ROLE = ('diagnostic evidence, decides nothing: paired Q3 window authorized by the maintainer beyond the 4.0 h '
             'cap and pre-registered (Q3-PAIRED-PREREGISTRATION.md, c10b4af); NONCONFORMING under A15 ({outs} '
             'swap-outs, {mb:.1f} MB; swap used +{growth:.2f} MB), reported with no rerun; {on}')
PAIR_DISPOSITION = (DECIDED + 'the paired window is published as diagnostic evidence (NONCONFORMING under A15); '
                    'INCONCLUSIVE kept; the official Q3 verdict, from window 2, stays FAIL')
PAIR_CI = ('distribution-free interval for the median of 12 paired log ratios ln(reference/candidate): one-based '
           'order statistics [r(3), r(10)], coverage 96.14 %; not a 95 % interval; shown as the change in the '
           "candidate's events/s against v1.4.0")
D_REG_METRICS = {'ack_p99_ns': ('ack p99', 'ns', 'lower'), 'batches_per_s': ('batches/s', 'batches/s', 'higher')}

#: The v1.2.0 exporter's error, shared so that a refusal from a reused helper has one type.
ExportError = v120q.ExportError


def where(collection: str) -> Dict[str, str]:
    """The provenance fields of a row: the measured candidate (40-character SHA) and the collection."""
    return {'measured_on': A1_SHA if collection == 'attempt 1' else CANDIDATE_SHA, 'collection': collection}


def v1_rows(a: Dict[str, Any]) -> List[Dict[str, Any]]:
    try:
        rows = v100q.a_rows(a, ANALYSIS_URL)
    except v100q.ExportError as error:
        raise ExportError(str(error)) from error
    seen = set()
    for r in rows:
        cell = r['scenario'].removesuffix(' (supporting)')
        if cell.startswith(V1_CORE):
            r.update(category=v100q.DESCRIPTIVE,
                     role=f'decides nothing (exclusion E1: knotrel-core and the toolchain are unchanged); {ON_A1}')
        else:
            r['role'] = f'{r["role"]}; {ON_A1}'
        r.update(experiment='V1', **where('attempt 1'))
        if r['verdict'] != 'PASS':
            if cell not in V1_DISPOSITIONS:
                raise ExportError(f'{cell}: {r["verdict"]} with no recorded disposition')
            r['disposition'] = V1_DISPOSITIONS[cell]
            seen.add(cell)
    if seen != set(V1_DISPOSITIONS):
        raise ExportError(f'V1 dispositions without a matching non-PASS row: {set(V1_DISPOSITIONS) - seen}')
    return rows


def metric_row(key: str, block: str, metric: str, m: Dict[str, Any], collection: str,
               within: bool) -> Dict[str, Any]:
    """One classified paired metric with its interval."""
    if m.get('n') != 12 or 'interval_log' not in m:
        raise ExportError(f'{key} {metric}: not a 12-pair result with an interval')
    if m['class'] != 'PASS':
        raise ExportError(f'{key} {metric}: {m["class"]} without a recorded disposition')
    higher = metric == 'requests_per_s'
    lo, hi = m['interval_log']
    ci = [pct(-hi), pct(-lo)] if higher else [pct(lo), pct(hi)]
    method = v100q.CI_12 + (HIGHER if higher else '') + (WITHIN if within else '')
    on = ON_A3 if collection == 'attempt 3' else ON_A1
    scenario = key + (A3_TAG if collection == 'attempt 3' else '')
    return v100q.row(scenario, metric, v100q.unit_of(metric), 'higher' if higher else 'lower', m['cf_median'],
                     m['ref_median'], m['n'], m['class'], method, ANALYSIS_URL, ci, experiment=block,
                     role=f'deciding; {on}', **where(collection))


def paired(cf5: Dict[str, Any], blocks: Dict[str, Tuple[str, ...]], collection: str, within: bool,
           delegated: Tuple[str, ...] = ()) -> List[Dict[str, Any]]:
    if cf5.get('campaign_failed'):
        raise ExportError(f'the {collection} cf5 analysis reports a failed campaign')
    rows = []
    for key, cell in sorted(cf5['cells'].items()):
        block = cell.get('block')
        if block in delegated and cell.get('state') == 'DELEGATED_DONE':
            continue  # analyzed by its own analyzer (V1, Q)
        if block not in blocks:
            raise ExportError(f'{key}: unexpected block {block!r} in the {collection} cf5 analysis')
        if cell.get('state') != 'COMPLETE' or cell.get('reference') not in blocks[block]:
            raise ExportError(f'{key}: not a COMPLETE comparison against {blocks[block]}')
        for metric, m in sorted(cell['metrics'].items()):
            rows.append(metric_row(key, block, metric, m, collection, within))
    for block in blocks:
        if not any(r['experiment'] == block for r in rows):
            raise ExportError(f'no {block} cell in the {collection} cf5 analysis')
    return rows


def q_rows(q: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Q criteria of the default mode through the v1.2.0 builder; every criterion is deciding and Q5's
    reference is v1.4.0. Q3 must be the FAIL the maintainer declared an exception: C=16 under 50 %,
    C=64 at or above 25 %. Only the failing condition carries the exception."""
    if q.get('q_status') != 'COMPLETE':
        raise ExportError('Q evaluation is not COMPLETE')
    crit = q['criteria']['Q3']
    if q['Q3']['status'] != crit['status']:
        raise ExportError('Q3: evaluation summary and criterion disagree')
    q3 = {'status': crit['status'], 'c16_share': crit['ratio_c16'], 'c64_share': crit['ratio_c64'],
          'c16_pass': crit['ratio_c16'] >= 0.5, 'c64_pass': crit['ratio_c64'] >= 0.25}
    if (crit['status'], q3['c16_pass'], q3['c64_pass']) != ('FAIL', False, True):
        raise ExportError(f'Q3: {crit["status"]} (C=16 {q3["c16_pass"]}, C=64 {q3["c64_pass"]}) is not the outcome '
                          'the declared exception covers')
    if f"{100 * crit['ratio_c16']:.1f}" != '47.3':
        raise ExportError('Q3: the C=16 share is not the 47.3 % the declared exception names')
    roles = {f'Q/Q{i}': 'deciding' for i in range(1, 6)}

    def q3_disposition(mode: str, ok: bool, role: str) -> Dict[str, Any]:
        return {} if ok else {'disposition': Q3_EXCEPTION}

    try:
        rows = v120q.q_rows(q, 'Q', roles, q3, evidence=ANALYSIS_URL, reference='v1.4.0',
                            q3_disposition=q3_disposition)
    except v120q.ExportError as error:
        raise ExportError(str(error)) from error
    for r in rows:
        r.update(role=f'deciding; {ON_A1}', **where('attempt 1'))
    return rows


def d_reg_rows(storage: Dict[str, Any]) -> List[Dict[str, Any]]:
    """D-reg ack p99 and batches/s against v1.4.0. Higher-is-better metrics are analyzed as
    ln(reference/candidate), so their interval is converted to the candidate's change."""
    if storage.get('preparatory') or storage['gates']['overall'] != 'PASS':
        raise ExportError('the window 2 storage analysis is preparatory or a gate failed')
    d = storage['D-reg']
    if d.get('pairs_complete') != 12 or d.get('pairs_expected') != 12:
        raise ExportError('D-reg: not 12 complete pairs')
    if set(d['metrics']) - set(D_REG_METRICS) != {'log_bytes_per_batch'}:
        raise ExportError(f'D-reg: unexpected metrics {sorted(d["metrics"])}')
    if d['metrics']['log_bytes_per_batch']['class'] != 'DESCRIPTIVE':
        raise ExportError('D-reg log bytes per batch is not descriptive')
    rows = []
    for metric, (label, unit, direction) in D_REG_METRICS.items():
        m = d['metrics'][metric]
        if m['pairs'] != 12 or not math.isclose(m['interval_coverage'], 0.9614, abs_tol=1e-9):
            raise ExportError(f'D-reg {metric}: not a 12-pair interval')
        if (direction == 'higher') != (m['direction'] == 'higher_is_better'):
            raise ExportError(f'D-reg {metric}: unexpected direction {m["direction"]!r}')
        lo, hi = m['interval']
        higher = direction == 'higher'
        extra: Dict[str, Any] = {'experiment': 'D-reg', 'role': f'deciding; {ON_A1}', **where('attempt 1')}
        if m['class'] != 'PASS':
            if (metric, m['class']) != ('batches_per_s', 'INCONCLUSIVE'):
                raise ExportError(f'D-reg {metric}: {m["class"]} without a recorded disposition')
            extra['disposition'] = D_REG_DISPOSITION
        rows.append(v100q.row(f'D-reg durable batch writes ({label})', metric, unit, direction, m['cand_median'],
                              m['ref_median'], m['pairs'], m['class'], v100q.CI_12 + (HIGHER if higher else ''),
                              ANALYSIS_URL, [pct(-hi), pct(-lo)] if higher else [pct(lo), pct(hi)], **extra))
    return rows


def pair_rows(pair: Dict[str, Any], swap: Dict[str, Any]) -> List[Dict[str, Any]]:
    """The paired Q3 window: C=16 (primary), C=0 and C=64 (descriptive), category disclosure."""
    if pair.get('run_status') != 'COMPLETE' or len(pair['pairs']) != 12:
        raise ExportError('the paired Q3 window is not 12 complete pairs')
    if not swap.get('nonconforming') or swap['delta']['Swapouts'] != 2268:
        raise ExportError('the paired Q3 window swap record is not the NONCONFORMING one the decision names')
    role = PAIR_ROLE.format(outs=swap['delta']['Swapouts'],
                            mb=swap['delta']['Swapouts'] * swap['page_bytes'] / 1e6,
                            growth=swap['swap_used_growth_mb'], on=ON_PAIR)
    medians = {side: pair['versions'][side]['median_events_per_sec'] for side in ('candidate', 'reference')}
    kept = {side: pair['versions'][side]['q3_on_medians']['kept_c16'] for side in ('candidate', 'reference')}
    expected = {16: 'INCONCLUSIVE', 0: 'PASS', 64: 'INCONCLUSIVE'}
    rows = []
    for level, stats in ((16, pair['primary_c16']), (0, pair['descriptive']['c0']), (64, pair['descriptive']['c64'])):
        if stats['level'] != level or stats['complete_pairs'] != 12 or stats['class'] != expected[level]:
            raise ExportError(f'paired Q3 window C={level}: not the class the decision record names')
        lo, hi = stats['interval_log']
        ci = [pct(-hi), pct(-lo)]
        if not all(math.isclose(a, b, abs_tol=1e-9) for a, b in zip(ci, stats['interval_change_pct'])):
            raise ExportError(f'paired Q3 window C={level}: interval and its percentage disagree')
        label = 'primary' if level == 16 else 'descriptive'
        # The label states the median of the 12 paired changes, the statistic the decision record
        # publishes (-1.0 % at C=16); the change column shows the ratio of the two medians.
        scenario = (f'{PAIR_LABEL}Q3 L2 G100k C={level} ({label}), paired median change '
                    f'{stats["median_change_pct"]:+.1f} % [{ci[0]:+.1f}, {ci[1]:+.1f}]{PAIR_TAG}')
        level_role = role
        if level == 16:
            level_role += (f'; kept on the medians at C=16: {100 * kept["candidate"]:.1f} % (candidate), '
                           f'{100 * kept["reference"]:.1f} % (v1.4.0)')
        extra: Dict[str, Any] = {'experiment': 'Q3 paired window', 'role': level_role, **where('paired Q3 window')}
        if stats['class'] != 'PASS':
            extra['disposition'] = PAIR_DISPOSITION
        rows.append(v100q.row(scenario, 'events_per_sec (median)', 'events/s', 'higher',
                              medians['candidate'][str(level)], medians['reference'][str(level)], 12,
                              stats['class'], PAIR_CI, ANALYSIS_URL, ci, category=v100q.DISCLOSURE, **extra))
    return rows


def check_gates(w3_storage: Dict[str, Any], cluster: Dict[str, Any]) -> None:
    """The note says that no gate failed and that the 8 cluster NON-PASS are the C2 write pause."""
    if w3_storage.get('preparatory') or w3_storage['gates']['overall'] != 'PASS':
        raise ExportError('the window 3 storage analysis is preparatory or a gate failed')
    if cluster.get('preparatory') or cluster['decisive_failures']:
        raise ExportError('the window 3 cluster gates are preparatory or a decisive gate failed')
    if cluster['summary'] != {'PASS': 57, 'NON-PASS': 8}:
        raise ExportError(f'cluster checks {cluster["summary"]} are not the 57 PASS and 8 NON-PASS of the report')


def build(v1: Dict[str, Any], w1_cf5: Dict[str, Any], w3_cf5: Dict[str, Any], q: Dict[str, Any],
          w2_storage: Dict[str, Any], pair: Dict[str, Any], pair_swap: Dict[str, Any],
          w3_storage: Dict[str, Any], cluster: Dict[str, Any]) -> Dict[str, Any]:
    check_gates(w3_storage, cluster)
    rows = (v1_rows(v1) + paired(w1_cf5, W1_BLOCKS, 'attempt 1', False, delegated=('V1',))
            + paired(w3_cf5, W3_BLOCKS, 'attempt 3', True) + q_rows(q) + d_reg_rows(w2_storage)
            + pair_rows(pair, pair_swap))
    check_dispositions(rows)
    comparison = {'candidate_sha': CANDIDATE_SHA, 'reference_version': '1.4.0', 'reference_sha': REFERENCE_SHA,
                  'campaign_url': CAMPAIGN_URL, 'environment': ENVIRONMENT, 'results': rows}
    return {'version': VERSION, 'status': 'published', 'release_label': VERSION,
            'qualification_decision': DECISION, 'decision_url': DECISION_URL, 'qualification_note': NOTE,
            'baseline_policy': BASELINE_POLICY, 'comparisons': [comparison], 'schema_version': 2,
            'campaign_page': CAMPAIGN_PAGE}


def inputs() -> Tuple[Dict[str, Any], ...]:
    return (load(ANALYSIS / 'w1-v1-analysis.json'), load(ANALYSIS / 'w1-cf5-analysis.json'),
            load(ANALYSIS / 'w3-cf5-analysis.json'), load(ANALYSIS / 'w2-q-evaluation.json'),
            load(ANALYSIS / 'w2-storage-analysis.json'), load(ANALYSIS / 'q3pair-evaluation.json'),
            load(ANALYSIS / 'q3pair-swap-activity.json'), load(ANALYSIS / 'w3-storage-analysis.json'),
            load(ANALYSIS / 'w3-cluster-gates.json'))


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
