//! `load`: closed-loop writers, readers and mixed clients over [`Router`].
//!
//! Each worker is one tokio task with its own connections and owner cache.
//! A write toggles edges the worker owns: between base nodes congruent to the
//! worker's write index `w` modulo the number of write-capable workers `k`,
//! never a base edge (as `run_v140q_storage.py`'s writers), so every
//! acknowledged operation changes the graph and the commit position counts
//! the acknowledged operations. A read is a batch of `connected` pairs drawn
//! uniformly in `0..n`.
//!
//! Outputs: every acknowledged (or unresolved) write batch as one JSON line of
//! the ack log; optionally every call as one CSV line of the request log; one
//! JSON summary line on stdout.

use std::collections::{BTreeMap, HashMap, HashSet};
use std::fs::File;
use std::io::{BufWriter, Write};
use std::path::PathBuf;
use std::sync::Arc;
use std::sync::mpsc;
use std::time::{Duration, Instant, SystemTime, UNIX_EPOCH};

use bytes::Bytes;
use serde_json::{Value, json};

use crate::args::Args;
use crate::rng::{SplitMix64, edge_key, sparse_edges};
use crate::stats::summary;
use crate::wire::{Applied, Outcome, Router, Start, normalize};

/// The load's settings, from the command line.
#[derive(Clone, Debug)]
pub struct LoadConfig {
    nodes: Vec<String>,
    graphs: Vec<String>,
    writers: usize,
    readers: usize,
    mixed: usize,
    read_pct: f64,
    batch: usize,
    read_batch: usize,
    duration: Duration,
    warmup: Duration,
    seed: u64,
    n: u64,
    graph_seed: u64,
    ack_log: PathBuf,
    request_log: Option<PathBuf>,
    stop_file: Option<PathBuf>,
    follow: bool,
    expect_owner: Option<String>,
    start: Start,
    deadline: Duration,
    max_resends: u32,
}

impl LoadConfig {
    /// Reads the settings of `load` from `args`.
    pub fn from_args(args: &Args) -> Result<Self, String> {
        let nodes: Vec<String> = args.list("nodes")?.iter().map(|n| normalize(n)).collect();
        let graphs = args.list("graphs")?;
        let config = Self {
            nodes,
            graphs,
            writers: args.parse_or("writers", 0)?,
            readers: args.parse_or("readers", 0)?,
            mixed: args.parse_or("mixed", 0)?,
            read_pct: args.parse_or("read-pct", 90.0)?,
            batch: args.parse_or("batch", 64)?,
            read_batch: args.parse_or("read-batch", 8)?,
            duration: Duration::from_secs_f64(args.parse::<f64>("duration-s")?),
            warmup: Duration::from_secs_f64(args.parse_or("warmup-s", 0.0)?),
            seed: args.parse("seed")?,
            n: args.parse("n")?,
            graph_seed: args.parse_or("graph-seed", 5_000_001)?,
            ack_log: PathBuf::from(args.get("ack-log")?),
            request_log: args.opt("request-log").map(PathBuf::from),
            stop_file: args.opt("stop-file").map(PathBuf::from),
            follow: !args.flag("no-follow"),
            expect_owner: args.opt("expect-owner").map(str::to_owned),
            start: match args.opt("start").unwrap_or("cached") {
                "cached" => Start::Cached,
                "random" => Start::Random,
                other => return Err(format!("--start must be cached or random, got {other:?}")),
            },
            deadline: Duration::from_secs_f64(args.parse_or("deadline-s", 30.0)?),
            max_resends: args.parse_or("max-resends", 5)?,
        };
        if config.writers + config.readers + config.mixed == 0 {
            return Err("no worker: give --writers, --readers or --mixed".into());
        }
        if config.n < 2 || config.batch == 0 || config.read_batch == 0 {
            return Err("--n must be >= 2, --batch and --read-batch >= 1".into());
        }
        if !(0.0..=100.0).contains(&config.read_pct) {
            return Err("--read-pct must be in 0..=100".into());
        }
        let k = (config.writers + config.mixed) as u64;
        if k > 0 && config.n / k < 3 {
            return Err(format!(
                "--n {} is too small for {k} write-capable workers",
                config.n
            ));
        }
        Ok(config)
    }
}

/// One output line for the writer thread.
enum Line {
    Ack(String),
    Request(String),
}

/// What one worker reports at the end.
#[derive(Default)]
struct WorkerReport {
    kind_stats: HashMap<&'static str, KindStats>,
    unexpected: Vec<Value>,
    noop_writes: u64,
}

