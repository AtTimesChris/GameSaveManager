# To do — Game Save Manager 16.11

Planned and requested work. An item that is built, dropped or a repeat goes word for word to `docs/TODO_ARCHIVE.md` (search it for a number); never delete an unfinished one. Design evidence:
`docs/DESIGN_NOTES.md`. A listed item is not by itself an order to build it: the user chooses, by asking in a session or by marking it
for a night run. `[ ]` = open. `[~] 🤖 ✅` = built, Claude's tests pass. `[~] 🤖 ✍️` = already built, not needed, or a repeat of the item named.

## Open, best first (2026-12-27, after 16.0)
**Version 16.0 is built** [~] 🤖 ✅: a save on the other device in a minute, linked games together, the Decky panel, a hold for smaller saves, what happened, buttons for problems, side by side, timeline, new games, monthly proof,
play time together, a replaced device, the Deck's own update (off), shorter menus. The user's test: TESTING 13zs. It counts as proven when that works on their real Deck.
After it, to be chosen: emulators on the user's phone (all new formats can hold more devices) · RetroArch and whole-emulator folders as linked games · new games from Steam shortcuts and programs the watcher saw · fewer
doubles between the modules (path keys, notes) · how long `panel --json` takes on the Deck · an attack on the joined 16.0 by a fresh reader (left out to save tokens).

385. [ ] **A route through a game for the AutoTester** (M; the user, 2027-01-02, after the panel and Sync all): start an emulator on a copy of its card from a prepared point, save, close, and look whether the
   save is taken. Played back, not read from the screen; the save file is the proof. One game first (Dark Cloud or another that saves quickly), then a few to choose from; recording a route by playing it once.
   Takes the mouse and keyboard: only with the user's yes. Never the real card.
383. [ ] **What the random days do not play yet** (S; from the journal of 2026-12-23, 15.9.14): an edited entry, `launch` handing over to the watcher, the daily check. Look first at what was added since.
382. [ ] **Three edge cases of versions** (S; from the journal of 2026-12-22, 20:15): `push_versions` sends a version whose content is on the NAS under another name (still so in the code of 16.9). Not looked at again: a place renamed in
     Games.json makes the copy "cut off"; with VersionCount 1, UNDO can find an older save after one more backup.
