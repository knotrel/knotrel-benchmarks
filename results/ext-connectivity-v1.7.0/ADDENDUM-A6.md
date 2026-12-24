# Freeze addendum A6 of the #15 comparison (2026-12-22): block I after its smoke run

Status: **approved by the maintainer** on 2026-12-22, in two separate approvals, after block I's
non-formal smoke run and before any formal block I window. `FREEZE.json` is not rewritten. Entry A6
of [`FREEZE-ADDENDA.json`](FREEZE-ADDENDA.json) records both approvals and the hashes.

## The maintainer's decisions, verbatim

The coordinating session relayed both decisions.

**1. The import limit and the retest (change 1 below).** The reply:

> "alza il limite con un emendamento e riprova quel caso"

In English: raise the limit with an addendum, and retest that case.

The maintainer gave this reply before any value was proposed. It answered a message offering two
options:
- raise the limit with an addendum and retest only that case;
- keep the frozen configuration and publish the failure.

The coordinating session then told the maintainer the value: 400 MiB, on the two 1M datasets only.
It also told them that the retest covers both graphs and needs a reboot.

**2. Block I in the repeat-time check (change 2 below).** The question was asked and approved
separately, on 2026-12-22:

> Question: "Approvi che nel blocco I una prova non valida si ripeta solo se resta tempo entro i 75
> minuti, contando 60 secondi a prova più i margini già in uso?"
>
> Reply: "Approvo"

In English, the question was: in block I, should an invalid unit be repeated only if time remains
within the 75 minutes, counting 60 seconds per unit plus the margins already in use? The answer:
"I approve".

## The smoke run and its failure

The non-formal smoke run (2026-12-22, window `smoke-i-sparse-d4`, commit `bdbdc948`) ran the 7
block I systems on sparse-d4-100000 and sparse-d4-1000000: 14 units in 261.5 s.
- Status COMPLETE, conformity CONFORMING.
- No swap, no INVALID unit, no repeat.

**13 units are OK.**
- Every first answer is correct, with 0 mismatches. N4J-GDS also answers correctly after its
  restart.
- Every system that keeps data kept all of its edges after a clean restart.
- K-M (standalone) kept none, as designed.

**PGK-F on sparse-d4-1000000 FAILED.** The cause:
- The PostgreSQL feeder bootstraps Knotrel with its whole graph image in one
  `POST /v1/feeder/import`.
- Knotrel's `KNOTREL_MAX_IMPORT_BODY_BYTES` defaults to **64 MiB** (67,108,864 bytes), and no
  frozen configuration file set it.
- Knotrel answered HTTP 413 `payload_too_large`, and the feeder exited with code 4: "the graph
  image exceeds Knotrel's KNOTREL_MAX_IMPORT_BODY_BYTES".

The window's status (COMPLETE) does not show a FAILED unit. The record of the failure stays
intact on the host (`smoke-i-2026-12-22/SESSION-RECORD.md`).

**Other Knotrel arms are not affected.** K-D and K-M load through the load tool's `/v1/batch`
requests of 1,024 operations, each well under the fixed 1 MiB body limit of every route other than
import. The import limit does not apply to them.

## Image sizes

These sizes are **computed, not measured on the wire**.
[`addendum-a6/image_size.py`](addendum-a6/image_size.py) computes the size of the import body
byte for byte. It follows the feeder's serializer (`integrations/postgres-feeder/src/knotrel.rs`,
`import`) at the frozen core commit:
- compact JSON;
- every node active, written as a string;
- every edge enabled, written as `{"source","target"}`;
- the nodes are the dataset's plus the trace markers, as in the G3 load.

The other fields of the body are bounded by 1,024 bytes. The output is
[`addendum-a6/IMAGE-SIZES.jsonl`](addendum-a6/IMAGE-SIZES.jsonl).

| Dataset | Nodes | Edges | Image (MiB) | Over 64 MiB |
| --- | ---: | ---: | ---: | --- |
| sparse-d4-10000 | 10,002 | 20,000 | 1.42 | no |
| ring-100000 | 100,002 | 100,000 | 8.17 | no |
| fragmented-100000 | 100,002 | 149,000 | 11.15 | no |
| sparse-d4-100000 | 100,002 | 200,000 | 14.25 | no |
| hub-100000 | 100,002 | 400,000 | 26.40 | no |
| sparse-d16-100000 | 100,002 | 800,000 | 50.73 | no |
| **sparse-d4-1000000** | 1,000,002 | 2,000,000 | **142.47** | **yes** (failed in the smoke run) |
| **hub-1000000** | 1,000,002 | 4,000,000 | **264.07** | **yes** |

The smoke run agrees with these sizes: the 100k unit passed and the 1M unit failed. An earlier rough
estimate of about 269 MiB for hub-1000000 is replaced by the computed 264.07 MiB. The retest shows
whether both images are accepted under the new limit.

Every formal block I window would lose 2 of its 56 units with the default: PGK-F on
sparse-d4-1000000 and on hub-1000000.

## The changes

### 1. PGK-F's import limit, only where its image needs it

The new file [`config/knotrel/pgk-f-import.env`](config/knotrel/pgk-f-import.env) sets
**`KNOTREL_MAX_IMPORT_BODY_BYTES=419430400` (400 MiB)**.

