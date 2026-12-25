#!/usr/bin/env bash
# The build half of the plugin manager (docs/PLUGIN-MANAGER.md): check out the plugins at their pins, build m3 with
# them, smoke-test the result and swap it in. `m3 --plugin-sync` clones this repository at its own tag and runs this
# script from that clone; it is not meant to be typed.
#
#   bash scripts/plugin_sync.sh PLAN RESULT TARGET CACHE
#
# PLAN (tab separated; `-` stands for an empty field), written by ui/MED_pluginmgr.m31:
#   want    NAME,NAME... | -          the plugins to build
#   plugin  NAME URL TAG PIN          one that is not in this repository; PIN is a commit, looked up when it is `-`
# RESULT gets `m31 TAG`, `compiled NAME,NAME...` and `plugin NAME COMMIT` lines, only when everything worked.
# TARGET is the m3 binary to replace: the new one is built beside it, TARGET becomes TARGET.prev (a hard link, so
# TARGET is there all the time) and one rename() puts the new one in place. A failure before that changes nothing.
# CACHE/plugins/NAME are the checkouts, CACHE/sync.log the last build's output, CACHE/builds.log one line per build.
#
# M31_ROOT and LANGC choose a toolchain; without them scripts/fetch_sdk.sh fetches the pinned one ($M31_SDK_URL: a mirror). M3_DEPS_DIR
# names an existing `.m31-deps` to use instead of fetching the dependencies (offline builds). bash 3.2, BSD tools.
set -euo pipefail
[ $# -eq 4 ] || { echo "usage: plugin_sync.sh PLAN RESULT TARGET CACHE" >&2; exit 2; }
plan=$1 result=$2 target=$3 cache=$4
cd "$(dirname "$0")/.."
# the environment of whoever started m3 (a git hook, a shell with build settings) must not leak into the build
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE M3_PROFILE M3_NO_PLUGINS M3_PLUGINS M3_WITHOUT M3_PLUGIN_DIR M3_EXT M3_EXT_DIR

die() { echo "plugin_sync: $*" >&2; exit 1; }

home=$(dirname "$target")
[ -x "$target" ] || die "no m3 binary at $target"
[ -w "$home" ] || die "cannot write to $home (m3 is installed where this user may not change it)"
mkdir -p "$cache/plugins"

# one sync at a time; the lock of a process that is gone is taken over
lock=$cache/lock
if ! mkdir "$lock" 2>/dev/null; then
    holder=$(cat "$lock/pid" 2>/dev/null || true)
    if [ -n "$holder" ] && kill -0 "$holder" 2>/dev/null; then
        die "another plugin sync is running (pid $holder)"
    fi
    rm -rf "$lock"
    mkdir "$lock" || die "cannot take $lock"
fi
echo $$ > "$lock/pid"
new=$home/.m3.new.$$
trap 'rm -rf "$lock" "$new" "$new.prev" "$cache/self-test"' EXIT

# checkout NAME URL TAG PIN: CACHE/plugins/NAME at the commit; prints the commit
checkout() {
    local name=$1 url=$2 tag=$3 pin=$4 dir=$cache/plugins/$1 sha=""
    if [ -d "$dir" ] && [ "$(git -C "$dir" config --get remote.origin.url 2>/dev/null || true)" != "$url" ]; then
        rm -rf "$dir"
    fi
    if [ ! -d "$dir" ]; then
        git clone -q --no-checkout -- "$url" "$dir" >&2 || die "plugin $name: cannot clone $url"
    elif [ "$pin" = - ] || ! git -C "$dir" cat-file -e "$pin^{commit}" 2>/dev/null; then
        git -C "$dir" fetch -q --tags --force origin >&2 || die "plugin $name: cannot fetch $url"
        git -C "$dir" remote set-head origin --auto >/dev/null 2>&1 || true
    fi
    if [ "$pin" != - ]; then
        sha=$(git -C "$dir" rev-parse --verify --quiet "$pin^{commit}") || die "plugin $name: no commit $pin in $url"
    elif [ "$tag" != - ]; then
        sha=$(git -C "$dir" rev-parse --verify --quiet "refs/tags/$tag^{commit}") || die "plugin $name: no tag $tag in $url"
    else
        sha=$(git -C "$dir" rev-parse --verify --quiet "refs/remotes/origin/HEAD^{commit}") || die "plugin $name: $url has no default branch"
    fi
    git -C "$dir" checkout -q --force --detach "$sha" >&2
    git -C "$dir" clean -fdxq >&2
    [ -f "$dir/plugin.txt" ] || die "plugin $name: $url has no plugin.txt at its top"
    printf '%s\n' "$sha"
}

want="" pins="" outside=" "
while IFS=$'\t' read -r kind name url tag pin; do
    case "$kind" in
        want) [ "$name" = - ] || want=$name ;;
        plugin)
            echo "plugin $name: $url"
            sha=$(checkout "$name" "$url" "$tag" "$pin")
            echo "plugin $name: at $sha"
            pins="${pins}plugin	$name	$sha
