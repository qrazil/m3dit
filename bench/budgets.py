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
UX_SECTIONS = {"key", "wrap", "hold", "resize", "idle", "mc100"}
# source = "plugincost": what the default plugins cost over the core alone (`scripts/build.sh --no-plugins`), measured on
# the same machine one leg after the other (docs/CORE-AND-PLUGINS.md 7.4 gate 6)
PLUGINCOST_METRICS = {
    "startup_delta_ms": "bench.py start-up on a 1k-line file, default minus core, ms (the median of five ABBA rounds' differences)",
    "key_p99_delta_ms": "uxperf key to first byte p99 at 80x24, the mean over the budget's items, default minus core, ms",
    "rss_ratio": "bench.py peak RSS of the 100k-line file plus 1000 edits, default over core",
    "binary_bytes": "the size of the default binary in bytes (recorded; no core leg)",
}
PLUGINCOST_SIZE = "80x24"
STARTUP_ITEM = "startup 1k lines (s, median)"
STARTUP_ROUNDS = 5
STARTUP_RUNS = 21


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
        elif b["source"] in ("termbench", "tsbench"):
            if "metric" not in b:
                sys.exit("budgets: %s: %s budget %s needs metric" % (path, b["source"], b["id"]))
        elif b["source"] == "plugincost":
            if b.get("metric") not in PLUGINCOST_METRICS:
                sys.exit("budgets: %s: plugincost budget %s needs a metric of %s"
                         % (path, b["id"], ", ".join(sorted(PLUGINCOST_METRICS))))
            if b["metric"] == "key_p99_delta_ms" and not b.get("items"):
                sys.exit("budgets: %s: plugincost budget %s needs the key items" % (path, b["id"]))
        else:
            sys.exit("budgets: %s: budget %s: unknown source %r" % (path, b["id"], b["source"]))
        if "waived_until" in b and ("baseline" not in b or not b.get("reason")):
            sys.exit("budgets: %s: waived budget %s needs its baseline number and a reason line" % (path, b["id"]))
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
    """What to measure: {size: set(uxperf sections)}, the bench.py --only names, whether termbench runs, and the
    core leg's {size: sections} and bench names (empty without plugincost budgets)."""
    sizes, only, terminal = {}, set(), False
    core_sizes, core_only = {}, set()
    for b in budgets:
        if b["source"] == "uxperf":
            sizes.setdefault(b["size"], set()).add(b["section"])
        elif b["source"] == "termbench":
            terminal = True
        elif b["source"] == "tsbench":
            pass   # its own run, in measure()
        elif b["source"] == "plugincost":
            if b["metric"] == "key_p99_delta_ms":
                for target in (sizes, core_sizes):
                    target.setdefault(PLUGINCOST_SIZE, set()).add("key")
            elif b["metric"] == "startup_delta_ms":
                pass   # its own interleaved rounds (startup_rounds), not the bench leg
            elif b["metric"] == "rss_ratio":
                only.add("edits")
                core_only.add("edits")
        else:
            only.update(b["only"].split(","))
    return sizes, only, terminal, core_sizes, core_only


def run_ux(binary, size, sections, out, runs):
    sys.path.insert(0, HERE)
    import baseline
    cols, rows = size.split("x")
    subprocess.run([sys.executable, os.path.join(HERE, "uxperf.py"), "--m3d", binary,
                    "--rows", rows, "--cols", cols, "--runs", str(runs),
                    "--only", ",".join(sorted(sections)), "--watchdog", "1200", "--json", out],
                   check=True)
    with open(out) as f:
        return baseline.summarize_ux(json.load(f))


def run_bench(binary, only, out, bench_runs, lines):
    sys.path.insert(0, HERE)
    import baseline
    subprocess.run([sys.executable, os.path.join(HERE, "bench.py"), "--m3d", binary,
                    "--editors", "m3", "--only", ",".join(sorted(only)),
                    "--lines", str(lines), "--runs", str(bench_runs), "--json", out],
                   check=True)
    with open(out) as f:
        return baseline.summarize_bench(json.load(f))


