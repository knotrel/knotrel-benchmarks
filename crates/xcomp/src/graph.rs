//! The oracle's graph: an undirected simple graph over dense indices with adjacency lists.
//!
//! This is the plain reference structure of PLAN.md section 10.1. It shares no code with
//! knotrel-core, PostgreSQL or Neo4j. Node identities (random 63-bit IDs) live in [`Graph::ids`];
//! all algorithms work on dense indices `0..n`.
//!
//! Invariants:
//! - `adj[v]` is sorted and holds no duplicate and no `v` itself;
//! - `(u, w)` is in `edges` (at position `pos[&(u, w)]`) if and only if `w ∈ adj[u]` and
//!   `u ∈ adj[w]`, and every edge key is canonical: `ids[u] < ids[w]`.
//!
//! Costs: `link` and `cut` are O(deg) for the sorted insert/remove plus O(1) expected for the edge
//! index; `has_edge` is O(log deg); [`Graph::random_edge`] is O(1).

use std::collections::{HashMap, VecDeque};

use crate::rng::Rng;

/// A canonical edge between two node indices, ordered by node ID (`ids[0] < ids[1]`).
pub type Edge = (u32, u32);

/// An undirected simple graph with mutable edges.
#[derive(Clone, Debug)]
pub struct Graph {
    /// Node ID of each index.
    pub ids: Vec<u64>,
    /// Index of each node ID.
    pub index: HashMap<u64, u32>,
    adj: Vec<Vec<u32>>,
    edges: Vec<Edge>,
    pos: HashMap<Edge, usize>,
}

impl Graph {
    /// A graph with the given node IDs and no edges.
    ///
    /// # Panics
    /// Panics if an ID repeats or there are more than `u32::MAX` nodes.
    pub fn new(ids: Vec<u64>) -> Self {
        assert!(u32::try_from(ids.len()).is_ok(), "too many nodes");
        let mut index = HashMap::with_capacity(ids.len());
        for (i, id) in ids.iter().enumerate() {
            assert!(
                index.insert(*id, i as u32).is_none(),
                "duplicate node id {id}"
            );
        }
        let n = ids.len();
        Self {
            ids,
            index,
            adj: vec![Vec::new(); n],
            edges: Vec::new(),
            pos: HashMap::new(),
        }
    }

    /// Number of nodes.
    pub fn n(&self) -> usize {
        self.ids.len()
    }

    /// Number of edges.
    pub fn m(&self) -> usize {
        self.edges.len()
    }

    /// The canonical key of the edge between indices `a` and `b` (`a != b`).
    pub fn key(&self, a: u32, b: u32) -> Edge {
        if self.ids[a as usize] < self.ids[b as usize] {
            (a, b)
        } else {
            (b, a)
        }
    }

    /// The canonical key of the edge between node IDs `a` and `b`, if both are known.
    pub fn key_of_ids(&self, a: u64, b: u64) -> Option<Edge> {
        Some(self.key(*self.index.get(&a)?, *self.index.get(&b)?))
    }

    /// The edge as a pair of node IDs `(source, target)` with `source < target`.
    pub fn edge_ids(&self, e: Edge) -> (u64, u64) {
        (self.ids[e.0 as usize], self.ids[e.1 as usize])
    }

    /// Whether the edge between `a` and `b` is present.
    pub fn has_edge(&self, a: u32, b: u32) -> bool {
        let (x, y) = if self.adj[a as usize].len() <= self.adj[b as usize].len() {
            (a, b)
        } else {
            (b, a)
        };
        self.adj[x as usize].binary_search(&y).is_ok()
    }

    /// Adds the edge between `a` and `b`. Returns `false` (and changes nothing) for a self-loop
    /// or a present edge.
    pub fn link(&mut self, a: u32, b: u32) -> bool {
        if a == b || self.has_edge(a, b) {
            return false;
        }
        for (x, y) in [(a, b), (b, a)] {
            let list = &mut self.adj[x as usize];
            let at = list.binary_search(&y).unwrap_err();
            list.insert(at, y);
        }
        let k = self.key(a, b);
        self.pos.insert(k, self.edges.len());
        self.edges.push(k);
        true
    }

    /// Removes the edge between `a` and `b`. Returns `false` if it is absent.
    pub fn cut(&mut self, a: u32, b: u32) -> bool {
        let k = self.key(a, b);
        let Some(p) = self.pos.remove(&k) else {
            return false;
        };
        for (x, y) in [(a, b), (b, a)] {
            let list = &mut self.adj[x as usize];
            let at = list.binary_search(&y).expect("adjacency out of sync");
            list.remove(at);
        }
        let last = self.edges.pop().expect("edge list out of sync");
        if p < self.edges.len() {
            self.edges[p] = last;
            self.pos.insert(last, p);
        }
        true
    }

    /// Neighbours of `v`, sorted.
    pub fn neighbours(&self, v: u32) -> &[u32] {
        &self.adj[v as usize]
    }

    /// Degree of `v`.
    pub fn degree(&self, v: u32) -> usize {
        self.adj[v as usize].len()
    }

