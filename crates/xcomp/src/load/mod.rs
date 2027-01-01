//! `xcomp load`: runs the stages of one observation against one arm (PLAN.md section 8) and writes
//! per-request records, stage summaries and the final-state export for the oracle.
//!
//! The stack under test is started and stopped by the window runner
//! (`scripts/run_xcomp_window.py`); this tool only connects to it. Connections are opened before a
//! stage's clock starts; the oracle checks run afterwards (`xcomp oracle`), outside every timed
//! interval.
//!
//! # Plan file
//!
//! ```json
//! {"stages": [
//!   {"name": "warmup", "trace_stage": "warmup", "mode": "closed", "clients": 16, "duration_s": 15},
//!   {"name": "R1-P2", "trace_stage": "R1", "mode": "closed", "clients": 1, "duration_s": 15, "query": "p2"},
//!   {"name": "U-B16", "trace_stage": "U-B16", "mode": "cycle", "duration_s": 10},
//!   {"name": "U-bridge", "trace_stage": "U-bridge", "mode": "sequence"},
//!   {"name": "M1", "trace_stage": "M1", "mode": "open", "rate": 800, "duration_s": 20, "markers": true},
//!   {"name": "L", "trace_stage": "L-queries", "mode": "backlog", "rate": 800, "duration_s": 60}
//! ]}
//! ```
//!
//! Every stage that changes the graph is rewound afterwards (untimed) except the last one, whose
//! final state is exported. Output in `--out`: `<name>.rec`, `<name>.summary.json`,
//! `<name>.freshness.json` (G3), `final-edges.csv` (PostgreSQL, Neo4j),
//! `final-sample-answers.jsonl` and `final-stats.json` (Knotrel and GDS query paths), `run.json`.

pub mod backend;
pub mod bolt;
pub mod http;
pub mod stages;
pub mod summary;

use std::collections::BTreeMap;
use std::fs;
use std::io::BufReader;
use std::path::{Path, PathBuf};
use std::sync::Arc;
use std::sync::atomic::Ordering;
use std::time::{Duration, Instant};

use serde::Deserialize;
use serde_json::{Value, json};

use crate::cli::Args;
use crate::record::write_records;
use crate::trace::Trace;
use backend::{Endpoint, Generations, PgFlavor, Texts};
use bolt::Value as Bolt;
use stages::{Ctx, DispatchQos, Markers, Slot};

/// One stage of the plan.
#[derive(Clone, Debug, Deserialize)]
pub struct PlanStage {
    /// Output name (e.g. `R1-P2`).
    pub name: String,
    /// Trace stage to run.
    pub trace_stage: String,
    /// `closed`, `cycle`, `sequence`, `open` or `backlog`.
    pub mode: String,
    /// Closed-loop clients.
    #[serde(default = "one")]
    pub clients: usize,
    /// Duration, s (closed, cycle, open, backlog).
    #[serde(default)]
    pub duration_s: f64,
    /// Open-loop rate, operations/s.
    #[serde(default)]
    pub rate: f64,
    /// PostgreSQL query: `p1` (default) or `p2`.
    #[serde(default)]
    pub query: Option<String>,
    /// G3: run freshness markers during the stage.
    #[serde(default)]
    pub markers: bool,
}

fn one() -> usize {
    1
}

/// The plan file.
#[derive(Clone, Debug, Deserialize)]
pub struct Plan {
    /// Stages in order.
    pub stages: Vec<PlanStage>,
}

/// The arms of PLAN.md section 5.1.
pub const ARMS: [&str; 9] = [
    "K-CF-D",
    "K-CF-D-180",
    "K-BFS-D",
    "K-CF-M",
    "PG-CTE",
    "PG-CTE-U",
    "N4J-CY",
    "PGK-F",
    "N4J-GDS",
];

struct Setup {
    query: Endpoint,
    query_p2: Option<Endpoint>,
    update: Endpoint,
    gens: Option<Arc<Generations>>,
    g3: bool,
}

