#!/usr/bin/env python3
"""The bugs that test rounds 4 and 5 found in the treesitter plugin, one scenario each, in a real m3 in a pty (needs pyte).

    python3 plugins/treesitter/tests/ts_regress.py ./m3 [--only NAME]
    python3 plugins/treesitter/tests/ts_regress.py ./m3 --fuzz FILE... [--minutes N | --sessions N] [--seed S] [--session K]

tests/test.sh runs the scenarios and a few sessions of --fuzz with a fixed seed. Memory is read from /proc (Linux).

--fuzz types random edits into copies of FILE, undoes all of them and compares the colours with those of a fresh m3 on the same file;
half of the sessions compare the edited text instead ("edited"): there a broken text may be read in two ways, look before you
report it. Whole, valid source files of 200 to 2000 lines are the best input.
"""
import os
import random
import select
import shutil
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "tests"))
from e2e import Session, SCENARIOS, scenario  # noqa: E402

SCENARIOS.clear()
# (a language server that is installed would add signs and colours)
ENV = {"M3_NO_ANIM": "1", "PATH": "/nonexistent"}
# (the column of line numbers keeps the width it once had)
SAME_VIEW = "\x1b\x1b:noh\r:set nobufferline nofoldenable nonumber norelativenumber\r"


def write(root, name, text):
    with open(os.path.join(root, name), "w", encoding="utf-8") as handle:
        handle.write(text)


def rss_mb(session):
    with open("/proc/%d/status" % session.proc.pid) as handle:
        return next(int(line.split()[1]) for line in handle if line.startswith("VmRSS")) / 1024


def cpu_seconds(session):
    with open("/proc/%d/stat" % session.proc.pid) as handle:
        fields = handle.read().rsplit(")", 1)[1].split()
    return (int(fields[11]) + int(fields[12])) / os.sysconf("SC_CLK_TCK")


def info(session):
    session.send(":TSInfo\r", settle=0.3)
    line = next((line for line in session.text().split("\n") if "This buffer" in line), "")
    session.send("q", settle=0.1)
    return line.partition("This buffer")[2].strip(" │")


def wait_parsed(session, timeout=8.0):
    end = time.time() + timeout
    while time.time() < end:
        if ": parsed" in info(session):
            return True
    return False


def cells(session, first_line):
    """The text cells of the screen with `first_line` on top: character, colour and style."""
    session.send(SAME_VIEW + ":%d\rzt0" % first_line, settle=0.8)
    return [[(cell.data, cell.fg if cell.data != " " else "", cell.bold) for cell in (session.screen.buffer[row][col] for col in range(session.screen.columns))]
            for row in range(session.screen.lines - 2)]


def differences(one, other):
    return ["%s: %s, fresh %s" % ("".join(cell[0] for cell in left)[:50].rstrip(), next(a for a, b in zip(left, right) if a != b), next(b for a, b in zip(left, right) if a != b))
            for left, right in zip(one, other) if left != right]


def stale(session, binary, root, name, first_lines):
    """What a fresh m3 on the same text shows in other colours."""
    folder = os.path.join(root, "fresh")
    os.makedirs(folder, exist_ok=True)
    session.send("\x1b:w! fresh/%s\r" % name, settle=0.4)
    fresh = Session(binary, folder, [name], env=ENV)
    try:
        assert wait_parsed(fresh), fresh.text()
        found = []
        for line in first_lines:
            found += differences(cells(session, line), cells(fresh, line))
        return found
    finally:
        fresh.close()


MARKDOWN = "# Title\n\n" + "".join("Text `x` %s\n\n```%s\n%s\n```\n\n" % (name, name, text) for name, text in (
    ("python", "def f(x):\n    return f\"{x}\" + 'a'  # c"), ("js", "const a = (x) => `b ${x}`; // c"), ("bash", "if [ -n \"$x\" ]; then echo a; fi # c"),
    ("rust", "fn f(x: &str) -> u8 { x.len() as u8 } // c"), ("json", "{\"a\": [1, true, null]}"), ("yaml", "a:\n  - b: 'c' # d"),
    ("sql", "SELECT a, count(*) FROM b WHERE c = 'd';")))


