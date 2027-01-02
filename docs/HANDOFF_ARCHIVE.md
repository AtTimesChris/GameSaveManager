# Session Handoff archive — Game Save Manager

Older journal entries, newest first (moved out of `SessionHandoff.md`, which keeps the last five). Not normally read.

### 2027-01-02, later in the morning: where the checks come from, nothing lost, this project's own switches (no program file changed)
**What was done:** Looked at the suite: 152 files, 2214 checks; no test removed. All 3605 old lines of the handoff, TODO, TESTING and the archive compared with today's: five differ (headers and the count of checks), all in git at `1949d64`.
Plans that stood only in old journal entries are now TODO 382 to 384 (384, the Deck that went back to sleep, closed the same day: solved, the user believes). `.claude/settings.local.json` of the live folder (not in git): plugins and skills of claude.ai and artifacts off, 17 built-in or own skills hidden from Claude (typed `/name` stays),
auto-compact `auto` for every model. A new chat in the command line program: 32,500 tokens before, 21,800 after.
**Decisions made:** the user asked for the switches, for this project only; `~/.claude/settings.json` was not changed. Workflows stay on, for when the user asks for one.
**Open threads:** the whole suite takes 272 s with 16 jobs and 335 s with 8, no longer about a minute; the cause is not known. The size of a new chat in the desktop app was not measured. The app's own Browser, Chrome and computer use are switches of the user.
**Errors:** none.

### 2027-01-02, morning: cheaper in tokens (no program file changed)

**What was done**
- Measured over the 34 chats on this PC: 61% of the cost is the chat read again at every call, 25% storing, 14% output; 70% of the calls with tools used one tool; 60% of all tool text was program code read through the shell.
- `tools/find.py`: one function, its callers and its tests (`tests/test_find_tool.py`). `run_all.py`, `release.py`, `many.py` and `together.py` print failures and one total line; the full text is in `last_run*.txt` and `last_release.txt` (git-ignored).
- Finished to-do items, passed test steps and 61 journal entries moved word for word to `docs/TODO_ARCHIVE.md`, `docs/TESTING_ARCHIVE.md` and `docs/HANDOFF_ARCHIVE.md`; a script compared every line. `check_testing.py` writes its marks there too.
- Rules: a separate working copy, no waiting for GitHub, several reads in one call, no helper agents (CLAUDE.md, `docs/RELEASING.md`, `docs/OVERNIGHT.md`, `tests.md`, README). This work was done in that copy already.

**Decisions made**
- The user's yes to all of it. Items marked as built whose text still names something open stayed in `docs/TODO.md`.

**Open threads**
- The install from the working copy (`release.py --install "<the live folder>"`, then the merge) was tried on made-up folders only; the next version is the first real one.
- The user's own switches: connectors, skills and plugins that this project does not need; `autoCompactWindow` 400,000 for the models that still have 1,000,000.

**Errors**
- On Windows "no input" says it is a screen (`isatty`): `release.py` asks the output as well.

### 2027-01-02, late night: 16.9, one sender (TODO 381, part 2; 308, 380; TESTING 13zzb)
**What was done:** `push_to_nas` is the one sender (Sync puts its answer into its own words), with one rule for a failure; what a failed upload left goes to Versions as `NotWhole`; an answer carries its word (`did_what`); `STATE_FILES` and `state_path`;
marker ages by the NAS's clock (`old_marker`, `clock_there`); 33 of the 37 places that hid every error are gone (`passed_over`). Three new checks in `tests/test_rules.py`, `tests/test_16_9_sender.py` with 216 states both ways, the states shared in `tests/states_lab.py`.
Suite on the package: 2204 passed. Random days: about 1,800 worlds; the last run of each kind fine. `together.py`: 3 groups fine. AutoTester off screen: ten steps pass. Preview of Sync all on the real list: 452 the same, 3 to send, no conflict (as 16.8). Installed on the PC; the package is on the NAS for the Deck.
**Decisions made:** where the two senders differed: `docs/ARCHITECTURE.md`, "One sender" (43 of 432 answers changed, in rare states). Four faults that were in 16.8 as well, found by random days, were repaired along, because they can lose or mix up a save: see CHANGES.
**Open threads:** part 3. The user's tests 13zza and 13zzb; nothing was tried on their screen or on the Deck. The 35 waits without a reason (TODO 380).
**Errors:** the first release stopped on six checks: the joint sender sent a save over a NAS that had been put back to an older state, where Sync fetches that older one. That state was missing in the table; it is in it now. GitHub's Windows run had failed on
two tests (`test_16_panel.py` 7, `test_16_7_together.py` 11): a stand-in program and a time limit of one second that were too tight for a slow machine, not the program; both tests repaired. The AutoTester's steps share one sandbox: never run two at the same time in one folder.

