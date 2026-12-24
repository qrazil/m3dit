#!/usr/bin/env bash
# Has a feature left the core? The check of every move of the plan core-1.0 (docs/CORE-AND-PLUGINS.md 7.4 gate 5 and
# 7.6), driven by the rows of tests/moves.tsv.
#
#   bash scripts/check_moved.sh --all                 every row
#   bash scripts/check_moved.sh NAME [NAME...]        the rows of these features
#   options:  --default BIN --core BIN   use these binaries (else $M3_DEFAULT / $M3_CORE, else build both, once each)
#             --static                   only the checks that need no binary: the table, removed paths, the leak scan
#             --table FILE               another table (tests/t_check_moved.sh)
#             --work DIR                 where builds and scratch go (default $TMPDIR/check_moved, else tmp/check_moved)
#
# Per row, in this order:
#   removed paths   each path of `removed_paths` does not exist
#   leak scan       every identifier the `leak_regex` (grep -E) finds in engine/ ui/ ext/ *.m31 (the generated registry
#                   ext/MED_ext_enabled.m31 excepted) is one of `allowed_names` (a ratchet: no new name, and a name that
#                   is gone must leave the list)
#   listed          `m3 --list-plugins` names the plugin on the default build; the core build says `plugins: none`
#   goldens         tests/screen_pty.py passes the `goldens` scenarios on the default build
#   probes          diff:SCENARIO   the scenario (one of the row's goldens) differs on the core build
#                   cmd:NAME        `:NAME` is E492 on the core build and not on the default one (tests/moved_probe.py)
#                   keys:F|K|N      NEEDLE on the default screen and not on the core one (tests/moved_probe.py)
#                   conf:F|K|N      the same in a run that reads the settings of the project
# Builds (when no binaries are given): `scripts/build.sh` and `scripts/build.sh --no-plugins` under
# ~/mine/ai-kit/toolkit/bin/heavy --mem 2G when it exists ($CHECK_MOVED_NO_HEAVY=1: never; the suite passes binaries).
# Exit: 0 every row holds, 1 a check failed, 2 a usage or table error. Skips the screen checks without pyte.
set -uo pipefail
cd "$(dirname "$0")/.."

table=tests/moves.tsv
default_bin=${M3_DEFAULT:-}
core_bin=${M3_CORE:-}
work=""
static=""
all=""
names=()
usage() { sed -n '2,27p' "$0" | sed 's/^# \{0,1\}//'; exit 2; }
while [ $# -gt 0 ]; do
    case "$1" in
        --all) all=1; shift ;;
        --static) static=1; shift ;;
        --default) default_bin=${2:?--default needs a binary}; shift 2 ;;
        --core) core_bin=${2:?--core needs a binary}; shift 2 ;;
        --table) table=${2:?--table needs a file}; shift 2 ;;
        --work) work=${2:?--work needs a directory}; shift 2 ;;
        -h|--help) usage ;;
        -*) echo "check_moved: unknown option $1" >&2; exit 2 ;;
        *) names+=("$1"); shift ;;
    esac
done
[ -n "$all" ] || [ ${#names[@]} -gt 0 ] || usage
[ -z "$all" ] || [ ${#names[@]} -eq 0 ] || { echo "check_moved: --all or names, not both" >&2; exit 2; }
[ -f "$table" ] || { echo "check_moved: no table $table" >&2; exit 2; }

fail=0
say() { printf '%s\n' "$*"; }
bad() { say "FAIL $*"; fail=1; }

# ---- the table: feature plugin goldens probes removed_paths leak_regex allowed_names; `-` is empty
rows=()
seen=" "
lineno=0
while IFS= read -r line || [ -n "$line" ]; do
    lineno=$((lineno + 1))
    case "$line" in ''|'#'*) continue ;; esac
    columns=$(printf '%s' "$line" | awk -F'\t' '{print NF}')
    if [ "$columns" -ne 7 ]; then
        echo "check_moved: $table:$lineno: $columns columns, want 7 (tab separated)" >&2; exit 2
    fi
    feature=${line%%$'\t'*}
    case "$seen" in *" $feature "*) echo "check_moved: $table:$lineno: feature $feature twice" >&2; exit 2 ;; esac
    seen="$seen$feature "
    rows+=("$line")
done <"$table"
selected=()
if [ -n "$all" ]; then
    selected=("${rows[@]}")
else
    for name in "${names[@]}"; do
        case "$seen" in *" $name "*) ;; *) echo "check_moved: no row for $name in $table" >&2; exit 2 ;; esac
        for row in "${rows[@]}"; do [ "${row%%$'\t'*}" = "$name" ] && selected+=("$row"); done
    done
