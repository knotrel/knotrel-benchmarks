"""Unit tests of the layout-2 qualification tools: the L4 fault schedules, the harness
parsers and evidence, the L5 classification and gate, the L6 helpers and command lines."""

from __future__ import annotations

import json
import os
import random
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import l2q_cluster as h  # noqa: E402
import run_l2q_l4 as l4  # noqa: E402
import run_l2q_l5 as l5  # noqa: E402
import run_l2q_l6 as l6  # noqa: E402


class FaultPlans(unittest.TestCase):
    def test_every_scenario_is_deterministic_and_ordered(self):
        for scenario in l4.SCENARIOS:
            for seed in (1, 2, 99):
                plan = l4.fault_plan(scenario, seed)
                self.assertEqual(plan, l4.fault_plan(scenario, seed), scenario)
                times = [s["at_s"] for s in plan]
                self.assertEqual(times, sorted(times), scenario)
                self.assertTrue(plan, scenario)

    def test_seeds_change_targets_or_jitter(self):
        self.assertNotEqual(l4.fault_plan("F5", 1), l4.fault_plan("F5", 2))

    def test_shapes_follow_the_plan(self):
        f1 = l4.fault_plan("F1", 7)
        self.assertEqual([s["action"] for s in f1], ["leader-move"] * 5)
        self.assertEqual(f1[1]["at_s"] - f1[0]["at_s"], 10)
        f3 = l4.fault_plan("F3", 7)
        whole = f3[:6]
        self.assertEqual(sorted(s["member"] for s in whole if s["state"] == "on"), [1, 2, 3])
        self.assertTrue(all(abs(b["at_s"] - a["at_s"] - 20) < 1e-9
                            for a, b in zip(whole[::2], whole[1::2])))
        self.assertEqual(l4.fault_plan("F4", 7)[0]["seconds"], 6.0)
        f6 = l4.fault_plan("F6", 7)[0]
        self.assertGreater(f6["seconds"], 10.1)
        self.assertIn(f6["node"], l4.NODES)
        f7 = [s["action"] for s in l4.fault_plan("F7", 7)]
        self.assertEqual(f7[:3], ["move", "leader-move", "drain"])  # A5
        self.assertIn("partition", f7)
        self.assertEqual(l4.fault_plan("F9", 7)[0]["candidates"], ["n4", "n5"])
        with self.assertRaises(ValueError):
            l4.fault_plan("F12", 1)

    def test_print_plan_needs_no_binaries(self):
        args = l4.parse(["--print-plan", "--scenario", "F2", "--seed", "3"])
        self.assertTrue(args.print_plan)
        with self.assertRaises(SystemExit):
            l4.parse(["--print-plan", "--scenario", "F2"])

    def test_merge_counts(self):
        self.assertEqual(l4.merge_counts([{"200": {"count": 2}}, {"200": 3, "421 x": 1}]),
                         {"200": 5, "421 x": 1})


