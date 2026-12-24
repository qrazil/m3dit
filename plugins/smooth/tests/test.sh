# sourced by tests/test.sh when the smooth plugin is built in.
#
#   t_smooth_motion   unit checks of the scroll scheduler, the pacer and the colour blends, with a made-up clock
#   t_smooth          the plugin in the App: its options, a scroll on its way, the ways to have it at once
#   smooth_pty.py     the pty property: an animation never changes the final screen, intermediate frames are consistent, kill
#                     switches work
unit t_smooth_motion plugins/smooth/tests/t_smooth_motion.m31
unit t_smooth plugins/smooth/tests/t_smooth.m31
if [ -x "$WORK/m3" ]; then
    if out=$(python3 plugins/smooth/tests/smooth_pty.py "$WORK/m3" 2>&1); then
        note "smooth_pty: $(printf '%s\n' "$out" | tail -1)"
    else
        bad "smooth_pty" "$(printf '%s\n' "$out" | tail -25)"
    fi
fi
