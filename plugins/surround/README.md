# surround

Default plugin. The surroundings of a text (brackets, quotes, tags, calls) added, changed and taken away: a port of Tim Pope's surround.vim.

| keys | mode | what it does |
|---|---|---|
| `ys{motion}{new}`, `yss{new}` | Normal | put `{new}` around the text of the motion; around the line without its indent |
| `yS{motion}{new}`, `ySS{new}` | Normal | the same, with the surroundings on lines of their own |
| `ds{old}` | Normal | take `{old}` away |
| `cs{old}{new}`, `cS{old}{new}` | Normal | change it; `cS` puts the text on lines of its own |
| `S{new}`, `gS{new}` | Visual | around the selection; for lines `S` gives the surroundings lines of their own, for other text `gS` does |
| `<Space>sa` `sd` `sr` | Normal (`sa` Visual too) | `ys`, `ds`, `cs`, in the `nvim` and `legacy` profiles |

`{new}` is `)` or `b`, `]` or `r`, `}` or `B`, `>` or `a`; `(` `[` `{` with a space inside; a quote or another sign; `t` or `<` and a tag (`cs` keeps
its attributes unless the tag ends with `>`); `T` offers the tag taken away last; `f` or `F` and a function name; `l` and a LaTeX environment. A
space in front adds a space inside. `{old}` takes a count and a space too. `.` repeats all of it, and each command is one undo step.

Option: `surround` (`:set nosurround`: the keys are the editor's own again, at once).

How it works: eight `Registry.did_operator` operators (docs/EXTENSIONS.md 0.10) whose `input` reads the characters and the prompt. The text is changed with
Normal mode commands on the unnamed register (`Ctx.did_type`), as surround.vim does, so the marks and the cursor end where they do there; the
register is put back. Before a prompt `cs` has already taken the old surroundings away; that half waits per cursor in `Surround.waiting`.

Turn it off: `:PluginDisable surround`, `--without surround`, `--no-plugins`.

Tests: `tests/t_surround.m31`, the golden screen `surround_and_pairs`, and the oracle corpora 88 to 90 against surround.vim. Not there: finding and
highlighting surroundings, and the Insert-mode keys of surround.vim.
