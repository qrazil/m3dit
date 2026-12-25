# Third-party notices

The files in `plugins/themes/toml/` (and their embedded copy in `plugins/themes/MEDX_themes_data.m31`)
are, apart from `default-light`, `term16-dark` and `term16-light`
(written for m3), ports of colour schemes taken unchanged from the Helix
editor's `runtime/themes` (version 25.01), <https://github.com/helix-editor/helix>,
which is distributed under the Mozilla Public License 2.0. The source of
those files is available at that address; the files here keep their original
author comments.

| Theme | Colour scheme by | Upstream licence |
|---|---|---|
| tokyonight | folke, <https://github.com/folke/tokyonight.nvim> | Apache-2.0 |
| nightfox | EdenEast, <https://github.com/EdenEast/nightfox.nvim> | MIT |
| gruvbox, gruvbox-material, gruvbox-material-soft | morhetz (gruvbox), sainnhe (gruvbox-material); Helix ports as published in <https://github.com/CptPotato/helix-themes> (MIT) | MIT |
| catppuccin-mocha | Catppuccin, <https://github.com/catppuccin/catppuccin> | MIT |
| onedark | joshdick, <https://github.com/joshdick/onedark.vim> | MIT |
| nord | Arctic Ice Studio, <https://github.com/nordtheme/nord> | MIT |
| dracula | Dracula Theme, <https://github.com/dracula/dracula-theme> | MIT |
| github-light | GitHub Primer palette, <https://github.com/primer/primitives> | MIT |

Licence names above are the ones the upstream projects publish; they were
not re-audited file by file. If you redistribute m3 in a context that needs
the full licence texts, add them from the upstream repositories.

## Tree-sitter grammars and queries

`plugins/treesitter/grammars/` (and its packed copy in `plugins/treesitter/data/`, with parse tables derived from the grammars) holds files of
these projects. The commits, and which query files are changed, are in `plugins/treesitter/grammars/NOTICE.md`; the licence texts are beside the files.

| Files | Project | Licence |
|---|---|---|
| `c/grammar.json` | tree-sitter-c, <https://github.com/tree-sitter/tree-sitter-c> | MIT |
| `lua/grammar.json` | tree-sitter-lua, <https://github.com/MunifTanjim/tree-sitter-lua> | MIT |
| `json/grammar.json` | tree-sitter-json, <https://github.com/tree-sitter/tree-sitter-json> | MIT |
| `python/grammar.json` | tree-sitter-python, <https://github.com/tree-sitter/tree-sitter-python> | MIT |
| `javascript/grammar.json` | tree-sitter-javascript, <https://github.com/tree-sitter/tree-sitter-javascript> | MIT |
| `typescript/grammar.json`, `tsx/grammar.json` | tree-sitter-typescript, <https://github.com/tree-sitter/tree-sitter-typescript> | MIT |
| `java/grammar.json` | tree-sitter-java, <https://github.com/tree-sitter/tree-sitter-java> | MIT |
| `go/grammar.json` | tree-sitter-go, <https://github.com/tree-sitter/tree-sitter-go> | MIT |
| `cpp/grammar.json` | tree-sitter-cpp, <https://github.com/tree-sitter/tree-sitter-cpp> | MIT |
| `c_sharp/grammar.json` | tree-sitter-c-sharp, <https://github.com/tree-sitter/tree-sitter-c-sharp> | MIT |
| `rust/grammar.json` | tree-sitter-rust, <https://github.com/tree-sitter/tree-sitter-rust> | MIT |
| `bash/grammar.json` | tree-sitter-bash, <https://github.com/tree-sitter/tree-sitter-bash> | MIT |
| `sql/grammar.json` | tree-sitter-sql, <https://github.com/derekstride/tree-sitter-sql> | MIT |
| `yaml/grammar.json` | tree-sitter-yaml, <https://github.com/tree-sitter-grammars/tree-sitter-yaml> | MIT |
| `toml/grammar.json` | tree-sitter-toml, <https://github.com/tree-sitter-grammars/tree-sitter-toml> | MIT |
| `markdown/grammar.json`, `markdown_inline/grammar.json` | tree-sitter-markdown, <https://github.com/MDeiml/tree-sitter-markdown> | MIT |
| `html/grammar.json` | tree-sitter-html, <https://github.com/tree-sitter/tree-sitter-html> | MIT |
| `css/grammar.json` | tree-sitter-css, <https://github.com/tree-sitter/tree-sitter-css> | MIT |
| `xml/grammar.json` | tree-sitter-xml, <https://github.com/tree-sitter-grammars/tree-sitter-xml> | MIT |
| `ini/grammar.json` | tree-sitter-ini, <https://github.com/justinmk/tree-sitter-ini> | Apache-2.0 |
| `dockerfile/grammar.json` | tree-sitter-dockerfile, <https://github.com/camdencheek/tree-sitter-dockerfile> | MIT |
| `make/grammar.json` | tree-sitter-make, <https://github.com/alemuller/tree-sitter-make> | MIT |
| `diff/grammar.json` | tree-sitter-diff, <https://github.com/the-mikedavis/tree-sitter-diff> | MIT |
| `highlights.scm`, `folds.scm`, `indents.scm`, `injections.scm` | nvim-treesitter, <https://github.com/nvim-treesitter/nvim-treesitter> | Apache-2.0 |
| `textobjects.scm` | nvim-treesitter-textobjects, <https://github.com/nvim-treesitter/nvim-treesitter-textobjects> | Apache-2.0 |

The grammar and queries of m31 (`m31/`) are of m3's own author, MIT.

The parser is grove, <https://github.com/qrazil/grove>, MIT; its external scanners are translations of those of the grammars above.
