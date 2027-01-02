# Design notes — Game Save Manager 14.8.5

Decisions with their evidence. Planned work itself: `docs/TODO.md`.

## Ryujinx folder mapping (14.6.1)
- Each numbered Ryujinx save folder's `ExtraData0` gives the title ID (bytes 0–7) and save type (0x20: 1 game save,
  3 device save, 2 download cache). 43 games found on the PC. Evidence:
  `GameSaveManager-Testing\Evidence\ryujinx-extradata.txt`, `ryujinx-auto-test.txt`.
- Wrong saved links are ignored: the user's manual attempt had linked folder `…018` to Pokémon BDSP
  `0100000011D90000`; the real folder is `…035`.
- `switch` prompts accept `ID, Name` and folder names, and keep other keys when naming.

## Per-game emulator saves, phase 1 (Games.json only)
- DuckStation → one game per `.mcd` (15). Dolphin → one game per `.gci` for USA (13) and EUR (1); the old
  `zEmu_GC - Dolphin` keeps only `SRAM.raw` + `MemoryCardA.USA.raw`.
- Ryujinx/Eden/Suyu/Citron entries became Switch sources (39 Switch games); `SwitchUnify: false` for now.
- Backup of the old Games.json: `Backups\Games.json\pre-emulator-split-20261123-022604`.

## Switch phase 2 (answer recorded in TODO: Eden)
**Since then:** `SwitchUnify` is on (2026-12-12, `docs/DATA_CHANGES.md`); the text below is how it stood on 2026-12-06.

Turning `SwitchUnify` on would make the newest copy win. Eden's bulk-copy time 19/10/26 14:30 would beat Citron
(11/07/26) for Fire Emblem Engage, Fire Emblem Three Houses, Xenoblade 2, Mario + Rabbids Kingdom Battle, though Citron
may hold more progress. `docs/TODO.md` ("Recommended order", 2026-12-06) records the answer as Eden for all four;
nothing has been copied and `SwitchUnify` is still false. Report:
`GameSaveManager-Testing\Evidence\switch-report-dryrun.txt`.
Plan to resolve it (2026-12-06, proposed): `docs/SWITCH_UNIFY_PLAN.md`, a "Switch save transfer" screen building on
Grahf Azura's Ryujinx/Yuzu transfer script, with per-title `Unify` answers in SwitchTitles.json.

## Manic Emu (iOS) iCloud sync (planned)
- iCloud for Windows is installed. Saves are per core: `Beetle PSX HW/<game>.srm` (raw 128 KB PS1 card, same format
  as a DuckStation `.mcd`); bsnes, Mupen64Plus-Next, Nestopia, Gearsystem, ClownMDEmu `.srm`; PPSSPP `PSP/SAVEDATA`;
  3DS; dolphin-emu `User/GC`.
- Plan: treat the iCloud folder as another copy of each game (like `SwitchCopies`): pull before play, push after,
  snapshot first, map file names per game, handle iCloud duplicates like `3DS(1)`.
- Transport options: rclone on the NAS (Apple ID + 2FA re-auth, ADP off, new dependency → approval), iPhone Shortcuts
  automations to an SMB share, or the PC as a bridge (PC must be on between iPhone and Deck play). Decided by the NAS
  model / Docker answer.
- The user plays Parasite Eve (PS1) now and plans Skies of Arcadia (GC).

## PCSX2
**Now (2027-01-01):** slot 1 = the folder card `Mcd001_converted.ps2`, slot 2 = `Mcd002.ps2` (empty); `Mcd001.ps2` and `PS2MemCardFolder.ps2` are in no slot. The game folders in the card are the card, and each has its own backup.
The cards are no longer read only (the user). What follows is how it came to that.

2026-12-09: the user created a Folder memory card, `PS2MemCardFolder.ps2`, and put it in slot 1. It holds only
`_pcsx2_superblock` so far (no saves yet; the old saves are still inside `Mcd001.ps2` / `Mcd002.ps2`; PCSX2 can
convert a card to a folder card from its memory-card settings). A folder card keeps one sub folder per game, so the
existing `PerGameSource` expansion (one game per sub folder, names in EmulatorTitles.json) fits without new code.
The user converted `Mcd001.ps2` to `Mcd001_converted.ps2` (slot 1, 14 save folders) and asked for it on 2026-12-09: the entry
`zEmu_PS2 - PCSX2 folder card` (`PerGameSource`, label `PS2`) was added and gives 14 `PS2 - <folder>` games; name them with
`python savemanager.py library`. First proposal, for the record:
`{"Name": "zEmu_PS2 - PCSX2 folder card", "PerGameSource": "C:/Users/<user>/Documents/PCSX2/memcards/PS2MemCardFolder.ps2",
"PerGameLabel": "PS2", "Platform": "Emulators"}`. Earlier notes:
Two shared 8 MB cards (`Mcd001.ps2`, `Mcd002.ps2`). Suggested: switch to Folder memory cards (believed available in
stable 2.x; the user is to check Settings > Memory Cards), then back up per-game subfolders. Nothing changed yet.

## Progress line (14.6.0/14.6.1)
Shown in dashboard, health check, verify, backup all, sync, sync all, startup; terminal only. Tested: old/new output
identical, 20/20 terminal tests, real Windows console. Evidence: `REPORT-progress-indicators.md`, `tty-test.txt`.
