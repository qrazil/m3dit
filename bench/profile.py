#!/usr/bin/env python3
"""Hot-path attribution for m3: the Python half of bench/profile.sh.

Each scenario runs the editor in a pty (bench/uxperf.py's Editor) under
bench/perf_sampler, marks the time windows that are the scenario's work, and
attributes the samples inside them:

  top symbols     self samples per function (the outermost non-inline frame),
                  with the bucket each falls in
  buckets         m3 code, rt_alloc+free, rc_inc+dec, rt_stack_check, enum
                  boxing, bounds+overflow, runtime other, libc other, syscalls
  m3 inclusive    the m3 functions most samples pass through (call chains)
  allocations     with --counters BIN: exact rt_alloc counts in the same
                  windows, split into boxed enums (reference-payload Option,
                  Result and the program's own) and other objects

How the buckets are drawn (docs/PERF-ATTRIBUTION.md, "Method"):
  * user-space samples only; the kernel time of the window (stime from
    /proc/PID/stat) is the "syscalls" bucket, and the sample buckets share the
    user time (utime) in proportion to their samples;
  * an address is resolved with addr2line -i: if its innermost inline frame
    is one of rt.h's checked accessors (rt_index_get, rt_iadd, ...) the
    sample is "bounds+overflow" (the access and its check; an upper bound);
  * rt_alloc, malloc, free and the emitted drop_/copy_/walk_ glue are
    "rt_alloc+free"; the part of that bucket that boxed enums account for,
    by their share of the allocated objects (--counters), is moved to "enum
    boxing", plus the drop/copy glue of enum types itself.
"""
import argparse
import bisect
import collections
import json
import os
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bench  # noqa: E402  (the 100k-line file of bench.py)
import uxperf  # noqa: E402  (the pty Editor and the fixtures)

BUCKETS = ["m3 code", "rt_alloc+free", "enum boxing", "rc_inc+dec", "rt_stack_check",
           "bounds+overflow", "runtime other", "libc other", "syscalls"]
ALLOC_FUNCS = {"rt_alloc", "rt_free", "rt_dealloc", "rt_alloc_immortal", "malloc", "free", "cfree", "realloc", "calloc",
               "_int_malloc", "_int_free", "_int_realloc", "malloc_consolidate", "unlink_chunk",
               "tcache_get", "tcache_put", "__libc_malloc", "__libc_free", "__libc_realloc",
               "__libc_calloc", "_int_free_merge_chunk", "_int_free_create_chunk",
               "_int_free_maybe_consolidate", "sysmalloc", "__default_morecore", "brk", "sbrk",
               "alloc_perturb", "free_perturb"}
RC_FUNCS = {"rc_inc", "rc_dec", "rc_dec_slow", "rt_rc_release", "rc_release"}
CHECK_INLINES = {"rt_index_get", "rt_index_set", "rt_index_get_at", "rt_index_set_at",
                 "rt_bytes_get", "rt_bytes_set", "rt_bytes_get_at", "rt_bytes_set_at",
                 "rt_iadd", "rt_isub", "rt_imul", "rt_idiv", "rt_imod", "rt_ishl", "rt_ishr",
                 "rt_check_mutable", "rt_f2i"}
# user-space halves of system calls (the instruction after `syscall`): counted with the kernel time
SYSCALL_FUNCS = {"__futex_abstimed_wait_common", "futex_wait", "__lll_lock_wait", "__lll_lock_wake",
                 "clock_nanosleep", "__clock_nanosleep", "nanosleep", "epoll_wait", "epoll_pwait", "read",
                 "__libc_read", "write", "__libc_write", "poll", "__poll", "ppoll", "select", "pselect",
                 "sched_yield", "__sched_yield", "syscall", "__GI___futex_abstimed_wait_cancelable64",
                 "__futex_abstimed_wait_cancelable64", "pthread_cond_wait", "pthread_cond_timedwait",
                 "___pthread_cond_timedwait64", "eventfd_write", "eventfd_read", "clock_gettime",
                 "__clock_gettime", "ioctl", "madvise", "munmap", "mmap", "mmap64", "__mmap", "__munmap",
                 "mprotect", "openat", "close", "fstat", "lseek", "__GI___clock_gettime", "brk", "__brk",
                 "getpid", "kill", "rt_sigprocmask", "sigprocmask", "pthread_sigmask"}
RUNTIME_FILES = ("rt.c", "scheduler.c", "greenthread.c", "reactor_epoll.c", "sys_linux.c",
                 "sys_libc.c", "heapwatch.c", "ctx_switch_x86_64.S", "rt.h")


# -- the emitted C: which types are boxed enums -----------------------------------

