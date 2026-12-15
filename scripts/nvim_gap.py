#!/usr/bin/env python3
"""Derive the owner's Neovim keymap and plugin list and check docs/NVIM-GAP.md covers all of it.

    python3 scripts/nvim_gap.py NVIM_DIR [--doc PATH] [--check]
    python3 scripts/nvim_gap.py NVIM_DIR --inventory
    python3 scripts/nvim_gap.py NVIM_DIR --missing

NVIM_DIR is a Neovim config directory (normally ~/.config/nvim). PATH defaults to docs/NVIM-GAP.md of this repository.

The inventory has three kinds of item, each with an id:
  lock:NAME          every entry of lazy-lock.json (what lazy.nvim has installed, dependencies included)
  spec:FILE.lua      every plugin spec file lua/plugins/*.lua
  map:MODE:LHS       every active mapping of lua/config/keymaps.lua (commented-out lines are not active; <Leader> is
                     written <leader>; a mapping for several modes gives one id per mode)

docs/NVIM-GAP.md holds the verdict tables (tables with a "verdict" column). A table row covers the ids written in backticks in its first cell (one row may cover
several ids, such as a spec file and its lock entry). Its other cells, by header name:
  verdict   have | add-core | add-plugin | post-1.0 | declined: REASON  (the first word decides; declined needs a reason)
  review    pending | accepted (K1..K12 or owner YYYY-MM-DD) | vetoed: TEXT

--check     (the default) exit 0 when every inventory id has exactly one row with a valid verdict and review and no row names an
            id the config does not have; exit 1 with one line per finding; exit 2 on a usage error.
--inventory print every id with what was read for it (the repositories, disabled specs and keys of a spec file), for writing rows.
--missing   print a skeleton table row for every id the doc does not cover yet.
"""

import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_DOC = os.path.join(ROOT, "docs", "NVIM-GAP.md")

VERDICTS = ("have", "add-core", "add-plugin", "post-1.0", "declined")
K_DECISIONS = {"K%d" % i for i in range(1, 13)}

LUA_STRING = r'"(?:[^"\\]|\\.)*"|\'(?:[^\'\\]|\\.)*\'|\[\[.*?\]\]'
MAP_CALL = re.compile(r'\b(?:map|vim\.keymap\.set)\(\s*(?P<mode>' + LUA_STRING + r'|\{[^}]*\})\s*,\s*(?P<lhs>' + LUA_STRING + r')',
                      re.S)
REPO = re.compile(r'["\']([A-Za-z0-9][A-Za-z0-9_.-]*/[A-Za-z0-9_.-]+)["\']')
URL = re.compile(r'url\s*=\s*"([^"]+)"')
KEY_STRING = re.compile(r'["\'](<[lL]eader>[^"\']*)["\']')


def lua_unquote(s):
    """The value of a Lua string literal (the escapes a key needs: \\\\, \\", \\')."""
    if s.startswith("[["):
        return s[2:-2]
    return re.sub(r"\\(.)", r"\1", s[1:-1])


def strip_comments(text):
    """Text without Lua comments: whole-line `--` comments and `--[[ ]]` blocks (trailing comments after code stay)."""
    text = re.sub(r"--\[\[.*?\]\]", "", text, flags=re.S)
    return "\n".join("" if line.lstrip().startswith("--") else line for line in text.split("\n"))


def normalize_lhs(lhs):
    return re.sub(r"(?i)<leader>", "<leader>", lhs)


def read_maps(path):
    """The map ids of a keymaps.lua: (id, line number)."""
    with open(path, encoding="utf-8") as f:
        raw = f.read()
    text = strip_comments(raw)
    out = []
    for m in MAP_CALL.finditer(text):
        mode = m.group("mode")
        modes = [lua_unquote(x) for x in re.findall(LUA_STRING, mode)] if mode.startswith("{") else [lua_unquote(mode)]
        lhs = normalize_lhs(lua_unquote(m.group("lhs")))
        line = text.count("\n", 0, m.start()) + 1
        for md in modes:
            out.append(("map:%s:%s" % (md, lhs), line))
    return out


def spec_info(path):
    """What a spec file declares: its repositories (or url), whether it disables something, and the keys it binds."""
    with open(path, encoding="utf-8") as f:
        text = strip_comments(f.read())
    repos = []
    for r in REPO.findall(text) + URL.findall(text):
        if r not in repos:
            repos.append(r)
    disabled = len(re.findall(r"\benabled\s*=\s*false\b", text))
    keys = []
    for m in MAP_CALL.finditer(text):
        k = normalize_lhs(lua_unquote(m.group("lhs")))
        if k not in keys:
            keys.append(k)
    for k in KEY_STRING.findall(text):
        k = normalize_lhs(k)
        if k not in keys:
            keys.append(k)
    return repos, disabled, keys


def inventory(nvim):
    """Every inventory item: (id, source, detail)."""
    items = []
    lock = os.path.join(nvim, "lazy-lock.json")
    if os.path.isfile(lock):
        with open(lock, encoding="utf-8") as f:
            for name in json.load(f):
                items.append(("lock:" + name, "lazy-lock.json", ""))
    plugdir = os.path.join(nvim, "lua", "plugins")
    if os.path.isdir(plugdir):
        for name in sorted(os.listdir(plugdir), key=str.lower):
            if name.endswith(".lua"):
                repos, disabled, keys = spec_info(os.path.join(plugdir, name))
                detail = "repos: %s" % (", ".join(repos) or "-")
                if disabled:
                    detail += "; enabled = false x%d" % disabled
                if keys:
                    detail += "; keys: %s" % " ".join(keys)
                items.append(("spec:" + name, "lua/plugins/" + name, detail))
    keymaps = os.path.join(nvim, "lua", "config", "keymaps.lua")
    if os.path.isfile(keymaps):
        for ident, line in read_maps(keymaps):
            items.append((ident, "lua/config/keymaps.lua:%d" % line, ""))
    return items


