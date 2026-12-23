#!/usr/bin/env bash
# Fetch a pinned m31 release SDK into tmp/sdk/m31-<tag>/ (git-ignored) and print its exports.
#
#   bash scripts/fetch_sdk.sh [TAG]        TAG defaults to M31_REF in .github/workflows/test.yml (the CI pin)
#
# $M31_SDK_URL replaces https://github.com/qrazil/m31/releases/download (a mirror; file:// in the tests).
#
# Downloads https://github.com/qrazil/m31/releases/download/TAG/m31-<os>-<arch>.tar.gz (the same asset CI uses),
# extracts it into a new empty directory and checks that `m31c --version` names TAG. An SDK already in place is
# reused. Prints `export M31_ROOT=...` and `export LANGC=...` on standard output, so `eval "$(bash
# scripts/fetch_sdk.sh)"` sets up a shell; ./dev env does exactly that.
set -euo pipefail
cd "$(dirname "$0")/.."

pin=$(sed -n 's/^ *M31_REF: *\(v[0-9.]*\) *$/\1/p' .github/workflows/test.yml | head -1)
tag=${1:-${M31_VERSION:-$pin}}
case "$tag" in
    v[0-9]*) ;;
    [0-9]*) tag=v$tag ;;
    *) echo "fetch_sdk: no tag given and no M31_REF found in .github/workflows/test.yml" >&2; exit 2 ;;
esac
case "$(uname -s)-$(uname -m)" in
    Linux-x86_64) asset=m31-linux-x86_64.tar.gz ;;
    Linux-aarch64) asset=m31-linux-aarch64.tar.gz ;;
    Darwin-arm64) asset=m31-macos-arm64.tar.gz ;;
    *) echo "fetch_sdk: no m31 release asset for $(uname -s)-$(uname -m)" >&2; exit 1 ;;
esac

root=$PWD/tmp/sdk/m31-$tag
if [ ! -x "$root/m31c" ]; then
    stage=$PWD/tmp/sdk/.fetch-$tag.$$
    rm -rf "$stage"
    mkdir -p "$stage/x"
    trap 'rm -rf "$stage"' EXIT
    url=${M31_SDK_URL:-https://github.com/qrazil/m31/releases/download}/$tag/$asset
    echo "fetch_sdk: $url" >&2
    curl -fsSL --retry 3 -o "$stage/sdk.tar.gz" "$url"
    tar -C "$stage/x" -xzf "$stage/sdk.tar.gz"
    if [ ! -x "$stage/x/m31c" ] || [ ! -f "$stage/x/config.sh" ] || [ ! -d "$stage/x/runtime" ]; then
        echo "fetch_sdk: $asset does not hold m31c, config.sh and runtime/ at its top" >&2
        exit 1
    fi
    rm -rf "$root"
    mv "$stage/x" "$root"
fi
version=$("$root/m31c" --version 2>&1 | head -1)
case "$version" in
    *"${tag#v}"*) ;;
    *) echo "fetch_sdk: $root/m31c --version says '$version', expected ${tag#v}" >&2; exit 1 ;;
esac
echo "fetch_sdk: $version at $root" >&2
printf 'export M31_ROOT=%q\nexport LANGC=%q\n' "$root" "$root/m31c"
