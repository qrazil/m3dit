#!/usr/bin/env python3
"""The terminal's smoothness, measured and checked (docs/UX-PERF.md, "Terminal").

    python3 bench/termbench.py --m3d ./m3 [--check] [--json OUT] [--flood-bytes 50M] [--budgets FILE] [--set ID=MAX]

Starts a real m3 in a pty (100x30) and measures:

  * idle echo: a character typed into the project's floating terminal (`:Term`, a shell) until it is on the screen,
    p50 and p99 (the terminal's own echo; informational);
  * the flood: `yes | head -c BYTES` (50 MB by default; a script run by `:Term bottom sh flood.sh`) in a split below the text, the keys given back to
    the editor (CTRL-\\ CTRL-N, CTRL-W k, Insert mode in the text window). While the flood runs:
      - input to echo: a character typed in the text window until it is on the screen, p50 and p99;
      - frame gaps: the longest time between two writes of m3 to its pty, from the first key typed during the flood until
        `[Process exited 0]`, and its p99. A thread types 60 keys a second at a steady rate, so m3 always has something
        new to draw: a screen of `y` lines looks the same from one frame to the next and m3 writes nothing for a frame
        that changed nothing, so without the keys a gap would be "nothing to draw", not a stall; with them a gap over
        the 50 ms budget is m3 not drawing;
      - how long the flood took and the throughput;
  * memory: the resident size of m3 before and after the flood (Linux: /proc).

The times are taken by a reader thread that stamps each chunk m3 writes when it arrives, so the screen emulator of the
measuring side (pyte, slow) does not count: the echo time is from the key to the chunk after which the character is
visible.

--check reads the `source = "termbench"` budgets of bench/budgets.toml (the terminal budgets: input-to-echo p99 under
16 ms, no frame gap over 50 ms) and exits 1 when one is missed or not measured. `./dev budgets` measures them too.
Run it on a quiet machine, in the heavy slot (~/mine/ai-kit/toolkit/bin/heavy).
"""
import argparse
import contextlib
import json
import os
import queue
import re
import select
import statistics
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "tests"))
from e2e import Session  # noqa: E402
import fixture_dir  # noqa: E402
import hold_clock  # noqa: E402

LETTERS = "abcdefghilmnopqrstuvwx"   # never "y" (the flood is made of it), "j" or "k" (`jk` leaves Insert mode)


def percentile(values, share):
    ordered = sorted(values)
    if not ordered:
        return None
    return ordered[min(len(ordered) - 1, int(len(ordered) * share))]


def rss_kb(pid):
    try:
        with open("/proc/%d/status" % pid) as handle:
            for line in handle:
                if line.startswith("VmRSS:"):
                    return int(line.split()[1])
    except OSError:
        pass
    return None


def size_bytes(text):
    match = re.fullmatch(r"(\d+)([KMG]?)", text.strip().upper())
    if not match:
        raise argparse.ArgumentTypeError("a size like 50M, 512K or 1000000: %r" % text)
    return int(match.group(1)) * {"": 1, "K": 1 << 10, "M": 1 << 20, "G": 1 << 30}[match.group(2)]


class Stamped:
    """Reads m3's pty in a thread; every chunk is queued with the time it arrived."""

    def __init__(self, session):
        self.session = session
        self.chunks = queue.Queue()
        self.is_done = False
        self.thread = threading.Thread(target=self.run, daemon=True)
        self.thread.start()

    def run(self):
        while not self.is_done:
            ready, _, _ = select.select([self.session.master], [], [], 0.05)
            if not ready:
                continue
            try:
                data = os.read(self.session.master, 65536)
            except OSError:
                break
            stamp = time.monotonic()
            if not data:
                break
            self.chunks.put((stamp, data))

    def feed_until(self, predicate, limit, on_chunk=None):
        """Feed chunks to the screen until predicate() holds; the stamp of that chunk, or None after `limit` seconds."""
        end = time.monotonic() + limit
        while time.monotonic() < end:
            try:
                stamp, data = self.chunks.get(timeout=0.02)
            except queue.Empty:
                continue
            self.session.stream.feed(data)
            if on_chunk:
                on_chunk(stamp)
            if predicate():
                return stamp
        return None

    def stop(self):
        self.is_done = True
        self.thread.join(1.0)


