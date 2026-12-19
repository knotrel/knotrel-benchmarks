//! Deterministic datasets of PLAN.md section 6: five topologies, node IDs from a seeded
//! permutation, and the statistics recorded per dataset.
//!
//! A dataset is fully determined by `(topology, n, seed)` and [`GENERATOR_VERSION`]. The canonical
//! files are `nodes.csv` (one ID per line, sorted) and `edges.csv` (`source,target` with
//! `source < target`, sorted by `(source, target)`); their SHA-256 is frozen. The trace generator
//! regenerates the dataset in memory from the same triple and checks the hash, which also gives it
//! the generation-time structure the churn rules need (Chung–Lu weights, fragment blocks).
//!
//! Real-world graphs (protocol revision r4) have no generator: `xcomp real-import`
//! ([`crate::real`]) writes their canonical files once, and [`Dataset::from_canonical`] reads them
//! back, checking both hashes. Their topology is [`Topology::Real`].

use std::collections::HashSet;
use std::fmt::Write as _;

use serde::Serialize;
use sha2::{Digest, Sha256};

use crate::graph::{Bfs, Graph, bridges};
use crate::rng::Rng;

/// Version of the generation algorithm; part of every dataset's identity.
pub const GENERATOR_VERSION: &str = "xcomp-gen/1";

/// Nodes per component of the `fragmented` topology.
pub const FRAGMENT_SIZE: u32 = 100;

/// The registered topologies.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize)]
pub enum Topology {
    /// G(n, m) with mean degree 4.
    #[serde(rename = "sparse-d4")]
    SparseD4,
    /// G(n, m) with mean degree 16.
    #[serde(rename = "sparse-d16")]
    SparseD16,
    /// The cycle C_n.
    #[serde(rename = "ring")]
    Ring,
    /// Chung–Lu power law, exponent 2.2, mean degree 8, expected degree capped at √(2m).
    #[serde(rename = "hub")]
    Hub,
    /// n/100 components of 100 nodes: a random spanning tree plus 50 extra edges each.
    #[serde(rename = "fragmented")]
    Fragmented,
    /// A real-world graph imported from a frozen download (r4); never generated.
    #[serde(rename = "real")]
    Real,
}

impl Topology {
    /// Every topology, in registration order.
    pub const ALL: [Topology; 5] = [
        Topology::SparseD4,
        Topology::SparseD16,
        Topology::Ring,
        Topology::Hub,
        Topology::Fragmented,
    ];

    /// The registered name.
    pub fn name(self) -> &'static str {
        match self {
            Topology::SparseD4 => "sparse-d4",
            Topology::SparseD16 => "sparse-d16",
            Topology::Ring => "ring",
            Topology::Hub => "hub",
            Topology::Fragmented => "fragmented",
            Topology::Real => "real",
        }
    }

    /// Parses a registered name, including `real` (which [`Dataset::generate`] refuses).
    pub fn parse(s: &str) -> Option<Self> {
        Self::ALL
            .into_iter()
            .chain([Topology::Real])
            .find(|t| t.name() == s)
    }
}

/// A generated dataset with its generation-time structure.
#[derive(Clone, Debug)]
pub struct Dataset {
    /// Dataset identifier: `<topology>-<n>` for a generated dataset, the import id otherwise.
    pub id: String,
    /// Topology.
    pub topology: Topology,
    /// Seed.
    pub seed: u64,
    /// The graph; node index `i` is the `i`-th generated node.
    pub graph: Graph,
    /// Hub only: cumulative Chung–Lu weights by node index, for weighted endpoint draws.
    pub hub_cumulative: Vec<f64>,
}