def read_types(c_path):
    """{"T4": (name, is_boxed_enum, has_a_reference_payload)} from the emitted C."""
    types = {}
    if not c_path or not os.path.exists(c_path):
        return types
    comment = None
    lines = iter(open(c_path, errors="replace"))
    for line in lines:
        if line.startswith("/* ") and line.rstrip().endswith("*/"):
            comment = line[3:].rsplit("*/", 1)[0].strip()
            continue
        if line.startswith("typedef struct {") and comment is not None:
            body = []
            for nxt in lines:   # up to the closing "} TN;" at column 0
                if nxt.startswith("}"):
                    m = re.match(r"\}\s*(T\d+)\s*;", nxt)
                    if m:
                        boxed = [b.strip() for b in body[:2]] == ["Obj hdr;", "int64_t tag;"]
                        # m31 boxes an enum with a reference payload, and one whose scalar
                        # payload is over 16 bytes (TUI_style#Colour's Rgb(int, int, int))
                        has_ref = any("Obj *" in b for b in body[2:])
                        types[m.group(1)] = (comment.split(" -- ")[0], boxed, has_ref)
                    break
                body.append(nxt)
            comment = None
            continue
        comment = None
    return types


# -- static anatomy of emitted functions -------------------------------------------------

ANATOMY = [
    ("rt_stack_check", r"\brt_stack_check\(\)"),
    ("rc_inc", r"\brc_inc\("),
    ("rc_dec", r"\brc_dec\("),
    ("rt_alloc", r"\brt_alloc\("),
    ("overflow checks", r"\brt_i(?:add|sub|mul|div|mod|shl|shr)\("),
    ("bounds checks", r"\brt_(?:index|bytes)_(?:get|set)(?:_at)?\(|\brt_str_byte_at\("),
    ("frozen checks", r"\brt_check_mutable\("),
    ("interface calls (vtable)", r"vtable\["),
    ("direct calls", r"\bfn_[A-Za-z0-9_]+\("),
]


def c_functions(c_path):
    """{C name: (first line, the lines)} for every emitted fn_ definition."""
    funcs = {}
    head = re.compile(r"^([A-Za-z].*?)\b(fn_[A-Za-z0-9_]+)\(.*\) \{$")
    with open(c_path, errors="replace") as f:
        lines = f.readlines()
    i = 0
    while i < len(lines):
        m = head.match(lines[i])
        if m:
            j = i + 1
            while j < len(lines) and lines[j] != "}\n":
                j += 1
            funcs[m.group(2)] = (i + 1, lines[i:j + 1])
            i = j + 1
        else:
            i += 1
    return funcs


def anatomy(c_path, names):
    types = read_types(c_path)
    boxed = {t for t, (_n, b, _r) in types.items() if b}
    funcs = c_functions(c_path)
    if names == ["summary"]:
        body = "".join("".join(v[1][1:]) for v in funcs.values())   # bodies, without the headers
        static = sum(1 for v in funcs.values() if v[1][0].startswith("static"))
        print("emitted functions: %d, static: %d, external linkage: %d" % (len(funcs), static, len(funcs) - static))
        for label, pat in ANATOMY:
            print("%s: %d" % (label, len(re.findall(pat, body))))
        allocs = re.findall(r"rt_alloc\(sizeof\((T\d+)\)", body)
        nbox = sum(1 for t in allocs if t in boxed)
        print("allocation sites: %d, of them boxed enums: %d (%d Option/Result)" % (
            len(allocs), nbox, sum(1 for t in allocs if t in boxed and types[t][0].startswith(("Option$", "Result$")))))
        print("heap types: %d, of them boxed enums: %d (%d with no reference payload, boxed for size)" % (
            len(types), len(boxed), sum(1 for t in boxed if not types[t][2])))
        return
    for name in names:
        cname = name if name.startswith("fn_") else "fn_" + re.sub(r"\.", "___", name, count=0)
        if cname not in funcs:   # Module.Type.method -> fn_Module____Type___method
            parts = name.split(".")
            cname = "fn_" + parts[0] + ("____" + "___".join(parts[1:]) if len(parts) > 1 else "")
        if cname not in funcs:
            print("%s: not found" % name)
            continue
        line, text = funcs[cname]
        body = "".join(text[1:])
        allocs = re.findall(r"rt_alloc\(sizeof\((T\d+)\)", body)
        print("%s (%s:%d): %d lines, %s linkage" % (pretty(cname), os.path.basename(c_path), line, len(text),
                                                   "static" if text[0].startswith("static") else "external"))
        for label, pat in ANATOMY:
            print("  %s: %d" % (label, len(re.findall(pat, body))))
        print("  rt_alloc of boxed enums: %d (%s)" % (
            sum(1 for t in allocs if t in boxed),
            ", ".join(sorted({types[t][0] for t in allocs if t in boxed})) or "none"))


# -- symbols ---------------------------------------------------------------------------

