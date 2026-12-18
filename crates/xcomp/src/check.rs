//! Oracle checks of recorded stages (PLAN.md section 10), run after the observation, outside every
//! timed interval.
//!
//! - **State-aligned stages** (`pool`, `sequence`): each answer is compared with the expected
//!   answer in the trace. In a sequence, answers after a failed or timed-out update are not
//!   checked (the state is no longer known) and are counted as `unchecked`.
//! - **Open stages**: each answer is compared with the answers in `S_low` and `S_high`
//!   ([`crate::offline`]). Equal answers make the query checkable (`correct` or `wrong`); different
//!   answers make it `ambiguous`. With a freshness lag (G3, section 10.4), a checkable answer that
//!   differs from the current state but equals the state `lag` earlier is `stale`.
//! - **Final state**: the expected edge set after the last stage, with the edges whose last update
//!   had an unknown outcome as wildcards, against the product's export (or, for Knotrel, a sample of
//!   connectivity answers).

use std::collections::{BTreeMap, HashMap, HashSet};

use serde::Serialize;

use crate::graph::{Dsu, Edge, Graph};
use crate::offline::{self, Event, TimedQuery};
use crate::record::{Outcome, Record};
use crate::rng::Rng;
use crate::trace::{Stage, Upd, UpdKind};

/// Answer counts of one query class.
#[derive(Clone, Debug, Default, Serialize, PartialEq, Eq)]
pub struct ClassCheck {
    /// Successful queries.
    pub answered: u64,
    /// Answers equal to the expected (or only possible) answer.
    pub correct: u64,
    /// Answers that match no state the query could have observed.
    pub wrong: u64,
    /// Open stages: `S_low` and `S_high` disagree, so either answer is acceptable.
    pub ambiguous: u64,
    /// G3: answers equal to the state `lag` earlier but not to the current state.
    pub stale: u64,
    /// Sequences: answers after an update with an unknown outcome.
    pub unchecked: u64,
}

/// Outcome counts of the updates of a stage.
#[derive(Clone, Debug, Default, Serialize, PartialEq, Eq)]
pub struct UpdateCheck {
    /// Requests (units: one batch or one single update) per outcome name.
    pub outcomes: BTreeMap<String, u64>,
    /// Units retried once after a transient error.
    pub retried: u64,
}

/// The check of one stage.
#[derive(Clone, Debug, Default, Serialize)]
pub struct StageCheck {
    /// Stage name.
    pub stage: String,
    /// Stage kind.
    pub kind: String,
    /// Per query class.
    pub classes: BTreeMap<String, ClassCheck>,
    /// Updates.
    pub updates: UpdateCheck,
    /// Query requests per outcome name.
    pub query_outcomes: BTreeMap<String, u64>,
    /// A recorded update history that is not a valid edge history (a load tool fault).
    pub invalid_history: Option<String>,
    /// Records that name an operation outside the stage.
    pub bad_records: u64,
    /// Whether any answer is wrong, any counter mismatched or the history is invalid.
    pub not_equivalent: bool,
}

fn updates_of(op: &crate::trace::OpLine) -> &[Upd] {
    op.u.as_deref().unwrap_or(&[])
}

fn edge_of(g: &Graph, u: &Upd) -> Result<Edge, String> {
    g.key_of_ids(u.1, u.2)
        .ok_or_else(|| format!("update names an unknown node: {} {}", u.1, u.2))
}

/// Checks a `pool`, `cycle` or `sequence` stage against the expected answers of its trace.
pub fn check_aligned(stage: &Stage, records: &[Record]) -> StageCheck {
    let mut out = StageCheck {
        stage: stage.header.stage.clone(),
        kind: stage.header.kind.clone(),
        ..StageCheck::default()
    };
    // Sequences are run in order on one connection; records are in completion order.
    let mut state_known = true;
    for r in records {
        let Some(op) = stage.ops.get(r.op as usize) else {
            out.bad_records += 1;
            continue;
        };
        if op.u.is_some() {
            *out.updates
                .outcomes
                .entry(r.outcome.name().into())
                .or_default() += 1;
            out.updates.retried += u64::from(r.flags & crate::record::FLAG_RETRIED != 0);
            if r.outcome != Outcome::Ok {
                state_known = false;
            }
            if r.outcome == Outcome::Mismatch {
                out.not_equivalent = true;
            }
            continue;
        }
        *out.query_outcomes
            .entry(r.outcome.name().into())
            .or_default() += 1;
        let class = op.c.clone().unwrap_or_default();
        let cc = out.classes.entry(class).or_default();
        let Some(answer) = r.answer().filter(|_| r.outcome == Outcome::Ok) else {
            continue;
        };
        cc.answered += 1;
        match op.x {
            Some(_) if !state_known => cc.unchecked += 1,
            Some(x) if x == answer => cc.correct += 1,
            Some(_) => {
                cc.wrong += 1;
                out.not_equivalent = true;
            }
            None => cc.unchecked += 1,
        }
    }
    out
}

