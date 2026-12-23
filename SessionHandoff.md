# Session Handoff — Game Save Manager 15.9.1

Read `CLAUDE.md` first, then this file. Planned work: `docs/TODO.md`; what the user tests by hand: `docs/TESTING.md`; edits to user data:
`docs/DATA_CHANGES.md`. Journal entries before 2026-12-15: `docs/HANDOFF_ARCHIVE.md`.

**How this file is kept (user, 2026-12-09):** do not wait for the end of a session. Add a journal entry after every finished piece of work,
after every decision, and whenever the task changes, with four headings: What was done / Decisions made / Open threads / Errors.
Newest entry first. "Current state" below is rewritten each time.

## Current state

- **Versions:** PC 15.9.1 (installed 2026-12-23 01:34; rollback `python savemanager.py upgrade --rollback`). The PC watcher starts with Windows and has
  an icon by the clock; it changes to a new version by itself. Deck: 15.6.0 (its log, 2026-12-21); 15.9.1 waits in `_GameSaveManager\updates`.
- **Git:** `main` holds everything up to 15.9.1, pushed. Not tracked on purpose: `SwitchTitles.json`, `Categories.json`, `__pycache__` (since
  2026-12-14; older copies are still in the public history), `RomM.json`, Games.json. The user's old transfer script is in
  `tools/old/` (not tracked).
- **Tests:** `python -B -I tests/run_all.py` = 1302 checks (about 1.7 minutes, four files at a time, slowest first), all pass on the installed 15.9.1. GitHub runs them on Windows and Linux at
  every push of `main`, and the Deck's own parts on a real Linux (`tests/deck_real.py`). Random days on made-up devices: `tools/random_days/many.py`. AutoTester: `AutoTester/` (32 off-screen ok; 5 on-screen steps only take pictures that someone must look at, last run 2026-12-21; full notes in `docs/TEST_NOTES.md`). `docs/COMMANDS.md` is made by
  `tools/commands_doc.py`. Releases: `tools/release.py`.
