# Performance website

The static site is served directly from this directory, without Jekyll, Node,
external fonts or runtime dependencies. Existing methodology and research files
are preserved. The site uses Knotrel's mark and a distinct violet accent.

## Build and preview

```sh
python3 scripts/build_site.py
python3 scripts/build_site.py --check
python3 -m unittest discover -s scripts/tests -p 'test_build_site.py'
python3 -m pytest -q scripts/tests
python3 -m http.server 8000 --directory docs
```

Open http://localhost:8000. All navigation works under the GitHub project prefix
`/knotrel-benchmarks/` as well as at a domain root. No benchmark runs during build.

## GitHub Pages

After these changes are committed and pushed, select **Settings > Pages > Deploy
from a branch**, choose the branch containing the site (normally `main`), and
select **/docs**. The expected project URL is
https://knotrel.github.io/knotrel-benchmarks/. No deployment workflow is required.

## Publishing evidence

`docs/data/releases.json` is the source for release pages; the Python generator
owns the HTML pages. Add an adapter/export from a campaign analyzer rather than
manually transcribing measurements. The site contains the published 1.0.0
report (qualification **accepted with exceptions**, exported by
`scripts/export_v100q_site.py`), the 1.1.0 report (the CF5 regression checks
V1 and V2 against v1.0.0, qualification **accepted with exceptions**, exported
by `scripts/export_cf5_release_site.py`, which takes no arguments), the 1.2.0
report (the v1.2.0 qualification of candidate `96c0689` against v1.1.0,
qualification **accepted with exceptions**, exported by
`scripts/export_v120q_release_site.py`, which takes no arguments), the 1.3.0
report (the v1.3.0 qualification of candidate `051afb7` against v1.2.0,
qualification **accepted with exceptions**, exported by
`scripts/export_v130q_release_site.py`, which takes no arguments), the 1.4.0
report (the v1.4.0 qualification against v1.3.0 on the confirmed candidate
`15eb118`, qualification **accepted with exceptions**, exported by
`scripts/export_v140q_release_site.py`, which takes no arguments), the 1.5.0
report (the v1.5.0 qualification against v1.4.0 on the candidate `5a2d7fd`,
complete with one declared exception, Q3, whose verdict stays FAIL; entry
decision **accepted with exceptions**; exported by
`scripts/export_v150q_release_site.py`, which takes no arguments), the 1.6.0
report (the v1.6.0 qualification against v1.5.0 on the final candidate
`3968757`, complete with one continuing exception, Q3, whose verdict stays
FAIL; entry decision **accepted with exceptions**; exported by
`scripts/export_v160q_release_site.py`, which takes no arguments), the 1.7.0
report (the v1.7.0 qualification against v1.6.0 on the candidate `3b9ad2d`,
complete with no exception, the Q3 exception closed; entry decision
**accepted**; exported by `scripts/export_v170q_release_site.py`, which takes
no arguments) and no
fabricated values or verdicts. 1.7.0 is the latest published release. A release entry is merged right before its
release tag, so the site never lists a release that does not exist. Planned
entries contain no values or verdicts.

For 1.0.0, freeze the latest released 0.9.x patch as an exact tag and 40-character
SHA. Later updates must not change the selected reference retrospectively.

A published entry needs `version`, `status: published`, `baseline_policy`, and a
nonempty `comparisons` array. Each comparison needs `candidate_sha`,
`reference_version`, `reference_sha`, `campaign_url`, `environment`, and nonempty
`results`. Reference versions must be unique and exact, and SHAs must have 40
hexadecimal characters. Each reference gets a separate table on the release page.

Schema 1 rows require `scenario`, `metric`, `unit`, `direction` (`lower` or `higher`),
`candidate`, `reference`, `delta_pct` (100 * (candidate/reference - 1)), `runs`,
`verdict`, `ci_method`, and `evidence_url`. Intervals `candidate_ci95`,
`reference_ci95`, and `delta_ci95` are two-number arrays or null with a
`ci_unavailable_reason`. Optional `disposition` records an exception separately
from the unchanged verdict. Evidence URLs must be permanent HTTPS links to
versioned campaign manifests, raw observations, and analysis.

### Schema 2: verdict, category and execution status

A published schema 2 release entry also states which exact release it
describes and the maintainer's release-level decision, so a report on a
release candidate is never read as a stable release or as "all gates PASS":

- `release_label`: the exact release, for example `1.0.0-rc.1` for the `1.0.0`
  entry; its `X.Y.Z` must equal `version`. A label with a prerelease suffix is
  shown as a prerelease (release candidate), never as a stable release.
