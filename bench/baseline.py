#!/usr/bin/env python3
"""Record a perf baseline for one m3 binary: bench/baseline/<version>.json.

    python3 bench/baseline.py run --m3d BIN --out bench/baseline/0.32.1.json
                                  [--runs 30] [--repeats 2] [--bench-runs 5] [--lines 100000] [--note TEXT]
    python3 bench/baseline.py merge --ux 80x24=A.json --ux 200x60=B.json --bench C.json
                                  --m3d BIN --out OUT [--note TEXT]
    python3 bench/baseline.py add --into bench/baseline/0.32.1.json [--note TEXT] RUN.json...

`run` measures (bench/uxperf.py at 80x24 and 200x60, bench/bench.py against nvim
and hx), repeats the m3 measurements --repeats times (default 2) and keeps those
summaries under "repeats", then merges; `merge` only merges JSON written earlier; `add` appends more runs of
the same binary (bench/ab.sh summaries) to a baseline's repeats, widening its spread
with real measurements from another time of day. The baseline
keeps summaries (p50/p99 per action), not raw samples, plus the host (sysinfo,
CPU model, load before and after) and the quiet-machine note, so a later run
can be compared with it (bench/compare.py, M4). Run it through heavy
(./dev baseline) on a quiet machine: no build or test suite at the same time.
The clock is held up meanwhile (bench/hold_clock.py).
The fixtures live outside any git work tree (m3 walks up to a repository).
"""
import argparse
import datetime
import json
import os
import platform
import shutil
import statistics
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import hold_clock  # noqa: E402

ROOT = os.path.dirname(HERE)


def pct(values, q):
    values = sorted(v for v in values if v is not None)
    if not values:
        return None
    return values[min(len(values) - 1, int(round(q * (len(values) - 1))))]


def ms(v):
    return None if v is None else round(v * 1000.0, 3)


def summarize_key(samples):
    def col(name):
        return [s.get(name) for s in samples]
    return {
        "n": len(samples),
        "first_byte_p50_ms": ms(pct(col("first_byte"), 0.5)),
        "first_byte_p99_ms": ms(pct(col("first_byte"), 0.99)),
        "first_frame_p50_ms": ms(pct(col("first_frame"), 0.5)),
        "first_frame_p99_ms": ms(pct(col("first_frame"), 0.99)),
        "settled_p50_ms": ms(pct(col("settled"), 0.5)),
        "frames_p50": pct(col("frames"), 0.5),
        "bytes_first_frame_p50": pct(col("first_frame_bytes"), 0.5),
        "bytes_all_p50": pct(col("bytes_all"), 0.5),
    }


def summarize_ux(report):
    out = {"rows": report.get("rows"), "cols": report.get("cols")}
    for section in ("key", "wrap", "pum", "mc100"):
        if section in report:
            out[section] = {name: summarize_key(s) for name, s in report[section].items()}
    if "hold" in report:
        out["hold"] = {}
        for name, h in report["hold"].items():
            lat = h.get("latency", {})
            out["hold"][name] = {"keys": h["keys"], "frames": h["frames"], "fps": round(h["fps"], 2),
                                 "bytes_per_frame": round(h["bytes_per_frame"], 1),
                                 "latency_p50_ms": ms(lat.get("p50")), "latency_p99_ms": ms(lat.get("p99")),
                                 "latency_max_ms": ms(lat.get("max"))}
    if "resize" in report:
        res = report["resize"]
        out["resize"] = {
            "resize_bytes_p50": pct([s["bytes"] for s in res["resize"]], 0.5),
            "resize_settled_p50_ms": ms(pct([s["settled"] for s in res["resize"]], 0.5)),
            "one_cell_bytes_p50": pct([s["bytes_all"] for s in res["one_cell"]], 0.5),
            "redraw_bytes_p50": pct([s["bytes_all"] for s in res["redraw"]], 0.5),
        }
    if "storm" in report:
        out["storm"] = {name: {k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()}
                        for name, r in report["storm"].items()}
    if "idle" in report:
        out["idle"] = {k: (round(v, 3) if isinstance(v, float) else v) for k, v in report["idle"].items()}
    return out


def summarize_bench(report):
    table = {}
    for row in report["results"]:
        v = row["value"]
        table.setdefault(row["measurement"], {})[row["editor"]] = None if v != v else round(v, 4)
    return {"lines": report["lines"], "runs": report["runs"], "pty": "%dx%d" % (report["cols"], report["rows"]),
            "editors": report.get("editors"), "results": table}


def text_of(argv):
    try:
        return subprocess.run(argv, capture_output=True, text=True, timeout=30).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def host():
    cpu = ""
    try:
        with open("/proc/cpuinfo") as f:
            for line in f:
                if line.startswith("model name"):
                    cpu = line.split(":", 1)[1].strip()
                    break
    except OSError:
        pass
    sysinfo = os.path.expanduser("~/mine/ai-kit/toolkit/bin/sysinfo")
    info = text_of([sysinfo, "--top", "5"]) if os.path.exists(sysinfo) else ""
    return {"uname": " ".join(platform.uname()[:3] + (platform.uname().machine,)), "cpu": cpu,
            "cpus": os.cpu_count(), "loadavg": open("/proc/loadavg").read().split()[:3] if os.path.exists("/proc/loadavg") else None,
            "sysinfo": [line for line in info.splitlines() if line.startswith(("mem:", "swap:", "load:", "gpu:"))],
            "python": platform.python_version()}


