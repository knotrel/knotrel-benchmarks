#!/bin/sh
# Builds the binaries of the v1.7.0 release qualification (knotrel#191; plan
# results/v1.7.0-qualification/PLAN.md, sections 2, 4.1 and 5). It never measures.
#
# Usage: prepare_v170q.sh CAND_SHA AB_SHA
#   CAND_SHA  the candidate (knotrel main at the freeze)
#   AB_SHA    the frozen head of knotrel#381 (B), which must contain the candidate
#
# Campaign layout (CAMP = EVIDENCE/v1.7.0-qualification-<cand7>):
#   targets/ref-server   knotrel-server at v1.6.0 (Q3P reference)
#   targets/cand-server  knotrel-server at the candidate (F, Q5, Q3P candidate)
#   targets/feeder-v160  knotrel-pg-feeder at v1.6.0
#   targets/feeder-a     knotrel-pg-feeder and the load tool at the candidate
#   targets/feeder-ab    knotrel-pg-feeder at AB_SHA
# Builds: toolchain 1.100.0, --release --locked --offline, one target directory each; cargo
# intermediates are removed afterwards and only release binaries stay.
# Checks: AB_SHA contains the candidate, and the candidate..AB_SHA diff touches only
# integrations/postgres-feeder/src/{feeder,fault}.rs, integrations/postgres-feeder/tests/ and
# docs/integrations/postgresql-feeder.md (feeder-diff.txt); the release-binary smoke test of both
# servers; the load tool's cells and fixed-interval mode (run_v170q_feeders.py --check-cells).
# Writes binaries-sha256.txt and build.json.
# Environment overrides: KNOTREL_REPO, BENCH_REPO, EVIDENCE_ROOT, MIN_FREE_GB.
set -eu
CAND=${1:?usage: prepare_v170q.sh CAND_SHA AB_SHA}
AB=${2:?usage: prepare_v170q.sh CAND_SHA AB_SHA}
MIN_FREE_GB=${MIN_FREE_GB:-35}
REF=33ee0d6838cd7e9eb263e81c3b705ebf4e0518b4          # knotrel v1.6.0
KREPO=${KNOTREL_REPO:-/Users/rt/workspace/knotrel/knotrel}
BREPO=${BENCH_REPO:-/Users/rt/workspace/knotrel/knotrel-benchmarks-v17p}
EVIDENCE=${EVIDENCE_ROOT:-/Users/rt/workspace/knotrel/evidence}
SELF_DIR=$(cd "$(dirname "$0")" && pwd)
for S in "$CAND" "$AB"; do
  echo "$S" | grep -Eq '^[0-9a-f]{40}$' || { echo "SHAs must have 40 characters: $S" >&2; exit 3; }
  git -C "$KREPO" cat-file -e "$S^{commit}" || { echo "$S not in $KREPO (fetch first)" >&2; exit 3; }
done
[ "$(git -C "$KREPO" rev-parse 'v1.6.0^{commit}')" = "$REF" ] || { echo "knotrel tag v1.6.0 is not $REF" >&2; exit 3; }
git -C "$KREPO" merge-base --is-ancestor "$CAND" "$AB" || { echo "$AB does not contain the candidate $CAND" >&2; exit 3; }
BAD=$(git -C "$KREPO" diff --name-only "$CAND" "$AB" | grep -v -E '^(integrations/postgres-feeder/src/(feeder|fault)\.rs|integrations/postgres-feeder/tests/.*|docs/integrations/postgresql-feeder\.md)$' || true)
[ -z "$BAD" ] || { echo "the candidate..B diff touches other paths: $BAD" >&2; exit 3; }
C7=$(echo "$CAND" | cut -c1-7)
CAMP=$EVIDENCE/v1.7.0-qualification-$C7
if [ -e "$CAMP" ]; then echo "refusing to reuse $CAMP" >&2; exit 3; fi
FREE_KB=$(df -Pk "$EVIDENCE" | awk 'NR==2 {print $4}')
[ "$FREE_KB" -ge $((MIN_FREE_GB * 1024 * 1024)) ] || { echo "only $((FREE_KB / 1024 / 1024)) GB free" >&2; exit 3; }
mkdir -p "$CAMP/logs" "$CAMP/src/cand" "$CAMP/src/base" "$CAMP/src/ab" "$CAMP/targets" "$CAMP/scripts"
L=$CAMP/logs
trap 'RC=$?; [ "$RC" -eq 0 ] || echo "prepare failed (exit $RC)" > "$L/PREPARE-FAILED.txt"' EXIT
cp "$SELF_DIR/prepare_v170q.sh" "$CAMP/scripts/"
echo "before: $FREE_KB KB free" > "$L/disk.txt"
clone() { git clone --quiet "$1" "$2" && git -C "$2" checkout --quiet --detach "$3" && test "$(git -C "$2" rev-parse HEAD)" = "$3"; }
clone "$KREPO" "$CAMP/src/cand/knotrel" "$CAND"
clone "$KREPO" "$CAMP/src/base/knotrel" "$REF"
clone "$KREPO" "$CAMP/src/ab/knotrel" "$AB"
BSHA=$(git -C "$BREPO" rev-parse HEAD)
clone "$BREPO" "$CAMP/src/cand/knotrel-benchmarks" "$BSHA"
B=$CAMP/src/cand/knotrel-benchmarks
{ echo "candidate $CAND .. B $AB"; git -C "$KREPO" diff --stat "$CAND" "$AB"; } > "$CAMP/feeder-diff.txt"
{ echo "v1.6.0 $REF .. candidate $CAND, integrations/postgres-feeder"; git -C "$KREPO" log --oneline "$REF..$CAND" -- integrations/postgres-feeder; git -C "$KREPO" diff --stat "$REF" "$CAND" -- integrations/postgres-feeder; } > "$CAMP/feeder-v160-to-a.txt"