class Symbols:
    """Address -> (function, innermost inline frame, source file) for the m3
    binary (addr2line -i), and nearest-symbol lookup for shared libraries."""

    def __init__(self, binary, maps, shared=None):
        self.binary = os.path.realpath(binary)
        self.maps = [m[:4] for m in maps if m[4]]   # executable: (start, end, offset, path)
        self.base = {}
        for start, _end, off, path, _x in maps:
            if off == 0 and (path not in self.base or start < self.base[path]):
                self.base[path] = start
        # each process has its own library addresses (ASLR): one Symbols per process, sharing
        # the binary's addresses (not position independent) and the library symbol tables
        shared = shared if shared is not None else {"exe": {}, "libs": {}}
        self.exe_cache = shared["exe"]
        self.cache = {}
        self.libs = shared["libs"]

    def _lib_table(self, path):
        if path not in self.libs:
            table = []
            for flag in ("-D", ""):
                try:
                    out = subprocess.run(["nm", "-n", "--defined-only"] + ([flag] if flag else []) + [path],
                                         capture_output=True, text=True).stdout
                except OSError:
                    out = ""
                for line in out.splitlines():
                    parts = line.split()
                    if len(parts) >= 3 and parts[1].lower() in ("t", "w", "i"):
                        table.append((int(parts[0], 16), parts[2].split("@")[0]))
            table.sort()
            self.libs[path] = ([a for a, _ in table], [n for _, n in table])
        return self.libs[path]

    def resolve_all(self, addrs):
        for a in addrs:
            if a in self.exe_cache:
                self.cache[a] = self.exe_cache[a]
        exe = [a for a in addrs if a not in self.cache and self._mapping(a) and self._mapping(a)[3] == self.binary]
        if exe:
            proc = subprocess.run(["addr2line", "-a", "-f", "-i", "-e", self.binary],
                                  input="\n".join("%x" % a for a in exe), capture_output=True, text=True)
            cur, frames = None, []
            out = proc.stdout.splitlines()

            def flush():
                if cur is not None:
                    # frames: innermost first; the last one is the real function
                    func = frames[-1][0] if frames else "??"
                    inner = frames[0][0] if frames else "??"
                    src = frames[-1][1] if frames else ""
                    inner_src = frames[0][1] if frames else ""
                    self.cache[cur] = self.exe_cache[cur] = (func, inner, src, inner_src)
            i = 0
            while i < len(out):
                line = out[i]
                if line.startswith("0x") and (i + 1 < len(out)):
                    flush()
                    cur, frames = int(line, 16), []
                    i += 1
                    continue
                if i + 1 < len(out):
                    frames.append((line, os.path.basename(out[i + 1].split(":")[0])))
                    i += 2
                else:
                    i += 1
            flush()
        for a in addrs:
            if a not in self.cache:
                self.cache[a] = self._lib_resolve(a)

    def _mapping(self, a):
        for start, end, off, path in self.maps:
            if start <= a < end:
                return (start, end, off, path)
        return None

    def _lib_resolve(self, a):
        m = self._mapping(a)
        if m is None:
            return ("[unknown]", "[unknown]", "", "")
        start, _end, off, path = m
        if path == self.binary:
            return ("??", "??", "", "")
        keys, names = self._lib_table(path)
        rel = a - self.base.get(path, start - off)   # symbol values are relative to the load base
        i = bisect.bisect_right(keys, rel) - 1
        name = names[i] if i >= 0 else "[%s]" % os.path.basename(path)
        return (name, name, os.path.basename(path), os.path.basename(path))

    def get(self, a):
        return self.cache.get(a, ("[unknown]", "[unknown]", "", ""))


def pretty(func):
    """fn_MED_buffer____Buffer___insert -> MED_buffer.Buffer.insert"""
    if func.startswith("fn_"):
        return func[3:].replace("____", ".").replace("___", ".")
    return func


def bucket_of(func, inner, src, inner_src, types):
    if func in SYSCALL_FUNCS:
        return "syscalls"
    if inner in CHECK_INLINES or func == "rt_str_byte_at":
        return "bounds+overflow"
    if func in RC_FUNCS or inner in RC_FUNCS:
        return "rc_inc+dec"
    if func == "rt_stack_check" or inner == "rt_stack_check":
        return "rt_stack_check"
    if func in ALLOC_FUNCS or inner in ALLOC_FUNCS:
        return "rt_alloc+free"
    m = re.match(r"(drop|copy|walk)_(T\d+)$", func)
    if m:
        name, boxed, _ref = types.get(m.group(2), ("", False, False))
        return "enum boxing" if boxed else "rt_alloc+free"
    if func.startswith("fn_") or src == "m3.c" or src.endswith("m3-prof.c") or src.endswith(".c") and src.startswith("m3"):
        return "m3 code"
    if src in RUNTIME_FILES or func.startswith(("rt_", "sched_", "gt_", "sys_", "rc_")):
        return "runtime other"
    return "libc other"


# -- the sampler's output ----------------------------------------------------------------

def read_samples(path):
    maps, samples, lost = [], [], 0
    with open(path) as f:
        for line in f:
            tag = line[:1]
            if tag == "S":
                parts = line.split()
                if len(parts) < 5 or not line.endswith("\n"):
                    continue    # the last line of a sampler that was killed
                samples.append((int(parts[1]), int(parts[2]), [int(x, 16) for x in parts[4:]]))
            elif tag == "M":
                parts = line[2:].split()
                if len(parts) >= 6:
                    a, b = parts[0].split("-")
                    maps.append((int(a, 16), int(b, 16), int(parts[2], 16), parts[5], "x" in parts[1]))
            elif tag == "L":
                lost += int(line.split()[1])
    return maps, samples, lost


def read_counters(path):
    if not path or not os.path.exists(path):
        return None
    import array
    words = array.array("Q")
    with open(path, "rb") as f:
        words.frombytes(f.read())
    if len(words) < 8 or words[0] != 0x6d3370726f66:
        return None
    per_type = {}
    for i in range(8, len(words) - 2, 3):
        if words[i]:
            per_type[words[i]] = (words[i + 1], words[i + 2])
    return {"rc_inc": words[1], "rc_dec": words[2], "stack_check": words[3],
            "allocs": words[4], "alloc_bytes": words[5], "types": per_type}


