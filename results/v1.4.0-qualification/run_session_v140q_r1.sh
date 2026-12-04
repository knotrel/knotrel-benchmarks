#!/bin/sh
# Runs the single session of the targeted re-collection R1 of the v1.4.0 qualification
# (knotrel#188; plan results/v1.4.0-qualification/PLAN.md section 15) on a campaign prepared by
# prepare_v140q_r1.sh. Adapted from run_session_v140q.sh with the same host rules; only the
# steps differ.
#
# Usage: run_session_v140q_r1.sh CAMP
#
# Steps (one session, one cap measured from its start; PLAN 15.2, 15.5):
#   1. cf5      run_cf5.py on the R1 matrix: smoke, V1 (delegated, first), then K1 and K2 of
#               cluster-forest (paired, derived order seed).
#   2. storage  only if FREEZE-R1.json names a "storage" scope (blocks and engines approved
#               by the maintainer): run_v140q_storage.py on those blocks and engines, with
#               its decisive correctness gates.
#   Then the closing host reading and the swap verdict of the session.
# No step starts after the deadline; a step incomplete at the cap is INCOMPLETE.
#
# Preconditions, as run_session_v140q.sh: AC power; binaries unchanged since the preparation;
# the host restarted after the preparation, so `sysctl vm.swapusage` reports 0 used (exit 3
# otherwise); at least 25 GB free. Then a wait of up to 20 minutes for the 1-minute load
# average below 3 (OUT/load-wait.json), and a thermal wait before each step (OUT/thermal-waits.jsonl).
# Exit handling in OUT/steps.jsonl: a non-zero exit of a step stops the session (2). Non-zero
# swap deltas make the session NONCONFORMING (exit 5). Every step runs under caffeinate -ims.
# Sleep log: only pmset log lines that start with a date at or after the start and record a
# Sleep or Wake event (the frozen script's lexical filter also kept older header lines; fixed
# here, as the attempt 1 report noted).
set -eu
CAMP=${1:?usage: run_session_v140q_r1.sh CAMP}
CAMP=${CAMP%/}
B=$CAMP/src/cand/knotrel-benchmarks
T=$CAMP/targets
OUT=$CAMP/session1
Q=results/v1.4.0-qualification
FREEZE_FILE=$B/$Q/FREEZE-R1.json
if [ -e "$OUT" ]; then echo "refusing to reuse $OUT" >&2; exit 3; fi
[ -f "$CAMP/tools.json" ] || { echo "not a prepared campaign: $CAMP" >&2; exit 3; }
[ ! -e "$CAMP/logs/PREPARE-FAILED.txt" ] || { echo "preparation failed: $CAMP/logs/PREPARE-FAILED.txt" >&2; exit 3; }
pmset -g batt | head -1 | grep -q "AC Power" || { echo "not on AC power" >&2; exit 3; }
( cd "$CAMP" && shasum -a 256 -c binaries-sha256.txt > /dev/null ) || { echo "a binary changed since the preparation" >&2; exit 3; }
CAP_HOURS=$(python3 -c "import json, sys; print(json.load(open(sys.argv[1]))['cap_hours'])" "$FREEZE_FILE")
STORAGE=$(python3 -c "import json, sys; s = json.load(open(sys.argv[1])).get('storage'); print('' if not s else s['blocks'] + ' ' + s['engines'])" "$FREEZE_FILE")
SWAP_USED=$(sysctl -n vm.swapusage | sed -n 's/.*used = *\([0-9.]*\)M.*/\1/p')
[ "$SWAP_USED" = "0.00" ] || { echo "swap in use (${SWAP_USED}M): restart the host first (plan section 5)" >&2; exit 3; }
FREE_KB=$(df -Pk "$CAMP" | awk 'NR==2 {print $4}')
[ "$FREE_KB" -ge $((25 * 1024 * 1024)) ] || { echo "only $((FREE_KB / 1024 / 1024)) GB free; 25 GB required (plan section 5)" >&2; exit 3; }
mkdir -p "$OUT"
LIFECYCLE_QUALIFICATION_ROOTS="$CAMP"
export LIFECYCLE_QUALIFICATION_ROOTS
snapshot() {
  { date -u +%Y-%m-%dT%H:%M:%SZ; vm_stat; sysctl vm.swapusage; pmset -g batt; pmset -g therm
    pmset -g sysload; uptime; df -Pk "$CAMP"; } > "$1" 2>&1
}
W0=$(date +%s)
while :; do
  LOAD=$(sysctl -n vm.loadavg | awk '{print $2}')
  python3 -c "import sys; sys.exit(0 if float(sys.argv[1]) < 3 else 1)" "$LOAD" && break
  [ $(( $(date +%s) - W0 )) -ge 1200 ] && break
  sleep 15
