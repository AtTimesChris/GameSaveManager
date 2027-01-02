---
paths:
  - "saveread.py"
  - "memcards.py"
  - "gameids.py"
---

# Reading and comparing saves, names and IDs

For every new or changed reader, and for names of games.

- Game IDs (`gameids.py`, 15.4.0): one table for all systems; your names and found ones in `GameIDs.json` (shared, not tracked). Order:
  yours, built in, the emulators' lists (PCSX2, DuckStation, Dolphin), ROM file names (Switch). Tests set `GSM_GAME_LISTS=""`.
- Furthest save (`saveread.py`, 15.5.0): readers get {relative name: Path} and return facts; `judge` calls a copy furthest only when nothing in it is
  lower than elsewhere (never a date or size); general rules are `guess` ("probably"); `odd` names copies of another game. Comparing only reads;
  `use_copy` goes through `restore_version` / `instep.choose`. Every restore by hand ends in `choose_after_restore` (no answer = no; 15.9.3 / 15.9.4).
  When both devices changed a save, `conflict_policy` decides: `Furthest` is the default (15.9.2, the user's wish), then `Ask` / `AutoNewest` / `AlwaysLocal`. `saveread.settles`
  names a side only with a reader in `SETTLES` (every slot exact, nothing further on the other side, not damaged, not a new game); anything else is asked. A new reader goes
  into `SETTLES` only when it reports every slot, never only the best or the sum (six were refused in 15.9.4: `docs/SAVE_FORMATS.md`). `every_slot` is for the comparison screen only. A save put back on purpose is decided by neither (`never_by_date`). Every place where a save is chosen shows `sm.compare_lines` (one screen for all).
- Memory cards (`memcards.py`, 15.6.0): one fact per game on a card, always `guess`; "unread" keeps fingerprints, so a game that differs and cannot be
  read stops `judge`. Only text the game writes itself; a GameCube text is a date, never a play time. Echoes: place `OP_...` = the opening (20 hearts = the start).
- When a PS2 save was written (16.11): `memcards.Save.saved`, from the card itself (`_pcsx2_index`, or the list of a card in one file; clock of Japan), never the date of the file on the NAS. Shown by `saved_rows`, never used to decide.
- `saveread.compare_copies` is the only source of every comparison (screen, pop-up, panel). Whoever changes a reader raises `saveread.PROGRESS_FORMAT` (`progress_of` keeps what was read). `timeline`, `restore_one`.
- Names from saves (16.7): `gameids.name_in_save`, asked only without a name, kept in `GameIDs.json`. RomM: `linked_by_another` = another device's save in our slot with the same file name proves the ROM.
- 3DS names come out of the ROM files (`gameids.roms_3ds`).