def startup_rounds(default_bin, core_bin, work, runs=STARTUP_RUNS, rounds=STARTUP_ROUNDS):
    """Start-up of both binaries in ABBA order, `rounds` times: [[default, core, core, default], ...] (bench.py medians
    of `runs` starts each, seconds). One leg each is too noisy for a 10 ms budget on a shared host: two such legs of one
    tree differed by 15 ms, and the round medians of one binary spread from 42 to 75 ms under memory pressure; the
    median of the per-round differences moves by a few ms."""
    out = []
    for number in range(rounds):
        row = []
        for leg, binary in enumerate((default_bin, core_bin, core_bin, default_bin)):
            doc = run_bench(binary, {"startup"}, os.path.join(work, "startup-%d-%d.json" % (number, leg)), runs, 1000)
            row.append((doc["results"].get(STARTUP_ITEM) or {}).get("m3"))
        if None not in row:
            out.append(row)
    return out


def median(values):
    ordered = sorted(values)
    middle = len(ordered) // 2
    return ordered[middle] if len(ordered) % 2 else (ordered[middle - 1] + ordered[middle]) / 2.0


def startup_delta(rounds):
    """The median over the ABBA rounds of (mean of the default legs - mean of the core legs), in seconds."""
    return median([(a1 + a2) / 2.0 - (b1 + b2) / 2.0 for a1, b1, b2, a2 in rounds])


def plugin_cost(budgets, default_bin, summary, core_summary, lines, startup=None):
    """The plugincost metrics from the default leg (summary), the core leg (core_summary: uxperf, bench) and the
    start-up rounds (startup_rounds; without them the bench legs' start-up is used)."""
    out = {"binary_bytes": os.path.getsize(default_bin)}
    if core_summary is None:
        return out
    rss = "peak RSS %d lines + 1000 edits (MB)" % lines

    def bench_value(doc, item):
        return ((doc.get("bench") or {}).get("results", {}).get(item) or {}).get("m3")

    for b in budgets:
        if b["source"] != "plugincost":
            continue
        if b["metric"] == "key_p99_delta_ms":
            deltas = []
            for item in b["items"]:
                pair = [((doc.get("uxperf") or {}).get(PLUGINCOST_SIZE, {}).get("key", {}).get(item) or {})
                        .get("first_byte_p99_ms") for doc in (summary, core_summary)]
                if None in pair:
                    deltas = None
                    break
                deltas.append(pair[0] - pair[1])
            if deltas:
                out["key_p99_delta_ms"] = round(sum(deltas) / len(deltas), 3)
        elif b["metric"] == "startup_delta_ms":
            if startup:
                out["startup_rounds"] = startup
                out["startup_delta_ms"] = round(startup_delta(startup) * 1000.0, 2)
                continue
            pair = [bench_value(doc, STARTUP_ITEM) for doc in (summary, core_summary)]
            if None not in pair:
                out["startup_delta_ms"] = round((pair[0] - pair[1]) * 1000.0, 2)
        elif b["metric"] == "rss_ratio":
            pair = [bench_value(doc, rss) for doc in (summary, core_summary)]
            if None not in pair and pair[1]:
                out["rss_ratio"] = round(pair[0] / pair[1], 3)
    return out


def key_delta_rounds(budgets, default_bin, core_bin, summary, core_summary, runs, work):
    """The key-p99 difference of the two builds again when the first one missed: a p99 over a few hundred keys is one or
    two slow keys, and the same two binaries gave -0.6 to 1.2 ms. Two more rounds, the core first in the first of them;
    returns every difference (the budget takes their median), or [] when the first one was within the limit."""
    limits = [b for b in budgets if b["source"] == "plugincost" and b["metric"] == "key_p99_delta_ms"]

    def delta(one, other):
        return plugin_cost(limits, default_bin, {"uxperf": one}, {"uxperf": other}, 0).get("key_p99_delta_ms")

    first = delta(summary["uxperf"], core_summary["uxperf"]) if limits else None
    if first is None or first <= limits[0]["max"]:
        return []
    out = [first]
    for number, order in enumerate(((core_bin, default_bin), (default_bin, core_bin))):
        legs = {leg: {PLUGINCOST_SIZE: run_ux(leg, PLUGINCOST_SIZE, {"key"}, os.path.join(work, "again-%d-%d.json" % (number, i)),
                                              runs)} for i, leg in enumerate(order)}
        out.append(delta(legs[default_bin], legs[core_bin]))
    return out


