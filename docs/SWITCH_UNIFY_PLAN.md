# Switch save transfer and unify plan — Game Save Manager 14.8.5

Status: **history**. What came of it: all Switch emulators are kept in step (`SwitchUnify`, 14.8.19; on since 2026-12-12) and the command `switchunify`; the transfer screen of section 3 was not built as drawn here. Written 2026-12-06. Updated 2026-12-07: `switchunify.py` is back since 14.6.10. This plan completes "Switch phase 2" in `docs/TODO.md` and answers the
open question in `docs/DESIGN_NOTES.md` ("Switch phase 2").

Credit: the transfer screen builds on **Grahf Azura's "Switch Save Game Transfer Script" v1.0** for Ryujinx and Yuzu
(the `Ryujinx and Yuzu Save Game Transfer Script.bat` in the project folder). Its idea of a menu of games, a "copy from A
to B" direction, a backup before overwriting and a "transfer all" option is kept. The way it is done is rebuilt in
Python inside the manager. No batch code is copied. Credit Grahf Azura in the code comment and in V14-GUIDE.txt.

## 1. What already exists (checked in the 14.6.1 code)

| Part | Status |
|---|---|
| One `Switch - <name>` game per title, whatever emulators hold it (`expand_switch`) | Implemented and in use |
| Ryujinx numbered folders mapped to titles automatically from `ExtraData0` (`ryujinx_detect`) | Implemented, verified on the PC (43 games) |
| Naming unknown title IDs / manual Ryujinx links (`switch`, SwitchTitles.json) | Implemented |
| Backups always take the copy played last (`newest_switch_copy`) | Implemented |
| Copying that copy over the other emulators' copies, with a `Unify-<emulator>` snapshot first (`keep_copies_in_step`) | Implemented, **switched off** (`SwitchUnify: false` in your Games.json) |
| Converter from old `zEmu_Switch - ...` entries (`switchunify.py`) | Built in 14.6.0, left out of the packages 14.6.2-14.6.9, **back since 14.6.10** |

Your Games.json already uses the Switch-source form: Ryujinx (PC + Deck), Eden (PC), Suyu (PC + Deck), Citron (PC).

**Why it is still off:** "newest wins" decides by file dates. Eden's copies all carry the date of a bulk copy
(19/10/26 14:30), so Eden would beat Citron (11/07/26) for Fire Emblem Engage, Fire Emblem Three Houses,
Xenoblade 2 and Mario + Rabbids, even though Citron may hold more progress. Switching it on blindly could replace the
better save. (The snapshot would keep it, but you would have to notice.)

## 2. What Grahf Azura's script does, and what we improve

| The script | The manager will |
|---|---|
| You type each Ryujinx folder number by hand (`00000000000000{xx}`) | Find them itself from `ExtraData0` (already built) |
| Ryujinx ↔ Yuzu only | Ryujinx, Eden, Suyu, Citron, yuzu, on the PC **and** the Deck |
| One backup per game, overwritten on the next run | A dated snapshot in the game's Versions every time (Restore can bring any back) |
| `robocopy /E` merges folders (old files stay, a save can end up mixed) | Mirror: the target becomes exactly the chosen save (after the snapshot) |
| No way to see which copy is newer or bigger | A table per game: each copy's last save, size, files, and which copies are identical |
| "Transfer all" in one direction, blindly | "All games" with a recommendation per game and a preview before anything is copied |
| Windows only, run separately | Part of the manager menu, same names on both devices, logged |

## 3. The new screen: "Switch save transfer"

Menu **T More tools > Switch save transfer**, or `python savemanager.py switch transfer`. This adds a sub-command to
the existing `switch` command; no existing menu number moves.

```
Switch save transfer                                      (PC)        [example screen, made-up dates]
-------------------------------------------------------------------------------
 #  Game                          Ryujinx        Eden           Citron         Suyu
 1  Fire Emblem Engage            -              19/10 14:30*   11/07 21:02    -        dates look like a bulk copy
 2  Metroid Dread                 03/12 20:14 ✓  03/12 20:14 ✓  -              -        all the same
 3  Xenoblade Chronicles 2        -              19/10 14:30*   11/07 18:40    -        dates look like a bulk copy
 4  Pikmin 3 Deluxe               22/11 19:05    -              -              not started in Suyu yet
-------------------------------------------------------------------------------
 ✓ = identical copies   * = date of a bulk copy, not of playing
 Pick a game number, A = all games (preview first), Q = back
```

Picking a game shows the detail, the same way Grahf's script asks "from which emulator":

