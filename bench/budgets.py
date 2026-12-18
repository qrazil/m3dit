#!/usr/bin/env python3
"""The perf budgets in bench/budgets.toml: load them, measure what they need, check them.

Used by `bench/uxperf.py --check-budgets` (absolute budgets) and `bench/compare.py ratios`
(the m3/nvim ratio guards). The numbers checked are summaries in the bench/baseline/*.json
shape (bench/baseline.py summarize_ux and summarize_bench), so a stored baseline can be
checked without measuring: `uxperf.py --check-budgets --summary bench/baseline/0.32.1.json`.
"""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT = os.path.join(HERE, "budgets.toml")
UX_SECTIONS = {"key", "wrap", "hold", "resize", "idle"}


def load(path=DEFAULT):
    try:
        import tomllib
    except ImportError:   # Python < 3.11
        sys.exit("budgets: reading %s needs Python 3.11 or later (tomllib)" % path)
    with open(path, "rb") as f:
        doc = tomllib.load(f)
    budgets = doc.get("budget", [])
    seen = set()
    for b in budgets:
        missing = [k for k in ("id", "what", "source", "max", "unit") if k not in b]
        if missing:
            sys.exit("budgets: %s: a budget lacks %s" % (path, ", ".join(missing)))
        if b["id"] in seen:
            sys.exit("budgets: %s: id %s twice" % (path, b["id"]))
        seen.add(b["id"])
        if b["source"] == "uxperf":
            if b.get("section") not in UX_SECTIONS or "size" not in b or "metric" not in b:
                sys.exit("budgets: %s: uxperf budget %s needs size, section (%s) and metric"
                         % (path, b["id"], ", ".join(sorted(UX_SECTIONS))))
        elif b["source"] == "bench":
            if not b.get("items") or not b.get("only"):
                sys.exit("budgets: %s: bench budget %s needs items and only" % (path, b["id"]))
        elif b["source"] == "termbench":
            if "metric" not in b:
                sys.exit("budgets: %s: termbench budget %s needs metric" % (path, b["id"]))
        else:
            sys.exit("budgets: %s: budget %s: unknown source %r" % (path, b["id"], b["source"]))
        if "waived_until" in b and "baseline" not in b:
            sys.exit("budgets: %s: waived budget %s needs its baseline number" % (path, b["id"]))
    return budgets, doc.get("ratio", [])


def override(budgets, settings):
    """--set ID=MAX: change one limit for this run (the 'does it fail' check)."""
    by_id = {b["id"]: b for b in budgets}
    for item in settings:
        name, _, value = item.partition("=")
        if name not in by_id or not value:
            sys.exit("budgets: --set %s: no budget %r (known: %s)" % (item, name, ", ".join(by_id)))
        by_id[name]["max"] = float(value)
        by_id[name].pop("waived_until", None)


def plan(budgets):
    """What to measure: {size: set(uxperf sections)}, the bench.py --only names, and whether termbench runs."""
    sizes, only, terminal = {}, set(), False
    for b in budgets:
        if b["source"] == "uxperf":
            sizes.setdefault(b["size"], set()).add(b["section"])
        elif b["source"] == "termbench":
            terminal = True
        else:
            only.update(b["only"].split(","))
    return sizes, only, terminal