/// Counters of one request kind, measured window only.
#[derive(Default)]
struct KindStats {
    calls: u64,
    applied_or_ok: u64,
    operations_ok: u64,
    latency: Vec<u64>,
    by_final: BTreeMap<String, Vec<u64>>,
    exchanges: BTreeMap<String, (u64, u64)>,
    retry_after_s: BTreeMap<u64, u64>,
    hops: u64,
    moving: u64,
    moving_wait_ns: u64,
    unavailable: u64,
    resends: u64,
    unreachable: u64,
    unknown: u64,
}

impl KindStats {
    fn merge(&mut self, other: KindStats) {
        self.calls += other.calls;
        self.applied_or_ok += other.applied_or_ok;
        self.operations_ok += other.operations_ok;
        self.latency.extend(other.latency);
        for (class, values) in other.by_final {
            self.by_final.entry(class).or_default().extend(values);
        }
        for (class, (count, ns)) in other.exchanges {
            let entry = self.exchanges.entry(class).or_default();
            entry.0 += count;
            entry.1 += ns;
        }
        for (seconds, count) in other.retry_after_s {
            *self.retry_after_s.entry(seconds).or_default() += count;
        }
        self.hops += other.hops;
        self.moving += other.moving;
        self.moving_wait_ns += other.moving_wait_ns;
        self.unavailable += other.unavailable;
        self.resends += other.resends;
        self.unreachable += other.unreachable;
        self.unknown += other.unknown;
    }

    fn to_json(&self, seconds: f64) -> Value {
        let by_final: BTreeMap<&String, Value> = self
            .by_final
            .iter()
            .map(|(class, values)| {
                (
                    class,
                    json!({"count": values.len(), "latency_ns": summary(values)}),
                )
            })
            .collect();
        let exchanges: BTreeMap<&String, Value> = self
            .exchanges
            .iter()
            .map(|(class, (count, ns))| (class, json!({"count": count, "total_ns": ns})))
            .collect();
        json!({
            "calls": self.calls,
            "ok": self.applied_or_ok,
            "ok_per_s": self.applied_or_ok as f64 / seconds,
            "calls_per_s": self.calls as f64 / seconds,
            "operations_ok_per_s": self.operations_ok as f64 / seconds,
            "latency_ns": summary(&self.latency),
            "final": by_final,
            "exchanges": exchanges,
            "retry_after_s": self.retry_after_s.iter().map(|(s, c)| (s.to_string(), *c)).collect::<BTreeMap<_, _>>(),
            "hints_followed": self.hops,
            "graph_moving": self.moving,
            "graph_moving_wait_ns": self.moving_wait_ns,
            "graph_owner_unavailable": self.unavailable,
            "resends": self.resends,
            "unreachable": self.unreachable,
            "unknown_outcome": self.unknown,
        })
    }
}

/// The static part of one worker.
struct Worker {
    index: usize,
    write_prob: f64,
    /// `(w, k)`: the write index and the number of write-capable workers.
    ownership: Option<(u64, u64)>,
}

/// A worker's own edges on one graph: a vector for uniform choice and a set
/// for membership, both O(1) per toggle.
#[derive(Default)]
struct Own {
    list: Vec<(u64, u64)>,
    set: HashSet<(u64, u64)>,
}

fn now_ns() -> u64 {
    SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_nanos() as u64)
        .unwrap_or(0)
}

fn encode(ops: &[(char, u64, u64)]) -> Bytes {
    let mut body = String::from("{\"operations\":[");
    for (i, (op, a, b)) in ops.iter().enumerate() {
        if i > 0 {
            body.push(',');
        }
        let name = match op {
            'l' => "link",
            'c' => "cut",
            _ => "connected",
        };
        body.push_str(&format!(
            "{{\"op\":\"{name}\",\"source\":\"{a}\",\"target\":\"{b}\"}}"
        ));
    }
    body.push_str("]}");
    Bytes::from(body)
}

