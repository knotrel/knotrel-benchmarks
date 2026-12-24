//! A transparent hint-following HTTP/1.1 client for the load subcommand.
//!
//! `knotrel-client` follows owner hints and waits out `graph_moving` inside
//! one call, and returns neither the intermediate answers, nor the node that
//! answered, nor the `X-Knotrel-State-Version` header. The C2 and C4 gates
//! need all three (every acknowledged batch with its commit position and its
//! answering node), so [`Router`] applies the same documented rules
//! (`docs/cluster-deployment.md`, "Following owner hints"; `docs/rust-client.md`,
//! "Retries") on raw HTTP and records every exchange:
//!
//! - a `421 graph_not_owned` is followed to `owner.url` when that origin is one
//!   of the configured nodes, at most [`MAX_HINTS`] times per attempt; it stops
//!   on a hint naming the node that gave it, or the previous hint's node
//!   without a higher epoch;
//! - the last owner of each graph is remembered and tried first, and forgotten
//!   on a 421 or 404;
//! - a `503 graph_moving` is retried on the same node after its `Retry-After`
//!   (1 s when absent);
//! - a `503 graph_owner_unavailable` is retried after [`UNAVAILABLE_WAIT`],
//!   starting again from the remembered owner or the first node;
//! - a write whose outcome is unknown (a transport failure after sending,
//!   `503 commit_unconfirmed`, `request_timeout` or `durability_failed`) is
//!   resent with the same body and `Idempotency-Key`, which a durable graph
//!   deduplicates, at most `max_resends` times;
//! - a connection that cannot be opened is not an answer: the next node is
//!   tried, as `knotrel-client` tries its next endpoint.
//!
//! Every retry stays within one deadline per call.

use std::collections::HashMap;
use std::time::{Duration, Instant};

use bytes::Bytes;
use http_body_util::{BodyExt, Full};
use hyper::client::conn::http1::{self, SendRequest};
use hyper_util::rt::TokioIo;
use serde_json::Value;
use tokio::net::TcpStream;

/// The most owner hints followed in one attempt (the documented rule).
pub const MAX_HINTS: usize = 3;
/// The wait before retrying after `503 graph_owner_unavailable`.
pub const UNAVAILABLE_WAIT: Duration = Duration::from_millis(100);
/// The wait before trying the nodes again when none accepts a connection.
const UNREACHABLE_WAIT: Duration = Duration::from_millis(100);

/// One HTTP answer.
#[derive(Debug)]
pub struct Answer {
    /// The HTTP status.
    pub status: u16,
    /// `Retry-After` in whole seconds, when present.
    pub retry_after_s: Option<u64>,
    /// `X-Knotrel-State-Version`, when present.
    pub state_version: Option<u64>,
    /// The body parsed as JSON, when it is JSON.
    pub body: Option<Value>,
}

impl Answer {
    /// The Knotrel error code of the body, if any.
    pub fn code(&self) -> Option<&str> {
        self.body.as_ref()?.get("code")?.as_str()
    }
}

/// Why an exchange produced no answer.
#[derive(Debug)]
pub enum ExchangeError {
    /// No byte of the request left this process (connection refused).
    NotSent(String),
    /// The request may have been sent: a failure after the connection opened.
    MaybeSent(String),
}

/// Keep-alive connections, one per origin.
#[derive(Default)]
pub struct Connections {
    senders: HashMap<String, SendRequest<Full<Bytes>>>,
}

/// The `host:port` of an `http://` origin.
fn authority(origin: &str) -> Result<&str, String> {
    origin
        .strip_prefix("http://")
        .map(|rest| rest.trim_end_matches('/'))
        .ok_or_else(|| format!("only http:// origins are supported, got {origin:?}"))
}

/// An origin without a trailing slash, for comparisons.
pub fn normalize(origin: &str) -> String {
    origin.trim_end_matches('/').to_owned()
}

async fn connect(origin: &str) -> Result<SendRequest<Full<Bytes>>, String> {
    let address = authority(origin)?;
    let stream = TcpStream::connect(address)
        .await
        .map_err(|error| format!("connect {address}: {error}"))?;
    let _ = stream.set_nodelay(true);
    let (sender, connection) = http1::handshake(TokioIo::new(stream))
        .await
        .map_err(|error| format!("handshake {address}: {error}"))?;
    tokio::spawn(async move {
        let _ = connection.await;
    });
    Ok(sender)
}

