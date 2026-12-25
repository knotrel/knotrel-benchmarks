"""Holding back the answer to an operator command's last etcd write (L6 ``--kill-at last-write``).

Killing a command "at its last write" by stopping and polling it races the command's own exit:
the last write lands, and the command exits before the kill arrives (finalize and rollback
missed this way in development runs). Instead, the command reaches each etcd member through a
plain TCP proxy on 127.0.0.1 (TLS passes through untouched; the certificates cover that
address). Bytes from the command to etcd always flow. Before the proxy forwards a chunk from
etcd back to the command, it reads that member's revision over a separate connection; from the
moment the revision has reached the target, it forwards nothing more, on any connection. The
last write is then committed in etcd and its answer never reaches the command, which waits for
it, alive, until the kill: the state the interruption must test (committed, unknown to the
command).

Exactness: the command sends one etcd request at a time and waits for its answer, so while the
answer to write ``k`` waits in the proxy, write ``k + 1`` has not been sent: the revision the
proxy reads is exactly the one write ``k`` produced (when nothing else writes meanwhile, which
the caller checks afterwards: the revision after the command is gone must still be the target).

Cost: one status request per chunk from etcd to the command, while not held.
"""

from __future__ import annotations

import base64
import http.client
import json
import signal
import socket
import ssl
import subprocess
import threading
import time
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

#: How long after the hold the kill is sent: well inside the etcd client's 5 s request timeout
#: (``EtcdConfig::DEFAULT_REQUEST_TIMEOUT``), so the command never gives up on the member or
#: moves to another one before it is killed.
HOLD_KILL_S = 0.3
#: Attempts to read a member's revision before a chunk is forwarded unchecked (recorded).
REVISION_ATTEMPTS = 3


class AnswerHold:
    """TCP proxies, one per upstream ``(host, port)``, that stop forwarding answers once
    ``revision_of(upstream index)`` reaches ``target``.

    ``record`` holds: ``revision`` (read at the hold), ``upstream`` (whose answer was held),
    ``t_hold_ns``, ``checks`` (revision reads), ``held_chunks`` and ``held_bytes`` (not
    forwarded) and ``revision_errors`` (chunks forwarded because no revision could be read).
    """

    def __init__(self, upstreams: Sequence[Tuple[str, int]], revision_of: Callable[[int], int],
                 target: int, host: str = "127.0.0.1") -> None:
        self.upstreams = list(upstreams)
        self.revision_of = revision_of
        self.target = target
        self.host = host
        self.held = threading.Event()
        self.record: Dict[str, Any] = {"target": target, "checks": 0, "held_chunks": 0,
                                       "held_bytes": 0, "revision_errors": 0}
        self._lock = threading.Lock()
        self._listeners: List[socket.socket] = []
        self._sockets: List[socket.socket] = []
        self._closed = False
        self.ports: List[int] = []

    def start(self) -> "AnswerHold":
        for index in range(len(self.upstreams)):
            listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            listener.bind((self.host, 0))
            listener.listen(16)
            self._listeners.append(listener)
            self.ports.append(listener.getsockname()[1])
            threading.Thread(target=self._accept, args=(index, listener), daemon=True).start()
        return self

    def endpoints(self, scheme: str = "https") -> str:
        """The proxies, as a ``KNOTREL_CLUSTER_ETCD_ENDPOINTS`` value, in upstream order."""
        return ",".join(f"{scheme}://{self.host}:{port}" for port in self.ports)

    def close(self) -> None:
        self._closed = True
        for sock in self._listeners + self._sockets:
            try:
                sock.close()
            except OSError:
                pass

    def __enter__(self) -> "AnswerHold":
        return self.start()

    def __exit__(self, *exc: Any) -> None:
        self.close()

    # --- internals ------------------------------------------------------------------------

    def _accept(self, index: int, listener: socket.socket) -> None:
        while not self._closed:
            try:
                client, _ = listener.accept()
            except OSError:
                return
            try:
                upstream = socket.create_connection(self.upstreams[index], timeout=10)
                upstream.settimeout(None)
            except OSError:
                client.close()
                continue
            self._sockets += [client, upstream]
            threading.Thread(target=self._to_upstream, args=(client, upstream),
                             daemon=True).start()
            threading.Thread(target=self._to_client, args=(index, upstream, client),
                             daemon=True).start()

    def _to_upstream(self, client: socket.socket, upstream: socket.socket) -> None:
        """Command to etcd: always forwarded."""
        _pump(client, upstream, lambda data: True)

    def _to_client(self, index: int, upstream: socket.socket, client: socket.socket) -> None:
        """etcd to command: forwarded until the revision reaches the target."""
        _pump(upstream, client, lambda data: self.forward(index, len(data)))

    def forward(self, index: int, size: int) -> bool:
        """Whether a chunk of ``size`` bytes from upstream ``index`` may reach the command.
        Serialized, so no chunk passes while another one finds the target reached."""
        with self._lock:
            if self.held.is_set():
                self.record["held_chunks"] += 1
                self.record["held_bytes"] += size
                return False
            revision = None
            for _ in range(REVISION_ATTEMPTS):
                try:
                    revision = self.revision_of(index)
                    break
                except Exception:  # noqa: BLE001 - any failure to read is recorded
                    continue
            self.record["checks"] += 1
            if revision is None:
                self.record["revision_errors"] += 1
                return True
            if revision >= self.target:
                self.record.update(revision=revision, upstream=index, t_hold_ns=time.time_ns())
                self.record["held_chunks"] += 1
                self.record["held_bytes"] += size
                self.held.set()
                return False
            return True


