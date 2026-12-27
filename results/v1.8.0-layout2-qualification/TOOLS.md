# v1.8.0 layout 2 qualification: tools and how to run them

This page belongs to the [qualification plan](PLAN.md) (section 9, step 2). It lists the
tools of blocks L3 to L9, what each one records, and the commands to reproduce a run.
Nothing on this page is a result. The seeds below are proposed; they are fixed by the freeze
record (plan section 9, step 4) and published with it.

## What a run needs

- The candidate's `knotrel-server` (release build of the frozen commit) and its checkout as
  `../knotrel` next to this repository: the tools start etcd with the candidate's own
  `scripts/etcd-layout2-check.sh` and its fault hooks.
- For L4, `cluster-probe` from `tools/cluster-probe`, built against the same checkout with
  `cargo build --release --locked`. Its `Cargo.lock` is resolved against the knotrel commit in
  `tools/cluster-probe/KNOTREL_COMMIT` (CI checks it); it is refreshed only when the frozen
  candidate changes what it resolves to. A build that fails with `--locked` stops: it never
  falls back to an unlocked build.
- For L6, `knotrel-server` of v1.7.0 built from source (commit `cc2883c`, `--release
  --locked`), as plan section 2 sets it. The tools' development checks before the freeze used
  the published release binary instead; the qualification does not.
- Docker with the images `gcr.io/etcd-development/etcd:v3.5.21` and `:v3.6.5` already
  present; the tools never pull. The image digest of every member is recorded in
  `etcd/images.json`.
- Python 3.12 with the standard library only.

Each tool writes one evidence directory, which must be empty: `provenance.json` (the
knotrel commit of `--knotrel-dir` and whether it has local changes, this repository's commit,
the SHA-256 of every binary the run executes, of every tool script and of cluster-probe's
`Cargo.lock` with its pinned knotrel commit, the Python version and the command line), `COMMANDS.txt` (every
command, with its variables; secret files appear by path, passwords never), `SEEDS.txt`,
`record.json`, `gates.json`, the logs of every node and etcd member, and `SHA256SUMS`.
Passwords and signing keys are generated per run under `secrets/`, kept out of the archive
and listed by SHA-256 in `secrets.sha256`. The tools remove the containers, network and
volume of their own run id, and the nodes' data directories, when they end.

Exit status: 0 every gate passed, 3 a gate failed, 4 a gate was inconclusive (L4 and L6), 1
the run could not complete for an infrastructure reason (repeated once, plan section 6), 2 a
wrong command line, 5 the tool itself raised an error (repeated like 1, recorded apart in
`status.json`).

## L3: trace replay

The test `model_traces_replay_identically` already reads its seed count from
`KNOTREL_TEST_L2_REPLAY_SEEDS`, **per class**, with a default of 3; the W2 correspondence ran
10 seeds of each of the 8 classes (80 traces). The plan's 1,000 traces are therefore
`KNOTREL_TEST_L2_REPLAY_SEEDS=125` (8 × 125). No change to knotrel is needed.

```bash
# in ../knotrel, with the members of scripts/etcd-layout2-check.sh started with KNOTREL_L2_KEEP=1
KNOTREL_TEST_L2_REPLAY_SEEDS=125 cargo test -p knotrel-cluster --locked --lib \
  etcd::layout2::tests::model_traces_replay_identically -- --ignored --nocapture
```

## L4: three nodes under load, with faults

`scripts/run_l2q_l4.py`, oracle in `scripts/l2q_oracle.py` (gates G1 to G8, and F11). One run is one
observation: one scenario, one seed, one etcd version, on a fresh cluster.

```bash
python3 scripts/run_l2q_l4.py --server-bin ../knotrel/target/release/knotrel-server \
  --cluster-probe-bin tools/cluster-probe/target/release/cluster-probe \
  --knotrel-dir ../knotrel --etcd v3.6.5 --scenario F3 --seed 1801 \
  --out ../evidence/v1.8.0-layout2-qualification/L4/v3.6.5/F3-1801
```

