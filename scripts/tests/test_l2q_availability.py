"""Amendment A4 of the 1.8.0 layout-2 qualification (approved 2026-12-26): F3's peers-only
cuts and its wait until every member is heard (A4.2), and the availability gate of F3 and F7
(A4.1). Pure tests: no etcd, no server."""

import random
import subprocess
import sys
import time
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import l2q_cluster as h  # noqa: E402
import l2q_oracle as o  # noqa: E402
import run_l2q_l4 as l4  # noqa: E402

S = 1_000_000_000
NODES = ["n1", "n2", "n3"]


def cut(**kw):
    """One whole cut of e2 from 100 s to 120 s, every member heard before it; n2 used e2."""
    base = {"member": 2, "kind": "whole", "t_on_ns": 100 * S, "t_cut_ns": 100 * S + S // 2,
            "t_off_ns": 120 * S, "heard_at_start": True,
            "connections": {"n1": "e1", "n2": "e2", "n3": "e3"}}
    base.update(kw)
    return base


def ready_ok(start=99, end=135):
    return [{"t_ns": t * S, "node": n, "status": 200} for t in range(start, end) for n in NODES]


LIMIT = 6 * S  # 5 s etcd request timeout + 1 s allowance, the defaults


def call(start_s, end_s, cls="200", node="n1", graph="g1", unavailable=0, kind="read"):
    return {"t_start_ns": int(start_s * S), "t_end_ns": int(end_s * S), "class": cls,
            "node": node, "graph": graph, "unavailable": unavailable, "kind": kind}


def judge(cuts=None, lost=(), ready=None, calls=(), unknown=(), limit=LIMIT):
    return o.availability([cut()] if cuts is None else cuts, list(lost),
                          ready_ok() if ready is None else ready, list(calls), list(unknown),
                          NODES, limit_ns=limit)