def split_row(line):
    """The cells of a markdown table line; `\\|` is a literal bar."""
    body = line.strip()
    if body.startswith("|"):
        body = body[1:]
    if body.endswith("|") and not body.endswith("\\|"):
        body = body[:-1]
    cells = re.split(r"(?<!\\)\|", body)
    return [c.strip().replace("\\|", "|") for c in cells]


ID_TOKEN = re.compile(r"`((?:lock|spec|map):[^`]+)`")


def read_doc(path):
    """The verdict rows of the doc: (line number, ids, verdict cell, review cell) for every row of a table with a verdict column
    whose first cell names an id."""
    rows = []
    header = None
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            if not line.lstrip().startswith("|"):
                header = None
                continue
            cells = split_row(line)
            if header is None:
                header = [c.lower() for c in cells]
                continue
            if all(re.fullmatch(r":?-+:?", c) for c in cells if c):
                continue
            col = {name: i for i, name in enumerate(header)}
            ids = ID_TOKEN.findall(cells[0]) if cells else []
            if not ids or "verdict" not in col:
                continue
            verdict = cells[col["verdict"]] if "verdict" in col and col["verdict"] < len(cells) else None
            review = cells[col["review"]] if "review" in col and col["review"] < len(cells) else None
            rows.append((n, ids, verdict, review))
    return rows


def check_verdict(v):
    if v is None:
        return "no verdict column"
    word = re.match(r"[a-z0-9.-]+", v)
    word = word.group(0) if word else ""
    if word not in VERDICTS:
        return "verdict %r is not one of %s" % (v, " / ".join(VERDICTS))
    if word == "declined" and not re.match(r"declined\s*:\s*\S", v):
        return "a declined row needs a reason (declined: REASON)"
    return None


def check_review(r):
    if r is None:
        return "no review column"
    if r == "pending" or re.match(r"vetoed\s*:\s*\S", r):
        return None
    m = re.fullmatch(r"accepted \(([^)]*)\)", r)
    if not m:
        return "review %r is not pending, accepted (K..|owner DATE) or vetoed: TEXT" % r
    refs = [x.strip() for x in re.split(r"[,;]", m.group(1))]
    for ref in refs:
        if ref in K_DECISIONS or re.fullmatch(r"owner \d{4}-\d{2}-\d{2}", ref):
            continue
        return "accepted row cites %r: only K1..K12 or 'owner YYYY-MM-DD' back an acceptance" % ref
    return None


def check(nvim, doc):
    items = inventory(nvim)
    want = {ident: src for ident, src, _ in items}
    findings = []
    if not items:
        findings.append("%s: no lazy-lock.json, lua/plugins/*.lua or lua/config/keymaps.lua found" % nvim)
    seen = {}
    rel = os.path.relpath(doc)
    for n, ids, verdict, review in read_doc(doc):
        for ident in ids:
            if ident in seen:
                findings.append("%s:%d: %s already has a row at line %d" % (rel, n, ident, seen[ident]))
            else:
                seen[ident] = n
            if ident not in want:
                findings.append("%s:%d: %s is not in the config (stale row, or a typo)" % (rel, n, ident))
        for problem in (check_verdict(verdict), check_review(review)):
            if problem:
                findings.append("%s:%d: %s" % (rel, n, problem))
    for ident, src, _ in items:
        if ident not in seen:
            findings.append("%s: %s (%s) has no row" % (rel, ident, src))
    return items, findings


def main(argv):
    args = list(argv)
    mode = "check"
    doc = DEFAULT_DOC
    nvim = None
    while args:
        a = args.pop(0)
        if a in ("--check", "--inventory", "--missing"):
            mode = a[2:]
        elif a == "--doc" and args:
            doc = args.pop(0)
        elif a in ("-h", "--help"):
            print(__doc__)
            return 0
        elif a.startswith("-") or nvim is not None:
            sys.stderr.write("nvim_gap: unknown argument %s\n%s" % (a, __doc__))
            return 2
        else:
            nvim = a
    if nvim is None or not os.path.isdir(nvim):
        sys.stderr.write("nvim_gap: NVIM_DIR is required and must be a directory\n")
        return 2
    if mode == "inventory":
        for ident, src, detail in inventory(nvim):
            print("%s\t%s%s" % (ident, src, ("\t" + detail) if detail else ""))
        return 0
    if not os.path.isfile(doc):
        sys.stderr.write("nvim_gap: no doc at %s\n" % doc)
        return 2
    items, findings = check(nvim, doc)
    if mode == "missing":
        covered = {i for _, ids, _, _ in read_doc(doc) for i in ids}
        for ident, src, detail in items:
            if ident not in covered:
                print("| `%s` | %s | | | | pending |" % (ident.replace("|", "\\|"), detail or src))
        return 0
    for f in findings:
        print(f)
    counts = {}
    for _, ids, verdict, review in read_doc(doc):
        word = (re.match(r"[a-z0-9.-]+", verdict or "") or [None])[0]
        counts[word] = counts.get(word, 0) + 1
    if findings:
        print("nvim_gap: %d finding(s)" % len(findings))
        return 1
    print("nvim_gap: %d ids in %d rows, all covered (%s)" % (
        len(items), sum(counts.values()), ", ".join("%s %d" % (k, counts[k]) for k in VERDICTS if k in counts)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
