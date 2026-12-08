#!/bin/sh
# usage: build_core_pad.sh "<K list>": K black_box statements in knotrel-core ReferenceGraph::connected (unrelated to compact-workspace)
set -e
W=${W:?set W to a knotrel-benchmarks checkout whose knotrel-core path points at knotrel}
R=${R:?set R to crates/knotrel-core/src/reference.rs of that knotrel checkout}
S=$(cd "$(dirname "$0")" && pwd)/work; mkdir -p $S/bins
[ -f $S/reference.rs.orig ] || cp $R $S/reference.rs.orig
cd $W
for K in $1; do
  cp $S/reference.rs.orig $R
  i=1; while [ $i -le $K ]; do
    sed -i '' "91a\\
        std::hint::black_box($((i*7919))_u32);
" $R; i=$((i+1)); done
  for F in ${FLAGS:-off on}; do
    if [ $F = on ]; then RF="-C llvm-args=-align-all-functions=6 -C llvm-args=-align-loops=64"; else RF=""; fi
    RUSTFLAGS="$RF" CARGO_TARGET_DIR=$W/target-$F cargo build -q --release --locked -p knotrel-benchmarks --bin knotrel-benchmarks --bin cf5-core
    cp $W/target-$F/release/knotrel-benchmarks $S/bins/h-$F-k$K
    cp $W/target-$F/release/cf5-core $S/bins/c-$F-k$K
    a=$(nm $S/bins/h-$F-k$K | awk '/connected_with_workspace$/{print $1}')
    echo "$F k$K addr=$a mod64=$(( 0x$a % 64 )) size=$(stat -f %z $S/bins/h-$F-k$K) sha=$(shasum -a 256 $S/bins/h-$F-k$K | cut -c1-12)"
  done
done
cp $S/reference.rs.orig $R
