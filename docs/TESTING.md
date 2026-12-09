# Testing — Game Save Manager 14.8.5

Two kinds of testing:

1. **Automated tests** (section 1): one command, synthetic data in a temporary folder, never your real saves. Claude
   runs these before every release; you can run them any time.
2. **Your hands-on tests** (sections 2 to 16): what only you can check, on your real PC, Deck, NAS and RomM. Each
   step says what to do, what you should see, and what to do if you see something else.

Nothing has been tried on your screen since 14.6.1. Do sections 2 to 8 first: they cover what you use every day.

## 0. Before you start

**Safety nets already in place (nothing to do, just know they exist):**

| If this goes wrong | It can be undone with |
|---|---|
| An upgrade | `python savemanager.py upgrade --rollback` (the previous version is in `Backups\Program versions`) |
| A fetch or restore replaced a save | Game menu **9** (undo the last restore / pull); every replaced save is also in that game's `Versions` |
| Games.json was changed | Dated copies in `Backups\Games.json` (newest 20), listed in `docs/DATA_CHANGES.md` |
| The shared settings went wrong | The NAS keeps older copies in `_GameSaveManager shared\history` |
| Grouped folders (section 15) | `python savemanager.py layout --undo` |

**Versions:** the PC runs **14.8.5**. The Deck is still on **14.7.0** until you upgrade it (section 13, step 1).

**How to record results:** copy the table at the end (section 17), mark each step Pass / Fail, and for a Fail write
what you saw. If anything fails, make a support bundle (section 16, step 5) and tell Claude where it is.

**Where the details of a problem are:** `Logs\PC\Program-2026-12.log` (every start, answer, problem line and error) and
the run logs next to it (`SyncAll-...`, `Backup-...`, `Launch-...`).

## 1. Automated tests (2 minutes)

In PowerShell, in the program folder:

```powershell
python -B -I tests/run_all.py
```

**Expect:** one line per test file, all `ok`, and at the end `257 passed, 0 failed` (the number grows with each
version). It copies only the program files to a temporary folder; your Games.json, saves and NAS are never touched.

**If a line says FAIL or CRASHED:** copy the lines under it and send them to Claude.

## 2. Start, Status and What's new (PC)

| # | Do | Expect |
|---|---|---|
| 2.1 | Start the menu (`GameSaveManager.bat`) | The menu opens. The first time after an upgrade a "What's new in 14.8.5 (you had ...)" block shows every version since the one you had, then never again. |
| 2.2 | `T` (More tools) > **Status (is everything OK?)** | Version 14.8.5, NAS folder reachable with free space, local folder reachable with free space, "Shared settings: on", waiting uploads, unfinished uploads. No "worth a look" list (the duplicate keys were removed on 2026-12-08). |
| 2.3 | In PowerShell: `python savemanager.py status --problems`, then `echo $LASTEXITCODE` | The same screen plus "Problems: N". The exit code is 1 when N > 0, otherwise 0. |
| 2.4 | `D` Dashboard | Opens in a few seconds (it took 36 s before 14.7.6). Shows games never backed up, waiting uploads, recent backups, storage. |
| 2.5 | `K` Health check | Runs to the end without an error. |

## 3. Repair the empty NAS copies (PC) — do this once

The audit on 2026-12-09 found three games whose NAS `Current` folder is empty although their record says otherwise.

| # | Do | Expect |
|---|---|---|
| 3.1 | `python savemanager.py repair` | Lists Smash N64 and Sonic 4 ep1 ("missing ... record matches the save on this device"), Sonic 4 ep2 ("needs your choice"), and old upload markers. Ends with "Nothing was changed". |
| 3.2 | `python savemanager.py repair --fix` | Smash N64 and Sonic 4 ep1: "mended: the NAS copy now matches its record". The markers are removed. Sonic 4 ep2 is only listed. |
| 3.3 | `python savemanager.py repair` again | Only Sonic 4 ep2 is left. |
| 3.4 | Sonic 4 ep2: its save file is not on the PC at all. If you want it back: game menu > `3` Restore and pick one of its three versions, or back it up from the Deck if it is there. | The save appears at `...\Sonic the Hedgehog 4 - EP 2\Sonic_save.dat`. |

## 4. Back up, versions, restore (PC)

Pick a game you play, say **Hollow Knight** or any game with a small save.