done
echo "{\"waited_s\": $(( $(date +%s) - W0 )), \"load_1m_at_start\": $LOAD}" > "$OUT/load-wait.json"
snapshot "$OUT/host-before.txt"
START=$(date +%s)
DEADLINE=$(python3 -c "import sys; print(int(sys.argv[1]) + int(float(sys.argv[2]) * 3600))" "$START" "$CAP_HOURS")
echo "{\"start\": $START, \"deadline\": $DEADLINE, \"cap_hours\": $CAP_HOURS, \"storage\": \"$STORAGE\"}" > "$OUT/session.json"
STOPPED=""
thermal_wait() {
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
step() {
  NAME=$1; shift
  if [ -n "$STOPPED" ]; then
    echo "{\"step\": \"$NAME\", \"state\": \"NOT_RUN\", \"reason\": \"$STOPPED\"}" >> "$OUT/steps.jsonl"; RC=-1; return 0
  fi
  if [ "$(date +%s)" -ge "$DEADLINE" ]; then
    echo "{\"step\": \"$NAME\", \"state\": \"NOT_RUN\", \"reason\": \"cap\"}" >> "$OUT/steps.jsonl"; RC=-1; return 0
  fi
  thermal_wait "$NAME"
  NOW=$(date +%s)
  if [ "$NOW" -ge "$DEADLINE" ]; then
    echo "{\"step\": \"$NAME\", \"state\": \"NOT_RUN\", \"reason\": \"cap\"}" >> "$OUT/steps.jsonl"; RC=-1; return 0
  fi
  RC=0
  caffeinate -ims "$@" > "$OUT/$NAME.log" 2>&1 || RC=$?
  echo "{\"step\": \"$NAME\", \"start\": $NOW, \"end\": $(date +%s), \"exit\": $RC, \"free_kb\": $(df -Pk "$CAMP" | awk 'NR==2 {print $4}')}" >> "$OUT/steps.jsonl"
}

# 1. run_cf5.py: the R1 matrix (V1 first, then K1 and K2 of cluster-forest).
step cf5 sh -c "cd '$B' && python3 scripts/run_cf5.py --matrix '$B/$Q/v140q-r1-matrix.json' --tools '$CAMP/tools.json' --out '$OUT/cf5'"
[ "$RC" -eq 0 ] || [ "$RC" -eq -1 ] || STOPPED="cf5 exit $RC"
# 2. The storage runner, only on the approved storage scope.
if [ -n "$STORAGE" ]; then
  # shellcheck disable=SC2086 # two words: blocks and engines
  set -- $STORAGE
  step storage sh -c "cd '$B' && python3 scripts/run_v140q_storage.py --server-bin '$T/cand-server/release/knotrel-server' --out '$OUT/storage' --blocks '$1' --engines '$2' --deadline-epoch $DEADLINE"
  [ "$RC" -eq 0 ] || [ "$RC" -eq -1 ] || STOPPED="storage exit $RC"
fi

snapshot "$OUT/host-after.txt"
pmset -g log 2>/dev/null | awk -v s="$(date -r "$START" '+%Y-%m-%d %H:%M:%S')" \
  '/^[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9] [0-9][0-9]:[0-9][0-9]:[0-9][0-9]/ && substr($0, 1, 19) >= s && /[[:space:]](Sleep|Wake)[[:space:]]/' > "$OUT/sleep-log.txt" || true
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
