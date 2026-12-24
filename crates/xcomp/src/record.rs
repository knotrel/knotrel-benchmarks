//! Per-request records written by the load tool and read by the oracle checks.
//!
//! # Format (`.rec`)
//!
//! An 8-byte magic `XCREC1\0\0`, then fixed 32-byte little-endian records:
//!
//! | Bytes | Field | Meaning |
//! | --- | --- | --- |
//! | 0..4 | `op` | index of the operation in its trace stage |
//! | 4 | `outcome` | [`Outcome`] |
//! | 5 | `flags` | bit 0: retried once; bit 1: answered `true`; bit 2: carries an answer |
//! | 6..8 | `client` | client, lane or connection number |
//! | 8..16 | `intended_ns` | intended send time, ns from the stage start (closed loop: the actual send) |
//! | 16..24 | `sent_ns` | actual send of the first attempt |
//! | 24..32 | `done_ns` | completion (response, error or timeout) |
//!
//! Latency is always `done_ns − intended_ns`, so open-loop queueing counts against the system
//! (PLAN.md section 8.2).

use std::io::{self, Read, Write};

/// File magic.
pub const MAGIC: &[u8; 8] = b"XCREC1\0\0";

/// Outcome of one request.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
#[repr(u8)]
pub enum Outcome {
    /// Success (and for updates, every affected-row or update counter as expected).
    Ok = 0,
    /// An error response; the product applied nothing (refusal or rolled-back transaction).
    Error = 1,
    /// No response within the 2 s budget, measured from the intended time; the outcome of an
    /// update is unknown.
    Timeout = 2,
    /// Not sent: 256 requests were already in flight at the intended time.
    NotSent = 3,
    /// Not sent because an earlier update on the same edge failed or timed out, so this one
    /// might no longer be valid.
    Skipped = 4,
    /// An update succeeded but its affected-row or update counter differed from the expected
    /// count: a correctness failure, outcome unknown.
    Mismatch = 5,
}

impl Outcome {
    /// Decodes a byte.
    pub fn from_u8(b: u8) -> Option<Self> {
        Some(match b {
            0 => Outcome::Ok,
            1 => Outcome::Error,
            2 => Outcome::Timeout,
            3 => Outcome::NotSent,
            4 => Outcome::Skipped,
            5 => Outcome::Mismatch,
            _ => return None,
        })
    }

    /// The name used in reports.
    pub fn name(self) -> &'static str {
        match self {
            Outcome::Ok => "ok",
            Outcome::Error => "error",
            Outcome::Timeout => "timeout",
            Outcome::NotSent => "not_sent",
            Outcome::Skipped => "skipped",
            Outcome::Mismatch => "mismatch",
        }
    }

    /// Whether an update with this outcome may have been applied without being acknowledged.
    pub fn uncertain(self) -> bool {
        matches!(self, Outcome::Timeout | Outcome::Mismatch)
    }
}

/// Flag: retried once after a retryable transient error.
pub const FLAG_RETRIED: u8 = 1;
/// Flag: the answer was `true`.
pub const FLAG_TRUE: u8 = 2;
/// Flag: the record carries an answer.
pub const FLAG_ANSWER: u8 = 4;
/// Flag (r5): the request was still in flight at its deadline, so the load tool cancelled it
/// (outcome `timeout`).
pub const FLAG_CANCELLED: u8 = 8;
/// Flag (r5): with [`FLAG_CANCELLED`], the connection was closed instead of reused: the product's
/// cancel is a close (Knotrel's HTTP), or the request had not ended within the grace period after
/// the cancel was sent. Without this flag a cancelled request ended within the grace period and its
/// connection was reused.
pub const FLAG_CANCEL_CLOSED: u8 = 16;

