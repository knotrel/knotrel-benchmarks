#!/bin/sh
# Builds the binaries of the v1.6.0 release qualification (knotrel#190; plan
# results/v1.6.0-qualification/PLAN.md, sections 2 and 5). It never measures.
#
# Usage: prepare_v160q.sh CAND_SHA
#
# Campaign layout (CAMP), as the v1.5.0 campaign, so the frozen v1.5.0 runners find their inputs:
#   targets/ref-server     knotrel-server at v1.5.0 (V2 contention_base, Q3 reference, C1b on v1.5.0)
#   targets/cand-server    knotrel-server at the candidate
#   targets/contention     contention-probe (links no knotrel crate)
#   targets/cluster-probe  tools/cluster-probe linking the candidate's knotrel-client (required
#                          by run_v150q_cluster.py; C1b itself runs on contention-probe)
#   targets/feeder         knotrel-pg-feeder and the load tool at the candidate (Q3, both sides)
# Builds: toolchain 1.100.0, --release --locked --offline, one target directory each; cargo
# intermediates are removed afterwards and only release binaries stay.
# Then: the release-binary smoke test of both servers (knotrel's own script at each commit),
# binaries-sha256.txt, tools.json for run_cf5.py, and the Q cell check of the load tool.
# Environment overrides: KNOTREL_REPO, BENCH_REPO, EVIDENCE_ROOT, MIN_FREE_GB.
set -eu
CAND=${1:?usage: prepare_v160q.sh CAND_SHA}
MIN_FREE_GB=${MIN_FREE_GB:-30}
REF=0eba04dc446c557c33fe46b329eb36a4614882a8          # knotrel v1.5.0
KREPO=${KNOTREL_REPO:-/Users/rt/workspace/knotrel/knotrel}
BREPO=${BENCH_REPO:-/Users/rt/workspace/knotrel/knotrel-benchmarks-v16q}
EVIDENCE=${EVIDENCE_ROOT:-/Users/rt/workspace/knotrel/evidence}
SELF_DIR=$(cd "$(dirname "$0")" && pwd)
echo "$CAND" | grep -Eq '^[0-9a-f]{40}$' || { echo "CAND_SHA must be a 40-character SHA" >&2; exit 3; }
[ "$(git -C "$KREPO" rev-parse 'v1.5.0^{commit}')" = "$REF" ] || { echo "knotrel tag v1.5.0 is not $REF" >&2; exit 3; }
git -C "$KREPO" cat-file -e "$CAND^{commit}" || { echo "candidate $CAND not in $KREPO (fetch first)" >&2; exit 3; }
C7=$(echo "$CAND" | cut -c1-7)
CAMP=$EVIDENCE/v1.6.0-qualification-$C7
if [ -e "$CAMP" ]; then echo "refusing to reuse $CAMP" >&2; exit 3; fi
FREE_KB=$(df -Pk "$EVIDENCE" | awk 'NR==2 {print $4}')
[ "$FREE_KB" -ge $((MIN_FREE_GB * 1024 * 1024)) ] || { echo "only $((FREE_KB / 1024 / 1024)) GB free" >&2; exit 3; }
mkdir -p "$CAMP/logs" "$CAMP/src/cand" "$CAMP/src/base" "$CAMP/targets" "$CAMP/scripts" "$CAMP/build-inputs"
L=$CAMP/logs
trap 'RC=$?; [ "$RC" -eq 0 ] || echo "prepare failed (exit $RC)" > "$L/PREPARE-FAILED.txt"' EXIT
cp "$SELF_DIR/prepare_v160q.sh" "$CAMP/scripts/"
echo "before: $FREE_KB KB free" > "$L/disk.txt"
clone() { git clone --quiet "$1" "$2" && git -C "$2" checkout --quiet --detach "$3" && test "$(git -C "$2" rev-parse HEAD)" = "$3"; }
clone "$KREPO" "$CAMP/src/cand/knotrel" "$CAND"
clone "$KREPO" "$CAMP/src/base/knotrel" "$REF"
# The benchmark tooling at the commit that runs this script (the frozen v1.5.0 runners, unchanged).
BSHA=$(git -C "$BREPO" rev-parse HEAD)
clone "$BREPO" "$CAMP/src/cand/knotrel-benchmarks" "$BSHA"
B=$CAMP/src/cand/knotrel-benchmarks
# cluster-probe links knotrel-client by the sibling path ../../../knotrel.
mkdir -p "$CAMP/build-inputs/knotrel-benchmarks/tools"
cp -R "$B/tools/cluster-probe" "$CAMP/build-inputs/knotrel-benchmarks/tools/"
rm -rf "$CAMP/build-inputs/knotrel-benchmarks/tools/cluster-probe/target"
ln -s ../src/cand/knotrel "$CAMP/build-inputs/knotrel"
# Its Cargo.lock names knotrel-client 1.5.0; move only the knotrel packages to the candidate's
# version (no other package is re-resolved) and keep the difference in the logs.
CP=$CAMP/build-inputs/knotrel-benchmarks/tools/cluster-probe
cp "$CP/Cargo.lock" "$L/cluster-probe-Cargo.lock.orig"
( cd "$CP" && cargo +1.100.0 update --offline --workspace ) > "$L/cluster-probe-lock-update.log" 2>&1
diff "$L/cluster-probe-Cargo.lock.orig" "$CP/Cargo.lock" > "$L/cluster-probe-lock-derivation.diff" || true
python3 - "$L/cluster-probe-Cargo.lock.orig" "$CP/Cargo.lock" <<'PY' || { echo "the cluster-probe lock update moved a package other than knotrel's" >&2; exit 3; }
import sys, tomllib
old, new = (tomllib.load(open(p, "rb"))["package"] for p in sys.argv[1:])
key = lambda pkgs: {(p["name"], p.get("source")): p for p in pkgs}
o, n = key(old), key(new)
changed = {k for k in o.keys() | n.keys() if o.get(k) != n.get(k)}
assert changed and all(name.startswith("knotrel-") and source is None for name, source in changed), changed
PY

