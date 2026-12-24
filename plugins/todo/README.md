# todo

TODO FIXME HACK XXX NOTE WARN PERF BUG in a comment are drawn as a badge, listed, and jumped between.

| what | how |
|---|---|
| highlight | the word as a whole word inside a comment, in theme scope `ui.todo`; `:set notodohl` turns it off |
| `:Todo` / `<Space>st` (`ft` in the `nvim` and `legacy` profiles) | the TODO comments of the project (the `todos` list of the `finder` plugin; without that plugin, those of the buffer) |
| `:Todo next` `:Todo prev` | the next, previous TODO line of the buffer, wrapping, as a jump (`<C-o>` returns); `]t` `[t` of `bracketed` |

Option: `todohl` (bool, on), the plugin's own since API 0.15.2 under the name it always had; a build without the plugin does not know it.

API used (0.3.0, `MED_ext.new_kept_option` 0.15.2): `Registry.did_decorate` (the badge is a `Decorator` that the renderer asks for each drawn line, only
while the plugin is on and `todohl` is), `Ctx.has_picker` and `Ctx.open_picker("todos", ...)` (the list is the `finder` plugin's),
`Ctx.pick_list` without it, `Ctx.set_jump_mark`. The list stays in the finder: it is as long as the project has comments, and `MED_ui.select` is for short menus. It activates at start-up (one registered decorator and one command). The list of words
exists twice (here and in the `finder` plugin, which may not import this one); it is not an option.

Turn it off: `:PluginDisable todo`, `--without todo`, `--no-plugins` (then `:Todo` and `<Space>st` (`ft` in the `nvim` and `legacy` profiles) do not exist, the
words are plain comments).

Tests: `tests/t_todo.m31` (`]t` `[t`, wrap, jump list, `:Todo`, the spans, `todohl`, `:PluginDisable`), the golden screens
that draw a TODO line (`start`, `open_python`).
