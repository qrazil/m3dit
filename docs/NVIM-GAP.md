# The owner's nvim config against m3: the gap table

Status: derivation, 2026-12-15, against m3 0.32.1 (ns2/main) and the owner's `~/.config/nvim` of that day (60 `lazy-lock.json` entries, 53 spec files in
`lua/plugins/`, 23 active mappings in `lua/config/keymaps.lua`). **Owner review: done 2026-12-15** (all rows accepted except the five the owner changed: lazy and `<leader>ps`, nui, plenary, devicons). Rows that one of his decisions K1 to K12
(docs/KEYMAP-REVIEW.md section 13) covered were accepted before the review.

This is the "owner's own nvim keymap and plugin list" row of docs/NORTH-STAR.md section 5. The accepted `add-core` and `add-plugin` rows that no earlier
release covers ship in 0.40.x (NORTH-STAR section 6). docs/KEYMAP-REVIEW.md (0.20.0) is the key-by-key review this table builds on; where they disagree,
this table is newer and the owner's veto (section 7) is newest. The release numbers 0.33.0 to 0.41.0 below are the plan of 2026-12-15, not releases: that
plan was dropped, and the release 0.33.0 has what a row asks for only where it says `done`; the other accepted rows are not scheduled.

## 1. How this table is made and checked

`scripts/nvim_gap.py` reads the config and lists every item with an id:

| id | what it is |
|---|---|
| `lock:NAME` | an entry of `lazy-lock.json` (everything lazy.nvim installed, dependencies and disabled specs included) |
| `spec:FILE.lua` | a plugin spec file `lua/plugins/FILE.lua` |
| `map:MODE:LHS` | an active mapping of `lua/config/keymaps.lua` (commented-out lines do not count) |

```
python3 scripts/nvim_gap.py ~/.config/nvim --check       # every id has exactly one row, verdicts and reviews are valid; exit 0 or 1
python3 scripts/nvim_gap.py ~/.config/nvim --inventory   # every id with the repositories, disabled specs and keys read for it
python3 scripts/nvim_gap.py ~/.config/nvim --missing     # a skeleton row for each id not in this file yet
```

When the config changes, `--check` names the new ids (no row) and the gone ones (stale row). A row covers every id in backticks in its first cell, so a
spec file and its lock entry share one row.

**Verdicts.** `have`: m3 0.32.1 does the job (the m3 column names how). `add-core`: m3 gets it in the core or in a profile (profiles are core,
`engine/MED_profile.m31`). `add-plugin`: a bundled or opt-in m3 plugin gets it. `post-1.0`: wanted, but after 1.0 (big features are plugins after 1.0,
owner 2026-12-15). `declined: REASON`: m3 does not take it.

An `add-core` row says `done:` with the test that shows it, or `open (Cnn)` with the milestone of the plan `core-1.0` that builds it; `scripts/check_docs.py` checks
that and prints the open ones. Since the scope change of 2026-12-21 (docs/NORTH-STAR.md section 2) the rows for the finder, surround, LSP, tree-sitter and icons
are `add-plugin` with the plugin's name, whatever the owner's review of 2026-12-15 called them.

**Review.** `pending` (not yet seen by the owner), `accepted (K..)` or `accepted (owner DATE)`, `vetoed: what he said instead`.

"`nvim` profile" is `:Profile nvim` (docs/KEYMAP.md "Profiles"): his keys on top of the `legacy` tree. "`default`" is the profile m3 starts in.

## 2. His own mappings (`lua/config/keymaps.lua`)