/// Runs the load and prints its summary line.
pub fn run(config: LoadConfig) -> Result<(), String> {
    let base = if config.writers + config.mixed > 0 {
        Arc::new(sparse_edges(config.n, config.graph_seed))
    } else {
        Arc::new(HashSet::new())
    };
    let ack = BufWriter::new(File::create(&config.ack_log).map_err(|e| format!("--ack-log: {e}"))?);
    let request = match &config.request_log {
        Some(path) => Some(BufWriter::new(
            File::create(path).map_err(|e| format!("--request-log: {e}"))?,
        )),
        None => None,
    };
    let (sender, receiver) = mpsc::channel::<Line>();
    let writer = std::thread::spawn(move || -> std::io::Result<()> {
        let mut ack = ack;
        let mut request = request;
        if let Some(request) = request.as_mut() {
            writeln!(
                request,
                "kind,graph,t_start_ns,lat_ns,status,class,node,hops,moving,moving_wait_ns,unavailable,resends,unreachable,version,measured,target"
            )?;
        }
        for line in receiver {
            match line {
                Line::Ack(text) => writeln!(ack, "{text}")?,
                Line::Request(text) => {
                    if let Some(request) = request.as_mut() {
                        writeln!(request, "{text}")?;
                    }
                }
            }
        }
        ack.flush()?;
        if let Some(mut request) = request {
            request.flush()?;
        }
        Ok(())
    });

    let mut workers = Vec::new();
    let k = (config.writers + config.mixed) as u64;
    let mut w = 0u64;
    for _ in 0..config.writers {
        workers.push(Worker {
            index: workers.len(),
            write_prob: 1.0,
            ownership: Some((w, k)),
        });
        w += 1;
    }
    for _ in 0..config.readers {
        workers.push(Worker {
            index: workers.len(),
            write_prob: 0.0,
            ownership: None,
        });
    }
    for _ in 0..config.mixed {
        workers.push(Worker {
            index: workers.len(),
            write_prob: 1.0 - config.read_pct / 100.0,
            ownership: Some((w, k)),
        });
        w += 1;
    }

    let runtime = tokio::runtime::Builder::new_multi_thread()
        .enable_all()
        .build()
        .map_err(|e| format!("tokio runtime: {e}"))?;
    let run_nonce = now_ns();
    let started_ns = now_ns();
    let t_start = Instant::now();
    let config = Arc::new(config);
    let reports: Vec<WorkerReport> = runtime.block_on(async {
        let mut handles = Vec::new();
        for worker in workers {
            let config = Arc::clone(&config);
            let base = Arc::clone(&base);
            let sender = sender.clone();
            handles.push(tokio::spawn(async move {
                worker_loop(worker, config, base, sender, t_start, run_nonce).await
            }));
        }
        let mut reports = Vec::new();
        for handle in handles {
            reports.push(handle.await.unwrap_or_default());
        }
        reports
    });
    drop(sender);
    let elapsed = t_start.elapsed();
    writer
        .join()
        .map_err(|_| "log writer panicked".to_owned())?
        .map_err(|e| format!("log write: {e}"))?;

    let measured_s = (elapsed.saturating_sub(config.warmup))
        .as_secs_f64()
        .max(1e-9);
    let mut kinds: BTreeMap<&'static str, KindStats> = BTreeMap::new();
    let mut unexpected = Vec::new();
    let mut noop_writes = 0;
    for report in reports {
        for (kind, stats) in report.kind_stats {
            kinds.entry(kind).or_default().merge(stats);
        }
        unexpected.extend(report.unexpected);
        noop_writes += report.noop_writes;
    }
    unexpected.truncate(50);
    let mut all = KindStats::default();
    let mut per_kind = serde_json::Map::new();
    for (kind, stats) in kinds {
        per_kind.insert(kind.to_owned(), stats.to_json(measured_s));
        all.merge(stats);
    }
    let summary_line = json!({
        "cmd": "load",
        "nodes": config.nodes,
        "graphs": config.graphs.len(),
        "writers": config.writers,
        "readers": config.readers,
        "mixed": config.mixed,
        "read_pct": config.read_pct,
        "batch": config.batch,
        "read_batch": config.read_batch,
        "follow": config.follow,
        "start": format!("{:?}", config.start).to_lowercase(),
        "seed": config.seed,
        "started_ns": started_ns,
        "wall_s": elapsed.as_secs_f64(),
        "warmup_s": config.warmup.as_secs_f64(),
        "measured_s": measured_s,
        "kinds": per_kind,
        "all": all.to_json(measured_s),
        "noop_writes": noop_writes,
        "unexpected": unexpected,
    });
    println!("{summary_line}");
    Ok(())
}

