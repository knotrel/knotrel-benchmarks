#!/bin/sh
# Supplement of attempt 4 of the v1.2.0 release qualification (knotrel#182): the cells that
# session 1 left NOT_RUN at its disk stop, collected once with the campaign's frozen binaries.
# Protocol: results/v1.2.0-qualification/attempt4-supplement/PROTOCOL.md.
#
# Usage: run_supplement.sh CAMP FREEZE_SHA
#   CAMP        the attempt-4 campaign directory (its session1, tools.json, binaries and
#               binaries-sha256.txt are used unchanged)
#   FREEZE_SHA  the supplement freeze commit; this checkout must be at it and clean
#
# Before any observation, every check below must pass, or the script exits 3 and nothing runs:
# - FREEZE_SHA only adds results/v1.2.0-qualification/attempt4-supplement/FREEZE.json, and the
#   record names its parent as tooling;
# - the record names the campaign, its candidate, the attempt-4 freeze, the matrix SHA-256 and
#   the SHA-256 of CAMP/binaries-sha256.txt, and these match;
# - every binary in CAMP/binaries-sha256.txt matches its hash (shasum -c);
# - the record's cells are exactly session 1's NOT_RUN cells (run_cf5.py checks this again);
# - the campaign volume has at least min_free_disk_gb_at_start GB free.
# Then run_cf5.py runs as session 2 with --supplement (same binaries and checkouts, session 1's
# order seed and schedule, the record's cap); the matrix's 2 GB floor still applies.
# Host snapshots before and after, as run_session.sh; a non-zero swap delta exits 5.
set -eu
CAMP=${1:?usage: run_supplement.sh CAMP FREEZE_SHA}
CAMP=${CAMP%/}
FREEZE=${2:?usage: run_supplement.sh CAMP FREEZE_SHA}
B=$(cd "$(dirname "$0")/../.." && pwd)
F=results/v1.2.0-qualification/attempt4-supplement/FREEZE.json
OUT=$CAMP/supplement
HOSTDIR=$CAMP/host-supplement
fail() { echo "NOT STARTED: $*" >&2; exit 3; }
[ -e "$OUT" ] && fail "refusing to reuse $OUT"
[ -z "$(git -C "$B" status --porcelain)" ] || fail "dirty checkout $B"
FREEZE=$(git -C "$B" rev-parse "$FREEZE^{commit}") || fail "unknown commit $2"
[ "$(git -C "$B" rev-parse HEAD)" = "$FREEZE" ] || fail "$B is not at the freeze commit $FREEZE"
PARENT=$(git -C "$B" rev-parse "$FREEZE^")
CHANGED=$(git -C "$B" diff --name-status "$PARENT" "$FREEZE")
[ "$CHANGED" = "$(printf 'A\t%s' "$F")" ] || fail "the freeze commit must only add $F; it changes: $CHANGED"
MATRIX=$(python3 - "$CAMP" "$B/$F" "$PARENT" <<'PY'
import hashlib, json, os, subprocess, sys
camp, record_path, parent = sys.argv[1:]
record = json.load(open(record_path))
tools = json.load(open(os.path.join(camp, "tools.json")))
freeze = json.load(open(tools["_freeze"]))
matrix = os.path.join(os.path.dirname(tools["_freeze"]), "v120q-matrix.json")
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
bench = tools["_checkouts"]["benchmarks"]
attempt4 = subprocess.run(["git", "-C", bench, "rev-parse", "HEAD"], capture_output=True,
                          text=True, check=True).stdout.strip()
status = json.load(open(os.path.join(camp, "session1", "status.json")))
not_run = sorted(c for c, s in status["cells"].items() if s["state"] in ("NOT_RUN", "INCOMPLETE"))
checks = [
    ("tooling", record.get("tooling"), parent),
    ("campaign", record.get("campaign"), os.path.basename(camp)),
    ("candidate", record.get("candidate"), freeze.get("candidate")),
    ("attempt4_freeze", record.get("attempt4_freeze"), attempt4),
    ("matrix_sha256", record.get("matrix_sha256"), sha(matrix)),
    ("matrix_sha256 (attempt-4 freeze)", record.get("matrix_sha256"), freeze.get("matrix_sha256")),
    ("binaries_sha256_list", record.get("binaries_sha256_list"),
     sha(os.path.join(camp, "binaries-sha256.txt"))),
    ("cells", sorted(record.get("cells", [])), not_run),
    ("session 1 end", str(status.get("end_cause", "")).startswith("disk"), True),
]
problems = [f"{name}: record {got!r}, campaign {want!r}" for name, got, want in checks if got != want]
if not isinstance(record.get("cap_hours"), (int, float)) or record["cap_hours"] <= 0:
    problems.append("no positive cap_hours")
if problems:
    sys.exit("; ".join(problems))
print(matrix)
PY
) || fail "the freeze record does not match the campaign"
mkdir -p "$HOSTDIR"
( cd "$CAMP" && shasum -a 256 -c binaries-sha256.txt ) > "$HOSTDIR/binaries-check.txt" 2>&1 \
  || fail "binary hash mismatch ($HOSTDIR/binaries-check.txt)"
NEED=$(python3 -c "import json, sys; print(int(json.load(open(sys.argv[1]))['min_free_disk_gb_at_start']))" "$B/$F")
FREE_KB=$(df -k "$CAMP" | awk 'NR == 2 {print $4}')
echo "free: $FREE_KB KB; required at start: $NEED GB" > "$HOSTDIR/disk.txt"
[ "$FREE_KB" -ge $((NEED * 1000 * 1000)) ] || fail "less than $NEED GB free on the campaign volume"
echo "matrix: $MATRIX" > "$HOSTDIR/matrix.txt"
echo "$FREEZE" > "$HOSTDIR/tooling-rev.txt"
snapshot() {
  { date -u +%Y-%m-%dT%H:%M:%SZ; vm_stat; sysctl vm.swapusage; pmset -g batt; pmset -g therm; uptime; df -k "$CAMP"; } > "$1" 2>&1
}
snapshot "$HOSTDIR/host-before.txt"
RC=0
( cd "$B" && LIFECYCLE_QUALIFICATION_ROOTS="$CAMP:$B" caffeinate -ims python3 scripts/run_cf5.py \
    --matrix "$MATRIX" --tools "$CAMP/tools.json" --out "$OUT" \
    --session 2 --resume-from "$CAMP/session1" --supplement "$B/$F" ) || RC=$?
snapshot "$HOSTDIR/host-after.txt"
SWAP=0
python3 - "$HOSTDIR" "$RC" <<'PY' || SWAP=$?
import json, re, sys
d, rc = sys.argv[1], int(sys.argv[2])
def counters(name):
    text = open(f"{d}/{name}").read()
    return {k: int(re.search(rf"^{k}:\s+(\d+)\.", text, re.M).group(1)) for k in ("Swapins", "Swapouts")}
before, after = counters("host-before.txt"), counters("host-after.txt")
delta = {k: after[k] - before[k] for k in before}
record = {"before": before, "after": after, "delta": delta, "run_cf5_exit": rc,
          "swap_activity": any(delta.values())}
json.dump(record, open(f"{d}/swap-activity.json", "w"), indent=1)
print(json.dumps(record))
sys.exit(5 if record["swap_activity"] else 0)
PY
[ "$RC" -ne 0 ] && exit "$RC"
exit "$SWAP"
