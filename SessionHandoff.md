# Session Handoff — Game Save Manager 16.7

Read `CLAUDE.md` first, then this file. Planned work: `docs/TODO.md`; what the user tests by hand: `docs/TESTING.md`; edits to user data:
`docs/DATA_CHANGES.md`. Journal entries before 2026-12-22: `docs/HANDOFF_ARCHIVE.md`.

**How this file is kept (user, 2026-12-09):** do not wait for the end of a session. Add a journal entry after every finished piece of work,
after every decision, and whenever the task changes, with four headings: What was done / Decisions made / Open threads / Errors.
Newest entry first. "Current state" below is rewritten each time.

## Start here in a new chat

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

## Current state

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

## Journal

### 2027-01-01, night: 16.7 built (TODO 371 to 375; TESTING 13zz)
**What was done:** PS2 file card in step with the folder card (`memcards.Ps2Card`, `instep.on_card` / `write_card`) · a backup for each game of PS3, PS4, PSP, Wii, Wii U (`PerGameGroup`, `newgames.SPLITS`) · names out of the
saves, 12 of 13 3DS names · the Deck: EmuDeck first, Azahar's own folder, Lichii · Steam Cloud games of the list left out · RomM links as on the other device · N64 compared in one form. A list of every rule for the user: `Testing/16.7/RULES_REVIEW.md`.
Installed on the PC and pushed; split and the PS2 set on the real list: 34 first backups, 519 save files the same before and after, both PS2 cards in step (12 games), nothing waits (`docs/DATA_CHANGES.md`).
**Decisions made:** the user's one request covers build, install, push, Games.json and the new folders on the NAS. The test of 16.4 that wanted a list game that Steam Cloud keeps to be proposed was turned round (the user's new wish).
**Open threads:** the user's answer to the rules list; no rule was changed. Tales of Graces f (TODO 377): yes or no. Majora's Mask 3D on the Deck: after 16.7 is installed there. The Steam RetroArch on the Deck: one command to the user.
Sonic Frontiers' parts in RomM. No AutoTester step was added for 16.7 (as for 16.4 to 16.6).
**Errors:** the Deck's emulators were never found since 16.5, because that source came last and the time was used up; the test had only quick sources.

### 2027-01-01, late: 16.7 decided, nothing built yet (goes on in a new chat)
**What was done:** the Deck's folder list read (`_GameSaveManager/logs/Deck/folders.txt` on the NAS, four folders deep). Nothing changed.
**Decisions made (the user):** 16.7 = all four, one version, TODO 371 to 374. The Deck has 16.6 now (the user; not checked in its log).
**Open threads**
- Facts for 371: PCSX2 on the PC plays from the folder card `Mcd001_converted.ps2` (slot 1); `Mcd001.ps2` (8650752 bytes, with ECC) holds the same 14 folders and is in no slot; the Deck has both, its slot is not known. `memcards.ps2` reads a card, nothing writes one.
- 3DS on the Deck: the user opened Majora's Mask and Fire Emblem Fates in Azahar; the saves are in `Emulation/storage/azahar/sdmc/...`, which `newgames.EMUDECK` knows as the second place. `saves/azahar/saves` also has a `Nintendo 3DS` folder: find out whether it is a link to
  the same one or a second, older copy. Opening Citra there starts Azahar. How far that Majora save is was not compared with the PC's.
- "RetroDECK" was a misunderstanding: the user means RetroArch from Steam on the Deck, beside EmuDeck's. They think they play the EmuDeck one and ask whether both must be linked: see whether Steam's has saves of its own.
- RomM: the Deck shows 7 games to fix, the PC 2 (the user; not looked at).
- Asked: can a PS3 save go on in the Steam version of that game? The user was able to carry on once; which game is not said.
**Errors:** none.

### 2027-01-01, night: Majora's Mask (N64) linked
**What was done:** both saves compared for the user, linked, the recomp's save put into RetroArch's file (checked: the same save, the rest of the file unchanged), both games equal to the NAS.
**Decisions made:** the recomp's save goes on (the user).
**Open threads:** TESTING 13zy.4: whether RetroArch opens an owl statue save that the recomp made. TODO 370.
**Errors:** none; the backup of RetroArch's side had to be started by hand after the link, because it was linked from a script.

### 2027-01-01, night: 16.6 (a backup for each game of 3DS and RetroArch, N64 forms, a look inside before linking, Xenia)
**What was done**
- The rule "PCSX2 memcards read only" taken out of `CLAUDE.md`, the memory and `docs/DESIGN_NOTES.md`: it contradicted what the user allows. Only the Manic Emu iCloud folder is read only now.
- 16.6 built, 2155 checks, 0 failed, installed on the PC (33 files the same as the package). The PC's list switched over with `newgames --split` (`docs/DATA_CHANGES.md`).
- On the user's real saves the finder offers Majora's Mask (N64) in RetroArch with Zelda64Recompiled, "not certain", the saves differ: the user decides.
**Decisions made**
- "16.6 should cover all" (the user). The old backups of the whole emulators stay. PS2: the folder card is the card PCSX2 uses, so its game folders in step = the card in step; `Mcd001.ps2` is not written to.
- The same title ID with other file sizes is "not certain" since 16.6; `test_16_4_links` check 3 has saves of one size for that reason.
**Open threads**
- Until the Deck has 16.6 and its games are added (TESTING 13zy.2), RetroArch and PS2 do not travel between PC and Deck: the PC sends each game, the Deck still the whole folder.
- TODO 367 (several folders of one PS3 game), 369 (no Xenia save to look at yet), Smash 64's own form. The Deck's folder names come with its log (`FOLDERS`) once it runs 16.6.
**Errors**
- The first release run stopped at one old test (see above); nothing was installed then.

### 2027-01-01, evening: 16.5 (links for more systems, a tidier list, EmuDeck)
**What was done**
- `quiver.LAYOUTS` (PS3, PS4, PSP, Wii, Wii U, PS2 folder cards beside 3DS) and RetroArch's files in `linking`; the page of the linked games with one line for what is in step; `newgames.emudeck` for the Deck.
- Tried on the real lists of this PC, only looking, with six hand-made links left out: Bloodborne, Crash 2, Melee, Majora and Minish Cap are found again. Nothing new to link today: no other port has a save that an emulator has too.

**Decisions made**
- The user: "All three" in one version. The same ID = certain; RetroArch (a name only) = never certain unless both hold the same save.
- EmuDeck's folders: Azahar, Dolphin, RPCS3, PPSSPP and Cemu from EmuDeck's own pages, Citra and ShadPS4 from memory; each only counts when it is there. Not looked at on the user's Deck.

**Open threads**
- TESTING 13zx. The Deck needs 16.5 first. TODO 367 (several save folders of one PS3 game).

**Errors**
- None in the program so far.

### 2027-01-01, afternoon: Majora linked, and 16.4 (3DS links, a quick search for new games)
**What was done**
- `Zelda Majora's Mask 3D` is linked on the PC: Citra, Azahar, Majora ReMasked (docs/DATA_CHANGES.md). All three saves were the same file; they are kept as `BeforeLink`.
- 16.4: `linking.of_3ds` finds a recomp with the same 3DS title ID as an emulator; Quiver's 3DS ports that do not say where they save are searched (`quiver.places_3ds`); `quiver.check` asks the disk once for each path; each source of
  `newgames` gets its time and the screen says what is looked at; games that Steam Cloud keeps are left out (setting `NewGamesSteamCloud`, off).
- Measured on the real lists of this PC, only looking: the search 98 s before, 10 s now, and it reaches Steam (58 games left to Steam Cloud). New there: Mario Kart World Recompiled and the Professor Layton recomp.

