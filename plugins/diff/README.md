# diff

Default plugin. Two buffers side by side with their differences, as in `nvim -d`: `:diffthis` in one window, `:diffthis` in the other.

| keys, commands | what it does |
|---|---|
| `:diffthis` | compare this buffer with the other one that said so (two at most) |
| `]c`, `[c` | the next, the previous change; with a count, and in Visual mode |
| `do`, `:[range]diffget` | take the change under the cursor (or the lines of the range) from the other buffer |
| `dp`, `:[range]diffput` | put it into the other buffer |
| `:diffoff`, `:diffoff!` | stop comparing this buffer, both |
| `:diffupdate`, `:diffupdate!` | compare again (also after `:set diffopt`); `!` reads files that changed on disk first |

The keys are there only in the buffers compared. In a new window: `:vsplit OTHER`, `:diffthis`, `<C-w>p`, `:diffthis`.

Changed lines, the changed part of a line and added lines have a background from the theme's `diff.delta` and `diff.plus`; where the other text has
more, filler lines of `-` keep equal lines beside each other. The window without the cursor shows the same place, its cursor on the line beside
yours. The marks follow every edit in either buffer. `do` and `dp` are one undo step in the buffer they change.

While buffers are compared `wrap` and `foldenable` are off (in every window: the editor has one value of each); they come back when the last one leaves the comparison.

Options: the core's `diffopt` (nvim's default when it is not set). Of its words these count: `filler`, `linematch:N`, `icase`, `iwhite`, `iwhiteeol`, `iwhiteall`, `indent-heuristic`.

How it works: `MEDX_diff_lines` runs xdiff (m31git's port) and then matches the lines inside a small hunk as nvim's linematch does. The marks are one
`Ctx.layer` in each buffer, the following window is `Registry.did_bind_windows` (docs/EXTENSIONS.md 0.14).

Not there: three buffers or more, the folds of `foldmethod=diff`, `:diffsplit`, `:diffpatch`, `m3 -d`, an operator before `]c` (`d]c`).

Turn it off: `:PluginDisable diff`, `--without diff`, `--no-plugins`.

Tests: `tests/t_diff_lines.m31` (against the recording of nvim 0.11.5 in `nvim_diff.txt`, made by `tests/record_nvim.py`), `tests/t_diff.m31`, the golden screen `diff_two_windows`.
