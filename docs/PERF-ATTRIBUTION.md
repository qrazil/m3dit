# Where m3's time goes (perf attribution, 0.32.1)

The question this answers: **where is the extra latency, and is it `Result` and `Option`?**

Short answer: it is not `Result` and `Option`. Boxed `Option`/`Result` values are 0 to 10.5 % of the objects
allocated on the hot paths, and they cost under 1 % of the CPU time on every path measured. The time goes,
in this order, to:

1. **Algorithms in m3 itself.** A paste inserts lines into the buffer one at a time (79 % of a 1 MB paste is
   `memmove` under `Buffer.splice`). A key storm rebuilds the wrapped view for every key (`MED_view.rows_of`
   is 48 % of the time). Opening the picker blends every cell's colour with `math.sqrt` on each fade frame
   (`math.sqrt` is 14 % self). These are m3-fixable (M8).
2. **The m31 per-call tax.** Out-of-line `rc_inc`/`rc_dec` take 8 to 12 % of the CPU. `malloc`/`free` for
   every object take 8 to 15 %. Checked accessors (`rt_str_byte_at` out of line, inline bounds, overflow and
   frozen checks) take 8 to 16 %. `rt_stack_check` in all 3837 functions takes 3 to 7 %. These are m31-fixable
   and go to the separate C-parity run.
3. **The kernel and the runtime's threads.** System calls and the kernel take 15 to 18 % of a render. Startup
   is 86 % kernel time: the runtime zero-fills a 4 MiB green-thread table and starts its worker threads. An
   idle editor uses 7 % of a CPU with about 910 context switches a second.

Measured on 2026-12-15 with m3 0.32.1 (source 15416a0, m31 v0.14.2), on an i7-8750H (6 cores, 12 threads)
running Linux 6.14. The machine was **not** quiet: other agents' jobs ran on it all the time. Each
measurement ran alone in the host-wide heavy slot (`~/mine/ai-kit/toolkit/bin/heavy`), so no build or test
suite ran at the same moment. Shares and counts are stable from run to run; absolute times are not.

## Method

| what | tool | how |
|---|---|---|
| dynamic, where | `bash bench/profile.sh SCENARIO` (`./dev profile ...`) | Runs the editor in a pty under `bench/perf_sampler.c`, a minimal sampler on `perf_event_open(2)`. It needs no `perf` binary and works with `kernel.perf_event_paranoid=2`. It samples the task clock at 4 kHz in user space with frame-pointer call chains. Each scenario marks its windows: from the keys being written to the end of the last frame. Only samples from the editor's own pid inside a window count. Addresses resolve with `addr2line -i` against a profiling build (`bash bench/profile.sh build`: the same emitted C and `-O2`, plus `-g -fno-omit-frame-pointer`). |
| dynamic, kernel time | the same | The kernel share is the on-CPU time of every thread in the window (`/proc/PID/task/*/schedstat`) minus the user time the samples account for. The editor's idle rate, measured for 1 s before the first window, is subtracted for the quiet tail the harness waits through after the last frame. |
| dynamic, how many | `bash bench/profile.sh build --counters` | A copy of the m31 runtime with one counting call at the top of `rt_alloc` (keyed by `TypeInfo`), `rc_inc`, `rc_dec` and `rt_stack_check` (`bench/prof_counters.h`). The counters live in a shared file that the harness reads before and after each window. The same scenarios run again on this binary; it is used for counts only, never for times. A type is a boxed enum when its emitted struct is `Obj hdr; int64_t tag; union ...`. |
| static | `bash bench/profile.sh anatomy FUNC\|summary` | Counts in the emitted C (`m31c -emit-c`, kept as `tmp/prof/m3-prof.c`): lines, linkage, stack checks, `rc_inc`/`rc_dec`, allocations (boxed enums apart), overflow, bounds and frozen checks, and interface and direct calls. |
| unit prices | a C probe built like the emitted code (runtime in its own translation unit, gcc 14.2 `-O2`) | ns per operation on this CPU, median of 3 runs (below). |
| m31 against C | the benchmark repository's `run.sh -n 5`, on a copy of its workloads at 382a7e3, with M31_ROOT = the v0.15.0 release SDK | Copied rather than run in place so that its shared `build/` is not touched. |

