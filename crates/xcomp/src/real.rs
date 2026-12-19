//! Importer of real-world graphs (protocol revision r4, `REVISION-r4.md` section 3).
//!
//! A SNAP edge list becomes a canonical dataset in eight steps:
//!
//! 1. **Parse** strictly: lines starting with `#` are comments; every other line is exactly two
//!    non-negative integers separated by whitespace. Any other line fails the import.
//! 2. **Undirect**: each line `u v` is the unordered pair {u, v}.
//! 3. **Self-loops** are dropped and counted.
//! 4. **Duplicates** (both directions, or repeated lines) are kept once and counted.
//! 5. **Subgraph** (optional, the road network): see [`induced_bfs_subgraph`].
//! 6. **Relabel**: nodes sorted by source id get dense indices 0…n−1; index `i` gets the `i`-th
//!    identifier of the same seeded draw as `xcomp gen` (uniform distinct IDs in `[1, 2^63)`).
//! 7. **Canonical files**: `nodes.csv`, `edges.csv` as for generated datasets, and `idmap.csv`
//!    (`source_id,external_id`, sorted by source id).
//! 8. **Record**: `dataset.json` with the download's identity, the counts, the rule, the seed, the
//!    importer version, the hashes and the statistics.
//!
//! The statistics are computed on [`Dataset::from_canonical`] of the written files, so they are
//! exactly those of the state the traces start from. Time O(m log m) for the sort of the edges;
//! memory O(n + m).

use std::collections::VecDeque;
use std::fmt::Write as _;

use serde::Serialize;

use crate::dataset::{Dataset, Stats, node_ids, sha256_hex};
use crate::rng::Rng;

/// Version of the import algorithm; part of every imported dataset's identity.
pub const IMPORTER_VERSION: &str = "xcomp-real-import/1";

/// What the strict parse and the undirect, self-loop and duplicate steps found.
#[derive(Clone, Debug, Default, Serialize, PartialEq, Eq)]
pub struct ParseCounts {
    /// Comment lines (starting with `#`).
    pub comment_lines: u64,
    /// Data lines (two integers each).
    pub data_lines: u64,
    /// Data lines with `u = v`, dropped.
    pub self_loops: u64,
    /// Data lines repeating an unordered pair already seen, dropped.
    pub duplicates: u64,
    /// Distinct nodes named by a data line (self-loops included).
    pub nodes: u64,
    /// Distinct unordered pairs without self-loops.
    pub edges: u64,
}

/// An undirected simple graph over dense indices, indices in ascending source-id order.
#[derive(Clone, Debug)]
pub struct SourceGraph {
    /// Source id of each dense index, ascending.
    pub source_ids: Vec<u64>,
    /// Edges `(a, b)` with `a < b`, sorted, distinct.
    pub edges: Vec<(u32, u32)>,
}

impl SourceGraph {
    /// Sorted adjacency lists. O(n + m).
    pub fn adjacency(&self) -> Vec<Vec<u32>> {
        let mut adj = vec![Vec::new(); self.source_ids.len()];
        for &(a, b) in &self.edges {
            adj[a as usize].push(b);
            adj[b as usize].push(a);
        }
        for l in &mut adj {
            l.sort_unstable();
        }
        adj
    }
}

/// The first comment line of the form `# Nodes: N Edges: M`, as `(N, M)`.
pub fn header_counts(comments: &[String]) -> Option<(u64, u64)> {
    comments.iter().find_map(|c| {
        let t: Vec<&str> = c.trim_start_matches('#').split_whitespace().collect();
        match t.as_slice() {
            ["Nodes:", n, "Edges:", m, ..] => Some((n.parse().ok()?, m.parse().ok()?)),
            _ => None,
        }
    })
}

