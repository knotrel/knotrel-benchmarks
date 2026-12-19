//! Tooling of the external connectivity comparison (knotrel-benchmarks#15):
//! deterministic datasets and traces, an independent oracle, and the checks applied to the load
//! tool's records. The protocol is `results/ext-connectivity-v1.7.0/PLAN.md`.
//!
//! This crate deliberately does not depend on knotrel-core: the oracle shares no code with any
//! system under test (PLAN.md section 10.1).

pub mod check;
pub mod cli;
pub mod dataset;
pub mod graph;
pub mod load;
pub mod offline;
pub mod real;
pub mod record;
pub mod rng;
pub mod trace;
