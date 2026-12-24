# jump

Jump to a character you see: `<Space>j` (or `:Jump`), the character, then the label of the place.

| keys | does |
|---|---|
| `<Space>j` | the `default`, `nvim` and `legacy` key trees: `:Jump` |
| a character | looks for it in the rows the window shows. A small letter finds both cases, a capital only itself. One match: the cursor goes there at once |
| a label (`a s d f g h j k l q w ...`) | goes to that place. The menu lists up to 26 places, the nearest to the cursor first |
| `<Esc>`, `<C-c>`, any other key, the mouse | gives up |

`<C-o>` and `''` come back. Options: none.

It uses `Ctx.capture_keys`, `set_key_menu` and `shown_rows` (docs/EXTENSIONS.md 0.10) and has no window of its own. The row of
`<Space>j` stays in the core's key tree, tagged with this plugin, so it is gone when the plugin is.

Turn it off: `:PluginDisable jump`, `bash scripts/build.sh --without jump` (not compiled in), `--no-plugins` (core only).

Tests: `tests/t_jump.m31` (through the App), the e2e scenario `label_jump` and the golden screen `label_jump`. It was
`App.handle_jump_key` in the core.
