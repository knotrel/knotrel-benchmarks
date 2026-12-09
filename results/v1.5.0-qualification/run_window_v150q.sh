#!/bin/sh
# Runs one window of the v1.5.0 release qualification (knotrel#189; plan
# results/v1.5.0-qualification/PLAN.md, sections 4, 5, 6.2 and 8) on a campaign prepared by
# prepare_v150q.sh, and records the host conformance data around it. Orchestration only: every
# collector is the frozen one, with the arguments declared here and in prepare_v150q.sh.
#
# Usage: run_window_v150q.sh CAMP WINDOW      (WINDOW: 1, 2 or 3)
#
# Steps per window (one cap per window, measured from its start; plan section 8, D6):
#   1  cf5       run_cf5.py on v150q-w1-matrix.json: V1 (delegated, first), V2, G, M1F.
#   2  cf5       run_cf5.py on v150q-w2-matrix.json: Q (delegated; run_q.sh starts and removes
#                PostgreSQL in Docker; exit 4 rerun once, 1 INCOMPLETE by Q's cap, 6 TOOL_ERROR).
#      storage   run_v150q_storage.py: D-reg, D3-gate, D-reclaim, B-gate, P1-gate.
#   3  etcd1     knotrel's start-test-etcd.sh into CAMP/etcd1 (one member, port 2379).
#      cf5       run_cf5.py on v150q-w3-matrix.json: C1a (the tool contention_cluster uses
#                CAMP/etcd1).
#      cluster   run_v150q_cluster.py: C1b, C1c, C2, C4 (it starts and removes its own etcd:
#                one member for C1b-C2, three members for C4, tools/etcd-cluster.sh).
#      storage   run_v150q_storage.py: C3 (its cluster-mode step on a fresh one-member etcd).
# No step starts after the window's deadline; a step incomplete at the cap is INCOMPLETE and
# nothing grows to finish it. A non-zero exit of a step stops the window (exit 2): a correctness
# gate (3), an infrastructure failure (1) or a host refusal (4). The caller then stops and
# reports; nothing is extended (maintainer instruction, 2026-12-08).
#
# Host conformance (deviation from plan section 5, decided by the maintainer on 2026-12-08:
# the host cannot be restarted, because a restart would end the Claude sessions running the
# campaign). Instead, before each window:
#   - no other cargo, rustc, docker build, benchmark collector or knotrel-server process may
#     run (CAMP/wN/preflight-processes.txt; exit 3 otherwise);
#   - vm_stat, vm.swapusage, pmset and uptime are recorded (host-before.txt); swap already in
#     use is recorded, not refused;
#   - the window waits up to 20 minutes for the 1-minute load average to fall below 3.
# After the window: the same readings (host-after.txt). A swap-out, or growth of swap used,
# during the window makes it NONCONFORMING (exit 5; swap-activity.json). Swap-ins are recorded
# with their size and flagged above 1 MB (amendment A15, replacing A2's zero swap-ins).
# Thermal wait before each step: pmset -g sysload polled every 15 s until thermal level Great or
# OK, for at most 15 minutes (thermal-waits.jsonl); counted against the cap. Every step runs
# under caffeinate -ims.
set -eu
CAMP=${1:?usage: run_window_v150q.sh CAMP WINDOW}
WINDOW=${2:?usage: run_window_v150q.sh CAMP WINDOW}
case "$WINDOW" in 1|2|3) ;; *) echo "WINDOW must be 1, 2 or 3" >&2; exit 3 ;; esac
CAMP=${CAMP%/}
B=$CAMP/src/cand/knotrel-benchmarks
K=$CAMP/src/cand/knotrel
T=$CAMP/targets
OUT=$CAMP/w$WINDOW
Q=results/v1.5.0-qualification
CAND_BIN=$T/cand-server/release/knotrel-server
REF_BIN=$T/ref-server/release/knotrel-server
if [ -e "$OUT" ]; then echo "refusing to reuse $OUT" >&2; exit 3; fi
[ -f "$CAMP/tools.json" ] || { echo "not a prepared campaign: $CAMP" >&2; exit 3; }
[ ! -e "$CAMP/logs/PREPARE-FAILED.txt" ] || { echo "preparation failed: $CAMP/logs/PREPARE-FAILED.txt" >&2; exit 3; }
pmset -g batt | head -1 | grep -q "AC Power" || { echo "not on AC power" >&2; exit 3; }
( cd "$CAMP" && shasum -a 256 -c binaries-sha256.txt > /dev/null ) || { echo "a binary changed since the preparation" >&2; exit 3; }
CAP_HOURS=$(python3 -c "import json, sys; print(json.load(open(sys.argv[1]))['windows'][sys.argv[2]]['cap_hours'])" "$B/$Q/FREEZE.json" "$WINDOW")
FREE_KB=$(df -Pk "$CAMP" | awk 'NR==2 {print $4}')
[ "$FREE_KB" -ge $((25 * 1024 * 1024)) ] || { echo "only $((FREE_KB / 1024 / 1024)) GB free; 25 GB required (plan section 5)" >&2; exit 3; }
mkdir -p "$OUT" "$OUT/cf5-logs"
# Preflight: no other build, benchmark or server process (the deviation above).
ps -axo pid,ppid,etime,command > "$OUT/preflight-ps.txt"
grep -E '(^|/)(cargo|rustc|cargo-clippy|clippy-driver)( |$)|docker( |-)build|buildkitd|run_cf5\.py|run_p0_aa\.py|run_v1[0-9]0q_|run_q\.sh|contention-probe|cluster-probe|knotrel-server|knotrel-benchmarks |cf5-core|release-cells|knotrel-pg-feeder' "$OUT/preflight-ps.txt" \
  | grep -v -E 'grep -E|run_window_v150q' > "$OUT/preflight-processes.txt" || true