| item | his action | m3 0.32.1 | verdict | lands in | review |
|---|---|---|---|---|---|
| `map:n:<leader>n` | `:enew` | `<Space>n` in `nvim` (new buffer); `default` has it on `fn` | have | - | accepted (owner 2026-12-15) |
| `map:i:jk` | leave Insert | `jk_escape`, on in `default` and `nvim` | have | - | accepted (owner 2026-12-15) |
| `map:n:<leader>ll` | diagnostic float | `<Space>ll` in `nvim`, `<Space>Dl` in `default` | have | - | accepted (owner 2026-12-15) |
| `map:n:<leader>]]` `map:n:<leader>[[` | next / previous diagnostic | `<Space>]]` `<Space>[[` in `nvim`; `]d [d` everywhere | have | - | accepted (owner 2026-12-15) |
| `map:n:<leader>sv` `map:n:<leader>sh` `map:n:<leader>se` `map:n:<leader>sc` | vsplit, split, equalize, close | `<Space>sv sh se sc` in `nvim` (his `sh` also means surround highlight; the split wins, as in his config) | have | - | accepted (owner 2026-12-15) |
| `map:n:<leader>ps` | `:Lazy sync` | no counterpart | add-core, done: `tests/test_pluginmgr.sh`, `tests/pluginmgr_pty.py`. m3's own plugin manager (the owner's lazy): install, update, pin, enable and disable out-of-tree plugins from one command, plus `<Space>ps` to sync them in `nvim` | 0.33.0 | vetoed: owner 2026-12-15: "we also have our own versions of mason and lazy"; the plugin manager is core |
| `map:n:<leader>ms` | `:Mason` | none | add-plugin `lsp`, done: `plugins/lsp/tests/lspinstall_pty.py`. `<Space>ms` opens `:LspInstall`, m3's own mason (user-local servers) in `nvim` | 0.33.0 | accepted (owner 2026-12-15) |
| `map:n:<leader>cc` `map:n:<leader>ca` | CodeCompanion chat / actions (the plugin itself is `enabled = false`) | `<Space>ca` is code action in `nvim` | post-1.0: AI is a plugin after 1.0; 1.0 proves the API with a mock streaming assistant. Until then `ca` stays code action | after 1.0 | accepted (owner 2026-12-15) |
| `map:n:<leader>b` | buffer_manager menu | `<Space>b` runs `:Buffers` (picker) in `nvim` | have (the list is a picker, not an editable buffer; delete from it with B19 `dd`) | - | accepted (owner 2026-12-15) |
| `map:n:<leader>gn` | `:Git checkout -b ` (typed) | `<Space>gn` types `:!git checkout -b ` in `nvim`; `default` `gn` | have | - | accepted (K5) |
| `map:n:<leader>gr` | `:Git branch -m ` (typed) | `<Space>gr` types `:!git branch -m ` in `nvim`; `default` `gR` | have | - | accepted (K5) |
| `map:n:<leader>gdd` | `:DiffviewOpen` (all changes, two panes) | `<Space>gdd` runs `:Git diff` (a list) | add-plugin: the `git` plugin opens a two-window diff on `:diffthis` | 0.39.0 | accepted (owner 2026-12-15) |
| `map:n:<leader>gt` | `:DiffviewOpen -- %` (this file) | `<Space>gt` runs `:Git diff` | add-plugin: this file against the index in two windows (the `ghD` move of 0.39.0) | 0.39.0 | accepted (owner 2026-12-15) |
| `map:n:<leader>z` `map:n:<leader>o` `map:n:<leader>w` | close, only, write | `<Space>z o w` in `nvim`; `default`: `wd`, `wo`, `<C-s>` | have | - | accepted (owner 2026-12-15) |
| `map:n:<leader>R` | `:checktime` then `:bufdo! e` (reload every buffer) | `<Space>R` reloads the current file; auto-reload covers files changed on disk | add-core, done: `tests/cursors_pty.py` (reload). `<Space>R` reloads every unmodified buffer and reports the count | 0.40.x | accepted (owner 2026-12-15) |
| `map:t:<C-\><C-]>` | leave terminal input | terminal pane: `<C-\><C-n>` | add-plugin: the `terminal` plugin takes `<C-\><C-]>` too in `nvim` | 0.40.x | accepted (owner 2026-12-15) |

## 3. His plugin specs and their lock entries

