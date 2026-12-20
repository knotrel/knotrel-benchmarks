# R4: real-world graphs imported, checks R4-S1 and R4-S2 (#15)

**Non-formal preparation, not a measurement.** Protocol revision r4 (`../REVISION-r4.md`) was
approved on 2026-12-19, with decisions R4-1 to R4-5. This report records:

- the three approved downloads;
- the canonical datasets built from them;
- the traces;
- the checks R4-S1 (import) and R4-S2 (traces).

No product was started and no window was opened. R4-S3 (rates) and R4-S4 (smoke) are scheduled
in the last section.

**Raw files stay off this repository and private (R4-2).** The downloads, the canonical CSVs, the
id maps and the traces are on the host under
`evidence/ext-connectivity-v1.7.0/r4-snap/`. Here go only checksums and derived statistics.

## Downloads (R4-4)

Downloaded on 2026-12-19 at 22:43–22:44 UTC, once, with `curl --fail --proto =https`. They went
into a new, empty directory (`r4-snap/downloads/`). The HTTP headers are kept next to each file,
and the files are read-only.

The files are treated as untrusted data:

- nothing in them is executed;
- the importer decompresses them with the system `gzip`;
- the Python check runs with `python3 -I`, from scripts outside that directory.

| File | URL | Bytes (= approved `Content-Length`) | SHA-256 | Last-Modified |
| --- | --- | --- | --- | --- |
| `roadNet-PA.txt.gz` | https://snap.stanford.edu/data/roadNet-PA.txt.gz | 9 945 340 | `450b8733635d887466a2b96b26411f6e62caf7006f8a264f59cf9b5d75cdf549` | 2009-12-03 |
| `web-Google.txt.gz` | https://snap.stanford.edu/data/web-Google.txt.gz | 21 168 784 | `bcac0af0471d749f4a8c010bca92b61cf2868a0570741de06892fc062f265ea6` | 2009-12-03 |
| `com-amazon.ungraph.txt.gz` | https://snap.stanford.edu/data/bigdata/communities/com-amazon.ungraph.txt.gz | 4 501 435 | `bb4b9fcf549c9174049e885e9a0a4057c9724846e7297c4a1ea299b8e92eec34` | 2012-04-17 |

Decompressed sizes and their SHA-256:

| File | Decompressed bytes | SHA-256 |
| --- | --- | --- |
| `roadNet-PA.txt` | 46 100 741 | `e7e9abdd06b512e47a6e63d056c1d1e0ad2cda14f993bf77c6217526f00579b1` |
| `web-Google.txt` | 75 380 115 | `8c0f453f1eb1e24ad145e36e542b129083237e96e585abae768927bdb70167d1` |
| `com-amazon.ungraph.txt` | 12 585 884 | `9c403688d01417ca452910947a7000bcd61965fc583f4afe57eb209c8b057b7a` |

All three decompress to about 134 MB, close to the estimate of 140 MB in the revision.

Every file is a plain edge list: four comment lines, then two integers per line. The strict parse
found no other line.

## Import

The importer is `xcomp real-import` (importer `xcomp-real-import/1`), with seed 1518, the seed of
every generated dataset. Each dataset was built by one binary and rebuilt by a second, with
identical bytes:

| Binary | Commit on branch `feature/bench15-r4-importer` | SHA-256 |
| --- | --- | --- |
| `xcomp-r4` | `772478b5` | `1c7d526a…a1ca6` |
| `xcomp-r4b` | `c267c908` | `ad8388a6…91fb41` |

Only the trace generator changed between the two commits, so the import is deterministic across
them. `xcomp-r4b` built the traces.

| | `snap-roadpa-1m` | `snap-webgoogle` | `snap-amazon` |
| --- | --- | --- | --- |
| data lines | 3 083 796 | 5 105 039 | 925 872 |
| self-loops dropped | 0 | 0 | 0 |
| duplicate pairs dropped | 1 541 898 (each edge listed both ways) | 782 988 (reciprocal arcs) | 0 |
| nodes before any subgraph | **1 088 092** (published 1 088 092) | **875 713** (published 875 713) | **334 863** (published 334 863) |
| undirected edges | **1 541 898** (published 1 541 898) | 4 322 051 (published: **5 105 039 arcs**, reproduced as data lines) | **925 872** (published 925 872) |
| subgraph rule (R4-1) | BFS prefix, 1 000 000 nodes: 530 outside the largest component kept, 88 092 nodes and 129 090 edges removed | — | — |
| canonical nodes / edges | 1 000 000 / 1 412 808 | 875 713 / 4 322 051 | 334 863 / 925 872 |