@scenario
def no_stale_colours_in_markdown(binary, root):
    """R4: three edits, all undone, and two rows have the colours of others until :e!."""
    write(root, "a.md", MARKDOWN)
    s = Session(binary, root, ["a.md"], env=ENV)
    try:
        assert wait_parsed(s), s.text()
        for keys in ("ggOnew para\r\r```c\rint q;\x1b", "gg/```json\r4dd5jp", "20u"):
            s.send(keys, settle=0.6)
        found = stale(s, binary, root, "a.md", [1, 20])
        assert not found, "\n".join(found)
    finally:
        s.close()


def lock_file(count):
    return ["lockfileVersion: '6.0'", "", "packages:", ""] + [line for number in range(count) for line in (
        "  /@scope/package-%d@1.%d.0:" % (number, number), "    resolution: {integrity: sha512-fa46+tv1Ak0UP%dxx==}" % number, "    engines: {node: '>=14'}",
        "    dependencies:", "      other-%d: 7.0.%d" % (number, number), "    dev: true", "")]


@scenario
def a_conflict_costs_little_memory(binary, root):
    """R4: a merge conflict in a lock file of 700 lines takes 80 MB more each second, without an end, also after :bd."""
    lines = lock_file(100)
    write(root, "lock.yaml", "\n".join(lines[:20] + ["<<<<<<< HEAD"] + lines[20:30] + ["======="] + lines[30:40] + [">>>>>>> branch"] + lines[40:]) + "\n")
    s = Session(binary, root, ["lock.yaml"], env=ENV)
    try:
        s.pump(6)
        used = rss_mb(s)
        assert used < 200, "%.0f MB after 6 s; %s" % (used, info(s))
    finally:
        s.close()


@scenario
def closed_during_a_parse(binary, root):
    """R4: a buffer that is closed while its tree is being made never gives its memory back (Treesitter.closed: the engine is away)."""
    write(root, "big.c", "".join("int f%d(int x)\n{\n    return x + %d;\n}\n" % (number, number) for number in range(8000)))
    s = Session(binary, root, ["x.txt"], env=ENV)
    try:
        s.pump(0.5)
        used = []
        for _ in range(10):
            s.send(":e big.c\r", settle=0.03)
            s.send(":bd!\r", settle=0.8)
            used.append(rss_mb(s))
        assert used[9] - used[2] < 30, "MB after each: " + " ".join("%.0f" % one for one in used)
    finally:
        s.close()


@scenario
def far_windows_are_idle(binary, root):
    """R4: two windows on one buffer more than MOST_ROWS apart ask for each other's rows for ever, and one has no tree colours."""
    write(root, "a.c", "".join("int f%d(int x)\n{\n    return x + %d;\n}\n" % (number, number) for number in range(1200)))
    s = Session(binary, root, ["a.c"], env=ENV)
    try:
        assert wait_parsed(s), s.text()
        s.send(":split\r4000Gzt", settle=1.5)
        before = cpu_seconds(s)
        s.pump(3)
        used = cpu_seconds(s) - before
        assert used < 0.3, "%.2f s of processor time in 3 idle seconds" % used
    finally:
        s.close()


@scenario
def the_filetype_can_be_set(binary, root):
    """R4: README.md says the detection follows :set syntax=; the tree does not, and :set filetype= does nothing at all."""
    write(root, "notes", "local a = 1\nlocal b = \"c\"\n")
    s = Session(binary, root, ["notes"], env=ENV)
    try:
        s.pump(0.5)
        problems = []
        for command in ("set filetype=lua", "set syntax=lua"):
            s.send(":%s\r" % command, settle=0.8)
            if not info(s).startswith("lua"):
                problems.append(":%s: %s" % (command, info(s)))
        assert not problems, "\n".join(problems)
    finally:
        s.close()


