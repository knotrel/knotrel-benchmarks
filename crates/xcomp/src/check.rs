//! Oracle checks of recorded stages (PLAN.md section 10), run after the observation, outside every
//! timed interval.
//!
//! - **State-aligned stages** (`pool`, `sequence`): each answer is compared with the expected
//!   answer in the trace. In a sequence, answers after a failed or timed-out update are not
//!   checked (the state is no longer known) and are counted as `unchecked`.
//! - **Open stages**: each answer is compared with the answers in `S_low` and `S_high`
//!   ([`crate::offline`]). Equal answers make the query checkable; different answers make it
//!   `ambiguous`. A checkable answer equal to both is `correct`. One that differs from both is
//!   searched for in the admissible intermediate states (protocol r5, PLAN.md 10.3, see
//!   the witness search below): if one gives it, it is `intermediate`. Otherwise, with a freshness lag (G3,
//!   section 10.4), an answer equal to the state `lag` earlier is `stale`; anything else is
//!   `wrong`. Correctness (`intermediate`) and freshness (`stale`) are separate counters, and the
//!   witness search never uses the lag.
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
    /// Open stages (r5): answers that differ from both `S_low` and `S_high` (which agree) but equal
    /// an admissible intermediate state: one that a valid linearization of the recorded intervals
    /// gives (the witness search below). Not wrong; counted apart from `correct` and from `stale`.
    #[serde(default)]
    pub intermediate: u64,
    /// Open stages (r5): answers counted `wrong` without a full witness search, because more than
    /// [`WITNESS_MAX_OPTIONAL`] updates were optional at one instant or more than
    /// [`WITNESS_MAX_QUERIES`] answers of the stage needed a search. Included in `wrong`.
    #[serde(default)]
    pub wrong_unsearched: u64,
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
    let mut intervals: Vec<UpdateInterval> = Vec::new();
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
            intervals.push(UpdateInterval {
                sent: r.sent_ns,
                done: (r.outcome == Outcome::Ok).then_some(r.done_ns),
                op: r.op,
                event: ev,
            });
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
    // Answers that differ from both agreeing states: search for an admissible intermediate state.
    let suspects: Vec<usize> = (0..answered.len())
        .filter(|&i| {
            let (lo, hi) = (low[slots[i].0], high[i]);
            lo == hi && answered[i].2 != hi
        })
        .collect();
    let searched = witnesses(pristine, &acked, &intervals, &answered, &suspects);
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
        } else if searched.get(&i) == Some(&Witness::Found) {
            cc.intermediate += 1;
        } else if low[older].contains(answer) {
            cc.stale += 1;
        } else {
            cc.wrong += 1;
            if searched.get(&i) == Some(&Witness::Unsearched) {
                cc.wrong_unsearched += 1;
            }
            out.not_equivalent = true;
        }
    }
    out
}

/// Most updates that may be optional at one instant of a query's interval before the witness
/// search gives up (2^12 = 4 096 states). Writer lanes are sequential, so acknowledged updates
/// contribute at most one per lane (4); only updates with an uncertain outcome add more.
pub const WITNESS_MAX_OPTIONAL: usize = 12;

/// Most answers per stage that get a witness search; the rest stay `wrong` (counted in
/// `wrong_unsearched`). A correct system has almost none (three in S1's night).
pub const WITNESS_MAX_QUERIES: usize = 2_000;

/// One recorded update with its interval: sent, and acknowledged (`done`) or of uncertain outcome.
#[derive(Clone, Copy, Debug)]
struct UpdateInterval {
    sent: u64,
    /// The acknowledgement time; `None` for an uncertain outcome (it may take effect at any time
    /// after `sent`, or never).
    done: Option<u64>,
    op: u32,
    event: Event,
}

/// Result of the witness search for one answer.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Witness {
    /// An admissible state gives the answer.
    Found,
    /// Every admissible state was tried and none gives it.
    None,
    /// The search was not done or not finished (limits).
    Unsearched,
}

