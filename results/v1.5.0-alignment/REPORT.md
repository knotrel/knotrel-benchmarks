# Function and loop alignment in the release profile (knotrel#290)

Evaluation for knotrel 1.5.0, 2026-12-08. It answers knotrel#290: should knotrel pin
function and loop alignment (`-C llvm-args=-align-all-functions=6`,
`-C llvm-args=-align-loops=64`) in the build of its release binaries?

**Recommendation: do not pin. Close knotrel#290.** The flags do remove the placement
effect on the V1 cell that moved in v1.4.0. But a knotrel build setting cannot reach that
cell, the flags slow other cells by up to 8 %, and they grow the server binary by 6 %.
Section 5 proposes how to handle placement effects in qualification instead.

These are exploratory A/Bs of a few minutes each, on the quiet measurement host. They show
direction and size, not a qualification class. Nothing here is qualification data.

## 1. Where a knotrel build setting applies

This is the first finding, and it decides most of the question.

- **V1's core cells, K1 and K2 run in the benchmark harness** (`knotrel-benchmarks`,
  `cf5-core`). The harness is built in the knotrel-benchmarks workspace, which has its own
  `[profile.release]` (`lto = "thin"`, `codegen-units = 1`). knotrel-core is a path
  dependency of it. Cargo applies only the profile and `.cargo/config.toml` of the workspace
  being built. A setting in knotrel's `Cargo.toml` or `.cargo/config.toml` therefore never
  reaches these cells.
- **Users of the library crates** build knotrel-core with their own profile. A knotrel
  setting does not reach them either.
- **The only binaries a knotrel setting changes** are those built in the knotrel workspace:
  `knotrel-server` from the release workflow (`cargo build --release --locked --target <t>
  -p knotrel-server`), and V1's HTTP cells, which run that server. Those cells are dominated
  by HTTP and system calls, not by one tight loop.
- On stable Rust, a Cargo profile cannot carry `-C llvm-args` (`profile-rustflags` is
  unstable). Pinning would need `rustflags` in `.cargo/config.toml` or `RUSTFLAGS` in the
  release workflow.

So pinning in knotrel would not stop the v1.4.0 microbenchmark from moving. To affect that
cell, the flags would have to go in the harness build, and section 3 shows that costs more
than it saves.

## 2. Setup

- knotrel `f6aa9db` (main), knotrel-benchmarks `1cc4e2c7` (main), rustc 1.100.0,
  aarch64-apple-darwin, AC power, no other load (top process under 15 % of one core).
- The harness was built as in the v1.4.0 qualification (`cargo build --release --locked -p
  knotrel-benchmarks --bin knotrel-benchmarks --bin cf5-core`), with knotrel-core pointing at
  the knotrel checkout above. "on" adds `RUSTFLAGS="-C llvm-args=-align-all-functions=6 -C
  llvm-args=-align-loops=64"`; "off" is the unchanged build.
- **Unrelated change.** `tools/build_core_pad.sh` inserts K `black_box` statements into
  `ReferenceGraph::connected` in knotrel-core. That function is not on any measured path.
  Each statement shifts the code after it by 12 bytes. The start of the hot function
  `Graph::connected_with_workspace` (from `nm`) then takes these offsets mod 64:

  | Variant | k0 | k1 | k2 | k3 | k4 | k6 | k8 |
  |---|---|---|---|---|---|---|---|
  | off | 48 | 60 | 8 | 20 | 32 | 44 | 4 |
  | on | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

  This covers v1.3.0's fast offset (4) and comes close to v1.4.0's slow one (16).
- `tools/ab.py` runs the variants interleaved in a shuffled order each round. Round 0 is a
  warmup that is discarded. It checks that every run has the same trace fingerprint. It
  reports the median, and the median of the paired log ratios against a reference variant,
  with the quartile order statistics as a rough spread.
- Commands are the cells' own: V1 `chain-split-rejoin-v1`, 10 000 nodes, seed 42,
  `compact-workspace`, at 1 000 rounds instead of 100 to reduce timer noise; K1 and K2 as in
  `v140q-matrix.json` (K2 at 10⁵ vertices only, to stay within minutes).