T=$CAMP/targets
CB="cargo +1.100.0 build --release --locked --offline"
( cd "$CAMP/src/base/knotrel" && CARGO_TARGET_DIR=$T/ref-server $CB -p knotrel-server --bin knotrel-server ) > "$L/build-ref-server.log" 2>&1
( cd "$CAMP/src/cand/knotrel" && CARGO_TARGET_DIR=$T/cand-server $CB -p knotrel-server --bin knotrel-server ) > "$L/build-cand-server.log" 2>&1
( cd "$B/tools/contention-probe" && CARGO_TARGET_DIR=$T/contention $CB ) > "$L/build-contention.log" 2>&1
( cd "$CAMP/build-inputs/knotrel-benchmarks/tools/cluster-probe" && CARGO_TARGET_DIR=$T/cluster-probe $CB ) > "$L/build-cluster-probe.log" 2>&1
( cd "$CAMP/src/cand/knotrel/integrations/postgres-feeder" && CARGO_TARGET_DIR=$T/feeder $CB --bin knotrel-pg-feeder --example load ) > "$L/build-feeder.log" 2>&1
for D in "$T"/*/release; do
  rm -rf "$D/deps" "$D/build" "$D/.fingerprint" "$D/incremental"
done
find "$T"/*/release/examples -type f ! -name load -delete 2>/dev/null || true

bash "$CAMP/src/base/knotrel/scripts/smoke-test-release-binary.sh" "$T/ref-server/release/knotrel-server" > "$L/smoke-ref-server.log" 2>&1
bash "$CAMP/src/cand/knotrel/scripts/smoke-test-release-binary.sh" "$T/cand-server/release/knotrel-server" > "$L/smoke-cand-server.log" 2>&1
( cd "$B" && python3 scripts/run_v100q_q.py --check-cells "$CAMP/src/cand/knotrel/integrations/postgres-feeder/examples/load.rs" ) > "$L/Q-cells-check.log" 2>&1

( cd "$CAMP" && find targets -type f -perm -u+x -path '*/release/*' ! -name '*.d' -print0 | xargs -0 shasum -a 256 > binaries-sha256.txt )
sh "$B/results/v1.2.0-qualification/run_q.sh" "$CAMP" --prepare > "$L/Q-prepare.out" 2>&1

python3 - "$CAMP" <<'PY'
import json, sys
camp = sys.argv[1]
t = f"{camp}/targets"
b = f"{camp}/src/cand/knotrel-benchmarks"
probe = f"{t}/contention/release/contention-probe"
tools = {
    "contention_cand": [probe, "--server-bin", f"{t}/cand-server/release/knotrel-server"],
    "contention_base": [probe, "--server-bin", f"{t}/ref-server/release/knotrel-server"],
    "_freeze": f"{b}/results/v1.6.0-qualification/FREEZE.json",
    "_checkouts": {"candidate": f"{camp}/src/cand/knotrel", "benchmarks": b,
                   "v150": f"{camp}/src/base/knotrel"},
    "_lockfiles": [f"{camp}/src/cand/knotrel/Cargo.lock", f"{camp}/src/base/knotrel/Cargo.lock",
                   f"{b}/tools/contention-probe/Cargo.lock", f"{b}/tools/cluster-probe/Cargo.lock"],
}
json.dump(tools, open(f"{camp}/tools.json", "w"), indent=1)
PY
echo "{\"candidate\": \"$CAND\", \"reference\": \"$REF\", \"tag\": \"v1.5.0\", \"tooling\": \"$BSHA\", \"built\": \"$(date -u +%Y-%m-%dT%H:%M:%SZ)\", \"toolchain\": \"$(rustc +1.100.0 --version)\"}" > "$CAMP/build.json"
echo "after: $(df -Pk "$EVIDENCE" | awk 'NR==2 {print $4}') KB free; campaign $(du -sk "$CAMP" | cut -f1) KB" >> "$L/disk.txt"
echo "PREPARED $CAMP"
