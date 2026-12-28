#!/usr/bin/env python3
"""Keep the processor's clock up while editors are timed (bench/ab.sh, bench/baseline.py run, and the
budgets: uxperf.py --check-budgets, tsbench.py --check, termbench.py --check).

Between two steps an editor sleeps, and with the powersave governor of intel_pstate the cores then fall to their lowest
clock. How soon they come back depends on how much the editor did BEFORE the keys, so a binary that idles more cheaply is
timed at a lower clock: 0.32.3 and 1.0.0-rc1 took the same 70 million cycles for 200 CTRL-D, and 20 against 50 ms. The
cores share one clock, so one process of the lowest priority that spins on any of them keeps it up for every binary alike.

A number measured with the clock held is not what a user sees on an idle laptop: docs/UX-PERF.md has both.

  python3 bench/hold_clock.py       spin until the process that started it is gone
  with hold_clock.held(): ...       the same around a measurement
$M3_HOLD_CLOCK=0 turns it off.
"""
import contextlib
import os
import subprocess
import sys


def spin():
    os.nice(19)
    parent = os.getppid()
    while os.getppid() == parent:
        for _ in range(1000000):
            pass


@contextlib.contextmanager
def held():
    child = subprocess.Popen([sys.executable, os.path.abspath(__file__)])
    try:
        yield
    finally:
        child.kill()
        child.wait()


if __name__ == "__main__":
    if os.environ.get("M3_HOLD_CLOCK", "1") != "0":
        spin()
