"""Driver of the client TLS cost measurement (``results/v1.9.0-client-tls/PLAN.md``).

    python3 scripts/run_v190t.py --server BIN --server-commit SHA --probe BIN --out DIR
        [--settings FILE] [--case NAME ...] [--repetitions N]

Every run starts a new ``knotrel-server`` in memory only, builds the graph, sends one load and
stops the server. A repetition runs every arm of every case once, in an order drawn from the
seed; the arms of a case send the same requests. Results go to ``DIR/runs.jsonl``, one line for
each run; started again on the same directory with the same inputs, it does the missing runs.
"""

from __future__ import annotations

import argparse
import hashlib
import http.client
import json
import os
import platform
import signal
import socket
import ssl
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cli_paths  # noqa: E402
import l2q_cluster as h  # noqa: E402
import v190r_lab as lab  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SETTINGS = ROOT / "results" / "v1.9.0-client-tls" / "settings.json"
#: The arms, with the flags they add to a load.
ARMS: Dict[str, List[str]] = {"plain": [], "tls": [],
                              "tls-full": ["--resumption", "off"], "tls-resumed": []}


def schedule(settings: Dict[str, Any], cases: Optional[List[str]] = None,
             repetitions: Optional[int] = None) -> List[Dict[str, Any]]:
    """Every run, in order. The arms of a case share the seed of their repetition."""
    def draw(*parts: Any) -> int:
        """A number that depends only on the seed of the settings and on ``parts``."""
        text = "/".join(map(str, (settings["seed"], *parts)))
        return int.from_bytes(hashlib.sha256(text.encode()).digest()[:4], "big")

    out = []
    for repetition in range(settings["repetitions"]):
        runs = []
        for case, values in settings["cases"].items():
            seed = draw("requests", case, repetition)
            runs += [{"case": case, "arm": arm, "repetition": repetition, "seed": seed}
                     for arm in values["arms"]]
        out += sorted(runs, key=lambda run: draw("order", name(run)))
    return [run for run in out if (not cases or run["case"] in cases)
            and (repetitions is None or run["repetition"] < repetitions)]


def name(run: Dict[str, Any]) -> str:
    return f"{run['case']}/{run['arm']}/{run['repetition']}"


def certificates(directory: Path) -> Dict[str, Path]:
    """A CA and a certificate for ``localhost`` that it signed, both ECDSA P-256."""
    def openssl(*argv: str) -> None:
        subprocess.run(["openssl", *argv], check=True, capture_output=True, cwd=directory)
    (directory / "ca.cnf").write_text(
        "[req]\ndistinguished_name=dn\nx509_extensions=ca\nprompt=no\n[dn]\nCN=v190t CA\n"
        "[ca]\nbasicConstraints=critical,CA:TRUE\nkeyUsage=critical,keyCertSign\n")
    (directory / "leaf.cnf").write_text(
        "basicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature\n"
        "extendedKeyUsage=serverAuth\nsubjectAltName=DNS:localhost\n")
    for key in ("ca", "leaf"):
        openssl("genpkey", "-algorithm", "EC", "-pkeyopt", "ec_paramgen_curve:P-256",
                "-out", f"{key}.key")
    openssl("req", "-x509", "-new", "-key", "ca.key", "-sha256", "-days", "30",
            "-config", "ca.cnf", "-out", "ca.pem")
    openssl("req", "-new", "-key", "leaf.key", "-subj", "/CN=localhost", "-config", "ca.cnf",
            "-out", "leaf.csr")
    openssl("x509", "-req", "-in", "leaf.csr", "-CA", "ca.pem", "-CAkey", "ca.key",
            "-set_serial", "2", "-sha256", "-days", "30", "-extfile", "leaf.cnf",
            "-out", "leaf.pem")
    return {key: directory / file for key, file in
            (("ca", "ca.pem"), ("cert", "leaf.pem"), ("key", "leaf.key"))}


def free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


class Server:
    """One ``knotrel-server`` in memory only, plain or with TLS on its client listener."""

    def __init__(self, binary: Path, log: Path, certs: Optional[Dict[str, Path]]) -> None:
        self.port = free_port()
        self.certs = certs
        env = {"KNOTREL_ADDR": f"127.0.0.1:{self.port}", "RUST_LOG": "warn"}
        if certs:
            env.update(KNOTREL_TLS="server", KNOTREL_TLS_CERT_FILE=str(certs["cert"]),
                       KNOTREL_TLS_KEY_FILE=str(certs["key"]))
        self.log = log.open("ab")
        self.process = subprocess.Popen([str(binary)], env=env, stdout=self.log,
                                        stderr=subprocess.STDOUT)

    def ready(self) -> bool:
        if self.certs:
            context = ssl.create_default_context(cafile=str(self.certs["ca"]))
            client: http.client.HTTPConnection = http.client.HTTPSConnection(
                "localhost", self.port, timeout=2, context=context)
        else:
            client = http.client.HTTPConnection("127.0.0.1", self.port, timeout=2)
        try:
            client.request("GET", "/ready")
            return client.getresponse().status == 200
        except OSError:
            if self.process.poll() is not None:
                raise lab.Failure(f"the server ended: {self.process.returncode}") from None
            return False
        finally:
            client.close()

    def stop(self) -> None:
        self.process.send_signal(signal.SIGTERM)
        try:
            self.process.wait(30)
        except subprocess.TimeoutExpired:
            self.process.kill()
            self.process.wait()
        self.log.close()


