Fixtures for `python3 scripts/check_docs.py --self-test` (tests/test_core.sh runs it).

One file per stale-claim rule, named RULE.md after the rule id in scripts/check_docs.py. A line that starts with "bad: "
must be reported as RULE; a line that starts with "ok: " must not be reported at all (history, a move, or a different
subject). Other lines are comments. These files sit outside docs/, so the normal check never reads them.
