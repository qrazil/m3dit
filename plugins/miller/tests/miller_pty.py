#!/usr/bin/env python3
"""The miller columns in a real m3 in a pty (plugins/miller/tests/test.sh runs it; needs pyte).

    python3 plugins/miller/tests/miller_pty.py ./m3 [--only NAME]
"""
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "tests"))
from e2e import Session, SCENARIOS, scenario  # noqa: E402

SCENARIOS.clear()   # e2e's own scenarios are not ours


def project():
    root = os.path.realpath(tempfile.mkdtemp(prefix="m3-miller-"))
    files = {"a.txt": "alpha text\n", "src/deep/b.txt": "beta text\n", "src/my file.txt": "spaced text\n",
             "hostile.txt": "\x1b[31mred\ttab\r\nwide 日本語\n"}
    for path, body in files.items():
        os.makedirs(os.path.dirname(os.path.join(root, path)), exist_ok=True)
        with open(os.path.join(root, path), "w", newline="") as handle:
            handle.write(body)
    with open(os.path.join(root, "zero.bin"), "wb") as handle:
        handle.write(b"\0\1\2")
    return root


@scenario
def browse_and_open(binary, root):
    s = Session(binary, root, ["a.txt"])
    try:
        assert s.wait_for("alpha text"), s.text()
        s.send(" E", settle=0.6)
        text = s.text()
        assert "\u2502 " + os.path.basename(root) in text, "the folder above:\n" + text
        assert " src/" in text and "│ alpha text" in text, "this folder and the preview:\n" + text
        s.send("gg", settle=0.4)
        assert "deep/" in s.text() and "my file.txt" in s.text(), "the entries of src:\n" + s.text()
        s.send("ll", settle=0.4)
        assert "beta text" in s.text(), "two folders in:\n" + s.text()
        s.send("hj", settle=0.4)
        assert "spaced text" in s.text(), "out and down:\n" + s.text()
        s.send("\r", settle=0.6)
        assert "my file.txt" in s.text() and "spaced text" in s.text(), "opened:\n" + s.text()
        assert "deep/" not in s.text(), "and the columns are gone:\n" + s.text()
    finally:
        s.close()


@scenario
def previews(binary, root):
    s = Session(binary, root, ["a.txt"])
    try:
        assert s.wait_for("alpha text"), s.text()
        s.send(" Ej", settle=0.6)
        assert "tab" in s.text() and "日" in s.text(), "tabs, an escape and wide characters:\n" + s.text()
        s.send("G", settle=0.4)
        assert "(not text)" in s.text(), s.text()
        s.send("q", settle=0.4)
        assert "(not text)" not in s.text() and "alpha text" in s.text(), "closed:\n" + s.text()
    finally:
        s.close()


def main():
    binary = os.path.abspath(sys.argv[1])
    only = sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else None
    failed = 0
    count = 0
    for name, run in SCENARIOS.items():
        if only and name != only:
            continue
        root = project()
        count += 1
        try:
            run(binary, root)
            print("ok   %s" % name)
        except AssertionError as error:
            failed += 1
            print("FAIL %s: %s" % (name, error))
        finally:
            shutil.rmtree(root, ignore_errors=True)
    print("%d passed, %d failed" % (count - failed, failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