/// Steps 1–4 on the decompressed text. Returns the comment lines, the counts and the graph.
///
/// # Errors
/// Returns the first line that is neither a comment nor exactly two non-negative integers.
pub fn parse_edge_list(text: &str) -> Result<(Vec<String>, ParseCounts, SourceGraph), String> {
    let mut counts = ParseCounts::default();
    let mut comments = Vec::new();
    let mut pairs: Vec<(u64, u64)> = Vec::new();
    let mut named: Vec<u64> = Vec::new();
    for (i, line) in text.lines().enumerate() {
        if line.starts_with('#') {
            counts.comment_lines += 1;
            comments.push(line.to_string());
            continue;
        }
        let mut it = line.split_whitespace();
        let parse = |s: Option<&str>| -> Option<u64> {
            let s = s?;
            s.bytes()
                .all(|b| b.is_ascii_digit())
                .then(|| s.parse().ok())?
        };
        let (Some(u), Some(v), None) = (parse(it.next()), parse(it.next()), it.next()) else {
            return Err(format!(
                "line {}: not two non-negative integers: {line:?}",
                i + 1
            ));
        };
        counts.data_lines += 1;
        named.push(u);
        named.push(v);
        if u == v {
            counts.self_loops += 1;
        } else {
            pairs.push((u.min(v), u.max(v)));
        }
    }
    named.sort_unstable();
    named.dedup();
    counts.nodes = named.len() as u64;
    let before = pairs.len() as u64;
    pairs.sort_unstable();
    pairs.dedup();
    counts.edges = pairs.len() as u64;
    counts.duplicates = before - counts.edges;
    if u32::try_from(named.len()).is_err() {
        return Err("too many nodes".into());
    }
    let dense = |id: u64| named.binary_search(&id).expect("named") as u32;
    let edges = pairs.iter().map(|&(u, v)| (dense(u), dense(v))).collect();
    Ok((
        comments,
        counts,
        SourceGraph {
            source_ids: named,
            edges,
        },
    ))
}

/// The subgraph rule of `REVISION-r4.md` 1.1, decision R4-1: keep every node outside the largest
/// component (S), plus the first `target − |S|` nodes of the breadth-first order of the largest
/// component from its smallest source id, neighbours visited in ascending source id; return the
/// induced subgraph and `|S|`. A BFS prefix induces a connected subgraph (every node's parent
/// precedes it), so the largest component stays one component and the small ones stay whole.
/// O(n + m).
///
/// # Errors
/// Returns an error if `target` is not below the node count or not above `|S|`, or if the largest
/// component is not unique.
pub fn induced_bfs_subgraph(
    g: &SourceGraph,
    target: usize,
) -> Result<(SourceGraph, usize), String> {
    let n = g.source_ids.len();
    if target >= n {
        return Err(format!(
            "subgraph target {target} is not below the {n} nodes"
        ));
    }
    let adj = g.adjacency();
    // Components by BFS, labelled by their smallest index (indices are ascending source ids).
    let mut comp = vec![u32::MAX; n];
    let mut sizes: Vec<(u32, usize)> = Vec::new();
    let mut queue = VecDeque::new();
    for s in 0..n as u32 {
        if comp[s as usize] != u32::MAX {
            continue;
        }
        comp[s as usize] = s;
        queue.push_back(s);
        let mut size = 0;
        while let Some(v) = queue.pop_front() {
            size += 1;
            for &w in &adj[v as usize] {
                if comp[w as usize] == u32::MAX {
                    comp[w as usize] = s;
                    queue.push_back(w);
                }
            }
        }
        sizes.push((s, size));
    }
    let max = sizes.iter().map(|c| c.1).max().unwrap_or(0);
    if sizes.iter().filter(|c| c.1 == max).count() != 1 {
        return Err("the largest component is not unique".into());
    }
    let (root, giant) = *sizes.iter().find(|c| c.1 == max).expect("max");
    let outside = n - giant;
    if target <= outside {
        return Err(format!(
            "subgraph target {target} does not exceed the {outside} nodes outside the largest component"
        ));
    }
    let mut keep: Vec<bool> = comp.iter().map(|c| *c != root).collect();
    let mut seen = vec![false; n];
    seen[root as usize] = true;
    queue.clear();
    queue.push_back(root);
    let mut kept = 0;
    'bfs: while let Some(v) = queue.pop_front() {
        keep[v as usize] = true;
        kept += 1;
        if kept == target - outside {
            break 'bfs;
        }
        for &w in &adj[v as usize] {
            if !seen[w as usize] {
                seen[w as usize] = true;
                queue.push_back(w);
            }
        }
    }
    let mut new_index = vec![u32::MAX; n];
    let mut source_ids = Vec::with_capacity(target);
    for v in 0..n {
        if keep[v] {
            new_index[v] = source_ids.len() as u32;
            source_ids.push(g.source_ids[v]);
        }
    }
    let edges = g
        .edges
        .iter()
        .filter(|(a, b)| keep[*a as usize] && keep[*b as usize])
        .map(|&(a, b)| (new_index[a as usize], new_index[b as usize]))
        .collect();
    Ok((SourceGraph { source_ids, edges }, outside))
}

