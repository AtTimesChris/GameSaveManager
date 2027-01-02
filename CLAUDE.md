# CLAUDE.md — Game Save Manager 16.12

Game Save Manager: a Python 3.11 program (standard library only, text menus) that backs up, versions and syncs game saves between
a Windows PC and a Steam Deck through a Synology NAS (local fallback), including emulator and recomp saves, with conflict handling,
restore, a Steam launch wrapper and a watcher for games opened outside it (PC and Deck). Version: `__version__` in `savemanager.py`;
the first line of this file and of README.md name it too. How I work in general: `~/.claude/CLAUDE.md`.

## Commands

```powershell
python savemanager.py                 # interactive menu (GameSaveManager.bat / .sh do the same)
python savemanager.py version
python savemanager.py <command> -h    # every command: docs/COMMANDS.md
python -B -I tests/run_all.py [folder] [--only word,word]        # suite on a temporary copy; GSM_TEST_JOBS=8 in the environment: 5 to 6 minutes
python -B -I tools/find.py settle_one                            # one function, its callers and its tests (also Class.method, file.py:name)
python -B -I tools/release.py --install "<the live folder>"      # from the working copy, the one way to a release: docs/RELEASING.md
python savemanager.py upgrade Backups/Packages/GameSaveManager-v<old>.zip   # back to an older version
python -B -I tools/check_testing.py                              # which of the user's screen tests the logs prove (skill /check-testing; in the live folder)
python -B AutoTester/offscreen_tester.py [--list] [--only ID ...]   # the user's test steps on a sandbox copy
```

Random days and the other test tools: `.claude/rules/tests.md`.

## Rules

**The user's data**
- Games.json is changed through `edit_games_json`. An edit by hand of a save, the NAS or the user's lists: a copy first, and a line in `docs/DATA_CHANGES.md`.
- The Manic Emu iCloud folder is read only, until sending saves back to it is built and approved.
- PCSX2's memory cards: the program treats them like any other save. By hand only with PCSX2 closed and a copy of the card kept first.
- Tests use made-up games and saves. The installed program is run for real only to look: starting it shares settings with the NAS.
- The GitHub project is public: no addresses, Steam ids, user folders, `RomM.json`, Games.json or title lists in tracked files (`.gitignore` lists them; `Save folders.md` stays local).

**Ask first**
- Windows start-up, registry, scheduled tasks, Steam shortcuts and settings, the NAS layout, anything installed from outside, and sending files, logs or saves to an outside service.
  `pcwatch --install` is run by the user in their own terminal.
- To-do items that the user did not ask for. What the user asked for is done to the end without asking again.
- An install that touches another device, changes the user's data or carries a real risk.

**Building and releasing** (steps: `docs/RELEASING.md`)
- Work only in the working copy `D:\Program Files - Mine\GameSaveManager-work` (a git worktree, branch `work`; the user, 2027-01-02). This folder is the live program: the watcher and Steam run it on real saves and the user keeps
  playing, so it changes only at the install. Begin there with `git merge --ff-only main`. The rule files do not load by themselves for files there: read the one of your subject.
- One version for each request; only a fault that can lose or mix up a save gets its own at once.
- The whole suite once, on the package, by `tools/release.py`; then install when ready, commit and push without asking (the user's standing yes). Never a force push.
- After a push, do not wait for GitHub. Look once at the start of the next chat (`gh run list -L 1`) and read only failures (`gh run view <id> --log-failed`). Wait only when Linux, Deck or installer code changed.
- Put independent reads and commands in one call. Read a function with `tools/find.py`, not a file in pieces. No helper agents or workflows unless the user asks.
- Keep what works: every feature, command, default, menu number and config key stays. Menus and `SETTING_ITEMS` are numbered: new items go at the end. Python standard library only.
- When code and documents disagree, fix the document. A correction that a script can check becomes a check in `tests/test_rules.py`, not another sentence here.

**Inside the program, always** (each was written after a fault; detail in the rule files)
- Nothing is linked without a yes, both saves are kept first, and a name alone is never certain.
- A save is chosen by itself only with a reader that shows every slot; never by date or size.
- A save that lost much waits for the user. No save leaves the NAS without a version kept.
- The Deck fetches only in gaming mode, with nothing open, and never a save that Steam Cloud keeps.
- Steam: only the profile logged in last. Switch games called by a title ID are never renamed.
- Nothing that Steam starts on the Deck may wait; the watcher never asks.
- Moved games are searched only in known places, never over a drive.

## Rules by subject

They load by themselves when a matching file is opened with Read, Edit or Write. `savemanager.py` holds many subjects, and a shell edit loads nothing: **read the file of your subject first.**

| You change | Read in `.claude/rules/` |
|---|---|
| any program file (structure, paths, Games.json, turns) | `program.md` |
| backup, restore, fetch, Sync, conflicts, the NAS, checks | `saves-and-nas.md` |
| linked games, keep in step, Switch emulators, memory cards | `keep-in-step.md` |
| the watchers, `launch`, Steam, the start scripts | `watcher-and-launch.md` |
| menus, gaming mode, the Decky panel, the PC panel | `screens.md` |
| reading or comparing saves, names, game IDs | `reading-saves.md` |
| new games, a backup for each game, EmuDeck | `new-games.md` |
| RomM | `romm.md` |
| Upgrade, rollback, what devices tell each other | `upgrade-and-devices.md` |
| tests, the AutoTester, random days | `tests.md` |

A new technical rule goes in one of these, once, as short as it can be; its history goes in `docs/ARCHITECTURE.md`.

## Documents (read by section: find the heading with Grep)

| Need | Read |
|---|---|
| Current state, what waits on the user, the journal | `SessionHandoff.md` (top part; older: `docs/HANDOFF_ARCHIVE.md`) |
| Planned work and ideas | `docs/TODO.md` (finished items: `docs/TODO_ARCHIVE.md`) |
| A release, step by step | `docs/RELEASING.md` |
| A night run (only when the user starts one) | `docs/OVERNIGHT.md` |
| Every command (made by `tools/commands_doc.py`; run it after adding one) | `docs/COMMANDS.md` |
| The user's screen tests | `docs/TESTING.md`, `docs/testing_checks.json` (steps that passed: `docs/TESTING_ARCHIVE.md`) |
| Claude's own tests in full | `docs/TEST_NOTES.md` |
| What changed per version | `CHANGES.txt` (installed with the program) |
| Edits to the user's files | `docs/DATA_CHANGES.md` |
| Data flow, backup layout, expansion, upgrade; what is planned for it | `docs/ARCHITECTURE.md`, `docs/ARCHITECTURE_PLAN.md` |
| Design evidence; save formats; RomM; the watcher | `docs/DESIGN_NOTES.md`, `docs/SAVE_FORMATS.md`, `docs/ROMM_PLAN.md`, `docs/WATCHER_PLAN.md` |
| Gaming mode against the normal menu; the panel on the PC | `docs/GAMING_MODE.md`, `docs/PC_PANEL_PLAN.md` |
| Every save folder on this PC (git-ignored) | `Save folders.md` |

## Journal

One entry in `SessionHandoff.md` for each request, at its end, newest first: What was done / Decisions made / Open threads / Errors. Five entries stay, older ones go to the top of `docs/HANDOFF_ARCHIVE.md`; a to-do item that is built and a test step that passed
go to their archives, word for word, and what is still open in them stays. Rewrite "Current state" when it changed. An off-screen run is a check, not
the user's test: say what was not tried on their screen.
