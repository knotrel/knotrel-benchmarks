#!/usr/bin/env python3
"""Derives a knotrel-benchmarks lockfile for one knotrel arm (v1.2.0 attempt 3, knotrel#182).

    derive_arm_lock.py LOCK_IN LOCK_OUT KNOTREL_CHECKOUT

The tooling's lockfiles serve both arms of a campaign. They differ from what each arm's
``knotrel-core`` needs in two ways only:

- the ``knotrel-core`` version line (as the A harness derivation of ``prepare_v120q.sh``);
- ``nohash-hasher``: v1.1.0's core depends on it, the candidate's does not (knotrel#210);
- since knotrel#215 (attempt 4), the rest of ``knotrel-core``'s dependency list: the candidate's
  core no longer depends on ``fixedbitset`` (a dev-dependency now), v1.1.0's does. A package
  dropped from the list whose stanza nothing else in the lockfile references is dropped too;
  a package added to it must already have exactly one stanza in the lockfile.

This script rewrites exactly those things to match KNOTREL_CHECKOUT's
``crates/knotrel-core/Cargo.toml`` and ``Cargo.toml`` and leaves every other byte as it is, so
``cargo build --locked`` accepts the result. The ``nohash-hasher`` entry it inserts is the one
of the published 0.2.0 crate (the version every knotrel release up to v1.1.0 locks). A
lockfile that already matches is copied unchanged.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cli_paths import confined, confined_directory  # noqa: E402

NOHASH_STANZA = ('[[package]]\nname = "nohash-hasher"\nversion = "0.2.0"\n'
                 'source = "registry+https://github.com/rust-lang/crates.io-index"\n'
                 'checksum = "2bf50223579dc7cdcfb3bfcacf7069ff68243f8c363f62ffa99cf000a6b9c451"\n')


def core_needs_nohash(knotrel: Path) -> bool:
    manifest = (knotrel / "crates" / "knotrel-core" / "Cargo.toml").read_text()
    deps = manifest.split("[dependencies]", 1)[1].split("\n[", 1)[0]
    return re.search(r"^nohash-hasher\b", deps, re.M) is not None


def core_dependencies(knotrel: Path) -> set:
    """The names in ``[dependencies]`` of the arm's ``crates/knotrel-core/Cargo.toml``."""
    manifest = (knotrel / "crates" / "knotrel-core" / "Cargo.toml").read_text()
    deps = manifest.split("[dependencies]", 1)[1].split("\n[", 1)[0]
    return set(re.findall(r"^([A-Za-z0-9_-]+)\s*(?:\.|=)", deps, re.M))


def _dep_name(line: str) -> str:
    return line.strip().strip('",').split(" ")[0]


def core_version(knotrel: Path) -> str:
    match = re.search(r'^version = "([^"]+)"', (knotrel / "Cargo.toml").read_text(), re.M)
    if not match:
        raise SystemExit(f"no workspace version in {knotrel}/Cargo.toml")
    return match.group(1)


def derive(text: str, version: str, nohash: bool, deps: "set | None" = None) -> str:
    """``deps``: the arm's core dependency names (``core_dependencies``); when given, core
    dependency lines not among them are dropped, with any stanza left unreferenced."""
    blocks = text.split("\n\n")
    out = []
    dropped: set = set()
    has_stanza = any(b.startswith('[[package]]\nname = "nohash-hasher"\n') for b in blocks)
    core_seen = 0
    for block in blocks:
        if block.startswith('[[package]]\nname = "nohash-hasher"\n'):
            if nohash:
                out.append(block)
            continue
        if block.startswith('[[package]]\nname = "knotrel-core"\n'):
            core_seen += 1
            block = re.sub(r'^version = "[^"]+"', f'version = "{version}"', block, count=1,
                           flags=re.M)
            head, sep, rest = block.partition("dependencies = [\n")
            if not sep:
                raise SystemExit("knotrel-core has no dependency list")
            items, _, tail = rest.partition("]")
            names = [line for line in items.split("\n") if line.strip()]
            names = [n for n in names if n.strip() != '"nohash-hasher",']
            if deps is not None:
                dropped = {_dep_name(n) for n in names if _dep_name(n) not in deps}
                names = [n for n in names if _dep_name(n) in deps]
                present = {_dep_name(n) for n in names}
                for name in sorted(deps - present - {"nohash-hasher"}):
                    # A core dependency the lockfile already carries (one version), such as
                    # fixedbitset for v1.1.0 when the tooling lock follows the candidate.
                    versions = re.findall(rf'^\[\[package\]\]\nname = "{re.escape(name)}"\nversion = "([^"]+)"',
                                          text, re.M)
                    if len(versions) != 1:
                        raise SystemExit(f"core dependency {name}: {len(versions)} packages in the lockfile")
                    names.append(f' "{name}",')
            if nohash:
                names.append(' "nohash-hasher",')
            names.sort(key=lambda n: n.strip().strip('",'))
            block = head + sep + "\n".join(names) + "\n]" + tail
        out.append(block)
    if core_seen != 1:
        raise SystemExit(f"expected one knotrel-core package, found {core_seen}")
    for name in sorted(dropped):
        referenced = any(re.search(rf'^ "{re.escape(name)}( [^"]*)?",$', b, re.M) for b in out)
        if not referenced:
            out = [b for b in out if not b.startswith(f'[[package]]\nname = "{name}"\n')]
    if nohash and not has_stanza:
        # Insert in cargo's order (packages sorted by name).
        stanza = NOHASH_STANZA.rstrip("\n")
        for index, block in enumerate(out):
            name = re.search(r'^name = "([^"]+)"', block, re.M)
            if block.startswith("[[package]]") and name and name.group(1) > "nohash-hasher":
                out.insert(index, stanza)
                break
        else:
            out.append(stanza)
    return "\n\n".join(out)


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        raise SystemExit(__doc__)
    # Command-line paths must lie inside the allowed roots (cli_paths, as every script here).
    lock_in = confined(Path(argv[0]), "LOCK_IN")
    lock_out = confined(Path(argv[1]), "LOCK_OUT")
    knotrel = confined_directory(Path(argv[2]), "KNOTREL_CHECKOUT")
    text = lock_in.read_text()
    lock_out.write_text(derive(text, core_version(knotrel), core_needs_nohash(knotrel),
                               core_dependencies(knotrel)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
