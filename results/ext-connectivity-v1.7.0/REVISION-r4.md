# Protocol revision r4 (approved): a block of real-world graphs from the literature

**Status: approved on 2026-12-19.** Proposed the same day; the maintainer answered "Approvo
entrambe" ("I approve both") to the question whether to approve r4 with its recommendations:
the induced 1M-node subgraph of `roadNet-PA` (R4-1), files kept private with only derived
statistics, checksums and results published, with citations (R4-2), the cap on formal windows
raised to 30 h (R4-3), the three downloads of section 2 and only those (R4-4), and no G2, G3 or
block I on these graphs for now (R4-5). The decisions are recorded in `PLAN.md` section 0, and
the changes to `PLAN.md` (sections 6, 11.1, 14, 16 and 18) and `REPORT_TEMPLATE.md` carry the
label "r4". The text below is the proposal as approved; nothing was measured.

The maintainer asked for an additional block of real-world graphs: two or three SNAP graphs within
the 1M-node scope, covering topologies that the generators of section 6 miss. They run the same
workloads, oracle and correctness checks as G1.

## 1. The graphs

All facts below were read from the dataset pages on 2026-12-19. File sizes come from the HTTP
headers (`Content-Length`) of the download URLs, with no download.

| Proposed id | Source graph | Topology the generators miss | Published nodes | Published edges | Largest weakly connected component | Diameter (published) |
| --- | --- | --- | --- | --- | --- | --- |
| `snap-roadpa-1m` | `roadNet-PA`, Pennsylvania road network, undirected | road network: near-planar, low and narrow degree, long distances, many dead ends | 1 088 092 (over the 1M limit; see 1.1) | 1 541 898 | 1 087 562 nodes (530 nodes in small components) | 786 |
| `snap-webgoogle` | `web-Google`, web graph of the 2002 Google programming contest, directed | web graph: heavy-tailed degrees, strong local clustering (average clustering coefficient 0.51) | 875 713 | 5 105 039 arcs | 855 802 nodes (97.7 %) | 21 |
| `snap-amazon` | `com-Amazon`, product co-purchasing ("customers who bought this also bought"), undirected, largest connected component only | community structure: dense clusters joined sparsely (clustering 0.40) | 334 863 | 925 872 | all nodes (one component) | 44 |

The generated `hub` topology (Chung–Lu) has skewed degrees but no clustering. The road network has
a much longer diameter than any generated topology except `ring`, and, unlike `ring`, real
junctions, dead ends and bridges. `com-Amazon` has communities, which none of the generators
produce.

**Negative queries.** `com-Amazon` is a single component, so negative pairs (Q−) exist only while
cuts have split it. It follows the `ring` rule of section 7.1: Q− is drawn when the oracle's
current state has a pair in different components, otherwise its weight goes to Q+l, and the
redistribution is recorded. `snap-webgoogle` (about 20 000 nodes outside the giant component) and
`snap-roadpa-1m` (530) have negative pairs from the start, in the two sub-classes Q−(small→large)
and Q−(large→small).

### 1.1 `roadNet-PA` and the 1M limit

`roadNet-PA` has 1 088 092 nodes, 8.8 % above the 1M scope of section 18. All three SNAP road
networks exceed it (`roadNet-CA` 1 965 206 nodes, `roadNet-TX` 1 379 917). The DIMACS 9th
Implementation Challenge road graphs could not be verified: their download pages at the
University of Rome returned HTTP 404 on 2026-12-19 at every address tried. They are therefore not
proposed.

**Rule proposed (recommended): a documented induced subgraph of exactly 1 000 000 nodes.**

1. Build the undirected, deduplicated graph without self-loops (section 3).
2. Let S be the nodes outside the largest component: 530 by the published counts, recomputed at
   import.
3. In the largest component, run a breadth-first search from the node with the smallest SNAP id.
   Visit neighbours in ascending SNAP id. Keep the first `1 000 000 − |S|` nodes in BFS order.
4. The dataset is the subgraph induced by those nodes plus all of S.

A prefix of a BFS order induces a connected subgraph, because every node's BFS parent comes
before it. So the largest component stays one component, and the small components (the negative
pairs) are kept whole. About 88 000 nodes (8.1 %) on the BFS frontier are removed. The cost is an
artificial boundary: frontier nodes lose neighbours, which adds dead ends and bridges. The
statistics of section 6 (components, degrees, bridges, diameter bound) are recorded and published
for the subgraph, next to the published statistics of the full graph. The subgraph is never called
`roadNet-PA` without the qualifier.