fn endpoints(arm: &str, a: &Args) -> Result<Setup, String> {
    let knotrel: String = a.opt("knotrel", "127.0.0.1:58080".to_string())?;
    let pg: String = a.opt(
        "pg",
        "host=127.0.0.1 port=55432 user=postgres dbname=xcomp".to_string(),
    )?;
    let neo: String = a.opt("neo4j", "127.0.0.1:57687".to_string())?;
    let db: String = a.opt("neo4j-db", "neo4j".to_string())?;
    let k = Endpoint::Knotrel(knotrel);
    Ok(match arm {
        "K-CF-D" | "K-CF-D-180" | "K-BFS-D" | "K-CF-M" => Setup {
            query: k.clone(),
            query_p2: None,
            update: k,
            gens: None,
            g3: false,
        },
        "PG-CTE" | "PG-CTE-U" => Setup {
            query: Endpoint::Pg(pg.clone(), PgFlavor::P1),
            query_p2: Some(Endpoint::Pg(pg.clone(), PgFlavor::P2)),
            update: Endpoint::Pg(pg, PgFlavor::P1),
            gens: None,
            g3: false,
        },
        "N4J-CY" => Setup {
            query: Endpoint::Neo4j(neo.clone(), db.clone(), None),
            query_p2: None,
            update: Endpoint::Neo4j(neo, db, None),
            gens: None,
            g3: false,
        },
        "PGK-F" => Setup {
            query: k,
            query_p2: None,
            update: Endpoint::Pg(pg, PgFlavor::Feeder),
            gens: None,
            g3: true,
        },
        "N4J-GDS" => {
            let gens = Arc::new(Generations::new(&format!("{}0", gen_prefix())));
            Setup {
                query: Endpoint::Neo4j(neo.clone(), db.clone(), Some(gens.clone())),
                query_p2: None,
                update: Endpoint::Neo4j(neo, db, None),
                gens: Some(gens),
                g3: true,
            }
        }
        _ => return Err(format!("unknown arm {arm}; one of {ARMS:?}")),
    })
}

fn write_json(path: &Path, v: &Value) -> Result<(), String> {
    fs::write(
        path,
        serde_json::to_string_pretty(v).map_err(|e| e.to_string())? + "\n",
    )
    .map_err(|e| format!("{}: {e}", path.display()))
}

/// Default `--dispatch-spin-us` of `xcomp load`: full yield for every arm (PLAN 9.4).
pub const DEFAULT_DISPATCH_SPIN_US: u64 = 1_000_000;

/// Entry point of `xcomp load`.
///
/// # Errors
/// Returns an error if the arguments, trace, plan or a connection is invalid, or a stage fails.
pub fn run(a: &Args) -> Result<(), String> {
    if a.flag("help") {
        println!(
            "xcomp load --arm ARM --trace FILE --plan FILE --config DIR --out DIR [--knotrel HOST:PORT] \
             [--pg DSN] [--neo4j HOST:PORT] [--neo4j-db NAME] [--threads N] [--final-sample FILE] [--dispatch-spin-us N (default 1000000)] [--dispatch-qos default|user-initiated (default default)] [--skip-final]\n  arms: {ARMS:?}"
        );
        return Ok(());
    }
    let arm: String = a.req("arm")?;
    let trace_path = a.path("trace")?;
    let plan_path = a.path("plan")?;
    let config = a.path("config")?;
    let out = a.path("out")?;
    let threads: usize = a.opt("threads", 2)?;
    let sample = a.get("final-sample").map(PathBuf::from);
    // Full yield by default (approved 2026-12-19, S0 report finding 2): the thread yields for the
    // whole interval before each send. 2 000 µs left the send-lateness p99 above 1 ms at 500/s and
    // below. The same value applies to every arm.
    let spin = Duration::from_micros(a.opt("dispatch-spin-us", DEFAULT_DISPATCH_SPIN_US)?);
    // Thread QoS of the dispatcher (S1 experiment, one value for every arm in a window).
    let qos = DispatchQos::parse(&a.opt("dispatch-qos", "default".to_string())?)?;
    let skip_final = a.flag("skip-final");
    let setup = endpoints(&arm, a)?;
    let texts = Texts::load(&config)?;
    let plan: Plan =
        serde_json::from_str(&fs::read_to_string(&plan_path).map_err(|e| e.to_string())?)
            .map_err(|e| format!("plan: {e}"))?;
    let trace = Trace::read_from(BufReader::new(
        fs::File::open(&trace_path).map_err(|e| e.to_string())?,
    ))?;
    for s in &plan.stages {
        if trace.stage(&s.trace_stage).is_none() {
            return Err(format!(
                "plan stage {} names unknown trace stage {}",
                s.name, s.trace_stage
            ));
        }
    }
    fs::create_dir_all(&out).map_err(|e| e.to_string())?;
    let rt = tokio::runtime::Builder::new_multi_thread()
        .worker_threads(threads.max(1))
        .enable_all()
        .build()
        .map_err(|e| e.to_string())?;
    let started = std::time::SystemTime::now();
    let result = rt.block_on(observe(
        RunOpts {
            skip_final,
            spin,
            qos,
        },
        setup,
        texts,
        &plan,
        &trace,
        &out,
        sample.as_deref(),
    ));
    let mut run = json!({
        "arm": arm,
        "trace": trace_path,
        "trace_dataset": trace.header.dataset,
        "plan": plan_path,
        "threads": threads,
        "dispatch_spin_us": spin.as_micros() as u64,
        "dispatch_qos": qos.as_str(),
        "started_unix_s": started.duration_since(std::time::UNIX_EPOCH).map(|d| d.as_secs_f64()).unwrap_or(0.0),
        "tool_version": env!("CARGO_PKG_VERSION"),
    });
    match &result {
        Ok(info) => run["result"] = info.clone(),
        Err(e) => run["failed"] = json!(e),
    }
    write_json(&out.join("run.json"), &run)?;
    result.map(|_| ())
}

