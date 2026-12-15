# Dogfooding m3

The owner works in m3 for real from 0.32.2 on. This file is where what he hits is written down, so that it reaches the queue (docs/NORTH-STAR.md section 6) instead of being
remembered. A day without nvim is the goal of this protocol, not a gate for 1.0 (NORTH-STAR section 8).

## 1. Installing a release

Each release is installed side by side, and the old ones stay, so that going back is one command:

```sh
v=0.32.2                                              # the release to install
mkdir -p ~/.local/opt/m3dit/v$v
# unpack the release asset for this machine (or copy a local build of the tagged commit) into it, then:
ln -sfn ~/.local/opt/m3dit/v$v/m3 ~/.local/bin/m3
m3 --version                                           # prints: m3 0.32.2 (api ...; plugins: ...)
```

Going back: point `~/.local/bin/m3` at the previous `~/.local/opt/m3dit/vX.Y.Z/m3`. The state directory (`~/.local/state/m3`) is shared between versions; a release that
changes its layout says so in the CHANGELOG migration notes.

## 2. During the day

* Use m3 for everything nvim was used for: editing, the finder, git, the language servers of the day's projects, the terminal.
* Every time nvim is opened, or something in m3 is missing, wrong or slow, add a row to section 4 (one line is enough; the details can follow). Where nvim was opened, say why.
* Severity: **blocker** (the work could not be done in m3, or data was at risk), **gap** (a missing feature or key that nvim has and the work needed), **papercut** (it works, but
  is slower, uglier or more keys than it should be).
* A crash or a hang is always a blocker. Keep what is needed to reproduce it (the file, the keys, `m3 --version`, the terminal), and the recovery file if text was lost
  (`~/.local/state/m3/recover/`, docs/CORE-STATUS.md section D).

## 3. Triage (after each day, by whoever plans the next release)

* A **blocker** goes to the front of the queue: the next release fixes it, with a test that fails before the fix.
* A **gap** is checked against docs/NVIM-GAP.md: an accepted row is scheduled into 0.40.x (or earlier, if it is cheap), a declined row is answered with the reason, and a row
  that is not there yet is added for the owner's review.
* A **papercut** goes to the 0.41.0 polish audit unless it is cheap enough to fix on the spot.
* A row is closed by naming the commit and the tag that fixed it (`fixed abc1234 v0.33.0`), or by a reason (`refused: ...`, `duplicate of D7`). A row is never deleted.

## 4. Rows

| id | date | version | severity | what happened | state |
|---|---|---|---|---|---|

The state column is `open`, `scheduled vX.Y.Z`, `fixed <commit> <tag>` or `refused: reason`. Count the open blockers with
`grep -c -e '| blocker | .* | open |' -e '| blocker | .* | scheduled' docs/DOGFOOD.md` (0 before 1.0.0 is tagged).

## 5. Dogfood days

A day counts when the owner worked a full day in m3 and did not open nvim once. He says so; the day is recorded here with the version.

| date | version | nvim opened? | notes |
|---|---|---|---|
