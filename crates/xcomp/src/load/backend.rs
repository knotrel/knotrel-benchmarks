//! The three adapters (Knotrel HTTP, PostgreSQL, Neo4j Bolt) behind one connection type.
//!
//! Every query and update text is read from the reviewed files under
//! `results/ext-connectivity-v1.7.0/config/` ([`Texts::load`]), so the load tool runs exactly the
//! statements that were reviewed. One request is one statement or one HTTP call; a batch is one
//! PostgreSQL transaction, one Neo4j `UNWIND` statement or one Knotrel `/v1/batch` call
//! (PLAN.md section 4). Update counters and affected-row counts are checked on every update.

use std::collections::BTreeMap;
use std::path::Path;
use std::sync::atomic::{AtomicBool, AtomicUsize, Ordering};
use std::sync::{Arc, RwLock};

use futures_util::StreamExt;
use serde_json::{Value as Json, json};
use tokio_postgres::{Client, NoTls, Statement};

use super::bolt::{BoltCanceller, BoltConn, RunError, Value};
use super::http::HttpConn;
use crate::trace::{Upd, UpdKind};

/// Server-side timeout of measured statements, ms (PLAN.md 5.2–5.4, 9.1).
pub const MEASURED_TIMEOUT_MS: i64 = 2_000;

/// Why a request did not succeed.
#[derive(Debug, Clone)]
pub enum ReqError {
    /// The product reported a timeout of the statement or request.
    Timeout(String),
    /// A transient error the product documents as retryable (updates are retried once).
    Retryable(String),
    /// Any other error response; nothing was applied.
    Error(String),
    /// An update succeeded with an unexpected affected-row or update counter.
    Mismatch(String),
    /// Connection or protocol failure; the connection must be replaced.
    Broken(String),
}

/// Query and update texts read from the configuration directory.
#[derive(Clone, Debug)]
pub struct Texts {
    /// PostgreSQL P1 (recursive CTE), `$1`, `$2`.
    pub pg_p1: String,
    /// PostgreSQL P2 call of `connected_bibfs` (function defined by `function-p2.sql`).
    pub pg_p2: String,
    /// G1/G2 link, cut, batch insert, batch delete.
    pub pg_updates: [String; 4],
    /// G3 (feeder schema) link, cut, batch insert, batch delete.
    pub pg3_updates: [String; 4],
    /// Neo4j S1 query.
    pub cy_query: String,
    /// Neo4j link, cut, batch.
    pub cy_updates: [String; 3],
    /// GDS project, mutate, drop, query.
    pub gds: [String; 4],
}

fn strip(text: &str, comment: &str) -> String {
    text.lines()
        .filter(|l| !l.trim_start().starts_with(comment))
        .collect::<Vec<_>>()
        .join("\n")
}

fn statements(text: &str, comment: &str) -> Vec<String> {
    strip(text, comment)
        .split(';')
        .map(|s| s.trim().to_string())
        .filter(|s| !s.is_empty())
        .collect()
}

impl Texts {
    /// Reads every text from `config` (the campaign's `config/` directory).
    ///
    /// # Errors
    /// Returns an error if a file is missing or does not have the expected statements.
    pub fn load(config: &Path) -> Result<Self, String> {
        let read = |p: &str| {
            std::fs::read_to_string(config.join(p))
                .map_err(|e| format!("{}: {e}", config.join(p).display()))
        };
        let pg = statements(&read("postgresql/updates.sql")?, "--");
        let pg3 = statements(&read("postgresql/updates-g3.sql")?, "--");
        let pick4 = |v: &[String], f: &str| -> Result<[String; 4], String> {
            // link, cut, BEGIN, batch insert, batch delete, COMMIT
            if v.len() != 6 || v[2] != "BEGIN" || v[5] != "COMMIT" {
                return Err(format!(
                    "{f}: expected link, cut, BEGIN, insert, delete, COMMIT"
                ));
            }
            Ok([v[0].clone(), v[1].clone(), v[3].clone(), v[4].clone()])
        };
        let cy = statements(&read("neo4j/updates.cypher")?, "//");
        let gds = statements(&read("neo4j/gds-refresh.cypher")?, "//");
        if cy.len() != 3 || gds.len() != 4 {
            return Err("neo4j/updates.cypher or gds-refresh.cypher: unexpected statements".into());
        }
        Ok(Self {
            pg_p1: strip(&read("postgresql/query-p1.sql")?, "--")
                .trim()
                .trim_end_matches(';')
                .to_string(),
            pg_p2: "SELECT connected_bibfs($1, $2)".to_string(),
            pg_updates: pick4(&pg, "updates.sql")?,
            pg3_updates: pick4(&pg3, "updates-g3.sql")?,
            cy_query: strip(&read("neo4j/query-s1-shortest.cypher")?, "//")
                .trim()
                .to_string(),
            cy_updates: [cy[0].clone(), cy[1].clone(), cy[2].clone()],
            gds: [
                gds[0].clone(),
                gds[1].clone(),
                gds[2].clone(),
                gds[3].clone(),
            ],
        })
    }
}