/// Options of one run that do not come from the plan.
#[derive(Clone, Copy)]
struct RunOpts {
    /// Rewind the last stage too and skip the final export (calibration steps).
    skip_final: bool,
    /// Dispatcher spin window (`--dispatch-spin-us`).
    spin: Duration,
    /// Dispatcher thread class (`--dispatch-qos`).
    qos: DispatchQos,
}

async fn observe(
    opts: RunOpts,
    setup: Setup,
    texts: Texts,
    plan: &Plan,
    trace: &Trace,
    out: &Path,
    sample: Option<&Path>,
) -> Result<Value, String> {
    let RunOpts {
        skip_final,
        spin,
        qos,
    } = opts;
    let epoch_unix_ns = std::time::SystemTime::now()
        .duration_since(std::time::UNIX_EPOCH)
        .map(|d| d.as_nanos() as u64)
        .unwrap_or(0);
    let ctx = Arc::new(Ctx {
        epoch: Instant::now(),
        texts,
        query_ep: setup.query.clone(),
        update_ep: setup.update.clone(),
        spin,
        qos,
    });
    let mut info =
        json!({"stages": [], "epoch_unix_ns": epoch_unix_ns, "product": product_info(&ctx).await});
    let markers = trace.header.markers;
    let mut marker_state = false;
    // N4J-GDS: initial generation, then the refresher runs back to back for the whole observation.
    let refresher = match &setup.gens {
        Some(gens) => {
            let mut c = Slot::open(&ctx.update_ep, &ctx.texts).await?;
            gds_build(
                c.get(&ctx.texts).await?,
                &ctx.texts,
                &format!("{}0", gen_prefix()),
            )
            .await?;
            Some(tokio::spawn(gds_refresher(ctx.clone(), gens.clone())))
        }
        None => None,
    };
    if setup.g3 {
        // The marker edge starts absent; make sure the derived side is current before stage 1.
        let (lag, st) =
            stages::catch_up(&ctx, markers, marker_state, Duration::from_secs(120)).await?;
        marker_state = st;
        info["initial_catch_up_ms"] = json!(lag.as_secs_f64() * 1e3);
    }
    let last = plan.stages.len().saturating_sub(1);
    for (idx, ps) in plan.stages.iter().enumerate() {
        let stage = Arc::new(trace.stage(&ps.trace_stage).expect("checked").clone());
        let dur = Duration::from_secs_f64(ps.duration_s);
        let qep = match ps.query.as_deref() {
            Some("p2") => setup.query_p2.clone().ok_or("this arm has no P2 query")?,
            _ => setup.query.clone(),
        };
        let mk = if ps.markers && setup.g3 {
            Some(
                Markers::start(
                    ctx.clone(),
                    markers,
                    marker_state,
                    Some(Duration::from_millis(200)),
                )
                .await?,
            )
        } else {
            None
        };
        let mut extra = json!({});
        let (records, summary) = match ps.mode.as_str() {
            "closed" => {
                let (r, w) =
                    stages::closed(ctx.clone(), stage.clone(), ps.clients, dur, qep).await?;
                let s = summary::summarize(&stage, &r, &w, None, None);
                (r, s)
            }
            "cycle" => {
                let (r, w) = stages::cycle(ctx.clone(), stage.clone(), dur).await?;
                let s = summary::summarize(&stage, &r, &w, None, None);
                (r, s)
            }
            "sequence" => {
                let (r, w) =
                    stages::sequence(ctx.clone(), stage.clone(), ctx.update_ep.clone()).await?;
                let s = summary::summarize(&stage, &r, &w, None, None);
                (r, s)
            }
            "open" => {
                let o = stages::open(ctx.clone(), stage.clone(), ps.rate, dur, qep).await?;
                let s = summary::summarize(
                    &stage,
                    &o.records,
                    &o.window,
                    Some(&o.lateness_ns),
                    Some(o.offered),
                );
                (o.records, s)
            }
            "backlog" => {
                // Stage L (G3): write the backlog to the store as fast as one writer can, toggle the
                // marker after it, then serve queries at `rate` while the derived side drains.
                let backlog = Arc::new(
                    trace
                        .stage("L-backlog")
                        .ok_or("trace has no L-backlog")?
                        .clone(),
                );
                let (brec, bw) =
                    stages::sequence(ctx.clone(), backlog.clone(), ctx.update_ep.clone()).await?;
                write_stage_records(out, "L-backlog", &brec)?;
                write_json(
                    &out.join("L-backlog.summary.json"),
                    &summary::summarize(&backlog, &brec, &bw, None, None),
                )?;
                let probe = Markers::start(ctx.clone(), markers, marker_state, None).await?;
                let mut w = Slot::open(&ctx.update_ep, &ctx.texts).await?;
                let (m0, m1) = (markers[0].min(markers[1]), markers[0].max(markers[1]));
                let kind = if marker_state {
                    crate::trace::UpdKind::Cut
                } else {
                    crate::trace::UpdKind::Link
                };
                w.get(&ctx.texts)
                    .await?
                    .update(&ctx.texts, &[crate::trace::Upd(kind, m0, m1)])
                    .await
                    .map_err(|e| format!("marker: {e:?}"))?;
                marker_state = !marker_state;
                let toggled_ns = ctx.ns(Instant::now());
                let o = stages::open(ctx.clone(), stage.clone(), ps.rate, dur, qep).await?;
                let (_, probes) = probe.stop().await?;
                let drained = probes
                    .iter()
                    .find(|p| p.0 >= toggled_ns && p.1 == marker_state)
                    .map(|p| p.0);
                extra["backlog"] = json!({
                    "changes": backlog.ops.iter().map(|o| o.u.as_ref().map_or(0, Vec::len)).sum::<usize>(),
                    "written_s": (bw.end_ns - bw.start_ns) as f64 / 1e9,
                    "drain_s_after_backlog": drained.map(|d| (d - toggled_ns) as f64 / 1e9),
                    "drained_within_stage": drained.is_some(),
                });
                let s = summary::summarize(
                    &stage,
                    &o.records,
                    &o.window,
                    Some(&o.lateness_ns),
                    Some(o.offered),
                );
                // Undo the backlog afterwards like any other stage.
                let ch = stages::net_change(&backlog, &brec);
                stages::rewind(&ctx, &ch).await?;
                (o.records, s)
            }
            other => return Err(format!("unknown mode {other}")),
        };
        let mut summary = summary;
        summary["plan"] = json!({"mode": ps.mode, "clients": ps.clients, "rate": ps.rate, "duration_s": ps.duration_s, "query": ps.query});
        if let Some(m) = mk {
            let (commits, probes) = m.stop().await?;
            if let Some(c) = commits.last() {
                marker_state = c.1;
            }
            let f = stages::freshness(&commits, &probes);
            write_json(
                &out.join(format!("{}.freshness.json", ps.name)),
                &serde_json::to_value(&f).map_err(|e| e.to_string())?,
            )?;
            let max = f.lags_ms.iter().copied().fold(0.0f64, f64::max);
            summary["freshness"] =
                json!({"commits": f.commits, "censored": f.censored, "max_lag_ms": max});
        }
        for (k, v) in extra.as_object().expect("object") {
            summary[k] = v.clone();
        }
        write_stage_records(out, &ps.name, &records)?;
        // Rewind every changing stage except the last (whose final state is exported).
        let changes = stage.ops.iter().any(|o| o.u.is_some()) && ps.mode != "backlog";
        // With --skip-final (calibration steps) the last stage is rewound too.
        if changes && (idx != last || skip_final) {
            let ch = stages::net_change(&stage, &records);
            let t0 = Instant::now();
            let n = stages::rewind(&ctx, &ch).await?;
            summary["rewind"] = json!({"operations": n, "tolerant": ch.tolerant.len(), "seconds": t0.elapsed().as_secs_f64()});
        }
        if setup.g3 && changes {
            let (lag, st) =
                stages::catch_up(&ctx, markers, marker_state, Duration::from_secs(120)).await?;
            marker_state = st;
            summary["catch_up_ms"] = json!(lag.as_secs_f64() * 1e3);
        }
        write_json(&out.join(format!("{}.summary.json", ps.name)), &summary)?;
        info["stages"]
            .as_array_mut()
            .expect("array")
            .push(json!(ps.name));
    }
    // Final state, untimed. G3: the derived side first catches up with the store.
    if setup.g3 {
        let (lag, st) =
            stages::catch_up(&ctx, markers, marker_state, Duration::from_secs(120)).await?;
        marker_state = st;
        info["final_catch_up_ms"] = json!(lag.as_secs_f64() * 1e3);
    }
    // With --skip-final the marker edge is left absent, as the next run expects (after the
    // final catch-up, which toggles it).
    if setup.g3 && skip_final && marker_state {
        let (m0, m1) = (markers[0].min(markers[1]), markers[0].max(markers[1]));
        let mut w = Slot::open(&ctx.update_ep, &ctx.texts).await?;
        w.get(&ctx.texts)
            .await?
            .update(
                &ctx.texts,
                &[crate::trace::Upd(crate::trace::UpdKind::Cut, m0, m1)],
            )
            .await
            .map_err(|e| format!("marker reset: {e:?}"))?;
    }
    let mut up = Slot::open(&ctx.update_ep, &ctx.texts).await?;
    if !skip_final && !matches!(ctx.update_ep, Endpoint::Knotrel(_)) {
        let csv = up.get(&ctx.texts).await?.export_edges().await?;
        tokio::fs::write(out.join("final-edges.csv"), csv)
            .await
            .map_err(|e| e.to_string())?;
    }
    if !skip_final && (matches!(ctx.query_ep, Endpoint::Knotrel(_)) || setup.gens.is_some()) {
        if let Some(path) = sample {
            let mut q = Slot::open(&ctx.query_ep, &ctx.texts).await?;
            let mut lines = String::new();
            for line in tokio::fs::read_to_string(path)
                .await
                .map_err(|e| e.to_string())?
                .lines()
                .filter(|l| !l.is_empty())
            {
                let v: Value = serde_json::from_str(line).map_err(|e| e.to_string())?;
                let id = |k: &str| v[k].as_str().and_then(|s| s.parse::<u64>().ok());
                let (Some(x), Some(y)) = (id("a"), id("b")) else {
                    return Err(format!("bad sample line {line}"));
                };
                let ans = q
                    .get(&ctx.texts)
                    .await?
                    .query(&ctx.texts, x, y)
                    .await
                    .map_err(|e| format!("final sample: {e:?}"))?;
                lines.push_str(
                    &json!({"a": x.to_string(), "b": y.to_string(), "connected": ans}).to_string(),
                );
                lines.push('\n');
            }
            tokio::fs::write(out.join("final-sample-answers.jsonl"), lines)
                .await
                .map_err(|e| e.to_string())?;
        }
        if let Endpoint::Knotrel(_) = ctx.query_ep {
            let mut q = Slot::open(&ctx.query_ep, &ctx.texts).await?;
            let stats = q.get(&ctx.texts).await?.knotrel_stats().await?;
            write_json(&out.join("final-stats.json"), &stats)?;
        }
    }
    if let (Some(gens), Some(h)) = (&setup.gens, refresher) {
        gens.stop.store(true, Ordering::SeqCst);
        let log = h.await.map_err(|e| e.to_string())??;
        write_json(&out.join("gds-refresh.json"), &json!(log))?;
        // Drop the generation still current, so no graph outlives this run.
        let last = gens.pin();
        let p = [("old".to_string(), Bolt::String(last.name.clone()))]
            .into_iter()
            .collect();
        up.get(&ctx.texts)
            .await?
            .cypher(&ctx.texts.gds[2], p)
            .await?;
    }
    Ok(info)
}

