---
paths:
  - "*.py"
---

# The program as a whole

How the parts fit together; for every change to a program file.

- `savemanager.py` is the program: CLI (argparse at the bottom), menu, backup/restore/sync, Steam launch wrapper,
  upgrade installer. `healthcheck.py`, `findsaves.py`, `gameinfo.py`, `steamsetup.py`, `romm.py`, `instep.py`, `pcwatch.py`, `moved.py`, `editgame.py` receive the
  main module as `sm` (`module.run(sys.modules[__name__], ...)`); keep that interface.
- Program files: all in the root today. Sub folders are allowed (the user, 2027-01-02), but only after the installer can make them on every device: Upgrade, `--rollback`, `PROGRAM_FILES`, the package,
  the suite and the AutoTester first, in a version of its own (`docs/ARCHITECTURE_PLAN.md`, 3). The Steam shortcuts and the watcher start `savemanager.py` and the two start scripts in the root: those stay there. A new program file goes in
  `PROGRAM_FILES` (the suite, the package and the AutoTester read that list; a missing file fails the suite). Pictures live base64-encoded in `artwork.py`, unpacked into `art/`.
- Paths are relative to `SCRIPT_DIR`. Platforms `Windows` / `SteamDeck` / `Linux`; per-device keys use a suffix (`Source` / `SourceSteamDeck`).
- `Games.json` is expanded at load into virtual games (Switch titles, per-game folders, per-file memory cards).
- A game's backup folder is always found with `game_dir(root, name)` and a backup root walked with `game_folders(root)`: never
  `root / safe_name(name)` or `root.iterdir()`. NAS program folders: `nas_dir(primary, NAS_SETTINGS | SHARED_FOLDER | NAS_UPDATES)`,
  never `primary / NAS_SETTINGS` and never a program folder's `.parent`. The layout file: `layout_file(root)`.
- Work that writes saves or backups from a new place takes `save_turn("backup")` / `save_turn("instep")` (`@in_turn`); Games.json edits
  take `save_turn("settings")`: two programs of this folder never do it at once; never hold a turn while a game runs. Temporary copies end
  in `.gsm-part`; never delete a `.part` / `.tmp` that `is_our_temp` does not call ours.
- A file in `State` (16.9): its name and what it is for stand in `STATE_FILES`; its path comes from `state_path` / `state_files`. Only parts that run without `sm` build it themselves.
- An error that may be passed over: catch the kind you expect, or `passed_over(what)` (one line in the program log). Never `except Exception: pass`.
- Whoever writes Games.json keeps its `#` note lines (`with_notes`, 15.9.28); the copy on the NAS has none.