impl Dataset {
    /// Generates the dataset `(topology, n, seed)`.
    ///
    /// # Panics
    /// Panics if `n < 2`, for `fragmented` if `n` is not a multiple of [`FRAGMENT_SIZE`], and for
    /// [`Topology::Real`], which has no generator.
    pub fn generate(topology: Topology, n: u32, seed: u64) -> Self {
        assert!(n >= 2, "n must be at least 2");
        assert!(
            topology != Topology::Real,
            "a real-world graph is imported, not generated"
        );
        let mut rng = Rng::derive(seed, &format!("dataset:{}:{n}", topology.name()));
        let ids = node_ids(&mut rng, n);
        let mut g = Graph::new(ids);
        let mut hub_cumulative = Vec::new();
        match topology {
            Topology::SparseD4 | Topology::SparseD16 => {
                let m = u64::from(n) * if topology == Topology::SparseD4 { 2 } else { 8 };
                while (g.m() as u64) < m {
                    let a = rng.below(u64::from(n)) as u32;
                    let b = rng.below(u64::from(n)) as u32;
                    g.link(a, b);
                }
            }
            Topology::Ring => {
                for i in 0..n {
                    g.link(i, (i + 1) % n);
                }
            }
            Topology::Hub => {
                hub_cumulative = chung_lu_cumulative(n);
                let m = (8 * u64::from(n)) / 2;
                while (g.m() as u64) < m {
                    let a = weighted(&hub_cumulative, &mut rng);
                    let b = weighted(&hub_cumulative, &mut rng);
                    g.link(a, b);
                }
            }
            Topology::Fragmented => {
                assert!(
                    n.is_multiple_of(FRAGMENT_SIZE),
                    "fragmented needs n divisible by {FRAGMENT_SIZE}"
                );
                for c in 0..n / FRAGMENT_SIZE {
                    let base = c * FRAGMENT_SIZE;
                    for k in 1..FRAGMENT_SIZE {
                        let parent = rng.below(u64::from(k)) as u32;
                        g.link(base + k, base + parent);
                    }
                    let mut extra = 0;
                    while extra < FRAGMENT_SIZE / 2 {
                        let a = base + rng.below(u64::from(FRAGMENT_SIZE)) as u32;
                        let b = base + rng.below(u64::from(FRAGMENT_SIZE)) as u32;
                        if g.link(a, b) {
                            extra += 1;
                        }
                    }
                }
            }
            Topology::Real => unreachable!("checked above"),
        }
        Self {
            id: DatasetRecord::id_of(topology, n),
            topology,
            seed,
            graph: g,
            hub_cumulative,
        }
    }

    /// Reads a canonical dataset of [`Topology::Real`] from the text of its `nodes.csv` and
    /// `edges.csv`. Node index `i` is the `i`-th line of `nodes.csv` (sorted IDs), and edges are
    /// inserted in file order, so a trace generated from the files is a function of their bytes.
    /// O(n + m) expected time.
    ///
    /// # Errors
    /// Returns an error if a line does not parse, IDs are not strictly increasing, an edge is not
    /// `source < target` in strictly increasing order, or an edge names an unknown node.
    pub fn from_canonical(
        id: &str,
        seed: u64,
        nodes_csv: &str,
        edges_csv: &str,
    ) -> Result<Self, String> {
        let mut ids = Vec::new();
        for (i, line) in nodes_csv.lines().enumerate() {
            let v: u64 = line
                .parse()
                .map_err(|_| format!("nodes.csv line {}: {line:?}", i + 1))?;
            if ids.last().is_some_and(|p| *p >= v) {
                return Err(format!(
                    "nodes.csv line {}: IDs not strictly increasing",
                    i + 1
                ));
            }
            ids.push(v);
        }
        if ids.len() < 2 {
            return Err("nodes.csv: fewer than two nodes".into());
        }
        let mut g = Graph::new(ids);
        let mut prev = (0u64, 0u64);
        for (i, line) in edges_csv.lines().enumerate() {
            let bad = || format!("edges.csv line {}: {line:?}", i + 1);
            let (a, b) = line.split_once(',').ok_or_else(bad)?;
            let e: (u64, u64) = (a.parse().map_err(|_| bad())?, b.parse().map_err(|_| bad())?);
            if e.0 >= e.1 || (i > 0 && e <= prev) {
                return Err(format!("edges.csv line {}: not canonical", i + 1));
            }
            prev = e;
            let k = g.key_of_ids(e.0, e.1).ok_or_else(bad)?;
            g.link(k.0, k.1);
        }
        Ok(Self {
            id: id.to_string(),
            topology: Topology::Real,
            seed,
            graph: g,
            hub_cumulative: Vec::new(),
        })
    }

    /// The fragment (block) of node index `v` in the `fragmented` topology.
    pub fn block_of(v: u32) -> u32 {
        v / FRAGMENT_SIZE
    }

    /// A node index drawn with the Chung–Lu weights (hub only).
    pub fn weighted_node(&self, rng: &mut Rng) -> u32 {
        weighted(&self.hub_cumulative, rng)
    }

    /// `nodes.csv`: one node ID per line, sorted.
    pub fn nodes_csv(&self) -> String {
        let mut ids = self.graph.ids.clone();
        ids.sort_unstable();
        let mut s = String::with_capacity(ids.len() * 20);
        for id in ids {
            let _ = writeln!(s, "{id}");
        }
        s
    }