/// Checks an `open` stage that started from `pristine`. `lag_ns` enables the G3 freshness policy.
pub fn check_open(
    pristine: &Graph,
    stage: &Stage,
    records: &[Record],
    lag_ns: Option<u64>,
) -> StageCheck {
    check_open_with(pristine, &[], stage, records, lag_ns)
}

/// As [`check_open`], with the updates of earlier `history` stages of the same observation (same
/// time base, e.g. stage L's backlog before its queries) applied in both orders. Only `stage`'s
/// queries are checked; the history stages' update outcomes are counted with `stage`'s.
pub fn check_open_with(
    pristine: &Graph,
    history: &[(&Stage, &[Record])],
    stage: &Stage,
    records: &[Record],
    lag_ns: Option<u64>,
) -> StageCheck {
    let mut out = StageCheck {
        stage: stage.header.stage.clone(),
        kind: stage.header.kind.clone(),
        ..StageCheck::default()
    };
    // Updates: acknowledged ones go to both orders; uncertain ones only to the send order.
    let mut acked: Vec<(u64, u32, Event)> = Vec::new(); // (done, op, event)
    let mut sent: Vec<(u64, u32, Event)> = Vec::new(); // (sent, op, event)
    let mut queries: Vec<(&Record, &crate::trace::OpLine)> = Vec::new();
    let main = (stage, records);
    let all = history.iter().copied().chain(std::iter::once(main));
    for (st, r) in all.flat_map(|(st, recs)| recs.iter().map(move |r| (st, r))) {
        let is_main = std::ptr::eq(st, stage);
        let Some(op) = st.ops.get(r.op as usize) else {
            out.bad_records += 1;
            continue;
        };
        if op.u.is_none() {
            if !is_main {
                continue;
            }
            *out.query_outcomes
                .entry(r.outcome.name().into())
                .or_default() += 1;
            queries.push((r, op));
            continue;
        }
        *out.updates
            .outcomes
            .entry(r.outcome.name().into())
            .or_default() += 1;
        out.updates.retried += u64::from(r.flags & crate::record::FLAG_RETRIED != 0);
        if r.outcome == Outcome::Mismatch {
            out.not_equivalent = true;
        }
        if r.outcome != Outcome::Ok && !r.outcome.uncertain() {
            continue;
        }
        for u in updates_of(op) {
            let edge = match edge_of(pristine, u) {
                Ok(e) => e,
                Err(e) => {
                    out.invalid_history = Some(e);
                    out.not_equivalent = true;
                    return out;
                }
            };
            let ev = Event {
                edge,
                link: u.0 == UpdKind::Link,
            };
            if r.outcome == Outcome::Ok {
                acked.push((r.done_ns, r.op, ev));
            }
            sent.push((r.sent_ns, r.op, ev));
        }
    }
    acked.sort_unstable_by_key(|x| (x.0, x.1));
    sent.sort_unstable_by_key(|x| (x.0, x.1));
    let acked_times: Vec<u64> = acked.iter().map(|x| x.0).collect();
    let sent_times: Vec<u64> = sent.iter().map(|x| x.0).collect();
    let answered: Vec<(&Record, &crate::trace::OpLine, bool)> = queries
        .iter()
        .filter_map(|(r, op)| {
            (r.outcome == Outcome::Ok)
                .then(|| r.answer())
                .flatten()
                .map(|a| (*r, *op, a))
        })
        .collect();
    let mut low_q = Vec::with_capacity(answered.len() * 2);
    let mut high_q = Vec::with_capacity(answered.len());
    // Per answered query: index of its S_low query in `low_q`, then the range of its older states
    // within the lag (G3): every acknowledged prefix from the one at `sent - lag` up to S_low.
    let mut slots: Vec<(usize, std::ops::Range<usize>)> = Vec::with_capacity(answered.len());
    for (r, op, _) in &answered {
        let [a, b] = op.q.expect("query");
        let (Some(&ia), Some(&ib)) = (pristine.index.get(&a), pristine.index.get(&b)) else {
            out.invalid_history = Some(format!("query names an unknown node: {a} {b}"));
            out.not_equivalent = true;
            return out;
        };
        let p_low = acked_times.partition_point(|t| *t < r.sent_ns);
        let at = low_q.len();
        low_q.push(TimedQuery {
            a: ia,
            b: ib,
            time: p_low,
        });
        let older = low_q.len();
        if let Some(lag) = lag_ns {
            let since = r.sent_ns.saturating_sub(lag);
            let p_lag = acked_times.partition_point(|t| *t < since);
            for time in p_lag..p_low {
                low_q.push(TimedQuery { a: ia, b: ib, time });
            }
        }
        slots.push((at, older..low_q.len()));
        high_q.push(TimedQuery {
            a: ia,
            b: ib,
            time: sent_times.partition_point(|t| *t < r.done_ns),
        });
    }
    let initial: Vec<Edge> = pristine.edges().to_vec();
    let ev_low: Vec<Event> = acked.iter().map(|x| x.2).collect();
    let ev_high: Vec<Event> = sent.iter().map(|x| x.2).collect();
    let low = match offline::answer(pristine.n(), initial.iter().copied(), &ev_low, &low_q) {
        Ok(v) => v,
        Err(e) => {
            out.invalid_history = Some(format!("acknowledged order: {e:?}"));
            out.not_equivalent = true;
            return out;
        }
    };
    let high = match offline::answer(pristine.n(), initial, &ev_high, &high_q) {
        Ok(v) => v,
        Err(e) => {
            out.invalid_history = Some(format!("send order: {e:?}"));
            out.not_equivalent = true;
            return out;
        }
    };
    for (i, (_, op, answer)) in answered.iter().enumerate() {
        let cc = out
            .classes
            .entry(op.c.clone().unwrap_or_default())
            .or_default();
        cc.answered += 1;
        let (at, older) = slots[i].clone();
        let (lo, hi) = (low[at], high[i]);
        if lo != hi {
            cc.ambiguous += 1;
        } else if *answer == hi {
            cc.correct += 1;
        } else if low[older].contains(answer) {
            cc.stale += 1;
        } else {
            cc.wrong += 1;
            out.not_equivalent = true;
        }
    }
    out
}

