#!/usr/bin/env bash
# scripts/check_moved.sh catches what it is for: a removed core path that is still there, a leak, a malformed table, and
# a probe that does not hold (a feature that is still in the core). Each case is a small table of its own.
#
#   bash tests/t_check_moved.sh [DEFAULT_BIN CORE_BIN]
#
# Without binaries (and without $M3_DEFAULT / $M3_CORE) the first case builds them through check_moved.sh itself, under
# heavy, into a temporary directory: `check_moved.sh move` on the real table must pass. tests/test_plugins.sh passes the
# suite's binaries. Prints "t_check_moved: N passed, N failed".
set -uo pipefail
cd "$(dirname "$0")/.."
default_bin=${1:-${M3_DEFAULT:-}}
core_bin=${2:-${M3_CORE:-}}
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
pass=0
failed=0
ok() { printf 'ok   %s\n' "$1"; pass=$((pass + 1)); }
no() { printf 'FAIL %s\n' "$1"; shift; printf '%s\n' "$@" | sed 's/^/     /'; failed=$((failed + 1)); }
T=$'\t'
# table NAME ROW...: a table file with these rows (fields joined by tabs from `|`-free arguments)
table() { local file="$work/$1.tsv"; shift; printf '# t_check_moved\n' >"$file"; printf '%s\n' "$@" >>"$file"; printf '%s' "$file"; }
# expect STATUS LABEL NEEDLE ARGS...: check_moved.sh ARGS exits STATUS and prints NEEDLE
expect() {
    local want=$1 label=$2 needle=$3 out status
    shift 3
    out=$(bash scripts/check_moved.sh "$@" 2>&1)
    status=$?
    if [ "$status" -eq "$want" ] && printf '%s\n' "$out" | grep -qF -- "$needle"; then
        ok "$label"
    else
        no "$label (exit $status, want $want and '$needle')" "$(printf '%s\n' "$out" | tail -8)"
    fi
}

# the real table, static part
expect 0 "the real tests/moves.tsv passes --static" "rows ok" --all --static

# removed paths and the leak scan
expect 1 "a removed path that still exists fails" "m3.m31 still exists" \
    --static --table "$(table present "present${T}move${T}-${T}-${T}m3.m31${T}-${T}-")" present
expect 1 "a leak that is not allow-listed fails" "'API_VERSION' (leak_regex" \
    --static --table "$(table leak "leak${T}move${T}-${T}-${T}-${T}API_VERSION${T}-")" leak
expect 1 "an allow-listed name that is gone fails" "no_such_name_zz' is no longer in the core" \
    --static --table "$(table gone "gone${T}move${T}-${T}-${T}-${T}no_such_name_zz${T}no_such_name_zz")" gone
expect 0 "an allow-listed leak passes" "rows ok" \
    --static --table "$(table allowed "allowed${T}move${T}-${T}-${T}-${T}API_VERSION${T}API_VERSION")" allowed

# malformed tables and arguments
expect 2 "a row with 6 columns is refused" "6 columns, want 7" \
    --static --table "$(table short "short${T}move${T}-${T}-${T}-${T}-")" --all
expect 2 "a feature twice is refused" "feature twice twice" \
    --static --table "$(table twice "twice${T}move${T}-${T}-${T}-${T}-${T}-" "twice${T}move${T}-${T}-${T}-${T}-${T}-")" --all
expect 2 "an unknown feature is refused" "no row for nosuch" --static nosuch
expect 2 "a diff probe outside the row's goldens is refused" "not one of the row's goldens" \
    --static --table "$(table outside "outside${T}move${T}start${T}diff:move_line${T}-${T}-${T}-")" outside
expect 2 "an unknown scenario is refused" "no scenario no_such_scenario" \
    --static --table "$(table unknown "unknown${T}move${T}no_such_scenario${T}-${T}-${T}-${T}-")" unknown
expect 2 "a malformed probe is refused" "malformed probe 'move_line'" \
    --static --table "$(table malformed "malformed${T}move${T}move_line${T}move_line${T}-${T}-${T}-")" malformed

# the probes need the two builds
if [ -z "$default_bin" ] || [ -z "$core_bin" ]; then
    expect 0 "check_moved.sh move builds both and passes" "1 rows ok" move --work "$work/build"
    default_bin=$work/build/m3
    core_bin=$work/build/m3-core
else
    expect 0 "check_moved.sh move passes" "1 rows ok" move --default "$default_bin" --core "$core_bin"
fi
bins=(--default "$default_bin" --core "$core_bin")
if python3 -c 'import pyte' 2>/dev/null && [ -x "$default_bin" ] && [ -x "$core_bin" ]; then
    expect 1 "a diff probe on a screen the core shares fails" "golden start is the same on the core build" \
        "${bins[@]}" --table "$(table same "same${T}move${T}start${T}diff:start${T}-${T}-${T}-")" same
    expect 1 "a cmd probe of a core command fails" "the core build knows :write" \
        "${bins[@]}" --table "$(table core_cmd "core_cmd${T}move${T}-${T}cmd:write${T}-${T}-${T}-")" core_cmd
    expect 1 "a cmd probe no build knows fails" "the default build does not know :NoSuchCommandZz" \
        "${bins[@]}" --table "$(table no_cmd "no_cmd${T}move${T}-${T}cmd:NoSuchCommandZz${T}-${T}-${T}-")" no_cmd
    expect 1 "a keys probe whose needle the core shows too fails" "is on the core build's screen too" \
        "${bins[@]}" --table "$(table keys "keys${T}move${T}-${T}keys:main.py|j|import os${T}-${T}-${T}-")" keys
    expect 1 "a row whose plugin the default build lacks fails" "does not list the plugin nosuchplugin" \
        "${bins[@]}" --table "$(table unlisted "unlisted${T}nosuchplugin${T}-${T}-${T}-${T}-${T}-")" unlisted
else
    echo "skip the probe cases: pyte is not installed or no binaries"
fi
echo "t_check_moved: $pass passed, $failed failed"
[ "$failed" -eq 0 ]
