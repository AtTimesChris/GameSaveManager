# Test notes: what was tested, why, what should happen, what happened

Claude's own tests, not yours: your marks in `TESTING.md` always win. Made by `tools/test_notes.py`; the texts are in
`docs/test_notes.json`. "Off screen" = the program's commands on a made-up copy, nothing on your screen. "On screen" = a real
window with real key presses. "By hand" = a check Claude made on the installed program or in a log.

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

## 13s.1 - PASSED

- **Tested:** A game is backed up, an older version is restored, the question whether the other devices should get it too is answered with n, then Sync all runs.
- **Why:** Before 15.9.0 the program said that the next backup would send it, and then called it a conflict.
- **Should happen:** The question is asked once; after Sync all the restored save is still here and the NAS still has the other one.
- **Happened:** Question asked: yes. After Sync all: here 'alpha level 1797972234-2', on the NAS 'alpha shared 1797972235'. The NAS holds another save of this game. Your other devices use that one. | Use the save you restored on your other devices too? [y/N]: It stays on this device only and is not sent: it waits for your choice in NEEDS YOU / Sync all.
- **How and when:** off screen, 8.8 s; 2026-12-22 20:44

## 13t.2 - PASSED

- **Tested:** The save folder of a made-up game is renamed. 'moved' looks, 'moved --fix' is answered with the number of the new place, then the game is played and backed up at its new place.
- **Why:** A game that was moved to another folder or launcher is silently no longer backed up.
- **Should happen:** The new folder is found, looking changes nothing, Games.json has the new folder after the choice, and the backup is a normal one without a conflict.
- **Happened:** Found: yes; looking changed nothing: yes; Games.json now: utoTester/sandbox/saves/Beta (new place); backup: SUMMARY: backed_up=1.
- **How and when:** off screen, 3.7 s; 2026-12-22 20:44

## 13t.3 - PASSED

- **Tested:** Both devices changed a made-up Ocarina of Time save: 21 hours on the NAS (from the Deck, older by date), 18 hours here (newer). The setting is Furthest. Sync all runs without questions.
- **Why:** The newest save is not always the furthest one; the user asked for the furthest one to win by itself (TODO 325).
- **Should happen:** The 21 hour save is used, the line says why, and the 18 hour save is in Versions.
- **Happened:** [5/7] Zelda Slots: The save from Deck is further and is used: Play time 21:00 h against 18:00 h, Hearts 9 against 7. The other one is kept in Versions. The save that was here is in Versions: yes.
- **How and when:** off screen, 1.9 s; 2026-12-22 20:44

## 13t.4 - PASSED

- **Tested:** A backup is made while the made-up NAS is away and the health check runs; then a newer backup goes straight to the NAS and it runs again.
- **Why:** On 2026-12-22 the health check called seven games 'not on the NAS yet' while nothing waited: it counted every difference.
- **Should happen:** The first time the game is named, the second time not.
- **Happened:** Backup made without the NAS: [WARN] 1 game(s) saved locally are not on the NAS yet Alpha (menu Y or the next launch sends them). After a newer backup on the NAS: nothing waits.
- **How and when:** off screen, 16.5 s; 2026-12-22 20:44
