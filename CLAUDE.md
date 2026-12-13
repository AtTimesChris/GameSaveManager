# CLAUDE.md — Game Save Manager 15.2.0

Program version: `__version__` in `savemanager.py` (15.2.0). Shared working rules are in `~/.claude/CLAUDE.md`.

## Safety rules (this project)

- Relaxed rules, confirmed by the user 2026-12-06 and again 2026-12-07 (AGENTS.md, top section, overrides its
  sections 3 and 7): the main checkout `D:\Program Files - Mine\GameSaveManager` is the live project and holds the
  real `Games.json`, `MyIDs.json`, `State/`, `Logs/`, `Backups/`. Program files and documents in it may be changed
  without a written proposal; take a dated backup of each file first and keep a short `ROLLBACK.txt`.
  The user's data (`Games.json`, `MyIDs.json`, title lists, `State/`, `Logs/`, `Backups/`, saves, the NAS) is never
  changed or removed by hand: flag and ask.
- New versions are built and tested in `Testing/<planned version>/` inside the live folder (git-ignored, never
  packaged), then installed with the program's own Upgrade. The older sibling `GameSaveManager-Testing` still holds
  the earlier harness and `Evidence/`.
- Tests run on copies with synthetic data in a temporary or `Testing/` work folder: before running test code, prove
  every path (SCRIPT_DIR, Games.json roots, save sources, NAS, Steam) resolves inside that folder (AGENTS.md §3.4).
  Unprovable = do not run. Starting the installed program itself shares settings with the NAS (14.7.0).
- Preserve every existing feature, interface, default, menu number and config key (AGENTS.md §4). Menus and the
  Settings list (`SETTING_ITEMS`) are numbered: append new items at the end, never insert.
- Always ask first (AGENTS.md §2.2): installing anything; environment, registry, service, scheduled-task or Steam
  changes; any command whose writes may leave the testing workspace; sending project files, logs or saves to outside
  services.
- Commit and push after each tested, installed update without asking (user, 2026-12-08), checking first that nothing
  compromising is staged; never a force push; never commit `Games.json`, `SwitchTitles.json` or other user data.
- Read-only for the user's sake: `C:\Users\chris\Documents\PCSX2\memcards` and the Manic Emu iCloud folder
  `D:\Clouds\iCloudDrive\iCloud~com~aoshuang~manicemu` (never delete there; written once on 2026-12-13 because the user asked: ask each time).
- Claude Code worktrees (`.claude/worktrees/`) hold only git-tracked files (no Games.json, State, Logs, Backups,
  `.agents/skills`, `V14-GUIDE.txt`, `NasMount.sh`): not a runtime sandbox, may lag `main`. A hook blocks writing to
  the main checkout from a worktree session.
- `D:\Program Files - Mine\CLAUDE.md` (parent folder) is another project (Local SessionKeeper): ignore it here.

## Commands

Python 3.11 standard library only; no build, linter or dependencies.

```powershell
python savemanager.py                 # interactive menu (GameSaveManager.bat / .sh do the same)
python savemanager.py version
python savemanager.py <command> -h
python -m py_compile savemanager.py healthcheck.py findsaves.py gameinfo.py steamsetup.py
python -B -I tests/run_all.py                                   # whole test suite on a temporary copy
python -B -I tools/release.py --overlay Testing/<version>        # tests + upgrade zip, stops at a failure (--install: also installs)
```

Tests are in `tests/` (since 14.7.3): `run_all.py` copies the program files only (no Games.json, State, Logs, Backups)
to a temporary folder and runs every `test_*.py` there; `common.py` refuses to load the live folder. A new version is
built in `Testing/<version>/` (patch script, diff, package) and its test file is added to `tests/`. Older harness in `GameSaveManager-Testing\Tests`:
`make_fixture.py <Baseline|ProjectCopy> <n>` + `harness.py <Run folder> flow|health` + `compare.py flow|health`
(old vs new output on synthetic data), `tty_test.py` (progress line), `emu_split_test.py` (per-file / Switch setup),
`ryujinx_auto_test.py`, and read-only dry runs against the live config (`dryrun_emulators.py`,
`dryrun_switch_report.py`). The harnesses assert that all paths stay inside the testing workspace.

