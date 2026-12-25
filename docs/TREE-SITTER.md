# Tree-sitter in m3: the feasibility spike

Status: **route decided 2026-12-21 (section 9): tree-sitter is the bundled plugin `treesitter` on grove, compiled into the one binary, parsing in a background job off the key path, the first frame lexical; no `m3-ts` helper executable (owner's answer Q2 = B). Shipped in 1.0.0-rc1 with 24 languages built in (section 9, "Core grammars").** The spike of 2026-12-17 (section 8) is the record of the numbers; its design-B decision was superseded by section 9. The licence table is in docs/GRAMMAR-LICENCES.md. Sections 1 to 6 were written 2026-11-09 at m3 0.32 and are kept as the record of
the options; section 7 (2026-12-15) holds the owner's answer and the gates the spike must pass. Written 2026-11-09 at m3 0.32. The owner's decision: tree-sitter is a must before 1.0 (Helix, Zed and nvim all depend on it); structural
text objects, indent, folds and injections have to work with no language server. This replaces the earlier "declined" in ROADMAP, DAILY-DRIVER and NORTH-STAR. The questions at the end are for the
owner; grammar vendoring starts only after they are answered.

## 1. Can an m31 program use the tree-sitter C runtime? (what the m31 sources say)

Read: `m31-wt/asmffi/docs/ffi-decision.md` and `stdlib-seam.md`, the release's `NOTES.txt` and `runtime/`, and m3's own `scripts/build.sh`.

* **Linking extra C is not the obstacle.** `m31c` only emits C (`-emit-c FILE --out FILE.c`); the C compiler is invoked by the project's own script. m3's `scripts/build.sh` and `tests/test.sh` already name the runtime sources
  on the `cc` line (`rt.c`, `scheduler.c`, the reactor, the context switch). Adding `lib.c` of tree-sitter (one translation unit, `lib/src/lib.c`), a glue file and the `parser.c` / `scanner.c` of the grammars is a change to that line.
  m3 controls it; no compiler support is needed for this half.
* **Calling C from m31 is the obstacle.** The only way out of the language is `prim "c"` (decided 2026-10-21): a bodiless declaration that the compiler turns into a checked call of a runtime function `rt_k_NAME`. Its limits:
  allowed only in modules that come from the standard library's `lib/` ("library code only", refused anywhere else, including dependency modules such as `tui` or `syntax`); the callee must be named `__k_...` and lives in the
  m31 runtime; arguments are integers (at most six) and byte or integer-array spans with a declared range; the result is an integer or void; **no pointers, no structs by value, no callbacks, no strings.**
  Tree-sitter's API is pointers (`TSParser *`, `TSTree *`) and a 24-byte struct passed by value (`TSNode`), so a direct binding is impossible; a C glue that keeps the objects in tables and speaks integers and byte buffers fits the limits.
* **So there are two ways in** (section 2): ask m31 to relax `prim "c"`, or do not call C from m31 at all.

## 2. Two designs

| | A. in process: glue plus `prim "c"` | B. a helper process: `m3-ts`, talked to over pipes |
|---|---|---|
| what | a C glue (`native/ts_glue.c`) holds parsers, trees, queries and node cursors in tables; m31 calls it through `prim "c"` with integer handles and byte buffers (sources in, packed spans out) | a small C program linked with the tree-sitter runtime and the grammars; m3 starts one per editor, sends edits and queries as length-prefixed binary messages, reads spans back, exactly as it already does for language servers |
| needs from m31 | **a compiler change**: `prim "c"` outside `lib/` (see the request below), or the binding living in m31's own `lib/` | **nothing** |
| parse on the key path | a parse is a blocking C call; it must run in a spawned task (a blocking-wrapped FFI call lets other tasks run, `docs/concurrency-decision.md`), and the result is copied or shared | never: the helper parses while the editor draws; results arrive as messages, stale spans are drawn until the new ones come, shifted by the edit |
| crash isolation | a bug or a hostile file in a grammar scanner takes the editor down | the helper dies, the editor keeps working (lexical fallback), the helper is restarted |
| memory, start-up | one binary; grammars linked in, which costs binary size and link time | two binaries (the release carries both); the helper starts lazily on the first file of a language |
| cost per edit | a call | one small message (the changed range and text) and the reply: well below a frame; to be measured |
| incremental parse | `ts_tree_edit` + `ts_parser_parse` with the old tree, natively | the same, inside the helper |
| tests | oracle against nvim's tree-sitter dumps (the `syntax` library has this harness: `syntax/docs/ORACLE.md`) | the same, plus a protocol test that needs no editor |

**Proposal (2026-11, superseded by section 7): B first.** It needs nothing from m31, keeps parsing off the key path by construction, and survives a bad grammar. A stays possible later behind the same m3-side interface (`MED_ts` with `parse`, `edit`,
`highlights`, `objects`, `folds`, `indent`): the editor code does not know which one it talks to. If the owner prefers A, the request to m31 is below.

**Request to m31 (only for A).** (1) Allow `prim "c"` in a project's own and dependency modules, behind an explicit opt-in in the project file (e.g. a `native` line in `deps` naming the C files and include paths, which the
build script passes to `cc`), keeping every span and range check. (2) Let the callee prefix be the project's (`m31x_...`) so that m3 can supply `ts_glue.c` itself instead of living in m31's runtime. (3) Optional: a way to return
more than an integer (today a result is one `int`; the glue writes into an `out bytes` span, which is enough). (4) A statement on whether a blocking-wrapped `prim "c"` call runs on another OS thread (parallel with the editor loop) or
only yields the green thread.

