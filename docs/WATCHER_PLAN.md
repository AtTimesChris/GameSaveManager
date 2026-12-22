# PC watcher (15.1.0)

**Installed 2026-12-14 as 15.2.1**, one watcher: the overnight build (13 Dec, branch `overnight/2026-12-13`, described below; "What was built
differently" wins over the older text) merged with the 15.1.x line built on 14 Dec in `main`:
- 15.1.1: keep in step runs only when a save folder of the closed program's step groups changed (closing Lichii without playing ran it each time).
- 15.1.2: an icon by the clock (`Tray`: ctypes, its own thread; menu: open, log, stop, stop for good); notices through its balloon.
- 15.1.3: it restarts after an Upgrade (a refused try kept the mutex alive; `only_one` now closes it, `let_go` before the restart).
- 15.2.1: a start without a window counts as `--auto`, and a 15.1.x shortcut (no `--auto`, `PcWatch` never written) counts as on.
- 15.2.2: the check every minute uses the same rule (`watch_on`); 15.2.1 stopped a few seconds after its start on the user's PC.
The user installed it with `pcwatch --install` on 14 Dec (15.1.1) and tested Longshot -> Lichii -> Longshot (13g.2, 13g.3 passed).
The Deck's `launchwatch` (14.8.17) is something else: it belongs to one launch and ends with it.

## What it is for

A game opened straight from Steam, Quiver or an emulator's own window never passes through `launch`. Its save is then only noticed at the next backup or
Sync all, so the next emulator or recomp opens an older one (test 13e.5 failed for this reason). The watcher notices that such a program was closed and does
what `launch` does after a game: keep in step, then back up, then the NAS.

**What it cannot do:** fetch a newer save from the Deck BEFORE a game that was opened directly; the game is already reading its save then. Two answers:
fetch while nothing is open (below), and keep telling the user that the launch option (main menu > L) is the complete way.

## Decided by the user (2026-12-13)

1. It may start with Windows: a shortcut in the user's own Startup folder (no administrator, removed by deleting it). Not a service, not a scheduled task.
2. It may fetch newer saves from the NAS while no game is open. Only when just one side changed.
3. A notice in the corner only for problems and for saves that need a choice. Not after each save.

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

## What was built differently, and why (2026-12-13)

- **The setting is off until `--install` switches it on** (as in "Design"; the draft had it on). `--remove` switches it off. Windows starts `pcwatch --auto`, which ends when
  the setting is off. `pcwatch` typed by hand always runs, in its window, so it can be tried first.
- **A game without a `Process` name is never fetched:** nobody could tell that it is open. Sync all does those.
- **`launch` owns games, not programs:** a second game played in the same emulator window is backed up by the watcher. A launch of a recomp's own entry also covers
  the shared Switch entry (the draft did that work twice).
- **A backup by hand:** `save_turn` (a lock on `State/backup.turn` that the system itself gives back when a program ends). The watcher looks again later; a second
  backup by hand waits up to 10 minutes. Keep in step has its own turn. The launch lock could not be used: `launch` would have started without its save check.
- **Starting again after an upgrade** waits until the files stayed the same for a minute and no watched program is open. The old watcher gives its mutex back first.
- **A half-saved Games.json:** one notice, the games known before are still watched.
- `launch` waits only for linked programs that were not open before the game.
- A save file dated in the future no longer keeps a closed program waiting for ever: after 10 minutes it is backed up anyway (`STILL_WRITING`).

15.7.0: every half hour, with nothing open, it also sends backups that are only on this PC (`send_waiting`, through `sync`, each one tried once per run).

## The draft (`Testing/15.1.0/`, git-ignored, only on this PC)

| File | What |
|---|---|
| `pcwatch.py` | the watcher, complete: program list, sessions, quiet saves, fetch, notice, install / remove / status, one at a time (a Windows mutex) |
| `patch151.py` | makes the 15.1.0 `savemanager.py` and `CHANGES.txt` from 15.0.0 ones put in that folder (run from the project folder) |
| `savemanager.py`, `instep.py`, `CHANGES.txt` | the result of that patch |
| `test_1510.py` | 25 checks with an invented program list and clock |

State on 2026-12-13: 24 of 25 checks passed. The last one (11b) was wrong in the test itself: two invented saves had the same length and date, which the
fingerprint cache takes for one file; the test was corrected but NOT run again. The whole suite was never finished with the draft. Nothing was installed.

Different from the first plan, and why:
- One release 15.1.0 instead of 15.0.1 first: the launch part is small and shares the code (`step_groups_of`).
- The three games are NOT renamed. The folder on the NAS carries the name, so a rename would leave the backups and the Deck behind. `SWITCH_ALSO` holds names
  that are only searched and shown; L finds "Ocarina" and still writes `Switch - 0400486024DEC000`.
- One at a time by a Windows mutex, not by a lock file: nothing is left over after a crash or a restart.
- Fetching looks only at games whose NAS record was written by another device, then uses `pull_now`. A whole Sync all every 30 minutes would load the NAS
  (the first one took 9 minutes on 2026-12-12).
- A launcher and its game that close together are ONE session (the draft first backed up twice; fixed and tested).

## Steps when the user says "build it"

1. If 15.0.0 changed meanwhile: copy the new `savemanager.py`, `instep.py` and `CHANGES.txt` into `Testing/15.1.0/`, run `patch151.py`. It stops at the first place that
   does not fit any more.
2. Copy `test_1510.py` to `tests/`, add `"pcwatch.py"` to `FILES` in `tests/run_all.py`. Run that test, then the whole suite on a test build. Only go on at 0 failed.
3. `python -B -I tools/release.py --overlay <folder> --install`: package, tests, Upgrade, compare, tests again; stops at the first failure.
4. Try it by hand first, without the Windows start: `python savemanager.py pcwatch`, open and close a game, read the `PCWATCH` lines in the program log.
   Look at its load in Task Manager.
5. Ask the user, then `python savemanager.py pcwatch --install`. Run it in the user's own terminal: a program started inside the Claude app may get its own copy
   of AppData, and the shortcut would not be seen by Windows.
6. `docs/TESTING.md` (section 13g), `docs/testing_checks.json`, README, CLAUDE.md, COMMANDS.md, ARCHITECTURE.md, journal; commit and push.

Not built, could be added: a log-only week (`PcWatch: "log"`).

## Tests (`tests/test_1510.py` and `tests/test_1510_more.py`, synthetic names and folders only)

closed program -> in step and backed up once · two programs of a group, only after the last one · started through `launch`: left alone · save still changing:
waits · nothing changed: no backup · emulator open, save quiet: backup only · Games.json changed: new programs known · second watcher refuses · old lock ignored ·
new version: starts again · problem in one game: the others go on · choice needed: NEEDS YOU, nothing copied · removed: no shortcut, no process left.

By hand: save in Lichii opened directly, close it, open the recomp: it carries on. Task Manager: no visible load. Restart Windows: it runs.
