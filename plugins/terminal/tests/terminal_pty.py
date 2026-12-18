#!/usr/bin/env python3
"""The terminal plugin in a real m3 in a pty (plugins/terminal/tests/test.sh runs it; needs pyte).

    python3 plugins/terminal/tests/terminal_pty.py ./m3 [--only NAME]

The float (`:Term` toggles it, CTRL-\\ CTRL-Q hides it, CTRL-\\ CTRL-N gives the keys back), the splits (`:Term bottom`,
`:Term right`), one floating terminal per project (a file of another repository gets its own shell, started at that
repository's root), `:Terms`, `:TermSend`, and the editor's keys during a flood. The numbers under a flood are
bench/termbench.py's (budgets in bench/budgets.toml); here only "keys reach the editor in time".
"""
import os
import re
import shutil
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "tests"))
from e2e import Session, SCENARIOS, scenario  # noqa: E402

SCENARIOS.clear()   # e2e's own scenarios are not ours
SHELL_ENV = {"SHELL": "/bin/sh", "PS1": "$ "}


def project():
    root = tempfile.mkdtemp(prefix="m3-term-")
    with open(os.path.join(root, "a.txt"), "w") as handle:
        handle.write("one\ntwo\nthree\n")
    return root


@scenario
def float_toggle_and_send(binary, root):
    s = Session(binary, root, ["a.txt"], env=SHELL_ENV)
    try:
        assert s.wait_for("one"), s.text()
        s.send(":Term\r", settle=1.0)
        s.send("echo flo_$((6*7))\r", settle=0.8)
        assert s.wait_for("flo_42"), "the float terminal shows the output:\n" + s.text()
        assert "term://" in s.text() or "/bin/sh" in s.text(), "the float has a title:\n" + s.text()
        # CTRL-\ CTRL-Q hides the float; the shell keeps running
        s.send("\x1c\x11", settle=0.5)
        assert "flo_42" not in s.text(), "hidden:\n" + s.text()
        assert "one" in s.text(), s.text()
        # the same session comes back with its history
        s.send(":Term\r", settle=0.6)
        assert s.wait_for("flo_42"), "the session persists while hidden:\n" + s.text()
        # CTRL-\ CTRL-N gives the keys back to the editor; the float stays; <Space>t hides it
        s.send("\x1c\x0e", settle=0.4)
        s.send("ggix\x1b", settle=0.4)
        assert "flo_42" in s.text(), "the blurred float stays visible:\n" + s.text()
        s.send(" t", settle=0.5)
        assert "flo_42" not in s.text(), "the leader key hides it:\n" + s.text()
        # :Terms lists the sessions
        s.send(":Terms\r", settle=0.5)
        assert "term1" in s.text(), "the menu lists the terminal:\n" + s.text()
        s.send("\x1b", settle=0.3)
        # :TermSend writes the line to the terminal
        s.send("cc", settle=0.2)
        s.send("echo sent_$((1+1))\x1b", settle=0.3)
        s.send(":TermSend\r", settle=0.8)
        s.send(":Term\r", settle=0.8)
        assert s.wait_for("sent_2"), "the line was run by the shell:\n" + s.text()
    finally:
        s.close()


@scenario
def split_bottom_and_right(binary, root):
    s = Session(binary, root, ["a.txt"], env=SHELL_ENV)
    try:
        assert s.wait_for("one"), s.text()
        s.send(":Term bottom echo from_bottom\r", settle=1.0)
        assert s.wait_for("from_bottom"), s.text()
        assert "one" in s.text(), "the split keeps the text window:\n" + s.text()
        assert s.wait_for("[Process exited 0]"), "a command terminal ends with its program:\n" + s.text()
        # a split beside: the text and the terminal share rows
        s.send("\x1c\x0e", settle=0.2)
        s.send(":Term right echo from_right\r", settle=1.0)
        assert s.wait_for("from_right"), s.text()
        row = [line for line in s.screen.display if "from_right" in line]
        assert row and re.search(r"\S", row[0].split("from_right")[0]), "the terminal is beside another window:\n" + s.text()
    finally:
        s.close()