T=$CAMP/targets
CB="cargo +1.100.0 build --release --locked --offline"
( cd "$CAMP/src/base/knotrel" && CARGO_TARGET_DIR=$T/ref-server $CB -p knotrel-server --bin knotrel-server ) > "$L/build-ref-server.log" 2>&1
( cd "$CAMP/src/cand/knotrel" && CARGO_TARGET_DIR=$T/cand-server $CB -p knotrel-server --bin knotrel-server ) > "$L/build-cand-server.log" 2>&1
( cd "$CAMP/src/base/knotrel/integrations/postgres-feeder" && CARGO_TARGET_DIR=$T/feeder-v160 $CB --bin knotrel-pg-feeder ) > "$L/build-feeder-v160.log" 2>&1
( cd "$CAMP/src/cand/knotrel/integrations/postgres-feeder" && CARGO_TARGET_DIR=$T/feeder-a $CB --bin knotrel-pg-feeder --example load ) > "$L/build-feeder-a.log" 2>&1
( cd "$CAMP/src/ab/knotrel/integrations/postgres-feeder" && CARGO_TARGET_DIR=$T/feeder-ab $CB --bin knotrel-pg-feeder ) > "$L/build-feeder-ab.log" 2>&1
for D in "$T"/*/release; do
  rm -rf "$D/deps" "$D/build" "$D/.fingerprint" "$D/incremental"
done
find "$T"/*/release/examples -type f ! -name load -delete 2>/dev/null || true

bash "$CAMP/src/base/knotrel/scripts/smoke-test-release-binary.sh" "$T/ref-server/release/knotrel-server" > "$L/smoke-ref-server.log" 2>&1
bash "$CAMP/src/cand/knotrel/scripts/smoke-test-release-binary.sh" "$T/cand-server/release/knotrel-server" > "$L/smoke-cand-server.log" 2>&1
( cd "$B" && python3 scripts/run_v170q_feeders.py --check-cells "$CAMP/src/cand/knotrel/integrations/postgres-feeder/examples/load.rs" ) > "$L/cells-check.log" 2>&1

( cd "$CAMP" && find targets -type f -perm -u+x -path '*/release/*' ! -name '*.d' -print0 | xargs -0 shasum -a 256 > binaries-sha256.txt )
echo "{\"candidate\": \"$CAND\", \"ab\": \"$AB\", \"reference\": \"$REF\", \"tag\": \"v1.6.0\", \"tooling\": \"$BSHA\", \"built\": \"$(date -u +%Y-%m-%dT%H:%M:%SZ)\", \"toolchain\": \"$(rustc +1.100.0 --version)\"}" > "$CAMP/build.json"
echo "after: $(df -Pk "$EVIDENCE" | awk 'NR==2 {print $4}') KB free; campaign $(du -sk "$CAMP" | cut -f1) KB" >> "$L/disk.txt"
echo "PREPARED $CAMP"
