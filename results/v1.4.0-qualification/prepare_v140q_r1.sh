#!/bin/sh
# Prepares the targeted re-collection R1 of the v1.4.0 qualification (knotrel#188; plan
# results/v1.4.0-qualification/PLAN.md section 15). Adapted from prepare_v140q.sh with only the
# R1 cells. It verifies the freeze, builds the candidate arm, copies the reference arm from
# attempt 1 and checks it against attempt 1's hashes, writes the tool map and runs the dry runs
# and smoke runs. It never measures.
#
# Usage: prepare_v140q_r1.sh CAND_SHA FREEZE_SHA
#
# Freeze check: FREEZE_SHA's only change from its parent adds
# results/v1.4.0-qualification/FREEZE-R1.json, which names CAND_SHA (candidate), the parent
# (tooling), cap_hours and the SHA-256 of results/v1.4.0-qualification/v140q-r1-matrix.json at
# FREEZE_SHA. The harness sources (crates/, Cargo.lock, rust-toolchain.toml) must equal attempt
# 1's freeze (fea4f718), so the candidate harness is attempt 1's source built against R1.
#
# Reference arm (v1.3.0), copied from attempt 1's campaign and checked against its
# binaries-sha256.txt (PLAN 15.1 rule 1):
#   ref-server/release/knotrel-server          V1 label B
#   A-B-harness/release/knotrel-benchmarks     V1 label B core harness
#   base-harness/release/{knotrel-benchmarks,cf5-core}   K1, K2 ref arm
# Candidate arm, built at CAND_SHA (toolchain 1.100.0, --release --locked --offline):
#   cand-server (+ measure_e2e)  V1 label C, the storage runner (if FREEZE-R1 names blocks)
#   A-C-harness                  V1 label C core harness (lockfile derived for R1)
#   cand-harness                 knotrel-benchmarks and cf5-core of the frozen tooling (K1, K2)
#
# Declared before any measurement, never derived from results: V1 session seeds 188110 188111
# 188112 (block 1) and 188120 188121 188122 (block 2), as attempt 1; the paired order seed
# derived by run_cf5.py from the R1 matrix SHA-256 and CAND_SHA.
# Environment overrides: KNOTREL_REPO, BENCH_REPO, EVIDENCE_ROOT, SOURCE_MANIFEST, MIN_FREE_GB,
# ATTEMPT1_CAMP.
set -eu
CAND=${1:?usage: prepare_v140q_r1.sh CAND_SHA FREEZE_SHA}
FREEZE=${2:?usage: prepare_v140q_r1.sh CAND_SHA FREEZE_SHA}
MIN_FREE_GB=${MIN_FREE_GB:-25}
REF=3db99e5ba75acab03c33abb13f27d45b4058ad29          # knotrel v1.3.0 (tag object 63f2cba9)
HARNESS=df635a1e872fd9e2d556b166ac23f342ee45d675      # core harness used by A since v0.4.0
ATTEMPT1_FREEZE=fea4f718f79a29235bb147da023f70d501a975e7
SOURCE_MANIFEST_SHA256=95dfdabd165863c832473cd756441c0b825a846a64be45367b52901e2f6c8d42
KREPO=${KNOTREL_REPO:-/Users/rt/workspace/knotrel/knotrel}
BREPO=${BENCH_REPO:-/Users/rt/workspace/knotrel/knotrel-benchmarks-v140q}
EVIDENCE=${EVIDENCE_ROOT:-/Users/rt/workspace/knotrel/evidence}
A1=${ATTEMPT1_CAMP:-$EVIDENCE/v1.4.0-qualification-attempt1-be53ba3-fea4f71}
SOURCE_MANIFEST=${SOURCE_MANIFEST:-$EVIDENCE/p0-coverage-increment-1-plan-20261030/manifest.json}
Q=results/v1.4.0-qualification
SELF_DIR=$(cd "$(dirname "$0")" && pwd)
for X in "$CAND" "$FREEZE"; do
  echo "$X" | grep -Eq '^[0-9a-f]{40}$' || { echo "commits must be 40-character SHAs" >&2; exit 3; }
