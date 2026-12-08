//! Deterministic generators shared with the Python runners.
//!
//! [`SplitMix64`] and [`sparse_edges`] reproduce `run_v130q_snapshot.SplitMix64`
//! and `run_v130q_snapshot.sparse_graph` (the lifecycle probes' `Rng` and
//! `generate(Topology::Sparse, n, seed)`) bit for bit, so the probe knows the
//! base edges of a graph the runner built and its writers never toggle one.

use std::collections::HashSet;

/// SplitMix64 (Steele, Lea and Flood), the generator of every seeded choice.
#[derive(Clone, Debug)]
pub struct SplitMix64 {
    state: u64,
}

impl SplitMix64 {
    /// A generator seeded with `seed`.
    pub fn new(seed: u64) -> Self {
        Self { state: seed }
    }

    /// The next 64-bit value.
    pub fn next_u64(&mut self) -> u64 {
        self.state = self.state.wrapping_add(0x9E37_79B9_7F4A_7C15);
        let mut z = self.state;
        z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
        z ^ (z >> 31)
    }

    /// A value in `0..bound` by modulo reduction (as the Python runners do).
    /// `bound` must be positive.
    pub fn below(&mut self, bound: u64) -> u64 {
        self.next_u64() % bound
    }

    /// A uniform value in `[0, 1)` from the top 53 bits.
    pub fn unit(&mut self) -> f64 {
        (self.next_u64() >> 11) as f64 / (1u64 << 53) as f64
    }
}

/// The normalized key `(min, max)` of an undirected edge.
pub fn edge_key(a: u64, b: u64) -> (u64, u64) {
    if a < b { (a, b) } else { (b, a) }
}

/// The edge set of `generate(Topology::Sparse, n, seed)`: `2n` draws of two
/// endpoints in `0..n`, self-loops and duplicates dropped. O(n) time and
/// space.
pub fn sparse_edges(n: u64, seed: u64) -> HashSet<(u64, u64)> {
    let mut rng = SplitMix64::new(seed);
    let mut seen = HashSet::with_capacity((2 * n) as usize);
    for _ in 0..2 * n {
        let a = rng.below(n);
        let b = rng.below(n);
        if a != b {
            seen.insert(edge_key(a, b));
        }
    }
    seen
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn splitmix_matches_the_reference_sequence() {
        // First outputs of SplitMix64 seeded with 0 (reference implementation).
        let mut rng = SplitMix64::new(0);
        assert_eq!(rng.next_u64(), 0xE220_A839_7B1D_CDAF);
        assert_eq!(rng.next_u64(), 0x6E78_9E6A_A1B9_65F4);
    }

    #[test]
    fn sparse_edges_have_no_loops() {
        let edges = sparse_edges(100, 7);
        assert!(edges.iter().all(|&(a, b)| a < b && b < 100));
        assert!(edges.len() > 100);
    }
}
