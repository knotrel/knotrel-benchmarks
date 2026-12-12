#!/usr/bin/env python3
"""Exports the v1.6.0 release entry of the benchmark site from the v1.6.0 qualification.

The v1.6.0 qualification against the published v1.5.0 (``results/v1.6.0-qualification``) measured
two candidates:

- **First candidate ``833d07a``**, windows 1-3. Its window 1 (V2) is the only one that counts for the
  release: amendment A2 transfers it to the final candidate, because ``833d07a..3968757`` changes only
  ``crates/knotrel-server/src/cluster/owners.rs`` (knotrel#376), which runs only in cluster mode, and
  the V2 servers are single-node. Its windows 2 (Q3P, NONCONFORMING) and 3 (C1b, before the fix) are
  historical evidence that decides nothing; they stay in the report and are not on the release page.
- **Final candidate ``3968757``**, windows 2 (Q3P) and 3 (C1b), measured again under A2.

The maintainer decided the dispositions on 2026-12-12 (``DECISION.md``, knotrel#190, knotrel#375):
Q3 is an official FAIL at 49.5 % (rule >= 50 % at 16 query clients) and the v1.5.0 Q3 exception
continues; the Q3P regression check at C=16 is INCONCLUSIVE; V2 transfers. The site schema allows one
comparison per reference version, so the entry has one comparison against v1.5.0 with
``candidate_sha`` ``3968757``. Every row says where it was measured (``measured_on``,
``collection``, ``evidence_url``, ``role``) and carries a tag in its scenario.

Rows, read only from the committed analyzer outputs; no class is recomputed or changed:

- **V2** (``analysis/w1-v2-analysis.json``): one row per classified metric, n = 12, against v1.5.0,
  measured on ``833d07a`` and transferred.
- **Q3, absolute rule** (``analysis/3968757/q3pair-evaluation.json``, the candidate's shares on the
  medians over the 12 pairs; PLAN section 4.2, rule 1): C=16 against 50 % and C=64 against 25 %,
  deciding. The failing C=16 condition carries the maintainer's disposition.
- **Q3P** (same file): the paired C=16 class (deciding, PLAN section 4.2, rule 2) and C=0, C=64
  (descriptive). The window's A15 conformity is read from ``analysis/3968757/q3pair-swap-activity.json``.

C1b has no site class (descriptive figures and correctness gates) and stays in the campaign report;
the note gives its figures, read from ``analysis/3968757/w3-c1b-summary.txt``, and the export refuses
if a C1b gate failed or if a figure of the note is not the one in the summary.

**Fail closed.** The export stops on a class unknown to the site schema, on an analysis that is not
the expected one (a block other than V2, a reference other than v1.5.0, a nonconforming window of
the final candidate, a Q3 or Q3P outcome other than the one the maintainer decided on, a failed C1b
gate), on a deciding non-PASS row without a disposition and on a disposition on a PASS row. The
whole dataset is validated with ``build_site.validate``.

Takes no arguments. Writes ``docs/data/releases.json`` with the 1.6.0 entry replaced in place or
added first; every other entry is kept unchanged. Run ``build_site.py`` afterwards.
"""

from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

SCRIPTS = Path(__file__).resolve().parent
REPO = SCRIPTS.parent
sys.path.insert(0, str(SCRIPTS))
import export_v100q_site as v100q  # noqa: E402
import export_v120q_release_site as v120q  # noqa: E402
from export_v120q_release_site import check_dispositions, load, merge, pct  # noqa: E402,F401

