#!/bin/sh
# Builds the v1.4.0 reference arm of the v1.5.0 release qualification (knotrel#189; plan
# results/v1.5.0-qualification/PLAN.md, sections 2 and 7) before the candidate is frozen: it
# depends only on the published tag. prepare_v150q.sh later copies these binaries into the
# campaign and refuses them unless their SHA-256 sums match BASE/binaries-sha256.txt. It never
# measures.
#
# Usage: prepare_v150q_base.sh
#
# Builds, toolchain 1.100.0, --release --locked --offline, one target directory each, then keeps
# only the release binaries (cargo intermediates are removed, AGENTS.md disk rules):
#   ref-server     knotrel-server at v1.4.0 (V1 label B, V2/G/M1F contention_base, Q5
#                  reference, D-reg/D3/D-reclaim/C3 reference arm)
#   A-B-harness    the v1.0.0 A core harness (knotrel-benchmarks df635a1e) against v1.4.0, its
#                  lockfile derived by scripts/derive_arm_lock.py (V1 label B)
# Then the release-binary smoke test of ref-server (knotrel's own script at v1.4.0).
# Environment overrides: KNOTREL_REPO, BENCH_REPO, EVIDENCE_ROOT.
set -eu
REF=b9f8bb60f3d48b9fe734490b0ae6ec1feca9e429           # knotrel v1.4.0 (tag object 50e71722)
HARNESS=df635a1e872fd9e2d556b166ac23f342ee45d675       # core harness used by A since v0.4.0
KREPO=${KNOTREL_REPO:-/Users/rt/workspace/knotrel/knotrel}
BREPO=${BENCH_REPO:-/Users/rt/workspace/knotrel/knotrel-benchmarks-v15q}
EVIDENCE=${EVIDENCE_ROOT:-/Users/rt/workspace/knotrel/evidence}
BASE=$EVIDENCE/v1.5.0-qualification-base-b9f8bb6
[ "$(git -C "$KREPO" rev-parse 'v1.4.0^{commit}')" = "$REF" ] \
  || { echo "knotrel tag v1.4.0 is not $REF" >&2; exit 3; }
if [ -e "$BASE" ]; then echo "refusing to reuse $BASE" >&2; exit 3; fi
mkdir -p "$BASE/logs" "$BASE/src" "$BASE/targets" "$BASE/A/build-inputs/B"
L=$BASE/logs
trap 'RC=$?; [ "$RC" -eq 0 ] || echo "prepare-base failed (exit $RC)" > "$L/PREPARE-FAILED.txt"' EXIT
cp "$0" "$BASE/"
clone() { git clone --quiet "$1" "$2" && git -C "$2" checkout --quiet --detach "$3" && test "$(git -C "$2" rev-parse HEAD)" = "$3"; }
clone "$KREPO" "$BASE/src/knotrel" "$REF"
clone "$BREPO" "$BASE/src/harness-a" "$HARNESS"
I=$BASE/A/build-inputs/B/knotrel-benchmarks
mkdir -p "$I"
cp -R "$BASE/src/harness-a/Cargo.toml" "$BASE/src/harness-a/crates" "$BASE/src/harness-a/rust-toolchain.toml" "$I/"
python3 "$BREPO/scripts/derive_arm_lock.py" "$BASE/src/harness-a/Cargo.lock" "$I/Cargo.lock" "$BASE/src/knotrel"
V=$(grep -m1 '^version' "$BASE/src/knotrel/Cargo.toml" | cut -d'"' -f2)
[ "$(grep -A1 'name = "knotrel-core"' "$I/Cargo.lock" | sed -n 's/^version = "\(.*\)"/\1/p')" = "$V" ] \
  || { echo "A-B harness lock: knotrel-core version is not $V" >&2; exit 3; }
diff "$BASE/src/harness-a/Cargo.lock" "$I/Cargo.lock" > "$L/A-B-harness-lock-derivation.diff" || true
ln -s ../../../src/knotrel "$BASE/A/build-inputs/B/knotrel"

T=$BASE/targets
CB="cargo +1.100.0 build --release --locked --offline"
( cd "$BASE/src/knotrel" && CARGO_TARGET_DIR=$T/ref-server $CB -p knotrel-server --bin knotrel-server ) > "$L/build-ref-server.log" 2>&1
( cd "$I" && CARGO_TARGET_DIR=$T/A-B-harness $CB -p knotrel-benchmarks --bin knotrel-benchmarks ) > "$L/build-A-B-harness.log" 2>&1
bash "$BASE/src/knotrel/scripts/smoke-test-release-binary.sh" "$T/ref-server/release/knotrel-server" > "$L/smoke-ref-server.log" 2>&1
# Keep only the release binaries: remove cargo intermediates (regenerable).
for D in "$T"/*/release; do
  rm -rf "$D/deps" "$D/build" "$D/.fingerprint" "$D/incremental" "$D/examples"
done
( cd "$BASE" && shasum -a 256 targets/ref-server/release/knotrel-server targets/A-B-harness/release/knotrel-benchmarks > binaries-sha256.txt )
echo "{\"reference\": \"$REF\", \"tag\": \"v1.4.0\", \"harness\": \"$HARNESS\", \"built\": \"$(date -u +%Y-%m-%dT%H:%M:%SZ)\", \"toolchain\": \"$(rustc +1.100.0 --version)\"}" > "$BASE/base.json"
echo "BASE $BASE"
