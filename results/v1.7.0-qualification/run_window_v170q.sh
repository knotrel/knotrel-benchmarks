#!/bin/sh
# v1.7.0 release qualification, one window (knotrel#191; plan
# results/v1.7.0-qualification/PLAN.md, sections 4 and 6).
#
# Usage: run_window_v170q.sh CAMP NAME [CANDIDATE_FEEDER]
#   NAME  F-smoke  block F, first round only (excluded from the analysis)   max 15 min
#         F        block F, 12 rounds                                       max 120 min (runner 115)
#         F2       block F again, 12 rounds (amendment A1)                  max 120 min (runner 115)
#         F3       block F again, 12 rounds (amendment A2)                  max 120 min (runner 115)
#         Q5       block Q5, 6 rounds                                       max 75 min (runner 70)
#         Q3P-smoke  Q3P, one pair (excluded)                                max 15 min
#         Q3P      Q3P, 12 pairs in ABBA order                              max 60 min (runner 45)
#   CANDIDATE_FEEDER  a or ab: the candidate's feeder in Q3P (required for Q3P and Q3P-smoke)
#
# CAMP is the campaign of prepare_v170q.sh. Its benchmark checkout (CAMP/src/cand/knotrel-benchmarks)
# must be clean and at the freeze commit, whose FREEZE.json names the candidate and B's head
# checked out in CAMP/src/cand/knotrel and CAMP/src/ab/knotrel. Host checks before the window,
# as the v1.6.0 windows, plus memory:
#   - AC power, 25 GB free, binaries unchanged (CAMP/binaries-sha256.txt);
#   - no cargo, rustc, docker build, benchmark collector, knotrel server or feeder process
#     (OUT/preflight-processes.txt), no running container;
#   - 1-minute load average below 3 (waits at most 20 minutes), thermal level Great or OK
#     (waits at most 15 minutes);
#   - system-wide free memory of at least 50 % (memory_pressure; waits at most 15 minutes), to
#     avoid the swap-outs that make a window nonconforming;
#   - vm_stat, vm.swapusage, memory_pressure, pmset and uptime before and after. A15 after the
#     window: a swap-out or growth of swap used makes it NONCONFORMING (exit 5).
# A preflight failure exits 3 before any measurement. Exceeding the window's maximum exits 7.
# Docker and PostgreSQL follow run_q.sh: the pinned PostgreSQL 18 container exists only during
# the run. Nothing is rerun by this script.
#
# Amendment A1 (2026-12-14, before F2): Docker Desktop must not be running at the preflight
# (the window starts a fresh virtual machine and quits it afterwards), and
# monitor_v170q_memory.py samples memory during the window (OUT/memory.jsonl). Its stop file
# (OUT/STOP-NONCONFORMING.json) is written at the first swap-out: the runner then runs no
# further step, the window is STOPPED_NONCONFORMING and exits 6, and the collected data are kept.
#
# Amendment A2 (2026-12-14, before F3): F3 also requires no swap in use at the preflight.
set -eu
CAMP=${1:?usage: run_window_v170q.sh CAMP NAME [CANDIDATE_FEEDER]}
NAME=${2:?usage: run_window_v170q.sh CAMP NAME [CANDIDATE_FEEDER]}
CFEED=${3:-}
CAMP=${CAMP%/}
case "$NAME" in
  F-smoke) MAX_S=900; CAP_S=800 ;; F|F2|F3) MAX_S=7200; CAP_S=6900 ;; Q5) MAX_S=4500; CAP_S=4200 ;;
  Q3P-smoke) MAX_S=900; CAP_S=800 ;; Q3P) MAX_S=3600; CAP_S=2700 ;;
  *) echo "NAME must be F-smoke, F, F2, F3, Q5, Q3P-smoke or Q3P" >&2; exit 3 ;;
