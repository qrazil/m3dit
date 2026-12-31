#!/usr/bin/env python3
"""Golden screens: the UI oracle of the core/plugins reorganisation (docs/CORE-AND-PLUGINS.md 7.5).

    python3 tests/screen_pty.py ./m3                      compare with tests/golden/screens.json
    python3 tests/screen_pty.py ./m3 --golden FILE        compare with FILE
    python3 tests/screen_pty.py ./m3 --record [FILE]      write FILE (default tests/golden/screens.json)
    python3 tests/screen_pty.py ./m3 --only name,name     run some scenarios
    python3 tests/screen_pty.py ./m3 --list               print the scenario names
    python3 tests/screen_pty.py ./m3 --raw                also compare the raw pty bytes (hash per scenario)
    python3 tests/screen_pty.py ./m3 --scratch DIR        keep the project directories under DIR

DESIGN says there is no nvim oracle for pickers, popups and buffers. The oracle for the front end is the old
build: the golden file was recorded from m3 0.15.0 (commit d24d514) before the reorganisation touched anything,
and every later build must reproduce it. About 30 scripted scenarios run the real binary in a pty, feed every
byte into the `pyte` emulator and compare, per scenario, the text of every row, a hash of every cell's style
(colour, bold, italic, underline, reverse), the cursor and the number of bytes the editor wrote. With --raw the
hash of the bytes themselves is compared too (the finder's streamed frames excepted; the animations are off, so the stream is deterministic on one
machine; terminal width probing is off because the harness is no terminal that answers it).

`ts_colours_LANGUAGE` compares only the colours of a small file of the language, once its syntax tree is there.

The scenarios of MOCK show what only a plugin can put on the screen (docs/EXTENSIONS.md 0.11). They need a binary with the
fixture plugin mock_ai: `--mocks` says that BINARY is one, and then only they run; without it they are left out.

    python3 tests/screen_pty.py tmp/m3-mocks --mocks

Margins: pty writes never block (uxperf.Editor), a dead child is tolerated, every wait is "until quiet" with
hundreds of milliseconds, the project directories are fixed-content and PWD and GIT_CEILING_DIRECTORIES are set,
so no outer repository is found. Skips with a note when pyte is missing; git scenarios skip without git.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

try:
    import pyte
except ImportError:
    if "--list" not in sys.argv:  # the names need no emulator
        print("skip screen_pty: pyte is not installed")
        sys.exit(0)

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "bench"))
import uxperf  # noqa: E402

DEFAULT_GOLDEN = os.path.join(HERE, "golden", "screens.json")
ROWS, COLS = 30, 100
ESC = "\x1b"
WAIT = "wait"  # a step: pause for the which-key delay and settle


def make_project(root):
    """The fixed project every scenario starts in."""
    def put(path, body):
        full = os.path.join(root, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8") as handle:
            handle.write(body)

    put("main.py", "import os\n\n# TODO: handle errors\ndef main(argv):\n    names = [a.upper() for a in argv]\n"
        "    for name in names:\n        print(name, 'ok')  # FIXME later\n    return 0\n\n\nif __name__ == '__main__':\n"
        "    main(os.sys.argv)\n")
    put("notes.md", "# Notes\n\nfirst paragraph with the word needle in it\n\n- item one\n- item two\n- item three\n\n"
        "second paragraph, wide: 日本語 and emoji \U0001f600 here\n")
    put("src/alpha.c", "#include <stdio.h>\n\nint main(void) {\n    printf(\"alpha\\n\");\n    return 0;\n}\n")
    put("src/beta.c", "int beta(int x) {\n    if (x > 1) {\n        return x * 2;\n    }\n    return x;\n}\n")
    put("docs/guide.txt", "guide line %d\n" * 1 % 1 + "".join("guide line %d needle\n" % i for i in range(2, 40)))
    put("long.txt", ("word " * 60 + "\n") * 6)
    put("numbers.txt", "".join("%d\n" % i for i in range(1, 121)))
    put("indent.txt", "top\n    one\n        two\n            three\n        two again\n    one again\ntop again\n")
    put("README", "readme\n")
    # fixed modification times: the finder ranks recent files first, so equal files must not tie by creation order
    stamp = 1700000000
    for base, _dirs, names in sorted(os.walk(root)):
        for name in sorted(names):
            stamp += 3600
            os.utime(os.path.join(base, name), (stamp, stamp))


def git(root, *args):
    env = dict(os.environ, GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_SYSTEM="/dev/null", GIT_CONFIG_NOSYSTEM="1",
               GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t",
               GIT_AUTHOR_DATE="2026-01-01T00:00:00Z", GIT_COMMITTER_DATE="2026-01-01T00:00:00Z",
               GIT_CEILING_DIRECTORIES=os.path.dirname(root), PWD=root)
    subprocess.run(["git", "-c", "init.defaultBranch=main", "-c", "gc.auto=0", "-c", "maintenance.auto=false",
                    "-c", "core.fsmonitor=false"] + list(args),
                   cwd=root, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)


def make_git(root):
    git(root, "init", "-q")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "init")
    with open(os.path.join(root, "main.py"), "a") as handle:
        handle.write("extra = 1\n")
    path = os.path.join(root, "numbers.txt")
    with open(path) as handle:
        lines = handle.read().split("\n")
    lines[9] = "ten changed"
    del lines[30:32]
    with open(path, "w") as handle:
        handle.write("\n".join(lines))


# (name, args, rows, cols, git?, steps). A step is keys to type, ("wait", seconds) or ("resize", rows, cols).
LEADER = " "
LSP = ("lsp",)  # a step: copy tests/fixtures/lsp/golden_lsp.py into the project and start it for Python files
SCENARIOS = [
    ("start", [], ROWS, COLS, False, []),
    ("open_python", ["main.py"], ROWS, COLS, False, []),
    ("open_markdown_wide", ["notes.md"], ROWS, COLS, False, []),
    ("insert_typing", ["notes.md"], ROWS, COLS, False, ["GAnew line here", ESC]),
    ("visual_line", ["main.py"], ROWS, COLS, False, ["jjVj"]),
    ("visual_block", ["indent.txt"], ROWS, COLS, False, ["j\x16jjl"]),
    ("search_highlight", ["notes.md"], ROWS, COLS, False, ["/needle\r"]),
    ("pending_operator", ["main.py"], ROWS, COLS, False, ["2d"]),
    ("split_horizontal", ["main.py", "notes.md"], ROWS, COLS, False, [":split\r"]),
    ("split_vertical", ["main.py"], ROWS, COLS, False, [":vsplit notes.md\r"]),
    ("tab_pages", ["main.py"], ROWS, COLS, False, [":tabnew notes.md\r", ":tabnew long.txt\r", "gt"]),
    ("bufferline", ["main.py", "notes.md", "long.txt"], ROWS, COLS, False, []),
    ("explore_directory", [], ROWS, COLS, False, [":Explore\r"]),
    ("finder_files", [], ROWS, COLS, False, [LEADER + "ff", "numb"]),
    ("finder_query", [], ROWS, COLS, False, [LEADER + "ff", "alp"]),
    ("finder_grep", [], ROWS, COLS, False, [LEADER + "sg", "return"]),
    ("finder_buffers", ["main.py", "notes.md"], ROWS, COLS, False, [":Buffers\r"]),
    ("command_palette", [], ROWS, COLS, False, [":Commands\r"]),
    ("which_key_leader", [], ROWS, COLS, False, [LEADER, (WAIT, 0.9)]),
    ("which_key_g", ["main.py"], ROWS, COLS, False, ["g", (WAIT, 0.9)]),
    ("which_key_bracket", ["main.py"], ROWS, COLS, False, ["]", (WAIT, 0.9)]),
    ("which_key_ctrl_w", ["main.py"], ROWS, COLS, False, ["\x17", (WAIT, 0.9)]),
    ("keys_browser", [], ROWS, COLS, False, [":Keys\r"]),
    ("file_tree", ["main.py"], ROWS, COLS, False, [LEADER + "e"]),
    ("miller_root", ["src/alpha.c"], ROWS, COLS, False, [LEADER + "E"]),
    ("miller_narrow_60", ["src/alpha.c"], 24, 60, False, [LEADER + "E"]),
    ("plugins_list", [], ROWS, COLS, False, [":Plugins\r"]),
    ("plugin_disable", ["main.py"], ROWS, COLS, False, [":PluginDisable statusline\r"]),
    ("harpoon_pin", ["main.py"], ROWS, COLS, False, [LEADER + "ha", ":e notes.md\r", LEADER + "ha", LEADER + "1"]),
    ("fold_manual", ["main.py"], ROWS, COLS, False, [":set foldmethod=indent\r", "jzc"]),
    ("marks_sign", ["main.py"], ROWS, COLS, False, ["jjmajjmb"]),
    ("indent_guides", ["indent.txt"], ROWS, COLS, False, [":set shiftwidth=4\r"]),
    ("wrap_long_lines", ["long.txt"], ROWS, COLS, False, []),
    ("number_options", ["numbers.txt"], ROWS, COLS, False, [":set number relativenumber\r", "20j"]),
    ("scroll_half_page", ["numbers.txt"], ROWS, COLS, False, ["\x04\x04"]),
    ("theme_light", ["main.py"], ROWS, COLS, False, [":theme default-light\r"]),
    ("theme_tokyonight", ["main.py"], ROWS, COLS, False, [":theme tokyonight\r"]),
    ("error_message", [], ROWS, COLS, False, [":nosuchcommand\r"]),
    ("notify_toast", ["main.py"], ROWS, COLS, False, [":Notify error disk almost full: free some space and try again\r", (WAIT, 0.5)]),
    ("cmdline_substitute", ["notes.md"], ROWS, COLS, False, [":%s/item/ITEM/g\r"]),
    ("surround_and_pairs", ["notes.md"], ROWS, COLS, False, ["ysiw)", "o(a[b", ESC]),
    ("comment_toggle", ["main.py"], ROWS, COLS, False, ["jjjgcc"]),
    ("move_line", ["main.py"], ROWS, COLS, False, ["\x1bj"]),
    ("label_jump", ["main.py"], ROWS, COLS, False, [LEADER + "j", "o"]),
    ("narrow_40", ["main.py", "notes.md"], 24, 40, False, []),
    ("narrow_60_finder", [], 24, 60, False, [LEADER + "ff", "txt"]),
    ("wide_200", ["main.py", "notes.md"], 30, 200, False, [":vsplit notes.md\r"]),
    ("resize_while_split", ["main.py"], ROWS, COLS, False, [":vsplit notes.md\r", ("resize", 20, 70)]),
    ("git_gutter_status", ["main.py", "numbers.txt"], ROWS, COLS, True, [":e numbers.txt\r"]),
    ("git_hunk_jump", ["numbers.txt"], ROWS, COLS, True, ["]h"]),
    ("git_branches", [], ROWS, COLS, True, [":Branches\r"]),
    ("git_tree_letters", ["main.py"], ROWS, COLS, True, [LEADER + "e"]),
    # Recorded on 0.32.3 before any feature left the core (plan core-1.0, C2): the "same UX" oracle of the moves
    # (tests/moves.tsv). The LSP ones talk to tests/fixtures/lsp/golden_lsp.py, never to a real server.
    ("lsp_diagnostics", ["app.py"], ROWS, COLS, False, [LSP]),
    ("lsp_hover", ["app.py"], ROWS, COLS, False, [LSP, "5Gww", "K"]),
    ("lsp_completion_popup", ["app.py"], ROWS, COLS, False, [LSP, ":set lspcomplete=auto\r", "Go", "hel"]),
    ("lsp_signature", ["app.py"], ROWS, COLS, False, [LSP, "Go", "greet("]),
    ("snippet_expand", ["app.py"], ROWS, COLS, False,
     [LSP, ":set lspcomplete=auto\r", "Go", "sni", "\t", "\x19", "first", "\t", "second"]),
    ("completion_ctrl_n", ["notes.md"], ROWS, COLS, False, ["Go", "i", "\x0e", "\x0e"]),
    ("indent_guides_on", ["indent.txt"], ROWS, COLS, False, [":set shiftwidth=4 indentguides\r", "3j"]),
    ("statusline_full", ["main.py"], ROWS, COLS, True, [LSP]),
    ("statusline_extras", ["notes.md", "main.py"], ROWS, COLS, True, [":b2\r", LSP]),
    ("terminal_split", ["main.py"], ROWS, COLS, False, [":Term bottom echo golden_split\r"]),
    ("search_results", [], ROWS, COLS, False, [":Search needle\r"]),
    ("explorer_icons", ["main.py"], ROWS, COLS, False, [":set icons\r", LEADER + "e"]),
    ("ts_highlight_c", ["ts.c"], ROWS, COLS, False, [(WAIT, 0.6)]),
    ("ts_fold_c", ["ts.c"], ROWS, COLS, False, [":set foldmethod=expr\r", (WAIT, 0.6), "zM", "9G"]),
    ("ts_fold_python", ["ts.py"], ROWS, COLS, False, [":set foldmethod=expr\r", (WAIT, 0.6), "zM", "9G"]),
    ("diff_two_windows", ["old.txt"], ROWS, COLS, False, [":diffthis\r", ":vsplit new.txt\r", ":diffthis\r", "2]c"]),
]
MOCK = [
    ("vtext_eol", ["main.py"], ROWS, COLS, False, [":AiShow eol\r"]),
    ("vtext_lines", ["main.py"], ROWS, COLS, False, [":AiShow lines\r", "3j"]),
    ("hl_namespace", ["main.py"], ROWS, COLS, False, [":AiShow highlights\r"]),
]

# Files a scenario adds to the fixed project (before git, so a git scenario has them committed).
APP_PY = ("def greet(name, greeting):\n    return greeting + name\n\n\n"
          "value = greet(\"you\", \"hello\")  # BUG: wrong order\n")
EXTRA_FILES = {name: {"app.py": APP_PY}
               for name in ("lsp_diagnostics", "lsp_hover", "lsp_completion_popup", "lsp_signature", "snippet_expand")}
TS_C = ("#include <stdio.h>\n\n/* one item */\nstruct item {\n    int size;\n    const char *name;\n};\n\n"
        "int total(struct item *it, int extra)\n{\n    int sum = it->size;\n    if (extra > 0) {\n        sum += extra;\n    }\n"
        "    printf(\"%s\\n\", it->name);\n    return sum;\n}\n")
EXTRA_FILES.update({name: {"ts.c": TS_C} for name in ("ts_highlight_c", "ts_fold_c")})
TS_PY = ("import os\n\n\nclass Item:\n    size = 0\n\n    def total(self, extra):\n        if extra > 0:\n            return self.size + extra\n"
         "        return self.size\n\n\ndef main():\n    for name in os.listdir(\".\"):\n        print(f\"{name}\")\n\n\nmain()\n")
EXTRA_FILES["ts_fold_python"] = {"ts.py": TS_PY}

# The scenarios `ts_colours_LANGUAGE`: one file for each language without a golden of its own (c and python have theirs), at most 28 lines
# with the kinds of words the language has. Only the colours are compared, and the golden file has them readable (Term.colours). A tab
# is written as », because an editor or a formatter may take a real one for blanks.
TS_SAMPLES = {
    "java": ("Shape.java", r'''package one.two;

import java.util.List;

/** A shape. */
@Deprecated
public class Shape<T extends Number> implements Runnable {
    private static final int SIDES = 0x1F;
    private final List<T> items;

    public Shape(List<T> items) {
        this.items = items;
    }

    @Override
    public void run() {
        for (T item : items) {
            if (item != null && item.intValue() > SIDES) {
                System.out.println("big\n" + item);
            } else {
                throw new IllegalStateException('x' + "?"); // no
            }
        }
    }
}
'''),
    "javascript": ("a.js", r'''import { one } from "./one.js";

// a class
export class Item extends Base {
  #size = 1.5e3;

  constructor(name) {
    super();
    this.name = name;
  }

  async load(url = `x/${this.name}`) {
    const answer = await fetch(url);
    if (!answer.ok || answer === null) {
      throw new Error("no" + '\n');
    }
    return /a[b-c]+/g.test(answer) ? true : undefined;
  }
}

const twice = (value) => value * 2;
one(twice(3), [1, null], { key: "v" });
'''),
    "typescript": ("a.ts", r'''import type { One } from "./one";

/** what it is */
interface Item<T = string> {
  readonly name: T;
  size?: number;
}

enum Kind { Small = 1, Big }

type Both = Item & { kind: Kind } | null;

export abstract class Box implements Item {
  constructor(public name: string, private one: One) {}

  static make<T>(value: T): Both {
    const found = value as unknown as Both;
    if (found !== null) {
      return found!;
    }
    return { name: `box ${Kind.Big}`, kind: Kind.Small };
  }
}
'''),
    "tsx": ("a.tsx", r'''import React from "react";

type Props = { title: string; count?: number };

// a component
export function Card({ title, count = 0 }: Props) {
  const [open, setOpen] = React.useState<boolean>(false);
  const text = count > 1 ? `${count} items` : "one";
  return (
    <section className="card" onClick={() => setOpen(!open)}>
      <h1>{title}</h1>
      {open && <Body text={text} />}
      plain text
    </section>
  );
}
'''),
    "m31": ("a.m31", r'''/* A module. */

import io;

const int MOST = 12;

/// One thing.
pub type Item {
    pub str name;
    int size = 0;
}

pub int Item.grown(int by) {
    size = size + by;
    if (size > MOST && name != "x\n") {
        return MOST;
    }
    return size;
}

for (int index in 0 .. 3) {
    print(str(Item("a").grown(index)));
}
'''),
    "cpp": ("a.cpp", r'''#include <vector>
#define LIMIT 10

namespace shapes {

// a template
template <typename T>
class Stack final : public Base {
public:
    explicit Stack(int size) : size_(size) {}
    virtual ~Stack() = default;

    const T &top() const noexcept {
        if (items_.empty()) {
            throw std::runtime_error("empty\n");
        }
        return items_.back();
    }

private:
    std::vector<T> items_;
    int size_ = LIMIT;
};

auto twice = [](int value) { return value * 2; };
}  // namespace shapes
'''),
    "lua": ("a.lua", r'''local one = require("one")

-- a table
local M = { size = 0x10, name = 'x', [1] = true }

function M.add(a, ...)
  local sum = a
  for _, value in ipairs({ ... }) do
    if value ~= nil and value > 1.5 then
      sum = sum + value
    end
  end
  return sum
end

function M:show()
  print(("%d\n"):format(self.size), [[long
text]])
  while not self.done do
    self.done = true
  end
end

return M
'''),
    "json": ("a.json", r'''{
  "name": "one\ttwo",
  "size": -1.5e3,
  "flags": [true, false, null],
  "inner": {
    "empty": {},
    "list": [1, "a", ["b"]]
  }
}
'''),
    "yaml": ("a.yaml", r'''%YAML 1.2
---
# a comment
name: plain text
base: &base
  size: 12
  ratio: 1.5
  on: true
  none: null
copy:
  <<: *base
  quoted: "a\tb"
  single: 'it''s'
list:
  - one
  - key: value
  - [a, 2, {b: c}]
script: |
  echo one
  echo two
...
'''),
    "toml": ("a.toml", r'''# a comment
title = "one\ttwo"
path = 'C:\x'

[owner]
name.first = "A"
born = 1979-05-27T07:32:00Z
on = true

[[item]]
size = 0xff
ratio = 1.5
list = [1, 2, "three"]
inner = { a = 1, "b c" = false }
text = """
two
lines"""
'''),
    "markdown": ("a.md", r'''# Title

Some *italic*, **bold** and `code`, a [link](https://a.b).

## Second

* one
* two
  1. inner

> a quote

```json
{"a": [1, true]}
```

| a | b |
|---|---|
| 1 | ~~2~~ |

<b>html</b>

---
'''),
    "c_sharp": ("a.cs", r'''using System;
using System.Collections.Generic;

namespace One.Two;

/// <summary>A record.</summary>
public record Point(int X, int Y);

[Serializable]
public class Shape<T> : IDisposable where T : class
{
    private readonly List<T> items = new();
    public string Name { get; init; } = "none";

    public async Task<int> Count(T? extra)
    {
        foreach (var item in items)
        {
            if (item is null) continue;
            Console.WriteLine($"{item} {Name}\n");
        }
        return items.Count switch { 0 => 1, > 5 => 0x1F, _ => 2 }; // sum
    }
}
'''),
    "go": ("a.go", r'''package main

import (
»"fmt"
»str "strings"
)

// Item is one.
type Item struct {
»Name string `json:"name"`
»size int
}

const limit = 10

func (item *Item) Grow(by int) (total int, err error) {
»defer fmt.Println("done\n", 'x')
»for index := range by {
»»if index > limit || item == nil {
»»»return 0, fmt.Errorf("big %d", index)
»»}
»»item.size += index
»}
»go func() { ch <- true }()
»return item.size, nil
}
'''),
    "rust": ("a.rs", r'''use std::collections::HashMap;

/// An item.
#[derive(Debug, Clone)]
pub struct Item<'a, T: Copy> {
    name: &'a str,
    size: Option<T>,
}

const LIMIT: usize = 1_000;

impl<'a, T: Copy> Item<'a, T> {
    pub fn grow(&mut self, by: u32) -> Result<u32, String> {
        let mut total = 0.5f32;
        for index in 0..by {
            match index {
                0 | 1 => continue,
                n if n > 5 => return Err(format!("big {}\n", n)),
                _ => total += 1.0,
            }
        }
        println!("{total}"); // a macro
        Ok(by)
    }
}
'''),
    "sql": ("a.sql", r'''-- tables
CREATE TABLE item (
    id INTEGER PRIMARY KEY,
    name VARCHAR(20) NOT NULL DEFAULT 'none',
    owner_id INTEGER REFERENCES owner (id) ON DELETE CASCADE,
    FOREIGN KEY (owner_id) REFERENCES owner (id)
);

/* a query */
SELECT i.name, count(*) AS total, sum(size) / 1.5
FROM item AS i
LEFT JOIN owner o ON o.id = i.owner_id
WHERE i.size > 10 AND i.name LIKE 'a%' OR o.id IS NULL
GROUP BY i.name
ORDER BY total DESC
LIMIT 5;

INSERT INTO item (id, name) VALUES (1, 'one'), (2, NULL);
UPDATE item SET name = 'two' WHERE id = 1;
'''),
    "bash": ("a.sh", r'''#!/bin/bash
# a comment
set -euo pipefail
name="x ${1:-none} $HOME"
export COUNT=3

grow() {
    local total=$((COUNT + 1))
    for item in "$@" *.txt; do
        if [ -f "$item" ] && [[ $item != 'a' ]]; then
            echo "$(basename "$item")" | sed -e 's/a/b/' > /dev/null 2>&1
        elif test -z "$name"; then
            return 1
        fi
    done
    case $total in
        1|2) echo one ;;
        *) printf '%s\n' "$total" ;;
    esac
}

cat <<EOF
text $name
EOF
'''),
    "html": ("a.html", r'''<!DOCTYPE html>
<html lang="en">
  <head>
    <title>One</title>
    <style>
      p { color: red; }
    </style>
    <script>
      const one = "x"; // c
    </script>
  </head>
  <body>
    <!-- a comment -->
    <h1 id=top>Title</h1>
    <p class="a b">Text &amp; <b>bold</b><br/></p>
    <a href="https://a.b">link</a>
    <input disabled>
  </body>
</html>
'''),
    "css": ("a.css", r'''@import url("one.css");
@media screen and (min-width: 40em) {
  /* a comment */
  ul > li.item:hover, #top::before {
    color: #ff00aa;
    margin: 0 auto 1.5rem;
    content: "x\201C";
    background: url(a.png) no-repeat;
    width: calc(100% - var(--gap)) !important;
  }
}

:root {
  --gap: 10px;
}

a[href^="http"] {
  transition: opacity 0.3s ease-in-out;
}
'''),
    "xml": ("a.xml", r'''<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE note [
  <!ELEMENT note (to, body)>
  <!ENTITY me "One">
]>
<!-- a comment -->
<note id="1" xml:lang='en'>
  <to>Two &amp; &me;</to>
  <body>
    text
    <![CDATA[ a < b ]]>
  </body>
  <empty/>
</note>
'''),
    "ini": ("a.ini", r'''; a comment
# another
root = true

[section one]
name = value
size=12
path = /a/b "c"

[other]
on = false
'''),
    "dockerfile": ("Dockerfile", r'''# syntax=docker/dockerfile:1
ARG VERSION=3.19
FROM alpine:${VERSION} AS build
LABEL name="one" size=2
ENV PATH=/a:$PATH
WORKDIR /src
COPY --from=base --chown=me:me . /src/
RUN apk add --no-cache gcc \
    && echo "done $VERSION" | tee log
EXPOSE 80/tcp
USER me
HEALTHCHECK --interval=5s CMD curl -f http://a/
ENTRYPOINT ["sh", "-c"]
CMD ["run", "all"]
'''),
    "make": ("Makefile", r'''# a comment
CC ?= gcc
FILES := $(wildcard *.c)
export PATH

include rules.mk

ifeq ($(DEBUG),1)
CFLAGS += -g
endif

.PHONY: all clean

all: $(FILES:.c=.o) | out
»@echo "one $@ $<"
»$(CC) $(CFLAGS) -o $@ $^

%.o: %.c
»$(CC) -c $< && echo done

clean:
»-rm -f *.o
'''),
    "diff": ("a.diff", r'''diff --git a/one.txt b/one.txt
index 83db48f..bf269f4 100644
--- a/one.txt
+++ b/one.txt
@@ -1,4 +1,4 @@ context
 same
-old line
+new line
 same
diff --git a/two.txt b/two.txt
new file mode 100644
--- /dev/null
+++ b/two.txt
@@ -0,0 +1 @@
+one
'''),
}
PARSED = "parsed"  # a step: until `:TSInfo` says that the file has its tree
for language, (file, text) in TS_SAMPLES.items():
    EXTRA_FILES["ts_colours_" + language] = {file: text.replace("»", "\t")}
    SCENARIOS.append(("ts_colours_" + language, [file], ROWS, COLS, False, [PARSED]))
SAME_LINES = "".join("line %d\n" % i for i in range(30))
EXTRA_FILES["diff_two_windows"] = {
    "old.txt": "title\n\nfirst line of the text\nsecond line\nthird line\nonly in the old text\n" + SAME_LINES,
    "new.txt": "title\n\nfirst line of this text\nadded one\nadded two\nsecond line\nthird line\n" + SAME_LINES,
}
# Environment a scenario adds: the terminal runs its command with a known shell.
EXTRA_ENV = {"terminal_split": {"SHELL": "/bin/sh", "PS1": "$ "},
             # `:set icons` looks at the terminal and the locale to choose the symbols
             "explorer_icons": {"TERM_PROGRAM": "", "LC_ALL": "C.UTF-8"}}
# a language server that is installed here would add its signs and colours
EXTRA_ENV.update({"ts_colours_" + language: {"PATH": "/nonexistent"} for language in TS_SAMPLES})
GOLDEN_LSP = os.path.join(HERE, "fixtures", "lsp", "golden_lsp.py")


class Term:
    def __init__(self, binary, root, args, rows, cols, env, keymap="NONE"):
        self.ed = uxperf.Editor(binary, root, args, rows, cols, env=env, keymap=keymap)
        self.rows, self.cols = rows, cols
        self.screen = pyte.Screen(cols, rows)
        self.stream = pyte.ByteStream(self.screen)
        self.fed = 0
        self.settle(0.4)

    def settle(self, quiet=0.25):
        self.ed.settle(quiet, 8)
        data = bytes(self.ed.raw[self.fed:])
        self.fed = len(self.ed.raw)
        self.stream.feed(data)

    def screen_text(self):
        buf = self.screen.buffer
        return ["".join(buf[y][x].data or " " for x in range(self.cols)) for y in range(self.rows)]

    def settle_stable(self, rounds=3, limit=20.0):
        """Wait until the screen is the same for `rounds` quiet periods in a row and no list says it is still
        loading (a finder title ends in ` ... `): results that stream in (grep, files, git) arrive later on a
        loaded machine, and the screen is only comparable once they all have."""
        end = time.time() + limit
        same, last = 0, None
        while time.time() < end:
            self.settle(0.3)
            now = self.screen_text()
            loading = any(" ... " in row and ("\u256d" in row or "\u2500" in row) for row in now)
            if now == last and not loading:
                same += 1
                if same >= rounds:
                    return
            else:
                same = 0
            last = now

    def type(self, keys):
        self.ed.send(keys)
        self.settle()
        self.settle_stable()

    def resize(self, rows, cols):
        self.ed.resize(rows, cols)
        self.rows, self.cols = rows, cols
        self.screen.resize(rows, cols)
        self.settle(0.4)

    def snapshot(self):
        buf = self.screen.buffer
        text = []
        style = hashlib.sha1()
        for y in range(self.rows):
            row = []
            for x in range(self.cols):
                cell = buf[y][x]
                row.append(cell.data or " ")
                style.update(("%s|%s|%s|%d%d%d%d%d;" % (cell.fg, cell.bg, "", cell.bold, cell.italics, cell.underscore,
                                                       cell.reverse, cell.strikethrough)).encode())
            text.append("".join(row).rstrip())
        return {
            "text": text,
            "style": style.hexdigest(),
            "cursor": [self.screen.cursor.y, self.screen.cursor.x, bool(self.screen.cursor.hidden)],
            "bytes": len(self.ed.raw),
            "raw": hashlib.sha1(bytes(self.ed.raw)).hexdigest(),
        }

    def colours(self):
        """The colour of every character of the text rows, readable: a letter for each, and what the letters stand for."""
        letters, rows = {}, []
        for y in range(self.rows - 2):
            row = []
            for x in range(self.cols):
                cell = self.screen.buffer[y][x]
                if cell.data in ("", " "):
                    row.append(" ")
                    continue
                look = " ".join([cell.fg] + [name for name in ("bold", "italics", "underscore", "strikethrough") if getattr(cell, name)])
                row.append(letters.setdefault(look, chr(ord("a") + len(letters))))
            rows.append("".join(row).rstrip())
        return {"rows": rows, "looks": {letter: look for look, letter in letters.items()}}

    def close(self):
        self.ed.close()


def run_scenario(binary, scratch, spec):
    name, args, rows, cols, is_git, steps = spec
    root = os.path.realpath(os.path.join(scratch, name))
    shutil.rmtree(root, ignore_errors=True)
    os.makedirs(root)
    make_project(root)
    for path, body in EXTRA_FILES.get(name, {}).items():
        with open(os.path.join(root, path), "w", encoding="utf-8") as handle:
            handle.write(body)
    if is_git:
        make_git(root)
    env = {"M3_NO_ANIM": "1", "TUI_WIDTH_PROBE": "off", "PWD": root, "GIT_CEILING_DIRECTORIES": os.path.dirname(root),
           "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1"}
    if not name.startswith(("ts_", "miller_")):   # miller's goldens show a C file in the colours of its tree
        # the colours of the syntax tree come when the parser's thread is done, between any two frames: off where the bytes are compared
        env["M3_NO_TREESITTER"] = "1"
    env.update(EXTRA_ENV.get(name, {}))
    if LSP in steps:
        # the command line shows the server's command: a short relative name keeps the screen the same in every scratch
        shutil.copy(GOLDEN_LSP, os.path.join(root, ".golden_lsp.py"))
    term = Term(binary, root, args, rows, cols, env)
    try:
        for step in steps:
            if step == LSP:
                term.type(":Lsp server python python3 .golden_lsp.py\r")   # configures and starts it
            elif step == PARSED:
                for _ in range(100):
                    term.ed.send(":TSInfo\r")
                    term.settle(0.1)
                    is_parsed = any("This buffer" in row and ": parsed" in row for row in term.screen_text())
                    term.ed.send("q")
                    term.settle(0.1)
                    if is_parsed:
                        break
            elif isinstance(step, tuple):
                if step[0] == WAIT:
                    term.ed.settle(step[1], 8)
                    term.settle(0.3)
                elif step[0] == "resize":
                    term.resize(step[1], step[2])
            else:
                term.type(step)
        term.settle(0.4)
        term.settle_stable()
        if name.startswith("ts_colours_"):
            return term.colours()
        return term.snapshot()
    finally:
        term.close()


# ripgrep walks the tree with several threads, so which file's hits come first (and so which row is selected and
# where the matched letters fall) depends on how the threads were scheduled: on a loaded machine another file wins.
# The results of these scenarios are compared as a set of rows: the same rows, in any order, with no selection
# marker, no cell styles and no cursor position (the hidden cursor ends where the last row was drawn).
ORDER_FREE = ("finder_grep",)


def order_free(text):
    """`text` with the result rows of a grep list (` │ > path:line: ...│`) sorted among their own places."""
    import re
    pattern = re.compile(r"^(.{1,2}\u2502 )[ >]( \S+:\d+: .*)$")
    places = [y for y, row in enumerate(text) if pattern.match(row)]
    rows = sorted(pattern.sub(lambda m: m.group(1) + " " + m.group(2), text[y]) for y in places)
    out = list(text)
    for y, row in zip(places, rows):
        out[y] = row
    return out


def is_loose(name):
    """The finder streams its results across frames: its screen is deterministic once it is quiet, its byte count
    and byte stream depend on where the frame boundaries fell. Everything else is compared byte for byte."""
    return name.startswith("finder_") or name.endswith("_finder")


# The file tree asks git for its letters in the background: under load the cursor and the frame boundaries move while the
# text and styles do not.
TIMING_SENSITIVE = ("git_tree_letters",)
# A language server, a child process or the parser's thread answers in its own time: where its answer falls among the editor's frames moves
# the byte count and the byte stream, never the settled screen (text, styles, cursor), which is compared exactly.
ASYNC_FRAMES = ("lsp_diagnostics", "lsp_hover", "lsp_completion_popup", "lsp_signature", "snippet_expand",
                "statusline_full", "statusline_extras", "terminal_split", "ts_highlight_c", "ts_fold_c", "ts_fold_python")


def diff_text(old, new):
    out = []
    for y in range(max(len(old), len(new))):
        a = old[y] if y < len(old) else ""
        b = new[y] if y < len(new) else ""
        if a != b:
            out.append("    row %2d golden %r" % (y, a))
            out.append("           now    %r" % b)
    return out


def main():
    argv = sys.argv[1:]
    if not argv or argv[0].startswith("--"):
        if argv and argv[0] == "--list":
            print("\n".join(spec[0] for spec in SCENARIOS))
            return 0
        print(__doc__)
        return 2
    binary = os.path.abspath(argv[0])
    golden = DEFAULT_GOLDEN
    record = False
    raw = False
    only = None
    scratch = None
    scenarios = SCENARIOS
    rest = argv[1:]
    while rest:
        flag = rest.pop(0)
        if flag == "--record":
            record = True
            if rest and not rest[0].startswith("--"):
                golden = os.path.abspath(rest.pop(0))
        elif flag == "--golden":
            golden = os.path.abspath(rest.pop(0))
        elif flag == "--only":
            only = set(rest.pop(0).split(","))
        elif flag == "--mocks":
            scenarios = MOCK
        elif flag == "--raw":
            raw = True
        elif flag == "--scratch":
            scratch = os.path.realpath(rest.pop(0))
        elif flag == "--list":
            print("\n".join(spec[0] for spec in SCENARIOS))
            return 0
        else:
            print("unknown flag " + flag)
            return 2
    have_git = shutil.which("git") is not None
    own_scratch = scratch is None
    if own_scratch:
        scratch = os.path.realpath(tempfile.mkdtemp(prefix="m3screens"))
    os.makedirs(scratch, exist_ok=True)
    expected = {}
    if not record:
        if not os.path.exists(golden):
            print("no golden file: " + golden + " (record one with --record)")
            return 2
        with open(golden) as handle:
            expected = json.load(handle)["scenarios"]
    results = {}
    failures = 0
    checked = 0
    try:
        for spec in scenarios:
            name = spec[0]
            if only is not None and name not in only:
                continue
            if spec[4] and not have_git:
                print("skip %s: git is not installed" % name)
                continue
            now = run_scenario(binary, scratch, spec)
            results[name] = now
            if record:
                continue
            checked += 1
            gold = expected.get(name)
            if gold is None:
                print("FAIL %s: not in the golden file" % name)
                failures += 1
                continue
            problems = []
            if "looks" in gold:
                if gold != now:
                    failures += 1
                    print("FAIL %s: colours differ; golden %s, now %s" % (name, gold["looks"], now["looks"]))
                    print("\n".join(diff_text(gold["rows"], now["rows"])))
                continue
            gold_text, now_text = gold["text"], now["text"]
            if name in ORDER_FREE:
                gold_text, now_text = order_free(gold_text), order_free(now_text)
            if gold_text != now_text:
                problems.append("text differs")
                problems.extend(diff_text(gold_text, now_text))
            if gold["style"] != now["style"] and name not in ORDER_FREE:
                problems.append("cell styles differ")
            if name not in TIMING_SENSITIVE and name not in ORDER_FREE and gold["cursor"] != now["cursor"]:
                problems.append("cursor golden %s now %s" % (gold["cursor"], now["cursor"]))
            loose = is_loose(name) or name in TIMING_SENSITIVE or name in ASYNC_FRAMES
            if not loose and gold["bytes"] != now["bytes"]:
                problems.append("pty bytes golden %d now %d" % (gold["bytes"], now["bytes"]))
            if raw and not loose and gold["raw"] != now["raw"]:
                problems.append("raw pty stream differs")
            if problems:
                failures += 1
                print("FAIL %s" % name)
                for line in problems:
                    print("  " + line if not line.startswith("    ") else line)
    finally:
        if own_scratch:
            shutil.rmtree(scratch, ignore_errors=True)
    if record:
        os.makedirs(os.path.dirname(golden), exist_ok=True)
        recorded_from = os.path.basename(binary)
        if (only is not None or scenarios is MOCK) and os.path.exists(golden):
            # --only --record (and --mocks --record) updates those scenarios and keeps the rest of the file
            with open(golden) as handle:
                kept = json.load(handle)
            recorded_from = kept.get("recorded_from", recorded_from)
            kept["scenarios"].update(results)
            results = kept["scenarios"]
        with open(golden, "w") as handle:
            json.dump({"recorded_from": recorded_from, "rows": ROWS, "cols": COLS, "scenarios": results},
                      handle, indent=1, sort_keys=True, ensure_ascii=False)
            handle.write("\n")
        print("recorded %d scenarios in %s" % (len(results), golden))
        return 0
    print("screen_pty: %d scenarios, %d differ" % (checked, failures))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
