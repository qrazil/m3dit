# sourced by tests/test.sh: core behaviour checked on the real binary (tests/core_pty.py; docs/CORE-STATUS.md).
if [ ! -x "$WORK/m3" ]; then
    build m3 m3.m31
fi
if [ -x "$WORK/m3" ]; then
    if out=$(python3 tests/core_pty.py "$WORK/m3" 2>&1); then
        note "core_pty: $(printf '%s\n' "$out" | tail -1)"
    else
        bad "core_pty" "$(printf '%s\n' "$out" | tail -15)"
    fi
fi

if command -v python3 >/dev/null 2>&1; then
    if out=$(python3 scripts/options_doc.py --check 2>&1); then
        note "docs/OPTIONS.md is generated from the option table"
    else
        bad "docs/OPTIONS.md" "$out"
    fi
    if out=$(python3 scripts/divergences.py --check docs/CORE-STATUS.md 2>&1); then
        note "docs/CORE-STATUS.md divergences table is generated from tests/oracles/divergences.tsv"
    else
        bad "docs/CORE-STATUS.md divergences" "$out"
    fi
fi

# a green log that dropped coverage (no nvim oracle, skipped pty and e2e scenarios) must not pass for a full run
if out=$(bash scripts/check_skips.sh tests/fixtures/skipped.log 2>&1); then
    bad "check_skips.sh passed tests/fixtures/skipped.log" "$out"
elif printf '%s\n' "$out" | grep -q 'missing: the nvim oracle' &&
    printf '%s\n' "$out" | grep -q 'skipped: .*pyte is not installed' &&
    printf '%s\n' "$out" | grep -q 'allowed: skip real_pyright' &&
    ! printf '%s\n' "$out" | grep -q 't_split_run'; then
    note "check_skips.sh fails a log with skipped coverage"
else
    bad "check_skips.sh named the wrong parts of tests/fixtures/skipped.log" "$out"
fi
# the same log with every part run and only an allow-listed skip passes
grep -v -e 'nvim not found' -e 'skipped$' -e 'pyte is not installed' tests/fixtures/skipped.log > "$WORK/full.log"
echo "ok   t_oracle_run: oracle: 900 cases, 0 failed" >> "$WORK/full.log"
if out=$(bash scripts/check_skips.sh "$WORK/full.log" 2>&1); then
    note "check_skips.sh passes a full log"
else
    bad "check_skips.sh failed a full log" "$out"
fi
