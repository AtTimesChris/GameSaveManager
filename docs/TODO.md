# To do — Game Save Manager 16.7

Planned and requested work. Tick with the version when built; never delete an unfinished item. Design evidence:
`docs/DESIGN_NOTES.md`. A listed item is not by itself an order to build it: the user chooses, by asking in a session or by marking it
for a night run. `[ ]` = open. `[~] 🤖 ✅` = built, Claude's tests pass. `[~] 🤖 ✍️` = already built, not needed, or a repeat of the item named.

## Open, best first (2026-12-27, after 16.0)
**Version 16.0 is built** [~] 🤖 ✅: a save on the other device in a minute, linked games together, the Decky panel, a hold for smaller saves, what happened, buttons for problems, side by side, timeline, new games, monthly proof,
play time together, a replaced device, the Deck's own update (off), shorter menus. The user's test: TESTING 13zs. It counts as proven when that works on their real Deck.
After it, to be chosen: emulators on the user's phone (all new formats can hold more devices) · RetroArch and whole-emulator folders as linked games · new games from Steam shortcuts and programs the watcher saw · fewer
doubles between the modules (path keys, notes) · how long `panel --json` takes on the Deck · an attack on the joined 16.0 by a fresh reader (left out to save tokens).

381. [ ] **The architecture review of 2026-12-31** (16.3, `architecture-review-20261231-145048.html`, only on this PC; not agreed yet). Still of use: 1 one verdict on a save against the NAS (M, first), 4 one watch over a game that
     opens (S, goes along with it), 2 one sender of a local backup (M), 3 an outcome instead of a sentence (M), 5 = item 308. Its line numbers are from 16.3: look again at each place before building. It left out splitting files
     because 306 was closed; 379 opens that again, after 1 to 3.
380. [ ] **Rules that a script can check become a test** (S, not agreed yet): no `root / safe_name(`, no `primary / NAS_SETTINGS`, no bare `input(` outside `ask`, no new silent `except Exception: pass` without a reason (39 today,
     to be looked at one by one), Python standard library only.
379. [ ] **Program files in sub folders** (L, two versions; the user, 2027-01-02: allowed, perhaps better). First a version whose installer, `--rollback`, kept versions, `PROGRAM_FILES`, package, suite, AutoTester and `selfupdate` can
     make folders; only when every device has it, a second one that moves files: the version installed on a device is the one that installs the next, and today's cannot make a folder. `savemanager.py`, `GameSaveManager.bat`
     and `.sh` stay in the root (Steam shortcuts, the watcher). Shown to the user as a drawing first.
378. [ ] **Read how far a Majora's Mask 3D save is** (S to M): `save0.bin` begins with "MJR" and no reader knows it, so the Deck's save and the PC's are compared by date and files only. The user wants to see it before choosing.
377. [ ] **Tales of Graces f: the PS3 save into the Steam version** (M): both hold the same block of 79,104 bytes, the numbers in the opposite byte order; Steam's file is packed and locked with the game's own key. The PS3 save is further in
     the story, the Steam one has the higher level. Needs the user's yes, a map of every number, and a new free slot; both saves stay. Metal Gear Solid 4: the same is likely possible, but the PS3 save there is only 17 minutes.