**Alternative (for the maintainer to choose instead): the whole graph,** with a scope amendment of
section 18 to "up to 1.09M nodes for this one graph". This avoids the artificial boundary, but the
1M statement then needs an exception.

Decision R4-1 below asks the maintainer to choose.

## 2. Files to download (each needs the maintainer's approval)

| # | File | Source URL | Compressed size (HTTP `Content-Length`, 2026-12-19) | Last-Modified | Uncompressed size |
| --- | --- | --- | --- | --- | --- |
| 1 | `roadNet-PA.txt.gz` | https://snap.stanford.edu/data/roadNet-PA.txt.gz | 9 945 340 bytes (9.9 MB) | 2009-12-03 | not published; estimated about 50 MB, recorded at download |
| 2 | `web-Google.txt.gz` | https://snap.stanford.edu/data/web-Google.txt.gz | 21 168 784 bytes (21.2 MB) | 2009-12-03 | not published; estimated about 75 MB, recorded at download |
| 3 | `com-amazon.ungraph.txt.gz` | https://snap.stanford.edu/data/bigdata/communities/com-amazon.ungraph.txt.gz | 4 501 435 bytes (4.5 MB) | 2012-04-17 | not published; estimated about 13 MB, recorded at download |

**Total: 35 615 559 bytes (35.6 MB) compressed, about 140 MB uncompressed.** The community files
of `com-Amazon` (`com-amazon.all.dedup.cmty.txt.gz`, `com-amazon.top5000.cmty.txt.gz`) are not
needed and are not downloaded.

**Verification at download.**

- The `Content-Length` must match this table. A mismatch stops the import and goes back to the
  maintainer.
- SNAP publishes no checksums. The SHA-256 of each downloaded file is therefore computed at
  download and frozen in `datasets/<id>.json` and in the freeze record. From then on, any import
  checks it.
- The downloads go to the campaign's evidence directory on the host, never to this repository.

**Terms of use.**

- Neither the dataset pages nor the SNAP index state a licence or terms of use (checked on
  2026-12-19). The index asks users to cite the collection: J. Leskovec and A. Krevl, *SNAP
  Datasets: Stanford Large Network Dataset Collection*, http://snap.stanford.edu/data, June 2014.
- The dataset pages cite:
  - `roadNet-PA` and `web-Google`: J. Leskovec, K. Lang, A. Dasgupta, M. Mahoney, "Community
    Structure in Large Networks: Natural Cluster Sizes and the Absence of Large Well-Defined
    Clusters", *Internet Mathematics* 6(1), 29–123, 2009 (`web-Google` also cites the Google
    Programming Contest, 2002);
  - `com-Amazon`: J. Yang and J. Leskovec, "Defining and Evaluating Network Communities based on
    Ground-truth", ICDM 2012.

**Proposed use, within that silence:**

- The files and their canonical CSVs are not republished. They stay on the host and in the
  private evidence archive.
- The public site and the report publish only derived statistics, checksums and results, with
  these citations.

The maintainer decides whether this is acceptable (decision R4-2).

## 3. From the download to the canonical CSV

The SNAP files are plain-text edge lists:

- lines starting with `#` are comments;
- every other line holds two non-negative integer node ids separated by whitespace (SNAP's
  documented layout, checked line by line at import).

The importer checks this format strictly. A line that is not exactly two integers fails the
import; it is never skipped.

| Step | Rule |
| --- | --- |
| 1. Parse | read the gzip stream; record the comment header, the number of data lines and the SHA-256 of the compressed file |
| 2. Undirect | take each line `u v` as the unordered pair {u, v}; for `web-Google` this drops arc direction, and a reciprocal pair of arcs becomes one edge |
| 3. Self-loops | drop lines with `u = v`, counted |
| 4. Duplicates | keep each unordered pair once, counted (road files can list an edge in both directions) |
| 5. Subgraph | only `snap-roadpa-1m`, rule 1.1 |
| 6. Relabel | nodes sorted by SNAP id get dense indices 0…n−1. Each index then gets its external id from the same seeded identifier permutation as `xcomp gen`, so node ids look alike in every dataset, and no product benefits from small or dense ids. The SNAP id ↔ external id map is written next to the dataset, with its SHA-256. |
| 7. Canonical files | `nodes.csv` (one id per line, sorted) and `edges.csv` (`source,target` with `source < target`, sorted by `(source, target)`), as in section 6 |
| 8. Record | `datasets/<id>.json` holds: the source URL, the download's size and SHA-256; the counts of data lines, self-loops and duplicates removed; the subgraph rule if any; the seed; the importer version; the SHA-256 of both CSVs; and the statistics of section 6 |