/// Expected final state after `stage` started from `pristine`: the edge set and the edges whose
/// state is unknown (an update with an uncertain outcome).
pub fn expected_final(
    pristine: &Graph,
    stage: &Stage,
    records: &[Record],
) -> Result<(Graph, HashSet<Edge>), String> {
    let mut g = pristine.clone();
    let mut uncertain = HashSet::new();
    let mut ok: Vec<&Record> = records
        .iter()
        .filter(|r| stage.ops.get(r.op as usize).is_some_and(|o| o.u.is_some()))
        .collect();
    ok.sort_unstable_by_key(|r| (r.done_ns, r.op));
    for r in ok {
        let op = &stage.ops[r.op as usize];
        for u in updates_of(op) {
            let e = edge_of(pristine, u)?;
            if r.outcome.uncertain() {
                uncertain.insert(e);
            } else if r.outcome == Outcome::Ok {
                let done = match u.0 {
                    UpdKind::Link => g.link(e.0, e.1),
                    UpdKind::Cut => g.cut(e.0, e.1),
                };
                if !done {
                    return Err(format!("invalid acknowledged update {u:?}"));
                }
            }
        }
    }
    Ok((g, uncertain))
}

/// Comparison of an exported edge set with the expected final state.
#[derive(Clone, Debug, Default, Serialize)]
pub struct FinalCheck {
    /// Expected edges.
    pub expected_edges: u64,
    /// Exported edges (or the product's reported edge count).
    pub exported_edges: u64,
    /// Edges with an unknown expected state.
    pub wildcard_edges: u64,
    /// Expected but missing (outside wildcards).
    pub missing: u64,
    /// Present but not expected (outside wildcards).
    pub unexpected: u64,
    /// Sampled pairs checked (Knotrel).
    pub sample_checked: u64,
    /// Sampled pairs whose expected answer depends on wildcard edges.
    pub sample_ambiguous: u64,
    /// Sampled answers that differ from the expected answer.
    pub sample_wrong: u64,
    /// Lines of the export that name unknown nodes or are malformed.
    pub bad_lines: u64,
    /// Whether the final state differs from the expected one.
    pub not_equivalent: bool,
}

