# External comparison: Knotrel 1.7.0 against Neo4j and PostgreSQL for dynamic connectivity

**Status: approved (revision r1, 2026-12-18; revision r2, proposed in the pre-freeze package
[PREFREEZE.md](PREFREEZE.md), confirmed on 2026-12-20; revisions r3–r6 approved); not frozen.
Formal measurements are not authorized yet.** This document is the protocol of
[knotrel-benchmarks#15](https://github.com/knotrel/knotrel-benchmarks/issues/15). The
maintainer approved decisions D1–D10 on 2026-12-18, with the precisions recorded in section
0. The approval authorizes the downloads, the tooling, the preliminary exploration and the
independent review. **Before the freeze, the maintainer receives the exploration results, the
final configurations, the disk space needed and the proposed session calendar. The formal
measurements start only after the maintainer's confirmation.** The protocol changes only
through numbered revisions recorded on the campaign page. After the freeze it changes only
through amendments.

This is an **external comparison**, kept apart from release qualification. It never changes a
release verdict, and no release decision depends on it.

## 0. Approval record

On 2026-12-18 the maintainer approved D1–D10 (section 20) with these precisions, quoted in
the original Italian and translated:

| Precision | Original | Effect on this protocol |
| --- | --- | --- |
| P1 | "PostgreSQL 18, Neo4j Community e matrice core iniziale" ("PostgreSQL 18, Neo4j Community and the core matrix first") | PostgreSQL 18 (D3) and Neo4j Community (D4). The core matrix runs first; the extended matrix is not authorized (D2). |
| P2 | "includi PostgreSQL UNLOGGED, classificando G2 come non-durable e chiarendo le differenze nella gestione del disco" ("include PostgreSQL UNLOGGED, classify G2 as non-durable and explain the differences in disk handling") | PG-CTE-U is included (D5). G2 is the **non-durable** group. Section 5.1 explains how unlogged tables and Knotrel's in-memory mode differ on disk. |
| P3 | "includi PL/pgSQL BFS se soddisfa il criterio preregistrato" ("include PL/pgSQL BFS if it meets the preregistered criterion") | PG-BFS joins G1 only if P2 meets the criterion of section 5.3, measured in the exploration. No other path admits it. **The exploration of 2026-12-18 found the criterion met** (`exploration/RESULTS.md`): PG-BFS is in G1, run as in section 5.3 (r2). |
| P4 | "fai revisionare indipendentemente le query SQL e Cypher, le configurazioni e l'equità del confronto" ("have the SQL and Cypher queries, the configurations and the fairness of the comparison independently reviewed") | The independent review of section 5.7 is **required** before the freeze (D8), and its findings and their resolution are recorded in `REVIEW.md`. |
| P5 | "autorizzo i download previsti, la preparazione degli strumenti e l'esplorazione preliminare" ("I authorize the planned downloads, the tool preparation and the preliminary exploration") | Section 16's downloads, the tooling of section 17 and the non-formal exploration may proceed (D9). |
| P6 | "approvo un massimo di 26 ore di misurazioni formali, da pianificare in sessioni concordate" ("I approve at most 26 hours of formal measurements, to be scheduled in agreed sessions") | **At most 26 h of formal windows** (D10; raised to **30 h** by r4, R4-3), counted as host time from each window's preflight to its last record. Each session is agreed with the maintainer beforehand. |
| P7 | "Prima del freeze presentami i risultati dell'esplorazione, le configurazioni definitive, lo spazio disco necessario e il calendario proposto. L'avvio delle misurazioni formali attende la mia conferma." ("Before the freeze, present the exploration results, the final configurations, the disk space needed and the proposed calendar. The start of the formal measurements awaits my confirmation.") | A pre-freeze package goes to the maintainer (section 17, step 6). No smoke or formal window runs before the maintainer confirms. |

The authorization to run this campaign in parallel with Knotrel 1.8.0 development is recorded
on #15.

**Approval of the S0 recommendations (r3, 2026-12-19).** After the first S0 tranche
(`s0/REPORT.md`), the maintainer approved recommendations 1–8 with these conditions, quoted in the
original Italian and translated. They bind this protocol and the tools.

| Item | Original | Effect on this protocol |
| --- | --- | --- |
| A1 G3 | "Approvo 1 s come soglia principale, con sensibilità a 250 ms e regola letterale. Pubblica sempre tutti e tre i risultati, compreso il numero di risposte obsolete e il ritardo massimo osservato. Dichiara che la soglia è stata scelta dopo S0 e prima delle misure formali." ("I approve 1 s as the main threshold, with sensitivity at 250 ms and the literal rule. Always publish all three results, including the number of stale answers and the largest observed lag. Declare that the threshold was chosen after S0 and before the formal measurements.") | 10.4, 12.3 |
| A2 Dispatcher | "Approvo, con verifica in S1 anche ai ritmi inferiori e configurazione identica per tutti i sistemi." ("Approved, with a check in S1 at the lower rates too and an identical configuration for every system.") | 8.2, 17 (S1) |
| A3 Client limited | "Approvo la regola della sezione 9.4. Riporta i risultati come limiti inferiori, escludendoli dai rapporti prestazionali e dalle conclusioni comparative. Verifica prima la causa dei ritardi in S1." ("I approve the rule of section 9.4. Report the results as lower bounds, excluding them from the performance ratios and from the comparative conclusions. First check the cause of the delays in S1.") | 3, 9.4, 17 (S1) |
| A4 PostgreSQL memory | "Approvo il conteggio della memoria condivisa una sola volta. Se il metodo non supera la validazione, riporta il limite superiore e considera irrisolta la conformità al budget di 6 GB. Nessuna dichiarazione di conformità o superiorità basata su quella misura." ("I approve counting the shared memory once. If the method does not pass validation, report the upper bound and consider compliance with the 6 GB budget unresolved. No claim of compliance or superiority based on that measurement.") | 9.2, 12.2 |
| A5 Recursive CTE | "Approvo. A 1M pubblica anche timeout, tasso di successo e throughput delle sole query completate correttamente. A 100k mantieni le fasi di 20 s e il p95, verificando che il campione sia sufficiente." ("Approved. At 1M also publish timeouts, success rate and the throughput of correctly completed queries only. At 100k keep the 20 s stages and the p95, checking that the sample is sufficient.") | 8.1, 9.1, 12.2 |
| A6 Logging | "Approvo `RUST_LOG=warn`, con A/B in S1 e documentazione del costo misurato. Verifica che anche Neo4j e PostgreSQL abbiano configurazioni di logging comparabili e appropriate per un ambiente di produzione." ("I approve `RUST_LOG=warn`, with an A/B in S1 and documentation of the measured cost. Check that Neo4j and PostgreSQL also have comparable logging configurations, appropriate for a production environment.") | 5.2, 5.3, 5.4, 17 (S1) |
| A7 Retention | "Approvo la conservazione integrale dei dati grezzi compressi con zstd. Nessun campionamento o scarto senza ulteriore autorizzazione." ("I approve keeping all raw data, compressed with zstd. No sampling or discarding without further authorization.") | 9.1, 16 |
| A8 Deviations | "Approvo condizionatamente le sei deviazioni. La quinta richiede la revisione indipendente dell'SQL e la sesta la validazione in S1 prima del freeze." ("I approve the six deviations conditionally. The fifth requires the independent review of the SQL and the sixth its validation in S1 before the freeze.") | TOOLING.md, 17 (S1) |
| A9 CPU accounting | "Approvo la correzione della contabilizzazione CPU. Le misure S0 interessate devono essere identificate esplicitamente come inattendibili se non recuperabili dai dati originali." ("I approve the correction of the CPU accounting. The affected S0 measurements must be explicitly identified as unreliable if they cannot be recovered from the original data.") | `s0/REPORT.md` |
| A10 Archive and next step | "Autorizzo l'archiviazione degli output S0 e la cancellazione della copia locale esclusivamente dopo aver verificato integrità, completezza e leggibilità dell'archivio, conservando un manifest con checksum. Procedi con S1. Prima del freeze definitivo portami i risultati delle verifiche, le configurazioni definitive, il budget di tempo e lo spazio disco necessario. Le misure formali restano subordinate alla mia approvazione." ("I authorize archiving the S0 outputs and deleting the local copy only after verifying the archive's integrity, completeness and readability, keeping a manifest with checksums. Proceed with S1. Before the final freeze bring me the results of the checks, the final configurations, the time budget and the disk space needed. The formal measurements remain subject to my approval.") | 16, 17 |

**Approval of revision r4 (2026-12-19).** The maintainer answered "Approvo entrambe" ("I approve both") to the question whether to approve r4 with its recommendations ([`REVISION-r4.md`](REVISION-r4.md) section 8). The decisions:

| Item | Decision | Effect on this protocol |
| --- | --- | --- |
| R4-1 Road network | the induced 1 000 000-node subgraph of `roadNet-PA` by rule 1.1 of `REVISION-r4.md` | 6, 18 |
| R4-2 Terms of use | the SNAP files stay private; only derived statistics, checksums and results are published, with the citations | 6, 16, REPORT_TEMPLATE |
| R4-3 Cap | the cap on formal windows (P6) is raised from 26 h to **30 h**, to fit block G1-R | 14 |
| R4-4 Downloads | the three files of `REVISION-r4.md` section 2, and only those | 16 |
| R4-5 Other groups | no G2, G3 or block I on these graphs for now | 11.1 |

**Approval of revision r5 (2026-12-20).** After the S1 freeze package (`s1/FREEZE-PACKAGE.md`),
the maintainer approved D-CHK, D-PG1M, D-P95, D-AMZ and the `.noindex` campaign directory with
conditions. The verbatim text and the full record are in [`REVISION-r5.md`](REVISION-r5.md)
section 1. The decisions:

| Item | Decision | Effect on this protocol |
| --- | --- | --- |
| R5-1 D-CHK | Admissible intermediate states only: consistent with the order of the updates, the request's interval and each system's declared guarantees. Positive and negative tests. Correctness and freshness kept separate. The three false positives documented. | 10.3 |
| R5-2 D-PG1M | Requests cancelled at the 2 s deadline with each product's own mechanism, one policy for every system. Every timeout still a failure. Cancellation verified, with no accumulation, by a preliminary test on the PostgreSQL overload case. | 8.2 |
| R5-3 D-P95 | Tail latencies at 100k descriptive, with values, sample sizes and limits; no unsupported comparative conclusion | 8.1, 9.1, 12.2, 12.3 |
| R5-4 D-AMZ | The r4 restore rule kept. Q− cells of `snap-amazon` with an insufficient sample labelled `INSUFFICIENT_SAMPLE` and excluded from comparative conclusions. | 12.2, 12.3 |
| R5-5 Host and disk | Formal campaign directory under a `.noindex` path. Each session waits for background indexing to settle. Log compression and S0 removal only with a second verified copy. Updated disk accounting (`s1/DISK-2026-12-20.md`). | 15, 16 |

**Revision r6 (2026-12-20): block K's windows, scope of the 15 s fallback and block I's tooling.**
The freeze preparation ([`freeze-prep/FREEZE-PREP.md`](freeze-prep/FREEZE-PREP.md), section 5)
recommended three decisions. The maintainer answered, verbatim: "Approvo tutte" ("I approve all
of them"). The details are in [`REVISION-r6.md`](REVISION-r6.md).

| Item | Decision | Sections |
| --- | --- | --- |
| R6-1 D-K | Block K runs **3 windows**, one per dataset (100k `sparse-d4`, `ring`, `hub`), with 8 observations each (two ABBA quartets). A window specification holds one dataset, and observations from two windows are never paired. | 11.1, 14 |
| R6-2 D-15S | The 15 s fallback of section 14 applies **only to the two 1M G1 windows and the three G1-R windows**. Every other window keeps 20 s open-loop stages (A5, R5-3). | 8.1, 14 |
| R6-3 D-I | Block I runs through the window runner before the freeze, as a tooling change with tests. Its procedure is in TOOLING.md. | 11.1 |

The precision record quoted in section 15 ("K: 2 windows of 2 quartets") is historical, and R6-1
supersedes it.

**Confirmation of r2 and pre-freeze decisions (2026-12-20).** The final freeze package
(`s1/FREEZE-PACKAGE-FINAL.md`, section 6) recommended five decisions. The maintainer answered,
verbatim: "Approvo tutte" ("I approve all of them"). The record is in
[`freeze-prep/FREEZE-PREP.md`](freeze-prep/FREEZE-PREP.md).

| Item | Decision | Effect on this protocol |
| --- | --- | --- |
| D-R2 | Revision r2 is confirmed. | status line; revisions |
| D-VER | The latest patch of each product is checked on the vendors' pages on the day of the freeze. A newer patch is adopted, followed by its pristine preparation and one non-formal smoke window per affected arm. | 2, 17 |
| D-IN | The formal campaign directory reads the inputs (datasets, traces, pristine copies) through symlinks to the S0 directory. Work copies and outputs are written under `.noindex`. | 15, 16 |
| D-FS | The two `fs_usage` traces of the flush check stay on the host only. They are neither published nor archived. | 5.6, 16 |
| D-CORE | The stray untracked symlink in the sibling `knotrel` checkout is removed, so the checkout is clean at the freeze. | 22 |

The freeze record and the formal sessions each still need the maintainer's explicit approval.

**In short:**

- **Reference version.** The published Knotrel **1.7.0** release artifact for macOS arm64
  (`v1.7.0`, commit `cc2883c71f28af699dd45ea18f1ef30774f205d4`), checked against the
  release's `SHA256SUMS`. It is not a local build. The single-node path is unchanged in 1.8.0.
- **Systems.** PostgreSQL 18 with an indexed recursive CTE. Neo4j Community 2026.11 with a
  reviewed Cypher reachability query. Neo4j with GDS WCC labels as a separate derived-index
  strategy. PostgreSQL feeding Knotrel through the feeder. Knotrel with `cluster-forest`
  selected explicitly, and `compact-bfs` as the internal control.
- **Three equivalence groups by contract.** Arms are compared only inside their group:
  - **G1, durable and synchronous:** read-your-writes after an acknowledgement synced to disk;
  - **G2, non-durable:** acknowledged writes can be lost on a crash;
  - **G3, derived index:** a durable source, and connectivity answered from a derived structure
    with measured freshness lag.

  Pairs from different groups are never put in one ratio. They appear only in a descriptive
  trade-off view (section 12.4).
- **Datasets.** Five deterministic generators: sparse at mean degree 4, sparse at mean
  degree 16, ring, hub (power law) and fragmented. Sizes are 10k, 100k and 1M nodes, with
  seeds. Edge counts, component sizes, degree distributions and bridge counts are recorded.
- **Workloads.** Positive, negative and post-bridge-deletion queries. Single and batched
  updates (batches of 1, 16 and 256). Read-only, query-heavy, balanced and update-heavy mixes.
  Closed-loop saturation at 1 and 16 clients, then open-loop at two declared offered loads.
- **Correctness.** One shared trace for every arm, and an independent oracle that shares no
  code with `knotrel-core`. Answers and final state are checked outside the timed intervals. A
  stale or wrong answer is a failure, never a faster answer.
- **Host.** Every arm runs **natively on the qualification Mac**, and no system under test
  runs in Docker (section 3 explains why). One system under test runs at a time. Each window
  runs alone on the host, behind a host lock, the shared preflight and an interference
  monitor.
- **Budget (core matrix).** **19 formal windows plus 2 smoke windows and 2 spare windows,
  about 17 h of formal measurement and about 24 h of host time with the smoke windows** in about 5 sessions. Exploration and
  tuning are non-formal, about 6 h of host time. The optional extended matrix adds 5 windows,
  about 6 h. Larger graphs and a decisive durable comparison need a Linux host (section 13).

## 1. Questions

1. For pairwise connectivity on a graph with edge insertions and deletions, where does a
   dedicated connectivity service (Knotrel, `cluster-forest`) answer faster or cheaper than
   a general database, and where does it not?
2. How do the answers change with topology, size, density, the query class, the update share
   and the offered load?
3. What does each approach cost in import time, CPU and memory for the whole stack, and in
   freshness when the index is derived from a database?
4. **Where are Neo4j or PostgreSQL better, and why?** Every such cell is reported with an
   explanation (section 19). No advantage is assumed for any arm.

The completion criterion is correct, reproducible evidence, including the cells Knotrel
loses. There is no speedup target.

## 2. Systems and identities

Every identity below is recorded in `FREEZE.json`: version, artifact URL and SHA-256, and
configuration file hashes. "Latest at freeze" means the exact patch available on the freeze
date. It is recorded once and never followed afterwards.

| System | Version (proposal) | Artifact | Role |
| --- | --- | --- | --- |
| Knotrel server | **1.7.0**, tag object `db05c36b…`, commit `cc2883c7…` | `knotrel-server-v1.7.0-aarch64-apple-darwin.tar.gz` (4.1 MB) from the GitHub release, verified with `SHA256SUMS` | K arms, feeder arm |
| Knotrel PostgreSQL feeder | 1.7.0 | built from the `v1.7.0` tag (`integrations/postgres-feeder`, `--release --locked`): the release ships no feeder binary. **This is the only local build**, and its binary hash is frozen. | G3 feeder arm |
| PostgreSQL | **18.x, latest patch at freeze** (18.7 today) | macOS arm64 binaries of the distribution linked from postgresql.org, verified by SHA-256 | PG arms, feeder source |
| Neo4j | **Community 2026.11.x, latest patch at freeze** | `neo4j-community-2026.11.x-unix.tar.gz`, verified by SHA-256 | Neo4j arms |
| Java for Neo4j | Eclipse Temurin 21 LTS, latest patch at freeze, macOS aarch64 | vendor tarball, verified by SHA-256 | Neo4j runtime |
| Neo4j GDS | the GDS release paired with the Neo4j version (2026.11 today), free edition | the plugin of the Neo4j distribution, or the GDS release jar | G3 GDS arm |
| Load tool and oracle | this repository at the freeze commit | `crates/knotrel-benchmarks` (`xcomp` binaries), built `--release --locked`, hash frozen | every arm |

**Why these versions.**
- **PostgreSQL 18, not 19.** The Knotrel 1.7.0 feeder accepts 15–19. Every earlier feeder
  campaign ran PostgreSQL 18, and 19.0 is a first release. Using 19 is decision D3.
- **Neo4j Community 2026.11, not Enterprise or 5.26 LTS.** Community is the newest line and
  is freely licensed, so anyone can reproduce the result. Its limits are declared: it has no
  pipelined or parallel Cypher runtime and no clustering (section 18). Enterprise is
  decision D4, and its licence terms must allow publishing benchmark results. 5.26 LTS is
  older than both paired GDS and current Cypher 25.
- **Knotrel 1.7.0 from the release artifact.** It is the published release, and its
  single-node path is unchanged in 1.8.0. In 1.7.0, `cluster-forest` is experimental and
  `compact-bfs` is the default. This campaign selects `cluster-forest` explicitly, and K-BFS
  measures the default.

**Excluded, with reasons.**
- The ETT and HDT engines were measured against `cluster-forest` in CF5 and are
  experimental. `compact-bfs`, the default, is the only internal control.
- GraphScope: no adapter with identical semantics exists (`AGENTS.md`).
- Neo4j and PostgreSQL in Docker: see section 3.

## 3. Deployment layout and why every arm runs natively

The release artifacts of Knotrel 1.7.0 are `aarch64-apple-darwin`, `x86_64-unknown-linux-gnu`
and Windows. No Linux arm64 binary or server image exists. So on this Mac, Knotrel from the
release artifacts runs only natively on macOS. Running PostgreSQL and Neo4j in Docker Desktop
while Knotrel runs natively would bias the comparison in three ways:

1. **Network path.** Containers are reached through Docker Desktop's port forwarding. Knotrel
   would be reached over loopback. A forwarded round trip adds a fixed cost per request. That
   cost is of the same order as Knotrel's sub-millisecond answers, and it would count against
   PostgreSQL and Neo4j.
2. **Flush semantics.** Knotrel's durable mode always syncs with `F_FULLFSYNC`, which flushes
   the drive cache on macOS. A database inside the Linux VM flushes to the VM's virtual disk.
   That flush is not known to reach the drive with the same guarantee, so G1 would not
   compare equal durability.
3. **Memory accounting.** The VM's memory grows during a window and is not returned
   (`docs/qualification-host.md`). Per-process accounting for the databases would be lost
   inside it.

**Layout.** Every system under test runs natively on macOS arm64, listens on `127.0.0.1`, and
stores its data on the internal SSD (APFS). The load tool runs natively on the same host.
Exactly one stack under test runs at a time, and the others are stopped. Docker Desktop is
not running during a window, which matches the preflight's default.

**Costs of this layout, declared:**
- macOS is a development platform for Neo4j, not a production platform. PostgreSQL supports
  macOS. The report states this limit on every page (section 18).
- macOS has no cgroups, so CPU and memory are not capped per stack. Budgets are set in each
  product's configuration, and actual use is measured. A stack whose peak memory exceeds its
  declared budget (section 5.5) is reported as EXCEEDS_BUDGET for that cell.
- The load tool shares the CPUs with the system under test. Its CPU use and its send-time
  lateness are recorded. A stage where the load tool lacked headroom or sent late is
  CLIENT_LIMITED (section 9.4, r3: a stage flag, not an INVALID observation).

A decisive durable comparison on each product's production platform, with caps per stack and
a separate load host, needs a Linux setup (section 13).

## 4. Common semantics

All arms derive the same effective graph from the same registered topology.

| Topic | Declaration |
| --- | --- |
| Graph | Undirected and simple. Each edge is stored once with `source < target`; every arm traverses it both ways. |
| Node identity | A u64 below 2^63, from a seeded permutation, so IDs are not sequential: PostgreSQL `bigint ≥ 0`, Neo4j an integer property `id` under a uniqueness constraint, Knotrel a decimal string. The same IDs are used in every arm. |
| Isolated nodes | Registered in every arm before measurement: PostgreSQL `nodes` table, Neo4j `(:V)` node, Knotrel `add_node`. No query names an unknown node. Knotrel answers 404 to an unknown node, PostgreSQL would answer false: the trace never asks. |
| Self-loops, duplicates, missing edges | Never generated. Each `link` names an absent edge, each `cut` a present edge. So no-op semantics are never exercised: Knotrel's `changed:false`, a Neo4j duplicate relationship, a PostgreSQL key violation. The oracle rejects a trace that breaks this. |
| `connected(a, a)` | Never generated. |
| Lifecycle (node activity, edge enablement) | Not part of this matrix: section 18. In G3, the feeder requires `KNOTREL_TOPOLOGY_LIFECYCLE=true`. All nodes are active and all edges enabled, so the effective graph is the same. |
| Query | Boolean connectivity of two registered nodes in the current effective graph. One query is one request in every arm: one SQL statement, one Cypher query, or one Knotrel `connected` operation on `POST /v1/operations`. |
| Update | `link(a, b)` or `cut(a, b)`. |
| Batch | B update operations, valid by construction, sent as one unit: one PostgreSQL transaction, one Neo4j transaction (`UNWIND`), or one Knotrel `POST /v1/batch`. |
| Batch visibility | All arms: a concurrent query sees all of the batch or none of it. Knotrel runs a batch under one exclusive lock acquisition. PostgreSQL and Neo4j commit atomically. |
| Batch failure atomicity | **Differs.** PostgreSQL and Neo4j roll back a failed transaction. A Knotrel batch continues after an error and does not roll back. Batches are valid by construction, so no measured batch fails. This difference is disclosed, not measured. |
| Graph version a query observes | Knotrel: a serial order of whole requests (`X-Knotrel-State-Version`). PostgreSQL READ COMMITTED: one snapshot per statement, so one CTE statement sees one version. **Neo4j READ COMMITTED: a query can see changes committed while it runs, so a traversal may correspond to no single version.** Checked in section 10.3 and disclosed. |
| Read-your-writes | G1, G2: an acknowledged update is visible to every later query. G3: no; freshness lag is measured instead. |

## 5. Arms, groups and configuration

### 5.1 Arms

| Arm | System and strategy | Durability class | Group |
| --- | --- | --- | --- |
| **K-CF-D** | Knotrel 1.7.0, `KNOTREL_ENGINE=cluster-forest`, `KNOTREL_MODE=durable` | durable | G1 |
| **PG-CTE** | PostgreSQL 18, indexed recursive CTE (5.3), `fsync=on`, `synchronous_commit=on`, `wal_sync_method=fsync_writethrough` | durable | G1 |
| **N4J-CY** | Neo4j Community 2026.11, reviewed Cypher reachability (5.4), default transaction log flush | durable | G1 |
| **K-BFS-D** | Knotrel 1.7.0, `compact-bfs` (the default engine), durable: internal control, block K only | durable | G1 (block K) |
| **K-CF-M** | Knotrel 1.7.0, `cluster-forest`, `KNOTREL_MODE=standalone` (in memory) | non-durable | G2 |
| **PG-CTE-U** | PostgreSQL 18, the same CTE on `UNLOGGED` tables, `synchronous_commit=off` | non-durable | G2 |
| **PGK-F** | PostgreSQL 18 (durable source) → Knotrel 1.7.0 PostgreSQL feeder → Knotrel `cluster-forest`, `source_managed`, lifecycle on | derived index | G3 |
| **N4J-GDS** | Neo4j (durable store) + GDS WCC labels written to a node property by a refresher loop (5.4); queries compare labels | derived index | G3 |

**Why each group is equivalent.**
- **G1.** A success response means the change is synced to stable storage and visible to every
  later query. The flush primitive is checked per arm (5.6). An arm whose commit does not
  issue a flush of the same strength has its write metrics reported separately, as G1-w.
- **G2, non-durable.** A success response means the change is visible to every later query
  and can be lost on a crash. Neo4j has no supported non-durable mode, so it has no G2 arm. Disabling Neo4j
  durability to manufacture parity is excluded (`AGENTS.md`).
- **G3.** The authoritative store is durable. Connectivity is answered from a structure
  derived from it, with bounded but nonzero staleness, which is measured.

PG-CTE-U is included (D5, precision P2). It gives PostgreSQL a non-durable counterpart, so
that Knotrel's in-memory mode is not compared with a durable database.

**G2 is non-durable, and its two arms handle the disk differently.** Both arms can lose
acknowledged writes in a crash, and that is the whole of what G2 holds equal. Everything else
about the disk differs:

| | Knotrel standalone mode (K-CF-M) | PostgreSQL `UNLOGGED` tables (PG-CTE-U) |
| --- | --- | --- |
| Where the graph lives | only in the server process's memory | in data files on disk, cached in `shared_buffers` and the OS page cache |
| What a write does on disk | nothing | changes a page in memory; no WAL record is written for an unlogged table. The background writer and the checkpointer later write dirty pages to the data files, off the commit path. |
| What a commit waits for | the in-memory update | the in-memory page change and the commit record; with `synchronous_commit=off` it does not wait for any flush |
| After a clean stop and restart | the graph is gone | the data are kept |
| After a crash (or an immediate shutdown) | the graph is gone | each unlogged table is reset to empty during recovery |
| Graph larger than memory | not possible | possible: pages are read back from disk |
| Disk I/O while running | none | background writes of dirty pages, and reads of evicted pages |

So PG-CTE-U pays for background disk writes that K-CF-M never does. The writes are measured
(per-process bytes written, section 9.2) and stay in its CPU and I/O costs. In turn, PG-CTE-U
survives a clean restart, and Knotrel's standalone mode does not. Restart-to-ready (block I)
shows that difference, and the report states it next to every G2 result.

### 5.2 Knotrel

| Setting | Value | Rationale |
| --- | --- | --- |
| `KNOTREL_ENGINE` | `cluster-forest` (K-CF-*, PGK-F), `compact-bfs` (K-BFS-D) | explicit selection. `GET /v1/info` is recorded after start to confirm the engine. |
| `KNOTREL_MODE` | `durable` (G1), `standalone` (G2), `source_managed` (G3) | the group's contract |
| `KNOTREL_DATA_DIR` | campaign directory, internal SSD | durable mode |
| `KNOTREL_WAL_CHECKPOINT_BYTES` | default, 64 MiB | product default. Sync policy is fixed at `always` (`F_FULLFSYNC`), with automatic group commit. |
| `KNOTREL_MAX_NODES`, `KNOTREL_MAX_EDGES` | `unlimited` | the defaults (100 000 nodes, 500 000 edges) are below the 1M datasets. `cluster-forest` caps at 2^28 vertices and edges. |
| `KNOTREL_TOPOLOGY_LIFECYCLE` | off (G1, G2), on (G3, required by the feeder) | see section 4 |
| Inspection mode | off | it adds memory per node |
| `KNOTREL_MAX_PENDING_JOBS` | 256 (r2) | the default queue of 32 jobs would answer `busy` below the 256 requests in flight the load tool allows, a limit the other products do not have at that level. `busy` answers are still counted and reported apart from other errors (exploration E6, REVIEW.md 6). |
| `KNOTREL_REQUEST_TIMEOUT_MS` | 2000 (r2) | the same 2 s budget as the other products' measured queries (9.1; REVIEW.md 5) |
| `RUST_LOG` | `warn` (r3, A6) | the default `info` writes one log line per request inside the timed interval; PostgreSQL (`log_statement = none`) and Neo4j Community (no query log) write none. `warn` keeps warnings and errors. The cost of `info` is measured by a non-formal A/B in S1 and published. |
| `KNOTREL_HEADER_READ_TIMEOUT_MS` | 60000 (r2) | the default 5 s would close idle keep-alive connections of the load tool between arrivals at low rates (REVIEW.md 7) |
| Initial load | G1, G2: `POST /v1/batch`, 1024 links per request, since durable and standalone graphs have no bulk import. G3: the feeder's snapshot import (`/v1/feeder/import`). | the only supported paths. Import time includes them. |

### 5.3 PostgreSQL

**Schema (G1, G2):** `nodes(id bigint primary key)` and
`edges(source bigint, target bigint, primary key (source, target), check (source < target))`,
with a second index on `edges(target, source)`. Both indexes allow index-only scans in each
direction. G2 creates both tables `UNLOGGED`. Load order (r2, REVIEW.md 12): bare tables, `COPY`,
then the keys, the second index and the foreign keys (`config/postgresql/constraints.sql`), then
`VACUUM (ANALYZE)`; all of it counts as import time. **G3** uses the feeder's own schema
(`knotrel_graph.nodes`, `knotrel_graph.edges`, publication `knotrel_graph`), unchanged.

**Query, candidate P1** (the arm unless the exploration shows it is wrong or degenerate):

```sql
WITH RECURSIVE reach(n) AS (
    SELECT $1::bigint
  UNION
    SELECT nb.n
    FROM reach r
    CROSS JOIN LATERAL (
        SELECT e.target FROM edges e WHERE e.source = r.n
        UNION ALL
        SELECT e.source FROM edges e WHERE e.target = r.n
    ) AS nb(n)
)
SELECT EXISTS (SELECT 1 FROM reach WHERE n = $2::bigint);
```

- `UNION` discards nodes already reached, so the recursion ends on cycles.
- `EXISTS` stops at the first match. PostgreSQL evaluates a `WITH` query only as far as its
  parent fetches rows, so a positive answer ends early.
- A negative answer reads the whole component of `$1`.

The exploration records `EXPLAIN (ANALYZE, BUFFERS)` on every topology to confirm three
things: the early exit, index-only scans, and no sequential scan of `edges`.

**Candidate P2 (conditional, decision D6, precision P3):** a reviewed PL/pgSQL
bidirectional BFS that expands the smaller frontier first. It joins G1 as a second PostgreSQL
arm (PG-BFS) **only if it meets the preregistered criterion: at least 2× faster than P1 on
long positive queries.** It is evaluated in the exploration, before the freeze:
- **measured:** the median latency of Q+l queries at one client on the 10k datasets;
- **met:** P2's median is at most half of P1's on at least 3 of the 5 topologies, and every
  answer of both equals the oracle's.

This states how "2× faster on long positive queries" is measured. It was written before any
exploration data existed. If the criterion is not met, P2 stays out and the exploration
records its numbers. The issue asks for a recursive query, and P2 would give PostgreSQL its
best reviewed strategy.

**Outcome (exploration, 2026-12-18): met.** P2/P1 median Q+l latency was 0.133 on
`sparse-d4`, 0.208 on `sparse-d16` and 0.042 on `hub` (3 of 5 topologies at most 0.5), with
every answer correct. On `ring` it was 44.2 and on `fragmented` 2.23 (`exploration/RESULTS.md`).
The independent review then found that this P2 subtracted the whole visited set at every level,
which is quadratic on long paths (REVIEW.md 2). The corrected function subtracts only the
current and previous frontiers and tests the meeting against the other side's frontier; the
criterion was evaluated again with it (`exploration/RESULTS.md`, rerun r2): **met again**, with
P2/P1 at 0.121 (`sparse-d4`), 0.174 (`sparse-d16`) and 0.035 (`hub`), 13.9 on `ring` and 2.19
on `fragmented`, every answer correct. The criterion and its threshold are unchanged.

**How PG-BFS runs (r2, proposed in the pre-freeze package).** P2 queries the same tables as
P1, so PG-BFS needs no process start of its own:
- It runs **inside each PG-CTE observation**, in the same PostgreSQL process, as three extra
  stages after their P1 counterparts: R1-P2, R16-P2 and M1-P2.
- In odd rounds, P1's stages come first; in even rounds, P2's do.
- PG-BFS is paired with K-CF-D and N4J-CY by round, like PG-CTE.
- It runs at PG-CTE's open-loop rates (section 8.1), and its timeouts are results.

A separate fourth G1 arm would need 16 G1 windows, about 30 h in total, above the 26 h cap.

**Rejected strategies, with reasons:**
- The `CYCLE`/`SEARCH` clauses track paths, which this question does not need.
- A component-label table maintained by triggers cannot handle deletions without recomputing.
  This is the same limit as GDS. It is not a supported PostgreSQL feature.
- `UNION ALL` without deduplication does not terminate on cycles.

**Settings** (registered values. The tuning phase may change them only before the freeze,
with the reason recorded):

| Setting | Value | Rationale |
| --- | --- | --- |
| `shared_buffers` | 2 GB (r2) | holds the 1M datasets' tables and both indexes, so measured reads do not depend on the OS file cache, which no other product's budget counts. The OS file cache is reported apart (9.2; REVIEW.md 11). |
| `effective_cache_size` | 4 GB | the planner's view of the cache |
| `work_mem` | 64 MB | the `UNION` hash table of a large component. The recursive union's hash table does not spill to disk, so a component larger than this budget still completes, using more memory; peak memory shows it. |
| `random_page_cost` | 1.1 | SSD |
| `jit` | off | statements of microseconds to milliseconds; JIT compilation would cost more than it saves |
| `max_connections` | 80 (r2) | the load tool's 64 connections plus the feeder, the monitor and the checks |
| `statement_timeout` | 2 s, set by the load tool on its measured sessions only (r2) | the same budget as the other products. Not server-wide, so loads, `VACUUM` and checks are never cut (REVIEW.md 5). |
| `fsync`, `synchronous_commit`, `full_page_writes` | on, on, on (G1, G3); `synchronous_commit=off` (G2) | the group's contract |
| `wal_sync_method` | `fsync_writethrough` | issues `F_FULLFSYNC` on macOS, like Knotrel (5.6) |
| `wal_level` | `replica` (G1, G2), `logical` (G3) | `logical` is required by the feeder. It costs extra WAL, and that cost is part of G3. |
| Logging (r3, A6) | product defaults for statements: `log_statement = none`, `log_min_duration_statement = -1`, `log_min_error_statement = error`; plus `log_checkpoints = on`, `log_autovacuum_min_duration = 0` | no line per successful statement, as in production; a failed statement (for example a timeout) is logged with its text. Checkpoint and autovacuum lines are a few KB per observation (S0: about 10 KB per ramp) and help interpret latency. |
| `max_wal_size`, `checkpoint_timeout` | 4 GB, 15 min | no forced checkpoint inside a stage. Checkpoints that do occur are logged and reported. |
| batches | set-based: one `INSERT … SELECT FROM unnest(…)` and one `DELETE … USING unnest(…)` per batch, in one transaction (r2, REVIEW.md 9) | the efficient form a user would write; affected-row counts are checked |
| autovacuum | on, defaults | production default. Its activity is logged. Churn creates dead tuples, and that cost belongs to the arm. |
| statements | prepared, extended protocol | no planning cost per request |

### 5.4 Neo4j

**Model.** `(:V {id})` nodes. One `[:E]` relationship per undirected edge, stored from the
lower ID to the higher one and traversed in both directions.
`CREATE CONSTRAINT v_id FOR (v:V) REQUIRE v.id IS UNIQUE` provides the index used for
lookups. The initial load uses `neo4j-admin database import full` from the canonical CSV,
which is the documented fastest path. The constraint is created after the import, and its
time counts as import time.

**Query candidates (exploration, on tiny datasets):**

- **S1, `SHORTEST 1`** with an undirected quantified relationship. The planner can use a
  bidirectional search for a single source and target.

  ```cypher
  MATCH (a:V {id: $a}), (b:V {id: $b})
  RETURN EXISTS { MATCH p = SHORTEST 1 (a)-[:E]-+(b) RETURN p } AS connected
  ```

- **S2, `ANY`.** The Cypher manual documents it as a reachability test that returns the same
  as `SHORTEST 1`.
- **S3, legacy `shortestPath((a)-[:E*]-(b))`.** Bidirectional, and still supported.
- **Excluded unless the plan proves otherwise:** an unbounded `EXISTS { (a)-[:E]-+(b) }` or a
  variable-length match without a shortest-path operator. Both can enumerate paths.
  Arbitrary depth cutoffs are excluded too: they change the question.

**Selection rule.** The chosen query's `PROFILE` must show a bidirectional shortest-path
operator, with no exhaustive fallback and no path enumeration. Among the candidates that
qualify, the fastest at the median on positive and negative queries of the 10k datasets is
chosen. Plans and timings are kept in `exploration/neo4j/`, labelled non-formal.
**Tie rule (r2, REVIEW.md 13):** candidates within 10 % of the fastest are tied, and a tie
goes to S1, the form the current Cypher manual recommends. This rule was added after the
exploration data existed; it does not change the outcome (S1 was the fastest).

Updates:
- link: `MATCH (a:V {id:$s}), (b:V {id:$t}) CREATE (a)-[:E]->(b)`. A link always names an
  absent edge, so `MERGE` is not needed.
- cut: `MATCH (:V {id:$s})-[r:E]->(:V {id:$t}) DELETE r`.
- batch: `UNWIND $ops` with a conditional subquery `CALL (o) { WHEN o.op = 'link' THEN … ELSE … }`,
  in one transaction (r2, REVIEW.md 8). A batch names each edge at most once, so the order inside a
  batch cannot change the result. Update counters are checked for every statement.

**Settings:**

| Setting | Value | Rationale |
| --- | --- | --- |
| `server.memory.heap.initial_size` = `max_size` | 2 GB | a fixed heap with no resize. The size fits the stack budget. |
| `server.memory.pagecache.size` | 2 GB | holds the 1M stores, which the import measures |
| Logging (r3, A6) | distribution defaults: no query log (the S0 exploration's `query.log` stayed empty after queries), HTTP log off, `neo4j.log` and `debug.log` at INFO; GC log on (heap reporting) | no line per query, as in production. GDS writes a few INFO lines per projection (S0: about 16 MB per N4J-GDS ramp of about 2 200 refreshes), part of that arm's work. |
| transaction timeout | 2 s per measured transaction, set by the driver (r2) | equals the client timeout (9.1). No server-wide `db.transaction.timeout`, which would also cut loads, refreshes and checks (REVIEW.md 4). |
| `dbms.cypher.forbid_exhaustive_shortestpath` | not set (r2) | inert for S1, which has no exhaustive fallback; the `PROFILE` check of the selection rule covers the risk (REVIEW.md 16) |
| Cypher runtime | Community default (slotted) | pipelined and parallel are Enterprise-only (section 18) |
| Transaction log | product default: flush on commit | durable class (5.6) |
| JVM | Temurin 21, Neo4j's default GC flags, GC log on | recorded; heap is reported separately from RSS |

**GDS (N4J-GDS).** A refresher loop runs back to back for as long as the arm runs (r2,
REVIEW.md 3):
1. `gds.graph.project($g, 'V', {E: {orientation: 'UNDIRECTED'}})` under a fresh generation name;
2. `gds.wcc.mutate($g, {mutateProperty: 'comp'})`: labels stay in the in-memory graph;
3. the load tool switches its current generation to `$g` (one reference swap);
4. `gds.graph.drop` of a retired generation once no query that started on it is in flight.

Queries return `gds.util.nodeProperty($g, a, 'comp') = gds.util.nodeProperty($g, b, 'comp')` on
the current generation. r1 wrote labels back with `gds.wcc.write`, which is not atomic across
nodes: a query could compare one old and one new label. Updates go to the store as in N4J-CY. A
change becomes visible to queries only after a full refresh that started after its commit. A
projection reads the store while writers run, so one labelling is not a snapshot of a single
committed state; this is disclosed, and freshness is bounded by the projection's start and end.
Projection, computation and their CPU are all part of the arm's cost. Running the refresher back
to back is the arm's **maximum-freshness operating point**: its CPU cost and its freshness are
reported together, and a slower refresh schedule would trade one for the other.

Two simpler options are rejected:
- **GDS's incremental WCC (`seedProperty`).** It handles insertions only. With deletions, a
  full recompute is needed.
- **A recompute per query.** It is not the strategy a user would choose, and the issue
  excludes it.

The free GDS edition's limits (its concurrency limit) are recorded at freeze.

### 5.5 Budgets per stack

| | Budget |
| --- | --- |
| CPU | the host's 8 cores are shared with the load tool. No per-process cap exists on macOS. Parallelism is limited by configuration: PostgreSQL runs no parallel workers for these statements, Neo4j Community runs single-threaded per query, Knotrel keeps its default threads. |
| Memory | about 5 GB configured per stack under test (sum of the stack's configured caches and heaps). Peak resident memory of the stack is measured. A peak above 6 GB is reported as EXCEEDS_BUDGET for the cell, with the numbers. |
| Disk | the campaign directory on the internal SSD (section 16) |

### 5.6 Flush check (before the freeze, non-formal)

For each durable arm, while that arm alone runs single-writer `B=1` commits, `sudo fs_usage
-f filesys` shows whether each acknowledged commit issues `fcntl(F_FULLFSYNC)` or only
`fsync`. The maintainer runs the `sudo` command, or delegates it explicitly. The commit
latency distribution is recorded with it.

Expected results:
- Knotrel durable: `F_FULLFSYNC`, as the source shows (`crates/knotrel-storage/src/fsio.rs`).
- PostgreSQL with `fsync_writethrough`: `F_FULLFSYNC`.
- Neo4j: not known. Java's `FileChannel.force` on macOS may issue only `fsync`.

An arm without `F_FULLFSYNC` keeps its G1 read metrics. Its write and mixed metrics are
reported as **G1-w**, separately, with the flush difference stated.

### 5.7 Review

Before the freeze, the exact SQL, Cypher, configuration files, `EXPLAIN`/`PROFILE` plans
and the load tool's adapters are committed under `results/ext-connectivity-v1.7.0/config/`
and reviewed. The review covers:
- that each query answers the same question with the strategy its product documents;
- that no arm does work another arm skips (setup, validation, planning or synchronization);
- that each configuration is one a competent operator of that product would choose for this
  workload.

**The independent review is required (D8, precision P4).** A reviewer who did not write
the queries or configurations reviews them, together with the fairness of the comparison. The
reviewer is given the code, the configurations and this protocol, not the author's
conclusions. `REVIEW.md` in this directory records each finding and its resolution: changed,
or kept with a reason. The review happens before the freeze, and the pre-freeze package
includes it.

## 6. Datasets

Generated by a deterministic generator in this repository (`xcomp gen`), from a seed per
dataset. The same canonical edge list, a CSV of `source,target` with `source < target` sorted
by `(source, target)`, feeds every arm. Its SHA-256 is frozen.

| Topology | Generator | Mean degree | Edges (m) | Character |
| --- | --- | --- | --- | --- |
| `sparse-d4` | uniform random simple graph G(n, m) | 4 | 2n | one giant component (about 98 % of nodes) and small trees |
| `sparse-d16` | G(n, m), density variant | 16 | 8n | one component, short paths |
| `ring` | cycle C_n | 2 | n | one component, diameter n/2. Every query traverses far, the worst case for traversal. |
| `hub` | Chung–Lu power law, exponent 2.2, expected degree capped at √(2m) | 8 | ≈4n | a few nodes with thousands of edges, skewed degrees |
| `fragmented` | n/100 components of 100 nodes: a random spanning tree plus 50 random extra edges each | 3 | 1.5n | many components, many bridges, mostly negative pairs |

**Sizes:** n = 10 000, 100 000 and 1 000 000. The core matrix uses a subset (section 11).

**Recorded per dataset** (`datasets/<id>.json`, frozen):
- n and m;
- the number of components, with the largest component and a histogram of component sizes;
- the degree distribution: minimum, p50, p99 and maximum, with log2 buckets;
- the number of bridges (Tarjan) and a lower bound of the largest component's diameter
  (double-sweep BFS);
- the seed, the generator version and the SHA-256 of the CSV.

The same statistics are recomputed on the oracle's final state of every run and reported as
topology drift (7.3).

A representative application topology: the Topology Zoo importer
(`scripts/import_topology_zoo.py`) yields graphs under 1 000 nodes, too small for the
performance matrix. They join the correctness smoke only.

### Real-world graphs (r4, approved 2026-12-19)

Approved in [`REVISION-r4.md`](REVISION-r4.md) (decisions R4-1 to R4-5, section 0); only the three
files of its section 2 are downloaded. Three SNAP graphs, imported by a verified rule into the same canonical
`source,target` CSV (undirected, deduplicated, self-loops removed, relabelled through the seeded
identifier permutation of `xcomp gen`):

| Id | Source | Nodes | Character |
| --- | --- | --- | --- |
| `snap-roadpa-1m` | `roadNet-PA`, induced 1 000 000-node subgraph by the documented BFS rule of `REVISION-r4.md` 1.1 (R4-1) | 1 000 000 | road network: long distances, dead ends, many bridges |
| `snap-webgoogle` | `web-Google`, arcs taken as undirected edges | 875 713 | web graph: heavy-tailed degrees, clustering |
| `snap-amazon` | `com-Amazon`, largest connected component | 334 863 | co-purchasing communities; one component, Q− only after cuts |

The SHA-256 of each download, of both canonical CSVs and of the id map is frozen. Churn on these
graphs follows the restore rule of `REVISION-r4.md` section 4 (cut uniformly, link only edges
cut earlier, at most 4 096 outstanding), our own choice, since a real graph has no generator.

## 7. Traces

### 7.1 Query classes

Pairs are drawn by the trace generator from the oracle's state at the point of use, by class:

| Class | Definition | Mix weight (W0) |
| --- | --- | --- |
| **Q+s** | positive, hop distance ≤ 4 | 40 % |
| **Q+l** | positive, distance at least max(q75, 5), where q75 is the upper quartile of the distances sampled from uniformly drawn sources in the largest component (r2: the exploration's definition, REVIEW.md 16) | 20 % |
| **Q−** | negative: endpoints in different components. In `sparse-*` and `hub`: one endpoint in the giant component and one in a small one, **in random order**, reported as two sub-classes, Q−(small→large) and Q−(large→small) (r2: one-directional traversal reads the whole first component). In `fragmented`: two small components. In `ring`: only after cuts. Endpoints are drawn uniformly over nodes, not over components, so isolated nodes appear only in proportion to their share of nodes (r2, REVIEW.md 1). | 30 % |
| **Q-br** | across a bridge just cut. Expected false right after the cut and true after the relink (7.2) | 10 % in mixes; dedicated sequence in stage U |

Every class gets its own percentiles. The mix gives an aggregate per stage with the declared
weights only. In `ring` without outstanding cuts, Q− is impossible: its weight goes to Q+l,
and this is recorded.

In formal traces each positive pair draws its own uniformly chosen source (r2, REVIEW.md 16);
the exploration drew 10 pairs from each of 20 sources, which clusters pairs and is acceptable
only for comparing strategies within one product. Query classes are interleaved within each
stage, never run in blocks, so no class always runs on a cache warmed by another (REVIEW.md 13).

### 7.2 Updates and bridges

- **Single updates.** `link` of an absent edge, `cut` of a present edge, 50 % each.
- **Batches.** B ∈ {1, 16, 256} update operations per unit, the same operations in every arm.
- **Bridge sequence (stage U).** The oracle picks a bridge of the current graph.
  1. cut it;
  2. query a pair it separates (expected false);
  3. relink it;
  4. query the same pair (expected true).

  The sequence is sequential on one connection, so it measures the read-your-writes path
  after a split and after a rejoin. G3 has no read-your-writes, so this sequence measures
  visibility instead (section 9.3).

### 7.3 Keeping the topology during churn

A workload that loses its hub early does not show sustained hub performance. Each generator
therefore has a churn rule that keeps its distribution stationary:

| Topology | Churn rule |
| --- | --- |
| `sparse-*` | cut a uniformly chosen present edge; link a uniformly chosen absent pair. G(n, m) stays G(n, m). |
| `ring` | cut a ring edge, then later relink the same edge. At most 8 cuts are outstanding, so the ring stays a ring with known gaps. |
| `hub` | cut a uniformly chosen edge; link a pair drawn with the Chung–Lu weights, so hubs keep their expected degree. |
| `fragmented` | link only inside a component. Cuts are uniform; a cut bridge is relinked within 8 updates, so the fragmentation is kept. |

The oracle's final state is summarized like the dataset (section 6), and the drift is
reported.

### 7.4 Trace format and identity

A trace is a binary or JSON-lines file per dataset, workload and seed. Each operation has:
- its kind, its endpoints and its class;
- its expected answer in the state-aligned stages;
- its intended offset in open-loop stages: exponential inter-arrival times in units of
  1/rate, so the same trace serves any offered rate.

The SHA-256 of every trace is frozen, and every arm's adapter reads the same bytes.

## 8. Workloads

### 8.1 Stages of one observation

One observation is one arm, one dataset and one round, in one process start of the stack
under test. Its stages run in this fixed order:

| Stage | Load | Duration | What it gives |
| --- | --- | --- | --- |
| restore and start (untimed) | copy of the dataset's pristine data directory, start, `ready` | — | identical start state every round; startup-to-ready is recorded (descriptive; block I measures it formally) |
| warm-up (not reported) | closed loop, 16 clients, W0 mix | 15 s | JIT, plan cache, buffer cache, connection pools. The same for every arm, with no product-specific pre-load such as `pg_prewarm` or a Neo4j page-cache warm-up procedure (r2, REVIEW.md 16). |
| **R1**: W0 read-only, C=1 | closed loop, 1 client | 15 s | unloaded service latency per class |
| **R16**: W0 read-only, C=16 | closed loop, 16 clients | 15 s | saturation throughput and latency at 16 clients |
| **U**: updates | closed loop, 1 writer: B=1, B=16, B=256 for 10 s each, then the bridge sequence ×20 | 30 s + sequence | commit latency per batch, ops/s, sensitivity to batch size, read-your-writes after a split |
| **M1**: W1 query-heavy, 95 % queries / 5 % updates | open loop at rate R_low | 20 s | latency under light writes |
| **M2**: W2 balanced, 50 / 50 | open loop at R_low | 20 s | |
| **M3**: W3 update-heavy, 10 / 90 | open loop at R_low_u (below) | 20 s | |
| **MH**: W1 at R_high | open loop | 20 s | behaviour near or past saturation |
| state check (untimed) | the oracle compares the final state; digests | — | correctness (section 10) |
| stop (untimed) | stop, resource summary | — | |

The planned length is about 3.5 minutes per observation. The smoke window measures it
(section 14).

**Open-loop rates.** These are fixed per cell and group at the freeze, from the non-formal
calibration of the tuning phase. In G1, "the group's arms" are K-CF-D, PG-CTE and N4J-CY;
PG-BFS runs at PG-CTE's rates (r2).
- `R_low` = 50 % of the lowest saturation throughput among the group's arms for the mix. Every
  arm runs below saturation, so their latency is compared at equal offered load.
- `R_high` = 80 % of the highest such saturation. A slower arm saturates, and its failures,
  timeouts and backlog are the result.
- `R_low_u` applies the same rule to update-heavy saturation. In G1, update throughput is
  bounded by the flush (Knotrel durable measured about 300–400 synced batches/s on this host
  in v1.4.0), so W3 rates are low and the same for every arm.
- **An arm with no holding rate (r3, A5).** If an arm holds no calibration step at any rate
  (PG-CTE at 1M in S0: its long-distance queries exceed the 2 s timeout at any load), the rates
  of the cell come from the arms that hold one. That arm runs the same offered load; its M and
  MH stages are reported with timeouts, success rate and the throughput of correct answers only,
  and its latencies take no part in ratios.
- **Stage length at low rates (r3, A5).** M stages stay at 20 s. Where the rate gives fewer
  than 1 000 successful requests per stage-class, p99 is TAIL_LIMITED and p95 is the compared
  tail, provided it has at least 200 successful requests per stage-class and round (at least
  10 observations above it); below that, p95 is TAIL_LIMITED too.
- **Tail latencies at 100k (r5, R5-3).** At 100k, the per-class p95 and p99 of the M stages are
  descriptive only, whatever their sample size. Each is published with its sample size and its
  limit (TAIL_LIMITED below the minimums above), with no class, no interval and no comparative
  statement. The stages stay at 20 s.
- **15 s fallback (r6, R6-2).** The open-loop stages of the two 1M G1 windows and the three G1-R
  windows last 15 s (section 14). Every other window keeps 20 s.

**Concurrency.** Open-loop requests go out at their intended times over a pool of at most 64
connections, with at most 256 requests in flight. Updates go to 4 writer lanes, partitioned
by edge so that each edge has one owner. Each lane is sequential, so the order of updates on
any edge is the trace order.

### 8.2 Load generation and coordinated omission

Open-loop latency is measured from the **intended** send time, not the actual one. A request
that cannot be sent because 256 are already in flight counts as failed (`not_sent`) at its
intended time. A response after the 2 s timeout counts as `timeout`. Neither is dropped from
throughput accounting: offered load, successful throughput and every failure class are
reported together.

**Cancel at the deadline (r5, R5-2).** A request still in flight at its deadline (2 s after its
intended time) counts as `timeout`, a failure. The load tool then:
- cancels it with the product's own mechanism: a PostgreSQL cancel request (SQLSTATE 57014), a
  Bolt `RESET` for Neo4j, and for Knotrel a close of the connection, the only cancel HTTP/1.1 has;
- waits up to 2 s for the request to end, keeping the connection if it does and closing it
  otherwise.

Records and stage summaries count the cancels and the closed connections (`deadline_cancel`).
Before r5 the connection was abandoned with its request running, which at overload left
PostgreSQL backends running until `statement_timeout` (S1: up to 100 postgres processes, "too
many clients"). The preliminary test of `REVISION-r5.md` section 3 checks that the cancel takes
effect and that nothing piles up.

**Dispatch (r3, A2).** The load tool's dispatcher yields for the whole interval before each
send (`--dispatch-spin-us` 1 000 000, the default of `xcomp load`), with the same setting for
every arm and system. S0 measured a send-lateness p99 at or below 25 µs at 300–10 000/s for about
one load-tool core; S1 checks it at the lowest frozen rates.

**Retries (r2, REVIEW.md 10).** An update that fails with a transient error the product
documents as retryable (a Neo4j `TransientError` such as a deadlock, a PostgreSQL
serialization failure or deadlock, Knotrel `busy`) is retried once, immediately, by the load
tool. The latency runs from the first intended send time. Retries are counted per stage and
reported apart; a second failure counts as `error`. Queries are never retried.

## 9. Metrics

### 9.1 Queries and updates

| Metric | Unit | Direction | Per |
| --- | --- | --- | --- |
| Latency p50, p95, p99, client-observed; maximum (descriptive) | µs per request | lower | class, stage |
| Successful throughput; offered load | requests/s, operations/s | higher; context | stage |
| Failures: `error`, `timeout` (2 s), `not_sent`, `wrong_answer`, `stale_answer` | count and % of offered | lower | stage |
| Commit latency per batch, update throughput | µs per batch; ops/s | lower; higher | B |
| Read-your-writes after cut and relink (G1, G2) | µs from acknowledgement to the next query's answer | lower | stage U |

Latencies are recorded in HDR histograms (1 µs to 60 s, 3 significant digits), one per
second and class. **Every raw per-request record is kept** (r3, A7), compressed with zstd after
its checks pass; the compressed file is verified by decompressing it and comparing its SHA-256
with the original's before the original is removed, and the original hashes are kept. No sampling
or discarding without a further authorization of the maintainer.

At 1M, and for any arm with no holding rate, every stage also reports its timeouts, success rate
(successful / offered) and the throughput of correct answers (r3, A5).

A p99 needs observations. A stage-class with fewer than 1 000 successful requests reports its
p99 as `TAIL_LIMITED` (descriptive only), never as an estimate with an interval. A p95 needs at
least 200 (r3, A5).

### 9.2 Resources

- **CPU time** (user + system), sampled every 200 ms with `proc_pid_rusage`, per process and
  per group:
  - the stack under test: every PostgreSQL backend and auxiliary process; the Neo4j JVM,
    including GDS; the Knotrel server; the feeder;
  - the load tool, reported separately.

  Mean cores (100 % = one core) per stage, stack CPU seconds per successful operation, and
  the stack total are reported.
- **Memory.**
  - Steady memory: the median of the last 10 s of a stage. Peak memory: the maximum over the
    observation.
  - Per process: `phys_footprint` and RSS.
  - The PostgreSQL stack total counts the shared memory segment once (r3, A4): for each
    process, its `phys_footprint` less its resident pages of the segment, plus the largest
    such resident part, read with `proc_pidinfo(PROC_PIDREGIONINFO)` at the segment's address.
    S0 showed that a backend's footprint includes the shared pages it touched (`s0/REPORT.md`,
    finding 5). The former total, `shared_memory_size` plus every footprint, is reported as an
    upper bound.
  - The method is validated in S1 against `vmmap` of every PostgreSQL process. Until it is,
    PostgreSQL memory totals take no class (`MEMORY_UNVALIDATED`) and support no claim of
    compliance or superiority; a stack above 6 GB by the upper bound has an unresolved budget
    status. If the validation fails, the upper bound is reported and compliance with the 6 GB
    budget stays unresolved.
  - The Neo4j JVM heap in use (GC log) is reported apart from its RSS.
- **OS file cache.** The change of the host's file-backed memory over each stage (`vm_stat`), reported
  apart from process memory: PostgreSQL and Neo4j read their files through it, Knotrel does not
  (r2, REVIEW.md 11).
- **Disk.** Bytes written per process (`ri_diskio_byteswritten`), data directory size after
  import and after the run.
- **Host.** Free memory, swap and pressure (`monitor_window_memory.py`), and external CPU
  (`interference_monitor.py`).

### 9.3 Freshness (G3)

- **Marker edges.**
  1. Every 200 ms, the writer links or cuts an edge between two reserved marker nodes in the
     authoritative store (PostgreSQL for PGK-F, the Neo4j store for N4J-GDS).
  2. A probe polls `connected(marker pair)` on the query path every 2 ms.
  3. Lag = time from the commit's return to the first answer reflecting it.

  This is the method of the feeder load tool (`docs/integrations/feeder-under-load.md` in
  knotrel), applied to an edge instead of node activity.
- **Source position.** For PGK-F, `source_position` from `GET /v1/stats` is compared with the
  commit LSN. For N4J-GDS, the refresh start and end times are logged.
- Reported: lag p50, p95, p99 and maximum, in ms; the share of queries answered on a state
  older than 1 s.
- **Backlog recovery (stage L, G3 only).** A predefined backlog of 100 000 changes is written
  while the derived side is paused or behind. Queries continue at `R_low`. Reported: time to
  drain the backlog, the drain rate, and query latency and throughput during the drain.

### 9.4 Validity of an observation

A stage is **CLIENT_LIMITED** (r2, REVIEW.md 14) if the load tool's CPU exceeds 1.5 cores on
average or its send-time lateness p99 exceeds 1 ms in an open-loop stage. Its successful
throughput is reported as a lower bound of the arm's capacity; its latencies are reported but
not used in ratios or classes. **Approved condition A3 (r3):** CLIENT_LIMITED results are
reported as lower bounds and excluded from the performance ratios and from every comparative
conclusion (they count as no evidence in the statements of 12.3). The report shows, next to each
flag, the stack's cores and the host load in that stage. S1 checks the cause of the late sends
seen with PostgreSQL in S0, which core saturation does not explain (`s0/REPORT.md`, finding 2).

An observation is **INVALID**, kept with its reason and not used in estimates, if any of
these holds:
- the interference monitor flags the unit;
- a stage ends early.

An INVALID unit is repeated once at the end of its window if the window's time allows.
Otherwise it stays missing and is reported as missing.

## 10. Correctness

### 10.1 Oracle

The oracle is a simple implementation in this repository (`xcomp oracle`): adjacency sets
with BFS, and union-find recomputation for whole states. It shares no code with
`knotrel-core`, PostgreSQL or Neo4j. It is cross-checked on every 10k dataset against a
second, plain Python implementation. The trace generator uses the oracle to label expected
answers. The checks below use it again on the recorded outputs.

### 10.2 State-aligned checks

- In stages R1, R16 and U, writes are either absent or sequential on the same connection, so
  every answer has one expected value. Each answer is compared with it, after the stage.
- After the last stage, the arm's final graph is exported, outside any timed interval:
  - PostgreSQL: a sorted `COPY` of `edges`;
  - Neo4j: a sorted Cypher export;
  - Knotrel: a `connected` sweep over a deterministic sample of 10 000 pairs, plus the stats
    edge count. Knotrel has no edge export in 1.7.0.
- The export is compared with the oracle's final state: the edge set's SHA-256, or the
  sampled answers for Knotrel.
- Any mismatch makes the observation **NOT_EQUIVALENT**. It is kept and reported, and never
  used as a performance estimate.

### 10.3 Concurrent stages (M1–M3, MH)

For each query, the oracle computes the answer in two states:
- **S_low:** every update acknowledged before the query was sent;
- **S_high:** every update sent before the response arrived.

If they differ, the query is ambiguous, and the share of ambiguous queries is reported. If they
agree and the answer equals them, it is correct.

**Admissible intermediate states (r5, R5-1).** Connectivity is not monotone: two updates in flight
can cancel out, for example a cut and its restore. S_low and S_high then agree, while a valid
linearization passes through a third state. S1 counted three correct answers as wrong this way
(`REVISION-r5.md` section 2.1). An answer that differs from two agreeing states is therefore
checked against the **admissible states**: those a linearization of the recorded intervals gives.
- The query takes effect at one instant between its send and its response.
- Each update takes effect inside its own interval, from its send to its acknowledgement.
- An update with an uncertain outcome takes effect after its send, or never.
- Included updates apply in real-time order, and only valid edge histories count.

An answer equal to an admissible state is `intermediate`: counted, published, and not wrong. Any
other answer is `wrong_answer`, unless the freshness rule of 10.4 makes it `stale`. Rules:
- the witness search uses no freshness lag, and `intermediate` and `stale` are separate counters;
- no state outside the order of the updates or the request's interval is admitted;
- no system gets a weaker rule than its declared guarantee;
- if the search's limits are reached, the answer stays `wrong_answer` (`wrong_unsearched`).

The final-state check of 10.2 still applies to every observation. Neo4j's READ COMMITTED traversals are the arm where an answer may match no single
version (section 4). Every unexplained `wrong_answer` in any arm is investigated and
disclosed.

### 10.4 Freshness policy (G3)

A G3 answer is checked against the state at the source position or refresh it reflects.
- An answer equal to the current state is correct.
- An answer equal to an older state within the stale bound is `stale_answer`. It is counted
  and reported with the lag, never merged with correct answers.
- An answer that matches no recent state is `wrong_answer`.

**Stale bound (r3, A1).** The main bound is **1 s**, the threshold that section 9.3 already uses
for "a state older than 1 s"; it decides NOT_EQUIVALENT. Every G3 stage is also checked with a
bound of 250 ms and with the literal rule (the stage's largest measured marker lag). The report
always publishes all three results, with the stale-answer counts and the largest observed lag.
**Declaration:** this bound was chosen after the S0 calibration (`s0/REPORT.md`, finding 7) and
before any formal measurement.

**Batches seen partly applied (r3, independent SQL review).** The Knotrel feeder applies a
PostgreSQL transaction's changes one by one, so a query can see part of a batch. Query stages M1,
M2 and MH send single updates only; stage L sends batches of 256 while its queries run. S1 checks
stage L of PGK-F: if an answer matches a state inside a batch, the oracle must accept every state
between the batch's start and end, or the report discloses it.

G3 query latency is always shown together with the freshness lag and the stale share. **A
stale answer is never counted as a faster answer.**

### 10.5 Rules

- Every update path (single link, single cut, batch) of every product is checked against the
  oracle before the freeze: affected-row counts or update counters, the final edge set, and
  answers on the touched endpoints (r2, REVIEW.md 8; first check in `exploration/RESULTS.md`).
- A systematic mismatch found in the smoke run is fixed in the adapter before the freeze.
- After the freeze, a code change is a new campaign revision, never a replacement of
  unfavorable samples.
- An arm that cannot meet the contract of its group is reported **NOT_EQUIVALENT** for the
  affected cells. The contract is never weakened silently.

## 11. Matrix

### 11.1 Blocks

| Block | Groups and arms | Datasets | Rounds per dataset | Stages | Windows |
| --- | --- | --- | --- | --- | --- |
| **G1** | K-CF-D, PG-CTE (with PG-BFS in the same observation, 5.3), N4J-CY | 10k `sparse-d4`; 100k `sparse-d4`, `sparse-d16`, `ring`, `hub`, `fragmented`; 1M `sparse-d4`, `hub` (8 datasets) | 6 (each permutation of the 3 arms once) | all of 8.1 except L; PG-BFS: R1, R16, M1 | 8, one per dataset |
| **K** (internal control) | K-CF-D, K-BFS-D | 100k `sparse-d4`, `ring`, `hub` | 8 (two ABBA quartets) | R1, R16, U, M2 | 3, one per dataset (r6, R6-1; no containers or databases) |
| **G2** | K-CF-M, PG-CTE-U | 100k `sparse-d4`, `hub` | 8 (two ABBA quartets) | U, M1, M2, M3, MH (read-only stages equal G1's query path) | 2, one per dataset |
| **G3** | PGK-F, N4J-GDS | 100k `sparse-d4`, `hub` | 8 (two ABBA quartets) | R16, M1, M2 with freshness markers, L | 4: one ABBA quartet per window |
| **I** (import and cold start) | every system: PostgreSQL logged and unlogged load, Neo4j admin import with constraint, Knotrel durable and standalone batch load, the feeder's snapshot import, the GDS projection | the 8 G1 datasets | 3 independent repetitions, systems in rotated order | load → index → `ready` → first verified query; restart-to-ready | 3 |
| **Smoke** (non-formal) | every arm | 10k `sparse-d4`, 100k `hub` | 1 | all | 2 |
| **G1-R** (r4) | the G1 arms, PG-BFS as in G1 | `snap-roadpa-1m`, `snap-webgoogle`, `snap-amazon` (6, real-world graphs) | 6 | as G1 | 3, one per graph; analysed as its own block, never pooled with generated datasets |

**Extended matrix (optional, decision D2):** G1 on 1M `ring`, 1M `fragmented` and 1M
`sparse-d16`, and on 10k `ring`, `hub` and `fragmented`. That is 5 more windows: the three
10k datasets share one window, and each 1M dataset takes one. 1M `ring` is expected to be
dominated by timeouts for the traversal arms (an answer can read 500 000 nodes). It is
included only if the maintainer wants that worst case measured, not only described.

**Not in the matrix, with reasons:**
- **Lifecycle scenarios** (node activity, high-degree activity changes). Knotrel's lifecycle
  commands are not logarithmic, and the PostgreSQL and Neo4j equivalents need their own
  reviewed effective-graph queries. They are a separate later campaign.
- **10M nodes.** Section 13.
- **Multi-node Knotrel.** This is a single-node comparison.

### 11.2 Order and balance

- **G1.** In each window, the six rounds use the six permutations of the three arms, each
  once. Each arm runs first, second and third twice, and each ordered pair is adjacent twice
  (a Williams design). The order of the permutations is drawn from the frozen seed.
- **Two-arm blocks.** Each quartet is ABBA. The second quartet of a window, where it has
  one, is BAAB.
- **I.** The repetition r starts at system r mod 7 of the frozen list.
- A round or quartet never spans two windows. A comparison never pairs observations from two
  windows.

### 11.3 Repetitions and why

- **G1: 6 rounds.** Six is the smallest number of independent runs whose min–max interval of
  the median paired ratio has coverage of at least 95 % (96.9 %). It is also exactly one
  balanced unit for three arms. Effects between products are expected to be large, often
  several-fold, so a conservative interval answers the question.
- **Two-arm blocks: 8 rounds** (two quartets), with the interval `[d(1), d(8)]` (99.2 %).
- **Import: 3 repetitions.** Descriptive: medians and ranges, no interval (12.3).

## 12. Analysis

### 12.1 Estimands

For each block, cell (dataset, stage, class), metric and pair of arms in the same group:
- **absolute value per arm:** the median over rounds, with the order-statistic interval
  `[x(1), x(6)]` for 6 rounds (96.9 %) or `[x(1), x(8)]` for 8 (99.2 %);
- **paired change:** per round, `d = ln(X / Y)`, where Y is the group's reference arm (the
  `cluster-forest` arm: K-CF-D, K-CF-M or PGK-F). The median `m` over rounds is shown as
  `exp(m) − 1`;
- **its interval:** `[d(1), d(n)]` of the ordered per-round values, as above, shown as
  percentages.

Resampling uses rounds, never requests. A latency percentile is a statistic of one
observation, not an interval.

### 12.2 Classes

These are descriptive classes against margins: **10 % for time and throughput, 25 % for
p99**, and 10 % for resources. Each is written from the perspective of X relative to Y:

| Class | Meaning |
| --- | --- |
| `FASTER` / `SLOWER` (time, throughput) | the whole interval is beyond the margin in that direction |
| `SMALLER` / `LARGER` (resources) | the same, for CPU or memory |
| `EQUIVALENT` / `SIMILAR` | the whole interval is inside the margin |
| `INCONCLUSIVE` | otherwise |
| `TAIL_LIMITED` | a p99 with fewer than 1 000 observations per round, or a p95 with fewer than 200 (r3) (descriptive, no class). At 100k, per-class p95 and p99 of the M stages are descriptive at any sample size, published with that size (r5, R5-3). |
| `INSUFFICIENT_SAMPLE` | a Q− stage-class of `snap-amazon` with fewer than 200 successful requests in a round (r5, R5-4): values and correctness published, no class, no part in any statement |
| `CLIENT_LIMITED` | section 9.4: latencies not used, throughput a lower bound, no evidence in statements |
| `MEMORY_UNVALIDATED` | a memory total of a stack with PostgreSQL before its method is validated (9.2, r3): no class, no claim |
| `EXCEEDS_BUDGET` | the stack's peak memory is above 6 GB |
| `BUDGET_UNRESOLVED` | a PostgreSQL stack above 6 GB by its upper bound while the memory method is not validated (r3): neither a breach nor compliance |
| `NOT_EQUIVALENT` | an oracle mismatch, or a contract the arm cannot meet |
| `INVALID` | section 9.4 |

The table includes every class, including those unfavourable to Knotrel. No class is
converted or merged.

### 12.3 Statements and aggregates

- **Multiple comparisons.** This campaign makes no release decision and no claim of overall
  superiority, so there is no correction for multiplicity. The report states the number of
  comparisons made. One interval excluding zero is not a claim on its own.
- **Statement per topology and group.** The closed set of the CF5 plan, applied to each
  non-reference arm against the group's reference:
  - `prefer <arm>`;
  - `prefer reference`;
  - `mixed results`;
  - `insufficient evidence`;
  - `no difference beyond the margins`;
  - `isolated differences`.
- **Aggregates.** There is no aggregate over topologies, sizes or groups. A topology summary
  lists its cells; it does not average them.
- **G3 stale-bound sensitivity (r3, A1).** For every G3 arm, dataset and stage, a table gives
  the wrong and stale answers under the 1 s bound, the 250 ms bound and the literal rule, the
  largest marker lag, and whether the stage would be NOT_EQUIVALENT under each rule, with the
  declaration of section 10.4. Only the 1 s bound decides.
- **No claim from what is not measured soundly (r3, A3, A4; r5, R5-3, R5-4).** These count as
  no evidence:
  - CLIENT_LIMITED stages;
  - unvalidated PostgreSQL memory totals;
  - per-class tail latencies at 100k;
  - `INSUFFICIENT_SAMPLE` cells.

  No statement of compliance with the memory budget or of superiority rests on them. The report
  lists the `INSUFFICIENT_SAMPLE` cells.
- **Import and cold start.** Medians and ranges of 3 repetitions. There is no interval,
  because three runs cannot support one, and the report says so.

### 12.4 Trade-off view across groups (descriptive only)

The issue's central question compares PostgreSQL alone with PostgreSQL + feeder + Knotrel,
and those two have different contracts. For each dataset of G3, the report puts side by side:
- the absolute medians of PG-CTE (from G1) and PGK-F (from G3): query latency and
  throughput, the stack's CPU and memory;
- PGK-F's freshness lag and stale share.

N4J-CY and N4J-GDS get the same treatment. These tables carry no ratio, no class and no
pairing, since they come from different windows. They are labelled **"different contracts:
not a like-for-like comparison"**.

## 13. Hardware requirements

**Host:** Apple M3, 8 cores (4 performance and 4 efficiency), 16 GB unified memory,
internal SSD with about 64 GB free on 2026-12-17, macOS.

| Fits this host | Why |
| --- | --- |
| Datasets up to 1M nodes and 8M edges, one stack at a time | `cluster-forest` at 10^6 vertices and 8·10^6 edges measured about 850 MB peak live in CF5. PostgreSQL holds about 1.5 GB of heap and indexes, Neo4j's store is under 1 GB. Each stack fits a 5 GB budget with the host above 50 % free memory before the window. |
| The core matrix and the extended matrix | about 24 h and 6.5 h of host time (section 14) |
| A load tool on the same host | its headroom is checked per stage (9.4) |

| Needs more than this host | What |
| --- | --- |
| 10M nodes or more; 1M nodes with all caches resident at once | 64–128 GB RAM |
| A service deployment with network | a separate load-generator machine on a dedicated link, so the systems under test do not share CPUs with the client |
| A decisive durable comparison on production platforms | Linux on bare metal, with every arm on its production platform. That needs Knotrel's x86_64 Linux artifact, or a published arm64 Linux build. It also needs storage with power-loss protection, so flush semantics are equal, and cgroup caps per stack. |
| Neo4j Enterprise runtimes | a licence whose terms allow publishing benchmarks (decision D4) |

Recommended follow-up configuration: two Linux machines with 16+ cores and 64–128 GB each, NVMe
with power-loss protection, one for the systems under test and one for load, on a 10 GbE
link. This campaign does not request it. It is listed so the limits of this host's evidence
are explicit.

## 14. Time budget

Times are planned host times on the qualification Mac. "Overhead" is the preflight, the
restore of pristine copies before the window, and the host records: about 15 minutes per
window, more if a bounded wait runs.

| Block | Windows | Measured minutes per window | Total measured | With overhead |
| --- | --- | --- | --- | --- |
| Smoke (non-formal) | 2 | ~45 | 1.5 h | 2 h |
| G1 | 8 | ~69 (18 observations × 3.5 min, plus about 1 min of PG-BFS stages in each PG observation) | 9.2 h | 11.2 h |
| K (r6: 3 windows) | 3 | ~32 (8 observations × ~4 min) | 1.6 h | 2.4 h |
| G2 | 2 | ~40 | 1.3 h | 1.8 h |
| G3 | 4 | ~40 (4 observations × ~5 min with stage L, two arms) | 2.7 h | 3.7 h |
| I | 3 | ~60 | 3.0 h | 3.8 h |
| **Core total** | **22** (20 formal + 2 smoke; r6) | | **≈ 19.3 h** | **≈ 24.9 h** |
| **Formal windows only (the cap: 26 h, 30 h from r4)** | **20** | | **≈ 17.8 h** | **≈ 22.9 h** |
| Spare (only to replace a STOPPED_NONCONFORMING window) | 2 | | | up to 2.8 h (formal total with both spares: ≈ 25.7 h, under the cap) |
| Extended matrix (optional) | 5 | ~63 | 5.3 h | 6.5 h |
| G1-R real-world graphs (r4) | 3 | ~69 | 3.5 h | 4.2 h (formal total with G1-R: ≈ 27.1 h; with both spares ≈ 29.9 h, under the 30 h cap of R4-3; r6 adds 0.3 h for the third K window) |

**Before the formal windows** (non-formal, no window rules, still alone on the host):
- the Neo4j exploration on tiny datasets: about 1.5 h;
- PostgreSQL CTE plans: about 0.5 h;
- the flush check (5.6): about 0.5 h, with the maintainer for `sudo`;
- tuning and calibration of `R_low`/`R_high` per group: about 3.5 h.

That is about 6 h in total. Writing the load tool, adapters and oracle is development work
and uses no measurement windows.

**Sessions.** At most 5 windows per session, after a reboot, so about 5 sessions for the core
matrix. Windows are scheduled by the maintainer when no other campaign, heavy build or test
is planned on the host (section 15).

**Window length.** Every window that runs a database is held to the 75-minute cap of
`docs/qualification-host.md`. If the smoke window projects a G1 window above 72 minutes, the
open-loop stages of G1 last 15 s instead of 20 s. This fallback is fixed before the freeze. A
window is never split below one balanced unit. **Scope (r6, R6-2):** the fallback applies to the two
1M G1 windows and the three G1-R windows, whose smoke windows project above 72 minutes. Every
other window keeps 20 s, as A5 and R5-3 require at 100k.

**Cap (precision P6, raised by r4).** The formal windows may not exceed **30 h** in total (26 h
before r4, R4-3), counted as host
time from each window's preflight to its last record. That covers the core, G1-R and spare windows;
the smoke windows are outside the cap. Every session is agreed with the maintainer
beforehand. If a projection during the campaign exceeds the cap, collection stops after the
window in progress, and the maintainer decides.

## 15. Host conditions, non-interference and stop rules

> **Host conditions (registered before collection).**
> - **Preflight.** Every window runs the shared preflight (`scripts/host_preflight.py`,
>   defaults of `docs/qualification-host.md`), and does not start if it fails. The checks are:
>   - AC power;
>   - **35 GB** free on the volume (the start threshold of section 16, above the 25 GB
>     default);
>   - no other build, benchmark, server or feeder process (the pattern is extended below);
>   - Docker Desktop not running;
>   - no swap in use;
>   - load below 3, thermal level Great or OK, and at least 50 % free memory.
> - **Reboot.** The host is rebooted before each session.
> - **Background indexing (r5, R5-5).** The formal campaign directory is under a path ending in
>   `.noindex`, which Spotlight skips. After the reboot, the session's first preflight waits
>   until the background activity has settled: external CPU (the measure of the window gate)
>   below 0.5 cores for 10 consecutive minutes. The wait is bounded at 60 minutes, recorded, and
>   outside the formal cap. If it does not settle, the session does not start.
> - **Memory sampling.** Memory is sampled during every window
>   (`scripts/monitor_window_memory.py`, kept as `memory.jsonl`), with `--watch` entries for
>   `postgres`, the Neo4j `java` process and `knotrel-server`.
> - **A15.** A window with any swap-out or any growth of swap in use is NONCONFORMING.
> - **Stop rule.** The first swap-out stops the window after the step in progress. The window
>   is STOPPED_NONCONFORMING, its data are kept, and it is not rerun; a spare window may
>   replace it.
> - **Docker.** Docker Desktop does not run during windows: no system under test uses it.
> - **Windows.**
>   - G1: 8 windows of 6 rounds, at most 75 minutes each.
>   - K: 2 windows of 2 quartets.
>   - G2: 2 windows of 2 quartets.
>   - G3: 4 windows of 1 quartet.
>   - I: 3 windows of one repetition each.
>   - Spare windows: 2, each replacing a STOPPED_NONCONFORMING window of G1 or G3.
>   - Analysis: each window is a block. Observations from two windows are never paired.

**Non-interference.** A measurement window runs alone on the host, never during another
campaign, a heavy build or a test. This is enforced by machinery, not by trust:

1. **Host lock.** The window runner creates `evidence/.qualification-host.lock/` atomically
   (`mkdir`). The lock records the campaign, the window, the PID, the start time and the
   session. If the directory exists, the runner refuses to start and prints the holder. A
   stale lock (holder PID gone) is reported and never removed automatically: the maintainer
   removes it. The lock is released at the end of the window, including on a stop. The lock
   is new tooling, delivered with this campaign's runner (section 21). Later campaigns adopt
   it through `docs/qualification-host.md`.
2. **Preflight process pattern, extended** (`--process-pattern`). The default pattern, plus:
   - `postgres` and `java .*neo4j` processes left over from another run;
   - `xcomp`, `xcodebuild` and `swift-frontend`;
   - a self-hosted GitHub Actions runner (`Runner.Listener`, `Runner.Worker`);
   - a running Time Machine backup (`backupd` with `tmutil status` `Running = 1`);
   - `softwareupdated` while it is installing.
3. **Interference monitor during the window** (`scripts/interference_monitor.py`, gate rules
   of `scripts/interference_gate.py`). A unit with more than 0.5 core of external CPU on
   average, memory pressure above normal, or a sleep is INVALID and repeated once (9.4).
4. **Scheduling.**
   - The maintainer schedules each session. Before it, the operator checks two things:
     - knotrel CI runs on GitHub-hosted runners, which item 2 verifies on the host;
     - no Claude Code session of the maintainer is building, testing or measuring on this
       Mac, checked with the maintainer and in the sessions' shared notes.
   - A release qualification window of Knotrel (for example v1.8.0) always has priority, and
     this campaign yields to it.
   - Spotlight indexing of the campaign directory is disabled (`mdutil -i off` on a
     dedicated APFS volume, or a `.metadata_never_index` marker) to avoid `mds_stores` load.

**Stop rules, in summary:**

| Event | Action |
| --- | --- |
| Preflight fails | the window does not start. Nothing is measured. |
| First swap-out (A15) | stop after the step; STOPPED_NONCONFORMING; kept, not rerun; a spare window may replace it |
| Window exceeds 75 minutes | `window_conformity.py` exit 7; the window is reported as over its maximum |
| Interference flags a unit | the unit is INVALID and repeated once; a second flag leaves it missing |
| Free disk below 20 GB | stop after the step; the window is incomplete and reported |
| Oracle mismatch | the observation is NOT_EQUIVALENT, and collection continues. If it repeats in every round of a cell, the cell is NOT_EQUIVALENT. |
| Projected formal windows above the cap (30 h, r4) | stop after the window; maintainer decision |
| Product crash or hang | the observation is FAILED with logs; the next observation starts from a fresh restore |

## 16. Disk, evidence and downloads

**Footprint estimate (core matrix, r2, from the 10k exploration).** Measured per edge, data
plus indexes: PostgreSQL about 120 B, Neo4j about 85 B with its transaction log, Knotrel
durable about 30 B plus WAL. The core's 1M datasets have 2M (`sparse-d4`) and 4M (`hub`)
edges.

| Item | Peak |
| --- | --- |
| tools already on the host (archives, extracted products, Python venv) | 2.1 GB |
| canonical datasets and traces | 1 GB |
| pristine and working copies of the 1M datasets: PostgreSQL 1.5 GB, Neo4j 1.1 GB, Knotrel 0.5 GB | 3.1 GB |
| PostgreSQL WAL during a window (`max_wal_size` 4 GB) | 5 GB |
| Neo4j transaction logs during a window | 2 GB |
| feeder build from the `v1.7.0` tag (`target/`, regenerable; measured on 2026-12-18) | 0.3 GB |
| evidence, at most about 200 MB per window × 23 windows | 4.6 GB |
| **Peak total** | **about 19 GB** |

No Docker image or volume is used. The WAL and transaction logs are reused from window to
window, not added up.

**Revised estimate after S0 (r3).** S0 measured more than the r2 estimate for three items, and
full retention (A7) adds the raw records:

| Item | r2 | Measured in S0 or projected (r3) |
| --- | --- | --- |
| datasets and traces | 1 GB | 1.7 GB measured (8 traces of 186 MB, datasets 0.34 GB) |
| pristine data, every arm and dataset | 3.1 GB (1M only) | 6.4 GB measured |
| raw records, every observation of the core matrix | (one round in four) | about 17 GB uncompressed, projected from S0's request rates (about 110 MB per Knotrel observation, 26 MB per Neo4j one, a few MB per PostgreSQL one); the zstd ratio is measured in S1 |
| Knotrel logs at `warn` | — | negligible (at `info` S0 wrote about 1.2 GB per Knotrel observation) |

Uncompressed, the peak total becomes about 36 GB; S1 gives the compressed figure. Between
sessions, closed windows can be archived (AGENTS.md cycle) to keep the start threshold.

**Revised estimate after S1 (r5, R5-5;** [`s1/DISK-2026-12-20.md`](s1/DISK-2026-12-20.md)**).**
- **Formal output:** about 25 GB, 30 GB with both spares, measured per observation in S1's
  smoke windows. A G1 observation at 1M with a final edge export takes 172–177 MB, of which
  152 MB is the uncompressed export.
- **Transient space:** under 1 GB at any moment. The work copies are APFS clones, and the largest
  write of an observation was 0.33 GB.
- **S0 inputs:** the 12 GB of S0 data on the host are the inputs (pristine copies, traces,
  datasets). The formal windows reuse them, and no other copy exists.
- **Archiving:** with 41.6 GB free on 2026-12-20, closed windows are archived between sessions
  (AGENTS.md cycle, each local deletion confirmed), so that each session starts above 35 GB.

**Thresholds.**
- **Start threshold:** 35 GB free on the whole volume, after the preparation steps.
- **Stop floor:** 20 GB.

macOS updates can stage snapshots on the same volume, which is why the start threshold keeps
a margin. Free space was 64 GB on 2026-12-17 and 61 GB on 2026-12-18 after the downloads. At
the 19 GB peak, about 42 GB stay free, above the 35 GB start threshold.

**Retention** (`AGENTS.md`):
- Raw evidence stays on the host under `evidence/ext-connectivity-v1.7.0-<timestamp>/`.
  This repository receives only analyses, reports and checksums.
- The closed campaign is archived in `knotrel/knotrel-qualification-evidence` as
  `ext/ext-connectivity-v1.7.0/…tar.zst` with both checksum files.
- Nothing is deleted without the maintainer's confirmation. That includes the database
  copies, which are regenerable from seeds.
- Pending archival is listed on the campaign page.

**Downloads that need the maintainer's approval** before the exploration. The sizes are
approximate and are confirmed from the vendor pages before download:

| Item | Approximate size | Source |
| --- | --- | --- |
| Knotrel server 1.7.0 for `aarch64-apple-darwin`, plus `SHA256SUMS` | 4.1 MB | GitHub release `v1.7.0` |
| Neo4j Community 2026.11.x Unix tarball, including the GDS plugin if it ships in `products/` | ~150–200 MB | neo4j.com download center |
| Neo4j GDS jar, if not bundled | ~50–100 MB | neo4j.com / GDS releases |
| Eclipse Temurin 21 JDK, macOS aarch64 | ~190 MB | adoptium.net |
| PostgreSQL 18.x macOS binaries | ~300 MB | the distribution linked from postgresql.org |
| Rust crates for the load tool (`tokio-postgres`, a Bolt driver, `hyper`, `hdrhistogram`) | ~20 MB | crates.io, recorded in `Cargo.lock` |

No Docker image is pulled. Every dataset is generated, except (r4, R4-4) the three SNAP edge
lists of [`REVISION-r4.md`](REVISION-r4.md) section 2, approved file by file by the maintainer,
downloaded once into an empty directory of the campaign evidence, treated as untrusted data,
verified against the recorded `Content-Length`, and their SHA-256
is frozen at download (SNAP publishes no checksums). Every other dataset stays generated.

| Item | Size (HTTP `Content-Length`, 2026-12-19) | Source |
| --- | --- | --- |
| `roadNet-PA.txt.gz` | 9 945 340 bytes | https://snap.stanford.edu/data/roadNet-PA.txt.gz |
| `web-Google.txt.gz` | 21 168 784 bytes | https://snap.stanford.edu/data/web-Google.txt.gz |
| `com-amazon.ungraph.txt.gz` | 4 501 435 bytes | https://snap.stanford.edu/data/bigdata/communities/com-amazon.ungraph.txt.gz |

G1-R adds about 7.5 GB on the host (pristine copies about 4.1 GB, evidence about 2.3 GB
uncompressed, traces and CSVs about 1 GB); the thresholds above are unchanged.

## 17. Phases before the freeze

1. **Tooling (development, no windows).**
   - `xcomp gen`, `xcomp trace` and `xcomp oracle`;
   - adapters for Knotrel HTTP, PostgreSQL and Neo4j Bolt in the load tool `xcomp load`;
   - the stage runner, the host lock and the resource sampler;
   - unit tests, and an oracle cross-check against Python on 10k datasets.
2. **Exploration (non-formal, labelled so, kept under `exploration/`).**
   - Neo4j candidates S1–S3 and PostgreSQL P1/P2 on the 10k datasets: plans, timings and
     the selection rationale.
   - The Neo4j driver: no official Rust driver exists. The load tool uses a community Bolt
     driver at a pinned version. The exploration measures the round trip of
     `RETURN 1` / `SELECT 1` / `GET /v1/info` for each adapter, and compares the Neo4j
     adapter with Neo4j's official Java driver on the same query. If the Rust adapter's
     median round trip exceeds the official driver's by more than 20 %, the Neo4j adapter
     moves to the official driver before the freeze (decision D7).
   - Never during heavy work by another session.
3. **Flush check** (5.6).
4. **Tuning per arm** (non-formal): each product's settings, starting from section 5,
   changed only with a recorded reason. Then the calibration of `R_low`, `R_high` and
   `R_low_u` per group and cell.
5. **Independent review** (5.7), recorded in `REVIEW.md`.
6. **Pre-freeze package to the maintainer (precision P7):**
   - the exploration results;
   - the final configurations and query texts;
   - the disk space needed;
   - the proposed calendar of sessions.

   Nothing below runs before the maintainer confirms.
7. **Smoke windows: S1** (non-formal, under the window rules; protocol and checks in
   [`s1/PLAN.md`](s1/PLAN.md), r3):
   - the approved checks of r3: dispatcher lateness at the lowest frozen rates with one
     configuration for every system (A2), the cause of the late sends with PostgreSQL (A3), the
     PostgreSQL memory method against `vmmap` (A4), the 100k sample sizes for p95 (A5), the
     Knotrel logging A/B (A6), the zstd compression ratio (A7), stage L and deviation 6, and the
     G3 batch path against the oracle (A8);
   - observation length;
   - warm-up adequacy per arm (r2, exploration finding E2): the R16 median of the first and
     last 5 s within 10 %. Otherwise the warm-up stage is lengthened before the freeze;
   - memory accounting;
   - oracle checks;
   - balance of the run order.
8. **Freeze record** `FREEZE.json`. A change caused by the smoke windows is reported to the
   maintainer before the freeze. Before the final freeze the maintainer receives the results of
   the S1 checks, the final configurations, the time budget and the disk space needed (r3, A10);
   formal measurement waits for the maintainer's approval. The record holds:
   - SHAs and artifact hashes;
   - configuration hashes, query texts and plans;
   - seeds and the SHA-256 of every dataset and trace;
   - the rates, the run order and the windows;
   - the analysis script's hash.

   The freeze commit adds only the freeze record.

## 18. Architectural differences and what this comparison does not show

| | Knotrel | PostgreSQL | Neo4j |
| --- | --- | --- | --- |
| Kind | single-purpose connectivity service; HTTP/JSON | general relational database; wire protocol | general graph database; Bolt |
| Connectivity | maintained dynamically (`cluster-forest`); a query reads the structure | computed per query by traversal (recursive CTE) | computed per query by bidirectional BFS; GDS labels as a derived index |
| Writes | edge link and cut; WAL with `F_FULLFSYNC` in durable mode | general transactions; WAL | general transactions; transaction log |
| Isolation | serial order of whole requests | READ COMMITTED; one snapshot per statement | READ COMMITTED; a query may see concurrent commits |
| Queries it can answer | connectivity only (and lifecycle state) | any SQL | any Cypher, paths, properties |
| Failure atomicity of a batch | none: a batch continues after an error | full | full |
| Platform here | release artifact, macOS native | native macOS (supported platform) | native macOS (development platform) |

**This comparison does not show:**
- performance on Linux, on production server hardware, over a network, or with clustering or
  replication;
- Neo4j Enterprise, whose runtimes and features differ from Community, or any GDS edition
  other than the free one;
- graphs above 1M nodes, or lifecycle (node activity) scenarios. With r4, the road
  network is an induced 1M-node subgraph of `roadNet-PA`, not the whole state network;
- the behaviour of other graphs of the same family: a G1-R result holds for that graph (r4),
  not for road, web or co-purchasing graphs in general;
- any workload other than Boolean pairwise connectivity: paths, distances, properties and
  analytics, where PostgreSQL and Neo4j can do what Knotrel cannot;
- operational costs: backup, monitoring, upgrades, staffing;
- a general ranking. A result holds for its dataset, its stage, its group and this host.

## 19. Report

The report follows `REPORT_TEMPLATE.md` in this directory. Its section **"Where Neo4j or
PostgreSQL is better, and why"** is required. It lists every cell where a PostgreSQL or Neo4j
arm is `FASTER` or `SMALLER` than its group's Knotrel arm. Each cell is explained from its
evidence: plans, profiles, resource samples. A cell with no explanation is listed as
"unexplained", never omitted. Unfavourable cells for any arm stay in the tables.

## 20. Decisions

All approved by the maintainer on 2026-12-18, with the precisions of section 0.

| # | Decision | Recommendation (r0) |
| --- | --- | --- |
| D1 | Approve the method: three groups, native layout, stages, oracle, analysis | approve |
| D2 | Matrix: core (19 formal windows, ~24 h of host time) or core + extended (+5 windows, ~6.5 h) | core first; decide on extended after the core report |
| D3 | PostgreSQL 18 (latest patch at freeze) or 19 | 18: continuity with the feeder campaigns |
| D4 | Neo4j Community 2026.11 or Enterprise (licence permitting publication) | Community |
| D5 | Include PG-CTE-U (G2) | include: it gives PostgreSQL its non-durable counterpart |
| D6 | Add PG-BFS (P2) if the exploration shows ≥ 2× over P1 | add, as a second PostgreSQL arm in G1 |
| D7 | Neo4j driver rule (20 % round-trip gate against the official driver) | approve |
| D8 | External review of SQL and Cypher before the freeze | welcome, not blocking |
| D9 | Approve the downloads of section 16 | approve before the exploration |
| D10 | Budget cap 26 h of formal host time, 5 windows per session, scheduling by the maintainer | approve |

## 21. Deliverables

- In this repository:
  - generators, traces, the oracle and the load tool with its three adapters
    (`crates/knotrel-benchmarks`, binaries `xcomp-*`);
  - the stage runner and host lock (`scripts/run_xcomp_window.py`);
  - the analyzer (`scripts/analyze_xcomp.py`) with tests;
  - configuration files, SQL, Cypher and plans under `config/`.
- The freeze record, the windows' checksums, the analyses and the report in
  `results/ext-connectivity-v1.7.0/`.
- The public page under **Competitors**, updated with each protocol revision and with the
  report.
- Separate product issues for confirmed bottlenecks. The measured candidate is never modified
  in place.

## 22. Reproducing these results

Added on 2026-12-20 at the maintainer's request ("ricordati che i test numerici dovranno essere
riproducibili": "remember that the numerical tests must be reproducible"). This section is
documentation and changes no rule. Every number this campaign publishes must be reproducible by a
third party from published material alone.

### 22.1 What is published for every number

- **Code:** the commit SHA of this repository and of the sibling `knotrel` checkout, with their
  dirty state, and the toolchain (`rustc` 1.100.0, `cargo build --release --locked`).
- **Binaries:** the SHA-256 of every measured binary: the load tool `xcomp` and each product.
  The measured binaries are archived (22.4).
- **Products:** version, download URL and SHA-256 (section 2, section 16), and the configuration
  files under `config/`, by commit permalink.
- **Inputs:**
  - the generator version and seed (1518) of each generated dataset;
  - for real-world graphs, the download URL and SHA-256, the importer version and the
    conversion script;
  - the SHA-256 of every canonical CSV, id map, trace and final-state sample.
- **Host:** the preflight report (`host-before.txt`, `host-after.txt`): model, memory, OS build,
  power, thermal state, swap and free disk.
- **Collection:** the window and plan specifications, the run order and its seed, the window
  rules (section 15), the exact commands and the scripts that ran, by commit.
- **Analysis:** the analyzer's SHA-256 and its command line.

### 22.2 From a clean checkout

1. Clone this repository at the published commit, with `knotrel` at its published commit
   checked out next to it (the core path dependency).
2. Build the load tool with Rust 1.100.0: `cargo build --release --locked -p xcomp`.
   - The binary's bytes depend on the checkout path, so a rebuild in another directory does not
     reproduce the archived binary's SHA-256. On 2026-12-20, a fresh clone at `4d85b2bd` gave
     `1addb824…` against `ad8388a6…` for the binary that imported the r4 graphs.
   - A rebuild is therefore checked by its outputs: datasets and traces must match the published
     SHA-256 byte for byte (step 4). The archived binary remains the measured identity.
3. Download each product from its published URL and check its SHA-256 (section 16).
4. Rebuild the inputs:
   - generated datasets and traces: `xcomp gen` and `xcomp trace` with the published seed;
   - real-world graphs (r4): fetch the three SNAP files with the `curl` commands in the header of
     `scripts/xcomp_r4_rebuild.sh`, then run
     `scripts/xcomp_r4_rebuild.sh XCOMP DOWNLOADS_DIR OUT_DIR`. The script checks the downloads,
     imports the three graphs with the published seed and counts, writes each trace and
     final-state sample, and checks every output against [`r4/SHA256SUMS`](r4/SHA256SUMS).
     Verified twice from scratch on 2026-12-20 ([`s1/R4-IMPORT.md`](s1/R4-IMPORT.md),
     "Reproducibility check").
5. Prepare the pristine data directories: `run_xcomp_window.py prepare --camp DIR --dataset ID`.

### 22.3 Re-running one window

On a host that meets section 13, and in the conditions of section 15 (the preflight checks them):

```bash
python3 scripts/run_xcomp_window.py window --camp DIR --spec window.json
```

Use the window specification and plan files of the freeze record, unchanged. The runner applies
the window rules: the host lock, preflight, the interference gate, the memory stop rule (A15), the
oracle checks after each observation, and the repeat of INVALID observations. The result is a
window directory in the format of `TOOLING.md`.

### 22.4 Re-running the analysis from the archived raw data

Every raw record is kept (section 9.1). A closed campaign is archived in
`knotrel/knotrel-qualification-evidence` (section 16; the archive repository's README describes
the layout). From a fresh clone of that repository:

1. Reassemble a split archive with `cat X.tar.zst.part-* > X.tar.zst`. First check the parts
   with `shasum -a 256 -c X.PARTS.sha256`.
2. Run `shasum -a 256 -c X.tar.zst.sha256`.
3. Extract with `zstd -d --long=27 -c X.tar.zst | tar -xf -`.
4. Check every extracted file against the per-file manifest: `shasum -a 256 -c X.FILES.sha256`,
   from the directory where the archive was extracted.
5. Decompress the raw records. For each observation, `zstd -d` every `*.rec.zst` and check the
   originals against `records.sha256`.
6. Run the analyzer at the published commit:
   `python3 scripts/analyze_xcomp.py --run DIR --out-json analysis.json --out-md analysis.md`.
   The analysis is a pure function of the window directories, so the output must equal the
   published analysis.

The oracle checks can be repeated the same way, offline, from the archived exports and traces
(`xcomp oracle`, `scripts/xcomp_oracle_crosscheck.py`).

### 22.5 What cannot be reproduced exactly, and how it is bounded

**Reproduced exactly** from the published material:
- inputs: datasets, id maps, subgraphs, traces and final-state samples (verified by SHA-256);
- the run order;
- the oracle's verdicts on the archived records;
- the analysis of the archived records.

**Not reproduced exactly: timing.** Latencies, throughputs, CPU and memory figures depend on:
- scheduling, frequency and thermal state;
- caches and background activity of the host;
- for open-loop stages, which operations complete within the 2 s deadline, so the set of
  timeouts and skipped updates of one run.

A rerun on the same host gives close values, not the same ones. A rerun on another host is a new
measurement, never a check of these values.

**How the protocol bounds the noise:**
- **Independent runs:** every observation is a separate process start from a pristine copy.
- **Balanced order:** each arm takes each position equally often (Williams design in G1, ABBA in
  two-arm blocks), and the order is drawn from the frozen seed (11.2).
- **Rounds:** 6 rounds in G1 and 8 in two-arm blocks (11.3). Each estimate carries the
  order-statistic interval over rounds (12.1), which shows the run-to-run spread on this host.
- **Classes against margins** (10 % for time and throughput, 25 % for p99, 12.2): a class needs
  the whole interval beyond the margin, so a difference within the spread gives no class.
- **Host conditions and the interference gate** (section 15): a disturbed observation is INVALID
  and repeated once, never averaged in.
- **Sample-size rules for tails** (8.1, 9.1): p99 and p95 are reported only with enough
  observations; otherwise they are labelled TAIL_LIMITED.

A third party should therefore compare classes and intervals, not single values, and should
expect agreement within the published spread on comparable hardware.

## Revisions

| Revision | Date | Change |
| --- | --- | --- |
| r0 | 2026-12-17 | first draft for review |
| r1 | 2026-12-18 | maintainer approval of D1–D10 with precisions P1–P7 (section 0): G2 non-durable, with its disk handling explained (5.1); measurement of the PG-BFS criterion (5.3); independent review required (5.7); formal windows capped at 26 h in agreed sessions (14); a pre-freeze package before any smoke or formal window (17) |
| r3 | 2026-12-19 | maintainer approval of the S0 recommendations with conditions A1–A10 (section 0): G3 stale bound 1 s with 250 ms and literal sensitivity, all published, chosen after S0 (10.4, 12.3); dispatcher full yield for every system (8.2); CLIENT_LIMITED a stage flag, lower bounds, excluded from ratios and conclusions (3, 9.4); PostgreSQL memory counted with the shared segment once, unvalidated totals give no class and no claim, budget unresolved (9.2, 12.2); rate rule for an arm with no holding rate and p95 with a minimum sample (8.1, 9.1); Knotrel `RUST_LOG=warn` (5.2); every raw record kept, compressed with zstd (9.1); partial batches in G3 stage L checked in S1 (10.4); S1 protocol (17, `s1/PLAN.md`). |
| r4 | 2026-12-19 | approved by the maintainer with recommendations R4-1 to R4-5 (section 0; [`REVISION-r4.md`](REVISION-r4.md)): cap raised to 30 h (P6); block G1-R of three SNAP graphs (`roadNet-PA` as an induced 1M-node subgraph, `web-Google`, `com-Amazon`) with the G1 arms, workloads and oracle (6, 11.1); verified downloads with frozen checksums instead of "no external dataset" (16); restore churn rule for real graphs; budget +4.2 h formal (14); scope (18); report sections (REPORT_TEMPLATE). |
| r4 (documentation, 2026-12-20) | 2026-12-20 | section 22, "Reproducing these results", added at the maintainer's request: what is published for every number, the steps from a clean checkout, re-running one window, re-running the analysis from the archived raw data with the manifest checks, and what cannot be reproduced exactly (timing) with the bounds the protocol already gives. No rule changed. |
| r5 | 2026-12-20 | approved by the maintainer with conditions R5-1 to R5-5 (section 0; [`REVISION-r5.md`](REVISION-r5.md)): admissible intermediate states in the check of concurrent stages, the three S1 false positives documented, positive and negative tests (10.3); cancel at the 2 s deadline with each product's own mechanism and a preliminary PostgreSQL test (8.2); descriptive tail latencies at 100k (8.1, 9.1, 12.2, 12.3); `INSUFFICIENT_SAMPLE` for Q− cells of `snap-amazon` (12.2, 12.3); `.noindex` campaign directory and settle wait (15); disk accounting after S1 (16). |
| r2 confirmed | 2026-12-20 | the maintainer confirmed r2 together with the pre-freeze decisions D-VER, D-IN, D-FS and D-CORE ("Approvo tutte"; section 0). No rule changed. |
| r6 | 2026-12-20 | approved by the maintainer ("Approvo tutte"; section 0; [`REVISION-r6.md`](REVISION-r6.md)): block K in 3 windows, one per dataset (11.1, 14); the 15 s fallback only for the 1M G1 and the G1-R windows (8.1, 14); block I in the window runner before the freeze (11.1). |
| r2 | 2026-12-18 | proposed in the pre-freeze package, pending the maintainer's confirmation: PG-BFS criterion met and PG-BFS run inside the PG-CTE observation (5.3, 11.1); Q− endpoint order randomized and reported in two sub-classes (7.1); open-loop rates from the G1 main arms (8.1); budget and window-length fallback (14); disk estimate from the exploration (16). Resolutions of the independent review (`REVIEW.md`): P2 fixed to linear work per level and its criterion evaluated again (5.3); GDS labels by `mutate` on generations switched atomically (5.4); per-transaction timeouts of 2 s for every product (5.2–5.4); Knotrel queue and keep-alive limits (5.2); PostgreSQL load order, set-based batches, `shared_buffers` 2 GB, `max_connections` 80 (5.3); Cypher batch with `WHEN` (5.4); Q− endpoints uniform over nodes and Q+l defined as in the code (7.1); retries (8.2); OS file cache reported (9.2); CLIENT_LIMITED stages (9.4); every update path checked against the oracle (10.5); tie rule for the Cypher selection, disclosed as added after the data (5.4). |
