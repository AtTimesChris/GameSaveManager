# Session Handoff — Game Save Manager 14.6.1

Last updated: 2026-12-02. Read `CLAUDE.md` first, then this file. Planned work: `docs/TODO.md`.

## Project facts not in CLAUDE.md
- Live version 14.6.1 = commit `a3445e4`; pushed to `origin/main` 2026-12-02 (with 30f50fa and the docs commit 455fefa).
- Uncommitted in live, user data or user files, never commit: `SwitchTitles.json` (the user's links), `__pycache__`,
  `Ryujinx and Yuzu Save Game Transfer Script.bat` (the user's old script, untracked).
- Testing workspace `Baseline/` = 14.6.0, `ProjectCopy/` = live 14.6.1.
- Worktrees `claude/game-save-manager-setup-8f081a` and `claude/program-upgrade-features-1b2696` both sit at 30f50fa.
- The user set `ProgressAfterSeconds: 3`.
- Program backup from 14.6.1 install: `Backups\Program versions\v14.6.0_20261123-024342-pre-ryujinx-auto`.
- Documents re-laid out 2026-12-02 (lean CLAUDE.md, docs/); originals with hashes in
  `GameSaveManager-Testing\Evidence\docs-backup-20261202-152420`.

## In progress
- **Real-data checks of 14.6.1**: built and installed, not yet run on real data. Next: the user runs the two items under
  Waiting. Files: none until a result comes back.
- **Switch phase 2** (`SwitchUnify: true`): stopped at the dry-run report. Next: the user's answer, then a live-change
  proposal. Files: Games.json Settings, `GameSaveManager-Testing\Evidence\switch-report-dryrun.txt`.
- **Steam Deck upgrade package**: not built. Next: build the package in the testing workspace, then Deck tests.
- **Manic Emu iCloud sync**: design only (docs/DESIGN_NOTES.md). Next: NAS model / Docker answer.

## Waiting on the user
- Run `python savemanager.py switch` on the PC: check the automatic Ryujinx list, name BDSP
  (`0100000011D90000, Pokémon Brilliant Diamond`).
- First real Backup all / Sync all with the new per-card / per-title games (creates many new NAS folders).
- Switch phase 2: which copy has more progress for Fire Emblem Engage, Fire Emblem Three Houses, Xenoblade 2,
  Mario + Rabbids Kingdom Battle (Eden 19/10/26 vs Citron 11/07/26).
- NAS model / Docker support (decides the Manic Emu design).
- PCSX2: whether Folder memory cards are available (Settings > Memory Cards).
- Relaxed rules: the user said in pasted text, never confirmed, that proposals need no approval, version bumps need
  no approval when applied, and a git commit after a live apply is fine. Not adopted until confirmed; if confirmed,
  write it into AGENTS.md (a live change).

## Notes
- Live-change process used so far: proposal in `Evidence\LIVE-CHANGE-PROPOSAL-<topic>.md`, approval, timestamped
  backup + `ROLLBACK.txt`, hash check after.
