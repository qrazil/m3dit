#!/usr/bin/env python3
"""A language model in small, for the mock_ai fixture plugin: tokens at a steady rate on standard output.

    python3 fake_stream.py [--tokens 2000] [--rate 50] [--seed 1]

A token is a lowercase word of 2 to 7 letters and a space; about every twelfth ends its line instead. The words are the same for
one seed, so a test knows the text. The last line is a line of its own with the byte EOT (4). Offline: it reads nothing.
"""
import argparse
import random
import sys
import time


def tokens(count, seed=1):
    pick = random.Random(seed)
    made = []
    for _ in range(count):
        word = "".join(pick.choice("abcdefghijklmnoprstuvwy") for _ in range(pick.randint(2, 7)))
        made.append(word + ("\n" if pick.random() < 1 / 12 else " "))
    return made


def main():
    parser = argparse.ArgumentParser(description="tokens at a steady rate")
    parser.add_argument("--tokens", type=int, default=2000)
    parser.add_argument("--rate", type=float, default=50.0)
    parser.add_argument("--seed", type=int, default=1)
    args = parser.parse_args()
    began = time.monotonic()
    for index, token in enumerate(tokens(args.tokens, args.seed)):
        late = began + index / args.rate - time.monotonic()
        if late > 0:
            time.sleep(late)
        sys.stdout.write(token)
        sys.stdout.flush()
    sys.stdout.write("\n\x04\n")
    sys.stdout.flush()


if __name__ == "__main__":
    try:
        main()
    except (BrokenPipeError, OSError, KeyboardInterrupt):
        sys.exit(0)