/// The current and retired GDS generations (N4J-GDS, PLAN.md 5.4). Queries pin the current
/// generation by reference count; the refresher swaps it atomically and drops a retired one when
/// no query on it is in flight.
#[derive(Debug)]
pub struct Generations {
    current: RwLock<Arc<Generation>>,
    /// Set to pause the refresher (stage L "paused" variant).
    pub paused: AtomicBool,
    /// Set to stop the refresher.
    pub stop: AtomicBool,
}

/// One GDS in-memory graph with its in-flight query count.
#[derive(Debug)]
pub struct Generation {
    /// Graph name.
    pub name: String,
    /// Queries in flight on it.
    pub inflight: AtomicUsize,
}

impl Generations {
    /// Starts with generation `name`.
    pub fn new(name: &str) -> Self {
        Self {
            current: RwLock::new(Arc::new(Generation {
                name: name.into(),
                inflight: AtomicUsize::new(0),
            })),
            paused: AtomicBool::new(false),
            stop: AtomicBool::new(false),
        }
    }

    /// Pins the current generation.
    pub fn pin(&self) -> Arc<Generation> {
        let g = self.current.read().expect("lock").clone();
        g.inflight.fetch_add(1, Ordering::SeqCst);
        g
    }

    /// Makes `name` current and returns the retired generation.
    pub fn swap(&self, name: &str) -> Arc<Generation> {
        let new = Arc::new(Generation {
            name: name.into(),
            inflight: AtomicUsize::new(0),
        });
        std::mem::replace(&mut *self.current.write().expect("lock"), new)
    }
}

/// Which PostgreSQL schema and query an adapter uses.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum PgFlavor {
    /// G1/G2 tables, P1 recursive CTE.
    P1,
    /// G1 tables, P2 PL/pgSQL bidirectional BFS (PG-BFS stages).
    P2,
    /// G3 feeder schema; updates only.
    Feeder,
}

/// How to reach one product.
#[derive(Clone, Debug)]
pub enum Endpoint {
    /// Knotrel at `host:port`.
    Knotrel(String),
    /// PostgreSQL connection string and flavor.
    Pg(String, PgFlavor),
    /// Neo4j Bolt `host:port` and database; with `Some`, queries read GDS labels.
    Neo4j(String, String, Option<Arc<Generations>>),
}

/// A PostgreSQL connection with its prepared statements.
pub struct PgConn {
    client: Client,
    query: Option<Statement>,
    link: Statement,
    cut: Statement,
    batch_ins: Statement,
    batch_del: Statement,
    flavor: PgFlavor,
    _task: tokio::task::JoinHandle<()>,
}

/// How a request still in flight at its deadline is cancelled (protocol r5, D-PG1M: one policy,
/// each product's own mechanism).
///
/// - **PostgreSQL:** a protocol cancel request (`CancelRequest` on a separate short connection, as
///   `pg_cancel_backend` does); the statement ends with SQLSTATE 57014 and the connection stays.
/// - **Neo4j:** Bolt `RESET` on the same connection, which interrupts the running transaction; the
///   connection stays.
/// - **Knotrel:** HTTP/1.1 has no in-band cancel; the client closes the connection, the only cancel
///   an HTTP/1.1 client has.
pub enum Canceller {
    /// PostgreSQL cancel request.
    Pg(tokio_postgres::CancelToken),
    /// Bolt `RESET`.
    Bolt(BoltCanceller),
    /// Close the connection.
    Close,
}