## Architecture in brief (detail: docs/ARCHITECTURE.md)

- `savemanager.py` (~9,400 lines) is the program: CLI (argparse at the bottom), menu, backup/restore/sync, Steam
  launch wrapper, upgrade installer. `healthcheck.py`, `findsaves.py`, `gameinfo.py`, `steamsetup.py`, `romm.py`, `instep.py`, `pcwatch.py` receive the main
  module as `sm` (`module.run(sys.modules[__name__], ...)`); keep that interface.
- Paths are relative to `SCRIPT_DIR`. Platforms `Windows` / `SteamDeck` / `Linux`; per-device keys use a suffix
  (`Source` / `SourceSteamDeck`).
- `Games.json` is expanded at load into virtual games (Switch titles, per-game folders, per-file memory cards).
- A game's backup folder is always found with `game_dir(root, name)` and a backup root is always walked with
  `game_folders(root)` (14.8.0, grouped folders): never build `root / safe_name(name)` or call `root.iterdir()`.
- The NAS program folders are always found with `nas_dir(primary, NAS_SETTINGS | SHARED_FOLDER | NAS_UPDATES)` (14.8.6:
  they may live in one `_GameSaveManager/` folder, and do since 2026-12-09): never build `primary / NAS_SETTINGS`,
  and never take a program folder's `.parent` as the NAS root (14.8.7 bug fix). The layout file is found with
  `layout_file(root)` (14.8.9: `_GameSaveManager/layout.json` on the NAS, the old root file elsewhere).
- Gaming mode (`big_menu`, 14.8.16): a short first screen with folders (user, 2026-12-12: nothing may need scrolling). Put a
  new item in the folder it belongs to; every screen must fit 88 x 30 (test_14816 draws them all). Tests choose lines
  by name (key `pick:<text>`), never by position. `done()` logs `BIGDONE <label>: ok | code N | error`.
- Steam's Exit game on the Deck kills `launch` with the game, so nothing after `subprocess.run` is certain to run:
  anything that must happen after a game also belongs in `cmd_launchwatch` (14.8.17, the watcher; it loads no settings
  while the game runs and logs WATCHER / WATCHED, never START / END). `launchgroup` has the same (15.2.0, `watched_group`, lock `Group - <name>`). `launched_by_steam()` is False inside `launch` on
  the Deck: Steam gives its variables to the game only.
- More tools are numbered by the order they are appended (numbers differ per device: the Deck has a desktop-icon
  item); headings group them by label (`TOOLS_SECTIONS`), so never group or test by fixed numbers.
- A save that cannot become the shared copy is kept as `Versions/<date>__<device>__ConflictCopy` (pinned) and
  remembered in `State/<device>-conflicts.json` (`note_conflict`, `waiting_conflicts`, `keep_mine`, `settle_one`).
- "Known here" (base = the NAS copy) does not mean "newer here": `behind_shared` (14.8.20) finds an older save; every state goes through
  `analyze_for_pull`. A choice "keep mine" is stored with `keep_mine` and used up by the upload.
- Ryujinx folders: `ryujinx_index` (its own list, imkvdb.arc) decides, ExtraData0 and dates only without it (14.8.21). The folder used
  per game is kept in `State/<device>-ryujinx-folders.json`; a change is put to the user before anything is uploaded.
- Keep in step (`instep.py`, 15.0.0): `Settings.StepGroups` links folders or files of one game on this device (emulators, recomps). The base
  fingerprint in `State/<device>-instep.json` decides which copy changed, never the date; unsure = ask (`step_waiting`, NEEDS YOU). Called only
  through `step_now` (before / after a game, backup, Sync all, end of `apply_restore`). `Save folders.md` (git-ignored) lists every folder.
- PC watcher (`pcwatch.py`, 15.1.0; setting `PcWatch`, off until `pcwatch --install`): compares program names only, starts `savemanager.py` for the
  work, and leaves a game to `launch` while its launch lock is in use. Everything outside is handed into `Watcher(...)`: test it with an invented list.