/// Compares an exported edge list (`source,target` lines, any order) with the expectation.
pub fn check_final_edges(expected: &Graph, wildcards: &HashSet<Edge>, export: &str) -> FinalCheck {
    let mut out = FinalCheck {
        expected_edges: expected.m() as u64,
        wildcard_edges: wildcards.len() as u64,
        ..FinalCheck::default()
    };
    let mut seen: HashSet<Edge> = HashSet::with_capacity(expected.m());
    for line in export.lines().filter(|l| !l.trim().is_empty()) {
        let parsed = line
            .split_once(',')
            .and_then(|(a, b)| Some((a.trim().parse::<u64>().ok()?, b.trim().parse::<u64>().ok()?)))
            .and_then(|(a, b)| expected.key_of_ids(a, b));
        let Some(e) = parsed else {
            out.bad_lines += 1;
            continue;
        };
        out.exported_edges += 1;
        if !seen.insert(e) {
            out.unexpected += 1; // duplicate
            continue;
        }
        if !expected.has_edge(e.0, e.1) && !wildcards.contains(&e) {
            out.unexpected += 1;
        }
    }
    for &e in expected.edges() {
        if !seen.contains(&e) && !wildcards.contains(&e) {
            out.missing += 1;
        }
    }
    out.not_equivalent = out.missing + out.unexpected + out.bad_lines > 0;
    out
}

/// The deterministic sample of node-ID pairs for a Knotrel final check (PLAN.md section 10.2).
pub fn final_sample(g: &Graph, seed: u64, count: usize) -> Vec<[u64; 2]> {
    let mut rng = Rng::derive(seed, "final-sample");
    (0..count)
        .map(|_| {
            loop {
                let a = rng.index(g.n());
                let b = rng.index(g.n());
                if a != b {
                    break [g.ids[a], g.ids[b]];
                }
            }
        })
        .collect()
}

/// Checks sampled connectivity answers `(a, b, answer)` and the reported edge count against the
/// expectation. A pair is ambiguous if its answer differs between "every wildcard edge present" and
/// "every wildcard edge absent".
pub fn check_final_sample(
    expected: &Graph,
    wildcards: &HashSet<Edge>,
    answers: &[(u64, u64, bool)],
    reported_edges: Option<u64>,
) -> FinalCheck {
    let mut out = FinalCheck {
        expected_edges: expected.m() as u64,
        wildcard_edges: wildcards.len() as u64,
        exported_edges: reported_edges.unwrap_or(0),
        ..FinalCheck::default()
    };
    let mut without = Dsu::new(expected.n());
    for &(a, b) in expected.edges() {
        if !wildcards.contains(&(a, b)) {
            without.union(a, b);
        }
    }
    let mut with = without.clone();
    for &(a, b) in wildcards {
        with.union(a, b);
    }
    for &(a, b, ans) in answers {
        let (Some(&ia), Some(&ib)) = (expected.index.get(&a), expected.index.get(&b)) else {
            out.bad_lines += 1;
            continue;
        };
        let (lo, hi) = (
            without.find(ia) == without.find(ib),
            with.find(ia) == with.find(ib),
        );
        if lo != hi {
            out.sample_ambiguous += 1;
            continue;
        }
        out.sample_checked += 1;
        out.sample_wrong += u64::from(ans != lo);
    }
    if let Some(n) = reported_edges {
        let lo = expected.m() as u64
            - wildcards
                .iter()
                .filter(|e| expected.has_edge(e.0, e.1))
                .count() as u64;
        let hi = lo + wildcards.len() as u64;
        if n < lo || n > hi {
            out.missing = lo.saturating_sub(n);
            out.unexpected = n.saturating_sub(hi);
        }
    }
    out.not_equivalent = out.sample_wrong + out.missing + out.unexpected + out.bad_lines > 0;
    out
}

