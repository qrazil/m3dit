# Where these files come from

Unchanged copies. The licences were read at these commits (docs/GRAMMAR-LICENCES.md). `scripts/gen_treesitter.py` packs them, and
tables made from the grammars by grove, into `plugins/treesitter/MEDX_treesitter_data.m31`, which is compiled into m3.

| files | source | commit | licence |
|---|---|---|---|
| `c/grammar.json` | <https://github.com/tree-sitter/tree-sitter-c> `src/grammar.json` | `2a265d69a4caf57108a73ad2ed1e6922dd2f998c` | MIT, `c/LICENSE` |
| `lua/grammar.json` | <https://github.com/MunifTanjim/tree-sitter-lua> `src/grammar.json` | `db16e76558122e834ee214c8dc755b4a3edc82a9` | MIT, `lua/LICENSE` |
| `json/grammar.json` | <https://github.com/tree-sitter/tree-sitter-json> `src/grammar.json` | `46aa487b3ade14b7b05ef92507fdaa3915a662a3` | MIT, `json/LICENSE` |
| `*/highlights.scm`, `*/folds.scm`, `*/indents.scm` | <https://github.com/nvim-treesitter/nvim-treesitter> `queries/` | `cf12346a3414fa1b06af75c79faebe7f76df080a` | Apache-2.0, `LICENSE-queries` |
| `*/textobjects.scm` | <https://github.com/nvim-treesitter/nvim-treesitter-textobjects> `queries/` | `5ca4aaa6efdcc59be46b95a3e876300cfead05ef` | Apache-2.0, `LICENSE-queries` |