def _pump(source: socket.socket, sink: socket.socket, allow: Callable[[bytes], bool]) -> None:
    try:
        while True:
            data = source.recv(65536)
            if not data:
                break
            if allow(data):
                sink.sendall(data)
    except OSError:
        pass
    finally:
        for sock in (source, sink):
            try:
                sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass


def hold_and_kill(hold: AnswerHold, start: Callable[[], subprocess.Popen], limit_s: float,
                  hold_kill_s: float = HOLD_KILL_S) -> Tuple[subprocess.Popen, Dict[str, Any]]:
    """Starts the command (``start``, which must point it at ``hold.endpoints()``), waits until
    the hold or the command's end, and ``hold_kill_s`` after the hold sends ``SIGKILL`` to the
    command, then still alive. Returns the process (ended) and what happened: ``held``,
    ``alive_at_kill``, ``hold_to_kill_ms`` and the hold's record. Raises ``TimeoutError`` (the
    command killed) when neither happens within ``limit_s``."""
    proc = start()
    t0 = time.monotonic()
    while not hold.held.wait(0.005):
        if proc.poll() is not None:
            break
        if time.monotonic() - t0 > limit_s:
            proc.kill()
            proc.wait()
            raise TimeoutError(f"the command neither ended nor reached the hold in {limit_s} s")
    out: Dict[str, Any] = {"method": "answer-hold", "held": hold.held.is_set()}
    if out["held"]:
        time.sleep(hold_kill_s)
        out["alive_at_kill"] = proc.poll() is None
        if out["alive_at_kill"]:
            proc.send_signal(signal.SIGKILL)
        out["hold_to_kill_ms"] = round((time.time_ns() - hold.record["t_hold_ns"]) / 1e6)
    proc.wait(timeout=60)
    out["record"] = dict(hold.record)
    return proc, out


class EtcdRevision:
    """A member's revision (``/v3/maintenance/status``, ``header.revision``) over its own TLS
    connection, with the operator's client certificate; as root when etcd asks for a token."""

    def __init__(self, upstreams: Sequence[Tuple[str, int]], ca: str, cert: str, key: str,
                 root_password: Optional[str] = None, timeout: float = 2.0) -> None:
        self.upstreams = list(upstreams)
        self.context = ssl.create_default_context(cafile=ca)
        self.context.load_cert_chain(cert, key)
        self.root_password = root_password
        self.timeout = timeout
        self.token: Optional[str] = None

    def _post(self, index: int, path: str, body: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
        host, port = self.upstreams[index]
        conn = http.client.HTTPSConnection(host, port, context=self.context,
                                           timeout=self.timeout)
        try:
            headers = {"Content-Type": "application/json"}
            if self.token:
                headers["Authorization"] = self.token
            conn.request("POST", path, json.dumps(body), headers)
            reply = conn.getresponse()
            return reply.status, json.loads(reply.read() or b"{}")
        finally:
            conn.close()

    def _call(self, index: int, path: str, body: Dict[str, Any]) -> Dict[str, Any]:
        status, reply = self._post(index, path, body)
        if status != 200 and self.root_password is not None:
            _, auth = self._post(index, "/v3/auth/authenticate",
                                 {"name": "root", "password": self.root_password})
            self.token = auth.get("token")
            status, reply = self._post(index, path, body)
        if status != 200:
            raise RuntimeError(f"{path} on member {index}: HTTP {status} {reply}")
        return reply

    def __call__(self, index: int) -> int:
        return int(self._call(index, "/v3/maintenance/status", {})["header"]["revision"])

    def mod_revision(self, index: int, key: str) -> Optional[int]:
        """The revision that last wrote ``key`` on member ``index`` (None if absent)."""
        reply = self._call(index, "/v3/kv/range",
                           {"key": base64.b64encode(key.encode()).decode()})
        kvs = reply.get("kvs") or []
        return int(kvs[0]["mod_revision"]) if kvs else None


def upstreams_of(endpoints: str) -> List[Tuple[str, int]]:
    """``https://host:port,...`` as ``[(host, port), ...]``."""
    out = []
    for endpoint in endpoints.split(","):
        hostport = endpoint.split("://", 1)[-1].rstrip("/")
        host, _, port = hostport.rpartition(":")
        out.append((host, int(port)))
    return out
