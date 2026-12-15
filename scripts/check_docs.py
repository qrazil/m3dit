#!/usr/bin/env python3
"""Keep the docs consistent with each other and with the code.

    python3 scripts/check_docs.py [ROOT]

ROOT defaults to the repository root. Exit 0 when every check passes, 1 with one line per finding, 2 on a usage error.
tests/test_core.sh runs it on the repository (must pass) and on tests/fixtures/docs_bad (must fail with the named findings).

Checks:
  stale     known kinds of drift in README.md and docs/*.md: claims the code or docs/NORTH-STAR.md no longer support
            (the removed :c* quickfix commands, the hunk operators gh{motion} / gH{motion}, miller columns or tree-sitter
            declined, the explorer / terminal / git plugins "planned", the 0.32 terminal described as shipped). A line that
            says the thing was removed, replaced or reversed is history and passes. A decision record (a file whose first
            lines carry "> Decision record:") is kept as written and skipped.
  north     docs/NORTH-STAR.md: a "1.0 bar" section with at least 8 numbered rows, each naming a command or a path; a queue
            table whose state column holds only the allowed states; every "shipped vX.Y.Z" names a version with a
            CHANGELOG section; the "at m3 X" of the header is the newest released CHANGELOG section.
  roadmap   docs/ROADMAP.md names NORTH-STAR.md as the plan of record in its first lines.
  api       the API version in the first lines of docs/EXTENSIONS.md is the one in ext/MED_ext.m31 (when both exist).
"""

import os
import re
import sys

# (id, pattern that marks a stale claim, explanation). Matching is per line.
STALE = [
    ("quickfix-c", re.compile(r"`:?c(?:do|fdo|window|open|close|next|prev|previous|first|last|list)\b"),
     "the :c* quickfix commands were removed in 0.27.0: write the :l* command (docs/LIST.md)"),
    ("gh-motion", re.compile(r"g[hH]\{motion\}"),
     "the hunk operators gh{motion} / gH{motion} were removed in 0.31.0: Visual + ghs / ghr"),
    ("miller-declined", re.compile(r"(?i)miller.*(declined|not planned|never)|(declined|not planned|never).*miller"),
     "miller columns are planned (0.38.0, docs/NORTH-STAR.md section 6)"),
    ("treesitter-declined", re.compile(r"(?i)tree-sitter.*(declined|never in scope|not planned|non-goal)|(declined|never in scope|not planned|non-goal).*tree-sitter"),
     "tree-sitter is required before 1.0 (docs/TREE-SITTER.md)"),
    ("plugin-planned", re.compile(r"planned plugin `?(explorer|terminal|git|statusline)\b"),
     "explorer, terminal, git and statusline are shipped plugins"),
    ("terminal-0.32", re.compile(r"(?i)excellent terminal"),
     "the 0.32 terminal (float, split, sessions) did not ship in 0.32.0: it is 0.32.3"),
]
# words that make a line history instead of a claim
HISTORY = re.compile(r"(?i)\b(removed|gone|refused|dropped|replaced|replaces|instead|no longer|until|reversed|withdrew|withdrawn|used to|renamed|earlier|superseded|were planned|is planned|are planned|planned for|planned \()")
RECORD_MARK = "> Decision record:"

QUEUE_STATE = re.compile(r"^(queued|in progress|shipped v\d+\.\d+\.\d+(-rc\d+)?|refused: .+)$")
COMMAND_OR_PATH = re.compile(r"`[^`]+`|\b(tests|scripts|bench|docs|ext|plugins|\.github)/[\w./-]+")