VERSION = '1.6.0'
CAMPAIGN_PAGE = 'v1.6.0-qualification'
CAMPAIGN = REPO / 'results/v1.6.0-qualification'
ANALYSIS = CAMPAIGN / 'analysis'
FINAL = ANALYSIS / '3968757'
RELEASES = REPO / 'docs/data/releases.json'
#: The final candidate (amendment A2) and the first candidate, whose window 1 (V2) transfers.
CANDIDATE_SHA = '39687577c729abc4a7ab6f9a7f7872671145661c'
FIRST_SHA = '833d07a597fddd173643fa2dd169458fc4909fab'
#: Commit of tag v1.5.0.
REFERENCE_SHA = '0eba04dc446c557c33fe46b329eb36a4614882a8'
#: Benchmarks commit holding the report, the decision record with the maintainer's dispositions and
#: the analyses.
PUBLISHED = '0c2d6da9b1fc2b9f1a026efaa2e3ee8cf60f563f'
TREE = 'https://github.com/knotrel/knotrel-benchmarks/tree'
BLOB = 'https://github.com/knotrel/knotrel-benchmarks/blob'
CAMPAIGN_URL = f'{TREE}/{PUBLISHED}/results/v1.6.0-qualification'
FIRST_URL = f'{CAMPAIGN_URL}/analysis'
FINAL_URL = f'{CAMPAIGN_URL}/analysis/3968757'
DECISION_URL = f'{BLOB}/{PUBLISHED}/results/v1.6.0-qualification/DECISION.md'
#: The closest term of the site's closed set (docs/SITE.md), as for 1.5.0.
DECISION = 'accepted with exceptions'
ENVIRONMENT = ('Apple M3 (8 cores), 16 GB, internal SSD, macOS, toolchain 1.100.0; server, load generators, '
               'PostgreSQL (window 2, Docker) and etcd (window 3) on the same machine. Window 1 (V2) ran on '
               '833d07a on 2026-12-11; windows 2 (Q3P) and 3 (C1b) ran on 3968757 on 2026-12-11 and 2026-12-12. '
               'All three windows that count are conforming under A15 (0 swap-outs, no growth of swap used): '
               '{w1}; {w2}; {w3}. The v1.5.0 reference server was rebuilt for the 3968757 campaign from the same '
               'commit, toolchain and flags, and the two builds differ (SHA-256 {ref1}... and {ref2}...), for a '
               'reason not explained; the reference results of windows 2 and 3 come from the second build')
BASELINE_POLICY = ('Measured against v1.5.0 (0eba04d), the latest release at campaign freeze, built from source and '
                   'measured again alongside the candidate, on the code paths that changed since v1.5.0 (scope from '
                   'the diff). Paired regression check V2 (default request and feeder paths) against v1.5.0; Q3, '
                   'the absolute rule on the feeder under query load, on the candidate, with the paired regression '
                   'check Q3P against v1.5.0 in the same window. No core, storage, G, M1F or V1 cells: their code '
                   'and dependencies are unchanged (exclusions E1-E3). C1b (cluster mode, the 421 answer) is '
                   'descriptive with correctness gates and stays in the campaign report.')
NOTE = ('Qualification complete with one continuing exception (maintainer, 2026-12-12, decision record): Q3, feeder '
        'catch-up under query load, is an official FAIL in a conforming window: the candidate kept {c16} % of its '
        'unloaded rate at 16 query clients (rule 50 %) and {c64} % at 64 (rule 25 %, met). The v1.5.0 Q3 exception '
        'continues for v1.6.0 and its verdict stays FAIL; "accepted with exceptions" is the closest term of the '
        'site\'s closed set. Only the default configuration was measured (KNOTREL_MAX_CONCURRENT_QUERIES unset); '
        'no other setting was measured on v1.6.0. The Q3P regression check against v1.5.0 at 16 clients is '
        'INCONCLUSIVE: {p16} % events/s [{p16lo}, {p16hi}] (median of 12 paired changes); in the same window '
        'v1.5.0 kept {r16} %. Two candidates. The V2 rows were measured on the first candidate 833d07a (window 1, '
        '2026-12-11) and are transferred to the final candidate 3968757 under amendment A2: 833d07a..3968757 '
        'changes only crates/knotrel-server/src/cluster/owners.rs (knotrel#376, cluster mode only), and the V2 '
        'servers are single-node. The Q3 and Q3P rows were measured again on 3968757. Each row names its '
        'candidate (measured_on), its collection and its analysis. Not on this page: C1b, measured again on '
        '3968757 (descriptive, single host, no network latency): a node that does not own the graph answered 421 '
        'at {a1} answers/s with 1 client against {a1ref} for v1.5.0, with etcd CPU per answer {e1} us against '
        '{e1ref} us, and at {a16} answers/s with 16 clients against {a16ref}, {e16} us against {e16ref} us. Finding F1 of 833d07a '
        '(throttled concurrent 421 answers) is resolved by knotrel#376. The C1b correctness gates passed, {gates} of '
        '{gates}. The other windows of 833d07a (Q3P NONCONFORMING under A15, so NOT MEASURED; C1b before the fix) '
        'are historical evidence and decide nothing. The two v1.5.0 reference builds have different SHA-256, '
        'unexplained (see the environment). All are in the campaign report. The release commit is knotrel 33ee0d6 (knotrel#375, #377): it equals 3968757 '
        'apart from documentation (report, "Transfer to the release commit").')
