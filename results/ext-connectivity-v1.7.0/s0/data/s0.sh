#!/bin/bash
# S0 tranche of #15 (non-formal): datasets, traces, pristine data, D7, dispatcher, rate calibration.
set -u
export LIFECYCLE_QUALIFICATION_ROOTS=/Users/rt/workspace/knotrel/evidence
R=<benchmarks worktree>
C=/Users/rt/workspace/knotrel/evidence/ext-connectivity-v1.7.0/s0-2026-12-19
X=$R/target/release/xcomp
PY="python3"
cd $R
mkdir -p $C/datasets $C/traces $C/calibration $C/logs
log(){ echo "$(date +%H:%M:%S) $*" | tee -a $C/logs/s0.log; }
free_ok(){ f=$(df -g $C | tail -1 | awk '{print $4}'); [ "$f" -ge 20 ] || { log "STOP disk ${f} GB < 20"; exit 3; }; }
DS="sparse-d4-10000 sparse-d4-100000 sparse-d16-100000 ring-100000 hub-100000 fragmented-100000 sparse-d4-1000000 hub-1000000"
log "phase datasets+traces"
for d in $DS; do
  free_ok; t=${d%-*}; n=${d##*-}
  [ -f $C/datasets/$d/dataset.json ] || { s=$(date +%s); $X gen --topology $t --n $n --seed 1518 --out $C/datasets >>$C/logs/gen.log 2>&1 || log "FAIL gen $d"; log "gen $d $(( $(date +%s)-s ))s"; }
  [ -f $C/traces/$d.jsonl ] || { s=$(date +%s); $X trace --dataset $C/datasets/$d --out $C/traces/$d.jsonl.partial --threads 4 >>$C/logs/trace.log 2>&1 && mv $C/traces/$d.jsonl.partial $C/traces/$d.jsonl || log "FAIL trace $d"; log "trace $d $(( $(date +%s)-s ))s"; }
  [ -f $C/traces/$d.final-sample.jsonl ] || $X oracle sample --trace $C/traces/$d.jsonl --out $C/traces/$d.final-sample.jsonl >>$C/logs/trace.log 2>&1 || log "FAIL sample $d"
done
log "phase prepare"
prep(){ free_ok; s=$(date +%s); $PY scripts/run_xcomp_window.py prepare --camp $C --dataset $1 --arms $2 >>$C/logs/prepare.log 2>&1 || log "FAIL prepare $1 $2"; log "prepare $1 $2 $(( $(date +%s)-s ))s"; }
ALL=K-CF-D,K-BFS-D,PG-CTE,PG-CTE-U,PGK-F,N4J-CY,N4J-GDS
prep sparse-d4-10000 $ALL
prep sparse-d4-100000 $ALL
prep hub-100000 $ALL
prep ring-100000 K-CF-D,K-BFS-D,PG-CTE,N4J-CY
prep sparse-d16-100000 K-CF-D,PG-CTE,N4J-CY
prep fragmented-100000 K-CF-D,PG-CTE,N4J-CY
prep sparse-d4-1000000 K-CF-D,PG-CTE,N4J-CY
prep hub-1000000 K-CF-D,PG-CTE,N4J-CY
log "phase d7"
[ -d $C/calibration/d7 ] || { $PY scripts/xcomp_calibrate.py rtt --camp $C --out $C/calibration/d7 >>$C/logs/d7.log 2>&1 || log "FAIL d7"; log "d7 done"; }
log "phase dispatch"
[ -d $C/calibration/dispatch ] || { $PY scripts/xcomp_calibrate.py dispatch --camp $C --arm K-CF-M --dataset sparse-d4-100000 --rates 300,1000,3000,10000 --spins 0,2000,10000,1000000 --out $C/calibration/dispatch >>$C/logs/dispatch.log 2>&1 || log "FAIL dispatch"; log "dispatch done"; }
ramp(){ free_ok; o=$C/calibration/ramp-$1-$2; [ -d $o ] && return; s=$(date +%s); $PY scripts/xcomp_calibrate.py ramp --camp $C --arm $1 --dataset $2 --mixes $3 ${4:-} --out $o >>$C/logs/ramp.log 2>&1 || log "FAIL ramp $1 $2"; log "ramp $1 $2 $(( $(date +%s)-s ))s"; }
log "phase ramps"
for d in sparse-d4-10000 sparse-d4-100000 hub-100000 ring-100000 sparse-d16-100000 fragmented-100000; do
  for a in K-CF-D PG-CTE N4J-CY; do ramp $a $d M1,M2,M3; done
done
for d in sparse-d4-100000 hub-100000; do
  for a in K-CF-M PG-CTE-U; do ramp $a $d M1,M2,M3; done
  for a in PGK-F N4J-GDS; do ramp $a $d M1,M2 --markers; done
done
for d in sparse-d4-100000 ring-100000 hub-100000; do ramp K-BFS-D $d M2; done
for d in sparse-d4-1000000 hub-1000000; do
  for a in K-CF-D PG-CTE N4J-CY; do ramp $a $d M1,M2,M3; done
done
log "S0 DONE"
