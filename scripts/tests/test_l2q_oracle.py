"""Unit tests of the layout-2 qualification oracle (scripts/l2q_oracle.py, gates G1 to G7)."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import l2q_oracle as o  # noqa: E402


class Model:
    """The interface G1 needs: an edge set and a commit position."""

    def __init__(self, edges=(), version=0):
        self.edges, self.version = set(edges), version

    def copy(self):
        return Model(self.edges, self.version)

    def apply(self, ops):
        for op, a, b in ops:
            (self.edges.add if op == "l" else self.edges.discard)((a, b))
        self.version += len(ops)


def ack(key, ops, version, node=0, send=0, answer=1, status="acked", graph="g"):
    return {"key": key, "ops": ops, "version": version, "node": node, "t_send_ns": send,
            "t_ack_ns": answer, "status": status, "graph": graph}


class G1(unittest.TestCase):
    def test_contiguous_acknowledged_batches_pass(self):
        acks = [ack("a", [["l", 1, 2]], 11), ack("b", [["l", 2, 3]], 12)]
        server = {(1, 2), (2, 3)}
        v = o.g1_graph("g", Model(version=10), 10, acks, 12, lambda m: m.edges == server)
        self.assertEqual(v["verdict"], "PASS")

    def test_a_lost_acknowledged_batch_fails(self):
        acks = [ack("a", [["l", 1, 2]], 11), ack("b", [["l", 2, 3]], 12)]
        v = o.g1_graph("g", Model(version=10), 10, acks, 11, lambda m: True)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertIn("no replay", v["detail"]["reason"])

    def test_a_duplicated_position_fails(self):
        acks = [ack("a", [["l", 1, 2]], 11), ack("b", [["l", 2, 3]], 11)]
        v = o.g1_graph("g", Model(version=10), 10, acks, 11, lambda m: True)
        self.assertEqual(v["verdict"], "FAIL")

    def test_a_batch_that_changed_nothing_shares_the_previous_position(self):
        acks = [ack("a", [["l", 1, 2]], 11, answer=1), ack("b", [["l", 1, 2]], 11, answer=2)]
        v = o.g1_graph("g", Model(version=10), 10, acks, 11, lambda m: m.edges == {(1, 2)})
        self.assertEqual(v["verdict"], "PASS")

    def test_thousands_of_batches_without_unknown_writes(self):
        acks = [ack(str(i), [["l", i, i + 1]], i + 1, answer=i) for i in range(20_000)]
        v = o.g1_graph("g", Model(), 0, acks, 20_000, lambda m: len(m.edges) == 20_000)
        self.assertEqual((v["verdict"], v["detail"]["subsets_tried"]), ("PASS", 0))

    def test_an_unknown_write_resolved_late_in_a_long_history(self):
        acks = [ack(str(i), [["l", i, i + 1]], i + 1, answer=i) for i in range(3000)]
        acks.append(ack("u", [["l", 0, 9999]], None, status="unknown", send=1500))
        acks.append(ack("z", [["l", 5000, 5001]], 3002, answer=4000))
        v = o.g1_graph("g", Model(), 0, acks, 3002, lambda m: (0, 9999) in m.edges)
        self.assertEqual((v["verdict"], v["detail"]["unknown_applied"]), ("PASS", 1))

    def test_a_batch_at_the_wrong_position_is_reported(self):
        acks = [ack("a", [["l", 1, 2], ["l", 3, 4]], 11)]
        v = o.g1_graph("g", Model(version=10), 10, acks, 11, lambda m: True)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertEqual(v["detail"]["first_mismatch"], {"key": "a", "position": 11,
                                                         "replayed": 12})

    def test_operations_that_change_nothing_do_not_advance_the_position(self):
        acks = [ack("a", [["l", 1, 2], ["l", 1, 2], ["c", 7, 8]], 11),
                ack("b", [["c", 1, 2], ["l", 2, 1]], 13)]
        v = o.g1_graph("g", Model(version=10), 10, acks, 13, lambda m: m.edges == {(1, 2)})
        self.assertEqual(v["verdict"], "PASS")

    def test_an_acknowledged_batch_without_a_position_fails(self):
        v = o.g1_graph("g", Model(), 0, [ack("a", [["l", 1, 2]], None)], 1, lambda m: True)
        self.assertEqual(v["verdict"], "FAIL")

    def test_an_unknown_write_that_applied_fills_the_hole(self):
        acks = [ack("a", [["l", 1, 2]], 11),
                ack("u", [["l", 5, 6]], None, status="unknown", send=2),
                ack("b", [["l", 2, 3]], 13)]
        server = {(1, 2), (5, 6), (2, 3)}
        v = o.g1_graph("g", Model(version=10), 10, acks, 13, lambda m: m.edges == server)
        self.assertEqual(v["verdict"], "PASS")
        self.assertEqual(v["detail"]["unknown_applied"], 1)

    def test_an_unknown_write_that_did_not_apply_is_left_out(self):
        acks = [ack("a", [["l", 1, 2]], 11), ack("u", [["l", 5, 6]], None, status="unknown")]
        v = o.g1_graph("g", Model(version=10), 10, acks, 11, lambda m: m.edges == {(1, 2)})
        self.assertEqual(v["verdict"], "PASS")

    def test_the_state_must_match_some_assignment(self):
        acks = [ack("a", [["l", 1, 2]], 11)]
        v = o.g1_graph("g", Model(version=10), 10, acks, 11, lambda m: False)
        self.assertEqual(v["verdict"], "FAIL")

    def test_a_cut_search_is_inconclusive_never_pass(self):
        unknown = [ack(f"u{i}", [["l", i, i + 100]], None, status="unknown", send=i)
                   for i in range(12)]
        v = o.g1_graph("g", Model(), 0, unknown, 6, lambda m: False, limit=5)
        self.assertEqual(v["verdict"], "INCONCLUSIVE")

    def test_effective(self):
        m = Model({(1, 2)}, 5)
        self.assertEqual(o.effective(m, [["l", 2, 1], ["l", 3, 4], ["c", 1, 2], ["c", 9, 8]]), 2)
        self.assertEqual((m.edges, m.version), ({(3, 4)}, 7))


class G2(unittest.TestCase):
    names = ["n1", "n2", "n3"]

    def test_a_handover_with_a_new_claim_passes(self):
        acks = [ack("a", [], 1, node=0, send=0, answer=10),
                ack("b", [], 2, node=1, send=20, answer=40)]
        rows = [(5, "n1", 1), (30, "n2", 2)]
        self.assertEqual(o.g2_graph("g", acks, rows, self.names)["verdict"], "PASS")

    def test_a_second_writer_without_a_claim_fails(self):
        acks = [ack("a", [], 1, node=0, send=0, answer=10),
                ack("b", [], 2, node=1, send=20, answer=40)]
        rows = [(5, "n1", 1), (30, "n1", 1)]
        v = o.g2_graph("g", acks, rows, self.names, slack_ns=0)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertEqual(v["detail"]["violations"][0]["rule"], "writer change without a new claim")

    def test_a_claim_logged_in_the_slack_is_inconclusive(self):
        acks = [ack("a", [], 1, node=0, send=0, answer=10),
                ack("b", [], 2, node=1, send=20, answer=40)]
        rows = [(5, "n1", 1), (100, "n2", 2)]
        v = o.g2_graph("g", acks, rows, self.names, slack_ns=100)
        self.assertEqual((v["verdict"], len(v["detail"]["late_evidence"])), ("INCONCLUSIVE", 1))

    def test_claims_are_read_from_the_audit_log(self):
        log = ('\x1b[2m2026-12-24T14:38:41.226759Z\x1b[0m  INFO knotrel::audit::cluster: '
               'cluster audit event event="claim" node=n1 graph="g_5" epoch=4 revision=644 '
               'outcome="applied" reason="claimed"\n'
               '2026-12-24T14:38:42Z  INFO knotrel::audit::cluster: cluster audit event '
               'event="claim" node=n2 graph="g_5" epoch=5 revision=650 outcome="refused" '
               'reason="lost"\n'
               '2026-12-24T14:58:51.980768Z  INFO knotrel::audit::cluster: cluster audit event '
               'event="adoption" node=n4 graph="g_5" epoch=6 revision=37 outcome="applied" '
               'reason="adopted a copy of a lost owner\'s graph"\n'
               '2026-12-24T14:58:52Z  INFO knotrel::audit::cluster: cluster audit event '
               'event="move_takeover" node=n2 graph="g_5" epoch=7 outcome="applied"\n'
               '2026-12-24T14:58:53Z  INFO knotrel::audit::cluster: cluster audit event '
               'event="move_commit" node=n4 graph="g_5" epoch=7 outcome="applied"\n')
        events = o.claims_from_log(log)
        self.assertEqual([(e["event"], e["node"], e["epoch"]) for e in events],
                         [("claim", "n1", 4), ("adoption", "n4", 6), ("move_takeover", "n2", 7)])
        self.assertEqual((events[0]["node"], events[0]["graph"], events[0]["epoch"]),
                         ("n1", "g_5", 4))
        self.assertEqual(events[0]["t_ns"] % 1_000_000_000, 226_759_000)

    def test_a_stale_position_after_a_newer_ack_fails(self):
        acks = [ack("a", [], 5, node=0, send=0, answer=10),
                ack("b", [], 3, node=0, send=20, answer=30)]
        v = o.g2_graph("g", acks, [(0, "n1", 1)], self.names)
        self.assertEqual(v["detail"]["violations"][0]["rule"], "real-time order")

    def test_concurrent_writes_are_not_ordered(self):
        acks = [ack("a", [], 5, node=0, send=0, answer=30),
                ack("b", [], 3, node=0, send=10, answer=20)]
        self.assertEqual(o.g2_graph("g", acks, [(0, "n1", 1)], self.names)["verdict"], "PASS")


class G3(unittest.TestCase):
    def test_per_node_monotonic_epochs(self):
        polls = [{"t_ns": 1, "graph": "g", "source": "n1", "epoch": "2"},
                 {"t_ns": 2, "graph": "g", "source": "n2", "epoch": "1"},
                 {"t_ns": 3, "graph": "g", "source": "n1", "epoch": "3"}]
        self.assertEqual(o.g3(polls, [])["verdict"], "PASS")

    def test_a_decrease_fails(self):
        hints = [{"t_ns": 1, "graph": "g", "source": "n2", "epoch": "4"},
                 {"t_ns": 2, "graph": "g", "source": "n2", "epoch": "3"}]
        v = o.g3([], hints)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertEqual(v["detail"]["decreases"][0]["kind"], "hint")


class G4(unittest.TestCase):
    rows = {"g": [(50, "n2", 1), (300, "n2", 2)]}

    def test_paused_node_quiet_until_its_claim(self):
        ok = [ack("a", [], 1, node=1, send=310, answer=350)]
        self.assertEqual(o.g4_paused(ok, 1, "n2", 100, 150, self.rows)["verdict"], "PASS")
        early = [ack("a", [], 1, node=1, send=160, answer=180)]
        self.assertEqual(o.g4_paused(early, 1, "n2", 100, 150, self.rows)["verdict"], "FAIL")

    def test_a_write_in_flight_at_the_pause_is_listed_apart(self):
        flight = [ack("a", [], 1, node=1, send=90, answer=180)]
        v = o.g4_paused(flight, 1, "n2", 100, 150, self.rows)
        self.assertEqual((v["verdict"], v["detail"]["in_flight_count"]), ("PASS", 1))

    def test_paused_node_without_a_new_claim_must_acknowledge_nothing(self):
        rows = {"g": [(50, "n2", 1), (120, "n3", 2)]}
        late = [ack("a", [], 1, node=1, send=200, answer=210)]
        self.assertEqual(o.g4_paused(late, 1, "n2", 100, 150, rows)["verdict"], "FAIL")

    def test_excluded_node(self):
        acks = [ack("a", [], 1, node=0, answer=5)]
        done = {"t_end_ns": 10, "exit": 0, "lines": {"excluded": "complete"}}
        self.assertEqual(o.g4_excluded(acks, 0, "n1", done, ["no_lease", "excluded"], 1)["verdict"],
                         "PASS")
        early = {**done, "t_end_ns": 1}
        self.assertEqual(o.g4_excluded(acks, 0, "n1", early, ["excluded"], 1)["verdict"], "FAIL")
        self.assertEqual(o.g4_excluded([], 0, "n1", done, ["no_lease"], 1)["verdict"], "FAIL")
        self.assertEqual(o.g4_excluded([], 0, "n1", done, ["excluded"], 0)["verdict"], "FAIL")
        failed = {"t_end_ns": 10, "exit": 1, "lines": {}}
        self.assertEqual(o.g4_excluded([], 0, "n1", failed, ["excluded"], 1)["verdict"], "FAIL")


class G5(unittest.TestCase):
    def test_allowed_answers_pass(self):
        v = o.g5({"200": {"count": 9}, "503 graph_moving": {"count": 1}}, {"200": {"count": 9}})
        self.assertEqual(v["verdict"], "PASS")

    def test_transport_classes(self):
        self.assertEqual(o.answer_class("deadline after transport:timeout"), "transport")
        self.assertEqual(o.answer_class("transport:reset"), "transport")
        self.assertEqual(o.answer_class("503 graph_moving"), "503 graph_moving")
        self.assertEqual(o.answer_class("unreachable: no node answered"), "transport")
        self.assertEqual(o.answer_class("deadline after 503 graph_moving"), "503 graph_moving")
        self.assertEqual(o.answer_class("421 graph_not_owned (hint not followed)"),
                         "421 graph_not_owned")
        self.assertEqual(o.answer_class("200 malformed"), "200 malformed")
        self.assertEqual(o.answer_class("200"), "200")

    def test_other_answers_fail_and_are_listed(self):
        v = o.g5({"503 commit_unconfirmed": {"count": 2}, "418 teapot": {"count": 1}}, {})
        self.assertEqual(v["verdict"], "FAIL")
        self.assertEqual(v["detail"]["others"], {"exchange 503 commit_unconfirmed": 2,
                                                 "exchange 418 teapot": 1})

    def test_amendment_a1_lists_commit_unconfirmed_apart(self):
        v = o.g5({"503 commit_unconfirmed": {"count": 2}}, {"503 commit_unconfirmed": 1},
                 amendment=True)
        self.assertEqual(v["verdict"], "PASS")
        self.assertEqual(v["detail"]["commit_unconfirmed"],
                         {"exchange 503 commit_unconfirmed": 2, "final 503 commit_unconfirmed": 1})


class G5Transport(unittest.TestCase):
    """Amendment A1: a call with no HTTP answer only from the faulted node, during its fault."""

    windows = [{"fault": "pause-node", "node": "n3", "start_ns": 100, "end_ns": 200}]
    finals = {"200": 5, "transport:timeout": 1}

    def call(self, node, start, end):
        return [{"class": "transport:timeout", "node": node, "t_start_ns": start,
                 "t_end_ns": end}]

    def test_the_faulted_node_during_its_fault_is_accepted_and_listed(self):
        v = o.g5({}, self.finals, self.call("n3", 150, 190), self.windows, amendment=True)
        self.assertEqual(v["verdict"], "PASS")
        self.assertEqual(v["detail"]["transport_in_fault_window"], {"pause-node n3": 1})

    def test_a_call_in_flight_when_the_fault_starts_is_accepted(self):
        v = o.g5({}, self.finals, self.call("n3", 50, 120), self.windows, amendment=True)
        self.assertEqual(v["verdict"], "PASS")

    def test_another_node_fails(self):
        v = o.g5({}, self.finals, self.call("n1", 150, 190), self.windows, amendment=True)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertEqual(v["detail"]["transport_refused_count"], 1)

    def test_outside_the_window_fails(self):
        v = o.g5({}, self.finals, self.call("n3", 210, 260), self.windows, amendment=True)
        self.assertEqual(v["verdict"], "FAIL")
        v = o.g5({}, self.finals, self.call("n3", 10, 90), self.windows, amendment=True)
        self.assertEqual(v["verdict"], "FAIL")

    def test_no_recorded_node_fails(self):
        v = o.g5({}, self.finals, self.call(None, 150, 190), self.windows, amendment=True)
        self.assertEqual(v["verdict"], "FAIL")

    def test_without_the_amendment_every_transport_failure_fails(self):
        v = o.g5({}, self.finals, self.call("n3", 150, 190), self.windows)
        self.assertEqual(v["verdict"], "FAIL")

    def test_a_summary_that_disagrees_with_the_request_log_fails(self):
        v = o.g5({}, {"transport:reset": 2}, self.call("n3", 150, 190), self.windows,
                 amendment=True)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertEqual((v["detail"]["summary_transport"], v["detail"]["transport_calls"]),
                         (2, 1))


class G6G7(unittest.TestCase):
    def test_progress(self):
        self.assertEqual(o.g6(0, {"g": 10}, {"n1": 5}, bound_ns=30)["verdict"], "PASS")
        self.assertEqual(o.g6(0, {"g": None}, {"n1": 5}, bound_ns=30)["verdict"], "FAIL")
        self.assertEqual(o.g6(0, {"g": 1}, {"n1": 31}, bound_ns=30)["verdict"], "FAIL")

    def test_adoption(self):
        g1 = {"g": {"verdict": "PASS"}}
        good = {"g": {"exit": 0, "adopt_status": 200, "owner": "n4", "claim": "n4", "epoch": "5",
                      "epoch_before": "4"}}
        self.assertEqual(o.g7_adoption(good, "n4", g1)["verdict"], "PASS")
        same = {"g": {**good["g"], "epoch": "4"}}
        self.assertEqual(o.g7_adoption({"g": {**good["g"], "adopt_status": 409}}, "n4",
                                       g1)["verdict"], "FAIL")
        self.assertEqual(o.g7_adoption(same, "n4", g1)["verdict"], "FAIL")
        self.assertEqual(o.g7_adoption(good, "n4", {"g": {"verdict": "FAIL"}})["verdict"], "FAIL")
        self.assertEqual(o.g7_adoption({}, "n4", {})["verdict"], "FAIL")

    def test_adoption_race(self):
        runs = [{"candidate": "n4", "exit": 0}, {"candidate": "n5", "exit": 0}]
        ok, no = {"status": 200}, {"status": 409, "code": "adoption_not_assigned"}
        race = o.g7_race
        self.assertEqual(race(runs, {"n4": ok, "n5": no}, "n4", "n4")["verdict"], "PASS")
        self.assertEqual(race(runs, {"n4": ok, "n5": ok}, "n4", "n4")["verdict"], "FAIL")
        self.assertEqual(race(runs, {"n4": ok, "n5": no}, "n5", "n5")["verdict"], "FAIL")
        self.assertEqual(race(runs, {"n4": ok, "n5": no}, "n4", None)["verdict"], "FAIL")
        self.assertEqual(race(runs, {"n4": no, "n5": no}, None, None)["verdict"], "FAIL")
        self.assertEqual(race(runs, {"n4": ok, "n5": {"status": 500}}, "n4", "n4")["verdict"],
                         "FAIL")
        other = {"status": 409, "code": "graph_moving"}
        self.assertEqual(race(runs, {"n4": ok, "n5": other}, "n4", "n4")["verdict"], "FAIL")

    def test_summary_takes_the_worst(self):
        s = o.summary([o.verdict("G1", True, {}), o.verdict("G1", None, {}),
                       o.verdict("G2", False, {})])
        self.assertEqual(s, {"gates": {"G1": "INCONCLUSIVE", "G2": "FAIL"}, "verdict": "FAIL"})


class G8(unittest.TestCase):
    TOTAL = {"g": (3, 2)}

    @staticmethod
    def state(v: int, n: int, e: int, t: int = 100) -> dict:
        return {"graph": "g", "state_version": v, "node_count": n, "edge_count": e,
                "t_ns": t, "t_send_ns": t, "t_answer_ns": t + 5}

    EMPTY, COMPLETE = (0, 0, 0), (5, 3, 2)

    def step(self, **kw) -> dict:
        base = {"graph": "g", "action": "import", "phase": None,
                "answers": [{"status": 201, "code": None, "t_send_ns": 10, "t_answer_ns": 20}],
                "allowed": [[201, None]], "expect": "complete",
                "final": self.state(*self.COMPLETE, t=900)}
        return {**base, **kw}

    def kill(self, phase: str, first: dict, after: tuple, resend: bool, **kw) -> dict:
        answers = [{**first, "t_send_ns": 10, "t_answer_ns": 30}]
        if resend:
            answers.append({"status": 201, "code": None, "t_send_ns": 500, "t_answer_ns": 600,
                            "resent": True})
        return self.step(action="import-kill", phase=phase, answers=answers,
                         allowed=[[0, None], [201, None]],
                         after_restart=self.state(*after, t=400), **kw)

    def judge(self, samples, *steps) -> str:
        return o.g8(samples, self.TOTAL, list(steps))["verdict"]

    def test_empty_and_complete_reads_pass(self):
        self.assertEqual(self.judge([self.state(*self.EMPTY, t=5),
                                     self.state(*self.COMPLETE, t=50)], self.step()), "PASS")

    def test_partial_read_fails(self):
        self.assertEqual(self.judge([self.state(3, 3, 0)], self.step()), "FAIL")

    def test_position_without_counts_fails(self):
        self.assertEqual(self.judge([self.state(5, 3, 1)], self.step()), "FAIL")

    def test_answer_not_allowed_fails(self):
        step = self.step(answers=[{"status": 201, "code": "wrong counts [3, 1, '4']"}])
        self.assertEqual(self.judge([self.state(*self.COMPLETE)], step), "FAIL")
        step = self.step(answers=[{"status": 500, "code": "internal"}])
        self.assertEqual(self.judge([self.state(*self.COMPLETE)], step), "FAIL")

    def test_code_specific_allowance(self):
        step = self.step(allowed=[[201, None], [421, "graph_not_owned"]],
                         answers=[{"status": 421, "code": "graph_not_owned (hint n2)"}])
        self.assertEqual(self.judge([self.state(*self.COMPLETE)], step), "FAIL")

    def test_final_not_expected_fails(self):
        self.assertEqual(self.judge([self.state(*self.COMPLETE)], self.step(expect="empty")),
                         "FAIL")
        step = self.step(expect="either", answers=[], final=self.state(*self.EMPTY, t=900))
        self.assertEqual(self.judge([self.state(*self.EMPTY)], step), "PASS")

    def test_refused_and_published(self):
        refused = self.step(action="import-excluded", allowed=[["refused", None]],
                            answers=[{"status": 503, "code": "x"}], expect="unread", final=None)
        self.assertEqual(self.judge([self.state(*self.EMPTY)], refused), "PASS")
        for answers in ([{"status": 201, "code": None}], [{"status": 0, "code": None}]):
            self.assertEqual(self.judge([self.state(*self.EMPTY)],
                                        {**refused, "answers": answers}), "FAIL")
        self.assertEqual(self.judge([self.state(*self.EMPTY)], {**refused, "published": True}),
                         "FAIL")

    def test_unread_final_or_no_sample_is_inconclusive(self):
        self.assertEqual(self.judge([self.state(*self.EMPTY, t=5)], self.step(final=None)),
                         "INCONCLUSIVE")
        self.assertEqual(self.judge([], self.step()), "INCONCLUSIVE")

    # Review of 2026-12-24: each of these passed with the oracle of 7d3f6ae.
    def test_acknowledged_staging_import_lost_then_resent_fails(self):
        step = self.kill("staging", {"status": 201, "code": None}, self.EMPTY, resend=True)
        self.assertEqual(self.judge([self.state(*self.EMPTY, t=5)], step), "FAIL")
        detail = o.g8([self.state(*self.EMPTY, t=5)], self.TOTAL, [step])["detail"]
        self.assertTrue(detail["after_restart_not_expected"][0]["acknowledged"])

    def test_lost_acknowledged_import_stays_fail_beside_faults_not_applied(self):
        step = self.kill("staging", {"status": 201, "code": None}, self.EMPTY, resend=True)
        verdicts = [o.g8([self.state(*self.EMPTY, t=5)], self.TOTAL, [step]),
                    o.verdict("faults applied", None, {"not_applied": ["staging"]})]
        self.assertEqual(o.summary(verdicts)["verdict"], "FAIL")

    def test_cut_upload_published_fails(self):
        step = self.kill("upload", {"status": 0, "code": None}, self.COMPLETE, resend=False)
        self.assertEqual(self.judge([self.state(*self.EMPTY, t=5)], step), "FAIL")

    def test_expected_after_restart_states_pass(self):
        cases = [("upload", {"status": 0, "code": None}, self.EMPTY, True),
                 ("staging", {"status": 0, "code": None}, self.EMPTY, True),
                 ("staging", {"status": 0, "code": None}, self.COMPLETE, False),
                 ("staging", {"status": 201, "code": None}, self.COMPLETE, False),
                 ("after-swap", {"status": 201, "code": None}, self.COMPLETE, False)]
        for phase, first, after, resend in cases:
            with self.subTest(phase=phase, after=after):
                step = self.kill(phase, first, after, resend)
                self.assertEqual(self.judge([self.state(*self.EMPTY, t=5)], step), "PASS")

    def test_after_swap_empty_after_restart_fails(self):
        step = self.kill("after-swap", {"status": 201, "code": None}, self.EMPTY, resend=False)
        self.assertEqual(self.judge([self.state(*self.EMPTY, t=5)], step), "FAIL")

    def test_back_to_empty_after_complete_read_fails(self):
        samples = [self.state(*self.COMPLETE, t=50), self.state(*self.EMPTY, t=60)]
        self.assertEqual(self.judge(samples, self.step()), "FAIL")

    def test_back_to_empty_after_201_fails(self):
        self.assertEqual(self.judge([self.state(*self.EMPTY, t=25)], self.step()), "FAIL")

    def test_overlapping_reads_are_not_compared(self):
        # The empty read was sent before the complete read (or the 201) was answered.
        samples = [self.state(*self.COMPLETE, t=50),
                   {**self.state(*self.EMPTY), "t_ns": 52, "t_send_ns": 52, "t_answer_ns": 70}]
        late = {**self.step()["answers"][0], "t_answer_ns": 60}
        self.assertEqual(self.judge(samples, self.step(answers=[late])), "PASS")

    def test_unread_after_restart_is_inconclusive_even_if_final_is_read(self):
        step = self.kill("staging", {"status": 0, "code": None}, self.EMPTY, resend=True)
        step["after_restart"] = None
        self.assertEqual(self.judge([self.state(*self.EMPTY, t=5)], step), "INCONCLUSIVE")

    def test_read_without_answer_time_is_inconclusive(self):
        read = {k: v for k, v in self.state(*self.COMPLETE).items() if k != "t_answer_ns"}
        self.assertEqual(self.judge([read], self.step()), "INCONCLUSIVE")


S = 1_000_000_000  # one second in nanoseconds


def ev(event: str, node: str, t_s: float, graph: str = "g", epoch: int = 5) -> dict:
    return {"event": event, "node": node, "graph": graph, "epoch": epoch, "t_ns": int(t_s * S)}


def acked(node: str, t_ack_ns: int, t_send_ns: int = None, moving: int = 0) -> dict:
    """An acknowledged write of graph ``g``, sent 10 ms before its answer unless given."""
    return {"graph": "g", "status": "acked", "node_name": node, "t_ack_ns": int(t_ack_ns),
            "t_send_ns": int(t_ack_ns - 0.01 * S if t_send_ns is None else t_send_ns),
            "moving": moving}


def answer(node: str, t_start_s: float, t_end_s: float = None, kind: str = "read") -> dict:
    """A 200 answer of graph ``g`` by ``node``, read 1 ms after its first send unless given."""
    end = t_start_s + 0.001 if t_end_s is None else t_end_s
    return {"kind": kind, "node": node, "t_start_ns": int(t_start_s * S),
            "t_end_ns": int(end * S)}


# Real audit lines. The adoption line is copied from an F8 development run's node log
# (2026-12-24); the move_start line from F7's on 4c8fae8. No run has logged move_abort yet:
# its line is the move_start line with the event and reason of source.rs (4c8fae8, lines
# 650-656), which logs it through the same builder with a graph and an epoch and no revision.
REAL_ADOPTION = ('\x1b[2m2026-12-24T15:10:37.878281Z\x1b[0m \x1b[32m INFO\x1b[0m '
                 '\x1b[2mknotrel::audit::cluster\x1b[0m\x1b[2m:\x1b[0m cluster audit event '
                 '\x1b[3mevent\x1b[0m\x1b[2m=\x1b[0m"adoption" \x1b[3mnode\x1b[0m\x1b[2m=\x1b[0mn4 '
                 '\x1b[3mgraph\x1b[0m\x1b[2m=\x1b[0m"g_d371fb98-e2df-4c81-a8b1-0531474cab16" '
                 '\x1b[3mepoch\x1b[0m\x1b[2m=\x1b[0m2 \x1b[3mrevision\x1b[0m\x1b[2m=\x1b[0m37 '
                 '\x1b[3moutcome\x1b[0m\x1b[2m=\x1b[0m"applied" \x1b[3mreason\x1b[0m\x1b[2m=\x1b[0m'
                 '"adopted a copy of a lost owner\'s graph"')
REAL_MOVE_START = ('\x1b[2m2026-12-24T20:00:35.628659Z\x1b[0m \x1b[32m INFO\x1b[0m '
                   '\x1b[2mknotrel::audit::cluster\x1b[0m\x1b[2m:\x1b[0m cluster audit event '
                   '\x1b[3mevent\x1b[0m\x1b[2m=\x1b[0m"move_start" \x1b[3mnode\x1b[0m\x1b[2m=\x1b[0mn2 '
                   '\x1b[3mgraph\x1b[0m\x1b[2m=\x1b[0m"g_12c9fc10-5e4d-438e-b8f0-f045095aec60" '
                   '\x1b[3mepoch\x1b[0m\x1b[2m=\x1b[0m1 \x1b[3moutcome\x1b[0m\x1b[2m=\x1b[0m"applied" '
                   '\x1b[3mreason\x1b[0m\x1b[2m=\x1b[0m"migration record opened by the source for the '
                   'destination"')
MOVE_ABORT = REAL_MOVE_START.replace('"move_start"', '"move_abort"').replace(
    "migration record opened by the source for the destination",
    "the move ended without a commit; the source keeps or lost the graph")


class MoveEventsFromLog(unittest.TestCase):
    def test_real_lines_parse(self):
        got = o.move_events_from_log("\n".join([REAL_ADOPTION, REAL_MOVE_START, MOVE_ABORT]))
        self.assertEqual([(e["event"], e["node"], e["epoch"]) for e in got],
                         [("adoption", "n4", 2), ("move_start", "n2", 1),
                          ("move_abort", "n2", 1)])
        self.assertEqual(got[0]["graph"], "g_d371fb98-e2df-4c81-a8b1-0531474cab16")

    def test_refused_events_are_not_parsed(self):
        refused = REAL_ADOPTION.replace('"applied"', '"refused"')
        self.assertEqual(o.move_events_from_log(refused), [])


class F11Landing(unittest.TestCase):
    WATCH = [{"t_ns": 1 * S, "revision": 10, "state": "copying"},
             {"t_ns": 2 * S, "revision": 11, "state": "cutover"}]
    AFTER = {"state": "cutover"}

    def land(self, watch=None, t_kill=2.01, after=None, events=()):
        return o.f11_landing(self.WATCH if watch is None else watch, int(t_kill * S),
                             self.AFTER if after is None else after, list(events), "g")

    def test_kill_in_cutover_lands(self):
        landing = self.land()
        self.assertTrue(landing["landed"], landing)
        self.assertEqual(landing["t_cutover_ns"], 2 * S)

    def test_kill_before_cutover_does_not_land(self):
        self.assertFalse(self.land(t_kill=1.5, after={"state": "copying"})["landed"])

    def test_kill_after_commit_does_not_land(self):
        watch = self.WATCH + [{"t_ns": int(2.005 * S), "revision": 12, "state": "committed"}]
        self.assertFalse(self.land(watch=watch, after={"state": "committed"})["landed"])

    def test_commit_in_flight_at_the_kill_does_not_land(self):
        # The last transition before the kill is the cutover, but a commit sent before the
        # kill applied afterwards: the record is committed 1 s later.
        self.assertFalse(self.land(after={"state": "committed"})["landed"])
        # Or the record is gone 1 s later.
        self.assertFalse(o.f11_landing(self.WATCH, int(2.01 * S), None, [], "g")["landed"])

    def test_takeover_logged_before_the_kill_does_not_land(self):
        events = [ev("move_takeover", "n2", 2.005)]
        self.assertFalse(self.land(events=events)["landed"])
        self.assertTrue(self.land(events=[ev("move_takeover", "n2", 2.005, graph="h")])["landed"])

    def test_migration_view_drops_the_token(self):
        value = {"v": 1, "kind": "migration", "token": "ab" * 32,
                 "record": {"v": 1, "graph": "g", "source": "n1", "destination": "n2",
                            "epoch": 5, "state": "cutover", "position": 99}}
        view = o.migration_view(value)
        self.assertNotIn("token", view)
        self.assertNotIn("ab" * 32, str(view))
        self.assertEqual(view["state"], "cutover")
        self.assertIsNone(o.migration_view({"kind": "claim"}))

    def test_applied_needs_a_landed_try_and_a_write_just_before(self):
        landed = {"graph": "g", "landing": {"landed": True, "reasons": []}}
        missed = {"graph": "h", "landing": {"landed": False, "reasons": ["x"]}}
        ack = {"graph": "g", "status": "acked", "t_ack_ns": int(1.5 * S)}
        self.assertEqual(o.f11_applied("F11-S", [missed], [ack], "g", 2 * S)["verdict"],
                         "INCONCLUSIVE")
        self.assertEqual(o.f11_applied("F11-S", [landed], [], "g", 2 * S)["verdict"],
                         "INCONCLUSIVE")
        old = {**ack, "t_ack_ns": int(-0.5 * S)}
        self.assertEqual(o.f11_applied("F11-S", [landed], [old], "g", 2 * S)["verdict"],
                         "INCONCLUSIVE")
        other = {**ack, "graph": "h"}
        self.assertEqual(o.f11_applied("F11-S", [landed], [other], "g", 2 * S)["verdict"],
                         "INCONCLUSIVE")
        self.assertEqual(o.f11_applied("F11-S", [missed, landed], [ack], "g", 2 * S)["verdict"],
                         "PASS")


class G7SourceLost(unittest.TestCase):
    def case(self, **kw) -> dict:
        base = {"graph": "g", "source": "n1", "destination": "n2", "adopter": "n4",
                "epoch_move": 5, "t_kill_ns": 10 * S,
                "early_adopt": {"status": 409, "code": "adoption_not_assigned"},
                "assign": {"exit": 0, "lines": {"lost_owner": "n1", "excluded": "complete"},
                           "t_start_ns": 20 * S, "t_end_ns": 31 * S},
                "adopt": {"status": 200}, "second_adopt": {"status": 409},
                "final": {"owner": "n4", "claim": "n4", "epoch": 6, "move": None},
                "destination_stats": 421,
                "events": [ev("claim", "n1", 1), ev("adoption", "n4", 32, epoch=6)],
                "served": [answer("n1", 9), answer("n4", 33)]}
        return {**base, **kw}

    def verdict(self, **kw) -> str:
        return o.g7_source_lost(self.case(**kw))["verdict"]

    def test_expected_case_passes(self):
        self.assertEqual(self.verdict(), "PASS")

    def test_adoption_before_the_exclusion_fails(self):
        self.assertEqual(self.verdict(early_adopt={"status": 200}), "FAIL")

    def test_assignment_without_complete_exclusion_fails(self):
        self.assertEqual(self.verdict(assign={"exit": 0, "lines": {"lost_owner": "n1"}}), "FAIL")
        self.assertEqual(self.verdict(assign={"exit": 1, "lines": {
            "lost_owner": "n1", "excluded": "complete"}}), "FAIL")
        self.assertEqual(self.verdict(assign={"exit": 0, "lines": {
            "lost_owner": "n2", "excluded": "complete"}}), "FAIL")

    def test_failed_adopt_fails(self):
        self.assertEqual(self.verdict(adopt={"status": 409}), "FAIL")

    def test_destination_taking_over_after_the_kill_fails(self):
        events = self.case()["events"] + [ev("move_takeover", "n2", 11, epoch=6)]
        self.assertEqual(self.verdict(events=events), "FAIL")

    def test_any_other_claim_after_the_kill_fails(self):
        events = self.case()["events"] + [ev("claim", "n3", 40, epoch=7)]
        self.assertEqual(self.verdict(events=events), "FAIL")

    def test_adopter_taking_the_graph_before_the_assignment_fails(self):
        events = self.case()["events"] + [ev("claim", "n4", 15, epoch=6)]
        self.assertEqual(self.verdict(events=events), "FAIL")

    def test_second_adopt_accepted_fails(self):
        self.assertEqual(self.verdict(second_adopt={"status": 200}), "FAIL")

    def test_epoch_not_above_the_move_fails(self):
        self.assertEqual(self.verdict(final={"owner": "n4", "claim": "n4", "epoch": 5,
                                             "move": None}), "FAIL")

    def test_catalog_still_showing_the_move_fails(self):
        self.assertEqual(self.verdict(final={"owner": "n4", "claim": "n4", "epoch": 6,
                                             "move": {"destination": "n2"}}), "FAIL")

    def test_wrong_owner_or_claim_fails(self):
        self.assertEqual(self.verdict(final={"owner": "n4", "claim": None, "epoch": 6,
                                             "move": None}), "FAIL")

    def test_destination_still_serving_fails(self):
        self.assertEqual(self.verdict(destination_stats=200), "FAIL")

    def test_missing_field_is_inconclusive(self):
        self.assertEqual(self.verdict(second_adopt=None), "INCONCLUSIVE")

    def test_reads_served_by_the_source_before_the_kill_pass(self):
        served = [answer("n1", 9), answer("n4", 33)]
        self.assertEqual(self.verdict(served=served), "PASS")

    def test_read_served_by_the_destination_fails(self):
        self.assertEqual(self.verdict(served=[answer("n2", 9.5)]), "FAIL")

    def test_read_served_by_another_node_after_the_kill_fails(self):
        self.assertEqual(self.verdict(served=[answer("n3", 12)]), "FAIL")

    def test_read_served_by_the_adopter_before_the_assignment_fails(self):
        self.assertEqual(self.verdict(served=[answer("n4", 15)]), "FAIL")

    def test_call_sent_before_the_kill_answered_early_by_the_adopter_fails(self):
        # First send before the kill (a resend reached n4), answer read before the end of
        # the assignment: judged by the answer, not by the first send.
        self.assertEqual(self.verdict(served=[answer("n4", 9, 25)]), "FAIL")

    def test_call_sent_before_the_kill_answered_by_another_node_fails(self):
        self.assertEqual(self.verdict(served=[answer("n3", 9, 9.5)]), "FAIL")

    def test_answer_in_transit_from_the_source_passes(self):
        self.assertEqual(self.verdict(served=[answer("n1", 9.99, 10.02), answer("n4", 33)]),
                         "PASS")

    def test_no_answered_call_is_inconclusive(self):
        self.assertEqual(self.verdict(served=[]), "INCONCLUSIVE")

    def test_assignment_shorter_than_the_exclusion_wait_fails(self):
        assign = {"exit": 0, "lines": {"lost_owner": "n1", "excluded": "complete"},
                  "t_start_ns": 20 * S, "t_end_ns": 25 * S}
        self.assertEqual(self.verdict(assign=assign, served=[answer("n1", 9)],
                                      events=[ev("claim", "n1", 1),
                                              ev("adoption", "n4", 26, epoch=6)]), "FAIL")

    def test_adopter_taking_the_graph_during_the_assignment_fails(self):
        events = self.case()["events"] + [ev("adoption", "n4", 25, epoch=6)]
        self.assertEqual(self.verdict(events=events), "FAIL")


class G7DestinationLost(unittest.TestCase):
    def case(self, **kw) -> dict:
        base = {"graph": "g", "source": "n1", "destination": "n2", "epoch_move": 5,
                "t_cutover_ns": 10 * S, "t_kill_ns": int(10.01 * S), "t_restart_ns": 25 * S,
                "watch": [{"t_ns": 10 * S, "state": "cutover"},
                          {"t_ns": int(15.3 * S), "state": "aborted"}],
                "events": [ev("move_abort", "n1", 15.4)],
                "final": {"owner": "n1", "claim": "n1", "epoch": 5, "move": None},
                "acks": [acked("n1", int(9.5 * S)),
                         acked("n1", int(20.2 * S))],
                "t_load_end_ns": 60 * S,
                "served": [answer("n1", 9), answer("n1", 20)]}
        return {**base, **kw}

    def verdict(self, **kw) -> str:
        return o.g7_destination_lost(self.case(**kw))["verdict"]

    def test_expected_case_passes(self):
        self.assertEqual(self.verdict(), "PASS")

    def test_commit_fails(self):
        self.assertEqual(self.verdict(events=[ev("move_abort", "n1", 15.4),
                                              ev("move_commit", "n1", 10.5)]), "FAIL")
        watch = [{"t_ns": 10 * S, "state": "cutover"}, {"t_ns": 11 * S, "state": "committed"}]
        self.assertEqual(self.verdict(watch=watch), "FAIL")

    def test_no_abort_fails(self):
        self.assertEqual(self.verdict(events=[]), "FAIL")

    def test_late_abort_fails(self):
        self.assertEqual(self.verdict(events=[ev("move_abort", "n1", 16.3)]), "FAIL")

    def test_abort_by_another_node_does_not_count(self):
        self.assertEqual(self.verdict(events=[ev("move_abort", "n2", 15.4)]), "FAIL")

    def test_new_claim_after_the_kill_fails(self):
        events = [ev("move_abort", "n1", 15.4), ev("claim", "n1", 15.5, epoch=6)]
        self.assertEqual(self.verdict(events=events), "FAIL")

    def test_epoch_changed_or_wrong_owner_fails(self):
        self.assertEqual(self.verdict(final={"owner": "n1", "epoch": 6, "move": None}), "FAIL")
        self.assertEqual(self.verdict(final={"owner": "n2", "epoch": 5, "move": None}), "FAIL")
        # A3: a move still open at the end is inconclusive, never a pass.
        self.assertEqual(self.verdict(final={"owner": "n1", "claim": "n1", "epoch": 5,
                                             "move": {"state": "cutover"}}), "INCONCLUSIVE")

    def test_destination_acknowledging_after_the_cutover_fails(self):
        acks = self.case()["acks"] + [acked("n2", int(10.2 * S))]
        self.assertEqual(self.verdict(acks=acks), "FAIL")

    def test_late_first_write_fails(self):
        acks = [acked("n1", int(21.6 * S))]
        self.assertEqual(self.verdict(acks=acks), "FAIL")

    def test_no_write_while_the_load_kept_writing_fails(self):
        self.assertEqual(self.verdict(acks=[]), "FAIL")

    def test_no_write_because_the_load_stopped_is_inconclusive(self):
        self.assertEqual(self.verdict(acks=[], t_load_end_ns=18 * S), "INCONCLUSIVE")

    def test_read_served_by_the_destination_fails(self):
        served = [{"kind": "read", "node": "n2", "t_start_ns": int(9.9 * S),
                   "t_end_ns": int(9.91 * S)}]
        self.assertEqual(self.verdict(served=served), "FAIL")

    def test_reads_served_by_the_source_in_the_cutover_pass(self):
        served = [{"kind": "read", "node": "n1", "t_start_ns": int(12 * S),
                   "t_end_ns": int(12.01 * S)}]
        self.assertEqual(self.verdict(served=served), "PASS")

    def test_late_answer_of_a_write_admitted_before_the_cutover_fails(self):
        # Sent at 9.9 s (admitted before the cutover), answer read at 10.3 s: it does not
        # show that the source serves again, and nothing follows while the load writes.
        acks = [acked("n1", 9.5 * S), acked("n1", 10.3 * S, t_send_ns=9.9 * S)]
        self.assertEqual(self.verdict(acks=acks), "FAIL")

    def test_write_refused_with_graph_moving_then_acknowledged_passes(self):
        acks = [acked("n1", 9.5 * S), acked("n1", 15.5 * S, t_send_ns=9.9 * S, moving=1)]
        self.assertEqual(self.verdict(acks=acks), "PASS")

    def test_claim_held_by_another_node_fails(self):
        self.assertEqual(self.verdict(final={"owner": "n1", "claim": "n2", "epoch": 5,
                                             "move": None}), "FAIL")

    def test_no_answered_call_is_inconclusive(self):
        self.assertEqual(self.verdict(served=[]), "INCONCLUSIVE")

    def test_write_resumed_just_before_the_abort_line_passes(self):
        acks = [acked("n1", int(15.35 * S))]
        self.assertEqual(self.verdict(acks=acks), "PASS")


# --- Amendment A3 (approved 2026-12-25): real rows and lines of the 63019b9 development runs ---------
# F11-S seed 11 (etcd 3.6.5, 2026-12-25): the source n3 was killed in the cutover; the four
# calls below were in flight and ran to the probe's 30 s deadline through live nodes while
# their graphs had no owner (adoption by n4 at +70 s). Rows copied from load-main and
# load-extra-1 requests.csv, claims from claims.json, the window from record.json.
F11S_NODES = ["n1", "n2", "n3"]
F11S_MAIN = ["g_705f29ab-0a6d-4513-88df-1e98b01f5d8c", "g_c1f6e627-bbe5-402d-8ff1-350623625cb8",
             "g_e5b2c556-4e4c-486f-9911-fe7d6f0533c9", "g_46951fca-0a14-42a8-9473-89f57b4bf45e",
             "g_5071b731-c5a2-41ce-a4c0-2bfabebb65e6", "g_f11a68b1-6f77-42ad-ad61-d1fbfcb6b9fb"]
F11S_MOVED = F11S_MAIN[5]
F11S_HEADER = ("kind,graph,t_start_ns,lat_ns,status,class,node,hops,moving,moving_wait_ns,"
               "unavailable,resends,unreachable,version,measured,target")
F11S_MAIN_ROWS = [
    "read,2,1798184394917602000,30000458042,0,deadline after unreachable:connect "
    "127.0.0.1:61468: Connection refused (os error 61),-1,83,0,0,191,0,83,,1,0",
    "read,2,1798184394917318000,30000776334,0,deadline after unreachable:connect "
    "127.0.0.1:61468: Connection refused (os error 61),-1,83,0,0,191,0,83,,1,0",
    "read,5,1798184394919641000,30000978417,0,deadline after transport:timeout,-1,83,0,0,193,1,"
    "83,,1,1"]
F11S_EXTRA_ROWS = [
    "write,0,1798184394908986000,30002812333,0,deadline after transport:timeout,-1,35,1,"
    "5002352583,192,1,35,,1,1"]
F11S_WINDOWS = [{"fault": "cutover-kill", "node": "n3", "start_ns": 1798184394918853000,
                 "end_ns": 1798184454771675000}]
F11S_CLAIMS = [
    {"epoch": 1, "event": "claim", "graph": F11S_MAIN[2], "node": "n3", "t_ns": 1798184384872782000},
    {"epoch": 1, "event": "create", "graph": F11S_MAIN[2], "node": "n3", "t_ns": 1798184384939383000},
    {"epoch": 1, "event": "claim", "graph": F11S_MOVED, "node": "n3", "t_ns": 1798184385192903000},
    {"epoch": 1, "event": "create", "graph": F11S_MOVED, "node": "n3", "t_ns": 1798184385260656000},
    {"epoch": 2, "event": "adoption", "graph": F11S_MOVED, "node": "n4", "t_ns": 1798184465242269000},
    {"epoch": 2, "event": "adoption", "graph": F11S_MAIN[2], "node": "n4", "t_ns": 1798184475724715000}]


def f11s_calls(main_rows=None, extra_rows=None):
    """The F11-S rows through the driver's own parser."""
    import run_l2q_l4 as l4
    out = []
    with tempfile.TemporaryDirectory() as tmp:
        for rows, graphs in ((main_rows or F11S_MAIN_ROWS, F11S_MAIN),
                             (extra_rows or F11S_EXTRA_ROWS, [F11S_MOVED])):
            path = Path(tmp) / "requests.csv"
            path.write_text("\n".join([F11S_HEADER, *rows]) + "\n")
            out += l4.transport_calls(path, F11S_NODES, graphs)
    return out