def diff_counters(a, b):
    if a is None or b is None:
        return None
    out = {k: b[k] - a[k] for k in ("rc_inc", "rc_dec", "stack_check", "allocs", "alloc_bytes")}
    types = {}
    for k, (n, by) in b["types"].items():
        n0, by0 = a["types"].get(k, (0, 0))
        if n - n0:
            types[k] = (n - n0, by - by0)
    out["types"] = types
    return out


def add_counters(total, d):
    if d is None:
        return total
    if total is None:
        return {k: (dict(v) if isinstance(v, dict) else v) for k, v in d.items()}
    for k in ("rc_inc", "rc_dec", "stack_check", "allocs", "alloc_bytes"):
        total[k] += d[k]
    for k, (n, by) in d["types"].items():
        n0, by0 = total["types"].get(k, (0, 0))
        total["types"][k] = (n0 + n, by0 + by)
    return total


def type_names(binary):
    """TypeInfo address -> C symbol, from nm."""
    out = subprocess.run(["nm", "--defined-only", binary], capture_output=True, text=True).stdout
    names = {}
    for line in out.splitlines():
        parts = line.split()
        if len(parts) == 3 and (parts[2].startswith("ti_") or parts[2].startswith("rt_") and parts[2].endswith("_type")):
            names[int(parts[0], 16)] = parts[2]
    return names


def classify_allocs(counts, binary, types):
    """Split allocations into boxed enums (Option/Result with a reference payload,
    and the program's own) and other objects."""
    names = type_names(binary)
    rows = collections.Counter()
    nbytes = collections.Counter()
    kinds = collections.Counter()
    for addr, (n, by) in counts["types"].items():
        sym = names.get(addr, "0x%x" % addr)
        m = re.match(r"ti_(T\d+)", sym)
        if m and m.group(1) in types:
            tname, boxed, has_ref = types[m.group(1)]
        else:
            tname, boxed, has_ref = sym, False, False
        if boxed and not has_ref:
            kind = "enum box: scalar, boxed for size"
        elif boxed:
            kind = "enum box: Option/Result" if tname.startswith(("Option$", "Result$")) else "enum box: other ref payload"
        elif tname in ("rt_str_type",) or sym == "rt_str_type":
            kind = "str"
        else:
            kind = "other object"
        rows[(tname, kind)] += n
        nbytes[(tname, kind)] += by
        kinds[kind] += n
    return rows, nbytes, kinds


# -- per-process CPU time ------------------------------------------------------------------

def cpu_ns(pid):
    """On-CPU nanoseconds of every thread of pid (user and kernel), from schedstat."""
    if not pid:
        return None
    total = 0
    try:
        tasks = os.listdir("/proc/%d/task" % pid)
    except OSError:
        return None
    for tid in tasks:
        try:
            with open("/proc/%d/task/%s/schedstat" % (pid, tid)) as f:
                total += int(f.read().split()[0])
        except (OSError, ValueError, IndexError):
            pass
    return total


def child_pid(pid, timeout=2.0):
    end = time.time() + timeout
    while time.time() < end:
        try:
            with open("/proc/%d/task/%d/children" % (pid, pid)) as f:
                kids = f.read().split()
            if kids:
                return int(kids[0])
        except OSError:
            return None
        time.sleep(0.005)
    return None


# -- scenarios ----------------------------------------------------------------------------

class Run:
    """One editor process under the sampler, with its windows."""

    def __init__(self, args, root, files, tag, rows=None, cols=None, binary=None, counting=False):
        self.out = os.path.join(args.out, "%s.samples" % tag)
        self.counters = os.path.join(args.out, "%s.counters" % tag) if counting else None
        wrapper = os.path.join(args.out, "run-%s.sh" % tag)
        with open(wrapper, "w") as f:
            f.write('#!/bin/sh\nexec "%s" "%s" -f %d -- "%s" "$@"\n' % (
                args.sampler, self.out, args.hz, os.path.abspath(binary or args.m3d)))
        os.chmod(wrapper, 0o755)
        env = dict(args.env)
        env["GIT_CEILING_DIRECTORIES"] = os.path.dirname(root)
        if counting:
            env["M3_PROF_COUNTERS"] = self.counters
        self.t_spawn = time.monotonic_ns()
        self.ed = uxperf.Editor(wrapper, root, files, rows or args.rows, cols or args.cols, env=env)
        self.pid = child_pid(self.ed.proc.pid)
        self.windows = []       # (t0_ns, t1_ns, utime, stime, counters diff)
        self.counter_total = None

    def calibrate(self, seconds=1.0):
        """The editor's own idle CPU rate (runtime timers), subtracted from the quiet tails."""
        c0 = cpu_ns(self.pid)
        t0 = time.perf_counter()
        self.ed.read_frames(t0 + seconds, 99.0)
        c1 = cpu_ns(self.pid)
        self.idle_rate = (c1 - c0) / 1e9 / (time.perf_counter() - t0) if c0 is not None and c1 is not None else 0.0

    def window(self, fn):
        """Run fn (it returns the seconds from its start to the end of its last frame, or
        None) as one window: the samples from its start to that last frame, and the CPU
        time of the process over it (schedstat, all threads), less the idle rate over the
        quiet tail the harness waits for after the last frame."""
        t0 = time.monotonic_ns()
        p0 = time.perf_counter()
        c0 = cpu_ns(self.pid)
        k0 = read_counters(self.counters)
        settled = fn()
        p1 = time.perf_counter()
        t1 = time.monotonic_ns()
        c1 = cpu_ns(self.pid)
        k1 = read_counters(self.counters)
        if settled is None:
            settled = p1 - p0
        t_end = t0 + int(settled * 1e9)
        quiet = max(0.0, (p1 - p0) - settled)
        cpu = ((c1 - c0) / 1e9 - getattr(self, "idle_rate", 0.0) * quiet) if c0 is not None and c1 is not None else 0.0
        self.windows.append((t0, min(t_end, t1), max(0.0, cpu)))
        self.counter_total = add_counters(self.counter_total, diff_counters(k0, k1))

    def close(self):
        # quit and wait for the sampler to see the editor exit (uxperf's close kills after 3 s,
        # which would cut the sample file); then the usual close
        self.ed.send(b"\x1b\x1b:qa!\r", limit=1.0)
        end = time.time() + 20
        while time.time() < end and self.ed.proc.poll() is None:
            self.ed.read_frames(time.perf_counter() + 0.1, 0.05)
        self.ed.close()


