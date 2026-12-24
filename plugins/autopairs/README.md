# autopairs

Brackets and quotes in pairs while typing in Insert mode, as jiangmiao/auto-pairs 2.0.0 does it.

| key | does |
|---|---|
| `(` `[` `{` `'` `"` `` ` `` | types the closing one too (a quote not after a letter); three quotes make a triple |
| `)` `]` `}` and the quotes | steps over the closing one, also when it is on a later line |
| `<BS>` | in an empty pair: deletes both |
| `<Space>` | between brackets: one space on both sides |
| `<CR>` | between a pair: opens an indented line, in the middle of the window when it is far down |

A pair belongs to the insert: one undo step, `.` repeats it, and it works at every cursor. A paste is not paired.

Option: `autopairs` (bool, on). Turn it off with `:set noautopairs` or `:PluginDisable autopairs`, leave it out of the build
with `bash scripts/build.sh --without autopairs`.

Used of the API: `did_insert_hook`, `did_type`, `shown_rows`, `window_height`, `Buf.data`, `Buf.selections`. No windows of its own.

Tests: `tests/t_autopairs.m31` (through the App), the oracle corpora `91_autopairs.txt` and `92_autopairs_fuzz.txt` (against
auto-pairs in nvim, `tests/test_engine.sh`) and the golden screen `surround_and_pairs`.
