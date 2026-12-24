# lsp

Default plugin: the language server client. It was in the core until 0.36.0; keys and looks are the same.

| command | what it does |
|---|---|
| `:Lsp info` | the servers of this session, and the last words of one that ended |
| `:Lsp hover`, `signature`, `definition`, `references`, `action`, `format` | ask the server about the cursor (`K`, `gK` and `<C-s>` in Insert mode, `gd`, `grr`, `gra`) |
| `:Lsp rename NAME` | rename in every file (`grn` types the command); the files stay unsaved |
| `:Lsp line`, `next_diag`, `prev_diag`, `diagnostics`, `buffer_diagnostics` | the diagnostics: of this line, the next one, all of them in the finder |
| `:Lsp hints [on\|off]`, `:Lsp tokens`, `:Lsp complete` | inlay hints; the semantic token under the cursor; completions in the finder |
| `:Lsp server LANGUAGE COMMAND...`, `:Lsp start`, `:Lsp stop` | another command for a language; start and end the servers |
| `:LspInstall [NAME]`, `:LspInstallInfo`, `:LspUninstall NAME` | install a server for this user |
| `:Formatter LANGUAGE COMMAND` | a filter that runs before a write; the first of a language that is on `$PATH` and succeeds wins, `$FILE` is the file name |
| `:Symbols` | the declarations of this file, without a server |

| option | default | |
|---|---|---|
| `lsp` | on | start servers |
| `lspcomplete` | `manual` | `auto`: the completion popup follows the typing; `manual`: CTRL-Space opens a finder |
| `lspformat` | off | the server formats a buffer before it is written, when no `:Formatter` did |
| `lsp_maxfile` | 1572864 | no server for a file with more bytes (0: no limit) |
| `lsp_registry` | | another `servers.toml` for `:LspInstall` |

`semantictokens` (bool, on) is this plugin's; `formatonsave` is the editor's and is honoured.

## Which server runs

For a buffer's language, the first there is of: the command of `:Lsp server`, a server `:LspInstall` put there, the usual program on `$PATH`, the same in
Neovim's mason directory. It starts with the first such buffer and ends with the editor. A server that ended stays ended until `:Lsp start`.

## `:LspInstall`

`servers.toml` says what there is: version, address, SHA-256 for each system. To add or update one, edit it and run `bash plugins/lsp/gen_registry.sh`,
which puts it into the binary. A server is installed in `$XDG_DATA_HOME/m3/lsp/NAME` (`~/.local/share/m3/lsp`): it is fetched with `curl`, compared with the
checksum, unpacked in a directory beside, and renamed into place when its program is there; a failure leaves nothing. The editor takes keys meanwhile. It needs
`curl` and `tar`, `gzip` or `unzip`; `npm` and `go` packages have a fixed version, and those programs check what they fetch (npm runs no install scripts).

## For other plugins

Diagnostics are the service `diagnostics.summary` (`MED_service.diagnostics`). Snippets go to `MED_service.did_expand_snippet`; without a provider their
text goes in without tab stops.

Tests: `bash plugins/lsp/tests/test.sh` is sourced by `tests/test.sh`; see its header.
