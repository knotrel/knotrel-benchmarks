//! Stage summaries: latency histograms per class and per second, outcomes, throughput and offered
//! load (PLAN.md section 9.1), computed after the stage from its records.
//!
//! Latencies go into HDR histograms from 1 µs to 60 s with 3 significant digits. The JSON keeps,
//! per class, the merged percentiles and one sparse histogram per second
//! (`[[value_µs, count], ...]` with HDR's equivalent-range lowest values), so the analyzer can merge
//! seconds and rounds exactly. A class with fewer than 1 000 successful requests reports its p99
//! as `TAIL_LIMITED` (descriptive only).

use std::collections::BTreeMap;

use hdrhistogram::Histogram;
use serde_json::{Value, json};

use super::stages::Window;
use crate::record::{Outcome, Record};
use crate::trace::Stage;

/// Successful requests below which a p99 is `TAIL_LIMITED` (PLAN.md 9.1).
pub const TAIL_MIN: u64 = 1_000;

fn hist() -> Histogram<u64> {
    Histogram::new_with_bounds(1, 60_000_000, 3).expect("valid bounds")
}

/// Percentiles of a histogram, µs.
pub fn percentiles(h: &Histogram<u64>) -> Value {
    if h.is_empty() {
        return json!({"count": 0});
    }
    let p99 = if h.len() < TAIL_MIN {
        json!("TAIL_LIMITED")
    } else {
        json!(h.value_at_quantile(0.99))
    };
    json!({
        "count": h.len(),
        "p50": h.value_at_quantile(0.50),
        "p95": h.value_at_quantile(0.95),
        "p99": p99,
        "p99_descriptive": h.value_at_quantile(0.99),
        "max": h.max(),
        "mean": (h.mean() * 10.0).round() / 10.0,
    })
}

fn sparse(h: &Histogram<u64>) -> Value {
    Value::Array(
        h.iter_recorded()
            .map(|v| {
                json!([
                    h.lowest_equivalent(v.value_iterated_to()),
                    v.count_at_value()
                ])
            })
            .collect(),
    )
}

/// The class of an operation: its query class, `update` for single updates, `batch` otherwise.
fn class_of(stage: &Stage, op: u32) -> String {
    match stage.ops.get(op as usize) {
        Some(o) if o.q.is_some() => o.c.clone().unwrap_or_else(|| "query".into()),
        Some(o) if o.u.as_ref().is_some_and(|u| u.len() > 1) => "batch".into(),
        Some(_) => "update".into(),
        None => "unknown".into(),
    }
}

/// The whole-stage histogram of one class and its histograms per second.
type ClassHistograms = (Histogram<u64>, BTreeMap<u64, Histogram<u64>>);