- Work that writes saves or backups from a new place takes `save_turn("backup")` / `save_turn("instep")` (15.1.0; `@in_turn` on the commands, restore
  and post-game backup); Games.json edits take `save_turn("settings")` (15.2.0). Two programs of this folder never do it at once. Never hold a turn while
  a game runs. Temporary copies end in `.gsm-part`; never delete a `.part` / `.tmp` that `is_our_temp` does not call ours.
- `SessionHandoff.md` is a running journal (user, 2026-12-09): add an entry after every finished piece of work, every
  decision and every change of task, with the four headings What was done / Decisions made / Open threads / Errors.
- Steam: only the profile logged in last (`steamsetup.current_profile_files`, loginusers.vdf); never every
  `userdata` folder (the PC has 6 profiles and a copy called `Res2 Backup`; 85799292 is the user's).
- Program files are flat (no sub folders): the installed version's installer copies them and cannot make folders.
  Pictures live base64-encoded in `artwork.py` and are unpacked into `art/` (git-ignored); the source pages and
  the Edge render script are in `tools/art/` (`make_html.py`, `render.py`, `build_artwork_py.py`).
- A new program file must be added to `PROGRAM_FILES` (and to `FILES` in `tests/run_all.py`); the installer that copies
  files is the OLD version's, so 14.8.2 reads the new version's list and restores a missing file at start.
- Switch emulators are kept in step (`SwitchUnify` true since 2026-12-12; `SwitchUnifyHold` = title IDs left alone). An upload
  that looks like another game's save is stopped in `wrong_save` (direct backup) and `stop_wrong_upload` (local -> NAS); never
  add a way to the NAS without it. File dates on the NAS are upload times: judge age by `newest_save_time` in meta.json.
- `RomM.json` (address, token, links) is local to a device: never read it aloud, share it, back it up to the NAS or commit it.
- Games.json writes go only through `edit_games_json` (plus `repair_pasted_paths` at load and the shared-settings
  merge, both with a dated copy first).

## Document map — read only the section you need (find the heading with Grep)

| Need | Read |
|---|---|
| Current state, unfinished work, what waits on the user | `SessionHandoff.md` (short, read whole) |
| Planned features and ideas | `docs/TODO.md` |
| Every command and its options (made by `tools/commands_doc.py`; run it after adding a command) | `docs/COMMANDS.md` |
| What the user tests by hand, and how a release is tested (update it with every feature) | `docs/TESTING.md` |
| Which tests are done, failed or open: run `python -B -I tools/check_testing.py` (skill `/check-testing`), never read the logs by hand; a new feature adds its lines to `docs/testing_checks.json` | `docs/TEST_RESULTS.json` |
| What was removed or overwritten in the user's files (add an entry for every such edit) | `docs/DATA_CHANGES.md` |
| Design evidence (Ryujinx ExtraData, Switch phase 2, Manic Emu, PCSX2) | `docs/DESIGN_NOTES.md` |
| The PC watcher: how it works, what is left to do by hand | `docs/WATCHER_PLAN.md` |
| How to read a save and tell which copy is further (PS2 / PS1 cards, Switch, 3DS, GB ...); scripts in `Testing/save-tools/` | `docs/SAVE_FORMATS.md` |
| Every save folder on this PC, old leftovers, where the lost saves were (git-ignored, never commit) | `Save folders.md` |
| RomM link (calls, steps, open decisions) | `docs/ROMM_PLAN.md` |
| Data flow, backup layout, expansion, Progress, upgrade | `docs/ARCHITECTURE.md` |
| Permissions and approval scope | `AGENTS.md` §2 |
| Copying to / isolating the test workspace | `AGENTS.md` §3 + `.agents/skills/safe-staging` |
| Live-change steps and proposal template | `AGENTS.md` §3.5 and §7 |
| Task phases, definition of done | `AGENTS.md` §6, §15 |
| Regression matrix / diff review / packaging | `.agents/skills/regression-testing`, `change-review`, `upgrade-packaging` |
| Area rules (config, backup/NAS, conflicts, emulators, Steam, logs, versions) | `AGENTS.md` §8–12 |