`--print-plan --scenario F3 --seed 1801` prints the fault schedule a seed gives, without
starting anything. The etcd faults use the hooks of the candidate's
`etcd-layout2-check.sh`; a hook that finds no leader to move, kill or pause fails, and the
run ends as an infrastructure failure (exit 1), so a fault that was not injected never
passes as tested. Before each etcd fault (a leader move, kill or pause, a partition or its
end), the run records in that fault's `cluster_before` whether the whole cluster was heard:
every member answered a linearizable read and all three named the same leader. The check
starts 6 s before the fault and does not move the schedule; it only records. A member
reconnected after a cut can stay unheard by its peers for up to about 25 s: Docker drops
their packets during the cut instead of closing the connections, and TCP retries them only
after its retransmission backoff. In F3 (amendment A4.2) every cut after the first therefore
waits until the whole cluster is heard (see below). Before the end of a cut, the cut member is not
heard, as expected; the record may then list no leader at all, because `etcdctl endpoint status` can
print nothing when one endpoint does not answer. The first fault has no record when it comes less
than 6 s into the fault phase, except in F3 and F7, where the check is made at the end of the
warm-up. Proposed seeds: **1801 and 1802** for every scenario and version (D1).
`--profile smoke` (6 graphs of 1,000 nodes, short phases) is for tool checks only; its
records say `preparatory: true` and are never analysed.

What the oracle reads, and how it decides:

- **G1**: every graph's commit position, counts and 2,000 seeded `connected` answers on its
  owner, against the batches cluster-probe acknowledged. The acknowledged batches are
  replayed in commit-position order, counting only operations that change the graph (as the
  server does), and each must end at the position its answer carried. A write whose outcome
  stayed unknown may or may not have applied: where the positions do not line up, the oracle
  tries the unknown writes there, up to 4,096 combinations per graph, and passes only when
  one complete replay matches the graph. Every acknowledged batch is in every replay, so a
  pass proves none was lost. More than 4,096 combinations is inconclusive, never a pass.
- **G2**: (a) a batch sent after another was acknowledged has a higher commit position (or
  the same one, when it changed nothing); (b) when node A acknowledges a batch sent after
  node B acknowledged one, A claimed the graph at a higher epoch in between. Claims are read
  from the nodes' own audit records (`claim`, outcome `applied`), on the same clock as the
  acknowledgments, not from the catalog polls. A claim logged up to 50 ms after A's answer
  (the node logs it right after etcd's answer) makes the gate inconclusive, never a pass.
- **G3**: per answering node, the epoch of every graph in the catalog it serves and in its
  421 hints never decreases. The poller reads with a 1 s timeout and skips a paused node, so
  one slow node does not stall it; a round that fails is recorded in `poller-errors.txt`
  and makes G2 inconclusive.
- **G4** (F6): the paused node acknowledges nothing, answered after it resumed, before it
  claims that graph again. A batch sent before the pause and answered after it is listed
  apart (it may have been applied while the lease was valid). (F8): `cluster exclude` exits
  0 and prints `excluded: complete`, the node acknowledges nothing after that, and reports
  `excluded`; the node is then stopped and its data copied to `n4`.
- **G5**: every answer of the whole load, intermediate ones included, is in the plan's
  list. `deadline after <answer>` counts as that answer. Amendment A1 (plan section 11,
  approved 2026-12-24, the default; `--g5-amendment none` judges the plan as first approved)
  also accepts `503 commit_unconfirmed`, and a call that ended with no HTTP answer
  (`transport…`, `unreachable…`) only when its last attempt went to the node the scenario
  killed, paused or excluded and the call meets that fault's window. The windows come from
  the recorded fault events (F5: kill to the restarted node's first `/health` 200; F6:
  `SIGSTOP` to `SIGCONT`; F8: start of `cluster exclude` to the end of the load segment
  that still sends to the node; F9: kill to the end of that segment). The calls are read one
  by one from the request log, whose `target` column names the node of each call's last
  attempt; both accepted classes are listed apart in `gates.json`.
  **Amendment A3 (plan section 13, approved 2026-12-25):** for F8, F9 and F11-S (`G5_OWNERLESS_SCENARIOS`) a call whose last attempt
  went to a live node (a recorded `target` other than the node taken away; none recorded
  still fails) is also accepted when it ended at the client's deadline
  (`deadline after …`, `transport:deadline`), meets the window of the node taken away, and
  that node was the graph's last owner when the call ended, from the claim records
  (`claims.json`), never from the call's error text (`in_ownerless_window`). Listed apart
  as `transport_ownerless_graph`, by fault, last target, owner and graph.
- **G6**: sampled while the load still runs after the last fault heals.
- **G7** (F8): for every graph of the excluded node, `assign-adoption` exits 0, `adopt`
  answers 200, the catalog names `n4` as owner and claim holder at a higher epoch, and the
  graph passes G1. (F9): the lost owner is killed, its lease is waited out (11.1 s), two
  `assign-adoption` runs for one graph name `n4` and `n5` at the same time, then both adopt
  at the same time: exactly one answers 200, the other 409 `adoption_not_assigned`, and the
  catalog names the winner as owner and claim holder.

### F3 and F7: availability while one member is cut (amendment A4)

**F3's schedule.** The three whole cuts are unchanged (each member for 20 s, in a seeded order,
the next one 10 s after the previous one is reconnected), and then e1 is cut off its peers only
(`partition.sh 1 peers`; its clients still reach it) for 20 s, twice: first while it leads
(`leader-move.sh 1` just before), then while it follows (`leader-move.sh` moves the leadership away
first if e1 leads). Each is followed by the same 10 s as the whole cuts. The record names the
leader when each peers-only cut began; a cut whose leader was not the one planned makes the run
INCONCLUSIVE ("faults applied").