/// Prefix of this run's GDS graph names: unique per process, so that successive runs against
/// one Neo4j process (calibration steps) never reuse a graph name.
fn gen_prefix() -> &'static str {
    static PREFIX: std::sync::OnceLock<String> = std::sync::OnceLock::new();
    PREFIX.get_or_init(|| {
        let t = std::time::SystemTime::now()
            .duration_since(std::time::UNIX_EPOCH)
            .map(|d| d.as_millis())
            .unwrap_or(0);
        format!("xcomp_{t}_g")
    })
}

fn write_stage_records(
    out: &Path,
    name: &str,
    records: &[crate::record::Record],
) -> Result<(), String> {
    let p = out.join(format!("{name}.rec"));
    let f = fs::File::create(&p).map_err(|e| e.to_string())?;
    write_records(std::io::BufWriter::new(f), records).map_err(|e| e.to_string())
}

async fn product_info(ctx: &Ctx) -> Value {
    let mut v = json!({});
    for (key, ep) in [("query", &ctx.query_ep), ("update", &ctx.update_ep)] {
        let Ok(mut s) = Slot::open(ep, &ctx.texts).await else {
            v[key] = json!("unreachable");
            continue;
        };
        let Ok(c) = s.get(&ctx.texts).await else {
            continue;
        };
        v[key] = match ep {
            Endpoint::Knotrel(_) => c.knotrel_stats().await.map(|x| json!({"stats": x})).unwrap_or(json!(null)),
            Endpoint::Pg(..) => json!({"postgres": "connected"}),
            Endpoint::Neo4j(..) => c
                .cypher("CALL dbms.components() YIELD name, versions, edition RETURN name, versions, edition", BTreeMap::new())
                .await
                .map(|r| json!(format!("{r:?}")))
                .unwrap_or(json!(null)),
        };
    }
    v
}