def _startup_window(run):
    """The window of a startup run: spawn to the end of the first frame (CPU time read
    20 ms after it, the shortest quiet the harness can tell)."""
    frames, _ = run.ed.read_frames(time.perf_counter() + 5.0, 0.02, min_frames=1)
    c = cpu_ns(run.pid)
    k = read_counters(run.counters)
    t1 = time.monotonic_ns()
    if frames.items:
        t1 -= int((time.perf_counter() - frames.items[0][1]) * 1e9)
    run.windows.append((run.t_spawn, t1, (c or 0) / 1e9))
    if k is not None:
        zero = {"rc_inc": 0, "rc_dec": 0, "stack_check": 0, "allocs": 0, "alloc_bytes": 0, "types": {}}
        run.counter_total = add_counters(run.counter_total, diff_counters(zero, k))
    run.ed.settle(0.2, 5)


def scen_startup(args, root, counting=False, binary=None):
    path = os.path.join(root, "start.txt")
    uxperf.make_source(path, 1000)
    runs = []
    for i in range(args.runs):
        r = Run(args, root, [path], "startup-%s%d" % ("c" if counting else "", i), binary=binary, counting=counting)
        _startup_window(r)
        r.close()
        runs.append(r)
    return runs


def _repeat(args, files, root, tag, setup, steps, counting, binary, rows=None, cols=None, reps=None):
    r = Run(args, root, files, tag, rows=rows, cols=cols, binary=binary, counting=counting)
    try:
        r.ed.settle(0.4, 10)
        for keys in setup:
            r.ed.key(keys, quiet=0.15, limit=3.0)
        r.ed.settle(0.3)
        r.calibrate()
        for _ in range(reps or args.runs):
            for keys, quiet, undo in steps:
                r.window(lambda: r.ed.key(keys, quiet=quiet, limit=5.0)["settled"])
                if undo:
                    r.ed.key(undo, quiet=0.12)
                    r.ed.settle(0.12)
    finally:
        r.close()
    return [r]


def scen_paste(args, root, counting=False, binary=None):
    # bench/bench.py's paste: 1 MB at the top of a 100k-line file, in Insert mode
    path = os.path.join(root, "paste.txt")
    if not os.path.exists(path):
        uxperf.make_source(path, 100000)
    payload = ("the quick brown fox jumps over the lazy dog\n" * 24000)[:1000000]
    body = b"\x1b[200~" + payload.encode() + b"\x1b[201~"
    runs = []
    for i in range(max(1, min(args.runs, 5))):
        r = Run(args, root, [path], "paste-%s%d" % ("c" if counting else "", i), binary=binary, counting=counting)
        try:
            r.ed.settle(0.4, 10)
            r.ed.key("gg", quiet=0.1)
            r.ed.key("i", quiet=0.1)
            r.calibrate()

            def go():
                p0 = time.perf_counter()
                r.ed.write(body)
                frames, _ = r.ed.read_frames(p0 + 60, 0.3)
                return (frames.items[-1][1] - p0) if frames.items else None
            r.window(go)
        finally:
            r.close()
        runs.append(r)
    return runs


def scen_keystorm(args, root, counting=False, binary=None):
    path = os.path.join(root, "storm.txt")
    uxperf.make_source(path, 20)
    body = b"jk" * (1 << 19)
    r = Run(args, root, [path], "keystorm%s" % ("-c" if counting else ""), binary=binary, counting=counting)
    try:
        r.ed.settle(0.4, 10)
        r.calibrate()

        def go():
            p0 = time.perf_counter()
            r.ed.write(body)
            frames, _ = r.ed.read_frames(p0 + 180, 0.5)
            return (frames.items[-1][1] - p0) if frames.items else None
        r.window(go)
    finally:
        r.close()
    return [r]