async fn worker_loop(
    worker: Worker,
    config: Arc<LoadConfig>,
    base: Arc<HashSet<(u64, u64)>>,
    sender: mpsc::Sender<Line>,
    t_start: Instant,
    run_nonce: u64,
) -> WorkerReport {
    let mut rng =
        SplitMix64::new(config.seed ^ (worker.index as u64).wrapping_mul(0x9E37_79B9_7F4A_7C15));
    let mut router = Router::new(
        config.nodes.clone(),
        config.follow,
        config.deadline,
        config.max_resends,
    );
    let home = worker.index % config.nodes.len();
    let mut owns: HashMap<usize, Own> = HashMap::new();
    let mut report = WorkerReport::default();
    let warm_end = t_start + config.warmup;
    let end = t_start + config.duration;
    let method = http::Method::POST;
    let mut sequence = 0u64;
    loop {
        let begin = Instant::now();
        if begin >= end || config.stop_file.as_ref().is_some_and(|path| path.exists()) {
            break;
        }
        let graph = rng.below(config.graphs.len() as u64) as usize;
        let is_write = worker.ownership.is_some()
            && (worker.write_prob >= 1.0 || rng.unit() < worker.write_prob);
        let mut ops: Vec<(char, u64, u64)> = Vec::new();
        let mut undo: Vec<(char, (u64, u64))> = Vec::new();
        if is_write {
            let (w, k) = worker.ownership.unwrap_or((0, 1));
            let count = (config.n - w).div_ceil(k);
            let own = owns.entry(graph).or_default();
            for _ in 0..config.batch {
                if !own.list.is_empty() && rng.unit() < 0.5 {
                    let index = rng.below(own.list.len() as u64) as usize;
                    let edge = own.list.swap_remove(index);
                    own.set.remove(&edge);
                    undo.push(('c', edge));
                    ops.push(('c', edge.0, edge.1));
                } else {
                    let edge = loop {
                        let a = w + k * rng.below(count);
                        let b = w + k * rng.below(count);
                        if a == b {
                            continue;
                        }
                        let edge = edge_key(a, b);
                        if base.contains(&edge) || own.set.contains(&edge) {
                            continue;
                        }
                        break edge;
                    };
                    own.list.push(edge);
                    own.set.insert(edge);
                    undo.push(('l', edge));
                    ops.push(('l', edge.0, edge.1));
                }
            }
        } else {
            for _ in 0..config.read_batch {
                ops.push(('q', rng.below(config.n), rng.below(config.n)));
            }
        }
        sequence += 1;
        let key = is_write.then(|| format!("cp-{run_nonce}-{}-{sequence}", worker.index));
        let path = format!("/v1/graphs/{}/batch", config.graphs[graph]);
        let body = encode(&ops);
        let t_send_ns = now_ns();
        let outcome = router
            .call(
                graph,
                home,
                config.start,
                &method,
                &path,
                &body,
                key.as_deref(),
                is_write,
            )
            .await;
        let lat = begin.elapsed().as_nanos() as u64;
        let t_ack_ns = now_ns();
        let measured = begin >= warm_end;
        let kind = if is_write { "write" } else { "read" };

        // Validation of the final answer.
        let mut ok = false;
        let mut final_class = outcome.class.clone();
        if (200..300).contains(&outcome.status) {
            let results = outcome
                .body
                .as_ref()
                .and_then(|b| b.get("results"))
                .and_then(Value::as_array);
            match results {
                Some(results) if results.len() == ops.len() => {
                    ok = true;
                    if is_write {
                        let noop = results
                            .iter()
                            .filter(|r| r.get("changed") != Some(&Value::Bool(true)))
                            .count();
                        if noop > 0 {
                            report.noop_writes += noop as u64;
                            final_class = "200 noop".into();
                        }
                    }
                }
                _ => final_class = "200 malformed".into(),
            }
        } else if outcome.status == 421 && !config.follow {
            // C1b: the 421 is the expected outcome; check its hint.
            let owner = outcome.body.as_ref().and_then(|b| b.get("owner"));
            let node = owner.and_then(|o| o.get("node")).and_then(Value::as_str);
            let url = owner
                .and_then(|o| o.get("url"))
                .and_then(Value::as_str)
                .map(normalize);
            let epoch_ok = owner
                .and_then(|o| o.get("epoch"))
                .and_then(Value::as_str)
                .is_some_and(|e| e.parse::<u64>().is_ok());
            let valid = epoch_ok
                && url
                    .as_ref()
                    .is_some_and(|u| config.nodes.contains(u) || u.starts_with("http://"))
                && config
                    .expect_owner
                    .as_deref()
                    .is_none_or(|expected| node == Some(expected));
            if valid {
                ok = true;
                final_class = "421 graph_not_owned".into();
            } else {
                final_class = "421 graph_not_owned (bad hint)".into();
            }
        }
        if !ok {
            let expected_failure = outcome.class.contains("graph_moving")
                || outcome.class.contains("graph_owner_unavailable");
            if !expected_failure && report.unexpected.len() < 50 {
                report.unexpected.push(json!({
                    "kind": kind, "graph": graph, "t_ns": t_send_ns, "class": final_class,
                    "body": outcome.body,
                }));
            }
        }

        if is_write {
            match outcome.applied {
                Applied::Yes if ok => {
                    let _ = sender.send(Line::Ack(ack_line(
                        &config,
                        graph,
                        &worker,
                        sequence,
                        key.as_deref(),
                        &ops,
                        &outcome,
                        t_send_ns,
                        t_ack_ns,
                        "acked",
                    )));
                }
                Applied::Unknown => {
                    let _ = sender.send(Line::Ack(ack_line(
                        &config,
                        graph,
                        &worker,
                        sequence,
                        key.as_deref(),
                        &ops,
                        &outcome,
                        t_send_ns,
                        t_ack_ns,
                        "unknown",
                    )));
                    revert(owns.entry(graph).or_default(), &undo);
                }
                _ => revert(owns.entry(graph).or_default(), &undo),
            }
        }
        let _ = sender.send(Line::Request(format!(
            "{kind},{graph},{t_send_ns},{lat},{},{},{},{},{},{},{},{},{},{},{},{}",
            outcome.status,
            final_class.replace(',', ";"),
            outcome.node.map(|n| n as i64).unwrap_or(-1),
            outcome.hops,
            outcome.moving,
            outcome.moving_wait_ns,
            outcome.unavailable,
            outcome.resends,
            outcome.unreachable,
            outcome.version.map(|v| v.to_string()).unwrap_or_default(),
            u8::from(measured),
            outcome.last_target.map(|n| n as i64).unwrap_or(-1),
        )));
        if measured {
            let stats = report.kind_stats.entry(kind).or_default();
            stats.calls += 1;
            if ok {
                stats.applied_or_ok += 1;
                stats.operations_ok += ops.len() as u64;
            }
            stats.latency.push(lat);
            stats.by_final.entry(final_class).or_default().push(lat);
            for seen in &outcome.seen {
                let entry = stats.exchanges.entry(seen.class.clone()).or_default();
                entry.0 += 1;
                entry.1 += seen.ns;
                if let Some(s) = seen.retry_after_s {
                    *stats.retry_after_s.entry(s).or_default() += 1;
                }
            }
            stats.hops += u64::from(outcome.hops);
            stats.moving += u64::from(outcome.moving);
            stats.moving_wait_ns += outcome.moving_wait_ns;
            stats.unavailable += u64::from(outcome.unavailable);
            stats.resends += u64::from(outcome.resends);
            stats.unreachable += u64::from(outcome.unreachable);
            stats.unknown += u64::from(outcome.applied == Applied::Unknown);
        }
    }
    report
}

