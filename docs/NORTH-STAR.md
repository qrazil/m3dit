# North Star

Version 3, written 2026-12-21, current at m3 0.33.0 (version 2: 2026-12-15; version 1: 2026-11-07 to 2026-11-09). This is the plan of record: the one page that says where m3 is going, in
what order, and what "1.0" means. When another document disagrees with this one, this one wins and the other is the one to fix (`python3 scripts/check_docs.py` catches the known kinds of drift).
The details are in `docs/CORE-AND-PLUGINS.md` (what is core and what is a plugin, and how a feature moves), `docs/EXTENSIONS.md` (the extension API and its planned slices),
`docs/DAILY-DRIVER.md` (what a working day needs), `docs/DIVERGENCE-AUDIT.md` and `docs/CORE-STATUS.md` (where m3 differs from vim and why), `docs/TREE-SITTER.md`, `docs/UX-PERF.md`,
`docs/DOGFOOD.md` and `docs/KEYMAP.md`. `docs/ROADMAP.md` is the older queue (0.7 to 0.15) and is kept for its decisions.

## 1. The goal

m3 is a new terminal editor, built on vim and nvim, that **replaces nvim as the owner's daily driver**. Its core is a **pure nvim-like editor**, and every other feature is a
plugin on a public API, shipped in the default bundle and enabled by default, so the editor a user starts is the same as before and the core stays small. It is fast (start-up
and per-key cost are budgets that fail a check, not hopes: section 7), and it **diverges from nvim wherever that is better**: nvim and helix are sources of ideas, not
specifications, and m3 does not copy their mistakes or their unwanted features.

The owner's definition of 1.0, in his words (2026-12): *"if we complete all in-built and create a great plugin system we can call it 1.0"*. His scope change of 2026-12-21 says
what "in-built" means: the core is the pure editor only, and everything else moves out to bundled plugins. So 1.0 is **a small, solid core plus a great plugin system, with all
current features shipped as bundled plugins enabled by default**. Section 8 turns that into checks.

All of that is in 0.33.0, which is **not** 1.0 and not a release candidate. Owner's decision of 2026-12-30: m3 has reference loops (`App` holds the `Editor`, `Editor.front` holds the
`App`, and the plugin registry is a third), and 1.0.0 ships only after they are fixed. The fix needs m31 phase 2 and may change the plugin API, so the API is 0.16.0 and frozen only
with 1.0.0 (section 8 row 22).

## 2. The laws in force

