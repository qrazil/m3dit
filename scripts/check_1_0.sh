#!/usr/bin/env bash
# The 1.0 bar: every row of docs/NORTH-STAR.md section 8, in its order (row 3, the suite, runs first), on the commit that is checked out.
#
#   bash scripts/check_1_0.sh                 every local row; hours, on a quiet machine
#   bash scripts/check_1_0.sh --released      also the rows that need the tag, its CI and the installed m3 (5; 16 from 1.0.0 on)
#   bash scripts/check_1_0.sh --only 8,14     these rows
#   bash scripts/check_1_0.sh --list          what each row runs, without running it
#
# It prints one line per row, PASS, FAIL or LATER (a row that needs the release, or 1.0.0 itself while m3 is 0.x), then the waivers: what is blocked by m31 and
# waived out loud in section 8. A waiver is never counted as a pass. Exit 0 when no row failed, 1 otherwise, 2 on bad usage.
#
# Rows 3, 6 and 20 measure or are long: run nothing else meanwhile. Row 3 is the whole test suite from a clean clone; a later row
# that is a part of the suite stands on row 3 in a full run and runs its part only with --only. The logs are in tmp/check_1_0/.
set -uo pipefail
cd "$(dirname "$0")/.."

LAST=22
# the version of this tree; the rows 16 and 22 are about 1.0.0 only and wait while it is 0.x
version=$(sed -n 's/^const str VERSION = "\(.*\)";$/\1/p' m3.m31)
[ -n "$version" ] || { echo "check_1_0: no VERSION in m3.m31" >&2; exit 2; }
is_before_one() { case "$version" in 0.*) return 0 ;; esac; return 1; }
only=""
is_list=0
is_released=0
usage() { echo "usage: bash scripts/check_1_0.sh [--list] [--released] [--only N[,N...]]" >&2; exit 2; }
while [ $# -gt 0 ]; do
    case "$1" in
        --list) is_list=1 ;;
        --released) is_released=1 ;;
        --only) [ $# -gt 1 ] || usage; only=$2; shift ;;
        *) usage ;;
    esac
    shift
done
if [ -n "$only" ]; then
    for row in $(printf '%s' "$only" | tr ',' ' '); do
        case "$row" in *[!0-9]*) usage ;; esac
        { [ "$row" -ge 1 ] && [ "$row" -le "$LAST" ]; } || usage
    done
fi

logs=$PWD/tmp/check_1_0
gate_log=$PWD/tmp/gate/m3-prepush.log
# the pty tests want a scratch directory with no git repository above it (tests/test.sh does the same)
scratch=${XDG_CACHE_HOME:-$HOME/.cache}/m3dit-test

in_scratch() { mkdir -p "$scratch"; TMPDIR=$scratch "$@"; }
toolchain() { eval "$(./dev env)"; }
# part_of_suite CMD...: row 3 has run it when this is a full run
part_of_suite() {
    if [ -z "$only" ]; then
        echo "a part of the suite, which row 3 runs: $row3"
        [ "$row3" = PASS ]
    else
        "$@"
    fi
}
# is_current BINARY: built after the last change of the sources
is_current() { [ -x "$1" ] && [ -z "$(find engine ui ext plugins m3.m31 deps \( -name '*.m31' -o -name deps \) -newer "$1" -print -quit)" ]; }
default_binary() { is_current tmp/m3 || ./dev build; }
core_binary() { is_current tmp/m3-core || ./dev build --no-plugins -o "$PWD/tmp/m3-core"; }