HIGHER = ' (higher-is-better metric: analyzed as ln(reference/candidate), shown as candidate/reference)'
#: The single paired block of window 1 and its reference, as the analyzer records it.
W1_BLOCKS = {'V2': ('v1.5.0',)}
ON_FIRST = ('measured on 833d07a (window 1), transferred to 3968757 under amendment A2: 833d07a..3968757 changes '
            'only crates/knotrel-server/src/cluster/owners.rs, which runs only in cluster mode, and the V2 servers '
            'are single-node')
ON_FINAL = 'measured again on 3968757 (window 2, 12 ABBA pairs against v1.5.0, conforming under A15)'
FIRST_TAG = ' [833d07a, transferred]'
FINAL_TAG = ' [3968757]'
COLLECTION_FIRST = 'window 1 of 833d07a, transferred'
COLLECTION_FINAL = 'window 2 of 3968757'
DECIDED = 'Maintainer decision 2026-12-12 (knotrel#190, decision record): '
Q3_FAIL = (DECIDED + 'official FAIL at {c16} % (rule 50 %), the result stays a FAIL; C=64 kept {c64} %, which meets '
           'its rule of 25 %. The v1.5.0 Q3 exception continues for v1.6.0; only a conforming PASS of the absolute '
           'rule closes it. Under 16 query clients the feeder can fall below half of its unloaded rate. Measured '
           'only in the default configuration, KNOTREL_MAX_CONCURRENT_QUERIES unset (backlog 100 000 changes, '
           'compact-bfs, 100 000-node graph, 60 s window, one host); no other value was measured on v1.6.0 and '
           'none is concluded. Pairs meeting the absolute rule: {cand_pairs} of 12 (candidate), {ref_pairs} of 12 '
           '(v1.5.0, which kept {r16} % at C=16 in the same window)')
Q3P_C16 = (DECIDED + 'INCONCLUSIVE kept and disclosed in the release notes; the query and feeder code is unchanged '
           'from 833d07a, whose nonconforming window gave +3.0 % [-11.8, +31.1]')
Q3P_C64 = DECIDED + 'INCONCLUSIVE, descriptive, reported'
Q3_RULE_CI = ('none: the absolute rule is evaluated on the medians over the 12 pairs of the window (PLAN section '
              '4.2, rule 1); no interval is defined for it')
Q3_RULE_REASON = 'the rule is evaluated on the medians over 12 pairs; no interval is defined for the shares'
PAIR_CI = ('distribution-free interval for the median of 12 paired log ratios ln(reference/candidate): one-based '
           'order statistics [r(3), r(10)], coverage 96.14 %; not a 95 % interval; shown as the change in the '
           "candidate's events/s against v1.5.0")
PAIR_ROLE = ('{role}; {on}; the change column is the ratio of the two medians over the pairs; the class and the '
             'interval are those of the median of the 12 paired changes, {median:+.1f} %, stated in the scenario')
