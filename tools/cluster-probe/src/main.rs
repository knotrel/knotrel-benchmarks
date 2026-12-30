//! Cluster probe for the knotrel v1.5.0 qualification
//! (`results/v1.5.0-qualification/PLAN.md`, sections 4.5 and 7: C1c, C2, C4,
//! and the fallback load of C1b).
//!
//! ```text
//! cluster-probe first-request --nodes URL,URL[,URL] --graph ID --owner-index I --n N
//!     [--non-owner-index J] [--instances 200] [--steady 1000] [--read-batch 8] [--seed S]
//!
//! cluster-probe load --nodes URL,... --graphs ID,... --n N --seed S --duration-s D
//!     --ack-log FILE [--writers W] [--readers R] [--mixed C --read-pct P]
//!     [--batch 64] [--read-batch 8] [--graph-seed 5000001] [--warmup-s 0]
//!     [--request-log FILE] [--stop-file FILE] [--start cached|random]
//!     [--no-follow --expect-owner NODE] [--deadline-s 30] [--max-resends 5]
//!     [--write-rate CALLS/S] [--read-rate CALLS/S]
//! ```
//!
//! Every subcommand prints one JSON line on stdout; errors go to stderr with
//! exit status 2 (usage) or 1 (failure).
//!
//! # `first-request` (C1c)
//!
//! For each of `--instances` fresh `knotrel-client` instances (each with its
//! own connection pool, every node trusted), it times the first `connected`
//! batch of `--read-batch` pairs sent to the non-owner (421, then the followed
//! request) and, from another fresh instance, the first batch sent to the
//! owner, alternating which goes first. Then one client started at the
//! non-owner (owner cached after one request) and one started at the owner
//! each send `--steady` batches, interleaved. Reported: p50/p95/p99 of each
//! series, the difference of the first-request medians and the paired
//! per-instance difference, and the hints followed (from the client's own
//! `tracing` events: one per first request to the non-owner, none otherwise).
//!
//! # `load` (C2, C4, and C1b without contention-probe)
//!
//! Closed-loop workers through a transparent router that follows the
//! documented hint rules (module [`wire`]); see module [`load`] for the
//! workload. `--writers` send write batches of `--batch` toggles, `--readers`
//! `connected` batches of `--read-batch`, `--mixed` clients either one with
//! probability `--read-pct`. Each call picks a graph of `--graphs` uniformly;
//! all graphs share the topology `generate(Topology::Sparse, --n,
//! --graph-seed)` the runner built, which writers need to avoid base edges.
//! `--start cached` (default) starts each call at the graph's remembered owner
//! (else the worker's home node, `index % nodes`); `random` at a random node.
//! `--no-follow` makes a 421 final (C1b): it counts as the expected answer when
//! its hint names `--expect-owner`. The load ends after `--duration-s` or as
//! soon as `--stop-file` exists; calls in the first `--warmup-s` are logged
//! but left out of the summary.
//!
//! `--write-rate` and `--read-rate` (new for the v1.9.0 replication campaign)
//! make the writers or the readers send at a fixed total rate: module [`load`].
//!
//! - **Ack log** (JSON lines): every write batch acknowledged with 200, with
//!   `status: "acked"`, the graph, worker, sequence, `Idempotency-Key`, the
//!   operations (`["l"|"c", a, b]`), the commit position
//!   (`X-Knotrel-State-Version`), the index of the answering node, send and
//!   answer times (Unix ns), hints followed, `graph_moving` answers and
//!   resends; and every write left with an unknown outcome, with `status:
//!   "unknown"`.
//! - **Request log** (CSV, optional): one line per call with its kind, graph
//!   index, start time (Unix ns), latency, final status and class, answering
//!   node, hints, `graph_moving` answers and wait, `graph_owner_unavailable`
//!   answers, resends, unreachable connections, commit position and whether it
//!   is in the measured window.
//! - **Summary** (stdout): per kind (`write`, `read`) and overall: calls, OK
//!   answers and their rates, latency percentiles (all calls and per final
//!   class), every exchange by class with its total time (421 and 503
//!   included), the `Retry-After` values seen, and up to 50 unexpected final
//!   answers.
//!
//! # Building
//!
//! The `knotrel-client` dependency is the path
//! `../../../knotrel/crates/knotrel-client`: the knotrel checkout is the
//! sibling `knotrel` of this repository's checkout, as for
//! `tools/lifecycle-probes`. To build against another checkout without moving
//! it, use a scratch directory holding a symbolic link `knotrel` to that
//! checkout and a directory `kb/tools` with a symbolic link `cluster-probe` to
//! this crate, and pass `--manifest-path <scratch>/kb/tools/cluster-probe/Cargo.toml`
//! (Cargo resolves the relative path from the manifest path as given):
//!
//! ```text
//! mkdir -p S/kb/tools && ln -s /path/to/knotrel-checkout S/knotrel
//! ln -s "$PWD/tools/cluster-probe" S/kb/tools/cluster-probe
//! CARGO_TARGET_DIR=$PWD/target-cluster-probe cargo +1.100.0 build --release --offline \
//!     --manifest-path S/kb/tools/cluster-probe/Cargo.toml
//! ```

mod args;
mod first;
mod load;
mod rng;
mod stats;
mod wire;

use args::Args;

fn main() {
    let mut argv = std::env::args().skip(1);
    let command = argv.next().unwrap_or_default();
    let args = match Args::parse_from(argv) {
        Ok(args) => args,
        Err(error) => {
            eprintln!("cluster-probe: {error}");
            std::process::exit(2);
        }
    };
    let result = match command.as_str() {
        "first-request" => first::run(&args),
        "load" => load::LoadConfig::from_args(&args).and_then(load::run),
        _ => {
            eprintln!("usage: cluster-probe first-request|load --help-in-source (see src/main.rs)");
            std::process::exit(2);
        }
    };
    if let Err(error) = result {
        eprintln!("cluster-probe {command}: {error}");
        std::process::exit(1);
    }
}