async fn gds_build(c: &mut backend::Conn, texts: &Texts, name: &str) -> Result<(), String> {
    let p = |n: &str| {
        [("g".to_string(), Bolt::String(n.into()))]
            .into_iter()
            .collect::<BTreeMap<_, _>>()
    };
    c.cypher(&texts.gds[0], p(name)).await?;
    c.cypher(&texts.gds[1], p(name)).await?;
    Ok(())
}

/// The N4J-GDS refresher (PLAN.md 5.4): project and label a new generation, swap it in, drop the
/// retired one once no query on it is in flight; back to back until stopped. Returns
/// `(start_ns, end_ns, name)` of each generation.
async fn gds_refresher(
    ctx: Arc<Ctx>,
    gens: Arc<Generations>,
) -> Result<Vec<(u64, u64, String)>, String> {
    let mut slot = Slot::open(&ctx.update_ep, &ctx.texts).await?;
    let mut log = Vec::new();
    let mut n = 1u64;
    while !gens.stop.load(Ordering::SeqCst) {
        if gens.paused.load(Ordering::SeqCst) {
            tokio::time::sleep(Duration::from_millis(10)).await;
            continue;
        }
        let name = format!("{}{n}", gen_prefix());
        let t0 = ctx.ns(Instant::now());
        gds_build(slot.get(&ctx.texts).await?, &ctx.texts, &name).await?;
        let old = gens.swap(&name);
        log.push((t0, ctx.ns(Instant::now()), name));
        while old.inflight.load(Ordering::SeqCst) > 0 {
            tokio::time::sleep(Duration::from_millis(1)).await;
        }
        let p = [("old".to_string(), Bolt::String(old.name.clone()))]
            .into_iter()
            .collect();
        slot.get(&ctx.texts)
            .await?
            .cypher(&ctx.texts.gds[2], p)
            .await?;
        n += 1;
    }
    Ok(log)
}

