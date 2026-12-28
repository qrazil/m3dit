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
    # several cursors, :checktime! and the documentation panel of the completion popup
    if out=$(python3 tests/cursors_pty.py "$WORK/m3" 2>&1); then
        note "cursors_pty: $(printf '%s\n' "$out" | tail -1)"
    else
        bad "cursors_pty" "$(printf '%s\n' "$out" | tail -30)"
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

# the perf budgets (bench/budgets.toml) are checked, and a missed one fails (docs/NORTH-STAR.md section 7);
# bench/compare.py passes a baseline against itself and fails a 2x regression; the ratio guards pass the baseline
if command -v python3 >/dev/null 2>&1 && python3 -c 'import tomllib' 2>/dev/null; then
    base=bench/baseline/0.32.2.json
    # that version wrote more bytes than the budgets of today allow (met since C12 of plan core-1.0), and was timed without the
    # clock held up: its own limits
    old=(--set one-cell-bytes=200 --set scroll-bytes-per-frame=1700 --set key-first-byte-p50=5 --set key-first-byte-p99=8 --set startup-1k=0.06)
    if out=$(python3 bench/uxperf.py --check-budgets --summary "$base" "${old[@]}" 2>&1) &&
        printf '%s\n' "$out" | grep -q 'waived until m31' &&
        printf '%s\n' "$out" | grep -q '| plugin-cost-key-p99 | default vs core | - | .* | not in this summary' &&
        printf '%s\n' "$out" | grep -qx 'budgets: 0 failed'; then
        note "uxperf --check-budgets passes $base (waived budgets reported, plugin-cost ones not in a stored summary)"
    else
        bad "uxperf --check-budgets on $base" "$out"
    fi
    if out=$(python3 bench/uxperf.py --check-budgets --summary "$base" "${old[@]}" --set key-first-byte-p50=0.1 2>&1); then
        bad "uxperf --check-budgets passed with a 0.1 ms p50 budget" "$out"
    elif printf '%s\n' "$out" | grep -q '| key-first-byte-p50 | l (one cell right) | .* | MISSED |' &&
        printf '%s\n' "$out" | grep -qx 'budgets: 4 failed'; then
        note "uxperf --check-budgets fails a missed budget"
    else
        bad "uxperf --check-budgets named the wrong budgets" "$out"
    fi
    # the plugin-cost budgets: default minus core from two legs; a missing core leg is NOT MEASURED, a cost over a limit MISSED
    if out=$(python3 - <<'PY' 2>&1
import io, os, sys
sys.path.insert(0, "bench")
import budgets as b
items = ["j (one line down)", "l (one cell right)", "w (word)", "type a char (insert x)"]
budgets, _ = b.load()
# (the numbers below are for these limits, whatever the file has today)
b.override(budgets, ["plugin-cost-startup=10", "plugin-cost-key-p99=1", "plugin-cost-rss=1.1"])
def leg(p99, startup, rss):
    return {"uxperf": {"80x24": {"key": {i: {"first_byte_p99_ms": p99} for i in items}}},
            "bench": {"results": {"startup 1k lines (s, median)": {"m3": startup},
                                  "peak RSS 100000 lines + 1000 edits (MB)": {"m3": rss}}}}
core = leg(2.0, 0.020, 50.0)
cost = lambda default: dict(leg(0, 0, 0), plugincost=b.plugin_cost(budgets, "m3.m31", default, core, 100000))
only = [x for x in budgets if x["source"] == "plugincost"]
def run(summary):
    out = io.StringIO()
    return b.check(only, summary, out), out.getvalue()
fails, text = run(cost(leg(2.5, 0.025, 53.0)))
assert fails == 0, text
fails, text = run(cost(leg(3.5, 0.035, 60.0)))
assert fails == 3 and text.count("MISSED") == 3, text
fails, text = run(dict(leg(0, 0, 0), plugincost=b.plugin_cost(budgets, "m3.m31", leg(2.5, 0.025, 53.0), None, 100000)))
assert fails == 3 and text.count("NOT MEASURED") == 3, text
# the ABBA start-up rounds win over the bench legs: per-round differences 5, 4 and 20 ms have the median 5 ms
rounds = [[0.030, 0.025, 0.025, 0.030], [0.040, 0.036, 0.036, 0.040], [0.080, 0.060, 0.060, 0.080]]
summary = dict(leg(0, 0, 0), plugincost=b.plugin_cost(budgets, "m3.m31", leg(2.5, 0.090, 53.0), core, 100000, rounds))
assert summary["plugincost"]["startup_delta_ms"] == 5.0, summary["plugincost"]
assert run(summary)[0] == 0
# a missed key p99 is measured twice more (3.5 - 2 = 1.5 ms, then 0.5 ms twice): the median passes; one within the limit is not
calls = []
def fake_ux(binary, size, sections, out, runs):
    calls.append(binary)
    return leg(2.5 if binary == "m3.m31" else 2.0, 0, 0)["uxperf"]["80x24"]
b.run_ux = fake_ux
deltas = b.key_delta_rounds(budgets, "m3.m31", "core", leg(3.5, 0, 0), core, 1, ".")
assert deltas == [1.5, 0.5, 0.5] and len(deltas) == 3 and len(calls) == 4, deltas
assert b.key_delta_rounds(budgets, "m3.m31", "core", leg(2.5, 0, 0), core, 1, ".") == []
print("ok")
PY
    ); then
        note "bench/budgets.py: the plugin-cost budgets pass a cheap plugin set, miss a dear one, fail without a core leg"
    else
        bad "bench/budgets.py plugin-cost budgets" "$out"
    fi
    # a 2x regression: one run whose numbers are the baseline's middle run, two of them doubled
    python3 - "$base" "$WORK/regressed.json" <<'PY'
