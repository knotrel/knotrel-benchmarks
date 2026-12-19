//! Traces of PLAN.md section 7: query pools by class, update cycles, the bridge sequence, open-loop
//! mixes and the G3 backlog, all generated through the oracle from the pristine dataset.
//!
//! # Format (`xcomp-trace/1`, JSON lines)
//!
//! Line 1 is a [`TraceHeader`]. Each stage follows as one [`StageHeader`] line and then exactly
//! `ops` [`OpLine`] lines. Every arm's adapter reads the same bytes, and the file's SHA-256 is
//! frozen.
//!
//! # Stage kinds and how they keep the state known
//!
//! Every stage of an observation starts from the pristine dataset. After a stage that changes the
//! graph, the load tool *rewinds* it, outside the timed interval, by applying the inverse of the net
//! change it acknowledged. So pools labelled on the pristine state stay labelled correctly, and every
//! arm starts every stage from the same state.
//!
//! - `pool` (warm-up, R1, R16): read-only queries with their expected answers. Closed-loop clients
//!   take them in order and wrap around.
//! - `cycle` (U-B1, U-B16, U-B256): K forward batches followed by their inverses in reverse order.
//!   The sequence is valid when repeated, so a time-bounded closed loop never runs out, and a full
//!   cycle returns to the pristine state.
//! - `sequence` (U-bridge, L-backlog): run once, in order, on one connection.
//! - `open` (M1–M3, MH, L-queries): operations with intended offsets in units of 1/rate
//!   (exponential inter-arrival times, so one trace serves any rate). Updates carry a writer lane;
//!   lanes are partitioned by edge, so each edge's operations stay in trace order. Query answers are
//!   checked afterwards against the states the query may have observed (section 10.3), so open
//!   stages store no expected answer.
//!
//! # Query classes
//!
//! `Q+s` (positive, distance ≤ 4), `Q+l` (positive, distance ≥ max(q75, 5)), the negative
//! sub-classes `Q-l>s` (first endpoint in the largest component), `Q-s>l` (second endpoint in it) and
//! `Q-ss` (neither), and `Q-br` (across a bridge just cut). Positive and negative pairs come from
//! pools labelled on the pristine state; every positive pair draws its own uniform source. Pools are
//! built in parallel with one random stream per pair, so the result does not depend on the number
//! of threads.

use std::collections::{BTreeMap, HashMap, HashSet, VecDeque};
use std::io::{BufRead, Write};

use serde::{Deserialize, Serialize};

use crate::dataset::{Dataset, FRAGMENT_SIZE, Topology};
use crate::graph::{Bfs, Edge, Graph, bridges};
use crate::rng::Rng;

/// Format tag of the first line.
pub const TRACE_FORMAT: &str = "xcomp-trace/1";

/// Restore rule of real-world graphs (r4): the most cuts outstanding at any point of a stage.
pub const RESTORE_BOUND: usize = 4_096;

/// Number of writer lanes in open-loop stages (PLAN.md section 8.1).
pub const LANES: u8 = 4;

/// Query classes, as written in traces and reports.
pub const CLASSES: [&str; 6] = ["Q+s", "Q+l", "Q-l>s", "Q-s>l", "Q-ss", "Q-br"];

/// Generation parameters. Defaults are the tooling defaults; the frozen values are recorded in
/// the trace header and in `FREEZE.json`.
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct TraceParams {
    /// Trace seed (independent of the dataset seed).
    pub seed: u64,
    /// Pairs per positive short pool.
    pub pool_short: usize,
    /// Pairs per positive long pool.
    pub pool_long: usize,
    /// Pairs per negative pool.
    pub pool_negative: usize,
    /// Operations per closed-loop read-only stage (warm-up, R1, R16); clients wrap around.
    pub closed_ops: usize,
    /// Forward batches per update cycle for B = 1, 16 and 256.
    pub cycle_forward: [usize; 3],
    /// Bridge sequences in stage U.
    pub bridge_sequences: usize,
    /// Operations per open-loop stage (enough for its highest rate times its duration).
    pub open_ops: usize,
    /// Changes in the G3 backlog (stage L).
    pub backlog: usize,
    /// Distance samples' sources for the long-distance threshold.
    pub threshold_sources: usize,
    /// Worker threads for pool generation (does not change the result).
    pub threads: usize,
}

impl Default for TraceParams {
    fn default() -> Self {
        Self {
            seed: 1518,
            pool_short: 16_384,
            pool_long: 8_192,
            pool_negative: 16_384,
            closed_ops: 65_536,
            cycle_forward: [4_096, 1_024, 128],
            bridge_sequences: 20,
            open_ops: 400_000,
            backlog: 100_000,
            threshold_sources: 32,
            threads: 4,
        }
    }
}

/// Identity of the dataset a trace belongs to.
#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
pub struct DatasetRef {
    /// `<topology>-<n>`.
    pub id: String,
    /// Topology name.
    pub topology: String,
    /// Nodes.
    pub n: u32,
    /// Dataset seed.
    pub seed: u64,
    /// SHA-256 of `edges.csv`.
    pub edges_csv_sha256: String,
}

/// First line of a trace.
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct TraceHeader {
    /// [`TRACE_FORMAT`].
    pub format: String,
    /// The dataset.
    pub dataset: DatasetRef,
    /// Parameters used.
    pub params: TraceParams,
    /// The long-distance threshold max(q75, 5).
    pub long_threshold: u32,
    /// Two reserved marker node IDs, absent from the dataset (G3 freshness, PLAN.md 9.3).
    pub markers: [u64; 2],
    /// Pool sizes actually generated per class (a class that cannot exist is empty).
    pub pools: BTreeMap<String, usize>,
    /// Stage names in file order.
    pub stages: Vec<String>,
}

/// Header line of one stage.
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct StageHeader {
    /// Stage name.
    pub stage: String,
    /// `pool`, `cycle`, `sequence` or `open`.
    pub kind: String,
    /// Number of operation lines that follow.
    pub ops: usize,
    /// Batch size of a `cycle` stage.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub batch: Option<usize>,
    /// Share of updates in an `open` stage (W1 0.05, W2 0.5, W3 0.9).
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub update_share: Option<f64>,
    /// Queries per class in this stage, and redistributions (`"Q-br->Q+s"` etc.).
    #[serde(default)]
    pub counts: BTreeMap<String, usize>,
}

