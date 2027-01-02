# Testing, steps that passed — Game Save Manager

Steps that work on the user's own screen, moved word for word out of `docs/TESTING.md` (first on 2027-01-02), under the headings they had there. Not normally read: search it for a step number.

# Testing — Game Save Manager 16.8
## 2. Start, Status and What's new (PC)

Each step: what to do → *what you should see*.
- [x] **2.1** Start the menu (`GameSaveManager.bat`) → *The menu opens. The first time after an upgrade a "What's new in 14.8.6 (you had ...)" block shows every version since the one you had, then never again.* %%t 2.1%%
- [x] **2.2** `T` (More tools) > **Status (is everything OK?)** → *Version 14.8.6, NAS folder reachable with free space, local folder reachable with free space, "Shared settings: on", waiting uploads, unfinished uploads. No "worth a look" list (the duplicate keys were removed on 2026-12-08).* %%t 2.2%%
- [x] **2.3** In PowerShell: `python savemanager.py status --problems`, then `echo $LASTEXITCODE` → *The same screen plus "Problems: N". The exit code is 1 when N > 0, otherwise 0.* %%t 2.3%%
    - 🤖 🖥️ off screen (no picture): Problems: 5, exit code 1 (as it should).
- [x] **2.4** `D` Dashboard → *Opens in a few seconds (it took 36 s before 14.7.6). Shows games never backed up, waiting uploads, recent backups, storage.* %%t 2.4%%
- [x] **2.5** `K` Health check → *Runs to the end without an error.* %%t 2.5%%

## 3. Repair the empty NAS copies (PC) — do this once
- [x] **3.1** `python savemanager.py repair` → *Lists Smash N64 and Sonic 4 ep1 ("missing ... record matches the save on this device"), Sonic 4 ep2 ("needs your choice"), and old upload markers. Ends with "Nothing was changed".* %%t 3.1%%
- [x] **3.2** `python savemanager.py repair --fix` → *Smash N64 and Sonic 4 ep1: "mended: the NAS copy now matches its record". The markers are removed. Sonic 4 ep2 is only listed.* %%t 3.2%%

## 4. Back up, versions, restore (PC)
- [x] **4.1** Menu `S` search the game, open it, `2` Backup now → *"Backup complete" or "already up to date", then "NAS: pushed".* %%t 4.1%%
- [x] **4.2** Game menu `11` List versions → *A numbered list, newest first, with device, size, files, NAS / local, PINNED. Old folders named day-month-year sort by their real date.* %%t 4.2%%

## 5. Sync all and its preview (PC)
- [x] **5.1** `T` > **Sync all: preview** (or `python savemanager.py syncall --preview`) → *Takes about 20 s (60 s before 14.7.6). Lists what would be sent, fetched or asked about; "Already the same on both sides: N"; "nothing was changed".* %%t 5.1%%
- [x] **5.2** Menu `Y` Sync all → *Uploads and fetches what the preview said. The PS2 games (section 11) and many per-title Switch / DuckStation games get their first backup.* %%t 5.2%%

## 6. Get the other device's save now (PC, later also the Deck)
- [x] **6.1** Game menu `14` on a game you have not played anywhere else → *"This device already has the same save as the NAS."* %%t 6.1%%
- [x] **6.2** On a game the Deck saved more recently (after section 13) → *"Fetched the save from Deck. The save you had is in Versions (game menu 9 undoes it)."* %%t 6.2%%

## 7. Playing through Steam (PC)
- [x] **7.1** Start a game from Steam that has the launch option (`savemanager.py launch ...`), play at least 2 minutes, quit → *The game starts normally; after it closes the save is backed up (Windows notification).* %%t 7.1%%
- [x] **7.3** Unfinished session: start a game through Steam, then end the game AND the black launch window with Task Manager (as a crash would) → *Next time the menu starts: "`<game>`: its last session on this device was not backed up ... Back it up now? Y / N / D". `Y` backs it up.* %%t 7.3%%

## 10. Upgrade (PC)
- [x] **10.1** Menu `U` → *"Installed: 14.8.6", one line for a newer version if there is one, and "A Every version, one each". No long list of duplicates.* %%t 10.1%%

