"""Oracle of the v1.8.0 layout-2 qualification: gates G1 to G8 of block L4.

Plan: ``results/v1.8.0-layout2-qualification/PLAN.md``, section 4, L4 (and the
oracle clarifications of its proposed amendment A1). Every function here is
pure: it reads what the L4 driver (``run_l2q_l4.py``) recorded and returns a
verdict with its evidence, so the same records always give the same verdicts;
``gates.json`` keeps every verdict with the evidence it rests on.

Inputs, as the driver records them (all times are Unix nanoseconds on the one
host that runs the nodes, the load and the driver):

* **acks**: the ``cluster-probe load`` acknowledgment log, one dict per write
  batch, ``status`` ``acked`` (answered 200) or ``unknown`` (outcome unknown
  after the probe's own resends), with ``graph``, ``ops`` (``["l"|"c", a,
  b]``), ``version`` (the commit position after the batch, ``None`` when
  unknown), ``node`` (index of the answering node in the driver's node list),
  ``t_send_ns`` (start of the call) and ``t_ack_ns`` (its answer).
* **claims**: the ownership events of the nodes' cluster audit log
  (``knotrel::audit::cluster``, outcome ``applied``: ``claim``, ``create``, ``adoption``,
  ``move_takeover``), parsed by ``claims_from_log``: per graph, ``(t_ns, node, epoch)``. A node logs the event
  once etcd accepted the claim, so it is the ownership history G2 and G4 judge
  against, on the same clock as the acknowledgments.
* **polls**: the catalog as a node serves it, every 100 ms per graph
  (``{"t_ns", "graph", "source", "owner", "epoch", "claim"}``) and **hints**,
  421 answers of a node that does not own the graph (``{"t_ns", "graph",
  "source", "owner", "epoch"}``): G3.
* **exchanges** and **finals**: the probe's summary counts by answer label,
  every HTTP answer received (intermediate ones included) and the final outcome
  of each call (transport failures and deadlines appear only there).

Costs: G1 replays each graph's batches once, linearly, and searches subsets of
the unknown writes only where the positions do not line up, with at most
``MAX_ASSIGNMENTS`` non-empty subsets per graph (beyond that: INCONCLUSIVE,
never PASS). G2 is ``O(n log n + n * k)`` for n acknowledgments and k answering
nodes, G3 ``O(n log n)``, the others linear.
"""

from __future__ import annotations

import bisect
import itertools
import re
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence, Tuple

#: The answers G5 allows during a fault (plan, L4, G5), as classes of cluster-probe's labels
#: (``answer_class``).
G5_ALLOWED = (
    "200",
    "200 noop",
    "421 graph_not_owned",
    "421 wrong_node",
    "503 graph_moving",
    "503 graph_owner_unavailable",
    "503 cluster_unavailable",
)
#: Amendment A1 (approved 2026-12-24), applied with ``--g5-amendment A1``: G5 also accepts
#: ``503 commit_unconfirmed``, and a call that ended without an HTTP answer only from the node
#: the scenario killed, paused or excluded, during that fault (``g5``). Both are listed apart.
#: Upper bound of the non-empty subsets of unknown writes G1 tries per graph.
MAX_ASSIGNMENTS = 4096
#: How long before its log line a claim may already be in force (the node logs the event
#: right after etcd's answer, and may serve in between). An acknowledgment that only such a
#: claim explains is counted in ``late_evidence`` and makes G2 INCONCLUSIVE, never PASS.
CLAIM_LOG_SLACK_NS = 50_000_000

Ack = Dict[str, Any]
Verdict = Dict[str, Any]
Rows = List[Tuple[int, Optional[str], int]]


def verdict(gate: str, ok: Optional[bool], detail: Any) -> Verdict:
    """One gate's result: ``PASS``, ``FAIL`` or ``INCONCLUSIVE`` (``ok`` is None)."""
    word = "INCONCLUSIVE" if ok is None else ("PASS" if ok else "FAIL")
    return {"gate": gate, "verdict": word, "detail": detail}


# --- G1: no lost acknowledged write ---------------------------------------------------------

def edge_key(a: int, b: int) -> Tuple[int, int]:
    """The undirected edge key ``run_v140q_storage.Model`` uses."""
    return (a, b) if a < b else (b, a)


