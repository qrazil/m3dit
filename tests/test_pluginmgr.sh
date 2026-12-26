# The plugin manager end to end, offline (docs/PLUGIN-MANAGER.md): git remotes are file:// mirrors, HOME and the XDG
# directories are under tmp/pm, and the binary that is replaced is a copy there.
#
#   GIT_ALLOW_PROTOCOL=file bash tests/test_pluginmgr.sh [M3]     M3: a default build to start from (built when missing)
#
# Needs M31_ROOT and LANGC, and the dependencies in .m31-deps (any build leaves them there) or $M3_DEPS_DIR. It builds
# m3 four times (five without M3): run it under heavy. tests/test.sh sources this file, which then runs itself.
if [ "${BASH_SOURCE[0]}" != "$0" ]; then
    if out=$(GIT_ALLOW_PROTOCOL=file LANGC="$LANGC" bash tests/test_pluginmgr.sh "$WORK/m3" 2>&1); then
        note "$(printf '%s\n' "$out" | tail -1)"
    else
        bad "test_pluginmgr.sh" "$(printf '%s\n' "$out" | tail -30)"
    fi
    if out=$(LANGC="$LANGC" python3 tests/plugins_pty.py --only oot_install --m3 "$WORK/m3" 2>&1); then
        note "oot_install: $(printf '%s\n' "$out" | tail -1)"
    else
        bad "plugins_pty.py --only oot_install" "$(printf '%s\n' "$out" | tail -30)"
    fi
    return 0
fi
set -uo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD
: "${M31_ROOT:?set M31_ROOT (eval \"\$(./dev env)\")}"
LANGC=${LANGC:-./m31c}
LANGC=$(cd "$(dirname "$LANGC")" && pwd)/$(basename "$LANGC")
export M31_ROOT LANGC GIT_ALLOW_PROTOCOL=file

# the real configuration must be the same afterwards
real_state() { ls -ldn --time-style=full-iso "$REAL_CONFIG" 2>/dev/null || ls -ldnT "$REAL_CONFIG" 2>/dev/null || echo absent; }
REAL_CONFIG=${XDG_CONFIG_HOME:-$HOME/.config}/m3
before_config=$(real_state)

