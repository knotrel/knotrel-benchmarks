//! The stage engine of PLAN.md section 8: closed loops, update cycles, sequences and open loops,
//! each producing per-request [`Record`]s; the untimed rewind after a stage; G3 freshness markers.
//!
//! Time is measured with one monotonic clock per observation ([`Ctx::epoch`]); every record's
//! times are nanoseconds since that epoch, so records of different stages can be combined (the G3
//! backlog check does).
//!
//! **Open loop and coordinated omission (8.2).** A dedicated OS thread dispatches each operation at
//! its intended time (sleep, then a short spin for the last 100 µs) to a queue served by query
//! connections, or to the update's writer lane. Latency runs from the intended time. An operation
//! whose intended time arrives while 256 requests are outstanding (sent or queued) is `not_sent`.
//! Every request has a 2 s deadline measured from its intended time; a connection whose request
//! times out is dropped and reopened before its next request.
//!
//! **Lanes.** Four sequential writer lanes; the trace assigns each edge to one lane, so each edge's
//! updates keep trace order. After an update fails or times out, later updates on the same edge are
//! `skipped`, since they might no longer be valid.

use std::collections::{HashMap, HashSet};
use std::sync::atomic::{AtomicBool, AtomicUsize, Ordering};
use std::sync::{Arc, Mutex};
use std::time::{Duration, Instant};

use tokio::sync::mpsc;

use super::backend::{Conn, Endpoint, ReqError, Texts};
use crate::record::{FLAG_ANSWER, FLAG_RETRIED, FLAG_TRUE, Outcome, Record};
use crate::trace::{OpLine, Stage, Upd, UpdKind};

/// Client-side deadline from the intended send time (PLAN.md 9.1).
pub const DEADLINE: Duration = Duration::from_secs(2);
/// Most requests outstanding in an open-loop stage (PLAN.md 8.1).
pub const MAX_IN_FLIGHT: usize = 256;
/// Connections of an open-loop stage: 4 writer lanes and 60 query connections (64 in total).
pub const OPEN_QUERY_CONNECTIONS: usize = 60;

/// Shared context of one observation.
pub struct Ctx {
    /// The observation's clock origin.
    pub epoch: Instant,
    /// Statement texts.
    pub texts: Texts,
    /// Where queries go.
    pub query_ep: Endpoint,
    /// Where updates go (the authoritative store in G3).
    pub update_ep: Endpoint,
    /// Open-loop dispatcher: the time before each intended send that is spent yielding instead of
    /// in an OS sleep (an OS sleep can wake milliseconds late on macOS). Larger values cost up to
    /// one core of the load tool; S0 checks the send lateness and the load tool's CPU with it.
    pub spin: Duration,
    /// Scheduling class of the open-loop dispatcher thread (`--dispatch-qos`).
    pub qos: DispatchQos,
}

/// Scheduling class of the open-loop dispatcher thread (S1, maintainer decision of 2026-12-19:
/// a QoS crate limited to the benchmark tool, one setting for every system).
///
/// S1 found sends late by 2–10 ms with PostgreSQL arms near their capacity; neither `nice` on the
/// stack nor the process QoS tiers of `taskpolicy` changed it. A thread QoS class is the macOS
/// mechanism that decides which threads get performance cores first.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum DispatchQos {
    /// The thread keeps the class it was created with (`QOS_CLASS_DEFAULT` on macOS).
    Default,
    /// `QOS_CLASS_USER_INITIATED` on macOS, through the `qos-threads` crate; no privilege needed.
    UserInitiated,
}

impl DispatchQos {
    /// Parses the `--dispatch-qos` value: `default` or `user-initiated`.
    ///
    /// # Errors
    /// Returns an error for any other value.
    pub fn parse(s: &str) -> Result<Self, String> {
        match s {
            "default" => Ok(Self::Default),
            "user-initiated" => Ok(Self::UserInitiated),
            other => Err(format!(
                "--dispatch-qos: default or user-initiated, not {other}"
            )),
        }
    }