| # | Do | Expect |
|---|---|---|
| 4.1 | Menu `S` search the game, open it, `2` Backup now | "Backup complete" or "already up to date", then "NAS: pushed". |
| 4.2 | Game menu `11` List versions | A numbered list, newest first, with device, size, files, NAS / local, PINNED. Old folders named day-month-year sort by their real date. |
| 4.3 | At the question type two numbers, e.g. `2 1` | "Added / Removed / Changed / The same" between those two versions. |
| 4.4 | Game menu `10` Pin a version, label it "test pin" | The version shows PINNED in `11`. Pick it again in `10` to unpin. |
| 4.5 | `python savemanager.py versions "<game>" --extract 2 C:\Temp\look` | "Copied N file(s) ... Your save and the backups were not touched." The folder holds that version. Delete `C:\Temp\look` yourself afterwards. |
| 4.6 | Game menu `12` Export the save to a zip | A zip in `Backups\Exports`. Open it: it holds the save files. |
| 4.7 | Game menu `4` Details | Shows "Play time here", "Status", last backup on NAS and local. |
| 4.8 | Game menu `13`, press `F` | Details now says "Status: Finished". `13` then `A` puts it back to automatic. |

## 5. Sync all and its preview (PC)

| # | Do | Expect |
|---|---|---|
| 5.1 | `T` > **Sync all: preview** (or `python savemanager.py syncall --preview`) | Takes about 20 s (60 s before 14.7.6). Lists what would be sent, fetched or asked about; "Already the same on both sides: N"; "nothing was changed". |
| 5.2 | Menu `Y` Sync all | Uploads and fetches what the preview said. The PS2 games (section 11) and many per-title Switch / DuckStation games get their first backup. |
| 5.3 | Watch for `zEmu_GC - Dolphin` | It no longer stops with "Access is denied" (fixed in 14.7.6). |
| 5.4 | Zelda Tears of the Kingdom may say "upload too slow" | Known (666 files in its album folder). It carries on next time. |
| 5.5 | Status afterwards | "No local backups waiting to upload", or only games that really are newer here. |

## 6. Get the other device's save now (PC, later also the Deck)

| # | Do | Expect |
|---|---|---|
| 6.1 | Game menu `14` on a game you have not played anywhere else | "This device already has the same save as the NAS." |
| 6.2 | On a game the Deck saved more recently (after section 13) | "Fetched the save from Deck. The save you had is in Versions (game menu 9 undoes it)." |
| 6.3 | Game menu `9` right after 6.2 | Your previous save comes back. |

## 7. Playing through Steam (PC)

| # | Do | Expect |
|---|---|---|
| 7.1 | Start a game from Steam that has the launch option (`savemanager.py launch ...`), play at least 2 minutes, quit | The game starts normally; after it closes the save is backed up (Windows notification). |
| 7.2 | `python savemanager.py playtime` | That game with the minutes you played, the device, and "Playing". |
| 7.3 | Unfinished session: start a game through Steam, then end the game AND the black launch window with Task Manager (as a crash would) | Next time the menu starts: "<game>: its last session on this device was not backed up ... Back it up now? Y / N / D". `Y` backs it up. |

## 8. Shared settings PC <-> Deck (after the Deck is upgraded, section 13)

| # | Do | Expect |
|---|---|---|
| 8.1 | First menu start on the Deck after upgrading | It may list settings that exist on one side only (for example Deck paths) and ask **K** keep them all / **R** one by one. Choose **K** unless something looks wrong. |
| 8.2 | On the PC add a test game with `N` (or edit Games.json), then start the Deck's menu | The game is on the Deck too. |
| 8.3 | Delete the test game on the PC (game menu or Games.json), start the Deck's menu | It is gone on the Deck as well. |
| 8.4 | Status on either device | "<other device> runs 14.8.5" (or says which is older). |

## 9. Pasting a path into Games.json (PC)

| # | Do | Expect |
|---|---|---|
| 9.1 | Open Games.json, change a test game's `"Source"` to a path pasted from Explorer with single `\` (e.g. `D:\Games\Test\save`). Save, even though the editor underlines it. | |
| 9.2 | Start the menu (or `python savemanager.py status`) | "Games.json: pasted Windows path(s) fixed on 1 line(s) ... Copy from before: Backups\Games.json\...pasted-paths". The file now has `\\`. |
| 9.3 | Optional: add `"$schema": "./Games.schema.json",` as the first line inside Games.json after running `python savemanager.py schema` | VS Code / Visual Studio now suggests key names as you type. |