Buckets: **m3 code** is a sample whose function is an emitted `fn_` and is not a checked accessor.
**rt_alloc+free** is `rt_alloc`, `malloc`, `free` and the emitted `drop_`/`copy_` glue. **enum boxing** is the
part of rt_alloc+free that boxed enums account for, by their share of allocated objects, plus the drop and
copy glue of enum types. **rc_inc+dec**. **rt_stack_check**. **bounds+overflow** is a sample whose innermost
inline frame is one of rt.h's checked helpers (`rt_index_get`, `rt_iadd`, `rt_check_mutable`, ...) or the
out-of-line `rt_str_byte_at`; it counts the access and its check, so it is an upper bound. **runtime other**
is the rest of rt.c and scheduler.c (`rt_list_push`, `map_probe`, ...). **libc other** is `memmove`, `memcmp`,
`pthread_*`, and so on. **syscalls** is the kernel time plus the user-side halves of system calls (`futex`,
`clock_nanosleep`, ...).

Reproduce (the raw samples, reports and JSON of this run stayed in a git-ignored `tmp/` and are not
committed):

    eval "$(./dev env)"
    ./dev profile build -o tmp/prof/m3-prof
    ./dev profile build --counters --from-c tmp/prof/m3-prof.c -o tmp/prof/m3-count
    ./dev profile all --m3d tmp/prof/m3-prof --counters tmp/prof/m3-count --runs 20 --json OUT.json

## Dynamic attribution per hot path

CPU time per action is the on-CPU time of every editor thread in the window. Frames and latency for the
same actions are in docs/UX-PERF.md.

| path | windows | CPU per action | of which kernel |
|---|---|---|---|
| 1 MB bracketed paste at the top of a 100k-line file | 5 | 337 ms | 6 % |
| 1 MB of unbracketed `jk` keys (1 048 576 keys) | 1 | 14.3 s (13.6 µs a key) | 3 % |
| `<Space>ff` picker open, 200x60, through its fade | 20 | 74 ms | 13 % |
| `:vsplit`, 200x60 | 20 | 11.6 ms | 16 % |
| `G` and `n`, 200x60 (G animates, 8 frames) | 40 | 36 ms | 12 % |
| startup on 1k lines, spawn to the first frame | 20 | 23 ms (25 ms wall) | 86 % |
| idle, 10 s | 1 | 8.5 % of a CPU | 53 % |

### Buckets (% of the CPU time in the windows)

| bucket | paste | key storm | picker | `:vsplit` | `G`/`n` | startup | idle |
|---|---|---|---|---|---|---|---|
| m3 code | 1.9 | 24.6 | 30.5 | 26.2 | 23.8 | 1.0 | 0.1 |
| rt_alloc+free | 0.3 | 13.7 | 8.2 | 12.0 | 14.5 | 1.5 | 0.1 |
| enum boxing (all boxed enums) | 0.0 | 2.3 | 8.0 | 0.7 | 0.7 | 0.2 | 0.0 |
| rc_inc+dec | 0.2 | 12.1 | 11.7 | 9.8 | 8.2 | 0.8 | 0.1 |
| rt_stack_check | 0.0 | 3.2 | 7.0 | 4.1 | 4.7 | 0.1 | 0.0 |
| bounds+overflow | 2.5 | 15.6 | 7.6 | 10.6 | 13.4 | 0.2 | 0.0 |
| runtime other | 5.7 | 18.1 | 6.5 | 9.4 | 8.5 | 1.6 | 3.3 |
| libc other | 81.9 | 3.4 | 5.8 | 8.5 | 9.7 | 8.6 | 16.4 |
| syscalls | 7.5 | 6.9 | 14.9 | 18.5 | 16.4 | 86.1 | 80.1 |

The "enum boxing" in the picker is not `Option`/`Result`: it is `TUI_style#Colour`. That enum has only
scalar payloads, but `Rgb(int, int, int)` is 32 bytes with its tag, over the 16 bytes a value enum may have,
so m31 boxes it.

### Top 10 symbols (self samples) per path

**1 MB paste** (6341 samples)

