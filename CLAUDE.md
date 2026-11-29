# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Rules first

- `AGENTS.md` is the authoritative safety/process document; read it (plus `ARCHITECTURE.md`, `DEVELOPMENT_WORKFLOW.md`, `.agents/skills/*/SKILL.md`) before changing anything. `PROJECT_STATUS.md` does not exist. `SessionHandoff.md` holds the current state and open work.
- The main checkout `D:\Program Files - Mine\GameSaveManager` IS the live project that AGENTS.md calls "v14 (Bionic)": it holds the real `Games.json`, `MyIDs.json`, `State/`, `Logs/`, `Backups/`. Treat it as read-only. Changes go through the sibling testing workspace `D:\Program Files - Mine\GameSaveManager-Testing` and a written live-change proposal (AGENTS.md §7) that the user approves per prompt.
- `D:\Program Files - Mine\CLAUDE.md` (the parent folder) belongs to a different project (Local SessionKeeper) and is loaded here only because of the folder layout. Ignore it for this project.
- Claude Code worktrees live in `.claude/worktrees/` and contain only git-tracked files (no Games.json, State, Logs, Backups, `.agents/skills`, `V14-GUIDE.txt`, `NasMount.sh`). They are not a runtime sandbox and can lag `main`. A hook blocks writing to the main checkout from a worktree session.
- Read-only for the user's sake: `C:\Users\chris\Documents\PCSX2\memcards` and the Manic Emu iCloud folder `D:\Clouds\iCloudDrive\iCloud~com~aoshuang~manicemu` (never delete there).
- Menus and the Settings list (`SETTING_ITEMS`) are numbered: append new items at the end, never insert.

## Commands

No build step, no linter, no dependencies beyond the Python standard library (3.11 on the PC).

```powershell
python savemanager.py                 # interactive menu (GameSaveManager.bat / .sh do the same)
python savemanager.py version
python savemanager.py <command> -h    # backup, restore, sync, syncall, launch, launchgroup, switch, switchunify,
                                      # library, addgame, settings, upgrade, steamsetup, ids, health, dashboard, verify ...
python -m py_compile savemanager.py healthcheck.py findsaves.py gameinfo.py steamsetup.py
```

There is no test suite in the repo. Isolated tests live in `GameSaveManager-Testing\Tests` (run each with `python -I <file>`):
`make_fixture.py <Baseline|ProjectCopy> <n>` + `harness.py <Run folder> flow|health` + `compare.py flow|health` (old vs new output on synthetic data),
`tty_test.py` (progress line), `emu_split_test.py` (per-file / Switch setup), `ryujinx_auto_test.py`, and read-only dry runs against the live config (`dryrun_emulators.py`, `dryrun_switch_report.py`).
Any run must resolve `SCRIPT_DIR`, the Games.json roots and every save source inside the testing workspace (the harnesses assert this).

## Architecture

- `savemanager.py` (~5,500 lines) is the whole program: CLI (argparse subcommands at the bottom), menu, backup/restore/sync, Steam launch wrapper, upgrade installer. `healthcheck.py` (health/dashboard/verify), `findsaves.py`, `gameinfo.py`, `steamsetup.py` are modules that receive the main module as `sm` (`module.run(sys.modules[__name__], ...)`); keep that interface.
- Paths are relative to `SCRIPT_DIR` (the script's folder): `Games.json`, `MyIDs.json`, `SwitchTitles.json`, `EmulatorTitles.json`, `Categories.json`, `State/<device>.json` (last-synced digests = "base"), `State/<device>-menu.json`, `Logs/<device>/`, `Backups/` (Games.json copies, `Program versions/`, packages).
- Platforms are `Windows`, `SteamDeck`, `Linux` (`detect_platform`). Per-device keys use a suffix: `Source` (Windows) / `SourceSteamDeck`; the same for `BackupRoots`, `FallbackRoots`, `DeviceNames`, `SwitchSource…`, `PerFileSource…`.
- `Games.json` is expanded at load by `expand_games` = `expand_switch` → `expand_pergame` → `expand_perfile`, turning source entries into *virtual* games:
  - `SwitchSource` (yuzu/Eden/Suyu/Citron profile folder) + `SwitchRyujinxSource` → one `Switch - <name>` per title; the newest copy is the Source, the others are in `SwitchCopies` and kept in step by `keep_copies_in_step` after every backup/game exit (snapshot `…__Unify-<emulator>` first; off with `Settings.SwitchUnify: false`). Ryujinx's numbered folders are mapped by reading each folder's `ExtraData0` (title ID in bytes 0–7, save type at 0x20: 1 = game save, 3 = device save, 2 = download cache) in `ryujinx_detect` / `add_detected_ryujinx` (off with `SwitchRyujinxAutoLink: false`); manual links in `SwitchTitles.json` are the fallback. Unmapped Ryujinx folders go to `Switch - Ryujinx other saves (<device>)`.
  - `PerGameSource` → one game per sub folder (names in EmulatorTitles.json). `PerFileSource` + `PerFileGlob` → one game per file (each DuckStation `.mcd`, each Dolphin `.gci`), so different cards changed on different devices never conflict.
- Backup layout per game (on the NAS = primary root, and on the local fallback root): `<game>/Current/`, `<game>/Versions/<date>__<device>[__reason]/`, `meta.json` (written last: `digest`, `last_backup`, `last_device`), `Save Information.txt`, plus per-device helper `.bat`/`.lnk`. A `PUSH_MARKER` file marks an upload in progress (other devices skip the game for 2 h).
- Data flow: after a game, `post_game_backup` saves to the local fallback first, then pushes to the NAS within `NasPushSeconds`. `sync` pushes waiting local backups only where the NAS still equals the base digest. `syncall` (menu Y) = sync, then per game `analyze_for_pull` → upload (local newer), `do_pull` (NAS newer; pre-restore snapshot) or a conflict handled by `ConflictPolicy` `Ask` / `AutoNewest` / `AlwaysLocal`. Restore always snapshots the current save first.
- Games.json writes go through `edit_games_json` (dated backup, keeps the newest 20, `json.dump(indent=4, ensure_ascii=False)`); # note lines are dropped on save.
- `Progress` is a terminal-only, self-clearing progress line shown after `Settings.ProgressAfterSeconds` (default 2). It is silent without a TTY or when launched by Steam (`launched_by_steam`). Use `with Progress(label, total=n) as bar: bar.step(name)`; nested ones share the line.
- `upgrade` installs a zip package: `PROGRAM_FILES` replaced (old copies go to `Backups/Program versions/v<old>_<stamp>`), `MERGE_FILES` merged, user data untouched. `categories.py` and `switchunify.py` are listed in `PROGRAM_FILES` but missing from the repo and the live folder.
- The version is `__version__` in `savemanager.py`: 14.6.1 on `main` (commit `a3445e4`).