@scenario
def indent_aligns_and_leaves_comments(binary, root):
    """R4: `=` takes one blank from the ` *` of a comment, and arguments below a bracket are not aligned (indent.align)."""
    text = "/**\n * A comment.\n */\nint f(int a)\n{\n    g(a,\n      a);\n    return a;\n}\n"
    write(root, "a.c", text)
    s = Session(binary, root, ["a.c"], env=ENV)
    try:
        assert wait_parsed(s), s.text()
        s.send(":set sw=4 et\rgg=G:w\r", settle=0.8)
        with open(os.path.join(root, "a.c")) as handle:
            assert handle.read() == text, open(os.path.join(root, "a.c")).read()
    finally:
        s.close()


@scenario
def equal_sign_keeps_what_it_does_not_know(binary, root):
    """R4: `=` moved the lines of languages without rules for indents, and css inside html."""
    problems = []
    for name, text in (("Makefile", "all: a b\n\techo one \\\n\t  two\n"), ("a.sh", "if a; then\n   b\nfi\n"), ("a.md", "# A\n\n* one\n  two\n\n      code\n"),
                       ("a.html", "<html>\n    <style>\n      p {\n        color: red;\n      }\n    </style>\n</html>\n")):
        write(root, name, text)
        s = Session(binary, root, [name], env=ENV)
        try:
            assert wait_parsed(s), s.text()
            s.send(":set sw=4 et\rgg=G:w\r", settle=0.8)
            with open(os.path.join(root, name)) as handle:
                got = handle.read()
            if got != text:
                problems.append("%s:\n%s" % (name, got))
        finally:
            s.close()
    assert not problems, "\n".join(problems)


@scenario
def equal_sign_is_quick(binary, root):
    """R4: `=` parses the text again for every row whose blanks change or for which indents.scm has no opinion, on the key path."""
    problems = []
    for name, text in (("Makefile", "".join("t%d: a\n\techo %d\n\techo b\n\n" % (number, number) for number in range(120))),
                       ("a.py", "".join("def f%d(a):\n  if a:\n    b = [a,\n      1]\n  return a\n\n" % number for number in range(120)))):
        write(root, name, text)
        s = Session(binary, root, [name], env=ENV)
        try:
            assert wait_parsed(s), s.text()
            began = time.time()
            s.send("gg=G:w! done\r", settle=0.02)
            while not os.path.exists(os.path.join(root, "done")) and time.time() - began < 20:
                s.pump(0.02)
            took = time.time() - began
            if took > 0.5:
                problems.append("%s: %.1f s for %d lines" % (name, took, text.count("\n")))
        finally:
            s.close()
            if os.path.exists(os.path.join(root, "done")):
                os.remove(os.path.join(root, "done"))
    assert not problems, "\n".join(problems)