## 3. Results

### V1 `core_sparse_traversal_10k_compact-workspace_warmed`: the placement effect and the fix

Medians of 12 interleaved rounds (`workload_wall_ns`, ms):

| Offset of the hot function | k0 | k1 | k2 | k3 | k4 | k6 | k8 | Spread (max/min) |
|---|---|---|---|---|---|---|---|---|
| off | 63.4 | 53.9 | 63.3 | 53.7 | 61.8 | 56.2 | 54.8 | **18 %** |
| on | 53.2 | 53.9 | 54.1 | 54.0 | 54.4 | 53.4 | 53.6 | **2.2 %** |

- **With the flags off**, an unrelated 12–96-byte change moves the cell by up to 18 %, more
  than the 10 % tolerance. This reproduces the v1.4.0 finding on current main, with a
  controlled change.
- **With the flags on**, the cell stays within about ±4 % of `on-k0` at every offset (paired
  medians +0.2 % to +3.7 %), and at the fast level. In the same run, `off-k0` was +17.9 %
  [+10.4, +21.2] slower than `on-k0`, and `off-k3` was −2.0 % [−4.7, +2.7].

The flags stabilise this cell. The cost is in the next table.

### K1 and K2: the flags have their own cost

Four variants, 10 rounds: `off-k0` (reference), `on-k0`, `off-k3`, `on-k3`. Full output:
[`k1-k2-ab.txt`](k1-k2-ab.txt). Paired median against `off-k0`:

| Cell | on-k0 | off-k3 | on-k3 |
|---|---|---|---|
| K1 `ett` dense-bridge-churn, 2 048 | **+8.0 %** [+5.4, +10.4] | −0.7 % | **+8.4 %** [+2.4, +11.1] |
| K1 `ett` redundant-bridge-churn, 2 048 | **+6.4 %** [+4.9, +12.5] | −0.5 % | **+7.0 %** [+5.0, +11.2] |
| K1 `compact-bfs` sustained-churn-blocks | **+7.7 %** [+3.6, +11.3] | +0.1 % | **+6.9 %** [+5.0, +10.7] |
| K1 `compact-bfs` cycle-alternatives | −0.5 % | −5.4 % [−8.2, −3.2] | **+6.0 %** [+4.5, +7.7] |
| K1 `compact-bfs` components-join-split | −4.7 % | −6.6 % [−10.7, −0.5] | +4.1 % [+0.3, +12.7] |
| K1 `hdt` dense-bridge-churn | +3.2 % | +2.4 % | +3.3 % |
| K1 `cluster-forest`, all 8 families | −1.6 % to +1.0 % | −0.8 % to +0.6 % | −2.0 % to +1.0 % |
| K2 at 10⁵, 4 engines, update and query | −1.6 % to +0.3 % | −0.2 % to +0.5 % | −0.6 % to +0.6 % |

The other K1 cells are within ±3 % in every variant, apart from `compact-bfs`
chain-split-rejoin and `ett` cycle-alternatives. Their spreads are wide (up to ±25 % and
more), and their medians are within ±6 % in every variant.

- **Systematic slowdowns.** Three K1 cells are 6–8 % slower with the flags at both padding
  levels. Aligning every loop to 64 bytes inserts padding, some of which is executed, and it
  spreads hot code over more cache lines. Pinning in the harness would add a known bias of
  this size to these cells in every qualification.
- **The flags do not remove placement sensitivity everywhere.** `compact-bfs`
  cycle-alternatives moves by 6.5 % between `on-k0` and `on-k3`, more than it moves with the
  flags off. Aligning functions and loops fixes one source of placement variation (loop and
  function start), not all of them (branch-target and cache-set layout inside a function).
- K2 is insensitive to both placement and the flags at this size.

### Binary size (`knotrel-server`, release workflow command, aarch64-apple-darwin)

| Build | File size | `__text` |
|---|---|---|
| off | 9 964 640 B | 5 857 444 B |
| on | 10 560 416 B (**+6.0 %**) | 6 450 208 B (**+10.1 %**) |

The harness binary grows by 9.3 % (1 069 360 B to 1 168 624 B).

