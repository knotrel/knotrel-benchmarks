//! Fixed-rate requests to one `knotrel-server` over plain HTTP or TLS, for the client TLS
//! cost measurement (`results/v1.9.0-client-tls/PLAN.md`).
//!
//! ```text
//! tls-probe setup --addr 127.0.0.1:P [--ca FILE --name HOST] --nodes N
//! tls-probe load  --addr 127.0.0.1:P [--ca FILE --name HOST] --nodes N --pairs K --seed S
//!     --rate R --duration-s D [--warmup-s W] [--workers 8]
//!     [--connections kept|new] [--resumption on|off]
//! ```
//!
//! With `--ca` every connection is TLS and trusts only the certificates of that PEM file.
//! `--connections new` opens a connection for each request, with `connection: close`;
//! `--resumption off` makes each of its handshakes a full one.
//!
//! `setup` links the nodes `0..N` into paths of [`BLOCK`] nodes. Two nodes are then connected
//! exactly when they are in the same block: `load` checks every answer against that rule,
//! which does not depend on the server.
//!
//! Request `j` is due at `j / rate` and belongs to worker `j mod workers`; its content depends
//! only on the seed and on `j`. A request that is due while its worker still waits is sent when
//! the worker is free, and its latency includes that wait. The worker's own delay in waking up
//! is reported apart (`send_late_ns`) and is not in the latency. The latency ends with the last
//! byte of the answer, and includes opening the connection where one is opened.
//!
//! `load` prints one JSON line. Errors go to stderr with status 2 (usage) or 1 (failure).
#![warn(missing_docs)]

// Shared with cluster-probe, which uses more of them.
#[path = "../../cluster-probe/src/args.rs"]
#[allow(dead_code)]
mod args;
#[path = "../../cluster-probe/src/stats.rs"]
#[allow(dead_code)]
mod stats;
mod wire;

use std::process::ExitCode;
use std::sync::Arc;
use std::time::{Duration, Instant};

use bytes::Bytes;
use serde_json::{Value, json};

use args::Args;
use stats::summary;
use wire::{Session, Target};

/// Nodes in each path of the graph.
const BLOCK: u64 = 10;
/// Operations in one batch of `setup`.
const SETUP_BATCH: usize = 1000;

/// The next value of the SplitMix64 generator whose state is `state`.
fn next(state: &mut u64) -> u64 {
    *state = state.wrapping_add(0x9e37_79b9_7f4a_7c15);
    let mut z = *state;
    z = (z ^ (z >> 30)).wrapping_mul(0xbf58_476d_1ce4_e5b9);
    z = (z ^ (z >> 27)).wrapping_mul(0x94d0_49bb_1331_11eb);
    z ^ (z >> 31)
}

/// The batch of request `index` and the answers it must get: `pairs` pairs, each inside one
/// block or, as often, between any two nodes.
fn request(seed: u64, index: u64, nodes: u64, pairs: usize) -> (Bytes, Vec<bool>) {
    let mut state = seed ^ index.wrapping_mul(0xd134_2543_de82_ef95);
    let (mut operations, mut expected) = (Vec::new(), Vec::new());
    for _ in 0..pairs {
        let a = next(&mut state) % nodes;
        let b = if next(&mut state) & 1 == 0 {
            let start = a - a % BLOCK;
            start + next(&mut state) % BLOCK.min(nodes - start)
        } else {
            next(&mut state) % nodes
        };
        operations.push(json!({"op": "connected", "source": a.to_string(),
                               "target": b.to_string()}));
        expected.push(a / BLOCK == b / BLOCK);
    }
    let body = json!({ "operations": operations }).to_string();
    (Bytes::from(body), expected)
}

/// Whether `body` answers each query of a batch with `expected`.
fn answers(body: &[u8], expected: &[bool]) -> bool {
    let Ok(Value::Object(body)) = serde_json::from_slice(body) else {
        return false;
    };
    body.get("results")
        .and_then(Value::as_array)
        .is_some_and(|results| {
            results.len() == expected.len()
                && results
                    .iter()
                    .zip(expected)
                    .all(|(result, &expected)| result["connected"] == Value::Bool(expected))
        })
}

/// What a worker saw.
#[derive(Default)]
struct Seen {
    latency: Vec<u64>,
    late: Vec<u64>,
    calls: u64,
    wrong: Vec<String>,
    opened: u64,
    resumed: u64,
    protocol: Option<String>,
    sent: u64,
    received: u64,
}

impl Seen {
    fn add(&mut self, other: Self) {
        self.latency.extend(other.latency);
        self.late.extend(other.late);
        self.calls += other.calls;
        self.wrong.extend(other.wrong);
        self.opened += other.opened;
        self.resumed += other.resumed;
        self.protocol = self.protocol.take().or(other.protocol);
        self.sent += other.sent;
        self.received += other.received;
    }
}

