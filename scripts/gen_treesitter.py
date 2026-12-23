#!/usr/bin/env python3
"""Regenerate plugins/treesitter/MEDX_treesitter_data.m31: the grammars built into the `treesitter` plugin.

    eval "$(./dev env)"; heavy --mem 2G -- python3 scripts/gen_treesitter.py            rewrite the file
    ...                  heavy --mem 2G -- python3 scripts/gen_treesitter.py --check    exit 1 when it is out of date

Input: plugins/treesitter/grammars/LANG/ (grammar.json and the query files, unchanged copies of the revisions in
docs/GRAMMAR-LICENCES.md). grove builds the LR tables of each grammar (plugins/treesitter/tools/ts_table.m31, about 5 s
for C) and this script packs them: grove's own table text of C is 4 MB, the packed one a tenth of that.
Run it after a change of a grammar, a query file or the grove pin in `deps`. Needs M31_ROOT, LANGC, cc.

The packed text (MEDX_treesitter_pack.m31 reads it) is a row of numbers. A number is written in base 32, lowest digit
first; a digit d is the character 35 + d, plus 32 when another digit follows, and the backslash is stepped over.

    width forks repeat_ties resolved is_lalr
    N, then N actions                               the actions (entry % 2^24), the most frequent first
    N, then N symbol lists: size, differences       which symbols a state has entries for (entry / 2^24)
    states, then for each: its symbol list, then    2 * a: action number a
      its actions as tokens                         2 * n + 1: the next n + 1 are those of the last state with that list
    N, then N valid_id
    N, then N sets: size, then the numbers
"""
import json
import os
import subprocess
import sys
import tempfile
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLUGIN = os.path.join(ROOT, "plugins", "treesitter")
OUT = os.path.join(PLUGIN, "MEDX_treesitter_data.m31")
LANGUAGES = ["c", "lua", "json"]
QUERIES = ["highlights", "textobjects", "folds", "indents"]
SPAN = 1 << 24
CHUNK = 4096


def number(value, out):
    assert value >= 0, value
    while True:
        digit = value & 31
        value >>= 5
        code = 35 + digit + (32 if value else 0)
        out.append(chr(code + 1 if code >= 92 else code))
        if not value:
            return


