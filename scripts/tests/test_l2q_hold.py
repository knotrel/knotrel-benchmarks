"""Unit tests of the answer hold that places L6's last-write kill (``l2q_hold``)."""

from __future__ import annotations

import signal
import socket
import subprocess
import sys
import threading
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import l2q_cluster as h  # noqa: E402
import l2q_hold as hold  # noqa: E402
import run_l2q_l6 as l6  # noqa: E402
from unittest import mock  # noqa: E402

# A stand-in for an operator command: connects to the first endpoint, sends "w\n" writes one at
# a time and waits for each answer line before the next, like the etcd client; exits 0 after
# the last answer.
WRITER = """
import socket, sys
host, port = sys.argv[1].split("://")[1].split(",")[0].rsplit(":", 1)
n = int(sys.argv[2])
s = socket.create_connection((host, int(port)))
f = s.makefile("rb")
for i in range(n):
    s.sendall(b"w\\n")
    if not f.readline():
        sys.exit(3)
"""


class FakeEtcd:
    """A TCP server where each "w" line is a write: it bumps the revision, then answers it."""

    def __init__(self, start: int = 100) -> None:
        self.revision = start
        self.writes = 0
        self.lock = threading.Lock()
        self.listener = socket.socket()
        self.listener.bind(("127.0.0.1", 0))
        self.listener.listen(8)
        self.address = self.listener.getsockname()
        threading.Thread(target=self.serve, daemon=True).start()

    def serve(self) -> None:
        while True:
            try:
                conn, _ = self.listener.accept()
            except OSError:
                return
            threading.Thread(target=self.handle, args=(conn,), daemon=True).start()

    def handle(self, conn: socket.socket) -> None:
        with conn, conn.makefile("rb") as reader:
            for line in reader:
                if line.strip() == b"w":
                    with self.lock:
                        self.revision += 1
                        self.writes += 1
                        rev = self.revision
                    conn.sendall(f"ok {rev}\n".encode())

    def revision_of(self, index: int) -> int:
        with self.lock:
            return self.revision

    def close(self) -> None:
        self.listener.close()


class AnswerHoldTest(unittest.TestCase):
    def setUp(self):
        self.etcd = FakeEtcd()

    def tearDown(self):
        self.etcd.close()

    def client(self, answers: hold.AnswerHold) -> socket.socket:
        sock = socket.create_connection(("127.0.0.1", answers.ports[0]), timeout=2)
        return sock

    def test_answers_flow_until_the_target_then_none(self):
        with hold.AnswerHold([self.etcd.address], self.etcd.revision_of, 102) as answers:
            sock = self.client(answers)
            reader = sock.makefile("rb")
            sock.sendall(b"w\n")
            self.assertEqual(reader.readline(), b"ok 101\n")
            sock.sendall(b"w\n")                    # the target write: committed, answer held
            sock.settimeout(0.3)
            with self.assertRaises(socket.timeout):
                reader.readline()
            self.assertTrue(answers.held.is_set())
            self.assertEqual(answers.record["revision"], 102)
            self.assertEqual(answers.record["upstream"], 0)
            self.assertEqual(self.etcd.writes, 2)
            sock.close()

    def test_requests_still_flow_while_held(self):
        with hold.AnswerHold([self.etcd.address], self.etcd.revision_of, 101) as answers:
            sock = self.client(answers)
            sock.sendall(b"w\n")
            self.assertTrue(answers.held.wait(2))
            sock.sendall(b"w\n")                    # reaches etcd; its answer is held too
            deadline = time.monotonic() + 2
            while self.etcd.writes < 2 and time.monotonic() < deadline:
                time.sleep(0.01)
            self.assertEqual(self.etcd.writes, 2)
            time.sleep(0.1)
            self.assertGreaterEqual(answers.record["held_chunks"], 2)
            sock.close()

    def test_a_failed_revision_read_forwards_and_is_counted(self):
        calls = {"n": 0}

        def flaky(index):
            calls["n"] += 1
            raise OSError("down")

        with hold.AnswerHold([self.etcd.address], flaky, 101) as answers:
            sock = self.client(answers)
            reader = sock.makefile("rb")
            sock.sendall(b"w\n")
            self.assertEqual(reader.readline(), b"ok 101\n")
            self.assertFalse(answers.held.is_set())
            self.assertEqual(answers.record["revision_errors"], 1)
            self.assertEqual(calls["n"], hold.REVISION_ATTEMPTS)
            sock.close()

    def test_the_kill_lands_on_a_live_process_after_its_last_write(self):
        with hold.AnswerHold([self.etcd.address], self.etcd.revision_of, 103) as answers:
            proc, out = hold.hold_and_kill(
                answers, lambda: subprocess.Popen(
                    [sys.executable, "-c", WRITER, answers.endpoints("tcp"), "3"]),
                limit_s=10, hold_kill_s=0.1)
        self.assertEqual(proc.returncode, -signal.SIGKILL)
        self.assertTrue(out["held"])
        self.assertTrue(out["alive_at_kill"])
        self.assertGreaterEqual(out["hold_to_kill_ms"], 100)
        self.assertEqual(out["record"]["revision"], 103)
        self.assertEqual(self.etcd.writes, 3)       # every write landed, none after

    def test_repeated_placement_never_misses(self):
        for _ in range(20):
            target = self.etcd.revision + 4
            with hold.AnswerHold([self.etcd.address], self.etcd.revision_of, target) as answers:
                proc, out = hold.hold_and_kill(
                    answers, lambda: subprocess.Popen(
                        [sys.executable, "-c", WRITER, answers.endpoints("tcp"), "4"]),
                    limit_s=10, hold_kill_s=0.02)
            self.assertEqual(proc.returncode, -signal.SIGKILL)
            self.assertEqual(self.etcd.revision, target)

    def test_a_command_that_ends_first_is_not_held(self):
        with hold.AnswerHold([self.etcd.address], self.etcd.revision_of, 200) as answers:
            proc, out = hold.hold_and_kill(
                answers, lambda: subprocess.Popen(
                    [sys.executable, "-c", WRITER, answers.endpoints("tcp"), "2"]),
                limit_s=10, hold_kill_s=0.05)
        self.assertEqual(proc.returncode, 0)
        self.assertFalse(out["held"])
        self.assertNotIn("alive_at_kill", out)

    def test_neither_end_nor_hold_times_out(self):
        with hold.AnswerHold([self.etcd.address], self.etcd.revision_of, 200) as answers:
            with self.assertRaises(TimeoutError):
                hold.hold_and_kill(answers, lambda: subprocess.Popen(
                    [sys.executable, "-c", "import time; time.sleep(30)"]), limit_s=0.2)

    def test_endpoints_and_upstreams(self):
        self.assertEqual(hold.upstreams_of("https://127.0.0.1:2379,https://localhost:23790/"),
                         [("127.0.0.1", 2379), ("localhost", 23790)])
        answers = hold.AnswerHold([("127.0.0.1", 1), ("127.0.0.1", 2)], lambda i: 0, 1).start()
        try:
            self.assertEqual(answers.endpoints(),
                             ",".join(f"https://127.0.0.1:{p}" for p in answers.ports))
        finally:
            answers.close()


