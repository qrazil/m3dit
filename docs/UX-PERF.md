# UX and frame quality

How m3 is measured for feel, what it is held to, the measured 0.32.1 baseline, and what the numbers were before and after the
0.8.0 smoothness work. Harness: `bench/uxperf.py` (a real `m3` in a pty; Python 3 only; macOS-safe,
idle CPU and wakeups reported where `/proc` exists). Property test: `plugins/smooth/tests/smooth_pty.py`.

    python3 bench/uxperf.py --m3d ./m3 [--rows 60 --cols 200] [--runs 30] [--only key,hold,resize,storm,idle,wrap]
                            [--env M3_NO_ANIM=1] [--no-sync-reply] [--json OUT] [--check]

A frame is one burst of output (or the bytes between `CSI ? 2026 h` and `l` when the editor uses
synchronized output; the harness answers its DECRQM question like a terminal that supports the mode,
`--no-sync-reply` like one that does not, which is how the "before" column was measured). The held-key test
simulates 30 Hz auto-repeat.

## Budgets

The limits of record live in `bench/budgets.toml`; `python3 bench/uxperf.py --m3d ./m3 --check-budgets` (`./dev budgets`) measures and fails on a missed
budget, and a budget not met yet is waived there with its baseline (since 0.32.2). `bench/compare.py` fails a number more than 10 % above the worst run of
`bench/baseline/*.json` (a baseline keeps three runs of m3, its run-to-run spread on the shared host; the best of the NEW runs is compared, so NEW
is a `./dev baseline` file or several runs, not one; p99s are shown, not failed); `.github/workflows/perf.yml` checks the m3/nvim ratio guards on a CI runner.

**Two numbers for each time.** `./dev budgets` holds the processor's clock up (`bench/hold_clock.py`), because the powersave governor otherwise lets it fall between two keys and one
binary measured 6.7 and 9.6 ms in two runs. The limits in `bench/budgets.toml` are for the held clock. *What a user sees on an idle laptop is the unheld number*, 2 to 4 times as
long; `python3 bench/uxperf.py --m3d ./m3` without `--check-budgets` (or `M3_HOLD_CLOCK=0 ./dev budgets`, which then misses limits) measures that. 1.0.0-rc1, 2026-12-27, the lowest
and the highest run (held 10 runs, 100 cursors 30, plugin costs 5; unheld 6, 100 cursors 24, start-up and the tree 4, plugin costs 3):

| budget | unheld | held | limit (held) | limit before (unheld) |
|---|---|---|---|---|
| `key-first-byte-p50` | 1.8 to 2.3 ms | 0.51 to 0.71 ms | 1.0 ms | 5 ms |
| `key-first-byte-p99` | 2.0 to 3.3 ms | 0.63 to 1.35 ms | 2.0 ms | 8 ms |
| `cursors-100-key-p99` | 5.4 to 10.4 ms | 2.5 to 3.2 ms | 3.6 ms | 8 ms |
| `startup-1k` | 58 to 59 ms | 14 to 15 ms | 18 ms | 60 ms |
| `ts-first-highlight`, `-largest` | 116 to 117 ms | 83 to 84 ms | 125 ms | 250 ms |
| `ts-key-10k-p99` | 2.4 to 3.4 ms | 0.79 to 0.86 ms | 1.5 ms | 8 ms |
| `plugin-cost-startup` | 6.4 to 6.7 ms | 1.9 to 2.0 ms | 2.8 ms | 10 ms |
| `plugin-cost-key-p99` | 0.64 to 0.86 ms | 0.26 to 0.33 ms | 0.45 ms | 1 ms |

The other budgets (bytes, memory, the terminal, the tree of 10,000 lines) keep their limits: the clock does not make them better. `term-flood-echo-p99` is 0.5 ms higher with it (11.1 against 10.6 ms, limit 16) and
`plugin-cost-rss` moves more (1.07 to 1.097 against 1.069, limit 1.10).

`startup-1k` was waived for m31 until 1.0.0-rc1, because runs of 50 to 70 ms were put down to memory pressure. With the clock held it is met, so the waiver is gone and a miss fails
the check. Only `idle-wakeups` is still waived.

