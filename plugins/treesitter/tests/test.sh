# sourced by tests/test.sh when the treesitter plugin is built in: t_treesitter is the engine, the thread and the keys through the
# App; ts_pty.py drives the plugin in a real m3 in a pty (the first frame, edits, folds, limits, :TSInstall from a file:// mirror,
# a quit during a parse); ts_regress.py has the bugs of test round 4 and, with --fuzz, random edits of files of this repository with a
# fixed seed: the colours must be those of a fresh m3. The goldens ts_highlight_c, ts_fold_c and ts_colours_LANGUAGE are scenarios of
# tests/screen_pty.py.
unit t_treesitter plugins/treesitter/tests/t_treesitter.m31
if [ ! -x "$WORK/m3" ]; then
    build m3 m3.m31
fi
if [ -x "$WORK/m3" ]; then
    if out=$(python3 plugins/treesitter/tests/ts_pty.py "$WORK/m3" 2>&1); then
        note "ts_pty: $(printf '%s\n' "$out" | tail -1)"
    else
        bad "ts_pty" "$(printf '%s\n' "$out" | tail -40)"
    fi
    if out=$(python3 plugins/treesitter/tests/ts_regress.py "$WORK/m3" 2>&1); then
        note "$(printf '%s\n' "$out" | tail -1)"
    else
        bad "ts_regress" "$(printf '%s\n' "$out" | tail -40)"
    fi
    if out=$(python3 plugins/treesitter/tests/ts_regress.py "$WORK/m3" --fuzz bench/uxperf.py m3.m31 README.md --sessions 6 --seed 1 2>&1); then
        note "$(printf '%s\n' "$out" | tail -1)"
    else
        bad "ts_regress --fuzz" "$(printf '%s\n' "$out" | tail -40)"
    fi
fi