impl Connections {
    /// Sends one request to `origin` and reads the whole answer, within
    /// `timeout`.
    pub async fn exchange(
        &mut self,
        origin: &str,
        method: &http::Method,
        path: &str,
        body: &Bytes,
        key: Option<&str>,
        timeout: Duration,
    ) -> Result<Answer, ExchangeError> {
        match tokio::time::timeout(
            timeout,
            self.exchange_inner(origin, method, path, body, key),
        )
        .await
        {
            Ok(result) => result,
            Err(_) => {
                // The connection state is unknown after a timeout.
                self.senders.remove(origin);
                Err(ExchangeError::MaybeSent("timeout".into()))
            }
        }
    }

    async fn exchange_inner(
        &mut self,
        origin: &str,
        method: &http::Method,
        path: &str,
        body: &Bytes,
        key: Option<&str>,
    ) -> Result<Answer, ExchangeError> {
        let address = authority(origin).map_err(ExchangeError::NotSent)?;
        let mut sender = match self.senders.remove(origin) {
            Some(sender) => sender,
            None => connect(origin).await.map_err(ExchangeError::NotSent)?,
        };
        if sender.ready().await.is_err() {
            sender = connect(origin).await.map_err(ExchangeError::NotSent)?;
        }
        let mut request = hyper::Request::builder()
            .method(method.clone())
            .uri(path)
            .header(http::header::HOST, address);
        if !body.is_empty() {
            request = request.header(http::header::CONTENT_TYPE, "application/json");
        }
        if let Some(key) = key {
            request = request.header("idempotency-key", key);
        }
        let request = request
            .body(Full::new(body.clone()))
            .map_err(|error| ExchangeError::NotSent(error.to_string()))?;
        let response = sender
            .send_request(request)
            .await
            .map_err(|error| ExchangeError::MaybeSent(error.to_string()))?;
        let status = response.status().as_u16();
        let header_u64 = |name: &str| {
            response
                .headers()
                .get(name)
                .and_then(|value| value.to_str().ok())
                .and_then(|text| text.trim().parse::<u64>().ok())
        };
        let retry_after_s = header_u64("retry-after");
        let state_version = header_u64("x-knotrel-state-version");
        let bytes = response
            .into_body()
            .collect()
            .await
            .map_err(|error| ExchangeError::MaybeSent(error.to_string()))?
            .to_bytes();
        self.senders.insert(origin.to_owned(), sender);
        Ok(Answer {
            status,
            retry_after_s,
            state_version,
            body: serde_json::from_slice(&bytes).ok(),
        })
    }
}

/// Where a call starts.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Start {
    /// The remembered owner of the graph, else the worker's home node.
    Cached,
    /// A node drawn at random for every call (the owner cache is not used).
    Random,
}

/// Whether a call's operation was applied.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Applied {
    /// A 2xx answer.
    Yes,
    /// The final answer says nothing was applied (or the call was a read).
    No,
    /// A write that may have been applied, unresolved by the resends.
    Unknown,
}

/// One answer seen during a call, intermediate ones included.
#[derive(Clone, Debug)]
pub struct Seen {
    /// `"<status> <code>"`, or `"<status>"` without a code.
    pub class: String,
    /// The exchange's own duration.
    pub ns: u64,
    /// `Retry-After` in seconds, when present.
    pub retry_after_s: Option<u64>,
}

/// The record of one routed call.
#[derive(Debug)]
pub struct Outcome {
    /// The final HTTP status, or 0 when the call ended without an answer.
    pub status: u16,
    /// The final answer's class (`"200"`, `"421 graph_not_owned"`, ...), or
    /// `"transport:<reason>"`.
    pub class: String,
    /// The index of the node that gave the final answer, if any.
    pub node: Option<usize>,
    /// The index of the node of the call's last attempt, answered or not: for a call that
    /// ended without an answer, the node it could not reach.
    pub last_target: Option<usize>,
    /// Owner hints followed.
    pub hops: u32,
    /// `503 graph_moving` answers met.
    pub moving: u32,
    /// Time spent waiting out `Retry-After`.
    pub moving_wait_ns: u64,
    /// `503 graph_owner_unavailable` answers met.
    pub unavailable: u32,
    /// Resends of a write whose outcome was unknown.
    pub resends: u32,
    /// Connections that could not be opened.
    pub unreachable: u32,
    /// Whether the operation was applied.
    pub applied: Applied,
    /// The final answer's `X-Knotrel-State-Version`.
    pub version: Option<u64>,
    /// The final answer's body.
    pub body: Option<Value>,
    /// Every answer of the call, in order.
    pub seen: Vec<Seen>,
}