| what | budget | status |
|---|---|---|
| key to first byte, single-cell actions (`l`, `w`, a typed character, `j`), local pty | p50 under 5 ms, p99 under 8 ms on a quiet machine | 0.32.1: p50 2.3-2.4 ms, p99 3.3-4.0 ms at 80x24 (met); p50 4.3-5.2 ms, p99 6.0-8.2 ms at 200x60 |
| bytes written for a single-cell change | under 150 (the sync markers are 16 of them) | met since C12 of plan core-1.0 (`ui/MED_shorten.m31`): at 80x24 80 for `l`, 83 for `w`, 148 for `j`, 142 for a typed character (187 in 0.32.1 to 0.32.3). Measurements before 2026-12-16 (33, 36, 101, 145) opened the fixture by a long absolute path that pushed the status line's position segment off screen |
| no full-screen repaint for a one-cell change, none for a scroll of a few lines | no row rewritten that did not change | met since C12 of plan core-1.0: held `j` writes 199 bytes a frame at 80x24 and 185 at 200x60 (1641 and 2711 in 0.32.1 to 0.32.3, 176 and 141 in 0.8.0). A window beside another one is still rewritten: only whole rows of the terminal scroll |
| held key at 30 Hz auto-repeat | one frame per key, every frame under 16 ms | 0.32.1: 30.5 frames/s, key to frame p50 2.3 ms (80x24) and 3.9 ms (200x60), max 10.3 ms |
| animation | settles in under about 150 ms for any distance; input handled before the next frame | `<C-d>`: 7 frames, 100-115 ms; `G` over 3000 lines: 5-9 frames, 135-145 ms |
| idle | no animation timer; 4 ticks a second | 0.32.1: 6.7-7.0 % CPU, about 910 context switches/s, all from the m31 runtime's carriers (docs/PERF-ATTRIBUTION.md) |
| gross-regression guard in `tests/test.sh` (`--check`) | key to frame p99 under 100 ms, a cell move under 400 bytes, held key at least 10 frames/s, idle under 30 wakeups/s, 1 MB storms survive | enforced; everything else is reported, not failed |

## Several cursors

