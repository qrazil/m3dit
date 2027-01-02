# Extending m3

Status: API 0.17.0, not frozen yet: until 1.0.0 a new minor may change or remove a call (section 3). The plugin layer is section 0; sections 0.1 to 0.15 list what each
version added and which plugin uses it, section 0.16 what 0.16 removed and section 0.17 what a plugin may no longer keep; sections 1 to 14 describe the extension form of 0.1.0, which still works, with the
event names of 0.2. To write a plugin start with docs/PLUGIN-GUIDE.md. Decision D2 (docs/ROADMAP.md section 4): the extension language is m31 itself, used
as modules. The external-process JSON-RPC option was declined; there is no interpreter, no second language, no
`dlopen` and no C shim.

The code is `ext/MED_ext.m31` (the API and the registry), `ext/MED_ext_enabled.m31` (the list of built-in
extensions, empty by default), `ext/MEDX_trim_whitespace.m31` (a sample) and a few delimited hooks in
`ui/MED_app.m31`, `engine/MED_ex.m31`, `engine/MED_editor.m31` and `m3.m31`.

## 0. API 0.2.0: plugins (docs/CORE-AND-PLUGINS.md)

The first-party features of m3 are being moved out of the core into **plugins** that use this API (the design is in
`docs/CORE-AND-PLUGINS.md`, the owner's decisions at its top). A plugin is a module in `plugins/NAME/` compiled in
by the build; nothing is loaded at run time. What 0.2.0 adds to the extension form below:

* **A description as data.** `api.did_plugin(spec, plugin)` takes a `MED_ext.Spec` (name in lower case equal to the
  directory, summary, the API version, `requires` and `wants` (other plugins), `triggers`, `maps`, `commands`) and
  a `MED_ext.Plugin` (`activate(api)`). `register` only describes the plugin; nothing of it runs yet.
* **Activation.** After every module registered, the registry (`finish_install`) refuses a plugin whose `requires`
  is missing, installs a stub for each command in the spec and each trigger, and installs the keys. A plugin
  without triggers activates at `Ready` (after the keymap file), in dependency order; one with triggers
  (`on_event`, `on_command`, `on_filetype`) at the first trigger, the handlers it registers taking part in that
  very delivery or call. `activate` registers the real handlers (`did_hook`, `hook_with`, `did_command`, `did_map`,
  `did_group`, `did_job`). Laziness saves initialisation (state files, caches, processes), not code loading.
* **Names.** Events are nox's: `Ready Shutdown BufferOpen BufferWritePre BufferWritePost BufferClose ModeChanged
  CursorMoved TextChanged Tick` (strings `ready`, `buffer_write_pre` ... in specs). The 0.1.0 names are gone, without
  aliases (owner decision Q7). `hook_with(event, hook, HookOpts)` returns an id for `did_unhook`; `is_once` runs once.
* **Maps.** `MapSpec(mode, keys, action, desc, group, buffer, is_silent)`: `Action.Command(":Name args")` (run with `<Cmd>`),
  `Action.Call(KeyFn)` or `Action.Keys("...")` (typed keys, a `:noremap` right-hand side: use it where the ex line needs the
  Visual marks). Every mode works (`Normal Visual Insert OperatorPending Command`, from the `<Cmd>` mappings of step S1);
  `Ctx.did_map` sets buffer-local maps for the buffer a handler runs for.
  A map under `<Space>` goes before the core's row with the same keys (`miller` takes `<Space>e` in the `nvim` profile), which is back when the plugin is off.
* **Run time.** `:PluginDisable NAME` and `:PluginEnable NAME` switch a compiled plugin off and on (its hooks, commands
  and keys go inactive; owner decision Q3); `:Plugins` lists compiled plugins with their state (`active`, `lazy`,
  `pending`, `off`, `refused: requires x`). `m3 --version` prints `m3 0.19.0 (api 0.4.0; plugins: ...)` and
  `m3 --list-plugins` prints them, tab separated.
* **Version rule.** While the major is 0 a plugin runs on the minor it was written for, and every other one is refused until the plugin says the new one, which is what
  "plugins of 0.x are refused" means in the sections below. From 1.0.0 a plugin written for `1.M` runs on every m3 with API `1.N`, `M <= N` (section 3). Signature changes of plugin-visible functions are compile errors,
  not run-time surprises, and a symbol is never reused for a new signature.
* **Import rules** (`scripts/check_plugins.sh`): a plugin imports only `ext.*`, `engine.MED_buffer`, `engine.MED_key`, the m31 standard library
  without `proc`, `os` and `term`, m31git, grove, and its own modules. The editor's own objects are not reachable from a `Ctx`.

**Selecting plugins at build time** (`scripts/build.sh`, resolved by `scripts/plugins.sh`):

```
bash scripts/build.sh                            # the default profile (plugins/profiles/default.txt)
bash scripts/build.sh --profile full             # plugins/profiles/full.txt
bash scripts/build.sh --no-plugins               # core only; plugins/ is not linked into the build at all
bash scripts/build.sh --plugins git,finder       # exactly these; their requires are added and reported
bash scripts/build.sh --without terminal,jump    # the profile minus these; refused if a kept plugin requires one
bash scripts/build.sh --plugin-dir ~/src/plugins # also look in DIR/NAME/plugin.txt (fixtures, third-party)
M3_PROFILE=full M3_WITHOUT=terminal bash scripts/build.sh   # the same through the environment
```

`plugins/NAME/plugin.txt` has four keys (`name`, `summary`, `requires`, `wants`); `tests/test_plugins.sh` checks it
against the `Spec` through `m3 --list-plugins`. The checked-in `ext/MED_ext_enabled.m31` is the generated registry of
the default profile (a bare `m31c m3.m31` equals the release; a test checks it). The default profile holds `move`, the
reference plugin (`plugins/move/`: eight `Action.Keys` maps, no handler; its README is the smallest example), and since 0.18.0
`bracketed`, `harpoon`, `todo`, `whichkey`, `notify` and `statusline`, and since 0.19.0 `session` (each directory has a README); `--ext`
extensions still work as before and come after the plugins.

### 0.1 API 0.3.0 (m3 0.18.0): what six plugins needed

Every addition is additive, and every one is used by a first-party plugin (the plugin in brackets). The version rule is
unchanged: a plugin built for `0.3.p` runs on host `0.3.q` for `p <= q`; `0.2` plugins are refused (rebuild, nothing else
changes: `Spec` defaults to `0.3`).

| addition | what it is | used by |
|---|---|---|
| `Spec.groups` (`GroupSpec(prefix, label)`) | key-prefix labels as data, so which-key shows `+harpoon` before the plugin has activated | harpoon |
| `Registry.desc_of_keys` and the which-key rows | a plugin map's `desc` is its which-key label (before: the raw right-hand side); plugin rows go after the core's, in registration order; `:Keys`, the command palette and `docs/KEYMAP.md` list them (`MED_keymap.plugin_rows`) | all |
| `Ctx.project_root() absolute_path() relative_path(p) openable(p)` | paths of the project and of the context's file | harpoon |
| `Ctx.state_lines(name)`, `Ctx.did_set_state_lines(name, lines)`, `Ctx.has_state()` | per-user, per-project state file `NAME-PROJECT` in m3's state directory; nothing when there is none | harpoon |
| `Ctx.open_file(abs)`, `Ctx.say_later(text)` | queue `:edit`, and a message that is shown after the file's own | harpoon |
| `Ctx.pick_files(title, labels, files)`, `Ctx.pick_lines(title, lines)`, `Ctx.open_picker(name, arg)` | the finder list on files or text, or a named list: one of the core's, or a plugin's (0.13; `todos` is `finder`'s) | notify, todo |
| `Registry.did_decorate(option, Decorator)`, `Span`, `Decorator` | a decorator returns, for each drawn line, stretches to draw in a theme scope (`is_in_comment`: only cells the syntax highlighter classed as comment); `option` is a boolean option (default on) that switches it | todo |
| `Ctx.set_jump_mark()` | the position `<C-o>` returns to | todo |
| `Ctx.is_flag_on(name, default)` | a boolean option with the default the core uses | git, explorer, lsp |
| `Event.PendingKeys` (`Info.keys`, `is_leader`, `is_help_shown`, `elapsed_ms`), `Ctx.show_key_help()` | the host reports pending keys when they change (`elapsed_ms` 0, `is_help_shown` when the help showed until then), on every tick while they wait, and once more when they end. The plugin decides when the help shows; it is a key menu (0.10) that the next key takes away, so a handler that wants it to stay asks again | whichkey |
| `Event.Message` (`Info.text`, `Info.level`), `Ctx.notify(level, text)` | a notification: to the plugins that take `Message`, else the message line; `lsp` sends language server `window/showMessage` | notify |
| `Status`, `Ctx.status()` | branch, hunk counts, diagnostic counts and server activity of the active buffer | none bundled (statusline asks the services since 0.15.1) |
| `BufferInfo`, `BarCell`, `BarFn`, `Registry.did_bar(min, option, BarFn)` | the labels of the buffer line, drawn by the host; absent without a plugin that gives it | statusline |

Two behaviours changed for every plugin. A `Tick` handler no longer forces a redraw every 250 ms: the screen is redrawn when
a segment or a float changed, the buffer changed, or the handler said something (before: always). `Registry.fire` still
runs handlers in registration order; `fire` of an event nobody takes returns 0, which is how `notify` falls back to the
message line.

### 0.2 API 0.4.0 (m3 0.19.0): what `session` needed

Additive again; `0.3` plugins are refused until rebuilt (`Spec` defaults to `0.4`).

| addition | what it is | used by |
|---|---|---|
| `Ctx.global_state_lines(name)`, `Ctx.did_set_global_state_lines(name, lines)` | the user's state file `name` in m3's state directory, not per project (`recent`, `positions`) | session |
| `Ctx.note_visit(abs)` | count a visit for the finder's frecency ordering; since 0.15.0 the service `file.visited` (0.13), so nothing without the `finder` plugin | session |
| `Ctx.set_cursor` | now also remembers the display column (`j` and `k` keep the column the plugin set) | session, todo |

### 0.3 API 0.5.0 (m3 0.21.0): what `git` needed

Additive; `0.4` plugins are refused until rebuilt (`Spec` defaults to `0.5`). The first plugin that needed to draw in the gutter and
keep its own data per buffer.

| addition | what it is | used by |
|---|---|---|
| `Sign`, `Ctx.set_signs(signs, is_reserved)` | gutter signs of this buffer: row, one cell of text, theme scope. Marks and diagnostics have a row first; a plugin's sign shows where they leave it free. `is_reserved` keeps the sign column open with no sign in it (a tracked file). The last call for a buffer wins; `:PluginDisable` removes the signs | git |
| `Ctx.show_text(lines)`, `Ctx.open_scratch(title, lines)` | an overlay shown until a key is typed; a new unnamed unmodified buffer | git |
| `PickEntry`, `Ctx.pick_list(title, entries, selected_line)` | a finder list built by the plugin; `detail` is previewed by the provider of `did_preview`, `action` (`ex:LINE`, `picker:NAME`, `keys:KEYS`) runs on Enter | git |
| `PreviewFn`, `Registry.did_preview(kind, fn)` | the preview lines of finder entries whose `detail` is of that kind (the core asks for `commit` in its own commit list); `:PluginDisable` stops it | git |
| `Ctx.change_count()` | how often the buffer text changed: equal numbers, equal text | git |
| `Ctx.run_in(argv, cwd, input, timeout_ms)` | `Ctx.run` with a directory and standard input | git |
| `MODE_NORMAL` | `Ctx.mode()` of Normal mode | git |
| `Ctx.is_typing()` (0.16.0) | for an indent provider: a typed key opened the line and must not wait; false for `=` and for what `.`, a count, a macro or `:normal` repeats | treesitter |
| `Ctx.reindent_rows()` (0.16.0) | the first and last row `=` covers while it asks an indent provider, else [] | treesitter |
| `Ctx.operator_range()` (0.23.0, additive) | the first and last row of the last Visual `ghs` / `ghr` (0.23.0: of the `gh` / `gH` operators), which the engine sets before it runs `:Hunk range-stage` / `range-reset` | git |

`MapSpec.profiles` (0.5.0, additive) names the key profiles a map belongs to (space separated; "" means every profile but `minimal`); `:Profile NAME` unmaps the maps of the old profile and maps those of the new one, `MapSpec` duplicates for different profiles are allowed (`map_in` builds one). The git plugin imports only `ext.*` and m31git (`scripts/check_plugins.sh`); where the library cannot read a repository it runs `git`
through `Ctx.run_in`.

### 0.4 API 0.6.0 (m3 0.24.0): what `explorer` needed

Additive; `0.5` plugins are refused until rebuilt (`Spec` defaults to `0.6`). The docked panel (design: docs/PANEL-API.md).

| addition | what it is | used by |
|---|---|---|
| `Panel`, `Registry.did_panel(panel)` | a column at the left that the windows share the rest with: the plugin says its `columns(screen_width)`, draws, takes keys while focused, mouse presses and wheel turns, and a timer; the host keeps the layout, the separator, the focus and the keys that stay the editor's (`<Space>`, `:`, `<C-w>`) | explorer |
| `Canvas` (`text`, `fill`) | the panel's rectangle, drawn in theme scope names (the host resolves them, so transparency and the 16-colour twin apply) | explorer |
| `Ctx.focus_panel()`, `blur_panel()`, `is_panel_focused()` | give the keys to the panel or take them back | explorer |
| `Ctx.begin_command(text)` | open the command line with `text` typed (in a directory buffer: `:Rename OLD `) | explorer |
| `Ctx.open_path(path, how)` | open a path here (0), in a window below (1) or beside (2) | explorer |
| `Ctx.rename_buffer(from, to)` | the buffer of `from` is now the file `to` (a rename in the tree); of a folder, so are the buffers of the files below it | explorer |
| `Ctx.working_directory()` | the editor's working directory | explorer |

### 0.5 API 0.7.0 (m3 0.25.0): the generic list

Additive; `0.6` plugins are refused until rebuilt (`Spec` defaults to `0.7`). A plugin fills the core's lists (docs/LIST.md); the host keeps
the store, walks it with `:lnext` / `]l` and shows it in the finder.

| addition | what it is | used by |
|---|---|---|
| `Ctx.list_set(name, rows)` | give list `name` (empty: the default list) new `PickEntry` rows; no row is current | git (`:Hunk list`) |
| `Ctx.list_add(name, rows)` | add rows to the end | |
| `Ctx.list_clear(name)` | empty the list | git |
| `Ctx.list_open(name)` | open the list in the finder, with its preview | git |

The calls are recorded in order and applied when the handler returns, as `pick_list` is.

### 0.6 API 0.8.0 (m3 0.29.0): what `terminal` needed

Additive; `0.7` plugins are refused until rebuilt (`Spec` defaults to `0.8`). Two host services, because a plugin may not import `proc`, `os` or `term`.

| addition | what it is | used by |
|---|---|---|
| `Ctx.pty_open(argv, rows, columns)` | start a program on a pty; its number, or -1 with the reason in the message line | terminal |
| `Ctx.pty_write(id, bytes)`, `pty_read(id)`, `is_pty_open(id)`, `pty_exit_code(id)` | send keys; what it printed since the last call (never waits); whether it is still there; how it ended | terminal |
| `Ctx.environment(name)` | an environment variable of the editor ("" when unset) | terminal |
| `Registry.did_panes(PaneDriver)` | the plugin that owns the pane buffers: `did_key(ctx, pane, key)` for a Normal-mode key in a pane buffer (true: taken), `did_tick(ctx, ms)` at the app's tick | terminal |
| `Ctx.pane_open(pane, title)`, `pane_set(pane, lines, row, column)`, `pane_input(pane, is_on)` | open a buffer for a pane; replace its text and cursor; tell the status line whether keys go to the program (TERMINAL) | terminal |
| `Ctx.pane_busy(is_on)`, `pane_size()` | ask for app-rate ticks while a program runs; the rows and columns a pane can use | terminal |

`:terminal` is the one command name that may start with a lowercase letter (nvim's own).

### 0.7 API 0.9.0 (m3 0.32.0): the UI kit and the timing helpers

Additive; `0.8` plugins are refused until rebuilt (`Spec` defaults to `0.9`). Floating windows, ready-made popups, prompts and menus, a layout helper and the debounce / throttle /
once helpers, so that a plugin which wants a float opens one in a few lines. The ideas are those of nui.nvim, snacks.nvim and plenary.nvim; nothing is ported from Lua.

| addition | what it is |
|---|---|
| `FloatSpec` | where and how a float appears: `id`, `title`, `anchor` (center, top, bottom, left, right, top-left, ...), `width` and `height` in cells or percent (`is_relative`), `row` and `column` (-1: by the anchor), `border` (none, single, double, rounded), `layer`, `has_backdrop` (dims the text under it), `has_focus`, `is_closed_by_escape` |
| `Float` | the content: `draw(canvas, is_focused)`, `did_key(ctx, key)` (every key while focused; true: taken), `did_tick(ctx, ms)` (at the app's tick while open), `did_close(ctx)` |
| `Ctx.float_open(spec, content)`, `float_close(id)`, `float_focus(id)`, `float_blur(id)`, `float_title(id, title)` | the life of a float; an id that is open is replaced; the host draws the border and the title, clips the content to a `Canvas` and draws floats in ascending `layer` |
| `Ctx.float_toggle(spec, content)` | the one-key panel: opens the float, or focuses it when it is open without the keys, or closes it when it has them |
| `Ctx.is_float_open(id)`, `is_float_focused(id)` | |
| `Canvas.cursor(x, y)` | a cursor cell inside a float (the terminal's cursor is hidden) |
| `MED_ui.popup(ctx, id, title, lines)` | a scrollable text popup, sized to its text; `j k g G`, `q` or Escape closes |
| `MED_ui.prompt(ctx, id, title, initial, InputFn)` | one line of input; Enter closes it and runs `InputFn.run(ctx, text)` |
| `MED_ui.select(ctx, id, title, items, SelectFn)` | a menu; `j k`, the arrows or `<C-n>` `<C-p>`; Enter runs `SelectFn.run(ctx, row)` |
| `MED_ui.divide(total, weights, gap)`, `MED_ui.arrange(whole, ids, weights, is_vertical)` | the layout helper: sizes by weight, and the specs of floats side by side or stacked inside a relative `whole` |
| `MED_util.Debounce`, `Throttle`, `Once` | they count the milliseconds a Tick or `did_tick` hands over; no clock of their own |

A focused float gets every key (so `:` does not open the command line while a prompt is up); `Escape` closes it unless the content took the key; a plugin that is switched off
(`:PluginDisable`) takes its floats off the screen. Floats do not take the mouse yet.
A file that a float's key opens (`Ctx.open_path`, `Ctx.open_file`) is there at once, whether or not the float closes (since 0.33.0; used by miller).

**A floating plugin in 20 lines.** `:Notes` opens a popup:

```m31
import ext.MED_ext;
import ext.MED_ui;