row_1() {
    # the row of 1.0.0 itself stays open until its tag
    local open
    open=$(grep -E '^\| .*\| (queued|parked|in progress) \|$' docs/NORTH-STAR.md | grep -v '^| 1\.0\.0 |')
    if [ -n "$open" ]; then printf '%s\n' "$open"; return 1; fi
    if [ "$is_released" = 1 ] && ! is_before_one; then grep -qE '^\| 1\.0\.0 \|.*\| shipped v1\.0\.0 \|$' docs/NORTH-STAR.md; fi
}
row_2() { python3 scripts/divergences.py --check docs/CORE-STATUS.md && part_of_suite engine_oracle; }
engine_oracle() { toolchain && in_scratch bash scripts/oracle.sh; }
row_3() { ./dev gate && grep -aqE '^[0-9]+ passed, 0 failed' "$gate_log" && bash scripts/check_skips.sh "$gate_log"; }
row_4() {
    local system
    for system in ubuntu-latest arm macos; do
        grep -q "runs-on: .*$system" .github/workflows/test.yml || { echo "no test job on $system"; return 1; }
    done
    part_of_suite project_state
}
project_state() {
    local one
    ./dev unit t_session,t_undofile,t_projconf || return 1
    default_binary || return 1
    for one in session_restore undofile_persists project_settings; do in_scratch python3 tests/e2e.py tmp/m3 --only "$one" || return 1; done
}
row_5() { grep -q SHA256SUMS .github/workflows/release.yml && ./dev ci-status HEAD; }
row_6() {
    local status=0
    default_binary || return 1
    ./dev budgets || status=1
    # the check itself, whatever the budgets said: a limit nothing can meet has to fail
    if ./dev budgets --set key-first-byte-p50=0.1 > "$logs/tight.log" 2>&1; then
        echo "the budgets passed with a p50 of 0.1 ms"
        return 1
    fi
    grep -q '^| key-first-byte-p50 .* MISSED' "$logs/tight.log" || { echo "a p50 of 0.1 ms was not reported as missed"; return 1; }
    return "$status"
}
row_7() {
    local one
    for one in ts_highlight_c ts_fold_c ts_fold_python; do grep -q "\"$one\"" tests/golden/screens.json || { echo "no golden $one"; return 1; }; done
    for one in plugins/treesitter/grammars/*/; do
        one=$(basename "$one")
        grep -q "$one" docs/GRAMMAR-LICENCES.md || { echo "docs/GRAMMAR-LICENCES.md does not name $one"; return 1; }
        echo "grammar: $one"
    done
    part_of_suite treesitter_tests
}
treesitter_tests() { ./dev unit t_treesitter && default_binary && in_scratch python3 plugins/treesitter/tests/ts_pty.py tmp/m3; }
row_8() {
    # the API is frozen as 1.0 together with m3 1.0, and not before
    local api='1\.0\.[0-9]+(-rc[0-9]+)?'
    if is_before_one; then api='0\.[0-9]+\.[0-9]+'; fi
    python3 scripts/check_docs.py --api && grep -E "^pub const str API_VERSION = \"$api\";" ext/MED_ext.m31
}
row_9() {
    local open
    open=$(awk -F'|' '/^\| `/ && $(NF-1) !~ /^ *done *$/' docs/TOOLKIT-ADOPTION.md)
    if [ -n "$open" ]; then printf '%s\n' "$open"; return 1; fi
    part_of_suite screens
}
screens() { default_binary && in_scratch python3 tests/screen_pty.py tmp/m3; }
row_10() { [ -f docs/PLUGIN-GUIDE.md ] && part_of_suite manager_tests; }
manager_tests() {
    toolchain && default_binary && GIT_ALLOW_PROTOCOL=file bash tests/test_pluginmgr.sh "$PWD/tmp/m3" &&
        in_scratch python3 tests/plugins_pty.py --only oot_install --m3 "$PWD/tmp/m3"
}
row_11() { python3 scripts/options_doc.py --check; }
row_12() { python3 scripts/check_messages.py && python3 scripts/gen_man.py --check; }
row_13() {
    default_binary || return 1
    in_scratch python3 tests/e2e.py tmp/m3 --fuzz --minutes "${M3_FUZZ_MINUTES:-60}" --seed 1 | tee "$logs/fuzz.log"
    grep -qx 'fuzz: 0 failures' "$logs/fuzz.log"
}
row_14() { python3 scripts/check_docs.py && python3 scripts/check_docs.py --self-test; }
row_15() {
    local name status=0
    for name in 'keymap file' 'state directory' 'layout, version 1' '.editorconfig' '.m3.toml' 'session format' 'extension API' 'plugins.toml' 'm3.lock'; do
        grep -qiF -- "$name" docs/STABILITY.md || { echo "docs/STABILITY.md does not name: $name"; status=1; }
    done
    return "$status"
}
row_16() {
    local out
    out=$("$HOME/.local/bin/m3" --version) || return 1
    echo "$out"
    printf '%s\n' "$out" | grep -qE '^m3 1\.0\.0 \(api 1\.0\.0; plugins: ' && grep -q '^## 1\.0\.0$' CHANGELOG.md
}
row_17() {
    local path
    for path in ui/MED_lsp.m31 engine/MED_semtok.m31 engine/MED_snippet.m31 engine/MED_snipops.m31 engine/MED_surround.m31 engine/MED_autopair.m31 \
        ui/MED_glide.m31 ui/MED_anim.m31 ui/MED_grep.m31 ui/MED_frecency.m31 ui/MED_sources.m31; do
        [ ! -e "$path" ] || { echo "$path is still there"; return 1; }
    done
    default_binary && core_binary && in_scratch bash scripts/check_moved.sh --all --default "$PWD/tmp/m3" --core "$PWD/tmp/m3-core"
}
row_18() { part_of_suite core_tests; }
core_tests() { toolchain && in_scratch bash tests/core_only.sh "$logs/core"; }
row_19() { part_of_suite screens; }
row_20() {
    # the measurement of row 6 has the plugin-cost budgets; a budget it missed does not hide the comparison
    local status=0
    default_binary || return 1
    if [ -z "$only" ]; then [ "$row6" = PASS ] || { echo "row 6 failed"; status=1; }; else ./dev budgets || status=1; fi
    local base=bench/baseline/0.32.3.json
    echo "compared with $base"
    ./dev baseline "$logs/now.json" && ./dev compare "$base" "$logs/now.json" || status=1
    return "$status"
}
row_21() { bash scripts/check_plugins.sh && part_of_suite big_plugins; }
big_plugins() {
    local mocks=mock_collab,mock_ai,mock_dap,mock_remote
    ./dev build -o "$PWD/tmp/m3-mocks" --plugin-dir tests/fixtures/plugins --plugins "$mocks" &&
        in_scratch python3 tests/plugins_pty.py --only "$mocks" --mocks "$PWD/tmp/m3-mocks"
}
row_22() { echo "no check yet: it comes with the fix of the reference loops (docs/NORTH-STAR.md section 8 row 22)"; return 1; }

title() { sed -n -E "s/^$1\. \*\*([^*]*)\*\*.*/\1/p" docs/NORTH-STAR.md | head -1; }
is_wanted() {
    [ -z "$only" ] && return 0
    case ",$only," in *",$1,"*) return 0 ;; esac
    return 1
}
waivers() {
    echo
    echo "waived out loud, not passed (docs/NORTH-STAR.md section 8):"
    awk -F' \\| ' '/^\*\*Waived out loud\*\*/ { on = 1 } /^\*\*Not a gate/ { on = 0 }
        on && /^\| / && !/^\| row of/ { sub(/^\| /, "", $1); printf "WAIVED      %s: %s\n", $1, $2 }' docs/NORTH-STAR.md
}