    /// All edges, in no particular order.
    pub fn edges(&self) -> &[Edge] {
        &self.edges
    }

    /// A uniformly chosen present edge, or `None` if there is none.
    pub fn random_edge(&self, rng: &mut Rng) -> Option<Edge> {
        (!self.edges.is_empty()).then(|| self.edges[rng.index(self.edges.len())])
    }

    /// Edges as sorted `(source, target)` ID pairs, the canonical edge list of PLAN.md section 6.
    pub fn sorted_edge_ids(&self) -> Vec<(u64, u64)> {
        let mut v: Vec<(u64, u64)> = self.edges.iter().map(|e| self.edge_ids(*e)).collect();
        v.sort_unstable();
        v
    }

    /// Component label of every node (the smallest index in its component) and the component
    /// sizes indexed by label. Union–find with path halving and union by size: O(m α(n)).
    pub fn components(&self) -> (Vec<u32>, Vec<u32>) {
        let mut dsu = Dsu::new(self.n());
        for &(a, b) in &self.edges {
            dsu.union(a, b);
        }
        let mut label = vec![u32::MAX; self.n()];
        let mut root_label = vec![u32::MAX; self.n()];
        let mut sizes = vec![0u32; self.n()];
        for v in 0..self.n() as u32 {
            let r = dsu.find(v) as usize;
            if root_label[r] == u32::MAX {
                root_label[r] = v;
            }
            label[v as usize] = root_label[r];
            sizes[root_label[r] as usize] += 1;
        }
        (label, sizes)
    }

    /// Whether `a` and `b` are connected, by a bidirectional BFS that always expands the side with
    /// fewer discovered nodes. It explores at most about twice the smaller component when the
    /// answer is negative. `budget` caps the nodes discovered; `None` is returned when it is hit.
    pub fn connected_bounded(&self, a: u32, b: u32, budget: usize) -> Option<bool> {
        if a == b {
            return Some(true);
        }
        let mut side: HashMap<u32, u8> = HashMap::new();
        side.insert(a, 0);
        side.insert(b, 1);
        let mut queues = [VecDeque::from([a]), VecDeque::from([b])];
        let mut seen = [1usize, 1usize];
        loop {
            let s = if queues[0].is_empty() || queues[1].is_empty() {
                return Some(false);
            } else if seen[0] <= seen[1] {
                0
            } else {
                1
            };
            let v = queues[s].pop_front().expect("non-empty");
            for &w in self.neighbours(v) {
                match side.get(&w) {
                    Some(&o) if o as usize != s => return Some(true),
                    Some(_) => {}
                    None => {
                        side.insert(w, s as u8);
                        queues[s].push_back(w);
                        seen[s] += 1;
                        if seen[0] + seen[1] > budget {
                            return None;
                        }
                    }
                }
            }
        }
    }

    /// Whether `a` and `b` are connected (unbounded bidirectional BFS).
    pub fn connected(&self, a: u32, b: u32) -> bool {
        self.connected_bounded(a, b, usize::MAX)
            .expect("unbounded search cannot hit its budget")
    }
}

/// Union–find over `0..n` with union by size and path halving (used for whole-state components).
#[derive(Clone, Debug)]
pub struct Dsu {
    parent: Vec<u32>,
    size: Vec<u32>,
}

impl Dsu {
    /// `n` singletons.
    pub fn new(n: usize) -> Self {
        Self {
            parent: (0..n as u32).collect(),
            size: vec![1; n],
        }
    }

    /// Representative of `v`'s set.
    pub fn find(&mut self, mut v: u32) -> u32 {
        while self.parent[v as usize] != v {
            let p = self.parent[v as usize];
            self.parent[v as usize] = self.parent[p as usize];
            v = self.parent[v as usize];
        }
        v
    }

    /// Merges the sets of `a` and `b`; returns `false` if they were already one set.
    pub fn union(&mut self, a: u32, b: u32) -> bool {
        let (mut x, mut y) = (self.find(a), self.find(b));
        if x == y {
            return false;
        }
        if self.size[x as usize] < self.size[y as usize] {
            std::mem::swap(&mut x, &mut y);
        }
        self.parent[y as usize] = x;
        self.size[x as usize] += self.size[y as usize];
        true
    }
}

/// A reusable breadth-first search over a [`Graph`] that avoids clearing O(n) arrays per run by
/// stamping visited nodes with a generation counter. One run costs O(nodes + edges reached).
#[derive(Clone, Debug)]
pub struct Bfs {
    stamp: Vec<u32>,
    dist: Vec<u32>,
    generation: u32,
    order: Vec<u32>,
}

impl Bfs {
    /// Scratch space for graphs with `n` nodes.
    pub fn new(n: usize) -> Self {
        Self {
            stamp: vec![0; n],
            dist: vec![0; n],
            generation: 0,
            order: Vec::new(),
        }
    }

