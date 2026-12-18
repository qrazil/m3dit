#!/usr/bin/env bash
# Build and run bench/vt_bench.m31: how fast the terminal plugin's screen model (MEDX_terminal_vt) eats a flood, per kind of
# output, and the slowest 16 KB slice (docs/UX-PERF.md "Terminal"). Numbers are printed, never compared.
#
#   M31_ROOT=... LANGC=... bash bench/vt_bench.sh            (eval "$(./dev env)" first; run it under heavy --mem 2G)
#
# Builds in $TMPDIR (default tmp/), like tests/test.sh builds a unit.
set -euo pipefail
cd "$(dirname "$0")/.."
: "${M31_ROOT:?set M31_ROOT (eval \"\$(./dev env)\")}"
: "${LANGC:?set LANGC (eval \"\$(./dev env)\")}"
. "$M31_ROOT/config.sh"
. "$M31_ROOT/runtime/arch.sh"
work=$(mktemp -d "${TMPDIR:-tmp}/vt_bench.XXXXXX")
trap 'rm -rf "$work"' EXIT
"$LANGC" -emit-c bench/vt_bench.m31 --out "$work/vt_bench.c"
"${CC:-cc}" -O2 -ffp-contract=off -pthread -I "$M31_ROOT/runtime" -o "$work/vt_bench" "$work/vt_bench.c" \
    "$M31_ROOT/runtime/rt.c" "$M31_ROOT/runtime/scheduler.c" "$M31_ROOT/$RT_REACTOR_C" "$M31_ROOT/$RT_CTX_ASM"
"$work/vt_bench"
