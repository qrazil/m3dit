# sourced by tests/test.sh: unit programs
for t in t_app t_autofold t_cdo t_list t_floats t_util t_ext t_ext_buf t_ext_ops t_ext_ranges t_ext_rpc t_ext_vtext t_foldstart t_buffer t_frecency t_fuzzy t_grep t_ignore t_key t_keymap t_lsp t_map t_multicursor t_picker t_plugins t_projconf t_pkgcfg t_pum t_semtok t_register t_session t_snippet t_sources t_surround t_syntax t_text t_theme t_undofile t_undorebase t_vi t_whichkey t_profile t_window t_wrapmap; do
    unit "$t"
done
