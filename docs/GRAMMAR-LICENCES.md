# Grammar and query licences

Status: **every grammar and query file of the 26 grammars built into m3 0.33.0 is audited** (first audit 2026-12-17, the rest 2026-12-25;
`plugins/treesitter/grammars/`, without the locals queries), and `:TSInstall` fetches groovy at the commit below. Every file is listed
with its source repository, the exact commit and its licence, read from the licence file at that commit (not from memory). A
grammar is vendored only when it is in this table and its licence is MIT, Apache-2.0 or MPL-2.0 (docs/TREE-SITTER.md section 7):
**208 files, 26 MIT, 182 Apache-2.0, none unknown, none refused.** The grammar and the queries of m31 are not in the table: m3's owner
wrote them (MIT, `plugins/treesitter/grammars/m31/LICENSE`; from grove, `tests/data/m31`).

Regenerate and check with `scripts/grammar_licences.py` (TOOLS.md). It reads nvim-treesitter's `parsers.lua` and
`lockfile.json` for each grammar's repository and pinned revision, fetches the licence file at that revision, checks
that the `grammar.json` grove reads exists there, follows every `; inherits:` line of the query files, and exits 1 on
any licence that is not one of the three allowed. With `--check` it also compares each vendored `grammar.json` with the one at the
revision below and reads the licence beside it.

```
python3 scripts/grammar_licences.py --markdown tmp/lic.md               # the per-file table below
python3 scripts/grammar_licences.py --check docs/GRAMMAR-LICENCES.md    # every row of it is in this file
```

## The proposed set

The default core set of the plan (c, lua, json, python, javascript, typescript) plus the languages of the owner's
nvim configuration (`ensure_installed` in `~/.config/nvim/lua/plugins/tree-sitter.lua`: c, java, python, lua, vim,
vimdoc, query, javascript, typescript, json, html, rust, tsx, groovy, cpp), and the owner's list for 1.0 (2026-12-25). At the
revisions of the nvim-treesitter checkout on the owner's machine; vim, vimdoc and query are not vendored, groovy is installed:

| language | grammar repository | commit | licence | external scanner in C |
|---|---|---|---|---|
| c | <https://github.com/tree-sitter/tree-sitter-c> | `2a265d69a4caf57108a73ad2ed1e6922dd2f998c` | MIT | no |
| lua | <https://github.com/MunifTanjim/tree-sitter-lua> | `db16e76558122e834ee214c8dc755b4a3edc82a9` | MIT | yes |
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
| yaml | <https://github.com/tree-sitter-grammars/tree-sitter-yaml> | `1805917414a9a8ba2473717fd69447277a175fae` | MIT | yes |
| toml | <https://github.com/tree-sitter-grammars/tree-sitter-toml> | `64b56832c2cffe41758f28e05c756a3a98d16f41` | MIT | yes |
| markdown | <https://github.com/MDeiml/tree-sitter-markdown> (`tree-sitter-markdown/`) | `413285231ce8fa8b11e7074bbe265b48aa7277f9` | MIT | yes |
| markdown_inline | <https://github.com/MDeiml/tree-sitter-markdown> (`tree-sitter-markdown-inline/`) | `413285231ce8fa8b11e7074bbe265b48aa7277f9` | MIT | yes |
| c_sharp | <https://github.com/tree-sitter/tree-sitter-c-sharp> | `b5eb5742f6a7e9438bee22ce8026d6b927be2cd7` | MIT | yes |
| go | <https://github.com/tree-sitter/tree-sitter-go> | `5e73f476efafe5c768eda19bbe877f188ded6144` | MIT | no |
| sql | <https://github.com/derekstride/tree-sitter-sql> | `b9d109588d5b5ed986c857464830c2f0bef53f18` | MIT | yes |
| bash | <https://github.com/tree-sitter/tree-sitter-bash> | `0c46d792d54c536be5ff7eb18eb95c70fccdb232` | MIT | yes |
| css | <https://github.com/tree-sitter/tree-sitter-css> | `6e327db434fec0ee90f006697782e43ec855adf5` | MIT | yes |
| xml | <https://github.com/tree-sitter-grammars/tree-sitter-xml> (`xml/`) | `0d9a8099c963ed53e183425c1b47fa2622c8eaf7` | MIT | yes |
| ini | <https://github.com/justinmk/tree-sitter-ini> | `32b31863f222bf22eb43b07d4e9be8017e36fb31` | Apache-2.0 | no |
| dockerfile | <https://github.com/camdencheek/tree-sitter-dockerfile> | `971acdd908568b4531b0ba28a445bf0bb720aba5` | MIT | yes |
| make | <https://github.com/alemuller/tree-sitter-make> | `a4b9187417d6be349ee5fd4b6e77b4172c6827dd` | MIT | no |
| diff | <https://github.com/the-mikedavis/tree-sitter-diff> | `e42b8def4f75633568f1aecfe01817bf15164928` | MIT | no |

