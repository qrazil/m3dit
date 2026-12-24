# editorconfig

A file gets the settings the `.editorconfig` files around it ask for (https://spec.editorconfig.org), as in Neovim.

| property | becomes |
|---|---|
| `indent_style` (`tab`, `space`) | `expandtab` |
| `indent_size` (a number, `tab`), `tab_width` | `shiftwidth`, `softtabstop`, `tabstop` |
| `max_line_length` (a number, `off`) | `textwidth` |
| `insert_final_newline` (`true`, `false`) | the newline at the end of the file when it is written |
| `trim_trailing_whitespace` (`true`, `false`) | `trimtrailing`: blanks at line ends go on write |

`end_of_line` and `charset` are read but not applied; `unset` clears a property. Files are read from the file's directory up to
the first one with `root = true`; the nearer file and the later section win. The settings come after your keymap file and before
`.m3.toml`. They are read when a file is opened and with `:e!`.

No options, commands or keys. Turn it off with `:PluginDisable editorconfig` (files opened from then on), or leave it out of the
build with `bash scripts/build.sh --without editorconfig`.

Used of the API: `did_file_settings`. No windows of its own.

Tests: `tests/t_editorconfig.m31`, and `project_settings` in `tests/e2e.py`.