- `qualification_decision`: `accepted`, `accepted with exceptions` or
  `not accepted`, as written in the decision record. It never changes a row
  verdict.
- `decision_url`: the permanent HTTPS URL of the decision record.
- `qualification_note` (optional): nonempty text shown with the decision, for
  example when a qualification measured on a candidate is transferred to the
  release under a recorded waiver.

The exporter sets `release_label` from the freeze record's candidate version and
takes the other two from `--qualification-decision` and `--decision-url`.
For 1.0.0 the exporter's label (`1.0.0-rc.1`, the measured candidate's
version) was changed by hand to `1.0.0`, with a `qualification_note`, when the
maintainer released 1.0.0 directly and transferred the qualification under a
waiver (2026-11-24, `results/v1.0.0-qualification/DECISION.md` section 6). No
measurement or verdict was changed.
For 1.1.0 the exporter writes the label `1.1.0` and a `qualification_note`
directly: the measured candidate `02cba68` carried crate version 1.0.0. The
note states the delta to 1.1.0 and that the transfer of the results to the
1.1.0 build is decided separately (`results/v1.1.0-cf5/DECISION.md`); update
it when that decision is recorded.

Schema 2 adds outcomes that schema 1 cannot express. A dataset with
`schema_version: 2` may contain release entries with `schema_version: 2`. A
release entry without `schema_version` is a schema 1 entry and keeps exactly
the rules above, in a schema 1 or a schema 2 file, so no older entry is
rewritten. For display, a schema 1 row is read with the **documented
defaults** `category: decisive` and `status: completed`: schema 1 could only
express complete rows carrying a campaign verdict and every estimate. The
stored row is not changed.

Every row of a schema 2 entry carries three separate fields:

1. `verdict`: the analyzer's class, **exactly as measured**. Closed set:
   `PASS`, `PASS (IMPROVED)`, `FAIL`, `REGRESSION`, `INCONCLUSIVE`,
   `INCONCLUSIVE_DISCLOSED`, `UNRESOLVED`, `TIMER_LIMITED`, `EXCEEDS_BUDGET`,
   `BETTER`, `WORSE`, `WITHIN`, `INVALID`, `NOT_EQUIVALENT`, `NOT_RUN`, or
   JSON `null` (no verdict). No verdict is converted into PASS or merged into
   another; an analyzer qualifier such as `PASS (IMPROVED)` is kept as
   written. Any other value is rejected. `BETTER`, `WORSE` and `WITHIN` are
   the descriptive classes of a two-sided comparison against a threshold
   (1.7.0, plan section 4.1): the whole interval is beyond the threshold in
   the better direction, beyond it in the worse direction, or inside it;
   otherwise the class is `INCONCLUSIVE`.
2. `category`: the row's role in the campaign's decision rule, independent of
   its verdict. Closed set:
   - `decisive`: enters the decision rule; a non-PASS verdict needs a
     recorded maintainer disposition;
   - `descriptive`: reported for context, outside the decision rule;
   - `disclosure`: reported by rule and never converted; does not block (for
     v1.0.0: C4 and the descriptive B4 frozen counterparts).
3. `status`: the execution status. Closed set, each admitting only these
   verdicts:

   | `status` | Meaning | Allowed `verdict` |
   | --- | --- | --- |
   | `completed` | Measured and analyzed | any measured class (not `NOT_RUN`, not null) |
   | `not_run` | Never measured (e.g. its experiment stopped after a product failure) | `NOT_RUN` |
   | `nonconforming` | Its block did not conform (e.g. a time cap): no verdict | `null` |
   | `failed` | Ran without an analyzable value (a product failure or an invalid observation) | `FAIL`, `INVALID` |

A row that is not `completed` requires a non-empty `status_reason` and
**carries no measured value**: `candidate`, `reference`, `delta_pct`, `runs`,
`candidate_ci95`, `reference_ci95` and `delta_ci95` must be absent or null.
`scenario`, `metric` and `evidence_url` stay required; `unit` and
`direction` are optional.

A `completed` row has every estimate under the schema 1 rules, except a
verdict that has no single estimate (a rule checked at every checkpoint or
observation, or a ratio whose reference is zero). Such a row carries a
non-empty `estimate_unavailable_reason` and no `delta_pct` or interval;
`candidate`, `reference` (finite, non-negative, with a `unit`) and `runs` are
optional. Rows whose reference column holds a threshold say so with
`reference_kind: "threshold"`.

