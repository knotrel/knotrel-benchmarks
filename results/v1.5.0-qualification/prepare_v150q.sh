#!/bin/sh
# Prepares the v1.5.0 release-qualification windows (knotrel#189; plan
# results/v1.5.0-qualification/PLAN.md, sections 2, 4, 5, 7 and 11) on the frozen candidate.
# It verifies the freeze, copies the v1.4.0 reference arm built by prepare_v150q_base.sh
# (refused unless its checksums match), builds the candidate arm and the tools, writes the tool
# map and checks every collector with its dry run or smoke run. It never measures. Adapted from
# results/v1.4.0-qualification/prepare_v140q.sh with the v1.5.0 scope: no K, KL, B4 or Q-K4
# (plan exclusions E1-E3); new: the storage runner run_v150q_storage.py, the cluster runner
# run_v150q_cluster.py, contention-probe revision 8 and tools/cluster-probe.
#
# Usage: prepare_v150q.sh CAND_SHA FREEZE_SHA [ATTEMPT]
#
# Freeze check: FREEZE_SHA's only change from its parent adds
# results/v1.5.0-qualification/FREEZE.json, which names CAND_SHA (candidate), the parent
# (tooling), the window caps and the SHA-256 of the three window matrices
# results/v1.5.0-qualification/v150q-w{1,2,3}-matrix.json at FREEZE_SHA.
#
# Campaign layout (CAMP), as v1.4.0 so the frozen collectors find their inputs:
#   targets/ref-server   v1.4.0 knotrel-server (copied from BASE)
#   targets/A-B-harness  v1.0.0 A harness against v1.4.0 (copied from BASE)
#   targets/cand-server  knotrel-server + measure_e2e at the candidate
#   targets/A-C-harness  the A harness against the candidate (lockfile derived)
#   targets/contention   contention-probe revision 8 (links no knotrel crate)
#   targets/cluster-probe  tools/cluster-probe linking the candidate's knotrel-client
#   targets/feeder       knotrel-pg-feeder + the load tool at the candidate (Q)
# Cargo intermediates are removed after the builds; only release binaries stay.
#
# Declared before any measurement (plan section 4), never derived from results: V1 session
# seeds 189110-189112 (block 1) and 189120-189122 (block 2); the Q cap 2700 s; the storage and
# cluster runners' seeds as frozen in their files; the paired blocks' order seed derived by
# run_cf5.py from each matrix's SHA-256 and the candidate SHA.
# Environment overrides: KNOTREL_REPO, BENCH_REPO, EVIDENCE_ROOT, SOURCE_MANIFEST, MIN_FREE_GB.
set -eu
CAND=${1:?usage: prepare_v150q.sh CAND_SHA FREEZE_SHA [ATTEMPT]}
FREEZE=${2:?usage: prepare_v150q.sh CAND_SHA FREEZE_SHA [ATTEMPT]}
ATTEMPT=${3:-1}
case "$ATTEMPT" in 1|2|3) ;; *) echo "ATTEMPT must be 1, 2 or 3" >&2; exit 3 ;; esac
MIN_FREE_GB=${MIN_FREE_GB:-30}
REF=b9f8bb60f3d48b9fe734490b0ae6ec1feca9e429          # knotrel v1.4.0 (tag object 50e71722)
HARNESS=df635a1e872fd9e2d556b166ac23f342ee45d675      # core harness used by A since v0.4.0
SOURCE_MANIFEST_SHA256=95dfdabd165863c832473cd756441c0b825a846a64be45367b52901e2f6c8d42
KREPO=${KNOTREL_REPO:-/Users/rt/workspace/knotrel/knotrel}
BREPO=${BENCH_REPO:-/Users/rt/workspace/knotrel/knotrel-benchmarks-v15q}
EVIDENCE=${EVIDENCE_ROOT:-/Users/rt/workspace/knotrel/evidence}
BASE=$EVIDENCE/v1.5.0-qualification-base-b9f8bb6
SOURCE_MANIFEST=${SOURCE_MANIFEST:-$EVIDENCE/p0-coverage-increment-1-plan-20261030/manifest.json}
Q=results/v1.5.0-qualification
Q12=results/v1.2.0-qualification
SELF_DIR=$(cd "$(dirname "$0")" && pwd)
for X in "$CAND" "$FREEZE"; do
  echo "$X" | grep -Eq '^[0-9a-f]{40}$' || { echo "commits must be 40-character SHAs" >&2; exit 3; }
