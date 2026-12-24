# Adopting the plugin toolkit (API 0.9.0 and later)

The UI kit (floats, `MED_ui`, `MED_util`, docs/EXTENSIONS.md 0.7) lets a plugin stop writing its own drawing, key loop and open / close bookkeeping. Under the scope of
2026-12-21 (docs/NORTH-STAR.md section 2) every feature outside the pure core is a bundled plugin, so every bundled plugin is listed here, the shipped ones and the ones that
move out of the core in 0.34.0 to 0.38.0. A port is done only while the golden screens and the plugin tests stay green (`python3 tests/screen_pty.py ./m3` with no re-record,
`bash tests/test_plugins.sh`). The ports are milestone C26 of the plan `core-1.0` (0.39.0); a moved plugin that is written on the kit from the start reads `done` when it lands.
1.0 bar row 9 needs every row to read `done`. One row per plugin directory, so the rows that read `done` can be counted against `ls plugins`.

| plugin | where it is | what it would gain | what it drops | state |
|---|---|---|---|---|
| `notify` | shipped | one float per toast with `did_tick` for the expiry, stacked with `MED_ui.stack`/`divide`; with it the host's toast drawing (`App.draw_toasts`, `App.notify_user`) | the host-side toast list, its timers and its drawing; the plugin would own the whole feature | open |
| `harpoon` | shipped | its menu is `MED_ui.select` over the pinned files | its own picker-list glue (`pick_list` entries and action strings) | open |
| `git` | shipped | `ghd` is `MED_ui.popup` (scrollable, titled), the commit message `MED_ui.prompt`; the lists are `pick_list`; `:Git show` and `:Git diff` stay scratch buffers, which can be searched and yanked | the `show_text` overlay that could not scroll; the `:Git commit ` typed command-line trick | done |
| `explorer` | shipped | its prompts (`add`, `rename`, `copy`, `move`, `delete`) as `MED_ui.prompt`, the preview and the help as floats; the tree stays a docked panel | `begin_command` prompts that carry a path and are parsed back; the `?` help drawing in the panel | open |
| `todo` | shipped | the `Todo` list as a float with the kit's select menu where a finder is more than needed | little; it is mostly decorations | open |
| `terminal` | shipped | the float and split variants are built on the kit from 0.32 on | nothing: it is the first user; the row is closed once the rest of its host glue is checked | open |
| `session` | shipped | nothing to adopt | no windows of its own | open |
| `move` | shipped | nothing to adopt | no windows of its own | open |
| `bracketed` | shipped | nothing to adopt | no windows of its own | open |
| `statusline` | shipped | nothing to adopt (the extras read service slots from 0.38.0) | no windows of its own | open |
| `themes` | moves in 0.34.0 | nothing to adopt (data) | nothing | open |
| `smooth` | moves in 0.34.0 | the timing helpers (`MED_util`) for the glide | its own timers | open |
| `whichkey` | moves in 0.34.0 | the popup as a kit float over the core's pending-key state | the host-drawn popup | open |
| `editorconfig` | moves in 0.34.0 | nothing to adopt | no windows of its own | open |
| `jump` | moves in 0.34.0 | its label overlay through the key capture of API 0.12 | the host's jump key loop | open |
| `autopairs` | moves in 0.34.0 | nothing to adopt (insert hooks) | no windows of its own | open |
| `surround` | moves in 0.34.0 | nothing to adopt (operator registry) | no windows of its own | open |
| `guides` | moves in 0.35.0 | virtual text of API 0.13 | the renderer's guide drawing | open |
| `finder` | shipped | its lists are `Registry.did_picker` rows, its programs run through `Ctx.proc_spawn`, its icons come from the `icon` service; the picker primitive with its preview is core and is itself the widget | the host's sources, streaming and frecency code | done |
| `lsp` | moves in 0.36.0 | hover, signature and code actions as kit floats and `MED_ui.select`; the completion popup stays core and `lsp` adds a source | the host-drawn hover and signature floats | open |
| `snippets` | shipped | nothing to adopt: the popup it gives rows to is the core's | the host's key handling and file reading | done |
| `treesitter` | new in 0.37.0 | `:TSInfo` is a `MED_ui.popup`, `:TSInstall` fetches with `MED_util.fetch` | nothing | done |
| `search` | new in 0.38.0 | its review list on the kit | nothing | open |
| `diff` | new in 0.38.0 | written on the kit from the start | nothing | open |
| `miller` | new in 0.38.0 | its three columns on the API 0.13 widgets | nothing | open |
| `icons` | new in 0.38.0 | nothing to adopt (a service slot) | nothing | open |

The completion popup (the pum widget) and the picker primitive are core by the owner's decision of 2026-12-21 (Q1 = A); they are part of the UI kit that plugins use, not
plugins to port. The finder itself is a plugin from 0.35.0 on, and its preview goes with it.

Order of work: notify, harpoon, git, explorer prompts, then the plugins that moved, in the order of the table. Each is its own commit with its own golden screens checked, so that a regression has one
suspect.