**Decisions made**
- The user: "Link and fix", one version. A 3DS link is offered for the same title ID only, never by a name.

**Open threads**
- TESTING 13zw (PC). 3DS saves are in step on the PC only: no Deck folder for Citra or Azahar is in `Games.json`.
- The architecture review of 31 December still waits for a choice (`architecture-review-20261231-145048.html`, not committed).

**Errors**
- None in the program. One older test had a stand-in without the new argument (`tests/test_16_linking.py`, check 8): corrected.

### 2027-01-01: why a 3DS recomp cannot be linked, and why "New games found" is slow (only looked, nothing changed)
**What was done**
- The user added `Majora ReMasked (Majora's Mask 3D)` by hand (N, 3) and found no way to link it with Citra / Azahar. Cause: `linking.Finder.emulated` knows Switch titles and single-file cards only, never a 3DS title folder; and there is
  no menu to link by hand. The save in Citra, Azahar and the recomp is the same file now (same MD5; title 00125600).
- N, 5 (`newgames`): 98 s in a timing, 97.5 s of it in `quiver.check`, which resolves the paths of 129 ports against all games again and again. The 20 second limit is only looked at between the sources, so the catalogue, the other
  device's games and Steam were never looked at on this PC: every logged look since 27 Dec that was read says "0 found; stopped at 20 seconds".
- `findsaves.py` is N, 2: another thing (a snapshot before and after playing).

**Decisions made**
- None yet.

**Open threads**
- Proposed: link Majora now (own StepGroup with the three folders, `Skip` 00125600 in the group `3DS`); a version with 3DS in the link finder, a quick `quiver.check`, progress on the screen, and Steam Cloud games not proposed by default.
- `Games.json` has no Deck folder for Citra or Azahar: 3DS saves are in step on the PC only.

**Errors**
- None.

### 2026-12-31: a review of the architecture (report only, no program file changed)
**What was done**
- Read where the program changed most (`savemanager.py`, `pcwatch.py`, `solving.py`) and wrote six candidates to `%TEMP%\architecture-review-20261231-145048.html`: 1 one verdict on a save against the NAS, 2 one sender of a local
  backup, 3 settling a save gives an outcome instead of a sentence, 4 one watch over a game that opens, 5 one place for the notes in `State` (TODO 308), 6 "this device" as one value.
- Tried on made-up saves in a scratch folder: `pre_launch_check` (:6023) still judges an upload marker by this device's clock and takes this device's own failed upload for "busy"; `analyze_for_pull` does not since 15.9.27 / 16.1. `solving.py`
  (:267) misses the second rule. Hard to reach in daily use; no lost save was shown. After the same failure `push_to_nas` leaves its marker and `sync_game_folder` removes it, so `give_up_upload` has nothing to note there.

**Decisions made**
- None. Recommended: candidate 1 first. Splitting `savemanager.py` was not proposed again (TODO 306 is closed).

**Open threads**
- The user chooses which candidate to talk through; then the design, then a separate yes to build.

**Errors**
- None.

### 2026-12-27, 19:40: the Deck went back to sleep several times (not solved, no code yet)
**What was done**
- 16.3 is on the Deck (19:29, with the button in the panel), and the last file for Decky. The user: later the Deck went to sleep again and again when it was woken, until it was plugged in for a while, with plenty of battery.
- Our side: "Sync all, then sleep" was pressed once (18:41:24, over at 18:41:40). One press gives one message, one timer of five seconds and one `SteamClient.System.SuspendPC()`; nothing repeats it, and nothing of ours stands in the
  log between 18:41:40 and 19:29:14. Our code does not know whether the Deck is plugged in, the loop did. What is not excluded: that a sleep asked for in this way leaves Steam in a state in which it goes to sleep again.

**Decisions made**
- The user was asked for the Deck's own journal of that time (who asked for the sleep) and told not to use the button until then.

**Open threads**
- Read `_GameSaveManager/logs/Deck/sleep.txt` when it is there. Until the cause is known: take the button away, or note each request to sleep in the log.

**Errors**
- `SuspendPC` was taken from Decky's list of types and never tried on a real Deck before the release; this was said to the user.

### 2026-12-27, night: 16.3, while you play
**What was done**
- The five wishes of the user ("Build all five"): `tests/test_16_3_play.py` says what each check is for. The plugin's file was split: a small part that stays, and the half and the page that the program gives (`panel --code`). Decky's own
  loader evaluates code in the same place for older plugins, so the page may be made with `new Function`; when that is refused, the page in the file is used.

**Decisions made**
- 15 minutes, 30 days, 1 GB for each game: Claude's numbers, named to the user before; VersionDays is a setting. The Deck by itself still installs only while nothing is open.
- The user: "Install and push", now, while playing. Installed with the turn "backup" held, 33 files the same as the package; the watcher (16.2) changes after the game.
- The window on the PC does not close by itself: the user did not answer that question, so it stays as planned.

**Open threads**
- Not tried on a real Deck: the page that renews itself. It shows only at the version after this one.

**Errors**
- Found while building: a save that the game wrote during a backup was not backed up at the closing (the time of the end was noted, not of the beginning). Older than 16.3, repaired (check 4).

