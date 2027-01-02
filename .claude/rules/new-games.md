---
paths:
  - "newgames.py"
---

# New games, a backup for each game, EmuDeck

For every change to what is found and offered as a new game.

- New games (16.4): each source of `newgames.find` ends in time (Quiver gets half of the seconds), or the next ones are never looked at. What Steam Cloud keeps is left out (`NewGamesSteamCloud`, off), since 16.7 also a game of the list, never an emulator. On the Deck `emudeck` is the first source.
- A backup for each game (16.6): `newgames --split` turns the entry of a whole emulator into `PerGameSource` (+ `PerGameInner`) or `PerFileSource` (+ `PerFileDeep`: `core ~ game`) entries with `InsteadOf: [whole entry]`; the whole one rests
  (`SkipOn`) on a device only when all that take its place are there (`newgames.rest`). Old backups stay. A game that only the NAS has is in the list (`backed_up_names`, asked once). `perfile_files` is the one listing of files. `re:` in Exclude = a regular expression.
- PS3 / PSP (16.7): several folders are one game (`PerGameGroup`): where its folders are is `group_folders(game)`; its `Source` is every game's folder. Splitting: one line in `newgames.SPLITS`.
- EmuDeck (16.5): `newgames.EMUDECK` = where its emulators keep saves; only for entries of emulators without a place on this Deck, only folders that are there, the same inner folder as on the PC. An entry with a game for each file is
  offered with `place` and `games`. The linked page: one line (`short_row`) for what is in step, a table (`linked_rows`) only for what is not.
