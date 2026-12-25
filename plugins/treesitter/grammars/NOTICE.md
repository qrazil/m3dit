# Where these files come from

The licences were read at these commits (docs/GRAMMAR-LICENCES.md); the licence of each grammar is in its folder. `scripts/gen_treesitter.py`
packs the files, and tables made from the grammars by grove, into `plugins/treesitter/data/`, which is compiled into m3. The
`grammar.json` files are unchanged.

| grammar | source | commit | licence |
|---|---|---|---|
| `c` | <https://github.com/tree-sitter/tree-sitter-c> `src/grammar.json` | `2a265d69a4caf57108a73ad2ed1e6922dd2f998c` | MIT |
| `lua` | <https://github.com/MunifTanjim/tree-sitter-lua> `src/grammar.json` | `db16e76558122e834ee214c8dc755b4a3edc82a9` | MIT |
| `json` | <https://github.com/tree-sitter/tree-sitter-json> `src/grammar.json` | `46aa487b3ade14b7b05ef92507fdaa3915a662a3` | MIT |
| `python` | <https://github.com/tree-sitter/tree-sitter-python> `src/grammar.json` | `710796b8b877a970297106e5bbc8e2afa47f86ec` | MIT |
| `javascript` | <https://github.com/tree-sitter/tree-sitter-javascript> `src/grammar.json` | `6fbef40512dcd9f0a61ce03a4c9ae7597b36ab5c` | MIT |
| `typescript` | <https://github.com/tree-sitter/tree-sitter-typescript> `typescript/src/grammar.json` | `75b3874edb2dc714fb1fd77a32013d0f8699989f` | MIT |
| `tsx` | <https://github.com/tree-sitter/tree-sitter-typescript> `tsx/src/grammar.json` | `75b3874edb2dc714fb1fd77a32013d0f8699989f` | MIT |
| `java` | <https://github.com/tree-sitter/tree-sitter-java> `src/grammar.json` | `a7db5227ec40fcfe94489559d8c9bc7c8181e25a` | MIT |
| `go` | <https://github.com/tree-sitter/tree-sitter-go> `src/grammar.json` | `5e73f476efafe5c768eda19bbe877f188ded6144` | MIT |
| `cpp` | <https://github.com/tree-sitter/tree-sitter-cpp> `src/grammar.json` | `e5cea0ec884c5c3d2d1e41a741a66ce13da4d945` | MIT |
| `c_sharp` | <https://github.com/tree-sitter/tree-sitter-c-sharp> `src/grammar.json` | `b5eb5742f6a7e9438bee22ce8026d6b927be2cd7` | MIT |
| `rust` | <https://github.com/tree-sitter/tree-sitter-rust> `src/grammar.json` | `e86119bdb4968b9799f6a014ca2401c178d54b5f` | MIT |
| `bash` | <https://github.com/tree-sitter/tree-sitter-bash> `src/grammar.json` | `0c46d792d54c536be5ff7eb18eb95c70fccdb232` | MIT |
| `sql` | <https://github.com/derekstride/tree-sitter-sql> `src/grammar.json` | `b9d109588d5b5ed986c857464830c2f0bef53f18` | MIT |
| `yaml` | <https://github.com/tree-sitter-grammars/tree-sitter-yaml> `src/grammar.json` | `1805917414a9a8ba2473717fd69447277a175fae` | MIT |
| `toml` | <https://github.com/tree-sitter-grammars/tree-sitter-toml> `src/grammar.json` | `64b56832c2cffe41758f28e05c756a3a98d16f41` | MIT |
| `markdown` | <https://github.com/MDeiml/tree-sitter-markdown> `tree-sitter-markdown/src/grammar.json` | `413285231ce8fa8b11e7074bbe265b48aa7277f9` | MIT |
| `markdown_inline` | <https://github.com/MDeiml/tree-sitter-markdown> `tree-sitter-markdown-inline/src/grammar.json` | `413285231ce8fa8b11e7074bbe265b48aa7277f9` | MIT |
| `html` | <https://github.com/tree-sitter/tree-sitter-html> `src/grammar.json` | `cbb91a0ff3621245e890d1c50cc811bffb77a26b` | MIT |
| `css` | <https://github.com/tree-sitter/tree-sitter-css> `src/grammar.json` | `6e327db434fec0ee90f006697782e43ec855adf5` | MIT |
| `xml` | <https://github.com/tree-sitter-grammars/tree-sitter-xml> `xml/src/grammar.json` | `0d9a8099c963ed53e183425c1b47fa2622c8eaf7` | MIT |
| `ini` | <https://github.com/justinmk/tree-sitter-ini> `src/grammar.json` | `32b31863f222bf22eb43b07d4e9be8017e36fb31` | Apache-2.0 |
| `dockerfile` | <https://github.com/camdencheek/tree-sitter-dockerfile> `src/grammar.json` | `971acdd908568b4531b0ba28a445bf0bb720aba5` | MIT |
| `make` | <https://github.com/alemuller/tree-sitter-make> `src/grammar.json` | `a4b9187417d6be349ee5fd4b6e77b4172c6827dd` | MIT |
| `diff` | <https://github.com/the-mikedavis/tree-sitter-diff> `src/grammar.json` | `e42b8def4f75633568f1aecfe01817bf15164928` | MIT |
| `m31` | m3's owner, with its queries; from <https://github.com/qrazil/grove> `tests/data/m31` | the grove pin in `deps` | MIT |

The query files, except those of m31, are Apache-2.0 (`LICENSE-queries`):

| files | source | commit |
|---|---|---|
| `highlights.scm`, `folds.scm`, `indents.scm`, `injections.scm` | <https://github.com/nvim-treesitter/nvim-treesitter> `queries/` | `cf12346a3414fa1b06af75c79faebe7f76df080a` |
| `textobjects.scm` | <https://github.com/nvim-treesitter/nvim-treesitter-textobjects> `queries/` | `5ca4aaa6efdcc59be46b95a3e876300cfead05ef` |

## Changes

* `make/highlights.scm`: one pattern is added at the end, for the `)` of `$(shell ...)`; the reason is there.
* A file whose original says `; inherits: NAME` has the inherited files in front of its own text, in place of that line:
  html (`html_tags`), javascript, typescript and tsx (`ecma`, `jsx`), and cpp (`c`). Comments in them say where a part is from, except
  in cpp, where the whole C file comes first. The patterns are not changed.
* All others are unchanged.
