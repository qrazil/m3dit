# treesitter

Default plugin (0.33.0). A parse of the file, by [grove](https://github.com/qrazil/grove) (tree-sitter grammars in pure m31, compiled into m3),
gives colours, text objects, folds, indents and growing selections. No server and no helper program.

* **Languages.** Built in: `java` `python` `javascript` `typescript` `tsx` `m31` `c` `cpp` `lua` `json` `yaml` `toml` `markdown` `c_sharp` `go` `rust`
  `sql` `bash` `html` `css` `xml` `ini` `dockerfile` `make` `diff`. To be installed: `groovy`. In any other file the plugin does nothing.
* **Which file is what** says the editor's own detection (name, extension, `#!`, modeline, `:set filetype=`, `:set syntax=`; nvim's names, as `typescriptreact`, do too): `.bashrc` and zsh files are `bash`, `*.mk` is
  `make`, `*.yml` is `yaml`, `*.patch` is `diff`. `*.tsx` is `tsx`, and jsonc is read as `json`.
* **Languages in languages** (`injections.scm`): the code in markdown's fences, its yaml or toml front matter, css and javascript in html, shell in
  Dockerfiles and Makefiles are parsed for the rows on the screen and coloured. Text objects, folds and indents go by the language of the file.
* **Colours** over those of the built-in highlighter, which draws the first frame and everything without a tree. Marks of other plugins
  (diagnostics, search) lie over them. `:set notreesitter_highlight` leaves the rest of the plugin on.
* **Text objects** `af` `if` (function) and `ac` `ic` (class, struct), with counts for the ones further out, `.`, and in Visual mode the
  next larger one. `van` selects the syntax node around the character
  at the cursor, `an` again a larger one and `in` the smaller one again.
* **Folds** with `:set foldmethod=expr`.
* **Indents** for `=` and new lines. A line the rules have no opinion on (in a comment) stays as it is, and so does with `=` every line of a language
  without rules (`bash`, `make`, `diff`, `dockerfile`, `ini`, `markdown`); `c_sharp` goes by the editor's rule for braces.
* **`:TSInstall NAME...`** fetches a grammar and its queries at the commits of docs/GRAMMAR-LICENCES.md into `~/.local/share/m3/grammars/` and builds
  its tables there; `:TSUpdate` does so for all that are installed; `:TSInstall --rollback` takes the last of these back. Nothing is fetched unasked and
  nothing fetched is run. `:TSInfo` shows the languages and the state of the buffer.

| option | default | |
|---|---|---|
| `treesitter_highlight` | on | colours by the tree |
| `treesitter_maxfile` | 1048576 | no tree for a file with more bytes |
| `treesitter_maxline` | 10000 | no tree for a file with a longer line |
| `treesitter_source` | | a mirror for `:TSInstall` in place of `https://raw.githubusercontent.com` |

With `M3_NO_TREESITTER=1` in the environment the plugin does nothing (the golden screens are drawn so).

Parsing never holds up a key: it runs on a thread, and the plugin looks for the result with `Ctx.poll`. A new line that is typed waits 5 ms for its
indent and then gets the plain one. A text object waits 0.3 s at most, then it does nothing. `=`, and the new lines that `.`, a count, a macro or
`:normal` makes, wait 1 s at most for the whole command, so that the text does not depend on how fast the keys come; the lines after that go by the
plain rule, and a message says so.

A parse is given up after 10 s, when it takes more memory than a text of that size may, and at once when its buffer is closed. The buffer then has the
built-in colours, and is tried again 2 s after the next change. What only a closed buffer needed, its tree and grammar, is freed.

A grammar costs nothing until the first file of its language is opened; then the thread unpacks its tables (at most 90 ms, for sql; 42 for c_sharp, whose LR tables are the largest, `bench/ts_decode.sh`).

Modules: `MEDX_treesitter` (events, marks, objects), `MEDX_treesitter_engine` (grove: trees and queries), `MEDX_treesitter_layers` (languages in languages, and
which grammar is for which file), `MEDX_treesitter_work` (the thread), `MEDX_treesitter_install` (`:TSInstall`), `MEDX_treesitter_pack` (unpacks the built-in
tables), `MEDX_treesitter_data` and `data/` (these tables, made by `scripts/gen_treesitter.py` from `grammars/`). To add a built-in language that
grove has: `python3 scripts/gen_treesitter.py --copy GROVE NAME`, its name in `LANGUAGES` of that script, run it, and its rows in docs/GRAMMAR-LICENCES.md
and `grammars/NOTICE.md`. When the editor calls its files something else: `ALIASES` and `FILETYPES` in `MEDX_treesitter_layers`.

Tests: `plugins/treesitter/tests/` (`t_treesitter`, `ts_pty.py`, `ts_regress.py` with random edits).