import json, statistics, sys
doc = json.load(open(sys.argv[1]))
runs = [doc] + doc.get("repeats", [])
def middle(get):
    values = []
    for r in runs:
        try:
            values.append(get(r))
        except (KeyError, TypeError):      # a repeat may cover only some sections (bench/baseline.py add)
            pass
    return statistics.median(values)
w = lambda r: r["uxperf"]["80x24"]["key"]["w (word)"]["first_byte_p50_ms"]
edits = lambda r: r["bench"]["results"]["1000 edits (s)"]["m3"]
new = dict(doc)
new.pop("repeats", None)
new["uxperf"] = json.loads(json.dumps(doc["uxperf"]))
new["bench"] = json.loads(json.dumps(doc["bench"]))
new["uxperf"]["80x24"]["key"]["w (word)"]["first_byte_p50_ms"] = 2 * middle(w)
new["bench"]["results"]["1000 edits (s)"]["m3"] = 2 * middle(edits)
json.dump(new, open(sys.argv[2], "w"))
PY
    if out=$(python3 bench/compare.py "$base" "$base" 2>&1) && ! printf '%s\n' "$out" | grep -q warning; then
        note "compare.py: a baseline (with its repeats) does not regress against itself"
    else
        bad "compare.py $base $base" "$(printf '%s\n' "$out" | tail -5)"
    fi
    if out=$(python3 bench/compare.py "$base" "$WORK/regressed.json" 2>&1); then
        bad "compare.py passed a 2x regression" "$(printf '%s\n' "$out" | tail -5)"
    elif printf '%s\n' "$out" | grep -q '80x24 key: w (word) first_byte_p50_ms .* REGRESSED' &&
        printf '%s\n' "$out" | grep -q 'bench: 1000 edits (s) .* REGRESSED' &&
        printf '%s\n' "$out" | grep -q ', 2 regressed'; then
        note "compare.py fails a 2x regression (over 10 % above the worst baseline run)"
    else
        bad "compare.py named the wrong regressions" "$(printf '%s\n' "$out" | grep -e REGRESSED -e '^compare')"
    fi
    # several NEW files of one binary: the best run counts, so a slow run next to a normal one passes
    if out=$(python3 bench/compare.py "$base" "$WORK/regressed.json" "$base" 2>&1) &&
        printf '%s\n' "$out" | grep -q ', 0 regressed'; then
        note "compare.py takes the best of several NEW files"
    else
        bad "compare.py BASE SLOW NORMAL failed" "$(printf '%s\n' "$out" | grep -e REGRESSED -e '^compare')"
    fi
    if out=$(python3 bench/compare.py "$base" "$WORK/regressed.json" "$WORK/regressed.json" 2>&1); then
        bad "compare.py passed two runs of a 2x regression" "$(printf '%s\n' "$out" | tail -5)"
    elif printf '%s\n' "$out" | grep -q ', 2 regressed' && ! printf '%s\n' "$out" | grep -q 'NEW is one run'; then
        note "compare.py fails a 2x regression seen in every NEW run"
    else
        bad "compare.py on two regressed runs" "$(printf '%s\n' "$out" | grep -e REGRESSED -e '^compare')"
    fi
    # bench fixtures never sit in a work tree (m3 would show the branch and the finder would list the repository)
    if out=$(cd bench && python3 -c 'import fixture_dir as f, sys; sys.exit(0 if f.in_work_tree(".") and not f.in_work_tree("/") else 1)' 2>&1); then
        note "bench/fixture_dir.py tells a work tree from a plain directory"
    else
        bad "bench/fixture_dir.py in_work_tree" "$out"
    fi
    if out=$(python3 bench/compare.py ratios "$base" 2>&1); then
        note "compare.py ratios: the m3/nvim guards pass $base"
    else
        bad "compare.py ratios $base" "$out"
    fi
fi

# the docs agree with each other and with the code (docs/NORTH-STAR.md section 8); a fixture with known drift must fail
if command -v python3 >/dev/null 2>&1; then
    if out=$(python3 scripts/check_docs.py 2>&1); then
        note "check_docs.py: the docs are consistent"
    else
        bad "check_docs.py" "$out"
    fi
    # the stale-claim rules catch every fixture of tests/fixtures/check_docs, and the real docs give 0 findings
    if out=$(python3 scripts/check_docs.py --self-test 2>&1) && printf '%s\n' "$out" | grep -q 'check_docs --self-test: ok'; then
        note "check_docs.py --self-test: every stale-claim fixture is caught"
    else
        bad "check_docs.py --self-test" "$out"
    fi
    # every pub function of the API is in docs/EXTENSIONS.md (docs/NORTH-STAR.md section 8 row 8)
    if out=$(python3 scripts/check_docs.py --api 2>&1) && printf '%s\n' "$out" | grep -q '^check_docs --api: [0-9]* of [0-9]* pub functions'; then
        note "check_docs.py --api: $(printf '%s\n' "$out" | tail -n 1 | sed 's/^check_docs --api: //')"
    else
        bad "check_docs.py --api" "$out"
    fi
    # every message has one form, and the manual names every ex command and option (section 8 row 12)
    for script in check_messages.py "gen_man.py --check"; do
        if out=$(python3 scripts/$script 2>&1); then
            note "$script: $(printf '%s\n' "$out" | tail -n 1)"
        else
            bad "$script" "$(printf '%s\n' "$out" | tail -20)"
        fi
    done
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