/// Undoes the bookkeeping of a batch that was not applied, newest first.
fn revert(own: &mut Own, undo: &[(char, (u64, u64))]) {
    for (what, edge) in undo.iter().rev() {
        if *what == 'l' {
            own.set.remove(edge);
            if let Some(index) = own.list.iter().rposition(|e| e == edge) {
                own.list.swap_remove(index);
            }
        } else {
            own.set.insert(*edge);
            own.list.push(*edge);
        }
    }
}

#[allow(clippy::too_many_arguments)]
fn ack_line(
    config: &LoadConfig,
    graph: usize,
    worker: &Worker,
    sequence: u64,
    key: Option<&str>,
    ops: &[(char, u64, u64)],
    outcome: &Outcome,
    t_send_ns: u64,
    t_ack_ns: u64,
    status: &str,
) -> String {
    let ops: Vec<Value> = ops
        .iter()
        .map(|(op, a, b)| json!([op.to_string(), a, b]))
        .collect();
    json!({
        "status": status,
        "graph": config.graphs[graph],
        "worker": worker.index,
        "seq": sequence,
        "key": key,
        "ops": ops,
        "version": outcome.version,
        "node": outcome.node,
        "t_send_ns": t_send_ns,
        "t_ack_ns": t_ack_ns,
        "hops": outcome.hops,
        "moving": outcome.moving,
        "resends": outcome.resends,
    })
    .to_string()
}
