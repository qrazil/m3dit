# tree-sitter is the bundled plugin `treesitter` (grove compiled in, 0.37.0)
bad: | 0.34.0 | tree-sitter core in the `m3-ts` helper (design B) | queued |
bad: Tree-sitter is core, with the grammars in the binary.
bad: Tree-sitter stays in the core.
bad: tree-sitter lives in core next to the lexical highlighter.
ok: the tree-sitter core grammars c, lua, json, python, javascript, typescript and tsx
ok: Tree-sitter moves into the plugin `treesitter` in 0.37.0.
ok: | Tree-sitter | BUNDLED PLUGIN `treesitter` (grove compiled in, Q2 = B) | spike done | 0.37.0 (C18) |
ok: The gate C budget for the tree-sitter core set is 15 MB.