- **NAS layout:** grouped (`Emu/Switch`, `Emu/DuckStation`, `Emu/Dolphin GC USA|EUR`, `Emu/Whole emulators`, `Emu/PS2`); program folders in
  `_GameSaveManager\settings|shared|updates|logs`, layout file `_GameSaveManager\layout.json`. A stray `_GameSaveManager\_GameSaveManager settings\`
  is for the user to delete by hand.
- **RomM:** PC paired with the user's RomM 5.4.1 (NAS). `RommAutoSync` is ON (Sync all runs it). 27 links before 15.3.1; 15.3.1 finds 56
  more certain ones (the next Sync all links them), 6 by name wait for the user (`romm update` in More tools).

### Waiting on the user
**First, on the Deck:** Upgrade to 15.9.1 (menu U), then Sync all: it fetches the three repaired Mario saves. Do not start those games on the Deck before that, and
switch the timer (13p) and the watcher (13r) on only after it.
00000. TESTING 13o, and on the Deck 13p (switch the timer on). `Sonic 4 ep2`: its NAS copy is empty and this PC has no save of it (TODO 122): restore a version or drop the entry. Say yes or no: the
   shared test-mark writer replacing its older notes (all three projects).
0000. TESTING 13m and 13n. Decide: Parasite Eve (USA) (Disc 1): 1:36 h here, 2:04:55 in older versions; delete or keep the two mixed-up Deck conflict copies
   (every file in them is also kept under its right game); Crash Bash and Tomb Raider PS1 cards exist only in the NAS backup.
000. TESTING 13l in Big Picture: does Steam's button stay on Stop, and does the Steam Controller move the menu (13l.2, not proven)?
00. TESTING 13k (15.4.0). RomM: confirm Mario Kart World, FEFW ROM and Crash Tag Team Racing (ROMM > LINK NEW GAMES, or More tools). 11 ID-named Switch
   games and Devil May Cry 3 SE are not in RomM at all: only adding the ROMs there makes a link possible.
0. TESTING 13j (15.3.1: Big Picture flicker and controller, Sync all linking, More tools RomM item). In RomM: the file
   `Metroid Prime [010012101468C000].nsp` is titled "Metroid Prime 4: Beyond" (RomM's match is wrong; the link goes by the file).
1. TESTING 13g (watcher: icon, menu, stop, restart after the next Upgrade, findsaves speed, a fetch from the Deck) and 13h (the 15.2.0 items).
2. The Deck: update to 15.9.1 (Upgrade, menu U), then TESTING 13d / 13e.
3. Older open items: TESTING 13c (Donkey Kong / Zelda on the Deck, `steamsetup` there), sections 2-8, 12 (RomM), 15, 16; `repair --fix`
   (TESTING 3.2); Sonic 4 ep2 (3.4); Pokopia entries (TODO 98); RetroAchievements (TODO 139).
4. Mark items for the next night run with **[overnight]** in `docs/TODO.md` (the queue at its top).

### Open threads for Claude
- After the Deck installs 15.9.1: check `settings\Deck\version.json` and the Deck's logs in `_GameSaveManager\logs\Deck`.
- RomM: the user's report from TESTING 12.15 (does RomM's player read `.mcd` / `.gci`?).
- Ideas not started: splitting shared PS1 cards (TODO 143), Manic Emu bridge (TODO 108).

## Journal

### 2026-12-23 01:45 — 15.9.1 built, installed and pushed

**What was done**
- `launch` hands its work to the PC watcher (setting `LaunchHandsOver`, default off, TODO 324): a note next to the lock file, the watcher renames it = its answer; no answer in 12 s
  = launch does it. A first save on a device never goes over a further one unasked. `pcwatch --names`, why a save waits, one line in the main menu, Q asks (286, 292, 295, 301).
- A fetch takes a save place that the other device lacks whole or not at all (a fault of 15.9.0 with two save places, found by random days).
- Installed with Upgrade, every file compared, suite on the package 1302 passed. `health` for real: 0 problems; 46 s when the disks and the NAS were asleep, 20 s after that.

**Decisions made**
- TODO 25 (mount the NAS again on the Deck) cannot work without the sudo password and is not needed: its automount connects again by itself.
- Gaming mode shows only the settings that do something on this device: the list was full.

**Open threads**
- The user: TESTING 13u, 13t, 13s; switch on LaunchHandsOver if wanted; 38 games without a program name (`pcwatch --names`); 6 Steam shortcuts whose program is gone (`moved` lists them).
- For Claude: the top line of `docs/TODO.md`.

**Errors**
- The main menu was opened once to look at it, so "What's new" was shown to me and will not come up again for the user (it is in `CHANGES.txt`).

### 2026-12-23 01:15 — 15.9.0 joined, attacked, installed and pushed

**What was done**
- Joined: the Deck watcher, the thirteen faults, the health check, `moved`, the policy Furthest, tests on GitHub (Windows, Linux, the Deck's parts with real services: 19 of 19).
- An attack with random days on made-up devices found four faults that 15.8.1 has too (TODO 332, `tests/test_1596.py`); fixed. After that 260 + 200 (power cuts) + 160 (two versions
  kept) worlds without a fault. Installed with Upgrade, every file compared; `health` for real: nothing waits, no wrapped save, Steam Cloud keeps 6 games as well.
- The double Ocarina entry left Games.json (`docs/DATA_CHANGES.md`).

**Decisions made**
- The user: keep improving with the tokens that are free, install the new version when it is ready, go on after it; sparing, because other projects go first.
- A save that was put back on purpose is never decided by AutoNewest or Furthest. Both changed is a question for the plain `backup` too.

**Open threads**
- 15.9.1: `launch` hands over to the watcher (324), the small items (25, 286, 292, 295, 301): unfinished work lies uncommitted in `Testing/wt-launch` and `Testing/wt-menu`.
- `health` still takes 54 seconds on the real PC: the NAS questions were not the slow part. Random days with a missing card: a few faults (7 lost, 6 replaced, 2 mixed of 200) that
  must be looked at; part of them is the made-up card itself. AutoNewest: Sync all sometimes does nothing and says nothing.
- `Call of Duty Modern Warfare 4 (2026)` and `Call of Duty Modern Warfare 4` point at one folder: the user decides.

**Errors**
- Two test runs were started in the wrong folder or on an old copy and said nothing about the new code; done again on the package itself.

### 2026-12-22 — 15.9.0: thirteen faults fixed on `claude/faults-15-9-0-4f9de2` (not installed, not merged)

**What was done**
- TODO 314-321, 326-329 and 330, each with checks in `tests/test_1590.py` (58). A reviewer then proved seven faults in the first form of these fixes and
  three older ones next to them; all ten are fixed (checks 46-57), its own scripts and 49 more random rounds with cut-off copies found nothing after that.
- Test 14819 2b changed: two equal emulator copies are kept once (321). Test 1465 failed after 21:00 (its three hours crossed midnight): now at midday.

**Decisions made**
- After a restore, no answer means no: the save waits in NEEDS YOU. A safety copy is left out only when the same save stays in Versions for a while yet.
- A place that was here and is gone (card out) is not made anew by a fetch. When it comes back and the NAS has another one, the user is asked.

**Open threads**
- `docs/PATCH_faults.md`: one line for `healthcheck.py`, which is changed in another worktree. Without it the check of all backups calls a copy without one place damaged.
- Not done: gaming mode's own RESTORE and UNDO do not ask the new question; `push_versions` can still bring a version whose content is on the NAS under another
  name; a place renamed in Games.json still makes the copy "cut off"; with VersionCount 1, UNDO can find an older save after one more backup.

**Errors**
- None open. Nothing was tried on a screen, a real NAS or a Deck.

### 2026-12-22 17:40 — 15.8.1 installed and pushed, three Mario saves repaired, the Longshot entry put back

**What was done**
- 15.8.1 installed with Upgrade (every file compared with the package), suite on the installed version: 912 passed; `main` moved to `fix/15.8.1` and pushed. The watcher restarted itself.
- The three wrapped saves restored on the PC, sent to the NAS and to RomM; Games.json entry of Longshot put back (`docs/DATA_CHANGES.md`). Longshot's own backup brought up to date
  (it stood still since 20 December).
- Ocarina of Time looked at: `Switch - 0400486024DEC000` (all emulators), `OoT Remake (Longshot Recomp)` and `The Legend of Zelda Ocarina of Time (2026)` are one save on the PC, kept the
  same by the step group. The last one points at the same Lichii folder as the first: a double. No Steam shortcut uses it, `zEmu_Switch - Lichii` covers its program name.

**Decisions made**
- The user: yes to all of it, and to the to-do items that are good for the project, without asking each time; separate chats are fine.
- Order: join the Deck watcher first, then the smaller faults on top of it, so that nobody edits the same file twice.

**Open threads**
- The Deck still has the wrapped saves until it has 15.8.1 and did a Sync all.
- TODO 329 (a restored version is called a conflict). The double Ocarina entry was removed at 17:40 with the user's yes.

**Errors**
- A script of mine asked the chooser with the games list not yet expanded: nothing was asked and one reminder was cleared; done again the right way, no save touched.


### 2026-12-22 16:10 — 15.8.1 built and tested (not installed): RomM zips, rejected saves, "keep mine"

**What was done**
- Branch `fix/15.8.1` in the worktree `Testing/wt-15.8.1`. Fixes for TODO 311-313, `tests/test_1581.py` (31 checks). Suite: 912 passed on the package.
- Two reviewers broke the first form in eight ways (a NAS that drops out emptied the local backup, one kept version, emulators kept apart ...): all fixed but a
  missing save folder (TODO 327, safe, also in 15.8.0). Package: `Testing/15.8.1/GameSaveManager-v15.8.1.zip`, built from the installed files plus four changed ones.
- `renew_local_backup` (after every fetch and restore), `renew_before_sending` (Sync, launch), `keep_this_save`; `romm.unwrap` / `own_zip`; health: `check_damage`.
- Games.json traced through the shared history: the merge was right; the Longshot entry was changed by hand on the Deck on 21 December (TODO 326).
- Lost Odyssey "18 minutes": no fault. Its launcher handed over to a second program; `launch` ended 30 seconds after the game.

**Decisions made**
- The user: build and test 15.8.1; other faults and the top items after it, in separate chats where that helps.
- The furthest save may settle a conflict only with an exact reader and as a policy to switch on (TODO 325).

**Open threads**
- The user's yes: install 15.8.1; repair three Switch saves; put back the Longshot Deck path.
- Not tried on a real Deck or with a real RomM.

**Errors**
- A package built inside a worktree lacks three files and breaks the `.sh` line endings (TODO 328): always build from the main folder with `--overlay`.

### 2026-12-22 15:20 — Review of 15.7 / 15.8 and of the Deck's logs: saves wrapped in a zip by RomM; no code changed

**What was done**
- Suite on 15.8.0: 881 passed, 0 failed. Four read-only agents and own checks; every fault was reproduced on made-up games. List and fixes: `docs/TODO.md` 311-322.
- Worst (311): since 15.4.1 a device whose RomM link is of the old kind "file" writes RomM's zip as the save. Mario Kart 8 Deluxe, Mario Tennis Aces and Super Mario
  3D World are a zip in a zip, on the NAS and in all emulators of the PC (on the Deck by its log). The real save inside is whole and equals kept versions.
- Second (312): a save rejected in NEEDS YOU is sent back by Sync, the watcher or the Deck's timer. The PC's watcher has not sent anything yet.
- Copies of the good and the wrapped files of the three games: `Testing/rescue-2026-12-22/` (not tracked). The NAS and the saves were only read.
- TODO 221 answered. Deck watcher: systemd --user with the PC watcher's code, not a Decky plugin (TODO 322).

**Decisions made**
- None by the user yet: the fix (15.8.1) and the repair of the three saves wait for a yes.

**Open threads**
- Until 15.8.1: do not start those three games, no RomM sync and no Sync all on either device, do not switch on the Deck's timer (TESTING 13p).
- 66 PC-only games and two Switch entries were not (fully) scanned for zips; no log says any of them was ever fetched from RomM. Nothing was tried on a real Deck.

**Errors**
- 311 and 312 are in the installed 15.8.0.

### 2026-12-22 01:34 — 15.8.0: the Deck sends waiting backups by itself; EmulatorTitles.json no longer public

**What was done**
- `sendwaiting.py`: one check for the PC watcher and the Deck; a timer of the Deck's own user (`sendwaiting --install`, More tools' last line there).
- `EmulatorTitles.json` taken out of git and put in `.gitignore` (it was still the empty template; the file stays on the PC).

**Decisions made**
- The user: yes to both. The timer is switched on by the user on the Deck, never by Upgrade.
- A clock time (`OnCalendar`), so a look that was missed in sleep comes after waking up. A backup that cannot be sent is tried again after 6 hours.

**Open threads**
- The timer was tested with a made-up systemctl on Windows only: never yet on a real Deck or a real systemd (TESTING 13p).

**Errors**
- None installed.

### 2026-12-22 01:21 — 15.7.0: backups checked after copying, an endless refused fetch, waiting saves sent by the watcher, documents tidied

**What was done**
- Review of the logs since 15.6.0 and of the backup code. Two real faults: a game that saved during its own backup got a record of a save that
  was never copied (`check_copies`); Metroid Prime 4 from the Deck was refused 235 times as "cut off" although it is complete (`record_digest`).
- Watcher: sends backups that are only on this PC (`send_waiting`), tells once about a fetch that is refused, names a backup that hangs, last five
  things in `pcwatch --status`. Fetch / Restore put files in place in one go. Damaged meta.json named. No RomM token in an error. Sync all in one line.
- `tests/test_1570.py`, `tests/test_repo_docs.py` (changelog, command list). Suite: slowest files first, each file's time shown.
- Every open TODO item checked against the code (a separate chat, list in `Testing/todo_audit.md`): 54 were built or repeats; a "best first" list is
  at the top. Repeated robot notes in TESTING.md folded. Journal entries before 2026-12-15 moved to the archive.

**Decisions made**
- The old record on the NAS is not rewritten on sight: only the next backup of that game does it. Until then the save counts as the same.
- Not built because not needed: 269 / 270 (the watcher restarts itself), 309 (the log is small).
- `tools/test_marks.py` and the AutoTester core are shared with two other projects: not changed.

**Open threads**
- On-screen AutoTester not run: other projects may use the screen. It has no turn-taking between projects.
- Sending waiting saves is for the PC only; the Deck needs a timer (the user's yes).

**Errors**
- Found by the new tests before the install: the first form of `check_copies` took a game that keeps saving for a disk fault.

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