done
[ "$(git -C "$KREPO" rev-parse 'v1.3.0^{commit}')" = "$REF" ] \
  || { echo "knotrel tag v1.3.0 is not $REF" >&2; exit 3; }
git -C "$KREPO" cat-file -e "$CAND^{commit}" 2>/dev/null || { echo "knotrel has no $CAND" >&2; exit 3; }
F=$Q/FREEZE-R1.json
git -C "$BREPO" cat-file -e "$FREEZE:$F" 2>/dev/null || { echo "$FREEZE has no $F" >&2; exit 3; }
CHANGED=$(git -C "$BREPO" diff --name-status "$FREEZE^" "$FREEZE")
[ "$CHANGED" = "$(printf 'A\t%s' "$F")" ] \
  || { echo "the freeze commit must only add $F; it changes: $CHANGED" >&2; exit 3; }
[ -z "$(git -C "$BREPO" diff --name-only "$ATTEMPT1_FREEZE" "$FREEZE" -- crates Cargo.lock rust-toolchain.toml)" ] \
  || { echo "the harness sources differ from attempt 1's freeze $ATTEMPT1_FREEZE" >&2; exit 3; }
git -C "$BREPO" show "$FREEZE:$F" | python3 -c "
import hashlib, json, subprocess, sys
cand, freeze, parent, repo, q = sys.argv[1:]
record = json.load(sys.stdin)
matrix = subprocess.run(['git', '-C', repo, 'show', freeze + ':' + q + '/v140q-r1-matrix.json'],
                        capture_output=True, check=True).stdout
problems = []
if record.get('candidate') != cand:
    problems.append('freeze candidate %s is not %s' % (record.get('candidate'), cand))
if record.get('tooling') != parent:
    problems.append('freeze tooling %s is not the parent %s' % (record.get('tooling'), parent))
if record.get('matrix_sha256') != hashlib.sha256(matrix).hexdigest():
    problems.append('freeze matrix_sha256 is not the R1 matrix at the freeze commit')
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
CAMP=$EVIDENCE/v1.4.0-qualification-R1-$C7-$F7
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
cp "$SELF_DIR/prepare_v140q_r1.sh" "$SELF_DIR/run_session_v140q_r1.sh" "$CAMP/scripts/"
( cd "$CAMP/scripts" && shasum -a 256 prepare_v140q_r1.sh run_session_v140q_r1.sh ) > "$CAMP/scripts/SHA256SUMS"
echo "before: $FREE_KB KB free (minimum ${MIN_FREE_GB} GB)" > "$L/disk.txt"
clone() { git clone --quiet "$1" "$2" && git -C "$2" checkout --quiet --detach "$3" && test "$(git -C "$2" rev-parse HEAD)" = "$3"; }

# --- Checkouts ---
clone "$KREPO" "$CAMP/src/cand/knotrel" "$CAND"
clone "$KREPO" "$CAMP/src/base/knotrel" "$REF"
clone "$BREPO" "$CAMP/src/cand/knotrel-benchmarks" "$FREEZE"
clone "$KREPO" "$CAMP/A/sources/B/knotrel" "$REF"
clone "$KREPO" "$CAMP/A/sources/C/knotrel" "$CAND"
clone "$BREPO" "$CAMP/A/sources/knotrel-benchmarks" "$HARNESS"
git -C "$KREPO" diff --stat "be53ba398906cd2793ebb2db258bd8157049a3a6" "$CAND" > "$L/scope-diff-stat.txt"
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
for X in cand base; do
  I=$CAMP/build-inputs/$X/knotrel-benchmarks
  mkdir -p "$I"
  cp -R "$B/Cargo.toml" "$B/crates" "$B/rust-toolchain.toml" "$I/"
  ln -s "../../src/$X/knotrel" "$CAMP/build-inputs/$X/knotrel"
  python3 "$B/scripts/derive_arm_lock.py" "$B/Cargo.lock" "$I/Cargo.lock" "$CAMP/src/$X/knotrel"
  diff "$B/Cargo.lock" "$I/Cargo.lock" > "$L/$X-harness-lock-derivation.diff" || true
