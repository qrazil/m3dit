# North Star

Version 2, written 2026-12-15, current at m3 0.32.3 (version 1: 2026-11-07 to 2026-11-09). This is the plan of record: the one page that says where m3 is going, in what order, and what
"1.0" means. When another document disagrees with this one, this one wins and the other is the one to fix (`python3 scripts/check_docs.py` catches the known kinds of drift).
The details are in `docs/DAILY-DRIVER.md` (what a working day needs), `docs/CORE-AND-PLUGINS.md` (what is core and what is a plugin), `docs/DIVERGENCE-AUDIT.md` and
`docs/CORE-STATUS.md` (where m3 differs from vim and why), `docs/TREE-SITTER.md`, `docs/UX-PERF.md`, `docs/DOGFOOD.md` and `docs/KEYMAP.md`. `docs/ROADMAP.md` is the older
queue (0.7 to 0.15) and is kept for its decisions.

## 1. The goal

m3 is a new terminal editor, built on vim and nvim, that **replaces nvim as the owner's daily driver**. It is fast (start-up and per-key cost are budgets that fail a check, not
hopes: section 7), it has a batteries-included core with the extras as plugins, and it **diverges from nvim wherever that is better**: nvim and helix are sources of ideas, not
specifications, and m3 does not copy their mistakes or their unwanted features.

The owner's definition of 1.0, in his words: *"if we complete all in-built and create a great plugin system we can call it 1.0"*. Section 8 turns that into checks.

## 2. The laws in force

| law | in practice |
|---|---|
| Parity is a means, not a goal | the vi core (motions, operators, text objects, registers, marks, macros, ex basics) stays compatible and is checked against `nvim --headless` on about 42,000 cases; every deliberate difference is a row of `tests/oracles/divergences.tsv`, shown in docs/CORE-STATUS.md |
| Toggles and combined keys over paired keys | one key flips a state (`ghs` stages or unstages); `[`/`]` pairs stay as they are; the keymap audit applies this to the default maps |
| Hunks live under `gh*` | `ghs ghr ghS ghR ghd ghD ghb ghl`, `]h [h`, the objects `ih ah`; a Visual selection plus `ghs`/`ghr` acts on a range. The hunk operators that took a motion were removed in 0.31.0 (CHANGELOG); no `gS`/`gD` |
| One generic list instead of quickfix | `:l`, `:lnext`, `[l ]l`, `:ldo`, `:lfdo`; the finder's `<C-q>`, `:grep`, `:vimgrep`, `:make`, LSP references, tag matches and hunks all fill it; the `:c*` commands were removed in 0.27.0 and are refused with the `:l*` name to write instead |
| The system clipboard is the default register | `'clipboard'` is `unnamedplus`; no tool falls back to OSC 52, then the internal register; it never errors |
| which-key, surround and autopairs are core | on by default, each with an option to switch it off (`whichkey`, `surround`, `autopairs`) |
| Everything else is a plugin through the extension API | `plugins/NAME`, built in by default, removable with `--without NAME`, switched at run time with `:PluginDisable NAME` / `:PluginEnable NAME`; the API grows additively and a plugin may not touch the editor's internals |
| Refuse out loud | something m3 dropped answers with what to write instead (`E492: ... write ':lnext'`, `E518: ... (reason)`), in the manner of the command line's own refusals |
| Defaults stay overridable | a user keymap or `:set` line overrides any default key or option |
| No change to m31 from this plan | m3 works with the m31 release it pins; what m3 needs from m31 is written down (docs/PERF-ATTRIBUTION.md, docs/M31-ON-TRAP-REQUEST.md) and owned by the separate m31 C-parity plan |

## 3. Non-goals (unless the owner changes them)