def scen_picker(args, root, counting=False, binary=None):
    big = os.path.join(root, "big.txt")
    uxperf.make_source(big, 3000)
    return _repeat(args, [big], root, "picker%s" % ("-c" if counting else ""), ["500G"],
                   [(" ff", 0.35, "\x1b")], counting, binary, rows=60, cols=200)


def scen_vsplit(args, root, counting=False, binary=None):
    big = os.path.join(root, "big.txt")
    uxperf.make_source(big, 3000)
    return _repeat(args, [big], root, "vsplit%s" % ("-c" if counting else ""), ["500G"],
                   [(":vsplit\r", 0.15, ":q\r")], counting, binary, rows=60, cols=200)


def scen_gn(args, root, counting=False, binary=None):
    big = os.path.join(root, "big.txt")
    uxperf.make_source(big, 3000)
    return _repeat(args, [big], root, "gn%s" % ("-c" if counting else ""), ["500G", "/needle_rare\r", "500G"],
                   [("G", 0.12, "500G"), ("n", 0.12, "N")], counting, binary, rows=60, cols=200)


def scen_mc100(args, root, counting=False, binary=None):
    path = os.path.join(root, "mc100.py")
    with open(path, "w") as handle:
        handle.write("".join("value_%d = compute(%d)\n" % (i, i) for i in range(400)))
    return _repeat(args, [path], root, "mc100%s" % ("-c" if counting else ""), ["\x1b[1;5B" * 99, "A"], [("a", 0.05, None)],
                   counting, binary, rows=60, cols=200, reps=100)


def _big_c(root, lines=100000):
    path = os.path.join(root, "big.c")
    if not os.path.exists(path):
        bench.make_source(path, lines)
    return path


def scen_typing(args, root, counting=False, binary=None):
    return _repeat(args, [_big_c(root)], root, "typing%s" % ("-c" if counting else ""), ["i"], [("x" * 2000, 0.15, None)],
                   counting, binary, rows=24, cols=80, reps=min(args.runs, 3))


def scen_scroll(args, root, counting=False, binary=None):
    return _repeat(args, [_big_c(root)], root, "scroll%s" % ("-c" if counting else ""), [], [("\x04" * 200, 0.15, "gg"), ("\x06" * 200, 0.15, "gg")],
                   counting, binary, rows=24, cols=80)


def scen_prose(args, root, counting=False, binary=None):
    path = os.path.join(root, "prose.md")
    with open(path, "w") as handle:
        handle.write("Il a \u00e9t\u00e9 not\u00e9 que la for\u00eat \u00e9tait tr\u00e8s \u00e2g\u00e9e. " * 40 + "\n")
    return _repeat(args, [path], root, "prose%s" % ("-c" if counting else ""), [], [("l", 0.05, None)],
                   counting, binary, rows=24, cols=80, reps=args.runs * 5)


def scen_edits(args, root, counting=False, binary=None):
    return _repeat(args, [_big_c(root)], root, "edits%s" % ("-c" if counting else ""), [], [("jx" * 1000, 0.15, None)],
                   counting, binary, rows=24, cols=80, reps=1)


def scen_searchn(args, root, counting=False, binary=None):
    return _repeat(args, [_big_c(root)], root, "searchn%s" % ("-c" if counting else ""), ["/needle_rare\r"], [("n" * 20, 0.15, None)],
                   counting, binary, rows=24, cols=80)


def scen_ctype(args, root, counting=False, binary=None):
    path = os.path.join(root, "functions.c")
    with open(path, "w") as handle:
        handle.write("".join("int f%d(int a) {\n    return a + %d;\n}\n\n" % (i, i) for i in range(2500)))
    return _repeat(args, [path], root, "ctype%s" % ("-c" if counting else ""), ["5000Gi"], [("a", 0.05, None)],
                   counting, binary, rows=24, cols=80, reps=300)


def scen_wide(args, root, counting=False, binary=None):
    path = os.path.join(root, "wide.txt")
    with open(path, "w") as handle:
        handle.write("\u6f22\U0001f642x" * 3000 + "\n")
    return _repeat(args, [path], root, "wide%s" % ("-c" if counting else ""), [], [("l", 0.05, None)],
                   counting, binary, rows=24, cols=80)


def scen_idle(args, root, counting=False, binary=None):
    path = os.path.join(root, "idle.txt")
    uxperf.make_source(path, 200)
    r = Run(args, root, [path], "idle%s" % ("-c" if counting else ""), binary=binary, counting=counting)
    try:
        r.ed.settle(2.0, 10)    # past the 1.5 s after the last input: the idle tick
        r.window(lambda: r.ed.read_frames(time.perf_counter() + args.idle_seconds, 99.0) and None)
    finally:
        r.close()
    return [r]


