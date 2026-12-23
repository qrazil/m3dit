#!/usr/bin/env python3
"""The relay of the mock_collab fixture plugin: every line one client sends goes to all the others, in one order.

    python3 fake_relay.py serve SOCKET      listen on a unix socket until killed; a late client gets what it missed
    python3 fake_relay.py client SOCKET     standard input and output (a pty of m3) to and from the relay; prints READY
                                            when the pty is raw, so nothing typed before that is echoed back

Offline: a unix socket in the test's own directory.
"""
import os
import select
import socket
import sys
import termios
import tty


def serve(path):
    listener = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    listener.bind(path)
    listener.listen(8)
    log = b""
    clients = {}
    while True:
        ready, _, _ = select.select([listener] + list(clients), [], [])
        for one in ready:
            if one is listener:
                fresh, _ = listener.accept()
                fresh.sendall(log)
                clients[fresh] = b""
                continue
            try:
                data = one.recv(65536)
            except OSError:
                data = b""
            if not data:
                del clients[one]
                one.close()
                continue
            whole, _, clients[one] = (clients[one] + data).rpartition(b"\n")
            if not whole:
                continue
            log += whole + b"\n"
            for other in list(clients):
                if other is not one:
                    try:
                        other.sendall(whole + b"\n")
                    except OSError:
                        del clients[other]


def client(path):
    relay = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    relay.connect(path)
    if os.isatty(0):
        tty.setraw(0, termios.TCSANOW)
    os.write(1, b"READY\n")
    while True:
        ready, _, _ = select.select([0, relay], [], [])
        if 0 in ready:
            try:
                data = os.read(0, 65536)
            except OSError:
                data = b""
            if not data:
                return
            relay.sendall(data)
        if relay in ready:
            data = relay.recv(65536)
            if not data:
                return
            while data:
                data = data[os.write(1, data):]


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("serve", "client"):
        sys.exit(__doc__)
    (serve if sys.argv[1] == "serve" else client)(sys.argv[2])