impl Canceller {
    /// Sends the cancel. Returns `false` if it could not be sent, or if the mechanism is closing
    /// the connection (the caller then drops it).
    pub async fn send(&self) -> bool {
        match self {
            Canceller::Pg(t) => t.cancel_query(NoTls).await.is_ok(),
            Canceller::Bolt(b) => b.reset().await.is_ok(),
            Canceller::Close => false,
        }
    }
}

/// Holds one in-flight query on a GDS generation and releases it on drop, also when the request
/// future is dropped before it completes.
struct PinGuard(Arc<Generation>);

impl Drop for PinGuard {
    fn drop(&mut self) {
        self.0.inflight.fetch_sub(1, Ordering::SeqCst);
    }
}

/// An open connection of one adapter.
pub enum Conn {
    /// Knotrel.
    Knotrel(HttpConn),
    /// PostgreSQL.
    Pg(Box<PgConn>),
    /// Neo4j, with GDS generations for N4J-GDS queries.
    Neo4j(BoltConn, Option<Arc<Generations>>),
}

/// Maps an error of a PostgreSQL update: a unique violation (23505) means the link named an edge
/// that is already present, which is a wrong update, so it is a `Mismatch` like a cut that deletes no
/// row. Every other error maps as in [`pg_err`].
fn pg_upd_err(e: tokio_postgres::Error) -> ReqError {
    match e.as_db_error() {
        Some(db) if db.code().code() == "23505" => {
            ReqError::Mismatch(format!("23505 {}", db.message()))
        }
        _ => pg_err(e),
    }
}

fn pg_err(e: tokio_postgres::Error) -> ReqError {
    if let Some(db) = e.as_db_error() {
        let code = db.code().code();
        let msg = format!("{code} {}", db.message());
        return match code {
            "40001" | "40P01" => ReqError::Retryable(msg),
            "57014" => ReqError::Timeout(msg),
            _ => ReqError::Error(msg),
        };
    }
    if e.is_closed() {
        ReqError::Broken(e.to_string())
    } else {
        ReqError::Error(e.to_string())
    }
}

fn bolt_err(e: RunError) -> ReqError {
    match e {
        RunError::Failure(f) if f.transient() => {
            ReqError::Retryable(format!("{} {}", f.code, f.message))
        }
        RunError::Failure(f)
            if f.code.contains("TransactionTimedOut") || f.code.contains("Timeout") =>
        {
            ReqError::Timeout(format!("{} {}", f.code, f.message))
        }
        RunError::Failure(f) => ReqError::Error(format!("{} {}", f.code, f.message)),
        RunError::Io(e) => ReqError::Broken(e.to_string()),
    }
}

fn split(ups: &[Upd]) -> (Vec<i64>, Vec<i64>, Vec<i64>, Vec<i64>) {
    let (mut ls, mut lt, mut cs, mut ct) = (vec![], vec![], vec![], vec![]);
    for Upd(k, s, t) in ups {
        let (a, b) = if *k == UpdKind::Link {
            (&mut ls, &mut lt)
        } else {
            (&mut cs, &mut ct)
        };
        a.push(*s as i64);
        b.push(*t as i64);
    }
    (ls, lt, cs, ct)
}

fn op_name(k: UpdKind) -> &'static str {
    match k {
        UpdKind::Link => "link",
        UpdKind::Cut => "cut",
    }
}

fn params<const N: usize>(pairs: [(&str, Value); N]) -> BTreeMap<String, Value> {
    pairs.into_iter().map(|(k, v)| (k.to_string(), v)).collect()
}

impl Conn {
    /// The cancel mechanism for this connection's next request (see [`Canceller`]).
    pub fn canceller(&self) -> Canceller {
        match self {
            Conn::Knotrel(_) => Canceller::Close,
            Conn::Pg(p) => Canceller::Pg(p.client.cancel_token()),
            Conn::Neo4j(c, _) => Canceller::Bolt(c.canceller()),
        }
    }

