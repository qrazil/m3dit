#!/usr/bin/env python3
""":LspInstall in the real editor, offline: a registry whose downloads are files made here.

    python3 plugins/lsp/tests/lspinstall_pty.py ./m3

  install     a packed fake server (fake_lsp_complete.py) is fetched, checked, unpacked and put in place; :LspInstallInfo
              lists it, a Python buffer starts it, :LspUninstall ends and removes it
  checksum    a download with another SHA-256 than the registry says leaves nothing behind
  stalled     a host that never answers: the editor takes keys meanwhile, the timeout is said, nothing is left behind
Everything is below $M3_TEST_TMP (else the system's temporary directory); skips when pyte is missing."""
import hashlib
import io
import os
import platform
import shutil
import socket
import sys
import tarfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lsp_pty  # noqa: E402  (says so and exits 0 without pyte)

SYSTEM = "%s-%s" % ({"Darwin": "macos"}.get(platform.system(), platform.system().lower()),
                    platform.machine() if platform.system() == "Darwin" else platform.machine().replace("arm64", "aarch64"))


def make_registry(root, url=None, sha=None, timeout=20):
    """A servers.toml with the one server `fake-ls`; its package is a tar.gz with bin/fake-ls."""
    package = os.path.join(root, "fake-ls.tar.gz")
    with open(lsp_pty.FAKE, "rb") as handle:
        script = handle.read()
    with tarfile.open(package, "w:gz") as archive:
        entry = tarfile.TarInfo("bin/fake-ls")
        entry.size, entry.mode = len(script), 0o755
        archive.addfile(entry, io.BytesIO(script))
    with open(package, "rb") as handle:
        real = hashlib.sha256(handle.read()).hexdigest()
    registry = os.path.join(root, "servers.toml")
    with open(registry, "w") as handle:
        handle.write('[fake-ls]\nsummary = "a scripted server"\nversion = "1.0"\nlanguages = ["python"]\nkind = "tar.gz"\n'
                     'bin = "bin/fake-ls"\nargs = []\ntimeout = %d\n\n[fake-ls.%s]\nurl = "%s"\nsha256 = "%s"\n'
                     % (timeout, SYSTEM, url or "file://" + package, sha or real))
    return registry


def left_over(data):
    base = os.path.join(data, "m3", "lsp")
    return sorted(os.listdir(base)) if os.path.isdir(base) else []


def open_editor(binary, root, registry):
    # wide enough for a path below the long scratch directory of the suite: a list row is cut at the edge
    data = os.path.join(root, "xdg")
    lsp_pty.write(root, "a.py", "x = 1\n\n")
    term = lsp_pty.Term(binary, root, ["a.py"], cols=250, extra_env={"XDG_DATA_HOME": data, "PATH": "/usr/bin:/bin"})
    term.type(":set lsp_registry=%s\r" % registry)
    return term, data


def install(binary, root, rep):
    term, data = open_editor(binary, root, make_registry(root))
    try:
        term.type(":LspInstall nothing-like-it\r")
        rep.ok("an unknown name is refused", "no server 'nothing-like-it'" in "\n".join(term.text()), "\n".join(term.text()[-3:]))
        term.type(":LspInstall fake-ls\r")
        rep.ok("it says so when it is done", term.wait_for("fake-ls 1.0 is installed", 15), "\n".join(term.text()))
        rep.ok("the directory holds the server and nothing else", left_over(data) == ["fake-ls"], repr(left_over(data)))
        term.type(":LspInstallInfo\r", 0.4)
        rep.ok(":LspInstallInfo lists it as installed", any("fake-ls 1.0" in row and "installed" in row for row in term.text()), "\n".join(term.text()))
        term.type("q")
        end = time.time() + 6
        while time.time() < end and not term.log():
            term.settle(0.2)
        rep.ok("the open Python buffer starts it", bool(term.log()), "\n".join(term.text()))
        term.type(":Lsp info\r", 0.4)
        rep.ok(":Lsp info names the installed program", term.wait_for(os.path.join("fake-ls", "bin", "fake-ls")[:20]), "\n".join(term.text()))
        term.type("\r")
        term.type(":LspUninstall fake-ls\r", 0.5)
        rep.ok(":LspUninstall removes it", left_over(data) == [], repr(left_over(data)))
    finally:
        left = term.close()
    rep.ok("no server is left running", not left, repr(left))


def checksum(binary, root, rep):
    term, data = open_editor(binary, root, make_registry(root, sha="0" * 64))
    try:
        term.type(":LspInstall fake-ls\r")
        rep.ok("another checksum is refused", term.wait_for("checksum", 15), "\n".join(term.text()))
        rep.ok("and nothing is left behind", left_over(data) == [], repr(left_over(data)))
    finally:
        term.close()


def stalled(binary, root, rep):
    silent = socket.socket()
    silent.bind(("127.0.0.1", 0))
    silent.listen(1)
    try:
        registry = make_registry(root, url="http://127.0.0.1:%d/fake-ls.tar.gz" % silent.getsockname()[1], timeout=3)
        term, data = open_editor(binary, root, registry)
        try:
            term.type(":LspInstall fake-ls\r")
            term.type("Gotyped meanwhile\x1b", 0.2)
            rep.ok("the editor takes keys while the host is silent", "typed meanwhile" in "\n".join(term.text()), "\n".join(term.text()[:5]))
            rep.ok("the timeout is said", term.wait_for("LspInstall fake-ls:", 15), "\n".join(term.text()))
            rep.ok("and nothing is left behind", left_over(data) == [], repr(left_over(data)))
        finally:
            left = term.close()
        rep.ok("no download is left running", not left, repr(left))
    finally:
        silent.close()


def main():
    binary = os.path.abspath(sys.argv[1])
    rep = lsp_pty.Report()
    for scenario in (install, checksum, stalled):
        root = lsp_pty.make_root()
        try:
            scenario(binary, root, rep)
        finally:
            shutil.rmtree(root, ignore_errors=True)
    for line in rep.failures:
        print("FAIL " + line)
    print("lspinstall_pty: %d checks, %d failed" % (rep.checks, len(rep.failures)))
    sys.exit(1 if rep.failures else 0)


if __name__ == "__main__":
    main()