**Waiting until etcd is heard (A4.2).** Every F3 cut after the first, and the leader move before
each peers-only cut, starts only once the whole cluster is heard (as in `cluster_before`),
checked every second. The checks are kept in the step's `heard_wait`, and the rest of the
schedule moves by the time waited. A cluster not heard within 60 s ends the run as an
infrastructure failure (exit 1). F7 cuts once and does not wait.

**F7's cut is checked just before (A4.2; how, a clarification of 2026-12-26, not separately
approved).** F7's cut comes too soon after the step before it for the check 6 s ahead (2 s
after a leader move before A5; right after a drain move is seen since A5), so the run checks
once right before the cut. That check is kept in the step's `cut_probe`, with its
start, end, duration and result, and gives the cut's `cluster_before`. Each of its two
`etcdctl` calls may take at most 2 s, so it takes at most about 4 s. A check that fails or
times out records the cut as not heard (INCONCLUSIVE for the availability gate), never as
heard. Right after the cut has started, the step's `in_progress` records what was still in
progress. It is marked `taken: after the cut's start`, with its own `t_start_ns` and
`t_end_ns` and the cut's start (`cut_start_ns`):
- `move_open`: whether the scenario's move still had a `move` in its catalog entry;
- `moving`: every graph with a `move`, so the drain's moves too;
- `drained_owns`: the graphs the drained node still owned;
- `drain`: the drained node's drain state from `GET /v1/cluster/nodes`.

The cut and every later step move by the time the check took, kept as `slip_s`. So F7 may
take up to about 4 s longer. The check never waits: whatever it finds, the cut is made.

