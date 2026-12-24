"""Check publication integrity without running performance workloads."""
import copy
import importlib.util
import html
import json
import re
from html.parser import HTMLParser
from pathlib import Path
import unittest

SPEC = importlib.util.spec_from_file_location('build_site', Path(__file__).parents[1] / 'build_site.py')
site = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(site)


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.paths = []

    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key in ('href', 'src') and not value.startswith(('https://', '#')):
                self.paths.append(value)


# Schema 1 tests start from a fixed planned 1.0.0 entry, not from the live
# docs/data/releases.json, so publishing results does not change what they test.
PLANNED = {'schema_version': 1, 'releases': [{
    'version': '1.0.0', 'status': 'planned',
    'baseline_policy': 'Latest released 0.9.x patch at campaign freeze, frozen as the reference.',
    'comparisons': []}]}


class SiteTests(unittest.TestCase):
    def setUp(self):
        self.live = json.loads((site.DOCS / 'data/releases.json').read_text())
        self.data = copy.deepcopy(PLANNED)

    def published(self):
        row = dict(scenario='test-only', metric='latency', unit='ms', direction='lower',
                   candidate=11, reference=10, delta_pct=10, runs=12,
                   verdict='REGRESSION', ci_method='paired bootstrap over processes',
                   candidate_ci95=[10, 12], reference_ci95=[9, 11], delta_ci95=[5, 15],
                   evidence_url='https://example.org/test-only')
        comparison = dict(candidate_sha='a'*40, reference_sha='b'*40,
                          reference_version='0.9.0', environment='test fixture only',
                          campaign_url='https://example.org/test-only', results=[row])
        r = self.data['releases'][0]
        r.update(status='published', comparisons=[comparison])
        return comparison, row

    def test_links_and_generated_files(self):
        engines = json.loads((site.DOCS / 'data/engine-comparisons.json').read_text())
        campaigns = json.loads((site.DOCS / 'data/campaigns.json').read_text())
        external = json.loads((site.DOCS / 'data/external-comparisons.json').read_text())
        for name, output in site.generate(self.live, engines, campaigns, external).items():
            self.assertEqual((site.DOCS / name).read_text(), output)
            parser = Links()
            parser.feed(output)
            for link in parser.paths:
                self.assertTrue((site.DOCS / name).parent.joinpath(link).exists(), (name, link))

    def test_pending_has_no_verdict_or_fake_measurement(self):
        page = site.generate(self.data)['releases/1.0.0.html']
        self.assertIn('No measurements published yet', page)
        self.assertNotIn('<table>', page)

    def test_multiple_references_and_escaped_content(self):
        comparison, row = self.published()
        row['scenario'] = '<script>alert(1)</script>'
        second = copy.deepcopy(comparison)
        second['reference_version'] = '0.8.0'
        self.data['releases'][0]['comparisons'].append(second)
        page = site.generate(self.data)['releases/1.0.0.html']
        self.assertEqual(page.count('<table>'), 2)
        self.assertIn('&lt;script&gt;', page)
        self.assertNotIn('<script>alert', page)
        self.assertIn('REGRESSION', page)

    def test_reject_moving_reference(self):
        comparison, _ = self.published()
        comparison['reference_version'] = '0.9.x'
        with self.assertRaises(AssertionError):
            site.validate(self.data)

    def test_reject_inconsistent_delta(self):
        _, row = self.published()
        row['delta_pct'] = -10
        with self.assertRaises(AssertionError):
            site.validate(self.data)

    def test_missing_interval_requires_reason(self):
        _, row = self.published()
        row['delta_ci95'] = None
        with self.assertRaises(AssertionError):
            site.validate(self.data)
        row['ci_unavailable_reason'] = 'Insufficient independent observations'
        site.validate(self.data)

    def test_no_unreviewed_measurements_on_planned_page(self):
        self.published()
        self.data['releases'][0]['status'] = 'planned'
        with self.assertRaises(AssertionError):
            site.validate(self.data)


FIXTURE = Path(__file__).parent / 'fixtures' / 'site_all_outcomes.json'