    /// Opens a connection to `ep` and prepares its statements (untimed setup).
    pub async fn open(ep: &Endpoint, texts: &Texts) -> Result<Self, String> {
        match ep {
            Endpoint::Knotrel(addr) => HttpConn::connect(addr)
                .await
                .map(Conn::Knotrel)
                .map_err(|e| format!("knotrel {addr}: {e}")),
            Endpoint::Pg(dsn, flavor) => {
                let (client, conn) = tokio_postgres::connect(dsn, NoTls)
                    .await
                    .map_err(|e| format!("postgres: {e}"))?;
                let task = tokio::spawn(async move {
                    let _ = conn.await;
                });
                client
                    .batch_execute("SET statement_timeout = '2s'")
                    .await
                    .map_err(|e| format!("postgres: {e}"))?;
                let u = if *flavor == PgFlavor::Feeder {
                    &texts.pg3_updates
                } else {
                    &texts.pg_updates
                };
                let prep = |sql: String| {
                    let client = &client;
                    async move {
                        client
                            .prepare(&sql)
                            .await
                            .map_err(|e| format!("postgres prepare: {e}"))
                    }
                };
                let query = match flavor {
                    PgFlavor::P1 => Some(prep(texts.pg_p1.clone()).await?),
                    PgFlavor::P2 => Some(prep(texts.pg_p2.clone()).await?),
                    PgFlavor::Feeder => None,
                };
                let link = prep(u[0].clone()).await?;
                let cut = prep(u[1].clone()).await?;
                let batch_ins = prep(u[2].clone()).await?;
                // The reviewed batch is one transaction whose delete reads $3 and $4 (the insert
                // reads $1 and $2). Prepared on its own, the delete declares all four parameters,
                // so the text stays exactly the reviewed one; $1 and $2 are passed empty.
                let a8 = tokio_postgres::types::Type::INT8_ARRAY;
                let batch_del = client
                    .prepare_typed(&u[3], &[a8.clone(), a8.clone(), a8.clone(), a8])
                    .await
                    .map_err(|e| format!("postgres prepare: {e}"))?;
                Ok(Conn::Pg(Box::new(PgConn {
                    client,
                    query,
                    link,
                    cut,
                    batch_ins,
                    batch_del,
                    flavor: *flavor,
                    _task: task,
                })))
            }
            Endpoint::Neo4j(addr, db, gens) => {
                BoltConn::connect(addr, db, concat!("xcomp/", env!("CARGO_PKG_VERSION")))
                    .await
                    .map(|c| Conn::Neo4j(c, gens.clone()))
                    .map_err(|e| format!("neo4j {addr}: {e}"))
            }
        }
    }

    /// One connectivity query.
    pub async fn query(&mut self, texts: &Texts, a: u64, b: u64) -> Result<bool, ReqError> {
        match self {
            Conn::Knotrel(h) => {
                let body =
                    json!({"op": "connected", "source": a.to_string(), "target": b.to_string()})
                        .to_string();
                let r = h
                    .request("POST", "/v1/operations", Some(body.as_bytes()))
                    .await
                    .map_err(|e| ReqError::Broken(e.to_string()))?;
                let v: Json =
                    serde_json::from_slice(&r.body).map_err(|e| ReqError::Broken(e.to_string()))?;
                match (r.status, v["connected"].as_bool()) {
                    (200, Some(c)) => Ok(c),
                    _ => Err(knotrel_err(r.status, &v)),
                }
            }
            Conn::Pg(p) => {
                let st = p
                    .query
                    .as_ref()
                    .ok_or_else(|| ReqError::Error("no query on this flavor".into()))?;
                let row = p
                    .client
                    .query_one(st, &[&(a as i64), &(b as i64)])
                    .await
                    .map_err(pg_err)?;
                row.try_get::<_, bool>(0)
                    .map_err(|e| ReqError::Error(e.to_string()))
            }
            Conn::Neo4j(c, gens) => {
                let pinned = gens.as_ref().map(|g| PinGuard(g.pin()));
                let (text, mut p) = match &pinned {
                    Some(g) => (
                        &texts.gds[3],
                        params([("g", Value::String(g.0.name.clone()))]),
                    ),
                    None => (&texts.cy_query, BTreeMap::new()),
                };
                p.insert("a".into(), Value::Int(a as i64));
                p.insert("b".into(), Value::Int(b as i64));
                let r = c.run(text, p, Some(MEASURED_TIMEOUT_MS)).await;
                drop(pinned);
                let r = r.map_err(bolt_err)?;
                match r.records.first().and_then(|row| row.first()) {
                    Some(Value::Bool(x)) => Ok(*x),
                    other => Err(ReqError::Error(format!("unexpected answer {other:?}"))),
                }
            }
        }
    }