**Checks.**

- The published node and edge counts must be reproduced:
  - nodes before the subgraph rule;
  - edges after steps 2–4 for the two undirected graphs.

  A difference is reported to the maintainer before the freeze, never adjusted silently.
- For `web-Google`, the published figure counts directed arcs. The undirected edge count is
  measured at import and published; about 4.3 million is expected.
- The independent Python oracle recomputes the canonical files and the statistics from the
  download, as it does for generated datasets.

**Frozen identities.** The SHA-256 of the download, of `nodes.csv`, of `edges.csv` and of the id
map, the importer version and the seed. Traces are generated from the canonical files with frozen
seeds, and their SHA-256 is frozen as well.

## 4. Workloads, oracle and checks

The same as G1: the query classes of section 7.1, the updates, batches and bridge sequence of 7.2,
the stages of 8.1 (all except L), the oracle and state-aligned checks of section 10, and the
analysis of section 12.

**Churn on a real graph (our own choice).** We found no source we can cite precisely on how
benchmarks of dynamic connectivity treat deletions on real graphs. The rule below is our own
choice and is reported as such. The generators' rules (7.3) do not apply, because a real graph has
no generating model. Linking uniformly chosen absent pairs would add random long-range shortcuts:
a few hundred of them collapse a road network's distances and replace the topology under test.

**Restore rule (all three graphs):**

- **Cut:** a uniformly chosen present edge (random deletion).
- **Link:** a uniformly chosen edge among those cut and not yet restored. Every intermediate graph
  is therefore a subgraph of the real one.
- **Bound:** at most 4 096 cuts outstanding. At the bound the next update is a link; with none
  outstanding, it is a cut. 4 096 edges are at most 0.44 % of the smallest graph's edges
  (`com-Amazon`), so the stationary graph stays the real one minus a small random sample.

**Bridge-targeted deletions** come from the existing bridge sequence of stage U and the Q-br class
of the mixes (7.1, 7.2). There the oracle picks a bridge of the current graph, cuts it, queries
across it, relinks it and queries again. These graphs have far more bridges than the generated
ones, because of dead ends in the road network and pages with one link in the web graph. Their
number is recorded per dataset. Random and bridge-targeted deletions are therefore both measured,
in separate stages and classes, and never pooled.

**Expected behaviour, stated before measurement.**

- On `snap-roadpa-1m`, long-distance positive queries (Q+l) cross hundreds of hops. PG-CTE is
  expected to hit the 2 s per-transaction timeout there, as it did on 1M generated graphs in S0.
- The approved rule for an arm with no holding rate (8.1, r3) then applies. Timeouts, success rate
  and correct throughput are reported, and latencies take no part in ratios.

## 5. Arms, groups, stages, rounds, windows

**Block G1-R (proposed):**

| | Setting |
| --- | --- |
| Arms | the G1 arms: K-CF-D, PG-CTE (with PG-BFS in the same observation), N4J-CY |
| Datasets | `snap-roadpa-1m`, `snap-webgoogle`, `snap-amazon` |
| Stages | all of 8.1 except L; PG-BFS: R1, R16, M1 |
| Rounds | 6 per dataset (each permutation of the three arms once, Williams design, 11.2) |
| Windows | 3, one per dataset, each under the 75-minute cap |
| Rates | R_low, R_high and R_low_u from a calibration on each graph before the freeze (section 7) |

G1-R is analysed as its own block. Its datasets are never pooled with generated datasets in an
aggregate; each statement is per dataset (12.3).

**Not proposed:**

- **G2 and G3.** Each would add 2–3 windows per graph (at least 1 h each, with the feeder
  snapshot of up to 4.3 million edges for G3), and the cap (section 6) has no room.
- **Block I** (import and cold start). The restore-and-start of each observation records start to
  ready descriptively, as for every dataset.
- **The internal control K.**

These can be proposed after the core report if the maintainer wants them.

## 6. Budget

**Host time.**

| Item | Time |
| --- | --- |
| tooling (development, no windows): importer, restore churn rule, traces from a canonical CSV instead of a generator triple, Python oracle cross-check, tests | — |
| download, verification, import, statistics and pristine copies for the three G1 arms (non-formal) | ≈ 0.5 h |
| S1 additions before the freeze: rate calibration of the three G1 arms on each graph (≈ 8 min per arm and graph), and one SMOKE observation round on `snap-webgoogle`, the largest | ≈ 1.2 h + ≈ 0.7 h |
| **non-formal total** | **≈ 2.4 h** |
| formal: 3 G1-R windows × (≈ 69 min measured + 15 min overhead) | **≈ 4.2 h** |

