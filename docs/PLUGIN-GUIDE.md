# Writing and installing a plugin

What a plugin can do is in docs/EXTENSIONS.md; how the manager works inside is in docs/PLUGIN-MANAGER.md. This page is the way
from a directory with a plugin in it to an m3 that contains it, and section 6 is for a plugin that does much.

## 1. The repository

A plugin is one git repository with these files at its top:

| file | what |
|---|---|
| `plugin.txt` | four `key: value` lines: `name` (lower-case letters, digits, `_`), `summary`, `requires`, `wants` (names of other plugins, may be left out) |
| `MEDX_NAME.m31` | the module, with `pub void register(MED_ext.Registry api)`; `NAME` is the name in plugin.txt |

`tests/fixtures/plugins/hello/` is a complete small one (a command, a key and a write hook), `plugins/move/` the smallest that ships.
List in `requires` of plugin.txt what the `Spec` requires: m3 refuses the plugin otherwise, and a sync then keeps the old m3. A plugin
imports only `ext.*`, `engine.MED_buffer`, `engine.MED_key`, its own modules, m31git and the standard library without `proc`, `os` and `term`.

## 2. Try it from a checkout of m3

With the plugin in `~/src/plugins/greeter/`:

```
./dev build --plugin-dir ~/src/plugins --plugins greeter     # tmp/m3 with greeter and what it requires
bash scripts/check_plugins.sh ~/src/plugins                  # the import rules
tmp/m3 --list-plugins
```

## 3. Install

No checkout is needed for this. Name the repository in `~/.config/m3/plugins.toml`:

```toml
starters = ["default"]

[[plugin]]
name = "greeter"
source = "me/m3-greeter"        # OWNER/REPO on GitHub, or any address git can clone (file:///home/me/src/m3-greeter)
tag = "v1.0.0"                  # leave it out to follow the default branch
[plugin.options]
greeting = "hello"
```

Then, in m3:

1. `<Space>ps` opens the plugin manager; **Sync** builds m3 with the plugin in the background and shows how far it is (`:PluginSync`, or
   `m3 --plugin-sync` in a shell, does the same). The first build fetches the m3 sources and the m31 SDK and takes a few minutes.
2. Restart m3. `:Plugins` lists the plugin: `active`, or `lazy` until its first command, event or file type.
3. `:PluginDisable greeter` and `:PluginEnable greeter` switch it in the running editor, as Enter on its row in `<Space>ps` does.
   `enabled = false` in plugins.toml makes that last; it needs no build.

To move to the newest commit of the tag or branch: `:PluginUpdate`. To go back to the m3 from before: `:PluginRollback`. To remove
the plugin: delete its `[[plugin]]` table and sync.

Commit `plugins.toml` and `m3.lock` to your dotfiles: the same lock builds the same m3 elsewhere.

`python3 tests/plugins_pty.py --only oot_install` does steps 1 to 3 with `hello` from a `file://` repository.

## 4. When it does not work

| message | what to do |
|---|---|
| `plugins.toml:7: ...` | the line it names |
| `a plugin uses more than the extension API` | the lines above it name the import or access; see section 1 |
| `the build failed (the whole output: ...)` | the compiler's message is in that file |
| `plugin X was refused by m3` | its `Spec` requires a plugin that plugin.txt does not name, or was written for another API version |

m3 and m3.lock are unchanged after each of these; `:PluginStatus` shows the last one again.

## 5. Publish a version

Tag it (`git tag v1.0.1 && git push --tags`) and leave old tags alone: users pin the commit, and see a moved tag only as an unexplained change
on their next `:PluginUpdate`. The API is 0.17 now and **not frozen**: until 1.0.0 a new
minor may change a call you use. Leave `api_major` and `api_minor` out of the `Spec` and the plugin is built for the m3 it is built with, where the compiler finds what
changed; set them (`api_minor: 17`) and an m3 with another minor refuses the plugin. From 1.0.0 `api_minor` is the lowest 1.x minor that has every call you use, and every
later 1.x runs the plugin (docs/STABILITY.md).

## 6. Big plugins

Four small programs in `tests/fixtures/plugins/` show how the API carries the plugins people ask for first. They are mocks: each has the parts that are hard
(a program that answers late, two people in one text) and leaves out the rest. `bash tests/test_plugins.sh` builds them and types into them in a real m3, so what is quoted here
compiles. Try one:

```
./dev build -o tmp/m3-mocks --plugin-dir tests/fixtures/plugins --plugins mock_collab,mock_ai,mock_dap,mock_remote
python3 tests/plugins_pty.py --only mock_dap --mocks tmp/m3-mocks
```

| you want | start from | lines | the calls that carry it (docs/EXTENSIONS.md) |
|---|---|---|---|
| a debugger, a REPL, anything that talks to a program | `mock_dap` | 250 | `MED_rpc.start`, `Client.request`, `Ctx.set_signs`, `Ctx.layer`, `Registry.did_panel` (0.4, 0.11, 0.12) |
| an assistant, text that streams in | `mock_ai` | 230 | `Ctx.pty_open`, `Ctx.float_open`, `Ctx.layer` with `Place.Inline`, `Registry.did_insert_hook`, `did_completion_source` (0.7, 0.10, 0.11) |
| files that are not on this disk | `mock_remote` | 90 | `Registry.did_buffer_source` (0.12) |
| editing together | `mock_collab` | 430 | `Event.TextChanged`, `Ctx.transaction`, `Buf.selections`, `Layer.set_cursors` (0.9, 0.13) |