class SchemaTwoTests(unittest.TestCase):
    """Schema 2: verdict, category and execution status as three separate fields."""

    def setUp(self):
        self.data = json.loads(FIXTURE.read_text())
        self.rows = self.data['releases'][0]['comparisons'][0]['results']

    def row(self, scenario):
        return next(r for r in self.rows if r['scenario'] == scenario)

    def rejects(self):
        with self.assertRaises((AssertionError, KeyError)):
            site.validate(self.data)

    def test_fixture_holds_every_outcome_and_is_valid(self):
        site.validate(self.data)
        self.assertEqual({r['verdict'] for r in self.rows}, set(site.VERDICTS) | {None})
        self.assertEqual({r['category'] for r in self.rows}, set(site.CATEGORIES))
        self.assertEqual({r['status'] for r in self.rows}, set(site.STATUSES))

    def test_every_verdict_accepted(self):
        for verdict in site.MEASURED_VERDICTS:
            with self.subTest(verdict):
                self.row('fixture-pass')['verdict'] = verdict
                site.validate(self.data)

    def test_unknown_verdict_rejected(self):
        for verdict in ('PASSED', 'pass', 'PASS(IMPROVED)', 'NOT RUN', '', 'IMPROVED'):
            with self.subTest(verdict):
                self.setUp()
                self.row('fixture-pass')['verdict'] = verdict
                self.rejects()
        self.setUp()
        del self.row('fixture-pass')['verdict']
        self.rejects()

    def test_category_and_status_enums_enforced(self):
        for key, value in (('category', 'deciding'), ('category', None), ('status', 'done'), ('status', 'NOT_RUN')):
            with self.subTest((key, value)):
                self.setUp()
                self.row('fixture-pass')[key] = value
                self.rejects()
        for key in ('category', 'status'):
            with self.subTest(missing=key):
                self.setUp()
                del self.row('fixture-pass')[key]
                self.rejects()

    def test_verdict_must_match_status(self):
        for scenario, verdict in (('fixture-pass', 'NOT_RUN'), ('fixture-pass', None), ('fixture-not-run', 'PASS'),
                                  ('fixture-not-run', None), ('fixture-nonconforming', 'PASS'),
                                  ('fixture-failed', 'PASS'), ('fixture-failed', 'NOT_RUN')):
            with self.subTest((scenario, verdict)):
                self.setUp()
                self.row(scenario)['verdict'] = verdict
                self.rejects()

    def test_not_run_requires_reason(self):
        for scenario in ('fixture-not-run', 'fixture-nonconforming', 'fixture-failed'):
            for reason in (None, '', '   '):
                with self.subTest((scenario, reason)):
                    self.setUp()
                    self.row(scenario)['status_reason'] = reason
                    self.rejects()
            with self.subTest((scenario, 'absent')):
                self.setUp()
                del self.row(scenario)['status_reason']
                self.rejects()

    def test_not_run_with_values_rejected(self):
        values = {'candidate': 1, 'reference': 1, 'delta_pct': 0.0, 'delta_ci95': [-1, 1],
                  'candidate_ci95': [0, 2], 'reference_ci95': [0, 2], 'runs': 3}
        for scenario in ('fixture-not-run', 'fixture-nonconforming', 'fixture-failed'):
            for key, value in values.items():
                with self.subTest((scenario, key)):
                    self.setUp()
                    self.row(scenario)[key] = value
                    self.rejects()
        self.setUp()
        self.row('fixture-not-run').update(candidate=None, reference=None, delta_pct=None, delta_ci95=None)
        site.validate(self.data)  # null is the same as absent

    def test_rule_rows_carry_no_estimate(self):
        for key, value in (('delta_pct', 1.0), ('delta_ci95', [0, 1]), ('reference', -1), ('runs', 0)):
            with self.subTest(key):
                self.setUp()
                self.row('fixture-rule')[key] = value
                self.rejects()
        self.setUp()
        self.row('fixture-rule')['estimate_unavailable_reason'] = ' '
        self.rejects()
        self.setUp()
        self.row('fixture-rule').update(candidate=64, reference=0)  # zero reference needs its unit
        self.rejects()
        self.row('fixture-rule')['unit'] = 'bytes'
        site.validate(self.data)

    def test_completed_rows_keep_schema_one_rules(self):
        for key, value in (('delta_pct', 50.0), ('runs', True), ('reference', 0), ('ci_method', '')):
            with self.subTest(key):
                self.setUp()
                self.row('fixture-pass')[key] = value
                self.rejects()

    def test_release_schema_versions(self):
        self.data['schema_version'] = 1
        self.rejects()  # a release cannot be newer than the dataset
        self.setUp()
        self.data['releases'][0]['schema_version'] = 3
        self.rejects()
        self.setUp()
        self.data['schema_version'] = 3
        self.rejects()

    def test_old_entries_still_valid(self):
        old = json.loads((site.DOCS / 'data/releases.json').read_text())
        campaign_ids = site.validate_campaigns(json.loads((site.DOCS / 'data/campaigns.json').read_text()))
        site.validate(old, campaign_ids)
        legacy = dict(scenario='legacy', metric='latency', unit='ms', direction='lower', candidate=11, reference=10,
                      delta_pct=10, runs=12, verdict='REGRESSION', ci_method='paired bootstrap',
                      candidate_ci95=[10, 12], reference_ci95=[9, 11], delta_ci95=[5, 15],
                      evidence_url='https://example.org/legacy')
        entry = dict(version='0.9.0', status='published', baseline_policy='legacy entry',
                     comparisons=[dict(candidate_sha='c'*40, reference_sha='d'*40, reference_version='0.8.0',
                                       environment='legacy', campaign_url='https://example.org/legacy',
                                       results=[legacy])])
        for version in (1, 2):  # unchanged in a schema 1 file and inside a schema 2 file
            with self.subTest(version):
                data = {'schema_version': version, 'releases': [copy.deepcopy(entry)]}
                site.validate(data)
                page = site.generate(data)['releases/0.9.0.html']
                self.assertIn('>REGRESSION<', page)
                self.assertIn('>decisive<', page)  # documented schema 1 defaults
                self.assertIn('>completed<', page)
                self.assertIn('95% CI', page)
        bad = copy.deepcopy(entry)
        bad['comparisons'][0]['results'][0]['verdict'] = 'UNRESOLVED'  # schema 1 keeps its six verdicts
        with self.assertRaises(AssertionError):
            site.validate({'schema_version': 2, 'releases': [bad]})

    def test_rendering_shows_each_outcome_unchanged(self):
        outputs = site.generate(self.data)
        page = outputs['releases/1.0.0.html']
        body = page.split('<tbody>', 1)[1].split('</tbody>', 1)[0]
        trs = re.findall(r'<tr>(.*?)</tr>', body)
        self.assertEqual(len(trs), len(self.rows))
        for tr, row in zip(trs, self.rows):
            with self.subTest(row['scenario']):
                cells = re.findall(r'<td[^>]*>(.*?)</td>', tr)
                text = [html.unescape(re.sub(r'<[^>]+>', '', c)) for c in cells]
                self.assertEqual(text[0], row['scenario'])
                self.assertEqual(text[3], 'No verdict' if row['verdict'] is None else row['verdict'])
                self.assertEqual(text[4], row['category'])
                self.assertEqual(text[5], row['status'].replace('_', ' '))
                if row['status'] == 'completed':
                    self.assertEqual(len(cells), len(site.COLUMNS))
                    self.assertNotIn('No measurements', tr)
                else:
                    self.assertIn(f'colspan="{len(site.MEASURE_COLUMNS)}"', tr)
                    self.assertIn(html.escape(row['status_reason']), tr)
                    measure = text[6]
                    self.assertTrue(measure.startswith('No measurements.'))
                    self.assertFalse(re.search(r'\d', measure.replace(row['status_reason'], '')))
                    self.assertFalse(re.search(r'\d', ''.join(text[:6] + text[7:-1]).replace(row['scenario'], '')))
                    self.assertNotIn(row['scenario'], page.split('interval-plots', 1)[-1])
        self.assertIn('class="verdict tone-ok verdict-pass-improved">PASS (IMPROVED)<', page)
        self.assertIn('class="verdict tone-none verdict-not-run">NOT_RUN<', page)
        self.assertIn('class="verdict tone-none verdict-no-verdict">No verdict<', page)
        self.assertIn('fixture: a rule, no single estimate', page)
        self.assertIn('Reading the tables', page)
        self.assertNotIn('95% CI', page)  # schema 2 intervals carry their own coverage in ci_method
        for name, output in outputs.items():
            parser = Links()
            parser.feed(output)
            for link in parser.paths:
                self.assertTrue((site.DOCS / name).parent.joinpath(link).exists(), (name, link))

    def test_json_keeps_each_verdict_text(self):
        site.generate(self.data)
        dumped = json.dumps(self.data)
        for verdict in site.VERDICTS:
            self.assertIn(json.dumps(verdict), dumped)
        self.assertEqual(json.loads(FIXTURE.read_text()), self.data)  # rendering never rewrites the data

    def release(self):
        return self.data['releases'][0]

    def test_published_schema_two_release_requires_its_decision(self):
        for key in ('release_label', 'qualification_decision', 'decision_url'):
            with self.subTest(missing=key):
                self.setUp()
                del self.release()[key]
                self.rejects()
        for key, value in (('release_label', '1.0.1-rc.1'), ('release_label', '1.0'), ('release_label', 'v1.0.0-rc.1'),
                           ('qualification_decision', 'all gates PASS'), ('qualification_decision', 'accepted with exception'),
                           ('decision_url', 'http://example.invalid/DECISION.md'), ('decision_url', '')):
            with self.subTest(**{key: value}):
                self.setUp()
                self.release()[key] = value
                self.rejects()
        for decision in site.DECISIONS:
            with self.subTest(decision=decision):
                self.setUp()
                self.release()['qualification_decision'] = decision
                site.validate(self.data)

    def test_release_candidate_is_labelled_prerelease_with_its_decision(self):
        outputs = site.generate(self.data)
        page, index = outputs['releases/1.0.0.html'], outputs['index.html']
        self.assertIn('<h1>Knotrel 1.0.0-rc.1</h1>', page)
        self.assertIn('RELEASE REPORT / published / PRERELEASE', page)
        self.assertIn('a release candidate (prerelease), not a stable release', page)
        self.assertIn('<strong>accepted with exceptions</strong>', page)
        self.assertIn('href="https://example.invalid/DECISION.md"', page)
        for name in ('index.html', 'releases.html'):
            self.assertIn('<span class="badge">prerelease</span>', outputs[name])
            self.assertIn('qualification accepted with exceptions', outputs[name])
            self.assertIn('v1.0.0-rc.1', outputs[name])
            self.assertNotIn('<h3>v1.0.0 <span>', outputs[name])
        self.assertIn('Explore the 1.0.0-rc.1 results', index)
        self.assertNotIn('all gates PASS', page)

    def test_stable_release_is_not_labelled_prerelease(self):
        self.release()['release_label'] = '1.0.0'
        outputs = site.generate(self.data)
        self.assertIn('a stable release', outputs['releases/1.0.0.html'])
        self.assertNotIn('PRERELEASE', outputs['releases/1.0.0.html'])
        self.assertNotIn('<span class="badge">prerelease</span>', outputs['releases.html'])


if __name__ == '__main__':
    unittest.main()


