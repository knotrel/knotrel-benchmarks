# v1.2.0 qualification, attempt 4 supplement: report (knotrel#182)

**Outcome: the supplement is complete and conforming. All 12 K2 items and all 23 deciding B4
cells are PASS on 96c0689 against v1.1.0. With attempt 4, 96c0689 now has a class for every
deciding item: no REGRESSION, one FAIL (Q3 with K=4 at C=16, unchanged) and the items without
a PASS listed below. The release decision stays with #182.**

- **K2, six cells, 12 items: all PASS.**
  - `K2-d4-1000000/update_ns`, one of attempt 3's seven REGRESSION items, is PASS with
    [+4.1, +5.8] % against the 10 % margin. On 24c2602 it was [+12.7, +13.4] %.
  - Every `update_ns` interval lies within [−0.3, +6.2] %.
  - Queries are 97–99.8 % faster than v1.1.0.
- **B4, 38 cells, of which 23 are deciding: all 23 deciding cells PASS.**
  - `B4-http-metrics-ops-compact-bfs-sparse-10000` (§15.4) is PASS, [+0.97, +4.49] %
    against 6 %. FU-B4 is therefore not needed.
  - `B4-http-ops-atomic-compact-bfs-hub-10000` is PASS, [−4.18, −2.88] % against 25 %. Its
    gate check and its negative control hold in all 14 records.
  - The descriptive cells repeat v1.0.0's two disclosures with similar numbers (section
    "B4"). The four unqualified hub cells were measured without a verdict, as §7 states.
- **Conformance:**
  - the run had no swap activity;
  - it ran on AC power, with no thermal warning;
  - all 17 binary hashes verified;
  - the correctness smoke passed;
  - the B4 analyzer accepted the provenance (`probes_rev` `ce9cf8b2`, knotrel `96c0689`).
- No tag and no publication follow from this report.

## Run