class G5OwnerlessGraph(unittest.TestCase):
    def verdict(self, calls=None, windows=F11S_WINDOWS, claims=F11S_CLAIMS, ownerless=True):
        calls = f11s_calls() if calls is None else calls
        return o.g5({}, {"transport": len(calls)}, calls, windows, amendment=True,
                    ownerless=ownerless, claims=claims)

    def test_parser_reads_last_target_and_graph(self):
        calls = f11s_calls()
        self.assertEqual([(c["node"], c["graph"]) for c in calls],
                         [("n1", F11S_MAIN[2]), ("n1", F11S_MAIN[2]), ("n2", F11S_MOVED),
                          ("n2", F11S_MOVED)])

    def test_the_recorded_f11s_calls_are_admitted_and_listed_apart(self):
        v = self.verdict()
        self.assertEqual(v["verdict"], "PASS")
        self.assertEqual(v["detail"]["transport_ownerless_graph"], {
            f"cutover-kill last_target=n1 owner=n3 graph={F11S_MAIN[2]}": 2,
            f"cutover-kill last_target=n2 owner=n3 graph={F11S_MOVED}": 2})
        self.assertEqual(v["detail"]["transport_in_fault_window"], {})

    def test_the_recorded_calls_fail_without_the_rule(self):
        self.assertEqual(self.verdict(ownerless=False)["verdict"], "FAIL")

    def test_scenarios_with_an_ownerless_graph(self):
        self.assertEqual(o.G5_OWNERLESS_SCENARIOS, ("F8", "F9", "F11-S"))

    def test_a_call_ended_by_a_reset_not_the_deadline_fails(self):
        row = F11S_MAIN_ROWS[2].replace("deadline after transport:timeout",
                                        "transport:connection reset")
        self.assertEqual(self.verdict(calls=f11s_calls(main_rows=[row]))["verdict"], "FAIL")

    def test_a_call_outside_the_window_fails(self):
        windows = [{**F11S_WINDOWS[0], "start_ns": 1798184424930000000}]
        calls = f11s_calls(main_rows=[F11S_MAIN_ROWS[0]], extra_rows=[F11S_EXTRA_ROWS[0]])
        calls = [c for c in calls if c["graph"] == F11S_MAIN[2]]
        self.assertEqual(self.verdict(calls=calls, windows=windows)["verdict"], "FAIL")

    def test_a_graph_owned_by_another_node_fails(self):
        claims = [{**e, "node": "n1"} for e in F11S_CLAIMS if e["event"] != "adoption"]
        self.assertEqual(self.verdict(claims=claims)["verdict"], "FAIL")

    def test_a_graph_claimed_by_another_node_before_the_call_ended_fails(self):
        claims = F11S_CLAIMS + [{"epoch": 2, "event": "adoption", "graph": F11S_MAIN[2],
                                 "node": "n4", "t_ns": 1798184420000000000}]
        calls = [c for c in f11s_calls() if c["graph"] == F11S_MAIN[2]]
        self.assertEqual(self.verdict(calls=calls, claims=claims)["verdict"], "FAIL")

    def test_a_call_with_no_recorded_last_target_fails(self):
        row = F11S_MAIN_ROWS[2].rsplit(",", 1)[0] + ",-1"
        calls = f11s_calls(main_rows=[row])
        calls = [c for c in calls if c["node"] is None]
        self.assertEqual(len(calls), 1)
        self.assertEqual(self.verdict(calls=calls)["verdict"], "FAIL")

    def test_no_claim_record_fails(self):
        self.assertEqual(self.verdict(claims=[])["verdict"], "FAIL")

    def test_the_error_text_is_not_used(self):
        # The address in the class names the dead node; the owner comes from the claims.
        claims = [{**e, "node": "n2"} for e in F11S_CLAIMS if e["event"] != "adoption"]
        calls = [c for c in f11s_calls() if "61468" in c["class"]]
        self.assertEqual(self.verdict(calls=calls, claims=claims)["verdict"], "FAIL")


