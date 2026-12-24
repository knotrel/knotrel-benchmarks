# Freeze addendum A3 of the #15 comparison (2026-12-21): extension of A1

Status: **approved by the maintainer** on 2026-12-21, after session S3 and before its formal
analysis. A3 extends [addendum A1](ADDENDUM-A1.md). It changes only the analyzer.
`FREEZE.json` is not rewritten. The chain of approved replacements in
[`FREEZE-ADDENDA.json`](FREEZE-ADDENDA.json) gains the A3 entry.

## The maintainer's decision, verbatim

As relayed by the coordinating session:

- Question: "Approvi l'estensione dell'emendamento A1 alle fasi con meno di due campioni, con test
  di regressione e nuovi hash dell'analizzatore registrati?"
- Reply: "Approvo"

In English: the extension of addendum A1 to stages with fewer than two samples is approved, with
regression tests and the new analyzer hashes recorded.

## Why

A1 covered the runner's `insufficient_samples` record only for stages shorter than the 0.2 s
sampling interval. The sampler's spacing varies: in the affected observation of S3, gaps reached
0.27 s. So a longer stage can also hold a single sample. In S3, the U-bridge stage of
`f-g1-sparse-d4-10000`, observation `00-PG-CTE-r3`, lasted 0.343 s with one sample, and the A1
analyzer stopped on it (`s3-2026-12-21/analysis-a1/README.md` on the host). It is the only OK
observation of S3 in this case.

What actually prevents CPU, memory and client-limit figures is the number of samples, not the
stage's length. Each figure is a difference or a median between at least two samples. The runner
writes the record exactly when a stage holds fewer than two.

## The change (`scripts/analyze_xcomp.py`, `short_stage`)

- **Covered:** every `insufficient_samples` record with fewer than two samples, whatever the
  stage's length.
- **Values:** every resource metric of such a stage (`SHORT_STAGE_METRICS`) stays not available:
  `null` with a reason, never 0. Its `client_limited` stays `null`, with the same reason.
- **Reason text:**
  - "stage shorter than one sampling interval: not available" below 0.2 s, unchanged from A1;
  - "fewer than two resource samples in the stage: not available" at 0.2 s or more.
- **Still rejected as malformed input:** an `insufficient_samples` record claiming two samples or
  more, a negative or non-integer sample count, or a malformed duration.
- Every other metric is unchanged.

## Analyzer versions (SHA-256 of `scripts/analyze_xcomp.py`)

| Version | SHA-256 |
| --- | --- |
| frozen (`FREEZE.json`) | `c75839c71a50956fe0ef4d3ea3da4b1e8ae8959eb3266a4936fff8959c3e2c23` |
| A1 (#161) | `f0cfb7ce49222ee876f2e1d7334acaa96c98c29686b3f4db450708496c86f0a0` |
| A3 (this addendum) | `4901c6684007f7b1a6ae242cd6fd31af709b778029521ae2720d3d51c98ddc4e` |

`xcomp_freeze_record.py verify --addenda` accepts only the end of the chain: frozen, then A1, then
A3. The A1 version is now an intermediate version and is refused for a later session.

## Regression tests (`scripts/tests/test_xcomp_analyze.py`, class `AddendumA1Test`)

- A stage of exactly 0.2 s, and one of 0.343 s, with one sample: resource metrics `null` with
  `FEW_SAMPLES_REASON`, `client_limited` `null`.
- The same campaign with a 0.343 s single-sample stage and with full records: every other cell is
  identical.
- Two samples, at 0.12 s or 0.5 s: still malformed input.
- A non-integer or negative sample count: still malformed input.
- The A1 tests below 0.2 s are unchanged and pass.

## Metrics already computable are unchanged

- **Synthetic campaign** (`addendum-a1/make_fixture.py`): the A1 and A3 analyzers give
  byte-identical JSON and Markdown.
- **S2:** the A1 and A3 analyzers give byte-identical outputs, equal to the recorded S2 analysis:
  `analysis.json` `86a30fa3c791565d583e56b37f82b520620a6b75a0b3ee3a0aead017e0790fd0`,
  `analysis.md` `2496171c9233bb18b4ed3fc052b047f22264caa2f565e2470aae5fb83870bbd0`. Every short
  stage of S2 is under 0.2 s.
- **S3:** the A1 analyzer cannot read S3. It ran on a scratch copy in which only the 0.343 s record
  was given a 0.1 s duration; the A3 analyzer ran on S3 itself. Results:
  - `addendum-a1/compare.py`: 1,561 cells compared, 0 differ;
  - exclusions, windows, the other sections and all 12 statements are identical;
  - apart from the run path, the two complete outputs differ only in the reason text of that one
    stage.