PM=$ROOT/tmp/pm
rm -rf "$PM"
mkdir -p "$PM/bin" "$PM/home" "$PM/tmp" "$PM/config/m3"
watcher=""
cleanup() {
    [ -z "$watcher" ] || kill "$watcher" 2>/dev/null
    rm -rf "$PM"
}
trap cleanup EXIT
fail=0
ok() { printf 'ok   %s\n' "$1"; }
bad() { printf 'FAIL %s\n' "$1"; [ $# -lt 2 ] || printf '%s\n' "$2" | sed 's/^/     /'; fail=$((fail + 1)); }
check() { local name=$1; shift; if "$@"; then ok "$name"; else bad "$name" "${out:-}"; fi; }
sum() { { sha256sum "$1" 2>/dev/null || shasum -a 256 "$1"; } | cut -d' ' -f1; }
builds() { if [ -f "$XDG_CACHE_HOME/m3/builds.log" ]; then grep -c '^build ' "$XDG_CACHE_HOME/m3/builds.log"; else echo 0; fi; }

deps=${M3_DEPS_DIR:-$ROOT/.m31-deps}
m3=$PM/bin/m3
if [ -x "${1:-}" ]; then
    cp "$1" "$m3"
else
    bash scripts/build.sh -o "$m3" > "$PM/build.log" 2>&1 || { grep -v '^warning' "$PM/build.log" | tail; echo "cannot build m3"; exit 1; }
fi
[ -d "$deps" ] || { echo "no dependencies at $deps: build m3 once, or set M3_DEPS_DIR"; exit 1; }
pin=$(sed -n 's/^ *M31_REF: *\(v[0-9.]*\) *$/\1/p' .github/workflows/test.yml | head -1)
version=$(awk '$1 == "version" { print $2 }' deps)

# pyte may be in the real user's site directory
export PYTHONPATH=$(python3 -m site --user-site 2>/dev/null)${PYTHONPATH:+:$PYTHONPATH}
export HOME=$PM/home XDG_CONFIG_HOME=$PM/config XDG_CACHE_HOME=$PM/cache XDG_STATE_HOME=$PM/state TMPDIR=$PM/tmp
export GIT_CONFIG_NOSYSTEM=1
MIRRORS=$PM/mirrors
mkdir -p "$MIRRORS"
. tests/fixtures/mirrors.sh
. tests/fixtures/sdk_mirror.sh
mirror_m3 "v$version" > /dev/null
hello_sha=$(mirror hello tests/fixtures/plugins/hello)
greeter_sha=$(mirror greeter tests/fixtures/plugins/greeter v1)
broken_sha=$(mirror broken tests/fixtures/plugins/broken)
crasher_sha=$(mirror crasher tests/fixtures/plugins/crasher)
export M3_SOURCE_URL=$(mirror_url m3) M3_DEPS_DIR=$deps
toml=$XDG_CONFIG_HOME/m3/plugins.toml
lock=$XDG_CONFIG_HOME/m3/m3.lock

# config HELLO_ENABLED: hello from a pinned commit, greeter from a tag
config() {
    cat > "$toml" <<TOML
starters = ["default"]

[[plugin]]
name = "hello"
source = "$(mirror_url hello)"
rev = "$hello_sha"
enabled = $1

[[plugin]]
name = "greeter"
source = "$(mirror_url greeter)"
tag = "v1"
enabled = $1
[plugin.options]
greeting = "hi there"
TOML
}

# --- a config error names the line and touches nothing
first=$(sum "$m3")
printf 'starters = ["default"]\n[[plugin]]\nnane = "x"\n' > "$toml"
out=$("$m3" --plugin-sync 2>&1); status=$?
check "a config error fails" [ "$status" = 1 ]
case "$out" in *"plugins.toml:3: unknown key 'nane'"*) ok "and names the line" ;; *) bad "config error text" "$out" ;; esac

# --- the default bundle: nothing is built, and not even the sources of m3 are fetched
printf 'starters = ["default"]\n' > "$toml"
out=$("$m3" --plugin-sync 2>&1); status=$?
case "$status $out" in "0 "*"no rebuild"*) ok "the default bundle: no rebuild" ;; *) bad "default bundle" "$out" ;; esac
check "no build" [ "$(builds)" = 0 ]
check "no clone of m3" [ ! -e "$XDG_CACHE_HOME/m3/src" ]
check "the binary is the same" [ "$(sum "$m3")" = "$first" ]
check "the lock names the m31 release without a clone" grep -q "^m31 = \"$pin\"$" "$lock"
printf 'starters = ["nope"]\n' > "$toml"
out=$("$m3" --plugin-sync 2>&1)
case "$out" in *"no such starter: nope"*) ok "an unknown starter is named" ;; *) bad "unknown starter" "$out" ;; esac

# --- the starters lsp, git and ui stand for plugins (tests/t_pkgcfg.m31 covers how the config expands them)
for starter in lsp git ui; do
    out=$(grep -o "\"starter:$starter [a-z_,]*\"" ext/MED_ext_enabled.m31 | tr -d '"' | cut -d' ' -f2)
    resolved=$(bash scripts/plugins.sh resolve --profile "$starter" 2>&1 | tr '\n' ',')
    check "starter $starter: ${resolved%,}" [ -n "$out" -a "$out," = "$resolved" ]
done

