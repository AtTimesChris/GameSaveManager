# Testing — Game Save Manager 16.12

Two kinds of testing:

1. **Automated tests** (section 1): one command, synthetic data in a temporary folder, never your real saves. Claude
   runs these before every release; you can run them any time.
2. **Your hands-on tests** (sections 2 to 16): what only you can check, on your real PC, Deck, NAS and RomM. Each
   step says what to do, what you should see, and what to do if you see something else.

**Marks:** `[x]` works (your test) · `[x] - ❌` does not work, what went wrong in bullets under it · `[~] ~` partly tested · `[x] ✍️` works, with a note under it · `[ ]` not tried yet. **Claude's own testing, not yet yours:** `[~] 🤖 ✅` its tests pass · `[~] 🤖 ~` only partly testable (a bullet says what not) · `[~] 🤖 ❌` fails · `[~] 🤖 ✍️` Claude's note. Lines ending in a hidden `%%t <id>%%` are marked by /check-testing; mark the others yourself, notes on lines under the step.

Steps that passed are in `docs/TESTING_ARCHIVE.md`. The marks on each step say what you have tried. Begin with the list below; the sections after it are older and can wait.

## What to test now, in this order (after 16.12)

0. **16.12 first:** 13zze.1 and 13zze.2 (PC). Then 16.11: 13zzd.1 to 13zzd.3 (PC).
0. **16.10:** 13zzc.1 to 13zzc.3 (PC).
0. **16.8:** 13zza.1 (PC), 13zza.3 (Deck). Nothing may look different.
0. **Then 16.7:** 13zz.1 to 13zz.5. Then 16.6: 13zy.1 to 13zy.4. Then 16.5: 13zx.1 to 13zx.3. Then 16.4: 13zw.1 to 13zw.3 (PC). Then 16.3: 13zv.2 and 13zv.3 (PC).
0. **16.2:** Deck 13zu.1, 13zu.2, then 13zu.3 to 13zu.6 on both.
0. **Then 16.1:** PC 13zt.1 to 13zt.6 (ten minutes), Deck 13zt.7 (install, close, start, close). Then the list of 16.0:

1. **PC:** start the program, Y (Sync all). The three old problems (DuckStation, Ocarina recomp, Sonic 4 ep2) go away.
2. **Deck:** no game open, U, install the newest version, start again, Sync all (13zi.1, 13zp.1).
3. **Deck, once:** the panel (13zs.10).
4. **Both, the main thing:** play on one, go on with the other (13zs.1), a few days long, also Parasite Eve (13zq.1), Three Houses from Steam (13zq.3) and Ocarina (13zs.5).
5. **PC, one evening:** 13zs.2, 13zs.6, 13zs.7, 13zs.8, 13zs.9. **Deck, the same evening:** 13zs.7, 13zs.9, 13zs.11.
6. **With a save that you can spare:** 13zs.4 (new game over an old one), then 13zs.3 (two different saves). They cover the older 13s.1 to 13s.3, 13v.1, 13v.2 and 13f.5.
7. **Later, by itself:** 13zs.13 (the monthly proof), 13zs.12 (only if you want the Deck to update itself).
8. **Only a look, yes or no:** what `/check-testing` still asks. The logs answer the rest.

## 0. Before you start

**Safety nets already in place (nothing to do, just know they exist):**

| If this goes wrong | It can be undone with |
|---|---|
| An upgrade | `python savemanager.py upgrade --rollback` (the previous version is in `Backups\Program versions`) |
| A fetch or restore replaced a save | Game menu **9** (undo the last restore / pull); every replaced save is also in that game's `Versions` |
| Games.json was changed | Dated copies in `Backups\Games.json` (newest 20), listed in `docs/DATA_CHANGES.md` |
| The shared settings went wrong | The NAS keeps older copies in `_GameSaveManager shared\history` |
| Grouped folders (section 15) | `python savemanager.py layout --undo` (also puts the program folders back) |
| A RomM fetch replaced a save | The save you had is backed up first: game menu `11` lists it, `3` restores it |

**Versions:** which version runs where stands at the top of `SessionHandoff.md`.

**How to record results:** type `/check-testing` in Claude Code (section 17).

**Where the details of a problem are:** `Logs\PC\Program-2026-12.log` (every start, answer, problem line and error) and
the run logs next to it (`SyncAll-...`, `Backup-...`, `Launch-...`).

## 1. Automated tests (2 minutes)

In PowerShell, in the program folder:

```powershell
python -B -I tests/run_all.py
```

**Expect:** one line that begins with `... passed, 0 failed`. It copies only the program files to a temporary folder; your Games.json, saves and NAS are never touched. The full text is in `tests/last_run.txt`.

**If a line says FAIL or CRASHED:** copy the lines under it and send them to Claude.

## 3. Repair the empty NAS copies (PC) — do this once

The audit on 2026-12-09 found three games whose NAS `Current` folder is empty although their record says otherwise.

Each step: what to do → *what you should see*.
- [ ] **3.3** `python savemanager.py repair` again → *Only Sonic 4 ep2 is left.*
- [ ] **3.4** Sonic 4 ep2: its save file is not on the PC at all. If you want it back: game menu > `3` Restore and pick one of its three versions, or back it up from the Deck if it is there. → *The save appears at `...\Sonic the Hedgehog 4 - EP 2\Sonic_save.dat`.*

### 3b. Empty NAS folders — you tidy these by hand (optional)

The program never deletes these; you decide. Listed on 2026-12-09: each folder below has nothing in `Current`, nothing
in `Versions` and no `meta.json` (no backup ever reached it). Only the helper files (`Backup ... .bat`,
`Restore ... .bat`, `Save Information.txt`) are in some of them.

**Games no longer in Games.json — safe to delete the whole folder** (in `V:\Games\Saves`):

- [ ] `Blue Prince`: Open `Current` and `Versions`: both empty
- [ ] `PEAK`: Same
- [ ] `Sifu`: Same

**Games still in Games.json — leave them** (deleting is pointless: the next backup of that game makes the folder
again, and fills it once the game has a save): Assassins Creed 1, Crysis 3, Dispatch, Dragon Age 2, Dragon Age 3
Inquisition, Europa Universalis V, Jet Set Radio, Little Nightmares III, Pinball FX, Pizza Tower, Random RPG, Session
Skate Sim, Splinter Cell 3 Chaos Theory, Starbound, Super Meat Boy 1, Syphon Filter 1, Tales of Monkey Island 2, 3, 4
and 5, The Outer Worlds 2, Titan Soul, Vandal Hearts. If one of these games is not on this PC any more, remove it from
Games.json first (game menu or Games.json), then delete its folder.

**Not empty by mistake, keep:** `ManicEmu\FromPhone` (empty on purpose: the planned phone bridge, TODO 108).

Each step: what to do → *what you should see*.
- [ ] **3.5** Open `V:\Games\Saves\Blue Prince`, `PEAK`, `Sifu`; check `Current` and `Versions` are empty; delete the three folders in Explorer → *Gone. Nothing else changes.*
- [ ] **3.6** `python savemanager.py status` → *No new problem lines. Tell Claude so the audit list in `docs/DATA_CHANGES.md` can note it.*

## 4. Back up, versions, restore (PC)

Pick a game you play, say **Hollow Knight** or any game with a small save.

Each step: what to do → *what you should see*.
- [~] 🤖 ✅ **4.3** At the question type two numbers, e.g. `2 1` → *"Added / Removed / Changed / The same" between those two versions.* %%t 4.3%%
    - 🤖 🖥️ off screen (no picture): 2 versions; the comparison printed: Added, Removed, Changed, The same.
- [~] 🤖 ✅ **4.4** Game menu `10` Pin a version, label it "test pin" → *The version shows PINNED in `11`. Pick it again in `10` to unpin.* %%t 4.4%%
    - 🤖 🖥️ off screen (no picture): Pinned with its label: yes; picked again: unpinned. NAS   Alpha  /  2026-12-22__01-40-00__PC   [test pin] |   1 pinned version(s). Pin or unpin one: game menu, 
    - 🤖 🖥️ off screen (no picture): Pinned with its label: yes; picked again: unpinned. NAS   Alpha  /  2026-12-23__02-08-03__PC   [test pin] |   1 pinned version(s). Pin or unpin one: game menu, 
- [~] 🤖 ✅ **4.5** `python savemanager.py versions "<game>" --extract 2 C:\Temp\look` → *"Copied N file(s) ... Your save and the backups were not touched." The folder holds that version. Delete `C:\Temp\look` yourself afterwards.* %%t 4.5%%
    - 🤖 🖥️ off screen (no picture): Exit 0; 3 file(s) copied out; the save unchanged. Copied 3 file(s) of 2026-12-22__01-40-00__PC to D:\Program Files - Mine\GameSaveManager\AutoTester\sandbox\tem
    - 🤖 🖥️ off screen (no picture): Exit 0; 3 file(s) copied out; the save unchanged. Copied 3 file(s) of 2026-12-23__02-08-03__PC to D:\Program Files - Mine\GameSaveManager\Testing\wt-15.9.0\Auto
- [~] 🤖 ✅ **4.6** Game menu `12` Export the save to a zip → *A zip in `Backups\Exports`. Open it: it holds the save files.* %%t 4.6%%
    - 🤖 🖥️ off screen (no picture): Alpha-20261222-014004.zip: 3 file(s), the save is in it.
    - 🤖 🖥️ off screen (no picture): Alpha-20261223-020809.zip: 3 file(s), the save is in it.
