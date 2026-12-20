#!/bin/sh
# Rebuilds the r4 real-world datasets and traces of the #15 comparison from the three SNAP downloads
# and checks every file against results/ext-connectivity-v1.7.0/r4/SHA256SUMS.
#
#   scripts/xcomp_r4_rebuild.sh XCOMP DOWNLOADS_DIR OUT_DIR
#
# XCOMP is an `xcomp` binary built from this repository (`cargo build --release --locked -p xcomp`).
# DOWNLOADS_DIR holds the three files, fetched with:
#   curl --fail --proto =https -O https://snap.stanford.edu/data/roadNet-PA.txt.gz
#   curl --fail --proto =https -O https://snap.stanford.edu/data/web-Google.txt.gz
#   curl --fail --proto =https -O https://snap.stanford.edu/data/bigdata/communities/com-amazon.ungraph.txt.gz
# OUT_DIR must not exist. The downloads are read, never executed; they are decompressed by the
# system gzip inside `xcomp real-import`. Exit status 0 means every file matches the frozen hashes.
set -eu
[ $# -eq 3 ] || { echo "usage: $0 XCOMP DOWNLOADS_DIR OUT_DIR" >&2; exit 2; }
XCOMP=$1; DL=$2; OUT=$3
SUMS=$(cd "$(dirname "$0")/.." && pwd)/results/ext-connectivity-v1.7.0/r4/SHA256SUMS
[ ! -e "$OUT" ] || { echo "$OUT exists" >&2; exit 2; }
mkdir -p "$OUT/downloads" "$OUT/datasets" "$OUT/traces"
for f in roadNet-PA.txt.gz web-Google.txt.gz com-amazon.ungraph.txt.gz; do cp "$DL/$f" "$OUT/downloads/$f"; done
cd "$OUT"
grep ' downloads/' "$SUMS" | shasum -a 256 -c -
S=https://snap.stanford.edu/data
"$XCOMP" real-import --download downloads/roadNet-PA.txt.gz --url $S/roadNet-PA.txt.gz --id snap-roadpa-1m \
  --seed 1518 --published-nodes 1088092 --published-edges 1541898 --published-kind undirected \
  --induced-nodes 1000000 --out datasets >/dev/null
"$XCOMP" real-import --download downloads/web-Google.txt.gz --url $S/web-Google.txt.gz --id snap-webgoogle \
  --seed 1518 --published-nodes 875713 --published-edges 5105039 --published-kind arcs --out datasets >/dev/null
"$XCOMP" real-import --download downloads/com-amazon.ungraph.txt.gz \
  --url $S/bigdata/communities/com-amazon.ungraph.txt.gz --id snap-amazon --seed 1518 \
  --published-nodes 334863 --published-edges 925872 --published-kind undirected --out datasets >/dev/null
for d in snap-roadpa-1m snap-webgoogle snap-amazon; do
  "$XCOMP" trace --dataset datasets/$d --out traces/$d.jsonl >/dev/null
  "$XCOMP" oracle sample --trace traces/$d.jsonl --dataset datasets/$d --out traces/$d.final-sample.jsonl
done
shasum -a 256 -c "$SUMS"