class AvailabilityGate(unittest.TestCase):
    def test_a_quiet_cut_passes(self):
        v = judge(calls=[call(101, 101.01), call(110, 110.2, node="n2")])
        self.assertEqual(v["verdict"], "PASS")
        self.assertEqual(v["detail"]["cuts"][0]["verdict"], "PASS")

    def test_lease_lost_during_a_one_member_cut_fails(self):
        v = judge(lost=[{"t_ns": 115 * S, "node": "n2"}])
        self.assertEqual(v["verdict"], "FAIL")
        self.assertIn("lease_lost", v["detail"]["cuts"][0]["reasons"][0])

    def test_lease_lost_logged_after_the_reconnection_still_fails(self):
        # Within the lease wait after the member is back: caused by the cut.
        self.assertEqual(judge(lost=[{"t_ns": 128 * S, "node": "n1"}])["verdict"], "FAIL")

    def test_lease_lost_long_after_the_cut_is_not_this_gate(self):
        self.assertEqual(judge(lost=[{"t_ns": 200 * S, "node": "n1"}])["verdict"], "PASS")

    def test_ready_not_200_fails(self):
        ready = ready_ok() + [{"t_ns": 110 * S, "node": "n3", "status": 503}]
        v = judge(ready=ready)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertIn("/ready not 200", v["detail"]["cuts"][0]["reasons"][0])

    def test_a_node_that_does_not_answer_ready_fails(self):
        ready = ready_ok() + [{"t_ns": 110 * S, "node": "n3", "status": 0}]
        self.assertEqual(judge(ready=ready)["verdict"], "FAIL")

    def test_one_retry_later_then_success_within_the_limit_is_excused(self):
        # The recorded case: sent 0.1 s into the cut, one refusal, 200 after 5.1 s.
        v = judge(calls=[call(100.101, 105.209, unavailable=1, node="n2")])
        self.assertEqual(v["verdict"], "PASS")
        self.assertEqual(v["detail"]["cuts"][0]["excused"],
                         [{"node": "n2", "kind": "read", "graph": "g1", "class": "200",
                           "refusals": 1, "sent_s": 0.101, "wait_s": 5.108}])

    def test_excused_per_call_not_per_node(self):
        calls = [call(100.1, 105.2, unavailable=1, node="n2", graph=f"g{i}") for i in range(5)]
        self.assertEqual(len(judge(calls=calls)["detail"]["cuts"][0]["excused"]), 5)
        self.assertEqual(judge(calls=calls)["verdict"], "PASS")

    def test_two_refusals_fail(self):
        v = judge(calls=[call(100.1, 105.2, unavailable=2)])
        self.assertEqual(v["verdict"], "FAIL")
        self.assertIn("503 graph_owner_unavailable", v["detail"]["cuts"][0]["reasons"][0])

    def test_a_refusal_ending_after_the_limit_fails(self):
        self.assertEqual(judge(calls=[call(100.5, 106.2, unavailable=1)])["verdict"], "FAIL")

    def test_the_limit_counts_from_the_cut_not_from_the_call(self):
        # Sent 3 s into the cut, its own wait 4 s (under 5 s), but it ends 7 s after the start.
        self.assertEqual(judge(calls=[call(103, 107, unavailable=1)])["verdict"], "FAIL")

    def test_the_limit_is_what_the_caller_gives(self):
        c = call(100.5, 106.2, unavailable=1)
        self.assertEqual(judge(calls=[c], limit=7 * S)["verdict"], "PASS")

    def test_a_retried_503_long_after_the_cut_fails(self):
        v = judge(calls=[call(115, 116, unavailable=1)])
        self.assertEqual(v["verdict"], "FAIL")

    def test_a_final_503_graph_owner_unavailable_fails(self):
        self.assertEqual(judge(calls=[call(100.1, 101, cls="503 graph_owner_unavailable")])
                         ["verdict"], "FAIL")

    def test_a_refusal_then_a_final_failure_fails(self):
        v = judge(calls=[call(100.1, 102, cls="500 internal", unavailable=1)])
        self.assertEqual(v["verdict"], "FAIL")
        self.assertEqual(len(v["detail"]["cuts"][0]["failed"]), 1)

    def test_a_final_failure_fails(self):
        for cls in ("transport timeout", "500 internal", "503 cluster_unavailable",
                    "503 commit_unconfirmed"):
            with self.subTest(cls=cls):
                v = judge(calls=[call(105, 106, cls=cls)])
                self.assertEqual(v["verdict"], "FAIL")
                self.assertIn("final failure", v["detail"]["cuts"][0]["reasons"][-1])

    def test_a_call_that_straddles_the_cut_start_counts(self):
        self.assertEqual(judge(calls=[call(99, 100.2, cls="500 internal")])["verdict"], "FAIL")

    def test_a_failure_outside_the_window_is_not_this_gate(self):
        self.assertEqual(judge(calls=[call(90, 91, cls="500 internal")])["verdict"], "PASS")

    def test_a_move_refusal_is_not_a_final_failure(self):
        # F7 moves a graph and drains a node; G5 judges those answers.
        self.assertEqual(judge(calls=[call(105, 106, cls="503 graph_moving")])["verdict"],
                         "PASS")

    def test_a_write_with_an_unknown_outcome_within_the_limit_is_excused(self):
        c = call(100.1, 105.3, cls="transport timeout", node="n2", kind="write")
        v = judge(calls=[c], unknown=[{"graph": "g1", "t_send_ns": c["t_start_ns"]}])
        self.assertEqual(v["verdict"], "PASS")
        self.assertEqual(v["detail"]["cuts"][0]["excused"][0]["class"], "transport timeout")

    def test_a_write_with_a_refusal_and_then_an_unknown_outcome_is_excused(self):
        c = call(100.1, 105.3, cls="transport timeout", kind="write", unavailable=1)
        v = judge(calls=[c], unknown=[{"graph": "g1", "t_send_ns": c["t_start_ns"]}])
        self.assertEqual(v["verdict"], "PASS")

    def test_an_unknown_outcome_after_the_limit_fails(self):
        c = call(100.1, 106.5, cls="transport timeout", kind="write")
        self.assertEqual(judge(calls=[c], unknown=[{"graph": "g1", "t_send_ns":
                                                    c["t_start_ns"]}])["verdict"], "FAIL")

    def test_a_read_cannot_end_with_an_unknown_outcome(self):
        c = call(100.1, 101, cls="transport timeout", kind="read")
        self.assertEqual(judge(calls=[c], unknown=[{"graph": "g1", "t_send_ns":
                                                    c["t_start_ns"]}])["verdict"], "FAIL")

    def test_a_failure_that_is_not_an_unknown_outcome_fails(self):
        c = call(100.1, 106, cls="transport timeout", node="n2", kind="write")
        self.assertEqual(judge(calls=[c])["verdict"], "FAIL")

    def test_the_limit_is_kept_in_the_verdict(self):
        self.assertEqual(judge()["detail"]["limit_ns"], LIMIT)

    def test_a_cut_that_began_unheard_is_inconclusive_never_pass_or_fail(self):
        for heard in (False, None):
            with self.subTest(heard=heard):
                quiet = judge(cuts=[cut(heard_at_start=heard)])
                self.assertEqual(quiet["verdict"], "INCONCLUSIVE")
                lost = judge(cuts=[cut(heard_at_start=heard)],
                             lost=[{"t_ns": 115 * S, "node": "n2"}])
                self.assertEqual(lost["verdict"], "INCONCLUSIVE")
                # What happened is still listed.
                self.assertTrue(lost["detail"]["cuts"][0]["lease_lost"])

    def test_one_unheard_cut_makes_the_gate_inconclusive(self):
        later = cut(t_on_ns=200 * S, t_cut_ns=200 * S, t_off_ns=220 * S, heard_at_start=False)
        v = judge(cuts=[cut(), later], ready=ready_ok(99, 240))
        self.assertEqual([c["verdict"] for c in v["detail"]["cuts"]], ["PASS", "INCONCLUSIVE"])
        self.assertEqual(v["verdict"], "INCONCLUSIVE")

    def test_a_fail_in_any_judged_cut_wins(self):
        later = cut(t_on_ns=200 * S, t_cut_ns=200 * S, t_off_ns=220 * S, heard_at_start=False)
        v = judge(cuts=[cut(), later], ready=ready_ok(99, 240),
                  lost=[{"t_ns": 110 * S, "node": "n1"}])
        self.assertEqual(v["verdict"], "FAIL")

    def test_the_tail_stops_where_the_next_cut_begins(self):
        later = cut(t_on_ns=125 * S, t_cut_ns=125 * S, t_off_ns=145 * S)
        v = judge(cuts=[cut(), later], ready=ready_ok(99, 160),
                  calls=[call(132, 133, unavailable=1)])
        self.assertEqual([c["verdict"] for c in v["detail"]["cuts"]], ["PASS", "FAIL"])
        self.assertEqual(v["detail"]["cuts"][0]["window_ns"][1], 125 * S - 1)

    def test_the_tail_stops_where_the_next_fault_step_begins(self):
        # A leader move 10 s after the reconnection refuses one call: not the cut's.
        v = judge(cuts=[cut(t_until_ns=130 * S)], calls=[call(130.1, 130.2, unavailable=1)])
        self.assertEqual(v["verdict"], "PASS")
        self.assertEqual(v["detail"]["cuts"][0]["window_ns"][1], 130 * S - 1)
        self.assertEqual(judge(calls=[call(130.1, 130.2, unavailable=1)])["verdict"], "FAIL")

    def test_a_node_without_ready_samples_is_inconclusive(self):
        ready = [r for r in ready_ok() if r["node"] != "n3"]
        self.assertEqual(judge(ready=ready)["verdict"], "INCONCLUSIVE")

    def test_no_cut_is_inconclusive(self):
        self.assertEqual(judge(cuts=[])["verdict"], "INCONCLUSIVE")

    def test_summary_keeps_the_gate_apart(self):
        v = judge(lost=[{"t_ns": 115 * S, "node": "n2"}])
        self.assertEqual(o.summary([v])["gates"], {"availability": "FAIL"})


