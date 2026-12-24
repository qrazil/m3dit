# git

Default plugin (0.21.0). It was the git half of `ui/MED_app.m31` and `ui/MED_git*.m31`.

* **Keys** (profile `default`): the hunk chords `ghs` (stage or unstage the hunk; Visual: the selected lines), `ghr` (reset), `ghS` (stage or unstage the buffer), `ghR` (reset the buffer, Enter confirms), `ghd` (diff the hunk), `ghD` (diff the buffer), `ghb` (blame the line), `ghl` (the hunks in the generic list), `gL` log of this file, `gd` diff, `uG` toggle signs, `]h [h`; the `nvim` and `legacy` profiles keep `gs gr gp gu gl gd gm gB gt` and `]c [c`.
* **Signs** in the gutter: `+` added, `~` changed, `_` removed rows against the index (marks and diagnostics have the column first);
  `:SignsGit` (`<Space>gt`) toggles them, `:set nogitsigns` turns them off.
* **Hunks** (`ghd` shows one in a popup: `j k g G` scroll, `q` or Escape closes): `:Hunk toggle|reset|diff|toggle-buffer|reset-buffer|diff-buffer|list|next|prev|first|last` (also `stage`, `undo`, `preview`) behind the `gh*` chords; `:Hunk list` puts the buffer's hunks in the generic list (docs/LIST.md); `]h [h`, `]c [c`, the `ih` / `ah` text objects. The `nvim` and `legacy` profiles keep `<Space>gs gr gu gp`.
* **`:Git log [FILE|%] [-L A,B]`, `:Git show [REV]`, `:Git diff [working|index|head]`, `:Git blame`** (lists in the finder with a `git show`
  preview, or scratch buffers), `:Git line` (`ghb`, the last change of the cursor line).
* **`:Branches [remote]`** (`<Space>gb`; Enter checks out, a remote branch as a local one that tracks it), **`:Commits`** (`<Space>gl`, Enter shows the commit),
  **`:Changed`** (`<Space>gg`, the files of `git status`): finder lists. `nvim` and `legacy` have them on `gb gc gC gg gf`. `:Git checkout [--track] BRANCH` is what a branch row runs.
* **`:Git commit [MESSAGE]`** (`<Space>gc` asks for it), `:Git pull|push|fetch` (`<Space>gp`, `<Space>gP`), in the background.
* The branch and hunk counts for the status line, read again every 3 s: the plugin provides the services `vcs.summary` and `vcs.hunks`
  (`ext/MED_service.m31`). Of a file in no buffer it says nothing yet.

Reads and staging go through the m31git library; `git` itself runs (`Ctx.run_in`) only where the library cannot answer (a version 4 index, a partial
clone). The plugin imports only `ext.*` and m31git. Modules: `MEDX_git` (events, commands, keys), `MEDX_git_hunk` (the diff and hunk operations),
`MEDX_git_lib` (the library calls), `MEDX_git_cmd` (what `:Git` shows), `MEDX_git_pick` (the
lists of branches, commits and changed files, and the checkout: these ask `git` itself, which may take longer than the editor waits).

Tests: `plugins/git/tests/` (`t_git`, `t_gitlib`, the runner of `tests/oracles/oracle_git.py`), `tests/git_pty.py`.