- [~] 🤖 ✅ **4.7** Game menu `4` Details → *Shows "Play time here", "Status", last backup on NAS and local.* %%t 4.7%%
    - 🤖 🖥️ off screen (no picture): Shows: Play time here, Status, NAS, local (wanted Play time here, Status, NAS, local).
- [~] 🤖 ✅ **4.8** Game menu `13`, press `F` → *Details now says "Status: Finished". `13` then `A` puts it back to automatic.* %%t 4.8%%
    - 🤖 🖥️ off screen (no picture): After F Details says Finished: yes; after A it is automatic again: yes.

## 5. Sync all and its preview (PC)

Each step: what to do → *what you should see*.
- [ ] **5.3** Watch for `zEmu_GC - Dolphin` → *It no longer stops with "Access is denied" (fixed in 14.7.6).*
- [ ] **5.4** Zelda Tears of the Kingdom may say "upload too slow" → *Known (666 files in its album folder). It carries on next time.*
- [ ] **5.5** Status afterwards → *"No local backups waiting to upload", or only games that really are newer here.*

## 6. Get the other device's save now (PC, later also the Deck)

Each step: what to do → *what you should see*.
- [~] 🤖 ✅ **6.3** Game menu `9` right after 6.2 → *Your previous save comes back.* %%t 6.3%%
    - 🤖 🖥️ off screen (no picture): Save before: 'alpha before the restore'; after restore: 'alpha level 1797903599-2'; after undo: 'alpha before the restore'.
    - 🤖 🖥️ off screen (no picture): Save before: 'alpha before the restore'; after restore: 'alpha level 1797991683-2'; after undo: 'alpha before the restore'.
    - 🤖 🖥️ off screen (no picture): Save before: 'alpha before the restore'; after restore: 'alpha level 1798859408-2'; after undo: 'alpha before the restore'.

## 7. Playing through Steam (PC)

Each step: what to do → *what you should see*.
- [~] 🤖 ✅ **7.2** `python savemanager.py playtime` → *That game with the minutes you played, the device, and "Playing".* %%t 7.2%%
    - 🤖 🖥️ off screen (no picture): After a 65-second game: 'Fake Game:  1 min  (PC 1 min)   last 2026-12-22 01:41   Playing' (minutes counted: yes; 'Playing': yes).
    - 🤖 🖥️ off screen (no picture): After a 65-second game: 'Fake Game:  1 min  (PC 1 min)   last 2026-12-23 02:09   Playing' (minutes counted: yes; 'Playing': yes).
## 8. Shared settings PC and Deck (after the Deck is upgraded, section 13)

Each step: what to do → *what you should see*.
- [ ] **8.1** First menu start on the Deck after upgrading → *It may list settings that exist on one side only (for example Deck paths) and ask **K** keep them all / **R** one by one. Choose **K** unless something looks wrong.*
- [ ] **8.2** On the PC add a test game with `N` (or edit Games.json), then start the Deck's menu → *The game is on the Deck too.*
- [ ] **8.3** Delete the test game on the PC (game menu or Games.json), start the Deck's menu → *It is gone on the Deck as well.*
- [ ] **8.4** Status on either device → *"`<other device>` runs 14.8.6" (or says which is older).*

## 9. Pasting a path into Games.json (PC)

Each step: what to do → *what you should see*.
- [ ] **9.1** Open Games.json, change a test game's `"Source"` to a path pasted from Explorer with single `\` (e.g. `D:\Games\Test\save`). Save, even though the editor underlines it. → **
- [ ] **9.2** Start the menu (or `python savemanager.py status`) → *"Games.json: pasted Windows path(s) fixed on 1 line(s) ... Copy from before: Backups\Games.json\...pasted-paths". The file now has `\\`.*
- [ ] **9.3** Optional: add `"$schema": "./Games.schema.json",` as the first line inside Games.json after running `python savemanager.py schema` → *VS Code / Visual Studio now suggests key names as you type.*

## 10. Upgrade (PC)

Each step: what to do → *what you should see*.
- [ ] **10.2** `A` → *Every version once, newest first, marked newer / installed now / older. Enter cancels.*
- [ ] **10.3** NAS folder `_GameSaveManager updates` (later `_GameSaveManager\updates`, section 15) → *The newest three packages (14.8.4, 14.8.5, 14.8.6); the rest are in `older`.*
- [ ] **10.4** Only if you want to try rollback: `python savemanager.py upgrade --rollback`, then menu `U` and install 14.8.6 again → *"Putting back version 14.8.6 (the build before) ...", then 14.8.6 again.*

## 11. PCSX2 folder memory card (PC)

Each step: what to do → *what you should see*.
- [ ] **11.1** Menu `A` All games, look for `PS2 - ` → *14 games, one per save folder on `Mcd001_converted.ps2` (e.g. `PS2 - BASCUS-97399GodOfWar`).*
- [ ] **11.2** `python savemanager.py library` → *Lets you give them proper names (God of War, Ratchet & Clank, ...).*
- [ ] **11.3** Play a PS2 game in PCSX2 and save, then back that PS2 game up (game menu `2`) → *The NAS gets a `PS2 - ...` folder with that game's save folder.*

## 12. RomM (PC)

Already done: pairing; `romm link --all` linked and sent about 27 single-file saves (DuckStation cards, Dolphin
`.gci` files, Donkey Kong Country TF). New in 14.8.6: saves kept in a folder (Switch games such as Xenoblade
Chronicles 2, the PS2 folder card) can be linked too and go to RomM as one zip; a card you deleted since the last sync
shows **GONE HERE** and is never brought back by itself; Settings item 21 syncs by itself.

State on 2026-12-09 after 14.8.6 (from `romm list`, nothing changed): Castlevania SOTN and Suikoden "send to RomM"
(played since); Parasite Eve (USA) (Disc 1)_1 "fetch from RomM" (RomM's copy differs: check 12.3 first);
GONE HERE: Metal Gear Solid (Europe)_1, Metal Gear Solid_1, Parasite Eve (USA)_1, Parasite Eve_1, Parasite Eve_2
(the cards you merged when sorting the PS1 cards).

Each step: what to do → *what you should see*.
- [ ] **12.2** `python savemanager.py romm list` → *One line per linked game as above; "Nothing was changed".*
- [ ] **12.3** Parasite Eve (USA) (Disc 1)_1 says "fetch from RomM": in RomM's web page open Parasite Eve > saves and look at slot "GameSaveManager - Parasite Eve (USA) (Disc 1)_1" (date, size). Did you upload or play it there? → *If you changed it in RomM: go on, the fetch backs your card up first. If you did not and want to keep your card: `romm unlink "DuckStation - Parasite Eve (USA) (Disc 1)_1"`, then `romm link` it again (search Parasite Eve); the next `romm sync` asks "R = take RomM's / M = send mine" - press `M`.*
- [ ] **12.4** The GONE HERE cards: if you merged them on purpose, unlink each: `romm unlink "DuckStation - Parasite Eve_1"` (and the other four) → *"link removed (nothing was deleted in RomM)". They no longer show in `romm list`.*
- [ ] **12.5** `python savemanager.py romm link --all` → *Suggestions now include the Switch games (Xenoblade Chronicles 2, Zelda TotK, ...) and the PS2 games, if RomM has those ROMs. Check each line; type numbers of wrong ones to leave them out, then Enter.*
- [ ] **12.6** Link the rest by hand: `romm link "SLUS-01235"` (search `Rayman 2`); `romm link "69-GKLE"` (search `Return of the King`); your new per-game PS1 cards (`romm link "<card's game name>"`) → *Each linked. Cards of a game that already has a card linked get their own slot.*
- [ ] **12.8** Xenoblade Chronicles 2 in RomM's web page > saves → *A file `Switch - Xenoblade Chronicles 2.zip`. Download it and open it: the save files from the Ryujinx save folder. (RomM's own player cannot use this zip; it is a safe copy.)* %%t 12.8%%
- [ ] **12.9** Folder save back from RomM: in RomM, upload a different zip for a small Switch game you can test with, run `romm sync` → *"fetched from RomM (the save you had is in Versions, N files)". The files are in the Ryujinx save folder; game menu `11` shows a version made just before. To undo: game menu `3` and pick that version.*
- [ ] **12.10** Play one linked DuckStation game, save, `romm list` → *That game: "send to RomM".*
- [ ] **12.12** Play a linked game through Steam (section 7), quit → *The launch log (`Logs\PC\Launch-...`) has "RomM auto sync (after the game): 1 sent". Nothing was asked.*
- [ ] **12.13** Menu `Y` Sync all → *At the end of its log: "RomM auto sync (after Sync all): ..." with the counts.*
- [ ] **12.14** Stop the RomM container (or unplug the network) and start a linked game through Steam → *The game starts after at most about 10 seconds' extra wait; the log says "RomM auto sync (before the game) skipped: RomM is not reachable".*
- [ ] **12.15** Open a linked game in RomM's own player (browser) → *Unknown whether RomM's player reads a DuckStation `.mcd` / Dolphin `.gci` as it is: tell Claude what happens.*

## 13. Steam Deck: upgrade and gaming mode

