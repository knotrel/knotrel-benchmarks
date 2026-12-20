//! A minimal Bolt 5 client (PackStream encoding, chunked framing, auto-commit `RUN` + `PULL`), for
//! the Neo4j adapter.
//!
//! No official Neo4j driver exists for Rust (PLAN.md section 17, step 2). Instead of a community
//! driver this module implements the small part of the protocol the comparison needs, so every
//! request is exactly one pipelined `RUN` + `PULL` exchange with no hidden round trip, and the
//! per-transaction timeout (`tx_timeout`, 2 s for measured statements) is set explicitly. Decision
//! D7 still applies: before the freeze its round trip is compared with Neo4j's official Java driver,
//! and the adapter moves to that driver if it is more than 20 % slower.
//!
//! Supported: protocol versions 5.0–5.8 (handshake proposal `5.8` with range 8), authentication
//! scheme `none` (the arm runs with authentication disabled on loopback), values null, boolean,
//! integer, float, string, list, map and opaque structures. Each auto-commit `RUN` is its own
//! transaction, which is what a batch statement (`UNWIND`) needs as well.

use std::collections::BTreeMap;
use std::sync::Arc;
use std::sync::atomic::{AtomicBool, Ordering};

use tokio::io::{AsyncReadExt, AsyncWriteExt};
use tokio::net::TcpStream;
use tokio::net::tcp::{OwnedReadHalf, OwnedWriteHalf};
use tokio::sync::Mutex;

/// A PackStream value.
#[derive(Clone, Debug, PartialEq)]
pub enum Value {
    /// `null`.
    Null,
    /// Boolean.
    Bool(bool),
    /// 64-bit integer.
    Int(i64),
    /// 64-bit float.
    Float(f64),
    /// Byte array.
    Bytes(Vec<u8>),
    /// UTF-8 string.
    String(String),
    /// List.
    List(Vec<Value>),
    /// Map with string keys.
    Map(BTreeMap<String, Value>),
    /// A structure (signature, fields), e.g. a node or relationship.
    Struct(u8, Vec<Value>),
}

impl Value {
    /// A map value from pairs.
    pub fn map<const N: usize>(pairs: [(&str, Value); N]) -> Self {
        Value::Map(pairs.into_iter().map(|(k, v)| (k.to_string(), v)).collect())
    }

    /// The integer, if this is one.
    pub fn as_i64(&self) -> Option<i64> {
        match self {
            Value::Int(i) => Some(*i),
            _ => None,
        }
    }

    /// The map entry `key`, if this is a map.
    pub fn get(&self, key: &str) -> Option<&Value> {
        match self {
            Value::Map(m) => m.get(key),
            _ => None,
        }
    }
}

fn enc_size(out: &mut Vec<u8>, tiny: u8, small: u8, n: usize) {
    if n < 16 {
        out.push(tiny | n as u8);
    } else if n < 0x100 {
        out.extend([small, n as u8]);
    } else if n < 0x1_0000 {
        out.push(small + 1);
        out.extend((n as u16).to_be_bytes());
    } else {
        out.push(small + 2);
        out.extend((n as u32).to_be_bytes());
    }
}

/// Appends the PackStream encoding of `v` to `out`.
pub fn encode(v: &Value, out: &mut Vec<u8>) {
    match v {
        Value::Null => out.push(0xC0),
        Value::Bool(b) => out.push(if *b { 0xC3 } else { 0xC2 }),
        Value::Int(i) => {
            let i = *i;
            if (-16..=127).contains(&i) {
                out.push(i as i8 as u8);
            } else if i8::try_from(i).is_ok() {
                out.extend([0xC8, i as i8 as u8]);
            } else if i16::try_from(i).is_ok() {
                out.push(0xC9);
                out.extend((i as i16).to_be_bytes());
            } else if i32::try_from(i).is_ok() {
                out.push(0xCA);
                out.extend((i as i32).to_be_bytes());
            } else {
                out.push(0xCB);
                out.extend(i.to_be_bytes());
            }
        }
        Value::Float(f) => {
            out.push(0xC1);
            out.extend(f.to_be_bytes());
        }
        Value::Bytes(b) => {
            let n = b.len();
            if n < 0x100 {
                out.extend([0xCC, n as u8]);
            } else if n < 0x1_0000 {
                out.push(0xCD);
                out.extend((n as u16).to_be_bytes());
            } else {
                out.push(0xCE);
                out.extend((n as u32).to_be_bytes());
            }
            out.extend(b);
        }
        Value::String(s) => {
            enc_size(out, 0x80, 0xD0, s.len());
            out.extend(s.as_bytes());
        }
        Value::List(l) => {
            enc_size(out, 0x90, 0xD4, l.len());
            for x in l {
                encode(x, out);
            }
        }
        Value::Map(m) => {
            enc_size(out, 0xA0, 0xD8, m.len());
            for (k, x) in m {
                encode(&Value::String(k.clone()), out);
                encode(x, out);
            }
        }
        Value::Struct(sig, fields) => {
            out.push(0xB0 | fields.len() as u8);
            out.push(*sig);
            for x in fields {
                encode(x, out);
            }
        }
    }
}

