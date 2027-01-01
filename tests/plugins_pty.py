#!/usr/bin/env python3
"""Plugins end to end: builds that contain the fixture plugins (tests/fixtures/plugins), in a pty.

    python3 tests/plugins_pty.py LAZY_BINARY EAGER_BINARY DEFAULT_BINARY
    python3 tests/plugins_pty.py --only mock_collab[,...] [--mocks MOCK_BINARY]
    python3 tests/plugins_pty.py --only oot_install [--m3 DEFAULT_BINARY]

  LAZY_BINARY     built with `--plugin-dir tests/fixtures/plugins --plugins hello`
  EAGER_BINARY    built with `--plugin-dir tests/fixtures/plugins --plugins greeter` (requires hello)
  DEFAULT_BINARY  the plain build, which must know nothing of either
  MOCK_BINARY     built with `--plugin-dir tests/fixtures/plugins --plugins mock_collab,opfixture,mock_ai,mock_dap,mock_remote`
                  (the plugins that prove the API); without --mocks it is tmp/m3-mocks, built with ./dev build when missing or older than the sources

mock_collab: two editors on one file, joined by tests/fixtures/fake_relay.py. 50 random edits typed into both without
waiting for each other end in byte-equal files; a remote edit leaves the cursor on its text; one `u` takes back the local
edit and nothing of the peer's. M3_COLLAB_SEED=N tries other random edits and prints the text they end in.

opfixture: API 0.12 as a user meets it: an operator that waits for its character (a space is not the leader then), `.`, `u`,
a text object, pairs in Insert mode (and none in a paste), and a label jump with its labels and its menu.

mock_ai: tests/fixtures/fake_stream.py prints 2,000 tokens at 50 a second into a float and into ghost text at the cursor while
200 keys are typed: every key is there, every token arrived, <Tab> takes the ghost's line, and `@` opens the popup with the
plugin's own rows. The time a key takes is printed, not judged (bench/uxperf.py --only stream measures it).

mock_dap: a debugger on tests/fixtures/fake_dap.py: signs of breakpoints, the line where the program stopped, the frames in a panel; the
adapter crashes once and is started again. Then an adapter that takes 2 s for each answer while 100 keys are typed: every key shows
within the 8 ms of bench/budgets.toml (p99, judged at 5 times that, since other work may run beside the test).

mock_remote: `mock://host/a.txt` is read, written, read again in a second session with its undo history, and listed in the finder; a
write hook that takes 2 s holds `:w` up for half a second and no longer.

oot_install: a plugin from its own repository, as a user installs it: plugins.toml names the file:// repository of `hello`, `:PluginSync` builds
m3 again in the background (about a minute, 2 GB: run it under heavy) and swaps the binary, the new m3 lists the plugin in `:Plugins`, and
`:PluginDisable` / `:PluginEnable` switch it. It starts from a copy of --m3 (tmp/m3) under tmp/pm-oot and needs M31_ROOT and LANGC or ./dev env.

Checked: `:Plugins` lists the compiled plugins with their state (lazy, then active after the first `:Hello`); the
lazy plugin's command, key and write hook work and wake it; `:PluginDisable` unmaps its key and silences the
command and `:PluginEnable` brings both back; the eager plugin activated at start-up, after the plugin it requires,
and exactly once (greeter.log); the default build has no `Hello` command and no plugin section in `:Plugins`.
Skips with a note when pyte is missing. macOS-safe: non-blocking pty writes (uxperf.Editor), every wait is
"until quiet" with hundreds of milliseconds, the project directory is resolved with realpath and handed over as
cwd and PWD, git is fenced off with GIT_CEILING_DIRECTORIES.
"""
import argparse
import glob
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import time

try:
    import pyte
except ImportError:
    print("skip plugins_pty: pyte is not installed")
    sys.exit(0)

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "bench"))
import uxperf  # noqa: E402