### The rule under all of them: never wait

Your code runs on the thread that reads keys and draws. A handler that takes 50 ms is a key that takes 50 ms. So a big plugin has the same shape every time: **start the work, return,
and act when the answer is handed to you.** The object that lives between the two holds the state; `activate` makes it and the handlers capture it:

```m31
Result<bool, str> Collab.activate(MED_ext.Registry api) {
    Share share = Share();
    api.did_command("Collab", "share this buffer", (MED_ext.Ctx context, str arguments, bool is_bang) => share.start(context));
    api.did_hook(MED_ext.Event.TextChanged, (MED_ext.Ctx context, MED_ext.Info info) => share.changed(context, info));
    api.did_hook(MED_ext.Event.Tick, (MED_ext.Ctx context, MED_ext.Info info) => share.tick(context));
    return Result<bool, str>.Ok(true);
}
```

Keep no `Ctx`: it belongs to one call. Keep a `Buf` (`context.buffer()`) when you need the same text later, and expect it to be closed by then.

### A program that answers later (`mock_dap`)

`MED_rpc.start` runs a program, frames its messages and hands each to one function. The first message is `started`; `failed` and `exited` come from m3, everything else from the program:

```m31
MED_rpc.ClientSpec spec = MED_rpc.ClientSpec(MED_ext_proc.ProcSpec("adapter", argv, restarts: 1), codec: DapCodec());
clients = [MED_rpc.start(context, spec, (MED_ext.Ctx later, MED_rpc.Client client, MED_rpc.Message message) => heard(later, client, message))];
```

* The default codec is JSON-RPC as language servers speak it. The Debug Adapter Protocol has the same frames with other messages in them, so `mock_dap` brings a `Codec` of
  three functions; that is all a dialect takes.
* `client.request(context, method, parameters, answer)` returns at once and calls `answer` with the message. Check `is_error`.
* The program will crash one day. `restarts: 1` starts it again once, `started` comes again, and the session begins anew: do your set-up there and nowhere else.
* An answer may be about something that is over. `mock_dap` compares the client's number before it believes a message.
* Showing it: a sign for each breakpoint, a layer for the line where the program stopped, a panel for the stack. A layer moves with the text, so there is nothing to correct when
  the user types above it.

### Text that streams in (`mock_ai`)

The answer grows while the user goes on typing. A float without focus reads what is there at each tick, at most a fixed number of bytes, and never waits for more:

```m31
context.float_open(MED_ext.FloatSpec(FLOAT, title: "answer", anchor: "bottom-right", width: 50, height: 10, has_focus: false), this);
pty = context.pty_open(argv, 24, 80);
```

```m31
str text = context.pty_read_up_to(pty, READ_LIMIT).utf8().or("").split("\r").join("");
```

* Ghost text is a layer with one `VirtualText` in `Place.Inline` at the cursor and `VirtualLine`s below. It is not in the buffer: it is never saved, searched or undone.
* `<Tab>` takes it through `did_insert_hook("<Tab>", ...)`, which returns the keys to type instead, or `None` to leave the key alone. What it types is part of the insert, so one
  `u` takes both away.
* Put a limit on what you keep (`KEEP` lines here). For HTTP use `MED_util.fetch`; for a program without a terminal, `Ctx.proc_spawn`.

### Files that are elsewhere (`mock_remote`)

A buffer source is an object with `read`, `write` and `stat`, registered for a scheme. After that `:e mock://host/a.txt`, `:w`, `:e!`, `:checktime` and undo files work as for any file:

```m31
api.did_buffer_source(SCHEME, Remote());
```

* This is the one place where the user does wait, because `:w` that has not written is worse than one that takes a second. Each call has `SOURCE_MS` (5 s); give the program less.
* `write` returns `Err` with the reason and the buffer stays modified. `stat` returns a stamp that changes with the text, which is how m3 sees that somebody else wrote.
* A plugin with a source has no triggers: before it is active, `mock://...` is a file name like any other.

### Two people in one text (`mock_collab`)

Edits arrive that the user did not make. They must not move his cursor off its text, and `u` must not undo them:

```m31
MED_ext_buf.TransactionOpts opts = MED_ext_buf.TransactionOpts(is_remote: true);
int count = context.transaction(shared[0], edits, opts)?;
```

* `TextChanged` tells the rows that changed and `origin`, who changed them: your plugin's name for an edit you
  applied yourself. Skip those, or you send back what you received.
* A transaction is refused while the user is in the middle of something that owns the text (the questions of `:s///c`). Send an empty one first to ask, and keep the edits for the next tick.
* The peers' cursors are `Layer.set_cursors` and their selections highlights. There is no event for a moved cursor: compare `Buf.selections()` at each `Tick`.

### Before you publish a big one

* Type into it while the program behind it sleeps. `tests/plugins_pty.py` does that for `mock_dap` with an adapter that takes two seconds per answer, and measures the keys.
* End the program at `Shutdown` and at `:PluginDisable`. m3 ends what `proc_spawn` and `MED_rpc` started by itself; tell a
  program on a pty to stop, as `mock_ai` does in `did_close`.
* Ask other plugins through services (`MED_service`: icons, diagnostics, version control, snippets) and work without an answer. An import of another plugin is refused.
* Name your options after the plugin (`mock_dap_command`), and say in `Spec.options` what they do: `:set <Tab>` shows it.