A debugger (DAP) before 1.0; spell checking; remote files; a startup dashboard; a Vimscript or Lua interpreter (the extension language is m31); AI assistants inside the editor.
Full-screen programs in the terminal (editors, pagers, htop): the 0.32.3 screen model is still line oriented (a flood-proof rewrite, not an emulator), so they stay out of scope. Tree-sitter used to be on this list;
it is a requirement now (section 4).

## 4. Owner decisions for this plan (2026-12)

| # | question | answer |
|---|---|---|
| Q1 | Tree-sitter route for 0.34 and 0.35 | **grove** (pure m31, `qrazil/grove`): the core grammars embedded in the binary, the others loaded at run time from `~/.local/share/m3/grammars`. Gated by a spike with numeric gates (docs/TREE-SITTER.md section 7); only if grove misses a gate does m3 fall back to a C helper process (design B). Grammar and query files are vendored only after the per-file licence table (MIT, Apache-2.0 or MPL-2.0 only) is checked |
| Q2 | "static and dynamic" | performance: static analysis of the emitted C and dynamic profiling of the hot paths (docs/PERF-ATTRIBUTION.md); the static/dynamic grammar split of Q1 applies as well |
| Q3 | m31 "on par with C" | **not in this plan.** A separate m31 C-parity plan owns every compiler and runtime change. This plan measures m3's hot paths and records the m31-side findings for it; m3-side fixes are ours (0.33.0) |
| Q4 | what 1.0 requires | every built-in feature of the queue (section 6) done and tested, plus a great plugin system: a complete, documented extension API, every bundled plugin on the toolkit, a plugin author guide with examples, and plugin install, enable and disable that work. The perf budgets stay enforced. Items blocked by m31 are waived out loud (section 8). The day without nvim is **not** a gate: it is the dogfood protocol's goal (section 9) |

**Tree-sitter decision slot.** Spike done 2026-12-17 (docs/TREE-SITTER.md section 8): gate A passed (key to first byte p99 2.42 ms on a 10k-line C file, reparse 0.22 ms,
both off the key path), gate B failed (grove parses that file in 146 to 166 ms against 50 ms; the first tree-sitter frame comes about 150 ms after the lexical one), gate C
passed for the core six only. By the rule above the route for 0.34.0 is **design B**: the `m3-ts` helper process (tree-sitter runtime and grammars in C, over pipes). Core static
set: c, lua, json, python, javascript, typescript, tsx; run-time set: every other grammar, added by `:TSInstall`, which rebuilds the helper from pinned sources (no `.so`, no `dlopen`, as
for plugins); fallback: the lexical `syntax` library. grove stays behind the same `MED_ts` seam for a later switch. Licences: docs/GRAMMAR-LICENCES.md (133 files, all MIT or Apache-2.0).

## 5. Distance to the goal

