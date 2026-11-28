#!/bin/sh
# FU-V1 of the v1.2.0 release qualification (knotrel#182; knotrel
# docs/releases/v1.2.0-qualification-plan.md, section 14.9, pre-authorized by the maintainer).
#
# Usage: run_fu_v1.sh CAMP [--attempt 3|4] CELL [CELL...]
#   CAMP  the attempt's campaign directory (its A/identities.json and binaries are reused
#         unchanged: the same candidate and v1.1.0 builds as the session's V1)
#   --attempt  3 (default; section 14.9: seeds from 182330) or 4 (section 15.5: seeds from
#              182430, and b64 may be listed)
#   CELL  a listed V1 cell that is not PASS on the candidate
#
# Each cell runs 48 more pairs with the frozen A rules: four blocks, each a v0.4.0
# extension plan (three sessions of two B->C and two C->B pairs per cell), so 12 pairs per
# cell and block. Session seeds: attempt 3 182330-182341, attempt 4 182430-182441 (section
# 15.5), three per block in order. Section 14.9
# lists 182330-182335, which covers two blocks only; the four blocks that 48 pairs need
# continue the same series (disclosed in the attempt-3 report).
#
# Every plan is generated and dry-run (provenance) before the first execution. The blocks
# then run in order into CAMP/FU-V1/raw-b1..raw-b4; nothing is analyzed between them.
# Host snapshots (vm_stat, swap usage, power, thermal) are taken before and after;
# non-zero swap deltas make the follow-up NONCONFORMING and the script exits 5.
# Analysis: scripts/analyze_v120q_fu.py --block raw-b1 ... --block raw-b4 --cells CELL...
set -eu
CAMP=${1:?usage: run_fu_v1.sh CAMP [--attempt 3|4] CELL [CELL...]}
CAMP=${CAMP%/}
shift
ATTEMPT=3
if [ "${1:-}" = --attempt ]; then
  ATTEMPT=${2:?--attempt needs 3 or 4}
  shift 2
fi
case "$ATTEMPT" in 3) SEED=182330 ;; 4) SEED=182430 ;; *) echo "--attempt must be 3 or 4" >&2; exit 3 ;; esac
[ $# -ge 1 ] || { echo "at least one cell" >&2; exit 3; }
B=$(cd "$(dirname "$0")/../.." && pwd)
EVIDENCE=${EVIDENCE_ROOT:-/Users/rt/workspace/knotrel/evidence}
SOURCE_MANIFEST=${SOURCE_MANIFEST:-$EVIDENCE/p0-coverage-increment-1-plan-20261030/manifest.json}
SOURCE_MANIFEST_SHA256=95dfdabd165863c832473cd756441c0b825a846a64be45367b52901e2f6c8d42
for C in "$@"; do
  case "$C" in
    http_lifecycle_compact_bfs_small|http_standalone_batch_b1_compact_bfs|http_standalone_batch_b256_compact_bfs) ;;
    http_standalone_batch_b64_compact_bfs) [ "$ATTEMPT" = 4 ] || { echo "$C is listed only in attempt 4 (section 15.5)" >&2; exit 3; } ;;
    *) echo "$C is not a listed V1 cell" >&2; exit 3 ;;
  esac
done
[ "$(shasum -a 256 "$SOURCE_MANIFEST" | cut -d' ' -f1)" = "$SOURCE_MANIFEST_SHA256" ] \
  || { echo "source manifest hash mismatch" >&2; exit 3; }
[ -z "$(git -C "$B" status --porcelain)" ] || { echo "dirty checkout $B" >&2; exit 3; }
FU=$CAMP/FU-V1
if [ -e "$FU" ]; then echo "refusing to reuse $FU" >&2; exit 3; fi
mkdir -p "$FU"
git -C "$B" rev-parse HEAD > "$FU/tooling-rev.txt"
LIFECYCLE_QUALIFICATION_ROOTS="$CAMP:$(dirname "$SOURCE_MANIFEST")"
export LIFECYCLE_QUALIFICATION_ROOTS
for N in 1 2 3 4; do
  S="$SEED $((SEED + 1)) $((SEED + 2))"
  SEED=$((SEED + 3))
  # shellcheck disable=SC2086 # three seeds, one word each
  ( cd "$B" && python3 scripts/prepare_bc_qualification.py "$FU/plan-b$N" --identities "$CAMP/A/identities.json" \
      --source-manifest "$SOURCE_MANIFEST" --phase extension --cells "$@" \
      --checkpoint "v1.2.0-RQ$ATTEMPT-FU-V1-Block$N" --session-seeds $S ) > "$FU/plan-b$N.log" 2>&1
  ( cd "$B" && python3 scripts/run_p0_aa.py --manifest "$FU/plan-b$N/manifest.json" \
      --schedule "$FU/plan-b$N/schedule.json" --dry-run ) > "$FU/dry-run-b$N.log" 2>&1
done
snapshot() {
  { date -u +%Y-%m-%dT%H:%M:%SZ; vm_stat; sysctl vm.swapusage; pmset -g batt; pmset -g therm; uptime; } > "$1" 2>&1
}
snapshot "$FU/host-before.txt"
RC=0
for N in 1 2 3 4; do
  ( cd "$B" && caffeinate -ims python3 scripts/run_p0_aa.py --manifest "$FU/plan-b$N/manifest.json" \
      --schedule "$FU/plan-b$N/schedule.json" --execute "$FU/raw-b$N" ) > "$FU/run-b$N.log" 2>&1 || { RC=$?; break; }
done
snapshot "$FU/host-after.txt"
SWAP=0
python3 - "$FU" "$RC" <<'PY' || SWAP=$?
import json, re, sys
d, rc = sys.argv[1], int(sys.argv[2])
def counters(name):
    text = open(f"{d}/{name}").read()
    return {k: int(re.search(rf"^{k}:\s+(\d+)\.", text, re.M).group(1)) for k in ("Swapins", "Swapouts")}
before, after = counters("host-before.txt"), counters("host-after.txt")
delta = {k: after[k] - before[k] for k in before}
record = {"before": before, "after": after, "delta": delta, "collector_exit": rc,
          "swap_activity": any(delta.values())}
json.dump(record, open(f"{d}/swap-activity.json", "w"), indent=1)
print(json.dumps(record))
sys.exit(5 if record["swap_activity"] else 0)
PY
[ "$RC" -ne 0 ] && exit "$RC"
exit "$SWAP"