/// The witness search of protocol r5 (PLAN.md 10.3) for the answers `suspects` (indices into
/// `answered`).
///
/// **Admissible states.** A query sent at `s` and answered at `d` takes effect at one instant
/// `t` with `s < t < d`; every update takes effect at one instant inside its own interval
/// (`sent`..`done`, or after `sent` for an uncertain outcome, which may also never take effect).
/// The query observes exactly the updates that took effect before `t`. So, for a given `t`:
/// - every acknowledged update with `done < t` is included;
/// - every update with `sent > t` is excluded;
/// - each update with `sent < t` that is not yet acknowledged at `t` (`done > t`, or uncertain)
///   may be included or not: it is *optional*.
///
/// Included updates apply in their real-time order (acknowledgement order, then the optional ones
/// in send order); a subset whose application is not a valid edge history (a link of a present
/// edge) is not admissible. These are the linearizations of the recorded intervals; no state that
/// breaks real-time order or the request's interval is admitted, and no freshness lag is used.
/// The state changes only at the recorded `sent`/`done` times, so one `t` per elementary interval
/// between consecutive times inside `(s, d)` covers every admissible state.
///
/// **Cost.** Suspects are visited in send order over one evolving graph (the acknowledged prefix),
/// so replaying the acknowledged updates costs O(updates) in total. Each candidate state is
/// applied and undone in place and answered by BFS: O(k · 2^o · (n + m)) per suspect, for k
/// elementary intervals and o optional updates (o ≤ [`WITNESS_MAX_OPTIONAL`]).
fn witnesses(
    pristine: &Graph,
    acked: &[(u64, u32, Event)],
    intervals: &[UpdateInterval],
    answered: &[(&Record, &crate::trace::OpLine, bool)],
    suspects: &[usize],
) -> HashMap<usize, Witness> {
    let mut out = HashMap::new();
    if suspects.is_empty() {
        return out;
    }
    let mut order: Vec<usize> = suspects.to_vec();
    order.sort_unstable_by_key(|&i| (answered[i].0.sent_ns, i));
    let (searched, skipped) = order.split_at(order.len().min(WITNESS_MAX_QUERIES));
    for &i in skipped {
        out.insert(i, Witness::Unsearched);
    }
    let mut g = pristine.clone();
    let mut applied = 0usize; // acknowledged updates (in `acked` order) applied to `g`
    for &i in searched {
        let (r, op, answer) = answered[i];
        let (s, d) = (r.sent_ns, r.done_ns);
        // The acknowledged prefix up to and including time s.
        while applied < acked.len() && acked[applied].0 <= s {
            let ev = acked[applied].2;
            apply(&mut g, ev);
            applied += 1;
        }
        let [a, b] = op.q.expect("query");
        let (ia, ib) = (pristine.index[&a], pristine.index[&b]);
        out.insert(i, search_one(&mut g, intervals, s, d, ia, ib, answer));
    }
    out
}

/// Applies `ev` to `g`; returns whether it was a valid change.
fn apply(g: &mut Graph, ev: Event) -> bool {
    if ev.link {
        g.link(ev.edge.0, ev.edge.1)
    } else {
        g.cut(ev.edge.0, ev.edge.1)
    }
}

fn undo(g: &mut Graph, ev: Event) {
    let ok = if ev.link {
        g.cut(ev.edge.0, ev.edge.1)
    } else {
        g.link(ev.edge.0, ev.edge.1)
    };
    debug_assert!(ok, "undo of an applied event");
}

