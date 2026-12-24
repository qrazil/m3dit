# miller

Default plugin. Folders as columns, the job of mini.files: `<Space>E` or `:Miller [DIR]` opens one float with the folder above, this folder and what the
selected entry holds (a folder's entries, or the first lines of a file). It opens at the current file. In the `nvim` profile `<Space>e` opens it too; the
`legacy` profile has no key for it.

| key | what it does |
|---|---|
| `j k`, the arrows, `gg G`, `<C-d> <C-u>` | move |
| `l`, `<Right>` | into the folder; open the file, the columns stay |
| `L`, `<CR>` | the same, and close after a file |
| `h H`, `<Left>` | the folder above |
| `<BS>`, `@` | back to where it opened; the working directory |
| `gs`, `g.` | sort by time or by name; show or hide the dotfiles |
| `R`, `=` | read the disk again |
| `g?`, `q`, `<Esc>` | help; close |

* It browses and opens. Adding, renaming, copying and deleting files is the tree's (`:Neotree`).
* A box with fewer than 60 columns inside leaves the folder above out.
* Files over 1 MB and files that are not text are not previewed. The columns do not follow the disk by themselves: `R`.
* Icons come from the service `icon`; without a provider there are none.

`MEDX_miller_columns.m31` is the model, `MEDX_miller.m31` the float and its keys. The three columns are `MED_ui.ListView`s in the parts of one canvas.

Tests: `tests/t_miller.m31` (through the App), `tests/miller_pty.py` (a real m3 in a pty), the golden screens `miller_root` and `miller_narrow_60`.
