#!/usr/bin/env python3
"""Regenerate the grammars built into the `treesitter` plugin: plugins/treesitter/MEDX_treesitter_data.m31 (the list) and
plugins/treesitter/data/MEDX_tsdata_LANG.m31 (one for each language).

    eval "$(./dev env)"; heavy --mem 2G -- python3 scripts/gen_treesitter.py            rewrite the files
    ...                  heavy --mem 2G -- python3 scripts/gen_treesitter.py --check    exit 1 when one is out of date
    python3 scripts/gen_treesitter.py --copy GROVE LANG...     fetch the files of languages from tests/data of a grove checkout

Input: plugins/treesitter/grammars/LANG/ (grammar.json and the query files; revisions in docs/GRAMMAR-LICENCES.md). grove
builds the LR tables of each grammar (plugins/treesitter/tools/ts_table.m31: about 2 s for C, a minute for typescript) and this
script packs them: grove's own table text of C is 4 MB, the packed one a tenth of that. grove's tables are kept in
tmp/ts-tables, by grammar and grove pin, so a second run builds only what changed.
Run it after a change of a grammar, a query file or the grove pin in `deps`. Needs M31_ROOT, LANGC, cc.
To add a language: --copy it, put its name in LANGUAGES, run this.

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
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLUGIN = os.path.join(ROOT, "plugins", "treesitter")
TABLES = os.path.join(ROOT, "tmp", "ts-tables")
LANGUAGES = ["java", "python", "javascript", "typescript", "tsx", "m31", "c", "cpp", "lua", "json", "yaml", "toml", "markdown",
             "markdown_inline", "c_sharp", "go", "rust", "sql", "bash", "html", "css", "xml", "ini", "dockerfile", "make", "diff"]
QUERIES = ["highlights", "textobjects", "folds", "indents", "injections"]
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


def table_of(name, directory):
    """grove's table text of a language, built or from the last run."""
    grammar = os.path.join(PLUGIN, "grammars", name, "grammar.json")
    with open(os.path.join(ROOT, "deps"), encoding="utf-8") as handle:
        pin = re.search(r"^grove \S+ (\S+)", handle.read(), re.M).group(1)
    with open(grammar, "rb") as handle:
        mark = hashlib.sha256(pin.encode() + handle.read()).hexdigest()[:16]
    kept = os.path.join(TABLES, "%s-%s" % (name, mark))
    if not os.path.exists(kept):
        tool = os.path.join(directory, "ts_table")
        if not os.path.exists(tool):
            build_tool(directory)
        made = os.path.join(directory, name + ".table")
        began = time.time()
        subprocess.run([tool, grammar, made], check=True)
        print("%s: tables in %.1f s" % (name, time.time() - began), file=sys.stderr)
        os.makedirs(TABLES, exist_ok=True)
        shutil.move(made, kept)
    with open(kept, encoding="utf-8") as handle:
        return handle.read()


def formatted(directory, name, text):
    made = os.path.join(directory, name)
    with open(made, "w", encoding="utf-8") as handle:
        handle.write(text)
    subprocess.run([os.environ["LANGC"], "-fmt", made], check=True)
    with open(made, encoding="utf-8") as handle:
        return handle.read()


def generate(directory):
    """path in the plugin's folder -> text"""
    files = {}
    for name in LANGUAGES:
        source = os.path.join(PLUGIN, "grammars", name)
        with open(os.path.join(source, "grammar.json"), encoding="utf-8") as handle:
            texts = {"grammar": json.dumps(json.load(handle), ensure_ascii=False, separators=(",", ":"))}
        table = table_of(name, directory)
        texts["table"] = pack(table)
        for kind in QUERIES:
            path = os.path.join(source, kind + ".scm")
            if os.path.exists(path):
                with open(path, encoding="utf-8") as handle:
                    texts[kind] = handle.read()
        print("%s: grove's table %d, %s" % (name, len(table), ", ".join("%s %d" % (kind, len(text)) for kind, text in texts.items())), file=sys.stderr)
        parts = ["/* Generated by scripts/gen_treesitter.py from plugins/treesitter/grammars/%s/. Do not edit.\n"
                 " * grammar.json without its blanks, its LR tables (packed, see MEDX_treesitter_pack.m31) and its query files.\n"
                 " * Sources, revisions and licences: docs/GRAMMAR-LICENCES.md and grammars/NOTICE.md. */\n\n" % name]
        cases = []
        for kind, text in texts.items():
            parts.append(constant(kind.upper(), text))
            cases.append('    if (kind == "%s") {\n        return %s.join("");\n    }\n' % (kind, kind.upper()))
        parts.append("\n/// The text of `kind`; \"\" when there is none.\npub str text_of(str kind) {\n" + "".join(cases) + '    return "";\n}\n')
        module = "MEDX_tsdata_%s" % name
        files["data/%s.m31" % module] = formatted(directory, module + ".m31", "".join(parts))
    cases = ['    if (name == "%s") {\n        return MEDX_tsdata_%s.text_of(kind);\n    }\n' % (name, name) for name in LANGUAGES]
    files["MEDX_treesitter_data.m31"] = formatted(
        directory, "MEDX_treesitter_data.m31",
        "/* Generated by scripts/gen_treesitter.py. Do not edit. The grammars built into m3, one module for each in data/. */\n\n"
        + "".join("import plugins.treesitter.data.MEDX_tsdata_%s;\n" % name for name in LANGUAGES)
        + "\npub const List<str> NAMES = [%s];\n\n" % ", ".join('"%s"' % name for name in LANGUAGES)
        + '/// The text of `kind` ("grammar", "table", %s) of `name`; "" when there is none.\n' % ", ".join('"%s"' % kind for kind in QUERIES)
        + "pub str text_of(str name, str kind) {\n" + "".join(cases) + '    return "";\n}\n')
    return files


def copy(grove, names):
    data = os.path.join(grove, "tests", "data")
    for name in names:
        target = os.path.join(PLUGIN, "grammars", name)
        os.makedirs(target, exist_ok=True)
        for file in ("grammar.json", "LICENSE"):
            shutil.copyfile(os.path.join(data, name, file), os.path.join(target, file))
        for kind in QUERIES:
            source = os.path.join(data, "queries", "" if kind == "highlights" else kind, name + ".scm")
            if os.path.exists(source):
                shutil.copyfile(source, os.path.join(target, kind + ".scm"))


def main():
    if "--copy" in sys.argv[1:]:
        at = sys.argv.index("--copy")
        copy(sys.argv[at + 1], sys.argv[at + 2:])
        return
    if "M31_ROOT" not in os.environ or "LANGC" not in os.environ:
        sys.exit('gen_treesitter: run eval "$(./dev env)" first')
    with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as directory:
        files = generate(directory)
    os.makedirs(os.path.join(PLUGIN, "data"), exist_ok=True)
    for name, text in files.items():
        path = os.path.join(PLUGIN, name)
        known = ""
        if os.path.exists(path):
            with open(path, encoding="utf-8") as handle:
                known = handle.read()
        if known == text:
            continue
        if "--check" in sys.argv[1:]:
            sys.exit("gen_treesitter: %s is out of date" % os.path.relpath(path, ROOT))
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)


if __name__ == "__main__":
    main()
