//! Contention and batch-size probe (knotrel v0.6.0 qualification, M5/M3.6).
//!
//! Starts one `knotrel-server` process, loads a deterministic graph, then
//! runs a list of configurations against it, printing one JSON line per
//! configuration. It links no knotrel crate: every measurement crosses the
//! real HTTP stack of the binary under test.
//!
//! ```text
//! contention-probe --server-bin PATH --mode standalone|source-managed
//!     --lifecycle true|false --nodes N --seed S --configs FILE [--port P]
//!     [--engine compact-bfs|ett|hdt|cluster-forest] [--prelude long-chain:N]
//! ```
//!
//! `--engine` sets `KNOTREL_ENGINE` for the server (default `compact-bfs`, the
//! only engine of the campaigns before CF5).
//!
//! `FILE` holds one JSON object per line:
//! `{"id":..,"mix":"read100|read95|mixed50|lifecycle50","batch":B,"clients":C,
//!   "warmup_ms":W,"measure_ms":D,"open_rate":R|null,"background":"none|import|events"}`.
//!
//! # Measurement boundaries
//!
//! - **Client latency:** from the time a request is due (open loop: its
//!   scheduled time; closed loop: when the client starts writing it) to the
//!   end of its response body, on a dedicated keep-alive connection per
//!   client. Requests that *start* inside the measure window are recorded;
//!   warmup requests are discarded. Open-loop latency therefore includes
//!   client-side queueing when the server falls behind (no coordinated
//!   omission).
//! - **Throughput:** completed requests (and graph operations) per second of
//!   measure window; open loop also reports the offered rate.
//! - **Server phases:** deltas of the server's own histograms between two
//!   `/metrics` scrapes bracketing the measure window: queue wait, lock wait
//!   and execution per job kind, and HTTP duration per route. Means are
//!   exact (`sum / count`); quantiles are bucket upper bounds.
//! - **Outstanding work:** `knotrel_graph_jobs_outstanding`, sampled every
//!   100 ms during the measure window by one extra connection (the scrape
//!   takes no graph lock).
//! - **Fairness:** Jain's index over per-client completed requests, and the
//!   min/max ratio.
//! - **Memory:** server RSS (`ps`) after each configuration.
//!
//! Mixes: `read100` only `connected` (the only direct requests source-managed
//! mode accepts); `read95` and `mixed50` add 5% and 50% `link`/`cut`
//! toggles of client-owned extra edges; `lifecycle50` adds 50%
//! `set_node_active`/`set_edge_enabled` toggles of client-owned nodes and
//! base edges (lifecycle support only).
//!
//! Every response is checked: a status other than 200 is counted by status
//! (503 = admission refusal); a 200 batch must return one result per
//! operation, and per-item `error` results and no-op mutations
//! (`changed: false`) are counted by code.
//!
//! # Revision 2 (v0.6.0 supplementary contention run)
//!
//! Fixes the coverage defects found after the frozen v0.6.0 campaign:
//! - the server is started with `KNOTREL_MAX_NODES = nodes + 100000`, so the
//!   new node IDs registered by `mixed50` toggles and feeder catch-up fit
//!   (the default limit is 100,000);
//! - a background import reads the current `ETag` from `GET /v1/stats` when
//!   its configuration starts, instead of reusing one that an earlier
//!   configuration's events made stale;
//! - a background feeder request refused with 503 is retried unchanged after
//!   10 ms and counted; any other failure stops the background activity, and
//!   every failure is recorded with its status and error code;
//! - a toggle's phase is read before the pass boundary flips it, so the last
//!   owned item of the first pass is no longer cut before it was linked (one
//!   no-op mutation per client in revision 1);
//! - each configuration toggles its own fresh extra-edge IDs (client-owned
//!   and feeder-owned), and a client resends a refused batch body unchanged,
//!   so link/cut toggles stay effective across configurations and 503s.
//!   `lifecycle50` toggles base items and is meant for one configuration per
//!   server process.
//!
//! # Revision 3 (v0.7.0 re-qualification amendment 4, future collections)
//!
//! A background import refreshes its `If-Match` token with bounded retries
//! instead of one unretried `GET /v1/stats` (attempt a3-3 kept a stale token
//! for a whole window after one `503 busy`; diagnostic D5):
//! - the refresh retries a 503 or an I/O error with backoff 10, 20, 40, 80,
//!   then 160 ms per wait, at most [`REFRESH_ATTEMPTS`] attempts (1.27 s of
//!   backoff; each attempt is further bounded only by the connection's 60 s
//!   read timeout); an exhausted refresh is a recorded failure
//!   (`refresh-exhausted`), and one ended by any other status or a 200
//!   without an `ETag` is a distinct failure (`refresh-failed-status`);
//! - it runs when an import configuration starts and after any `412`; after a
//!   `412` the import is retried once with the fresh token, and a second `412`
//!   is a recorded failure (`precondition-after-refresh`);
//! - the background summary records stats attempts and refusals, refreshes,
//!   exhausted refreshes and refresh latency, imports attempted and completed,
//!   `412`s and retries, and per-import latency including refresh and retry;
//! - `import_starved` is true when any refresh fails, any import fails after
//!   a refresh, or fewer imports complete than are attempted (including an
//!   import refused with 503, which is not retried), so a starving
//!   configuration never looks successful.
//!
//! # Revision 4 (v0.7.0 qualification 3)
//!
//! The refresh gets an overall time budget, [`REFRESH_BUDGET`] = 1 s from its
//! first request: one period of the background import cadence (one import
//! per second, start to start), so a refresh that cannot finish within one
//! period counts as a stalled, starved background activity, not a slow
//! success. Backoff is unchanged, the attempt cap is [`REFRESH_ATTEMPTS`] = 10
//! (cumulative backoff before the tenth attempt: 950 ms), each request's read
//! timeout and any reconnect are bounded by the remaining budget, and an
//! exhausted refresh records its reason (`refresh-exhausted-deadline` or
//! `refresh-exhausted-attempts`; `refresh_exhausted` keeps the total).
//!
//! # Revision 5 (v1.2.0 qualification attempt 3, block M2, knotrel#211)
//!
//! `--prelude long-chain:N` (standalone mode only, N >= 2). Without it the
//! probe behaves and prints exactly as revision 4 (`probe_revision` stays 4,
//! no new fields, same server environment), so earlier V2 cells reproduce.
//! With it:
//! - setup (untimed, before any window) also loads a separate chain component
//!   of N vertices, IDs [`CHAIN_BASE`]`..CHAIN_BASE + N` (disjoint from the
//!   random graph's `0..n` and from every client- and feeder-owned extra ID),
//!   through the same `/v1/batch` path as the random graph, and fails if any
//!   chain operation returns an error result; the server limits grow by the
//!   chain (`KNOTREL_MAX_NODES = n + 100000 + N`, `KNOTREL_MAX_EDGES =
//!   500000 + N`, the server's default edge limit plus the chain);
//! - in each configuration every client, after connecting and before the
//!   start barrier (so outside warmup and window), sends one batch with one
//!   `connected` query between the chain's two ends; an answer other than
//!   `connected: true`, a non-200 status or an I/O error adds one to the
//!   configuration's `errors` and to `prelude_queries.errors` (a 503 is resent
//!   unchanged after 10 ms for up to 60 s and counted in
//!   `prelude_queries.refused_503`; a 503 after that is an error). The window
//!   starts only after every client's prelude query has returned;
//! - the `start` record carries `probe_revision: 5`, `prelude` and
//!   `max_edges`; the `setup` record `prelude` and `prelude_setup_ns`; each
//!   `config` record adds `prelude`, `prelude_queries` (`ok`, `errors`, `refused_503`,
//!   `latency_ns` p50/max, `phase_ns` from configuration start until every
//!   prelude query returned), `server_rss_after_prelude_kib`,
//!   `server_rss_peak_kib` (maximum of the RSS samples, `ps -o rss=`, taken in
//!   the outstanding-jobs sampling loop, about every 100 ms of the measure
//!   window, plus one at its end), `server_rss_samples`, and
//!   `server_threads`: the server's thread count right after the window,
//!   counted as the lines of `ps -M -p PID` minus the header (macOS prints
//!   one line per thread). `server_rss_kib` is unchanged (after the window).
//!
//! # Revision 6 (v1.3.0 qualification, blocks N2 and N3)
//!
//! Three options for the new v1.3.0 surfaces. Without them the probe behaves
//! and prints exactly as revision 4 or 5 (no new field, same server
//! environment, same requests):
//!
//! - `--server-env NAME=VALUE[,NAME=VALUE...]`: extra server settings, added to
//!   the cleared environment after the probe's own. Every name must start with
//!   `KNOTREL_` and must not be one the probe sets itself (`KNOTREL_ADDR`,
//!   `KNOTREL_MODE`, `KNOTREL_ENGINE`, `KNOTREL_TOPOLOGY_LIFECYCLE`,
//!   `KNOTREL_METRICS_ENABLED`, `KNOTREL_MAX_NODES`, `KNOTREL_MAX_EDGES`,
//!   `KNOTREL_TENANT_MAX_GRAPHS`); values contain no `,`. N2 toggles the
//!   authenticator with `KNOTREL_AUTH=gateway-identity` (knotrel 1.3).
//! - `--identity-headers SUBJECT`: every request of the probe (health check,
//!   setup, client batches, `/metrics` scrapes, feeder requests) carries the
//!   gateway identity headers `X-Knotrel-Auth-Subject: SUBJECT` and
//!   `X-Knotrel-Auth-Roles: ` [`IDENTITY_ROLES`] (every role a probe request
//!   needs), and no tenant header. `SUBJECT` is 1 to 256 bytes of
//!   `[A-Za-z0-9._-]`. A server without the authenticator ignores the headers,
//!   so N2 sends them in both arms and the arms differ only by the server
//!   setting.
//! - `--idle-graphs K` (standalone only, `K <= ` [`IDLE_GRAPH_QUOTA`]): the
//!   server starts with `KNOTREL_TENANT_MAX_GRAPHS = ` [`IDLE_GRAPH_QUOTA`]
//!   (whatever `K`, so arms with different `K` share one environment), and
//!   setup, after the default graph is loaded, creates `K` registered but
//!   empty graph resources with `POST /v1/graphs` (body
//!   `{"name":"probe-idle-<i>"}`, engine and mode from the server's settings).
//!   Before any window it verifies the registry: `GET /v1/graphs` (all pages)
//!   lists exactly the `K` created IDs and nothing else, and
//!   `GET /v1/graphs/{id}` answers 200 with the same ID and status `active`
//!   for each. A failed check stops the run. Nothing touches the graphs
//!   afterwards; the load still goes to the default graph through `/v1/batch`.
//!
//! **knotrel 1.3 has no per-graph data route**: `/v1/graphs` and
//! `/v1/graphs/{graph_id}` only manage records (docs/http-api.md, "Graph
//! resources": "Reading and changing a graph's content ... per graph is not
//! part of this release yet"). The idle graphs are therefore empty records,
//! and the probe has no option to load them or to send traffic to them; that
//! belongs to the release that exposes those operations.
//!
//! The `start` record then carries `probe_revision: 6` and, for each option
//! given, `server_env`, `identity_headers` (the subject), `idle_graphs` (`K`)
//! and `tenant_max_graphs`; the `setup` record `server_authentication` (the
//! `authentication` member of `GET /v1/info`, `null` when the server has
//! none), and with `--idle-graphs` `idle_graphs_setup_ns`,
//! `idle_graphs_created`, `idle_graphs_listed` and `idle_graphs_verified`
//! (the number of `GET /v1/graphs/{id}` checks that passed). `server_rss_kib`
//! of the `setup` record is read after the idle graphs exist.
//!
//! # Revision 7 (v1.4.0 qualification, blocks M1, G and A)
//!
//! Three options for the new v1.4.0 surfaces. Without them the probe behaves
//! and prints exactly as revision 4, 5 or 6:
//!
//! - `--target-graph standalone|source_managed`: before setup, the probe
//!   creates one graph resource with `POST /v1/graphs` (body
//!   `{"name":"probe-target","mode":M}`; engine, limits and lifecycle follow the
//!   server settings) and checks that `GET /v1/graphs/{id}/stats` answers 200
//!   with `X-Knotrel-Graph-Id` equal to its ID. Every data and feeder request
//!   then goes to the graph's own routes (`/v1/graphs/{id}/batch`,
//!   `.../stats`, `.../feeder/*`, knotrel 1.4 per-graph data and feeder
//!   routes), and feeder bodies carry its ID as `graph_id`; the load, setup
//!   and workload are otherwise identical. `standalone` needs `--mode
//!   standalone`; `source_managed` needs `--mode source-managed` and starts the
//!   server in **standalone** mode (a created `source_managed` graph accepts
//!   feeder requests on a standalone server), so only the per-graph feeder
//!   routes reach it. Lifecycle follows `--lifecycle` (a created graph takes
//!   `KNOTREL_TOPOLOGY_LIFECYCLE` from the server). Not combinable with
//!   `--idle-graphs` or `--prelude`.
//! - `--server-log FILE`: the server's stdout and stderr are appended to
//!   `FILE` instead of being discarded (A1-audit writes the log in both arms).
//!   A relative `FILE` is resolved under `CONTENTION_PROBE_LOG_DIR` when that
//!   variable is set, else in the working directory.
//! - `--report-memory true`: records the extra fields below with no other
//!   change (M1 arms).
//!
//! With any of them, the `start` record carries `probe_revision: 7`,
//! `target_graph`, `server_mode`, `server_log` and `report_memory`; the `setup`
//! record `target_graph_id`, `target_graph_mode`, `memory_budget_bytes` (the
//! `knotrel_memory_budget_bytes{scope="global"}` gauge, `null` without a
//! budget), `audit_lines` and `server_authentication`; each `config` record
//! `metrics_scrape_ns` (client time of the `/metrics` scrape right after the
//! window), `graph_target` (`created` or `default`) and, with a log,
//! `audit_lines` (log lines naming the `knotrel::audit` target so far) and
//! `audit_seen`.
//!
//! # Revision 8 (v1.5.0 qualification, blocks C1a and C1b)
//!
//! Options for knotrel 1.5 cluster mode (experimental, knotrel
//! `docs/http-api.md`, "Cluster mode"). Without them the probe behaves and
//! prints exactly as revision 7 or earlier (no new field, same server
//! environment, same requests).
//!
//! ```text
//! contention-probe ... --target-graph durable|standalone
//!     [--cluster-etcd ENDPOINT[,ENDPOINT...],CA_FILE,CERT_FILE,KEY_FILE
//!      [--cluster-node-id ID] | --data-dir-temp true]
//! contention-probe --external-url http://HOST:PORT --mode standalone
//!     --lifecycle true|false --nodes N --seed S --configs FILE
//!     (--target-graph-id ID [--expect-status 200|421 [--expect-owner NODE]]
//!      | --target-graph durable|standalone)
//! ```
//!
//! - `--target-graph durable` (new value; needs `--mode standalone` and a data
//!   directory, so `--cluster-etcd`, `--data-dir-temp` or `--external-url`):
//!   the created graph has body `{"name":"probe-target","mode":"durable"}`
//!   (persistence `wal`, the only one a durable graph takes). It is loaded and
//!   driven through `/v1/graphs/{id}/batch` exactly as a `standalone` target
//!   (durable graphs take direct mutations and no feeder). C1a uses it because
//!   only `durable` graphs and `source_managed` graphs with persistence
//!   `snapshot` are placed by the cluster and can move; a `standalone` graph is
//!   always kept by the receiving node.
//! - `--cluster-etcd ENDPOINTS,CA_FILE,CERT_FILE,KEY_FILE` (C1a `cand` arm):
//!   the probe still spawns its own server, as a one-node cluster. The last
//!   three comma-separated items are the PEM files (CA, client certificate,
//!   client key, which must exist), the items before them 1 to 16 distinct
//!   `https://` etcd endpoints. The server environment adds
//!   `KNOTREL_CLUSTER=true`, `KNOTREL_CLUSTER_NODE_ID` (`--cluster-node-id`,
//!   default [`DEFAULT_NODE_ID`]; 1 to 64 of `[A-Za-z0-9._-]`),
//!   `KNOTREL_CLUSTER_ADVERTISE_URL=http://127.0.0.1:<port>`,
//!   `KNOTREL_CLUSTER_INTERNAL_LISTEN=127.0.0.1:<port2>` (a second free port),
//!   `KNOTREL_CLUSTER_ETCD_ENDPOINTS`, `KNOTREL_CLUSTER_ETCD_CA_FILE`,
//!   `_CERT_FILE` and `_KEY_FILE`, plus the two settings of `--data-dir-temp`
//!   (cluster mode requires both). It requires `--target-graph`. After the
//!   graph is created, `GET /v1/info` must carry a `cluster` object whose
//!   `node` is the node ID, or the run stops.
//! - `--data-dir-temp true` (C1a `ref` arm): the spawned server gets
//!   `KNOTREL_DATA_DIR=<fresh directory under the system temporary directory>`
//!   and `KNOTREL_STORAGE_FORMAT_UPGRADE=true`, and no cluster setting, so the
//!   two C1a arms differ only by cluster mode. The directory is removed when
//!   the probe exits (also after a failed run).
//!
//!   With either option `--server-env` may not set a variable the probe sets
//!   ([`REVISION8_OWNED_SETTINGS`]), but may set the optional cluster settings
//!   (`KNOTREL_CLUSTER_CUTOVER_TIMEOUT_MS` and others).
//!
//!   **etcd keyspace.** knotrel 1.5 has no setting for its etcd key prefix:
//!   every node writes under the fixed `/knotrel/` (knotrel
//!   `docs/cluster-deployment.md`, "etcd"). Graph IDs are fresh UUIDs and the
//!   data directory is fresh, but the node ID repeats and the catalog keeps
//!   graph entries, claims, node registrations and creation keys of earlier
//!   runs. The cluster runner therefore wipes the keyspace between
//!   observations, while no node runs, for example
//!   `docker exec knotrel-test-etcd etcdctl --endpoints=https://127.0.0.1:2379
//!   --cacert /tls/ca.pem --cert /tls/client.pem --key /tls/client-key.pem
//!   del --prefix /knotrel/` (the container of knotrel's
//!   `scripts/start-test-etcd.sh` mounts its TLS directory at `/tls`). The
//!   probe itself never touches etcd.
//! - `--external-url http://HOST:PORT` (C1b): no server is spawned; the probe
//!   targets that server. It needs `--mode standalone` and refuses
//!   `--server-bin`, `--port`, `--engine`, `--server-env`, `--server-log`,
//!   `--prelude`, `--idle-graphs`, `--cluster-etcd` and `--data-dir-temp`.
//!   Server RSS and thread counts are `null` (no PID); `/metrics` is still
//!   scraped, and a failed scrape yields empty `server_phases` and
//!   `metrics_scraped: false` instead of stopping the run. The configurations'
//!   mixes may only be `read100`, `read95` and `mixed50` (writes toggle
//!   client-owned extra edges with fresh node IDs, so they need no state from
//!   setup; `lifecycle50` toggles loaded base items and is refused), with no
//!   background activity. Repeated runs on one graph reuse the same extra-edge
//!   IDs, so an edge left linked by an earlier run makes the first link of it a
//!   counted no-op mutation, not an error. Exactly one of:
//!   - `--target-graph-id ID` (an existing graph, prepared by the runner, 1 to
//!     128 of `[A-Za-z0-9_-]`): setup is skipped (nothing is created or
//!     loaded; the `setup` record says `setup_skipped: true`). Before any
//!     window a preflight `GET /v1/graphs/{ID}/stats` must answer the expected
//!     status: 200 with `X-Knotrel-Graph-Id` equal to `ID`, or with
//!     `--expect-status 421`, 421 with a valid owner hint.
//!   - `--target-graph durable|standalone`: the graph is created on that
//!     server and loaded as usual (a runner can prepare a C1b graph this way,
//!     with an empty `--configs` file; its ID is in the `setup` record).
//! - `--expect-status 421` (with `--target-graph-id`): every request to the
//!   graph is expected to answer 421 `graph_not_owned` with an `owner` object
//!   whose `node`, `url` and `epoch` (decimal) are nonempty strings, and with
//!   `--expect-owner NODE` whose `node` is `NODE`. Such an answer is the
//!   outcome: its latency is recorded exactly as a 200 batch's in other runs
//!   (`latency_ns`, `completed`, `requests_per_s`), and no operation counts as
//!   applied. A 421 with an invalid hint adds one to `expect.hint_invalid` and
//!   to `errors`; any other status is counted in `statuses` and adds one to
//!   `errors`; nothing is resent. `--expect-status 200` is the default
//!   behaviour, recorded explicitly.
//!
//! With any revision 8 option the `start` record carries `probe_revision: 8`
//! and the revision 7 fields, plus, per option, `cluster` (`node`,
//! `etcd_endpoints`, `advertise_url`, `internal_listen`), `data_dir: "temp"`
//! and `storage_format_upgrade: true`, `external_url`, `target_graph_id`,
//! `expect_status` and `expect_owner` (`server_bin` is `null` when external);
//! the `setup` record `server_cluster` (the `cluster` member of
//! `GET /v1/info`, `null` without cluster mode), and with `--target-graph-id`
//! `setup_skipped` and `target_preflight` (`status`, and `owner` for a 421);
//! each `config` record, when external, `metrics_scraped`, and with
//! `--expect-status 421` an `expect` object: `status`, `expected` (valid 421
//! answers in the window), `unexpected` (other statuses and I/O errors),
//! `hint_invalid` and `hint_owners` (count per `owner.node`).
//!
//! Correctness of answers is not re-verified here (it is covered by the test
//! suites and the core oracles); the probe measures timing.

