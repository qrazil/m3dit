#!/usr/bin/env python3
"""A scripted language server for the golden screens (tests/screen_pty.py, the lsp_* and snippet_expand scenarios).

The protocol subset of plugins/lsp/tests/fake_lsp.py and plugins/lsp/tests/fake_lsp_complete.py, made deterministic for a screen that is compared
cell by cell: no progress, no stderr, no server-initiated requests, and every answer a function of the document text
and the position only. Full-document sync.

  diagnostics      every line with BUG is an error on that word, every line with FIXME a warning on that word
  hover            "greet(name: str, greeting: str) -> str" and a fixed line of documentation
  completion       hello_world (fn() -> str), help (keyword), helper (variable) and a snippet item `snip`
                   (`snip(${1:arg}, ${2:more})$0`); trigger character "."
  signatureHelp    greet(name, greeting), the second parameter active; trigger characters "(" and ","

The golden screens of these scenarios are the "same UX" oracle of the LSP and snippets moves (plan core-1.0, C2 and C15):
change an answer here only together with a re-record listed in tests/golden/allowed_diffs.txt.
"""
import json
import sys

docs = {}


def read():
    length = None
    while True:
        header = sys.stdin.buffer.readline()
        if not header:
            return None
        if header in (b"\r\n", b"\n"):
            break
        name, _, value = header.partition(b":")
        if name.strip().lower() == b"content-length":
            length = int(value)
    if length is None:
        return None
    return json.loads(sys.stdin.buffer.read(length))


def send(obj):
    data = json.dumps(obj, sort_keys=True).encode()
    sys.stdout.buffer.write(b"Content-Length: %d\r\n\r\n" % len(data) + data)
    sys.stdout.buffer.flush()


def reply(message, result):
    send({"jsonrpc": "2.0", "id": message["id"], "result": result})


def publish(uri):
    out = []
    for number, line in enumerate(docs.get(uri, "").split("\n")):
        for word, severity, text in (("BUG", 1, "found BUG on line %d"), ("FIXME", 2, "FIXME left on line %d")):
            column = line.find(word)
            if column >= 0:
                out.append({"range": {"start": {"line": number, "character": column},
                                      "end": {"line": number, "character": column + len(word)}},
                            "severity": severity, "source": "golden", "message": text % (number + 1)})
    send({"jsonrpc": "2.0", "method": "textDocument/publishDiagnostics", "params": {"uri": uri, "diagnostics": out}})


ITEMS = [
    {"label": "hello_world", "kind": 3, "detail": "fn() -> str", "insertText": "hello_world"},
    {"label": "help", "kind": 14, "detail": "keyword", "insertText": "help"},
    {"label": "helper", "kind": 6, "detail": "int", "insertText": "helper"},
    {"label": "snip", "kind": 15, "detail": "snippet", "insertText": "snip(${1:arg}, ${2:more})$0", "insertTextFormat": 2},
]


while True:
    message = read()
    if message is None:
        break
    method = message.get("method")
    params = message.get("params") or {}
    if method == "initialize":
        reply(message, {"capabilities": {"hoverProvider": True, "textDocumentSync": 1,
                                         "completionProvider": {"triggerCharacters": ["."]},
                                         "signatureHelpProvider": {"triggerCharacters": ["(", ","]}}})
    elif method == "textDocument/didOpen":
        document = params["textDocument"]
        docs[document["uri"]] = document["text"]
        publish(document["uri"])
    elif method == "textDocument/didChange":
        docs[params["textDocument"]["uri"]] = params["contentChanges"][-1]["text"]
        publish(params["textDocument"]["uri"])
    elif method == "textDocument/didClose":
        docs.pop(params["textDocument"]["uri"], None)
    elif method == "textDocument/hover":
        reply(message, {"contents": {"kind": "plaintext",
                                     "value": "greet(name: str, greeting: str) -> str\n\nSay hello to someone."}})
    elif method == "textDocument/completion":
        reply(message, {"isIncomplete": False, "items": ITEMS})
    elif method == "completionItem/resolve":
        reply(message, params)
    elif method == "textDocument/signatureHelp":
        reply(message, {"signatures": [{"label": "greet(name, greeting)",
                                        "parameters": [{"label": "name"}, {"label": "greeting"}],
                                        "documentation": "Say hello"}],
                        "activeSignature": 0, "activeParameter": 1})
    elif method == "shutdown":
        reply(message, None)
    elif method == "exit":
        break
    elif "id" in message and method is not None:
        reply(message, None)
