#!/usr/bin/env bash
# The core-only acceptance (docs/CORE-AND-PLUGINS.md 7.4): `scripts/build.sh --no-plugins` builds on a tree without
# plugins/ and the result is a working modal editor. Needs M31_ROOT and LANGC like the other tests.
#
#   bash tests/core_only.sh [WORKDIR]      builds WORKDIR/m3-core (a temporary directory when none is given)
#
# Gates: 1 build (no plugins/ reachable), 2 --version and --list-plugins name no plugin, 3 behaviour (a pty session: the
# golden screens of the scenarios that need no plugin), 5 absence (`scripts/check_moved.sh --all`: every row of
# tests/moves.tsv, against WORKDIR/m3 when it exists, else a default build; :Plugins has no plugin row; the which-key
# popups are off in a bare build).
# Gates 2 (units) and 3 (oracle) of 7.4 are the ordinary suites, which do not depend on the plugin selection
# until a step moves a feature out; the core corpora are listed here when one does. While no feature has left
# the core, minimal and default are the same program and the golden file is the same.
set -uo pipefail
cd "$(dirname "$0")/.."
work=${1:-$(mktemp -d)}
mkdir -p "$work"
bin="$work/m3-core"
fail=0
say() { printf '%s\n' "$*"; }
bad() { say "FAIL $*"; fail=1; }
api_version() { sed -n 's/^pub const str API_VERSION = "\(.*\)";/\1/p' ext/MED_ext.m31; }

if ! LANGC="${LANGC:-./m31c}" bash scripts/build.sh --no-plugins -o "$bin" >"$work/m3-core.log" 2>&1; then
    bad "build --no-plugins"; grep -v '^warning' "$work/m3-core.log" | tail -8; exit 1
fi
grep -q '^plugins: none' "$work/m3-core.log" || bad "the build did not report 'plugins: none'"
version=$("$bin" --version 2>&1)
case "$version" in *"(api $(api_version); plugins: none)") ;; *) bad "--version says: $version" ;; esac
[ -z "$("$bin" --list-plugins 2>&1)" ] || bad "--list-plugins prints something"

if python3 -c 'import pyte' 2>/dev/null; then
    # not visual_block or indent_guides: their text is indented, and the guides are a plugin
    scenarios=start,open_markdown_wide,insert_typing,search_highlight,wrap_long_lines,number_options,scroll_half_page,error_message
    if ! out=$(python3 tests/screen_pty.py "$bin" --only "$scenarios" --scratch "$work/core-screens" 2>&1); then
        bad "golden screens on the core build"; say "$out" | tail -15
    fi
    # which-key is still core (plan core-1.0 C6 moves it), but a bare build starts with :set nowhichkey
    for absent in which_key_leader which_key_g which_key_bracket; do
        if python3 tests/screen_pty.py "$bin" --only "$absent" --scratch "$work/core-absent" >/dev/null 2>&1; then
            bad "scenario $absent is the same in the --no-plugins build: it should start with nowhichkey"
        fi
    done
    listing=$(python3 tests/screen_pty.py "$bin" --only plugins_list --scratch "$work/core-absent" 2>&1)
    if printf '%s\n' "$listing" | grep -q "move  move a line"; then
        :
    else
        bad ":Plugins in the core build does not differ from the default one by the plugin rows"
    fi
else
    say "skip golden screens: pyte is not installed"
fi
# absence gate (7.4 gate 5): every row of tests/moves.tsv, the features that left the core, against the default build
default_bin="$work/m3"
if [ ! -x "$default_bin" ]; then
    default_bin="$work/m3-default"
    if ! LANGC="${LANGC:-./m31c}" bash scripts/build.sh -o "$default_bin" >"$work/m3-default.log" 2>&1; then
        bad "build (default)"; grep -v '^warning' "$work/m3-default.log" | tail -8
    fi
fi
if [ -x "$default_bin" ]; then
    if ! out=$(bash scripts/check_moved.sh --all --default "$default_bin" --core "$bin" 2>&1); then
        bad "scripts/check_moved.sh --all"; say "$out" | tail -15
    fi
fi
[ "$fail" -eq 0 ] && say "core_only: build, version, absence (tests/moves.tsv) and golden screens ok"
exit "$fail"