done
[ "$(git -C "$KREPO" rev-parse 'v1.4.0^{commit}')" = "$REF" ] \
  || { echo "knotrel tag v1.4.0 is not $REF" >&2; exit 3; }
git -C "$KREPO" cat-file -e "$CAND^{commit}" || { echo "candidate $CAND not in $KREPO (fetch first)" >&2; exit 3; }
F=$Q/FREEZE.json
git -C "$BREPO" cat-file -e "$FREEZE:$F" 2>/dev/null || { echo "$FREEZE has no $F" >&2; exit 3; }
CHANGED=$(git -C "$BREPO" diff --name-status "$FREEZE^" "$FREEZE")
# Attempt 1's freeze commit adds FREEZE.json; later attempts change it (amendment A16).
FREEZE_OP=A; [ "$ATTEMPT" != 1 ] && FREEZE_OP=M
[ "$CHANGED" = "$(printf '%s\t%s' "$FREEZE_OP" "$F")" ] \
  || { echo "the freeze commit must only add (attempt 1) or change (later attempts) $F; it changes: $CHANGED" >&2; exit 3; }
git -C "$BREPO" show "$FREEZE:$F" | python3 -c "
import hashlib, json, subprocess, sys
cand, freeze, parent, repo, q, attempt = sys.argv[1:]
record = json.load(sys.stdin)
problems = []
if record.get('candidate') != cand:
    problems.append('freeze candidate %s is not %s' % (record.get('candidate'), cand))
if record.get('tooling') != parent:
    problems.append('freeze tooling %s is not the parent %s' % (record.get('tooling'), parent))
for w in ('1', '2', '3'):
    path = q + '/v150q-w' + w + '-matrix.json'
    matrix = subprocess.run(['git', '-C', repo, 'show', freeze + ':' + path],
                            capture_output=True, check=True).stdout
    entry = record.get('windows', {}).get(w, {})
    if entry.get('matrix_sha256') != hashlib.sha256(matrix).hexdigest():
        problems.append('window %s matrix_sha256 is not the matrix at the freeze commit' % w)
    if json.loads(matrix)['rules']['cap_hours'] != entry.get('cap_hours'):
        problems.append('window %s matrix cap is not the freeze record cap_hours' % w)
if record.get('attempts') != int(attempt):
    problems.append('freeze attempts %s is not %s' % (record.get('attempts'), attempt))
if len(record.get('previous_attempts') or []) != int(attempt) - 1:
    problems.append('freeze previous_attempts must list the %d earlier attempt(s) (A16)' % (int(attempt) - 1))
for p in problems: print(p, file=sys.stderr)
sys.exit(1 if problems else 0)
" "$CAND" "$FREEZE" "$(git -C "$BREPO" rev-parse "$FREEZE^")" "$BREPO" "$Q" "$ATTEMPT" || exit 3
[ "$(shasum -a 256 "$SOURCE_MANIFEST" | cut -d' ' -f1)" = "$SOURCE_MANIFEST_SHA256" ] \
  || { echo "A source manifest $SOURCE_MANIFEST missing or not the recorded one" >&2; exit 3; }
( cd "$BASE" && shasum -a 256 -c binaries-sha256.txt > /dev/null ) \
  || { echo "the v1.4.0 reference binaries in $BASE do not match their checksums" >&2; exit 3; }
C7=$(echo "$CAND" | cut -c1-7)
F7=$(echo "$FREEZE" | cut -c1-7)
CAMP=$EVIDENCE/v1.5.0-qualification-attempt$ATTEMPT-$C7-$F7
if [ -e "$CAMP" ]; then echo "refusing to reuse $CAMP" >&2; exit 3; fi
FREE_KB=$(df -Pk "$EVIDENCE" | awk 'NR==2 {print $4}')
[ "$FREE_KB" -ge $((MIN_FREE_GB * 1024 * 1024)) ] \
  || { echo "only $((FREE_KB / 1024 / 1024)) GB free; at least $MIN_FREE_GB GB required" >&2; exit 3; }
