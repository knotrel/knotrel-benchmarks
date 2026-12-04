#!/bin/sh
# Prepares the v1.4.0 release-qualification session (knotrel#188; plan
# results/v1.4.0-qualification/PLAN.md, sections 2, 4, 5 and 9). It verifies the freeze, builds
# everything, writes the tool map and checks every collector with its dry run or smoke run. It
# never measures. Adapted from results/v1.3.0-qualification/prepare_v130q.sh with the v1.4.0
# inputs and the K tooling of results/v1.2.0-qualification/prepare_v120q.sh (attempts 3-4);
# orchestration only: every collector, runner and analyzer is the frozen one.
#
# Usage: prepare_v140q.sh CAND_SHA FREEZE_SHA [ATTEMPT]
#   ATTEMPT  1 (default) or 2 (the identical repeat of plan section 7: a new campaign
#            directory, same inputs)
#
# Freeze check: FREEZE_SHA's only change from its parent adds
# results/v1.4.0-qualification/FREEZE.json, which names CAND_SHA (candidate), the parent
# (tooling), cap_hours and the SHA-256 of results/v1.4.0-qualification/v140q-matrix.json at
# FREEZE_SHA.
#
# Builds, one target directory each, toolchain 1.100.0, --release --locked --offline:
#   ref-server        knotrel-server at v1.3.0 (V2 contention_base, Q5 reference, V1 label B)
#   cand-server       knotrel-server + measure_e2e at the candidate (V1 label C, V2, M1, G, A,
#                     Q, D, M2-M4, B, P)
#   A-B-harness       the v1.0.0 A harness (knotrel-benchmarks df635a1e) against v1.3.0
#   A-C-harness       the same harness source against the candidate (lockfile derived by
#                     derive_arm_lock.py)
#   cand-harness, base-harness
#                     knotrel-benchmarks and cf5-core of the frozen tooling against each arm
#                     (K1, K2), from build-inputs/<arm> (lockfile derived for that arm)
#   cand-cells, base-cells
#                     release-cells of the lifecycle probes against each arm (KL)
#   cand-probes       core-lifecycle, http-lifecycle at the candidate (B4, as in v1.3.0)
#   cand-probes-count core-lifecycle with count-alloc (required by the B4 collector)
#   contention        contention-probe revision 7 (V2, M1, G, A; links no knotrel crate)
#   feeder            knotrel-pg-feeder + the load tool at the candidate (Q)
# The lifecycle probes link knotrel-server, which at the candidate depends on knotrel-runtime
# and knotrel-storage. Each arm's copy of tools/lifecycle-probes therefore gets its lockfile
# updated offline for that arm (cargo metadata), and the update is refused unless it changes
# only knotrel-* entries and drops only packages no longer referenced
# (logs/<arm>-probes-lock-check.txt). The probes' lockfile pins hyper 1.12 while the candidate's
# own lockfile has hyper 1.13: the probes link knotrel-server only for B4's HTTP probe; the KL
# cells measure the core churn path (recorded in the report).
#
# Then: release-binary smoke of both servers; the variant-k4 server wrapper (Q-K4 with
# KNOTREL_MAX_CONCURRENT_QUERIES=4) and its smoke; A identities and the two V1 plans; dry runs
# of V1 (both blocks) and B4; the Q cell check and the Q container cycle; a smoke run of
# run_cf5.py on one cell per block (one pair, no warmup, preparatory); the storage runner's
# smoke run; tools.json; binary checksums.
#
# Declared before any measurement (plan section 4), never derived from results:
#   V1 session seeds 188110 188111 188112 (block 1), 188120 188121 188122 (block 2);
#   B4 order seed 188400; Q cap 2700 s; the storage runner's seeds as frozen in
#   run_v140q_storage.py; the paired blocks' order seed derived by run_cf5.py from the matrix
#   SHA-256 and the candidate SHA.
# Environment overrides: KNOTREL_REPO, BENCH_REPO, EVIDENCE_ROOT, SOURCE_MANIFEST, MIN_FREE_GB.
set -eu
CAND=${1:?usage: prepare_v140q.sh CAND_SHA FREEZE_SHA [ATTEMPT]}
FREEZE=${2:?usage: prepare_v140q.sh CAND_SHA FREEZE_SHA [ATTEMPT]}
ATTEMPT=${3:-1}
case "$ATTEMPT" in 1|2) ;; *) echo "ATTEMPT must be 1 or 2" >&2; exit 3 ;; esac
MIN_FREE_GB=${MIN_FREE_GB:-35}
REF=3db99e5ba75acab03c33abb13f27d45b4058ad29          # knotrel v1.3.0 (tag object 63f2cba9)
HARNESS=df635a1e872fd9e2d556b166ac23f342ee45d675      # core harness used by A since v0.4.0
SOURCE_MANIFEST_SHA256=95dfdabd165863c832473cd756441c0b825a846a64be45367b52901e2f6c8d42
KREPO=${KNOTREL_REPO:-/Users/rt/workspace/knotrel/knotrel-main-v140}
BREPO=${BENCH_REPO:-/Users/rt/workspace/knotrel/knotrel-benchmarks-v140q}
EVIDENCE=${EVIDENCE_ROOT:-/Users/rt/workspace/knotrel/evidence}
SOURCE_MANIFEST=${SOURCE_MANIFEST:-$EVIDENCE/p0-coverage-increment-1-plan-20261030/manifest.json}
Q=results/v1.4.0-qualification
Q12=results/v1.2.0-qualification
SELF_DIR=$(cd "$(dirname "$0")" && pwd)
for X in "$CAND" "$FREEZE"; do
  echo "$X" | grep -Eq '^[0-9a-f]{40}$' || { echo "commits must be 40-character SHAs" >&2; exit 3; }