# --- install two plugins from outside the tree, with the m31 SDK fetched from a release directory
sdk_url=$(sdk_mirror "$M31_ROOT" "$pin") || { bad "sdk_mirror"; exit 1; }
config true
( while :; do [ -x "$m3" ] || echo missing >> "$PM/missing"; done ) & watcher=$!
out=$(env -u M31_ROOT -u LANGC M31_SDK_URL="$sdk_url" "$m3" --plugin-sync 2>&1); status=$?
kill "$watcher" 2>/dev/null; wait "$watcher" 2>/dev/null; watcher=""
check "m3 --plugin-sync exits 0" [ "$status" = 0 ]
check "the SDK was fetched into the cache" [ -x "$XDG_CACHE_HOME/m3/src/v$version/tmp/sdk/m31-$pin/m31c" ]
case "$out" in *"fetch_sdk: $sdk_url/$pin/"*) ok "from M31_SDK_URL" ;; *) bad "SDK address" "$out" ;; esac
check "the binary's path was never missing" [ ! -e "$PM/missing" ]
listed=$("$m3" --list-plugins | cut -f1 | tr '\n' ' ')
case "$listed" in *"hello greeter "*) ok "--list-plugins has hello and greeter" ;; *) bad "--list-plugins: $listed" "$out" ;; esac
check "m3.prev is the old binary" [ "$(sum "$m3.prev")" = "$first" ]
check "the lock pins greeter's commit" grep -q "^rev = \"$greeter_sha\"$" "$lock"
check "the lock pins hello's commit" grep -q "^rev = \"$hello_sha\"$" "$lock"
check "the lock names the m3 tag" grep -q "^m3 = \"v$version\"$" "$lock"
check "the lock names the m31 release" grep -q "^m31 = \"$pin\"$" "$lock"
check "one build" [ "$(builds)" = 1 ]
second=$(sum "$m3")
cp "$lock" "$PM/lock.first"

# --- nothing changed, then only a toggle: no build
out=$("$m3" --plugin-sync 2>&1); status=$?
case "$status $out" in "0 "*"no rebuild"*) ok "a second sync: no rebuild" ;; *) bad "second sync" "$out" ;; esac
check "the lock is written again with the same bytes" cmp -s "$lock" "$PM/lock.first"
config false
out=$("$m3" --plugin-sync 2>&1); status=$?
case "$status $out" in "0 "*"no rebuild"*) ok "enabled = false: no rebuild" ;; *) bad "toggle sync" "$out" ;; esac
check "still one build" [ "$(builds)" = 1 ]
check "the binary is untouched" [ "$(sum "$m3")" = "$second" ]
if python3 -c 'import pyte' 2>/dev/null; then
    if out=$(python3 tests/pluginmgr_pty.py "$m3" "$toml" 2>&1); then ok "$(printf '%s\n' "$out" | tail -1)"; else bad "pluginmgr_pty" "$out"; fi
else
    echo "skip pluginmgr_pty: pyte is not installed"
fi

# --- a plugin that m3 refuses: the smoke test keeps the old binary
config true
printf '\n[[plugin]]\nname = "broken"\nsource = "%s"\nrev = "%s"\n' "$(mirror_url broken)" "$broken_sha" >> "$toml"
out=$("$m3" --plugin-sync 2>&1); status=$?
check "a failed smoke test exits 1" [ "$status" = 1 ]
case "$out" in *"broken was refused"*) ok "and says why" ;; *) bad "smoke test text" "$out" ;; esac
check "the old binary stays" [ "$(sum "$m3")" = "$second" ]
check "and so does the lock" cmp -s "$lock" "$PM/lock.first"
check "two builds" [ "$(builds)" = 2 ]
if python3 -c 'import pyte' 2>/dev/null; then
    if out=$(python3 tests/pluginmgr_pty.py "$m3" --status "broken was refused" 2>&1); then ok ":PluginStatus shows the error"; else bad ":PluginStatus" "$out"; fi
fi

# --- a plugin that compiles and registers, and crashes when it is activated: the same
config true
printf '\n[[plugin]]\nname = "crasher"\nsource = "%s"\nrev = "%s"\n' "$(mirror_url crasher)" "$crasher_sha" >> "$toml"
out=$("$m3" --plugin-sync 2>&1); status=$?
check "a plugin that crashes at the start fails the smoke test" [ "$status" = 1 ]
case "$out" in *"index out of range"*"cannot open a file"*) ok "and the message has the crash" ;; *) bad "crash text" "$out" ;; esac
check "the old binary stays" [ "$(sum "$m3")" = "$second" ]
check "and so does the lock" cmp -s "$lock" "$PM/lock.first"
check "nothing is left beside the binary" [ -z "$(find "$PM/bin" -name '.m3*' -o -name '*.swap*')" ]