type Notes {
}

Result<bool, str> Notes.activate(MED_ext.Registry api) {
    api.did_command("Notes", "show the notes", (MED_ext.Ctx context, str arguments, bool is_bang) => show(context));
    return Result<bool, str>.Ok(true);
}

Result<bool, str> show(MED_ext.Ctx context) {
    MED_ui.popup(context, "notes", "Notes", ["buy milk", "write the changelog"]);
    return Result<bool, str>.Ok(true);
}

pub void register(MED_ext.Registry api) {
    MED_ext.Spec spec = MED_ext.Spec("notes", summary: "a floating notes popup");
    spec.commands.push(MED_ext.command("Notes", "show the notes"));
    api.did_plugin(spec, Notes());
}
```

A float of your own implements `Float` (the test `tests/t_floats.m31` has one that counts ticks and closes):

```m31
type Clock {
    int seconds = 0;
}

void Clock.draw(MED_ext.Canvas canvas, bool is_focused) {
    canvas.text(1, 0, "up " + seconds.to_str() + " s", "ui.popup", false, canvas.width);
}

bool Clock.did_key(MED_ext.Ctx context, int key) {
    return false;
}

bool Clock.did_tick(MED_ext.Ctx context, int elapsed_ms) {
    seconds = seconds + elapsed_ms / 1000;
    return true;
}

void Clock.did_close(MED_ext.Ctx context) {
}

