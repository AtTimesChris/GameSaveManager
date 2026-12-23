# Test notes: what was tested, why, what should happen, what happened

Claude's own tests, not yours: your marks in `TESTING.md` always win. Made by `tools/test_notes.py`; the texts are in
`docs/test_notes.json`. "Off screen" = the program's commands on a made-up copy, nothing on your screen. "On screen" = a real
window with real key presses. "By hand" = a check Claude made on the installed program or in a log.

## 2.3 - PASSED

- **Tested:** `status --problems`, with problems present in the made-up copy.
- **Why:** Scripts and the Deck use the exit code to know if something needs you; a wrong code hides a problem.
- **Should happen:** A line 'Problems: N', and exit code 1 when N is above 0, else 0.
- **Happened:** Problems: 6, exit code 1 (as it should).
- **How and when:** off screen, 0.6 s; 2026-12-23 02:08

## 4.3 - PASSED

- **Tested:** Game menu 11: compare two versions of one save.
- **Why:** Before a restore you must be able to see what differs, or you may restore the wrong one.
- **Should happen:** Both versions are read and the differences are listed under Added / Removed / Changed / The same.
- **Happened:** 2 versions; the comparison printed: Added, Removed, Changed, The same.
- **How and when:** off screen, 4.5 s; 2026-12-23 02:08

## 4.4 - PASSED

- **Tested:** Game menu 10: pin a version with a label, then pick it again.
- **Why:** A pinned version is never tidied away; pinning that does not stick would lose a save you meant to keep.
- **Should happen:** The version shows its label after pinning, and no pin after picking it again.
- **Happened:** Pinned with its label: yes; picked again: unpinned. NAS Alpha / 2026-12-23__02-08-03__PC [test pin] | 1 pinned version(s). Pin or unpin one: game menu, Versions.
- **How and when:** off screen, 2.3 s; 2026-12-23 02:08

## 4.5 - PASSED

- **Tested:** `versions --extract`: copy one old version into an empty folder.
- **Why:** Looking into an old save must not touch the save you play with.
- **Should happen:** The files arrive in the empty folder; the real save is the same as before.
- **Happened:** Exit 0; 3 file(s) copied out; the save unchanged. Copied 3 file(s) of 2026-12-23__02-08-03__PC to D:\Program Files - Mine\GameSaveManager\Testing\wt-15.9.0\AutoTester\sandbox\temp\extract. Your save and the backups were not touched.
- **How and when:** off screen, 0.6 s; 2026-12-23 02:08

## 4.6 - PASSED

- **Tested:** Game menu 12: export a save to a zip.
- **Why:** The zip is for moving or keeping a save elsewhere, so the save must really be in it.
- **Should happen:** One new zip in Backups\Exports with the save file inside.
- **Happened:** Alpha-20261223-020809.zip: 3 file(s), the save is in it.
- **How and when:** off screen, 0.6 s; 2026-12-23 02:08

## 4.7 - PASSED

- **Tested:** Game menu 4: Details.
- **Why:** It is the one screen to judge whether a game is safely backed up.
- **Should happen:** Play time, status and the last backup on the NAS and locally are all shown.
- **Happened:** Shows: Play time here, Status, NAS, local (wanted Play time here, Status, NAS, local).
- **How and when:** off screen, 0.7 s; 2026-12-23 02:08

## 4.8 - PASSED

- **Tested:** Game menu 13: set the status to Finished, then back to automatic.
- **Why:** A status that cannot be undone would keep a game in the wrong list.
- **Should happen:** Finished is shown after the first step, the automatic status after the second.
- **Happened:** After F Details says Finished: yes; after A it is automatic again: yes.
- **How and when:** off screen, 2.4 s; 2026-12-23 02:08

## 6.3 - PASSED