| item | what it does for him | m3 0.32.1 | verdict | lands in | review |
|---|---|---|---|---|---|
| `spec:aerial.lua` `lock:aerial.nvim` | outline (`enabled = false`) | `:Symbols`; the stale `<Space>a` line of the `nvim` profile goes (K8) | declined: disabled in his config | - | accepted (K8) |
| `spec:autopairs.lua` `lock:nvim-autopairs` | bracket pairs | plugin `autopairs` (`:set autopairs`) | have | - | accepted (owner 2026-12-15) |
| `spec:avante.lua` | AI chat (`enabled = false`) | none | declined: disabled in his config (AI assistants are plugins after 1.0 in any case) | - | accepted (owner 2026-12-15) |
| `spec:blink.lua` `lock:blink.cmp` | completion: Tab accept, `<C-j>/<C-k>` move, `<S-j>/<S-k>` scroll docs, `<C-d>` docs, ghost text, signature | completion popup, `set pumkeys=blink` in `nvim`, signature help | add-core, done: `tests/cursors_pty.py` (documentation). The documentation pane beside the popup with `<C-d>` show/hide and `<S-j>/<S-k>` scroll. Ghost text comes from minuet (AI), not taken | 0.40.x | accepted (owner 2026-12-15) |
| `spec:block.lua` `lock:current-block` | highlight of the current block (`enabled = false`) | none | declined: disabled in his config | - | accepted (owner 2026-12-15) |
| `spec:buffer_manager.lua` `lock:buffer_manager.nvim` | buffer list menu | `:Buffers` picker | have (see `<leader>b`) | - | accepted (owner 2026-12-15) |
| `spec:claude-code.lua` `lock:claude-code.nvim` | Claude Code CLI in a terminal window (active) | `:terminal claude` in a terminal pane | post-1.0: an AI plugin after 1.0; float/split terminals (0.32.3) carry the same CLI meanwhile | after 1.0 | accepted (owner 2026-12-15) |
| `spec:cmp.lua` `lock:nvim-cmp` | completion (`enabled = false`, replaced by blink) | completion popup | declined: disabled in his config | - | accepted (owner 2026-12-15) |
| `spec:codecompanion.lua` `lock:codecompanion.nvim` | AI chat (`enabled = false`; his `cc` `ca` still point at it) | none | declined: disabled in his config (the keys are section 2) | - | accepted (owner 2026-12-15) |
| `spec:color-utils.lua` `lock:colortils.nvim` | `:Colortils` colour picker / converter | none | post-1.0: an opt-in plugin on the toolkit | after 1.0 | accepted (owner 2026-12-15) |
| `spec:conform.lua` `lock:conform.nvim` | format on save per filetype (rustfmt, ruff, stylua, prettierd/prettier, a Java spotless command with a macOS path) | `:Formatter` and `formatonsave`; the `nvim` profile declares the same formatters | have (spotless_maven: a `:Formatter java` line in his keymap file when he wants it) | - | accepted (owner 2026-12-15) |
| `spec:copilot.lua` `lock:copilot.lua` `lock:copilot-cmp` | Copilot (both specs `enabled = false`) | none | declined: disabled in his config | - | accepted (owner 2026-12-15) |
| `spec:CopilotChat.lua` `lock:CopilotChat.nvim` | Copilot chat (`enabled = false`) | none | declined: disabled in his config | - | accepted (owner 2026-12-15) |
| `spec:diffview.lua` `lock:diffview.nvim` | two-pane diff and file history | `:Git diff`, `:Git log`, `ghD` (one window) | add-plugin: two-window diff on core `:diffthis` in the `git` plugin; the file-list panel of diffview after it | 0.39.0 | accepted (owner 2026-12-15) |
| `spec:fzf-lua.lua` | fuzzy finder (`enabled = false`; no lock entry) | the finder | declined: disabled in his config | - | accepted (owner 2026-12-15) |
| `spec:git-conflict.lua` `lock:git-conflict.nvim` | conflict markers highlighted, `o t 0 b` choose ours / theirs / none / both, `n p` next / previous (active) | none | add-plugin: an opt-in `conflict` plugin (highlight, the six keys inside a conflict, `[x ]x`), on in `nvim` | 0.40.x | accepted (owner 2026-12-15) |
| `spec:gitsigns.lua` `lock:gitsigns.nvim` | signs, hunk keys, toggles, blame, diff this | `git` plugin: signs, `]h [h`, `ghs ghr ghS ghR ghd ghD ghb ghl`, `ih ah`; his `> < - _ hS hu hR hp hb` in `nvim` | add-plugin: the missing keys of section 5 (`hd hD hq`, the `t*` toggles: word diff, line highlight, inline blame, deleted lines) | 0.37.0 to 0.40.x | accepted (owner 2026-12-15) |
| `spec:harpoon.lua` `lock:harpoon` | pinned files `ha he hn hp`, `<leader>1..9` | `harpoon` plugin, the same keys; `hp` = hunk preview in a tracked buffer, harpoon previous elsewhere, `hP` harpoon previous everywhere | have | - | accepted (K3) |
| `spec:indent-blankline.lua` | indent guides (`enabled = false`; no lock entry) | `guides` | declined: disabled in his config | - | accepted (owner 2026-12-15) |
| `spec:lua-snip.lua` `lock:LuaSnip` | snippet engine | the plugin `snippets` (VS Code grammar, `snippets.json`, Tab jumps) | have | - | accepted (owner 2026-12-15) |
| `spec:lualine.lua` `lock:lualine.nvim` | statusline, transparent | `statusline` plugin, transparency | have | - | accepted (owner 2026-12-15) |
| `spec:marks.lua` `lock:marks.nvim` | mark letters in the sign column | marks drawn as signs (sign priority marks > diagnostics > git) | have | - | accepted (owner 2026-12-15) |
| `spec:markview.lua` `lock:markview.nvim` | markdown rendered in the buffer | none (needs the tui-markdown library release) | post-1.0: an opt-in plugin | after 1.0 | accepted (owner 2026-12-15) |
| `spec:mason.lua` `lock:mason.nvim` `lock:mason-lspconfig.nvim` | server installer; lua_ls, pyright, rust_analyzer, eslint | none | add-plugin `lsp`, done: `plugins/lsp/servers.toml` (no eslint). `:LspInstall`, m3's own mason, with user-local servers (a 1.0 requirement) | 0.33.0 | accepted (owner 2026-12-15) |
| `spec:mini-bracketed.lua` `lock:mini.bracketed` | all mini.bracketed pairs: `b c d f i j l o q t u w x y` | `bracketed`: `[b [l [d [h [c [t` (m3 meanings for `c` and `t`) | add-plugin: in `nvim` his meanings and the missing targets: `[c` comment, `[f` file, `[i` indent, `[j` jump, `[o` oldfile, `[t` tree-sitter node, `[u` undo, `[w` window, `[x` conflict, `[y` yank | 0.40.x (`[t` after 0.35.0) | accepted (owner 2026-12-15) |
| `spec:mini-colors.lua` `lock:mini.colors` | `<leader>kk` interactive colour-scheme tweak | themes, `<Space>fC` theme picker | declined: themes are files to edit; an interactive tweaker is not worth a key | - | accepted (owner 2026-12-15) |
| `spec:mini-diff.lua` | diff overlay (`enabled = false`; no lock entry) | `git` gutter | declined: disabled in his config | - | accepted (owner 2026-12-15) |
| `spec:mini-extras.lua` `lock:mini.extra` | extra pickers (diagnostics, symbols, ...) | finder sources | have | - | accepted (owner 2026-12-15) |
| `spec:mini-files.lua` `lock:mini.files` | `<leader>e` column explorer, `R` refresh, `gs` sort by time | the plugin `miller`: columns on `<Space>E`, in the `nvim` profile also on `<Space>e` | have, with his `R` and `gs`; files are edited in the tree (`:Neotree`), not in the columns | - | accepted (K4) |
| `spec:mini-indentscope.lua` `lock:mini.indentscope` | scope line, `ii ai [i ]i` | `guides` (all levels, no current scope) | add-plugin: current-scope highlight in `guides`; `ii ai [i ]i` through the text-object registry | 0.35.0 | accepted (owner 2026-12-15) |
| `spec:mini-jump2d.lua` `lock:mini.jump2d` | label jump (`enabled = false`) | `<Space>j` | declined: disabled in his config | - | accepted (owner 2026-12-15) |
| `spec:mini-move.lua` `lock:mini.move` | `H J K L` move / shift, Visual `<C-h/j/k/l>` | the same keys in `nvim`; `<A-hjkl>` in `default` | have | - | accepted (owner 2026-12-15) |
| `spec:mini-picker.lua` `lock:mini.nvim` | his picker setup and the keys of section 5 (`ff fr fg fb fe fq gf gh gb gc gC gp gdr dd ds dw`, `gd gr gi gt`) | the finder; most keys exist in `nvim` | add-plugin `finder` (hunks and branches: `git`; diagnostics and symbols: `lsp`): the missing finder keys of section 5 (`fr` resume, `fg` buffer grep, `gh` hunk picker, `dd ds dw`, `gp` and `gdr` compare against a branch) | 0.33.0 to 0.40.x | accepted (owner 2026-12-15) |
| `spec:mini-surround.lua` `lock:mini.surround` | `<leader>sa sd sr sf sF sh` | core surround: `sa sd sr` in `nvim` (K12 keeps them there), `ys ds cs S` everywhere | add-plugin `surround`: find (`sf`, `sF`) and highlight; `sh` stays the split, as in his config | 0.40.x | accepted (owner 2026-12-15) |
| `spec:minuet-ai.lua` `lock:minuet-ai.nvim` | AI completion (Claude, ghost text, active) | none | post-1.0: an AI plugin after 1.0; the streaming and virtual-text APIs it needs are proven in 1.0 | after 1.0 | accepted (owner 2026-12-15) |
| `spec:neo-git.lua` `lock:neogit` | git UI (`enabled = false`) | `<Space>gg` changed files | declined: disabled in his config | - | accepted (owner 2026-12-15) |
| `spec:neo-tree.lua` `lock:neo-tree.nvim` `lock:nvim-lsp-file-operations` `lock:nvim-window-picker` | file tree and its helpers (`enabled = false`) | `explorer` plugin (`:Neotree` is an alias) | declined: disabled in his config | - | accepted (owner 2026-12-15) |
| `spec:neoscroll.lua` `lock:neoscroll.nvim` | animated scrolling (keys and mouse wheel) | `smoothscroll` is stored only | post-1.0: animation must fit the key-to-first-byte budget (docs/UX-PERF.md) before it is offered | after 1.0 | accepted (owner 2026-12-15) |
| `spec:neotest.lua` | test runner (`enabled = false`; no lock entry) | `:make` into the generic list | declined: disabled in his config | - | accepted (owner 2026-12-15) |
| `spec:no-neck-pain.lua` `lock:no-neck-pain.nvim` | centre the only window (active) | none | add-plugin: an opt-in `center` plugin; needs a core option for side padding | 0.40.x | accepted (owner 2026-12-15) |
| `spec:nui.lua` `lock:nui.nvim` | UI library | the plugin toolkit (API 0.9.0) | add-core, done: `tests/t_ext_vtext.m31` (the views), `tests/plugins_pty.py`. nui's components (popup, input, menu, split, layout, tree and table views) are part of the built-in UI library (the toolkit), documented for plugin authors | 0.41.0 | vetoed: owner 2026-12-15: plenary and nui are part of the built-in UI library |
| `spec:nvim-highlight-colors.lua` `lock:nvim-highlight-colors` | colour literals with their colour as background | none | add-plugin: the opt-in `colors` plugin (background swatch, named and Tailwind colours) | 0.40.x | accepted (owner 2026-12-15) |
| `spec:nvim-java.lua` `lock:nvim-java` `lock:spring-boot.nvim` | jdtls set-up, Java test / debug / Spring Boot extras (active) | the generic LSP client | declined: Java goes through the LSP client and `:LspInstall jdtls`; the Java-specific extras are not in scope | - | accepted (owner 2026-12-15) |
| `spec:nvim-lspconfig.lua` `lock:nvim-lspconfig` | server configs | the core LSP client and its server table | have | - | accepted (owner 2026-12-15) |
| `spec:nvim-notify.lua` `lock:nvim-notify` | toasts | `notify` plugin | have | - | accepted (owner 2026-12-15) |
| `spec:nvim-ufo.lua` `lock:nvim-ufo` `lock:promise-async` | folds from tree-sitter then indent, all open; `zR zM` | indent and marker folds, `zR zM` (oracle-checked) | have (tree-sitter folds join in 0.35.0) | - | accepted (owner 2026-12-15) |
| `spec:nvim-web-devicons.lua` `lock:nvim-web-devicons` | file icons | the plugin `icons` (`:set icons`, docs/FONTS.md) | have: a built-in icon set with an ASCII fallback, off until `:set icons`; a richer plugin can come later | - | vetoed: owner 2026-12-15: a plugin can come later but at least one icon set is built in |
| `spec:THEME.lua` `lock:gruvbox-material` `lock:nightfox` `lock:tokyonight.nvim` | gruvbox-material active; nightfox and tokyonight disabled | `gruvbox-material`, `nightfox`, `tokyonight` themes ship | have | - | accepted (owner 2026-12-15) |
| `spec:todo-comments.lua` `lock:todo-comments.nvim` | TODO highlight and list | `todo` plugin | have | - | accepted (owner 2026-12-15) |
| `spec:tree-sitter.lua` `lock:nvim-treesitter` | highlight and indent for c, java, python, lua, js/ts/tsx, json, html, rust, groovy, cpp | lexical `syntax` highlighting | add-plugin `treesitter`: tree-sitter on grove | 0.34.0 and 0.35.0 | accepted (owner 2026-12-15) |
| `spec:trouble.lua` `lock:trouble.nvim` | `xx xX cs cl xL xQ` panels | `xx xX xL xQ cs` in `nvim` (diagnostics, symbols, generic list) | add-plugin `lsp`: `cl` (LSP definitions / references panel) on the LSP navigation of 0.33.0 | 0.33.0 | accepted (owner 2026-12-15) |
| `spec:vim-fugitive.lua` `lock:vim-fugitive` | `:Git`, `<leader>gg` status | `:Git` log/show/diff/blame, `<Space>gg` changed files | have (status is a picker; staging from it is B19 `<Tab>`) | - | accepted (owner 2026-12-15) |
| `spec:which-key.lua` `lock:which-key.nvim` | which-key, `<leader>?` buffer-local keys | plugin `whichkey`, `<Space>?` all keys | have | - | accepted (owner 2026-12-15) |