## 3. The pieces, and what each must do

| piece | notes |
|---|---|
| runtime and parse | tree-sitter `lib/` (MIT), one translation unit; a parser per buffer with its language; the source is fed as the editor's lines joined, re-sent only on open; an edit sends `(start byte, old end, new end, new text)` and the helper does `ts_tree_edit` and an incremental re-parse |
| highlights | the language's `highlights.scm`, run over the viewport only (`ts_query_cursor_set_byte_range`); the captures map onto the `syntax` library's classes through `SYN_class.from_capture` (the mapping the oracle already uses); the spans replace the lexical ones for that buffer, and **injections** (markdown fences, html script and style, `markdown_inline`) come from `injections.scm` |
| text objects | `textobjects.scm` captures (`@function.outer`, `@function.inner`, `@class.*`, `@parameter.*`, `@block.*`, `@comment.*`, `@conditional.*`, `@loop.*`, `@call.*`) feeding the registry of 0.35; keys `af if ac ic aa ia` and `]f [f` between functions |
| indent | `indents.scm` for `=` and `o` / `O` / Enter where the lexical indent is wrong; falls back to the engine's rules |
| folds | `folds.scm` for `foldmethod=syntax`-like folds, computed lazily for the visible region and cached per tree |
| incremental selection | expand and shrink along the node chain (`ts_node_parent`), the Helix `Alt-o` / `Alt-i` idea, on keys the keymap audit assigns |
| large files | a size or long-line threshold (an option, `treesitter_maxfile`, in bytes) above which the buffer keeps the lexical `syntax` highlighter and no tree is built; parse budget enforced by the helper (a timeout per parse, `ts_parser_set_timeout_micros` / the progress callback), so one pathological file cannot stall anything |
| build option | the helper is optional: `--without treesitter` builds no helper and every buffer is lexical; at run time `:set notreesitter` |
| registry order | tree-sitter, then LSP ranges (`documentSymbol`, `foldingRange`, `selectionRange`), then the lexical fallback (`syntax` library, brackets, indent rules), then user-defined objects |

Budgets go in docs/UX-PERF.md when the helper exists: key-to-frame must not move (the parse is off the key path); a re-parse after a one-character edit; the first parse of a 1 MB file; the helper's resident size.
None of these has been measured; there is nothing to measure until the prototype exists.