def read(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def doc_files(root):
    files = []
    readme = os.path.join(root, "README.md")
    if os.path.isfile(readme):
        files.append(readme)
    docs = os.path.join(root, "docs")
    if os.path.isdir(docs):
        files += [os.path.join(docs, n) for n in sorted(os.listdir(docs)) if n.endswith(".md")]
    return files


def check_stale(root, findings):
    for path in doc_files(root):
        lines = read(path).splitlines()
        if any(line.startswith(RECORD_MARK) for line in lines[:12]):
            continue
        rel = os.path.relpath(path, root)
        in_generated = False
        for number, line in enumerate(lines, 1):
            if "<!-- divergences:begin -->" in line:
                in_generated = True
            if "<!-- divergences:end -->" in line:
                in_generated = False
            if in_generated or HISTORY.search(line):
                continue
            for rule, pattern, why in STALE:
                if pattern.search(line):
                    findings.append(f"{rel}:{number}: stale ({rule}): {why}")


def section(text, heading_pattern):
    """The body of the first '## ' section whose heading matches, up to the next '## '."""
    match = re.search(r"(?m)^## [^\n]*" + heading_pattern + r"[^\n]*\n", text)
    if not match:
        return None
    rest = text[match.end():]
    end = re.search(r"(?m)^## ", rest)
    return rest[:end.start()] if end else rest


def changelog_versions(root):
    path = os.path.join(root, "CHANGELOG.md")
    if not os.path.isfile(path):
        return None
    return re.findall(r"(?m)^## (\d+\.\d+\.\d+(?:-rc\d+)?)\s*$", read(path))


def check_north(root, findings):
    path = os.path.join(root, "docs", "NORTH-STAR.md")
    if not os.path.isfile(path):
        findings.append("docs/NORTH-STAR.md: missing")
        return
    text = read(path)
    versions = changelog_versions(root)

    bar = section(text, r"1\.0 bar")
    if bar is None:
        findings.append("docs/NORTH-STAR.md: no '## ... 1.0 bar' section")
    else:
        rows = re.findall(r"(?m)^\d+\. .*$", bar)
        if len(rows) < 8:
            findings.append(f"docs/NORTH-STAR.md: the 1.0 bar has {len(rows)} numbered rows, at least 8 are needed")
        for row in rows:
            if not COMMAND_OR_PATH.search(row):
                findings.append(f"docs/NORTH-STAR.md: 1.0 bar row names no command or path: {row[:70]}")

    queue = section(text, r"[Qq]ueue")
    if queue is None:
        findings.append("docs/NORTH-STAR.md: no '## ... queue' section")
    else:
        header = None
        for line in queue.splitlines():
            if not line.startswith("|"):
                continue
            cells = [c.strip() for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]
            if header is None:
                header = cells
                continue
            if set(line.replace("|", "").strip()) <= set("-: "):
                continue
            if "state" not in header:
                findings.append("docs/NORTH-STAR.md: the queue table has no 'state' column")
                break
            state = cells[header.index("state")] if len(cells) > header.index("state") else ""
            if not QUEUE_STATE.match(state):
                findings.append(f"docs/NORTH-STAR.md: queue row '{cells[0]}' has state '{state}' (allowed: queued, in progress, shipped vX.Y.Z, refused: reason)")
                continue
            shipped = re.match(r"shipped v(\S+)", state)
            if shipped and versions is not None and shipped.group(1) not in versions:
                findings.append(f"docs/NORTH-STAR.md: queue row '{cells[0]}' says shipped v{shipped.group(1)}, which has no CHANGELOG section")
        if header is None:
            findings.append("docs/NORTH-STAR.md: the queue section has no table")

    at = re.search(r"\bat m3 (\d+\.\d+\.\d+(?:-rc\d+)?)", "\n".join(text.splitlines()[:5]))
    if not at:
        findings.append("docs/NORTH-STAR.md: the header does not say 'at m3 X.Y.Z'")
    elif versions:
        if at.group(1) != versions[0]:
            findings.append(f"docs/NORTH-STAR.md: written at m3 {at.group(1)}, but the newest CHANGELOG section is {versions[0]}")


def check_roadmap(root, findings):
    path = os.path.join(root, "docs", "ROADMAP.md")
    if not os.path.isfile(path):
        return
    head = "\n".join(read(path).splitlines()[:6])
    if "NORTH-STAR.md" not in head or "plan of record" not in head:
        findings.append("docs/ROADMAP.md: the first lines must name NORTH-STAR.md as the plan of record")


def check_api(root, findings):
    doc = os.path.join(root, "docs", "EXTENSIONS.md")
    code = os.path.join(root, "ext", "MED_ext.m31")
    if not (os.path.isfile(doc) and os.path.isfile(code)):
        return
    source = read(code)
    major = re.search(r"API_MAJOR\s*=\s*(\d+)", source)
    minor = re.search(r"API_MINOR\s*=\s*(\d+)", source)
    if not (major and minor):
        findings.append("ext/MED_ext.m31: API_MAJOR / API_MINOR not found")
        return
    want = f"{major.group(1)}.{minor.group(1)}."
    head = "\n".join(read(doc).splitlines()[:5])
    said = re.search(r"API (\d+\.\d+)\.\d+", head)
    if not said or not (said.group(1) + ".") == want:
        findings.append(f"docs/EXTENSIONS.md: the status line says API {said.group(0)[4:] if said else '(none)'}, ext/MED_ext.m31 is {want}x")


def main(argv):
    if len(argv) > 2 or (len(argv) == 2 and argv[1] in ("-h", "--help")):
        print(__doc__.strip().splitlines()[2].strip(), file=sys.stderr)
        return 2
    root = argv[1] if len(argv) == 2 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if not os.path.isdir(root):
        print(f"check_docs: no such directory: {root}", file=sys.stderr)
        return 2
    findings = []
    check_stale(root, findings)
    check_north(root, findings)
    check_roadmap(root, findings)
    check_api(root, findings)
    for line in findings:
        print(line)
    if findings:
        print(f"check_docs: {len(findings)} finding(s)")
        return 1
    print("check_docs: ok")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
