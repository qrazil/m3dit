#!/usr/bin/env python3
"""A small difference between two m3 binaries: BASE, NEW and a copy of BASE (the control) take the same key in turn.

    python3 bench/pair.py BASE NEW [--rounds 8] [--runs 30] [--only text,wrap,paste] [--rows 24 --cols 80] [--json OUT]

The three editors run side by side on the same file and the order is drawn anew for every key, so a slow moment of the host
hits all alike. bench/ab.sh measures one binary after the other and sees about 10 %; this one sees about 2 %. Read a
change of NEW against the change of the control, which is the same binary as BASE.

  text    j, typing, CTRL-F and a split in 3,000 lines of source: key written -> first byte
  wrap    the same kind of keys with 'wrap' on lines of 340 columns, and CTRL-D and G
  paste   as bench.py's "typing": 2,000 characters, then 1 MB pasted into 100,000 lines, and the peak RSS after it; one
          editor at a time, in a new order every round (--rounds)
"""
import argparse
import json
import os
import random
import shutil
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bench
import fixture_dir
import hold_clock
import uxperf

QUIET = 0.03
MOVING = 0.11         # after a key that scrolls with an animation
# name, keys, the keys that take it back, the silence that ends it
KEYS = {
    "text": [("j", "j", "k", QUIET), ("type", "ix", "\x1b", QUIET), ("C-f", "\x06", "\x02", MOVING),
             ("vsplit", ":vsplit\r", ":q\r", QUIET)],
    "wrap": [("wrap j", "j", "k", QUIET), ("wrap type", "ix", "\x1b", QUIET), ("wrap C-d", "\x04", "\x15", MOVING),
             ("wrap C-f", "\x06", "\x02", MOVING), ("wrap G", "G", "gg", MOVING)],
}
PASTE = b"\x1b[200~" + (b"the quick brown fox jumps over the lazy dog\n" * 24000)[:1000000] + b"\x1b[201~"
STEPS = [("type 2000 chars", b"i" + b"x" * 2000 + b"\x1b"), ("paste 1MB", b"ggi" + PASTE + b"\x1b")]


def shuffled(names):
    names = list(names)
    random.shuffle(names)
    return names


def keys_round(kind, binaries, args, found):
    editors = {}
    for name, binary in binaries.items():
        root = fixture_dir.make("m3pair-")
        path = os.path.join(root, "f.txt")
        if kind == "wrap":
            uxperf.make_wrapped(path, 1000)
        else:
            uxperf.make_source(path, 3000)
        editors[name] = (uxperf.Editor(binary, root, ["f.txt"], args.rows, args.cols), root)
    for editor, _ in editors.values():
        editor.settle(0.4)
        editor.key(":set wrap\r" if kind == "wrap" else "500G", quiet=0.2)
        editor.settle(0.3)
    for action, keys, back, quiet in KEYS[kind]:
        for _ in range(args.runs):
            order = shuffled(editors)
            for name in order:
                first = editors[name][0].key(keys, quiet=quiet)["first_byte"]
                if first is not None:
                    found.setdefault(action + " (ms)", {}).setdefault(name, []).append(first * 1000)
            for name in order:
                editors[name][0].key(back, quiet=quiet)
    for editor, root in editors.values():
        editor.close()
        shutil.rmtree(root, True)


def paste_round(path, binaries, found):
    for name in shuffled(binaries):
        result, peak = bench.session("m3", binaries[name], path, STEPS, os.path.dirname(path))
        found.setdefault("paste 1MB (ms)", {}).setdefault(name, []).append(result["paste 1MB"] * 1000)
        found.setdefault("peak RSS (MB)", {}).setdefault(name, []).append(peak / 1024.0)


def trimmed(values):
    cut = len(values) // 10
    return statistics.mean(sorted(values)[cut:len(values) - cut])


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("base")
    parser.add_argument("new")
    parser.add_argument("--rounds", type=int, default=8)
    parser.add_argument("--runs", type=int, default=30, help="keys of each kind in a round")
    parser.add_argument("--only", default="text,wrap,paste")
    parser.add_argument("--rows", type=int, default=24)
    parser.add_argument("--cols", type=int, default=80)
    parser.add_argument("--json", help="also write every sample here")
    args = parser.parse_args()
    kinds = args.only.split(",")
    unknown = [kind for kind in kinds if kind != "paste" and kind not in KEYS]
    if unknown:
        parser.error("no such section: " + ",".join(unknown))
    work = fixture_dir.make("m3pair-")
    found = {}
    try:
        control = shutil.copy(args.base, os.path.join(work, "control"))
        binaries = {"base": os.path.abspath(args.base), "new": os.path.abspath(args.new), "control": control}
        big = os.path.join(work, "big.c")
        uxperf.make_source(big, 100000)
        with hold_clock.held():
            for _ in range(args.rounds):
                for kind in kinds:
                    if kind == "paste":
                        paste_round(big, binaries, found)
                    else:
                        keys_round(kind, binaries, args, found)
    finally:
        shutil.rmtree(work, True)
    print("| what | n | base | new | change | control | trimmed mean | control |\n|---|---|---|---|---|---|---|---|")
    for what, got in found.items():
        cells = []
        for middle in (statistics.median, trimmed):
            base = middle(got["base"])
            cells += ["%+.1f %%" % ((middle(got[name]) / base - 1) * 100) for name in ("new", "control")]
        print("| %s | %d | %.3f | %.3f | %s |" % (what, len(got["new"]), statistics.median(got["base"]), statistics.median(got["new"]),
                                                 " | ".join(cells)))
    if args.json:
        with open(args.json, "w") as out:
            json.dump(found, out)


if __name__ == "__main__":
    main()