def pack(text):
    """grove's table text as the packed one."""
    lines = text.split("\n")
    shape = lines[3].split(" ")
    offsets, entries, valid_id = ([int(x) for x in lines[at].split(" ")[2:]] for at in (5, 6, 7))
    set_count = int(lines[8].split(" ")[1])
    sets = [[int(x) for x in line.split(" ")[2:]] for line in lines[9:9 + set_count]]
    out = []
    for value in shape[3:8]:
        number(int(value), out)
    counted = Counter(e % SPAN for e in entries)
    actions = sorted(counted, key=lambda a: (-counted[a], a))
    number(len(actions), out)
    for action in actions:
        number(action, out)
    place = {action: at for at, action in enumerate(actions)}
    rows = [entries[offsets[at]:offsets[at + 1]] for at in range(len(offsets) - 1)]
    keys = [tuple(e // SPAN for e in row) for row in rows]
    counted = Counter(keys)
    lists = sorted(counted, key=lambda k: (-counted[k], k))
    number(len(lists), out)
    for symbols in lists:
        number(len(symbols), out)
        before = 0
        for symbol in symbols:
            number(symbol - before, out)
            before = symbol
    list_place = {symbols: at for at, symbols in enumerate(lists)}
    number(len(rows), out)
    last = {}
    for row, key in zip(rows, keys):
        number(list_place[key], out)
        now = [place[e % SPAN] for e in row]
        old = last.get(key)
        last[key] = now
        at = 0
        while at < len(now):
            same = 0
            while old and at + same < len(now) and now[at + same] == old[at + same]:
                same += 1
            if same:
                number(2 * (same - 1) + 1, out)
                at += same
            else:
                number(2 * now[at], out)
                at += 1
    number(len(valid_id), out)
    for value in valid_id:
        number(value, out)
    number(len(sets), out)
    for one in sets:
        number(len(one), out)
        for value in one:
            number(value, out)
    return "".join(out)


def literal(text):
    out = ['"']
    for ch in text:
        code = ord(ch)
        if ch in "\\\"":
            out.append("\\" + ch)
        elif ch == "\n":
            out.append("\\n")
        elif ch == "\t":
            out.append("\\t")
        elif code < 32 or code == 127:
            out.append("\\x%02x" % code)
        else:
            out.append(ch)
    return "".join(out) + '"'


def constant(name, text):
    # a list of pieces: a literal of a megabyte is slow to compile
    pieces = [text[at:at + CHUNK] for at in range(0, len(text), CHUNK)]
    return "const List<str> %s = [%s];\n" % (name, ", ".join(literal(piece) for piece in pieces))


def build_tool(directory):
    sdk = os.environ["M31_ROOT"]
    source, binary = os.path.join(directory, "ts_table.c"), os.path.join(directory, "ts_table")
    subprocess.run([os.environ["LANGC"], "-emit-c", "plugins/treesitter/tools/ts_table.m31", "--out", source], cwd=ROOT, check=True)
    names = subprocess.run(["bash", "-c", '. "$M31_ROOT/runtime/arch.sh"; echo "$RT_REACTOR_C $RT_CTX_ASM"'],
                           check=True, capture_output=True, text=True).stdout.split()
    runtime = ["runtime/rt.c", "runtime/scheduler.c"] + names
    subprocess.run(["cc", "-O2", "-ffp-contract=off", "-w", "-pthread", "-I", os.path.join(sdk, "runtime"), "-o", binary, source]
                   + [os.path.join(sdk, name) for name in runtime], check=True)
    return binary


def generate(directory):
    tool = build_tool(directory)
    parts = ["/* Generated by scripts/gen_treesitter.py from plugins/treesitter/grammars/. Do not edit.\n"
             " * For each language: grammar.json without its blanks, its LR tables (packed, see MEDX_treesitter_pack.m31) and its\n"
             " * query files. Sources, revisions and licences: docs/GRAMMAR-LICENCES.md and grammars/NOTICE.md. */\n\n",
             "pub const List<str> NAMES = [%s];\n\n" % ", ".join('"%s"' % name for name in LANGUAGES)]
    cases = []
    for name in LANGUAGES:
        source = os.path.join(PLUGIN, "grammars", name)
        table = os.path.join(directory, name + ".table")
        subprocess.run([tool, os.path.join(source, "grammar.json"), table], check=True)
        with open(os.path.join(source, "grammar.json"), encoding="utf-8") as handle:
            texts = {"grammar": json.dumps(json.load(handle), ensure_ascii=False, separators=(",", ":"))}
        with open(table, encoding="utf-8") as handle:
            texts["table"] = pack(handle.read())
        for kind in QUERIES:
            path = os.path.join(source, kind + ".scm")
            if os.path.exists(path):
                with open(path, encoding="utf-8") as handle:
                    texts[kind] = handle.read()
        print("%s: %s" % (name, ", ".join("%s %d" % (kind, len(text)) for kind, text in texts.items())), file=sys.stderr)
        for kind, text in texts.items():
            constant_name = "%s_%s" % (name.upper(), kind.upper())
            parts.append(constant(constant_name, text))
            cases.append('    if (name == "%s" && kind == "%s") {\n        return %s.join("");\n    }\n' % (name, kind, constant_name))
    parts.append('\n/// The text of `kind` ("grammar", "table", "highlights", "textobjects", "folds", "indents") of `name`; "" when there is none.\n'
                 "pub str text_of(str name, str kind) {\n" + "".join(cases) + '    return "";\n}\n')
    made = os.path.join(directory, "MEDX_treesitter_data.m31")
    with open(made, "w", encoding="utf-8") as handle:
        handle.write("".join(parts))
    subprocess.run([os.environ["LANGC"], "-fmt", made], check=True)
    with open(made, encoding="utf-8") as handle:
        return handle.read()


def main():
    if "M31_ROOT" not in os.environ or "LANGC" not in os.environ:
        sys.exit('gen_treesitter: run eval "$(./dev env)" first')
    with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as directory:
        text = generate(directory)
    if "--check" in sys.argv[1:]:
        with open(OUT, encoding="utf-8") as handle:
            if handle.read() != text:
                sys.exit("gen_treesitter: %s is out of date" % os.path.relpath(OUT, ROOT))
        return
    with open(OUT, "w", encoding="utf-8") as handle:
        handle.write(text)


if __name__ == "__main__":
    main()