class Harness(unittest.TestCase):
    def test_parse_lines(self):
        text = "node: n1\nattempts: 1\nnot a line\nnext: start node n1 with X=1\n"
        self.assertEqual(h.parse_lines(text), {"node": "n1", "attempts": "1",
                                               "next": "start node n1 with X=1"})

    def test_parse_metrics(self):
        text = ("# HELP x\nknotrel_cluster_excluded 1\nknotrel_cluster_layout2_node_limit 41\n"
                'knotrel_cluster_x{node="n1"} 2.5\nother_metric 3\n')
        self.assertEqual(h.parse_metrics(text), {"knotrel_cluster_excluded": 1.0,
                                                 "knotrel_cluster_layout2_node_limit": 41.0,
                                                 'knotrel_cluster_x{node="n1"}': 2.5})

    def test_evidence_keeps_secrets_apart(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(
                os.environ, {"LIFECYCLE_QUALIFICATION_ROOTS": tmp}):
            ev = h.Evidence(Path(tmp) / "ev")
            secret = ev.secret("n1-etcd-password")
            self.assertEqual(oct(os.stat(secret).st_mode & 0o777), "0o600")
            self.assertEqual(len(secret.read_text()), 48)

            ev.command(["knotrel-server", "cluster", "provision", "n1"],
                       {"KNOTREL_OPERATOR_ETCD_PASSWORD_FILE": str(secret)}, note="op")
            ev.seed("load", 7)
            ev.json("record.json", {"a": 1})
            ev.seal()
            sums = (ev.root / "SHA256SUMS").read_text()
            self.assertIn("COMMANDS.txt", sums)
            self.assertIn("record.json", sums)
            self.assertNotIn("secrets/", sums)
            self.assertIn("secrets/n1-etcd-password", (ev.root / "secrets.sha256").read_text())
            commands = ev.commands.read_text()
            self.assertIn("KNOTREL_OPERATOR_ETCD_PASSWORD_FILE=", commands)
            self.assertNotIn(secret.read_text(), commands)

    def test_provenance_names_commits_binaries_and_scripts(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(
                os.environ, {"LIFECYCLE_QUALIFICATION_ROOTS": tmp}):
            repo = Path(tmp) / "knotrel"
            repo.mkdir()
            git = ["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.invalid"]
            h.subprocess.run(git + ["init", "-q"], check=True)
            (repo / "a").write_text("1")
            h.subprocess.run(git + ["add", "a"], check=True)
            h.subprocess.run(git + ["commit", "-q", "-m", "x"], check=True)
            commit = h.subprocess.run(git + ["rev-parse", "HEAD"], check=True,
                                      capture_output=True, text=True).stdout.strip()
            binary = Path(tmp) / "knotrel-server"
            binary.write_bytes(b"binary")
            ev = h.Evidence(Path(tmp) / "ev")
            import json
            got = json.loads(h.provenance(ev, repo, {"knotrel-server": binary},
                                          ["run_l2q_l4.py", "--seed", "1"]).read_text())
            self.assertEqual(got["knotrel"]["commit"], commit)
            self.assertFalse(got["knotrel"]["dirty"])
            self.assertEqual(got["binaries"]["knotrel-server"]["sha256"],
                             h.hashlib.sha256(b"binary").hexdigest())
            self.assertIn("run_l2q_l4.py", got["scripts"])
            self.assertIn("l2q_cluster.py", got["scripts"])
            self.assertEqual(got["argv"], ["run_l2q_l4.py", "--seed", "1"])
            self.assertIn("commit", got["tools"])
            self.assertEqual(len(got["cluster_probe_cargo_lock"]["sha256"]), 64)
            self.assertEqual(len(got["cluster_probe_cargo_lock"]["knotrel_commit"]), 40)
            (repo / "a").write_text("2")
            again = json.loads(h.provenance(ev, repo, {}, []).read_text())
            self.assertTrue(again["knotrel"]["dirty"])
            outside = json.loads(h.provenance(ev, Path(tmp) / "ev", {}, []).read_text())
            self.assertIsNone(outside["knotrel"]["commit"])
            self.assertIsNone(outside["knotrel"]["dirty"])

    def test_evidence_outside_the_allowed_roots_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(
                os.environ, {"LIFECYCLE_QUALIFICATION_ROOTS": ""}):
            with self.assertRaises(h.InfrastructureFailure):
                h.Evidence(Path(tmp) / "ev")
    def test_unknown_etcd_version_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(h.InfrastructureFailure):
                h.Etcd(h.Evidence(Path(tmp)), Path(tmp), "v3.4.0", 1, "x")

    def test_cluster_heard_needs_every_member_and_one_leader(self):
        def status(*leaders):
            return json.dumps([{"Endpoint": f"https://e{i}:2379", "Status": {"leader": lead}}
                               for i, lead in enumerate(leaders, 1)])
        self.assertTrue(h.cluster_heard(0, status(255, 255, 255))["heard"])
        self.assertEqual(h.cluster_heard(0, status(255, 255, 255))["leaders"]["https://e1:2379"],
                         "ff")
        # A member left out of a read, or members that disagree, or no leader.
        self.assertFalse(h.cluster_heard(1, status(255, 255, 255))["heard"])
        self.assertFalse(h.cluster_heard(0, status(255, 255, 7))["heard"])
        self.assertFalse(h.cluster_heard(0, status(0, 0, 0))["heard"])
        self.assertFalse(h.cluster_heard(0, status(255, 255))["heard"])
        self.assertFalse(h.cluster_heard(0, "Error: context deadline exceeded")["heard"])

    def test_no_leader_is_an_infrastructure_failure(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(
                os.environ, {"LIFECYCLE_QUALIFICATION_ROOTS": tmp}):
            etcd = h.Etcd(h.Evidence(Path(tmp) / "ev"), Path(tmp), "v3.6.5", 1, "x")
            with mock.patch.object(h.Etcd, "hook", return_value=""):
                with self.assertRaises(h.InfrastructureFailure):
                    etcd.leader()
            with mock.patch.object(h.Etcd, "hook", return_value="e2 c719a82469bcb5f4"):
                self.assertEqual(etcd.leader(), "e2")

    def test_stop_removes_the_peer_network_too(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(
                os.environ, {"LIFECYCLE_QUALIFICATION_ROOTS": tmp}):
            etcd = h.Etcd(h.Evidence(Path(tmp) / "ev"), Path(tmp), "v3.6.5", 1, "x")
            with mock.patch.object(h.subprocess, "run") as run:
                etcd.stop()
            removed = [c.args[0][3] for c in run.call_args_list if c.args[0][:3] ==
                       ["docker", "network", "rm"]]
            self.assertEqual(removed, [etcd.id, f"{etcd.id}-peer"])

    def test_layout2_env(self):
        env = h.layout2_env(Path("/p"), Path("/k"))
        self.assertEqual(env, {"KNOTREL_CLUSTER_ETCD_AUTH": "password",
                               "KNOTREL_CLUSTER_ETCD_PASSWORD_FILE": "/p",
                               "KNOTREL_METRICS_ENABLED": "true",
                               "KNOTREL_CLUSTER_SIGNING_KEY_FILE": "/k"})
        self.assertNotIn("KNOTREL_CLUSTER_SIGNING_KEY_FILE", h.layout2_env(Path("/p"), None))


class L5(unittest.TestCase):
    def test_classify(self):
        self.assertEqual(l5.classify({"exit": 1, "stderr": "Error: etcdserver: permission denied"}),
                         "denied")
        self.assertEqual(l5.classify({"exit": 0, "stdout": "OK"}), "succeeded")
        self.assertEqual(l5.classify({"exit": 1, "stderr": "context deadline exceeded"}), "other")

    def test_digest_ignores_order_not_content(self):
        a = [{"key": "k1", "value": "v", "create_revision": "1", "mod_revision": "2"},
             {"key": "k2", "value": "w", "create_revision": "3", "mod_revision": "3"}]
        self.assertEqual(l5.digest(a), l5.digest(list(reversed(a))))
        b = [dict(a[0], mod_revision="5"), a[1]]
        self.assertNotEqual(l5.digest(a), l5.digest(b))

    def test_txn_script_writes_the_foreign_key_in_the_unexecuted_branch(self):
        text = l5.txn_script("/knotrel/n/n1/x", "/knotrel/n/n2/x")
        compare, success, failure = text.strip("\n").split("\n\n")
        self.assertEqual(compare, 'create("/knotrel/n/n1/x") = "0"')
        self.assertIn("/knotrel/n/n1/x", success)
        self.assertIn("/knotrel/n/n2/x", failure)

    def test_gate(self):
        denied = {"exit": 1, "stderr": "permission denied"}
        same = {"/knotrel/admin/": "d1"}
        ok = l5.gate({"A1": denied, "A2": denied}, same, same, True, [])
        self.assertEqual(ok["verdict"], "PASS")
        self.assertEqual(l5.gate({"A1": {"exit": 0}}, same, same, True, [])["verdict"], "FAIL")
        self.assertEqual(l5.gate({"A1": denied}, same, {"/knotrel/admin/": "d2"}, True,
                                 [])["changed"], ["/knotrel/admin/"])
        self.assertEqual(l5.gate({"A1": denied}, same, same, False, [])["verdict"], "FAIL")
        self.assertEqual(l5.gate({"A1": denied}, same, same, True, ["/knotrel/n/n2/l5-a1"]
                                 )["verdict"], "FAIL")


class L6(unittest.TestCase):
    def test_state_digest_ignores_revision_and_layout_id(self):
        a = {"revision": "10", "layout_id": "1", "layout": "2", "operation": "live"}
        b = {"revision": "99", "layout_id": "7", "layout": "2", "operation": "live"}
        self.assertEqual(l6.state_digest(a), l6.state_digest(b))
        self.assertNotEqual(l6.state_digest(a), l6.state_digest(dict(a, operation="switched")))

    def test_toggles_always_change_the_graph(self):
        edges = {(0, 1)}
        ops = l6.toggles(random.Random(1), 50, edges, 64)
        self.assertEqual(len(ops), 64)
        self.assertEqual(len({(a, b) for _, a, b in ops}), 64)
        self.assertNotIn(("l", 0, 1), ops)
        self.assertTrue(all(op == "l" and a < b for op, a, b in ops))

    def test_kill_target(self):
        k = l6.kill_target("run-before-switch", 5, 20)
        self.assertTrue(1 <= k <= 20)
        self.assertEqual(k, l6.kill_target("run-before-switch", 5, 20))
        self.assertEqual(l6.kill_target("prepare", 5, 20), 1)

    def test_combinations(self):
        def ns(**kw):
            base = {"path": "finalize", "interrupt": "none", "seed": None, "kill_at": "first-write"}
            base.update(kw)
            return type("A", (), base)

        self.assertIsNone(l6.check_args(ns()))
        self.assertIsNotNone(l6.check_args(ns(path="abort", interrupt="finalize", seed=1)))
        self.assertIsNotNone(l6.check_args(ns(interrupt="rollback", seed=1)))
        self.assertIsNotNone(l6.check_args(ns(path="rollback", interrupt="finalize", seed=1)))
        self.assertIsNotNone(l6.check_args(ns(interrupt="prepare")))
        self.assertIsNone(l6.check_args(ns(path="rollback", interrupt="rollback", seed=1)))
        self.assertIsNone(l6.check_args(ns(path="abort", interrupt="abort", seed=1)))
        self.assertIsNotNone(l6.check_args(ns(interrupt="abort", seed=1)))
        self.assertIsNone(l6.check_args(ns(interrupt="finalize", seed=1, kill_at="last-write")))
        self.assertIsNotNone(l6.check_args(ns(path="finalize", interrupt="run-before-switch",
                                              seed=1, kill_at="last-write")))


class ImportHelpers(unittest.TestCase):
    def setUp(self):
        import l2q_import
        self.imp = l2q_import

    def test_body_lines(self):
        self.assertEqual(self.imp.body_lines(2, [(0, 1)]), [b'["0"]\n', b'["1"]\n', b'["0","1"]\n'])

    def test_parse_answer(self):
        raw = (b"HTTP/1.1 201 Created\r\ncontent-type: application/json\r\n"
               b"content-length: 20\r\n\r\n{\"node_count\":3}")
        self.assertEqual(self.imp.parse_answer(raw), (201, {"node_count": 3}))
        chunked = (b"HTTP/1.1 503 Service Unavailable\r\ntransfer-encoding: chunked\r\n\r\n"
                   b"5\r\n{\"cod\r\n13\r\ne\":\"graph_moving\"}\r\n0\r\n\r\n")
        self.assertEqual(self.imp.parse_answer(chunked), (503, {"code": "graph_moving"}))
        self.assertEqual(self.imp.parse_answer(b""), (0, None))

    def test_staging_ms_from_log(self):
        log = ('2026-12-24T10:00:00Z  INFO knotrel_server::bulk: durable graph published by '
               'import event="graph_imported" graph_id="g_ab12" node_count=3 edge_count=2 '
               'position=5 staging_ms=17 duration_ms=40\n')
        self.assertEqual(self.imp.staging_ms(log, "g_ab12"), 17)
        self.assertIsNone(self.imp.staging_ms(log, "g_other"))
        self.assertFalse(self.imp.imported("", "g_ab12"))


class F10Plan(unittest.TestCase):
    def test_f10_schedule(self):
        import run_l2q_l4 as l4
        plan = l4.fault_plan("F10", 1801)
        self.assertEqual([s["action"] for s in plan],
                         ["import", "import-moving", "import-kill", "import-kill", "import-kill",
                          "import-excluded"])
        self.assertEqual([s.get("phase") for s in plan if s["action"] == "import-kill"],
                         ["upload", "staging", "after-swap"])
        self.assertEqual(plan, l4.fault_plan("F10", 1801))
        self.assertEqual(len({s["slot"] for s in plan}), l4.IMPORT_SLOTS)

    def test_import_kill_window(self):
        import run_l2q_l4 as l4
        faults = [{"action": "import-kill", "node": "n2", "t_kill_ns": 10, "t_back_ns": 20,
                   "t_end_ns": 30},
                  {"action": "import-kill", "node": "n3", "t_end_ns": 40}]
        self.assertEqual(l4.fault_windows(faults),
                         [{"fault": "import-kill", "node": "n2", "start_ns": 10, "end_ns": 20}])



class F11Driver(unittest.TestCase):
    def test_served_calls_map_the_graph_and_node_indexes(self):
        # Header and lines as cluster-probe writes them (F7 on 4c8fae8, load-main): the
        # graph column is the index in --graphs, the node column the index in --nodes.
        log = ("kind,graph,t_start_ns,lat_ns,status,class,node,hops,moving,moving_wait_ns,"
               "unavailable,resends,unreachable,version,measured,target\n"
               "read,4,1798142421711235000,1479584,200,200,1,0,0,0,0,0,0,2993,1,1\n"
               "read,5,1798142421711235000,1719292,200,200,2,0,0,0,0,0,0,2993,1,2\n"
               "write,4,1798142421800000000,1000,503,graph_moving,0,0,1,0,0,0,0,,1,0\n")
        graphs = ["g0", "g1", "g2", "g3", "gA", "gB"]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "requests.csv"
            path.write_text(log)
            got = l4.served_calls(path, ["n1", "n2", "n3"], graphs, "gA")
            self.assertEqual(got, [{"kind": "read", "node": "n2",
                                    "t_start_ns": 1798142421711235000,
                                    "t_end_ns": 1798142421711235000 + 1479584}])
            # The extra segment names only the moved graph: index 0.
            extra = "kind,graph,t_start_ns,lat_ns,status,class,node\nread,0,5,2,200,200,0\n"
            path.write_text(extra)
            self.assertEqual(l4.served_calls(path, ["n1"], ["gA"], "gA")[0]["node"], "n1")
            self.assertEqual(l4.served_calls(path, ["n1"], ["gA"], "gB"), [])

    def test_f11_schedules(self):
        for scenario, case in (("F11-S", "S"), ("F11-D", "D")):
            plan = l4.fault_plan(scenario, 1801)
            self.assertEqual([s["action"] for s in plan], ["cutover-kill"])
            self.assertEqual(plan[0]["case"], case)
            self.assertEqual(len(plan[0]["picks"]), l4.F11_TRIES)
            self.assertEqual(plan, l4.fault_plan(scenario, 1801))

    def test_watch_events_drop_the_token(self):
        import base64
        import json
        value = {"v": 1, "kind": "migration", "token": "cd" * 32,
                 "record": {"v": 1, "graph": "g1", "source": "n1", "destination": "n2",
                            "epoch": 4, "state": "cutover", "position": 77}}
        b64 = lambda raw: base64.b64encode(raw.encode()).decode()  # noqa: E731
        line = json.dumps({"Header": {"revision": 9}, "Events": [
            {"kv": {"key": b64("/knotrel/n/n1/migrations/g1"), "mod_revision": 9,
                    "value": b64(json.dumps(value))}},
            {"type": 1, "kv": {"key": b64("/knotrel/n/n1/migrations/g1"),
                               "mod_revision": 10}}]})
        events = l4.watch_events(line)
        self.assertEqual([e["state"] for e in events], ["cutover", None])
        self.assertEqual(events[0]["revision"], 9)
        self.assertNotIn("cd" * 32, json.dumps(events))
        self.assertEqual(l4.watch_events("not json"), [])

    def test_cutover_kill_windows(self):
        faults = [{"action": "cutover-kill", "t_end_ns": 99, "tries": [
            {"killed": "n1", "t_kill_ns": 10, "t_window_end_ns": 20},
            {"killed": "n2"},
            {"killed": "n3", "t_kill_ns": 30}]}]
        self.assertEqual(l4.fault_windows(faults), [
            {"fault": "cutover-kill", "node": "n1", "start_ns": 10, "end_ns": 20},
            {"fault": "cutover-kill", "node": "n3", "start_ns": 30, "end_ns": 99}])


class F11NextTry(unittest.TestCase):
    """Amendment A6: the two driver defects behind the FAIL of F11-S seed 1801 on etcd 3.6.5
    (27 December 2026). The driver took a kill in the cutover for a missed one, and then lost a
    node that had just received the first try's graph without having it adopted."""

    PENDING = {"source": "n1", "destination": "n2", "state": "pending", "reason": None}

    def test_fired_is_set_after_the_kill_is_recorded(self):
        watch = l4.MoveWatch.__new__(l4.MoveWatch)
        l4.threading.Thread.__init__(watch, daemon=True)
        t, seen = {}, []

        def kill():
            l4.time.sleep(0.05)  # the kill takes longer than the driver's 10 ms polling
            seen.append(watch.fired.is_set())
            t["t_kill_ns"] = 1

        watch.proc = mock.Mock(stdout=["cutover", "cutover"])
        watch.graph, watch.on_cutover, watch.file = "g1", kill, mock.Mock()
        watch.events, watch.fired, watch.ended = [], l4.threading.Event(), l4.threading.Event()
        event = {"graph": "g1", "key": "/m/g1", "state": "cutover", "revision": 9}
        with mock.patch.object(l4, "watch_events", return_value=[event]):
            watch.start()
            self.assertTrue(watch.fired.wait(5))
            self.assertIn("t_kill_ns", t)
            watch.join(5)
        self.assertEqual(seen, [False])  # once, and not yet announced while it runs

    def test_a_pending_request_is_not_settled(self):
        move = {"source": "n1", "destination": "n2", "epoch": "1", "state": "cutover"}
        self.assertFalse(l4.move_settled({"move": move, "move_request": self.PENDING}))
        # The gap of the failed run: the first move aborted, the second not begun.
        self.assertFalse(l4.move_settled({"move": None, "move_request": self.PENDING}))
        self.assertTrue(l4.move_settled({"move": None, "move_request": None}))
        self.assertTrue(l4.move_settled(
            {"move": None, "move_request": {**self.PENDING, "state": "failed"}}))

    def observation(self, reads_until_moved):
        """Two graphs on n1 and one on n2. The first try's kill misses; its request then stays
        pending for ``reads_until_moved`` reads, after which the graph is on n2."""
        obs = l4.Observation.__new__(l4.Observation)
        obs.graphs, obs.etcd = ["a", "b", "c"], None
        obs.ev = mock.Mock(root=Path("unused"))
        obs.owners = {"a": "n1", "b": "n1", "c": "n2"}
        obs.reads, obs.lost = 0, []

        def detail(gid):
            pending = None
            if gid == "a" and obs.restarted:
                obs.reads += 1
                if obs.reads > reads_until_moved:
                    obs.owners["a"] = "n2"
                else:
                    pending = self.PENDING
            return {"owner": obs.owners[gid], "epoch": "1", "move": None,
                    "move_request": pending}

        obs.restarted = False
        obs.detail = detail
        obs.nodes = {n: mock.Mock(try_req=mock.Mock(return_value=(202, {}, {})))
                     for n in l4.NODES}
        for n in l4.NODES:
            obs.nodes[n].name = n
        obs.running = obs.start_extra = obs.stop_extra = mock.Mock()
        obs.node_events, obs.migration_record = mock.Mock(), mock.Mock()
        obs.restart = lambda node, t: setattr(obs, "restarted", True)
        obs.source_lost = lambda t: obs.lost.append((t["graph"], t["source"], dict(obs.owners)))
        return obs

    def run_tries(self, obs):
        class Watch:
            def __init__(self, etcd, out, source, gid, kill):
                self.kill, self.events = kill, []
                self.fired, self.ended = l4.threading.Event(), l4.threading.Event()

            def start(self):
                self.kill()
                self.fired.set()

            def stop(self):
                pass

        landings = [{"landed": False, "reasons": ["missed"]}, {"landed": True, "reasons": []}]
        record = {}
        with mock.patch.object(l4, "MoveWatch", Watch), \
                mock.patch.object(l4.time, "sleep"), \
                mock.patch.object(l4.o, "f11_landing", side_effect=landings):
            obs.cutover_kill({"case": "S", "picks": [0, 1, 0]}, record)
        return record

    def test_the_next_try_waits_for_the_move_that_starts_again(self):
        obs = self.observation(reads_until_moved=5)
        record = self.run_tries(obs)
        self.assertTrue(record["tries"][0]["settled"])
        # The second try (graph c, on n2) saw graph a already on n2.
        self.assertEqual(obs.lost, [("c", "n2", {"a": "n2", "b": "n1", "c": "n2"})])

    def test_no_next_try_while_the_request_stays_pending(self):
        obs = self.observation(reads_until_moved=10 ** 9)
        with mock.patch.object(l4, "CATALOG_SETTLE_S", 0.01):
            record = self.run_tries(obs)
        self.assertEqual([t["settled"] for t in record["tries"]], [False])
        self.assertNotIn("landed", record)  # "faults applied" is then INCONCLUSIVE
        self.assertEqual(obs.lost, [])

    def test_every_graph_of_the_lost_source_is_adopted(self):
        obs = self.observation(0)
        obs.owners = {"a": "n2", "b": "n1", "c": "n2"}
        obs.nodes["n4"] = mock.Mock(try_req=mock.Mock(return_value=(200, {}, {})))
        obs.stop_load = obs.start_load = mock.Mock()
        obs.extra = {}

        def assign(command, gid, target, *_, **__):
            obs.owners[gid] = target
            return 0, {}, ""

        obs.op = mock.Mock(run=mock.Mock(side_effect=assign))
        t = {"graph": "c", "source": "n2", "destination": "n3"}
        with mock.patch.object(l4.shutil, "rmtree"), mock.patch.object(l4.shutil, "copytree"):
            l4.Observation.source_lost(obs, t)
        self.assertEqual(t["source_graphs"], ["a"])
        self.assertEqual(obs.owners, {"a": "n4", "b": "n1", "c": "n4"})

if __name__ == "__main__":
    unittest.main()

class FaultWindows(unittest.TestCase):
    def test_windows_come_from_recorded_events(self):
        faults = [
            {"action": "kill-node", "node": "n2", "t_kill_ns": 10, "t_back_ns": 40, "t_end_ns": 50},
            {"action": "pause-node", "node": "n3", "t_pause_ns": 60, "t_resume_ns": 75},
            {"action": "exclude-and-adopt", "node": "n1", "t_exclude_start_ns": 80,
             "t_segment_end_ns": 95},
            {"action": "adoption-race", "node": "n2", "t_kill_ns": 100, "t_segment_end_ns": 130},
            {"action": "leader-move", "t_start_ns": 1, "t_end_ns": 2},
        ]
        self.assertEqual([(w["fault"], w["node"], w["start_ns"], w["end_ns"])
                          for w in l4.fault_windows(faults)],
                         [("kill-node", "n2", 10, 40), ("pause-node", "n3", 60, 75),
                          ("exclude-and-adopt", "n1", 80, 95), ("adoption-race", "n2", 100, 130)])

    def test_transport_calls_carry_the_last_attempted_node(self):
        header = ("kind,graph,t_start_ns,lat_ns,status,class,node,hops,moving,moving_wait_ns,"
                  "unavailable,resends,unreachable,version,measured,target")
        rows = ["write,0,100,50,200,200,1,0,0,0,0,0,0,7,1,1",
                "write,1,200,30,0,transport:reset,-1,0,0,0,0,1,0,,1,2",
                "read,2,300,10,0,deadline after transport:timeout,-1,0,0,0,0,0,0,,1,-1",
                "read,0,400,10,0,deadline after 503 graph_moving,-1,0,1,0,0,0,0,,1,0"]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "requests.csv"
            path.write_text(header + "\n" + "\n".join(rows) + "\n")
            calls = l4.transport_calls(path, ["n1", "n2", "n3"])
        self.assertEqual([(c["node"], c["t_start_ns"], c["t_end_ns"]) for c in calls],
                         [("n3", 200, 230), (None, 300, 310)])



class OperatorFiles(unittest.TestCase):
    def test_provision_again_keeps_the_password_and_keys_get_new_paths(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(
                os.environ, {"LIFECYCLE_QUALIFICATION_ROOTS": tmp}):
            op = h.Operator.__new__(h.Operator)
            op.ev = h.Evidence(Path(tmp) / "ev")
            calls = []
            op.run = lambda *a, **k: (calls.append(a), (0, {"public_key": "ab", "kid": "k"}, ""))[1]
            first, _ = op.provision("n3", None)
            before = first.read_bytes()
            again, _ = op.provision("n3", "ab")
            self.assertEqual(again, first)
            self.assertEqual(again.read_bytes(), before)
            k1, _ = op.key("n2")
            k1.write_bytes(b"x")
            k2, _ = op.key("n2")
            self.assertNotEqual(k1, k2)
