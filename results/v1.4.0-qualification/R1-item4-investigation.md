# Item 4 investigation: V1 `core_sparse_traversal_10k_compact-workspace_warmed`

Preparatory evidence for amendment R1 ([PLAN §15.4](PLAN.md#154-item-4-investigation-decides-nothing-by-itself)),
2026-12-04. Nothing here is data, and nothing here changes a class. Attempt 1 measured this cell
as **REGRESSION**, +11.1 % [+6.3, +17.6], and that stands as measured.

**Outcome: no cause in knotrel's code was found. The difference follows code placement**
(PLAN §15.3, case 3). Under the disposition of 2026-12-04 the item goes to the maintainer for
acceptance by name.

## What was compared

These are attempt 1's own harness binaries: the v1.0.0 A harness (knotrel-benchmarks `df635a1e`)
built against each arm with rustc 1.100.0.
- `B` = knotrel `3db99e5`, the v1.3.0 reference arm of V1.
- `C` = candidate `be53ba3`.

The workload is the cell's own: `chain-split-rejoin-v1`, 10 000 nodes, seed 42, engine
`compact-workspace`. To reduce timer and process noise, the A/B runs below used 3 000 rounds
instead of 100. Trace fingerprints were equal on every run.

## Findings

1. **Where the time goes.** In both binaries the cell's time is queries: `query_true` and
   `query_false` take about 99 % of it, while link and cut take nanoseconds. A `sample` profile
   (40 000 rounds, 4 s) puts nearly every sample in `Graph::connected_with_workspace`: B 2 946,
   C 3 402.
2. **The source of that path did not change.** `workspace.rs` and `Graph::connected*` are not
   in `git diff 3db99e5..be53ba3`. `Graph` gains one field, `list_capacity`. It is updated on
   link, on the insertion path and on node-list release, never in a query.
3. **The machine code of the hot function is identical.** The disassembly of
   `connected_with_workspace` has the same 254 lines in both binaries, every immediate and field
   offset included. Only the call targets' addresses differ. The function's start differs:
   0x…084 (4 mod 64) in B, 0x…250 (16 mod 64) in C.
4. **The difference follows placement.** Both arms were rebuilt with
   `-C llvm-args=-align-all-functions=6 -C llvm-args=-align-loops=64`, with the same sources,
   lockfiles and toolchain. The hot function then starts at 0 mod 64 in both. Medians of the
   paired log ratios, C against B, with order statistics as a rough spread:

   | Builds | Pairs | `compact-workspace` | `compact-bfs` (control) |
   |---|---|---|---|
   | original (attempt 1 binaries) | 12 | +18.6 % [r3 +12.1, r10 +28.5] | −3.8 % [−10.7, +2.5] |
   | original, repeat | 12 | +13.5 % [−4.0, +29.8] | −5.3 % [−12.0, +4.0] |
   | aligned | 12 | −1.8 % [−13.4, +4.8] | +1.9 % [−16.9, +16.5] |
   | original, 4-binary replicate | 20 | +18.3 % [r6 +9.2, r15 +20.8] | |
   | aligned, same replicate | 20 | +2.2 % [−1.6, +15.5] | |

   In the same replicate, aligning C alone makes it 10.3 % faster [−15.2, −2.4]. Aligning B
   alone changes it by −2.3 % [−4.9, +6.9]. The candidate's default placement of this loop is
   the slow one. With equal placement the two versions are within the 10 % threshold.

Caveats: these are short A/Bs on a host that was not restarted, and they are noisy, as
earlier A/Bs on this host were. They show direction, not a class. The aligned builds are
diagnostic only and are not release builds.

## For the maintainer

- **Item 4:** accept by name, as a code-placement effect on a query path whose code is
  unchanged. Under §15.3 case 3, the R1 figure for this cell is reported next to attempt 1 and
  decides nothing.
- **Not decided here:** whether knotrel should pin hot-loop alignment in its release profile,
  so that unrelated changes stop moving this microbenchmark. That is a product change to
  propose separately, and it is not part of the R1 scope.

Evidence: `evidence/v1.4.0-qualification-R1-prep/item4-investigation/` in the private archive.
It holds the A/B records, profiles, disassembly and the aligned binaries' hashes.