use serde_json::{Value, json};
use std::{
    collections::BTreeMap,
    io::{BufRead, BufReader, Read, Write},
    net::{SocketAddr, TcpListener, TcpStream},
    process::{Child, Command, Stdio},
    sync::{
        Arc, Barrier, OnceLock,
        atomic::{AtomicBool, Ordering},
    },
    thread,
    time::{Duration, Instant},
};

/// Deterministic xorshift generator.
struct Rng(u64);

impl Rng {
    fn next(&mut self) -> u64 {
        self.0 ^= self.0 << 13;
        self.0 ^= self.0 >> 7;
        self.0 ^= self.0 << 17;
        self.0
    }
    fn below(&mut self, bound: u64) -> u64 {
        self.next() % bound
    }
}

/// Lower-cased response header names and values.
type Headers = Vec<(String, String)>;

/// One keep-alive HTTP/1.1 connection.
struct Conn {
    reader: BufReader<TcpStream>,
    writer: TcpStream,
    /// Revision 4: set when a timed-out refresh could not replace this
    /// connection; a late reply may still be queued on it, so every further
    /// request fails (the caller then reconnects) instead of reading that reply.
    poisoned: bool,
}

impl Conn {
    fn connect(address: SocketAddr) -> std::io::Result<Self> {
        Self::from_stream(TcpStream::connect(address)?)
    }

    /// [`Conn::connect`] with a connect timeout (revision 4 refresh).
    fn connect_within(address: SocketAddr, timeout: Duration) -> std::io::Result<Self> {
        Self::from_stream(TcpStream::connect_timeout(&address, timeout)?)
    }

    fn from_stream(stream: TcpStream) -> std::io::Result<Self> {
        stream.set_nodelay(true)?;
        stream.set_read_timeout(Some(READ_TIMEOUT))?;
        Ok(Self {
            reader: BufReader::new(stream.try_clone()?),
            writer: stream,
            poisoned: false,
        })
    }

    /// Sets the read and write timeouts of the underlying socket (shared by reader
    /// and writer). A read timeout bounds each `read`, not a whole response.
    fn set_read_timeout(&self, timeout: Duration) -> std::io::Result<()> {
        let timeout = Some(timeout.max(Duration::from_millis(1)));
        self.writer.set_write_timeout(timeout)?;
        self.writer.set_read_timeout(timeout)
    }

    /// Sends one request and reads the whole response; returns status,
    /// lower-cased headers and body.
    fn request(
        &mut self,
        method: &str,
        path: &str,
        headers: &[(&str, &str)],
        body: &[u8],
    ) -> std::io::Result<(u16, Headers, Vec<u8>)> {
        if self.poisoned {
            return Err(std::io::Error::other(
                "connection poisoned by a timed-out refresh",
            ));
        }
        let mut head = format!("{method} {path} HTTP/1.1\r\nhost: knotrel\r\n");
        // Revision 6: the gateway identity headers on every request, when set.
        for (name, value) in IDENTITY.get().into_iter().flatten() {
            head.push_str(&format!("{name}: {value}\r\n"));
        }
        for (name, value) in headers {
            head.push_str(&format!("{name}: {value}\r\n"));
        }
        if !body.is_empty() {
            head.push_str("content-type: application/json\r\n");
        }
        head.push_str(&format!("content-length: {}\r\n\r\n", body.len()));
        self.writer.write_all(head.as_bytes())?;
        self.writer.write_all(body)?;
        let mut line = String::new();
        self.reader.read_line(&mut line)?;
        let status: u16 = line
            .split_whitespace()
            .nth(1)
            .and_then(|code| code.parse().ok())
            .ok_or_else(|| std::io::Error::other(format!("bad status line {line:?}")))?;
        let mut response_headers = Vec::new();
        loop {
            line.clear();
            self.reader.read_line(&mut line)?;
            let trimmed = line.trim_end();
            if trimmed.is_empty() {
                break;
            }
            if let Some((name, value)) = trimmed.split_once(':') {
                response_headers.push((name.trim().to_ascii_lowercase(), value.trim().to_owned()));
            }
        }
        let header = |name: &str| {
            response_headers
                .iter()
                .find(|(key, _)| key == name)
                .map(|(_, value)| value.clone())
        };
        let mut body = Vec::new();
        if let Some(length) = header("content-length") {
            let length: usize = length
                .parse()
                .map_err(|_| std::io::Error::other("bad content-length"))?;
            body.resize(length, 0);
            self.reader.read_exact(&mut body)?;
        } else if header("transfer-encoding").is_some_and(|v| v.contains("chunked")) {
            loop {
                line.clear();
                self.reader.read_line(&mut line)?;
                let size = usize::from_str_radix(line.trim().split(';').next().unwrap_or(""), 16)
                    .map_err(|_| std::io::Error::other("bad chunk size"))?;
                let start = body.len();
                body.resize(start + size, 0);
                self.reader.read_exact(&mut body[start..])?;
                line.clear();
                self.reader.read_line(&mut line)?;
                if size == 0 {
                    break;
                }
            }
        }
        Ok((status, response_headers, body))
    }
}

/// Probe revision recorded in every `start` record (1 = frozen v0.6.0 campaign,
/// 2 = v0.6.0 supplementary run and v0.7.0 campaigns, 3 = amendment 4 refresh,
/// 4 = refresh time budget, qualification 3).
const PROBE_REVISION: u32 = 4;

/// Revision 7: the created graph every data and feeder request targets
/// (`--target-graph`); unset, requests go to the default graph's routes.
static TARGET: OnceLock<String> = OnceLock::new();

/// Revision 7: the server log file (`--server-log`), read for audit lines.
static SERVER_LOG: OnceLock<String> = OnceLock::new();

/// Revision 7: set when any revision 7 option is given, so the extra fields
/// are recorded only then and earlier cells print exactly as before.
static REVISION7: OnceLock<()> = OnceLock::new();

/// Revision 7: `path` on the target graph's routes. `/v1/batch`, `/v1/stats`
/// and `/v1/feeder/*` become `/v1/graphs/{id}/batch`, `.../stats` and
/// `.../feeder/*`; every other path (health, info, metrics, graph records) is
/// unchanged, and without a target nothing changes.
fn route(path: &str) -> String {
    route_for(TARGET.get().map(String::as_str), path)
}

/// [`route`] for an explicit target (`None`: the default graph's routes).
fn route_for(target: Option<&str>, path: &str) -> String {
    match target {
        Some(id)
            if path.starts_with("/v1/batch")
                || path.starts_with("/v1/stats")
                || path.starts_with("/v1/feeder/") =>
        {
            format!("/v1/graphs/{id}{}", &path["/v1".len()..])
        }
        _ => path.to_owned(),
    }
}

/// Revision 7: the `graph_id` of feeder bodies: the target graph, or `default`.
fn graph_id() -> &'static str {
    TARGET.get().map_or("default", String::as_str)
}