/// Builds the summary JSON of one stage.
pub fn summarize(
    stage: &Stage,
    records: &[Record],
    window: &Window,
    lateness_ns: Option<&[u64]>,
    offered: Option<usize>,
) -> Value {
    let mut by_class: BTreeMap<String, ClassHistograms> = BTreeMap::new();
    let mut outcomes: BTreeMap<String, BTreeMap<String, u64>> = BTreeMap::new();
    let mut retried = 0u64;
    let (mut cancelled, mut cancel_closed) = (0u64, 0u64);
    let mut ok_requests = 0u64;
    let mut ok_update_ops = 0u64;
    for r in records {
        let class = class_of(stage, r.op);
        *outcomes
            .entry(class.clone())
            .or_default()
            .entry(r.outcome.name().into())
            .or_default() += 1;
        retried += u64::from(r.flags & crate::record::FLAG_RETRIED != 0);
        if r.flags & crate::record::FLAG_CANCELLED != 0 {
            cancelled += 1;
            cancel_closed += u64::from(r.flags & crate::record::FLAG_CANCEL_CLOSED != 0);
        }
        if r.outcome != Outcome::Ok {
            continue;
        }
        ok_requests += 1;
        if let Some(u) = stage.ops.get(r.op as usize).and_then(|o| o.u.as_ref()) {
            ok_update_ops += u.len() as u64;
        }
        let us = (r.latency_ns() / 1_000).clamp(1, 60_000_000);
        let sec = r.intended_ns.saturating_sub(window.start_ns) / 1_000_000_000;
        let entry = by_class
            .entry(class)
            .or_insert_with(|| (hist(), BTreeMap::new()));
        entry.0.record(us).expect("in range");
        entry
            .1
            .entry(sec)
            .or_insert_with(hist)
            .record(us)
            .expect("in range");
    }
    let seconds = (window.end_ns.saturating_sub(window.start_ns)) as f64 / 1e9;
    let classes: BTreeMap<String, Value> = by_class
        .iter()
        .map(|(c, (h, per))| {
            let per_second: Vec<Value> = per.iter().map(|(s, hs)| json!([s, sparse(hs)])).collect();
            (
                c.clone(),
                json!({"latency_us": percentiles(h), "per_second": per_second}),
            )
        })
        .collect();
    let mut v = json!({
        "stage": stage.header.stage,
        "kind": stage.header.kind,
        "window": {"start_ns": window.start_ns, "end_ns": window.end_ns, "seconds": seconds, "ended_early": window.ended_early},
        "requests": records.len(),
        "ok_requests": ok_requests,
        "ok_update_ops": ok_update_ops,
        "throughput_ok_per_s": if seconds > 0.0 { ok_requests as f64 / seconds } else { 0.0 },
        "update_ops_per_s": if seconds > 0.0 { ok_update_ops as f64 / seconds } else { 0.0 },
        "retried": retried,
        // r5 (D-PG1M): requests cancelled at their deadline (all counted as `timeout`); `reused`
        // ended within the grace period and kept their connection, `closed` did not.
        "deadline_cancel": {"cancelled": cancelled, "reused": cancelled - cancel_closed, "closed": cancel_closed},
        "outcomes": outcomes,
        "classes": classes,
    });
    if let Some(n) = offered {
        v["offered"] = json!(n);
        v["offered_per_s"] = json!(if seconds > 0.0 {
            n as f64 / seconds
        } else {
            0.0
        });
    }
    if let Some(l) = lateness_ns {
        let mut h = hist();
        for x in l {
            h.record((x / 1_000).clamp(1, 60_000_000))
                .expect("in range");
        }
        v["lateness_us"] = percentiles(&h);
    }
    v
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::trace::{OpLine, StageHeader, Upd, UpdKind};

    #[test]
    fn classes_percentiles_and_tail_limit() {
        let ops = vec![
            OpLine {
                q: Some([1, 2]),
                c: Some("Q+s".into()),
                ..OpLine::default()
            },
            OpLine {
                u: Some(vec![Upd(UpdKind::Link, 1, 2), Upd(UpdKind::Cut, 3, 4)]),
                ..OpLine::default()
            },
        ];
        let stage = Stage {
            header: StageHeader {
                stage: "X".into(),
                kind: "pool".into(),
                ops: 2,
                batch: None,
                update_share: None,
                counts: Default::default(),
            },
            ops,
        };
        let mut recs = Vec::new();
        for i in 0..2_000u64 {
            recs.push(Record {
                op: (i % 2) as u32,
                outcome: if i == 1 {
                    Outcome::Timeout
                } else {
                    Outcome::Ok
                },
                flags: 0,
                client: 0,
                intended_ns: i * 1_000_000,
                sent_ns: i * 1_000_000,
                done_ns: i * 1_000_000 + 100_000,
            });
        }
        let w = Window {
            start_ns: 0,
            end_ns: 2_000_000_000,
            ended_early: false,
        };
        let v = summarize(&stage, &recs, &w, Some(&[1_000, 2_000]), Some(2_000));
        assert_eq!(v["classes"]["Q+s"]["latency_us"]["count"], 1000);
        assert_eq!(v["classes"]["Q+s"]["latency_us"]["p50"], 100);
        assert_eq!(v["classes"]["batch"]["latency_us"]["p99"], "TAIL_LIMITED");
        assert_eq!(v["outcomes"]["batch"]["timeout"], 1);
        assert_eq!(v["ok_update_ops"], 2 * 999);
        assert_eq!(
            v["classes"]["Q+s"]["per_second"].as_array().unwrap().len(),
            2
        );
        assert_eq!(v["lateness_us"]["count"], 2);
    }
}
