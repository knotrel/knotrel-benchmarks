//! `first-request`: the cost of the first request of a fresh `knotrel-client`
//! sent to a non-owner (421, then the followed request) against one sent to
//! the owner, and the steady cost once the owner is cached (plan C1c).
//!
//! The probe links the candidate's `knotrel-client`, so the hint-following
//! code measured is the released one. The client reports no hop count, so the
//! probe installs a [`tracing`] subscriber that counts the client's own
//! "following an owner hint" events: each timed request records how many
//! hints it followed, and a first request to the non-owner must follow
//! exactly one (to the owner none).

use std::sync::atomic::{AtomicU64, Ordering};
use std::time::{Duration, Instant};

use knotrel_client::{Batch, Client, GraphId, Operation};
use serde_json::json;
use tracing::field::{Field, Visit};
use tracing::span::{Attributes, Id, Record};
use tracing::{Event, Metadata, Subscriber};

use crate::args::Args;
use crate::rng::SplitMix64;
use crate::stats::summary;
use crate::wire::normalize;

/// Owner hints the client followed, process-wide.
static HINTS: AtomicU64 = AtomicU64::new(0);
/// `graph_moving` retries of the client, process-wide.
static MOVING: AtomicU64 = AtomicU64::new(0);

/// A subscriber that only counts `knotrel-client` events by message.
struct ClientEvents;

/// Extracts an event's message.
struct Message(String);

impl Visit for Message {
    fn record_debug(&mut self, field: &Field, value: &dyn std::fmt::Debug) {
        if field.name() == "message" {
            self.0 = format!("{value:?}");
        }
    }
}

impl Subscriber for ClientEvents {
    fn enabled(&self, metadata: &Metadata<'_>) -> bool {
        metadata.target().starts_with("knotrel_client")
    }

    fn new_span(&self, _: &Attributes<'_>) -> Id {
        Id::from_u64(1)
    }

