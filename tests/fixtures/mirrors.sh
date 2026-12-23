# sourced by tests that need git remotes without a network: bare repositories under $MIRRORS, cloned through file://.
#
#   MIRRORS=DIR                     set by the test; the test removes it (its cleanup trap)
#   mirror NAME DIR [TAG]           $MIRRORS/NAME.git holds the files of DIR in one commit (tagged TAG); prints the commit
#   mirror_commit NAME FILE TEXT    one more commit on $MIRRORS/NAME.git that appends TEXT to FILE; prints it
#   mirror_url NAME                 its file:// address
#   mirror_m3 TAG                   $MIRRORS/m3.git: the parts of this work tree (as it is, committed or not) a build needs

mirror_url() { printf 'file://%s/%s.git\n' "$MIRRORS" "$1"; }

mirror() {
    local name=$1 from=$2 tag=${3:-} work=$MIRRORS/.work-$1
    rm -rf "$work"
    mkdir -p "$work"
    cp -R "$from/." "$work/"
    git -C "$work" init -q
    git -C "$work" add -A -f
    git -C "$work" -c user.name=test -c user.email=test@example.invalid -c commit.gpgsign=false commit -q -m "$name"
    [ -z "$tag" ] || git -C "$work" tag "$tag"
    rm -rf "$MIRRORS/$name.git"
    git clone -q --bare "$work" "$MIRRORS/$name.git"
    git -C "$work" rev-parse HEAD
    rm -rf "$work"
}

mirror_commit() {
    local name=$1 work=$MIRRORS/.work-$1
    rm -rf "$work"
    git clone -q "$MIRRORS/$name.git" "$work"
    printf '%s\n' "$3" >> "$work/$2"
    git -C "$work" -c user.name=test -c user.email=test@example.invalid -c commit.gpgsign=false commit -q -a -m "$name: next"
    git -C "$work" push -q origin HEAD
    git -C "$work" rev-parse HEAD
    rm -rf "$work"
}

mirror_m3() {
    local tree=$MIRRORS/.tree entry
    rm -rf "$tree"
    mkdir -p "$tree/.github/workflows"
    for entry in deps deps.lock m3.m31 engine ext ui themes plugins scripts; do
        cp -R "$entry" "$tree/"
    done
    cp .github/workflows/test.yml "$tree/.github/workflows/"
    mirror m3 "$tree" "$1"
    rm -rf "$tree"
}
