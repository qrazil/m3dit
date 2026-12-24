# sourced by tests/test.sh when the miller plugin is built in: t_miller drives it through the App (the columns, the order, the icons,
# the keys of the profiles); miller_pty.py browses and opens in a real m3 in a pty; the golden screens are miller_root and
# miller_narrow_60.
unit t_miller plugins/miller/tests/t_miller.m31
if [ ! -x "$WORK/m3" ]; then
    build m3 m3.m31
fi
if [ -x "$WORK/m3" ]; then
    if out=$(python3 plugins/miller/tests/miller_pty.py "$WORK/m3" 2>&1); then
        note "miller_pty: $(printf '%s\n' "$out" | tail -1)"
    else
        bad "miller_pty" "$(printf '%s\n' "$out" | tail -25)"
    fi
fi