    /// Applies one unit of updates: a single update (one element) or a batch. Checks counters.
    pub async fn update(&mut self, texts: &Texts, ups: &[Upd]) -> Result<(), ReqError> {
        match self {
            Conn::Knotrel(h) => {
                let op = |u: &Upd| json!({"op": op_name(u.0), "source": u.1.to_string(), "target": u.2.to_string()});
                let (path, body) = if ups.len() == 1 {
                    ("/v1/operations", op(&ups[0]))
                } else {
                    (
                        "/v1/batch",
                        json!({"operations": ups.iter().map(op).collect::<Vec<_>>()}),
                    )
                };
                let r = h
                    .request("POST", path, Some(body.to_string().as_bytes()))
                    .await
                    .map_err(|e| ReqError::Broken(e.to_string()))?;
                let v: Json =
                    serde_json::from_slice(&r.body).map_err(|e| ReqError::Broken(e.to_string()))?;
                if r.status != 200 {
                    return Err(knotrel_err(r.status, &v));
                }
                let results: Vec<&Json> = if ups.len() == 1 {
                    vec![&v]
                } else {
                    v["results"]
                        .as_array()
                        .map(|a| a.iter().collect())
                        .unwrap_or_default()
                };
                if results.len() != ups.len()
                    || results.iter().any(|x| x["changed"].as_bool() != Some(true))
                {
                    return Err(ReqError::Mismatch(format!(
                        "unexpected results {}",
                        truncate(&v)
                    )));
                }
                Ok(())
            }
            Conn::Pg(p) => {
                if ups.len() == 1 {
                    let Upd(k, s, t) = ups[0];
                    let st = if k == UpdKind::Link { &p.link } else { &p.cut };
                    let n = p
                        .client
                        .execute(st, &[&(s as i64), &(t as i64)])
                        .await
                        .map_err(pg_upd_err)?;
                    return if n == 1 {
                        Ok(())
                    } else {
                        Err(ReqError::Mismatch(format!("{n} rows")))
                    };
                }
                let (ls, lt, cs, ct) = split(ups);
                let tx = p.client.transaction().await.map_err(pg_err)?;
                let ni = tx
                    .execute(&p.batch_ins, &[&ls, &lt])
                    .await
                    .map_err(pg_upd_err)?;
                let unused: Vec<i64> = Vec::new();
                let nd = tx
                    .execute(&p.batch_del, &[&unused, &unused, &cs, &ct])
                    .await
                    .map_err(pg_upd_err)?;
                // The counts are checked before COMMIT: a wrong batch is rolled back (the
                // transaction is dropped) instead of becoming durable and, in G3, replicated.
                if ni as usize != ls.len() || nd as usize != cs.len() {
                    return Err(ReqError::Mismatch(format!(
                        "inserted {ni}/{}, deleted {nd}/{} (rolled back)",
                        ls.len(),
                        cs.len()
                    )));
                }
                tx.commit().await.map_err(pg_err)?;
                Ok(())
            }
            Conn::Neo4j(c, _) => {
                let (text, p, links, cuts) = if ups.len() == 1 {
                    let Upd(k, s, t) = ups[0];
                    let text = if k == UpdKind::Link {
                        &texts.cy_updates[0]
                    } else {
                        &texts.cy_updates[1]
                    };
                    let p = params([("s", Value::Int(s as i64)), ("t", Value::Int(t as i64))]);
                    (
                        text,
                        p,
                        i64::from(k == UpdKind::Link),
                        i64::from(k == UpdKind::Cut),
                    )
                } else {
                    let list = ups
                        .iter()
                        .map(|Upd(k, s, t)| {
                            Value::map([
                                ("op", Value::String(op_name(*k).into())),
                                ("s", Value::Int(*s as i64)),
                                ("t", Value::Int(*t as i64)),
                            ])
                        })
                        .collect();
                    let links = ups.iter().filter(|u| u.0 == UpdKind::Link).count() as i64;
                    (
                        &texts.cy_updates[2],
                        params([("ops", Value::List(list))]),
                        links,
                        ups.len() as i64 - links,
                    )
                };
                let r = c
                    .run(text, p, Some(MEASURED_TIMEOUT_MS))
                    .await
                    .map_err(bolt_err)?;
                let (cr, de) = (
                    r.counter("relationships-created"),
                    r.counter("relationships-deleted"),
                );
                if (cr, de) != (links, cuts) {
                    return Err(ReqError::Mismatch(format!(
                        "created {cr}/{links}, deleted {de}/{cuts}"
                    )));
                }
                Ok(())
            }
        }
    }