fn err(msg: impl Into<String>) -> std::io::Error {
    std::io::Error::new(std::io::ErrorKind::InvalidData, msg.into())
}

/// Decodes one value from the front of `b`, advancing it.
pub fn decode(b: &mut &[u8]) -> std::io::Result<Value> {
    fn take<'a>(b: &mut &'a [u8], n: usize) -> std::io::Result<&'a [u8]> {
        if b.len() < n {
            return Err(err("truncated PackStream value"));
        }
        let (h, t) = b.split_at(n);
        *b = t;
        Ok(h)
    }
    fn len(b: &mut &[u8], bytes: usize) -> std::io::Result<usize> {
        let h = take(b, bytes)?;
        Ok(h.iter().fold(0usize, |acc, x| (acc << 8) | usize::from(*x)))
    }
    let m = take(b, 1)?[0];
    let collection = |b: &mut &[u8], n: usize, kind: u8| -> std::io::Result<Value> {
        match kind {
            0 => Ok(Value::String(
                String::from_utf8(take(b, n)?.to_vec()).map_err(|_| err("invalid UTF-8"))?,
            )),
            1 => (0..n)
                .map(|_| decode(b))
                .collect::<Result<_, _>>()
                .map(Value::List),
            _ => {
                let mut map = BTreeMap::new();
                for _ in 0..n {
                    let Value::String(k) = decode(b)? else {
                        return Err(err("map key is not a string"));
                    };
                    map.insert(k, decode(b)?);
                }
                Ok(Value::Map(map))
            }
        }
    };
    Ok(match m {
        0x00..=0x7F => Value::Int(i64::from(m)),
        0xF0..=0xFF => Value::Int(i64::from(m as i8)),
        0xC0 => Value::Null,
        0xC2 => Value::Bool(false),
        0xC3 => Value::Bool(true),
        0xC8 => Value::Int(i64::from(take(b, 1)?[0] as i8)),
        0xC9 => Value::Int(i64::from(i16::from_be_bytes(
            take(b, 2)?.try_into().expect("2"),
        ))),
        0xCA => Value::Int(i64::from(i32::from_be_bytes(
            take(b, 4)?.try_into().expect("4"),
        ))),
        0xCB => Value::Int(i64::from_be_bytes(take(b, 8)?.try_into().expect("8"))),
        0xC1 => Value::Float(f64::from_be_bytes(take(b, 8)?.try_into().expect("8"))),
        0xCC..=0xCE => {
            let n = len(b, 1 << (m - 0xCC))?;
            Value::Bytes(take(b, n)?.to_vec())
        }
        0x80..=0x8F => collection(b, usize::from(m & 0x0F), 0)?,
        0x90..=0x9F => collection(b, usize::from(m & 0x0F), 1)?,
        0xA0..=0xAF => collection(b, usize::from(m & 0x0F), 2)?,
        0xD0..=0xD2 => {
            let n = len(b, 1 << (m - 0xD0))?;
            collection(b, n, 0)?
        }
        0xD4..=0xD6 => {
            let n = len(b, 1 << (m - 0xD4))?;
            collection(b, n, 1)?
        }
        0xD8..=0xDA => {
            let n = len(b, 1 << (m - 0xD8))?;
            collection(b, n, 2)?
        }
        0xB0..=0xBF => {
            let n = usize::from(m & 0x0F);
            let sig = take(b, 1)?[0];
            Value::Struct(sig, (0..n).map(|_| decode(b)).collect::<Result<_, _>>()?)
        }
        other => return Err(err(format!("unsupported PackStream marker {other:#x}"))),
    })
}

