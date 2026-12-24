# sourced by tests/test.sh: plugins (docs/CORE-AND-PLUGINS.md 5.2, 7.4).
#
#   t_plugins (test_units.sh)   the registry: Spec checks, requires/wants order, eager and lazy activation, stubs,
#                               maps as data, the run-time switch, :Plugins and :PluginDisable in the App
#   generator                   ext/MED_ext_enabled.m31 equals `scripts/plugins.sh gen` of the default profile
#   plugin.txt                  every plugin of the default and full profiles is well formed, and `m3 --list-plugins`
#                               prints what its plugin.txt says (so the files and the m31 Spec cannot drift)
#   check_plugins.sh            the import and access rules (R2, R3) for plugins/ and the fixtures
#   selection                   --without refuses a plugin another one requires; --plugins adds requires
#   fixtures                    builds with the fixture plugins (tests/fixtures/plugins) and plugins_pty.py
#   mock plugins                a build with the mock big plugins and `plugins_pty.py --only mock_collab,opfixture,mock_ai,mock_dap,mock_remote`
#   core_only.sh                the --no-plugins build passes the core gate (with scripts/check_moved.sh --all)
#   t_check_moved.sh            check_moved.sh fails a wrong probe, a present removed path, a leak and a bad table
if [ ! -x "$WORK/m3" ]; then
    build m3 m3.m31
fi
fixtures=tests/fixtures/plugins

if out=$(bash scripts/plugins.sh gen $(bash scripts/plugins.sh resolve) 2>&1) && [ "$out" = "$(cat ext/MED_ext_enabled.m31)" ]; then
    note "ext/MED_ext_enabled.m31 is the default profile's registry"
else
    bad "ext/MED_ext_enabled.m31 differs from the generator (bash scripts/plugins.sh gen \$(bash scripts/plugins.sh resolve) > ext/MED_ext_enabled.m31)" "$(printf '%s\n' "$out" | head -5)"
fi

if out=$(bash scripts/plugins.sh check-files --profile full 2>&1 && bash scripts/plugins.sh check-files --plugin-dir "$fixtures" --plugins greeter 2>&1); then
    note "plugin.txt files are well formed"
else
    bad "plugin.txt" "$out"
fi

if out=$(bash scripts/check_plugins.sh 2>&1); then
    note "check_plugins.sh: $out"
else
    bad "check_plugins.sh" "$out"
fi

if [ -x "$WORK/m3" ]; then
    want=$(bash scripts/plugins.sh table)
    got=$("$WORK/m3" --list-plugins 2>&1)
    if [ "$got" = "$want" ]; then
        note "m3 --list-plugins equals the plugin.txt files of the default profile"
    else
        bad "m3 --list-plugins differs from plugin.txt" "want: $want" "got: $got"
    fi
fi

# selection rules (no build)
if out=$(bash scripts/plugins.sh resolve --plugin-dir "$fixtures" --plugins greeter 2>&1) && [ "$(printf '%s' "$out" | tr '\n' ' ')" = "plugins: added hello (required by greeter) hello greeter" ]; then
    note "--plugins adds what a plugin requires, in dependency order"
else
    bad "--plugins closure and order" "$out"
fi
if out=$(bash scripts/plugins.sh resolve --plugin-dir "$fixtures" --plugins greeter,hello --without hello 2>&1); then
    bad "--without a plugin that another requires is refused" "$out"
else
    case "$out" in *"requires hello"*) note "--without refuses a plugin that a kept one requires" ;; *) bad "--without refusal text" "$out" ;; esac
fi
all_plugins=$(bash scripts/plugins.sh resolve 2>/dev/null | tr '\n' ' ')
without_move=$(bash scripts/plugins.sh resolve --without move 2>/dev/null | tr '\n' ' ')
want_without_move=$(printf '%s\n' $all_plugins | grep -v '^move$' | tr '\n' ' ')
if [ "$without_move" = "$want_without_move" ] && [ -n "$all_plugins" ] && [ "$(bash scripts/plugins.sh resolve --no-plugins 2>&1)" = "" ] && [ "$(bash scripts/plugins.sh resolve --profile minimal 2>&1)" = "" ] && [ "$(bash scripts/plugins.sh resolve --plugins move 2>&1)" = "move" ]; then
    note "--without move drops move only; --no-plugins and the minimal profile are empty; --plugins move is move"
else
    bad "profile and selection of the move plugin" "without: $without_move" "want:    $want_without_move"
fi
if out=$(bash scripts/plugins.sh resolve --plugin-dir "$fixtures" --plugins nosuch 2>&1); then
    bad "an unknown plugin is refused" "$out"
else
    note "an unknown plugin is refused"
fi
if out=$(bash scripts/plugins.sh resolve --no-plugins --plugins x 2>&1); then
    bad "--no-plugins with --plugins is refused" "$out"
else
    note "--no-plugins and --plugins exclude each other"
fi

# the core-only build
if [ -f tests/core_only.sh ]; then
    if out=$(bash tests/core_only.sh "$WORK" 2>&1); then
        note "core_only.sh: $(printf '%s\n' "$out" | tail -1)"
    else
        bad "core_only.sh" "$(printf '%s\n' "$out" | tail -15)"
    fi