    /// The option value, as recorded in `run.json`.
    pub fn as_str(self) -> &'static str {
        match self {
            Self::Default => "default",
            Self::UserInitiated => "user-initiated",
        }
    }

    /// Applies the class to the calling thread. O(1), one system call.
    ///
    /// # Errors
    /// Returns an error if the OS rejects the change, so that a run never reports a class it did
    /// not have.
    pub fn apply_to_current_thread(self) -> Result<(), String> {
        match self {
            Self::Default => Ok(()),
            Self::UserInitiated => qos_threads::set_current_thread(qos_threads::Qos::High)
                .map_err(|e| format!("dispatcher QoS: {e}")),
        }
    }
}

impl Ctx {
    /// Nanoseconds since the epoch.
    pub fn ns(&self, t: Instant) -> u64 {
        t.saturating_duration_since(self.epoch).as_nanos() as u64
    }
}

/// A connection slot that reopens itself after a failure.
pub struct Slot {
    ep: Endpoint,
    conn: Option<Conn>,
}

impl Slot {
    /// Opens a slot (untimed setup).
    pub async fn open(ep: &Endpoint, texts: &Texts) -> Result<Self, String> {
        Ok(Self {
            ep: ep.clone(),
            conn: Some(Conn::open(ep, texts).await?),
        })
    }

    async fn conn(&mut self, texts: &Texts) -> Result<&mut Conn, ReqError> {
        if self.conn.is_none() {
            self.conn = Some(
                Conn::open(&self.ep, texts)
                    .await
                    .map_err(ReqError::Broken)?,
            );
        }
        Ok(self.conn.as_mut().expect("just opened"))
    }

    /// The open connection, reopening it if needed (untimed helpers).
    pub async fn get(&mut self, texts: &Texts) -> Result<&mut Conn, String> {
        self.conn(texts).await.map_err(|e| format!("{e:?}"))
    }
}

/// Result of executing one operation.
struct Exec {
    outcome: Outcome,
    retried: bool,
    answer: Option<bool>,
    sent: Instant,
    done: Instant,
}

/// Executes `op` on `slot` with the deadline `intended + 2 s`. Updates are retried once after a
/// retryable error; queries never are.
async fn execute(slot: &mut Slot, texts: &Texts, op: &OpLine, intended: Instant) -> Exec {
    let deadline = tokio::time::Instant::from_std(intended + DEADLINE);
    let sent = Instant::now();
    let mut retried = false;
    loop {
        let fut = async {
            let conn = slot.conn(texts).await?;
            match (&op.q, &op.u) {
                (Some([a, b]), _) => conn.query(texts, *a, *b).await.map(Some),
                (None, Some(u)) => conn.update(texts, u).await.map(|()| None),
                _ => Err(ReqError::Error("empty operation".into())),
            }
        };
        let res = tokio::time::timeout_at(deadline, fut).await;
        let done = Instant::now();
        let (outcome, answer) = match res {
            Err(_) => {
                slot.conn = None; // abandon the connection with its request in flight
                (Outcome::Timeout, None)
            }
            Ok(Ok(a)) => (Outcome::Ok, a),
            Ok(Err(ReqError::Retryable(_))) if op.u.is_some() && !retried => {
                retried = true;
                continue;
            }
            Ok(Err(ReqError::Timeout(_))) => (Outcome::Timeout, None),
            Ok(Err(ReqError::Mismatch(_))) => (Outcome::Mismatch, None),
            Ok(Err(ReqError::Broken(_))) => {
                slot.conn = None;
                (Outcome::Error, None)
            }
            Ok(Err(_)) => (Outcome::Error, None),
        };
        // A response that arrives after the deadline is a timeout (PLAN.md 8.2).
        let outcome = if outcome == Outcome::Ok && done > intended + DEADLINE {
            Outcome::Timeout
        } else {
            outcome
        };
        return Exec {
            outcome,
            retried,
            answer,
            sent,
            done,
        };
    }
}

fn record(ctx: &Ctx, op: usize, client: usize, intended: Instant, e: &Exec) -> Record {
    let mut flags = 0;
    if e.retried {
        flags |= FLAG_RETRIED;
    }
    if let (Outcome::Ok, Some(a)) = (e.outcome, e.answer) {
        flags |= FLAG_ANSWER;
        if a {
            flags |= FLAG_TRUE;
        }
    }
    Record {
        op: op as u32,
        outcome: e.outcome,
        flags,
        client: client as u16,
        intended_ns: ctx.ns(intended),
        sent_ns: ctx.ns(e.sent),
        done_ns: ctx.ns(e.done),
    }
}

