# treesitter

Default plugin (0.37.0). A parse of the file, by [grove](https://github.com/qrazil/grove) (tree-sitter grammars in pure m31, compiled into m3),
gives colours, text objects, folds, indents and growing selections. No server and no helper program.

* **Languages.** Built in: `c`, `lua`, `json`. To be installed: `groovy`, `java`. In any other file the plugin does nothing.
* **Colours** over those of the built-in highlighter, which draws the first frame and everything without a tree. Marks of other plugins
  (diagnostics, search) lie over them. `:set notreesitter_highlight` leaves the rest of the plugin on.
* **Text objects** `af` `if` (function) and `ac` `ic` (class, struct), with counts for the ones further out, `.`, and in Visual mode the
  next larger one. `van` selects the syntax node around the character
  at the cursor, `an` again a larger one and `in` the smaller one again.
* **Folds** with `:set foldmethod=expr`.
* **Indents** for `=` and new lines.
* **`:TSInstall NAME...`** fetches a grammar and its queries at the commits of docs/GRAMMAR-LICENCES.md into `~/.local/share/m3/grammars/` and builds
  its tables there; `:TSUpdate` does so for all that are installed; `:TSInstall --rollback` takes the last of these back. Nothing is fetched unasked and
  nothing fetched is run. `:TSInfo` shows the languages and the state of the buffer.

| option | default | |
|---|---|---|
| `treesitter_highlight` | on | colours by the tree |
| `treesitter_maxfile` | 1048576 | no tree for a file with more bytes |
| `treesitter_maxline` | 10000 | no tree for a file with a longer line |
| `treesitter_source` | | a mirror for `:TSInstall` in place of `https://raw.githubusercontent.com` |

Parsing never holds up a key: it runs on a thread, and the plugin looks for the result with `Ctx.poll`. Only a text object or `=` waits for the first
parse of a file, 0.3 s at most, and then does without.

Modules: `MEDX_treesitter` (events, marks, objects), `MEDX_treesitter_engine` (grove: trees and queries), `MEDX_treesitter_work` (the thread),
`MEDX_treesitter_install` (`:TSInstall`), `MEDX_treesitter_pack` and `MEDX_treesitter_data` (the built-in tables, made by `scripts/gen_treesitter.py`
from `grammars/`). To add a built-in language: its files under `grammars/`, its name in `LANGUAGES` of that script, run it.

Tests: `plugins/treesitter/tests/` (`t_treesitter`, `ts_pty.py`).
