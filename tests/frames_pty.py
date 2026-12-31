#!/usr/bin/env python3
"""The frames ui/MED_shorten.m31 makes shorter (a scroll region, "insert character") show what a full repaint shows.

    python3 tests/frames_pty.py ./m3 [--steps N] [--seed N]

Keys are typed into the real binary in a pty: a fixed list (each way of scrolling and typing), then N random ones. After
each step the emulated screen (pyte: every character and its colours) must equal that of a second emulator which is given
only what m3 writes for a repaint from nothing (a resize there and back). The run must also have used both controls, or it has shown nothing.
Skips with a note when pyte is missing.
"""
import argparse
import os
import random
import re
import shutil
import sys

try:
    import pyte
except ImportError:
    print("frames_pty: skipped (python3 without pyte)")
    sys.exit(0)

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "bench"))
import fixture_dir  # noqa: E402
import uxperf  # noqa: E402

ROWS, COLS = 24, 80
FIXED = ["j", "k", "30j", "j", "j", "20k", "k", "k", "\x05", "\x05", "\x19", "3\x05", "3\x19", "\x04", "\x15", "zt", "j",
         "ix", "y", "(", "z\x1b", "Aend\x1b", "I  \x1b", "o", "new", "\x1b", "O", "above\x1b", "dd", "u", "i中", "a\x1b",
         "0iab\x1b", ":set nowrap\r", "\x05", "\x05", ":set wrap\r", ":set number\r", "\x05", "ix\x1b", ":vsplit\r", "\x05",
         "ihello\x1b", ":q\r", ":split\r", "\x05", "\x05", "ix\x1b", ":q\r", "G", "k", "\x19", "gg", "\x05"]
RANDOM = ["j", "k", "5j", "7k", "\x05", "\x19", "2\x05", "2\x19", "\x04", "\x15", "ix\x1b", "i\"\x1b", "a(\x1b", "w", "b", "dd", "u",
          "yyp", "ofoo\x1b", "x", "J", "zz", "zt", "zb", "i中\x1b", "i⚠️\x1b", "vjj", "\x1b", "G", "300G", "D"]


def cells(screen):
    out = []
    for y in range(ROWS):
        row = screen.buffer[y]
        out.append([(row[x].data, row[x].fg, row[x].bg, row[x].bold, row[x].reverse) for x in range(COLS)])
    return out


class Session:
    def __init__(self, binary, root):
        self.ed = uxperf.Editor(binary, root, ["text.c"], ROWS, COLS, env={"M3_NO_ANIM": "1"})
        self.screen = pyte.Screen(COLS, ROWS)
        self.stream = pyte.ByteStream(self.screen)
        self.written = b""
        self.ed.settle(0.4, 10)
        # the parser works beside the editor: on a slow machine its colours would come between the two screens of a step
        self.ed.key(":PluginDisable treesitter\r", quiet=0.3, limit=5.0)
        self.show()

    def take(self):
        data = bytes(self.ed.raw)
        self.ed.raw.clear()
        return data

    def show(self):
        data = self.take()
        self.written += data
        self.stream.feed(data)

    def step(self, keys):
        """Type `keys`; the first row that differs from a repaint, or None."""
        self.ed.key(keys, quiet=0.3, limit=5.0)
        self.show()
        shown = cells(self.screen)
        self.ed.resize(ROWS + 1, COLS)
        self.ed.settle(0.3, 3)
        self.take()
        self.ed.resize(ROWS, COLS)
        self.ed.settle(0.3, 3)
        self.screen = pyte.Screen(COLS, ROWS)
        self.stream = pyte.ByteStream(self.screen)
        self.show()
        fresh = cells(self.screen)
        for y in range(ROWS):
            if shown[y] != fresh[y]:
                return "row %d: screen %r, repaint %r" % (y, "".join(c[0] for c in shown[y]).rstrip(),
                                                         "".join(c[0] for c in fresh[y]).rstrip())
        return None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("binary")
    parser.add_argument("--steps", type=int, default=40)
    parser.add_argument("--seed", type=int, default=1)
    args = parser.parse_args()
    root = fixture_dir.make("frames-")
    failures = 0
    try:
        uxperf.make_source(os.path.join(root, "text.c"), 400)
        session = Session(os.path.abspath(args.binary), root)
        dice = random.Random(args.seed)
        keys = FIXED + [dice.choice(RANDOM) for _ in range(args.steps)]
        try:
            for index, one in enumerate(keys):
                wrong = session.step(one)
                if wrong:
                    failures += 1
                    print("FAIL step %d %r: %s" % (index, one, wrong))
            if session.ed.proc.poll() is not None:
                failures += 1
                print("FAIL m3 ended before the test did")
            for what, control in (("a scroll region", rb"\x1b\[\d+;\d+r"), ("insert character", rb"\x1b\[\d*@")):
                if not re.search(control, session.written):
                    failures += 1
                    print("FAIL %s was never used" % what)
        finally:
            session.ed.close()
    finally:
        shutil.rmtree(root, ignore_errors=True)
    print("frames_pty: %d steps, %d failed" % (len(keys), failures))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
