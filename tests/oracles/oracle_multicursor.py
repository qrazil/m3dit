#!/usr/bin/env python3
"""Several cursors against nvim: a key sequence at N cursors gives the text nvim gives when it runs the sequence N times.

    python3 tests/oracles/oracle_multicursor.py --runner BIN [--only TEXT]

BIN is tests/t_oracle_run.m31 built. The cases are multicursor_cases.txt beside this file. nvim has one cursor, so it runs once for each
cursor of a case, from the last to the first: what one changes does not move the ones still to come. tests/t_multicursor.m31 does the
same for generated cases with m3's own one-cursor engine, which the other oracles compare with nvim.
"""
import argparse
import os
import sys
import tempfile

import oracle_nvim

HERE = os.path.dirname(os.path.abspath(__file__))


def load(only):
    cases = []
    with open(os.path.join(HERE, "multicursor_cases.txt"), encoding="utf-8") as handle:
        for number, line in enumerate(handle, 1):
            if line.startswith("#") or not line.strip() or only not in line:
                continue
            text, places, keys = line.rstrip("\n").split("\t")
            cursors = [tuple(int(part) for part in place.split(",")) for place in places.split()]
            cases.append((number, oracle_nvim.unescape_text(text), cursors, keys))
    return cases


def nvim_text(text, cursors, keys, tmp):
    for row, col in reversed(cursors):
        fields = oracle_nvim.run_nvim_case(oracle_nvim.Case(text, row, col, keys, ""), tmp)
        if fields is None:
            return None
        text = oracle_nvim.unhexs(fields[1])
    return text


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--runner", required=True)
    parser.add_argument("--only", default="", help="only the cases whose line contains this")
    args = parser.parse_args()
    cases = load(args.only)
    failed = 0
    with tempfile.TemporaryDirectory(prefix="m3_multicursor_") as tmp:
        path = os.path.join(tmp, "cases.txt")
        with open(path, "w", encoding="utf-8") as handle:
            for index, (_, text, cursors, keys) in enumerate(cases):
                row, col = cursors[-1]
                others = " ".join("%d,%d" % place for place in cursors[:-1])
                handle.write("\t".join([str(index), oracle_nvim.hexs(text), str(row), str(col),
                                        ",".join(str(key) for key in oracle_nvim.parse_keys(keys)), "", others]) + "\n")
        lines = oracle_nvim.subprocess.run([args.runner, path], capture_output=True, text=True, timeout=60, check=True).stdout.splitlines()
        for (number, text, cursors, keys), line in zip(cases, lines, strict=True):
            got = oracle_nvim.unhexs(line.split("\t")[1])
            want = nvim_text(text, cursors, keys, tmp)
            if got != want:
                failed += 1
                print("FAIL multicursor_cases.txt:%d %s\n  m3   %r\n  nvim %r" % (number, keys, got, want))
    print("oracle_multicursor: %d cases, %d failed" % (len(cases), failed))
    return 1 if failed or not cases else 0


if __name__ == "__main__":
    sys.exit(main())