done
[ "$(git -C "$KREPO" rev-parse 'v1.3.0^{commit}')" = "$REF" ] \
  || { echo "knotrel tag v1.3.0 is not $REF" >&2; exit 3; }
F=$Q/FREEZE.json
git -C "$BREPO" cat-file -e "$FREEZE:$F" 2>/dev/null || { echo "$FREEZE has no $F" >&2; exit 3; }
CHANGED=$(git -C "$BREPO" diff --name-status "$FREEZE^" "$FREEZE")
[ "$CHANGED" = "$(printf 'A\t%s' "$F")" ] \
  || { echo "the freeze commit must only add $F; it changes: $CHANGED" >&2; exit 3; }
git -C "$BREPO" show "$FREEZE:$F" | python3 -c "
import hashlib, json, subprocess, sys
cand, freeze, parent, repo, q = sys.argv[1:]
record = json.load(sys.stdin)
matrix = subprocess.run(['git', '-C', repo, 'show', freeze + ':' + q + '/v140q-matrix.json'],
                        capture_output=True, check=True).stdout
problems = []
if record.get('candidate') != cand:
    problems.append('freeze candidate %s is not %s' % (record.get('candidate'), cand))
if record.get('tooling') != parent:
    problems.append('freeze tooling %s is not the parent %s' % (record.get('tooling'), parent))
if record.get('matrix_sha256') != hashlib.sha256(matrix).hexdigest():
    problems.append('freeze matrix_sha256 is not the matrix at the freeze commit')
if json.loads(matrix)['rules']['cap_hours'] != record.get('cap_hours'):
    problems.append('the matrix cap is not the freeze record cap_hours')
if not record.get('cap_hours'):
    problems.append('freeze record has no cap_hours')
for p in problems: print(p, file=sys.stderr)
sys.exit(1 if problems else 0)
" "$CAND" "$FREEZE" "$(git -C "$BREPO" rev-parse "$FREEZE^")" "$BREPO" "$Q" || exit 3
[ "$(shasum -a 256 "$SOURCE_MANIFEST" | cut -d' ' -f1)" = "$SOURCE_MANIFEST_SHA256" ] \
  || { echo "A source manifest $SOURCE_MANIFEST missing or not the recorded one" >&2; exit 3; }
