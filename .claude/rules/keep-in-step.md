---
paths:
  - "instep.py"
  - "linking.py"
  - "quiver.py"
  - "memcards.py"
  - "switchunify.py"
---

# Keep in step, links, Switch emulators, cards

For every change that links games or writes one copy of a save over another.

- Switch: emulators kept in step (`SwitchUnify`; `SwitchUnifyHold` = left alone). An upload that looks like another game's save is
  stopped in `wrong_save` / `stop_wrong_upload`; never add a way to the NAS without it. Ryujinx folders: `ryujinx_index` decides.
  NAS file dates are upload times: judge age by `newest_save_time` in meta.json.
- Keep in step (`instep.py`): `Settings.StepGroups` links folders of one game on this device; the base fingerprint in
  `State/<device>-instep.json` decides which copy changed, never the date; unsure = NEEDS YOU. Only through `step_now`.
  A save restored by hand wins there (`apply_restore(by_hand=True)`, 15.9.14); newer work that a linked program brings in after a fetch is this device's own, never `part_of`.
- `State/half-copy-<title id>.json` (15.9.33): {emulator's place: marks of the files} from before `keep_copies_in_step` touches a copy until it is whole. Whoever chooses the newest of several copies
  uses `copy_age`, never `newest_time` alone; `is_half_copy` for anything else that takes a copy as real work. The halfway note of a restore goes only after `after_put`.
- Switch games called by a title ID keep that name (it is their NAS folder and sync base); `also_known` shows a name in brackets
  (SWITCH_ALSO, else the ROM file names in the emulators' game folders, `switch_names`, `State/switch-names.json`). Never rename them.
- `quiver.py` (15.3.0): Quiver ports against Games.json; save places from `recomplauncher.json` "saves" and Quiver's backups
  (`<Quiver>/Saves/*/quiver-save.json`); a whole AppData / home / Quiver folder is never a save place; changes only via `edit_games_json`.
- Another Switch profile (15.9.11): `switchunify.other_profiles` names a folder beside the one in Games.json only when it holds newer game saves and no entry uses it (the emulators make
  folders there that are no profiles).
- Links by title ID (16.4 for the 3DS, 16.5: PS3, PS4, PSP, Wii, Wii U, PS2 folder cards): one table, `quiver.LAYOUTS`, read by `linking.of_titles`; a new system is one line there. Offered only for the same ID, and the folder is `<title>/<inner>`,
  never the title folder (3DS: its `.metadata` differs for each program). RetroArch's files have a name only (`Finder.emulated`, "listed": None): never certain, and RetroArch's entry is not the game of the link. `instep.groups`
  leaves a title out of a `PerFolder` set when a link of its own holds two of its copies. Many questions "does this lie in that folder" go through one `quiver.Inside()` for a look.
- Another form of the same save (16.6): a copy of a link with `Form` (`quiver.FORMS`, N64: the recomp's own memory inside RetroArch's file of 296960 bytes). `instep.contents` compares only that part, `bring_form` writes it and keeps the
  rest; a new form is one line in `FORMS`, tried on a real save first. `Finder.other_kind`: the same ID is not enough, the files must be alike.
- PS2 cards in one file (16.7): a copy of a `PerFolder` set with `"Card": true`; `instep.on_card` gives its games as files in a temporary folder, `write_card` keeps the whole card and writes through `memcards.Ps2Card.put` (reads
  everything back and compares before anything is saved). Nothing else writes into a card. Its copy has a `path` that does not exist: use `c.get("card") or c["path"]` for dates.