## 4. Reproducible builds and targets

- **Determinism.** Two clean builds of `knotrel-server` with the flags, in separate target
  directories and with `SOURCE_DATE_EPOCH` set as in the release workflow, are byte-identical
  (SHA-256 `f7dcebad2c191c75…`). The flags themselves do not break reproducibility.
- **`scripts/check-reproducible-build.sh` would need a change.** For a local rebuild it sets
  `RUSTFLAGS` to the `--remap-path-prefix` it needs. `RUSTFLAGS` overrides any `rustflags` in
  `.cargo/config.toml`, so a config-file setting would silently drop out of the local
  rebuild, and the check would fail. Putting the flags in the release workflow's `RUSTFLAGS`
  instead would need the same change in the script. Either way, the reproducible-build
  procedure would change. That is a reason to stop and ask, not to proceed.
- **Targets.** The release workflow builds x86_64-unknown-linux-gnu, aarch64-apple-darwin and
  x86_64-pc-windows-msvc; the reproducible-build workflow checks the first two. Both options
  are generic LLVM code-generation options (`rustc -C llvm-args=--help-hidden` lists them for
  every backend), so all three targets would accept them. Only aarch64 was built here: the
  x86_64 standard libraries are not installed on this host.
- **x86_64 and aarch64 differ.** LLVM's x86_64 default already aligns functions and loops to
  16 bytes. On aarch64, as measured here, functions start at 4-byte boundaries. Going to 64
  bytes changes different amounts of code on each target. Each target's size and speed would
  have to be measured separately. The aarch64 figures above do not carry over to x86_64.
- `-C llvm-args` options are LLVM internals, not a stable rustc interface. Their names and
  units have changed between LLVM releases: `-align-loops` takes bytes, while
  `-align-all-functions` takes a log2 value. Each toolchain update would need a check.

## 5. Proposal: qualifying a release-profile change, and placement in general

**A change to knotrel's release build settings**, if one is proposed later:

1. Its scope is what the setting reaches: `knotrel-server` built by the release workflow.
   Library users and the benchmark harness are outside it (section 1).
2. Isolate the setting from code changes with a **same-source A/B**: the 1.5.0 candidate built
   twice, with and without the setting, with the same toolchain and lockfile. V1's HTTP cells
   and V2 run on these two server binaries, as short paired runs. A difference beyond
   tolerance sends the setting back.
3. Report binary size and `__text` for each release target, and run
   `scripts/check-reproducible-build.sh` against a release dry-run bundle that was built with
   the setting.
4. The comparison against v1.4.0 stays the normal release qualification of the candidate
   (knotrel#189). With step 2 done, any difference there comes from code, not from the
   setting.

**Placement effects in qualification (recommended instead of pinning).** When a core
microbenchmark exceeds tolerance and its hot function's code is unchanged (the v1.4.0 item 4
pattern):

1. Build each arm at 4–7 padding offsets with `tools/build_core_pad.sh`. That takes a few
   minutes; the padding goes in an unrelated function, and the hot function's offset is
   checked with `nm`.
2. Run a short interleaved A/B over all offsets of both arms with `tools/ab.py`.
3. Compare the arms over their offsets (for example, the median over offsets, or the fast
   and slow levels separately). If the ranges overlap and the difference follows the
   offset, record the item as a placement effect, as in v1.4.0, with this evidence attached.

This takes minutes, keeps the harness build identical to what users get, and replaces the
diagnostic aligned build of v1.4.0. Whether to add it to the 1.5.0 qualification plan is for
the maintainer to decide (knotrel#189).

## Evidence

- Tools: [`tools/build_core_pad.sh`](tools/build_core_pad.sh), [`tools/ab.py`](tools/ab.py).
- K1 and K2 output: [`k1-k2-ab.txt`](k1-k2-ab.txt).
- Raw per-round values (`v1-off.json`, `v1-on.json`, `k.json`) are on the host in
  `evidence/v1.5.0-wp-p-alignment/`; their SHA-256 sums are in
  [`evidence-sha256.txt`](evidence-sha256.txt). They go to the private evidence archive with
  the 1.5.0 campaign.
