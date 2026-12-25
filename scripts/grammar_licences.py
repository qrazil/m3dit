#!/usr/bin/env python3
"""Licence audit of tree-sitter grammars and query files before any of them is vendored (docs/TREE-SITTER.md 7).

    python3 scripts/grammar_licences.py [--langs c,lua,...] [--nvim-ts DIR] [--textobjects-rev SHA]
                                        [--cache DIR] [--markdown OUT] [--check DOC]

For each language it reads the grammar's repository URL and location from nvim-treesitter's parsers.lua and
the pinned revision from its lockfile.json, fetches the grammar repository's licence file and checks that
`<location>/src/grammar.json` exists at that revision (grove reads grammar.json, never parser.c). Query
files are the language's `queries/<lang>/*.scm` in the nvim-treesitter checkout, with every `; inherits:`
language followed, plus `textobjects.scm` from nvim-treesitter-textobjects at --textobjects-rev.

A licence is classified from its text: MIT, Apache-2.0, MPL-2.0, or `unknown`. Exit 1 when any file is
`unknown` or not one of the three allowed licences, or a grammar.json is missing. --markdown writes the
per-file table that docs/GRAMMAR-LICENCES.md holds; --check DOC fails when DOC lacks a row of that table.

What is vendored (plugins/treesitter/grammars/LANG) is compared with it: the grammar.json is that of the revision, and the
licence beside it is an allowed one (`m31` is the owner's own grammar and has only that). NOTICE.md there says which query
files are changed.

Network: raw.githubusercontent.com only, one request per file, cached in --cache (default
$TMPDIR/grammar-licences). No authentication, a generic user agent.
"""
import argparse
import json
import os
import re
import sys
import tempfile
import urllib.error
import urllib.request

ALLOWED = ("MIT", "Apache-2.0", "MPL-2.0")
DEFAULT_LANGS = ("c,lua,json,python,javascript,typescript,tsx,cpp,java,rust,html,vim,vimdoc,query,groovy,"
                 "yaml,toml,markdown,markdown_inline,c_sharp,go,sql,bash,css,xml,ini,dockerfile,make,diff")
# written by m3's owner, not from a repository of parsers.lua: the licence beside the files is all there is
OWN = ("m31",)
VENDORED = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "plugins", "treesitter", "grammars")
TEXTOBJECTS_URL = "https://github.com/nvim-treesitter/nvim-treesitter-textobjects"
TEXTOBJECTS_REV = "5ca4aaa6efdcc59be46b95a3e876300cfead05ef"
NVIM_TS_URL = "https://github.com/nvim-treesitter/nvim-treesitter"
LICENCE_NAMES = ("LICENSE", "LICENSE.md", "LICENSE.txt", "LICENCE", "COPYING", "license", "LICENSE-MIT")


def classify(text):
    if text is None:
        return "unknown"
    flat = " ".join(text.split())
    if "Mozilla Public License Version 2.0" in flat or "Mozilla Public License, version 2.0" in flat:
        return "MPL-2.0"
    if "Apache License" in flat and "Version 2.0" in flat:
        return "Apache-2.0"
    if "Permission is hereby granted, free of charge" in flat and "WITHOUT WARRANTY OF ANY KIND" in flat:
        return "MIT"
    return "unknown"


class Fetcher:
    def __init__(self, cache):
        self.cache = cache
        os.makedirs(cache, exist_ok=True)

    def get(self, url):
        """The body at `url`, or None on 404."""
        key = os.path.join(self.cache, re.sub(r"[^A-Za-z0-9._-]", "_", url))
        if os.path.exists(key):
            with open(key, encoding="utf-8", errors="replace") as f:
                body = f.read()
            return None if body == "\0missing" else body
        request = urllib.request.Request(url, headers={"User-Agent": "grammar-licence-audit"})
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                body = response.read().decode("utf-8", errors="replace")
        except urllib.error.HTTPError as error:
            if error.code != 404:
                raise
            body = None
        with open(key, "w", encoding="utf-8") as f:
            f.write("\0missing" if body is None else body)
        return body


def raw(url, rev, path):
    owner_repo = url.rstrip("/").removeprefix("https://github.com/").removesuffix(".git")
    return "https://raw.githubusercontent.com/%s/%s/%s" % (owner_repo, rev, path)


def parsers_info(nvim_ts):
    """{lang: (url, location)} from parsers.lua."""
    text = open(os.path.join(nvim_ts, "lua", "nvim-treesitter", "parsers.lua"), encoding="utf-8").read()
    out = {}
    for match in re.finditer(r"^list\.(\w+) = \{(.*?)^\}", text, re.S | re.M):
        body = match.group(2)
        url = re.search(r'url = "([^"]+)"', body)
        location = re.search(r'location = "([^"]+)"', body)
        if url:
            out[match.group(1)] = (url.group(1), location.group(1) if location else "")
    return out


def query_files(nvim_ts, lang, seen=None):
    """[(lang, file name)] for `lang` and every language it inherits from, each once."""
    seen = set() if seen is None else seen
    if lang in seen:
        return []
    seen.add(lang)
    directory = os.path.join(nvim_ts, "queries", lang)
    out = []
    if not os.path.isdir(directory):
        return out
    for name in sorted(os.listdir(directory)):
        if not name.endswith(".scm"):
            continue
        out.append((lang, name))
        with open(os.path.join(directory, name), encoding="utf-8") as f:
            for line in f:
                found = re.match(r"^;+\s*inherits:?\s*(.+)$", line)
                if found:
                    for parent in found.group(1).split(","):
                        parent = parent.strip().strip("()")
                        if parent:
                            out.extend(query_files(nvim_ts, parent, seen))
    return out