/// Timing of one stage, ns since the epoch.
#[derive(Clone, Copy, Debug, Default)]
pub struct Window {
    /// Stage start (the first intended time).
    pub start_ns: u64,
    /// Planned end (start + duration); for sequences the actual end.
    pub end_ns: u64,
    /// The trace ran out before the planned end (the stage ended early: INVALID, PLAN.md 9.4).
    pub ended_early: bool,
}

/// Runs a closed loop of `clients` connections for `duration` over the ops of `stage`, each
/// client taking the next operation from a shared cursor (wrapping around).
pub async fn closed(
    ctx: Arc<Ctx>,
    stage: Arc<Stage>,
    clients: usize,
    duration: Duration,
    ep: Endpoint,
) -> Result<(Vec<Record>, Window), String> {
    let mut slots = Vec::with_capacity(clients);
    for _ in 0..clients {
        slots.push(Slot::open(&ep, &ctx.texts).await?);
    }
    let cursor = Arc::new(AtomicUsize::new(0));
    let start = Instant::now();
    let end = start + duration;
    let mut handles = Vec::new();
    for (client, mut slot) in slots.into_iter().enumerate() {
        let (ctx, stage, cursor) = (ctx.clone(), stage.clone(), cursor.clone());
        handles.push(tokio::spawn(async move {
            let mut recs = Vec::new();
            loop {
                let now = Instant::now();
                if now >= end {
                    break;
                }
                let i = cursor.fetch_add(1, Ordering::Relaxed) % stage.ops.len();
                let e = execute(&mut slot, &ctx.texts, &stage.ops[i], now).await;
                recs.push(record(&ctx, i, client, now, &e));
            }
            recs
        }));
    }
    let mut recs = Vec::new();
    for h in handles {
        recs.extend(h.await.map_err(|e| e.to_string())?);
    }
    Ok((
        recs,
        Window {
            start_ns: ctx.ns(start),
            end_ns: ctx.ns(end),
            ended_early: false,
        },
    ))
}

/// Runs an update cycle (stage U, one writer) for `duration`, wrapping around the cycle.
pub async fn cycle(
    ctx: Arc<Ctx>,
    stage: Arc<Stage>,
    duration: Duration,
) -> Result<(Vec<Record>, Window), String> {
    let mut slot = Slot::open(&ctx.update_ep, &ctx.texts).await?;
    let start = Instant::now();
    let end = start + duration;
    let mut recs = Vec::new();
    let mut i = 0usize;
    while Instant::now() < end {
        let now = Instant::now();
        let k = i % stage.ops.len();
        let e = execute(&mut slot, &ctx.texts, &stage.ops[k], now).await;
        recs.push(record(&ctx, k, 0, now, &e));
        i += 1;
    }
    Ok((
        recs,
        Window {
            start_ns: ctx.ns(start),
            end_ns: ctx.ns(end),
            ended_early: false,
        },
    ))
}

/// Runs a sequence once, in order, on one connection to `ep`.
pub async fn sequence(
    ctx: Arc<Ctx>,
    stage: Arc<Stage>,
    ep: Endpoint,
) -> Result<(Vec<Record>, Window), String> {
    let mut slot = Slot::open(&ep, &ctx.texts).await?;
    let start = Instant::now();
    let mut recs = Vec::with_capacity(stage.ops.len());
    for (i, op) in stage.ops.iter().enumerate() {
        let now = Instant::now();
        let e = execute(&mut slot, &ctx.texts, op, now).await;
        recs.push(record(&ctx, i, 0, now, &e));
    }
    let end = Instant::now();
    Ok((
        recs,
        Window {
            start_ns: ctx.ns(start),
            end_ns: ctx.ns(end),
            ended_early: false,
        },
    ))
}

