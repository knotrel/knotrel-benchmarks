#!/bin/sh
# v1.6.0 release qualification, windows 1 and 3 (knotrel#190; plan
# results/v1.6.0-qualification/PLAN.md, sections 4 and 6). Window 2 (paired Q3) runs with the
# unchanged v1.5.0 script results/v1.5.0-qualification/run_q3pair_v150q.sh.
#
# Usage: run_window_v160q.sh CAMP 1|3
#   1  V2: run_cf5.py on the frozen matrix v160q-w1-matrix.json (v1.5.0 against the candidate,
#      12 pairs and 2 warm-up pairs per cell). Cap 0.5 h.
#   3  C1b: run_v150q_cluster.py --blocks C1b (unchanged v1.5.0 runner, full profile) on the
#      candidate and on v1.5.0, in the order candidate, v1.5.0, v1.5.0, candidate. Cap 0.75 h.
#
# CAMP is the campaign of prepare_v160q.sh. Its benchmark checkout (CAMP/src/cand/knotrel-benchmarks)
# must be clean and at the freeze commit, whose FREEZE.json names the candidate checked out in
# CAMP/src/cand/knotrel. Host checks, as the v1.5.0 paired Q3 window:
#   - AC power, 25 GB free, binaries unchanged (CAMP/binaries-sha256.txt);
#   - no cargo, rustc, docker build, benchmark collector, knotrel server or feeder process
#     (OUT/preflight-processes.txt), no running container;
#   - 1-minute load average below 3 (waits at most 20 minutes, then fails), thermal level Great
#     or OK before each step (waits at most 15 minutes, then fails);
#   - vm_stat, vm.swapusage, pmset and uptime before and after. A15 after the window: a swap-out
#     or growth of swap used makes it NONCONFORMING (exit 5); swap-ins are recorded.
# A preflight failure exits 3 before any measurement. A step started after the cap is NOT_RUN and
# the window is INCOMPLETE (exit 7). Nothing is rerun by this script.
set -eu
CAMP=${1:?usage: run_window_v160q.sh CAMP 1|3}
WINDOW=${2:?usage: run_window_v160q.sh CAMP 1|3}
CAMP=${CAMP%/}
case "$WINDOW" in 1) CAP_S=1800 ;; 3) CAP_S=2700 ;; *) echo "WINDOW must be 1 or 3" >&2; exit 3 ;; esac
for D in /usr/local/bin /opt/homebrew/bin /Applications/Docker.app/Contents/Resources/bin "$HOME/.docker/bin"; do
  case ":$PATH:" in *":$D:"*) ;; *) [ -d "$D" ] && PATH="$PATH:$D" ;; esac
done
export PATH
B=$CAMP/src/cand/knotrel-benchmarks
K=$CAMP/src/cand/knotrel
T=$CAMP/targets
Q=results/v1.6.0-qualification
OUT=$CAMP/w$WINDOW
if [ -e "$OUT" ]; then echo "refusing to reuse $OUT" >&2; exit 3; fi
mkdir -p "$OUT/scripts"
fail() { echo "$1" > "$OUT/PREFLIGHT-FAILED.txt"; echo "preflight failed: $1" >&2; exit 3; }
cp "$0" "$OUT/scripts/"
git -C "$B" rev-parse HEAD > "$OUT/scripts/benchmarks-commit.txt"
[ -z "$(git -C "$B" status --porcelain)" ] || fail "the benchmark checkout is dirty"
[ -f "$B/$Q/FREEZE.json" ] || fail "the benchmark checkout has no $Q/FREEZE.json"
python3 - "$B/$Q/FREEZE.json" "$(git -C "$K" rev-parse HEAD)" "$B/$Q/v160q-w1-matrix.json" <<'PY' || fail "the freeze record does not match the campaign"
import hashlib, json, sys
freeze, cand, matrix = json.load(open(sys.argv[1])), sys.argv[2], sys.argv[3]
assert freeze["candidate"] == cand, f"freeze candidate {freeze['candidate']} is not {cand}"
assert freeze["matrix_sha256"] == hashlib.sha256(open(matrix, "rb").read()).hexdigest()
PY
pmset -g batt | head -1 | grep -q "AC Power" || fail "not on AC power"
( cd "$CAMP" && shasum -a 256 -c binaries-sha256.txt > /dev/null ) || fail "a binary changed since the preparation"
FREE_KB=$(df -Pk "$CAMP" | awk 'NR==2 {print $4}')
[ "$FREE_KB" -ge $((25 * 1024 * 1024)) ] || fail "only $((FREE_KB / 1024 / 1024)) GB free; 25 GB required"
ps -axo pid,ppid,etime,command > "$OUT/preflight-ps.txt"
grep -E '(^|/)(cargo|rustc|cargo-clippy|clippy-driver)( |$)|docker( |-)build|buildkitd|run_cf5\.py|run_p0_aa\.py|run_v1[0-9]0q_|run_q\.sh|contention-probe|cluster-probe|knotrel-server|knotrel-benchmarks |cf5-core|release-cells|knotrel-pg-feeder' "$OUT/preflight-ps.txt" \
  | grep -v -E 'grep -E|run_window_v160q' > "$OUT/preflight-processes.txt" || true