# --- rollback, and back again
out=$("$m3" --plugin-rollback 2>&1); status=$?
check "--plugin-rollback exits 0" [ "$status" = 0 ]
check "it restores the first binary" [ "$(sum "$m3")" = "$first" ]
out=$("$m3" --plugin-rollback 2>&1)
check "a second rollback undoes it" [ "$(sum "$m3")" = "$second" ]
if python3 -c 'import pyte' 2>/dev/null; then
    if out=$(python3 tests/pluginmgr_pty.py "$m3" --rollback 2>&1); then ok ":PluginRollback, twice in one session"; else bad ":PluginRollback" "$out"; fi
    check "and the binary is the same again" [ "$(sum "$m3")" = "$second" ]
fi
config true
out=$("$m3" --plugin-sync 2>&1)
case "$out" in *"no rebuild"*) ok "and the binary still has its receipt" ;; *) bad "sync after two rollbacks" "$out" ;; esac

# --- update: hello follows its default branch, greeter its tag; the lock holds hello until it is asked to move
grep -v '^rev = ' "$toml" > "$toml.new" && mv "$toml.new" "$toml"
next_sha=$(mirror_commit hello MEDX_hello.m31 '// the next version')
out=$("$m3" --plugin-sync 2>&1)
case "$out" in *"no rebuild"*) ok "a new commit alone changes nothing" ;; *) bad "sync after a new commit" "$out" ;; esac
check "the lock still holds the old commit" grep -q "^rev = \"$hello_sha\"$" "$lock"
before=$(builds)
out=$("$m3" --plugin-update 2>&1); status=$?
check "--plugin-update exits 0" [ "$status" = 0 ]
check "it rewrites hello's pin" grep -q "^rev = \"$next_sha\"$" "$lock"
check "greeter's tag has not moved" grep -q "^rev = \"$greeter_sha\"$" "$lock"
check "with one build" [ "$(builds)" = "$((before + 1))" ]
check "hello is built at the new commit" [ "$(git -C "$XDG_CACHE_HOME/m3/plugins/hello" rev-parse HEAD)" = "$next_sha" ]
out=$("$m3" --plugin-update 2>&1)
case "$out" in *"no rebuild"*) ok "a second update: no rebuild" ;; *) bad "second update" "$out" ;; esac
cp "$lock" "$PM/lock.updated"
mv "$MIRRORS/greeter.git" "$MIRRORS/gone.git"
out=$("$m3" --plugin-update 2>&1); status=$?
check "a repository that is gone fails the update" [ "$status" = 1 ]
check "and leaves the lock" cmp -s "$lock" "$PM/lock.updated"
mv "$MIRRORS/gone.git" "$MIRRORS/greeter.git"
if python3 -c 'import pyte' 2>/dev/null; then
    if out=$(python3 tests/pluginmgr_pty.py "$m3" --screen 2>&1); then ok "the <Space>ps screen, and :PluginUpdate"; else bad "<Space>ps" "$out"; fi
fi

export HOME=
check "the real configuration is unchanged" [ "$(real_state)" = "$before_config" ]
# the binary and the one before it (bin/) are as big as the default build is; the manager's own files are counted
out=$(du -m -d 3 "$PM" | sort -rn | head -12)
size=$(( $(du -sm "$PM" | cut -f1) - $(du -sm "$PM/bin" | cut -f1) ))
check "at most 60 MB under tmp/pm beside the binaries (it is $size)" [ "$size" -le 60 ]
[ "$fail" = 0 ] || { echo "pluginmgr: $fail failed"; exit 1; }
echo "pluginmgr: ok"
