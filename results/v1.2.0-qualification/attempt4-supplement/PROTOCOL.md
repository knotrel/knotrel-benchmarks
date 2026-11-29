# v1.2.0 qualification, attempt 4 supplement: protocol (knotrel#182)

This is the canonical protocol for the supplement. It authorizes nothing beyond what it states.

## Authorization

The maintainer authorized this supplement on 2026-11-29, and the authorization is recorded on knotrel#182.
- **Scope:** the six K2 cells and B4 on candidate `96c0689`.
- **Binaries:** the frozen ones, with their hashes verified.
- **Rules:** the thresholds and analyzers already approved.
- **Records:** its own freeze and its own outcome.

Attempt 4 stays as reported (`../attempt4/REPORT.md`), with K2 and B4 `NOT_RUN`. The supplement
adds a separate result next to it and changes nothing in attempt 4.

Under the maintainer's convention of 2026-11-29, the supplement's documents live only in this
repository (see `AGENTS.md`):
- this protocol;
- the runner change;
- the freeze;
- the results.

The plan of record for attempt 4 is knotrel `docs/releases/v1.2.0-qualification-plan.md` §15.
It is not amended. This protocol is the supplement's plan.

## Why

Session 1 of attempt 4 stopped before B4 on the plan's disk condition (§14.11, carried by
§15.7): free space was below 2 GB. K2, the last block, never started. The campaign itself wrote
about 13 MB during the session. The space went outside it, most likely to Docker's VM image
while the Q collectors ran Postgres (`../attempt4/REPORT.md`, "Disk stop"). Neither K2 nor B4
uses Docker.

## Scope: exactly seven cells

| Cell | Block | Matrix rules |
|---|---|---|
| `K2-d4-10000`, `K2-d4-100000`, `K2-d4-1000000` | K2 | 24 pairs plus 2 warm-up pairs, `[r(7), r(18)]`, the attempt-4 margins and measurement limit |
| `K2-d16-10000`, `K2-d16-100000`, `K2-d16-1000000` | K2 | the same |
| `B4` | delegated | the frozen B4 collector (`final` profile, order seed 182400, `compact-bfs`) with its tolerances |

No other cell runs, and no complete cell is repeated. `K2-d4-1000000/update_ns` is one of
attempt 3's seven REGRESSION items. `B4-http-metrics-ops-compact-bfs-sparse-10000` is a §15.4
item.

## Binaries and inputs: frozen, verified

- **Campaign:** `evidence/v1.2.0-qualification-attempt4-96c0689-ce9cf8b`, prepared by the
  attempt-4 freeze `ce9cf8b2`. Nothing is rebuilt.
- **Binary hashes:** `binaries-sha256.txt` lists 17 binaries, and its own SHA-256 is
  `82119835958d72510f14c41d1e8135a894aaa8821181715caac63a755e6f0b68`.
  - Before collection, `shasum -a 256 -c` must pass for every binary.
  - `run_cf5.py` then compares the executables, checkouts and delegated-collector files with
    session 1's record, and refuses any difference.
- **Matrix:** `../attempt4/v120q-matrix.json`, SHA-256 `481d8208…1e68`, unchanged. The order
  seed and schedule are session 1's, restricted to the seven cells. The schedule's single
  tier-1 correctness smoke runs again.
- **B4 probes:** they carry `probes_rev` `ce9cf8b2`, not dirty. The frozen preparation's
  analyzer smoke already accepted that revision.

## Runner change

`scripts/run_cf5.py` gains `--supplement RECORD`, valid only with `--session 2`. It admits a
session 1 that stopped on the disk floor, which the runner otherwise refuses: only a cap stop
leads to a second session. The record must:
- name the matrix SHA-256;
- name exactly the session's INCOMPLETE and NOT_RUN cells;
- give a positive `cap_hours`.

Every other session-2 rule is unchanged:
- the same binaries and checkouts;
- within 14 days;
- session 1's order seed and schedule;
- one second session only: the runner writes `second-session.json` and refuses a third.

The record's SHA-256 is written into the session's `record.json`. Tests:
`scripts/tests/test_cf5.py`, `test_s9_supplement_after_a_disk_stop` and
`test_s10_supplement_record_must_match`.

`results/v1.2.0-qualification/run_supplement.sh CAMP FREEZE_SHA` wraps the run. It checks the
freeze commit, the record against the campaign, the binary hashes and the disk space before any
observation. It records host snapshots and swap counters as `run_session.sh` does.

## Freeze

The freeze is a commit that only adds `attempt4-supplement/FREEZE.json`. Its fields:
- `tooling`: the parent commit, which carries this protocol and the runner change;
- the candidate `96c068936720be02ad0e106215d5fc998ec8c0c7`;
- `attempt4_freeze`: `ce9cf8b2…`;
- the campaign name;
- `matrix_sha256`;
- `binaries_sha256_list`;
- the seven `cells`;
- `cap_hours`;
- `min_free_disk_gb_at_start`.

## Session, cap and disk

- **One session**, cap **3.0 h**. The estimate is about 2.0 h:
  - smoke 8.5 min (attempt 4);
  - K2 about 111 min (attempt 3 and the attempt-4 trial);
  - B4 about 2 min.

  With a 30 % margin that is 2.6 h.
- **Disk:**
  - at least **8 GB free at the start**, checked by `run_supplement.sh`;
  - the matrix's **2 GB floor** during the session.

  The output is a few tens of MB, and no Docker container runs. 64 GiB were free when this
  protocol was written.
- **Stop conditions**, as §14.11 and §15.7:
  - **Disk floor reached:** the remaining cells are `NOT_RUN`, and there is no further session.
  - **Cap reached:** the pair in progress completes, and the open cells are INCOMPLETE or
    `NOT_RUN`.
  - **Correctness gate failure:** the campaign FAILS.
  - **Swap activity, battery power or a thermal warning:** the supplement is NONCONFORMING, and
    no class is published.
  - **B4 analyzer refuses the run:** B4 gets no class, and the gate is not relaxed.

## Analysis, with the approved analyzers unchanged

Run with `LIFECYCLE_QUALIFICATION_ROOTS=<campaign>:<checkout>`.

- **K2:** `scripts/analyze_cf5.py --matrix attempt4/v120q-matrix.json --run <campaign>/session1
  --run <campaign>/supplement`. The analyzer's second-session path takes the seven cells from
  the supplement and keeps session 1's classes for the others unchanged.
- **B4:** `scripts/analyze_lifecycle_qualification.py <campaign>/supplement/delegated/B4-attempt1/B4`
  with these arguments:
  - `--expect-only B4`;
  - `--expect-equivalent-references` and `--expect-atomic-references`;
  - `--expect-lifecycle-engines compact-bfs`;
  - `--expect-multipliers-sha256 <window-multipliers.json>`;
  - `--expect-knotrel-rev 96c0689…`;
  - `--expect-probes-rev ce9cf8b2…`.

## Follow-ups

None are part of the supplement. If B4 `metrics-ops` sparse 10k is not PASS, FU-B4 (§15.5) is
not run here, and the item returns to the maintainer.

## Outputs

In this repository:
- `results/v1.2.0-qualification/attempt4-supplement/`:
  - `FREEZE.json`;
  - `REPORT.md`;
  - `analysis/`.
- The v1.2.0 qualification page on the public site, which links the plan, the reports and the
  evidence.

On knotrel#182: one comment with the authorization and the links. The release decision stays
there.