    /// Untimed rewind helper: makes edge `(s, t)` present or absent whatever its current state.
    pub async fn set_edge(
        &mut self,
        texts: &Texts,
        s: u64,
        t: u64,
        present: bool,
    ) -> Result<(), ReqError> {
        match self {
            Conn::Knotrel(h) => {
                let body = json!({"op": if present {"link"} else {"cut"}, "source": s.to_string(), "target": t.to_string()});
                let r = h
                    .request("POST", "/v1/operations", Some(body.to_string().as_bytes()))
                    .await
                    .map_err(|e| ReqError::Broken(e.to_string()))?;
                if r.status == 200 {
                    Ok(())
                } else {
                    Err(ReqError::Error(format!("status {}", r.status)))
                }
            }
            Conn::Pg(p) => {
                let table = if p.flavor == PgFlavor::Feeder {
                    "knotrel_graph.edges"
                } else {
                    "edges"
                };
                let sql = if present {
                    if p.flavor == PgFlavor::Feeder {
                        format!(
                            "INSERT INTO {table} (source, target, enabled) VALUES ($1, $2, true) ON CONFLICT DO NOTHING"
                        )
                    } else {
                        format!(
                            "INSERT INTO {table} (source, target) VALUES ($1, $2) ON CONFLICT DO NOTHING"
                        )
                    }
                } else {
                    format!("DELETE FROM {table} WHERE source = $1 AND target = $2")
                };
                p.client
                    .execute(&sql, &[&(s as i64), &(t as i64)])
                    .await
                    .map_err(pg_err)?;
                Ok(())
            }
            Conn::Neo4j(c, _) => {
                let text = if present {
                    "MATCH (a:V {id: $s}), (b:V {id: $t}) MERGE (a)-[:E]->(b)"
                } else {
                    texts.cy_updates[1].as_str()
                };
                let p = params([("s", Value::Int(s as i64)), ("t", Value::Int(t as i64))]);
                c.run(text, p, None).await.map_err(bolt_err)?;
                Ok(())
            }
        }
    }

    /// Exports the stored edge set as sorted `source,target` lines (PostgreSQL, Neo4j). Untimed.
    pub async fn export_edges(&mut self) -> Result<String, String> {
        match self {
            Conn::Knotrel(_) => {
                Err("Knotrel 1.7.0 has no edge export; use the sample check".into())
            }
            Conn::Pg(p) => {
                let sql = if p.flavor == PgFlavor::Feeder {
                    "COPY (SELECT source, target FROM knotrel_graph.edges WHERE enabled ORDER BY 1, 2) TO STDOUT WITH (FORMAT csv)"
                } else {
                    "COPY (SELECT source, target FROM edges ORDER BY 1, 2) TO STDOUT WITH (FORMAT csv)"
                };
                p.client
                    .batch_execute("SET statement_timeout = 0")
                    .await
                    .map_err(|e| e.to_string())?;
                let stream = p.client.copy_out(sql).await.map_err(|e| e.to_string())?;
                futures_util::pin_mut!(stream);
                let mut out = Vec::new();
                while let Some(chunk) = stream.next().await {
                    out.extend_from_slice(&chunk.map_err(|e| e.to_string())?);
                }
                p.client
                    .batch_execute("SET statement_timeout = '2s'")
                    .await
                    .map_err(|e| e.to_string())?;
                String::from_utf8(out).map_err(|e| e.to_string())
            }
            Conn::Neo4j(c, _) => {
                let r = c
                    .run(
                        "MATCH (a:V)-[:E]->(b:V) RETURN a.id, b.id",
                        BTreeMap::new(),
                        None,
                    )
                    .await
                    .map_err(|e| format!("{e:?}"))?;
                let mut rows: Vec<(i64, i64)> = r
                    .records
                    .iter()
                    .filter_map(|row| Some((row.first()?.as_i64()?, row.get(1)?.as_i64()?)))
                    .map(|(a, b)| (a.min(b), a.max(b)))
                    .collect();
                rows.sort_unstable();
                Ok(rows.iter().map(|(a, b)| format!("{a},{b}\n")).collect())
            }
        }
    }