#: Classes the decision record names for the final candidate's Q3P window (C=16 deciding, others descriptive).
PAIR_EXPECTED = {16: 'INCONCLUSIVE', 0: 'PASS', 64: 'INCONCLUSIVE'}
#: C1b configurations of the summary the note cites: (target-clients, version).
C1B_LINE = re.compile(r'^(n[12]-c\d+)\s+(candidate|v1\.5\.0)\s+n=(\d+)\s+ans/s (\d+)–(\d+) .*?etcdCPU/ans (\d+)–(\d+)us '
                      r'other=(\d+) 503=(\d+)$')
C1B_GATE_FILES = ('w3-c1b-1-candidate-gates.json', 'w3-c1b-2-v1.5.0-gates.json', 'w3-c1b-3-v1.5.0-gates.json',
                  'w3-c1b-4-candidate-gates.json')

#: The v1.2.0 exporter's error, shared so that a refusal from a reused helper has one type.
ExportError = v120q.ExportError


def one(value: float) -> str:
    """A percentage with one decimal, as the report writes it."""
    return f'{value:.1f}'


def signed(value: float) -> str:
    return f'{value:+.1f}'


def spaced(n: int) -> str:
    """Thousands separated by a space, as in the report."""
    return f'{n:,}'.replace(',', ' ')


def span(lo: int, hi: int, thousands: bool = True) -> str:
    fmt = spaced if thousands else str
    return fmt(lo) if lo == hi else f'{fmt(lo)}-{fmt(hi)}'


def conforming(swap: Dict[str, Any], what: str) -> str:
    """The A15 record of a window that counts; refuses a nonconforming one."""
    if swap.get('nonconforming') or swap['delta']['Swapouts'] != 0 or swap['swap_used_growth_mb'] > 0:
        raise ExportError(f'{what}: the window is not conforming under A15')
    kib = swap['delta']['Swapins'] * swap['page_bytes'] // 1024
    return f'{what} {swap["delta"]["Swapins"]} swap-ins ({kib} KiB), swap used {swap["swap_used_growth_mb"]:+.1f} MB'


def ref_server(path: Path) -> str:
    for line in path.read_text().splitlines():
        digest, name = line.split()
        if name == 'targets/ref-server/release/knotrel-server':
            return digest
    raise ExportError(f'{path}: no v1.5.0 reference server')


def v2_rows(cf5: Dict[str, Any]) -> List[Dict[str, Any]]:
    """V2 against v1.5.0, n = 12, measured on 833d07a and transferred under A2."""
    if cf5.get('campaign_failed'):
        raise ExportError('the window 1 analysis reports a failed campaign')
    rows = []
    for key, cell in sorted(cf5['cells'].items()):
        block = cell.get('block')
        if block not in W1_BLOCKS:
            raise ExportError(f'{key}: unexpected block {block!r} in the window 1 analysis')
        if cell.get('state') != 'COMPLETE' or cell.get('reference') not in W1_BLOCKS[block]:
            raise ExportError(f'{key}: not a COMPLETE comparison against {W1_BLOCKS[block]}')
        for metric, m in sorted(cell['metrics'].items()):
            if m.get('n') != 12 or 'interval_log' not in m:
                raise ExportError(f'{key} {metric}: not a 12-pair result with an interval')
            if m['class'] != 'PASS':
                raise ExportError(f'{key} {metric}: {m["class"]} without a recorded disposition')
            higher = metric == 'requests_per_s'
            lo, hi = m['interval_log']
            ci = [pct(-hi), pct(-lo)] if higher else [pct(lo), pct(hi)]
            rows.append(v100q.row(key + FIRST_TAG, metric, v100q.unit_of(metric), 'higher' if higher else 'lower',
                                  m['cf_median'], m['ref_median'], m['n'], m['class'],
                                  v100q.CI_12 + (HIGHER if higher else ''), FIRST_URL, ci, experiment=block,
                                  role=f'deciding; {ON_FIRST}', measured_on=FIRST_SHA,
                                  collection=COLLECTION_FIRST))
    if len(rows) != 12:
        raise ExportError(f'V2: {len(rows)} metrics, not the 12 of the report')
    return rows