## 10. Upgrade (PC)

| # | Do | Expect |
|---|---|---|
| 10.1 | Menu `U` | "Installed: 14.8.5", one line for a newer version if there is one, and "A Every version, one each". No long list of duplicates. |
| 10.2 | `A` | Every version once, newest first, marked newer / installed now / older. Enter cancels. |
| 10.3 | NAS folder `_GameSaveManager updates` | The newest three packages; the rest are in `older`. |
| 10.4 | Only if you want to try rollback: `python savemanager.py upgrade --rollback`, then menu `U` and install 14.8.5 again | "Putting back version 14.8.4 ...", then 14.8.5 again. |

## 11. PCSX2 folder memory card (PC)

| # | Do | Expect |
|---|---|---|
| 11.1 | Menu `A` All games, look for `PS2 - ` | 14 games, one per save folder on `Mcd001_converted.ps2` (e.g. `PS2 - BASCUS-97399GodOfWar`). |
| 11.2 | `python savemanager.py library` | Lets you give them proper names (God of War, Ratchet & Clank, ...). |
| 11.3 | Play a PS2 game in PCSX2 and save, then back that PS2 game up (game menu `2`) | The NAS gets a `PS2 - ...` folder with that game's save folder. |

## 12. RomM (PC)

Already done: pairing, Castlevania SOTN linked and sent.

| # | Do | Expect |
|---|---|---|
| 12.1 | `python savemanager.py romm status` | "RomM 5.4.1 ... reachable. Token accepted ... N game(s) linked". |
| 12.2 | `python savemanager.py romm link --all` | A numbered list of suggestions (about 27). Check each line: right game, right platform. Type the numbers of any wrong ones to leave them out, then Enter. |
| 12.3 | Link the rest by hand: `romm link "SLUS-01235"` and search `Rayman 2`; `romm link "69-GKLE"` and search the right game | Each linked. Cards of a game that already has a card linked get their own slot. |
| 12.4 | `python savemanager.py romm list` | Each linked game: "send to RomM", "in step", "fetch from RomM" or "BOTH CHANGED". Nothing is changed. |
| 12.5 | `python savemanager.py romm sync`, answer `y` | Each "sent to RomM". In RomM's web page each game shows a save in slot "GameSaveManager" (or "GameSaveManager - <card>"). |
| 12.6 | Play one linked game (DuckStation), save, run `romm list` | That game: "send to RomM". |
| 12.7 | In RomM, replace that save (upload a different file), run `romm sync` | "fetched from RomM (the save you had is in Versions)". Game menu `11` shows a new version made just before. |
| 12.8 | Open a linked game in RomM's own player (browser) | Unknown whether RomM's player reads a DuckStation `.mcd` / Dolphin `.gci` as it is: tell Claude what happens. |

## 13. Steam Deck: upgrade and gaming mode

| # | Do | Expect |
|---|---|---|
| 13.1 | Deck desktop mode: start the menu, `U` | 14.8.5 is offered (from the NAS). Install it. |
| 13.2 | Start the menu again | "Added the program file(s) this version needs: romm.py" (once). Then the normal menu. |
| 13.3 | Steam (desktop mode): Add a Non-Steam Game > `GameSaveManager.sh` (if it is not there yet) | It is in the Steam library. |
| 13.4 | Switch to gaming mode, start it from the library | A full-screen terminal with big lines: SYNC ALL, WHAT WOULD SYNC ALL DO?, BACK UP EVERYTHING NOW, STATUS, PLAY TIME, RECENT GAMES, SAVES CHANGED ON BOTH DEVICES, QUIT. |
| 13.5 | D-pad up / down, A, B | `>>>` moves; A opens; B goes back / quits. If nothing moves: in the shortcut's controller settings set D-pad to the arrow keys, A to Enter, B to Escape, and tell Claude. |
| 13.6 | Is the text readable from where you hold the Deck? | Tell Claude yes / too small. |
| 13.7 | WHAT WOULD SYNC ALL DO? | The list, "nothing was changed", A returns to the menu. |
| 13.8 | RECENT GAMES > a game > GET THE OTHER DEVICE'S SAVE | "Fetched ..." or "already has the same save". |
| 13.9 | SYNC ALL | Runs without asking anything; a save changed on both devices is listed. |
| 13.10 | SAVES CHANGED ON BOTH DEVICES (if any) | Pick a game, then USE THE SAVE FROM PC / KEEP THIS DEVICE'S SAVE / DECIDE LATER. |
| 13.11 | QUIT | Back to the Steam library. |