class Limit(unittest.TestCase):
    def test_defaults_come_from_the_source_and_conform(self):
        args = l4.parse(["--print-plan", "--scenario", "F3", "--seed", "1"])
        self.assertEqual((args.etcd_request_timeout_s, args.availability_allowance_s),
                         (5.0, 1.0))
        self.assertEqual(l4.availability_limit(args),
                         {"etcd_request_timeout_s": 5.0, "allowance_s": 1.0, "limit_s": 6.0,
                          "conforming": True})
        self.assertEqual(l4.availability_limit_ns(args), 6 * S)

    def test_other_values_are_recorded_as_non_conforming(self):
        args = l4.parse(["--print-plan", "--scenario", "F3", "--seed", "1",
                         "--availability-allowance-s", "2.5"])
        limit = l4.availability_limit(args)
        self.assertEqual((limit["limit_s"], limit["conforming"]), (7.5, False))

    def test_zero_negative_and_non_finite_values_are_refused(self):
        for value in ("0", "-1", "nan", "inf", "-inf", "five"):
            for option in ("--etcd-request-timeout-s", "--availability-allowance-s"):
                with self.subTest(option=option, value=value), \
                        mock.patch("sys.stderr"), self.assertRaises(SystemExit):
                    l4.parse(["--print-plan", "--scenario", "F3", "--seed", "1", option, value])


class Samplers(unittest.TestCase):
    def test_graph_reads_are_recorded_with_their_wait(self):
        import json
        import tempfile

        class Node:
            name, port = "n1", 1

            def running(self):
                return True

        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "graph-reads.jsonl"
            sampler = l4.GraphReadSampler(Node(), ["ga", "gb"], out, period=0.001)
            answers = iter([(200, {}), (421, {}), (0, None)])
            sampler.client = mock.Mock(get=lambda path: next(answers, (200, {})))
            sampler.start()
            time.sleep(0.05)
            sampler.stop()
            rows = [json.loads(line) for line in out.read_text().splitlines()]
        self.assertEqual([r["status"] for r in rows[:3]], [200, 421, 0])
        self.assertEqual([r["graph"] for r in rows[:3]], ["ga", "gb", "ga"])
        self.assertTrue(all("wait_ms" in r and r["node"] == "n1" for r in rows))


