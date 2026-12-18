# sourced by tests/test.sh when the terminal plugin is built in: t_vt is the screen model; terminal_pty.py drives the plugin in
# a real m3 in a pty (the float and its toggle, the splits, one float per project, :Terms, :TermSend, keys during a flood, no
# process left after quit); the e2e scenario terminal_pane and the core_pty scenario terminal_plugin drive the buffer terminal.
# The numbers under a flood are bench/termbench.py --check (bench/budgets.toml), not part of the suite: they need a quiet machine.
unit t_vt plugins/terminal/tests/t_vt.m31
if [ ! -x "$WORK/m3" ]; then
    build m3 m3.m31
fi
if [ -x "$WORK/m3" ]; then
    if out=$(python3 plugins/terminal/tests/terminal_pty.py "$WORK/m3" 2>&1); then
        note "terminal_pty: $(printf '%s\n' "$out" | tail -1)"
    else
        bad "terminal_pty" "$(printf '%s\n' "$out" | tail -25)"
    fi
fi