"
            outside="$outside$name " ;;
        *) die "bad plan line: $kind" ;;
    esac
done < "$plan"
# checkouts nobody asks for any more
for dir in "$cache"/plugins/*/; do
    [ -d "$dir" ] || continue
    case "$outside" in *" $(basename "$dir") "*) ;; *) rm -rf "$dir" ;; esac
done

if [ -n "$want" ]; then
    selection=(--plugin-dir "$cache/plugins" --plugins "$want")
else
    selection=(--no-plugins)
fi
names=$(bash scripts/plugins.sh resolve "${selection[@]}") || die "the plugins do not fit together"
bash scripts/plugins.sh check-files "${selection[@]}" || die "a plugin is not well formed"
bash scripts/check_plugins.sh "$cache/plugins" || die "a plugin uses more than the extension API"

if [ -z "${M31_ROOT:-}" ] || [ -z "${LANGC:-}" ]; then
    exports=$(bash scripts/fetch_sdk.sh) || die "cannot fetch the m31 SDK"
    eval "$exports"
fi
export M31_ROOT LANGC
if [ -n "${M3_DEPS_DIR:-}" ]; then
    [ -d "$M3_DEPS_DIR" ] || die "M3_DEPS_DIR=$M3_DEPS_DIR is not a directory"
    [ -e .m31-deps ] || ln -s "$M3_DEPS_DIR" .m31-deps
else
    # build.sh links this directory into its scratch tree, so what the compiler fetches is kept for the next build
    mkdir -p .m31-deps
fi

echo "building m3 with: $(printf '%s' "${names:-none}" | tr '\n' ' ')"
printf 'build %s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" >> "$cache/builds.log"
if ! bash scripts/build.sh "${selection[@]}" -o "$new" > "$cache/sync.log" 2>&1; then
    grep -v '^warning' "$cache/sync.log" | tail -20 >&2
    die "the build failed (the whole output: $cache/sync.log)"
fi

# the smoke test: it runs, it is this version, every plugin registered (a refused one is not listed), and the editor opens
# a file with them (a plugin that compiles may still crash when it is activated)
version=$("$new" --version 2>&1 < /dev/null) || die "smoke test failed: the new binary does not run: $version"
expected=$(awk '$1 == "version" { print $2 }' deps)
case "$version" in "m3 $expected "*) ;; *) die "smoke test failed: expected m3 $expected, and got: $version" ;; esac
listed=$("$new" --list-plugins 2>&1 < /dev/null | cut -f1)
if [ "$listed" != "$names" ]; then
    for name in $names; do
        printf '%s\n' "$listed" | grep -qx "$name" || echo "plugin $name was refused by m3 (does its Spec require a plugin its plugin.txt does not name?)" >&2
    done
    die "smoke test failed: the new binary does not contain every plugin; the old one stays"
fi
mkdir -p "$cache/self-test"
printf 'one\ntwo\n' > "$cache/self-test/file.txt"
(cd "$cache/self-test" && exec "$new" --self-test file.txt) > "$cache/self-test/out" 2>&1 < /dev/null &
tester=$!
waited=0
while kill -0 "$tester" 2>/dev/null && [ "$waited" -lt 60 ]; do
    sleep 1
    waited=$((waited + 1))
done
kill -9 "$tester" 2>/dev/null && echo "no end after 60 seconds" >> "$cache/self-test/out"
status=0
wait "$tester" 2>/dev/null || status=$?
if [ "$status" != 0 ] || ! grep -q '^self-test: ok$' "$cache/self-test/out"; then
    tail -5 "$cache/self-test/out" >&2
    die "smoke test failed: the new binary cannot open a file (does a plugin crash when it is activated?); the old one stays"
fi

pin=$(sed -n 's/^ *M31_REF: *\(v[0-9.]*\) *$/\1/p' .github/workflows/test.yml | head -1)
{
    printf 'm31\t%s\n' "$pin"
    printf 'compiled\t%s\n' "$(printf '%s' "$names" | tr '\n' ',')"
    printf '%s' "$pins"
} > "$result"

# the swap: TARGET.prev is made first (a second name for the old file), then one rename() replaces TARGET
ln "$target" "$new.prev" 2>/dev/null || cp -p "$target" "$new.prev"
mv -f "$new.prev" "$target.prev"
mv -f "$new" "$target"
echo "installed $target (the old one: $target.prev)"
