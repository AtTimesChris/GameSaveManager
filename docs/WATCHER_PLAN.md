# PC watcher: how to build it (next feature, planned as 15.1.0)

Asked for by the user 2026-12-13 as the NEXT thing to build (TODO 255). Nothing of it exists yet. The Deck's `launchwatch` (14.8.17) is something else: it
belongs to one launch and ends with it.

## What it is for

A game opened straight from Steam, Quiver or an emulator's own window never passes through `launch`. Its save is then only noticed at the next backup or
Sync all, so the next emulator or recomp opens an older one (test 13e.5 failed for this reason). The watcher notices that such a program was closed and does
what `launch` does after a game: keep in step, then back up, then the NAS.

**What it cannot do:** fetch a newer save from the Deck BEFORE a game that was opened directly; the game is already reading its save then. Two answers:
fetch while nothing is open (below), and keep telling the user that the launch option (main menu > L) is the complete way.

## Decisions to ask the user first

1. May it start with Windows? Proposed: a shortcut in the user's own Startup folder (no administrator, removed by deleting it). Not a service, not a scheduled task.
2. May it fetch newer saves from the NAS while no game is open (at start, then every 30 minutes)? Only the safe cases, like `syncall --yes`.
3. A notice in the corner after each save, only for problems, or never?

## Design

- New file `pcwatch.py` with `run(sm, config, platform, args)`, command `pcwatch` (`--install`, `--remove`, `--status`, `--once` for tests). Add it to
  `PROGRAM_FILES` and to `FILES` in `tests/run_all.py`. Setting `PcWatch` (default off), appended at the END of `SETTING_ITEMS` and of More tools.
- Runs with `pythonw.exe` (no window). One per device: a lock file in `State/` holding its process number; a lock whose process is gone does not count.
- **Looking:** every 5 seconds one list of running program names through `ctypes` (`CreateToolhelp32Snapshot`). Not `tasklist`: it starts a program each time.
  It only compares names, reads no save while nothing happened, and must stay under 1 % of one core.
- **Which programs:** the `Process` names of `StepGroups`, of the Switch emulator entries and of the games in Games.json. The map is
  program -> step groups + games. Read again when Games.json changes.
- **A program closed:** wait `WaitAfterGameExitSeconds`, then until no program of the same group runs and the save files did not change for 10 seconds.
  Then start `savemanager.py` as a separate program: `instep --yes`, then `backup "<game>"` for every game whose save changed. A separate program, so a new
  version is used after an upgrade and a fault cannot stop the watcher.
- **Not twice:** when `launch` owns the game (its lock from `claim_launch`, matched by game), the watcher leaves it alone. The same lock keeps it and a
  backup by hand apart; it waits, it never breaks a lock that is in use.
- **An emulator left open for hours:** Lichii's window may stay open after the game was closed. While it is open `instep` copies nothing (rule of 15.0.0). When the
  save did not change for 5 minutes, only BACK UP (reading is safe); keep in step follows when it closes.
- **Launchers:** Longshot and Recompia start the game from their own launcher. Watch both names; the game ends when the last of them is gone.
- **Asking:** never by itself. What needs a choice goes to NEEDS YOU, plus a notice if the user wants one.
- **Upgrade:** it looks at the version in `savemanager.py` once a minute and starts itself again when it changed. The installer needs no change.
- **Log:** `PCWATCH started`, `PCWATCH <program> closed: <game> in step, backed up`, `PCWATCH problem: ...` in the program log; one line per event, nothing per look.
- **NAS away or slow:** the backup goes to the local folder as always; tried again by the next Sync all.

## Steps

1. 15.0.1 first: `launch` waits for the programs of the step group as well (Longshot, Recompia), and names for 0400486024DEC000 (Ocarina of Time),
   0400A3A01EE4C000 (Pokopia), 04007EF01F8AE000 (Fortune's Weave), so L finds them. This is needed by the watcher too.
2. `pcwatch.py` with the looking part replaceable (a function that returns names), so tests need no real program.
3. `--once` and the tests, then `--install` / `--remove`, status line in Status, settings, menus.
4. A week with only the log (setting `PcWatch: "log"`): compare what it would have done with what happened, then switch it on.

## Tests (`tests/test_1510.py`, synthetic names and folders only)

closed program -> in step and backed up once · two programs of a group, only after the last one · started through `launch`: left alone · save still changing:
waits · nothing changed: no backup · emulator open, save quiet: backup only · Games.json changed: new programs known · second watcher refuses · old lock ignored ·
new version: starts again · problem in one game: the others go on · choice needed: NEEDS YOU, nothing copied · removed: no shortcut, no process left.

By hand: save in Lichii opened directly, close it, open the recomp: it carries on. Task Manager: no visible load. Restart Windows: it runs.