def probe(argv: List[str], timeout: float) -> Dict[str, Any]:
    try:
        done = subprocess.run(argv, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        raise lab.Failure("tls-probe did not end") from None
    if done.returncode != 0:
        raise lab.Failure(f"tls-probe: {done.returncode} {done.stderr[-500:]}")
    return json.loads(done.stdout.strip().splitlines()[-1])


def execute(run: Dict[str, Any], settings: Dict[str, Any], args: argparse.Namespace,
            certs: Dict[str, Path], log: Path) -> Dict[str, Any]:
    """One run: a new server, its graph, one load, and the server's CPU time during it."""
    case, tls = settings["cases"][run["case"]], run["arm"] != "plain"
    server = Server(args.server, log, certs if tls else None)
    try:
        lab.until("the server is ready", server.ready, 30)
        common = ["--addr", f"127.0.0.1:{server.port}", "--nodes", str(settings["nodes"])]
        if tls:
            common += ["--ca", str(certs["ca"]), "--name", "localhost"]
        probe([str(args.probe), "setup", *common], 60)
        seconds = settings["warmup_s"] + settings["seconds"]
        argv = [str(args.probe), "load", *common, "--pairs", str(case["pairs"]),
                "--seed", str(run["seed"]), "--rate", str(case["rate"]),
                "--duration-s", str(seconds), "--warmup-s", str(settings["warmup_s"]),
                "--workers", str(settings["workers"]), *ARMS[run["arm"]]]
        if run["case"].startswith("new-"):
            argv += ["--connections", "new"]
        before = lab.usage(server.process.pid)
        summary = probe(argv, seconds + 60)
        after = lab.usage(server.process.pid)
    finally:
        server.stop()
    return {**run, "summary": summary, "cpu_s": after["cpu_s"] - before["cpu_s"],
            "requests": case["rate"] * seconds, "footprint": after["footprint"]}


def inputs(args: argparse.Namespace, settings: Dict[str, Any]) -> Dict[str, Any]:
    """What the results depend on: a directory holds the runs of one set of inputs."""
    return {"settings": settings, "server_commit": args.server_commit,
            "server_sha256": h.sha256_file(args.server),
            "probe_sha256": h.sha256_file(args.probe),
            "scripts_sha256": {path: h.sha256_file(ROOT / path) for path in
                               ("scripts/run_v190t.py", "scripts/v190r_lab.py")},
            "host": {"system": platform.platform(), "machine": platform.machine(),
                     "cores": os.cpu_count()}}


def finished(path: Path) -> set:
    if not path.exists():
        return set()
    return {name(json.loads(line)) for line in path.read_text().splitlines()}


def parse(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for program in ("server", "probe"):
        parser.add_argument(f"--{program}", required=True, type=lambda value, program=program:
                            cli_paths.confined_executable(value, program))
    parser.add_argument("--server-commit", required=True)
    parser.add_argument("--out", required=True,
                        type=lambda value: cli_paths.confined(value, "out"))
    parser.add_argument("--settings", default=SETTINGS,
                        type=lambda value: cli_paths.confined(value, "settings"))
    parser.add_argument("--case", action="append")
    parser.add_argument("--repetitions", type=int)
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse(argv)
    settings = json.loads(args.settings.read_text())
    args.out.mkdir(parents=True, exist_ok=True)
    now, kept = inputs(args, settings), args.out / "inputs.json"
    if kept.exists() and json.loads(kept.read_text()) != now:
        print(f"{args.out} holds runs of other inputs", file=sys.stderr)
        return 2
    kept.write_text(json.dumps(now, indent=1) + "\n")
    path = args.out / "runs.jsonl"
    done = finished(path)
    todo = [run for run in schedule(settings, args.case, args.repetitions)
            if name(run) not in done]
    failed = 0
    with tempfile.TemporaryDirectory(prefix="v190t-") as temporary:
        certs = certificates(Path(temporary))
        for index, run in enumerate(todo, 1):
            started = time.time()
            try:
                result = execute(run, settings, args, certs, args.out / "server.log")
            except lab.Failure as error:
                failed += 1
                with (args.out / "failures.jsonl").open("a") as out:
                    out.write(json.dumps({**run, "started": started, "error": str(error)}) + "\n")
                print(f"{index}/{len(todo)} {name(run)}: {error}", flush=True)
                continue
            with path.open("a") as out:
                out.write(json.dumps({**result, "started": started}) + "\n")
            print(f"{index}/{len(todo)} {name(run)} done", flush=True)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