    /// Knotrel `GET /v1/stats` (untimed).
    pub async fn knotrel_stats(&mut self) -> Result<Json, String> {
        match self {
            Conn::Knotrel(h) => {
                let r = h
                    .request("GET", "/v1/stats", None)
                    .await
                    .map_err(|e| e.to_string())?;
                serde_json::from_slice(&r.body).map_err(|e| e.to_string())
            }
            _ => Err("not a Knotrel connection".into()),
        }
    }

    /// Runs an untimed Cypher statement (GDS refresher). Returns the run result's records.
    pub async fn cypher(
        &mut self,
        text: &str,
        p: BTreeMap<String, Value>,
    ) -> Result<Vec<Vec<Value>>, String> {
        match self {
            Conn::Neo4j(c, _) => c
                .run(text, p, None)
                .await
                .map(|r| r.records)
                .map_err(|e| format!("{e:?}")),
            _ => Err("not a Neo4j connection".into()),
        }
    }
}

fn truncate(v: &Json) -> String {
    let s = v.to_string();
    s.chars().take(200).collect()
}

fn knotrel_err(status: u16, v: &Json) -> ReqError {
    let code = v["code"].as_str().unwrap_or("");
    let msg = format!("{status} {code}");
    match (status, code) {
        (503, "busy") => ReqError::Retryable(msg),
        (503, "request_timeout") => ReqError::Timeout(msg),
        _ => ReqError::Error(msg),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn texts_load_from_the_campaign_config() {
        let dir = Path::new(env!("CARGO_MANIFEST_DIR"))
            .join("../../results/ext-connectivity-v1.7.0/config");
        let t = Texts::load(&dir).unwrap();
        assert!(t.pg_p1.starts_with("WITH RECURSIVE reach(n) AS ("));
        assert!(
            t.pg_p1
                .ends_with("SELECT EXISTS (SELECT 1 FROM reach WHERE n = $2::bigint)")
        );
        assert_eq!(
            t.pg_updates[0],
            "INSERT INTO edges (source, target) VALUES ($1, $2)"
        );
        assert!(
            t.pg_updates[3]
                .starts_with("DELETE FROM edges e USING unnest($3::bigint[], $4::bigint[])")
        );
        assert!(t.pg3_updates[0].contains("knotrel_graph.edges"));
        assert!(
            t.cy_query
                .starts_with("CYPHER 25\nMATCH (a:V {id: $a}), (b:V {id: $b})")
        );
        assert!(t.cy_updates[2].starts_with("UNWIND $ops AS o"));
        assert!(t.gds[0].starts_with("CALL gds.graph.project($g"));
        assert!(t.gds[3].contains("gds.util.nodeProperty($g, a, 'comp')"));
    }

    #[test]
    fn generations_pin_and_swap() {
        let g = Generations::new("g0");
        let p = g.pin();
        let old = g.swap("g1");
        assert_eq!(old.name, "g0");
        assert_eq!(old.inflight.load(Ordering::SeqCst), 1);
        p.inflight.fetch_sub(1, Ordering::SeqCst);
        assert_eq!(old.inflight.load(Ordering::SeqCst), 0);
        assert_eq!(g.pin().name, "g1");
    }
}