def effective(model: Any, ops: Sequence[Sequence[Any]],
              key: Callable[[int, int], Tuple[int, int]] = edge_key) -> int:
    """Applies a batch to ``model`` as the server does: a ``link`` of an existing edge or a
    ``cut`` of a missing one changes nothing and does not advance the commit position.
    Returns the number of operations that changed the graph. ``O(len(ops))``."""
    changed = 0
    for op, a, b in ops:
        k = key(a, b)
        if op == "l" and k not in model.edges:
            model.edges.add(k)
            changed += 1
        elif op == "c" and k in model.edges:
            model.edges.discard(k)
            changed += 1
    model.version += changed
    return changed


def undo(model: Any, ops: Sequence[Sequence[Any]],
         key: Callable[[int, int], Tuple[int, int]] = edge_key) -> List[Tuple[str, Tuple]]:
    """Like ``effective``, and returns the changes made, for ``revert``."""
    changes = []
    for op, a, b in ops:
        k = key(a, b)
        if op == "l" and k not in model.edges:
            model.edges.add(k)
            changes.append(("l", k))
        elif op == "c" and k in model.edges:
            model.edges.discard(k)
            changes.append(("c", k))
    model.version += len(changes)
    return changes


def revert(model: Any, changes: Sequence[Tuple[str, Tuple]]) -> None:
    """Undoes ``undo``'s changes."""
    for op, k in reversed(changes):
        (model.edges.discard if op == "l" else model.edges.add)(k)
    model.version -= len(changes)


def g1_graph(graph: str, base: Any, start: int, acks: Sequence[Ack], final: int,
             matches: Callable[[Any], bool], limit: int = MAX_ASSIGNMENTS) -> Verdict:
    """G1 for one graph.

    ``base`` is the client model after the build (``edges`` set, ``version`` and ``copy``),
    ``start`` its commit position, ``final`` the graph's position read from its owner at
    verification, and ``matches(model)`` compares a candidate model with the graph's state on
    its owner (counts, commit position and the 2,000 seeded ``connected`` answers).

    The acknowledged batches are replayed in commit-position order (ties, which only batches
    that changed nothing can produce, in answer order); each must end exactly at the position
    its answer carried. Where it does not, writes whose outcome stayed unknown may have applied
    just before: non-empty subsets of the unused ones are tried (in send order, smallest
    first), and the replay backtracks to the previous such choice when a later batch cannot be
    lined up. PASS when one complete replay matches the graph: every acknowledged batch is in
    every replay, so a PASS proves that none was lost. FAIL when none does; INCONCLUSIVE when
    more than ``limit`` subsets were tried first. The replay is iterative and copies the model
    only at a choice.
    """
    acked = [a for a in acks if a["status"] == "acked"]
    unknown = sorted((a for a in acks if a["status"] == "unknown"), key=lambda a: a["t_send_ns"])
    detail: Dict[str, Any] = {"graph": graph, "acked": len(acked), "unknown": len(unknown),
                              "start": start, "final": final}
    missing = [a.get("key") for a in acked if a.get("version") is None]
    if missing:
        return verdict("G1", False, {**detail, "defects": [
            f"acknowledged batch {k} has no commit position" for k in missing[:10]]})
    acked.sort(key=lambda a: (a["version"], a["t_ack_ns"]))
    budget = limit
    first_mismatch: Optional[Dict[str, Any]] = None
    # A choice point: (batch index, model before the subset, used set, remaining subsets).
    stack: List[Tuple[int, Any, frozenset, Iterable[Tuple[int, ...]]]] = []

    def subsets(used: frozenset) -> Iterable[Tuple[int, ...]]:
        pool = [j for j in range(len(unknown)) if j not in used]
        for r in range(1, len(pool) + 1):
            yield from itertools.combinations(pool, r)

    def lands(m: Any, i: int) -> bool:
        """Applies batch i (or checks ``final`` when i is past the last) to ``m``."""
        if i < len(acked):
            effective(m, acked[i]["ops"])
            return m.version == acked[i]["version"]
        return m.version == final and matches(m)

    i, model, used = 0, base.copy(), frozenset()
    while True:
        if i > len(acked):
            return verdict("G1", True, {**detail, "unknown_applied": len(used),
                                        "subsets_tried": limit - budget})
        if i < len(acked):
            changes = undo(model, acked[i]["ops"])
            if model.version == acked[i]["version"]:
                i += 1
                continue
            replayed = model.version
            revert(model, changes)
            if first_mismatch is None:
                first_mismatch = {"key": acked[i].get("key"), "position": acked[i]["version"],
                                  "replayed": replayed}
        elif model.version == final and matches(model):
            i += 1
            continue
        if unknown:
            stack.append((i, model, used, iter(subsets(used))))
        advanced = False
        while stack and not advanced:
            j, before, was_used, options = stack[-1]
            for combo in options:
                budget -= 1
                if budget < 0:
                    return verdict("G1", None, {**detail, "reason": f"more than {limit} "
                                                "subsets of the unknown writes tried"})
                m = before.copy()
                for u in combo:
                    effective(m, unknown[u]["ops"])
                if lands(m, j):
                    i, model, used, advanced = j + 1, m, was_used | frozenset(combo), True
                    break
            else:
                stack.pop()
        if not advanced:
            return verdict("G1", False, {**detail, "reason": "no replay of the acknowledged "
                                         "batches (with any subset of the unknown writes) "
                                         "reaches the graph's position and state",
                                         "first_mismatch": first_mismatch})