fi
field() { printf '%s' "$1" | cut -f"$2"; }
list() { [ "$1" = "-" ] || printf '%s\n' "$1" | tr "$2" '\n' | sed '/^$/d'; }

# validate the probes and the goldens before anything runs
scenario_list=$(python3 tests/screen_pty.py --list 2>/dev/null)
for row in "${selected[@]}"; do
    feature=$(field "$row" 1)
    goldens=" $(list "$(field "$row" 3)" , | tr '\n' ' ') "
    for scenario in $goldens; do
        printf '%s\n' "$scenario_list" | grep -qx "$scenario" || { echo "check_moved: $feature: no scenario $scenario in tests/screen_pty.py" >&2; exit 2; }
    done
    while IFS= read -r probe; do
        case "$probe" in
            diff:*) case "$goldens" in *" ${probe#diff:} "*) ;;
                        *) echo "check_moved: $feature: probe $probe: the scenario is not one of the row's goldens" >&2; exit 2 ;; esac ;;
            cmd:?*|keys:*|conf:*) ;;
            *) echo "check_moved: $feature: malformed probe '$probe' (diff:, cmd:, keys: or conf:)" >&2; exit 2 ;;
        esac
    done < <(list "$(field "$row" 4)" ';')
done

# ---- removed paths and the leak scan
core_sources() { find engine ui ext -name '*.m31' ! -path ext/MED_ext_enabled.m31 | LC_ALL=C sort; }
for row in "${selected[@]}"; do
    feature=$(field "$row" 1)
    while IFS= read -r path; do
        [ ! -e "$path" ] || bad "$feature: $path still exists (a removed core path of tests/moves.tsv)"
    done < <(list "$(field "$row" 5)" ,)
    regex=$(field "$row" 6)
    [ "$regex" != "-" ] || continue
    allowed=" $(list "$(field "$row" 7)" , | tr '\n' ' ') "
    found=$(core_sources | xargs grep -ohE -- "$regex" 2>/dev/null | LC_ALL=C sort -u)
    for name in $found; do
        case "$allowed" in *" $name "*) ;; *) bad "$feature: '$name' (leak_regex $regex) is in the core and not allow-listed: $(core_sources | xargs grep -lE -- "$name" | head -3 | tr '\n' ' ')" ;; esac
    done
    for name in $allowed; do
        printf '%s\n' "$found" | grep -qxF -- "$name" || bad "$feature: allow-listed '$name' is no longer in the core: drop it from tests/moves.tsv"
    done
done
if [ -n "$static" ]; then
    [ "$fail" -eq 0 ] && say "check_moved: ${#selected[@]} rows ok (static: table, removed paths, leak scan)"
    exit "$fail"
fi

# ---- the binaries
if [ -z "$default_bin" ] || [ -z "$core_bin" ]; then
    if [ -z "$work" ]; then
        if [ -n "${TMPDIR:-}" ]; then work=$TMPDIR/check_moved; else work=tmp/check_moved; fi
    fi
    mkdir -p "$work"
    if [ -z "${M31_ROOT:-}" ] || [ -z "${LANGC:-}" ]; then eval "$(./dev env)"; fi
    runner=()
    heavy=$HOME/mine/ai-kit/toolkit/bin/heavy
    if [ -z "${CHECK_MOVED_NO_HEAVY:-}" ] && [ -x "$heavy" ]; then runner=("$heavy" --mem 2G --); fi
    if [ -z "$default_bin" ]; then
        default_bin=$work/m3
        say "check_moved: building the default build ($default_bin)"
        ${runner[@]+"${runner[@]}"} bash scripts/build.sh -o "$default_bin" >"$work/m3.log" 2>&1 || { tail -8 "$work/m3.log"; bad "build (default)"; exit 1; }
    fi
    if [ -z "$core_bin" ]; then
        core_bin=$work/m3-core
        say "check_moved: building the core build ($core_bin)"
        ${runner[@]+"${runner[@]}"} bash scripts/build.sh --no-plugins -o "$core_bin" >"$work/m3-core.log" 2>&1 || { tail -8 "$work/m3-core.log"; bad "build (--no-plugins)"; exit 1; }
    fi
