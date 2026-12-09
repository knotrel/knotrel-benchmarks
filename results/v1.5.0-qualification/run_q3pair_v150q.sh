#!/bin/sh
# v1.5.0 qualification, paired Q3 window (knotrel#189; pre-registration
# results/v1.5.0-qualification/Q3-PAIRED-PREREGISTRATION.md). v1.4.0 b9f8bb6 against the
# candidate 5a2d7fd at the Q3 load levels, 12 pairs in ABBA order, in one session.
#
# Usage: run_q3pair_v150q.sh CAMP NAME [PAIRS]
#   CAMP  the attempt 3 campaign (v1.5.0-qualification-attempt3-5a2d7fd-b23a852): its targets
#         cand-server (5a2d7fd), ref-server (b9f8bb6) and feeder (knotrel-pg-feeder and the load
#         tool), checked against CAMP/binaries-sha256.txt.
#   NAME  q3pair (the window) or q3pair-smoke (the preparatory one-pair run, PAIRS=1).
#
# Host checks, as run_window_v150q.sh before each window, with two differences: a load average
# still at 3 or above after 20 minutes fails the preflight, and so does a running container.
#   - AC power, 25 GB free, binaries unchanged;
#   - no cargo, rustc, docker build, benchmark collector, knotrel server or feeder process
#     (OUT/preflight-processes.txt), no running container;
#   - 1-minute load average below 3 (waits at most 20 minutes), thermal level Great or OK
#     (waits at most 15 minutes);
#   - vm_stat, vm.swapusage, pmset and uptime before and after (host-before.txt, host-after.txt).
# A preflight failure exits 3 before any measurement. A15 after the window: a swap-out or growth
# of swap used makes it NONCONFORMING (exit 5); swap-ins are recorded and flagged above 1 MB.
# The window's maximum is 60 minutes from its start (window.json); the runner's own cap is
# 2 700 s. Exceeding the maximum exits 7. Docker and PostgreSQL follow run_q.sh: the pinned
# PostgreSQL 18 container exists only during the run, and Docker Desktop is quit afterwards if
# this script started it. Nothing is rerun by this script.
set -eu
CAMP=${1:?usage: run_q3pair_v150q.sh CAMP NAME [PAIRS]}
NAME=${2:?usage: run_q3pair_v150q.sh CAMP NAME [PAIRS]}
PAIRS=${3:-12}
case "$NAME" in q3pair) [ "$PAIRS" = 12 ] || { echo "the window runs 12 pairs" >&2; exit 3; } ;;
  q3pair-smoke) ;; *) echo "NAME must be q3pair or q3pair-smoke" >&2; exit 3 ;; esac
CAMP=${CAMP%/}
SELF_DIR=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$SELF_DIR/../.." && pwd)
FROZEN=$CAMP/src/cand/knotrel-benchmarks/scripts
F=$CAMP/src/cand/knotrel/integrations/postgres-feeder
OUT=$CAMP/$NAME
MAX_S=3600
CAP_S=2700
PGNAME=knotrel-pg-test-18
for D in /usr/local/bin /opt/homebrew/bin /Applications/Docker.app/Contents/Resources/bin "$HOME/.docker/bin"; do
  case ":$PATH:" in *":$D:"*) ;; *) [ -d "$D" ] && PATH="$PATH:$D" ;; esac
