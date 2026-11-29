# Session Handoff — Game Save Manager

Last updated: 2026-11-29. Paste this into a new session, or point it at this file and `CLAUDE.md`.

## Where things are

| What | Where |
|---|---|
| Live project (AGENTS.md "v14 (Bionic)"), read-only | `D:\Program Files - Mine\GameSaveManager` (git `main`, remote `AtTimesChris/GameSaveManager`) |
| Testing workspace | `D:\Program Files - Mine\GameSaveManager-Testing` — `Baseline/` (14.6.0), `ProjectCopy/` (= live 14.6.1), `Run/`, `TestData/`, `TestOutput/`, `Tests/`, `Evidence/` (reports, diffs, proposals) |
| Live version | 14.6.1, commit `a3445e4` on `main` (not pushed). Uncommitted in live: `SwitchTitles.json` (user's links), `__pycache__`, `Ryujinx and Yuzu Save Game Transfer Script.bat` (user's old script, untracked) |
| Worktree of the last session | `.claude/worktrees/program-upgrade-features-1b2696`, branch at 14.6.0 (behind `main`); holds this file and `CLAUDE.md` uncommitted |
| Read-only for Claude | PCSX2 memcards, Manic Emu iCloud folder `D:\Clouds\iCloudDrive\iCloud~com~aoshuang~manicemu` (never delete) |

## Working rules agreed

- AGENTS.md process stays in force: test copy first, written live-change proposal, user approval per prompt, verified timestamped backup + `ROLLBACK.txt` before any live change, hash checks after.
- If the live file changed since a proposal (hash differs), stop and ask (this happened once: the user had set `ProgressAfterSeconds: 3`).
- Git commits on live `main` only when the approval covers them; never commit `SwitchTitles.json`, `Games.json` or other user data; no push.
- The user said (in pasted text, never confirmed) that proposals need no approval, version bumps need no approval when applied, and a git commit after a live apply is fine. Not adopted until they confirm; if confirmed, write it into AGENTS.md (itself a live change).

## Done in the last session (all verified)

1. **Progress line** (healthcheck.py + savemanager.py): dashboard, health check, verify, backup all, sync, sync all, startup. Terminal only, after `ProgressAfterSeconds` (user set 3). Installed live; tests: old/new output identical, 20/20 terminal tests, real Windows console.
2. **Per-game emulator saves, phase 1** (Games.json only, backup in `Backups\Games.json\pre-emulator-split-20261123-022604`): DuckStation → one game per `.mcd` (15); Dolphin → one game per `.gci` for USA (13) and EUR (1), old `zEmu_GC - Dolphin` keeps only `SRAM.raw` + `MemoryCardA.USA.raw`; the four Switch entries (Ryujinx/Eden/Suyu/Citron) converted to Switch sources (39 Switch games); `SwitchUnify: false`.
3. **14.6.1**: Ryujinx folders linked automatically from `ExtraData0` (43 games found on the PC); wrong saved links ignored (the user's attempt had linked folder `…018` to Pokémon BDSP `0100000011D90000`, the real folder is `…035`); `switch` prompts accept `ID, Name`, folder names, keep other keys when naming. Installed + committed `a3445e4`. Backup `Backups\Program versions\v14.6.0_20261123-024342-pre-ryujinx-auto`.

## Waiting on the user

- Run `python savemanager.py switch` on the PC: check the automatic Ryujinx list, name BDSP (`0100000011D90000, Pokémon Brilliant Diamond`). Not yet tried on real data.
- First real Backup all / Sync all with the new per-card / per-title games (creates many new NAS folders; not yet run).
- **Switch phase 2** (`SwitchUnify: true`, emulators kept in step): needs the user's answer on which copy has more progress where Eden's bulk-copy time 19/10/26 14:30 would win — Fire Emblem Engage, Fire Emblem Three Houses, Xenoblade 2, Mario + Rabbids Kingdom Battle (vs Citron 11/07/26). Report: `GameSaveManager-Testing\Evidence\switch-report-dryrun.txt`. Then a separate proposal.
- Steam Deck: still on the old version; needs savemanager.py + healthcheck.py via Upgrade (package not built yet). Deck paths untested (DuckStation `saves/duckstation/saves` must hold the `.mcd` files; Ryujinx auto-link expected to work the same).
- NAS model / Docker support (decides the Manic Emu design).
- Whether to adopt the relaxed rules above.

## Planned / open work

- **Manic Emu (iOS) iCloud sync**: iCloud for Windows is installed; saves are per core (`Beetle PSX HW/<game>.srm` = raw 128 KB PS1 card, same as a DuckStation `.mcd`; bsnes, Mupen64Plus-Next, Nestopia, Gearsystem, ClownMDEmu `.srm`; PPSSPP `PSP/SAVEDATA`; 3DS; dolphin-emu `User/GC`). Treat the iCloud folder as another copy of each game (like SwitchCopies), pull before play / push after, snapshot first, map file names per game, handle iCloud duplicates like `3DS(1)`. Transport options: rclone on the NAS (Apple ID + 2FA re-auth, ADP off, new dependency → approval), iPhone Shortcuts automations to an SMB share, or the PC as a bridge (PC must be on between iPhone and Deck play). User plays Parasite Eve (PS1) now, plans Skies of Arcadia (GC).
- **PCSX2**: two shared 8 MB cards (`Mcd001.ps2`, `Mcd002.ps2`). Suggested switching to Folder memory cards (believed available in stable 2.x; user to check Settings > Memory Cards), then back up per-game subfolders. Not changed.
- **Steam Deck gaming mode with controller**: detect gamescope, big-text controller menu (D-pad/A/B), Steam Input layout or stdlib evdev reading. Planned only.
- **Export / import setup + merge** of two Games.json files (add missing games, never overwrite). Planned.
- **Dashboard speed**: reads every meta.json twice and walks local backups up to 15 s; read once, make the size count optional.
- `categories.py` and `switchunify.py` are missing (listed in PROGRAM_FILES); the Tools menu items for them print "missing".
- Other ideas offered (not agreed): restore preview of changes, sync summary pop-up on the Deck, scheduled verify, "in use on another device" warning, shared memory-card handling for PS2/GC. Dropped: Wake-on-LAN. Version pruning already exists (`VersionCount`, `VersionThinAfterDays`).
- Worktree branch is behind `main`: fast-forward it (or start the next session from `main`) before further work there.