@scenario
def enter_does_not_wait_for_a_parse(binary, root):
    """R4: Enter parses the change on the editor's thread (Treesitter.is_parsed_again), with no limit."""
    write(root, "a.py", "".join("def f%d(a):\n    if a:\n        b = [a, \"%d\"]\n    return a\n\n\n" % (number, number) for number in range(800)))
    s = Session(binary, root, ["a.py"], env=ENV)
    try:
        assert wait_parsed(s), s.text()
        waits = []
        for line in (1000, 2000, 3000):
            s.send("\x1b:%d\ro" % line, settle=0.4)
            for word in ("foo(bar", "{", "x = \"a", "}", "y"):
                s.send(word, settle=0.03)
                began = time.perf_counter()
                os.write(s.master, b"\r")
                select.select([s.master], [], [], 10)
                waits.append((time.perf_counter() - began) * 1000)
                s.pump(0.05)
        waits.sort()
        assert waits[-1] < 50, "Enter: median %.0f ms, longest %.0f ms" % (waits[len(waits) // 2], waits[-1])
    finally:
        s.close()


@scenario
def injections_in_two_windows(binary, root):
    """R5: an injection that two windows show (the shell of a long RUN) lost its colours in one of them after a change."""
    script = "".join("function f%d(a) {\n  return `x${a}` + %d; // c\n}\n" % (number, number) for number in range(60))
    hosts = {"Dockerfile": "FROM a\nRUN set -e; \\\n" + "".join("    apt-get install -y a%d && rm -rf /b; \\\n" % number for number in range(180)) + "    true\n",
             "Makefile": "all: a\n" + "".join("\techo $(a%d) \"b\" && for i in a; do rm $$i; done; \\\n" % number for number in range(180)) + "\ttrue\n",
             "a.md": MARKDOWN * 5, "a.html": "<html>\n<script>\n" + script + "</script>\n</html>\n",
             "a.js": "/**\n" + " * @param {string} a the *thing*\n" * 180 + " */\n" + script}
    problems = []
    for name, text in hosts.items():
        screens = []
        for is_edited in (True, False):
            write(root, name, text)
            s = Session(binary, root, [name], rows=44, env=ENV)
            try:
                assert wait_parsed(s), s.text()
                s.send(SAME_VIEW + ":split\r:46\rzt0\x17w:98\rzt0", settle=1.0)
                if is_edited:
                    s.send(">>:w!\r", settle=0.8)
                    with open(os.path.join(root, name), encoding="utf-8") as handle:
                        text = handle.read()
                s.send(":noh\r", settle=0.3)
                screens.append([[(cell.data, cell.fg if cell.data != " " else "") for cell in (s.screen.buffer[row][col] for col in range(s.screen.columns))]
                                for row in range(s.screen.lines - 2)])
            finally:
                s.close()
        problems += [name + ": " + found for found in differences(screens[0], screens[1]) if name not in found]
    assert not problems, "%d rows: %s" % (len(problems), "\n".join(problems[:6]))


@scenario
def text_does_not_depend_on_the_pace(binary, root):
    """R5: lines that a count, `.` or a macro opens, and `=` right after the start, had the plain rule's indent when typed fast."""
    text = "".join("def f%d(a):\n    if a:\n        b = [a,\n             1]\n    return a\n\n\n" % number for number in range(150))
    problems = []
    for keys in ("10ox = 1\x1b", "ox = 1\x1bj.j.j.j.j.j.j.", "qaofoo()\x1bjq12@a", "gg=G"):
        made = []
        for is_slow in (True, False):
            write(root, "a.py", text)
            s = Session(binary, root, ["a.py"], env=ENV)
            try:
                if is_slow or keys != "gg=G":
                    assert wait_parsed(s), s.text()
                s.send(":524\r", settle=0.3)
                # (the first line of its own accord: a typed one waits 5 ms at most)
                head = keys.index("\x1b") + 1 if keys.startswith("ox") else 0
                s.send(keys[:head], settle=0.6)
                for part in (keys[head:].replace(".j", ".|j").split("|") if is_slow else [keys[head:]]):
                    s.send(part, settle=0.6 if is_slow else 0)
                s.send("\x1b:w! done\r", settle=1.5)
                with open(os.path.join(root, "done")) as handle:
                    made.append(handle.read())
                os.remove(os.path.join(root, "done"))
            finally:
                s.close()
        if made[0] != made[1]:
            problems.append("%r: %d lines differ" % (keys, sum(one != other for one, other in zip(made[0].split("\n"), made[1].split("\n")))))
    assert not problems, "\n".join(problems)


@scenario
def equal_sign_says_when_it_goes_by_the_plain_rule(binary, root):
    """R5: `=` in a file without a tree used the plain rule and said nothing."""
    write(root, "a.py", "def f(a):\n    return a\n")
    s = Session(binary, root, ["a.py"], env=ENV)
    try:
        s.send(":set treesitter_maxfile=10\rox\x1b", settle=0.8)
        s.send("gg=G", settle=0.5)
        assert "plain rule" in s.text(), s.text()
    finally:
        s.close()


# ------------------------------------------------------------------ --fuzz

MOVES = ["j", "k", "w", "b", "e", "0", "$", "5j", "7k", "gg", "G", "}", "{", "%", "\x04", "\x15", "zz", "zt", "10G", "50%"]
EDITS = ["dd", "x", "J", "3J", "yyp", "dw", "D", "p", "P", "u", "u", "\x12", ">>", "<<", "==", ".", "daf", "dif", "ggVGp", "cwzz\x1b", "~", "V3jd", "\x16jjx",
         "\x16jI#\x1b", "=ap", "dG", "dgg", "O\x1b", "o\x1b", "xp", "ci(q\x1b", "ci\"q\x1b", "5dd", "9p"]
WORDS = ["foo(bar, 1);", "/* c */", "\"str\"", "'", "\"", "{", "}", "(", "[", "]", ")", "// x", "#", "<a>", "</a>", "`", "```", "---", "end", "=", "<<EOF", "\\", "/*", "*/",
         "${", "\u6f22\u00e9", "\U0001f600", ":", ";"]


def fuzz_session(binary, seed, number, paths):
    rng = random.Random("%d/%d" % (seed, number))
    path = rng.choice(paths)
    name = os.path.basename(path)
    root = os.path.realpath(tempfile.mkdtemp(prefix="m3-ts-"))
    shutil.copy(path, os.path.join(root, name))
    with open(path, encoding="utf-8", errors="replace") as handle:
        lines = handle.read().split("\n")
    typed = []
    s = Session(binary, root, [name], env=dict(ENV, SHELL="/bin/false"))
    try:
        s.pump(rng.choice([0.05, 0.3, 0.6]))
        for _ in range(rng.randint(5, 40)):
            kind = rng.random()
            if kind < 0.3:
                keys = rng.choice(MOVES)
            elif kind < 0.7:
                keys = rng.choice(EDITS)
            elif kind < 0.88:
                keys = rng.choice("oOiaA") + "".join(rng.choice(WORDS) + rng.choice(["\r", " ", ""]) for _ in range(rng.randint(1, 5))) + "\x1b"
            else:
                keys = "i\x1b[200~" + "\n".join(rng.sample(lines, min(len(lines), rng.randint(1, 40)))) + "\x1b[201~\x1b"
            typed.append(keys)
            s.send(keys, settle=rng.choice([0, 0.02, 0.1, 0.3]))
            if s.proc.poll() is not None:
                return "it ended with status %s" % s.proc.poll(), name, typed
        is_undone = number % 2 == 0
        s.send("\x1b\x1b" + ("999u" if is_undone else ""), settle=1.0)
        if rss_mb(s) > 700:
            return "%.0f MB" % rss_mb(s), name, typed
        found = stale(s, binary, root, name, [1, max(1, len(lines) // 2), max(1, len(lines) - 20)])
        if found:
            return "%s, %d rows: %s" % ("undone" if is_undone else "edited", len(found), "; ".join(found[:3])), name, typed
        return "", name, typed
    except AssertionError:
        return "no tree after 8 s, %.0f MB" % rss_mb(s), name, typed
    finally:
        s.proc.kill()
        s.proc.wait()
        os.close(s.master)
        shutil.rmtree(root, ignore_errors=True)


def argument(name, default):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


def fuzz(binary):
    start = sys.argv.index("--fuzz") + 1
    stop = next((at for at in range(start, len(sys.argv)) if sys.argv[at].startswith("--")), len(sys.argv))
    seed, only = int(argument("--seed", "1")), argument("--session", None)
    end = time.time() + 60 * float(argument("--minutes", "1"))
    most = int(argument("--sessions", "0"))
    number, failed = int(only or 0), 0
    while True:
        wrong, name, typed = fuzz_session(binary, seed, number, sys.argv[start:stop])
        if wrong:
            failed += 1
            print("FAIL %s (--seed %d --session %d): %s\n  keys: %r" % (name, seed, number, wrong, typed), flush=True)
        number += 1
        if only is not None or (number >= most if most else time.time() >= end):
            break
    print("ts_regress --fuzz: %d sessions, %d failed" % (1 if only is not None else number, failed))
    return 1 if failed else 0


def main():
    binary = os.path.abspath(sys.argv[1])
    if "--fuzz" in sys.argv:
        return fuzz(binary)
    only = argument("--only", None)
    failed = 0
    for name, run in SCENARIOS.items():
        if only and name != only:
            continue
        root = os.path.realpath(tempfile.mkdtemp(prefix="m3-ts-"))
        try:
            run(binary, root)
            print("ok " + name)
        except AssertionError as problem:
            failed += 1
            print("FAIL %s: %s" % (name, problem))
        finally:
            shutil.rmtree(root, ignore_errors=True)
    print("ts_regress: %d scenarios, %d failed" % (len(SCENARIOS) if not only else 1, failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
