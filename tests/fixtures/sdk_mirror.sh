# sourced by tests that fetch the m31 SDK without a network: a release directory as scripts/fetch_sdk.sh expects it.
#
#   MIRRORS=DIR                 set by the test; the test removes it (its cleanup trap)
#   sdk_mirror SDK_ROOT TAG     $MIRRORS/sdk/TAG/<this platform's asset>, made from an SDK in place; prints the file:// address
#                               for M31_SDK_URL. Status 1 on a platform without an m31 release.

sdk_mirror() {
    local root=$1 tag=$2 asset
    case "$(uname -s)-$(uname -m)" in
        Linux-x86_64) asset=m31-linux-x86_64.tar.gz ;;
        Linux-aarch64) asset=m31-linux-aarch64.tar.gz ;;
        Darwin-arm64) asset=m31-macos-arm64.tar.gz ;;
        *) return 1 ;;
    esac
    mkdir -p "$MIRRORS/sdk/$tag"
    tar -C "$root" -czf "$MIRRORS/sdk/$tag/$asset" . || return 1
    printf 'file://%s/sdk\n' "$MIRRORS"
}