/// Sleeps until `t`: an OS sleep while more than `spin` (at least 1.5 ms) remains, then
/// `yield_now` until `t`. With `spin` zero, short sleeps of 50 µs replace the yields down to 100 µs
/// before `t`.
fn sleep_until(t: Instant, spin: Duration) {
    let window = spin.max(Duration::from_micros(1_500));
    loop {
        let now = Instant::now();
        if now >= t {
            return;
        }
        let d = t - now;
        if d > window {
            std::thread::sleep(d - window + Duration::from_micros(500).min(window / 2));
        } else if !spin.is_zero() {
            std::thread::yield_now();
        } else if d > Duration::from_micros(100) {
            std::thread::sleep(Duration::from_micros(50));
        } else {
            std::hint::spin_loop();
        }
    }
}

struct Job {
    op: usize,
    intended: Instant,
}

/// Result of an open-loop stage.
pub struct OpenResult {
    /// Records (including `not_sent` and `skipped`).
    pub records: Vec<Record>,
    /// Timing.
    pub window: Window,
    /// Dispatch lateness of each sent operation, ns.
    pub lateness_ns: Vec<u64>,
    /// Operations whose intended time fell inside the stage (offered load).
    pub offered: usize,
}

/// Runs an open-loop stage at `rate` operations per second for `duration`.
pub async fn open(
    ctx: Arc<Ctx>,
    stage: Arc<Stage>,
    rate: f64,
    duration: Duration,
    query_ep: Endpoint,
) -> Result<OpenResult, String> {
    let has_updates = stage.ops.iter().any(|o| o.u.is_some());
    let mut qslots = Vec::new();
    let query_conns = if stage.ops.iter().any(|o| o.q.is_some()) {
        OPEN_QUERY_CONNECTIONS
    } else {
        0
    };
    for _ in 0..query_conns {
        qslots.push(Slot::open(&query_ep, &ctx.texts).await?);
    }
    let mut lslots = Vec::new();
    if has_updates {
        for _ in 0..crate::trace::LANES {
            lslots.push(Slot::open(&ctx.update_ep, &ctx.texts).await?);
        }
    }
    let inflight = Arc::new(AtomicUsize::new(0));
    let (qtx, qrx) = mpsc::unbounded_channel::<Job>();
    let qrx = Arc::new(tokio::sync::Mutex::new(qrx));
    let mut lane_tx = Vec::new();
    let mut handles = Vec::new();
    for (client, mut slot) in qslots.into_iter().enumerate() {
        let (ctx, stage, qrx, inflight) =
            (ctx.clone(), stage.clone(), qrx.clone(), inflight.clone());
        handles.push(tokio::spawn(async move {
            let mut recs = Vec::new();
            loop {
                let job = { qrx.lock().await.recv().await };
                let Some(job) = job else { break };
                let e = execute(&mut slot, &ctx.texts, &stage.ops[job.op], job.intended).await;
                inflight.fetch_sub(1, Ordering::SeqCst);
                recs.push(record(&ctx, job.op, client, job.intended, &e));
            }
            recs
        }));
    }
    for (lane, mut slot) in lslots.into_iter().enumerate() {
        let (tx, mut rx) = mpsc::unbounded_channel::<Job>();
        lane_tx.push(tx);
        let (ctx, stage, inflight) = (ctx.clone(), stage.clone(), inflight.clone());
        handles.push(tokio::spawn(async move {
            let mut recs = Vec::new();
            let mut tainted: HashSet<(u64, u64)> = HashSet::new();
            while let Some(job) = rx.recv().await {
                let op = &stage.ops[job.op];
                let edges: Vec<(u64, u64)> = op.u.iter().flatten().map(|u| (u.1, u.2)).collect();
                let client = OPEN_QUERY_CONNECTIONS + lane;
                if edges.iter().any(|e| tainted.contains(e)) {
                    let now = Instant::now();
                    recs.push(Record {
                        op: job.op as u32,
                        outcome: Outcome::Skipped,
                        flags: 0,
                        client: client as u16,
                        intended_ns: ctx.ns(job.intended),
                        sent_ns: ctx.ns(now),
                        done_ns: ctx.ns(now),
                    });
                } else {
                    let e = execute(&mut slot, &ctx.texts, op, job.intended).await;
                    if e.outcome != Outcome::Ok {
                        tainted.extend(edges);
                    }
                    recs.push(record(&ctx, job.op, client, job.intended, &e));
                }
                inflight.fetch_sub(1, Ordering::SeqCst);
            }
            recs
        }));
    }
    // Dispatcher on its own OS thread.
    let start = Instant::now() + Duration::from_millis(50);
    let end = start + duration;
    let dispatch = {
        let (stage, inflight, ctx) = (stage.clone(), inflight.clone(), ctx.clone());
        std::thread::spawn(move || {
            ctx.qos.apply_to_current_thread()?;
            let mut not_sent = Vec::new();
            let mut lateness = Vec::new();
            let mut offered = 0usize;
            let mut exhausted = true;
            // Edges with an update that was never sent: their later updates would no longer follow
            // the trace, so they are skipped like the lanes skip updates after a failed one.
            let mut dropped: HashSet<(u64, u64)> = HashSet::new();
            for (i, op) in stage.ops.iter().enumerate() {
                let offset = op.t.unwrap_or(0.0) / rate;
                let intended = start + Duration::from_secs_f64(offset);
                if intended >= end {
                    exhausted = false;
                    break;
                }
                offered += 1;
                sleep_until(intended, ctx.spin);
                let now = Instant::now();
                let edges: Vec<(u64, u64)> = op.u.iter().flatten().map(|u| (u.1, u.2)).collect();
                if !edges.is_empty() && edges.iter().any(|e| dropped.contains(e)) {
                    dropped.extend(edges);
                    not_sent.push(Record {
                        op: i as u32,
                        outcome: Outcome::Skipped,
                        flags: 0,
                        client: u16::MAX,
                        intended_ns: ctx.ns(intended),
                        sent_ns: ctx.ns(now),
                        done_ns: ctx.ns(now),
                    });
                    continue;
                }
                if inflight.load(Ordering::SeqCst) >= MAX_IN_FLIGHT {
                    dropped.extend(edges);
                    not_sent.push(Record {
                        op: i as u32,
                        outcome: Outcome::NotSent,
                        flags: 0,
                        client: u16::MAX,
                        intended_ns: ctx.ns(intended),
                        sent_ns: ctx.ns(now),
                        done_ns: ctx.ns(now),
                    });
                    continue;
                }
                lateness.push(now.saturating_duration_since(intended).as_nanos() as u64);
                inflight.fetch_add(1, Ordering::SeqCst);
                let job = Job { op: i, intended };
                let sent = match (op.u.is_some(), op.ln) {
                    (true, Some(ln)) => lane_tx[usize::from(ln) % lane_tx.len()].send(job).is_ok(),
                    _ => qtx.send(job).is_ok(),
                };
                if !sent {
                    inflight.fetch_sub(1, Ordering::SeqCst);
                }
            }
            drop(qtx);
            drop(lane_tx);
            Ok::<_, String>((not_sent, lateness, offered, exhausted))
        })
    };
    let (not_sent, lateness, offered, exhausted) =
        tokio::task::spawn_blocking(move || dispatch.join())
            .await
            .map_err(|e| e.to_string())?
            .map_err(|_| "dispatcher panicked".to_string())??;
    let mut records = not_sent;
    for h in handles {
        records.extend(h.await.map_err(|e| e.to_string())?);
    }
    Ok(OpenResult {
        records,
        window: Window {
            start_ns: ctx.ns(start),
            end_ns: ctx.ns(end),
            ended_early: exhausted,
        },
        lateness_ns: lateness,
        offered,
    })
}

