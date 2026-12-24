# bracketed

`[` and `]` pairs that walk through lists, one key letter for each kind of list.

| keys | does |
|---|---|
| `[b` `]b` / `[B` `]B` | previous, next / first, last buffer (`:bprevious` `:bnext` `:bfirst` `:blast`) |
| `[l` `]l` / `[L` `]L` | previous, next / first, last entry of the default list (`:lprev` `:lnext` `:lfirst` `:llast`; docs/LIST.md). `[q` `]q` `[Q` `]Q` are gone: there is no separate quickfix list |
| `[t` `]t` | previous, next TODO comment in the buffer (`:Todo prev`, `:Todo next`; the `todo` plugin) |
| `[h` `]h` / `[H` `]H` | previous, next / first, last git hunk (`:Hunk prev`, `:Hunk next`, `:Hunk first`, `:Hunk last`; the `git` plugin) |
| `[c` `]c` | previous, next git hunk, in the `nvim legacy` keymap only |
| `[d` `]d` | previous, next diagnostic (`:Lsp prev_diag`, `:Lsp next_diag`; the `lsp` plugin) |

Options: none. Events and commands used: none; it is a list of Normal-mode `MapSpec`s that run an ex command, and nothing runs
when it activates. A count typed before the key is ignored (as before). It was `App.did_bracketed` and two special cases in
`App.handle`; the keys are plain commands you can map yourself. The commands belong to their plugins: `wants: todo, git` wakes
those two first when they are built in, and in a build without `todo`, `git` or `lsp` only the pairs of the missing plugin do
nothing but report the unknown command (`E492`; "ext NAME is switched off" after `:PluginDisable NAME`).

Turn it off: `:PluginDisable bracketed`, `bash scripts/build.sh --without bracketed`, `--no-plugins`. Without it `[b` and
friends fall through to the engine's own `[`/`]` motions (`[(`, `[{`, `]]` ...), which are untouched.

Tests: `tests/t_bracketed.m31` (buffers, the keys go with `:PluginDisable`, a provider that is off, the which-key labels), the e2e scenario
`bracketed_and_move`, the golden screen `which_key_bracket`.