class ExternalComparisonTests(unittest.TestCase):
    """The External comparisons section: separate from releases, protocol links pinned, no result before a report."""

    def setUp(self):
        self.releases = copy.deepcopy(PLANNED)
        self.external = json.loads((site.DOCS / 'data/external-comparisons.json').read_text())
        self.c = self.external['campaigns'][0]

    def pages(self, external=None):
        return site.generate(self.releases, None, None, external or self.external)

    def planned(self):
        """The campaign as it was before its report: no results, a reason instead."""
        external = copy.deepcopy(self.external)
        c = external['campaigns'][0]
        c['status'] = 'collecting'
        c.pop('results', None)
        c.pop('paper', None)
        c['no_results'] = 'Formal measurements are running; no value is shown before the report.'
        return external

    def test_section_pages_and_no_results_before_the_report(self):
        pages = self.pages(self.planned())
        index = pages['competitors.html']
        self.assertIn(f'external/{self.c["id"]}.html', index)
        self.assertIn('These pages do not compare Knotrel releases', index)
        self.assertIn('No measurements published.', index)
        overview = pages[f'external/{self.c["id"]}.html']
        self.assertIn('NOT A RELEASE COMPARISON', overview)
        self.assertIn('No measurements published.', overview)
        self.assertIn(self.c['protocol'][0]['url'], overview)
        protocol = pages[f'external/{self.c["id"]}-protocol.html']
        self.assertIn('Protocol at a glance', protocol)
        self.assertIn('Neo4j or PostgreSQL is better', protocol)

    def test_reported_page_shows_both_directions_and_links_the_report(self):
        self.assertEqual(self.c['status'], 'reported')
        pages = self.pages()
        self.assertIn('Report published.', pages['competitors.html'])
        overview = pages[f'external/{self.c["id"]}.html']
        self.assertNotIn('No measurements published.', overview)
        self.assertIn('Where Knotrel is ahead', overview)
        self.assertIn('Where Neo4j or PostgreSQL is ahead', overview)
        r = self.c['results']
        for f in r['findings']:
            self.assertIn(site.esc(f['other_ahead']), overview)
            self.assertIn(site.esc(f['knotrel_ahead']), overview)
        self.assertIn(r['report']['url'], overview)
        self.assertIn(r['cells']['url'], overview)

    def test_paper_page_shows_both_directions_with_the_numbers_of_the_paper(self):
        pages = self.pages()
        name = f'{self.c["id"]}-paper.html'
        paper, p = pages[f'external/{name}'], self.c['paper']
        self.assertIn('Knotrel ahead', paper)
        self.assertIn('Another system ahead', paper)
        self.assertIn(p['disclosure'], paper)
        self.assertIn(f'https://doi.org/{p["data_doi"]}', paper)
        self.assertIn(f'href="{p["pdf"]}"', paper)
        self.assertNotRegex(paper, r'\{\w+\}', 'every number is filled in')
        self.assertNotIn('arxiv.org', paper)
        for h in p['highlights']:
            self.assertIn(site.esc(site.with_numbers(h['text'], site.paper_numbers(self.c['id']))), paper)
        self.assertIn(name, pages['competitors.html'])
        self.assertIn(name, pages['index.html'])
        self.assertIn(name, pages[f'external/{self.c["id"]}.html'])
        self.assertNotIn('no results are published', pages['index.html'])
        p['arxiv'] = '2612.01234'
        self.assertIn('https://arxiv.org/abs/2612.01234', self.pages()[f'external/{name}'])

    def test_paper_refusals(self):
        def one_direction(p): p['highlights'] = [h for h in p['highlights'] if h['side'] != 'other']
        def unknown_number(p): p['highlights'][0]['text'] = 'Median {notInThePaper} µs.'
        def typed_number(p): p['highlights'][0]['text'] = 'Median 1 µs.'
        def missing_pdf(p): p['pdf'] = 'missing.pdf'
        def no_disclosure(p): p['disclosure'] = ''
        for change in (one_direction, unknown_number, typed_number, missing_pdf, no_disclosure):
            with self.subTest(change.__name__):
                external = copy.deepcopy(self.external)
                change(external['campaigns'][0]['paper'])
                with self.assertRaises(AssertionError):
                    self.pages(external)

    def test_reported_page_puts_results_first_and_keeps_every_note_as_history(self):
        overview = self.pages()[f'external/{self.c["id"]}.html']
        results, cautions = overview.index('<h2>Results</h2>'), overview.index('Read with these cautions')
        history = overview.index('<details class="history">')
        self.assertLess(results, overview.index('<h2>Systems</h2>'))
        self.assertLess(cautions, overview.index('<h2>Systems</h2>'))
        self.assertLess(overview.index('<h2>Protocol documents</h2>'), history)
        self.assertNotIn('<h2>Summary</h2>', overview)
        tail = overview[history:]
        positions = [tail.index(f'<li>{site.esc(x)}</li>') for x in self.c['summary']]
        self.assertEqual(positions, sorted(positions), 'notes keep their order')
        self.assertIn('the linked report is canonical', overview)
        self.assertIn('<table class="wrap stack">', overview)
        self.assertIn('<td data-label="Where Neo4j or PostgreSQL is ahead">', overview)

    def test_refusals_of_a_reported_campaign(self):
        for mutate in (lambda c: c.pop('results'),
                       lambda c: c.update(no_results='none'),
                       lambda c: c['results']['findings'][0].update(other_ahead=''),
                       lambda c: c['results'].update(findings=[]),
                       lambda c: c['results'].update(cautions=[]),
                       lambda c: c['results']['report'].update(url='https://github.com/knotrel/knotrel-benchmarks/blob/main/R.md')):
            external = copy.deepcopy(self.external)
            mutate(external['campaigns'][0])
            with self.assertRaises((AssertionError, KeyError)):
                self.pages(external)

    def test_every_arm_is_in_one_durability_class_group(self):
        durability = {a['id']: a['durability'] for a in self.c['arms']}
        for g in self.c['groups']:
            self.assertEqual(len({durability[a] for a in g['arms']}), 1, g['id'])

    def test_refusals(self):
        for mutate in (lambda c: c.update(results={}),
                       lambda c: c.pop('no_results'),
                       lambda c: c['protocol'][0].update(url='https://github.com/knotrel/knotrel-benchmarks/blob/main/x.md'),
                       lambda c: c.update(status='done'),
                       lambda c: c['groups'][0]['arms'].append(next(a['id'] for a in c['arms']
                                                                    if a['durability'] != 'durable')),
                       lambda c: c['groups'].pop(),
                       lambda c: c['arms'][0].update(durability='mostly durable')):
            external = self.planned()
            mutate(external['campaigns'][0])
            with self.assertRaises((AssertionError, KeyError, StopIteration)):
                self.pages(external)

    def test_empty_section(self):
        page = site.generate(self.releases)['competitors.html']
        self.assertIn('No external comparison planned yet.', page)


class EngineComparisonTests(unittest.TestCase):
    """The CF5 engine page: one build, original classes, limitation and L2 non-PASS rows visible."""

    def setUp(self):
        self.releases = copy.deepcopy(PLANNED)
        self.engines = json.loads((site.DOCS / 'data/engine-comparisons.json').read_text())
        self.c = self.engines['comparisons'][0]

    def page(self):
        return site.generate(self.releases, self.engines)[f'engines/{self.c["id"]}.html']

    def test_page_names_the_comparison_kind_and_limitation(self):
        page = self.page()
        self.assertIn('ENGINE COMPARISON / ONE BUILD / NOT A RELEASE COMPARISON', page)
        self.assertIn('cluster-forest compared with compact-bfs, ETT, HDT', page)
        self.assertIn('Host swap activity not verifiable; results accepted by the maintainer with this limitation',
                      page)
        self.assertIn(self.c['report_url'], page)
        self.assertIn('compact-bfs stays the default engine', page)

    def test_lifecycle_fails_and_disclosures_are_listed_as_projections(self):
        page = self.page()
        rules = self.c['lifecycle_rules']
        self.assertEqual([(e['workload'], e['nodes'], e['projected_growth_30_pct']) for e in rules['c3_fail']],
                         [('reuse same', 1000, 20.2), ('toggle', 1000, 14.6)])
        self.assertIn('<strong>+20.2 %</strong> (projected from the slope)', page)
        self.assertIn('<strong>+14.6 %</strong> (projected from the slope)', page)
        self.assertEqual(len(rules['c4_exceeds_budget']), 9)
        self.assertIn('C4 EXCEEDS_BUDGET (9)', page)
        for e in rules['c3_fail'] + rules['c4_exceeds_budget']:
            self.assertIn(e['run'], page)

    def test_family_statements_match_the_analyzer(self):
        analysis = json.loads((site.ROOT / 'results/v1.1.0-cf5/analysis/attempt1/analysis-session1.json').read_text())
        for family in self.c['families']:
            for a in family['against']:
                self.assertEqual(a['statement'],
                                 analysis['family_statements'][family['family']][a['reference']]['statement'])

    def test_rejects_missing_limitation_unlisted_fail_and_moving_links(self):
        for mutate in (lambda c: c.update(limitations=[]),
                       lambda c: c['lifecycle_rules']['c3_fail'].pop(),
                       lambda c: c['lifecycle_rules']['c4_exceeds_budget'].pop(),
                       lambda c: c.pop('lifecycle_disposition'),
                       lambda c: c.update(report_url='https://github.com/knotrel/knotrel-benchmarks/blob/main/x.md'),
                       lambda c: c['families'][0]['against'][0].update(statement='prefer cluster-forest strongly'),
                       lambda c: c['families'][0]['against'][0]['classes'].update(PASS=1)):
            engines = copy.deepcopy(self.engines)
            mutate(engines['comparisons'][0])
            with self.assertRaises((AssertionError, KeyError)):
                site.generate(self.releases, engines)

    def test_engines_index_without_data(self):
        page = site.generate(self.releases)['engines.html']
        self.assertIn('No engine comparison published yet.', page)

    def test_exporter_reproduces_the_dataset(self):
        spec = importlib.util.spec_from_file_location('export_cf5_site', site.ROOT / 'scripts/export_cf5_site.py')
        exporter = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(exporter)
        self.assertEqual(exporter.build(exporter.REPORT_URL, exporter.EVIDENCE_URL), self.engines)