| need | state |
|---|---|
| Vi core, ex, registers, macros, folds, undo files | done (oracle-checked) |
| Fuzzy finder, live grep, pickers with preview | done |
| Generic list (`:l`, `]l`, `:ldo`, `:lfdo`), `:grep`, `:vimgrep`, `:make` | done (0.20.0 and 0.25.0); `'errorformat'` is not read (the parser knows `file:line:col: text`, `file:line: text` and `file(line,col): text`) |
| File tree | done (plugin `explorer`, 0.24.0); miller columns on `<Space>E` come in 0.38.0 |
| Git: gutter, `:Git` log/show/diff/blame, hunk stage/reset/diff/blame/list | done (plugin `git`, 0.21 to 0.31; the `gh*` chords); `ghD` becomes a two-window diff with `:diffthis` in 0.39.0 |
| LSP: diagnostics, hover, definition, references, rename, code action, format, completion, signature, inlay hints, semantic tokens | done (core) |
| LSP navigation (document and workspace symbols, type definition, implementation, call hierarchy) and the `:LspInstall` server installer | 0.33.0; the installer is a requirement |
| Virtual text API (one decorator for diagnostics, blame and plugins) | 0.37.0 |
| Terminal | done (plugin `terminal`): the buffer terminal (0.29.0, API 0.8.0), the float, the splits, one floating shell per project and the flood-proof screen model (0.32.3, API 0.10.0; `bench/termbench.py --check`). Line oriented: full-screen programs are out of scope |
| Plugin toolkit (floats, popup, prompt, select, layout, timing helpers) | done (0.32.0, API 0.9.0); no bundled plugin is ported yet (docs/TOOLKIT-ADOPTION.md): 0.41.0 |
| Plugins reading and editing a buffer other than the active one | not possible yet (no buffer handle in the API): comes with the `ui/MED_app.m31` split before 0.33.0 |
| Surround, autopairs, comment, which-key, harpoon, jump, move, guides, TODO, notifications, statusline, bufferline, session | done |
| Clipboard, mouse, bracketed paste, OSC 52 | done (0.28.x) |
| Themes, transparency, truecolor fallbacks | done |
| Two-window diff (`:diffthis`) | 0.39.0 |
| Text-object registry (user text objects through the API) | 0.35.0 |
| Project search and replace | partly done (`:ldo`, `:lfdo`, `:bufdo` on the list); `:grep`/`:vimgrep` into the list with a reviewable project-wide replace: 0.36.0 |
| The keymap audit (merged duplicate keys, toggles) | done (0.30.0, docs/KEYMAP-AUDIT.md) |
| The owner's own nvim keymap and plugin list | derived from `~/.config/nvim` into docs/NVIM-GAP.md with one owner review; the accepted rows ship in 0.40.x |
| Tree-sitter: highlights, structural text objects, indent, folds, injections, incremental selection, with no server | **required before 1.0**: spike done, route design B (helper process, section 4), then 0.34.0 and 0.35.0 |
| Enforced perf budgets | done (0.32.2, tools fixed on master after it): `bench/budgets.toml`, `bench/uxperf.py --check-budgets`, `bench/compare.py` (spread-aware baselines), `perf.yml` (also on a push that changes `bench/`); four budgets waived until M8 with their baselines (one-cell bytes, held-`j` bytes, idle wake-ups, start-up under memory pressure) |
| Debugger, spell, remote files, dashboard | not planned (section 3) |

## 6. The queue: 0.32.2 to 1.0.0

An order, not dates. The state column holds the waiting word used below, `in progress`, `shipped vX.Y.Z` (the tag) or `refused: reason`, and nothing else
(`scripts/check_docs.py` enforces it). When a release is tagged its row changes in the same
commit as the CHANGELOG heading. Gaps the owner hits while dogfooding (docs/DOGFOOD.md) go to the front of the queue.

