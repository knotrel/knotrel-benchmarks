"""Bulk import helpers for scenario F10 of the v1.8.0 layout-2 qualification (amendment A1).

The route is ``POST /v1/graphs/{graph_id}/import`` of knotrel 1.8.0 (ADR 0048,
``docs/http-api.md``, "Bulk import"): newline-delimited JSON, one node (``["1"]``) or edge
(``["1","2"]``) per line, ``Content-Type: application/x-ndjson``, into a durable graph that was
never written. The position of the imported graph is its number of nodes plus edges.

``upload`` sends the body with chunked transfer encoding over a plain socket, so the driver can
act at a chosen point of the upload: after a fraction of the lines (a kill during the upload),
right after the last byte (a kill during staging), or after the answer (a kill after the swap).
"""

from __future__ import annotations

import json
import re
import select
import socket
import time
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence, Tuple

MEDIA_TYPE = "application/x-ndjson"
#: Lines per chunk of the upload.
CHUNK_LINES = 500
IMPORTED_LINE = re.compile(r'graph_imported.*?graph_id="?(?P<graph>[A-Za-z0-9_.-]+)"?'
                           r'.*?staging_ms=(?P<staging>\d+)')
ANSI = re.compile(r"\x1b\[[0-9;]*m")


def body_lines(n: int, edges: Iterable[Tuple[int, int]]) -> List[bytes]:
    """The import body of nodes ``0..n`` and ``edges``, one line each: nodes first, then
    edges. Its position after the import is ``n + len(edges)``."""
    lines = [b'["%d"]\n' % i for i in range(n)]
    lines.extend(b'["%d","%d"]\n' % (a, b) for a, b in edges)
    return lines


def staging_ms(log_text: str, graph: str) -> Optional[int]:
    """The ``staging_ms`` the node logged when it published ``graph`` by import, if any."""
    for line in ANSI.sub("", log_text).splitlines():
        match = IMPORTED_LINE.search(line)
        if match and match.group("graph") == graph:
            return int(match.group("staging"))
    return None


def imported(log_text: str, graph: str) -> bool:
    """Whether the node logged a publication of ``graph`` by import."""
    return staging_ms(log_text, graph) is not None


def parse_answer(raw: bytes) -> Tuple[int, Any]:
    """Status and decoded body of a raw HTTP/1.1 answer; ``(0, None)`` if there is none."""
    head, sep, body = raw.partition(b"\r\n\r\n")
    if not sep:
        return 0, None
    lines = head.decode("latin-1").split("\r\n")
    parts = lines[0].split(" ", 2)
    if len(parts) < 2 or not parts[1].isdigit():
        return 0, None
    headers = {k.strip().lower(): v.strip() for k, _, v in
               (line.partition(":") for line in lines[1:])}
    if headers.get("transfer-encoding", "").lower() == "chunked":
        out, rest = b"", body
        while rest:
            size_line, _, rest = rest.partition(b"\r\n")
            size = int(size_line.split(b";")[0] or b"0", 16)
            if size == 0:
                break
            out, rest = out + rest[:size], rest[size + 2:]
        body = out
    try:
        value: Any = json.loads(body) if body else None
    except ValueError:
        value = body.decode("utf-8", "replace")
    return int(parts[1]), value


def upload(port: int, path: str, lines: Sequence[bytes], *,
           cut_after: Optional[int] = None, on_cut: Optional[Callable[[], None]] = None,
           after_send: Optional[Callable[[socket.socket], None]] = None,
           timeout: float = 120.0) -> Dict[str, Any]:
    """Sends one import and reads its answer.

    ``cut_after``: after that many lines, ``on_cut()`` runs and the body is not finished (a
    kill during the upload). ``after_send(sock)`` runs once the last byte is sent, before the
    answer is read (a kill during staging). Returns ``status`` (0 when no answer came),
    ``code`` and ``body``, the lines sent, and the times (Unix ns) of the start, the last byte
    sent and the answer. A server that answers before reading the body (a refusal) breaks the
    upload: its answer is still read."""
    out: Dict[str, Any] = {"t_start_ns": time.time_ns(), "lines_sent": 0, "status": 0,
                           "code": None, "body": None, "send_error": None}
    try:
        sock = socket.create_connection(("127.0.0.1", port), timeout=timeout)
    except OSError as failure:
        out["send_error"] = f"connect: {failure}"
        out["t_answer_ns"] = time.time_ns()
        return out
    try:
        try:
            sock.sendall((f"POST {path} HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\n"
                          f"Content-Type: {MEDIA_TYPE}\r\nTransfer-Encoding: chunked\r\n"
                          "Connection: close\r\n\r\n").encode())
            for start in range(0, len(lines), CHUNK_LINES):
                if cut_after is not None and start >= cut_after:
                    break
                end = min(start + CHUNK_LINES, len(lines))
                if cut_after is not None:
                    end = min(end, cut_after)
                data = b"".join(lines[start:end])
                sock.sendall(b"%x\r\n" % len(data) + data + b"\r\n")
                out["lines_sent"] = end
            if cut_after is not None and on_cut is not None:
                out["t_cut_ns"] = time.time_ns()
                on_cut()
            else:
                sock.sendall(b"0\r\n\r\n")
                out["t_sent_ns"] = time.time_ns()
                if after_send is not None:
                    after_send(sock)
        except OSError as failure:
            out["send_error"] = f"{type(failure).__name__}: {failure}"
        raw = b""
        try:
            while True:
                part = sock.recv(65536)
                if not part:
                    break
                raw += part
        except OSError as failure:
            out["recv_error"] = f"{type(failure).__name__}: {failure}"
        out["t_answer_ns"] = time.time_ns()
        out["status"], out["body"] = parse_answer(raw)
        if isinstance(out["body"], dict):
            out["code"] = out["body"].get("code")
    finally:
        sock.close()
    return out


def answered(sock: socket.socket) -> bool:
    """Whether an answer (or the close) is already waiting on ``sock``, without reading it."""
    readable, _, _ = select.select([sock], [], [], 0)
    return bool(readable)