| # | symbol | % | bucket | mostly under |
|---|---|---|---|---|
| 1 | `__memmove_avx_unaligned_erms` | 79.0 | libc other | `MED_buffer.Buffer.splice` |
| 2 | `__memcmp_avx2_movbe` | 6.9 | libc other | `term.Decoder.take` |
| 3 | `rt_list_push` | 3.3 | runtime other | `__text.chars` |
| 4 | `rt_bytes_push` | 0.9 | runtime other | `__text.from_chars` |
| 5 | `__futex_abstimed_wait_common` | 0.7 | syscalls | |
| 6 | `rt_bytes_find` | 0.6 | runtime other | `term.Decoder.take` |
| 7 | `rt_list_push` (inline `rt_check_mutable`) | 0.6 | bounds+overflow | `MED_app.App.handle` |
| 8 | `MED_app.paste_text` (inline `rt_index_get`) | 0.6 | bounds+overflow | `MED_app.App.did_quit_after_paste` |
| 9 | `rt_str_byte_at` | 0.5 | bounds+overflow | `MED_app.App.keys_of` |
| 10 | `MED_app.App.keys_of` | 0.5 | m3 code | `MED_app.App.handle` |

Inclusive: `MED_vim.paste_plain` 80 % > `MED_buffer.Buffer.splice` 80 %. `splice` inserts the pasted lines
with `lines.insert(...)` one at a time (engine/MED_buffer.m31, `Buffer.splice`; emitted as `rt_list_insert` in a
loop). Each insert moves the rest of the 100k-entry list.

**1 MB key storm** (55588 samples)

| # | symbol | % | bucket | mostly under |
|---|---|---|---|---|
| 1 | `rt_str_byte_at` | 12.6 | bounds+overflow | `MED_view.rows_of` |
| 2 | `map_probe` | 11.6 | runtime other | `MED_editor.Editor.is_option_on` |
| 3 | `rc_dec` | 8.8 | rc_inc+dec | `MED_view.rows_of` |
| 4 | `MED_text.wrap_breaks` | 8.3 | m3 code | `MED_view.rows_of` |
| 5 | `malloc` | 4.7 | rt_alloc+free | `MED_text.wrap_breaks` |
| 6 | `_int_free` | 3.8 | rt_alloc+free | `MED_view.rows_of` |
| 7 | `rc_inc` | 3.7 | rc_inc+dec | `MED_view.rows_of` |
| 8 | `free` | 3.4 | rt_alloc+free | `MED_view.rows_of` |
| 9 | `rt_stack_check` | 3.3 | rt_stack_check | `MED_editor.Editor.is_wrap_special` |
| 10 | `MED_editor.Editor.is_option_on` | 3.2 | m3 code | `MED_editor.Editor.is_wrap_special` |

Inclusive: `MED_ex.pump` 67 % > `MED_view.update_view` 51 % > `MED_view.rows_of` 48 %. The view is rebuilt
for every key, even though the keys are coalesced into a few frames (40 frames for a million keys). Each
rebuild asks for the wrap options by name: a string-keyed map probe per row. Per key: 60 objects allocated,
437 `rc_inc`, 628 `rc_dec`, 418 stack checks.

**Picker open, 200x60** (5152 samples)

| # | symbol | % | bucket | mostly under |
|---|---|---|---|---|
| 1 | `math.sqrt` | 14.1 | m3 code | `MED_anim.blend_channel` |
| 2 | `rc_dec` | 10.4 | rc_inc+dec | `MED_anim.fade_in` |
| 3 | `rt_stack_check` | 8.0 | rt_stack_check | `MED_anim.fade_in` |
| 4 | `malloc` | 6.0 | rt_alloc+free | `MED_anim.fade_in` |
| 5 | `free` | 4.9 | rt_alloc+free | `MED_anim.fade_in` |
| 6 | `_int_free` | 4.6 | rt_alloc+free | `MED_anim.fade_in` |
| 7 | `math.settle_sqrt` | 3.6 | m3 code | `math.sqrt` |
| 8 | `rc_inc` | 3.0 | rc_inc+dec | `MED_anim.fade_in` |
| 9 | `__memcmp_avx2_movbe` | 2.3 | libc other | `MEDX_todo.find_word` |
| 10 | `MED_anim.fade_in` | 1.7 | m3 code | `MED_glide.Glide.after_popup` |

