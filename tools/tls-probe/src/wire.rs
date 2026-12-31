//! Connections to the server, plain or TLS.

use std::net::SocketAddr;
use std::sync::Arc;

use bytes::Bytes;
use http_body_util::{BodyExt, Full};
use hyper::Request;
use hyper::client::conn::http1::{SendRequest, handshake};
use hyper::header::{CONNECTION, CONTENT_TYPE, HOST};
use hyper::rt::{Read, Write};
use hyper_util::rt::TokioIo;
use rustls::client::Resumption;
use rustls::pki_types::pem::PemObject;
use rustls::pki_types::{CertificateDer, ServerName};
use rustls::{ClientConfig, HandshakeKind, RootCertStore};
use tokio::net::TcpStream;
use tokio_rustls::TlsConnector;

/// The server, and how to connect to it.
pub struct Target {
    addr: SocketAddr,
    tls: Option<(TlsConnector, ServerName<'static>)>,
}

/// An open connection.
pub struct Session {
    sender: SendRequest<Full<Bytes>>,
    host: String,
    /// Whether the TLS handshake resumed an earlier session.
    pub resumed: bool,
    /// TLS version and cipher suite; `None` over plain HTTP.
    pub protocol: Option<String>,
}

impl Target {
    /// The server at `addr`; with `tls`, the PEM file of the trusted certificates and the
    /// server's name. `resumption` lets a connection resume the session of an earlier one.
    pub fn new(addr: &str, tls: Option<(&str, &str)>, resumption: bool) -> Result<Self, String> {
        let addr = addr
            .parse()
            .map_err(|error| format!("--addr {addr:?}: {error}"))?;
        let Some((ca, name)) = tls else {
            return Ok(Self { addr, tls: None });
        };
        let mut roots = RootCertStore::empty();
        for certificate in
            CertificateDer::pem_file_iter(ca).map_err(|error| format!("{ca}: {error}"))?
        {
            let certificate = certificate.map_err(|error| format!("{ca}: {error}"))?;
            roots
                .add(certificate)
                .map_err(|error| format!("{ca}: {error}"))?;
        }
        #[expect(deprecated, reason = "the provider that knotrel-server uses")]
        let provider = Arc::new(rustls::crypto::ring::default_provider());
        let mut config = ClientConfig::builder_with_provider(provider)
            .with_safe_default_protocol_versions()
            .map_err(|error| error.to_string())?
            .with_root_certificates(roots)
            .with_no_client_auth();
        config.alpn_protocols = vec![b"http/1.1".to_vec()];
        if !resumption {
            config.resumption = Resumption::disabled();
        }
        let name = ServerName::try_from(name.to_owned())
            .map_err(|error| format!("--name {name:?}: {error}"))?;
        Ok(Self {
            addr,
            tls: Some((TlsConnector::from(Arc::new(config)), name)),
        })
    }

    /// Opens a connection.
    pub async fn open(&self) -> Result<Session, String> {
        let tcp = TcpStream::connect(self.addr)
            .await
            .map_err(|error| format!("connect: {error}"))?;
        tcp.set_nodelay(true).map_err(|error| error.to_string())?;
        let Some((connector, name)) = &self.tls else {
            return self.http(TokioIo::new(tcp), false, None).await;
        };
        let stream = connector
            .connect(name.clone(), tcp)
            .await
            .map_err(|error| format!("TLS handshake: {error}"))?;
        let connection = stream.get_ref().1;
        let resumed = connection.handshake_kind() == Some(HandshakeKind::Resumed);
        let protocol = connection
            .protocol_version()
            .zip(connection.negotiated_cipher_suite())
            .map(|(version, suite)| format!("{version:?} {:?}", suite.suite()));
        self.http(TokioIo::new(stream), resumed, protocol).await
    }

    async fn http(
        &self,
        io: impl Read + Write + Unpin + Send + 'static,
        resumed: bool,
        protocol: Option<String>,
    ) -> Result<Session, String> {
        let (sender, connection) = handshake(io).await.map_err(|error| error.to_string())?;
        // Its errors reach the request that waits on the sender.
        tokio::spawn(async move {
            let _ = connection.await;
        });
        Ok(Session {
            sender,
            host: self.addr.to_string(),
            resumed,
            protocol,
        })
    }
}

impl Session {
    /// The status and the whole body of `POST path`; `close` ends the connection after it.
    pub async fn post(
        &mut self,
        path: &str,
        body: Bytes,
        close: bool,
    ) -> Result<(u16, Bytes), String> {
        let mut request = Request::post(path)
            .header(HOST, &self.host)
            .header(CONTENT_TYPE, "application/json");
        if close {
            request = request.header(CONNECTION, "close");
        }
        let request = request
            .body(Full::new(body))
            .map_err(|error| error.to_string())?;
        self.sender
            .ready()
            .await
            .map_err(|error| error.to_string())?;
        let response = self
            .sender
            .send_request(request)
            .await
            .map_err(|error| error.to_string())?;
        let status = response.status().as_u16();
        let body = response
            .into_body()
            .collect()
            .await
            .map_err(|error| error.to_string())?;
        Ok((status, body.to_bytes()))
    }
}