def api_version():
    """The extension API version, read from the one place it is written."""
    with open(os.path.join(os.path.dirname(HERE), "ext", "MED_ext.m31")) as handle:
        for line in handle:
            if line.startswith("pub const str API_VERSION"):
                return line.split('"')[1]
    raise SystemExit("API_VERSION not found")

ROWS, COLS = 30, 110
failures = []
checks = 0


def check(name, condition, detail=""):
    global checks
    checks += 1
    if not condition:
        failures.append("%s %s" % (name, detail))
        print("FAIL " + name + (": " + detail if detail else ""))


class Session:
    def __init__(self, binary, root, files=("a.txt",), keymap="NONE", extra=None):
        env = {"PWD": root, "GIT_CEILING_DIRECTORIES": os.path.dirname(root), "M3_NO_ANIM": "1",
               "TUI_WIDTH_PROBE": "off"}
        env.update(extra or {})
        self.ed = uxperf.Editor(binary, root, list(files), ROWS, COLS, env=env, keymap=keymap)
        self.screen = pyte.Screen(COLS, ROWS)
        self.stream = pyte.ByteStream(self.screen)
        self.fed = 0
        self.settle(0.5)

    def settle(self, quiet=0.3):
        self.ed.settle(quiet, 6)
        self.stream.feed(bytes(self.ed.raw[self.fed:]))
        self.fed = len(self.ed.raw)

    def type(self, keys, quiet=0.3):
        self.ed.send(keys)
        self.settle(quiet)

    def text(self):
        return "\n".join(line.rstrip() for line in self.screen.display)

    def close(self):
        self.ed.close()


def project(parent, name):
    root = os.path.realpath(os.path.join(parent, name))
    os.makedirs(root)
    with open(os.path.join(root, "a.txt"), "w") as handle:
        handle.write("alpha\nbeta\n")
    return root


REPO = os.path.dirname(HERE)
MOCKS = ["mock_collab", "opfixture", "mock_ai", "mock_dap", "mock_remote"]


