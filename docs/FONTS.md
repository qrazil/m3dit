# Fonts and icons

m3 needs no special font. What it draws by itself is text, box-drawing lines and a few common symbols. File icons are the one thing that may need
more, so they are off by default.

    :set icons             choose by the terminal     (:set noicons turns them off)
    :set icons=nerd        a symbol for each language: needs a Nerd Font
    :set icons=unicode     a symbol for each group of files, from the common Unicode blocks
    :set icons=ascii       the same groups in plain ASCII characters

To keep the choice, put the line in the keymap file. The icons come from the bundled plugin `icons` (plugins/icons/README.md) and show in the file tree
and the finder.

## Which one to use

A program cannot ask a terminal which symbols its font has. `:set icons` therefore goes by what is known:

1. The locale (`LC_ALL`, else `LC_CTYPE`, else `LANG`) is set and is not UTF-8: `ascii`.
2. `TERM` or `TERM_PROGRAM` names kitty, Ghostty or WezTerm: `nerd`. These terminals have the symbols built in, whatever font is configured.
3. Otherwise: `unicode`.

If you have installed a Nerd Font in another terminal, say so with `:set icons=nerd`. Inside tmux the terminal's name may be hidden; set it there too.

## Boxes, question marks or cut symbols

* **A box or a question mark in place of a symbol**: the font has no such symbol. Use `:set icons=unicode`, or `ascii`.
* **Symbols cut in half or touching the name**: choose the "Mono" variant of the Nerd Font. m3 gives every icon one cell.
* **Over ssh** the font is the one of the terminal you sit at, not of the remote machine.

## Getting a Nerd Font

m3 does not install fonts. Download one from https://www.nerdfonts.com, install it as your system does, and select it in the terminal's settings; many
distributions and Homebrew package them. The code points m3 uses are those of Nerd Fonts 3.

The older option `:set treeglyphs` draws Nerd Font folder and file symbols in the file tree alone, without telling files apart; where an icon is shown it takes
their place.