| law | in practice |
|---|---|
| The core is a pure nvim-like editor | buffers, windows, splits, modal editing, ex commands, registers, marks, macros, undo, search and replace in a buffer, folds, lexical syntax highlighting and the plugin API (the owner's list of 2026-12-21), plus the vim-native features of section 4 (Q1 = A) and the plugin manager. Nothing else is core code |
| Everything else is a bundled plugin, on by default, with the same UX | `plugins/NAME`, listed in `plugins/profiles/default.txt`, removable with `--without NAME`, switched at run time with `:PluginDisable NAME` / `:PluginEnable NAME`. A move keeps the default golden screens byte-identical except the lines of `tests/golden/allowed_diffs.txt`, leaves no copy behind in the core, and is checked by `bash scripts/check_moved.sh NAME` against its row of `tests/moves.tsv` |
| One binary, no code loaded at run time | a plugin is m31 source compiled into the binary; the plugin manager (`plugins.toml`, `m3.lock`, a rebuild with a smoke test and an atomic swap, `:PluginRollback`) changes the set by rebuilding. No `.so`, no `dlopen`, and no helper executable, tree-sitter included (section 4, Q2 = B) |
| The API lands before the feature moves | the extension API grows in additive slices (0.11 to 0.16, then 1.0.0, docs/EXTENSIONS.md section 15). Each addition names the plugin that uses it, a mock big plugin proves each slice on the day it lands, and a plugin never imports `engine/`, `ui/` or `proc` (`bash scripts/check_plugins.sh`) |
| Moving a feature costs no latency | the plugin-cost budgets of `bench/budgets.toml`: the default build at most 10 ms slower to start than the `--no-plugins` core, at most 1 ms on key p99, at most 1.10 times its resident memory; `bench/compare.py` within 10 percent at every move |
| Parity is a means, not a goal | the vi core (motions, operators, text objects, registers, marks, macros, ex basics) stays compatible and is checked against `nvim --headless` on about 42,000 cases; every deliberate difference is a row of `tests/oracles/divergences.tsv`, shown in docs/CORE-STATUS.md. A move never changes the oracle: when it diverges, the hook is fixed, never the corpus |
| Toggles and combined keys over paired keys | one key flips a state (`ghs` stages or unstages); `[`/`]` pairs stay as they are; the keymap audit applies this to the default maps |
| Hunks live under `gh*` | `ghs ghr ghS ghR ghd ghD ghb ghl`, `]h [h`, the objects `ih ah`; a Visual selection plus `ghs`/`ghr` acts on a range. The hunk operators that took a motion were removed in 0.31.0 (CHANGELOG); no `gS`/`gD` |
| One generic list instead of quickfix | `:l`, `:lnext`, `[l ]l`, `:ldo`, `:lfdo`; the finder's `<C-q>`, `:grep`, `:vimgrep`, `:make`, LSP references, tag matches and hunks all fill it; the `:c*` commands were removed in 0.27.0 and are refused with the `:l*` name to write instead. The list, `:make` and `:grep` are core |
| The system clipboard is the default register | `'clipboard'` is `unnamedplus`; no tool falls back to OSC 52, then the internal register; it never errors |
| Refuse out loud | something m3 dropped answers with what to write instead (`E492: ... write ':lnext'`, `E518: ... (reason)`), in the manner of the command line's own refusals |
| Defaults stay overridable | a user keymap or `:set` line overrides any default key or option; a moved feature keeps its option names (`whichkey`, `surround`, `autopairs`, ...) |
| No change to m31 from this plan | m3 works with the m31 release it pins; what m3 needs from m31 is written down (docs/PERF-ATTRIBUTION.md, docs/M31-ON-TRAP-REQUEST.md) and owned by the separate m31 C-parity plan |

The law of 2026-12-15 that kept which-key, surround, autopairs, indent guides and label jump in the core was reversed by the owner on 2026-12-21: they become the bundled
plugins `whichkey`, `surround`, `autopairs`, `guides` and `jump`, on by default.

## 3. Non-goals (unless the owner changes them)

Spell checking; a startup dashboard; a Vimscript or Lua interpreter (the extension language is m31); full-screen programs in the terminal (editors, pagers, htop): the 0.32.3
screen model is line oriented (a flood-proof rewrite, not an emulator), so they stay out of scope.

**Plugins after 1.0, with the API proven in 1.0:** a debugger (DAP), AI assistants (chat and ghost-text completion), remote files and collaborative editing. None of them
ships in 1.0, but 1.0 proves that the API carries each one with a mock plugin in `tests/fixtures/plugins/`: `mock_dap` (process service, JSON-RPC, signs, panels), `mock_ai`
(streaming into a float and ghost text), `mock_remote` (a buffer source scheme with read, write and stat) and `mock_collab` (ranged change events, undoable remote
transactions, plugin-owned cursors).

Tree-sitter and miller columns are bundled plugins of the queue (section 6), on by default.

## 4. Owner decisions for this plan

**2026-12-21 (this version).** The owner approved the plan `core-1.0` in chat on 2026-12-21. These answers are the owner's, not defaults:

| # | question | answer |
|---|---|---|
| scope | what is core | the pure nvim-like editor of section 2; everything else becomes a bundled plugin, enabled by default, with the same UX. Plugins stay m31 source compiled into the one binary |
| Q1 | gray-zone features the scope list does not name | **A, vim-native stays core**: CTRL-N/CTRL-P buffer-word completion and the completion popup (the pum widget; plugins add sources), the generic list with `:make`, `:grep` and `:vimgrep`, `gc` comments, digraphs, tags, undo files, clipboard, mouse and bracketed paste, `.m3.toml` project options, the minimal statusline and tab line, the theme engine with one default theme, `:Session`, the `:Keys` and `:Plugins` browsers, and the picker primitive (`MED_picker`, `MED_picker_view`, the `MED_fuzzy` scorer). **Plugins**: the which-key popup, surround, autopairs, indent guides, label jump, snippets, the 13 extra themes, smooth scrolling, editorconfig, `:Explore`, the finder sources and commands including the palette |
| Q2 | tree-sitter route | **B, grove compiled into the one binary**: the bundled plugin `treesitter` uses grove (pure m31, `qrazil/grove`, tagged and pinned after the licence table) behind the `MED_ts` seam. Parsing runs as a background job, off the key path; the first frame of a file is lexical and the tree-sitter highlights follow it. There is **no `m3-ts` helper executable** (docs/TREE-SITTER.md section 9) |
| - | the plugin manager | core (owner, nvim_gap_review): `plugins.toml`, `m3.lock`, starters from `plugins/profiles/*.txt`, a rebuild with a smoke test and an atomic swap, `:PluginRollback`; experimental in 0.33.0, complete in 0.39.0 |
| - | multi-cursor | a core engine feature (owner, 2026-12-15, design D1, `Win.selections()`), because modal editing is on the core list; plugins get read-only selections and plugin-owned cursor highlights in API 0.15 |
| - | releases | each release is pushed and tagged only after a green clean-clone gate and a verified fast-forward, and installed into `~/.local/opt/m3dit/vX.Y.Z` with `~/.local/bin/m3` pointing at it |

**2026-12-15 (version 2), still in force where the table above does not replace it:**

| # | question | answer |
|---|---|---|
| Q2 | "static and dynamic" | performance: static analysis of the emitted C and dynamic profiling of the hot paths (docs/PERF-ATTRIBUTION.md) |
| Q3 | m31 "on par with C" | **not in this plan.** A separate m31 C-parity plan owns every compiler and runtime change. This plan measures m3's hot paths and records the m31-side findings for it; m3-side fixes are ours (0.35.0) |
| Q4 | what 1.0 requires | every feature of the queue (section 6) done and tested, plus a great plugin system: a complete, documented extension API, every bundled plugin on the toolkit, a plugin author guide with examples, and plugin install, enable and disable that work. The perf budgets stay enforced. Items blocked by m31 are waived out loud (section 8). The day without nvim is **not** a gate: it is the dogfood protocol's goal (section 9) |

Its Q1 (grove first, a C helper process only if grove missed a gate) was superseded on 2026-12-21 by Q2 = B above. The spike of 2026-12-17 (docs/TREE-SITTER.md section 8)
stays the record of the numbers: gate A passed (key to first byte p99 2.42 ms on a 10k-line C file, reparse 0.22 ms, both off the key path), gate B failed (grove parses that
file in 146 to 166 ms against 50 ms), gate C passed for the core six. Under Q2 = B the parse runs off the key path, so gate B becomes "the first frame is lexical and never
waits": the measured first tree-sitter frame is held by the `ts-first-highlight` budgets in `bench/budgets.toml` (117 ms after the lexical frame for 1,000 lines of C), next to the 50 ms figure. Licences:
docs/GRAMMAR-LICENCES.md (208 files, all MIT or Apache-2.0); grammar files are vendored only after that table.

## 5. What ships where, and the distance to the goal

Core today means the code is in `engine/` or `ui/`; the last column is the release that moves it (the C ids are the milestones of the plan `core-1.0`). The full table, with
the reasons, is the section "What ships where" of docs/CORE-AND-PLUGINS.md.

| feature | ships as at 1.0 | today (0.33.0) | release |
|---|---|---|---|
| Vi engine, ex, registers, marks, macros, undo tree, folds, search and `:s`, windows, splits, tab pages, buffers | core | done (oracle-checked) | - |
| Lexical syntax highlighting (the `syntax` library) | core | done | - |
| CTRL-N/CTRL-P completion and the pum, the generic list with `:make`/`:grep`/`:vimgrep`, `gc`, digraphs, tags, undo files, clipboard, mouse, `.m3.toml`, minimal statusline and tab line, the theme engine with one theme, `:Session`, `:Keys`, `:Plugins`, the picker primitive | core (Q1 = A) | done | - |
| Multi-cursor | core (D1) | done (`tests/t_multicursor.m31`) | 0.33.0 (C23) |
| Plugin manager | core | done (docs/PLUGIN-MANAGER.md, `tests/test_pluginmgr.sh`) | 0.33.0 (C3, C24) |
| move, bracketed, harpoon, todo, notify, statusline, session, git, explorer, terminal | bundled plugins | done (`plugins/`) | - |
| The 13 extra themes, smooth scrolling (glide, animation), the which-key popup, editorconfig, `:Explore` (into `explorer`) | bundled plugins `themes`, `smooth`, `whichkey`, `editorconfig`, `explorer` | done | 0.33.0 (C6) |
| Label jump, autopairs, surround | bundled plugins `jump`, `autopairs`, `surround` (on the API 0.12 hooks) | done (`plugins/jump`, `plugins/autopairs`, `plugins/surround`) | 0.33.0 (C8) |
| Indent guides; the finder sources and commands with the palette (the git pickers go into `git`) | bundled plugins `guides`, `finder` | done | 0.33.0 (C11) |
| LSP: client, diagnostics, hover, semantic tokens, the completion source, format-on-save, `:Lsp`, `:Formatter`, Symbols; snippets | bundled plugins `lsp`, `snippets` | done (`plugins/lsp`, `plugins/snippets`) | 0.33.0 (C15) |
| `:LspInstall` (user-local servers, the owner's mason) | part of the `lsp` plugin | done (`plugins/lsp`) | 0.33.0 (C16) |
| Tree-sitter: highlights, structural text objects, indent, folds, incremental selection, with no server | bundled plugin `treesitter` (grove compiled in, Q2 = B) | done, 24 languages (`plugins/treesitter`) | 0.33.0 (C18) |
| Project search and replace; `:diffthis` | bundled plugins `search`, `diff` | done (`plugins/search`, `plugins/diff`) | 0.33.0 (C20) |
| Miller columns on `<Space>E`; file icons (`:set icons`, an ASCII fallback, docs/FONTS.md); statusline extras through service slots | bundled plugins `miller`, `icons`, `statusline` | done (`plugins/miller`, `plugins/icons`, `plugins/statusline`) | 0.33.0 (C21) |
| Extension API: buffer handle, ranged change events, remote transactions, plugin options (0.11); operator, text-object and insert hooks, key capture (0.12); virtual text, highlight namespaces, fold, indent and completion providers, toolkit widgets (0.13); process service, JSON-RPC, HTTP, service slots, write hooks, buffer sources (0.14); plugin cursors (0.15); clean-up (0.16) | the API | done: 0.16.0, not frozen | 0.33.0 |
| No reference loops in the app, the editor and the plugin registry; the API frozen as 1.0.0 | core and the API | not done, needs m31 phase 2 | 1.0.0 |
| Every bundled plugin on the toolkit (docs/TOOLKIT-ADOPTION.md) | plugins | done | 0.33.0 (C26) |
| Enforced perf budgets | `bench/budgets.toml`, `bench/uxperf.py --check-budgets`, `bench/compare.py`, `perf.yml` | done (0.32.2); one budget waived, for m31: idle wake-ups (docs/M31-REQUESTS.md) | 0.33.0 adds the plugin-cost budgets (C2) |

LSP navigation (document and workspace symbols, type definition, implementation, call hierarchy; reference `archive/lsp33`) and the plugin-scope rows of docs/NVIM-GAP.md are
work for the `lsp` and other plugins once they have moved; the plan `core-1.0` does not schedule them, and the owner decides whether they go before 1.0.

## 6. The queue: 0.33.0 to 1.0.0

The rows 0.33.0 to 0.39.0 are the plan's steps, not releases: on 2026-12-22 the releases of that name were dropped, and all of it, with the row "clean-up" that was planned as
1.0.0-rc1, ships together as the one release **0.33.0** (owner, 2026-12-30). The rows keep their numbers, because other documents name them.

An order, not dates. The state column holds the waiting word used below, the word for the release under way, `shipped vX.Y.Z` (the tag) or `refused: reason`, and nothing else (`scripts/check_docs.py` enforces
it). When a release is tagged its row changes in the same commit as the CHANGELOG heading. Each row names the milestones of the plan `core-1.0` that build it; each move is its
own commit, so the history stays bisectable. Gaps the owner hits while dogfooding (docs/DOGFOOD.md) go to the front of the queue.

| version | content | state |
|---|---|---|
| 0.32.0 | the plugin toolkit (floats, popup, prompt, select, layout, timing helpers), extension API 0.9.0 (untagged: its CI was red, 0.32.1 is the tag) | shipped v0.32.1 |
| 0.32.1 | the tests read the API version; the CI of 0.32.0 is green again | shipped v0.32.1 |
| 0.32.2 | m31 v0.15.0 everywhere (CI, release, local SDK); perf budgets in `bench/budgets.toml` enforced by `bench/uxperf.py --check-budgets`; `perf.yml` (scheduled, ratios against nvim); the dev loop (`./dev`, `TOOLS.md`, `scripts/check_skips.sh`, `scripts/check_docs.py`) | shipped v0.32.2 |
| 0.32.3 | the 0.32 terminal: float and split terminals, per-project sessions, the VT rewrite, smooth under a flood (`yes \| head -c 50M`), re-applied from `archive/term32-wip` | shipped v0.32.3 |
| 0.33.0 | C0 to C4: the docs for the pure-core scope and the stale-claim rules of `scripts/check_docs.py` (C1); the move-safety harness: pre-move golden screens, `tests/moves.tsv`, `scripts/check_moved.sh`, `tests/golden/allowed_diffs.txt`, the plugin-cost budgets, the waivers re-pointed (C2); the plugin manager MVP, experimental: `plugins.toml`, `m3.lock`, starters, a rebuild with a smoke test and an atomic swap, `:PluginRollback` (C3); the release and the REL procedure every later release reuses (C4). Nothing moves yet | shipped v0.33.0 |
| 0.34.0 | C5 to C9: API 0.11 (buffer handle, ranged change events, undoable remote transactions, plugin options; proven by `mock_collab`) and API 0.12 (operator and text-object registries, insert hooks, key capture with a label overlay); moves: the 13 extra themes (`themes`), glide and animation (`smooth`), the which-key popup (`whichkey`), `editorconfig`, `:Explore` into `explorer` (C6), then `jump`, `autopairs` and `surround` (C8) | shipped v0.33.0 |
| 0.35.0 | C10 to C13: API 0.13 (virtual text, highlight namespaces, fold, indent and completion providers, a render hook, toolkit widgets; proven by `mock_ai`); moves: `guides` and `finder` (the git pickers into `git`; the picker primitive stays core) (C11); the m3-side perf fixes: bytes for a one-cell change, bytes per scrolled frame (C12) | shipped v0.33.0 |
| 0.36.0 | C14 to C17: API 0.14 (process service, JSON-RPC, HTTP, service slots, write hooks, buffer sources; proven by `mock_dap` and `mock_remote`; the leaky git calls deprecated); moves: the `lsp` plugin (client, diagnostics, hover, semantic tokens, completion source, format-on-save, `:Lsp`, `:Formatter`, Symbols) and `snippets` (C15); `:LspInstall` in `lsp` (C16) | shipped v0.33.0 |
| 0.37.0 | C18 and C19: the `treesitter` plugin on grove, compiled in (Q2 = B): 24 languages, highlights, text objects, indent, folds and incremental selection, parsed in a background job with the lexical `syntax` library as the first frame and the fallback | shipped v0.33.0 |
| 0.38.0 | C20 to C22: new plugins `search` (project search and replace into the generic list, one undo step per buffer), `diff` (`:diffthis`, `:diffoff`, `:diffupdate`, `]c`/`[c`, `do`/`dp`, matched against `nvim -d`), `miller` (miller columns on `<Space>E`), `icons` (`:set icons`, an ASCII fallback, docs/FONTS.md) and the statusline extras through service slots | shipped v0.33.0 |
| 0.39.0 | C23 to C26: core multi-cursor (D1) and API 0.15 (read-only selections, plugin-owned cursors), the accepted core rows of docs/NVIM-GAP.md (C23); the plugin manager complete: SDK fetch, the default-bundle no-op, `:PluginUpdate`, the `<Space>ps` screen, an out-of-tree install (C24); every bundled plugin on the toolkit (C26); `SHA256SUMS` in the release (C23, verified in C25) | shipped v0.33.0 |
| clean-up | C27 and C28: API 0.16, with the deprecated calls (`Ctx.editor`, the git summary calls) removed and not frozen yet, the command, option and message consistency audit, `scripts/check_1_0.sh`, `docs/STABILITY.md`, `docs/PLUGIN-GUIDE.md` with the big-plugin chapter; one online plugin-manager smoke test against the real repository | shipped v0.33.0 |
| 1.0.0 | the reference loops fixed on m31 phase 2 (row 22 of section 8), the plugin API changed where that needs it and then frozen as 1.0.0 (C29); otherwise fixes only | queued |

## 7. Performance targets

Measured with `bench/uxperf.py` (latency and frame quality in a pty) and `bench/bench.py` (m3 against nvim and hx) on a quiet machine; method and history in docs/UX-PERF.md, the
attribution of where the time goes in docs/PERF-ATTRIBUTION.md. From 0.32.2 the limits live in `bench/budgets.toml` and `python3 bench/uxperf.py --m3d ./m3 --check-budgets` fails
when one is missed; a budget that is not met yet is listed there with its baseline number and the milestone that has to meet it (or `m31` when only an m31 release can), never
silently. The targets are for a machine as a user has it. Since 0.33.0 the budgets are measured with the processor's clock held up, and their limits are lower to match
(docs/UX-PERF.md, "Budgets", has both numbers).

| what | target | enforced by |
|---|---|---|
| key to first byte, single-cell actions (`l`, `w`, a typed character, `j`), 80x24 | p50 under 5 ms, p99 under 8 ms | `bench/uxperf.py --check-budgets` (0.32.2) |
| bytes written for a one-cell change | under 150 B | same (met since C12: `j` 148 B, a typed character 142 B; 187 B in 0.32.1 to 0.32.3) |
| a scroll of one line (held `j`, 80x24) | under 200 B a frame (0.8.0 wrote 176) | same (met since C12: 199 B; 1641 B in 0.32.1 to 0.32.3, docs/PERF-ATTRIBUTION.md fix m3-7) |
| start to first frame, 1k-line file | under 60 ms | `bench/bench.py`, same budgets file (ROADMAP item 29; no longer waived since 0.33.0: 58 to 59 ms, and 14 to 15 ms of 18 with the clock held up, where a miss fails) |
| resident memory, 100k-line file plus 1000 edits | under 120 MB | same |
| idle | under 30 wake-ups per second, no byte written | `bench/budgets.toml` (waived for m31: about 910 a second, all from the m31 runtime's carriers, m31-6) |
| the cost of the plugins: default build against the `--no-plugins` core | start-up at most 10 ms more, key p99 at most 1 ms more, resident memory at most 1.10 times; the default binary size recorded | `bench/budgets.toml` ids `plugin-cost-startup`, `plugin-cost-key-p99`, `plugin-cost-rss`, `binary-size-default` (0.33.0) |
| terminal under a flood (`yes \| head -c 50M`) | input-to-echo p99 under 16 ms, no frame gap over 50 ms | `bench/termbench.py --check` (0.32.3) |
| tree-sitter on the key path (10k-line C file) | key-to-first-byte p99 under 8 ms with tree-sitter on while it reparses; the parse runs off the key path | the spike's gate A, then the budget `ts-key-10k-p99` |
| tree-sitter cold start | the first frame is lexical as before; the first tree-sitter frame is measured and recorded (`ts-first-highlight`) against the 50 ms gate-B figure; embedded core grammars add at most 15 MB | `bench/budgets.toml` (0.33.0) |
| no regression between releases | p50s, frame bytes and bench numbers of the best of several candidate runs within 10 percent of the worst of the last baseline's runs (`bench/baseline/*.json`); p99s reported | `bench/compare.py` (0.32.2; spread-aware on master after it) |
| against nvim on CI runners | ratios only (absolute numbers are noise there) | `.github/workflows/perf.yml` (0.32.2) |

**m31 against C.** The question "where is the extra latency; is it Result and Option?" is answered with numbers in docs/PERF-ATTRIBUTION.md (static: the emitted C; dynamic:
profiles and allocation counts per hot path; m31 against C on the benchmark workloads). The parity target (median CPU within 1.5x of C, exceptions bounds and overflow traps
and reference counting) belongs to the separate m31 C-parity plan, not to this one; m3 picks up each m31 release that plan ships and re-runs the budgets.

## 8. The 1.0 bar

1.0.0 is tagged when every row below holds. Each names the command or CI job that proves it; `bash scripts/check_1_0.sh` runs the local ones in this order on a clean
clone of the release commit (`--list` shows them, `--only 8,14` runs some, `--released` adds the ones that need the tag and the installed binary). A row is never dropped to make the bar pass: it is waived out loud in the table under the list, with its reason. Rows that name a plugin's tests
run on the default build, where the plugin is compiled in. A release before 1.0.0 can run the script too: the rows that need 1.0.0 itself (16 and 22) are then `LATER`, never passed.

1. **Every feature of the queue is shipped or refused out loud**: `grep -c -e 'queue[d]' -e 'parke[d]' -e 'in progres[s]' docs/NORTH-STAR.md` prints 0 once 1.0.0 is tagged (1 before that, its own row), and every row of section 6 names its tag or its reason.
2. **The engine matches nvim**: the oracle part of `tests/test.sh` (`t_oracle_run`, `oracle_windows.py`, `oracle_regex.py`, `oracle_folds.py`) passes with every known divergence listed with a reason in `tests/oracles/divergences.tsv` (still 20 rows), and `python3 scripts/divergences.py --check docs/CORE-STATUS.md` exits 0.
3. **The whole suite is green from a clean clone, with no skipped coverage**: `./dev gate` ends with `prepush: ok`, and `bash scripts/check_skips.sh <log>` exits 0 (the nvim oracle, the pty and the LSP real-server parts all ran).
4. **Session restore, undo files, editorconfig and autocmds work together on Linux and macOS**: their tests (`tests/t_session.m31`, `tests/t_undofile.m31`, the `editorconfig` plugin's tests in `plugins/editorconfig/tests/` once it has moved, `tests/t_projconf.m31` for `.m3.toml`, the e2e scenarios `session_restore`, `undofile_persists`, `project_settings` and the autocmd corpus 117) run in the Test job on all three platforms and pass.
5. **The release builds everywhere**: `./dev ci-status <sha>` shows Test and Release `success` on linux x86-64, linux aarch64, macos-15 and musl, and the release assets include `SHA256SUMS` (`.github/workflows/release.yml`).
6. **Performance budgets are enforced**: `python3 bench/uxperf.py --m3d ./m3 --check-budgets` exits 0 against `bench/budgets.toml` with no waiver left except the ones marked `m31` (section 7), setting the p50 budget to 0.1 ms makes it exit 1, and the latest `.github/workflows/perf.yml` run is green.
7. **Tree-sitter works with no server, as a plugin**: highlights, text objects, indent, folds and incremental selection for the shipped grammars (24 languages, docs/TREE-SITTER.md section 9) pass `bash plugins/treesitter/tests/test.sh` (the `t_ts*.m31` units and the tree-sitter pty scenarios) and the goldens `ts_highlight_c`, `ts_fold_c` and `ts_fold_python`; the first frame is lexical (scenario `ts_fallback`); and `docs/GRAMMAR-LICENCES.md` has a permissive licence and a source commit for every vendored file. The plan's core list also had python, javascript, typescript and tsx: their scanners are in no grove release yet, so they are **not shipped**, and the owner decides whether 1.0.0 waits for them.
8. **The extension API is complete and documented**: every public function of `Ctx`, `Registry` and the toolkit (`ext/MED_ext.m31`, `ext/MED_ui.m31`, `ext/MED_util.m31`) has a row in `docs/EXTENSIONS.md`: `python3 scripts/check_docs.py --api` reports 0 undocumented functions (it fails otherwise), and the API version goes with m3's: 1.0.0 with the 1.x rule of docs/EXTENSIONS.md section 3 for m3 1.0.0, 0.x before.
9. **Every bundled plugin is on the toolkit**: every row of `docs/TOOLKIT-ADOPTION.md` reads `done`, and `bash tests/test_plugins.sh` plus the golden screens (`python3 tests/screen_pty.py ./m3`) pass.
10. **A plugin author can write, install, enable and disable a plugin**: `docs/PLUGIN-GUIDE.md` exists and its examples build in `tests/test_plugins.sh`; `GIT_ALLOW_PROTOCOL=file bash tests/test_pluginmgr.sh` prints `pluginmgr: ok` (an out-of-tree install, the lockfile, starters, a rebuild with a smoke test and an atomic swap, `:PluginRollback`, a toggle with no rebuild, a broken plugin that keeps the old binary, the SDK fetch, the default-bundle no-op); and `python3 tests/plugins_pty.py --only oot_install` installs a plugin through the manager, shows it in `:Plugins`, and `:PluginDisable NAME` / `:PluginEnable NAME` switch it.
11. **Every option acts or says it is stored only**: `python3 scripts/options_doc.py --check` exits 0, and `docs/OPTIONS.md` marks every option that changes nothing.
12. **Messages and help are uniform**: `python3 scripts/check_messages.py` exits 0 over every error and refusal (one format: E-code, message, hint), and `python3 scripts/gen_man.py --check` finds every ex command and option in `docs/m3.1` (`:help` opens the key list; it has no topics).
13. **No panic, hang or leftover process**: `python3 tests/e2e.py ./m3 --fuzz --minutes 60 --seed 1` ends `fuzz: 0 failures`, which includes that no process m3 started is left after a quit.
14. **The docs agree with each other and with the code**: `python3 scripts/check_docs.py` exits 0 and `python3 scripts/check_docs.py --self-test` catches every fixture of `tests/fixtures/check_docs/` (both run by `tests/test_core.sh`, which also checks that the checker fails `tests/fixtures/docs_bad`).
15. **A stability promise for 1.x**: `docs/STABILITY.md` names what does not change incompatibly within 1.x (the keymap file syntax, the state-directory layout and its version, the editorconfig and `.m3.toml` keys, the session format, the extension API, `plugins.toml` and `m3.lock`), and `bash scripts/check_1_0.sh` checks that the file exists and names each of them.
16. **Installed and reported**: `~/.local/bin/m3 --version` prints `m3 1.0.0 (api 1.0.0; plugins: ...)` with the full default bundle, and the CHANGELOG has a 1.0.0 section with migration notes for every breaking change since 0.32.1.
17. **The core is pure**: `bash scripts/check_moved.sh --all` exits 0 over every row of `tests/moves.tsv` (each moved feature: same golden on the default build, absent on `--no-plugins`, its removed core paths gone), and `ui/MED_lsp.m31`, `engine/MED_semtok.m31`, `engine/MED_snippet.m31`, `engine/MED_snipops.m31`, `engine/MED_surround.m31`, `engine/MED_autopair.m31`, `ui/MED_glide.m31`, `ui/MED_anim.m31`, `ui/MED_grep.m31`, `ui/MED_frecency.m31` and `ui/MED_sources.m31` do not exist.
18. **The bare core is a working nvim-like editor**: `bash tests/core_only.sh` passes on the `--no-plugins` build, the oracle runner passes on it (skipping only corpora with a `#plugins:` header), and CTRL-N/CTRL-P completion, the list with `:make`/`:grep`, folds and `:s` pass their presence probes in `tests/core_pty.py`.
19. **Same UX on the default build**: `python3 tests/screen_pty.py ./m3` passes every scenario of `tests/golden/screens.json`, including the pre-move goldens of 0.33.0, and every re-recorded line since 0.32.3 is listed in `tests/golden/allowed_diffs.txt`.
20. **The plugins cost no latency**: `./dev budgets` passes the plugin-cost budgets of `bench/budgets.toml` (`plugin-cost-startup`, `plugin-cost-key-p99`, `plugin-cost-rss`), and `./dev compare bench/baseline/0.32.3.json NEW` stays within 10 percent.
21. **The API carries big plugins**: `bash tests/test_plugins.sh` builds `tests/fixtures/plugins/{mock_collab,mock_ai,mock_dap,mock_remote}`, `python3 tests/plugins_pty.py --only mock_collab,mock_ai,mock_dap,mock_remote` passes, and `bash scripts/check_plugins.sh` exits 0 over `plugins/*` and the fixtures.
22. **No reference loops**: `App` (`ui/MED_app.m31`), `Editor` (`engine/MED_editor.m31`) and the plugin registry (`ext/MED_ext.m31`) do not hold each other in a circle, which reference counting never frees. It needs m31 phase 2, and the API is frozen as 1.0.0 only after it, because it may change what a plugin is handed. The check comes with the fix; until then `bash scripts/check_1_0.sh` cannot pass this row.

**Waived out loud** (blocked by m31; each is re-checked against the m31 release in use when 1.0.0 is cut, and lifted if that release has the missing piece):

| row of docs/CORE-STATUS.md | why it is waived | m31 request |
|---|---|---|
| Terminal restored on SIGTERM, SIGHUP, SIGINT, kill, a trap | the m31 runtime has no signal handler and no `on_trap` | docs/M31-ON-TRAP-REQUEST.md |
| `:w!` on a read-only file you own | the m31 stdlib `fs` has no `chmod` | `fs.chmod` (docs/CORE-STATUS.md section E) |
| `CTRL-Z` (suspend) | needs `SIGTSTP`/`SIGCONT` handling in the m31 runtime | the same signal request |
| Idle wake-ups (section 7) | they come from the m31 runtime (carriers) | docs/M31-REQUESTS.md m31-6 |

**Not a gate:** a full working day without nvim. It is what the dogfood protocol (section 9) aims at, and the owner says when it happened; 1.0.0 does not wait for it.

## 9. Dogfooding

The owner runs every release from 0.32.2 on: each is installed into `~/.local/opt/m3dit/vX.Y.Z` and `~/.local/bin/m3` points at it (old versions stay). Gaps and annoyances go
into docs/DOGFOOD.md as rows with a severity; a `blocker` row goes to the front of the queue and stays open until a release fixes it (the row then names the commit and the tag).
The protocol, the row format and the record of dogfood days are in docs/DOGFOOD.md.

## 10. How work lands

Before anything is pushed or handed back, `./dev gate` (`bash scripts/prepush.sh` from a clean clone of the commit) regenerates the generated files, runs lint and format and the
full `tests/test.sh`, and `scripts/check_skips.sh` reads its log. Work goes on top of `origin/master` and is fast-forwarded only; a pushed commit or tag is never rewritten. After a
push the three-platform CI must be green before a release is tagged (`./dev ci-status <sha> --watch`); a red release is fixed forward with the next patch version. The CHANGELOG
keeps a one-line migration note for every change a user would notice, and names every re-recorded golden screen. A feature moves out of the core by the recipe of
docs/CORE-AND-PLUGINS.md section 7.6: the API first, no copy left in the core, generated files regenerated in the same commit, a `tests/moves.tsv` row, and
`bash scripts/check_moved.sh NAME` green.