## 4. Grammars

The first set (the owner's list): c, cpp, rust, go, python, javascript, typescript, tsx, java, kotlin, lua, bash, json, yaml, toml, html, css, markdown, markdown_inline, sql, dockerfile, make, diff. m31 itself has no
tree-sitter grammar (the language is new); it stays on the `syntax` library unless one is written.

Revisions to start from are those of the nvim-treesitter checkout on the owner's machine (`lockfile.json`, nvim-treesitter commit `cf12346a`, 2026-03-23), and compiled sizes of the same parsers there give the order of magnitude:

| language | revision | | language | revision |
|---|---|---|---|---|
| c | `2a265d69` | | json | `46aa487b` |
| cpp | `e5cea0ec` | | yaml | `18059174` |
| rust | `e86119bd` | | toml | `64b56832` |
| go | `5e73f476` | | html | `cbb91a0f` |
| python | `710796b8` | | css | `6e327db4` |
| javascript | `6fbef405` | | markdown, markdown_inline | `41328523` |
| typescript, tsx | `75b3874e` | | sql | `b9d10958` |
| java | `a7db5227` | | dockerfile | `971acdd9` |
| kotlin | `c4ddea35` | | make | `a4b91874` |
| lua | `db16e765` | | diff | `e42b8def` |
| bash | `0c46d792` | | | |

Compiled shared objects there: cpp 3.5 MB, sql 2.1, tsx 1.5, typescript 1.4, bash 1.4, rust 1.1, c 0.6, python 0.5, java 0.4; all 40 parsers installed there come to 18 MB. A static link of the 23 above is on the order of 12 to 15 MB of
machine code and several tens of MB of generated C (`parser.c` of C++ and TypeScript are several MB each); a clean build of them is minutes, so they are compiled once into a library, not on every m3 build.

**Licences.** The tree-sitter runtime is MIT. nvim-treesitter (its queries) is Apache-2.0 (checked: its `LICENSE` is the Apache 2.0 text); Helix's queries are MPL-2.0 (from memory, **to verify**: file-level copyleft, a vendored
Helix query file stays under MPL-2.0 with its notice). The grammars are separate repositories; every one on the list is expected to be MIT, but **that has not been checked from the sources and must be before anything is vendored**
(a script that reads the `LICENSE` of each pinned revision and fails on anything but a permissive licence belongs in the vendoring step). Queries are taken from nvim-treesitter where its licence allows, with the attribution and the
change notice Apache-2.0 asks for; `injections.scm` and `textobjects.scm` follow the same rule (textobjects come from the separate `nvim-treesitter-textobjects`, to be checked as well).

**Where they live (proposal).** A separate pinned repository, `qrazil/m3-grammars`: for each grammar the generated `src/parser.c`, `scanner.c` / `scanner.cc`, the `grammar.json` licence file and the query files, at the
pinned revision, plus a manifest (`grammars.lock`: name, upstream URL, revision, licence, query provenance) and the script that checks licences and rebuilds. m3's `deps` pins one commit of it, as it does tui and syntax; CI builds the
helper (design B) or the C archive (design A) from it. A vendored directory inside m3 would put tens of MB of generated C in every clone; a separate repository keeps m3 small and lets the grammars move on their own.

## 5. Milestones

| version | content |
|---|---|
Re-planned 2026-12-21 (docs/NORTH-STAR.md section 6); the rows of 2026-12-15 put a helper process in 0.34 and 0.35, which section 9 replaced.

| version | content |
|---|---|
| 1.0.0-rc1 | API 0.12: the operator and text-object registries the plugin's text objects use (C7) |
| 1.0.0-rc1 | API 0.13: highlight namespaces, fold and indent providers (C10) |
| 1.0.0-rc1 | API 0.14: background jobs and service slots (C14) |
| 1.0.0-rc1 | the `treesitter` plugin (C18): grove behind the `MED_ts` seam, the core grammars, parse and incremental re-parse in a background job, highlights with injections, text objects, indent, folds and incremental selection, the lexical first frame and fallback, `treesitter_maxfile` / `treesitter_maxline`, `:TSInstall`, `:TSUpdate`, `:TSInfo`; budgets in `bench/budgets.toml` |