376. [ ] **3DS 00082400 has no name** (S): not in the public lists; one file `savedata`.
375. [x] (built in 16.7, the user's test 13zz waits) **RomM: 7 games to fix on the Deck, 2 on the PC**: RomM.json is never shared, so the Deck asked about games that the PC had linked. Sonic Frontiers is only loose `.part` files in RomM: the user puts them in one folder.
374. [x] (built in 16.7, the user's test 13zz waits) **Lichii on the Deck** (`Emulation/saves/switch2/lichii/user/save`) is not in the list and is not found; and item 370.
373. [x] (built in 16.7; 12 of the 13, see 376) **Names**: PS3 and PSP from `PARAM.SFO` (TITLE), PS4, Wii, Wii U where they can be read; 13 of 34 3DS games have no readable ROM here.
372. [x] (built in 16.7, the user's test 13zz waits) **A backup for each game of PS3, PS4, PSP, Wii and Wii U** as in 16.6, PS3 and PSP put together by game (Tales of Graces f has 46 save folders), which also settles 367.
371. [x] (built in 16.7, the user's test 13zz waits) **PS2: the game folders and `Mcd001.ps2` in step, both ways** (`Form` of 16.6): needs a writer for file cards (ECC, free clusters), PCSX2 closed, a copy of the card first.
370. [ ] (the comparison is right since 16.7; reading Majora's Mask N64 is open) **The comparison of an N64 recomp with RetroArch is misleading** (S): it compares the whole files and says "not one file name in common: another game's save?". Compare the part that is the save (`instep.contents`), and read Majora's Mask N64 (hearts, rupees, masks, songs, day).
369. [ ] **Xenia saves in recomps** (S): links are offered by title ID, never certain: the user's Xenia has no game save yet, so nobody has seen one go into a recomp. Look at a real one when there is one.
368. [x] (built in 16.6, the user's test 13zy waits) **A backup for each game of 3DS, RetroArch and the PS2 card; N64 saves of another form; a look inside before linking; Xenia** (the user, 2027-01-01). Open: Smash 64's recomp has a form of its own (3036 bytes).
367. [ ] (16.7: one backup for all folders of a game; a link is still one for each folder) **A PS3 or PSP game with several save folders is one link for each folder** (S): a new slot needs a new yes. A link with a list of folders (a `PerFolder` set with `Only`) would do it once.
366. [x] (built in 16.5, the user's test 13zx waits) **Links found for PS3, PS4, PSP, Wii, Wii U, PS2 folder cards and RetroArch; the linked games tidier; EmuDeck's folders on the Deck** (the user, 2027-01-01).
     Not possible: a shared PS2 card (`.ps2`, all games in one file), Xbox / Xbox 360 (no emulator in the list), N64 and DS ports whose file is another size than RetroArch's. The Switch emulators of EmuDeck are not in it (a folder for each user).
365. [x] (built in 16.4, the user's test 13zw waits) **3DS recomps can be linked with Citra and Azahar; "New games found" quick, with its progress, and without the games that Steam Cloud keeps** (the user, 2027-01-01).
364. [x] (built in 16.3, the user's test 13zv waits) **Sync all quick while a game is open, backups during play, one version of each day, a Decky page that renews itself, installing while playing** (the user, 2026-12-27).
363. [x] (built in 16.2, the user's test 13zu waits) **How far Sync all is, in both panels; an update button and Sync all, then sleep in Decky** (the user, 2026-12-27).
362. [x] (built in 16.1, the user's test 13zt waits) **16.1: the panel on the PC** (M, the user, 2026-12-27; plan with pictures: `docs/PC_PANEL_PLAN.md`). Left click on the icon by the clock opens a small window with the same page as the Deck's quick menu; right click keeps
       the menu. With it: problems in plain words instead of the whole Windows error (Deck too), and what the user's test of 16.0 finds.

1. (built in 16.0) The rest of version 16
2. **59** note the emulator's version with each backup
3. **287** recomps without an entry of their own
4. **118** compress old versions: skipped (the user, 2026-12-23). Of **306** only the safer Upgrade was built (15.9.34), no part of `savemanager.py` is split off
5. Yours to decide: **54** NAS snapshots, **68** a second backup place, **125** a status page on the NAS, **65** (built in 16.0) a Decky plugin on top of the Deck watcher

## Found by the user's first test on the real Deck (2026-12-23, 15.9.33, from the Deck's log)
The Deck's watcher was right for Longshot and Three Houses (backed up and on the NAS a few seconds after closing), and Zelda Echoes of Wisdom went up without an error.
351. [~] 🤖 ✅ (15.9.35, `as_known`, `Watcher.unseen`, `tests/test_deck_first.py`, `test_deck_more.py`) **A game that the watcher cannot recognise is backed up by nobody, and nothing says so** (M, most important; Parasite Eve in DuckStation). Its entry holds the name of the Windows program, the Deck's has
       another one (not seen in a log yet). Wanted: the usual names of each emulator on both systems in the code, not in the user's Games.json; and a save that changed while no known program was seen is
       backed up once it has rested, or at least shown as a problem. `not_watched` calls a game seen when it has any `Process`, also one that can never match on this device.
352. [~] 🤖 ✅ (15.9.35, `entry_games`, `tests/test_deck_first.py`) **launch with the name of an emulator's entry** (M; `launch "zEmu_Switch - Ryujinx"`): "not found (or matched several)", the game starts without fetch and checks, because the entry is expanded into its games.
353. [~] 🤖 ✅ (15.9.35, `HALF_VERSION`, `tests/test_deck_first.py`) **A half-made local backup becomes an ordinary version** (S): the old copy goes into Versions although PUSH_MARKER is there, and can be chosen in Restore. The one on the NAS
       (`Switch - Zelda Echoes of Wisdom/Versions/2026-12-23__16-48-23__Deck`) stays until the user says otherwise; the version `2026-12-23__10-11-46__Deck` is whole.
354. [~] 🤖 ✅ (15.9.35, `halfway`, `tests/test_deck_first.py`) **"Much smaller than the last backup" after a backup that stopped halfway** (S): compares with a mix of two layouts and frightens the user for nothing.
355. [~] 🤖 ✅ (15.9.35, the sending; that a game waits in RomM is still only in the log) **The Deck's watcher sends its log and its problems by itself** (S), when the NAS answers and no game is open; today only a command does it, so with 351 nothing arrives. Also say on the Deck that a game
       "changed here and in RomM" waits for a choice.

356. [~] 🤖 ✅ (15.9.35, `NO_WINDOW`, `tests/test_deck_first.py`) **Windows open and close by themselves on the PC** (S; the user saw it on 2026-12-23 at 17:11). Read, not yet reproduced: the watcher has no console, and after a fetch `make_windows_shortcut` starts PowerShell
       without CREATE_NO_WINDOW, so Windows opens a window for it. The same flag is missing at the two `tasklist` calls (`pid_alive`, `process_running`) and in `steamsetup.py`. First a check that demands the flag
       on every way the watcher can take.
357. [x] **Zelda Echoes of Wisdom "crashed" on the Deck**: nothing to do. It was an old broken shortcut, the Deck does not have the game (the user, 2026-12-23).
359. [~] 🤖 ✅ (15.9.35, `backup_one_game`, `tests/test_deck_more.py`) **A first save on this device replaced the other one's by its date** (M, found by the attacker): a game started on the Deck for the first time, without a
       fetch, while the PC's 40 hours are on the NAS.
360. [~] 🤖 ✅ (15.9.35, `Watcher.look`) **A Switch game played for the first time while the watcher runs** (S, the user's Pokemon test, 2026-12-23): its new folder was not known to the watcher.
361. [~] 🤖 ✅ (15.9.36, `name_shown`, `tests/test_deck_fetch.py`) **NEEDS YOU in gaming mode shows a Switch game by its code** (S, the user, 2026-12-23).
358. [~] 🤖 ✅ (15.9.36, `Watcher.fetch`, `something_open`, `tests/test_deck_fetch.py`) **The Deck fetches newer saves by itself while no game is open** (M, the user, 2026-12-23): soon after its start and after waking up, once the NAS answers, with the PC's rules. When a game starts while a newer save
       waits on the NAS, say so. The launch option stays the sure way: a watcher cannot hold a game back. First judge on or off by default, and what asking the NAS costs there. `docs/WATCHER_PLAN.md`, "fetch while
       nothing is open".

## Found while 15.9.32 was built (2026-12-23, random days and three attackers)
343. [~] 🤖 ✅ (15.9.33, `half_copies`, `copy_age`, `tests/test_other_problems.py`) **A half-made copy in another Switch emulator is taken as the newest save** (M, rare; was there before). `keep_copies_in_step` is stopped (Steam's Exit game, a power cut) after some
       files, and the emulator you did not play stands first in Games.json: `newest_switch_copy` and `expand_switch` go by the newest file date, on a tie the first wins, so the half copy becomes
       the save; the real one is only in Versions. Idea: a note in State while the copying runs, and a copy with such a note never counts as the newest.
344. [ ] **A place in `Locations` that is one file** (S; no entry of the user has one) can be backed up but not restored: `SaveSet.target` returns `path / rest`. Return the path itself when it is a file.
       The same for a folder whose own name has a dot and that holds one file of that name (`save.d/save.d`): a restore is refused when that file is gone and something else is there.
345. [ ] **A PINNED.txt that an older version already put into a save** (S; none found on the PC or in the current backups, 2026-12-23) makes every later version count as pinned. Doctor could name it.
346. [ ] **An entry pointed at the new place of a moved game** (S; random days `moves`, world 8008, the same on 15.9.31): the save there is newer than the one you chose on the old place, and goes up without a question.
347. [~] 🤖 ✅ (15.9.33, `NEWER_THAN_FETCHED`; Sync all says it, the next Sync sends it, `tests/test_other_problems.py`) **Newer work from a linked program after a fetch** (S; random days `steps`, world 16095, the same on 15.9.31): Sync all does not say that it goes up at the next Sync.

348. [ ] **Pins outside the version folder** (S, the user's idea, 2026-12-23): the label of a pinned version in a record beside the versions instead of PINNED.txt among the save's files. Both must be read and
       written until every device knows the new one: a device with an older version would trim a pinned backup.
349. [~] 🤖 ✅ (15.9.33, `otherdevices.py`, `tests/test_other_problems.py`) **Each device shows the other's problems** (M, agreed with the user 2026-12-23): "Deck: Zelda Echoes was not sent (stopped halfway), since 2 days" in the menu, gaming mode and the watcher's icon. The Zelda fault
       was found only because Claude read the Deck's log.
350. [~] 🤖 ✅ (15.9.33, `Settings.NoProgram`, `tests/test_other_problems.py`) **The list of games without a program name is cut off at 12** (S, `pcwatch.add_names`), and an entry that is no game (notes, a mods folder) should not be in it.

## Faults found by the attack of 2026-12-23 (15.9.27)
338. [~] 🤖 ✅ (15.9.27, `tests/test_deck_upgrade.py`, random days `upgrade`) **A device that goes from 15.6.0 straight to the newest version** (M). One fault: a moved game, see `from_new_place`.
339. [~] 🤖 ✅ (15.9.27, `tests/test_locked_files.py`) **Files that are read-only or open, clocks that are hours wrong, a repair that crosses an upload** (M).
340. [ ] **15.6.0 calls a save "in step" that the device never had** (S, risky; found by the random days). A game without a save on the Deck got the NAS's backup as its history and was noted as in
       step. When it is first played there from the beginning, before anything was fetched (`launch` without the NAS), the new save counts as newer: the NAS's save goes to Versions without a question. Left
       open: 152 records on the PC look the same and are right; a correction at the first start would ask needless questions or fetch games that are not installed. Nothing is lost.

## Faults found in the review of 2026-12-22 (all reproduced on made-up games in 15.8.0)
Order = most urgent first. 311-313 are fixed in 15.8.1, which must be installed before the Deck's timer is switched on and before any Deck watcher.
311. [~] 🤖 ✅ (15.8.1; the three saves were repaired on 2026-12-22, `docs/DATA_CHANGES.md`) **A zip from RomM is written as the save itself** (S, damages saves). `romm.do_download`: a link of the old kind "file" (made before 14.8.6)
       gets the other device's zip and writes the whole zip as the save file; the next upload wraps it again. Since 15.4.1 (`zip_fingerprint` accepted
       there); before, the fingerprint check refused it. Fix: a zip that holds this file's own name is unpacked and the link becomes "zip"; any other
       zip is refused; `backup_one_game` / health warn about a save that is a zip of itself. Data: Mario Kart 8 Deluxe, Mario Tennis Aces and Super
       Mario 3D World are wrapped twice (NAS Current and every emulator on the PC; the Deck by its log); the real save inside is whole and is also in Versions.
312. [~] 🤖 ✅ (15.8.1) **A save you rejected is sent back over the one you chose** (S-M, the other device then takes it without asking). `do_pull`, `settle_one`,
       `pre_launch_check` and a restore of Current leave the rejected save in the local backup folder; its date is newer, so Sync, the PC watcher, the Deck's
       timer and step 2/3 of `launch` upload it. Fix: bring an existing local backup up to date after every fetch / restore, and in Sync all step 2 when the
       live save equals the NAS copy. Also ends the warnings that came back at every Sync all (Sparks of Hope, Xenoblade Chronicles 2).
313. [~] 🤖 ✅ (15.8.1) **"Keep this device's save" sends the local backup, not the save shown** (S, with 312). `settle_one` / `wrong_save`: can put another game's save on the NAS.
314. [~] 🤖 ✅ (15.9.0) **A first upload that was cut off counts as a real save** (S-M). `current_digest` adopts a NAS folder without a record; `copy_missing` leaves half a file.
315. [~] 🤖 ✅ (15.9.0) **A first backup that stops halfway sets the base to the NAS copy** (S). `seed_local_from_nas`; the next backup then replaces the other device's save.
316. [~] 🤖 ✅ (15.9.0) **Files over 16 MB: a save written during the copy still gets a wrong record** (S). `check_copies`: look at `steady` too.
317. [~] 🤖 ✅ (15.9.0) (15.8.1: a version made by Sync is renamed when it is whole, `keep_shared_version`) **What the sender says** (S). "sent" when the upload was refused; "nothing waits" after "keep mine" (`load_conflicts` instead of `waiting_conflicts`; only
       together with 313); the 'tried' note is written after Sync, so a send stopped at 45 minutes starts again every quarter of an hour.
318. [~] 🤖 ✅ (15.9.0) **A conflict found by plain Sync or the Deck's timer is not put in NEEDS YOU** (S); choosing must then work for a game without a base.
319. [~] 🤖 ✅ (15.9.0) **Two programs write the same `.gsm-part`** (S, rare): `launch` uploads without `save_turn("backup")` while Sync sends the same game.
320. [~] 🤖 ✅ (15.9.0) **Switch records from before 15.0: one false "both changed" per game** (S).
321. [~] 🤖 ✅ (15.9.0) **Version history fills up with the same save** (S): `trim_versions` counts every `__Unify-` / PreRestore copy. Mario Kart 8 Deluxe: 20 versions, 5
       different saves; real older versions go first. Fix: no second copy of a content that is already kept.
322. [~] 🤖 ✅ (15.9.0) **Deck watcher** (M, about 150-180 lines and tests; after 311-313). `pcwatch.Watcher` with a `/proc` program list, one systemd --user service, backup and keep
       in step after a program closed, no fetch in the first version, off until `--install`. First a read-only list of Deck games without a fitting program
       name. A Decky plugin (65) only later, to show `status --json`: it hangs on Steam's undocumented interface and Decky 4.0 (2026-12-16) is still settling.

323. [~] 🤖 ✅ (15.9.0) **PC watcher: a game whose `launch` was ended by Steam** (S, with 322). `session["ours"]` stays set when Steam's Exit game ends `launch` together
       with the game, so the watcher says "nothing to do" and nobody backs up. The Deck has `launch_was_killed` for this; the watcher should use it too.
324. [~] 🤖 ✅ (15.9.1) **`launch` lets go at once on the PC** (S-M): with the PC watcher running, `launch` ends when the game ends and leaves the backup to the
       watcher. Now Steam shows the game as running until backup and upload are done (Lost Odyssey: 30 s; the limit for the upload is 25 s + 10 s).
325. [~] 🤖 ✅ (15.9.0; the default since 15.9.2, the user's wish of 2026-12-23) **The furthest save settles a conflict by itself** (M, user, 2026-12-22: "would this not be best"). Policy `Furthest` beside Ask / AutoNewest /
       AlwaysLocal. Only when `saveread.judge` names one copy, both were read by an exact reader (never `guess`, never `unread`), and it is the same game
       (`odd`); else it asks as now. The other save stays in Versions, the log says why. Default stays Ask until the user has seen it.
326. [~] 🤖 ✅ (15.9.0) **Games.json: a path that disappears on one device is named** (S). On 2026-12-21 the Deck path of OoT Remake (Longshot Recomp) was replaced by hand on
       the Deck (between 10:55 and 11:57) with a Windows path under `SwitchSourceSteamDeck`; the merge passed that on, as it must. Say so when a
       merge removes a `Source...` key. The health check names the wrong path since 15.8.1. The entry itself was put back on 2026-12-22.

327. [~] 🤖 ✅ (15.9.0) **A save folder that is missing on one device** (S-M, found by the 15.8.1 reviewers; 15.8.0 has it too). A game with two labelled locations, one of them not
       there (SD card out): the backup keeps the old files of that location but the record does not count them, so the other device calls the copy
       "cut off" and never fetches it. Nothing is lost. Idea: note the names that are not counted in meta.json and let `nas_copy_complete` leave them out.
328. [~] 🤖 ✅ (15.9.0) **`tools/build_package.py` in a worktree** (S): the guide and the two NAS scripts are not in git, so the package lacks them, and `.sh` files get Windows
       line endings. Stop with a clear message unless every file of `PROGRAM_FILES` is there and the `.sh` files have Unix endings.
329. [~] 🤖 ✅ (15.9.0; gaming mode's RESTORE and UNDO and the normal UNDO 15.9.3) **A version you restored is called a conflict at the next backup** (S, met during the repair of 2026-12-22). `cmd_restore` says "Your next backup will see this
       as a change and keep the old Current as a version", but when the restored save equals this device's last local backup `behind_shared` calls it "older than the shared
       copy", nothing is sent and it waits in NEEDS YOU. A typed YES is a choice: ask once after a restore "use it on your other devices too?" and note "keep mine", else
       say that it waits for a choice.
330. [~] 🤖 ✅ (15.9.0) **Switch 2 title IDs (04...)** (S): `launch` did not know a Switch 2 game by its file name (`detect_game_from_command`), and the look at one
       game did not find other NAS folders with its code: both only knew IDs that start with 01.

332. [~] 🤖 ✅ (15.9.0) **Four faults found by random days** (2026-12-22, all in 15.8.1 too): the plain `backup` let the newer date win when both devices had changed a save;
       after a game that was only in the log; a save backed up straight to the NAS got no version when the next one came through the local folder; a launch sent an
       older local backup over it. `held_here`, `push_to_nas`, `backup_one_game`; checks in `tests/test_1596.py`; the script: `tools/random_days/many.py`.
333. [~] 🤖 ✅ (looked into for 15.9.4: none of the six can be added on what is proven) **More games that `Furthest` can decide** (M, user, 2026-12-23: "should be default if can read
       the applicable saves information"). Echoes, Kirby, both Mario + Rabbids, Mario Kart 8 and Minish Cap: the reason for each is in `docs/SAVE_FORMATS.md`, "Why these six ask"; a wrong
       "further" would lose progress. The way on: two real saves of one game with a known difference, read with the user's yes. New instead: the comparison screen shows every slot.
334. [~] 🤖 ✅ (15.9.4) **The FURTHEST screen asks after a restore too** (S, seen while building 15.9.3): `saveread.use_copy` puts a chosen copy in place without the question of 329, so the next
       backup sends it or calls it "older than the shared copy".
334. [~] 🤖 ✅ (15.9.13) **The daily check notes each game at once** (S): `verify_some` writes `State/<device>-checked.json` only at its end, so a run that is stopped (a very large backup, the PC switched
       off) begins again with the same games. Write it after each game; and look at the time limit inside a large game too.
336. [~] 🤖 ✅ (15.9.14: options `switch`, `hold`, `steps`, `watch`, `sender`, and three devices with `new,new,new`; four faults found and repaired, `tests/test_linked_copies.py`. Not in it yet: an edited entry, a moved folder, `launch` handing over to the watcher, the daily check) **Random days for what they do not know yet** (M): Switch emulators kept in step and `SwitchUnifyHold`, `StepGroups`, the watcher (`pcwatch.Watcher` with a made-up program list) and
       `sendwaiting` between the other commands, a third device, the edited entry and a moved folder. `tools/random_days/`.
342. [~] 🤖 ✅ (15.9.25, `Watcher.load`, `tests/test_linked_watch.py`; found by the random days, options `watch launches steps`) **The watcher makes no backup of a save from a linked program without a Switch title** (S).
341. [~] 🤖 ✅ (15.9.24, `sharing_turn`, `_as_read`, `tests/test_share_moment.py`) **Two devices, or two programs of one, share Games.json at the same moment: an entry is lost on both** (S): between the look at the NAS copy and
       the writing another change was replaced; the merge then took the missing entry for a removed one. Also needs the new version on the Deck: an older one does not know the lock.
340. [~] 🤖 ✅ (15.9.23, `from_new_place`, `tests/test_new_place.py`; found by the random days, option `moves`) **An older save from a new save folder is sent over a newer one** (S-M): the program only knew the path, not that the
       save there is from before the last fetch.
339. [~] 🤖 ✅ (15.9.19, `keep_and_send` in `cmd_syncall`, `tests/test_kept_is_sent.py`) **A save that Sync all keeps in a conflict is sent in the same run** (S; was: AutoNewest only at the next backup).
338. [~] 🤖 ✅ (15.9.16, `look_ahead`, `tests/test_look_ahead.py`; 80 games in step with 10 ms for each question: 3.8 to 2.2 seconds) **Backup all asks two questions for each game, one after the other** (S).
337. [~] 🤖 ✅ (15.9.18, `note_half_way` / `finish_half_way`, `tests/test_half_way.py`) **A fetch or restore that a power cut stops between two files is finished at the next start** (S-M, seen in the random days, options `steps cuts`): all files are on this device first
       (15.9.5), so the window is short, but the save is then part old, part new until you choose (the save from before is in Versions; both-changed is asked). A note with what still
       has to be put in place would let the next start finish it.
335. [~] 🤖 ✅ (15.9.15, `in_its_places`, `tests/test_older_layout.py`; Restore on the PC refused such a copy too) **A copy with files of an older layout is called "cut off"** (S): `nas_copy_complete` counts files that lie beside the folders of a game with several save places (zEmu_PS1 -
       Duckstation_Full: 11 old cards, zEmu_PS2 - PCSX2_Full: 2), so another device would refuse such a copy. Both are used on the PC only today.
331. [~] 🤖 ✅ (15.9.5: found with random days, option `drops`; also true for Python 3.11 with Windows' codes 53 and 67; `tests/test_nas_gone.py`) **Python 3.14: a NAS that is gone looks like a missing folder** (S-M, seen on GitHub's Linux, 2026-12-22). There `Path.exists()` / `is_dir()` say False for every
       error; 3.11 on the PC still raises for a lost share. `moved.folder_there` shows the way (only "not found" is a no). Look at the places in `savemanager.py` that
       decide on `exists()` of a NAS folder and trust an error to stop them. The suite passes on 3.14, so nothing is known to go wrong today.

## Overnight queue (user, 2026-12-14)
An unattended run (`docs/OVERNIGHT.md`) takes items marked **[overnight]** first, in the order listed, then the open items
from 260 on, then older small ones. Mark an item by writing **[overnight]** after its number. Items that need the user's screen,
emulators, the Deck or an answer are never taken at night: they go to "Questions for you" in the status file.
The 50 ideas 260-309 from the 13 Dec run are below (merged into `main` with 15.2.1 on 2026-12-14).

## Planned
- [~] 🤖 ✍️ (already built: 14.8.19) **Switch phase 2**: `SwitchUnify: true` (emulator copies kept in step). Needs the user's answer first (see
      DESIGN_NOTES "Switch phase 2"), then a separate live-change proposal. **Full plan: `docs/SWITCH_UNIFY_PLAN.md`**
      (a "Switch save transfer" screen, building on Grahf Azura's Ryujinx/Yuzu transfer script, that answers the
      open question per game and then switches unify on per title).
- [ ] **Steam Deck upgrade**: the Deck shared its Games.json on 2026-12-06 20:28 (`last-change.json`), so it runs
      14.7.0. 14.7.1 waits in the NAS updates folder: menu U on the Deck. Deck paths untested (DuckStation `saves/duckstation/saves` must hold the `.mcd` files; Ryujinx
      auto-link expected to work the same).
- [ ] **Manic Emu (iOS) iCloud sync**: design in DESIGN_NOTES; transport depends on the NAS model / Docker answer.
- [~] 🤖 ✍️ (repeat of 107) **PCSX2 per-game saves**: after the user checks Folder memory cards (DESIGN_NOTES "PCSX2").
- [~] 🤖 ✍️ (already built: 14.7.7) **Steam Deck gaming mode with controller**: detect gamescope, big-text controller menu (D-pad/A/B), Steam Input
      layout or stdlib evdev reading.
- [ ] **Export / import setup + merge** of two Games.json files (add missing games, never overwrite).
- [x] (14.7.6: 36 s -> 6 s; records read once and 8 at a time, sizes from the folder listing) **Dashboard speed**: reads every meta.json twice and walks local backups up to 15 s; read once, make the size
      count optional.
- [x] (14.6.10) `categories.py` and `switchunify.py` are listed in `PROGRAM_FILES` but missing; the Tools menu items print
      "missing". Write them or drop them from the list (behaviour change: ask).
      Found 2026-12-06: both files are inside `Backups/Packages/GameSaveManager-v14.6.0.zip` (built in 14.6.0, later lost
      from the repo). Recovering them from there is the quickest fix.

## Built
- [x] 14.6.2 — game never starts mid-question or mid-pull (launch gate); interrupted direct NAS backup flagged with
      the push marker and copied atomically; timed-backup lock only released by its owner; digests decide who changed
      a save (a restore on one device is no longer undone by the other); meta.json / State written atomically.
- [x] 14.6.3 — "playing on another device" warning (`.playing.json` heartbeat on the NAS, setting `PlayingWarning`);
      undo the last restore / pull (game menu 9); `KeepLogDays`; old `.part`/`.tmp` leftovers removed; Upgrade puts
      the installed zip in the NAS folder `_GameSaveManager updates` and lists packages found there (Deck updates
      without copying by hand); two restores in one second no longer share a Pre-restore snapshot.
- [x] 14.6.4 — NAS copy verified against its digest before any pull (`nas_copy_complete`); settings copied to
      `<NAS>/_GameSaveManager settings/<device>/<date>/` after Backup all / Sync all (14 days kept); the menu says when
      a newer version is in `_GameSaveManager updates`.
- [x] 14.6.5 — pin / unpin a version with a label (game menu 10, `PINNED.txt`, never trimmed); Pre-restore and Unify
      snapshots skip day-thinning; clock-difference warning before a game starts.
- [x] 14.6.6 — Holiday mode (`HolidayMode`, all devices or per platform: primary root ignored, Sync refuses with a
      message); Sync all writes `rules.json` to `<NAS>/_GameSaveManager settings/<device>/` and lists games whose
      Include/Exclude differ on another device (shown in Sync all rather than Health check).
- [x] 14.6.7 — one launch per game per device (`State/<device>-launch-<game>.lock` with the process number; a second
      launch runs the game without sync); shrink warning (under half the last backup's size; it warns, the old save
      is in Versions).
- [x] 14.6.8 — `file_hash` remembers hashes per run (key: path, size, mtime_ns, ctime_ns); `copy_atomic` retries the
      copy twice (1 s, 2 s) except when the source is missing.
- [x] 14.6.9 — `status` screen (menu + command, read only: NAS, waiting uploads, played elsewhere, unfinished
  uploads, newer program); what's new shown once after Upgrade (CHANGES.txt now installed).
- [x] 14.6.10 — categories.py + switchunify.py back in the package (left out since 14.6.2), Upgrade warns about
  missing program files; program log Logs/<`device`>/Program-YYYY-MM.log (starts/ends, answers, problem lines, errors);
  a failing tool no longer closes the Tools menu.
- [x] 14.7.0 — shared Games.json / MyIDs.json / Categories / SwitchTitles / EmulatorTitles via <`NAS`>/_GameSaveManager shared
  (three-way merge per setting and per game, State/shared-base, NAS history, local-only SharedConfig/DeviceName/HolidayMode).
- [x] 14.7.1 — shared-settings fixes (missing local file fetched again, NAS copy re-read before saving, lists with two
  equal names not merged per name), "What's new" kept out of the problem log, safer Upgrade (damaged zip / broken
  program file refused, older package announced), Status shows free space and near-miss keys in Games.json, progress
  line while sharing. Tests: `Testing/14.7.1/tests`.
- [x] 14.7.2 — pasted Windows paths in Games.json repaired at load (single \ doubled, dated copy first); Status list
  "worth a look" (game listed twice, YOUR_ placeholder, tab in a path, path not text, old keys beside new ones);
  `status --problems`; `versions <game>`; `bundle`; Upgrade lists the files that change; What's new shows every
  skipped version; low-space warning before Backup all / Sync all; Holiday-mode reminder in Status.
  Tests: `Testing/14.7.2/tests/test_1472.py` (24 checks).
- [x] 14.7.3 — versions compare / extract, export zip, testrules, space report, Games.schema.json, the other device's
  version in Status, pasted paths with several values on a line, rollback names its version, game menu 11-12 and
  three Tools items appended, test suite in `tests/` with `run_all.py`, `tools/build_package.py`.
- [x] 14.7.4 — versions list in true date order (v12 day-month-year folder names).
- [x] 14.7.5 — `syncall --preview` (and Tools): what Sync all would do, nothing changed.
- [x] 14.7.6 — speed (dashboard, Sync all checks side by side, start), backup no longer stopped by an empty folder
  Windows refuses to remove, play time + status (`playtime`, game menu 13), first share shows one-sided settings,
  progress redraws kept out of the program log. Tests: `tests/test_1476.py` (24 checks).
- [x] 14.7.7 — Status / preview "waiting" by fingerprint; `repair [--fix] [--deep]`; gaming-mode controller menu
  (`big_menu`, not yet run on a Deck). Tests: `tests/test_1477.py` (18 checks).
- [x] 14.8.0 — grouped backup folders: support everywhere (`game_dir`, `game_folders`), `layout` preview / `--apply` /
  `--undo`, version gate. Installed; **not applied** to the real folders (the Deck is on 14.7.0). Tests:
  `tests/test_1480.py` (25 checks). Also: a local backup older than the NAS copy is no longer "waiting".
- [x] 14.8.1 — get the other device's save now (game menu 14, `pullnow`); unfinished sessions offered at start; gaming
  mode: RECENT GAMES, SAVES CHANGED ON BOTH DEVICES, a line for an unsaved session; RomM link two ways for single-file
  saves (`romm.py`). Tests: `tests/test_1481.py` (35 checks, RomM against a stand-in server).
- [x] 14.8.2 — installer installs files that are new in the version being installed; a missing program file is
  restored from the version's kept package at start. Tests: `tests/test_1482.py` (7 checks).
- [x] 14.8.3 — `romm pair` sends RomM's real code form (7PR2-3TF6; 14.8.1 kept only digits); `tests/run_all.py` counts
  a test file that does not run (non-zero exit) as failed.
- [x] 14.8.4 — `romm link --all` (suggest per platform: names, GameCube codes, Switch title IDs; no sequels; one question);
  several cards of one game get their own RomM slot. Tests: `tests/test_1484.py` (9 checks). Dry run on the real RomM:
  27 suggestions, all right, 5 left to link by hand.
- [x] 14.8.5 — Upgrade shows one line (newest) and `A` for every version once; NAS updates folder keeps three, older
  ones in `older/`. Tests: `tests/test_1485.py` (9 checks). `docs/TESTING.md` written (all hands-on tests).

## 50 more improvements, most helpful first (added 2026-12-06, not built, none agreed yet)
Each line: what, then why it helps. Size: S = small, M = medium, L = large. "Approval" = needs a new dependency,
outside service or system change (CLAUDE.md, "Ask first").

### Safer syncing between the PC and the Deck
1. [x] (14.7.0) **One shared Games.json on the NAS, with per-device overrides** (M–L). Add a game once and both devices get it;
       Include/Exclude can no longer differ between devices (a difference makes fingerprints never match = endless
       conflicts). Each device keeps only its own paths locally.
2. [x] (14.6.3) **"Playing on another device" warning** (S–M). While `launch` runs, a heartbeat file on the NAS says
       "PC is playing X"; the Deck's launch asks before starting the same game. Stops the classic two-device conflict.
3. [~] 🤖 ~ (15.7.0 on the PC: the watcher; 15.8.0 on the Deck: `sendwaiting --install`, not yet tried on a real Deck) **Send waiting saves as soon as the NAS is back** (M, approval: scheduled task / systemd user timer). Today a
       save made on holiday sits on the SD card until the next launch or a manual Sync.
4. [x] (14.6.4) **Check the NAS copy before pulling it** (S). Compare `Current` with meta.json's digest before a pull or
       restore; refuse (and say why) if they differ, instead of copying a damaged or half-written backup in.
5. [x] (14.6.3) **Undo the last pull / restore** (S). One menu item that puts back the Pre-restore snapshot just taken.
6. [x] (14.6.5) **Never prune important versions; let me pin and label a version** (S). Pre-restore and Unify snapshots and
       pinned versions ("before final boss") are skipped by `VersionCount` / thinning.
7. [x] (14.6.6) **Health check: do both devices use the same rules?** (S). Each device writes its Include/Exclude per game to
       the NAS; Health check lists games where they differ. A quick step towards item 1.
8. [x] (14.6.5) **Clock check between devices** (S). Warn when the PC's or Deck's clock is more than a minute or two off the
       NAS's (dates still decide AutoNewest and the conflict question).
9. [~] 🤖 ✅ (15.9.36, `last_save_line`, `tests/test_deck_fetch.py`) **Results you can see in gaming mode** (M). `notify-send` does not show under gamescope; show "Saved / NAS:
       pushed / CONFLICT" in a way that is visible there (short full-screen message, or a Decky plugin later).
10. [x] (14.6.6) **Holiday mode** (S). One switch: local-only backups, no NAS waits before or after games, and an automatic
       Sync all the first time the NAS is reachable again.

### Adding and managing games with less typing
11. [ ] **Fill in the Deck path from the PC path for non-Steam games** (M). Work out the Proton prefix path
       (`compatdata/<shortcut id>/pfx/drive_c/users/steamuser/...`) from the Windows `Source`.
12. [ ] **Offline save-location database** (M, approval if downloaded automatically). Use the open Ludusavi manifest
       (PCGamingWiki-based, thousands of games, Windows + Proton paths) to suggest paths in Add game, alongside gameinfo.
13. [ ] **Offer to add games that Steam setup finds but Games.json lacks** (S–M), running findsaves for each.
14. [~] 🤖 ✅ (15.9.6, `editgame.py`) **Edit a game from the menu** (M): paths, Include/Exclude, ConflictPolicy, VersionCount, process names.
15. [ ] **Rename a game safely** (M): renames the NAS and local backup folders, State and menu-state keys together.
16. [~] 🤖 ✅ (15.9.30, `Settings.PutAway`, `put_away`, `tests/test_put_away.py`; nothing is ever removed) **Archive / remove a game** (S): hide it everywhere, keep its backups.
17. [x] (14.6.7) **Stop the same game being launched twice** (S): a per-game lock in `launch` (old roadmap item, not built).
18. [x] (14.6.7) **Warn when a save suddenly shrinks** (S): e.g. under half its last backed-up size, ask before backing up.

### Keeping backups healthy and fast
19. [~] 🤖 ✅ (15.9.10: by the PC watcher, a few a day, no scheduled task needed) **Scheduled verify** (S, approval for the schedule): re-check every backup's digest weekly and report problems.
20. [x] (14.7.1 free space in Status, 14.7.2 warning before Backup all / Sync all, 14.7.3 `space` report) **NAS / SD card space report** (S): free space, biggest games, biggest version histories; warn when low.
21. [x] (14.6.8) **Remember file hashes during a run** (S): a changed save is hashed up to 3 times per backup today.
22. [~] 🤖 ✍️ (repeat of 213) **Faster pre-launch check** (S): skip listing the NAS folder when meta.json already proves nothing changed.
23. [ ] (14.7.6: the checks run 6 at a time; uploads and fetches still one by one) **Back up / sync several games at once** (M): a few in parallel for Backup all and Sync all on a fast NAS.
24. [x] (14.6.8) **Retry all NAS writes, not just renames** (S): short retries for copies too (Deck Wi-Fi drops).
25. [~] 🤖 ✍️ (2026-12-23: cannot work: the mount script needs the sudo password, and its systemd automount connects again by itself) **Try to remount the NAS on the Deck before giving up** (S): call NasAutoMount once if the share is missing.

### Emulators
26. [ ] **Ready-made entries for more emulators** (M): RetroArch (per core), PPSSPP, Cemu, RPCS3, Xenia, Azahar/Citra.
27. [ ] **Save states as an option per emulator** (S): include, exclude, or keep fewer versions (they are large).

### Restore and history
28. [x] (14.7.2 command `versions <game>`, 14.7.3 game menu 11) **Version timeline** (S): one list per game of every version from both devices, with size and device.
29. [x] (14.7.3) **Compare two versions** (S): which files were added, changed or removed between them.
30. [x] (14.7.3, `versions --extract`) **Restore a version into another folder** (S): look inside an old save without touching the real one.
31. [ ] (14.7.3: export done; import open) **Export / import one game's save as a zip** (S): to share it or move it to another machine.
32. [~] 🤖 ✅ (15.9.0) **Warn about Steam Cloud double sync** (S): flag games where Steam Cloud also syncs the same folder.

### Friendlier and sturdier program
33. [~] 🤖 ✍️ (already built: 14.8.7) **Check the Python version at start with a friendly message** (S), important for the Deck.
34. [x] (14.7.1 near-miss keys, 14.7.2 placeholders / bad types / duplicates, all in Status rather than at start) **Check Games.json for mistakes at start** (S): unknown keys, misspellings, paths with `YOUR_`, bad types.
35. [~] 🤖 ✅ (15.9.28, `with_notes`, `tests/test_notes_kept.py`) **Keep `#` note lines when saving Games.json from the menu** (M): saving from a menu removed them.
36. [x] (14.6.3) **Delete old logs** (S): `KeepLogDays` setting at the end of `SETTING_ITEMS`, default 0 = keep all.
37. [x] (14.6.3) **Clean up leftover `.part` / `.tmp` files** after an interrupted copy (S).
38. [x] (14.7.2, command `bundle`) **Troubleshooting bundle** (S): one zip of recent logs, version and a sanitised config, with personal paths removed.
39. [x] (14.7.3, `tests/` + `run_all.py`; the first GameSaveManager-Testing harness is not moved) **Put the automated tests in the repo** (M): the GameSaveManager-Testing harness + the 14.6.2 tests, so every
       change is checked the same way.
40. [~] 🤖 ✅ (15.9.0: the suite on Windows and Linux, and the Deck's own parts on a real Linux with real services: `tests/deck_real.py`) **GitHub Actions checks** (S, approval): compile + tests on Windows and Linux for every push.
41. [~] 🤖 ✍️ (repeat of 306) **Split savemanager.py into modules** (L): 7,100 lines (14.7.0) is hard to change safely; keep the `sm` interface.
42. [x] (14.7.1 and 14.7.2: damaged zip / broken file refused, older package announced, changed files listed) **Safer upgrade** (S): show what changes, refuse a downgrade unless asked, check the zip before installing.

### Space
43. [~] 🤖 ✍️ (repeat of 118) **Compress old versions** (M): zip versions older than N days; Restore unpacks them.
44. [~] 🤖 ✍️ (repeat of 118) **Store identical files once across versions** (L): big saving for large saves with many versions.

### Nice to have
45. [x] (14.7.6) **Play time and play history** per game and device, from the launch wrapper (S).
46. [~] 🤖 ✍️ (repeat of 138) (14.7.6: status, automatic from the last play date or set in game menu 13; notes open) **Per-game notes and status** (playing / finished / dropped) in the menu (S).
47. [~] 🤖 ✍️ (repeat of 125) **Status page on the NAS** (M): a small HTML page after each sync (last backup per game per device), readable
       on a phone.
48. [ ] **Phone alerts** (S, approval: outside service such as ntfy or a Discord webhook) when a conflict needs you
       or a backup fails.
49. [~] 🤖 ✍️ (repeat of 121) **Desktop window version of the menu** (L): tkinter, for Windows and Deck desktop mode.
50. [ ] **Steam artwork for non-Steam shortcuts** (M, approval: SteamGridDB account/API).

## More improvements, second batch, most helpful first (added 2026-12-06, not built, none agreed yet)
Not in the list above or in `docs/SWITCH_UNIFY_PLAN.md`.

51. [x] (14.6.4) **Back up the program's own settings to the NAS** (S). Games.json, MyIDs.json, SwitchTitles.json and State
       live only on each device (Backups/Games.json is local too); a dead PC disk or a Deck reset loses them.
52. [x] (14.6.4) **"A newer version is on the NAS" at start** (S). Completes 14.6.3's NAS update folder: the Deck offers the
       upgrade itself instead of you opening menu U.
53. [x] (2026-12-06, no code change) **Keep `Testing/` out of git, packages and tidy-ups** (S). `Testing/` is in
       `.gitignore`; Upgrade replaces only named program files, so packages and tidy-ups never touch it.
54. [ ] **NAS safety-net check** (S). Health check reminds you to switch on Btrfs snapshots (Snapshot Replication)
       and an off-site Hyper Backup for the backup share: today the NAS is the only shared copy.
55. [~] 🤖 ~ (15.8.0: the timer's look comes right after waking up; not yet tried on a real Deck) **Sync when the Deck wakes from sleep** (M, approval: systemd sleep hook). The Deck mostly sleeps rather than
       shuts down, so waiting local saves sit there until the next game launch.
56. [ ] **Pick individual files in a conflict** (M). For games with separate slot files, take slot 1 from the PC and
       slot 2 from the Deck instead of all-or-nothing.
57. [x] (14.7.0) **Share SwitchTitles / Categories / EmulatorTitles between devices** (S–M). Names and links made on one device
       show up on the other (merge, never overwrite).
58. [~] 🤖 ✍️ (repeat of 310) **"Save folder moved?" helper** (M). When a source goes missing (game update, emulator reinstall), look for the
       same files nearby and offer the new path.
59. [ ] **Record the game / emulator version with each backup** (M; looked at on 2026-12-23: of the five emulator programs beside the save folders on the PC only ShadPS4 names a
       version in its file; Citron, RPCS3 and RetroArch have none, and an AppImage on the Deck neither. A date or fingerprint of the program would say "another one", not "newer": the
       warning would be a guess. Left open). Warn before restoring a save made by a newer
       emulator or game version into an older one.
60. [~] 🤖 ✅ (15.9.11, `switchunify.other_profiles`) **Switch profile change warning** (S). Notice when a yuzu-family emulator's user profile folder changes after a
       reinstall, so saves don't look "missing".
61. [x] (14.7.5) **Sync all preview** (S). Show what Sync all would upload, fetch or ask about, before it does anything.
62. [ ] **Helper container on the DS920+** (L, approval: Docker). Run the status page, scheduled verify and phone
       alerts on the NAS itself (always on), instead of on the PC or Deck.
63. [~] 🤖 ✍️ (repeat of 109) **RomM link** (M–L). Treat RomM's stored saves as another copy of an emulator game (like the Manic Emu plan),
       so saves follow the ROM between devices and the web player.
64. [~] 🤖 ✍️ (repeat of 107) **PCSX2 per-game cards without Folder cards** (M). 2.8.2 shows only the two `.ps2` files: check the "Create"
       memory-card dialog for the Folder type; otherwise assign one `.ps2` card per game in Game Properties and back up
       each card as its own game (the per-file split already exists).
65. [~] 🤖 ✅ (16.0, `deckpanel.py`, TESTING 13zs.10) **Decky plugin** (L). Sync status and conflict choices in the gaming-mode Quick Access menu.
66. [ ] **Windows tray icon** (M). Last sync, waiting uploads and conflicts at a glance.
67. [~] 🤖 ✍️ (repeat of 195) **Free-space check before a backup or restore** (S), mainly for the Deck's SD card.
68. [ ] **Second backup target** (M). Mirror the backups to a USB drive or another share as well as the NAS.

## Recommended order from here (Claude's view, 2026-12-06)
What would help this program most, in order. Item numbers refer to the lists in this file.
1. **Install 14.7.0 on the PC and the Deck and use it for real** for a few sessions (Sync all, a launch on each
   device, a Holiday-mode trip). Real-world bugs beat new features.
2. **Switch transfer screen, step 1 (read-only)**, then make Eden the source for the open four games and switch unify on
   per title (`docs/SWITCH_UNIFY_PLAN.md`). The answer is known (Eden), so this is now unblocked.
3. **Saves leave the Deck without you doing anything**: items 3 and 55 (upload when the NAS returns / when the Deck
   wakes) and 82 below.
4. ~~One shared Games.json~~ done in 14.7.0 (items 1 and 57).
5. **Tests in the repo + a release script** (items 39, 40, 79): every later change becomes faster and safer.
6. **Gaming mode** (items 9, 74, 65): the Deck is mostly used there.
7. **Docker on the DS920+** (items 62, 63, Manic Emu): RomM link, iPhone saves, always-on helper.

## Third batch of improvements (added 2026-12-06, not built, none agreed yet)
Not in the lists above or in `docs/SWITCH_UNIFY_PLAN.md`. Most helpful first.

69. [~] 🤖 ✍️ (repeat of 128) **Status marks in the game list** (S–M): ✓ in sync, ↑ waiting to upload, ↓ newer on the NAS, ! conflict, next to
       each game in the menu, so you see problems without running anything.
70. [~] 🤖 ✍️ (repeat of 129) **Conflict inbox** (M): one screen listing every game that needs a decision, both sides side by side, choose
       per line (instead of meeting them one at a time during Sync all).
71. [~] 🤖 ✍️ (repeat of 126) **"Get the other device's save now"** (S): one game-menu item that pulls the latest save from the NAS for this
       game, with the usual snapshot, without going through Restore's list.
72. [~] 🤖 ✍️ (repeat of 127) **Recover an unfinished session** (S): if the program or PC crashed while a game ran (a stale 14.6.7 launch
       lock), the next start says "Game X's last session was not backed up - back up now?".
73. [~] 🤖 ✍️ (repeat of 135) **First-run setup wizard for a new device** (M): device name, NAS folder, local fallback on the SD card,
       test the NAS, fetch the shared settings (item 51 copy) - so setting up a Deck or a new PC takes minutes.
74. [ ] **Gaming-mode shortcuts for the tools** (S–M): non-Steam shortcuts "Save Manager - Sync all" / "Backup all"
       on the Deck, so they run from gaming mode with the controller.
75. [x] (14.6.9) **What's new after an upgrade** (S): show the new CHANGES.txt section once after Upgrade.
76. [x] (14.6.9 summary screen; 14.7.2 `status --problems` with exit code; one line per game still open) **`status` command** (S): one line per game with its sync state, for scripts, a Decky plugin or a desktop
       widget (`python savemanager.py status --problems`).
77. [x] (14.7.3, `testrules`) **Include / Exclude tester** (S): type a pattern and see which files of the game it would match, before saving
       it (prevents the rules mistakes item 7 detects).
78. [x] (14.7.3, `schema`; suggestions only, typos are listed by Status) **Games.json schema** (S): a JSON schema file so VS Code autocompletes keys and underlines typos such as
       "Catagory" or "SourceSteamdeck".
79. [ ] (14.7.3: `tools/build_package.py` builds and checks the zip; version bump and NAS copy still by hand) **Release script** (S–M): bump the version everywhere, run all tests, build the zip and CHANGES.txt, copy to
       `Backups\Packages` and the NAS updates folder - the steps done by hand for 14.6.2-14.6.8.
80. [~] 🤖 ✍️ (repeat of 120) **EmuDeck / RetroDECK presets on the Deck** (M): know the standard emulator save folders of those installs, so
       adding emulators on the Deck is a pick from a list.
81. [~] 🤖 ✍️ (repeat of 120) **Steam ROM Manager awareness** (M): read SRM's shortcuts so emulator games it created get the launch line and
       the right per-game save automatically.
82. [~] 🤖 ✍️ (repeat of 132) **Background upload of big saves** (M): after a game, keep uploading a large save after the NAS time limit
       instead of leaving it for the next launch (resume where it stopped).
83. [ ] (low priority: the user no longer needs Holiday mode, 2026-12-08) **Home network detection** (S–M): switch Holiday mode on and off by itself from the Wi-Fi name or from the NAS
       being reachable for a few minutes.
84. [ ] (low priority, as 83) **Use the NAS over Tailscale when away** (M): your NasAutoMount already knows the Tailscale address; when the
       home address fails, try it before falling back to Holiday mode.
85. [ ] **Config / mod files as a separate location type** (M): keep settings or mod lists (e.g. Dragon Age mods) with
       their own, smaller version history, apart from the saves.
86. [ ] **Weekly summary** (S): one short log or pop-up each week: games backed up per device, conflicts solved,
       anything not on the NAS yet, space used.
87. [~] 🤖 ✅ (15.9.31, `what_changed`, `saveread.slots_changed`, `tests/test_version_changes.py`) **Which slot changed** (M): in the version timeline, name the files (slots) that changed in each version, so
       "my slot 2 from Tuesday" is easy to find.

## Found in the 2026-12-07 review
Items 88-90 built in 14.7.1 (`Testing/14.7.1/`); the others are not built and not agreed.

88. [x] (14.7.1) **Shared settings: a shared file deleted on one device** (S, bug). Every start prints "was not shared this
       time" and adds a copy to `<shared>/history`, pushing the real older copies out after 20 starts. Fix: fetch
       the file from the NAS again.
89. [x] (14.7.1) **Shared settings: two devices saving in the same few seconds** (S, bug). The second save replaces the
       first on the NAS and the first device then drops its own change. Fix: re-read the NAS copy just before
       saving; if it changed, merge on the next run.
90. [x] (14.7.1) **Program log: "What's new" text logged as problem lines** (S, bug). Words such as "missing" in CHANGES.txt
       match `PROBLEM_WORDS`.
91. [x] (15.2.0: dropped, the user's choice 2026-12-13: the NAS auto-connect does its job) **`NasConnect.bat` is in `PROGRAM_FILES` but exists nowhere** (S): not in the folder, the repo or any
       package back to v14. Write it or drop it from the list (ask).
92. [ ] (14.6.2-14.7.1 committed and pushed 2026-12-07; the tracked-files part is open) **Git was ten versions
       behind** (S): `__pycache__/*.pyc` and the user's `SwitchTitles.json` / `Categories.json` / `EmulatorTitles.json`
       are tracked although `.gitignore` and the rules say never. Untracking removes them from GitHub: ask.
93. [ ] (14.7.1: the progress line now shows while sharing; speed itself open) **First share took about 40 seconds at menu start** (PC, 2026-12-06 20:26:33-20:27:12, 2-12 s per file).
       Measure a normal start; if it stays slow, share in the background or show the progress line.
94. [x] (2026-12-07) **The guides are behind** (S-M): section 18 (14.6.2 to 14.7.1) added to `V14-GUIDE.txt` and
       `V14-GUIDE - Example.txt`; the Example also got sections 16 and 17. The 14.7.1 package still holds the old
       guide: build the next package from the live `V14-GUIDE.txt`, or an Upgrade puts the old one back.

95. [x] (keys removed 2026-12-08, see DATA_CHANGES; 14.7.6 shows one-sided settings before a first share) **First share brings back keys one device had removed** (M, design gap found 2026-12-07). With no base, the
       first share is a union, so the Deck's old whole-folder `Source` / `SourceSteamDeck` keys returned to the PC's
       `zEmu_PS1 - Duckstation` and `zEmu_Switch - Ryujinx / Eden / Suyu / Citron` entries (converted to
       `PerFileSource` / `SwitchSource` on 2026-11-23), and the virtual Switch games on the PC now carry a stray
       `SourceSteamDeck`. On the PC the expanded games and their `Source` are unchanged (checked); the Deck is
       unchecked. Decide: remove the five stray keys (user data: ask), and make the first share show keys that
       exist on one side only before taking them. 14.7.2: Status lists the stray keys under "worth a look".
96. [x] (14.7.3, fixed in `tests/test_1464.py`) **Old tests gone stale** (S): `test_1464.py` "mixed NAS copy" fails since 14.6.8 only because the copy
       retry now recovers the one simulated failure (`Testing/14.7.1/tests/test_1464_pull_safety.py` fails the
       copy for good and passes); its "newer version" case assumes 14.6.10 is newer than the program.

97. [x] (14.7.3) **Pasted paths: more than one value on a line** (S): `repair_pasted_paths` handles one text value per line
       (how the program and editors lay Games.json out); `"Locations": ["C:", "D:"]` on one line is left alone.
98. [~] 🤖 ✍️ (repeat of 253) **Two Pokopia entries overlap** (user data, 2026-12-08): `Pokopia` now points at `...\PokopiaRecomp\saveccount`
       and `Pokemon Pokopia Recomp` at `...\PokopiaRecomp\save` (its parent). Ask which one stays.

## Fourth batch: 20 implementations offered 2026-12-08 (13 built in 14.7.3, 1 in 14.7.5, 6 open)
Built: compare two versions (29) · copy a version out (30) · export a save (31) · Include / Exclude tester (77) ·
space report (20) · Games.schema.json (78) · the other device's version in Status · pasted paths, several on a line
(97) · rollback names its version · menu entries for the new tools · tests in the repo (39) · package builder (79) ·
stale tests fixed (96).
Open, most helpful first:
99. [x] (14.7.6) **First share shows what only one side has** (M): before a first share takes keys or games that exist on one
       device only, list them and ask (prevents item 95 happening again on a new device).
100. [x] (14.7.5) **Sync all preview** (S, item 61): what would be uploaded, fetched or asked, before anything is copied.
101. [~] 🤖 ✍️ (repeat of 126) **Get the other device's save now** (S, item 71): one game-menu item, with the usual snapshot.
102. [~] 🤖 ✍️ (repeat of 127) **Recover an unfinished session** (S, item 72): after a crash, offer the backup that was missed.
103. [~] 🤖 ✍️ (repeat of 128) **Status marks in the game list** (S-M, item 69): in step / waiting / newer on the NAS / conflict.
104. [~] 🤖 ✍️ (repeat of 14) **Edit a game from the menu** (M, item 14): paths (pasted as they are), Include / Exclude, process.
105. [~] 🤖 ✍️ (repeat of 195) **Free-space check before a restore** (S, item 67): refuse when the save would not fit.
Holiday mode is no longer needed by the user (2026-12-08): it stays in the program, and anything that builds on it
(items 83, 84, the reminder in Status) is low priority.

106. [~] 🤖 ✍️ (repeat of 122) **Seen in the first real preview** (PC, 2026-12-08): about 60 per-title Switch and per-card DuckStation games
       have never been backed up ("first backup"), and `Sonic 4 ep2` and `Super Mario Sunshine` would be fetched
       from a NAS copy this PC itself wrote. Look at those two before the first real Sync all.

## The user's priorities, 2026-12-09 (their list; order = Claude's suggested order, nothing below is built)
Needs an answer from the user first:
107. [x] (2026-12-09: entry added for `Mcd001_converted.ps2`, 14 games) **PCSX2 folder memory card** (S, no new code expected): add the `PerGameSource` entry in DESIGN_NOTES "PCSX2";
       the card is empty until PCSX2 saves to it or the old card is converted. Waits for a yes (Games.json edit).
108. [~] 🤖 ✍️ (already built: 14.8.0) (14.8.0: built and installed. Preview on 2026-12-09: 71 of 276 folders would move on the NAS and in the PC's local
       folder. To do: upgrade the Deck to 14.8.0 or newer, start its menu once, then `layout --apply` on the PC and on the
       Deck) **Backup folder layout `Emu/Switch/<game>`** (M-L, moves existing backups): today every game, Switch titles
       included, is one folder directly in the backup root (`Switch - <name>`, `DuckStation - <card>` ...). A
       per-entry `BackupSubfolder` would nest them; existing folders on the NAS and both devices' local folders
       must be moved in one go and both devices upgraded together. Needs a written plan and a yes.
109. [~] 🤖 ✍️ (already built: 14.8.6) (14.8.1: built two ways for single-file saves, user chose two-way on 2026-12-09; never run against the real RomM
       with a token: the user must `romm pair`, `romm link`, `romm list`. Folder saves, sync after each backup and the Deck
       are open) **RomM link** (M-L, item 63; RomM runs in Docker on the NAS, port 8080). To decide: RomM's own API with a
       token (the supported way to add a save to a ROM) against writing into its assets folder. Check RomM's API
       documentation for the installed version first. Outside service on the user's own network: ask before building.
110. [x] (dropped: it was for another project of the user's) **"Tab moves to the next field"**: unclear which editor is meant (the menu's prompts, a future edit-a-game
       screen, or Visual Studio). Ask.
Buildable, safest first:
111. [~] 🤖 ✍️ (repeat of 125) **Status page on the NAS** (M, item 47): one HTML file after each sync, readable on a phone.
112. [~] 🤖 ✍️ (repeat of 127) **Recover an unfinished session** (S, items 72 / 102).
113. [~] 🤖 ✍️ (repeat of 126) **Get the other device's save now** (S, items 71 / 101).
114. [~] 🤖 ✍️ (repeat of 128) **Status marks in the game list** (S-M, items 69 / 103): cheap now that the records are read 8 at a time.
115. [~] 🤖 ✍️ (repeat of 129) **Conflict inbox** (M, item 70).
116. [~] 🤖 ✍️ (repeat of 310) **"Save folder moved?" helper** (M, item 58).
117. [~] 🤖 ✍️ (repeat of 135) **First-run setup wizard** (M, item 73).
118. [ ] (skipped, the user's decision of 2026-12-23: about 2 GB saved on a NAS with 5,500 GB free, for changes in about 25 places around Restore) **Compress old versions** (M, item 43), then **store identical files once** (L, item 44): both change how
       versions are stored, so Restore, pin, compare and extract must read both forms; build behind a setting, off
       by default, with the old form always readable.
119. [ ] (14.7.7 menu, 14.8.1 recent games / conflicts / unsaved session; all tested on the PC only, the user tests on the Deck
       later) **Gaming mode on the Deck** (L, items 9 / 65 / 74 and the Planned entry): detect gamescope, a big-text menu
       driven by arrow keys / Enter / Esc (Steam Input maps D-pad / A / B to those, so no evdev is needed), and
       non-Steam shortcuts for Sync all / Backup all. Cannot be tested from the PC: needs the user on the Deck.
120. [~] (EmuDeck's save folders: 16.5, item 366) **EmuDeck / Steam ROM Manager** (M, items 80 / 81): the Deck's emulators come from EmuDeck and its shortcuts
       from Steam ROM Manager (user, 2026-12-09), so presets for EmuDeck's save folders are worth more than SRM parsing.
121. [ ] **Desktop window version** (L, item 49, tkinter).
Needs an outside service (ask each time): phone alerts (item 48, ntfy or Discord), Steam artwork (item 50, SteamGridDB).
Seen on the real data on 2026-12-09:
122. [ ] (14.7.7: `repair` lists it as needing a choice; its save file is not on the PC at all) **`Sonic 4 ep2` is stuck**: its NAS copy does not match its record, so the PC will not fetch it, and the PC
       has nothing new to upload, so nothing repairs it. Needs a "repair the NAS copy from this device" action (ask
       which side is right first).
123. [x] (14.7.7. Cause: Status compared dates; three were identical saves. Smash N64 and Sonic 4 ep1 really have an
       EMPTY Current folder on the NAS since 2026-10-19 while their record says otherwise: `repair --fix` refills them, waiting
       for the user's yes) **Five local backups stay listed as waiting** after a full Sync all (Blue Dragon Recomp, Prince of Persia -
       The Lost Crown, Smash N64, Sonic 4 ep1, Super Mario Sunshine): find out why the NAS record stays older.
124. [~] 🤖 ✍️ (repeat of 132) **Large Switch saves time out** (Zelda Tears of the Kingdom: 666 files, the album; "upload too slow" at file
       140): item 82 (carry on uploading in the background), or leave the album out with an Exclude.

## Fifteen more, offered 2026-12-09 (none built; order = Claude's suggestion)
125. [ ] **Status page on the NAS** (M, item 111): one HTML file after each sync, readable on a phone.
126. [x] (14.8.1) **Get the other device's save now** (S, item 113), also as a line in the gaming-mode menu.
127. [x] (14.8.1) **Recover an unfinished session** (S, item 112).
128. [~] 🤖 ✅ (15.9.29, `look_at_page`, `save_mark`, `tests/test_list_marks.py`) **Status marks in the game list** (S-M, item 114).
129. [~] 🤖 ✍️ (already built: 14.8.12) (14.8.1: in gaming mode, one game at a time; the desktop menu still meets them during Sync all) **Conflict inbox** (M, item 115): needed for gaming mode, where a conflict can only be listed.
130. [x] (14.8.1, RECENT GAMES) **Gaming mode: pick a game** (M): recent games in the big menu with Back up now / Get the other device's save.
131. [x] (14.8.1, steps 1-4 of the plan for single-file saves) **RomM step 1** (M, `docs/ROMM_PLAN.md`): pair, `romm status`, read only.
132. [~] 🤖 ~ (15.7.0 on the PC: the watcher finishes the upload, up to 30 minutes; 15.8.0 on the Deck: the timer, up to 45) **Big saves keep uploading** (M, items 82 / 124): Zelda Tears of the Kingdom's 666 files time out today.
133. [ ] **Group normal games too** (S): `layout` option to group by Platform (Steam, Recomp, ...), since 205 folders stay
       in the root after the emulator grouping.
134. [~] 🤖 ✍️ (repeat of 310) **"Save folder moved?" helper** (M, item 116).
135. [ ] **First-run setup wizard** (M, item 117), including pairing the first share.
136. [~] 🤖 ✍️ (repeat of 118) **Compress old versions** (M, item 118), off by default.
137. [~] 🤖 ✍️ (repeat of 120) **EmuDeck presets** (M, item 120).
138. [ ] **Per-game notes** (S, rest of item 46).
139. [ ] **RetroAchievements** (M, outside service: needs the user's RA user name and web API key): show a game's
       achievement progress in Details and on the status page. It reads from RetroAchievements only; it does not sync
       saves. To decide with the user what they want from it before building.

## From the user, 2026-12-09 (afternoon)
140. [x] **RomM: saves made of several files** (M) — built in 14.8.6: a folder save goes to RomM as one zip (built the
       same way every time, so the fingerprint is stable), unpacked on fetch after a backup; a zip that would write
       outside the save folder is refused. RomM's own player cannot use these zips (a safe copy only). The user links
       them with `romm link --all` (TESTING 12.5).
141. [x] **RomM: keep it from going stale without typing** (S) — built in 14.8.6: Settings item 21 `RommAutoSync`
       (default off) syncs linked games after Sync all, and before and after a Steam launch; both-changed and GONE HERE
       are only logged. Also new: GONE HERE (a save synced before and deleted here is never fetched back by itself).
142. [x] (applied on the NAS 2026-12-09 14:36 by the user, running layout --apply on the Deck after it ran 14.8.6) **One `_GameSaveManager` folder on the NAS** (M) — built in 14.8.6 (`nas_dir`, `layout --apply` moves the three
       folders once every device reports 14.8.6; `--undo` puts them back). NOT applied yet: waits for the Deck to run
       14.8.6 (TESTING 15.5-15.7). The grouped game folders were applied on 2026-12-09.
143. [~] **Split `shared_card_1`** (M-L) — the user says (2026-12-09) they split it by hand into one card per game,
       keeping the newest; build only if wanted later: list the saves on a shared DuckStation card (PS1 card format: 15 blocks with game
       codes) and copy each game's blocks to its own card. Read-only listing first; until then DuckStation's Memory Card
       Editor does it by hand.
144. [~] Notes from the user for RomM links: `SLUS-01235_1` is Rayman 2's card (link it by hand: own slot);
       `01008F701C074000` is Sonic Superstars (not needed, played on PC); `GKLE` (rotksave) is The Lord of the Rings: The
       Return of the King (user confirmed 2026-12-09; in `GAMECUBE_CODES` since 14.8.6). The user links these by hand
       (TESTING 12.6).
145. [~] 🤖 ✅ (15.9.12: Smash N64 and Sonic 4 ep1 are filled again by Sync all; ep2: its save is in the version of 2026-10-19 on the NAS, the user decides) **Audit 2026-12-09: no saves lost.** 29 empty NAS `Current` folders: 26 created July-September 2026 and never
       filled (no record, no versions; the save folder on the PC is empty or missing), and Smash N64 / Sonic 4 ep1 / ep2
       (emptied 2026-10-19; `repair --fix` refills the first two). Folders no game uses: the old `zEmu_*` whole-emulator
       backups (kept), and BloonsTD6, Braid, Blue Prince, PEAK, Sifu (in no Games.json copy since 2026-10-29). The 14 PS2
       games have no NAS folder until their first backup. The user tidies empty folders by hand (decided 2026-12-09, so
       nothing is deleted by mistake): list and advice in TESTING section 3b (only Blue Prince, PEAK, Sifu are worth
       deleting; the others belong to games still in Games.json and would be made again).

## Fifty more, offered 2026-12-09 evening (Claude's list; [x] = built in 14.8.7 / 14.8.8, the rest not agreed yet)
Grouped by what they help with; S/M/L = size. None of these repeat items 1-145.

### Finding problems before they cost a save
146. [~] 🤖 ✅ (15.2.0: `doctor` = health, which already checked most of it; added program files, Python, PC watcher, RomM) **`doctor` command** (S): one screen that checks the program files, Python version, NAS read/write, RomM %%t 13h.2%%
       answer, clock and free space, and says what to do for each problem.
147. [x] (14.8.7) **Two games share one save folder** (S): Status lists games whose save folders on this device are the
       same or one inside the other (the Pokopia case, item 98), because each backs up the other's files.
148. [x] (14.8.7) **Saves here that were never backed up** (S): Status lists games whose save folder has files on
       this device but no backup on the NAS or locally.
149. [x] (14.8.7) **`folders` report** (S, read only): backup folders that no game uses and empty `Current` folders,
       NAS and local, so TESTING 3b can be redone at any time without Claude deleting anything.
150. [x] (14.8.8) **NAS write test before Sync all** (S): write and remove a small test file first, so a share that has become
       read-only is reported once instead of failing game by game.
151. [x] (14.8.7) **NAS speed in Status** (S): time one small read; "slow" over 500 ms explains slow syncs on the Deck's Wi-Fi.
152. [~] 🤖 ✅ (15.2.0, in the health check) **Steam account changed** (S): warn when the Steam user folder in use differs from the one the paths were made
       for (a new account would make every Steam game look empty).
153. [x] (14.8.8) **Save grew unusually** (S): like the shrink warning, but for a save that is suddenly ten times bigger
       (screenshots or a crash dump inside the save folder).
154. [x] (14.8.7) **Friendly message on an old Python** (S, item 33): one line naming the Python version needed,
       instead of a traceback.
155. [~] 🤖 ✅ (15.2.0; the backup after it already does nothing when nothing changed) **Short sessions** (S): a launch that ends within 15 seconds is marked "probably crashed" in the play history %%t 13h.10%%
       and the backup after it is skipped when nothing changed.
156. [x] (14.8.8) **Restore drill** (S): pick one random game, unpack its newest NAS version into a temporary folder and compare
       it with its record: proves the backups can really be restored.

### RomM
157. [x] (14.8.7) **Last automatic RomM sync in Status** (S): when it ran and what it did ("2 sent", "RomM not
       reachable"), so automatic sync is not invisible.
158. [x] (14.8.7) **Unlink every GONE HERE card at once** (S): `romm unlink --gone`, after a yes, for saves deleted
       on purpose (the five merged PS1 cards). The RomM copies stay on RomM.
159. [x] (14.8.8) **RomM slot age in `romm list`** (S): show when RomM's copy was last changed next to the local date.
160. [x] (14.8.8) **Dated copy of RomM.json before link changes** (S): kept locally only (never on the NAS).
161. [x] (14.8.8) **RomM: link by platform** (S): `romm link --platform psx` links only that platform's games.
162. [x] (14.8.8) **RomM: warn when RomM's copy is much older** (S): before a fetch, say how many days older RomM's copy is.

### Everyday use
163. [~] 🤖 ✅ (15.2.0) **Type part of a name to jump** (S): in the game list, typing letters jumps to the first matching game.
164. [~] 🤖 ✅ (15.2.0: Z) **Repeat last action** (S): one key in the main menu that runs the last command again.
165. [x] (14.8.8) **`search <text>`** (S): find a game by part of its name, title ID or game code across Games.json,
       SwitchTitles, RomM links and the backup folders.
166. [~] (15.2.0: the main menu; the other menus say enough on their own lines) **`?` on any menu** (S): a short help text for each item, from the same table as the menu.
167. [x] (14.8.7) **`log` command** (S): the last problem lines of the program log (`--all` for every line), so a
       failure can be read without opening the Logs folder.
168. [~] 🤖 ✅ (15.2.0) **`status --json`** (S): the same facts for scripts, a Decky plugin or the NAS status page. %%t 13h.4%%
169. [x] (14.8.8) **Weekly play report** (S): `playtime --week` / `--month`.
170. [x] (14.8.8) **Pinned versions list** (S): every pinned version of every game in one list.
171. [ ] **Dates in your own format** (S): one setting for day/month order and 12/24 hours.
172. [~] 🤖 ✅ (15.2.0) **Safe start** (S): `--safe` starts with no NAS, no RomM and no shared-settings merge, for when something hangs. %%t 13h.8%%

### Backups and space
173. [x] (14.8.8) **Exclude suggestions** (S): `testrules` points out large files that look like logs, shader caches or crash
       dumps and offers the Exclude line to add.
174. [x] (14.8.8) **Space per version** (S): `space --versions` shows which kept versions are biggest.
175. [ ] **Keep fewer versions of untouched games** (M, setting): games not played for a year keep only 3 versions.
176. [ ] **Checksum list on the NAS** (S): one text file per backup root listing each Current file's hash, readable
       by other tools.
177. [x] (14.8.8) **Archive reminder** (S): list games not played for over a year, as candidates for item 16 (archive).
178. [~] 🤖 ✍️ (already there: `versions <game>` names the device of every version; found 2026-12-13) **Backup history per device** (S): which device made each of the last ten backups of a game.

### Emulators
179. [~] 🤖 ✍️ (already there: `switch` lists unnamed title IDs and names them; found 2026-12-13) **Switch titles with no name** (S): list title IDs that have saves but no SwitchTitles name, with the command
       to name them.
180. [~] 🤖 ✅ (15.9.0) **DuckStation card mode check** (S): warn when one device uses per-game cards and the other a shared card.
181. [ ] **PCSX2 Folder card vs file card** (M): warn when the PC and the Deck use different PCSX2 card types for the
       same game.
182. [~] 🤖 ✍️ (repeat of 59) **Emulator update notice** (S): record the emulator's version at each backup and say so when it changes.
183. [~] 🤖 ✅ (15.9.0) **Dolphin region check** (S): warn when a GameCube save is under USA on one device and EUR on the other.

### Devices and NAS
184. [x] (14.8.8) **`devices` command** (S): each device, its version, when it last synced and when it last backed up.
185. [~] 🤖 ✅ (15.2.0) **Deck lagging warning at start** (S): the PC says so once at start when the Deck is two or more versions
       behind.
186. [x] (14.8.8) **Read-only share on the Deck** (S): detect a NAS mounted read-only and say how to remount.
187. [x] (15.2.0) **Startup timing** (S): `--timing` prints how long each start step took (shared merge, NAS check, RomM). %%t 13h.9%%
188. [~] 🤖 ✅ (15.2.0) **Remove `NasConnect.bat` from the program list** (S, item 91): it is listed but exists nowhere (behaviour
       unchanged, the missing-file notice goes away).

### Safety of the program itself
189. [x] (14.8.7) **Test that menu numbers never move** (S): a check that the Settings list keeps its first 21 keys
       in order (the "append, never insert" rule).
190. [x] (14.8.8) **Test every command's `-h`** (S): each command prints its help without crashing.
191. [x] (14.8.8) **Command reference** (S): generate `docs/COMMANDS.md` from the command-line definitions.
192. [x] (14.8.8) **Upgrade dry run** (S): `upgrade --check <zip>` lists what would change without installing.
193. [~] 🤖 ✍️ (already built: 14.7.3) **Rollback command** (S): put back the previous program version from `Backups/Program versions`.
194. [x] (14.8.8) **Crash report hint** (S): after a crash, the next start offers to write the support bundle.
195. [x] (14.8.8) **Free-space check before a restore** (S, items 67 / 105): refuse a restore that would not fit.

Also fixed in 14.8.7 (found while installing it): with the program folders together in `_GameSaveManager\`, sharing
settings wrote `version.json` into `_GameSaveManager\_GameSaveManager settings\` (the 14.8.6 bug); the stray folder
holds only two `version.json` files and the user may delete it by hand.


## From the user, 2026-12-10 (built in 14.8.9)
196. [x] (14.8.9) **Gaming mode redraws in place**; long lists show a window; after an action a SUMMARY + pager page.
197. [x] (14.8.9) **More gaming-mode options**: ALL GAMES, restore a version, undo, RomM sync (all / one game),
       switches for RomM auto sync and Holiday mode, DEVICES, RESTORE DRILL.
198. [x] (14.8.9) **RomM auto sync after any backup** (Backup all, one game, gaming-mode Back up now).
199. [x] (14.8.9) **Logs on the NAS**: `_GameSaveManager/logs/<device>/`, last month, at program end.
200. [x] (14.8.9) **Layout file in `_GameSaveManager/layout.json`** (the user's tidy-up; file moved 2026-12-10).

## UI / UX ideas offered 2026-12-10 (not agreed)
201. [ ] **Desktop menu redraws in place too** (S-M): the same clear-and-redraw for the numbered menu, with the last
       result kept on screen until the next choice.
202. [~] (15.2.0: [NEEDS YOU]; the NAS marks would need a NAS read per game in every list) **Status marks in the game list** (S-M, item 128): in step / waiting / newer on the NAS / both changed.
203. [~] 🤖 ✍️ (repeat of 9) **Notifications in gaming mode** (M, item 9): a Steam-overlay-friendly result after a launch backup.
204. [~] 🤖 ✅ (15.2.0, item 163) **Typed search in the desktop game list** (S, item 163).
205. [~] (15.2.0: the health check / doctor) **Colour for problems** (S): red/yellow lines on screens that support it; plain text in logs.
206. [~] (15.2.0: waiting uploads and NEEDS YOU, in More tools > Status; the others need you anyway) **One "Fix it" choice per problem in Status** (M): e.g. "waiting uploads - send now?", "read-only NAS - how".
207. [~] 🤖 ✍️ (already built: 15.3.1) **Gaming mode on the PC with a controller** (M): XInput reading on Windows (today: keyboard only there).


## Review 2026-12-10 (performance, security, bugs) — fixed in 14.8.10 unless marked open
208. [x] Start: `newest_time` looked at every file twice (9,500 files); now one `os.scandir` pass, skipped with one candidate.
209. [x] Status: NAS records read 8 at a time; the ~3 s write test moved to Sync all only.
210. [x] Typed codes / tokens / passwords hidden in the program log (it is copied to the NAS since 14.8.9).
211. [x] Upgrade's temporary folder removed at exit.
212. [ ] **RomM over plain http** (S, user's choice): the token crosses the home network unencrypted; RomM behind
       https (reverse proxy on the NAS) would fix it. Nothing to change in the program.
213. [~] 🤖 ✅ (15.9.7: 11,163 questions became 668 for 300 games with 8 versions; before a game 16 became 9, after it 37 became 9) **Sync all preview / pre-launch speed** (M): dominated by NAS waits (8-10 s for ~320 games, already 8 at a
       time); a per-device "nothing changed since" index on the NAS would cut most reads.
214. [x] (cause given by the user: they were copying files to the NAS at the time) **NAS was very slow during the review** (03:00-03:15: the same Status took 3 s, then 25-166 s): something else
       was using the NAS (Deck sync, scrub, snapshot?). Worth a look in DSM Resource Monitor if it happens again.


## Bug reported by the user, 2026-12-10 — triage later (the user's wish)
215. [x] (cause found 2026-12-11 from the Deck's logs; 14.8.12 makes it visible and settles it) **Donkey Kong Country Tropical Freeze: the Deck's save did not reach the PC** (bug, high). Cause: a conflict (both devices had a save the other never saw) left alone by every Sync all on both devices since 2026-12-09, and the Deck's Steam shortcut does not use the launch option (no Launch log), so closing the game backs nothing up. On the PC, game menu
       14 said "This device already has the same save as the NAS". Read-only findings (03:30): NAS
       `Emu\Switch\Switch - Donkey Kong Country Tropical Freeze\Current` was written by the PC on 2026-12-09 01:56
       (Ryujinx `...\bis\user\save\0000000000000017\0`, `save.bin` 262,144 bytes, dated 10/08/26) and equals the PC's
       save; no Versions; the local copy is the same; no other NAS folder named after the game or title
       `0100C1F0051B6000` (search to depth 4; whole-emulator copies deeper were not searched). `Switch - 0100C1F0141AA000`
       is another title (PC yuzu, 2023). So the Deck did not back DKC up under this name: likely inside a whole-emulator
       copy (`zEmu_Switch - ...`), or its DKC entry / Switch source on the Deck points elsewhere, or the Deck has no
       per-title entry for it. Next: `whereis` on the Deck (14.8.11), the Deck's logs in `_GameSaveManager\logs\Deck`
       (after it runs 14.8.9+), and the Deck's Switch source keys in Games.json. The user also tried Restore but still
       had the old PC save. Built for this: `whereis` (14.8.11).


## From the user, 2026-12-11 (built in 14.8.12 unless marked open)
216. [x] **Zelda Echoes of Wisdom backup crash on the Deck** (`IsADirectoryError` slot00.part -> slot00): the Deck's save
       has `slot00..05` as files, the shared copy (PC, Ryujinx `...\0000000000000003\0`) has `slot00/file00..` folders.
       14.8.12: clash detected, Deck's save kept as a pinned ConflictCopy, shared copy untouched; make_room for the swap
       once you choose. OPEN for the user: which Zelda save is the real one (Deck files 30/04/26, PC 04/06/26; the Deck's
       Ryujinx folder `0000000000000006` might be another version or title). Left on the NAS by the crashes (not
       removed by Claude): `.push-in-progress.json` in the Zelda folder, `Current\slot00.part`, five extra `__PC`
       versions from 2026-12-10/11.
217. [x] **Conflicts in plain sight**: NEEDS YOU in both menus, X to choose, asked right after gaming-mode Sync all.
218. [x] **Gaming mode UPDATE item.**
219. [x] **Menus grouped** (same letters and numbers).
220. [ ] **Deck shortcuts without the launch option** (user action, TESTING 13c.8): `steamsetup` on the Deck; also
       item 81 (Steam ROM Manager / EmuDeck shortcuts).
221. [x] (2026-12-22, answered: KEEP THIS DEVICE'S SAVE was chosen on the Deck on 2026-12-09, which sets the base on purpose; its uploads then failed on the slot00 clash) **Why did the Deck believe Zelda was in step?** Its base equalled the NAS digest while its files differ (a
       backup went ahead instead of reporting a conflict). Find which path set that base (first sync / adopt?).

222. [x] (14.8.13) **Steam setup by game or by group** (user, 2026-12-11): first question Enter = all / S = one game /
       G = a group with counts (Platform from Games.json: Cracked, Recomp, Emulators, Steam, Ubisoft ...; Emulator the
       shortcut starts; Category); `steamsetup --group <words>`. Per device as before (each device writes its own
       launch line). Not tried against the real shortcuts.vdf by Claude (the test uses a synthetic file and stand-ins
       for closing Steam).

223. [x] (14.8.14) **Steam setup: only chosen shortcuts** (user, 2026-12-11): D = only the ones already set up, P = pick by
       number (with S = one game and G = a group from 14.8.13).
224. [x] (14.8.14) **Icon and Steam library pictures** (user): `artwork.py` (cover 600x900, wide 920x430, hero 1920x620,
       logo 1280x360, icon 256 + .ico), designed as HTML and rendered with Edge headless on the PC (no download, no
       new library). `artwork` puts them on the Game Save Manager Steam shortcut (adds one if missing; grid files
       `<appid>p.png`, `<appid>.png`, `_hero`, `_logo`, `_icon`), Windows desktop + Start-menu shortcuts (made on the
       PC 2026-12-11), Deck desktop icon. Steam part not run by Claude (it closes Steam): TESTING 13c.13 / 13c.14.

225. [x] (14.8.15) **artwork / Steam setup used every Steam profile** (user, 2026-12-11): the 14.8.14 run at 13:03 added
       the Game Save Manager shortcut + pictures to all 7 `userdata` folders on the PC (6 profiles + `Res2 Backup`).
       Now only the last logged-in profile; `artwork --what remove-others` takes it out again (user runs it: closes
       Steam). Not removed by Claude.
226. [x] (14.8.15) **No icon on the desktop shortcut / in Steam**: the .ico held only a 256 px PNG; now 16/32/48 BMP + 256.
227. [x] (14.8.15) **Gaming mode: bigger text, compact lists, LAST RESULT, "Updated" note.** The "error" the user saw
       during the gaming-mode update to 14.8.14 is not in the Deck's logs (the update itself succeeded at 13:00:27);
       from 14.8.15 the results page is kept and can be read again.

228. [x] (14.8.16) **Gaming mode must fit without scrolling** (user, 2026-12-12): window measured, text size from that, no
       line wraps; folders; A-Z groups; results on one page.
229. [x] (14.8.16) **Gaming mode had fewer features than the desktop** (user): see CHANGES. Still desktop only, because they
       need typing or close Steam: Steam setup, Add a game, My IDs, search by typing, linking RomM games, naming titles,
       comparing two versions, auto-categories.
230. [x] (2026-12-12) **Testing checked from the logs** (user): `tools/check_testing.py`, `docs/testing_checks.json`,
       `docs/TEST_RESULTS.json`, skill `.claude/skills/check-testing`. First run: 24 of 52 steps proved, 1 failed.
231. [x] (14.8.17 the watcher, 14.8.18 so that it starts on the Deck; agreed by the user 2026-12-12; proven on the Deck 2026-12-12 02:19) **BUG: closing a game in gaming mode backs nothing up.** All three Donkey Kong
       launches on the Deck (2026-12-11 11:39, 11:44, 11:47) have a START and "will be backed up after the game", then
       nothing: no "Command finished", no END. Steam's "Exit game" ends the whole process tree, the save manager
       included. Second effect: the "playing on this device" flag stays for 5 minutes, so the PC warns about playing on both (that was
       the "conflict" at every PC start). Proposed: `launch` starts a small watcher outside Steam's process tree
       (`systemd-run --user`, else a new session) that waits for the game to end, then does the backup an unfinished
       session gets today (`back_up_unfinished`) and clears the flag. Unknown: whether Steam sends a signal first
       (SIGTERM could be caught) - the watcher does not depend on it.

232. [~] 🤖 ✅ (15.2.0, not installed) **launchgroup has the same weakness** (S): a whole group started from Steam on the Deck (`cmd_launchgroup`) has no %%t 13h.1%%
       watcher and no lock, so Exit game skips its backup too. Only if the user uses it there.
233. [x] **Testing checker for other projects** (2026-12-12): personal skill `/setup-testing-check` (`~/.claude/skills/`): asks
       where a project's logs are, then makes that project its own `/check-testing` (the user's idea). Not in this repository.

234. [x] (2026-12-12: Lichii added, SwitchUnify on) **Donkey Kong does not reach Lichii on the PC** (user, 2026-12-12; causes shown, fix waits for their yes). Two causes:
       (a) Lichii's NAND (`D:\Games\z Emulators\Switch\Settings\NAND\user\save\0000000000000000\D0880A45...C288`) is in no
       Switch source of Games.json; (b) even a known emulator is not updated, because `SwitchUnify` is false (only the copy
       played last is synced). Dry run with Lichii added: 60 -> 65 Switch games, and for four games Lichii's copy would
       become the newest at once: Zelda Echoes of Wisdom (Lichii 10/08/26 19:42, Ryujinx 04/06/26), Metroid Dread, Paper
       Mario TTYD, 0100453019AA8000 (Ryujinx has an empty folder for those three). Proposed: add Lichii, and a per-game
       switch "keep all emulators in step" (first Donkey Kong) instead of `SwitchUnify` for everything
       (docs/SWITCH_UNIFY_PLAN.md).
235. [x] (2026-12-12: taken out, put into the Arceus save; the user tests it) **Donkey Kong's save holds another game's files** (found 2026-12-12, nothing removed): `main` (1,273,310 bytes) and
       `main2` (8 bytes), the names and exact size of a Pokemon Legends: Arceus save (01001F5010DFA000), with other content
       than the Arceus save on the PC. They were in the Deck's Ryujinx folder `000000000000000f/0`, dated 19/10/26 20:55,
       before this program first backed it up (09/12/26 14:19), with a `save.dat` from 2022; most likely a hand or script
       copy that merged folders. They went to the NAS and the PC with Donkey Kong. Harmless for Donkey Kong so far, but do not
       copy them on to more emulators. Ask: is that Arceus progress wanted? Then take them out of the Donkey Kong save
       (they stay in its older Versions).

236. [~] (PC, NAS and all four emulators repaired 2026-12-12, see DATA_CHANGES; the Deck fetches them after its update) **Switch saves mixed up on the Deck, and spread by Sync all** (found 2026-12-12, read only; blocks TODO 234). The Deck's
       Ryujinx folders already held other games' files before this program first saw them (2026-12-09 14:19; the Donkey Kong
       ones are dated 19/10/26). Folder -> game matching (ExtraData0) is right, the contents are not. "Newest date wins" took them to the PC:
       - Super Mario RPG: NAS + PC (yuzu NAND = Eden / Suyu) hold Link's Awakening files. Good copy: the user's folder.
       - Extra files of another game: Link's Awakening (customGameData*.json), Xenoblade 2 (hs_save_data), Donkey Kong
         (main, main2 = Legends: Arceus), Smash in Eden / Lichii (Fire Emblem Engage files), Rabbids Sparks (Save0.sav).
       - Zelda Echoes: the Deck's "save" is Fire Emblem Three Houses + Pokemon BDSP (SaveData.bin), no Zelda slots. Its
         upload at 02:55 tonight overwrote part of the shared copy before it failed (NAS Current = mix; Versions are good).
       The PC's earlier copies are in Versions (`...__PC`, `...__PC__PreRestore`). The user's own consolidated saves:
       `C:\Users\chris\Downloads\Game Save Manager\Switch Most Updated` (15 folders; .txt / .lnk files in them are notes).
237. [x] (14.8.19) **Program gaps behind 236**: (a) `push_to_nas` (local backup -> NAS, also in Sync all) has no layout / conflict check, only
       `backup_one_game` has (Zelda 02:55); (b) nothing notices that a save shares no file name with the game's earlier
       saves; (c) `keep_copies_in_step` / `newest_time` / `list_files` treat `ExtraData0/1` inside a yuzu-family title folder
       as save files: it would copy them into Ryujinx and delete them in Lichii. All three before `SwitchUnify` goes on.
       User decision 2026-12-12: unify on for every Switch game, Lichii added, Arceus files into the Arceus save.

238. [x] (2026-12-12 04:13, chosen by the user: Deck / Eden / Deck) **Three Switch games held back from unify** (`SwitchUnifyHold`), the copies differ and the dates do not decide: Super Mario
       Party Jamboree (Ryujinx = Deck, May 2026 / Lichii, August 2026), Zelda Tears of the Kingdom (Ryujinx = Deck, July 2023 /
       Eden, August 2023 / Lichii, August 2026), 01004AD014BF0000 (Eden = Deck, December 2022 / Lichii, October 2023). Ask
       the user, put the chosen one everywhere, take the ID off the list.
239. [~] 🤖 ✅ (2026-12-13, `tools/release.py`) **Build step must stop on a failed test** (Claude): 14.8.19 was first installed with two failing tests, because the steps
       were chained with `grep -v`. One script (tests, build, install, compare, tests) that stops at the first failure.

240. [x] (14.8.20) **Sync all says "uploaded" when the upload was refused, and the device stays stuck** (found 2026-12-12).
       Deck, Zelda Echoes: its base equals the NAS copy, but its game folder holds an empty save, so `analyze_for_pull` says
       `local_ahead`; `push_to_nas` rightly answers `stale_local`; Sync all still lists it as uploaded and never asks, and
       `pull_now` refuses too. After playing there, the new game would count as newer work and go over the good one.
       Fix: `stale_local` becomes a conflict (asked in Sync all, shown in NEEDS YOU) and `pull_now` offers the choice.

241. [x] (14.8.21; not yet seen on the Deck: its log lines `RYUJINX <game>: Ryujinx uses folder ...` tell) **Two Ryujinx folders for one game: the manager takes the one with the newest file date, not the one Ryujinx uses** (found
       2026-12-12, cause shown to the user, waits for a yes). On the Deck: Zelda Echoes (the furthest save is in `...5a`, listed under "other
       saves"), Donkey Kong, Three Houses, Engage, both Mario + Rabbids. Fix: read Ryujinx's own index
       `bis/system/save/8000000000000000/0|1/imkvdb.arc` (header IMKV, count at 8, entries IMEN + key size + value size; key: title ID at 0,
       user at 8, type at 0x20; value: save ID at 0) - checked on the PC: all 55 entries match the folders. Fall back to the date without it.
242. [x] (2026-12-12 18:20, confirmed by the user) **Zelda Echoes: put the furthest save everywhere** (started September 2024, last saved 2024-11-13, 11 hearts): copied for the user into
       `Settings\NAND\...\01008CF01BAAC000\Zelda Echos Save Folders to check furthes`; the user loads it and says if it is the one. Then: clear the two
       test folders out of that save folder (ask), put the save in every emulator and on the NAS. Safe copy: `Backups/Zelda Echoes found on the Deck (2024-11-13)`.

243. [~] 🤖 ✍️ (already built: 15.5.0) **The furthest save of every Switch game** (user, 2026-12-12). `D:\NAS\emu saves\ryujinx\save` is an old copy of the Deck's Ryujinx. Read from
       the files: Kirby 01004D300C5AE000 there 8% (folder `...1c`), in use 2%; Mario + Rabbids Kingdom Battle there 22 chapters (`...16`), in use 1;
       Metroid Dread 010093801237C000 there 11 hours, last area (`...0a`), in use a blank start. Done 2026-12-12 18:47 for these three
       (the user still loads them). Pokemon Scarlet: there `main` is of 2023-05-03 (`...2f`), in use 2023-03-25: the user looks.
       Not readable yet: Link's Awakening (3 different runs), Mario Party Jamboree, Sparks of Hope (in use is the later one), Mario Kart, Smash.
       In use is the furthest: Donkey Kong, Three Houses, Engage, Tears of the Kingdom, DREDGE (same), Xenoblade 2.

244. [x] (15.0.0) **Recomps share the Switch save** (user asked 2026-12-12 whether it can; design offered, waits for a yes). A recomp's save folder as one more copy
       of a Switch game, per title. Xenoblade 2: `D:\Quiver Launcher\Ports\Switch\Xenoblade Chronicles 2\profile\save\<user>`: began as the emulators'
       save, `bf2savefile.sav` grew 1144480 -> 1207696 bytes and was played on to 2026-11-16, so it is NOT known whether the emulators load it back: test
       that first. OpenSmash: `OpenSmash\save\<user>\save_data` (written by 13.0.5; the emulators' by 13.0.0). FE3HRecomp `save/`, ReTri `save/` (both empty yet).
245. [x] (15.0.0) **`RYUJINX` log lines are lost** (Claude): `ryujinx_folders_changed` runs while Games.json is loaded, before the program log is open. Seen on the
       Deck 2026-12-12 19:01: two games in NEEDS YOU (Xenoblade 2, 01004AD014BF0000), no line saying which folders.
246. [~] 🤖 ✍️ (repeat of 243) **Where Switch saves are kept** (search only here): emulators' `save` folders (Ryujinx, `Settings\NAND`, yuzu, Citron old, Citron-Nightly),
       `Settings\Save Data`, old `eden` / `eglantine` NANDs in AppData, `D:\NAS\emu saves\ryujinx\save` and `...\yuzu`, NAS `Emu\Switch` and
       `Emu\Whole emulators\zEmu_Switch - *`, local `D:\Games\Crack Games\Crack Saves\Emu` (copies of the NAS ones).
       Read 2026-12-12: Scarlet 2 hours in every copy; Sparks of Hope 84 minutes = in use; Link's Awakening in use is the furthest of three early runs;
       Wonder: one save only, in use. Mario Kart: the copy of November 2023 differs both ways, put in `Testing\Saves to try`.

247. [x] (2026-12-12 20:01, in place; the user still looks at the cups) **Mario Kart 8: the save with the most cups** (user). Read from `userdata.dat` (trophies 0x710, stars 0x610, one byte a cup: 3 gold, 2 silver, 1 bronze;
       worked out from 13 different saves, not documented anywhere): November 2023 = 21 gold (`D:\NAS\emu saves\yuzu`, also the old `eden` NAND),
       in use = 18 gold, all others 0 to 4. The user loads the 2023 one (`Testing\Saves to try`) and says which is kept.

248. [~] 🤖 ✍️ (repeat of 252) **Recomp links, what was found 2026-12-12** (for 244). Xenoblade 2: works recomp -> Lichii (the user loaded it). Pokopia: Recompia
       `D:\Quiver Launcher\Ports\Switch 2\PokopiaRecomp\save\account\<user>` is byte for byte Lichii's `0400A3A01EE4C000` (7 November). The save really in use is in
       `...\PokopiaRecomp\account\<user>` (no `save\`): 12 December, `STGDAT01.BIN` 3443400 bytes; copy in `Backups/Pokopia recomp save 2026-12-12`.
       Fortune's Weave: `...\FireEmblemFortunesWeave-FefwRecomp\save\account\<user>` has the same files and header as Lichii's `04007EF01F8AE000`, and is
       further (16 November against 7 November): test it in Lichii first. Each recomp has a `<user>.meta` beside the folder: never touch it.
       The user keeps Quiver's cloud saves off.

249. [ ] **Other emulators: saves in more than one place** (read 2026-12-12, nothing changed; the user decides). Old copy = `D:\NAS\emu saves`.
       - Wii U: Cemu is NOT in the manager. In use (`AppData\Roaming\Cemu\mlc01`) practically no saves; old copy 60 files in 5 games (2021-2022).
       - PS3: two RPCS3 save folders (`z Emulators\PS3 - RPCS3`, backed up; `Recomp2\Apps\Emu\RPCS3 - PS3 Emu`, not), same size and date now. The old copy
         has 66 save folders, in use 35; most of the missing ones are BLUS30903-APPDATA16 and up (January-February 2024).
       - PS4: two ShadPS4 save folders the same way, same size and date now.
       - 3DS: Citra and Azahar each have their own saves (7 games only in Azahar, 2 only in Citra, a few newer in Citra); both are backed up, not kept in step.
       - PS1: `Chicken Run (USA)_1.mcd` only in the old copy. PS2: two cards of February 2024 there. GC, Wii, PSP: one place each.
       - The Deck has a path only for DuckStation, PCSX2 and RetroArch (besides Switch).

250. [x] (15.0.0) **"Keep these folders in step" for anything, not only Switch** (user wants it for 3DS; the same thing is TODO 244 for recomps). One entry = one game, several
       folders; the rules of the Switch unify (newest wins, replaced copy in Versions, another game's save refused, ask when both changed).
       3DS: Citra and Azahar per title ID. Five titles differ now and need a choice first: 00030200, 00030700, 00053f00, 00132100, 00132500 (Citra newer,
       July 2026); 00030700 has a third, fuller version in the old copy (10 files).
251. [ ] **Handheld saves** (read 2026-12-12): 78 GB / GBA / DS / SNES / NES / Mega Drive games in RetroArch and on the iPhone (Manic Emu); 66 without a difference, 12 with
       different versions (Chrono Trigger, Crystal Clear, Golden Sun Dark Dawn, Ghost Trick, Minish Cap, Zelda, Pokemon Crystal, Sonic 3, Mario RPG, Mario World
       randomized, Fire Emblem, Apotris). RetroArch is backed up and shared with the Deck; the iPhone is not linked (TODO 108; its folder is read only).
       PS2: done, nothing to take from the old card. GC, Wii, PSP: one copy each, separate per game already; nothing to compare with.

252. [x] (15.0.0; 14 groups, 113 games on the PC) **Version 15: "keep in step" for everything** (user, 2026-12-12; holds 244, 248, 250). ON by default for each pair that was tested; built when the games with
       saves now are tested. One game = several folders (emulators, recomps), each with its own sub folder and files never to touch; newest wins, the replaced copy
       in Versions, another game's save refused, asked when both changed; runs at every backup, sync, fetch and launch through the manager. Manic Emu later.
       State of the pairs: Xenoblade 2, Fortune's Weave, Pokopia recomp -> Lichii loaded by the user; Ocarina Lichii -> Longshot loaded (its own import; byte for
       byte the same file, only slot 0 was imported; folder `%LOCALAPPDATA%\Longshot\data\profiles\default\saves\save\<user>`); Echoes Lichii -> ReTri (`save\save_0`)
       waits for the user.
       (2026-12-12 22:10: Echoes loads in ReTri; Longshot is portable now: `D:\Quiver Launcher\Ports\Switch 2\OoTRecomp-LongShot\Longshot\data\profiles\default\saves`;
       its save made in the recomp is in Lichii, waits for the user.) The other direction of the other pairs is not tested. Each pair needs ONE round trip.
       Checked in their GitHub pages and real files 2026-12-12. Same file as the emulator's: Dusklight, melee-pc, Melee Unlocked (`.gci`, Dolphin), Picori (`tmc.sav`, mGBA
       order, says so itself), Crash 1 / 2 and Syphon Filter 2 (131072-byte PS1 card), Bloodborne (CUSA00900/SPRJ0005 like ShadPS4), Super Mario World (2048-byte .srm).
       Import only: Sunshine (launcher takes a Dolphin `.gci`, keeps its own .dat / .stat). ZeldaWWHDRecomp takes a Cemu `cking.sav` folder. Not known: Banjo, Zelda64
       (raw N64 save data, byte order to check), Smash N64 (own 3036-byte file), Vandal Hearts, Syphon Filter 1 (no save yet).
       Recomps in the manager with an emulator twin, not tested: Dusklight (GC card, Dolphin), Crash 1 and 2, Syphon Filter 1 and 2, Vandal Hearts (PS1 cards),
       Super Mario World (SNES .srm), Banjo, Zelda64Recompiled, Smash N64 (N64), Sunshine, Melee (GC), Minish Cap / Picori (GBA), Bloodborne (ShadPS4).
253. [x] (2026-12-12 23:05) **Two manager entries point at Recompia's OLD save** (`Pokopia`: `...\PokopiaRecomp\save\account`, `Pokemon Pokopia Recomp`: `...\save`); the save in use is
       `...\PokopiaRecomp\account`. It is safe through Lichii's copy (the same today). Waits for the user's yes to correct Games.json (see 98).
254. [ ] **Furthest handheld / PSP / 3DS save** (read 2026-12-12 from inside the files; nothing changed). RetroArch furthest: Chrono Trigger (reads as 7:59 against 5:49 on
       the iPhone), Crystal Clear and Zelda 1 (iPhone blank), Minish Cap (3 hearts, 35 rupees, the September 2025 `.sav`, same on the iPhone), Mario World random (2).
       Same: Fire Emblem (chapter 12, about 6:41). No progress in any copy: Sonic 3. iPhone further: Golden Sun Dark Dawn (8046 bytes used against 296).
       Not readable: Ghost Trick, Mario RPG, Apotris. PSP: PC furthest (Daxter 6 %, 3 bugs, slot 2; iPhone 6 %, 2 bugs). iPhone 3DS saves: never further.
       3DS: Mario Kart 7 the old copy (7 ghosts, twice the data); Ultimate NES Remix practically the same; the user looks at Kid Icarus Uprising, Super Mario
       3D Land, Code Name S.T.E.A.M. in Citra and Azahar.

255. [x] 15.1.0 (built overnight 2026-12-13 and again 2026-12-14; one watcher installed as 15.2.1, started with Windows by the user; TESTING 13g) **The PC watcher.** Was planned: `docs/WATCHER_PLAN.md`, "Steps when the user says build it". It also holds the fix for
       recomps with their own launcher (Longshot, Recompia: `launch` may back up too early) and search names for games called by a number. a recomp or emulator opened outside the program is only noticed at the next backup, Sync all or launch through it: a small
       background watcher on the PC would do it at once (needs the user's yes: starts with Windows). Not linked yet: Banjo,
       Zelda64Recompiled, Smash N64, Sunshine (import only), Vandal Hearts, Syphon Filter 1 and 2 (no save), OpenSmash (newer game version), Wind Waker HD (not installed).
256. [x] (2026-12-13, written with a backup; the user tries them on the phone) **The iPhone was behind** in: Chrono Trigger, Crystal Clear, Zelda 1, Daxter, Majora's Mask 3D, Fire Emblem Fates, Ultimate NES Remix.

257. [ ] (the user knows main menu > L; for a recomp choose the `Switch - ...` entry) **Steam shortcuts that go past the manager** (2026-12-13): 10 of 763 on the PC start through it. The recomps and Lichii do not, so keep in step runs only at
       the next backup or Sync all. Set up the chosen ones (`O` > P; Steam restarts): Xenoblade 2 Recomp, Lichii Ocarina, Dusklight ... Wrong targets seen:
       "Fire Emblem: Fortune's Weave" (old folder, no exe there), "Twilight Princess Dusklight" (old Quiver). Waits for the user's list.
258. [ ] **Old save folders** (`Save folders.md`, about 2 GB): the user decides what may go; nothing is deleted by Claude.

259. [x] (2026-12-13) **No save left behind:** every Switch title found in any copy now has a save in use (18 added); the 15 games only the iPhone had are in RetroArch.
       Already furthest: PS1 (the PC's cards hold all slots of the iPhone's and more). Settled by the user: Ghost Trick and Dead Cells (0100646009FBE000) are played on PC now, SNES Mario RPG starts from scratch, Apotris has no progress.
       Not taken: Crash Bandicoot, Symphony of the Night, Rayman 2 and MGS VR of the iPhone (empty cards), N64 Ocarina of the iPhone (no save in it).

## Overnight review 2026-12-13 (Claude, read in the code; the user asked for 50 more; built one by one, newest state on each line)

### Reliability and safety of your saves
260. [~] 🤖 ✅ (15.2.0; also SwitchTitles.json and EmulatorTitles.json, written in place before) **Games.json is written without being forced to disk** (S): `edit_games_json` writes the temporary file and renames it, but without `fsync`
       (every other JSON file has it): after a power cut the new Games.json can be empty.
261. [~] 🤖 ✅ (15.2.0) **Copied save files are not forced to disk before the rename** (S): `copy_atomic` renames a `.part` that may still be in the cache.
262. [~] 🤖 ✅ (15.2.0) **A restore or fetch does not wait for the PC watcher's backup** (S): `apply_restore` and `post_game_backup` take no `save_turn`, so a
       restore by hand and the watcher's backup of the same game could run at once.
263. [~] 🤖 ✅ (15.2.0: `.gsm-part`, skipped by `list_files`; found with it: `remove_leftovers` deleted games' own old `.part` / `.tmp` files from Current, fixed by `is_our_temp`) **A `.part` left by a crash is backed up as if it were a save file** (S): `copy_atomic`'s temporary name ends in `.part`, which some games use
       themselves (Zelda's `slot00.part`), so it cannot simply be skipped: give the temporary file a name of its own and skip only that.
264. [x] (15.5.0) **Free space before a backup** (S): a backup that would fill the local disk or the NAS stops at once with a clear line (restore has it since 14.8.8).
265. [~] 🤖 ✅ (15.7.0; found with it: a save made during its own backup got a record of files that were never copied) **Check the copy of every backed-up file** (M): compare size (and for small files the hash) of Current with the save after a backup.
266. [ ] **Lock files of a launch that never ended** (S): `unfinished_sessions` offers them; also show their age and tidy ones older than 30 days.
267. [~] 🤖 ✅ (15.7.0, by the watcher's Windows name, else its process number) **The watcher's sign of life can stay behind after a power cut** (S): Status says "running" up to 4 minutes; use the mutex to tell for sure.
268. [ ] **Turn files on the NAS-free device** (S): `State/*.turn` are never removed; harmless, but `folders` could list and remove them when no program runs.
269. [~] 🤖 ✍️ (not needed: the watcher ends and starts itself when the program files changed, since 15.1.3) **Upgrade while the PC watcher runs** (S): stop it (stop file), install, start it again, instead of waiting for it to notice.
270. [~] 🤖 ✍️ (not needed: as 269, a rollback changes the same files) **Rollback also stops / restarts the PC watcher** (S).
271. [~] 🤖 ✅ (15.7.0) **A damaged meta.json** (S): one bad record stops nothing today, but say once per game which file is damaged and what to do.
272. [~] 🤖 ✅ (15.2.0) **Two programs edit Games.json at once** (S): `edit_games_json` takes `save_turn("settings")` so two menus never overwrite each other's change.
273. [~] 🤖 ✍️ (already built: 15.2.0) **Shared settings while the watcher reloads** (S): the watcher reads Games.json during a share; read only a complete file (size settled).
274. [~] 🤖 ✅ (15.7.0: named as a backup that hung) **Time limit for a hanging NAS during a backup by the watcher** (S): the child gets 30 minutes; log it as a problem with the game's name.
275. [~] 🤖 ✅ (15.9.22, `tools/random_days/together.py`: real processes side by side, two programs on each of two devices; found that two uploads could begin at once, `claim_upload`, `tests/test_same_moment.py`) **Test: a whole backup / restore cycle under the watcher** (M): two programs at once on made-up saves, nothing lost.

### Security and privacy
276. [~] 🤖 ✅ (15.7.0: a token with a line break came back in Python's message; the address is still shown, on your own screen and log only) **RomM token in memory dumps / logs** (S): make sure exceptions from `romm.Api` never print the token or the full address.
277. [x] (15.5.0) **Support bundle: also blank the RomM address and Steam ids** (S): `cmd_bundle` blanks user names and IP addresses, not host names or Steam ids.
278. [~] 🤖 ✅ (15.7.0, test only) **The notice text goes through PowerShell** (S): already passed by environment (safe); add a test that quotes and `$()` in a game name stay text.
279. [ ] **Startup shortcut points at the right python** (S): `pcwatch --status` names the Python and the program folder the shortcut uses.
280. [~] 🤖 ✅ (15.2.0, in `build_package.py`, which `release.py` uses) **Release script refuses a package with user data** (S): stop when the zip holds Games.json, MyIDs.json, RomM.json, State, Logs or Backups.
281. [~] 🤖 ✅ (15.2.0, `tests/test_public_repo.py`: program files and tests only; the documents name your user folder and Steam account, see the overnight report) **Public repository check** (S): a test that fails when a tracked file holds an IP address, a Steam id64 or a home folder path.
282. [ ] **Files written by the program are not world-writable on the Deck** (S): State and the logs get the user's own rights.

### Functionality
283. [ ] **PC watcher: a log-only week** (S, planned): `PcWatch: "log"` writes what it would do, nothing else.
284. [ ] **PC watcher in the gaming menu's PROGRAM folder** (S): status line (Windows only).
285. [~] 🤖 ✅ (15.7.0) **`pcwatch --status` shows the last five things it did** (S).
286. [~] 🤖 ✅ (15.9.1) **Watcher: games with no Process name** (M): offer to add one, from the running programs seen when the save changed.
287. [ ] **Backup after a recomp's own launcher** (S; checked on 2026-12-23: all 14 linked groups in Games.json have an entry or a Switch title that is backed up, so nothing is missing today): the recomps that have no entry of their own are listed in health as "only kept in step".
288. [~] 🤖 ✅ (15.9.17, `healthcheck.fix`, `tests/test_doctor_fix.py`) **`doctor --fix`** (M): the fixes Status offers, plus relinking Steam shortcuts after a move.
289. [ ] **Status --json for the Deck's Decky plugin** (S): the same facts in one file on the NAS after every Sync all.
290. [x] (15.5.0, as the comparison screen) **Restore preview in the game menu** (S): what would change (files added, replaced, removed) before a restore.
291. [ ] **Export / import one game's settings** (S): its Games.json entry as a small file, for the other device.
292. [~] 🤖 ✅ (15.9.1) **A "why" for each conflict** (S): NEEDS YOU says which device wrote which save and when.

### UI / UX
293. [~] 🤖 ✅ (15.9.26, `GAME_HELP`, `tests/test_game_help.py`; the game menu only: the lines of More tools say already what they do) **? on the game menu and More tools** (S): the main menu has it since 15.2.0.
294. [~] 🤖 ✅ (15.9.20, `in_colour`, `tests/test_status_colour.py`) **Colour in Status** (S): problem lines yellow / red on a screen, as in the health check.
295. [~] 🤖 ✅ (15.9.1) **Main menu: one line "everything OK" or the number of problems** (S): from the same facts as Status, without the NAS reads.
296. [~] 🤖 ✅ (15.9.21, `tools_like`, `tests/test_tools_search.py`) **Typed search also in More tools** (S): type part of a tool's name.
297. [~] 🤖 ✅ (15.9.26, `LAST_PICKED`, until the program ends) **Remember the last page of a game list** (S).
298. [~] 🤖 ✅ (15.7.0) **Clearer "nothing to do" after Sync all** (S): one summary line first.
299. [~] 🤖 ✍️ (repeat of 171) **Dates in one style everywhere** (S, item 171): the same day/month/year in menus, Status and Details.
300. [ ] **Help line for each setting** (S): the Settings list shows what each value means when chosen.
301. [~] 🤖 ✅ (15.9.1) **Confirm before leaving with backups waiting** (S): Q asks once when a backup waits for the NAS.

### Other
302. [x] (15.5.0) **Tests run in parallel** (M): the suite takes about 4 minutes; four at a time would make it about one.
303. [ ] **`tools/release.py --check`**: build and test, then say what Upgrade would change (`upgrade --check`) without installing.
304. [~] 🤖 ✅ (15.7.0, `tests/test_repo_docs.py`) **CHANGES.txt checked by a test** (S): every version's entry names its files, and every `PROGRAM_FILES` entry exists in the package.
305. [~] 🤖 ✅ (15.7.0, `tests/test_repo_docs.py`) **Commands doc in the test** (S): a test fails when `docs/COMMANDS.md` is older than the commands.
306. [~] 🤖 ✅ (15.9.34, only its first step: the safer Upgrade and rollback, `put_program_files`, `tests/test_safe_upgrade.py`; closed: splitting makes the file shorter but changes nothing for the user, and a missing part could stop the program from starting) **Split savemanager.py** (L): it has passed 12,000 lines; move status, menus and launch into their own files (the installer copies flat files).
307. [ ] **Type hints on the module interface `sm`** (M): what pcwatch, instep, healthcheck may use.
308. [ ] **One place for every State file name** (S): today each function builds its own path.
309. [~] 🤖 ✍️ (not needed now: December's program log is 0.2 MB after three weeks with the watcher) **Log rotation by size** (S): a month's program log can grow big with the watcher; start a second file past 10 MB.
310. [~] 🤖 ✅ (15.9.0) **Find and fix moved games** (M, 2026-12-15): Steam shortcuts, Games.json sources and `StepGroups` whose folder is gone, matched to the new place and asked
       one by one. `quiver --fix` found 2 of 14 moved games and offered `profile` instead of `save` for Lost Odyssey; it never looks at `StepGroups`.
       `steamsetup --relink` only fixes the path of Game Save Manager itself. See also 257 and 288.

## Ideas offered, not agreed
Restore preview of changes · shared memory-card handling for PS2/GC. (Sync summary pop-up on the Deck, scheduled
verify and "in use on another device" moved into the list above as items 9, 19 and 2.)

## Old roadmap (from the original specs; audit before treating as missing)
Search (partial/fuzzy/wildcard, ranking) · game organisation and categories (All, Pinned, Favourites, Hidden, Recently
Backed Up, custom) · per-platform paths · conflict policies (built) · Steam integration (built) · background backup ·
templates · import/export · category management · cloud-managed folders · junction recovery · NAS diagnostics.

## Dropped / already there
Wake-on-LAN (dropped). Version pruning exists (`VersionCount`, `VersionThinAfterDays`).