Schema 2 intervals need not be 95 % intervals: `ci_method` states their
coverage, and the release page does not label them "95% CI".

The release page shows each verdict as a badge with its exact text, then the
category and status labels, and defines both. A row that is not `completed`
shows "No measurements" with its reason and no numbers, and gets no interval
plot. The badge colour only repeats what the text says, in both themes.

### Missing coverage

No overall verdict is inferred from available rows. Missing coverage must be
explained in the linked campaign report. Unsupported/no-value measurements
are published as schema 2 rows with their reason; do not invent numeric
placeholders to satisfy the table.

`--check` detects stale generated HTML. Run the site tests to validate internal
links and reject incomplete evidence. Historical corrections must be versioned
and explained, keeping earlier campaign artifacts available.

## Campaigns

`docs/data/campaigns.json` holds one entry per measurement campaign. Under the
maintainer convention in `AGENTS.md`, every campaign is reachable from the
site's navigation. The generator renders `campaigns.html` and one
`campaigns/<id>.html` page per entry. The page summarizes; the linked reports
are canonical, and it copies no measurement table.

Schema 1 (`schema_version: 1`), checked by `validate_campaigns`:

- a slug `id`, `title`, `kind`, `scope`, an exact `release` version, a
  `status` (`planned`, `in progress`, `complete`) and the `decision_url` of the
  release decision record (for v1.2.0, knotrel#182);
- `summary`: nonempty lines of text. They state outcomes as the reports
  classify them and never turn a verdict into PASS;
- `plans`: the plan and protocols, each a commit permalink;
- `attempts`: per attempt or supplement, the `candidate`, a `status`
  (`planned`, `frozen`, `collecting`, `reported`, `superseded`), the `outcome`
  as its report states it, and `documents` given as commit permalinks. A
  `reported` attempt links its report;
- `evidence`: where the canonical evidence is kept;
- optional `related`: other documents of the campaign (for v1.0.0, the
  criterion-3 evidence), each a commit permalink.

An optional top-level `history` lists cross-release documents (performance by
version, performance history). Each has a `label`, a `description` and a
commit permalink. They are rendered under "Cross-release history" on
`campaigns.html`.

A campaign page links its release page only when `docs/data/releases.json` has
that release; the public series starts at 1.0.0, so the v0.3.0 and v0.9.0
campaigns link only their decision records.

Documents migrated from knotrel on 2026-11-29 (knotrel#182) keep the body of
their last knotrel revision and open with a header that lists every approved
knotrel revision as a permalink:

- the qualification plans, as `results/<campaign>/PLAN.md` (v0.9.0, v1.0.0,
  v1.1.0 CF5, v1.2.0);
- the v1.0 criterion-3 evidence, as `results/v1.0-criterion-3/EVIDENCE.md`;
- performance by version, the performance history and the archived v0.3.0
  plan, under `history/`. Performance by version and the performance history
  are maintained here for each release (see `AGENTS.md`); the other migrated
  documents are not amended.

A comparison has one `candidate_sha`. When a qualification measured part of its
results on an earlier candidate and carried them to the released one over
unchanged paths (1.4.0: attempt 1 on `be53ba3`, re-collection R1 on `15eb118`;
1.5.0: windows 1 and 2 of attempt 1 on `f361762`, carried under amendment A16,
window 3 of attempt 3 and the paired Q3 window on `5a2d7fd`; 1.6.0: V2 on
the first candidate `833d07a`, transferred under amendment A2, Q3 and Q3P on
the final candidate `3968757`),
the comparison names the released candidate and every row names where it was
measured: `measured_on` (40-character SHA), `collection`, its `evidence_url`
and its `role`; the rows of the later collection are marked in the scenario,
and `qualification_note` explains the carry-over.

A window that the decision record publishes as diagnostic evidence although it
did not conform to the campaign's host rule (1.5.0: the paired Q3 window,
NONCONFORMING under amendment A15) is published with its classes as measured,
in the category `disclosure`, never `decisive`. Its scenario starts with
"NONCONFORMING — diagnostic only" and states the median of the paired changes
with its interval, as the decision record publishes it, and the `role` says
that it decides nothing.

A release entry may name its campaign with `campaign_page`. The release page
then links the campaign page, and a planned entry may do so as well. A planned
entry still carries no measurement. The planned 1.2.0 entry exists for this
link: it states that the qualification is in progress and lists no release that
was made.

## Engine comparisons

`docs/data/engine-comparisons.json` holds comparisons of engines on **one
build**, which the release schema cannot express (it compares a candidate with
earlier releases). The generator renders `engines.html` and one
`engines/<id>.html` page per entry; the page title and eyebrow say that it is
an engine comparison on one build, not a release comparison.

The first entry, `cluster-forest-cf5-02cba68`, is the v1.1.0 CF5
qualification (`results/v1.1.0-cf5/REPORT.md`). Regenerate it from the
analyzers' outputs, never by hand:

```sh
python3 scripts/export_cf5_site.py   # permalinks: REPORT_COMMIT in the script
python3 scripts/build_site.py
```

Schema 1 (`schema_version: 1`), checked by `validate_engines`:

- identity: a slug `id`, `title`, `kind`, `candidate_engine`,
  `reference_engines`, 40-character `candidate_sha` and `tooling_sha`,
  `campaign`, `environment`, `method` and the maintainer's `decision`;
- `report_url` and `evidence_url` must be **commit permalinks**
  (`https://github.com/<owner>/<repo>/blob|tree/<40-hex SHA>/...`), so the page
  never follows a moving branch;
- `limitations`: nonempty; the first is shown at the top of the page and on
  the index card (for CF5, the host swap limitation of decision D1);
- `families`: per workload family, the analyzer's statement against each
  reference, from the closed set of plan section 12 (`prefer cluster-forest`,
  `prefer reference`, `mixed results`, `insufficient evidence`,
  `no difference beyond the margins`, `isolated differences`), the classes of
  every metric of the family's cells (`FASTER`, `SLOWER`, `EQUIVALENT`,
  `INCONCLUSIVE`, `TIMER_LIMITED`, `SMALLER`, `LARGER`, `SIMILAR`) and the range
  of their median paired ratio (timed metrics, three significant figures; below
  1 favours the candidate engine);