## 12. RomM (PC)
- [x] **12.1** `python savemanager.py romm status` → *"RomM 5.4.1 ... reachable. Token accepted ... N game(s) linked".* %%t 12.1%%
- [x] **12.7** `python savemanager.py romm sync`, answer `y`; at a GONE HERE game press Enter → *Each "sent to RomM" (a folder save: "as one zip of N files"). GONE HERE: "left as it is". In RomM each game shows a save in slot "GameSaveManager" (or "GameSaveManager - `<card>`").* %%t 12.7%%
- [x] **12.11** Automatic sync: `G` Settings > item 21 "Sync linked saves with RomM by itself" > on → *"now: True".* %%t 12.11%%

## 13. Steam Deck: upgrade and gaming mode
- [x] **13.7** WHAT WOULD SYNC ALL DO? → *The list, "nothing was changed", A returns to the menu.* %%t 13.7%%
- [x] **13.9** SYNC ALL → *Runs without asking anything; a save changed on both devices is listed.* %%t 13.9%%

### 13b. Gaming mode in 14.8.9 (Deck in gaming mode, or `python savemanager.py bigmenu` on the PC)
- [x] **13b.8** Quit, then on the PC look in `V:\Games\Saves\_GameSaveManager\logs\Deck` → *The Deck's logs of the last month (the PC's are in `logs\PC`).* %%t 13b.8%%

