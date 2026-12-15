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

# bench/profile.sh's static counts read the emitted C right (docs/PERF-ATTRIBUTION.md), and its sampler compiles
if command -v python3 >/dev/null 2>&1; then
    out=$(python3 bench/profile.py --anatomy summary --c tests/fixtures/prof_anatomy.c 2>&1)
    if printf '%s\n' "$out" | grep -qx 'emitted functions: 2, static: 0, external linkage: 2' &&
        printf '%s\n' "$out" | grep -qx 'rt_stack_check: 2' &&
        printf '%s\n' "$out" | grep -qx 'direct calls: 1' &&
        printf '%s\n' "$out" | grep -qx 'allocation sites: 2, of them boxed enums: 1 (1 Option/Result)' &&
        printf '%s\n' "$out" | grep -qx 'heap types: 3, of them boxed enums: 2 (1 with no reference payload, boxed for size)'; then
        note "profile.py anatomy counts tests/fixtures/prof_anatomy.c"
    else
        bad "profile.py anatomy on tests/fixtures/prof_anatomy.c" "$out"
    fi
fi
if command -v cc >/dev/null 2>&1 && [ "$(uname -s)" = Linux ]; then
    if out=$(cc -O2 -Wall -Wextra -Werror -o "$WORK/perf_sampler" bench/perf_sampler.c 2>&1); then
        note "bench/perf_sampler.c compiles"
    else
        bad "bench/perf_sampler.c does not compile" "$out"
    fi
fi

# the docs agree with each other and with the code (docs/NORTH-STAR.md section 8); a fixture with known drift must fail
if command -v python3 >/dev/null 2>&1; then
    if out=$(python3 scripts/check_docs.py 2>&1); then
        note "check_docs.py: the docs are consistent"
    else
        bad "check_docs.py" "$out"
    fi
    if out=$(python3 scripts/check_docs.py tests/fixtures/docs_bad 2>&1); then
        bad "check_docs.py passed tests/fixtures/docs_bad" "$out"
    elif printf '%s\n' "$out" | grep -q 'DAILY-DRIVER.md:5: stale (quickfix-c)' &&
        printf '%s\n' "$out" | grep -q 'DAILY-DRIVER.md:6: stale (miller-declined)' &&
        printf '%s\n' "$out" | grep -q 'DAILY-DRIVER.md:7: stale (plugin-planned)' &&
        printf '%s\n' "$out" | grep -q 'the 1.0 bar has 3 numbered rows' &&
        printf '%s\n' "$out" | grep -q "state 'done'" &&
        printf '%s\n' "$out" | grep -q 'shipped v9.9.9, which has no CHANGELOG section' &&
        printf '%s\n' "$out" | grep -q 'ROADMAP.md: the first lines must name NORTH-STAR.md' &&
        printf '%s\n' "$out" | grep -q 'check_docs: 9 finding(s)' &&
        ! printf '%s\n' "$out" | grep -q -e 'OLD-REVIEW' -e 'DAILY-DRIVER.md:10'; then
        note "check_docs.py fails tests/fixtures/docs_bad with the expected findings"
    else
        bad "check_docs.py named the wrong findings in tests/fixtures/docs_bad" "$out"
    fi
fi
