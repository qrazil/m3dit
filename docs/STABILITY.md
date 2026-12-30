# What 1.x keeps

**This promise starts with m3 1.0.0, which is not released yet.** 0.x releases, 0.33.0 among them, do not make it: they keep these names as well as they can, and the
CHANGELOG says what changed. 1.0.0 waits until the reference loops inside m3 are fixed (docs/NORTH-STAR.md section 8 row 22), and that fix may change the extension API.

m3 1.0.0 will be the first version that makes a promise: **what this page names works in every later 1.x as it does in 1.0.0.** A change that breaks it waits for 2.0.
Release candidates (`1.0.0-rcN`) show what the promise will be; a fault found in one may still change it, and the CHANGELOG then says so.

What a 1.x release may do: add options, commands, keys, themes, plugins and calls; fix a bug, also one somebody relied on (the CHANGELOG names it); change how things
look; and give a default key or option a better default, with a line in the CHANGELOG on how to get the old one back.

## The names on this page

| what | the promise | where it is described |
|---|---|---|
| **The keymap file** (`~/.config/m3/keymap.vim`) | its syntax: every ex command and option m3 accepts there in 1.0 is accepted in 1.x with the same meaning, `:map` and its family, `let mapleader`, `:source`, `:autocmd`, `:command` and `:Profile` included. None of them is taken away. The key profiles `default`, `minimal`, `nvim` and `legacy` stay | README.md "keymap file", docs/OPTIONS.md, docs/KEYMAP.md, docs/m3.1 |
| **The command line** | the options of `m3 --help` and the exit statuses 0, 1 and 2 | `m3 --help` |
| **The state directory** (`$XDG_STATE_HOME/m3`, `~/.local/state/m3`) | its layout, version 1 (below): 1.x reads what an earlier 1.x wrote. An older m3 may ignore what a newer one wrote | below |
| **The session format** | `sessions/*` starts with the line `m3session 2`. 1.x reads versions 1 and 2; a new format gets a new number and reads the old ones | `ui/MED_session.m31` |
| **`.m3.toml`** | the tables `[options]` and `[language.NAME]`, with `name = value` for any option of docs/OPTIONS.md except `grepprg`, `makeprg`, `keywordprg`, `lsp_registry` and `treesitter_source`, which only the keymap file sets | `engine/MED_projconf.m31`, README.md |
| **`.editorconfig`** | the keys `root`, `indent_style`, `indent_size`, `tab_width`, `max_line_length`, `insert_final_newline` and `trim_trailing_whitespace`, and their order: keymap file, `.editorconfig`, `.m3.toml` | plugins/editorconfig/README.md |
| **`plugins.toml` and `m3.lock`** | every key of 1.0 keeps its meaning, the starters `default`, `minimal`, `full`, `lsp`, `git` and `ui` stay (what is in them may grow), and a lock written by an earlier 1.x is read | docs/PLUGIN-MANAGER.md |
| **Theme files** (`~/.config/m3/themes/NAME.toml`) | the format and the scope names; a scope added later falls back to one that exists | README.md "Themes" |
| **The extension API** | see the next section | docs/EXTENSIONS.md |

## The extension API

`MED_ext.API_VERSION` has its own number, `major.minor.patch`. It is 0.16.0 now, where every minor may break a plugin (docs/EXTENSIONS.md section 3). It begins 1.x together with m3 and then
moves on its own; from then on:

* **A plugin written for API `1.M` runs on every m3 with API `1.N`, `M <= N`.** It says so with `Spec.api_major` and `Spec.api_minor`; m3 refuses it otherwise, with a message, and
  goes on without it.
* **A minor adds, a patch changes nothing a plugin sees.** Every `pub` function, type, field, event and service id that docs/EXTENSIONS.md names stays, with its meaning: the order of events,
  one handler is one undo step, a failing handler is reported and switched off after three times. New fields of a type come last and have a default. A new event or a new variant of
  an enum may appear, so a `match` over one needs an `else`.
* **Deprecated** means: marked in docs/EXTENSIONS.md and in the doc comment, with what to write instead, and still there until 2.0.
* **Not covered**: what docs/EXTENSIONS.md calls the host's side, everything in `engine/` and `ui/` (a plugin may import only `engine.MED_buffer` and `engine.MED_key` from there, and
  the parts of those two that docs/EXTENSIONS.md uses are covered), and the inside of the bundled plugins. Their commands, keys and options are covered like the editor's.
* A plugin is built from source together with m3, so a call that is gone is an error of the build, and `:PluginSync` then keeps the m3 you have.

m3 is built with one release of m31 (docs/PLUGIN-MANAGER.md). A newer m31 may ask a plugin for a change that has nothing to do with this API; the CHANGELOG names the m31 release
of every m3.

## The state directory, version 1

Text files, tab separated, one record a line, unless noted. Any of them can be deleted while m3 is not running; it is then written again.

| file | content |
|---|---|
| `recent`, `positions` | the files opened last, and the place of the cursor in each (plugin `session`) |
| `frecency` | how often and when a file was opened (plugin `finder`, docs/FINDER.md) |
| `harpoon-PROJECT` | the pinned files of a project (plugin `harpoon`) |
| `sessions/NAME`, `sessions/%PATH` | a named session, and the one of a project |
| `undo/` | the undo files (`:set undofile`). A file whose text does not fit any more is ignored |
| `recover/` | unsaved text of an m3 that did not end normally (`:recover`) |

A plugin's own files are called after the plugin. The other places m3 writes to are `~/.local/share/m3` (language servers of `:LspInstall`, grammars of `:TSInstall`) and its
cache; both can be deleted and fetched again, and nothing is promised about how they look inside.

## What is not promised

The exact wording of messages, the look of the screen, the output of `:Plugins`, `:PluginStatus` and `--dump-sample`, timings, the files of the cache, and what m3 does where it differs
from nvim by mistake. The differences on purpose are the table in docs/CORE-STATUS.md.
