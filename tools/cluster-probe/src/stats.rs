//! Order statistics of latency samples.

use serde_json::{Value, json};

/// Nearest-rank percentiles (`ceil(q * n)`-th smallest, as the Python
/// runners' `percentiles`) of `values` in nanoseconds, with count, mean, min
/// and max. Sorts a copy: O(n log n).
pub fn summary(values: &[u64]) -> Value {
    if values.is_empty() {
        return json!({"n": 0});
    }
    let mut sorted = values.to_vec();
    sorted.sort_unstable();
    let pick = |q: f64| {
        let rank = (q * sorted.len() as f64).ceil() as usize;
        sorted[rank.clamp(1, sorted.len()) - 1]
    };
    let mean = sorted.iter().map(|&v| v as f64).sum::<f64>() / sorted.len() as f64;
    json!({
        "n": sorted.len(),
        "p50": pick(0.50),
        "p95": pick(0.95),
        "p99": pick(0.99),
        "mean": mean,
        "min": sorted[0],
        "max": sorted[sorted.len() - 1],
    })
}

/// The nearest-rank `q` percentile of `values`, or `None` when empty.
pub fn percentile(values: &[u64], q: f64) -> Option<u64> {
    if values.is_empty() {
        return None;
    }
    let mut sorted = values.to_vec();
    sorted.sort_unstable();
    let rank = (q * sorted.len() as f64).ceil() as usize;
    Some(sorted[rank.clamp(1, sorted.len()) - 1])
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn nearest_rank() {
        let values: Vec<u64> = (1..=100).collect();
        assert_eq!(percentile(&values, 0.5), Some(50));
        assert_eq!(percentile(&values, 0.99), Some(99));
        assert_eq!(summary(&values)["max"], 100);
        assert_eq!(percentile(&[], 0.5), None);
    }
}
