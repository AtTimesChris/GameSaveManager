# Architecture — Game Save Manager 14.6.1

Checked against `savemanager.py` 14.6.1 (2026-12-02). The code wins: if this file and the code disagree, fix this file.
Safety and approval rules are in `AGENTS.md`.

## 1. Files and modules

- `savemanager.py` (~5,500 lines) is the whole program: CLI (argparse subcommands at the bottom), menu,
  backup/restore/sync, Steam launch wrapper, upgrade installer. `healthcheck.py` (health/dashboard/verify),
  `findsaves.py`, `gameinfo.py`, `steamsetup.py` receive the main module as `sm`
  (`module.run(sys.modules[__name__], ...)`); keep that interface.
- Paths are relative to `SCRIPT_DIR` (the script's folder): `Games.json`, `MyIDs.json`, `SwitchTitles.json`,
  `EmulatorTitles.json`, `Categories.json`, `State/<device>.json` (last-synced digests = "base"),
  `State/<device>-menu.json`, `Logs/<device>/`, `Logs/crash.log` (any crash), `Backups/` (Games.json copies,
  `Program versions/`, `Packages/`).
- Device names come from `Settings.DeviceNames` (default `{"Windows": "PC", "SteamDeck": "Deck"}`).

## 2. Platforms

Platforms are `Windows`, `SteamDeck`, `Linux` (`detect_platform`). Per-device keys use a suffix: `Source` (Windows) /
`SourceSteamDeck`; the same for `BackupRoots`, `FallbackRoots`, `DeviceNames`, `SwitchSource…`, `PerFileSource…`.
- Windows: Windows paths and environment variables, non-Steam shortcuts, NAS by network path or mapped drive.
- Steam Deck: Linux paths, Steam launch options and shell scripts (`%command%`), mounted NAS, local fallback.
Shared code must not assume path syntax, process launch, permissions or mounts are the same on both.

## 3. Games.json expansion (virtual games)

`expand_games` = `expand_switch` → `expand_pergame` → `expand_perfile`:
- `SwitchSource` (yuzu/Eden/Suyu/Citron profile folder) + `SwitchRyujinxSource` → one `Switch - <name>` per title; the
  newest copy is the Source, the others are in `SwitchCopies` and kept in step by `keep_copies_in_step` after every
  backup/game exit (snapshot `…__Unify-<emulator>` first; off with `Settings.SwitchUnify: false`).
  Ryujinx's numbered folders are mapped by reading each folder's `ExtraData0` (title ID in bytes 0–7, save type at
  0x20: 1 = game save, 3 = device save, 2 = download cache) in `ryujinx_detect` / `add_detected_ryujinx` (off with
  `SwitchRyujinxAutoLink: false`); manual links in `SwitchTitles.json` are the fallback. Unmapped Ryujinx folders go to
  `Switch - Ryujinx other saves (<device>)`.
- `PerGameSource` → one game per sub folder (names in EmulatorTitles.json).
- `PerFileSource` + `PerFileGlob` → one game per file (each DuckStation `.mcd`, each Dolphin `.gci`), so different
  cards changed on different devices never conflict.

## 4. Backup layout

Per game, on the NAS (primary root) and on the local fallback root: `<game>/Current/`,
`<game>/Versions/<date>__<device>[__reason]/`, `meta.json` (written last: `digest`, `last_backup`, `last_device`),
`Save Information.txt`, plus per-device helper `.bat`/`.lnk`. A `PUSH_MARKER` file marks an upload in progress (other
devices skip the game for 2 h). Version pruning: `VersionCount`, `VersionThinAfterDays`.

## 5. Data flow

- What is copied: per game `Include` patterns, minus `Exclude` plus `Settings.GlobalExclude`; `SkipOn` / `--skip`
  leave a game out.
- While a game runs under `launch`, `start_timer_backups` backs up every `BackupIntervalMinutes` (game or Settings;
  0 = off) in a background thread.
- After a game, `post_game_backup` saves to the local fallback first, then pushes to the NAS within `NasPushSeconds`.
- `sync` pushes waiting local backups only where the NAS still equals the base digest.
- `syncall` (menu Y) = sync, then per game `analyze_for_pull` → upload (local newer), `do_pull` (NAS newer;
  pre-restore snapshot) or a conflict handled by `ConflictPolicy` (per game or Settings): `Ask` (default) /
  `AutoNewest` / `AlwaysLocal`.
- Restore always snapshots the current save first.
- Games.json writes go through `edit_games_json` (dated backup, keeps the newest 20,
  `json.dump(indent=4, ensure_ascii=False)`); # note lines are dropped on save.

## 6. Progress line

`Progress` is a terminal-only, self-clearing progress line shown after `Settings.ProgressAfterSeconds` (default 2;
the user set 3). Silent without a TTY or when launched by Steam (`launched_by_steam`).
Use `with Progress(label, total=n) as bar: bar.step(name)`; nested ones share the line.

## 7. Upgrade

`upgrade` installs a zip or folder (a bare name is looked for in `Backups/Packages`, the program folder, then
Downloads): `PROGRAM_FILES` replaced (old copies go to `Backups/Program versions/v<old>_<stamp>`, undo with
`upgrade --rollback`), `MERGE_FILES` (`Categories.json`, `SwitchTitles.json`, `EmulatorTitles.json`) merged, user data
untouched; used zips are kept in `Backups/Packages`. `categories.py` and `switchunify.py` are listed in
`PROGRAM_FILES` but missing from the repo and the live folder (the Tools menu items print "missing").
Old specs described `GameSaveManager-v{version}.zip`, `Backups/Previous Versions/`, `CHANGELOG.md`, `ModifiedFiles/`:
the installer does not use these.

## 8. Discovery checklist (before a code change, inspect what applies)

Entry points and CLI arguments · menu structure · functions and call graph around the target · config schema, parser,
writer, migration · path resolution and platform detection · backup/restore/sync sequence · conflict policy · NAS and
local fallback · Steam integration · background tasks · logging and exceptions · upgrade installer · existing tests and
fixtures. If the code differs from this file, report it and fix this file; never change code to match old notes.
