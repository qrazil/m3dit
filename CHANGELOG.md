# Changelog

**Tags and sections do not match one to one** (checked 2026-12-15 against `git ls-remote --tags origin`). These versions have a section here and a commit on master, but no
tag, so no release assets: 0.12.0, 0.16.0, 0.18.0, 0.19.0, 0.24.0, 0.25.0, 0.26.0, 0.28.0, 0.31.0, 0.31.1 and 0.32.0 (0.32.0's CI was red; 0.32.1 is its tag). Each is contained
in the next tag after it. These tags have no section: v0.0.1 to v0.0.3 and v0.1.0 (before this file), v0.4.1 (the musl release assets) and v0.9.0 (the command line on Oro's
`args` grammar, built against m31 v0.6.0). From 0.32.2 on, every section is tagged only once its
CI is green, and a version whose CI is red is not tagged: the fix ships as the next patch version.

## Unreleased

- **The extension API is 0.17.0** (docs/EXTENSIONS.md section 0.17), so a plugin has to be built again. A plugin no longer keeps a buffer handle (`Buf`), a `Layer` or a `Ctx` from one call to
  the next: it keeps the number of the buffer and asks `Ctx.buffer_of`. `MED_rpc.Client.request` and `cancel` take the `Ctx`, and
  a buffer is edited through it: `Ctx.did_set_lines` and `Ctx.did_replace_in` instead of `Buf.did_set_lines` and `Buf.did_replace`. This ends the reference loops inside m3 that 1.0.0 waits for. Nothing changes for users.
- **m3 is built with m31 0.17.** A plugin that uses `List.slice` as a copy, or `Map<str, json.Value>`, needs a small change; docs/EXTENSIONS.md section 0.17 has the table.
- The tree-sitter grammar for m31 reads the syntax of m31 0.17: `const` methods, loops over a map, and the types `Arena`, `FlatList` and `OrderedMap`.

## 0.33.0

The core is a pure nvim-like editor, and everything else is a plugin on a public API. All plugins are built in and switched
on, so the editor that starts looks and works like 0.32.3, plus what is new below. The plan had spread this over releases up to 0.39.0; it is all in this one.

**This is not 1.0 and not a release candidate.** m3 still has reference loops inside (the app holds the editor, the editor the app, and the plugin registry is part of it too), which
reference counting cannot free. 1.0.0 waits until they are fixed, which needs the next phase of m31. **The plugin API is not frozen yet, and that fix may still change it.**

**What to do when you come from 0.32.3**

- *Nothing*, with the default build and a keymap file of your own: options, commands and state files keep their names and are read as before, except for the next points.
- `<C-Up>` and `<C-Down>` add a cursor; to resize a window press `<C-w>+` and `<C-w>-`. The mouse wheel moves the cursor; `:set wheel=view` has the old way.
- `:Neotree add`, `delete`, `rename`, `move`, `copy`, `paste` and `filter` are gone; the keys in the tree do that. `:Rename` in a directory buffer refuses a name that exists.
- The harpoon menu is a small menu without a filter.
- `:w FILE` on a file that is there needs `!` (`E13`).
- *In the `nvim` profile* `<Space>e` opens miller columns; the tree is `:Neotree`.
- *With `--no-plugins` or a reduced build*: an option of a plugin that is not built in is `E518: Unknown option`, so take its line out of the keymap file. These are the options
  of autopairs, surround, whichkey, smooth, guides, statusline, git, explorer, finder, lsp and todo; docs/OPTIONS.md lists them by plugin. Only the theme `default` is built in.
- *If you wrote a plugin*: build it against API 0.16, and expect to do so again before 1.0.0. `Ctx.editor` is replaced by the calls of `Ctx` and by `Ctx.buffer()`, the git summary calls by the service `vcs.summary`,
  `Ctx.set_toasts` by floats, and `Spec.api_patch` by nothing (docs/EXTENSIONS.md section 0.16). `MED_ui.stack` is called `MED_ui.arrange`.

**Not in it:** known limits that wait for m31: the terminal is not restored
after a signal, `:w!` cannot write a read-only file, and `CTRL-Z` does not suspend (docs/NORTH-STAR.md section 8).

- **The extension API is 0.16.0** (docs/EXTENSIONS.md section 0.16), not frozen: a plugin that names an API version runs on that minor only, as before. From 1.0.0 the API will only
  grow within 1.x. docs/STABILITY.md says what 1.0.0 will promise, for the API and for the keymap file, the command line, the state directory, sessions, `.m3.toml`,
  `.editorconfig`, `plugins.toml`, `m3.lock` and theme files; the promise starts there, not here. Gone from the API: `Ctx.editor`, `Ctx.set_git_summary`, `Registry.git_summary_of`, `Ctx.set_hunk_spans`, `Spec.api_patch`.
- docs/PLUGIN-GUIDE.md has a chapter on big plugins: a program that answers late, text that streams in, files that are elsewhere, two people in one text.
- The options `semantictokens` (`lsp`), `indentguides` (`guides`), `bufferline` (`statusline`), `gitsigns` (`git`), `treeglyphs`, `treewidth`, `treehidden` (`explorer`) and
  `finderhalflife` (`finder`) belong to those plugins now, with the same names and defaults; a build without the plugin does not know them.
- Security: **a project's `.m3.toml` could run ex commands** when a file of the project was opened (`colorcolumn = "80|w! x"`), in every version that reads the file. It now
  only sets options, and no longer `grepprg`, `makeprg`, `keywordprg`, `lsp_registry` and `treesitter_source`, which name a program or a download address: set those in the keymap file.
- Fixed: **`:set foldmethod=marker` ended m3** in a file with a character outside ASCII, and unsaved text was lost up to the last recovery file.
- **A listing longer than the screen has a pager**, as in nvim: `-- More --`, with Space, `d`, `j`, `b`, `u`, `k` and `q`. `:Plugins` was cut at the last line of the screen.
  Golden screen `plugins_list` re-recorded for it.
- **The smoke test of a plugin sync opens the editor once** (`m3 --self-test FILE`), so a plugin that compiles and crashes when it starts is not installed.
- `:Keys`, which-key and docs/KEYMAP.md no longer list `g?`, `g8`, `gR` and `gs`, which m3 refuses. Golden screens `which_key_g` and `keys_browser` re-recorded.
- Renaming or moving a folder in the file tree takes the open buffers below it along; before, `:w` failed with `E212` in them.
- As in nvim: a `J`, `gJ`, `~` or `r` that fails leaves what `.` repeats; `<Del>`, or a `<BS>` that joins two lines, ends the autoindent of an insert; operators in a buffer without lines are an undo step.
- Fixed crashes: a line over 2000 bytes with characters outside ASCII; `foldmethod=indent` on a line that begins with such a character; `CTRL-D` and `CTRL-U` after `$` in
  Visual mode; `:marks` with a mark in a line that is gone; `CTRL-V` and a digit, then a key like `<BS>`, in Insert mode; search matches in Visual mode after lines were deleted.
- Fixed: `:nnoremap \o x` mapped `o`. A backslash in a mapping stays, as in nvim; only `CTRL-V` takes the next character as it is.
- Faster and smaller: plugins are registered once at the start, the file type is not looked for at every key, and tree-sitter keeps one copy of the text. In a file of more than
  2000 lines tree-sitter colours a change when the typing pauses for 150 ms.
- **`lsp_maxfile`** (1572864 bytes, 0 for no limit): a larger file gets no language server. Before, every change sent the server the whole text.
- The hashes of `tests/golden/dump_sample_0.15.0.txt` are re-recorded: the drawn which-key menu has the group `p +plugins`.
- Fixed: a search after a block selection whose lines were shortened or deleted since could end m3.
- Fixed crashes: a search after an empty block was put over an empty line (`CTRL-V` `y`, `gvp`, `/x`); `CTRL-V` `U` and the four digits of half a surrogate pair.
- `:s///g` and `?` on one very long line take time in proportion to its length, not to its square.
- `:%s/\n/ /`, which joins lines, needs little memory: 8000 lines took 1.1 GB for undo, and more lines could use up the memory of the machine.
- `Makefile.debug` and other names that begin with `Makefile` are makefiles, as in nvim, unless their extension says something else.
- `:set filetype=NAME` works, and like `:set syntax=NAME` it also changes the status line and the syntax tree; both belong to one buffer.
- `:setf NAME`, and `:set ft?` shows the type found by the file name. `gcc` goes by the type that was set. The names of nvim's file types are known: `typescriptreact`, `dosini` and the like.
- `:set ft?` says `typescriptreact` for a `.tsx` file and `javascriptreact` for a `.jsx` file, as nvim does.
- `:x! FILE` and `:wq! FILE` quit when the text is written there, as in nvim.
- `:x`, `:wq` and `:wqa`, with or without `!`, say why the write failed (`E212`), not that the buffer has changes, and m3 stays open.
- **A range before `:w`, `:up`, `:wq` and `:x` writes only its lines**; it wrote the whole text. The buffer's own file gets a part of the text only with `!` (`E140`), so `:w` in Visual
  mode, which is `:'<,'>w`, needs a file name or the `!`, as in nvim.
- `:s/\%V/\r/g` finds every match in the Visual area: the area grows with the lines it makes, as in nvim. `gv` selects the grown area.
- **The Visual area that `gv` selects moves with its lines**, as in nvim: when lines above it are added, deleted, moved (`:m`) or joined, when some or all of its own lines go, and undo and
  redo bring it back. It stayed on the old line numbers. After a `:m` that turns the two ends round, `'<` is the first of them; `u` after `J` also puts the marks back.
- After `v$` and `<Esc>`, `j`, `k` and `dd` keep the column of the cursor, as in nvim; it went to the end of the line.
- Fixed: a search over the last line break with `\%Nv` or `\%V` could end m3. `\%<Nv` and `\@<=` on one very long line are quick.
- Faster: lines with colours of plugins are drawn in stretches, not character by character, and new colours that are the old ones draw no frame.
- `./dev budgets`, and `--check` of `bench/tsbench.py` and `bench/termbench.py`, hold the processor's clock up, and the limits of the times are lower to match: 3.6 ms instead of 8 for a
  key at 100 cursors. docs/UX-PERF.md has the numbers of an idle machine next to them. The start-up budget (`startup-1k`) is met that way and no longer waived: a miss fails.
- Tree-sitter: a typed Enter waits 5 ms at most for its indent, a text object 0.3 s; `=`, and lines made by `.`, a count or a macro, 1 s, and a message
  says when the plain rule was used. A parse that takes too much time or memory is given up, and closing a
  buffer ends its parse and frees its memory. `=` aligns arguments with their bracket and leaves lines alone that the grammar's rules do not know.
- Fixed: an undo of many changes could leave lines in wrong colours until `:e!`.
- **Fixed, text was lost:** `:2w ./a.txt` wrote one line over the whole file of the buffer when the file was named in another way (`./a.txt`, its absolute path, a symbolic link). It needs `!`
  now, as `:2w` does (`E140`). `:w` and `:e` with such a name also know that it is the buffer's own file.
- **`:w FILE` does not write over a file that is there** (`E13`); `:w! FILE` does. The same holds for `:up`, `:wq` and `:x`, with or without a range, and for a file that somebody made after
  `m3 FILE` began it. A directory is `E17`, a file that another buffer has is `E139`, also with `!`. `:up FILE` and `:x FILE` write only a buffer with changes. All as in nvim.
- Fixed: `<Esc>` in Visual mode after `<C-o>` could put the text typed next one character too early.
- Marks and the last Visual area stay on their line, as in nvim, when a line is put below an empty line or the line is broken at its first column; they went down.
- `gv`, `'<` and `'>` are right after the last lines of the text were deleted: `gv` does nothing when its lines are gone, and `ddp` on the last line keeps the area. The same after an undo that takes
  lines away.
- Fixed: `gv` or a mark whose old column is inside a multibyte character of the new text ended m3. The character is selected.
- Fixed: a special key such as `<C-Down>`, `<S-F5>` or `<S-Tab>` ended m3 where a character is waited for (after `g`, `r`, `"`, `ds`, `<C-r>` and others). The command is dropped, as in nvim;
  after `<C-v>` and `<C-k>` the name of the key is typed.
- Fixed: `ds)` and `cs)]` before a multibyte character ended m3.
- Fixed: `dst`, `cit` and `vat` beside a multibyte character, `gcc` on a comment that ends in one, a block `A`, `I` or `c` beside a wide character, or after `<Del>` joined its lines, and `.` after a block command could end m3. An edit of a plugin whose ends are inside a character is refused.
- Fixed: in a Dockerfile the colours of a command could depend on which rows had been on the screen: all its commands are one text for the shell's parser.
- Fixed: `gv` after the last line or all lines were deleted did nothing when the area was valid again; marks in deleted lines are gone when all lines go.
- **Fixed, text was lost:** `:w`, `:wq`, `:x` and `:wa` do not write over the buffer's own file when another program changed it (`E13`): `:w!` writes, `:e!` reads the file. `autosave` and
  `autowrite` leave such a file alone too. `:wa`, `:wqa` and `:xa` wrote over a file that somebody made after `m3 FILE` began it, and `:w` after `:file NAME` over the file `NAME`; they need `!`
  now. A buffer that `:wa` cannot write no longer keeps the others from it.
- `:w! FILE` works on a file of the command line that was not shown yet, `:w` on a hard link of the buffer's file writes that file, and `:file NAME` refuses the name of another buffer (`E95`).
- `:w %.bak`, `:w ~/f` and `:w a\ b` take `%` for the buffer's file, `~` for the home directory and a backslash for the character behind it. `:w >> FILE` appends. They made files with these
  characters in their names.
- **Fixed, text was lost:** in `:w FILE | q!` the rest of the line ran also when the write failed. An error of any command of the line ends it now, and after a write that failed nothing that
  waits is done, also behind `:w` in a mapping. The commands of a line run in their order: `:w | %d` wrote the empty text.
- Fixed: `:argdo s/a/b/ | update` (and `:bufdo`, `:windo`, `:tabdo`, `:ldo`, `:lfdo`) ran the part behind the bar once, after the last file, and wrote nothing; it belongs to the command, as in
  nvim. `m3 -c '%s/a/b/' -c x FILE` did not write either.
- Fixed: **`:w`, `:e`, `:q` and the other commands of the front end run where they stand** in a mapping, a macro, a user command, `:execute`, `:source`, `:argdo` and its like and
  a `-c` line. Before, they ran after everything behind them: `:argdo w! %.bak | %s/a/b/ | update` wrote the changed text into the copies, and the keys behind `:e FILE<CR>`
  changed the file before it. A command that fails drops what stands behind it, and a forced quit no longer waits in the buffer that was left.
- Fixed: `q` ends a recording in another buffer than the one it began in; `m3 -c qa` ends without a key; a mapping that waits for 'timeoutlen' can end the editor; `:tabdo` was not known;
  `:r FILE | w` did not find the file.
- Fixed: `:w \ ex.txt` (a name with a blank in front) looked for one file and wrote over another; a blank typed with a backslash behind a name stays: `:w a.txt\ `.
- `:w !CMD` and `:w ++opt FILE` say that they are not supported (`E319`); they made a file named `!CMD` or `++opt FILE`. `:w \!name` has such a name.
- Fixed: `:w` straight after a formatter that m3 itself had started (`:!fmt %`, or `silent !fmt` in a `BufWritePost` autocommand) was refused with `E13`.
- Fixed: a new file named without its directory (`m3 new.txt`) had no recovery file. `:recover` warns when the file has changed since, and `:w` then needs `!`.
- Fixed, text was lost: **after `CTRL-O` in Insert mode, a command that leads to another buffer or window, or that reads the file again, goes on in Insert mode**: `<C-o>:w` with a formatter
  on `BufWritePost`, `<C-o>:bn`, `<C-o>:e FILE`, `<C-o><C-w>s`. What was typed next ran as commands. The same holds for `<Cmd>e FILE<CR>` in Insert mode, for `:e` on `InsertEnter`, and for a macro
  with a `CTRL-O` command line in it.
- **Reading a file again is one undo step** (a change on disk, `:e!`, `:checktime`, a formatter), as in nvim: `u` goes back to the text before it, and the steps and marks from before stay. `:e` with the buffer's
  own name does the same as `:e` without one: it is refused with `E37` when the buffer has changes, and `:e! NAME` reads the file.
- Fixed, text was lost: `:q!`, `ZQ` and `:wq!` in the last window ended the editor although a buffer nobody sees had changes. As in nvim they show that buffer (`E162`); `:qa!` gives up all. The changes that
  `:q!` gives up in one of several windows are gone now, too.
- **What an autocommand does causes no other autocommands** unless it is defined with `++nested`, as in nvim; `++nested` ones that start each other end with `E218` at the tenth. `argdo` or `bufdo` on `BufEnter`
  ended the editor, and `w! FILE` on `BufWritePost` ran again and again.
- Fixed: `:w`, `:argdo` and the like on `InsertLeave` and `InsertEnter` waited for the next key, which could then go into the wrong buffer.
- Fixed: a paste whose lines end with CR, as some terminals send it, became one line. A paste of 1 MB into a file of 100000 lines takes 0.17 s instead of 0.70 s.
  A paste on the command line puts its first line there and does not run it, and an Escape in a short paste is text, as in nvim; both could run what a web page put on the clipboard.
- Fixed: `q` in the keymap file ended the editor although a line before it had changed the text; a new file in a folder that is not there yet (`m3 sub/new.txt`) had no recovery file.
- Fixed, the wrong file could be changed: **`CTRL-W` commands work in mappings, macros and `:normal`** (`:nnoremap <C-k> <C-w>k`), with a count before or after `CTRL-W`. They did nothing there, and the keys after
  them were dropped or ran in the old window. After `<C-o><C-w>s` in a macro or an Insert mapping, Insert mode goes on. A mapping may start with `<C-w>`, and `K`, `CTRL-]` and `CTRL-T` work in mappings and
  macros, too.
- Fixed: without `rg` and `fd`, `<Space>ff` in a git repository listed hidden files (`.gitignore`) that `rg` leaves out.
- Fixed: after `CTRL-O` and a finder (`:Files`, `:Buffers`, `<Space>ff`), Insert mode goes on once something is picked. One more Normal mode command was taken before.
- Fixed: `.`, a count, a macro and `CTRL-A` in Insert mode repeat a paste as it was: lines with indents were indented again, control characters were lost, and a paste of more than 64 characters was missing
  from a macro. A tab in a paste stays a tab with `expandtab`, 'textwidth' breaks no pasted line, and in Replace mode a paste is repeated the same way.
- Fixed: a paste after `CTRL-R`, `CTRL-V` or `CTRL-K` in Insert mode lost its first characters to that command; the command is dropped now, and the whole paste goes in.
- After a file was read again: `u` brings a missing last line end back too, `u` and `CTRL-R` go to the first line that differs, `'[` is line 1, and `x` or `dd` in a file without lines is no undo step.
- `:autocmd! GROUP` removes the autocommands of the group; it was refused with `E471`.
- Fixed, a file was written unasked: `:autocmd` with an event that m3 does not have took its name for a group and the next word for the events, so `:autocmd CursorHold * silent! w` ran on
  every event. A name that is no event and no group is refused with `E216`. For an event of nvim that m3 does not have nothing is registered: a message names it, the other events
  of the line are registered, and the rest of the file is read. The names of events may be written in any case.
- Messages have one form: a number, a colon and a capital letter (`E426: Tag not found: x`).
- **The mouse wheel moves the cursor**, three lines per notch, and the window follows it, so it always reaches the first and the last line.
  It scrolled the window before (`CTRL-E` / `CTRL-Y`) and left the cursor behind; `:set wheel=view` brings that back.
  `:set wheellines=N` sets the lines per notch (0 turns the wheel off).
- The option `todohl` belongs to the plugin `todo` now, with the same name and default; a build without the plugin does not know it.
- **The `notify` plugin draws its notification boxes itself**, as floats; the core has no toast code left. They look as before, and `:PluginDisable notify` now takes
  the boxes on screen away too. Extension API 0.15.2: `MED_ext.ABOVE_POPUPS`, `Canvas.frame`, `Ctx.screen_size` and `MED_util.text_cells` are new, `Ctx.set_toasts` and `Toast` are gone.
- **The harpoon menu (`<Space>he`) is a small menu** in the middle of the screen instead of the finder: `j`, `k` or the arrows move, Enter opens the file, `<Esc>` closes it.
  It has no filter and no preview; the numbers `<Space>1` to `<Space>9` are as before.
- The palette and the key help no longer offer "Open a terminal" when the `terminal` plugin is off or not built in.
- **Indent guides are a plugin** (`plugins/guides`), on by default, with the look and `:set noindentguides` as before; a build without plugins draws none.
- **`.editorconfig` files are read by a plugin** (`plugins/editorconfig`), on by default, with the same properties and the same order: keymap file, `.editorconfig`,
  `.m3.toml`. `:PluginDisable editorconfig` turns it off; a build without plugins reads `.m3.toml` only. API 0.15.0: `Registry.did_file_settings`.
- **Search and replace in the project** (the default plugin `search`): `:Search PATTERN` puts every line that matches into the list, `:Replace TEXT` shows what would change in
  each file and asks (`y` `n` `a` `q`), `<Space>sr` asks for both. Buffers change, one undo step each; `:wa` writes them. `$1` is a group of a regular expression.
  Extension API 0.15.1: `Matcher.matches_in`, `Matcher.is_regex`.
- **Miller columns** (the new default plugin `miller`): `<Space>E` or `:Miller [DIR]` shows the folder above, this folder and what the selected entry holds, side by side, with
  the cursor on the current file. The keys are those of mini.files: `h l H L q g? = @ <BS>`, with `R`, `gs` (newest first) and `g.` (dotfiles); `<CR>` opens a file and closes.
  Below 60 columns inside the box the folder above is left out. In the `nvim` profile `<Space>e` opens them too (the tree stays `:Neotree`); `legacy` keeps its keys.
- A plugin's leader key goes before the core's row with the same keys, which is back when the plugin is off. A file that a key of a float opens is there at once.
  Golden screens `command_palette` (one more command) and `keys_browser` (one more key) re-recorded, `miller_root` and `miller_narrow_60` new.
- **Two-window diff** (the default plugin `diff`): `:diffthis` in two windows compares their buffers as `nvim -d` does, with its hunks, filler lines and the changed part of
  a line; the other window follows. `]c` `[c` go through the changes, `do` `dp` `:diffget` `:diffput` take them over, `:diffoff` ends it. `'diffopt'` counts now.
  New for plugins (docs/EXTENSIONS.md section 0.14): `Registry.did_bind_windows`, `Ctx.within`, `Ctx.count`, the scopes `SCOPE.tint` and `SCOPE.tint-strong`, and
  commands under the names of nvim's own that the core does not have.
- **The buffer line shows file icons** when a plugin provides them, and `statusline` reads the branch, the hunk counts and the diagnostics only through services
  (`plugins/statusline`). Labels with characters outside ASCII are placed by their width on the screen. API 0.15.1: `Ctx.redraw`.
- **Auto pairs are a plugin** (`plugins/autopairs`), on by default, with the keys and `:set noautopairs` as before; a build without plugins types what is typed.
  Fixed on the way: `<CR>` between a pair in the lower third of a window typed `zz` into the text instead of moving the line to the middle.
  A plugin's option may have the plugin's own name, and `Ctx.window_height` is new (API 0.15.0).
- **Label jump is a plugin** (`plugins/jump`). `<Space>j` and its menu are as before; the new command `:Jump` starts it too, for a key of your own.
- **The themes besides `default` are a plugin** (`plugins/themes`, 13 of them), with the same names, looks and commands. A build without it has `default` and the user's
  own themes; there `:set background=light` and a 16-colour terminal keep `default`. API 0.15.1: `Spec.themes`, colour themes as a plugin's data. The golden screen
  `plugins_list` is recorded again: `:Plugins` has one more row.
- **Smooth scrolling, the yank flash and the popup fade are a plugin** (`plugins/smooth`, in the default and `ui` profiles). They look as before and `animate`,
  `animatetime`, `animatescroll`, `animatefade` and `animateflash` keep their names; a build without the plugin shows every state at once and does not know these options.
  Extension API 0.15.2: `Registry.did_animate`, and `MED_ext.new_kept_option` for an option that keeps its name when it moves into a plugin. Golden screen
  re-recorded in rows already allowed: `plugins_list`.
- **Tree-sitter** (the default plugin `treesitter`, docs/TREE-SITTER.md section 9), on grove, compiled in, with 24 languages in the one binary:
  java, python, javascript, typescript, tsx, m31, c, cpp, lua, json, yaml, toml, markdown, c_sharp, go, rust, sql, bash, html, css, xml, ini, dockerfile, make and diff. Colours, the text objects `af if ac ic`,
  growing selections (`an`, `in` in Visual mode), folds with `foldmethod=expr` and indents for `=` and new lines, all from a parse that runs beside the editor.
  Code in a language inside of another one has its colours too: fences and front matter in markdown, css and javascript in html, shell in a Dockerfile or a Makefile. The grammars
  add 13.6 MB to the binary and nothing to the start: one is unpacked, on the parser's thread, when the first file of its language is opened (at most 90 ms).
  `:TSInstall groovy` adds that one, `--rollback` takes it back. Everything else keeps the built-in highlighter.
- **The directory buffer is the plugin `explorer`'s** (`:Explore`, `:Sexplore`, `:Vexplore`, `:e DIR`, `m3 DIR`, and `:Rename :Delete :Create :Mkdir` in it), with the same look
  and keys. `:Rename` no longer replaces a file that exists. A build without the plugin says that DIR is a directory. API 0.15.0: `Registry.did_directories`, `Ctx.open_directory`.
- The file tree asks for names, the filter and a deletion in a prompt over the text instead of the command line, and its preview (`P`) and help (`?`) are popups that
  scroll and close with `q`. `:Neotree add`, `delete`, `rename`, `move`, `copy`, `paste` and `filter`, which only the keys typed, are gone. With a plugin that provides icons the rows
  show them, with one that provides diagnostics the names of files with errors or warnings are coloured.
- A plugin's command may be abbreviated while that names one command, as in Vim (`:Vex`).
- Extension API 0.15.0 also has `Ctx.poll`, for plugins that compute on a thread of their own.
- **The finder's lists are a plugin** (`plugins/finder`): files, grep, buffers, recent, lines, word, TODOs, the command palette and the frecency, with
  `:Files` `:Grep` `:Buffers` `:Recent` `:Commands`. Keys and screens are as before. The picker itself (prompt, ranking, preview) stays in the core and lists
  the keys, options, marks, the list and themes without it. Rows show a file icon when a plugin provides icons. Without the plugin `:Todo` lists the buffer.
  API 0.15.0: `Registry.did_picker` and what belongs to it (docs/EXTENSIONS.md section 0.13).
- **Branches, commits and changed files are in the `git` plugin** (`:Branches`, `:Commits`, `:Changed`, same keys); a build without it has neither the commands nor the
  `<Space>g` keys. New: Enter on a row of `:Commits` shows the commit, `:Branches remote`, `:Git checkout [--track] BRANCH`. `ghd` opens a popup that scrolls and
  closes with `q` or Escape (it was an overlay that any key closed), and `<Space>gc` asks for the commit message in a prompt. Golden screens re-recorded in rows
  already allowed: `which_key_leader`, `keys_browser`, `command_palette`.
- **The language server client is a plugin** (`plugins/lsp`, in the default profile): diagnostics, `K gd grr grn gra`, completion, semantic tokens, inlay hints,
  format on save, `:Lsp`, `:Formatter` and `:Symbols` look and work as before; `m3 --no-plugins` has none of it, and `:PluginDisable lsp` switches it off.
- **`:LspInstall NAME`** (`<Space>cm`; `<Space>ms` in the `nvim` profile) installs a language server below `~/.local/share/m3/lsp`, checked against the SHA-256
  in `plugins/lsp/servers.toml`: rust-analyzer, clangd, lua-language-server, marksman, and through `npm` or `go` pyright, typescript-language-server,
  bash-language-server and gopls. `:LspInstallInfo` lists them, `:LspUninstall NAME` removes one. An installed server goes before one on `$PATH`.
- **Extension API 0.15.1** (docs/EXTENSIONS.md section 0.14), additive: signs of several plugins with priorities, completion sources with a pause and an off
  switch, files edited without a window, `Ctx.jump_to`, lines for a keymap profile. What a plugin does in the answer of a program is drawn at once.
- **Surround is a plugin** (`plugins/surround`), with the same keys and the option `surround`. `:set nosurround` now gives all its keys back to the editor
  at once. API 0.15.0: `OperatorSpec.option`, `Operation.is_inclusive`, an option named as its plugin, and `Ctx.did_type` while an operator waits for input
  (docs/EXTENSIONS.md section 0.13).
- **Snippets are a plugin** (`plugins/snippets`): `<Tab>` and `<S-Tab>`, `snippets.json`, `snippets/LANGUAGE.json` and the language server's snippets work as before.
  New: CTRL-Space lists your own snippets in the completion popup. Without the plugin a server's snippet goes in as plain text. Select mode stays in the core.
  Golden screen re-recorded: `plugins_list`, which has one more plugin.
  API 0.15.0: `Registry.did_follower` and `Ctx.follow`, `Ctx.select`, `Ctx.start_insert`, `MED_util.vim_pattern`, `Registry.config_directory` (docs/EXTENSIONS.md section 0.13).
- **The which-key popup is a plugin** (`plugins/whichkey`), with the same look, delay and option `whichkey`. A build without it has the same keys and no popup;
  `:PluginDisable whichkey` switches the plugin off and leaves the option as it is. Golden screen re-recorded: `plugins_list` (one row).
- **File icons** (the new default plugin `icons`, docs/FONTS.md): `:set icons` puts a symbol in front of the names in the file tree and the finder. `icons=nerd` has one
  for each language and needs a Nerd Font, `icons=unicode` and `icons=ascii` have one for each group of files. Off by default. API 0.15.0: `OptionSpec.flag`, a string
  option that `:set NAME` and `:set noNAME` switch.
- **The plugin manager** (docs/PLUGIN-MANAGER.md, docs/PLUGIN-GUIDE.md). Plugins from their own repositories are listed in `~/.config/m3/plugins.toml`;
  `:PluginSync` (`m3 --plugin-sync`) builds m3 again with them in the background, tests the result and swaps the binary in one step, `m3.lock` pins
  every commit, `:PluginUpdate` moves the pins, `:PluginRollback` goes back, `:PluginStatus` tells how it went. `<Space>ps` is all of it as a screen
  (new group `<Space>p` in every leader tree). The starters `default`, `full`, `minimal`, `lsp`, `git` and `ui` are sets of the plugins that come with m3.
  Switching a plugin or its options builds nothing, and neither does a file that asks for the default bundle.
- **Several cursors** (`engine/MED_cursors.m31`, docs/CORE-AND-PLUGINS.md D1). `<C-Down>` and `<C-Up>` add one a line down or up, `<C-n>` selects the word and then
  adds its next match, `:Cursors all` takes every match, Visual `<A-s>` puts one on each selected line, and `<Esc>` in Normal mode or a mouse click leaves one. Every
  command, operator, text object, insert, `.`, `p` and macro runs at each cursor as if it were the only one, each with its own registers, and is one undo
  step. Scrolling, marks, undo, `/`, the command line and windows act once. **`<C-Up>` and `<C-Down>` no longer resize a window**: `<C-w>+` and `<C-w>-` do.
- **Extension API 0.15.0** (docs/EXTENSIONS.md section 0.13); plugins built for 0.14 must be rebuilt. `Buf.selections()` reads the user's cursors and selections,
  `Layer.set_cursors` shows cursors that are not the user's. The fixture plugin `mock_collab` shows its peer's.
- `:checktime!`, on `<Space>R` in the `legacy` and `nvim` trees, reads every buffer without unsaved changes from the disk again and reports the count.
- With `pumkeys=blink`, `<C-d>` hides and shows the documentation beside the completion popup, and `J` and `K` scroll it while it shows.
- Lines are drawn in runs of equal cells instead of one cell at a time: a key that redraws a full 200x60 screen takes 2.8 ms instead of 3.8 ms.
- Releases carry `SHA256SUMS` over all their assets, and are normal releases on GitHub from this one on; all before are marked pre-release.
- **Fewer bytes per frame** (`ui/MED_shorten.m31`). A window that scrolls by a few lines moves in the terminal (a scroll region) and only the new rows
  are written: held `j` at 80x24 writes 199 bytes a frame instead of 1641, at 200x60 185 instead of 2710. A character typed in front of
  others is put in by the terminal ("insert character"): 142 bytes instead of 187, more on lines with colours. The finder's frames, side-by-side
  windows and rows with characters of uncertain width in front of the change are written as before. `tests/frames_pty.py` compares the screen with a full repaint after every key. Both
  perf budgets waived for this are now enforced; the two that wait for m31 are described in docs/M31-REQUESTS.md.
- **Extension API 0.14.0** (docs/EXTENSIONS.md section 0.12); plugins built for 0.13 must be rebuilt. Programs a plugin talks to while they run
  (`Ctx.proc_spawn`, with restarts), JSON-RPC over them (`MED_rpc`), HTTP through `curl` (`MED_util.fetch`), services by which plugins ask
  each other (`MED_service`: icons, diagnostics, version control, snippets), buffers that are not files (`did_buffer_source`: `:e SCHEME://NAME`),
  and a time limit for what a plugin does before a write: 500 ms, then the file is written and the message names the plugin. The fixture plugins `mock_dap`
  (a debugger) and `mock_remote` (files of another host) prove it. `Ctx.set_git_summary`, `git_summary_of`, `set_hunk_spans` and `Ctx.editor` were
  deprecated in API 0.14 and are gone in 0.16. Nothing changes for a user of the bundled plugins, except that what a plugin reports during `:w` is shown after the message of the write.
- **Extension API 0.13.0** (docs/EXTENSIONS.md section 0.11); plugins built for 0.12 must be rebuilt. Marks on a buffer that move with its text
  (`Ctx.layer`: highlights, text after, between and over the characters, lines between the lines), a hook on each line as it is drawn
  (`did_render`), providers of folds (`:set foldmethod=expr`), indents (`=`, `o`, `O`, <CR>) and rows of the completion popup, and views for floats and
  panels (`MED_ui`: input, list, menu, tree, table). The fixture plugin `mock_ai` proves it: a streamed answer in a float and as ghost text. Nothing
  changes for a user of the bundled plugins, except that the input of a plugin's prompt has a caret that the arrows move.
- **Extension API 0.12.0** (docs/EXTENSIONS.md section 0.10); plugins built for 0.11 must be rebuilt. Operators with a count, `.`, one undo step and
  input keys of their own (`did_operator`), text objects (`did_text_object`), hooks on the keys typed in Insert mode (`did_insert_hook`), and key
  capture with labels over the text and a key menu. The fixture plugin `opfixture` proves it. Nothing changes for a user of the bundled plugins.
- Fixed: a command with a digit in its name (`:command Do2 ...`, and the hidden commands behind a plugin's function mappings) was "not an editor
  command".
- **Extension API 0.11.0** (docs/EXTENSIONS.md section 0.9); plugins built for 0.10 must be rebuilt. A handle on any buffer (`Ctx.buffer`, `buffers`,
  `buffer_of`), the changed rows in `TextChanged`, transactions (one undo step, or none at all for a remote peer's edit, which `u` then leaves alone),
  options a plugin declares itself, ranges and Tab for plugin commands, and the exit code of a job. The fixture plugin `mock_collab` proves it: two
  editors on one text. Nothing changes for a user of the bundled plugins except the API number in `:Plugins` and `--version`.

## 0.32.3

The terminal that 0.32 promised and did not ship: a floating terminal that hides without ending the shell, terminals in splits, one floating shell per
project, and a screen model that stays smooth under a flood. Re-applied by hand from `archive/term32-wip` (the parity worktree's work of 2026-11), without
its tree-sitter seam; extension API 0.10.0. Also carries the perf tooling below (formerly "Unreleased").

- **`:Term`** (`<Space>t`) toggles this project's floating terminal: it opens with the keys, `CTRL-\ CTRL-Q` (or `:Term`, `<Space>t`) hides it and the shell
  keeps running, and the next `:Term` brings it back with its history. `CTRL-\ CTRL-N` gives the keys back to the editor and leaves the float on screen.
  An ended shell is replaced by a new one on the next `:Term`.
- **One floating shell per project.** The project of a buffer is the nearest directory above its file that holds `.git` (else the editor's project root);
  each project's shell starts at its root, so a file of another repository gets its own shell, and going back brings the first one back.
- **`:Term float|bottom|right [command]`** opens a new terminal in a float, a split below or a split beside; with a command it ends with the program
  (`[Process exited N]`). **`:Terms`** is a menu of the terminals (name, place, running or ended, title). **`:TermSend`** sends the cursor line, or in
  Visual mode the selected lines, to the last terminal (`<Space>t` in Visual mode, `<Space>T` in Normal mode).
- **Smooth under flood.** A tick reads the pty in 16 KB slices for at most 8 ms and leaves the rest in the kernel (the program slows down, the editor does
  not), and a screen is shown at most every 16 ms. The screen model (`MEDX_terminal_vt`) works on runs of bytes instead of characters, keeps each line's
  length, keeps 5000 lines of scrollback in a ring (nothing is copied when the front falls off), caps a line at 20000 characters and joins a UTF-8
  sequence split across two reads. It is still line oriented: full-screen programs stay out of scope.
- **Terminal budgets** in `bench/budgets.toml` (`source = "termbench"`): while `yes | head -c 50M` runs in a split, a key typed in the text window is on the
  screen in under 16 ms (p99) and m3 never goes more than 50 ms without writing a frame. New **`bench/termbench.py --m3d ./m3 --check`** measures them
  (0.32.3: echo p99 12.1 ms, worst frame gap 38.9 ms; a thread types 60 keys a second so that a gap means a stall, not an unchanged screen of `y`
  lines; docs/UX-PERF.md "Terminal"); `./dev budgets` measures them with the others, and a stored baseline without a terminal run lists them as
  "not in this summary". `bench/vt_bench.sh` measures the screen model alone.
- Extension API **0.10.0** (additive; 0.9 plugins are refused until rebuilt): `Ctx.pty_read_up_to` (a bounded read), `Ctx.pty_open_in` (a start
  directory), `Ctx.pane_open_in` (a pane in a new split), `Ctx.selection_rows` (docs/EXTENSIONS.md section 0.8).
- Tests: `plugins/terminal/tests/terminal_pty.py` (in the suite through the plugin's `tests/test.sh`) drives the float and its toggle, both splits, one
  float per project, `:Terms`, `:TermSend`, the editor's keys during a flood and no process left after quit; `t_vt` gains the ring, split UTF-8, runs and
  the line cap.

### Perf tooling (no editor change)

- **`bench/compare.py` is spread-aware.** A single run on the shared reference host is too noisy to compare with fixed floors: one binary against
  itself moved a first-byte p50 by up to 3.5x and start-up by 2x, so 0.32.2's floors (3 ms, 60 ms, 20 MB) had to be larger than most of the numbers they
  guarded and still flaked. A baseline now keeps its own spread: `bench/baseline.py run --repeats N` (default 2) measures m3 N more times and stores the
  summaries under `repeats`; `bench/baseline.py add` appends more runs of the same binary (bench/ab.sh summaries) to them. A number fails when the best NEW run is more than 10 % above the worst BASE run and more than a small floor (0.5 ms, 5 ms for
  bench steps, 2 MB, 16 bytes) above it; the new `limit` column shows the line for each number. p99 latencies are shown but never fail. `tests/test_core.sh`
  checks that a 2x regression fails.
- **`bench/compare.py BASE NEW [NEW...]` takes the best of every NEW run.** One run of an unchanged binary landed over a limit now and then
  (bench search n x20 measured 27 ms in one run and 65 ms in the next, the 200x60 picker 31.7 to 35.7 ms), so a check on one run was a coin toss. NEW is
  now a `./dev baseline` file (three runs) or several files of the same binary, and the best run of each number counts. A NEW of one run is still
  checked, with a warning, and a regression found on it says to measure again. `tests/test_core.sh` checks that a slow run next to a normal one
  passes and that a 2x regression in every NEW run fails.
- **Bench fixtures never sit in a git work tree** (new `bench/fixture_dir.py`, used by `bench/uxperf.py` and `bench/bench.py`). With `TMPDIR` inside
  a repository (`<repo>/tmp/...`, as `./dev` and agents set it) m3 found that repository and `<Space>ff` listed all of it: at 200x60 the
  picker's first frame was 16243 bytes after 41 ms instead of 15853 bytes after 31-36 ms, which `compare.py` rightly reported as a regression. The tools now use `~/.cache/m3dit-bench` when the temporary directory is inside a work tree.
- **`bench/uxperf.py` opens its fixtures by relative name** (the editor already runs in the fixture directory). With an absolute path, a long temporary
  directory (`~/.cache/m3dit-bench/run.X`) pushed the status line's position segment off an 80-column screen, so the frame bytes, the budgets and both
  baselines under-reported what a one-cell change writes (145 instead of 187 bytes for a typed character).
- `bench/baseline/0.32.1.json` and `0.32.2.json` are re-recorded with both fixes (three runs each, plus four interleaved bench/ab.sh runs of the 200x60 wrap section and start-up: the two baselines, recorded an hour apart, disagreed on wrap `<C-f>` at 200x60 by 25 %, and interleaved runs showed that was the host, 15.6-15.8 ms for 0.32.1 and 4.5-16.3 ms for 0.32.2). With the position segment on screen the
  one-cell-bytes budget is not met (a typed character writes 187 bytes, budget 150, the same in 0.32.1 and 0.32.2), so `bench/budgets.toml` waives it
  until the m3-side perf fixes (M8) with that baseline; held `j`'s baseline is 1641.5 bytes a frame.
- The `[[ratio]]` guards in `bench/budgets.toml` are re-based on four local recordings instead of one: the re-recorded 0.32.2 baseline
  measured search rare at 3.03x nvim (max 2.5), the old ones 1.20 to 2.14, all from one short timing of 3 to 15 ms. Each `max` is now about twice the
  highest recorded ratio (start-up 1.0, search rare 6.0, typing 4.5; the others were already there) and `baseline` their median.
- `.github/workflows/perf.yml` also runs on a push to master that changes `bench/` or the workflow.
- `bench/uxperf.py --watchdog` defaults to 1200 s: a full run at 200x60 takes about 7 minutes, so the old 300 s default aborted
  `uxperf.py --m3d ./m3 --json OUT` half way. `tests/test_anim.sh` keeps 300 s for its short run.

## 0.32.2

The toolchain moves to m31 v0.15.0, and the performance budgets fail a check instead of being reported. Also ships the development loop, the docs pass
(NORTH-STAR version 2) and the 0.32.1 perf baseline and attribution. No editor behaviour change.

- **m31 v0.15.0** in CI (`test.yml`, `release.yml`, including the musl assets) and for `./dev` (the SDK pin is read from `test.yml`). The pinned tui, syntax and
  m31git commits build on it unchanged, each from one source (`deps.lock`).
- **`-ffp-contract=off`** on every C compile of m31 output (`scripts/build.sh`, `tests/test.sh`, `scripts/gen_keymap.sh`, `scripts/oracle.sh`, `bench/profile.sh`), as
  m31 0.15.0 builds its own programs: the C compiler may no longer fuse `a * b + c`, so float results are the same bits on aarch64 and Apple silicon as on x86-64.
  No golden output changed.
- **Perf budgets enforced**: `bench/budgets.toml` holds the limits of docs/NORTH-STAR.md section 7 (key to first byte p50 under 5 ms and p99 under 8 ms for
  single-cell actions at 80x24, under 150 bytes for a one-cell change, start-up under 60 ms on 1k lines, under 120 MB for 100k lines plus 1000 edits).
  `python3 bench/uxperf.py --m3d ./m3 --check-budgets` (`./dev budgets`) measures what they need and exits 1 on a missed or unmeasured budget; `--summary FILE`
  checks stored numbers, `--set ID=MAX` changes one limit. Three budgets are not met yet and are waived out loud with their baselines: held `j` writes 1595 bytes
  a frame (budget 200; fix m3-7), the idle runtime makes about 910 context switches a second (budget 30; m31-6, owned by the m31 C-parity plan), and
  start-up on 1k lines, met on a host with free memory (16 to 28 ms) but 50 to 70 ms under memory pressure for 0.32.1 and 0.32.2 alike, because 86 % of it
  is the kernel filling the runtime's 4 MiB green-thread table (budget 60 ms, baseline 60.5 ms; m31-5).
- **`bench/compare.py BASE NEW`** fails a number more than 10 % (and more than its noise floor) worse than the baseline. The floors (3 ms for a p50,
  4 ms for a p99, 60 ms for a bench step, 20 MB, 16 bytes) are what one binary measured against itself on the shared reference host (95th percentile over
  8 A/A pairs): first-byte p50s there are bimodal (1.7 or 6.4 ms for the same binary and key) and start-up moves between 16 and 70 ms with the host's state
  (86 % of it is kernel time, docs/PERF-ATTRIBUTION.md). New **`bench/ab.sh A B OUT`** runs two binaries interleaved to see smaller effects; **`bench/compare.py ratios BENCH`**
  checks the m3/nvim ratio guards in `bench/budgets.toml`. New **`.github/workflows/perf.yml`** builds m3 and runs those ratio guards weekly and on demand
  (absolute numbers on CI runners are noise). `bench/bench.py --editors m3,nvim` picks the editors. `tests/test_core.sh` checks both tools on the baseline,
  a missed budget and a regression.
- `bench/baseline/0.32.2.json`: the baseline of this release (m31 v0.15.0); `bench/compare.py` against 0.32.1 finds no regression. Interleaved A/B runs
  found no effect of the toolchain (0.32.2 source on m31 v0.14.2 against v0.15.0: median p50 ratio 1.00; 30 interleaved start-ups 16.0, 15.9 and 15.7 ms
  for 0.32.1, 0.32.2 on v0.14.2 and 0.32.2). The note in the file says what the first of the two runs flagged and why it is noise.
- `bench/bench.py` resolves a relative `--m3d` path before it runs the editors in the fixture directory (a relative path failed to start).
- Development loop: `./dev` (help, env, sdk, build, quick, gate, test, bench, uxperf, budgets, compare, ci-status) and `TOOLS.md`. `scripts/fetch_sdk.sh` fetches the m31 SDK that CI pins into the ignored `tmp/sdk/`; `tmp/` is git-ignored.
- `scripts/check_skips.sh LOG` fails a green test log that skipped coverage (the nvim oracle, pty or LSP parts); pyright and clangd skips are allow-listed. `tests/test_core.sh` checks it on `tests/fixtures/skipped.log`.
- `tests/test.sh` keeps its scratch outside any git work tree: with TMPDIR inside one (the `<repo>/tmp` convention, prepush's clone), the pty tests saw that outer repository (its branch in the status line, its files in the finder) and five parts failed. The scratch then goes to `$M3_TEST_SCRATCH` or `~/.cache/m3dit-test` and is removed on exit, together with what the oracles leave behind. m3 itself still ignores `GIT_CEILING_DIRECTORIES`.
- `scripts/prepush.sh` keeps the suite log as `$TMPDIR/m3-prepush.log` on success too, so the skip check can read it.
- Docs: `docs/NORTH-STAR.md` version 2 is the plan of record: the owner's answers (tree-sitter on grove behind a spike, 1.0 = every built-in feature plus a great plugin system, m31 changes in a separate plan), the queue 0.32.2 to 1.0.0 with a state per row, the perf targets, a numbered 1.0 bar of 16 checkable rows and the waivers. New `docs/DOGFOOD.md` (install, the row format, triage). `docs/DAILY-DRIVER.md` rewritten for 0.32.1; drift fixed in ROADMAP (tree-sitter no longer "never in scope", the old 1.0 bar marked superseded), CORE-STATUS, TREE-SITTER (section 7: the decision and the spike's gates); four review documents are marked as decision records. A note at the top of this file lists the versions without a tag and the tags without a section.
- `scripts/check_docs.py` fails on known kinds of doc drift and on a malformed NORTH-STAR queue or 1.0 bar; `tests/test_core.sh` runs it on the repository and on `tests/fixtures/docs_bad`, which must fail.
- Perf baseline and attribution (no editor change). `bench/baseline/0.32.1.json` is the baseline of record (uxperf at 80x24 and 200x60, bench against nvim and hx, the host), written by `./dev baseline` (`bench/baseline.py`). `bench/profile.sh` (`./dev profile`) profiles a hot path with a small `perf_event_open` sampler (`bench/perf_sampler.c`, no `perf` binary needed), counts allocations, RC calls and stack checks with a counting copy of the runtime (`bench/prof_counters.h`), and counts what the emitted C does per function (`anatomy`). `docs/PERF-ATTRIBUTION.md` answers where the time goes: not in `Result`/`Option` (under 1 % of the CPU on every path), but in three m3 algorithms (paste inserts line by line, the key storm rebuilds the view per key, the picker fade blends every cell with `math.sqrt`), in the m31 per-call costs (RC, `malloc`, checked accessors, stack checks) and in the runtime's startup and idle wakeups. It ranks the fixes for m3 (M8) and for m31. `docs/UX-PERF.md` has the measured 0.32.1 table; held `j` writes about ten times the bytes it did in 0.8.0 (a regression to fix). `bench/bench.py` gains `--json` and the `edits` case (100k lines + 1000 edits, peak memory); its README records the 0.32.1 run and that a step ending at 150 ms of silence under-counts silent work.

## 0.32.1

Fixes the CI of 0.32.0, which was red on all three platforms: `t_ext` declared its "wrong API" fixture with minor 9, which was the wrong one while the API was 0.8 and became the right one when 0.32.0 made it 0.9.
Tests only, no behaviour change.

- Every test that mentioned the API version now reads it: `t_ext` and `t_plugins` use `MED_ext.API_MAJOR`, `API_MINOR` and `API_VERSION` (the wrong-API fixture is `API_MINOR + 1`), the shell tests (`test_entry.sh`,
  `test_plugins.sh`, `core_only.sh`) get it from `api_version()` (read from `ext/MED_ext.m31`), and `plugins_pty.py` reads the same file. A bump of the API no longer needs an edit in any test; it needs the golden screen
  `plugins_list` re-recorded (`python3 tests/screen_pty.py ./m3 --record --only plugins_list`), which shows the version.
- `scripts/prepush.sh` prints the failed checks and keeps the whole log (`$TMPDIR/m3-prepush-failed.log`) when the suite fails; before, a failure scrolled off the last forty lines.
- `docs/TREE-SITTER.md`: the feasibility spike for tree-sitter (a requirement before 1.0 now; docs only, nothing vendored); NORTH-STAR and ROADMAP follow.

## 0.32.0

The plugin toolkit, extension API 0.9.0 (docs/EXTENSIONS.md 0.7, with a porting guide and "a floating plugin in 20 lines"; docs/TOOLKIT-ADOPTION.md ranks the shipped plugins by what a port would drop). Native m31, in the spirit of
nui.nvim, snacks.nvim and plenary.nvim, so that plugins stop rewriting the same code. Nothing visible changed for a user: no shipped plugin was ported (that is separate work, plugin by plugin, with the golden screens).

- **Floating windows**: `FloatSpec` (id, title, anchor, size in cells or percent, row/column, border none/single/double/rounded, layer, backdrop, focus, Escape closes) and the `Float` interface (`draw`, `did_key`, `did_tick`, `did_close`);
  `Ctx.float_open`, `float_close`, `float_focus`, `float_blur`, `float_title`, `is_float_open`, `is_float_focused`, and `float_toggle` (one key opens, focuses or closes). The host draws border, title and backdrop, clips the content to a
  `Canvas` (which gained `cursor(x, y)`), draws in ascending layer, gives the keys to the focused float (so `:` does not open the command line under a prompt), ticks every open float, and takes the floats of a switched-off plugin off the screen.
- **`ext/MED_ui.m31`**: `popup` (scrollable text), `prompt` (one line of input with a callback), `select` (a menu with a callback), `divide` and `stack` (a layout helper for floats side by side or stacked).
- **`ext/MED_util.m31`**: `Debounce`, `Throttle`, `Once`, counting the milliseconds a Tick hands over.
- Asked of m31 and not built here: path helpers, a monotonic clock readable from the plugin layer, a process runner with a timeout that is not tied to a pty (docs/EXTENSIONS.md).
- Plugins built for API 0.8 must be rebuilt. Migration: none for users.
- Tests: `t_floats` (popup, prompt, select, an own float, toggle, replace, layer, plugin off), `t_util`.
- `scripts/prepush.sh` (the gate: regenerate, lint, format, clean `git status`, the full suite from a clean clone) and the README section "Before you push".
- The roadmap order: 0.32 toolkit and terminal, 0.33 LSP navigation and installer, 0.34 project search and replace, 0.35 virtual text, 0.36 miller columns, 0.37 `:diffthis`, 0.38 the text-object registry (LSP ranges first); the owner dogfoods from here on.

## 0.31.1

Fixes the CI of 0.31.0: the git oracle (`tests/oracles/oracle_git.py`) still typed `<Space>ghb`; it types `ghb` now. Tests only, no behaviour change.

## 0.31.0

The hunk keys under one prefix, `gh` (docs/KEYMAP-AUDIT.md). `gh` is now only a prefix; the git plugin does the work through `:Hunk` (also usable by hand):

| key | does | `:Hunk` |
|---|---|---|
| `ghs` | stage the hunk under the cursor, or unstage it if it is staged (Visual: the hunks in the selected lines) | `toggle`, `range-toggle` |
| `ghr` | reset the hunk (Visual: the selected lines); undo with `u` | `reset`, `range-reset` |
| `ghS` | stage the whole buffer, or unstage it when nothing is left to stage | `toggle-buffer` |
| `ghR` | reset the buffer to the index; the command line `:Hunk reset-buffer` is typed and Enter confirms | `reset-buffer` |
| `ghd` | diff the hunk, as the inline preview | `diff` |
| `ghD` | diff the buffer against the index, in a scratch buffer (it moves to `:diffthis` when that lands) | `diff-buffer` |
| `ghb` | blame the line | (`:Git line`) |
| `ghl` | the hunks of the buffer in the generic list (`:l`, `]l`) | `list` |

Migration (breaking, on purpose):
- `gh{motion}` and `gH{motion}` (0.23.0) are gone, since `ghb` and `ghl` would have meant "the hunks from the cursor back a word" and "one character right". Select the lines and type `ghs` / `ghr`; `ih` / `ah` still select a hunk (`vihghs`). A lone `gH` answers with this advice, and `ghx` for any other third key is refused (`E492`).
- `<Space>ghs ghr ghp ghu ghb ghB` (the `default` profile) -> `ghs`, `ghr`, `ghd`, `ghs` (it toggles), `ghb`; the blame list of the buffer is `:Git blame`.
- `<Space>gB` (`nvim` and `legacy`, blame line) -> `ghb`. The other keys of those profiles (`<Space>gs gr gp gu`) are unchanged.
- `ghp` (preview) is `ghd`.
- Visual mode's `gh` (stage the selection) is `ghs`; `gH` is `ghr`.
- Tests: the git_pty scenario drives `ghs` twice, `ghd`, `ghl`, `ghr`, Visual `ghs`, `ghS`, `ghR` and Escape; the e2e scenario `git_signs_and_pickers` types `ghs`; `t_vi` checks the refusals; the golden screens that show the `g` prefix were re-recorded.

## 0.30.0

The keymap audit (docs/KEYMAP-AUDIT.md): prefer toggles and combined keys over paired keys; fewer keys with an obvious meaning. It changes the **`default` profile** only (and one m3-made
duplicate in `nvim`/`legacy`); vim motions, operators and the `[` `]` pairs are untouched. Any key can be rebound in the keymap file. Migration, one line per key (the keys after `<Space>`):

- `<Space>` `<Space>` (find files) -> `ff`.  `,` (buffers) -> `fb`.  `/` (project grep) -> `sg`.  `:` (commands) -> `sC` (or just `:`).
- `sh`, `sk` (help, keymaps) -> `?`.  `fG` (project grep) -> `sg`.  `sb` (lines of this buffer) -> `fg`.
- `sd`, `xx` (diagnostics) -> `Dd`.  `xX` (buffer diagnostics) -> `Db`.  `xQ`, `xL` (the list) -> `sq`.  The `x` group is gone from the `default` tree.
- `Dl` (diagnostic at the cursor) -> `cd`.  `Ds`, `cs` (symbols) -> `ss`.
- `bn`, `bp` (next, previous buffer) -> `]b`, `[b`.  `bl` (list buffers) -> `fb`.
- `ws`, `wv` (split) -> `-`, `|`.
- `gs`, `gf` (changed files) -> `gg`.
- `tt` -> `t`: one key opens a terminal (the `t` group is a single key now).
- `nvim` and `legacy`: `fk` (keymaps, an m3 extra) -> `fh`; every key from the owner's config is unchanged.
- No on/off key pairs for an option existed in the `default` tree, so no switch needed turning into a toggle; the `u` group already has one key per switch, and `e` (the file tree) opens and closes.
- Planned for the git milestone (0.31), decided here: `ghs` toggles stage and unstage for the hunk, and the hunk family becomes `ghs ghr ghS ghR ghd ghD ghb ghl` (docs/KEYMAP-AUDIT.md lists a collision of
  `ghb` and `ghl` with the `gh{motion}` operators that has to be settled first).
- Tests: the unit tests and the pty scenarios that typed a removed key use its replacement; the golden screens `command_palette`, `which_key_leader` and `keys_browser` were re-recorded.

## 0.29.0

The `terminal` plugin, and extension API 0.8.0. `:terminal` left the core: `Term`, the pty polling, the key forwarding and about 300 lines of `ui/MED_app.m31` and
`ui/MED_vt.m31` are `plugins/terminal/` (docs/EXTENSIONS.md 0.6). The host gained two services a plugin cannot build for itself, since a plugin may not import
`proc`: **ptys** (`Ctx.pty_open`, `pty_write`, `pty_read`, `is_pty_open`, `pty_exit_code`) and **panes** (`Ctx.pane_open`, `pane_set`, `pane_input`, `pane_busy`,
`pane_size` and `Registry.did_panes`). Nothing visible changed: `:terminal [command]`, the TERMINAL mode, `CTRL-\ CTRL-N`, `i a I A` and the exit message are as before.

- A `--no-plugins` build has no `:terminal` (E492); `:PluginDisable terminal` says it is switched off. `ui/MED_vt.m31` moved to `plugins/terminal/MEDX_terminal_vt.m31`.
- The default profile includes `terminal` (`plugins/profiles/default.txt`).
- Plugins built for API 0.7 must be rebuilt.
- Tests: the core_pty scenario `terminal_plugin`, the e2e scenario `terminal_pane`, `plugins/terminal/tests/t_vt.m31`; the golden screen `plugins_list` was re-recorded.
## 0.28.1

Fixes 0.28.0, whose CI run failed on Linux x86-64 (`screen_pty` `notify_toast`: the raw byte stream had about 340 more bytes than the golden).

- **The clipboard no longer starts a process per keystroke** (behaviour). With a clipboard tool present, 0.28.0 read the clipboard whenever a batch of keys held `p`, `P`, `"`, `+`, `*`, CTRL-R or `:`,
  also when those were letters typed in the command line or in Insert mode (`:Notify ... space ...` has a `p`), and wrote it after every key that yanked or deleted. Each cost a `sh` process
  and extra frames. Now a read happens only for keys that can read a register (`p P " + *` in Normal and Visual mode up to a `:` `/` `?`, CTRL-R anywhere), and a yank or delete is handed to the tool
  (or sent as OSC 52) on the next timer tick, or before a read, a paste or the exit, so the order is kept.
- **The pty tests no longer depend on the runner's clipboard.** `tests/e2e.py` (and so `core_pty.py`, `ext_pty.py` ...) and `bench/uxperf.py` (and so `screen_pty.py`, `anim_pty.py`) give every
  session a fake clipboard, a file in a temporary directory, and drop `DISPLAY` and `WAYLAND_DISPLAY`; a scenario that wants another setup passes its own `M3_CLIP_*`. `screen_pty`,
  `core_pty` and `anim_pty` pass under `env -i` with no `DISPLAY`, no `WAYLAND_DISPLAY` and no xclip, wl-copy, xsel or pbcopy on `PATH`.
- Migration: none.

## 0.28.0

Two owner decisions.

- **The system clipboard is the default.** `'clipboard'` is now `unnamedplus`, set as the option's default value, not by a key map: `yy`, `dd`, `x` and the other yanks and
  deletes into the unnamed register also go to the system clipboard, and `p` pastes from it. The tool is pbcopy / pbpaste, wl-clipboard, xclip or xsel
  (`M3_CLIP_COPY` / `M3_CLIP_PASTE` name others). With no tool, or when the tool fails (ssh, a container), the text goes to the terminal as OSC 52
  (`M3_NO_OSC52=1` turns that off; nothing over 100000 bytes is sent), and the unnamed register holds it: no error is ever shown.
  Migration: `:set noclipboard` (in the keymap file too) restores the editor-only unnamed register; `"+` and `"*` work as before. The oracle runs with no
  provider, so its cases are unaffected (a `doc` row in `tests/oracles/divergences.tsv`). `tests/test.sh` points the clipboard at a file so no run touches the real one.
  `:set noclipboard` is now accepted (it used to be E474 for this string option).
- **Surround and autopairs stay in the core** (no plugin extraction). Both are on by default; `:set nosurround` and `:set noautopairs` turn them off
  (the options already existed). Surround is `ys` `ds` `cs` and Visual `S`; autopairs closes brackets, closes quotes except after a word character, splits a pair on
  Enter and removes an empty pair on Backspace, in one undo step and one dot repeat. The 2,900 surround and autopairs oracle cases cover them.
  docs/CORE-AND-PLUGINS.md no longer plans their extraction.
- Tests: a `clipboard_is_the_default_register` pty scenario (a file as the clipboard), a plain yank sends OSC 52 when there is no tool, register-level checks in `t_register`,
  and a surround/autopairs switch test in `t_vi`.
- The terminal extraction is next (0.29.0).

## 0.27.0

The divergence audit, implemented (docs/DIVERGENCE-AUDIT.md section 8). m3 drops what it carried from vim for no clear reason and says so when you reach for it:
a removed command, key or option is **refused with a message that names what to write instead** (`E492: Not an editor command: lgrep is gone from m3; write ':grep'`,
`E518: Unknown option: swapfile (m3 has no swap file ...)`), never silently ignored. The reasons are in `engine/MED_removed.m31`.

Migration, one line each:
- **The `:c*` commands are gone** (`:cc :clist :cwindow :copen :cclose :cnext :cprevious :cNext :cfirst :clast`): use `:l`, `:lnext` (`:lnext 3` goes to row 3), `:lprev`, `:lfirst`, `:llast`. `:cdo` and `:cfdo` are now `:ldo` and `:lfdo`.
- **`:lgrep :lvimgrep :lmake`** are gone: write `:grep`, `:vimgrep`, `:make` (the same result).
- **Tag matches**: `:tselect :tjump :tnext :tprevious :tNext :trewind :tfirst :tlast` are gone. `:tag NAME` with several matches fills the generic list: `:lnext`, `:lprev`, `]l`, `:l`.
- **`:z`**, **`:first :rewind :last :wnext`**, and **`:append :insert :change`** are gone: scroll with `<C-f>` / `<C-b>` / `z<CR>`, use `:args` with `:next` / `:previous`, type `o` `O` `cc`.
- **Ex mode is gone** (`gQ`, `:visual`, `m3 -e`, `m3 -E`).
- **`g?` (rot13) and `gR` (Virtual Replace)** are gone: use a filter such as `!{motion}tr A-Za-z N-ZA-Mn-za-m`, and `R`.
- **`:s` and `:d`/`:y` print flags** `p # l` and the `:s` flag `r` are gone (`E488: Trailing characters`).
- **`'wrapmargin'`** is gone: use `'textwidth'`.
- **171 options that nothing read are refused** (326 before, 155 now): a `:set` line in a keymap or init file that names one reports `E518` with the reason and goes on with the next line. docs/OPTIONS.md lists the 155 that exist; `smoothscroll` alone is accepted and does nothing (m3 animates scrolling).
- **Options that now act**: `splitright` and `splitbelow` (both **default on** now: new windows open right and below, as before, instead of being ignored), `gdefault`, `timeoutlen` (the wait for a longer mapping), `pumheight`, `keywordprg` (`K` with no language server), `signcolumn` (`no`/`yes`/`auto`), `showtabline` (0/1/2).
- **Refused rather than made to act**: `ruler showmode showcmd cmdheight tildeop modifiable formatprg equalprg infercase copyindent preserveindent fixendofline scrolljump foldcolumn timeout ttimeout ttimeoutlen showmatch matchtime confirm shell` (each needs a feature m3 does not have; say which you want).
- `scripts/options_doc.py` also reads `ext/` and the plugins and ignores two-letter short names (it counted the key `sb` as the option `splitbelow`).
- Oracle: `tests/oracles/divergences.tsv` has the skip rows for the 5 removed behaviours with corpus cases (`g?`, `gR`, `:a :i :c`, `:z`, `wrapmargin`: about 450 cases, almost all of them `50_ex_z.txt`) and `doc` rows for the rest; `python3 scripts/divergences.py --check docs/CORE-STATUS.md` passes.
- Not changed, for you to decide: command-line completion still offers vim's own option and command names (`tests/oracles/gen_complete.lua` makes the list from nvim and the corpus compares it).

## 0.26.0

The divergence audit: tooling and a proposal. **No behaviour changed** in this release.

- **docs/DIVERGENCE-AUDIT.md** lists what m3 carries from vim and nvim (326 options, 241 ex command names, the vim keys, the behaviours), each with a verdict
  KEEP, DROP, CHANGE or IMPROVE, a one-line reason and, for the last three, the migration for someone coming from vim. It also proposes performance work
  (start-up, large files, undo memory, regex, redraw, input storms) with how to measure each. It is a proposal for the owner to veto; the DROP / CHANGE /
  IMPROVE items are implemented only after that, one small commit each, each with a migration line here.
- **`tests/oracles/divergences.tsv`** is the single source of the deliberate divergences from vim/nvim (id, vim behaviour, m3 behaviour, reason, how the oracle
  treats it, a selector). `tests/oracles/oracle_nvim.py` reads it: `skip` rows take the matching corpus cases out of the comparison (counted, listed with `-v`),
  `flip` rows expect them to differ. The eight `:l` / `:list` / `:g/pat/l` cases that sat in `known_divergences.txt` are now two `skip` rows.
- `scripts/divergences.py --write|--check docs/CORE-STATUS.md` generates the table "Deliberate divergences from vim/nvim"; `tests/test_core.sh` fails when it is stale.
- The oracle summary line now also says how many cases the tsv skipped.
- Found by the audit, not fixed yet: `scripts/options_doc.py` searches `engine/` and `ui/` only, so the plugin-read options (`treewidth`, `treehidden`,
  `treeglyphs`, `todohl`, `bufferline`, `gitsigns`) are listed as "stored only" in docs/OPTIONS.md.

## 0.25.0

The generic list, and extension API 0.7.0 (docs/LIST.md). The quickfix list is not a store of its own any more: it is the list named `quickfix` in a core
service of named lists, which the finder's `<C-q>`, `:grep` / `:vimgrep` / `:make`, LSP references and diagnostics, the git hunks and any plugin fill.
It follows the nox `nox-list` plugin, cut down to what the editor needs.

- **Commands**: `:l [NAME]`, `:list`, `:List` open a list in the finder (with its preview); `:lnext :lprev :lfirst :llast :lclear` (long forms `:ListNext
  :ListPrev :ListFirst :ListLast :ListClear`) walk and empty it. `:cc :clist :cwindow :copen :cnext :cprevious :cfirst :clast :cdo :cfdo` stay as thin aliases on the
  default list. `:lgrep` `:lvimgrep` `:lmake` fill the same list as `:grep` `:vimgrep` `:make`.
- **Keys**: `[l ]l` previous / next and `[L ]L` first / last row of the default list (the `bracketed` plugin). `<Space>sq`, `<Space>fq`, `<Space>xQ` and
  `<Space>xL` open the list (rebindable; the `nvim` profile keeps its keys).
- **Git**: `:Hunk list` puts the hunks of the buffer in the list.
- **Plugin API 0.7.0**: `Ctx.list_set`, `list_add`, `list_clear`, `list_open`. Plugins built for 0.6 are refused until rebuilt.
- **Migration** (breaking, on purpose):
  - `:l` and `:list` no longer print lines "as `:set list`" and ignore a range; they open the list. (`:set list` is unchanged.) Seven oracle cases are in
    `tests/oracles/known_divergences.txt` as intentional.
  - `[q ]q [Q ]Q` are gone, from the `bracketed` plugin and from docs/KEYMAP.md; they are unmapped. Use `]l [l ]L [L`, or map them back:
    `:nnoremap ]q :lnext<CR>`.
  - `:ll` is `:llast` here; `:lopen`, `:lwindow`, `:lolder`, `:lnewer` do not exist. There was no location list before, so nothing that worked stopped.
  - The finder's CTRL-Q footer says `^Q list`; the actions `picker:quickfix` and `picker:list` both open the list.
  - API: `Spec` defaults to minor 7; rebuild plugins.
- docs/CORE-STATUS.md has a new section, "Deliberate divergences from vim/nvim".

## 0.24.0

The `explorer` plugin, and extension API 0.6.0. The file tree sidebar left the core: `ui/MED_tree.m31` and about 600 lines of `ui/MED_app.m31` (layout, keys, mouse,
drawing, timer) are `plugins/explorer/`, over a docked-panel API (`Registry.did_panel`, `Canvas`, docs/PANEL-API.md). Nothing visible changed: the golden screens
`file_tree` and `git_tree_letters` are byte-identical. `:Neotree` / `:NeoTree` and `<Space>e` belong to the plugin; a `--no-plugins` build has none of them.
Also in this release: the toolchain moved to **m31 v0.14.2** (CI pin, block comments by `lint --fix`, the new `-emit-c` / `--out` / `-fmt` / `-lint` spellings),
tui 0.16.1, syntax 0.5.1 and m31git 0.30.1 (the m31git pin is a commit that has to be published: see docs/CORE-AND-PLUGINS.md).

## 0.23.0

Hunks, and committing from the editor (the git plugin; docs/KEYMAP-REVIEW.md section 13.2).

- **`gh{motion}` stages and `gH{motion}` resets the hunks a motion or text object covers** (`ghh` and `gHH` for the line, `ghih`, `gh}`, Visual `gh` / `gH`); the
  last hunk goes first, so the others stay where the diff said. They are engine operators that hand the rows to the git plugin (`:Hunk range-stage`,
  `:Hunk range-reset`, API `Ctx.operator_range`); in a build without the plugin they fail with E492. They shadow vim's Select-mode `gh` `gH`, which m3 never had.
- **`]H` `[H`** (`:Hunk last`, `:Hunk first`) jump to the last and first change; `ih` / `ah` are the hunk text objects in every profile.
- **`:Git commit MESSAGE`, `:Git pull`, `:Git push`, `:Git fetch`** run in the background and answer in the message line (`<Space>gc` types `:Git commit `, `<Space>gp` pulls,
  `<Space>gP` pushes, in `default`). `:Hunk stage-buffer` and `:Hunk reset-buffer` stage the whole buffer and put the index text back.
- **`nvim` profile**: his `<leader>hS hR hb hP`, and `hp` = hunk preview in a tracked buffer, else harpoon previous (K3).
- Tests: git_pty scenario `gh{motion}, gH{motion}, ]H [H, :Git commit` (with a local remote for push and pull).

## 0.22.0

**Key profiles are whole trees, and `default` has new sane IDE keys** (docs/KEYMAP-REVIEW.md B1, B2, B3, B5; the owner's decisions K1 to K12).
`:Profile minimal|default|nvim|legacy` (also `--profile NAME`, or the line `Profile NAME` first in the keymap file) replaces the leader tree and the
plugins' keys; it does not add to them. `default` is what a normal build starts in, `minimal` is bare vi (no leader, no plugin keys; a `--no-plugins` build
starts in it), `nvim` is the owner's keys (the `legacy` tree plus his maps; `:Profile default` takes them away), `legacy` is the tree of 0.21.0 and before.

Changed in `default` (use `:Profile legacy` to get the old key back; `docs/KEYMAP.md` lists every profile):

| was | now |
|---|---|
| `<Space>w` write | `<C-s>` writes; `<Space>w` is the windows group (`ws wv wd wo w=`) |
| `<Space>z` `o` `sc` `sv` `sh` `se` | `wd` `wo` `wd` `wv` `ws` `w=` (and `<Space>-` `<Space>\|` split) |
| `<Space>s` split / surround | search group (`sg sw sb sh sk sC so sm sd ss sq sp st`); surround rows `sa sd sr` are gone (`ys ds cs S` stay) |
| `<Space>n` new buffer, `R` reload | `<Space>fn`, `<Space>br`; `<Space>n` is the notification history |
| `<Space>bb` buffer picker, `ba` alternate | `bb` alternate; the picker is `<Space>,` and `fb` |
| `<Space>fg` live grep (project) | `fg` greps this buffer (the owner's meaning); the project is `fG`, `sg`, `/` |
| `fd fh fc fk fo fm fx fs fl fC ft fw fq` | `sb sh sC sk so sm sd ss sp uC st sw sq` |
| `<Space>gs gr gp gu` | hunks under `<Space>gh`: `ghs ghr ghp ghu`; `gB` blame line is `ghb`, `gm` is `ghB`, `gt` is `uG`; `gl` file log is `gL`, `gC` commit history is `gl`, `gc` remote branches fold into `gb`; new `gs` status, `gn` new branch, `gR` rename branch |
| `<Space>l ll ]] [[`, `<Space>x...` | `<Space>D` diagnostics (`Dd Db Dl Ds`), `cd`, and `]d [d`; `xx xX xQ xL` stay; `<Space>d` is kept free for debug |
| `<Space>ck` `ch` | `gK`, `uh` |
| `<Space>t` terminal | `<Space>tt` |
| `<Space>hd` harpoon remove | `<Space>hx` |
| `<Space>E` reveal in the tree | `<Space>e` reveals the current file |
| `[c ]c` hunks | `[h ]h` only (`[c ]c` belong to diff mode) |
| Visual `<` `>` | keep the selection |
| new | `<C-s>` write, `<C-h/j/k/l>` window focus, `<C-arrows>` resize, `gK` signature help |

Not done in this slice: `<Esc>` clearing the search highlight (`<Space>sn` does it), the toggles group `<Space>u` beyond `uh uC uG`, which-key hints
for the new home of an old key, and the planned features' keys (`gc` commit, `gp` pull, `gP` push, miller columns `<Space>E`, `gh{motion}` / `gH{motion}`).

### Which-key (also 0.22.0)

- **Which-key is core** (owner decision): `plugins/whichkey` is gone, the popup is part of the editor, `:set whichkey` / `:set nowhichkey` switch both the leader
  menu and the prefix help (before: the option switched only the prefix help), it is on in the `default` and `nvim` profiles and off in a bare
  `--no-plugins` build. `:PluginDisable whichkey` / `:PluginEnable whichkey` still work (they are `:set nowhichkey` / `:set whichkey`), so an old keymap file
  does not break. `t_whichkey` moved to `tests/`.

## 0.21.0

The `git` plugin, and extension API 0.5.0. The git gutter, the hunk commands and `:Git` left the core for `plugins/git/` (default
profile): no copy is left behind, `--no-plugins` has no git signs, no `:Hunk`, no `:Git` and no `<Space>gs` keys (the finder's
`<Space>gg gf gb gc gC` pickers stay: the finder is core).

- **API 0.5.0** (additive; `Spec` defaults to `0.5`, so every plugin was rebuilt, nothing else changed): `Ctx.set_signs`, `set_git_summary`,
  `set_hunk_spans`, `show_text`, `open_scratch`, `pick_list` (`PickEntry`), `change_count`, `run_in`, `has_signs`, `MODE_NORMAL`,
  `Registry.did_preview` (`PreviewFn`), `Sign`, `GitSummary`. Documented in docs/EXTENSIONS.md section 0.3, each used by `git`.
- `Tick` handlers now get the buffer number in their context.
- The git code is `plugins/git/MEDX_git*.m31` over `ext.MED_ext` and m31git only; where the library cannot read a repository it runs `git` through
  `Ctx.run_in`. The tree's status letters are `ui/MED_gitstatus.m31` (core). `:SignsGit` toggles the signs (`<Space>gt`), `:Git line` blames the
  cursor line (`<Space>gB`).
- docs/CORE-AND-PLUGINS.md: the table "What ships where" (core, default plugin, opt-in plugin, not planned, with the state of each and the
  three profiles `minimal`, `default`, `nvim`).
- Tests: the git unit tests, `oracle_git.py` (329 checks) and `git_pty.py` (a new scenario: the gutter, the branch, `:PluginDisable git`) moved or
  grew with the plugin (`plugins/git/tests/`).

## 0.20.0

The vi core, a profile of the owner's Neovim setup, and the two parity documents. The plugin-API extractions of
`docs/CORE-AND-PLUGINS.md` section 10 (surround, autopairs, git signs, explorer, terminal) were **not** done: the API stays 0.4.0 and the
seams are as that section describes them (`docs/NVIM-PARITY.md` says why).

- **Argument list**: `:args [FILE...]`, `:next [FILE...]`, `:Next`, `:previous`, `:first`, `:rewind`, `:last`, `:wnext`, `:argadd`, `:argdelete`,
  `:argdo`, `:windo`, `:tabdo`. The files on the command line are the list (`E163`/`E164`/`E165` as Vim). No glob.
- **Tags**: `:tag`, `:tselect`, `:tjump`, `:tnext`, `:tprevious`, `:trewind`, `:tlast`, `:pop`, `:tags`, CTRL-] and CTRL-T over the 'tags' option (ctags
  format), `m3 -t TAG`.
- **`:make`, `:grep`, `:vimgrep`** (and `:l` forms) fill the quickfix list from 'makeprg' / 'grepprg' output or by searching files.
- **Ex mode**: `gQ`, `m3 -e` (a plain `Q` stays nvim's: it replays the last recorded macro); `:visual` leaves. **`:append`, `:insert`, `:change`**, **`:file`**, **`:preserve`**.
- **Command line**: `-c CMD`, `+CMD`, `+N`, `+`, `-t TAG`, `-R`, `-r`, `-e`.
- **Options that act now**: 'wrapmargin', 'scroll', 'magic' (`nomagic`), 'paragraphs', 'sections' (nroff macros in `{ }` and `[[ ]]`).
- **Parity with the owner's Neovim**: `:Profile nvim` reproduces his options and the editor-behaviour keymaps (`H J K L` and `CTRL-H/J/K/L` move
  lines, `- _ > <` hunks, `<Space>b` buffers, ...); `:Formatter LANG CMD` and 'formatonsave' (conform.nvim's format on save through external
  commands, the language server as fallback); `:set pumkeys=blink` (Tab accepts, CTRL-J / CTRL-K move).
- **Docs**: `docs/NVIM-PARITY.md` (every plugin and map of his config, with a status), `docs/VI-CORE.md` (the POSIX vi/ex requirements, with a status).
- **Tests**: oracle corpora 118 and 119 (316 cases against nvim), `tests/t_vi.m31`, core_pty `vi_command_line_and_ex_mode`.

## 0.19.0

This release also carries the core-completeness work (section "Core" below). `session` becomes a plugin (API 0.4.0), project-wide replace arrives (`:cdo`, `:cfdo`, `:bufdo`), and the extractions that
cannot be done cleanly yet are written down with the exact API each one is missing (`docs/CORE-AND-PLUGINS.md` section 10).

- **`session` plugin** (`plugins/session/`): the cursor position of each file is put back when it is opened, the recent-files
  list (`<Space>fr`) is kept, and each file in front counts as a visit for the finder's frecency ordering. It was
  `App.note_state`, `remember_position`, `restore_position` and a one-second timer. The state files (`recent`, `positions` in
  `$XDG_STATE_HOME/m3`) are the same, so nothing is lost. Differences: a `Tick` handler (250 ms) notes the file and its row, a
  buffer left within 250 ms of its last cursor move keeps the previous row (closing a buffer and quitting still write it), and
  a cursor already moved by a restored `:Session` is not overwritten. `:Session` itself stays in the core.
- **`:cdo CMD`, `:cfdo CMD`, `:bufdo CMD`**: run an ex line at each quickfix entry, once for each file in the list (at its
  first entry), or in each listed buffer; the first line that fails ends the run; nothing is written (add `| update`). Put
  hits in the list with `<C-q>` in a finder list. `:windo`, `:argdo`, `:vimgrep` and `:grep` are still missing
  (`docs/DAILY-DRIVER.md`).
- **Extension API 0.4.0** (additive): `Ctx.global_state_lines`, `Ctx.did_set_global_state_lines`, `Ctx.note_visit`;
  `Ctx.set_cursor` now also remembers the display column, so `j` and `k` keep the column after a plugin's jump (the `todo`
  jump benefits too). `m3 --version` prints `(api 0.4.0; plugins: ...)`.
- `docs/CORE-AND-PLUGINS.md` section 10 records, for surround, autopairs, git, finder, explorer and terminal, what is in the
  core, how entangled it is (reference counts) and the API each plugin would need (an operator registry, an Insert-mode key hook,
  gutter signs and a text overlay, a docked panel, a pty service); nothing there needed a risky core refactor to be left
  as it is.
- Tests: `t_session_plugin`, `t_cdo`; the version strings follow the API.

### Core (the core-completeness work, formerly 0.17.1)

Every row of the plan's core scope was checked by running the binary
(`docs/CORE-STATUS.md`: 94 rows, 73 done and tested, the rest named), and the gaps found are closed. No plugin moved.

- **Data safety.** A recovery file per modified buffer (`<state>/recover/`), written when you have been quiet for 1.5 s and
  removed by `:w` and by a deliberate quit; after `kill -9` or a crash the next open says W325 and `:recover` loads the text
  (`:recover!` forgets it; option `recover`, on by default). CRLF files stay CRLF (a CRLF file edited with `A` used to gain a
  lone LF mid-line), a UTF-8 BOM stays, and a file that is not UTF-8 opens as Latin-1 and is written back as Latin-1 instead of
  being refused (`fileformat`, `fileencoding`, `bomb`; `:set ff=unix` converts; E513 when a character does not fit).
- **`:messages`** is a 200 line ring of every message and notice (`:messages clear`); it was a no-op.
- **`:autocmd` `:augroup` `:doautocmd`, `:command` / `:delcommand`, `:if` `:elseif` `:else` `:endif`** in sourced files and the
  keymap file, with `has()` `exists()` `executable()` `getenv()` in expressions (ROADMAP 24 and 25). Events: BufWritePre,
  BufWritePost, BufReadPost, BufNewFile, BufEnter, FileType, InsertEnter, InsertLeave, VimEnter, VimLeavePre. 43 corpus cases
  equal nvim.
- **Vim parity** (corpus 115 to 117, about 800 new cases against nvim 0.11.5): `:retab[!] [N]` (was missing), `\%V` and
  `\%'m` in patterns, `zf` in Visual, `d<C-v>w` (forced blockwise operators), the `:s///c` prompt's cursor column, the `"` mark,
  insert `<C-r><C-w>`. Known divergences that remain are listed with reasons in `tests/oracles/known_divergences.txt`.
- **Options.** 104 portable nvim options that were refused with E518 are accepted and stored; `docs/OPTIONS.md` is generated from
  the table and says which of the 324 act (ROADMAP 31). `:set fenc?`, `inccommand`, `wildignore`, `modelines` ... work.
- **Pickers and lists.** `:Registers`; `:cc N`, `:clist`, `:cwindow`.
- **Clipboard.** Without a clipboard tool (an ssh session, a bare container) a yank into `+` goes to the terminal as OSC 52;
  `M3_NO_OSC52=1` turns it off.
- **Command line.** `--clean` (no keymap file, no state, no session); `m3 DIR` opens the directory listing (it exited 1).
- **Performance.** A one-line 1 MB file opens in 0.45 s (1.7 s) and an idle editor on it uses 3 percent of a core (58 percent):
  the status line, the tick and every frame scanned the whole first line for a modeline and for TODO words. 5 MB: 6.4 s to 1.7 s.
  Start-up and typing latency on ordinary files are unchanged (0.22 s; 1000 characters in 0.15 s).
- `tests/core_pty.py` (in `tests/test_core.sh`): ten pty scenarios for the above; `scripts/options_doc.py --check` keeps
  `docs/OPTIONS.md` current.
- **Not fixed, and why** (docs/CORE-STATUS.md): the terminal stays raw after SIGTERM, SIGHUP or a trap (m31 has no signal
  handler or `on_trap`); `:w!` on a read-only file needs `fs.chmod` in the m31 stdlib; LSP document and workspace symbols,
  type definition and call hierarchy are not requested; `selection=exclusive`, `virtualedit=all`, `formatoptions` a and w are
  stored only; no location list; no help topics or man page; no `NO_COLOR` or screen reader mode.

## 0.18.0

Six features leave the core and become plugins on extension API 0.3.0, so that m3 is a daily editor whose parts can be
switched off, and one of them (`notify`) is new. The default build looks and behaves as 0.17.0 except where this list
says otherwise. `docs/DAILY-DRIVER.md` is the audit of what a daily user still misses.

- **Plugins** (each in `plugins/NAME/` with `plugin.txt`, `MEDX_NAME.m31`, a README and tests; all in the default profile;
  `bash scripts/build.sh --without NAME` and `--no-plugins` leave them out; `:PluginDisable NAME` at run time):
  - `bracketed`: `[b ]b [B ]B [q ]q [Q ]Q [t ]t [h ]h [c ]c [d ]d` as sixteen maps over ex commands. The core gained
    `:Hunk next|prev` and `:Lsp next_diag|prev_diag` for them; `App.did_bracketed` is gone.
  - `harpoon`: `:HarpoonAdd` `:HarpoonRemove` `:HarpoonMenu` `:HarpoonNext` `:HarpoonPrev` `:Harpoon N` and the same
    `<Space>h...` / `<Space>1..9` keys, over the same per-project state file (existing lists carry over).
  - `todo`: the TODO badge (a decorator), `:Todo`, `:Todo next|prev`, `<Space>ft`. `:Todo` is now the plugin's command.
  - `whichkey`: the leader and prefix popup is a plugin that decides when to show it (400 ms after the last key, as before);
    the key tree and the popup widget stay in the core.
  - `notify` (new): toast boxes in the top right corner for language server `window/showMessage` and for plugins, `:Notify`,
    `:Notifications` (history in the finder), `:NotifyClear`. The editor's own errors stay in the message line.
  - `statusline`: the branch, hunk counts, error and warning counts and server activity on the status line, and the buffer
    line. The core keeps mode, file, filetype and position, and the line of tab pages.
- **Extension API 0.3.0** (additive; `docs/EXTENSIONS.md` section 0.1 lists every addition and the plugin that uses it):
  `Spec.groups`, project and state-file helpers (`state_lines`, `did_set_state_lines`, `absolute_path`, `relative_path`,
  `open_file`, `say_later`), `pick_files`, `pick_lines`, `open_picker`, line decorations (`did_decorate`, `Span`),
  `set_jump_mark`, `is_flag_on`, the events `PendingKeys` and `Message` with `show_key_help`, `notify` and `set_toasts`,
  `Ctx.status()`, and the buffer line (`did_bar`). A plugin's map `desc` is its which-key label; plugin keys appear in `:Keys`, the
  command palette and `docs/KEYMAP.md`. `m3 --version` prints `(api 0.3.0; plugins: ...)`.
- **A `Tick` handler no longer redraws the screen every 250 ms**: only when a segment or the toasts changed, the buffer
  changed or the handler showed something. (Before, any `Tick` handler cost a frame every quarter second.)
- Differences you can see, all intended: the leader menu lists `+harpoon` and `1..9` after the core's groups (they come from
  the plugin, in registration order); `:Plugins` has a `notify` row; `:PluginDisable statusline` keeps the filetype on the
  status line (the filetype is the core's now); a TODO or FIXME is a plain comment, and `[b` an engine motion, in a
  `--no-plugins` build. `tests/golden/screens.json` was re-recorded for `which_key_leader`, `which_key_bracket`, `plugins_list`,
  `plugin_disable` and the new `notify_toast`; the other 45 scenarios are the 0.15.0 screens.
- Tests: `t_bracketed`, `t_harpoon`, `t_todo`, `t_whichkey`, `t_notify`, `t_statusline`; `tests/core_only.sh` checks the
  absence of each plugin's feature in the `--no-plugins` build; `tests/transparent_pty.py` has a notification-box surface;
  `tests/screen_pty.py --only ... --record` now updates only those scenarios.
- Start-up (median of 30 runs, interleaved, 1k-line file, `bench/bench.py`): 13.5 ms (0.17.0) and 14.4 to 15.0 ms (0.18.0);
  `m3 --version` 3.8 ms and 4.1 ms. About 1 ms is the seven plugins registering and the eager ones activating (their maps are
  parsed as ex lines); the lazy ones (`harpoon`, `notify`) cost a stub until used. Scrolling (`<C-d>` x200 on 20k lines):
  0.143 s and 0.147 s.

## 0.17.0

- **Transparent terminals.** `:set transparent` (also `m3 --transparent`, `M3_TRANSPARENT=1`, a theme's own
  `transparent = true`) draws every surface on the terminal's default background, so a translucent or blurred window
  shows the desktop through the finder, popups, which-key, completion menu and its documentation panel, listings,
  command-line menu, statusline, tab line, file tree and gutter. `:set transparent=popups` does it for popups and menus
  only. Interactive highlights keep an explicit background (selection, search, cursor line and column, colour column,
  the selected row of the finder and menus, the cursor); the statusline mode name and TODO keep their colour as text
  colour; reverse-video bars lose the reversal. One function, `MED_theme.transparent_style`, applies it to every scope
  in `Theme.style`, so no widget is patched and new features get it; the theme preview in `:theme` and the finder
  follows it. Off by default and then `--dump-sample` of all 14 themes at 16, 256 and 24 bits is byte-identical to
  0.15.0 (`tests/golden/dump_sample_0.15.0.txt`). `docs/TRANSPARENCY.md` has the audit of every surface, how to write a
  theme for it and the terminal settings.
- A theme file may say `transparent = true`, `false` or `"popups"`; a child theme inherits it. The `transparent` option
  (`"" auto | on | off | popups`) and `M3_TRANSPARENT` override it.
- The popup fade and the yank / jump flash no longer invent a background: while transparent the fade is dim for its first
  half, the flash is the highlight's own colour for its first half. (Before, even the `default` theme painted an RGB
  background on every faded cell for about 100 ms.)
- `tests/transparent_pty.py` (in `tests/test_transparent.sh`; skips without pyte): all 14 themes through `:theme NAME`
  after `:set transparent`, about 35 surfaces plus the completion popup, its documentation panel and hover through a
  scripted language server, every frame checked with pyte (a background only on highlight cells, in highlight colours),
  and under `nobg-NAME` themes the byte stream has no background colour at all.

## 0.16.0

The foundation of the core/plugins reorganisation (docs/CORE-AND-PLUGINS.md, owner decisions at its top; migration steps
S0, S1 and S2). Nothing a user sees changes: the default build reproduces the 0.15.0 screens and pty output byte for byte
(`tests/screen_pty.py`, 49 scenarios), the nvim oracle corpus (40,887 cases) is green, `bench/uxperf.py` bytes columns are
equal. Plugins are compiled in, never loaded: m31 compiles ahead of time.

- **Extension API 0.2.0.** `MED_ext` gains `Spec` (name, summary, API version, `requires`, `wants`, `triggers`, `maps`,
  `commands`), `Plugin` (`activate(api)`) and `did_plugin`. `register` only describes a plugin; after every module registered,
  the registry refuses a plugin whose `requires` is missing, installs command stubs, keys and waits from the data, and wakes
  the others at `Ready` in dependency order, or at the first trigger (an event, one of its commands, a file type), whose
  delivery its handlers then take part in. Handlers get ids, `is_once` and `did_unhook`; `did_group` labels key prefixes.
  A plugin built for `0.M.p` runs on host `0.M.q` for `p <= q`. The 0.1.0 event names are replaced by nox's, without
  aliases (`Startup` is `Ready`, `BufOpen` is `BufferOpen`, `BufWritePre` is `BufferWritePre` ...); `did_map` takes a `MapSpec`.
  `Ctx.editor` is deprecated (`scripts/check_plugins.sh` refuses it and the imports a plugin may not make). The 0.1.0
  `did_declare` form still works for third-party extensions. `docs/EXTENSIONS.md` section 0 describes it.
- **Build-time selection.** `plugins/profiles/{default,full,minimal}.txt` and `plugins/NAME/plugin.txt`;
  `scripts/build.sh --profile`, `--no-plugins` (the plugins tree is not linked into the build), `--plugins`, `--without`,
  `--plugin-dir` and the `M3_PROFILE`, `M3_NO_PLUGINS`, `M3_PLUGINS`, `M3_WITHOUT`, `M3_PLUGIN_DIR` variables;
  `scripts/plugins.sh` resolves and generates the registry. The checked-in `ext/MED_ext_enabled.m31` is the default
  profile's generated registry (a test checks it). The default profile holds `move`, the reference plugin (below).
- **`move` is the first plugin** (`plugins/move/`, step S2; the owner chose one plugin to test the API and the plugin system,
  all themes and every other feature stay in the core). Alt-j, Alt-k, Alt-h and Alt-l move or shift the line and the Visual
  selection as before: eight key maps of the new action `Action.Keys`, no code at run time; `App.did_alt_move` is gone. An Alt key
  still reaches the engine as Escape plus the key, unless a map of the mode starts with it (`<M-j>`), in which case the engine
  gets one key (`App.alt_key_of`); users can now map `<M-x>` keys in the keymap file too. `bash scripts/build.sh --without move`
  and `--no-plugins` build without it (no keys, no `:Plugins` row); `:PluginDisable move` switches it off at run time. A finished
  mapping closes its undo block at once (the modified flag and `u` agree with the screen). Plugin tests live in
  `plugins/NAME/tests/` and `tests/test.sh` sources them for the plugins of the default profile. One difference: the line moved
  through the map is not remembered in the `:` register.
- **`m3 --version`** prints `m3 VERSION (api 0.2.0; plugins: ...)` and `m3 --list-plugins` prints the compiled plugins;
  `:Plugins` lists them with their state under the core features' switches, and `:PluginDisable` / `:PluginEnable` switch
  a compiled plugin at run time (its keys are unmapped and mapped again).
- **`<Cmd>` mappings.** The keys of a mapping up to `<CR>` are an ex line that runs in the mode the key was typed in,
  without a command line, an echo or a history entry. A Visual selection and an Insert session stay (a `:normal` inside
  one runs as Normal commands), a count typed before is dropped, `<Esc>` cancels the line, and in operator-pending mode
  the operator applies from the cursor to where the line left it (characterwise exclusive). Corpus 63, 87 cases against nvim.
- **`<buffer>` mappings.** Each buffer has its own table, tried before the global one; `:unmap`, `:mapclear` and the listing
  take `<buffer>`. Corpus 64, 64 cases against nvim. `<expr>` is still refused (E474). Known divergences (with reasons) are in
  `tests/oracles/known_divergences.txt`: a `<Cmd>` mapping that does not end with `<CR>`, a `<nowait>` buffer map against a
  longer global one when both keys are queued at once, `<expr>`.
- **API maps in every mode.** `MapSpec` modes Normal, Visual, Insert, OperatorPending and Command run their command with
  `<Cmd>`; `Ctx.did_map` and `Ctx.did_unmap` set buffer-local maps for the buffer a handler runs for.
- The UI ex commands are data on the editor (`MED_cmdtab`, `Editor.ui_commands`) instead of a list rebuilt on every call.
- Measured against the 0.15.0 binary (`bench/uxperf.py`, 200x60, `bench/bench.py`), with `move` built in: with animation off
  534 per-key byte and frame counts are equal (`--env M3_NO_ANIM=1`), and so are the bytes per frame of a held `j`, `<C-d>` and
  `l` and of a resize; with animation on, the first frame of every action writes the same bytes and the animated actions
  (scrolling, the finder opening) vary by the frame boundaries run to run in both builds. Start-up on a 1k-line file: 0.0128
  and 0.0142 s (0.15.0) against 0.0121 and 0.0135 s, medians of 20 runs, interleaved.
- Tests: `tests/screen_pty.py` and `tests/golden/screens.json` (the UI oracle, recorded from 0.15.0 before anything else
  changed), `t_plugins`, `tests/test_plugins.sh` (generated registry, `plugin.txt` against the Spec, builds with the fixture
  plugins in `tests/fixtures/plugins`, `tests/plugins_pty.py`), `tests/core_only.sh` (the `--no-plugins` build),
  `scripts/check_plugins.sh`, `e2e.py` scenario `cmd_and_buffer_maps`.

## 0.15.0

Pins tui 0.15.0 (f7c9189; its CHANGELOG has 0.14.0 and 0.15.0) and m31git 0.30.0 (9bbced1, which pins the same tui).

- **The terminal's character widths are measured at start-up.** `Loop.run_with` writes one batch of cursor position report
  requests after the alternate screen is entered and reads what the terminal drew (box drawing, arrows, Greek and Cyrillic,
  the older emoji, a symbol with U+FE0F, a flag, a family, a combining letter, a Nerd Font glyph). A class measured as
  the library expects is diffed per cell with no forced rewrites (fewer bytes for the finder on rio, Alacritty and kitty);
  a class measured differently is laid out at the measured width. A terminal that never answers costs one wait of at most
  150 ms before the first frame and keeps the 0.14.0 policy; typed keys are not lost meanwhile. `TUI_WIDTH_PROBE=off`
  skips it.
- **Borders adapt.** On a terminal measured drawing box characters two columns wide (a CJK locale or an "ambiguous = wide"
  profile) the finder (and every other `Block`) is drawn in ASCII instead of breaking their columns.
  `TUI_BORDERS=ascii|unicode|auto` chooses (the environment variable wins over the measurement).
- **A faster renderer** (tui 0.15.0): the cell store is two integers per cell and the diff and full repaint write runs of
  certain-width characters in one pass; same bytes, several times faster (see tui's CHANGELOG; the uxperf numbers are in
  `docs/UX-PERF.md`).
- `tests/width_pty.py` (in `tests/test_finder.sh`; skips without pyte): the real `m3` on an emulator that answers cursor
  position reports: the probe is asked, box-wide terminals get ASCII borders and a screen equal to their repaint,
  `TUI_BORDERS` and `TUI_WIDTH_PROBE=off` are obeyed, a mute terminal's first frame waits for the budget and keeps the keys
  typed meanwhile.

## 0.14.0

Corruption in the fuzzy finder on real Macs: after typing in it (Space f f, p, o, m) pieces of earlier frames stayed
on the screen (a `7` left of a percentage, `xt` after a name, a name missing its first letter). Reproduced from the
unmodified 0.13.0 binary by `tests/finder_variants_pty.py` (below): 160 of 238 comparisons (34 steps on 7 terminals) failed on terminals that draw
a text emoji (`U+26A0 U+FE0F`), a keycap, halfwidth katakana with a dakuten, or an emoji newer than their tables with
another width than the library's. The cause was in tui's renderer; this release pins tui 0.13.0 (see its CHANGELOG:
autowrap off, uncertain-width rows written from the uncertain cell to their end, clusters written over blanks, full
frames that clear the screen, wider "uncertain" policy), m31git 0.29.0 (which pins the same tui) and:

- `should_scroll` is off. The hardware scroll (DECSTBM and line feeds) saved about 3 % of the bytes of a finder keystroke,
  cost more time than that saved, and trusts a terminal feature every frame depends on; diffs are enough.
- `tests/finder_variants_pty.py` (in `tests/test_finder.sh`): the finder's typing sequence, queries with emoji, keycaps,
  Devanagari, halfwidth katakana, Nerd Font and new-emoji names, selection moves and resizes, replayed on seven
  emulated terminals (pyte, which adds code points up as Terminal.app does, and six more width tables: ambiguous wide,
  private use wide, new emoji narrow, old pictographs narrow, jamo added up, regional indicators wide). After every
  step each terminal's screen must equal what a from-scratch repaint gives on that terminal.

## 0.13.0

Language intelligence completion: docs/ROADMAP.md items 15 to 17 (item 18, DAP, is not started).

- Item 17, semantic tokens: `textDocument/semanticTokens/full` (when the server announces or registers it, `full` and a
  legend) once the text has settled (not in Insert mode, at most every 400 ms), painted over the lexical highlighter as
  syntax classes, so every theme already colours them (`engine/MED_semtok.m31`; types and modifiers map to the
  `SYN_class` set: type-like to TYPE, functions to FUNCTION on a declaration else CALL, properties, enum members,
  keywords, comments, strings, numbers, operators, macros, decorators; variables and parameters keep the lexer's class,
  `readonly` ones become CONSTANT and `defaultLibrary` ones BUILTIN_VAR). A row whose text changed since the tokens were
  computed shows the lexer's colours until the next answer (so an edit never paints stale colours), UTF-16 columns are
  converted to bytes with the text the tokens were computed for. `:set nosemantictokens` stops the requests;
  `:Lsp tokens` reports the token under the cursor. Checked against nvim's own client with real clangd.
- Item 16, the protocol: incremental `didChange` when the server announces `textDocumentSync` change 2 (one ranged
  change per sync, found by comparing the text the server has with the buffer: common rows, then common characters;
  UTF-16 columns; checked by 400 random round trips); servers that announce 1 or nothing keep getting the whole
  text. Dynamic registration: `client/registerCapability` / `unregisterCapability` set and unset completion, hover,
  signature help, definition, references, rename, formatting, code action, inlay hint providers, the `didChange`
  sync kind and file watching (a registered capability is used like an announced one). `$/cancelRequest` for a
  request overtaken by a newer one of the same kind (hover, definition, references, ... and completion).
  `:set lspformat` formats a buffer through `textDocument/formatting` before it is written (`:w`, `:wq`, `:wa`; it
  waits up to 1.5 s, then writes anyway). Workspace edits: the client declares `documentChanges`, create / rename /
  delete operations and watched-file support; steps run in order, a text edit for another version of the document
  than the server was sent is refused (`applied: false` with a reason), a rename carries open buffers along, and the
  servers that registered for `workspace/didChangeWatchedFiles` are told about saved, created, renamed and deleted
  files (every file; the registered glob patterns are not matched).

- Completion popup that follows the cursor (item 15): `:set lspcomplete=auto` (default `manual`: CTRL-Space keeps
  opening the picker) shows the server's items under the word being typed, asked for after trigger characters and
  identifier characters (a 25 ms pause after the last key, so typing never waits for a server) and narrowed on every
  further key by `filterText` (same-case prefix, prefix, word start, substring, in-order letters; ties by the server's
  `sortText`; matched letters highlighted). `<Tab> <C-n> <Down>` and `<S-Tab> <C-p> <Up>` select (past the end nothing is
  selected, as in nvim's menu), `<C-y>` and `<CR>` on a selected row accept (`<CR>` on none is a line break), `<C-e>`
  closes, `<Esc>` closes and leaves Insert mode, a commit character accepts the selected row and is then typed.
  A documentation side panel (on the right, else on the left) shows `detail` and `documentation` of the selected item,
  fetched with `completionItem/resolve` after an 80 ms pause; accepting resolves first when it must (auto-import
  `additionalTextEdits`), applies the item's `textEdit` or `insertText`, and moves the cursor past edits made above it.
  Snippet items go through the snippet engine (tabstops, placeholders, choices). An outdated request is cancelled with
  `$/cancelRequest`; an `isIncomplete` list is asked for again as you type. Drawn with `ui.menu` / `ui.menu.selected` /
  `ui.picker.match` / `ui.popup`; every string is cleaned of control characters before it reaches a cell. New module
  `ui/MED_pum.m31`; `ui/MED_app.m31` has one delimited section. The client now declares completion capabilities
  (snippets, markdown documentation, resolve properties, label details, commit characters) at `initialize`.
- LSP client: `Server.await` (a response within a deadline, other messages kept for `poll`), `Server.cancel`,
  `map_point`, trigger and commit characters.
- Tests: `tests/t_pum.m31` (parsing, matching tiers, ranking, narrowing, selection, placement, drawing of hostile
  labels), `tests/lsp_pty.py` against `tests/fake_lsp_complete.py` (frame integrity against a from-scratch redraw,
  control characters, placement above the cursor, resize, cancel, resolve, snippets, additional edits) and, with
  `M3_LSP_REAL=1`, against real clangd and pyright with an nvim cross-check (`tests/oracle_lsp.py`); `tests/t_semtok.m31`, the `semantic_tokens` and `real_clangd_tokens` scenarios (nvim cross-check:
  `tests/oracle_tokens.py`).

## 0.12.0

Git in process: docs/ROADMAP.md items 12 to 14, decision D3 (m3 depends on `m31git`, github.com/qrazil/m31git, as a
pinned git dependency, v0.27.0). The git gutter, blame, hunk staging and the new `:Git` read commands no longer start a
`git` process; a repository the library cannot read goes to `git` as before.

- Dependencies: `deps` and `deps.lock` pin `m31git` v0.27.1 (`41be583`), `tui` v0.11.0 (`e156723`) and `syntax`
  (`e49e01c`), one source per name (m31 allows no more). Build cost of the library, measured with m31 v0.6.0 on tui
  v0.11.0 (clean `scripts/build.sh`, two runs each): binary 3,210,960 to 3,770,976 bytes (+17.4 percent; stripped
  2,703,232 to 3,174,336), build 54.5 / 54.2 s to 64.2 / 68.8 s (+12.2 s on the means). Under the thresholds set with
  D3 (30 percent size, 40 s), so the library is the default and there is no build switch. The tui change itself is
  from `0b132ce` (what 0.11.0 pinned) to v0.11.0, with no change in m3 beyond the pin.
- Gutter and `<Space>gB`: the base text (index, else HEAD) and the blame of a line are read from the object store
  (`ui/MED_gitlib.m31`: loose and packed objects, linked worktrees, SHA-256 repositories). A version 4 index, a missing
  object (partial clone) or a non-UTF-8 file falls back to `git show` / `git blame`. A line the buffer changed says
  "Not committed yet".
- `:Git log [FILE|%] [-L A,B]`, `:Git show [REV]`, `:Git diff [working|index|head]`, `:Git blame`: lists in the finder
  (with a `git show` preview from the library) for log and blame, scratch buffers for show and diff. `-L` follows first
  parents (`git log --first-parent -L`). Read only; the preview of every commit list, and `git:show`, use the library too.
  Keys: `<Space>gl` (log of the file), `gd`, `gm` (blame list), `gu` (unstage hunk).
- `:Hunk stage|reset|undo|preview`: `stage` writes the index in process (a new blob and an index entry with zeroed stat
  fields, so `git status` compares content), `undo` unstages the staged hunk under the cursor, `reset` and `preview` are
  the `<Space>gr` / `gp` actions. Staging no longer uses `git apply --unidiff-zero`, which put a pure addition in the wrong
  place when an earlier hunk had changed the line count (the patch's new-side line numbers are only a hint to git).
- Text objects `ih` (the rows of the hunk) and `ah` (the same plus the blank rows after it) in operator-pending and
  Visual mode. A removal-only hunk has no rows, so there is nothing to select.
- Fixed: resetting a hunk of lines appended at the end of the file trapped (`index out of range`) with the cursor past
  the last row.
- Tests: `tests/t_gitlib.m31` (60 checks of the pure parts), `tests/oracles/oracle_git.py` over `tests/t_gitlib_run.m31`
  (329 checks against real `git`: gutter base, blame, `log`, `log -L`, `show`, `diff` in three forms, twin repositories
  for hunk stage / reset / undo compared with `git add|restore|reset -p` on index, work tree, refs and status, `fsck`,
  a linked worktree, SHA-256, a version 4 index, a 100,000-line timing check), `tests/git_pty.py` (the commands in the
  real binary).
- Known limits: the index is rewritten without its extensions (`TREE`, `UNTR`; an index that needs one, such as a split
  index, is left to `git`), under `index.lock`; a locked or concurrently changed index is reported by `:Hunk stage`
  and nothing is written; a hunk is staged from the buffer, so a buffer that dropped
  its final newline stages the file's line ends as the index had them; `:Git show` of a merge shows the first-parent
  diff, not git's combined diff.

## 0.11.0

Editing depth: the 0.8.0 group of docs/ROADMAP.md (items 7 to 11) and the part of item 6 that 0.7.0 left, each checked
against `nvim --headless -u NONE` where nvim can answer. Nothing here changes a default except that `<S-Tab>` in Insert
mode types a Tab (as nvim) and that Tab can expand a snippet when you have written some.

- Session restore: the tab pages and the window layout come back (`m3` with no arguments, `:Session load`): the shape
  of each page, which file each window shows and where its cursor was, the page and window that were current. Session
  files are version 2 (version 1 files still load); sizes are shared out equally again.
- Folds: `foldmethod=marker` builds the same tree as nvim, jump levels (`{{{3`, `}}}2`) included (`foldnestmax` does not
  apply to markers); a fold's open or closed state survives an edit that moves its end; `3dd`, `2yy`, `3>>` over a closed
  fold count it as one line; `:set foldlevel=N` re-levels the folds even when N did not change; `foldlevelstart` sets
  `foldlevel` when a buffer is first shown. The cursor goes to the first line of a closed fold that ends the buffer only
  when lines were deleted. Corpus 110, 111, 113; `tests/oracles/oracle_folds.py` (the whole fold tree of random marker
  texts), `tests/t_autofold.m31`, `tests/t_foldstart.m31`.
- Soft wrap: `linebreak`, `breakat`, `showbreak`, `breakindent` and `breakindentopt` (`shift`, `min`, `sbr`) lay a wrapped
  line out as nvim does (`engine/MED_wrapmap.m31`), in scrolling, `gj gk g0 gm gM g$`, `j k |`, the mouse and the drawing;
  a double-width character that leaves the last cell empty gets nvim's `>` also without these options. `g0`, `gm` and
  `gM` leave the column they asked for as the wanted one. Corpus 112; `tests/t_wrapmap.m31` holds nvim's virtcol() tables
  and screen rows. New options `breakat`, `breakindentopt`.
- Snippets: the LSP / VS Code grammar with tabstops, placeholders (nested too), mirrors, choices, transforms and the
  variables (`engine/MED_snippet.m31`, `MED_snipops.m31`). `<Tab>` / `<S-Tab>` jump while a snippet is active, a
  placeholder is selected in Select mode (`SELECT` in the status line; a typed character replaces it); `snippets.json` and
  `snippets/LANGUAGE.json` next to the keymap file hold your own, expanded with `<Tab>` after the prefix; LSP completion
  items with snippets expand through the engine. `tests/oracles/oracle_snippet.py` (450 cases against nvim's
  `vim.snippet`), `tests/t_snippet.m31`, a pty scenario.
- `cgn` / `dgn` with `.`, counts and `nowrapscan` match nvim (corpus 109, nothing needed fixing).
- Tab pages: `:[N]tab split|vsplit|new|vnew [file]`; a count on `:tabnew`, `:tabedit`, `:tabnext`, `:tabclose`, `:tabonly`
  and `:tabmove` is a tab page number (`:0tabnew`, `:2tabnew`, `:$tab split`, `.`, `+N`, `-N`), where it was a line
  number; a click on a tab label shows that page. The window oracle skipped every case with a second tab page since
  nvim 0.11 (a check of the command line height was off by the tab line): fixed, 78 cases added, all match.
- Known differences from nvim are listed in `tests/oracles/known_divergences.txt`.

Extension API 0.1.0 (docs/EXTENSIONS.md). Off by default: with no extension built in the editor behaves as before.
Per decision D2 an extension is an m31 module compiled into the binary; there is no runtime loading.

- `ext/MED_ext.m31`: the API (events, commands, key mappings, statusline segments, buffer edits through
  `editor.change`, finder lists, background jobs, version check), its own semantic version (API 0.1.0, separate
  from the editor's), and the registry with dispatch and error isolation (`Err` is reported, three in a row switch
  an extension off; a trap is still fatal).
- `scripts/build.sh --ext NAME[,NAME] [--ext-dir DIR]` (or `$M3_EXT`, `ext/enabled.txt`) builds m3 with extensions;
  no name, no change to the build. `ext/MED_ext_enabled.m31` is the (empty) installer it replaces in a scratch tree.
- Sample extension `ext/MEDX_trim_whitespace.m31` (trim trailing blanks on write, `:TrimTrailing`); not built by default.
- Hooks in the editor: `Editor.user_commands` and `MED_ex.is_builtin_command` (engine), event dispatch in
  `ui/MED_app.m31` and three calls in `m3.m31`; each returns at once when nothing is registered.
- Tests: `tests/t_ext.m31`, `tests/ext_pty.py` (builds with and without the sample, `tests/test_ext.sh`).

## 0.10.0

The file finder: no corrupted borders, hints on the bottom edge, name-first ranking with a relevance and
frecency. The design, numbers and knobs are in docs/FINDER.md; needs tui 0.9.1.

- Drawing: a control character in a file name or in a previewed file (a tab, the CR of a CRLF file, an ESC
  sequence) was written to the terminal as it was and shifted or cleared whatever followed, the right border
  included; the library now draws its picture instead (tui `Buffer`). Emoji ZWJ sequences, flags and
  variation-selector emoji, which terminals draw at different widths, no longer move the rest of the row (tui
  `TUI_diff`: the cursor is placed again after one, the two columns after it are written again). Names are
  drawn one grapheme cluster at a time, so combining marks and flags survive. The preview expands tabs to the
  next stop of four, drops the CR of CRLF lines, cuts very long lines when the file is read, and reads the file
  again when it changes on disk. CTRL-L in a picker (and a focus-in report) writes the whole screen again.
- Key hints sit in the bottom border of the box as one dim row, by picker, cut to fit.
- Ranking (`ui/MED_fuzzy.m31`): the file name first: exact name, name without extension, name prefix, run in
  the name, tight subsequence of the name (or an initialism), subsequence of the path, scattered; inside a
  tier the fzf-style placement score, then the shorter path. `pom` lists `pom.xml`, `parent/pom.xml`, then
  `poxm.txt`, then `pxxxxxxoxxxxxxxx_fbdjdk_m`. A relevance percentage per row (`:set nofinderscore` hides it).
- Frecency (`ui/MED_frecency.m31`): per file a heat with a 14 day half life (`:set finderhalflife=N`),
  `$XDG_STATE_HOME/m3/frecency`, 2000 files at most, written atomically, nothing with `--keymap NONE`. It lifts
  a match inside its tier (a dim `*` marks frecent files) and orders the empty prompt.
- Speed: 100,000 paths rank in 25 to 50 ms for the first keystroke and less after it (a longer prompt only looks
  at what the shorter one matched); typing is ranked once per batch of keys.
- Tests: `tests/finder_pty.py` (hostile names and files, diff renderer against a full redraw after every key,
  resizes, ranking, frecency, clean run; skipped without pyte), `t_frecency.m31`, new cases in `t_fuzzy.m31` and
  `t_picker.m31`, renderer tests in tui; `bench/finder_bench.m31`.

## 0.8.0

Smooth, polished, never abrupt (docs/UX-PERF.md has the numbers; needs tui with the `feat/render` changes,
tui 0.9.0).

- Measurement first: `bench/uxperf.py` drives the real binary in a pty and reports key-to-first-byte and
  key-to-frame latency, bytes per frame, frames per second for a held key, the cost of a full redraw, 1 MB pastes
  and key storms, idle wakeups and a wrapped file. `tests/test.sh` runs it with `--check` (gross regressions only).
- Output: synchronized output (mode 2026, asked with DECRQM, silent when unsupported), one write per frame, scroll
  regions instead of rewriting a scrolled view, the cursor hidden while a frame is drawn.
- Animation (`:set animate`, `animatetime`, `animatescroll`, `animatefade`, `animateflash`; `--no-anim`,
  `$M3_NO_ANIM`, `TERM=dumb`): scrolling glides (`<C-d> <C-u> <C-f> <C-b> zt zz zb gg G`, search and distant jumps,
  the mouse wheel), a yank flashes, which-key and the pickers fade in. Never animated: one-line moves, macros, `.`,
  `:normal`, `:g`, pastes, queued input, an unfocused terminal, a slow terminal. A 16 ms ticker runs only while
  something moves; idle ticks drop to 4 a second.
- Polish: the terminal cursor takes a bar in Insert and the command line and an underline in Replace
  (`:set nocursorshape`), restored on exit; focus reports; `:set scrollbar` with click and drag; drag-select
  autoscroll with a speed ramp; the gutter only grows; the sign column is reserved while a language server runs; the
  picker's preview pane keeps its place.
- Tests: `tests/t_anim.m31` (scheduler, pacer, blends), `tests/anim_pty.py` (an animation never changes the final
  screen over 19 motion sequences, intermediate frames are consistent, kill switches), renderer golden-byte tests in tui.
- Engine: `replay_runs`, `yank_serial` and friends on the editor, for the front end only; new options.

## 0.7.0

Persistence, project settings and folds. The queue is in docs/ROADMAP.md.

- `undofile`: the undo tree is written to `~/.local/state/m3/undo/` on `:w` and read back when the file still holds
  the text it was saved for (a fingerprint of the buffer; a changed file drops the history). On by default in a normal
  run; `:set noundofile` in the keymap file turns it off. Own text format, tests/t_undofile.m31.
- `gq` and `gw` leave the `.` mark where nvim's format_lines does (corpus 107).
- `.editorconfig` (globs, indent_style, indent_size, tab_width, max_line_length, insert_final_newline,
  trim_trailing_whitespace) and `.m3.toml` (`[options]` and `[language.NAME]` tables of `:set` values) per buffer;
  new option `trimtrailing`. `end_of_line` and `charset` are read but not applied.
- Disk watch: an outside change to the unmodified active buffer is read again within a second (`autoread`),
  a modified one gets W12 once, a vanished file E211; `:checktime`. `autowriteall` writes modified buffers before
  `:e`, `:q` and closing, `autowrite` before CTRL-^; `autosave` N writes after N quiet seconds in Normal mode. `:e!`
  keeps the cursor line.
- Sessions: plain `m3` reopens the files the directory had at its last exit, with their cursors (`--no-session` and
  `-u NONE` start empty); `:Session save|load|delete|list NAME`. Window layout and tab pages are not restored yet.
- Folds: `foldmethod=indent` and `marker`, `foldlevel`, `foldminlines`, `foldnestmax`, `foldignore`, `foldmarker`,
  `zm zr zx zX`, `zR`/`zM` through `foldlevel`, `zc`/`za` turn `foldenable` on, `zj zk` and the new `[z ]z` as nvim's
  foldMoveTo, `{` and `}` skip closed folds, the cursor leaves a closed fold that ends the buffer. Corpus 108 (400
  cases against nvim); five marker cases with jump levels (`{{{3`) are in tests/oracles/pending.
  `zf zd zD zE` under indent and marker give an error instead of editing markers.

Known gaps and what is blocked: see the roadmap (snippets, linebreak, tab `:split`, m31git as a library).

## 0.5.0

Themes. The hard-wired mapping onto the terminal's 16 colours is gone; every colour the renderer draws now comes from a
theme, a Helix-format TOML file (`[palette]`, scope to style, `inherits`).

- Fourteen built-in themes compiled into the binary: `default` (a new dark theme, truecolor, transparent background),
  `default-light`, `term16-dark` / `term16-light` (the terminal's own 16 colours, used instead of the defaults on
  16-colour terminals), and the Helix ports of `tokyonight` (night), `nightfox`, `gruvbox-material` (dark, medium) and
  `-soft`, `gruvbox`, `catppuccin-mocha`, `onedark`, `nord`, `dracula`, `github-light`. Sources are `themes/*.toml`;
  `scripts/gen_themes.sh` embeds them in `ui/MED_theme_data.m31`.
- `:theme` (shows the current theme), `:theme NAME` and `:colorscheme NAME` switch at once; Tab completes names;
  `<Space>fC` is a picker that previews each theme as the selection moves and goes back on Esc; `--theme NAME`;
  `colorscheme NAME` in the startup file (`keymap.vim`). `:set background=light|dark` still moves between `default` and
  `default-light`. A bad theme is a message and the old theme stays.
- User themes: `~/.config/m3/themes/NAME.toml` (`$XDG_CONFIG_HOME`), shadowing or inheriting built-ins. All 154 themes
  of Helix 25.01 load.
- Scope lookup falls back by dotted prefix as in Helix, then through the names Helix themes do have for the scopes m3
  adds (`ui.statusline.visual`, `ui.which-key`, `ui.picker.*`, `search.match`, ...). All 25 `syntax` classes have a
  scope (`SYN_class.legacy`, the fold onto 12, is no longer used by the renderer). Statusline mode colours, git gutter,
  signs, which-key, picker, tab line, indent guides, cursor line, colour columns, selection, search, TODO highlight and
  the tree all go through scopes; a theme with `ui.background` paints the whole screen, one without leaves the
  terminal's background alone.
- Colours are written at the terminal's depth (truecolor, the 256 cube, or the nearest of 16).
- `m3 --dump-sample [--theme NAME] [--colors 16|256|true]` draws sample code in six languages, the theme picker and the
  which-key popup through the real renderer as ANSI text.
- `:source` now runs requests that a sourced file queues (`:theme` lines) before the next key.
- Tests: `tests/t_theme.m31` (parser, palettes, inheritance, fallback, depth, every built-in, user themes in a temporary
  XDG directory, bad themes, the commands, the picker, `--dump-sample`; it reads the renderer's source and fails when a
  built-in lacks a scope the renderer asks for), a pty scenario `themes` in `tests/e2e.py`.

Not done: underline colour and curl (the `tui` style has six attribute bits and no underline colour), blink and hidden
modifiers, diagnostic underlines in the text (only the sign column shows diagnostics), per-heading-level markdown
colours (the lexical highlighter has one heading class), a theme setting saved from the picker.

## 0.4.0

A round of queue items, each probed against nvim where the repo can.

- Tab pages: `:tabnew :tabedit :tabnext :tabprev :tabNext :tabfirst :tablast :tabclose :tabonly :tabmove :tabs`,
  `gt` / `gT`, `<C-w>T`, a tab line, a layout per page. `:q`, `:close` and `<C-w>c` on the last window of a page close
  the page.
- Command-line abbreviations (`:cabbrev :cnoreabbrev :cunabbrev :cabclear`); `:ab` is now Insert and command line;
  `:unabbreviate` arguments are not expanded; end-id and non-id left-hand sides are not recognised straight after
  punctuation (Insert mode too); `:ab` lists in nvim's format. Corpus 105.
- Windows follow nvim's frame model (see the README): halves, equalising after a split or close, 'winwidth',
  `:resize` and `<C-w> + - < > _ |` taking rows from the next windows first, terminal resizes shrinking the last
  window first, counts after `<C-w>`, `<C-w>x r R H J K L` as `win_exchange` / `win_rotate` / `win_totop`.
  `tests/oracles/oracle_windows.py` (115 cases plus random sequences) is part of `tests/test.sh`.
- LSP: signature help, inlay hints, `textDocument/didClose`; the scripted fake server grew the three methods.
- Marks, registers and macros, from a probe of 480 cases (corpus 106): `]'` `['` `` ]` `` `` [` ``, `]p [p ]P [P`,
  the expression register `"=` and `:put =`, `:let @A=`, `:let @"=`, the unnamed register reading register 0 before
  anything is written, the `.` mark and change list after put, join, linewise delete, shift, `:copy`, `:move`,
  `:s` over several lines, a character-wise multi-line delete, a block delete or insert and undo / redo (`g;` and
  `` `. `` land where nvim's do), the `<` and `>` marks after their lines are deleted, `E19` for a mark below the end.
- Git gutter: already in place (an in-repo diff against the index or HEAD blob; no `gitui` dependency needed); tests added
  for `]c` / `[c`, no repository and a 100000-line file.

- File-name completion sorts a directory by its name, not by the `/` after it (`next` before `next-2`).

Known gaps: text typed in one burst leaves `.` at its last character, nvim at its first (nvim's typeahead
batching); `gq` leaves `.` one line higher; resizing the only window, or a column that is the whole screen, does not
grow the command line as nvim does;
`:tab` as a modifier (`:tab split`), `:{N}tabnew` placement; inlay hints are drawn at the end of the line, not inline.

## 0.3.0

Chosen from probing the engine against nvim for gaps (a batch of 110 ad hoc daily-use cases; the failures became this
release) and from the 0.2.0 note that the renderer still folded the library's classes onto twelve.

- Insert-mode abbreviations (`:ab :iab :noreab :inoreab :unab :iunab :abc :iabc`), checked against nvim (corpus 104).
- `:let` variables (`g:` scope, `+= -= *= .=`) usable in `\=` and `:echo`; `\=` with a variable matched nvim.
- Richer highlighting: the renderer draws every class of the `syntax` library instead of folding onto twelve.
- `gw` keeps the cursor on blank text through a join and when nothing changes (it moved one column).
- A command that changes nothing (`x` on an empty line) no longer enters the change list or sets the `.` mark, so
  `g;` and `` `. `` match nvim.

Known gaps: abbreviations in the command line, non-id abbreviations expand only on `<Esc>`/`<CR>`/`CTRL-]`,
tab pages (`:tabnew`), `:ab` listing format, `gw` cursor after a re-wrap that moves it to another line.

## 0.2.0

Highlighting by the shared `syntax` library (see RENAMES.md).