/// The canonical files of an imported graph.
#[derive(Clone, Debug)]
pub struct Canonical {
    /// `nodes.csv`.
    pub nodes_csv: String,
    /// `edges.csv`.
    pub edges_csv: String,
    /// `idmap.csv`: `source_id,external_id` per line, sorted by source id.
    pub idmap_csv: String,
}

/// Steps 6–7: relabels `g` through the seeded identifier draw of `(id, n, seed)` and writes the
/// canonical files. O(m log m).
pub fn relabel(g: &SourceGraph, id: &str, seed: u64) -> Canonical {
    let n = g.source_ids.len() as u32;
    let mut rng = Rng::derive(seed, &format!("dataset:real:{id}:{n}"));
    let ext = node_ids(&mut rng, n);
    let mut idmap_csv = String::with_capacity(n as usize * 28);
    for (s, e) in g.source_ids.iter().zip(&ext) {
        let _ = writeln!(idmap_csv, "{s},{e}");
    }
    let mut sorted = ext.clone();
    sorted.sort_unstable();
    let mut nodes_csv = String::with_capacity(n as usize * 20);
    for v in &sorted {
        let _ = writeln!(nodes_csv, "{v}");
    }
    let mut edges: Vec<(u64, u64)> = g
        .edges
        .iter()
        .map(|&(a, b)| {
            let (x, y) = (ext[a as usize], ext[b as usize]);
            (x.min(y), x.max(y))
        })
        .collect();
    edges.sort_unstable();
    let mut edges_csv = String::with_capacity(edges.len() * 40);
    for (x, y) in edges {
        let _ = writeln!(edges_csv, "{x},{y}");
    }
    Canonical {
        nodes_csv,
        edges_csv,
        idmap_csv,
    }
}

/// How the published counts compare with the import (`REVISION-r4.md` section 3, checks).
#[derive(Clone, Debug, Serialize)]
pub struct PublishedCheck {
    /// Published node count.
    pub nodes: u64,
    /// Published edge count.
    pub edges: u64,
    /// `undirected` (compared with the distinct pairs) or `arcs` (compared with the data lines).
    pub edges_kind: String,
    /// Whether the node count is reproduced (before any subgraph rule).
    pub nodes_reproduced: bool,
    /// Whether the edge count is reproduced.
    pub edges_reproduced: bool,
}

/// The source of an imported dataset.
#[derive(Clone, Debug, Serialize)]
pub struct Source {
    /// Download URL.
    pub url: String,
    /// File name of the download.
    pub file: String,
    /// Size of the download in bytes.
    pub bytes: u64,
    /// SHA-256 of the download.
    pub sha256: String,
    /// Size of the decompressed text in bytes.
    pub decompressed_bytes: u64,
    /// SHA-256 of the decompressed text.
    pub decompressed_sha256: String,
    /// The comment lines of the file.
    pub comments: Vec<String>,
    /// `(nodes, edges)` of the `# Nodes: N Edges: M` comment, if any.
    pub header_counts: Option<(u64, u64)>,
}

/// The subgraph rule applied, if any.
#[derive(Clone, Debug, Serialize)]
pub struct SubgraphRule {
    /// Rule name.
    pub rule: &'static str,
    /// Node count kept.
    pub target_nodes: usize,
    /// Nodes outside the largest component, all kept.
    pub outside_largest: usize,
    /// Nodes and edges removed.
    pub removed_nodes: usize,
    /// Edges removed.
    pub removed_edges: usize,
}