## 14. Holiday mode (low priority)

| # | Do | Expect |
|---|---|---|
| 14.1 | `G` Settings > Holiday mode on, then Status | "HOLIDAY MODE is on" and, at home, "The NAS answers: ... switch Holiday mode off". Switch it off again. |

## 15. Grouped backup folders — only after the Deck runs 14.8.5 and has started its menu once

| # | Do | Expect |
|---|---|---|
| 15.1 | PC: `python savemanager.py layout` | About 71 of 276 folders would move into `Emu\Switch`, `Emu\DuckStation`, `Emu\Dolphin GC USA`, `Emu\Whole emulators`; "Nothing was changed". |
| 15.2 | PC: `python savemanager.py layout --apply` | Refuses if the Deck has not reported 14.8.0 or newer; otherwise "N folder(s) moved" for the NAS and the PC's local folder. |
| 15.3 | Look at `V:\Games\Saves` | An `Emu` folder; normal games unchanged. |
| 15.4 | PC: Status, Sync all preview, a backup of a Switch game | Everything is found; no new `Switch - ...` folder appears in the root. |
| 15.5 | Deck: `python3 savemanager.py layout --apply` (desktop mode) | Groups the Deck's own local folder. |
| 15.6 | To go back: `layout --undo` on each device | Folders return to the root. |

## 16. Smaller tools

| # | Do | Expect |
|---|---|---|
| 16.1 | `python savemanager.py space` | The games that take the most room, current and versions apart, free space. |
| 16.2 | `python savemanager.py testrules "<game>"` | Files counted / left out. Nothing changes. |
| 16.3 | `python savemanager.py playtime "<game>"` | Total, per device, last 10 sessions. |
| 16.4 | `T` menu: check every item still opens (Backup all, Restore, List, Recent, Status, Share settings now, ...) | No error; numbers 1 to 14 are what they were. |
| 16.5 | `python savemanager.py bundle` | A zip in `Backups\Support`; open `Games.json.txt` inside: your user name and NAS address are blanked. |

## 17. Results

| Section | Step | Pass / Fail | What you saw (for a Fail) |
|---|---|---|---|
| 1 | run_all | | |
| 2 | 2.1 - 2.5 | | |
| 3 | 3.1 - 3.4 | | |
| 4 | 4.1 - 4.8 | | |
| 5 | 5.1 - 5.5 | | |
| 6 | 6.1 - 6.3 | | |
| 7 | 7.1 - 7.3 | | |
| 8 | 8.1 - 8.4 | | |
| 9 | 9.1 - 9.3 | | |
| 10 | 10.1 - 10.4 | | |
| 11 | 11.1 - 11.3 | | |
| 12 | 12.1 - 12.8 | | |
| 13 | 13.1 - 13.11 | | |
| 14 | 14.1 | | |
| 15 | 15.1 - 15.6 | | |
| 16 | 16.1 - 16.5 | | |

## 18. For Claude: how a release is tested (keep this up to date)

1. Patch script and copies in `Testing/<version>/`; a new `tests/test_<version>.py` with checks for every change.
2. `python -B -I tests/run_all.py <scratch build>`: every test file, all must pass (a file that does not run counts as
   failed since 14.8.3).
3. Two-device flow (`tests/test_flow.py`, `tests/test_fixes.py`) compared with the previous version: no differing lines
   after dates and timings are taken out.
4. Read-only checks on the real setup where possible (dry runs, previews, `status`, RomM read-only calls).
5. `tools/build_package.py --overlay Testing/<version>`, Upgrade, `cmp` the installed files with the tested ones,
   `run_all.py` again on the installed files.
6. Update `CHANGES.txt`, the guide, `docs/*`, `SessionHandoff.md`, this file's step list when a feature changes;
   commit and push (standing permission).
