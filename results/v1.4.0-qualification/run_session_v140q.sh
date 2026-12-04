#!/bin/sh
# Runs the single v1.4.0 release-qualification session (knotrel#188; plan
# results/v1.4.0-qualification/PLAN.md, sections 4, 5, 7 and 8) on a campaign prepared by
# prepare_v140q.sh, and records the host conformance data around it. Orchestration only: every
# collector is the frozen one, with the arguments declared in prepare_v140q.sh.
#
# Usage: run_session_v140q.sh CAMP
#
# Steps (plan section 5; one session, one cap measured from its start, plan section 8):
#   1. cf5      run_cf5.py on the frozen matrix: smoke, V1 (delegated, first), V2, K1, K2, KL,
#               M1, G, A (paired, derived order seed), then Q, Q-K4 and B4 (delegated: Q exit 4
#               rerun once, exit 1 INCOMPLETE by Q's own cap, exit 6 TOOL_ERROR). run_cf5.py
#               applies the matrix's cap (the frozen cap_hours) from its own start and stops
#               below the matrix's 25 GB free-disk floor.
#   2. storage  run_v140q_storage.py: FS, D1-D4, M2-M4, B1-B2, P1-P2 (each block refuses below
#               10 GB free); no block starts after the session deadline.
#   Then the closing host reading and the swap verdict of the session.
#   3. P2X      (plan amendment A1) startup with 10 000 catalogued graphs, after the closing
#               reading, with its own swap counters (OUT/P2X-swap.json): the server holds about
#               9 GB of RSS there, so its swap activity, if any, is recorded against P2X only
#               and never makes the session NONCONFORMING. It runs only if the session was not
#               stopped and the deadline has not passed.
# No step starts after the deadline; a step incomplete at the cap is INCOMPLETE and nothing
# grows to finish it.
#
# Preconditions: AC power; the binaries unchanged since the preparation; the host restarted
# after the preparation, so `sysctl vm.swapusage` reports 0 used (exit 3 otherwise); at least
# 25 GB free on the campaign volume. After them the script waits up to 20 minutes for the
# 1-minute load average to fall below 3 and records the load at start (OUT/load-wait.json),
# without other conditions.
# Thermal wait before each step: `pmset -g sysload` polled every 15 s until its thermal level
# reads Great or OK, for at most 15 minutes (OUT/thermal-waits.jsonl); counted against the cap.
# Audit logs: the A1-audit arms write server logs under OUT/cf5-logs (CONTENTION_PROBE_LOG_DIR);
# after step 1 they are compressed with zstd -19 (the originals removed only after zstd -t).
# Exit handling, per step, in OUT/steps.jsonl: a non-zero exit of cf5 or storage stops the
# session (2): a correctness gate (3), an infrastructure failure (1) or a host refusal (4).
# Before and after: vm_stat (cumulative Swapins and Swapouts), sysctl vm.swapusage, pmset power
# and thermal state, pmset sleep log, uptime, free disk (OUT/host-before.txt,
# OUT/host-after.txt, OUT/swap-activity.json). Non-zero swap deltas make the session
# NONCONFORMING (exit 5). Every step runs under caffeinate -ims.
set -eu
CAMP=${1:?usage: run_session_v140q.sh CAMP}
CAMP=${CAMP%/}
B=$CAMP/src/cand/knotrel-benchmarks
T=$CAMP/targets
OUT=$CAMP/session1
Q=results/v1.4.0-qualification
if [ -e "$OUT" ]; then echo "refusing to reuse $OUT" >&2; exit 3; fi
[ -f "$CAMP/tools.json" ] || { echo "not a prepared campaign: $CAMP" >&2; exit 3; }
[ ! -e "$CAMP/logs/PREPARE-FAILED.txt" ] || { echo "preparation failed: $CAMP/logs/PREPARE-FAILED.txt" >&2; exit 3; }
pmset -g batt | head -1 | grep -q "AC Power" || { echo "not on AC power" >&2; exit 3; }
( cd "$CAMP" && shasum -a 256 -c binaries-sha256.txt > /dev/null ) || { echo "a binary changed since the preparation" >&2; exit 3; }
CAP_HOURS=$(python3 -c "import json, sys; print(json.load(open(sys.argv[1]))['cap_hours'])" "$B/$Q/FREEZE.json")
SWAP_USED=$(sysctl -n vm.swapusage | sed -n 's/.*used = *\([0-9.]*\)M.*/\1/p')
[ "$SWAP_USED" = "0.00" ] || { echo "swap in use (${SWAP_USED}M): restart the host first (plan section 5)" >&2; exit 3; }
FREE_KB=$(df -Pk "$CAMP" | awk 'NR==2 {print $4}')
[ "$FREE_KB" -ge $((25 * 1024 * 1024)) ] || { echo "only $((FREE_KB / 1024 / 1024)) GB free; 25 GB required (plan section 5)" >&2; exit 3; }
command -v zstd > /dev/null || { echo "zstd not found (audit logs are compressed with it)" >&2; exit 3; }
mkdir -p "$OUT" "$OUT/cf5-logs"
LIFECYCLE_QUALIFICATION_ROOTS="$CAMP"
CONTENTION_PROBE_LOG_DIR="$OUT/cf5-logs"
export LIFECYCLE_QUALIFICATION_ROOTS CONTENTION_PROBE_LOG_DIR
snapshot() {
  { date -u +%Y-%m-%dT%H:%M:%SZ; vm_stat; sysctl vm.swapusage; pmset -g batt; pmset -g therm
    pmset -g sysload; uptime; df -Pk "$CAMP"; } > "$1" 2>&1
}
# Load wait after the restart: up to 20 minutes for the 1-minute load average below 3.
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
echo "{\"start\": $START, \"deadline\": $DEADLINE, \"cap_hours\": $CAP_HOURS}" > "$OUT/session.json"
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
step() {  # step NAME CMD...: runs CMD unless the cap passed or the session stopped; sets RC.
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

# 1. run_cf5.py: the whole frozen matrix (V1 first, paired blocks, Q, Q-K4, B4).
step cf5 sh -c "cd '$B' && python3 scripts/run_cf5.py --matrix '$B/$Q/v140q-matrix.json' --tools '$CAMP/tools.json' --out '$OUT/cf5'"
[ "$RC" -eq 0 ] || [ "$RC" -eq -1 ] || STOPPED="cf5 exit $RC"
# Audit logs: compress, verify, then remove the originals (never before zstd -t succeeds).
for LOG in "$OUT"/cf5-logs/*.log; do
  [ -f "$LOG" ] || continue
  zstd -q -19 "$LOG" -o "$LOG.zst" && zstd -q -t "$LOG.zst" && rm "$LOG"
done
# 2. The storage runner: D, M2-M4, B, P (descriptive; decisive correctness gates).
step storage sh -c "cd '$B' && python3 scripts/run_v140q_storage.py --server-bin '$T/cand-server/release/knotrel-server' --out '$OUT/storage' --blocks FS,D1,D2,D3,D4,M2,M3,M4,B1,B2,P1,P2 --deadline-epoch $DEADLINE"
[ "$RC" -eq 0 ] || [ "$RC" -eq -1 ] || STOPPED="storage exit $RC"

snapshot "$OUT/host-after.txt"
# pmset log lines start with the local time; keep the Sleep and Wake lines since the start.
pmset -g log 2>/dev/null | awk -v s="$(date -r "$START" '+%Y-%m-%d %H:%M:%S')" '$0 >= s && /[[:space:]](Sleep|Wake)[[:space:]]/' > "$OUT/sleep-log.txt" || true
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

# 3. P2X (amendment A1), after the closing reading, with its own swap counters.
if [ -z "$STOPPED" ] && [ "$(date +%s)" -lt "$DEADLINE" ]; then
  vm_stat > "$OUT/P2X-host-before.txt"
  step P2X sh -c "cd '$B' && python3 scripts/run_v140q_storage.py --server-bin '$T/cand-server/release/knotrel-server' --out '$OUT/P2X' --blocks P2X --deadline-epoch $DEADLINE"
  P2X_RC=$RC
  vm_stat > "$OUT/P2X-host-after.txt"
  python3 - "$OUT" "$P2X_RC" <<'PY' || true
import json, re, sys
d, rc = sys.argv[1], int(sys.argv[2])
def counters(name):
    text = open(f"{d}/{name}").read()
    return {k: int(re.search(rf"^{k}:\s+(\d+)\.", text, re.M).group(1)) for k in ("Swapins", "Swapouts")}
before, after = counters("P2X-host-before.txt"), counters("P2X-host-after.txt")
delta = {k: after[k] - before[k] for k in before}
json.dump({"before": before, "after": after, "delta": delta, "swap_activity": any(delta.values()),
           "exit": rc}, open(f"{d}/P2X-swap.json", "w"), indent=1)
PY
  case "$P2X_RC" in 0|-1) ;; *) STOPPED="P2X exit $P2X_RC" ;; esac
else
  echo "{\"step\": \"P2X\", \"state\": \"NOT_RUN\", \"reason\": \"${STOPPED:-cap}\"}" >> "$OUT/steps.jsonl"
fi
[ -n "$STOPPED" ] && { echo "session stopped: $STOPPED" >&2; exit 2; }
exit "$SWAP"
