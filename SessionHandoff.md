# Session Handoff — Game Save Manager 14.8.5

Last updated: 2026-12-09. Read `CLAUDE.md` first, then this file. Planned work: `docs/TODO.md`.

## Project facts not in CLAUDE.md
- Live version 14.8.5, installed on the PC by Upgrade on 2026-12-09 12:43 (14.8.4 earlier, 14.8.3 earlier that day, 14.8.2 at 03:25, 14.8.1 at 03:22, 14.8.0 at 03:02, 14.7.7 at 02:54, 14.7.6 at 02:18, 14.7.5 on 2026-12-08 03:35, 14.7.4 at 03:31, 14.7.3 at 03:29, 14.7.2 at 03:16). Each was
  built in `Testing/<version>/` (patch script, diff, package). Rollback: `python savemanager.py upgrade --rollback`.
- The packages up to 14.8.5 are in (newest three; older ones in its `older` folder) the NAS updates folder for the Deck (menu U).
- Git: everything up to 14.8.5 is committed and pushed (standing permission, see CLAUDE.md). Tests are in `tests/`
  (`python -B -I tests/run_all.py`: 257 checks passed on 14.8.5), the package builder in `tools/`.
- Every removal or overwrite in the user's files is listed in `docs/DATA_CHANGES.md` (the user asked for this).
- Games.json edits asked for by the user on 2026-12-08 (through `edit_games_json`, copy from before:
  `Backups\Games.json\Games.json.bak-20261208-031039`): removed `The Legend of Zelda - Ocarina of Time (2026)`
  (Process eglantine; the entry without the dash, Process lichii, stays); `Pokopia` Source set to
  `D:\Quiver Launcher\Ports\Switch 2\PokopiaRecomp\saveccount`, Process set to `Recompia` (Claude's pick from
  `Recompia.exe` in that folder; the user only said "a different process"). Sent to the NAS at 03:16.
- Git: left out on purpose (user data or user files):
  `SwitchTitles.json`, `Categories.json`, `__pycache__`, `Ryujinx and Yuzu Save Game Transfer Script.bat`.
  Still tracked from earlier commits although the rules say never: the three title/category JSON files and
  `__pycache__/*.pyc` (TODO item 92).
- Rules: the relaxed rules hold (user, 2026-12-06 and 2026-12-07): see `CLAUDE.md` and the top of `AGENTS.md`.
- Shared settings: the PC put the first copies on the NAS on 2026-12-06 20:26; the Deck shared Games.json at 20:28.
  On 2026-12-07 03:22 the PC's Games.json took the Deck's changes: 2 games added (Onimusha Way of the Sword, The
  Legend of Zelda - Ocarina of Time (2026)), `Catagory: Telltale` on 8 games, and old `Source` / `SourceSteamDeck`
  keys back on 5 emulator entries (TODO item 95). Copy from before: `Backups\Games.json\Games.json.bak-20261207-032231`.
- Document copies from before the 2026-12-07 edits: `Backups\Docs\pre-docfix-20261207-0317`.
- `V14-GUIDE.txt` got section 18 after the 14.7.1 package was built: build the next package from the live guide
  (copy from before: `Backups\Docs\pre-guide-20261207-0328`).
- The user set `ProgressAfterSeconds: 3`; `SwitchUnify` is false.

## In progress
- **The user ran the first real Sync all on 2026-12-09 01:53** (56 uploaded, 1 fetched, 179 the same). Two problems:
  `zEmu_GC - Dolphin` (stopped by an empty folder Windows would not remove: fixed in 14.7.6, the next Sync all
  completes it) and `Sonic 4 ep2` (TODO item 122). Zelda Tears of the Kingdom's upload was too slow (item 124).
- **Stray keys after the first share**: removed on the PC on 2026-12-08 (16 keys, `docs/DATA_CHANGES.md`); the
  removal is shared, so the Deck should drop them at its next start. Not checked on the Deck.