```
Fire Emblem Engage (0100A6301214E000)
  1  Eden    last saved 19/10/26 14:30  (all 14 files have this date: looks like a bulk copy)   3.2 MB
  2  Citron  last saved 11/07/26 21:02  (spread over 6 months of play)                           3.4 MB
Which copy should every emulator use?  1-2, or K = keep them different (Enter = cancel)
```

After a pick: a preview ("Eden's copy will be replaced by Citron's; Eden's copy is kept in Versions as
`…__Unify-Eden`"), Y to go ahead, then the same snapshot + mirror code `keep_copies_in_step` already uses.

**More friendly than the script:**
- Nothing to edit before using it: titles come from SwitchTitles.json and Ryujinx's own records.
- A recommendation instead of a guess: identical copies are grouped; a bulk copy is detected (every file in many
  titles with the same date within a minute), so a recent bulk-copy date no longer looks like recent play. The
  recommendation is the most recently *played* copy; when the signals disagree it says so and asks.
- Explains every "can't": e.g. "Pikmin 3 Deluxe has no Suyu save yet: start the game once in Suyu, then come back"
  (see 5).
- Checks the emulators are closed first (Ryujinx.exe, eden.exe, citron.exe, suyu.exe / Linux process names) and
  refuses while one is running.

## 4. Remembering your choice and turning unify on per game

Each answer is saved in SwitchTitles.json under the title (new optional key, old files keep working):

```json
"0100A6301214E000": { "Name": "Fire Emblem Engage", "Unify": "on" }
```

- `"on"`: keep every emulator's copy in step after each backup and before each launch (what `SwitchUnify: true` does
  today, but for this game only).
- `"off"` (K = keep them different): never touch the other copies of this game.
- no key: follows `Settings.SwitchUnify` as now.

This lets unify be switched on game by game as you check each one, which resolves the open phase-2 question without a
risky all-at-once change. Once every game has an answer, `SwitchUnify` can stay false for safety; it no longer matters.

## 5. Emulator details to handle (verify each in tests)

- **yuzu family** (Eden, Suyu, Citron, yuzu): `nand/user/save/0000000000000000/<32-hex user ID>/<TitleID>/`.
  Grahf's note applies: take the user ID from the folder name, not from the app (the app shows it reversed).
  Different emulators can have different user IDs; the existing Switch-source paths already point at each profile.
- **Ryujinx**: `bis/user/save/<16-hex folder>/0/` holds the save; `ExtraData0/1` beside it say which title owns it.
  Only the contents of `0/` are replaced; `ExtraData*` are never written. To check before building: whether a newer
  Ryujinx leaves a `1/` working folder that must be cleared too.
- **No save folder yet in the target emulator**: do not create one (Ryujinx keeps its own index of save folders, so a
  hand-made folder may be ignored or confuse it). Show "start the game once in <emulator>" instead.
- **Device saves / caches** (Ryujinx types 2 and 3) are never transferred; only game saves (type 1).

## 6. Build steps (each one a small release, tested in GameSaveManager-Testing)

1. **Read-only report** (no writes): the table and details screen, bulk-copy detection, emulator-running check. Run it
   on the real PC as a dry run and compare with `Evidence\switch-report-dryrun.txt`.
2. **Transfer one game**: pick → preview → snapshot → mirror, using the existing `keep_copies_in_step` pieces; save the
   choice as `Unify` in SwitchTitles.json (writes through the same safe JSON write as 14.6.2).
3. **Per-title unify**: `keep_copies_in_step` and `newest_switch_copy` honour `Unify` on/off before the global setting.
4. **All games**: one preview list with the recommendation per game, Y/N per line or "accept all recommended".
5. **Deck**: same screen in Deck desktop mode (Ryujinx + Suyu paths there); later the controller menu from TODO.
6. ~~Restore `switchunify.py`~~ done in 14.6.10.

Tests: synthetic Ryujinx and yuzu-family folders (fake `ExtraData0` files) built on the existing `emu_split_test.py`
and `ryujinx_auto_test.py`; cases for identical copies, bulk-copy dates, a missing target folder, an emulator running,
an interrupted mirror, and the Deck path layout.

## 7. Decisions needed from you

1. OK to build step 1 (read-only report) first? It changes nothing on disk.
2. For the four games in the open question, `docs/TODO.md` records Eden as the answer; confirm it in the new screen
   per game.
3. ~~Restore `switchunify.py` or remove it from the program list?~~ Restored in 14.6.10.