grove has the external scanners of all but vim in m31, each translated by hand from the `scanner.c` of the revision above; the notice
is in the file.

Queries: nvim-treesitter (<https://github.com/nvim-treesitter/nvim-treesitter>) at
`cf12346a3414fa1b06af75c79faebe7f76df080a`, Apache-2.0; `textobjects.scm` from nvim-treesitter-textobjects
(<https://github.com/nvim-treesitter/nvim-treesitter-textobjects>) at `5ca4aaa6efdcc59be46b95a3e876300cfead05ef` (the
revision grove's tests use), Apache-2.0. Inherited query languages (`ecma`, `jsx`, `html_tags`, and `c` for cpp) are
listed under the language that pulls them in.

Also checked, not grammars: grove (<https://github.com/qrazil/grove>, the commit in `deps`) is MIT; the tree-sitter C runtime (<https://github.com/tree-sitter/tree-sitter>, v0.26.9,
`7f534862c3ec939c3a6ee147f7600ef5c1bf900f`), which only the design-B helper would use (docs/TREE-SITTER.md section 2),
is MIT.

grove's `tests/data/{c,lua,json}/grammar.json` are of older revisions than the ones above; m3 vendors those of this table. The other
grammars are the same files in both.

## What the licences ask when the files are vendored

- **MIT (26 grammars, grove, the tree-sitter runtime):** keep the copyright notice and the licence text with the copy.
  A `grammar.json` is generated from the grammar's `grammar.js` and is under the grammar's licence. An external scanner
  rewritten by hand in m31 from a grammar's `scanner.c` is a derived work and keeps that grammar's notice too.
- **Apache-2.0 (nvim-treesitter and nvim-treesitter-textobjects queries; the vimdoc, query and ini grammars):** ship a copy
  of the licence, keep the notices, and mark every changed file as changed (grove's `tests/data/queries/NOTICE.md` is
  the model: what was removed and why; m3's is `plugins/treesitter/grammars/NOTICE.md`).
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
| yaml | grammar | `src/grammar.json` | https://github.com/tree-sitter-grammars/tree-sitter-yaml | `1805917414a9a8ba2473717fd69447277a175fae` | MIT | licence file LICENSE |
| yaml | query | `queries/yaml/folds.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| yaml | query | `queries/yaml/highlights.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| yaml | query | `queries/yaml/indents.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| yaml | query | `queries/yaml/injections.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| yaml | query | `queries/yaml/locals.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| yaml | query | `queries/yaml/textobjects.scm` | https://github.com/nvim-treesitter/nvim-treesitter-textobjects | `5ca4aaa6efdcc59be46b95a3e876300cfead05ef` | Apache-2.0 |  |
| toml | grammar | `src/grammar.json` | https://github.com/tree-sitter-grammars/tree-sitter-toml | `64b56832c2cffe41758f28e05c756a3a98d16f41` | MIT | licence file LICENSE |
| toml | query | `queries/toml/folds.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| toml | query | `queries/toml/highlights.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| toml | query | `queries/toml/indents.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| toml | query | `queries/toml/injections.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| toml | query | `queries/toml/locals.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| toml | query | `queries/toml/textobjects.scm` | https://github.com/nvim-treesitter/nvim-treesitter-textobjects | `5ca4aaa6efdcc59be46b95a3e876300cfead05ef` | Apache-2.0 |  |
| markdown | grammar | `tree-sitter-markdown/src/grammar.json` | https://github.com/MDeiml/tree-sitter-markdown | `413285231ce8fa8b11e7074bbe265b48aa7277f9` | MIT | licence file LICENSE |
| markdown | query | `queries/markdown/folds.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| markdown | query | `queries/markdown/highlights.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| markdown | query | `queries/markdown/indents.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| markdown | query | `queries/markdown/injections.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| markdown | query | `queries/markdown/textobjects.scm` | https://github.com/nvim-treesitter/nvim-treesitter-textobjects | `5ca4aaa6efdcc59be46b95a3e876300cfead05ef` | Apache-2.0 |  |
| markdown_inline | grammar | `tree-sitter-markdown-inline/src/grammar.json` | https://github.com/MDeiml/tree-sitter-markdown | `413285231ce8fa8b11e7074bbe265b48aa7277f9` | MIT | licence file LICENSE |
| markdown_inline | query | `queries/markdown_inline/highlights.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| markdown_inline | query | `queries/markdown_inline/injections.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| c_sharp | grammar | `src/grammar.json` | https://github.com/tree-sitter/tree-sitter-c-sharp | `b5eb5742f6a7e9438bee22ce8026d6b927be2cd7` | MIT | licence file LICENSE |
| c_sharp | query | `queries/c_sharp/folds.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| c_sharp | query | `queries/c_sharp/highlights.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| c_sharp | query | `queries/c_sharp/injections.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| c_sharp | query | `queries/c_sharp/locals.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| c_sharp | query | `queries/c_sharp/textobjects.scm` | https://github.com/nvim-treesitter/nvim-treesitter-textobjects | `5ca4aaa6efdcc59be46b95a3e876300cfead05ef` | Apache-2.0 |  |
| go | grammar | `src/grammar.json` | https://github.com/tree-sitter/tree-sitter-go | `5e73f476efafe5c768eda19bbe877f188ded6144` | MIT | licence file LICENSE |
| go | query | `queries/go/folds.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| go | query | `queries/go/highlights.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| go | query | `queries/go/indents.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| go | query | `queries/go/injections.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| go | query | `queries/go/locals.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| go | query | `queries/go/textobjects.scm` | https://github.com/nvim-treesitter/nvim-treesitter-textobjects | `5ca4aaa6efdcc59be46b95a3e876300cfead05ef` | Apache-2.0 |  |
| sql | grammar | `src/grammar.json` | https://github.com/derekstride/tree-sitter-sql | `b9d109588d5b5ed986c857464830c2f0bef53f18` | MIT | licence file LICENSE |
| sql | query | `queries/sql/folds.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| sql | query | `queries/sql/highlights.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| sql | query | `queries/sql/indents.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| sql | query | `queries/sql/injections.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| bash | grammar | `src/grammar.json` | https://github.com/tree-sitter/tree-sitter-bash | `0c46d792d54c536be5ff7eb18eb95c70fccdb232` | MIT | licence file LICENSE |
| bash | query | `queries/bash/folds.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| bash | query | `queries/bash/highlights.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| bash | query | `queries/bash/injections.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| bash | query | `queries/bash/locals.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| bash | query | `queries/bash/textobjects.scm` | https://github.com/nvim-treesitter/nvim-treesitter-textobjects | `5ca4aaa6efdcc59be46b95a3e876300cfead05ef` | Apache-2.0 |  |
| css | grammar | `src/grammar.json` | https://github.com/tree-sitter/tree-sitter-css | `6e327db434fec0ee90f006697782e43ec855adf5` | MIT | licence file LICENSE |
| css | query | `queries/css/folds.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| css | query | `queries/css/highlights.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| css | query | `queries/css/indents.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| css | query | `queries/css/injections.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| css | query | `queries/css/textobjects.scm` | https://github.com/nvim-treesitter/nvim-treesitter-textobjects | `5ca4aaa6efdcc59be46b95a3e876300cfead05ef` | Apache-2.0 |  |
| xml | grammar | `xml/src/grammar.json` | https://github.com/tree-sitter-grammars/tree-sitter-xml | `0d9a8099c963ed53e183425c1b47fa2622c8eaf7` | MIT | licence file LICENSE |
| xml | query | `queries/xml/folds.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| xml | query | `queries/xml/highlights.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| xml | query | `queries/xml/indents.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| xml | query | `queries/xml/injections.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| xml | query | `queries/xml/locals.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| ini | grammar | `src/grammar.json` | https://github.com/justinmk/tree-sitter-ini | `32b31863f222bf22eb43b07d4e9be8017e36fb31` | Apache-2.0 | licence file LICENSE |
| ini | query | `queries/ini/folds.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| ini | query | `queries/ini/highlights.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| ini | query | `queries/ini/injections.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| dockerfile | grammar | `src/grammar.json` | https://github.com/camdencheek/tree-sitter-dockerfile | `971acdd908568b4531b0ba28a445bf0bb720aba5` | MIT | licence file LICENSE |
| dockerfile | query | `queries/dockerfile/highlights.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| dockerfile | query | `queries/dockerfile/injections.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| dockerfile | query | `queries/dockerfile/textobjects.scm` | https://github.com/nvim-treesitter/nvim-treesitter-textobjects | `5ca4aaa6efdcc59be46b95a3e876300cfead05ef` | Apache-2.0 |  |
| make | grammar | `src/grammar.json` | https://github.com/alemuller/tree-sitter-make | `a4b9187417d6be349ee5fd4b6e77b4172c6827dd` | MIT | licence file LICENSE |
| make | query | `queries/make/folds.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| make | query | `queries/make/highlights.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| make | query | `queries/make/injections.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| diff | grammar | `src/grammar.json` | https://github.com/the-mikedavis/tree-sitter-diff | `e42b8def4f75633568f1aecfe01817bf15164928` | MIT | licence file LICENSE |
| diff | query | `queries/diff/folds.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| diff | query | `queries/diff/highlights.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
| diff | query | `queries/diff/injections.scm` | https://github.com/nvim-treesitter/nvim-treesitter | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0 |  |
