# themes

The colour themes besides the core's `default`: `default-light`, `term16-dark` and `term16-light` (only the terminal's 16
ANSI colours), `tokyonight`, `nightfox`, `gruvbox`, `gruvbox-material`, `gruvbox-material-soft`, `catppuccin-mocha`,
`onedark`, `nord`, `dracula` and `github-light`.

* `:theme NAME`, `:colorscheme NAME`, `m3 --theme NAME`, `<Space>fC` (the picker with its live preview) and `inherits = "NAME"`
  in a user's theme take them like any other theme. Those, the format and the file `~/.config/m3/themes/NAME.toml` are the core's.
* `:set background=light` picks `default-light`, and on a terminal with 16 colours `default` is drawn as `term16-dark`.
  Without the plugin both keep `default`.

It is data: `Spec.themes` (API 0.15.1) names the themes, so they are known before the plugin activates, and a theme is
parsed only when it is chosen. There are no options, keys, commands or events.

The files are `toml/NAME.toml`; edit one, then run `bash scripts/gen_themes.sh`, which embeds them in `MEDX_themes_data.m31`.
Their authors and licences are in THIRD_PARTY_NOTICES.md.

Turn it off: `:PluginDisable themes`, `bash scripts/build.sh --without themes`, `--no-plugins`. The theme in use stays until
another is chosen.

Tests: `tests/t_themes.m31`, the golden screens `theme_light` and `theme_tokyonight`, `tests/test_transparent.sh` (the dump of
every theme), the e2e scenario `themes`.