## 4. Lock entries with no spec of their own

| item | why it is installed | verdict | lands in | review |
|---|---|---|---|---|
| `lock:lazy.nvim` | the plugin manager | add-core, done: `tests/test_pluginmgr.sh`, `tests/plugins_pty.py`. m3's own plugin manager (the owner's lazy): install, update, pin, enable and disable out-of-tree plugins from one command, plus `<Space>ps` to sync them in `nvim` | 0.33.0 | vetoed: owner 2026-12-15: "we also have our own versions of mason and lazy" |
| `lock:plenary.nvim` | Lua library for many specs | add-core, done: `tests/t_ext_rpc.m31` (processes, HTTP), `tests/t_util.m31`. plenary's jobs are part of the built-in library: async jobs and processes, paths and directory scans, HTTP through a helper, a test harness for plugins | 0.41.0 | vetoed: owner 2026-12-15: plenary and nui are part of the built-in UI library |
| `lock:friendly-snippets` | snippet collection for LuaSnip | post-1.0: a snippet-collection plugin in the VS Code format m3 already reads | after 1.0 | accepted (owner 2026-12-15) |
| `lock:nvim-dap` | debugger client (pulled in by nvim-java) | post-1.0: a debugger is a plugin after 1.0; 1.0 proves the API with a mock DAP plugin | after 1.0 | accepted (owner 2026-12-15) |

