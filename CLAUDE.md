# CLAUDE.md — Game Save Manager 16.7

Game Save Manager: a Python 3.11 program (standard library only, text menus) that backs up, versions and syncs game saves between
a Windows PC and a Steam Deck through a Synology NAS (local fallback), including emulator and recomp saves, with conflict handling,
restore, a Steam launch wrapper and a watcher for games opened outside it (PC and Deck). Version: `__version__` in `savemanager.py`;
the first line of this file and of README.md name it too. The general rules (cause first, how changes are shown, data safety,
what was not tested, commit and push) are in the global `~/.claude/CLAUDE.md`.

## Commands

```powershell
python savemanager.py                 # interactive menu (GameSaveManager.bat / .sh do the same)
python savemanager.py version
python savemanager.py <command> -h
python -B -I tests/run_all.py [folder]                          # whole suite on a temporary copy (a folder must hold every program file)
# --only word,word: only the files with that word in the name. GSM_TEST_JOBS=8 in the environment: more test files at a time (default 4), about a minute on this PC
python -B -I tools/release.py --overlay Testing/<version>        # suite + package, stops at a failure (--install: also installs and tests again)
python -B -I tools/build_package.py --overlay Testing/<version>  # only build the upgrade zip
python savemanager.py upgrade Testing/<version>/GameSaveManager-v<version>.zip   # install (old version kept, upgrade --rollback)
python -B -I tools/check_testing.py                             # which of the user's screen tests the logs prove (skill /check-testing)
python -B tools/random_days/many.py 10 120 1 new,new 1 direct    # random days on made-up devices, about a minute (options at its top: also steps, switch, watch, sender, upgrade)
python -B tools/random_days/together.py 25 2 1                    # two programs on two devices at the same moment (real processes), half a minute; words: steps, switch, kill
python -B AutoTester/offscreen_tester.py [--list] [--only ID ...]  # the user's test steps run on a sandbox copy, marks [~] 🤖 in TESTING.md
```

The AutoTester (`AutoTester/`, from `D:\Program Files - Mine\zzz AutoTester`; never change its shared files) runs steps from
`AutoTester/autotest_project.py` on a copy of the program in `AutoTester/sandbox` (made-up games, NAS and home folders, proven before
every step). A new feature adds a step there with its TESTING id. On-screen steps take the mouse and keyboard: only with the user's yes.

Tests are in `tests/test_<version>.py`; `run_all.py` copies the program files only (no Games.json, State, Logs, Backups) to a temporary
folder, and `common.py` refuses to load the live folder. GitHub Actions (`.github/workflows/tests.yml`) runs them at every push of `main` or `ci/**` on Windows and on
Linux (Python 3.14 there), and `tests/deck_real.py` with real services as a user `deck`: look at it after a push (`gh run list`). A check must pass there too: log files
and version folders are named by the second, and on a fast machine two steps share one.

## Rules

- **Test notes are always complete (user, 2026-12-15):** every test says what is tested, why, what should happen and what did happen. A new
  AutoTester step gets its texts in `docs/test_notes.json` (what you saw in a picture or checked by hand: `"seen"`), then
  `python -B -I tools/test_notes.py` writes `docs/TEST_NOTES.md` (the AutoTester runs it too). A new test file says the same at its top.
- **The user's data is never changed or removed by hand:** `Games.json`, `MyIDs.json`, the title lists, `State/`, `Logs/`, `Backups/`, the
  saves, the emulator folders and the NAS. Flag it and ask. The program itself changes them only through its own code
  (`edit_games_json` for Games.json). Every such edit that the user approves is written down in `docs/DATA_CHANGES.md`.
  Read only, always: the Manic Emu iCloud folder. PCSX2's memory cards are not (the user, 2027-01-01): the program backs up, restores and keeps them in step like any other save. By hand
  only for what the user asked, with PCSX2 closed and a copy of the card kept first.