if [ "$is_list" = 1 ]; then
    for ((row = 1; row <= LAST; row++)); do
        is_wanted "$row" || continue
        printf '%2d  %s\n' "$row" "$(title "$row")"
        declare -f "row_$row" | sed -e '1,2d' -e '$d' -e 's/^/  /'
    done
    waivers
    exit 0
fi

mkdir -p "$logs"
failed=0
passed=0
later=0
row3="not run"
row6="not run"
# row 3 first: the rows that are a part of the suite (from row 2 on) stand on its result
for row in 3 $(seq 1 "$LAST" | grep -vx 3); do
    is_wanted "$row" || continue
    if [ "$is_released" = 0 ] && { [ "$row" = 5 ] || [ "$row" = 16 ]; }; then
        printf 'LATER   %2d  %s (needs the release: --released)\n' "$row" "$(title "$row")"
        later=$((later + 1))
        continue
    fi
    if is_before_one && { [ "$row" = 16 ] || [ "$row" = 22 ]; }; then
        printf 'LATER   %2d  %s (needs 1.0.0, this is %s)\n' "$row" "$(title "$row")" "$version"
        later=$((later + 1))
        continue
    fi
    # a subshell, so that no row changes the environment of the next one
    if ("row_$row") > "$logs/row$row.log" 2>&1; then
        result=PASS
        passed=$((passed + 1))
    else
        result=FAIL
        failed=$((failed + 1))
    fi
    case "$row" in 3) row3=$result ;; 6) row6=$result ;; esac
    printf '%s    %2d  %s\n' "$result" "$row" "$(title "$row")"
    if [ "$result" = FAIL ]; then
        tail -8 "$logs/row$row.log" | sed 's/^/            /'
        echo "            (tmp/check_1_0/row$row.log)"
    fi
done
waivers
echo
if is_before_one; then echo "m3 $version is before 1.0.0: the bar is not met while a row is LATER"; fi
echo "check_1_0: $passed passed, $failed failed, $later later (of $LAST rows)"
[ "$failed" = 0 ]
