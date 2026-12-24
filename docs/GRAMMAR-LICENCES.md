# Grammar and query licences

Status: **audit done 2026-12-17 (milestone M5); c, lua and json are vendored** (`plugins/treesitter/grammars/`, 1.0.0-rc1, without the
injections and locals queries), and `:TSInstall` fetches groovy and java at the commits below. Every grammar and query file proposed for
m3's tree-sitter support is listed below with its source repository, the exact commit and its licence, read from the
licence file at that commit (not from memory). Vendoring, and tagging and pinning grove, may start only when this table
is complete and every licence is MIT, Apache-2.0 or MPL-2.0 (docs/TREE-SITTER.md section 7). It is: **133 files, 13 MIT,
120 Apache-2.0, none unknown, none refused.**

Regenerate and check with `scripts/grammar_licences.py` (TOOLS.md). It reads nvim-treesitter's `parsers.lua` and
`lockfile.json` for each grammar's repository and pinned revision, fetches the licence file at that revision, checks
that the `grammar.json` grove reads exists there, follows every `; inherits:` line of the query files, and exits 1 on
any licence that is not one of the three allowed.

```
python3 scripts/grammar_licences.py --markdown tmp/lic.md               # the per-file table below
python3 scripts/grammar_licences.py --check docs/GRAMMAR-LICENCES.md    # every row of it is in this file
```

## The proposed set

The default core set of the plan (c, lua, json, python, javascript, typescript) plus the languages of the owner's
nvim configuration (`ensure_installed` in `~/.config/nvim/lua/plugins/tree-sitter.lua`: c, java, python, lua, vim,
vimdoc, query, javascript, typescript, json, html, rust, tsx, groovy, cpp). Fifteen grammars, at the revisions of the
nvim-treesitter checkout on the owner's machine:

| language | grammar repository | commit | licence | external scanner in C |
|---|---|---|---|---|
| c | <https://github.com/tree-sitter/tree-sitter-c> | `2a265d69a4caf57108a73ad2ed1e6922dd2f998c` | MIT | no |
| lua | <https://github.com/MunifTanjim/tree-sitter-lua> | `db16e76558122e834ee214c8dc755b4a3edc82a9` | MIT | yes (grove has it in m31) |
| json | <https://github.com/tree-sitter/tree-sitter-json> | `46aa487b3ade14b7b05ef92507fdaa3915a662a3` | MIT | no |
| python | <https://github.com/tree-sitter/tree-sitter-python> | `710796b8b877a970297106e5bbc8e2afa47f86ec` | MIT | yes |
| javascript | <https://github.com/tree-sitter/tree-sitter-javascript> | `6fbef40512dcd9f0a61ce03a4c9ae7597b36ab5c` | MIT | yes |
| typescript, tsx | <https://github.com/tree-sitter/tree-sitter-typescript> (`typescript/`, `tsx/`) | `75b3874edb2dc714fb1fd77a32013d0f8699989f` | MIT | yes |
| cpp | <https://github.com/tree-sitter/tree-sitter-cpp> | `e5cea0ec884c5c3d2d1e41a741a66ce13da4d945` | MIT | yes |
| java | <https://github.com/tree-sitter/tree-sitter-java> | `a7db5227ec40fcfe94489559d8c9bc7c8181e25a` | MIT | no |
| rust | <https://github.com/tree-sitter/tree-sitter-rust> | `e86119bdb4968b9799f6a014ca2401c178d54b5f` | MIT | yes |
| html | <https://github.com/tree-sitter/tree-sitter-html> | `cbb91a0ff3621245e890d1c50cc811bffb77a26b` | MIT | yes |
| vim | <https://github.com/neovim/tree-sitter-vim> | `11b688a1f0e97c0c4e3dbabf4a38016335f4d237` | MIT | yes |
| vimdoc | <https://github.com/neovim/tree-sitter-vimdoc> | `2694c3d27e2ca98a0ccde72f33887394300d524e` | Apache-2.0 | no |
| query | <https://github.com/nvim-treesitter/tree-sitter-query> | `930202c2a80965a7a9ca018b5b2a08b25dfa7f12` | Apache-2.0 | no |
| groovy | <https://github.com/murtaza64/tree-sitter-groovy> | `86911590a8e46d71301c66468e5620d9faa5b6af` | MIT | no |

