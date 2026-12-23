# PC watcher (15.1.0)

**Installed 2026-12-14 as 15.2.1**, one watcher: the overnight build (13 Dec, branch `overnight/2026-12-13`, described below; "What was built
differently" wins over the older text) merged with the 15.1.x line built on 14 Dec in `main`:
- 15.1.1: keep in step runs only when a save folder of the closed program's step groups changed (closing Lichii without playing ran it each time).
- 15.1.2: an icon by the clock (`Tray`: ctypes, its own thread; menu: open, log, stop, stop for good); notices through its balloon.
- 15.1.3: it restarts after an Upgrade (a refused try kept the mutex alive; `only_one` now closes it, `let_go` before the restart).
- 15.2.1: a start without a window counts as `--auto`, and a 15.1.x shortcut (no `--auto`, `PcWatch` never written) counts as on.
- 15.2.2: the check every minute uses the same rule (`watch_on`); 15.2.1 stopped a few seconds after its start on the user's PC.
The user installed it with `pcwatch --install` on 14 Dec (15.1.1) and tested Longshot -> Lichii -> Longshot (13g.2, 13g.3 passed).
The Deck has its own watcher since 2026-12-22 ("The Deck" below). Its `launchwatch` (14.8.17) is something else: it belongs to one launch and ends with it.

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

## The Deck (built 2026-12-22, TODO 322 and 323; not yet tried on a real Deck)

The same `Watcher`, with other hands:

| | PC | Deck |
|---|---|---|
| program list | Windows' own list | `/proc/<n>/cmdline` (`proc_programs`) |
| one at a time | a Windows mutex | `fcntl.flock` on `State/pcwatch.turn` |
| starts with | Startup shortcut, setting `PcWatch` | service `game-save-manager-watcher.service` of the user; enabled = on. `PcWatch` is shared by all devices, so it is not asked |
| new version / month | starts itself again | ends with code 75, `Restart=on-failure` starts it |
| notices | balloon of its icon | `sm.notify`; gaming mode may show none |
| fetching, sending what waits | every half hour | never; `launch` fetches, the timer of `sendwaiting.py` sends |

- **What counts as a program:** the first word of the command line, any word that ends in `.exe` (Proton), the script behind an interpreter. Not the
  15-character `comm`, and not other arguments: a folder called `eden` is not eden. Command lines with `savemanager.py` in them give no names (Steam's
  `reaper` line around our own `launch` names the game), but their numbers stay in the list: `launched()` compares the launch locks with them.
- **`launch` was ended with the game (323, both devices):** the lock still names a program that is gone. On the Deck its helper `launchwatch` is looked
  for in `/proc` (`launch_helper`): while it runs the backup is its work. No helper and the lock still there: the watcher backs up, then clears the lock.
  While `launch` is still saving, the watcher waits for its end, at most 30 minutes; other games of the same program do not wait.
- **A launcher that hands over:** `launch` on the Deck ends with the launcher. A save that changed after that belongs to the watcher.
- **`--remove`** writes `.stop` first; the service is then only disabled, so a backup that runs is finished. When the Deck is switched off, the
  watcher gets half a minute for the same reason (`KillMode=mixed`).
- **Problems** (a backup or keep in step that failed) stay in `State/<device>-pcwatch-problems.json` until the same thing works, on both devices.
  `--status` shows them; NEEDS YOU does too (`watcher_problems`).
- **Not done:** play time after a killed `launch` on the PC (`launchwatch` does it on the Deck); flatpak ids as program names (use the program's own name).

### Games the Deck's watcher cannot recognise (15.9.35)

`as_known` gives a watched emulator every name it has on Linux. `unseen` (every 10 minutes) backs up a save that differs from its last backup or fetch here and rested 5 minutes; a game never backed up here only when it changed
since the first start of a watcher (`State/<device>-watch-since.json`). It uses `backup --only-the-save`. After an emulator closes the games are read again. The log goes to the NAS from a thread of its own.

### Fetching on the Deck: how it was built (15.9.36), condition by condition of the list below

1 and 2: `something_open` = Steam's reaper, any emulator by any name, any Windows program, any watched program, `launch`. Nothing is fetched on the desktop: an open game
can have a name there that nobody knows (a native game, where Games.json holds the PC's name). The log says which mode the watcher sees ("gaming mode: ..."): to be checked on the real Deck.
3: no waiting after waking up (the user wants it soon); instead the same question once more right before the files are replaced (`GAME_OPENED` in `apply_restore`), when everything is on the Deck already, and before the other emulators and linked programs. 4: as on the PC.
5: `send_waiting` only while the timer is off. 6: `kept_by_steam`. 7: stays as it is; `newer_there` tells you when you start a game while a newer save is on the NAS. On by default, because the watcher itself is switched on
by the user. Cost: one small file for each game every half hour, nothing while a game is open or the Deck sleeps.

### Fetching on the Deck: what a safe one would need

Without it a game started without `launch` can open an older save. Then both devices have changed, and the backup keeps both and asks (nothing is lost). To
fetch while nothing is open, all of this must hold:
1. **Every game with a save on the Deck is recognised while it runs.** Today a game without a `Process` name is invisible, and a wrong name looks the same as
   "not open". A name should count only after the watcher has seen it open and close once on this device.
2. **"Nothing is open" also from Steam's side:** no `reaper SteamLaunch AppId=...` in `/proc`. That covers unknown games started by Steam, not emulators started on the desktop.
3. **No game may start during the copy.** The PC looks again before each game's fetch, and a small gap stays. On the Deck a game can be started seconds after
   waking up, which is also when the first fetch would run: wait some minutes after waking, and look again just before the files are replaced.
4. **The PC's rules as they are:** only when one side changed, through `pull_now` and `save_turn("backup")`, a refused copy not tried again, the old save kept first.
5. **`send_waiting` taken out of `fetch()`**, or the timer of `sendwaiting.py` would do the same work twice.
6. **Steam Cloud:** a game that Steam syncs itself must be left out, or two programs replace the same save.
7. A sleeping Deck fetches nothing. So "played on the PC, woke the Deck, started at once" stays unsafe whatever the watcher does.

### What a thin Decky plugin could add later

Point 7 needs something that knows *before* the game starts. A plugin could be only a window on this program:
- show `status --json` in the side menu (watcher, waiting backups, problems, NEEDS YOU);
- a "Back up now" button that runs `savemanager.py backup "<game>"`;
- pass on Steam's own start and stop events. The stop event gives the watcher the exact moment and the game (by AppId), also for games without a program name.
  The start event could run the check that `launch` does now. Whether a plugin can hold the game back until that is done must be tried first; if it cannot,
  the start event only warns ("the PC has a newer save") and the launch option stays necessary for a fetch.

Only with a start event that can wait could the launch options go. Everything that touches saves stays in Python here, so a Steam update that breaks the plugin
costs the buttons and not the backups. Open: it hangs on Steam's undocumented interface, needs a JavaScript tool chain, and Decky 4.0 (2026-12-16) is still settling.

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

## Launch hands over (15.9.1, setting `LaunchHandsOver`, PC only)

Why: Steam shows a game as running until `launch` has backed it up and uploaded it (30 seconds and more), as if "Exit game" does not work. How: after the game `launch` writes
`State/<device>-launch-<game>.note` (its number, times, what is left to do) and waits up to 12 seconds. The watcher renames the note to `.taken`: that is its answer, and `launch` ends.
The watcher starts the work when that `launch` has ended and the note is still there; after three stops halfway it gives up and says so. No answer: `launch` deletes the note and does
the work itself. Both reaching at the same moment: Windows may let both calls succeed, then the note is gone and it is launch's work. The watcher announces that it can do this
(`"takes": ["launch"]` in its sign of life), so an older watcher is never asked. The Deck could do the same later: there `launchwatch` already backs up when Steam ends `launch`.