**Value.** The largest image is hub-1000000's: 276,902,419 bytes including the bound on the other
fields. Times a margin of 1.5, that is 396.1 MiB, rounded up to 400 MiB. That is below the
product's documented maximum of 512 MiB.

**Scope.** The runner adds the file only for **PGK-F's block I units on sparse-d4-1000000 and
hub-1000000** (`IMPORT_LIMIT_DATASETS`, `knotrel_env(..., import_dataset)`). It applies at the
first import and at the import that follows the restart.

Unchanged:
- every other unit, arm and block;
- the G3 windows, with `pgk-f.env` as frozen;
- every window already collected.

**Effect.** A larger limit does not change the import itself: Knotrel reserves the body's declared
length, not the limit. What changes is that these two images are accepted instead of refused. The
units time a single import of 142 MiB and 264 MiB.

**Disclosure.** A user with a graph this large must raise the limit too. Above 512 MiB, the feeder
cannot bootstrap the graph.

The final report must state, in its sections 2, 5 and 9:
- the default limit;
- the value used, and where;
- the smoke failure and its cause;
- that users must raise the limit.

[`REPORT_TEMPLATE.md`](REPORT_TEMPLATE.md) now carries this requirement.

**Retest.** The approved retest is non-formal: PGK-F on sparse-d4-1000000, and on hub-1000000,
whose image also exceeds the default. It runs before any formal block I window.

### 2. Block I in the repeat-time check (A2)

Addendum A2 left block I out of its repeat-time check until the smoke run gave an estimate. The 13
OK units give one:
- every system on both sizes, except PGK-F at 1M;
- the longest unit took 35.2 s (N4J on sparse-d4-1000000).

A6 plans each block I unit at **`BLOCK_I_UNIT_S` = 60 s**, which leaves room for hub-1000000's
twice larger graph, plus A2's allowance of 120 s.

As in A2:
- a repeat of an INVALID unit runs only if the time left covers it, the units still planned, the
  closing and the margin;
- otherwise it is recorded in `skipped_repeats`.

The check counts:

| Item | Time |
| --- | --- |
| The repeat | 60 s + 120 s = 180 s |
| Each ordinary unit still planned | 180 s |
| Closing | 90 s |
| Margin | 120 s |

Repeats run after every ordinary unit of the window, so the usual case has no unit left and needs
**390 s** (180 + 90 + 120). Each ordinary unit still planned would add 180 s. The test checks the
390 s case (`test_a_late_block_i_repeat_fits_and_an_early_one_does_not`). Before A6, block I
repeats had no time check.

**Limits of the estimate.** The smoke run had no hub-1000000 unit and no PGK-F unit at 1M. Their
times are estimates until the retest and the first formal window.

### 3. Verify checks files an addendum adds

The new addenda field `"new_files"` lists files of the checkout that no frozen record holds, with
their SHA-256. `verify` checks each one like a frozen file. A6 lists the new configuration file
there.

## Hashes (SHA-256), as recorded in `FREEZE-ADDENDA.json`

| File | Before | After (A6) |
| --- | --- | --- |
| scripts/run_xcomp_window.py | `06ee0154b48c4f2fa78c2f5be45e732bce34daaab79fb4ce532bd018dc75c932` (A5.1) | `6b418d0fad3e9b6c5edf867aebf688cf2ffa67076716f69f8b5505ff78fcf59e` |
| scripts/xcomp_freeze_record.py | `c27aef5e20aca1505b40b64c309544d53dee8a1ed4ef9c123b6f7b5b99965a2d` (A5) | `795f81648ec43a9661e79c38e5128cc97d429cf9cf1552564937081e266ab3b2` |
| REPORT_TEMPLATE.md | `81f2a9353507e6b7a0a820421f3a2f567502f2c252cdb61f3c2ee9215752d9d6` (frozen) | `67f72a8f1cd3c810a6d684e91ec669373603f4b348daca14fcf3d508dc047f44` |
| config/knotrel/pgk-f-import.env (new) | – | `1b0acbf826772b1cf9755ef5ecf9fbcedaa2cd9ae0823cc55475a898ddd7b9ae` |
| addendum-a6/image_size.py | – | `d797bd8db90e84b2562e9122265cbdde7f6d59d245ceea98c6da5a5e5d72c9b6` |
| addendum-a6/IMAGE-SIZES.jsonl | – | `f5c962837a5d91d235effa13c0884228bbf00f5950c564bcac6f8ee4a6dba929` |

The analyzer is unchanged at A4 (`d6fc87b4…`).

`verify --inputs --addenda` passes with this checkout, with 0 problems: A6 is applied to the
runner, to verify, and to the new configuration file.

## Tests

**`BlockIAddendumA6Tests`** (7 tests) checks that:
- PGK-F gets 400 MiB on the two 1M datasets only, and not on the six others; no other Knotrel arm
  gets it;
- the datasets over 64 MiB in `IMAGE-SIZES.jsonl` are exactly `IMPORT_LIMIT_DATASETS`, and the
  value covers 1.5 times the largest image without exceeding 512 MiB;
- every Knotrel start of a block I unit passes its dataset;
- a block I unit costs 60 s in the check;
- a late block I repeat fits and an early one does not;
- the repeat loop no longer exempts block I.

**`test_new_file_of_an_addendum_is_checked`** checks that an added file is checked, and refused
when it differs, is missing or has a malformed path.

All 192 xcomp tests pass. No product runs in any test.