done

# --- Reference arm: attempt 1's binaries, checked against attempt 1's hashes ---
T=$CAMP/targets
for P in ref-server/release/knotrel-server A-B-harness/release/knotrel-benchmarks \
         base-harness/release/knotrel-benchmarks base-harness/release/cf5-core; do
  WANT=$(awk -v p="targets/$P" '$2 == p {print $1}' "$A1/binaries-sha256.txt")
  [ -n "$WANT" ] || { echo "attempt 1 records no hash for $P" >&2; exit 3; }
  mkdir -p "$(dirname "$T/$P")"
  cp -p "$A1/targets/$P" "$T/$P"
  [ "$(shasum -a 256 "$T/$P" | cut -d' ' -f1)" = "$WANT" ] \
    || { echo "reference binary $P does not match attempt 1 ($WANT)" >&2; exit 3; }
  echo "$WANT  targets/$P  (attempt 1)" >> "$L/reference-from-attempt1.txt"
done

# --- Candidate arm builds ---
CB="cargo +1.100.0 build --release --locked --offline"
( cd "$CAMP/A/sources/C/knotrel" && CARGO_TARGET_DIR=$T/cand-server $CB -p knotrel-server --bin knotrel-server --example measure_e2e ) > "$L/build-cand-server.log" 2>&1
( cd "$CAMP/A/build-inputs/C/knotrel-benchmarks" && CARGO_TARGET_DIR=$T/A-C-harness $CB -p knotrel-benchmarks --bin knotrel-benchmarks ) > "$L/build-A-C-harness.log" 2>&1
( cd "$CAMP/build-inputs/cand/knotrel-benchmarks" && CARGO_TARGET_DIR=$T/cand-harness $CB -p knotrel-benchmarks --bin knotrel-benchmarks --bin cf5-core ) > "$L/build-cand-harness.log" 2>&1
bash "$CAMP/src/cand/knotrel/scripts/smoke-test-release-binary.sh" "$T/cand-server/release/knotrel-server" > "$L/smoke-cand-server.log" 2>&1

# --- V1: A identities and both plans (B = v1.3.0, C = R1), then their dry runs ---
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
CK=v1.4.0-R1-V1; S1="188110 188111 188112"; S2="188120 188121 188122"
# shellcheck disable=SC2086 # three seeds, one word each
( cd "$B" && python3 scripts/prepare_bc_qualification.py "$CAMP/A/plan" --identities "$CAMP/A/identities.json" --source-manifest "$SOURCE_MANIFEST" --checkpoint $CK-Block1 --session-seeds $S1 ) > "$L/A-plan.log" 2>&1
# shellcheck disable=SC2086 # nine cell ids, one word each
( cd "$B" && python3 scripts/prepare_bc_qualification.py "$CAMP/A/plan-block2" --identities "$CAMP/A/identities.json" --source-manifest "$SOURCE_MANIFEST" --phase extension --cells $CELLS --checkpoint $CK-Block2 --session-seeds $S2 ) > "$L/A-plan-block2.log" 2>&1
( cd "$B" && python3 scripts/run_p0_aa.py --manifest "$CAMP/A/plan/manifest.json" --schedule "$CAMP/A/plan/schedule.json" --dry-run ) > "$L/A-dry-run.log" 2>&1
( cd "$B" && python3 scripts/run_p0_aa.py --manifest "$CAMP/A/plan-block2/manifest.json" --schedule "$CAMP/A/plan-block2/schedule.json" --dry-run ) > "$L/A-block2-dry-run.log" 2>&1
LIFECYCLE_QUALIFICATION_ROOTS="$CAMP"
export LIFECYCLE_QUALIFICATION_ROOTS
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