esac
case "$NAME" in Q3P*) case "$CFEED" in a|ab) ;; *) echo "Q3P needs CANDIDATE_FEEDER a or ab" >&2; exit 3 ;; esac ;; esac
for D in /usr/local/bin /opt/homebrew/bin /Applications/Docker.app/Contents/Resources/bin "$HOME/.docker/bin"; do
  case ":$PATH:" in *":$D:"*) ;; *) [ -d "$D" ] && PATH="$PATH:$D" ;; esac
done
export PATH
B=$CAMP/src/cand/knotrel-benchmarks
K=$CAMP/src/cand/knotrel
F=$K/integrations/postgres-feeder
Q=results/v1.7.0-qualification
OUT=$CAMP/$NAME
PGNAME=knotrel-pg-test-18
if [ -e "$OUT" ]; then echo "refusing to reuse $OUT" >&2; exit 3; fi
mkdir -p "$OUT/scripts"
fail() { echo "$1" > "$OUT/PREFLIGHT-FAILED.txt"; echo "preflight failed: $1" >&2; exit 3; }
cp "$0" "$B/scripts/run_v100q_q.py" "$B/scripts/cli_paths.py" "$B/scripts/run_v150q_q3pair.py" \
   "$B/scripts/run_v170q_feeders.py" "$B/scripts/run_v170q_q3pair.py" "$B/scripts/monitor_v170q_memory.py" "$OUT/scripts/"
( cd "$OUT/scripts" && shasum -a 256 ./*.py ./*.sh > SHA256SUMS )
git -C "$B" rev-parse HEAD > "$OUT/scripts/benchmarks-commit.txt"
[ -z "$(git -C "$B" status --porcelain)" ] || fail "the benchmark checkout is dirty"
[ -f "$B/$Q/FREEZE.json" ] || fail "the benchmark checkout has no $Q/FREEZE.json"
python3 - "$B/$Q/FREEZE.json" "$(git -C "$K" rev-parse HEAD)" "$(git -C "$CAMP/src/ab/knotrel" rev-parse HEAD)" <<'PY' || fail "the freeze record does not match the campaign"
import json, sys
freeze, cand, ab = json.load(open(sys.argv[1])), sys.argv[2], sys.argv[3]
assert freeze["candidate"] == cand, f"freeze candidate {freeze['candidate']} is not {cand}"
assert freeze["b_head"] == ab, f"freeze B head {freeze['b_head']} is not {ab}"
PY
pmset -g batt | head -1 | grep -q "AC Power" || fail "not on AC power"
( cd "$CAMP" && shasum -a 256 -c binaries-sha256.txt > /dev/null ) || fail "a binary changed since the preparation"
FREE_KB=$(df -Pk "$CAMP" | awk 'NR==2 {print $4}')
[ "$FREE_KB" -ge $((25 * 1024 * 1024)) ] || fail "only $((FREE_KB / 1024 / 1024)) GB free; 25 GB required"
ps -axo pid,ppid,etime,command > "$OUT/preflight-ps.txt"
grep -E '(^|/)(cargo|rustc|cargo-clippy|clippy-driver)( |$)|docker( |-)build|buildkitd|run_cf5\.py|run_p0_aa\.py|run_v1[0-9]0q_|run_q\.sh|contention-probe|cluster-probe|knotrel-server|knotrel-benchmarks |cf5-core|release-cells|knotrel-pg-feeder' "$OUT/preflight-ps.txt" \
  | grep -v -E 'grep -E|run_window_v170q' > "$OUT/preflight-processes.txt" || true
[ ! -s "$OUT/preflight-processes.txt" ] || fail "other build, benchmark or server processes are running (preflight-processes.txt)"
if docker info > /dev/null 2>&1; then
  fail "Docker Desktop is running; A1 requires a fresh virtual machine for each window (quit it first)"
fi
if docker ps --format '{{.Names}}' 2>/dev/null | grep -q .; then
  docker ps --format '{{.Names}} {{.Image}} {{.Status}}' > "$OUT/preflight-containers.txt" 2>&1
  fail "containers are running (preflight-containers.txt)"
fi
snapshot() {
  { date -u +%Y-%m-%dT%H:%M:%SZ; vm_stat; sysctl vm.swapusage; memory_pressure -Q; pmset -g batt; pmset -g therm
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
TW0=$(date +%s)
while :; do
  LEVEL=$(pmset -g sysload 2>/dev/null | sed -n 's/.*thermal level = *//p' | head -1)
  case "$LEVEL" in Great|OK) break ;; esac
  [ $(( $(date +%s) - TW0 )) -ge 900 ] && fail "thermal level $LEVEL after 15 minutes"
  sleep 15
