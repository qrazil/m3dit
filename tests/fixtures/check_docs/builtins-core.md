# which-key, surround, autopairs, guides and jump are bundled plugins since 2026-12-21
bad: | which-key, surround and autopairs are core | on by default, each with an option to switch it off |
bad: Surround **stays in the core** (owner decision, 0.28.0).
bad: The which-key popup is core and shows the groups.
bad: Indent guides stay core.
bad: Label jump remains in the core.
ok: which-key, surround and autopairs were core until 2026-12-21; they are bundled plugins now.
ok: surround moves to the plugin `surround` in 0.34.0, after the operator registry.
ok: | Surround (`ys ds cs S`) | BUNDLED PLUGIN `surround` | done | 0.34.0 (C8) |
ok: The pending-key state stays core; the which-key popup is the plugin `whichkey`.