# --- Tool map (run_cf5.py: V1, K1, K2) ---
python3 - "$CAMP" "$Q" <<'PY'
import json, sys
camp, q = sys.argv[1:]
t = f"{camp}/targets"
b = f"{camp}/src/cand/knotrel-benchmarks"
tools = {
    "harness_cand": [f"{t}/cand-harness/release/knotrel-benchmarks"],
    "harness_base": [f"{t}/base-harness/release/knotrel-benchmarks"],
    "cf5_core_cand": [f"{t}/cand-harness/release/cf5-core"],
    "cf5_core_base": [f"{t}/base-harness/release/cf5-core"],
    "_delegated": {
        "V1": {"argv": ["/bin/sh", f"{camp}/delegated/V1.sh", "{run}"], "cwd": b,
               "env": {"LIFECYCLE_QUALIFICATION_ROOTS": camp}},
    },
    "_freeze": f"{b}/{q}/FREEZE-R1.json",
    "_checkouts": {"candidate": f"{camp}/src/cand/knotrel", "benchmarks": b,
                   "v130": f"{camp}/src/base/knotrel",
                   "v130_A": f"{camp}/A/sources/B/knotrel", "harness_a": f"{camp}/A/sources/knotrel-benchmarks"},
    "_lockfiles": [f"{camp}/src/cand/knotrel/Cargo.lock", f"{camp}/src/base/knotrel/Cargo.lock", f"{b}/Cargo.lock",
                   f"{camp}/A/build-inputs/B/knotrel-benchmarks/Cargo.lock",
                   f"{camp}/A/build-inputs/C/knotrel-benchmarks/Cargo.lock",
                   f"{camp}/build-inputs/cand/knotrel-benchmarks/Cargo.lock",
                   f"{camp}/build-inputs/base/knotrel-benchmarks/Cargo.lock"],
}
json.dump(tools, open(f"{camp}/tools.json", "w"), indent=1)
PY

# --- Smoke runs (preparatory, decide nothing) ---
( cd "$B" && python3 scripts/run_cf5.py --matrix "$B/$Q/v140q-r1-matrix.json" --tools "$CAMP/tools.json" --out "$CAMP/cf5-smoke" --preparatory --blocks K1,K2 --cells-per-block 1 --pairs 1 --warmup 0 ) > "$L/cf5-smoke.log" 2>&1
STORAGE=$(python3 -c "import json, sys; s = json.load(open(sys.argv[1])).get('storage'); print('' if not s else s['blocks'] + ' ' + s['engines'])" "$B/$Q/FREEZE-R1.json")
if [ -n "$STORAGE" ]; then
  set -- $STORAGE
  ( cd "$B" && python3 scripts/run_v140q_storage.py --server-bin "$T/cand-server/release/knotrel-server" --out "$CAMP/storage-smoke" --smoke --blocks "$1" --engines "$2" ) > "$L/storage-smoke.log" 2>&1
fi

# --- Binary checksums ---
( cd "$CAMP" && find targets -type f -perm -u+x -path '*/release/*' ! -path '*/deps/*' ! -path '*/build/*' ! -name '*.d' -print0 | xargs -0 shasum -a 256 > binaries-sha256.txt )
( cd "$B" && python3 -c "import sys; sys.path.insert(0, 'scripts'); from cli_paths import confined; confined('$CAMP/tools.json', 'tools'); confined('$CAMP/session1', 'out')" ) \
  || { echo "campaign paths refused by cli_paths" >&2; exit 4; }
echo "after: $(df -Pk "$EVIDENCE" | awk 'NR==2 {print $4}') KB free; campaign $(du -sk "$CAMP" | cut -f1) KB" >> "$L/disk.txt"
echo "PREPARED $CAMP"
echo "session (after a host restart): sh $CAMP/scripts/run_session_v140q_r1.sh $CAMP"