/// Read-your-writes and per-step latencies of the bridge sequence (stage U), in µs.
#[derive(Clone, Debug, Default, Serialize)]
pub struct BridgeLatency {
    /// From the cut's acknowledgement to the answer of the next query.
    pub after_cut_us: Vec<f64>,
    /// From the relink's acknowledgement to the answer of the next query.
    pub after_link_us: Vec<f64>,
}

/// Extracts read-your-writes latencies from a bridge sequence's records (sequential, in order).
pub fn bridge_latency(stage: &Stage, records: &[Record]) -> BridgeLatency {
    let mut out = BridgeLatency::default();
    let by_op: HashMap<u32, &Record> = records.iter().map(|r| (r.op, r)).collect();
    for (i, op) in stage.ops.iter().enumerate() {
        let tag = op.tag.as_deref();
        if !matches!(tag, Some("after-cut") | Some("after-link")) || i == 0 {
            continue;
        }
        let (Some(q), Some(u)) = (by_op.get(&(i as u32)), by_op.get(&(i as u32 - 1))) else {
            continue;
        };
        if q.outcome != Outcome::Ok || u.outcome != Outcome::Ok {
            continue;
        }
        let us = q.done_ns.saturating_sub(u.done_ns) as f64 / 1_000.0;
        if tag == Some("after-cut") {
            out.after_cut_us.push(us);
        } else {
            out.after_link_us.push(us);
        }
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::dataset::{Dataset, Topology};
    use crate::record::{FLAG_ANSWER, FLAG_TRUE};
    use crate::trace::{TraceParams, generate};

    fn rec(op: usize, outcome: Outcome, answer: Option<bool>, sent: u64, done: u64) -> Record {
        let mut flags = 0;
        if let Some(a) = answer {
            flags |= FLAG_ANSWER;
            if a {
                flags |= FLAG_TRUE;
            }
        }
        Record {
            op: op as u32,
            outcome,
            flags,
            client: 0,
            intended_ns: sent,
            sent_ns: sent,
            done_ns: done,
        }
    }

    fn params() -> TraceParams {
        TraceParams {
            pool_short: 100,
            pool_long: 50,
            pool_negative: 100,
            closed_ops: 300,
            cycle_forward: [10, 4, 1],
            bridge_sequences: 4,
            open_ops: 3_000,
            backlog: 300,
            threshold_sources: 4,
            threads: 2,
            ..TraceParams::default()
        }
    }

    /// Replays an open stage sequentially (each operation completes before the next starts), with
    /// a correct system, and returns the records.
    fn sequential_run(g0: &Graph, stage: &Stage, flip: Option<usize>) -> Vec<Record> {
        let mut g = g0.clone();
        let mut out = Vec::new();
        for (i, op) in stage.ops.iter().enumerate() {
            let t = 10 * i as u64;
            if let Some(us) = &op.u {
                for u in us {
                    let e = g.key_of_ids(u.1, u.2).unwrap();
                    match u.0 {
                        UpdKind::Link => assert!(g.link(e.0, e.1)),
                        UpdKind::Cut => assert!(g.cut(e.0, e.1)),
                    }
                }
                out.push(rec(i, Outcome::Ok, None, t, t + 5));
            } else {
                let [a, b] = op.q.unwrap();
                let mut ans = g.connected(g.index[&a], g.index[&b]);
                if flip == Some(i) {
                    ans = !ans;
                }
                out.push(rec(i, Outcome::Ok, Some(ans), t, t + 5));
            }
        }
        out
    }

    #[test]
    fn open_stage_correct_run_has_no_wrong_answer_and_a_flip_is_caught() {
        let d = Dataset::generate(Topology::SparseD4, 800, 1);
        let tr = generate(&d, "s", &params());
        let st = tr.stage("M2").unwrap();
        let recs = sequential_run(&d.graph, st, None);
        let c = check_open(&d.graph, st, &recs, None);
        assert!(!c.not_equivalent, "{c:?}");
        assert!(c.classes.values().all(|x| x.wrong == 0 && x.ambiguous == 0));
        let qi = st.ops.iter().position(|o| o.q.is_some()).unwrap();
        let recs = sequential_run(&d.graph, st, Some(qi));
        let c = check_open(&d.graph, st, &recs, None);
        assert!(c.not_equivalent);
        assert_eq!(c.classes.values().map(|x| x.wrong).sum::<u64>(), 1);
    }

    #[test]
    fn history_stage_updates_apply_to_later_queries() {
        // Path 0-1-2; a history stage cuts (1, 2); a later query stage asks (0, 2).
        let mut g = Graph::new(vec![1, 2, 3]);
        g.link(0, 1);
        g.link(1, 2);
        let header = |name: &str, kind: &str| crate::trace::StageHeader {
            stage: name.into(),
            kind: kind.into(),
            ops: 1,
            batch: None,
            update_share: None,
            counts: BTreeMap::new(),
        };
        let backlog = Stage {
            header: header("L-backlog", "sequence"),
            ops: vec![crate::trace::OpLine {
                u: Some(vec![Upd(UpdKind::Cut, 2, 3)]),
                ..Default::default()
            }],
        };
        let queries = Stage {
            header: header("L-queries", "open"),
            ops: vec![crate::trace::OpLine {
                q: Some([1, 3]),
                c: Some("Q+l".into()),
                ..Default::default()
            }],
        };
        let hist = vec![rec(0, Outcome::Ok, None, 10, 20)];
        let after = vec![rec(0, Outcome::Ok, Some(false), 30, 35)];
        let c = check_open_with(&g, &[(&backlog, &hist)], &queries, &after, None);
        assert_eq!(c.classes["Q+l"].correct, 1, "{c:?}");
        // An answer `true` after the cut, with a 20 ns lag, saw the state before the cut: stale.
        let stale = vec![rec(0, Outcome::Ok, Some(true), 30, 35)];
        let c = check_open_with(&g, &[(&backlog, &hist)], &queries, &stale, Some(20));
        assert_eq!(c.classes["Q+l"].stale, 1, "{c:?}");
        let c = check_open(&g, &queries, &after, None);
        assert_eq!(c.classes["Q+l"].wrong, 1);
        assert_eq!(c.updates.outcomes.len(), 0);
    }

    #[test]
    fn stale_answer_may_match_an_intermediate_state() {
        // Edge (1,2) present. Link (2,3) acknowledged at 10, cut (1,2) at 20. The query (1,3) sent
        // at 30 is false now and was false at 5; it was true only in between.
        let mut g = Graph::new(vec![1, 2, 3]);
        g.link(0, 1);
        let h = crate::trace::StageHeader {
            stage: "M".into(),
            kind: "open".into(),
            ops: 3,
            batch: None,
            update_share: None,
            counts: BTreeMap::new(),
        };
        let upd = |k, a, b| crate::trace::OpLine {
            u: Some(vec![Upd(k, a, b)]),
            ..Default::default()
        };
        let stage = Stage {
            header: h,
            ops: vec![
                upd(UpdKind::Link, 2, 3),
                upd(UpdKind::Cut, 1, 2),
                crate::trace::OpLine {
                    q: Some([1, 3]),
                    c: Some("Q-ss".into()),
                    ..Default::default()
                },
            ],
        };
        let recs = vec![
            rec(0, Outcome::Ok, None, 8, 10),
            rec(1, Outcome::Ok, None, 18, 20),
            rec(2, Outcome::Ok, Some(true), 30, 31),
        ];
        assert_eq!(
            check_open(&g, &stage, &recs, Some(25)).classes["Q-ss"].stale,
            1
        );
        // A lag that reaches back only past the cut (state false) leaves the answer wrong.
        assert_eq!(
            check_open(&g, &stage, &recs, Some(5)).classes["Q-ss"].wrong,
            1
        );
    }

    #[test]
    fn overlapping_update_makes_a_query_ambiguous() {
        // Path 0-1-2; the query (0, 2) overlaps a cut of (1, 2).
        let mut g = Graph::new(vec![1, 2, 3]);
        g.link(0, 1);
        g.link(1, 2);
        let stage = Stage {
            header: crate::trace::StageHeader {
                stage: "M".into(),
                kind: "open".into(),
                ops: 2,
                batch: None,
                update_share: None,
                counts: BTreeMap::new(),
            },
            ops: vec![
                crate::trace::OpLine {
                    u: Some(vec![Upd(UpdKind::Cut, 2, 3)]),
                    ..Default::default()
                },
                crate::trace::OpLine {
                    q: Some([1, 3]),
                    c: Some("Q+l".into()),
                    ..Default::default()
                },
            ],
        };
        // Cut sent at 10, acknowledged at 30; query sent at 20, answered at 25.
        let recs = vec![
            rec(0, Outcome::Ok, None, 10, 30),
            rec(1, Outcome::Ok, Some(true), 20, 25),
        ];
        let c = check_open(&g, &stage, &recs, None);
        assert_eq!(c.classes["Q+l"].ambiguous, 1);
        // Answered after the acknowledgement: only `false` is correct.
        let recs = vec![
            rec(0, Outcome::Ok, None, 10, 30),
            rec(1, Outcome::Ok, Some(true), 40, 45),
        ];
        let c = check_open(&g, &stage, &recs, None);
        assert_eq!(c.classes["Q+l"].wrong, 1);
        // With a 30 ns freshness lag the same answer is stale, not wrong.
        let c = check_open(&g, &stage, &recs, Some(30));
        assert_eq!(c.classes["Q+l"].stale, 1);
        assert!(!c.not_equivalent);
        // A timed-out cut keeps every later answer ambiguous.
        let recs = vec![
            rec(0, Outcome::Timeout, None, 10, 2_000),
            rec(1, Outcome::Ok, Some(true), 40, 45),
        ];
        let c = check_open(&g, &stage, &recs, None);
        assert_eq!(c.classes["Q+l"].ambiguous, 1);
    }

    #[test]
    fn pool_and_bridge_sequence_checks() {
        let d = Dataset::generate(Topology::Fragmented, 1_000, 2);
        let tr = generate(&d, "s", &params());
        let pool = tr.stage("R1").unwrap();
        let mut recs: Vec<Record> = pool
            .ops
            .iter()
            .enumerate()
            .map(|(i, o)| rec(i, Outcome::Ok, o.x, 0, 1))
            .collect();
        assert!(!check_aligned(pool, &recs).not_equivalent);
        recs[3].flags ^= FLAG_TRUE;
        let c = check_aligned(pool, &recs);
        assert!(c.not_equivalent);
        let br = tr.stage("U-bridge").unwrap();
        let recs: Vec<Record> = br
            .ops
            .iter()
            .enumerate()
            .map(|(i, o)| rec(i, Outcome::Ok, o.x, 100 * i as u64, 100 * i as u64 + 50))
            .collect();
        assert!(!check_aligned(br, &recs).not_equivalent);
        let lat = bridge_latency(br, &recs);
        assert_eq!(lat.after_cut_us.len(), 4);
        assert!((lat.after_link_us[0] - 0.1).abs() < 1e-9);
    }

    #[test]
    fn final_state_checks() {
        let d = Dataset::generate(Topology::SparseD4, 600, 3);
        let tr = generate(&d, "s", &params());
        let st = tr.stage("M3").unwrap();
        let recs = sequential_run(&d.graph, st, None);
        let (exp, wild) = expected_final(&d.graph, st, &recs).unwrap();
        assert!(wild.is_empty());
        let csv: String = exp
            .sorted_edge_ids()
            .iter()
            .map(|(a, b)| format!("{a},{b}\n"))
            .collect();
        let c = check_final_edges(&exp, &wild, &csv);
        assert!(!c.not_equivalent, "{c:?}");
        let short: String = csv.lines().skip(1).map(|l| format!("{l}\n")).collect();
        assert_eq!(check_final_edges(&exp, &wild, &short).missing, 1);
        let sample = final_sample(&exp, 1, 500);
        let answers: Vec<(u64, u64, bool)> = sample
            .iter()
            .map(|[a, b]| (*a, *b, exp.connected(exp.index[a], exp.index[b])))
            .collect();
        let c = check_final_sample(&exp, &wild, &answers, Some(exp.m() as u64));
        assert!(!c.not_equivalent && c.sample_checked == 500, "{c:?}");
        let c = check_final_sample(&exp, &wild, &answers, Some(exp.m() as u64 + 1));
        assert!(c.not_equivalent);
    }
}
