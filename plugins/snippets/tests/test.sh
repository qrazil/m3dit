# sourced by tests/test.sh when the snippets plugin is in the default profile.
#
#   t_snippets          the grammar, transforms, the ranges, snippets files, and the plugin on an editor: Tab, Select mode, mirrors
#   oracle_snippet.py   expansion, tabstops, mirrors and Select mode against nvim's vim.snippet (snippet_cases.txt)
unit t_snippets plugins/snippets/tests/t_snippets.m31
if ! command -v nvim >/dev/null 2>&1; then
    echo "skip snippet oracle: nvim not found"
elif build t_snippets_run plugins/snippets/tests/t_snippets_run.m31; then
    if out=$(python3 plugins/snippets/tests/oracle_snippet.py --runner "$WORK/t_snippets_run" 2>&1); then
        note "oracle_snippet: $(printf '%s\n' "$out" | tail -1)"
    else
        bad "oracle_snippet" "$(printf '%s\n' "$out" | tail -25)"
    fi
fi