    /// `edges.csv`: `source,target` per line, `source < target`, sorted.
    pub fn edges_csv(&self) -> String {
        let edges = self.graph.sorted_edge_ids();
        let mut s = String::with_capacity(edges.len() * 40);
        for (a, b) in edges {
            let _ = writeln!(s, "{a},{b}");
        }
        s
    }
}

/// `n` distinct node IDs uniform in `[1, 2^63)`, in generation order (not sorted, not sequential).
/// The importer of real-world graphs uses the same draw ([`crate::real`]).
pub(crate) fn node_ids(rng: &mut Rng, n: u32) -> Vec<u64> {
    let mut seen = HashSet::with_capacity(n as usize);
    let mut ids = Vec::with_capacity(n as usize);
    while ids.len() < n as usize {
        let id = 1 + rng.below((1u64 << 63) - 1);
        if seen.insert(id) {
            ids.push(id);
        }
    }
    ids
}

/// Cumulative Chung–Lu weights: w_i ∝ (i+1)^(−1/(γ−1)), γ = 2.2, scaled to mean degree 8 and
/// capped at √(2m).
fn chung_lu_cumulative(n: u32) -> Vec<f64> {
    let gamma = 2.2f64;
    let mean = 8.0f64;
    let raw: Vec<f64> = (0..n)
        .map(|i| f64::from(i + 1).powf(-1.0 / (gamma - 1.0)))
        .collect();
    let scale = mean * f64::from(n) / raw.iter().sum::<f64>();
    let m = mean * f64::from(n) / 2.0;
    let cap = (2.0 * m).sqrt();
    let mut total = 0.0;
    raw.iter()
        .map(|w| {
            total += (w * scale).min(cap);
            total
        })
        .collect()
}

/// A node index drawn proportionally to the weights behind `cumulative`.
fn weighted(cumulative: &[f64], rng: &mut Rng) -> u32 {
    let total = *cumulative.last().expect("weights");
    let x = rng.unit() * total;
    cumulative
        .partition_point(|&c| c <= x)
        .min(cumulative.len() - 1) as u32
}

/// Statistics recorded per dataset and recomputed on final states (PLAN.md sections 6 and 7.3).
#[derive(Clone, Debug, Serialize)]
pub struct Stats {
    /// Nodes.
    pub nodes: usize,
    /// Edges.
    pub edges: usize,
    /// Number of connected components.
    pub components: usize,
    /// Size of the largest component.
    pub largest_component: u32,
    /// Component sizes as `[size, count]`, largest first.
    pub component_size_histogram: Vec<[u64; 2]>,
    /// Minimum degree.
    pub degree_min: usize,
    /// Median degree.
    pub degree_p50: usize,
    /// 99th percentile degree.
    pub degree_p99: usize,
    /// Maximum degree.
    pub degree_max: usize,
    /// Degree histogram over log2 buckets: `[lower bound, count]`; bucket 0 holds degree 0,
    /// bucket `[2^k, 2^(k+1))` otherwise.
    pub degree_log2_buckets: Vec<[u64; 2]>,
    /// Number of bridges (Tarjan).
    pub bridges: usize,
    /// Lower bound of the largest component's diameter by double-sweep BFS.
    pub diameter_lower_bound: u32,
}

impl Stats {
    /// Computes the statistics of `g`. O(n + m) plus two BFS runs.
    pub fn of(g: &Graph) -> Self {
        let (label, sizes) = g.components();
        let mut comp_sizes: Vec<u32> = sizes.iter().copied().filter(|s| *s > 0).collect();
        comp_sizes.sort_unstable_by(|a, b| b.cmp(a));
        let mut hist: Vec<[u64; 2]> = Vec::new();
        for s in &comp_sizes {
            match hist.last_mut() {
                Some(h) if h[0] == u64::from(*s) => h[1] += 1,
                _ => hist.push([u64::from(*s), 1]),
            }
        }
        let mut degrees: Vec<usize> = (0..g.n() as u32).map(|v| g.degree(v)).collect();
        degrees.sort_unstable();
        let q = |p: f64| degrees[((p * degrees.len() as f64) as usize).min(degrees.len() - 1)];
        let mut buckets: Vec<[u64; 2]> = Vec::new();
        for &d in &degrees {
            let lo = if d == 0 {
                0
            } else {
                1u64 << (usize::BITS - 1 - d.leading_zeros())
            };
            match buckets.last_mut() {
                Some(b) if b[0] == lo => b[1] += 1,
                _ => buckets.push([lo, 1]),
            }
        }
        // Double sweep from a node of the largest component.
        let largest_label = (0..sizes.len()).max_by_key(|i| sizes[*i]).unwrap_or(0) as u32;
        let start = label.iter().position(|l| *l == largest_label).unwrap_or(0) as u32;
        let mut bfs = Bfs::new(g.n());
        bfs.run(g, start, u32::MAX);
        let far = *bfs.order().last().expect("start reached");
        bfs.run(g, far, u32::MAX);
        let ecc = bfs.dist(*bfs.order().last().expect("far reached"));
        Self {
            nodes: g.n(),
            edges: g.m(),
            components: comp_sizes.len(),
            largest_component: comp_sizes.first().copied().unwrap_or(0),
            component_size_histogram: hist,
            degree_min: degrees[0],
            degree_p50: q(0.5),
            degree_p99: q(0.99),
            degree_max: *degrees.last().expect("nodes"),
            degree_log2_buckets: buckets,
            bridges: bridges(g).len(),
            diameter_lower_bound: ecc,
        }
    }
}

