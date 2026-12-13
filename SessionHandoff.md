# Session Handoff — Game Save Manager 14.8.6

Last updated: 2026-12-09 14:30. Read `CLAUDE.md` first, then this file. Planned work: `docs/TODO.md`; what the user
tests by hand: `docs/TESTING.md`; edits to user data: `docs/DATA_CHANGES.md`.

**How this file is kept (user, 2026-12-09):** do not wait for the end of a session. Add a journal entry after every
finished piece of work, after every decision, and whenever the task changes. Every entry has four headings:
What was done (commands, files, features) / Decisions made (and why) / Open threads (unfinished, pick up next time) /
Errors (what went wrong, how it was handled). Newest entry first. "Current state" below is rewritten each time.

## Current state

- **Built, not installed:** 15.1.0 (PC watcher, commit 81bcac5) and 15.2.0 (later small items) on the branch `overnight/2026-12-13`.
- **Versions:** PC 15.0.0 (installed 2026-12-12 23:02 by Upgrade; rollback `python savemanager.py upgrade --rollback`).
  Deck (now 14.8.19, updated 2026-12-12 03:54); the 15.0.0 package waits in `_GameSaveManager\updates` on the NAS. Until
  the Deck runs 14.8.9 it does not find `_GameSaveManager\layout.json`: no emulator backups on the Deck before that.
- **Git:** everything up to 15.0.0 committed and pushed (standing permission: commit + push after each tested,
  installed update; never user data, never `RomM.json`). Left out on purpose: `SwitchTitles.json`, `Categories.json`,
  `__pycache__`, `Ryujinx and Yuzu Save Game Transfer Script.bat` (TODO 92: still tracked from old commits).
- **Tests:** `python -B -I tests/run_all.py` = 505 checks, all pass on the installed 15.0.0 (605 with 15.2.0 on the branch `overnight/2026-12-13`). `docs/COMMANDS.md` is made by
  `tools/commands_doc.py` (run it after adding a command).
- **NAS layout:** grouped since 2026-12-09 14:04 (`Emu/Switch`, `Emu/DuckStation`, `Emu/Dolphin GC USA|EUR`,
  `Emu/Whole emulators`, later `Emu/PS2`). Program folders together in `_GameSaveManager\settings|shared|updates` since
  14:36 (the user ran `layout --apply` on the Deck). Layout file: `_GameSaveManager\layout.json`
  (moved there 2026-12-10 01:01, user's choice). Device logs: `_GameSaveManager\logs\<device>\` (14.8.9). A stray `_GameSaveManager\_GameSaveManager settings\` (two `version.json`, 14.8.6 bug,
  fixed in 14.8.7) is for the user to delete by hand.
- **RomM:** PC paired with the user's RomM 5.4.1 (NAS, port 8080). ~27 single-file saves linked and synced by the user.
  `RommAutoSync` is OFF (the user turns it on in TESTING 12.11).

### Waiting on the user
00. **Overnight 2026-12-13 + second part to 12:50 (branch `overnight/2026-12-13`, not merged, not pushed, not installed):** install with
   `tools/release.py --install` (reports in `Testing/OVERNIGHT_STATUS.md`), try TESTING 13g and 13h (13h.1-13h.14), then merge and push.
0. **TESTING 13c (14.8.12):** settle Donkey Kong on the Deck (keep the Deck's save), decide which Zelda save is real,
   run `steamsetup` on the Deck so emulator games go through the launch option (14.8.13: `--group Emulators`, or G
   in the first question, to do only those).
1. Hands-on testing, `docs/TESTING.md` (nothing tried on the user's screen since 14.6.1): sections 2-8 first, then 12
   (RomM, incl. the Parasite Eve and GONE HERE cards), 13 (Deck upgrade to 14.8.6 + gaming mode), 15 (Deck grouping,
   then the program folder move), 3b (delete Blue Prince / PEAK / Sifu NAS folders by hand if wanted).
1b. 14.8.7 checks, TESTING 16.6-16.11: Status's two shared-folder pairs (Call of Duty MW4 and MW4 (2026); Pokopia),
   `folders`, `log`, `romm unlink --gone`, and deleting the stray `_GameSaveManager settings` folder by hand.
   14.8.8 checks, TESTING 16.12-16.22; 14.8.9 gaming mode, TESTING 13b. Which of the open ideas in TODO 146-195 to build next.
2. `repair --fix` (refills Smash N64 and Sonic 4 ep1 NAS copies) — TESTING 3.2, user runs it.
3. Sonic 4 ep2: its save is not on the PC; restore one of its three NAS versions if wanted (TESTING 3.4).
4. Pokopia vs Pokemon Pokopia Recomp: which entry stays (TODO 98).
5. RetroAchievements (TODO 139): what the user wants from it; needs their RA user name and web API key.
6. Which of TODO 125-138 to build next; Switch phase 2 step 1 (`docs/SWITCH_UNIFY_PLAN.md`) when agreed.

### Open threads for Claude
- Program folders are moved (14:36): after the Deck installs 14.8.19, check that `settings\Deck\version.json` gets a
  new time and PC Status / `devices` show "Deck ... 14.8.19"; read the Deck's logs in `_GameSaveManager\logs\Deck`.
- RomM: the user's report from TESTING 12.15 (does RomM's player read `.mcd` / `.gci`?).
- Ideas not started: splitting shared PS1 cards (TODO 143, user did it by hand), Manic Emu bridge (TODO 108),
  `NasConnect.bat` (TODO 91).

## Journal

### 2026-12-13 15:00 — NasConnect.bat dropped (TODO 91 / 188)
**What was done**
- Taken off `PROGRAM_FILES` and the health check's list; ARCHITECTURE corrected.

**Decisions made (and why)**
- User, 2026-12-13: keep only if important; the NAS auto-connect replaced it, so it goes.

**Open threads**
- None.

**Errors**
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
  folders (profiles 1390583505, 1724846040, 19627, 322981216, 370052096, 85799292 and the copy `Res2 Backup`); the
  user's profile is 85799292 (newest timestamp in loginusers.vdf, 763 shortcuts). The desktop .lnk existed; its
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