/// The settings of one load.
#[derive(Clone)]
struct Load {
    nodes: u64,
    pairs: usize,
    seed: u64,
    rate: f64,
    duration: Duration,
    warmup: Duration,
    workers: u64,
    new_connections: bool,
}

/// The requests of worker `worker`. Those due during the warm-up are checked, not measured.
async fn work(target: Arc<Target>, load: Load, worker: u64, start: Instant) -> Seen {
    let mut seen = Seen::default();
    let mut session: Option<Session> = None;
    let mut free = start;
    for index in (worker..).step_by(load.workers as usize) {
        let offset = Duration::from_secs_f64(index as f64 / load.rate);
        if offset >= load.duration {
            break;
        }
        let (body, expected) = request(load.seed, index, load.nodes, load.pairs);
        let due = start + offset;
        tokio::time::sleep_until(due.into()).await;
        let sent = Instant::now();
        let late = sent.saturating_duration_since(due.max(free));
        let measured = offset >= load.warmup;
        let outcome = async {
            let mut open = match session.take() {
                Some(open) => open,
                None => {
                    let open = target.open().await?;
                    if measured {
                        seen.opened += 1;
                        seen.resumed += u64::from(open.resumed);
                    }
                    seen.protocol = seen.protocol.take().or_else(|| open.protocol.clone());
                    open
                }
            };
            let answer = open
                .post("/v1/batch", body.clone(), load.new_connections)
                .await?;
            if !load.new_connections {
                session = Some(open);
            }
            Ok::<_, String>(answer)
        }
        .await;
        free = Instant::now();
        if measured {
            seen.calls += 1;
            seen.latency
                .push((free.saturating_duration_since(due) - late).as_nanos() as u64);
            seen.late.push(late.as_nanos() as u64);
        }
        match outcome {
            Ok((200, answer)) if answers(&answer, &expected) => {
                if measured {
                    seen.sent += body.len() as u64;
                    seen.received += answer.len() as u64;
                }
            }
            Ok((status, _)) => seen
                .wrong
                .push(format!("request {index}: {status} or a wrong answer")),
            Err(error) => seen.wrong.push(format!("request {index}: {error}")),
        }
    }
    seen
}

/// Links `nodes` nodes into paths of [`BLOCK`].
async fn setup(target: &Target, nodes: u64) -> Result<(), String> {
    let links: Vec<Value> = (1..nodes)
        .filter(|node| node % BLOCK != 0)
        .map(|node| {
            json!({"op": "link", "source": (node - 1).to_string(), "target": node.to_string()})
        })
        .collect();
    let mut session = target.open().await?;
    for part in links.chunks(SETUP_BATCH) {
        let body = Bytes::from(json!({ "operations": part }).to_string());
        let (status, answer) = session.post("/v1/batch", body, false).await?;
        let answer: Value = serde_json::from_slice(&answer).map_err(|e| e.to_string())?;
        let done = answer["results"]
            .as_array()
            .is_some_and(|all| all.len() == part.len() && all.iter().all(|r| r["changed"] == true));
        if status != 200 || !done {
            return Err(format!("setup: {status}, or a link that changed nothing"));
        }
    }
    println!("{}", json!({"nodes": nodes, "links": links.len()}));
    Ok(())
}

/// Runs one load and prints its summary.
async fn load(target: Arc<Target>, load: Load) -> Result<(), String> {
    let start = Instant::now() + Duration::from_millis(100);
    let workers: Vec<_> = (0..load.workers)
        .map(|worker| tokio::spawn(work(Arc::clone(&target), load.clone(), worker, start)))
        .collect();
    let mut seen = Seen::default();
    for worker in workers {
        seen.add(worker.await.map_err(|error| error.to_string())?);
    }
    println!(
        "{}",
        json!({
            "calls": seen.calls,
            "wrong": seen.wrong.len(),
            "wrong_first": seen.wrong.iter().take(5).collect::<Vec<_>>(),
            "latency_ns": summary(&seen.latency),
            "send_late_ns": summary(&seen.late),
            "connections_opened": seen.opened,
            "connections_resumed": seen.resumed,
            "protocol": seen.protocol,
            "body_bytes_sent": seen.sent,
            "body_bytes_received": seen.received,
        })
    );
    Ok(())
}