    fn record(&self, _: &Id, _: &Record<'_>) {}

    fn record_follows_from(&self, _: &Id, _: &Id) {}

    fn event(&self, event: &Event<'_>) {
        let mut message = Message(String::new());
        event.record(&mut message);
        if message.0.contains("following an owner hint") {
            HINTS.fetch_add(1, Ordering::Relaxed);
        } else if message.0.contains("the graph is moving") {
            MOVING.fetch_add(1, Ordering::Relaxed);
        }
    }

    fn enter(&self, _: &Id) {}

    fn exit(&self, _: &Id) {}
}

fn client(endpoint: &str, nodes: &[String]) -> Result<Client, String> {
    let mut builder = Client::builder()
        .endpoint(endpoint)
        .map_err(|e| e.to_string())?;
    for node in nodes {
        if node != endpoint {
            builder = builder.trusted_endpoint(node).map_err(|e| e.to_string())?;
        }
    }
    builder
        .timeout(Duration::from_secs(30))
        .build()
        .map_err(|e| e.to_string())
}

fn read_batch(rng: &mut SplitMix64, n: u64, size: usize) -> Batch {
    Batch::new((0..size).map(|_| Operation::Connected {
        source: rng.below(n),
        target: rng.below(n),
    }))
}

/// One timed batch: its latency and the hints followed.
async fn timed(client: &Client, graph: &GraphId, batch: &Batch) -> Result<(u64, u64), String> {
    let hints = HINTS.load(Ordering::Relaxed);
    let t0 = Instant::now();
    let results = client
        .graph(graph.clone())
        .batch(batch)
        .await
        .map_err(|e| e.to_string())?;
    let lat = t0.elapsed().as_nanos() as u64;
    if results.len() != batch.operations().len() {
        return Err(format!(
            "{} results for {} operations",
            results.len(),
            batch.operations().len()
        ));
    }
    Ok((lat, HINTS.load(Ordering::Relaxed) - hints))
}

/// Runs `first-request` and prints one JSON line.
pub fn run(args: &Args) -> Result<(), String> {
    let nodes: Vec<String> = args.list("nodes")?.iter().map(|n| normalize(n)).collect();
    let graph = GraphId::new(args.get("graph")?).map_err(|e| e.to_string())?;
    let owner_index: usize = args.parse("owner-index")?;
    let instances: usize = args.parse_or("instances", 200)?;
    let steady: usize = args.parse_or("steady", 1000)?;
    let n: u64 = args.parse("n")?;
    let size: usize = args.parse_or("read-batch", 8)?;
    let seed: u64 = args.parse_or("seed", 1)?;
    if owner_index >= nodes.len() || nodes.len() < 2 {
        return Err("--owner-index must name one of at least two --nodes".into());
    }
    let non_owner_index: usize =
        args.parse_or("non-owner-index", if owner_index == 0 { 1 } else { 0 })?;
    if non_owner_index == owner_index || non_owner_index >= nodes.len() {
        return Err("--non-owner-index must name another node".into());
    }
    tracing::subscriber::set_global_default(ClientEvents).map_err(|e| e.to_string())?;
    let owner = nodes[owner_index].clone();
    let non_owner = nodes[non_owner_index].clone();
    let runtime = tokio::runtime::Builder::new_current_thread()
        .enable_all()
        .build()
        .map_err(|e| format!("tokio runtime: {e}"))?;
    let mut rng = SplitMix64::new(seed);
    runtime.block_on(async {
        let mut first_non_owner = Vec::with_capacity(instances);
        let mut first_owner = Vec::with_capacity(instances);
        let mut paired_extra = Vec::with_capacity(instances);
        let mut bad_hops = 0u64;
        for i in 0..instances {
            // Alternate the order, so neither arm always runs first.
            let mut pair = [(0u64, 0u64); 2];
            for step in 0..2 {
                let to_owner = (step == 0) == (i % 2 == 0);
                let endpoint = if to_owner { &owner } else { &non_owner };
                let fresh = client(endpoint, &nodes)?;
                let batch = read_batch(&mut rng, n, size);
                let (lat, hops) = timed(&fresh, &graph, &batch).await?;
                let expected = if to_owner { 0 } else { 1 };
                if hops != expected {
                    bad_hops += 1;
                }
                pair[usize::from(to_owner)] = (lat, hops);
            }
            first_non_owner.push(pair[0].0);
            first_owner.push(pair[1].0);
            paired_extra.push(pair[0].0 as i64 - pair[1].0 as i64);
        }
        // Steady state: one client started at the non-owner, owner cached
        // after its first request; and one client started at the owner.
        let mut steady_cached = Vec::with_capacity(steady);
        let mut steady_owner = Vec::with_capacity(steady);
        let mut steady_hops = 0u64;
        let cached = client(&non_owner, &nodes)?;
        let direct = client(&owner, &nodes)?;
        timed(&cached, &graph, &read_batch(&mut rng, n, size)).await?;
        timed(&direct, &graph, &read_batch(&mut rng, n, size)).await?;
        for _ in 0..steady {
            let (lat, hops) = timed(&cached, &graph, &read_batch(&mut rng, n, size)).await?;
            steady_cached.push(lat);
            steady_hops += hops;
            let (lat, hops) = timed(&direct, &graph, &read_batch(&mut rng, n, size)).await?;
            steady_owner.push(lat);
            steady_hops += hops;
        }
        let mut extra_sorted = paired_extra.clone();
        extra_sorted.sort_unstable();
        let pick = |q: f64| -> Option<i64> {
            if extra_sorted.is_empty() {
                return None;
            }
            let rank = (q * extra_sorted.len() as f64).ceil() as usize;
            Some(extra_sorted[rank.clamp(1, extra_sorted.len()) - 1])
        };
        let p50 = |values: &[u64]| crate::stats::percentile(values, 0.5).map(|v| v as i64);
        let line = json!({
            "cmd": "first-request",
            "nodes": nodes,
            "owner": owner,
            "non_owner": non_owner,
            "instances": instances,
            "read_batch": size,
            "first_non_owner_ns": summary(&first_non_owner),
            "first_owner_ns": summary(&first_owner),
            "extra_first_p50_ns": p50(&first_non_owner).zip(p50(&first_owner)).map(|(a, b)| a - b),
            "paired_extra_ns": {"p50": pick(0.5), "p99": pick(0.99), "n": extra_sorted.len()},
            "first_requests_with_wrong_hint_count": bad_hops,
            "steady": steady,
            "steady_cached_ns": summary(&steady_cached),
            "steady_owner_ns": summary(&steady_owner),
            "steady_hints_followed": steady_hops,
            "graph_moving_retries": MOVING.load(Ordering::Relaxed),
        });
        println!("{line}");
        Ok::<(), String>(())
    })
}
