#!/usr/bin/env python3
"""Check that m3's errors and refusals have one form (docs/NORTH-STAR.md section 8 row 12).

    python3 scripts/check_messages.py     exit 0 when every message passes, 1 with one line per finding

It reads the string literals of engine/, ui/, ext/ and plugins/*/ (not their tests):

  code      a literal that begins with an error or warning number is `E123: Text` or `W12: Text`: the number, a colon, one
            space, then a capital letter or something quoted
  period    such a message does not end with a full stop (E5108 is nvim's own text and exempt)
  notice    what is assigned to a `message` or `notice` or given to `say(...)` begins with a capital letter, a digit, a quote,
            the number of an error, or a name and a colon (`theme: ...`, `:Name ...`)
  hint      every option and command m3 refuses on purpose (engine/MED_removed.m31) says why or what to write instead
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STRING = re.compile(r'"((?:[^"\\]|\\.)*)"')
CODED = re.compile(r"^[EW]\d+(?![\w])(.*)$", re.S)
GOOD_CODED = re.compile(r"^: (?:[A-Z<%':]|\\[\"\\]|$)")
SHOWN = re.compile(r'(?:\b(?:message|notice)\s*=\s*|\bsay\()"((?:[^"\\]|\\.)*)"')
NAMED = re.compile(r"^[\w./-]+( \w+)?: ")
# texts that are Vim's own, or a prompt: `tag 1 of 3`, `replace with TEXT (y/n/a/q/l)?`
OWN = ("tag ", "replace with ", "plugin ")
EXEMPT_PERIOD = ("E5108",)


def sources():
    for pattern in ("engine/*.m31", "ui/*.m31", "ext/*.m31", "plugins/*/*.m31"):
        for path in sorted(glob.glob(os.path.join(ROOT, pattern))):
            yield os.path.relpath(path, ROOT), open(path, encoding="utf-8").read().splitlines()


def check_line(line):
    """What is wrong with the messages of one line of source."""
    out = []
    if line.lstrip().startswith(("//", "*", "/*")):
        return out
    for text in STRING.findall(line):
        coded = CODED.match(text)
        # a bare number is compared with or looked up, it is no message
        if not coded or not coded.group(1):
            continue
        if not GOOD_CODED.match(coded.group(1)):
            out.append("code: write `E123: Text`: " + text)
        elif text.endswith(".") and not text.endswith("...") and not text.startswith(EXEMPT_PERIOD):
            out.append("period: no full stop at the end: " + text)
    for text in SHOWN.findall(line):
        if text[:1].islower() and not NAMED.match(text) and not text.startswith(OWN):
            out.append("notice: begin with a capital letter or `name: `: " + text)
    return out


def check_hints():
    """Refusals of engine/MED_removed.m31 without a reason."""
    code = open(os.path.join(ROOT, "engine", "MED_removed.m31"), encoding="utf-8").read()
    options = re.search(r"List<str> gone_options\(\) \{\s*return \[(.*?)\];", code, re.S)
    entries = STRING.findall(options.group(1)) if options else []
    out = ["hint: the refused option has no reason: " + one for one in entries if len(one.partition(":")[2].strip()) < 5]
    commands = re.findall(r'\bGone\("([^"]*)",[^"]*"((?:[^"\\]|\\.)*)"', code)
    out += ["hint: the refused command has no advice: " + name for name, advice in commands if len(advice) < 5]
    if not entries or not commands:
        out.append("hint: found no refused options or commands in engine/MED_removed.m31: this check is out of date")
    return out, len(entries) + len(commands)


def main():
    if len(sys.argv) > 1:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    findings = []
    coded = 0
    for path, lines in sources():
        for number, line in enumerate(lines, 1):
            coded += sum(1 for text in STRING.findall(line) if CODED.match(text))
            findings += ["%s:%d: %s" % (path, number, what) for what in check_line(line)]
    hints, refused = check_hints()
    findings += ["engine/MED_removed.m31: " + what for what in hints]
    for line in findings:
        print(line)
    print("check_messages: %d finding(s) in %d coded messages and %d refusals" % (len(findings), coded, refused))
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
