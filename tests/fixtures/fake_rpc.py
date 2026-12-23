#!/usr/bin/env python3
"""A JSON-RPC server on its standard streams for tests/t_ext_rpc.m31, with the habits of real ones. Offline.

    python3 fake_rpc.py [COUNT_FILE]      a line is added to COUNT_FILE at each start

Requests: echo (answers its parameters), split (the answer byte by byte), burst (two notifications, the answer and a third in one
write), slow (answers after {"ms": N}), noise (200 KB on standard error and a line on standard output before the answer), fail (an
error), crash (exits with 3 without an answer). The notification `ask` makes the server send a request with a string id; the answer it gets
comes back as the notification `got`.
"""
import json
import sys
import time

OUT = sys.stdout.buffer


def framed(message):
    body = json.dumps(dict(message, jsonrpc="2.0"), ensure_ascii=False).encode()
    return b"Content-Length: %d\r\nContent-Type: application/vscode-jsonrpc; charset=utf-8\r\n\r\n%s" % (len(body), body)


def send(*messages):
    OUT.write(b"".join(framed(one) for one in messages))
    OUT.flush()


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
    if len(sys.argv) > 1:
        with open(sys.argv[1], "a") as handle:
            handle.write("start\n")
    while True:
        message = read()
        method, params, number = message.get("method"), message.get("params"), message.get("id")
        answer = {"id": number, "result": params}
        if method is None:
            send({"method": "got", "params": message})
        elif method == "ask":
            send({"id": "from-server", "method": "workspace/question", "params": {"n": 7}})
        elif method == "split":
            for byte in framed(answer):
                OUT.write(bytes([byte]))
                OUT.flush()
        elif method == "burst":
            send({"method": "note", "params": 1}, {"method": "note", "params": 2}, answer, {"method": "note", "params": 3})
        elif method == "slow":
            time.sleep(params["ms"] / 1000)
            send(answer)
        elif method == "noise":
            sys.stderr.write("x" * 200000 + "the end\n")
            sys.stderr.flush()
            OUT.write(b"starting up\n")
            send(answer)
        elif method == "fail":
            send({"id": number, "error": {"code": -32000, "message": "no luck"}})
        elif method == "crash":
            sys.exit(3)
        elif number is not None:
            send(answer)


main()
