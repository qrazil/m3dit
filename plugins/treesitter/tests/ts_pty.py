#!/usr/bin/env python3
"""The treesitter plugin in a real m3 in a pty (plugins/treesitter/tests/test.sh runs it; needs pyte).

    python3 plugins/treesitter/tests/ts_pty.py ./m3 [--only NAME]

The first frame has the editor's own colours and the tree's follow (`ts_fallback`), a change is coloured anew, folds with
`foldmethod=expr`, the limits, `:TSInstall` of a grammar from a file:// mirror with `--rollback`, a broken download, a quit
in the middle of a parse. No network.
"""
import os
import shutil
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "tests"))
from e2e import Session, SCENARIOS, scenario  # noqa: E402

SCENARIOS.clear()   # e2e's own scenarios are not ours
C_TEXT = "struct item {\n    int size;\n};\n\nint total(struct item *it, int extra)\n{\n    int sum = it->size;\n    if (extra) {\n        sum += extra;\n    }\n    return sum;\n}\n"
# where the mirror has the files of the `groovy` grammar (MEDX_treesitter_install.m31); the files are those of json, a small grammar
GRAMMAR = "murtaza64/tree-sitter-groovy/86911590a8e46d71301c66468e5620d9faa5b6af/src/grammar.json"
QUERIES = "nvim-treesitter/nvim-treesitter/cf12346a3414fa1b06af75c79faebe7f76df080a/queries/groovy/"


def project():
    root = os.path.realpath(tempfile.mkdtemp(prefix="m3-ts-"))
    with open(os.path.join(root, "a.c"), "w") as handle:
        handle.write(C_TEXT)
    return root


def colour_at(session, needle, offset=0):
    """The foreground of the first cell of `needle` on the screen."""
    for row, line in enumerate(session.screen.display):
        col = line.find(needle)
        if col >= 0:
            return session.screen.buffer[row][col + offset].fg
    raise AssertionError("%r is not on the screen:\n%s" % (needle, session.text()))


def wait_until(session, check, what, timeout=5.0):
    end = time.time() + timeout
    while time.time() < end:
        if check():
            return
        session.pump(0.05)
    raise AssertionError(what + ":\n" + session.text())


@scenario
def ts_fallback(binary, root):
    """A long file: the first frame is lexical, then the field of the struct gets its own."""
    with open(os.path.join(root, "a.c"), "a") as handle:
        for number in range(1500):
            handle.write("int f%d(int x)\n{\n    return x + %d;\n}\n" % (number, number))
    s = Session(binary, root, ["a.c"])
    try:
        assert s.wait_for("struct item {"), s.text()
        # that `size` is a field and no variable only the tree knows
        before = colour_at(s, "size;")
        wait_until(s, lambda: colour_at(s, "size;") != before, "the tree's colours come")
        s.send(":PluginDisable treesitter\r", settle=0.4)
        assert colour_at(s, "size;") == before, "switched off: the editor's own colours"
    finally:
        s.close()


@scenario
def changes_are_coloured(binary, root):
    s = Session(binary, root, ["a.c"])
    try:
        assert s.wait_for("struct item {"), s.text()
        plain = colour_at(s, "= it", 2)
        wait_until(s, lambda: colour_at(s, "size;") != plain, "parsed")
        s.send("Ostruct other {\rint q;\r};\x1b", settle=0.3)
        wait_until(s, lambda: colour_at(s, "q;") != plain, "the new struct is coloured")
        assert colour_at(s, "size;") != plain, "and the old one still"
        s.send(":set notreesitter_highlight\r", settle=0.6)
        assert colour_at(s, "q;") == plain, "the option takes the colours away"
    finally:
        s.close()


@scenario
def folds(binary, root):
    s = Session(binary, root, ["a.c"])
    try:
        assert s.wait_for("struct item {"), s.text()
        s.send(":set foldmethod=expr\r", settle=0.5)
        s.send("zM", settle=0.4)
        assert "int sum" not in s.text() and "int size" not in s.text(), "zM closes the function and the struct:\n" + s.text()
        s.send("zR", settle=0.4)
        assert "int sum" in s.text(), "zR opens them:\n" + s.text()
        s.send(":8\rzc", settle=0.4)
        assert "sum += extra" not in s.text() and "return sum" in s.text(), "zc closes the if:\n" + s.text()
        s.send("zo", settle=0.4)
        assert "sum += extra" in s.text(), "zo:\n" + s.text()
    finally:
        s.close()


@scenario
def limits(binary, root):
    s = Session(binary, root, ["a.c"])
    try:
        assert s.wait_for("struct item {"), s.text()
        plain = colour_at(s, "= it", 2)
        wait_until(s, lambda: colour_at(s, "size;") != plain, "parsed")
        s.send(":set treesitter_maxfile=10\r", settle=0.2)
        s.send("Goint z;\x1b", settle=0.5)
        assert colour_at(s, "size;") == plain, "too large: the editor's own colours"
        s.send(":TSInfo\r", settle=0.4)
        assert "treesitter_maxfile" in s.text(), s.text()
    finally:
        s.close()


