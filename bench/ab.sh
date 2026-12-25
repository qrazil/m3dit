#!/usr/bin/env bash
# A/B two m3 binaries on the same machine, interleaved, so host noise hits both alike.
#
#   bash bench/ab.sh A B OUTDIR [ROUNDS] [SIZE] [SECTIONS] [BENCH_ONLY]
#
# Each round runs A then B (odd rounds) or B then A (even rounds): bench/uxperf.py at SIZE
# (default 80x24) for SECTIONS (default key,wrap,hold) and bench/bench.py for m3 alone
# (BENCH_ONLY, default startup,typing). It then prints bench/compare.py for A vs B in each round
# and A vs A, B vs B across rounds (the noise floor). Raw JSON and the summaries stay in OUTDIR.
#
# bench/hold_clock.py keeps the processor's clock up all the time, so that a binary that idles more cheaply is not timed at
# a lower clock than the other one.
# Run it in the heavy slot: ~/mine/ai-kit/toolkit/bin/heavy --mem 1G -- bash bench/ab.sh ...
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
a=$(realpath "${1:?usage: bench/ab.sh A B OUTDIR [ROUNDS] [SIZE] [SECTIONS] [BENCH_ONLY]}")
b=$(realpath "${2:?usage}")
out=${3:?usage}
rounds=${4:-2}
size=${5:-80x24}
sections=${6:-key,wrap,hold}
only=${7:-startup,typing}
cols=${size%x*}
rows=${size#*x}
mkdir -p "$out"
python3 "$here/hold_clock.py" &
clock=$!
trap 'kill "$clock" 2>/dev/null || true' EXIT

run() { # NAME BINARY ROUND
    local tag="$1-$3"
    python3 "$here/uxperf.py" --m3d "$2" --rows "$rows" --cols "$cols" --only "$sections" --watchdog 1200 \
        --json "$out/$tag.ux.json" > "$out/$tag.ux.txt"
    python3 "$here/bench.py" --m3d "$2" --editors m3 --only "$only" --runs 5 \
        --json "$out/$tag.bench.json" > "$out/$tag.bench.txt"
    python3 -c '
import json, sys
sys.path.insert(0, sys.argv[1])
import baseline
tag, size = sys.argv[2], sys.argv[3]
ux = baseline.summarize_ux(json.load(open(tag + ".ux.json")))
bench = baseline.summarize_bench(json.load(open(tag + ".bench.json")))
json.dump({"uxperf": {size: ux}, "bench": bench}, open(tag + ".json", "w"))
' "$here" "$out/$tag" "$size"
    echo "ab: $tag done"
}

for r in $(seq 1 "$rounds"); do
    if [ $((r % 2)) -eq 1 ]; then run A "$a" "$r"; run B "$b" "$r"; else run B "$b" "$r"; run A "$a" "$r"; fi
done

summary() { python3 "$here/compare.py" "$1" "$2" | grep -e REGRESSED -e '^compare' || true; }
for r in $(seq 1 "$rounds"); do
    echo "== round $r: A -> B"; summary "$out/A-$r.json" "$out/B-$r.json"
done
if [ "$rounds" -ge 2 ]; then
    echo "== noise: A-1 -> A-2"; summary "$out/A-1.json" "$out/A-2.json"
    echo "== noise: B-1 -> B-2"; summary "$out/B-1.json" "$out/B-2.json"
fi
