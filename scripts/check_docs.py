#!/usr/bin/env python3
"""Keep the docs consistent with each other and with the code.

    python3 scripts/check_docs.py [ROOT]        check the docs of ROOT
    python3 scripts/check_docs.py --self-test   every fixture of tests/fixtures/check_docs is caught, the real docs pass
    python3 scripts/check_docs.py --api [ROOT]  report the pub functions of the API that docs/EXTENSIONS.md does not name

ROOT defaults to the repository root. Exit 0 when every check passes, 1 with one line per finding, 2 on a usage error.
tests/test_core.sh runs it on the repository (must pass), with --self-test, and on tests/fixtures/docs_bad (must fail with
the named findings).

Checks:
  stale     known kinds of drift in README.md and docs/*.md: claims the code or docs/NORTH-STAR.md no longer support
            (the removed :c* quickfix commands, the hunk operators gh{motion} / gH{motion}, miller columns or tree-sitter
            declined, the explorer / terminal / git plugins "planned", the 0.32 terminal described as shipped), and the
            core/plugin split from before the owner's scope change of 2026-12-21 (which-key, surround, autopairs, LSP,
            the finder or tree-sitter said to be or stay core). A line that says the thing was removed, replaced, moved
            or reversed is history and passes. A decision record (a file whose first lines carry "> Decision record:") is
            kept as written and skipped. Markdown emphasis (* and **) is ignored when matching.
  north     docs/NORTH-STAR.md: a "1.0 bar" section with at least 8 numbered rows, each naming a command or a path; a queue
            table whose state column holds only the allowed states; every "shipped vX.Y.Z" names a version with a
            CHANGELOG section; the "at m3 X" of the header is the newest released CHANGELOG section.
  roadmap   docs/ROADMAP.md names NORTH-STAR.md as the plan of record in its first lines.
  api       the API version in the first lines of docs/EXTENSIONS.md is the one in ext/MED_ext.m31 (when both exist).
  gap       docs/NVIM-GAP.md: every row with the verdict add-core says "done:" with an existing tests/ path, or "open (Cnn)" with the
            milestone that builds it. Open rows are not findings; the last line of a passing run names them.

--self-test: each tests/fixtures/check_docs/RULE.md holds lines that start with "bad: " (each must be reported as a stale
claim of RULE) and lines that start with "ok: " (none may be reported); then the repository itself must have 0 findings.
--api: the inventory of 1.0 bar row 8 (docs/NORTH-STAR.md section 8). It lists every pub function and method of
ext/MED_ext.m31, ext/MED_ui.m31 and ext/MED_util.m31 whose name appears as a whole word in no code span of
docs/EXTENSIONS.md (`Ctx.name(...)`, `api.name`, `name`), and prints the count. A report: it exits 0 whatever the count (a gate from 1.0.0-rc1).
"""

import os
import re
import sys

# (id, pattern that marks a stale claim, explanation). Matching is per line.
# NEAR: the subject and its claim within one clause (no sentence, table cell or parenthesis between them)
NEAR = r"[^.;()|]{0,60}?"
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
    # the core/plugin split of 2026-12-21: the core is a pure nvim-like editor, everything else a bundled plugin
    ("builtins-core", re.compile(r"(?i)\b(which-?key|surround|auto-?pairs?|indent guides|label jump)\b" + NEAR + r"\b(are|is|stays?|remains?|kept)\s+(in\s+)?(the\s+)?core\b"),
     "which-key, surround, autopairs, guides and jump are bundled plugins since 2026-12-21 (docs/NORTH-STAR.md section 2)"),
    ("lsp-core", re.compile(r"(?i)\bLSP\b" + NEAR + r"(\b(in|is|stays?|remains?|lives in)\s+(the\s+)?core\b)|\bLSP\b.*\bdone \(core\)"),
     "LSP is the bundled plugin `lsp` (0.36.0, docs/NORTH-STAR.md section 5)"),
    ("finder-core", re.compile(r"(?i)\bfinder\b" + NEAR + r"\b(do|does|will) not move\b|\b(do|does) not move\b" + NEAR + r"\bfinder\b|\bfinder\b" + NEAR + r"\b(is|stays?|remains?)\s+(in\s+)?(the\s+)?core\b"),
     "the finder sources and commands are the bundled plugin `finder` (0.35.0); only the picker primitive is core"),
    ("treesitter-core", re.compile(r"(?i)\btree-sitter\s+((is|stays?|in)\s+)?(the\s+)?core\b(?!\s+(grammars?|set|six|static|tables?))|\btree-sitter\b" + NEAR + r"\b(is|stays?|lives)\s+in\s+(the\s+)?core\b"),
     "tree-sitter is the bundled plugin `treesitter` (grove compiled in, 0.37.0, docs/TREE-SITTER.md section 9)"),
]
# words that make a line history instead of a claim
HISTORY = re.compile(r"(?i)\b(removed|gone|refused|dropped|replaced|replaces|instead|no longer|until|reversed|withdrew|withdrawn|used to|renamed|earlier|superseded|were planned|is planned|are planned|planned for|planned \(|moves (out|to|into)|moved (out|to|into)|old split)")
EMPHASIS = re.compile(r"\*+")
RECORD_MARK = "> Decision record:"

