//! Exact connectivity of many queries against many graph versions, offline.
//!
//! The concurrent-stage check (PLAN.md section 10.3) asks, for every query of an open-loop stage,
//! whether its endpoints are connected in two states: `S_low` (updates acknowledged before the query
//! was sent) and `S_high` (updates sent before its response arrived). Sorted by acknowledgement time,
//! the updates in `S_low` form a prefix; sorted by send time, those in `S_high` form a prefix of
//! another order. Because each writer lane is sequential and owns its edges, both orders keep each
//! edge's updates in trace order, so every prefix is a valid graph state.
//!
//! A BFS per query and state would be far too slow (a million queries on a million-node graph), so
//! this module uses the classic offline dynamic-connectivity algorithm: each edge is alive on a set
//! of time intervals; the intervals are inserted into a segment tree over time; a depth-first walk of
//! the tree unions an edge's endpoints on entering a node and rolls the unions back on leaving it,
//! with a union–find that uses union by size and no path compression (so every union can be undone).
//! At a leaf the union–find holds exactly the edges alive at that time.
//!
//! Cost: O((m₀ + U + Q) log U · log n) time and O(m₀ + U log U + n) space for m₀ initial edges,
//! U updates and Q queries. It is independent of knotrel-core's online algorithm.

use std::collections::HashMap;

use crate::graph::Edge;

/// An edge-state change in a global order.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Event {
    /// The edge.
    pub edge: Edge,
    /// `true` for a link, `false` for a cut.
    pub link: bool,
}

/// A query against the state after the first `time` events.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct TimedQuery {
    /// First endpoint (node index).
    pub a: u32,
    /// Second endpoint (node index).
    pub b: u32,
    /// Number of events applied before the query (0 = initial state).
    pub time: usize,
}

/// Rollback union–find: union by size, no path compression.
struct RollbackDsu {
    parent: Vec<u32>,
    size: Vec<u32>,
    history: Vec<u32>,
}

impl RollbackDsu {
    fn new(n: usize) -> Self {
        Self {
            parent: (0..n as u32).collect(),
            size: vec![1; n],
            history: Vec::new(),
        }
    }

    fn find(&self, mut v: u32) -> u32 {
        while self.parent[v as usize] != v {
            v = self.parent[v as usize];
        }
        v
    }

    fn union(&mut self, a: u32, b: u32) {
        let (mut x, mut y) = (self.find(a), self.find(b));
        if x == y {
            return;
        }
        if self.size[x as usize] < self.size[y as usize] {
            std::mem::swap(&mut x, &mut y);
        }
        self.parent[y as usize] = x;
        self.size[x as usize] += self.size[y as usize];
        self.history.push(y);
    }

    fn rollback(&mut self, to: usize) {
        while self.history.len() > to {
            let y = self.history.pop().expect("history");
            let x = self.parent[y as usize];
            self.size[x as usize] -= self.size[y as usize];
            self.parent[y as usize] = y;
        }
    }
}

/// An invalid event sequence: a link of a present edge or a cut of an absent edge.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct InvalidEvent {
    /// Position of the event.
    pub index: usize,
    /// The event.
    pub event: Event,
}