SCENARIOS = collections.OrderedDict([
    ("paste", (scen_paste, "1 MB bracketed paste at the top of a 100k-line file (bench.py's; one process per run, at most 5)")),
    ("keystorm", (scen_keystorm, "1 MB of unbracketed j/k keys, one process")),
    ("picker", (scen_picker, "<Space>ff open at 200x60 (then <Esc>), --runs times")),
    ("vsplit", (scen_vsplit, ":vsplit at 200x60 (then :q), --runs times")),
    ("gn", (scen_gn, "G and n at 200x60 (each undone), --runs times")),
    ("mc100", (scen_mc100, "a character typed at 100 cursors at 200x60, 100 times")),
    ("typing", (scen_typing, "2000 characters typed at the top of a 100k-line C file (bench.py's), up to 3 times")),
    ("edits", (scen_edits, "`jx` 1000 times in a 100k-line C file (bench.py's memory case)")),
    ("searchn", (scen_searchn, "`n` 20 times in a 100k-line C file, --runs times")),
    ("ctype", (scen_ctype, "300 characters typed 50 ms apart in a 10k-line C file (tree-sitter)")),
    ("scroll", (scen_scroll, "<C-d> 200 times, then <C-f> 200 times in a 100k-line C file (bench.py's), --runs times")),
    ("prose", (scen_prose, "`l` on a wrapped line of 1800 characters of French, 5 times --runs times")),
    ("wide", (scen_wide, "`l` on a line of 9000 characters, mostly wide ones, --runs times")),
    ("startup", (scen_startup, "spawn to the end of the first frame on 1k lines, --runs processes")),
    ("idle", (scen_idle, "an idle editor for --idle-seconds")),
])


# -- attribution ----------------------------------------------------------------------------

def attribute(runs, binary, types, alloc_kinds=None, hz=4000):
    """Samples inside the windows -> top symbols, buckets, inclusive m3 functions."""
    selected = []       # resolved call chains: [(func, inner, src, inner_src), ...]
    lost = 0
    cpu_total = 0.0
    shared = {"exe": {}, "libs": {}}
    for r in runs:
        if not os.path.exists(r.out):
            continue
        maps, samples, l = read_samples(r.out)
        lost += l
        chains = []
        for (t0, t1, c) in r.windows:
            cpu_total += c
            for t, pid, chain in samples:
                if t0 <= t <= t1 and (r.pid is None or pid == r.pid):
                    chains.append(chain)
        syms = Symbols(binary, maps, shared)
        syms.resolve_all(sorted({a for chain in chains for a in chain}))
        selected.extend([syms.get(a) for a in chain] for chain in chains)
    self_funcs = collections.Counter()
    func_bucket = {}
    buckets = collections.Counter()
    inclusive = collections.Counter()
    via = collections.defaultdict(collections.Counter)
    for chain in selected:
        if not chain:
            continue
        func, inner, src, inner_src = chain[0]
        b = bucket_of(func, inner, src, inner_src, types)
        buckets[b] += 1
        label = func if b != "bounds+overflow" else "%s (%s)" % (func, inner)
        self_funcs[label] += 1
        func_bucket[label] = b
        # the innermost m3 function the sample is under (for runtime and libc symbols)
        for frame in chain[1:] if func.startswith("fn_") else chain:
            f = frame[0]
            if f.startswith("fn_") and f != func:
                via[label][f] += 1
                break
        seen = set()
        for frame in chain:
            f = frame[0]
            if f.startswith("fn_") and f not in seen:
                seen.add(f)
                inclusive[f] += 1
    n = sum(buckets.values())
    ut = n / float(hz)                  # user time: one sample per 1/hz s of user CPU
    st = max(0.0, cpu_total - ut)       # the rest of the on-CPU time is the kernel's
    cpu = ut + st
    # move the enum boxes' share of allocation and freeing into "enum boxing"
    enum_share = None
    if alloc_kinds:
        total = sum(alloc_kinds.values())
        boxes = sum(v for k, v in alloc_kinds.items() if k.startswith("enum box"))
        if total:
            enum_share = boxes / total
            moved = buckets["rt_alloc+free"] * enum_share
            buckets["rt_alloc+free"] -= moved
            buckets["enum boxing"] += moved
    shares = {}
    for b in BUCKETS:
        if b == "syscalls":
            frac = buckets[b] / n if n else 0.0
            shares[b] = (100.0 * (st + frac * ut) / cpu) if cpu else None
        else:
            frac = buckets[b] / n if n else 0.0
            shares[b] = 100.0 * frac * (ut / cpu if cpu else 1.0)
    return {
        "samples": n, "lost": lost, "utime": ut, "stime": st, "windows": sum(len(r.windows) for r in runs),
        "wall": sum((t1 - t0) / 1e9 for r in runs for (t0, t1, _c) in r.windows),
        "top": [(f, c, func_bucket[f], via[f].most_common(1)[0][0] if via[f] else "")
                for f, c in self_funcs.most_common(args_top())],
        "buckets": shares,
        "inclusive": [(f, c) for f, c in inclusive.most_common(args_top())],
        "enum_alloc_share": enum_share,
    }


_TOP = [10]


def args_top():
    return _TOP[0]


def pct(v):
    return "-" if v is None else "%.1f" % v