## 5. Keys inside his plugin specs that m3 does not have yet

The rows of section 3 name the plugin; this table names the keys. Its rows have no ids (the checker does not read it). "nvim" means the `nvim` profile.

| his key | job | m3 0.32.1 | verdict | lands in | review |
|---|---|---|---|---|---|
| mini.picker `<leader>fg` | live grep of the current buffer | `nvim`: project grep; `default`: buffer grep | add-plugin `finder`: `nvim` `fg` = buffer grep | 0.40.x | accepted (K1) |
| mini.picker `<leader>fr` | resume the last picker | recent files; the finder has no resume | add-plugin `finder`: finder resume; `nvim` `fr`, `default` `sR` | 0.40.x | accepted (owner 2026-12-15) |
| mini.picker `<leader>gh` | hunks of this file (picker) | `ghl` (list) | add-plugin `git`: `nvim` `<Space>gh` = `ghl` | 0.40.x | accepted (owner 2026-12-15) |
| mini.picker `<leader>dd ds dw` | diagnostics, document symbols, workspace symbols | `default` `Dd Ds Dw`; nothing in `nvim` | add-plugin `lsp`: `nvim` `d` group, LSP symbols from 0.33.0 | 0.33.0 | accepted (K2) |
| mini.picker `<leader>gp` `<leader>gdr` | diff HEAD against a picked branch / remote branch | none | add-plugin `git`: branch picker into the two-window diff | 0.39.0 | accepted (owner 2026-12-15) |
| mini.picker `gd gr gi gt` | definition, references, implementation, type definition as pickers | `gd`, `grr`, and `gri grt` from 0.33.0 | declined: `gr gi gt` shadow vi and nvim 0.11 keys; nvim's `grr gri grt` instead | - | accepted (K9) |
| mini.picker `<leader>gb gc gC gf` | branches, remote branches, commits, modified files | the same keys in `nvim` | have | - | accepted (K5) |
| gitsigns `<leader>hd hD hq` | diff this, against a base, leave the diff | `ghD` (one window) | add-plugin: on `:diffthis` | 0.39.0 | accepted (owner 2026-12-15) |
| gitsigns `<leader>tg` | toggle signs | `<Space>gt` in `nvim` | add-plugin: `nvim` `tg` | 0.40.x | accepted (owner 2026-12-15) |
| gitsigns `<leader>tw tl td` | word diff, line highlight, deleted lines | none | add-plugin: three `git` toggles | 0.40.x | accepted (owner 2026-12-15) |
| gitsigns `<leader>tb ta` | inline blame, all toggles | `ghb` (blame in the message line) | add-plugin: inline blame on virtual text | 0.37.0 | accepted (owner 2026-12-15) |
| gitsigns `-` `_` in Visual | stage / reset the selected lines | the whole hunk | add-plugin: pass the range (Visual `ghs ghr` do it already) | 0.40.x | accepted (owner 2026-12-15) |
| trouble `<leader>cl` | LSP panel | none | add-plugin `lsp`: with LSP navigation | 0.33.0 | accepted (owner 2026-12-15) |
| mini.files `R`, `gs` | refresh, sort by time | the same keys in the columns of `miller` | have | - | accepted (K4) |
| mini.surround `<leader>sf sF` | find surrounding right / left | none | add-plugin `surround` | 0.40.x | accepted (owner 2026-12-15) |
| git-conflict `o t 0 b n p` | resolve a conflict | none | add-plugin: `conflict` | 0.40.x | accepted (owner 2026-12-15) |
| blink `<C-d>`, `<S-j>/<S-k>` | completion docs | none | add-core, done: `tests/cursors_pty.py` (documentation) | 0.40.x | accepted (owner 2026-12-15) |
| mini.colors `<leader>kk` | colour-scheme tweak | none | declined: see section 3 | - | accepted (owner 2026-12-15) |