mkdir -p "$CAMP/logs" "$CAMP/src/cand" "$CAMP/src/base" "$CAMP/targets" "$CAMP/delegated" \
  "$CAMP/scripts" "$CAMP/A/sources/B" "$CAMP/A/sources/C" "$CAMP/A/build-inputs/C" \
  "$CAMP/build-inputs"
L=$CAMP/logs
LIFECYCLE_QUALIFICATION_ROOTS="$CAMP"
export LIFECYCLE_QUALIFICATION_ROOTS
trap 'RC=$?; [ "$RC" -eq 0 ] || echo "prepare failed (exit $RC) at $(date -u +%Y-%m-%dT%H:%M:%SZ)" > "$L/PREPARE-FAILED.txt"' EXIT
# v150q_window_freeze.py (A14) imports cli_paths from its own directory.
cp "$SELF_DIR/prepare_v150q.sh" "$SELF_DIR/run_window_v150q.sh" "$SELF_DIR/../../scripts/v150q_window_freeze.py" \
  "$SELF_DIR/../../scripts/cli_paths.py" "$CAMP/scripts/"
( cd "$CAMP/scripts" && shasum -a 256 prepare_v150q.sh run_window_v150q.sh v150q_window_freeze.py cli_paths.py ) > "$CAMP/scripts/SHA256SUMS"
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
V=$(grep -m1 '^version' "$CAMP/A/sources/C/knotrel/Cargo.toml" | cut -d'"' -f2)
I=$CAMP/A/build-inputs/C/knotrel-benchmarks
mkdir -p "$I"
cp -R "$CAMP/A/sources/knotrel-benchmarks/Cargo.toml" "$CAMP/A/sources/knotrel-benchmarks/crates" "$CAMP/A/sources/knotrel-benchmarks/rust-toolchain.toml" "$I/"
python3 "$B/scripts/derive_arm_lock.py" "$CAMP/A/sources/knotrel-benchmarks/Cargo.lock" "$I/Cargo.lock" "$CAMP/A/sources/C/knotrel"
[ "$(grep -A1 'name = "knotrel-core"' "$I/Cargo.lock" | sed -n 's/^version = "\(.*\)"/\1/p')" = "$V" ] \
  || { echo "A-C harness lock: knotrel-core version is not $V" >&2; exit 3; }
diff "$CAMP/A/sources/knotrel-benchmarks/Cargo.lock" "$I/Cargo.lock" > "$L/A-C-harness-lock-derivation.diff" || true
ln -s ../../sources/C/knotrel "$CAMP/A/build-inputs/C/knotrel"
# cluster-probe links knotrel-client by the sibling path ../../../knotrel (tools/cluster-probe
# inside a knotrel-benchmarks checkout next to a knotrel checkout): build-inputs/ holds that
# layout with the candidate.
mkdir -p "$CAMP/build-inputs/knotrel-benchmarks/tools"
cp -R "$B/tools/cluster-probe" "$CAMP/build-inputs/knotrel-benchmarks/tools/"
rm -rf "$CAMP/build-inputs/knotrel-benchmarks/tools/cluster-probe/target"
ln -s ../src/cand/knotrel "$CAMP/build-inputs/knotrel"

# --- The v1.4.0 reference arm, built before the freeze (prepare_v150q_base.sh) ---
for X in ref-server/release/knotrel-server A-B-harness/release/knotrel-benchmarks; do
  mkdir -p "$CAMP/targets/$(dirname "$X")"
  cp -p "$BASE/targets/$X" "$CAMP/targets/$X"
done
cp "$BASE/binaries-sha256.txt" "$L/base-binaries-sha256.txt"
cp "$BASE/base.json" "$L/base.json"
( cd "$CAMP" && shasum -a 256 -c "$L/base-binaries-sha256.txt" > /dev/null ) \
  || { echo "copied reference binaries differ from BASE" >&2; exit 3; }

