# Session Handoff archive — Game Save Manager

Journal entries before 2026-12-22, newest first (moved out of `SessionHandoff.md` on 2026-12-14 and 2026-12-23). Not normally read.

### 2026-12-16 04:00 — 15.6.0: memory cards and Ocarina read, odd copies explained, token rights

**What was done**
- `memcards.py`: PS1, PS2 and GameCube cards game by game (time, percent, level from the save's name; hearts in two Zelda games). Ocarina (Switch 2, Longshot) and
  Tears of the Kingdom from `progress.sav`. Real library: 340 fine, 1 further elsewhere (two cards only on the NAS), 1 not sure (PCSX2_Full reads the same).
- Odd Deck copies (read only): "Sparks of Hope" 12/12/26 22:43 = Axiom Verge, identical to its NAS copy; "Echoes" 11/12/26 21:39 = Echoes' save.meta + Fire Emblem
  Three Houses + Pokemon Brilliant Diamond; every file is also kept under its right game (or in another Echoes version, for save.meta).
- RomM.json and Backups/RomM: only the user's account (`romm.only_yours`). Old script to `tools/old/`.
- Public repo: the user's Steam account number was in `tests/test_1550.py` (15.5.0) and the handoff archive; taken out, test_public_repo now looks for it.

**Decisions made**
- A card is never "further" while another game on it differs and cannot be read. Cards are always "probably".
- What an entry leaves out (`Exclude`) is left out of its older backups too when comparing.

**Open threads**
- The Steam account number stays in the git history (removing it needs a rewritten history and a force push; not done).
- Not read: the games listed in SAVE_FORMATS ("Only compared, not read").

**Errors**
- 15.5.0 ranked an Echoes save from the opening (20 hearts) above the real one (11). Fixed.
- AutoTester 13n.1 failed once: versions left by other steps; the step no longer depends on them.

### 2026-12-16 01:50 — 15.5.0: the furthest save, one comparison screen, review of security and speed, root folder

**What was done**
- `saveread.py`: `furthest` (all games / one game and choose), 11 exact readers and 2 general rules. Real library (reads only, 2 minutes): 337 games fine, 5 with
  copies that cannot be read (3 whole-emulator entries, Longshot, Zelda Ocarina Switch 2), 2 conflict copies of something else. 15 saves here can be read.
- One comparison (`sm.compare_lines`) in Restore, changed on both devices, keep in step, furthest; normal menus and gaming mode.
- Review, fixed: RomM token followed redirects; no limit on a RomM zip; RomM.json readable by all on the Deck; bundle kept host names and Steam ids; no check for
  room before a backup; a package could not be compared between devices (package code). RomM list 151 s -> 24 s.
- Root: three "- Example" files to `examples/`. Tests run four at a time.

**Decisions made**
- Program files stay in the root: the Deck's 14.8.21 installer takes plain file names only and would leave a moved module out; shortcuts and the watcher use the root.
- Choosing is always the user's: nothing is replaced by `furthest` on its own.

**Open threads**
- RomM.json on Windows is readable by every account of this PC (the folder's own rights): changing rights there needs the user's yes. RomM is used over http.
- The package code is shown, not enforced. Not a full line-by-line review of `savemanager.py`; splitting it (TODO 306) not started.
- Readers wanted: Ocarina Switch 2 / Longshot (`progress.sav`), memory cards (PS1, PS2, GameCube).

**Errors**
- None installed. Found by looking at real saves: hearts in Echoes are one byte (read 267 instead of 11).

### 2026-12-16 00:45 — 15.4.1 to 15.4.3: Big Picture Stop/Start, RomM folder saves, 16 names, full test notes

**What was done**
- Big Picture "Stop" -> "Start": Steam writes `steam_appid.txt` into this folder and misreads it at the next start (wrong app id in `gameprocess_log.txt`).
  The program removes it at every start. Proven with three starts through Steam in desktop mode.
- From Steam on Windows the .bat opens `conhost.exe` (Steam gave the controller its desktop layout in every Big Picture run so far).
- RomM: `content_hash` of a zip is made from its contents: `zip_fingerprint`. Real `romm list`: 88 in step, 1 really changed.
- Link question: typed numbers are linked now (the user had typed 1 2 3 and got 0 links). 16 Switch names. Two handoff notes: "No watcher for this launch" reworded.
- `docs/TEST_NOTES.md` from `docs/test_notes.json` (`tools/test_notes.py`): what, why, expected, happened. The five on-screen tests pass.

**Decisions made**
- The user: yes to removing steam_appid.txt; yes to both RomM fixes; test notes always complete; commit and push once the tests pass.

**Open threads**
- The controller in Big Picture is not proven (13l.2). If it still fails: look for "OnFocusWindowChanged to game window" in Steam's `controller_ui.txt`.
- The three RomM games are still not linked (13l.4). RomM timed out three times around 00:15-00:30, then answered: cause not known.

**Errors**
- 15.4.1 and 15.4.2 were installed with half a fix: the number in the file is negative after a right start. 15.4.2 was built on a wrong guess (Steam writing later).
- test_1530 used a now named ID; on-screen step 13k.2 counted menu lines wrong. Both tests corrected.

### 2026-12-15 19:10 — The recomps moved to Quiver Launcher: paths repointed

**What was done**
- `D:\Games\Recomp2` is gone (moved by the user). 22 paths in Games.json and 7 Steam shortcuts now point at `D:\Quiver Launcher` (`docs/DATA_CHANGES.md`).
  Checked after: every new path exists, nothing else in Games.json changed, Steam runs again. No game was started, no backup or sync run.

**Decisions made**
- The user's yes: Games.json and Steam, the certain matches only. A one-off script did it, no program code changed.

**Open threads**
- 19:18: the other six recomp shortcuts fixed too, straight to the game's program (the user: recomps never through Quiver, for the controller). Six other games
  are gone from their folder: deleted by the user, who keeps their shortcuts and entries for a later download: never offer to remove them.
- SMM2 and Astro Bot start directly now too (they went through QuiverLauncher.exe).
- Lost Odyssey from Steam worked (19:10: 45 s, backup checked, NAS the same). The line "No watcher for this launch (only used on the Deck)" reads as if the PC
  watcher were off: it is the Deck's helper. Reword it in the next version (`start_launch_watcher`).
- 11 Windows shortcuts (desktop, Start menu) still point at Recomp2. Vandal Hearts' `saves` folder is empty.
- Idea: TODO 310, find and fix moved games.

**Errors**
- None in the change. `quiver --fix` is not good enough for a move (TODO 310).

### 2026-12-15 12:30 — 15.4.0: the full menu with the controller, one table of game IDs, RomM by name, the watcher's last saves

**What was done**
- Gaming mode: `ask()` goes to `big_ask` while a normal menu runs there (`pad`); `read_question` turns printed choices into lines, `big_type` is the
  on-screen keyboard, `_BigHold` keeps the menu's text off the screen (no flicker). New: FULL MENU, MORE TOOLS, SET UP, LATEST SAVE CHANGES, FAVOURITES AND
  PINNED, search, category, versions / compare, watch now, RomM link / pair, typed settings. Comparison: `docs/GAMING_MODE.md`.
- `gameids.py`: one table (Switch, Switch 2, PS2, PS1, GameCube), your own names in `GameIDs.json` (shared), then the lists of PCSX2 / DuckStation / Dolphin
  (25,235 names on this PC, no internet). Command `gameid`.
- romm.py: PS2 and GameCube by name when RomM lacks the code, initials ("FEFW ROM"), never a .part file, no match without a word in common.
- Watcher icon: the last three save changes from `State/<device>-recent.json` (`note_recent`).
- Read-only dry run on the real RomM: the three games above are offered; the rest of the user's list is not in RomM's Switch (94) / PS2 (45) lists.
- The gaming menu was driven in a hidden real console with key presses on a made-up copy (menus, typing, a backup): works. A controller was not tried.

**Decisions made**
- The user's yes: "build all and work away" (2026-12-15). One ID table for every system (IDs cannot clash), names matched by name are still confirmed by the user.
- B never starts anything; where Enter would and there is no cancel, B leaves the action. Steam is never closed from Big Picture.

**Open threads**
- 16 Switch IDs on this PC have no name (`gameid` lists them). RomM's log: "Sigil extraction failed" some 100,000 times, because unpacked WiiU / Switch 2 games
  lie in the library as loose files; harmless, only a large log.

**Errors**
- `tests/run_all.py`: Windows drops an empty environment variable when it starts a program, so GSM_SWITCH_GAMES="" never reached the tests; now a list of nothing.

### 2026-12-14 23:55 — 15.3.1: Big Picture without flicker, the controller, far more RomM links, More tools RomM item

**What was done**
- `big_frame` / `big_paint`: big_choose and the results pager draw into memory, then write once over the old screen (home, blank each
  line's rest, blank below); `big_clear` does nothing while painting. Not a screen = printed as before.
- `_xinput_reader` (ctypes, xinput1_4/1_3/9_1_0), `xinput_names`; `_pad_reader` uses it on Windows.
- romm.py: `gc_code_of` (hex title IDs), `switch_ids_of` (IDs in RomM's file names; ...800 -> ...000), `disc_serial` / `card_serial`
  (PS2 card folders, PS1 cards named by a disc code), `known_name` (bracket name of an ID-named Switch game = a NAME match, asked);
  the game's own file is preferred over a .metadata file or an update; action `update` (sure_links, link_all, then sync) and the
  More tools item at the end.
- Read-only dry run on the user's RomM: 56 certain (43 Switch, 10 PS2, 1 PS1, 2 GameCube), 6 by name, 19 none (13 Switch with no ROM
  in RomM, PS2 system data, 2 PS2 discs not in RomM, the shared PS1 card).
- tests/test_1531.py (27 checks); test_14816 and test_1489 now find screens by the new start code too. 680/680 on the build and the
  installed files; cmp same; package on the NAS for the Deck.

**Decisions made**
- The user's yes to build 15.3.1 and to commit and push (2026-12-14).
- A bracket name (from the ROM file name) is never a certain match: it waits for the user like any name match.

**Open threads**
- 13j.1-13j.3 on the user's screen (a controller in Big Picture cannot be tested here).
- RomM's wrong title on the Metroid Prime Remastered file: the user fixes it in RomM if they wish.

**Errors**
- The first suite run used a build folder without the unchanged program files (crashes); copied them in.

### 2026-12-14 23:05 — User's 15.3.0 report: Big Picture faults found, slowness, RomM coverage answered

**What was done**
- Read the 22:39 / 22:49 runs. Big Picture detection worked (STEAMENV SteamTenfoot=1 SteamGamepadUI=1, gaming menu opened): 13i.2 detection proven.
- Big Picture faults, causes found (not fixed yet): (1) flicker: `big_clear` wipes the whole screen and scroll-back (`\x1b[2J\x1b[3J`) and
  each line is printed on its own, so every key press shows a blank frame; (2) controller: on Windows `_key_reader` reads only the keyboard
  (`_pad_reader` is Linux /dev/input/js* only), and Steam gives a non-Steam shortcut the pad itself, not keys.
- Slowness: the backup step took 10 min at 22:39 against 2 min at 21:31 for the same 332 games, spread over every game (no one slow
  item): fits the disk / NAS being busy with Synology Drive uploading ROMs.
- RomM: 27 links (13 of 15 GameCube saves already linked); "everything in step" = RomM already holds the same saves. Not linked:
  GZ2E (Twilight Princess), G3LE: no ROM with that code in RomM and not in GAMECUBE_CODES. Only Switch / PS1 / PS2 / GameCube saves
  can be linked; 27 name matches wait for `romm link --all`.
- Only Switch games are named by an ID; PSP, 3DS, Wii, PS3 are whole emulator folders.

**Decisions made**
- None yet: fixes proposed (15.3.1: one-write redraw, XInput controller via ctypes on Windows, a More tools item "RomM: link new games
  and sync all"), waiting for the user's yes.

**Open threads**
- The user's answer on 15.3.1. 13i.5 not tried (no new certain match existed).

**Errors**
- None.

### 2026-12-14 17:15 — 15.3.0: Switch names in brackets, quiver, Big Picture, RomM links certain matches
**What was done**
- Switch games called by a number: `also_known` also reads names from the ROM files in the emulators' game folders (qt-config.ini
  gamedirs; an update's ...800 file names its ...000 game), shown as `Switch - <ID>  (<name>)` in lists, game menu, gaming mode, `list`;
  searchable. Nothing renamed. Real PC: 27 of 53 named (the rest have no ROM file on E:). `GSM_SWITCH_GAMES` isolates the tests.
- `quiver.py` / `quiver [--fix] [--folder]` / More tools: Quiver ports against Games.json (recomplauncher.json "saves" + "start",
  Quiver's save backups). First real run found three faults before release (a {data}/quicksave_* pattern widened to all of AppData;
  "same game" too loose, MW2 = MW4; generic Quiver backup folders etc/home/Electron); fixed and shown on the real folder: 6 OK,
  2 linked, 1 offer (Fortune's Weave Recomp: program fefw), 35 not played.
- Big Picture on Windows: `gaming_mode()` also true for SteamTenfoot=1 / SteamGamepadUI=1; a STEAMENV log line shows what Steam passed.
- RomM: `sure_links` links by itself, after Sync all only, games whose ROM has the same Switch title ID / GameCube code; name matches
  are counted for `romm link --all`. `add_link` shared with `link_all`.
- Tests: `tests/test_1530.py` (19); 653/653 build and installed. AutoTester: 13i.1, 13i.3, 13i.4 (sandbox ROM file and Quiver
  folder; the sandbox now copies PROGRAM_FILES itself), 26/26 ok. COMMANDS.md made again.

**Decisions made (and why)**
- User: no rename tool; show the name in brackets only. Monitor for on-screen tests by size (Windows' own API calls both "Generic
  PnP Monitor"; WMI knows GBT M27Q and DELL U2421HE).
- RomM never links by name by itself: a wrong link would put a save on the wrong game.

**Open threads**
- User: TESTING 13i (13i.2 Big Picture: is SteamTenfoot really passed? read the STEAMENV line), 13i.5 after a Sync all.
- `tools/test_marks.py` keeps an old note when a result changes (two stale notes removed by hand); the file is shared with two
  other projects, so not changed here.

**Errors**
- The first AutoTester run of 13i.3 / 13i.4 failed because the sandbox did not copy quiver.py; the fixed run replaced the marks.

### 2026-12-14 16:20 — Tests marked; test screen = the 1440p monitor; Quiver recomps; names, Big Picture, sync answered
**What was done**
- User marked 13c.6, 13c.7, 13h.3 passed (pictures right).
- AutoTester: test windows open on the monitor of `TEST_SCREEN` (default "2560x1440", the user's Gigabyte; env `GSM_TEST_SCREEN`),
  else the biggest other monitor. Windows names both monitors "Generic PnP Monitor", so the size decides. Not yet run on screen.
- Quiver (`D:\Quiver Launcher`): 45 ports checked against Games.json and StepGroups; Quiver's own backups (`Saves\<app>\*.zip`,
  `quiver-save.json` "places") name each app's save folder. Added (user's permission): Astro Bot (AstroHybrid) and Asura's Wrath (Vajra),
  `docs/DATA_CHANGES.md`. Not added: ports with no save found (never played, or saves elsewhere), OpenRAC (only launcher data), MW2 (a .env).
- Real Status: no NEEDS YOU on the PC; Deck 14.8.21; Blue Dragon Recomp upload unfinished; RomM automatic sync is ON (last 13/12 23:22).

**Decisions made (and why)**
- Switch games named by their ID (about 55): NOT renamed. The name is the NAS folder and the sync base on both devices; a rename needs
  a tool that moves the NAS folder, the base and the Deck's record together. Proposed, waits for the user.
- Big Picture on Windows: `big_menu` already reads arrow keys on Windows; only detection is missing. Proposed, waits for the user.

**Open threads**
- User: Sync all on the PC, then the Deck: U (15.2.3), then SYNC ALL. RomM: only linked games sync; `romm link --all` for new ones.
- Proposals: Switch rename tool (names from SwitchTitles / ROM file names), Big Picture detection, more Quiver ports when played.

**Errors**
- None.

### 2026-12-14 15:15 — 15.2.3 (log lines not copied again); the user's on-screen run checked; on-screen steps fixed
**What was done**
- 15.2.3: `_ProgramLogTee` skips printed lines that are log lines themselves (`LOG_LINE`, a date at the start). `tests/test_1523.py` (3;
  check 2 fails on 15.2.2). 634/634 on the build and installed. Lines already nested in a log are left as they are (user data).
- The user's ONSCREEN_TEST run (15:01-15:04) worked: three pictures, all right (main menu, More tools under headings, "fak" jumps to
  Fake Game). It looked stuck because `console_run` closed the window with `q` / `exit`, which only go back one level in More tools and
  a game list: the window waited at a prompt until the user closed it. Fixed: the window is moved onto the main screen (40,40,
  1300x860) and closed with WM_CLOSE after the picture; 13c.6 runs instep first so the NEEDS YOU line shows.

**Decisions made (and why)**
- The fixes are in the project's `autotest_project.py` only; the shared AutoTester files stay unchanged.

**Open threads**
- The fixed on-screen run (15:16, by Claude, with the user's yes): all three windows on the main screen, full menu, NEEDS YOU shown,
  every window closed by itself. The user judges the three pictures (13c.6, 13c.7, 13h.3) and marks them.

**Errors**
- None.

### 2026-12-14 15:00 — The AutoTester set up for this project: 23 off-screen steps, all ok
**What was done**
- `AutoTester/` copied from `D:\Program Files - Mine\zzz AutoTester` (shared files unchanged, no `examples`); `autotest_project.py` written:
  a sandbox (`AutoTester/sandbox`: a copy of the program, made-up games / NAS / local / home / AppData / temp; `prove()` before every
  step; `--live` refused), 23 off-screen steps (status --problems, versions compare / pin / extract / export, Details, play status,
  restore + undo, play time, keep in step NEEDS YOU, the watcher backing up a game closed outside and leaving a launch alone, the L tip,
  Ocarina by name, space, testrules, folders, log, search, pinned / idle, whereis) and 3 on-screen steps (pictures for the user).
  The fake game is a renamed copy of Windows' ping.exe. `OFFSCREEN_TEST_MINIMISED.bat` starts it without taking the screen.
- 19 new ids in `docs/testing_checks.json`, `%%t` tags on 26 lines of TESTING.md. Off-screen run: 23 ok, recorded through
  `check_testing.py --auto` ([~] 🤖 ✅ with a 🖥️ note); the user's own marks (13g.2) kept. Suite 631/631.

**Decisions made (and why)**
- Steps check what changed in the sandbox files, not only the exit code. Play time needs a 65-second game (minutes are whole).
- `AutoTester/sandbox/` and `results/` are git-ignored; the step file uses made-up names only (public repository).

**Open threads**
- User: run ONSCREEN_TEST.bat (takes the mouse and keyboard; hold Esc to stop) and judge the three pictures (13c.6, 13c.7, 13h.3).
- Found, not fixed (user's yes first): `_ProgramLogTee` logs printed log lines again as `SCREEN`, nested a level deeper each time
  `log` prints them (savemanager.py:826). Fix: skip lines that begin with a log date.
- 302 open lines have no step: Deck, NAS, Steam, RomM and judgement items. They stay for the user.

**Errors**
- First run: 7.2 passed on a 3-second game that counted 0 minutes (the step was too weak) and 16.3 failed on the step's own wording
  check; both steps fixed and checked against the real output.

### 2026-12-14 14:30 — 15.2.1 / 15.2.2: the overnight branch merged, one watcher, installed
**What was done**
- Merged `overnight/2026-12-13` (30 commits, 15.2.0) with `main` (15.1.1-15.1.3) on the branch `merge-15.2.1` in the worktree
  `Testing/overnight-2026-12-13`. The overnight watcher is the base; added from main: the lock handle fix (the branch had the same bug),
  keep in step only when a linked save changed, the icon, 30 tries and a log line. Conflicts in 12 files resolved; 13g keeps the user's
  numbers (the branch's off-screen results moved in `docs/AUTO_RESULTS.json`; its launch-option step is 13g.14, L and Ocarina 13g.15/16).
- Journal entries of both sides merged, newest first; entries before 2026-12-13 moved to `docs/HANDOFF_ARCHIVE.md` (32 kept, 33 moved).
- 15.2.1 installed 14:15. The 15.1.3 watcher restarted itself as 15.2.1 (the 15.1.3 fix works on the PC), but 15.2.1 stopped 1 s later:
  its minute check took the never-written `PcWatch` for off. 15.2.2 (`watch_on`, used at the start and every minute; test_1521 6-8)
  installed 14:20; started through the real Startup shortcut, still running after 100 s. 631/631 on the package files and installed.
- Packages are built from files made from the merge commit with each file's installed line endings: the worktree checkout had made
  every file CRLF, `GameSaveManager.sh` too, which would break on the Deck. `main` moved to the merge with `reset --soft` (no installed file rewritten).

**Decisions made (and why)**
- User 2026-12-14: merge, combine the watchers, install. The user's 13g numbers win: their results are recorded under them.
- A 15.1.x shortcut keeps working without writing `PcWatch` into Games.json (the user's data stays untouched).

**Open threads**
- User: TESTING 13g.9-13g.16 and 13h; the Deck to 15.2.2. The next night run starts from `main` ({BASE} = main in the prompt).

**Errors**
- 15.2.1's minute check (above): the watcher was off from 14:16 to 14:20. My test_1521 stopped before that loop; it now runs it.

### 2026-12-14 14:05 — 15.1.2 / 15.1.3 (icon, findsaves, restart), tidy-up, rules brought in line with the other projects
**What was done**
- 15.1.2: the watcher's icon by the clock (`Tray` in `pcwatch.py`: status in its text, menu open / log / stop / stop for good, notices
  through its balloon; setting `PcWatchTray`). findsaves: `SynologyDrive` skipped, `os.scandir`; a PC snapshot 224 s -> 14 s. `tests/test_1512.py` (8).
- 15.1.3: the watcher did not come back after the 15.1.2 Upgrade. Cause: `only_one` left the handle of a refused try open, which kept the
  mutex alive, so no try could ever win (shown on the old code). Fix: close it, `let_go` before the restart, 30 tries, a log line. `tests/test_1513.py` (4).
  543/543 on build and installed files. The watcher was started again by hand at 13:47 and runs 15.1.3.
- Git: `__pycache__`, `SwitchTitles.json`, `Categories.json` no longer tracked (files kept; .gitignore). They remain in the public history.
- Rules: CLAUDE.md rewritten in the style of Plex Duplicate Manager / SesshKeeper; AGENTS.md -> `docs/AGENTS_ARCHIVE.md` (not in force);
  "Working overnight" in CLAUDE.md, an overnight queue at the top of docs/TODO.md; memory updated. TESTING 13g.9-13g.13.

**Decisions made (and why)**
- User 2026-12-14: the strict rules were for untrusted local models; now one short CLAUDE.md like the other projects. No ROLLBACK.txt step.
- The handoff archive split and the 260-309 ideas wait for the merge of `overnight/2026-12-13`: both files changed there too.

**Open threads**
- User: merge `overnight/2026-12-13` into main? It holds its own watcher build (607 lines) next to 15.1.x: the merge means one watcher with
  both sets of fixes, then 15.2.x installed. After it: move old journal entries to `docs/HANDOFF_ARCHIVE.md`.
- User: TESTING 13g.9-13g.13 (icon, menu, stop, restart after the next Upgrade, findsaves speed).

**Errors**
- The 15.1.2 Upgrade left the watcher stopped for about 9 minutes (the bug fixed in 15.1.3).

### 2026-12-14 12:45 — Watcher confirmed on the PC; findsaves cause found; test, tidy and overnight lists
**What was done**
- User ran `pcwatch --install`; Longshot -> Lichii -> Longshot carried on. Log: Lichii closed 11:20:23, in step 11:20:28, both backups done 11:23:07. 13g.3 marked pass.
- findsaves on the PC timed: AppData\Local 743,135 files / 166 s (572k in `SynologyDrive`), Roaming 169k / 51 s; one snapshot about 3.7 min, two per search.

**Decisions made (and why)**
- None yet: the findsaves fix (skip `SynologyDrive`, use `os.scandir`) waits for the user's yes (cause agreed first).

**Open threads**
- The 50 overnight ideas (260-309) are only in `Testing/overnight-temp/ideas.md` (git-ignored): move them into docs/TODO.md.
- Tidy: `__pycache__/*.pyc`, `SwitchTitles.json`, `Categories.json` still tracked by git; SessionHandoff.md is 960 lines.

**Errors**
- None.

### 2026-12-14 02:55 — 15.1.1: the watcher runs keep in step only when a linked save changed
**What was done**
- Cause: `after()` in `pcwatch.py` set `step` for every linked program, so closing Lichii without playing started `instep --yes` and logged "no save changed".
  Fix: the watcher keeps each program's step-group folders (`linked`) and steps only when one of them changed in the session. Check 6b in `tests/test_1510.py`.
- 531/531 on the build and on the installed files; Upgrade 15.1.0 -> 15.1.1 (rollback kept); package on the NAS for the Deck.

**Decisions made (and why)**
- Small fix before the user's first hands-on test, so the PCWATCH log lines they read are not filled with empty runs.

**Open threads**
- Unchanged: the user runs `pcwatch --install` in their own PowerShell, then TESTING 13g. Not tried on the user's screen.

**Errors**
- The PC was switched off during the first test run (no harm: nothing installed then). `run_all.py <folder>` needs every program file in that folder, not only the changed ones.

### 2026-12-14 02:45 — Version 15.1.0: the PC watcher, installed (not yet started with Windows)
**What was done**
- The user said "create the watcher". The 13 Dec draft was re-applied to the unchanged 15.0.0 (identical result), `tests/test_1510.py` added (25), `pcwatch.py` in
  `tests/run_all.py`. 530/530 on the build and on the installed files. Upgrade from 15.0.0 (rollback: `upgrade --rollback`); the package is on the NAS for the Deck.
- Real run on the PC, 90 s: 170 programs known, heartbeat written, idle load 0.31 % of one core. No game was opened or closed during it, no fetch (it waits 2 minutes).
- Docs: TESTING 13g, testing_checks.json (13g), TODO 255 ticked, ARCHITECTURE, WATCHER_PLAN, CLAUDE.md, README, COMMANDS.md.

**Decisions made (and why)**
- `--install` is NOT run by Claude: the Startup shortcut must be made in the user's own terminal (the app's AppData is private), and it changes what starts with Windows.
- 13g.6 (runs after a restart) is a question, not a log check: any start writes the same line.

**Open threads**
- User: `python savemanager.py pcwatch --install` in their own PowerShell, then TESTING 13g (13g.2/13g.3 = the case 13e.5 failed on).
- Not tried on the user's screen: a real game closed while the watcher runs, a fetch, the corner notice.

**Errors**
- While re-patching, a copy step overwrote the patched savemanager.py in `Testing/15.1.0/` with 15.0.0; noticed at once, patched again and compared with the draft before any test.

### 2026-12-13 15:00 — NasConnect.bat dropped (TODO 91 / 188)
**What was done**
- Taken off `PROGRAM_FILES` and the health check's list; ARCHITECTURE corrected.

**Decisions made (and why)**
- User, 2026-12-13: keep only if important; the NAS auto-connect replaced it, so it goes.

**Open threads**
- None.

### 2026-12-13 14:45 — Package never holds your data (TODO 280); documents checked; the end of the overnight run
**What was done**
- `build_package.py` refuses Games.json, MyIDs, RomM.json, State, Logs, Backups, `.bak`, `.log` (check 9 in `tests/test_release_tool.py`).
- Documents checked against the code: ARCHITECTURE / CLAUDE (turns, temporary files), test count, watcher plan. Suite 605 / 0.
- Stopped at the user's limit (weekly 95-96 %, stop at 98 %).

**Decisions made (and why)**
- None new.

**Open threads**
- TODO 264-309 not yet built (except 272, 280, 281). The user installs (morning report), then merge and push.

**Errors**
- None.

### 2026-12-13 14:30 — Public-repo test (281), Games.json one change at a time (272); stopped at the weekly limit
**What was done**
- `tests/test_public_repo.py`; `edit_games_json` takes `save_turn("settings")` (check 6 in `tests/test_1520_safety.py`: four programs at once, nothing lost).
- Stopped at 93-94 % of the weekly limit. Suite 604 / 0. Reports: `Testing/OVERNIGHT_STATUS.md`.

**Decisions made (and why)**
- The documents that name the user's folder and Steam account were not changed: a question for the user.

**Open threads**
- TODO 264-309 (except 272, 281): next in order 264 (free space before a backup), 265, 266, 276, 277, 280.

**Errors**
- None.

### 2026-12-13 14:15 — Temporary files: our own name; a game's .part file was deleted from backups (TODO 263)
**What was done**
- `copy_atomic` uses `.gsm-part`; `list_files` skips it. Found on the way (cause in the code, line `remove_leftovers(game_folder)` in
  `backup_one_game`): every `.part` / `.tmp` older than 2 hours was deleted from the whole backup folder, Current included, so a game's own
  file such as Zelda Echoes' `slot00.part` was removed from its backup at the next backup. `is_our_temp` now decides.
- Tests: checks 4-5 in `tests/test_1520_safety.py`; `test_1463` and `test_1464` follow the new names.

**Decisions made (and why)**
- An old `.part` without its full file beside it is kept: it cannot be told apart from a game's own file. Keeping junk is safer than losing a save.

**Open threads**
- Whether a Zelda backup on the NAS lost `slot00.part` this way: read-only check for the user (`versions` of Zelda Echoes, compare Current with a Version).

**Errors**
- test_1463 expected the old rule; changed with a note.

### 2026-12-13 14:00 — 50 new improvements listed (TODO 260-309); 260-262 built
**What was done**
- The user asked for 50 more improvements once the list was done: `docs/TODO.md`, "Overnight review 2026-12-13".
- 260-262: Games.json and copied saves forced to disk before the rename; SwitchTitles / EmulatorTitles written through a temporary file;
  `apply_restore` and `post_game_backup` take the backup turn. `tests/test_1520_safety.py`.

**Decisions made (and why)**
- Order: reliability and security first, then interface, then the rest (the user's order).

**Open threads**
- 263 onwards.

**Errors**
- None.

### 2026-12-13 13:45 — Colour in the health check (TODO 205, part)
**What was done**
- `healthcheck.say`: OK green, WARN yellow, FAIL red when the output is a screen; plain in files, logs, gaming mode and with NO_COLOR. Check 4 in `tests/test_1520_steam.py`.

**Decisions made (and why)**
- Only the health check / doctor for now: its lines already carry a level. Menus and Status have no levels yet.

**Open threads**
- Colour in Status, if wanted.

**Errors**
- None.

### 2026-12-13 13:30 — Another Steam account logged in (TODO 152)
**What was done**
- `steamsetup.logged_in_account` (taken out of `current_profile_files`, which uses it); `check_steam` in health compares it with MyIDs' SteamUserID.
  `tests/test_1520_steam.py` (made-up Steam folder).

**Decisions made (and why)**
- In the health check (and doctor), not at every start: reading Steam's files at start would slow every start.

**Open threads**
- None.

**Errors**
- None.

### 2026-12-13 13:30 — The watcher: drafted too early, put away; documents complete
**What was done**
- Claude took the user's answers for the go-ahead and started to build; the user stopped it. Checked: 15.0.0 untouched, 505/505, nothing installed, no package, no start
  with Windows. The draft and its test are in `Testing/15.1.0/`; `tests/run_all.py` put back.
- `docs/WATCHER_PLAN.md`: decisions, the draft and its state, the steps to finish it. TODO 255, 259.

**Decisions made (and why)**
- User: start with Windows yes, fetch while idle yes, notices only for problems. Build later, when told.
- User: Ghost Trick and Dead Cells are played on PC; Mario RPG (SNES) from scratch; Apotris does not matter.

**Open threads**
- Build 15.1.0 when the user says so. Until then: launch option (L), or Sync all between two programs.

**Errors**
- An answer to a design question is not an order to build: ask "shall I build it now?" separately.

### 2026-12-13 13:15 — Status offers fixes (TODO 206, part)
**What was done**
- `offer_fixes` after Status in More tools: send waiting backups now; choose between two changed saves. `facts` is now always filled by `status_screen`. Check 5 in `tests/test_1520_json.py`.

**Decisions made (and why)**
- Only in the desktop More tools: the `status` command and gaming mode ask nothing, as before.

**Open threads**
- Other problems (typos, low space, shared folders) still only say what to do.

**Errors**
- None.

### 2026-12-13 13:00 — Z = again on the main menu (TODO 164)
**What was done**
- The main menu remembers the last letter (not Q, Z, ?, or a game number); Z does it again, shown as "Z Again (R)". Check 3 in `tests/test_1520_help.py`.

**Decisions made (and why)**
- Z: one of the free letters (J, V, W, Z); only for this run, nothing stored.

**Open threads**
- None.

**Errors**
- None.

### 2026-12-13 12:45 — Short starts (TODO 155)
**What was done**
- `record_session`: a session under 15 s counts as "short" in the play-time file and logs `SHORT`; game Details shows it. Check 4 in `tests/test_1520_lag.py`.

**Decisions made (and why)**
- No change to the backup after it: it already does nothing when the save did not change.

**Open threads**
- None.

**Errors**
- None.

### 2026-12-13 12:30 — --timing (TODO 187)
**What was done**
- `timed(...)` around the start steps (Games.json, tidy, shared settings, NAS version checks); `--timing` prints them and logs `TIMING`. Checks 4-5 in `tests/test_1520_safe.py`.

**Decisions made (and why)**
- Always measured (it costs nothing), only shown with `--timing`.

**Open threads**
- None.

**Errors**
- None.

### 2026-12-13 12:30 — Abandoned saves adopted; the PC watcher planned as the next feature
**What was done**
- All catalogued saves checked for titles without a save in use and for files in the wrong game's folder: TODO 259, `docs/DATA_CHANGES.md`.
- `docs/WATCHER_PLAN.md`. Scripts: `Testing/save-tools/orphans.py`, `handheld.py`, `adopt.py`.

**Decisions made (and why)**
- User: the watcher is next. The user opened the emulators directly, which explains 13e.5.

**Open threads**
- The three questions in the watcher plan; 15.0.1 (launch waits for recomps, names for three games) is its first step.

**Errors**
- The check script reported 13 failures: only the "last synced" mark was missing for games that were already right on the NAS; set, 18 of 18 the same.

### 2026-12-13 12:15 — --safe start (TODO 172)
**What was done**
- `SAFE["on"]` from `--safe`: `holiday_mode` is true, `shared_enabled` false, RomM auto sync off, for that run only. `tests/test_1520_safe.py`.

**Decisions made (and why)**
- Built on Holiday mode, which already keeps every NAS path away (`get_roots`): one rule, no second list of places to skip.

**Open threads**
- None.

**Errors**
- None.

### 2026-12-13 12:00 (second overnight part, the user asked to go on) — [NEEDS YOU] in game lists (TODO 202, part); 178 already there
**What was done**
- `MENU_NEEDS`, filled by the main menu; `marks()` adds [NEEDS YOU]. Check 6 in `tests/test_1520_jump.py`. TODO 178 marked done (`versions` shows the device).

**Decisions made (and why)**
- No "newer on the NAS" mark: it needs a NAS read per game every time a list is drawn.

**Open threads**
- None.

**Errors**
- None.

### 2026-12-13 11:00 — /check-testing: 51 of 66, one failed (13e.5), cause found, nothing changed
**What was done**
- Passed by the user: 13e.4, 13e.6, 13e.7, 13e.8, 13f.4. Failed: 13e.5 (play in one emulator, carry on in another).

**Decisions made (and why)**
- None: the user agrees on the way first.

**Open threads**
- Cause of 13e.5 (evidence): Mario + Rabbids Kingdom Battle was saved in Lichii at 00:10, no launch, backup or sync through the manager after it, so Ryujinx has
  the older save. All other 27 games in both emulators are the same. Ways: Steam shortcuts through the manager (TODO 257), Sync all in between, the watcher (TODO 255).
  Not known: which game the user tried.

**Errors**
- None.

### 2026-12-13 10:30 — iPhone updated, Melee settled, A Link to the Past found, saves documented
**What was done**
- The user's tests: Fortune's Weave and Pokopia saved in the recomp, Bloodborne in ShadPS4: brought in step and on the NAS. Minish Cap right in both programs.
- `docs/SAVE_FORMATS.md` (method and formats), `Save folders.md` (git-ignored) with the old leftovers; scripts kept in `Testing/save-tools/`.

**Decisions made (and why)**
- User: the PC watcher later (TODO 255). iPhone written this once, after a backup of every save in it.

**Open threads**
- User: Super Mario World (RetroArch), Crash 2 (DuckStation), Twilight Princess (Dolphin), the other direction from Lichii, the iPhone saves, Deck to 15.0.0.
- TODO 257: which Steam shortcuts go through the manager.

**Errors**
- None.

### 2026-12-13 04:30 (overnight run) — Review of the watcher: one fix
**What was done**
- Read `pcwatch.py` once more. Fixed: a save file dated in the future made the watcher wait for ever ("still being written"), so that game was never backed
  up and an upgrade restart waited too. Now it goes on 10 minutes after the program closed (`STILL_WRITING`). Check 5b in `tests/test_1510_more.py`.

**Decisions made (and why)**
- A commit of its own after 15.2.0's items. Installing 15.1.0 alone (commit ca1b37c) does not have it: install the newest commit instead.

**Open threads**
- None.

**Errors**
- None.

### 2026-12-13 04:15 (overnight run) — The other device behind (TODO 185); 179 was already there
**What was done**
- `devices_lagging`: at the start of the menu, a line for each other device two or more releases (counted in CHANGES.txt) behind. `tests/test_1520_lag.py`.
- TODO 179 marked done: `switch` already lists title IDs without a name and offers to name them.
- TODO 91 / 188 (`NasConnect.bat`) left: it says "ask"; the question is in the overnight status file.

**Decisions made (and why)**
- Counted in releases, not in version numbers, so 14.8.21 -> 15.0.0 counts as one.

**Open threads**
- None.

**Errors**
- None.

### 2026-12-13 04:00 (overnight run) — ? on the main menu (TODO 166, part)
**What was done**
- `MENU_HELP` + `menu_help`; `?` on the desktop main menu. `tests/test_1520_help.py` checks that every letter on the screen has a line, and no other.

**Decisions made (and why)**
- Only the main menu: its letters say little by themselves; the numbered menus already carry a description on each line. TODO 166 stays [~].

**Open threads**
- `?` for the game menu and More tools, if the user wants it.

**Errors**
- None.

### 2026-12-13 03:45 (overnight run) — status --json (TODO 168)
**What was done**
- `cmd_status` is now `status_screen(..., facts)`; `--json` runs it silently and prints the facts. `tests/test_1520_json.py`.

**Decisions made (and why)**
- One code path for the screen and the JSON, so they can never say different things. The NAS and local folder paths are in the JSON (it is for your own scripts).

**Open threads**
- None.

**Errors**
- None.

### 2026-12-13 03:30 (overnight run) — Type to jump in desktop game lists (TODO 163, repeat 204)
**What was done**
- Typing part of a name in `pick_game` starts the page at that game (its start first, then anywhere in the name, search names too). `tests/test_1520_jump.py`.

**Decisions made (and why)**
- n, p, b, q keep their meaning as single letters; two letters or more always search.

**Open threads**
- None.

**Errors**
- The first try jumped to the page holding the game, not to the game itself: changed so the found game is number 1.

### 2026-12-13 03:15 (overnight run) — doctor (TODO 146)
**What was done**
- `doctor` = `health`; health also checks every program file (missing / damaged), the Python version, the PC watcher and whether RomM answers.
  `tests/test_1520_doctor.py`. Not installed.

**Decisions made (and why)**
- No second command with its own checks: health already did NAS read/write, clock and space, so one list stays the truth.

**Open threads**
- None.

**Errors**
- None.

### 2026-12-13 02:00 (overnight run) — 15.2.0 begun: a group launch survives Steam's Exit game (TODO 232)
**What was done**
- `launchgroup` has the lock and the watcher of `launch`, and keep in step before and after. `tests/test_1520.py` kills a real group launch. Not installed.

**Decisions made (and why)**
- Everything after the watcher is 15.2.0 in commits of its own, so 15.1.0 (commit 81bcac5) can be installed alone.

**Open threads**
- None. A group whose PC lost power is not offered as an "unfinished session" (single games are).

**Errors**
- None.

### 2026-12-13 01:45 (overnight run) — One release script that stops at a failure (TODO 239)
**What was done**
- `tools/release.py` + `tests/test_release_tool.py` (a made-up program, 8 checks). No change to the program itself. Never run on the real program yet.

**Decisions made (and why)**
- It tests the files taken out of the finished package, so what is tested is what gets installed. Installing only with `--install`.

**Open threads**
- None.

**Errors**
- None.

### 2026-12-13 01:30 (overnight run) — 15.1.0, the PC watcher: built and tested off-screen, not installed
**What was done**
- The user's "build it" for TODO 255. `pcwatch.py`, `save_turn` in `savemanager.py`, two test files; all documents. Branch `overnight/2026-12-13` (worktree
  `Testing/overnight-2026-12-13`), nothing pushed, packaged, installed or switched on. /check-testing in dry mode: 51 of 66, nothing new in the logs.

**Decisions made (and why)**
- Ten gaps in the draft closed; list with reasons in `docs/WATCHER_PLAN.md`, "What was built differently". Main ones: off until `--install`; a game without a
  `Process` name is never fetched; `launch` owns games, not programs; one backup at a time.

**Open threads**
- The user: install, try by hand, `pcwatch --install` (WATCHER_PLAN steps 3 to 5), TESTING 13g. That also settles 13e.5.

**Errors**
- None in the program. One command that would have read Games.json (out of bounds that night) was refused; nothing was read.

### 2026-12-13 01:30 — Version 15.0.0: keep in step, installed and switched on
**What was done**
- `instep.py`, hooks in `savemanager.py`, `tests/test_1500.py` (20). 505/505 on the build and on the installed files. Two old checks (14.8.14, 14.8.15) now test
  the exact number of their menu line instead of "the last one".
- 14 groups set up, 113 games in step; `Save folders.md` lists every save folder. Ocarina's round trip works (user).

**Decisions made (and why)**
- The base fingerprint decides, not the date; when unsure the user is asked. Three tested pairs had been played on since: the newest of the same run was chosen.
- `Save folders.md` is git-ignored: the GitHub project is public.

**Open threads**
- Melee: the user chooses. Deck: update to 15.0.0. Tests 13f. TODO 255 (watcher on the PC), 256 (iPhone).

**Errors**
- The release script stopped twice on old checks; nothing had been installed. That is what it is for (TODO 239 can become a tool).

### 2026-12-13 00:30 — Echoes works in ReTri; Longshot's save in Lichii to test; furthest 3DS saves in place; recomps researched
**What was done**
- Furthest saves placed (`docs/DATA_CHANGES.md`). Save formats of 15 recomps checked (GitHub pages + the files here): TODO 252.

**Decisions made (and why)**
- One round trip (recomp -> emulator -> recomp) per recomp is enough; pairs that share the exact same file type need the least testing.

**Open threads**
- Does Ocarina (slot 1, saved in Longshot) load in Lichii? No Backup all until then. TODO 253: the user thought the old recomp was meant; asked again.

**Errors**
- None.

### 2026-12-12 23:50 — Echoes in ReTri to test; handheld, PSP, 3DS and iPhone saves read; version 15 agreed
**What was done**
- ReTri's save folder has the same layout as the emulators' (inside `save_0`): the 11-heart save is in it, ReTri's own backed up.
- Longshot's import: the file is byte for byte Lichii's. Progress of the 12 handheld games, PSP and 3DS read: TODO 254.

**Decisions made (and why)**
- User: the "keep in step" feature covers everything tested, on by default, built when the pairs are tested; big enough to be version 15 (TODO 252).
- User: the iPhone (Manic Emu) is only read for now.

**Open threads**
- Does Echoes load in ReTri? One test the other way (recomp save made later -> Lichii). Three 3DS games for the user to look at. TODO 253 (yes needed).

**Errors**
- Earlier "compare" of the handheld games by size was not enough: several were decoded by their real layout instead.

### 2026-12-12 23:00 — PS3, Wii U and 3DS saves completed; Cemu in the manager
**What was done**
- Pokopia loads in Lichii (user), now everywhere. Missing saves added, nothing replaced (`docs/DATA_CHANGES.md`). PS3 and Cemu backed up and checked on the NAS.
- PS2 cards, 3DS, handheld saves and the iPhone folder read: TODO 250, 251.

**Decisions made (and why)**
- 3DS games that differ were left alone: a newer date does not mean further.
- Longshot: its own "Import saves" (makes a backup) instead of a copy by hand, because it keeps a working copy of each save.

**Open threads**
- ReTri has no `save` folder until it was played once; then compare the layout and put the 11-heart save in. Longshot import by the user.
- TODO 250 waits for the user's yes.

**Errors**
- The PS3 backup was cut off by a two-minute limit set by Claude; run again and checked.

### 2026-12-12 22:20 — Fortune's Weave everywhere; Pokopia test in Lichii; the other emulators looked at
**What was done**
- Fortune's Weave loads in Lichii (user), now in every emulator and on the NAS. Pokopia (Recompia's) in Lichii, both backed up.
- Read only: where the other systems' saves are, against the old copy: TODO 249.

**Decisions made (and why)**
- Nothing of the other systems changed: which copy is right is the user's choice.

**Open threads**
- Does Pokopia load in Lichii? TODO 249: Cemu first (no backup at all), then PS3. Longshot is being built by the user. TODO 244: the link itself.

**Errors**
- None.

### 2026-12-12 21:40 — Fortune's Weave test in Lichii; the newer Pokopia save found
**What was done**
- Fortune's Weave: the recomp's save (confirmed by the user as the furthest) is in Lichii, both backed up.
- Pokopia: Recompia keeps the save in use in `account\`, beside an old `save\account\`. Safety copy made, nothing else touched.
- Two different projects are called fefw-recomp: Goldoire's (in `D:\Quiver Launcher`, used by the user, 9 of 10) and GregorioRuiz98's (old folder, 1 of 6).

**Decisions made (and why)**
- None.

**Open threads**
- Does Fortune's Weave load in Lichii? Pokopia into Lichii: waits for the user's yes. Longshot: try the newest build; Ocarina saves not compared.

**Errors**
- The Pokopia save was first compared in the old `save\` folder only.

### 2026-12-12 21:10 — Xenoblade 2 and Mario Kart in place; recomp saves of Pokopia and Fortune's Weave compared
**What was done**
- The recomp's Xenoblade 2 save loads in Lichii (user). It and the 21-gold Mario Kart save are in every emulator and on the NAS (checked).
- The user's own Quiver library read (`library.json`, `installs.json`); findings for linking recomps in TODO 248.

**Decisions made (and why)**
- Nothing linked yet: one direction (recomp -> emulator) is proven for one game only.

**Open threads**
- TODO 244 / 248: the user's yes for the link, and for the Fortune's Weave test in Lichii. Where does the later Pokopia play live?
- Whether the Deck's Ryujinx has the Xenoblade 2 update that this save needs is not known.

**Errors**
- None.

### 2026-12-12 20:40 — Xenoblade 2 recomp save put in Lichii as a test; Mario Kart cups counted
**What was done**
- The recomp's Xenoblade 2 save is in the Lichii folder, both saves backed up (`docs/DATA_CHANGES.md`). Same kind of file, 63 KB longer (newer game update).
- 13 different Mario Kart saves: TODO 247. Recomps compared from the launcher's own catalog (recommendations, not tried).

**Decisions made (and why)**
- Lichii is the test emulator from now on (user), not Citron-Nightly. Scarlet stays as it is (user).

**Open threads**
- Does Xenoblade 2 load in Lichii? No -> put `Backups/Xenoblade 2 before the recomp test 2026-12-12/Lichii` back. Yes -> TODO 244. No Backup all until then.
- Mario Kart: which save. Smash: OpenSmash's has everything (user).

**Errors**
- None.

### 2026-12-12 20:00 — Kirby, Rabbids, Dread confirmed; the other Switch games read; recomps asked about (no program change)
**What was done**
- The user loaded the three saves in Lichii: right. Backup all and Sync all ran on the PC without a Switch problem. The Deck runs 14.8.21.
- Scarlet, Sparks of Hope, Link's Awakening, Wonder and Mario Kart read from the files: TODO 246. No save was changed.

**Decisions made (and why)**
- None of the recomp saves is linked: the Xenoblade 2 one changed size, so loading it back in an emulator must be tested first.

**Open threads**
- Deck: the two games in NEEDS YOU = the shared save (first choice); then SYNC ALL; then Zelda = the PC's save. Claude had said Zelda would
  stand there at once: wrong, it needs a Sync all first.
- TODO 244 (recomps), 245 (log lines), Mario Kart test, Smash: which save.

**Errors**
- `D:\NAS\emu saves\yuzu` was listed but not compared in the first round; done now, only Mario Kart was new.

### 2026-12-12 19:10 — Zelda Echoes settled; the furthest save of the other Switch games
**What was done**
- The user loaded the 11-heart save in Lichii and confirmed it. It is now in all five emulator folders, on the NAS and local (checked).
- All known Switch save folders of the PC and the NAS compared; Kirby, Rabbids and Dread decoded in every version: TODO 243.

**Decisions made (and why)**
- Progress is read from inside the save (percent, chapters, play time), not from file dates or sizes.
- User, 2026-12-12: ask before a search wider than the folders being talked about.

**Open threads**
- The three saves of TODO 243 are in place since 18:47 (checked); the user still loads them. Left: Pokemon Scarlet and the unreadable ones.
- Deck: update to 14.8.21, NEEDS YOU, tell Claude which games stand there before choosing; Zelda = the PC's save.

**Errors**
- The search for Zelda went over whole drives; only the save folders were needed. The rest of it was stopped.

### 2026-12-12 18:10 — 14.8.21 (Ryujinx's own list); every Zelda Echoes save compared
**What was done**
- 14.8.21: `ryujinx_index`, `ryujinx_folders_changed`, `ryujinx_detect(own_list=)`; `tests/test_14821.py` (10). 485/485 on build and installed files.
  On the PC the list gives the same 43 folders as before.
- All of C, D, E and `V:\Games\Saves`: 74 save folders, 442 slots, compared by content. Furthest: the run of September 2024, last saved 2024-11-13 01:20,
  11 hearts at most (7 left). Next: 5 hearts (February 2025, June 2026), 4 hearts (Lichii), 3 hearts (October 2024, 11 minutes). The index byte for
  hearts was checked with the user's screenshots (5 hearts, prologue 20).
- Copy placed where the user asked (TODO 242). An old copy of the Deck's Ryujinx saves is in `D:\NAS\emu saves\ryujinx\save`: useful for other games.

**Decisions made (and why)**
- A game whose folder changes is asked about first: the Deck's other folders may hold old saves with new dates.

**Open threads**
- TODO 242: the user loads the save. Until then no Backup all / Sync all on the PC: the two test folders sit INSIDE the shared save folder and would be
  backed up as part of the save and copied to every emulator.
- Deck: update to 14.8.21, read its `RYUJINX` log lines, settle NEEDS YOU game by game.

**Errors**
- None.

### 2026-12-12 17:10 — 14.8.20 installed; Citron-Nightly added; the furthest Zelda save found on the Deck
**What was done**
- 14.8.20 (`Testing/14.8.20/`): `behind_shared`, `OLDER_THAN_SHARED`, `keep_mine` used up by the upload, honest Sync all lines.
  `tests/test_14820.py` (15). 475/475 on the build and on the installed files; the three packages are the same.
- Citron-Nightly filled and added (`docs/DATA_CHANGES.md`). Eden, Eglantine, Citron and Lichii all use `Settings\NAND` (their settings files).
- Zelda Echoes: the user's screenshots show the saves load, but are a replay from February 2025. The furthest is in the Deck's Ryujinx folder
  `...5a` (NAS: `Switch - Ryujinx other saves (Deck)`): saved 2024-11-13, 11 hearts. Copy in `Backups/Zelda Echoes found on the Deck (2024-11-13)`.
  `Echos Wisdom` and `Settings\Save Data` are early saves (19 February 2025).

**Decisions made (and why)**
- Citron-Nightly was filled BEFORE it was added: its new Zelda game had the newest date and would have gone to every emulator.
- Nothing put over the Zelda saves yet: Eglantine was running and the user must confirm the pictures.

**Open threads**
- TODO 242 (Zelda), then TODO 241 (two Ryujinx folders for one game). Both wait for the user's yes.

**Errors**
- Earlier answer "the PC's Zelda looks furthest" was wrong: only the folders named Zelda had been compared, not "other saves".

### 2026-12-12 04:30 — Three held-back games settled; why Zelda is empty on the Deck (no program change)
**What was done**
- Jamboree, Tears of the Kingdom and Sonic Frontiers the same in every emulator, NAS and local (`docs/DATA_CHANGES.md`); checked again
  afterwards. `SwitchUnifyHold` is empty.
- Zelda Echoes: one user profile per emulator on the PC, the save is in the folder of that profile, and its index (`save.meta`) lists all
  seven slots in all four emulators. Not a profile problem there.
- The Deck fetched 11 games at 03:57, but not Zelda: its empty save stayed and was reported as "uploaded (stale_local)". The NAS copy is intact.

**Decisions made (and why)**
- The user chose: Jamboree = Deck, Tears of the Kingdom = Eden, Sonic Frontiers = Deck. No program change before the user agrees (TODO 240).
- The PC's Zelda looks further than Lichii's old one: 5 hearts against 4 in the index (read from the bytes, not shown in the game).

**Open threads**
- TODO 240. Until then: do not play Zelda Echoes on the Deck.
- The user saw Zelda start like a new game: not said on which device. Lichii ran it for 18 seconds at 03:55; ask.
- PC Backup all at 03:59 went to the LOCAL folder (NAS too slow at that moment) and RomM timed out; RomM answered again at 04:10. Needs a Sync all.

**Errors**
- Zelda Versions of 2026-12-09 14:31 to 2026-12-12 03:37:28 (most of them) have the Deck's empty index with the PC's slots: they open as a new game.

### 2026-12-12 03:50 — Switch saves repaired, Lichii added, all Switch emulators in step (14.8.19)
**What was done**
- 14.8.19 (`Testing/14.8.19/`): `wrong_save` / `stop_wrong_upload` / `another_games_save`, `EMULATOR_RECORDS`, `keep_copies_in_step(restored=)`,
  `SwitchUnifyHold`, and no older local backup over a fetched save. `tests/test_14819.py`. 460/460 on the installed files.
- 17 games repaired on the PC and the NAS (`docs/DATA_CHANGES.md`); checked afterwards: 41 Switch games the same everywhere, no
  problems, nothing in NEEDS YOU. Lichii in Games.json, `SwitchUnify` on.
- The Arceus files moved from Donkey Kong to Legends: Arceus.

**Decisions made (and why)**
- The user's folder is the starting point, but only each game's own files: it held mixes too (Smash files in Fire Emblem Engage,
  Mario Kart replays in Smash, Arceus in Donkey Kong, another game's files in the May Fire Emblem Three Houses).
- Uploads are checked, fetches are not: fetching is how the Deck gets the right saves (its own are kept first).
- Three games held back (TODO 238): no evidence which copy is right.

**Open threads**
- Deck, in this order: UPDATE to 14.8.19, SYNC ALL, Zelda = the PC's save (TESTING 13e). TODO 238.
- `Backups/Switch saves before 2026-12-12` can go when the user is happy.

**Errors**
- 14.8.19 was installed once with two failing tests (chained commands) and put on the NAS; corrected ten minutes later, the Deck was
  still on 14.8.18 (TODO 239).

### 2026-12-12 03:30 — Unify for all Switch emulators asked; first found: mixed-up saves from the Deck (nothing changed)
**What was done**
- The user wants every Switch emulator in step for every game (Lichii included) and gave a folder with the saves they
  consolidated by hand. Read-only comparison of all copies (Ryujinx, Eden/Suyu, Citron, Lichii, NAS, that folder).
- Found TODO 236 (another game's files in several saves, spread from the Deck) and 237 (three gaps in the program).
- Zelda Echoes: the pictures inside the slots (256 x 144 raw RGB after 16 bytes in thumb.bin) show the PC's save (June 2026, the
  same as the user's folder) further on than Lichii's (August 2026, start of the game). `Testing/zelda/zelda_saves.png`.
- 13d.4 passed (user).

**Decisions made (and why)**
- `SwitchUnify` NOT switched on yet although the user asked for it: it would copy the wrong saves into every emulator.
- Order proposed: guards in the program, then the user's folder as the starting point everywhere, then unify on.

**Open threads**
- The user's yes for the order above; Zelda = the PC's save?; which Fire Emblem Three Houses (their folder has two).
- Until then: no Sync all on either device; do not start Super Mario RPG.

**Errors**
- TODO 237 (a): the Zelda layout check of 14.8.12 does not cover the push of a local backup to the NAS.

### 2026-12-12 02:55 — /check-testing: 36 of 52; why Donkey Kong does not reach Lichii (nothing changed)
**What was done**
- 13d.5, 13d.6, 13d.10, 16.13 proved by the logs; 6.2 and 13c.3 by the user (the Deck's Donkey Kong save works on the PC in
  Ryujinx). None failed.
- Read only: Lichii is in no Switch source and `SwitchUnify` is off (TODO 234); Donkey Kong's save carries two files of a
  Pokemon Legends: Arceus save (TODO 235). Dry run of adding Lichii in a scratch copy.

**Decisions made (and why)**
- None yet: both fixes touch the user's Games.json and saves, so they wait for a yes.

**Open threads**
- TODO 234 and 235. Zelda Echoes of Wisdom has a third copy, in Lichii (10/08/26), newer than both known ones: look at it
  before choosing (13c.5).

**Errors**
- None.

### 2026-12-12 02:25 — The watcher is proven on the Deck (7.1d passed)
**What was done**
- `/check-testing`: 30 of 52 passed, none failed. Donkey Kong was closed with Exit game; the log has `Watcher started` at
  02:15:27, the close at 02:19:01, `WATCHED ...: backed_up, NAS pushed` at 02:19:08 (7 seconds).

**Decisions made (and why)**
- The timed backup while playing stays at 5 minutes (user asked about 30 seconds): the watcher covers closing a game, the
  timer only matters for a crash, and a shorter one keeps more versions.

**Open threads**
- PC: fetch the Deck's Donkey Kong save (6.2, 13c.3). Zelda choice. The rest of 13d on the Deck.

**Errors**
- None.

### 2026-12-12 02:15 — First /check-testing; 14.8.18: the watcher starts on the Deck; /setup-testing-check for other projects
**What was done**
- `/check-testing`: 29 of 52 passed. From the user: gaming-mode menus fit and are readable; icon and pictures show in the
  Deck library, in Steam on the PC and on the PC desktop. 7.1d still FAILED.
- 14.8.18: `start_launch_watcher` starts on every Linux launch and logs whether it did. 447/447; NAS package identical.
- Personal skill `~/.claude/skills/setup-testing-check` (SKILL.md + a generic `check_testing.py`), tried on made-up logs
  in two formats. Not in this repository.

**Decisions made (and why)**
- One setup skill that asks for the logs and writes a skill per project (the user's idea): every project logs differently,
  the reading script stays the same.
- No check for Steam any more before the watcher starts: on the Deck nothing else uses `launch`.

**Open threads**
- Deck: UPDATE to 14.8.18, play a game, Exit game, then `/check-testing` (7.1d).
- Zelda: the user wants to look at both saves first.
- Donkey Kong, session from 01:50: the NAS has the 5-minute backup of 01:55; NEEDS YOU on the Deck saves the rest.

**Errors**
- 14.8.17's watcher never started on the Deck: `launched_by_steam()` was False, because Steam gives SteamGameId to the game
  only. Found because the launch log had no "Watcher started" line; the tests had set that variable themselves.

### 2026-12-12 01:45 — 14.8.17: the watcher, so closing a game on the Deck backs it up
**What was done**
- The user agreed the cause (TODO 231). 14.8.17 (`Testing/14.8.17/`, `patch_14817.py`): `start_launch_watcher` (from
  `launch_owned`, just before the game), `watch_launch`, `cmd_launchwatch` (hidden command `launchwatch <pid>`),
  `launch_lock_path`, `clear_playing_marker`, `game_needle` / `game_still_running` / `process_stamp` (read `/proc`).
- `tests/test_14817.py` (13 checks), among them a real one: separate processes, the launch and its game are killed, the
  save must reach the NAS folder. 446/446 on the installed files; NAS package identical.
- Launch logs now reach the NAS right after a game (`launch` leaves with `os._exit`, so it never sent them itself).
- Testing check 7.1d now needs `WATCHED ...: backed_up` from 14.8.17 on; it stays FAILED until the Deck proves it.

**Decisions made (and why)**
- A separate process, not catching a stop signal: it is not known whether Steam sends one first, and the watcher works
  either way. `systemd-run --user` puts it outside Steam's process tree (one-off, nothing installed); without it, a
  session of its own.
- The watcher loads nothing while the game runs (no settings, no game list), so it costs the game nothing.
- Only for launches from Steam on Linux: on the PC, the launches in the log did finish. `SAVEMANAGER_WATCH=0` / `1`
  switches it off / on.
- When the backup fails, the lock stays, so NEEDS YOU still offers the session.

**Open threads**
- Deck: UPDATE to 14.8.17, play and close a game, then `/check-testing` (7.1d and the 13d steps).
- TODO 232 (launchgroup), 233 (a testing checker for other projects: asked, waits for the user's answer).

**Errors**
- Corrected: the "playing on the Deck" flag was said to stay for good; it counts for 5 minutes only.
- Not proven on the Deck: that Steam leaves a `systemd-run` process alone, and that it ends this program by killing it
  (the logs show it just stops).

### 2026-12-12 01:25 — 14.8.16 gaming mode with folders that fit; testing checked from the logs; launch bug found
**What was done**
- 14.8.16 (`Testing/14.8.16/`, `patch_14816.py`): `big_menu` rewritten (first screen + folders, features listed in
  CHANGES), `big_choose` (nothing wider than the window, left / right = a page, `pick:<text>` for tests),
  `letter_groups`, settings from `SETTING_ITEMS` (`SETTING_STEPS`, `setting_default`), one-page results, log lines
  `BIGDONE` and `SCREENSIZE`; text size: `gaming_screen_check` measures the window, writes `State/gaming-screen.json`,
  and `relaunch_in_terminal` opens it again once with `gaming_font_points` (30 rows x 88 columns).
- Tests: `tests/test_14816.py` (16 checks, draws every screen at 88 x 30), five older test files now choose lines by name.
- Testing checker: `tools/check_testing.py` + `docs/testing_checks.json` (52 steps) + `docs/TEST_RESULTS.json` + skill
  `.claude/skills/check-testing/SKILL.md` + `tests/test_check_testing.py` (11 checks). 433/433 on the installed files.
- First real run: 24 of 52 proved by the logs, 1 failed (7.1d), 5 questions for the user.
- Logs looked up for the user: nothing is deleted (KeepLogDays 0): PC run logs from 2026-10-29, program log from
  December 2026; the NAS gets what changed in the last 31 days, from 2026-12-10 on, and is never cleaned.

**Decisions made (and why)**
- Folders instead of "append above QUIT": the user asked for no scrolling and for more features; tests no longer
  depend on positions.
- Text size is measured, not calculated: 14.8.15's guess from pixels came out far too big on the Deck.
- The log reading is a script and the skill only reads its ~2 KB result: several MB of logs would cost far more tokens.
- A step counts as passed only when the log proves it; anything about looks is asked, at most 4 questions at a time.

**Open threads**
- TODO 231 (closing a game in gaming mode backs nothing up): cause shown to the user, fix waits for their yes.
- User: update the Deck, then `/check-testing`.
- Zelda: the Deck's save is now on the NAS as a ConflictCopy (2026-12-11 21:39); which one to keep is still open.

**Errors**
- Corrected: the 2026-12-11 entry called Donkey Kong's launches on the Deck working. They start through the save
  manager, but none of them reached its backup (TODO 231).
- The checker's first version passed an action that crashed and ignored a good launch before a stopped one; its own
  test found both, fixed.

### 2026-12-11 13:30 — 14.8.15: one Steam profile, proper icon file, bigger gaming-mode text, LAST RESULT; pushed
**What was done**
- From the Deck's logs: the gaming-mode update 14.8.13 -> 14.8.14 succeeded (13:00:27), the menu restarted on 14.8.14;
  no error was written anywhere. Donkey Kong now starts through the launch option on the Deck (11:39, 11:44, 11:47)
  and its unsaved session was backed up and pushed at 12:39.
- From the PC: the 14.8.14 `artwork` run (13:03, More tools) added the shortcut + pictures to all 7 `userdata`
  folders (seven profiles and the copy `Res2 Backup`); the
  user's profile is the one logged in last (newest timestamp in loginusers.vdf, 763 shortcuts). The desktop .lnk existed; its
  icon file held only a 256 px PNG.
- 14.8.15 (`Testing/14.8.15/`, `patch_14815.py`): `steamsetup.current_profile_files` (+ `--all-users` for steamsetup
  and artwork); `artwork.png_pixels` / `bmp_entry` / multi-size `ico_from_png`; `artwork --what remove-others`;
  `gaming_font_points` + Konsole `-p Font=Monospace,<pt>` in `relaunch_in_terminal`; Settings item 22
  `GamingTextSize`; `big_choose` drops blank lines when needed; `Gaming-last-result.txt` + LAST RESULT item (before
  UPDATE, so UPDATE stays second-last); `SAVEMANAGER_UPDATED` note after a restart. `tests/test_14815.py` (15 checks);
  test_1486 6e, test_14814 3b updated. 406/406 on the build and installed files; NAS package identical.
- On the PC: `artwork --what desktop --yes` re-made the desktop and Start-menu shortcuts (new 4-image icon.ico).
- Docs: CHANGES, TESTING 13c.16-13c.19, TODO 225-227, CLAUDE.md (Steam profile rule), README, this file.

**Decisions made (and why)**
- Steam changes stay with the user: removing the shortcut from the other profiles closes Steam, so the user runs
  `artwork --what remove-others`; Claude did not edit any shortcuts.vdf.
- `remove-others` also cleans the `Res2 Backup` copy, because 14.8.14 had added the shortcut there.
- Font size automatic (fits the ~28-row menu on 800 px) with a setting to override; lists still scroll when longer.

**Open threads**
- User: `artwork --what remove-others` and `--what steam` on the PC; Deck: UPDATE to 14.8.15, then `artwork` in desktop
  mode; TESTING 13c.16-13c.19; Zelda choice.
- Konsole `-p Font=` not yet seen on the Deck (if Konsole ignored it, the text stays as before).
- TODO 221, UI ideas 201-207, TODO 213.

**Errors**
- The gaming-mode "error" during the 14.8.14 update could not be found (not logged); LAST RESULT keeps it next time.
- One patch search text had the wrong indentation; fixed and re-applied on fresh copies.
- Three older tests needed updates for deliberate changes (setting no longer last, icon layout, Res2 Backup cleaned).

### 2026-12-11 13:00 — 14.8.14: Steam setup D / P, icon and Steam pictures (artwork.py); PC shortcuts made; pushed
**What was done**
- Answered: Steam setup only touches non-Steam shortcuts; 14.8.13 already limits it to one game or a group. The
  gaming-mode UPDATE item arrived in 14.8.12, so 14.8.11 could not show it.
- Artwork: designed as HTML/SVG (save disk + sync arrows, dark blue/teal, "Game Save Manager", "PC · Steam Deck ·
  NAS"), rendered locally with Edge headless (`--screenshot`, transparent background); first renders had a cropped icon
  (window wider than the page) and a too-wide logo, both fixed. Sources kept in `tools/art/`.
- 14.8.14 (`Testing/14.8.14/`, `patch_14814.py`): new program file `artwork.py` (pictures base64 + `unpack`,
  `ico_from_png`, `steam_pictures`, `windows_shortcuts`, `run`); `artwork` command and last Tools item; `desktopicon`
  uses the icon and works on Windows; Steam setup D / P; `art/` in .gitignore. `tests/test_14814.py` (17 checks,
  synthetic shortcuts.vdf, Steam stand-ins; real desktop / Steam never touched); test_1482 made independent of the last
  program file. 392/392 on the build and installed files; the 14.8.13 installer brought in `artwork.py` correctly;
  NAS package identical.
- On the PC (user's request): `artwork --what desktop --yes` made `Desktop\Game Save Manager.lnk` and the Start-menu
  shortcut with the icon.
- Docs: CHANGES, TESTING 13c.12-13c.15, TODO 223-224, CLAUDE.md (flat program files, art sources), README, this file.

**Decisions made (and why)**
- Pictures inside `artwork.py`, not an `art/` folder in the package: installers up to 14.8.13 copy flat files only.
- No imaging library installed (would need the user's OK): Edge headless renders the designs.
- The Steam part (closes Steam, edits shortcuts.vdf) was not run by Claude: the user starts it (TESTING 13c.13/14).

**Open threads**
- User: `artwork` on the PC (Steam part) and on the Deck; TESTING 13c; Donkey Kong / Zelda choices.
- TODO 221, UI ideas 201-207, TODO 213.

**Errors**
- A shell loop for Edge was blocked (backslash + variable in a path); replaced by `render.py`.
- test_1482 edited the end of PROGRAM_FILES textually and broke when `artwork.py` was appended; now matches any end.

### 2026-12-11 12:40 — 14.8.13: Steam setup by game or by group; installed, pushed
**What was done**
- User asked: update individual non-Steam shortcuts to their launch line per device, and by category (emulator
  specific / emulators / recomp / crack ...).
- Found: `steamsetup` already writes the launch line for the device it runs on and has `--only` (names); Games.json
  has `Platform` (Steam 81, Cracked 48, Steam / Ubisoft 25, Recomp 22, Emulators 22 ...); `classify` knows the
  emulator a shortcut starts; Category holds a few genres.
- 14.8.13 (`Testing/14.8.13/`, `scratchpad/patch_14813.py`): `steamsetup.row_groups`, `in_group`, `choose_rows`
  (Enter = all, S = one game, G = a group with counts), `run(..., group=)`, `steamsetup --group`. Emulator names shown
  capitalised. `tests/test_14813.py` (6 checks, synthetic shortcuts.vdf; `steam_running` / `close_steam` /
  `start_steam` replaced so the real Steam is never touched). 377/377 on the build and installed files; NAS package
  identical.
- Docs: CHANGES, TESTING 13c.9-13c.11, TODO 222, CLAUDE.md, README, this file.

**Decisions made (and why)**
- Groups come from data that already exists (Platform, the detected emulator, Category) rather than a new key, so
  nothing in Games.json has to change.
- The group question comes before the name-matching questions, so choosing a group also means fewer questions.
- Emulator shortcuts that are not matched to a game stay "left alone", as before.

**Open threads**
- User: TESTING 13c (Deck update, Donkey Kong keep-mine, Zelda choice, Deck `steamsetup --group Emulators`).
- TODO 221 (Deck base for Zelda), UI ideas 201-207, TODO 213.

**Errors**
- First run of the new tests: four expectation mistakes in the test itself (an emulator shortcut keeps its ROM path
  as options; an unmatched emulator shortcut counts as "left alone"; a capital letter); the feature was right. Fixed
  the test, and emulator group names are now capitalised.

### 2026-12-11 12:30 — Donkey Kong and Zelda causes found; 14.8.12 conflicts in plain sight, update in gaming mode, menus grouped
**What was done**
- Read the Deck's logs on the NAS (`_GameSaveManager\logs\Deck`, the 14.8.9 log copy working): Donkey Kong =
  "CONFLICT - both changed, left alone" on every Sync all since 2026-12-09; no `Launch-` log for it (its Steam
  shortcut does not use the launch option). Zelda Echoes of Wisdom = `IsADirectoryError` (Deck `slot00` file vs NAS
  `slot00/` folder from the PC), each try adding a `__PC` Versions copy and leaving `.push-in-progress.json`.
- Explained: Sync all alone sends and fetches; it never decides a conflict by itself.
- Asked the user (4 questions): Zelda -> keep the Deck's save on the NAS for retention under its own name and let the
  user compare; conflicts -> ask after Sync all + top line + on game start (already in `pre_launch_check`); gaming
  UPDATE -> yes; menus -> headings + "needs you".
- 14.8.12 (`Testing/14.8.12/`, patches `patch_14812.py`, `b`, `c`): `layout_clash`, `keep_conflict_copy`
  (pinned `__<device>__ConflictCopy`, once per fingerprint), `note_conflict` / `load_conflicts` / `waiting_conflicts` /
  `keep_mine` / `settle_one` / `choose_conflicts` (desktop X), `make_room` in backup and restore, NEEDS YOU lines,
  gaming mode asks after SYNC ALL, UPDATE item (`cmd_upgrade` takes `yes`), `TOOLS_SECTIONS` by label, main menu letters
  grouped; fixed the literal `{placeholders}`. Tests: `tests/test_14812.py` (17 checks); test_1473 check 10 and
  test_1475 check 4 now check numbers, not print order (copies of both in `Testing/14.8.12/docs-before`).
  371/371 on the build and the installed files; NAS package identical.
- Docs: CHANGES, TESTING 13c, TODO 215-221, CLAUDE.md (tools numbering rule, conflict helpers), README, this file.

**Decisions made (and why)**
- Retention without overwriting (user's answer): the device's save goes to Versions as a pinned ConflictCopy; the
  shared Current waits for the user's choice.
- The layout check only blocks when another device wrote the shared copy and no "keep mine" was chosen; otherwise the
  folder/file swap is made with `make_room` (safe: Versions / Pre-restore snapshot hold the old layout).
- Tools headings group by label, because item numbers differ per device (Deck has the desktop-icon item).
- Nothing on the NAS cleaned by Claude (stale marker, `slot00.part`, extra versions): listed in TODO 216 for the user.

**Open threads**
- User: TESTING 13c (Deck update, Donkey Kong keep-mine, Zelda decision, `steamsetup` on the Deck).
- TODO 221: why the Deck's base for Zelda equalled the NAS digest.
- UI ideas 201-207, TODO 213.

**Errors**
- First 14.8.12 tests: "keep mine" could not settle a layout clash (pull_now saw "local_ahead"), and the update test
  pressed NO; fixed with `settle_one` / `keep_mine` and corrected keys.
- Two old tests checked Tools print order; with headings they failed although numbers were unchanged: rewritten to
  check numbers.

### 2026-12-10 03:45 — Donkey Kong save bug (read-only findings, triage later); 14.8.11 `whereis`; pushed
**What was done**
- The user reported: DKC Tropical Freeze backed up on the Deck, but on the PC "Get the other device's save now" said
  "This device already has the same save as the NAS"; Restore also gave the old PC save. The user wants to triage it
  later. The NAS slowness during the review was the user copying files to the NAS (TODO 214 closed).
- Read-only findings (details in TODO 215): the NAS Current copy was written by the PC on 2026-12-09 01:56 and equals
  the PC's Ryujinx save; no Versions; no other NAS folder for the game or its title ID (depth 4); the Deck has not
  copied logs yet (it runs 14.8.6). So the Deck did not back DKC up under this name.
- Next step chosen: 14.8.11 `whereis <game>` (`cmd_whereis`): this device's save, NAS/local Current (writer, date,
  same/different), versions per device, other NAS folders with the same `0100...` title ID. `tests/test_14811.py`
  (4 checks). 356/356 on the build and installed files; NAS package identical; run read-only on DKC on the PC (output
  as above).
- Docs: CHANGES, TESTING 16.20c, TODO 214/215, CLAUDE.md, README, this file.

**Decisions made (and why)**
- No fix attempted for DKC: the cause is on the Deck side and not proven yet, and the user asked to triage later;
  rule "agree the cause before writing code".
- `whereis` first, because it answers the same question on both devices in one command and needs nothing destructive.

**Open threads**
- DKC triage (TODO 215): `whereis` on the Deck, its logs, its Switch source keys.
- Deck: install 14.8.11 (`U`) before emulator backups there.
- UI ideas 201-207, TODO 213, the rest of 146-195.

**Errors**
- A NAS-wide `find` timed out in the foreground while the user was copying files to the NAS; it finished in the
  background (only the one DKC folder found).

### 2026-12-10 03:25 — Review for performance, security and bugs; 14.8.10 installed, pushed
**What was done**
- Static checks (no linter installed; installing one needs the user's OK): an AST script
  (`scratchpad/namecheck.py`) found no undefined names in any program file. Grep for risky calls: no `shell=True`,
  `eval`, `exec`, `pickle`; `extractall` (upgrade) is safe in Python 3.11; PowerShell shortcut quoting is safe; the
  support bundle leaves out RomM.json and MyIDs.json; no log line prints the RomM token.
- Profiled read-only on the live data from a scratch build (`prof1489.py`, `prof2.py`, `t_status.py`): start
  (`expand_games`) 1.7 s, almost all in `newest_time` (rglob + is_file + stat); Status 8.4 s (3.2 s write test, ~800
  NAS record reads one by one); Sync all preview 8 s (NAS waits, already 8 at a time).
- 14.8.10 (`Testing/14.8.10/`, `scratchpad/patch_14810.py`): `newest_time` with `os.scandir`, single candidate
  skipped; Status records via a pool of 8; Status write test removed (Sync all keeps it); `ask()` hides answers to
  code/token/password/key prompts; upgrade temp folder removed via `atexit`. test_1488 2d updated. 352/352 on the
  build and installed files; NAS package identical; `version_key('14.8.10') > '14.8.9'` checked.
- Docs: CHANGES, TESTING (16.20b), TODO 208-214, CLAUDE.md, README, this file.

**Decisions made (and why)**
- Status no longer writes to the NAS (it says "changes nothing"; the write test cost 3 s); Sync all still stops once
  on a read-only share.
- RomM over http left as it is (TODO 212): only fixable on the NAS side.

**Open threads**
- Deck: install 14.8.10 (`U`) before emulator backups there; TESTING 13b and 16.x.
- TODO 213 (index to cut NAS reads), 214 (NAS slowness at 03:00), UI ideas 201-207.

**Errors**
- Timing was unreliable: the NAS slowed sharply during the review (same Status 3 s -> 25-166 s). Builds were compared
  back to back eleven times; 14.8.10 was faster every time (about 3-4 times).
- The user asked to "try again" after a long timing run; re-ran the alternating comparison.

### 2026-12-10 01:10 — 14.8.9: gaming mode redraw and options, RomM after backups, logs and layout file on the NAS
**What was done**
- Answered: RomM handles folder saves since 14.8.6 (zip); auto sync ran after Sync all / Steam launches only.
- Found: the user had moved `_GameSaveManager layout.json` from the NAS root into the new `_GameSaveManager\logs\`
  (00:46), so every device saw the NAS as ungrouped. No damage (no new root folders). Asked the user (4 questions):
  layout file -> program folder; gaming mode -> all four extras; RomM after any backup -> yes; logs -> last month.
- 14.8.9 (`Testing/14.8.9/`, `scratchpad/patch_1489.py`): `layout_file(root)`; `done_games` + `romm_auto_sync` at the
  end of `cmd_backup`; `undo_last_restore(..., confirm)`; `push_logs` (atexit, after `reachable`, only with a
  `_GameSaveManager` folder, not in Holiday mode); gaming mode: `big_screen_size`, `big_clear` (ANSI, `os.system("")`
  on Windows), `big_header`, windowed `big_choose`, `_BigCapture`, `big_summary`, pager in `done`, `restore_version`,
  `romm_links`, new items appended above QUIT, game screen with restore / undo / RomM.
- `tests/test_1489.py` (19 checks). `run_all` 352/352 on the build and the installed files; NAS package identical.
- NAS: moved `_GameSaveManager\logs\_GameSaveManager layout.json` to `_GameSaveManager\layout.json` (approved by the
  user's choice); checked read-only: 6 groups, `Emu\Switch` found. Logged in DATA_CHANGES.
- Docs: CHANGES (14.8.9; old control characters cleaned in the shipped copy), TESTING (13b), TODO 196-207, CLAUDE.md
  (`layout_file`, gaming-mode append rule), README, DATA_CHANGES, this file.

**Decisions made (and why)**
- Gaming-mode items appended above QUIT and game-screen items before BACK: the old tests and the user's habits use
  positions; QUIT stays last.
- Without a real screen (tests, logs) the menu prints as before (no clearing, no windows), so captured output stays
  readable.
- Logs are copied as they are (the NAS is the user's own), never to outside services; the copy waits for
  `reachable()` so a dropped share cannot hang the program at exit.
- The layout file keeps its old root name in the local folders (no `_GameSaveManager` folder there).

**Open threads**
- Deck: install 14.8.9 with `U` before backing up emulator games there; then TESTING 13b in gaming mode.
- UI/UX ideas 201-207 offered, not agreed.
- Not tried on a real screen by Claude: the redraw and the pager were only checked in tests with a pretend screen
  size; konsole under gamescope and the Windows console should both understand the clear-screen code.

**Errors**
- None in this round; the test suite passed first time after the patch.

### 2026-12-10 00:10 — 14.8.8: twenty improvements from TODO 146-195, installed, pushed
**What was done**
- The user said they ran `layout --apply` on the Deck after it ran 14.8.6: that was the 14:36 program-folder move.
  DATA_CHANGES, TODO 142, TESTING 15 and this file now say so.
- 14.8.8 in `Testing/14.8.8/` (one patch script, `scratchpad/patch_1488.py`, grouped by code area so each area was
  read once): 150/186 `nas_writable` (Sync all stops once, Status line), 153 grew warning in `backup_game`, 194
  `crash_hint` at menu start, 195 free-space check in `apply_restore` (`RESTORE_SPARE_BYTES` 50 MB), 192
  `upgrade --check`, 173 `exclude_suggestions` in `testrules`, 174 `space --versions`, 169 `playtime --days`, 165
  `search`, 184 `devices`, 170 `pinned`, 177 `idle`, 156 `drill`, 160 RomM.json copies in `Backups/RomM` (romm.save,
  only when links change, newest 10), 159/162 `romm.age_note` in `romm list`, 161 `link_all(..., wanted)`, 190 test:
  every command answers -h, 191 `tools/commands_doc.py` -> `docs/COMMANDS.md` (46 commands).
- `tests/test_1488.py` (24 checks); test_1487 and test_1488 version checks now say "or newer". `run_all` 334/334 on the
  build and on the installed files; `cmp` on the three files; NAS package identical to the build.
- Read-only dry run on the live NAS (module from the scratch build): `devices` (Deck 14.8.6, last backup 14:27),
  `drill --count 5` 5 PASS, `idle` 0.
- Docs: TODO (20 marked), TESTING (14.8.8, 334, steps 16.12-16.22), DATA_CHANGES (correction), CLAUDE.md (version,
  COMMANDS.md in the map), README, COMMANDS.md, this file.

**Decisions made (and why)**
- Items picked for value and low risk: all read-only or ask-first, nothing changes user data by itself. 185 (warning
  at start when the Deck lags) left out: `devices` and Status already show it.
- The NAS write test writes and removes one `.gsm-write-test-<pid>` file in the NAS root; it was not run against the
  live NAS by Claude (only in tests).
- RomM.json copies stay in local `Backups/RomM` (git-ignored, never on the NAS), only when links change, so syncs that
  only move `base` do not fill the folder.
- `drill` compares a temp copy's digest with `meta.json`; games over 512 MB are skipped.

**Open threads**
- User: TESTING 16.12-16.22 (and the earlier lists); install 14.8.8 on the Deck with `U`; delete the stray
  `_GameSaveManager\_GameSaveManager settings` by hand.
- Still open from 146-195: 146 doctor, 152 Steam account, 155 short sessions, 163/164/166 menu helpers, 168
  `status --json`, 171/172, 175/176/178, 179-183 emulator checks, 185, 187, 188 NasConnect.bat, 193.

**Errors**
- test_1487 failed after the version bump (exact version check): changed to "14.8.7 or newer".
- The first COMMANDS.md cut wrapped help lines short: the parser now joins the wrapped lines.
- Control characters found in documents, left by earlier shell heredocs that halved backslashes: TESTING 16.11 (a vertical tab in place of a backslash and v), and TODO and CHANGES.txt (bell and backspace characters in the C:/D: Locations examples and in a Pokopia path). Fixed in the documents only. The installed CHANGES.txt now differs from the 14.8.8 package in those characters only. From now on: patch scripts are written with the Write tool, and any backslash put in by a shell command is made with chr(92).

### 2026-12-09 23:00 — 50 new ideas (TODO 146-195); 14.8.7 built, installed, pushed
**What was done**
- Commit and push asked for first: nothing was left to commit (14.8.6 was already pushed as 5251841; the remaining
  changes are user data and `__pycache__`).
- 50 new ideas written to `docs/TODO.md` (146-195), grouped: finding problems, RomM, everyday use, backups and space,
  emulators, devices and NAS, safety of the program. None repeat items 1-145.
- 14.8.7 built in `Testing/14.8.7/` (copies of `savemanager.py`, `romm.py`, `CHANGES.txt`; docs copies in
  `docs-before/`), scratch build `scratchpad/b1487`, test file `tests/test_1487.py` (28 checks). Ten ideas built:
  147 `overlapping_saves` (Status: two games share a save folder), 148 `never_backed_up` (Status), 149 `folders`
  command, 151 `nas_answer_ms` (Status, "slow" over 500 ms), 154 `MIN_PYTHON` check in `main()`, 157 automatic RomM
  sync recorded in `State/romm-auto.json` and shown in Status, 158 `romm unlink --gone` (`romm.unlink_gone`), 167 `log`
  command, 189 test that the Settings list keeps its order.
- Read-only dry run of the new checks against the live Games.json (module loaded from the scratch build, nothing
  written in the live folder): shared folders = Call of Duty MW4 / MW4 (2026), Pokopia / Pokemon Pokopia Recomp; never
  backed up = none; `folders` matches TESTING 3b.
- Installed with `upgrade` twice (second time with the version.json fix), `cmp` on the three files, `run_all` 311/311 on
  the installed files. Final package copied over the first one on the NAS and in `Backups/Packages` (logged in
  `docs/DATA_CHANGES.md`).
- Docs: TODO (header 14.8.7, 142 done, 146-195), TESTING (14.8.7, 311 checks, steps 16.6-16.11, section 15 note),
  DATA_CHANGES, CLAUDE.md (version, `.parent` rule), README (version), this file.

**Decisions made (and why)**
- Only small, read-only or asked-first features this round: there was an hour, and nothing may change user data by
  itself. `folders` reports and never deletes, because the user wants to tidy folders by hand.
- The shared-folder check leaves out games with Include/Exclude, per-card/per-title (`Virtual`) games and `zEmu_`
  whole-emulator copies: the first dry run listed about 30 such pairs, all intended. "Never backed up" counts a
  record with only a `digest` (v12 records have no `last_backup`): the first dry run wrongly listed 148 games.
- `MIN_PYTHON = (3, 8)`: the file parses with 3.8 grammar and uses no 3.9+ library calls (checked with `ast` and grep).
- Same version rebuilt for the bug fix (as with 14.8.6), because no device had installed the first 14.8.7 yet.

**Open threads**
- User: TESTING 16.6-16.11; delete `_GameSaveManager\_GameSaveManager settings` by hand; decide on the two shared-folder
  pairs; pick the next ideas from 146-195 (Claude's suggestion: 156 restore drill, 195 free-space before restore,
  150 NAS write test, 173 Exclude suggestions, 188 NasConnect.bat).
- Deck: install 14.8.7 with `U`.

**Errors**
- Found while installing: the program folders had already been moved at 14:36 (the user, on the Deck), and the 14.8.6
  `share_settings` passed `folder.parent` as the NAS root, which writes `version.json` into
  `_GameSaveManager\_GameSaveManager settings`. Fixed in 14.8.7 (test 12); the stray folder is left for the user.
- First dry run: too many false positives (see Decisions); fixed before the install.
- The first package stayed on the NAS after the reinstall (Upgrade keeps an existing zip); copied over by hand, logged.
- Bash heredocs halved backslashes again (a patch script failed with a `\u` error); scripts with paths are now written
  with the Write tool and run from the scratchpad.

### 2026-12-09 14:30 — 14.8.6: RomM folder saves, automatic RomM sync, one NAS program folder; grouped layout applied
**What was done**
- `layout --apply` on the PC (the Deck had reported 14.8.4): 71 folders moved on the NAS and 71 in the PC's local folder
  into `Emu/...`; logged in `docs/DATA_CHANGES.md`.
- 14.8.6 built in `Testing/14.8.6/` (copies edited, package `GameSaveManager-v14.8.6.zip`), installed with Upgrade,
  files compared with `cmp`, `run_all.py` 283/283 on the installed files. Package copied to the NAS updates folder.
- `romm.py`: `save_payload` (file or zip), `zip_bytes` (stored, sorted, fixed 1980 date: same files = same MD5 on PC and
  Deck), `zip_targets` (refuses `..`, absolute names, drive letters, names outside a save location), fetch of a zip
  backs up first then writes each file atomically, links record `kind`; `plan_one` state `gone` (GONE HERE);
  `auto_sync` (no questions, only logs conflicts / gone, `AUTO_TIMEOUT` 8 s); `GAMECUBE_CODES["GKLE"]` = LOTR: The
  Return of the King.
- `savemanager.py`: Settings item 21 `RommAutoSync` (appended at the end), `romm_auto_sync` called at the end of
  `cmd_syncall`, after `pre_launch_check` and after the post-game backup; `nas_dir` / `program_folder_moves` /
  `devices_behind` and `layout --apply|--undo` for one `_GameSaveManager/` folder (gate `PROGRAM_DIR_MIN_VERSION`
  14.8.6); every `primary / NAS_...` use now goes through `nas_dir`.
- `tests/test_1486.py` (26 checks, fake RomM server that keeps uploads); `tests/test_1481.py` check 4e updated
  (multi-file saves can now be linked).
- Docs: `docs/TESTING.md` (14.8.6; new 3b empty NAS folders; RomM section 12 rewritten to 15 steps; Deck 13.1-13.2;
  section 15 rewritten for the applied layout and the program folder move), `CHANGES.txt`, `docs/TODO.md` (140-145),
  `docs/ROMM_PLAN.md`, `docs/ARCHITECTURE.md`, `docs/DATA_CHANGES.md`, `CLAUDE.md` (nas_dir rule, journal rule),
  `README.md`, both guides (RomM section). Copies from before: `Testing/14.8.6/docs-before/`.

**Decisions made (and why)**
- Grouped layout applied now: the user said the Deck was updated, and its version.json showed 14.8.4 (the gate is
  14.8.0). Renames only, reversible with `layout --undo`.
- Program folders NOT moved yet: a Deck on 14.8.5 does not know `_GameSaveManager/` and would make the old folders
  again and share settings through them; so the move is gated on 14.8.6 on every device.
- Folder saves go to RomM as an uncompressed zip: compression output can differ between zlib versions on the PC and the
  Deck, which would make the same save look changed. RomM's player cannot use the zip; it is a safe copy.
- Links made before 14.8.6 (no `kind`) stay single files, so the 27 existing links behave as before.
- GONE HERE added after seeing the real `romm list`: five cards the user merged when sorting the PS1 cards would have
  been fetched back from RomM. A save synced before and missing here is now never fetched without the user's F.
- `RommAutoSync` defaults to off: the user turns it on after a few manual syncs look right.
- Empty NAS folders: the user tidies them by hand (their choice, to avoid deleting the wrong thing); TESTING 3b lists
  them and says only Blue Prince, PEAK, Sifu are worth deleting (the rest belong to games still in Games.json).
- GKLE is LOTR: The Return of the King (the user remembers playing it, not Pokémon XD).

**Open threads**
- The Deck installs 14.8.6, then `layout --apply` on the Deck (its local folder) and on the PC (program folders).
- `romm list` on the PC now shows: Castlevania SOTN and Suikoden to send; Parasite Eve (USA) (Disc 1)_1 to fetch
  (RomM's copy differs — the user checks first, TESTING 12.3); GONE HERE for MGS (Europe)_1, MGS_1, Parasite Eve (USA)_1,
  Parasite Eve_1, Parasite Eve_2 (the user unlinks them if the merge was on purpose, TESTING 12.4).
- Not tried on the user's screen: everything in 14.8.6 (only automated tests and read-only `romm list` / `status`).

**Errors**
- The first 14.8.6 build had no GONE HERE; rebuilt and reinstalled as the same version before the Deck took it; the NAS
  copy was replaced (logged in DATA_CHANGES).
- A Bash heredoc halved a backslash in a patch (`\n` in an f-string); redone from a script file written with the Write
  tool (known quirk: write patch scripts with Write, not heredocs).
- Status shows 4 unfinished uploads: three are old markers from October (Blue Dragon Recomp, ONE PIECE Grand Gourmet,
  The Blood of Dawnwalker; `repair --fix` removes them), one was the Deck uploading at that moment.

### 2026-12-09 12:45 — 14.8.5: upgrade list once per version, NAS keeps three packages, TESTING.md
**What was done** — `package_versions` (one line per version, this device's copy first; menu U shows the newer one and
`A` for all), `tidy_nas_updates` (newest three in the NAS updates folder, the rest moved to `older/`, run once by hand
because the old installer does not call it); `tests/test_1485.py`; `docs/TESTING.md` written (sections 0-18).
Commit 13252c4.
**Decisions made** — Nothing is deleted on the NAS, only moved to `older/` (user data rule). One `_GameSaveManager` NAS
folder recommended and planned (became 14.8.6).
**Open threads** — The user's questions answered in chat: why only ~27 RomM saves (folder saves), whether `romm sync`
must be typed each time (became 14.8.6), no saves lost (audit below).
**Errors** — The tidy did not run on install (the installer is the old version's); ran `tidy_nas_updates` by hand.

### 2026-12-09 morning — 14.8.1 to 14.8.4: Deck gaming mode, RomM link, installer fix, link --all
**What was done**
- 14.8.1: Deck gaming mode (`gaming_mode`, `big_menu` / `big_choose`, key and joystick readers, Konsole fullscreen;
  RECENT GAMES, SAVES CHANGED ON BOTH DEVICES, unsaved-session line), game menu 14 / `pullnow`, `romm.py` (pair, status,
  link, unlink, list, sync; two-way by MD5 like the NAS digests; backup before every fetch).
- 14.8.2: installer fix — `package_program_files` + `restore_missing_program_files` (the OLD version's installer copies
  files, so 14.8.0 never installed `romm.py`).
- 14.8.3: `pairing_code_forms` — RomM 5.4.1 shows letters and digits (`7PR2-3TF6`); 14.8.1 kept only digits.
- 14.8.4: `romm link --all` (`suggest`: GameCube code via title ID / `[CODE]` / `GAMECUBE_CODES`, Switch title ID,
  `title_score` with numbers and "remaster" required to agree, `GOOD_MATCH` 0.72); own slot per memory card.
- The user paired RomM, linked Castlevania, then ran `link --all` and synced about 27 games.
**Decisions made** — RomM two-way (user: "everything on the most up to date"). `RomM.json` local only (never NAS, never
git). Only single-file saves at first (RomM keeps one file per save). Deck testing later by the user.
**Open threads** — Folder saves and auto-sync (done in 14.8.6). Deck gaming mode untested.
**Errors** — Pairing refused correct codes (digits-only stripping; fixed 14.8.3). Dry run matched Metroid Prime
Remastered to Metroid Prime 4 and GALE to the word "Gale" (fixed by number/remaster sets and code-only matching).
`run_all.py` once counted a test that crashed as ok (now a non-zero exit counts as failed). Tools menu RomM items were
first inserted before the 14.8.0 item (moved to the end: menu numbers never move).

### 2026-12-09 early — 14.7.6 to 14.8.0: speed, play time, PCSX2 folder card, grouped folders
**What was done** — Dashboard 36 s -> 6 s and preview 60 s -> 17 s (`analyze_many` thread pool, records read 8 at a
time, scandir sizes); `newer_on_nas` 1.4 s -> 0.1 s; play time (`record_session`, game menu 13 status); waiting-upload
rule fixed (`local_backup_waiting`: digest differs AND local newer); `remove_empty_folders` never raises
(`zEmu_GC - Dolphin` "Access is denied"); unfinished sessions and `back_up_unfinished`; Games.json entry
`zEmu_PS2 - PCSX2 folder card` (14 `PS2 - ...` games from `Mcd001_converted.ps2`); 14.8.0 grouped folders
(`game_dir`, `game_folders`, `LAYOUT_FILE`, `layout` preview / `--apply` gated on 14.8.0 / `--undo`).
**Decisions made** — Grouping by name prefix with fallback to the root, so a half-done move never hides a backup;
gate on the other device's reported version.
**Open threads** — Applied on 2026-12-09 14:04 (entry above).
**Errors** — Status "waiting" first compared dates (false positives), then digest only (flagged older local backups);
final rule needs both. `repair` missed "Lost" copies without `--deep` (added).

### 2026-12-09 — Audit: have any saves been lost? (answer: no)
**What was done** — Every NAS game folder compared with Games.json and its own record (read only).
**Decisions made** — Nothing deleted. Results: Smash N64 / Sonic 4 ep1 / ep2 NAS copies empty since 2026-10-19
(`repair --fix` refills the first two); 26 folders made July-September and never filled (TESTING 3b); old `zEmu_*`
folders kept; BloonsTD6, Braid, Blue Prince, PEAK, Sifu in no Games.json copy since 2026-10-29; the 14 PS2 games have no
NAS folder until their first backup.
**Open threads** — User tidies by hand (TESTING 3b); `repair --fix` (TESTING 3.2).
**Errors** — None.

## Older facts kept for reference
- Shared settings: first NAS copies 2026-12-06 20:26 (PC) and 20:28 (Deck). On 2026-12-07 03:22 the PC took the Deck's
  changes (2 games added, `Catagory: Telltale` on 8 games, old Source keys back on 5 emulator entries, TODO 95).
- Document copies from before the 2026-12-07 edits: `Backups\Docs\pre-docfix-20261207-0317`.
- The user set `ProgressAfterSeconds: 3`; `SwitchUnify` is false. Switch phase 2 answer recorded as Eden; nothing applied.
- Manic Emu iCloud sync: design only (`docs/DESIGN_NOTES.md`); the iCloud folder is read-only for this program.

### 2026-12-08 — 14.7.1 to 14.7.5: repairs, tools, data fixes asked for by the user
**What was done** — Pasted-path repair at load (`repair_pasted_paths`, lone `\` -> `\\`, dated copy first);
`config_typos`, `config_notes`, `warn_low_space`; commands `versions` (`--compare`, `--extract`), `export`, `bundle`,
`testrules`, `space`, `schema`, `repair`, `status --problems`; versions reported on the NAS (`note_version_on_nas`);
shared-settings fixes. User data (all with copies, in `docs/DATA_CHANGES.md`): removed `The Legend of Zelda - Ocarina
of Time (2026)` (Process eglantine; the lichii one stays); Pokopia Source
`D:\Quiver Launcher\Ports\Switch 2\PokopiaRecomp\save\account`, Process `Recompia` (Claude's pick from `Recompia.exe`;
the user only said "a different process"); 16 duplicate keys removed from 13 entries.
**Decisions made** — Relaxed rules (user, 2026-12-06/07): program files in the live folder may change with a dated
backup; user data only through `edit_games_json` with a copy, every removal logged. Holiday mode low priority.
**Open threads** — Pokopia duplicate entry (TODO 98); Sonic 4 ep2 (TODO 122).
**Errors** — Heredocs halve backslashes (broke patch strings); patch scripts are written with the Write tool since.

## The top part of SessionHandoff.md until 2027-01-02 (history, not in force)

Read `CLAUDE.md` first, then this file. Planned work: `docs/TODO.md`; what the user tests by hand: `docs/TESTING.md`; edits to user data:
`docs/DATA_CHANGES.md`. Journal entries before 2026-12-22: `docs/HANDOFF_ARCHIVE.md`.

**How this file is kept (user, 2026-12-09):** do not wait for the end of a session. Add a journal entry after every finished piece of work,
after every decision, and whenever the task changes, with four headings: What was done / Decisions made / Open threads / Errors.
Newest entry first. "Current state" below is rewritten each time.

### Start here in a new chat

1. This section and "Current state" are enough to begin. Read "Next task" when the user says to go on; the journal only for the reason behind something.
2. `git status` and `git log -3` in the main folder: clean, and `main` = `origin/main`. `python savemanager.py version` = the version below.
3. Work in a git worktree of its own, cut from `main` (`git worktree add -b next/<version> Testing/wt-<version> main`), never in the main folder: that is the live program.
4. The user gave a standing yes on 2026-12-22 / 23: build what is good for the project from `docs/TODO.md`, install a version when it is ready, commit and push. Still ask before
   anything in the "Ask first" rule of `CLAUDE.md` and before any change to the user's own data. Be sparing with tokens: small fresh chats, no agents where one session will do.

### Release, step by step (as done for 15.8.1 to 16.0)
Version in `savemanager.py` and the first line of README, CLAUDE, TODO and this file · `CHANGES.txt` · suite in the worktree · copy the changed program files to `Testing/<version>/` ·
`python -B -I tools/build_package.py --overlay Testing/<version>` **in the main folder** (a worktree lacks three files) · suite on the unpacked package · no game open ·
`python savemanager.py upgrade Testing/<version>/GameSaveManager-v<version>.zip` · compare every file with the package · `git reset --mixed <branch>` in the main folder (only when `main` is
an ancestor and nothing else is changed there), then `git restore` for the documents and tests · suite again · push · look at GitHub's run.
All of this is in two scripts for Git Bash (local, not tracked), run from inside the worktree: `Testing/release-help/step1.sh <version>` (package, both suites side by side), and when both say
0 failed `Testing/release-help/step2.sh <version> "<commit message>"` (stops when a game is open; commit, Upgrade, compare, move `main`, suite on the installed version, push). It replaces `1326`
in this file by the number of checks. After the commit remove the worktree and its branch.

### How the chats work (user, 2026-12-23)
One main chat plans, decides, reviews and changes the code that touches saves. All questions and reports to the user go with one short SendMessage to the questions chat
`local_d07da19d-e5ff-43f4-9b8e-04e76471d89e` ("ANSWER HERE"): only for an installed version, a decision, or something the user must do. A yes for anything under "Ask first", the user's data, deleting
or GitHub must be quoted there in the user's own words. Work is given out only when it is clear, separate and long enough (Sonnet, low or medium: texts, documents, menus, simple tests, searches);
at most one attacker for a change that touches saves; one writer at a time on `savemanager.py`; 3 to 5 related items in one version. The user: "keep implementing improvments if needing permission".
Small faults from the user's testing are collected for the next version, not given one of their own; only a fault that can lose or mix up a save gets a version at once (the user, 2026-12-23). After 15.9.36 nothing new is installed until the user has tested on the Deck and says go on ("it seems like it keeps making
single implements too quick for me to test"). No workflows, no ultracode: at most one attacker for a change that touches saves. Never pause because the
5-hour limit is near: work until it is hit and go on after the reset (the user, several times).

### Current state

- **Versions:** PC 16.7 (installed 2027-01-01; rollback `python savemanager.py upgrade --rollback`). The PC watcher starts with Windows, has an icon by the clock and changes to a new
  version by itself. Deck: 16.6 (its log on the NAS); 16.7 waits in `_GameSaveManager\updates`.
- **Git:** `main` holds everything up to 16.7, pushed (2027-01-01). Not tracked on purpose: `SwitchTitles.json`, `Categories.json`, `__pycache__` (since 2026-12-14; older copies are still in the public
  history), `RomM.json`, Games.json, `Save folders.md`, `Testing/`. The user's old transfer script is in `tools/old/` (not tracked).
- **Worktrees left:** `Testing/wt-15.9.3` is only an empty folder that Windows held on to (it can be deleted); `Testing/wt-15.9.0` (branch `next/15.9.1`, can be used again); under `.claude/worktrees`: `deck-watcher-d954e1` and `faults-15-9-0-4f9de2` (both joined, they belong to
  two finished chats) and two older ones that are not from this work (`game-save-manager-setup-8f081a`, `program-upgrade-features-1b2696`).
- **Tests:** `python -B -I tests/run_all.py` = 2169 checks (16.7) (about 1.7 minutes; with `GSM_TEST_JOBS=8` a good minute), all pass on the installed 16.0. GitHub Actions runs them on Windows and Linux at every push of `main`, and the
  Deck's own parts on a real Linux (`tests/deck_real.py`, 19 checks). Random days on made-up devices: `tools/random_days/many.py` (since 15.9.14 also linked programs, Switch emulators, the watcher and the sender). AutoTester: 36 off-screen steps, all ok on
  15.9.2 (2026-12-23), on 15.9.4 only 6.3, 13s.1 and 13t.3 again (ok; not in `TEST_NOTES.md`: a run with `--only` rewrites that file with those steps alone, so it was put back); 5 on-screen steps only take pictures that someone must look at (last run 2026-12-21). Full notes: `docs/TEST_NOTES.md`.
- **Conflicts:** nobody set a `ConflictPolicy`, so `Furthest` counts for every game since 15.9.2; it decides for five games (`saveread.SETTLES`), for all others the program asks.
- **NAS layout:** grouped (`Emu/Switch`, `Emu/DuckStation`, `Emu/Dolphin GC USA|EUR`, `Emu/Whole emulators`, `Emu/PS2`); program folders in `_GameSaveManager\settings|shared|updates|logs`,
  layout file `_GameSaveManager\layout.json`. A stray `_GameSaveManager\_GameSaveManager settings\` is for the user to delete by hand.
- **RomM:** PC paired with the user's RomM 5.4.1 (NAS). `RommAutoSync` is ON (Sync all runs it), 95 linked games; 6 by name wait for the user (`romm update` in More tools).

### Next task
What the user finds with TESTING 13zz (first), 13zy, 13zx, 13zw, 13zv, 13zu, 13zt and 13zs. Look at the Deck's log for the lines `LEFT` after they close the menu there twice: they say whether the end was quick, was cut off, or the
window had to be closed. Open from the test of 16.0: `zEmu_GC - Dolphin` (below). After every change to backup, fetch, Sync or launch: random days and `together.py` (words in CLAUDE.md). **Never give a test the live folder as its program folder**; it refuses.

### Waiting on the user
1. **The Deck, first of all:** Upgrade to 16.0 (menu U), then Sync all (done on 15.9.27 on 2026-12-23: it worked, only Zelda Echoes of Wisdom was not sent, which 15.9.32 repairs). Then switch on the timer
   (TESTING 13p) and the watcher (13r). Then 13d / 13e and 13c (Donkey Kong / Zelda on the Deck, `steamsetup` there).
2. **The PC:** program names: 30 written on 2026-12-23 from the user's list, not checked against installed games; take `Witchlight Notes` and `Dragon Age 1 Mods` off the list of names (13zo.3); the setting `LaunchHandsOver` if wanted (13u.1, 13u.2); 13w, 13v (gaming mode), 13u, 13t, 13s.
3. **To decide:** which entry of Call of Duty Modern Warfare 4 may go (two point at one folder) · six Steam shortcuts whose program is gone (`moved` lists them) · `Sonic 4 ep2` (TODO 122: its NAS
   copy is empty and there is no save on the PC, but the version of 2026-10-19 on the NAS holds the save: Restore puts it back) · Parasite Eve (USA) (Disc 1): 1:36 h here, 2:04:55 in older versions · keep or delete the two mixed-up Deck conflict copies (every file in
   them is also kept under its right game) · Crash Bash and Tomb Raider PS1 cards exist only in the NAS backup · the shared test-mark writer replacing its older notes (all three projects).
4. **RomM:** confirm Mario Kart World, FEFW ROM and Crash Tag Team Racing (ROMM > LINK NEW GAMES, or More tools). 11 ID-named Switch games and Devil May Cry 3 SE are not in RomM at all: only
   adding the ROMs there makes a link possible. The file `Metroid Prime [010012101468C000].nsp` is titled "Metroid Prime 4: Beyond" there (RomM's match is wrong; the link goes by the file).
5. **Older screen tests:** 13o, 13m, 13n, 13l in Big Picture (does Steam's button stay on Stop, does the Steam Controller move the menu: 13l.2, not proven), 13k, 13j (flicker, controller,
   Sync all linking), 13g (watcher: icon, menu, stop, a fetch from the Deck), 13h, sections 2-8, 12 (RomM), 15, 16; `repair --fix` (3.2); Pokopia entries (TODO 98);
   RetroAchievements (TODO 139).
6. Mark items for the next night run with **[overnight]** in `docs/TODO.md` (the queue at its top).

### Open threads for Claude
- After the Deck installs 16.0: check `settings\Deck\version.json` and the Deck's logs in `_GameSaveManager\logs\Deck`.
- RomM: the user's report from TESTING 12.15 (does RomM's player read `.mcd` / `.gci`?).
- Ideas not started: splitting shared PS1 cards (TODO 143), Manic Emu bridge (TODO 108), a Decky plugin on top of the Deck watcher (TODO 65).
