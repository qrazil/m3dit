#!/usr/bin/env python3
"""Compare perf numbers with a baseline, and check the m3/nvim ratio guards.

    python3 bench/compare.py BASE NEW [--tolerance 0.10]
    python3 bench/compare.py ratios BENCH [--budgets bench/budgets.toml]

BASE and NEW are bench/baseline/*.json files (./dev baseline), the summary that
`uxperf.py --check-budgets --json OUT` writes, or a raw `uxperf.py --json` report
(one size) or `bench.py --json` report. Every number present in both is compared:

  uxperf, per size, key and wrap actions   first byte p50 and p99, bytes of the first frame
  uxperf, held keys                        key-to-frame p50, bytes per frame
  bench, m3 only                           every row (times and peak memory)

A number regresses when it is more than --tolerance (default 10 percent, docs/NORTH-STAR.md
section 7) above BASE and also more than the noise floor for its kind above it. The floors are
what one binary measured against itself on the reference host (an i7-8750H shared with other
agents, every run alone in the heavy slot): over 8 A/A pairs of 0.32.2 (bench/ab.sh and two full
baselines) the 95th percentile of the change was 2.6 ms for a p50, 3.9 ms for a p99, 31 ms for
start-up, 58 ms for a bench step and 17 MB for peak memory after the bench steps, while frame
bytes did not move. So the floors are 3 ms (p50 and held-key latency), 4 ms (p99), 60 ms (bench
times), 20 MB and 16 bytes. A smaller effect needs bench/ab.sh (interleaved runs) to be seen at
all; the absolute limits are bench/budgets.toml's job. Exit status 1 when anything regressed or
when the two files share no number.

`ratios` divides m3 by nvim for each bench.py step named in the [[ratio]] entries of
bench/budgets.toml and fails a ratio over its max (.github/workflows/perf.yml: absolute
numbers on CI runners are noise, ratios on one runner are not).
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import baseline  # noqa: E402
import budgets as budget_file  # noqa: E402

FLOOR = {"ms": 3.0, "ms99": 4.0, "B": 16, "s": 0.060, "MB": 20.0}
KEY_METRICS = (("first_byte_p50_ms", "ms"), ("first_byte_p99_ms", "ms99"), ("bytes_first_frame_p50", "B"))
HOLD_METRICS = (("latency_p50_ms", "ms"), ("bytes_per_frame", "B"))


def normalize(doc):
    """Any accepted input -> {"uxperf": {size: summary}, "bench": summary or None}."""
    if "uxperf" in doc or ("bench" in doc and "results" not in doc):
        return {"uxperf": doc.get("uxperf") or {}, "bench": doc.get("bench")}
    if "results" in doc and isinstance(doc["results"], list):          # raw bench.py --json
        return {"uxperf": {}, "bench": baseline.summarize_bench(doc)}
    if "rows" in doc and "cols" in doc:                                 # raw uxperf.py --json (one size)
        return {"uxperf": {"%dx%d" % (doc["cols"], doc["rows"]): baseline.summarize_ux(doc)}, "bench": None}
    sys.exit("compare: unknown file shape (keys: %s)" % ", ".join(sorted(doc)))


def rows(summary):
    """Yield (label, value, unit) for every comparable number."""
    for size, ux in sorted((summary.get("uxperf") or {}).items()):
        for section in ("key", "wrap"):
            for action, stats in (ux.get(section) or {}).items():
                for metric, unit in KEY_METRICS:
                    yield ("%s %s: %s %s" % (size, section, action, metric), stats.get(metric), unit)
        for name, stats in (ux.get("hold") or {}).items():
            for metric, unit in HOLD_METRICS:
                yield ("%s hold: %s %s" % (size, name, metric), stats.get(metric), unit)
    bench = summary.get("bench") or {}
    for label, by_editor in (bench.get("results") or {}).items():
        unit = "MB" if "(MB)" in label else "s"
        yield ("bench: %s" % label, (by_editor or {}).get("m3"), unit)


def compare(base, new, tolerance):
    old = {label: (value, unit) for label, value, unit in rows(base)}
    compared, regressions = 0, []
    print("| number | base | new | change | status |")
    print("|---|---|---|---|---|")
    for label, value, unit in rows(new):
        if label not in old or value is None or old[label][0] is None:
            continue
        before = old[label][0]
        compared += 1
        change = (value - before) / before if before else 0.0
        worse = value > before * (1 + tolerance) and value - before > FLOOR[unit]
        if worse:
            regressions.append(label)
        shown = unit[:2] if unit.startswith("ms") else unit
        print("| %s | %g %s | %g %s | %+.1f%% | %s |" % (label, before, shown, value, shown, 100 * change,
                                                       "REGRESSED" if worse else "ok"))
    print("compare: %d numbers, %d regressed (tolerance %d%%)" % (compared, len(regressions), round(100 * tolerance)))
    if not compared:
        print("compare: the two files share no number")
        return 1
    return 1 if regressions else 0


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "ratios":
        ap = argparse.ArgumentParser(prog="compare.py ratios")
        ap.add_argument("bench", help="bench.py --json output (or a baseline with a bench part)")
        ap.add_argument("--budgets", default=budget_file.DEFAULT)
        args = ap.parse_args(sys.argv[2:])
        _, ratios = budget_file.load(args.budgets)
        with open(args.bench) as f:
            summary = normalize(json.load(f))
        if not summary["bench"]:
            sys.exit("compare: %s has no bench.py numbers" % args.bench)
        return 1 if budget_file.check_ratios(ratios, summary["bench"]) else 0
    ap = argparse.ArgumentParser()
    ap.add_argument("base")
    ap.add_argument("new")
    ap.add_argument("--tolerance", type=float, default=0.10)
    args = ap.parse_args()
    with open(args.base) as f:
        base = normalize(json.load(f))
    with open(args.new) as f:
        new = normalize(json.load(f))
    return compare(base, new, args.tolerance)


if __name__ == "__main__":
    sys.exit(main())
