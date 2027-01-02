# Session Handoff — Game Save Manager 16.9

Read `CLAUDE.md` first, then this file. Planned work: `docs/TODO.md`; what the user tests by hand: `docs/TESTING.md`; edits to user data:
`docs/DATA_CHANGES.md`; a release: `docs/RELEASING.md`. This file keeps the last five journal entries; older ones: `docs/HANDOFF_ARCHIVE.md`.

**How this file is kept:** one journal entry for each request, at its end, newest first, with four headings: What was done / Decisions made / Open threads / Errors. "Current state" is rewritten when it changed.

## Current state

### Facts
- **Versions:** PC 16.9 (installed 2027-01-02). Deck: 16.6 at the last look (2027-01-01); 16.9 waits for it in `_GameSaveManager\updates`.
- **Working copy:** `D:\Program Files - Mine\GameSaveManager-work` (git worktree, branch `work`); the live folder changes only at the install.
- **Git:** `main` = `origin/main`. Not tracked on purpose: the user's lists, `RomM.json`, `Save folders.md`, `Testing/`.
- **Tests:** 2214 checks (16.9), all passed on 2027-01-02. GitHub runs them on Windows and Linux at every push of `main`.
- **Old worktrees** still there: `Testing/wt-16.1`, `wt-16.2`, `wt-16.3`, and three under `.claude/worktrees` (`faults-15-9-0-4f9de2`, `game-save-manager-setup-8f081a`, `program-upgrade-features-1b2696`). All looked at on 2027-01-02: nothing uncommitted, every commit is in `main`. `Testing/` is 540 MB; the user has not said yet what may go.
- **Conflicts:** nobody set a `ConflictPolicy`, so `Furthest` counts for every game since 15.9.2; it decides for five games (`saveread.SETTLES`), for all others the program asks.
- **NAS layout:** grouped (`Emu/Switch`, `Emu/DuckStation`, `Emu/Dolphin GC USA|EUR`, `Emu/Whole emulators`, `Emu/PS2`); program folders in `_GameSaveManager\settings|shared|updates|logs`,
  layout file `_GameSaveManager\layout.json`. A stray `_GameSaveManager\_GameSaveManager settings\` is for the user to delete by hand.
- **RomM:** PC paired with the user's RomM 5.4.1 (NAS). `RommAutoSync` is ON (Sync all runs it), 95 linked games; 6 by name wait for the user (`romm update` in More tools).

### Next
1. What the user finds with TESTING 13zza and 13zzb (16.8, 16.9) and 13zz (16.7), then the older lists in the order at the top of `docs/TESTING.md`.
2. The architecture, agreed by the user: TODO 381, `docs/ARCHITECTURE_PLAN.md`: parts 1 and 2 are built (16.8, 16.9); part 3 (the program in parts and sub folders) next, in a new chat. Not agreed yet: 377, 378.

### Waiting on the user
1. **The Deck:** Upgrade to 16.9 (menu U), then Sync all. Majora's Mask 3D there after that.
2. **The PC:** `Witchlight Notes` and `Dragon Age 1 Mods` off the list of names (13zo.3); `LaunchHandsOver` if wanted (13u.1, 13u.2).
3. **To decide:** which entry of Call of Duty Modern Warfare 4 may go (two point at one folder) · six Steam shortcuts whose program is gone (`moved` lists them) · `Sonic 4 ep2` (TODO 122: its NAS
   copy is empty and there is no save on the PC, but the version of 2026-10-19 on the NAS holds the save: Restore puts it back) · Parasite Eve (USA) (Disc 1): 1:36 h here, 2:04:55 in older versions · keep or delete the two mixed-up Deck conflict copies (every file in
   them is also kept under its right game) · Crash Bash and Tomb Raider PS1 cards exist only in the NAS backup · the shared test-mark writer replacing its older notes (all three projects).
4. **RomM:** confirm Mario Kart World, FEFW ROM and Crash Tag Team Racing (ROMM > LINK NEW GAMES, or More tools). 11 ID-named Switch games and Devil May Cry 3 SE are not in RomM at all: only
   adding the ROMs there makes a link possible. The file `Metroid Prime [010012101468C000].nsp` is titled "Metroid Prime 4: Beyond" there (RomM's match is wrong; the link goes by the file).

5. **Still open from older journal entries** (in `docs/HANDOFF_ARCHIVE.md`, by date; not looked at again on 2027-01-02):
   - 2026-12-27: "An error on the gaming mode screen, about the display": a picture is needed (Steam + R1).
   - 2026-12-27: the old NAS copy of `zEmu_GC - Dolphin` (19 files there, 2 here) · `DuckStation - Parasite Eve (USA) (Disc 1)_1` changed here and in RomM (`romm sync`) · the left-over `Versions/2026-12-23__18-36-40__PC.partial` of a Switch title: the user decides.
   - 2027-01-01: on the Deck, is `saves/azahar/saves` a link or an older second copy; does RetroArch from Steam hold saves of its own. (A PS3 save in the Steam version: TODO 377.)

Points 3 and 4 were written down on 2026-12-23 and not looked at again since: check each before acting on it.

## Journal

### 2027-01-02, afternoon: why the PC panel and Sync all feel slow, test check (no program file changed)
**What was done:** measured and read, nothing built. TESTING: 13zza.2, 13zz.1, 13zw.1, 13zzb.1 pass; 13zt.1 partly (pages open slowly).
- Panel: every page is a new process, about 1.0 s on this PC. Reading `savemanager.py` is 0.15 s of it; most is building the whole game list (`local_config`, about 0.46 s) and the programs of the games (`something_runs`, about 0.29 s), with 2,700 file looks. `pcpanel.open` empties the page first.
- Sync all 12:20:02 to 12:24:51: 53 s from OoT Remake (renewed) to the next game, 41 s for the Pre-restore snapshot of the PCSX2 card, about 27 s RomM and settings.
- "Send" for one game (12:26:49, 198 s) ran `cmd_sync(None)`, which is not `quick`: it compared all 333 games.
- A version on the NAS is `shutil.copytree` from the NAS to the NAS: PCSX2_Full (81 MB) about 115 to 160 s, save states (44 MB) 62 s.
- Keep in step ran by itself (14:00:40, 14:05:43). The watcher does one thing at a time: the PCSX2 backups (14:00:43 to 14:05:46) held up Citra, whose save was written at 14:02. The buttons answered "busy" after 20 s.

**Decisions made:** none yet.

**Open threads:** the speed fixes wait for the user's yes. Part 3 of the architecture does not solve them: it can save about 0.15 s a page.

**Errors:** `panel --json` ended with OSError 22 at 12:29:06 (also 2026-12-28), when its answer could not be written; the cause was not looked into.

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

