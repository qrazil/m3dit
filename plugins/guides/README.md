# guides

A thin line at every `shiftwidth` columns of the indent (of `tabstop` when `shiftwidth` is 0). No line stands on a tab, over the
selection or a search match, or while `:set list` shows the blanks. The colour is the theme's `ui.virtual.indent-guide`.

Option: `indentguides` (bool, on), in the editor's table as `todohl` and `gitsigns` are, so that a shared config loads in every
build. Turn the guides off with `:set noindentguides` or `:PluginDisable guides`, leave them out of the build with
`bash scripts/build.sh --without guides`.

Used of the API: `did_render`, `Line.overlay`, `Ctx.option_number`, `Ctx.is_flag_on`. No windows of its own.

Tests: `tests/t_guides.m31` (through the App) and the golden screens `indent_guides` and `indent_guides_on`.