def measure(binary, flood_bytes=50 << 20, idle_keys=30, key_every=1 / 60, limit=180.0, place="bottom"):
    root = fixture_dir.make("m3-termbench-")
    with open(os.path.join(root, "a.txt"), "w") as handle:
        handle.write("".join("line %d\n" % n for n in range(1, 400)))
    sys.setswitchinterval(0.0005)
    s = Session(binary, root, ["a.txt"], env={"SHELL": "/bin/sh", "PS1": "$ "})
    out = {"flood_bytes": flood_bytes, "place": place}
    reader = None
    try:
        assert s.wait_for("line 1"), s.text()
        # idle echo in the project's floating terminal
        s.send(":Term\r", settle=1.0)
        assert s.wait_for("$ "), "no shell prompt in the float:\n" + s.text()
        reader = Stamped(s)
        echoes = []
        for index in range(idle_keys):
            mark = "q%02dz" % index
            sent = time.monotonic()
            os.write(s.master, mark.encode())
            seen = reader.feed_until(lambda: mark in s.text(), 2.0)
            if seen is not None:
                echoes.append((seen - sent) * 1000)
        out["echo_idle_p50_ms"] = statistics.median(echoes) if echoes else None
        out["echo_idle_p99_ms"] = percentile(echoes, 0.99)
        out["echo_idle_samples"] = len(echoes)
        # hide the float (CTRL-U clears the typed marks first), then the flood in a split below
        os.write(s.master, b"\x15\x1c\x11")
        reader.feed_until(lambda: "line 1" in s.text() and "q00z" not in s.text(), 2.0)
        out["rss_before_kb"] = rss_kb(s.proc.pid)
        # a script: `|` on the command line separates ex commands
        with open(os.path.join(root, "flood.sh"), "w") as handle:
            handle.write("yes | head -c %d\n" % flood_bytes)
        os.write(s.master, (":Term %s sh flood.sh\r" % place).encode())
        # a row of the flood: "y" alone in the split, or between the borders of the float
        started = reader.feed_until(lambda: sum(1 for line in s.screen.display if re.search(r"(^|[\s│])y\s*(│|$)", line)) >= 3, 10.0)
        assert started is not None, "the flood never showed:\n" + s.text()
        # the keys back to the editor, the text window above, Insert mode at its first line
        os.write(s.master, b"\x1c\x0e")
        time.sleep(0.05)
        if place == "bottom":
            os.write(s.master, b"\x17k")
        os.write(s.master, b"ggIQ0Q")
        if reader.feed_until(lambda: "Q0Q" in s.text(), 3.0) is None:
            raise AssertionError("the text window never took Insert-mode keys during the flood:\n" + s.text())
        # A sender thread types at a steady rate (`key_every`), whatever the screen emulator here is doing; each key is
        # (time sent, the text its row should show). A new row starts with its own marker (Q1Q, Q2Q...) so a row is never
        # mistaken for an earlier one.
        sent_keys = []
        stop_sending = threading.Event()

        def send_keys():
            row, typed, due = 0, "Q0Q", time.monotonic()
            while not stop_sending.is_set():
                due += key_every
                pause = due - time.monotonic()
                if pause > 0:
                    time.sleep(pause)
                if len(typed) > 70:   # keep a row on one screen row: a new line with the next marker
                    row += 1
                    typed = "Q%dQ" % row
                    data = ("\r" + typed).encode()
                else:
                    typed += LETTERS[len(sent_keys) % len(LETTERS)]
                    data = typed[-1].encode()
                sent = time.monotonic()
                os.write(s.master, data)
                sent_keys.append((sent, typed))

        stamps = []
        latencies = []
        confirmed = [0]

        def stamp_and_confirm(stamp):
            """Every write of m3 is a frame; the newest key whose text is now on the screen confirms it and those before it."""
            stamps.append(stamp)
            text = s.text()
            for index in range(len(sent_keys) - 1, confirmed[0] - 1, -1):
                if sent_keys[index][1] in text:
                    latencies.extend((stamp - sent_keys[one][0]) * 1000 for one in range(confirmed[0], index + 1))
                    confirmed[0] = index + 1
                    break

        sender = threading.Thread(target=send_keys, daemon=True)
        sender.start()
        seen_end = reader.feed_until(lambda: "[Process exited" in s.text(), limit, stamp_and_confirm)
        stop_sending.set()
        sender.join(1.0)
        if seen_end is None:
            raise AssertionError("the flood did not end within %.0f s:\n%s" % (limit, s.text()))
        # the frames stop at the exit message; the last keys still get their echo (not counted as frames)
        frames = list(stamps)
        reader.feed_until(lambda: confirmed[0] >= len(sent_keys), 3.0, stamp_and_confirm)
        missed = len(sent_keys) - confirmed[0]
        stamps = frames
        gaps = [(b - a) * 1000 for a, b in zip(stamps, stamps[1:])]
        out["flood_seconds"] = seen_end - started
        out["flood_mb_per_s"] = flood_bytes / (1 << 20) / max(seen_end - started, 1e-6)
        out["flood_key_echo_p50_ms"] = statistics.median(latencies) if latencies else None
        out["flood_key_echo_p99_ms"] = percentile(latencies, 0.99)
        out["flood_key_echo_max_ms"] = max(latencies) if latencies else None
        out["flood_key_samples"] = len(latencies)
        out["flood_key_missed"] = missed
        out["flood_frame_gap_max_ms"] = max(gaps) if gaps else None
        out["flood_frame_gap_p99_ms"] = percentile(gaps, 0.99)
        out["flood_frames_per_s"] = len(stamps) / max(seen_end - started, 1e-6)
        out["rss_after_kb"] = rss_kb(s.proc.pid)
        if missed:
            # a key that never showed is an unbounded latency: the p99 cannot hide it
            out["flood_key_echo_p99_ms"] = float("inf")
    finally:
        if reader:
            reader.stop()
        s.close()
        import shutil
        shutil.rmtree(root, ignore_errors=True)
    return out