[ ! -s "$OUT/preflight-processes.txt" ] || fail "other build, benchmark or server processes are running (preflight-processes.txt)"
if docker ps --format '{{.Names}}' 2>/dev/null | grep -q .; then
  docker ps --format '{{.Names}} {{.Image}} {{.Status}}' > "$OUT/preflight-containers.txt" 2>&1
  fail "containers are running (preflight-containers.txt)"
fi
snapshot() {
  { date -u +%Y-%m-%dT%H:%M:%SZ; vm_stat; sysctl vm.swapusage; pmset -g batt; pmset -g therm
    pmset -g sysload; uptime; df -Pk "$CAMP"; } > "$1" 2>&1
}
W0=$(date +%s)
while :; do
  LOAD=$(sysctl -n vm.loadavg | awk '{print $2}')
  python3 -c "import sys; sys.exit(0 if float(sys.argv[1]) < 3 else 1)" "$LOAD" && break
  if [ $(( $(date +%s) - W0 )) -ge 1200 ]; then
    echo "{\"waited_s\": $(( $(date +%s) - W0 )), \"load_1m\": $LOAD}" > "$OUT/load-wait.json"
    fail "1-minute load average $LOAD after 20 minutes"
  fi
  sleep 15
done
echo "{\"waited_s\": $(( $(date +%s) - W0 )), \"load_1m_at_start\": $LOAD}" > "$OUT/load-wait.json"
snapshot "$OUT/host-before.txt"
START=$(date +%s)
DEADLINE=$((START + CAP_S))
echo "{\"window\": $WINDOW, \"start\": $START, \"deadline\": $DEADLINE, \"cap_s\": $CAP_S, \"host_restart\": false, \"rule\": \"A15; PLAN.md section 6\"}" > "$OUT/window.json"
STOPPED=""
INCOMPLETE=""
step() {  # step NAME CMD...: runs CMD unless the cap passed or the window stopped.
  NAME=$1; shift
  if [ -n "$STOPPED" ]; then
    echo "{\"step\": \"$NAME\", \"state\": \"NOT_RUN\", \"reason\": \"$STOPPED\"}" >> "$OUT/steps.jsonl"; return 0
  fi
  TW0=$(date +%s); LEVEL=""
  while :; do
    LEVEL=$(pmset -g sysload 2>/dev/null | sed -n 's/.*thermal level = *//p' | head -1)
    case "$LEVEL" in Great|OK) break ;; esac
    if [ $(( $(date +%s) - TW0 )) -ge 900 ]; then STOPPED="thermal level $LEVEL before $NAME"; break; fi
    sleep 15
  done
  echo "{\"step\": \"$NAME\", \"waited_s\": $(( $(date +%s) - TW0 )), \"thermal_level\": \"$LEVEL\"}" >> "$OUT/thermal-waits.jsonl"
  NOW=$(date +%s)
  if [ -n "$STOPPED" ] || [ "$NOW" -ge "$DEADLINE" ]; then
    [ -z "$STOPPED" ] && INCOMPLETE="cap reached before $NAME"
    echo "{\"step\": \"$NAME\", \"state\": \"NOT_RUN\", \"reason\": \"${STOPPED:-cap}\"}" >> "$OUT/steps.jsonl"; return 0
  fi
  RC=0
  caffeinate -ims "$@" > "$OUT/$NAME.log" 2>&1 || RC=$?
  echo "{\"step\": \"$NAME\", \"start\": $NOW, \"end\": $(date +%s), \"exit\": $RC}" >> "$OUT/steps.jsonl"
  [ "$RC" = 0 ] || STOPPED="$NAME exit $RC"
}
case "$WINDOW" in
  1) step cf5 sh -c "cd '$B' && LIFECYCLE_QUALIFICATION_ROOTS='$CAMP' CONTENTION_PROBE_LOG_DIR='$OUT/cf5-logs' python3 scripts/run_cf5.py --matrix '$B/$Q/v160q-w1-matrix.json' --tools '$CAMP/tools.json' --out '$OUT/cf5'" ;;
  3) for RUN in 1-candidate:cand-server 2-v1.5.0:ref-server 3-v1.5.0:ref-server 4-candidate:cand-server; do
       NAME=c1b-${RUN%%:*}; SRV=${RUN#*:}
       step "$NAME" sh -c "cd '$B' && LIFECYCLE_QUALIFICATION_ROOTS='$CAMP' python3 scripts/run_v150q_cluster.py --knotrel-dir '$K' --server-bin '$T/$SRV/release/knotrel-server' --cluster-probe-bin '$T/cluster-probe/release/cluster-probe' --contention-bin '$T/contention/release/contention-probe' --out '$OUT/$NAME' --blocks C1b --deadline-epoch $DEADLINE"
     done ;;
esac
snapshot "$OUT/host-after.txt"
SWAP=0
python3 - "$OUT" "$START" "$STOPPED" "$INCOMPLETE" <<'PY' || SWAP=$?
import json, re, sys, time
d, start, stopped, incomplete = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4]
def counters(name):
    text = open(f"{d}/{name}").read()
    out = {k: int(re.search(rf"^{k}:\s+(\d+)\.", text, re.M).group(1)) for k in ("Swapins", "Swapouts")}
    used = re.search(r"used = *([0-9.]+)M", text)
    out["swap_used_mb"] = float(used.group(1)) if used else None
    return out