# --- Builds ---
T=$CAMP/targets
CB="cargo +1.100.0 build --release --locked --offline"
( cd "$CAMP/A/sources/C/knotrel" && CARGO_TARGET_DIR=$T/cand-server $CB -p knotrel-server --bin knotrel-server --example measure_e2e ) > "$L/build-cand-server.log" 2>&1
( cd "$I" && CARGO_TARGET_DIR=$T/A-C-harness $CB -p knotrel-benchmarks --bin knotrel-benchmarks ) > "$L/build-A-C-harness.log" 2>&1
( cd "$B/tools/contention-probe" && CARGO_TARGET_DIR=$T/contention $CB ) > "$L/build-contention.log" 2>&1
( cd "$CAMP/build-inputs/knotrel-benchmarks/tools/cluster-probe" && CARGO_TARGET_DIR=$T/cluster-probe $CB ) > "$L/build-cluster-probe.log" 2>&1
( cd "$CAMP/src/cand/knotrel/integrations/postgres-feeder" && CARGO_TARGET_DIR=$T/feeder $CB --bin knotrel-pg-feeder --example load ) > "$L/build-feeder.log" 2>&1
for D in "$T"/cand-server/release "$T"/A-C-harness/release "$T"/contention/release "$T"/cluster-probe/release "$T"/feeder/release; do
  rm -rf "$D/deps" "$D/build" "$D/.fingerprint" "$D/incremental"
done
find "$T/cand-server/release/examples" "$T/feeder/release/examples" -type f ! -name measure_e2e ! -name load -delete 2>/dev/null || true

# --- Release-binary smoke test of the candidate server (deployment check, not a measurement) ---
bash "$CAMP/src/cand/knotrel/scripts/smoke-test-release-binary.sh" "$T/cand-server/release/knotrel-server" > "$L/smoke-cand-server.log" 2>&1

# --- V1: A identities and both plans (B = v1.4.0, C = candidate), then their dry runs ---
python3 - "$CAMP" "$REF" "$CAND" "$HARNESS" "$BASE" <<'PY'
import hashlib, json, sys
camp, ref, cand, harness, base = sys.argv[1:]
h = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
ids = {"comparison_identities": {}, "shared_binaries": {}}
locks = {"B": f"{base}/A/build-inputs/B/knotrel-benchmarks/Cargo.lock",
         "C": f"{camp}/A/build-inputs/C/knotrel-benchmarks/Cargo.lock"}
for label, commit, server in (("B", ref, "ref-server"), ("C", cand, "cand-server")):
    k = f"{camp}/A/sources/{label}/knotrel"
    hb = f"{camp}/targets/A-{label}-harness/release/knotrel-benchmarks"
    sb = f"{camp}/targets/{server}/release/knotrel-server"
    ids["comparison_identities"][label] = {
        "binaries": {"knotrel_benchmarks": {"path": hb, "sha256": h(hb), "source_commit": harness},
                     "knotrel_server": {"path": sb, "sha256": h(sb), "source_commit": commit}},
        "checkouts": {"benchmarks_source": {"commit": harness, "path": f"{camp}/A/sources/knotrel-benchmarks"},
                      "knotrel_source": {"commit": commit, "path": k}},
        "lockfiles": {"benchmarks_lock_derived": {"path": locks[label], "sha256": h(locks[label])},
                      "knotrel_lock": {"path": f"{k}/Cargo.lock", "sha256": h(f"{k}/Cargo.lock")}}}
