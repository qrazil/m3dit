#!/usr/bin/env bash
# Build and run bench/ts_decode.m31: how long each grammar built into the `treesitter` plugin takes to be ready (on its thread, when
# the first file of the language is opened). Numbers are printed, never compared.
#
#   M31_ROOT=... LANGC=... bash bench/ts_decode.sh [LANG...]            (eval "$(./dev env)" first; run it under heavy --mem 2G)
#
# Builds in $TMPDIR (default tmp/), like tests/test.sh builds a unit.
set -euo pipefail
cd "$(dirname "$0")/.."
: "${M31_ROOT:?set M31_ROOT (eval \"\$(./dev env)\")}"
: "${LANGC:?set LANGC (eval \"\$(./dev env)\")}"
. "$M31_ROOT/config.sh"
. "$M31_ROOT/runtime/arch.sh"
work=$(mktemp -d "${TMPDIR:-tmp}/ts_decode.XXXXXX")
trap 'rm -rf "$work"' EXIT
"$LANGC" -emit-c bench/ts_decode.m31 --out "$work/ts_decode.c"
"${CC:-cc}" -O2 -ffp-contract=off -pthread -I "$M31_ROOT/runtime" -o "$work/ts_decode" "$work/ts_decode.c" \
    "$M31_ROOT/runtime/rt.c" "$M31_ROOT/runtime/scheduler.c" "$M31_ROOT/$RT_REACTOR_C" "$M31_ROOT/$RT_CTX_ASM"
"$work/ts_decode" "$@"