| | |
|---|---|
| Candidate | knotrel 96c0689 |
| Reference | v1.1.0 (57c35e8) |
| Protocol | `PROTOCOL.md` (#83, tooling 5cf2f212) |
| Freeze | `FREEZE.json`, commit adf6c7f4 (#84): seven cells, cap 3.0 h, at least 8 GB free at start |
| Campaign | `evidence/v1.2.0-qualification-attempt4-96c0689-ce9cf8b`: attempt 4's campaign, frozen binaries, nothing rebuilt |
| Binaries | 17, `shasum -a 256 -c` all OK (`analysis/binaries-check.txt`); list SHA-256 `82119835…6b68` |
| Session | 2 (`--supplement`), 2026-11-29 08:05–09:59 UTC (1 h 54 min against the 3.0 h cap), end cause "all steps ran" |
| Order | session 1's order seed and schedule, restricted to the seven cells: smoke, B4, K2 |
| Disk | 64 GiB free at start and at the end; the 2 GB floor was not approached |
| Host | swap delta 0 / 0 (`analysis/swap-activity.json`); AC power; no thermal or performance warning recorded |

Load averages at the snapshots were in the range that session 1 recorded. They are a
description, not a stop condition.

## K2: core queries at scale (§4.2, 10 %)

24 pairs plus 2 warm-up pairs per cell, interval `[r(7), r(18)]`, the attempt-4 margins and
measurement limit. The analysis takes the seven cells from the supplement and keeps session
1's classes for every other cell (`analyze_cf5.py --run session1 --run supplement`).

| Cell | Metric | v1.1.0 median | 96c0689 median | Median change | Interval | Class |
|---|---|---|---|---|---|---|
| `K2-d4-10000` | `query_ns` | 370.0 ms | 10.1 ms | −97.3 % | [−97.3, −97.3] % | PASS |
| `K2-d4-10000` | `update_ns` | 1.8 ms | 1.9 ms | +5.1 % | [+4.2, +6.2] % | PASS |
| `K2-d4-100000` | `query_ns` | 3892.1 ms | 32.7 ms | −99.2 % | [−99.2, −99.2] % | PASS |
| `K2-d4-100000` | `update_ns` | 20.7 ms | 20.8 ms | +0.4 % | [−0.3, +1.3] % | PASS |
| `K2-d4-1000000` | `query_ns` | 95569.7 ms | 293.1 ms | −99.7 % | [−99.7, −99.7] % | PASS |
| `K2-d4-1000000` | `update_ns` | 616.3 ms | 647.5 ms | +5.0 % | [+4.1, +5.8] % | PASS |
| `K2-d16-10000` | `query_ns` | 442.2 ms | 9.3 ms | −97.9 % | [−97.9, −97.9] % | PASS |
| `K2-d16-10000` | `update_ns` | 8.4 ms | 8.9 ms | +5.7 % | [+5.2, +6.0] % | PASS |
| `K2-d16-100000` | `query_ns` | 4752.1 ms | 35.5 ms | −99.2 % | [−99.3, −99.2] % | PASS |
| `K2-d16-100000` | `update_ns` | 108.6 ms | 111.8 ms | +4.0 % | [+2.7, +4.4] % | PASS |
| `K2-d16-1000000` | `query_ns` | 130781.5 ms | 315.5 ms | −99.8 % | [−99.8, −99.8] % | PASS |
| `K2-d16-1000000` | `update_ns` | 3080.4 ms | 3202.3 ms | +3.9 % | [+3.1, +4.1] % | PASS |

The updates still cost a few percent more than v1.1.0, and every upper bound is within the
10 % margin.

## B4: lifecycle cost on the candidate (§4.2, §6.2)

The frozen collector ran: `final` profile, order seed 182400, `compact-bfs`, equivalent and
atomic references, 38 cells, about 105 s. `analyze_lifecycle_qualification.py` accepted the
run with every expectation of the protocol, including `--expect-probes-rev ce9cf8b2…` and
`--expect-knotrel-rev 96c0689…`. Timing counts: 36 PASS, 1 REGRESSION, 1 INCONCLUSIVE.
The roles come from the matrix, through `summarize_v120q.py`.

| Role | Cells | Outcome |
|---|---|---|
| Deciding | 23 | **23 PASS** |
| Descriptive | 11 | 9 PASS, 1 REGRESSION, 1 INCONCLUSIVE (below) |
| Unqualified hub 10k `ops`/`events` (no verdict, §7) | 4 | measured: PASS |

Two deciding cells have their own rules in the plan:
- **`metrics-ops` sparse 10k (§15.4):** PASS, median +3.36 %, [+0.97, +4.49] % against
  6 %. It was INCONCLUSIVE on 977e54d and had no class on 24c2602.
- **`ops-atomic` hub 10k (M6):** PASS, median −3.17 %, [−4.18, −2.88] % against 25 %. The
  gate check passes (`gate_check_pass`, 37 of 37 chunks gated). In each of the 14 records:
  - the gate blocks both intermediate points, with no intermediate state observed;
  - the negative control, without the gate, observes both.

  Under §6.2, the publishable wording is the one approved in
  `docs/design/hub-10k-lifecycle-reference.md`.

The two descriptive cells without a PASS carry no release verdict (§4.2). They are v1.0.0's
two B4 disclosures (v1.0.0 `DECISION.md` §5), measured again:

| Descriptive cell | 96c0689 | Tolerance | v1.0.0 (0c49b2a) |
|---|---|---|---|
| `B4-http-import-high-compact-bfs-sparse-10000` | REGRESSION, +379.5 % [+362.6, +412.2] % | 100 % (×4 window) | REGRESSION, +402 % [+393, +419] % |
| `B4-http-ops-compact-bfs-sparse-100000` | INCONCLUSIVE, +22.2 % [+18.4, +25.9] % | 25 % | INCONCLUSIVE, +19.9 % [+17.4, +25.1] % |

Both compare the lifecycle arm with its frozen, non-equivalent reference arm inside the
candidate build. Their `-equivalent-` counterparts are deciding and PASS:
- `import-high-equivalent` sparse 10k: +56.3 % against 100 %;
- `ops-equivalent` sparse 100k: −16.8 %.

The full table is in `analysis/b4-analysis.md`.

## 96c0689 with attempt 4 and the supplement

`analysis/summary.md` is the release-level summary, built with the attempt-4 V1, Q and Q-K4
analyses, the combined K analysis and this B4 analysis. No evidence is missing.

| Outcome | Deciding items |
|---|---|
| PASS | 115 (attempt 4's 80, plus 12 K2 and 23 B4) |
| FAIL | 1: `Q-K4/Q3`, C=16 48.9 % against 50 % (C=64 52.4 %, PASS) |
| INCONCLUSIVE | 4: K3 L1, L2 and L3 p50 at 1 thread; K3 L3 p99 at 1 thread |
| TIMER_LIMITED | 11: K1 ×3, K3 S2 p50 ×2, K4 ×6 |
| UNRESOLVED at n = 24 | 2: V1 `b1` and `b256`, PASS at n = 48 (FU-V1) |
| INCONCLUSIVE_DISCLOSED | 1: V1 lifecycle |
| REGRESSION | 0 |

Attempt 3's seven REGRESSION items, on 96c0689:
- three are PASS: K2 d4 10⁶ updates, and K3 S2 p99 at 1 and 16 threads;
- three are INCONCLUSIVE: K3 L1–L3 p50;
- one is TIMER_LIMITED: K1 churn-blocks 10⁵.

Attempt 2's four items without a verdict (§15.4):
- B4 `metrics-ops` is PASS;
- V1 `b64` is PASS;
- V1 `b1` and `b256` are PASS at n = 48;
- the V1 lifecycle cell is INCONCLUSIVE_DISCLOSED.

These maintainer dispositions (#182, 2026-11-29) apply as recorded:
- V1 `b1` and `b256` are accepted on their 48-pair PASS;
- V1 lifecycle is accepted with disclosure;
- Q3 with K=4 stays FAIL;
- K3 L1–L3 and the TIMER_LIMITED items keep their verdicts.

## Deviations and notes

- **None from the protocol.** No cell was repeated, no rule was changed, and no follow-up
  ran.
- **Load averages.** The final snapshot shows a load average of about 11, comparable to
  session 1's snapshots (up to 25 after the smoke and Q, and 58 after M1). The paired design
  puts such noise in both arms. The plan has no load stop condition.

## Files

`analysis/`:

| File | Contents |
|---|---|
| `cf5-analysis.json` | K analysis: session 1 plus the supplement |
| `b4-analysis.json`, `b4-analysis.md` | B4 analysis, with the full timing table |
| `summary.json`, `summary.md` | release-level summary for 96c0689 |
| `status.json`, `record.json` | the supplement session's runner status and record; the record carries the freeze record's SHA-256 |
| `swap-activity.json` | swap counters before and after the session |
| `binaries-check.txt` | `shasum -a 256 -c` output |

The raw evidence stays on the qualification host, under the campaign directory:
- `supplement/` (raw pairs, smoke, delegated B4 run, schedule);
- `host-supplement/` (snapshots, disk check, binary check).