/// Revision 7: creates the target graph (`mode` is `standalone` or
/// `source_managed`, or `durable` since revision 8; engine and limits follow the server settings) and checks
/// that its stats route answers 200 with `X-Knotrel-Graph-Id` equal to its ID.
/// Returns the ID and the recorded mode.
fn create_target(address: SocketAddr, mode: &str) -> Result<(String, String), String> {
    let mut conn = Conn::connect(address).map_err(|e| e.to_string())?;
    let body = format!(r#"{{"name":"probe-target","mode":"{mode}"}}"#);
    let (status, _, reply) = conn
        .request("POST", "/v1/graphs", &[], body.as_bytes())
        .map_err(|e| e.to_string())?;
    if status != 201 {
        return Err(format!(
            "create target graph: {status} {}",
            String::from_utf8_lossy(&reply)
        ));
    }
    let record: Value = serde_json::from_slice(&reply).map_err(|e| e.to_string())?;
    let id = record["id"]
        .as_str()
        .ok_or("target graph without id")?
        .to_owned();
    let recorded = record["mode"].as_str().unwrap_or_default().to_owned();
    let (status, headers, _) = conn
        .request("GET", &format!("/v1/graphs/{id}/stats"), &[], b"")
        .map_err(|e| e.to_string())?;
    let header = headers
        .iter()
        .find(|(k, _)| k == "x-knotrel-graph-id")
        .map(|(_, v)| v.clone());
    if status != 200 || header.as_deref() != Some(id.as_str()) {
        return Err(format!(
            "target graph stats: {status}, X-Knotrel-Graph-Id {header:?}"
        ));
    }
    Ok((id, recorded))
}

/// Revision 7: the global memory budget the server reports
/// (`knotrel_memory_budget_bytes{scope="global"}`), `None` without a budget.
fn memory_budget(address: SocketAddr) -> Result<Option<f64>, String> {
    let (_, gauges) = scrape(address)?;
    Ok(gauges
        .iter()
        .find(|(k, _)| {
            k.starts_with("knotrel_memory_budget_bytes{") && k.contains("scope=\"global\"")
        })
        .map(|(_, v)| *v))
}

/// Revision 7: lines of the server log naming the `knotrel::audit` target.
fn audit_lines(log: &str) -> u64 {
    std::fs::read_to_string(log)
        .map(|text| {
            text.lines()
                .filter(|l| l.contains("knotrel::audit"))
                .count() as u64
        })
        .unwrap_or(0)
}

/// Revision 8: set when the probe targets a server it did not start
/// (`--external-url`): a failed `/metrics` scrape then yields empty
/// histograms instead of stopping the run.
static EXTERNAL: OnceLock<()> = OnceLock::new();

/// Revision 8: the expected non-200 answer of every window request
/// (`--expect-status 421`); unset, a 200 batch is the outcome as before.
static EXPECT: OnceLock<Expect> = OnceLock::new();

/// Revision 8: the default `KNOTREL_CLUSTER_NODE_ID` of `--cluster-etcd`.
const DEFAULT_NODE_ID: &str = "probe-n1";

/// Revision 8: settings the probe sets with `--cluster-etcd` or
/// `--data-dir-temp`, refused in `--server-env` together with them.
const REVISION8_OWNED_SETTINGS: [&str; 11] = [
    "KNOTREL_DATA_DIR",
    "KNOTREL_SNAPSHOT_DIR",
    "KNOTREL_STORAGE_FORMAT_UPGRADE",
    "KNOTREL_CLUSTER",
    "KNOTREL_CLUSTER_NODE_ID",
    "KNOTREL_CLUSTER_ADVERTISE_URL",
    "KNOTREL_CLUSTER_INTERNAL_LISTEN",
    "KNOTREL_CLUSTER_ETCD_ENDPOINTS",
    "KNOTREL_CLUSTER_ETCD_CA_FILE",
    "KNOTREL_CLUSTER_ETCD_CERT_FILE",
    "KNOTREL_CLUSTER_ETCD_KEY_FILE",
];

/// Revision 8: the first `REVISION8_OWNED_SETTINGS` name `env` sets, if any.
fn revision8_env_conflict(env: &ServerEnv) -> Option<&str> {
    env.0
        .iter()
        .map(|(name, _)| name.as_str())
        .find(|name| REVISION8_OWNED_SETTINGS.contains(name))
}

/// The revision 8 `--cluster-etcd ENDPOINTS,CA_FILE,CERT_FILE,KEY_FILE` option.
#[derive(Clone, Debug, PartialEq)]
struct ClusterEtcd {
    /// etcd client origins, each `https://...` (1 to 16, distinct).
    endpoints: Vec<String>,
    /// PEM certificate authorities of etcd's server certificates.
    ca_file: String,
    /// PEM client certificate chain of the node.
    cert_file: String,
    /// PEM private key of the node.
    key_file: String,
}

impl ClusterEtcd {
    /// Largest number of endpoints the server accepts
    /// (`ClusterSettings::MAX_ETCD_ENDPOINTS` in knotrel 1.5).
    const MAX_ENDPOINTS: usize = 16;

    /// Parses the option: the last three comma-separated items are the files,
    /// the items before them the endpoints. Files are not opened here.
    fn parse(spec: &str) -> Result<Self, String> {
        let usage = || {
            format!(
                "--cluster-etcd must be ENDPOINT[,ENDPOINT...],CA_FILE,CERT_FILE,KEY_FILE, got {spec:?}"
            )
        };
        let items: Vec<&str> = spec.split(',').collect();
        if items.len() < 4 || items.iter().any(|item| item.trim().is_empty()) {
            return Err(usage());
        }
        let (endpoints, files) = items.split_at(items.len() - 3);
        if endpoints.len() > Self::MAX_ENDPOINTS {
            return Err(format!(
                "--cluster-etcd takes at most {} endpoints",
                Self::MAX_ENDPOINTS
            ));
        }
        let mut seen: Vec<String> = Vec::new();
        for endpoint in endpoints {
            let valid = endpoint
                .strip_prefix("https://")
                .is_some_and(|rest| !rest.is_empty() && !rest.contains(char::is_whitespace));
            if !valid {
                return Err(format!(
                    "--cluster-etcd endpoint {endpoint:?} is not an https:// origin"
                ));
            }
            if seen.iter().any(|known| known == endpoint) {
                return Err(format!("--cluster-etcd names {endpoint} twice"));
            }
            seen.push((*endpoint).to_owned());
        }
        Ok(Self {
            endpoints: seen,
            ca_file: files[0].to_owned(),
            cert_file: files[1].to_owned(),
            key_file: files[2].to_owned(),
        })
    }

    /// The server settings of a one-node cluster: this node `node_id`,
    /// advertised at `http://127.0.0.1:{port}`, internal listener on
    /// `127.0.0.1:{internal_port}`.
    fn env(&self, node_id: &str, port: u16, internal_port: u16) -> Vec<(String, String)> {
        [
            ("KNOTREL_CLUSTER", "true".to_owned()),
            ("KNOTREL_CLUSTER_NODE_ID", node_id.to_owned()),
            (
                "KNOTREL_CLUSTER_ADVERTISE_URL",
                format!("http://127.0.0.1:{port}"),
            ),
            (
                "KNOTREL_CLUSTER_INTERNAL_LISTEN",
                format!("127.0.0.1:{internal_port}"),
            ),
            ("KNOTREL_CLUSTER_ETCD_ENDPOINTS", self.endpoints.join(",")),
            ("KNOTREL_CLUSTER_ETCD_CA_FILE", self.ca_file.clone()),
            ("KNOTREL_CLUSTER_ETCD_CERT_FILE", self.cert_file.clone()),
            ("KNOTREL_CLUSTER_ETCD_KEY_FILE", self.key_file.clone()),
        ]
        .into_iter()
        .map(|(name, value)| (name.to_owned(), value))
        .collect()
    }
}

/// Validates a revision 8 cluster node ID (`--cluster-node-id`,
/// `--expect-owner`): 1 to 64 of `[A-Za-z0-9._-]`, the server's rule.
fn parse_node_id(flag: &str, id: &str) -> Result<String, String> {
    let valid = (1..=64).contains(&id.len())
        && id
            .bytes()
            .all(|b| b.is_ascii_alphanumeric() || matches!(b, b'.' | b'_' | b'-'));
    if valid {
        Ok(id.to_owned())
    } else {
        Err(format!(
            "--{flag} must be 1 to 64 of [A-Za-z0-9._-], got {id:?}"
        ))
    }
}

/// The settings of a fresh data directory (revision 8): the directory and the
/// storage format upgrade opt-in, which cluster mode requires.
fn data_dir_env(dir: &str) -> Vec<(String, String)> {
    vec![
        ("KNOTREL_DATA_DIR".to_owned(), dir.to_owned()),
        (
            "KNOTREL_STORAGE_FORMAT_UPGRADE".to_owned(),
            "true".to_owned(),
        ),
    ]
}

/// A fresh, empty data directory under the system temporary directory,
/// removed on [`TempDataDir::remove`] or drop (revision 8).
struct TempDataDir(std::path::PathBuf);

impl TempDataDir {
    fn create() -> Result<Self, String> {
        let nanos = std::time::SystemTime::now()
            .duration_since(std::time::UNIX_EPOCH)
            .map_or(0, |d| d.as_nanos());
        let path = std::env::temp_dir().join(format!(
            "contention-probe-data-{}-{nanos}",
            std::process::id()
        ));
        std::fs::create_dir(&path).map_err(|e| format!("create {}: {e}", path.display()))?;
        Ok(Self(path))
    }

    fn path(&self) -> String {
        self.0.to_string_lossy().into_owned()
    }

    fn remove(&self) {
        let _ = std::fs::remove_dir_all(&self.0);
    }
}

impl Drop for TempDataDir {
    fn drop(&mut self) {
        self.remove();
    }
}

/// Parses the revision 8 `--external-url http://HOST:PORT` value into
/// `HOST:PORT` (one trailing `/` allowed; no path, query or user information).
fn parse_external_url(spec: &str) -> Result<String, String> {
    let error = || format!("--external-url must be http://HOST:PORT, got {spec:?}");
    let rest = spec.strip_prefix("http://").ok_or_else(error)?;
    let rest = rest.strip_suffix('/').unwrap_or(rest);
    let (host, port) = rest.rsplit_once(':').ok_or_else(error)?;
    let host_ok = !host.is_empty()
        && host
            .bytes()
            .all(|b| b.is_ascii_alphanumeric() || matches!(b, b'.' | b'-' | b'[' | b']' | b':'));
    let port_ok =
        port.bytes().all(|b| b.is_ascii_digit()) && port.parse::<u16>().is_ok_and(|port| port > 0);
    if host_ok && port_ok {
        Ok(rest.to_owned())
    } else {
        Err(error())
    }
}

/// Validates a revision 8 `--target-graph-id`: 1 to 128 of `[A-Za-z0-9_-]`
/// (knotrel graph IDs are `g_<uuid>`), safe to put in a path.
fn parse_graph_id(id: &str) -> Result<String, String> {
    let valid = (1..=128).contains(&id.len())
        && id
            .bytes()
            .all(|b| b.is_ascii_alphanumeric() || matches!(b, b'_' | b'-'));
    if valid {
        Ok(id.to_owned())
    } else {
        Err(format!(
            "--target-graph-id must be 1 to 128 of [A-Za-z0-9_-], got {id:?}"
        ))
    }
}

/// Parses the revision 8 `--expect-status 200|421` value.
fn parse_expect_status(spec: &str) -> Result<u16, String> {
    match spec {
        "200" => Ok(200),
        "421" => Ok(421),
        other => Err(format!("--expect-status must be 200 or 421, got {other:?}")),
    }
}

/// Mixes allowed with `--external-url` (revision 8): their writes toggle
/// client-owned extra edges and need nothing from setup.
const EXTERNAL_MIXES: [&str; 3] = ["read100", "read95", "mixed50"];

/// An owner hint of a 421 `graph_not_owned` answer (revision 8).
#[derive(Clone, Debug, PartialEq)]
struct OwnerHint {
    node: String,
    url: String,
    epoch: String,
}

/// Reads the owner hint of a 421 body: `code` `graph_not_owned` and an
/// `owner` object whose `node`, `url` and `epoch` are nonempty strings, the
/// epoch decimal.
fn owner_hint(reply: &[u8]) -> Result<OwnerHint, String> {
    let value: Value = serde_json::from_slice(reply).map_err(|e| format!("421 body: {e}"))?;
    if value["code"] != "graph_not_owned" {
        return Err(format!("421 code {}", value["code"]));
    }
    let field = |name: &str| {
        value["owner"][name]
            .as_str()
            .filter(|text| !text.is_empty())
            .map(str::to_owned)
            .ok_or_else(|| format!("421 owner.{name} missing"))
    };
    let hint = OwnerHint {
        node: field("node")?,
        url: field("url")?,
        epoch: field("epoch")?,
    };
    if !hint.epoch.bytes().all(|b| b.is_ascii_digit()) {
        return Err(format!("421 owner.epoch {:?} is not decimal", hint.epoch));
    }
    Ok(hint)
}

/// The revision 8 expected answer (`--expect-status 421`).
#[derive(Clone, Debug, PartialEq)]
struct Expect {
    /// The expected status (421).
    status: u16,
    /// The node every hint must name (`--expect-owner`), if given.
    owner: Option<String>,
}

/// How a window response compares with the [`Expect`]ed answer.
#[derive(Debug, PartialEq)]
enum Answer {
    /// The expected status with a valid hint naming this owner node.
    Expected(String),
    /// The expected status with a missing, malformed or wrong hint.
    HintInvalid,
    /// Another status.
    Unexpected,
}

impl Expect {
    fn classify(&self, status: u16, reply: &[u8]) -> Answer {
        if status != self.status {
            return Answer::Unexpected;
        }
        match owner_hint(reply) {
            Ok(hint) if self.owner.as_ref().is_none_or(|node| *node == hint.node) => {
                Answer::Expected(hint.node)
            }
            _ => Answer::HintInvalid,
        }
    }
}

/// Revision 8 preflight of an existing target graph: `GET
/// /v1/graphs/{id}/stats` must answer 200 with `X-Knotrel-Graph-Id` equal to
/// `id`, or, with an expected 421, a 421 whose hint is valid. Returns the
/// record of the check.
fn preflight_target(
    address: SocketAddr,
    id: &str,
    expect: Option<&Expect>,
) -> Result<Value, String> {
    let mut conn = Conn::connect(address).map_err(|e| e.to_string())?;
    let (status, headers, reply) = conn
        .request("GET", &format!("/v1/graphs/{id}/stats"), &[], b"")
        .map_err(|e| e.to_string())?;
    match expect {
        Some(expect) => match expect.classify(status, &reply) {
            Answer::Expected(_) => {
                let hint = owner_hint(&reply)?;
                Ok(
                    json!({"status": status, "owner": {"node": hint.node, "url": hint.url, "epoch": hint.epoch}}),
                )
            }
            _ => Err(format!(
                "target graph preflight: expected {} with a valid owner hint, got {status} {}",
                expect.status,
                String::from_utf8_lossy(&reply)
            )),
        },
        None => {
            let header = headers
                .iter()
                .find(|(k, _)| k == "x-knotrel-graph-id")
                .map(|(_, v)| v.clone());
            if status != 200 || header.as_deref() != Some(id) {
                return Err(format!(
                    "target graph preflight: {status}, X-Knotrel-Graph-Id {header:?} {}",
                    String::from_utf8_lossy(&reply)
                ));
            }
            Ok(json!({"status": status}))
        }
    }
}

/// [`scrape`] for the measure window: with `--external-url` (revision 8) a
/// failed scrape yields empty series instead of an error.
fn scrape_window(address: SocketAddr) -> Result<(Histograms, BTreeMap<String, f64>), String> {
    match scrape(address) {
        Err(_) if EXTERNAL.get().is_some() => Ok((BTreeMap::new(), BTreeMap::new())),
        other => other,
    }
}

/// Node-limit headroom above the loaded graph for IDs that toggles and feeder
/// events register (at most 128 per client plus 128 feeder IDs).
const NODE_HEADROOM: u64 = 100_000;

/// First vertex ID of the revision 5 prelude chain: far above the random
/// graph (`0..n`) and every extra ID a client (`n + 10^6 (c + 1) + ..`) or the
/// feeder (`n + 1000 ordinal + ..`) registers.
const CHAIN_BASE: u64 = 1_000_000_000_000;

/// How long a client resends a prelude query refused with 503 before the
/// refusal counts as an error.
const PRELUDE_DEADLINE: Duration = Duration::from_secs(60);

/// The server's default `KNOTREL_MAX_EDGES`; with a prelude the limit is this
/// plus the chain's edges, so the headroom above the random graph is kept.
const SERVER_DEFAULT_MAX_EDGES: u64 = 500_000;

/// The revision 5 `--prelude long-chain:N` option.
#[derive(Clone, Debug, PartialEq)]
struct Prelude {
    /// The option as given, echoed in the output.
    spec: String,
    /// Chain length in vertices.
    len: u64,
}

impl Prelude {
    fn parse(spec: &str) -> Result<Self, String> {
        let len = spec
            .strip_prefix("long-chain:")
            .and_then(|n| n.parse::<u64>().ok())
            .filter(|n| *n >= 2)
            .ok_or_else(|| format!("--prelude must be long-chain:N with N >= 2, got {spec:?}"))?;
        Ok(Self {
            spec: spec.to_owned(),
            len,
        })
    }

    /// The chain's two ends.
    fn ends(&self) -> (u64, u64) {
        (CHAIN_BASE, CHAIN_BASE + self.len - 1)
    }

    /// Setup operations: every chain vertex, then the links `v - v+1`.
    fn ops(&self) -> Vec<String> {
        let (first, last) = self.ends();
        let mut ops: Vec<String> = (first..=last)
            .map(|v| op_json("add_node", v, None, None))
            .collect();
        ops.extend((first..last).map(|v| op_json("link", v, Some(v + 1), None)));
        ops
    }

    /// The prelude query body: one `connected` across the chain.
    fn query_body(&self) -> String {
        let (first, last) = self.ends();
        format!(
            r#"{{"operations":[{}]}}"#,
            op_json("connected", first, Some(last), None)
        )
    }
}

/// Revision 6: the gateway identity headers sent on every request, set once
/// by `--identity-headers` before the server starts.
static IDENTITY: OnceLock<Vec<(&'static str, String)>> = OnceLock::new();

/// Roles of the revision 6 identity: every action a probe request needs
/// (knotrel `crates/knotrel-server/src/auth.rs`, `Action::as_str`): `/health`
/// (`probe`), `/metrics` (`metrics`), batches (`read`, `mutate`), feeder
/// session, heartbeat, events and import, `/v1/info`, `/v1/stats` and graph
/// resources (`graph-admin`).
const IDENTITY_ROLES: &str =
    "probe,metrics,read,mutate,feeder-control,feeder-data,import,graph-admin";

/// Revision 6: `KNOTREL_TENANT_MAX_GRAPHS` with `--idle-graphs`, whatever the
/// count, so arms with different counts share one server environment.
const IDLE_GRAPH_QUOTA: u64 = 256;

/// Settings the probe sets itself, refused in `--server-env`.
const PROBE_OWNED_SETTINGS: [&str; 8] = [
    "KNOTREL_ADDR",
    "KNOTREL_MODE",
    "KNOTREL_ENGINE",
    "KNOTREL_TOPOLOGY_LIFECYCLE",
    "KNOTREL_METRICS_ENABLED",
    "KNOTREL_MAX_NODES",
    "KNOTREL_MAX_EDGES",
    "KNOTREL_TENANT_MAX_GRAPHS",
];

/// The revision 6 `--server-env NAME=VALUE[,NAME=VALUE...]` option.
#[derive(Clone, Debug, PartialEq)]
struct ServerEnv(Vec<(String, String)>);

impl ServerEnv {
    fn parse(spec: &str) -> Result<Self, String> {
        let mut pairs: Vec<(String, String)> = Vec::new();
        for item in spec.split(',') {
            let (name, value) = item
                .split_once('=')
                .ok_or_else(|| format!("--server-env item {item:?} is not NAME=VALUE"))?;
            let valid_name = name.len() > "KNOTREL_".len()
                && name.starts_with("KNOTREL_")
                && name
                    .bytes()
                    .all(|b| b.is_ascii_uppercase() || b.is_ascii_digit() || b == b'_');
            if !valid_name {
                return Err(format!(
                    "--server-env name {name:?} is not a KNOTREL_ setting"
                ));
            }
            if PROBE_OWNED_SETTINGS.contains(&name) {
                return Err(format!("--server-env cannot set {name}: the probe sets it"));
            }
            if pairs.iter().any(|(known, _)| known == name) {
                return Err(format!("--server-env sets {name} twice"));
            }
            pairs.push((name.to_owned(), value.to_owned()));
        }
        Ok(Self(pairs))
    }

    /// The settings as a JSON object, for the `start` record.
    fn to_json(&self) -> Value {
        Value::Object(
            self.0
                .iter()
                .map(|(name, value)| (name.clone(), json!(value)))
                .collect(),
        )
    }
}

/// Validates the revision 6 `--identity-headers SUBJECT` value: 1 to 256
/// bytes of `[A-Za-z0-9._-]` (a subset of the server's printable-ASCII rule).
fn parse_identity_subject(subject: &str) -> Result<String, String> {
    let valid = (1..=256).contains(&subject.len())
        && subject
            .bytes()
            .all(|b| b.is_ascii_alphanumeric() || matches!(b, b'.' | b'_' | b'-'));
    if valid {
        Ok(subject.to_owned())
    } else {
        Err(format!(
            "--identity-headers must be 1 to 256 bytes of [A-Za-z0-9._-], got {subject:?}"
        ))
    }
}

/// The headers of a revision 6 identity.
fn identity_headers(subject: &str) -> Vec<(&'static str, String)> {
    vec![
        ("x-knotrel-auth-subject", subject.to_owned()),
        ("x-knotrel-auth-roles", IDENTITY_ROLES.to_owned()),
    ]
}

/// Parses the revision 6 `--idle-graphs K` option: the number of registered
/// but empty graph resources created before the windows.
fn parse_idle_graphs(spec: &str) -> Result<u64, String> {
    spec.parse::<u64>()
        .ok()
        .filter(|count| *count <= IDLE_GRAPH_QUOTA && spec.bytes().all(|b| b.is_ascii_digit()))
        .ok_or_else(|| {
            format!("--idle-graphs must be K with 0 <= K <= {IDLE_GRAPH_QUOTA}, got {spec:?}")
        })
}

/// Creates one graph resource; returns its ID.
fn create_graph(conn: &mut Conn, name: &str) -> Result<String, String> {
    let body = format!(r#"{{"name":"{name}"}}"#);
    let (status, _, reply) = conn
        .request("POST", "/v1/graphs", &[], body.as_bytes())
        .map_err(|e| e.to_string())?;
    if status != 201 {
        return Err(format!(
            "POST /v1/graphs: {status} {}",
            String::from_utf8_lossy(&reply)
        ));
    }
    let value: Value = serde_json::from_slice(&reply).map_err(|e| e.to_string())?;
    value["id"]
        .as_str()
        .map(str::to_owned)
        .ok_or_else(|| "POST /v1/graphs: no id".to_owned())
}

/// The IDs of the graph resources `GET /v1/graphs` lists (all pages), in
/// listing order.
fn list_graphs(conn: &mut Conn) -> Result<Vec<String>, String> {
    let mut ids = Vec::new();
    let mut after: Option<String> = None;
    loop {
        let path = match &after {
            Some(cursor) => format!("/v1/graphs?limit=100&after={cursor}"),
            None => "/v1/graphs?limit=100".to_owned(),
        };
        let (status, _, reply) = conn
            .request("GET", &path, &[], b"")
            .map_err(|e| e.to_string())?;
        if status != 200 {
            return Err(format!(
                "GET /v1/graphs: {status} {}",
                String::from_utf8_lossy(&reply)
            ));
        }
        let value: Value = serde_json::from_slice(&reply).map_err(|e| e.to_string())?;
        for graph in value["graphs"].as_array().into_iter().flatten() {
            let id = graph["id"]
                .as_str()
                .ok_or_else(|| "GET /v1/graphs: a graph without id".to_owned())?;
            ids.push(id.to_owned());
        }
        match value["next_after"].as_str() {
            Some(cursor) => after = Some(cursor.to_owned()),
            None => return Ok(ids),
        }
    }
}

/// Checks that the registry holds exactly the `created` graphs: the listing
/// has the same IDs (no other, no duplicate), and each record reads back with
/// its ID and status `active`. Returns the number of records read back.
fn verify_registry(conn: &mut Conn, created: &[String]) -> Result<u64, String> {
    let listed = list_graphs(conn)?;
    let mut want: Vec<&String> = created.iter().collect();
    let mut have: Vec<&String> = listed.iter().collect();
    want.sort();
    have.sort();
    if want != have {
        return Err(format!(
            "GET /v1/graphs lists {} graphs, not the {} created ones",
            listed.len(),
            created.len()
        ));
    }
    let mut verified = 0u64;
    for id in created {
        let (status, _, reply) = conn
            .request("GET", &format!("/v1/graphs/{id}"), &[], b"")
            .map_err(|e| e.to_string())?;
        let value: Value = serde_json::from_slice(&reply).unwrap_or(Value::Null);
        if status != 200 || value["id"] != *id.as_str() || value["status"] != "active" {
            return Err(format!(
                "GET /v1/graphs/{id}: {status} {}",
                String::from_utf8_lossy(&reply)
            ));
        }
        verified += 1;
    }
    Ok(verified)
}

/// Revision 6 setup: creates `count` empty graph resources and verifies the
/// registry. Returns the created, listed and verified counts.
fn create_idle_graphs(address: SocketAddr, count: u64) -> Result<(u64, u64, u64), String> {
    let mut conn = Conn::connect(address).map_err(|e| e.to_string())?;
    let mut created = Vec::new();
    for i in 0..count {
        created.push(create_graph(&mut conn, &format!("probe-idle-{i}"))?);
    }
    let verified = verify_registry(&mut conn, &created)?;
    let n = created.len() as u64;
    Ok((n, n, verified))
}

/// True when a prelude reply is a 200 batch whose single result is
/// `connected: true`.
fn prelude_answer_ok(status: u16, reply: &[u8]) -> bool {
    if status != 200 {
        return false;
    }
    let value: Value = serde_json::from_slice(reply).unwrap_or(Value::Null);
    match value["results"].as_array() {
        Some(results) if results.len() == 1 => {
            results[0]["result"] == "connected" && results[0]["connected"] == Value::Bool(true)
        }
        _ => false,
    }
}

/// Number of error results in a 200 batch reply (a reply of another shape
/// counts as one error).
fn batch_error_results(reply: &[u8], expected: usize) -> usize {
    let value: Value = serde_json::from_slice(reply).unwrap_or(Value::Null);
    match value["results"].as_array() {
        Some(results) if results.len() == expected => results
            .iter()
            .filter(|item| item["result"] == "error")
            .count(),
        _ => 1,
    }
}

/// Thread count of a process: `ps -M -p PID` prints a header and one line per
/// thread on macOS.
fn thread_count(pid: u32) -> Option<u64> {
    let output = Command::new("ps")
        .args(["-M", "-p", &pid.to_string()])
        .output()
        .ok()?;
    if !output.status.success() {
        return None;
    }
    let lines = String::from_utf8_lossy(&output.stdout)
        .lines()
        .filter(|line| !line.trim().is_empty())
        .count() as u64;
    lines.checked_sub(1).filter(|threads| *threads > 0)
}

fn free_port() -> u16 {
    TcpListener::bind("127.0.0.1:0")
        .and_then(|listener| listener.local_addr())
        .map(|address| address.port())
        .expect("bind an ephemeral port")
}

/// Starts the server with a cleared environment and waits for `/health`.
/// `extra` (revision 6) is added after the probe's own settings.
#[allow(clippy::too_many_arguments)]
fn start_server(
    bin: &str,
    port: u16,
    mode: &str,
    lifecycle: bool,
    max_nodes: u64,
    engine: &str,
    max_edges: Option<u64>,
    extra: &[(String, String)],
    log: Option<&str>,
) -> Result<Child, String> {
    let mut command = Command::new(bin);
    // Revision 7: the server's stdout and stderr appended to one file.
    let (out, err) = match log {
        Some(path) => {
            let file = std::fs::OpenOptions::new()
                .create(true)
                .append(true)
                .open(path)
                .map_err(|e| format!("open --server-log {path}: {e}"))?;
            let copy = file.try_clone().map_err(|e| e.to_string())?;
            (Stdio::from(file), Stdio::from(copy))
        }
        None => (Stdio::null(), Stdio::null()),
    };
    command.env_clear();
    // Revision 5: only a prelude sets the edge limit (the default run keeps
    // the server's default environment).
    if let Some(max_edges) = max_edges {
        command.env("KNOTREL_MAX_EDGES", max_edges.to_string());
    }
    for (name, value) in extra {
        command.env(name, value);
    }
    let mut child = command
        .env("KNOTREL_ADDR", format!("127.0.0.1:{port}"))
        .env("KNOTREL_MODE", mode)
        .env("KNOTREL_ENGINE", engine)
        .env("KNOTREL_TOPOLOGY_LIFECYCLE", lifecycle.to_string())
        .env("KNOTREL_METRICS_ENABLED", "true")
        .env("KNOTREL_MAX_NODES", max_nodes.to_string())
        .stdout(out)
        .stderr(err)
        .spawn()
        .map_err(|e| format!("spawn {bin}: {e}"))?;
    let address: SocketAddr = ([127, 0, 0, 1], port).into();
    let deadline = Instant::now() + Duration::from_secs(20);
    while Instant::now() < deadline {
        if let Ok(mut conn) = Conn::connect(address)
            && let Ok((200, _, _)) = conn.request("GET", "/health", &[], b"")
        {
            return Ok(child);
        }
        thread::sleep(Duration::from_millis(20));
    }
    // Never leave the server running (revision 6: a server whose authenticator
    // refuses the probe's requests never answers `/health` with 200).
    let _ = child.kill();
    let _ = child.wait();
    Err("server did not become healthy within 20 s".into())
}

/// The deterministic test graph: a random recursive tree plus `n` random
/// extra edges (about `2n` edges, connected).
fn graph(n: u64, seed: u64) -> Vec<(u64, u64)> {
    let mut rng = Rng(seed | 1);
    let mut edges: Vec<(u64, u64)> = (1..n).map(|v| (v, rng.below(v))).collect();
    let mut seen: std::collections::HashSet<(u64, u64)> =
        edges.iter().map(|&(a, b)| (a.min(b), a.max(b))).collect();
    while edges.len() < (2 * n - 1) as usize {
        let (a, b) = (rng.below(n), rng.below(n));
        if a != b && seen.insert((a.min(b), a.max(b))) {
            edges.push((a, b));
        }
    }
    edges
}

fn op_json(op: &str, a: u64, b: Option<u64>, flag: Option<(&str, bool)>) -> String {
    let mut text = match b {
        Some(b) => format!(r#"{{"op":"{op}","source":"{a}","target":"{b}""#),
        None => format!(r#"{{"op":"{op}","node":"{a}""#),
    };
    if let Some((name, value)) = flag {
        text.push_str(&format!(r#","{name}":{value}"#));
    }
    text.push('}');
    text
}

/// Per-client operation stream. Mutations touch only state owned by the
/// client and are undone in alternation, so the graph returns to its initial
/// state every two mutations of the same item.
struct Workload {
    rng: Rng,
    n: u64,
    mix: String,
    /// Client-owned extra edges (absent from the base graph) for link/cut.
    own_edges: Vec<(u64, u64)>,
    /// Client-owned base edges for set_edge_enabled.
    own_base: Vec<(u64, u64)>,
    /// Client-owned nodes for set_node_active.
    own_nodes: Vec<u64>,
    cursor: usize,
    phase: bool,
}

impl Workload {
    fn next_op(&mut self) -> String {
        let mutate_percent = match self.mix.as_str() {
            "read100" => 0,
            "read95" => 5,
            "mixed50" | "lifecycle50" => 50,
            other => panic!("unknown mix {other}"),
        };
        if self.rng.below(100) >= mutate_percent {
            let (a, b) = (self.rng.below(self.n), self.rng.below(self.n));
            return op_json("connected", a, Some(b), None);
        }
        // Advance through owned items; flip the phase after a full pass.
        let index = self.cursor;
        // The phase of this item is read before a pass boundary flips it
        // (revision 1 gave the last item of a pass the next pass's phase).
        let phase = self.phase;
        self.cursor += 1;
        let pool = if self.mix == "lifecycle50" {
            self.own_nodes.len() + self.own_base.len()
        } else {
            self.own_edges.len()
        };
        if self.cursor == pool {
            self.cursor = 0;
            self.phase = !self.phase;
        }
        if self.mix == "lifecycle50" {
            if index < self.own_nodes.len() {
                op_json(
                    "set_node_active",
                    self.own_nodes[index],
                    None,
                    Some(("active", phase)),
                )
            } else {
                let (a, b) = self.own_base[index - self.own_nodes.len()];
                op_json("set_edge_enabled", a, Some(b), Some(("enabled", phase)))
            }
        } else {
            let (a, b) = self.own_edges[index];
            op_json(if phase { "cut" } else { "link" }, a, Some(b), None)
        }
    }
}

/// Parsed Prometheus histogram series: bucket upper bounds with cumulative
/// counts, sum and count, keyed by metric name and label string.
type Histograms = BTreeMap<String, (Vec<(f64, f64)>, f64, f64)>;

fn scrape(address: SocketAddr) -> Result<(Histograms, BTreeMap<String, f64>), String> {
    let mut conn = Conn::connect(address).map_err(|e| e.to_string())?;
    let (status, _, body) = conn
        .request("GET", "/metrics", &[], b"")
        .map_err(|e| e.to_string())?;
    if status != 200 {
        return Err(format!("/metrics: {status}"));
    }
    let text = String::from_utf8_lossy(&body);
    let mut histograms: Histograms = BTreeMap::new();
    let mut gauges = BTreeMap::new();
    for line in text
        .lines()
        .filter(|l| !l.starts_with('#') && !l.is_empty())
    {
        let Some((series, value)) = line.rsplit_once(' ') else {
            continue;
        };
        let value: f64 = value.parse().unwrap_or(f64::NAN);
        let (name, labels) = match series.split_once('{') {
            Some((name, labels)) => (name, labels.trim_end_matches('}')),
            None => (series, ""),
        };
        let strip_le = |labels: &str| -> (String, Option<f64>) {
            let mut le = None;
            let rest: Vec<&str> = labels
                .split(',')
                .filter(|part| {
                    if let Some(bound) = part.strip_prefix("le=\"") {
                        le = bound
                            .trim_end_matches('"')
                            .parse()
                            .ok()
                            .or(Some(f64::INFINITY));
                        false
                    } else {
                        !part.is_empty()
                    }
                })
                .collect();
            (rest.join(","), le)
        };
        if let Some(base) = name.strip_suffix("_bucket") {
            let (key, le) = strip_le(labels);
            let entry =
                histograms
                    .entry(format!("{base}{{{key}}}"))
                    .or_insert((Vec::new(), 0.0, 0.0));
            entry.0.push((le.unwrap_or(f64::INFINITY), value));
        } else if let Some(base) = name.strip_suffix("_sum") {
            histograms
                .entry(format!("{base}{{{labels}}}"))
                .or_insert((Vec::new(), 0.0, 0.0))
                .1 = value;
        } else if let Some(base) = name.strip_suffix("_count") {
            histograms
                .entry(format!("{base}{{{labels}}}"))
                .or_insert((Vec::new(), 0.0, 0.0))
                .2 = value;
        } else {
            gauges.insert(format!("{name}{{{labels}}}"), value);
        }
    }
    Ok((histograms, gauges))
}

/// Mean and bucket quantiles of the difference of two histogram scrapes.
fn histogram_delta(before: &Histograms, after: &Histograms) -> Value {
    let mut out = serde_json::Map::new();
    for (key, (buckets, sum, count)) in after {
        let (old_buckets, old_sum, old_count) =
            before.get(key).cloned().unwrap_or((Vec::new(), 0.0, 0.0));
        let count = count - old_count;
        if count <= 0.0 {
            continue;
        }
        let delta: Vec<(f64, f64)> = buckets
            .iter()
            .map(|&(le, c)| {
                let old = old_buckets
                    .iter()
                    .find(|(b, _)| *b == le)
                    .map_or(0.0, |&(_, c)| c);
                (le, c - old)
            })
            .collect();
        let quantile = |q: f64| {
            delta
                .iter()
                .find(|&&(_, c)| c >= q * count)
                .map(|&(le, _)| {
                    if le.is_finite() {
                        json!(le)
                    } else {
                        json!("+Inf")
                    }
                })
                .unwrap_or(Value::Null)
        };
        out.insert(
            key.clone(),
            json!({"count": count, "mean_s": (sum - old_sum) / count,
                   "p50_le_s": quantile(0.5), "p99_le_s": quantile(0.99)}),
        );
    }
    Value::Object(out)
}

fn percentile(sorted: &[u64], q: f64) -> u64 {
    if sorted.is_empty() {
        return 0;
    }
    let rank = ((q * sorted.len() as f64).ceil() as usize).clamp(1, sorted.len());
    sorted[rank - 1]
}

fn rss_kib(pid: u32) -> Option<u64> {
    let output = Command::new("ps")
        .args(["-o", "rss=", "-p", &pid.to_string()])
        .output()
        .ok()?;
    String::from_utf8_lossy(&output.stdout).trim().parse().ok()
}

/// Maximum `GET /v1/stats` attempts per refresh (revision 4; 12 in revision 3).
const REFRESH_ATTEMPTS: u32 = 10;

/// Overall time budget of one refresh, from its first request (revision 4): one period
/// of the background import cadence (one import per second, start to start). A refresh
/// that cannot finish within one period has stalled the background activity.
const REFRESH_BUDGET: Duration = Duration::from_millis(1_000);

/// Read timeout outside a refresh (as set by [`Conn::connect`]).
const READ_TIMEOUT: Duration = Duration::from_secs(60);

/// Connect timeout used to replace a connection after a refresh I/O error once
/// the budget is spent (revision 4).
const RECONNECT_FLOOR: Duration = Duration::from_millis(200);

/// Backoff before refresh attempt `attempt + 1` (revision 3): 10 ms doubling to 160 ms.
fn refresh_backoff(attempt: u32) -> Duration {
    Duration::from_millis(10u64 << attempt.min(4))
}

/// Outcome of one bounded `If-Match` refresh (revisions 3 and 4).
#[derive(Debug, Default, PartialEq, Eq)]
struct Refresh {
    etag: Option<String>,
    attempts: u32,
    refused_503: u32,
    io_errors: u32,
    other: u32,
    latency_ns: u64,
    /// Why an unsuccessful refresh stopped without a definite answer:
    /// `deadline` (the budget ran out) or `attempts` (the cap was reached).
    exhausted: Option<&'static str>,
}

/// Reads the live `ETag` from `GET /v1/stats`, retrying a 503 or an I/O error
/// with [`refresh_backoff`], within `budget` from the first request and at most
/// [`REFRESH_ATTEMPTS`] attempts. Each request's read timeout is the remaining
/// budget, and a backoff never sleeps past it. Any other status ends the
/// refresh unsuccessfully. A broken connection is replaced (connect bounded by
/// the remaining budget). The connection's read timeout is restored on return.
fn refresh_etag(conn: &mut Conn, address: SocketAddr, budget: Duration) -> Refresh {
    let start = Instant::now();
    let deadline = start + budget;
    let mut out = Refresh::default();
    loop {
        if out.attempts >= REFRESH_ATTEMPTS {
            out.exhausted = Some("attempts");
            break;
        }
        if out.attempts > 0 {
            let left = deadline.saturating_duration_since(Instant::now());
            thread::sleep(refresh_backoff(out.attempts - 1).min(left));
        }
        let left = deadline.saturating_duration_since(Instant::now());
        if left.is_zero() {
            out.exhausted = Some("deadline");
            break;
        }
        let _ = conn.set_read_timeout(left);
        out.attempts += 1;
        match conn.request("GET", &route("/v1/stats"), &[], b"") {
            Ok((200, headers, _)) => {
                out.etag = headers
                    .iter()
                    .find(|(k, _)| k == "etag")
                    .map(|(_, v)| v.clone());
                if out.etag.is_none() {
                    out.other += 1;
                }
                break;
            }
            Ok((503, _, _)) => out.refused_503 += 1,
            Ok(_) => {
                out.other += 1;
                break;
            }
            Err(_) => {
                out.io_errors += 1;
                // Always replace the connection: a late reply may be queued on it.
                // When the budget is spent, reconnect with a short fixed timeout; if
                // that fails too, poison it so no later request reads the late reply.
                let left = deadline.saturating_duration_since(Instant::now());
                match Conn::connect_within(address, left.max(RECONNECT_FLOOR)) {
                    Ok(fresh) => *conn = fresh,
                    Err(_) => conn.poisoned = true,
                }
            }
        }
    }
    let _ = conn.set_read_timeout(READ_TIMEOUT);
    let _ = conn.writer.set_write_timeout(None);
    out.latency_ns = start.elapsed().as_nanos() as u64;
    out
}

/// Revision 3 import accounting for one background configuration.
#[derive(Debug, Default)]
struct ImportStats {
    stats_attempts: u64,
    stats_refused_503: u64,
    stats_io_errors: u64,
    stats_other: u64,
    refreshes: u64,
    refresh_exhausted: u64,
    refresh_exhausted_deadline: u64,
    refresh_exhausted_attempts: u64,
    refresh_failed_status: u64,
    refresh_latencies: Vec<u64>,
    attempted: u64,
    precondition_412: u64,
    retries: u64,
    precondition_after_refresh: u64,
}

impl ImportStats {
    /// Records a refresh; returns its token, or the failure kind
    /// (`refresh-exhausted-deadline` or `refresh-exhausted-attempts` when
    /// refusals or I/O errors used up the budget or the attempt cap,
    /// `refresh-failed-status` for any other status or a 200 without an
    /// `ETag`).
    fn record(&mut self, refresh: Refresh) -> Result<String, &'static str> {
        self.stats_attempts += u64::from(refresh.attempts);
        self.stats_refused_503 += u64::from(refresh.refused_503);
        self.stats_io_errors += u64::from(refresh.io_errors);
        self.stats_other += u64::from(refresh.other);
        self.refreshes += 1;
        self.refresh_latencies.push(refresh.latency_ns);
        match refresh.etag {
            Some(tag) => Ok(tag),
            None if refresh.other > 0 => {
                self.refresh_failed_status += 1;
                Err("refresh-failed-status")
            }
            None => {
                self.refresh_exhausted += 1;
                if refresh.exhausted == Some("attempts") {
                    self.refresh_exhausted_attempts += 1;
                    Err("refresh-exhausted-attempts")
                } else {
                    self.refresh_exhausted_deadline += 1;
                    Err("refresh-exhausted-deadline")
                }
            }
        }
    }

    /// True when the configuration's imports cannot be taken as successful.
    fn starved(&self, completed: u64) -> bool {
        self.refresh_exhausted > 0
            || self.refresh_failed_status > 0
            || self.precondition_after_refresh > 0
            || completed < self.attempted
    }

    fn summary(&mut self, completed: u64) -> Value {
        self.refresh_latencies.sort_unstable();
        json!({"stats_attempts": self.stats_attempts, "stats_refused_503": self.stats_refused_503,
               "stats_io_errors": self.stats_io_errors, "stats_other": self.stats_other,
               "refreshes": self.refreshes, "refresh_exhausted": self.refresh_exhausted,
               "refresh_exhausted_deadline": self.refresh_exhausted_deadline,
               "refresh_exhausted_attempts": self.refresh_exhausted_attempts,
               "refresh_budget_ms": REFRESH_BUDGET.as_millis() as u64,
               "refresh_failed_status": self.refresh_failed_status,
               "refresh_latency_p50_ns": percentile(&self.refresh_latencies, 0.5),
               "refresh_latency_max_ns": self.refresh_latencies.last().copied().unwrap_or(0),
               "imports_attempted": self.attempted, "imports_completed": completed,
               "precondition_412": self.precondition_412, "retries": self.retries,
               "precondition_after_refresh": self.precondition_after_refresh,
               "import_starved": self.starved(completed)})
    }
}

/// Sends one replacement import with the stored token; after a `412`,
/// refreshes the token ([`refresh_etag`]) and retries once (revision 3).
/// Returns the final response; the caller accounts it as before.
fn import_with_refresh(
    conn: &mut Conn,
    address: SocketAddr,
    feeder: &mut Feeder,
    body: &[u8],
    imports: &mut ImportStats,
    failure_kinds: &mut BTreeMap<String, u64>,
) -> Result<(u16, Headers, Value), String> {
    imports.attempted += 1;
    let etag = feeder.etag.clone();
    let result = post_feeder(conn, feeder, "/v1/feeder/import", body, Some(&etag));
    if !matches!(result, Ok((412, _, _))) {
        return result;
    }
    imports.precondition_412 += 1;
    let tag = match imports.record(refresh_etag(conn, address, REFRESH_BUDGET)) {
        Ok(tag) => tag,
        Err(kind) => {
            // The caller then counts the 412 as this import's failure, so one
            // import records two failure kinds (PROTOCOL §11).
            *failure_kinds.entry(kind.into()).or_default() += 1;
            return result;
        }
    };
    feeder.etag = tag;
    imports.retries += 1;
    let etag = feeder.etag.clone();
    let retried = post_feeder(conn, feeder, "/v1/feeder/import", body, Some(&etag));
    if matches!(retried, Ok((412, _, _))) {
        imports.precondition_412 += 1;
        imports.precondition_after_refresh += 1;
    }
    retried
}

/// Source-managed state shared by setup and background threads.
struct Feeder {
    instance: String,
    generation: u64,
    etag: String,
    sequence: u64,
    position: String,
}

fn feeder_headers(instance: &str) -> Vec<(&'static str, String)> {
    vec![("x-knotrel-instance-id", instance.to_owned())]
}

fn import_body(
    feeder: &Feeder,
    mode: &str,
    n: u64,
    edges: &[(u64, u64)],
    position: &str,
) -> Vec<u8> {
    let gid = graph_id();
    let mut body = format!(
        r#"{{"mode":"{mode}","instance_id":"{}","graph_id":"{gid}","source_id":"src","source_epoch":"e1","source_position":"{position}","feeder_session_id":"probe","feeder_epoch":1,"nodes":["#,
        feeder.instance
    );
    for v in 0..n {
        if v > 0 {
            body.push(',');
        }
        body.push_str(&format!(r#""{v}""#));
    }
    body.push_str(r#"],"edges":["#);
    for (i, (a, b)) in edges.iter().enumerate() {
        if i > 0 {
            body.push(',');
        }
        body.push_str(&format!(r#"{{"source":"{a}","target":"{b}"}}"#));
    }
    body.push_str("]}");
    body.into_bytes()
}

fn post_feeder(
    conn: &mut Conn,
    feeder: &Feeder,
    path: &str,
    body: &[u8],
    etag: Option<&str>,
) -> Result<(u16, Headers, Value), String> {
    let mut headers: Vec<(&str, String)> = feeder_headers(&feeder.instance);
    if let Some(etag) = etag {
        headers.push(("if-match", etag.to_owned()));
    }
    let borrowed: Vec<(&str, &str)> = headers.iter().map(|(k, v)| (*k, v.as_str())).collect();
    let (status, response_headers, reply) = conn
        .request("POST", &route(path), &borrowed, body)
        .map_err(|e| e.to_string())?;
    let value = serde_json::from_slice(&reply).unwrap_or(Value::Null);
    Ok((status, response_headers, value))
}

fn session_body(instance: &str) -> Vec<u8> {
    format!(r#"{{"instance_id":"{instance}","feeder_session_id":"probe","feeder_epoch":1,"lease_duration_ms":60000}}"#).into_bytes()
}

/// Loads the graph: standalone through batches of links, source-managed
/// through one `create_only` import.
fn setup(
    address: SocketAddr,
    mode: &str,
    n: u64,
    edges: &[(u64, u64)],
) -> Result<Option<Feeder>, String> {
    let mut conn = Conn::connect(address).map_err(|e| e.to_string())?;
    if mode == "standalone" {
        let mut ops: Vec<String> = (0..n).map(|v| op_json("add_node", v, None, None)).collect();
        ops.extend(
            edges
                .iter()
                .map(|&(a, b)| op_json("link", a, Some(b), None)),
        );
        for chunk in ops.chunks(1024) {
            let body = format!(r#"{{"operations":[{}]}}"#, chunk.join(","));
            let (status, _, reply) = conn
                .request("POST", &route("/v1/batch"), &[], body.as_bytes())
                .map_err(|e| e.to_string())?;
            if status != 200 {
                return Err(format!(
                    "setup batch: {status} {}",
                    String::from_utf8_lossy(&reply)
                ));
            }
        }
        return Ok(None);
    }
    let (_, _, info) = conn
        .request("GET", "/v1/info", &[], b"")
        .map_err(|e| e.to_string())?;
    let info: Value = serde_json::from_slice(&info).map_err(|e| e.to_string())?;
    let instance = match info["instance_id"].as_str() {
        Some(instance) => instance.to_owned(),
        // Revision 7: a standalone server (source-managed target graph) reports
        // its instance only in the `X-Knotrel-Instance-Id` header of
        // `GET /v1/stats` (knotrel docs/http-api.md, `GET /v1/info`).
        None if TARGET.get().is_some() => {
            let (status, headers, _) = conn
                .request("GET", "/v1/stats", &[], b"")
                .map_err(|e| e.to_string())?;
            headers
                .iter()
                .find(|(k, _)| k == "x-knotrel-instance-id")
                .map(|(_, v)| v.clone())
                .ok_or(format!("no instance_id: GET /v1/stats {status}"))?
        }
        None => return Err("no instance_id".into()),
    };
    let mut feeder = Feeder {
        instance,
        generation: 0,
        etag: String::new(),
        sequence: 0,
        position: "p0".into(),
    };
    let (status, _, reply) = post_feeder(
        &mut conn,
        &feeder,
        "/v1/feeder/session",
        &session_body(&feeder.instance),
        None,
    )?;
    if status != 200 {
        return Err(format!("session: {status} {reply}"));
    }
    let body = import_body(&feeder, "create_only", n, edges, "p0");
    let (status, headers, reply) =
        post_feeder(&mut conn, &feeder, "/v1/feeder/import", &body, None)?;
    if status != 201 {
        return Err(format!("import: {status} {reply}"));
    }
    feeder.generation = reply["generation"].as_u64().ok_or("no generation")?;
    feeder.etag = headers
        .iter()
        .find(|(k, _)| k == "etag")
        .map(|(_, v)| v.clone())
        .ok_or("no etag")?;
    Ok(Some(feeder))
}

/// Revision 5: loads the prelude chain (standalone), through the same batch
/// path as the random graph. Every operation's result is checked, so a refused
/// vertex or link (a limit) fails the run instead of leaving a shorter chain.
fn load_chain(address: SocketAddr, prelude: &Prelude) -> Result<(), String> {
    let mut conn = Conn::connect(address).map_err(|e| e.to_string())?;
    for chunk in prelude.ops().chunks(1024) {
        let body = format!(r#"{{"operations":[{}]}}"#, chunk.join(","));
        let (status, _, reply) = conn
            .request("POST", &route("/v1/batch"), &[], body.as_bytes())
            .map_err(|e| e.to_string())?;
        if status != 200 || batch_error_results(&reply, chunk.len()) > 0 {
            return Err(format!(
                "prelude setup batch: {status} {}",
                String::from_utf8_lossy(&reply)
            ));
        }
    }
    Ok(())
}

/// Runs one configuration and returns its JSON record.
#[allow(clippy::too_many_arguments)]
fn run_config(
    address: SocketAddr,
    pid: Option<u32>,
    config: &Value,
    n: u64,
    edges: &Arc<Vec<(u64, u64)>>,
    feeder: &mut Option<Feeder>,
    seed: u64,
    ordinal: u64,
    prelude: Option<&Prelude>,
) -> Result<Value, String> {
    let mix = config["mix"].as_str().ok_or("mix")?.to_owned();
    let batch = config["batch"].as_u64().ok_or("batch")? as usize;
    let clients = config["clients"].as_u64().ok_or("clients")? as usize;
    let warmup = Duration::from_millis(config["warmup_ms"].as_u64().ok_or("warmup_ms")?);
    let measure = Duration::from_millis(config["measure_ms"].as_u64().ok_or("measure_ms")?);
    let open_rate = config["open_rate"].as_f64();
    let background = config["background"].as_str().unwrap_or("none").to_owned();

    // Renew the feeder lease before each configuration.
    if let Some(feeder) = feeder.as_ref() {
        let mut conn = Conn::connect(address).map_err(|e| e.to_string())?;
        let body = format!(
            r#"{{"instance_id":"{}","feeder_session_id":"probe","feeder_epoch":1}}"#,
            feeder.instance
        );
        let (status, _, reply) = post_feeder(
            &mut conn,
            feeder,
            "/v1/feeder/heartbeat",
            body.as_bytes(),
            None,
        )?;
        if status != 200 {
            return Err(format!("heartbeat: {status} {reply}"));
        }
    }

    let stop = Arc::new(AtomicBool::new(false));
    let config_start = Instant::now();
    let start_barrier = Arc::new(Barrier::new(clients + 1));
    // Revision 5: every client's prelude query returns before the epoch is set.
    let prelude_barrier = prelude.map(|_| Arc::new(Barrier::new(clients + 1)));
    let epoch = Arc::new(std::sync::OnceLock::<Instant>::new());
    let mut handles = Vec::new();
    for client in 0..clients {
        let stop = Arc::clone(&stop);
        let start_barrier = Arc::clone(&start_barrier);
        let epoch = Arc::clone(&epoch);
        let edges = Arc::clone(edges);
        let mix = mix.clone();
        let prelude_query = prelude.map(Prelude::query_body);
        let prelude_barrier = prelude_barrier.clone();
        handles.push(thread::spawn(move || -> Result<Value, String> {
            let mut rng = Rng((seed ^ 0x9e37_79b9_7f4a_7c15).wrapping_add(client as u64 * 7919) | 1);
            // Disjoint ownership: client c owns items with index ≡ c (mod clients).
            let own_nodes: Vec<u64> = (0..n).filter(|v| *v as usize % clients == client).take(64).collect();
            let own_base: Vec<(u64, u64)> = edges.iter().copied().enumerate().filter(|(i, _)| i % clients == client).map(|(_, e)| e).take(64).collect();
            let own_edges: Vec<(u64, u64)> = (0..64u64)
                .map(|k| {
                    // Extra edges between nodes n+.. are never in the base
                    // graph: endpoints are new IDs owned by this client.
                    // Each configuration gets fresh IDs (256 per client), so
                    // edges left linked by an earlier configuration on the
                    // same server do not turn its links into no-ops.
                    let base = n + 1_000_000 * (client as u64 + 1) + 256 * ordinal;
                    (base + 2 * k, base + 2 * k + 1)
                })
                .collect();
            let mut workload = Workload { rng: Rng(rng.next() | 1), n, mix, own_edges, own_base, own_nodes, cursor: 0, phase: false };
            let mut conn = Conn::connect(address).map_err(|e| e.to_string())?;
            // Revision 5: one large query per client, before the barrier.
            let mut prelude_result = None;
            if let (Some(body), Some(barrier)) = (&prelude_query, &prelude_barrier) {
                let sent = Instant::now();
                let mut refused = 0u64;
                let ok = loop {
                    match conn.request("POST", &route("/v1/batch"), &[], body.as_bytes()) {
                        // An admission refusal is resent unchanged (as in the
                        // window) until the prelude deadline.
                        Ok((503, _, _)) if sent.elapsed() < PRELUDE_DEADLINE => {
                            refused += 1;
                            thread::sleep(Duration::from_millis(10));
                        }
                        Ok((status, _, reply)) => break prelude_answer_ok(status, &reply),
                        Err(_) => {
                            // Never leave before the barrier (main waits on it);
                            // a failed reconnect surfaces in the window loop.
                            if let Ok(fresh) = Conn::connect(address) {
                                conn = fresh;
                            }
                            break false;
                        }
                    }
                };
                prelude_result = Some((ok, sent.elapsed().as_nanos() as u64, refused));
                barrier.wait();
            }
            start_barrier.wait();
            let t0 = *epoch.get().expect("epoch set before the barrier releases");
            let measure_start = t0 + warmup;
            let measure_end = measure_start + measure;
            let interval = open_rate.map(|rate| Duration::from_secs_f64(clients as f64 / rate));
            let mut next_due = t0 + interval.map_or(Duration::ZERO, |i| i.mul_f64(client as f64 / clients as f64));
            let mut latencies = Vec::new();
            let mut statuses: BTreeMap<u16, u64> = BTreeMap::new();
            let mut errors = 0u64;
            let mut operations = 0u64;
            let mut item_errors: BTreeMap<String, u64> = BTreeMap::new();
            let mut noop_mutations = 0u64;
            // A body refused with a non-200 status is sent again unchanged,
            // so skipped toggles do not desynchronize the link/cut phases.
            let mut pending_body: Option<String> = None;
            // Revision 8: the expected 421, its hint checks and owners.
            let expecting = EXPECT.get().cloned();
            let (mut hint_invalid, mut unexpected) = (0u64, 0u64);
            let mut hint_owners: BTreeMap<String, u64> = BTreeMap::new();
            loop {
                let due = match interval {
                    Some(interval) => {
                        let due = next_due;
                        next_due += interval;
                        let now = Instant::now();
                        if due > now {
                            thread::sleep(due - now);
                        }
                        due
                    }
                    None => Instant::now(),
                };
                if due >= measure_end || stop.load(Ordering::Relaxed) {
                    break;
                }
                let body = pending_body.take().unwrap_or_else(|| {
                    let ops: Vec<String> = (0..batch).map(|_| workload.next_op()).collect();
                    format!(r#"{{"operations":[{}]}}"#, ops.join(","))
                });
                let result = conn.request("POST", &route("/v1/batch"), &[], body.as_bytes());
                let done = Instant::now();
                let in_window = due >= measure_start;
                match result {
                    // Revision 8: the expected answer is the outcome; nothing
                    // is applied, so nothing is resent.
                    Ok((status, _, reply)) if expecting.is_some() => {
                        if in_window {
                            *statuses.entry(status).or_default() += 1;
                            let expect = expecting.as_ref().expect("guarded");
                            match expect.classify(status, &reply) {
                                Answer::Expected(node) => {
                                    *hint_owners.entry(node).or_default() += 1;
                                    latencies.push((done - due).as_nanos() as u64);
                                }
                                Answer::HintInvalid => {
                                    hint_invalid += 1;
                                    errors += 1;
                                }
                                Answer::Unexpected => {
                                    unexpected += 1;
                                    errors += 1;
                                }
                            }
                        }
                    }
                    Ok((status, _, reply)) => {
                        if status != 200 {
                            pending_body = Some(body);
                        }
                        if in_window {
                            *statuses.entry(status).or_default() += 1;
                            if status == 200 {
                                let value: Value = serde_json::from_slice(&reply).unwrap_or(Value::Null);
                                match value["results"].as_array() {
                                    Some(results) if results.len() == batch => {
                                        for item in results {
                                            match item["result"].as_str() {
                                                Some("error") => {
                                                    let code = item["code"].as_str().unwrap_or("unknown").to_owned();
                                                    *item_errors.entry(code).or_default() += 1;
                                                }
                                                Some("changed") if item["changed"] == Value::Bool(false) => noop_mutations += 1,
                                                _ => {}
                                            }
                                        }
                                        latencies.push((done - due).as_nanos() as u64);
                                        operations += batch as u64;
                                    }
                                    _ => errors += 1,
                                }
                            }
                        }
                    }
                    Err(_) => {
                        errors += 1;
                        unexpected += 1;
                        conn = Conn::connect(address).map_err(|e| e.to_string())?;
                    }
                }
            }
            let mut record = json!({"latencies": latencies, "statuses": statuses, "errors": errors, "operations": operations,
                      "item_errors": item_errors, "noop_mutations": noop_mutations});
            if expecting.is_some() {
                record["hint_invalid"] = json!(hint_invalid);
                record["unexpected"] = json!(unexpected);
                record["hint_owners"] = json!(hint_owners);
            }
            if let Some((ok, latency, refused)) = prelude_result {
                record["prelude_ok"] = Value::Bool(ok);
                record["prelude_ns"] = json!(latency);
                record["prelude_refused_503"] = json!(refused);
            }
            Ok(record)
        }));
    }

    // Background activity (source-managed only).
    let background_handle = if background != "none" {
        let feeder_state = feeder
            .take()
            .ok_or("background activity needs source-managed mode")?;
        let stop = Arc::clone(&stop);
        let edges = Arc::clone(edges);
        let background = background.clone();
        Some(thread::spawn(move || -> (Feeder, Value) {
            let mut feeder_state = feeder_state;
            let mut conn = Conn::connect(address).expect("background connection");
            let mut count = 0u64;
            let mut failures = 0u64;
            let mut refused = 0u64;
            let mut failure_kinds: BTreeMap<String, u64> = BTreeMap::new();
            let mut durations = Vec::new();
            let mut toggled = false;
            let mut pending_events: Option<String> = None;
            let mut imports = ImportStats::default();
            if background == "import" {
                // The stored ETag may be stale (events of an earlier
                // configuration advance the state version): read it fresh,
                // with bounded retries (revision 3).
                // A failed initial refresh counts in `failures` (PROTOCOL §11).
                match imports.record(refresh_etag(&mut conn, address, REFRESH_BUDGET)) {
                    Ok(tag) => feeder_state.etag = tag,
                    Err(kind) => {
                        failures += 1;
                        *failure_kinds.entry(kind.into()).or_default() += 1;
                    }
                }
            }
            let describe = |result: &Result<(u16, Headers, Value), String>| -> String {
                match result {
                    Ok((status, _, reply)) => format!(
                        "{status} {}",
                        reply["code"]
                            .as_str()
                            .or(reply["error"]["code"].as_str())
                            .unwrap_or("-")
                    ),
                    Err(e) => format!("io: {e}"),
                }
            };
            while !stop.load(Ordering::Relaxed) {
                let start = Instant::now();
                if background == "import" {
                    // Revision 4: a refresh that could not replace a timed-out
                    // connection poisoned it; reconnect before the next import so the
                    // import is actually sent (its failure accounting stays honest).
                    if conn.poisoned {
                        conn = Conn::connect(address).expect("background reconnection");
                    }
                    let position = format!("i{count}");
                    let body = import_body(&feeder_state, "replace", n, &edges, &position);
                    let result = import_with_refresh(
                        &mut conn,
                        address,
                        &mut feeder_state,
                        &body,
                        &mut imports,
                        &mut failure_kinds,
                    );
                    match result {
                        Ok((201, ref headers, ref reply)) => {
                            feeder_state.generation = reply["generation"].as_u64().unwrap_or(0);
                            if let Some((_, tag)) = headers.iter().find(|(k, _)| k == "etag") {
                                feeder_state.etag = tag.clone();
                            }
                            feeder_state.sequence = 0;
                            feeder_state.position = position;
                            count += 1;
                        }
                        Ok((503, _, _)) => {
                            refused += 1;
                            *failure_kinds.entry(describe(&result)).or_default() += 1;
                        }
                        _ => {
                            failures += 1;
                            *failure_kinds.entry(describe(&result)).or_default() += 1;
                            if result.is_err() {
                                conn = Conn::connect(address).expect("background reconnection");
                            }
                        }
                    }
                    durations.push(start.elapsed().as_nanos() as u64);
                    // One import per second (start to start).
                    let elapsed = start.elapsed();
                    if elapsed < Duration::from_secs(1) {
                        let mut left = Duration::from_secs(1) - elapsed;
                        while left > Duration::ZERO && !stop.load(Ordering::Relaxed) {
                            let step = left.min(Duration::from_millis(20));
                            thread::sleep(step);
                            left -= step;
                        }
                    }
                } else {
                    // Feeder catch-up: closed-loop event batches of 64
                    // link/cut toggles on feeder-owned extra edges. A body
                    // refused with 503 is resent unchanged.
                    let body = match pending_events.take() {
                        Some(body) => body,
                        None => {
                            let mut events = Vec::new();
                            for k in 0..64u64 {
                                let sequence = feeder_state.sequence + 1;
                                let position = format!("e{}-{sequence}", feeder_state.generation);
                                let (a, b) =
                                    (n + 1000 * ordinal + 10 * k, n + 1000 * ordinal + 10 * k + 1);
                                events.push(format!(
                            r#"{{"event_id":"ev-{}-{sequence}","delivery_sequence":{sequence},"prev_delivery_sequence":{},"source_position":"{position}","prev_source_position":"{}","op":"{}","source":"{a}","target":"{b}"}}"#,
                            feeder_state.generation,
                            feeder_state.sequence,
                            feeder_state.position,
                            if toggled { "cut" } else { "link" }
                        ));
                                feeder_state.sequence = sequence;
                                feeder_state.position = position;
                            }
                            toggled = !toggled;
                            format!(
                                r#"{{"instance_id":"{}","graph_id":"{}","generation":{},"feeder_session_id":"probe","feeder_epoch":1,"source_id":"src","source_epoch":"e1","events":[{}]}}"#,
                                feeder_state.instance,
                                graph_id(),
                                feeder_state.generation,
                                events.join(",")
                            )
                        }
                    };
                    let result = post_feeder(
                        &mut conn,
                        &feeder_state,
                        "/v1/feeder/events",
                        body.as_bytes(),
                        None,
                    );
                    match result {
                        Ok((200, _, _)) => {
                            count += 64;
                            durations.push(start.elapsed().as_nanos() as u64);
                        }
                        Ok((503, _, _)) => {
                            refused += 1;
                            *failure_kinds.entry(describe(&result)).or_default() += 1;
                            pending_events = Some(body);
                            thread::sleep(Duration::from_millis(10));
                        }
                        _ => {
                            failures += 1;
                            *failure_kinds.entry(describe(&result)).or_default() += 1;
                            break;
                        }
                    }
                }
            }
            durations.sort_unstable();
            let mut summary = json!({"kind": background, "completed": count, "failures": failures,
                                 "refused_503": refused, "failure_kinds": failure_kinds,
                                 "p50_ns": percentile(&durations, 0.5), "max_ns": durations.last().copied().unwrap_or(0)});
            if background == "import" {
                // Revision 3 accounting; `p50_ns`/`max_ns` above already include
                // refresh and retry time (each duration spans the whole attempt).
                summary["imports"] = imports.summary(count);
            }
            (feeder_state, summary)
        }))
    } else {
        None
    };

    let mut prelude_phase = None;
    if let Some(barrier) = &prelude_barrier {
        barrier.wait();
        prelude_phase = Some((
            config_start.elapsed().as_nanos() as u64,
            pid.and_then(rss_kib),
        ));
    }
    let start = Instant::now();
    epoch.set(start).expect("epoch set once");
    start_barrier.wait();
    // Warmup, then bracket the measure window with scrapes and sample
    // outstanding jobs.
    thread::sleep(warmup.saturating_sub(start.elapsed()));
    let (hist_before, _) = scrape_window(address)?;
    let mut outstanding = Vec::new();
    let mut rss_samples: Vec<u64> = Vec::new();
    let window_end = start + warmup + measure;
    while Instant::now() < window_end {
        if let Ok((_, gauges)) = scrape(address)
            && let Some(value) = gauges.get("knotrel_graph_jobs_outstanding{}")
        {
            outstanding.push(*value);
        }
        if prelude.is_some()
            && let Some(rss) = pid.and_then(rss_kib)
        {
            rss_samples.push(rss);
        }
        thread::sleep(Duration::from_millis(100));
    }
    // Revision 5: thread count and a last RSS sample right after the window.
    let threads_after_window = prelude.and(pid).and_then(thread_count);
    if prelude.is_some()
        && let Some(rss) = pid.and_then(rss_kib)
    {
        rss_samples.push(rss);
    }
    let mut latencies = Vec::new();
    let mut per_client = Vec::new();
    let mut statuses: BTreeMap<String, u64> = BTreeMap::new();
    let mut errors = 0;
    let mut operations = 0;
    let mut item_errors: BTreeMap<String, u64> = BTreeMap::new();
    let mut noop_mutations = 0u64;
    let (mut prelude_ok, mut prelude_errors, mut prelude_refused) = (0u64, 0u64, 0u64);
    let mut prelude_latencies: Vec<u64> = Vec::new();
    let (mut hint_invalid, mut unexpected) = (0u64, 0u64);
    let mut hint_owners: BTreeMap<String, u64> = BTreeMap::new();
    for handle in handles {
        let result = handle.join().map_err(|_| "client thread panicked")??;
        let client_latencies: Vec<u64> =
            serde_json::from_value(result["latencies"].clone()).map_err(|e| e.to_string())?;
        per_client.push(client_latencies.len() as f64);
        latencies.extend(client_latencies);
        for (status, count) in result["statuses"].as_object().into_iter().flatten() {
            *statuses.entry(status.clone()).or_default() += count.as_u64().unwrap_or(0);
        }
        errors += result["errors"].as_u64().unwrap_or(0);
        operations += result["operations"].as_u64().unwrap_or(0);
        for (code, count) in result["item_errors"].as_object().into_iter().flatten() {
            *item_errors.entry(code.clone()).or_default() += count.as_u64().unwrap_or(0);
        }
        noop_mutations += result["noop_mutations"].as_u64().unwrap_or(0);
        hint_invalid += result["hint_invalid"].as_u64().unwrap_or(0);
        unexpected += result["unexpected"].as_u64().unwrap_or(0);
        for (node, count) in result["hint_owners"].as_object().into_iter().flatten() {
            *hint_owners.entry(node.clone()).or_default() += count.as_u64().unwrap_or(0);
        }
        if let Some(ok) = result["prelude_ok"].as_bool() {
            prelude_latencies.push(result["prelude_ns"].as_u64().unwrap_or(0));
            prelude_refused += result["prelude_refused_503"].as_u64().unwrap_or(0);
            if ok {
                prelude_ok += 1;
            } else {
                prelude_errors += 1;
            }
        }
    }
    // A wrong prelude answer or a failed prelude request is an error.
    errors += prelude_errors;
    let scrape_start = Instant::now();
    let (hist_after, _) = scrape_window(address)?;
    let scrape_ns = scrape_start.elapsed().as_nanos() as u64;
    stop.store(true, Ordering::Relaxed);
    let background_summary = match background_handle {
        Some(handle) => {
            let (state, summary) = handle.join().map_err(|_| "background thread panicked")?;
            *feeder = Some(state);
            summary
        }
        None => Value::Null,
    };
    latencies.sort_unstable();
    let seconds = measure.as_secs_f64();
    let sum: f64 = per_client.iter().sum();
    let squares: f64 = per_client.iter().map(|x| x * x).sum();
    let jain = if squares > 0.0 {
        sum * sum / (per_client.len() as f64 * squares)
    } else {
        0.0
    };
    let min_max = match (
        per_client.iter().cloned().fold(f64::INFINITY, f64::min),
        per_client.iter().cloned().fold(0.0, f64::max),
    ) {
        (min, max) if max > 0.0 => min / max,
        _ => 0.0,
    };
    outstanding.sort_by(f64::total_cmp);
    let mut record = json!({
        "kind": "config", "config": config,
        "completed": latencies.len(), "operations": operations,
        "requests_per_s": latencies.len() as f64 / seconds,
        "operations_per_s": operations as f64 / seconds,
        "offered_requests_per_s": open_rate,
        "latency_ns": {"p50": percentile(&latencies, 0.5), "p90": percentile(&latencies, 0.9),
                        "p99": percentile(&latencies, 0.99), "p999": percentile(&latencies, 0.999),
                        "max": latencies.last().copied().unwrap_or(0),
                        "mean": if latencies.is_empty() { 0.0 } else { latencies.iter().sum::<u64>() as f64 / latencies.len() as f64 }},
        "statuses": statuses, "errors": errors,
        "item_errors": item_errors, "noop_mutations": noop_mutations,
        "fairness": {"jain": jain, "min_over_max": min_max},
        "outstanding_jobs": {"samples": outstanding.len(),
                             "median": outstanding.get(outstanding.len() / 2).copied(),
                             "max": outstanding.last().copied()},
        "server_phases": histogram_delta(&hist_before, &hist_after),
        "background": background_summary,
        "server_rss_kib": pid.and_then(rss_kib),
    });
    if REVISION7.get().is_some() {
        // One `/metrics` scrape right after the window (client time), and the
        // audit lines written so far; `audit_seen` for an arm check.
        record["metrics_scrape_ns"] = json!(scrape_ns);
        if let Some(log) = SERVER_LOG.get() {
            let lines = audit_lines(log);
            record["audit_lines"] = json!(lines);
            record["audit_seen"] = json!(lines > 0);
        }
        record["graph_target"] = json!(if TARGET.get().is_some() {
            "created"
        } else {
            "default"
        });
    }
    if EXTERNAL.get().is_some() {
        record["metrics_scraped"] = json!(!hist_after.is_empty());
    }
    if let Some(expect) = EXPECT.get() {
        record["expect"] = json!({"status": expect.status, "expected": latencies.len(),
            "unexpected": unexpected, "hint_invalid": hint_invalid, "hint_owners": hint_owners});
    }
    if let Some(prelude) = prelude {
        prelude_latencies.sort_unstable();
        let (phase_ns, rss_after_prelude) = prelude_phase.unwrap_or((0, None));
        record["prelude"] = json!(prelude.spec);
        record["prelude_queries"] = json!({"ok": prelude_ok, "errors": prelude_errors,
            "refused_503": prelude_refused,
            "latency_ns": {"p50": percentile(&prelude_latencies, 0.5),
                           "max": prelude_latencies.last().copied().unwrap_or(0)},
            "phase_ns": phase_ns});
        record["server_rss_after_prelude_kib"] = json!(rss_after_prelude);
        record["server_rss_peak_kib"] = json!(rss_samples.iter().max());
        record["server_rss_samples"] = json!(rss_samples.len());
        record["server_threads"] = json!(threads_after_window);
    }
    Ok(record)
}

fn main() {
    let mut args = BTreeMap::new();
    let mut items = std::env::args().skip(1);
    while let Some(flag) = items.next() {
        let key = flag.trim_start_matches("--").to_owned();
        args.insert(key, items.next().unwrap_or_default());
    }
    let get = |key: &str| {
        args.get(key)
            .cloned()
            .unwrap_or_else(|| panic!("--{key} is required"))
    };
    // Revision 8: no server binary when the probe targets an external server.
    let bin = if args.contains_key("external-url") {
        None
    } else {
        Some(get("server-bin"))
    };
    let mode = get("mode");
    let lifecycle: bool = get("lifecycle").parse().expect("--lifecycle true|false");
    let n: u64 = get("nodes").parse().expect("--nodes");
    let seed: u64 = get("seed").parse().expect("--seed");
    let engine = args
        .get("engine")
        .cloned()
        .unwrap_or_else(|| "compact-bfs".to_owned());
    assert!(
        ["compact-bfs", "ett", "hdt", "cluster-forest"].contains(&engine.as_str()),
        "--engine must be compact-bfs, ett, hdt or cluster-forest"
    );
    let configs: Vec<Value> = std::fs::read_to_string(get("configs"))
        .expect("read --configs")
        .lines()
        .filter(|line| !line.trim().is_empty())
        .map(|line| serde_json::from_str(line).expect("config line is JSON"))
        .collect();
    let prelude = args.get("prelude").map(|spec| {
        Prelude::parse(spec).unwrap_or_else(|error| {
            eprintln!("contention-probe: {error}");
            std::process::exit(2);
        })
    });
    if prelude.is_some() && mode != "standalone" {
        eprintln!("contention-probe: --prelude needs --mode standalone");
        std::process::exit(2);
    }
    // Revision 6 options (module documentation).
    let fail = |error: String| -> ! {
        eprintln!("contention-probe: {error}");
        std::process::exit(2);
    };
    let server_env = args
        .get("server-env")
        .map(|spec| ServerEnv::parse(spec).unwrap_or_else(|e| fail(e)));
    let identity = args
        .get("identity-headers")
        .map(|subject| parse_identity_subject(subject).unwrap_or_else(|e| fail(e)));
    let idle = args
        .get("idle-graphs")
        .map(|spec| parse_idle_graphs(spec).unwrap_or_else(|e| fail(e)));
    // Revision 7 options (module documentation).
    let target_mode = args.get("target-graph").cloned();
    match target_mode.as_deref() {
        None => {}
        Some("standalone") if mode == "standalone" => {}
        Some("source_managed") if mode == "source-managed" => {}
        // Revision 8: a created durable graph, loaded through batches.
        Some("durable") if mode == "standalone" => {}
        Some(other) => fail(format!(
            "--target-graph must be standalone or durable (with --mode standalone) or \
             source_managed (with --mode source-managed), got {other:?} with --mode {mode}"
        )),
    }
    if target_mode.is_some() && (idle.is_some() || prelude.is_some()) {
        fail("--target-graph cannot be combined with --idle-graphs or --prelude".into());
    }
    // A relative `--server-log` is resolved under `CONTENTION_PROBE_LOG_DIR`
    // when it is set (the campaign's evidence directory), so matrices hold no
    // machine paths.
    let server_log =
        args.get("server-log")
            .map(|name| match std::env::var_os("CONTENTION_PROBE_LOG_DIR") {
                Some(dir) if std::path::Path::new(name).is_relative() => std::path::Path::new(&dir)
                    .join(name)
                    .to_string_lossy()
                    .into_owned(),
                _ => name.clone(),
            });
    let report_memory = match args.get("report-memory").map(String::as_str) {
        None | Some("false") => false,
        Some("true") => true,
        Some(other) => fail(format!(
            "--report-memory must be true or false, got {other:?}"
        )),
    };
    if let Some(path) = &server_log {
        SERVER_LOG.set(path.clone()).expect("server log set once");
    }
    // Revision 8 options (module documentation).
    let cluster = args
        .get("cluster-etcd")
        .map(|spec| ClusterEtcd::parse(spec).unwrap_or_else(|e| fail(e)));
    let node_id_arg = args
        .get("cluster-node-id")
        .map(|id| parse_node_id("cluster-node-id", id).unwrap_or_else(|e| fail(e)));
    let data_dir_temp = match args.get("data-dir-temp").map(String::as_str) {
        None | Some("false") => false,
        Some("true") => true,
        Some(other) => fail(format!(
            "--data-dir-temp must be true or false, got {other:?}"
        )),
    };
    let external = args
        .get("external-url")
        .map(|spec| parse_external_url(spec).unwrap_or_else(|e| fail(e)));
    let target_id = args
        .get("target-graph-id")
        .map(|id| parse_graph_id(id).unwrap_or_else(|e| fail(e)));
    let expect_status = args
        .get("expect-status")
        .map(|spec| parse_expect_status(spec).unwrap_or_else(|e| fail(e)));
    let expect_owner = args
        .get("expect-owner")
        .map(|id| parse_node_id("expect-owner", id).unwrap_or_else(|e| fail(e)));
    if node_id_arg.is_some() && cluster.is_none() {
        fail("--cluster-node-id needs --cluster-etcd".into());
    }
    if cluster.is_some() && target_mode.is_none() {
        fail("--cluster-etcd needs --target-graph".into());
    }
    if let Some(etcd) = &cluster {
        for file in [&etcd.ca_file, &etcd.cert_file, &etcd.key_file] {
            if !std::path::Path::new(file).is_file() {
                fail(format!("--cluster-etcd file {file} does not exist"));
            }
        }
    }
    let spawned_data_dir = cluster.is_some() || data_dir_temp;
    if target_mode.as_deref() == Some("durable") && !spawned_data_dir && external.is_none() {
        fail(
            "--target-graph durable needs a data directory: --cluster-etcd, --data-dir-temp \
             or --external-url"
                .into(),
        );
    }
    if spawned_data_dir && let Some(name) = server_env.as_ref().and_then(revision8_env_conflict) {
        fail(format!(
            "--server-env cannot set {name} with --cluster-etcd or --data-dir-temp: the probe sets it"
        ));
    }
    if external.is_some() {
        for flag in [
            "server-bin",
            "port",
            "engine",
            "server-env",
            "server-log",
            "prelude",
            "idle-graphs",
            "cluster-etcd",
            "data-dir-temp",
        ] {
            if args.contains_key(flag) {
                fail(format!("--external-url cannot be combined with --{flag}"));
            }
        }
        if mode != "standalone" {
            fail("--external-url needs --mode standalone".into());
        }
        if target_id.is_some() == target_mode.is_some() {
            fail("--external-url needs exactly one of --target-graph-id and --target-graph".into());
        }
        for config in &configs {
            let mix = config["mix"].as_str().unwrap_or_default();
            if !EXTERNAL_MIXES.contains(&mix) {
                fail(format!(
                    "--external-url allows only the mixes {EXTERNAL_MIXES:?}, got {mix:?}"
                ));
            }
            if config["background"].as_str().is_some_and(|b| b != "none") {
                fail("--external-url allows no background activity".into());
            }
        }
    } else if target_id.is_some() {
        fail("--target-graph-id needs --external-url".into());
    }
    if expect_status.is_some() && target_id.is_none() {
        fail("--expect-status needs --external-url and --target-graph-id".into());
    }
    if expect_owner.is_some() && expect_status != Some(421) {
        fail("--expect-owner needs --expect-status 421".into());
    }
    let revision8 = cluster.is_some() || data_dir_temp || external.is_some();
    if external.is_some() {
        EXTERNAL.set(()).expect("external set once");
    }
    if expect_status == Some(421) {
        EXPECT
            .set(Expect {
                status: 421,
                owner: expect_owner.clone(),
            })
            .expect("expect set once");
    }
    let revision7 = target_mode.is_some() || server_log.is_some() || report_memory || revision8;
    if revision7 {
        REVISION7.set(()).expect("revision 7 set once");
    }
    // A source-managed target graph lives on a standalone server: the feeder
    // reaches it only through its per-graph routes.
    let server_mode = if target_mode.as_deref() == Some("source_managed") {
        "standalone".to_owned()
    } else {
        mode.clone()
    };
    if idle.is_some() && mode != "standalone" {
        fail("--idle-graphs needs --mode standalone".into());
    }
    if identity.is_some() && idle.is_some() {
        // Graph resource routes take the tenant from the principal, and this
        // identity has none (403 under the authenticator).
        fail("--identity-headers cannot be combined with --idle-graphs".into());
    }
    let mut extra_env: Vec<(String, String)> = Vec::new();
    if idle.is_some() {
        extra_env.push((
            "KNOTREL_TENANT_MAX_GRAPHS".into(),
            IDLE_GRAPH_QUOTA.to_string(),
        ));
    }
    if let Some(server_env) = &server_env {
        extra_env.extend(server_env.0.iter().cloned());
    }
    if let Some(subject) = &identity {
        IDENTITY
            .set(identity_headers(subject))
            .expect("identity set once");
    }
    let revision6 = server_env.is_some() || identity.is_some() || idle.is_some();
    let port = args
        .get("port")
        .and_then(|p| p.parse().ok())
        .unwrap_or_else(free_port);
    // Revision 8: the internal listener of a cluster node, on another port.
    let internal_port = cluster.as_ref().map(|_| {
        loop {
            let candidate = free_port();
            if candidate != port {
                break candidate;
            }
        }
    });
    let node_id = node_id_arg.unwrap_or_else(|| DEFAULT_NODE_ID.to_owned());
    let chain_len = prelude.as_ref().map_or(0, |p| p.len);
    let max_nodes = n + NODE_HEADROOM + chain_len;
    let max_edges = prelude
        .as_ref()
        .map(|p| SERVER_DEFAULT_MAX_EDGES + p.len - 1);
    let mut start = json!({"kind": "start", "probe_revision": PROBE_REVISION, "server_bin": bin, "mode": mode, "engine": engine, "lifecycle": lifecycle, "nodes": n, "max_nodes": max_nodes, "seed": seed, "configs": configs.len()});
    if let Some(prelude) = &prelude {
        start["probe_revision"] = json!(5);
        start["prelude"] = json!(prelude.spec);
        start["max_edges"] = json!(max_edges);
    }
    if revision6 || revision7 {
        start["probe_revision"] = json!(if revision8 {
            8
        } else if revision7 {
            7
        } else {
            6
        });
        if let Some(server_env) = &server_env {
            start["server_env"] = server_env.to_json();
        }
        if let Some(subject) = &identity {
            start["identity_headers"] = json!(subject);
        }
        if let Some(count) = idle {
            start["idle_graphs"] = json!(count);
            start["tenant_max_graphs"] = json!(IDLE_GRAPH_QUOTA);
        }
        if revision7 {
            start["target_graph"] = json!(target_mode);
            start["server_mode"] = json!(server_mode);
            start["server_log"] = json!(server_log);
            start["report_memory"] = json!(report_memory);
        }
        if let (Some(etcd), Some(internal_port)) = (&cluster, internal_port) {
            start["cluster"] = json!({"node": node_id, "etcd_endpoints": etcd.endpoints,
                "advertise_url": format!("http://127.0.0.1:{port}"),
                "internal_listen": format!("127.0.0.1:{internal_port}")});
        }
        if spawned_data_dir {
            start["data_dir"] = json!("temp");
            start["storage_format_upgrade"] = json!(true);
        }
        if let Some(url) = &external {
            start["external_url"] = json!(format!("http://{url}"));
            start["target_graph_id"] = json!(target_id);
            start["expect_status"] = json!(expect_status.unwrap_or(200));
            start["expect_owner"] = json!(expect_owner);
        }
    }
    println!("{start}");
    // Revision 8: a fresh data directory, removed whatever the outcome.
    let data_dir = if spawned_data_dir {
        Some(TempDataDir::create().unwrap_or_else(|e| fail(e)))
    } else {
        None
    };
    if let Some(dir) = &data_dir {
        extra_env.extend(data_dir_env(&dir.path()));
    }
    if let (Some(etcd), Some(internal_port)) = (&cluster, internal_port) {
        extra_env.extend(etcd.env(&node_id, port, internal_port));
    }
    let (address, mut child) = match (&external, &bin) {
        (Some(url), _) => {
            use std::net::ToSocketAddrs;
            let resolved = url
                .to_socket_addrs()
                .ok()
                .and_then(|mut addresses| addresses.next());
            match resolved {
                Some(address) => (address, None),
                None => fail(format!("--external-url: cannot resolve {url}")),
            }
        }
        (None, Some(bin)) => match start_server(
            bin,
            port,
            &server_mode,
            lifecycle,
            max_nodes,
            &engine,
            max_edges,
            &extra_env,
            server_log.as_deref(),
        ) {
            Ok(child) => (SocketAddr::from(([127, 0, 0, 1], port)), Some(child)),
            Err(error) => {
                eprintln!("contention-probe: {error}");
                drop(data_dir);
                std::process::exit(1);
            }
        },
        (None, None) => unreachable!("--server-bin is required without --external-url"),
    };
    let pid = child.as_ref().map(Child::id);
    let edges = Arc::new(graph(n, seed));
    let outcome = (|| -> Result<(), String> {
        let mut target_record = None;
        let mut preflight = None;
        if let Some(id) = &target_id {
            // Revision 8: an existing graph on an external server.
            preflight = Some(preflight_target(address, id, EXPECT.get())?);
            TARGET.set(id.clone()).expect("target set once");
            target_record = Some((id.clone(), None));
        } else if let Some(target) = &target_mode {
            let (id, recorded) = create_target(address, target)?;
            TARGET.set(id.clone()).expect("target set once");
            target_record = Some((id, Some(recorded)));
        }
        let setup_start = Instant::now();
        let mut feeder = if target_id.is_some() {
            None
        } else {
            setup(address, &mode, n, &edges)?
        };
        let mut prelude_setup_ns = None;
        if let Some(prelude) = &prelude {
            let chain_start = Instant::now();
            load_chain(address, prelude)?;
            prelude_setup_ns = Some(chain_start.elapsed().as_nanos() as u64);
        }
        let mut idle_setup = None;
        if let Some(count) = idle {
            let idle_start = Instant::now();
            let counts = create_idle_graphs(address, count)?;
            idle_setup = Some((idle_start.elapsed().as_nanos() as u64, counts));
        }
        let mut setup_record = json!({"kind": "setup", "edges": edges.len(), "setup_ns": setup_start.elapsed().as_nanos() as u64, "server_rss_kib": pid.and_then(rss_kib)});
        if let Some(prelude) = &prelude {
            setup_record["prelude"] = json!(prelude.spec);
            setup_record["prelude_setup_ns"] = json!(prelude_setup_ns);
        }
        if let Some((idle_ns, (created, listed, verified))) = idle_setup {
            setup_record["idle_graphs_setup_ns"] = json!(idle_ns);
            setup_record["idle_graphs_created"] = json!(created);
            setup_record["idle_graphs_listed"] = json!(listed);
            setup_record["idle_graphs_verified"] = json!(verified);
        }
        if revision7 {
            setup_record["target_graph_id"] = json!(target_record.as_ref().map(|t| &t.0));
            setup_record["target_graph_mode"] = json!(target_record.as_ref().map(|t| &t.1));
            // An external server may not expose its metrics to the probe.
            setup_record["memory_budget_bytes"] = if external.is_some() {
                json!(memory_budget(address).ok().flatten())
            } else {
                json!(memory_budget(address)?)
            };
            setup_record["audit_lines"] = json!(server_log.as_deref().map(audit_lines));
        }
        if revision6 || revision7 {
            // The authentication mode the server reports (`null` when off), so
            // a matrix can check which arm ran with the authenticator.
            let mut conn = Conn::connect(address).map_err(|e| e.to_string())?;
            let (status, _, reply) = conn
                .request("GET", "/v1/info", &[], b"")
                .map_err(|e| e.to_string())?;
            if status != 200 {
                return Err(format!("GET /v1/info: {status}"));
            }
            let info: Value = serde_json::from_slice(&reply).map_err(|e| e.to_string())?;
            setup_record["server_authentication"] = info["authentication"].clone();
            if revision8 {
                // Revision 8: the node a cluster-mode server reports; the
                // probe's own one-node cluster must name its node ID.
                if cluster.is_some() && info["cluster"]["node"] != node_id.as_str() {
                    return Err(format!(
                        "GET /v1/info: cluster {} does not name node {node_id}",
                        info["cluster"]
                    ));
                }
                setup_record["server_cluster"] = info["cluster"].clone();
            }
        }
        if target_id.is_some() {
            setup_record["setup_skipped"] = json!(true);
            setup_record["target_preflight"] = json!(preflight);
        }
        println!("{setup_record}");
        for (ordinal, config) in configs.iter().enumerate() {
            let record = run_config(
                address,
                pid,
                config,
                n,
                &edges,
                &mut feeder,
                seed,
                ordinal as u64,
                prelude.as_ref(),
            )?;
            println!("{record}");
        }
        Ok(())
    })();
    if let Some(child) = child.as_mut() {
        let _ = child.kill();
        let _ = child.wait();
    }
    // The server is gone: its data directory can go too.
    drop(data_dir);
    if let Err(error) = outcome {
        eprintln!("contention-probe: {error}");
        std::process::exit(1);
    }
}

#[cfg(test)]
mod tests {
    //! Revision 3 refresh and retry against a scripted stub server.
    use super::*;
    use std::sync::Mutex;

    /// One scripted response: status, optional `etag` header.
    type Reply = (u16, Option<&'static str>);

    /// Serves `script` in order on one keep-alive connection; records each
    /// request as `"METHOD PATH if-match"`.
    fn stub(script: Vec<Reply>) -> (SocketAddr, Arc<Mutex<Vec<String>>>) {
        let listener = TcpListener::bind("127.0.0.1:0").unwrap();
        let address = listener.local_addr().unwrap();
        let seen = Arc::new(Mutex::new(Vec::new()));
        let log = Arc::clone(&seen);
        thread::spawn(move || {
            let (stream, _) = listener.accept().unwrap();
            let mut reader = BufReader::new(stream.try_clone().unwrap());
            let mut writer = stream;
            for (status, etag) in script {
                let mut line = String::new();
                if reader.read_line(&mut line).unwrap() == 0 {
                    return;
                }
                let target: Vec<&str> = line.split_whitespace().take(2).collect();
                let (mut length, mut if_match) = (0usize, String::from("-"));
                loop {
                    let mut header = String::new();
                    reader.read_line(&mut header).unwrap();
                    let header = header.trim_end().to_owned();
                    if header.is_empty() {
                        break;
                    }
                    let (name, value) = header.split_once(':').unwrap();
                    match name.to_ascii_lowercase().as_str() {
                        "content-length" => length = value.trim().parse().unwrap(),
                        "if-match" => if_match = value.trim().to_owned(),
                        _ => {}
                    }
                }
                let mut body = vec![0; length];
                reader.read_exact(&mut body).unwrap();
                log.lock()
                    .unwrap()
                    .push(format!("{} {} {if_match}", target[0], target[1]));
                let reply = if status == 201 {
                    r#"{"generation":2}"#
                } else {
                    "{}"
                };
                let etag = etag.map(|t| format!("etag: {t}\r\n")).unwrap_or_default();
                write!(
                    writer,
                    "HTTP/1.1 {status} X\r\n{etag}content-length: {}\r\n\r\n{reply}",
                    reply.len()
                )
                .unwrap();
            }
        });
        (address, seen)
    }

    fn feeder() -> Feeder {
        Feeder {
            instance: "i".into(),
            generation: 1,
            etag: "\"stale\"".into(),
            sequence: 0,
            position: "p".into(),
        }
    }

    #[test]
    fn backoff_doubles_to_160_ms() {
        let waits: Vec<u64> = (0..6)
            .map(|a| refresh_backoff(a).as_millis() as u64)
            .collect();
        assert_eq!(waits, [10, 20, 40, 80, 160, 160]);
    }

    #[test]
    fn refresh_retries_503_then_reads_the_etag() {
        let (address, seen) = stub(vec![(503, None), (503, None), (200, Some("\"live\""))]);
        let mut conn = Conn::connect(address).unwrap();
        let refresh = refresh_etag(&mut conn, address, REFRESH_BUDGET);
        assert_eq!(refresh.etag.as_deref(), Some("\"live\""));
        assert_eq!((refresh.attempts, refresh.refused_503), (3, 2));
        assert!(refresh.latency_ns >= 30_000_000, "10 + 20 ms of backoff");
        assert_eq!(seen.lock().unwrap().len(), 3);
    }

    #[test]
    fn persistent_503_exhausts_the_refresh() {
        // A generous budget, so the attempt cap binds (with instant refusals and the 1 s
        // budget, sleep overshoot can end the refresh on the deadline just before the
        // tenth attempt; both are exhaustion).
        let (address, _) = stub(vec![(503, None); REFRESH_ATTEMPTS as usize]);
        let mut conn = Conn::connect(address).unwrap();
        let refresh = refresh_etag(&mut conn, address, Duration::from_secs(5));
        assert_eq!(refresh.exhausted, Some("attempts"));
        assert_eq!(refresh.etag, None);
        assert_eq!(
            (refresh.attempts, refresh.refused_503),
            (REFRESH_ATTEMPTS, REFRESH_ATTEMPTS)
        );
        let mut imports = ImportStats::default();
        assert_eq!(imports.record(refresh), Err("refresh-exhausted-attempts"));
        assert_eq!(imports.refresh_exhausted, 1);
        assert!(imports.starved(0));
        assert_eq!(imports.summary(0)["import_starved"], Value::Bool(true));
    }

    #[test]
    fn a_412_refreshes_and_the_retry_succeeds() {
        let (address, seen) = stub(vec![
            (412, None),
            (503, None),
            (200, Some("\"live\"")),
            (201, Some("\"next\"")),
        ]);
        let mut conn = Conn::connect(address).unwrap();
        let (mut feeder, mut imports, mut kinds) =
            (feeder(), ImportStats::default(), BTreeMap::new());
        let result = import_with_refresh(
            &mut conn,
            address,
            &mut feeder,
            b"{}",
            &mut imports,
            &mut kinds,
        );
        assert!(matches!(result, Ok((201, _, _))));
        assert_eq!(
            *seen.lock().unwrap(),
            [
                "POST /v1/feeder/import \"stale\"",
                "GET /v1/stats -",
                "GET /v1/stats -",
                "POST /v1/feeder/import \"live\""
            ]
        );
        assert_eq!(
            (imports.attempted, imports.precondition_412, imports.retries),
            (1, 1, 1)
        );
        assert_eq!(
            (
                imports.stats_attempts,
                imports.stats_refused_503,
                imports.precondition_after_refresh
            ),
            (2, 1, 0)
        );
        assert!(!imports.starved(1));
        assert!(kinds.is_empty());
    }

    #[test]
    fn a_412_after_refresh_is_a_recorded_failure() {
        let (address, _) = stub(vec![(412, None), (200, Some("\"live\"")), (412, None)]);
        let mut conn = Conn::connect(address).unwrap();
        let (mut feeder, mut imports, mut kinds) =
            (feeder(), ImportStats::default(), BTreeMap::new());
        let result = import_with_refresh(
            &mut conn,
            address,
            &mut feeder,
            b"{}",
            &mut imports,
            &mut kinds,
        );
        assert!(matches!(result, Ok((412, _, _))));
        assert_eq!(
            (imports.precondition_412, imports.precondition_after_refresh),
            (2, 1)
        );
        assert!(imports.starved(0));
    }

    #[test]
    fn a_412_with_an_exhausted_refresh_is_not_retried() {
        let mut script = vec![(412, None)];
        script.extend(vec![(503, None); REFRESH_ATTEMPTS as usize]);
        let (address, seen) = stub(script);
        let mut conn = Conn::connect(address).unwrap();
        let (mut feeder, mut imports, mut kinds) =
            (feeder(), ImportStats::default(), BTreeMap::new());
        let result = import_with_refresh(
            &mut conn,
            address,
            &mut feeder,
            b"{}",
            &mut imports,
            &mut kinds,
        );
        assert!(matches!(result, Ok((412, _, _))));
        assert_eq!(imports.retries, 0);
        let exhausted = kinds
            .get("refresh-exhausted-attempts")
            .copied()
            .unwrap_or(0)
            + kinds
                .get("refresh-exhausted-deadline")
                .copied()
                .unwrap_or(0);
        assert_eq!(exhausted, 1, "{kinds:?}");
        assert_eq!(
            seen.lock()
                .unwrap()
                .iter()
                .filter(|r| r.starts_with("POST"))
                .count(),
            1
        );
        assert!(imports.starved(0));
    }

    #[test]
    fn a_non_503_status_ends_the_refresh_as_a_distinct_failure() {
        let (address, seen) = stub(vec![(500, None)]);
        let mut conn = Conn::connect(address).unwrap();
        let refresh = refresh_etag(&mut conn, address, REFRESH_BUDGET);
        assert_eq!(
            (refresh.attempts, refresh.other, refresh.etag.clone()),
            (1, 1, None)
        );
        assert_eq!(seen.lock().unwrap().len(), 1);
        let mut imports = ImportStats::default();
        assert_eq!(imports.record(refresh), Err("refresh-failed-status"));
        assert_eq!(
            (
                imports.refresh_failed_status,
                imports.refresh_exhausted,
                imports.stats_other
            ),
            (1, 0, 1)
        );
        assert!(imports.starved(0));
        let summary = imports.summary(0);
        assert_eq!(summary["refresh_failed_status"], 1);
        assert_eq!(summary["stats_other"], 1);
    }

    #[test]
    fn a_200_without_an_etag_is_a_failed_refresh() {
        let (address, _) = stub(vec![(200, None)]);
        let mut conn = Conn::connect(address).unwrap();
        let mut imports = ImportStats::default();
        assert_eq!(
            imports.record(refresh_etag(&mut conn, address, REFRESH_BUDGET)),
            Err("refresh-failed-status")
        );
        assert!(imports.starved(0));
    }

    #[test]
    fn an_io_error_reconnects_and_retries() {
        // First connection: closed without a reply. Second: 200 with a token.
        let listener = TcpListener::bind("127.0.0.1:0").unwrap();
        let address = listener.local_addr().unwrap();
        thread::spawn(move || {
            let (first, _) = listener.accept().unwrap();
            let mut line = String::new();
            BufReader::new(first.try_clone().unwrap())
                .read_line(&mut line)
                .unwrap();
            drop(first);
            let (second, _) = listener.accept().unwrap();
            let mut reader = BufReader::new(second.try_clone().unwrap());
            let mut writer = second;
            // Request line, then headers up to the blank line (a GET has no body).
            let mut header = String::new();
            reader.read_line(&mut header).unwrap();
            loop {
                header.clear();
                reader.read_line(&mut header).unwrap();
                if header.trim_end().is_empty() {
                    break;
                }
            }
            write!(
                writer,
                "HTTP/1.1 200 OK\r\netag: \"live\"\r\ncontent-length: 2\r\n\r\n{{}}"
            )
            .unwrap();
        });
        let mut conn = Conn::connect(address).unwrap();
        let refresh = refresh_etag(&mut conn, address, REFRESH_BUDGET);
        assert_eq!(refresh.etag.as_deref(), Some("\"live\""));
        assert_eq!((refresh.attempts, refresh.io_errors), (2, 1));
    }

    #[test]
    fn slow_refusals_exhaust_the_time_budget() {
        // Each 503 arrives after 300 ms: the 1 s budget ends before the attempt cap.
        let listener = TcpListener::bind("127.0.0.1:0").unwrap();
        let address = listener.local_addr().unwrap();
        thread::spawn(move || {
            let (stream, _) = listener.accept().unwrap();
            let mut reader = BufReader::new(stream.try_clone().unwrap());
            let mut writer = stream;
            loop {
                let mut header = String::new();
                if reader.read_line(&mut header).unwrap_or(0) == 0 {
                    return;
                }
                if header.trim_end().is_empty() {
                    thread::sleep(Duration::from_millis(300));
                    if write!(writer, "HTTP/1.1 503 X\r\ncontent-length: 2\r\n\r\n{{}}").is_err() {
                        return;
                    }
                }
            }
        });
        let mut conn = Conn::connect(address).unwrap();
        let refresh = refresh_etag(&mut conn, address, REFRESH_BUDGET);
        assert_eq!(
            (refresh.etag.clone(), refresh.exhausted),
            (None, Some("deadline"))
        );
        assert!(refresh.attempts < REFRESH_ATTEMPTS, "{refresh:?}");
        assert!(refresh.latency_ns < 1_400_000_000, "{refresh:?}");
        let mut imports = ImportStats::default();
        assert_eq!(imports.record(refresh), Err("refresh-exhausted-deadline"));
        assert_eq!(
            (
                imports.refresh_exhausted,
                imports.refresh_exhausted_deadline
            ),
            (1, 1)
        );
        assert!(imports.starved(0));
    }

    #[test]
    fn a_silent_server_is_bounded_by_the_budget() {
        // The server accepts and never answers: the read timeout is the remaining budget.
        let listener = TcpListener::bind("127.0.0.1:0").unwrap();
        let address = listener.local_addr().unwrap();
        thread::spawn(move || {
            let mut held = Vec::new();
            while let Ok((stream, _)) = listener.accept() {
                held.push(stream);
            }
        });
        let mut conn = Conn::connect(address).unwrap();
        let start = Instant::now();
        let refresh = refresh_etag(&mut conn, address, Duration::from_millis(300));
        assert!(start.elapsed() < Duration::from_millis(800), "{refresh:?}");
        assert_eq!(
            (refresh.etag.clone(), refresh.exhausted),
            (None, Some("deadline"))
        );
        assert!(refresh.io_errors >= 1);
    }

    #[test]
    fn a_late_reply_is_never_read_as_the_next_answer() {
        // First connection: answers /v1/stats only after the budget. Second
        // connection (the replacement): answers 201 to the next request.
        let listener = TcpListener::bind("127.0.0.1:0").unwrap();
        let address = listener.local_addr().unwrap();
        thread::spawn(move || {
            let (first, _) = listener.accept().unwrap();
            let late = thread::spawn(move || {
                let mut reader = BufReader::new(first.try_clone().unwrap());
                let mut writer = first;
                let mut line = String::new();
                loop {
                    line.clear();
                    if reader.read_line(&mut line).unwrap_or(0) == 0 || line.trim_end().is_empty() {
                        break;
                    }
                }
                thread::sleep(Duration::from_millis(500));
                let _ = write!(
                    writer,
                    "HTTP/1.1 200 OK\r\netag: \"late\"\r\ncontent-length: 2\r\n\r\n{{}}"
                );
                thread::sleep(Duration::from_millis(500));
            });
            let (second, _) = listener.accept().unwrap();
            let mut reader = BufReader::new(second.try_clone().unwrap());
            let mut writer = second;
            let mut header = String::new();
            loop {
                header.clear();
                if reader.read_line(&mut header).unwrap_or(0) == 0 || header.trim_end().is_empty() {
                    break;
                }
            }
            let mut body = [0u8; 2];
            let _ = reader.read_exact(&mut body);
            let _ = write!(
                writer,
                "HTTP/1.1 201 Created\r\ncontent-length: 2\r\n\r\n{{}}"
            );
            late.join().unwrap();
        });
        let mut conn = Conn::connect(address).unwrap();
        let refresh = refresh_etag(&mut conn, address, Duration::from_millis(150));
        assert_eq!(
            (refresh.etag.clone(), refresh.exhausted),
            (None, Some("deadline"))
        );
        let (status, _, _) = conn
            .request("POST", "/v1/feeder/import", &[], b"{}")
            .unwrap();
        assert_eq!(status, 201, "the next request read the late refresh reply");
    }

    #[test]
    fn target_routes_rewrite_only_data_and_feeder_paths() {
        assert_eq!(route_for(None, "/v1/batch"), "/v1/batch");
        assert_eq!(route_for(Some("g_x"), "/v1/batch"), "/v1/graphs/g_x/batch");
        assert_eq!(route_for(Some("g_x"), "/v1/stats"), "/v1/graphs/g_x/stats");
        assert_eq!(
            route_for(Some("g_x"), "/v1/feeder/events"),
            "/v1/graphs/g_x/feeder/events"
        );
        for path in ["/health", "/v1/info", "/metrics", "/v1/graphs"] {
            assert_eq!(route_for(Some("g_x"), path), path);
        }
    }

    #[test]
    fn audit_lines_count_only_the_audit_target() {
        let path = std::env::temp_dir().join(format!("probe-audit-{}.log", std::process::id()));
        std::fs::write(
            &path,
            "INFO knotrel::audit: outcome=allowed\nINFO knotrel_server: request\nINFO knotrel::audit: x\n",
        )
        .unwrap();
        assert_eq!(audit_lines(path.to_str().unwrap()), 2);
        std::fs::remove_file(&path).unwrap();
        assert_eq!(audit_lines(path.to_str().unwrap()), 0);
    }

    #[test]
    fn prelude_option_parses_and_rejects() {
        let prelude = Prelude::parse("long-chain:600000").unwrap();
        assert_eq!(prelude.len, 600_000);
        assert_eq!(prelude.spec, "long-chain:600000");
        assert_eq!(
            prelude.ends(),
            (1_000_000_000_000, 1_000_000_000_000 + 599_999)
        );
        for bad in ["long-chain:1", "long-chain:", "chain:5", "long-chain:x", ""] {
            assert!(Prelude::parse(bad).is_err(), "{bad}");
        }
    }

    #[test]
    fn server_env_option_parses_and_rejects() {
        let env = ServerEnv::parse("KNOTREL_AUTH=gateway-identity").unwrap();
        assert_eq!(
            env.0,
            vec![("KNOTREL_AUTH".to_owned(), "gateway-identity".to_owned())]
        );
        assert_eq!(env.to_json(), json!({"KNOTREL_AUTH": "gateway-identity"}));
        let two = ServerEnv::parse("KNOTREL_AUTH=none,KNOTREL_MAX_CONCURRENT_QUERIES=4").unwrap();
        assert_eq!(two.0.len(), 2);
        // An empty value is passed through (the server validates it).
        assert_eq!(ServerEnv::parse("KNOTREL_AUTH=").unwrap().0[0].1, "");
        for bad in [
            "",
            "KNOTREL_AUTH",
            "AUTH=none",
            "KNOTREL_=x",
            "knotrel_auth=none",
            "KNOTREL_ENGINE=ett",
            "KNOTREL_MAX_NODES=5",
            "KNOTREL_TENANT_MAX_GRAPHS=64",
            "KNOTREL_AUTH=none,KNOTREL_AUTH=gateway-identity",
            "KNOTREL_AUTH=none,",
        ] {
            assert!(ServerEnv::parse(bad).is_err(), "{bad}");
        }
    }

    #[test]
    fn identity_option_parses_and_rejects() {
        assert_eq!(parse_identity_subject("probe").unwrap(), "probe");
        assert_eq!(parse_identity_subject("a.B_1-x").unwrap(), "a.B_1-x");
        assert!(parse_identity_subject(&"s".repeat(256)).is_ok());
        for bad in ["", " probe", "pro be", "probe\r", "p:q", "é"] {
            assert!(parse_identity_subject(bad).is_err(), "{bad:?}");
        }
        assert!(parse_identity_subject(&"s".repeat(257)).is_err());
        let headers = identity_headers("probe");
        assert_eq!(headers[0], ("x-knotrel-auth-subject", "probe".to_owned()));
        assert_eq!(headers[1].0, "x-knotrel-auth-roles");
        // At most 16 roles, each a knotrel 1.3 action name, no tenant header.
        let roles: Vec<&str> = headers[1].1.split(',').collect();
        assert!(roles.len() <= 16);
        for role in &roles {
            assert!(
                [
                    "probe",
                    "metrics",
                    "read",
                    "inspect",
                    "mutate",
                    "feeder-control",
                    "feeder-data",
                    "import",
                    "graph-admin",
                    "tenant-admin"
                ]
                .contains(role),
                "{role}"
            );
        }
        assert!(!roles.contains(&"tenant-admin"));
        assert_eq!(headers.len(), 2);
    }

    #[test]
    fn idle_graphs_option_parses_and_rejects() {
        assert_eq!(parse_idle_graphs("64").unwrap(), 64);
        assert_eq!(parse_idle_graphs("0").unwrap(), 0);
        assert_eq!(
            parse_idle_graphs(&IDLE_GRAPH_QUOTA.to_string()).unwrap(),
            IDLE_GRAPH_QUOTA
        );
        for bad in ["", "64:10000", "64:0", "x", "-1", "+3", "257", " 3"] {
            assert!(parse_idle_graphs(bad).is_err(), "{bad}");
        }
    }

    /// A one-connection HTTP server answering `replies` in order (status and
    /// body); returns its address and the request lines it saw.
    fn scripted_server(replies: Vec<(u16, &'static str)>) -> (SocketAddr, Arc<Mutex<Vec<String>>>) {
        let listener = TcpListener::bind("127.0.0.1:0").unwrap();
        let address = listener.local_addr().unwrap();
        let seen = Arc::new(Mutex::new(Vec::new()));
        let log = Arc::clone(&seen);
        thread::spawn(move || {
            let (stream, _) = listener.accept().unwrap();
            let mut reader = BufReader::new(stream.try_clone().unwrap());
            let mut writer = stream;
            for (status, reply) in replies {
                let mut line = String::new();
                if reader.read_line(&mut line).unwrap() == 0 {
                    return;
                }
                log.lock().unwrap().push(line.trim_end().to_owned());
                loop {
                    let mut header = String::new();
                    reader.read_line(&mut header).unwrap();
                    if header.trim_end().is_empty() {
                        break;
                    }
                }
                write!(
                    writer,
                    "HTTP/1.1 {status} X\r\ncontent-length: {}\r\n\r\n{reply}",
                    reply.len()
                )
                .unwrap();
            }
        });
        (address, seen)
    }

    #[test]
    fn graph_listing_follows_cursors() {
        // Two pages: 2 graphs then 1, read on one keep-alive connection.
        let (address, seen) = scripted_server(vec![
            (
                200,
                r#"{"graphs":[{"id":"g_a"},{"id":"g_b"}],"next_after":"g_b"}"#,
            ),
            (200, r#"{"graphs":[{"id":"g_c"}],"next_after":null}"#),
        ]);
        let mut conn = Conn::connect(address).unwrap();
        assert_eq!(list_graphs(&mut conn).unwrap(), ["g_a", "g_b", "g_c"]);
        assert_eq!(
            *seen.lock().unwrap(),
            vec![
                "GET /v1/graphs?limit=100 HTTP/1.1",
                "GET /v1/graphs?limit=100&after=g_b HTTP/1.1"
            ]
        );
    }

    #[test]
    fn registry_check_reads_back_every_created_graph() {
        let (address, seen) = scripted_server(vec![
            (
                200,
                r#"{"graphs":[{"id":"g_b"},{"id":"g_a"}],"next_after":null}"#,
            ),
            (200, r#"{"id":"g_a","status":"active"}"#),
            (200, r#"{"id":"g_b","status":"active"}"#),
        ]);
        let mut conn = Conn::connect(address).unwrap();
        let created = ["g_a".to_owned(), "g_b".to_owned()];
        assert_eq!(verify_registry(&mut conn, &created).unwrap(), 2);
        assert_eq!(
            seen.lock().unwrap()[1..],
            ["GET /v1/graphs/g_a HTTP/1.1", "GET /v1/graphs/g_b HTTP/1.1"]
        );
    }

    #[test]
    fn registry_check_rejects_a_missing_extra_or_inactive_graph() {
        let created = ["g_a".to_owned(), "g_b".to_owned()];
        for replies in [
            // One created graph is not listed.
            vec![(200, r#"{"graphs":[{"id":"g_a"}],"next_after":null}"#)],
            // An extra graph is listed.
            vec![(
                200,
                r#"{"graphs":[{"id":"g_a"},{"id":"g_b"},{"id":"g_c"}],"next_after":null}"#,
            )],
            // A record does not read back as active.
            vec![
                (
                    200,
                    r#"{"graphs":[{"id":"g_a"},{"id":"g_b"}],"next_after":null}"#,
                ),
                (200, r#"{"id":"g_a","status":"active"}"#),
                (200, r#"{"id":"g_b","status":"loading"}"#),
            ],
            // A record is gone.
            vec![
                (
                    200,
                    r#"{"graphs":[{"id":"g_a"},{"id":"g_b"}],"next_after":null}"#,
                ),
                (404, r#"{"error":"not_found"}"#),
            ],
        ] {
            let (address, _) = scripted_server(replies);
            let mut conn = Conn::connect(address).unwrap();
            assert!(verify_registry(&mut conn, &created).is_err());
        }
    }

    #[test]
    fn prelude_chain_is_disjoint_and_linked_in_order() {
        let prelude = Prelude::parse("long-chain:3").unwrap();
        let base = CHAIN_BASE;
        assert_eq!(
            prelude.ops(),
            vec![
                format!(r#"{{"op":"add_node","node":"{base}"}}"#),
                format!(r#"{{"op":"add_node","node":"{}"}}"#, base + 1),
                format!(r#"{{"op":"add_node","node":"{}"}}"#, base + 2),
                format!(
                    r#"{{"op":"link","source":"{base}","target":"{}"}}"#,
                    base + 1
                ),
                format!(
                    r#"{{"op":"link","source":"{}","target":"{}"}}"#,
                    base + 1,
                    base + 2
                ),
            ]
        );
        assert_eq!(
            prelude.query_body(),
            format!(
                r#"{{"operations":[{{"op":"connected","source":"{base}","target":"{}"}}]}}"#,
                base + 2
            )
        );
        // Above every random-graph ID and every client-owned extra ID of a
        // 10^5 graph with up to 512 clients and 1000 configurations.
        let n = 100_000u64;
        assert!(CHAIN_BASE > n + 1_000_000 * 513 + 256 * 1000);
    }

    #[test]
    fn prelude_answer_gate() {
        let yes = br#"{"results":[{"result":"connected","connected":true}]}"#;
        let no = br#"{"results":[{"result":"connected","connected":false}]}"#;
        let error = br#"{"results":[{"result":"error","code":"node_not_found"}]}"#;
        let two = br#"{"results":[{"result":"connected","connected":true},{"result":"connected","connected":true}]}"#;
        assert!(prelude_answer_ok(200, yes));
        assert!(!prelude_answer_ok(503, yes));
        assert!(!prelude_answer_ok(200, no));
        assert!(!prelude_answer_ok(200, error));
        assert!(!prelude_answer_ok(200, two));
        assert!(!prelude_answer_ok(200, b"not json"));
    }

    #[test]
    fn setup_batches_count_error_results() {
        let ok = br#"{"results":[{"result":"changed","changed":true},{"result":"changed","changed":false}]}"#;
        let refused = br#"{"results":[{"result":"changed","changed":true},{"result":"error","code":"limit"}]}"#;
        assert_eq!(batch_error_results(ok, 2), 0);
        assert_eq!(batch_error_results(refused, 2), 1);
        assert_eq!(batch_error_results(ok, 3), 1);
        assert_eq!(batch_error_results(b"{}", 1), 1);
    }

    #[test]
    fn thread_count_sees_this_process_threads() {
        let pid = std::process::id();
        let before = thread_count(pid).expect("ps -M works");
        let barrier = Arc::new(Barrier::new(5));
        let handles: Vec<_> = (0..4)
            .map(|_| {
                let barrier = Arc::clone(&barrier);
                thread::spawn(move || {
                    barrier.wait();
                    barrier.wait();
                })
            })
            .collect();
        barrier.wait();
        let during = thread_count(pid).expect("ps -M works");
        barrier.wait();
        for handle in handles {
            handle.join().unwrap();
        }
        // Other tests run concurrently, so only a lower bound holds.
        assert!(before >= 1);
        assert!(during >= 5, "{during}");
    }

    #[test]
    fn cluster_etcd_option_parses_and_rejects() {
        let one = ClusterEtcd::parse("https://127.0.0.1:2379,/t/ca.pem,/t/c.pem,/t/k.pem").unwrap();
        assert_eq!(one.endpoints, vec!["https://127.0.0.1:2379".to_owned()]);
        assert_eq!(
            (
                one.ca_file.as_str(),
                one.cert_file.as_str(),
                one.key_file.as_str()
            ),
            ("/t/ca.pem", "/t/c.pem", "/t/k.pem")
        );
        let three = ClusterEtcd::parse(
            "https://127.0.0.1:23791,https://127.0.0.1:23792,https://127.0.0.1:23793,ca,c,k",
        )
        .unwrap();
        assert_eq!(three.endpoints.len(), 3);
        assert_eq!(three.key_file, "k");
        let seventeen = format!(
            "{},ca,c,k",
            (0..17)
                .map(|i| format!("https://e{i}:2379"))
                .collect::<Vec<_>>()
                .join(",")
        );
        for bad in [
            "",
            "ca,c,k",
            "https://e:2379,ca,c",
            "http://e:2379,ca,c,k",
            "e:2379,ca,c,k",
            "https://,ca,c,k",
            "https://e:2379,,c,k",
            "https://e:2379,https://e:2379,ca,c,k",
            seventeen.as_str(),
        ] {
            assert!(ClusterEtcd::parse(bad).is_err(), "{bad}");
        }
    }

    #[test]
    fn cluster_env_sets_every_required_setting() {
        let etcd = ClusterEtcd::parse("https://a:1,https://b:2,ca,c,k").unwrap();
        let env: BTreeMap<String, String> = etcd.env("probe-n1", 8080, 7000).into_iter().collect();
        let expected: BTreeMap<String, String> = [
            ("KNOTREL_CLUSTER", "true"),
            ("KNOTREL_CLUSTER_NODE_ID", "probe-n1"),
            ("KNOTREL_CLUSTER_ADVERTISE_URL", "http://127.0.0.1:8080"),
            ("KNOTREL_CLUSTER_INTERNAL_LISTEN", "127.0.0.1:7000"),
            ("KNOTREL_CLUSTER_ETCD_ENDPOINTS", "https://a:1,https://b:2"),
            ("KNOTREL_CLUSTER_ETCD_CA_FILE", "ca"),
            ("KNOTREL_CLUSTER_ETCD_CERT_FILE", "c"),
            ("KNOTREL_CLUSTER_ETCD_KEY_FILE", "k"),
        ]
        .into_iter()
        .map(|(k, v)| (k.to_owned(), v.to_owned()))
        .collect();
        assert_eq!(env, expected);
        let data = data_dir_env("/tmp/d");
        assert_eq!(
            data[0],
            ("KNOTREL_DATA_DIR".to_owned(), "/tmp/d".to_owned())
        );
        assert_eq!(
            data[1],
            (
                "KNOTREL_STORAGE_FORMAT_UPGRADE".to_owned(),
                "true".to_owned()
            )
        );
        // Every setting the probe sets is refused in --server-env with the option.
        for (name, _) in env.iter().chain(data.iter().map(|(k, v)| (k, v))) {
            assert!(REVISION8_OWNED_SETTINGS.contains(&name.as_str()), "{name}");
            assert!(name.starts_with("KNOTREL_"));
        }
    }

    #[test]
    fn revision8_server_env_conflicts() {
        let cutover = ServerEnv::parse("KNOTREL_CLUSTER_CUTOVER_TIMEOUT_MS=5000").unwrap();
        assert_eq!(revision8_env_conflict(&cutover), None);
        let data = ServerEnv::parse("KNOTREL_AUTH=none,KNOTREL_DATA_DIR=/x").unwrap();
        assert_eq!(revision8_env_conflict(&data), Some("KNOTREL_DATA_DIR"));
        // Revision 7 behaviour: without revision 8 options the name is allowed.
        assert!(ServerEnv::parse("KNOTREL_DATA_DIR=/x").is_ok());
    }

    #[test]
    fn node_id_option_parses_and_rejects() {
        assert_eq!(parse_node_id("x", "probe-n1").unwrap(), "probe-n1");
        assert_eq!(parse_node_id("x", "a.B_9").unwrap(), "a.B_9");
        assert!(parse_node_id("x", &"n".repeat(64)).is_ok());
        for bad in ["", "n 1", "n/1", "é", "n:1"] {
            assert!(parse_node_id("x", bad).is_err(), "{bad:?}");
        }
        assert!(parse_node_id("x", &"n".repeat(65)).is_err());
        assert!(parse_node_id(DEFAULT_NODE_ID, DEFAULT_NODE_ID).is_ok());
    }

    #[test]
    fn external_url_option_parses_and_rejects() {
        assert_eq!(
            parse_external_url("http://127.0.0.1:18081").unwrap(),
            "127.0.0.1:18081"
        );
        assert_eq!(
            parse_external_url("http://localhost:8080/").unwrap(),
            "localhost:8080"
        );
        for bad in [
            "",
            "127.0.0.1:8080",
            "https://127.0.0.1:8080",
            "http://127.0.0.1",
            "http://127.0.0.1:",
            "http://127.0.0.1:0",
            "http://127.0.0.1:65536",
            "http://127.0.0.1:80/v1",
            "http://u@h:80",
            "http://:80",
        ] {
            assert!(parse_external_url(bad).is_err(), "{bad}");
        }
    }

    #[test]
    fn graph_id_and_expect_status_parse_and_reject() {
        let id = "g_0b9f3c52-7a41-4e8d-9c6f-2d1e5a7b8c90";
        assert_eq!(parse_graph_id(id).unwrap(), id);
        for bad in ["", "g/x", "g x", "g?x", "../x"] {
            assert!(parse_graph_id(bad).is_err(), "{bad}");
        }
        assert!(parse_graph_id(&"g".repeat(129)).is_err());
        assert_eq!(parse_expect_status("421").unwrap(), 421);
        assert_eq!(parse_expect_status("200").unwrap(), 200);
        for bad in ["", "503", "421 ", "x"] {
            assert!(parse_expect_status(bad).is_err(), "{bad}");
        }
        for mix in EXTERNAL_MIXES {
            assert_ne!(mix, "lifecycle50");
        }
    }

    const HINT: &str = r#"{"result":"error","code":"graph_not_owned","message":"m","owner":{"node":"n1","url":"http://127.0.0.1:1","epoch":"7"}}"#;

    #[test]
    fn owner_hints_are_validated() {
        assert_eq!(
            owner_hint(HINT.as_bytes()).unwrap(),
            OwnerHint {
                node: "n1".into(),
                url: "http://127.0.0.1:1".into(),
                epoch: "7".into()
            }
        );
        for bad in [
            "",
            "{}",
            r#"{"code":"graph_moving","owner":{"node":"n1","url":"u","epoch":"7"}}"#,
            r#"{"code":"graph_not_owned"}"#,
            r#"{"code":"graph_not_owned","owner":{"url":"u","epoch":"7"}}"#,
            r#"{"code":"graph_not_owned","owner":{"node":"n1","epoch":"7"}}"#,
            r#"{"code":"graph_not_owned","owner":{"node":"n1","url":"u"}}"#,
            r#"{"code":"graph_not_owned","owner":{"node":"","url":"u","epoch":"7"}}"#,
            r#"{"code":"graph_not_owned","owner":{"node":"n1","url":"u","epoch":7}}"#,
            r#"{"code":"graph_not_owned","owner":{"node":"n1","url":"u","epoch":"x7"}}"#,
        ] {
            assert!(owner_hint(bad.as_bytes()).is_err(), "{bad}");
        }
    }

    #[test]
    fn expected_answers_are_classified() {
        let any = Expect {
            status: 421,
            owner: None,
        };
        assert_eq!(
            any.classify(421, HINT.as_bytes()),
            Answer::Expected("n1".into())
        );
        assert_eq!(any.classify(421, b"{}"), Answer::HintInvalid);
        assert_eq!(any.classify(200, br#"{"results":[]}"#), Answer::Unexpected);
        assert_eq!(any.classify(503, HINT.as_bytes()), Answer::Unexpected);
        let n1 = Expect {
            status: 421,
            owner: Some("n1".into()),
        };
        assert_eq!(
            n1.classify(421, HINT.as_bytes()),
            Answer::Expected("n1".into())
        );
        let n3 = Expect {
            status: 421,
            owner: Some("n3".into()),
        };
        assert_eq!(n3.classify(421, HINT.as_bytes()), Answer::HintInvalid);
    }

    #[test]
    fn preflight_checks_the_expected_answer() {
        let expect = Expect {
            status: 421,
            owner: Some("n1".into()),
        };
        let (address, seen) = scripted_server(vec![(421, HINT)]);
        let record = preflight_target(address, "g_x", Some(&expect)).unwrap();
        assert_eq!(record["status"], 421);
        assert_eq!(record["owner"]["node"], "n1");
        assert_eq!(record["owner"]["epoch"], "7");
        assert_eq!(seen.lock().unwrap()[0], "GET /v1/graphs/g_x/stats HTTP/1.1");
        // A 200 when a 421 is expected, and a 200 without the graph header.
        let (address, _) = scripted_server(vec![(200, "{}")]);
        assert!(preflight_target(address, "g_x", Some(&expect)).is_err());
        let (address, _) = scripted_server(vec![(200, "{}")]);
        assert!(preflight_target(address, "g_x", None).is_err());
        let (address, _) = scripted_server(vec![(421, HINT)]);
        assert!(preflight_target(address, "g_x", None).is_err());
    }

    #[test]
    fn temp_data_dir_is_fresh_and_removed() {
        let dir = TempDataDir::create().unwrap();
        let path = dir.0.clone();
        assert!(path.is_dir());
        assert_eq!(std::fs::read_dir(&path).unwrap().count(), 0);
        std::fs::write(path.join("f"), "x").unwrap();
        drop(dir);
        assert!(!path.exists());
    }

    #[test]
    fn budget_and_cap_are_consistent() {
        let backoff_before_last: Duration = (0..REFRESH_ATTEMPTS - 1).map(refresh_backoff).sum();
        assert_eq!(backoff_before_last, Duration::from_millis(950));
        assert!(backoff_before_last < REFRESH_BUDGET);
    }

    #[test]
    fn fewer_completed_than_attempted_is_starved() {
        let imports = ImportStats {
            attempted: 5,
            ..ImportStats::default()
        };
        assert!(imports.starved(4));
        assert!(!imports.starved(5));
    }
}