/// Lowercase hex SHA-256 of `data`.
pub fn sha256_hex(data: &[u8]) -> String {
    let digest = Sha256::digest(data);
    let mut s = String::with_capacity(64);
    for b in digest {
        let _ = write!(s, "{b:02x}");
    }
    s
}

/// The dataset record `datasets/<id>.json` (PLAN.md section 6).
#[derive(Clone, Debug, Serialize)]
pub struct DatasetRecord {
    /// `<topology>-<n>`.
    pub id: String,
    /// Topology name.
    pub topology: &'static str,
    /// Seed.
    pub seed: u64,
    /// Generator version.
    pub generator_version: &'static str,
    /// SHA-256 of `nodes.csv`.
    pub nodes_csv_sha256: String,
    /// SHA-256 of `edges.csv`.
    pub edges_csv_sha256: String,
    /// Statistics.
    pub stats: Stats,
}

impl DatasetRecord {
    /// The identifier of dataset `(topology, n)`.
    pub fn id_of(topology: Topology, n: u32) -> String {
        format!("{}-{n}", topology.name())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn sizes_and_shape_per_topology() {
        for t in Topology::ALL {
            let d = Dataset::generate(t, 1000, 5);
            let g = &d.graph;
            assert_eq!(g.n(), 1000, "{t:?}");
            let expected_m = match t {
                Topology::SparseD4 => 2000,
                Topology::SparseD16 => 8000,
                Topology::Ring => 1000,
                Topology::Hub => 4000,
                Topology::Fragmented => 10 * 149,
                Topology::Real => unreachable!("not in Topology::ALL"),
            };
            assert_eq!(g.m(), expected_m, "{t:?}");
            let st = Stats::of(g);
            match t {
                Topology::Ring => {
                    assert_eq!(st.components, 1);
                    assert_eq!(st.bridges, 0);
                    assert_eq!(st.diameter_lower_bound, 500);
                }
                Topology::Fragmented => {
                    assert_eq!(st.components, 10);
                    assert_eq!(st.largest_component, 100);
                }
                Topology::SparseD16 => assert_eq!(st.components, 1),
                _ => {}
            }
        }
    }

    #[test]
    fn deterministic_and_seed_dependent() {
        let a = Dataset::generate(Topology::Hub, 2000, 9);
        let b = Dataset::generate(Topology::Hub, 2000, 9);
        let c = Dataset::generate(Topology::Hub, 2000, 10);
        assert_eq!(a.edges_csv(), b.edges_csv());
        assert_ne!(a.edges_csv(), c.edges_csv());
    }

    #[test]
    fn hub_has_skewed_degrees() {
        let d = Dataset::generate(Topology::Hub, 10_000, 1);
        let st = Stats::of(&d.graph);
        assert!(st.degree_max > 20 * st.degree_p50, "{st:?}");
        assert!(st.degree_max as f64 <= 4.0 * (8.0f64 * 10_000.0).sqrt());
    }

    #[test]
    fn csv_is_canonical() {
        let d = Dataset::generate(Topology::SparseD4, 500, 3);
        let mut prev = (0u64, 0u64);
        for line in d.edges_csv().lines() {
            let (a, b) = line.split_once(',').unwrap();
            let e = (a.parse::<u64>().unwrap(), b.parse::<u64>().unwrap());
            assert!(e.0 < e.1 && e > prev && e.1 < (1 << 63));
            prev = e;
        }
    }
}