class Parsing(unittest.TestCase):
    def test_lease_lost_line(self):
        line = ("\x1b[2m2026-12-25T09:28:50.878104Z\x1b[0m \x1b[32m INFO\x1b[0m "
                "\x1b[2mknotrel::audit::cluster\x1b[0m\x1b[2m:\x1b[0m cluster audit event "
                "\x1b[3mevent\x1b[0m\x1b[2m=\x1b[0m\"lease_lost\" \x1b[3mnode\x1b[0m"
                "\x1b[2m=\x1b[0mn1 \x1b[3moutcome\x1b[0m\x1b[2m=\x1b[0m\"lost\"")
        events = o.lease_lost_from_log(line + "\nother line\n")
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["node"], "n1")
        self.assertEqual(events[0]["t_ns"], o.parse_ts("2026-12-25T09:28:50.878104"))

    def test_other_audit_events_are_not_lease_lost(self):
        line = ('2026-12-25T09:28:50Z INFO cluster audit event event="claim" node=n1 '
                'graph="g" epoch=3 outcome="applied"')
        self.assertEqual(o.lease_lost_from_log(line), [])

    def test_members_from_lsof(self):
        endpoints = ["https://127.0.0.1:24941", "https://127.0.0.1:24942",
                     "https://127.0.0.1:24943"]
        text = ("p123\nf12\nn127.0.0.1:50001->127.0.0.1:24942\nf13\n"
                "n127.0.0.1:50002->127.0.0.1:24942\nf14\nn127.0.0.1:27111->127.0.0.1:60000\n")
        self.assertEqual(l4.members_from_lsof(text, endpoints), ["e2"])
        self.assertEqual(l4.members_from_lsof("p1\n", endpoints), [])

    def test_request_calls_keep_unavailable_and_names(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "requests.csv"
            path.write_text(
                "kind,graph,t_start_ns,lat_ns,status,class,node,hops,moving,moving_wait_ns,"
                "unavailable,resends,unreachable,version,measured,target\n"
                "write,1,1000,500,200,200,0,0,0,0,2,0,0,7,1,1\n")
            calls = l4.request_calls(path, ["n1", "n2", "n3"], ["ga", "gb"])
        self.assertEqual(calls, [{"class": "200", "kind": "write", "t_start_ns": 1000,
                                  "t_end_ns": 1500, "unavailable": 2, "node": "n2",
                                  "graph": "gb"}])


class Cuts(unittest.TestCase):
    def test_cuts_pair_with_their_reconnection_and_take_heard(self):
        faults = [
            {"action": "partition", "member": 3, "state": "on", "t_start_ns": 10, "t_end_ns": 11,
             "cluster_before": {"heard": True}, "connections": {"n1": "e3"}},
            {"action": "partition", "member": 3, "state": "off", "t_start_ns": 30,
             "t_end_ns": 31},
            {"action": "leader-move", "member": 1, "t_start_ns": 40, "t_end_ns": 41},
            {"action": "partition", "member": 1, "state": "peers", "role": "leader",
             "leader": "e1", "t_start_ns": 50, "t_end_ns": 51,
             "heard_wait": {"heard": True, "waited_s": 3.0}},
            {"action": "partition", "member": 1, "state": "off", "t_start_ns": 70,
             "t_end_ns": 71},
            {"action": "partition", "member": 2, "state": "on", "t_start_ns": 80,
             "t_end_ns": 81},
        ]
        cuts = l4.availability_cuts(faults)
        self.assertEqual([c.get("t_until_ns") for c in cuts], [40, 80, None])
        self.assertEqual([(c["member"], c["kind"], c["t_on_ns"], c["t_cut_ns"], c["t_off_ns"],
                           c["heard_at_start"]) for c in cuts],
                         [(3, "whole", 10, 11, 31, True), (1, "peers", 50, 51, 71, True),
                          (2, "whole", 80, 81, 81, None)])
        self.assertEqual(cuts[0]["connections"], {"n1": "e3"})
        self.assertEqual(cuts[1]["role"], "leader")


class F3Schedule(unittest.TestCase):
    def old_whole_cuts(self, seed):
        """F3 as approved before A4 (7843455), for the comparison."""
        rng = random.Random(f"l2q-l4-F3-{seed}")
        jitter = round(rng.uniform(0.0, 5.0), 3)
        order = rng.sample([1, 2, 3], 3)
        out = []
        for i, member in enumerate(order):
            out.append((jitter + 30 * i, member, "on"))
            out.append((jitter + 30 * i + 20, member, "off"))
        return out

    def test_the_whole_cuts_are_unchanged_for_every_seed(self):
        for seed in (1801, 1802, 7, 21):
            plan = l4.fault_plan("F3", seed)
            self.assertEqual([(s["at_s"], s["member"], s["state"]) for s in plan[:6]],
                             self.old_whole_cuts(seed))

    def test_only_later_cuts_wait_until_heard(self):
        plan = l4.fault_plan("F3", 1801)
        ons = [s for s in plan if s["action"] == "partition" and s["state"] != "off"]
        self.assertNotIn("wait_heard", ons[0])
        self.assertTrue(all(s.get("wait_heard") for s in ons[1:]))
        self.assertEqual(len(ons), 5)

    def test_the_peers_only_cuts_of_e1_lead_then_follow(self):
        plan = l4.fault_plan("F3", 1802)[6:]
        self.assertEqual([(s["action"], s.get("state"), s.get("role")) for s in plan],
                         [("leader-move", None, None), ("partition", "peers", "leader"),
                          ("partition", "off", None), ("leader-away", None, None),
                          ("partition", "peers", "follower"), ("partition", "off", None)])
        self.assertTrue(all(s["member"] == 1 for s in plan))
        # 20 s per cut, then the whole cuts' 10 s before the next step.
        self.assertAlmostEqual(plan[2]["at_s"] - plan[1]["at_s"], 20)
        self.assertAlmostEqual(plan[3]["at_s"] - plan[2]["at_s"], 10)
        self.assertAlmostEqual(plan[5]["at_s"] - plan[4]["at_s"], 20)
        self.assertAlmostEqual(plan[0]["at_s"] - l4.fault_plan("F3", 1802)[5]["at_s"], 10)

    def test_f7_is_unchanged(self):
        self.assertFalse(any(s.get("wait_heard") for s in l4.fault_plan("F7", 1801)))
        self.assertEqual(sum(s["action"] == "partition" for s in l4.fault_plan("F7", 1801)), 2)

    def test_both_scenarios_are_judged(self):
        self.assertEqual(l4.AVAILABILITY_SCENARIOS, ("F3", "F7"))


class Connections(unittest.TestCase):
    def test_each_running_node_gets_the_member_of_its_connections(self):
        class Node:
            def __init__(self, name, pid):
                self.name, self.pid = name, pid  # ``pid`` is a property of h.Node

        obs = l4.Observation.__new__(l4.Observation)
        obs.etcd = mock.Mock(vars={"KNOTREL_TEST_L2_ENDPOINTS":
                                   "https://127.0.0.1:1,https://127.0.0.1:2,https://127.0.0.1:3"})
        nodes = [Node("n1", 11), Node("n2", 12), Node("n3", 13)]
        outputs = {"11": "n127.0.0.1:9->127.0.0.1:2\n", "12": "",
                   "13": "n127.0.0.1:9->127.0.0.1:1\nn127.0.0.1:8->127.0.0.1:3\n"}

        def run(argv, **_):
            return mock.Mock(stdout=outputs[argv[argv.index("-p") + 1]])

        with mock.patch.object(obs, "running", return_value=nodes), \
                mock.patch.object(l4.subprocess, "run", side_effect=run):
            self.assertEqual(obs.connections(), {"n1": "e2", "n2": None, "n3": "e1,e3"})


class FakeEtcd:
    def __init__(self, answers):
        self.answers = list(answers)
        self.calls = 0

    def heard(self):
        self.calls += 1
        heard = self.answers.pop(0) if self.answers else False
        return {"t_ns": self.calls, "heard": heard, "health_exit": 0 if heard else 1,
                "leaders": {}, "health": ""}


class Clock:
    def __init__(self):
        self.t = 0.0

    def monotonic(self):
        return self.t

    def sleep(self, seconds):
        self.t += seconds


def observation(answers):
    obs = l4.Observation.__new__(l4.Observation)
    obs.etcd = FakeEtcd(answers)
    obs.faults = []
    return obs


class WaitHeard(unittest.TestCase):
    def run_wait(self, answers):
        obs, clock = observation(answers), Clock()
        with mock.patch.object(l4.time, "monotonic", clock.monotonic), \
                mock.patch.object(l4.time, "sleep", clock.sleep):
            return obs, obs.wait_heard()

    def test_a_heard_cluster_does_not_wait(self):
        _, out = self.run_wait([True])
        self.assertEqual((out["heard"], out["waited_s"], len(out["checks"])), (True, 0.0, 1))

    def test_checks_every_second_until_heard(self):
        obs, out = self.run_wait([False, False, False, True])
        self.assertEqual(out["waited_s"], 3.0)
        self.assertEqual(obs.etcd.calls, 4)

    def test_not_heard_within_60_s_is_an_infrastructure_failure(self):
        obs, clock = observation([]), Clock()
        with mock.patch.object(l4.time, "monotonic", clock.monotonic), \
                mock.patch.object(l4.time, "sleep", clock.sleep), \
                self.assertRaises(h.InfrastructureFailure):
            obs.wait_heard()
        self.assertEqual(obs.etcd.calls, 61)
        self.assertFalse(obs.faults[-1]["heard"])
        self.assertEqual(len(obs.faults[-1]["checks"]), 61)


if __name__ == "__main__":
    unittest.main()


class F7CutProbeTest(unittest.TestCase):
    """F7's cut gets one probe right before it (A4.2 "checked just before"; the 2026-12-26
    clarification): it comes too soon after a leader move for the probe the driver takes
    ``HEARD_PROBE_LEAD_S`` ahead of an etcd fault."""

    #: F3's schedules before this change, copied from ``fault_plan`` at 2b1fbae0.
    F3_1801 = [
        {"at_s": 0.904, "action": "partition", "member": 3, "state": "on"},
        {"at_s": 20.904, "action": "partition", "member": 3, "state": "off"},
        {"at_s": 30.904, "action": "partition", "member": 2, "state": "on", "wait_heard": True},
        {"at_s": 50.903999999999996, "action": "partition", "member": 2, "state": "off"},
        {"at_s": 60.904, "action": "partition", "member": 1, "state": "on", "wait_heard": True},
        {"at_s": 80.904, "action": "partition", "member": 1, "state": "off"},
        {"at_s": 90.904, "action": "leader-move", "member": 1, "wait_heard": True},
        {"at_s": 92.904, "action": "partition", "member": 1, "state": "peers", "role": "leader",
         "wait_heard": True},
        {"at_s": 112.904, "action": "partition", "member": 1, "state": "off"},
        {"at_s": 122.904, "action": "leader-away", "member": 1, "wait_heard": True},
        {"at_s": 124.904, "action": "partition", "member": 1, "state": "peers",
         "role": "follower", "wait_heard": True},
        {"at_s": 144.904, "action": "partition", "member": 1, "state": "off"}]

    def test_f3_schedule_is_unchanged(self):
        self.assertEqual(l4.fault_plan("F3", 1801), self.F3_1801)
        for seed in range(1800, 1820):
            self.assertFalse(any(s.get("probe_before") for s in l4.fault_plan("F3", seed)))

    def test_f7_cut_too_soon_for_the_lead_probe_is_probed_just_before(self):
        for seed in range(1800, 1820):
            plan = l4.fault_plan("F7", seed)
            cuts = [i for i, s in enumerate(plan)
                    if s["action"] == "partition" and s["state"] == "on"]
            self.assertEqual(len(cuts), 1)
            cut = plan[cuts[0]]
            self.assertLess(cut["at_s"] - plan[cuts[0] - 1]["at_s"], l4.HEARD_PROBE_LEAD_S)
            self.assertTrue(cut.get("probe_before"))
            self.assertFalse(any(s.get("probe_before") for i, s in enumerate(plan)
                                 if i != cuts[0]))

    def test_f7_schedule_of_amendment_a5(self):
        """F7 seed 1801 under A5; the seed picks the same targets as before A5 (2b1fbae0:
        move graph_index 144131534 avoiding n2, drain n2, cut of e3)."""
        self.assertEqual(l4.fault_plan("F7", 1801), [
            {"at_s": 0.921, "action": "move", "graph_index": 144131534, "avoid": "n2"},
            {"at_s": 0.921, "action": "leader-move", "during": "move"},
            {"at_s": 1.921, "action": "drain", "node": "n2"},
            {"at_s": 1.921, "action": "partition", "member": 3, "state": "on",
             "probe_before": True, "during": "drain"},
            {"at_s": 21.921, "action": "partition", "member": 3, "state": "off"},
            {"at_s": 31.921, "action": "leader-move"},
            {"at_s": 37.921, "action": "wait-drain", "node": "n2"},
            {"at_s": 37.921, "action": "end-drain", "node": "n2"}])
        for seed in range(1800, 1820):
            plan = l4.fault_plan("F7", seed)
            on = next(s for s in plan if s["action"] == "partition" and s["state"] == "on")
            off = next(s for s in plan if s["action"] == "partition" and s["state"] == "off")
            second = [s for s in plan if s["action"] == "leader-move"][1]
            self.assertAlmostEqual(off["at_s"] - on["at_s"], 20)     # a 20 s cut
            self.assertAlmostEqual(second["at_s"] - off["at_s"], 10) # 10 s after the reconnection
            self.assertEqual(plan[1]["at_s"], plan[0]["at_s"])   # right after the move's 202

    def test_probe_that_finds_every_member_heard(self):
        probe = l4.probe_cut(lambda: {"t_ns": 1, "heard": True, "health_exit": 0,
                                      "leaders": {"e1": "a"}, "health": "x"})
        self.assertIs(probe["heard"], True)
        self.assertNotIn("health", probe["check"])
        self.assertLessEqual(probe["t_start_ns"], probe["t_end_ns"])

    def test_probe_that_times_out_leaves_the_cut_not_heard(self):
        def timeout():
            raise subprocess.TimeoutExpired(["docker", "exec"], l4.CUT_PROBE_CALL_S)
        probe = l4.probe_cut(timeout)
        self.assertIs(probe["heard"], False)
        self.assertIn("TimeoutExpired", probe["error"])
        # As the driver records it before the cut, the gate's cut is not heard: INCONCLUSIVE.
        fault = {"action": "partition", "member": 3, "state": "on", "t_start_ns": 10,
                 "t_end_ns": 20, "cut_probe": probe,
                 "cluster_before": {**probe.get("check", {}), "heard": probe["heard"]}}
        off = {"action": "partition", "member": 3, "state": "off", "t_start_ns": 30,
               "t_end_ns": 40}
        cuts = l4.availability_cuts([fault, off])
        self.assertIs(cuts[0]["heard_at_start"], False)
        v = o.availability(cuts, [], [], [], [], ["n1", "n2", "n3"], limit_ns=6 * 10**9)
        self.assertEqual(v["verdict"], "INCONCLUSIVE")

    def test_probe_answer_without_heard_true_is_not_heard(self):
        for answer in ({"heard": False}, {"heard": None}, {}, {"heard": "yes"}):
            self.assertIs(l4.probe_cut(lambda a=answer: a)["heard"], False)

    def test_probe_that_fails_otherwise_is_not_heard(self):
        def broken():
            raise h.InfrastructureFailure("docker: no such container")
        self.assertIs(l4.probe_cut(broken)["heard"], False)


class F7MoveSeenTest(unittest.TestCase):
    """A5: F7's cut waits until a graph of the drained node is seen moving."""

    def fake(self, reads):
        t = [0.0]
        it = iter(reads)
        return (lambda: next(it)), (lambda d: t.__setitem__(0, t[0] + d)), (lambda: t[0])

    def test_cut_is_triggered_by_an_observed_move(self):
        quiet = {"g1": {"owner": "n2", "move": None}, "g2": {"owner": "n2", "move": None}}
        moving = {"g1": {"owner": "n2", "move": None},
                  "g2": {"owner": "n2", "move": {"destination": "n3"}}}
        read, sleep, clock = self.fake([quiet, quiet, quiet, moving])
        r = l4.wait_for_moving(read, "n2", None, sleep=sleep, clock=clock)
        self.assertEqual((r["seen"], r["graphs"], r["reads"]), (True, ["g2"], 4))
        self.assertAlmostEqual(r["waited_s"], 0.75)

    def test_the_scenario_move_and_other_owners_do_not_trigger(self):
        entries = {"g0": {"owner": "n2", "move": {"destination": "n1"}},   # the scenario's move
                   "g9": {"owner": "n3", "move": {"destination": "n1"}}}   # not the drained node
        read, sleep, clock = self.fake([entries] * 200)
        r = l4.wait_for_moving(read, "n2", "g0", sleep=sleep, clock=clock)
        self.assertIs(r["seen"], False)

    def test_no_move_seen_within_30_s(self):
        read, sleep, clock = self.fake([{"g1": {"owner": "n2", "move": None}}] * 500)
        r = l4.wait_for_moving(read, "n2", None, sleep=sleep, clock=clock)
        self.assertIs(r["seen"], False)
        self.assertEqual(r["reads"], int(l4.F7_MOVE_SEEN_LIMIT_S / l4.F7_MOVE_SEEN_PERIOD_S) + 1)
        self.assertGreaterEqual(r["waited_s"], l4.F7_MOVE_SEEN_LIMIT_S)


S = 10**9


def f7_record(lead_start=0.05, cut_start=7.0, cut_end=7.3):
    """F7 steps as the driver records them (seconds from the move), from the full-profile run
    of 26 December (merge 14336fe, etcd 3.5.21): the move accepted at +0.04 s."""
    return [{"action": "move", "graph": "g0", "destination": "n1", "status": 202,
             "t_start_ns": 0, "t_end_ns": int(0.04 * S)},
            {"action": "leader-move", "during": "move", "t_start_ns": int(lead_start * S),
             "t_end_ns": int((lead_start + 1) * S)},
            {"action": "drain", "node": "n2", "status": 202, "t_start_ns": int(1.05 * S),
             "t_end_ns": int(1.06 * S)},
            {"action": "partition", "member": 3, "state": "on", "during": "drain",
             "t_start_ns": int(cut_start * S), "t_end_ns": int(cut_end * S)},
            {"action": "partition", "member": 3, "state": "off",
             "t_start_ns": int((cut_start + 20) * S), "t_end_ns": int((cut_start + 20.2) * S)}]


def f7_events():
    """The scenario's move (+0.54 to +0.99 s) and the drain's moves, one at a time with gaps
    of 77 to 100 ms, as in that run (two at once there; one at a time is the harder case)."""
    ev = [{"t_ns": int(0.54 * S), "event": "move_start", "graph": "g0", "node": "n1"},
          {"t_ns": int(0.99 * S), "event": "move_takeover", "graph": "g0", "node": "n1"}]
    t = 6.22
    for i in range(5):
        ev.append({"t_ns": int(t * S), "event": "move_start", "graph": f"d{i}", "node": "n3"})
        ev.append({"t_ns": int((t + 0.4) * S), "event": "move_takeover", "graph": f"d{i}",
                   "node": "n3"})
        t += 0.4 + 0.08
    return ev   # drain moves +6.22 to +8.54 s; gaps +6.62-6.70, +7.10-7.18, ...


class F7OverlapTest(unittest.TestCase):
    """A5's final check (its exact form a clarification): PASS only when the leader move began
    during the move and the cut during the drain's moves; INCONCLUSIVE otherwise, never FAIL."""

    def check(self, **kw):
        return o.f7_overlap(f7_record(**kw), f7_events())

    def test_both_overlaps_pass(self):
        v = self.check()
        self.assertEqual(v["verdict"], "PASS")
        self.assertAlmostEqual(v["detail"]["cut"]["cut_to_last_move_s"], 1.54, places=2)
        self.assertGreater(v["detail"]["cut"]["moving_while_cut_s"], 0)
        self.assertEqual(v["detail"]["cut"]["drain_moves"], 5)

    def test_a_cut_in_the_gap_between_two_moves_passes(self):
        v = self.check(cut_start=6.64, cut_end=6.68)   # inside the 6.62-6.70 gap
        self.assertEqual(v["verdict"], "PASS")

    def test_a_cut_after_the_last_move_is_inconclusive(self):
        self.assertEqual(self.check(cut_start=9.0, cut_end=9.3)["verdict"], "INCONCLUSIVE")

    def test_a_cut_in_place_only_after_the_last_move_is_inconclusive(self):
        self.assertEqual(self.check(cut_start=8.4, cut_end=8.6)["verdict"], "INCONCLUSIVE")

    def test_a_cut_before_the_first_move_is_inconclusive(self):
        self.assertEqual(self.check(cut_start=5.0, cut_end=5.3)["verdict"], "INCONCLUSIVE")

    def test_a_leader_move_after_the_move_ended_is_inconclusive(self):
        self.assertEqual(self.check(lead_start=1.2)["verdict"], "INCONCLUSIVE")

    def test_a_leader_move_before_the_move_was_accepted_is_inconclusive(self):
        self.assertEqual(self.check(lead_start=0.01)["verdict"], "INCONCLUSIVE")

    def test_a_missing_step_is_inconclusive_never_fail(self):
        record = [f for f in f7_record() if f["action"] != "drain"]
        self.assertEqual(o.f7_overlap(record, f7_events())["verdict"], "INCONCLUSIVE")
        for kw in ({}, {"cut_start": 9.0, "cut_end": 9.3}, {"lead_start": 3.0}):
            self.assertNotEqual(self.check(**kw)["verdict"], "FAIL")

    def test_no_drain_move_is_inconclusive(self):
        events = [e for e in f7_events() if e["graph"] == "g0"]
        self.assertEqual(o.f7_overlap(f7_record(), events)["verdict"], "INCONCLUSIVE")


class F7CutOrderTest(unittest.TestCase):
    """F7's cut in order: move seen, heard check, cut, then the in-progress record (A5 and its
    clarification of 2026-12-26: the record is bookkeeping and must not delay the cut)."""

    def run_cut(self, s):
        log = []
        def seen():
            log.append("seen")
            return {"seen": True, "graphs": ["g1"]}
        def probe():
            log.append("probe")
            return {"heard": True, "check": {"heard": True}}
        def cut(step):
            log.append("cut")
            self.assertNotIn("in_progress", step)   # nothing recorded before the cut
            return {**step, "t_start_ns": time.time_ns(), "t_end_ns": time.time_ns()}
        def record():
            log.append("record")
            t = time.time_ns()
            return {"t_start_ns": t, "moving": {}, "t_end_ns": time.time_ns()}
        return log, l4.cut_in_order(s, seen, probe, cut, record)

    def test_order_seen_probe_cut_record(self):
        log, done = self.run_cut({"action": "partition", "state": "on", "during": "drain"})
        self.assertEqual(log, ["seen", "probe", "cut", "record"])
        rec = done["in_progress"]
        self.assertEqual(rec["taken"], "after the cut's start")
        self.assertEqual(rec["cut_start_ns"], done["t_start_ns"])
        self.assertGreaterEqual(rec["t_start_ns"], done["t_start_ns"])
        self.assertIn("t_end_ns", rec)
        self.assertEqual(done["trigger"]["graphs"], ["g1"])
        self.assertIs(done["cluster_before"]["heard"], True)

    def test_a_cut_not_tied_to_the_drain_waits_for_no_move(self):
        log, done = self.run_cut({"action": "partition", "state": "on", "probe_before": True})
        self.assertEqual(log, ["probe", "cut", "record"])
        self.assertNotIn("trigger", done)


class F7MissedOverlapWithAFailTest(unittest.TestCase):
    """A run that misses the overlap is repeated only for that: a FAIL of any other gate in it
    stays a FAIL (the run's verdict is its worst gate, FAIL over INCONCLUSIVE)."""

    def test_a_missed_overlap_does_not_hide_a_fail(self):
        missed = o.f7_overlap(f7_record(cut_start=9.0, cut_end=9.3), f7_events())
        self.assertEqual(missed["verdict"], "INCONCLUSIVE")
        failed = o.verdict("G1", False, {"graph": "g1", "reason": "an acknowledged write lost"})
        passed = o.verdict("G2", True, {})
        s = o.summary([passed, missed, failed])
        self.assertEqual(s["gates"]["faults applied"], "INCONCLUSIVE")
        self.assertEqual(s["gates"]["G1"], "FAIL")
        self.assertEqual(s["verdict"], "FAIL")

    def test_a_missed_overlap_alone_is_inconclusive(self):
        missed = o.f7_overlap(f7_record(lead_start=1.2), f7_events())
        s = o.summary([o.verdict("G1", True, {}), missed])
        self.assertEqual(s["verdict"], "INCONCLUSIVE")
