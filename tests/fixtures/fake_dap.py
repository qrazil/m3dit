#!/usr/bin/env python3
"""A debug adapter in small, for the mock_dap fixture plugin: the Debug Adapter Protocol on standard streams, offline.

    python3 fake_dap.py [--delay SECONDS] [--crash-once FILE]

The program it "debugs" is a list of line numbers: it stops at each breakpoint in turn, `next` goes one line down, and after the last
breakpoint `continue` ends it. --delay: every answer takes that long. --crash-once: the first `next` ends the adapter with code 9
(FILE remembers that it did).
"""
import argparse
import json
import os
import sys
import time

serial = 0


def send(kind, **fields):
    global serial
    serial += 1
    body = json.dumps(dict(fields, seq=serial, type=kind)).encode()
    sys.stdout.buffer.write(b"Content-Length: %d\r\n\r\n%s" % (len(body), body))
    sys.stdout.buffer.flush()


def read():
    length = 0
    while True:
        line = sys.stdin.buffer.readline()
        if not line:
            sys.exit(0)
        if line == b"\r\n":
            return json.loads(sys.stdin.buffer.read(length))
        if line.lower().startswith(b"content-length:"):
            length = int(line.split(b":")[1])


def main():
    parser = argparse.ArgumentParser(description="a fake debug adapter")
    parser.add_argument("--delay", type=float, default=0.0)
    parser.add_argument("--crash-once", default="")
    args = parser.parse_args()
    path, breakpoints, line = "", [], 0

    def answer(request, body=None):
        send("response", request_seq=request["seq"], success=True, command=request["command"], body=body or {})

    def stop(reason):
        send("event", event="stopped", body={"reason": reason, "threadId": 1, "allThreadsStopped": True})

    def go_on():
        nonlocal line
        later = [number for number in breakpoints if number > line]
        if later:
            line = later[0]
            stop("breakpoint")
        else:
            send("event", event="terminated", body={})

    while True:
        request = read()
        command, arguments = request["command"], request.get("arguments") or {}
        time.sleep(args.delay)
        if command == "initialize":
            answer(request, {"supportsConfigurationDoneRequest": True})
            send("event", event="initialized", body={})
        elif command == "setBreakpoints":
            path = arguments["source"]["path"]
            breakpoints = sorted(one["line"] for one in arguments["breakpoints"])
            answer(request, {"breakpoints": [{"verified": True, "line": number} for number in breakpoints]})
        elif command in ("configurationDone", "continue"):
            answer(request)
            go_on()
        elif command == "next":
            if args.crash_once and not os.path.exists(args.crash_once):
                open(args.crash_once, "w").close()
                sys.stderr.write("fake_dap: crashed on purpose\n")
                sys.exit(9)
            line += 1
            answer(request)
            stop("step")
        elif command == "stackTrace":
            source = {"path": path}
            frames = [{"id": 1, "name": "inner", "line": line, "column": 1, "source": source},
                      {"id": 2, "name": "outer", "line": 1, "column": 1, "source": source}]
            answer(request, {"stackFrames": frames, "totalFrames": 2})
        elif command == "disconnect":
            answer(request)
            return
        else:
            answer(request)


main()