- `block_counts`: every metric class per block and reference;
- `lifecycle_rules`: C1–C4 counts and **every** C3 FAIL and C4
  EXCEEDS_BUDGET run with the analyzer's numbers. A C3 FAIL requires
  `lifecycle_disposition`; the projected 30-cycle growth is labelled as a
  projection from the slope, never as measured growth.

No class or statement is converted, merged or dropped.


## External comparisons

`docs/data/external-comparisons.json` holds comparisons of Knotrel with other
systems (Neo4j, PostgreSQL), kept apart from release qualification as
`AGENTS.md` requires. The generator renders them under **Competitors**:
`competitors.html` lists the campaigns, and each campaign gets
`external/<id>.html` (overview) and `external/<id>-protocol.html` (the protocol
at a glance, rendered from the dataset). The linked plan is canonical.
`campaigns.html` points to this section, so every external campaign is
reachable from the site's navigation.

Schema 1 (`schema_version: 1`), checked by `validate_external`:

- identity: a slug `id`, `title`, `scope`, `issue_url`, `host`, `approval`,
  and a `status` from the closed set `protocol under review`, `approved`,
  `frozen`, `collecting`, `reported`;
- `summary`: nonempty lines; `protocol` and optional `related`: documents given
  as **commit permalinks**;
- `systems` (name, version, role, deployment) and `arms` (id, name, strategy
  and a `durability` class: `durable`, `non-durable` or `derived index`);
- `groups`: equivalence groups with their contract. Every arm belongs to a
  group, and a group never mixes durability classes, so the page never
  presents a comparison across contracts as like-for-like;
- `datasets` and `workloads` (a header row then rows), `metrics`, `limits`
  and a `budget` (windows, host hours, what fits the host, what needs more);
- until `status` is `reported`, the entry has **no `results` key** and states
  why in `no_results`. The result schema is added by the revision that
  publishes the first report.
- optional `paper`, only for a `reported` campaign: a paper about it. The
  generator then renders `external/<id>-paper.html`, linked from the home page,
  **Competitors** and the campaign page. `pdf` is a file in `docs/external/`;
  `data_doi` is the Zenodo DOI; `arxiv` is the identifier, or `null` until the
  paper is on arXiv. `highlights` have a `side` (`knotrel`, `other`, `split`,
  `level`) and must include both `knotrel` and `other`. Write results as
  `{macro}`: the generator fills them from
  `papers/<id>/generated/numbers.tex`, the file that the paper itself uses.

The first entry, `ext-connectivity-v1.7.0`, is the protocol of
[#15](https://github.com/knotrel/knotrel-benchmarks/issues/15) under review.
Its permalinks point to the protocol commit on its pull request branch; after
the merge, a follow-up points them to the merge commit on `main`, as for the
release campaigns.