Each step: what to do → *what you should see*.
- [ ] **13.1** Deck desktop mode: start the menu, `U` → *"1 Install 14.8.6 (newer)" (from the NAS). Install it.*
- [ ] **13.2** Start the menu again → *"What's new in 14.8.6" once, then the normal menu. PC Status then says "Deck runs 14.8.6".*
- [ ] **13.3** Steam (desktop mode): Add a Non-Steam Game > `GameSaveManager.sh` (if it is not there yet) → *It is in the Steam library.*
- [ ] **13.4** Switch to gaming mode, start it from the library → *A full-screen terminal with big lines: SYNC ALL, WHAT WOULD SYNC ALL DO?, BACK UP EVERYTHING NOW, STATUS, PLAY TIME, RECENT GAMES, SAVES CHANGED ON BOTH DEVICES, QUIT.*
- [ ] **13.5** D-pad up / down, A, B → *`>>>` moves; A opens; B goes back / quits. If nothing moves: in the shortcut's controller settings set D-pad to the arrow keys, A to Enter, B to Escape, and tell Claude.*
- [ ] **13.6** Is the text readable from where you hold the Deck? → *Tell Claude yes / too small.*
- [ ] **13.8** RECENT GAMES > a game > GET THE OTHER DEVICE'S SAVE → *"Fetched ..." or "already has the same save".*
- [ ] **13.10** SAVES CHANGED ON BOTH DEVICES (if any) → *Pick a game, then USE THE SAVE FROM PC / KEEP THIS DEVICE'S SAVE / DECIDE LATER.*
- [ ] **13.11** QUIT → *Back to the Steam library.*

### 13b. Gaming mode in 14.8.9 (Deck in gaming mode, or `python savemanager.py bigmenu` on the PC)

Each step: what to do → *what you should see*.
- [ ] **13b.1** Open the big menu, move up and down → *The screen is redrawn in place (no pile of old screens to scroll through). The first 7 items are where they were; new items sit at the end above QUIT.*
- [ ] **13b.2** STATUS → *While it runs you see the output; then one page: SUMMARY on top, everything below. D-pad down scrolls, A or B goes back.*
- [ ] **13b.3** ALL GAMES → *Every game A-Z; a long list shows "more below (n of N)". Pick one: BACK UP NOW, GET THE OTHER DEVICE'S SAVE, RESTORE A VERSION, UNDO THE LAST RESTORE, SYNC WITH ROMM (linked games only), BACK.*
- [ ] **13b.4** A game > RESTORE A VERSION > a version > NO → *Nothing changes. (YES restores it; your save goes to a Pre-restore snapshot; UNDO THE LAST RESTORE > YES puts it back.)*
- [ ] **13b.5** ROMM SYNC BY ITSELF: OFF (switch) → *Says "is now ON"; the menu line shows ON; Settings item 21 shows it too. Switch it back if you do not want it.*
- [ ] **13b.6** HOLIDAY MODE (switch) twice → *ON, then OFF again.*
- [ ] **13b.7** DEVICES, RESTORE DRILL → *Versions and last backups; three random games PASS.*
### 13c. Saves changed on both devices, and the Zelda / Donkey Kong cases (14.8.12)

Each step: what to do → *what you should see*.
- [ ] **13c.1** Deck: install 14.8.12 (gaming mode: UPDATE TO 14.8.12, or desktop `U`) → *The menu restarts on the new version. Afterwards the item reads "PROGRAM IS UP TO DATE".*
- [ ] **13c.2** Deck gaming mode: SYNC ALL → *When Donkey Kong (or another game) is changed on both devices, a screen asks right after: USE THE SAVE FROM PC / KEEP THIS DEVICE'S SAVE / DECIDE LATER. For Donkey Kong choose KEEP THIS DEVICE'S SAVE (the Deck has your newest play), then SYNC ALL again: it is sent.*
- [ ] **13c.8** Deck: make Steam start Donkey Kong (and other emulator games) through the save manager: desktop mode `python3 savemanager.py steamsetup` (it closes and reopens Steam) → *Afterwards closing the game in gaming mode backs it up (a `Launch-...` log appears in `_GameSaveManager\logs\Deck`).*
- [ ] **13c.9** 14.8.13, PC (Steam may be open: it is closed and reopened): menu `O` (Steam setup), answer `G` → *A numbered list of groups with counts: Platform (Cracked, Recomp, Emulators, Steam ...), Emulator (Ryujinx, DuckStation ...), Category. Pick one: only those shortcuts are listed; Enter keeps all of them, `n` at "Go ahead?" changes nothing.*
- [ ] **13c.10** 14.8.13: menu `O`, answer `S`, type part of a game's name → *Only that game's shortcut is set up.*
- [ ] **13c.13** 14.8.14, PC (Steam is closed and reopened): `python savemanager.py artwork --what steam` → *Lists your Steam user and its Game Save Manager shortcut (or "one will be added"); after `y` Steam restarts and the library shows the cover, banner, logo and icon.*
- [ ] **13c.15** 14.8.14: Steam setup (`O`), answer `P`, then `1,3` → *Only shortcuts 1 and 3 are set up. Next time answer `D`: only the shortcuts already set up are refreshed.*
- [ ] **13c.16** 14.8.15, PC (Steam is closed and reopened): `python savemanager.py artwork --what remove-others` → *Lists the other Steam profiles that got the Game Save Manager shortcut from 14.8.14 (and the `Res2 Backup` copy); after `y` they are taken out again (backups in `Backups\Steam shortcuts`). Your own profile keeps it.* %%t 13c.16%%
- [ ] **13c.17** 14.8.15, PC: `python savemanager.py artwork --what steam` → *Only your profile. The shortcut in the Steam library shows the icon (the new icon file has small sizes); restart Steam if it does not. Desktop / Start-menu shortcut: icon shows (Claude re-made them at 13:27; if Explorer still shows a blank icon, sign out and in once - Windows caches icons).* %%t 13c.17%%
- [ ] **13c.18** 14.8.15, Deck gaming mode: open Game Save Manager → *Bigger text (about 17 point); the whole menu fits. If not: Settings item 22 "Gaming mode text size" (e.g. 14).*
- [ ] **13c.19** 14.8.15, Deck gaming mode: after any action, LAST RESULT → *The same results page again (also in `_GameSaveManager\logs\Deck\Gaming-last-result.txt`). After the next UPDATE: "Updated 14.8.15 -> ..." at the top.*
- [ ] **13c.11** 14.8.13, Deck desktop mode: `python3 savemanager.py steamsetup --group Emulators` → *Only the emulator shortcuts get the Deck's launch line (each device writes its own). Undo: `steamsetup --undo`.*

### 13d. Gaming mode with folders (14.8.16, Deck in gaming mode)

Replaces the menu positions named in 13.4 - 13b.7: STATUS, DEVICES and RESTORE DRILL are in CHECKS, the preview and
"changed on both devices" in BACK UP AND RESTORE, the RomM items in ROMM, switches in SETTINGS, LAST RESULT in PROGRAM.

Each step: what to do → *what you should see*.
- [ ] **13d.3** Open GAMES, BACK UP AND RESTORE, CHECKS, ROMM, SETTINGS, PROGRAM once each → *Each opens; B goes back.* %%t 13d.3%%
- [ ] **13d.7** GAMES > ALL GAMES A-Z > a letter group > a game > WHERE IS THIS SAVE? → *This device's save, the NAS copy and who wrote it.* %%t 13d.7%%
- [ ] **13d.8** SETTINGS > change one, then change it back → *"... is now ...".* %%t 13d.8%%
### 13e. All Switch emulators in step (14.8.19)

Each step: what to do → *what you should see*.
- [x] - ❌ **13e.5** Play a Switch game through Steam in one emulator, then start it in another → *It carries on. Each replaced copy: Versions `...__PC__Unify-<emulator>`.* %%t 13e.5%%
    - user 2026-12-13: did not carry on from one emulator to the other
### 13f. Keep in step (15.0.0, PC)

Each step: what to do → *what you should see*.
- [~] 🤖 ✅ **13f.5** Start a new game in a recomp, Sync all → *It is NOT copied: NEEDS YOU asks.* %%t 13f.5%%
    - 🤖 🖥️ off screen (no picture): NEEDS YOU said: yes; both saves untouched: yes.    Zelda test                                    NEEDS YOU: these have not been in step before and are different
- [ ] **13f.6** Deck: update, SYNC ALL after you played a recomp on the PC → *The Deck's Switch emulator has that save.*

### 13g. The PC watcher (15.1.0-15.2.1, PC)

Each step: what to do → *what you should see*.
- [ ] **13g.5** Task Manager while nothing is open → *`pythonw` far below 1 % (measured 0.3 %).*
- [ ] **13g.8** `python savemanager.py pcwatch --remove` (only if you want it gone) → *No shortcut; it ends within a minute.*
- [ ] **13g.10** Click the icon > Open Game Save Manager, then > Show the program log → *The menu opens in a new window; the log opens in your editor.* %%t 13g.10%%
- [ ] **13g.11** Click the icon > Stop the watcher → *The icon goes; Status says not running. Restart Windows: it is back.* %%t 13g.11%%
- [ ] **13g.12** 15.1.3: the next Upgrade after this one → *Within a minute the watcher runs the new version (Status shows its number), without a restart.* %%t 13g.12%%
- [ ] **13g.13** T More tools > Find saves (findsaves) on the PC: take a snapshot → *About 15 seconds (it was almost 4 minutes).* %%t 13g.13%%
- [~] 🤖 ✅ **13g.15** Main menu > L, choose a recomp's own entry → *A TIP names the `Switch - ...` entry.* %%t 13g.15%%
    - 🤖 🖥️ off screen (no picture): TIP: for this game choose  Switch - 0400486024DEC000  instead: that entry is shared with your other device and checks its save too.
- [~] 🤖 ✅ **13g.16** Find "Ocarina" in the game list → *The game called `Switch - 0400486024DEC000` is found.* %%t 13g.16%%
    - 🤖 🖥️ off screen (no picture): whereis ocarina found 'Switch - 0400486024DEC000': yes.