/// The net change a stage left behind, to be undone by the rewind: exact inverse updates for edges
/// whose state is known, and tolerant set-state operations for edges with an unknown outcome.
#[derive(Debug, Default, PartialEq)]
pub struct NetChange {
    /// Inverse updates (each edge at most once).
    pub inverse: Vec<Upd>,
    /// `(source, target, present at stage start)` for edges with an uncertain last update.
    pub tolerant: Vec<(u64, u64, bool)>,
}

/// Computes the rewind of a stage from its records (completion order defines the order of the
/// acknowledged updates; each edge's updates are sequential, so this is its trace order).
///
/// The state of an edge at the stage start is the one its **first operation in trace order**
/// implies (a cut needs the edge present, a link needs it absent): every stage starts from the
/// pristine state, and the trace is valid on it. It is not taken from the first executed operation,
/// which can follow one that was never sent. Time O(ops + records log records), space O(edges).
pub fn net_change(stage: &Stage, records: &[Record]) -> NetChange {
    let mut first: HashMap<(u64, u64), bool> = HashMap::new();
    for op in &stage.ops {
        for Upd(k, s, t) in op.u.iter().flatten() {
            first.entry((*s, *t)).or_insert(*k == UpdKind::Cut);
        }
    }
    let mut recs: Vec<&Record> = records
        .iter()
        .filter(|r| stage.ops.get(r.op as usize).is_some_and(|o| o.u.is_some()))
        .collect();
    recs.sort_unstable_by_key(|r| (r.done_ns, r.op));
    // Per edge: present at start, current state, uncertain.
    let mut state: HashMap<(u64, u64), (bool, bool, bool)> = HashMap::new();
    for r in recs {
        if !(r.outcome == Outcome::Ok || r.outcome.uncertain()) {
            continue;
        }
        for Upd(k, s, t) in stage.ops[r.op as usize].u.iter().flatten() {
            let entry = state.entry((*s, *t)).or_insert_with(|| {
                let start = first[&(*s, *t)];
                (start, start, false)
            });
            if r.outcome == Outcome::Ok {
                entry.1 = *k == UpdKind::Link;
            } else {
                entry.2 = true;
            }
        }
    }
    let mut out = NetChange::default();
    let mut keys: Vec<_> = state.keys().copied().collect();
    keys.sort_unstable();
    for (s, t) in keys {
        let (start, now, uncertain) = state[&(s, t)];
        if uncertain {
            out.tolerant.push((s, t, start));
        } else if start != now {
            out.inverse
                .push(Upd(if start { UpdKind::Link } else { UpdKind::Cut }, s, t));
        }
    }
    out
}