fi
# scripts/check_moved.sh fails what it should (a wrong probe, a removed path still there, a leak, a bad table)
if [ -f tests/t_check_moved.sh ] && [ -x "$WORK/m3" ] && [ -x "$WORK/m3-core" ]; then
    if out=$(bash tests/t_check_moved.sh "$WORK/m3" "$WORK/m3-core" 2>&1); then
        note "$(printf '%s\n' "$out" | tail -1)"
    else
        bad "t_check_moved.sh" "$(printf '%s\n' "$out" | grep -v '^ok ' | tail -15)"
    fi
fi

# builds with the fixture plugins
if LANGC="$LANGC" bash scripts/build.sh --plugin-dir "$fixtures" --plugins hello -o "$WORK/m3_hello" >"$WORK/m3_hello.log" 2>&1 \
    && LANGC="$LANGC" bash scripts/build.sh --plugin-dir "$fixtures" --plugins greeter -o "$WORK/m3_greeter" >"$WORK/m3_greeter.log" 2>&1; then
    if out=$("$WORK/m3_greeter" --version 2>&1) && [ "$out" = "m3 $(grep '^version ' deps | awk '{print $2}') (api $(api_version); plugins: hello greeter)" ]; then
        note "m3 --version names the api and the plugins: $out"
    else
        bad "m3 --version with plugins" "$out"
    fi
    want=$(bash scripts/plugins.sh table --plugin-dir "$fixtures" --plugins greeter)
    got=$("$WORK/m3_greeter" --list-plugins 2>&1)
    if [ "$got" = "$want" ]; then
        note "fixture m3 --list-plugins equals the fixture plugin.txt files"
    else
        bad "fixture --list-plugins" "want: $want" "got: $got"
    fi
    if out=$(python3 tests/plugins_pty.py "$WORK/m3_hello" "$WORK/m3_greeter" "$WORK/m3" 2>&1); then
        note "plugins_pty: $(printf '%s\n' "$out" | tail -1)"
    else
        bad "plugins_pty" "$(printf '%s\n' "$out" | tail -25)"
    fi
else
    bad "build with the fixture plugins" "$(grep -v '^warning' "$WORK/m3_hello.log" "$WORK/m3_greeter.log" 2>/dev/null | tail -8)"
fi

# the options a plugin declares are in the generated page (docs/EXTENSIONS.md 0.9)
if out=$(python3 scripts/options_doc.py --plugin-dir "$fixtures" --out "$WORK/OPTIONS.md" 2>&1) && grep -q '^| `mock_collab_site` | num | `1` | ' "$WORK/OPTIONS.md"; then
    note "options_doc.py lists a fixture plugin's options"
else
    bad "options_doc.py --plugin-dir" "$out"
fi

# what docs/PLUGIN-GUIDE.md shows of m31 stands word for word in a fixture plugin, which is built here
if out=$(python3 -I - docs/PLUGIN-GUIDE.md "$fixtures" 2>&1 <<'EOF'
import glob, re, sys
code = "\n".join(open(path).read() for path in glob.glob(sys.argv[2] + "/**/*.m31", recursive=True))
known = {line.strip() for line in code.split("\n")}
blocks = re.findall(r"^```m31\n(.*?)^```", open(sys.argv[1]).read(), re.S | re.M)
missing = [line for block in blocks for line in block.split("\n") if line.strip() not in known]
print("\n".join(missing) if missing else "%d examples" % len(blocks))
sys.exit(1 if missing or not blocks else 0)
EOF
); then
    note "docs/PLUGIN-GUIDE.md: $out are in the fixture plugins"
else
    bad "docs/PLUGIN-GUIDE.md shows code that no fixture plugin has" "$out"
fi

# the mock big plugins that prove the API (docs/EXTENSIONS.md 15)
# with the indent guides, which were in the core when the goldens of the marks were recorded
mocks=mock_collab,opfixture,mock_ai,mock_dap,mock_remote
if LANGC="$LANGC" bash scripts/build.sh --plugin-dir "$fixtures" --plugins "$mocks,guides" -o "$WORK/m3_mocks" >"$WORK/m3_mocks.log" 2>&1; then
    if out=$(python3 tests/plugins_pty.py --only "$mocks" --mocks "$WORK/m3_mocks" 2>&1); then
        note "mock plugins ($mocks): $(printf '%s\n' "$out" | tail -1)"
    else
        bad "mock plugins ($mocks)" "$(printf '%s\n' "$out" | tail -25)"
    fi
    if out=$(python3 tests/screen_pty.py "$WORK/m3_mocks" --mocks --raw --scratch "$WORK/mock-screens" 2>&1); then
        note "marks of plugins: $(printf '%s\n' "$out" | tail -1)"
    else
        bad "marks of plugins (screen_pty --mocks)" "$(printf '%s\n' "$out" | tail -25)"
    fi
else
    bad "build with the mock plugins" "$(grep -v '^warning' "$WORK/m3_mocks.log" | tail -8)"
fi