/// One worker's router: its connections and its owner cache.
pub struct Router {
    nodes: Vec<String>,
    follow: bool,
    deadline: Duration,
    max_resends: u32,
    connections: Connections,
    owners: HashMap<usize, usize>,
}

impl Router {
    /// A router over `nodes` (normalized `http://` origins). With `follow`
    /// false a 421 is a final answer.
    pub fn new(nodes: Vec<String>, follow: bool, deadline: Duration, max_resends: u32) -> Self {
        Self {
            nodes,
            follow,
            deadline,
            max_resends,
            connections: Connections::default(),
            owners: HashMap::new(),
        }
    }

    fn index_of(&self, origin: &str) -> Option<usize> {
        let origin = normalize(origin);
        self.nodes.iter().position(|node| *node == origin)
    }

    /// The start order of a call: the first node, then the others in order.
    fn starts(&self, graph: usize, first: usize, start: Start) -> Vec<usize> {
        let first = match (start, self.owners.get(&graph)) {
            (Start::Cached, Some(&owner)) if self.follow => owner,
            _ => first,
        };
        let mut order = vec![first];
        order.extend((0..self.nodes.len()).filter(|&i| i != first));
        order
    }

    /// Runs one call of graph index `graph` to `path`, starting at node
    /// `home` (or the remembered owner, per `start`).
    #[allow(clippy::too_many_arguments)]
    pub async fn call(
        &mut self,
        graph: usize,
        home: usize,
        start: Start,
        method: &http::Method,
        path: &str,
        body: &Bytes,
        key: Option<&str>,
        is_write: bool,
    ) -> Outcome {
        let deadline = Instant::now() + self.deadline;
        let mut outcome = Outcome {
            status: 0,
            class: String::new(),
            node: None,
            last_target: None,
            hops: 0,
            moving: 0,
            moving_wait_ns: 0,
            unavailable: 0,
            resends: 0,
            unreachable: 0,
            applied: Applied::No,
            version: None,
            body: None,
            seen: Vec::new(),
        };
        let mut maybe_sent = false;
        'attempt: loop {
            let starts = self.starts(graph, home, start);
            let mut next_start = 1;
            let mut target = starts[0];
            let mut hints: Vec<(String, u64)> = Vec::new();
            loop {
                let now = Instant::now();
                if now >= deadline {
                    outcome.class = if outcome.class.is_empty() {
                        "transport:deadline".to_owned()
                    } else {
                        format!("deadline after {}", outcome.class)
                    };
                    outcome.status = 0;
                    outcome.applied = if is_write && maybe_sent {
                        Applied::Unknown
                    } else {
                        Applied::No
                    };
                    return outcome;
                }
                let origin = self.nodes[target].clone();
                outcome.last_target = Some(target);
                let t0 = Instant::now();
                let answer = match self
                    .connections
                    .exchange(&origin, method, path, body, key, deadline - now)
                    .await
                {
                    Ok(answer) => answer,
                    Err(ExchangeError::NotSent(reason)) => {
                        outcome.unreachable += 1;
                        outcome.class = format!("unreachable:{reason}");
                        self.owners.remove(&graph);
                        if hints.is_empty() && next_start < starts.len() {
                            target = starts[next_start];
                            next_start += 1;
                            continue;
                        }
                        tokio::time::sleep(
                            UNREACHABLE_WAIT
                                .min(deadline.saturating_duration_since(Instant::now())),
                        )
                        .await;
                        continue 'attempt;
                    }
                    Err(ExchangeError::MaybeSent(reason)) => {
                        outcome.class = format!("transport:{reason}");
                        if is_write {
                            maybe_sent = true;
                            if key.is_some() && outcome.resends < self.max_resends {
                                outcome.resends += 1;
                                continue 'attempt;
                            }
                            outcome.applied = Applied::Unknown;
                            return outcome;
                        }
                        // A read is safe to send again.
                        if outcome.resends < self.max_resends {
                            outcome.resends += 1;
                            continue 'attempt;
                        }
                        return outcome;
                    }
                };
                let ns = t0.elapsed().as_nanos() as u64;
                let code = answer.code().map(str::to_owned);
                let class = match &code {
                    Some(code) => format!("{} {code}", answer.status),
                    None => answer.status.to_string(),
                };
                outcome.seen.push(Seen {
                    class: class.clone(),
                    ns,
                    retry_after_s: answer.retry_after_s,
                });
                let finish = |outcome: &mut Outcome, answer: Answer, applied: Applied| {
                    outcome.status = answer.status;
                    outcome.class = class.clone();
                    outcome.node = Some(target);
                    outcome.version = answer.state_version;
                    outcome.body = answer.body;
                    outcome.applied = applied;
                };
                if (200..300).contains(&answer.status) {
                    self.owners.insert(graph, target);
                    finish(
                        &mut outcome,
                        answer,
                        if is_write { Applied::Yes } else { Applied::No },
                    );
                    return outcome;
                }
                if matches!(answer.status, 404 | 421) {
                    self.owners.remove(&graph);
                }
                let unknown_if_write = if is_write && maybe_sent {
                    Applied::Unknown
                } else {
                    Applied::No
                };
                match (answer.status, code.as_deref()) {
                    (421, Some("graph_not_owned")) if self.follow => {
                        let owner = answer.body.as_ref().and_then(|body| body.get("owner"));
                        let hint = owner.and_then(|owner| {
                            let node = owner.get("node")?.as_str()?.to_owned();
                            let url = owner.get("url")?.as_str()?;
                            let epoch = owner.get("epoch")?.as_str()?.parse::<u64>().ok()?;
                            Some((node, self.index_of(url), epoch))
                        });
                        let next = match hint {
                            Some((node, Some(index), epoch))
                                if hints.len() < MAX_HINTS
                                    && index != target
                                    && !hints.last().is_some_and(
                                        |(previous, previous_epoch)| {
                                            *previous == node && epoch <= *previous_epoch
                                        },
                                    ) =>
                            {
                                Some((node, index, epoch))
                            }
                            _ => None,
                        };
                        match next {
                            Some((node, index, epoch)) => {
                                hints.push((node, epoch));
                                outcome.hops += 1;
                                target = index;
                                continue;
                            }
                            None => {
                                finish(&mut outcome, answer, unknown_if_write);
                                outcome.class = format!("{} (hint not followed)", outcome.class);
                                return outcome;
                            }
                        }
                    }
                    (503, Some("graph_moving")) => {
                        outcome.moving += 1;
                        let wait = Duration::from_secs(answer.retry_after_s.unwrap_or(1));
                        if Instant::now() + wait < deadline {
                            let t = Instant::now();
                            tokio::time::sleep(wait).await;
                            outcome.moving_wait_ns += t.elapsed().as_nanos() as u64;
                            continue;
                        }
                        finish(&mut outcome, answer, unknown_if_write);
                        return outcome;
                    }
                    (503, Some("graph_owner_unavailable")) => {
                        outcome.unavailable += 1;
                        if Instant::now() + UNAVAILABLE_WAIT < deadline {
                            tokio::time::sleep(UNAVAILABLE_WAIT).await;
                            continue 'attempt;
                        }
                        finish(&mut outcome, answer, unknown_if_write);
                        return outcome;
                    }
                    (503, Some("commit_unconfirmed" | "request_timeout" | "durability_failed"))
                        if is_write =>
                    {
                        maybe_sent = true;
                        if key.is_some() && outcome.resends < self.max_resends {
                            outcome.resends += 1;
                            continue 'attempt;
                        }
                        finish(&mut outcome, answer, Applied::Unknown);
                        return outcome;
                    }
                    _ => {
                        finish(&mut outcome, answer, unknown_if_write);
                        return outcome;
                    }
                }
            }
        }
    }
}