class KeyRevision(unittest.TestCase):
    def reader(self, replies):
        reader = hold.EtcdRevision.__new__(hold.EtcdRevision)
        reader.root_password, reader.token = "pw", None
        reader._post = mock.Mock(side_effect=replies)
        return reader

    def test_mod_revision_of_a_present_key(self):
        reader = self.reader([(200, {"kvs": [{"mod_revision": "861"}]})])
        self.assertEqual(reader.mod_revision(0, "/knotrel/admin/layout"), 861)
        path, body = reader._post.call_args[0][1:]
        self.assertEqual(path, "/v3/kv/range")
        self.assertEqual(body["key"], "L2tub3RyZWwvYWRtaW4vbGF5b3V0")

    def test_absent_key(self):
        self.assertIsNone(self.reader([(200, {})]).mod_revision(0, "/k"))

    def test_authenticates_once_when_asked(self):
        reader = self.reader([(401, {}), (200, {"token": "t"}),
                              (200, {"header": {"revision": "5"}})])
        self.assertEqual(reader(0), 5)
        self.assertEqual(reader.token, "t")


class SwitchTarget(unittest.TestCase):
    """Where the two ``run`` points are held, from the reference's switch revision."""

    def target(self, interrupt, seeded, switched, before=800):
        up = l6.Upgrade.__new__(l6.Upgrade)
        up.op = mock.Mock(env={"KNOTREL_CLUSTER_ETCD_CA_FILE": "ca",
                               "KNOTREL_OPERATOR_ETCD_CERT_FILE": "c",
                               "KNOTREL_OPERATOR_ETCD_KEY_FILE": "k"})
        reference = {}
        with mock.patch.object(hold, "EtcdRevision") as reader:
            reader.return_value.mod_revision.return_value = switched
            got = up.switch_target(interrupt, seeded, before, "https://127.0.0.1:1", reference)
        return got, reference

    def test_after_the_switch_holds_at_the_switch_write(self):
        self.assertEqual(self.target("run-after-switch", 2, 812)[0], 12)

    def test_before_the_switch_keeps_the_seeded_k(self):
        got, reference = self.target("run-before-switch", 3, 812)
        self.assertEqual(got, 3)
        self.assertEqual(reference, {"switch": 12, "seeded_k": 3})

    def test_before_the_switch_is_never_the_switch_itself(self):
        self.assertEqual(self.target("run-before-switch", 12, 812)[0], 11)
        self.assertEqual(self.target("run-before-switch", 40, 812)[0], 11)

    def test_no_switch_in_the_reference_is_an_infrastructure_failure(self):
        with self.assertRaises(h.InfrastructureFailure):
            self.target("run-after-switch", 1, None)
        with self.assertRaises(h.InfrastructureFailure):
            self.target("run-after-switch", 1, 790)


if __name__ == "__main__":
    unittest.main()
