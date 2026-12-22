# Freeze addendum A5 of the #15 comparison (2026-12-22): block I's missing pristine copies

Status: **approved by the maintainer** on 2026-12-22 (option A), before session S6 and before any
block I window. `FREEZE.json` is not rewritten. A5 is recorded in two steps in
[`FREEZE-ADDENDA.json`](FREEZE-ADDENDA.json):
1. this entry: the verify change, and the build procedure with its script hash;
2. after the build, a completing entry with the same approval, holding the tree hashes of the ten
   copies.

## The maintainer's decision, verbatim

As relayed by the coordinating session:

- Question: "Approvi l'opzione A con il suo emendamento e, per stasera, le due finestre formali di S6
  seguite dalla prova del blocco I?"
- Reply: "io posso lasciati il computer subito, puoi fare A e S6 di seguito"

In English: the maintainer can leave the computer now, and A and S6 can be done one after the
other.

The reply names option A and S6. It does not name the block I smoke run, so the coordinating
session confirms that run separately. A5 does not cover it.

## The finding

Block I's feeder unit (PGK-F, `feeder-snapshot`) and GDS unit (N4J-GDS, `gds-projection`) start
from a clone of the arm's pristine copy (`pristine/pg-g3/<dataset>`, `pristine/neo4j-gds/<dataset>`).
Block I runs over the 8 G1 datasets.

S0 built those two kinds only for the G3 datasets: sparse-d4-10000, sparse-d4-100000 and
hub-100000. For the five others, the copies do not exist:

- fragmented-100000
- ring-100000
- sparse-d16-100000
- sparse-d4-1000000
- hub-1000000

`FREEZE.json` still lists them, through `pristine_kinds_for`, which includes block I's needs.
Their tree hash is the hash of an empty tree, because the hash of a missing directory is the hash
of an empty file list. So `verify --inputs` matched a missing copy and passed. As frozen, 10 of
the 56 units of every block I window would fail at their clone.

## The change

**Verify** (`scripts/xcomp_freeze_record.py`):
- A recorded pristine copy whose tree hash is `EMPTY_TREE`, the tree of a missing or empty
  directory, is a difference: every recorded copy is one that a window clones.
- An addendum may set a copy's tree hash with `"pristine": {"<kind>/<dataset>": tree hash}`. The
  copy must then match that hash.
- `check_addenda` refuses malformed keys.

Until the completing entry lands, `verify --inputs` fails for every session directory, with one
difference per missing copy. That is intended: no session should start while the record holds
an empty copy.

**Build procedure** ([`addendum-a5/build_pristine.py`](addendum-a5/build_pristine.py)):

1. It lists the copies the record holds as empty trees, and refuses any list other than the ten
   approved: `pg-g3` and `neo4j-gds` on the five datasets.
2. It checks that S0's existing copies of the two kinds equal the freeze record.
3. It creates a new directory. It refuses one that exists, and never writes S0.
   - `datasets` and `traces` link to S0.
   - `pristine/pg-g3` and `pristine/neo4j-gds` are real directories. The six existing copies are
     cloned in (APFS clones, no extra space) and must hash as frozen.
   - Every other pristine kind links to S0's.
4. Under the host lock, the runner's own `Products.prepare`, as S0 used it, builds each missing
   copy:
   - `pg-g3`: initdb, the G3 PostgreSQL load with the trace markers, stop;
   - `neo4j-gds`: the GDS Neo4j home, `neo4j-admin` import with markers, start, constraint, stop.
5. It writes `PRISTINE-A5.json`: the tree hash of every copy of the two kinds, the per-file list
   `PRISTINE-A5.FILES.sha256` and the time of each build.

The procedure is reproducible, but the bytes are not: a PostgreSQL or Neo4j data directory holds
timestamps and store identifiers. So the hashes are recorded once, after the build, by the
completing entry. A block I session directory then links `pristine` to the build directory's
`pristine`, which keeps every frozen copy, cloned or linked, at its frozen hash.

`--dry-run` runs steps 1–3 without creating anything. It ran on 2026-12-22 with these results:
- 10 copies to build;
- 6 to clone, all equal to the freeze record.

## Hashes (SHA-256)

| File | Before (A4) | After (A5) |
| --- | --- | --- |
| scripts/xcomp_freeze_record.py | `cf5407bd20313766e6ee592bc83c6ccf10a2cdffc7fb8c0ca0c3f80ef4bf66dd` | `c27aef5e20aca1505b40b64c309544d53dee8a1ed4ef9c123b6f7b5b99965a2d` |
| addendum-a5/build_pristine.py | – | `5a8a70f3095be75feda77e55a50feec8e4c5caa7755a366d6e1cdd59b8aa3995` |

The runner and the analyzer are unchanged at their A4 versions.

## Expected cost of the build (estimate, before it runs)

**Disk.** The estimate scales S0's copies of the same kind:

| Kind | Scaling | Estimate |
| --- | --- | --- |
| `pg-g3` | 1.37 × the G1 PostgreSQL copy of each dataset | about 2.4 GB |
| `neo4j-gds` | the G1 Neo4j copy plus about 66 MB | about 2.1 GB |
| **Total** | | **about 4.5 GB**, at most about 6 GB |

**Time.** Each load takes seconds in S0's records, so start and stop dominate:
- PostgreSQL: about 15 s per copy;
- Neo4j: about 1 min per copy.

That gives **about 10–20 minutes**, hashing included.

**Host.** The build holds the host lock and runs databases, so no session or other campaign can
run at the same time. It measures nothing, so it needs no settle wait.

## Tests

| File | What it covers |
| --- | --- |
| `test_xcomp_freeze_record.py`, 3 tests | an empty recorded copy is refused; an addendum sets a copy, which must then match it, and malformed keys are refused; a recorded copy still matches the record |
| `test_xcomp_pristine_a5.py`, 5 tests | the frozen record lists exactly the ten approved copies; another list is refused; the layout links S0 and clones the G3 copies, and refuses an existing directory; a changed S0 copy is refused; an empty copy after the build is refused |

All 182 xcomp tests pass. No product runs in any test.