### 2027-01-02, night: 16.8, one answer to "which save is newer" (TODO 381, part 1; TESTING 13zza)
**What was done:** first a table of 135 states asked of six askers, on 16.7 and on the new version (`tests/test_16_8_verdict.py`); then the start of a game asks `analyze_for_pull` (`verdict`) as Sync all does, with its own copy of the rules gone;
`upload_runs`, `waits_by_date`; `GAME_OPENED` / `ONLY_THE_SAVE` only through `solving.py` (check 11 in `tests/test_rules.py`); `keep_mine` and `note_conflict` say in the log and in the answer when nothing could be written down.
Suite on the package: 2191 passed. Random days: 239 worlds, all fine. `together.py`: 5 of 6 groups fine, see Errors. AutoTester off screen: the seven steps about sync, launch and the watcher pass. Preview of Sync all on the real list: 452 the same, 3 to send, no conflict. Installed on the PC; the package is on the NAS for the Deck.
**Decisions made:** where the askers differed: `docs/ARCHITECTURE.md`, "One verdict". 44 of 810 answers changed, all of them on purpose, all in rare states (a failed upload of this device, a NAS with another clock, a cut-off first upload).
**Open threads:** part 2 and 3 of the plan. The user's test 13zza; nothing was tried on their screen or on the Deck.
**Errors:** the first release made in the live folder went as `docs/RELEASING.md` says. Found, and in 16.7 as well: an upload that fails halfway leaves files of two saves on the NAS, and the next upload keeps that as an ordinary version (never fetched, both real saves are
kept). Seen once in `together.py` under a heavy load, then made on purpose in both versions. It belongs to part 2 and stands there.

### 2027-01-02, later: rules as tests, work in the live folder, a plan for the architecture
**What was done:** `tests/test_rules.py` (10 checks, each proven with a made-up fault) · the rules changed as the user said · `docs/ARCHITECTURE_PLAN.md` · tried on made-up copies: a package with a sub folder on 16.6, and a release made in the live folder.
**Decisions made (the user):** the rule "never change my data" is gone, here and in the global file; copies before an edit and `docs/DATA_CHANGES.md` stay. Program files are changed in the live folder, no worktrees or copies: that replaces the two
exceptions of the entry below. `savemanager.py` is split and sub folders come, after the rules, in a new chat.
**Open threads:** TODO 379 to 381. What may go from `Testing/`. The first release made in the live folder: tried only on a made-up one.
**Errors:** none. Found by reading: `keep_mine` and `note_conflict` hide every error (TODO 380).

### 2027-01-02: the rules cleaned up (the user's 48 answers)
**What was done:** `CLAUDE.md` from 34 KB to 7 KB. Its technical rules moved word for word to `.claude/rules/` (ten files by subject, loaded when a matching file is opened); two were reworded (the line count, the flat folder).
New: `docs/RELEASING.md`, `docs/OVERNIGHT.md`. Corrected: README, TESTING, ARCHITECTURE, the Switch plan, DESIGN_NOTES, TODO, this file's top, the skill check-testing, the global rules and the memory notes. No program file was changed.
Copies from before: `Testing/rules-backup-2027-01-02`.
**Decisions made (the user):** the list of 48 answers, with two kept as Claude advised: program files are changed in a worktree, never in the live folder (1), also at night (21). To-do items only when asked for. Sub folders are
allowed once the installer can make them (41). One journal entry for each request. An AutoTester step only where it can check something.
**Open threads:** TODO 379 to 381. The review of 2026-12-31 need not be done again.
**Errors:** none.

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