def merge(args, ux, bench, load_before=None, repeats=None):
    binary = os.path.abspath(args.m3d)
    version = text_of([binary, "--version"])
    commit = args.commit or text_of(["git", "-C", ROOT, "rev-parse", "HEAD"])
    h = host()
    if load_before is not None:
        h["loadavg_before"] = load_before
    doc = {
        "schema": 1,
        "version": version,
        "commit": commit,
        "binary": binary,
        "m31": os.environ.get("M31_VERSION") or text_of([os.environ["LANGC"], "--version"]) if os.environ.get("LANGC") else None,
        "date": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "host": h,
        "note": args.note,
        "nvim": text_of(["nvim", "--version"]).splitlines()[0] if shutil.which("nvim") else None,
        "hx": text_of(["hx", "--version"]).splitlines()[0] if shutil.which("hx") else None,
        "uxperf": {size: summarize_ux(r) for size, r in ux.items()},
        "bench": summarize_bench(bench) if bench else None,
    }
    if repeats:
        doc["repeats"] = repeats
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w") as f:
        json.dump(doc, f, indent=1, sort_keys=False)
        f.write("\n")
    print(args.out)


def outside_repo_tmp():
    base = os.path.join(os.path.expanduser("~"), ".cache", "m3dit-bench")
    os.makedirs(base, exist_ok=True)
    return tempfile.mkdtemp(prefix="run.", dir=base)


def measure(args, env, keep, tag, editors=None):
    """One uxperf run at each size and one bench.py run: (ux reports by size, bench report)."""
    ux = {}
    for rows, cols in ((24, 80), (60, 200)):
        size = "%dx%d" % (cols, rows)
        path = os.path.join(keep, "%sux-%s.json" % (tag, size))
        subprocess.run([sys.executable, os.path.join(HERE, "uxperf.py"), "--m3d", args.m3d,
                        "--rows", str(rows), "--cols", str(cols), "--runs", str(args.runs),
                        "--watchdog", "1200", "--json", path], env=env, check=True)
        with open(path) as f:
            ux[size] = json.load(f)
    path = os.path.join(keep, "%sbench.json" % tag)
    cmd = [sys.executable, os.path.join(HERE, "bench.py"), "--m3d", args.m3d,
           "--lines", str(args.lines), "--runs", str(args.bench_runs), "--json", path]
    if editors:
        cmd += ["--editors", editors]
    subprocess.run(cmd, env=env, check=True)
    with open(path) as f:
        return ux, json.load(f)


def cmd_run(args):
    args.m3d = os.path.abspath(args.m3d)   # the tools run in the fixture directory
    work = outside_repo_tmp()
    env = dict(os.environ, TMPDIR=work)
    keep = args.keep or os.path.join(work, "raw")
    os.makedirs(keep, exist_ok=True)
    load_before = open("/proc/loadavg").read().split()[:3] if os.path.exists("/proc/loadavg") else None
    try:
        repeats = []
        with hold_clock.held():
            ux, bench = measure(args, env, keep, "")
            for i in range(args.repeats):          # m3 alone: the spread bench/compare.py allows for
                r_ux, r_bench = measure(args, env, keep, "repeat%d-" % (i + 1), editors="m3")
                repeats.append({"uxperf": {size: summarize_ux(r) for size, r in r_ux.items()},
                                "bench": summarize_bench(r_bench)})
        merge(args, ux, bench, load_before, repeats)
    finally:
        shutil.rmtree(work, ignore_errors=True)


def cmd_merge(args):
    ux = {}
    for item in args.ux:
        size, path = item.split("=", 1)
        with open(path) as f:
            ux[size] = json.load(f)
    bench = None
    if args.bench:
        with open(args.bench) as f:
            bench = json.load(f)
    merge(args, ux, bench)


def cmd_add(args):
    """Append more runs of the baseline's binary (bench/ab.sh summaries, other baselines) to its repeats."""
    with open(args.into) as f:
        doc = json.load(f)
    for path in args.runs:
        with open(path) as f:
            run = json.load(f)
        if "uxperf" not in run and "bench" not in run:
            sys.exit("baseline: %s is not a summary (a bench/ab.sh A-1.json or a baseline file)" % path)
        doc.setdefault("repeats", []).append({"uxperf": run.get("uxperf") or {}, "bench": run.get("bench"),
                                              "from": os.path.basename(path)})
    if args.note:
        doc["note"] = (doc.get("note") or "") + " " + args.note
    with open(args.into, "w") as f:
        json.dump(doc, f, indent=1)
        f.write("\n")
    print("%s: %d repeats" % (args.into, len(doc["repeats"])))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--m3d", required=True)
    r.add_argument("--out", required=True)
    r.add_argument("--runs", type=int, default=30)
    r.add_argument("--repeats", type=int, default=2,
                   help="extra uxperf and bench (m3 only) runs kept as the baseline's spread (default 2)")
    r.add_argument("--bench-runs", type=int, default=5)
    r.add_argument("--lines", type=int, default=100000)
    r.add_argument("--note", default="")
    r.add_argument("--commit", help="the source the binary was built from (default: HEAD)")
    r.add_argument("--keep", help="keep the raw uxperf/bench JSON in this directory")
    m = sub.add_parser("merge")
    m.add_argument("--ux", action="append", default=[], help="SIZE=uxperf.json (SIZE like 80x24)")
    m.add_argument("--bench")
    m.add_argument("--m3d", required=True)
    m.add_argument("--out", required=True)
    m.add_argument("--note", default="")
    m.add_argument("--commit", help="the source the binary was built from (default: HEAD)")
    a = sub.add_parser("add", help="append runs of the same binary to a baseline's repeats")
    a.add_argument("--into", required=True)
    a.add_argument("--note", default="", help="appended to the baseline's note")
    a.add_argument("runs", nargs="+", help="summaries: bench/ab.sh OUTDIR/A-1.json, or baseline files")
    args = ap.parse_args()
    {"run": cmd_run, "merge": cmd_merge, "add": cmd_add}[args.cmd](args)


if __name__ == "__main__":
    main()
