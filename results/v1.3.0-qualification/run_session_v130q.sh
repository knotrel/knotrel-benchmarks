#!/bin/sh
# Runs the single v1.3.0 release-qualification session (knotrel#187; plan
# results/v1.3.0-qualification/PLAN.md, sections 4, 5, 7 and 8) on a campaign prepared by
# prepare_v130q.sh, and records the host conformance data around it. Orchestration only: every
# collector is the frozen one, with the arguments declared in prepare_v130q.sh.
#
# Usage: run_session_v130q.sh CAMP
#
# Order (plan amendment 2; one session, one cap measured from its start, plan section 7): V1,
# then run_cf5.py (smoke, then V2, N2, N3 in the matrix's priority order), Q, Q-K4, D2 (block B4
# as in v1.2.0), N1. No step starts after the cap; a step still incomplete at the cap is
# INCOMPLETE and nothing grows to finish it. run_cf5.py applies the matrix's cap from its own
# start, which comes after V1; the session's cap still bounds every later step.
#
# Thermal wait (amendment 2): before each step, the script polls `pmset -g sysload` every 15 s
# until its thermal level reads Great or OK (the levels run_p0_aa.py accepts), for at most 15 minutes (OUT/thermal-waits.jsonl). The wait
# counts against the cap. If the level is still neither, the step runs anyway and its own host
# checks decide (V1's run_p0_aa.py refuses to start).
#
# Exit handling, per step, in OUT/steps.jsonl:
#   run_cf5.py, V1, D2, N1: non-zero stops the session (correctness gate, plan section 8);
#   Q, Q-K4 (run_q.sh): 0 complete; 1 NONCONFORMING by Q's own cap (recorded, continue);
#   4 infrastructure (Docker or PostgreSQL unavailable): rerun once; 6 tool error after the
#   measurement (recorded, continue, never a verdict); anything else stops the session.
# Precondition (amendment 3): the host was restarted after the preparation, so `sysctl
# vm.swapusage` must report 0 used; otherwise the script refuses to start (exit 3).
# Before and after: vm_stat (cumulative Swapins and Swapouts), sysctl vm.swapusage, pmset power
# and thermal state, uptime (OUT/host-before.txt, OUT/host-after.txt, OUT/swap-activity.json).
# Non-zero swap deltas make the session NONCONFORMING (exit 5); the analysis must then not
# publish classes. The session runs under caffeinate -ims.
set -eu
CAMP=${1:?usage: run_session_v130q.sh CAMP}
CAMP=${CAMP%/}
B=$CAMP/src/cand/knotrel-benchmarks
T=$CAMP/targets
OUT=$CAMP/session1
Q=results/v1.3.0-qualification
Q12=results/v1.2.0-qualification
if [ -e "$OUT" ]; then echo "refusing to reuse $OUT" >&2; exit 3; fi
[ -f "$CAMP/tools.json" ] || { echo "not a prepared campaign: $CAMP" >&2; exit 3; }
[ ! -e "$CAMP/logs/PREPARE-FAILED.txt" ] || { echo "preparation failed: $CAMP/logs/PREPARE-FAILED.txt" >&2; exit 3; }
pmset -g batt | head -1 | grep -q "AC Power" || { echo "not on AC power" >&2; exit 3; }
( cd "$CAMP" && shasum -a 256 -c binaries-sha256.txt > /dev/null ) || { echo "a binary changed since the preparation" >&2; exit 3; }
CAP_HOURS=$(python3 -c "import json, sys; print(json.load(open(sys.argv[1]))['cap_hours'])" "$B/$Q/FREEZE.json")
SWAP_USED=$(sysctl -n vm.swapusage | sed -n 's/.*used = *\([0-9.]*\)M.*/\1/p')
[ "$SWAP_USED" = "0.00" ] || { echo "swap in use (${SWAP_USED}M): restart the host first (amendment 3)" >&2; exit 3; }
mkdir -p "$OUT"
LIFECYCLE_QUALIFICATION_ROOTS="$CAMP"
export LIFECYCLE_QUALIFICATION_ROOTS
snapshot() {
  { date -u +%Y-%m-%dT%H:%M:%SZ; vm_stat; sysctl vm.swapusage; pmset -g batt; pmset -g therm; uptime; } > "$1" 2>&1
}
snapshot "$OUT/host-before.txt"
START=$(date +%s)
DEADLINE=$(python3 -c "import sys; print(int(sys.argv[1]) + int(float(sys.argv[2]) * 3600))" "$START" "$CAP_HOURS")
STOPPED=""
thermal_wait() {  # thermal_wait NAME: bounded wait for pmset sysload thermal level Great or OK.
  W0=$(date +%s); LEVEL=""
  while :; do
    LEVEL=$(pmset -g sysload 2>/dev/null | sed -n 's/.*thermal level = *//p' | head -1)
    case "$LEVEL" in Great|OK) break ;; esac
    [ $(( $(date +%s) - W0 )) -ge 900 ] && break
    [ "$(date +%s)" -ge "$DEADLINE" ] && break
    sleep 15
  done
  echo "{\"step\": \"$1\", \"waited_s\": $(( $(date +%s) - W0 )), \"thermal_level\": \"$LEVEL\"}" >> "$OUT/thermal-waits.jsonl"
}
step() {  # step NAME CMD...: runs CMD unless the cap passed; records the outcome; sets RC.
  NAME=$1; shift
  NOW=$(date +%s)
  if [ -n "$STOPPED" ]; then
    echo "{\"step\": \"$NAME\", \"state\": \"NOT_RUN\", \"reason\": \"$STOPPED\"}" >> "$OUT/steps.jsonl"; RC=-1; return 0
  fi
  if [ "$NOW" -ge "$DEADLINE" ]; then
    echo "{\"step\": \"$NAME\", \"state\": \"NOT_RUN\", \"reason\": \"cap\"}" >> "$OUT/steps.jsonl"; RC=-1; return 0
  fi
  thermal_wait "$NAME"
  NOW=$(date +%s)
  if [ "$NOW" -ge "$DEADLINE" ]; then
    echo "{\"step\": \"$NAME\", \"state\": \"NOT_RUN\", \"reason\": \"cap\"}" >> "$OUT/steps.jsonl"; RC=-1; return 0
  fi
  RC=0
  caffeinate -ims "$@" > "$OUT/$NAME.log" 2>&1 || RC=$?
  echo "{\"step\": \"$NAME\", \"start\": $NOW, \"end\": $(date +%s), \"exit\": $RC}" >> "$OUT/steps.jsonl"
}

