# LSP is the bundled plugin `lsp` from 0.36.0
bad: The LSP client stays in core, behind a facade.
bad: | LSP: diagnostics, hover, definition, references, rename | done (core) |
bad: LSP is in the core, with semantic tokens and format-on-save.
bad: The LSP completion popup lives in core.
ok: The LSP client moves out of the core into the plugin `lsp` in 0.36.0.
ok: The LSP client was in core until 0.36.0.
ok: | LSP client | BUNDLED PLUGIN `lsp` | done, in `ui/MED_lsp.m31` | 0.36.0 (C15) |
ok: the completion popup stays core; `lsp` adds a source.