381. [ ] (part 1 built in 16.8, part 2 in 16.9; the user's tests 13zza and 13zzb wait; part 3 open) **The architecture** (L, three versions; the user, 2027-01-02: to be done after the rules): one answer to "which save is newer", one sender, `savemanager.py` in parts and sub folders. Plan: `docs/ARCHITECTURE_PLAN.md`.
380. [~] 🤖 ✅ (`tests/test_rules.py`, 14 checks) **Rules that a script can check are a test.** Open: the 35 waits without a reason are counted there and may only get fewer; look at them one by one. The 37 places that hid every error are done (16.9): four are left on purpose
     (`keep_mine` and `note_conflict` are done, 16.8).
379. [ ] **Program files in sub folders** (L): part 3 of `docs/ARCHITECTURE_PLAN.md`. A package with a sub folder on the Deck's 16.6 leaves that file out without a word (tried on a copy), so the moved version must put itself right.
378. [ ] **Read how far a Majora's Mask 3D save is** (S to M): `save0.bin` begins with "MJR" and no reader knows it, so the Deck's save and the PC's are compared by date and files only. The user wants to see it before choosing.
377. [ ] **Tales of Graces f: the PS3 save into the Steam version** (M): both hold the same block of 79,104 bytes, the numbers in the opposite byte order; Steam's file is packed and locked with the game's own key. The PS3 save is further in
     the story, the Steam one has the higher level. Needs the user's yes, a map of every number, and a new free slot; both saves stay. Metal Gear Solid 4: the same is likely possible, but the PS3 save there is only 17 minutes.
376. [ ] **3DS 00082400 has no name** (S): not in the public lists; one file `savedata`.
370. [ ] (the comparison is right since 16.7; reading Majora's Mask N64 is open) **The comparison of an N64 recomp with RetroArch is misleading** (S): it compares the whole files and says "not one file name in common: another game's save?". Compare the part that is the save (`instep.contents`), and read Majora's Mask N64 (hearts, rupees, masks, songs, day).
369. [ ] **Xenia saves in recomps** (S): links are offered by title ID, never certain: the user's Xenia has no game save yet, so nobody has seen one go into a recomp. Look at a real one when there is one.
368. [x] (built in 16.6, the user's test 13zy waits) **A backup for each game of 3DS, RetroArch and the PS2 card; N64 saves of another form; a look inside before linking; Xenia** (the user, 2027-01-01). Open: Smash 64's recomp has a form of its own (3036 bytes).
367. [ ] (16.7: one backup for all folders of a game; a link is still one for each folder) **A PS3 or PSP game with several save folders is one link for each folder** (S): a new slot needs a new yes. A link with a list of folders (a `PerFolder` set with `Only`) would do it once.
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
355. [~] 🤖 ✅ (15.9.35, the sending; that a game waits in RomM is still only in the log) **The Deck's watcher sends its log and its problems by itself** (S), when the NAS answers and no game is open; today only a command does it, so with 351 nothing arrives. Also say on the Deck that a game
       "changed here and in RomM" waits for a choice.

## Found while 15.9.32 was built (2026-12-23, random days and three attackers)
344. [ ] **A place in `Locations` that is one file** (S; no entry of the user has one) can be backed up but not restored: `SaveSet.target` returns `path / rest`. Return the path itself when it is a file.
       The same for a folder whose own name has a dot and that holds one file of that name (`save.d/save.d`): a restore is refused when that file is gone and something else is there.
345. [ ] **A PINNED.txt that an older version already put into a save** (S; none found on the PC or in the current backups, 2026-12-23) makes every later version count as pinned. Doctor could name it.
346. [ ] **An entry pointed at the new place of a moved game** (S; random days `moves`, world 8008, the same on 15.9.31): the save there is newer than the one you chose on the old place, and goes up without a question.
348. [ ] **Pins outside the version folder** (S, the user's idea, 2026-12-23): the label of a pinned version in a record beside the versions instead of PINNED.txt among the save's files. Both must be read and
       written until every device knows the new one: a device with an older version would trim a pinned backup.
## Faults found by the attack of 2026-12-23 (15.9.27)
340. [ ] **15.6.0 calls a save "in step" that the device never had** (S, risky; found by the random days). A game without a save on the Deck got the NAS's backup as its history and was noted as in
       step. When it is first played there from the beginning, before anything was fetched (`launch` without the NAS), the new save counts as newer: the NAS's save goes to Versions without a question. Left
       open: 152 records on the PC look the same and are right; a correction at the first start would ask needless questions or fetch games that are not installed. Nothing is lost.

## Faults found in the review of 2026-12-22 (all reproduced on made-up games in 15.8.0)
Order = most urgent first. 311-313 are fixed in 15.8.1, which must be installed before the Deck's timer is switched on and before any Deck watcher.
329. [~] 🤖 ✅ (15.9.0; gaming mode's RESTORE and UNDO and the normal UNDO 15.9.3) **A version you restored is called a conflict at the next backup** (S, met during the repair of 2026-12-22). `cmd_restore` says "Your next backup will see this
       as a change and keep the old Current as a version", but when the restored save equals this device's last local backup `behind_shared` calls it "older than the shared
       copy", nothing is sent and it waits in NEEDS YOU. A typed YES is a choice: ask once after a restore "use it on your other devices too?" and note "keep mine", else
       say that it waits for a choice.
## Overnight queue (user, 2026-12-14)
An unattended run (`docs/OVERNIGHT.md`) takes items marked **[overnight]** first, in the order listed, then the open items
from 260 on, then older small ones. Mark an item by writing **[overnight]** after its number. Items that need the user's screen,
emulators, the Deck or an answer are never taken at night: they go to "Questions for you" in the status file.
The 50 ideas 260-309 from the 13 Dec run are below (merged into `main` with 15.2.1 on 2026-12-14).

## Planned
- [ ] **Steam Deck upgrade**: the Deck shared its Games.json on 2026-12-06 20:28 (`last-change.json`), so it runs
      14.7.0. 14.7.1 waits in the NAS updates folder: menu U on the Deck. Deck paths untested (DuckStation `saves/duckstation/saves` must hold the `.mcd` files; Ryujinx
      auto-link expected to work the same).
- [ ] **Manic Emu (iOS) iCloud sync**: design in DESIGN_NOTES; transport depends on the NAS model / Docker answer.
- [ ] **Export / import setup + merge** of two Games.json files (add missing games, never overwrite).
## 50 more improvements, most helpful first (added 2026-12-06, not built, none agreed yet)
Each line: what, then why it helps. Size: S = small, M = medium, L = large. "Approval" = needs a new dependency,
outside service or system change (CLAUDE.md, "Ask first").

### Safer syncing between the PC and the Deck
3. [~] 🤖 ~ (15.7.0 on the PC: the watcher; 15.8.0 on the Deck: `sendwaiting --install`, not yet tried on a real Deck) **Send waiting saves as soon as the NAS is back** (M, approval: scheduled task / systemd user timer). Today a
       save made on holiday sits on the SD card until the next launch or a manual Sync.
### Adding and managing games with less typing
11. [ ] **Fill in the Deck path from the PC path for non-Steam games** (M). Work out the Proton prefix path
       (`compatdata/<shortcut id>/pfx/drive_c/users/steamuser/...`) from the Windows `Source`.
12. [ ] **Offline save-location database** (M, approval if downloaded automatically). Use the open Ludusavi manifest
       (PCGamingWiki-based, thousands of games, Windows + Proton paths) to suggest paths in Add game, alongside gameinfo.
13. [ ] **Offer to add games that Steam setup finds but Games.json lacks** (S–M), running findsaves for each.
15. [ ] **Rename a game safely** (M): renames the NAS and local backup folders, State and menu-state keys together.
### Keeping backups healthy and fast
23. [ ] (14.7.6: the checks run 6 at a time; uploads and fetches still one by one) **Back up / sync several games at once** (M): a few in parallel for Backup all and Sync all on a fast NAS.
### Emulators
26. [ ] **Ready-made entries for more emulators** (M): RetroArch (per core), PPSSPP, Cemu, RPCS3, Xenia, Azahar/Citra.
27. [ ] **Save states as an option per emulator** (S): include, exclude, or keep fewer versions (they are large).

### Restore and history
31. [ ] (14.7.3: export done; import open) **Export / import one game's save as a zip** (S): to share it or move it to another machine.
### Nice to have
46. [~] 🤖 ✍️ (repeat of 138) (14.7.6: status, automatic from the last play date or set in game menu 13; notes open) **Per-game notes and status** (playing / finished / dropped) in the menu (S).
48. [ ] **Phone alerts** (S, approval: outside service such as ntfy or a Discord webhook) when a conflict needs you
       or a backup fails.
50. [ ] **Steam artwork for non-Steam shortcuts** (M, approval: SteamGridDB account/API).

## More improvements, second batch, most helpful first (added 2026-12-06, not built, none agreed yet)
Not in the list above or in `docs/SWITCH_UNIFY_PLAN.md`.

54. [ ] **NAS safety-net check** (S). Health check reminds you to switch on Btrfs snapshots (Snapshot Replication)
       and an off-site Hyper Backup for the backup share: today the NAS is the only shared copy.
55. [~] 🤖 ~ (15.8.0: the timer's look comes right after waking up; not yet tried on a real Deck) **Sync when the Deck wakes from sleep** (M, approval: systemd sleep hook). The Deck mostly sleeps rather than
       shuts down, so waiting local saves sit there until the next game launch.
56. [ ] **Pick individual files in a conflict** (M). For games with separate slot files, take slot 1 from the PC and
       slot 2 from the Deck instead of all-or-nothing.
59. [ ] **Record the game / emulator version with each backup** (M; looked at on 2026-12-23: of the five emulator programs beside the save folders on the PC only ShadPS4 names a
       version in its file; Citron, RPCS3 and RetroArch have none, and an AppImage on the Deck neither. A date or fingerprint of the program would say "another one", not "newer": the
       warning would be a guess. Left open). Warn before restoring a save made by a newer
       emulator or game version into an older one.
62. [ ] **Helper container on the DS920+** (L, approval: Docker). Run the status page, scheduled verify and phone
       alerts on the NAS itself (always on), instead of on the PC or Deck.
66. [ ] **Windows tray icon** (M). Last sync, waiting uploads and conflicts at a glance.
68. [ ] **Second backup target** (M). Mirror the backups to a USB drive or another share as well as the NAS.

## Third batch of improvements (added 2026-12-06, not built, none agreed yet)
Not in the lists above or in `docs/SWITCH_UNIFY_PLAN.md`. Most helpful first.

74. [ ] **Gaming-mode shortcuts for the tools** (S–M): non-Steam shortcuts "Save Manager - Sync all" / "Backup all"
       on the Deck, so they run from gaming mode with the controller.
79. [ ] (14.7.3: `tools/build_package.py` builds and checks the zip; version bump and NAS copy still by hand) **Release script** (S–M): bump the version everywhere, run all tests, build the zip and CHANGES.txt, copy to
       `Backups\Packages` and the NAS updates folder - the steps done by hand for 14.6.2-14.6.8.
83. [ ] (low priority: the user no longer needs Holiday mode, 2026-12-08) **Home network detection** (S–M): switch Holiday mode on and off by itself from the Wi-Fi name or from the NAS
       being reachable for a few minutes.
84. [ ] (low priority, as 83) **Use the NAS over Tailscale when away** (M): your NasAutoMount already knows the Tailscale address; when the
       home address fails, try it before falling back to Holiday mode.
85. [ ] **Config / mod files as a separate location type** (M): keep settings or mod lists (e.g. Dragon Age mods) with
       their own, smaller version history, apart from the saves.
86. [ ] **Weekly summary** (S): one short log or pop-up each week: games backed up per device, conflicts solved,
       anything not on the NAS yet, space used.
## Found in the 2026-12-07 review
Items 88-90 built in 14.7.1 (`Testing/14.7.1/`); the others are not built and not agreed.

92. [ ] (14.6.2-14.7.1 committed and pushed 2026-12-07; the tracked-files part is open) **Git was ten versions
       behind** (S): `__pycache__/*.pyc` and the user's `SwitchTitles.json` / `Categories.json` / `EmulatorTitles.json`
       are tracked although `.gitignore` and the rules say never. Untracking removes them from GitHub: ask.
93. [ ] (14.7.1: the progress line now shows while sharing; speed itself open) **First share took about 40 seconds at menu start** (PC, 2026-12-06 20:26:33-20:27:12, 2-12 s per file).
       Measure a normal start; if it stays slow, share in the background or show the progress line.
## The user's priorities, 2026-12-09 (their list; order = Claude's suggested order, nothing below is built)
Needs an answer from the user first:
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
## Fifteen more, offered 2026-12-09 (none built; order = Claude's suggestion)
125. [ ] **Status page on the NAS** (M, item 111): one HTML file after each sync, readable on a phone.
129. [~] 🤖 ✍️ (already built: 14.8.12) (14.8.1: in gaming mode, one game at a time; the desktop menu still meets them during Sync all) **Conflict inbox** (M, item 115): needed for gaming mode, where a conflict can only be listed.
132. [~] 🤖 ~ (15.7.0 on the PC: the watcher finishes the upload, up to 30 minutes; 15.8.0 on the Deck: the timer, up to 45) **Big saves keep uploading** (M, items 82 / 124): Zelda Tears of the Kingdom's 666 files time out today.
133. [ ] **Group normal games too** (S): `layout` option to group by Platform (Steam, Recomp, ...), since 205 folders stay
       in the root after the emulator grouping.
135. [ ] **First-run setup wizard** (M, item 117), including pairing the first share.
138. [ ] **Per-game notes** (S, rest of item 46).
139. [ ] **RetroAchievements** (M, outside service: needs the user's RA user name and web API key): show a game's
       achievement progress in Details and on the status page. It reads from RetroAchievements only; it does not sync
       saves. To decide with the user what they want from it before building.

## From the user, 2026-12-09 (afternoon)
143. [~] **Split `shared_card_1`** (M-L) — the user says (2026-12-09) they split it by hand into one card per game,
       keeping the newest; build only if wanted later: list the saves on a shared DuckStation card (PS1 card format: 15 blocks with game
       codes) and copy each game's blocks to its own card. Read-only listing first; until then DuckStation's Memory Card
       Editor does it by hand.
144. [~] Notes from the user for RomM links: `SLUS-01235_1` is Rayman 2's card (link it by hand: own slot);
       `01008F701C074000` is Sonic Superstars (not needed, played on PC); `GKLE` (rotksave) is The Lord of the Rings: The
       Return of the King (user confirmed 2026-12-09; in `GAMECUBE_CODES` since 14.8.6). The user links these by hand
       (TESTING 12.6).
## Fifty more, offered 2026-12-09 evening (Claude's list; [x] = built in 14.8.7 / 14.8.8, the rest not agreed yet)
Grouped by what they help with; S/M/L = size. None of these repeat items 1-145.

### Everyday use
166. [~] (15.2.0: the main menu; the other menus say enough on their own lines) **`?` on any menu** (S): a short help text for each item, from the same table as the menu.
171. [ ] **Dates in your own format** (S): one setting for day/month order and 12/24 hours.
### Backups and space
175. [ ] **Keep fewer versions of untouched games** (M, setting): games not played for a year keep only 3 versions.
176. [ ] **Checksum list on the NAS** (S): one text file per backup root listing each Current file's hash, readable
       by other tools.
### Emulators
181. [ ] **PCSX2 Folder card vs file card** (M): warn when the PC and the Deck use different PCSX2 card types for the
       same game.
## UI / UX ideas offered 2026-12-10 (not agreed)
201. [ ] **Desktop menu redraws in place too** (S-M): the same clear-and-redraw for the numbered menu, with the last
       result kept on screen until the next choice.
202. [~] (15.2.0: [NEEDS YOU]; the NAS marks would need a NAS read per game in every list) **Status marks in the game list** (S-M, item 128): in step / waiting / newer on the NAS / both changed.
205. [~] (15.2.0: the health check / doctor) **Colour for problems** (S): red/yellow lines on screens that support it; plain text in logs.
206. [~] (15.2.0: waiting uploads and NEEDS YOU, in More tools > Status; the others need you anyway) **One "Fix it" choice per problem in Status** (M): e.g. "waiting uploads - send now?", "read-only NAS - how".
## Review 2026-12-10 (performance, security, bugs) — fixed in 14.8.10 unless marked open
212. [ ] **RomM over plain http** (S, user's choice): the token crosses the home network unencrypted; RomM behind
       https (reverse proxy on the NAS) would fix it. Nothing to change in the program.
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
220. [ ] **Deck shortcuts without the launch option** (user action, TESTING 13c.8): `steamsetup` on the Deck; also
       item 81 (Steam ROM Manager / EmuDeck shortcuts).
229. [x] (14.8.16) **Gaming mode had fewer features than the desktop** (user): see CHANGES. Still desktop only, because they
       need typing or close Steam: Steam setup, Add a game, My IDs, search by typing, linking RomM games, naming titles,
       comparing two versions, auto-categories.
234. [x] (2026-12-12: Lichii added, SwitchUnify on) **Donkey Kong does not reach Lichii on the PC** (user, 2026-12-12; causes shown, fix waits for their yes). Two causes:
       (a) Lichii's NAND (`D:\Games\z Emulators\Switch\Settings\NAND\user\save\0000000000000000\D0880A45...C288`) is in no
       Switch source of Games.json; (b) even a known emulator is not updated, because `SwitchUnify` is false (only the copy
       played last is synced). Dry run with Lichii added: 60 -> 65 Switch games, and for four games Lichii's copy would
       become the newest at once: Zelda Echoes of Wisdom (Lichii 10/08/26 19:42, Ryujinx 04/06/26), Metroid Dread, Paper
       Mario TTYD, 0100453019AA8000 (Ryujinx has an empty folder for those three). Proposed: add Lichii, and a per-game
       switch "keep all emulators in step" (first Donkey Kong) instead of `SwitchUnify` for everything
       (docs/SWITCH_UNIFY_PLAN.md).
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
241. [x] (14.8.21; not yet seen on the Deck: its log lines `RYUJINX <game>: Ryujinx uses folder ...` tell) **Two Ryujinx folders for one game: the manager takes the one with the newest file date, not the one Ryujinx uses** (found
       2026-12-12, cause shown to the user, waits for a yes). On the Deck: Zelda Echoes (the furthest save is in `...5a`, listed under "other
       saves"), Donkey Kong, Three Houses, Engage, both Mario + Rabbids. Fix: read Ryujinx's own index
       `bis/system/save/8000000000000000/0|1/imkvdb.arc` (header IMKV, count at 8, entries IMEN + key size + value size; key: title ID at 0,
       user at 8, type at 0x20; value: save ID at 0) - checked on the PC: all 55 entries match the folders. Fall back to the date without it.
243. [~] 🤖 ✍️ (already built: 15.5.0) **The furthest save of every Switch game** (user, 2026-12-12). `D:\NAS\emu saves\ryujinx\save` is an old copy of the Deck's Ryujinx. Read from
       the files: Kirby 01004D300C5AE000 there 8% (folder `...1c`), in use 2%; Mario + Rabbids Kingdom Battle there 22 chapters (`...16`), in use 1;
       Metroid Dread 010093801237C000 there 11 hours, last area (`...0a`), in use a blank start. Done 2026-12-12 18:47 for these three
       (the user still loads them). Pokemon Scarlet: there `main` is of 2023-05-03 (`...2f`), in use 2023-03-25: the user looks.
       Not readable yet: Link's Awakening (3 different runs), Mario Party Jamboree, Sparks of Hope (in use is the later one), Mario Kart, Smash.
       In use is the furthest: Donkey Kong, Three Houses, Engage, Tears of the Kingdom, DREDGE (same), Xenoblade 2.

247. [x] (2026-12-12 20:01, in place; the user still looks at the cups) **Mario Kart 8: the save with the most cups** (user). Read from `userdata.dat` (trophies 0x710, stars 0x610, one byte a cup: 3 gold, 2 silver, 1 bronze;
       worked out from 13 different saves, not documented anywhere): November 2023 = 21 gold (`D:\NAS\emu saves\yuzu`, also the old `eden` NAND),
       in use = 18 gold, all others 0 to 4. The user loads the 2023 one (`Testing\Saves to try`) and says which is kept.

249. [ ] **Other emulators: saves in more than one place** (read 2026-12-12, nothing changed; the user decides). Old copy = `D:\NAS\emu saves`.
       - Wii U: Cemu is NOT in the manager. In use (`AppData\Roaming\Cemu\mlc01`) practically no saves; old copy 60 files in 5 games (2021-2022).
       - PS3: two RPCS3 save folders (`z Emulators\PS3 - RPCS3`, backed up; `Recomp2\Apps\Emu\RPCS3 - PS3 Emu`, not), same size and date now. The old copy
         has 66 save folders, in use 35; most of the missing ones are BLUS30903-APPDATA16 and up (January-February 2024).
       - PS4: two ShadPS4 save folders the same way, same size and date now.
       - 3DS: Citra and Azahar each have their own saves (7 games only in Azahar, 2 only in Citra, a few newer in Citra); both are backed up, not kept in step.
       - PS1: `Chicken Run (USA)_1.mcd` only in the old copy. PS2: two cards of February 2024 there. GC, Wii, PSP: one place each.
       - The Deck has a path only for DuckStation, PCSX2 and RetroArch (besides Switch).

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

257. [ ] (the user knows main menu > L; for a recomp choose the `Switch - ...` entry) **Steam shortcuts that go past the manager** (2026-12-13): 10 of 763 on the PC start through it. The recomps and Lichii do not, so keep in step runs only at
       the next backup or Sync all. Set up the chosen ones (`O` > P; Steam restarts): Xenoblade 2 Recomp, Lichii Ocarina, Dusklight ... Wrong targets seen:
       "Fire Emblem: Fortune's Weave" (old folder, no exe there), "Twilight Princess Dusklight" (old Quiver). Waits for the user's list.
258. [ ] **Old save folders** (`Save folders.md`, about 2 GB): the user decides what may go; nothing is deleted by Claude.

## Overnight review 2026-12-13 (Claude, read in the code; the user asked for 50 more; built one by one, newest state on each line)

### Reliability and safety of your saves
266. [ ] **Lock files of a launch that never ended** (S): `unfinished_sessions` offers them; also show their age and tidy ones older than 30 days.
268. [ ] **Turn files on the NAS-free device** (S): `State/*.turn` are never removed; harmless, but `folders` could list and remove them when no program runs.
### Security and privacy
279. [ ] **Startup shortcut points at the right python** (S): `pcwatch --status` names the Python and the program folder the shortcut uses.
282. [ ] **Files written by the program are not world-writable on the Deck** (S): State and the logs get the user's own rights.

### Functionality
283. [ ] **PC watcher: a log-only week** (S, planned): `PcWatch: "log"` writes what it would do, nothing else.
284. [ ] **PC watcher in the gaming menu's PROGRAM folder** (S): status line (Windows only).
287. [ ] **Backup after a recomp's own launcher** (S; checked on 2026-12-23: all 14 linked groups in Games.json have an entry or a Switch title that is backed up, so nothing is missing today): the recomps that have no entry of their own are listed in health as "only kept in step".
289. [ ] **Status --json for the Deck's Decky plugin** (S): the same facts in one file on the NAS after every Sync all.
291. [ ] **Export / import one game's settings** (S): its Games.json entry as a small file, for the other device.
### UI / UX
300. [ ] **Help line for each setting** (S): the Settings list shows what each value means when chosen.
### Other
303. [ ] **`tools/release.py --check`**: build and test, then say what Upgrade would change (`upgrade --check`) without installing.
306. [~] 🤖 ✅ (15.9.34, only its first step: the safer Upgrade and rollback, `put_program_files`, `tests/test_safe_upgrade.py`; closed: splitting makes the file shorter but changes nothing for the user, and a missing part could stop the program from starting) **Split savemanager.py** (L): it has passed 12,000 lines; move status, menus and launch into their own files (the installer copies flat files).
307. [ ] **Type hints on the module interface `sm`** (M): what pcwatch, instep, healthcheck may use.
## Ideas offered, not agreed
Restore preview of changes · shared memory-card handling for PS2/GC. (Sync summary pop-up on the Deck, scheduled
verify and "in use on another device" moved into the list above as items 9, 19 and 2.)

## Old roadmap (from the original specs; audit before treating as missing)
Search (partial/fuzzy/wildcard, ranking) · game organisation and categories (All, Pinned, Favourites, Hidden, Recently
Backed Up, custom) · per-platform paths · conflict policies (built) · Steam integration (built) · background backup ·
templates · import/export · category management · cloud-managed folders · junction recovery · NAS diagnostics.

## Dropped / already there
Wake-on-LAN (dropped). Version pruning exists (`VersionCount`, `VersionThinAfterDays`).