# 1. V1 (A procedure, two blocks of 12 pairs), first, as in v1.2.0 (amendment 2).
step V1 sh "$CAMP/delegated/V1.sh" "$OUT/V1"
[ "$RC" -eq 0 ] || [ "$RC" -eq -1 ] || STOPPED="V1 exit $RC"
# 2. run_cf5.py: smoke, V2, N2, N3 (frozen matrix, derived order seed; --cap-hours is a
# preparatory-only option, so run_cf5.py applies the matrix's cap from its own start).
step cf5 sh -c "cd '$B' && python3 scripts/run_cf5.py --matrix '$B/$Q/v130q-matrix.json' --tools '$CAMP/tools.json' --out '$OUT/cf5'"
[ "$RC" -eq 0 ] || [ "$RC" -eq -1 ] || STOPPED="cf5 exit $RC"
# 3-4. Q and Q-K4 (run_q.sh of v1.2.0, unchanged; exit 4 rerun once). The run directories are
# named <cell>-attempt<k>, the layout evaluate_v100q_q.py accepts (amendment 3).
for CELL in Q Q-K4; do
  VARIANT=""; [ "$CELL" = Q-K4 ] && VARIANT=variant-k4
  step "$CELL" sh "$B/$Q12/run_q.sh" "$CAMP" "$OUT/$CELL-attempt1" $VARIANT
  if [ "$RC" -eq 4 ]; then
    step "$CELL-retry" sh "$B/$Q12/run_q.sh" "$CAMP" "$OUT/$CELL-attempt2" $VARIANT
  fi
  case "$RC" in 0|1|6|-1) ;; *) STOPPED="$CELL exit $RC" ;; esac
done
# 5. D2: block B4 as in v1.2.0 (the hub 10k events cell decides D2).
# shellcheck disable=SC2046 # the declared arguments, paths without spaces
step D2 sh -c "cd '$B' && python3 scripts/run_lifecycle_qualification.py --out '$OUT/B4' $(cat "$CAMP/delegated/B4.args")"
[ "$RC" -eq 0 ] || [ "$RC" -eq -1 ] || STOPPED="D2 exit $RC"
# 6. N1: snapshots, restore and rebuild (6 pairs per engine, equivalence gate).
step N1 sh -c "cd '$B' && python3 scripts/run_v130q_snapshot.py --server-bin '$T/cand-server/release/knotrel-server' --out '$OUT/N1'"
[ "$RC" -eq 0 ] || [ "$RC" -eq -1 ] || STOPPED="N1 exit $RC"

snapshot "$OUT/host-after.txt"
SWAP=0
python3 - "$OUT" "$START" "$STOPPED" <<'PY' || SWAP=$?
import json, re, sys, time
d, start, stopped = sys.argv[1], int(sys.argv[2]), sys.argv[3]
def counters(name):
    text = open(f"{d}/{name}").read()
    return {k: int(re.search(rf"^{k}:\s+(\d+)\.", text, re.M).group(1)) for k in ("Swapins", "Swapouts")}
before, after = counters("host-before.txt"), counters("host-after.txt")
delta = {k: after[k] - before[k] for k in before}
record = {"before": before, "after": after, "delta": delta, "swap_activity": any(delta.values()),
          "session_seconds": int(time.time()) - start, "stopped": stopped or None}
json.dump(record, open(f"{d}/swap-activity.json", "w"), indent=1)
print(json.dumps(record))
sys.exit(5 if record["swap_activity"] else 0)
PY
[ -n "$STOPPED" ] && { echo "session stopped: $STOPPED" >&2; exit 2; }
exit "$SWAP"
