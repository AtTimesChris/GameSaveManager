# Session Handoff — Game Save Manager 14.7.1

Last updated: 2026-12-07. Read `CLAUDE.md` first, then this file. Planned work: `docs/TODO.md`.

## Project facts not in CLAUDE.md
- Live version 14.7.1, installed on the PC by Upgrade on 2026-12-07 03:22. Built and tested in `Testing/14.7.1/`
  (package, diff, tests). Rollback: `python savemanager.py upgrade --rollback`
  (`Backups\Program versions\v14.7.0_20261207-032220`).
- The 14.7.1 package is in `<NAS>\_GameSaveManager updates` for the Deck (menu U).
- Git: 14.6.2 to 14.7.1 committed and pushed on 2026-12-07. Left out on purpose (user data or user files):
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
- **Stray keys after the first share** (TODO item 95): on the PC the expanded games and their sources are unchanged
  (checked); the Deck is unchecked. Next: the user decides whether the five stray keys are removed.
- **Steam Deck**: on 14.7.0. Next: Upgrade to 14.7.1 there, then a Sync all and one launch.
- **Switch phase 2**: answer recorded as Eden; nothing applied. Next: step 1 of `docs/SWITCH_UNIFY_PLAN.md`
  (read-only report) when agreed.
- **Manic Emu iCloud sync**: design only (docs/DESIGN_NOTES.md). Next: NAS Docker answer.

## Waiting on the user
- Status on the PC (2026-12-07 03:22) listed 5 local backups waiting to upload and 3 unfinished uploads (Blue Dragon
  Recomp, ONE PIECE Grand Gourmet, The Blood of Dawnwalker): run Sync all.
- Remove the five stray `Source` / `SourceSteamDeck` keys? (TODO item 95.)
- `NasConnect.bat`: write it or drop it from `PROGRAM_FILES` (TODO item 91).
- Untrack the title JSON files and `__pycache__` in git? (TODO item 92.)
- PCSX2: whether Folder memory cards are available (Settings > Memory Cards).

## Notes
- Not tried on the user's screen: the menu, What's new after the upgrade, a backup, a launch, anything on the Deck.
  Run for real on the PC: `upgrade`, `version`, `status` only.