// context.float_toggle(MED_ext.FloatSpec("clock", title: "Clock", width: 14, height: 3, anchor: "top-right", has_focus: false), Clock());
```

**Porting a plugin onto the kit, before and after.**

| a plugin that ... | before | after |
|---|---|---|
| shows a result in a popup | `Ctx.show_text(lines)`: the host overlays the text on the window until a key is typed; no scrolling, no title | `MED_ui.popup(ctx, "id", "Title", lines)` |
| asks for a line of text | `Ctx.begin_command("Name add ")`: the user types on the command line and the plugin parses an ex line | `MED_ui.prompt(ctx, "id", "Name", "", callback)`: the plugin gets the text itself |
| offers a choice | `Ctx.pick_list(title, entries, line)`: a finder with fuzzy matching, right for long lists | `MED_ui.select(ctx, "id", "Title", items, callback)` for a short fixed menu; keep the finder for long lists |
| has a side panel | `Registry.did_panel(panel)`: one docked column | keep the panel for a sidebar; use a float for anything that should not move the windows |
| has a timer | a `Tick` hook and a counter of elapsed milliseconds written by hand | `MED_util.Debounce`, `Throttle` and `Float.did_tick` |
| toggles with one key | a flag in the plugin state and an `is_open` branch in every handler | `Ctx.float_toggle(spec, content)` |

What a port keeps: the model (the folders of the tree, the commits of the log) stays in the plugin; what goes is the drawing code, the key loop and the open / close bookkeeping.
docs/TOOLKIT-ADOPTION.md ranks the shipped plugins by what a port would remove.

**Asked of m31, not built here.** The standard library should carry the generic parts, and m3 does not copy them: path helpers (`join`, `dirname`, `basename`, `relative`, `extension`), a
monotonic clock readable from the plugin layer, and a process runner with a timeout and a streaming reader that is not tied to a pty.

### 0.8 API 0.10.0 (m3 0.32.3): what the 0.32 terminal needed

Additive; `0.9` plugins are refused until rebuilt (`Spec` defaults to `0.10`). Four calls the floating, split and per-project terminal needed:

| addition | what it is | used by |
|---|---|---|
| `Ctx.pty_read_up_to(id, limit)` | at most `limit` bytes of what the program printed, without waiting: a plugin feeding a screen stops when its time slice is used and the rest waits in the kernel (the program slows down, the editor does not) | terminal |
| `Ctx.pty_open_in(argv, rows, columns, directory)` | `pty_open` with a start directory ("" is the editor's): a project's shell starts at the project's root | terminal |
| `Ctx.pane_open_in(pane, title, how)` | `pane_open` in a new window: `how` 1 a split below, 2 a split beside (0 the current window) | terminal |
| `Ctx.selection_rows()` | the first and last row of the Visual selection (a `<Cmd>` mapping keeps Visual mode), else the cursor row twice; 0-based | terminal (`:TermSend`) |

### 0.9 API 0.11.0 (m3 0.33.0): any buffer, exact ranges, remote edits, a plugin's own options

Additive; `0.10` plugins are refused until rebuilt (`Spec` defaults to `0.11`). `Ctx.editor` stayed until 0.16: a
`Buf` does what it was used for on buffers. The proof is the fixture plugin `mock_collab`
(`tests/fixtures/plugins/mock_collab/`): two editors on one text through `tests/fixtures/fake_relay.py`,
`python3 tests/plugins_pty.py --only mock_collab`. In "used by", `mock_collab` uses the call today; a bundled plugin is
the planned consumer (it moves out of the core in C6 to C9).

**A handle on any buffer** (`ext/MED_ext_buf.m31`). Rows are 0-based, columns are bytes, `stop` is exclusive. A handle is for the
call it was made in: a plugin that comes back to a buffer keeps its number (`Ctx.buffer_id`, `Buf.buffer_id()`) and asks `Ctx.buffer_of(number)`, which is None once
the buffer is closed (section 0.17; kept handles were allowed until 0.16). When its buffer closes meanwhile, `is_open` is false, reads give nothing and edits are refused.

| addition | what it is | used by |
|---|---|---|
| `Ctx.buffer()` | the active buffer as a `Buf` | mock_collab, autopairs |
| `Ctx.buffers()`, `Ctx.buffer_of(id)` | all of them; the one with an id (`Info.buffer_id`), None when it is closed | treesitter, lsp, finder |
| `Buf.buffer_id()`, `Buf.is_open()`, `Buf.name()`, `Buf.filetype()` | which buffer it is | mock_collab, treesitter, lsp |
| `Buf.line_count()`, `Buf.line(row)`, `Buf.lines(first, stop)`, `Buf.text()` | reading; `text()` has no line end after the last line | mock_collab, treesitter |
| `Buf.cursor()`, `Buf.change_count()` | the buffer's cursor; a number that differs after every change | smooth |
| `Buf.can_edit()`, since 0.17.0 `Ctx.did_replace_in(buffer, from, stop, text)`, `Ctx.did_set_lines(buffer, first, stop, lines)` | editing: all that one handler does to a buffer is one undo step there | lsp (format on save) |
| `Buf.data(key)`, `Buf.set_data(key, value)` | the plugin's own notes on a buffer, gone with it | autopairs |

`Ctx` hands the handles out; `MED_ext_buf.handle`, `handle_on`, `transact`, `Edits.did_open` and `Edits.did_close` are the
host's side of it (`ui/MED_host.m31`, the registry), public only because m31 modules have no other way to share.

**Changed rows.** `Event.TextChanged` fires for any buffer, shown or not, and `Info` says what changed: rows
`start_row` up to `old_end` became rows `start_row` up to `new_end` (all changes since the last event, as one range), and
`origin` is the plugin whose remote transaction it was ("" for the user and for ordinary edits). Used by mock_collab; later
`search` and `lsp`.

**Transactions.** `Ctx.transaction(buffer, edits, opts)` applies a list of `MED_ext_buf.TextEdit(from, stop, text)`, each one
in the text the ones before it left, all or none, as one undo step; the cursor, the selection and the marks stay on their
text. It gives the number of edits, or an Err that says why not (then nothing changed: try again on a later tick). With
`TransactionOpts(is_remote: true)` the change is somebody else's: it is no undo step, `u` and `CTRL-R` go on with the user's own
changes around it, and it is allowed while the user is typing. Used by mock_collab.

**Options.** `Spec.options` is a list of `MED_ext.new_option(name, kind, default, summary)`; `kind` is "bool", "num" or "str". The
name is flat and is the plugin's name (`autopairs`), or begins with it (`collab_port`), which registration checks. `:set`, `:let &`,
`exists("&name")`, Tab and the options picker know it as soon as the plugin is built in, before it activates and before the
keymap file is read. `docs/OPTIONS.md` lists the bundled plugins' options; `scripts/options_doc.py --plugin-dir DIR --out FILE`
writes the page with other plugins too (it reads the calls in the source, so write the four values as string literals).

| addition | what it is | used by |
|---|---|---|
| `MED_ext.new_option(...)`, `Spec.options` | declare an option | mock_collab, smooth, whichkey, themes |
| `Ctx.option(name)`, `Ctx.is_option_on(name)` | now give the declared default when the option is unset | smooth, whichkey |
| `Ctx.option_number(name)` | a num as an int | mock_collab, smooth |

**Commands and jobs.**

| addition | what it is | used by |
|---|---|---|
| `CommandSpec.is_range`, `Ctx.command_rows()`, `Ctx.has_command_range()` | `:3,5Name`, `:%Name`, `:'<,'>Name`: the first and last row, the cursor row twice without a range. The editor refuses a range outside the text; one given to a command without `is_range` is ignored | no plugin yet |
| `CommandSpec.complete` | what Tab offers after the name: "file", "dir", "buffer", "option", or "words" | themes |
| `Registry.did_complete(name, function)` | the function for "words": gets what is typed of the argument, gives the words; Tab wakes a lazy plugin | themes (`:Theme`) |
| `Registry.complete(name, context, argument)` | the host's side of it | the host |
| `Ctx.job_exit_code()` | in a `JobFn`: the program's exit code, 128 and the signal when one ended it, -1 when it could not start | themes |

A plugin's name may also hold `_` (`mock_collab`). Limits: a change that a `TextChanged` handler makes itself is not reported
to the other plugins; a remote edit moves the buffer's own cursor, not that of a second window on the same buffer.

### 0.10 API 0.12.0 (m3 0.33.0): operators, text objects, Insert-mode hooks, key capture

Additive; `0.11` plugins are refused until rebuilt (`Spec` defaults to `0.12`). The proof is the fixture plugin `opfixture`
(`tests/fixtures/plugins/opfixture/`: surround, pairs and a label jump in small), with `tests/t_ext_ops.m31` and
`python3 tests/plugins_pty.py --only opfixture`. The consumers named below are the bundled plugins that move out of the core
in C8 and later.

These registrations work from `activate` on, so a plugin that makes them has no `triggers`. A registration goes before the
editor's own command with the same keys; keys another plugin has are refused, with a problem. `:PluginDisable` takes all of them out.
Positions are rows from 0 and columns in bytes, `stop` is exclusive. Keys are key codes: `MED_key.parse("<Esc>")`, `"dd".chars()`.

**Operators.** `api.did_operator(OperatorSpec(...), run)`; `run` is `(Ctx, Operation) => Result<bool, str>`.

| addition | what it is | used by |
|---|---|---|
| `OperatorSpec(keys, mode, has_motion, line_keys, input, desc)` | Normal mode: `keys`, then a motion, a text object or a key of `line_keys` (the current line; default the last key of `keys`). `has_motion: false`: runs at once, at the cursor. `mode: MapMode.Visual`: takes the selection. `desc` is the row in `:Keys` and which-key | surround (`ys`, `yS`; `ds`, `cs`, `cS`; Visual `S`, `gS`) |
| `Operation.area`, `Operation.parts` | the text as `Area(from, stop, is_linewise)`; `parts` is the same in pieces, one for each line of a block selection | surround |
| `Operation.is_block`, `is_visual`, `is_doubled`, `count`, `register` | how it was typed. A motion has used the count already | surround |
| `OperatorSpec.input`, an `InputFn` | the extra input stages: `next(context, operation)` is asked when the range is known and after each key, all of them in `Operation.input`. It answers a `Want`: `Ready`, `Key` (one more; <Esc> gives up), `Text` (one more, <Esc> and CTRL-C come too and must end it) or `Cancel` | surround (the character, the tag) |
| `Operation.repeat` | what `.` types in place of the operator and its motion | surround (`yss` repeats as `ysg_`) |

Rules. `.` types the operator, its motion and its input again, with a new count when one is given; commands the operator runs do not
become what `.` repeats. Everything `next` and `run` change is one undo step, also when the command is given up half way.
Ok(false) and Err are a failed command: it ends a macro. The operator is given its text and **does not read the cursor**: with
several selections (API 0.15) it is run once for each, with the input typed once. While it waits, no key is mapped and none is a leader.

**Text objects.** `api.did_text_object(TextObjectSpec(key, desc_inner, desc_around), find)` adds `i{key}` and `a{key}` for every
operator and for Visual mode. `find` is `(Ctx, ObjectQuery) => Option<Area>`: `ObjectQuery.position`, `is_around`, `count`, and in Visual mode
(`is_visual`) the selection so far as `selected`, to grow it. None, or an area outside the text, is a failed command. An empty area is
good for `c`; there is nothing of it to select. Used by treesitter (`af`, `ic`).

**Insert-mode hooks.** `api.did_insert_hook(keys, run)`: `keys` in Vim notation (`"()<BS><CR><Space>"`; "" for every printable
character, Vim's InsertCharPre), `run` is `(Ctx, key) => Option<List<int>>`. None: the key is typed as usual. Some(keys): those are
typed instead, and no hook sees them; they may leave Insert mode (`<CR><Esc>O`); to move the cursor inside the same insert type `<C-g>U<Left>`.
The hook is asked before the key acts and may edit the buffer itself. All of it is part of the insert: one undo step, repeated by `.`. The
first hook that answers has the key. Hooks run in a macro (it holds what the user typed) and not in a paste, in Replace mode or
while `.` repeats. A key nobody asked for costs one list look-up. Used by autopairs.

**Key capture.**

| addition | what it is | used by |
|---|---|---|
| `Ctx.capture_keys(capture)`, `Ctx.release_keys()` | a `KeyCapture` gets every key: `did_key(context, key)`, true to go on. <Esc>, CTRL-C and a mouse event end it | jump |
| `Ctx.set_labels(labels)` | `Label(row, col, text, scope)`: text drawn over the active window's text, until it is replaced or the capture ends | jump |
| `Ctx.set_key_menu(title, items)` | the which-key box with rows of the plugin's (`MenuItem(key, label)`); it only shows. `show_key_help` (0.1) fills it with what can follow the pending keys (`KeyHelp`) | jump, whichkey |
| `Ctx.shown_rows()` | the first and last row the active window shows | jump, autopairs |
| `Ctx.window_height()` (0.15.0) | how many lines the active window has room for, also when the text ends above its bottom | autopairs |

**For all of them.**

| addition | what it is | used by |
|---|---|---|
| `Ctx.did_type(keys)` | Normal mode commands, as `:normal!`: no mapping, no hook, not recorded. In an Insert-mode hook the insert goes on after them | surround, autopairs |
| `Ctx.register_shape(name)`, `Ctx.did_set_register_as(name, text, shape)` | getregtype() and setreg(): "char", "line" or "block" | surround |
| `Ctx.mark(name)` | where a mark is | surround |
| `Ctx.option(name)` | now also gives the options the editor keeps by themselves (`shiftwidth`, `expandtab`, `tabstop` ...) | surround |

The host's side, not for plugins: `Registry.operator_wants`, `did_run_operator`, `text_object`, `typed_for`, `is_capturing`, `feed_capture`,
`end_capture`, and `Edits.is_busy`. The engine looks the keys up in `engine/MED_plugkeys.m31` and calls the plugin through
`MED_editor.KeyHost`, which `ui/MED_host.m31` implements.

Limits: a count before an insert (`3i(`) repeats the characters a hook typed, not its `<C-g>U<Left>` moves.

### 0.11 API 0.13.0 (m3 0.33.0): marks on the text, providers, views

Additive; `0.12` plugins are refused until rebuilt (`Spec` defaults to `0.13`). The proof is the fixture plugin `mock_ai`
(`tests/fixtures/plugins/mock_ai/`: 2,000 streamed tokens in a float and as ghost text), with `tests/t_ext_vtext.m31`,
`python3 tests/plugins_pty.py --only mock_ai` and three golden screens (`tests/screen_pty.py BINARY --mocks`). The consumers named
below are the bundled plugins of C11 and later. Rows count from 0, columns are bytes, `stop` is exclusive.

**Layers** (`ext/MED_ext_vt.m31`). `Ctx.layer(buffer, name)` is a `Layer`: this plugin's marks of one kind in one buffer (nvim's namespace). Each call
replaces what the layer had of that kind. They show in every window on the buffer, and never reach the file, a register or a motion.

| addition | what it is | used by |
|---|---|---|
| `Layer.set_highlights(marks)` | `Highlight(from, stop, scope, priority, is_line)`: a theme scope over the text, over lines too. The scope's colours go over the syntax, a higher `priority` over a lower one; a search match and the selection go over all. `is_line`: whole rows, to the edge of the window | treesitter, search, lsp (diagnostics), diff |
| `Layer.set_texts(texts)` | `VirtualText(row, col, chunks, place, priority)`; a `Chunk(text, scope)` is text in one scope. `Place.End`: after the line, one cell away, cut at the edge. `Place.Inline`: between the characters; the rest moves right and wraps. `Place.Over`: over the characters, not over a selected or matched one | lsp (inlay hints, messages), snippets (ghost text), git (blame) |
| `Layer.set_lines(lines)` | `VirtualLine(row, chunks, is_above, fill)`: a line above or below line `row`; `fill` repeats one cell to the edge | diff (filler), lsp |
| `Layer.clear()` | all of it goes. So it does with `:PluginDisable` and with the buffer | all |
| `Buf.repaint()` | draw soon, without a key. A Layer's calls do it by themselves | all |

Marks follow the text, through `u` as well: text typed at the start of a highlight or at its end stays outside, text typed inside belongs to it.
A mark whose text is deleted is gone and `u` does not bring it back, so a plugin sets its layer again on `TextChanged`. A reload
(`:e!`) takes all of them. In Insert mode the cursor stands before
inline text at its column. The cursor passes virtual lines; `CTRL-E`, `zt` and the mouse count their rows. A closed fold hides the marks in it. A motion
(`gj`, `|`, the wanted column of `j`) counts the columns of the text alone.

**The render hook.** `api.did_render(option, run)`: `run` is `(Ctx, Line)` and is called for each line that is drawn, each time, while the boolean option
`option` is on ("" for always). On the `Line` (`buffer_id`, `row`, `text`, `is_active`) `Line.highlight(from, stop, scope)`,
`Line.overlay(col, text, scope)` and `Line.after(text, scope)` show for this frame only. It is for what follows from the line itself (guides: `│` at the
indent columns; an overlay keeps the background of its cells) or from a table by row. A line costs one call per hook, so it reads no file and does not
measure the buffer. With no hook and no layer a frame does no extra work. Used by guides.

**Providers.** For a language (`filetype`, "" for all).

| addition | what it is | used by |
|---|---|---|
| `api.did_fold_provider(filetype, run)` | `(Ctx) => Option<List<FoldRange>>`, the folds of `:set foldmethod=expr` (rows, both included; nested, never crossing). Asked after a change, on the key path, so it answers from what is at hand: None keeps the folds there are, and `Buf.refresh_folds()` has it asked again when the parse is done. `'foldlevel'` and the z commands work as for `indent`. Without a provider `expr` is `manual`, as before | treesitter, lsp |
| `api.did_indent_provider(filetype, run)` | `(Ctx, row) => Option<int>`, the columns line `row` is indented by: for `=`, and for a line opened with `o`, `O` or <CR>. None: the editor's own rule. `=` goes down line by line, so the lines above are done; `Ctx.reindent_rows()` says which lines it covers. Below 0: the line stays as it is (1.0.0) | treesitter |
| `api.did_completion_source(spec, run)` | rows for the completion popup, below | lsp, snippets |

**Completion sources** (`ext/MED_ext_complete.m31`). The popup, its keys, the matching and the ranking are the core's; rows of several sources and of the
language server are ranked together. CTRL-N and the CTRL-X modes do not ask sources.

| addition | what it is | used by |
|---|---|---|
| `SourceSpec(name, filetype, triggers, is_auto, accept, selected)` | when it is asked: a character of `triggers`, a letter of a word (`is_auto`), and CTRL-Space | lsp, snippets |
| `Query` to `Answer(items, is_incomplete, start)` | `Query.row`, `col`, `start`, `prefix`, `trigger`, `is_manual`. `is_incomplete`: ask again when the word changes. `start`: where the text to replace begins, if not at the word; a source that disagrees with the open popup is left out | lsp |
| `Item(label, text, filter, sort, kind, detail, doc, commit, data)` | one row; `data` is the source's own note | lsp, snippets |
| `Ctx.complete(query, answer)` | the answer when it comes later (return an empty `Answer` first). It is dropped when that popup is gone | lsp |
| `SourceSpec.selected`, `Ctx.update_completion(item)` | a row is selected for 80 ms: fetch its `doc` and give the item back | lsp (resolve) |
| `SourceSpec.accept` | `did_accept(context, item, start)`: true when the source put the text in itself, with edits elsewhere if need be. False (and by default): the core puts `Item.text` in place of the word. Either way it is part of the insert's undo step; `.` repeats only the core's | snippets, lsp (additional edits) |

**Views** (`ext/MED_ui.m31`). A view is a value a `Float` or a `Panel` keeps: it draws in the canvas it is given and answers whether it took a key.

| addition | what it is | used by |
|---|---|---|
| `Canvas.part(x, y, columns, rows)` | a part of a canvas as a canvas; with `MED_ui.divide` that is a split layout inside one float | miller, finder |
| `Input`, `MED_ui.new_input(text)` | one line with a caret: arrows, CTRL-A, CTRL-E, CTRL-W, CTRL-U. `prompt` uses it | finder, search |
| `ListView(rows)` with `Row(text, scope, icon, icon_scope, note)`, `MED_ui.plain_rows(texts)` | a list with a selected row, scrolling, an icon and a note at the right | miller, finder |
| `TreeView(nodes)` with `Node(depth, row, has_children, is_open, data)` | `TreeView.refresh()` after a change of `nodes`; `TreeView.selected()` is an index in `nodes`; `l` opens, `h` closes or goes up, `TreeView.did_toggle()` | explorer |
| `TableView(heads, weights, cells)` | columns that share the width by weight, under a heading | lsp (`:LspInstall`), diff |
| `MED_ui.menu(ctx, id, title, items, keys, run)` | `select` with a key for each row | ai, dap |

`MED_ext.MODE_INSERT` is new beside `MODE_NORMAL`.

The host's side, not for plugins: `Registry.has_renderers`, `paint`, `has_folds_for`, `folds_for`, `indent_for`, `has_source_for`, `ask_sources`, `did_accept`,
`note_selected`, `Buf.decor`, `Buf.owner_name` and `MED_ext_vt.layer_on`. The marks live in `engine/MED_decor.m31` (one `Decor` a buffer, moved by
`Buffer.splice`), are measured by `engine/MED_view.m31` and drawn by `ui/MED_render.m31`.

Limits: a virtual line is one screen row and does not wrap; the wrap marks of `'showbreak'` count as text columns, so inline text is placed after them; with a
language server and `lspcomplete` not `auto`, CTRL-Space opens the server's completions in the finder (plugin `lsp`).

### 0.12 API 0.14.0 (m3 0.33.0): programs, services, buffers that are not files

Additive; `0.13` plugins are refused until rebuilt (`Spec` defaults to `0.14`). The proof is two fixture plugins in `tests/fixtures/plugins/`:
`mock_dap` (a debugger on `tests/fixtures/fake_dap.py`) and `mock_remote` (files of another host), with `tests/t_ext_rpc.m31` and
`python3 tests/plugins_pty.py --only mock_dap,mock_remote`. Consumers not bundled yet are named by the milestone that brings them.

**Services** (`ext/MED_service.m31`). A plugin never imports another one. It asks for an id, and whoever provides the id answers. One provider for each
id: a second one is refused with a message, unless the first is switched off. **No provider** means: not built in, switched off, or not activated yet. The consumer then gets the empty
answer of the table and must work with it; it never waits and reports no error.

| id (constant) | the provider calls, in `activate` | the consumer calls | without a provider | provider; consumers |
|---|---|---|---|---|
| `icon` (`ICON`) | `did_provide_icons(api, run)`, `run`: `(Ctx, str name, str kind) => Option<Icon>` | `Option<Icon> icon(Ctx, str name, str kind)` | None: draw no icon and no gap for one. The provider answers None too while `:set noicons` holds | icons; explorer, finder, statusline, miller |
| `diagnostics.summary` (`DIAGNOSTICS`) | `did_provide_diagnostics(api, run)`, `run`: `(Ctx, Subject) => Option<Diagnostics>` | `Option<Diagnostics> diagnostics(Ctx, Subject)` | None: show no counts | lsp (C15); statusline, explorer |
| `vcs.summary` (`VCS`) | `did_provide_vcs(api, run)`, `run`: `(Ctx, Subject) => Option<Vcs>` | `Option<Vcs> vcs(Ctx, Subject)` | None: show no branch, no counts, no state | git; statusline, explorer |
| `vcs.hunks` (`HUNKS`) | `did_provide_hunks(api, run)`, `run`: `(Ctx, int buffer_id) => List<Hunk>` | `List<Hunk> hunks(Ctx, int buffer_id)` | an empty list | git; diff |
| `snippet.expand` (`SNIPPET`) | `did_provide_snippets(api, run)`, `run`: `(Ctx, str body, Pos from, Pos stop) => bool` | `bool did_expand_snippet(Ctx, str body, Pos from, Pos stop)` | false, and nothing changed: insert plain text | snippets (C15); lsp |

* `Subject`: `of_buffer(id)` or `of_path(absolute)`. A provider answers None for a subject it knows nothing of.
* `Icon(text, scope)`: one symbol of one or two cells and the theme scope of its colour. `name` is a file or directory name (a path will do), `kind`
  is `"file"`, `"directory"` or `"open"` (an open directory). Ask when rows are made; `Panel.draw` has no `Ctx`.
* `Diagnostics(errors, warnings, infos, hints, busy)`: for a directory, the sums of the files below it. `busy` is what the server does (`"LSP: indexing"`),
  `""` when it is idle.
* `Vcs(branch, has_hunks, added, changed, removed, state)`: `added`, `changed` and `removed` count hunks, and mean something only with `has_hunks`. `state` is
  the letters of `git status --short` (`M A D R U ?? !!`), `" "` unchanged, `""` not known. Today git answers for open buffers only, with `state` `""`.
* `Hunk(row, count)`: from top to bottom; `count` is 0 where lines were only removed.
* `did_expand_snippet` replaces the text from `from` to `stop` (exclusive) of the context's buffer by `body` in the syntax of the Language Server
  Protocol and puts the cursor in the first tabstop. It is part of the undo step that is open. A client that tells a server it takes snippets asks
  `context.has_service(MED_service.SNIPPET)` first.

A provider with triggers answers only once it is active: let it activate at `Ready`, or name in its triggers what makes the question sensible. Below the typed
calls, for ids of your own:

| addition | what it is | used by |
|---|---|---|
| `api.did_service(id, run)` | answer `id`; `run` is `(Ctx, json.Value) => Option<json.Value>` and runs as the provider, on the asker's buffer | git; icons, lsp, snippets |
| `Ctx.service(id, request)`, `Ctx.has_service(id)` | the answer, or None. The call is direct, so a provider answers from what it has at hand: no file, no program | statusline, explorer, lsp |

**Programs** (`ext/MED_ext_proc.m31`). `Ctx.run` waits and `Ctx.background` reports at the end; these talk to a program while it runs.

| addition | what it is | used by |
|---|---|---|
| `Ctx.proc_spawn(spec, run)` | start `ProcSpec(name, argv, directory, environment, restarts)` and get a `Process`; `run` is `(Ctx, Process, ProcEvent)`: `Started`, `Output(bytes)`, `Errors(str)`, `Exited(int)`, `Failed(str)`, on the ticks that follow (every 50 ms while a program runs) | lsp, finder (rg), treesitter |
| `Process.did_write(data)`, `Process.close_input()`, `Process.queued()` | send bytes. It never waits: what the program does not read yet is queued | lsp, `mock_dap` |
| `Process.stop(grace_ms)`, `Process.kill()` | end it: closed input, after `grace_ms` SIGTERM, 1 s later SIGKILL. `Exited` follows, no restart | lsp |
| `Process.is_running()`, `pid()`, `exit_code()`, `restarts()`, `log()` | how it is; `log` is the last 4,000 bytes of its standard error | lsp (`:Lsp`) |
| `ProcSpec.restarts` | start it again that many times in a row when it ends by itself, after 250 ms, 500 ms ...; the count begins anew after 10 s of life | lsp |
| `LineReader.feed(data)`, `rest()` | `Output` bytes as whole lines | finder |
| `Ctx.proc_start(process, run)` | start a `Process(spec)` you made, or one that ended | MED_rpc |
| `Ctx.proc_wait(process, ms)` | wait for its next events, in a write hook or a buffer source | MED_rpc |

All programs of a plugin end with the editor (300 ms, then SIGKILL) and with `:PluginDisable`. At most 1 MB of one program is read on one tick; the rest
waits in the pipe. The screen is drawn again only when a handler changed something it shows.

**JSON-RPC** (`ext/MED_rpc.m31`).

| addition | what it is | used by |
|---|---|---|
| `MED_rpc.start(ctx, ClientSpec(process, codec), run)` | a server on its standard streams. `run` is `(Ctx, Client, Message)` for what the server sends unasked: `kind` is `"notification"`, `"request"`, or `"started"` (say hello, also after a restart), `"exited"`, `"failed"` | lsp, `mock_dap` |
| `Client.request(ctx, method, parameters, reply)`, `Client.cancel(ctx, id)` (`ctx` since 0.17.0) | ask; `reply` is `(Ctx, Message)` and comes once, with `is_error` when the server refuses or ends. The answer of `request` is the number for `cancel`; 0: the server does not run, and `reply` is not called. `cancel`: it does not come (telling the server is the plugin's: `$/cancelRequest`) | lsp |
| `Client.await(ctx, method, parameters, ms)` | ask and wait, for format-on-save in `BufferWritePre`; None when the time ran out. Other messages wait for the next tick | lsp |
| `Client.notify(method, parameters)`, `respond(message, result)`, `refuse(message, code, text)`, `stop(grace_ms)` | the rest of the conversation; `Client.process` is the `Process` | lsp |
| `Codec`, `json_rpc()` | how messages are written and read. The default is JSON-RPC 2.0; `mock_dap` has the Debug Adapter Protocol in 40 lines | `mock_dap` |
| `frame(body)`, `Reader.feed(data)` | the `Content-Length` framing alone | `mock_dap`, tests |
| `object(keys, values)`, `array`, `text`, `number`, `flag`, `member(value, key)`, `keys_of`, `text_of`, `int_of`, `items_of`, `is_null`, `is_true`, `encode` | `json.Value` without a `match` for each member | lsp, MED_service |

**HTTP** (`ext/MED_util.m31`). `MED_util.fetch(ctx, HttpRequest(url, method, headers, body, output, timeout_s, max_bytes), run)`: `run` is `(Ctx, HttpAnswer)` and
comes once, with `status`, `body` and `problem`; `HttpAnswer.is_ok()` is a whole answer with a 2xx status. `output` downloads to a file. It runs the program `curl`,
which has the user's certificates and proxy; without it `problem` says that it could not be started. Only `http`, `https` and `file` addresses; a redirect does
not leave `https`. Headers and body go through a pipe, not the argument list. Used by lsp (`:LspInstall`) and treesitter (grammars).

**Before a write.** A `BufferWritePre` handler may change the buffer: its edits are written and are one undo step. New is the limit.

| addition | what it is | used by |
|---|---|---|
| `HookOpts.timeout_ms` | how long the handler may hold up the write: `WRITE_HOOK_MS` (500), at most `MAX_WRITE_HOOK_MS` (5,000). What waits in it (`run`, `run_in`, `proc_wait`, `Client.await`) is cut off then, the file is written, and the message line says `ext NAME: took longer than 500 ms before the write` | lsp (format on save) |
| `Ctx.time_for(ms)` | the part of `ms` a handler may still wait | MED_rpc |

A handler that computes cannot be interrupted: it holds up the write until it returns and is reported then. Each handler has its own limit.

**Buffer sources.** `api.did_buffer_source(scheme, source)`: `:e scheme://NAME`, `:w`, `:e!` and `:checktime` go to the plugin. Used by `mock_remote`.

| `BufferSource` | what it answers |
|---|---|
| `read(ctx, name)` | the text. `name` is the whole `scheme://...` |
| `write(ctx, name, text)` | Err keeps the buffer modified and shows the reason |
| `stat(ctx, name)` | `SourceStat(stamp)`, any text that changes with the content; None: there is no such text yet, and the write makes it |

Everything else is as for a file: encodings and line ends, hooks, undo files, recovery, the finder over open buffers (`Ctx.pick_files`). `MED_ext.scheme_of(name)` is
the scheme, `""` for a path; `Ctx.absolute_path()` gives the name as it is, and `Ctx.directory()` is `""`. The editor waits for each call, at
most `SOURCE_MS` (5,000), and only when the user asked for it; it does not look for changes by itself. A plugin with a source has no triggers: a scheme
nobody has registered yet is a file name.

`Ctx.status()` gets its branch and counts from `vcs.summary`. The calls this slice deprecated are gone since 0.16 (section 0.16).

The host's side, not for plugins: `Registry.has_source`, `source_stamp`, `source_read`, `source_write`, `has_procs`, `did_poll_procs`; `Process.begin`, `collect`,
`take_events`, `end_now`, `is_over`, `wake`.

### 0.13 API 0.15.0 (m3 0.33.0): selections and cursors that are not the user's

Additive; `0.14` plugins are refused until rebuilt (`Spec` defaults to `0.15`). The proof is the fixture plugin `mock_collab`, which tells its peers
where the user's cursors are and shows theirs: `python3 tests/plugins_pty.py --only mock_collab`.

m3 has several cursors since 0.33.0 (docs/CORE-AND-PLUGINS.md D1). They are the core's: a plugin reads them and cannot move or add one. A command, an operator
or a text object of a plugin runs once at each cursor, so most plugins need nothing new.

| addition | what it is | used by |
|---|---|---|
| `Buf.selections()` | `List<Selection>`: every cursor in the buffer, the primary first. `Selection(anchor, head, kind, is_primary)`: `head` is the cursor, `kind` a `SelectionKind` (`None`, `Char`, `Line`, `Block`); with `None` `anchor` is `head`. Both ends are included. A copy, taken when it is asked for; an empty list for a closed buffer | `mock_collab` |
| `Layer.set_cursors(cursors)` | `List<Caret>`, `Caret(place, scope)`: show the character at `place`, or a blank cell at the end of the line, in a theme scope (`ui.cursor` by default). They replace the ones the layer had and leave its `set_texts` alone. They move with the text, and go with a deleted line, `Layer.clear` or `:PluginDisable` | `mock_collab` |
| `api.did_file_settings(run)` | `run` is `(str path, str filetype) => FileSettings`: options for a file by its absolute path (it may not exist yet), asked when the buffer is made and when its file is read again. `FileSettings.options` are arguments of `:set` (`"shiftwidth=4"`), kept for this buffer; `FileSettings.final_newline` is whether the file ends in a newline when written, None as it was read. They come after the keymap file and before `.m3.toml`; of several plugins the last wins. Not asked under `-u NONE`, nor when the plugin is off | `editorconfig` |
| `Ctx.poll(run)` | `run` is a `PollFn`, `bool is_waiting(Ctx context)`: called about every 16 ms until it answers false. For a plugin that computes on a thread of its own (`spawn`) and fetches the result; it must not wait. One for each plugin: a call while it runs changes nothing. An idle editor has no poll, so end it when there is nothing to fetch | `treesitter` |

What such a cursor has selected is a `Layer.set_highlights` with the scope `ui.selection`. There is no event for a cursor that moved: compare `selections()`
on `Tick`, as `mock_collab` does.

The host's side, not for plugins: `Registry.has_polls`, `has_file_settings`, `settings_for`.

**Named finder lists.** The prompt, the ranking, the keys, the toggles, the preview and the drawing of a finder list are the core's (`ui/MED_picker.m31`);
what a list holds can be a plugin's. The `finder` plugin gives `files`, `grep`, `buffers`, `recent`, `lines`, `commands`, `word` and `todos` that way
(`plugins/finder/`, tests `plugins/finder/tests/t_finder.m31`).

| addition | what it is | used by |
|---|---|---|
| `Registry.did_picker(spec, run)` | register the list `spec.name`; false (and a message) for a name that is taken. The leader rows `picker:NAME` and `Ctx.open_picker(NAME, arg)` open it. It goes with `:PluginDisable` | finder |
| `PickerSpec(name, title, kind, is_path)` | `kind`, a `PickerKind`: `List` (rows ranked as text), `Files` (ranked by file name, with the percentage and the frecency mark), `Buffers` (`buffer_id` is what a row opens), `Search` (the prompt goes to the source, which does the search), `Commands` (rows are actions). `is_path`: rank a `List` of paths as files are | finder |
| `PickerSource`: `ask(ctx, query)`, `mark(ctx, entry)`, `did_close(ctx)` | the interface `run` has. `ask` finds the rows, at once or over later ticks; Ok(false) opens nothing. `mark` is the symbol in front of a drawn row (`Chunk`: text and scope), None for none. `did_close`: stop what still runs | finder |
| `PickerQuery(serial, text, has_hidden, has_ignored, is_fixed)` | one question to the source: the prompt of a `Search`, else the argument the list was opened with, and the toggles | finder |
| `Ctx.picker_add(query, entries, is_done)` | give rows for `query`; rows for an older question, or for a list that was closed, are dropped | finder |
| `Ctx.has_picker(name)` | whether a plugin that is on gives the list. A plugin that opens another's list asks first and has an answer for no | todo |
| `PickEntry.buffer_id`, `heat`, `stamp` | the buffer a row stands for; how often and how lately its file was used (thousandths of a visit, epoch seconds), which orders `Files` rows | finder |
| `Ctx.buffer_list()` | `List<BufferInfo>`: the buffers of `:ls`, named as it names them | finder |
| `Ctx.palette()` | the rows of the command palette: every key and command that is on, as `PickEntry` with its action | finder |
| `Ctx.has_program(name)` | whether `name` is an executable on `$PATH` | finder |
| `MED_util.matcher(query, is_fixed)`, `Matcher.find_in(text, limit)`, `MED_util.searchable(path)` | the text search of `:vimgrep`: literal or regex with smart case, the hits as `LineHit(row, column, text)`; `searchable` reads a file unless it is binary or too large | finder, the core's `:vimgrep` |

**Following the user through a text.** What the tabstops of a snippet need: to know where the text went, and to have <Tab> only while there is somewhere to
go. The `snippets` plugin is the consumer (`plugins/snippets/`, tests `plugins/snippets/tests/t_snippets.m31` and its nvim oracle).

| addition | what it is | used by |
|---|---|---|
| `Registry.did_follower(keys, run)` | `run` is a `Follower`; `keys` (Vim notation) are the ones it is asked about in Insert and Select mode, before mappings of the mode's own and Insert-mode hooks | snippets |
| `Follower.is_wanted(ctx, key)`, `take(ctx, key)` | whether it takes the key (nothing may change here), and the key. With several cursors it is the primary's alone | snippets |
| `Ctx.follow()`, `Ctx.unfollow()` | from now on, in this buffer, the follower also hears of every key and change. Each buffer has one follower at a time. Undo, redo and `:PluginDisable` end it | snippets |
| `Follower.did_key(ctx)` | a key has acted, in a macro too. Edits made here belong to the insert, or are a step of their own in Normal mode | snippets |
| `Follower.did_change(buffer_id, from, stop, text)` | one change, by whomever, while it happens: move your positions, nothing else. `did_end(buffer_id)`: undo, redo or the switch ended it | snippets |
| `Ctx.select(from, stop)` | Select mode over the text: a typed key replaces it, <BS> removes it, <Esc> leaves. `Ctx.is_selecting()` tells it from Visual mode | snippets |
| `Ctx.start_insert(position)` | go on in Insert mode there. This and `select` happen when the handler returns; the last call counts | snippets |
| `Registry.config_directory` | where the user's keymap file is, for files read beside it in `activate`; "" in a clean run | snippets |
| `MED_util.vim_pattern(source, is_ignorecase)`, `VimPattern.find_all(text, is_global)` | the editor's own regex language on any text: `VimMatch(from, stop, groups)`, in bytes. None for a pattern that does not compile | snippets (transforms) |

The host's side, not for plugins: `Registry.taker_of`, `take_key`, `did_follow`, `note_change`, `end_follow`.

The service `file.visited` (`MED_service.VISITED`): a provider calls `did_count_visits(api, run)`, `run`: `(Ctx, str absolute) => void`; `Ctx.note_visit(absolute)`
asks it. Without a provider a visit is not counted. Provider: finder; consumer: session.

**Directories.** `api.did_directories(driver)`: the plugin shows directories as buffers, for `:e DIR`, `m3 DIR` and `Ctx.open_directory`. One plugin does;
without one `:e DIR` says `"DIR" is a directory` and opens nothing. The proof is `plugins/explorer/tests/t_explore.m31`.

| addition | what it is | used by |
|---|---|---|
| `DirectoryDriver.list(ctx, directory, focus)` | the text, a `DirectoryText(lines, row)`; `row` is where the cursor starts, `focus` the entry it should be on ("" for none). It is asked each time the directory is opened or read again | explorer |
| `DirectoryDriver.did_key(ctx, directory, keys)` | Normal mode: `keys` are the keys of the command so far, asked after each one (`g`, then `g` and `h`). True: the plugin did the command; false: the editor goes on | explorer |
| `Ctx.open_directory(directory, focus, how)` | show it here (0), in a window below (1) or beside (2). In a directory buffer 0 takes that buffer's place, so the same directory again reads it anew | explorer |

The host keeps the buffer: its text cannot be edited (E21) or written (E382), and it is closed when a key in it opened something else and no window shows it.
In its commands `Ctx.file` is the directory. The host's side, not for plugins: `Registry.is_directories_live`, `directory_owner_index`.

A plugin's command may be abbreviated while the abbreviation names one command (`:Vex`), as Vim does with user commands.

**Operators and options** (additions to 0.10 and 0.9).

| addition | what it is | used by |
|---|---|---|
| `OperatorSpec.option` | a bool option that switches the operator, read at each key; while it is off the keys are the editor's own (Visual `S` is Vim's `S`) | surround |
| `Operation.is_inclusive` | the motion was an inclusive one: tells `$` in an empty line (that line) from `w` there (nothing), where `area` is empty both times | surround |
| `new_option(NAME, ...)` with the plugin's own name | an option may be called as the plugin is, with nothing after it: the switch of the whole feature | surround |
| `OptionSpec.flag` | for a "str" option that is a switch too: the value of `:set NAME`; `:set noNAME` gives `off`, `:set NAME!` flips. Set it on what `new_option` returns | icons |