/// One request.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Record {
    /// Operation index in the stage.
    pub op: u32,
    /// Outcome.
    pub outcome: Outcome,
    /// Flags.
    pub flags: u8,
    /// Client, lane or connection.
    pub client: u16,
    /// Intended send time, ns from the stage start.
    pub intended_ns: u64,
    /// Actual first send, ns from the stage start.
    pub sent_ns: u64,
    /// Completion, ns from the stage start.
    pub done_ns: u64,
}

impl Record {
    /// The answer, if the record carries one.
    pub fn answer(&self) -> Option<bool> {
        (self.flags & FLAG_ANSWER != 0).then_some(self.flags & FLAG_TRUE != 0)
    }

    /// Latency from the intended send time, in ns.
    pub fn latency_ns(&self) -> u64 {
        self.done_ns.saturating_sub(self.intended_ns)
    }

    fn encode(&self) -> [u8; 32] {
        let mut b = [0u8; 32];
        b[0..4].copy_from_slice(&self.op.to_le_bytes());
        b[4] = self.outcome as u8;
        b[5] = self.flags;
        b[6..8].copy_from_slice(&self.client.to_le_bytes());
        b[8..16].copy_from_slice(&self.intended_ns.to_le_bytes());
        b[16..24].copy_from_slice(&self.sent_ns.to_le_bytes());
        b[24..32].copy_from_slice(&self.done_ns.to_le_bytes());
        b
    }

    fn decode(b: &[u8; 32]) -> io::Result<Self> {
        let u64_at = |i: usize| u64::from_le_bytes(b[i..i + 8].try_into().expect("8 bytes"));
        Ok(Self {
            op: u32::from_le_bytes(b[0..4].try_into().expect("4 bytes")),
            outcome: Outcome::from_u8(b[4])
                .ok_or_else(|| io::Error::new(io::ErrorKind::InvalidData, "bad outcome"))?,
            flags: b[5],
            client: u16::from_le_bytes(b[6..8].try_into().expect("2 bytes")),
            intended_ns: u64_at(8),
            sent_ns: u64_at(16),
            done_ns: u64_at(24),
        })
    }
}

/// Writes `records` with the magic.
pub fn write_records(mut w: impl Write, records: &[Record]) -> io::Result<()> {
    w.write_all(MAGIC)?;
    for r in records {
        w.write_all(&r.encode())?;
    }
    w.flush()
}

/// Reads a whole `.rec` stream.
pub fn read_records(mut r: impl Read) -> io::Result<Vec<Record>> {
    let mut magic = [0u8; 8];
    r.read_exact(&mut magic)?;
    if &magic != MAGIC {
        return Err(io::Error::new(
            io::ErrorKind::InvalidData,
            "not a .rec file",
        ));
    }
    let mut data = Vec::new();
    r.read_to_end(&mut data)?;
    if !data.len().is_multiple_of(32) {
        return Err(io::Error::new(
            io::ErrorKind::InvalidData,
            "truncated .rec file",
        ));
    }
    data.as_chunks::<32>()
        .0
        .iter()
        .map(Record::decode)
        .collect()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn roundtrip() {
        let recs = vec![
            Record {
                op: 7,
                outcome: Outcome::Ok,
                flags: FLAG_ANSWER | FLAG_TRUE,
                client: 3,
                intended_ns: 10,
                sent_ns: 12,
                done_ns: 99,
            },
            Record {
                op: u32::MAX,
                outcome: Outcome::Mismatch,
                flags: FLAG_RETRIED,
                client: u16::MAX,
                intended_ns: u64::MAX - 1,
                sent_ns: 0,
                done_ns: u64::MAX,
            },
        ];
        let mut buf = Vec::new();
        write_records(&mut buf, &recs).unwrap();
        assert_eq!(buf.len(), 8 + 64);
        assert_eq!(read_records(&buf[..]).unwrap(), recs);
        assert_eq!(recs[0].answer(), Some(true));
        assert_eq!(recs[1].answer(), None);
        assert_eq!(recs[0].latency_ns(), 89);
        assert!(read_records(&buf[..41]).is_err());
    }
}