`python3 bench/uxperf.py --m3d tmp/m3 --only mc100`: a character typed in Insert mode at 100 cursors, 200x60, goal first byte p99 at most 8 ms. 2026-12-23, four runs
of 100 keys: p50 6.0 ms, p99 7.0 to 7.5 ms (24 ms before places on other lines were skipped and equal cells drawn together). 2026-12-25, six runs: p50 5.5 to 5.7 ms, p99 6.7 to 6.9 ms, one 11.1 ms
on a shared machine; the budget is `cursors-100-key-p99` of `bench/budgets.toml`. `./dev profile mc100` says where the time goes. 2026-12-27, with the syntax tree's colours: p50 3.0
to 3.5 ms, p99 5.4 to 10.4 ms on a machine that idles between the keys (24 runs; 12.5 to 20 ms before lines with plugins' colours were drawn in stretches). The slowest keys
are no other work: the clock is down. With the clock held up p50 is 1.6 to 1.8 ms and p99 2.5 to 3.2 ms, which is what the budget checks; the goal of 8 ms is for the machine that idles.

## Syntax tree

The first frame of a file has the built-in highlighter's colours; those of the tree follow from the parser's thread (docs/TREE-SITTER.md 9). `bench/tsbench.py`
measures both in a real m3 (80x24), and the budgets with `source = "tsbench"` hold them:

    heavy --mem 1G -- python3 bench/tsbench.py --m3d tmp/m3 --check

| what | budget (clock held) | 2026-12-25, shared host in the heavy slot, clock not held |
|---|---|---|
| from the first frame of the file to the colours of its tree, C, 1,000 lines | 125 ms | 117 ms |
| the same, 10,000 lines | 600 ms | 343 ms |
| the same, a small C# file (the largest tables) | 125 ms | 132 ms |
| key to first byte, typing in the 10,000 lines while they are parsed again, p99 | 1.5 ms | 3.1 ms (p50 2.3 ms) |

## Terminal

Since 0.32.3 the terminal plugin (float, splits, one float per project) is held to two budgets of `bench/budgets.toml`
(`source = "termbench"`), measured by `bench/termbench.py` (a real m3 in a 100x30 pty):

    heavy --mem 1G -- python3 bench/termbench.py --m3d tmp/m3 --check [--json OUT] [--flood-bytes 50M] [--place bottom|float]

| what | budget | 0.32.3 (2026-12-17, shared host in the heavy slot) |
|---|---|---|
| input to echo while `yes \| head -c 50M` runs in a split below the text: a key typed in the text window (Insert mode) until it is on the screen | p99 under 16 ms | p50 3.0 ms, p99 12.1 ms, worst 31.3 ms (1280 keys, none missed) |
| frame gaps over the same flood: the longest time between two writes of m3 | under 50 ms | worst 38.9 ms, p99 19.6 ms, 89 writes a second |
| idle echo in the floating shell (informational) | none | p50 9.8 ms, p99 12.0 ms |
| the flood itself (informational) | none | 50 MB in 21.4 s (2.3 MB/s); resident size 9.5 MB before, 17.0 MB after |

How the frame gap is measured: a screen of `y` lines looks the same from one frame to the next, and m3 writes nothing
for a frame that changed nothing, so a quiet pty alone would show "nothing to draw", not a stall (the first runs, with a
key every 100 ms, reported gaps of about 100 ms that were exactly the key interval). termbench therefore types 60 keys a
second from a thread at a steady rate; every key changes the text window, so a gap over 50 ms is m3 not drawing.

Why the editor stays smooth: a tick reads the pty 16 KB at a time for at most 8 ms and leaves the rest in the kernel, so
the program is slowed and the editor is not (the throughput is bounded by design); a screen is shown at most every
16 ms; the screen model (`MEDX_terminal_vt`) works on runs of bytes and keeps its 5000 lines of scrollback in a ring.
`bench/vt_bench.sh` measures the screen model alone (MB/s per kind of output and the slowest 16 KB slice; printed, never
compared). 0.32.3: `yes` 11 MB/s (slowest slice 2.7 ms), 80-byte lines 172 MB/s, one long line 476 MB/s, a progress bar
of carriage returns 12 MB/s, colour codes 16 MB/s. Full-screen programs stay out of scope: the model is line oriented.

## Results

### 0.32.1 baseline (2026-12-15)

The numbers of record, in `bench/baseline/0.32.1.json` (`./dev baseline OUT`: `bench/uxperf.py` with 30 runs
per action at 80x24 and 200x60, and `bench/bench.py`, with the host and load). Binary: `scripts/build.sh` with
m31 v0.14.2, source 15416a0. Host: i7-8750H, Linux 6.14, **not quiet**: other agents' jobs ran on it the whole time,
load average 1.4 to 3, but every measurement ran alone in the host-wide heavy slot. p50 and bytes are the stable
columns. Where the time goes is in docs/PERF-ATTRIBUTION.md.

| action | 80x24: first frame p50 / p99 (ms), bytes | 200x60: first frame p50 / p99 (ms), bytes | 200x60: frames, settled (ms) |
|---|---|---|---|
| `j` | 2.4 / 3.3, 101 | 4.3 / 6.3, 149 | 1, 4.3 |
| `l` | 2.3 / 3.5, 33 | 5.1 / 8.0, 81 | 1, 5.1 |
| type a char | 2.4 / 3.4, 145 | 4.9 / 6.0, 188 | 1, 4.9 |
| `<C-d>` | 2.7 / 3.2, 1942 | 7.1 / 9.7, 5073 | 7, 97.8 |
| `<C-f>` | 2.9 / 3.7, 1962 | 6.1 / 8.2, 5164 | 8, 115.2 |
| `gg` | 2.7 / 3.7, 1946 | 6.0 / 7.7, 5112 | 8, 129.6 |
| `G` | 3.0 / 4.4, 1975 | 5.4 / 9.6, 5331 | 8, 130.7 |
| `/needle_rare<CR>` | 3.3 / 4.1, 590 | 7.0 / 9.2, 1322 | 1, 7.0 |
| `n` | 3.1 / 3.9, 143 | 6.7 / 9.3, 197 | 1, 6.7 |
| open picker (`<Space>ff`) | 14.0 / 19.7, 3273 | **34.6 / 45.6**, 15 853 | 4, 108.5 |
| `:vsplit` | 4.5 / 5.4, 3361 | **13.0 / 17.0**, 8100 | 1, 13.0 |
| `:split` | 3.6 / 4.5, 1402 | 6.9 / 9.0, 3303 | 1, 6.9 |
| which-key | 2.9 / 5.8, 80 | 6.2 / 7.6, 82 | 6, 488 |
| wrapped file: `j` | 3.4 / 4.7, 97 | **12.2 / 15.8**, 145 | 1, 12.2 |
| wrapped file: `G` | 3.9 / 5.5, 1834 | 15.8 / 18.4, 11 231 | 5, 132.6 |

| other | 80x24 | 200x60 |
|---|---|---|
| hold `j`, 30 Hz: frames/s, bytes/frame, key to frame p50 / p99 (ms) | 30.5, **1595**, 2.3 / 4.1 | 30.5, **2710**, 3.9 / 9.1 |
| hold `<C-d>` | 86.6, 1881, 2.5 / 3.6 | 86.3, 5129, 5.5 / 7.1 |
| resize: bytes, settled (ms) | 2455, 199.5 | 6468, 196.4 |
| 1 MB bracketed paste into a 20-line file: to quiet (s), frames | 0.14, 1 | 0.13, 1 |
| 1 MB of `jk` keys: to quiet (s), frames | 13.9, 40 | 14.1, 45 |
| idle: CPU, context switches/s | 6.99 %, 910 | 6.74 %, 912 |

Against nvim and hx (`bench/bench.py --lines 100000 --runs 5`, 200x60): see bench/README.md. Startup to the first
frame on 1k lines is 28.5 ms (budget 60 ms, met). Peak RSS for 100k lines plus 1000 edits is 65.2 MB (budget 120 MB, met).

What moved since 0.8.0 (below): single-cell keys at 80x24 are 0.5 ms slower at p50 (1.8 to 2.4 ms), and held `j`
writes about ten times the bytes. C12 of plan core-1.0 brought the bytes back down (docs/PERF-ATTRIBUTION.md, fix m3-7).

### 0.4.1 against 0.8.0 (the smoothness work; history)

Linux x86-64, 12 cores shared with other jobs (so tails are noisy; p50 and bytes are the stable columns),
`m3` v0.4.1 ("before") against 0.8.0 ("after", animation on unless noted), 3000-line source file, 30 runs per
row, sync-capable terminal for "after".

#### 200x60

| action | before: first frame p50 (ms) / bytes | after: first frame p50 (ms) / bytes first, all frames | after: frames, settled (ms) |
|---|---|---|---|
| `j` | 4.1 / 62 | 4.2 / 78 | 1, 4 |
| `l` | 9.7 / 27 (noisy run; 2-4 typical) | 4.2 / 43 | 1, 4 |
| type a char | 4.0 / 107 | 4.3 / 126 | 1, 4 |
| `<C-d>` | 5.9 / 4101 | 4.4 / 84, 2447 | 7, 99 |
| `<C-f>` | 5.7 / 4146 | 4.3 / 85, 4487 | 8, 114 |
| `gg` | 5.0 / 4047 | 10.0 / 4081, 9551 | 5, 134 |
| `G` | 5.8 / 4173 | 11.8 / 4207, 10077 | 5, 135 |
| `/needle_rare<CR>` | 5.5 / 478 | 10.8 / 494, 494 (the jump was in the incsearch preview) | 1 |
| `n` | 5.6 / 86 | 11.8 / 102 | 1 |
| open picker (`<Space>ff`) | 13.1 / 5627, 9646 | 24.8 / 7600, 28975 | 3, 137 (fade) |
| `:vsplit` | 11.9 / 4915 | 15.2 / 4931 | 1 |
| `:split` | 6.8 / 2463 | 8.3 / 2467 | 1 |
| which-key | 8.1 / 41, 1518 | 5.5 / 57, 6575 | 5, 505 (fade) |

The +16 bytes are the synchronized-output markers; the rest of the "after" first-frame latencies above
single-cell actions were measured while the machine was loaded by other builds (the same binary measured 1.6-2.0
ms at 80x24 on a quiet moment, below).

#### 80x24 (quiet moment)

| action | before p50 (ms) / bytes | after p50 (ms) / bytes first, all | frames |
|---|---|---|---|
| `j` | 1.7 / 61 | 1.9 / 77 | 1 |
| `l` | 1.5 / 26 | 1.8 / 42 | 1 |
| type a char | 1.6 / 105 | 1.8 / 124 | 1 |
| `<C-d>` | 2.1 / 1539 | 1.9 / 83, 1050 | 5 (82 ms) |
| `<C-f>` | 2.3 / 1557 | 2.1 / 84, 1741 | 6 (94 ms) |
| `G` | 2.6 / 1635 | 2.9 / 1619, 4432 | 6 (99 ms) |

#### Held key, 30 Hz repeat

| | before: frames/s, bytes/frame, key to frame p50 (ms) | after: same | after, `M3_NO_ANIM=1` |
|---|---|---|---|
| hold `j` (200x60) | 30.5, 2069, 8.4 | 30.5, **141**, 4.3 | 30.4, 141 |
| hold `<C-d>` (200x60) | 30.8, 4058, 9.4 | 86, 978, 4.5 (a glide between keys) | 29.9, 4143 |
| hold `j` (80x24) | 30.5, 1245, 2.2 | 30.5, **176**, 1.7 | |
| hold `<C-d>` (80x24) | 30.5, 1528, 1.9 | 85.6, 386, 1.7 | |

Holding `j` at the bottom of a window scrolls by one line per key; that used to rewrite the window (about 2 KB a
frame at 200x60) and now writes a scroll region and the one new row.

#### Full-screen redraw (a resize), one-cell change for comparison

| | before | after |
|---|---|---|
| resize, bytes / frames | 4750 / 1 | 4766 / 1 (inside one synchronized frame) |
| one cell | 27 bytes | 43 bytes (16 of them the markers) |

#### Input storms

| input | before | after |
|---|---|---|
| paste of 1 MB (bracketed) | 0.35 s to quiet, 1 frame, 4451 bytes | 0.25 s, 1 frame, 4477 bytes |
| 1 MB of `jk` keys (unbracketed) | 29.7 s, 33 frames | 31.3 s, 23 frames (still alive, still correct) |

The key storm is bound by the engine and the per-event work, not by output (2 KB written in all); it is
unchanged by this work and not a regression.

#### Wrapped file (1000 lines of ~340 columns, `:set wrap`)

| action | before p50 (ms) / bytes | after p50 (ms) / bytes first, all |
|---|---|---|
| `j` | 8.9 / 58 | 11.1 / 74 |
| `<C-d>` | 12.9 / 10777 | 12.5 / 81, 5480 (4 frames, 100 ms) |
| `G` | 13.1 / 10844 | 13.2 / 10847, 29382 (5 frames) |

Wrapped lines scroll with their screen rows, so a scrolled view is still matched row for row.

### Idle

Both versions: about 4.5 % CPU and 900-940 context switches a second on an idle editor. This is not the
application's timer: with the 250 ms idle tick the main thread still wakes several hundred times a second and the
runtime's 14 worker threads about 190 times a second each. It comes from the m31 runtime (`rt.c` / the scheduler's
timers), so it is reported rather than worked around; the editor's own
animation timer is not running while idle (the loop asks for 250 ms ticks, `Loop.animate_ms`, after 1.5 s without
input and nothing pending).

## What the property test checks (`plugins/smooth/tests/smooth_pty.py`)

For 19 sequences (half pages, pages, `G` / `gg`, distant lines, search and `n`, `zt zz zb`, `H M L`, `scrolloff`
at the ends, wheel notches and bursts, `<C-e>` / `<C-y>`, Visual then scroll, yank-scroll-put, wrap, macros, dot,
which-key, picker) the same keys are typed into an animating editor and one with `M3_NO_ANIM=1`; after every
step both screens are identical (text, cursor cell, reverse flags). Every intermediate frame (cut at the
synchronized-output markers) keeps the status line equal to the final one and stays on the path between the
start and the goal. Also: `j` / `k` are one frame; `<C-d>` is several and under 300 ms; idle writes no byte;
`--no-anim`, `$M3_NO_ANIM`, `TERM=dumb`, `:set noanimate` are one frame; without truecolor scrolling still glides and
no 24-bit blend is written; the yank flash appears and clears; Insert asks for a bar cursor and quitting puts
the shape and the terminal modes back; the scrollbar draws and a click in it jumps; a resize leaves consecutive lines
and a status line.