/// One update inside an operation: `["l"|"c", source, target]` with `source < target`.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub struct Upd(pub UpdKind, pub u64, pub u64);

/// Kind of an update.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash, Serialize, Deserialize)]
pub enum UpdKind {
    /// Link an absent edge.
    #[serde(rename = "l")]
    Link,
    /// Cut a present edge.
    #[serde(rename = "c")]
    Cut,
}

impl UpdKind {
    /// The inverse update.
    pub fn inverse(self) -> Self {
        match self {
            UpdKind::Link => UpdKind::Cut,
            UpdKind::Cut => UpdKind::Link,
        }
    }
}

/// One operation line. Exactly one of `q` and `u` is present.
#[derive(Clone, Debug, Default, Serialize, Deserialize, PartialEq)]
pub struct OpLine {
    /// Intended offset in units of 1/rate (open stages).
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub t: Option<f64>,
    /// Query endpoints (node IDs).
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub q: Option<[u64; 2]>,
    /// Query class.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub c: Option<String>,
    /// Expected answer (pool and sequence stages).
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub x: Option<bool>,
    /// Updates of one unit (one batch or one single update).
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub u: Option<Vec<Upd>>,
    /// Writer lane (open stages).
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub ln: Option<u8>,
    /// Role in a sequence: `setup`, `cut`, `link`, `after-cut`, `after-link`.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub tag: Option<String>,
}

/// One stage with its operations.
#[derive(Clone, Debug)]
pub struct Stage {
    /// Header.
    pub header: StageHeader,
    /// Operations.
    pub ops: Vec<OpLine>,
}

/// A whole trace.
#[derive(Clone, Debug)]
pub struct Trace {
    /// Header.
    pub header: TraceHeader,
    /// Stages in file order.
    pub stages: Vec<Stage>,
}

impl Trace {
    /// The stage named `name`.
    pub fn stage(&self, name: &str) -> Option<&Stage> {
        self.stages.iter().find(|s| s.header.stage == name)
    }

    /// Writes the trace as JSON lines.
    pub fn write_to(&self, mut w: impl Write) -> std::io::Result<()> {
        serde_json::to_writer(&mut w, &self.header)?;
        w.write_all(b"\n")?;
        for s in &self.stages {
            serde_json::to_writer(&mut w, &s.header)?;
            w.write_all(b"\n")?;
            for op in &s.ops {
                serde_json::to_writer(&mut w, op)?;
                w.write_all(b"\n")?;
            }
        }
        w.flush()
    }

    /// Reads a trace written by [`Trace::write_to`], checking the format and stage lengths.
    pub fn read_from(r: impl BufRead) -> Result<Self, String> {
        let mut lines = r.lines();
        let mut next = || -> Result<String, String> {
            lines
                .next()
                .ok_or_else(|| "unexpected end of trace".to_string())?
                .map_err(|e| e.to_string())
        };
        let header: TraceHeader = serde_json::from_str(&next()?).map_err(|e| e.to_string())?;
        if header.format != TRACE_FORMAT {
            return Err(format!("unknown trace format {}", header.format));
        }
        let mut stages = Vec::new();
        for name in &header.stages {
            let sh: StageHeader = serde_json::from_str(&next()?).map_err(|e| e.to_string())?;
            if &sh.stage != name {
                return Err(format!("expected stage {name}, found {}", sh.stage));
            }
            let mut ops = Vec::with_capacity(sh.ops);
            for _ in 0..sh.ops {
                ops.push(serde_json::from_str(&next()?).map_err(|e| e.to_string())?);
            }
            stages.push(Stage { header: sh, ops });
        }
        Ok(Self { header, stages })
    }
}

/// The writer lane of an edge: a fixed mix of its endpoint IDs, modulo [`LANES`].
pub fn lane_of(source: u64, target: u64) -> u8 {
    let mut z = source ^ target.rotate_left(32) ^ 0x9E37_79B9_7F4A_7C15;
    z = (z ^ (z >> 33)).wrapping_mul(0xFF51_AFD7_ED55_8CCD);
    z ^= z >> 33;
    (z % u64::from(LANES)) as u8
}

// ------------------------------------------------------------------------------------- pools

