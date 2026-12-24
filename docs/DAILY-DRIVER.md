# m3 as a daily driver: what is there, what is missing

Status: m3 0.32.1, checked 2026-12-15 against the code (`plugins/profiles/default.txt`, the command table in `engine/MED_ex.m31`, `ui/MED_plugin.m31`) and docs/CORE-STATUS.md.
First written at 0.17.0/0.18.0 (2026-11-01); the rows that moved since then are rewritten below, and the history is in the CHANGELOG. The order of the remaining work is the queue of
[NORTH-STAR.md](NORTH-STAR.md) section 6; what the owner hits while dogfooding goes to [DOGFOOD.md](DOGFOOD.md).

A row says where the feature lives: **core** (always built), a **plugin** (in the default profile; `--without NAME` removes it at build time, `:PluginDisable NAME` at run time),
**missing** (with the release that brings it) or **declined** (a non-goal of NORTH-STAR section 3). "Vim commands behave exactly like nvim" is the rule for anything below that
is a Vim command: nothing here is proposed as a look-alike with other behaviour.

## What a day of work needs

| need | state | where | notes |
|---|---|---|---|
| Modal editing, ex subset, registers, macros, marks, folds, undo files | core | engine | checked against `nvim --headless` on about 42,000 cases; every divergence is listed with its reason (docs/CORE-STATUS.md) |
| Fuzzy find files, live grep, recent files, buffers, lines of the buffer, the list, commands, keys, options, marks, themes | core + plugin | the picker with the list, keys, options, marks and themes is core; `finder` has files, grep, recent, buffers, lines, commands | `<Space>ff fg fr fb ...`; async, ripgrep/fd when present, built-in walker and grep otherwise; frecency |
| Symbols (this file), diagnostics list, TODO list, word under cursor | core + plugin | finder sources; `todo` for the TODO list | symbols are a lexical outline; LSP document and workspace symbols come in 0.33.0 |
| File tree | plugin `explorer` (0.24.0) | `:Neotree`, `<Space>e` | git letters |
| Buffers: next, previous, alternate, delete, list, buffer line | core + plugin | core commands; `bracketed` keys; `statusline` buffer line | |
| Windows, tab pages, sessions | core + plugin | window model, `:Session`; plugin `session` (cursor positions, recent files) | cursor, layout and tab pages |
| LSP: hover, definition, references, rename, code action, format, signature, inlay hints, semantic tokens, completion popup, snippets | bundled plugin `lsp` (popup and snippets: core) | `plugins/lsp` | `K gd grr grn gra`, `:Lsp ...`; servers found on `$PATH` or installed with `:LspInstall`. Navigation (`gri grt gO`, type definition, implementation, call hierarchy) is open |
| Diagnostics: signs, list, next and previous, float at cursor | core + plugin | LSP client; `bracketed` (`[d ]d`) | toasts for server messages via `notify` |
| Git gutter, hunk stage/reset/diff/blame/list, `:Git` log/show/diff/blame, branches, commits | plugin `git` | `plugins/git` over m31git (in process) | the `gh*` chords (`ghs ghr ghS ghR ghd ghD ghb ghl`), `]h [h`, `ih ah`, `:Git`, `:Hunk`, `:Branches`, `:Commits`, `:Changed` |
| Terminal pane | plugin `terminal` (0.29.0) | `:terminal`, `<Space>t` | line-oriented pane; `<C-\><C-n>` leaves. Float and split terminals, per-project sessions and the VT rewrite come in 0.32.3 |
| Surround | plugin `surround` | `:set surround` | `ys ds cs S` |
| Auto pairs, comment toggle | core | engine options `autopairs`, `comment` | `gc gcc` |
| which-key (leader and prefix popup) | plugin `whichkey` | `:set whichkey` | on by default |
| Pinned files (harpoon) | plugin `harpoon` | | `<Space>ha he hn hp hd 1..9` |
| Notifications | plugin `notify` | | toasts; `:Notifications` history; `:messages` is the core ring |
| Statusline extras, buffer line | plugin `statusline` | | branch, hunk counts, E/W, server activity |
| Move lines, label jump, indent guides | plugins `move`, `jump`, `guides` | | |
| Project settings | core; plugin `editorconfig` | `.m3.toml`; `.editorconfig` | tabstop, formatting, per-project options |
| Themes, transparent terminals, truecolor with fallbacks | core + plugin `themes` | theme engine with `default`; 13 themes in the plugin | |
| Clipboard, mouse, bracketed paste | core | | the system clipboard is the default register; OSC 52 / wl-copy / xclip / pbcopy detected |
| The generic list, `:grep`, `:vimgrep`, `:make` | core (0.20.0, the list since 0.25.0) | `:l`, `:lnext`, `[l ]l`, docs/LIST.md, docs/VI-CORE.md | the finder's `<C-q>`, LSP references and hunks fill it too; `:make` output is parsed as `file:line:col: text`, `file:line: text` or `file(line,col): text`; `'errorformat'` is not read |
| Multi-buffer / project search and replace | plugin `search`; core (0.19.0) | `:Search PATTERN`, `:Replace TEXT`, `<Space>sr`; `:ldo` `:lfdo` `:bufdo` `:windo` `:argdo` `:tabdo` | `:Replace` shows what changes in each file and asks (`y` `n` `a` `q`); buffers change, `:wa` writes, `u` undoes. Or send any hits to the list (`<C-q>` or `:grep`), then `:ldo s/old/new/ \| update` |
| Diff mode (two windows) | plugin `diff` | `:diffthis`, `:diffoff`, `]c [c`, `do dp` | two buffers; no `foldmethod=diff`; `:Git diff` and `ghd`/`ghD` show a file against git |
| Tree-sitter text objects, folds, indent, highlights | **missing**: 0.34.0 and 0.35.0 (required before 1.0) | docs/TREE-SITTER.md | the lexical `syntax` library highlights for now |
| Miller-column file browser | plugin `miller` | `:Miller`, `<Space>E` | browsing and opening with a preview; files are added, renamed and deleted in the tree |
| Virtual text (inline diagnostics, blame, inlay hints inline) | **missing**: 0.37.0 | | hints and diagnostics are drawn at line end today |
| Spell checking | **declined** | NORTH-STAR section 3 | not in 1.x |
| Debugger (DAP) | **declined** | NORTH-STAR section 3 | post 1.0 |
| Full git UI (fugitive, lazygit dashboard) | **declined** | NORTH-STAR section 3 | `mgit`, `gitui`; the `git` plugin covers reading and hunks |
| Remote files (netrw protocols) | **declined** | NORTH-STAR section 3 | |

## Gaps, in the order they hurt a daily user

1. **The terminal promised for 0.32** (float and split terminals, sessions per project, smooth under a flood): 0.32.3.
2. **LSP navigation and a server installer**: a missing server is the commonest reason to reach for nvim. 0.33.0.
3. **Tree-sitter** (structural text objects, indent, folds, highlights that understand the language with no server): 0.34.0 and 0.35.0.
4. **A reviewable project-wide replace**: today `:ldo s/old/new/ | update` works but shows nothing before it writes. 0.36.0.
5. **Two-window diff** (`:diffthis`, `:diffoff`, `]c [c`, `do`/`dp`): done, the plugin `diff`.
6. **The owner's own keys and plugins**: derived from `~/.config/nvim` into docs/NVIM-GAP.md, the accepted rows in 0.40.x.
7. **Polish**: one message format, `:help` topics and a man page, every bundled plugin on the toolkit: 0.41.0.

What the owner actually misses while working takes precedence over this order: see docs/DOGFOOD.md.