Inclusive: `MED_glide.Glide.after_popup` 66 % > `MED_anim.fade_in` 65 % > `blend_rgb` 25 %. For every cell
of the popup, on every fade frame, `fade_in` unpacks two `Style`s, blends three channels through
`math.sqrt` (m31's `math.sqrt` is written in m31, with a `settle_sqrt` loop) and builds a `Style` with two
boxed `Colour`s. Per open that is 103 000 `Colour` boxes and 78 000 `Style` objects: 2 066 182 `Colour`
boxes are 48.8 % of all the objects allocated in the 20 windows.

**`:vsplit`, 200x60** (774 samples)

| # | symbol | % | bucket | mostly under |
|---|---|---|---|---|
| 1 | `rc_dec` | 8.0 | rc_inc+dec | `MED_app.App.draw_line` |
| 2 | `__memcmp_avx2_movbe` | 6.7 | libc other | `MEDX_todo.find_word` |
| 3 | `malloc` | 5.2 | rt_alloc+free | `MED_app.App.draw_line` |
| 4 | `rt_str_byte_at` | 5.2 | bounds+overflow | `MED_app.App.draw_line` |
| 5 | `rt_stack_check` | 4.9 | rt_stack_check | `MED_app.App.draw_line` |
| 6 | `_int_free` | 4.8 | rt_alloc+free | `MED_app.App.draw_line` |
| 7 | `rc_inc` | 3.7 | rc_inc+dec | `MED_app.App.draw_line` |
| 8 | `MED_app.App.draw_line` | 3.7 | m3 code | `MED_app.App.draw_window` |
| 9 | `MED_text.cp_at` | 3.4 | m3 code | `MED_text.cell_width` |
| 10 | `map_probe` | 3.0 | runtime other | `MED_theme.Theme.look` |

Inclusive: `MED_app.App.draw_window` 85 % > `draw_line` 61 %, `TUI_buffer.Buffer.set_str` 17 %,
`MED_ext.Registry.decorate` 9 % (`MEDX_todo.Badge.spans` 9 %: the todo plugin searches every visible line on
every frame).

**`G` and `n`, 200x60** (5111 samples)

| # | symbol | % | bucket | mostly under |
|---|---|---|---|---|
| 1 | `rc_dec` | 6.4 | rc_inc+dec | `MED_app.App.draw_line` |
| 2 | `rt_stack_check` | 5.4 | rt_stack_check | `MED_app.App.draw_line` |
| 3 | `__memcmp_avx2_movbe` | 4.9 | libc other | `MEDX_todo.find_word` |
| 4 | `rt_str_byte_at` | 4.2 | bounds+overflow | `MED_app.App.draw_line` |
| 5 | `malloc` | 4.0 | rt_alloc+free | `MED_app.App.draw_line` |
| 6 | `_int_free` | 3.6 | rt_alloc+free | `MED_app.App.draw_line` |
| 7 | `MED_app.App.draw_line` | 3.1 | m3 code | `MED_app.App.draw_window` |
| 8 | `free` | 3.0 | rt_alloc+free | `MED_app.App.draw_line` |
| 9 | `rc_inc` | 3.0 | rc_inc+dec | `MED_app.App.draw_window` |
| 10 | `_int_malloc` | 2.5 | rt_alloc+free | `__text.chars` |

Inclusive: `draw_window` 72 % > `draw_line` 44 %; `TUI_diff.diff` 16 %; `MED_app.App.search_spans` 14 %.

**Startup, 1k lines** (258 samples, 20 processes): the user time is small, and 86 % of the CPU is kernel time.
In user space, `__memset_avx2_unaligned_erms` is 43.8 %, all of it under `rt_gtstate_set` < `rt_sched_create`.
The runtime grows its green-thread state table to 1 << 22 entries (4 MiB) up front and fills it with a
non-zero "runnable" byte, so every page is touched. That table, the carrier threads' stacks and
`pthread_create` are the kernel time. m3's own startup (`MED_ext.Registry.finish_install` 27 %, `MED_ex.resolve`
24 %, registering the command stubs) is the rest.

**Idle, 10 s**: 8.5 % of a CPU (uxperf: 6.7 to 7.0 %, about 910 context switches a second). The top symbols are
`__lll_lock_wake` 23 %, `__futex_abstimed_wait_common` 18 %, `clock_nanosleep` 9 %, `pthread_mutex_lock` /
`unlock` 17 % and `carrier_main` 4 %: the runtime's carriers waking on their timers. m3's own idle tick
(`MED_app.App.tick`, the git branch check) is 2 % of it.

