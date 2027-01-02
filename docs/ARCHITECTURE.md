# Architecture — Game Save Manager 14.8.6

Sections 1-6 and 8 checked against `savemanager.py` 14.6.8 (2026-12-06); the 14.6.9-14.7.0 additions (status,
program log, shared settings, section 7) checked against 14.7.1 on 2026-12-07; 14.7.2 to 14.7.5 additions on 2026-12-08; 14.7.6 on 2026-12-09. The code wins: if this file and the code disagree, fix this file.
Safety and approval rules are in `CLAUDE.md`, the technical rules by subject in `.claude/rules/`.

## 1. Files and modules

- `savemanager.py` is the main program: CLI (argparse subcommands at the bottom), menu,
  backup/restore/sync, Steam launch wrapper, upgrade installer. `healthcheck.py` (health/dashboard/verify),
  `findsaves.py`, `gameinfo.py`, `steamsetup.py`, `categories.py`, `switchunify.py` receive the main module as `sm`
  (`module.run(sys.modules[__name__], ...)`); keep that interface.
- Paths are relative to `SCRIPT_DIR` (the script's folder): `Games.json`, `MyIDs.json`, `SwitchTitles.json`,
  `EmulatorTitles.json`, `Categories.json`, `State/<device>.json` (last-synced digests = "base"),
  `State/<device>-menu.json`, `State/shared-base/` (14.7.0), `State/last-seen-version.txt` (14.6.9),
  `Logs/<device>/` (run logs and, since 14.6.10, `Program-YYYY-MM.log`), `Logs/crash.log` (any crash), `Backups/`
  (Games.json copies, `Shared/`, `Program versions/`, `Packages/`), `CHANGES.txt` (installed since 14.6.9).
- `pcwatch.py` (15.1.0; the Deck since 15.9.0): `run()` is the command (`--install`, `--remove`, `--status`, `--auto`), `Watcher` the work: every 5 s one list of
  program names (`running_programs`, ctypes), sessions per program, then `savemanager.py instep --yes` and `backup "<game>"` as programs of their own.
  `State/<device>-pcwatch.json` = sign of life, `.stop` = end; a Windows mutex keeps it to one (`only_one`, `let_go`). `Tray` (15.1.2) is the
  icon by the clock (its own thread and hidden window; setting `PcWatchTray`). On the Deck the list comes from /proc (`proc_programs`, also used by `launch` and
  keep in step), one service of the user's own (`game-save-manager-watcher.service`) starts it, fcntl keeps it to one, and there is no icon. Plan and reasons: `docs/WATCHER_PLAN.md`.
  With `LaunchHandsOver` (15.9.1, PC) `launch` gives what is left after the game to it: `hand_over` / `take_back` in savemanager.py, `handed_work` here, `finish_handed` does it.
- `save_turn(name, wait)` (15.1.0): `State/backup.turn`, `State/instep.turn` and (15.2.0) `State/settings.turn`, locked by the system while a program
  works (msvcrt / fcntl), so two programs of this folder never back up, sync, restore, bring in step or change Games.json at once. `backup`, `sync`,
  `syncall`, `apply_restore` and `post_game_backup` take it through `@in_turn`; `edit_games_json` takes "settings".
- A half finished upload (15.9.5): its marker `.push-in-progress.json` stays. The next backup of that device writes the missing record (`stopped_here`), the device whose save the
  record describes puts its files back (`make_whole`, not while the other one is still sending: 2 hours), and nobody can choose such a copy (`NOT_WHOLE`).
- Sync all (15.9.7): step 1 = `cmd_sync(quick=True)`: local backups that `in_step_already` knows to be in step are not asked about; step 2 = `analyze_for_pull` for every game, one listing and
  one record each, several at a time. `versions_here` / `read_sent`: which kept versions the NAS has already.
- `game_dir` (15.9.8) finds a game in a grouped root without a question: `names_in_root` is read once a minute, like the groups. Several questions at a time: `at_once`.
- Temporary files (15.2.0): `copy_atomic` writes `<name>.<6 random signs>.gsm-part` (15.9.0) (fsync, then rename), `write_json_atomic` `<name>.<pid>-<thread>.tmp`. `list_files`
  skips `.gsm-part`; `remove_leftovers` removes only what `is_our_temp` says is ours (never a game's own `.part` / `.tmp`).
- `Testing/` inside the program folder (git-ignored, never packaged) holds the builds up to 16.7; since 2027-01-02 the work is done in the program folder itself.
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
  backup/game exit (since 15.0.0 `instep.py` brings linked recomps and emulators in step before that; snapshot `…__Unify-<emulator>` first; off with `Settings.SwitchUnify: false`).
  Ryujinx's numbered folders are mapped by reading each folder's `ExtraData0` (title ID in bytes 0–7, save type at
  0x20: 1 = game save, 3 = device save, 2 = download cache) in `ryujinx_detect` / `add_detected_ryujinx` (off with
  `SwitchRyujinxAutoLink: false`); manual links in `SwitchTitles.json` are the fallback. Unmapped Ryujinx folders go to
  `Switch - Ryujinx other saves (<device>)`.
- `PerGameSource` → one game per sub folder (names in EmulatorTitles.json). With `PerGameGroup` (16.7, PS3 and PSP) all folders that begin with the same ID are one game: its `Source` is the whole folder and `Include`
  names its own (`BLUS30903*/*`), `PerGameBase` marks it. Ask `group_folders(game)` where its folders are, never its `Source`.
- `PerFileSource` + `PerFileGlob` → one game per file (each DuckStation `.mcd`, each Dolphin `.gci`), so different
  cards changed on different devices never conflict.

## 4. Backup layout

Grouped roots (14.8.0): a backup root that holds `_GameSaveManager layout.json` (`{"groups": [[name prefix, sub folder],
...]}`) keeps a game whose name starts with a prefix in `<root>/<sub folder>/<game>/` (for example
`Emu/Switch/Switch - Metroid Dread`); other games stay directly in the root. `game_dir(root, name)` returns the
grouped folder, or the old place in the root while the game has not been moved yet, so a half-done move and a
device whose local root is not grouped both keep working. `game_folders(root)` lists the root's entries plus the
entries of the group folders instead of the group folders themselves. The layout file is re-read after 60 s.
`layout` previews, `layout --apply` writes the file and renames the folders (skipping one that is being uploaded or
played), `layout --undo` moves them back. `--apply` refuses unless every other device named in `DeviceNames` has a
`version.json` of 14.8.0 or newer on the NAS: older versions look only in the root. Each root (NAS, each device's
local folder) is grouped on its own.


Per game, on the NAS (primary root) and on the local fallback root: `<game>/Current/`,
`<game>/Versions/<date>__<device>[__reason]/`, `meta.json` (written last: `digest`, `last_backup`, `last_device`),
`Save Information.txt`, plus per-device helper `.bat`/`.lnk`. A `PUSH_MARKER` file marks an upload in progress (other
devices skip the game for 2 h); since 14.6.2 a direct NAS backup (`backup_one_game` on the primary root) writes it
too and removes it only after meta.json, so an interrupted backup stays flagged. Files in `Current` are copied with
`copy_atomic`; meta.json and `State/*.json` are written with `write_json_atomic` (temp file + rename).
Version pruning: `VersionCount`, `VersionThinAfterDays`; a version holding `PINNED.txt` is never pruned and
Pre-restore / Unify snapshots skip day-thinning (14.6.5).

## 5. Data flow

- What is copied: per game `Include` patterns, minus `Exclude` plus `Settings.GlobalExclude`; `SkipOn` / `--skip`
  leave a game out.
- While a game runs under `launch`, `start_timer_backups` backs up every `BackupIntervalMinutes` (game or Settings;
  0 = off) in a background thread.
- After a game, `post_game_backup` saves to the local fallback first, then pushes to the NAS within `NasPushSeconds`.
- `sync` pushes waiting local backups only where the NAS still equals the base digest.
- `syncall` (menu Y) = sync, then per game `analyze_for_pull` → upload (local newer), `do_pull` (NAS newer;
  pre-restore snapshot) or a conflict handled by `ConflictPolicy` (per game or Settings, `conflict_policy`): `Furthest` (default since 15.9.2) /
  `Ask` / `AutoNewest` / `AlwaysLocal`. Furthest = `furthest_side` → `saveread.settles`: only the readers in `saveread.SETTLES` may
  decide, slot by slot; anything they cannot read exactly, or that is further on both sides, is asked. A save that waits because you put it back
  on purpose (`never_by_date`) is decided by neither AutoNewest nor Furthest.
- `moved.py` (15.9.0, TODO 310): paths of this device that are gone but were used here, candidates from what the program knows (moved launchers, shared
  tails, the Quiver library), compared with the last backup; writes only through `edit_games_json` after a yes. A fetch into a folder that is gone
  leaves a note, so that the moved game is still found afterwards.
- `healthcheck.look_into` lists each NAS folder once per run for all checks; what waits for the NAS is decided by `sendwaiting.waiting` alone.
- Who changed a save is decided by digests (14.6.2): if this device's save still equals its base, any NAS
  difference is the other device's work, so `analyze_for_pull` says "pull" and `backup_one_game`
  returns `conflict` instead of uploading the older copy. Timestamps only decide within `AutoNewest` and the
  conflict message.
- One verdict (16.8, `tests/test_16_8_verdict.py`: 135 states, six askers): until 16.7 `pre_launch_check` had its own copy of `analyze_for_pull`. Where they differed, and what counts now:
  a marker of this device whose upload failed = not busy (was: the launch and the buttons of a held save waited two hours) · the age of a marker by the NAS's clock (was: not in the launch) · a first upload that was cut off and
  that 15.6.0 noted as whole (`adopted_from_v12` with a marker) = no copy, as `unfinished_upload` says to the senders (was: only in the launch). Kept different on purpose: the launch fetches nothing while a linked
  game waits for a choice, and does nothing with a record without files; the button of a save that is held for a choice shows both, also when Sync all would fetch.
- One sender (16.9, `tests/test_16_9_sender.py`: 216 states, both ways): until 16.8 `push_to_nas` (after a game) and `sync_game_folder` each had their own copy of the rules. Now Sync only asks `push_to_nas(whole_list=True)` and says its answer in its own words. Where they differed, and what counts now:
  - a failure: the marker stays and says "failed" (`give_up_upload`, called by the sender for any error, also Ctrl+C); the other device fetches nothing, the next send of this device needs no waiting time;
  - what a failed or cut-off upload left (`half_there`), or a copy noted as damaged, goes to Versions as `NotWhole`, never as an ordinary version; also when `replace_unfinished` makes a copy right whose record only was missing (that save may be nowhere else);
  - a first upload that an old version noted as whole is replaced after a game too; an empty copy or a save that is held here makes no extra version; a local record without a time is `stale_local`; a save that is a part of the copy on the NAS is "same"; "keep mine" counts for a save that was never in step; nothing new here since the last sync = the NAS counts, also when it was put back to an older save of this device (until 16.8 the sender after a game sent over it). One difference stays: two backups of one second, which only the sender after a game can tell apart.
  43 of 432 answers changed, all on purpose, all in rare states.
- The word of an answer (16.9): a fetch, choice or restore gives a sentence (`Said`, a `str`) with `.did`; who acts on it asks `did_what(answer)`.
- A fetch that was cut off while the entry got another save folder (16.9, random days 469, 439, 1434; older than 16.8): it is finished in the folder of then, and the save in the new folder is no part of it (`in_this_save`); the local backup is noted as fetched into that folder (`noted_as_fetched`), so that `from_new_place` asks. `place_in` compares places as paths, not as text.
- Launch gate (14.6.2): `PreLaunchMaxSeconds` still limits the pre-launch checks, but once `pre_launch_check` is
  asking or copying a save in (`enter_point_of_no_return`), `cmd_launch` waits for it; after a timeout the check is
  told not to ask or copy any more.
- Restore always snapshots the current save first. Each Pre-restore snapshot gets its own folder (14.6.3); game menu 9 (`undo_last_restore`)
  puts the newest `__<device>__PreRestore` snapshot back, or the version noted in `State/<device>-undo.json` (15.9.0: that held the same save).
- 15.9.0: `.push-in-progress.json` without a digest in meta.json = never whole (`unfinished_upload`), also in the local backup folder. meta.json:
  `seeded` = the NAS's save, not this device's; `not_counted` = folders in Current the digest leaves out (a place this device does not have);
  `gone` / `returned` = places that were here before / are back (`place_history`, `places_gone`, `place_came_back`: asks when the NAS has another one).
- 15.9.0: "nothing changed here" is decided in `unchanged_since_sync` only. A reason in `waits_for_choice` is never sent before a choice,
  one in `never_by_date` never settled by AutoNewest; `upload_settled` clears a note after an upload.
- Pull safety (14.6.4): `do_pull` and `pre_launch_check` copy a NAS save only when `nas_copy_complete` finds its files
  match meta.json's digest.
- Settings copy (14.6.4): `backup_settings_to_nas` after Backup all / Sync all writes Games.json, MyIDs.json, the
  title JSON files and `State/*.json` to `<NAS>/_GameSaveManager settings/<device>/<date>/` (14 days kept).
- Playing marker (14.6.3): during `launch`, `<NAS>/<game>/.playing.json` (device, started, heartbeat every 60 s);
  another device's launch asks before starting when it is fresher than 5 minutes (`PlayingWarning`, default on).
- Tidy-ups (14.6.3): `.part`/`.tmp` older than 2 h removed from the game's backup folder at each backup;
  `KeepLogDays` (default 0 = keep) deletes old logs at start.
- Games.json writes go through `edit_games_json` (dated backup, keeps the newest 20,
  `json.dump(indent=4, ensure_ascii=False)`); # note lines are dropped on save. Since 14.7.0 it also calls
  `share_settings` straight away, and `_save_local` writes Games.json when a merge brings changes from the NAS.
- Pasted paths (14.7.2): `load_config` and `read_games_json` first call `repair_pasted_paths`. It works on the raw
  text, line by line (`_PASTED_VALUE_LINE`: one text value per line): a value that starts like a Windows path
  (`_PASTED_PATH_START`: drive letter, `%VAR%`, `\`) and holds a single backslash gets them doubled
  (`_fix_pasted_path`). The `Name` key and # lines are skipped; nothing is saved unless the result parses; the copy
  from before goes to `Backups/Games.json/Games.json.bak-<stamp>-pasted-paths`.
- Commands added in 14.7.3, all read only for saves and backups: `versions <game> --compare A B` / `--extract N <folder>`
  (`collect_versions` orders by `version_time`, so v12 day-month-year folder names sort correctly since 14.7.4),
  `export <game>` (zip in `Backups/Exports`, the game's Include / Exclude), `testrules <game>`, `space`, `schema`
  (writes `Games.schema.json` from `KNOWN_GAME_KEYS` / `KNOWN_SETTING_KEYS`). `note_version_on_nas` writes
  `<NAS>/_GameSaveManager settings/<device>/version.json` when settings are shared; Status reads the other devices'.
  `problems.json` beside it (15.9.33, `otherdevices.py`): that device's open problems, `{"when", "last_sync", "problems": [{"text", "since"}]}`. `own_problems` makes it from State alone;
  `push_logs` sends it at the end of a command when it changed or is half a day old (`State/<device>-problems-sent.json`), the watcher also at its look at the NAS. What failed is noted by
  `note_trouble` in `State/<device>-trouble.json`. The reader is a background thread (`look_at_others`); the menus only show what it found (`SEEN`).
  Game menu 11 and 12 and three Tools items were appended (no number moved). `repair_pasted_paths` also handles
  several values on one line (`_PASTED_TOKEN`, keys left alone).
- Sync all preview (14.7.5): `syncall --preview` returns from `cmd_syncall` before step 1 into `syncall_preview`,
  which runs `analyze_for_pull` (read only) per game and lists upload / fetch / both changed / busy. It never calls
  `set_base`, `do_pull` or `post_game_backup`. Tools menu item appended last.
- Speed (14.7.6): reads from the NAS are done several at a time, never writes. `healthcheck.read_records` reads every
  game folder's meta.json once with 8 threads and feeds both dashboard lists and `pending_uploads` (dashboard 36 s ->
  6 s on the user's 550-folder NAS). `analyze_many` runs `analyze_for_pull` for all games with `Settings.CheckThreads`
  threads (default 6); `cmd_syncall` then re-runs `analyze_for_pull` on its own for every game that is not
  uptodate / busy / nopath right before acting, so no upload or fetch is decided on an older answer (preview 60 s ->
  17 s). `newer_on_nas` skips zips whose file name already shows a version that is not newer.
- Play time (14.7.6): `launch_owned` calls `record_session` after the game ends -> `State/<device>-playtime.json`
  (`{game: {seconds, count, last, sessions[30]}}`, sessions under 60 s ignored). `playtime` reads this device's file
  and the other devices' newest copy in `<NAS>/_GameSaveManager settings/<device>/<date>/State/`. `play_status`:
  the flag `Status` in the menu state (game menu 13: Playing / Finished / Dropped) or, without one, from the last
  play date (Playing <= 14 days, then "Not played for N days", "On hold" from 90).
- First share (14.7.6): `one_sided(mine, shared)` lists settings that exist on one side only inside entries both
  sides have; `_share_one` shows them and asks K (keep all) / R (one by one, a refused one is removed from both
  sides); outside the menu the first share waits. Whole games that one side lacks are always taken.
- `remove_empty_folders` never raises (14.7.6): a folder Windows will not remove yet is tried twice and left.
- Repair (14.7.7): `find_repairs` (read only, 6 threads) compares each game's NAS record with the save on this device and
  a listing of the NAS `Current` folder. `refill` = record equals this device's save but files are missing: `repair --fix`
  copies them in and keeps the result only if `nas_copy_complete` passes; `marker` = an upload marker older than 2 h on a
  copy that passes; `ask` = damaged and this device cannot vouch for it (only listed). `--deep` reads every copy.
  `local_backup_waiting` (Status, preview) decides "waiting" by digest, not by date.
- Gaming mode (14.7.7): `gaming_mode()` (gamescope env, `SAVEMANAGER_BIG`) makes the start with no command open `big_menu`
  instead of `service_menu`. Input comes from `_key_reader` (termios / msvcrt) and `_pad_reader` (`/dev/input/js*`,
  `decode_pad_event`) through a queue. 15.4.0: the normal menus run there too, `ask` goes to `big_ask` (docs/GAMING_MODE.md). `relaunch_in_terminal` adds `--fullscreen` to Konsole there.
  Not yet run on a Deck.
- One game from the NAS (14.8.1): `pull_now(game, config, platform, choose)` = `analyze_for_pull` + `do_pull` for one game
  (game menu 14, `pullnow`, gaming mode); `choose` is only called for a conflict and answers nas / mine / None.
- Unfinished sessions (14.8.1): `unfinished_sessions` lists launch locks whose process is gone; the menu start asks
  (Y / N / D), gaming mode shows a line; `back_up_unfinished` runs `post_game_backup` and removes the lock.
- Gaming mode screens (14.8.1): every screen is `big_choose(title, lines, next_key, note, start)`; `big_menu` adds RECENT
  GAMES (per game: back up / get the other device's save) and SAVES CHANGED ON BOTH DEVICES (`analyze_many`, then
  `pull_now` with a controller choice). The first five lines keep their 14.7.7 positions; QUIT is last.
- RomM (14.8.1, `romm.py`, run through `run_module`): `RomM.json` holds address, token, `links` {game: rom_id ...} and
  `base` {game: MD5 both sides last agreed on}. `plan_one` reads the local file's MD5 and the newest save in slot
  `GameSaveManager` (`GET /api/saves?rom_id=&slot=`) and decides upload / download / conflict / same exactly like the
  NAS logic does with digests. Upload: `POST /api/saves` (multipart `saveFile`, `overwrite=true`). Download: content is
  checked against RomM's `content_hash`, `post_game_backup` runs first (the old save stays in Versions), the file is
  replaced atomically, `post_game_backup` runs again. Single-file saves only. Details: `docs/ROMM_PLAN.md`.
  14.8.4: `link_all` reads every ROM of the matching platforms once (`PLATFORM_OF_PREFIX`), `suggest` matches by GameCube
  code (ROM title ID, `[CODE]` in the file name, then `GAMECUBE_CODES`), Switch title ID, then `title_score` (>= 0.72;
  numbered / remastered titles must agree). A link's `slot` (default `GameSaveManager`) is `GameSaveManager - <file>` when
  another linked game uses the same ROM.
  14.8.6: `save_payload` decides file or zip (a save location that is a folder = zip; a link's `kind` wins, no `kind` =
  made before 14.8.6 = file). Zips: `zip_bytes` (stored, sorted, 1980 date: same files = same MD5) and `zip_targets`
  (every name through `SaveSet.target`, must stay inside a save location). `plan_one` adds `gone` (base known, nothing
  here). `auto_sync` = the no-questions sync behind `sm.romm_auto_sync` (setting `RommAutoSync`), called at the end of
  `cmd_syncall`, after `pre_launch_check` and after the post-game backup; it only logs.
- Installer (14.8.2): `package_program_files(new_dir)` = this version's `PROGRAM_FILES` plus the list inside the
  package's savemanager.py; `restore_missing_program_files()` at start takes a missing `.py` from this version's
  package in `Backups/Packages` (same version only, must compile).
- NAS program folders (14.8.6): always reach them with `nas_dir(primary, NAS_SETTINGS | SHARED_FOLDER | NAS_UPDATES)`,
  never `primary / NAS_...`: it returns `<NAS>/_GameSaveManager/<settings|shared|updates>` once moved, the old name
  otherwise (per folder). `layout --apply` moves them when `devices_behind(..., PROGRAM_DIR_MIN_VERSION)` is empty.
- Upgrade list (14.8.5): `package_versions` returns each version once (this device's copy before the NAS; NAS `older`
  included); menu U shows one line for a newer version and `A` for all. `tidy_nas_updates` keeps the newest three
  `GameSaveManager-v*.zip` in the NAS updates folder and moves older ones to `older/` (never deletes).
- Tests and packaging (14.7.3): `tests/run_all.py` (15 test files on a temporary copy), `tools/build_package.py`
  (zip from the live program files, `--overlay` for the tested copy; checks required files, compiles, CHANGES.txt).
- Commands added in 14.7.2 (read only apart from the zip): `versions <game>` (`cmd_versions`), `bundle`
  (`cmd_bundle`, zip in `Backups/Support`, user name / IPs / server names blanked), `status --problems` (exit code 1).
  `config_notes` feeds the Status list "worth a look"; `warn_low_space` runs at the start of Backup all and Sync all.
- Status (14.6.9): `cmd_status` (menu and `status` command) is read only: NAS reachable, clock difference, waiting
  uploads, games played elsewhere, unfinished uploads, newer program, shared settings; since 14.7.1 also free space
  of both backup folders (warning under `LOW_SPACE_BYTES`, 2 GB) and `config_typos` (keys in Games.json that are
  near misses of `KNOWN_GAME_KEYS` / `KNOWN_SETTING_KEYS`; a new key the program reads must be added there).
- Program log (14.6.10): `plog` writes `Logs/<device>/Program-YYYY-MM.log` (starts, ends, menu answers, errors);
  `_ProgramLogTee` wraps the screen and also logs every finished line that matches `PROBLEM_WORDS`. A failing tool
  in the Tools menu is caught and logged.
- Shared settings (14.7.0): `share_settings` keeps `SHARED_FILES` (Games.json, MyIDs.json, Categories.json,
  SwitchTitles.json, EmulatorTitles.json) in step with `<NAS>/_GameSaveManager shared/`. Per file, `_share_one`
  runs `merge3(base, mine, NAS)`: base = `State/shared-base/<file>`; dicts merge per key, Games per `Name`; when
  both sides changed the same value this device's is kept and logged, and the old NAS copy goes to
  `<shared>/history` (20 kept). `LOCAL_ONLY_SETTINGS` (SharedConfig, DeviceName, HolidayMode) never leave the
  device. Runs at start (not for `launch`, `launchgroup`, `upgrade`) and at exit; the first share with
  differences, and a Games.json with # notes, wait for the menu. Off with `Settings.SharedConfig: false`, in
  Holiday mode, or when the NAS is not reachable. 14.7.1: a file missing here is fetched again (base forgotten),
  `_nas_copy_still` re-reads the NAS copy just before saving (changed = wait for the next run), and Games lists
  holding two equal names are not merged per name. Open design gap: `docs/TODO.md` item 95.

## 6. Progress line

`Progress` is a terminal-only, self-clearing progress line shown after `Settings.ProgressAfterSeconds` (default 2;
the user set 3). Silent without a TTY or when launched by Steam (`launched_by_steam`).
Use `with Progress(label, total=n) as bar: bar.step(name)`; nested ones share the line.

## 7. Upgrade

`upgrade` installs a zip or folder (a bare name is looked for in `Backups/Packages`, the program folder, then
Downloads): `PROGRAM_FILES` replaced (old copies go to `Backups/Program versions/v<old>_<stamp>`, undo with
`upgrade --rollback`), `MERGE_FILES` (`Categories.json`, `SwitchTitles.json`, `EmulatorTitles.json`) merged, user data
untouched; used zips are kept in `Backups/Packages`. Since 14.6.3 the installed zip is also copied to `<NAS>/_GameSaveManager updates`, which
Upgrade searches too, so the other device can install it from there. `categories.py` and `switchunify.py` are back in
the package since 14.6.10, and Upgrade warns when a `REQUIRED_FILES` entry is missing after an install.
15.9.34: every program file is written beside the old one first and then renamed, `savemanager.py` last (`put_program_files`); one that cannot be replaced puts all back. The
package is kept before that and shared on the NAS after it. `--rollback` does the same with the newest kept version that is whole.
Since 14.7.1 a damaged zip, or a `.py` in the package that does not compile, is refused before anything is copied,
and an older package is announced before the question; since 14.7.2 the files that differ from the installed ones
are listed first, and What's new shows every CHANGES.txt section newer than `last-seen-version.txt` (60 lines at most). (`NasConnect.bat` was taken off `PROGRAM_FILES` in 15.2.0: it never existed.) The first start after an Upgrade
shows the top 25 lines of `CHANGES.txt` once (`show_whats_new`, 14.6.9); the menu says when a newer version is in
the NAS updates folder (`newer_on_nas`, 14.6.4).
Old specs described `GameSaveManager-v{version}.zip`, `Backups/Previous Versions/`, `CHANGELOG.md`, `ModifiedFiles/`:
the installer does not use these.

## 8. Discovery checklist (before a code change, inspect what applies)

Entry points and CLI arguments · menu structure · functions and call graph around the target · config schema, parser,
writer, migration · path resolution and platform detection · backup/restore/sync sequence · conflict policy · NAS and
local fallback · Steam integration · background tasks · logging and exceptions · upgrade installer · existing tests and
fixtures. If the code differs from this file, report it and fix this file; never change code to match old notes.