# --- Ownership history ----------------------------------------------------------------------

CLAIM_LINE = re.compile(
    r'^(?P<ts>\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?)Z\s.*cluster audit event '
    r'event="(?P<event>claim|create|adoption|move_takeover)"'
    r'.*\bnode=(?P<node>[A-Za-z0-9._-]+)\s.*\bgraph="?(?P<graph>[^"\s]+)"?\s.*\bepoch=(?P<epoch>\d+)'
    r'.*\boutcome="applied"')
ANSI = re.compile(r"\x1b\[[0-9;]*m")


def parse_ts(text: str) -> int:
    """An RFC 3339 UTC timestamp with up to nanosecond digits, as Unix nanoseconds."""
    whole, _, frac = text.partition(".")
    base = datetime.strptime(whole, "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc)
    return int(base.timestamp()) * 1_000_000_000 + int((frac + "000000000")[:9])


#: The audit events by which the logging node takes a graph at a new epoch: a claim (start,
#: restart, lease renewal after loss), a creation, an adoption, and a move's takeover by the
#: destination (``crates/knotrel-server/src/cluster/audit.rs``).
OWNERSHIP_EVENTS = ("claim", "create", "adoption", "move_takeover")


def claims_from_log(text: str) -> List[Dict[str, Any]]:
    """The applied ownership events (``OWNERSHIP_EVENTS``) of one node log."""
    out = []
    for line in ANSI.sub("", text).splitlines():
        match = CLAIM_LINE.match(line)
        if match:
            out.append({"t_ns": parse_ts(match.group("ts")), "event": match.group("event"),
                        "graph": match.group("graph"),
                        "node": match.group("node"), "epoch": int(match.group("epoch"))})
    return out


def claim_rows(events: Iterable[Dict[str, Any]]) -> Dict[str, Rows]:
    """Per graph, ``(t_ns, node, epoch)`` in time order."""
    out: Dict[str, Rows] = defaultdict(list)
    for e in events:
        out[e["graph"]].append((e["t_ns"], e["node"], int(e["epoch"])))
    for rows in out.values():
        rows.sort(key=lambda row: row[0])
    return dict(out)


def history(polls: Iterable[Dict[str, Any]]) -> Dict[str, Rows]:
    """Per graph, the polled ``(t_ns, claim holder, epoch)`` in time order."""
    out: Dict[str, Rows] = defaultdict(list)
    for poll in polls:
        out[poll["graph"]].append((poll["t_ns"], poll.get("claim"), int(poll["epoch"])))
    for rows in out.values():
        rows.sort(key=lambda row: row[0])
    return dict(out)


def epoch_at(rows: Rows, t: int) -> int:
    """The highest epoch claimed at or before ``t`` (0 before the first). ``O(log n + k)``."""
    times = [row[0] for row in rows]
    upto = bisect.bisect_right(times, t)
    return max((row[2] for row in rows[:upto]), default=0)


def claimed_between(rows: Rows, node: str, t_from: int, t_to: int, above: int) -> bool:
    """Whether ``node`` claimed the graph at an epoch above ``above`` in ``(t_from, t_to]``."""
    times = [row[0] for row in rows]
    for t, holder, epoch in rows[bisect.bisect_right(times, t_from):]:
        if t > t_to:
            break
        if holder == node and epoch > above:
            return True
    return False


# --- G2: one writer at a time ---------------------------------------------------------------

def g2_graph(graph: str, acks: Sequence[Ack], rows: Rows, names: Sequence[str],
             slack_ns: int = CLAIM_LOG_SLACK_NS) -> Verdict:
    """G2 for one graph, over its acknowledged batches and its claim history ``rows``.

    (a) Real-time order: a batch sent after another was acknowledged has a higher commit
    position (or the same one, if it changed nothing). (b) For every batch y acknowledged by
    node B and every batch x acknowledged by another node A and sent after y's answer, A
    claimed the graph at an epoch above the one in force at y's answer, between y's answer and
    x's answer. A claim logged up to ``slack_ns`` after x's answer is counted in
    ``late_evidence`` and makes the verdict INCONCLUSIVE.
    """
    acked = sorted((a for a in acks if a["status"] == "acked" and a.get("version") is not None),
                   key=lambda a: a["t_ack_ns"])
    by_send = sorted(acked, key=lambda a: a["t_send_ns"])
    violations: List[Dict[str, Any]] = []
    late: List[Dict[str, Any]] = []
    best_version, best = -1, None
    last_by_node: Dict[int, Ack] = {}
    i = 0
    for x in by_send:
        while i < len(acked) and acked[i]["t_ack_ns"] < x["t_send_ns"]:
            y = acked[i]
            if y["version"] > best_version:
                best_version, best = y["version"], y
            last_by_node[y["node"]] = y
            i += 1
        if best is not None and x["version"] < best_version:
            violations.append({"rule": "real-time order", "earlier": best.get("key"),
                               "earlier_version": best_version, "later": x.get("key"),
                               "later_version": x["version"]})
        writer = names[x["node"]]
        for node, y in last_by_node.items():
            if node == x["node"]:
                continue
            above = epoch_at(rows, y["t_ack_ns"])
            if claimed_between(rows, writer, y["t_ack_ns"], x["t_ack_ns"], above):
                continue
            case = {"by": names[node], "key": y.get("key"), "then_by": writer,
                    "then_key": x.get("key"), "epoch": above}
            if claimed_between(rows, writer, y["t_ack_ns"], x["t_ack_ns"] + slack_ns, above):
                late.append(case)
            else:
                violations.append({"rule": "writer change without a new claim", **case})
    ok: Optional[bool] = False if violations else (None if late else True)
    return verdict("G2", ok, {"graph": graph, "acked": len(acked), "claims": len(rows),
                              "late_evidence": late[:10], "violations": violations[:10]})


# --- G3: monotonic epochs -------------------------------------------------------------------

def g3(polls: Sequence[Dict[str, Any]], hints: Sequence[Dict[str, Any]]) -> Verdict:
    """G3: each node's view of a graph's epoch never decreases, in the catalog it serves to the
    poller and in the owner hints it gives. The check is per answering node, because two nodes
    may read the catalog at different revisions. ``O(n log n)``."""
    decreases = []
    for kind, rows in (("catalog", polls), ("hint", hints)):
        seen: Dict[Tuple[str, str], int] = {}
        for row in sorted(rows, key=lambda r: r["t_ns"]):
            if row.get("epoch") is None:
                continue
            k, epoch = (row["graph"], row["source"]), int(row["epoch"])
            if k in seen and epoch < seen[k]:
                decreases.append({"kind": kind, "graph": row["graph"], "node": row["source"],
                                  "from": seen[k], "to": epoch, "t_ns": row["t_ns"]})
            seen[k] = max(seen.get(k, epoch), epoch)
    return verdict("G3", not decreases, {"polls": len(polls), "hints": len(hints),
                                         "decreases": decreases[:10]})


# --- G4: no service past the deadline -------------------------------------------------------

def g4_paused(acks: Sequence[Ack], node_index: int, node: str, t_pause: int, t_resume: int,
              rows_by_graph: Dict[str, Rows]) -> Verdict:
    """G4 for F6: the paused node acknowledges no batch, answered after it resumed, before its
    next claim of that graph (at an epoch above the one in force at the pause).

    Batches sent before the pause and answered after it may have been applied while the lease
    was still valid; they are listed apart (``in_flight_at_pause``) and do not fail the gate
    (amendment A1, item 2)."""
    early, in_flight = [], []
    for ack in acks:
        if ack["status"] != "acked" or ack["node"] != node_index or ack["t_ack_ns"] <= t_resume:
            continue
        rows = rows_by_graph.get(ack["graph"], [])
        above = epoch_at(rows, t_pause)
        if claimed_between(rows, node, t_pause, ack["t_ack_ns"], above):
            continue
        case = {"key": ack.get("key"), "graph": ack["graph"], "t_send_ns": ack["t_send_ns"],
                "t_ack_ns": ack["t_ack_ns"]}
        (in_flight if ack["t_send_ns"] < t_pause else early).append(case)
    return verdict("G4", not early, {"node": node, "t_pause_ns": t_pause, "t_resume_ns": t_resume,
                                     "acknowledged_too_early": early[:10],
                                     "in_flight_at_pause": in_flight[:10],
                                     "in_flight_count": len(in_flight)})


def g4_excluded(acks: Sequence[Ack], node_index: int, node: str, operator: Dict[str, Any],
                ready_reasons: Sequence[str], excluded_metric: Optional[float]) -> Verdict:
    """G4 for F8: ``cluster exclude --yes`` exited 0 and printed ``excluded: complete``; nothing
    was acknowledged by the excluded node after the command ended; and the node reports
    ``excluded`` on ``/ready/cluster`` and ``knotrel_cluster_excluded 1``."""
    t_complete = operator["t_end_ns"]
    late = [{"key": a.get("key"), "graph": a["graph"], "t_ack_ns": a["t_ack_ns"]}
            for a in acks if a["status"] == "acked" and a["node"] == node_index
            and a["t_ack_ns"] > t_complete]
    done = operator.get("exit") == 0 and operator.get("lines", {}).get("excluded") == "complete"
    ok = done and not late and "excluded" in ready_reasons and excluded_metric == 1
    return verdict("G4", ok, {"node": node, "t_complete_ns": t_complete, "operator_exit":
                              operator.get("exit"), "excluded_line":
                              operator.get("lines", {}).get("excluded"), "late": late[:10],
                              "ready_reasons": list(ready_reasons),
                              "knotrel_cluster_excluded": excluded_metric})


# --- G5: allowed answers only ---------------------------------------------------------------

STATUS_CODE = re.compile(r"^(\d{3} [a-z_]+|\d{3})")


def answer_class(label: str) -> str:
    """The class G5 judges, from a cluster-probe label.

    * Any label that ends without an HTTP answer (``transport:reset``, ``deadline after
      transport:timeout``, ``unreachable: ...``) is ``transport``.
    * ``deadline after <label>`` is the class of the last answer received.
    * Otherwise the status and code (``421 graph_not_owned (hint not followed)`` is
      ``421 graph_not_owned``). ``200 noop`` and ``200 malformed`` keep their second word:
      a malformed 200 is not an allowed answer.
    """
    if "transport" in label or label.startswith("unreachable"):
        return "transport"
    if label.startswith("deadline after "):
        return answer_class(label[len("deadline after "):])
    if label.startswith("200 "):
        return " ".join(label.split()[:2])
    match = STATUS_CODE.match(label)
    return match.group(1) if match else label


def in_window(call: Dict[str, Any], windows: Sequence[Dict[str, Any]]) -> Optional[str]:
    """The fault whose window admits a call that ended without an HTTP answer: the call's last
    attempt went to the window's node, and the call's interval ``[t_start_ns, t_end_ns]``
    meets the window ``[start_ns, end_ns]``. None when no window admits it."""
    for w in windows:
        if (call.get("node") == w["node"] and call["t_start_ns"] <= w["end_ns"]
                and call["t_end_ns"] >= w["start_ns"]):
            return w["fault"]
    return None


def g5(exchanges: Dict[str, Any], finals: Dict[str, Any],
       transport_calls: Sequence[Dict[str, Any]] = (),
       windows: Sequence[Dict[str, Any]] = (), amendment: bool = False) -> Verdict:
    """G5: every HTTP answer received (``exchanges``) and every final outcome of the whole load
    is allowed.

    * HTTP classes: ``G5_ALLOWED``; with amendment A1 (approved 2026-12-24) also
      ``503 commit_unconfirmed``, listed apart.
    * Calls that ended without an HTTP answer (class ``transport``) are judged one by one from
      the request log (``transport_calls``: ``t_start_ns``, ``t_end_ns``, ``node`` of the last
      attempt, ``class``). Without A1 every such call fails G5. With A1 a call is accepted
      only when a fault window admits it (``in_window``): the node the scenario killed,
      paused or excluded, during that fault (``windows``: ``node``, ``start_ns``, ``end_ns``,
      ``fault``, built by the driver from recorded events). Accepted calls are listed apart;
      a call from another node or outside the window fails.

    The transport classes of ``finals`` are not counted from the summary: they are the calls in
    ``transport_calls`` (a mismatch between the two counts is reported and fails the gate)."""
    others: Dict[str, int] = {}
    unconfirmed: Dict[str, int] = {}
    summary_transport = 0
    for where, table in (("exchange", exchanges), ("final", finals)):
        for label, value in table.items():
            count = value["count"] if isinstance(value, dict) else int(value)
            cls = answer_class(label)
            if cls == "transport" and where == "final":
                summary_transport += count
                continue
            if cls in G5_ALLOWED:
                continue
            target = unconfirmed if (amendment and cls == "503 commit_unconfirmed") else others
            target[f"{where} {label}"] = target.get(f"{where} {label}", 0) + count
    admitted: Dict[str, int] = {}
    refused: List[Dict[str, Any]] = []
    for call in transport_calls:
        fault = in_window(call, windows) if amendment else None
        if fault is None:
            refused.append(call)
        else:
            key = f"{fault} {call.get('node')}"
            admitted[key] = admitted.get(key, 0) + 1
    consistent = summary_transport == len(transport_calls)
    ok = not others and not refused and consistent
    return verdict("G5", ok, {
        "others": others, "amendment": "A1" if amendment else None,
        "commit_unconfirmed": unconfirmed, "transport_in_fault_window": admitted,
        "transport_refused": refused[:10], "transport_refused_count": len(refused),
        "transport_calls": len(transport_calls), "summary_transport": summary_transport,
        "windows": list(windows)})


# --- G6: progress ---------------------------------------------------------------------------

def g6(t_healed: int, owner_reads: Dict[str, Optional[int]], ready: Dict[str, Optional[int]],
       bound_ns: int = 30_000_000_000) -> Verdict:
    """G6: within ``bound_ns`` of the last fault healing, every graph answered an owner-only
    read 200 on its owner (``owner_reads``: first such time, None if never) and every node not
    excluded reported ready (``ready``: first time, None if never)."""
    late = {f"graph {g}": t for g, t in owner_reads.items() if t is None or t - t_healed > bound_ns}
    late.update({f"node {n}": t for n, t in ready.items() if t is None or t - t_healed > bound_ns})
    return verdict("G6", not late and bool(owner_reads),
                   {"t_healed_ns": t_healed, "bound_ns": bound_ns,
                    "late": dict(list(late.items())[:10])})


# --- G7: adoption ---------------------------------------------------------------------------

def g7_adoption(adopted: Dict[str, Dict[str, Any]], target: str,
                g1_after: Dict[str, Verdict]) -> Verdict:
    """G7 for F8: for every graph of the excluded node, ``assign-adoption`` exited 0, the
    ``adopt`` answered 200, the catalog names ``target`` as owner with a live claim by it at
    an epoch above the one before the exclusion, and the graph passes G1 (every batch
    acknowledged before and after the exclusion)."""
    bad = []
    for graph, row in adopted.items():
        fine = (row.get("exit") == 0 and row.get("adopt_status") == 200
                and row.get("owner") == target and row.get("claim") == target
                and int(row.get("epoch", 0)) > int(row.get("epoch_before", 0))
                and g1_after.get(graph, {}).get("verdict") == "PASS")
        if not fine:
            bad.append({"graph": graph, **row, "g1": g1_after.get(graph, {}).get("verdict")})
    return verdict("G7", not bad and bool(adopted), {"adopted": len(adopted), "bad": bad[:10]})


def g7_race(runs: Sequence[Dict[str, Any]], adopts: Dict[str, Dict[str, Any]],
            owner: Optional[str], claim: Optional[str]) -> Verdict:
    """G7 for F9: after two concurrent ``assign-adoption`` runs for one graph naming different
    candidates (``runs``: each run's ``candidate``, ``exit`` and output lines), both
    candidates send ``POST .../adopt`` (``adopts``: candidate to ``{"status", "code"}``).
    Exactly one adopt succeeds; the other is refused with 409 ``adoption_not_assigned``; the
    catalog names the successful candidate as owner and claim holder; and no run that exited 0
    names another candidate than the one that holds the assignment unless a later run
    re-assigned it (the runs' order is not observable, so a run that exited 0 for the loser is
    listed, not failed: the adopt refusal proves the loser does not hold it)."""
    won = [c for c, a in adopts.items() if a.get("status") == 200]
    refused = [c for c, a in adopts.items()
               if a.get("status") == 409 and a.get("code") == "adoption_not_assigned"]
    ok = (len(won) == 1 and len(refused) == len(adopts) - 1 and owner == won[0]
          and claim == won[0] and all(r.get("exit") in (0, 1) for r in runs))
    return verdict("G7", ok, {"runs": list(runs), "adopts": dict(adopts), "owner": owner,
                              "claim": claim,
                              "loser_runs_exit_0": [r["candidate"] for r in runs
                                                    if r.get("exit") == 0
                                                    and r["candidate"] not in won]})


# --- G8: all or nothing (amendment A1, F10) --------------------------------------------------

def whole(sample: Dict[str, Any], total: Tuple[int, int]) -> bool:
    """Whether a read of an imported graph shows it empty (position 0, no node, no edge) or
    complete (position = nodes + edges of the import, with those counts)."""
    return state_of(sample, total) in ("empty", "complete")


def state_of(sample: Dict[str, Any], total: Tuple[int, int]) -> str:
    """``empty``, ``complete`` or ``partial``: what one read of an imported graph shows."""
    n, e = total
    state = (int(sample["state_version"]), sample.get("node_count"), sample.get("edge_count"))
    return {(0, 0, 0): "empty", (n + e, n, e): "complete"}.get(state, "partial")


def acknowledged(step: Dict[str, Any]) -> bool:
    """Whether the step's first import (not a resend) was answered 201."""
    return any(a["status"] == 201 and not a.get("resent") for a in step["answers"])


def after_restart_expect(step: Dict[str, Any]) -> Optional[str]:
    """What the first read after the restart of an ``import-kill`` step must show: ``empty``
    after a cut upload (the body never ended), ``complete`` after a 201 (staging or after the
    swap), ``either`` after a staging kill without an answer. ``None`` for other steps."""
    if step["action"] != "import-kill":
        return None
    if step.get("phase") == "upload":
        return "empty"
    return "complete" if acknowledged(step) or step.get("phase") == "after-swap" else "either"


def g8(samples: Sequence[Dict[str, Any]], totals: Dict[str, Tuple[int, int]],
       steps: Sequence[Dict[str, Any]]) -> Verdict:
    """G8 (amendment A1, scenario F10): a bulk import is all or nothing.

    ``samples``: reads of the imported graphs' stats on their owner, ``{"t_ns" (sent),
    "t_answer_ns", "graph", "state_version", "node_count", "edge_count"}`` (answers 200 only).
    ``totals``: per graph, the nodes and edges of its import. ``steps``: one dict per F10
    step: ``graph``, ``action``, ``phase``; ``answers``, each import request in order
    (``{"status", "code", "t_send_ns", "t_answer_ns", "resent"}``); ``allowed``
    (``[status, code]`` pairs, code ``None`` for any, status ``"refused"`` for any status
    from 400 up; a 201 with a code, which the driver gives one whose counts are not the
    import's, is never allowed); ``expect`` (``empty``, ``complete``, ``either``, or
    ``unread`` for a graph whose only owner was excluded) and ``final``, the graph's state
    after the step; for an ``import-kill`` step whose owner was killed, ``after_restart``,
    the first read after the restart (``None`` if it could not be read); ``published`` when
    a node logged a publication of the graph by import. ``final`` and ``after_restart`` are
    reads like the samples, with ``t_send_ns`` and ``t_answer_ns``.

    FAIL if: (a) a read shows a partial graph; (b) an answer is not allowed for its step;
    (c) a step's final state is not the expected one, or a graph expected empty or unread
    was published; (d) the first read after a restart is not what ``after_restart_expect``
    says (a 201 followed by an empty graph is a lost acknowledged import, whatever a later
    resend does; a cut upload that reads complete was published unfinished); (e) the graph
    goes back to empty: a read sent after a 201 or a complete read was answered shows
    position 0. INCONCLUSIVE (never PASS) if a final or after-restart state could not be
    read, a read lacks its send or answer time (it cannot be ordered), or no read was made.
    Time ``O(r log r)`` for r reads and answers."""
    reads: List[Dict[str, Any]] = [dict(s, t_send_ns=s.get("t_send_ns", s.get("t_ns")))
                                   for s in samples]
    partial = [s for s in samples if not whole(s, totals[s["graph"]])]
    refused, wrong_final, wrong_after, unread = [], [], [], []
    complete_at: Dict[str, List[int]] = defaultdict(list)
    for step in steps:
        gid = step["graph"]
        allowed = [tuple(a) for a in step["allowed"]]
        for answer in step["answers"]:
            status = answer["status"]
            listed = (status, answer.get("code")) in allowed or (status, None) in allowed \
                or (("refused", None) in allowed and isinstance(status, int) and status >= 400)
            # A 201 carries no code; the driver sets one when its counts are not the import's.
            if (status == 201 and answer.get("code") is not None) or not listed:
                refused.append({"graph": gid, "action": step["action"], **answer})
            if status == 201 and answer.get("t_answer_ns") is not None:
                complete_at[gid].append(answer["t_answer_ns"])
        if step.get("published") and step["expect"] in ("empty", "unread"):
            wrong_final.append({"graph": gid, "action": step["action"],
                                "state": "published", "expect": step["expect"]})
        if "after_restart" in step and after_restart_expect(step) is not None:
            after = step["after_restart"]
            if after is None:
                unread.append({"graph": gid, "action": step["action"], "read": "after restart"})
            else:
                reads.append(after)
                got, wanted = state_of(after, totals[gid]), after_restart_expect(step)
                if got != wanted and not (wanted == "either" and got != "partial"):
                    wrong_after.append({"graph": gid, "phase": step.get("phase"), "state": got,
                                        "expect": wanted, "acknowledged": acknowledged(step)})
        final = step.get("final")
        if final is None:
            if step["expect"] != "unread":
                unread.append({"graph": gid, "action": step["action"], "read": "final"})
            continue
        reads.append(final)
        got = state_of(final, totals[gid])
        if got != step["expect"] and not (step["expect"] == "either" and got != "partial"):
            wrong_final.append({"graph": gid, "action": step["action"], "state": got,
                                "expect": step["expect"]})
    unordered = [r for r in reads if r.get("t_send_ns") is None or r.get("t_answer_ns") is None]
    for r in reads:
        if r.get("t_answer_ns") is not None and state_of(r, totals[r["graph"]]) == "complete":
            complete_at[r["graph"]].append(r["t_answer_ns"])
    first_complete = {g: min(ts) for g, ts in complete_at.items()}
    back_to_empty = sorted(
        ({"graph": r["graph"], "t_send_ns": r["t_send_ns"],
          "complete_answered_ns": first_complete[r["graph"]]} for r in reads
         if r.get("t_send_ns") is not None and r["graph"] in first_complete
         and r["t_send_ns"] > first_complete[r["graph"]]
         and state_of(r, totals[r["graph"]]) == "empty"),
        key=lambda x: x["t_send_ns"])
    detail = {"reads": len(reads), "partial": partial[:20], "answers_not_allowed": refused,
              "final_not_expected": wrong_final, "after_restart_not_expected": wrong_after,
              "back_to_empty": back_to_empty[:20], "unread": unread,
              "unordered_reads": len(unordered)}
    if partial or refused or wrong_final or wrong_after or back_to_empty:
        return verdict("G8", False, detail)
    if unread or unordered or not samples:
        return verdict("G8", None, {**detail, "reason": "a state was not read, or a read "
                                    "cannot be ordered"})
    return verdict("G8", True, detail)


def summary(verdicts: Sequence[Verdict]) -> Dict[str, Any]:
    """The worst verdict per gate: FAIL over INCONCLUSIVE over PASS."""
    rank = {"PASS": 0, "INCONCLUSIVE": 1, "FAIL": 2}
    worst: Dict[str, str] = {}
    for v in verdicts:
        if rank[v["verdict"]] >= rank.get(worst.get(v["gate"], "PASS"), 0):
            worst[v["gate"]] = v["verdict"]
    return {"gates": dict(sorted(worst.items())),
            "verdict": max(worst.values(), key=lambda w: rank[w]) if worst else "INCONCLUSIVE"}