m = f"{camp}/targets/cand-server/release/examples/measure_e2e"
ids["shared_binaries"]["measure_e2e"] = {"path": m, "sha256": h(m), "source_checkout": f"{camp}/A/sources/C/knotrel"}
json.dump(ids, open(f"{camp}/A/identities.json", "w"), indent=1)
PY
CELLS=$(cd "$B" && python3 -c "import sys; sys.path.insert(0, 'scripts'); import run_p0_aa; print(' '.join(run_p0_aa.QUALIFICATION_CELL_IDS))")
LIFECYCLE_QUALIFICATION_ROOTS="$CAMP:$BASE:$(dirname "$SOURCE_MANIFEST")"
export LIFECYCLE_QUALIFICATION_ROOTS
CK=v1.5.0-RQ-V1; S1="189110 189111 189112"; S2="189120 189121 189122"
# shellcheck disable=SC2086 # three seeds, one word each
( cd "$B" && python3 scripts/prepare_bc_qualification.py "$CAMP/A/plan" --identities "$CAMP/A/identities.json" --source-manifest "$SOURCE_MANIFEST" --checkpoint $CK-Block1 --session-seeds $S1 ) > "$L/A-plan.log" 2>&1
# shellcheck disable=SC2086 # nine cell ids, one word each
( cd "$B" && python3 scripts/prepare_bc_qualification.py "$CAMP/A/plan-block2" --identities "$CAMP/A/identities.json" --source-manifest "$SOURCE_MANIFEST" --phase extension --cells $CELLS --checkpoint $CK-Block2 --session-seeds $S2 ) > "$L/A-plan-block2.log" 2>&1
( cd "$B" && python3 scripts/run_p0_aa.py --manifest "$CAMP/A/plan/manifest.json" --schedule "$CAMP/A/plan/schedule.json" --dry-run ) > "$L/A-dry-run.log" 2>&1
( cd "$B" && python3 scripts/run_p0_aa.py --manifest "$CAMP/A/plan-block2/manifest.json" --schedule "$CAMP/A/plan-block2/schedule.json" --dry-run ) > "$L/A-block2-dry-run.log" 2>&1
LIFECYCLE_QUALIFICATION_ROOTS="$CAMP"
export LIFECYCLE_QUALIFICATION_ROOTS

# --- Delegated collectors ---
cat > "$CAMP/delegated/V1.sh" <<EOF
#!/bin/sh
# V1: the v1.0.0 A procedure, n = 24 fixed (two blocks of 12 pairs, no interim analysis).
# \$1: a fresh output directory.
set -eu
cd "$B"
LIFECYCLE_QUALIFICATION_ROOTS="$CAMP:$BASE:$(dirname "$SOURCE_MANIFEST")"
export LIFECYCLE_QUALIFICATION_ROOTS
python3 scripts/run_p0_aa.py --manifest "$CAMP/A/plan/manifest.json" --schedule "$CAMP/A/plan/schedule.json" --execute "\$1/raw-main"
python3 scripts/run_p0_aa.py --manifest "$CAMP/A/plan-block2/manifest.json" --schedule "$CAMP/A/plan-block2/schedule.json" --execute "\$1/extension/raw-extension"
EOF
( cd "$B" && python3 scripts/run_v100q_q.py --check-cells "$CAMP/src/cand/knotrel/integrations/postgres-feeder/examples/load.rs" ) > "$L/Q-cells-check.log" 2>&1

# --- Binary checksums (run_q.sh and the window script check them) ---
( cd "$CAMP" && find targets -type f -perm -u+x -path '*/release/*' ! -path '*/deps/*' ! -path '*/build/*' ! -name '*.d' -print0 | xargs -0 shasum -a 256 > binaries-sha256.txt )
sh "$B/$Q12/run_q.sh" "$CAMP" --prepare > "$L/Q-prepare.out" 2>&1

# C1a cluster arm: empty the etcd keyspace before each observation (no node runs then; the
# server keeps everything under /knotrel/ with no prefix setting), then exec the probe.
cat > "$CAMP/delegated/contention-cluster.sh" <<EOF
#!/bin/sh
set -eu
docker exec knotrel-test-etcd etcdctl --endpoints=https://127.0.0.1:2379 --cacert /tls/ca.pem --cert /tls/client.pem --key /tls/client-key.pem del --prefix /knotrel/ > /dev/null
exec "$T/contention/release/contention-probe" "\$@"
EOF

