# Adopting the plugin toolkit (API 0.9.0 and later)

The UI kit (floats, `MED_ui`, `MED_util`, docs/EXTENSIONS.md 0.7) lets a plugin stop writing its own drawing, key loop and open / close bookkeeping. Under the scope of
2026-12-21 (docs/NORTH-STAR.md section 2) every feature outside the pure core is a bundled plugin, so every bundled plugin is listed here, the shipped ones and the ones that
move out of the core in 1.0.0-rc1. A port is done only while the golden screens and the plugin tests stay green (`python3 tests/screen_pty.py ./m3` with no re-record,
`bash tests/test_plugins.sh`). The ports are milestone C26 of the plan `core-1.0` (1.0.0-rc1); a moved plugin that is written on the kit from the start reads `done` when it lands.
1.0 bar row 9 needs every row to read `done`. One row per plugin directory, so the rows that read `done` can be counted against `ls plugins`.

| plugin | where it is | what it would gain | what it drops | state |
|---|---|---|---|---|
| `notify` | shipped | one float per toast, stacked from the corner by `Ctx.screen_size`, with a frame in the colour of the level (`Canvas.frame`); `MED_ui.arrange` shares a space by weight, which boxes as high as their text are not. `App.notify_user` stays: it is the core's delivery of `Ctx.notify` to `Event.Message`, or to the message line | the host's toast list and its drawing (`Ctx.set_toasts`, `App.draw_toasts`) | done |
| `harpoon` | shipped | its menu is `MED_ui.select` over the pinned files (`j` `k` and Enter, no filter and no preview) | the finder list for a menu of a few rows | done |
| `git` | shipped | `ghd` is `MED_ui.popup` (scrollable, titled), the commit message `MED_ui.prompt`; the lists are `pick_list`; `:Git show` and `:Git diff` stay scratch buffers, which can be searched and yanked | the `show_text` overlay that could not scroll; the `:Git commit ` typed command-line trick | done |
| `explorer` | shipped | its prompts (`add`, `rename`, `copy`, `move`, `delete`, the filter) are `MED_ui.prompt`, the preview and the help `MED_ui.popup`; the tree stays a docked panel that draws itself (`TreeView` looks different) | the `begin_command` prompts of the tree that carried a path and were parsed back | done |
| `todo` | shipped | nothing to adopt: its list can be long, so it stays a finder list (`Ctx.open_picker`, `Ctx.pick_list`), not a `MED_ui.select` menu | its option `todohl` left the editor's table | done |
| `terminal` | shipped | `:Terms` is a `MED_ui.select`, the float a `Ctx.float_open` that draws the screen model itself, the splits are panes; its frame limit is not a `MED_util.Throttle`, which starts its interval at an answer nothing was shown for, so an echo could wait a frame | its name in the core's command completion, and the palette's "Open a terminal" in a build without it | done |
| `session` | shipped | nothing to adopt: it writes state files and moves the cursor, both through `Ctx` | no windows of its own; the unused recent-file and position helpers of `ui/MED_state` went | done |
| `move` | shipped | nothing to adopt: it is eight key maps | no windows of its own | done |
| `bracketed` | shipped | nothing to adopt: it is maps to ex commands | no windows of its own | done |
| `statusline` | shipped | nothing to adopt: the extras and the icons of the buffer line come from service slots | no windows of its own | done |
| `themes` | shipped | nothing to adopt: it is data | no windows of its own | done |
| `smooth` | shipped | nothing to adopt: it opens no window, and its positions follow the monotonic clock, not the milliseconds of a tick that `MED_util.Debounce` and `Throttle` count | no windows and no timers of its own (`Registry.did_animate` ticks it) | done |
| `whichkey` | shipped | its popup is the key menu of API 0.12 (`Ctx.show_key_help`, `set_key_menu`), the one `jump` shows; no window of its own | the host's timers and its two popups | done |
| `editorconfig` | shipped | nothing to adopt (`Registry.did_file_settings`) | no windows of its own | done |
| `autopairs` | shipped | nothing to adopt (insert hooks) | no windows of its own | done |
| `jump` | shipped | its keys through `Ctx.capture_keys`, its labels through `Ctx.set_key_menu` (API 0.12); no window of its own | the host's jump key loop and menu | done |
| `surround` | shipped | nothing to adopt: it is written on the operator registry | no windows of its own | done |
| `guides` | shipped | nothing to adopt (the render hook of API 0.13) | no windows of its own; the renderer's guide drawing went | done |
| `finder` | shipped | its lists are `Registry.did_picker` rows, its programs run through `Ctx.proc_spawn`, its icons come from the `icon` service; the picker primitive with its preview is core and is itself the widget | the host's sources, streaming and frecency code | done |
| `lsp` | shipped | `:LspInstall` chooses with `MED_ui.select`, `:LspInstallInfo` is a `MED_ui.popup`, downloads are `MED_util.fetch`; the completion popup is the core's and `lsp` is a source of it; hover, signatures and code actions look as before the move (`Ctx.show_text`, `Ctx.pick_list`), which the golden screens hold it to | its own pipes, framing and JSON-RPC (`MED_rpc`), its drawing in the renderer (layers and signs) | done |
| `snippets` | shipped | nothing to adopt: the popup it gives rows to is the core's | the host's key handling and file reading | done |
| `treesitter` | new in 1.0.0-rc1 | `:TSInfo` is a `MED_ui.popup`, `:TSInstall` fetches with `MED_util.fetch` | nothing | done |
| `search` | shipped | its prompts are `MED_ui.prompt`, the review is a float with a `MED_ui.ListView`, the results are the generic list | nothing | done |
| `diff` | shipped | nothing to adopt: it has no window of its own; its colours, filler lines and the following window are layers and `Registry.did_bind_windows` | nothing | done |
| `miller` | shipped | one float with three `MED_ui.ListView`s in the parts of its canvas (`MED_ui.divide`); its help is a `MED_ui.popup` | nothing | done |
| `icons` | shipped | nothing to adopt: it answers the service `icon` and draws nothing | no windows of its own | done |

The completion popup (the pum widget) and the picker primitive are core by the owner's decision of 2026-12-21 (Q1 = A); they are part of the UI kit that plugins use, not
plugins to port. The finder itself is a plugin from 1.0.0-rc1 on, and its preview goes with it.

Order of work: notify, harpoon, git, explorer prompts, then the plugins that moved, in the order of the table. Each is its own commit with its own golden screens checked, so that a regression has one
suspect.
