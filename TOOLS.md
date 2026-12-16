# Tools: m3dit

Same task, same tool. Run `./dev help` first, then use a tool from this table by
name before writing anything new. A step you repeat becomes a tool here (or a
`./dev` verb), committed together with the recipe that calls it. A breaking
change gets a new name. Cross-project tools: `~/mine/ai-kit/toolkit/INDEX.md`.

Throwaway output goes to `tmp/` (git-ignored; parallel agents use `tmp/<label>/`). Builds, test suites and
benchmarks run through `~/mine/ai-kit/toolkit/bin/heavy` (the `./dev` verbs do that already). On /home (btrfs)
keep one clean clone at a time and delete it after use; `./dev gate` does both and runs `disk-check`.

| name | purpose | usage | notes |
|---|---|---|---|
| `./dev` | Entrypoint: help setup start stop status test logs clean env sdk build quick gate bench uxperf budgets compare baseline profile ci-status | `./dev help` | Exports TMPDIR=tmp/; gets M31_ROOT/LANGC from the pinned SDK unless both are set |
| `scripts/fetch_sdk.sh` | Fetch an m31 release SDK into `tmp/sdk/m31-<tag>/` and print the M31_ROOT/LANGC exports | `bash scripts/fetch_sdk.sh [TAG]` / `eval "$(./dev env)"` | Default TAG: `M31_REF` in `.github/workflows/test.yml` (or `$M31_VERSION`); same asset CI uses; checks `m31c --version` |
| `scripts/build.sh` | Build the m3 binary (plugin profile, extensions) | `./dev build` (-> tmp/m3) or `bash scripts/build.sh -o NAME [--profile P] [--plugins a,b] [--ext X]` | Needs M31_ROOT and LANGC |
| `scripts/prepush.sh` | The gate: regenerate files, plugin rules, lint, format, clean tree, then tests/test.sh from a clean clone | `./dev quick` (no suite) / `./dev gate` (full) | Keeps the suite log at `$TMPDIR/m3-prepush.log`; a hand-back is never done on --quick. `m31c -lint .` and `-fmt --check --recursive .` also walk tmp/ (git-ignored or not): keep no .m31 files there while it runs |
| `scripts/check_skips.sh` | Fail a green test log that skipped coverage (nvim oracle, pty, LSP) | `bash scripts/check_skips.sh LOG` | Allow-list: `CHECK_SKIPS_ALLOW` (default `pyright\|clangd`); `./dev test` and `./dev gate` run it |
| `scripts/check_docs.py` | Fail when the docs drift: stale claims (removed `:c*` commands, `gh{motion}`, miller or tree-sitter declined, shipped plugins "planned"), the NORTH-STAR queue states and 1.0 bar, ROADMAP's pointer, the API version | `python3 scripts/check_docs.py [ROOT]` | `tests/test_core.sh` runs it on the repo and on `tests/fixtures/docs_bad` (must fail); a file headed `> Decision record:` is skipped |
| `scripts/nvim_gap.py` | Derive the owner's nvim config (lazy-lock.json entries, lua/plugins/*.lua specs, lua/config/keymaps.lua maps) and check docs/NVIM-GAP.md has one row with a valid verdict and review for each | `python3 scripts/nvim_gap.py ~/.config/nvim [--check\|--inventory\|--missing] [--doc PATH]` | Not in the suite (CI has no ~/.config/nvim); run it when the config or the table changes. `--missing` prints skeleton rows |
| `tests/test.sh` | Every check: units, nvim oracles, pty tests, plugin tests | `./dev test` (log in tmp/test.log) | Needs python3 + pyte, nvim, git; prints "N passed, N failed". Scratch outside any work tree: `$M3_TEST_SCRATCH` or `~/.cache/m3dit-test` when TMPDIR is in a repo; removed on exit |
| `scripts/plugins.sh` | Resolve plugin profiles and generate the registry | `bash scripts/plugins.sh resolve` / `gen` | Called by build.sh and prepush.sh |
| `scripts/check_plugins.sh` | Plugin rules (core never imports a plugin) | `bash scripts/check_plugins.sh` | Run by prepush |
| `scripts/gen_keymap.sh`, `scripts/options_doc.py`, `scripts/divergences.py` | Regenerate docs/KEYMAP.md, docs/OPTIONS.md, the CORE-STATUS divergences table | run by prepush | `--check` modes run in tests |
| `scripts/oracle.sh` | Build the engine half of the oracle and run it against nvim | `eval "$(./dev env)"; bash scripts/oracle.sh [oracle_nvim.py args]` | tests/test_engine.sh runs the full oracle set |
| `scripts/ci-musl.sh` | Alpine/musl static release build | run inside an alpine container (see .github/workflows/release.yml) | CI only |
| `bench/bench.py` | m3 vs nvim/hx: startup, open, search, memory, 1000 edits | `./dev bench [--only ...] [--editors m3,nvim] [--json OUT]` | Needs ./dev build first (or M3=path); a step ends at 150 ms of silence (silent work is under-counted) |
| `bench/uxperf.py` | Latency and frame quality in a pty (docs/UX-PERF.md) | `./dev uxperf [--only key,...] [--json OUT]` | Quiet machine for numbers that mean anything |
| `bench/budgets.toml`, `bench/budgets.py` | The perf budgets of record (docs/NORTH-STAR.md section 7) and the m3/nvim ratio guards; a budget not met yet carries `waived_until` and its `baseline` | `./dev budgets` (= `python3 bench/uxperf.py --m3d tmp/m3 --check-budgets`); `python3 bench/uxperf.py --check-budgets --summary bench/baseline/X.json [--set ID=MAX]` | Exit 1 on a missed or unmeasured budget; waived ones are printed. Absolute budgets are for a local machine in the heavy slot; CI checks ratios only |
| `bench/compare.py` | No regression beyond 10 % against a baseline; the `[[ratio]]` guards | `./dev compare BASE NEW` / `python3 bench/compare.py ratios BENCH.json` | Inputs: baseline files, `--check-budgets --json` summaries, raw uxperf or bench JSON. Noise floors 0.5 ms, 16 B, 5 ms, 2 MB. `.github/workflows/perf.yml` runs `ratios` weekly and on demand |
| `bench/baseline.py` | The perf baseline of record: uxperf at 80x24 and 200x60 plus bench, merged with the host into `bench/baseline/<version>.json` | `M3=path ./dev baseline OUT [--keep DIR] [--note TEXT] [--commit SHA]`; `python3 bench/baseline.py merge --ux 80x24=A --ux 200x60=B --bench C --m3d BIN --out OUT` | Heavy 1G; fixtures in ~/.cache/m3dit-bench (outside any work tree) |
| `bench/profile.sh` | Latency attribution (docs/PERF-ATTRIBUTION.md): profiling builds, per-scenario sample buckets and top symbols, allocation/RC/stack-check counts, static counts in the emitted C | `./dev profile build [-o OUT] [--counters]`; `./dev profile SCEN[,SCEN]\|all --m3d tmp/prof/m3-prof [--counters tmp/prof/m3-count] [--json OUT]`; `bash bench/profile.sh anatomy FUNC\|summary`; `bash bench/profile.sh list` | Scenarios: paste keystorm picker vsplit gn startup idle. Needs `kernel.perf_event_paranoid` <= 2, cc, nm, addr2line. The `--counters` binary is for counts only |
| `bench/perf_sampler.c` | perf_event_open sampler (user IPs, call chains, CLOCK_MONOTONIC times) that bench/profile.sh builds into tmp/prof/ | `perf_sampler OUT [-f HZ] -- PROGRAM ARGS` | No perf binary or root needed |
| `bench/prof_counters.h` | Counting hooks compiled into a copy of the m31 runtime by `profile.sh build --counters` | (included by the build) | The m31 SDK itself is never changed |
| `~/mine/ai-kit/toolkit/bin/github` | GitHub Actions runs for a commit | `./dev ci-status [REF] [--watch]` | Uses `--repo qrazil/m3dit` and the full SHA |