# --- Tool map (run_cf5.py: V1, V2, G, M1F in window 1; Q in window 2; C1a in window 3) ---
# contention_cluster carries the window-3 one-member etcd, started by run_window_v150q.sh into
# CAMP/etcd1 (knotrel's start-test-etcd.sh: certificates written there, port 2379).
python3 - "$CAMP" "$Q12" <<'PY'
import json, sys
camp, q12 = sys.argv[1:]
t = f"{camp}/targets"
b = f"{camp}/src/cand/knotrel-benchmarks"
probe = f"{t}/contention/release/contention-probe"
etcd = f"{camp}/etcd1"
tools = {
    "contention_cand": [probe, "--server-bin", f"{t}/cand-server/release/knotrel-server"],
    "contention_base": [probe, "--server-bin", f"{t}/ref-server/release/knotrel-server"],
    "contention_cluster": ["/bin/sh", f"{camp}/delegated/contention-cluster.sh",
                           "--server-bin", f"{t}/cand-server/release/knotrel-server",
                           "--cluster-etcd",
                           f"https://127.0.0.1:2379,{etcd}/ca.pem,{etcd}/client.pem,{etcd}/client-key.pem"],
    "_delegated": {
        "V1": {"argv": ["/bin/sh", f"{camp}/delegated/V1.sh", "{run}"], "cwd": b,
               "env": {"LIFECYCLE_QUALIFICATION_ROOTS": camp}},
        "Q": {"argv": ["/bin/sh", f"{b}/{q12}/run_q.sh", camp, "{run}"], "cwd": b,
              "incomplete_exit": [1], "tool_error_exit": [6]},
    },
    "_freeze": f"{b}/results/v1.5.0-qualification/FREEZE.json",
    "_checkouts": {"candidate": f"{camp}/src/cand/knotrel", "benchmarks": b,
                   "v140": f"{camp}/src/base/knotrel",
                   "v140_A": f"{camp}/A/sources/B/knotrel", "harness_a": f"{camp}/A/sources/knotrel-benchmarks"},
    "_lockfiles": [f"{camp}/src/cand/knotrel/Cargo.lock", f"{camp}/src/base/knotrel/Cargo.lock",
                   f"{b}/Cargo.lock", f"{b}/tools/contention-probe/Cargo.lock",
                   f"{b}/tools/cluster-probe/Cargo.lock",
                   f"{camp}/A/build-inputs/C/knotrel-benchmarks/Cargo.lock"],
}
json.dump(tools, open(f"{camp}/tools.json", "w"), indent=1)
PY

# --- Smoke runs (preparatory, decide nothing) ---
( cd "$B" && CONTENTION_PROBE_LOG_DIR="$CAMP/cf5-smoke-logs" python3 scripts/run_cf5.py --matrix "$B/$Q/v150q-w1-matrix.json" --tools "$CAMP/tools.json" --out "$CAMP/cf5-smoke" --preparatory --blocks V2,G,M1F --cells-per-block 1 --pairs 1 --warmup 0 ) > "$L/cf5-smoke.log" 2>&1
( cd "$B" && python3 scripts/run_v150q_storage.py --server-bin "$T/cand-server/release/knotrel-server" --ref-server-bin "$T/ref-server/release/knotrel-server" --out "$CAMP/storage-smoke" --smoke ) > "$L/storage-smoke.log" 2>&1
( cd "$B" && python3 scripts/run_v150q_cluster.py --knotrel-dir "$CAMP/src/cand/knotrel" --server-bin "$T/cand-server/release/knotrel-server" --cluster-probe-bin "$T/cluster-probe/release/cluster-probe" --contention-bin "$T/contention/release/contention-probe" --out "$CAMP/cluster-smoke" --smoke ) > "$L/cluster-smoke.log" 2>&1

( cd "$B" && python3 -c "import sys; sys.path.insert(0, 'scripts'); from cli_paths import confined; confined('$CAMP/tools.json', 'tools'); confined('$CAMP/w1', 'out')" ) \
  || { echo "campaign paths refused by cli_paths" >&2; exit 4; }
echo "after: $(df -Pk "$EVIDENCE" | awk 'NR==2 {print $4}') KB free; campaign $(du -sk "$CAMP" | cut -f1) KB" >> "$L/disk.txt"
echo "PREPARED $CAMP"
echo "windows: sh $CAMP/scripts/run_window_v150q.sh $CAMP 1   (then 2, then 3)"
