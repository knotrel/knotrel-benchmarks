#!/bin/bash
# S0 G3 reruns after the marker-reset fix of --skip-final.
export LIFECYCLE_QUALIFICATION_ROOTS=/Users/rt/workspace/knotrel/evidence
export XCOMP_BIN=<scratch>/target-s0/release/xcomp
cd <benchmarks worktree>
for d in sparse-d4-100000 hub-100000; do for a in PGK-F N4J-GDS; do
  s=$(date +%s); python3 scripts/xcomp_calibrate.py ramp --camp /Users/rt/workspace/knotrel/evidence/ext-connectivity-v1.7.0/s0-2026-12-19 --arm $a --dataset $d --mixes M1,M2 --markers --out /Users/rt/workspace/knotrel/evidence/ext-connectivity-v1.7.0/s0-2026-12-19/calibration/ramp-$a-$d >> /Users/rt/workspace/knotrel/evidence/ext-connectivity-v1.7.0/s0-2026-12-19/logs/ramp-g3.log 2>&1 || echo "$(date +%H:%M:%S) FAIL ramp $a $d" >> /Users/rt/workspace/knotrel/evidence/ext-connectivity-v1.7.0/s0-2026-12-19/logs/s0.log
  echo "$(date +%H:%M:%S) ramp $a $d $(( $(date +%s)-s ))s (G3 rerun)" >> /Users/rt/workspace/knotrel/evidence/ext-connectivity-v1.7.0/s0-2026-12-19/logs/s0.log
done; done
echo "$(date +%H:%M:%S) S0 G3 DONE" >> /Users/rt/workspace/knotrel/evidence/ext-connectivity-v1.7.0/s0-2026-12-19/logs/s0.log