/// Applies a rewind on one update connection, untimed: inverse updates in batches of 256 (counters
/// checked), then tolerant set-state operations. Returns the number of operations.
pub async fn rewind(ctx: &Ctx, change: &NetChange) -> Result<usize, String> {
    let mut slot = Slot::open(&ctx.update_ep, &ctx.texts).await?;
    for chunk in change.inverse.chunks(256) {
        let conn = slot.get(&ctx.texts).await?;
        conn.update(&ctx.texts, chunk)
            .await
            .map_err(|e| format!("rewind: {e:?}"))?;
    }
    for (s, t, present) in &change.tolerant {
        let conn = slot.get(&ctx.texts).await?;
        conn.set_edge(&ctx.texts, *s, *t, *present)
            .await
            .map_err(|e| format!("rewind: {e:?}"))?;
    }
    Ok(change.inverse.len() + change.tolerant.len())
}

/// Freshness markers of a G3 stage (PLAN.md 9.3): a writer toggles the marker edge in the store
/// every 200 ms; a probe polls the marker pair on the query path every 2 ms.
pub struct Markers {
    stop: Arc<AtomicBool>,
    writer: tokio::task::JoinHandle<Result<Vec<(u64, bool)>, String>>,
    probe: tokio::task::JoinHandle<Result<Vec<(u64, bool)>, String>>,
}

/// Lags derived from marker observations.
#[derive(Clone, Debug, Default, serde::Serialize)]
pub struct Freshness {
    /// Marker commits.
    pub commits: usize,
    /// Probe answers.
    pub probes: usize,
    /// Lag of each commit, ms (commit return to the first probe answer reflecting it).
    pub lags_ms: Vec<f64>,
    /// Commits whose change was not seen before the next commit (lag at least the interval).
    pub censored: usize,
}

