# search

Search the project, and replace what was found after a look at every file.

| what | how |
|---|---|
| `:Search PATTERN` | every line of the project that matches goes into the default list (docs/LIST.md) and the list opens: preview, Enter goes there, `]l` `[l` and `:ldo` walk it. `:Search!` takes the pattern literally. Without a pattern it asks for one |
| `:Replace TEXT` | goes through the files of the last search and shows each changed line before and after: `y` or Enter replaces in this file, `n` skips it, `a` replaces in this and all the others, `q` or Escape stops; `j` `k` `<C-d>` `<C-u>` scroll. Without a text it asks for one (an empty one deletes the matches) |
| `:Replace!`, `<Space>sr` (`default` profile) | asks for the pattern, then for the text, then shows the files |

**The pattern** is that of the finder's grep: the case counts only when the pattern has a capital letter, a pattern without `.*+?()[]{}|^$\` is plain
text, any other is a regular expression (one that does not compile is plain text again). As in every ex command, `|` ends the command and `"` begins a
comment: write `\|`, and give a `"` to the prompt, which takes everything as it is, blanks at either end too. **The text** may have `$1` to `$9` for the groups of a regular expression, `$0` for the match and `$$` for a dollar sign; after a
plain search it is taken as it is.

**Nothing is written.** The replacement changes buffers (a file that is not open is read into one), each as one undo step: `:wa` writes them, `u` in
a buffer takes its change back. A buffer with changes is searched as it is in the editor.

**Which files.** `rg` names them when it is installed (so `.gitignore` counts), else `git ls-files` in a repository, else a walk, which knows no `.gitignore`.
Hidden files, binary files, files over 1 MB and text that is not UTF-8 are left out. The list shows at most 10,000 lines; `:Replace` has no limit.
`rg` only names files: one matcher (`MED_util.matcher`) makes the list and the replacement, so they cannot disagree. A match is within one line.

API used (0.15.1): `Ctx.proc_spawn` and `LineReader` (`rg`, `git`), `Ctx.poll` (files are read for at most 8 ms a tick), `MED_util.matcher`, `Matcher.matches_in`
and `searchable`, `Ctx.list_set` and `list_open`, `MED_ui.prompt`, a `Float` with a `MED_ui.ListView` for the review, `Ctx.load_buffer` and
`Ctx.transaction`. `MEDX_search_rules` has the parts that need no editor.

Turn it off: `:PluginDisable search`, `--without search`, `--no-plugins` (then `:Search`, `:Replace` and `<Space>sr` do not exist).

Tests: `tests/t_search_rules.m31` (matches, replacement text, the file list), `tests/t_search.m31` (through the App: three files replaced as in
`tests/fixtures/after`, `u` back to `tests/fixtures/before`, skipping, unwritten buffers, the prompts), the golden screen `search_results`.