class Release110Tests(unittest.TestCase):
    """The 1.1.0 entry: the CF5 regression checks against v1.0.0, exported, never hand-copied."""

    def setUp(self):
        spec = importlib.util.spec_from_file_location('export_cf5_release_site',
                                                      site.ROOT / 'scripts/export_cf5_release_site.py')
        self.exporter = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.exporter)
        analysis = site.ROOT / 'results/v1.1.0-cf5/analysis/attempt1'
        self.a = json.loads((analysis / 'analysis-session1-V1.json').read_text())
        self.cf5 = json.loads((analysis / 'analysis-session1.json').read_text())
        self.live = json.loads((site.DOCS / 'data/releases.json').read_text())

    def test_exporter_reproduces_the_entry(self):
        entry = self.exporter.build(self.a, self.cf5)
        self.assertEqual([r for r in self.live['releases'] if r['version'] == '1.1.0'], [entry])
        self.assertEqual(self.exporter.merge(self.live, entry), self.live)

    def test_open_cells_keep_their_classes_with_the_d3_disposition(self):
        rows = self.exporter.build(self.a, self.cf5)['comparisons'][0]['results']
        open_rows = sorted((r['scenario'], r['verdict']) for r in rows if r['verdict'] != 'PASS')
        self.assertEqual([v for _, v in open_rows].count('TIMER_LIMITED'), 2)
        self.assertEqual(len(open_rows), 7)
        for r in rows:
            self.assertEqual('disposition' in r, r['verdict'] != 'PASS')
            if r['verdict'] == 'TIMER_LIMITED':
                self.assertEqual(r['class_without_limit'], 'PASS')

    def test_page_shows_the_decision_and_the_limitation(self):
        campaigns = json.loads((site.DOCS / 'data/campaigns.json').read_text())
        page = site.generate(self.live, None, campaigns)['releases/1.1.0.html']
        self.assertIn('accepted with exceptions', page)
        self.assertIn('Host swap activity not verifiable', page)
        self.assertIn('sonic-rs 0.5.11 to 0.5.12', page)

    def test_unknown_class_and_missing_disposition_are_refused(self):
        a = copy.deepcopy(self.a)
        a['cells'][0]['status'] = 'SLOWER'
        with self.assertRaises(Exception):
            self.exporter.build(a, self.cf5)
        cf5 = copy.deepcopy(self.cf5)
        cf5['cells']['V2-chain-split-rejoin-v1-100000-hdt']['metrics']['workload_wall_ns']['class'] = 'INCONCLUSIVE'
        with self.assertRaisesRegex(self.exporter.ExportError, 'without a recorded disposition'):
            self.exporter.build(self.a, cf5)


class ReleaseExportBase:
    """Shared by the per-release exporter tests: load the exporter module and its committed inputs,
    and check that the exporter reproduces the published entry exactly."""

    EXPORTER = ''
    VERSION = ''

    def setUp(self):
        spec = importlib.util.spec_from_file_location(self.EXPORTER, site.ROOT / f'scripts/{self.EXPORTER}.py')
        self.exporter = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.exporter)
        self.inputs = self.exporter.inputs()
        self.live = json.loads((site.DOCS / 'data/releases.json').read_text())

    def rows(self, inputs=None):
        return self.exporter.build(*(inputs or self.inputs))['comparisons'][0]['results']

    def test_exporter_reproduces_the_entry(self):
        entry = self.exporter.build(*self.inputs)
        self.assertEqual([r for r in self.live['releases'] if r['version'] == self.VERSION], [entry])
        self.assertEqual(self.exporter.merge(self.live, entry), self.live)

    def page(self):
        campaigns = json.loads((site.DOCS / 'data/campaigns.json').read_text())
        return site.generate(self.live, None, campaigns)[f'releases/{self.VERSION}.html']


class Release120Tests(ReleaseExportBase, unittest.TestCase):
    """The 1.2.0 entry: attempt 4 and its supplement against v1.1.0, exported, never hand-copied."""

    EXPORTER = 'export_v120q_release_site'
    VERSION = '1.2.0'

    def test_classes_as_measured_with_dispositions(self):
        rows = self.rows()
        decisive = [r for r in rows if r['category'] == 'decisive']
        counts = {}
        for r in decisive:
            counts[r['verdict']] = counts.get(r['verdict'], 0) + 1
        self.assertNotIn('REGRESSION', counts)
        self.assertEqual(counts['FAIL'], 1)
        self.assertEqual(counts['TIMER_LIMITED'], 11)
        for r in decisive:
            self.assertEqual('disposition' in r, r['verdict'] != 'PASS', (r['scenario'], r['metric']))
        q3 = [r for r in rows if r.get('criterion') == 'Q3' and r['experiment'] == 'Q-K4']
        self.assertEqual(sorted(r['verdict'] for r in q3), ['FAIL', 'PASS'])
        self.assertTrue(all(r['criterion_verdict'] == 'FAIL' for r in q3))

    def test_b4_descriptive_cells_are_disclosures(self):
        rows = [r for r in self.rows() if r.get('experiment') == 'B4']
        self.assertEqual(sum(r['category'] == 'decisive' for r in rows), 23)
        bad = sorted(r['verdict'] for r in rows if r['verdict'] != 'PASS')
        self.assertEqual(bad, ['INCONCLUSIVE', 'REGRESSION'])
        self.assertTrue(all(r['category'] == 'disclosure' for r in rows if r['verdict'] != 'PASS'))

    def test_page_shows_the_decision(self):
        page = self.page()
        self.assertIn('accepted with exceptions', page)
        self.assertIn('../campaigns/v1.2.0-qualification.html', page)

    def test_unknown_class_and_missing_disposition_are_refused(self):
        inputs = copy.deepcopy(self.inputs)
        inputs[0]['cells'][0]['status'] = 'SLOWER'
        with self.assertRaises(Exception):
            self.rows(inputs)
        inputs = copy.deepcopy(self.inputs)
        cell = next(c for c in inputs[2]['cells'].values() if c.get('block') == 'K2')
        next(iter(cell['metrics'].values()))['class'] = 'INCONCLUSIVE'
        with self.assertRaises(self.exporter.ExportError):
            self.rows(inputs)


