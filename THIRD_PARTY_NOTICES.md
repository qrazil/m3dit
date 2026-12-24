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

`plugins/treesitter/grammars/` (and its packed copy in `plugins/treesitter/MEDX_treesitter_data.m31`, with parse tables derived from the
grammars) holds unchanged files of these projects. The commits are in `plugins/treesitter/grammars/NOTICE.md`, the licence texts beside the files.

| Files | Project | Licence |
|---|---|---|
| `c/grammar.json` | tree-sitter-c, <https://github.com/tree-sitter/tree-sitter-c> | MIT |
| `lua/grammar.json` | tree-sitter-lua, <https://github.com/MunifTanjim/tree-sitter-lua> | MIT |
| `json/grammar.json` | tree-sitter-json, <https://github.com/tree-sitter/tree-sitter-json> | MIT |
| `highlights.scm`, `folds.scm`, `indents.scm` | nvim-treesitter, <https://github.com/nvim-treesitter/nvim-treesitter> | Apache-2.0 |
| `textobjects.scm` | nvim-treesitter-textobjects, <https://github.com/nvim-treesitter/nvim-treesitter-textobjects> | Apache-2.0 |

The parser is grove, <https://github.com/qrazil/grove>, MIT.
