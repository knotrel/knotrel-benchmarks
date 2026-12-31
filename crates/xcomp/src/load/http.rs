//! A minimal HTTP/1.1 client over one keep-alive TCP connection, for the Knotrel adapter.
//!
//! The load tool controls every connection itself (PLAN.md 8.1: at most 64 connections), so it
//! needs no pool and no TLS. One request is in flight per connection (no pipelining), as with the
//! other products' drivers. Bodies with `Content-Length` and `chunked` transfer coding are read;
//! `Connection: close` ends the connection after the response.

use tokio::io::{AsyncReadExt, AsyncWriteExt};
use tokio::net::TcpStream;

/// A response.
#[derive(Debug)]
pub struct Response {
    /// Status code.
    pub status: u16,
    /// Body bytes.
    pub body: Vec<u8>,
}

/// One HTTP/1.1 connection.
pub struct HttpConn {
    stream: TcpStream,
    host: String,
    buf: Vec<u8>,
    closed: bool,
}

fn bad(msg: &str) -> std::io::Error {
    std::io::Error::new(std::io::ErrorKind::InvalidData, msg.to_string())
}

impl HttpConn {
    /// Connects to `addr` (`host:port`) with `TCP_NODELAY`.
    pub async fn connect(addr: &str) -> std::io::Result<Self> {
        let stream = TcpStream::connect(addr).await?;
        stream.set_nodelay(true)?;
        Ok(Self {
            stream,
            host: addr.to_string(),
            buf: Vec::with_capacity(8192),
            closed: false,
        })
    }

    /// Whether the server closed the connection (`Connection: close`).
    pub fn closed(&self) -> bool {
        self.closed
    }

    /// Sends one request and reads its response.
    pub async fn request(
        &mut self,
        method: &str,
        path: &str,
        body: Option<&[u8]>,
    ) -> std::io::Result<Response> {
        self.send(method, path, "application/json", body).await
    }

    /// Sends one `POST` whose body has the content type `kind`, and reads its response.
    pub async fn request_as(
        &mut self,
        kind: &str,
        path: &str,
        body: &[u8],
    ) -> std::io::Result<Response> {
        self.send("POST", path, kind, Some(body)).await
    }

    async fn send(
        &mut self,
        method: &str,
        path: &str,
        kind: &str,
        body: Option<&[u8]>,
    ) -> std::io::Result<Response> {
        let mut head = format!("{method} {path} HTTP/1.1\r\nHost: {}\r\n", self.host);
        if let Some(b) = body {
            head.push_str(&format!("Content-Type: {kind}\r\n"));
            head.push_str(&format!("Content-Length: {}\r\n", b.len()));
        }
        head.push_str("\r\n");
        let mut msg = head.into_bytes();
        if let Some(b) = body {
            msg.extend_from_slice(b);
        }
        self.stream.write_all(&msg).await?;
        self.read_response().await
    }

    async fn fill(&mut self) -> std::io::Result<()> {
        let mut chunk = [0u8; 16384];
        let n = self.stream.read(&mut chunk).await?;
        if n == 0 {
            return Err(std::io::Error::new(
                std::io::ErrorKind::UnexpectedEof,
                "connection closed",
            ));
        }
        self.buf.extend_from_slice(&chunk[..n]);
        Ok(())
    }

    async fn read_line(&mut self) -> std::io::Result<String> {
        loop {
            if let Some(p) = self.buf.windows(2).position(|w| w == b"\r\n") {
                let line = String::from_utf8_lossy(&self.buf[..p]).into_owned();
                self.buf.drain(..p + 2);
                return Ok(line);
            }
            self.fill().await?;
        }
    }

    async fn read_exact_body(&mut self, n: usize) -> std::io::Result<Vec<u8>> {
        while self.buf.len() < n {
            self.fill().await?;
        }
        Ok(self.buf.drain(..n).collect())
    }

    async fn read_response(&mut self) -> std::io::Result<Response> {
        let status_line = self.read_line().await?;
        let status: u16 = status_line
            .split_whitespace()
            .nth(1)
            .and_then(|s| s.parse().ok())
            .ok_or_else(|| bad("bad status line"))?;
        let mut length: Option<usize> = None;
        let mut chunked = false;
        loop {
            let line = self.read_line().await?;
            if line.is_empty() {
                break;
            }
            let Some((k, v)) = line.split_once(':') else {
                return Err(bad("bad header"));
            };
            let (k, v) = (k.trim().to_ascii_lowercase(), v.trim());
            match k.as_str() {
                "content-length" => length = Some(v.parse().map_err(|_| bad("bad length"))?),
                "transfer-encoding" => chunked = v.to_ascii_lowercase().contains("chunked"),
                "connection" => self.closed |= v.eq_ignore_ascii_case("close"),
                _ => {}
            }
        }
        let body = if chunked {
            let mut body = Vec::new();
            loop {
                let size_line = self.read_line().await?;
                let size =
                    usize::from_str_radix(size_line.split(';').next().unwrap_or("").trim(), 16)
                        .map_err(|_| bad("bad chunk size"))?;
                if size == 0 {
                    while !self.read_line().await?.is_empty() {} // trailers
                    break;
                }
                body.extend(self.read_exact_body(size).await?);
                self.read_line().await?;
            }
            body
        } else {
            self.read_exact_body(length.unwrap_or(0)).await?
        };
        Ok(Response { status, body })
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use tokio::net::TcpListener;

    #[tokio::test]
    async fn keep_alive_lengths_and_chunked_bodies() {
        let listener = TcpListener::bind("127.0.0.1:0").await.unwrap();
        let addr = listener.local_addr().unwrap().to_string();
        let server = tokio::spawn(async move {
            let (mut s, _) = listener.accept().await.unwrap();
            let mut buf = vec![0u8; 4096];
            let mut seen = Vec::new();
            for reply in [
                &b"HTTP/1.1 200 OK\r\nContent-Length: 4\r\n\r\n{\"a\""[..],
                &b"HTTP/1.1 503 Service Unavailable\r\ntransfer-encoding: chunked\r\n\r\n3\r\nabc\r\n2\r\nde\r\n0\r\n\r\n"[..],
            ] {
                let n = s.read(&mut buf).await.unwrap();
                seen.extend_from_slice(&buf[..n]);
                s.write_all(reply).await.unwrap();
            }
            String::from_utf8(seen).unwrap()
        });
        let mut c = HttpConn::connect(&addr).await.unwrap();
        let r = c
            .request("POST", "/v1/operations", Some(b"{}"))
            .await
            .unwrap();
        assert_eq!((r.status, r.body.as_slice()), (200, &b"{\"a\""[..]));
        let r = c.request("GET", "/v1/stats", None).await.unwrap();
        assert_eq!((r.status, r.body.as_slice()), (503, &b"abcde"[..]));
        let seen = server.await.unwrap();
        assert!(seen.starts_with("POST /v1/operations HTTP/1.1\r\n"));
        assert!(seen.contains("Content-Length: 2\r\n\r\n{}GET /v1/stats"));
    }
}