**Impact on the cap.** The core matrix's formal windows are ≈ 22.6 h, and the 26 h cap was set for
them. Adding G1-R gives ≈ 26.8 h, over the cap without any spare. With the two spare windows
(2.8 h) it reaches ≈ 29.6 h. Decision R4-3 offers three ways:

| Option | Formal windows | Formal total | Spares |
| --- | --- | --- | --- |
| **(a) raise the cap to 30 h (recommended)** | 22 | ≈ 26.8 h | two, up to ≈ 29.6 h |
| (b) keep 26 h and drop one graph (keep road and web) | 21 | ≈ 25.4 h | none left under the cap |
| (c) run G1-R as a separate block after the core report, with its own cap of 6 h | 19 + 3 | 22.6 h + 4.2 h | core keeps its spares |

At 5 windows per session, G1-R adds about one session to the calendar.

**Disk** (S0 measurements per edge: PostgreSQL about 250 B, Neo4j about 340 B and Knotrel about
29 B in the pristine copies, about 620 B in total; 6.7 million edges across the three graphs):

| Item | Size |
| --- | --- |
| downloads (compressed; kept, they are the source of truth) | 36 MB |
| uncompressed downloads (transient during import) | ≈ 140 MB |
| canonical CSVs and id maps | ≈ 0.35 GB |
| traces (≈ 186 MB per dataset in S0) | ≈ 0.6 GB |
| pristine copies for the three G1 arms | ≈ 4.1 GB |
| working copy during a window (the largest graph, transient) | ≈ 2.7 GB, already within section 16's transient peak |
| evidence and raw records (S0 projection: ≈ 0.75 GB per window uncompressed) | ≈ 2.3 GB uncompressed |
| **total added** | **≈ 7.5 GB** |

Free space was 53 GB on the volume on 2026-12-19. Section 16's thresholds stay: start at 35 GB
free, stop floor 20 GB. The archiving cycle between sessions keeps the start threshold.

## 7. S1 checks needed before the freeze

| Check | Rule |
| --- | --- |
| R4-S1 import | published counts reproduced (section 3); Python oracle agrees on both CSVs and the statistics |
| R4-S2 traces | restore rule respected (no edge outside the real graph ever linked; at most 4 096 outstanding); the Q− redistribution of `snap-amazon` recorded; bridge counts recorded |
| R4-S3 rates | the ramp of each G1 arm on each graph; the r3 rules for an arm with no holding rate and for p95 sample sizes applied |
| R4-S4 smoke | one SMOKE round on `snap-webgoogle`: every answer correct; window length projected under the 75-minute cap |

The results go to the maintainer with the other S1 results before the freeze (A10).

## 8. Decisions for the maintainer

| # | Decision | Recommendation |
| --- | --- | --- |
| R4-1 | road network: induced 1M-node subgraph of `roadNet-PA` (rule 1.1) or the whole graph with a scope exception | the subgraph |
| R4-2 | terms of use: no licence is stated; files kept private, only derived statistics, checksums and results published, with citations | accept |
| R4-3 | cap: (a) 30 h, (b) 26 h with two graphs, (c) separate block | (a) |
| R4-4 | approve the three downloads of section 2, file by file | approve after R4-1 to R4-3 |
| R4-5 | G2, G3 and block I on these graphs | not now |

**Approved on 2026-12-19:** every recommendation above (R4-1 the subgraph, R4-2 accept, R4-3 (a)
30 h, R4-4 the three downloads, R4-5 not now).

## 9. Text changed in `PLAN.md` and `REPORT_TEMPLATE.md`

- **PLAN 6:** a new subsection, "Real-world graphs (r4, proposed)".
- **PLAN 11.1:** a G1-R row in the block table.
- **PLAN 14:** G1-R rows and the cap options.
- **PLAN 16:**
  - the sentence "No external dataset is downloaded: every dataset is generated" is replaced, once
    approved, by verified downloads with frozen checksums;
  - the three files are added to the download table;
  - the disk added by G1-R.
- **PLAN 18:** "graphs above 1M nodes" now qualifies the induced road subgraph, and real graphs
  are not representative of other graphs in their family.
- **PLAN, Revisions:** an r4 row, marked proposed.
- **REPORT_TEMPLATE:** sections 1, 2, 4 and 9 cover G1-R: sources, citations, conversions, the
  subgraph rule, and the statement that G1-R results hold for those graphs only.