def git_head(directory):
    head = open(os.path.join(directory, ".git", "HEAD")).read().strip()
    if head.startswith("ref: "):
        ref = os.path.join(directory, ".git", head[5:])
        if os.path.exists(ref):
            return open(ref).read().strip()
        for line in open(os.path.join(directory, ".git", "packed-refs")):
            if line.strip().endswith(head[5:]):
                return line.split()[0]
    return head


def audit(args):
    fetch = Fetcher(args.cache)
    info = parsers_info(args.nvim_ts)
    lock = json.load(open(os.path.join(args.nvim_ts, "lockfile.json")))
    nvim_rev = git_head(args.nvim_ts)
    nvim_licence = classify(open(os.path.join(args.nvim_ts, "LICENSE"), encoding="utf-8").read())
    textobjects_licence = None
    for name in LICENCE_NAMES:
        body = fetch.get(raw(TEXTOBJECTS_URL, args.textobjects_rev, name))
        if body is not None:
            textobjects_licence = classify(body)
            break
    rows = []      # (kind, lang, file, source url, commit, licence, note)
    problems = []
    for lang in args.langs.split(","):
        if lang not in info or lang not in lock:
            problems.append("%s: not in parsers.lua or lockfile.json" % lang)
            continue
        url, location = info[lang]
        rev = lock[lang]["revision"]
        licence, licence_file = "unknown", None
        for base in ([location] if location else []) + [""]:
            for name in LICENCE_NAMES:
                body = fetch.get(raw(url, rev, (base + "/" if base else "") + name))
                if body is not None:
                    licence, licence_file = classify(body), (base + "/" if base else "") + name
                    break
            if licence_file:
                break
        grammar_path = (location + "/" if location else "") + "src/grammar.json"
        has_grammar = fetch.get(raw(url, rev, grammar_path)) is not None
        note = "licence file %s" % licence_file if licence_file else "no licence file found"
        if not has_grammar:
            problems.append("%s: %s missing at %s" % (lang, grammar_path, rev))
            note += "; grammar.json MISSING"
        rows.append(("grammar", lang, grammar_path, url, rev, licence, note))
        for owner, name in query_files(args.nvim_ts, lang):
            via = "" if owner == lang else "inherited from %s" % owner
            rows.append(("query", lang, "queries/%s/%s" % (owner, name), NVIM_TS_URL, nvim_rev, nvim_licence, via))
        textobjects = "queries/%s/textobjects.scm" % lang
        if fetch.get(raw(TEXTOBJECTS_URL, args.textobjects_rev, textobjects)) is not None:
            rows.append(("query", lang, textobjects, TEXTOBJECTS_URL, args.textobjects_rev, textobjects_licence or "unknown", ""))
    for row in rows:
        if row[5] not in ALLOWED:
            problems.append("%s %s: licence %s" % (row[1], row[2], row[5]))
    return rows, problems


def check_vendored(rows, cache):
    """Problems of the files that are in this repository."""
    fetch = Fetcher(cache)
    sources = {row[1]: row for row in rows if row[0] == "grammar"}
    problems = []
    for lang in sorted(os.listdir(VENDORED)):
        directory = os.path.join(VENDORED, lang)
        if not os.path.isdir(directory):
            continue
        licence = "unknown"
        for name in LICENCE_NAMES:
            if os.path.exists(os.path.join(directory, name)):
                licence = classify(open(os.path.join(directory, name), encoding="utf-8").read())
        if licence not in ALLOWED:
            problems.append("%s: licence %s" % (directory, licence))
        if lang in OWN:
            continue
        if lang not in sources:
            problems.append("%s: not one of --langs" % directory)
            continue
        _, _, path, url, rev = sources[lang][:5]
        with open(os.path.join(directory, "grammar.json"), encoding="utf-8") as f:
            if json.load(f) != json.loads(fetch.get(raw(url, rev, path)) or "null"):
                problems.append("%s: grammar.json is not that of %s" % (directory, rev))
    return problems


def markdown(rows):
    lines = ["| language | kind | file | source | commit | licence | note |", "|---|---|---|---|---|---|---|"]
    for kind, lang, path, url, rev, licence, note in rows:
        lines.append("| %s | %s | `%s` | %s | `%s` | %s | %s |" % (lang, kind, path, url, rev, licence, note))
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--langs", default=DEFAULT_LANGS)
    parser.add_argument("--nvim-ts", default=os.path.expanduser("~/.local/share/nvim/lazy/nvim-treesitter"))
    parser.add_argument("--textobjects-rev", default=TEXTOBJECTS_REV)
    parser.add_argument("--cache", default=os.path.join(tempfile.gettempdir(), "grammar-licences"))
    parser.add_argument("--markdown", help="write the per-file table here")
    parser.add_argument("--check", help="fail when this document lacks a row of the table")
    args = parser.parse_args()
    rows, problems = audit(args)
    table = markdown(rows)
    if args.markdown:
        with open(args.markdown, "w") as f:
            f.write(table)
    if args.check:
        problems.extend(check_vendored(rows, args.cache))
        doc = open(args.check, encoding="utf-8").read()
        for line in table.splitlines()[2:]:
            if line not in doc:
                problems.append("%s lacks: %s" % (args.check, line))
    counts = {}
    for row in rows:
        counts[row[5]] = counts.get(row[5], 0) + 1
    print("%d files: %s" % (len(rows), ", ".join("%s %d" % item for item in sorted(counts.items()))))
    for problem in problems:
        print("PROBLEM " + problem)
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