/// Answers `queries` on graphs with `n` nodes, starting from `initial` edges and changed by
/// `events` in order. Returns one answer per query, in query order.
///
/// # Errors
/// Returns the first invalid event (the sequence is not a valid edge history).
///
/// # Panics
/// Panics if a query's time exceeds `events.len()`.
pub fn answer(
    n: usize,
    initial: impl IntoIterator<Item = Edge>,
    events: &[Event],
    queries: &[TimedQuery],
) -> Result<Vec<bool>, InvalidEvent> {
    let points = events.len() + 1; // state 0 ..= events.len()
    let mut open: HashMap<Edge, usize> = initial.into_iter().map(|e| (e, 0)).collect();
    let mut intervals: Vec<(usize, usize, Edge)> = Vec::new();
    for (i, ev) in events.iter().enumerate() {
        match (ev.link, open.get(&ev.edge).copied()) {
            (true, None) => {
                open.insert(ev.edge, i + 1);
            }
            (false, Some(start)) => {
                open.remove(&ev.edge);
                if start <= i {
                    intervals.push((start, i + 1, ev.edge)); // alive at points start..=i
                }
            }
            _ => {
                return Err(InvalidEvent {
                    index: i,
                    event: *ev,
                });
            }
        }
    }
    for (e, start) in open {
        intervals.push((start, points, e));
    }
    // Segment tree over points [0, points).
    let size = points.next_power_of_two();
    let mut tree: Vec<Vec<Edge>> = vec![Vec::new(); 2 * size];
    for (lo, hi, e) in intervals {
        let (mut l, mut r) = (lo + size, hi + size);
        while l < r {
            if l & 1 == 1 {
                tree[l].push(e);
                l += 1;
            }
            if r & 1 == 1 {
                r -= 1;
                tree[r].push(e);
            }
            l >>= 1;
            r >>= 1;
        }
    }
    let mut at: Vec<Vec<usize>> = vec![Vec::new(); points];
    for (qi, q) in queries.iter().enumerate() {
        assert!(q.time < points, "query time beyond the last event");
        at[q.time].push(qi);
    }
    let mut out = vec![false; queries.len()];
    let mut dsu = RollbackDsu::new(n);
    // Iterative walk: (node, entered?) frames; unions on entry, rollback on exit.
    let mut stack: Vec<(usize, bool, usize)> = vec![(1, false, 0)];
    while let Some((node, entered, mark)) = stack.pop() {
        if entered {
            dsu.rollback(mark);
            continue;
        }
        let mark = dsu.history.len();
        for &(a, b) in &tree[node] {
            dsu.union(a, b);
        }
        stack.push((node, true, mark));
        if node >= size {
            let t = node - size;
            if t < points {
                for &qi in &at[t] {
                    let q = queries[qi];
                    out[qi] = dsu.find(q.a) == dsu.find(q.b);
                }
            }
        } else {
            // Skip subtrees that lie entirely beyond the last point.
            let right = 2 * node + 1;
            if right_lo(right, size) < points {
                stack.push((right, false, 0));
            }
            stack.push((2 * node, false, 0));
        }
    }
    Ok(out)
}

/// First point covered by tree node `node` in a segment tree of `size` leaves.
fn right_lo(node: usize, size: usize) -> usize {
    let depth = usize::BITS - 1 - node.leading_zeros();
    let width = size >> depth;
    (node - (1 << depth)) * width
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::graph::Graph;
    use crate::rng::Rng;

    #[test]
    fn matches_bfs_on_random_histories() {
        for seed in 0..20 {
            let mut rng = Rng::derive(seed, "offline");
            let n = 40usize;
            let mut g = Graph::new((0..n as u64).map(|i| i * 7 + 3).collect());
            for _ in 0..30 {
                let (a, b) = (rng.index(n) as u32, rng.index(n) as u32);
                g.link(a, b);
            }
            let initial: Vec<Edge> = g.edges().to_vec();
            let mut events = Vec::new();
            let mut queries = Vec::new();
            let mut expected = Vec::new();
            for _ in 0..300 {
                if rng.chance(0.5) {
                    if let Some(e) = g.random_edge(&mut rng)
                        && rng.chance(0.5)
                    {
                        g.cut(e.0, e.1);
                        events.push(Event {
                            edge: e,
                            link: false,
                        });
                    } else {
                        let (a, b) = (rng.index(n) as u32, rng.index(n) as u32);
                        if a != b && !g.has_edge(a, b) {
                            g.link(a, b);
                            events.push(Event {
                                edge: g.key(a, b),
                                link: true,
                            });
                        }
                    }
                } else {
                    let (a, b) = (rng.index(n) as u32, rng.index(n) as u32);
                    queries.push(TimedQuery {
                        a,
                        b,
                        time: events.len(),
                    });
                    expected.push(g.connected(a, b));
                }
            }
            let got = answer(n, initial, &events, &queries).unwrap();
            assert_eq!(got, expected, "seed {seed}");
        }
    }

    #[test]
    fn rejects_invalid_histories() {
        let e = (0, 1);
        let err = answer(
            2,
            [e],
            &[Event {
                edge: e,
                link: true,
            }],
            &[],
        )
        .unwrap_err();
        assert_eq!(err.index, 0);
        let err = answer(
            2,
            [],
            &[Event {
                edge: e,
                link: false,
            }],
            &[],
        )
        .unwrap_err();
        assert_eq!(err.index, 0);
    }

    #[test]
    fn queries_at_every_point_including_the_ends() {
        let events = [
            Event {
                edge: (0, 1),
                link: true,
            },
            Event {
                edge: (1, 2),
                link: true,
            },
            Event {
                edge: (0, 1),
                link: false,
            },
        ];
        let q = |time| TimedQuery { a: 0, b: 2, time };
        let got = answer(3, [], &events, &[q(0), q(1), q(2), q(3)]).unwrap();
        assert_eq!(got, vec![false, false, true, false]);
    }
}
