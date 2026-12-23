# What m3 asks of m31

m3 changes nothing in m31 (docs/NORTH-STAR.md); it writes down what it needs, with the measurement. The m31 C-parity plan owns the work. The
numbers are from m3 0.32.1 on m31 0.15.0, and docs/PERF-ATTRIBUTION.md has the profiles behind them.

## Two budgets wait for these

`bench/budgets.toml` waives them with `waived_until = "m31"`. When m3 moves to an m31 release that has the fix, run `./dev budgets`: a waiver that is no longer
needed is printed as "waiver can go".

| request | budget | today | wanted |
|---|---|---|---|
| **m31-6: idle carriers that sleep.** A carrier thread with nothing to run wakes up by a timer, sees that there is nothing and waits again. It should sleep until there is work | `idle-wakeups`: at most 30 context switches a second | about 910 a second and 7 to 8.5 % of a CPU with the editor left alone. m3's own tick is 4 a second | under 30 a second, under 1 % of a CPU |
| **m31-5: a start that does not touch 4 MiB.** `rt_sched_create` fills the green-thread table through `rt_gtstate_set`. Let "runnable" be the zero state, so that fresh pages need no fill, grow the table when it is needed, and start carriers on demand | `startup-1k`: the first frame of a 1,000-line file within 60 ms | 16 to 28.5 ms on a host with free memory, 50 to 70 ms under memory pressure; 86 % of the start's CPU time is in the kernel | about 15 ms, and no more than 60 ms under memory pressure |

## Wanted, no budget waits for them

In the order of what m3 would gain. The evidence and the expected gain of each are in the table "m31-fixable" of docs/PERF-ATTRIBUTION.md.

| request | where m3 pays |
|---|---|
| m31-1: reference counts inline, the release out of line | 8 to 12 % of the CPU on the key and render paths |
| m31-2: an allocator with size classes, or free lists for objects up to 256 bytes | 8 to 14.5 %; 25,000 objects for one `G` |
| m31-3: `rt_str_byte_at` and the size of a `str` inline | 4 to 12.6 % |
| m31-4: `static` functions in the emitted C, no stack check in small leaf functions | 3 to 8 % |
| m31-8: `Map.get` as one probe | up to 11.6 % while keys are processed |
| m31-9: `math.sqrt` through the C library | 17.7 % while the finder opens |
| m31-7: `Option` and `Result` of a reference without a box | under 1 % on most paths |

A request about `trap` is in docs/M31-ON-TRAP-REQUEST.md.
