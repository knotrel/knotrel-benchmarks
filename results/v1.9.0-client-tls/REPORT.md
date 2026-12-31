# v1.9.0 client TLS cost: report

**TLS costs little on a connection that is kept, and much more on each new one.** On this machine it
added about 0.01 to 0.05 ms to the median of a small request on a kept connection, and 1 to 2 ms to a
request that opens its own connection. **Clients should keep their connections.**

The measurement is descriptive: there was no limit to pass. Measured on 2026-12-31 on knotrel
`575fe74366a539cbe910d84ab6036f23afbc32ae`, for
[knotrel#416](https://github.com/knotrel/knotrel/issues/416). Plan: [PLAN.md](PLAN.md), frozen before
the first run, with one [amendment](PLAN.md#6-amendment-1-2026-12-31-disturbed-runs-are-repeated)
made while the runs went on and before any result was read.

## Read this first

- Server and load generator ran on **one Apple M3 Mac** (8 cores, 16 GB, macOS 26.5.2), over loopback.
  On a real network a new TLS connection also needs at least one more round trip than a plain one.
- **The latency of a new connection includes the client's own work**, which here is more than half of
  the computing ([below](#why-a-new-connection-costs-less-at-a-higher-rate)).
- Nothing was measured on Linux. TLS 1.3 with an ECDSA P-256 certificate only; no client certificates.

## Results

Medians of 10 runs. "Added" is the median of the differences from plain HTTP within a repetition, with
its 95 % interval.

**Median latency**

| Case | Plain, ms | TLS, ms | Added by TLS, ms |
| --- | ---: | ---: | ---: |
| kept connection, 1,000 small requests/s | 0.243 | 0.261 | 0.011 [0.008, 0.020] |
| kept connection, 8,000 small requests/s | 0.544 | 0.590 | 0.046 [0.034, 0.055] |
| kept connection, 100 large requests/s | 0.998 | 1.145 | 0.149 [0.123, 0.210] |
| new connection, 200/s, full handshake | 0.546 | 2.49 | 1.89 [1.74, 2.10] |
| new connection, 200/s, resumed session | 0.546 | 2.53 | 1.96 [1.81, 1.98] |
| new connection, 400/s, full handshake | 0.554 | 1.51 | 0.98 [0.85, 1.01] |
| new connection, 400/s, resumed session | 0.554 | 1.50 | 0.98 [0.85, 1.03] |

**CPU time of the server for each request**

| Case | Plain, ms | TLS, ms | Added by TLS, ms |
| --- | ---: | ---: | ---: |
| kept connection, 1,000 small requests/s | 0.175 | 0.187 | 0.009 [0.003, 0.012] |
| kept connection, 8,000 small requests/s | 0.118 | 0.123 | 0.004 [0.001, 0.007] |
| kept connection, 100 large requests/s | 0.895 | 1.000 | 0.117 [0.088, 0.137] |
| new connection, 200/s, full handshake | 0.311 | 1.14 | 0.80 [0.74, 0.86] |
| new connection, 200/s, resumed session | 0.311 | 1.22 | 0.87 [0.83, 0.92] |
| new connection, 400/s, full handshake | 0.315 | 0.66 | 0.36 [0.30, 0.38] |
| new connection, 400/s, resumed session | 0.315 | 0.69 | 0.39 [0.33, 0.42] |

A small request holds 8 `connected` queries. A large one holds 1,000: about 50 kB sent and 40 kB
received.

**99th percentile.** At 1,000 small requests/s on kept connections there is no measurable difference:
0.025 ms [−0.052, 0.069]. TLS added 0.11 ms [0.03, 0.39] at 8,000/s and 0.14 ms [0.07, 0.30] with large
requests. With new connections it added 1.7 to 1.8 ms at 200/s and 0.5 to 0.6 ms at 400/s. All values
are in [analysis/tables.md](analysis/tables.md).

**Resuming a session did not help here.** It cost the server about as much as a full handshake, or
slightly more. Resumption also makes a new key exchange, and signing with an ECDSA P-256 key is cheap.
With an RSA certificate, not measured, the result could differ.

## Why a new connection costs less at a higher rate

The cost added at 400 connections per second is about half of that at 200. The reason is the machine:
at a low load macOS runs the cores slower, and the same work takes more time.

The medians with TLS were also almost the same in every run, so we checked that nothing was simply
waiting. If a request only computes, its latency must equal the CPU time of server and generator
together. One run of 6 s for each rate, full handshakes, done after the measurement:

| Connections/s | Median latency, µs | Server CPU, µs | Generator CPU, µs | Sum, µs |
| ---: | ---: | ---: | ---: | ---: |
| 100 | 4328 | 2053 | 2336 | 4389 |
| 200 | 2438 | 1137 | 1317 | 2454 |
| 300 | 2155 | 993 | 1141 | 2133 |
| 400 | 1508 | 663 | 770 | 1433 |
| 500 | 1695 | 763 | 860 | 1623 |
| 650 | 1370 | 594 | 688 | 1282 |

They agree within 7 % at every rate: the time is spent computing. The load generator, which is the TLS
client, uses slightly more than half of it. So the added latency is not the server's alone; the second
table above is. **Do not carry these milliseconds over to another machine**: only the direction, and the
gap between kept and new connections, can be expected there.

## Validity

- 120 of 120 runs ended at the first attempt, with no wrong answer. In every run the connections were
  opened and resumed as its case asks.
- The generator was never late beyond the limit: at most 2.8 ms at the 99th percentile, limit 5 ms. All
  10 pairs of every case count.
- **14 of 120 runs were repeated** because of the amendment. Services of macOS (`duetexpertd`, `triald`,
  `networkserviceproxy`) had used more than half a core during runs of 5 groups: `kept-1000` repetition
  7, `new-200` and `new-400` repetitions 6 and 7. No repeated run was disturbed.
- **Without the repetitions the conclusions are the same.** The largest change is in `new-200` with a
  full handshake: 2.02 ms added to the median instead of 1.89. One interval changes its reading: the
  server CPU added at 1,000 requests/s on kept connections would have included zero, 0.009 ms
  [−0.000, 0.012]. The first runs alone are in [analysis/tables-first.md](analysis/tables-first.md).

## Check these numbers

- [analysis/runs.jsonl.gz](analysis/runs.jsonl.gz): the 120 runs used, each with its seed;
  [analysis/runs-first.jsonl.gz](analysis/runs-first.jsonl.gz): the 120 first runs. Unpack either as
  `runs.jsonl` in an empty directory inside this checkout, copy [analysis/inputs.json](analysis/inputs.json) there, then
  `python3 scripts/analyze_v190t.py DIRECTORY` prints the tables.
- [analysis/results.json](analysis/results.json): the same values for programs.
- Section 5 of the [plan](PLAN.md): the commands to measure again. `scripts/repeat_v190t.py` finds the
  disturbed runs, and `scripts/rates_v190t.py` makes the table of the rates.
- [analysis/SHA256SUMS](analysis/SHA256SUMS): digests of the evidence kept on the measurement host. The
  record of the host's processes is not published, because it lists the programs of a personal computer.