impl Markers {
    /// Starts the writer and the probe. `present` is the marker edge's state at the start.
    pub async fn start(
        ctx: Arc<Ctx>,
        markers: [u64; 2],
        present: bool,
        toggle_every: Option<Duration>,
    ) -> Result<Self, String> {
        let stop = Arc::new(AtomicBool::new(false));
        let (m0, m1) = (markers[0].min(markers[1]), markers[0].max(markers[1]));
        let mut wslot = Slot::open(&ctx.update_ep, &ctx.texts).await?;
        let mut pslot = Slot::open(&ctx.query_ep, &ctx.texts).await?;
        let writer = {
            let (ctx, stop) = (ctx.clone(), stop.clone());
            tokio::spawn(async move {
                let mut out = Vec::new();
                let mut state = present;
                let Some(every) = toggle_every else {
                    return Ok(out);
                };
                let mut next = Instant::now();
                while !stop.load(Ordering::SeqCst) {
                    next += every;
                    let kind = if state { UpdKind::Cut } else { UpdKind::Link };
                    let conn = wslot.get(&ctx.texts).await?;
                    conn.update(&ctx.texts, &[Upd(kind, m0, m1)])
                        .await
                        .map_err(|e| format!("marker: {e:?}"))?;
                    state = !state;
                    out.push((ctx.ns(Instant::now()), state));
                    tokio::time::sleep_until(tokio::time::Instant::from_std(next)).await;
                }
                Ok(out)
            })
        };
        let probe = {
            let (ctx, stop) = (ctx.clone(), stop.clone());
            tokio::spawn(async move {
                let mut out = Vec::new();
                while !stop.load(Ordering::SeqCst) {
                    let conn = pslot.get(&ctx.texts).await?;
                    if let Ok(a) = conn.query(&ctx.texts, m0, m1).await {
                        out.push((ctx.ns(Instant::now()), a));
                    }
                    tokio::time::sleep(Duration::from_millis(2)).await;
                }
                Ok(out)
            })
        };
        Ok(Self {
            stop,
            writer,
            probe,
        })
    }

    /// Stops both tasks and returns `(commits, probes)`.
    pub async fn stop(self) -> Result<(Vec<(u64, bool)>, Vec<(u64, bool)>), String> {
        self.stop.store(true, Ordering::SeqCst);
        let w = self.writer.await.map_err(|e| e.to_string())??;
        let p = self.probe.await.map_err(|e| e.to_string())??;
        Ok((w, p))
    }
}

/// Lag of each commit: from its return to the first later probe answer equal to its state, if
/// that answer comes before the next commit; otherwise the commit is censored.
pub fn freshness(commits: &[(u64, bool)], probes: &[(u64, bool)]) -> Freshness {
    let mut f = Freshness {
        commits: commits.len(),
        probes: probes.len(),
        ..Freshness::default()
    };
    for (i, (c, state)) in commits.iter().enumerate() {
        let next = commits.get(i + 1).map_or(u64::MAX, |x| x.0);
        let from = probes.partition_point(|p| p.0 < *c);
        match probes[from..]
            .iter()
            .take_while(|p| p.0 < next)
            .find(|p| p.1 == *state)
        {
            Some(p) => f.lags_ms.push((p.0 - c) as f64 / 1e6),
            None if next != u64::MAX => f.censored += 1,
            None => {}
        }
    }
    f
}

/// Toggles the marker edge once and waits until the query path reflects it (untimed catch-up of the
/// derived side), up to `limit`. Returns the observed lag and the marker's new state.
pub async fn catch_up(
    ctx: &Ctx,
    markers: [u64; 2],
    present: bool,
    limit: Duration,
) -> Result<(Duration, bool), String> {
    let (m0, m1) = (markers[0].min(markers[1]), markers[0].max(markers[1]));
    let mut w = Slot::open(&ctx.update_ep, &ctx.texts).await?;
    let mut q = Slot::open(&ctx.query_ep, &ctx.texts).await?;
    let kind = if present { UpdKind::Cut } else { UpdKind::Link };
    w.get(&ctx.texts)
        .await?
        .update(&ctx.texts, &[Upd(kind, m0, m1)])
        .await
        .map_err(|e| format!("marker: {e:?}"))?;
    let t0 = Instant::now();
    let want = !present;
    while t0.elapsed() < limit {
        if q.get(&ctx.texts)
            .await?
            .query(&ctx.texts, m0, m1)
            .await
            .ok()
            == Some(want)
        {
            return Ok((t0.elapsed(), want));
        }
        tokio::time::sleep(Duration::from_millis(2)).await;
    }
    Err(format!("derived side did not catch up within {limit:?}"))
}