# F11-D seed 11 (etcd 3.6.5, 2026-12-25): the destination n2 was killed in the cutover and
# restarted; the pending request was carried out again and committed. Audit lines copied
# from the node logs; times from record.json.
F11D_GRAPH = "g_820dc213-df80-4c99-8860-33bf9dc99aa9"


def _audit(ts, event, node, epoch, reason):
    return ("\x1b[2m" + ts + "\x1b[0m \x1b[32m INFO\x1b[0m \x1b[2mknotrel::audit::cluster\x1b[0m"
            "\x1b[2m:\x1b[0m cluster audit event \x1b[3mevent\x1b[0m\x1b[2m=\x1b[0m\"" + event
            + "\" \x1b[3mnode\x1b[0m\x1b[2m=\x1b[0m" + node + " \x1b[3mgraph\x1b[0m\x1b[2m=\x1b[0m\""
            + F11D_GRAPH + "\" \x1b[3mepoch\x1b[0m\x1b[2m=\x1b[0m" + str(epoch)
            + " \x1b[3moutcome\x1b[0m\x1b[2m=\x1b[0m\"applied\" \x1b[3mreason\x1b[0m\x1b[2m=\x1b[0m\""
            + reason + "\"")


F11D_LINES = [
    _audit("2026-12-25T07:41:42.692299Z", "move_start", "n2", 1,
           "migration record opened by the source for the destination"),
    _audit("2026-12-25T07:41:48.071930Z", "move_abort", "n1", 1,
           "the move ended without a commit; the source keeps or lost the graph"),
    _audit("2026-12-25T07:41:59.447691Z", "move_start", "n2", 1,
           "migration record opened by the source for the destination"),
    _audit("2026-12-25T07:42:01.533250Z", "move_commit", "n1", 1,
           "the move committed; the source released its claim"),
    _audit("2026-12-25T07:42:01.853355Z", "move_takeover", "n2", 2,
           "the destination claimed the moved graph"),
]
F11D_KILL = 1798184502930292000
F11D_CUT = 1798184502930177000
F11D_RESTART = F11D_KILL + 15_000_000_000  # the driver's earliest restart (not recorded then)
T_COMMIT = 1798184521533250000
T_TAKE = 1798184521853355000


