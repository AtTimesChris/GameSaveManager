# Session Handoff — Game Save Manager 15.6.0

Read `CLAUDE.md` first, then this file. Planned work: `docs/TODO.md`; what the user tests by hand: `docs/TESTING.md`; edits to user data:
`docs/DATA_CHANGES.md`. Journal entries before 2026-12-13: `docs/HANDOFF_ARCHIVE.md`.

**How this file is kept (user, 2026-12-09):** do not wait for the end of a session. Add a journal entry after every finished piece of work,
after every decision, and whenever the task changes, with four headings: What was done / Decisions made / Open threads / Errors.
Newest entry first. "Current state" below is rewritten each time.

## Current state

- **Versions:** PC 15.6.0 (installed 2026-12-16 about 03:55; 15.5.0 at 01:40; 15.4.3 at 00:30; 15.4.0 on 2026-12-15 12:22; 15.3.1 on 2026-12-14 23:49; 15.3.0 at 17:02; 15.2.3 at 15:12, 15.2.2 at 14:20 by Upgrade: the overnight branch `overnight/2026-12-13` merged with 15.1.1-15.1.3; rollback
  `python savemanager.py upgrade --rollback`). The PC watcher starts with Windows (the user's `pcwatch --install`, 2026-12-14 10:08) and has an
  icon by the clock. Deck: 14.8.21; the newest package waits in `_GameSaveManager\updates` on the NAS.
- **Git:** `main` holds everything up to 15.6.0, pushed. Not tracked on purpose: `SwitchTitles.json`, `Categories.json`, `__pycache__` (since
  2026-12-14; older copies are still in the public history), `RomM.json`, Games.json. The user's old transfer script is in
  `tools/old/` (not tracked).
- **Tests:** `python -B -I tests/run_all.py` = 826 checks (1.5 minutes, four files at a time), all pass on the installed 15.6.0. AutoTester: `AutoTester/` (30 off-screen ok; 5 on-screen ok; full notes in `docs/TEST_NOTES.md`). `docs/COMMANDS.md` is made by
  `tools/commands_doc.py`. Releases: `tools/release.py`.
- **NAS layout:** grouped (`Emu/Switch`, `Emu/DuckStation`, `Emu/Dolphin GC USA|EUR`, `Emu/Whole emulators`, `Emu/PS2`); program folders in
  `_GameSaveManager\settings|shared|updates|logs`, layout file `_GameSaveManager\layout.json`. A stray `_GameSaveManager\_GameSaveManager settings\`
  is for the user to delete by hand.
- **RomM:** PC paired with the user's RomM 5.4.1 (NAS). `RommAutoSync` is ON (Sync all runs it). 27 links before 15.3.1; 15.3.1 finds 56
  more certain ones (the next Sync all links them), 6 by name wait for the user (`romm update` in More tools).

### Waiting on the user
0000. TESTING 13m and 13n. Decide: Parasite Eve (USA) (Disc 1): 1:36 h here, 2:04:55 in older versions; delete or keep the two mixed-up Deck conflict copies
   (every file in them is also kept under its right game); Crash Bash and Tomb Raider PS1 cards exist only in the NAS backup.
000. TESTING 13l in Big Picture: does Steam's button stay on Stop, and does the Steam Controller move the menu (13l.2, not proven)?
00. TESTING 13k (15.4.0). RomM: confirm Mario Kart World, FEFW ROM and Crash Tag Team Racing (ROMM > LINK NEW GAMES, or More tools). 11 ID-named Switch
   games and Devil May Cry 3 SE are not in RomM at all: only adding the ROMs there makes a link possible.
0. TESTING 13j (15.3.1: Big Picture flicker and controller, Sync all linking, More tools RomM item). In RomM: the file
   `Metroid Prime [010012101468C000].nsp` is titled "Metroid Prime 4: Beyond" (RomM's match is wrong; the link goes by the file).
1. TESTING 13g (watcher: icon, menu, stop, restart after the next Upgrade, findsaves speed, a fetch from the Deck) and 13h (the 15.2.0 items).
2. The Deck: update to 15.2.1 (Upgrade, menu U), then TESTING 13d / 13e.
3. Older open items: TESTING 13c (Donkey Kong / Zelda on the Deck, `steamsetup` there), sections 2-8, 12 (RomM), 15, 16; `repair --fix`
   (TESTING 3.2); Sonic 4 ep2 (3.4); Pokopia entries (TODO 98); RetroAchievements (TODO 139).
4. Mark items for the next night run with **[overnight]** in `docs/TODO.md` (the queue at its top).

### Open threads for Claude
- After the Deck installs 15.2.1: check `settings\Deck\version.json` and the Deck's logs in `_GameSaveManager\logs\Deck`.
- RomM: the user's report from TESTING 12.15 (does RomM's player read `.mcd` / `.gci`?).
- Ideas not started: splitting shared PS1 cards (TODO 143), Manic Emu bridge (TODO 108).

## Journal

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