Notes:

- The `roadNet-PA` file's header says "Edges: 3083796": it counts both directions.
- The undirected count of `web-Google` was expected at about 4.3 million (revision, section 3).

**Frozen identities** (SHA-256):

| Dataset | `nodes.csv` | `edges.csv` | `idmap.csv` (private) |
| --- | --- | --- | --- |
| `snap-roadpa-1m` | `d26f920f8d7ceb4357e30bb9a8283431758d32f4e19a122b3684560651f5eaa8` | `9fe1a675cefb456ee81100d8a1e8bf62bddcd70a4391eb281c6e440110415d02` | `986936284df522975e30130ced1d9b6a1c401625d999c0e2d8c1d86a6491ee57` |
| `snap-webgoogle` | `64562e4a7865cfb4212a7faba34734e894beb9fc2ef8fc8ce92a23ce843c38bc` | `10ae5871b448b882a4f6cbfb1222a65fdc6850a0259184f17d4daf5387d536e5` | `abcd029a98ac3ffe582e3187849646e1cd76990f2adf2bf71aa2ed90e3433054` |
| `snap-amazon` | `6638d46f2e2e0971b27886fd87d5ce6927bef332f07c507b5beede5ea1633c69` | `646165db3903de6529bd0cb531bdeeb3d8348d5d6fbf38d3b0f6862d93087cc4` | `fd5ca13368a4e6594bdde4cd8bd0920a3d16b2117c02670381a5554ff2134bf1` |

## Statistics of the canonical datasets

| | `snap-roadpa-1m` | `snap-webgoogle` | `snap-amazon` |
| --- | --- | --- | --- |
| components | 206 | 2 746 | 1 |
| largest component | 999 470 | 855 802 | 334 863 |
| next components | 19, 14, 12, 12, 7, … | 404, 384, 319, 253, 174, … | — |
| degree min / p50 / p99 / max | 1 / 3 / 4 / 9 | 1 / 5 / 68 / 6 332 | 1 / 4 / 27 / 549 |
| bridges | 202 637 (14.3 % of edges) | 164 659 (3.8 %) | 31 291 (3.4 %) |
| diameter, lower bound (double sweep) | 730 | 24 | 47 |
| published diameter (whole graph) | 786 | 21 | 44 |

The road subgraph's largest component is 1 000 000 − 530 nodes, as rule 1.1 requires, so the BFS
prefix stayed connected.

For `web-Google` and `com-Amazon`, our lower bounds exceed SNAP's published diameters. Our bound
is an exact eccentricity on the undirected graph, so it cannot exceed the true diameter. The
published figures are therefore lower than the true undirected diameter. Our reading, not stated
on the SNAP pages, is that they come from sampled BFS or count something other than the undirected
graph. The report gives both figures and calls ours a lower bound.

## R4-S1 (import): pass

| Check | `snap-roadpa-1m` | `snap-webgoogle` | `snap-amazon` |
| --- | --- | --- | --- |
| published node count reproduced | yes | yes | yes |
| published edge count reproduced | yes | yes (arcs) | yes |
| Python oracle (`xcomp_oracle_crosscheck.py import`) problems | 0 | 0 | 0 |

The Python oracle shares no code with `crates/xcomp` and uses Python's own gzip. From the download
alone, it recomputes:

- the parse counts and the published-count verdicts;
- the subgraph rule;
- the id map as a bijection;
- the three canonical files, through their SHA-256;
- every statistic above: component histogram, degree percentiles and log2 buckets, bridges and the
  double-sweep bound.

All agree exactly with `dataset.json`. Time and peak memory of each check:

| Dataset | Time | Peak memory |
| --- | --- | --- |
| `snap-amazon` | 4 s | 0.5 GB |
| `snap-roadpa-1m` | 14 s | 1.3 GB |
| `snap-webgoogle` | 31 s | 1.9 GB |

## R4-S2 (traces)

**Result: pass,** with one finding for the maintainer (`snap-amazon`, below).

`xcomp trace` used the default parameters and trace seed 1518, as for generated datasets. It
generated the traces from the canonical files. `xcomp oracle sample` drew the final-state samples.