C7=$(echo "$CAND" | cut -c1-7)
F7=$(echo "$FREEZE" | cut -c1-7)
CAMP=$EVIDENCE/v1.4.0-qualification-attempt$ATTEMPT-$C7-$F7
if [ -e "$CAMP" ]; then echo "refusing to reuse $CAMP" >&2; exit 3; fi
FREE_KB=$(df -Pk "$EVIDENCE" | awk 'NR==2 {print $4}')
[ "$FREE_KB" -ge $((MIN_FREE_GB * 1024 * 1024)) ] \
  || { echo "only $((FREE_KB / 1024 / 1024)) GB free on the evidence volume; at least $MIN_FREE_GB GB required" >&2; exit 3; }
mkdir -p "$CAMP/logs" "$CAMP/src/cand" "$CAMP/src/base" "$CAMP/targets" "$CAMP/delegated" \
  "$CAMP/scripts" "$CAMP/A/sources/B" "$CAMP/A/sources/C" "$CAMP/A/build-inputs/B" \
  "$CAMP/A/build-inputs/C"
L=$CAMP/logs
LIFECYCLE_QUALIFICATION_ROOTS="$CAMP"
export LIFECYCLE_QUALIFICATION_ROOTS
trap 'RC=$?; [ "$RC" -eq 0 ] || echo "prepare failed (exit $RC) at $(date -u +%Y-%m-%dT%H:%M:%SZ)" > "$L/PREPARE-FAILED.txt"' EXIT
# The orchestration scripts used for this campaign, with their hashes.
cp "$SELF_DIR/prepare_v140q.sh" "$SELF_DIR/run_session_v140q.sh" "$CAMP/scripts/"
( cd "$CAMP/scripts" && shasum -a 256 prepare_v140q.sh run_session_v140q.sh ) > "$CAMP/scripts/SHA256SUMS"
echo "before: $FREE_KB KB free (minimum ${MIN_FREE_GB} GB)" > "$L/disk.txt"
clone() { git clone --quiet "$1" "$2" && git -C "$2" checkout --quiet --detach "$3" && test "$(git -C "$2" rev-parse HEAD)" = "$3"; }

# --- Checkouts ---
clone "$KREPO" "$CAMP/src/cand/knotrel" "$CAND"
clone "$KREPO" "$CAMP/src/base/knotrel" "$REF"
clone "$BREPO" "$CAMP/src/cand/knotrel-benchmarks" "$FREEZE"
clone "$KREPO" "$CAMP/A/sources/B/knotrel" "$REF"
clone "$KREPO" "$CAMP/A/sources/C/knotrel" "$CAND"
clone "$BREPO" "$CAMP/A/sources/knotrel-benchmarks" "$HARNESS"
B=$CAMP/src/cand/knotrel-benchmarks
for X in B C; do
  V=$(grep -m1 '^version' "$CAMP/A/sources/$X/knotrel/Cargo.toml" | cut -d'"' -f2)
  I=$CAMP/A/build-inputs/$X/knotrel-benchmarks
  mkdir -p "$I"
  cp -R "$CAMP/A/sources/knotrel-benchmarks/Cargo.toml" "$CAMP/A/sources/knotrel-benchmarks/crates" "$CAMP/A/sources/knotrel-benchmarks/rust-toolchain.toml" "$I/"
  python3 "$B/scripts/derive_arm_lock.py" "$CAMP/A/sources/knotrel-benchmarks/Cargo.lock" "$I/Cargo.lock" "$CAMP/A/sources/$X/knotrel"
  [ "$(grep -A1 'name = "knotrel-core"' "$I/Cargo.lock" | sed -n 's/^version = "\(.*\)"/\1/p')" = "$V" ] \
    || { echo "A-$X harness lock: knotrel-core version is not $V" >&2; exit 3; }
  diff "$CAMP/A/sources/knotrel-benchmarks/Cargo.lock" "$I/Cargo.lock" > "$L/A-$X-harness-lock-derivation.diff" || true
  ln -s "../../sources/$X/knotrel" "$CAMP/A/build-inputs/$X/knotrel"