def mirror(root):
    base = os.path.join(root, "mirror")
    here = os.path.join(HERE, "..", "grammars", "json")
    for path, name in ((GRAMMAR, "grammar.json"), (QUERIES + "highlights.scm", "highlights.scm"),
                       (QUERIES + "folds.scm", "folds.scm"), (QUERIES + "indents.scm", "indents.scm")):
        full = os.path.join(base, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        shutil.copy(os.path.join(here, name), full)
    return base


@scenario
def install_and_rollback(binary, root):
    base = mirror(root)
    data = os.path.join(root, "data")
    home = os.path.join(data, "m3", "grammars", "groovy")
    with open(os.path.join(root, "x.groovy"), "w") as handle:
        handle.write("{\"alpha\": [1, true]}\n")
    s = Session(binary, root, ["x.groovy"], env={"XDG_DATA_HOME": data})
    try:
        assert s.wait_for("alpha"), s.text()
        plain = colour_at(s, "alpha")
        s.send(":TSInstall nosuch\r", settle=0.3)
        assert "no grammar for nosuch" in s.text(), s.text()
        s.send(":TSInstall c\r", settle=0.3)
        assert "c is built in" in s.text(), s.text()
        s.send(":set treesitter_source=file://%s\r" % base, settle=0.2)
        s.send(":TSInstall groovy\r", settle=0.2)
        wait_until(s, lambda: os.path.exists(os.path.join(home, "table.txt")), "installed", 20)
        wait_until(s, lambda: colour_at(s, "alpha") != plain, "the open buffer is coloured")
        s.send(":TSInfo\r", settle=0.4)
        assert "Installed     groovy" in s.text(), s.text()
        s.send("q", settle=0.2)
        s.send(":TSInstall --rollback\r", settle=0.5)
        assert not os.path.exists(home), "taken back"
        assert colour_at(s, "alpha") == plain, "and its colours"
        s.send(":TSInstall --rollback\r", settle=0.5)
        assert os.path.exists(os.path.join(home, "table.txt")), "a second time brings it again"
        # a file is missing: nothing changes
        os.remove(os.path.join(base, QUERIES + "folds.scm"))
        s.send(":TSUpdate\r", settle=1.0)
        assert "nothing is installed" in s.text(), s.text()
        assert os.path.exists(os.path.join(home, "table.txt")), "the installed one stays"
        assert not os.path.exists(os.path.join(data, "m3", "grammars", ".new")), "nothing is left behind"
    finally:
        s.close()


@scenario
def broken_grammar(binary, root):
    """An installed grammar that cannot be read: one message, and the text as without a plugin."""
    data = os.path.join(root, "data")
    home = os.path.join(data, "m3", "grammars", "groovy")
    os.makedirs(home)
    for name in ("grammar.json", "table.txt"):
        with open(os.path.join(home, name), "w") as handle:
            handle.write("{}")
    with open(os.path.join(root, "x.groovy"), "w") as handle:
        handle.write("alpha beta\n")
    s = Session(binary, root, ["x.groovy"], env={"XDG_DATA_HOME": data})
    try:
        assert s.wait_for("alpha"), s.text()
        s.send(":\x1b", settle=0.8)
        assert "treesitter: groovy:" in s.text(), "it is said:\n" + s.text()
        s.send("ogamma\x1b", settle=0.4)
        assert "gamma" in s.text(), s.text()
    finally:
        s.close()


@scenario
def quit_during_a_parse(binary, root):
    with open(os.path.join(root, "a.c"), "a") as handle:
        for number in range(8000):
            handle.write("int f%d(int x)\n{\n    return x + %d;\n}\n" % (number, number))
    s = Session(binary, root, ["a.c"])
    assert s.wait_for("struct item {"), s.text()
    began = time.time()
    os.write(s.master, b":q!\r")
    while s.proc.poll() is None and time.time() - began < 5:
        s.pump(0.02)
    took = time.time() - began
    code = s.proc.poll()
    os.close(s.master)
    assert code == 0, "the editor ends (%s)" % code
    assert took < 1.0, "and at once: %.2f s" % took


def main():
    binary = os.path.abspath(sys.argv[1])
    only = sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else None
    failed = 0
    for name, run in SCENARIOS.items():
        if only and name != only:
            continue
        root = project()
        try:
            run(binary, root)
            print("ok " + name)
        except AssertionError as problem:
            failed += 1
            print("FAIL %s: %s" % (name, problem))
        finally:
            shutil.rmtree(root, ignore_errors=True)
    print("ts_pty: %d scenarios, %d failed" % (len(SCENARIOS) if not only else 1, failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