const HELLO: u8 = 0x01;
const GOODBYE: u8 = 0x02;
const RESET: u8 = 0x0F;
const RUN: u8 = 0x10;
const PULL: u8 = 0x3F;
const LOGON: u8 = 0x6A;
const SUCCESS: u8 = 0x70;
const RECORD: u8 = 0x71;
const IGNORED: u8 = 0x7E;
const FAILURE: u8 = 0x7F;

/// A Neo4j error returned by the server.
#[derive(Clone, Debug)]
pub struct Failure {
    /// Neo4j status code, e.g. `Neo.TransientError.Transaction.DeadlockDetected`.
    pub code: String,
    /// Message.
    pub message: String,
}

impl Failure {
    /// Whether the server documents the error as retryable.
    pub fn transient(&self) -> bool {
        self.code.starts_with("Neo.TransientError.")
    }
}

/// Result of one statement.
#[derive(Debug)]
pub enum RunError {
    /// A server failure (the connection was reset and stays usable).
    Failure(Failure),
    /// Connection or protocol error (the connection is unusable).
    Io(std::io::Error),
}

impl From<std::io::Error> for RunError {
    fn from(e: std::io::Error) -> Self {
        RunError::Io(e)
    }
}

/// Records and summary metadata of one statement.
#[derive(Debug, Default)]
pub struct RunResult {
    /// Records, each a list of field values.
    pub records: Vec<Vec<Value>>,
    /// Metadata of the final `SUCCESS` (holds `stats` for updates).
    pub summary: BTreeMap<String, Value>,
}

impl RunResult {
    /// An update counter from `stats` (absent counters are zero).
    pub fn counter(&self, name: &str) -> i64 {
        self.summary
            .get("stats")
            .and_then(|s| s.get(name))
            .and_then(Value::as_i64)
            .unwrap_or(0)
    }
}

/// One Bolt connection.
///
/// The write half is shared with a [`BoltCanceller`], so a `RESET` can be written while a request
/// waits for its response (cancel at the deadline, protocol r5 D-PG1M).
pub struct BoltConn {
    reader: OwnedReadHalf,
    writer: Arc<Mutex<OwnedWriteHalf>>,
    /// Set by a [`BoltCanceller`] after it wrote a `RESET` for the request in flight.
    reset_injected: Arc<AtomicBool>,
    /// Negotiated version (major, minor).
    pub version: (u8, u8),
    database: String,
    out: Vec<u8>,
    inbuf: Vec<u8>,
}

/// Cancels the request in flight on a [`BoltConn`] by writing `RESET`, the protocol's way to
/// interrupt a running transaction. The request's own read loop then consumes the responses of the
/// interrupted `RUN`/`PULL` and of the `RESET`, so the connection stays usable.
#[derive(Clone)]
pub struct BoltCanceller {
    writer: Arc<Mutex<OwnedWriteHalf>>,
    reset_injected: Arc<AtomicBool>,
}

impl BoltCanceller {
    /// Writes `RESET`. Call it only while a [`BoltConn::run`] of the same connection is pending
    /// and not being polled (the load tool's deadline path), then keep polling that `run`.
    ///
    /// # Errors
    /// Returns the write error; the connection should then be closed.
    pub async fn reset(&self) -> std::io::Result<()> {
        let mut msg = Vec::new();
        encode(&Value::Struct(RESET, vec![]), &mut msg);
        let mut out = (msg.len() as u16).to_be_bytes().to_vec();
        out.extend(msg);
        out.extend([0, 0]);
        self.writer.lock().await.write_all(&out).await?;
        self.reset_injected.store(true, Ordering::SeqCst);
        Ok(())
    }
}

