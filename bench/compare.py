#!/usr/bin/env python3
"""Compare perf numbers with a baseline, and check the m3/nvim ratio guards.

    python3 bench/compare.py BASE NEW [NEW...] [--tolerance 0.10]
    python3 bench/compare.py ratios BENCH [--budgets bench/budgets.toml]

BASE and NEW are bench/baseline/*.json files (./dev baseline), the summary that
`uxperf.py --check-budgets --json OUT` writes, or a raw `uxperf.py --json` report
(one size) or `bench.py --json` report. Every number present in both is compared:

  uxperf, per size, key and wrap actions   first byte p50, bytes of the first frame (p99: shown only)
  uxperf, held keys                        key-to-frame p50, bytes per frame
  bench, m3 only                           every row (times and peak memory)

Noise. On the reference host (an i7-8750H shared with other agents, every run alone in the heavy
slot) one binary measured against itself moves a lot from run to run: over 12 A/A pairs of 0.32.2
(bench/ab.sh) a first-byte p50 changed by up to 3.5x (1.05 ms in one run, 3.68 ms in the next),
start-up by 2x and peak memory by 22%, while frame bytes stayed within 3%. No single fixed floor
separates that from a real regression, so a baseline carries its own spread: `bench/baseline.py
run` measures m3 --repeats more times (default 2) and keeps them under "repeats". A number
regresses when the best NEW run (over every NEW file and its repeats) is more than --tolerance
(default 10 percent, docs/NORTH-STAR.md section 7) above the worst BASE run and also more than a small floor
above it (0.5 ms, 5 ms for bench times, 2 MB, 16 bytes). The `limit` column prints that line for
every number, so the sensitivity is visible per number. In bench/baseline/0.32.2.json a 2x change
of the middle run crosses the limit for 108 of the 109 checked numbers (replace-all, 0.2 ms, is
under the 5 ms floor); a number whose runs disagree (a bimodal p50) gets a wider limit. p99
latencies are shown but never fail: a single outlier decides them. A smaller effect needs bench/ab.sh (interleaved runs) to be seen at all; the
absolute limits are bench/budgets.toml's job. A BASE without repeats is compared on its one run,
with a warning. Exit status 1 when anything regressed or when the files share no number.

NEW needs more than one run too. A single run of an unchanged binary lands over a limit now and
then (bench search n x20 measured 27 ms in one run and 65 ms in the next): give NEW as a file with
repeats (`./dev baseline tmp/new.json`, 3 runs) or as several files of the same binary, and the
best of them is compared. A NEW with one run is still checked, with a warning, and a number over
its limit then says to measure again before believing it.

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

FLOOR = {"ms": 0.5, "ms99": 0.5, "B": 16, "s": 0.005, "MB": 2.0}
INFO_ONLY = {"ms99"}
KEY_METRICS = (("first_byte_p50_ms", "ms"), ("first_byte_p99_ms", "ms99"), ("bytes_first_frame_p50", "B"))
HOLD_METRICS = (("latency_p50_ms", "ms"), ("bytes_per_frame", "B"))


def normalize(doc):
    """Any accepted input -> {"uxperf": {size: summary}, "bench": summary or None}."""
    if "uxperf" in doc or ("bench" in doc and "results" not in doc):
        return {"uxperf": doc.get("uxperf") or {}, "bench": doc.get("bench"),
                "repeats": [normalize(r) for r in doc.get("repeats") or []]}
    if "results" in doc and isinstance(doc["results"], list):          # raw bench.py --json
        return {"uxperf": {}, "bench": baseline.summarize_bench(doc), "repeats": []}
    if "rows" in doc and "cols" in doc:                                 # raw uxperf.py --json (one size)
        return {"uxperf": {"%dx%d" % (doc["cols"], doc["rows"]): baseline.summarize_ux(doc)}, "bench": None, "repeats": []}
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


def runs(summary):
    """{label: ([value per run], unit)} over the main run and its repeats."""
    out = {}
    for run in [summary] + list(summary.get("repeats") or []):
        for label, value, unit in rows(run):
            if value is not None:
                out.setdefault(label, ([], unit))[0].append(value)
    return out


def merge(summaries):
    """Several NEW files of one binary -> one summary whose repeats are all their runs."""
    first = dict(summaries[0])
    first["repeats"] = list(first.get("repeats") or [])
    for other in summaries[1:]:
        first["repeats"] += [other] + list(other.get("repeats") or [])
    return first


def count_runs(summary):
    return 1 + len(summary.get("repeats") or [])


def compare(base, new, tolerance):
    old = runs(base)
    if not base.get("repeats"):
        print("compare: warning: BASE has no repeats, so its run-to-run spread is unknown (bench/baseline.py run --repeats)")
    single = count_runs(new) == 1
    if single:
        print("compare: warning: NEW is one run; a timing over its limit may be host noise (give NEW with repeats or several NEW files)")
    compared, regressions = 0, []
    print("| number | base (worst of %d runs) | new (best of %d runs) | change | limit | status |"
          % (count_runs(base), count_runs(new)))
    print("|---|---|---|---|---|---|")
    for label, (values, unit) in runs(new).items():
        if label not in old:
            continue
        before, value = max(old[label][0]), min(values)
        compared += 1
        change = (value - before) / before if before else 0.0
        limit = max(before * (1 + tolerance), before + FLOOR[unit])
        worse = value > limit
        if worse and unit in INFO_ONLY:
            status = "high (p99, not checked)"
        elif worse:
            status = "REGRESSED"
            regressions.append(label)
        else:
            status = "ok"
        shown = unit[:2] if unit.startswith("ms") else unit
        print("| %s | %g %s | %g %s | %+.1f%% | %.4g | %s |" % (label, before, shown, value, shown, 100 * change,
                                                             limit, status))
    print("compare: %d numbers, %d regressed (tolerance %d%% over the worst base run)"
          % (compared, len(regressions), round(100 * tolerance)))
    if not compared:
        print("compare: the files share no number")
        return 1
    if regressions and single:
        print("compare: NEW is one run: measure again (./dev baseline NEW2.json) and pass both before believing it")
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
    ap.add_argument("new", nargs="+", help="one or more files of the same binary; the best run counts")
    ap.add_argument("--tolerance", type=float, default=0.10)
    args = ap.parse_args()
    with open(args.base) as f:
        base = normalize(json.load(f))
    new = []
    for path in args.new:
        with open(path) as f:
            new.append(normalize(json.load(f)))
    return compare(base, merge(new), args.tolerance)


if __name__ == "__main__":
    sys.exit(main())