QUEUE_STATE = re.compile(r"^(queued|in progress|shipped v\d+\.\d+\.\d+(-rc\d+)?|refused: .+)$")
COMMAND_OR_PATH = re.compile(r"`[^`]+`|\b(tests|scripts|bench|docs|ext|plugins|\.github)/[\w./-]+")


STALE_WHY = {rule: why for rule, _, why in STALE}


def stale_rules(line):
    """The ids of the stale-claim rules a line breaks (none when it reads as history)."""
    line = EMPHASIS.sub("", line)
    if HISTORY.search(line):
        return []
    return [rule for rule, pattern, _ in STALE if pattern.search(line)]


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
            if in_generated:
                continue
            for rule in stale_rules(line):
                findings.append(f"{rel}:{number}: stale ({rule}): {STALE_WHY[rule]}")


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


GAP_VERDICT = re.compile(r"\|\s*(add-core\b[^|]*)\|")
GAP_OPEN = re.compile(r"add-core, open \(C\d+\)")


def check_gap(root, findings):
    """Every add-core row of docs/NVIM-GAP.md is done with a test, or open with a milestone. Returns the open rows."""
    path = os.path.join(root, "docs", "NVIM-GAP.md")
    waiting = []
    if not os.path.isfile(path):
        return waiting
    for number, line in enumerate(read(path).splitlines(), 1):
        verdict = GAP_VERDICT.search(line) if line.startswith("|") else None
        if not verdict:
            continue
        text = verdict.group(1)
        item = line.split("|")[1].strip()
        if GAP_OPEN.match(text):
            waiting.append(item)
            continue
        tests = re.findall(r"`(tests/[\w./-]+)`", text) if text.startswith("add-core, done:") else []
        if not tests:
            findings.append(f"docs/NVIM-GAP.md:{number}: the core row {item} is neither 'done: `tests/...`' nor 'open (Cnn)'")
        for test in tests:
            if not os.path.isfile(os.path.join(root, test)):
                findings.append(f"docs/NVIM-GAP.md:{number}: {item} names {test}, which does not exist")
    return waiting


def all_findings(root):
    findings = []
    check_stale(root, findings)
    check_north(root, findings)
    check_roadmap(root, findings)
    check_api(root, findings)
    check_gap(root, findings)
    return findings