/// `dataset.json` of an imported dataset.
#[derive(Clone, Debug, Serialize)]
pub struct RealRecord {
    /// Dataset id.
    pub id: String,
    /// Always `real`.
    pub topology: &'static str,
    /// Seed of the identifier draw.
    pub seed: u64,
    /// [`IMPORTER_VERSION`].
    pub importer_version: &'static str,
    /// The download.
    pub source: Source,
    /// Counts of steps 1–4.
    pub parse: ParseCounts,
    /// Published counts and whether they are reproduced.
    pub published: PublishedCheck,
    /// The subgraph rule, if any.
    pub subgraph: Option<SubgraphRule>,
    /// SHA-256 of `nodes.csv`.
    pub nodes_csv_sha256: String,
    /// SHA-256 of `edges.csv`.
    pub edges_csv_sha256: String,
    /// SHA-256 of `idmap.csv`.
    pub idmap_csv_sha256: String,
    /// Statistics of the canonical dataset.
    pub stats: Stats,
}

/// Inputs of [`import`] besides the text.
#[derive(Clone, Debug)]
pub struct ImportSpec {
    /// Dataset id.
    pub id: String,
    /// Identifier seed.
    pub seed: u64,
    /// Download URL, file name, size and SHA-256.
    pub url: String,
    /// File name.
    pub file: String,
    /// Download size.
    pub bytes: u64,
    /// Download SHA-256.
    pub sha256: String,
    /// Published nodes.
    pub published_nodes: u64,
    /// Published edges.
    pub published_edges: u64,
    /// `undirected` or `arcs`.
    pub published_kind: String,
    /// Subgraph target node count, if the rule applies.
    pub induced_nodes: Option<usize>,
}

/// Runs the whole import on the decompressed text. Returns the files and the record.
///
/// # Errors
/// Returns parse errors, an unknown `published_kind`, and subgraph rule errors.
pub fn import(text: &str, spec: &ImportSpec) -> Result<(Canonical, RealRecord), String> {
    let (comments, counts, g) = parse_edge_list(text)?;
    let edges_reproduced = match spec.published_kind.as_str() {
        "undirected" => counts.edges == spec.published_edges,
        "arcs" => counts.data_lines == spec.published_edges,
        k => return Err(format!("unknown published edge kind {k}")),
    };
    let published = PublishedCheck {
        nodes: spec.published_nodes,
        edges: spec.published_edges,
        edges_kind: spec.published_kind.clone(),
        nodes_reproduced: counts.nodes == spec.published_nodes,
        edges_reproduced,
    };
    let (g, subgraph) = match spec.induced_nodes {
        None => (g, None),
        Some(target) => {
            let (h, outside) = induced_bfs_subgraph(&g, target)?;
            let rule = SubgraphRule {
                rule: "induced-bfs-prefix (REVISION-r4.md 1.1)",
                target_nodes: target,
                outside_largest: outside,
                removed_nodes: g.source_ids.len() - h.source_ids.len(),
                removed_edges: g.edges.len() - h.edges.len(),
            };
            (h, Some(rule))
        }
    };
    let files = relabel(&g, &spec.id, spec.seed);
    let d = Dataset::from_canonical(&spec.id, spec.seed, &files.nodes_csv, &files.edges_csv)?;
    let rec = RealRecord {
        id: spec.id.clone(),
        topology: "real",
        seed: spec.seed,
        importer_version: IMPORTER_VERSION,
        source: Source {
            url: spec.url.clone(),
            file: spec.file.clone(),
            bytes: spec.bytes,
            sha256: spec.sha256.clone(),
            decompressed_bytes: text.len() as u64,
            decompressed_sha256: sha256_hex(text.as_bytes()),
            header_counts: header_counts(&comments),
            comments,
        },
        parse: counts,
        published,
        subgraph,
        nodes_csv_sha256: sha256_hex(files.nodes_csv.as_bytes()),
        edges_csv_sha256: sha256_hex(files.edges_csv.as_bytes()),
        idmap_csv_sha256: sha256_hex(files.idmap_csv.as_bytes()),
        stats: Stats::of(&d.graph),
    };
    Ok((files, rec))
}

#[cfg(test)]
mod tests {
    use super::*;

    const SAMPLE: &str = "# Directed graph: toy\n# Nodes: 7 Edges: 9\n# FromNodeId\tToNodeId\n\
        10\t11\n11\t10\n11\t12\n12\t13\n13\t13\n10\t13\n20\t21\n30\t31\n31\t30\n";