done
# K tooling and lifecycle probes per arm: build-inputs/<arm> (see header).
for X in cand base; do
  I=$CAMP/build-inputs/$X/knotrel-benchmarks
  mkdir -p "$I/tools"
  cp -R "$B/Cargo.toml" "$B/crates" "$B/rust-toolchain.toml" "$I/"
  cp -R "$B/tools/lifecycle-probes" "$I/tools/"
  rm -rf "$I/tools/lifecycle-probes/target"
  ln -s "../../src/$X/knotrel" "$CAMP/build-inputs/$X/knotrel"
  python3 "$B/scripts/derive_arm_lock.py" "$B/Cargo.lock" "$I/Cargo.lock" "$CAMP/src/$X/knotrel"
  diff "$B/Cargo.lock" "$I/Cargo.lock" > "$L/$X-harness-lock-derivation.diff" || true
done

# --- Builds ---
T=$CAMP/targets
CB="cargo +1.100.0 build --release --locked --offline"
( cd "$CAMP/src/base/knotrel" && CARGO_TARGET_DIR=$T/ref-server $CB -p knotrel-server --bin knotrel-server ) > "$L/build-ref-server.log" 2>&1
( cd "$CAMP/A/sources/C/knotrel" && CARGO_TARGET_DIR=$T/cand-server $CB -p knotrel-server --bin knotrel-server --example measure_e2e ) > "$L/build-cand-server.log" 2>&1
for X in B C; do
  ( cd "$CAMP/A/build-inputs/$X/knotrel-benchmarks" && CARGO_TARGET_DIR=$T/A-$X-harness $CB -p knotrel-benchmarks --bin knotrel-benchmarks ) > "$L/build-A-$X-harness.log" 2>&1
done
for X in cand base; do
  I=$CAMP/build-inputs/$X/knotrel-benchmarks
  ( cd "$I" && CARGO_TARGET_DIR=$T/$X-harness $CB -p knotrel-benchmarks --bin knotrel-benchmarks --bin cf5-core ) > "$L/build-$X-harness.log" 2>&1
  P=$I/tools/lifecycle-probes
  cp "$P/Cargo.lock" "$L/$X-probes-lock.orig"
  # cargo metadata rewrites the lockfile with the smallest change that satisfies the manifests.
  ( cd "$P" && cargo +1.100.0 metadata --offline --format-version 1 > /dev/null ) > "$L/$X-probes-lock-update.log" 2>&1
  diff "$L/$X-probes-lock.orig" "$P/Cargo.lock" > "$L/$X-probes-lock.diff" || true
  python3 - "$L/$X-probes-lock.orig" "$P/Cargo.lock" <<'PY' > "$L/$X-probes-lock-check.txt"
import re, sys
def packages(path):
    out = {}
    for block in open(path).read().split("[[package]]")[1:]:
        name = re.search(r'^name = "([^"]+)"', block, re.M).group(1)
        version = re.search(r'^version = "([^"]+)"', block, re.M).group(1)
        source = re.search(r'^source = "([^"]+)"', block, re.M)
        out.setdefault(name, set()).add((version, source.group(1) if source else None))
    return out
old, new = packages(sys.argv[1]), packages(sys.argv[2])
problems = []
for name, entries in new.items():
    if name.startswith("knotrel-") or name in ("lifecycle-probes",):
        continue
    for entry in entries:
        if entry not in old.get(name, set()):
            problems.append(f"external package added or changed: {name} {entry[0]}")
removed = sorted(n for n in old if n not in new)
print("removed (no longer referenced):", removed)
print("knotrel entries:", sorted((n, sorted(v for v, _ in e)) for n, e in new.items() if n.startswith("knotrel-")))
for p in problems: print("REFUSED:", p)
sys.exit(1 if problems else 0)
PY
  ( cd "$P" && CARGO_TARGET_DIR=$T/$X-cells PROBES_REV=$FREEZE PROBES_DIRTY=false $CB --bin release-cells ) > "$L/build-$X-cells.log" 2>&1