/// Entry point of `xcomp import`: loads a dataset into a running Knotrel server with
/// `POST /v1/batch`, 1024 operations per request (the only supported path for durable and
/// standalone graphs in 1.7.0, PLAN.md 5.2): every node with `add_node`, then every edge with
/// `link`. Optional `--markers a,b` registers the two G3 marker nodes too. With `--bulk` it sends
/// the whole graph in one `POST /v1/import` (durable graphs, since Knotrel 1.8) and checks the
/// counts of the answer. Prints the elapsed time, which does not include building the requests.
///
/// # Errors
/// Returns an error on a failed request, a result other than `changed`, or wrong counts.
pub fn import(a: &Args) -> Result<(), String> {
    let addr: String = a.opt("knotrel", "127.0.0.1:58080".to_string())?;
    let dir = a.path("dataset")?;
    let markers: Option<String> = a.get("markers").map(String::from);
    let nodes = fs::read_to_string(dir.join("nodes.csv")).map_err(|e| e.to_string())?;
    let edges = fs::read_to_string(dir.join("edges.csv")).map_err(|e| e.to_string())?;
    if a.flag("bulk") {
        return bulk_import(&addr, &nodes, &edges, markers.as_deref());
    }
    let mut ops: Vec<Value> = nodes
        .lines()
        .filter(|l| !l.is_empty())
        .map(|n| json!({"op": "add_node", "node": n}))
        .collect();
    if let Some(m) = &markers {
        ops.extend(
            m.split(',')
                .map(|n| json!({"op": "add_node", "node": n.trim()})),
        );
    }
    let node_ops = ops.len();
    for l in edges.lines().filter(|l| !l.is_empty()) {
        let (s, t) = l
            .split_once(',')
            .ok_or_else(|| format!("bad edge line {l}"))?;
        ops.push(json!({"op": "link", "source": s, "target": t}));
    }
    let rt = tokio::runtime::Builder::new_current_thread()
        .enable_all()
        .build()
        .map_err(|e| e.to_string())?;
    let t0 = Instant::now();
    rt.block_on(async {
        let mut c = http::HttpConn::connect(&addr)
            .await
            .map_err(|e| e.to_string())?;
        for chunk in ops.chunks(1024) {
            let body = json!({"operations": chunk}).to_string();
            let r = c
                .request("POST", "/v1/batch", Some(body.as_bytes()))
                .await
                .map_err(|e| e.to_string())?;
            let v: Value = serde_json::from_slice(&r.body).map_err(|e| e.to_string())?;
            let ok = r.status == 200
                && v["results"].as_array().is_some_and(|x| {
                    x.len() == chunk.len() && x.iter().all(|y| y["changed"].as_bool() == Some(true))
                });
            if !ok {
                return Err(format!(
                    "import failed: {} {}",
                    r.status,
                    v.to_string().chars().take(300).collect::<String>()
                ));
            }
        }
        Ok::<(), String>(())
    })?;
    println!(
        "{}",
        json!({"nodes": node_ops, "edges": ops.len() - node_ops, "seconds": t0.elapsed().as_secs_f64()})
    );
    Ok(())
}