### 13c. Saves changed on both devices, and the Zelda / Donkey Kong cases (14.8.12)
- [x] **13c.3** PC: Y Sync all (or game menu 14) for Donkey Kong → *It fetches the Deck's save (yours goes to Versions first).* %%t 13c.3%%
- [x] **13c.4** Deck: Backup all → *Zelda Echoes of Wisdom no longer fails: one line "laid out differently", and the Deck's save is kept on the NAS as `Versions\<date>__Deck__ConflictCopy` (pinned). The shared copy is not changed.* %%t 13c.4%%
- [x] **13c.5** Compare the two Zelda saves (game menu 11 on the PC lists both; the Deck's is the ConflictCopy) and decide which is the real, newest save → *Then, on the device whose save should win: X (desktop) or SAVES CHANGED ON BOTH DEVICES (gaming mode) > Zelda > keep mine; Backup. On the other device: X > use the other device's save.* %%t 13c.5%%
- [x] **13c.6** Desktop main menu → *A "NEEDS YOU" line while anything waits for a choice; letters grouped under Every day / Find / Set up / Checks; `M My IDs` no longer shows `{placeholders}`.* %%t 13c.6%%
- [x] **13c.7** T (More tools) → *The same numbers as before, under headings (Every day, Restore and history, RomM, Checks and space, Setup).* %%t 13c.7%%
- [x] **13c.12** 14.8.14, PC: the desktop and Start menu → *"Game Save Manager" with the new icon (made by Claude on 2026-12-11 12:56); double-click opens the menu.* %%t 13c.12%%
- [x] **13c.14** 14.8.14, Deck desktop mode: `python3 savemanager.py artwork` → *Desktop icon with the picture; the Game Save Manager shortcut in Steam gets the pictures (added if missing). Back in gaming mode: the library shows them.* %%t 13c.14%%

### 13d. Gaming mode with folders (14.8.16, Deck in gaming mode)
- [x] **13d.1** UPDATE TO 14.8.17, then start the program again from the library → *The first start may open the window twice (it measures the screen and picks the text size).* %%t 13d.1%%
- [x] **13d.2** Look at the first screen and open a few folders → *Everything fits without scrolling and is readable. If not: SETTINGS > Gaming mode text size.* %%t 13d.2%%
- [x] **13d.4** A long list (CATEGORIES, or a game's versions): D-pad left / right → *Jumps a page.* %%t 13d.4%%
- [x] **13d.5** CHECKS > STATUS → *One page with the summary; Down reads everything; B goes back.* %%t 13d.5%%
- [x] **13d.6** CHECKS > HEALTH CHECK, then DASHBOARD → *Both end without an error.* %%t 13d.6%%
- [x] **13d.9** CHECKS > RESTORE DRILL → *Three games PASS.* %%t 13d.9%%
- [x] **13d.10** A game > ADD TO FAVOURITES, then GAMES > FAVOURITES → *The game is there.* %%t 13d.10%%
- [x] **7.1d** 14.8.18: play a game from Steam for more than a minute, save in the game, then Steam button > Exit game. Wait about 20 seconds → *The save is backed up (the log says `WATCHED <game>: backed_up`). Game Save Manager shows no NEEDS YOU for it, and the PC fetches the save with Sync all. Failed up to 14.8.17 (there the watcher never started).* %%t 7.1d%%

### 13e. All Switch emulators in step (14.8.19)
- [x] **13e.1** Deck: UPDATE TO 14.8.19 BEFORE anything else → *Older versions could put an old copy over a repaired save.* %%t 13e.1%%
- [x] **13e.2** Deck: SYNC ALL → *About 12 Switch games are fetched (the Deck's wrong ones stay in Versions). Zelda Echoes asks: USE THE SAVE FROM PC.* %%t 13e.2%%
- [x] **13e.3** PC: `B` Backup all → *Fills the emulators that had no save of a game yet.* %%t 13e.3%%
- [x] **13e.4** PC: Donkey Kong in Lichii → *Your newest progress.* %%t 13e.4%%
- [x] **13e.6** Legends: Arceus → *The save that was in Donkey Kong's folder; the one from February 2025 is in Versions (`Repair-Ryujinx`).* %%t 13e.6%%
- [x] **13e.7** Super Mario RPG, Link's Awakening → *The right progress again.* %%t 13e.7%%
- [x] **13e.8** Zelda Echoes: look at all seven saves → *Tell Claude which is furthest.* %%t 13e.8%%
- [x] **13e.9** Deck: UPDATE TO 14.8.20, then SYNC ALL → *Zelda Echoes is NOT called uploaded: it asks, or stands in NEEDS YOU. Choose the PC's save.* %%t 13e.9%%
- [x] **13e.10** Deck: UPDATE TO 14.8.21, open NEEDS YOU → *Games whose folder changed to the one Ryujinx really uses stand there. Choose per game; nothing is uploaded before.* %%t 13e.10%%

### 13f. Keep in step (15.0.0, PC)
- [x] **13f.1** Close everything, T More tools > Keep emulators and recomps in step → *A list of 113 games, all "in step"; Smash Bros Melee asks: choose.* %%t 13f.1%%
- [x] **13f.2** Save in a recomp (Longshot, ReTri, XC2 ...), close it, then Sync all → *"In step: ... is now in: Lichii"; the emulator carries on from there.* %%t 13f.2%%
- [x] **13f.3** Save in Lichii, close it, Sync all, open the recomp → *It carries on.* %%t 13f.3%%
- [x] **13f.4** Bloodborne: open it in ShadPS4; Minish Cap: in RetroArch and Project Picori → *The same save in each.* %%t 13f.4%%

### 13g. The PC watcher (15.1.0-15.2.1, PC)
- [x] **13g.1** In your own PowerShell window (not inside the Claude app): `python savemanager.py pcwatch --install` → *"Done: the watcher starts with Windows". Status shows "PC watcher: running".* %%t 13g.1%%
- [x] **13g.2** Open a Switch game straight in Lichii (not through Steam / L), save, close Lichii → *Within a minute: in step and backed up. Program log: `PCWATCH  lichii closed: ...`.* %%t 13g.2%%
- [x] **13g.3** Then open the recomp of that game → *It carries on (this is what 13e.5 missed).* %%t 13g.3%%
- [x] **13g.4** Leave an emulator open after saving, 6 minutes → *Backed up once (`still open, its save has rested`); in step only after it closes.* %%t 13g.4%%
- [x] **13g.6** Restart Windows → *It runs again (Status, or `pcwatch --status`).* %%t 13g.6%%
- [x] **13g.7** Play on the Deck, then leave the PC idle 30 minutes → *The Deck's newer save is fetched; a save changed on both devices goes to NEEDS YOU with a notice.* %%t 13g.7%%
- [x] **13g.9** 15.1.2: look by the clock (the up arrow) → *The Game Save Manager icon; pointing at it shows what the watcher did last.* %%t 13g.9%%
- [x] **13g.14** Start a game through its launch option while the watcher runs → *One backup, not two; the log says "started through the program, nothing to do".* %%t 13g.14%%
    - 🤖 🖥️ off screen (no picture): Watcher log 'started through the program, nothing to do': yes; a second backup by the watcher: no.

### 13i. 15.3.0: Switch names, Quiver check, Big Picture, RomM links (PC)
- [x] **13i.2** Steam Big Picture: start the Game Save Manager shortcut → *The gaming-mode menu (big lines, arrow keys / controller). If the normal menu opens instead: tell Claude (the log has a STEAMENV line) and use the launch option `bigmenu`.* %%t 13i.2%%
    - 2026-12-14 (15.3.0): it opened (STEAMENV SteamTenfoot=1) but flickered at every key and the controller did nothing: fixed in 15.3.1, test again with 13j.1.
- [x] **13i.4** `python savemanager.py quiver --fix` (or More tools > Quiver recomps), answer y or n to each → *Only what you said y to changes in Games.json.* %%t 13i.4%%
    - 🤖 🖥️ off screen (no picture): Added: {"Name": "yRecomp_Delta Port", "Source": "D:\\Program Files - Mine\\GameSaveManager\\AutoTester\\sandbox\\quiver\\Ports\\PS3\\DeltaGame-DeltaPort\\save",

### 13j. 15.3.1: Big Picture without flicker, the controller, more RomM links (PC)
- [x] **13j.3** More tools > `RomM: link new games and sync every linked save` → *Says what was linked by itself, lists the name matches (Crash Bandicoot 2, Suikoden II, Vagrant Story ...) for Enter / numbers / Q, then the sync list and asks before sending.* %%t 13j.3%%

### 13k. 15.4.0: the full menu with the controller, names for IDs, the watcher's last saves
- [x] **13k.6** `python savemanager.py gameid SLUS-21361` → *Devil May Cry 3 - Dante's Awakening [Special Edition].* %%t 13k.6%%
    - 🤖 🖥️ off screen (no picture): SLUS-21361 (PS1 / PS2): Devil May Cry 3 - Dante's Awakening [Special Edition]   (built in) | Saved: 0400486024DEC000 (Switch) = My Ocarina. It is shown in brack

### 13l. 15.4.1 - 15.4.3: Big Picture stays on Stop, RomM folder saves, the link question (PC)
- [x] **13l.5** `python savemanager.py gameid` → *None of the 16 games you looked up is listed as without a name.* %%t 13l.5%%
    - 🤖 🖥️ 79 games, 0 without a name.

### 13m. 15.5.0: the furthest save, one comparison screen, faster RomM (PC)
- [x] **13m.1** `python savemanager.py furthest` (or More tools > Furthest save) → *A list: further somewhere else, not sure, cannot be read, may not be a save of this game. Nothing is changed.* %%t 13m.1%%
    - 🤖 🖥️ off screen (no picture): Beta NAS backup, from PC (play time 10:00 h against 1:00 h), probably; the save here unchanged: yes.
- [x] **13m.5** `python savemanager.py romm list` → *Seconds instead of minutes.* %%t 13m.5%%

### 13o. 15.7.0: the watcher sends waiting backups, safer copies
- [x] **13o.2** `python savemanager.py pcwatch --status` → *"running (v15.7.0)" and under it the last things the watcher did, with their times.* %%t 13o.2%%

### 13y. 15.9.10: the watcher checks a few backups a day
- [x] **13y.1** PC: `python savemanager.py verify --some` → *"... backup(s) on the NAS were read and compared with their records. All of them are right."* %%t 13y.1%%

### 13zg. 15.9.25: a recomp that is linked, without launch

- [x] **13zg.1** Play a linked recomp (not a Switch title) without the launch option, save, close it; look at `python savemanager.py pcwatch --status` a minute later → *"...: <game> in step, backed up", not "no save changed".* %%t 13zg.1%%

### 13zs. 16.0: both devices look after themselves
- [x] **13zs.10** Deck: More tools > "Panel for the Deck's quick menu", then Decky > cog > General > Developer mode on > Developer > Install Plugin from ZIP File > Downloads > Game Save Manager.zip → *The panel opens in the quick menu within a few seconds and shows your last saves. The stick reaches the last line; B goes back one page.* %%t 13zs.10%%

### 13zu. 16.2: what the test of 16.1 found
- [x] **13zu.1** Deck: Install 16.2 (UPDATE), close, start again, close again → *From the second closing on: back in the library without "Abort game".* %%t 13zu.1%%
- [x] **13zu.2** Deck: More tools > Panel for the Deck's quick menu, then install that file in Decky once more → *The panel works, and the line about a newer file is gone.* %%t 13zu.2%%
- [x] **13zu.4** PC: Panel: Sync all, close the window, click the icon again → *The same Sync all goes on with its bar; no second one begins.* %%t 13zu.4%%
- [x] **13zu.7** Deck: At the next version: panel, Install version ... now → *The steps, then "installed". The panel shows the new version after opening it again.* %%t 13zu.7%%

### 13zv. 16.3: while you play
- [x] **13zv.1** Deck: Install 16.3, then the file for Decky once more → *The panel works, and it says nothing about a newer file.* %%t 13zv.1%%

### 13r. The Deck watcher (after the version that brings it is installed on the Deck; 13q first)
- [x] **13r.1** Deck, desktop mode, in a terminal in the program folder: `python savemanager.py pcwatch --install` → *"Done: the watcher runs now and starts with the Deck"; `pcwatch --status` then says "running".* %%t 13r.1%%
- [x] **13r.3** Deck, gaming mode: start a game that has no launch option (one emulator game, then one Windows game), save, close it, wait a minute → *Its last backup (Details, 4) is from now; the program log has `PCWATCH  ... backed up`, once for each game.* %%t 13r.3%%
- [x] **13r.7** After the next Upgrade on the Deck, with no game open, wait three minutes → *The log has "starts again (new version or month)" and then "started"; `--status` names the new version.* %%t 13r.7%%

### 13p. 15.8.0: the Deck sends waiting backups by itself
- [x] **13p.1** Deck, after Upgrade: More tools, the last line "Send waiting backups ...", `y` (or `python savemanager.py sendwaiting --install`) → *"Done: every 15 minutes, and after waking up ..."; `sendwaiting --status` says "on, a look every 15 minutes".* %%t 13p.1%%

### 13n. 15.6.0: memory cards, Ocarina of Time (PC)
- [x] **13n.1** `python savemanager.py furthest "Duckstation" --look` → *Each card copy with its games and play times; "not sure" when a game that cannot be read differs.* %%t 13n.1%%
    - 🤖 🖥️ off screen (no picture): Crash the same: Beta NAS backup, from PC (Parasite Eve (Disc 1) PE-03/02:04:55/DAY2 against PE-03/01:36:01/DAY2), probably. Crash different: not sure, Beta furt

### 13h. Small things of 15.2.0 (after the install)
- [x] **13h.3** Desktop menu > a game list (All games), type `zel` → *The list jumps to the page with the first Zelda game.* %%t 13h.3%%
- [x] **13h.8** `python savemanager.py --safe` → *"SAFE START" at the top; the menu opens at once even with the NAS switched off.* %%t 13h.8%%
- [x] **13h.9** `python savemanager.py --timing` → *Before the menu: the time of each start step; the slow one is the one to tell Claude.* %%t 13h.9%%
- [x] **13h.10** Start a game through its launch option and close it at once (within 15 s), then the game's Details (4) → *"Short starts: 1 ..."; the log has `SHORT`.* %%t 13h.10%%

## 15. Grouped backup folders and one program folder on the NAS
- [x] **15.1** Look at `V:\Games\Saves` → *An `Emu` folder with the five groups; normal games unchanged in the root.* %%t 15.1%%

## 16. Smaller tools
- [x] **16.2** `python savemanager.py testrules "<game>"` → *Files counted / left out. Nothing changes.* %%t 16.2%%
    - 🤖 🖥️ off screen (no picture): Counted / left out shown, the log file named as one to leave out, nothing changed: yes.
- [x] **16.5** `python savemanager.py bundle` → *A zip in `Backups\Support`; open `Games.json.txt` inside: your user name and NAS address are blanked.* %%t 16.5%%
- [x] **16.12** 14.8.8: `python savemanager.py devices` → *PC 14.8.8, Deck and its version, and the last backup on the NAS by each device (Claude's read-only run showed Deck 14.8.6, 14:27).* %%t 16.12%%
- [x] **16.13** 14.8.8: `python savemanager.py drill --count 5` → *Five random games, each `PASS` (Claude's read-only run: 5 of 5). Nothing changes.* %%t 16.13%%

## Old paragraphs of sections 0 and 1, replaced on 2027-01-02

**Versions:** the PC runs **15.0.0** (installed 2026-12-12 23:02). The Deck reported **14.8.6** at 14:30: install
15.0.0 there (before backing up any emulator game on the Deck: versions before 14.8.9 do not find
`_GameSaveManager\layout.json`) with `U` (section 13). The grouped NAS folders and the one `_GameSaveManager` program folder are both in
use (section 15).

**How to record results:** copy the table at the end (section 17), mark each step Pass / Fail, and for a Fail write
what you saw. If anything fails, make a support bundle (section 16, step 5) and tell Claude where it is.

**Expect:** one line per test file, all `ok`, and at the end `460 passed, 0 failed` (the number grows with each
version). It copies only the program files to a temporary folder; your Games.json, saves and NAS are never touched.