class Release130Tests(ReleaseExportBase, unittest.TestCase):
    """The 1.3.0 entry: attempt 3 against v1.2.0, exported, never hand-copied."""

    EXPORTER = 'export_v130q_release_site'
    VERSION = '1.3.0'

    def test_the_entry_follows_1_4_0(self):
        versions = [r['version'] for r in self.live['releases']]
        self.assertEqual(versions[versions.index('1.4.0') + 1], '1.3.0')

    def test_classes_as_measured_with_dispositions(self):
        rows = self.rows()
        decisive = [r for r in rows if r['category'] == 'decisive']
        counts = {}
        for r in decisive:
            counts[r['verdict']] = counts.get(r['verdict'], 0) + 1
        self.assertNotIn('REGRESSION', counts)
        self.assertEqual(counts, {'PASS': counts['PASS'], 'FAIL': 1, 'UNRESOLVED': 2, 'INCONCLUSIVE': 2,
                                  'INCONCLUSIVE_DISCLOSED': 1})
        for r in decisive:
            self.assertEqual('disposition' in r, r['verdict'] != 'PASS', (r['scenario'], r['metric']))
        q3 = [r for r in rows if r.get('criterion') == 'Q3']
        default = sorted(r['verdict'] for r in q3 if r['experiment'] == 'Q')
        self.assertEqual(default, ['FAIL', 'PASS'])
        self.assertTrue(all(r['criterion_verdict'] == 'FAIL' for r in q3 if r['experiment'] == 'Q'))
        self.assertTrue(all(r['verdict'] == 'PASS' for r in q3 if r['experiment'] == 'Q-K4'))

    def test_descriptive_rows_have_no_disposition_need(self):
        rows = self.rows()
        core = [r for r in rows if r['scenario'].startswith('core_')]
        self.assertTrue(core and all(r['category'] == 'descriptive' for r in core))
        self.assertFalse(any(r['metric'] == 'server_rss_kib' for r in rows))

    def test_b4_sets_and_the_d2_disclosure(self):
        rows = [r for r in self.rows() if r.get('experiment') == 'B4']
        self.assertEqual(sum(r['category'] == 'decisive' for r in rows), 23)
        self.assertTrue(all(r['verdict'] == 'PASS' for r in rows if r['category'] == 'decisive'))
        bad = sorted(r['verdict'] for r in rows if r['verdict'] != 'PASS')
        self.assertEqual(bad, ['INCONCLUSIVE', 'REGRESSION'])
        d2 = [r for r in rows if r['scenario'].startswith(self.exporter.D2_CELL + ' ')]
        self.assertEqual(len(d2), 1)
        self.assertEqual(d2[0]['category'], 'disclosure')
        self.assertIn('unqualified', d2[0]['role'])
        self.assertEqual(len(rows), 23 + 11 + 1)

    def test_page_shows_the_decision(self):
        page = self.page()
        self.assertIn('accepted with exceptions', page)
        self.assertIn('../campaigns/v1.3.0-qualification.html', page)

    def test_unknown_class_and_missing_disposition_are_refused(self):
        inputs = copy.deepcopy(self.inputs)
        inputs[0]['cells'][-1]['status'] = 'SLOWER'
        with self.assertRaises(Exception):
            self.rows(inputs)
        inputs = copy.deepcopy(self.inputs)
        cell = next(c for c in inputs[1]['cells'].values() if c.get('block') == 'V2')
        next(iter(cell['metrics'].values()))['class'] = 'INCONCLUSIVE'
        with self.assertRaises(self.exporter.ExportError):
            self.rows(inputs)


class Release140Tests(ReleaseExportBase, unittest.TestCase):
    """The 1.4.0 entry: attempt 1 on be53ba3 and re-collection R1 on 15eb118 against v1.3.0, exported,
    never hand-copied, with every row naming the candidate it was measured on."""

    EXPORTER = 'export_v140q_release_site'
    VERSION = '1.4.0'
    A1 = 'be53ba398906cd2793ebb2db258bd8157049a3a6'
    R1 = '15eb1180b658e024b9fe7ae42a7b7a9f8e7a4bdb'

    def test_the_entry_follows_1_5_0(self):
        versions = [r['version'] for r in self.live['releases']]
        self.assertEqual(versions[versions.index('1.5.0'):][:2], ['1.5.0', '1.4.0'])

    def test_one_comparison_on_the_confirmed_candidate(self):
        entry = self.exporter.build(*self.inputs)
        self.assertEqual(len(entry['comparisons']), 1)
        comparison = entry['comparisons'][0]
        self.assertEqual(comparison['candidate_sha'], self.R1)
        self.assertEqual((comparison['reference_version'], comparison['reference_sha']),
                         ('1.3.0', '3db99e5ba75acab03c33abb13f27d45b4058ad29'))
        self.assertIn('be53ba3', entry['qualification_note'])
        self.assertIn('carried to 15eb118', entry['qualification_note'])

    def test_every_row_names_where_it_was_measured(self):
        for r in self.rows():
            r1 = r['collection'] == 'R1'
            self.assertEqual(r['measured_on'], self.R1 if r1 else self.A1, r['scenario'])
            self.assertEqual(r['collection'], 'R1' if r1 else 'attempt 1')
            self.assertTrue(r['evidence_url'].endswith('/R1-analysis' if r1 else '/analysis'), r['scenario'])
            self.assertIn('/06dc7704bc819b3c2f4074cb36fdc75a6eacbf85/', r['evidence_url'])
            self.assertIn('15eb118 (R1)' if r1 else 'be53ba3 (attempt 1), carried to 15eb118', r['role'])
            self.assertEqual('[R1, 15eb118]' in r['scenario'], r1)

    def test_cluster_forest_k_cells_come_from_r1(self):
        rows = self.rows()
        cf = [r for r in rows if r['experiment'] in ('K1', 'K2') and '-cluster-forest-' in r['scenario']]
        self.assertEqual(len(cf), 10)
        self.assertTrue(all(r['collection'] == 'R1' and r['category'] == 'decisive' for r in cf))
        self.assertEqual(sorted(r['verdict'] for r in cf), ['PASS'] * 9 + ['TIMER_LIMITED'])
        others = [r for r in rows if r['experiment'] in ('K1', 'K2') and r not in cf]
        self.assertTrue(others and all(r['collection'] == 'attempt 1' for r in others))
        self.assertFalse(any(r['metric'] == 'query_ns' for r in rows))

    def test_classes_as_measured_with_dispositions(self):
        rows = self.rows()
        decisive = [r for r in rows if r['category'] == 'decisive']
        counts = {}
        for r in decisive:
            counts[r['verdict']] = counts.get(r['verdict'], 0) + 1
        self.assertEqual(counts, {'PASS': 123, 'REGRESSION': 1, 'UNRESOLVED': 1, 'INCONCLUSIVE': 3,
                                  'INCONCLUSIVE_DISCLOSED': 1, 'TIMER_LIMITED': 11})
        for r in decisive:
            self.assertEqual('disposition' in r, r['verdict'] != 'PASS', (r['scenario'], r['metric']))
        item4 = [r for r in decisive if r['verdict'] == 'REGRESSION']
        self.assertEqual(item4[0]['scenario'], 'core_sparse_traversal_10k_compact-workspace_warmed')
        self.assertIn('accepted by name', item4[0]['disposition'])
        self.assertIn('+5.5 %', item4[0]['disposition'])
        self.assertTrue(all(r['verdict'] == 'PASS' for r in rows if r.get('criterion')))

    def test_b64_publishes_both_outcomes(self):
        b64 = [r for r in self.rows() if r['scenario'].startswith('http_standalone_batch_b64_compact_bfs')]
        first = [r for r in b64 if r['collection'] == 'attempt 1']
        again = [r for r in b64 if r['collection'] == 'R1']
        self.assertEqual(len(first), 3)
        self.assertTrue(all(r['verdict'] == 'PASS' and r['category'] == 'decisive' for r in first))
        self.assertEqual(len(again), 3)
        self.assertTrue(all(r['category'] == 'descriptive' for r in again))
        self.assertEqual(again[0]['verdict'], 'UNRESOLVED')
        self.assertTrue(all('both outcomes are published' in r['disposition'] for r in again if r['verdict'] != 'PASS'))

    def test_b4_sets_and_the_hub_events_disclosure(self):
        rows = [r for r in self.rows() if r.get('experiment') == 'B4']
        self.assertEqual(sum(r['category'] == 'decisive' for r in rows), 23)
        self.assertTrue(all(r['verdict'] == 'PASS' for r in rows if r['category'] == 'decisive'))
        self.assertEqual(sorted(r['verdict'] for r in rows if r['verdict'] != 'PASS'), ['INCONCLUSIVE', 'REGRESSION'])
        hub = [r for r in rows if r['scenario'].startswith(self.exporter.HUB_EVENTS + ' ')]
        self.assertEqual(len(hub), 1)
        self.assertEqual(hub[0]['category'], 'disclosure')
        self.assertIn('outside the qualified scope', hub[0]['role'])
        self.assertEqual(len(rows), 23 + 11 + 1)

    def test_page_shows_the_decision_and_both_candidates(self):
        page = self.page()
        self.assertIn('accepted with exceptions', page)
        self.assertIn('../campaigns/v1.4.0-qualification.html', page)
        self.assertIn(self.R1, page)
        self.assertIn('[R1, 15eb118]', page)

    def test_refusals(self):
        inputs = copy.deepcopy(self.inputs)
        inputs[0]['cells'][-1]['status'] = 'SLOWER'
        with self.assertRaises(Exception):
            self.rows(inputs)
        inputs = copy.deepcopy(self.inputs)
        cell = next(c for c in inputs[2]['cells'].values() if c.get('block') == 'V2')
        next(iter(cell['metrics'].values()))['class'] = 'INCONCLUSIVE'
        with self.assertRaisesRegex(self.exporter.ExportError, 'without a recorded disposition'):
            self.rows(inputs)
        inputs = copy.deepcopy(self.inputs)
        inputs[3]['cells']['V2-extra'] = {'block': 'V2', 'state': 'COMPLETE', 'reference': 'v1.3.0', 'metrics': {}}
        with self.assertRaisesRegex(self.exporter.ExportError, 'outside the cluster-forest K cells'):
            self.rows(inputs)
        inputs = copy.deepcopy(self.inputs)
        del inputs[3]['cells']['K1-cluster-forest-hub-alternatives-v1-100000']
        with self.assertRaisesRegex(self.exporter.ExportError, 'different cluster-forest K cells'):
            self.rows(inputs)
        inputs = copy.deepcopy(self.inputs)
        b64 = next(c for c in inputs[0]['cells'] if c['cell_id'] == 'http_standalone_batch_b64_compact_bfs')
        b64['status'] = 'UNRESOLVED'
        with self.assertRaises(self.exporter.ExportError):
            self.rows(inputs)
        inputs = copy.deepcopy(self.inputs)
        inputs[6]['timing'] = inputs[6]['timing'][1:]
        with self.assertRaisesRegex(self.exporter.ExportError, 'different cells'):
            self.rows(inputs)