| Dataset | Long threshold max(q75, 5) | Negative pool `Q-l>s` / `Q-s>l` | Generation time | Peak memory | Trace SHA-256 | Final sample SHA-256 |
| --- | --- | --- | --- | --- | --- | --- |
| `snap-roadpa-1m` | 389 hops | 8 182 / 8 202 | 143 s | 0.8 GB | `7740a2899ab9ed9e8e3e82ac8bfe75b8ce93e1a3f1b3a1f5e408c32bf3f08fc2` | `8235c6c768e54ea67acf4c5bf42865bbff351c6756177ef261b1196de583067f` |
| `snap-webgoogle` | 7 hops | 8 325 / 8 059 | 207 s | 1.1 GB | `6869b665b227510ad7bc85cec8aa880eb708ca4230ba9fd892f5436684a061b6` | `382e8686a61d2d84efacaddbd678434f7196d5d46537fc2785c003f3ffd1b67a` |
| `snap-amazon` | 14 hops | none (one component) | 123 s | 0.7 GB | `09f7a9860c1acc7588016c82735fa2e7c9e2c42b45b70cbfd6c5c145db30000a` | `d2a9db07b5b3d0213c14c2773457252981f7a5a5998f9ae70452d81c10fa1f27` |

Two traces of `snap-amazon`, built in separate runs, are identical.

**Restore rule.** `xcomp_oracle_crosscheck.py restore` streamed every stage of the three traces and
found **0 problems**:

- no update names an edge outside the real graph;
- no link restores an edge that was not cut earlier in its stage;
- no stage exceeds 4 096 outstanding cuts.

The most cuts outstanding per stage:

| Stage | `snap-roadpa-1m` | `snap-webgoogle` | `snap-amazon` |
| --- | --- | --- | --- |
| U-B1 | 67 | 67 | 67 |
| U-B16 | 315 | 315 | 315 |
| U-B256 | 1 610 | 1 608 | 1 627 |
| M1 | 331 | 331 | 218 |
| M2 | 361 | 379 | 837 |
| M3 | 510 | 510 | 385 |
| L-backlog (not in G1-R) | 2 651 | 2 651 | 2 693 |

The bound of 4 096 is therefore never reached. Its share of the graph is at most 0.3 % of
`snap-amazon`'s edges, and smaller elsewhere.

**Bridges** (stage U and Q-br): 202 637, 164 659 and 31 291 on the pristine graphs (statistics
above). The bridge sequence of stage U draws its 20 bridges from them.

**Finding: almost no Q− on `snap-amazon`.** The approved rule draws Q− from the current state
when cuts have split the graph, and moves the weight to Q+l otherwise (the ring rule). On
`snap-amazon`, cuts only split off tiny pieces: the bound is never near, and the minimum degree is
1. Up to 64 uniform pairs therefore rarely land in one of those pieces, and almost the whole Q−
weight moves to Q+l, as the stage headers record:

| Stage | Q− drawn | Moved to Q+l | Share drawn |
| --- | --- | --- | --- |
| R1, R16, warm-up (pristine) | 0 | all (≈ 21 900 per stage) | 0 % |
| M1 | 114 | 113 881 | 0.10 % |
| M2 | 426 | 59 509 | 0.71 % |
| M3 | 42 | 12 123 | 0.35 % |
| MH | 456 | 113 078 | 0.40 % |

So on `snap-amazon` the mixes carry about 50 % Q+l and almost no negative query. Its Q− cells will
have too few observations for percentiles (`TAIL_LIMITED` or no estimate). This is the approved
rule applied as written, and it is reported, not changed. If the maintainer prefers, a revision
could instead draw one Q− endpoint from a component split off by an outstanding cut. That would
change the trace, and needs approval before the freeze.

On `snap-roadpa-1m` and `snap-webgoogle`, every Q− comes from the pristine pools: 530 and 19 911
nodes lie outside their largest components.

**Not checked here.** The Python `trace` mode replays every pool query with BFS, and is quadratic
on 1M-node graphs. On generated datasets it runs on the 10k ones only. Here, every expected answer
is still checked at run time by the Rust oracle against the records (section 10), as for every
dataset.

The window runner now passes `--dataset` to the oracle for a real-world graph, which is read from
its files.

## R4-S3 and R4-S4: proposed place in the S1 schedule

R4-S3 and R4-S4 start products, so the preflight runs. Like every window, they wait for the
maintainer to answer the macOS privacy prompt once (`WINDOW-90.md`, step 1). After that they need
neither the maintainer nor `sudo`. They can run unattended in the later session that holds S1-4
and the session B smoke windows, with W3 and W4 paused by the coordinating session.