/// The body of the bulk import, one JSON array of node IDs per line, and its numbers of nodes and
/// edges. Time and memory: linear in the dataset.
fn bulk_body(
    nodes: &str,
    edges: &str,
    markers: Option<&str>,
) -> Result<(String, u64, u64), String> {
    let mut body = String::with_capacity(2 * (nodes.len() + edges.len()));
    let (mut node_count, mut edge_count) = (0, 0);
    let ids = nodes.lines().filter(|l| !l.is_empty());
    for id in ids.chain(
        markers
            .into_iter()
            .flat_map(|m| m.split(',').map(str::trim)),
    ) {
        body.push_str(&format!("[\"{id}\"]\n"));
        node_count += 1;
    }
    for l in edges.lines().filter(|l| !l.is_empty()) {
        let (s, t) = l
            .split_once(',')
            .ok_or_else(|| format!("bad edge line {l}"))?;
        body.push_str(&format!("[\"{s}\",\"{t}\"]\n"));
        edge_count += 1;
    }
    Ok((body, node_count, edge_count))
}

/// `xcomp import --bulk`.
fn bulk_import(addr: &str, nodes: &str, edges: &str, markers: Option<&str>) -> Result<(), String> {
    let (body, node_count, edge_count) = bulk_body(nodes, edges, markers)?;
    let rt = tokio::runtime::Builder::new_current_thread()
        .enable_all()
        .build()
        .map_err(|e| e.to_string())?;
    let t0 = Instant::now();
    let r = rt
        .block_on(async {
            let mut c = http::HttpConn::connect(addr).await?;
            c.request_as("application/x-ndjson", "/v1/import", body.as_bytes())
                .await
        })
        .map_err(|e| e.to_string())?;
    let seconds = t0.elapsed().as_secs_f64();
    let v: Value = serde_json::from_slice(&r.body).map_err(|e| e.to_string())?;
    if r.status != 201
        || v["node_count"].as_u64() != Some(node_count)
        || v["edge_count"].as_u64() != Some(edge_count)
    {
        return Err(format!("bulk import failed: {} {v}", r.status));
    }
    println!(
        "{}",
        json!({"nodes": node_count, "edges": edge_count, "seconds": seconds, "bulk": true})
    );
    Ok(())
}