- **Steam Deck**: on 14.7.0. Next: Upgrade to 14.8.5 there, then a Sync all and one launch.
- **Switch phase 2**: answer recorded as Eden; nothing applied. Next: step 1 of `docs/SWITCH_UNIFY_PLAN.md`
  (read-only report) when agreed.
- **Manic Emu iCloud sync**: design only (docs/DESIGN_NOTES.md). Next: NAS Docker answer.

## Waiting on the user
- **Hands-on testing: `docs/TESTING.md`** (sections 2-8 first). Nothing was tried on the user's screen since 14.6.1.
- The user linked about 27 games with `romm link --all` and synced them (2026-12-09). Open: TODO 140-144.
- **Grouped backup folders** (14.8.0) are installed but NOT applied. Order: upgrade the Deck to 14.8.0, start its menu
  once with the NAS reachable, then `python savemanager.py layout --apply` on the PC, then on the Deck. Until then
  `--apply` refuses. Rolling the PC back below 14.8.0 after applying needs `layout --undo` first.
- RomM: paired on the PC on 2026-12-09 (RomM 5.4.1, 940 ROMs); Castlevania SOTN linked and sent by the user. Next: the
  user runs `romm link --all` (14.8.4), `romm list`, `romm sync`. Older notes: on the PC `python savemanager.py romm pair` (the user creates a
  Client API Token in RomM and types the 8-digit pairing code; Claude never handles the token), then `romm link`,
  `romm list`, `romm sync`. `RomM.json` is local and git-ignored.
- Deck (the user tests later): Upgrade to 14.8.2 (menu U; `romm.py` appears at the first start after it), then gaming
  mode: does the menu show, does the D-pad move it, is the text big enough, do RECENT GAMES and the conflict screen work.
- Games.json gained the entry `zEmu_PS2 - PCSX2 folder card` on 2026-12-09 (14 `PS2 - ...` games; copy from before:
  `Backups\Games.json\Games.json.bak-20261209-025542`). The old whole-folder PCSX2 entries are still there too.
- Which of the fifteen offered items (TODO 125-139) to build first; RetroAchievements needs the user's aim and key.
- `repair --fix` (or Tools) on the PC: refills the empty NAS copies of Smash N64 and Sonic 4 ep1 and removes two old
  upload markers. Listed on 2026-12-09, not run: it writes to the NAS backups, so it waits for a yes.
- Gaming mode: upgrade the Deck, add `GameSaveManager.sh` as a non-Steam game, start it in gaming mode and say what
  happens (does the menu show, does the D-pad move it, is the text big enough).
- The four questions at the top of "The user's priorities, 2026-12-09" in docs/TODO.md (items 107-110), then which of
  the buildable ones (111-121) comes first.
- `Sonic 4 ep2` is stuck (TODO item 122): which side holds the right save?
- Which of `Pokopia` / `Pokemon Pokopia Recomp` stays (TODO item 98)? `Recompia` was confirmed as Pokopia's process.
- Which of the six open items of the fourth batch to build next (TODO items 99, 101-105).
- The first real preview (TODO item 106): two games would be fetched from the PC's own NAS copy; about 60 new
  per-title games wait for their first backup. Look, then run Sync all.
- Status on the PC (2026-12-07 03:22) listed 5 local backups waiting to upload and 3 unfinished uploads (Blue Dragon
  Recomp, ONE PIECE Grand Gourmet, The Blood of Dawnwalker): run Sync all.
- `NasConnect.bat`: write it or drop it from `PROGRAM_FILES` (TODO item 91).
- Untrack the title JSON files and `__pycache__` in git? (TODO item 92.)
- PCSX2: whether Folder memory cards are available (Settings > Memory Cards).

## Notes
- Not tried on the user's screen: the menus (game menu 11 and 12, the new Tools items), What's new, pasting a path
  into the real Games.json, a backup, a launch, anything on the Deck. Run for real on the PC by Claude: `upgrade`,
  `status`, `status --problems`, `versions`, `testrules`, `syncall --preview` (all read only). The user installed
  14.7.3 from the menu themselves at 03:30.