if [ -s "$OUT/preflight-processes.txt" ]; then
  echo "other build, benchmark or server processes are running (see $OUT/preflight-processes.txt)" >&2; exit 3
fi
if docker ps --format '{{.Names}}' 2>/dev/null | grep -q .; then
  docker ps --format '{{.Names}} {{.Image}} {{.Status}}' > "$OUT/preflight-containers.txt" 2>&1
  echo "containers are running (see $OUT/preflight-containers.txt)" >&2; exit 3
fi
LIFECYCLE_QUALIFICATION_ROOTS="$CAMP"
CONTENTION_PROBE_LOG_DIR="$OUT/cf5-logs"
export LIFECYCLE_QUALIFICATION_ROOTS CONTENTION_PROBE_LOG_DIR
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
echo "{\"window\": $WINDOW, \"start\": $START, \"deadline\": $DEADLINE, \"cap_hours\": $CAP_HOURS, \"host_restart\": false, \"deviation\": \"no host restart (maintainer, 2026-12-08); preflight process check, zero swap growth required\"}" > "$OUT/window.json"
STOPPED=""
thermal_wait() {
  TW0=$(date +%s); LEVEL=""
  while :; do
    LEVEL=$(pmset -g sysload 2>/dev/null | sed -n 's/.*thermal level = *//p' | head -1)
    case "$LEVEL" in Great|OK) break ;; esac
    [ $(( $(date +%s) - TW0 )) -ge 900 ] && break
    [ "$(date +%s)" -ge "$DEADLINE" ] && break
    sleep 15
  done
  echo "{\"step\": \"$1\", \"waited_s\": $(( $(date +%s) - TW0 )), \"thermal_level\": \"$LEVEL\"}" >> "$OUT/thermal-waits.jsonl"
}
step() {  # step NAME CMD...: runs CMD unless the cap passed or the window stopped; sets RC.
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
  case "$RC" in 0|-1) ;; *) STOPPED="$NAME exit $RC" ;; esac
}
# run_cf5.py checks one frozen matrix; FREEZE.json freezes one per window. The window's own
# freeze record and tool map are derived into OUT (amendment A14; scripts/v150q_window_freeze.py,
# copied with this script into CAMP/scripts).
python3 "$CAMP/scripts/v150q_window_freeze.py" "$B/$Q/FREEZE.json" "$B/$Q/v150q-w$WINDOW-matrix.json" \
  "$WINDOW" "$CAMP/tools.json" "$OUT" || exit 3