/// Query pools labelled on the pristine state.
struct Pools {
    short: Vec<[u32; 2]>,
    long: Vec<[u32; 2]>,
    /// Negative pairs with their sub-class.
    negative: Vec<([u32; 2], &'static str)>,
    threshold: u32,
}

fn par_generate<T: Send>(
    count: usize,
    threads: usize,
    n: usize,
    f: impl Fn(usize, &mut Bfs) -> T + Sync,
) -> Vec<T> {
    let threads = threads.max(1).min(count.max(1));
    let chunk = count.div_ceil(threads);
    let mut parts: Vec<Vec<T>> = Vec::new();
    std::thread::scope(|scope| {
        let handles: Vec<_> = (0..threads)
            .map(|k| {
                let f = &f;
                scope.spawn(move || {
                    let mut bfs = Bfs::new(n);
                    (k * chunk..((k + 1) * chunk).min(count))
                        .map(|i| f(i, &mut bfs))
                        .collect::<Vec<T>>()
                })
            })
            .collect();
        parts = handles
            .into_iter()
            .map(|h| h.join().expect("pool worker panicked"))
            .collect();
    });
    parts.into_iter().flatten().collect()
}

fn build_pools(g: &Graph, topology: Topology, p: &TraceParams) -> Pools {
    let (label, sizes) = g.components();
    let giant_label = (0..sizes.len()).max_by_key(|i| sizes[*i]).expect("nodes") as u32;
    let giant: Vec<u32> = (0..g.n() as u32)
        .filter(|v| label[*v as usize] == giant_label)
        .collect();
    let with_edges: Vec<u32> = (0..g.n() as u32).filter(|v| g.degree(*v) > 0).collect();

    // Long-distance threshold: upper quartile of distances from uniform sources in the giant.
    let mut rng = Rng::derive(p.seed, "threshold");
    let mut bfs = Bfs::new(g.n());
    let mut samples: Vec<u32> = Vec::new();
    for _ in 0..p.threshold_sources {
        let s = giant[rng.index(giant.len())];
        bfs.run(g, s, u32::MAX);
        samples.extend(bfs.order()[1..].iter().map(|v| bfs.dist(*v)));
    }
    samples.sort_unstable();
    let q75 = samples
        .get(samples.len() * 3 / 4)
        .copied()
        .unwrap_or(u32::MAX);
    let threshold = q75.max(5);

    let seed = p.seed;
    let short = if with_edges.is_empty() {
        Vec::new()
    } else {
        par_generate(p.pool_short, p.threads, g.n(), |i, bfs| {
            let mut r = Rng::derive(seed, &format!("pool:Q+s:{i}"));
            loop {
                let s = with_edges[r.index(with_edges.len())];
                bfs.run(g, s, 4);
                let reach = &bfs.order()[1..];
                if !reach.is_empty() {
                    return [s, reach[r.index(reach.len())]];
                }
            }
        })
    };
    let max_giant_ecc = {
        // A source whose eccentricity is below the threshold is redrawn; guard against a giant
        // component in which no pair is that far apart.
        samples.last().copied().unwrap_or(0)
    };
    let long = if max_giant_ecc < threshold {
        Vec::new()
    } else {
        par_generate(p.pool_long, p.threads, g.n(), |i, bfs| {
            let mut r = Rng::derive(seed, &format!("pool:Q+l:{i}"));
            loop {
                let s = giant[r.index(giant.len())];
                bfs.run(g, s, u32::MAX);
                let order = bfs.order();
                let first_far = order.partition_point(|v| bfs.dist(*v) < threshold);
                if first_far < order.len() {
                    let far = &order[first_far..];
                    return [s, far[r.index(far.len())]];
                }
            }
        })
    };
    let negative = if sizes.iter().filter(|s| **s > 0).count() < 2 {
        Vec::new()
    } else {
        let fragmented = topology == Topology::Fragmented;
        let mut out = Vec::with_capacity(p.pool_negative);
        for i in 0..p.pool_negative {
            let mut r = Rng::derive(seed, &format!("pool:Q-:{i}"));
            loop {
                // Endpoints uniform over nodes (PLAN.md 7.1, r2). Outside `fragmented`, one endpoint
                // is in the largest component; the order is random.
                let u = if fragmented {
                    r.index(g.n()) as u32
                } else {
                    giant[r.index(giant.len())]
                };
                let v = r.index(g.n()) as u32;
                if label[u as usize] == label[v as usize] {
                    continue;
                }
                let pair = if r.chance(0.5) { [u, v] } else { [v, u] };
                let in_giant = |x: u32| label[x as usize] == giant_label;
                // In `fragmented` every component has the same size: no largest component.
                let class = match (fragmented, in_giant(pair[0]), in_giant(pair[1])) {
                    (false, true, false) => "Q-l>s",
                    (false, false, true) => "Q-s>l",
                    _ => "Q-ss",
                };
                out.push((pair, class));
                break;
            }
        }
        out
    };
    Pools {
        short,
        long,
        negative,
        threshold,
    }
}

// ------------------------------------------------------------------------------------- churn

/// The churn rules of PLAN.md section 7.3, applied to a mutable copy of the state.
struct Churn<'a> {
    topology: Topology,
    data: &'a Dataset,
    /// Ring: positions `c` of outstanding cuts of ring edge `(c, c+1 mod n)`.
    ring_cuts: Vec<u32>,
    /// Ring: most outstanding cuts (8; a batch larger than 8 raises it to the batch size, since
    /// a batch cannot cut and relink the same edge: its cuts are relinked by later batches).
    max_ring_cuts: usize,
    /// Fragmented: cut bridges and the update count by which each must be relinked.
    pending: VecDeque<(Edge, u64)>,
    updates: u64,
    /// Real (restore rule, r4): edges cut and not yet restored, with each edge's position.
    outstanding: Vec<Edge>,
    outstanding_at: HashMap<Edge, usize>,
    /// Real: [`RESTORE_BOUND`] (lowered only by tests).
    restore_bound: usize,
}

impl<'a> Churn<'a> {
    fn new(data: &'a Dataset, batch: usize) -> Self {
        Self {
            topology: data.topology,
            data,
            ring_cuts: Vec::new(),
            max_ring_cuts: batch.max(8),
            pending: VecDeque::new(),
            updates: 0,
            outstanding: Vec::new(),
            outstanding_at: HashMap::new(),
            restore_bound: RESTORE_BOUND,
        }
    }

    /// Real: removes `e` from the outstanding cuts in O(1). Returns whether it was there.
    fn restore(&mut self, e: Edge) -> bool {
        let Some(p) = self.outstanding_at.remove(&e) else {
            return false;
        };
        let last = self.outstanding.pop().expect("outstanding out of sync");
        if p < self.outstanding.len() {
            self.outstanding[p] = last;
            self.outstanding_at.insert(last, p);
        }
        true
    }