/// Searches the admissible states of one query (see [`witnesses`]). `g` holds every acknowledged
/// update with `done <= s` and is left unchanged.
fn search_one(
    g: &mut Graph,
    intervals: &[UpdateInterval],
    s: u64,
    d: u64,
    a: u32,
    b: u32,
    answer: bool,
) -> Witness {
    if d <= s {
        return Witness::None;
    }
    // Updates that are not settled before s and not sent after d.
    let rel: Vec<&UpdateInterval> = intervals
        .iter()
        .filter(|u| u.sent < d && u.done.is_none_or(|t| t > s))
        .collect();
    let mut cuts: Vec<u64> = vec![s, d];
    for u in &rel {
        for t in [Some(u.sent), u.done].into_iter().flatten() {
            if t > s && t < d {
                cuts.push(t);
            }
        }
    }
    cuts.sort_unstable();
    cuts.dedup();
    let mut unsearched = false;
    for w in cuts.windows(2) {
        let (lo, hi) = (w[0], w[1]);
        // For every t in (lo, hi): included, optional.
        let mut must: Vec<&UpdateInterval> = rel
            .iter()
            .copied()
            .filter(|u| u.done.is_some_and(|t| t <= lo))
            .collect();
        let mut optional: Vec<&UpdateInterval> = rel
            .iter()
            .copied()
            .filter(|u| u.sent <= lo && u.done.is_none_or(|t| t >= hi))
            .collect();
        if optional.len() > WITNESS_MAX_OPTIONAL {
            unsearched = true;
            continue;
        }
        must.sort_unstable_by_key(|u| (u.done, u.op));
        optional.sort_unstable_by_key(|u| (u.sent, u.op));
        let mut done_must = Vec::new();
        let mut valid = true;
        for u in &must {
            if !apply(g, u.event) {
                valid = false;
                break;
            }
            done_must.push(u.event);
        }
        if valid {
            for mask in 0u32..(1u32 << optional.len()) {
                let mut done_opt = Vec::new();
                let mut ok = true;
                for (k, u) in optional.iter().enumerate() {
                    if mask & (1 << k) != 0 {
                        if !apply(g, u.event) {
                            ok = false;
                            break;
                        }
                        done_opt.push(u.event);
                    }
                }
                let hit = ok && g.connected(a, b) == answer;
                for ev in done_opt.into_iter().rev() {
                    undo(g, ev);
                }
                if hit {
                    for ev in done_must.into_iter().rev() {
                        undo(g, ev);
                    }
                    return Witness::Found;
                }
            }
        }
        for ev in done_must.into_iter().rev() {
            undo(g, ev);
        }
    }
    if unsearched {
        Witness::Unsearched
    } else {
        Witness::None
    }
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

    // ---- r5 witness search (PLAN.md 10.3): positive and negative cases --------------------

    /// An open stage named "MH" over `ops`: `Ok(u)` for an update, `Err([a, b])` for a Q-br query.
    fn open_stage(ops: Vec<Result<Upd, [u64; 2]>>) -> Stage {
        Stage {
            header: crate::trace::StageHeader {
                stage: "MH".into(),
                kind: "open".into(),
                ops: ops.len(),
                batch: None,
                update_share: None,
                counts: BTreeMap::new(),
            },
            ops: ops
                .into_iter()
                .map(|o| match o {
                    Ok(u) => crate::trace::OpLine {
                        u: Some(vec![u]),
                        ..Default::default()
                    },
                    Err(q) => crate::trace::OpLine {
                        q: Some(q),
                        c: Some("Q-br".into()),
                        ..Default::default()
                    },
                })
                .collect(),
        }
    }

    /// Path 1-2-3 (indices 0-1-2): (2, 3) is a bridge.
    fn path3() -> Graph {
        let mut g = Graph::new(vec![1, 2, 3]);
        g.link(0, 1);
        g.link(1, 2);
        g
    }

    /// The S1 night pattern (op 1181 of `s1-smoke-r4-webgoogle`, MH, K-CF-D), with its recorded
    /// times in ns: a cut of the queried bridge, then its restore on the same lane, both in flight
    /// while the query is.
    fn night_case(answer: bool, q_sent: u64, q_done: u64) -> (Graph, Stage, Vec<Record>) {
        let stage = open_stage(vec![
            Ok(Upd(UpdKind::Cut, 2, 3)),
            Err([2, 3]),
            Ok(Upd(UpdKind::Link, 2, 3)),
        ]);
        let recs = vec![
            rec(0, Outcome::Ok, None, 136_198_349_084, 136_201_335_875),
            rec(1, Outcome::Ok, Some(answer), q_sent, q_done),
            rec(2, Outcome::Ok, None, 136_201_336_000, 136_210_367_542),
        ];
        (path3(), stage, recs)
    }

    #[test]
    fn witness_explains_the_three_night_answers() {
        // Op 1181 and op 1185 (same pair, same cut and restore), as recorded.
        for (sent, done) in [
            (136_199_509_667, 136_204_277_875),
            (136_200_375_792, 136_204_275_959),
        ] {
            let (g, stage, recs) = night_case(false, sent, done);
            let c = check_open(&g, &stage, &recs, None);
            let q = &c.classes["Q-br"];
            assert_eq!((q.intermediate, q.wrong, q.correct), (1, 0, 0), "{c:?}");
            assert!(!c.not_equivalent);
            // `true` is the two-state answer: still correct, not intermediate.
            let (g, stage, recs) = night_case(true, sent, done);
            let q = &check_open(&g, &stage, &recs, None).classes["Q-br"];
            assert_eq!((q.correct, q.intermediate), (1, 0));
        }
        // Op 8801: cut op 8793 and restore op 8820 of another bridge, as recorded.
        let stage = open_stage(vec![
            Ok(Upd(UpdKind::Cut, 2, 3)),
            Err([3, 2]),
            Ok(Upd(UpdKind::Link, 2, 3)),
        ]);
        let recs = vec![
            rec(0, Outcome::Ok, None, 137_599_472_500, 137_605_306_334),
            rec(
                1,
                Outcome::Ok,
                Some(false),
                137_601_520_500,
                137_605_331_917,
            ),
            rec(2, Outcome::Ok, None, 137_605_306_417, 137_611_406_417),
        ];
        let c = check_open(&path3(), &stage, &recs, None);
        assert_eq!(c.classes["Q-br"].intermediate, 1, "{c:?}");
        assert!(!c.not_equivalent);
    }

    #[test]
    fn witness_rejects_states_outside_the_query_interval() {
        // Cut acked at 20, restore acked at 30. The state "cut, not restored" held only in
        // (20, 30). A `false` answer from a query entirely before or entirely after it is wrong.
        let stage = open_stage(vec![
            Ok(Upd(UpdKind::Cut, 2, 3)),
            Err([2, 3]),
            Ok(Upd(UpdKind::Link, 2, 3)),
        ]);
        for (sent, done) in [(5, 9), (35, 40), (31, 35)] {
            let recs = vec![
                rec(0, Outcome::Ok, None, 10, 20),
                rec(1, Outcome::Ok, Some(false), sent, done),
                rec(2, Outcome::Ok, None, 21, 30),
            ];
            let c = check_open(&path3(), &stage, &recs, None);
            let q = &c.classes["Q-br"];
            assert_eq!(
                (q.wrong, q.intermediate),
                (1, 0),
                "query {sent}..{done}: {c:?}"
            );
            assert!(c.not_equivalent);
        }
        // A query whose interval reaches into the gap (5..25, while the restore, sent at 21, is
        // not yet acknowledged) may see it: both agreeing states say `true`, yet `false` is
        // admissible.
        let recs = vec![
            rec(0, Outcome::Ok, None, 10, 20),
            rec(1, Outcome::Ok, Some(false), 5, 25),
            rec(2, Outcome::Ok, None, 21, 30),
        ];
        let c = check_open(&path3(), &stage, &recs, None);
        assert_eq!(c.classes["Q-br"].intermediate, 1, "{c:?}");
    }

    #[test]
    fn witness_respects_real_time_order_between_lanes() {
        // Graph: 1-2 and 3-4 (indices 0-1, 2-3). Updates on three lanes: B cuts (1, 2), A links
        // (2, 3), C cuts (2, 3) again. The query (1, 4) answers `true` only if (1, 2) and (2, 3)
        // are both present: A applied while B is not, i.e. A linearized before B.
        let mut g = Graph::new(vec![1, 2, 3, 4]);
        g.link(0, 1);
        g.link(2, 3);
        let stage = Stage {
            header: crate::trace::StageHeader {
                stage: "M".into(),
                kind: "open".into(),
                ops: 4,
                batch: None,
                update_share: None,
                counts: BTreeMap::new(),
            },
            ops: vec![
                crate::trace::OpLine {
                    u: Some(vec![Upd(UpdKind::Cut, 1, 2)]),
                    ..Default::default()
                },
                crate::trace::OpLine {
                    u: Some(vec![Upd(UpdKind::Link, 2, 3)]),
                    ..Default::default()
                },
                crate::trace::OpLine {
                    u: Some(vec![Upd(UpdKind::Cut, 2, 3)]),
                    ..Default::default()
                },
                crate::trace::OpLine {
                    q: Some([1, 4]),
                    c: Some("Q-ss".into()),
                    ..Default::default()
                },
            ],
        };
        // B = cut (1, 2) acked at 20; A = link (2, 3) sent 25, acked 30; C = cut (2, 3) sent 31,
        // acked 40. Query (1, 4) in flight 5..50: S_low = {} -> false (3-4 apart from 1-2),
        // S_high = {B, A, C} -> false. `true` needs (1, 2) present and (2, 3) present: A applied
        // while B is not, i.e. A before B, but B was acknowledged before A was sent.
        let recs = vec![
            rec(0, Outcome::Ok, None, 10, 20),
            rec(1, Outcome::Ok, None, 25, 30),
            rec(2, Outcome::Ok, None, 31, 40),
            rec(3, Outcome::Ok, Some(true), 5, 50),
        ];
        let c = check_open(&g, &stage, &recs, None);
        let q = &c.classes["Q-ss"];
        assert_eq!((q.wrong, q.intermediate), (1, 0), "{c:?}");
        // If B's acknowledgement came after A was sent (B acked at 26), A-before-B is a valid
        // linearization and `true` is admissible.
        let recs = vec![
            rec(0, Outcome::Ok, None, 10, 26),
            rec(1, Outcome::Ok, None, 25, 30),
            rec(2, Outcome::Ok, None, 31, 40),
            rec(3, Outcome::Ok, Some(true), 5, 50),
        ];
        let c = check_open(&g, &stage, &recs, None);
        assert_eq!(c.classes["Q-ss"].intermediate, 1, "{c:?}");
    }

    #[test]
    fn witness_admits_uncertain_updates_only_after_they_were_sent() {
        // A cut of the bridge (2, 3) timed out (uncertain): it may take effect at any time after
        // it was sent, or never. A `false` answer is admissible for a query answered after the
        // send, and wrong for one answered before it.
        let stage = open_stage(vec![Ok(Upd(UpdKind::Cut, 2, 3)), Err([2, 3])]);
        let late = vec![
            rec(0, Outcome::Timeout, None, 10, 2_000_010),
            rec(1, Outcome::Ok, Some(false), 3_000_000, 3_000_100),
        ];
        // The two-state rule already sees the timed-out cut in S_high (sent before the response)
        // and not in S_low: ambiguous, before any witness search.
        assert_eq!(
            check_open(&path3(), &stage, &late, None).classes["Q-br"].ambiguous,
            1
        );
        let early = vec![
            rec(0, Outcome::Timeout, None, 50, 2_000_050),
            rec(1, Outcome::Ok, Some(false), 10, 40),
        ];
        let c = check_open(&path3(), &stage, &early, None);
        assert_eq!(c.classes["Q-br"].wrong, 1, "{c:?}");
    }

    #[test]
    fn witness_and_freshness_stay_separate() {
        // A `false` answer that only the lag explains (the cut and restore both acknowledged
        // before the query was sent) is stale with a lag and wrong without; never intermediate.
        let stage = open_stage(vec![
            Ok(Upd(UpdKind::Cut, 2, 3)),
            Ok(Upd(UpdKind::Link, 2, 3)),
            Err([2, 3]),
        ]);
        let recs = vec![
            rec(0, Outcome::Ok, None, 10, 20),
            rec(1, Outcome::Ok, None, 21, 30),
            rec(2, Outcome::Ok, Some(false), 40, 45),
        ];
        let q = check_open(&path3(), &stage, &recs, Some(15)).classes["Q-br"].clone();
        assert_eq!((q.stale, q.intermediate, q.wrong), (1, 0, 0));
        let q = check_open(&path3(), &stage, &recs, None).classes["Q-br"].clone();
        assert_eq!((q.stale, q.intermediate, q.wrong), (0, 0, 1));
        // An answer the witness explains is intermediate even when a lag is set.
        let (g, stage, recs) = night_case(false, 136_199_509_667, 136_204_277_875);
        let q = check_open(&g, &stage, &recs, Some(1_000_000_000)).classes["Q-br"].clone();
        assert_eq!((q.intermediate, q.stale), (1, 0));
    }

    #[test]
    fn witness_search_limits_keep_answers_wrong() {
        // 13 timed-out links of new edges that would join 1 to 4 are optional at once: above the
        // limit, so the answer `true` stays wrong and is counted as unsearched.
        let ids: Vec<u64> = (1..=30).collect();
        let g = Graph::new(ids);
        let mut ops: Vec<Result<Upd, [u64; 2]>> = Vec::new();
        for k in 0..13u64 {
            ops.push(Ok(Upd(UpdKind::Link, 5 + 2 * k, 6 + 2 * k)));
        }
        ops.push(Err([1, 4]));
        let stage = open_stage(ops);
        let mut recs: Vec<Record> = (0..13)
            .map(|k| rec(k, Outcome::Timeout, None, 1, 3))
            .collect();
        recs.push(rec(13, Outcome::Ok, Some(true), 10, 20));
        let c = check_open(&g, &stage, &recs, None);
        let q = &c.classes["Q-br"];
        assert_eq!((q.wrong, q.wrong_unsearched), (1, 1), "{c:?}");
        assert!(c.not_equivalent);
    }
}