def q3_figures(pair: Dict[str, Any]) -> Dict[str, Any]:
    """The Q3 and Q3P figures the decision record names, read from the evaluation; refuses any other outcome."""
    if pair.get('run_status') != 'COMPLETE' or len(pair['pairs']) != 12:
        raise ExportError('the Q3P window of 3968757 is not 12 complete pairs')
    cand, ref = pair['versions']['candidate'], pair['versions']['reference']
    c16, c64 = cand['q3_on_medians']['kept_c16'], cand['q3_on_medians']['kept_c64']
    if (cand['q3_on_medians']['pass'], c16 >= 0.5, c64 >= 0.25) != (False, False, True):
        raise ExportError('Q3: not the FAIL at C=16 with C=64 met that the decision record names')
    stats = pair['primary_c16']
    lo, hi = stats['interval_log']
    ci = [pct(-hi), pct(-lo)]
    figures = {'c16': one(100 * c16), 'c64': one(100 * c64), 'r16': one(100 * ref['q3_on_medians']['kept_c16']),
               'p16': signed(stats['median_change_pct']), 'p16lo': signed(ci[0]), 'p16hi': signed(ci[1]),
               'cand_pairs': cand['q3_pass_pairs'], 'ref_pairs': ref['q3_pass_pairs']}
    named = {'c16': '49.5', 'c64': '44.0', 'r16': '56.5', 'p16': '-3.7', 'p16lo': '-13.6', 'p16hi': '+2.3'}
    for key, value in named.items():
        if figures[key] != value:
            raise ExportError(f'Q3: {key} is {figures[key]}, not the {value} the decision record names')
    return figures