    /// The next update under the churn rule, applied to `g`. `avoid` holds edges that may not be
    /// touched (edges already in the current batch). Returns the kind and canonical edge.
    fn next(&mut self, g: &mut Graph, rng: &mut Rng, avoid: &HashSet<Edge>) -> (UpdKind, Edge) {
        self.updates += 1;
        let n = g.n() as u32;
        loop {
            let pick = match self.topology {
                Topology::SparseD4 | Topology::SparseD16 | Topology::Hub => {
                    if rng.chance(0.5) {
                        g.random_edge(rng).map(|e| (UpdKind::Cut, e))
                    } else {
                        let (a, b) = if self.topology == Topology::Hub {
                            (self.data.weighted_node(rng), self.data.weighted_node(rng))
                        } else {
                            (
                                rng.below(u64::from(n)) as u32,
                                rng.below(u64::from(n)) as u32,
                            )
                        };
                        (a != b && !g.has_edge(a, b)).then(|| (UpdKind::Link, g.key(a, b)))
                    }
                }
                Topology::Ring => {
                    let cut = match self.ring_cuts.len() {
                        0 => true,
                        k if k >= self.max_ring_cuts => false,
                        _ => rng.chance(0.5),
                    };
                    if cut {
                        let c = rng.below(u64::from(n)) as u32;
                        let e = g.key(c, (c + 1) % n);
                        g.has_edge(e.0, e.1).then_some((UpdKind::Cut, e))
                    } else {
                        let c = self.ring_cuts[rng.index(self.ring_cuts.len())];
                        Some((UpdKind::Link, g.key(c, (c + 1) % n)))
                    }
                }
                Topology::Fragmented => {
                    if let Some(&(e, due)) = self.pending.front()
                        && due <= self.updates
                        && !avoid.contains(&e)
                    {
                        Some((UpdKind::Link, e))
                    } else if rng.chance(0.5) {
                        g.random_edge(rng).map(|e| (UpdKind::Cut, e))
                    } else {
                        let base = rng.below(u64::from(n / FRAGMENT_SIZE)) as u32 * FRAGMENT_SIZE;
                        let a = base + rng.below(u64::from(FRAGMENT_SIZE)) as u32;
                        let b = base + rng.below(u64::from(FRAGMENT_SIZE)) as u32;
                        (a != b && !g.has_edge(a, b)).then(|| (UpdKind::Link, g.key(a, b)))
                    }
                }
                // Restore rule (r4, our own choice): cut a uniform present edge, or restore a
                // uniform outstanding cut; at most RESTORE_BOUND outstanding. Every state is a
                // subgraph of the real graph.
                Topology::Real => {
                    let cut = match self.outstanding.len() {
                        0 => true,
                        k if k >= self.restore_bound => false,
                        _ => rng.chance(0.5),
                    };
                    if cut {
                        g.random_edge(rng).map(|e| (UpdKind::Cut, e))
                    } else {
                        Some((
                            UpdKind::Link,
                            self.outstanding[rng.index(self.outstanding.len())],
                        ))
                    }
                }
            };
            let Some((kind, e)) = pick else { continue };
            if avoid.contains(&e) {
                continue;
            }
            self.apply(g, kind, e);
            return (kind, e);
        }
    }

    /// Applies an update chosen by [`Churn::next`] or replayed from a cycle, and keeps the
    /// topology bookkeeping (ring cuts, pending bridge relinks).
    fn apply(&mut self, g: &mut Graph, kind: UpdKind, e: Edge) {
        match kind {
            UpdKind::Link => {
                assert!(g.link(e.0, e.1), "churn linked a present edge");
                if self.topology == Topology::Real {
                    assert!(self.restore(e), "restore rule: link of an edge never cut");
                }
                self.pending.retain(|(p, _)| *p != e);
                if self.topology == Topology::Ring {
                    let n = g.n() as u32;
                    self.ring_cuts.retain(|c| g.key(*c, (*c + 1) % n) != e);
                }
            }
            UpdKind::Cut => {
                assert!(g.cut(e.0, e.1), "churn cut an absent edge");
                match self.topology {
                    Topology::Ring => {
                        let n = g.n() as u32;
                        let c = if (e.0 + 1) % n == e.1 { e.0 } else { e.1 };
                        self.ring_cuts.push(c);
                    }
                    Topology::Fragmented => {
                        // Exact: a fragment has 100 nodes, so the bounded search always finishes.
                        if g.connected_bounded(e.0, e.1, 4 * FRAGMENT_SIZE as usize) == Some(false)
                        {
                            let due = self.updates + 1 + u64::from(e.0 % 8);
                            self.pending.push_back((e, due));
                        }
                    }
                    Topology::Real => {
                        self.outstanding_at.insert(e, self.outstanding.len());
                        self.outstanding.push(e);
                    }
                    _ => {}
                }
            }
        }
    }

    /// Ring: the arc (component) of node index `v` given the outstanding cuts, or `None` with
    /// fewer than two cuts (one component).
    fn ring_arc(&self, v: u32) -> Option<usize> {
        if self.ring_cuts.len() < 2 {
            return None;
        }
        let mut cuts = self.ring_cuts.clone();
        cuts.sort_unstable();
        // Cut c separates c and c+1; node v belongs to the arc that starts after the last cut < v.
        let k = cuts.partition_point(|c| *c < v);
        Some(if k == 0 { cuts.len() - 1 } else { k - 1 })
    }
}

// ------------------------------------------------------------------------------------- stages

fn query_line(g: &Graph, pair: [u32; 2], class: &str, expect: Option<bool>) -> OpLine {
    OpLine {
        q: Some([g.ids[pair[0] as usize], g.ids[pair[1] as usize]]),
        c: Some(class.to_string()),
        x: expect,
        ..OpLine::default()
    }
}

fn upd(g: &Graph, kind: UpdKind, e: Edge) -> Upd {
    let (s, t) = g.edge_ids(e);
    Upd(kind, s, t)
}

/// Class weights of the read-only mix W0 (Q-br has no meaning without updates).
const W0: [(&str, f64); 3] = [("Q+s", 0.40), ("Q+l", 0.20), ("Q-", 0.30)];
/// Class weights of the query part of mixes W1–W3.
const WMIX: [(&str, f64); 4] = [("Q+s", 0.40), ("Q+l", 0.20), ("Q-", 0.30), ("Q-br", 0.10)];