done
P=$CAMP/build-inputs/cand/knotrel-benchmarks/tools/lifecycle-probes
( cd "$P" && CARGO_TARGET_DIR=$T/cand-probes PROBES_REV=$FREEZE PROBES_DIRTY=false $CB --bin core-lifecycle --bin http-lifecycle ) > "$L/build-cand-probes.log" 2>&1
( cd "$P" && CARGO_TARGET_DIR=$T/cand-probes-count PROBES_REV=$FREEZE PROBES_DIRTY=false $CB --features count-alloc --bin core-lifecycle ) > "$L/build-cand-probes-count.log" 2>&1
( cd "$B/tools/contention-probe" && CARGO_TARGET_DIR=$T/contention $CB ) > "$L/build-contention.log" 2>&1
( cd "$CAMP/src/cand/knotrel/integrations/postgres-feeder" && CARGO_TARGET_DIR=$T/feeder $CB --bin knotrel-pg-feeder --example load ) > "$L/build-feeder.log" 2>&1

# --- Release-binary smoke tests (deployment check of the servers, not measurements) ---
for X in ref cand; do
  bash "$CAMP/src/cand/knotrel/scripts/smoke-test-release-binary.sh" "$T/$X-server/release/knotrel-server" > "$L/smoke-$X-server.log" 2>&1
done

# --- The K = 4 server variant for cell Q-K4 (Q with KNOTREL_MAX_CONCURRENT_QUERIES=4) ---
V=$CAMP/variant-k4
mkdir -p "$V/targets/cand-server/release" "$V/targets/ref-server/release" "$V/targets/feeder/release/examples"
REAL=$T/cand-server/release/knotrel-server
printf '#!/bin/sh\n# v1.4.0 qualification, cell Q-K4: the candidate server with KNOTREL_MAX_CONCURRENT_QUERIES=4.\nKNOTREL_MAX_CONCURRENT_QUERIES=4 exec %s "$@"\n' "$REAL" > "$V/targets/cand-server/release/knotrel-server"
chmod +x "$V/targets/cand-server/release/knotrel-server"
ln -s "$T/ref-server/release/knotrel-server" "$V/targets/ref-server/release/knotrel-server"
ln -s "$T/feeder/release/knotrel-pg-feeder" "$V/targets/feeder/release/knotrel-pg-feeder"
ln -s "$T/feeder/release/examples/load" "$V/targets/feeder/release/examples/load"
( cd "$V" && for X in cand-server/release/knotrel-server ref-server/release/knotrel-server feeder/release/knotrel-pg-feeder feeder/release/examples/load; do shasum -a 256 "targets/$X"; done ) > "$V/binaries-sha256.txt"
for SIDE in plain variant; do
  BIN=$REAL; PORT=18810
  [ "$SIDE" = variant ] && BIN=$V/targets/cand-server/release/knotrel-server && PORT=18811
  env -i KNOTREL_ADDR=127.0.0.1:$PORT KNOTREL_METRICS_ENABLED=true "$BIN" > "$L/smoke-k4-$SIDE.log" 2>&1 &
  PID=$!
  UP=0
  for _ in $(seq 1 50); do curl -fsS "http://127.0.0.1:$PORT/health" > /dev/null 2>&1 && UP=1 && break; sleep 0.2; done
  METRICS=$(curl -fsS "http://127.0.0.1:$PORT/metrics" 2>/dev/null || true)
  kill "$PID" 2>/dev/null || true
  wait "$PID" 2>/dev/null || true
  [ "$UP" = 1 ] || { echo "smoke: $SIDE server did not start" >&2; exit 4; }
  HAS=0
  printf '%s\n' "$METRICS" | grep -q '^knotrel_query_limiter_waiting' && HAS=1
  echo "$SIDE limiter_series=$HAS" >> "$L/smoke-k4.txt"
  if [ "$SIDE" = variant ] && [ "$HAS" != 1 ]; then echo "smoke: limiter not active in variant-k4" >&2; exit 4; fi
  if [ "$SIDE" = plain ] && [ "$HAS" != 0 ]; then echo "smoke: limiter active without the setting" >&2; exit 4; fi
