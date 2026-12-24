# snippets

Default plugin. Snippets in the format of the Language Server Protocol and VS Code.

| what | how |
|---|---|
| your own snippets | `snippets.json` and `snippets/LANGUAGE.json` beside the keymap file (`~/.config/m3/`), as VS Code writes them; read at start-up |
| expand | the prefix, then `<Tab>` in Insert mode; or CTRL-Space, which lists them in the completion popup |
| go on, go back | `<Tab>` and `<S-Tab>`, while a snippet is active. A placeholder is selected in Select mode: typing replaces it |
| the language server's snippets | they come from the completion popup and expand through the service `snippet.expand` |

Known: `$1`, `${1:default}`, nested placeholders, mirrors, `${1|a,b|}` (the first is put in), `${1/regex/format/flags}`, `$0`, and the `TM_`, `CURRENT_`,
`RANDOM`, `UUID` and `CLIPBOARD` variables. Expansion and jumps follow nvim's `vim.snippet`. A snippet ends when the cursor leaves it, at undo, or with a key typed at `$0`.

Built on `Registry.did_follower`, `Ctx.select` and `Ctx.start_insert` (docs/EXTENSIONS.md 0.13). Modules: `MEDX_snippets_body` (grammar, expansion, transforms,
snippets files), `MEDX_snippets_session` (the snippet being filled in, one for each buffer).

Turn it off: `:PluginDisable snippets`, `--without snippets`, `--no-plugins`. A server's snippet then goes in as plain text.

Tests: `plugins/snippets/tests/test.sh` (unit checks, the oracle against nvim), the golden screen `snippet_expand`, `snippets_tab_select` of `tests/e2e.py`.