    fn spec(induced: Option<usize>) -> ImportSpec {
        ImportSpec {
            id: "toy".into(),
            seed: 7,
            url: "https://example.invalid/toy.txt.gz".into(),
            file: "toy.txt.gz".into(),
            bytes: 1,
            sha256: "00".into(),
            published_nodes: 8,
            published_edges: 6,
            published_kind: "undirected".into(),
            induced_nodes: induced,
        }
    }

    #[test]
    fn strict_parse_counts_self_loops_and_duplicates() {
        let (comments, c, g) = parse_edge_list(SAMPLE).unwrap();
        assert_eq!(comments.len(), 3);
        assert_eq!(header_counts(&comments), Some((7, 9)));
        assert_eq!(
            c,
            ParseCounts {
                comment_lines: 3,
                data_lines: 9,
                self_loops: 1,
                duplicates: 2,
                nodes: 8,
                edges: 6,
            }
        );
        assert_eq!(g.source_ids, vec![10, 11, 12, 13, 20, 21, 30, 31]);
        for bad in ["1 2 3\n", "1\n", "-1 2\n", "1 x\n", "+1 2\n", "\n"] {
            assert!(parse_edge_list(bad).is_err(), "{bad:?}");
        }
    }

    #[test]
    fn bfs_prefix_keeps_small_components_and_stays_connected() {
        // Path 0-1-2-3-4-5 (ids 1..6) and a pair 100-101 outside.
        let text = "1 2\n2 3\n3 4\n4 5\n5 6\n100 101\n";
        let (_, _, g) = parse_edge_list(text).unwrap();
        let (h, outside) = induced_bfs_subgraph(&g, 5).unwrap();
        assert_eq!(outside, 2);
        assert_eq!(h.source_ids, vec![1, 2, 3, 100, 101]);
        assert_eq!(h.edges.len(), 3);
        assert!(induced_bfs_subgraph(&g, 8).is_err());
        assert!(induced_bfs_subgraph(&g, 2).is_err());
        // BFS order follows ascending ids: from 1 in a star 1-{5,3,4}, the prefix of 3 keeps 1, 3, 4.
        let (_, _, s) = parse_edge_list("1 5\n1 3\n1 4\n9 8\n").unwrap();
        let (h, _) = induced_bfs_subgraph(&s, 5).unwrap();
        assert_eq!(h.source_ids, vec![1, 3, 4, 8, 9]);
    }

    #[test]
    fn import_is_deterministic_canonical_and_reads_back() {
        let (f, rec) = import(SAMPLE, &spec(None)).unwrap();
        let (f2, _) = import(SAMPLE, &spec(None)).unwrap();
        assert_eq!(f.edges_csv, f2.edges_csv);
        assert!(rec.published.nodes_reproduced && rec.published.edges_reproduced);
        assert_eq!(rec.stats.nodes, 8);
        assert_eq!(rec.stats.edges, 6);
        assert_eq!(rec.stats.components, 3);
        let d = Dataset::from_canonical("toy", 7, &f.nodes_csv, &f.edges_csv).unwrap();
        assert_eq!(d.edges_csv(), f.edges_csv);
        assert_eq!(d.nodes_csv(), f.nodes_csv);
        assert_eq!(f.idmap_csv.lines().count(), 8);
        let mut other = spec(None);
        other.seed = 8;
        assert_ne!(import(SAMPLE, &other).unwrap().0.edges_csv, f.edges_csv);
        let (_, sub) = import(SAMPLE, &spec(Some(6))).unwrap();
        assert_eq!(sub.stats.nodes, 6);
        assert_eq!(sub.subgraph.as_ref().unwrap().removed_nodes, 2);
    }

    #[test]
    fn from_canonical_rejects_non_canonical_files() {
        assert!(Dataset::from_canonical("x", 1, "1\n2\n", "1,2\n").is_ok());
        assert!(Dataset::from_canonical("x", 1, "2\n1\n", "1,2\n").is_err());
        assert!(Dataset::from_canonical("x", 1, "1\n2\n", "2,1\n").is_err());
        assert!(Dataset::from_canonical("x", 1, "1\n2\n3\n", "1,3\n1,2\n").is_err());
        assert!(Dataset::from_canonical("x", 1, "1\n2\n", "1,5\n").is_err());
    }
}
