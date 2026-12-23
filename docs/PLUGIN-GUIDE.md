# Writing and installing a plugin

What a plugin can do is in docs/EXTENSIONS.md; how the manager works inside is in docs/PLUGIN-MANAGER.md. This page is the way
from a directory with a plugin in it to an m3 that contains it. The chapter on big plugins comes with API 1.0.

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
on their next `:PluginUpdate`. State the extension API version the plugin was built for: until API 1.0 another minor version is refused.