## Is it `Result` and `Option`? Allocation counts per path

Counting build, the same windows. "Option/Result" is a boxed `Option<T>`/`Result<T,E>`. 159 of m31's 162 boxed
enum types in m3 have a reference payload; the other 3 are boxed for size (`TUI_style#Colour`,
`TUI_geometry#Constraint`, `regex#Inst`).

| path | objects per action | `str` | other objects | boxed Option/Result | other boxed enums | rc_inc / rc_dec per action | stack checks per action |
|---|---|---|---|---|---|---|---|
| paste | 23 286 | 97.6 % | 2.3 % | **0.03 %** | 0.01 % | 12 973 / 1 420 | 821 |
| key storm (per key) | 60 | 5.4 % | 80.7 % | **10.5 %** (`Option$MED_buffer#Pos`, `Option$term#Event`, 2 per key) | 3.3 % | 437 / 628 | 418 |
| picker open | 211 716 | 8.8 % | 41.9 % | **0.6 %** | 48.8 % (`Colour`, for size) | 620 546 / 886 441 | 2 404 303 |
| `:vsplit` | 12 961 | 53.5 % | 41.6 % | **4.8 %** (`Option$TUI_style#Style`) | 0.1 % | 89 538 / 105 504 | 175 915 |
| `G` / `n` | 25 360 | 45.6 % | 50.2 % | **4.1 %** (`Option$TUI_style#Style`) | 0.0 % | 153 700 / 183 211 | 325 000 |
| startup | 47 373 | 73.8 % | 16.7 % | **8.8 %** (`Option$str`, `Result$str$str`) | 0.7 % | 83 622 / 127 899 | 45 181 |
| idle (10 s) | 5 133 | 32.1 % | 51.5 % | 16.4 % (`Result$fs#Stat$io#Error`, the 4 Hz stat) | 0.0 % | 11 689 / 17 640 | 8 439 |