done
if env -i KNOTREL_ADDR=127.0.0.1:18812 KNOTREL_MAX_CONCURRENT_QUERIES=0 "$REAL" > "$L/smoke-k4-reject.log" 2>&1; then
  echo "smoke: KNOTREL_MAX_CONCURRENT_QUERIES=0 was not refused" >&2; exit 4
fi
grep -q KNOTREL_MAX_CONCURRENT_QUERIES "$L/smoke-k4-reject.log" || { echo "smoke: K = 0 refusal not reported" >&2; exit 4; }
echo "K=0 refused" >> "$L/smoke-k4.txt"

# --- V1: A identities and both plans (B = v1.3.0, C = candidate), then their dry runs ---
python3 - "$CAMP" "$REF" "$CAND" "$HARNESS" <<'PY'
import hashlib, json, sys
camp, ref, cand, harness = sys.argv[1:]
h = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
ids = {"comparison_identities": {}, "shared_binaries": {}}
for label, commit, server in (("B", ref, "ref-server"), ("C", cand, "cand-server")):
    k = f"{camp}/A/sources/{label}/knotrel"
    hb = f"{camp}/targets/A-{label}-harness/release/knotrel-benchmarks"
    sb = f"{camp}/targets/{server}/release/knotrel-server"
    lock = f"{camp}/A/build-inputs/{label}/knotrel-benchmarks/Cargo.lock"
    ids["comparison_identities"][label] = {
        "binaries": {"knotrel_benchmarks": {"path": hb, "sha256": h(hb), "source_commit": harness},
                     "knotrel_server": {"path": sb, "sha256": h(sb), "source_commit": commit}},
        "checkouts": {"benchmarks_source": {"commit": harness, "path": f"{camp}/A/sources/knotrel-benchmarks"},
                      "knotrel_source": {"commit": commit, "path": k}},
        "lockfiles": {"benchmarks_lock_derived": {"path": lock, "sha256": h(lock)},
                      "knotrel_lock": {"path": f"{k}/Cargo.lock", "sha256": h(f"{k}/Cargo.lock")}}}
m = f"{camp}/targets/cand-server/release/examples/measure_e2e"
ids["shared_binaries"]["measure_e2e"] = {"path": m, "sha256": h(m), "source_checkout": f"{camp}/A/sources/C/knotrel"}
json.dump(ids, open(f"{camp}/A/identities.json", "w"), indent=1)
PY
CELLS=$(cd "$B" && python3 -c "import sys; sys.path.insert(0, 'scripts'); import run_p0_aa; print(' '.join(run_p0_aa.QUALIFICATION_CELL_IDS))")
LIFECYCLE_QUALIFICATION_ROOTS="$CAMP:$(dirname "$SOURCE_MANIFEST")"
export LIFECYCLE_QUALIFICATION_ROOTS
CK=v1.4.0-RQ-V1; S1="188110 188111 188112"; S2="188120 188121 188122"
# shellcheck disable=SC2086 # three seeds, one word each
( cd "$B" && python3 scripts/prepare_bc_qualification.py "$CAMP/A/plan" --identities "$CAMP/A/identities.json" --source-manifest "$SOURCE_MANIFEST" --checkpoint $CK-Block1 --session-seeds $S1 ) > "$L/A-plan.log" 2>&1
# shellcheck disable=SC2086 # nine cell ids, one word each
( cd "$B" && python3 scripts/prepare_bc_qualification.py "$CAMP/A/plan-block2" --identities "$CAMP/A/identities.json" --source-manifest "$SOURCE_MANIFEST" --phase extension --cells $CELLS --checkpoint $CK-Block2 --session-seeds $S2 ) > "$L/A-plan-block2.log" 2>&1
( cd "$B" && python3 scripts/run_p0_aa.py --manifest "$CAMP/A/plan/manifest.json" --schedule "$CAMP/A/plan/schedule.json" --dry-run ) > "$L/A-dry-run.log" 2>&1
( cd "$B" && python3 scripts/run_p0_aa.py --manifest "$CAMP/A/plan-block2/manifest.json" --schedule "$CAMP/A/plan-block2/schedule.json" --dry-run ) > "$L/A-block2-dry-run.log" 2>&1
LIFECYCLE_QUALIFICATION_ROOTS="$CAMP"
export LIFECYCLE_QUALIFICATION_ROOTS