/// Shared list of retired GDS generations' refresh timings (start, end), ns.
pub type RefreshLog = Arc<Mutex<Vec<(u64, u64, String)>>>;

#[cfg(test)]
mod tests {
    use super::*;
    use crate::trace::StageHeader;

    fn stage(ops: Vec<OpLine>) -> Stage {
        Stage {
            header: StageHeader {
                stage: "S".into(),
                kind: "open".into(),
                ops: ops.len(),
                batch: None,
                update_share: None,
                counts: Default::default(),
            },
            ops,
        }
    }

    fn u(k: UpdKind, s: u64, t: u64) -> OpLine {
        OpLine {
            u: Some(vec![Upd(k, s, t)]),
            ..OpLine::default()
        }
    }

    fn r(op: u32, outcome: Outcome, done: u64) -> Record {
        Record {
            op,
            outcome,
            flags: 0,
            client: 0,
            intended_ns: 0,
            sent_ns: 0,
            done_ns: done,
        }
    }

    #[test]
    fn net_change_inverts_known_edges_and_tolerates_unknown_ones() {
        let st = stage(vec![
            u(UpdKind::Link, 1, 2),
            u(UpdKind::Cut, 1, 2),
            u(UpdKind::Cut, 3, 4),
            u(UpdKind::Link, 5, 6),
            u(UpdKind::Link, 7, 8),
        ]);
        let recs = vec![
            r(0, Outcome::Ok, 1),
            r(1, Outcome::Ok, 2),
            r(2, Outcome::Ok, 3),
            r(3, Outcome::Timeout, 4),
            r(4, Outcome::Error, 5),
        ];
        let n = net_change(&st, &recs);
        assert_eq!(n.inverse, vec![Upd(UpdKind::Link, 3, 4)]);
        assert_eq!(n.tolerant, vec![(5, 6, false)]);
    }

    #[test]
    fn net_change_takes_the_start_state_from_the_trace_not_from_executed_ops() {
        // The cut was never sent; the later link then found the edge present (mismatch). The edge
        // was present at the stage start, so the rewind must restore it as present.
        let st = stage(vec![u(UpdKind::Cut, 1, 2), u(UpdKind::Link, 1, 2)]);
        let recs = vec![r(0, Outcome::NotSent, 1), r(1, Outcome::Mismatch, 2)];
        let n = net_change(&st, &recs);
        assert!(n.inverse.is_empty());
        assert_eq!(n.tolerant, vec![(1, 2, true)]);
    }

    #[test]
    fn freshness_lags_and_censoring() {
        let commits = vec![(100, true), (1_000_000_100, false), (2_000_000_100, true)];
        let probes = vec![
            (50, false),
            (5_000_100, true),
            (1_000_000_200, true),
            (1_900_000_000, true), // never saw `false` before the next commit
            (2_000_000_300, true),
        ];
        let f = freshness(&commits, &probes);
        assert_eq!(f.censored, 1);
        assert_eq!(f.lags_ms.len(), 2);
        assert!((f.lags_ms[0] - 5.0).abs() < 1e-9);
        assert!((f.lags_ms[1] - 0.0002).abs() < 1e-9);
    }
}

#[cfg(test)]
mod qos_tests {
    use super::DispatchQos;

    #[test]
    fn dispatch_qos_parses_its_two_values_only() {
        assert_eq!(DispatchQos::parse("default"), Ok(DispatchQos::Default));
        assert_eq!(
            DispatchQos::parse("user-initiated"),
            Ok(DispatchQos::UserInitiated)
        );
        assert!(DispatchQos::parse("interactive").is_err());
        for q in [DispatchQos::Default, DispatchQos::UserInitiated] {
            assert_eq!(DispatchQos::parse(q.as_str()), Ok(q));
        }
    }

    #[test]
    fn user_initiated_applies_without_privilege() {
        // On macOS the class is raised for the calling thread; elsewhere the crate is a no-op.
        std::thread::spawn(|| DispatchQos::UserInitiated.apply_to_current_thread())
            .join()
            .expect("thread")
            .expect("QoS applied");
    }
}