def measure(binary, budgets, runs=30, bench_runs=5, lines=100000):
    """Run uxperf.py per size and bench.py (m3 only) for what the budgets need; return a summary."""
    sys.path.insert(0, HERE)
    import baseline
    sizes, only, terminal = plan(budgets)
    summary = {"uxperf": {}, "bench": None, "termbench": None}
    work = tempfile.mkdtemp(prefix="m3-budgets-")
    try:
        for size, sections in sorted(sizes.items()):
            cols, rows = size.split("x")
            out = os.path.join(work, "ux-%s.json" % size)
            subprocess.run([sys.executable, os.path.join(HERE, "uxperf.py"), "--m3d", binary,
                            "--rows", rows, "--cols", cols, "--runs", str(runs),
                            "--only", ",".join(sorted(sections)), "--watchdog", "1200", "--json", out],
                           check=True)
            with open(out) as f:
                summary["uxperf"][size] = baseline.summarize_ux(json.load(f))
        if only:
            out = os.path.join(work, "bench.json")
            subprocess.run([sys.executable, os.path.join(HERE, "bench.py"), "--m3d", binary,
                            "--editors", "m3", "--only", ",".join(sorted(only)),
                            "--lines", str(lines), "--runs", str(bench_runs), "--json", out],
                           check=True)
            with open(out) as f:
                summary["bench"] = baseline.summarize_bench(json.load(f))
        if terminal:
            out = os.path.join(work, "termbench.json")
            subprocess.run([sys.executable, os.path.join(HERE, "termbench.py"), "--m3d", binary, "--json", out],
                           check=True)
            with open(out) as f:
                summary["termbench"] = json.load(f)
    finally:
        import shutil
        shutil.rmtree(work, ignore_errors=True)
    return summary


def values(budget, summary):
    """[(label, value or None)] for each item the budget covers."""
    if budget["source"] == "termbench":
        return [("terminal", (summary.get("termbench") or {}).get(budget["metric"]))]
    if budget["source"] == "bench":
        results = (summary.get("bench") or {}).get("results", {})
        return [(item, (results.get(item) or {}).get("m3")) for item in budget["items"]]
    section = ((summary.get("uxperf") or {}).get(budget["size"]) or {}).get(budget["section"])
    if not budget.get("items"):
        return [(budget["section"], (section or {}).get(budget["metric"]))]
    return [(item, ((section or {}).get(item) or {}).get(budget["metric"])) for item in budget["items"]]


def check(budgets, summary, out=sys.stdout):
    """Print one row per budget item; return the number of failures (missed or not measured)."""
    failures = 0
    print("| budget | item | measured | max | status |", file=out)
    print("|---|---|---|---|---|", file=out)
    for b in budgets:
        waived = b.get("waived_until")
        if b["source"] == "termbench" and "termbench" not in summary:
            # a stored summary (bench/baseline/*.json) has no terminal run: bench/termbench.py --check measures these;
            # measure() always sets the key, so a measured run without them still fails as NOT MEASURED
            print("| %s | terminal | - | %g %s | not in this summary (bench/termbench.py --check) |"
                  % (b["id"], b["max"], b["unit"]), file=out)
            continue
        for label, value in values(b, summary):
            if value is None or value != value:
                status, failed = "NOT MEASURED", True
            elif value <= b["max"]:
                status, failed = ("ok, waiver can go (until %s)" % waived) if waived else "ok", False
            elif waived:
                status, failed = "waived until %s (baseline %s %s)" % (waived, b["baseline"], b["unit"]), False
            else:
                status, failed = "MISSED", True
            failures += failed
            shown = "-" if value is None else ("%g" % value)
            print("| %s | %s | %s %s | %g %s | %s |" % (b["id"], label, shown, b["unit"], b["max"], b["unit"], status),
                  file=out)
    print("budgets: %d failed" % failures, file=out)
    return failures


def check_ratios(ratios, bench_summary, out=sys.stdout):
    """m3/nvim per bench.py step against each [[ratio]] max; return the number of failures."""
    results = bench_summary.get("results", {})
    failures = 0
    print("| step | m3 | nvim | m3/nvim | max | status |", file=out)
    print("|---|---|---|---|---|---|", file=out)
    for r in ratios:
        row = results.get(r["item"]) or {}
        m3, nvim = row.get("m3"), row.get("nvim")
        if not m3 or not nvim:
            print("| %s | %s | %s | - | %g | NOT MEASURED |" % (r["item"], m3, nvim, r["max"]), file=out)
            failures += 1
            continue
        ratio = m3 / nvim
        bad = ratio > r["max"]
        failures += bad
        print("| %s | %g | %g | %.2f | %g | %s |" % (r["item"], m3, nvim, ratio, r["max"], "OVER" if bad else "ok"),
              file=out)
    print("ratios: %d failed" % failures, file=out)
    return failures