**The Result/Option share.** Across the six hot paths together, boxed `Option`/`Result` are **9.8 %** of
the 69.9 million objects allocated, and the key storm dominates that figure. The mean over the six paths
is 4.8 %. In CPU time, the probe below prices a boxed `Some(ref)` at 19.3 ns against 4.3 ns for an unboxed
`{tag, pointer}` value, a 15 ns difference. Unboxing every `Option`/`Result` would therefore save 0.1 s of
the key storm's 14.3 s (0.7 %), 9 µs of an 11.6 ms `:vsplit` (0.1 %) and 63 µs of a 23 ms startup (0.3 %).
**`Result`/`Option` boxing costs under 1 % of the CPU on every path.** Boxed enums in general cost up to
8 % (the picker's `Colour`). Allocation as a whole costs 8 to 15 %.

`rt_lst_val_type` (lists of scalars) is the single most allocated type on the render and key paths: 32.5
million in the key storm and 360 000 in 40 `G`/`n` windows. Each list is two allocations, the object and its
buffer, and the counts above include only the first.

## Static analysis of the emitted C

`bash bench/profile.sh anatomy summary` on the 0.32.1 C (865 059 lines, 21 MB):

| | count |
|---|---|
| emitted functions | 3837, **all with external linkage** (0 `static`) |
| `rt_stack_check()` calls | 3837: one at the top of every function, leaves included |
| `rc_inc` / `rc_dec` call sites | 15 169 / 25 094 (out of line, in rt.c) |
| allocation sites (`rt_alloc(sizeof(T...))`) | 3047, of them **1474 boxed enums (1348 `Option`/`Result`)** |
| overflow-checked arithmetic (`rt_iadd`, `rt_isub`, `rt_imul`, ...) | 10 480 (inline) |
| bounds-checked accesses (`rt_index_*`, `rt_bytes_*`, `rt_str_byte_at`) | 5088 (`rt_str_byte_at` out of line) |
| frozen checks before a store (`rt_check_mutable`) | 4943 (inline) |
| interface calls through a vtable | 49, against 14 084 direct calls |
| heap types | 747, of them 162 boxed enums (3 boxed for size, with no reference payload) |

Three hot functions (`bash bench/profile.sh anatomy MED_app.App.draw_line,MED_theme.Theme.find,MED_buffer.Buffer.splice`):

| function | C lines | linkage | stack checks | rc_inc / rc_dec | rt_alloc (boxed enums) | overflow / bounds / frozen checks | direct calls |
|---|---|---|---|---|---|---|---|
| `MED_app.App.draw_line` (hot in every render) | 2895 | external | 1 | 53 / 79 | 9 (4: `Option$Map$str$str`, `Option$str`) | 39 / 5 / 0 | 61 |
| `MED_theme.Theme.find` (a style lookup per span) | 353 | external | 1 | 6 / 19 | 3 (3: `Option$TUI_style#Style`) | 8 / 3 / 0 | 2 |
| `MED_buffer.Buffer.splice` (the paste) | 483 | external | 1 | 13 / 19 | 3 (0) | 12 / 12 / 4 | 1 |

What the code looks like. In `Theme.find` (C line 523566), the m31 source is
`match (entries.get(scope)) { case Some(Style own): return Option<Style>.Some(own); ... }`:

```c
Obj *fn_MED_theme____Theme___find(Obj * v0, Obj * v1, int64_t v2) {   /* external linkage */
    rt_stack_check();                                   /* every function, out of line, noinline */
    ...
    v4 = rt_map_has(v3, (int64_t)(intptr_t)v1);         /* Map.get = has + get: two probes */
    ...
    v5 = (Obj *)(intptr_t)rt_map_get(v3, (int64_t)(intptr_t)v1);
    rc_inc(v5);                                         /* out of line */
    v6 = rt_alloc(sizeof(T238), RT_HW_TI(ti_T238_s1208, ti_T238));   /* box Option<Style> (malloc) */
    ((T238 *)v6)->tag = 1;
    ((T238 *)v6)->u.v1.p0 = v5;
    ...                                                 /* match on it, then box the same Some again: */
    v13 = rt_alloc(sizeof(T238), RT_HW_TI(ti_T238_s1209, ti_T238));
    ((T238 *)v13)->tag = 1;
    ((T238 *)v13)->u.v1.p0 = v12;
    rc_dec(v8);                                         /* frees the first box */
    return v13;
```

That is two `malloc`s, one `free`, three RC calls and two map probes to return a value that already exists.
In `draw_line`, every `+` on a column is `rt_iadd` (an inline `__builtin_add_overflow` and a cold trap,
for example C lines 806556-806557). In `splice`, the line insert is `rt_list_insert(v99, v101, ...)`
(C line 133874) inside the loop over the pasted lines.

### Unit prices (C probe, ns per operation, median of 3 runs)

| operation | ns |
|---|---|
| direct call to an external function, no stack check | 1.24 |
| the same with `rt_stack_check()` (noinline, separate TU) | 3.13 |
| interface call through `ty->vtable[i]`, with the check | 3.62 |
| `rc_inc` + `rc_dec` pair, out of line | 3.30 |
| `Some(ref)` boxed: `rt_alloc` + init + `rc_dec` + `free` | 19.31 |
| `Some(ref)` as a `{tag, ptr}` value returned in registers | 4.30 |
| checked add (`__builtin_add_overflow` + trap branch) | 0.62 |
| plain add | 0.55 |

**Static against dynamic dispatch.** An interface call costs 0.5 ns more than a direct call (3.62 against
3.13), and m3 makes 49 of them against 14 084 direct calls. Dispatch is not a cost worth working on. The
stack check costs 1.9 ns per call, 1.5 times the call itself, and it runs on every call (418 per key in
the storm, 2.4 million per picker open). Overflow checks cost about 0.07 ns each and are noise. Bounds checks
cost little where they are inline. `rt_str_byte_at`, which is not inline, is 4 to 13 % self time.

The counts and the prices agree with the samples. Key storm: 1.12 billion RC calls × 1.65 ns ≈ 1.8 s, 13 %
of 14.3 s (sampled: 12.1 %). 438 million stack checks × 1.9 ns ≈ 0.8 s, 6 % (sampled: 3.2 % self, plus call
overhead in the callers). 63 million objects × about 30 ns for `malloc` and `free` ≈ 1.9 s, 13 % (sampled:
13.7 %).

## m31 against C (benchmark repository workloads)

`M31_ROOT=<v0.15.0 SDK> ./run.sh -n 5 trees stdlib-math stdlib-text stdlib-format`, on a copy of
`/home/nox/homelab/repo-extractions/benchmark` at 382a7e3, median of 5 runs. gcc 14.2.1 `-O2`; m31c 0.15.0
(its toolchain column is blank because the release SDK has no `Cargo.toml`).

| workload | C cpu / wall (s) / RSS (MB) | m31 cpu / wall / RSS | **m31 ÷ C: cpu / wall / RSS** | Rust cpu | Go cpu |
|---|---|---|---|---|---|
| trees (allocation, RC, pointer chasing) | 0.30 / 0.31 / 17.7 | 0.50 / 0.49 / 18.7 | **1.67 / 1.58 / 1.06** | 0.38 | 1.17 |
| stdlib-math | 1.01 / 1.02 / 2.2 | 7.89 / 7.75 / 5.7 | **7.81 / 7.60 / 2.59** | 0.93 | 1.14 |
| stdlib-text | 1.10 / 1.11 / 1.9 | 9.08 / 8.91 / 6.0 | **8.25 / 8.03 / 3.16** | 1.61 | 2.01 |
| stdlib-format | 1.06 / 1.07 / 1.9 | 3.18 / 3.12 / 5.8 | **3.00 / 2.92 / 3.05** | 0.57 | 0.90 |

The 2026-12-14 run in that repository (`results/2026-12-14-fedora.txt`, same machine and release) gave 1.65,
7.98, 8.13 and 2.96 for the CPU ratios, so the run is consistent. These workloads are the C-parity run's to
improve. In m3 the same causes show up as the m31 rows below: `math.sqrt` in m31 is the picker's top symbol,
and string handling (`rt_str_byte_at`, `str` making up 45 to 98 % of objects) is on every path.

## Fixes

Ranked by expected gain on the user-visible number. Each row cites the profile line it comes from. "Expected"
is an estimate from the shares above, to be confirmed by a before/after column in M8.

### m3-fixable (feeds M8)

| # | fix | evidence (profile line) | expected gain |
|---|---|---|---|
| m3-1 | `Buffer.splice`: build the new line list once (keep the head, append the pieces, append the tail) instead of `lines.insert` per pasted line | paste: `__memmove_avx_unaligned_erms` 79.0 % self under `MED_buffer.Buffer.splice` (80 % inclusive) | 1 MB paste into 100k lines: 337 ms → under 80 ms (−75 %); closes the bench.py paste gap (M8: at most 2x nvim) |
| m3-2 | Update the view (`MED_view.update_view` / `rows_of`) once per frame, not once per key event in `MED_ex.pump`. Cache the wrap options as fields instead of probing the option map per row (`Editor.is_option_on`, `is_wrap_special`) | key storm: `MED_ex.pump` 67 %, `update_view` 51 %, `rows_of` 48 % inclusive; `map_probe` 11.6 % under `is_option_on`; `wrap_breaks` 8.3 % | key storm 14.3 s → about 5 s (−60 %); the same per-key work also sits in every typed key (2.4 ms p50 at 80x24) |
| m3-3 | `MED_anim.fade_in`: blend on the packed style integers (no `Style.unpack`, no `Colour` boxes), with a 256-entry square-root table instead of `math.sqrt` per channel, and only on cells that changed | picker: `math.sqrt` 14.1 % + `math.settle_sqrt` 3.6 % self; `fade_in` 65 % inclusive; `Colour` boxes 48.8 % of objects | picker open CPU 74 ms → about 30 ms (−55 %); first frame 34.6 ms p50 at 200x60 → under 20 ms |
| m3-4 | `MEDX_todo` badge: cache the matches per line and buffer tick instead of `find_word` over every visible line on every frame | `:vsplit`: `__memcmp_avx2_movbe` 6.7 % under `MEDX_todo.find_word`; `G`/`n`: 4.9 %; `MEDX_todo.Badge.spans` 9 % inclusive | −5 to −9 % of every frame |
| m3-5 | `Theme.find`/`look`: cache the resolved style per scope (the theme is sealed). This removes the double `Option` box and the two map probes per span | `:vsplit`: `map_probe` 3.0 % under `MED_theme.Theme.look`; 491 `Option$TUI_style#Style` per vsplit; static: `Theme.find` boxes the same `Some` twice | −3 to −5 % of every frame |
| m3-6 | `draw_line`: stop building per-cell `str`s; write runs with `set_str` and reuse the span lists | `G`/`n`: `str` 45.6 % and `rt_lst_val_type` 35 % of 25 360 objects per key; `malloc`/`free`/`_int_free` 10.6 % under `draw_line` | −10 % of render CPU (frames at 200x60: `:vsplit` 13 ms p50) |
| m3-7 | Held `j` writes 1595 bytes a frame at 80x24 and 2710 at 200x60, against 176 and 141 in 0.8.0. 0.14.0 had turned the scroll region off for the finder's sake. **Done (C12)**: `ui/MED_shorten.m31`, 199 and 185 bytes | baseline `hold.hold j.bytes_per_frame` (bench/baseline/0.32.1.json) | back under the 150-byte one-change budget; less terminal work per held key |
| m3-8 | `1000 edits` (`jx` × 1000 on 100k lines) takes 0.34 s against nvim's 0.047. Profile it next: a scenario to add to `bench/profile.sh` | bench.py `1000 edits (s)` | to measure |

### m31-fixable (for the separate C-parity run; not changed here)

What m3 asks for is in docs/M31-REQUESTS.md; also recorded in the Neomem m31 project master (8d025587) for that run.

| # | fix | evidence | expected gain in m3 |
|---|---|---|---|
| m31-1 | Inline RC fast path: `rc_inc` inline, `rc_dec` with an inline decrement and an out-of-line release | rc_inc+dec is 8.2 to 12.1 % of the CPU on the render and key paths; 437 / 628 RC calls per key; 3.30 ns a pair | −6 to −9 % on render and key paths |
| m31-2 | A size-class allocator, or per-carrier free lists for objects of 256 B or less | rt_alloc+free is 8.2 to 14.5 %; 60 objects per key, 25 000 per `G`/`n` | −5 to −8 % |
| m31-3 | Inline `rt_str_byte_at` (and str `size`) into rt.h, and hoist str data and length in loops | `rt_str_byte_at` is 12.6 % self in the key storm and 4.2 to 5.2 % on render | −4 to −10 % |
| m31-4 | `static` linkage for the emitted functions, and no stack check in small leaf functions | 3837 of 3837 functions are external and check the stack; rt_stack_check is 3.2 to 8.0 % self; 1.9 ns a call | −3 to −7 % |
| m31-5 | Start the runtime without touching 4 MiB: make "runnable" the zero state (mmap'd or calloc'd pages need no fill), grow the table lazily, and start carriers on demand | startup: `memset` 43.8 % of user samples under `rt_gtstate_set` < `rt_sched_create`; 86 % of startup CPU is kernel time | startup CPU 23 ms → about 10 ms; wall 25 to 28 ms → about 15 ms |
| m31-6 | Idle carriers that sleep until there is work (no timed wakeups per carrier) | idle: 8.5 % of a CPU, about 910 context switches/s; `__lll_lock_wake` 23 %, futex waits 18 %, `clock_nanosleep` 9 % | idle CPU 7 % → under 1 % (laptop battery) |
| m31-7 | Value enums for small payloads: one reference word plus a tag (`Option`/`Result` of a reference), and scalar payloads over 16 bytes (`Colour`'s `Rgb`) | Option/Result 9.8 % of objects (under 1 % of CPU); `Colour` 48.8 % of the picker's objects, enum boxing 8 % of its CPU | under 1 % on most paths; up to −8 % on the picker (less after m3-3) |
| m31-8 | `Map.get` as one probe (not `has` then `get`), with the hash kept in the slot | `map_probe` 11.6 % in the key storm and 3 % on render; static: `Theme.find` probes twice per lookup | −2 to −5 % (less after m3-2 and m3-5) |
| m31-9 | `math.sqrt` through the C library or a hardware instruction instead of an m31 iteration | picker: `math.sqrt` + `settle_sqrt` 17.7 %; stdlib-math 7.8x C | −15 % on the picker (gone after m3-3); stdlib-math ratio |

Not worth doing for m3: devirtualisation (49 interface calls, +0.5 ns each) and overflow-check removal
(0.07 ns per check).