| version | content | state |
|---|---|---|
| 0.32.0 | the plugin toolkit (floats, popup, prompt, select, layout, timing helpers), extension API 0.9.0 (untagged: its CI was red, 0.32.1 is the tag) | shipped v0.32.1 |
| 0.32.1 | the tests read the API version; the CI of 0.32.0 is green again | shipped v0.32.1 |
| 0.32.2 | m31 v0.15.0 everywhere (CI, release, local SDK); perf budgets in `bench/budgets.toml` enforced by `bench/uxperf.py --check-budgets`; `perf.yml` (scheduled, ratios against nvim); the dev loop (`./dev`, `TOOLS.md`, `scripts/check_skips.sh`, `scripts/check_docs.py`) | shipped v0.32.2 |
| 0.32.3 | the 0.32 terminal: float and split terminals, per-project sessions, the VT rewrite, smooth under a flood (`yes \| head -c 50M`), re-applied from `archive/term32-wip` | shipped v0.32.3 |
| (no release) | `ui/MED_app.m31` split into files of at most 2500 lines, and a buffer handle in the extension API (plugins read and edit non-active buffers); m3-side perf fixes from docs/PERF-ATTRIBUTION.md | queued |
| 0.33.0 | LSP navigation (`gri grt gO`, document and workspace symbols, type definition, implementation, call hierarchy, all into the generic list) and `:LspInstall` (user-local servers), re-implemented on the split app (reference: `archive/lsp33`) | queued |
| 0.34.0 | tree-sitter core in the `m3-ts` helper (design B): core grammars linked in, others loaded at run time, incremental re-parse, highlights with injections and the lexical `syntax` fallback, `treesitter_maxfile` and `treesitter_maxline` | queued |
| 0.35.0 | tree-sitter text objects, indent, folds and incremental selection, through one text-object registry (sources in order: tree-sitter, LSP ranges, lexical, user-defined) | queued |
| 0.36.0 | project search and replace: `:grep`/`:vimgrep` into the generic list, a reviewable project-wide replace applied through the buffer handle with undo per buffer | queued |
| 0.37.0 | virtual text API: inline and end-of-line text for diagnostics, inlay hints, git blame and plugins | queued |
| 0.38.0 | miller columns on `<Space>E` (on the toolkit; ideas from nox `files` and mini.files) | queued |
| 0.39.0 | `:diffthis`, `:diffoff`, `:diffupdate`, `]c`/`[c`, `do`/`dp`, matched against nvim; `ghD` moves onto it | queued |
| 0.40.x | the accepted rows of docs/NVIM-GAP.md (the owner's nvim keymap and plugins), and every open blocker of docs/DOGFOOD.md | queued |
| 0.41.0 | polish and consistency: one message format (E-code, message, hint), every option acts or is listed stored-only, every bundled plugin on the toolkit, `:help` topics and the `m3.1` man page | queued |
| 1.0.0-rc1 | hardening (1 h pty fuzz, no leftover child process, atomic write, NO_COLOR), the plugin system finished (API reference complete, `docs/PLUGIN-GUIDE.md` with examples that build, install of an out-of-tree plugin), `docs/STABILITY.md`, `scripts/check_1_0.sh` | queued |
| 1.0.0 | the rc after the owner's dogfood days, with its blockers fixed | queued |

## 7. Performance targets

Measured with `bench/uxperf.py` (latency and frame quality in a pty) and `bench/bench.py` (m3 against nvim and hx) on a quiet machine; method and history in docs/UX-PERF.md, the
attribution of where the time goes in docs/PERF-ATTRIBUTION.md. From 0.32.2 the limits live in `bench/budgets.toml` and `python3 bench/uxperf.py --m3d ./m3 --check-budgets` fails
when one is missed; a budget that is not met yet is listed there with its baseline number and the release that has to meet it, never silently.

| what | target | enforced by |
|---|---|---|
| key to first byte, single-cell actions (`l`, `w`, a typed character, `j`), 80x24 | p50 under 5 ms, p99 under 8 ms | `bench/uxperf.py --check-budgets` (0.32.2) |
| bytes written for a one-cell change | under 150 B | same (waived until M8: a typed character writes 187 B in 0.32.1 and 0.32.2) |
| a scroll of one line (held `j`, 80x24) | under 200 B a frame (0.8.0 wrote 176) | same (waived until M8: 1641 B in 0.32.1 and 0.32.2, docs/PERF-ATTRIBUTION.md fix m3-7) |
| start to first frame, 1k-line file | under 60 ms | `bench/bench.py`, same budgets file (ROADMAP item 29; waived until M8: 16 to 28 ms with free memory, 50 to 70 ms under memory pressure, the m31 runtime's 4 MiB table, m31-5) |
| resident memory, 100k-line file plus 1000 edits | under 120 MB | same |
| idle | under 30 wake-ups per second, no byte written | `bench/budgets.toml` (waived: about 910 a second, all from the m31 runtime's carriers, m31-6) |
| terminal under a flood (`yes \| head -c 50M`) | input-to-echo p99 under 16 ms, no frame gap over 50 ms | `bench/termbench.py --check` (0.32.3) |
| tree-sitter on the key path (10k-line C file) | key-to-first-byte p99 under 8 ms with tree-sitter on; incremental re-parse under 2 ms or off the key path | the spike's gate A, then `bench/budgets.toml` (0.34.0) |
| tree-sitter cold start | first highlighted frame under 60 ms on 1k lines; full parse of 10k-line C under 50 ms; embedded core grammars add at most 15 MB | gates B and C, then `bench/budgets.toml` |
| no regression between releases | p50s, frame bytes and bench numbers of the best of several candidate runs within 10 percent of the worst of the last baseline's runs (`bench/baseline/*.json`); p99s reported | `bench/compare.py` (0.32.2; spread-aware on master after it) |
| against nvim on CI runners | ratios only (absolute numbers are noise there) | `.github/workflows/perf.yml` (0.32.2) |

**m31 against C.** The question "where is the extra latency; is it Result and Option?" is answered with numbers in docs/PERF-ATTRIBUTION.md (static: the emitted C; dynamic:
profiles and allocation counts per hot path; m31 against C on the benchmark workloads). The parity target (median CPU within 1.5x of C, exceptions bounds and overflow traps
and reference counting) belongs to the separate m31 C-parity plan, not to this one; m3 picks up each m31 release that plan ships and re-runs the budgets.

## 8. The 1.0 bar

1.0.0 is tagged when every row below holds. Each names the command or CI job that proves it; `bash scripts/check_1_0.sh` (1.0.0-rc1) runs the local ones in this order on a clean
clone of the release commit. A row is never dropped to make the bar pass: it is waived out loud in the table under the list, with its reason.

1. **Every built-in feature of the queue is shipped or refused out loud**: `grep -c -e 'queue[d]' -e 'parke[d]' docs/NORTH-STAR.md` prints 0, and every row of section 6 names its tag or its reason.
2. **The engine matches nvim**: the oracle part of `tests/test.sh` (`t_oracle_run`, `oracle_windows.py`, `oracle_regex.py`, `oracle_folds.py`) passes with every known divergence listed with a reason in `tests/oracles/divergences.tsv`, and `python3 scripts/divergences.py --check docs/CORE-STATUS.md` exits 0.
3. **The whole suite is green from a clean clone, with no skipped coverage**: `./dev gate` ends with `prepush: ok`, and `bash scripts/check_skips.sh <log>` exits 0 (the nvim oracle, the pty and the LSP real-server parts all ran).
4. **Session restore, undo files, editorconfig and autocmds work together on Linux and macOS**: their tests (`tests/t_session.m31`, `tests/t_undofile.m31`, `tests/t_projconf.m31`, the e2e scenarios `session_restore`, `undofile_persists`, `project_settings` and the autocmd corpus 117) run in the Test job on all three platforms and pass.
5. **The release builds everywhere**: `./dev ci-status <sha>` shows Test and Release `success` on linux x86-64, linux aarch64, macos-15 and musl, and the release assets include `SHA256SUMS` (`.github/workflows/release.yml`).
6. **Performance budgets are enforced**: `python3 bench/uxperf.py --m3d ./m3 --check-budgets` exits 0 against `bench/budgets.toml` with no waiver left (section 7), setting the p50 budget to 0.1 ms makes it exit 1, and the latest `.github/workflows/perf.yml` run is green.
7. **Tree-sitter works with no server**: highlights, text objects, indent and folds for the core grammars pass their tests (`tests/t_ts*.m31` and the tree-sitter pty scenarios in `tests/core_pty.py`), and `docs/GRAMMAR-LICENCES.md` has a permissive licence and a source commit for every vendored file.
8. **The extension API is complete and documented**: every public function of `Ctx`, `Registry` and the toolkit (`ext/*.m31`) has a row in `docs/EXTENSIONS.md` (`python3 scripts/check_docs.py --api`, added with 1.0.0-rc1), and the API is 1.0.0 with the version rule of docs/EXTENSIONS.md.
9. **Every bundled plugin is on the toolkit**: every row of `docs/TOOLKIT-ADOPTION.md` reads `done`, and `bash tests/test_plugins.sh` plus the golden screens (`python3 tests/screen_pty.py ./m3`) pass.
10. **A plugin author can write, install, enable and disable a plugin**: `docs/PLUGIN-GUIDE.md` exists and its examples build in `tests/test_plugins.sh`; an out-of-tree plugin installs with one documented command and `:PluginDisable NAME` / `:PluginEnable NAME` switch it (a scenario in `tests/plugins_pty.py`).
11. **Every option acts or says it is stored only**: `python3 scripts/options_doc.py --check` exits 0, and `docs/OPTIONS.md` marks every option that changes nothing.
12. **Messages and help are uniform**: `python3 scripts/check_messages.py` exits 0 over every error and refusal (one format: E-code, message, hint), and `bash tests/test_entry_cli.sh` finds every ex command and option in `:help` and `docs/m3.1`.
13. **No panic, hang or leftover process**: `python3 tests/e2e.py --fuzz --minutes 60 --seed 1` ends `fuzz: 0 failures`, and after each quit `pgrep -P <m3 pid>` is empty (with LSP and terminal open).
14. **The docs agree with each other and with the code**: `python3 scripts/check_docs.py` exits 0 (run by `tests/test_core.sh`, which also checks that it fails `tests/fixtures/docs_bad`).
15. **A stability promise for 1.x**: `docs/STABILITY.md` names what does not change incompatibly within 1.x (the keymap file syntax, the state-directory layout and its version, the editorconfig and `.m3.toml` keys, the session format, the extension API), and `bash scripts/check_1_0.sh` checks that the file exists and names each of them.
16. **Installed and reported**: `~/.local/bin/m3 --version` prints `m3 1.0.0`, and the CHANGELOG has a 1.0.0 section with migration notes for every breaking change since 0.32.1.

**Waived out loud** (blocked by m31; each is re-checked against the m31 release in use when 1.0.0-rc1 is cut, and lifted if that release has the missing piece):

| row of docs/CORE-STATUS.md | why it is waived | m31 request |
|---|---|---|
| Terminal restored on SIGTERM, SIGHUP, SIGINT, kill, a trap | the m31 runtime has no signal handler and no `on_trap` | docs/M31-ON-TRAP-REQUEST.md |
| `:w!` on a read-only file you own | the m31 stdlib `fs` has no `chmod` | `fs.chmod` (docs/CORE-STATUS.md section E) |
| `CTRL-Z` (suspend) | needs `SIGTSTP`/`SIGCONT` handling in the m31 runtime | the same signal request |

**Not a gate:** a full working day without nvim. It is what the dogfood protocol (section 9) aims at, and the owner says when it happened; 1.0.0 does not wait for it.

## 9. Dogfooding

The owner runs every release from 0.32.2 on: each is installed into `~/.local/opt/m3dit/vX.Y.Z` and `~/.local/bin/m3` points at it (old versions stay). Gaps and annoyances go
into docs/DOGFOOD.md as rows with a severity; a `blocker` row goes to the front of the queue and stays open until a release fixes it (the row then names the commit and the tag).
The protocol, the row format and the record of dogfood days are in docs/DOGFOOD.md.

## 10. How work lands

Before anything is pushed or handed back, `./dev gate` (`bash scripts/prepush.sh` from a clean clone of the commit) regenerates the generated files, runs lint and format and the
full `tests/test.sh`, and `scripts/check_skips.sh` reads its log. Work goes on top of `origin/master` and is fast-forwarded only; a pushed commit or tag is never rewritten. After a
push the three-platform CI must be green before a release is tagged (`./dev ci-status <sha> --watch`); a red release is fixed forward with the next patch version. The CHANGELOG
keeps a one-line migration note for every change a user would notice.