## 6. Questions for the owner (answered 2026-12: section 7)

1. **A or B?** The helper process (no m31 change, parsing off the key path, crash isolation) or the in-process glue (one binary, needs the `prim "c"` change from m31)? The proposal is B.
2. **Static or on demand?** Link the first 23 grammars into the helper (a bigger release, nothing to install), or ship the helper small and fetch compiled grammars on first use like `:LspInstall` (nvim-treesitter's way; needs a download and a place for them)? Mixed is possible: a core handful static (c, python, lua, json, markdown, bash), the rest on demand.
3. **The language list.** Is the list of 23 right? Anything to add (m31 has no grammar; a project-specific language)?
4. **The grammar repository.** A separate pinned repo `qrazil/m3-grammars` as proposed, or a vendored directory in m3?
5. **Query policy.** May the queries be taken from nvim-treesitter (Apache-2.0, with attribution) and Helix (MPL-2.0 stays on those files), or should m3 write its own where the licence is awkward?
6. **Size budget.** How much larger may a release get (the estimate for the 23 static is 12 to 15 MB of code)?
7. **Does tree-sitter replace the `syntax` library for highlighting** wherever a grammar exists (the library stays for the large-file fallback and for languages without a grammar), or only add text objects, folds and indent while the lexical highlighter keeps colouring?
8. **Platforms.** Linux x86-64, Linux aarch64 and macOS, as now; the helper adds a C compiler to what CI already has. Is anything else required?

## 7. Decision (2026-12-15)

**The owner's answer.** Neither A nor B as the first route: **grove** (`qrazil/grove`, a tree-sitter runtime written in m31, local tag v0.8.0). It needs no change to m31 and no C
in the editor's build, which removes the `prim "c"` obstacle of section 1. The core grammars are embedded in the binary; the others are loaded at run time from
`~/.local/share/m3/grammars` (the "mixed" answer to question 2). The route is **gated by a spike**: if grove misses gate A or B, m3 falls back to design B (the helper process) and the
0.34.0 file list changes with it. m31 itself is not changed by this plan (NORTH-STAR section 4, Q3).

**Gates for the spike** (a local branch wiring grove into the `MED_ts` seam; numbers measured with `bench/uxperf.py` and `bench/bench.py`, median of the stated runs):

| gate | what | limit |
|---|---|---|
| A, key path | typing on a 10k-line C file with tree-sitter on (30 runs) | key-to-first-byte p99 under 8 ms; incremental re-parse after a key under 2 ms, or time-sliced off the key path |
| B, cold | first highlighted frame on a 1k-line file with the embedded core tables (5 runs); full parse of a 10k-line C file | under 60 ms; under 50 ms |
| C, size | binary with the embedded core set against without | at most 15 MB larger |

**Licences before vendoring.** Grammar and query files are vendored, and grove is tagged and pinned, only after `docs/GRAMMAR-LICENCES.md` lists a licence and a source URL and commit
for every file, and every licence is MIT, Apache-2.0 or MPL-2.0. The default core set to check first: c, lua, json, python, javascript, typescript, plus the owner's languages from
`~/.config/nvim`.

**Spike result (2026-12-17):** gate A passed, gate B failed (full parse of 10k-line C 146 to 166 ms against 50; the first tree-sitter frame
about 150 ms after the lexical one against 60 ms), gate C passed for the core six only. By the rule above that meant design B (section 8); the owner
answered differently on 2026-12-21 (section 9: grove compiled in, off the key path). Numbers: section 8.

The remaining questions of section 6 (the language list, query policy, size budget, whether tree-sitter replaces the `syntax` highlighter where a grammar exists, platforms) are
answered by the spike's report, with the defaults: the list of section 4 trimmed to what grove builds, queries under the licence rule above, gate C as the size budget, tree-sitter
highlights replace the lexical ones where a grammar exists (the `syntax` library stays for large files and languages without one), and the current three platforms plus musl.

## 8. Spike result and decision (2026-12-17, milestone M5)

The spike is the local branch `ns2/ts-spike` (commit `fd0d85a`, never pushed): grove `2a21650` (v0.8.0 plus its MIT
licence) as a dependency, `engine/MED_ts.m31` (the seam, from `archive/ks30`), `engine/MED_ts_grove.m31` (grove behind
it), `ui/MED_tsview.m31` (parse every buffer of an embedded language when `M3_TREESITTER=1`, paint capture classes over
the lexical ones), and the tools `bench/ts_spike.sh`, `bench/ts_tables.m31`, `bench/c_fixture.py`, `uxperf --only ts`
and `bench.py --treesitter`. Grammars at the pinned revisions of docs/GRAMMAR-LICENCES.md, queries from nvim-treesitter
`cf12346a`. m31 v0.15.0, `cc -O2`, one core, every run under `heavy`; the host was shared with other agents' jobs, so
the numbers are ranges of several runs, not budgets of record. Raw logs: `tmp/build-M5/` of the m3d1tor checkout
(flushable).

### Gates

| gate | limit | measured | verdict |
|---|---|---|---|
| A: key to first byte, typing on a 10k-line C file, tree-sitter on (30 runs, 200x60) | p99 < 8 ms | p50 1.43 ms, p99 2.42 ms (same run, tree-sitter off: 1.26 / 2.01) | **pass** |
| A: incremental reparse after a key | < 2 ms or off the key path | edit to new tree p50 0.22 ms, p99 0.34 ms; done in a tick at least 2 ms after the key | **pass** |
| B: full parse of a 10k-line C file (254 KB, `bench/c_fixture.py`) | < 50 ms | grove 146 to 166 ms (3 runs, 2 ms slices back to back); for scale, tree-sitter's C runtime in nvim 0.11.5 on the same file and host: 70 ms | **fail** (also missed by tree-sitter itself) |
| B: first highlighted frame, 1k-line C file, embedded tables (5 runs) | < 60 ms | the lexical frame comes as before; the tree-sitter frame follows it by 143 to 224 ms (p50 153): table load about 100 ms, parse 15 ms, the rest slices and the frame | **fail** |
| C: binary growth for the embedded set | <= 15 MB | measured with 7 grammars (c, lua, json, java, groovy, query, vimdoc): 4 994 344 -> 13 665 632 bytes, +8.67 MB (stripped +8.60 MB); the growth equals the embedded table and grammar text. Default core six (c, lua, json, python, javascript, typescript): 13.3 MB of text, about +13.5 MB; all 15 proposed grammars: 26.8 MB | pass for the core six (estimated), fail for the whole list |

Where the time goes (headless, `bench/ts_spike.sh headless`, pinned C grammar):

| step | time |
|---|---|
| LR table build at run time (no cache): c / python / javascript / typescript / tsx / cpp / rust / java | 4.3 / 2.1 / 4.6 / 34.3 / 29.8 / 11.8 / 10.5 / 3.9 s (why tables are embedded or cached) |
| read grammar.json and lower it (c) | 8 to 10 ms |
| decode grove's table cache text (c, 3.8 MB) | 84 to 94 ms; a byte-scanning decoder of the same text (`ts_tables fast`, identical tables): 28 to 33 ms |
| full parse, 10k / 1k lines | 146 to 166 ms / 15 ms |
| reparse after a one-character edit, 10k / 1k lines | 0.21 to 0.24 ms / 0.12 ms |
| `edit` call (joins the lines), 10k lines | 0.23 ms; in the editor with the row diff, 0.46 ms p50 |
| highlight query over 60 rows | 1.0 to 1.4 ms; in the editor, 80 rows after a new tree, 1.83 ms p50 |
| editor start-up with tree-sitter on (bench.py first byte, 7 embedded grammars hashed) | 24.7 ms against 20.1 ms off |

Verification re-run (same day, `bash bench/ts_spike.sh headless OUT c c10k.c 3` under `heavy`, host shared): table
text decode 86 to 101 ms (byte scanner 28 to 31 ms), full parse of the 10k-line file 162 to 182 ms in 2 ms slices,
reparse after one edit 0.22 to 0.37 ms, highlights of 60 rows 1.2 to 1.5 ms. Same verdicts: gate B fails, the
reparse stays far under gate A's 2 ms. The licence table was regenerated from a fresh cache with
`scripts/grammar_licences.py --check docs/GRAMMAR-LICENCES.md`: exit 0, 133 files, identical rows.

The first in-editor version sent the edit and fetched spans while drawing the key's frame: key to first byte p50 12.7 ms,
p99 15.3 ms (tree-sitter off 4.1 / 5.4 in that run), a gate A failure. Moving both into the next tick (the frame for a key
keeps the spans of the last tree; the frame a few milliseconds later has the new ones, `settled` p50 6.4 ms, p99 9.9 ms)
passes gate A. The same rule holds for any backend: the key path never waits on a parse.

### Decision

**Q1 answer (route for 0.34.0 and 0.35.0): design B, the helper process.** (Superseded on 2026-12-21 by section 9; kept as written.) grove misses both parts of gate B, so by the
rule of section 7 m3 takes the agreed fallback. grove is not dropped: it stays behind the same `MED_ts` seam, and m3 can
switch back when grove meets the gates (see "What grove needs" below). No m31 change either way.

- **Route.** `m3-ts`, a C program built with the tree-sitter runtime (v0.26.9, MIT) and the grammars' generated
  `src/parser.c` and `src/scanner.c`, started lazily by m3 on the first file of a language it has, spoken to over pipes
  with length-prefixed binary messages (open, edit, highlights for a row range, objects, folds, indent, injections,
  selection chain), exactly as m3 already talks to language servers. It runs the query files itself
  (`ts_query_cursor_set_byte_range` on the viewport) and returns spans with capture names, so m3 carries no query
  engine. On the m3 side `ui/MED_ts_helper.m31` implements `MED_ts.Backend`; parsing never runs in the editor's
  process, and the key path rule above (edits and span fetches in ticks) carries over unchanged.
- **Core static set** (linked into `m3-ts`, shipped in every release archive): c, lua, json, python, javascript,
  typescript and tsx (one upstream repository). Their compiled parsers are about 4.3 MB (nvim-treesitter's builds of the
  same revisions on this machine: c 0.59, lua 0.06, json 0.02, python 0.46, javascript 0.36, typescript 1.37, tsx 1.40 MB),
  well inside gate C.
- **Run-time set**: every other grammar, first the rest of the owner's list (cpp, java, rust, html, vim, vimdoc, query,
  groovy). The owner's permanent rule (no `.so`, no `dlopen`, ever; the plugin model of 2026-12-16) applies here too, so
  a run-time grammar is added the way a plugin is: `:TSInstall <lang>` records the language in
  `~/.local/share/m3/grammars/grammars.toml`, fetches the grammar's sources at the pinned commit of
  docs/GRAMMAR-LICENCES.md into `~/.local/share/m3/grammars/src/`, rebuilds `m3-ts` with the system C compiler (static
  set plus the listed ones), smoke-tests it and swaps it in atomically, keeping the previous helper for rollback. Query
  files go to `~/.local/share/m3/grammars/queries/<lang>/`. Nothing is downloaded without the user asking, and the same
  path works on every platform, musl included.