### 2026-12-27, 19:00: the user's test of 16.2 (results and causes, no code yet)
**What was done**
- Deck: closing works, the new Decky file works, Sync all then sleep works. The `LEFT` lines name what stayed at every closing: `catatonit` (what podman leaves running; probably the terminal's look for containers). It was started from our window and kept
  Steam waiting; 16.2 ends it. The start script's Enter was a second reason that fits; which of the two it was cannot be told apart.
- Sync all in the panel took 163 s with a game open (53 s without): `deckpanel.sync_all` calls `cmd_sync` without `quick`, which looks at all 332 folders one by one.
- Saves are backed up during play: 18:01 and 18:21 (`Watcher`, a save that rested for five minutes). A game that saves more often than that never rests. Both longshot programs are watched, so each backup ran twice.
- `VersionCount` 15 counts the backups of one evening as well: Ocarina's oldest version is of the day before.
- RomM was not touched while the game was open (the sending half only), so Mario Kart World and Fortune's Weave are not linked yet.

**Decisions made**
- None yet: 16.3 was proposed to the user.

**Open threads**
- Installing while a game is open: Upgrade does not refuse it, only our own release rule does. The watcher changes to the new version after the game.
- "An error on the gaming mode screen, about the display": still waits for a picture.

**Errors**
- None.

### 2026-12-27, night: 16.2, the user's wishes after the test of 16.1
**What was done**
- The start script: tried here with an input that stays open: the old one waits for ever, the new one ends (check 1 of `tests/test_16_2_progress.py` runs it on Linux). What was started from the window is looked for afterwards and asked to end.
- Bars in both panels, the PC's window goes on after it was opened again, `syncsleep`, `update`, messages after a game (`panel-notice.json`), a new file for Decky (`PLUGIN = 2`; the old one goes on working and says that a new one is ready).
- RomM's documentation (folder structure, 5.5): a game is one file or one folder. Loose parts are games of their own there, so they are passed over when the whole file is there too, and never linked alone.

**Decisions made**
- The user: all four, a new file for Decky is fine. Holding back the power button was not built: nothing documented says how Steam's gaming mode treats a lock of systemd, and a Deck that stays awake in a bag is worse than a save that is
  sent after waking up. Instead: a button and messages.

- The user: "install 16.2 now". Installed after the game was closed and backed up, 33 files the same as the package. First GitHub's Linux on the branch `ci/16.2`: one check failed because its made-up Steam ended by itself; only the test was changed.

**Open threads**
- Not tried on a real Deck: the script under Steam, the bar in Decky, `SteamClient.System.SuspendPC` (in Decky's own list of types), the update button.
- "An error on the gaming mode screen, about the display": still waits for a picture (Steam + R1).

**Errors**
- None in user data.

### 2026-12-27, 17:40: the user's first test of 16.1 (causes only, no code yet)
**What was done**
- Logs read. The menu on the Deck ends within 0.1 s (`LEFT`), and no line says that the window stayed. What is left around it: `GameSaveManager.sh` (TESTING 13.3 tells the user to add that file to Steam) ends with `read -p "Press Enter to
  close..."`. Tried here: with an open pipe as input it waits for ever, with no input it goes on. Very likely the blank screen; not proven, because the Deck's shortcut was not seen and the script is as old as V14.
- Own update "At once": the watcher looks every half hour (`ROUND`), the user waited a minute. No fault, but nothing says so.
- RomM: Sonic Superstars and Crash Tag Team Racing were linked and sent. Sonic Frontiers, Fortune's Weave and Mario Kart World were not: RomM lists each part of a split .rar as a ROM of the same name (`is_part`), so "the only one" failed.
- The Deck's timer has no `WakeSystem`: it cannot wake the Deck.

**Decisions made**
- None yet: 16.2 was proposed to the user (script, progress in the panels, an update button in the Decky panel, RomM parts).

**Open threads**
- "An error on the gaming mode screen, about the display": in no log; a picture is needed (Steam + R1).

**Errors**
- The user was told that five RomM games would link by themselves; it was two.

### 2026-12-27, evening: the user's test of 16.0, its repairs, and the panel on the PC (16.1)
**What was done**
- Read the logs of both devices for each thing the user saw. Causes: "Access denied" = 15.9.36 did not try a refused rename again (16.0 does). The recomp of Ocarina stayed in NEEDS YOU because the failed backup of 14:41 left its marker on the
  NAS, and Sync all counted the game as "busy" for two hours without a word. Sonic 4 ep2 was made right by Sync all at 15:53, only its line stayed. X in the menu never showed problems of the watcher, only choices. "Done again" was the second
  backup on the PC, renewed (the NAS had the save). The summary left out what step 1 sent. All repaired, with checks 10 to 15 of `tests/test_16_1_pc_panel.py`.
- The panel: `pcpanel.py`, the click on the icon, `panel --window`, a line in More tools, `ProveRestores`, "is it closed?" for a game without a program name.

**Decisions made**
- RomM links by itself also by name, on the user's word ("should this not be done itself"), but only when nothing can go wrong (`sure_by_name`). Of the six: Sonic Frontiers, Sonic Superstars, Fortune's Weave, Mario Kart World and
  Crash Tag Team Racing fit the names; Devil May Cry 3 SE (USA) against a European ROM keeps asking.
- The user saw the pictures and said "Install and push": installed on the PC at 16:56, 33 files the same as the package, pushed.

**Open threads**
- **The blank screen on the Deck after closing (16.0): the cause is not proven.** The log shows that the program reached its last line every time. 16.1 ends at once after its last work, closes a window that stays, and writes `LEFT` lines.
- `zEmu_GC - Dolphin`: its record on the NAS is from version 12 ("adopted"): 19 files there, 2 here (the memory cards have entries of their own since). Every Sync all called it "uploaded" and sent nothing; now it says so. `SRAM.raw` differs.
  What should happen with the old copy is for the user to decide; nothing was changed.
- RomM: `DuckStation - Parasite Eve (USA) (Disc 1)_1` changed here and in RomM: the user chooses with `romm sync`.

- No AutoTester step for the window yet (its on-screen steps take the mouse); check 8 draws the real window unseen, and a made-up device ran it with real programs (first look 1.4 s, a second start only rings the first).

**Errors**
- None in user data. `State`, `Games.json` and the NAS were only read.

### 2026-12-27, after the installation of 16.0: the plan for 16.1, one test list, GitHub
**What was done**
- `docs/PC_PANEL_PLAN.md` with three pictures (`docs/panel/`), TODO 362, an ordered test list at the top of `docs/TESTING.md`. Everything from 15.9.27 to 16.0 looked through for private details, then pushed.

**Decisions made**
- The user: the PC gets the panel as 16.1; the push; the next main chat is Opus 5.6, medium, ultracode. This chat ends here.

**Open threads**
- After the installation three old problems of 15.9.36 stood in NEEDS YOU (DuckStation_Full and the Ocarina recomp: refused rename; Sonic 4 ep2: old note). Sync all on 16.0 should clear them; the user runs it.
- The worktrees `Testing/wt-16.0*` are all joined in `main` and can go.

**Errors**
- The panel shows the whole Windows error with its path in the title of a row: in the plan for 16.1.

### 2026-12-27 15:15 — 16.0: both devices look after themselves (the user's pieces 1 to 8 and 10 to 14, and linked games)
**What was done**
- Built from 2026-12-23 to 2026-12-27 on branches that are all joined in `next/16.0`; the long local log is `Testing/next-main-chat/journal_16.0.md`, the builders' reports are in `Testing/next-main-chat/reports/`.
- The bell (a save on the other device in about a minute) · linked games go together, and links are proposed (`linking.py`) · `hold_smaller` · events, one list of problems, `solving.py` (a button for each problem, choosing from
  the icon) · comparison side by side, cards save by save · timeline, `restore --version` · monthly test restore · new games (`newgames.py`) · play time together (`playtime.py`) · a replaced device (`newdevice.py`) · the
  Deck's own update (`selfupdate.py`, off) · the Decky panel (`deckpanel.py`) · shorter menus · fewer waits, faster tests.
- Two attackers on the save handling found 25 faults of the work in progress, 24 repaired. Old faults repaired on the way: a rename that Windows refuses for a moment; half of a new save put in place when the other device sent at
  that very moment; a device without notes that went by the date; the daily check that repeated an old note (Sonic 4 ep2).
- Before the package: 27 kinds of random days (10 worlds each) and 5 groups of `together.py` fine; an Upgrade from 15.9.36 on made-up copies and the way back fine.

**Decisions made**
- The user: see `v16-design/user_decisions.md` in the notes folder. The Deck's own update is off, with a time to choose. One suite for each release, then a comparison of the installed files. What needs you stands right above the
  letters of the main menu. Be sparing with tokens: the attack on the joined whole and the critic were left out for that reason (2026-12-27).
- Main chat: the older choice screens go through `solving.py` too; `pull` and the fetches of Sync all stay as they were.

**Open threads**
- The user's test: TESTING 13zs. Nothing of 16.0 was tried on their screen, on the Deck or with real saves before the installation.
- Old and left: two rows of random days with 15.9.36 on the other device end without agreement after opposite choices in a linked game; so both devices get 16.0 on the same day.
- `Versions/2026-12-23__18-36-40__PC.partial` of a Switch title (local) is left over from the refused rename: the same as Current; the user decides. Fire Emblem Fortune's Weave has three ordinary entries, two with the same folder.

**Errors**
- The usage limits cut the work off three times (longest 2026-12-24 to 2026-12-27); nothing was lost. Two test runs read the real Steam library (names and dates only, read only); closed off since (`GSM_NEW_GAMES=0`).

### 2026-12-23 18:21 — 15.9.36: the Deck fetches newer saves by itself; names in NEEDS YOU; the last save on the first screen (TODO 358, 361, 9)

**What was done**
- The Deck's watcher fetches while nothing is open, in gaming mode only: every half hour, and right after waking up as soon as the NAS answers (`Watcher.fetch`, `something_open`, `desktop_mode`, setting `DeckWatchFetch`, on).
  The question "is something open?" is asked once more right before files are replaced (`GAME_OPENED` in `apply_restore`), also on the PC. When a game starts while a newer save waits on the NAS, you are told (`newer_there`).
- NEEDS YOU in gaming mode and the watcher's notices show a Switch game's name (`name_shown`). The first screen says which save was the last one and whether it is on the NAS (`last_save_line`).
- An unknown game in gaming mode is backed up about a minute after Steam's game has ended (`Watcher.playing`; the user asked for it).
- `tests/test_deck_fetch.py`, 23 checks. The random days ran the watcher's new way of backing up for the first time (`fuzz.py` did not know `--only-the-save`): clean, also on 15.9.35.

**Decisions made**
- On the desktop nothing is fetched by itself: there an open game can have a name that nobody knows.
- On by default: the watcher itself is switched on by the user. A save that is not on the Deck at all is fetched too, as Sync all and the PC's watcher do.
- No waiting after waking up (the plan had some minutes): the last question replaces it.

**Open threads**
- To be read in the Deck's log: "gaming mode: newer saves are fetched ..." must be there in gaming mode. When it says "desktop mode" there, the names in `desktop_mode` are wrong and nothing is fetched (the careful side).
- 1500 files take some seconds from the last question to the last rename; a game started in just those seconds is not seen.
- Not tried on the real Deck: TESTING 13zr.1, 13zr.2.
- The Decky panel (TODO 65) belongs to version 16 now (the user): a drawing first, then their yes.
- After this the user tests on the Deck and nothing new is installed before their "go on"; small faults are collected for the next version. When it works there, that version is 16.0.

**Errors**
- The attacker found ten faults in the first form; the worst replaced a save under a game that was open on the desktop, and a fetch that took longer than a minute began again and again, on the PC too. All repaired, checks 15 to 22.

### 2026-12-23 18:00 — 15.9.35: what the first test on the real Deck showed (TODO 351 to 356)

**What was done**
- The user's test on the Deck (read from its log): the watcher was right for Longshot and Three Houses, also with the manager closed; it did not see Parasite Eve (Games.json holds the PC's program name).
- `as_known` (all names of an emulator on Linux), `Watcher.unseen` (a save that changed while no known program was open), `entry_games` (launch with an emulator's entry), `HALF_VERSION` (what a cut-off backup left),
  `NO_WINDOW` on every command that only answers, and the watcher sends its log and problems by itself every half hour.
- Found by the attacker, in older versions too: a save that this device never had in step replaced the other device's by its date (a new game started on the Deck against the PC's 40 hours). It waits for a choice now.
- The user's Pokemon Mystery Dungeon test on the Deck: a Switch game that is new since the watcher started was not known to it. The emulator's games are read again when it closes.
- With the user's yes: Sonic 4 ep2 back on the NAS, one Call of Duty entry instead of two (`docs/DATA_CHANGES.md`).
- `tests/test_deck_first.py` and `test_deck_more.py`, 21 checks; 20 of them fail on 15.9.34.

**Decisions made**
- `unseen` works only on the Deck; on the PC the games are seen, and Sync all does the rest.
- A game that was never backed up on the Deck is backed up only when it changed while the watcher ran: else the first start would send dozens of old saves and ask about each.
- The real program name of DuckStation on the Deck was not in a log: the names come from the way these packages start their program, and `unseen` catches what they miss.
- The half-made version of Zelda Echoes of Wisdom on the NAS stays as it is (the user's data).

**Open threads**
- Not tried on the user's screen or the real Deck: TESTING 13zq.1 to 13zq.3.
- That a game "changed here and in RomM" waits is still only in the log.
- Next: 15.9.36, the Deck fetches newer saves by itself (TODO 358).

**Errors**
- The attacker found ten faults in the first form; the worst put an empty new save over the shared one. All repaired except two rare names (Dolphin.exe through Proton, azahar when Games.json says citra-qt).
- A new name (`NOT_WHOLE`) was already in the program and replaced a sentence there; the new checks found it.

### 2026-12-23 17:30 — 15.9.34: the safer Upgrade and rollback (TODO 306, first step; closed)

**What was done**
- `put_program_files`: every program file is written beside the old one, then only renamed, `savemanager.py` last; one that cannot be replaced puts all back. Upgrade and `--rollback` both use it.
- Every `.py` of the package is compiled before anything is copied, also one that only the new version knows. The package is kept before the installation and shared on the NAS after it.
- Rollback takes the newest kept version that is whole. `State/upgrade-halfway.txt` names the kept version of an Upgrade that was cut off.
- `run_all.py` and `commands_doc.py` read PROGRAM_FILES; a missing program file fails the suite.
- `tests/test_safe_upgrade.py`, `_cuts` and `_back`, 20 checks: real processes killed at 17 moments of an Upgrade and of a rollback. On 15.9.33 the program did not start after such a cut.
- The first test on the real Deck is in the TODO as 351 to 357.

**Decisions made**
- TODO 306 is closed: no part of `savemanager.py` is split off (the user).
- Rollback leaves the title lists alone (they only grow); it took away what was added since the Upgrade.
- A file that another program holds open stops the whole Upgrade with its name; it was written over before. All or nothing is worth that.

**Open threads**
- The Upgrade to 15.9.34 itself is still done by the installer of the version before; the next one is the first safe one. Not tried on the real Deck or on Linux: TESTING 13zp.1.
- A rollback that is cut off must be run again; an Upgrade instead keeps the mix of that moment as the old version.
- Next: 15.9.35, TODO 351 to 356.

**Errors**
- The attacker found five faults in the first form, no one of them a program that does not start: a mix after cut, Upgrade and rollback; a damaged kept package or a NasMount.sh in other letters stopped every Upgrade; two
  Upgrades at once removed each other's files. All repaired, checks 14 to 20.

### 2026-12-23 16:46 — Sam and Max 3 put away; on to 15.9.34

**What was done**
- `Sam and Max 3 The Devils Playhouse` put away on the user's yes (`docs/DATA_CHANGES.md`).

**Decisions made**
- The user: "continue fixing and get the program into a state that worthy of being a version 16". A fresh main chat goes on with 15.9.34, then the pieces of version 16 (`Testing/next-main-chat/PROMPT.md`).

**Open threads**
- As in the entry of 15.9.33.

**Errors**
- None.

### 2026-12-23 16:36 — 15.9.33: the other device's problems; half-made emulator copies

**What was done**
- TODO 349: `otherdevices.py` (new program file). Each device writes `settings/<device>/problems.json` beside `version.json`; the main menu, gaming mode (THE OTHER DEVICE), Status and the watcher's icon of the
  other one show it. Read in the background; made from this device's own files. `note_trouble` remembers what failed (`State/<device>-trouble.json`).
- TODO 343: `State/half-copy-<title id>.json` stands while an emulator's copy is not whole; `copy_age` and `is_half_copy` keep such a copy from being the newest save, also in keep in step.
- Found by the attacker, in older versions too: a restore or fetch that a power cut stopped was finished with the other emulator's save (`with_source_at`; the halfway note goes after `after_put` now).
- TODO 347: Sync all says when a linked program's newer work took the place of the fetched save. TODO 350: `pcwatch --names` shows the whole list, `Settings.NoProgram` leaves entries out.
- `tests/test_other_problems.py`, 20 checks. The random days' detector called a half copy that is made whole again "replaced unasked" (world 33209): corrected in `fuzz.py`.

**Decisions made**
- A fetch that fails is not in the list for the other device: it is said at the next launch or Sync all of the same device anyway.
- TODO 346 is left open: it needs a decision about dates of a moved save, not a small line.
- Nothing was written to the user's Games.json for `Witchlight Notes` and `Dragon Age 1 Mods`: TESTING 13zo.3 does it with their own yes.

**Open threads**
- After a cut-off copy a linked recomp keeps its own older save until the emulators are whole (the next start of the game, backup or Sync all). When you play in the recomp exactly then, you are asked.
- Not tried on the user's screen or on the real Deck: TESTING 13zo.1 to 13zo.3.
- Next: 15.9.34, the safer Upgrade (TODO 306, first step only).

**Errors**
- The first form never sent the list at the end of a command (Python starts no threads then) and stopped the watcher's icon loop; the attacker and the suite found both before the install.

### 2026-12-23 15:33 — 15.9.32: saves that change their layout, PINNED.txt, a repair that says what it does

**What was done**
- The fault of the Deck's log (Zelda Echoes of Wisdom, `slot00` a file, now a folder) was in every place that copies a save: backup, Sync, push after a game, the other emulators' copies, linked programs,
  restore, fetch, finishing after a power cut, putting back after an error. Repaired with `remove_first`, `right_capitals`, `what_goes`, `left_out_in_the_way`, `room_in_save`.
- Found on the way: only the capitals of a name change (one file to Windows and a NAS): the new file was removed as "the old one", also in the real save after a restore. PINNED.txt was written over a save that is one file.
- `repair_damaged` says what it does, a line every 10 seconds.
- `tests/test_changed_layout.py`, 31 checks (all but one fail on 15.9.31). Random days have an option `shapes`: 15.9.31 1 of 96 worlds fine, now all.

**Decisions made**
- RomM: a save that is laid out differently is refused, not unpacked. A memory card that is one file here and a folder in the backup (or the reverse) is refused as well.
- When Sync fails between two files its marker goes, as before: Sync all sends the save in the same run then. (A marker that stays was tried: it held up the other device for two hours.)
- The user's order (2026-12-23): 3 to 5 small items in one version, a fresh chat after each version, agents only for code that touches saves and usually one. After this: the other device's problems,
  linked programs and TODO 343; then only the first step of the split (a safer Upgrade); then work towards version 16, "the Deck looks after itself".
- COMPRESS (TODO 118) is skipped, SPLIT (TODO 306) is built in its safe scope: the user's decisions of 2026-12-23.

**Open threads**
- TODO 343 to 350 (found while building or agreed, not built). Not tried on the user's screen or on the real Deck: TESTING 13zn.1, 13zn.2.
- Read only, 2026-12-23: no PINNED.txt in the 196 save places of the PC, nor in the current backups on the PC and the NAS.

**Errors**
- The first form of this change put an old save back less well than 15.9.31 in one case; five attackers and the random days found that and about fifteen more, all before the install.

### 2026-12-23 13:45 — 15.9.31: what is new in each version (TODO 87)

**What was done**
- `version_changes` compares each version with the next older one (size and date first, content only when those differ), several at a time, 6 seconds at most for the whole list; `saveread.slots_changed`
  names the slots (or the games on a memory card) that differ, with what was there before. Shown by `cmd_versions`, so in game menu 11 and in gaming mode. `tests/test_version_changes.py`, 5 checks.

**Decisions made**
- Slots are named only by the readers that know every slot; for other games the files are named.

**Open threads**
- Not tried on the user's screen: TESTING 13zm.1.

**Errors**
- The first release run was cut off when the chat was stopped during the suites; nothing had been installed. Run again from the start.

### 2026-12-23 10:33 — 15.9.30: put a game away (TODO 16)

**What was done**
- `Settings.PutAway` (names with the date, shared by all devices), `put_away`, `put_game_away`; `available_games` leaves these games out, and so do the lists, Backup all, Sync all, the RomM looks and the
  health check's "not backed up for days". Game menu 16 and a line in gaming mode; H shows them with [PUT AWAY]. `tests/test_put_away.py`, 6 checks.

**Decisions made**
- Nothing is changed or removed but that one setting. What follows a played game (launch, the watcher, a group, `backup <name>`) takes it as always. One that waits for a choice counts as not put away.
- "Hide" (7) stays as it was: the lists of one device. A device on an older version does not know the new setting and goes on as before.

**Open threads**
- Not tried on the user's screen: TESTING 13zl.1.

**Errors**
- None.

### 2026-12-23 10:25 — 15.9.29: marks in the game list (TODO 128)

**What was done**
- `look_at_page` looks at the saves of the games on one page (dates first, the content only of a newer file, 32 MB at most, 0.6 seconds for the whole page) and `save_mark` gives the one mark that counts most:
  [NEEDS YOU], [NOT BACKED UP], [NOT ON THE NAS]. Desktop lists and gaming mode (`short_list`, a long name is cut before the mark). `tests/test_list_marks.py`, 4 checks.

**Decisions made**
- No mark when nothing is known: no backup on record on this device, a save over 32 MB, or a folder that does not answer in time. The names in the main menu itself have none: its top lines say it already.

**Open threads**
- Not tried on the user's screen: TESTING 13zk.1, 13zk.2.

**Errors**
- None.

### 2026-12-23 10:18 — 15.9.28: # notes in Games.json stay (TODO 35)

**What was done**
- `with_notes` puts the `#` lines of the old text back before the entry or setting they stood before (`json_places` finds the places; an entry is known by its Name). Used by `_edit_games_json` and
  `_save_local`; the question before saving is gone, and changes of the other device no longer wait for it. `tests/test_notes_kept.py`, 5 checks.

**Decisions made**
- The user (2026-12-23): install each new version on this PC and the NAS without asking; no GitHub for now, to save tokens. `Testing/helpers/release_local.sh` = the release without the push.
- A note of a removed entry stays, before what came after that entry. When anything about the notes is unclear the change is saved without them (the copy in Backups/Games.json has them).

**Open threads**
- `main` is ahead of GitHub from 15.9.27 on: the tests on GitHub's Linux (Python 3.14) have not seen these versions. Not tried on the user's screen: TESTING 13zj.1.

**Errors**
- None.

### 2026-12-23 10:10 — 15.9.27: the Deck from 15.6.0 to the newest version; locked files and wrong clocks

**What was done**
- Random days know the word `upgrade`: a device begins on an older version (`new,50bf0cd`), with its own helper modules, and gets the new files at a random step with its State, settings and backups as they are.
  What the old version does wrong by itself is counted apart. `tests/test_deck_upgrade.py`: the straight way with hand-made State files of 15.6.0 (Status, Sync all twice, shared settings, a grouped NAS).
- Repaired: a moved game sent an older line over the other device's save (`from_new_place`, seeds 6004, 6623, 6705, 6831, 6925; 6831 without any upgrade); half a first upload that 15.6.0 had
  "adopted" was fetched (seed 22002).
- The attack on 15.9.14 to 15.9.26 (`tests/test_locked_files.py`, 10 checks; the first 8 fail on 15.9.26): read-only files were never backed up on Windows; a file held open left half of each save after a fetch
  (`held_open`, `put_back`); a clock hours ahead took a running upload for a leftover (`age_there`); `repair_damaged` and `make_whole` wrote without having the game (`claim_upload`).
- Found by the main chat when it read the code, repaired before the release (checks 4b and 9): `replace_retry` / `unlink_retry` could end as if it was done when a read-only mark cannot be taken off; a very
  first fetch that failed between two files left a part of the save, which the next Sync all then called "changed on both devices".
- Suite 1521 checks, 0 failed. Random days on the final code: 216 worlds with `drops`, `cuts` and both, half of them with an upgrade: all fine. The other kinds (plain, steps, switch, moves, watch, two places,
  three devices) and `together.py` (plain, steps, switch kill): all fine, run just before that last repair.

**Decisions made**
- A file that was read-only stays read-only after a fetch. An old folder that still holds the save fetched last, beside a new place with another save, asks once.
- TODO 340 stays open: a correction of old records is riskier than what it prevents (nothing is lost there).

**Open threads**
- Not tried on the user's screen: TESTING 13zi.1 (Deck), 13zi.2.

**Errors**
- The first form of the new rule took a record copied from the NAS for this device's own; `tests/test_new_place.py` showed it.

### 2026-12-23 09:33 — 15.9.26: ? in the game menu, game lists open where you were

**What was done**
- TODO 293: `GAME_HELP`, one line for each choice of the game menu. TODO 297: `LAST_PICKED`, a list opens on the page of the game chosen there last. Checks: `tests/test_game_help.py`.

**Decisions made**
- Only in memory, until the program ends: nothing new in `State/`. More tools gets no ?: its lines already say what they do.

**Open threads**
- Not tried on the user's screen: TESTING 13zh.1.

**Errors**
- `test_1520_jump` 3 and 5 chose from the same list twice and counted on page 1; each of its checks starts anew now.

### 2026-12-23 09:24 — 15.9.25: the watcher backs up a save from a linked program

**What was done**
- `many.py`: the word `launches` (a game played through `launch`, which leaves its work to the watcher or is ended by Steam). After each one the save just played must be in a backup, and no note or lock
  may be left.
- Found with `steps`: a save made in a linked program without a Switch title was brought in step, and then nothing had "changed" in the entry's own folder: no backup. `Watcher.load` knows the linked folders
  for such entries too now. Checks: `tests/test_linked_watch.py` (4 of 7 fail on 15.9.24).

**Decisions made**
- Only the look for changes knows the other folders; what is backed up, and the entry's program names, are as before.

**Open threads**
- Not tried on the user's screen: TESTING 13zg.1.

**Errors**
- None.

### 2026-12-23 09:16 — 15.9.24: shared settings at the same moment

**What was done**
- After the saves (15.9.22) the shared files were tried at the same moment: two devices that each add a game lost entries on both sides, because one replaced what the other had just written and the merge
  then read "missing" as "removed". Repaired with a lock on the NAS (`sharing_turn`), the settings turn here, and a last look at both copies inside them (`_as_read`).
  Checks: `tests/test_share_moment.py` (all 6 fail on 15.9.23).

**Decisions made**
- Who does not get the turn within two seconds writes nothing; its next start does it. No question is asked while the lock is held.

**Open threads**
- The Deck still runs 15.6.0 and does not know the lock: until it is upgraded, the PC alone keeps to it.
- Looked back (read only): in the 20 dated copies of Games.json since 2026-11-24 three entries went away, all three on purpose (`docs/DATA_CHANGES.md`). Nothing was lost that way.

**Errors**
- None.

### 2026-12-23 09:06 — 15.9.23: a save folder that moves; more random days

**What was done**
- `together.py`: the words `steps`, `switch` and `kill` (the menus are ended by force in the middle of anything): 10 groups, over 100 forced endings, nothing lost or mixed.
- `many.py`: the word `moves` (a game's folder moves, later its entry is pointed at the new place). Found: the older save of the new place was sent over the newer one that Sync all had fetched into the old
  folder, made anew. Repaired with `from_new_place`; checks: `tests/test_new_place.py` (5 of 9 fail on 15.9.22); 132 worlds with `moves`, all fine.

**Decisions made**
- Only what is certain is asked: the last backup was a fetched save in a folder made anew, or the very save is in Versions, or it is older than the last backup. Emulators of a Switch game take turns as the
  place of a save and are left out.
- No clock decides: a local backup made of a fetched save notes that (`of_fetch` in its record).
- "Find moved games": the yes to "What is in it is OLDER ... use it all the same?" counts as the choice, so that game is not asked again.

**Open threads**
- Not tried on the user's screen: TESTING 13zf.1.

**Errors**
- None.

### 2026-12-23 08:56 — 15.9.22: two devices at the same moment

**What was done**
- TODO 275: `tools/random_days/together.py` runs real processes side by side (menu and watcher on each of two devices, one NAS) and checks that nothing is lost or mixed. The random days do one thing after
  the other and could never show this.
- Found and repaired: two uploads of one game could begin at the same instant (`claim_upload`: the marker is made with "x", then the record is compared again); the plain backup to the NAS did not look
  at the other device's marker; a fetch did not notice that the copy changed while it was read (`upload_state`); removing the marker failed when the other device was reading it (`unlink_retry`).
  Checks: `tests/test_same_moment.py` (10 of 11 fail on 15.9.21).

**Decisions made**
- The plain backup goes to the local folder when another device is sending that game; the sender, the watcher or Sync sends it later.
- A marker without text counts as another device's for one minute: it was made a moment ago.

**Open threads**
- The made-up NAS is a folder on this PC. Making a file so that only one can ("x") is also how a Synology share answers, but that was not tried on the real NAS.

**Errors**
- None.

### 2026-12-23 08:48 — 15.9.21: typed search in More tools

**What was done**
- TODO 296: a word in More tools shows only the lines that hold it (`tools_like`), with their own numbers. Checks: `tests/test_tools_search.py`.

**Decisions made**
- A search never starts a tool, also when only one line is left: the number does. Gaming mode is asked exactly as before.

**Open threads**
- Not tried on the user's screen: TESTING 13ze.1.

**Errors**
- None.

### 2026-12-23 08:40 — 15.9.20: colour in Status

**What was done**
- TODO 294: `in_colour` uses the colours and the rules of the health check (never in a file, a pipe, gaming mode, `--json`, or with NO_COLOR). Checks: `tests/test_status_colour.py`.

**Decisions made**
- Only what is wrong has a colour; red for a NAS or folder that is not reachable, a full disk and saves that were never backed up, yellow for the rest.

**Open threads**
- Not seen on the user's screen: TESTING 13zd.1.

**Errors**
- None.

### 2026-12-23 08:33 — 15.9.19: a save that Sync all keeps is sent in the same run

**What was done**
- Random days have the word `goon` now: with `policy=AutoNewest` or `AlwaysLocal` a world goes on after a replaced save, so "nothing is lost" is really tested there (75 worlds, all fine).
- `keep_and_send` in `cmd_syncall` for all four ways to keep this device's save (AutoNewest, AlwaysLocal, Furthest, your answer). Checks: `tests/test_kept_is_sent.py` (6 of 8 fail on 15.9.18); random
  days also with `policy=AutoNewest`.

**Decisions made**
- For every way of keeping, not only AutoNewest: it was the same wait. The upload that does not succeed leaves "keep mine" noted, as before, and the last line of Sync all says so.

**Open threads**
- "Keep mine" in NEEDS YOU (outside Sync all) still waits for the next backup or Sync, and says so.

**Errors**
- `test_1591` 20 and 21 described the wait; they now check the same order (first Versions, then the shared copy) within one Sync all.

### 2026-12-23 08:25 — 15.9.18: a fetch or restore that a power cut stopped is finished at the next start

**What was done**
- TODO 337, seen in the random days of this morning: `apply_restore` writes a note (`State/<device>-halfway-<game>.json`) before the first file is put in place; `finish_half_way`, called when the program
  starts (also for `launch`), ends it. What comes after a fetch is now one function, `after_put`. Checks: `tests/test_half_way.py`; the random days do the same at the start of every command.

**Decisions made**
- Only when each file is still the old one or already the new one, and no other program holds the turn: a save that was played on is never touched.
- A restore by hand that was cut off waits in NEEDS YOU afterwards: the question about the other devices was never answered, and no answer is a no.

**Open threads**
- None.

**Errors**
- None.

### 2026-12-23 08:20 — 15.9.17: doctor --fix

**What was done**
- TODO 288: `doctor --fix`, `health --fix` and the last line of More tools (`healthcheck.fix`): seven kinds, one question each, in the order in which a save has to be looked after (backed up, chosen,
  sent, then the copies on the NAS, moved folders, Steam shortcuts). Checks: `tests/test_doctor_fix.py`.

**Decisions made**
- It only calls the commands that did the work before, with their own questions. After each one it looks again: what is still there is not called done.
- The health check alone still asks nothing.

**Open threads**
- Not tried on the user's screen: TESTING 13zb. The repair of the Steam shortcuts was only checked with a stand-in for Steam's file.

**Errors**
- Two older checks (`test_1580` 11, `test_1595` 86) wanted their line to be the last of More tools; now they look at its place among the older lines.

### 2026-12-23 08:12 — 15.9.16: Backup all asks the NAS about several games at a time

**What was done**
- `look_ahead` reads the records of all backups several at a time before a Backup all; `backup_one_game(ahead=...)` uses one only when the save here is that very save. Measured with 80 made-up
  games in step and 10 ms for each question: 3.8 to 2.2 seconds. Checks: `tests/test_look_ahead.py`.

**Decisions made**
- A record read ahead never decides about a changed save, a damaged or half-made backup, or one that was filled from the NAS (`seeded`): the record is read again at the game's turn.

**Open threads**
- None.

**Errors**
- None.

### 2026-12-23 08:07 — 15.9.15: old memory cards beside a backup's folders no longer make it "not whole"

**What was done**
- TODO 335: `in_its_places` leaves out the loose files of a game with several save places wherever a backup is compared with its record or put in place: Restore (screen and gaming mode), fetch,
  the check before a game, `verify`, `repair --deep`, the restore drill. Checks: `tests/test_older_layout.py` (7 of 9 fail on 15.9.14).

**Decisions made**
- Only for games with `Locations`. With one save place a file that the record does not know would go into the save: still refused.
- A copy whose files all lie loose is one of the older layout itself: left as it was.

**Open threads**
- None.

**Errors**
- None.

### 2026-12-23 08:01 — 15.9.14: random days with linked programs, emulators and the watcher; four faults repaired

**What was done**
- TODO 336: `tools/random_days` knows `switch`, `hold`, `steps`, `watch`, `sender` and three devices, each behind a word of its own; the runs without them are as before.
- Repaired, with checks that fail on 15.9.13 (`tests/test_linked_copies.py`): a version restored by hand was replaced at once by the linked program's newer save; newer work of a linked
  program was noted as `part_of` after a fetch and never went to the NAS; after "keep mine" Sync all left the other Switch emulator on its old save; `newest_time` counted half a copy (`.gsm-part`).
- `Testing/helpers/release2.sh` (local): `release.sh` with the suites of the worktree and the package side by side.

**Decisions made**
- A save restored by hand wins over the linked program (as it already did between Switch emulators); what that one held stays in `Backups/Keep in step`. Is one of them open, the group is asked later.
- Faults of the made-up world, not of the program: a missing folder of one program, choices that were not passed on to later saves, a first backup by the watcher on a device without history.

**Open threads**
- Not in the random days yet: an edited entry, a moved folder, `launch` handing over to the watcher, the daily check.

**Errors**
- None.

### 2026-12-23 07:50 — A test on the live folder stopped; the next task written down

**What was done**
- GitHub was red for 15.9.13: check 13 of `tests/test_fewer_questions.py` read two clocks within one tick of Windows. The test clears both listings now; the program was right.
- `tests/common.py` refuses a program folder that holds a real `Games.json`.

**Decisions made**
- The user: go on in a fresh chat.

**Open threads**
- See "Next task".

**Errors**
- I ran one test by hand with the live folder as its program folder. It only copied (into `Testing/helpers`, everything, into itself) until I stopped it; nothing live was written, the copies are
  removed. Hence the guard.

### 2026-12-23 04:51 — 15.9.13: all backups on the NAS were read; the check made fairer

**What was done**
- 336 of 339 backup folders read and compared (the other three are whole-emulator folders). Really empty: Smash N64, Sonic 4 ep1, Sonic 4 ep2. Called damaged by mistake: DuckStation_Full and
  PCSX2_Full (files of an older layout beside the counted folders) and the old whole Ryujinx backup (November, no game uses it, 4 of 1,873 files missing).
- `what_is_wrong` counts only the save places, `verify_some` only backups of games in the list, and notes each one at once. Checks 14-16 in `tests/test_verify_some.py`. TODO 335.

**Decisions made**
- None.

**Open threads**
- The next Sync all fills Smash N64 and Sonic 4 ep1 again; look at `health` after it.

**Errors**
- The check went out with 15.9.10 before it had seen every real backup; the false alarms would have come the next day.

### 2026-12-23 04:20 — 15.9.12: a damaged backup on the NAS is made right again

**What was done**
- All backups on the NAS were read for the first time (`verify --some`, many rounds): all right but three with an empty `Current`: Smash N64, Sonic 4 ep1, Sonic 4 ep2 (TODO 145, emptied on
  2026-10-19). Their records fitted the saves, so nothing ever filled them.
- `known_damaged`, `repair_damaged`, `damage_repaired`; the backup compares file by file then; Sync all and the backup after a game as well. Checks 10-13 in `tests/test_verify_some.py`.

**Decisions made**
- Repaired only from a save that is the one of the record; what was there goes to Versions.

**Open threads**
- Sonic 4 ep2: its save lies in the version of 2026-10-19 on the NAS; the user decides whether to restore it.

**Errors**
- 15.9.10 advised "back the game up again", which did nothing in this case; right since this version.

### 2026-12-23 04:13 — 15.9.11: an emulator that saves into another user profile is noticed

**What was done**
- `switchunify.other_profiles`: a profile folder beside the one in Games.json that holds newer game saves and that no entry uses. Said by `health`, and by the watcher when the emulator closes
  and none of its saves changed (`pcwatch.other_profile`). Checks in `tests/test_other_profile.py`.
- All backups on the NAS were read and compared with their records on 2026-12-23 (`verify --some`, nineteen times): see the health check for the number.

**Decisions made**
- Only told, never changed: which profile is right is the user's choice.

**Open threads**
- Ryujinx numbers its save folders itself (`ryujinx_folders_changed` looks after that); this is for the yuzu family.

**Errors**
- None.

### 2026-12-23 04:00 — 15.9.10: the watcher looks after the backups, a few a day

**What was done**
- `healthcheck.verify_some` (`verify --some`): 20 backups, 90 seconds or 200 MB, the ones not looked at for the longest time; `pcwatch.check_some` runs it once a day while nothing is open and
  keeps a damaged one as a problem until it is right; `health` counts them. Checks in `tests/test_verify_some.py`, TESTING 13y.

**Decisions made**
- No scheduled task: the watcher runs anyway (TODO 19 wanted a yes for a schedule). Only the PC does it; one device is enough for one NAS.

**Open threads**
- Older versions have no record of their own, so only the shared copy (`Current`) can be checked.

**Errors**
- None.

### 2026-12-23 03:53 — 15.9.9: no more wait at the end of every command

**What was done**
- The program log said 6.5 s for `status`, the window stayed 26 s: `push_logs`, at the end of every command (also of `launch` and of the watcher's backups), asked the NAS twice about each of
  200 log files. Now one listing and `State/<device>-logs-sent.json`. Check 15 in `tests/test_fewer_questions.py`.

**Decisions made**
- None.

**Open threads**
- Times in the program log end before this step; measure the whole command from outside when something feels slow.

**Errors**
- None.

### 2026-12-23 03:46 — 15.9.8: the preview, Status and a NAS with groups ask less

**What was done**
- The real preview took 36 s; a sampler showed 15 s of records read one after the other and 5 s of `game_dir`. Now `at_once` and `in_step_already` in the preview and in Status, and `names_in_root`:
  a grouped root is listed once a minute instead of one or two questions for every game. Checks 13 and 14 in `tests/test_fewer_questions.py`.

**Decisions made**
- None.

**Open threads**
- Backup all still asks two questions for each game, one after the other.

**Errors**
- The first measurements used a NAS without groups, so this part did not show there.

### 2026-12-23 03:34 — 15.9.7: far fewer questions to the NAS

**What was done**
- Measured on a made-up NAS (300 games, 8 versions, 4 ms a question): Sync all with nothing to do 11,163 questions and 51 s, now 668 and 3 s; after a game 37, now 9; before a game 16, now 9.
- `list_files` with one question for a folder, `push_versions` with one listing, `analyze_for_pull` with one look, step 1 of Sync all skips what is known to be in step (`in_step_already`).
  12 checks in `tests/test_fewer_questions.py` make everything happen that a skipped question could have noticed; the same answers on 15.9.6.

**Decisions made**
- Plain Sync (menu, the Deck's timer, the watcher) still asks about every game: it has no second step.

**Open threads**
- Not measured on the real NAS yet: compare the time of a Sync all in the log with one from before (the second one after the update counts).

**Errors**
- None.

### 2026-12-23 03:19 — 15.9.6: edit a game from the menu

**What was done**
- `editgame.py` (new program file): `edit "<game>"`, game menu 15, EDIT in gaming mode: save folder of this device, Include / Exclude, ConflictPolicy, VersionCount, program names. 13 checks in
  `tests/test_editgame.py`; TESTING 13x.

**Decisions made**
- Program names become one list (`Process`); the older keys such as `ProcessDX12` go when they are edited: `process_names` reads them the same way.
- A lower number of versions says how many the next backup deletes; the change itself deletes nothing.

**Open threads**
- Games that an emulator's entry makes cannot be edited one by one (they have no entry of their own).

**Errors**
- None.

### 2026-12-23 03:11 — 15.9.5: a NAS that goes away never harms a save

**What was done**
- The random days got a new accident (`drops`): the NAS goes away after any number of questions, with both words Windows has for it and with Python 3.14's silence. 52 of 80 worlds failed; now
  none of about 700 (also with power cuts, two save places, a device on 15.8.1).
- Found and fixed: an empty looking copy removed the save here (Sync all, before a game); a fetch left half of a new save; a copy with a half finished upload could be chosen; nobody repaired
  such a copy; a backup that stopped before its record was never finished. `bring_here`, `put_in_place`, `stopped_here`, `make_whole`, `NOT_WHOLE`, `remove_lock`; `tests/test_nas_gone.py`.
- Two of these happen with Python 3.11 on the PC as well: Windows' codes 53 and 67 look like "not found".

**Decisions made**
- A copy that is not whole is refused even when the user chooses it; the text says what to do instead.

**Open threads**
- See "Next task".

**Errors**
- None.

### 2026-12-23 — 15.9.4: every slot on the comparison screen; six games looked at for `Furthest`; work stopped by the user

**What was done**
- TODO 333: Echoes, Kirby, both Mario + Rabbids, Mario Kart 8 and Minish Cap looked at one by one; none is added to `SETTLES`, the reasons are in `docs/SAVE_FORMATS.md`.
- `saveread.side_by_side` called a copy "Further" by its best slot alone; now `every_slot` / `slot_further_in_other` show the slots that differ and say when another slot is further there.
- TODO 334: choosing a copy in `furthest` ends in `choose_after_restore`. Checks: `tests/test_1594b.py` (12; 8 of them fail on 15.9.3).
- Release scripts kept in `Testing/release-help/`.

**Decisions made**
- No reader was added on what is only known from memory: a wrong "further" loses progress (the brief, and the rule in CLAUDE.md).
- The user asked to finish up here: 331 and 213 are not begun; the prompt for the next chat is `Testing/NEXT_PROMPT.md` (local).

**Open threads**
- See "Next task".

**Errors**
- None left. The checks of 15.9.4 first compared files dated one second apart, which the program takes for the same file (same size, date within two seconds).

### 2026-12-23 — 15.9.3: gaming mode asks after RESTORE and UNDO

**What was done**
- `restore_and_ask` in `big_menu` (RESTORE A VERSION) and `undo_last_restore` end in `choose_after_restore`; both lines of gaming mode run as "pad", so the question becomes YES / NO lines, on NO.
- `choose_after_restore` notes "restored here" before it asks: leaving at the question is a no as well. Checks: `tests/test_1593b.py`; test 27 of `tests/test_1581.py` answers the new question of UNDO.
- A version that is the same as the save here is not put back and nothing is asked.
- `take_back` looks again when the watcher's note exists but cannot be read (check 10 of `test_1594` failed once with two suites running: both did the work). `GSM_TEST_JOBS=8` runs the
  suite with more tests at a time.

**Decisions made**
- The normal menu's UNDO asks too: it is the same function, and its sentence "the next backup sends this save" was not always true.

**Open threads**
- The FURTHEST screen (`saveread.use_copy`) restores without this question (TODO 334).

**Errors**
- None.

### 2026-12-23 02:20 — 15.9.2: Furthest is the default, all documents brought up to date

**What was done**
- `conflict_policy`: one place for the policy, `Furthest` when nothing is set; the sentence when it cannot decide is now "Not certain which save is further: ...". `saveread` loads however the
  program was started. Check 43 in `tests/test_1591.py`; suite 1303 passed, on the package and on the installed version; AutoTester 36 of 36; a hundred random worlds with power cuts without a new fault.
- Documents: this file has "Start here in a new chat", the release steps and the next task; entries before 2026-12-22 went to `docs/HANDOFF_ARCHIVE.md`; CLAUDE.md, ARCHITECTURE, WATCHER_PLAN,
  GAMING_MODE, SAVE_FORMATS, TESTING, TODO and the local `Save folders.md` checked against the code.

**Decisions made**
- The user: Furthest is the default wherever the saves can be read. Understood as: read exactly, every slot (never by a guess); else the question stays.
- More readers for it: TODO 333.

**Open threads**
- See "Next task" above.

**Errors**
- None.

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

### 2026-12-22 20:15 — 15.9.0: thirteen faults fixed (joined and installed on 2026-12-23)

**What was done**
- TODO 314-321, 326-329 and 330, each with checks in `tests/test_1590.py` (58). A reviewer then proved seven faults in the first form of these fixes and
  three older ones next to them; all ten are fixed (checks 46-57), its own scripts and 49 more random rounds with cut-off copies found nothing after that.
- Test 14819 2b changed: two equal emulator copies are kept once (321). Test 1465 failed after 21:00 (its three hours crossed midnight): now at midday.

**Decisions made**
- After a restore, no answer means no: the save waits in NEEDS YOU. A safety copy is left out only when the same save stays in Versions for a while yet.
- A place that was here and is gone (card out) is not made anew by a fetch. When it comes back and the NAS has another one, the user is asked.

**Open threads**
- (Done on 2026-12-23: the line for `healthcheck.py` is in.)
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
