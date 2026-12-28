#!/usr/bin/env python3
"""The syntax tree in a real m3 in a pty: how long after the first frame its colours come, and what a key costs beside it.

    heavy --mem 1G -- python3 bench/tsbench.py --m3d tmp/m3 [--check] [--json OUT] [--runs N] [--set ID=MAX]

m3 asks the terminal a few things before it draws the file (this pty never answers, so that takes 150 ms); the first frame with the
file has the built-in highlighter's colours. The plugin `treesitter` unpacks the language and parses on a
thread, and one more frame brings the tree's (docs/TREE-SITTER.md 9). Measured, 80x24, medians of `--runs` starts (default 5):

    first_highlight_ms            from the first frame of the file to that one, a C file of 1,000 lines
    first_highlight_10k_ms        the same with 10,000 lines
    first_highlight_largest_ms    a small C# file: nearly all of it is unpacking the largest tables m3 has
    key_p50_ms, key_p99_ms        key to first byte, 200 characters typed into the C file of 10,000 lines while it is parsed again

`--check` checks the `source = "tsbench"` budgets of bench/budgets.toml; `./dev budgets` measures them too. Quiet machine.
"""
import argparse
import contextlib
import json
import os
import shutil
import statistics
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import budgets as budget_file  # noqa: E402
import fixture_dir  # noqa: E402
import hold_clock  # noqa: E402
import uxperf  # noqa: E402

ENV = {"M3_NO_ANIM": "1"}
KEYS = 200
CSHARP = ("using System;\nnamespace One;\npublic class Two<T> where T : class {\n    public int Three { get; set; } = 3;\n"
          "    public string Four(T five) => $\"{five} {Three}\";\n}\n")


def c_source(lines):
    out = ["#include <stdio.h>\n", "struct item { int size; const char *name; };\n"]
    while len(out) < lines:
        number = len(out)
        out += ["static int total_%d(struct item *it, int extra)\n" % number, "{\n", "    int sum = it->size;\n", "    if (extra > %d) {\n" % number,
                "        sum += extra;\n", "    }\n", "    printf(\"%s\\n\", it->name);\n", "    return sum;\n", "}\n", "\n"]
    return "".join(out[:lines])


def first_highlight(binary, root, name, runs):
    waits = []
    for _ in range(runs):
        editor = uxperf.Editor(binary, root, [name], 24, 80, env=ENV)
        try:
            frames, _ = editor.read_frames(time.perf_counter() + 5, 0.6, min_frames=1)
        finally:
            editor.close()
        if len(frames.items) < 2:
            raise SystemExit("tsbench: no second frame for %s: is the treesitter plugin built in?" % name)
        waits.append((frames.items[-1][1] - frames.items[-2][1]) * 1000)
    return round(statistics.median(waits), 1)


def key_times(binary, root, name):
    editor = uxperf.Editor(binary, root, [name], 24, 80, env=ENV)
    try:
        editor.settle(0.6)
        editor.key("5Go")
        times = [editor.key("x" if number % 8 else " ", quiet=0.04)["first_byte"] for number in range(KEYS)]
    finally:
        editor.close()
    if None in times:
        raise SystemExit("tsbench: a key gave no output")
    return times


def measure(binary, runs=5):
    root = os.path.realpath(fixture_dir.make("m3-tsbench-"))
    try:
        for name, text in (("a.c", c_source(1000)), ("b.c", c_source(10000)), ("a.cs", CSHARP)):
            with open(os.path.join(root, name), "w", encoding="utf-8") as handle:
                handle.write(text)
        out = {"first_highlight_ms": first_highlight(binary, root, "a.c", runs),
               "first_highlight_10k_ms": first_highlight(binary, root, "b.c", runs),
               "first_highlight_largest_ms": first_highlight(binary, root, "a.cs", runs)}
        times = key_times(binary, root, "b.c")
        out["key_p50_ms"] = round(statistics.median(times) * 1000, 2)
        out["key_p99_ms"] = round(uxperf.percentile(times, 0.99) * 1000, 2)
        return out
    finally:
        shutil.rmtree(root, ignore_errors=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--m3d", required=True, help="the m3 binary")
    parser.add_argument("--runs", type=int, default=5)
    parser.add_argument("--json", help="write the numbers here")
    parser.add_argument("--check", action="store_true", help="check the tsbench budgets of bench/budgets.toml; exit 1 on a miss")
    parser.add_argument("--set", action="append", default=[], metavar="ID=MAX", help="with --check: change one limit")
    args = parser.parse_args()
    # the limits are for a clock that is held up, as in uxperf.py --check-budgets; without --check it is what a user sees
    with hold_clock.held() if args.check else contextlib.nullcontext():
        out = measure(os.path.abspath(args.m3d), args.runs)
    for name, value in out.items():
        print("%-28s %s" % (name, value))
    if args.json:
        with open(args.json, "w") as handle:
            json.dump(out, handle, indent=1)
    if args.check:
        budgets, _ = budget_file.load()
        budget_file.override(budgets, args.set)
        return 1 if budget_file.check([b for b in budgets if b["source"] == "tsbench"], {"tsbench": out}) else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
