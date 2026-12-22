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

## Completion (entry A5.1, 2026-12-22)

### The maintainer's decision, verbatim

As relayed by the coordinating session:

- Question: "Approvi tutti e quattro i punti, con la creazione delle copie da adesso?"
- Reply: "approvo"

The four points, as the coordinating session put them:
1. "Creare le copie mancanti." (build the missing copies);
2. "Abbassare a 30 GB la soglia di spazio libero, solo per il blocco I." (lower the free-space
   threshold to 30 GB, for block I only);
3. deleting a regenerable cargo `target/` directory of another checkout, done by the coordinating
   session and outside this campaign's files;
4. "Lanciare la prova non formale del blocco I" (launch block I's non-formal smoke run) on
   sparse-d4-100000 and sparse-d4-1000000, after a reboot. The maintainer launches it. This reply
   does not approve formal block I windows.

### The build

`addendum-a5/build_pristine.py` ran on 2026-12-22 under these conditions:
- from the A5 merge commit `951413c3fb804a3f87bdff5fb479a8c3aae99761`;
- with the frozen load tool;
- under the host lock, on an idle host.

It took about 4 minutes. Every copy stopped cleanly, and no database process was left. Free space
went from 41 to 38 GB. The copies are in the host's evidence directory
`ext-connectivity-v1.7.0/a5-pristine-2026-12-22/`, next to S0. S0 was not written.

| Copy | Tree hash (SHA-256) | Build (s) |
| --- | --- | --- |
| `neo4j-gds/fragmented-100000` | `fb1049e974a2af55ff8d820f85c8aa0074b2a9063d3ccf82c382306c370dadad` | 27.1 |
| `neo4j-gds/hub-1000000` | `5b6ed4bbec61710e3259fbf17e341856ef62b1ea95a14ad84961134ae4632bd6` | 29.6 |
| `neo4j-gds/ring-100000` | `3f31b03a6cdf308a07d029e9bf49497ad40b140345d5cf9a97ef6b09782d74b6` | 25.4 |
| `neo4j-gds/sparse-d16-100000` | `4e42e0185f8b9c7ce65fc00c28efbf362c62177c6b4a10c296b18d1810b235cd` | 25.7 |
| `neo4j-gds/sparse-d4-1000000` | `79b2209f054e070098d45ff1fbd3c1ab8544a18a9c527926a3c92b2c5feef37b` | 28.8 |
| `pg-g3/fragmented-100000` | `c8c176d1e9a530d8ddb7475254901dc16d4db859c78b0b655ee5c4db1c2a996a` | 2.9 |
| `pg-g3/hub-1000000` | `7c2218b2f6c1c81a427d6a1025637f9ec975f9bf3524dfc85d2e3491e48ee07e` | 31.3 |
| `pg-g3/ring-100000` | `d90e4632818ff7f92e69e224773e085079ce33c2e9db1bdae3dce19ca77a8c6e` | 2.4 |
| `pg-g3/sparse-d16-100000` | `fe880ad66b3e6e0767d790046a9b4257d2c18407ed29091d82be8e5684fd8a43` | 6.8 |
| `pg-g3/sparse-d4-1000000` | `b868c1453d56603ac7ff8e4380b16461c067ea9cc14183171ef1df1eac631a42` | 20.1 |

The six copies cloned from S0 hash as frozen.

[`addendum-a5/PRISTINE-A5.json`](addendum-a5/PRISTINE-A5.json) holds every hash and the build
times. Its SHA-256 is `6b200892f4dd81811987119a0851a6f868410e78e3303ab93fe17d217b87ecd6`. The
per-file list it names (`files_sha256` `93cc6632712a79cf0f2e048943a3585130439ff2bdf08c0cbfb78e4fda8b6baa`, 13,295 lines) stays on the host with the
copies.

Entry A5.1 of `FREEZE-ADDENDA.json` sets the ten tree hashes. `verify --inputs --addenda` was run
on a directory whose `pristine` links to the build. It passes with no difference, and names A5.1
for each of the ten copies.

### The block I start threshold

Block I runs no container. The 35 GB start threshold keeps a margin for the growth of the Docker
disk image, so that margin does not apply to block I.

| Window | Free space to start |
| --- | --- |
| Block I, formal or not (`MIN_DISK_GB_BLOCK_I`, `min_disk_gb(spec)`) | **30 GB** |
| Every other block | **35 GB** |

The 20 GB floor during a window is unchanged.

| File | Before | After |
| --- | --- | --- |
| scripts/run_xcomp_window.py | `242737f486d6bfc8ea69d0d19c11f4315052cc216577b2a7580aca91bb960fd4` (A4) | `06ee0154b48c4f2fa78c2f5be45e732bce34daaab79fb4ce532bd018dc75c932` |

The verify script (`c27aef5e…`, A5) and the analyzer (`d6fc87b4…`, A4) are unchanged.

### Tests

- `BlockIDiskThresholdTests` (2 tests) checks that:
  - block I starts at 30 GB and every other block at 35 GB;
  - the 20 GB floor is unchanged;
  - the preflight receives the window's threshold.
- `test_the_addenda_set_every_empty_copy` checks that, with the addenda, no copy in the freeze
  record is left at the empty tree, and that every hash A5.1 sets is non-empty.