class Release150Tests(ReleaseExportBase, unittest.TestCase):
    """The 1.5.0 entry: windows 1 and 2 of attempt 1 on f361762, carried under A16, window 3 of attempt 3
    and the paired Q3 window on 5a2d7fd, against v1.4.0; exported, never hand-copied, with every row
    naming the candidate it was measured on."""

    EXPORTER = 'export_v150q_release_site'
    VERSION = '1.5.0'
    A1 = 'f361762477f2db1a4e1d167a0395be7e3e86b9e9'
    A3 = '5a2d7fd7478a2f15f7abeb181abbe3b54f585344'

    def test_the_entry_follows_1_6_0(self):
        versions = [r['version'] for r in self.live['releases']]
        self.assertEqual(versions[versions.index('1.6.0') + 1], '1.5.0')

    def test_one_comparison_on_the_candidate(self):
        entry = self.exporter.build(*self.inputs)
        self.assertEqual(len(entry['comparisons']), 1)
        comparison = entry['comparisons'][0]
        self.assertEqual(comparison['candidate_sha'], self.A3)
        self.assertEqual((comparison['reference_version'], comparison['reference_sha']),
                         ('1.4.0', 'b9f8bb60f3d48b9fe734490b0ae6ec1feca9e429'))
        self.assertEqual(entry['decision_url'], 'https://github.com/knotrel/knotrel/issues/189#issuecomment-7551199766')
        for text in ('declared exception', 'stays FAIL', '47.3 %', 'carried to the candidate 5a2d7fd under '
                     'amendment A16', 'NONCONFORMING under A15', 'not a paired comparison'):
            self.assertIn(text, entry['qualification_note'])

    def test_every_row_names_where_it_was_measured(self):
        for r in self.rows():
            self.assertIn(r['collection'], ('attempt 1', 'attempt 3', 'paired Q3 window'), r['scenario'])
            on_a1 = r['collection'] == 'attempt 1'
            self.assertEqual(r['measured_on'], self.A1 if on_a1 else self.A3, r['scenario'])
            self.assertIn('/cf8add132f7b7915f9f7b0a1f53bdb2d0a581217/', r['evidence_url'])
            self.assertTrue(r['evidence_url'].endswith('/results/v1.5.0-qualification/analysis'))
            self.assertIn('f361762 (attempt 1), carried to 5a2d7fd under A16' if on_a1 else 'measured on 5a2d7fd',
                          r['role'])
            self.assertEqual(', 5a2d7fd' in r['scenario'], not on_a1, r['scenario'])
        c1a = [r for r in self.rows() if r['experiment'] == 'C1a']
        self.assertEqual(len(c1a), 4)
        self.assertTrue(all(r['collection'] == 'attempt 3' and r['verdict'] == 'PASS' for r in c1a))

    def test_classes_as_measured_with_dispositions(self):
        rows = self.rows()
        decisive = [r for r in rows if r['category'] == 'decisive']
        counts = {}
        for r in decisive:
            counts[r['verdict']] = counts.get(r['verdict'], 0) + 1
        self.assertEqual(counts, {'PASS': 46, 'FAIL': 1, 'UNRESOLVED': 1, 'INCONCLUSIVE': 2,
                                  'INCONCLUSIVE_DISCLOSED': 1})
        for r in decisive:
            self.assertEqual('disposition' in r, r['verdict'] != 'PASS', (r['scenario'], r['metric']))
        core = [r for r in rows if r['scenario'].startswith('core_')]
        self.assertEqual(len(core), 12)
        self.assertTrue(all(r['category'] == 'descriptive' and 'decides nothing' in r['role'] for r in core))
        self.assertFalse(any(r['verdict'] == 'REGRESSION' for r in rows))
        d_reg = {r['metric']: r for r in rows if r['experiment'] == 'D-reg'}
        self.assertEqual({m: r['verdict'] for m, r in d_reg.items()},
                         {'ack_p99_ns': 'PASS', 'batches_per_s': 'INCONCLUSIVE'})
        self.assertIn('-3.7 % [-9.8, +18.2]', d_reg['batches_per_s']['disposition'])

    def test_q3_stays_fail_as_a_declared_exception(self):
        q3 = [r for r in self.rows() if r.get('criterion') == 'Q3']
        self.assertEqual(sorted(r['verdict'] for r in q3), ['FAIL', 'PASS'])
        self.assertTrue(all(r['criterion_verdict'] == 'FAIL' and r['category'] == 'decisive' for r in q3))
        fail = next(r for r in q3 if r['verdict'] == 'FAIL')
        self.assertAlmostEqual(fail['candidate'], 0.4733, places=4)
        for text in ('declared exception for v1.5.0', 'official verdict stays FAIL', 'not a paired comparison'):
            self.assertIn(text, fail['disposition'])
        self.assertFalse(any(r['experiment'] == 'Q-K4' for r in self.rows()))

    def test_paired_q3_window_is_diagnostic_and_nonconforming(self):
        pair = [r for r in self.rows() if r['collection'] == 'paired Q3 window']
        self.assertEqual([r['verdict'] for r in pair], ['INCONCLUSIVE', 'PASS', 'INCONCLUSIVE'])
        self.assertTrue(all(r['category'] == 'disclosure' for r in pair))
        self.assertTrue(all('NONCONFORMING under A15' in r['scenario'] and '2268 swap-outs, 37.2 MB' in r['role']
                            for r in pair))
        c16 = pair[0]
        self.assertEqual([round(x, 1) for x in c16['delta_ci95']], [-10.1, 12.7])
        self.assertIn('53.6 % (candidate), 53.6 % (v1.4.0)', c16['role'])

    def test_page_shows_the_decision_and_both_candidates(self):
        page = self.page()
        self.assertIn('accepted with exceptions', page)
        self.assertIn('../campaigns/v1.5.0-qualification.html', page)
        self.assertIn(self.A3, page)
        self.assertIn('[attempt 3, 5a2d7fd]', page)
        self.assertIn('NONCONFORMING under A15', page)

    def test_refusals(self):
        inputs = copy.deepcopy(self.inputs)
        inputs[0]['cells'][-1]['status'] = 'SLOWER'
        with self.assertRaises(Exception):
            self.rows(inputs)
        inputs = copy.deepcopy(self.inputs)
        next(iter(inputs[1]['cells']['G1-read']['metrics'].values()))['class'] = 'INCONCLUSIVE'
        with self.assertRaisesRegex(self.exporter.ExportError, 'without a recorded disposition'):
            self.rows(inputs)
        inputs = copy.deepcopy(self.inputs)
        inputs[2]['cells']['V2-extra'] = {'block': 'V2', 'state': 'COMPLETE', 'reference': 'v1.4.0', 'metrics': {}}
        with self.assertRaisesRegex(self.exporter.ExportError, 'unexpected block'):
            self.rows(inputs)
        inputs = copy.deepcopy(self.inputs)
        inputs[3]['criteria']['Q3']['ratio_c16'] = 0.51
        with self.assertRaises(self.exporter.ExportError):
            self.rows(inputs)
        inputs = copy.deepcopy(self.inputs)
        inputs[4]['D-reg']['metrics']['ack_p99_ns']['class'] = 'INCONCLUSIVE'
        with self.assertRaisesRegex(self.exporter.ExportError, 'without a recorded disposition'):
            self.rows(inputs)
        inputs = copy.deepcopy(self.inputs)
        inputs[5]['primary_c16']['class'] = 'PASS'
        with self.assertRaisesRegex(self.exporter.ExportError, 'decision record names'):
            self.rows(inputs)
        inputs = copy.deepcopy(self.inputs)
        inputs[6]['nonconforming'] = False
        with self.assertRaisesRegex(self.exporter.ExportError, 'NONCONFORMING'):
            self.rows(inputs)
        inputs = copy.deepcopy(self.inputs)
        inputs[8]['decisive_failures'] = ['C4 lost write']
        with self.assertRaisesRegex(self.exporter.ExportError, 'decisive gate failed'):
            self.rows(inputs)