- **Fallback.** The lexical `syntax` library, as today: until the helper's first answer, when `m3-ts` is missing or
  crashed (it is restarted, with a notice, at most a few times), for a language without a grammar, and above
  `treesitter_maxfile` / `treesitter_maxline`. Tree-sitter highlights replace the lexical ones wherever a tree exists.
- **Gate B under design B.** The cold frame should pass (no table load; tree-sitter parses 1k lines in 7 ms; the helper
  starts in a few milliseconds). The full-parse limit of 50 ms is missed by tree-sitter itself on this host (70 ms for
  the 10k-line fixture); in design B that parse runs in the helper, off the editor's thread, so it never delays a key or
  a frame. 0.34.0 records the measured number against the limit; whether the limit stays at 50 ms, moves to the
  helper's measured cost, or becomes "off the key path" is the owner's call when 0.34.0 is approved.
- **Size.** Gate C as the budget: the core set adds about 4.5 MB (parsers plus runtime) as a second binary in the
  release.
- **Platforms.** Linux x86-64 and aarch64, macOS, musl; CI already has a C compiler on all four.

### What grove needs to be the route again

Measured above, so the gap is known: (1) a table format that loads without parsing text: the text decode is 84 to 94 ms
for C, a byte scanner already cuts it to 28 to 33 ms, and a binary or compiled-in table should be a few milliseconds; it
also needs a way for the caller to hand grove a table (`GRV_med` only reads its own cache directory today); (2) parsing
about three times faster (146 to 166 ms against tree-sitter's 70 ms on the same 10k-line file); (3) the external
scanners of python, javascript and typescript (they exist only as uncommitted work in the grove checkout); (4) a
smaller table encoding for gate C (the text format is about three times the size of the integers it holds). None of
this is in the 1.0 plan; the spike branch keeps the integration and the measurement tools for when it happens.

### Grammar loading

Static set inside the released `m3-ts`; run-time set by rebuilding `m3-ts` from pinned sources as above (no shared
objects). A grammar whose build fails, or whose ABI version tree-sitter refuses, is reported once, the previous helper
stays, and the buffer stays lexical.

### Licences

docs/GRAMMAR-LICENCES.md lists all 133 files of the proposed set (15 grammars and their queries) with source, commit and
licence: 13 MIT, 120 Apache-2.0, none unknown; the tree-sitter runtime (MIT) and grove (MIT) are checked there too.
`scripts/grammar_licences.py` regenerates and checks the table. Vendoring starts only with the owner's approval of that
table (it goes to the owner with the 0.32.3 release approval).

## 9. Decision (2026-12-21): grove compiled in, off the key path

**The owner's answer (Q2 = B of the plan `core-1.0`, approved 2026-12-21).** Tree-sitter is the bundled plugin `treesitter`,
on by default, built on **grove** (pure m31, `qrazil/grove`) compiled into the one m3 binary. Parsing runs as a background
job, off the key path, and the first frame of a file is lexical. **There is no `m3-ts` helper executable**: the release
stays one binary per target, the plugin manager has nothing extra to rebuild, and the CI and release workflows need no
second asset. This replaces the design-B decision of section 8; the spike's numbers stand.

- **Where it lives.** `plugins/treesitter/` (from 1.0.0-rc1, milestone C18): grove behind the `MED_ts` seam (the spike's
  `engine/MED_ts.m31` and `MED_ts_grove.m31` are the reference, branch `ns2/ts-spike`, commit `fd0d85a`); highlights
  through the highlight namespaces of API 0.13; text objects through the registry of API 0.12; fold and indent providers
  (API 0.13); the background job and service slots of API 0.14. The plugin never imports `engine/` or `ui/`.
  `--without treesitter` and `--no-plugins` keep the lexical `syntax` library only.
- **The key path.** The rule of section 8 holds for any backend: the frame for a key keeps the spans of the last tree, and
  the edit, the reparse and the span fetch run in later ticks. Gate A is the budget (key-to-first-byte p99 under 8 ms on
  a 10k-line C file while it reparses).
- **Gate B becomes "off the key path".** A full grove parse of the 10k-line fixture takes 146 to 166 ms and the table
  decode about 90 ms for C, so the first tree-sitter frame of a file comes after the lexical one. Neither may delay a key,
  a frame or start-up: the tables are decoded in the background job when the first file of a language opens, never at
  start-up (the plugin-cost start-up budget of `bench/budgets.toml` covers it). The measured first tree-sitter frame is
  held by the `ts-first-highlight` budgets (`bench/tsbench.py`): 117 ms after the lexical frame for 1,000 lines of C, against
  the 50 ms figure.
- **Core grammars.** Shipped: java, python, javascript, typescript, tsx, m31, c, cpp, lua, json, yaml, toml, markdown with its inline grammar, c_sharp, go,
  rust, sql, bash, html, css, xml, ini, dockerfile, make and diff. The grammar, the packed tables and the queries of a language are text constants in
  `plugins/treesitter/data/`: 12.9 MB for all (grove's own table text is 81 MB), 13.6 MB of the binary, against gate C's 15. A constant is no work at the start; the
  thread unpacks a language when the first file of it, or the first fence, is seen. That takes 90 ms for sql (its keyword list is long), 60 for tsx and typescript, 46 for bash, 42 for c_sharp, under 30 for every other.
- **Languages in languages.** `injections.scm` names them; each piece is a layer of grove (`GRV_layer`) with a tree of its own, three deep at most. The thread finds and
  parses the layers of the rows it is asked to colour, and keeps the trees of those an edit did not touch (`MEDX_treesitter_layers.m31`).
- **Run-time grammars.** Grammar tables are data that grove reads, not code, so a run-time grammar needs no shared object and no `dlopen`.
  `:TSInstall NAME...` (groovy; of the other rows of the licence table, vim needs a scanner grove lacks, and vimdoc and query are for files m3 has no language for):
  1. each file is fetched with `curl` (`MED_util.fetch`) at the commit of docs/GRAMMAR-LICENCES.md into `~/.local/share/m3/grammars/.new/NAME/`
     (`$XDG_DATA_HOME` in place of `~/.local/share` when set; `treesitter_source` names a mirror);
  2. a thread builds the tables and writes them beside it as `table.txt`, with a hash of the grammar;
  3. when all names are built, each `NAME/` moves to `.before/NAME/` and the new one takes its place; `.last` lists the names;
  4. open buffers of the language are parsed. An error in 1 or 2 removes `.new/` and changes nothing else.

  `:TSInstall --rollback` swaps `NAME/` and `.before/NAME/` for the names in `.last`; a second one swaps them back. `:TSUpdate` is `:TSInstall` for every
  installed name, at the commits the running m3 knows. Nothing is downloaded without the user asking.
- **As built.** The seam is `plugins/treesitter/MEDX_treesitter_engine.m31`. One engine holds all trees and moves to a short-lived thread with a batch of
  work and back with the answers (`MEDX_treesitter_work.m31`); the plugin looks for it with `Ctx.poll` (API 0.15). While it is at home a text object, `=` or
  `an` asks it directly. Marks are made for the rows on the screen and 60 more on each side.
- **Fallback.** The lexical `syntax` library: the first frame, a language without a grammar, a file above
  `treesitter_maxfile` / `treesitter_maxline`, and a grammar whose tables fail to load (reported once).
- **Licences.** Unchanged: grammar and query files are vendored, and grove is tagged and pinned, only after
  docs/GRAMMAR-LICENCES.md lists every file with a permissive licence (MIT, Apache-2.0 or MPL-2.0) and its commit;
  `python3 scripts/grammar_licences.py --check docs/GRAMMAR-LICENCES.md` exits 0.
- **The 1.0 bar.** Row 7 of docs/NORTH-STAR.md section 8: `bash plugins/treesitter/tests/test.sh`, the goldens
  `ts_highlight_c`, `ts_fold_c` and `ts_fold_python`, the lexical first frame (`ts_fallback`), and the licence table.
