#!/usr/bin/env python3
"""The plugin manager in a running m3, in a pty (tests/test_pluginmgr.sh sets up the directories and the binary).

    python3 tests/pluginmgr_pty.py M3 PLUGINS_TOML        hello is built in and `enabled = false` in PLUGINS_TOML
    python3 tests/pluginmgr_pty.py M3 --status NEEDLE     only: :PluginStatus shows NEEDLE
    python3 tests/pluginmgr_pty.py M3 --rollback          only: :PluginRollback twice in one session (the second time the
                                                          running program's file has already been replaced)
    python3 tests/pluginmgr_pty.py M3 --screen            only: the <Space>ps screen lists the plugins, switches one, and its Update row
                                                          runs :PluginUpdate with its progress shown (nothing to build)

Checked: the disabled plugin's command is off at start-up and :Plugins says so; with `enabled = true` again,
`:PluginSync` runs in the background, needs no build and switches it on in the running editor; the plugin's options
are set; :PluginStatus names the plugins and the last sync. HOME and the XDG directories come from the caller.
"""
import os
import shutil
import sys
import tempfile
import time

import pyte

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "bench"))
import plugins_pty  # noqa: E402

failures = 0


def check(name, condition, detail):
    global failures
    if not condition:
        failures += 1
        print("FAIL %s\n%s" % (name, detail))


def wait_for(term, needle):
    """Wait up to 10 s for a background job's message; whether it came."""
    for _ in range(100):
        if needle in term.text():
            return True
        time.sleep(0.1)
        term.settle(0.1)
    return False


def main():
    binary = os.path.abspath(sys.argv[1])
    parent = os.path.realpath(tempfile.mkdtemp(prefix="m3pm"))
    # a keymap file, even an empty one: with `--keymap NONE` (a clean run) plugins.toml is not read
    keymap = os.path.join(parent, "keymap.vim")
    open(keymap, "w").close()
    places = {name: os.environ[name] for name in ("HOME", "XDG_CONFIG_HOME", "XDG_CACHE_HOME", "XDG_STATE_HOME")}
    term = plugins_pty.Session(binary, plugins_pty.project(parent, "project"), keymap=keymap, extra=places)
    try:
        if sys.argv[2] == "--status":
            term.type(":PluginStatus\r")
            check(":PluginStatus", sys.argv[3] in term.text(), term.text())
            return
        if sys.argv[2] == "--rollback":
            for turn in ("first", "second"):
                term.type(":PluginRollback\r", quiet=0.05)
                check("%s :PluginRollback" % turn, wait_for(term, "rolled back to the previous m3"), term.text())
                term.type(":echo 'clear'\r")
            return
        if sys.argv[2] == "--screen":
            term.type(" ps")
            text = term.text()
            check("<Space>ps opens", "Plugin manager" in text and "Sync: build m3" in text and "on   hello  built" in text, text)
            term.type("hello  built\r")
            term.type(" ps")
            check("Enter on a plugin switches it off", "off  hello  built" in term.text(), term.text())
            term.type("hello  built\r")
            term.type(" ps")
            check("and on again", "on   hello  built" in term.text(), term.text())
            term.type("Update: move\r")
            check("Update shows its progress", "Plugin manager (:PluginSync builds" in term.text(), term.text())
            check("and its verdict", wait_for(term, "no rebuild needed"), term.text())
            term.type("\r:PluginUpdate\r", quiet=0.05)
            check(":PluginUpdate", wait_for(term, "no rebuild needed"), term.text())
            return
        toml = sys.argv[2]
        term.type(":Hello world\r")
        check("off at start-up", "ext hello is switched off" in term.text(), term.text())
        # the end of the list, which is longer than the screen: a plugin of the user comes last
        term.type(":Plugins\r")
        term.type("G")
        check(":Plugins shows it off", "off  hello" in term.text(), term.text())
        with open(toml) as handle:
            text = handle.read()
        with open(toml, "w") as handle:
            handle.write(text.replace("enabled = false", "enabled = true"))
        term.type("\x1b:PluginSync\r")
        check(":PluginSync needs no build", wait_for(term, "no rebuild needed"), term.text())
        term.type(":Hello world\r")
        check("on again without a restart", "hello world" in term.text(), term.text())
        term.type(":PluginStatus\r")
        text = term.text()
        check(":PluginStatus lists the plugins", "greeter  built" in text and "no rebuild needed" in text, text)
    finally:
        term.close()
        shutil.rmtree(parent, ignore_errors=True)


main()
if failures:
    print("pluginmgr_pty: %d failed" % failures)
    sys.exit(1)
print("pluginmgr_pty: ok")