class Release160Tests(ReleaseExportBase, unittest.TestCase):
    """The 1.6.0 entry: V2 on the first candidate 833d07a, transferred under amendment A2, and Q3/Q3P on the
    final candidate 3968757, against v1.5.0; exported, never hand-copied, every row naming its candidate."""

    EXPORTER = 'export_v160q_release_site'
    VERSION = '1.6.0'
    FIRST = '833d07a597fddd173643fa2dd169458fc4909fab'
    FINAL = '39687577c729abc4a7ab6f9a7f7872671145661c'
    PUBLISHED = '/0c2d6da9b1fc2b9f1a026efaa2e3ee8cf60f563f/'

    def test_one_comparison_on_the_final_candidate(self):
        entry = self.exporter.build(*self.inputs)
        self.assertEqual(len(entry['comparisons']), 1)
        comparison = entry['comparisons'][0]
        self.assertEqual(comparison['candidate_sha'], self.FINAL)
        self.assertEqual((comparison['reference_version'], comparison['reference_sha']),
                         ('1.5.0', '0eba04dc446c557c33fe46b329eb36a4614882a8'))
        self.assertEqual(entry['qualification_decision'], 'accepted with exceptions')
        self.assertIn(self.PUBLISHED, entry['decision_url'])
        for text in ('official FAIL', '49.5 %', 'continues for v1.6.0', 'KNOTREL_MAX_CONCURRENT_QUERIES unset',
                     'INCONCLUSIVE: -3.7 % events/s [-13.6, +2.3]', '56.5 %', 'transferred to the final candidate',
                     '48 of 48', 'unexplained'):
            self.assertIn(text, entry['qualification_note'])
        self.assertIn('not explained', comparison['environment'])

    def test_every_row_names_where_it_was_measured(self):
        rows = self.rows()
        for r in rows:
            first = r['experiment'] == 'V2'
            self.assertEqual(r['measured_on'], self.FIRST if first else self.FINAL, r['scenario'])
            self.assertIn(self.PUBLISHED, r['evidence_url'])
            self.assertTrue(r['evidence_url'].endswith('/analysis' if first else '/analysis/3968757'))
            self.assertIn('[833d07a, transferred]' if first else '[3968757]', r['scenario'])
            self.assertIn('transferred to 3968757 under amendment A2' if first else 'measured again on 3968757',
                          r['role'])
        self.assertEqual(len([r for r in rows if r['experiment'] == 'V2']), 12)

    def test_classes_as_measured_with_dispositions(self):
        rows = self.rows()
        decisive = [r for r in rows if r['category'] == 'decisive']
        counts = {}
        for r in decisive:
            counts[r['verdict']] = counts.get(r['verdict'], 0) + 1
        self.assertEqual(counts, {'PASS': 13, 'FAIL': 1, 'INCONCLUSIVE': 1})
        for r in decisive:
            self.assertEqual('disposition' in r, r['verdict'] != 'PASS', (r['scenario'], r['metric']))
        self.assertTrue(all(r['verdict'] == 'PASS' for r in rows if r['experiment'] == 'V2'))

    def test_q3_stays_fail_and_q3p_inconclusive(self):
        q3 = [r for r in self.rows() if r['experiment'] == 'Q3']
        self.assertEqual([r['verdict'] for r in q3], ['FAIL', 'PASS'])
        self.assertTrue(all(r['criterion_verdict'] == 'FAIL' and r['reference_kind'] == 'threshold' for r in q3))
        self.assertAlmostEqual(q3[0]['candidate'], 0.4945, places=4)
        self.assertIn('continues for v1.6.0', q3[0]['disposition'])
        self.assertNotIn('66.1', q3[0]['disposition'])
        q3p = [r for r in self.rows() if r['experiment'] == 'Q3P']
        self.assertEqual([(r['verdict'], r['category']) for r in q3p],
                         [('INCONCLUSIVE', 'decisive'), ('PASS', 'descriptive'), ('INCONCLUSIVE', 'descriptive')])
        self.assertEqual([round(x, 1) for x in q3p[0]['delta_ci95']], [-13.6, 2.3])
        self.assertIn('-3.7 %', q3p[0]['scenario'])

    def test_page_shows_the_decision_and_both_candidates(self):
        page = self.page()
        self.assertIn('accepted with exceptions', page)
        self.assertIn('../campaigns/v1.6.0-qualification.html', page)
        self.assertIn(self.FINAL, page)
        self.assertIn('[833d07a, transferred]', page)

    def test_refusals(self):
        inputs = list(copy.deepcopy(self.inputs))
        next(iter(inputs[0]['cells'].values()))['metrics']['requests_per_s']['class'] = 'INCONCLUSIVE'
        with self.assertRaisesRegex(self.exporter.ExportError, 'without a recorded disposition'):
            self.rows(inputs)
        inputs = list(copy.deepcopy(self.inputs))
        inputs[2]['versions']['candidate']['q3_on_medians']['kept_c16'] = 0.51
        with self.assertRaises(self.exporter.ExportError):
            self.rows(inputs)
        inputs = list(copy.deepcopy(self.inputs))
        inputs[2]['primary_c16']['class'] = 'PASS'
        with self.assertRaisesRegex(self.exporter.ExportError, 'decision record names'):
            self.rows(inputs)
        inputs = list(copy.deepcopy(self.inputs))
        inputs[3]['nonconforming'] = True
        with self.assertRaisesRegex(self.exporter.ExportError, 'not conforming'):
            self.rows(inputs)
        inputs = list(copy.deepcopy(self.inputs))
        inputs[6][0]['decisive_failures'] = ['hint invalid']
        with self.assertRaisesRegex(self.exporter.ExportError, 'gate failed'):
            self.rows(inputs)
        inputs = list(copy.deepcopy(self.inputs))
        inputs[8] = inputs[7]
        with self.assertRaisesRegex(self.exporter.ExportError, 'identical'):
            self.rows(inputs)