*Clarification of 2026-12-26 (the coordinator's decision): the `in_progress` record is
taken after the cut has started, not before.* The approved A5 says the member is cut as soon
as a graph is seen moving. Reading 30 graphs for the record took about 0.5 s before the cut.
The record is bookkeeping, not part of the check, because the audit events already prove the
overlap. Taking it afterwards changes nothing in how Knotrel is judged. The runs made before
this change took the record before the cut and are kept as they are.

### F7 (amendment A5)

- **Schedule.** The move, then right after its `202` the first leader move (`during: move`),
  then the drain. The cut (`during: drain`) comes next, then its end 20 s later, the second
  leader move 10 s after the reconnection, and the drain's end 6 s after that. The seed picks
  the same graph, drained node and member as before A5.
- **When the cut starts.** After the drain's `202`, `wait_for_moving` reads the catalog every
  0.25 s, at most 30 s. It reads only the graphs the drained node owned when the wait began,
  leaving out the scenario's own graph. The cut starts once one of them has a `move`. The step
  keeps the wait in `trigger` (`seen`, `graphs`, `waited_s`, `reads`). The order is
  `cut_in_order`: the move seen, the check right before the cut (`cut_probe`), the cut, then
  the `in_progress` record (above). The cut and every later step move by the time before the
  cut (`slip_s`). If nothing is seen within 30 s, the cut is made anyway. The catalog is read
  every 0.25 s, as plan section 16 says; a move is visible there for less time than it
  lasts, so the first move or two can be missed.
- **The smoke profile usually cannot show the overlap and does not count as a check of it.**
  It has 2 graph moves within about 0.8 s, shorter than the time from seeing a move to the cut,
  and its F7 runs usually come out INCONCLUSIVE on `faults applied`. Only the full profile,
  which the windows run, checks the overlap.
- **`faults applied` (`f7_overlap`; its exact form is a clarification, not separately
  approved).** From the nodes' audit events:
  - the first leader move's hook started at or after the move's `202` and before the moved
    graph's `move_takeover`;
  - the cut's hook started at or after the drain's first `move_start` and ended before the
    drain's last `move_takeover`. A cut that begins in a gap between two drain moves counts.

  If either fails, the verdict is INCONCLUSIVE, never FAIL. The verdict also records the time
  from the cut to the drain's last move, the time a drain move was in progress while the
  member was cut off, and how many drain moves started or ended then.

**The availability gate (A4.1), `availability` in `gates.json`, F3 and F7.** Each cut of one
member (whole or peers only) is judged from the start of the cut to 11.1 s after the member is
reconnected (a lease lost because of the cut is logged within the lease TTL times 1.1, plus one
second), cut short where the next fault step (a leader move or another cut) begins, so that each
call belongs to one fault only. It fails for any of:

- a `lease_lost` audit event in a node log;
- a `/ready` answer other than 200 (the run asks every node every 0.25 s, `ready.jsonl`; no answer
  counts as not 200);
- a call of the load that got a `503 graph_owner_unavailable`, even one the probe then retried, or
  that ended with a final class other than `200`, `200 noop` or `503 graph_moving` (F7 moves a graph
  and drains a node; G5 judges those answers), unless the call is excused.

**Excused calls**, judged call by call: a call that got at most one `503 graph_owner_unavailable`
and ended, with success or, for a write, with an unknown outcome, within the limit of the cut's
start. The request log has no time for the refusal itself, only that it came before the call
ended, so the call's end is held to the limit. Excused calls are listed in the verdict with
their node, send time and wait. The limit is the sum of two options:
`--etcd-request-timeout-s` (default 5.0, the candidate's `EtcdConfig::DEFAULT_REQUEST_TIMEOUT`)
and `--availability-allowance-s` (default 1.0, a declared allowance). Both must be finite and
above zero. Both and their sum are in `record.json`, `gates.json` and the verdict, with
`conforming` false when either differs from its default; the qualification uses the defaults.
The run also records each node's etcd member(s) from its TCP connections when each cut begins
(`connections`), for the record only.

**Graph reads, recorded and not judged.** In F3 and F7 one thread per node sends
`GET /v1/graphs/{g}/stats` every 0.25 s, over the graphs in turn (the owner answers 200, the
others 421; both locate the graph through the catalog), each allowed 10 s, and writes the send
time, status and wait to `graph-reads.jsonl`. The `/ready` sampler and these reads use their own
connections.

A cut that began with a member not heard (or with no record of it) is INCONCLUSIVE for this gate,
never PASS and never FAIL: two members may then have been out, and losing a lease is correct. What
happened in it is still listed. With A4.2 only F3's first cut and F7's cut can begin so. A cut
during which a node gave no `/ready` answer at all is INCONCLUSIVE too. `cuts.json` keeps the cuts
as judged.

### F10: bulk import (amendment A1)

`--scenario F10` (plan section 11, A1.2), written against the import route as merged on
knotrel's main branch (commit `cf10a0a`, `POST /v1/graphs/{graph_id}/import`, ADR 0048). Six
more durable graphs, never written and outside the load, each receive the same graph as the
load's (the profile's node count, seed 5,000,001), one node or edge per line, sent with
chunked encoding by `scripts/l2q_import.py`:

| Step | What happens | Accepted answers | Expected state after |
| --- | --- | --- | --- |
| `import` | sent to a node that does not own the graph, then to its owner | 421 `graph_not_owned` naming the owner; then 201 with the import's counts | complete |
| `import-moving` | the owner moves the graph; once the catalog shows the move, the import goes to the owner | 503 `graph_moving` | empty |
| `import-kill`, `upload` | the owner is killed (`SIGKILL`) after a seeded fraction (20 to 80 %) of the lines, restarted after 5 s | none (the connection breaks) | empty at the first read after the restart, then sent again |
| `import-kill`, `staging` | the owner is killed after the last byte, half the staging time of the first import later, before it answers | none, or 201 | after a 201: complete; with no answer: empty or complete, sent again if empty |
| `import-kill`, `after-swap` | the owner is killed right after its 201 | 201 | complete |
| `import-excluded` | `n4` joins, creates the sixth graph, is excluded, then receives its import | any refusal (400 or above) | no node publishes it |

`import-samples.jsonl` holds the imported graphs' stats read on their owner every 100 ms;
`imports.json` records each step with its answers. The gates:

- **G8** (all or nothing), in `l2q_oracle.g8`:
  - no read shows a position other than 0 or nodes plus edges, or counts other than the
    empty or the complete graph;
  - every answer is accepted for its step, and every state after a step is the expected one;
  - the first read after a restart is empty after a cut upload, complete after a 201
    (staging or after the swap), and either after a staging kill with no answer. A 201
    followed by an empty graph is a lost import and fails, whatever a resend shows; the
    driver resends only when no 201 came;
  - the graph never goes back to empty: once a 201 or a complete read was answered, a read
    sent later at position 0 fails. Every read records its send and answer times, so two
    overlapping reads are not compared;
  - a state after a restart that could not be read, or a read without its times, is
    inconclusive, even if a later read succeeds.
- **G1**: every imported graph expected complete has the import's counts, its position, and
  the same 2,000 seeded `connected` answers as L4's graphs, on its owner.
- **G2**: every 201 counts as a write acknowledged at the import's position.
- **G5**: the kill windows of `import-kill` are counted like F5's.

A step that did not test its case (a 201 while the graph moves because the move had not
opened, a staging kill that came after the answer, an excluded node that did not own the
graph) makes the observation inconclusive (`faults applied`), never a pass; it never lowers
a G8 fail.

### F11: a node lost during a cutover (amendment A2)

`--scenario F11-S` (the source is lost) and `--scenario F11-D` (the destination is lost),
plan section 12. Seeds 1801 and 1802 per case and etcd version. One graph, chosen by the
seed, is moved from its owner to another node while a second load segment (2 clients, 20 %
reads) writes to it.

- **The kill.** `etcdctl watch` as root on `/knotrel/n/<source>/migrations/`, from the
  revision read just before the move. Each transition of the graph's record goes to
  `move-watch.jsonl` with its revision and receipt time; the transfer token is dropped
  before anything is written (`l2q_oracle.migration_view`). On the transition to `cutover`
  the watch thread sends `SIGKILL` at once (the source in F11-S, the destination in F11-D).
- **Did it land?** (`f11_landing`) The last transition before the kill is `cutover`, the
  record read 1 s after the kill is still in `cutover` (a commit already sent has applied by
  then), and no node logged the graph's `move_commit` or `move_takeover` before the kill.
  If not, the killed node is restarted and another graph is tried, at most 3 times. The
  next try starts only once the graph has no move and no `pending` move request, because a
  move that ended without a commit starts again after the restart. If that takes more than
  10 s, there is no next try (amendment A6).
  `faults applied` (`f11_applied`) is inconclusive without a landed try, or without a write
  to the graph acknowledged in the 2 s before the cutover.
- **F11-S** (`g7_source_lost`): `n4` starts on a copy of the source's data; `adopt` on `n4`
  before any assignment must answer 409; `assign-adoption <graph> n4 --yes` must exit 0 with
  `lost_owner: <source>` and `excluded: complete` after at least 10.1 s (the exclusion's
  wait); `adopt` on `n4` must answer 200; `adopt`
  on the destination must answer 409. The catalog must name `n4` as owner and claim holder
  at an epoch above the move's, with no move. No node but `n4` may take the graph after the
  kill (a takeover by the destination is a second owner), and `n4` only after the
  assignment has ended. Only the source and `n4` may answer 200 to a call of the graph,
  reads included, and `n4` only with an answer read after the assignment ended (from the
  request logs, which name the graph by its index in the segment's `--graphs` and the
  answering node by its index in `--nodes`). The adopter is judged by when its answer was
  read, since a call's start time is its first send, resends included; an answer of `n4`
  served just before the assignment's end and read just after it is not caught. No
  answered call of the graph at all is inconclusive. The source's other graphs,
  read from the catalog after the kill (amendment A6), are adopted by `n4` as in F8.
- **F11-D** (`g7_destination_lost`, amendment A3, plan section 13, approved 2026-12-25): no operator
  command; the destination is restarted 15 s after the kill, and the driver records when it
  starts the process (`t_restart_ns`). **Until the restart:** the source's applied
  `move_abort` must come within 6.2 s of the cutover event, and its first write acknowledged
  after the cutover within 6.0 s of that abort (plan A2.2), counting only a write sent after
  the cutover event or first refused with `graph_moving` (a late answer to a write admitted
  before the cutover does not count); no commit, no claim by any node, and no write
  acknowledged or call answered by the destination. **After the restart**, exactly one
  outcome passes: *kept* (the source owns and holds the graph at the move's epoch, no move,
  only the source answers) or *resumed* (one `move_start`, the source's `move_commit`, the
  destination's `move_takeover` at the move's epoch + 1, in that order and with no other
  claim; the catalog names the destination at that epoch; no answer by the destination read
  before its takeover, or at all without one; no source write sent after its commit; no
  source answer to a call first sent after the takeover, reads included). An answer or
  claim by a third node fails, and so do a second commit and a later move that ends without
  a commit; a move still open at the end is inconclusive only when the log shows the
  beginning of one correct sequence and nothing else failed, and so is no answered call
  of the graph at all, or no write acknowledged while the load had already stopped (while it
  kept writing, a fail). The verdict names the outcome.
- **G1 to G6** as in L4, over both load segments. G5's window for a killed node runs from
  the kill to its first `/health` 200 after a restart, or, for F11-S's source, to the end
  of the load segment that still sends to it. `f11.json` records every try.

## L5: a compromised node's credentials

```bash
python3 scripts/run_l2q_l5.py --server-bin ../knotrel/target/release/knotrel-server \
  --knotrel-dir ../knotrel --etcd v3.6.5 \
  --out ../evidence/v1.8.0-layout2-qualification/L5/v3.6.5
```

Attacks A1 to A6 run with `n1`'s user, password and certificate through `etcdctl` in a
member, while `n1` and `n2` serve. The gate needs `permission denied` for each, and no change
to the keys under `/knotrel/admin/` and `/knotrel/n/n2/` (digest of key, value, create and
modification revision, read as root), `n2`'s lease still listed, and no attack key left.
Residuals R1 (keeping `n2`'s lease alive) and R2 (binding a key to `n2`'s lease, then `n2`'s
lease after a graceful stop and 11 s later) are recorded, not judged. In the tools'
development checks (not evidence), R2 was refused with `permission denied` on both etcd
versions: etcd checks the write permission of every key already attached to a lease, and
`n2`'s lease holds keys under `/knotrel/n/n2/`.

The plan's own state check, `backup_digest` of `upgrade-layout status`, covers the layout-1
keys only, so on layout 2 it cannot show a change; the tool records it but judges the key
digests above.

## L6: the upgrade from layout 1 written by v1.7.0

```bash
python3 scripts/run_l2q_l6.py --v170-bin <v1.7.0>/knotrel-server \
  --server-bin ../knotrel/target/release/knotrel-server --knotrel-dir ../knotrel \
  --etcd v3.6.5 --graphs 1000 --path finalize --interrupt run-before-switch --seed 6101 \
  --out ../evidence/v1.8.0-layout2-qualification/L6/v3.6.5/finalize-1000-rbs-6101
```

The runs of the plan:

| Run | `--etcd` | `--graphs` | `--path` | `--interrupt` | `--seed` |
| --- | --- | --- | --- | --- | --- |
| uninterrupted, 1,000 | v3.6.5 | 1000 | finalize | none | |
| uninterrupted, 10,000 | v3.6.5 | 10000 | finalize | none | |
| abort | v3.6.5 | 1000 | abort | none | |
| rollback | v3.6.5 | 1000 | rollback | none | |
| kill in prepare | v3.6.5 | 1000 | finalize | prepare | 6101 |
| kill in run before the switch | v3.6.5 | 1000 | finalize | run-before-switch | 6102 |
| kill in run before the switch | v3.6.5 | 1000 | finalize | run-before-switch | 6103 |
| kill in run after the switch | v3.6.5 | 1000 | finalize | run-after-switch | 6104 |
| kill in rollback | v3.6.5 | 1000 | rollback | rollback | 6105 |
| kill in finalize | v3.6.5 | 1000 | finalize | finalize | 6106 |
| uninterrupted, 1,000 | v3.5.21 | 1000 | finalize | none | |

The seed picks how many etcd revisions after the start of `run` the command is killed (from
1 to the number of rewrite transactions the dry run implies); the other kill points stop the
command at its first write, or when the layout record appears (after the switch). Before an
interrupted command, the candidate's `restore.sh` hook snapshots etcd into a throwaway
member, where the same command then runs without interruption: the gate compares the
`status` lines of both, except `revision` and `layout_id`.

## Host lock and interrupted commands

Every driver refuses to start etcd unless the campaign's host lock is held by the driver or by
one of its parent processes, and keeps the lock's owner record with the run as
`host-lock.json`. The lock is the directory `KNOTREL_QUAL_HOST_LOCK` names (default: the
maintainer's `evidence/.qualification-host.lock`); a third party running the drivers elsewhere
sets it to a path of their own. Take it with an atomic `mkdir` and an `owner.json` whose `pid`
is the shell that then starts the driver, and release it afterwards:

```bash
export KNOTREL_QUAL_HOST_LOCK=$HOME/qualification-host.lock
mkdir "$KNOTREL_QUAL_HOST_LOCK" || { cat "$KNOTREL_QUAL_HOST_LOCK/owner.json"; exit 1; }
printf '{"campaign":"v1.8.0-layout2-qualification","what":"L5 on v3.6.5","pid":%d,"start":"%s"}\n' \
  $$ "$(date -u +%FT%TZ)" > "$KNOTREL_QUAL_HOST_LOCK/owner.json"
python3 scripts/run_l2q_l5.py --server-bin ... --knotrel-dir ... --out ...
rm "$KNOTREL_QUAL_HOST_LOCK/owner.json"; rmdir "$KNOTREL_QUAL_HOST_LOCK"
```

In L6, an `--interrupt` run stops the operator command between 2 ms slices, reads etcd while
it is stopped, and kills it at the seeded point. The command counts as interrupted only if it
ended by `SIGKILL`. A run whose command finished first, or whose kill landed on the wrong
side of the switch, is repeated, at most 3 runs, in `try-<n>/` with `tries.json` (try 1 uses
`--seed` s, try n > 1 uses s × 10 + n − 1); the verdict is the last run's. A command that
neither finishes nor reaches its point within 600 s is an infrastructure failure (exit 1).
`--kill-at last-write` kills `prepare`, `abort`, `rollback` or `finalize` once all its writes
are in etcd, counted on the restored member where the command runs uninterrupted first.
That kill is not placed by stopping the command: the command reaches each etcd member through a
TCP proxy on 127.0.0.1 (`scripts/l2q_hold.py`; TLS passes through, the certificates cover that
address). Requests always pass. Before an answer passes, the proxy reads that member's revision
over its own connection; once the revision has reached the last write, it passes no more
answers, so the command waits, alive, for an answer to a write already committed, and is
killed 0.3 s later. The kill record (`rerun after …` gate) gives the revision at the hold, the
time from hold to kill (`hold_to_kill_ms`) and the revision once the command is gone
(`no_later_write` when it is still the last write). The run counts as interrupted only with exit
by `SIGKILL` and `no_later_write`; otherwise it is repeated like any other. The two `run`
points around the layout switch are held the same way. `run` also runs uninterrupted on the
restored member first, and the revision that wrote `admin/layout` there gives the switch's
place among its writes. After the switch: held at the switch write. Before it: held at the
seeded k, at most the write just before the switch (the last copy batch). These two also need
the switch on the expected side after the kill (`admin/layout` present and stage `switched`,
or absent). The first-write points keep the stepped kill.
`--interrupt abort` (with `--path abort`) is a development option, not a plan point.

## L7: the node limit and the start settings

```bash
python3 scripts/run_l2q_l7.py --server-bin ../knotrel/target/release/knotrel-server \
  --knotrel-dir ../knotrel --out ../evidence/v1.8.0-layout2-qualification/L7/v3.6.5
```

On etcd 3.6.5 only, three clusters one after another (plan section 14): members at 128 (41
nodes provisioned with a `warning:` line exactly from the 33rd, the 42nd refused; a node started
at 41 of 41 logs the 80 % warning; refused starts with no signing key, a key not registered,
`retired` or `revoked`, with `KNOTREL_CLUSTER_ETCD_AUTH=transition` and `=none`, and with more
nodes than the node's limit), members at 256 (84 provisioned, the `warning:` line from the 68th,
the 85th refused), and one member at 64 (the node's start names that member). Each refused start
must name what the deployment guide's table says it names. The `retired` and `revoked` keys are
reached as the guide does it: a second key registered, then `retire-key` or `revoke-key --yes`,
and `list-keys` must list the old key in that state (a gate of its own). An operator tool
without these commands stops L7 as a driver error. The guide's row for a node that is not
provisioned is not checked: such a node has no etcd user, so etcd refuses it first. Needs the
candidate's `etcd-layout2-check.sh` with `KNOTREL_L2_MAX_TXN_OPS` (knotrel PR 474): the tool
checks each member's flag and stops otherwise. `gates.json` has one gate per check.

## L8: the operator guide's examples

```bash
python3 scripts/run_l2q_l8.py --server-bin ../knotrel/target/release/knotrel-server \
  --v170-bin <v1.7.0>/knotrel-server --knotrel-dir ../knotrel --etcd v3.6.5 \
  --out ../evidence/v1.8.0-layout2-qualification/L8/v3.6.5
```

Runs every `bash` example of `docs/cluster-operations.md` at the candidate (24 blocks at knotrel
d982ece, unchanged since 3702c59), as written, with `knotrel-server` resolving to the binary under test and only the
substitutions of the tool's table (`substitutions.json` records them with their values). The
guide's key ids and graph ids are replaced by the run's, so the lines that show them are compared
exactly; a comma-separated list is compared as a set. Each procedure has a fresh cluster; the
upgrade, abort and rollback procedures use L6's layout-1 setup, in `setup-<procedure>/`.

The key commands (`list-keys`, `retire-key`, `revoke-key`) run on a cluster of their own whose
`n1` signed two handovers with its first key, both taken: real moves to `n2` and `n3`. A second
key is registered and `n1` restarts on it; `list-keys` runs after the two `retire-key`
examples, whose state it shows, and the tool runs `cluster exclude n3 --yes` between the
`revoke-key` dry run and `--yes`. The upgrade procedure goes on to `finalize`: the nodes start
on layout 2 and must serve, then a new verified backup gives the digest. The procedures for
rotating a key and for an exposed key each start from three serving nodes and real moves; the
tool restarts `n1` on the new key, checks that the confirmed holder answers
`GET /v1/graphs/{graph_id}/stats`, excludes the other holder, and adopts its graph on a node
started on its data. The checks of those prose steps are judged with the commands.

`gates.json` holds each command with its exit status, output and comparison with the output the
guide shows; `record.json` lists the steps the tool did in place of the guide's prose and the
commands found only in the prose, which are not run. A guide that no longer matches the table
(an example added or changed in length, a placeholder left, an entry unused) stops the tool with
exit 5.

## L9: host checks before and after a window

```bash
python3 scripts/run_l2q_l9.py before --out ../evidence/v1.8.0-layout2-qualification/<window>/L9 \
  --allow-container knotrel-l2q-
# ... the window's blocks ...
python3 scripts/run_l2q_l9.py after --out ../evidence/v1.8.0-layout2-qualification/<window>/L9 \
  --allow-container knotrel-l2q-
```

`before.json` and `after.json` hold free disk, the `vm_stat` swap counters and
`vm.swapusage`, `docker system df`, the allocated size of Docker Desktop's disk image, the
campaign processes found (`knotrel-server`, `cargo`, `rustc`, `etcd`, `cluster-probe`, a
benchmark driver `scripts/run_*.py`) and the containers. Only the run's own processes are
left out, by process id: the script's own process and its parents, and any `--exclude-pid`;
`excluded_processes` lists each one with its command line. `l9.json` says whether the window conforms: it does not when the swap-outs grew
by more than 100 MB, or when a campaign process or a running container outside the allowed
prefixes is found before or after. Stopped containers are listed apart and do not count.
There is no gate: a non-conforming window's block is repeated once (plan section 4, L9).
Exit status 0 conforming (or `before` written), 3 non-conforming, 1 a command failed.