/// `xcomp rtt`: round trips of the trivial request of one adapter (decision D7, PLAN 13 step 2).
///
/// `--system neo4j|pg|knotrel`, `--addr`, `--n` (default 20 000) after `--warmup` (default 2 000)
/// calls, one connection, sequential. Neo4j runs `RETURN 1` as an auto-commit transaction
/// (pipelined `RUN` + `PULL`), PostgreSQL `SELECT 1` (simple query), Knotrel `GET /v1/info`.
/// Prints one JSON line: count, median, p90, p99 and mean in µs. Time: O(n) round trips.
pub fn rtt(a: &Args) -> Result<(), String> {
    let system: String = a.opt("system", String::new())?;
    let n: usize = a.opt("n", 20_000)?;
    let warmup: usize = a.opt("warmup", 2_000)?;
    let addr: String = a.opt("addr", String::new())?;
    let rt = tokio::runtime::Builder::new_current_thread()
        .enable_all()
        .build()
        .map_err(|e| e.to_string())?;
    let mut us: Vec<f64> = rt.block_on(async {
        let mut out = Vec::with_capacity(n);
        match system.as_str() {
            "neo4j" => {
                let mut c = bolt::BoltConn::connect(&addr, "neo4j", "xcomp-rtt")
                    .await
                    .map_err(|e| e.to_string())?;
                for i in 0..warmup + n {
                    let t = Instant::now();
                    c.run("RETURN 1", BTreeMap::new(), None)
                        .await
                        .map_err(|e| format!("{e:?}"))?;
                    if i >= warmup {
                        out.push(t.elapsed().as_secs_f64() * 1e6);
                    }
                }
            }
            "pg" => {
                let (c, conn) = tokio_postgres::connect(&addr, tokio_postgres::NoTls)
                    .await
                    .map_err(|e| e.to_string())?;
                tokio::spawn(conn);
                for i in 0..warmup + n {
                    let t = Instant::now();
                    c.simple_query("SELECT 1")
                        .await
                        .map_err(|e| e.to_string())?;
                    if i >= warmup {
                        out.push(t.elapsed().as_secs_f64() * 1e6);
                    }
                }
            }
            "knotrel" => {
                let mut c = http::HttpConn::connect(&addr)
                    .await
                    .map_err(|e| e.to_string())?;
                for i in 0..warmup + n {
                    let t = Instant::now();
                    c.request("GET", "/v1/info", None)
                        .await
                        .map_err(|e| e.to_string())?;
                    if i >= warmup {
                        out.push(t.elapsed().as_secs_f64() * 1e6);
                    }
                }
            }
            other => return Err(format!("--system: unknown system {other:?}")),
        }
        Ok::<_, String>(out)
    })?;
    us.sort_by(f64::total_cmp);
    let q = |p: f64| us[((us.len() as f64 - 1.0) * p).round() as usize];
    println!(
        "{}",
        json!({"system": system, "client": "xcomp", "count": us.len(),
               "median_us": q(0.5), "p90_us": q(0.9), "p99_us": q(0.99),
               "mean_us": us.iter().sum::<f64>() / us.len() as f64})
    );
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::bulk_body;

    #[test]
    fn the_bulk_body_has_one_json_array_per_node_and_edge() {
        let (body, nodes, edges) = bulk_body("1\n2\n\n", "1,2\n", Some("8, 9")).unwrap();
        assert_eq!(body, "[\"1\"]\n[\"2\"]\n[\"8\"]\n[\"9\"]\n[\"1\",\"2\"]\n");
        assert_eq!((nodes, edges), (4, 1));
        assert!(bulk_body("1\n", "1;2\n", None).is_err());
    }
}
