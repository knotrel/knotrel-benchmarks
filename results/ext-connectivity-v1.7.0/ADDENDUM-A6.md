# Freeze addendum A6 of the #15 comparison (2026-12-22): block I after its smoke run

Status: **proposed. It awaits the maintainer's approval** of the configuration fix below. Its
entry in [`FREEZE-ADDENDA.json`](FREEZE-ADDENDA.json) is added, with the approval verbatim, only
once the maintainer has approved it.

Until then, `verify` refuses every session directory, because the runner differs from its A5.1
version. So no window can run with an unapproved change. `FREEZE.json` is not rewritten.

`FREEZE.json` freezes block I with the status "smoke pending". Its rule: "A fix it requires is made
by a recorded freeze addendum, with its own runner hash for the block I windows only". Addendum A2
left block I outside its repeat-time check until the smoke run set an estimate. A6 does both:
- it ends the "smoke pending" status;
- it sets that estimate;
- it adds the one fix the smoke run showed to be needed.

## The smoke run (non-formal, 2026-12-22)

The maintainer approved it on 2026-12-22 (point 4 of "approvo", entry A5.1) and launched it.

**Window.** `smoke-i-sparse-d4` ran the 7 block I systems on sparse-d4-100000 and
sparse-d4-1000000, 14 units, from commit `bdbdc948`.
- Duration: 261.5 s.
- Status COMPLETE, conformity CONFORMING.
- No swap, no INVALID unit.
- The only gate wait: 29.2 s, at the start of the window.

**Units, in substance.**
- 13 units are OK. Every first answer is correct, with 0 mismatches; N4J-GDS also answers correctly
  after its restart.
- Every system that keeps data kept all of its edges after a clean restart. K-M (standalone) kept
  none, as designed.
- **PGK-F on sparse-d4-1000000 FAILED.** The PostgreSQL feeder sends its whole graph image to
  Knotrel in one import request. At 1M nodes and 2M edges the image is about 149 MiB. Knotrel
  refused it with HTTP 413 `payload_too_large`, because `KNOTREL_MAX_IMPORT_BODY_BYTES` defaults
  to 64 MiB.
  - hub-1000000's image (about 269 MiB) would fail the same way.
  - The 100k images (about 15 MiB) pass, so G3, which ran at 100k, was not affected.

The record, unit table and hashes are on the host, with the run's evidence
(`smoke-i-2026-12-22/SESSION-RECORD.md`).

**Finding about Knotrel.** With product defaults, Knotrel's PostgreSQL feeder cannot bootstrap a
graph of 1M nodes and 2M edges or more. The feeder's documentation says graph size is bounded by
this limit. The finding stays in the campaign's results whatever the fix, and the failed smoke unit
stays as evidence.

## The changes

### 1. PGK-F's import limit in block I only

The new file [`config/knotrel/pgk-f-import.env`](config/knotrel/pgk-f-import.env) sets
`KNOTREL_MAX_IMPORT_BODY_BYTES=536870912` (512 MiB). That is the documented maximum of this stable
operator setting, and gives about 1.9 times the size of hub-1000000's image.

The runner adds this file for PGK-F's block I units only (`KNOTREL_IMPORT_ENV`,
`knotrel_env(..., block_i=True)`):
- for the snapshot import;
- for the snapshot import's rerun after the restart.

These keep their frozen configuration:
- G3 windows, with `pgk-f.env` as frozen;
- every other Knotrel arm. K-D and K-M load through the load tool, not the feeder route, so the
  limit does not apply to them.

**Effect on the measurement.** A 1M PGK-F unit then times an import of 150–270 MiB in one request.
That is how the feeder works, and it is reported as such.

**Alternative, if the maintainer prefers.** Keep the default limit and record the two 1M PGK-F
units of each window as FAILED, a product limit with defaults. The three formal windows would
then have 54 usable units of 56.

### 2. Block I in the repeat-time check (A2)

Block I has no stage plan, so A6 plans each unit at `BLOCK_I_UNIT_S` = 60 s, plus A2's
`OBS_ALLOWANCE_S` of 120 s: 180 s per unit in the check.
- The smoke run's longest unit took 35.2 s (N4J on sparse-d4-1000000).
- hub-1000000 has twice the edges.

As in A2:
- a repeat of an INVALID unit runs only if the time left covers it, the units still planned, the
  closing and the margin;
- otherwise it is recorded in `skipped_repeats`.

Repeats run at the end of the window, so a late repeat needs 510 s:

| Part | Time |
| --- | --- |
| Unit | 60 s |
| `OBS_ALLOWANCE_S` | 120 s |
| `CLOSE_ALLOWANCE_S` | 90 s |
| `REPEAT_MARGIN_S` | 120 s |
| **Total** | **390 s**, with 120 s more per unit still planned |

Before A6, block I repeats had no time check.

### 3. Verify checks files an addendum adds

The new addenda field `"new_files": {"<path in the checkout>": sha256}` lists files no frozen record
holds. `verify` checks each one like a frozen file: missing or different is a problem. A6 lists
`config/knotrel/pgk-f-import.env` there.

## Estimate of a formal block I window (56 units)

From the smoke run's unit times:

| Dataset | Basis | Estimate |
| --- | --- | ---: |
| sparse-d4-10000, sparse-d4-100000, sparse-d16-100000, ring-100000, hub-100000, fragmented-100000 | the 100k sum, 77.9 s each | about 470 s |
| sparse-d4-1000000 | the 1M sum, 105.5 s, plus a PGK-F unit with the 149 MiB import (about 30–60 s) | 135–165 s |
| hub-1000000 | about twice sparse-d4-1000000 | 270–330 s |
| **Total** | | **about 15–16 min of units** |

With the window's opening and closing, a formal window takes **about 17–25 minutes**, against its
75-minute maximum.

The three windows f-i-rep1..3 fit in one session, after one settle wait: **about 1–2.5 hours** in
all. They need no split.

## Hashes (SHA-256)

| File | Before | After (A6) |
| --- | --- | --- |
| scripts/run_xcomp_window.py | `06ee0154b48c4f2fa78c2f5be45e732bce34daaab79fb4ce532bd018dc75c932` (A5.1) | `407ef46f29a4525b51ac6f38948b71aa81ddb1461eff05e4c84389af35b9ceba` |
| scripts/xcomp_freeze_record.py | `c27aef5e20aca1505b40b64c309544d53dee8a1ed4ef9c123b6f7b5b99965a2d` (A5) | `795f81648ec43a9661e79c38e5128cc97d429cf9cf1552564937081e266ab3b2` |
| config/knotrel/pgk-f-import.env | – | `575dc4d37931c9cddaaaffa41fbead05bf53f42e583b66870eab23ed3df9a97c` |

The analyzer is unchanged at A4 (`d6fc87b4…`).

## Tests

**`BlockIAddendumA6Tests`** (5 tests) checks that:
- PGK-F gets the 512 MiB limit in block I only, and no other Knotrel arm gets it;
- every Knotrel start of a block I unit passes the block I flag;
- a block I unit costs 60 s in the check;
- a late block I repeat fits and an early one does not;
- the repeat loop no longer exempts block I.

**`test_new_file_of_an_addendum_is_checked`** checks that an added file is checked, and refused
when it differs, is missing or has a malformed path.

All 191 xcomp tests pass. No product runs in any test.