def report(out, stream=sys.stdout):
    def ms(key):
        value = out.get(key)
        return "-" if value is None else "%.1f ms" % value
    print("idle echo (a character typed in the floating terminal to the screen): p50 %s, p99 %s (%s samples)" % (
        ms("echo_idle_p50_ms"), ms("echo_idle_p99_ms"), out.get("echo_idle_samples")), file=stream)
    print("flood: %d MB in %.2f s (%.1f MB/s), %.0f writes of m3 per second" % (
        out["flood_bytes"] >> 20, out.get("flood_seconds", 0), out.get("flood_mb_per_s", 0), out.get("flood_frames_per_s", 0)), file=stream)
    print("input to echo under flood (Insert mode in the text window): p50 %s, p99 %s, worst %s (%s keys, %s missed)" % (
        ms("flood_key_echo_p50_ms"), ms("flood_key_echo_p99_ms"), ms("flood_key_echo_max_ms"),
        out.get("flood_key_samples"), out.get("flood_key_missed")), file=stream)
    print("frame gaps under flood: worst %s, p99 %s" % (ms("flood_frame_gap_max_ms"), ms("flood_frame_gap_p99_ms")), file=stream)
    before, after = out.get("rss_before_kb"), out.get("rss_after_kb")
    if before is not None and after is not None:
        print("resident size: %d KB before, %d KB after the flood (%+d KB)" % (before, after, after - before), file=stream)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--m3d", required=True, help="the m3 binary")
    ap.add_argument("--flood-bytes", type=size_bytes, default=50 << 20, help="what `yes | head -c` prints (default 50M)")
    ap.add_argument("--place", choices=["bottom", "float"], default="bottom",
                    help="where the flood runs: a split below the text (the budgets' case) or a float over it")
    ap.add_argument("--key-every", type=float, default=1 / 60,
                    help="seconds between two keys during the flood (default 1/60; the frame-gap budget assumes keys well under 50 ms apart)")
    ap.add_argument("--json", help="write the numbers here")
    ap.add_argument("--check", action="store_true", help="check the termbench budgets of bench/budgets.toml; exit 1 on a miss")
    ap.add_argument("--budgets", default=None, help="budgets file (default bench/budgets.toml)")
    ap.add_argument("--set", action="append", default=[], metavar="ID=MAX", help="with --check: change one limit")
    args = ap.parse_args()
    # the limits are for a clock that is held up, as in uxperf.py --check-budgets; without --check it is what a user sees
    with hold_clock.held() if args.check else contextlib.nullcontext():
        out = measure(os.path.abspath(args.m3d), flood_bytes=args.flood_bytes, key_every=args.key_every, place=args.place)
    report(out)
    if args.json:
        with open(args.json, "w") as handle:
            json.dump(out, handle, indent=1)
    if args.check:
        import budgets as budget_file
        budgets, _ = budget_file.load(args.budgets or budget_file.DEFAULT)
        budget_file.override(budgets, args.set)
        mine = [b for b in budgets if b["source"] == "termbench"]
        if not mine:
            print("termbench: no termbench budgets in the budgets file", file=sys.stderr)
            return 1
        return 1 if budget_file.check(mine, {"termbench": out}) else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