- **Tested:** Game menu 3, then 9: restore an older version, then undo it.
- **Why:** The most dangerous action in the program: both directions must give exactly the right save.
- **Should happen:** After the restore the older save is in place; after the undo the newer one is back.
- **Happened:** Save before: 'alpha before the restore'; after restore: 'alpha level 1797991683-2'; after undo: 'alpha before the restore'.
- **How and when:** off screen, 2.1 s; 2026-12-23 02:08

## 7.2 - PASSED

- **Tested:** A made-up game played for 65 seconds through its launch option, then `playtime`.
- **Why:** Play time is only counted by the launch wrapper; this proves it counts real minutes.
- **Should happen:** At least one minute is listed and the game's status becomes Playing.
- **Happened:** After a 65-second game: 'Fake Game: 1 min (PC 1 min) last 2026-12-23 02:09 Playing' (minutes counted: yes; 'Playing': yes).
- **How and when:** off screen, 80.4 s; 2026-12-23 02:09

## 13f.5 - PASSED

- **Tested:** Keep in step, with two different saves that were never in step before.
- **Why:** The program cannot know which one you want; copying either would destroy the other.
- **Should happen:** NEEDS YOU is shown and both saves stay as they are.
- **Happened:** NEEDS YOU said: yes; both saves untouched: yes. Zelda test NEEDS YOU: these have not been in step before and are different [Lichii, Recomp] | In step: Zelda test - NEEDS YOU: these have not been in step before and are different
- **How and when:** off screen, 0.5 s; 2026-12-23 02:09

## 13g.2 - PASSED

- **Tested:** PC watcher: a made-up game is opened outside the program and closed.
- **Why:** Games started from a desktop shortcut had no backup before the watcher.
- **Should happen:** The log says the game was backed up, and there is one version more.
- **Happened:** Watcher: 'gsmfakegame: Fake Game ... backed up' in the log: yes; versions 1 -> 2.
- **How and when:** off screen, 17.2 s; 2026-12-23 02:10

## 13g.14 - PASSED

- **Tested:** PC watcher, while a game is started through its launch option.
- **Why:** Both would otherwise back up the same save at the same time.
- **Should happen:** The log says 'started through the program, nothing to do' and no second backup is made.
- **Happened:** Watcher log 'started through the program, nothing to do': yes; a second backup by the watcher: no.
- **How and when:** off screen, 26.3 s; 2026-12-23 02:10

## 13g.15 - PASSED

- **Tested:** Main menu L for a recomp's own entry.
- **Why:** The shared Switch entry also covers the other device; with the recomp's entry the Deck's save is not checked.
- **Should happen:** A TIP that names the 'Switch - ...' entry.
- **Happened:** TIP: for this game choose Switch - 0400486024DEC000 instead: that entry is shared with your other device and checks its save too.
- **How and when:** off screen, 0.4 s; 2026-12-23 02:10

## 13g.16 - PASSED

- **Tested:** Finding a Switch game that is only called by its number, by typing 'ocarina'.
- **Why:** Nobody knows a game by its sixteen-digit number.
- **Should happen:** The game with that number is found.
- **Happened:** whereis ocarina found 'Switch - 0400486024DEC000': yes.
- **How and when:** off screen, 0.4 s; 2026-12-23 02:10

## 13i.1 - PASSED

- **Tested:** The game list, with a Switch game called by its number and a ROM file that names it.
- **Why:** The number alone says nothing; the folder must keep it, because the NAS is sorted by it.
- **Should happen:** The name in brackets behind the number.
- **Happened:** 5. Switch - 01004D300C5AE000 (Kirby and the Forgotten Land) [Emulator] D:\Program Files - Mine\GameSaveManager\Testing\wt-15.9.0\AutoTester\sandbox\saves\lichii\01004D300C5AE000
- **How and when:** off screen, 0.4 s; 2026-12-23 02:10

## 13i.3 - PASSED

- **Tested:** `quiver`, with a played port that is not in Games.json.
- **Why:** Such a game has no backup at all, and nothing else would tell you.
- **Should happen:** The port is reported as MISSING and Games.json is not changed.
- **Happened:** MISSING Delta Port reported: yes; Games.json unchanged: yes.
- **How and when:** off screen, 0.4 s; 2026-12-23 02:10