# --- Delegated collectors (run by run_cf5.py through the tool map, in the matrix's order) ---
cat > "$CAMP/delegated/V1.sh" <<EOF
#!/bin/sh
# V1: the v1.0.0 A procedure, n = 24 fixed (two blocks of 12 pairs, no interim analysis).
# \$1: a fresh output directory.
set -eu
cd "$B"
LIFECYCLE_QUALIFICATION_ROOTS="$CAMP:$(dirname "$SOURCE_MANIFEST")"
export LIFECYCLE_QUALIFICATION_ROOTS
python3 scripts/run_p0_aa.py --manifest "$CAMP/A/plan/manifest.json" --schedule "$CAMP/A/plan/schedule.json" --execute "\$1/raw-main"
python3 scripts/run_p0_aa.py --manifest "$CAMP/A/plan-block2/manifest.json" --schedule "$CAMP/A/plan-block2/schedule.json" --execute "\$1/extension/raw-extension"
EOF
B4_ARGS="--profile final --core $T/cand-probes/release/core-lifecycle --core-count $T/cand-probes-count/release/core-lifecycle --http $T/cand-probes/release/http-lifecycle --order-seed 188400 --knotrel $CAMP/src/cand/knotrel --only B4 --lifecycle-engines compact-bfs --equivalent-references --atomic-references --window-multipliers $B/$Q12/window-multipliers.json"
echo "$B4_ARGS" > "$CAMP/delegated/B4.args"
# shellcheck disable=SC2086 # B4_ARGS holds paths without spaces
( cd "$B" && python3 scripts/run_lifecycle_qualification.py --out "$CAMP/B4-dry" $B4_ARGS --dry-run ) > "$L/B4-dry-run.log" 2>&1
( cd "$B" && python3 scripts/run_v100q_q.py --check-cells "$CAMP/src/cand/knotrel/integrations/postgres-feeder/examples/load.rs" ) > "$L/Q-cells-check.log" 2>&1
sh "$B/$Q12/run_q.sh" "$CAMP" --prepare > "$L/Q-prepare.out" 2>&1