impl BoltConn {
    /// Connects, negotiates 5.x and authenticates with scheme `none`.
    pub async fn connect(addr: &str, database: &str, agent: &str) -> std::io::Result<Self> {
        let mut stream = TcpStream::connect(addr).await?;
        stream.set_nodelay(true)?;
        let mut hs = vec![0x60, 0x60, 0xB0, 0x17];
        hs.extend([0x00, 0x08, 0x08, 0x05]); // 5.8 down to 5.0
        hs.extend([0u8; 12]);
        stream.write_all(&hs).await?;
        let mut v = [0u8; 4];
        stream.read_exact(&mut v).await?;
        if v[3] != 5 {
            return Err(err(format!(
                "server did not accept Bolt 5.x (answered {v:?})"
            )));
        }
        let (reader, writer) = stream.into_split();
        let mut c = Self {
            reader,
            writer: Arc::new(Mutex::new(writer)),
            reset_injected: Arc::new(AtomicBool::new(false)),
            version: (v[3], v[2]),
            database: database.to_string(),
            out: Vec::new(),
            inbuf: Vec::new(),
        };
        let mut hello = vec![
            ("user_agent", Value::String(agent.into())),
            (
                "bolt_agent",
                Value::map([("product", Value::String(agent.into()))]),
            ),
        ];
        if c.version.1 == 0 {
            hello.push(("scheme", Value::String("none".into())));
        }
        let hello = Value::Map(hello.into_iter().map(|(k, v)| (k.to_string(), v)).collect());
        c.queue(HELLO, vec![hello]);
        if c.version.1 >= 1 {
            c.queue(
                LOGON,
                vec![Value::map([("scheme", Value::String("none".into()))])],
            );
        }
        c.flush().await?;
        for _ in 0..(1 + usize::from(c.version.1 >= 1)) {
            let (sig, fields) = c.recv().await?;
            if sig != SUCCESS {
                return Err(err(format!("Bolt login failed: {fields:?}")));
            }
        }
        Ok(c)
    }

    fn queue(&mut self, sig: u8, fields: Vec<Value>) {
        let mut msg = Vec::new();
        encode(&Value::Struct(sig, fields), &mut msg);
        for chunk in msg.chunks(0xFFFF) {
            self.out.extend((chunk.len() as u16).to_be_bytes());
            self.out.extend(chunk);
        }
        self.out.extend([0, 0]);
    }

    async fn flush(&mut self) -> std::io::Result<()> {
        let out = std::mem::take(&mut self.out);
        self.writer.lock().await.write_all(&out).await
    }

    /// A handle that can cancel this connection's request in flight.
    pub fn canceller(&self) -> BoltCanceller {
        BoltCanceller {
            writer: self.writer.clone(),
            reset_injected: self.reset_injected.clone(),
        }
    }

    async fn need(&mut self, n: usize) -> std::io::Result<()> {
        let mut chunk = [0u8; 16384];
        while self.inbuf.len() < n {
            let k = self.reader.read(&mut chunk).await?;
            if k == 0 {
                return Err(std::io::Error::new(
                    std::io::ErrorKind::UnexpectedEof,
                    "Bolt connection closed",
                ));
            }
            self.inbuf.extend_from_slice(&chunk[..k]);
        }
        Ok(())
    }

    /// Reads one message (skipping empty NOOP chunks).
    async fn recv(&mut self) -> std::io::Result<(u8, Vec<Value>)> {
        let mut msg = Vec::new();
        loop {
            self.need(2).await?;
            let len = usize::from(u16::from_be_bytes([self.inbuf[0], self.inbuf[1]]));
            self.inbuf.drain(..2);
            if len == 0 {
                if msg.is_empty() {
                    continue; // NOOP between messages
                }
                break;
            }
            self.need(len).await?;
            msg.extend(self.inbuf.drain(..len));
        }
        let mut s = msg.as_slice();
        match decode(&mut s)? {
            Value::Struct(sig, fields) => Ok((sig, fields)),
            other => Err(err(format!("message is not a structure: {other:?}"))),
        }
    }