done
echo "{\"waited_s\": $(( $(date +%s) - TW0 )), \"thermal_level\": \"$LEVEL\"}" > "$OUT/thermal-wait.json"
MW0=$(date +%s)
while :; do
  MEMFREE=$(memory_pressure -Q 2>/dev/null | sed -n 's/.*free percentage: *\([0-9]*\)%.*/\1/p' | head -1)
  [ -n "$MEMFREE" ] && [ "$MEMFREE" -ge 50 ] && break
  if [ $(( $(date +%s) - MW0 )) -ge 900 ]; then
    echo "{\"waited_s\": $(( $(date +%s) - MW0 )), \"memory_free_percent\": \"$MEMFREE\"}" > "$OUT/memory-wait.json"
    fail "system-wide free memory ${MEMFREE}% after 15 minutes; 50 % required"
  fi
  sleep 15
done
echo "{\"waited_s\": $(( $(date +%s) - MW0 )), \"memory_free_percent_at_start\": $MEMFREE}" > "$OUT/memory-wait.json"
# Amendment A2: F3 starts with no swap in use (after a reboot), so that macOS cannot consolidate
# leftover swap during the window (the cause of F2's swap-outs).
SWAPUSED=$(sysctl -n vm.swapusage | sed -n 's/.*used = *\([0-9.]*\)M.*/\1/p')
echo "{\"swap_used_mb_at_start\": \"$SWAPUSED\"}" > "$OUT/swap-start.json"
if [ "$NAME" = F3 ] && [ "$SWAPUSED" != "0.00" ]; then
  fail "swap in use ${SWAPUSED} MB; A2 requires none at the start of F3 (reboot the host first)"
fi
snapshot "$OUT/host-before.txt"
LIFECYCLE_QUALIFICATION_ROOTS="$CAMP" python3 "$OUT/scripts/monitor_v170q_memory.py" "$OUT" --stop-file "$OUT/STOP-NONCONFORMING.json" > "$OUT/monitor.log" 2>&1 &
MONITOR=$!
START=$(date +%s)
echo "{\"name\": \"$NAME\", \"candidate_feeder\": \"$CFEED\", \"start\": $START, \"max_s\": $MAX_S, \"runner_cap_s\": $CAP_S, \"host_restart\": false, \"rule\": \"A15; PLAN.md section 6\"}" > "$OUT/window.json"

LOG=$OUT/q-lifecycle.log
log() { echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) $*" >> "$LOG"; }
vm_running() { pgrep -f 'com.docker.backend|com.docker.virtualization|com.docker.krun|vfkit|krunkit|Docker Desktop.app/Contents/MacOS/Docker Desktop' > /dev/null 2>&1; }
STARTED_DOCKER=0
PG_STARTED=0
cleanup() {
  [ -n "${MONITOR:-}" ] && kill "$MONITOR" 2> /dev/null || true
  if [ "$PG_STARTED" = 1 ]; then
    bash "$F/scripts/stop-test-postgres.sh" 18 > /dev/null 2>&1 || true
    if docker ps -a --format '{{.Names}}' 2>/dev/null | grep -qx "$PGNAME"; then log "container $PGNAME still present after stop"
    else log "container $PGNAME removed"; fi
    PG_STARTED=0
  fi
  if [ "$STARTED_DOCKER" = 1 ]; then
    docker desktop stop > /dev/null 2>&1 || osascript -e 'quit app "Docker"' > /dev/null 2>&1 || true
    for _ in $(seq 1 120); do vm_running || break; sleep 1; done
    if vm_running; then log "Docker Desktop virtual machine still running 120 s after quit"
    else log "Docker Desktop quit, virtual machine gone"; fi
    STARTED_DOCKER=0
  fi
}
trap cleanup EXIT
trap 'exit 130' INT TERM
RC=0
if docker info > /dev/null 2>&1; then log "Docker daemon already running (left running afterwards)"
else
  log "starting Docker Desktop"; STARTED_DOCKER=1
  docker desktop start > /dev/null 2>&1 || open -a Docker
  for _ in $(seq 1 180); do docker info > /dev/null 2>&1 && break; sleep 1; done
  docker info > /dev/null 2>&1 || { log "infrastructure: Docker daemon not available"; RC=4; }
