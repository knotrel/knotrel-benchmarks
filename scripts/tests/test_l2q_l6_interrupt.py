"""Unit tests of the host-lock check and of L6's stepped kill (``Upgrade.step_until``)."""

from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import l2q_cluster as h  # noqa: E402
import run_l2q_l6 as l6  # noqa: E402

# A stand-in for an operator command: three "writes" (a counter in a file) a few
# milliseconds apart, then exit 0, like finalize's three revisions.
WRITER = """
import sys, time
path = sys.argv[1]
for i in range(1, 4):
    open(path, "w").write(str(i))
    time.sleep(0.003)
"""


class HostLock(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.lock = Path(self.tmp.name) / "lock"
        self.env = mock.patch.dict(os.environ, {"KNOTREL_QUAL_HOST_LOCK": str(self.lock)})
        self.env.start()

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def take(self, pid):
        self.lock.mkdir()
        (self.lock / "owner.json").write_text(json.dumps({"pid": pid, "what": "test"}))

    def test_not_held(self):
        with self.assertRaisesRegex(h.InfrastructureFailure, "is not held"):
            h.require_host_lock()

    def test_held_by_a_parent(self):
        self.take(os.getppid())
        got = h.require_host_lock()
        self.assertEqual(got["owner"]["pid"], os.getppid())
        self.assertIn(os.getpid(), got["driver_ancestors"])

    def test_held_by_someone_else(self):
        other = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(5)"])
        try:
            self.take(other.pid)
            with self.assertRaisesRegex(h.InfrastructureFailure, "not by this driver"):
                h.require_host_lock()
        finally:
            other.kill()
            other.wait()


class SteppedKill(unittest.TestCase):
    def run_case(self, target, script=WRITER):
        with tempfile.TemporaryDirectory() as tmp:
            counter = Path(tmp) / "rev"
            counter.write_text("0")
            up = l6.Upgrade.__new__(l6.Upgrade)
            up.revision = lambda: int(counter.read_text() or 0)
            proc = subprocess.Popen([sys.executable, "-c", script, str(counter)])
            out = up.step_until(proc, "finalize", 0, target)
            proc.wait(timeout=10)
            return out, proc.returncode, int(counter.read_text())

    def test_kill_lands_inside_three_quick_writes(self):
        for _ in range(5):
            out, code, last = self.run_case(1)
            self.assertEqual(code, -signal.SIGKILL, out)
            self.assertGreaterEqual(out["killed_at_revision"], 1)
            self.assertLess(last, 3, out)     # killed before its last write

    def test_a_hanging_command_is_an_infrastructure_failure(self):
        with mock.patch.object(l6, "STEP_LIMIT_S", 0.3):
            with self.assertRaises(h.InfrastructureFailure):
                self.run_case(1, script="import time; time.sleep(30)")

    def test_finished_first_is_not_killed(self):
        out, code, _ = self.run_case(99)
        self.assertEqual(code, 0)
        self.assertNotIn("killed_at_revision", out)


if __name__ == "__main__":
    unittest.main()