`Ctx.did_type` may also be called from `InputFn.next`: the keys do not go to the operator that waits.

### 0.14 API 0.15.1 (m3 0.33.0): what the language server client needs

Additive. The first user is the plugin `lsp`.

| addition | what it is | used by |
|---|---|---|
| `SourceSpec.debounce_ms` | ask the completion source only when the typing has rested this long; CTRL-Space does not wait | lsp |
| `SourceSpec.is_on`, since 0.17.0 `Ctx.set_source_on(name, is_on)` | the plugin turns it off while the source has nothing to offer in the active buffer: the keys are then the editor's | lsp |
| `Item.is_preselect` | selected from the start while nothing is typed | lsp |
| `Sign.priority`, `Sign.is_bold` | several plugins may give one buffer signs; of those of a row the highest is drawn | lsp (diagnostics over git's) |
| `Ctx.set_buffer_signs(buffer, signs, is_reserved)` | `set_signs` for a buffer that is not the active one | lsp |
| `Layer.clear_highlights(first, stop)` | the highlights of the rows `first` up to `stop` (not included) go; those of a changed line are outdated | lsp (semantic tokens) |
| `Ctx.load_buffer(absolute)` | the `Buf` of a file, read into a buffer no window shows when there is none: to edit a file the user has not opened | lsp (rename over files) |
| `Ctx.jump_to(absolute, position)` | go to a position in a file, with a jump mark | lsp (definition) |
| `Ctx.pick_list_for(title, entries, query)` | `pick_list` with a query typed already | lsp (completions in the finder) |
| `Spec.themes` with `MED_ext.theme(name, text)` | colour themes as data: `text(name)` gives the lines of the file (the format of `~/.config/m3/themes/NAME.toml`) when the theme is chosen. `:theme`, `--theme`, the keymap file, the theme picker and `inherits` know them while the plugin is on, before it has activated. The core's `default` and the user's files win over a plugin's theme of the same name | themes |
| `Spec.lines` with `ProfileLine(profiles, line)` | ex lines that run when a keymap profile comes into force, after the maps: options and the plugin's own commands | lsp (the formatters of `nvim`) |
| `Ctx.redraw()` | draw the screen again after this handler, when something changed that the host asks the plugin for (a label of `did_bar`) | statusline (icons) |

Also in `MED_util`, for a plugin that replaces what it found: `Matcher.matches_in(line)`, every match in one line as `LineMatch(from, stop, groups)` (bytes, `stop` not
included; `groups[0]` is the match and the others the groups of the regex, as the line spells them), and `Matcher.is_regex()`, false when the query is taken as plain text.
Used by search.

`Ctx.rename_buffer` works for several buffers in one handler and for hidden ones. An option a plugin declares may be named like the plugin (`lsp`) or begin
with its name (`lspcomplete`, `lsp_registry`). The host's side: `Registry.sign_at`, `source_wait`, `profile_lines`, `themes`, `StatusFeed.load_buffer`, `rename_buffer`.

### 0.15 API 0.15.2 (m3 0.33.0): what is drawn between two states

Additive. The user is the plugin `smooth`.

The editor settles where a window and the cursor are, then draws. A plugin that animates draws the way there: `api.did_animate(animator)`, one
plugin in a build. Without one every frame shows the state at once. An `Animator` cannot change where a scroll ends, only which line the active window is drawn from
meanwhile; the host keeps the cursor row inside the window and gives a mouse click the line that is on the screen.

| addition | what it is | used by |
|---|---|---|
| `Registry.did_animate(animator)` | register the `Animator`; `:PluginDisable` takes it out | smooth |
| `Animator.top(context, view)` | first in a frame: the line to draw the active window from, `view.top` or one on the way to it. The one place that has a `Ctx`, so options are read here | smooth (scrolling) |
| `Animator.draw(view, screen)` | the windows are drawn, floats and popups are not yet | smooth (the yank flash) |
| `Animator.is_popup_moving(popup)`, `Animator.draw_popup(screen)` | a popup (a number for its kind, 0 for none) is about to be drawn; true: `draw_popup` runs after it and `screen` still knows what was under it | smooth (the fade) |
| `Animator.did_tick(elapsed_ms, frame_us)`, `Animator.wait_ms()` | the timer, with the time the last frame took: true draws a frame; the milliseconds to the next tick while something moves, 0 at rest | smooth |
| `MED_ext_frame.View` | the active window: `key`, `change_count`, `top`, `rows`, `can_move` (false with `--no-anim`, after a macro, while input waits, without focus), the last yank (`yank_count`, `yank_from`, `yank_stop`, `is_yank_lines`), the place of the text (`x`, `y`, `width`, `left`) | smooth |
| `View.line_count()`, `View.line(row)`, `View.row_of(row)`, `View.column_of(row, col)` | the text, and where it is in the window; `row_of` is -1 for a line without one row of its own | smooth |
| `MED_ext_frame.Screen` | the cells of the frame: `x`, `y`, `width`, `height`, `is_truecolour`, `is_transparent` (make no background up), `text_colour` and `page_colour` for the terminal's own | smooth |
| `Screen.has_cell(x, y)`, `Screen.look_at(x, y)`, `Screen.look_under(x, y)`, `Screen.is_popup_cell(x, y)`, `Screen.scope_look(scope)`, `Screen.ink_for(paper)` | the `Look` (`ink`, `paper`) of a cell, of the cell before the popup, of a theme scope, as 0xRRGGBB or `NO_COLOUR`; whether the popup changed the cell; a text colour that can be read on `paper` | smooth |
| `Screen.paint(x, y, ink, paper)`, `Screen.reverse(x, y)`, `Screen.dim(x, y)` | change the look of a cell, never its text | smooth |
| `MED_ext.new_kept_option(name, kind, default, summary)` | `new_option` for an option that was the editor's before it was the plugin's: it keeps the name users have in their files | smooth (`animate`, `animatetime` ...), todo (`todohl`), git, guides, statusline, explorer, finder, lsp |

All of it runs in every frame: read no file and start nothing there. The host's side: `Registry.is_animator_live`, `animator_owner_index`,
`MED_ext_frame.view_of`, `screen_over`, `Screen.keep`.

**What the two-window diff needs** (additive, no version of its own).

| addition | what it is | used by |
|---|---|---|
| `Registry.did_bind_windows(run)` | `run` is `(Ctx, List<Window>) => List<Window>`: asked in each frame that shows two windows or more, once the active window's place is known. It gives the other windows it wants to stand elsewhere, with `top`, `skip`, `left` and `cursor` changed; one it does not name scrolls by itself. A window on the active window's buffer cannot be placed. It runs while the screen is drawn: read only | diff |
| `Window(id, buffer_id, is_active, rows, top, skip, left, cursor)` | `top` is the first line shown, `skip` how many of its screen rows (virtual lines above and below it count) are scrolled off, `left` the first column with `nowrap` | diff |
| `Ctx.within(buffer)` | a `Ctx` for another buffer: its own keys (`did_map`, `did_unmap`), its cursor. A finder, a float or a message is asked of the handler's own `Ctx`. None for a closed buffer | diff |
| `Ctx.count()` | the count typed before mapped keys (`3]c`), 0 for none | diff |
| the scopes `SCOPE.tint`, `SCOPE.tint-strong` | a background with a part of SCOPE's text colour mixed into the theme's own, so the text keeps its colours. A theme may define them itself. In a theme of the terminal's colours: SCOPE, and SCOPE reversed | diff |
| a command named like one of nvim's that the core does not have (`diffthis`, `terminal`) | `CommandSpec` and `did_command` take it in lower case | diff, terminal |

The host's side, not for plugins: `Registry.has_binders`, `placed_windows`.

Also in 0.15.2, for floats that are not dialogs. `Toast` and `Ctx.set_toasts` (0.3.0) are gone: only `notify` used them, and it now opens a float per message.

| addition | what it is | used by |
|---|---|---|
| `MED_ext.ABOVE_POPUPS` | the `FloatSpec.layer` from which a float is drawn over the finder, the key menu and the completion popup | notify |
| `Canvas.frame(title, scope)` | a rounded frame around the canvas in the colour of a theme scope on the popup background, for a float with `border: "none"` | notify |
| `Ctx.screen_size()` | [columns, rows] that windows and floats share, of the last frame: to place a float by its distance from the right or the bottom, and to see in `did_tick` that the screen changed | notify |
| `MED_util.text_cells(text)` | the cells a text takes on the screen | notify |

`Ctx.float_open` and `float_close` redraw the screen from any handler, also one that no key started.

### 0.16 API 0.16.0 (m3 0.33.0): the clean-up before the freeze

The calls that were deprecated are gone and every public call has a row in this document. It is the shape meant for 1.0.0, but **not frozen**: m3's objects refer to
each other in loops (the app holds the editor, the editor the app, and the plugin registry both), and the fix, which needs m31 phase 2, may change what a plugin is
handed and what it may keep. API 1.0.0 comes with m3 1.0.0, after that fix (docs/NORTH-STAR.md section 8 row 22); docs/STABILITY.md is what it will promise. Gone since 0.15, each because something better took its place:

| gone | write instead |
|---|---|
| `Ctx.editor` | the calls of `Ctx`, and `Ctx.buffer()` for the text |
| `GitSummary`, `Ctx.set_git_summary`, `Registry.git_summary_of` | the service `vcs.summary`: `MED_service.did_provide_vcs` to answer, `MED_service.vcs` to ask (0.12) |
| `Ctx.set_hunk_spans` | `Registry.did_text_object` for `ih` and `ah`, the service `vcs.hunks` for other plugins |
| `Spec.api_patch`, `MED_ext.API_PATCH`, `is_compatible_with` | nothing: a patch never adds or takes away, so `Spec.api_major` and `Spec.api_minor` say it all |

Small calls no section above names:

| call | what it is |
|---|---|
| `MED_ext.map_call(mode, keys, run, desc)`, `MED_ext.map_keys(mode, keys, typed, desc)` | a `MapSpec` that calls a function, or types keys as the right-hand side of a `:noremap` does |
| `MED_ext.event_name(event)`, `event_from_name(name)`, `event_index(event)`, `event_at(index)`, `mode_letter(mode)` | the names of events in a `Trigger` (`buffer_write_pre`), their order, and the letter of a `MapMode` |
| `MED_ext.is_valid_name(name)`, `is_valid_plugin_name(name)` | whether a command or a plugin may be called that |
| `Ctx.has_signs()` | whether this plugin's signs are still on the buffer; `:PluginDisable` takes them off |
| `SelectionKind.eq(other)` | compares the kinds that `Buf.selections()` gives |
| `Debounce.touch()`, `Debounce.did_fire(elapsed_ms)` | something happened; true once, when nothing has for the whole wait |
| `Throttle.is_due(elapsed_ms)` | true at most once in each interval |
| `Once.is_first()` | true the first time it is asked |

**The host's side of `Registry`, not for plugins.** These are public because the front end (`ui/`), `m3.m31` and the unit tests are other modules. A plugin has no use for them,
`docs/STABILITY.md` does not cover them, and a minor may change them.

| what the front end does with it | functions |
|---|---|
| plugins and their state | `has_current`, `find_plugin`, `plugin_names`, `built_in_names`, `plugin_table`, `state_text`, `did_activate`, `activate_eager`, `set_off`, `is_extension_off`, `is_in_profile`, `group_label` |
| commands and keys | `has_command`, `command_names`, `listed_command_names`, `map_lines`, `unmap_lines`, `map_lines_of`, `unmap_lines_of`, `close_key_help` |
| drawing | `is_bar_live`, `has_decorators`, `decorate`, `is_sign_column_wanted`, `put_segment`, `segments`, `MED_ext.canvas_over` |
| floats, panes, the panel | `float_index`, `focused_float`, `has_floats`, `is_panes_live`, `pane_owner_index`, `is_panel_live`, `panel_owner_index`, `panel_columns` |
| finder lists | `has_preview`, `preview_lines`, `picker_spec`, `did_ask_picker`, `picker_mark`, `close_picker` |
| time and jobs | `is_tick_wanted`, `did_poll_jobs`, `stop_jobs`, `Ctx.close_edits` |

### 0.17 API 0.17.0: nothing a plugin keeps leads back to the editor

m3 counts references, so two objects that hold each other are never freed, and from 0.17 on m31 refuses a type that can lead back to itself. The registry holds the plugins. What a
plugin keeps must therefore not hold the registry, a buffer or the app. Those are now reached through `Ctx`, which lives for one call.

**The rule: keep numbers, names and your own data. Never keep a `Ctx`, a `Buf` or a `Layer`, and capture none in a function that runs later.** Each call gives you a fresh `Ctx`.

| you wrote | write instead |
|---|---|
| a field `MED_ext_buf.Buf` | `int buffer_id`, and `context.buffer_of(buffer_id)` where you need it: None when the buffer is closed. Numbers are never used again |
| a field `MED_ext_vt.Layer` | the number and the layer's name: `context.layer(buffer, name)` is the same layer every time |
| a reply or a job that captures `buffer` | capture its number |
| `client.request(method, parameters, reply)`, `client.cancel(id)` | `client.request(context, method, parameters, reply)`, `client.cancel(context, id)`. A `MED_rpc.Client` may be kept: the registry has the replies, as long as the program runs. `client.is_waiting(id)` says whether an answer is still to come |
| a kept `SourceSpec`, to set its `is_on` | `context.set_source_on(name, is_on)` |
| `buffer.did_replace(from, stop, text)`, `buffer.did_set_lines(first, stop, lines)` | `context.did_replace_in(buffer, from, stop, text)`, `context.did_set_lines(buffer, first, stop, lines)`: an edit may reach the plugin that follows the user through the text, and the `Ctx` knows the way there |
| a kept function that captures the object it is kept in | give the function, or the object, to the call that needs it |

New with it, for a protocol that is not `MED_rpc`: `Ctx.proc_expect(process, id, run)` has `run` called for answer `id` of a program, `Ctx.proc_answer(process, id)` says that the answer is there (who waits goes
on, once) and `Ctx.proc_forget(process, id)` that nobody waits any more. What waits goes when the program is over or the plugin is switched off.

For a host or a test:

| was | is |
|---|---|
| `Registry.feed`, `Registry.edits.host` | `MED_ext.context(registry, editor, file, host: buffers, feed: answers)`; both may be left out (`MED_ext_buf.no_host()`, `MED_ext.no_feed()`). With an App: `app.context_for(editor, file)` |
| `Registry.set_off(owner, is_off)` | `Registry.set_off(owner, is_off, host)`: the marks on the buffers of `host` go |
| `editor.key_host = buffers`, `editor.front = app` | a `MED_editor.Host(keys:, front:)`, given to each call that needs it: `MED_ex.feed(editor, host, key)`, `editor.change(host, from, stop, text)`, `editor.did_undo(host)`. `MED_editor.no_host()` where neither plugins nor a front end take part, `app.host()` with an App, `MED_editor.Host(keys: MED_host.KeyCalls(buffers, feed, MED_editor.no_front_end()))` for plugins without one. Make it for the call and do not keep it |
| a `Ctx` of a test whose plugin edits or runs commands | `MED_ext.context(..., engine: host)`; left out, it is `MED_editor.no_host()` |
| `context.notice`, `context.has_pick` and the other fields the app reads afterwards | `context.asked.notice`, `context.asked.has_pick` ... (`MED_ext.Asked`) |

m3 is built with m31 0.17, which changes three things a plugin may run into:

| you wrote | write instead |
|---|---|
| `xs.slice(a, b)`, `data.substr(a, n)`, `data.trim()` or `data.split(...)` (bytes), to keep or to change the result | `clone(xs.slice(a, b))` and so on. The result is now a read-only part of `xs`: it follows a change of `xs`, and the list may not shrink while the part is in use. To read it at once, leave it |
| `Map<str, json.Value>` for the members of a JSON object | `OrderedMap<str, json.Value>`: the members keep the order of the text |
| a JSON value built with `json.Value.Object(...)` and the like, or a value of your own set into a parsed document | `MED_rpc.object`, `array`, `text`, `number` and `flag`: they copy their parts, so that values of different documents go together. Set directly into a parsed document, a value made outside of it stops the program |
| a string of a parsed document, to keep | `clone` of it: it keeps the whole document in memory otherwise |

## 1. What an extension is

An extension is **an m31 module that is compiled into the m3 binary**. m31 compiles ahead of time to C (`m31c`),
so nothing is loaded at run time: changing the set of extensions means building m3 again.

**Layout and naming.** One file `ext/MEDX_<name>.m31` (or any `PREFIX_name.m31`, see below). It follows the repo
rules: module names are global to a program and take an upper-case prefix (`m31`'s naming decision), values and
functions are `snake_case` of three letters or more, and `m31c -lint` runs over the whole tree. The in-repo samples use the prefix `MEDX_`
(m3 extension); an extension kept in its own repository uses its own prefix (`MYGIT_status`), because two modules
with the same name cannot coexist. The file exports one function:

```
import ext.MED_ext;

pub void register(MED_ext.Registry api) {
    if (!api.did_declare("TrimWhitespace", "strip trailing blanks on write", MED_ext.API_MAJOR, MED_ext.API_MINOR)) {
        return;
    }
    api.did_hook(MED_ext.Event.BufferWritePre, (MED_ext.Ctx context, MED_ext.Info info) => trim_all(context));
}
```

`register` runs once, before the keymap file is read. It declares the extension (a name that starts with a
capital letter, a summary, the API version it was written for) and registers handlers. A handler is a lambda or a
function value that fits one of the one-method interfaces `Hook`, `CommandFn` and `JobFn`; a lambda may capture
the state the extension needs. m31 has no mutable module variables, so an extension keeps state in objects it
captures, or in the registry's statusline segments.

**Selecting extensions at build time.** `ext/MED_ext_enabled.m31` is the registry of built-in extensions. The
checked-in file is empty, so the default build contains no extension and its behaviour is that of m3 without this
feature. `scripts/build.sh` generates a replacement for one build:

```
M31_ROOT=... LANGC=... bash scripts/build.sh --ext MEDX_trim_whitespace
M31_ROOT=... LANGC=... bash scripts/build.sh --ext MYGIT_status,MEDX_trim_whitespace --ext-dir ~/src/m3-ext -o m3-mine
M3_EXT=MEDX_trim_whitespace bash scripts/build.sh          # the same through the environment
```

A name is a file name without `.m31`, looked up in `ext/` and then in `--ext-dir` (or `$M3_EXT_DIR`). Without
`--ext` and `$M3_EXT` the script reads the names in `ext/enabled.txt` (one per line or comma separated, `#` comments)
when that file exists. Order is the order of `register` calls and decides conflicts (section 6). The script
does not edit the checkout: it builds on a scratch tree of symlinks in which only `ext/MED_ext_enabled.m31` is
generated. With no names it runs exactly the command it always ran.

**Who needs what, stated honestly.** Building a custom m3 needs the m31 toolchain (`m31c` and the runtime SDK
given by `M31_ROOT`), a C compiler, and a checkout of this repository at the version the extension was written
against (the first build also fetches the pinned `tui` and `syntax` dependencies). The released binaries
(`install.sh`) cannot take extensions. There is no way around that while extensions are compiled in. A build with
one extension takes about as long as the normal build (about a minute here); a typical edit-build-try loop is that minute.
A source SDK tarball (the sources, `deps.lock` and a script) would let a user build without cloning; that is an
open question (section 14).

## 2. The API surface

Everything is a method of `MED_ext.Registry` (registration) or `MED_ext.Ctx` (what a handler may do). Bool-returning
methods are named `did_...` because `m31c -lint` requires it; they return false when the request was refused.

| Need | API |
|---|---|
| Identify, check version | `api.did_declare(name, summary, api_major, api_minor)`, `MED_ext.version()`, `MED_ext.is_compatible(major, minor)` |
| Ex command `:Name args` | `api.did_command(name, summary, CommandFn)`; `CommandFn.run(context, arguments, is_bang)` |
| Key mapping per mode | `api.did_map(MapSpec)` with mode `n` or `x` until `<Cmd>` maps exist (section 6) |
| Events | `api.did_hook(Event, Hook)`; events `Ready Shutdown BufferOpen BufferWritePre BufferWritePost BufferClose ModeChanged CursorMoved TextChanged Tick` |
| Read the buffer | `context.line_count() line(row) text() cursor() mode() file directory()` |
| Modify the buffer | `context.did_replace(from, stop, text)`, `did_set_line(row, text)`, `set_cursor(pos)`, `did_run_ex(line)` |
| Registers | `context.register(name)`, `context.did_set_register(name, text)` |
| Options and config, read only | `context.option(name)`, `context.is_option_on(name)` (what `:set`, `.m3.toml`, the keymap file and other plugins produced) |
| Messages | `context.say(text)` |
| Finder, popup, prompt | `context.pick(title, entries)` opens the finder list (`MED_ext.place(text, path, line, column)` builds an entry); accepting an entry opens its file at the place |
| Statusline | `context.set_segment(name, text)` (empty text removes it) |
| Subprocess, blocking | `context.run(argv, timeout_ms)` returns `Ran{code, text, errors}`; the editor freezes meanwhile; the timeout is clamped to 1000 ms |
| Subprocess, async | `context.background(job, argv)` and `api.did_job(job, JobFn)`; `JobFn.run(context, job, lines)` runs on a later tick with the standard output lines |

Mode constants are `MED_editor.NORMAL INSERT REPLACE VISUAL CMDLINE`; `Info` carries `file`, `buffer_id`,
`mode_before`, `mode_after`, `row`, `col` and `elapsed_ms` as the event allows.

**Events.** They are delivered on the editor's one thread, in registration order, after the thing they report.
`BufferOpen` fires for each command-line file after start-up and for every later buffer. `BufferWritePre` and
`BufferWritePost` wrap `:w`, `:wall`, autowrite and autosave (`Post` only after a write without an error). `BufferClose`
fires before `:bdelete`. `ModeChanged`, `CursorMoved` and `TextChanged` are checked after each key event and each
tick for the active buffer and are coalesced: one delivery per event however many keys it carried. Changes a
handler makes are not reported back to handlers (no re-entrancy). `Tick` fires about every 250 ms.

**Editing correctly.** `did_replace` is `editor.change`, the entry point every editor command uses (it keeps
marks, the change list, the `U` line and the highlighter's dirty row right). The dispatcher closes the undo
block after each handler, so everything one handler did is **one undo step**, and `.` is untouched because dot
repeat replays typed keys, not text changes. An edit is refused (the method returns false) while a command or
insert session has an open undo block, because that block is not the extension's to close. In practice: edit
in `BufferWritePre`, `BufferWritePost`, commands and ticks, not in `TextChanged` during Insert mode. `did_run_ex`
runs an ex line as if typed (`set tabstop=2`, `normal! gg`), with the same rule; it is also the way to change options.

**Not in 0.1.0** (stated so nobody looks for it): extension-defined options (needs registration in the engine's
option table), insert, operator-pending and command-line mappings (the engine has no `<Cmd>` mapping, and an
extension mapping is a `:nnoremap` to `:Command<CR>`), `BufEnter`/`BufLeave`/`FileType`/`TextYankPost` events, a
prompt widget beyond the finder, a handle on windows and tabs, and reading the keymap.

## 3. Stability policy

* The API has its own semantic version, `MED_ext.API_VERSION`, separate from the editor's (`m3 --version`).
  `MED_ext.version()` returns it; `api.did_declare` is given the version the extension was written for and
  refuses an incompatible one with a message in the message line (the extension is then not registered at all).
* **Now, while the major is 0**, a new minor may change or remove any call, and the check is exact: a plugin for 0.16 runs on 0.16.x only. The CHANGELOG says what
  changed and what to write instead.
* **From 1.0.0** only a new major may break a plugin. A minor adds (a plugin for 1.2 runs on 1.2 and 1.5, not on 1.1). A patch changes nothing a plugin sees, now and then.
* Deprecation, from 1.0.0: a function is marked deprecated in this document and in its doc comment for one
  full minor release at least, then removed in the next major. Behaviour that is documented here (event order,
  the undo rule, the failure rule) is part of the API.
* Because extensions are compiled in, a signature change is a compile error in the extension, not a run-time
  surprise; that is the main benefit of the design and the reason there is no dynamic version negotiation.
* docs/STABILITY.md is the promise of 1.0.0 in full, with the files and formats beside the API.

## 4. Sandboxing: there is none

An extension is trusted code compiled into the editor's process. It can read and write any file the user can,
start any program, and change any editor state it finds a way to (the API is the supported
way, not a fence). Installing an extension is the same trust decision as
installing the editor. Do not build an extension you did not read.

## 5. Errors and traps

* A handler returns `Result<bool, str>`. `Err(text)` is the recoverable failure: the editor keeps running, the
  message line shows `ext NAME: text`, the handler's other effects stay (edits already made remain, as one undo
  step), and later handlers still run. After three failures in a row the extension is switched off for the
  session (`FAILURE_LIMIT`), says so, and its commands answer that it is off; a success resets the count.
  `Ok(false)` means "handled, run no later handler of this event".
* A **trap is fatal and not recoverable**. m31 has no `recover`: an index out of range, a division by zero, a
  `trap(...)` or an unwrapped empty option ends the whole process. Observed with a deliberate out-of-range index in
  a command handler: `trap: index out of range` and the process aborts with SIGABRT; the terminal is left in raw mode on the alternate
  screen (run `reset`), and unsaved buffers are lost except what autosave, `undofile` and swap-less recovery already
  provide. So: validate before indexing, use `Option` and `Result`, and keep handlers short. The `ext_started`
  / `ext_stop` hooks cannot catch a trap either.
* Registration problems (a bad name, a taken command, an incompatible API) are not traps: they are collected and
  shown at start-up, and the offending registration is skipped.

## 6. Ordering and conflicts

* Extensions register in the order of the build list; handlers of one event run in that order, then in the
  order each extension registered them.
* A command name is first come, first kept. A second `:Name` from another extension, or one that a built-in
  command already owns (`MED_ex.is_builtin_command`, which also covers abbreviations), is refused and reported.
  An extension command must be spelled in full, starts with a capital letter and contains letters and digits.
* Key mappings: the same `(mode, keys)` from two extensions is refused for the second and reported (first
  keeps it). Extension mappings are installed as `:nnoremap` / `:xnoremap` before the user's keymap file is read,
  so a mapping in the user's file always wins, and an extension mapping wins over a built-in default. A user map
  under `<Space>` takes over from the built-in leader menu as for any user map; the extension's `summary` is shown in `:Plugins` listings, not
  in which-key (0.1.0).
* Statusline segments are drawn in the order they were first set, after the branch and diagnostics, and are
  dropped when the line is too narrow, as the built-in parts are.

## 7. Performance

Every handler runs on the thread that reads keys and draws frames; nothing can interrupt it.

* Budget: a handler for `CursorMoved`, `TextChanged`, `ModeChanged` and `Tick` should finish in well under one
  millisecond; one frame is 16 ms and a held key repeats every 30 ms or so. A `BufferWritePre` handler may take
  longer, but the user waits for it.
* The cost of having no extension is a boolean per event point (`ext.is_empty()`, `has_handler`); with one
  extension the cost of an event nobody listens to is one list read.
* Never block: `context.run` is capped at 1000 ms and still freezes the editor; use `context.background` for
  anything that talks to a process or the network and set a segment from the `JobFn`. Statusline segments are
  stored text, read by the renderer; compute them in a handler or job, never "on draw" (there is no draw hook,
  by design).
* Do not scan a whole buffer on every `TextChanged`. Look at `info.row`, or debounce with `Tick`.

## 8. Testing an extension

* **Unit tests.** `MED_ext.Registry`, `MED_ext.Ctx` and `MED_editor.Editor` need no terminal. Build a registry,
  call `register(registry)`, make a context with `MED_ext.context(registry, MED_editor.new("text"), "file")`, call
  `registry.fire(event, context, info)` or `registry.did_run_command(name, context, "args", false)` and check
  `editor.buffer.dump()`, `context.notice` and `registry.take_problems()`. `tests/t_ext.m31` is the model, and
  it also drives a whole `MED_app.App` with keys.
* **Pty test.** Build with your extension (`scripts/build.sh --ext NAME -o m3-test`) and drive it as
  `tests/ext_pty.py` does: a temp project directory (realpath'd, passed as cwd and `PWD`),
  `GIT_CEILING_DIRECTORIES`, non-blocking writes, results read from the files on disk.
* Name your test `tests/t_<name>.m31` and add it to `tests/test_units.sh` (in-repo extensions); the repo gate also
  runs `m31c -fmt --check --recursive .` and `m31c -lint .` over `ext/`.

## 9. Example 1: trim trailing whitespace on save (built, `ext/MEDX_trim_whitespace.m31`)

`register` declares the extension, hooks `BufferWritePre` and defines `:TrimTrailing`. Both call `trim_all`, which
checks `context.can_edit()`, walks the lines with `context.line(row)`, finds the end of the text by scanning
back over spaces and tabs, and removes the tail with `context.did_replace(Pos(row, keep), Pos(row, size), "")`.
It counts what it did and says `Trimmed N line(s)`. Because the edits go through `editor.change` and the
dispatcher closes one undo block, `u` after `:w` brings back every trimmed line in one step, and a `.` typed before
the write still repeats the earlier change (`tests/ext_pty.py` checks both). The editor already trims on write
when `trimtrailing` is on (EditorConfig `trim_trailing_whitespace`); the sample shows the API, it is not needed for that.

## 10. Example 2: `:TodoList` lists the TODO lines of the buffer in the finder (prose)

(`:Todo` is a built-in command that greps the project, so the extension takes another name: a taken name is
refused.) `register` declares the extension and calls `api.did_command("TodoList", "TODO lines of this buffer", ...)`.
The handler loops `for (int row in 0 .. context.line_count())`, takes `line = context.line(row)`, looks for `TODO`
or `FIXME` with `line.index_of(...)`, and for each hit appends
`MED_ext.place(line.trim(), context.file, row, column)` to a list. It then calls `context.pick("TODO", entries)`, or
`context.say("no TODO lines")` when the list is empty. The finder does the rest: fuzzy filtering, the preview of the file at that line, and
opening the entry at its line and column when accepted. It reads only the buffer in memory, so it costs one
pass over the lines and runs when the user asks. A project-wide variant uses
`context.background("todo", ["rg", "--vimgrep", "TODO"])` and a `JobFn` that parses the `path:line:col:text` lines into entries
and calls `context.pick` when the job ends (a pick from a `JobFn` opens the finder at that moment; take care
not to steal the user's prompt, for example only pick when the mode is Normal). Bind it with
`api.did_map(MED_ext.map(MED_ext.MapMode.Normal, "<leader>xt", "TodoList", "TODO lines"))`.

## 11. Example 3: statusline git-branch segment from m31git (prose; depends on D3)

Decision D3 makes `m31git` a pinned dependency of m3 (roadmap item 12); it is not in `deps` yet, so this is the shape of
the extension, not code that builds today, and the m31git function names are those of its current modules
(`GIT_refs`) and may change with the library tag. The extension imports `m31git` for its in-process
reading of `.git/HEAD` and the ref (no `git` process). `register` declares `GitBranch`, hooks `Ready`, `BufferOpen`
and `BufferWritePost` to call `refresh(context)`, and hooks `Tick` with a counter captured in a small object so
that it refreshes only every 4th tick (one second). `refresh` finds the repository for `context.directory()`
with the library, reads the current branch, and calls `context.set_segment("branch", "git:" + branch)`
only when the text changed (setting the same text is cheap, but it also avoids needless work). Reading two
small files per second is the whole cost; a failure to find a repository sets the segment to "" so the line stays clean. If a
library call would be slow (a very large repository), move it to `context.background` with `git rev-parse` as
the interim and set the segment from the `JobFn`. The built-in statusline already prints the branch from
`.git/HEAD`; this extension is the pattern, and a place where the segment could add dirty state or ahead/behind counts the
built-in line does not show. There is no `BufEnter` event yet, so switching buffers is noticed by the next `Tick` (open question 4).

## 12. Relation to the other extension points

The keymap file (`:map`, `:source`) stays the way to bind keys without building. Roadmap item 24 (`:autocmd`
as ex lines) and item 25 (`:command`) are the no-build route for what ex lines can express; they and this API
should share the one event dispatch (`MED_ext.Event` is named after Vim's events for that reason). If an
`:autocmd` implementation lands first, the registry should call it rather than own a second table.

## 13. Verified limits of this implementation

* With no extension the editor takes the same code paths: the hooks are `if (ext.is_empty())`, an empty
  command list in the ex parser, and an unchanged write path. The default build passes the same suites as before.
* A buffer-changing handler during `BufferWritePre` on a buffer other than the active one (`:wall`) edits that buffer and
  it is then written; the active buffer's cursor is not touched.
* `Event.Shutdown` runs only on a normal exit of the loop.
* Background jobs have no exit status (the runtime's `Stream` does not expose it); a JobFn sees the lines only.

## 14. Open questions for the owner

1. **When does the API reach 1.0?** Answered: together with m3 1.0.0, after the reference loops are fixed (section 3).
2. **How should a user get a custom build without cloning?** Answered: the plugin manager builds it (docs/PLUGIN-GUIDE.md section 3).
3. **Which layer owns mappings and extension options?** Answered: the engine has `<Cmd>` maps, and a `Spec` declares `maps` and `options` (0.9).
4. **More events** (`BufEnter`, `BufLeave`, `FileType`, `TextYankPost`, `DirChanged`). Recommendation: add them
   when roadmap item 24 defines them, in one dispatch.
5. **Handler time budget.** m31 cannot interrupt a handler. Recommendation: measure each handler with the monotonic
   clock and switch off an extension that exceeds a limit three times (as with failures); not done in 0.1.0.
6. **Trap containment.** Recommendation: accept fatal traps and make the editor save every modified buffer to a
   recovery file on a trap if m31 ever gives a hook; ask for that in m31 (`on_trap` or process-level handler), do not work around it.
7. **Keeping `ext/MEDX_trim_whitespace`** in the tree. Recommendation: keep it as the documented, tested sample; it is off by default.
8. **Blocking `context.run` cap** (1000 ms). Recommendation: keep it; lower to 250 ms once the async path is common.

## 15. The slices: API 0.11 to 0.17 and 1.0.0 (plan `core-1.0`, 2026-12-21)

Under the scope of 2026-12-21 (docs/NORTH-STAR.md section 2) every feature outside the pure core becomes a bundled plugin,
so the API grows until it carries all of them. The rules for these slices: each is additive (a plugin of the previous minor
is refused until rebuilt, as before, but no call is removed until the last one, 0.16); each lands right before the moves that need
it, in its own commits; each addition names the plugin that uses it, here and in the slice's own section when it ships; and
one mock big plugin in `tests/fixtures/plugins/` proves each slice on the day it lands. The milestone ids are those of the
plan `core-1.0`. All of them shipped together in 0.33.0; the plan had spread them over the releases 0.33.0 to 0.39.0 (changed by the owner, 2026-12-22). This section is the plan;
sections 0.9 to 0.17 are the record.

| slice | release | what it adds | used by | proven by |
|---|---|---|---|---|
| 0.11.0 (C5, shipped: section 0.9) | 0.33.0 | a buffer handle (`Buf`: read and edit any buffer, not only the active one); ranged change events (the exact rows of an edit); undoable remote transactions (a batch of edits applied as one undo step); plugin-declared options (`:set NAME`, typed, with defaults) | `whichkey`, `smooth`, `explorer` (`:Explore`), `themes`; later `search` and `lsp` | `mock_collab` |
| 0.12.0 (C7, shipped: section 0.10) | 0.33.0 | an operator registry and a text-object registry (with counts, dot-repeat and the undo block, dispatched per selection so multi-cursor can reuse it); Insert-mode hooks (the typed character, `<BS>`, `<CR>`, `<Space>` between a pair; off in a paste); key capture with a label overlay | `surround`, `autopairs`, `jump`; later `treesitter` text objects | `opfixture` (`tests/t_ext_ops.m31`), the oracle corpora 88 to 92 |
| 0.13.0 (C10, shipped: section 0.11) | 0.33.0 | virtual text (end of line, inline, virtual lines) per namespace; ranged highlight namespaces; fold, indent and completion providers (the completion popup stays core and plugins feed it sources); a decoration-at-render hook; toolkit widgets (input, menu, split and layout, tree and table views) | `guides`, `finder`, `lsp`, `snippets`, `treesitter`, `diff`, `miller` | `mock_ai` (streamed text into a float and as ghost text) |
| 0.14.0 (C14, shipped: section 0.12) | 0.33.0 | a process service (`Ctx.proc_spawn`: async stdio, supervise and restart, exit status); JSON-RPC framing (`MED_rpc`, Content-Length, from the LSP client); HTTP through a curl subprocess; service slots (`Registry.did_service`, `Ctx.service`: provide and consume by id); `BufferWritePre` hooks that may edit, with a 500 ms timeout; buffer sources (`Registry.did_buffer_source`: a scheme with read, write and stat). `Ctx.editor`, `set_git_summary`, `git_summary_of` and `set_hunk_spans` are deprecated | `lsp` (and `:LspInstall`), `treesitter`, `git`, `statusline`, `finder` (rg and grep), `icons` | `mock_dap`, `mock_remote` |
| 0.15.0 (C23, shipped: section 0.13) | 0.33.0 | read-only selections (`Buf.selections()`, from core multi-cursor) and plugin-owned cursor and selection highlights; the toolkit gaps the ports of docs/TOOLKIT-ADOPTION.md reveal (C26) | `mock_collab` (remote peers' cursors), every bundled plugin on the toolkit | `mock_collab` |
| 0.16.0 (C27, shipped: section 0.16) | 0.33.0 | the clean-up: the deprecated calls are removed, the consistency audit's renames land, every public function of `ext/MED_ext.m31`, `ext/MED_ui.m31` and `ext/MED_util.m31` has a row in this document (`python3 scripts/check_docs.py --api` reports 0); `docs/STABILITY.md` and `docs/PLUGIN-GUIDE.md` (with a chapter on the four mock plugins) | every plugin | `bash scripts/check_1_0.sh` |
| 0.17.0 (section 0.17) | after 0.33.0 | no reference loops: nothing a plugin keeps leads back to the editor | `diff`, `lsp`, `miller`, `mock_dap`, `mock_collab` | `m31c -loops m3.m31` |
| 1.0.0 | 1.0.0 | the freeze: whatever the rest of the fix of the reference loops changes (docs/NORTH-STAR.md section 8 row 22), and then section 3's 1.x rule applies | every plugin | `bash scripts/check_1_0.sh` |

**The inventory.** `python3 scripts/check_docs.py --api` lists every `pub` function and method of `ext/MED_ext.m31`,
`ext/MED_ext_buf.m31`, `ext/MED_ext_vt.m31`, `ext/MED_ext_frame.m31`, `ext/MED_ext_complete.m31`, `ext/MED_ext_proc.m31`, `ext/MED_rpc.m31`, `ext/MED_service.m31`, `ext/MED_ui.m31` and `ext/MED_util.m31` that this document does not name, and prints the count. It exits 1 when the count is not 0 (1.0 bar row 8) and `tests/test_core.sh` runs it. A function counts as named when its name
appears as a whole word inside a code span of this file (`Ctx.name(...)`, `api.name`, `name`).

**After 1.0, with the API proven in 1.0:** a debugger (DAP), AI assistants, remote files and collaborative editing are
plugins that 1.0 does not ship; the four mock plugins above are their proof that the API carries them.
