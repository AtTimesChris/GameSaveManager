# Session Handoff — Game Save Manager 16.12

Read `CLAUDE.md` first, then this file. Planned work: `docs/TODO.md`; what the user tests by hand: `docs/TESTING.md`; edits to user data:
`docs/DATA_CHANGES.md`; a release: `docs/RELEASING.md`. This file keeps the last five journal entries; older ones: `docs/HANDOFF_ARCHIVE.md`.

**How this file is kept:** one journal entry for each request, at its end, newest first, with four headings: What was done / Decisions made / Open threads / Errors. "Current state" is rewritten when it changed.

## Current state

### Facts
- **Versions:** PC 16.12 (installed 2027-01-02). Deck: 16.6 at the last look (2027-01-01); 16.12 waits for it in `_GameSaveManager\updates`.
- **Working copy:** `D:\Program Files - Mine\GameSaveManager-work` (git worktree, branch `work`); the live folder changes only at the install.
- **Git:** `main` = `origin/main`. Not tracked on purpose: the user's lists, `RomM.json`, `Save folders.md`, `Testing/`.
- **Tests:** 2239 checks (16.12), all passed on 2027-01-02. GitHub runs them on Windows and Linux at every push of `main`.
- **Old worktrees** still there: `Testing/wt-16.1`, `wt-16.2`, `wt-16.3`, and three under `.claude/worktrees` (`faults-15-9-0-4f9de2`, `game-save-manager-setup-8f081a`, `program-upgrade-features-1b2696`). All looked at on 2027-01-02: nothing uncommitted, every commit is in `main`. `Testing/` is 540 MB; the user has not said yet what may go.
- **Conflicts:** nobody set a `ConflictPolicy`, so `Furthest` counts for every game since 15.9.2; it decides for five games (`saveread.SETTLES`), for all others the program asks.
- **NAS layout:** grouped (`Emu/Switch`, `Emu/DuckStation`, `Emu/Dolphin GC USA|EUR`, `Emu/Whole emulators`, `Emu/PS2`); program folders in `_GameSaveManager\settings|shared|updates|logs`,
  layout file `_GameSaveManager\layout.json`. A stray `_GameSaveManager\_GameSaveManager settings\` is for the user to delete by hand.
- **RomM:** PC paired with the user's RomM 5.4.1 (NAS). `RommAutoSync` is ON (Sync all runs it), 95 linked games; 6 by name wait for the user (`romm update` in More tools).

### Next
1. What the user finds with TESTING 13zze (16.12), 13zzd (16.11), 13zzc (16.10), 13zza (16.8) and 13zz (16.7), then the older lists in the order at the top of `docs/TESTING.md`.
2. The architecture, agreed by the user: TODO 381, `docs/ARCHITECTURE_PLAN.md`: parts 1 and 2 are built (16.8, 16.9); part 3 (the program in parts and sub folders) next, in a new chat. Not agreed yet: 377, 378.

### Waiting on the user
1. **The Deck:** Upgrade to 16.12 (menu U), then Sync all. Majora's Mask 3D there after that.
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

### 2027-01-02, night: 16.12, large saves as quick as small ones
**What was done:**
- Counted on a made-up save of 600 files which step asks the NAS how often, and timed it on the real one: opening files one after another is the wait (17 ms each with 8 at a time, 12 ms with 16); sizes and dates cost nothing after a list.
- `save-files.json` next to a large backup (from 8 files or 4 MB): fingerprints, and the files that the readers opened ("progress"). A page reads only those, and only when they differ here. Sync all makes missing lists once.
- Real saves, only reading, as if every file that counts were different: Tears of the Kingdom 4.0 s (30 to 45 before), Witchlight Notes 4.2, RPCS3 2.3, one PS3 game 1.6, Citra 4.5, RetroArch 3.9, PCSX2_Full 4.8, Cemu 3.6, Smash Bros PC 4.9, ShadPS4 3.2.
- Backup, the furthest save, the check for a smaller save and a fetch read several files at a time, and read here what is the same here.
- AutoTester: `display.py` from SesshKeeper, a step with 600 files (13zze.1), what went wrong is said in the line itself, the program's log is part of the proof.
**Decisions made:** the user asked what belongs in the record: both, the fingerprints and which files count; in a file of its own, not in `meta.json` (a list that comes late must not put an old record over a new one). No note "this one is the furthest": it is wrong as soon as the other device plays.
**Open threads:** the first backup of a very large save still copies its files one after another (once for each game). The Deck writes lists from 16.12 on.
**On screen:** the four panel steps played with the real mouse on made-up saves, all ok (2.9 s, 3.7 s, 2.5 s). Not the user's own test.
**Errors:** the new step first said 0.0 s, because the picture was counted as the last thing done; put right before it was believed.

### 2027-01-02, late evening: the other consoles, compacting, the panel in the AutoTester (no program file changed)
**What was done:**
- Every kind of save timed on the real NAS, only reading: of those reached, one is as slow as PCSX2 was: Zelda Tears of the Kingdom (666 files), a page with its two saves would need 30 to 45 s. That is within the 120 s of 16.11.
  It goes by the number of files: RPCS3 (219) 7 to 13 s, one PS3 game (138) 8 s, Citra (127) 4 to 7 s, the whole PCSX2 folder (113) 5 s. RetroArch, Cemu and the recomps were not timed; all have fewer files.
- AutoTester: 13zzd.1 to 13zzd.3 play through the panel's real window on a made-up NAS that is as slow as the real one; with the program of 16.10 the first one fails with "No answer in 20 seconds", as the user saw it.
- `tools/slow_pages.py`: the same timing as a tool for the live folder.
- Tokens: 36 times compacted this week; the first step after it is 5% of all use; the very same look was hardly ever made again.
**Decisions made:** the user wanted the panel and Sync all first if it was worth it; a route through a game is TODO 385.
**Open threads:** 16 questions at a time instead of 8 made copies of 120 files quicker in one trial (2.3 s against 3.9 s): would help Tears of the Kingdom; not built. The on-screen run with the real mouse was not tried.
**Errors:** none in the program.

### 2027-01-02, evening: 16.11, two PS2 saves in the panel, Sync all, where the tokens go (TESTING 13zzd)
**What was done:**
- Cause of the page that did not open: `instep.only_left_out` read the whole PCSX2 card on the NAS for each of its 13 links (one small file about 0.07 to 0.12 s), more than 100 s; the panel stops at 20. Sync all did it twice (100 s of the 288 s on 2 January, 15:08).
- Now one look for each rule, the file written last first (`all_the_same`), `several_at_a_time` in `list_files` and `folder_digest`, the comparison read from a copy near by (`nearby`), 120 s for a page with a choice.
  Measured on the real saves, only reading: the page 6.5 s; all 506 games looked at in 16.8 s; the list of Azahar's folder 2.5 to 2.7 s, before 7 to 8 s.
- PS2: the comparison shows when the game wrote each save that differs (`saved_rows`).
- Tokens, measured over this week: a reply with many tasks costs about twice a short one, so less for each task. Compacting at 200,000 would save about 1 to 2% and compact three times as often: the setting was left as it is.
**Decisions made:** step 3 of the architecture is not done for tokens (it costs more than it saves for weeks); the user decides when.
**Open threads:** Dark Cloud's play time: in `darkcloud0` only ten numbers differ between the three saves here and none is certainly a time; two saves with the time the game shows would settle it. An on-screen tester that plays by itself: asked about, not decided.
**Errors:** the advice of earlier this day to compact at 200,000 was wrong; it was not carried out.

### 2027-01-02, later in the afternoon: 16.10, less waiting (TESTING 13zzc)
**What was done:** the four speed fixes that the user chose.
- Panel on the PC: the last known page at once, the new one behind it (`KEEPS`, `panel --json --pages`, `State/panel-seen.json`).
- Send button: only the games that wait (`cmd_sync` with `only`); the watcher and the Deck's timer pass over what is in step (`sync --quick`).
- Versions and snapshots: `copy_folder` / `copy_files`. Measured on the NAS with made-up files: 16 MB 3.3 s, now 0.3 to 0.6 s; 24 small files 7 to 15 s, now 1.6 to 3.9 s.
- Watcher: `step_meanwhile` between two backups.
**Decisions made:** the Deck gets only "four at a time"; letting the NAS copy by itself there was not built, because it cannot be tried here. A long single backup still holds the watcher up.
**Open threads:** the user's test 13zzc; part 3 of the architecture.
**Errors:** none in the program; two wrong expectations in the new tests and two in old ones (`copytree`, the word `sync`); the second stopped the first release run.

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