Queries: nvim-treesitter (<https://github.com/nvim-treesitter/nvim-treesitter>) at
`cf12346a3414fa1b06af75c79faebe7f76df080a`, Apache-2.0; `textobjects.scm` from nvim-treesitter-textobjects
(<https://github.com/nvim-treesitter/nvim-treesitter-textobjects>) at `5ca4aaa6efdcc59be46b95a3e876300cfead05ef` (the
revision grove's tests use), Apache-2.0. Inherited query languages (`ecma`, `jsx`, `html_tags`, and `c` for cpp) are
listed under the language that pulls them in.

Also checked, not grammars: grove (<https://github.com/qrazil/grove>, `2a21650396da876d04ba74ea0ababbb1035b6257`, v0.8.0
plus its licence file) is MIT; the tree-sitter C runtime (<https://github.com/tree-sitter/tree-sitter>, v0.26.9,
`7f534862c3ec939c3a6ee147f7600ef5c1bf900f`), which only the design-B helper would use (docs/TREE-SITTER.md section 2),
is MIT.

Note on grove's own test data: grove's `tests/data/{c,lua,json}/grammar.json` are not the revisions above (C is an
older, smaller grammar: 156 734 bytes against 237 457). What m3 vendors is the pinned revision of this table; the spike
measured both (docs/TREE-SITTER.md section 8).

## What the licences ask when the files are vendored

- **MIT (13 grammars, grove, the tree-sitter runtime):** keep the copyright notice and the licence text with the copy.
  A `grammar.json` is generated from the grammar's `grammar.js` and is under the grammar's licence. An external scanner
  rewritten by hand in m31 from a grammar's `scanner.c` is a derived work and keeps that grammar's notice too.
- **Apache-2.0 (nvim-treesitter and nvim-treesitter-textobjects queries; the vimdoc and query grammars):** ship a copy
  of the licence, keep the notices, and mark every changed file as changed (grove's `tests/data/queries/NOTICE.md` is
  the model: what was removed and why).
- **MPL-2.0:** none in this set. Helix query files would be MPL-2.0 (file-level copyleft: a vendored file stays MPL-2.0
  with its notice and its source stays available); none is proposed.

When the files are vendored, THIRD_PARTY_NOTICES.md gets a section naming each repository, its copyright line and its
licence, and the licence texts travel with the vendored directory.

## Every file

One row per file to vendor: the grammar's `grammar.json` (what grove reads; the design-B helper would vendor
`src/parser.c` and `src/scanner.c` from the same commit under the same licence), then the query files. Generated by
`scripts/grammar_licences.py --markdown`.

| language | kind | file | source | commit | licence | note |
|---|---|---|---|---|---|---|
| c | grammar | `src/grammar.json` | https://github.com/tree-sitter/tree-sitter-c | `2a265d69a4caf57108a73ad2ed1e6922dd2f998c` | MIT | licence file LICENSE |
| c | query | `queries/c/folds.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| c | query | `queries/c/highlights.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| c | query | `queries/c/indents.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| c | query | `queries/c/injections.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| c | query | `queries/c/locals.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| c | query | `queries/c/textobjects.scm` | https://github.com/nvim-treesitter/nvim-treesitter-textobjects | `5ca4aaa6efdcc59be46b95a3e876300cfead05ef` | Apache-2.0 |  |
| lua | grammar | `src/grammar.json` | https://github.com/MunifTanjim/tree-sitter-lua | `db16e76558122e834ee214c8dc755b4a3edc82a9` | MIT | licence file LICENSE.md |
| lua | query | `queries/lua/folds.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| lua | query | `queries/lua/highlights.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| lua | query | `queries/lua/indents.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| lua | query | `queries/lua/injections.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| lua | query | `queries/lua/locals.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| lua | query | `queries/lua/textobjects.scm` | https://github.com/nvim-treesitter/nvim-treesitter-textobjects | `5ca4aaa6efdcc59be46b95a3e876300cfead05ef` | Apache-2.0 |  |
| json | grammar | `src/grammar.json` | https://github.com/tree-sitter/tree-sitter-json | `46aa487b3ade14b7b05ef92507fdaa3915a662a3` | MIT | licence file LICENSE |
| json | query | `queries/json/folds.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| json | query | `queries/json/highlights.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| json | query | `queries/json/indents.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| json | query | `queries/json/locals.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| python | grammar | `src/grammar.json` | https://github.com/tree-sitter/tree-sitter-python | `710796b8b877a970297106e5bbc8e2afa47f86ec` | MIT | licence file LICENSE |
| python | query | `queries/python/folds.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| python | query | `queries/python/highlights.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| python | query | `queries/python/indents.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| python | query | `queries/python/injections.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| python | query | `queries/python/locals.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| python | query | `queries/python/textobjects.scm` | https://github.com/nvim-treesitter/nvim-treesitter-textobjects | `5ca4aaa6efdcc59be46b95a3e876300cfead05ef` | Apache-2.0 |  |
| javascript | grammar | `src/grammar.json` | https://github.com/tree-sitter/tree-sitter-javascript | `6fbef40512dcd9f0a61ce03a4c9ae7597b36ab5c` | MIT | licence file LICENSE |
| javascript | query | `queries/javascript/folds.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| javascript | query | `queries/ecma/folds.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 | inherited from ecma |
| javascript | query | `queries/ecma/highlights.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 | inherited from ecma |
| javascript | query | `queries/ecma/indents.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 | inherited from ecma |
| javascript | query | `queries/ecma/injections.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 | inherited from ecma |
| javascript | query | `queries/ecma/locals.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 | inherited from ecma |
| javascript | query | `queries/jsx/folds.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 | inherited from jsx |
| javascript | query | `queries/jsx/highlights.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 | inherited from jsx |
| javascript | query | `queries/jsx/indents.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 | inherited from jsx |
| javascript | query | `queries/jsx/injections.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 | inherited from jsx |
| javascript | query | `queries/javascript/highlights.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| javascript | query | `queries/javascript/indents.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| javascript | query | `queries/javascript/injections.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| javascript | query | `queries/javascript/locals.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| javascript | query | `queries/javascript/textobjects.scm` | https://github.com/nvim-treesitter/nvim-treesitter-textobjects | `5ca4aaa6efdcc59be46b95a3e876300cfead05ef` | Apache-2.0 |  |
| typescript | grammar | `typescript/src/grammar.json` | https://github.com/tree-sitter/tree-sitter-typescript | `75b3874edb2dc714fb1fd77a32013d0f8699989f` | MIT | licence file LICENSE |
| typescript | query | `queries/typescript/folds.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| typescript | query | `queries/ecma/folds.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 | inherited from ecma |
| typescript | query | `queries/ecma/highlights.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 | inherited from ecma |
| typescript | query | `queries/ecma/indents.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 | inherited from ecma |
| typescript | query | `queries/ecma/injections.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 | inherited from ecma |
| typescript | query | `queries/ecma/locals.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 | inherited from ecma |
| typescript | query | `queries/typescript/highlights.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| typescript | query | `queries/typescript/indents.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| typescript | query | `queries/typescript/injections.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| typescript | query | `queries/typescript/locals.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| typescript | query | `queries/typescript/textobjects.scm` | https://github.com/nvim-treesitter/nvim-treesitter-textobjects | `5ca4aaa6efdcc59be46b95a3e876300cfead05ef` | Apache-2.0 |  |
| tsx | grammar | `tsx/src/grammar.json` | https://github.com/tree-sitter/tree-sitter-typescript | `75b3874edb2dc714fb1fd77a32013d0f8699989f` | MIT | licence file LICENSE |
| tsx | query | `queries/tsx/folds.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| tsx | query | `queries/typescript/folds.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 | inherited from typescript |
| tsx | query | `queries/ecma/folds.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 | inherited from ecma |
| tsx | query | `queries/ecma/highlights.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 | inherited from ecma |
| tsx | query | `queries/ecma/indents.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 | inherited from ecma |
| tsx | query | `queries/ecma/injections.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 | inherited from ecma |
| tsx | query | `queries/ecma/locals.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 | inherited from ecma |
| tsx | query | `queries/typescript/highlights.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 | inherited from typescript |
| tsx | query | `queries/typescript/indents.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 | inherited from typescript |
| tsx | query | `queries/typescript/injections.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 | inherited from typescript |
| tsx | query | `queries/typescript/locals.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 | inherited from typescript |
| tsx | query | `queries/jsx/folds.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 | inherited from jsx |
| tsx | query | `queries/jsx/highlights.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 | inherited from jsx |
| tsx | query | `queries/jsx/indents.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 | inherited from jsx |
| tsx | query | `queries/jsx/injections.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 | inherited from jsx |
| tsx | query | `queries/tsx/highlights.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| tsx | query | `queries/tsx/indents.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| tsx | query | `queries/tsx/injections.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| tsx | query | `queries/tsx/locals.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| tsx | query | `queries/tsx/textobjects.scm` | https://github.com/nvim-treesitter/nvim-treesitter-textobjects | `5ca4aaa6efdcc59be46b95a3e876300cfead05ef` | Apache-2.0 |  |
| cpp | grammar | `src/grammar.json` | https://github.com/tree-sitter/tree-sitter-cpp | `e5cea0ec884c5c3d2d1e41a741a66ce13da4d945` | MIT | licence file LICENSE |
| cpp | query | `queries/cpp/folds.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| cpp | query | `queries/c/folds.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 | inherited from c |
| cpp | query | `queries/c/highlights.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 | inherited from c |
| cpp | query | `queries/c/indents.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 | inherited from c |
| cpp | query | `queries/c/injections.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 | inherited from c |
| cpp | query | `queries/c/locals.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 | inherited from c |
| cpp | query | `queries/cpp/highlights.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| cpp | query | `queries/cpp/indents.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| cpp | query | `queries/cpp/injections.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| cpp | query | `queries/cpp/locals.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| cpp | query | `queries/cpp/textobjects.scm` | https://github.com/nvim-treesitter/nvim-treesitter-textobjects | `5ca4aaa6efdcc59be46b95a3e876300cfead05ef` | Apache-2.0 |  |
| java | grammar | `src/grammar.json` | https://github.com/tree-sitter/tree-sitter-java | `a7db5227ec40fcfe94489559d8c9bc7c8181e25a` | MIT | licence file LICENSE |
| java | query | `queries/java/folds.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| java | query | `queries/java/highlights.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| java | query | `queries/java/indents.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| java | query | `queries/java/injections.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| java | query | `queries/java/locals.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| java | query | `queries/java/textobjects.scm` | https://github.com/nvim-treesitter/nvim-treesitter-textobjects | `5ca4aaa6efdcc59be46b95a3e876300cfead05ef` | Apache-2.0 |  |
| rust | grammar | `src/grammar.json` | https://github.com/tree-sitter/tree-sitter-rust | `e86119bdb4968b9799f6a014ca2401c178d54b5f` | MIT | licence file LICENSE |
| rust | query | `queries/rust/folds.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| rust | query | `queries/rust/highlights.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| rust | query | `queries/rust/indents.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| rust | query | `queries/rust/injections.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| rust | query | `queries/rust/locals.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| rust | query | `queries/rust/textobjects.scm` | https://github.com/nvim-treesitter/nvim-treesitter-textobjects | `5ca4aaa6efdcc59be46b95a3e876300cfead05ef` | Apache-2.0 |  |
| html | grammar | `src/grammar.json` | https://github.com/tree-sitter/tree-sitter-html | `cbb91a0ff3621245e890d1c50cc811bffb77a26b` | MIT | licence file LICENSE |
| html | query | `queries/html/folds.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| html | query | `queries/html/highlights.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| html | query | `queries/html_tags/highlights.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 | inherited from html_tags |
| html | query | `queries/html_tags/indents.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 | inherited from html_tags |
| html | query | `queries/html_tags/injections.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 | inherited from html_tags |
| html | query | `queries/html/indents.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| html | query | `queries/html/injections.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| html | query | `queries/html/locals.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| html | query | `queries/html/textobjects.scm` | https://github.com/nvim-treesitter/nvim-treesitter-textobjects | `5ca4aaa6efdcc59be46b95a3e876300cfead05ef` | Apache-2.0 |  |
| vim | grammar | `src/grammar.json` | https://github.com/neovim/tree-sitter-vim | `11b688a1f0e97c0c4e3dbabf4a38016335f4d237` | MIT | licence file LICENSE |
| vim | query | `queries/vim/folds.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| vim | query | `queries/vim/highlights.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| vim | query | `queries/vim/injections.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| vim | query | `queries/vim/locals.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| vim | query | `queries/vim/textobjects.scm` | https://github.com/nvim-treesitter/nvim-treesitter-textobjects | `5ca4aaa6efdcc59be46b95a3e876300cfead05ef` | Apache-2.0 |  |
| vimdoc | grammar | `src/grammar.json` | https://github.com/neovim/tree-sitter-vimdoc | `2694c3d27e2ca98a0ccde72f33887394300d524e` | Apache-2.0 | licence file LICENSE |
| vimdoc | query | `queries/vimdoc/highlights.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| vimdoc | query | `queries/vimdoc/injections.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| query | grammar | `src/grammar.json` | https://github.com/nvim-treesitter/tree-sitter-query | `930202c2a80965a7a9ca018b5b2a08b25dfa7f12` | Apache-2.0 | licence file LICENSE |
| query | query | `queries/query/folds.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| query | query | `queries/query/highlights.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| query | query | `queries/query/indents.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| query | query | `queries/query/injections.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| query | query | `queries/query/locals.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| query | query | `queries/query/textobjects.scm` | https://github.com/nvim-treesitter/nvim-treesitter-textobjects | `5ca4aaa6efdcc59be46b95a3e876300cfead05ef` | Apache-2.0 |  |
| groovy | grammar | `src/grammar.json` | https://github.com/murtaza64/tree-sitter-groovy | `86911590a8e46d71301c66468e5620d9faa5b6af` | MIT | licence file LICENSE |
| groovy | query | `queries/groovy/folds.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| groovy | query | `queries/groovy/highlights.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| groovy | query | `queries/groovy/indents.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| groovy | query | `queries/groovy/injections.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| groovy | query | `queries/groovy/locals.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
