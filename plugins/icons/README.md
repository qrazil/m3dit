# icons

A symbol in front of file names, in the colour of the theme. The plugin draws nothing itself: it answers the service `icon`, and the file
tree (`<Space>e`), the finder and every other plugin that asks show what it answers. It is off until you turn it on.

| option | symbols |
|---|---|
| `:set icons` | the same as `icons=auto` |
| `:set icons=auto` | `nerd` in kitty, Ghostty and WezTerm, which have these symbols built in; `ascii` when the locale is not UTF-8; else `unicode` |
| `:set icons=nerd` | one for each language, needs a Nerd Font (docs/FONTS.md) |
| `:set icons=unicode` | one for each group of files, in most fonts: `◆` code, `≡` text, `◇` config, `▣` media, `▤` archive, `○` other, `■` `□` folders |
| `:set icons=ascii` | the same groups in plain characters: `*` `=` `%` `@` `&` `.` `+` `-` |
| `:set noicons` | none (the default) |

Put the line in the keymap file to keep it. A file is found by its whole name (`Makefile`, `.gitignore`) or its extension; the table is
`MEDX_icons_table.m31`. Leave the plugin out of the build with `bash scripts/build.sh --without icons`: the file tree and the finder look
as with `:set noicons`.

Used of the API: `MED_service.did_provide_icons`, `OptionSpec.flag`, `Ctx.environment`. No windows of its own.

Tests: `tests/t_icons.m31` and the golden screen `explorer_icons`.
