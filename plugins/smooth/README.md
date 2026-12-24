# smooth

The window glides to where a scroll ends, yanked text flashes, and which-key and the finder fade in. An animation is only ever the way to a state the editor
has reached already: the last frame is the editor's own, and typing never waits.

| option | default | what it does |
|---|---|---|
| `animate` | on | all of it (`:set noanimate`) |
| `animatescroll` | on | scrolling of two lines or more (`j` and `k` are instant) |
| `animatetime` | 100 | about how long a scroll takes, in ms |
| `animateflash` | on | the flash of a yank |
| `animatefade` | on | the fade of a popup, with 24-bit colour only |

Nothing moves with `m3 --no-anim`, `M3_NO_ANIM=1` or `TERM=dumb`, during a macro, `.`, `:normal` or `:g`, while more input waits, while the terminal is in the
background, or when the terminal takes too long to draw a frame (then there are fewer steps, or none).

API used (0.15.2): `Registry.did_animate` and `ext/MED_ext_frame.m31` (docs/EXTENSIONS.md 0.15), `MED_ext.new_kept_option`. `MEDX_smooth.m31` is the `Animator`,
`MEDX_smooth_motion.m31` the arithmetic (the ease-out, the pacer, the colour blends), given the time.

Turn it off: `:PluginDisable smooth`, `--without smooth`, `--no-plugins`. In the last two builds the options do not exist.

Tests: `tests/t_smooth_motion.m31`, `tests/t_smooth.m31`, `tests/smooth_pty.py` (19 key sequences end on the same screen with and without animation).
