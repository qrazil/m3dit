# sourced by tests/test.sh when the lsp plugin is in the default profile.
#
#   gen_registry.sh     MEDX_lsp_registry.m31 is what servers.toml generates
#   t_lsp, t_semtok     unit checks of the protocol helpers, completion items, :Symbols, the :LspInstall registry, semantic tokens
#   t_formatter         :Formatter through the App
#   lsp_pty.py          the plugin through a pty against a scripted server (fake_lsp_complete.py): the popup (as-you-type filtering,
#                       trigger characters, resolve, documentation panel, snippets, additionalTextEdits, hostile labels, placement,
#                       cancel), incremental sync, registration, tokens, format on save; the screen the diff renderer produced
#                       equals a from-scratch redraw after every step and the popup keeps its rectangle. M3_LSP_REAL=1 adds the
#                       scenarios against real servers (pyright, clangd; skipped when missing) and the nvim cross-check.
#   lspinstall_pty.py   :LspInstall, :LspInstallInfo, :LspUninstall, offline
# (The popup itself is the editor's: tests/t_pum.m31.)
if out=$(bash plugins/lsp/gen_registry.sh --check 2>&1); then
    note "the :LspInstall registry is up to date"
else
    bad "lsp registry" "$out"
fi
unit t_lsp plugins/lsp/tests/t_lsp.m31
unit t_semtok plugins/lsp/tests/t_semtok.m31
unit t_formatter plugins/lsp/tests/t_formatter.m31
if [ ! -x "$WORK/m3" ]; then
    build m3 m3.m31
fi
if [ -x "$WORK/m3" ]; then
    for name in lsp_pty lspinstall_pty; do
        if out=$(python3 "plugins/lsp/tests/$name.py" "$WORK/m3" 2>&1); then
            note "$name: $(printf '%s\n' "$out" | tail -1)"
        else
            bad "$name" "$(printf '%s\n' "$out" | tail -25)"
        fi
    done
fi