def measure(binary, budgets, runs=30, bench_runs=5, lines=100000, core=None):
    """Run uxperf.py per size and bench.py (m3 only) for what the budgets need; return a summary. With plugincost
    budgets, `core` (a --no-plugins build) runs the same uxperf and bench steps right after the default binary's."""
    sizes, only, terminal, core_sizes, core_names = plan(budgets)
    summary = {"uxperf": {}, "bench": None, "termbench": None}
    core_summary = {"uxperf": {}, "bench": None} if core and (core_sizes or core_names) else None
    work = tempfile.mkdtemp(prefix="m3-budgets-")
    try:
        for size, sections in sorted(sizes.items()):
            summary["uxperf"][size] = run_ux(binary, size, sections, os.path.join(work, "ux-%s.json" % size), runs)
            if core_summary is not None and size in core_sizes:
                core_summary["uxperf"][size] = run_ux(core, size, core_sizes[size],
                                                      os.path.join(work, "core-ux-%s.json" % size), runs)
        if only:
            summary["bench"] = run_bench(binary, only, os.path.join(work, "bench.json"), bench_runs, lines)
            if core_summary is not None and core_names:
                core_summary["bench"] = run_bench(core, core_names, os.path.join(work, "core-bench.json"),
                                                  bench_runs, lines)
        if any(b["source"] == "plugincost" for b in budgets):
            startup = None
            if core_summary is not None and any(b["source"] == "plugincost" and b["metric"] == "startup_delta_ms"
                                                for b in budgets):
                startup = startup_rounds(binary, core, work)
            summary["plugincost"] = plugin_cost(budgets, binary, summary, core_summary, lines, startup)
            if core_summary is not None:
                deltas = key_delta_rounds(budgets, binary, core, summary, core_summary, runs, work)
                if deltas:
                    summary["plugincost"]["key_p99_rounds"] = deltas
                    summary["plugincost"]["key_p99_delta_ms"] = median(deltas)
            summary["plugincost"]["core"] = core_summary
        if terminal:
            out = os.path.join(work, "termbench.json")
            subprocess.run([sys.executable, os.path.join(HERE, "termbench.py"), "--m3d", binary, "--json", out],
                           check=True)
            with open(out) as f:
                summary["termbench"] = json.load(f)
        if any(b["source"] == "tsbench" for b in budgets):
            out = os.path.join(work, "tsbench.json")
            subprocess.run([sys.executable, os.path.join(HERE, "tsbench.py"), "--m3d", binary, "--json", out], check=True)
            with open(out) as f:
                summary["tsbench"] = json.load(f)
    finally:
        import shutil
        shutil.rmtree(work, ignore_errors=True)
    return summary


def values(budget, summary):
    """[(label, value or None)] for each item the budget covers."""
    if budget["source"] == "termbench":
        return [("terminal", (summary.get("termbench") or {}).get(budget["metric"]))]
    if budget["source"] == "tsbench":
        return [("syntax tree", (summary.get("tsbench") or {}).get(budget["metric"]))]
    if budget["source"] == "plugincost":
        label = "default" if budget["metric"] == "binary_bytes" else "default vs core"
        return [(label, (summary.get("plugincost") or {}).get(budget["metric"]))]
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
        if b["source"] == "tsbench" and "tsbench" not in summary:
            print("| %s | syntax tree | - | %g %s | not in this summary (bench/tsbench.py --check) |"
                  % (b["id"], b["max"], b["unit"]), file=out)
            continue
        if b["source"] == "plugincost" and "plugincost" not in summary:
            # a stored summary has no core leg: a measured run (--m3d with --core) always sets the key
            print("| %s | %s | - | %g %s | not in this summary (--check-budgets --core BIN) |"
                  % (b["id"], values(b, summary)[0][0], b["max"], b["unit"]), file=out)
            continue
        if b.get("section") == "mc100" and "mc100" not in ((summary.get("uxperf") or {}).get(b["size"]) or {}):
            # bench/baseline.py does not record the 100 cursors; a measured run stops when uxperf.py cannot make them
            print("| %s | 100 cursors | - | %g %s | not in this summary (uxperf.py --only mc100) |"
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
