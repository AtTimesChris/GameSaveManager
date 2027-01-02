# Game Save Manager 16.9

Backs up, versions and syncs game saves between a Windows PC and a Steam Deck through a NAS (with a local fallback),
including emulator saves (Switch, DuckStation, Dolphin and others), with conflict handling, restore and a Steam launch
wrapper. An optional watcher (`pcwatch --install`; on the PC with an icon by the clock) backs up games that were opened outside the program. Python 3.11 standard library only.

Start: `GameSaveManager.bat` (Windows), `GameSaveManager.sh` (Deck/Linux) or `python savemanager.py`.
User guide: `examples/V14-GUIDE - Example.txt`. Your own data (`Games.json`, `MyIDs.json`, `State/`, `Logs/`, `Backups/`) is
never uploaded (see `.gitignore`).

## Documents

| File | For |
|---|---|
| `CLAUDE.md` | the rules in force for every AI agent: commands, safety, which file to read for which job |
| `.claude/rules/` | the technical rules by subject (saves, links, watchers, screens, RomM, tests) |
| `docs/ARCHITECTURE.md` | how the program works, checked against the code |
| `docs/TODO.md`, `docs/DESIGN_NOTES.md` | planned work; decisions and their evidence |
| `docs/RELEASING.md` | how a version is built, tested and installed |
| `docs/SWITCH_UNIFY_PLAN.md` | the first design for Switch saves in several emulators; what was built: all emulators kept in step (`SwitchUnify`, 14.8.19) and the command `switchunify` |
| `docs/ROMM_PLAN.md` | the RomM link: calls used, what is built (14.8.1), what is still open |
| `CHANGES.txt` | what changed in each version (shown once after an Upgrade) |
| `SessionHandoff.md` | current state and unfinished work |
| `docs/TESTING.md` | how to test: the automated suite and every hands-on test, step by step, with a results table |
| `docs/DATA_CHANGES.md` | everything removed or overwritten in the user's own files, with the copy from before |
| `tests/`, `tools/` | the test suite (`python -B -I tests/run_all.py`) and the package builder |

For an agent that does not load these files itself (for example LM Studio Bionic), start with: "Read `CLAUDE.md`
and the file in `.claude/rules/` for your subject. The main folder is the live program: read `docs/RELEASING.md` before you change a program file."
