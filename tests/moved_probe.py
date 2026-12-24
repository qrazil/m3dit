#!/usr/bin/env python3
"""The pty probes of scripts/check_moved.sh: is a moved feature gone from the core build and there in the default one?

    python3 tests/moved_probe.py DEFAULT_BIN CORE_BIN PROBE [PROBE...]

A PROBE (one cell of the `probes` column of tests/moves.tsv, split on `;`):

  cmd:NAME                `:NAME` is "E492: Not an editor command" on the core build, and is not on the default build
  keys:FILES|KEYS|NEEDLE  in the fixed project of tests/screen_pty.py, open FILES (space separated, may be empty), type
                          KEYS (Python escapes: \\r \\x1b \\x17 ...): NEEDLE is on the default build's screen and not on the
                          core build's
  conf:FILES|KEYS|NEEDLE  the same with an empty keymap file instead of none: m3 then reads the settings of the project

`diff:SCENARIO` probes are not run here: check_moved.sh runs tests/screen_pty.py for them. Prints one line per probe,
`ok PROBE` or `FAIL PROBE: why`; exit 1 when one failed, 2 on a malformed probe. Skips (exit 0) without pyte.
"""
import codecs
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
try:
    import pyte  # noqa: F401
except ImportError:
    print("skip moved_probe: pyte is not installed")
    sys.exit(0)
import screen_pty  # noqa: E402


def screen(binary, scratch, label, files, keys, keymap):
    """The text of the screen after opening `files` and typing `keys` in a fresh copy of the fixed project."""
    root = os.path.realpath(os.path.join(scratch, label))
    shutil.rmtree(root, ignore_errors=True)
    os.makedirs(root)
    screen_pty.make_project(root)
    env = {"M3_NO_ANIM": "1", "TUI_WIDTH_PROBE": "off", "PWD": root, "GIT_CEILING_DIRECTORIES": os.path.dirname(root),
           "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1"}
    term = screen_pty.Term(binary, root, files, screen_pty.ROWS, screen_pty.COLS, env, keymap=keymap)
    try:
        if keys:
            term.type(keys)
        term.settle(0.4)
        term.settle_stable()
        return "\n".join(term.screen_text())
    finally:
        term.close()


def parse(probe):
    kind, _, rest = probe.partition(":")
    if kind == "cmd" and rest and " " not in rest:
        return [], ":" + rest + "\r", None, "NONE"
    if kind in ("keys", "conf"):
        parts = rest.split("|")
        if len(parts) == 3 and parts[2]:
            return parts[0].split(), codecs.decode(parts[1], "unicode_escape"), parts[2], "NONE" if kind == "keys" else os.devnull
    raise ValueError("malformed probe %r (cmd:NAME, keys:FILES|KEYS|NEEDLE or conf:FILES|KEYS|NEEDLE)" % probe)


def run(default, core, probe, scratch, tag):
    files, keys, needle, keymap = parse(probe)
    on_core = screen(core, scratch, "core-" + tag, files, keys, keymap)
    on_default = screen(default, scratch, "default-" + tag, files, keys, keymap)
    if needle is None:   # cmd:
        if "E492" not in on_core:
            return "the core build knows %s (no E492): %r" % (keys.strip(), on_core.splitlines()[-1].rstrip())
        if "E492" in on_default:
            return "the default build does not know %s either (E492): the probe proves nothing" % keys.strip()
        return None
    if needle not in on_default:
        return "%r is not on the default build's screen: the probe proves nothing" % needle
    if needle in on_core:
        return "%r is on the core build's screen too: the feature is still in the core" % needle
    return None


def main():
    if len(sys.argv) < 4:
        print(__doc__)
        return 2
    default, core = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
    probes = sys.argv[3:]
    try:
        for probe in probes:
            parse(probe)
    except ValueError as err:
        print("moved_probe: %s" % err)
        return 2
    scratch = os.path.realpath(tempfile.mkdtemp(prefix="m3probe"))
    failed = 0
    try:
        for number, probe in enumerate(probes):
            why = run(default, core, probe, scratch, str(number))
            if why:
                failed += 1
                print("FAIL %s: %s" % (probe, why))
            else:
                print("ok %s" % probe)
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