done
export PATH
if [ -e "$OUT" ]; then echo "refusing to reuse $OUT" >&2; exit 3; fi
mkdir -p "$OUT/scripts"
fail() { echo "$1" > "$OUT/PREFLIGHT-FAILED.txt"; echo "preflight failed: $1" >&2; exit 3; }
# The scripts as run: the frozen block Q runner and its path helper from the campaign's own
# checkout, and the paired runner from this commit.
cp "$FROZEN/run_v100q_q.py" "$FROZEN/cli_paths.py" "$REPO/scripts/run_v150q_q3pair.py" "$OUT/scripts/"
cp "$0" "$OUT/scripts/"
( cd "$OUT/scripts" && shasum -a 256 ./*.py ./*.sh > SHA256SUMS )
git -C "$REPO" rev-parse HEAD > "$OUT/scripts/commit.txt" 2>/dev/null || true
pmset -g batt | head -1 | grep -q "AC Power" || fail "not on AC power"
( cd "$CAMP" && shasum -a 256 -c binaries-sha256.txt > /dev/null ) || fail "a binary changed since the preparation"
FREE_KB=$(df -Pk "$CAMP" | awk 'NR==2 {print $4}')
[ "$FREE_KB" -ge $((25 * 1024 * 1024)) ] || fail "only $((FREE_KB / 1024 / 1024)) GB free; 25 GB required"
ps -axo pid,ppid,etime,command > "$OUT/preflight-ps.txt"
grep -E '(^|/)(cargo|rustc|cargo-clippy|clippy-driver)( |$)|docker( |-)build|buildkitd|run_cf5\.py|run_p0_aa\.py|run_v1[0-9]0q_|run_q\.sh|contention-probe|cluster-probe|knotrel-server|knotrel-benchmarks |cf5-core|release-cells|knotrel-pg-feeder' "$OUT/preflight-ps.txt" \
  | grep -v -E 'grep -E|run_q3pair_v150q' > "$OUT/preflight-processes.txt" || true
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
TW0=$(date +%s)
while :; do
  LEVEL=$(pmset -g sysload 2>/dev/null | sed -n 's/.*thermal level = *//p' | head -1)
  case "$LEVEL" in Great|OK) break ;; esac
  [ $(( $(date +%s) - TW0 )) -ge 900 ] && fail "thermal level $LEVEL after 15 minutes"
  sleep 15
done
echo "{\"waited_s\": $(( $(date +%s) - TW0 )), \"thermal_level\": \"$LEVEL\"}" > "$OUT/thermal-wait.json"
snapshot "$OUT/host-before.txt"
START=$(date +%s)
echo "{\"name\": \"$NAME\", \"pairs\": $PAIRS, \"start\": $START, \"max_s\": $MAX_S, \"runner_cap_s\": $CAP_S, \"host_restart\": false, \"rule\": \"A15; pre-registration Q3-PAIRED-PREREGISTRATION.md\"}" > "$OUT/window.json"

# Docker and PostgreSQL, as run_q.sh.
LOG=$OUT/q-lifecycle.log
log() { echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) $*" >> "$LOG"; }
vm_running() { pgrep -f 'com.docker.backend|com.docker.virtualization|com.docker.krun|vfkit|krunkit|Docker Desktop.app/Contents/MacOS/Docker Desktop' > /dev/null 2>&1; }
STARTED_DOCKER=0
PG_STARTED=0
cleanup() {
  if [ "$PG_STARTED" = 1 ]; then
    bash "$F/scripts/stop-test-postgres.sh" 18 > /dev/null 2>&1 || true
    if docker ps -a --format '{{.Names}}' 2>/dev/null | grep -qx "$PGNAME"; then log "container $PGNAME still present after stop"
    else log "container $PGNAME removed"; fi
  fi
  if [ "$STARTED_DOCKER" = 1 ]; then
    docker desktop stop > /dev/null 2>&1 || osascript -e 'quit app "Docker"' > /dev/null 2>&1 || true
    for _ in $(seq 1 120); do vm_running || break; sleep 1; done
    if vm_running; then log "Docker Desktop virtual machine still running 120 s after quit"
    else log "Docker Desktop quit, virtual machine gone"; fi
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
  ( cd "$OUT/scripts" && LIFECYCLE_QUALIFICATION_ROOTS="$CAMP" KNOTREL_PG_ADMIN_URL="$URL" \
      caffeinate -ims python3 run_v150q_q3pair.py "$CAMP" "$OUT/Q" --cap-s "$CAP_S" --pairs "$PAIRS" ) \
      > "$OUT/runner.log" 2>&1 || RC=$?
  URL=""
  log "run_v150q_q3pair.py exit $RC"
fi
cleanup
trap - EXIT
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
[ "$RC" = 0 ] || { echo "$NAME: runner exit $RC" >&2; exit 2; }
exit "$SWAP"
