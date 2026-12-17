"""Where the bench tools put their fixture files: never inside a git work tree.

m3 walks up from the file it edits to the enclosing repository: the status line then shows
its branch and the <Space>ff finder lists the whole repository. A fixture directory inside a
work tree (TMPDIR=<repo>/tmp/..., as ./dev and agents set it) therefore measures a different
screen: more bytes per frame and a slower finder. make() uses the temporary directory when it
is outside every work tree and ~/.cache/m3dit-bench otherwise.
"""
import os
import tempfile

CACHE = os.path.join(os.path.expanduser("~"), ".cache", "m3dit-bench")


def in_work_tree(path):
    """True when path or one of its parents holds a .git (directory or file)."""
    path = os.path.realpath(path)
    while True:
        if os.path.exists(os.path.join(path, ".git")):
            return True
        parent = os.path.dirname(path)
        if parent == path:
            return False
        path = parent


def base():
    tmp = tempfile.gettempdir()
    if not in_work_tree(tmp):
        return tmp
    os.makedirs(CACHE, exist_ok=True)
    return CACHE


def make(prefix):
    """A new empty directory outside every git work tree."""
    return tempfile.mkdtemp(prefix=prefix, dir=base())
