# Data changes — things removed or overwritten in the user's own files

Every edit that removes or replaces something in `Games.json`, `MyIDs.json`, the title lists or other user files is
listed here: date, file, what went, why, and where the copy from before is. Newest first. Changes the program makes
by itself (shared settings, pasted-path repair) are in `Logs/<device>/Program-YYYY-MM.log`, not here.

## 2026-12-08 03:22 — Games.json: 16 duplicate keys removed from 13 entries (asked for by the user)
Copy from before: `Backups\Games.json\Games.json.bak-20261208-032234`. Each key was removed only after checking that
its value equalled the key that stays.
- `Catagory` (old spelling, same value `Telltale` as `Category`): The Walking Dead Season 1, The Walking Dead
  Season 2, The Wolf Among Us, Tales of Monkey Island 1, 2, 3, 4, 5.
- `Source` and `SourceSteamDeck` (same paths as `PerFileSource` / `PerFileSourceSteamDeck`): zEmu_PS1 - Duckstation.
- `Source` and `SourceSteamDeck` (same as `SwitchRyujinxSource` / `SwitchRyujinxSourceSteamDeck`): zEmu_Switch - Ryujinx.
- `Source` (same as `SwitchSource`): zEmu_Switch - Eden, zEmu_Switch - Citron.
- `Source` and `SourceSteamDeck` (same as `SwitchSource` / `SwitchSourceSteamDeck`): zEmu_Switch - Suyu.
Where they came from: the first shared-settings merge with the Deck on 2026-12-07 (docs/TODO.md item 95).
Effect on the other device: the removal is shared through the NAS, so the Deck drops the same keys at its next start.

## 2026-12-08 03:10 — Games.json: one game entry removed, one changed (asked for by the user)
Copy from before: `Backups\Games.json\Games.json.bak-20261208-031039`.
- Removed the entry `The Legend of Zelda - Ocarina of Time (2026)` (Process `eglantine`). The entry
  `The Legend of Zelda Ocarina of Time (2026)` (Process `lichii`, same Source) stays. Backups already made under the
  removed name on the NAS or the local folder were not touched.
- `Pokopia`: Source changed from the Switch emulator's save folder for that title to
  `D:\Quiver Launcher\Ports\Switch 2\PokopiaRecomp\save\account`; Process changed from `eglantine` to `Recompia`
  (confirmed by the user).

## 2026-12-07 03:22 — Games.json: changed by the program's shared-settings merge (not by hand)
Copy from before: `Backups\Games.json\Games.json.bak-20261207-032231`. Nothing was removed: 2 games and 24 keys were
added from the Deck's copy (see the entry above for the 16 that were duplicates).
