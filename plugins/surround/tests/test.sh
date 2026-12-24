# sourced by tests/test.sh when the surround plugin is in the default profile.
#
#   t_surround    the plugin through the App: every command, `.`, undo, prompts, several cursors, the switches, the leader keys
#
# The check against surround.vim itself is tests/oracles/corpus/88_ to 90_ (tests/test_engine.sh): t_oracle_run runs them with this
# plugin and skips them in a build without it.
unit t_surround plugins/surround/tests/t_surround.m31