/// Runs the subcommand of the command line: `Err((status, message))` on failure.
fn run() -> Result<(), (u8, String)> {
    let usage = |error: String| (2, error);
    let mut items = std::env::args().skip(1);
    let command = items.next().unwrap_or_default();
    let args = Args::parse_from(items).map_err(usage)?;
    let new_connections = choice(&args, "connections", ["kept", "new"]).map_err(usage)?;
    let full = choice(&args, "resumption", ["on", "off"]).map_err(usage)?;
    let tls = match args.opt("ca") {
        Some(ca) => Some((ca, args.get("name").map_err(usage)?)),
        None => None,
    };
    let target = Target::new(args.get("addr").map_err(usage)?, tls, !full).map_err(usage)?;
    let nodes: u64 = args.parse("nodes").map_err(usage)?;
    if nodes < 2 {
        return Err(usage("--nodes must be at least 2".into()));
    }
    let runtime = tokio::runtime::Builder::new_multi_thread()
        .enable_all()
        .build()
        .map_err(|error| (1, error.to_string()))?;
    match command.as_str() {
        "setup" => runtime.block_on(setup(&target, nodes)),
        "load" => {
            let settings = Load {
                nodes,
                pairs: args.parse("pairs").map_err(usage)?,
                seed: args.parse("seed").map_err(usage)?,
                rate: args.parse("rate").map_err(usage)?,
                duration: seconds(&args, "duration-s", None).map_err(usage)?,
                warmup: seconds(&args, "warmup-s", Some(0.0)).map_err(usage)?,
                workers: args.parse_or("workers", 8).map_err(usage)?,
                new_connections,
            };
            if settings.workers == 0 || !settings.rate.is_finite() || settings.rate <= 0.0 {
                return Err(usage("--workers and --rate must be positive".into()));
            }
            runtime.block_on(load(Arc::new(target), settings))
        }
        other => return Err(usage(format!("unknown subcommand {other:?}"))),
    }
    .map_err(|error| (1, error))
}

/// Whether `--name` is the second of `values`; the first is the default.
fn choice(args: &Args, name: &str, values: [&str; 2]) -> Result<bool, String> {
    match args.opt(name) {
        None => Ok(false),
        Some(value) if values.contains(&value) => Ok(value == values[1]),
        Some(value) => Err(format!(
            "--{name} must be {} or {}, got {value:?}",
            values[0], values[1]
        )),
    }
}

/// `--name` as a number of seconds, or `default` if it has one.
fn seconds(args: &Args, name: &str, default: Option<f64>) -> Result<Duration, String> {
    let value = match default {
        Some(default) => args.parse_or(name, default)?,
        None => args.parse(name)?,
    };
    Duration::try_from_secs_f64(value).map_err(|error| format!("--{name}: {error}"))
}

fn main() -> ExitCode {
    match run() {
        Ok(()) => ExitCode::SUCCESS,
        Err((status, error)) => {
            eprintln!("tls-probe: {error}");
            ExitCode::from(status)
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_request_depends_on_the_seed_and_the_index_only() {
        assert_eq!(request(7, 3, 1000, 8), request(7, 3, 1000, 8));
        assert_ne!(request(7, 3, 1000, 8).0, request(7, 4, 1000, 8).0);
        assert_ne!(request(7, 3, 1000, 8).0, request(8, 3, 1000, 8).0);
    }

    #[test]
    fn expected_answers_follow_the_blocks_and_both_occur() {
        let (body, expected) = request(1, 0, 1000, 200);
        let body: Value = serde_json::from_slice(&body).unwrap();
        let node = |value: &Value| value.as_str().unwrap().parse::<u64>().unwrap();
        for (operation, expected) in body["operations"].as_array().unwrap().iter().zip(&expected) {
            let (a, b) = (node(&operation["source"]), node(&operation["target"]));
            assert!(a < 1000 && b < 1000);
            assert_eq!(a / BLOCK == b / BLOCK, *expected);
        }
        let connected = expected.iter().filter(|&&connected| connected).count();
        assert!((60..=140).contains(&connected), "{connected}");
    }

    #[test]
    fn a_choice_has_a_default_and_refuses_other_values() {
        let args = |value: &str| Args::parse_from(["--connections".into(), value.into()]).unwrap();
        let new = |args: &Args| choice(args, "connections", ["kept", "new"]);
        assert_eq!(new(&Args::default()), Ok(false));
        assert_eq!(new(&args("kept")), Ok(false));
        assert_eq!(new(&args("new")), Ok(true));
        assert!(new(&args("other")).is_err());
    }

    #[test]
    fn an_answer_must_match_every_query() {
        let good = br#"{"results":[{"result":"connected","connected":true},
                                   {"result":"connected","connected":false}]}"#;
        assert!(answers(good, &[true, false]));
        assert!(!answers(good, &[true, true]));
        assert!(!answers(good, &[true]));
        assert!(!answers(br#"{"results":[{"result":"error"}]}"#, &[false]));
        assert!(!answers(b"", &[]));
    }
}