def report(name, res, alloc):
    print("### %s\n" % name)
    print("%d windows, %.3f s wall in them, %d samples (%d lost), user %.3f s (samples), kernel %.3f s (schedstat - user)\n" % (
        res["windows"], res["wall"], res["samples"], res["lost"], res["utime"], res["stime"]))
    n = res["samples"] or 1
    print("| # | symbol (self) | samples | % of samples | bucket | mostly under (m3) |")
    print("|---|---|---|---|---|---|")
    for i, (f, c, b, v) in enumerate(res["top"], 1):
        print("| %d | `%s` | %d | %.1f | %s | %s |" % (i, pretty(f), c, 100.0 * c / n, b,
                                                     "`%s`" % pretty(v) if v else ""))
    print()
    print("| bucket | % of CPU time in the windows |")
    print("|---|---|")
    for b in BUCKETS:
        print("| %s | %s |" % (b, pct(res["buckets"][b])))
    print()
    print("m3 functions on the stack (inclusive): " + ", ".join(
        "`%s` %.0f%%" % (pretty(f), 100.0 * c / n) for f, c in res["inclusive"]))
    print()
    if alloc:
        counts, rows, nbytes, kinds = alloc
        total = counts["allocs"] or 1
        w = max(1, res["windows"])
        print("Allocations (counting build, same windows): %d objects (%d per window), %d bytes; "
              "rc_inc %d, rc_dec %d, rt_stack_check %d per window\n" % (
                  counts["allocs"], counts["allocs"] // w, counts["alloc_bytes"],
                  counts["rc_inc"] // w, counts["rc_dec"] // w, counts["stack_check"] // w))
        print("| kind | objects | % of objects |")
        print("|---|---|---|")
        for k, v in sorted(kinds.items(), key=lambda kv: -kv[1]):
            print("| %s | %d | %.1f |" % (k, v, 100.0 * v / total))
        print()
        print("| type (top 8) | kind | objects | bytes |")
        print("|---|---|---|---|")
        for (t, k), v in rows.most_common(8):
            print("| `%s` | %s | %d | %d |" % (t, k, v, nbytes[(t, k)]))
        print()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--anatomy", help="FUNC[,FUNC] (Module.Type.method or fn_ name) or `summary`: "
                                      "static counts in the emitted C (--c FILE, default the --m3d binary's .c)")
    ap.add_argument("--c")
    ap.add_argument("--sampler")
    ap.add_argument("--scenarios", default="")
    ap.add_argument("--m3d", default="tmp/prof/m3-prof")
    ap.add_argument("--counters", help="a `profile.sh build --counters` binary: count allocations too")
    ap.add_argument("--out", default="tmp/prof/run")
    ap.add_argument("--runs", type=int, default=20)
    ap.add_argument("--hz", type=int, default=4000)
    ap.add_argument("--rows", type=int, default=60)
    ap.add_argument("--cols", type=int, default=200)
    ap.add_argument("--idle-seconds", type=float, default=10.0)
    ap.add_argument("--top", type=int, default=10)
    ap.add_argument("--json")
    ap.add_argument("--keep", action="store_true", help="keep the raw sample files")
    args = ap.parse_args()
    if args.list:
        for k, (_fn, doc) in SCENARIOS.items():
            print("%-9s %s" % (k, doc))
        return
    if args.anatomy:
        anatomy(args.c or os.path.abspath(args.m3d) + ".c", args.anatomy.split(","))
        return
    _TOP[0] = args.top
    names = [s for s in args.scenarios.split(",") if s]
    if names == ["all"]:
        names = list(SCENARIOS)
    for s in names:
        if s not in SCENARIOS:
            sys.exit("profile: unknown scenario %s (bash bench/profile.sh list)" % s)
    args.env = {}
    args.out = os.path.abspath(args.out)
    os.makedirs(args.out, exist_ok=True)
    binary = os.path.abspath(args.m3d)
    types = read_types(binary + ".c")
    # fixtures outside any git work tree: m3 walks up to a repository otherwise
    base = os.path.join(os.path.expanduser("~"), ".cache", "m3dit-prof")
    os.makedirs(base, exist_ok=True)
    root = tempfile.mkdtemp(prefix="run.", dir=base)
    results = {}
    try:
        for s in names:
            fn = SCENARIOS[s][0]
            runs = fn(args, root)
            alloc = None
            if args.counters:
                cruns = fn(args, root, counting=True, binary=os.path.abspath(args.counters))
                total = None
                windows = 0
                for r in cruns:
                    total = add_counters(total, r.counter_total)
                    windows += len(r.windows)
                if total:
                    ctypes = read_types(os.path.abspath(args.counters) + ".c") or types
                    rows, nbytes, kinds = classify_allocs(total, os.path.abspath(args.counters), ctypes)
                    alloc = (total, rows, nbytes, kinds)
                    total["windows"] = windows
            res = attribute(runs, binary, types, alloc[3] if alloc else None, args.hz)
            report(s, res, alloc)
            results[s] = res
            if alloc:
                total, rows, nbytes, kinds = alloc
                res["alloc"] = {"allocs": total["allocs"], "alloc_bytes": total["alloc_bytes"],
                                "rc_inc": total["rc_inc"], "rc_dec": total["rc_dec"],
                                "stack_check": total["stack_check"], "windows": total["windows"],
                                "kinds": dict(kinds),
                                "types": [[t, k, v, nbytes[(t, k)]] for (t, k), v in rows.most_common(25)]}
            if not args.keep:
                for r in runs:
                    if os.path.exists(r.out):
                        os.remove(r.out)
            sys.stdout.flush()
    finally:
        shutil.rmtree(root, ignore_errors=True)
    if args.json:
        with open(args.json, "w") as f:
            json.dump(results, f, indent=1)


if __name__ == "__main__":
    main()