    /// Runs a BFS from `src` up to depth `max_depth` (inclusive). Afterwards [`Bfs::order`] lists
    /// the reached nodes in nondecreasing distance and [`Bfs::dist`] gives their distances.
    pub fn run(&mut self, g: &Graph, src: u32, max_depth: u32) {
        self.generation = self.generation.wrapping_add(1);
        if self.generation == 0 {
            self.stamp.fill(0);
            self.generation = 1;
        }
        self.order.clear();
        self.stamp[src as usize] = self.generation;
        self.dist[src as usize] = 0;
        self.order.push(src);
        let mut head = 0;
        while head < self.order.len() {
            let v = self.order[head];
            head += 1;
            let d = self.dist[v as usize];
            if d == max_depth {
                continue;
            }
            for &w in g.neighbours(v) {
                if self.stamp[w as usize] != self.generation {
                    self.stamp[w as usize] = self.generation;
                    self.dist[w as usize] = d + 1;
                    self.order.push(w);
                }
            }
        }
    }

    /// Nodes reached by the last run, in BFS order (nondecreasing distance).
    pub fn order(&self) -> &[u32] {
        &self.order
    }

    /// Distance of a node reached by the last run.
    pub fn dist(&self, v: u32) -> u32 {
        self.dist[v as usize]
    }
}

/// Bridges of `g` by Tarjan's low-link method, iteratively (no recursion, so deep paths such as a
/// million-node ring do not overflow the stack). O(n + m).
pub fn bridges(g: &Graph) -> Vec<Edge> {
    let n = g.n();
    let mut disc = vec![u32::MAX; n];
    let mut low = vec![0u32; n];
    let mut out = Vec::new();
    let mut time = 0u32;
    // Stack frames: (node, parent, next neighbour position).
    let mut stack: Vec<(u32, u32, usize)> = Vec::new();
    for root in 0..n as u32 {
        if disc[root as usize] != u32::MAX {
            continue;
        }
        disc[root as usize] = time;
        low[root as usize] = time;
        time += 1;
        stack.push((root, u32::MAX, 0));
        while let Some(&mut (v, parent, ref mut next)) = stack.last_mut() {
            let nb = g.neighbours(v);
            if *next < nb.len() {
                let w = nb[*next];
                *next += 1;
                if w == parent {
                    continue; // simple graph: exactly one edge to the parent
                }
                if disc[w as usize] == u32::MAX {
                    disc[w as usize] = time;
                    low[w as usize] = time;
                    time += 1;
                    stack.push((w, v, 0));
                } else {
                    low[v as usize] = low[v as usize].min(disc[w as usize]);
                }
            } else {
                stack.pop();
                if parent != u32::MAX {
                    low[parent as usize] = low[parent as usize].min(low[v as usize]);
                    if low[v as usize] > disc[parent as usize] {
                        out.push(g.key(parent, v));
                    }
                }
            }
        }
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    fn path(n: u64) -> Graph {
        let mut g = Graph::new((0..n).map(|i| 100 + i).collect());
        for i in 0..n as u32 - 1 {
            assert!(g.link(i, i + 1));
        }
        g
    }

    #[test]
    fn link_cut_and_index_stay_consistent() {
        let mut g = path(5);
        assert_eq!(g.m(), 4);
        assert!(!g.link(0, 1));
        assert!(!g.link(2, 2));
        assert!(g.cut(1, 2));
        assert!(!g.cut(1, 2));
        assert_eq!(g.m(), 3);
        assert!(!g.connected(0, 4));
        assert!(g.link(0, 4));
        assert!(g.connected(1, 3));
        for &(a, b) in g.edges() {
            assert!(g.ids[a as usize] < g.ids[b as usize]);
            assert!(g.has_edge(a, b) && g.has_edge(b, a));
        }
    }

    #[test]
    fn components_and_bounded_search() {
        let mut g = path(6);
        g.cut(2, 3);
        let (label, sizes) = g.components();
        assert_eq!(label[0], label[2]);
        assert_ne!(label[2], label[3]);
        assert_eq!(sizes[label[0] as usize], 3);
        assert_eq!(g.connected_bounded(0, 5, 2), None);
        assert_eq!(g.connected_bounded(0, 5, 100), Some(false));
    }

    #[test]
    fn bridges_of_a_path_with_a_cycle() {
        // 0-1-2-0 is a triangle; 2-3 and 3-4 are bridges.
        let mut g = Graph::new(vec![10, 11, 12, 13, 14]);
        g.link(0, 1);
        g.link(1, 2);
        g.link(2, 0);
        g.link(2, 3);
        g.link(3, 4);
        let mut b = bridges(&g);
        b.sort_unstable();
        assert_eq!(b, vec![(2, 3), (3, 4)]);
    }

    #[test]
    fn bridges_iterative_on_a_long_path() {
        let g = path(200_000);
        assert_eq!(bridges(&g).len(), 199_999);
    }

    #[test]
    fn bfs_depth_limit() {
        let g = path(10);
        let mut b = Bfs::new(g.n());
        b.run(&g, 0, 4);
        assert_eq!(b.order().len(), 5);
        assert_eq!(b.dist(4), 4);
        b.run(&g, 9, u32::MAX);
        assert_eq!(b.order().len(), 10);
    }
}