fn pick_class(rng: &mut Rng, weights: &[(&'static str, f64)]) -> &'static str {
    let total: f64 = weights.iter().map(|w| w.1).sum();
    let mut x = rng.unit() * total;
    for (c, w) in weights {
        if x < *w {
            return c;
        }
        x -= w;
    }
    weights.last().expect("weights").0
}

fn bump(counts: &mut BTreeMap<String, usize>, key: &str) {
    *counts.entry(key.to_string()).or_default() += 1;
}

/// A query of `class` from the pristine pools; empty classes are redistributed as recorded.
fn pool_query(
    g: &Graph,
    pools: &Pools,
    rng: &mut Rng,
    class: &str,
    counts: &mut BTreeMap<String, usize>,
    label_expect: bool,
) -> OpLine {
    let class = match class {
        "Q-" if pools.negative.is_empty() => {
            bump(counts, "Q-->Q+l");
            "Q+l"
        }
        c => c,
    };
    let class = if class == "Q+l" && pools.long.is_empty() {
        bump(counts, "Q+l->Q+s");
        "Q+s"
    } else {
        class
    };
    let expect = |x: bool| label_expect.then_some(x);
    let line = match class {
        "Q+s" => query_line(
            g,
            pools.short[rng.index(pools.short.len())],
            "Q+s",
            expect(true),
        ),
        "Q+l" => query_line(
            g,
            pools.long[rng.index(pools.long.len())],
            "Q+l",
            expect(true),
        ),
        _ => {
            let (pair, sub) = pools.negative[rng.index(pools.negative.len())];
            query_line(g, pair, sub, expect(false))
        }
    };
    bump(counts, line.c.as_deref().expect("class"));
    line
}

fn pool_stage(g: &Graph, pools: &Pools, p: &TraceParams, name: &str) -> Stage {
    let mut rng = Rng::derive(p.seed, &format!("stage:{name}"));
    let mut counts = BTreeMap::new();
    let ops: Vec<OpLine> = (0..p.closed_ops)
        .map(|_| {
            let class = pick_class(&mut rng, &W0);
            pool_query(g, pools, &mut rng, class, &mut counts, true)
        })
        .collect();
    Stage {
        header: StageHeader {
            stage: name.to_string(),
            kind: "pool".into(),
            ops: ops.len(),
            batch: None,
            update_share: None,
            counts,
        },
        ops,
    }
}

fn cycle_stage(data: &Dataset, p: &TraceParams, batch: usize, forward: usize) -> Stage {
    let name = format!("U-B{batch}");
    let mut rng = Rng::derive(p.seed, &format!("stage:{name}"));
    let mut g = data.graph.clone();
    let mut churn = Churn::new(data, batch);
    let mut fwd: Vec<Vec<(UpdKind, Edge)>> = Vec::with_capacity(forward);
    for _ in 0..forward {
        let mut avoid = HashSet::new();
        let mut b = Vec::with_capacity(batch);
        for _ in 0..batch {
            let (k, e) = churn.next(&mut g, &mut rng, &avoid);
            avoid.insert(e);
            b.push((k, e));
        }
        fwd.push(b);
    }
    let mut ops: Vec<OpLine> = fwd
        .iter()
        .map(|b| OpLine {
            u: Some(b.iter().map(|(k, e)| upd(&g, *k, *e)).collect()),
            ..OpLine::default()
        })
        .collect();
    for b in fwd.iter().rev() {
        for (k, e) in b {
            churn.apply(&mut g, k.inverse(), *e);
        }
        ops.push(OpLine {
            u: Some(b.iter().map(|(k, e)| upd(&g, k.inverse(), *e)).collect()),
            ..OpLine::default()
        });
    }
    debug_assert_eq!(g.sorted_edge_ids(), data.graph.sorted_edge_ids());
    Stage {
        header: StageHeader {
            stage: name,
            kind: "cycle".into(),
            ops: ops.len(),
            batch: Some(batch),
            update_share: None,
            counts: BTreeMap::new(),
        },
        ops,
    }
}

fn bridge_stage(data: &Dataset, p: &TraceParams) -> Stage {
    let mut rng = Rng::derive(p.seed, "stage:U-bridge");
    let mut g = data.graph.clone();
    let mut ops = Vec::new();
    let mut setup = Vec::new();
    let mut br = bridges(&g);
    // A topology without bridges (the ring) gets setup cuts first, relinked at the end.
    while br.is_empty() && setup.len() < 8 {
        let e = g.random_edge(&mut rng).expect("edges");
        g.cut(e.0, e.1);
        ops.push(OpLine {
            u: Some(vec![upd(&g, UpdKind::Cut, e)]),
            tag: Some("setup".into()),
            ..OpLine::default()
        });
        setup.push(e);
        br = bridges(&g);
    }
    br.sort_unstable();
    rng.shuffle(&mut br);
    for &e in br.iter().take(p.bridge_sequences) {
        let pair = [e.0, e.1];
        ops.push(OpLine {
            u: Some(vec![upd(&g, UpdKind::Cut, e)]),
            tag: Some("cut".into()),
            ..OpLine::default()
        });
        g.cut(e.0, e.1);
        let mut q = query_line(&g, pair, "Q-br", Some(false));
        q.tag = Some("after-cut".into());
        ops.push(q);
        ops.push(OpLine {
            u: Some(vec![upd(&g, UpdKind::Link, e)]),
            tag: Some("link".into()),
            ..OpLine::default()
        });
        g.link(e.0, e.1);
        let mut q = query_line(&g, pair, "Q-br", Some(true));
        q.tag = Some("after-link".into());
        ops.push(q);
    }
    for e in setup.into_iter().rev() {
        g.link(e.0, e.1);
        ops.push(OpLine {
            u: Some(vec![upd(&g, UpdKind::Link, e)]),
            tag: Some("setup".into()),
            ..OpLine::default()
        });
    }
    Stage {
        header: StageHeader {
            stage: "U-bridge".into(),
            kind: "sequence".into(),
            ops: ops.len(),
            batch: None,
            update_share: None,
            counts: BTreeMap::new(),
        },
        ops,
    }
}

fn open_stage(
    data: &Dataset,
    pools: &Pools,
    p: &TraceParams,
    name: &str,
    update_share: f64,
    ops_count: usize,
) -> Stage {
    let mut rng = Rng::derive(p.seed, &format!("stage:{name}"));
    let mut g = data.graph.clone();
    let mut churn = Churn::new(data, 1);
    let mut recent_bridges: VecDeque<Edge> = VecDeque::new();
    // A real graph with no negative pair on the pristine state (`snap-amazon`) follows the ring
    // rule: Q- is drawn from the current state when cuts have split it.
    let mut labels =
        (data.topology == Topology::Real && pools.negative.is_empty()).then(|| Labels::new(&g));
    let mut counts = BTreeMap::new();
    let mut t = 0.0f64;
    let none = HashSet::new();
    let mut ops = Vec::with_capacity(ops_count);
    for _ in 0..ops_count {
        t += rng.exp1();
        let mut line = if rng.chance(update_share) {
            let (kind, e) = churn.next(&mut g, &mut rng, &none);
            if kind == UpdKind::Cut {
                // Q-br candidates: cuts that disconnect their endpoints (bounded search; a miss
                // only affects which pairs are labelled Q-br, never the correctness check).
                let reach = g.connected_bounded(e.0, e.1, 4_096);
                if reach == Some(false) {
                    recent_bridges.push_back(e);
                    if recent_bridges.len() > 64 {
                        recent_bridges.pop_front();
                    }
                }
                if let Some(l) = labels.as_mut() {
                    l.after_cut(reach);
                }
            } else if let Some(l) = labels.as_mut() {
                l.after_link(e);
            }
            let (s, tt) = g.edge_ids(e);
            bump(
                &mut counts,
                if kind == UpdKind::Link { "link" } else { "cut" },
            );
            OpLine {
                u: Some(vec![Upd(kind, s, tt)]),
                ln: Some(lane_of(s, tt)),
                ..OpLine::default()
            }
        } else {
            let class = pick_class(&mut rng, &WMIX);
            match class {
                "Q-br" if recent_bridges.is_empty() => {
                    bump(&mut counts, "Q-br->Q+s");
                    pool_query(&g, pools, &mut rng, "Q+s", &mut counts, false)
                }
                "Q-br" => {
                    let e = recent_bridges[rng.index(recent_bridges.len())];
                    let pair = if rng.chance(0.5) {
                        [e.0, e.1]
                    } else {
                        [e.1, e.0]
                    };
                    bump(&mut counts, "Q-br");
                    query_line(&g, pair, "Q-br", None)
                }
                "Q-" if data.topology == Topology::Ring => {
                    // The ring has negative pairs only while two or more cuts are outstanding.
                    let mut found = None;
                    if churn.ring_cuts.len() >= 2 {
                        for _ in 0..64 {
                            let u = rng.index(g.n()) as u32;
                            let v = rng.index(g.n()) as u32;
                            if churn.ring_arc(u) != churn.ring_arc(v) {
                                found = Some([u, v]);
                                break;
                            }
                        }
                    }
                    match found {
                        Some(pair) => {
                            bump(&mut counts, "Q-ss");
                            query_line(&g, pair, "Q-ss", None)
                        }
                        None => pool_query(&g, pools, &mut rng, "Q-", &mut counts, false),
                    }
                }
                "Q-" if labels.is_some() => {
                    let l = labels.as_mut().expect("checked");
                    match l.negative_pair(&g, &mut rng) {
                        Some((pair, class)) => {
                            bump(&mut counts, class);
                            query_line(&g, pair, class, None)
                        }
                        None => pool_query(&g, pools, &mut rng, "Q-", &mut counts, false),
                    }
                }
                c => pool_query(&g, pools, &mut rng, c, &mut counts, false),
            }
        };
        line.t = Some(t);
        ops.push(line);
    }
    Stage {
        header: StageHeader {
            stage: name.to_string(),
            kind: "open".into(),
            ops: ops.len(),
            batch: None,
            update_share: Some(update_share),
            counts,
        },
        ops,
    }
}

/// Component labels of an open stage's current state, recomputed lazily (real graphs whose
/// pristine state has no negative pair). A cut can split a component only if the bounded search
/// did not find its endpoints connected; a link merges two components only if their labels differ.
/// So the labels are exact whenever `dirty` is false, and a relabel costs O(n + m).
struct Labels {
    label: Vec<u32>,
    /// Number of components.
    components: usize,
    /// Label of the largest component when it is unique.
    giant: Option<u32>,
    dirty: bool,
}

impl Labels {
    /// Labels the components of `g`; O(n + m).
    fn new(g: &Graph) -> Self {
        let (label, sizes) = g.components();
        let max = sizes.iter().copied().max().unwrap_or(0);
        let mut at_max = sizes.iter().enumerate().filter(|(_, s)| **s == max);
        let first = at_max.next().map(|(i, _)| i as u32);
        Self {
            label,
            components: sizes.iter().filter(|s| **s > 0).count(),
            giant: if at_max.next().is_none() { first } else { None },
            dirty: false,
        }
    }

    fn after_cut(&mut self, reach: Option<bool>) {
        self.dirty |= reach != Some(true);
    }

    fn after_link(&mut self, e: Edge) {
        self.dirty |= self.label[e.0 as usize] != self.label[e.1 as usize];
    }

    /// Up to 64 uniform pairs over nodes until one lies in two components; its sub-class follows
    /// the largest component when it is unique (`Q-ss` otherwise). O(1) unless a relabel is due.
    fn negative_pair(&mut self, g: &Graph, rng: &mut Rng) -> Option<([u32; 2], &'static str)> {
        if self.dirty {
            *self = Self::new(g);
        }
        if self.components < 2 {
            return None;
        }
        for _ in 0..64 {
            let u = rng.index(g.n()) as u32;
            let v = rng.index(g.n()) as u32;
            let (lu, lv) = (self.label[u as usize], self.label[v as usize]);
            if lu != lv {
                let class = match (Some(lu) == self.giant, Some(lv) == self.giant) {
                    (true, false) => "Q-l>s",
                    (false, true) => "Q-s>l",
                    _ => "Q-ss",
                };
                return Some(([u, v], class));
            }
        }
        None
    }
}

fn backlog_stage(data: &Dataset, p: &TraceParams) -> Stage {
    let mut rng = Rng::derive(p.seed, "stage:L-backlog");
    let mut g = data.graph.clone();
    let mut churn = Churn::new(data, 256);
    let mut ops = Vec::new();
    let mut left = p.backlog;
    while left > 0 {
        let size = left.min(256);
        let mut avoid = HashSet::new();
        let mut b = Vec::with_capacity(size);
        for _ in 0..size {
            let (k, e) = churn.next(&mut g, &mut rng, &avoid);
            avoid.insert(e);
            b.push(upd(&g, k, e));
        }
        ops.push(OpLine {
            u: Some(b),
            ..OpLine::default()
        });
        left -= size;
    }
    Stage {
        header: StageHeader {
            stage: "L-backlog".into(),
            kind: "sequence".into(),
            ops: ops.len(),
            batch: Some(256),
            update_share: None,
            counts: BTreeMap::new(),
        },
        ops,
    }
}

/// Generates the full trace of `data` (all stages; the runner selects those of its block).
pub fn generate(data: &Dataset, edges_csv_sha256: &str, p: &TraceParams) -> Trace {
    let g = &data.graph;
    let pools = build_pools(g, data.topology, p);
    let mut stages = vec![
        pool_stage(g, &pools, p, "warmup"),
        pool_stage(g, &pools, p, "R1"),
        pool_stage(g, &pools, p, "R16"),
    ];
    for (i, b) in [1usize, 16, 256].into_iter().enumerate() {
        stages.push(cycle_stage(data, p, b, p.cycle_forward[i]));
    }
    stages.push(bridge_stage(data, p));
    for (name, share) in [("M1", 0.05), ("M2", 0.5), ("M3", 0.9), ("MH", 0.05)] {
        stages.push(open_stage(data, &pools, p, name, share, p.open_ops));
    }
    stages.push(backlog_stage(data, p));
    stages.push(open_stage(data, &pools, p, "L-queries", 0.0, p.open_ops));

    let mut mrng = Rng::derive(p.seed, "markers");
    let mut markers = [0u64; 2];
    for k in 0..2 {
        loop {
            let id = 1 + mrng.below((1u64 << 63) - 1);
            if !g.index.contains_key(&id) && id != markers[0] {
                markers[k] = id;
                break;
            }
        }
    }
    let mut pool_sizes = BTreeMap::new();
    pool_sizes.insert("Q+s".to_string(), pools.short.len());
    pool_sizes.insert("Q+l".to_string(), pools.long.len());
    for (_, c) in &pools.negative {
        *pool_sizes.entry((*c).to_string()).or_default() += 1;
    }
    Trace {
        header: TraceHeader {
            format: TRACE_FORMAT.into(),
            dataset: DatasetRef {
                id: data.id.clone(),
                topology: data.topology.name().into(),
                n: g.n() as u32,
                seed: data.seed,
                edges_csv_sha256: edges_csv_sha256.into(),
            },
            params: p.clone(),
            long_threshold: pools.threshold,
            markers,
            pools: pool_sizes,
            stages: stages.iter().map(|s| s.header.stage.clone()).collect(),
        },
        stages,
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::dataset::sha256_hex;

    fn small() -> TraceParams {
        TraceParams {
            pool_short: 200,
            pool_long: 100,
            pool_negative: 200,
            closed_ops: 500,
            cycle_forward: [50, 10, 2],
            bridge_sequences: 5,
            open_ops: 2_000,
            backlog: 600,
            threshold_sources: 8,
            threads: 3,
            ..TraceParams::default()
        }
    }

    fn apply_all(g: &mut Graph, ops: &[OpLine]) {
        for op in ops {
            for Upd(k, s, t) in op.u.iter().flatten() {
                let e = g.key_of_ids(*s, *t).expect("known nodes");
                let ok = match k {
                    UpdKind::Link => g.link(e.0, e.1),
                    UpdKind::Cut => g.cut(e.0, e.1),
                };
                assert!(ok, "invalid update {k:?} {s} {t}");
            }
        }
    }

    #[test]
    fn every_topology_yields_valid_stages() {
        for t in Topology::ALL {
            let d = Dataset::generate(t, 2_000, 4);
            let sha = sha256_hex(d.edges_csv().as_bytes());
            let tr = generate(&d, &sha, &small());
            let (label, _) = d.graph.components();
            for s in &tr.stages {
                // Validity: every update names an absent edge to link or a present edge to cut, in
                // order; cycles and sequences return to the pristine state.
                let mut g = d.graph.clone();
                apply_all(&mut g, &s.ops);
                if s.header.kind == "cycle" || s.header.stage == "U-bridge" {
                    assert_eq!(
                        g.sorted_edge_ids(),
                        d.graph.sorted_edge_ids(),
                        "{t:?} {}",
                        s.header.stage
                    );
                }
                if s.header.kind == "pool" {
                    for op in &s.ops {
                        let [a, b] = op.q.unwrap();
                        let (ia, ib) = (d.graph.index[&a], d.graph.index[&b]);
                        assert_eq!(
                            op.x,
                            Some(label[ia as usize] == label[ib as usize]),
                            "{t:?}"
                        );
                        assert_ne!(a, b);
                    }
                }
                if s.header.kind == "open" {
                    let mut last = 0.0;
                    for op in &s.ops {
                        let x = op.t.unwrap();
                        assert!(x > last);
                        last = x;
                        if let Some(u) = &op.u {
                            assert_eq!(op.ln, Some(lane_of(u[0].1, u[0].2)));
                        }
                    }
                }
            }
            assert!(
                !tr.header
                    .markers
                    .iter()
                    .any(|m| d.graph.index.contains_key(m))
            );
        }
    }

    #[test]
    fn classes_match_their_definitions() {
        let d = Dataset::generate(Topology::SparseD4, 3_000, 2);
        let tr = generate(&d, "x", &small());
        let g = &d.graph;
        let mut bfs = Bfs::new(g.n());
        for op in &tr.stage("R16").unwrap().ops {
            let [a, b] = op.q.unwrap();
            let (ia, ib) = (g.index[&a], g.index[&b]);
            bfs.run(g, ia, u32::MAX);
            let reached = bfs.order().contains(&ib);
            match op.c.as_deref().unwrap() {
                "Q+s" => assert!(reached && bfs.dist(ib) <= 4),
                "Q+l" => assert!(reached && bfs.dist(ib) >= tr.header.long_threshold.max(5)),
                _ => assert!(!reached),
            }
        }
    }

    #[test]
    fn deterministic_whatever_the_thread_count() {
        let d = Dataset::generate(Topology::Hub, 2_000, 4);
        let mut p = small();
        let mut a = Vec::new();
        generate(&d, "s", &p).write_to(&mut a).unwrap();
        p.threads = 1;
        let mut b = Vec::new();
        let mut tr = generate(&d, "s", &p);
        tr.header.params.threads = 3; // the header records the parameter, not the content
        tr.write_to(&mut b).unwrap();
        assert_eq!(a, b);
    }

    #[test]
    fn roundtrip_through_json_lines() {
        let d = Dataset::generate(Topology::Fragmented, 1_000, 4);
        let tr = generate(&d, "s", &small());
        let mut buf = Vec::new();
        tr.write_to(&mut buf).unwrap();
        let back = Trace::read_from(std::io::Cursor::new(&buf)).unwrap();
        assert_eq!(back.stages.len(), tr.stages.len());
        assert_eq!(back.stages[7].ops, tr.stages[7].ops);
    }

    #[test]
    fn ring_negative_queries_appear_only_after_cuts() {
        let d = Dataset::generate(Topology::Ring, 1_000, 4);
        let tr = generate(&d, "s", &small());
        assert_eq!(tr.header.pools.get("Q-l>s"), None);
        let r1 = tr.stage("R1").unwrap();
        assert!(r1.ops.iter().all(|o| o.x == Some(true)));
        assert!(r1.header.counts.get("Q-->Q+l").copied().unwrap_or(0) > 0);
        let m3 = tr.stage("M3").unwrap();
        assert!(m3.header.counts.get("Q-ss").copied().unwrap_or(0) > 0);
    }

    /// A real-world dataset built from a generated one's canonical files.
    fn real(t: Topology, n: u32) -> Dataset {
        let g = Dataset::generate(t, n, 4);
        Dataset::from_canonical("toy-real", 4, &g.nodes_csv(), &g.edges_csv()).unwrap()
    }

    /// Replays every stage in trace order: links only restore edges of the pristine graph that
    /// are absent, and at most `bound` are outstanding.
    fn assert_restore_rule(d: &Dataset, tr: &Trace, bound: usize) {
        let pristine: HashSet<(u64, u64)> = d.graph.sorted_edge_ids().into_iter().collect();
        for s in &tr.stages {
            let mut g = d.graph.clone();
            for op in &s.ops {
                for Upd(k, a, b) in op.u.iter().flatten() {
                    assert!(
                        pristine.contains(&(*a, *b)),
                        "{}: edge outside the real graph",
                        s.header.stage
                    );
                    let e = g.key_of_ids(*a, *b).unwrap();
                    assert!(match k {
                        UpdKind::Link => g.link(e.0, e.1),
                        UpdKind::Cut => g.cut(e.0, e.1),
                    });
                    assert!(
                        pristine.len() - g.m() <= bound.max(8),
                        "{}: too many outstanding",
                        s.header.stage
                    );
                }
            }
        }
    }

    #[test]
    fn real_graphs_follow_the_restore_rule() {
        let d = real(Topology::SparseD4, 2_000);
        let tr = generate(&d, "s", &small());
        assert_eq!(tr.header.dataset.topology, "real");
        assert_eq!(tr.header.dataset.id, "toy-real");
        assert!(tr.header.pools["Q-l>s"] + tr.header.pools["Q-s>l"] > 0);
        assert_restore_rule(&d, &tr, RESTORE_BOUND);
        for s in ["U-B1", "U-B16", "U-B256", "M3", "L-backlog"] {
            let st = tr.stage(s).unwrap();
            assert!(
                st.ops
                    .iter()
                    .any(|o| o.u.iter().flatten().any(|u| u.0 == UpdKind::Link)),
                "{s}"
            );
        }
    }

    #[test]
    fn restore_bound_forces_links() {
        let d = real(Topology::SparseD4, 1_000);
        let mut g = d.graph.clone();
        let mut churn = Churn::new(&d, 1);
        churn.restore_bound = 8;
        let mut rng = Rng::derive(1, "bound");
        let none = HashSet::new();
        let mut most = 0;
        for _ in 0..5_000 {
            churn.next(&mut g, &mut rng, &none);
            most = most.max(churn.outstanding.len());
            assert_eq!(d.graph.m() - g.m(), churn.outstanding.len());
        }
        assert_eq!(most, 8);
    }

    #[test]
    fn single_component_real_graph_draws_negatives_after_cuts() {
        let d = real(Topology::Ring, 1_000);
        let tr = generate(&d, "s", &small());
        let r1 = tr.stage("R1").unwrap();
        assert!(r1.ops.iter().all(|o| o.x == Some(true)));
        assert!(r1.header.counts.get("Q-->Q+l").copied().unwrap_or(0) > 0);
        let m3 = tr.stage("M3").unwrap();
        let dynamic: usize = ["Q-l>s", "Q-s>l", "Q-ss"]
            .iter()
            .map(|c| m3.header.counts.get(*c).copied().unwrap_or(0))
            .sum();
        assert!(dynamic > 0, "{:?}", m3.header.counts);
        // Each dynamic negative is disconnected in the trace-order state when drawn.
        let mut g = d.graph.clone();
        for op in &m3.ops {
            for Upd(k, a, b) in op.u.iter().flatten() {
                let e = g.key_of_ids(*a, *b).unwrap();
                match k {
                    UpdKind::Link => g.link(e.0, e.1),
                    UpdKind::Cut => g.cut(e.0, e.1),
                };
            }
            if let (Some([a, b]), Some(c)) = (op.q, op.c.as_deref())
                && c.starts_with("Q-")
                && c != "Q-br"
            {
                let e = (g.index[&a], g.index[&b]);
                assert!(!g.connected(e.0, e.1), "{c} {a} {b}");
            }
        }
    }
}