class G7DestinationLostResumedReal(unittest.TestCase):
    def case(self, **kw) -> dict:
        events = o.move_events_from_log("\n".join(F11D_LINES))
        base = {"graph": F11D_GRAPH, "source": "n1", "destination": "n2", "epoch_move": 1,
                "t_cutover_ns": F11D_CUT, "t_kill_ns": F11D_KILL, "t_restart_ns": F11D_RESTART,
                "watch": [{"t_ns": F11D_CUT - 248_000_000, "state": "copying"},
                          {"t_ns": F11D_CUT, "state": "cutover"}],
                "events": events,
                "final": {"owner": "n2", "claim": "n2", "epoch": "2", "move": None},
                "acks": [acked("n1", F11D_KILL + 5.9 * S, F11D_KILL + 5.8 * S),
                         acked("n1", T_COMMIT - 0.5 * S),
                         acked("n2", F11D_KILL + 23.216664 * S)],
                "t_load_end_ns": F11D_KILL + 60 * S,
                "served": [answer("n1", (F11D_KILL + 6 * S) / S),
                           {"kind": "write", "node": "n2", "t_start_ns": F11D_KILL + 18154586000,
                            "t_end_ns": F11D_KILL + 23216702375}]}
        acks = kw.pop("acks", None)
        base = {**base, **kw}
        if acks is not None:
            base["acks"] = acks
        for a in base["acks"]:
            a["graph"] = F11D_GRAPH
        return base

    def verdict(self, **kw) -> dict:
        return o.g7_destination_lost(self.case(**kw))

    def test_the_recorded_run_passes_as_resumed(self):
        v = self.verdict()
        self.assertEqual(v["verdict"], "PASS", v["detail"])
        self.assertEqual(v["detail"]["outcome"], "resumed")
        self.assertAlmostEqual(v["detail"]["abort_s"], 5.141753, places=6)

    def test_a_commit_before_the_restart_fails(self):
        events = self.case()["events"] + [{"t_ns": F11D_KILL + 3 * S, "event": "move_commit",
                                           "graph": F11D_GRAPH, "node": "n1", "epoch": 1}]
        self.assertEqual(self.verdict(events=events)["verdict"], "FAIL")

    def test_two_later_moves_fail(self):
        extra = o.move_events_from_log("\n".join([
            _audit("2026-12-25T07:42:10.000000Z", "move_start", "n2", 2, "again")]))
        self.assertEqual(self.verdict(events=self.case()["events"] + extra)["verdict"], "FAIL")

    def test_a_takeover_without_a_commit_fails(self):
        events = [e for e in self.case()["events"] if e["event"] != "move_commit"]
        self.assertEqual(self.verdict(events=events)["verdict"], "FAIL")

    def test_a_takeover_at_another_epoch_fails(self):
        events = [{**e, "epoch": 3} if e["event"] == "move_takeover" else e
                  for e in self.case()["events"]]
        self.assertEqual(self.verdict(events=events)["verdict"], "FAIL")

    def test_an_answer_by_the_destination_before_its_takeover_fails(self):
        served = self.case()["served"] + [{"kind": "read", "node": "n2",
                                           "t_start_ns": T_COMMIT, "t_end_ns": T_TAKE - 1000}]
        self.assertEqual(self.verdict(served=served)["verdict"], "FAIL")

    def test_an_answer_by_the_destination_before_the_restart_fails(self):
        served = self.case()["served"] + [{"kind": "read", "node": "n2",
                                           "t_start_ns": F11D_KILL + S,
                                           "t_end_ns": F11D_KILL + 2 * S}]
        self.assertEqual(self.verdict(served=served)["verdict"], "FAIL")

    def test_a_source_write_sent_after_its_commit_fails(self):
        acks = self.case()["acks"] + [acked("n1", T_COMMIT + 0.2 * S, T_COMMIT + 0.1 * S)]
        self.assertEqual(self.verdict(acks=acks)["verdict"], "FAIL")

    def test_a_third_node_answer_or_claim_fails(self):
        served = self.case()["served"] + [answer("n3", (F11D_KILL + 30 * S) / S)]
        self.assertEqual(self.verdict(served=served)["verdict"], "FAIL")
        events = self.case()["events"] + [{"t_ns": T_TAKE + S, "event": "claim",
                                           "graph": F11D_GRAPH, "node": "n3", "epoch": 3}]
        self.assertEqual(self.verdict(events=events)["verdict"], "FAIL")

    def test_the_wrong_final_catalog_fails(self):
        self.assertEqual(self.verdict(final={"owner": "n1", "claim": "n1", "epoch": "1",
                                             "move": None})["verdict"], "FAIL")

    def test_a_move_still_open_at_the_end_is_inconclusive(self):
        events = [e for e in self.case()["events"]
                  if e["event"] not in ("move_commit", "move_takeover")]
        v = self.verdict(events=events, final={"owner": "n1", "claim": "n1", "epoch": "1",
                                               "move": {"state": "copying"}},
                         served=self.case()["served"][:1], acks=self.case()["acks"][:2])
        self.assertEqual(v["verdict"], "INCONCLUSIVE", v["detail"])

    def open_case(self):
        """The recorded run cut after the second move_start, with the move still open."""
        events = [e for e in self.case()["events"]
                  if e["event"] not in ("move_commit", "move_takeover")]
        return dict(events=events, final={"owner": "n1", "claim": "n1", "epoch": "1",
                                          "move": {"state": "copying"}},
                    served=self.case()["served"][:1], acks=self.case()["acks"][:2])

    def test_an_open_move_with_a_third_node_claim_fails(self):
        kw = self.open_case()
        kw["events"] = kw["events"] + [{"t_ns": T_COMMIT, "event": "claim", "graph": F11D_GRAPH,
                                        "node": "n3", "epoch": 2}]
        self.assertEqual(self.verdict(**kw)["verdict"], "FAIL")

    def test_an_open_move_with_two_commits_fails(self):
        kw = self.open_case()
        commit = {"event": "move_commit", "graph": F11D_GRAPH, "node": "n1", "epoch": 1}
        kw["events"] = kw["events"] + [{**commit, "t_ns": T_COMMIT},
                                       {**commit, "t_ns": T_COMMIT + S}]
        self.assertEqual(self.verdict(**kw)["verdict"], "FAIL")

    def test_an_open_move_after_one_commit_is_inconclusive(self):
        kw = self.open_case()
        kw["events"] = kw["events"] + [{"t_ns": T_COMMIT, "event": "move_commit",
                                        "graph": F11D_GRAPH, "node": "n1", "epoch": 1}]
        self.assertEqual(self.verdict(**kw)["verdict"], "INCONCLUSIVE")

    def test_an_open_move_with_a_destination_answer_fails(self):
        kw = self.open_case()
        kw["served"] = kw["served"] + [{"kind": "read", "node": "n2", "t_start_ns": T_COMMIT,
                                        "t_end_ns": T_COMMIT + 1000}]
        self.assertEqual(self.verdict(**kw)["verdict"], "FAIL")

    def test_a_later_move_that_ended_without_a_commit_fails(self):
        # Neither kept nor resumed: a second move started after the restart and ended
        # without a commit while no fault was active; it needs an explanation, not a pass.
        kw = self.open_case()
        kw["final"] = {"owner": "n1", "claim": "n1", "epoch": "1", "move": None}
        self.assertEqual(self.verdict(**kw)["verdict"], "FAIL")

    def test_a_source_answer_first_sent_after_the_takeover_fails(self):
        served = self.case()["served"] + [{"kind": "read", "node": "n1",
                                           "t_start_ns": T_TAKE + 1000,
                                           "t_end_ns": T_TAKE + 2000}]
        self.assertEqual(self.verdict(served=served)["verdict"], "FAIL")

    def test_a_source_answer_sent_before_the_takeover_and_read_after_passes(self):
        served = self.case()["served"] + [{"kind": "read", "node": "n1",
                                           "t_start_ns": T_TAKE - 1000,
                                           "t_end_ns": T_TAKE + 2000}]
        self.assertEqual(self.verdict(served=served)["verdict"], "PASS")

    def test_kept_after_the_restart_passes(self):
        events = [e for e in self.case()["events"] if e["t_ns"] < F11D_RESTART]
        v = self.verdict(events=events, final={"owner": "n1", "claim": "n1", "epoch": "1",
                                               "move": None},
                         served=self.case()["served"][:1], acks=self.case()["acks"][:2])
        self.assertEqual((v["verdict"], v["detail"]["outcome"]), ("PASS", "kept"), v["detail"])

    def test_kept_with_a_destination_answer_after_the_restart_fails(self):
        events = [e for e in self.case()["events"] if e["t_ns"] < F11D_RESTART]
        v = self.verdict(events=events, final={"owner": "n1", "claim": "n1", "epoch": "1",
                                               "move": None},
                         acks=self.case()["acks"][:2])
        self.assertEqual(v["verdict"], "FAIL")

    def test_missing_restart_time_is_inconclusive(self):
        self.assertEqual(self.verdict(t_restart_ns=None)["verdict"], "INCONCLUSIVE")

if __name__ == "__main__":
    unittest.main()