@scenario
def one_float_per_project(binary, root):
    """Two repositories in one m3: each file's `:Term` is its repository's shell, started at its root, kept while hidden."""
    for name in ("alpha", "beta"):
        os.makedirs(os.path.join(root, name, ".git"))
        with open(os.path.join(root, name, "f.txt"), "w") as handle:
            handle.write("in %s\n" % name)
    s = Session(binary, root, [os.path.join("alpha", "f.txt")], env=SHELL_ENV)
    try:
        assert s.wait_for("in alpha"), s.text()
        s.send(":Term\r", settle=1.0)
        s.send("echo A_$((40+2)) $(basename $PWD)\r", settle=0.6)
        assert s.wait_for("A_42 alpha"), "alpha's shell starts at alpha's root:\n" + s.text()
        s.send("\x1c\x11", settle=0.4)
        s.send(":e beta/f.txt\r", settle=0.5)
        assert s.wait_for("in beta"), s.text()
        s.send(":Term\r", settle=1.0)
        s.send("echo B_$((50+5)) $(basename $PWD)\r", settle=0.6)
        assert s.wait_for("B_55 beta"), "beta has its own shell at its root:\n" + s.text()
        assert "A_42" not in s.text(), "beta's float is not alpha's:\n" + s.text()
        s.send("\x1c\x11", settle=0.4)
        s.send(":e alpha/f.txt\r", settle=0.5)
        s.send(":Term\r", settle=0.8)
        assert s.wait_for("A_42 alpha"), "back in alpha, alpha's session with its history:\n" + s.text()
        assert "B_55" not in s.text(), "alpha's float is not beta's:\n" + s.text()
        s.send("\x1c\x0e", settle=0.3)
        s.send(":Terms\r", settle=0.5)
        assert "term1" in s.text() and "term2" in s.text(), "both sessions are listed:\n" + s.text()
        s.send("\x1b", settle=0.2)
    finally:
        s.close()


@scenario
def flood_keeps_editor_responsive(binary, root):
    """While `yes` floods a floating terminal, keys given back to the editor still move the cursor in time."""
    with open(os.path.join(root, "a.txt"), "w") as handle:
        handle.write("".join("line %d\n" % n for n in range(1, 200)))
    s = Session(binary, root, ["a.txt"], env=SHELL_ENV)
    try:
        assert s.wait_for("line 1"), s.text()
        s.send(":Term\r", settle=1.0)
        s.send("yes\r", settle=0.6)
        s.send("\x1c\x0e", settle=0.4)
        assert re.search(r"(?m)^.*\by\b.*\n.*\by\b", s.text()), "the flood is on screen:\n" + s.text()
        worst = 0.0
        for row in range(2, 22):
            started = time.monotonic()
            s.send("j", settle=0.0)
            seen = False
            while time.monotonic() - started < 3.0:
                s.pump(0.01)
                if (" %d:1 " % row) in s.text():
                    seen = True
                    break
            assert seen, "j did not move the cursor to row %d within 3 s during a flood:\n%s" % (row, s.text())
            worst = max(worst, time.monotonic() - started)
        assert worst < 1.5, "a key took %.2f s to reach the editor during a flood" % worst
    finally:
        s.close()


@scenario
def no_process_left_after_quit(binary, root):
    """Quitting m3 with a hidden float and a split running ends their shells (no leftover process)."""
    s = Session(binary, root, ["a.txt"], env=SHELL_ENV)
    try:
        assert s.wait_for("one"), s.text()
        s.send(":Term\r", settle=1.0)
        s.send("\x1c\x11", settle=0.3)
        s.send(":Term bottom\r", settle=1.0)
        s.send("\x1c\x0e", settle=0.3)
        children = child_pids(s.proc.pid)
        assert children, "the shells run under m3"
    finally:
        s.close()
    deadline = time.monotonic() + 3.0
    alive = []
    while time.monotonic() < deadline:
        alive = [pid for pid in children if is_alive(pid)]
        if not alive:
            break
        time.sleep(0.05)
    assert not alive, "processes left after quit: %s" % alive


def child_pids(pid):
    """The children of every thread of `pid` (a pty may be started from any of m3's threads)."""
    tasks = "/proc/%d/task" % pid
    if not os.path.isdir(tasks):
        return [0]   # no /proc (macOS): nothing to check
    found = []
    for task in os.listdir(tasks):
        try:
            with open(os.path.join(tasks, task, "children")) as handle:
                found += [int(one) for one in handle.read().split()]
        except OSError:
            pass
    return found


def is_alive(pid):
    if pid == 0:
        return False
    try:
        with open("/proc/%d/stat" % pid) as handle:
            return handle.read().split(")")[-1].split()[0] != "Z"
    except OSError:
        return False


def main():
    binary = os.path.abspath(sys.argv[1])
    only = sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else None
    failed = 0
    ran = 0
    for name, fn in SCENARIOS.items():
        if only and name != only:
            continue
        ran += 1
        root = project()
        try:
            fn(binary, root)
            print("ok   %s" % name)
        except AssertionError as error:
            failed += 1
            print("FAIL %s: %s" % (name, error))
        except Exception as error:  # noqa
            failed += 1
            print("FAIL %s: %r" % (name, error))
        finally:
            shutil.rmtree(root, ignore_errors=True)
    print("terminal_pty: %d scenarios, %d failed" % (ran, failed))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
