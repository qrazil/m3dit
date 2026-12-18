# terminal

Default plugin (0.29.0; float, splits, per-project sessions and the flood-proof screen model in 0.32.3). The host owns the ptys and the panes
(API 0.8.0: `Ctx.pty_open`, `pty_write`, `pty_read`, `is_pty_open`, `pty_exit_code`; `Ctx.pane_open`, `pane_set`, `pane_input`, `pane_busy`,
`pane_size` and the `PaneDriver`), the floats (API 0.9.0), and since API 0.10.0 `pty_read_up_to` (a bounded read), `pty_open_in` (a start
directory), `pane_open_in` (a pane in a new split) and `selection_rows`. A plugin may not import `proc`, so it names its ptys by number.

| command | what it does |
|---|---|
| `:terminal [command]` | a shell, or `sh -c command`, on a pty in a buffer in the current window (Normal mode, yank and search work on it) |
| `:Term` | toggle **this project's** floating terminal: it opens with the keys, and hides without ending the shell; `<Space>t` does the same |
| `:Term float\|bottom\|right [command]` | a new terminal in a float, a split below or a split beside; with a command it ends with the program |
| `:Terms` | a menu of the terminals (name, place, running or ended, title); Enter shows a float |
| `:TermSend` | send the cursor line (Visual: the selected lines, `<Space>t` in Visual mode) to the last terminal; `<Space>T` in Normal mode |

* **Per-project sessions.** The project of a buffer is the nearest directory above its file that holds `.git` (else the editor's project root).
  `:Term` keeps one floating shell per project, started at that project's root, so a file of another repository gets its own shell and going
  back brings the first one back with its history.
* **Keys.** In a terminal the keys go to the program. `CTRL-\ CTRL-N` leaves: in a buffer to Normal mode (`i` `a` `I` `A` give the keys back), in
  a float the float stays visible and the keys go back to the editor (`<Space>t` or `:Term` hides it). `CTRL-\ CTRL-Q` hides a float. The status
  line says TERMINAL while a buffer has the keys.
* **Ended programs.** The terminal ends with `[Process exited N]`; an ended project float is replaced by a new shell on the next `:Term`.
* **Smooth under flood.** A tick reads in 16 KB slices for at most 8 ms and leaves the rest in the kernel (the program slows down, the editor does
  not); a screen is shown at most every 16 ms; the screen model (`MEDX_terminal_vt`) works on runs of bytes, keeps 5000 lines of scrollback in a
  ring and caps a line at 20000 characters. Budgets: input to echo p99 under 16 ms and no frame gap over 50 ms while `yes | head -c 50M` runs
  (`python3 bench/termbench.py --m3d ./m3 --check`, bench/budgets.toml).
* **Scope.** The screen model handles what line-oriented programs print (shells, build tools, `git`, `ls`): CR, LF, backspace, tab, erase,
  cursor movement, colours dropped. Full-screen programs (editors, pagers, htop) need a real emulator and stay out of scope.
* `:terminal` is the one lowercase plugin command (nvim's name). With the plugin off (`:PluginDisable terminal`, `--without terminal`,
  `--no-plugins`) the commands are E492 / "switched off".

Tests: `plugins/terminal/tests/t_vt.m31` (the screen model), `plugins/terminal/tests/terminal_pty.py` (float, splits, one float per project,
`:Terms`, `:TermSend`, keys during a flood, no process left after quit), the e2e scenario `terminal_pane`, the core_pty scenario `terminal_plugin`.
Numbers: `bench/termbench.py` (and `bench/vt_bench.m31` for the screen model alone).
