# v1.9.0 client TLS cost: measurement plan

**Status: approved by the maintainer and frozen on 2026-12-31**, before the first formal run. For
[knotrel#416](https://github.com/knotrel/knotrel/issues/416); the cell comes from
[ADR 0036](https://github.com/knotrel/knotrel/blob/575fe74366a539cbe910d84ab6036f23afbc32ae/docs/architecture/0036-client-listener-tls.md).

## 1. Question

What does `KNOTREL_TLS=server` add to the latency of a request and to the CPU time of the
server, for clients that keep their connection and for clients that open one for each request?

The measurement is **descriptive**: it has no limit to pass, and TLS stays off by default.

**Out of scope:** client certificates (`KNOTREL_AUTH=client-certificate`), TLS 1.2, RSA
certificates, internal mutual TLS, a gateway in front of the server, and other databases.

## 2. Cells

Every request is a `POST /v1/batch` of `connected` queries on a graph of 10,000 nodes, kept in
memory only. Such a request costs the server little, so the share of TLS is about as large as it
gets.

| Case | Connection | Queries in a request | Requests per second |
| --- | --- | ---: | ---: |
| `kept-1000` | kept | 8 | 1,000 |
| `kept-8000` | kept | 8 | 8,000 |
| `kept-large` | kept | 1,000 (about 50 kB sent and 40 kB received) | 100 |
| `new-200` | one for each request | 8 | 200 |
| `new-400` | one for each request | 8 | 400 |

Each case runs over plain HTTP and over TLS 1.3. With new connections there are two TLS arms:
`tls-full`, with a full handshake each time, and `tls-resumed`, where the client resumes an
earlier session.

**Why two rates.** At a low load macOS runs the cores slower, and every request then costs more
CPU time. In a trial, a full handshake added about 0.73 ms of server CPU at 200 connections per
second and 0.27 ms at 600. One rate alone would mislead. Rates above 400 new connections per
second are left out, so that closed connections cannot use up the ports of the host.

## 3. Method

- One run: a new server process, the graph, 2 s of warm-up, 10 s measured, stop.
- Ten repetitions. Each runs all twelve arms once, in an order drawn from the seed. The arms of
  a case send the same requests in the same repetition: 120 runs, about 30 minutes.
- Requests are sent at a fixed rate by eight workers. The latency includes the wait for a busy
  worker and, with new connections, the opening of the connection.
- Every answer is checked against the rule that built the graph, which does not depend on the
  server.
- Server CPU: user and system time of the process during the load, warm-up included, divided by
  the requests sent.
- Certificate: ECDSA P-256, signed by a CA made for the measurement.

**Result:** for each arm, the median over the runs of the median latency, the 99th percentile
and the CPU per request; for TLS, the median of the differences from plain HTTP within a
repetition. All with a 95 % bootstrap interval, 10,000 resamples of the runs.

**Rules fixed in advance**

- A run whose generator sent late (99th percentile above 5 ms) is left out with its pair. With
  fewer than 8 of 10 pairs left, the arm has no result.
- A wrong answer, or a run whose connections were not those its arm says, stops the analysis.
- A run that fails to start or to end is recorded and repeated.
- An interval of the added cost that contains zero is reported as no measurable difference.

## 4. Limits

One Apple M3 Mac with 16 GB of memory, macOS. The server and the load generator share its
cores. They talk over loopback, so the round trips that a handshake needs cost almost nothing
here: on a real network a new TLS connection takes at least one more round trip than a plain
one. Nothing is measured on Linux.

The numbers show what TLS costs on this machine, not the latency of a deployment.

## 5. Programs and commands

| What | Identity |
| --- | --- |
| Server | knotrel `575fe74366a539cbe910d84ab6036f23afbc32ae`, SHA-256 `7f3f177160e4306b2d2826d9de366774faccd85080ed1fb18a8968f4f39996a5` |
| Load generator | `tools/tls-probe` of this repository, built with its `Cargo.lock` |
| Settings and seed | [settings.json](settings.json) |

```bash
cargo +1.100.0 build --release --locked -p knotrel-server   # in the knotrel checkout
cargo +1.100.0 build --release --locked --manifest-path tools/tls-probe/Cargo.toml
python3 scripts/run_v190t.py --server knotrel-server --server-commit 575fe74366a539cbe910d84ab6036f23afbc32ae \
    --probe tools/tls-probe/target/release/tls-probe --out EVIDENCE
python3 scripts/analyze_v190t.py EVIDENCE --json results.json > tables.md
```

`EVIDENCE/inputs.json` records the settings and the digests of the programs and scripts used.

## 6. Amendment 1 (2026-12-31): disturbed runs are repeated

Asked for by the maintainer after the measurement had started. When this was written, no latency
and no CPU time of a formal run had been read. Before the start, macOS's asset service had twice
used about one core for a few seconds.

- While the runs go on, the busiest processes of the host are recorded, every 20 s at first and
  every 5 s from the moment of this amendment.
- A run is **disturbed** if a process other than the server and the load generator uses 50 % of
  a core or more in a sample taken during the run, or in the first sample after it. A run
  without samples counts as disturbed. Results play no part in this.
- After the 120 runs, every arm of a case and repetition with a disturbed run is done again,
  with the same requests. This happens at most twice; what is still disturbed is left out, and
  the rule of 8 pairs of 10 applies.
- The first runs are kept. The report gives the result with the repeated runs and says what the
  first runs alone would have given.

`scripts/repeat_v190t.py` applies the rule.
