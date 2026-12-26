"""Oracle of the v1.8.0 layout-2 qualification: gates G1 to G8 of block L4, and F11.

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


#: The scenarios where a graph has no owner from the loss of its node until an operator's
#: adoption, so a call can run to the client's deadline through live nodes (amendment A3,
#: approved 2026-12-25): F8, F9 and F11-S.
G5_OWNERLESS_SCENARIOS = ("F8", "F9", "F11-S")


def is_deadline(cls: str) -> bool:
    """A call that ended at the client's deadline (``transport:deadline``, ``deadline after
    ...``), not one ended early by a reset or a refusal."""
    return cls == "transport:deadline" or cls.startswith("deadline after ")


def last_owner(claims: Sequence[Dict[str, Any]], graph: str, t_ns: int) -> Optional[str]:
    """The node of the latest applied ownership event (``OWNERSHIP_EVENTS``) of ``graph`` at
    or before ``t_ns``, from the claim records; None if there is none. Linear."""
    latest = None
    for e in claims:
        if e["graph"] == graph and e["event"] in OWNERSHIP_EVENTS and e["t_ns"] <= t_ns \
                and (latest is None or e["t_ns"] >= latest["t_ns"]):
            latest = e
    return latest["node"] if latest else None


def in_ownerless_window(call: Dict[str, Any], windows: Sequence[Dict[str, Any]],
                        claims: Sequence[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """Amendment A3 (approved 2026-12-25): a call without an HTTP answer whose last attempt went to a
    live node (a recorded node other than the window's; a call with no recorded node is never
    admitted, as in A1.1), admitted when it ended at the client's deadline (``is_deadline``), its
    interval meets the window of the node taken away, and that node was the graph's last
    owner when the call ended: the latest ownership event of the graph at or before the
    call's end names it, so no other node had claimed the graph by then (claim records,
    never the call's error text). Returns ``{"fault", "last_target", "owner", "graph"}`` or
    None. O(windows x claims)."""
    if not is_deadline(call.get("class", "")) or call.get("graph") is None \
            or call.get("node") is None:
        return None
    owner = last_owner(claims, call["graph"], call["t_end_ns"])
    for w in windows:
        if w["node"] == owner and call["node"] != w["node"] \
                and call["t_start_ns"] <= w["end_ns"] \
                and call["t_end_ns"] >= w["start_ns"]:
            return {"fault": w["fault"], "last_target": call.get("node"), "owner": owner,
                    "graph": call["graph"]}
    return None


def g5(exchanges: Dict[str, Any], finals: Dict[str, Any],
       transport_calls: Sequence[Dict[str, Any]] = (),
       windows: Sequence[Dict[str, Any]] = (), amendment: bool = False,
       ownerless: bool = False, claims: Sequence[Dict[str, Any]] = ()) -> Verdict:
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
    * With ``ownerless`` (amendment A3, approved 2026-12-25; the driver sets it for
      ``G5_OWNERLESS_SCENARIOS``) a call not admitted so is also accepted when
      ``in_ownerless_window`` admits it from the claim records (``claims``); these are listed
      apart, by fault, last target, owner and graph. Everything else keeps failing.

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
    ownerless_admitted: Dict[str, int] = {}
    refused: List[Dict[str, Any]] = []
    for call in transport_calls:
        fault = in_window(call, windows) if amendment else None
        if fault is not None:
            key = f"{fault} {call.get('node')}"
            admitted[key] = admitted.get(key, 0) + 1
            continue
        alone = in_ownerless_window(call, windows, claims) if amendment and ownerless else None
        if alone is not None:
            key = (f"{alone['fault']} last_target={alone['last_target']} "
                   f"owner={alone['owner']} graph={alone['graph']}")
            ownerless_admitted[key] = ownerless_admitted.get(key, 0) + 1
            continue
        refused.append(call)
    consistent = summary_transport == len(transport_calls)
    ok = not others and not refused and consistent
    return verdict("G5", ok, {
        "others": others, "amendment": "A1" if amendment else None,
        "commit_unconfirmed": unconfirmed, "transport_in_fault_window": admitted,
        "ownerless": ownerless, "transport_ownerless_graph": ownerless_admitted,
        "transport_refused": refused[:10], "transport_refused_count": len(refused),
        "transport_calls": len(transport_calls), "summary_transport": summary_transport,
        "windows": list(windows)})


# --- Availability while one etcd member is cut (amendment A4.1) ----------------------------

LEASE_LOST_LINE = re.compile(
    r'^(?P<ts>\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?)Z\s.*cluster audit event '
    r'event="lease_lost".*\bnode=(?P<node>[A-Za-z0-9._-]+)')
#: How long after a member is reconnected the gate still looks: a lease lost because of the
#: cut is logged at most the lease TTL times (1 + rho), plus one second, after the cause
#: (the driver's ``LEASE_WAIT_S``).
AVAILABILITY_TAIL_NS = 11_100_000_000
#: Final classes that are not a failure of the cut: success, and the refusal of a move that
#: the scenario itself started (F7 moves a graph and drains a node; G5 judges those).
AVAILABILITY_FINAL_OK = ("200", "200 noop", "503 graph_moving")
#: Final classes of success, for the calls a cut excuses.
AVAILABILITY_SUCCESS = ("200", "200 noop")


def lease_lost_from_log(text: str) -> List[Dict[str, Any]]:
    """The ``lease_lost`` audit events of one node log: ``{"t_ns", "node"}``."""
    out = []
    for line in ANSI.sub("", text).splitlines():
        match = LEASE_LOST_LINE.match(line)
        if match:
            out.append({"t_ns": parse_ts(match.group("ts")), "node": match.group("node")})
    return out


def availability(cuts: Sequence[Dict[str, Any]], lease_lost: Sequence[Dict[str, Any]],
                 ready: Sequence[Dict[str, Any]], calls: Sequence[Dict[str, Any]],
                 unknown: Sequence[Dict[str, Any]], nodes: Sequence[str],
                 limit_ns: int, tail_ns: int = AVAILABILITY_TAIL_NS) -> Verdict:
    """Amendment A4.1 (approved 2026-12-26, its exception corrected and approved the same
    day): while at most one etcd member is cut off, the nodes stay available. Judged per cut,
    over ``[t_on_ns, t_off_ns + tail_ns]``, the tail cut short where the next cut begins, or
    where the next fault step begins (``t_until_ns``, a leader move), so each call or event
    belongs to one fault only:

    * ``cuts``: ``member``, ``kind`` (``whole`` or ``peers``), ``t_on_ns`` (the cut's hook
      started), ``t_off_ns`` (the reconnection returned), ``heard_at_start`` (every member
      heard just before the cut: ``True``, ``False`` or ``None`` when not recorded) and
      ``connections`` (recorded, not judged).
    * **Excused calls** (per call): a call that got at most one ``503 graph_owner_unavailable``
      and ended within ``limit_ns`` of the cut's start (``t_on_ns``), with success, or, for a
      write, with an unknown outcome (``unknown``: the probe's ``status: "unknown"``
      acknowledgments, matched by ``graph`` and ``t_send_ns``). The request log gives no time
      for the refusal itself, only that it came before the call ended, so the call's end is
      what is held to the limit. ``limit_ns`` is the etcd request timeout plus a declared
      allowance; the driver builds it from two options. Excused calls are listed by node,
      send time and wait.
    * FAIL for any of: a ``lease_lost`` event (``lease_lost``: ``t_ns``, ``node``); a
      ``/ready`` sample other than 200 (``ready``: ``t_ns``, ``node``, ``status``); a call that
      overlaps the window, is not excused, and met ``503 graph_owner_unavailable`` (``calls``:
      ``t_start_ns``, ``t_end_ns``, ``class``, ``unavailable``, ``graph``, ``node``, ``kind``)
      or ended in a final class outside ``AVAILABILITY_FINAL_OK``.
    * INCONCLUSIVE, never PASS and never FAIL: a cut that began with a member not heard
      (``heard_at_start`` false or not recorded): two members may then have been out, and
      losing leases is then correct; what happened is still listed. INCONCLUSIVE too, unless
      it failed: a cut during which some node gave no ``/ready`` sample.
    * The gate is the worst cut; no cut at all is INCONCLUSIVE.

    ``O((L + R + C + U) * K)`` for K cuts."""
    unknown_keys = {(u.get("graph"), u.get("t_send_ns")) for u in unknown}
    results = []
    ordered = sorted(cuts, key=lambda c: c["t_on_ns"])
    for i, cut in enumerate(ordered):
        start, end = cut["t_on_ns"], cut["t_off_ns"] + tail_ns
        if i + 1 < len(ordered):
            # The tail stops where the next cut begins: what follows is that cut's.
            end = min(end, ordered[i + 1]["t_on_ns"] - 1)
        if cut.get("t_until_ns") is not None:
            # ... or where the next fault step begins (a leader move): not this cut's either.
            end = min(end, cut["t_until_ns"] - 1)
        inside = lambda t: start <= t <= end  # noqa: E731
        reasons: List[str] = []
        lost = [e for e in lease_lost if inside(e["t_ns"])]
        if lost:
            reasons.append(f"lease_lost on {sorted({e['node'] for e in lost})}")
        samples = [r for r in ready if inside(r["t_ns"])]
        not_ready = [r for r in samples if r["status"] != 200]
        if not_ready:
            reasons.append(f"/ready not 200: {len(not_ready)} samples on "
                           f"{sorted({r['node'] for r in not_ready})}")
        silent = sorted(set(nodes) - {r["node"] for r in samples})
        overlapping = [c for c in calls if c["t_start_ns"] <= end and c["t_end_ns"] >= start]
        excused, unavailable, failed = [], [], []
        for c in overlapping:
            refusals = int(c.get("unavailable") or 0)
            if c["class"] == "503 graph_owner_unavailable":
                refusals = max(refusals, 1)
            succeeded = c["class"] in AVAILABILITY_SUCCESS
            unknown_write = (c.get("kind") == "write"
                             and (c.get("graph"), c["t_start_ns"]) in unknown_keys)
            if refusals == 0 and c["class"] in AVAILABILITY_FINAL_OK:
                continue
            if refusals <= 1 and (succeeded or unknown_write) \
                    and c["t_end_ns"] <= start + limit_ns:
                excused.append({"node": c.get("node"), "kind": c.get("kind"),
                                "graph": c.get("graph"), "class": c["class"],
                                "refusals": refusals,
                                "sent_s": round((c["t_start_ns"] - start) / 1e9, 3),
                                "wait_s": round((c["t_end_ns"] - c["t_start_ns"]) / 1e9, 3)})
                continue
            if refusals:
                unavailable.append(c)
            if c["class"] not in AVAILABILITY_FINAL_OK:
                failed.append(c)
        if unavailable:
            reasons.append(f"503 graph_owner_unavailable in {len(unavailable)} calls")
        if failed:
            reasons.append(f"final failure in {len(failed)} calls")
        if cut.get("heard_at_start") is not True:
            ok: Optional[bool] = None  # what happened in it is listed, never judged
        elif reasons:
            ok = False
        elif silent:
            ok = None
        else:
            ok = True
        if cut.get("heard_at_start") is not True:
            reasons.append("the cut began with a member not heard"
                           if cut.get("heard_at_start") is False
                           else "whether every member was heard was not recorded")
        if silent:
            reasons.append(f"no /ready sample from {silent}")
        results.append({"member": cut["member"], "kind": cut["kind"],
                        "verdict": "INCONCLUSIVE" if ok is None else ("PASS" if ok else "FAIL"),
                        "reasons": reasons, "excused": excused,
                        "lease_lost": lost[:10], "not_ready": not_ready[:10],
                        "unavailable": unavailable[:10], "failed": failed[:10],
                        "window_ns": [start, end]})
    words = [r["verdict"] for r in results]
    ok_all: Optional[bool] = (False if "FAIL" in words else
                              None if ("INCONCLUSIVE" in words or not words) else True)
    return verdict("availability", ok_all, {"cuts": results, "tail_ns": tail_ns,
                                            "limit_ns": limit_ns})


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


# --- F11: a node lost during a cutover (amendment A2) ---------------------------------------

#: The audit events of a move, as the nodes log them (``crates/knotrel-server/src/cluster/
#: audit.rs``); the same line format as ``CLAIM_LINE``.
MOVE_LINE = re.compile(
    r'^(?P<ts>\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?)Z\s.*cluster audit event '
    r'event="(?P<event>move_start|move_commit|move_abort|move_takeover|claim|create|adoption)"'
    r'.*\bnode=(?P<node>[A-Za-z0-9._-]+)\s.*\bgraph="?(?P<graph>[^"\s]+)"?\s.*\bepoch=(?P<epoch>\d+)'
    r'.*\boutcome="applied"')
#: F11-D's limits, fixed before any run from the candidate's settings (plan, A2.4).
F11D_ABORT_S = 6.2
F11D_SERVE_S = 6.0
#: The writes F11 needs before the cutover: at least one acknowledged in this window.
F11_PRE_CUTOVER_NS = 2_000_000_000


def move_events_from_log(text: str) -> List[Dict[str, Any]]:
    """The applied move and ownership events of one node log (``MOVE_LINE``)."""
    out = []
    for line in ANSI.sub("", text).splitlines():
        match = MOVE_LINE.match(line)
        if match:
            out.append({"t_ns": parse_ts(match.group("ts")), "event": match.group("event"),
                        "graph": match.group("graph"), "node": match.group("node"),
                        "epoch": int(match.group("epoch"))})
    return out


def f7_overlap(faults: Sequence[Dict[str, Any]],
               events: Sequence[Dict[str, Any]]) -> Verdict:
    """``faults applied`` for F7, amendment A5 (approved 2026-12-26; the exact form of this
    check is a clarification of the same day, not separately approved). From the run record
    (``faults``, with each step's ``t_start_ns`` and ``t_end_ns``) and the nodes' audit events
    (``move_events_from_log``):

    * **Leader move during the move:** the leader move marked ``during: move`` started (its
      hook's ``t_start_ns``) at or after the move was accepted (the move step's ``t_end_ns``,
      its ``202``) and before the moved graph's ``move_takeover`` by the destination. One move,
      so no gap can fall inside it.
    * **Cut during the drain:** the cut marked ``during: drain`` started at or after the
      drain's first ``move_start`` and its hook ended (the member surely cut off) before the
      drain's last ``move_takeover``. The drain's moves are the move events of every graph but
      the scenario's own, from the drain's request on. Any moment in between lies inside a
      graph move or in a gap that ends with the next ``move_start``, so a graph move is in
      progress at some moment while the member is cut off unless a gap outlasts the cut; a cut
      that falls in a short gap between two moves passes.
    * **Recorded, not judged:** the time from the cut to the drain's last ``move_takeover``,
      the time at least one drain move was in progress while the member was cut off (to the
      reconnection), and how many drain moves started or ended in that time.

    PASS when both hold, INCONCLUSIVE otherwise (the fault did not fall during the moves, so
    the run does not count and is repeated); never FAIL. Linear in the events, plus sorting."""
    def step(pred: Callable[[Dict[str, Any]], bool]) -> Optional[Dict[str, Any]]:
        return next((f for f in faults if pred(f)), None)
    move = step(lambda f: f.get("action") == "move")
    drain = step(lambda f: f.get("action") == "drain")
    lead = step(lambda f: f.get("action") == "leader-move" and f.get("during") == "move")
    cut = step(lambda f: f.get("action") == "partition" and f.get("during") == "drain")
    off = (step(lambda f: f.get("action") == "partition" and f.get("state") == "off"
                and cut is not None and f.get("t_start_ns", 0) > cut["t_start_ns"]))
    detail: Dict[str, Any] = {}
    if not (move and drain and lead and cut):
        return verdict("faults applied", None, {"reason": "an F7 step of amendment A5 is missing"})
    moved = move.get("graph")
    takeover = min((e["t_ns"] for e in events if e["event"] == "move_takeover"
                    and e["graph"] == moved and e["node"] == move.get("destination")
                    and e["t_ns"] >= move["t_start_ns"]), default=None)
    lead_ok = (takeover is not None and move["t_end_ns"] <= lead["t_start_ns"] < takeover)
    detail["leader_move"] = {"ok": lead_ok, "accepted_ns": move["t_end_ns"],
                             "hook_start_ns": lead["t_start_ns"], "takeover_ns": takeover}
    spans: Dict[str, List[Optional[int]]] = {}
    for e in sorted(events, key=lambda e: e["t_ns"]):
        if e["graph"] == moved or e["t_ns"] < drain["t_start_ns"]:
            continue
        if e["event"] == "move_start" and e["graph"] not in spans:
            spans[e["graph"]] = [e["t_ns"], None]
        elif e["event"] == "move_takeover" and e["graph"] in spans \
                and spans[e["graph"]][1] is None:
            spans[e["graph"]][1] = e["t_ns"]
    moves = sorted((a, b) for a, b in spans.values() if b is not None)
    first = moves[0][0] if moves else None
    last = max((b for _, b in moves), default=None)
    cut_ok = (first is not None and last is not None
              and first <= cut["t_start_ns"] and cut["t_end_ns"] < last)
    until = off["t_end_ns"] if off else cut["t_end_ns"]
    covered, start_at = 0, cut["t_end_ns"]
    for a, b in moves:  # the union of the moves' spans inside [cut in place, reconnection]
        a, b = max(a, start_at), min(b, until)
        if b > a:
            covered += b - a
            start_at = b
    detail["cut"] = {"ok": cut_ok, "hook_start_ns": cut["t_start_ns"],
                     "hook_end_ns": cut["t_end_ns"], "first_move_start_ns": first,
                     "last_move_takeover_ns": last, "drain_moves": len(moves),
                     "cut_to_last_move_s": (round((last - cut["t_start_ns"]) / 1e9, 3)
                                            if last is not None else None),
                     "moving_while_cut_s": round(covered / 1e9, 3),
                     "moves_starting_or_ending_while_cut": sum(
                         (cut["t_end_ns"] <= a < until) + (cut["t_end_ns"] <= b < until)
                         for a, b in moves)}
    return verdict("faults applied", True if (lead_ok and cut_ok) else None, detail)


def migration_view(value: Any) -> Optional[Dict[str, Any]]:
    """The public fields of a layout-2 migration value (``{"kind": "migration", "record":
    {...}, "token": ...}``): graph, source, destination, epoch, state, position. The transfer
    token is a secret and is never returned, so it never reaches the evidence. ``None`` for
    any other value."""
    if not isinstance(value, dict) or value.get("kind") != "migration":
        return None
    record = value.get("record") or {}
    return {k: record.get(k) for k in ("graph", "source", "destination", "epoch", "state",
                                       "position")}


def f11_landing(watch: Sequence[Dict[str, Any]], t_kill_ns: int,
                after: Optional[Dict[str, Any]], events: Sequence[Dict[str, Any]],
                graph: str) -> Dict[str, Any]:
    """Whether a kill landed inside the move's cutover.

    ``watch``: the move record's transitions as the driver's etcd watch received them,
    ``{"t_ns", "revision", "state"}`` (``state`` ``None`` when the key was deleted).
    ``after``: the record read 1 s after the kill (``migration_view``, ``None`` if absent).
    ``events``: the nodes' applied audit events (``move_events_from_log``). Landed when the
    last transition received before the kill is ``cutover``, the record is still in cutover
    1 s after it (a commit sent before the kill has applied by then), and no node logged
    the graph's ``move_commit`` or ``move_takeover`` before the kill. Linear."""
    before = [w for w in watch if w["t_ns"] <= t_kill_ns]
    cutover = next((w for w in watch if w.get("state") == "cutover"), None)
    reasons = []
    if not before or before[-1].get("state") != "cutover":
        reasons.append(f"state at the kill: {before[-1].get('state') if before else 'none'}")
    if after is None or after.get("state") != "cutover":
        reasons.append(f"state 1 s after the kill: {after.get('state') if after else 'absent'}")
    ended = [e for e in events if e["graph"] == graph and e["t_ns"] < t_kill_ns
             and e["event"] in ("move_commit", "move_takeover")]
    if ended:
        reasons.append(f"{ended[0]['event']} by {ended[0]['node']} before the kill")
    return {"landed": not reasons, "reasons": reasons,
            "t_cutover_ns": cutover["t_ns"] if cutover else None,
            "revision": cutover.get("revision") if cutover else None}


def f11_applied(case: str, tries: Sequence[Dict[str, Any]], acks: Sequence[Ack],
                graph: Optional[str], t_cutover_ns: Optional[int]) -> Verdict:
    """``faults applied`` for F11: one try landed in the cutover (``f11_landing``) and at
    least one write to the moved graph was acknowledged in the 2 s before the cutover event,
    so G1 has something to check. Otherwise INCONCLUSIVE, never PASS."""
    landed = [t for t in tries if t["landing"]["landed"]]
    pre = [a for a in acks if a["graph"] == graph and a["status"] == "acked"
           and t_cutover_ns is not None
           and t_cutover_ns - F11_PRE_CUTOVER_NS <= a["t_ack_ns"] <= t_cutover_ns]
    detail = {"case": case, "tries": [{"graph": t["graph"], **t["landing"]} for t in tries],
              "acked_in_2s_before_cutover": len(pre)}
    if not landed:
        return verdict("faults applied", None, {**detail, "reason": "no kill in the cutover"})
    if not pre:
        return verdict("faults applied", None,
                       {**detail, "reason": "no write acknowledged in the 2 s before it"})
    return verdict("faults applied", True, detail)


def _after(events: Sequence[Dict[str, Any]], graph: str, t_ns: int,
           kinds: Sequence[str]) -> List[Dict[str, Any]]:
    return [e for e in events if e["graph"] == graph and e["t_ns"] > t_ns and e["event"] in kinds]


#: The exclusion's wait that ADR 0051 rests on: TTL x (1 + rho), which ``assign-adoption``
#: waits before it writes the adoption record.
EXCLUSION_WAIT_NS = 10_100_000_000


def served_wrongly(served: Sequence[Dict[str, Any]], source: str, destination: str,
                   adopter: Optional[str] = None,
                   t_assign_end_ns: Optional[int] = None) -> List[Dict[str, Any]]:
    """The calls of the moved graph (reads and writes) answered 200 by a node that must not
    serve it. ``served``: ``{"kind", "node", "t_start_ns", "t_end_ns"}`` per 200 answer of the
    graph, ``t_start_ns`` the call's first send (resends included) and ``t_end_ns`` when its
    answer was read.

    Only the source and, in F11-S (``adopter`` given), the adopter may answer: never the
    destination (the move never commits), never any other node, and the adopter only for an
    answer read at or after the end of the assignment, since it may serve only once adopted,
    which the driver asks after the assignment. The adopter is judged by when its answer was
    read, not by the first send, so a call sent before the kill and answered afterwards by
    the adopter too early is caught; a 200 from any other node fails whatever its times.

    What stays ambiguous: an answer of the adopter served just before the assignment's end
    but read after it, within the client's read delay, is not caught; an answer of the
    source read after the kill is accepted, as an answer in transit (the source is dead)."""
    out = []
    for call in served:
        node = call["node"]
        if node == source:
            continue
        if adopter is not None and node == adopter and t_assign_end_ns is not None \
                and call["t_end_ns"] >= t_assign_end_ns:
            continue
        out.append(call)
    return out


def g7_source_lost(c: Dict[str, Any]) -> Verdict:
    """G7 for F11-S: the source was killed in the cutover; ``n4``, started on its data, is
    the only node that may serve the graph afterwards, and only after ``assign-adoption``.

    ``c``: ``graph``, ``source``, ``destination``, ``adopter``, ``epoch_move`` (the move
    record's epoch), ``t_kill_ns``; ``early_adopt`` (``{"status", "code"}`` of the adopt sent
    before any assignment); ``assign`` (``{"exit", "lines"}``); ``adopt``; ``second_adopt``
    (the adopt sent afterwards to the destination); ``final`` (the catalog: ``owner``,
    ``claim``, ``epoch``, ``move``); ``destination_stats`` (status of a stats read of the
    graph on the destination at the end); ``events`` (applied audit events, all nodes);
    ``served`` (the load's 200 answers of the graph, ``served_wrongly``).

    FAIL if the early adopt was not refused with 409; if ``assign-adoption`` did not exit 0
    naming the source as lost owner with ``excluded: complete``; if the adopt did not answer
    200; if the second adopt was not refused with 409; if the catalog does not name the
    adopter as owner and claim holder at an epoch above the move's, or still shows the move;
    if any node but the adopter took the graph after the kill (a claim, a creation, an
    adoption or the destination's takeover: a second owner), or the adopter took it before
    the assignment; if the destination still serves the graph, or a call (a read included)
    was answered by a node that must not serve it (``served_wrongly``); if
    ``assign-adoption`` returned in less than the exclusion's wait (10.1 s), on which ADR 0051
    rests. The adopter's ownership events and answers are compared with the end of the
    assignment. INCONCLUSIVE if a field is missing, or no answered call of the graph was
    found at all (an empty input never passes). Linear."""
    need = ("early_adopt", "assign", "adopt", "second_adopt", "final", "destination_stats")
    missing = [k for k in need if c.get(k) is None]
    if not c.get("served"):
        missing.append("served (no answered call of the graph was found)")
    if missing:
        return verdict("G7", None, {"case": "F11-S", "missing": missing})
    fails = []
    if c["early_adopt"]["status"] != 409:
        fails.append({"rule": "adopt before the assignment refused with 409",
                      "got": c["early_adopt"]})
    lines = c["assign"].get("lines") or {}
    if c["assign"]["exit"] != 0 or lines.get("excluded") != "complete" \
            or lines.get("lost_owner") != c["source"]:
        fails.append({"rule": "assign-adoption exits 0, lost_owner = source, excluded: complete",
                      "got": c["assign"]})
    took = c["assign"].get("t_end_ns", 0) - c["assign"].get("t_start_ns", 0)
    if took < EXCLUSION_WAIT_NS:
        fails.append({"rule": "assign-adoption waits the exclusion (10.1 s) before it returns",
                      "took_s": took / 1e9})
    if c["adopt"]["status"] != 200:
        fails.append({"rule": "adopt answers 200", "got": c["adopt"]})
    if c["second_adopt"]["status"] != 409:
        fails.append({"rule": "a second adopt is refused with 409", "got": c["second_adopt"]})
    final = c["final"]
    if final.get("owner") != c["adopter"] or final.get("claim") != c["adopter"] \
            or final.get("epoch") is None or int(final["epoch"]) <= int(c["epoch_move"]) \
            or final.get("move"):
        fails.append({"rule": "the adopter owns and holds the graph above the move's epoch, "
                              "with no move left", "got": final})
    taken = _after(c["events"], c["graph"], c["t_kill_ns"], OWNERSHIP_EVENTS)
    others = [e for e in taken if e["node"] != c["adopter"]]
    if others:
        fails.append({"rule": "no other node takes the graph after the kill", "got": others[:5]})
    t_assign = c["assign"].get("t_end_ns")
    early = [e for e in taken if e["node"] == c["adopter"]
             and (t_assign is None or e["t_ns"] < t_assign)]
    if early:
        fails.append({"rule": "the adopter takes the graph only after the assignment",
                      "got": early[:5]})
    if c["destination_stats"] == 200:
        fails.append({"rule": "the destination no longer serves the graph",
                      "got": c["destination_stats"]})
    wrong = served_wrongly(c["served"], c["source"], c["destination"], c["adopter"], t_assign)
    if wrong:
        fails.append({"rule": "only the adopter serves the graph after the kill, and only "
                              "after the assignment", "count": len(wrong), "got": wrong[:5]})
    return verdict("G7", not fails, {"case": "F11-S", "graph": c["graph"], "violations": fails})


def g7_destination_lost(c: Dict[str, Any]) -> Verdict:
    """G7 for F11-D (amendment A3, approved 2026-12-25): the destination was killed in the cutover; no
    operator acts; the driver restarts it ``F11D_RESTART_S`` after the kill.

    ``c``: ``graph``, ``source``, ``destination``, ``epoch_move``, ``t_cutover_ns`` (the
    watch's receipt of the cutover; the bound started earlier, so this is lenient only by
    the watch's delivery delay), ``t_kill_ns``, ``t_restart_ns`` (when the driver started the
    destination's process again), ``watch`` (the record's transitions), ``events`` (applied
    audit events: ownership events and ``move_start``, ``move_commit``, ``move_abort``),
    ``final`` (catalog), ``acks`` (the load's acknowledgment log for this graph,
    ``node_name`` included), ``t_load_end_ns`` (when the load that writes the graph
    stopped), ``served`` (the load's 200 answers of the graph, ``t_start_ns`` the first send,
    ``t_end_ns`` when the answer was read).

    **Before the restart** (from the kill to ``t_restart_ns``, A2.1 unchanged): FAIL if the
    move committed (a commit event, or the record ``committed``); if the source logged no
    applied ``move_abort`` within ``F11D_ABORT_S`` of the cutover; if any node took the graph;
    if the destination acknowledged a write after the cutover, or any node but the source
    answered a call of the graph read before the restart; if the source's first write
    acknowledged after the cutover (counting only a write sent after the cutover event or
    first refused with ``graph_moving``) came more than ``F11D_SERVE_S`` after the abort, or
    none came although the load kept writing past that limit (INCONCLUSIVE if it stopped).

    **After the restart**, exactly one of two outcomes passes:

    * *kept*: no ``move_start``, ``move_commit`` or ownership event of the graph after the
      restart, and the catalog names the source as owner and claim holder at the move's epoch
      with no move;
    * *resumed*: the same pending request carried out again, once: exactly one
      ``move_start`` (by the destination), then exactly one ``move_commit`` (by the source),
      then exactly one ``move_takeover`` (by the destination, at the move's epoch + 1), in that
      order, no other ownership event after the kill, and the catalog names the destination
      as owner and claim holder at that epoch with no move. A call of the graph answered by
      the destination and read before its takeover fails (any such answer, if there is no
      takeover), as does a write acknowledged by the source and sent after its commit, and
      a call answered by the source whose first send came after the destination's takeover,
      reads included.

    In both, an answer or a claim by any third node fails. A move still open at the end
    (``final["move"]``) is INCONCLUSIVE only when what was logged is the beginning of one
    correct sequence (a ``move_start``, perhaps the source's commit) and nothing else failed;
    a second commit, a claim by another node, or an unfinished sequence with no move open
    fails. INCONCLUSIVE too if no answered call of the graph was found at all, or
    ``t_restart_ns`` is missing. Linear."""
    if c.get("t_restart_ns") is None:
        return verdict("G7", None, {"case": "F11-D", "graph": c["graph"],
                                    "reason": "the destination's restart time is missing"})
    fails = []
    g, t_cut, t_kill, t_back = c["graph"], c["t_cutover_ns"], c["t_kill_ns"], c["t_restart_ns"]
    src, dst, epoch = c["source"], c["destination"], int(c["epoch_move"])
    mine = [e for e in c["events"] if e["graph"] == g]
    # Before the restart.
    commits_early = [e for e in mine if e["event"] == "move_commit" and t_cut <= e["t_ns"] < t_back]
    if commits_early or any(w.get("state") == "committed" and w["t_ns"] < t_back
                            for w in c["watch"]):
        fails.append({"rule": "the move does not commit before the restart",
                      "got": commits_early[:3]})
    aborts = sorted((e for e in mine if e["event"] == "move_abort" and e["node"] == src
                     and e["t_ns"] >= t_cut), key=lambda e: e["t_ns"])
    t_abort = aborts[0]["t_ns"] if aborts else None
    abort_s = (t_abort - t_cut) / 1e9 if t_abort is not None else None
    if abort_s is None or abort_s > F11D_ABORT_S:
        fails.append({"rule": f"the source aborts within {F11D_ABORT_S} s of the cutover",
                      "abort_s": abort_s})
    taken_early = [e for e in mine if e["event"] in OWNERSHIP_EVENTS and t_kill < e["t_ns"] < t_back]
    if taken_early:
        fails.append({"rule": "no node takes the graph before the restart", "got": taken_early[:5]})
    acked = [a for a in c["acks"] if a["graph"] == g and a["status"] == "acked"]
    by_destination = [a for a in acked if a.get("node_name") == dst and t_cut < a["t_ack_ns"] < t_back]
    if by_destination:
        fails.append({"rule": "the destination acknowledges nothing before the restart",
                      "count": len(by_destination)})
    served = c.get("served") or []
    early_wrong = [x for x in served if x["node"] != src and x["t_end_ns"] < t_back]
    if early_wrong:
        fails.append({"rule": "only the source answers calls of the graph before the restart",
                      "count": len(early_wrong), "got": early_wrong[:5]})
    serve_s, inconclusive = None, None if served else "no answered call of the graph was found"
    if t_abort is not None:
        # The source admits writes again when it reads the abort, just before it clears the
        # record and logs ``move_abort``: its first write acknowledged after the cutover
        # event counts, also one a little before that log line. Only a write sent after the
        # cutover event, or refused with ``graph_moving`` first (``moving`` > 0), shows that
        # the source serves again: one admitted before the cutover and answered just after
        # the watch's receipt does not.
        after = sorted(a["t_ack_ns"] for a in acked if a.get("node_name") == src
                       and a["t_ack_ns"] > t_cut
                       and (a["t_send_ns"] > t_cut or int(a.get("moving") or 0) > 0))
        serve_s = (after[0] - t_abort) / 1e9 if after else None
        limit_ns = t_abort + int(F11D_SERVE_S * 1e9)
        if serve_s is not None and serve_s > F11D_SERVE_S:
            fails.append({"rule": f"a write acknowledged within {F11D_SERVE_S} s of the abort",
                          "serve_s": serve_s})
        elif serve_s is None and c["t_load_end_ns"] > limit_ns:
            fails.append({"rule": f"a write acknowledged within {F11D_SERVE_S} s of the abort",
                          "serve_s": None})
        elif serve_s is None:
            inconclusive = inconclusive or "the load stopped before the serve limit"
    # After the restart.
    late = [e for e in mine if e["t_ns"] >= t_back]
    starts = [e for e in late if e["event"] == "move_start"]
    commits = [e for e in late if e["event"] == "move_commit"]
    takeovers = [e for e in late if e["event"] == "move_takeover"]
    claims = [e for e in mine if e["event"] in OWNERSHIP_EVENTS and e["t_ns"] > t_kill]
    final = c["final"]
    open_move = bool(final.get("move"))
    third = [x for x in served if x["node"] not in (src, dst)]
    if third:
        fails.append({"rule": "no third node answers a call of the graph", "got": third[:5]})
    stray = [e for e in claims if not (e["event"] == "move_takeover" and e["node"] == dst)]
    if stray:
        fails.append({"rule": "no claim but the destination's takeover after the kill",
                      "got": stray[:5]})
    if not starts and not commits and not claims:
        outcome = "kept"
        if open_move:
            inconclusive = inconclusive or "a move is still open at the end"
        elif final.get("owner") != src or final.get("claim") != src \
                or final.get("epoch") is None or int(final["epoch"]) != epoch:
            fails.append({"rule": "kept: the source owns and holds the graph at the move's "
                                  "epoch, no move left", "got": final})
        late_wrong = [x for x in served if x["node"] != src and x["t_end_ns"] >= t_back]
        if late_wrong:
            fails.append({"rule": "kept: only the source answers calls of the graph",
                          "count": len(late_wrong), "got": late_wrong[:5]})
    else:
        outcome = "resumed"
        # One correct sequence: a move_start by the destination, then at most one commit by
        # the source, then at most one takeover by the destination at epoch + 1. A complete
        # sequence is judged; an unfinished one is INCONCLUSIVE only while the move is still
        # open at the end; anything else fails.
        start_ok = len(starts) == 1 and starts[0]["node"] == dst
        commit_ok = len(commits) <= 1 and all(
            e["node"] == src and start_ok and e["t_ns"] >= starts[0]["t_ns"] for e in commits)
        take_ok = len(takeovers) <= 1 and all(
            e["node"] == dst and int(e["epoch"]) == epoch + 1 and len(commits) == 1
            and e["t_ns"] >= commits[0]["t_ns"] for e in takeovers)
        prefix = start_ok and commit_ok and take_ok and not stray
        complete = prefix and len(commits) == 1 and len(takeovers) == 1
        if not prefix or (not complete and not open_move):
            fails.append({"rule": "resumed: one move_start, the source's move_commit, then the "
                                  "destination's move_takeover at the move's epoch + 1, and no "
                                  "other claim",
                          "got": {"move_start": starts[:3], "move_commit": commits[:3],
                                  "move_takeover": takeovers[:3], "move_open": open_move}})
        elif not complete:
            inconclusive = inconclusive or "a move is still open at the end"
        t_take = takeovers[0]["t_ns"] if len(takeovers) == 1 else None
        t_commit = commits[0]["t_ns"] if len(commits) == 1 else None
        if complete:
            if open_move:
                inconclusive = inconclusive or "a move is still open at the end"
            elif final.get("owner") != dst or final.get("claim") != dst \
                    or final.get("epoch") is None or int(final["epoch"]) != epoch + 1:
                fails.append({"rule": "resumed: the destination owns and holds the graph at the "
                                      "move's epoch + 1, no move left", "got": final})
        # The destination may answer only after its takeover (none at all without one).
        before_take = [x for x in served if x["node"] == dst
                       and (t_take is None or x["t_end_ns"] < t_take)]
        if before_take:
            fails.append({"rule": "resumed: the destination answers only after its takeover",
                          "count": len(before_take), "got": before_take[:5]})
        if t_commit is not None:
            after_commit = [a for a in acked if a.get("node_name") == src
                            and a["t_send_ns"] > t_commit]
            if after_commit:
                fails.append({"rule": "resumed: the source acknowledges no write sent after its "
                                      "commit", "count": len(after_commit)})
        if t_take is not None:
            # Two nodes serving at once: the source answering a call first sent after the
            # destination's takeover, reads included (a client reaching the old owner then
            # gets 421 graph_not_owned, docs/http-api.md, cluster administration).
            source_late = [x for x in served if x["node"] == src and x["t_start_ns"] > t_take]
            if source_late:
                fails.append({"rule": "resumed: the source answers no call first sent after the "
                                      "destination's takeover", "count": len(source_late),
                              "got": source_late[:5]})
    detail = {"case": "F11-D", "graph": g, "abort_s": abort_s, "serve_s": serve_s,
              "outcome": outcome, "violations": fails}
    if fails:
        return verdict("G7", False, detail)
    if inconclusive:
        return verdict("G7", None, {**detail, "reason": inconclusive})
    return verdict("G7", True, detail)


def summary(verdicts: Sequence[Verdict]) -> Dict[str, Any]:
    """The worst verdict per gate: FAIL over INCONCLUSIVE over PASS."""
    rank = {"PASS": 0, "INCONCLUSIVE": 1, "FAIL": 2}
    worst: Dict[str, str] = {}
    for v in verdicts:
        if rank[v["verdict"]] >= rank.get(worst.get(v["gate"], "PASS"), 0):
            worst[v["gate"]] = v["verdict"]
    return {"gates": dict(sorted(worst.items())),
            "verdict": max(worst.values(), key=lambda w: rank[w]) if worst else "INCONCLUSIVE"}
