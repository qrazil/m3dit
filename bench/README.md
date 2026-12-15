# Benchmarks

`bench.py` drives m3, nvim and hx in a real pty (200 x 60 unless
`BENCH_ROWS` / `BENCH_COLS` say otherwise) with the same key stream and
reports, per editor:

* startup on a 1k-line file (spawn to the last byte of the first frame)
* opening a large file and its peak resident memory (`VmHWM`)
* `/needle` and 20 x `n`, 200 x `<C-d>`, 200 x `<C-f>`, 2000 typed characters,
  `:%s` (not for hx)

```
python3 bench/bench.py --m3d ./m3 --lines 100000 --runs 5
```

A step is finished when the editor has been quiet for 150 ms; the 150 ms are
subtracted, so a value of 0.0000 means "faster than the harness can see".
Numbers are only worth what the machine and the run say. A step also ends at the first 150 ms of silence,
so a step that works silently for longer than that is under-counted (in the run below, the 1 MB paste:
`bench/profile.sh paste` measures it to its last frame, 337 ms). `--json OUT` writes the rows too.

`edits` (ROADMAP item 29's memory case) opens the big file, makes 1000 separate edits (`jx`; `jd` in hx) and
reads the peak resident memory.

## The baseline of record

`./dev baseline bench/baseline/<version>.json` runs `uxperf.py` at 80x24 and 200x60 and `bench.py`, and merges
them with the host (CPU, load, sysinfo) and a note into one JSON file (`bench/baseline.py`; `merge` re-merges
raw JSON kept with `--keep DIR`). It keeps summaries (p50 and p99 per action, bytes, frames), not raw samples.
`bench/baseline/0.32.1.json` is the first; later releases compare against it.

0.32.1 (2026-12-15; i7-8750H, Linux 6.14, 100000 lines, 5 runs; source 15416a0 built with m31 v0.14.2; the host
was busy with other agents' jobs, each measurement ran alone in the heavy slot):

| measurement | m3 | nvim -u NONE | hx |
|---|---|---|---|
| startup, 1k lines (s) | 0.0285 | 0.146 | 0.076 |
| open 100k lines (s) | 0.105 | 0.145 | 0.559 |
| open 100k lines, peak RSS (MB) | 28.6 | 7.6 | 113.7 |
| `/needle_rare` (s) | 0.010 | 0.008 | < 0.001 |
| 20 x `n` (s) | 0.071 | 0.014 | < 0.001 |
| 200 x `<C-d>` (s) | 0.141 | 0.068 | < 0.001 |
| 200 x `<C-f>` (s) | 0.146 | 0.079 | < 0.001 |
| 2000 typed characters (s) | 0.056 | 0.050 | < 0.001 |
| 1 MB bracketed paste (s) | 0.006 (under-counted, see above; 0.337 to the last frame) | 0.061 | 0.066 |
| `:%s/alpha/omega/g` (s) | < 0.001 | 0.091 | n/a |
| peak RSS after the steps (MB) | 90.8 | 7.7 | 112.8 |
| 1000 edits (s) | 0.343 | 0.047 | < 0.001 |
| peak RSS, 100k lines + 1000 edits (MB) | 65.2 | 7.9 | 119.1 |

hx did not understand some of the key streams (its numbers are the time to nothing); read them as "no result".

## Where the time goes

`bench/profile.sh` (`./dev profile`) attributes the time of a hot path: sampling profiles with symbol buckets
(`bench/perf_sampler.c`, on `perf_event_open`, no `perf` binary needed), exact allocation and RC counts
(`--counters`, `bench/prof_counters.h`), and static counts in the emitted C (`anatomy`). Method and results:
docs/PERF-ATTRIBUTION.md.

## History

v0.0.2 plus input coalescing (Linux x86-64, 100000 lines, 5 runs):

| measurement | m3 | nvim -u NONE | hx |
|---|---|---|---|
| startup, 1k lines (s) | 0.016 | 0.119 | 0.066 |
| open 100k lines (s) | 0.068 | 0.119 | 0.547 |
| open 100k lines, peak RSS (MB) | 26.8 | 7.9 | 102.9 |
| `/needle_rare` (s) | 0.003 | 0.002 | < 0.001 |
| 20 x `n` (s) | 0.003 | 0.009 | < 0.001 |
| 200 x `<C-d>` (s) | 0.044 | 0.056 | < 0.001 |
| 200 x `<C-f>` (s) | 0.073 | 0.086 | < 0.001 |
| 2000 typed characters (s) | 0.056 | 0.051 | < 0.001 |
| 1 MB bracketed paste (s) | 0.50 | 0.059 | 0.020 |
| `:%s/alpha/omega/g` (s) | < 0.001 | 0.092 | n/a |
| peak RSS after the steps (MB) | 48.2 | 7.8 | 100.4 |

The first run, before input coalescing, was 4.5 s for 2000 typed characters
(one frame per key event, about 1.5 ms each at 200 x 60) and 0.68 s for 200 x
`<C-d>`. The loop now handles every event that has already arrived (up to 512)
before it draws, so a burst of typing, a macro or a paste costs one frame.
A bracketed paste is one edit: it is typed without autoindent, auto-pairs or
mappings, and one `u` takes it back. hx did not understand some of the key
streams (its numbers are the time to nothing); read them as "no result".