fi
if [ "$RC" = 0 ]; then
  PG_STARTED=1
  PGRC=0
  PGOUT=$(bash "$F/scripts/start-test-postgres.sh" 18 2> "$OUT/postgres-start.stderr") || PGRC=$?
  URL=$(printf '%s\n' "$PGOUT" | tail -1)
  case "$PGRC:$URL" in 0:postgres://*) ;; *) log "infrastructure: PostgreSQL not available (exit $PGRC)"; RC=4 ;; esac
fi
if [ "$RC" = 0 ]; then
  log "PostgreSQL ready"
  case "$NAME" in
    F-smoke) SET="run_v170q_feeders.py $CAMP $OUT/Q --block F --freeze $B/$Q/FREEZE.json --rounds 1 --cap-s $CAP_S" ;;
    F|F2|F3) SET="run_v170q_feeders.py $CAMP $OUT/Q --block F --freeze $B/$Q/FREEZE.json --cap-s $CAP_S" ;;
    Q5) SET="run_v170q_feeders.py $CAMP $OUT/Q --block Q5 --freeze $B/$Q/FREEZE.json --cap-s $CAP_S" ;;
    Q3P-smoke) SET="run_v170q_q3pair.py $CAMP $OUT/Q --candidate-feeder $CFEED --pairs 1 --cap-s $CAP_S" ;;
    Q3P) SET="run_v170q_q3pair.py $CAMP $OUT/Q --candidate-feeder $CFEED --cap-s $CAP_S" ;;
  esac
  # shellcheck disable=SC2086
  ( cd "$OUT/scripts" && LIFECYCLE_QUALIFICATION_ROOTS="$CAMP" KNOTREL_PG_ADMIN_URL="$URL" \
      V170Q_STOP_FILE="$OUT/STOP-NONCONFORMING.json" caffeinate -ims python3 $SET ) > "$OUT/runner.log" 2>&1 || RC=$?
  URL=""
  log "runner exit $RC"
fi
cleanup
trap - EXIT
kill "$MONITOR" 2> /dev/null || true
snapshot "$OUT/host-after.txt"
END=$(date +%s)
SWAP=0
python3 - "$OUT" "$START" "$END" "$MAX_S" "$RC" <<'PY' || SWAP=$?
import json, re, sys
d, start, end, max_s, rc = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
def counters(name):
    text = open(f"{d}/{name}").read()
    out = {k: int(re.search(rf"^{k}:\s+(\d+)\.", text, re.M).group(1)) for k in ("Swapins", "Swapouts")}
    used = re.search(r"used = *([0-9.]+)M", text)
    out["swap_used_mb"] = float(used.group(1)) if used else None
    free = re.search(r"free percentage: *(\d+)%", text)
    out["memory_free_percent"] = int(free.group(1)) if free else None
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
          "window_seconds": end - start, "over_max": end - start > max_s, "runner_exit": rc}
json.dump(record, open(f"{d}/swap-activity.json", "w"), indent=1)
print(json.dumps(record))
sys.exit(7 if end - start > max_s else 5 if nonconforming else 0)
PY
[ -f "$OUT/STOP-NONCONFORMING.json" ] && { echo "$NAME: stopped, definitively NONCONFORMING (A1)" >&2; exit 6; }
[ "$RC" = 0 ] || { echo "$NAME: runner exit $RC" >&2; exit 2; }
exit "$SWAP"
