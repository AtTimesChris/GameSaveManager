# Game Save Manager 15.9.14

Backs up, versions and syncs game saves between a Windows PC and a Steam Deck through a NAS (with a local fallback),
including emulator saves (Switch, DuckStation, Dolphin and others), with conflict handling, restore and a Steam launch
wrapper. An optional watcher (`pcwatch --install`; on the PC with an icon by the clock) backs up games that were opened outside the program. Python 3.11 standard library only.

Start: `GameSaveManager.bat` (Windows), `GameSaveManager.sh` (Deck/Linux) or `python savemanager.py`.
User guide: `examples/V14-GUIDE - Example.txt`. Your own data (`Games.json`, `MyIDs.json`, `State/`, `Logs/`, `Backups/`) is
never uploaded (see `.gitignore`).

## Documents

| File | For |
|---|---|
| `AGENTS.md` | safety and process rules for every AI agent (relaxed rules at the top; test copies in `Testing/<version>/`) |
| `CLAUDE.md` | Claude Code: commands, short architecture, which section to read for which job |
| `docs/ARCHITECTURE.md` | how the program works, checked against the code |
| `docs/TODO.md`, `docs/DESIGN_NOTES.md` | planned work; decisions and their evidence |
| `docs/SWITCH_UNIFY_PLAN.md` | plan for the Switch save transfer screen (proposed, not built) |
| `docs/ROMM_PLAN.md` | the RomM link: calls used, what is built (14.8.1), what is still open |
| `CHANGES.txt` | what changed in each version (shown once after an Upgrade) |
| `SessionHandoff.md` | current state and unfinished work |
| `docs/TESTING.md` | how to test: the automated suite and every hands-on test, step by step, with a results table |
| `docs/DATA_CHANGES.md` | everything removed or overwritten in the user's own files, with the copy from before |
| `tests/`, `tools/` | the test suite (`python -B -I tests/run_all.py`) and the package builder |
| `.agents/skills/*` | step lists for staging, regression testing, review, packaging (local only) |

For an agent that does not load these files itself (for example LM Studio Bionic), start with: "Read `AGENTS.md`
(the sections you need) and treat `D:\Program Files - Mine\GameSaveManager` as the read-only live project."
