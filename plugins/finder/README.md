# finder

Default plugin. What the fuzzy finder lists, and in which order files come. Design and numbers: docs/FINDER.md.

| what | how |
|---|---|
| files | `<Space>ff`, `:Files`: `rg --files`, `fd`, `git ls-files`, or a walk of its own that reads `.gitignore` |
| grep | `:Grep [TEXT]`, `<Space>sg`: `rg` as you type, or a search of its own |
| buffers, recent files, lines of the buffer | `:Buffers`, `:Recent`, the leader keys (docs/KEYMAP.md) |
| the word under the cursor | opens grep on it |
| command palette | `:Commands`, `<Enter>` on an empty `:` |
| TODO comments | the list `todos`, which the `todo` plugin opens with `:Todo` |

`<C-h>`, `<Tab>` and `<C-f>` in a list show hidden files, show ignored files and take the prompt literally.
Options: `finderscore` (the percentage), `finderhalflife` (days until a visit counts half).

The picker (prompt, ranking `ui/MED_fuzzy.m31`, keys, preview, drawing) is the core's. The plugin registers its lists with
`Registry.did_picker` and gives rows with `Ctx.picker_add` (docs/EXTENSIONS.md 0.13), runs programs with `Ctx.proc_spawn` (one at a time; a new
prompt or closing the list ends it), provides the service `file.visited` (the `session` plugin tells it of each file in front) and keeps the
visits in `$XDG_STATE_HOME/m3/frecency`. With a provider of the service `icon` each file row has its icon; without one there is no gap.

Modules: `MEDX_finder_sources` (command lines, parsers), `MEDX_finder_walk` and `MEDX_finder_ignore` (files without a program),
`MEDX_finder_grep` (search without a program), `MEDX_finder_frecency` (visits).

Turn it off: `:PluginDisable finder`, `--without finder`, `--no-plugins`. The keys, options, marks, list and theme pickers stay.

Tests: `plugins/finder/tests/test.sh` (unit programs, `finder_pty.py`, `finder_variants_pty.py`), `tests/t_picker.m31`, `t_fuzzy.m31`, the golden
screens `finder_*`, `narrow_60_finder` and `command_palette`.