class Release170Tests(ReleaseExportBase, unittest.TestCase):
    """The 1.7.0 entry: Q3, Q3P, Q5 and block F of candidate 3b9ad2d against v1.6.0; exported, never hand-copied."""

    EXPORTER = 'export_v170q_release_site'
    VERSION = '1.7.0'
    CANDIDATE = '3b9ad2dd0e42d74f25beec79df8d2f28b52a3009'
    PUBLISHED = '/086745cef56702ab87b3f994c148e3398f379941/'

    def test_the_entry_is_listed_first(self):
        self.assertEqual(self.live['releases'][0]['version'], '1.7.0')

    def test_one_comparison_against_v160(self):
        entry = self.exporter.build(*self.inputs)
        self.assertEqual(len(entry['comparisons']), 1)
        comparison = entry['comparisons'][0]
        self.assertEqual(comparison['candidate_sha'], self.CANDIDATE)
        self.assertEqual((comparison['reference_version'], comparison['reference_sha']),
                         ('1.6.0', '33ee0d6838cd7e9eb263e81c3b705ebf4e0518b4'))
        self.assertEqual(entry['qualification_decision'], 'accepted')
        self.assertIn(self.PUBLISHED, entry['decision_url'])
        for text in ('closes the Q3 exception', '82.4 %', '67.6 %', '12 of 12 pairs', '+52.9 % events/s [+21.2, +73.2]',
                     '+63.3 %', '-27.1 %', 'request p95 +49.7 %', '+40.0 % between the medians, 1.116 to 1.563 ms',
                     'UNRESOLVED', 'ship A alone', 'cc2883c'):
            self.assertIn(text, entry['qualification_note'])

    def test_every_row_names_where_it_was_measured(self):
        for r in self.rows():
            self.assertEqual(r['measured_on'], self.CANDIDATE, r['scenario'])
            self.assertIn(self.PUBLISHED, r['evidence_url'])
            self.assertTrue(r['evidence_url'].endswith('/analysis'))
            self.assertIn('measured on 3b9ad2d', r['role'])

    def test_classes_as_measured_with_dispositions(self):
        rows = self.rows()
        counts = {}
        for r in rows:
            key = (r['experiment'], r['category'], r['verdict'])
            counts[key] = counts.get(key, 0) + 1
        self.assertEqual(counts, {('Q3', 'decisive', 'PASS'): 2, ('Q3P', 'decisive', 'PASS'): 1,
                                  ('Q3P', 'descriptive', 'PASS'): 2, ('Q5', 'decisive', 'PASS'): 4,
                                  ('F', 'descriptive', 'BETTER'): 15, ('F', 'descriptive', 'WITHIN'): 31,
                                  ('F', 'descriptive', 'WORSE'): 7, ('F', 'descriptive', 'INCONCLUSIVE'): 7})
        for r in rows:
            self.assertEqual('disposition' in r, r['verdict'] == 'WORSE', (r['scenario'], r['metric']))
        worse = {r['metric'] for r in rows if r['verdict'] == 'WORSE'}
        self.assertEqual(worse, {'catch_up_query_requests_per_s', 'catch_up_request_p50_ms', 'catch_up_request_p95_ms',
                                 'catch_up_request_p99_ms', 'operations_during_catch_up'})
        self.assertFalse([r for r in rows if 'C=0' in r['scenario'] and r['metric'].startswith('operations_at')])

    def test_paired_change_and_change_of_medians_are_both_shown(self):
        p95 = next(r for r in self.rows() if r['metric'] == 'catch_up_request_p95_ms' and 'C=16' in r['scenario'])
        self.assertIn('+49.7 %', p95['scenario'])
        self.assertAlmostEqual(p95['delta_pct'], 39.95, places=1)
        self.assertEqual([round(x, 1) for x in p95['delta_ci95']], [20.8, 63.5])
        self.assertIn('accepted as the cost of the faster catch-up', p95['disposition'])

    def test_page_shows_the_decision_and_the_classes(self):
        page = self.page()
        self.assertIn('accepted', page)
        self.assertIn('../campaigns/v1.7.0-qualification.html', page)
        self.assertIn(self.CANDIDATE, page)
        for verdict in ('BETTER', 'WORSE', 'WITHIN'):
            self.assertIn(f'verdict-{verdict.lower()}', page)

    def test_refusals(self):
        inputs = list(copy.deepcopy(self.inputs))
        inputs[1]['versions']['candidate']['q3_on_medians']['kept_c16'] = 0.49
        with self.assertRaises(self.exporter.ExportError):
            self.rows(inputs)
        inputs = list(copy.deepcopy(self.inputs))
        inputs[1]['primary_c16']['class'] = 'INCONCLUSIVE'
        with self.assertRaisesRegex(self.exporter.ExportError, 'decision record names'):
            self.rows(inputs)
        inputs = list(copy.deepcopy(self.inputs))
        inputs[0]['q5']['a']['verdict'] = 'FAIL'
        with self.assertRaisesRegex(self.exporter.ExportError, 'Q5'):
            self.rows(inputs)
        inputs = list(copy.deepcopy(self.inputs))
        inputs[0]['comparisons']['cpu_s_server|L2 G100k C=16|a/v160']['class'] = 'WORSE'
        with self.assertRaisesRegex(self.exporter.ExportError, 'outside the query cost'):
            self.rows(inputs)
        inputs = list(copy.deepcopy(self.inputs))
        inputs[0]['comparisons']['feeder_events_per_s|L2 G100k C=16|a/v160']['class'] = 'WITHIN'
        with self.assertRaisesRegex(self.exporter.ExportError, 'decision record names'):
            self.rows(inputs)
        inputs = list(copy.deepcopy(self.inputs))
        inputs[0]['comparisons']['operations_at_2s|L2 G100k C=0|a/v160']['complete_rounds'] = 3
        with self.assertRaisesRegex(self.exporter.ExportError, 'INCOMPLETE with an observation'):
            self.rows(inputs)
        inputs = list(copy.deepcopy(self.inputs))
        inputs[0]['gates']['a']['pass'] = False
        with self.assertRaisesRegex(self.exporter.ExportError, 'gate failed'):
            self.rows(inputs)
        inputs = list(copy.deepcopy(self.inputs))
        inputs[4]['nonconforming'] = True
        with self.assertRaisesRegex(self.exporter.ExportError, 'not conforming'):
            self.rows(inputs)
        inputs = list(copy.deepcopy(self.inputs))
        inputs[0]['adoption']['recommendation'] = 'RECOMMENDED'
        with self.assertRaisesRegex(self.exporter.ExportError, 'UNRESOLVED'):
            self.exporter.build(*inputs)


class CampaignTests(unittest.TestCase):
    """Campaign pages: reachable from the navigation, linked from their release, permalinks only."""

    def setUp(self):
        self.campaigns = json.loads((site.DOCS / 'data/campaigns.json').read_text())
        self.releases = json.loads((site.DOCS / 'data/releases.json').read_text())

    def test_every_campaign_is_reachable_from_the_navigation(self):
        out = site.generate(self.releases, None, self.campaigns)
        self.assertIn('href="campaigns.html"', out['index.html'])
        for c in self.campaigns['campaigns']:
            self.assertIn(f'href="campaigns/{c["id"]}.html"', out['campaigns.html'])
            page = out[f'campaigns/{c["id"]}.html']
            for doc in c['plans'] + [d for a in c['attempts'] for d in a.get('documents', [])]:
                self.assertIn(doc['url'], page)

    def test_release_links_its_campaign(self):
        out = site.generate(self.releases, None, self.campaigns)
        for r in self.releases['releases']:
            if r.get('campaign_page'):
                self.assertIn(f'../campaigns/{r["campaign_page"]}.html', out[f'releases/{r["version"]}.html'])

    def test_planned_release_with_a_campaign_shows_no_measurement(self):
        out = site.generate(self.releases, None, self.campaigns)
        planned = [r for r in self.releases['releases'] if r['status'] == 'planned']
        for r in planned:
            self.assertIn('No measurements published yet', out[f'releases/{r["version"]}.html'])

    def test_related_and_history_documents_are_linked(self):
        out = site.generate(self.releases, None, self.campaigns)
        for c in self.campaigns['campaigns']:
            for doc in c.get('related', []):
                self.assertIn(doc['url'], out[f'campaigns/{c["id"]}.html'])
        self.assertTrue(self.campaigns.get('history'))
        for doc in self.campaigns['history']:
            self.assertIn(doc['url'], out['campaigns.html'])

    def test_release_page_linked_only_when_the_site_has_one(self):
        out = site.generate(self.releases, None, self.campaigns)
        versions = {r['version'] for r in self.releases['releases']}
        for c in self.campaigns['campaigns']:
            link = f'../releases/{c["release"]}.html'
            self.assertEqual(link in out[f'campaigns/{c["id"]}.html'], c['release'] in versions, c['id'])
            if c['release'] in versions:
                self.assertIn(link[3:], out)

    def test_refuses_moving_related_or_history_links(self):
        bad = copy.deepcopy(self.campaigns)
        bad['campaigns'][0]['related'] = [{'label': 'x', 'url': 'https://github.com/knotrel/knotrel/blob/main/x.md'}]
        with self.assertRaises(AssertionError):
            site.validate_campaigns(bad)
        bad = copy.deepcopy(self.campaigns)
        bad['history'] = [{'label': 'x', 'url': self.campaigns['history'][0]['url']}]
        with self.assertRaises(AssertionError):
            site.validate_campaigns(bad)

    def test_refuses_moving_links_unknown_status_and_dangling_campaign(self):
        bad = copy.deepcopy(self.campaigns)
        bad['campaigns'][0]['plans'][0]['url'] = 'https://github.com/knotrel/knotrel/blob/main/x.md'
        with self.assertRaises(AssertionError):
            site.validate_campaigns(bad)
        bad = copy.deepcopy(self.campaigns)
        bad['campaigns'][0]['attempts'][0]['status'] = 'passed'
        with self.assertRaises(AssertionError):
            site.validate_campaigns(bad)
        releases = copy.deepcopy(self.releases)
        releases['releases'][0]['campaign_page'] = 'no-such-campaign'
        with self.assertRaises(AssertionError):
            site.validate(releases, site.validate_campaigns(self.campaigns))
