#!/usr/bin/env python3
"""Core features of m3 0.33.0 in a running m3 (a pty and the pyte emulator):

    python3 tests/cursors_pty.py M3_BINARY

cursors: <C-Down> makes cursors that show, typing goes in at each, one u takes it back, <C-n> selects the next match,
<Esc> leaves one cursor. reload: `:checktime!` reads every unmodified buffer again. documentation: with `pumkeys=blink`
CTRL-D hides and shows the panel beside the completion popup and J scrolls it (the server is plugins/lsp/tests/fake_lsp_complete.py).
"""
import os
import shutil
import sys
import tempfile

import plugins_pty as rig
from plugins_pty import Session, check

HERE = os.path.dirname(os.path.abspath(__file__))
DOWN = "\x1b[1;5B"
UP = "\x1b[1;5A"


def project(parent, name, files):
    root = os.path.realpath(os.path.join(parent, name))
    os.makedirs(root)
    for file, text in files.items():
        with open(os.path.join(root, file), "w") as handle:
            handle.write(text)
    return root


def shown(term, text):
    return text in term.text()


def cursors(binary, parent):
    # an empty keymap file: the keys of the `default` profile
    root = project(parent, "cursors", {"a.txt": "one red\ntwo red\nsix\nred redder\n", "empty.vim": ""})
    os.environ.update({name: os.path.join(root, name) for name in ("XDG_CONFIG_HOME", "XDG_STATE_HOME", "XDG_DATA_HOME", "XDG_CACHE_HOME")})
    term = Session(binary, root, keymap=os.path.join(root, "empty.vim"))
    term.type(":Profile default\r")

    def saved():
        term.type(":w\r")
        with open(os.path.join(root, "a.txt")) as handle:
            return handle.read()

    row = next(index for index, line in enumerate(term.screen.display) if "one red" in line)
    at = term.screen.display[row].index("one red")
    plain = term.screen.buffer[row][at + 1]
    term.type(DOWN + DOWN)
    check("cursors: the message counts them", shown(term, "3 cursors"), term.text())
    first, second = term.screen.buffer[row][at], term.screen.buffer[row + 1][at]
    check("cursors: the others show", all((cell.bg, cell.fg, cell.reverse) != (plain.bg, plain.fg, plain.reverse) for cell in (first, second)),
          "%r %r" % (first, plain))
    term.type("A!")
    end = term.screen.buffer[row][at + len("one red!")]
    check("cursors: one at the end of a line shows", (end.bg, end.reverse) != (plain.bg, plain.reverse), repr(end))
    term.type("\x1b")
    check("cursors: typed at each", saved() == "one red!\ntwo red!\nsix!\nred redder\n", term.text())
    term.type("\x1bu")
    check("cursors: one undo step", saved() == "one red\ntwo red\nsix\nred redder\n", term.text())
    term.type("gg0w\x0e\x0e\x0ecblue\x1b\x1b")
    check("cursors: the next matches", saved() == "one blue\ntwo blue\nsix\nblue redder\n", term.text())
    term.type("gg0Vj\x1bsI- \x1b\x1bx")
    check("cursors: one on each selected line, and Esc ends them", saved() == "- one blue\n-two blue\nsix\nblue redder\n", term.text())
    term.close()


def reload(binary, parent):
    root = project(parent, "reload", {"a.txt": "first\n", "b.txt": "second\n", "c.txt": "third\n"})
    term = Session(binary, root, files=("a.txt", "b.txt", "c.txt"))
    term.type(":b c.txt\rAmine\x1b:b a.txt\r")
    for file, text in (("a.txt", "fresh a\n"), ("b.txt", "fresh b\n"), ("c.txt", "fresh c\n")):
        with open(os.path.join(root, file), "w") as handle:
            handle.write(text)
    term.type(":checktime!\r")
    check("reload: the count", shown(term, "2 buffers reloaded, 1 with unsaved changes left alone"), term.text())
    check("reload: this buffer", shown(term, "fresh a"), term.text())
    term.type(":b b.txt\r")
    check("reload: another one", shown(term, "fresh b"), term.text())
    term.type(":b c.txt\r")
    check("reload: unsaved text stays", shown(term, "thirdmine"), term.text())
    term.close()


def documentation(binary, parent):
    root = project(parent, "docs", {"a.py": "\n"})
    term = Session(binary, root, files=("a.py",))
    term.type(":Lsp server python python3 %s\r" % os.path.join(HERE, "..", "plugins", "lsp", "tests", "fake_lsp_complete.py"))
    term.type(":set lspcomplete=auto pumkeys=blink\r:Lsp start\r", quiet=0.8)
    term.type("ihel", quiet=0.8)
    term.type("\n", quiet=0.8)
    open_text = term.text()
    term.type("\x04")
    hidden = term.text()
    check("documentation: CTRL-D hides the panel", len(hidden) < len(open_text) and "hel" in hidden, open_text + "\n" + hidden)
    term.type("\x04")
    check("documentation: and shows it", term.text() == open_text, term.text())
    term.type("J")
    check("documentation: J is not typed while it shows", "helJ" not in term.text(), term.text())
    term.type("K")
    check("documentation: K goes back up", term.text() == open_text, term.text())
    term.close()


def main():
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    parent = tempfile.mkdtemp(prefix="m3cur")
    try:
        for scenario in (cursors, reload, documentation):
            scenario(os.path.abspath(sys.argv[1]), parent)
    finally:
        shutil.rmtree(parent, ignore_errors=True)
    print("cursors_pty: %d checks, %d failed" % (rig.checks, len(rig.failures)))
    return 1 if rig.failures else 0


if __name__ == "__main__":
    sys.exit(main())