def mock_binary():
    """tmp/m3-mocks, built when it is missing or older than any source."""
    binary = os.path.join(REPO, "tmp", "m3-mocks")
    sources = [path for folder in ("engine", "ui", "ext", "tests/fixtures/plugins/*")
               for path in glob.glob(os.path.join(REPO, folder, "*.m31"))]
    if not os.path.exists(binary) or os.path.getmtime(binary) < max(os.path.getmtime(path) for path in sources):
        subprocess.run([os.path.join(REPO, "dev"), "build", "--plugin-dir", "tests/fixtures/plugins", "--plugins",
                        ",".join(MOCKS), "-o", binary], check=True, cwd=REPO, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return binary


class Peer(Session):
    """One editor of the shared file."""

    def __init__(self, binary, root, socket, site):
        super().__init__(binary, root)
        self.path = os.path.join(root, "a.txt")
        relay = os.path.join(HERE, "fixtures", "fake_relay.py")
        command = "\\ ".join([sys.executable, relay, "client", socket])
        self.type(":set mock_collab_command=%s mock_collab_site=%d\r" % (command, site))
        self.type(":Collab\r", quiet=0.6)

    def saved(self):
        self.type("\x1b:w\r")
        with open(self.path, "rb") as handle:
            return handle.read()

    def looks(self, row, first, count):
        """How `count` cells of screen row `row` from the text column `first` (0-based) look: background and reversed."""
        gutter = len(self.screen.display[row]) - len(self.screen.display[row].lstrip(" 0123456789"))
        cells = [self.screen.buffer[row][gutter + first + step] for step in range(count)]
        return [(cell.bg, cell.reverse) for cell in cells]

    def cursor(self):
        """The position segment of the status line."""
        found = re.findall(r"(\d+):(\d+)\s", self.screen.display[ROWS - 2] + " ")
        return tuple(int(part) for part in found[-1]) if found else None


def in_step(peers, tries=20):
    """Wait until both files are the same: the texts, or None."""
    for _ in range(tries):
        texts = [peer.saved() for peer in peers]
        if texts[0] == texts[1]:
            return texts[0]
        time.sleep(0.3)
    print("peers differ:\n%r\n%r" % tuple(texts))
    return None


def mock_collab(binary, parent):
    socket = os.path.join(parent, "relay.sock")
    relay = subprocess.Popen([sys.executable, os.path.join(HERE, "fixtures", "fake_relay.py"), "serve", socket])
    peers = []
    try:
        while not os.path.exists(socket):
            time.sleep(0.05)
        text = "one alpha\ntwo beta\nthree gamma\nfour delta\nfive epsilon\n"
        for site in (1, 2):
            root = project(parent, "peer%d" % site)
            with open(os.path.join(root, "a.txt"), "w") as handle:
                handle.write(text)
            peers.append(Peer(binary, root, socket, site))
        left, right = peers
        check("collab: both are connected", all("shared" in peer.text() for peer in peers), left.text())

        # the cursor stays on its text
        left.type(":3\r0w")
        check("collab: the cursor is where the test put it", left.cursor() == (3, 7), str(left.cursor()))
        right.type("Goafter\x1b:4\rAmore\x1b")
        time.sleep(0.6)
        left.settle()
        check("collab: the peer's text arrived", "after" in left.text() and "four deltamore" in left.text(), left.text())
        check("collab: edits below leave the cursor alone", left.cursor() == (3, 7), str(left.cursor()))
        right.type(":1\rOabove\x1b:4\r0iX\x1b")
        time.sleep(0.6)
        left.settle()
        check("collab: edits before it keep it on its word", left.cursor() == (4, 8), str(left.cursor()))
        check("collab: in step", in_step(peers) is not None)

        # one u is the local edit, whatever came from the peer since
        left.type(":2\rAlocal\x1b")
        right.type(":2\rIpeer \x1b:5\rApeer\x1b", quiet=0.6)
        time.sleep(0.6)
        both = in_step(peers)
        check("collab: both edits are there", both is not None and b"peer one alphalocal\n" in both and b"four deltamorepeer\n" in both, repr(both))
        left.type("u")
        undone = in_step(peers)
        check("collab: u undid the local edit only", both is not None and undone == both.replace(b"local", b""), repr(undone))
        left.type("\x12")
        check("collab: CTRL-R brings it back", in_step(peers) == both)

        # the peer's cursor and selection show in the text
        right.type("\x1b:3\r0w", quiet=0.6)
        left.type(":5\r", quiet=0.6)
        look = left.looks(2, 0, 12)
        check("collab: the peer's cursor shows", look[4] != look[0], str(look))
        plain = look[0]
        right.type("ve", quiet=0.6)
        time.sleep(0.4)
        left.settle()
        chosen = [cell for cell in left.looks(2, 0, 12) if cell != plain]
        check("collab: so does its selection", len(chosen) > 2, str(chosen))
        right.type("\x1b:1\r", quiet=0.6)
        time.sleep(0.4)
        left.settle()
        check("collab: they go when it moves on", all(cell == plain for cell in left.looks(2, 0, 12)), str(left.looks(2, 0, 12)))

        # 50 random edits on both sides at once
        dice = random.Random(int(os.environ.get("M3_COLLAB_SEED", "20261223")))
        kinds = ["x", "dd", "yyp", "J", "Aend\x1b", "Inew \x1b", "ofresh line\x1b", "Oover\x1b", "ciwword\x1b", "D", "2dd", "i\r\x1b", "u",
                 ":s/e/E/g\r", ">>", "P"]
        for turn in range(50):
            peer = dice.choice(peers)
            peer.ed.send(":%d\r%d|%s" % (dice.randint(1, 6), dice.randint(1, 12), dice.choice(kinds)))
            if turn % 5 == 4:
                peer.settle(0.02)
        for peer in peers:
            peer.settle(0.6)
        final = in_step(peers)
        if os.environ.get("M3_COLLAB_SEED"):
            print(repr(final))
        check("collab: 50 random edits converge", final is not None and final != both)
        for peer in peers:
            check("collab: no plugin error", "differ" not in peer.text() and "switched off" not in peer.text(), peer.text())
    finally:
        for peer in peers:
            peer.close()
        relay.terminate()
        relay.wait()


def opfixture(binary, parent):
    root = project(parent, "ops")
    path = os.path.join(root, "a.txt")
    with open(path, "w") as handle:
        handle.write("alpha beta\nname = value\ngamma\n")
    term = Session(binary, root)

    def saved():
        # A slow machine may still be writing when the screen is quiet: wait
        # for a new file that is complete.
        before = os.stat(path)
        term.type("\x1b:w\r")
        text, limit = "", time.time() + 10
        while time.time() < limit:
            now = os.stat(path)
            if (now.st_ino, now.st_mtime_ns) != (before.st_ino, before.st_mtime_ns):
                with open(path) as handle:
                    text = handle.read()
                if text.endswith("\n"):
                    break
            time.sleep(0.02)
        return text.split("\n")

    try:
        term.type(":set noautopairs\r")
        term.type("gziw(")
        term.type("fbgziw ")
        check("ops: the operator took ( and a space", saved()[0] == "(alpha)  beta ", repr(saved()[0]))
        term.type("u")
        check("ops: u takes one back", saved()[0] == "(alpha) beta", repr(saved()[0]))
        term.type(":2\rgziv[")
        check("ops: the operator on the text object", saved()[1] == "name = [value]", repr(saved()[1]))
        term.type(":3\r.")
        check("ops: . fails where there is no object", saved()[2] == "gamma", repr(saved()[2]))
        term.type(":3\rAf(x)\x1b")
        term.type("o\x1b[200~g(\x1b[201~\x1b")
        check("ops: pairs when typed, none in a paste", saved()[2:4] == ["gammaf(x)", "g("], repr(saved()))
        term.type(":1\rgla")
        rows = term.screen.display
        check("ops: labels over the text", "(alphs) betd" in rows[0], rows[0])
        check("ops: the menu", "jump" in term.text() and "2  name = [value]" in term.text(), term.text())
        term.type("d")
        check("ops: the label is gone and the cursor there", "(alpha) beta" in term.text() and "2  name = [value]" not in term.text(), term.text())
        term.type("x")
        check("ops: a key is a command again", saved()[0] == "(alpha) bet", repr(saved()[0]))
        term.type(":Keys\rgz")
        check("ops: :Keys has the operator", "wrap (gz{motion}{char})" in term.text(), term.text())
    finally:
        term.close()


def mock_ai(binary, parent):
    sys.path.insert(0, os.path.join(HERE, "fixtures"))
    import fake_stream
    answer = "".join(fake_stream.tokens(2000)).split("\n")
    root = project(parent, "ai")
    path = os.path.join(root, "a.txt")
    term = Session(binary, root)

    def look():
        term.stream.feed(bytes(term.ed.raw[term.fed:]))
        term.fed = len(term.ed.raw)
        return term.text()

    try:
        command = "\\ ".join([sys.executable, os.path.join(HERE, "fixtures", "fake_stream.py")])
        term.type(":set mock_ai_command=%s\r" % command)
        began = time.monotonic()
        term.ed.send(":Ai\r")
        term.ed.settle(0.4, 1.0)
        check("ai: the float", "answer" in look() and answer[0][:20] in look(), look())
        term.ed.send("A ")
        term.ed.settle(0.4, 1.0)
        rows = look().split("\n")
        check("ai: the ghost at the cursor", rows[0].rstrip().endswith("alpha " + answer[0].rstrip()) and rows[1].strip().endswith(answer[1][:8].strip()), rows[0] + "|" + rows[1])
        typed = "".join("THE KEYS QX "[index % 12] for index in range(200))
        samples = uxperf.type_through(term.ed, typed, 0.15)
        first = [sample[0] for sample in samples if sample[0] is not None]
        print("mock_ai: key to first byte p50 %.1f ms, p99 %.1f ms (%d of %d keys)" % (
            uxperf.percentile(first, 0.5) * 1000, uxperf.percentile(first, 0.99) * 1000, len(first), len(typed)))
        check("ai: the float follows while keys are typed", any(line[:20] in look() for line in answer[2:]), look())
        while "answer complete" not in look() and time.monotonic() < began + 90:
            term.ed.settle(0.4, 1.0)
        took = time.monotonic() - began
        check("ai: the answer ended at its own pace", 39 < took < 60, "%.1f s" % took)
        ends = [line.rstrip() for line in answer if line.strip()][-3:]
        check("ai: all of it arrived", all(line[:46] in look() for line in ends), look())
        term.type("\t")
        term.type("!\x1b:w\r")
        with open(path) as handle:
            saved = handle.read()
        check("ai: the keys, then the ghost's line", saved == "alpha " + typed + answer[0] + "!\nbeta\n", repr(saved))
        term.type("u:w\r")
        with open(path) as handle:
            saved = handle.read()
        check("ai: one u takes the insert back", saved == "alpha\nbeta\n", repr(saved))
        term.type("o@a")
        check("ai: the source's rows in the popup", "ada" in term.text() and "alan" in term.text() and "grace" not in term.text(), term.text())
        term.type("\x0e", quiet=0.5)
        check("ai: the documentation of the row", "About" in term.text(), term.text())
        term.type("\x19\x1b:w\r")
        with open(path) as handle:
            saved = handle.read()
        check("ai: the row's text", saved == "alpha\n@ada@example\nbeta\n", repr(saved))
    finally:
        term.close()


def mock_dap(binary, parent):
    root = project(parent, "dap")
    path = os.path.join(root, "a.txt")
    with open(path, "w") as handle:
        handle.write("".join("line %d\n" % number for number in range(1, 9)))
    adapter = [sys.executable, os.path.join(HERE, "fixtures", "fake_dap.py")]

    def option(*arguments):
        return ":set mock_dap_command=%s\r" % "\\ ".join(adapter + list(arguments))

    term = Session(binary, root)
    try:
        term.type(option("--crash-once", os.path.join(root, "crashed")))
        term.type(":3\r:DapBreak\r:6\r:DapBreak\r:5\r:DapBreak\r:DapBreak\r")
        rows = term.screen.display
        check("dap: signs of the breakpoints", [index for index in range(8) if re.match(r"\s*B", rows[index])] == [2, 5], term.text())
        term.type(":Dap\r", quiet=0.8)
        rows = term.screen.display
        check("dap: stopped at the first breakpoint", "line 3 <- breakpoint" in rows[2], term.text())
        check("dap: the panel lists the frames", "STACK" in term.text() and "inner:3" in term.text() and "outer:1" in term.text(), term.text())
        term.type(":DapNext\r", quiet=1.5)
        check("dap: after a crash it runs again", "adapter ended with 9: fake_dap: crashed on purpose" in term.text() and "line 3 <- breakpoint" in term.text(), term.text())
        term.type(":DapNext\r", quiet=0.6)
        check("dap: a step moves the mark", "line 4 <- step" in term.text() and "line 3 <-" not in term.text() and "inner:4" in term.text(), term.text())
        term.type(":DapContinue\r", quiet=0.6)
        check("dap: on to the next breakpoint", "line 6 <- breakpoint" in term.text(), term.text())
        term.type(":DapContinue\r", quiet=0.6)
        check("dap: the end", "the program ended" in term.text() and "STACK" not in term.text() and "<-" not in term.text(), term.text())

        term.type(option("--delay", "2"))
        term.ed.send(":Dap\rGo")
        term.ed.settle(0.3, 1.0)
        typed = "THE KEYS QX " * 8 + "DONE"
        samples = uxperf.type_through(term.ed, typed, 0.08)
        first = [sample[0] for sample in samples if sample[0] is not None]
        slow = uxperf.percentile(first, 0.99) * 1000
        print("mock_dap: key to first byte while the adapter sleeps: p50 %.1f ms, p99 %.1f ms (%d of %d keys)" % (
            uxperf.percentile(first, 0.5) * 1000, slow, len(first), len(typed)))
        check("dap: a slow adapter does not hold up the keys", len(first) > 90 and slow < 40, "%.1f ms" % slow)
        term.type("\x1b")
        check("dap: the keys are there", "QX DONE" in term.text(), term.text())
    finally:
        term.close()
    time.sleep(0.5)
    left = subprocess.run(["pgrep", "-f", adapter[1]], stdout=subprocess.PIPE).stdout.split()
    check("dap: no adapter is left", not left, repr(left))


def mock_remote(binary, parent):
    root = project(parent, "remote")
    network = os.path.join(root, "net")
    remote = os.path.join(network, "host", "a.txt")
    os.makedirs(os.path.dirname(remote))
    with open(remote, "w") as handle:
        handle.write("far away\nsecond\n")

    def saved():
        with open(remote) as handle:
            return handle.read()

    # with a keymap file m3 keeps state files, the undo files among them (in the project's .state)
    keymap = os.path.join(root, "keys.vim")
    with open(keymap, "w") as handle:
        handle.write("set undofile mock_remote_root=%s\n" % network)
    term = Session(binary, root, keymap=keymap)
    try:
        term.type(":e mock://host/a.txt\r")
        check("remote: it is read", term.screen.display[0].strip().endswith("far away") and '"mock://host/a.txt" 2L, 16B' in term.text(), term.text())
        term.type("xAX\x1b:w\r")
        check("remote: it is written", saved() == "ar awayX\nsecond\n" and "written" in term.text(), repr(saved()) + term.text())
        term.type(":Remotes\r")
        check("remote: the finder lists it", "Remotes" in term.text() and "mock://host/a.txt" in term.text(), term.text())
        term.type("\x1b\x1b:e a.txt\r")
        term.type(":Remotes\r")
        term.type("\r")
        check("remote: the finder opens it", "ar awayX" in term.text(), term.text())
        term.type(":set mock_remote_slow\rx")
        began = time.monotonic()
        term.ed.send(":w\r")
        while saved() != "r awayX\nsecond\n" and time.monotonic() < began + 5:
            time.sleep(0.01)
        took = time.monotonic() - began
        check("remote: a slow hook holds the write up for 500 ms", 0.4 < took < 0.6, "%.2f s" % took)
        print("mock_remote: :w with a hook of 2 s took %.0f ms" % (took * 1000))
        term.settle()
        check("remote: the message names the plugin", "mock_remote: took longer than 500 ms" in term.text(), term.text())
    finally:
        term.type(":qa!\r")
        term.close()
    # the second session has the name on its command line
    term = Session(binary, root, files=["mock://host/a.txt"], keymap=keymap)
    try:
        check("remote: the same text again", term.screen.display[0].strip().endswith("r awayX"), term.text())
        term.type("u")
        check("remote: u goes on from the undo file", term.screen.display[0].strip().endswith("ar awayX"), term.text())
        term.type("uu")
        check("remote: back to the first text", "far away" in term.text(), term.text())
        term.type(":e mock://nowhere/x.txt\rihi\x1b:w\r")
        check("remote: a failure is told", "E212" in term.text(), term.text())
    finally:
        term.close()


def shell(script, env):
    """The output of a bash script run in the repository."""
    done = subprocess.run(["bash", "-euc", script], cwd=REPO, env=env, stdout=subprocess.PIPE, check=True)
    return done.stdout.decode().strip()


def oot_install(binary, parent):
    home = os.path.join(REPO, "tmp", "pm-oot")
    shutil.rmtree(home, ignore_errors=True)
    env = dict(os.environ, GIT_ALLOW_PROTOCOL="file", GIT_CONFIG_NOSYSTEM="1", MIRRORS=os.path.join(home, "mirrors"))
    if not env.get("M31_ROOT") or not env.get("LANGC"):
        for line in shell("./dev env", env).splitlines():
            name, value = line.replace("export ", "", 1).split("=", 1)
            env[name] = value
    places = {name: os.path.join(home, folder) for name, folder in
              (("HOME", "home"), ("XDG_CONFIG_HOME", "config"), ("XDG_CACHE_HOME", "cache"), ("XDG_STATE_HOME", "state"), ("TMPDIR", "tmp"))}
    term = None
    try:
        for folder in list(places.values()) + [env["MIRRORS"], os.path.join(home, "bin"), os.path.join(home, "config", "m3")]:
            os.makedirs(folder, exist_ok=True)
        m3 = os.path.join(home, "bin", "m3")
        shutil.copy2(binary, m3)
        env.update(places)
        with open(os.path.join(REPO, "deps")) as handle:
            version = re.search(r"^version\s+(\S+)", handle.read(), re.M).group(1)
        source, m3_source = shell('. tests/fixtures/mirrors.sh; mirror hello tests/fixtures/plugins/hello >&2; mirror_m3 "v%s" >&2; '
                                  'mirror_url hello; mirror_url m3' % version, env).splitlines()
        places.update(M31_ROOT=env["M31_ROOT"], LANGC=env["LANGC"], GIT_ALLOW_PROTOCOL="file", GIT_CONFIG_NOSYSTEM="1", M3_SOURCE_URL=m3_source,
                      M3_DEPS_DIR=os.environ.get("M3_DEPS_DIR", os.path.join(REPO, ".m31-deps")))
        with open(os.path.join(home, "config", "m3", "plugins.toml"), "w") as handle:
            handle.write('starters = ["default"]\n\n[[plugin]]\nname = "hello"\nsource = "%s"\n' % source)
        keymap = os.path.join(parent, "keymap.vim")
        open(keymap, "w").close()
        root = project(parent, "oot")
        term = Session(m3, root, keymap=keymap, extra=places)
        term.type(":Hello world\r")
        check("oot: not there before", "E492" in term.text(), term.text())
        term.type(":PluginSync\r")
        deadline = time.time() + 600
        while time.time() < deadline and "plugins synced" not in term.text() and "failed" not in term.text():
            time.sleep(0.5)
            term.settle(0.1)
        check("oot: :PluginSync built and swapped m3", "plugins synced: restart m3" in term.text(), term.text())
        term.close()
        term = Session(m3, root, keymap=keymap, extra=places)
        # the end of the list, which is longer than the screen: a plugin of the user comes last
        term.type(":Plugins\r")
        term.type("G")
        check("oot: :Plugins lists it", "lazy  hello  fixture" in term.text(), term.text())
        term.type("\r:Hello world\r")
        check("oot: its command runs", "hello world" in term.text(), term.text())
        term.type(":PluginDisable hello\r:Hello again\r")
        check("oot: :PluginDisable", "ext hello is switched off" in term.text(), term.text())
        term.type(":PluginEnable hello\r:Hello back\r")
        check("oot: :PluginEnable", "hello back" in term.text(), term.text())
    finally:
        if term is not None:
            term.close()
        shutil.rmtree(home, ignore_errors=True)


def main():
    parser = argparse.ArgumentParser(description="plugins end to end in a pty")
    parser.add_argument("binaries", nargs="*", metavar="BINARY", help="LAZY EAGER DEFAULT")
    parser.add_argument("--only", default="", help="scenarios, comma separated: " + ",".join(MOCKS + ["oot_install"]))
    parser.add_argument("--m3", default=os.path.join(REPO, "tmp", "m3"), help="the default build oot_install starts from")
    parser.add_argument("--mocks", help="the binary with the mock plugins")
    args = parser.parse_args()
    wanted = [name for name in args.only.split(",") if name]
    if [name for name in wanted if name not in MOCKS + ["oot_install"]] or (not wanted and len(args.binaries) != 3):
        parser.error("give three binaries, or --only with some of " + ",".join(MOCKS + ["oot_install"]))
    if wanted:
        binary = ""
        if [name for name in wanted if name in MOCKS]:
            binary = os.path.abspath(args.mocks) if args.mocks else mock_binary()
        parent = os.path.realpath(tempfile.mkdtemp(prefix="m3mock"))
        try:
            for name in wanted:
                globals()[name](os.path.abspath(args.m3) if name == "oot_install" else binary, parent)
        finally:
            shutil.rmtree(parent, ignore_errors=True)
        print("plugins_pty: %d checks, %d failed" % (checks, len(failures)))
        return 1 if failures else 0
    lazy_bin, eager_bin, default_bin = [os.path.abspath(path) for path in args.binaries]
    parent = os.path.realpath(tempfile.mkdtemp(prefix="m3plugins"))
    try:
        # the lazy plugin
        root = project(parent, "lazy")
        term = Session(lazy_bin, root)
        term.type(":Plugins\r")
        text = term.text()
        check("lazy: the plugin section is there", "Compiled plugins (api %s):" % api_version() in text, text)
        check("lazy: the plugin waits", "lazy  hello  fixture: a lazy command, a key and a write hook" in text, text)
        check("lazy: the core features are still listed", "on   core  keymap tree" in text)
        term.type("\x1b:Hello world\r")
        check("lazy: the command woke the plugin and ran", "hello world" in term.text(), term.text())
        term.type(":Plugins\r")
        check("lazy: now active", "active  hello" in term.text(), term.text())
        term.type("\x1b\\zh")
        check("lazy: the key runs the command", "hello keyed" in term.text(), term.text())
        term.type(":w\r")
        log = os.path.join(root, "hello.log")
        check("lazy: the write hook ran", os.path.exists(log) and open(log).read().startswith("wrote ") and open(log).read().rstrip().endswith("a.txt"), term.text())
        term.type(":PluginDisable hello\r")
        term.type("\\zh")
        check("lazy: disabled, the key does nothing", "hello keyed" not in term.text().split("\n")[-1], term.text())
        term.type(":Hello again\r")
        check("lazy: disabled, the command says so", "ext hello is switched off" in term.text(), term.text())
        term.type(":Plugins\r")
        check("lazy: :Plugins shows it off", "off  hello" in term.text(), term.text())
        term.type("\x1b:PluginEnable hello\r")
        term.type(":Hello back\r")
        check("lazy: enabled again", "hello back" in term.text(), term.text())
        term.close()

        # the eager plugin, and the plugin it requires
        root = project(parent, "eager")
        term = Session(eager_bin, root)
        log = os.path.join(root, "greeter.log")
        check("eager: activated at start-up, once", os.path.exists(log) and open(log).read() == "ready\n")
        term.type(":Plugins\r")
        text = term.text()
        check("eager: both are active, the dependency first",
              text.find("active  hello") >= 0 and text.find("active  greeter") > text.find("active  hello"), text)
        term.close()

        # the plain build knows neither
        root = project(parent, "plain")
        term = Session(default_bin, root)
        term.type(":Hello x\r")
        check("plain: no Hello command", "E492" in term.text() or "Not an editor command" in term.text(), term.text())
        term.type(":Plugins\r")
        check("plain: neither fixture plugin is listed", "  hello  " not in term.text() and "  greeter  " not in term.text(), term.text())
        term.close()
    finally:
        shutil.rmtree(parent, ignore_errors=True)
    print("plugins_pty: %d checks, %d failed" % (checks, len(failures)))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