before, after = counters("host-before.txt"), counters("host-after.txt")
delta = {k: after[k] - before[k] for k in ("Swapins", "Swapouts")}
page = int(re.search(r"page size of (\d+) bytes", open(f"{d}/host-before.txt").read()).group(1))
growth = (after["swap_used_mb"] or 0) - (before["swap_used_mb"] or 0)
nonconforming = delta["Swapouts"] > 0 or growth > 0
record = {"before": before, "after": after, "delta": delta, "page_bytes": page,
          "swapin_bytes": delta["Swapins"] * page, "swap_used_growth_mb": growth,
          "swapins_over_1mb": delta["Swapins"] * page > 1024 * 1024,
          "rule": "A15: 0 swap-outs and no growth of swap used", "nonconforming": nonconforming,
          "window_seconds": int(time.time()) - start, "stopped": stopped or None,
          "incomplete": incomplete or None}
json.dump(record, open(f"{d}/swap-activity.json", "w"), indent=1)
print(json.dumps(record))
sys.exit(5 if nonconforming else 0)
PY
[ -n "$STOPPED" ] && { echo "window $WINDOW stopped: $STOPPED" >&2; exit 2; }
[ -n "$INCOMPLETE" ] && { echo "window $WINDOW incomplete: $INCOMPLETE" >&2; exit 7; }
exit "$SWAP"
