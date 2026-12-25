# The plugin manager

Part of the core. It installs plugins that do not come with m3, pins them, updates them, and goes back when something is wrong. A
step-by-step for authors and users is docs/PLUGIN-GUIDE.md. The address of the m3 sources on GitHub works from the first release that
contains the manager; until then only the offline path is tested.

m3 is one binary and loads no code at run time. A plugin is m31 source, so installing one means **building m3 again with it**.
The manager does that for you: you write down what you want, it builds, tests the result, and replaces the binary in one step.

## Using it

Write `$XDG_CONFIG_HOME/m3/plugins.toml` (default `~/.config/m3/plugins.toml`):

```toml
starters = ["default"]          # sets of plugins that come with m3; [] for none

[[plugin]]                      # a plugin from its own repository
name = "greeter"
source = "me/m3-greeter"        # OWNER/REPO on GitHub, or any git URL
tag = "v1.2.0"                  # or: rev = "0123abc..."; neither: the default branch, pinned by m3.lock
[plugin.options]                # what `:set` would hold; the plugin reads them with Ctx.option
greeting = "hello"

[[plugin]]                      # a plugin that comes with m3: no source
name = "harpoon"
enabled = false
```

| command | what it does |
|---|---|
| `m3 --plugin-sync`, `:PluginSync` | make the binary contain what plugins.toml asks for. The editor runs it in the background and says when it is done; restart m3 to use the new binary |
| `m3 --plugin-update`, `:PluginUpdate` | look up where the tag or default branch of each plugin is now, pin that in m3.lock, and sync. A plugin with a `rev` stays |
| `m3 --plugin-rollback`, `:PluginRollback` | put the binary from before the last sync back. A second rollback undoes the first |
| `:PluginStatus` | the binary, the plugins of plugins.toml with their state and commit, and how the last sync ended. Left open, it follows a running sync |
| `<Space>ps` | the same as a screen: rows to sync, update, roll back, see the status and edit plugins.toml, then the plugins of plugins.toml; Enter switches one on or off until m3 ends |

The starters (`plugins/profiles/*.txt`): `default` is every plugin of a release, `minimal` none, `full` the default and the optional ones, `lsp`,
`git` and `ui` smaller sets by subject that can be combined (`starters = ["git", "ui"]`). `:Plugins` lists what a build contains.

A sync that finds a change only in `enabled` or `[plugin.options]` builds nothing ("no rebuild needed"): both are applied at
start-up, before the keymap file, so a `:PluginDisable` or `:set` there wins. A plugin with `enabled = false` that the binary does not
contain is not built. A plugins.toml that asks for just what the binary contains, such as the default bundle in a release, builds nothing either,
and fetches nothing: m3 knows its own starters. A clean run (`--clean`, `--keymap NONE`) does not read plugins.toml.

The file is a subset of TOML: strings, integers, `true` and `false`, and arrays of strings on one line. A mistake is reported with
its line (`plugins.toml:7: unknown key 'sauce'`), and nothing is changed.

**m3.lock**, beside plugins.toml, records the m3 tag, the m31 release and the full commit of each plugin. Keep both files in your
dotfiles: the same lock builds the same m3 on another machine. While `source` and `tag` stay the same, the locked commit is
used, even when the branch or the tag has moved; `:PluginUpdate` moves the pins.

## What a sync does

1. Reads plugins.toml, m3.lock and the receipt of the running binary, and stops when no build is needed. An update first asks each
   repository (`git ls-remote`) for its newest commit; when one does not answer, nothing changes.
2. Clones m3 at the tag of the running version (`$M3_SOURCE_URL`, default `https://github.com/qrazil/m3dit`) into the cache, once
   per version, and from there runs `scripts/plugin_sync.sh`.
3. Checks out each plugin at its commit and refuses one that breaks the plugin rules (`scripts/check_plugins.sh`: only `ext/`, no
   `proc`, `os` or `term`). A plugin named in `requires` must come with m3 or be in plugins.toml too.
4. Fetches the pinned m31 SDK unless `M31_ROOT` and `LANGC` are set, and builds with `scripts/build.sh`. One sync runs at a time.
5. **Smoke test**: the new binary runs, has the right version, registered every plugin, and opens a small file with them
   (`m3 --self-test FILE`: without a terminal and without your configuration).
6. **Swap**: the new binary is built in the directory of the old one, the old one gets the second name `m3.prev`, and one `rename()` puts
   the new one in place. The name `m3` is never missing. When any step before this fails, the old binary and the lock are unchanged.

The binary that is replaced is the running one (`/proc/self/exe`, or the program's own name on macOS) with symbolic links resolved. A binary in a
directory you cannot write to is refused.

**You compile and run the code you list.** The rules above keep an honest plugin inside the API; they are not a sandbox. Pin a `rev`
when you do not trust the owner of a repository to leave a tag alone.

| file | what |
|---|---|
| `m3.prev`, `m3.receipt`, `m3.prev.receipt` | beside the binary: the previous one, and what each was built from |
| `$XDG_CACHE_HOME/m3/src/vX.Y.Z/` | the m3 sources, with the SDK and the dependencies |
| `$XDG_CACHE_HOME/m3/plugins/NAME/` | the checkouts; removed when plugins.toml no longer builds them |
| `$XDG_CACHE_HOME/m3/sync.log`, `builds.log`, `last-sync` | the output of the last build, one line per build, the verdict `:PluginStatus` shows |

The cache can be deleted at any time.

## Requirements

`git`, `bash`, a C compiler (`cc`), `curl` for the SDK, about 100 MB of cache and a few minutes. For a machine without a network, set
`M3_SOURCE_URL` to a local repository, `M31_SDK_URL` to a directory laid out as the m31 releases (`file:///srv/m31`, with
`vX.Y.Z/m31-linux-x86_64.tar.gz` below it) or `M31_ROOT` and `LANGC` to an SDK, and `M3_DEPS_DIR` to a `.m31-deps` directory of an earlier build.

## A plugin repository

`plugin.txt` and `MEDX_NAME.m31` at the top, as in `plugins/NAME/` (docs/EXTENSIONS.md). List in `requires` of plugin.txt what the `Spec`
requires; otherwise m3 refuses the plugin and the smoke test fails.

## In the code

`engine/MED_pkgcfg.m31` reads and writes the two files and decides whether to build (`tests/t_pkgcfg.m31`); `ui/MED_pluginmgr.m31` does the files and
the processes; `scripts/plugin_sync.sh` builds. `bundle()` in the generated `ext/MED_ext_enabled.m31`
(`scripts/plugins.sh gen`) tells the binary its starters, the plugins that come with it and its m31 release.
`tests/test_pluginmgr.sh` runs all of it offline against `file://` mirrors, the SDK included, and
`python3 tests/plugins_pty.py --only oot_install` installs a plugin from inside the editor.

## Limits

* Extensions compiled in with `build.sh --ext` are not kept by a sync.
* The smoke test opens the editor once. It does not run the commands of a plugin; one that breaks later is what the rollback is for.
* `:PluginUpdate` moves every plugin without a `rev`; to hold one back, give it a `rev`.
