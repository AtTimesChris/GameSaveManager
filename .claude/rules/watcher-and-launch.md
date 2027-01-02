---
paths:
  - "pcwatch.py"
  - "steamsetup.py"
  - "playtime.py"
  - "GameSaveManager.sh"
  - "GameSaveManager.bat"
---

# The watchers, `launch`, Steam and the Deck

For every change to the PC's or the Deck's watcher, `launch`, `launchgroup`, or what Steam starts.

- PC watcher (`pcwatch.py`): started with Windows (Startup shortcut, `pythonw`, `--auto`; setting `PcWatch`, which a 15.1.x shortcut
  counts as on while it is never written), one per folder (a Windows mutex), an icon by the clock with a menu to stop it. It never asks; it runs `instep --yes` / `backup <game>` / `sync` (15.7.0: backups only on this PC, each once) as a separate program, leaves a game owned
  by `launch` alone and restarts itself after an Upgrade. Log lines start with `PCWATCH`. Design: `docs/WATCHER_PLAN.md`.
- The Deck's watcher (15.9.0) is the same `Watcher`: `proc_programs` reads /proc (also for `launch` and keep in step: only the program itself counts, never a folder or another
  word of that name), a service of the user's own (`pcwatch --install`, run by the user), fcntl keeps it to one, no icon, no fetch. `--status` names the games it cannot see.
- Between two backups `step_meanwhile` (16.10) brings a linked program in step that was closed meanwhile; `after` still does everything for it at the next look.
- What the Deck's watcher does for games it cannot recognise (15.9.35): `as_known` gives an emulator every name it has on Linux (`EMULATORS`; `dolphin` alone is the file manager there); `Watcher.unseen` backs up a
  save that changed while no known program was open and rested five minutes, each change once (`--only-the-save`: an unknown emulator may be open, so no copy of one is written).
  A save that was never in step here never replaces the other device's by its date alone (`backup_one_game`, `both`). Every command that only answers is started with `NO_WINDOW` (`tests/test_deck_first.py` reads all files for it).
- The Deck fetches by itself (15.9.36, setting `DeckWatchFetch`): only while `Watcher.something_open` finds nothing (Steam's reaper, any emulator, a Windows program, `launch`); it is asked again right before files are
  replaced (`GAME_OPENED`, in `apply_restore`; set only through `solving.watch_games`, `ask=` for an own way to look, and `ONLY_THE_SAVE` through `solving.only_the_save`, 16.8). Only in gaming mode (`desktop_mode`: on the desktop the name in Games.json is mostly the PC's), and never a save that Steam Cloud keeps. `refused` is only for a copy that is really not whole; anything else is tried again. Names for the user go through `shown_name` / `name_shown`.
- An entry of an emulator stands for many games (`entry_games`, 15.9.35): `launch` with its name works as `launchgroup`. `Versions/..__NotWhole` (`HALF_VERSION`) is what a cut-off backup left: never an ordinary version.
- `LaunchHandsOver` (15.9.1, PC, default off): `hand_over` leaves `State/<device>-launch-<game>.note`; the watcher renames it to `.taken` (its answer) and works only after that
  launch has ended, with a note that is still there. No answer in 12 s = launch takes it back and does everything. Never both, never nobody (`tests/test_1594.py`).
- Deck: Steam's Exit game kills `launch` with the game, so what must happen after a game also belongs in `cmd_launchwatch`
  (`launchgroup` the same: `watched_group`, lock `Group - <name>`).
- Steam: only the profile logged in last (`steamsetup.current_profile_files`); never every `userdata` folder.
- Installing while a game is open (16.3): the watcher and a launch load every part at their start (`load_parts`), so a new program file must be importable without doing anything. An Upgrade takes the turn "backup". Our own
  release rule: a game may be open, a backup may not run.
- `GameSaveManager.sh` is what Steam starts on the Deck: nothing in it may wait. `selfupdate.by_button` = the update button. RomM: a game is one file or one folder; loose `.partN.rar` files are games of their own there (`is_part`).
- Steam writes `steam_appid.txt` (a number cut short) into this folder when its shortcut starts us and misreads it at the next start:
  `clear_steam_appid` removes it (the user's yes; nothing but that file). The number may be
  negative: Steam writes it so after a right start (15.4.3). From Steam on Windows the .bat uses `conhost.exe`.