def q3_rule_rows(pair: Dict[str, Any], figures: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Q3's absolute rule on the candidate: the shares on the medians against their thresholds."""
    shares = pair['versions']['candidate']['q3_on_medians']
    rows = []
    for level, key, threshold in ((16, 'kept_c16', 0.5), (64, 'kept_c64', 0.25)):
        share = shares[key]
        verdict = 'PASS' if share >= threshold else 'FAIL'
        extra: Dict[str, Any] = {'experiment': 'Q3', 'criterion': 'Q3', 'role': f'deciding; {ON_FINAL}',
                                 'reference_kind': 'threshold', 'criterion_verdict': 'FAIL',
                                 'measured_on': CANDIDATE_SHA, 'collection': COLLECTION_FINAL}
        if verdict != 'PASS':
            extra['disposition'] = Q3_FAIL.format(**figures)
        rows.append(v100q.row(f'Q3 (default configuration) L2 G100k C={level} over C=0 (reference = threshold)'
                              + FINAL_TAG, 'catch-up rate ratio (on the medians of 12 pairs)', 'ratio', 'higher',
                              share, threshold, 12, verdict, Q3_RULE_CI, FINAL_URL, None, Q3_RULE_REASON, **extra))
    return rows


def q3p_rows(pair: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Q3P against v1.5.0: C=16 deciding (regression check), C=0 and C=64 descriptive."""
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
                    f'[{signed(ci[0])}, {signed(ci[1])}]{FINAL_TAG}')
        extra: Dict[str, Any] = {
            'experiment': 'Q3P',
            'role': PAIR_ROLE.format(role='deciding' if primary else 'descriptive, decides nothing', on=ON_FINAL,
                                     median=stats['median_change_pct']),
            'measured_on': CANDIDATE_SHA, 'collection': COLLECTION_FINAL}
        if stats['class'] != 'PASS':
            extra['disposition'] = Q3P_C16 if primary else Q3P_C64
        rows.append(v100q.row(scenario, 'events_per_sec (median)', 'events/s', 'higher',
                              medians['candidate'][str(level)], medians['reference'][str(level)], 12,
                              stats['class'], PAIR_CI, FINAL_URL, ci,
                              category=v100q.DECISIVE if primary else v100q.DESCRIPTIVE, **extra))
    return rows


def c1b_figures(summary: str, gates: List[Dict[str, Any]]) -> Dict[str, Any]:
    """The C1b figures of the note, read from the summary; refuses a failed gate or a stray answer."""
    for g in gates:
        if g.get('preparatory') or g['decisive_failures'] or g['non_pass'] or set(g['summary']) != {'PASS'}:
            raise ExportError('a C1b gate failed or is preparatory')
    passed = sum(g['summary']['PASS'] for g in gates)
    lines = {}
    for line in summary.splitlines():
        match = C1B_LINE.match(line.strip())
        if not match:
            raise ExportError(f'unexpected C1b summary line {line!r}')
        config, version, n, a_lo, a_hi, e_lo, e_hi, other, n503 = match.groups()
        if int(n) != 6 or int(other) or int(n503):
            raise ExportError(f'C1b {config} {version}: not 6 clean observations')
        lines[(config, version)] = (int(a_lo), int(a_hi), int(e_lo), int(e_hi))
    if len(lines) != 8:
        raise ExportError('C1b: not the 8 configurations of the report')

    def ans(config: str, version: str) -> str:
        lo, hi, _, _ = lines[(config, version)]
        return span(lo, hi)

    def cpu(config: str, version: str) -> str:
        _, _, lo, hi = lines[(config, version)]
        return span(lo, hi, thousands=False)

    return {'a1': ans('n2-c1', 'candidate'), 'a1ref': ans('n2-c1', 'v1.5.0'),
            'e1': cpu('n2-c1', 'candidate'), 'e1ref': cpu('n2-c1', 'v1.5.0'),
            'a16': ans('n2-c16', 'candidate'), 'a16ref': ans('n2-c16', 'v1.5.0'),
            'e16': cpu('n2-c16', 'candidate'), 'e16ref': cpu('n2-c16', 'v1.5.0'), 'gates': passed}


def build(w1: Dict[str, Any], w1_swap: Dict[str, Any], pair: Dict[str, Any], pair_swap: Dict[str, Any],
          w3_swap: Dict[str, Any], c1b_summary: str, c1b_gates: List[Dict[str, Any]], ref_first: str,
          ref_final: str) -> Dict[str, Any]:
    windows = {'w1': conforming(w1_swap, 'window 1 (833d07a)'), 'w2': conforming(pair_swap, 'window 2 (3968757)'),
               'w3': conforming(w3_swap, 'window 3 (3968757)')}
    if ref_first == ref_final:
        raise ExportError('the two v1.5.0 reference builds are identical; the note says they differ')
    figures = q3_figures(pair)
    c1b = c1b_figures(c1b_summary, c1b_gates)
    if c1b['gates'] != 48:
        raise ExportError(f'C1b: {c1b["gates"]} gates, not the 48 of the report')
    rows = v2_rows(w1) + q3_rule_rows(pair, figures) + q3p_rows(pair)
    check_dispositions(rows)
    comparison = {'candidate_sha': CANDIDATE_SHA, 'reference_version': '1.5.0', 'reference_sha': REFERENCE_SHA,
                  'campaign_url': CAMPAIGN_URL,
                  'environment': ENVIRONMENT.format(ref1=ref_first[:12], ref2=ref_final[:12], **windows),
                  'results': rows}
    return {'version': VERSION, 'status': 'published', 'release_label': VERSION,
            'qualification_decision': DECISION, 'decision_url': DECISION_URL,
            'qualification_note': NOTE.format(**figures, **c1b), 'baseline_policy': BASELINE_POLICY,
            'comparisons': [comparison], 'schema_version': 2, 'campaign_page': CAMPAIGN_PAGE}


def inputs() -> Tuple[Any, ...]:
    return (load(ANALYSIS / 'w1-v2-analysis.json'), load(ANALYSIS / 'w1-swap-activity.json'),
            load(FINAL / 'q3pair-evaluation.json'), load(FINAL / 'q3pair-swap-activity.json'),
            load(FINAL / 'w3-swap-activity.json'), (FINAL / 'w3-c1b-summary.txt').read_text(),
            [load(FINAL / name) for name in C1B_GATE_FILES], ref_server(ANALYSIS / 'binaries-sha256.txt'),
            ref_server(FINAL / 'binaries-sha256.txt'))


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
