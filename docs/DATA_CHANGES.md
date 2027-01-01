# Data changes — things removed or overwritten in the user's own files

Every edit that removes or replaces something in `Games.json`, `MyIDs.json`, the title lists or other user files is
listed here: date, file, what went, why, and where the copy from before is. Newest first. Changes the program makes
by itself (shared settings, pasted-path repair) are in `Logs/<device>/Program-YYYY-MM.log`, not here.

## 2027-01-01 22:41 - The two PS2 cards in step (the user: "keep the game folders in Mcd001_converted.ps2 and the same games inside Mcd001.ps2 in step, both ways")

`Games.json`, `Settings.StepGroups`: new group `PS2` (the folder card and `Mcd001.ps2`, the console's own SYSTEM saves left out). Both cards held the same 12 games, so nothing was written into either.
Undo: take out the group. Before: `Backups/Games.json/Games.json.bak-20270101-224121`.

## 2027-01-01 22:31 - A backup for each game of PS3, PS4, PSP, Wii and Wii U (the user's request for 16.7)

`Games.json`, with `newgames --split`: six entries added (`zEmu_PS3 - RPCS3 games`, `zEmu_PS4 - ShadPS4 games`, `zEmu_PS4 - ShadPS4 other files`, `zEmu_PSP - PPSSPP games`, `zEmu_Wii - Dolphin games`, `zEmu_WiiU - Cemu games`). The five
whole entries stay in the list and rest on the PC (`SkipOn: ["Windows"]`). No save was changed (519 files compared before and after), the old backups stay. On the NAS: new folders `Emu/PS3`, `Emu/PS4`, `Emu/PSP`, `Emu/Wii`, `Emu/Wii U`;
every save file is in them. Left out on purpose: the Wii's `content/title.tmd` and the Wii U's `meta` (no saves). Undo: take out the new entries and the `SkipOn`. Before: the copy of 22:31 or later in `Backups/Games.json`.

## 2027-01-01 20:23 - Majora's Mask (N64) linked: RetroArch and Zelda64Recompiled, the recomp's save goes on (the user: "Use the recomp's")

`Games.json`, `Settings.StepGroups`: new group `Legend of Zelda, The - Majora's Mask (U)` (`Form` "n64 flash" for RetroArch). RetroArch's file holds the recomp's save now; the rest of that file and the recomp's own file are unchanged.
RetroArch's old save (a new game without progress) is kept in `Versions` (`BeforeLink-RetroArch`) and in `Backups/Keep in step`. Before: `Backups/Games.json/Games.json.bak-20270101-202330`.

## 2027-01-01 19:48 - A backup for each game of RetroArch and 3DS, the PS2 folder rests, Xenia added (the user: "16.6 should cover all")

`Games.json`, with `newgames --split`: four entries added (`zEmu_Retroarch srm games`, `sav games`, `other files`, `zEmu_3DS - Azahar games`). `zEmu_Retroarch`, `zEmu_3DS - Azahar`, `zEmu_3DS - Citra` and `zEmu_PS2 - PCSX2` stay in the list and
rest on the PC (`SkipOn: ["Windows"]`); `zEmu_PS2 - PCSX2 folder card` got `InsteadOf`. 20:06: `zEmu_X360 - Xenia` added (no game save there yet). Nothing was removed, no save was changed, the old backups on the NAS stay.
On the NAS: new folders `Emu/RetroArch`, `Emu/RetroArch sav`, `Emu/3DS`, two or three lines more in `layout.json`; 130 first backups, all compared with the saves: the same.
Undo: take out the new entries and the `SkipOn`. Before: `Backups/Games.json/Games.json.bak-20270101-194842`.

## 2027-01-01 15:34 - Majora's Mask 3D linked: Citra, Azahar and Majora ReMasked (the user's yes: "Link Majora now")

`Games.json`, `Settings.StepGroups`: new group `Zelda Majora's Mask 3D` with the save folder `00125600/data/00000001` of the three programs, and `Skip: ["00125600"]` in the group `3DS`, so that two links never work on the same folders.
Nothing was removed and no save was changed: all three were the same file (same MD5). Made with the program's own `linking.link`, which kept the saves first (`BeforeLink`).
Undo: take out the group and the `Skip`. Before: `Backups/Games.json/Games.json.bak-20270101-153429`.

## 2026-12-23 17:44 - Sonic 4 ep2 is back on the NAS; one Call of Duty entry instead of two (the user's yes: "yes bring back the normal save", "merge any missing info together but keep the (2026) one")

NAS, `Sonic 4 ep2/Current`: it was empty; `Sonic_save.dat` was copied into it from the version `2026-10-19__14-49-42__PC` (exactly the save that its record describes). Nothing was removed; the version stays. The game is
not installed now, so nothing was put on the PC: it comes with the first Sync all or launch after an install.
`Games.json`: `Call of Duty Modern Warfare 4` taken out, its `SteamAppID` (4435490) written into `Call of Duty Modern Warfare 4 (2026)`, which stays. Its Category (Action) was not taken over: the (2026) one is FPS, Shooter.
Both pointed at the same folder and both backups hold the same save. The backups under the old name stay on the NAS and in the local folder. Before: `Backups/Games.json/Games.json.bak-20261223-174445`.

## 2026-12-23 16:46 - Sam and Max 3 put away (the user's yes)

`Games.json`, `Settings.PutAway`: `Sam and Max 3 The Devils Playhouse`, with the program's own `put_game_away`. Its entry, save and backups stay; nothing was removed. Undo: main menu H, choose it, 16. Before: `Backups/Games.json/Games.json.bak-20261223-164641`.

## 2026-12-23 15:35 - 30 games got their program name (the user's own list)

`Games.json`, `Process` of 30 games that had none, so the watcher sees them close; nothing else in the file changed. Written with `pcwatch.write_names`. Not checked against installed games: a wrong name
only means that the game stays unseen. Left out: `Witchlight Notes` and `Dragon Age 1 Mods` (no games), `Sam and Max 3 The Devils Playhouse` (the user has it on Steam now). Before: `Backups/Games.json/Games.json.bak-20261223-153556`.

## 2026-12-22 17:40 - The double Ocarina of Time entry left Games.json (the user's yes)

`The Legend of Zelda Ocarina of Time (2026)` (Process `lichii`) backed up the same Lichii folder as `Switch - 0400486024DEC000`, which stays, like `OoT Remake (Longshot Recomp)`.
Its backups stay on the NAS under the old name. Before: `Backups/Games.json/Games.json.bak-20261222-174038`.

## 2026-12-22 17:23 - Three Switch saves repaired, the Longshot entry put back (the user's yes)

Mario Kart 8 Deluxe (`userdata.dat`), Mario Tennis Aces (`save7.dat`) and Super Mario 3D World + Bowsers Fury (`GameData.bin`) were a zip in a zip (TODO 311): in all 11
places on the PC, on the NAS (`Current`) and in RomM. Put back with the program's own Restore from the versions `2026-12-16__18-40-36__Deck`, `...18-40-47__Deck` and
`...18-40-39__Deck` (byte for byte the save that was inside the zips, so no progress went), then "keep this device's save" and a backup, which also sent them to RomM.
**Kept / undo:** the zips are in Versions (`2026-12-22__17-2x__PC__PreRestore`, `...__Deck`); copies of both in `Testing/rescue-2026-12-22`. The Deck still has the zips until its next Sync all.
Mario Kart 8 Deluxe has an older, different save in Versions as well (`2026-12-16__18-40-35__Deck`: 19 cup trophies and 15 gold star cups, against 22 and 14 now).
`Games.json`, `OoT Remake (Longshot Recomp)`: `SourceSteamDeck`, Platform, Favourite and Pinned back as they were on 21 December; `SwitchSourceSteamDeck` (a Windows path)
removed. Before: `Backups/Games.json/Games.json.bak-20261222-172936`.

## 2026-12-16 - RomM token rights, an old script moved (asked by the user)

`RomM.json` and `Backups/RomM`: only the user's Windows account and Windows itself (SYSTEM) have rights now; contents unchanged. Back: `icacls <path> /reset /T`
(15.6.0 sets them again at the next save). `Ryujinx and Yuzu Save Game Transfer Script.bat` moved from the program folder to `tools/old/` (not tracked), unchanged.

## 2026-12-15 evening - Two Steam shortcuts no longer go through Quiver (asked by the user)

SMM2 Recomp (`smm2recomp.exe`) and Astro Bot (`AstroHybrid.exe --play`, the port's own direct start); before: `QuiverLauncher.exe --launch <id>`.
Copy from before: `Backups/Steam shortcuts/shortcuts_<account>_2026-12-15_19-32-14_before-smm2-astro-direct_10-with-manager-lines.vdf`.

## 2026-12-15 19:18 - Six more Steam shortcuts start their own program (asked by the user)

Dusklight (start folder, icon; Quiver's option `--run "..."` removed), Syphon Filter (`SyphonFilter1Recomp`), Pokopia Eglantine (`pke.exe` was gone: `pkp.exe`),
Ocarina / Fortune's Weave / Mario Kart World on Eglantine (`Eglantine-Eglantine`, the copy Quiver keeps up to date: the user's choice; options kept).
Copy from before: `Backups/Steam shortcuts/*_2026-12-15_19-18-57_before-recomp-direct_*.vdf`.

## 2026-12-15 19:05 - Paths of the old Recomp2 folder point at Quiver Launcher (asked by the user)

**Why:** the user moved every recomp from `D:\Games\Recomp2\Apps` (gone) to `D:\Quiver Launcher` (`Ports`, `Emulators`, `Recreations`).
**Games.json, 22 paths:** 14 `Source`, 1 unused `SourceAPP` (Zelda64Recompiled), 7 copies in `StepGroups`. Only the folder part changed; names stay (also
"RPCS3 (Recomp2)" / "ShadPS4 (Recomp2)"). Copy from before: `Backups/Games.json/Games.json.bak-20261215-190531`.
**Steam, 7 shortcuts** (program, start folder, launch line, icon): Blue Dragon, Lost Odyssey, Mario Kart Super Circuit, Bloodborne, Sonic 3 AIR, OpenSmash,
Ocarina (Lichii). Copy from before: `Backups/Steam shortcuts/*_2026-12-15_19-05-36_before-recomp-move_*.vdf`. No save was touched.

## 2026-12-13 - Saves that no program used were adopted (asked by the user); nothing replaced in a game folder

**Switch, 18 titles** in Lichii, the other yuzu-type folders, (two also) Ryujinx, the NAS and local: 13 the Deck had (01002B00111A2000, 010036E00FB20000, Pokemon Mystery
Dungeon DX, 010040E0116B8000, 0100410016E82000, 010043B013C5C000, Bayonetta 3, 01005EA01C0FC000, 01009FB016286000, 0100C2500FC20000, 0100CC80140F8000,
0100CD801CE5E000, 0100E21011446000) and 5 of old copies (Axiom Verge, 0100646009FBE000, Breath of the Wild, Mario Party Superstars, Brilliant Diamond: 4 minutes).
The NAS copy of Mario Party Superstars also held a new game of Xenoblade 2; it is in that game's `Versions`.
**RetroArch, 15 new files** from the iPhone (only read): GoldenEye, Majora's Mask, Donkey Kong Country, 12 DS games. Undo = remove these files / folders.

## 2026-12-13 - iPhone (Manic Emu) saves updated; Melee = Dolphin's; A Link to the Past on the PC (asked by the user)

**iPhone folder in iCloud:** Chrono Trigger, Zelda 1 and Crystal Clear from RetroArch; Daxter slot 2 added from PPSSPP; Majora's Mask 3D, Fire Emblem Fates and
Ultimate NES Remix from Azahar, in `3DS` and in `3DS(1)`. Nothing deleted. **Kept / undo:** `Backups/iPhone (Manic Emu) before 2026-12-13` (all 198 save files).
**PC:** melee-pc got Dolphin's 2020 save (the other in `Backups/Keep in step/Smash Bros Melee`). New in RetroArch: the iPhone's A Link to the Past (9 hearts,
Master Sword, 3 pendants, 1 crystal); there was none.

## 2026-12-12 23:05 - Version 15 switched on; round trips for Minish Cap and Bloodborne; two Pokopia entries made one (asked by the user)

**Games.json:** `KeepInStep`, `StepGroups` (14 groups); entry `Pokopia` now points at `...\PokopiaRecomp\account`; entry `Pokemon Pokopia Recomp` removed (its NAS
folder stays). Copy from before: `Backups/Games.json/Games.json.bak-20261212-230524`.
**Saves:** Minish Cap (35 rupees) into RetroArch's `.srm` and Project Picori; Bloodborne recomp (23 minutes) into both ShadPS4 folders; first step: Fortune's Weave
and Ocarina from Lichii, Echoes from ReTri, Kid Icarus / Ultimate NES Remix / S.T.E.A.M. from Citra, Super Mario World from the recomp (6 exits against 2),
Crash 2 new in DuckStation, Twilight Princess new in Dolphin. `fefw.ini`: four paths of the old folder corrected.
**Kept:** `Backups/Round trips 2026-12-13` and `Backups/Keep in step/<game>`.

## 2026-12-12 22:10 - Furthest 3DS and Golden Sun saves; TEST: Longshot's Ocarina save in Lichii (asked by the user)

**What:** Super Mario 3D Land: Azahar's (world 2) into Citra. Mario Kart 7: the old copy's (`D:\NAS\emu saves`) into Citra and Azahar. Golden Sun Dark Dawn: the
iPhone's save into RetroArch's `.dsv` (its 122-byte ending kept; the iPhone file only read). Ocarina: Longshot's six slots into
`Settings\NAND\...\0400486024DEC000` (slot 1 and the options are new). **Kept / undo:** `Backups/Furthest saves 2026-12-12 night`, one folder each.

## 2026-12-12 night - TEST: the 11-heart Echoes save in ReTri (asked by the user)

**What:** `save\save_0` of ReTri filled with Lichii's Zelda Echoes save (a new game started for the test was there). Lichii's was only read.
**Kept / undo:** `Backups/ReTri save before the test 2026-12-12`.

## 2026-12-12 20:55 - Missing PS3, Wii U and 3DS saves added; Cemu in the manager; Pokopia everywhere (asked by the user)

**Added only, nothing replaced** (from `D:\NAS\emu saves`, which was only read): 32 PS3 save folders in both RPCS3 folders (Tales of Graces f slots 17-45,
Ratchet & Clank ToD slot 4, Resistance, White Knight Chronicles II); 5 Wii U games in Cemu; 3DS: 2 games Citra -> Azahar, 7 Azahar -> Citra, 0011c400 in both.
Undo = remove those folders. **Games.json:** entry `zEmu_WiiU - Cemu`; copy from before `Backups/Games.json/Games.json.bak-20261212-205635`.
**Pokopia** (loaded by the user in Lichii) in every yuzu-type folder, on the NAS and local; replaced copies in its NAS `Versions`.

## 2026-12-12 night - Fortune's Weave everywhere; TEST: the recomp's Pokopia save in Lichii's folder (both asked by the user)

**What:** Fortune's Weave (loaded by the user in Lichii) in every yuzu-type folder on the PC, on the NAS and local. Pokopia: the four files in
`Settings\NAND\...\0400A3A01EE4C000` replaced by Recompia's (`account\`, only read).
**Kept / undo:** replaced Fortune's Weave copies in its NAS `Versions`; Pokopia in `Backups/Pokopia before the recomp test 2026-12-12` (`Lichii`, `Recomp`).
No Backup all / Sync all on the PC until the user said whether Pokopia loads. (The same warning in the next entry is over.)

## 2026-12-12 late evening - TEST: the recomp's Fortune's Weave save in Lichii's folder (asked by the user)

**What:** `000/Auto`, `Chapter_Ism_0_2`, `Global` replaced and `Chapter_Ism_0_3` added in `Settings\NAND\...\04007EF01F8AE000`, from the Goldoire fefw-recomp
(`D:\Quiver Launcher`, only read). **Kept / undo:** `Backups/Fortunes Weave before the recomp test 2026-12-12` (`Lichii`, `Recomp`).
No Backup all / Sync all on the PC until the user said whether it loads.

## 2026-12-12 20:01 - Mario Kart 8 (21 gold) and Xenoblade 2 (the recomp's save) everywhere (asked / tested by the user)

**What:** Mario Kart `userdata.dat` of November 2023 (21 gold, was 18) and the Xenoblade 2 save that the user loaded in Lichii, in every PC emulator folder,
on the NAS and in the local backup. **Kept:** every replaced copy in the game's NAS `Versions` (`...__PC__Repair-<emulator>`, and the shared ones).
The warning of the entry below (no Backup all) is over.

## 2026-12-12 evening - TEST: the recomp's Xenoblade 2 save in Lichii's folder (asked by the user)

**What:** `bf2option.sav` and `bf2savefile.sav` in `Settings\NAND\...\0100E95004038000` (shared by Lichii, Citron, Eden, Eglantine) replaced by the copies
of the XC2 recomp. The recomp's own folder was only read.
**Kept / undo:** `Backups/Xenoblade 2 before the recomp test 2026-12-12` (`Lichii` = put this back; `Recomp` = the recomp's). No Backup all / Sync all on the
PC until the user said whether it loads: the test save has the newest date and would go to every emulator and the NAS.

## 2026-12-12 18:47 - Kirby, Mario + Rabbids Kingdom Battle, Metroid Dread: the furthest saves (allowed by the user)

**What:** from the old Deck copy `D:\NAS\emu saves\ryujinx\save` (only read): Kirby 8% (was 2%), Rabbids 22 chapters (was 1), Dread 11 hours
(was a blank start), in every PC emulator folder, on the NAS and in the local backup.
**Kept:** every replaced copy in the game's NAS `Versions` (`...__PC__Repair-<emulator>`).

## 2026-12-12 18:20 - Zelda Echoes: the furthest save everywhere (tested and confirmed by the user in Lichii)

**What:** the save started September 2024 (11 hearts; the user's test autosave of 18:09 included) in Ryujinx, Eden/Suyu, Citron, Lichii,
Citron-Nightly, on the NAS and in the local backup. The save it replaced: 5 hearts, June 2026.
**Kept:** every replaced copy in the game's NAS `Versions` (`...__PC__Repair-<emulator>`). The user's two test folders were moved out of the
live save folder to `Backups/Zelda Echoes test folders 2026-12-12` (the user's yes); `eglantine.exe` was ended (the user's yes).

## 2026-12-12 16:50 - Citron-Nightly given the right saves and added (asked by the user: every emulator the same saves)

**What:** Citron-Nightly has its own save folder. 30 games filled; replaced there: Zelda Echoes (a new game started 16:10 that day), Mario
Kart 8, Sparks of Hope, 01004D300C5AE000. `Games.json`: entry `zEmu_Switch - Citron Nightly` added.
**Kept:** the replaced saves in each game's NAS `Versions` (`...__PC__Repair-Citron-Nightly`), the whole folder as it was in
`Backups/Citron-Nightly saves before 2026-12-12`; `Backups/Games.json/Games.json.bak-20261212-165036`.

## 2026-12-12 04:13 - The three held-back Switch games settled (copies chosen by the user)

**What:** one save in Ryujinx, Eden/Suyu, Citron, Lichii, on the NAS and in the local backup: Super Mario Party Jamboree (the Deck's,
May 2026; only `bqSaveData` and `bqSaveData2`: the folder also held five files that look like Breath of the Wild's: `0/`, `option.sav`,
`tracker/`), Zelda Tears of the Kingdom (Eden's, August 2023), 01004AD014BF0000 = Sonic Frontiers (the Deck's, December 2022).
**Kept:** every replaced copy in the game's NAS `Versions` (`...__PC__Repair-<emulator>` and the old shared copies `...__Deck`).
**Games.json:** `SwitchUnifyHold` emptied. Copy from before: `Backups/Games.json/Games.json.bak-20261212-041710`.

## 2026-12-12 03:37 - Switch saves repaired on the PC and the NAS (asked by the user)

**Why:** several Switch saves held another game's files (mixed up on the Deck before 2026-12-09, spread by Sync all).
**What:** 17 games got one right save in Ryujinx, Eden/Suyu, Citron, Lichii, on the NAS and in the local backup: 01001F5010DFA000
(Legends: Arceus, the two files that were in Donkey Kong), 01004D300C5AE000, 010059B017F9E000 (Eden's), Donkey Kong (`save.bin` only),
Fire Emblem Engage (`Auto`, `Global`, `Manual0-2`), Fire Emblem Three Houses (the May 2026 save: `auto`, `slot00-14`, `suspend`,
`system`), Mario + Rabbids Kingdom Battle (Citron's), Sparks of Hope, Mario Kart 8 (`userdata.dat`; six replays of Ryujinx left out),
Metroid Prime Remastered, Pokemon Scarlet, Super Mario Bros Wonder, Super Mario RPG, Smash (`save_data` only), Xenoblade 2, Zelda
Echoes of Wisdom (the PC's), Link's Awakening. Source where not named: the user's `Switch Most Updated` folder, which was only read.
**Kept:** every replaced copy on the NAS in the game's `Versions` (`...__PC__Repair-<emulator>`, and the old shared copy), and all
four emulator save folders as they were in `Backups/Switch saves before 2026-12-12` (531 MB; delete it when all is well).
**Games.json:** entry `zEmu_Switch - Lichii` added, `SwitchUnify` true, `SwitchUnifyHold` with three title IDs. Copy from before:
`Backups/Games.json/Games.json.bak-20261212-033734`. NAS + local record of Metroid Prime 4: fingerprint without ExtraData.

## 2026-12-10 01:01 — NAS: layout file moved into the program folder (chosen by the user)
The user had moved `V:\Games\Saves\_GameSaveManager layout.json` into `_GameSaveManager\logs\` at 00:46, so 14.8.8 saw
the NAS as ungrouped (nothing went wrong: no new folders appeared in the root). The user chose "program folder":
14.8.9 reads `_GameSaveManager\layout.json`, and Claude moved the file there (`mv`, contents unchanged, 617 bytes).
Checked afterwards: the PC finds the 6 groups and the `Emu\Switch` folders. To reverse: move it back to the root.
The Deck reads it there only from 14.8.9 on.

## 2026-12-09 22:56 — NAS updates folder and Backups/Packages: first 14.8.7 package replaced by the final build
`_GameSaveManager\updates\GameSaveManager-v14.8.7.zip` on the NAS and `Backups\Packages\GameSaveManager-v14.8.7.zip`
(program packages, not user data) were overwritten with the rebuilt 14.8.7 (version.json fix added) about 20 minutes
after the first build, before the Deck installed it. Nothing else was changed.
Found at the same time, NOT changed: the NAS program folders were already moved into `_GameSaveManager\` at 14:36
(by the user: `layout --apply` on the Deck after it ran 14.8.6, confirmed 2026-12-10), and the 14.8.6 bug left
`_GameSaveManager\_GameSaveManager settings\` (PC and Deck `version.json` only). The user may delete it by hand.

## 2026-12-09 14:04 — NAS and local backup folders: grouped layout applied (asked for by the user)
`python savemanager.py layout --apply` on the PC after the Deck reported 14.8.4: 71 game folders on the NAS
(`V:\Games\Saves`) and 71 in the PC's local folder (`D:\Games\Crack Games\Crack Saves`) were moved (renamed, nothing
copied or deleted) into `Emu\Switch` (24), `Emu\DuckStation` (15), `Emu\Dolphin GC USA` (13), `Emu\Dolphin GC EUR` (1)
and `Emu\Whole emulators` (18). The file `_GameSaveManager layout.json` was written in both roots. To reverse:
`python savemanager.py layout --undo`. Nothing was removed. The Deck's own local folder is grouped when the user runs
`layout --apply` there.

## 2026-12-09 14:20 — NAS updates folder: first 14.8.6 package replaced by the final 14.8.6 build
`_GameSaveManager updates\GameSaveManager-v14.8.6.zip` (a program package, not user data) was overwritten with the
rebuilt package (GONE HERE added) before any device installed the first one.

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

## 2026-12-14 16:12 — Games.json: two Quiver recomps added (user's permission, this session)
Copy from before: `Backups\Games.json\Games.json.bak-20261214-161237` (made by `edit_games_json`). Nothing removed or changed.
Added, with the save folder Quiver's own backups name (`D:\Quiver Launcher\Saves\<app>\*.zip`, `quiver-save.json` places) and
saves found there: `yRecomp_AstroHybrid - Astro Bot` (`...\Ports\PS5\AstroBot-AstroBotPCPortAstroHybrid\Build\RunHybrid\_sd_mem`,
Process `AstroHybrid`) and `yRecomp_Vajra - Asura's Wrath` (`...\Ports\PS3\AsurasWrath-Vajra\user\dev_hdd0\home\00000001\savedata`,
Process `Vajra`). Shared with the Deck through the NAS settings like any Games.json change (no path there: skipped on the Deck).