fi
[ -x "$default_bin" ] && [ -x "$core_bin" ] || { echo "check_moved: no binary at $default_bin or $core_bin" >&2; exit 2; }
case "$("$core_bin" --version 2>&1)" in *"plugins: none)") ;; *) bad "the core binary $core_bin is not a --no-plugins build: $("$core_bin" --version 2>&1)" ;; esac
listed=$("$default_bin" --list-plugins 2>&1 | cut -f1)
[ -z "$("$core_bin" --list-plugins 2>&1)" ] || bad "the core build lists plugins"
for row in "${selected[@]}"; do
    plugin=$(field "$row" 2)
    printf '%s\n' "$listed" | grep -qxF -- "$plugin" || bad "$(field "$row" 1): the default build does not list the plugin $plugin"
done

if ! python3 -c 'import pyte' 2>/dev/null; then
    say "skip check_moved screens and probes: pyte is not installed"
    [ "$fail" -eq 0 ] && say "check_moved: ${#selected[@]} rows ok (no screens)"
    exit "$fail"
fi
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT

# ---- goldens on the default build (one run for every row), then the diff probes on the core build (one run)
goldens=$(for row in "${selected[@]}"; do list "$(field "$row" 3)" ,; done | LC_ALL=C sort -u | tr '\n' ',' | sed 's/,$//')
if [ -n "$goldens" ]; then
    if ! out=$(python3 tests/screen_pty.py "$default_bin" --only "$goldens" --scratch "$scratch/default" 2>&1); then
        bad "goldens on the default build"; printf '%s\n' "$out" | grep -v '^    row' | tail -20
    fi
fi
diffs=$(for row in "${selected[@]}"; do list "$(field "$row" 4)" ';' | sed -n 's/^diff://p'; done | LC_ALL=C sort -u)
if [ -n "$diffs" ]; then
    out=$(python3 tests/screen_pty.py "$core_bin" --only "$(printf '%s\n' "$diffs" | tr '\n' ',' | sed 's/,$//')" --scratch "$scratch/core" 2>&1)
    for row in "${selected[@]}"; do
        for scenario in $(list "$(field "$row" 4)" ';' | sed -n 's/^diff://p'); do
            printf '%s\n' "$out" | grep -qx "FAIL $scenario" && continue
            # once in a loaded suite run a core screen matched its golden and the next run did not: ask once more, alone,
            # so that only a screen that is the same twice counts as "still in the core"
            again=$(python3 tests/screen_pty.py "$core_bin" --only "$scenario" --scratch "$scratch/core-again" 2>&1)
            if printf '%s\n' "$again" | grep -qx "FAIL $scenario"; then
                say "note: $scenario matched its golden on the core build once, then differed (a flaky first run)"
            else
                bad "$(field "$row" 1): golden $scenario is the same on the core build (twice): the feature is still in the core"
            fi
        done
    done
fi

# ---- cmd: and keys: probes
probes=()
while IFS= read -r probe; do probes+=("$probe"); done < <(for row in "${selected[@]}"; do list "$(field "$row" 4)" ';' | grep -v '^diff:'; done)
if [ ${#probes[@]} -gt 0 ]; then
    out=$(python3 tests/moved_probe.py "$default_bin" "$core_bin" "${probes[@]}" 2>&1)
    status=$?
    if [ "$status" -ne 0 ]; then
        printf '%s\n' "$out" | grep -v '^ok ' | sed 's/^FAIL /FAIL probe /'
        fail=1
    fi
fi
[ "$fail" -eq 0 ] && say "check_moved: ${#selected[@]} rows ok (removed paths, leak scan, listed, goldens, probes)"
exit "$fail"
