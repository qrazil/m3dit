#!/usr/bin/env bash
# Fail a test log that hides skipped coverage behind "N passed, 0 failed".
#
#   bash scripts/check_skips.sh LOG
#
# tests/test.sh counts a part that skipped itself (no nvim, no pyte, no git, no language server) as a pass: the
# part prints "skip NAME: reason" and the summary stays green. This reads a log of tests/test.sh (./dev test writes
# tmp/test.log, scripts/prepush.sh keeps $TMPDIR/m3-prepush.log) and reports
#
#   skipped: LINE   a "skip NAME: reason" line, or a summary with a non-zero "N skipped"
#                   (an oracle's "N skipped (reason)" is a filter of its cases, such as the known divergences of
#                   tests/oracles/divergences.tsv, not a dropped part: it is not reported)
#   allowed: LINE   the same, but it names an allow-listed reason (CHECK_SKIPS_ALLOW, an extended regex;
#                   default: pyright|clangd, the real language servers that are not installed everywhere)
#   missing: PART   a part that must have run left no line at all: the nvim oracle (t_oracle_run), the pty tests
#                   (core_pty), the language-server popups (lsp_pty) or the final "N passed, N failed" summary
#
# Exit 0 when nothing was skipped or missing (allowed lines are only listed), 1 otherwise, 2 on bad usage.
# tests/test_core.sh runs it on tests/fixtures/skipped.log, which must fail.
set -euo pipefail

if [ $# -ne 1 ] || [ ! -f "$1" ]; then
    echo "usage: bash scripts/check_skips.sh LOG (a log of tests/test.sh)" >&2
    exit 2
fi
allow=${CHECK_SKIPS_ALLOW:-pyright|clangd}
# the log carries the colours of note/bad: drop them so that the patterns see plain text
text=$(sed 's/\x1b\[[0-9;]*m//g' "$1")

bad=0
while IFS= read -r line; do
    [ -n "$line" ] || continue
    if printf '%s\n' "$line" | grep -Eq -- "$allow"; then
        echo "allowed: $line"
    else
        echo "skipped: $line"
        bad=$((bad + 1))
    fi
done < <(printf '%s\n' "$text" | grep -E '(^|[[:space:]])skip [^:]+: |[^0-9][1-9][0-9]* skipped' |
    grep -Ev '[0-9]+ skipped \(' || true)

# PATTERN|NAME: a part whose result line must be in the log
for part in '(^|[[:space:]])t_oracle_run: |the nvim oracle (t_oracle_run)' \
            '(^|[[:space:]])core_pty: |the pty tests (core_pty)' \
            '(^|[[:space:]])lsp_pty: |the language-server popups (lsp_pty)' \
            '^[0-9]+ passed, [0-9]+ failed$|the summary line "N passed, N failed"'; do
    if ! printf '%s\n' "$text" | grep -Eq -- "${part%|*}"; then
        echo "missing: ${part##*|}"
        bad=$((bad + 1))
    fi
done

if [ "$bad" -gt 0 ]; then
    echo "check_skips: $bad skipped or missing part(s) in $1" >&2
    exit 1
fi
echo "check_skips: nothing skipped in $1"