- **Tests use copies with made-up games and saves**, never the real ones. The installed program is run for real only to look (status,
  a timing, the watcher started by the user's choice): starting it shares settings with the NAS.
- **Releases:** build in `Testing/<version>/` (git-ignored; a patch script and the changed files), add `tests/test_<version>.py`, run the
  whole suite once on the package (0 failed), install with Upgrade, compare every installed file with the package (no second suite: user, 2026-12-23; `--again-installed` runs one), then commit and
  push without asking (user, 2026-12-08). Never a force push. The package goes to the NAS for the Deck by itself.
- **Ask first:** Windows start-up, registry, scheduled tasks, Steam shortcuts and settings, the NAS layout, anything installed from
  outside, and sending files, logs or saves to an outside service. `pcwatch --install` is run by the user in their own terminal.
- **Keep what works:** every feature, command, default, menu number and config key stays. Menus and `SETTING_ITEMS` are numbered:
  new items go at the end. Python standard library only.
- **The GitHub project is public:** no addresses, Steam ids, user folders, `RomM.json`, Games.json or title lists in tracked files
  (`.gitignore` lists them; `Save folders.md` stays local).
- When code and documents disagree the code wins: fix the document.

## Working overnight (when the user starts a run)

The brief is pasted by the user from `D:\Program Files - Mine\zz Overnight prompts for Projects\next-week\prompt-GameSaveManager.md`
and replaces "cause first" and "ask before committing" for that run only. Standing rules for such a run: work only in a git worktree
`Testing/overnight-<date>` on its own branch; status file `Testing/OVERNIGHT_STATUS.md` (not committed); no install, package, push
or merge (those are for the user in the morning); never run the installed program or the watcher on real games; questions go in the
status file, never wait for an answer. The work queue is `docs/TODO.md`: items marked **[overnight]** first, then the open items
from 260 on. In the morning: the user reads the report, then says whether to merge the branch into `main` and install it.

## Architecture in brief (detail: docs/ARCHITECTURE.md)

- `savemanager.py` (~15,000 lines) is the program: CLI (argparse at the bottom), menu, backup/restore/sync, Steam launch wrapper,
  upgrade installer. `healthcheck.py`, `findsaves.py`, `gameinfo.py`, `steamsetup.py`, `romm.py`, `instep.py`, `pcwatch.py`, `moved.py`, `editgame.py` receive the
  main module as `sm` (`module.run(sys.modules[__name__], ...)`); keep that interface.
- Program files are flat (no sub folders; the Deck's older installer would skip them, and the Steam shortcuts and the watcher point at the root): the installer copies them and cannot make folders. A new program file goes in
  `PROGRAM_FILES` (the suite, the package and the AutoTester read that list; a missing file fails the suite). Pictures live base64-encoded in `artwork.py`, unpacked into `art/`.
- Paths are relative to `SCRIPT_DIR`. Platforms `Windows` / `SteamDeck` / `Linux`; per-device keys use a suffix (`Source` / `SourceSteamDeck`).
- `Games.json` is expanded at load into virtual games (Switch titles, per-game folders, per-file memory cards).
- A game's backup folder is always found with `game_dir(root, name)` and a backup root walked with `game_folders(root)`: never
  `root / safe_name(name)` or `root.iterdir()`. NAS program folders: `nas_dir(primary, NAS_SETTINGS | SHARED_FOLDER | NAS_UPDATES)`,
  never `primary / NAS_SETTINGS` and never a program folder's `.parent`. The layout file: `layout_file(root)`.
- Conflicts: a save that cannot become the shared copy is kept as `Versions/<date>__<device>__ConflictCopy` and remembered in
  `State/<device>-conflicts.json` (`note_conflict`, `waiting_conflicts`, `keep_mine`, `settle_one`). "Known here" does not mean
  "newer here": every state goes through `analyze_for_pull` (`behind_shared` finds an older save).
- The local backup follows the save (15.8.1): Sync sends the local backup folder, not the save. Whatever replaces a save (fetch, restore, choice) ends in
  `renew_local_backup`; before a send `renew_before_sending`; "keep mine" goes through `keep_this_save`, never `keep_mine` alone; Sync all
  sends it in the same run (`keep_and_send`, 15.9.19).
- Switch: emulators kept in step (`SwitchUnify`; `SwitchUnifyHold` = left alone). An upload that looks like another game's save is
  stopped in `wrong_save` / `stop_wrong_upload`; never add a way to the NAS without it. Ryujinx folders: `ryujinx_index` decides.
  NAS file dates are upload times: judge age by `newest_save_time` in meta.json.
- Keep in step (`instep.py`): `Settings.StepGroups` links folders of one game on this device; the base fingerprint in
  `State/<device>-instep.json` decides which copy changed, never the date; unsure = NEEDS YOU. Only through `step_now`.
  A save restored by hand wins there (`apply_restore(by_hand=True)`, 15.9.14); newer work that a linked program brings in after a fetch is this device's own, never `part_of`.
- `State/half-copy-<title id>.json` (15.9.33): {emulator's place: marks of the files} from before `keep_copies_in_step` touches a copy until it is whole. Whoever chooses the newest of several copies
  uses `copy_age`, never `newest_time` alone; `is_half_copy` for anything else that takes a copy as real work. The halfway note of a restore goes only after `after_put`.
- Upgrade and rollback (15.9.34): program files are written only by `put_program_files` (all or none, `savemanager.py` last). A kept version is whole when `savemanager.py` is in it, because it is copied last.
  `State/upgrade-halfway.txt` names the kept version while files are replaced; when it is still there, the next Upgrade and `--rollback` use that one (`kept_before_cut`). A zip is read with `except Exception`: a damaged one raises more than `BadZipFile`.
  Order: make ready, `keep_package`, keep the old version, install, share on the NAS.
- The other device's problems (15.9.33, `otherdevices.py`): `problems.json` beside `version.json` on the NAS. Made from this device's files only, sent by `push_logs`, read in the background. A new kind of
  failure is told with `note_trouble`; nothing there may wait, ask or stop anything.
- PC watcher (`pcwatch.py`): started with Windows (Startup shortcut, `pythonw`, `--auto`; setting `PcWatch`, which a 15.1.x shortcut
  counts as on while it is never written), one per folder (a Windows mutex), an icon by the clock with a menu to stop it. It never asks; it runs `instep --yes` / `backup <game>` / `sync` (15.7.0: backups only on this PC, each once) as a separate program, leaves a game owned
  by `launch` alone and restarts itself after an Upgrade. Log lines start with `PCWATCH`. Design: `docs/WATCHER_PLAN.md`.
- The Deck's watcher (15.9.0) is the same `Watcher`: `proc_programs` reads /proc (also for `launch` and keep in step: only the program itself counts, never a folder or another
  word of that name), a service of the user's own (`pcwatch --install`, run by the user), fcntl keeps it to one, no icon, no fetch. `--status` names the games it cannot see.
- What the Deck's watcher does for games it cannot recognise (15.9.35): `as_known` gives an emulator every name it has on Linux (`EMULATORS`; `dolphin` alone is the file manager there); `Watcher.unseen` backs up a
  save that changed while no known program was open and rested five minutes, each change once (`--only-the-save`: an unknown emulator may be open, so no copy of one is written).
  A save that was never in step here never replaces the other device's by its date alone (`backup_one_game`, `both`). Every command that only answers is started with `NO_WINDOW` (`tests/test_deck_first.py` reads all files for it).
- The Deck fetches by itself (15.9.36, setting `DeckWatchFetch`): only while `Watcher.something_open` finds nothing (Steam's reaper, any emulator, a Windows program, `launch`); it is asked again right before files are
  replaced (`GAME_OPENED`, in `apply_restore`). Only in gaming mode (`desktop_mode`: on the desktop the name in Games.json is mostly the PC's), and never a save that Steam Cloud keeps. `refused` is only for a copy that is really not whole; anything else is tried again. Names for the user go through `shown_name` / `name_shown`.
- An entry of an emulator stands for many games (`entry_games`, 15.9.35): `launch` with its name works as `launchgroup`. `Versions/..__NotWhole` (`HALF_VERSION`) is what a cut-off backup left: never an ordinary version.
- `LaunchHandsOver` (15.9.1, PC, default off): `hand_over` leaves `State/<device>-launch-<game>.note`; the watcher renames it to `.taken` (its answer) and works only after that
  launch has ended, with a note that is still there. No answer in 12 s = launch takes it back and does everything. Never both, never nobody (`tests/test_1594.py`).
- Deck: Steam's Exit game kills `launch` with the game, so what must happen after a game also belongs in `cmd_launchwatch`
  (`launchgroup` the same: `watched_group`, lock `Group - <name>`).
- Work that writes saves or backups from a new place takes `save_turn("backup")` / `save_turn("instep")` (`@in_turn`); Games.json edits
  take `save_turn("settings")`: two programs of this folder never do it at once; never hold a turn while a game runs. Temporary copies end
  in `.gsm-part`; never delete a `.part` / `.tmp` that `is_our_temp` does not call ours.
- Gaming mode (`big_menu`): every screen fits 88 x 30 (test_14816 draws them); tests pick lines by name, never by position.
- Games put away (`Settings.PutAway`, 15.9.30): `available_games` leaves them out; whatever follows a played game (launch, watcher, a group, `backup <name>`) must still take them (`away=True`).
- More tools are numbered in the order they are appended (differs per device): never group or test by fixed numbers.
- Steam: only the profile logged in last (`steamsetup.current_profile_files`); never every `userdata` folder.
- Switch games called by a title ID keep that name (it is their NAS folder and sync base); `also_known` shows a name in brackets
  (SWITCH_ALSO, else the ROM file names in the emulators' game folders, `switch_names`, `State/switch-names.json`). Never rename them.
- `quiver.py` (15.3.0): Quiver ports against Games.json; save places from `recomplauncher.json` "saves" and Quiver's backups
  (`<Quiver>/Saves/*/quiver-save.json`); a whole AppData / home / Quiver folder is never a save place; changes only via `edit_games_json`.
- A backup's record (15.7.0): meta.json's digest is what `check_copies` found in Current, never a fingerprint taken from the save afterwards. Compare a
  record with `record_digest` (records from before 15.0 counted ExtraData0 / 1). Files go into a game's folder only through `copy_atomic`.
- Waiting backups (`sendwaiting.py`, 15.8.0): `waiting()` serves the PC watcher and the Deck's timer (systemd --user, `sendwaiting --install`, run by the
  user). `look()` runs every 15 minutes before anything is loaded: keep it free of the log and, when nothing waits, of the NAS.
- No save leaves the NAS without a version: an upload keeps the copy that is there unless this device holds it (`held_here`), the plain `backup` never lets a newer date win when
  both devices changed a save (15.9.0). Files of an older layout may lie beside the folders of a game with several save places: a list of backup files that is compared with a record or put in place goes through
  `in_its_places` (15.9.15). Whoever writes to a game on the NAS has it through
  `claim_upload` (15.9.22: the marker can be made by one device only, and the copy is still the one that was decided about; None = not now), never `mark_busy` alone; a fetch looks at
  `upload_state` before and after reading. Try a change here with `tools/random_days/together.py`. A record may name places that it does not count (`not_counted`: a card that is out); a fetch takes such a place whole or not at all.
- Another Switch profile (15.9.11): `switchunify.other_profiles` names a folder beside the one in Games.json only when it holds newer game saves and no entry uses it (the emulators make
  folders there that are no profiles).
- The daily check (15.9.10): `healthcheck.verify_some` through the watcher's `check_some`, notes in `State/<device>-checked.json`; it only reads, and says nothing certain while an upload
  marker is there. A copy noted as damaged is compared file by file and made right (`known_damaged`, `repair_damaged`, 15.9.12): by its record alone it looks "unchanged" for ever. It is a watcher problem with the key `damaged <game>` until a later check finds it right.
- Questions to the NAS are the time a user waits (15.9.7): list a folder once (`os.scandir`), never ask for each file or version. Sync all's first step skips a game that
  `in_step_already` knows from this device's own files (`State/<device>-versions-sent.json`), because its second step looks at every game; plain Sync skips nothing. Count before and
  after with `tests/test_fewer_questions.py`. Backup all asks ahead (`look_ahead`, 15.9.16): that record only serves "nothing changed"; anything else reads it again at its turn.
- Edit a game (`editgame.py`, 15.9.6): `write` is the only way to Games.json there (old and new, notes, a yes); a new thing to change is one `edit_...` function and one line in
  `run`. Games that an emulator's entry makes (`Virtual`) have no entry of their own.
- A NAS that goes away (15.9.5): Windows calls it "not found" (codes 53, 67) as well, and Python 3.14 hides every error in `exists()`, `is_dir()`, `rglob()`. So an empty list of
  files is never a save: `apply_restore` refuses it, `nas_copy_complete` wants the record, or for a copy without one a folder that answers. A fetch or restore brings everything to
  this device first (`bring_here`, `gsm-fetch-xxxxxx.gsm-part` beside the save folder), then renames. Try a change here with the random days, option `drops`.
  Between those renames `State/<device>-halfway-<game>.json` stands; `finish_half_way` (15.9.18, at every start) ends what a power cut stopped, only when every file is still the old or already the new one.
- `doctor --fix` (`healthcheck.fix`, 15.9.17): one look and one question for each kind, then the command that already did it; a new repair is one more pair in `steps`. It decides nothing about a save itself.
- Another save folder for an entry (15.9.23): `from_new_place` compares the save there with the last backup here (`source` and `of_fetch` in its record, the folders made anew by a fetch, the versions); not newer work
  on that one = `NEW_PLACE` in NEEDS YOU, on every way to the NAS. Random days: option `moves`.
- The age of a marker or lock on the NAS is asked with `age_there` (the NAS's own clock, 15.9.27), never `time.time()` minus its date. A fetch or restore looks first whether a program holds a file
  open (`held_open`) and puts the old save back when it fails between two files (`put_back`).
- A save can change its layout (15.9.32: a file becomes a folder, or only capitals change, which is one file to Windows and a NAS, two to the Deck). In a backup folder the names in the way go first
  (`remove_first`, `make_room`, `right_capitals`); in a live save `what_goes` says what goes, `left_out_in_the_way` what must be kept besides the counted files. Never "copy, then remove the old names".
  Try a change here with the random days, option `shapes`. On Windows `Path.rglob` hides a second name that differs in capitals: use `os.scandir` / `os.listdir`.
- Whoever writes Games.json keeps its `#` note lines (`with_notes`, 15.9.28); the copy on the NAS has none.
- Shared settings are written only inside `sharing_turn` (a lock file on the NAS, two minutes) and `save_turn("settings")`, after `_as_read` says that both copies are still what was merged (15.9.24).
- Moved games (`moved.py`, 15.9.0): only paths this device used before, candidates from what is known (never a search over a drive), compared with the last backup, written after a
  yes. Python 3.14 answers no to `exists()` / `is_dir()` when a NAS is gone: decide about a NAS folder as `folder_there` does.
- `healthcheck.look_into` lists every NAS folder once for all checks; what waits for the NAS is decided by `sendwaiting` alone (`waiting`, `not_synced`; `here_only` for the menu).
- RomM: Sync all links by itself only certain matches (`romm.sure_links`: a Switch title ID, also in RomM's file name; a GameCube code,
  which RomM may keep as hex; a PS2 / PS1 disc code), and since 16.1 a name when nothing can go wrong (`sure_by_name`: whole name, one ROM, not taken, no save of it in RomM); other name matches wait for `romm link --all` or `romm update` (More tools).
- Gaming mode runs the normal menus too (FULL MENU, MORE TOOLS, SET UP; 15.4.0): every question must go through `ask()` (a module that
  asks itself needs a hook like `findsaves.ASK`). `read_question` turns the printed choices into lines, so print them as ` 1  text` /
  ` Q  Quit` and name Enter in the prompt ("Enter = cancel"): B must never start anything. Comparison: `docs/GAMING_MODE.md`.
- Game IDs (`gameids.py`, 15.4.0): one table for all systems; your names and found ones in `GameIDs.json` (shared, not tracked). Order:
  yours, built in, the emulators' lists (PCSX2, DuckStation, Dolphin), ROM file names (Switch). Tests set `GSM_GAME_LISTS=""`.
- Furthest save (`saveread.py`, 15.5.0): readers get {relative name: Path} and return facts; `judge` calls a copy furthest only when nothing in it is
  lower than elsewhere (never a date or size); general rules are `guess` ("probably"); `odd` names copies of another game. Comparing only reads;
  `use_copy` goes through `restore_version` / `instep.choose`. Every restore by hand ends in `choose_after_restore` (no answer = no; 15.9.3 / 15.9.4).
  When both devices changed a save, `conflict_policy` decides: `Furthest` is the default (15.9.2, the user's wish), then `Ask` / `AutoNewest` / `AlwaysLocal`. `saveread.settles`
  names a side only with a reader in `SETTLES` (every slot exact, nothing further on the other side, not damaged, not a new game); anything else is asked. A new reader goes
  into `SETTLES` only when it reports every slot, never only the best or the sum (six were refused in 15.9.4: `docs/SAVE_FORMATS.md`). `every_slot` is for the comparison screen only. A save put back on purpose is decided by neither (`never_by_date`). Every place where a save is chosen shows `sm.compare_lines` (one screen for all).
- Memory cards (`memcards.py`, 15.6.0): one fact per game on a card, always `guess`; "unread" keeps fingerprints, so a game that differs and cannot be
  read stops `judge`. Only text the game writes itself; a GameCube text is a date, never a play time. Echoes: place `OP_...` = the opening (20 hearts = the start).
- **16.0, both devices look after themselves** (reports and designs: SessionHandoff 16.0). Who makes a new shared save calls `tell_others` last (the bell, `last-upload.json`; the watchers `listen` each minute).
  Any way to or from the NAS asks `linked_hold` first: every entry of a linked game goes together (`linked_after_game`, note `State/<device>-linked-<group>.todo`, `finish_linked`). `linking.py` finds links:
  certain only by title ID, disc code, the same save now or a link on another device, never by a name; nothing is linked without a yes, both saves are kept first (`BeforeLink`).
- `hold_smaller` / `holds_less_there` (16.0): a save that lost much is not sent before a choice; it goes by itself only on proof. A new way to put a save in place calls `renew_local_backup(look=False)`.
- `solving.py` (16.0): `look` gives a token for exactly the saves shown, `choose` does nothing with another one; every button and screen goes through it (`choice_on_screen`, `replacing`), never `settle_one` / `pull_now`
  directly. Whatever replaces a save asks `something_runs` before and during the work. `apply_restore(seen=)` = the NAS state from before the look. A new watcher problem needs a line in `solving.KINDS`.
- Events: `note_event` / `event_line` / `what_happened` (one list); other devices only through `otherdevices.seen`, always a list, never "the other one": phone emulators may come.
- `saveread.compare_copies` is the only source of every comparison (screen, pop-up, panel). Whoever changes a reader raises `saveread.PROGRESS_FORMAT` (`progress_of` keeps what was read). `timeline`, `restore_one`.
- `deckpanel.py`: the plugin's page knows no kinds; format 1 stands at the top of the file and is only added to, for a new page the user must install a new zip. `panel --json` writes nothing and does not ask the NAS (`ONLY_LOOK`).
- `selfupdate.py` (Deck, off): `upgrade --auto`; exit 0 installed, 1 failed, 3 does not start and is back, 4 not now, 5 could not be put back. It stays the last block of `every_minute`. `newgames.py`: only known places, never a drive; tests set
  `GSM_NEW_GAMES=0`. `newdevice.py`: a new state of `analyze_for_pull` must be known there too. Play time is written only through `record_play` / `playtime.record`, each device its own file.
- `pcpanel.py` (16.1): the same page in a window on the PC. It draws format 1 and loads nothing: looks and actions are programs of their own (`Work`), so whoever adds a line or button to `deckpanel.py`
  adds it for both (parity check 2 in `tests/test_16_1_pc_panel.py`). `lines_of` = what is drawn, tested without a window. A game without a program name is asked about on the PC (`is_it_closed`, "then").
- A marker of an upload that this device left behind (`left_behind`: "failed" or its program is gone) is no "busy" (16.1); who catches an error of an upload calls `give_up_upload`. Reasons for the user go through
  `otherdevices.plain_why`, names through `said_name` / `named_ids`. The end of gaming mode is `leave_now` (os._exit); what must happen at the end is an `atexit`.
- How far an action of a panel is (16.2): `told_how_far` / `WORKS` in `deckpanel.py`, `tell_work` / `tell_count` in `savemanager.py`, one file `State/panel-work.json` that is there only while it works (older than a
  minute = nothing). A new long action gets its stages in `WORKS`. Since 16.3 the file in Decky is only a small part (`MAIN_PY`, `INDEX_JS`)
  that takes `BACK_PY` and `PAGE_JS` from the installed program (`panel --code`): change those two freely; raise `PLUGIN` and `LOADER` only when the small part itself changes.
- Backups during play (16.3): `every_minute` takes a save that rested (`QUIET_OPEN`) or at the latest after `OPEN_MOST`; `kept_open` = which save of a game was taken (two programs of one game). `session["saved"]` is the time
  from before the backup. Versions: `trim_versions(days=)` / `one_a_day`; whoever trims passes `version_days`.
- Installing while a game is open (16.3): the watcher and a launch load every part at their start (`load_parts`), so a new program file must be importable without doing anything. An Upgrade takes the turn "backup". Our own
  release rule: a game may be open, a backup may not run.
- Links by title ID (16.4 for the 3DS, 16.5: PS3, PS4, PSP, Wii, Wii U, PS2 folder cards): one table, `quiver.LAYOUTS`, read by `linking.of_titles`; a new system is one line there. Offered only for the same ID, and the folder is `<title>/<inner>`,
  never the title folder (3DS: its `.metadata` differs for each program). RetroArch's files have a name only (`Finder.emulated`, "listed": None): never certain, and RetroArch's entry is not the game of the link. `instep.groups`
  leaves a title out of a `PerFolder` set when a link of its own holds two of its copies. Many questions "does this lie in that folder" go through one `quiver.Inside()` for a look.
- New games (16.4): each source of `newgames.find` ends in time (Quiver gets half of the seconds), or the next ones are never looked at. What Steam Cloud keeps is left out (`NewGamesSteamCloud`, off), since 16.7 also a game of the list, never an emulator. On the Deck `emudeck` is the first source.
- A backup for each game (16.6): `newgames --split` turns the entry of a whole emulator into `PerGameSource` (+ `PerGameInner`) or `PerFileSource` (+ `PerFileDeep`: `core ~ game`) entries with `InsteadOf: [whole entry]`; the whole one rests
  (`SkipOn`) on a device only when all that take its place are there (`newgames.rest`). Old backups stay. A game that only the NAS has is in the list (`backed_up_names`, asked once). `perfile_files` is the one listing of files. `re:` in Exclude = a regular expression.
- Another form of the same save (16.6): a copy of a link with `Form` (`quiver.FORMS`, N64: the recomp's own memory inside RetroArch's file of 296960 bytes). `instep.contents` compares only that part, `bring_form` writes it and keeps the
  rest; a new form is one line in `FORMS`, tried on a real save first. `Finder.other_kind`: the same ID is not enough, the files must be alike.
- PS2 cards in one file (16.7): a copy of a `PerFolder` set with `"Card": true`; `instep.on_card` gives its games as files in a temporary folder, `write_card` keeps the whole card and writes through `memcards.Ps2Card.put` (reads
  everything back and compares before anything is saved). Nothing else writes into a card. Its copy has a `path` that does not exist: use `c.get("card") or c["path"]` for dates.
- PS3 / PSP (16.7): several folders are one game (`PerGameGroup`): where its folders are is `group_folders(game)`; its `Source` is every game's folder. Splitting: one line in `newgames.SPLITS`.
- Names from saves (16.7): `gameids.name_in_save`, asked only without a name, kept in `GameIDs.json`. RomM: `linked_by_another` = another device's save in our slot with the same file name proves the ROM.
- 3DS names come out of the ROM files (`gameids.roms_3ds`).
- EmuDeck (16.5): `newgames.EMUDECK` = where its emulators keep saves; only for entries of emulators without a place on this Deck, only folders that are there, the same inner folder as on the PC. An entry with a game for each file is
  offered with `place` and `games`. The linked page: one line (`short_row`) for what is in step, a table (`linked_rows`) only for what is not.
- `GameSaveManager.sh` is what Steam starts on the Deck: nothing in it may wait. `selfupdate.by_button` = the update button. RomM: a game is one file or one folder; loose `.partN.rar` files are games of their own there (`is_part`).
- Menus (16.0): `MENU_FIRST` = the first screen, `other_letters` = V; `tools_menu(short=True)` only from T; `TOOLS_FIRST` by how a line begins; a new tool goes at the end and needs a heading in `TOOLS_SECTIONS`.
- A test that restores or chooses as the Deck on Windows gives `pcwatch.proc_commands` a made-up list. `GSM_ONLY=3,7` runs single checks of the 16.0 files; random days: also `bells`, `shrinks`, `forget`, `twins`, `apart`, `late`, `press`, `onelist`.
- RomM: `read_all_saves` answers all plans at once; "no save there" is always asked again for that ROM. The token never follows a redirect.
- The last save changes: `State/<device>-recent.json` (`note_recent`, read by the watcher's icon; never read the NAS from that menu).
- Gaming mode draws each screen in one go over the last (`big_frame` / `big_paint`, never a wipe: Big Picture flickered); Windows
  controllers are read through XInput (`_xinput_reader`, ctypes), the Deck's through /dev/input/js*.
- Steam writes `steam_appid.txt` (a number cut short) into this folder when its shortcut starts us and misreads it at the next start:
  `clear_steam_appid` removes it (the user's yes; nothing but that file). The number may be
  negative: Steam writes it so after a right start (15.4.3). From Steam on Windows the .bat uses `conhost.exe`.
- RomM's `content_hash` of a zip is made from its contents, not the file (`romm.zip_fingerprint`); `base` keeps the plain MD5.
- `RomM.json` and `Backups/RomM` can be opened only by the user's own account (`romm.only_yours`, done again at every save: a new file gets the folder's rights).
- `RomM.json` (address, token, links) is local to a device: never read it aloud, share it, back it up or commit it.

## Documents (read by section: find the heading with Grep)

| Need | Read |
|---|---|
| Current state, what waits on the user, the session log | `SessionHandoff.md` (top part; older entries in `docs/HANDOFF_ARCHIVE.md`) |
| Planned work and ideas (overnight queue marked **[overnight]**) | `docs/TODO.md` |
| Every command (made by `tools/commands_doc.py`; run it after adding one) | `docs/COMMANDS.md` |
| The user's screen tests (a new feature adds its steps here and in `docs/testing_checks.json`) | `docs/TESTING.md` |
| Claude's own tests in full: what, why, expected, happened | `docs/TEST_NOTES.md` |
| What changed per version | `CHANGES.txt` (installed with the program) |
| Edits to the user's files | `docs/DATA_CHANGES.md` |
| Gaming mode against the normal menu, item by item | `docs/GAMING_MODE.md` |
| The panel on the PC (16.1), how it looks and is built | `docs/PC_PANEL_PLAN.md` |
| Data flow, backup layout, expansion, upgrade | `docs/ARCHITECTURE.md` |
| Design evidence; save formats; RomM; the watcher | `docs/DESIGN_NOTES.md`, `docs/SAVE_FORMATS.md`, `docs/ROMM_PLAN.md`, `docs/WATCHER_PLAN.md` |
| Every save folder on this PC (git-ignored) | `Save folders.md` |
| The old, stricter rules from the LM Studio days (not in force since 2026-12-14) | `docs/AGENTS_ARCHIVE.md` |

An off-screen run here is a check, not the user's test: say what was not tried on their screen.

## Session log (the user's rule)

Do not wait for the end of a session. Add an entry to `SessionHandoff.md` after every finished piece of work, every decision and
every change of task, newest first, with four headings: What was done / Decisions made / Open threads / Errors.