# --- Tool map (run_cf5.py: V1, V2, K1, K2, KL, M1, G, A, Q, Q-K4, B4) ---
python3 - "$CAMP" "$Q" "$Q12" "$B4_ARGS" <<'PY'
import json, shlex, sys
camp, q, q12, b4 = sys.argv[1:]
t = f"{camp}/targets"
b = f"{camp}/src/cand/knotrel-benchmarks"
tools = {
    "harness_cand": [f"{t}/cand-harness/release/knotrel-benchmarks"],
    "harness_base": [f"{t}/base-harness/release/knotrel-benchmarks"],
    "cf5_core_cand": [f"{t}/cand-harness/release/cf5-core"],
    "cf5_core_base": [f"{t}/base-harness/release/cf5-core"],
    "release_cells_cand": [f"{t}/cand-cells/release/release-cells"],
    "release_cells_base": [f"{t}/base-cells/release/release-cells"],
    "contention_cand": [f"{t}/contention/release/contention-probe", "--server-bin", f"{t}/cand-server/release/knotrel-server"],
    "contention_base": [f"{t}/contention/release/contention-probe", "--server-bin", f"{t}/ref-server/release/knotrel-server"],
    "_delegated": {
        # {run}: a fresh directory per attempt, under run_cf5.py's --out.
        "V1": {"argv": ["/bin/sh", f"{camp}/delegated/V1.sh", "{run}"], "cwd": b,
               "env": {"LIFECYCLE_QUALIFICATION_ROOTS": camp}},
        # run_q.sh: Docker Desktop and PostgreSQL exist only while Q runs; exit 1: Q
        # NONCONFORMING by its own 45-minute cap; 4: Docker or PostgreSQL unavailable (rerun
        # once); 6: the evaluation failed after the measurement (TOOL_ERROR, never rerun).
        "Q": {"argv": ["/bin/sh", f"{b}/{q12}/run_q.sh", camp, "{run}"], "cwd": b,
              "incomplete_exit": [1], "tool_error_exit": [6]},
        "Q-K4": {"argv": ["/bin/sh", f"{b}/{q12}/run_q.sh", camp, "{run}", "variant-k4"],
                 "cwd": b, "incomplete_exit": [1], "tool_error_exit": [6]},
        "B4": {"argv": ["python3", "scripts/run_lifecycle_qualification.py", "--out", "{run}/B4"] + shlex.split(b4),
               "cwd": b, "env": {"LIFECYCLE_QUALIFICATION_ROOTS": camp}},
    },
    "_freeze": f"{b}/{q}/FREEZE.json",
    "_checkouts": {"candidate": f"{camp}/src/cand/knotrel", "benchmarks": b,
                   "v130": f"{camp}/src/base/knotrel",
                   "v130_A": f"{camp}/A/sources/B/knotrel", "harness_a": f"{camp}/A/sources/knotrel-benchmarks"},
    "_lockfiles": [f"{camp}/src/cand/knotrel/Cargo.lock", f"{camp}/src/base/knotrel/Cargo.lock", f"{b}/Cargo.lock",
                   f"{b}/tools/contention-probe/Cargo.lock",
                   f"{camp}/A/build-inputs/B/knotrel-benchmarks/Cargo.lock",
                   f"{camp}/A/build-inputs/C/knotrel-benchmarks/Cargo.lock"]
                  + [f"{camp}/build-inputs/{arm}/knotrel-benchmarks/{lock}"
                     for arm in ("cand", "base")
                     for lock in ("Cargo.lock", "tools/lifecycle-probes/Cargo.lock")],
}
json.dump(tools, open(f"{camp}/tools.json", "w"), indent=1)
PY

# --- Smoke runs (preparatory, decide nothing) ---
# run_cf5.py: one cell per paired block, one pair, no warmup, no delegated block.
( cd "$B" && CONTENTION_PROBE_LOG_DIR="$CAMP/cf5-smoke-logs" python3 scripts/run_cf5.py --matrix "$B/$Q/v140q-matrix.json" --tools "$CAMP/tools.json" --out "$CAMP/cf5-smoke" --preparatory --blocks V2,K1,K2,KL,M1,G,A --cells-per-block 1 --pairs 1 --warmup 0 ) > "$L/cf5-smoke.log" 2>&1
# The storage runner (D, M2-M4, B, P, P2X) on small graphs.
( cd "$B" && python3 scripts/run_v140q_storage.py --server-bin "$T/cand-server/release/knotrel-server" --out "$CAMP/storage-smoke" --smoke ) > "$L/storage-smoke.log" 2>&1

# --- Binary checksums ---
( cd "$CAMP" && find targets -type f -perm -u+x -path '*/release/*' ! -path '*/deps/*' ! -path '*/build/*' ! -name '*.d' -print0 | xargs -0 shasum -a 256 > binaries-sha256.txt )
( cd "$B" && python3 -c "import sys; sys.path.insert(0, 'scripts'); from cli_paths import confined; confined('$CAMP/tools.json', 'tools'); confined('$CAMP/session1', 'out')" ) \
  || { echo "campaign paths refused by cli_paths" >&2; exit 4; }
echo "after: $(df -Pk "$EVIDENCE" | awk 'NR==2 {print $4}') KB free; campaign $(du -sk "$CAMP" | cut -f1) KB" >> "$L/disk.txt"
echo "PREPARED $CAMP"
echo "session (after a host restart): sh $CAMP/scripts/run_session_v140q.sh $CAMP"