## 6. Totals and what 0.40.x gets

At this derivation: 136 ids (60 lock, 53 spec, 23 map) in 73 rows: have 25, add-core 6, add-plugin 18, post-1.0 8, declined 16 (after the owner review and the scope change of 2026-12-21). `python3 scripts/nvim_gap.py ~/.config/nvim --check` prints the totals per verdict.

What 0.40.x gets (accepted 2026-12-15), beyond rows an earlier release already covers (0.33.0 installer and LSP navigation, 0.34.0 and 0.35.0
tree-sitter, 0.37.0 virtual text, 0.38.0 miller columns, 0.39.0 `:diffthis`):

* outside 0.40.x, from the owner review: the built-in library takes nui and plenary (0.41.0), a built-in icon set (0.41.0), m3's own plugin manager with `<Space>ps` (0.33.0); `:LspInstall` is m3's own mason (0.33.0).
* core: `<Space>R` reloads every buffer; finder resume; `nvim` `fg` buffer grep, `gh` hunk picker, `ms` installer; the completion docs pane; surround find.
* plugins: `conflict` (git-conflict), `colors` (highlight-colors), `center` (no-neck-pain), the missing mini.bracketed targets, the gitsigns toggles,
  `<C-\><C-]>` in the terminal.
* after 1.0: AI (claude-code, minuet, CodeCompanion keys), DAP, markdown rendering, icons, colour picker, animated scrolling, a snippet collection.

## 7. Owner review

Not yet done. The owner's answer is written here, and each row he vetoes gets `vetoed: what he said` in its review cell; the rows he accepts get
`accepted (owner DATE)`.