cf5() { step cf5 sh -c "cd '$B' && python3 scripts/run_cf5.py --matrix '$B/$Q/v150q-w$WINDOW-matrix.json' --tools '$OUT/tools.json' --out '$OUT/cf5'"; }
etcd_up() { step "$1" sh -c "rm -rf '$CAMP/etcd1' && bash '$K/scripts/start-test-etcd.sh' '$CAMP/etcd1'"; }
etcd_down() { docker rm -f knotrel-test-etcd > /dev/null 2>&1 || true; }
trap 'etcd_down' EXIT

case "$WINDOW" in
  1) cf5 ;;
  2) cf5
     step storage sh -c "cd '$B' && python3 scripts/run_v150q_storage.py --server-bin '$CAND_BIN' --ref-server-bin '$REF_BIN' --out '$OUT/storage' --blocks D-reg,D3-gate,D-reclaim,B-gate,P1-gate --deadline-epoch $DEADLINE" ;;
  3) etcd_up etcd1
     cf5
     etcd_down
     step cluster sh -c "cd '$B' && python3 scripts/run_v150q_cluster.py --knotrel-dir '$CAMP/src/cand/knotrel' --server-bin '$CAND_BIN' --cluster-probe-bin '$T/cluster-probe/release/cluster-probe' --contention-bin '$T/contention/release/contention-probe' --out '$OUT/cluster' --blocks C1b,C1c,C2,C4 --deadline-epoch $DEADLINE"
     etcd_up etcd1-c3
     step storage sh -c "cd '$B' && python3 scripts/run_v150q_storage.py --server-bin '$CAND_BIN' --ref-server-bin '$REF_BIN' --out '$OUT/storage' --blocks C3 --c3-skip-empty-over-limit --etcd-wipe --etcd 'https://127.0.0.1:2379,$CAMP/etcd1/ca.pem,$CAMP/etcd1/client.pem,$CAMP/etcd1/client-key.pem' --deadline-epoch $DEADLINE"
     etcd_down ;;
esac

snapshot "$OUT/host-after.txt"
pmset -g log 2>/dev/null | awk -v s="$(date -r "$START" '+%Y-%m-%d %H:%M:%S')" '$0 >= s && /[[:space:]](Sleep|Wake)[[:space:]]/' > "$OUT/sleep-log.txt" || true
SWAP=0
python3 - "$OUT" "$START" "$STOPPED" <<'PY' || SWAP=$?
import json, re, sys, time
d, start, stopped = sys.argv[1], int(sys.argv[2]), sys.argv[3]
def counters(name):
    text = open(f"{d}/{name}").read()
    out = {k: int(re.search(rf"^{k}:\s+(\d+)\.", text, re.M).group(1)) for k in ("Swapins", "Swapouts")}
    used = re.search(r"used = *([0-9.]+)M", text)
    out["swap_used_mb"] = float(used.group(1)) if used else None
    return out
before, after = counters("host-before.txt"), counters("host-after.txt")
delta = {k: after[k] - before[k] for k in ("Swapins", "Swapouts")}
page = int(re.search(r"page size of (\d+) bytes", open(f"{d}/host-before.txt").read()).group(1))
used_growth = (after["swap_used_mb"] or 0) - (before["swap_used_mb"] or 0)
# Amendment A15: conforming with 0 swap-outs and no growth of swap used; swap-ins (pages
# swapped out before the window and read back) are recorded, and flagged above 1 MB.
nonconforming = delta["Swapouts"] > 0 or used_growth > 0
swapin_bytes = delta["Swapins"] * page
record = {"before": before, "after": after, "delta": delta, "page_bytes": page,
          "swapin_bytes": swapin_bytes, "swap_used_growth_mb": used_growth,
          "swapins_over_1mb": swapin_bytes > 1024 * 1024,
          "rule": "A15: 0 swap-outs and no growth of swap used",
          "swap_activity": any(delta.values()), "nonconforming": nonconforming,
          "window_seconds": int(time.time()) - start, "stopped": stopped or None}
json.dump(record, open(f"{d}/swap-activity.json", "w"), indent=1)
print(json.dumps(record))
sys.exit(5 if nonconforming else 0)
PY
[ -n "$STOPPED" ] && { echo "window $WINDOW stopped: $STOPPED" >&2; exit 2; }
exit "$SWAP"