    /// Runs `query` with `params` as one auto-commit transaction, pipelining `RUN` and `PULL`.
    /// `tx_timeout_ms` sets the server-side transaction timeout (measured statements: 2000).
    pub async fn run(
        &mut self,
        query: &str,
        params: BTreeMap<String, Value>,
        tx_timeout_ms: Option<i64>,
    ) -> Result<RunResult, RunError> {
        self.reset_injected.store(false, Ordering::SeqCst);
        let mut extra = BTreeMap::new();
        extra.insert("db".to_string(), Value::String(self.database.clone()));
        if let Some(t) = tx_timeout_ms {
            extra.insert("tx_timeout".to_string(), Value::Int(t));
        }
        self.queue(
            RUN,
            vec![
                Value::String(query.into()),
                Value::Map(params),
                Value::Map(extra),
            ],
        );
        self.queue(PULL, vec![Value::map([("n", Value::Int(-1))])]);
        self.flush().await?;
        let mut result = RunResult::default();
        let mut failure: Option<Failure> = None;
        // Response to RUN.
        let (sig, fields) = self.recv().await?;
        match sig {
            SUCCESS => {}
            FAILURE => failure = Some(failure_of(&fields)),
            other => {
                return Err(RunError::Io(err(format!(
                    "unexpected message {other:#x} after RUN"
                ))));
            }
        }
        // Response to PULL: records then SUCCESS, or IGNORED after a failure.
        loop {
            let (sig, fields) = self.recv().await?;
            match sig {
                RECORD => {
                    if let Some(Value::List(v)) = fields.into_iter().next() {
                        result.records.push(v);
                    }
                }
                SUCCESS => {
                    if let Some(Value::Map(m)) = fields.into_iter().next() {
                        result.summary = m;
                    }
                    break;
                }
                FAILURE => {
                    failure = Some(failure_of(&fields));
                    break;
                }
                IGNORED => break,
                other => {
                    return Err(RunError::Io(err(format!(
                        "unexpected message {other:#x} after PULL"
                    ))));
                }
            }
        }
        if self.reset_injected.swap(false, Ordering::SeqCst) {
            // A canceller wrote RESET after RUN and PULL: its response follows theirs. After it the
            // connection is ready again, whatever RUN and PULL answered.
            loop {
                let (sig, fields) = self.recv().await?;
                match sig {
                    SUCCESS => break,
                    IGNORED | RECORD => continue,
                    FAILURE => return Err(RunError::Failure(failure_of(&fields))),
                    other => {
                        return Err(RunError::Io(err(format!(
                            "unexpected message {other:#x} after RESET"
                        ))));
                    }
                }
            }
            return match failure {
                Some(f) => Err(RunError::Failure(f)),
                None => Ok(result),
            };
        }
        if let Some(f) = failure {
            self.queue(RESET, vec![]);
            self.flush().await?;
            loop {
                let (sig, _) = self.recv().await?;
                if sig == SUCCESS {
                    break;
                }
                if sig != IGNORED {
                    return Err(RunError::Io(err("RESET failed")));
                }
            }
            return Err(RunError::Failure(f));
        }
        Ok(result)
    }

    /// Sends `GOODBYE` and closes the connection.
    pub async fn close(mut self) {
        self.queue(GOODBYE, vec![]);
        let _ = self.flush().await;
    }
}

fn failure_of(fields: &[Value]) -> Failure {
    let meta = fields.first();
    let s = |k: &str| {
        meta.and_then(|m| m.get(k)).and_then(|v| match v {
            Value::String(s) => Some(s.clone()),
            _ => None,
        })
    };
    Failure {
        code: s("code").or_else(|| s("neo4j_code")).unwrap_or_default(),
        message: s("message").unwrap_or_default(),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn packstream_roundtrip_covers_every_size_class() {
        let big_map: BTreeMap<String, Value> =
            (0..300).map(|i| (format!("k{i}"), Value::Int(i))).collect();
        let values = vec![
            Value::Null,
            Value::Bool(true),
            Value::Bool(false),
            Value::Int(0),
            Value::Int(-16),
            Value::Int(-17),
            Value::Int(127),
            Value::Int(128),
            Value::Int(-129),
            Value::Int(40_000),
            Value::Int(-3_000_000_000),
            Value::Int((1i64 << 62) + 12345),
            Value::Float(1.5),
            Value::String("x".repeat(15)),
            Value::String("y".repeat(200)),
            Value::String("z".repeat(70_000)),
            Value::Bytes(vec![1, 2, 3]),
            Value::List((0..20).map(Value::Int).collect()),
            Value::Map(big_map),
            Value::Struct(
                0x4E,
                vec![Value::Int(1), Value::List(vec![]), Value::map([])],
            ),
        ];
        for v in values {
            let mut buf = Vec::new();
            encode(&v, &mut buf);
            let mut s = buf.as_slice();
            assert_eq!(decode(&mut s).unwrap(), v);
            assert!(s.is_empty());
        }
    }

    #[test]
    fn known_encodings() {
        let mut b = Vec::new();
        encode(&Value::Int(-1), &mut b);
        encode(&Value::String("a".into()), &mut b);
        encode(&Value::map([("n", Value::Int(-1))]), &mut b);
        assert_eq!(b, vec![0xFF, 0x81, b'a', 0xA1, 0x81, b'n', 0xFF]);
    }

    #[test]
    fn transient_codes() {
        let f = Failure {
            code: "Neo.TransientError.Transaction.DeadlockDetected".into(),
            message: String::new(),
        };
        assert!(f.transient());
        let f = Failure {
            code: "Neo.ClientError.Statement.SyntaxError".into(),
            message: String::new(),
        };
        assert!(!f.transient());
    }
}
