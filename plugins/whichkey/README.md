# whichkey

After a pause, the keys that can follow what you typed.

* `<Space>` shows the leader menu; each further key narrows it, and it stays until the sequence is done.
* `g`, `z`, `[`, `]`, `<C-w>`, `"`, `'` and the operators (`d`, `c`, `y`, `<`, `>`, `=`, `!`, `gu` ...) show what may follow them.
* The popup comes 400 ms after the last key. It lists the editor's keys, the plugins' (with their `desc` and `Spec.groups` labels) and
  your own maps (their right-hand side is the label).

| option | default | does |
|---|---|---|
| `whichkey` | on | `:set nowhichkey`: no popup, neither for `<Space>` nor for a prefix |

The host reports the pending keys (`PendingKeys`), and this plugin answers with `Ctx.show_key_help()` when it is time
(docs/EXTENSIONS.md 0.1). The key tree is the core's, so without the plugin the keys are the same, and `<Space>?` (`:Keys`) still lists
them. The look is the theme's `ui.which-key`.

Turn it off: `:set nowhichkey`, `:PluginDisable whichkey`, `bash scripts/build.sh --without whichkey` (not compiled in), `--no-plugins`
(core only).

Tests: `tests/t_whichkey.m31` (through the App), the e2e scenarios `leader_which_key`, `prefix_which_key` and `user_maps_in_which_key`, the
golden screens `which_key_leader`, `which_key_g`, `which_key_bracket` and `which_key_ctrl_w`, `tests/anim_pty.py` (the fade).