Proposed order, after those windows or in a session of their own:

| # | Step | Command | Time |
| --- | --- | --- | --- |
| 1 | pristine copies of the three graphs for the G1 stacks: `knotrel-durable`, `pg-g1`, `neo4j` | `run_xcomp_window.py prepare --dataset <id> --arms K-CF-D,PG-CTE,N4J-CY` | ≈ 30 min, with the import time of each product recorded |
| 2 | R4-S3: the ramp of K-CF-D, PG-CTE and N4J-CY on each graph (M1, M3, the r3 rules for an arm with no holding rate and for p95 samples) | `xcomp_calibrate.py ramp`, one run per arm and graph | ≈ 9 × 8 min ≈ 70 min |
| 3 | R4-S4: one SMOKE round on `snap-webgoogle`, the frozen G1 plan with the rates of step 2 | `run_xcomp_window.py`, block SMOKE | ≈ 40 min |
| | preflight, quiet-host check, records | | ≈ 15 min |

The total is about 2.6 h of host time, outside the 30 h cap, within the 2.4 h non-formal budget of
the revision plus margin. The disk peak is about 4.1 GB of pristine copies plus about 2 GB of smoke
output. About 53 GB is free.

If only one session is available, the whole block fits a 3-hour window by itself. Step 1 can also
run at the start of the S1-4 session, because it starts the products without the timing
constraints of a window.

## Reproducibility check (2026-12-20)

The maintainer asked that every numerical test be reproducible ("ricordati che i test numerici
dovranno essere riproducibili": "remember that the numerical tests must be reproducible"). The
r4 inputs were therefore rebuilt from the downloads alone, twice, each time from scratch in a new
directory, by a binary built from a fresh clone.

**Published material:**
- [`r4/SHA256SUMS`](../r4/SHA256SUMS): the SHA-256 of the three downloads, and of every
  canonical file each graph produces: `nodes.csv`, `edges.csv`, `idmap.csv`, `dataset.json`, the
  trace and its final-state sample.
- [`scripts/xcomp_r4_rebuild.sh`](../../../scripts/xcomp_r4_rebuild.sh): the conversion script.
  Its header holds the `curl` commands that fetch the three files from their SNAP URLs. It then:
  - copies the downloads and checks their SHA-256;
  - runs the three `xcomp real-import` commands with seed 1518 and the published counts
    (roadNet-PA with `--induced-nodes 1000000`);
  - runs `xcomp trace` and `xcomp oracle sample` for each graph;
  - checks every output with `shasum -a 256 -c`.

**Procedure:**
1. Fresh clone of `knotrel-benchmarks` at `4d85b2bd` (clean), next to `knotrel` at `6dc8887`
   (clean). Rust 1.100.0.
2. `cargo build --release --locked -p xcomp`: binary SHA-256 `1addb824d52f…a1297599`.
   - It differs from the binary that produced the evidence (`xcomp-r4b`, `ad8388a6…`), because a
     release binary embeds its build path.
   - This is why the check compares outputs, not binaries.
3. `xcomp_r4_rebuild.sh XCOMP r4-snap/downloads run1`, then the same into `run2`: about 8 minutes
   each (485 s and 488 s wall time).

**Result: pass.**
- Both runs exited with status 0, with 24 of 24 hashes `OK` and none `FAILED` (3 downloads,
  plus 7 files for each graph).
- The 18 output files of `run1` and `run2` are byte-identical.
- They are also identical to the files that produced R4-S1 and R4-S2.
- The script's SHA-256 at this check was `08d29ffe…06563742`, and that of `SHA256SUMS` was
  `fdca1ee0…98ac1dc7c`.

The steps that take a third party from a clean checkout to these files, then to a window and to
the analysis of archived raw data, are in PLAN section 22.

## Files on the host (`r4-snap/`)

| Path | Content |
| --- | --- |
| `downloads/` | the three files and their HTTP headers (read-only) |
| `bin/` | `xcomp-r4`, `xcomp-r4b`, `SHA256SUMS` |
| `datasets/<id>/` | `nodes.csv`, `edges.csv`, `idmap.csv`, `dataset.json` |
| `traces/` | `<id>.jsonl` and `<id>.final-sample.jsonl` |
| `checks/` | `import-<id>.json`, `restore-<id>.json` |
| `logs/` | import, trace and check outputs, with time and peak memory |