### 13i. 15.3.0: Switch names, Quiver check, Big Picture, RomM links (PC)

Each step: what to do → *what you should see*.
- [~] 🤖 ✅ **13i.1** `A` All games (or `python savemanager.py list`) → *Switch games called by a number show their name in brackets, e.g. `Switch - 01004D300C5AE000  (Kirby and the Forgotten Land)`. Their backups did not move.* %%t 13i.1%%
    - 🤖 🖥️ off screen (no picture): 5. Switch - 01004D300C5AE000  (Kirby and the Forgotten Land)  [Emulator]  D:\Program Files - Mine\GameSaveManager\AutoTester\sandbox\saves\lichii\01004D300C5AE0
    - 🤖 🖥️ off screen (no picture): 5. Switch - 01004D300C5AE000  (Kirby and the Forgotten Land)  [Emulator]  D:\Program Files - Mine\GameSaveManager\Testing\wt-15.9.0\AutoTester\sandbox\saves\lic
- [~] 🤖 ✅ **13i.3** `python savemanager.py quiver` → *Your Quiver ports: OK, LINKED, NO PROGRAM (Fortune's Weave Recomp), NOT PLAYED. Nothing changed.* %%t 13i.3%%
    - 🤖 🖥️ off screen (no picture): MISSING Delta Port reported: yes; Games.json unchanged: yes.
- [ ] **13i.5** `Y` Sync all, then `python savemanager.py log --all --count 30` → *"RomM: linked by itself ..." for games RomM has with the same title ID / game code, and how many more could be linked by name (`romm link --all`).* %%t 13i.5%%

### 13j. 15.3.1: Big Picture without flicker, the controller, more RomM links (PC)

Each step: what to do → *what you should see*.
- [ ] **13j.1** Steam Big Picture: start the Game Save Manager shortcut, move up and down, open a folder, go back → *The screen does not flicker; the D-pad or left stick moves, A chooses, B goes back.* %%t 13j.1%%
- [ ] **13j.2** `Y` Sync all, then `python savemanager.py log --all --count 30` → *"RomM: linked by itself ..." lists many Switch games, PS2 cards (Devil May Cry, Dragon Quest VIII ...) and Twilight Princess; then "RomM auto sync ... sent" for the ones RomM did not have yet.* %%t 13j.2%%
### 13k. 15.4.0: the full menu with the controller, names for IDs, the watcher's last saves

Each step: what to do → *what you should see*.
- [~] 🤖 ✅ **13k.1** Big Picture or the Deck's gaming mode: FULL MENU, move with the controller, open More tools, then B until you are back → *Every choice is a line, nothing flashes by, B goes back one step.* %%t 13k.1%%
    - 🤖 🖥️ Key presses, no controller: 22 choices as lines, >>> in front of Sync all, nothing cut off.
- [~] 🤖 ✅ **13k.2** Gaming mode: GAMES > SEARCH BY NAME, type `bal` with the controller, DONE → *The on-screen keyboard types; Balatro is found under its number.* %%t 13k.2%%
    - 🤖 🖥️ Key presses, no controller: The letters in rows, [q] marked, '> fake_' typed. The first 
- [ ] **13k.3** Gaming mode: LATEST SAVE CHANGES, then FAVOURITES AND PINNED → *The newest saves with time and device; A opens the game.* %%t 13k.3%%
- [ ] **13k.4** Gaming mode: ROMM > LINK NEW GAMES, THEN SYNC (or More tools > RomM: link new games) → *It offers Mario Kart World, FEFW ROM for Fire Emblem Fortune's Weave and Crash Tag Team Racing; the rest is listed as not found in RomM.* %%t 13k.4%%
- [ ] **13k.5** Click the watcher's icon by the clock → *Under the first line: "Last save changes:" and three lines with time, game and device.* %%t 13k.5%%
### 13l. 15.4.1 - 15.4.3: Big Picture stays on Stop, RomM folder saves, the link question (PC)

Each step: what to do → *what you should see*. Why: the first two are faults of 15.4.0 you saw or the log showed.
- [~] 🤖 ~ **13l.1** Steam Big Picture: start the Game Save Manager shortcut twice (quit in between) and look at Steam's button while the menu is open → *It stays on Stop (until 15.4.0 it went back to Start, because Steam took the program for another app); after Quit the window closes by itself.* %%t 13l.1%%
    - 🤖 🖥️ Three starts through Steam in desktop mode: right number each time. Big Picture itself not tried.
- [ ] **13l.2** In the same menu: D-pad or left stick, A, B on the Steam Controller → *The marked line moves, A chooses, B goes back. If not: tell Claude; the Steam log shows which layout the controller got.* %%t 13l.2%%
- [~] 🤖 ✅ **13l.3** `python savemanager.py romm list` → *The Switch and PS2 folder saves are "in step", not "changed in RomM".* %%t 13l.3%%
    - 🤖 🖥️ 88 in step, 1 really changed.
- [x] **13l.4** More tools > RomM: link new games, type `1 2 3` → *"Linked 3 game(s)": the numbers are now the games to link.* %%t 13l.4%%
### 13m. 15.5.0: the furthest save, one comparison screen, faster RomM (PC)

Each step: what to do → *what you should see*.
- [~] 🤖 ✅ **13m.2** `python savemanager.py restore "Dread"`, choose a point, then Enter twice (cancel) → *"how far" under the points; both saves next to each other with `<- further` / `<- newer`; Cancelled.* %%t 13m.2%%
    - 🤖 🖥️ off screen (no picture): Shown: how far, two columns, further, newer, cancelled; missing: nothing; save unchanged: yes.
- [ ] **13m.3** Gaming mode: a game > RESTORE A VERSION, choose one → *The same two columns above YES / NO; is it easy to read on your screen?* %%t 13m.3%%
- [ ] **13m.4** `python savemanager.py furthest "Echoes"` → *All copies numbered, `<== FURTHEST` at one of them or "not sure"; is it right?* %%t 13m.4%%
### 13o. 15.7.0: the watcher sends waiting backups, safer copies

Each step: what to do → *what you should see*.
- [~] 🤖 ✅ **13o.1** `Y` Sync all → *The summary starts with one line: "In short: ...", or "nothing to do, everything is the same on both sides".* %%t 13o.1%%
    - 🤖 🖥️ off screen (no picture): First: '5 sent.' Second: 'nothing to do, everything is the same on both sides.'
- [~] 🤖 ✅ **13o.3** Nothing to do: the next time a backup could not reach the NAS (NAS off, a very big save), leave the PC on with no game open → *Within about half an hour the log has "waiting backup(s) sent to the NAS".* %%t 13o.3%%
    - 🤖 🖥️ off screen (no picture): New save on the NAS before: no, after: yes. LAST 22-12 01:42 1 backup(s) are only on this PC, sending: Alpha / 22-12 01:42 1 waiting backup(s) sent to the NAS /
    - 🤖 🖥️ off screen (no picture): New save on the NAS before: no, after: yes. LAST 23-12 02:10 1 backup(s) are only on this PC, sending: Alpha / 23-12 02:10 1 waiting backup(s) sent to the NAS /

### 13y. 15.9.10: the watcher checks a few backups a day

Each step: what to do → *what you should see*.
- [ ] **13y.2** A day later, with the watcher running: `python savemanager.py health` → *A line "... backup(s) on the NAS were read and compared in the last 30 days", with a higher number.* %%t 13y.2%%

### 13x. 15.9.6: edit a game from the menu

Each step: what to do → *what you should see*.
- [ ] **13x.1** Main menu, choose a game, 15 → *Six lines: save folder, files, left out, conflict, versions, program names; Enter goes back and changes nothing.* %%t 13x.1%%
- [ ] **13x.2** There 6, type a program name, then `n`; the same again with `y` → *Old and new next to each other; after `n` "Nothing was changed", after `y` "Written", and the line shows the new name.* %%t 13x.2%%
- [ ] **13x.3** Gaming mode, a game, EDIT, press B at each question → *Nothing is changed.* %%t 13x.3%%

### 13z. 15.9.14: restore a game that is linked in two programs

Each step: what to do → *what you should see*. Take a linked game (an emulator and its recomp) that you do not mind; both closed.
- [ ] **13z.1** Game menu, Restore, an older version, YES; then open the game in the OTHER program → *The older save is there too. Your save from before comes back with Undo (game menu 9), what the other program had is in `Backups\Keep in step`.* %%t 13z.1%%

### 13za. 15.9.15: Restore of a whole emulator

- [ ] **13za.1** Menu, Restore, the entry of all DuckStation (or PCSX2) cards, choose the newest backup, then type anything but YES → *It shows what would change and no longer says "That copy is not whole". "Cancelled." and nothing is changed.* %%t 13za.1%%

### 13zb. 15.9.17: doctor --fix

- [ ] **13zb.1** `python savemanager.py doctor --fix`, Enter at each question → *After the health check: one question for each thing it can put right, with the names; after Enter everywhere nothing is changed.* %%t 13zb.1%%
- [ ] **13zb.2** The same, `y` at one of them → *The screen of that command, as you know it; at the end it says how many were put right.* %%t 13zb.2%%

### 13zc. 15.9.19: the save you keep is sent at once

- [ ] **13zc.1** When a game waits in NEEDS YOU: Sync all without gaming mode, "Keep this device's save" → *"this device's save is kept and sent; the one that was on the NAS is in Versions"; the game no longer waits.* %%t 13zc.1%%

### 13zd. 15.9.20: colour in Status

- [ ] **13zd.1** `python savemanager.py status` in a normal window → *What needs attention is yellow or red, the rest has no colour; no odd characters like `[33m`.* %%t 13zd.1%%

### 13ze. 15.9.21: a word in More tools

- [ ] **13ze.1** Main menu T, type `romm`, then Enter → *Only the RomM lines, with their own numbers; Enter brings the whole list back. Nothing was started.* %%t 13ze.1%%

### 13zf. 15.9.23: an entry that gets another save folder

- [ ] **13zf.1** Only when you move a game anyway: move it, change its save folder in Edit, then Sync all → *When the save went along, nothing is asked. When the NAS got a newer save meanwhile, the game is in NEEDS YOU with both saves.* %%t 13zf.1%%

### 13zh. 15.9.26: ? in the game menu, the list where you were

- [ ] **13zh.1** Main menu A, `n` twice, choose a game, `?` in its menu → *One text for each line, on one screen.* Then back, and A again → *The list opens on that page.* %%t 13zh.1%%

### 13zi. 15.9.27: the Deck from 15.6.0 to the newest version

- [ ] **13zi.1** Deck: Upgrade (menu U), start again, More tools > status, then Sync all → *No error; what waited is sent, newer saves are fetched, and only games that both devices changed ask you.* %%t 13zi.1%%
- [ ] **13zi.2** PC, with a game that has a newer save on the NAS: leave its emulator open with that game loaded, Sync all → *Either the save is fetched, or "... is open in another program" and nothing is changed.* %%t 13zi.2%%

### 13zj. 15.9.28: your notes in Games.json

- [ ] **13zj.1** Only if you like notes there: put a line `# my note` above a game in Games.json, then change something of any game in the menu (E, or a favourite in Settings) → *No question about notes; the line still stands above that game.* %%t 13zj.1%%

### 13zk. 15.9.29: marks in the game list

- [ ] **13zk.1** Play a game without the launch option and without the watcher, save, close it; main menu A → *[NOT BACKED UP] behind its name; after a backup (game menu 1) the mark is gone. The list opens as fast as before.* %%t 13zk.1%%
- [ ] **13zk.2** Gaming mode, GAMES > ALL GAMES A-Z → *The same marks; no line is wider than the screen.* %%t 13zk.2%%

### 13zl. 15.9.30: put a game away

- [ ] **13zl.1** Open a game you are done with, 16 → *It says that it is put away. Main menu A does not show it, H does, with [PUT AWAY]; Sync all does not name it.* Then H, that game, 16 → *It is back.* %%t 13zl.1%%

### 13zm. 15.9.31: what is new in each version

- [ ] **13zm.1** Open a game with several versions (a Zelda, if you can), 11 → *Under each version a line: which files changed, and for a Zelda which slot, with what it held before. The list is there within a few seconds.* %%t 13zm.1%%

### 13zn. 15.9.32: a save that is laid out differently

- [ ] **13zn.1** Deck, after the Upgrade: Sync all → *Zelda Echoes of Wisdom is sent, without "Is a directory", and is not in the list "Not sent now".* %%t 13zn.1%%
- [ ] **13zn.2** A game with a pinned version (game menu 10): Restore that version (menu E) → *The save is back, and the save folder holds no PINNED.txt.* %%t 13zn.2%%

### 13zs. 16.0: both devices look after themselves

First: Upgrade on the PC AND on the Deck (menu U) on the same day, then Sync all on both.

- [ ] **13zs.1** PC and Deck: Play a game on the PC without anything open on the Deck, save, close it. Deck in gaming mode, awake, nothing open: wait two minutes, then start the same game → *It goes on where you left off on the PC.* %%t 13zs.1%%
- [ ] **13zs.2** PC: More tools > What happened; then right click the icon by the clock > What happened → *The game from the step before is in the list, with the time and "on the NAS".* %%t 13zs.2%%
- [ ] **13zs.3** PC: With a small game: Deck in aeroplane mode, play and save there; play and save the same game on the PC; Wi-Fi of the Deck on again and wait. Then right click the icon > Choose → *Both saves stand side by side. After your choice both devices have that save.* %%t 13zs.3%%
- [ ] **13zs.4** PC: In a game whose save you can spare: start a NEW game over it (or in a game with one slot), save, close it → *NEEDS YOU says that it holds much less than before. Nothing is sent until you choose; the bigger save is one of the answers.* %%t 13zs.4%%
- [ ] **13zs.5** PC: Ocarina of Time: play the recomp, save, close it, wait a few minutes; More tools > Linked games → *Recomp and emulator are "in step"; after the next look also on the Deck.* %%t 13zs.5%%
- [ ] **13zs.6** PC: Main menu N, then 5 → *The folders shown are right. Enter changes nothing; a number adds that one; N in the list = never ask again.* %%t 13zs.6%%
- [ ] **13zs.7** PC and Deck: Gaming mode, a game, RESTORE A VERSION (PC: game menu 11) → *Each version with date, device and how far. Put one back, answer NO for the other devices, then Undo.* %%t 13zs.7%%
- [ ] **13zs.8** PC: Start a game, then menu E for that same game → *It is refused with the name of the program. Closed: it works.* %%t 13zs.8%%
- [ ] **13zs.9** PC and Deck: Main menu V, then K; T; G, then R. Deck: MORE → *You find what you use, and nothing is missing.* %%t 13zs.9%%
- [ ] **13zs.11** Deck: Open the panel over a running game: Back up now, then Sync all → *Back up now says what it saved. Sync all only sends; nothing on the Deck is replaced.* %%t 13zs.11%%
- [ ] **13zs.12** Deck: Panel or Settings: "Update this Deck by itself" → *Off until you switch it on. At the next version the Deck installs it after the time you chose, while nothing is open.* %%t 13zs.12%%
- [ ] **13zs.13** PC: Do nothing for a few days with the watcher on; then More tools > What happened → *A line that says how many backups were tried out and were right.* %%t 13zs.13%%

### 13zt. 16.1: the panel on the PC, and what the test of 16.0 found

- [~] ~ **13zt.1** PC: Left click on the icon by the clock → *The panel is there within about two seconds, by the clock, and is sharp. Right click: the old menu.* %%t 13zt.1%%
    - opening it and going to a new page feels slow
- [ ] **13zt.2** PC and Deck: Look at the panel of the PC and of the Deck at the same moment → *The same lines, but for the Deck's own switches.* %%t 13zt.2%%
- [ ] **13zt.3** PC: Two different saves (13zs.3): compare and choose in the window → *Both devices have that save.* %%t 13zt.3%%
- [ ] **13zt.4** PC: Back up now and Sync all, also with a game open → *With a game open it only sends.* %%t 13zt.4%%
- [ ] **13zt.5** PC: Close the window during Sync all; then What happened → *It was finished all the same.* %%t 13zt.5%%
- [ ] **13zt.6** PC: Everything once with the keyboard only: arrows, Enter, Esc → *Nothing needs the mouse.* %%t 13zt.6%%
- [x] **13zt.7** Deck: Install 16.1, close with B, start it again, close it again. (The first closing still runs the old version.) → *From the second closing on "Closing Game Save Manager ...", then the library, without "Abort game".* %%t 13zt.7%%
    - Installed 16.1, closed three times: still a blank screen until Abort game
- [ ] **13zt.8** PC: When something went wrong: main menu, X → *Each problem has a number that puts it right.* %%t 13zt.8%%

### 13zu. 16.2: what the test of 16.1 found

- [ ] **13zu.3** PC and Deck: Panel: Sync all → *A bar with a percent and "... of ..."; at the end what was done.* %%t 13zu.3%%
- [ ] **13zu.5** Deck: Close a game with a new save and wait → *Two short messages: it is being saved, then: on the NAS, the Deck can sleep.* %%t 13zu.5%%
- [~] ~ **13zu.6** Deck: Panel: Sync all, then sleep → *When it is finished the Deck goes to sleep by itself.* %%t 13zu.6%%
    - It slept; later the Deck went back to sleep by itself several times when it was woken, until it was plugged in
### 13zze. 16.12: large saves as quick as small ones

- [ ] **13zze.1** PC: Sync all once. Later, when the panel names a game with two different saves, open it → *The page is there in about five seconds, whatever the game; the same lines as before.* %%t 13zze.1%%
- [ ] **13zze.2** PC: Play and save a game in RPCS3, PCSX2 or Azahar, close it, wait for the backup, then Sync all → *Everything as before, and nothing slower.* %%t 13zze.2%%

### 13zzd. 16.11: two different PS2 saves, and Sync all

- [~] 🤖 ✅ **13zzd.1** PC: Panel, zEmu_PS2 - PCSX2: two different saves → *The page opens in about ten seconds and shows, for Dark Cloud, when each save was made and on which card.* %%t 13zzd.1%%
    - 🤖 🖥️ off screen (no picture): The page with both buttons was there after 5.3 s (at most 20).
- [~] 🤖 ✅ **13zzd.2** PC: Choose one of the two there, then open Dark Cloud in PCSX2 → *The save you chose is there, and the line is gone from the panel.* %%t 13zzd.2%%
    - 🤖 🖥️ off screen (no picture): The cards held ['played on the PC', 'played on the PC'], now ['played on the Deck', 'played on the Deck']. The line is gone from the panel.
- [~] 🤖 ✅ **13zzd.3** PC: Panel, Sync all → *Clearly quicker than the 4 min 48 s of 2 January, 15:08.* %%t 13zzd.3%%
    - 🤖 🖥️ off screen (no picture): Done after 3.6 s (at most 60); the save is on the NAS: yes. 

### 13zzc. 16.10: less waiting

- [~] 🤖 ✅ **13zzc.1** PC: Click the icon by the clock, then Linked games, Back, What happened → *Each page is there at once; " ..." behind the title goes away after about a second.* %%t 13zzc.1%%
- [~] 🤖 ✅ **13zzc.2** PC: Play and save a PS2 game, close PCSX2, wait for the backups, then Sync all → *Clearly quicker than the four to five minutes of 2 January.* %%t 13zzc.2%%
- [~] 🤖 ✅ **13zzc.3** PC: Close PCSX2 after saving, then play, save and close Azahar right after it. Start Majora ReMasked a minute later → *It goes on with the save of Azahar.* %%t 13zzc.3%%

### 13zzb. 16.9: one way to send a backup (nothing may look different)

- [x] **13zzb.1** PC: Play and save a game on the PC, close it, wait a minute, then open Restore for that game → *The save of just now is there on the NAS, and the one from before is in the list.* %%t 13zzb.1%%

### 13zza. 16.8: one answer to "which save is newer" (nothing may look different)

- [ ] **13zza.1** PC: Play and save a game on the Deck, close it, wait a minute, then start the same game on the PC from Steam → *It goes on where the Deck stopped, without a question.* %%t 13zza.1%%
- [x] **13zza.2** PC: Sync all → *It ends as always; no game asks for a choice that you did not expect.* %%t 13zza.2%%
- [ ] **13zza.3** Deck: Install 16.9, then play and save a game on the PC, close it, and start it on the Deck in gaming mode → *It goes on where the PC stopped.* %%t 13zza.3%%

### 13zz. 16.7: PS2 cards in step, PS3 to Wii U game by game, the Deck's emulators

- [x] **13zz.1** PC: Save once in a PS2 game, close PCSX2, wait a minute, then put `Mcd001.ps2` in slot 1 and open that game → *The same save is on both cards, and the other games are still there.* %%t 13zz.1%%
- [ ] **13zz.2** PC: Play and save one PS3 game, close RPCS3, wait a minute → *Only that game has a new backup, with its real name in brackets.* %%t 13zz.2%%
- [ ] **13zz.3** Deck: Install 16.7, then ADD A GAME, New games found on this device → *Azahar, RPCS3, PPSSPP, Dolphin, Cemu and Lichii are found; Halo MCC is not.* %%t 13zz.3%%
- [ ] **13zz.4** Deck: Add Azahar, then look at Majora's Mask 3D in NEEDS YOU → *Both saves are shown with their dates (the program cannot read how far this game is, TODO 378), and nothing is replaced before you choose.* %%t 13zz.4%%
- [ ] **13zz.5** Deck: Sync all, then look at RomM in the panel → *The games that the PC had linked are linked; only Sonic Frontiers is named.* %%t 13zz.5%%

### 13zy. 16.6: a backup for each game

- [ ] **13zy.1** PC: Play and save one RetroArch game, close RetroArch, wait a minute → *Only that game has a new backup, called "RetroArch - <the game>".* %%t 13zy.1%%
- [ ] **13zy.2** Deck: Install 16.6, then ADD A GAME, New games found on this device → *RetroArch (srm, sav, other files), the 3DS games and, when it is there, the PS2 folder card are in the list. Add them; where both devices have another save, you choose.* %%t 13zy.2%%
- [ ] **13zy.3** Both: Play a RetroArch game on the PC and another one on the Deck, then Sync all on both → *Both games go on everywhere, without a question.* %%t 13zy.3%%
- [ ] **13zy.4** PC: Say yes to the link of Majora's Mask (N64) under Linked games, save once in the recomp, open the game in RetroArch → *RetroArch goes on with that save.* %%t 13zy.4%%

### 13zx. 16.5: links for more systems, and EmuDeck on the Deck

- [ ] **13zx.1** PC: Click the icon by the clock, then Linked games → *One line for each game that is in step, with its programs; a click shows its copies.* %%t 13zx.1%%
- [ ] **13zx.2** Deck: Save once in a 3DS game in Azahar, then ADD A GAME, New games found on this device → *The emulators of EmuDeck that were missing are in the list, with a folder in Emulation.* %%t 13zx.2%%
- [ ] **13zx.3** Deck: Add Azahar there, then choose the save you want in NEEDS YOU → *Azahar on the Deck goes on with that save; the other one is kept in Versions.* %%t 13zx.3%%

### 13zw. 16.4: links for 3DS games, and the search for new games

- [x] **13zw.1** PC: Play and save in Majora ReMasked, close it, wait a minute, open the same game in Azahar → *Azahar goes on with that save.* %%t 13zw.1%%
- [ ] **13zw.2** PC: Main menu N, then 5 → *It shows what it looks at, and the list is there in well under half a minute.* %%t 13zw.2%%
- [ ] **13zw.3** PC: The same list → *No game that Steam Cloud keeps is in it; it says how many were left out.* %%t 13zw.3%%

### 13zv. 16.3: while you play

- [ ] **13zv.2** PC: Play a game, then Sync all in the panel → *It is finished in well under a minute and says that the game is open.* %%t 13zv.2%%
- [ ] **13zv.3** PC: Play longer than 15 minutes, saving now and then; then More tools > Versions of one game → *There are versions from while you played.* %%t 13zv.3%%
- [ ] **13zv.4** PC: After a few days: Versions of one game, of a game that you play every day → *The newest ones, and one of each earlier day.* %%t 13zv.4%%
- [ ] **13zv.5** Deck: At the next version: Install version ... now, with a game open → *It is installed, the game goes on, and the panel shows the new version.* %%t 13zv.5%%

### 13zr. 15.9.36: the Deck fetches by itself

- [ ] **13zr.1** Both on 15.9.36. Play a game on the PC, close it, wait a minute. Wake the Deck, wait about two minutes in gaming mode without opening anything, then start the same game WITHOUT the launch option → *It goes on where you left off on the PC.* %%t 13zr.1%%
- [ ] **13zr.2** Deck, NEEDS YOU when a Switch game waits there → *The game's name, not its code.* %%t 13zr.2%%

### 13zq. 15.9.35: after the first Deck test

- [ ] **13zq.1** Deck on 15.9.35, watcher on: play Parasite Eve in DuckStation, save on the memory card, close it, wait a minute, do not open the manager → *The PC shows the new card after its next look (or Sync all).* %%t 13zq.1%%
- [ ] **13zq.2** PC, an ordinary day with the watcher on → *No window opens and closes by itself any more.* %%t 13zq.2%%
- [ ] **13zq.3** Deck, start Three Houses from Steam (launch option with "zEmu_Switch - Ryujinx") → *The game starts, at most about 20 seconds later than before, and is backed up when it closes.* %%t 13zq.3%%

### 13zp. 15.9.34: the safer Upgrade

- [x] **13zp.1** Deck: Upgrade (menu U) to 15.9.34, and the next one after it → *The next Upgrade ends with "Restart the program to use the new version", the program starts, and the main menu shows the new number.* %%t 13zp.1%%
    - Installed and started with 16.0; the screen stayed blank after closing until Abort game

### 13zo. 15.9.33: the other device's problems, a shorter list of names

- [ ] **13zo.1** Both devices on 15.9.33. Deck: play something without Wi-Fi, then start the program on the Deck once with Wi-Fi but do not Sync. PC: start the program → *Under the title a line "Deck: ... its last backup is only on that device, since ...". After Sync all on the Deck and a new start on the PC it is gone.* %%t 13zo.1%%
- [ ] **13zo.2** PC, a click on the watcher's icon by the clock (it looks every half hour) → *"Problems on another device:" with the same line, only when there is one.* %%t 13zo.2%%
- [ ] **13zo.3** PC, `python savemanager.py pcwatch --names`, Enter at the proposals, then the numbers of `Witchlight Notes` and `Dragon Age 1 Mods`, y → *The list is whole and numbered; the next time these two are not in it.* %%t 13zo.3%%

### 13w. 15.9.4: slots on the comparison screen, the question after "Furthest save"

Each step: what to do → *what you should see*. Take a game you do not mind.
- [ ] **13w.1** `python savemanager.py furthest <a Zelda or Dread game with two slots in use>`, choose another copy, answer `n` at "Use that copy?" → *Each slot that differs has a line of its own; "Further" is said only when no slot is further in the other copy. Nothing is changed.* %%t 13w.1%%
- [ ] **13w.2** The same, answer `y`, then Enter at the question about your other devices → *The copy is put in place, stays on this device and waits in NEEDS YOU. Game menu 9 (undo) brings your save back.* %%t 13w.2%%

### 13v. 15.9.3: gaming mode asks after a restore

Each step: what to do → *what you should see*. Take a game you do not mind.
- [ ] **13v.1** Gaming mode: GAMES, the game, RESTORE A VERSION, an older version, YES; at the question press B → *"Use the save you restored on your other devices too?" stands on NO; afterwards it says that the save stays on this device and waits in NEEDS YOU.* %%t 13v.1%%
- [ ] **13v.2** The same game: UNDO THE LAST RESTORE, YES → *Your save from before is back. When that is the save on the NAS there is no question and nothing waits.* %%t 13v.2%%

### 13u. 15.9.1: launch ends with the game, names for the watcher, the main menu

Each step: what to do → *what you should see*.
- [ ] **13u.1** PC: Settings (G), last line: "launch ends with the game, the watcher backs up" on. Start a game through its launch option from Steam, save, close it → *Steam shows Play again within about 15 seconds; the log has "Handing the backup over" and a minute later the game is backed up (Details, 4).* %%t 13u.1%%
- [ ] **13u.2** The same with Steam's own Stop / Exit game → *Steam lets go at once, and the game is backed up all the same.* %%t 13u.2%%
- [ ] **13u.3** PC: `python savemanager.py pcwatch --names` → *For each game without a program name a proposal; its number = yes, Enter = leave it. A game you gave a name is backed up when it closes, also without the launch option.* %%t 13u.3%%
- [ ] **13u.4** Main menu → *One line under the title: "Everything OK", or what needs you.* %%t 13u.4%%
- [ ] **13u.5** A save in NEEDS YOU → *It says which device saved when, and the last save they had in common.* %%t 13u.5%%

### 13t. 15.9.0: moved games, the furthest save, the health check

Each step: what to do → *what you should see*.
- [ ] **13t.1** PC: `python savemanager.py moved` (it only looks) → *Games whose save folder is gone, each with its new place and "x of y files"; or that every folder is still there. Nothing is changed.* %%t 13t.1%%
- [~] 🤖 ✅ **13t.2** PC, only if 13t.1 found something: `python savemanager.py moved --fix`, type the number of the right place for one game (Enter leaves a game as it is), then back that game up → *Games.json has the new folder; the backup says backed up or no changes, no conflict.* %%t 13t.2%%
    - 🤖 🖥️ off screen (no picture): Found: yes; looking changed nothing: yes; Games.json now: ng/wt-docs/AutoTester/sandbox/saves/Beta; backup: SUMMARY: missing=1.          1 of 1 files, newest 19
    - 🤖 🖥️ off screen (no picture): Found: yes; looking changed nothing: yes; Games.json now: utoTester/sandbox/saves/Beta (new place); backup: SUMMARY: backed_up=1. 
- [~] 🤖 ✅ **13t.3** Nothing to set since 15.9.2 (Furthest is the default). When a Zelda, Dread or Scarlet save differs on both devices: Sync all → *One line which save was used and why ("Play time 21:10 h against 18:02 h"), or the question with the reason why it could not decide.* %%t 13t.3%%
    - 🤖 🖥️ off screen (no picture): [5/7] Zelda Slots: The save from Deck is further and is used: Play time 21:00 h against 18:00 h, Hearts 9 against 7. The other one is kept in Versions. The save
    - 🤖 🖥️ off screen (no picture): [6/8] Zelda Slots: The save from Deck is further and is used: Play time 21:00 h against 18:00 h, Hearts 9 against 7. The other one is kept in Versions. The save
- [~] 🤖 ❌ **13t.4** PC: `python savemanager.py health` → *No game under "not on the NAS yet" that has its newest save there; new parts "Steam Cloud" and "Memory cards"; it is ready clearly sooner than the 50 seconds of before.* %%t 13t.4%%
    - 🤖 🖥️ off screen (no picture): Backup made without the NAS: [WARN] 1 game(s) saved locally are not on the NAS yet Alpha (menu Y or the next launch sends them). After a newer backup on the NAS
    - 🤖 🖥️ off screen (no picture): The step itself failed: FileNotFoundError: [WinError 2] The system cannot find the file specified: 'D:\\Program Files - Mine\\GameSaveManager\\AutoTester\\sandb

### 13s. 15.9.0: cut-off uploads, NEEDS YOU and the question after a restore

Each step: what to do → *what you should see*.
- [~] 🤖 ✅ **13s.1** PC: Restore an older version of a game you do not mind, type YES, answer `n` → *One question "on your other devices too?"; the game is then in NEEDS YOU and is not sent.* %%t 13s.1%%
    - 🤖 🖥️ off screen (no picture): Question asked: yes. After Sync all: here 'alpha level 1797972234-2', on the NAS 'alpha shared 1797972235'. The NAS holds another save of this game. Your other 
    - 🤖 🖥️ off screen (no picture): Question asked: yes. After Sync all: here 'made without the NAS 1797991842', on the NAS 'alpha shared 1797991844'. The NAS holds another save of this game. Your
    - 🤖 🖥️ off screen (no picture): Question asked: yes. After Sync all: here 'alpha level 1798859395-2', on the NAS 'alpha shared 1798859396'. The NAS holds another save of this game. Your other 
- [ ] **13s.2** The same game in NEEDS YOU: keep this device's save, then Sync all → *It is sent; the save that was on the NAS is in Versions.* %%t 13s.2%%
- [ ] **13s.3** Gaming mode, FULL MENU, Restore: at that question press B → *YES and NO as lines, it stands on NO; B sends nothing.* %%t 13s.3%%

### 13r. The Deck watcher (after the version that brings it is installed on the Deck; 13q first)

It backs up games started without the launch option when they close. Before a game it fetches nothing: for the newest save of the PC first,
the launch option is still needed, or Sync all before you play. Tested only with made-up program lists on the PC, never on a real Deck.

Each step: what to do → *what you should see*.
- [ ] **13r.2** Deck: `python savemanager.py pcwatch --status` → *Under it the games that cannot be watched because Games.json has no program name for them. Tell Claude which of them you want watched.* %%t 13r.2%%
- [x] **13r.4** Deck: a game with the launch option, closed from the game's own menu → *Backed up by the launch option; the watcher's line says "started through the program, nothing to do".* %%t 13r.4%%
- [ ] **13r.5** Deck: the same game, now Steam button > Exit game → *One line `WATCHED`, and no `PCWATCH ... backed up` for that game.* %%t 13r.5%%
- [ ] **13r.6** Restart the Deck, then `pcwatch --status`; the same after a night asleep → *"running".* %%t 13r.6%%
- [ ] **13r.8** Only if you want it gone: `python savemanager.py pcwatch --remove` → *"Done"; `--status` says "Starts with the Deck: no" and "not running".* %%t 13r.8%%
- [ ] **13r.9** PC, with the watcher running: start a game through its launch option, save, then end it from Steam (Stop) → *The game is backed up. When Steam ended `launch` as well, the log says "'launch' was ended together with the game" (once); otherwise `launch` did it.* %%t 13r.9%%

### 13q. 15.8.1: the save you chose stays, and RomM saves are whole

Each step: what to do → *what you should see*.
- [ ] **13q.1** PC, after the three Switch saves are repaired: `python savemanager.py health` → *Under "Checking for damaged saves" no line says "is not a save but a zip of it".* %%t 13q.1%%
- [ ] **13q.2** PC: start Mario Kart 8 Deluxe, Mario Tennis Aces and Super Mario 3D World once → *Each shows your own progress.* %%t 13q.2%%
- [ ] **13q.3** Deck, after Upgrade: RomM sync twice → *The second time says that everything is in step (no "fetched from RomM" for the same games again).* %%t 13q.3%%
- [ ] **13q.4** The next time NEEDS YOU asks: take the other device's save, then `Y` Sync all → *Sync all does not send that game, and the other device still has the save you chose.* %%t 13q.4%%

### 13p. 15.8.0: the Deck sends waiting backups by itself

Each step: what to do → *what you should see*.
- [x] **13p.2** Deck: play and save with the NAS or Wi-Fi off, close the game, switch it on again, wait 15 to 20 minutes (or let the Deck sleep and wake it) → *`sendwaiting --status`: "Nothing waits"; the log has "SENDER ... sent to the NAS".* %%t 13p.2%%

### 13n. 15.6.0: memory cards, Ocarina of Time (PC)

Each step: what to do → *what you should see*.
- [ ] **13n.2** `python savemanager.py furthest "Parasite Eve (USA) (Disc 1)"` → *This device 1:36 (DAY2); older versions 2:04:55 (DAY2 Museum). Choose one only if you want the older one back; yours is kept first.* %%t 13n.2%%
- [ ] **13n.3** `python savemanager.py furthest "Ocarina" --look` → *Play time (13:42 h on 2026-12-16) and 7 hearts; the same as in the game?* %%t 13n.3%%

### 13h. Small things of 15.2.0 (after the install)

Each step: what to do → *what you should see*.
- [~] 🤖 ✅ **13h.2** `python savemanager.py doctor` on the PC → *The health check; "Program files: all there", "RomM answers (N linked games)".* %%t 13h.2%%
- [~] 🤖 ✅ **13h.4** `python savemanager.py status --json` → *One block of JSON with version, NAS, waiting uploads and `problems`; nothing else printed.* %%t 13h.4%%
- [~] 🤖 ✅ **13h.5** Desktop main menu, type `?` → *One line for each letter on the screen. Is any of them unclear?* %%t 13h.5%%
- [~] 🤖 ✅ **13h.6** Start the PC's menu while the Deck still runs an older version (two releases behind) → *A line: "Deck still runs ..., N versions behind".* %%t 13h.6%%
- [~] 🤖 ✅ **13h.7** While NEEDS YOU lists a game: desktop menu > A All games → *That game has `[NEEDS YOU]` after its name.*
- [~] 🤖 ✅ **13h.11** Desktop main menu: R (Recent backups), Enter, then Z → *Z shows "Again (R)" and does R once more.*
- [~] 🤖 ✅ **13h.12** While a local backup waits for the NAS: T More tools > Status → *"Send the 1 waiting backup(s) to the NAS now?" - y sends it.*
- [~] 🤖 ✅ **13h.13** `python savemanager.py health` with your own Steam account logged in → *"Steam is logged in with the account your save paths use".*
- [~] 🤖 ✅ **13h.14** `python savemanager.py doctor` in a normal window → *OK green, WARN yellow, FAIL red; no odd characters like `[32m`.* %%t 13h.14%%
- [~] 🤖 ✅ **13h.1** Deck, only if a shortcut there uses `launchgroup`: save, then Steam button > Exit game → *Within a minute the log has `WATCHED  Group - <name>: backed_up=1`.* %%t 13h.1%%

## 14. Holiday mode (low priority)

Each step: what to do → *what you should see*.
- [ ] **14.1** `G` Settings > Holiday mode on, then Status → *"HOLIDAY MODE is on" and, at home, "The NAS answers: ... switch Holiday mode off". Switch it off again.*

## 15. Grouped backup folders and one program folder on the NAS

The program folders were moved into `_GameSaveManager\` at 14:36 on 2026-12-09 by the user (`layout --apply` on the Deck), so
15.5-15.7 are done; 15.7 is still worth a look. Done on 2026-12-09 by Claude (the Deck had reported 14.8.4): `layout --apply` moved 71 folders on the NAS and 71 in the
PC's local folder into `Emu\Switch` (24), `Emu\DuckStation` (15), `Emu\Dolphin GC USA` (13), `Emu\Dolphin GC EUR` (1),
`Emu\Whole emulators` (18). Renames only; nothing copied or deleted. New PS2 games will go into `Emu\PS2`.

Each step: what to do → *what you should see*.
- [ ] **15.2** PC: Status, Sync all preview, a backup of a Switch game → *Everything is found; no new `Switch - ...` folder appears in the root.*
- [ ] **15.3** Deck (desktop mode, after 13.1): `python3 savemanager.py layout --apply` → *Groups the Deck's own local folder ("N folder(s) moved"); the NAS part says 0 to move.*
- [ ] **15.4** Deck: back up a Switch or DuckStation game → *It goes into `Emu\...` on the NAS, not the root.*
- [ ] **15.5** One program folder (after the Deck runs 14.8.6 and has started its menu once): PC `python savemanager.py layout` → *"NAS program folders: 3 would move into _GameSaveManager/ (... settings, shared, updates)".*
- [ ] **15.6** PC: `python savemanager.py layout --apply` → *Before the Deck is on 14.8.6: "not moved yet: Deck (14.8.5) must run 14.8.6". After: three lines "NAS: _GameSaveManager settings -> _GameSaveManager/settings" and so on.*
- [ ] **15.7** PC and Deck: Status; `U` on the Deck → *"Shared settings: on", "Deck runs 14.8.6"; Upgrade still finds the packages (now in `_GameSaveManager\updates`).*
- [ ] **15.8** To go back: `layout --undo` on each device → *Game folders return to the root; the program folders get their old names.*

## 16. Smaller tools

Each step: what to do → *what you should see*.
- [~] 🤖 ✅ **16.1** `python savemanager.py space` → *The games that take the most room, current and versions apart, free space.* %%t 16.1%%
    - 🤖 🖥️ off screen (no picture):       1.3 KB     1.2 KB      185 B     5  Alpha |       1.2 KB     1.2 KB       27 B     2  Fake Game |   Fewer versions: VersionCount / VersionThinAfterDays (p
    - 🤖 🖥️ off screen (no picture):       1.4 KB     1.2 KB      148 B     4  Alpha |       1.3 KB     1.2 KB       27 B     2  Fake Game |   Fewer versions: VersionCount / VersionThinAfterDays (p
- [~] 🤖 ✅ **16.3** `python savemanager.py playtime "<game>"` → *Total, per device, last 10 sessions.* %%t 16.3%%
    - 🤖 🖥️ off screen (no picture): Total with per-device line: yes; sessions listed: 1. Fake Game:  1 min  (PC 1 min)   last 2026-12-22 01:41   Playing |        2026-12-22 01:40  PC       1 min
    - 🤖 🖥️ off screen (no picture): Total with per-device line: yes; sessions listed: 1. Fake Game:  1 min  (PC 1 min)   last 2026-12-23 02:09   Playing |        2026-12-23 02:08  PC       1 min
- [ ] **16.4** `T` menu: check every item still opens (Backup all, Restore, List, Recent, Status, Share settings now, ...) → *No error; numbers 1 to 14 are what they were.*
- [ ] **16.6** 14.8.7: Status → *New lines: "NAS answer time: N ms"; "Games that share a save folder" lists **Call of Duty Modern Warfare 4** with **... (2026)** (same SteamCloud folder) and **Pokopia** inside **Pokemon Pokopia Recomp** (Claude's read-only check found these two); no "never backed up" list (none found). Decide whether each pair is meant to be.*
- [~] 🤖 ✅ **16.7** 14.8.7: `python savemanager.py folders` → *NAS and local: folders no game uses (BloonsTD6, Blue Prince, Braid, PEAK, Sifu, old zEmu_ copies) and games with an empty Current (the section 3b list). Your own `!` folders are not listed. Nothing is deleted.* %%t 16.7%%
    - 🤖 🖥️ off screen (no picture): A folder no game uses is listed and kept: yes.
- [~] 🤖 ✅ **16.8** 14.8.7: `python savemanager.py log`, then `log --all --count 10` → *The last problem lines of this month's log; then the last 10 lines of any kind.* %%t 16.8%%
    - 🤖 🖥️ off screen (no picture): log: exit 0; log --all --count 10: 10 log line(s) shown.
- [ ] **16.9** 14.8.7: `python savemanager.py romm unlink --gone`, answer `n` → *Lists the GONE HERE cards (MGS / Parasite Eve, section 12) and changes nothing on `n`. Answer `y` only if you merged those cards on purpose: links go, RomM keeps the saves.*
- [ ] **16.10** 14.8.7: with Settings item 21 on, after Sync all: Status → *"RomM automatic sync (on): last ran `<time>` (after Sync all): ...".*
- [ ] **16.11** 14.8.7: look in `V:\Games\Saves\_GameSaveManager` → *`settings`, `shared`, `updates` and a stray `_GameSaveManager settings` (only two `version.json`, from the 14.8.6 bug): delete the stray folder by hand. After the next start of each device, `settings\<device>\version.json` has a new time.*
- [~] 🤖 ✅ **16.14** 14.8.8: `python savemanager.py search pokopia` (and a Switch title ID) → *The games, title-list entries, RomM links and backup folders that hold the words.* %%t 16.14%%
    - 🤖 🖥️ off screen (no picture):   NAS backup folder: Alpha |   Local backup folder: Alpha |   3 found for 'alpha'.
- [~] 🤖 ✅ **16.15** 14.8.8: `python savemanager.py pinned`, then `idle` → *Your pinned versions with labels; games with no backup for a year (none on 2026-12-10).* %%t 16.15%%
    - 🤖 🖥️ off screen (no picture): pinned: No pinned versions. Pin one from the game menu (Versions) to keep it for good. / idle: Games with no backup for more than 365 day(s): 0
- [ ] **16.16** 14.8.8: `python savemanager.py testrules "<a game with screenshots or logs>"` → *A list of files that look like logs / screenshots and an Exclude line to try. Nothing changes.*
- [~] 🤖 ✅ **16.17** 14.8.8: `python savemanager.py space --versions` and `playtime --days 7` → *The biggest single versions; play time of the last week only.* %%t 16.17%%
    - 🤖 🖥️ off screen (no picture): space --versions:   Fewer versions: VersionCount / VersionThinAfterDays (per game or in Settings). / playtime --days 7:        1 min  Fake Game  (PC 1 min)
- [ ] **16.18** 14.8.8: `python savemanager.py upgrade --check Backups\Packages\GameSaveManager-v14.8.8.zip` → *"Changes: none" and "Check only (--check): nothing was installed."*
- [ ] **16.19** 14.8.8: `python savemanager.py romm list` → *Each line ends with `[RomM copy <date>]`; Parasite Eve (USA) (Disc 1)_1 may say "NOTE: your file here is N day(s) newer" - then do not fetch it.*
- [ ] **16.20** 14.8.8: `romm link --all "Switch"` and answer Enter = cancel → *Only Switch games are suggested. After any link change: `Backups\RomM` holds the RomM.json from before.*
- [ ] **16.20b** 14.8.10: start the menu, then Status → *The menu opens a little faster; Status no longer shows a "cannot be written" line (only Sync all checks that).*
- [~] 🤖 ✅ **16.20c** 14.8.11: on the PC and on the Deck: `python savemanager.py whereis "Switch - Donkey Kong Country Tropical Freeze"` → *Each device's save, who wrote the NAS copy and when, versions per device, other folders with the same title ID. Send both outputs to Claude for the Donkey Kong triage (TODO 215).* %%t 16.20c%%
    - 🤖 🖥️ off screen (no picture):      no Current copy (the folder exists) |   Nothing was changed. If the other device's save is not in the NAS Current copy, that device did not back it |   up 
- [ ] **16.21** 14.8.8: Sync all on the Deck with the NAS share not mounted (only if easy to try) → *One message "cannot be written to" or "not reachable", not one error per game.*
- [ ] **16.22** 14.8.8: `docs\COMMANDS.md` → *Every command with its help text.*

## 17. Results

Not filled in by hand any more. `docs/TEST_RESULTS.json` holds the results; the steps that can be checked are in
`docs/testing_checks.json`. Type `/check-testing` in Claude Code: the logs tick off what they prove and Claude asks only
about what they cannot show. To see every result yourself: `python -B -I tools/check_testing.py --table`.

## 18. For Claude

How a release is made and tested: `docs/RELEASING.md`. How tests and their notes are written: `.claude/rules/tests.md`.