## 13i.4 - PASSED

- **Tested:** `quiver --fix`, answered with y.
- **Why:** It writes to Games.json, so it may add only what you said yes to, with the right save folder.
- **Should happen:** One new entry with the port's save folder and program.
- **Happened:** Added: {"Name": "yRecomp_Delta Port", "Source": "D:\\Program Files - Mine\\GameSaveManager\\Testing\\wt-15.9.0\\AutoTester\\sandbox\\quiver\\Ports\\PS3\\DeltaGame-DeltaPort\\save", "Pinned": false, "Hidden":.
- **How and when:** off screen, 0.5 s; 2026-12-23 02:10

## 13k.6 - PASSED

- **Tested:** `gameid`: a PS2 disc code, then a name of your own for a Switch number.
- **Why:** A code names the right game without the internet, and your own name must win over the built-in one.
- **Should happen:** SLUS-21361 is Devil May Cry 3; your own name is saved and shown.
- **Happened:** SLUS-21361 (PS1 / PS2): Devil May Cry 3 - Dante's Awakening [Special Edition] (built in) | Saved: 0400486024DEC000 (Switch) = My Ocarina. It is shown in brackets; the backups keep their folder names.
- **How and when:** off screen, 1.1 s; 2026-12-23 02:10

## 16.1 - PASSED

- **Tested:** `space`.
- **Why:** It tells which games fill the NAS.
- **Should happen:** The biggest games and the free space.
- **Happened:** 1.4 KB 1.2 KB 148 B 4 Alpha | 1.3 KB 1.2 KB 27 B 2 Fake Game | Fewer versions: VersionCount / VersionThinAfterDays (per game or in Settings).
- **How and when:** off screen, 0.4 s; 2026-12-23 02:10

## 16.2 - PASSED

- **Tested:** `testrules` on a game with a log file in its save folder.
- **Why:** Shows what a backup would leave out before you rely on it; it must only look.
- **Should happen:** Files counted and left out, the log named as one to leave out, nothing changed.
- **Happened:** Counted / left out shown, the log file named as one to leave out, nothing changed: yes.
- **How and when:** off screen, 0.4 s; 2026-12-23 02:10

## 16.3 - PASSED

- **Tested:** `playtime <game>`.
- **Why:** To see where and when you played one game.
- **Should happen:** The total, a line per device and the last sessions.
- **Happened:** Total with per-device line: yes; sessions listed: 1. Fake Game: 1 min (PC 1 min) last 2026-12-23 02:09 Playing | 2026-12-23 02:08 PC 1 min
- **How and when:** off screen, 0.4 s; 2026-12-23 02:10

## 16.7 - PASSED

- **Tested:** `folders`, with a backup folder no game uses.
- **Why:** Such folders take room, but deleting is your choice.
- **Should happen:** The folder is listed and still there afterwards.
- **Happened:** A folder no game uses is listed and kept: yes.
- **How and when:** off screen, 0.4 s; 2026-12-23 02:10

## 16.8 - PASSED

- **Tested:** `log`, then `log --all --count 10`.
- **Why:** It is the first place to look after a problem.
- **Should happen:** Log lines, at most ten the second time, exit code 0.
- **Happened:** log: exit 0; log --all --count 10: 10 log line(s) shown.
- **How and when:** off screen, 0.9 s; 2026-12-23 02:10

## 16.14 - PASSED

- **Tested:** `search` for a word.
- **Why:** Finds a game whether it is in Games.json, a title list or only a backup folder.
- **Should happen:** All places that hold the word.
- **Happened:** NAS backup folder: Alpha | Local backup folder: Alpha | 3 found for 'alpha'.
- **How and when:** off screen, 0.4 s; 2026-12-23 02:10

## 16.15 - PASSED

- **Tested:** `pinned`, then `idle`.
- **Why:** Shows what is kept for good, and which games you have not played for long.
- **Should happen:** Both lists, without an error.
- **Happened:** pinned: No pinned versions. Pin one from the game menu (Versions) to keep it for good. / idle: Games with no backup for more than 365 day(s): 0
- **How and when:** off screen, 0.8 s; 2026-12-23 02:10

## 16.17 - PASSED

- **Tested:** `space --versions` and `playtime --days 7`.
- **Why:** Both options narrow a long list; a wrong filter gives wrong numbers.
- **Should happen:** The version sizes, and only the last seven days.
- **Happened:** space --versions: Fewer versions: VersionCount / VersionThinAfterDays (per game or in Settings). / playtime --days 7: 1 min Fake Game (PC 1 min)
- **How and when:** off screen, 0.8 s; 2026-12-23 02:10

## 16.20c - PASSED

- **Tested:** `whereis <game>`.
- **Why:** Answers 'where is my save and who wrote it last' in one look.
- **Should happen:** This device's folder, the NAS copy and the device that wrote it.
- **Happened:** no Current copy (the folder exists) | Nothing was changed. If the other device's save is not in the NAS Current copy, that device did not back it | up under this name: run whereis there too, or look at its logs in _GameSaveManager/logs/`<device>`.
- **How and when:** off screen, 0.4 s; 2026-12-23 02:10

## 13c.6 - PASSED

- **Tested:** The desktop main menu in a real window, with one made-up choice waiting.
- **Why:** Only a picture shows whether the menu fits and whether the waiting choice stands out.
- **Should happen:** The NEEDS YOU line at the top, the letters in groups, nothing cut off.
- **Happened:** NEEDS YOU: 'Zelda test' on top, the letters under Every day, Find, Set up and Checks, nothing cut off.
- **How and when:** on screen, real key presses, version 15.4.3; Claude looked at the picture; 2026-12-16 00:40

## 13c.7 - PASSED

- **Tested:** T More tools in a real window.
- **Why:** The list is long; without headings a tool is hard to find, and the bottom may fall off the window.
- **Should happen:** The tools under their headings: Every day, Restore and history, RomM, Checks and space, Setup.
- **Happened:** All five headings and all 26 tools are on the screen. Only the title above the list had scrolled off the window (1300 x 860).
- **How and when:** on screen, real key presses, version 15.4.3; Claude looked at the picture; 2026-12-16 00:40

## 13h.3 - PASSED

- **Tested:** Typing 'fak' in the list of all games, with real key presses.
- **Why:** With hundreds of games, paging to a name takes too long.
- **Should happen:** The list goes to Fake Game.
- **Happened:** After 'fak' the list starts at Fake Game.
- **How and when:** on screen, real key presses, version 15.4.3; Claude looked at the picture; 2026-12-16 00:40

## 13k.1 - PASSED

- **Tested:** Gaming mode > FULL MENU in a real window, with real key presses (not a controller).
- **Why:** FULL MENU is the way back to everything the small gaming menu lacks; text that does not become a line cannot be reached with a controller.
- **Should happen:** The normal menu as lines, one of them marked, nothing cut off.
- **Happened:** 22 choices as lines, >>> in front of Sync all, nothing cut off.
- **How and when:** on screen, real key presses, version 15.4.3; Claude looked at the picture; 2026-12-16 00:40

## 13k.2 - PASSED

- **Tested:** Gaming mode > FULL MENU, a line that wants text, then 'fake' typed.
- **Why:** Without the on-screen keyboard a controller cannot search or name anything.
- **Should happen:** The letters in rows, one marked with [ ], and 'fake' behind the >.
- **Happened:** The letters in rows, [q] marked, '> fake_' typed. The first run (15.4.1) showed another screen: the test pressed down three times, but a waiting choice adds a line to the menu; the test was corrected, not the program.
- **How and when:** on screen, real key presses, version 15.4.3; Claude looked at the picture; 2026-12-16 00:40

## 13l.1 - PASSED

- **Tested:** The real Steam shortcut started and closed three times in a row through Steam (desktop mode, not Big Picture).
- **Why:** The user saw Stop turn back into Start while the menu was open: Steam ran the program under a wrong app number, read from steam_appid.txt.
- **Should happen:** All three starts under the shortcut's own number, and no steam_appid.txt left.
- **Happened:** 15.4.1 and 15.4.2 FAILED: the second start had the wrong number, because the file holds a negative number after a right start and only digits were recognised. 15.4.3: three of three right, the file gone each time, the window closed by itself.
- **How and when:** by hand: Steam's gameprocess_log.txt; the button itself in Big Picture was not looked at; 2026-12-16 00:40

## 13l.3 - PASSED

- **Tested:** `romm list` (reads only) with the user's real RomM and saves.
- **Why:** 54 folder saves looked 'changed in RomM' at every sync and 29 were refused, because RomM fingerprints a zip by its contents.
- **Should happen:** Folder saves that did not change are in step; only real changes are listed.
- **Happened:** 88 in step, 1 to send (Switch - 0400486024DEC000, changed on this device). Three tries before that timed out: RomM did not answer for a while.
- **How and when:** by hand, installed 15.4.3, nothing sent or fetched; 2026-12-16 00:40

## 13l.5 - PASSED

- **Tested:** `gameid` on the installed program.
- **Why:** 16 Switch games were only called by their number; the user looked the names up.
- **Should happen:** No game without a name.
- **Happened:** 79 games called by their ID, 0 without a name.
- **How and when:** by hand, installed 15.4.1; 2026-12-16 00:40

## suite - PASSED

- **Tested:** The whole test suite (tests/run_all.py) on the package and again on the installed files.
- **Why:** A new version must not break what worked.
- **Should happen:** 0 failed, both times.
- **Happened:** 764 passed, 0 failed, both times. On the way one old test failed once (test_1530 2c): it used an ID as 'without a name' that has a name now; the test got a made-up ID.
- **How and when:** tools/release.py, 15.4.3; 2026-12-16 00:40

## 13m.1 - PASSED

- **Tested:** `furthest` on the made-up copy: the save on the NAS is older by date but has ten times the play time.
- **Why:** The whole point is not to be fooled by a date, and to change nothing while comparing.
- **Should happen:** The game is listed under FURTHER SOMEWHERE ELSE with both play times; the saves are untouched.
- **Happened:** Beta NAS backup, from PC (play time 10:00 h against 1:00 h), probably; the save here unchanged: yes.
- **How and when:** off screen, 1.8 s; 2026-12-23 02:10

## 13m.2 - PASSED

- **Tested:** Restore: choose a point, then cancel.
- **Why:** The comparison is there to prevent restoring the wrong save, so it must come before the question, and Cancel must change nothing.
- **Should happen:** 'how far' under the points, two columns with the further and newer side marked, Cancelled, save unchanged.
- **Happened:** Shown: how far, two columns, further, newer, cancelled; missing: nothing; save unchanged: yes.
- **How and when:** off screen, 1.0 s; 2026-12-23 02:10

## 13n.1 - PASSED

- **Tested:** `furthest` on a made-up PS1 memory card with two games. First only Parasite Eve differs (2:04:55 on the NAS, 1:36:01 here), then Crash Bandicoot 2 differs as well.
- **Why:** A card holds many games in one file: taking the whole card because one game is further could lose progress in another game.
- **Should happen:** First: the NAS copy is further, 'probably', with the play time. Then: not sure, because Crash differs and cannot be read. The card is untouched.
- **Happened:** Crash the same: Beta NAS backup, from PC (Parasite Eve (Disc 1) PE-03/02:04:55/DAY2 against PE-03/01:36:01/DAY2), probably. Crash different: not sure, Beta further in another copy: Parasite Eve (Disc 1). The card unchanged: yes.
- **How and when:** off screen, 1.9 s; 2026-12-23 02:10

## 13o.1 - PASSED

- **Tested:** Sync all on the made-up games, twice.
- **Why:** The answer was at the end of a long list; one line says what was sent, fetched or needs you.
- **Should happen:** The summary starts with 'In short:'; the second time it says there is nothing to do or names what waits.
- **Happened:** First: '5 sent.' Second: 'nothing to do, everything is the same on both sides.'
- **How and when:** off screen, 4.5 s; 2026-12-23 02:10

## 13o.3 - PASSED

- **Tested:** A backup is made while the made-up NAS folder is away, then the folder comes back and the watcher takes its look at the NAS.
- **Why:** Such a backup stayed on the PC until someone thought of Sync; the Deck then had an older save.
- **Should happen:** The watcher names the backup, sends it through Sync, and the save on the NAS is the new one.
- **Happened:** New save on the NAS before: no, after: yes. LAST 23-12 02:10 1 backup(s) are only on this PC, sending: Alpha / 23-12 02:10 1 waiting backup(s) sent to the NAS / 23-12 02:10 problem: Zelda test: two different saves. Open Game Save Manager and press X to choose.
- **How and when:** off screen, 1.7 s; 2026-12-23 02:10

## 13s.1 - PASSED

- **Tested:** A game is backed up, an older version is restored, the question whether the other devices should get it too is answered with n, then Sync all runs.
- **Why:** Before 15.9.0 the program said that the next backup would send it, and then called it a conflict.
- **Should happen:** The question is asked once; after Sync all the restored save is still here and the NAS still has the other one.
- **Happened:** Question asked: yes. After Sync all: here 'made without the NAS 1797991842', on the NAS 'alpha shared 1797991844'. The NAS holds another save of this game. Your other devices use that one. | Use the save you restored on your other devices too? [y/N]: It stays on this device only and is not sent: it waits for your choice in NEEDS YOU / Sync all.
- **How and when:** off screen, 3.6 s; 2026-12-23 02:10

## 13t.2 - PASSED

- **Tested:** The save folder of a made-up game is renamed. 'moved' looks, 'moved --fix' is answered with the number of the new place, then the game is played and backed up at its new place.
- **Why:** A game that was moved to another folder or launcher is silently no longer backed up.
- **Should happen:** The new folder is found, looking changes nothing, Games.json has the new folder after the choice, and the backup is a normal one without a conflict.
- **Happened:** Found: yes; looking changed nothing: yes; Games.json now: utoTester/sandbox/saves/Beta (new place); backup: SUMMARY: backed_up=1.
- **How and when:** off screen, 3.7 s; 2026-12-23 02:10

## 13t.3 - PASSED

- **Tested:** Both devices changed a made-up Ocarina of Time save: 21 hours on the NAS (from the Deck, older by date), 18 hours here (newer). The setting is Furthest. Sync all runs without questions.
- **Why:** The newest save is not always the furthest one; the user asked for the furthest one to win by itself (TODO 325).
- **Should happen:** The 21 hour save is used, the line says why, and the 18 hour save is in Versions.
- **Happened:** [6/8] Zelda Slots: The save from Deck is further and is used: Play time 21:00 h against 18:00 h, Hearts 9 against 7. The other one is kept in Versions. The save that was here is in Versions: yes.
- **How and when:** off screen, 2.8 s; 2026-12-23 02:10

## 13t.4 - PASSED

- **Tested:** A backup is made while the made-up NAS is away and the health check runs; then a newer backup goes straight to the NAS and it runs again.
- **Why:** On 2026-12-22 the health check called seven games 'not on the NAS yet' while nothing waited: it counted every difference.
- **Should happen:** The first time the game is named, the second time not.
- **Happened:** Backup made without the NAS: [WARN] 1 game(s) saved locally are not on the NAS yet Alpha (menu Y or the next launch sends them). After a newer backup on the NAS: nothing waits.
- **How and when:** off screen, 7.3 s; 2026-12-23 02:11