def self_test(root):
    """Every 'bad: ' line of tests/fixtures/check_docs/RULE.md is caught as RULE, no 'ok: ' line is, the repo passes."""
    fixtures = os.path.join(root, "tests", "fixtures", "check_docs")
    names = sorted(n for n in os.listdir(fixtures) if n.endswith(".md")) if os.path.isdir(fixtures) else []
    failures = []
    if not names:
        failures.append(f"no fixtures in {os.path.relpath(fixtures, root)}")
    for name in names:
        rule = name[:-3]
        if rule not in STALE_WHY:
            failures.append(f"{name}: no stale rule named '{rule}'")
            continue
        bad = good = 0
        for number, line in enumerate(read(os.path.join(fixtures, name)).splitlines(), 1):
            if line.startswith("bad: "):
                bad += 1
                if rule not in stale_rules(line[5:]):
                    failures.append(f"{name}:{number}: not caught as {rule}: {line[5:][:70]}")
            elif line.startswith("ok: "):
                good += 1
                hit = stale_rules(line[4:])
                if hit:
                    failures.append(f"{name}:{number}: reported as {', '.join(hit)} but should pass: {line[4:][:70]}")
        if bad == 0:
            failures.append(f"{name}: no 'bad: ' line")
        print(f"self-test: {name}: {bad} stale line(s) caught, {good} history line(s) passed")
    real = all_findings(root)
    print(f"self-test: the docs of {os.path.basename(os.path.abspath(root))}: {len(real)} finding(s)")
    failures += [f"real docs: {line}" for line in real]
    for line in failures:
        print(line)
    if failures:
        print(f"check_docs --self-test: {len(failures)} failure(s)")
        return 1
    print("check_docs --self-test: ok")
    return 0


API_FILES = ("ext/MED_ext.m31", "ext/MED_ext_buf.m31", "ext/MED_ext_vt.m31", "ext/MED_ext_complete.m31",
             "ext/MED_ext_frame.m31", "ext/MED_ext_proc.m31", "ext/MED_rpc.m31", "ext/MED_service.m31", "ext/MED_ui.m31", "ext/MED_util.m31")
# a top-level pub function or method: `pub RET name(` or `pub RET Type.name(`; types, consts, enums and interfaces are not functions
PUB_FN = re.compile(r"^pub\s+(?!(?:type|const|enum|interface)\b)[^=(]*?\b((?:[A-Z]\w*\.)?[a-z_]\w*)\s*\(")
CODE_SPAN = re.compile(r"`([^`\n]+)`")


def api_report(root):
    """List the pub functions of the API files that docs/EXTENSIONS.md does not name; always exit 0 (a report)."""
    doc = os.path.join(root, "docs", "EXTENSIONS.md")
    spans = CODE_SPAN.findall(read(doc)) if os.path.isfile(doc) else []
    total = 0
    missing = []
    for rel in API_FILES:
        path = os.path.join(root, rel)
        if not os.path.isfile(path):
            print(f"check_docs --api: {rel}: missing")
            continue
        for number, line in enumerate(read(path).splitlines(), 1):
            match = PUB_FN.match(line)
            if not match:
                continue
            total += 1
            qualified = match.group(1)
            name = qualified.rsplit(".", 1)[-1]
            word = re.compile(r"(?<!\w)" + re.escape(name) + r"(?!\w)")
            named = any(word.search(span) for span in spans)
            if not named:
                missing.append(f"{rel}:{number}: {qualified}")
    for line in missing:
        print(f"undocumented: {line}")
    print(f"check_docs --api: {len(missing)} of {total} pub functions in {', '.join(API_FILES)} are not named in docs/EXTENSIONS.md")
    return 0


def main(argv):
    args = argv[1:]
    usage = __doc__.strip().splitlines()[2].strip()
    if args and args[0] in ("-h", "--help"):
        print(__doc__.strip())
        return 0
    mode = None
    if args and args[0] in ("--self-test", "--api"):
        mode = args.pop(0)
    if len(args) > 1 or (mode == "--self-test" and args) or any(a.startswith("-") for a in args):
        print(usage, file=sys.stderr)
        return 2
    root = args[0] if args else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if not os.path.isdir(root):
        print(f"check_docs: no such directory: {root}", file=sys.stderr)
        return 2
    if mode == "--self-test":
        return self_test(root)
    if mode == "--api":
        return api_report(root)
    findings = all_findings(root)
    for line in findings:
        print(line)
    if findings:
        print(f"check_docs: {len(findings)} finding(s)")
        return 1
    waiting = check_gap(root, [])
    print("check_docs: ok" + (f" ({len(waiting)} core rows of docs/NVIM-GAP.md are still open: {', '.join(waiting)})" if waiting else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
