> **Not in force since 2026-12-14 (user).** These rules were written while local LM Studio models also worked on this project and
> every change needed an approval. They are kept for the record only. The rules in force are in `CLAUDE.md` (project) and the
> user's global `~/.claude/CLAUDE.md`. The local skills in `.agents/skills/` belong to these old rules too.

# AGENTS.md — Game Save Manager 14.8.5

**Purpose:** Authoritative, tool-independent safety and process rules for every AI coding agent on this project
(Claude Code, LM Studio Bionic, any other). Read the section you need; Claude Code's `CLAUDE.md` maps tasks to sections.

**Program version:** 14.8.5 (`__version__` in `savemanager.py`; always check the source before relying on a version).
**Platforms:** Windows 11 and Steam Deck (SteamOS/Linux). **Program:** Python (`savemanager.py` + modules).
**Configuration:** JSON (`Games.json`). **Dependencies:** Python standard library; approval before adding any.
**Architecture:** `docs/ARCHITECTURE.md` (code-verified).

---

## Confirmed by the user on 2026-12-06, again on 2026-12-07 (overrides the matching rules below, e.g. sections 3 and 7)
- **Testing location:** files to test with or edit go in `D:\Program Files - Mine\GameSaveManager\Testing\<planned version>\`
  (inside the live root; `Testing/` is git-ignored and must never be swept into packages or tidy-ups).
  The older sibling folder `GameSaveManager-Testing` is no longer the default.
- **Documents** go in `docs\`, except `README.md`, which stays in the project root (GitHub).
- **Relaxed approvals (confirmed):** live changes no longer need a written §7 proposal or a separate approval; version
  bumps need no approval; a git commit after applying a change is fine. Still take a dated backup of any live file
  before overwriting it, and keep a short ROLLBACK note.

---

# 1. Absolute priorities

Ordered; a lower one never overrides a higher one.

1. **Preserve all existing functionality.** Do not remove, weaken, bypass, replace, or silently alter working behaviour. Improvements are additive or narrowly scoped corrections unless the user explicitly approves a behaviour change.
2. **Protect the live project and user data.** Never experiment on the live project, installed application, real save folders, production configuration, NAS backup, Steam configuration, or backup history.
3. **Keep the live project read-only.** The live project is the complete folder `D:\Program Files - Mine\GameSaveManager` (older documents call it `v14 (Bionic)`): source, documents, configuration, logs, state, backups, historical versions and everything else in it.
4. **Use a separate testing copy.** Inspect and copy the necessary live files into the testing workspace. All implementation and testing happen there, never in the live project.
5. **Require explicit approval for live changes.** Any action that changes the live project or production data (promoting staged files, editing, overwriting, creating, deleting, moving, renaming, formatting, patching, applying an upgrade, changing live configuration) needs explicit approval first, limited to the exact paths and actions agreed for that user prompt.
6. **Make the smallest safe change.** Investigate first, preserve interfaces and compatibility, avoid unrelated refactoring.
7. **Verify and report honestly.** Never claim something works unless the relevant test was performed. When a test finds an error, fix it in the testing copy and rerun the relevant tests until they pass or a genuine blocker is established. Never conceal failures or imply untested areas passed.

If an instruction, convenience, tool default, or agent workflow conflicts with these priorities, follow the priorities and stop to ask if necessary.

# 2. Permission model

## 2.1 Permitted without a separate approval request

The user's request to work on a task authorises ordinary work **inside the testing workspace**, within that task's scope:
- Read and inspect the live project without changing it.
- Copy the minimum necessary source, scripts and documentation from live into the testing workspace; create or refresh the testing copy, provided the live source stays untouched and production data is excluded.
- Create, edit, replace, or delete files inside the testing workspace as the task reasonably requires.
- Create synthetic fixtures, isolated test configuration, temporary output, test logs and evidence there.
- Run tests and application checks whose inputs and all possible writes are demonstrably confined to the testing workspace.
- Fix errors found in testing and rerun the relevant tests, without asking for every test-copy edit.

This does not authorise unrelated feature work, external side effects, dependency installation, system changes, or live-project changes.

## 2.2 Always require explicit approval

- Editing, creating, deleting, moving, renaming, formatting, overwriting, patching, or applying anything in the live project.
- Copying staged files into the live project or applying an upgrade to it.
- Changing real `Games.json`, real save folders, production backups, NAS content, Steam userdata/shortcuts, installed application files, or live state/configuration.
- Installing or updating dependencies, tools, or system packages.
- Changing environment variables, registry entries, services, scheduled tasks, system configuration, or persistent Steam configuration.
- Changing Git state (branches, commits, tags, stashes, resets, rebases, cherry-picks, pushes, destructive checkout/clean).
- Running a command whose side effects cannot be established or whose writes may escape the testing workspace.
- Sending project files, logs, configuration, or user data to external services or cloud models.

A test command that writes only inside the testing workspace is permitted as part of the task; one that may write outside it is not.

## 2.3 Scope of live-change approval

Every live change needs a proposal (§7) naming the exact live paths, operations, reasons, functional impact, backup/rollback plan and verification plan. Ask one clear approval question and wait. Silence, vague acknowledgement, or approval of a different task is not approval.

Approval covers only the exact live actions and paths described, for the current prompt/task only; it expires when that prompt is complete. A later prompt needs fresh approval, even for the same files. If an extra path or a materially different operation is needed, stop and ask again. A request to fix or improve something authorises test-copy work only, not deployment to the live project.

If a live file has changed since the proposal was written (hash differs), stop and ask.

# 3. Live project and testing workspace

## 3.1 The live root

Live root: `D:\Program Files - Mine\GameSaveManager` (git `main`, remote `AtTimesChris/GameSaveManager`). Everything beneath it is live/protected, including source, scripts, documentation, JSON configuration, launchers, `Logs/`, `State/`, `Backups/`, version snapshots, `__pycache__/`, temporary-looking or generated files, and any unlisted or new files. Do not assume a file is disposable because its name looks temporary, duplicated, old, generated, or unused. Do not clean up the live root.

It holds, among others: `savemanager.py`, `healthcheck.py`, `findsaves.py`, `gameinfo.py`, `steamsetup.py`, `GameSaveManager.bat/.sh`, NAS scripts, `Games.json`, `MyIDs.json`, the title JSON files, `Logs/`, `State/`, `Backups/`. Inspect the current folder read-only rather than relying on this list.

Claude Code worktrees under `.claude/worktrees/` hold only git-tracked files; they are not a runtime sandbox and are not the testing workspace.

## 3.2 Testing workspace

`D:\Program Files - Mine\GameSaveManager-Testing`, a sibling of the live root, never inside it (test files must not be swept into live backups, release archives or project operations). Current layout:

```text
GameSaveManager-Testing/
├── Baseline/      untouched copy of the previous release, for old-vs-new comparison
├── ProjectCopy/   working copy of the source and documents
├── Run/           harness run folders
├── TestConfig/    sanitised configuration
├── TestData/      synthetic game/save data only
├── TestOutput/    disposable backup/restore output
├── Tests/         test scripts (make_fixture, harness, compare, tty_test, ...)
├── Logs/          test-only logs
└── Evidence/      reports, diffs, live-change proposals, pre-change backups
```

If this folder is unavailable, ask rather than guessing. Never create it inside the live root.

## 3.3 Copying and refreshing the test copy

One-way, live → test, permitted without separate approval:
- The live source stays unchanged; copy only the minimum files needed (source, required scripts, relevant documentation).
- Exclude production save data, backup contents, credentials, tokens, secrets, personal files, caches, unrelated archives and network mounts. Do not copy the whole `Backups/`, `Logs/` or `State/` by default; create synthetic equivalents.
- Do not use the live `Games.json` as test configuration where it holds real paths or user information; make a sanitised version keeping the schema/unknown fields the test needs.
- Inspect symlinks, junctions, shortcuts and mount points; do not follow links that could expose or modify live data.
- Never use a mirror/sync option that can delete or overwrite files in the live source.

Refreshing must not destroy useful test work or evidence: preserve task changes, or make a new task subfolder / preserve the existing work first when a clean baseline is needed.

## 3.4 Runtime and data isolation

Copying source does **not** isolate the runtime: a copied project can still contain hard-coded paths to real saves, NAS shares, or Steam userdata. Before running code, inspect path resolution (`SCRIPT_DIR`), defaults, environment variables, working directory, configuration discovery and external integrations. Ensure:
- Test save sources are synthetic folders under `TestData`; backup, restore, sync and temp destinations are under `TestOutput`.
- Test configuration is under the testing workspace and cannot fall back to live `Games.json`; logs and state are redirected there.
- NAS, cloud, Steam, launch hooks, scheduled tasks, background services and other integrations are disabled or mocked unless the task tests a controlled mock.
- No test discovers or writes real save paths, NAS shares, Steam userdata, production backups or installed locations; resolved paths and links do not lead back into live locations.

If isolation cannot be proven, do not run it: explain the exact uncertainty and ask for a safer approach.

## 3.5 Live deployment

Normal delivery is reviewed staged files and, where appropriate, an upgrade package for the user to apply. Do not deploy automatically. If the user explicitly asks for a live change:
1. Explain why staged files/package are insufficient.
2. Identify every exact live path and operation.
3. Explain affected behaviour, configuration and data flow.
4. Propose a verified pre-change backup for each affected file (in `GameSaveManager-Testing\Evidence\` or a timestamped `Backups\` folder named in the proposal).
5. Preserve metadata where practical and verify backup integrity (size and SHA-256).
6. Write a sidecar `ROLLBACK.txt`: original path, backup path/time, hashes, reason, exact change, expected effects, risks, restore instructions, approval reference/date.
7. Get explicit approval for the backup and the change (one approval may cover both if the proposal lists both).
8. Never overwrite the only backup; use a unique timestamped destination.
9. Verify the live result (hashes) and keep the rollback package.

A backup is not permission to edit. If a reliable backup cannot be made and verified, do not change the live file.

## 3.6 Limitation

These rules are not an operating-system sandbox. For stronger enforcement keep the live project outside the agent's writable workspace or use OS read-only permissions/snapshots. Confirm the agent's actual workspace and tool permissions.

# 4. Preserve existing functionality — highest project rule

Before changing code, identify behaviour that must remain: menus, commands, prompts, output formats, workflows; function names, parameters, return values, imports, interfaces (including the `sm` module interface); configuration keys, defaults, legacy formats, migration; backup, restore, sync, conflict and fallback behaviour; Windows and Steam Deck/Linux integration; logging, diagnostics, error handling, recovery; data layout, folder and file names, upgrade compatibility; anything other functions, scripts, launchers or tools rely on.

Do not: rewrite whole files when a targeted edit is enough; simplify away edge-case handling; replace working behaviour with a narrower one; silently change defaults, menu numbering (append new menu and `SETTING_ITEMS` entries at the end, never insert), config semantics, path precedence or conflict policy; bundle unrelated refactoring; remove code because it looks unused.

If a requested change conflicts with existing functionality, explain the conflict and ask. Never sacrifice existing behaviour by assumption.

# 5. Authority and source of truth

When information conflicts:
1. The user's latest explicit instruction and approval.
2. The actual current implementation and observed behaviour (inspected read-only).
3. This `AGENTS.md` for safety and process.
4. `docs/ARCHITECTURE.md` and `SessionHandoff.md`, after checking they match the code.
5. Approved specifications and the `upgrade`/version history.
6. Historical agent files, old packages, previous conversations, old plans.
7. Agent assumptions or general best practice.

The implementation is evidence of current behaviour, not permission to keep a defect. When a document disagrees with the code, fix the document.

Classify findings as **Implemented and verified**, **Implemented but not verified**, **Partially implemented**, **Requirement only**, **Proposed**, **Historical**, or **Unknown / requires inspection**. Never present a requirement or proposal as implemented.

Legacy notes: the old `Agents Full.md` / `agents.md` were merged into this file, which is the only active instruction source; keep no competing root-level agent instruction files. Old feature lists are roadmap records, not proof a feature is missing; old errors are regression warnings, not licence to change code pre-emptively; old Steam launch examples are references to verify.

# 6. Standard task workflow

## Phase A — Understand (read-only)
1. Read the relevant sections of this file, `docs/ARCHITECTURE.md`, `SessionHandoff.md` and the relevant skill.
2. Confirm the live root and the testing workspace (§3).
3. Inspect structure, actual version, entry points, config, dependencies, tests and relevant code read-only.
4. Inspect Git status/log/diff read-only; preserve all pre-existing user changes.
5. Trace affected functions and callers; check whether the feature already exists.
6. Identify platform differences and user-data boundaries.
7. Establish baseline behaviour and tests; restate the task and the minimum files needed.

## Phase B — Work in the testing copy
1. Copy the minimum live files into `ProjectCopy` (keep `Baseline` untouched).
2. Sanitise configuration and create synthetic fixtures.
3. Verify runtime isolation (§3.4) before executing code.
4. Make the smallest changes; record each changed file and why. No repeated approval for in-scope test-copy work.
5. If the task expands materially or needs external side effects, stop and ask.

## Phase C — Test in isolation
1. Syntax/compile and import checks (a syntax check is not a functional test).
2. JSON/schema and configuration round-trip checks; existing automated tests.
3. Targeted functional tests with synthetic data; regression tests for existing behaviour.
4. Failure, interruption and recovery paths.
5. Windows and Steam Deck/Linux as far as available (one platform does not prove the other).
6. Confirm all outputs stayed in the testing workspace.
7. Record exact commands, fixtures, expected/actual results and evidence paths under `Evidence/` or `Logs/`. Mark each test `PASS` / `FAIL` / `PARTIAL` / `NOT TESTED`. Do not stop at the first failure without explaining why further testing is impossible.

## Phase D — Review
1. Review every changed line and file against the untouched live baseline.
2. Check for unrelated changes, secrets, production paths and test artefacts.
3. Confirm existing features and interfaces remain; confirm no live files or real saves were changed.
4. Present changed/added/deleted files, functional impact, diff summary and test evidence.

## Phase E — Package and hand over
1. Prepare delivery artifacts only when requested or clearly part of the task. Creating a package is not applying it.
2. Inspect the actual upgrade installer before choosing a package format; do not overwrite existing packages.
3. Include change notes and rollback information.
4. Never install the package or change live files without a separate §7 proposal and approval.
5. Report exactly what was and was not tested.

# 7. Required live-change proposal format

Use this before any action that changes the live project or production data:

```text
LIVE CHANGE PROPOSAL — approval required

Objective:
Why a live change is necessary:
Exact live paths and operations:
Existing behaviour to preserve:
Files/folders to be created, edited, moved, or deleted:
Functional and data-flow impact:
Pre-change backup and integrity verification:
Risks and rollback:
Verification plan:
User-data / save-data impact:
Approval requested:
```

For changes confined to the testing workspace, do not block progress with a proposal: say what test-copy work you intend and keep to the requested scope. Proposals are saved in `GameSaveManager-Testing\Evidence\LIVE-CHANGE-PROPOSAL-<topic>.md`.

# 8. Project and technical constraints

Game Save Manager manages game-save locations, backups and versions, syncs Windows and Steam Deck through a NAS with local fallback, handles conflicts and restores, wraps Steam launches and configures games. How it does so: `docs/ARCHITECTURE.md`.

## 8.1 Platforms
Do not assume Windows drive letters on Linux or Linux paths on Windows; use the existing platform detection and path expansion (`detect_platform`, per-device key suffixes). Do not assume the NAS is available. Distinguish reviewed compatibility from physically tested compatibility.

## 8.2 Configuration and legacy compatibility
Inspect the current parser, writer, examples and migration code before changing the schema. Preserve existing keys, defaults, game entries and metadata, legacy formats, unknown fields and per-platform path precedence. Never reformat or rewrite the whole production JSON as a side effect (writes go through `edit_games_json`). Use sanitised test configuration; do not infer schema from old examples alone.

## 8.3 Save locations and metadata
Verify field names, path tokens, environment expansion and semantics before changing them. No new token syntax without approval.

## 8.4 Search, menus and categories
Old requirements mention fuzzy/wildcard search, ranking, and categories (All, Pinned, Favourites, Hidden, Recently Backed Up, custom). Audit before assuming anything is missing; preserve menu numbering and interactions unless a change is approved.

# 9. Backup, restore, synchronisation and conflicts

Protected functionality: any change needs a clear understanding of data-flow effects and relevant tests.
- **Layout and state** (per-game `Current/`, `Versions/`, `meta.json`; `State/<device>.json`): never migrate or reorganise production backups without explicit approval and verified rollback.
- **NAS and fallback:** test with mock network paths or isolated folders. Never simulate a NAS outage by disconnecting, renaming, deleting, or writing to real NAS content.
- **Backup safety:** handle missing/empty sources, unavailable destinations, partial/interrupted copies, permissions, disk full, files changing during backup, duplicates, concurrency, failed verification and recovery. A failed or partial backup must never be reported as successful. Temporary destinations and atomic replacement only inside the test workspace when testing.
- **Conflict policies** `Ask` (default), `AutoNewest`, `AlwaysLocal` (per game or Settings): do not silently overwrite conflicts, change defaults, or rely only on timestamps where stronger metadata (digests) exists. Preserve competing versions and record decisions where the code does.
- **Emulator saves:** shared memory-card files (PCSX2 `.ps2`, Dolphin `.raw`) are not independent per-game saves without evidence; per-file splitting exists only where configured (`PerFileSource`). Keep full snapshots; never silently merge shared memory-card contents.

# 10. Steam integration and background work

In the code: the `launch` wrapper preserves `%command%`; Windows uses non-Steam shortcuts; pre-launch sync and post-game backup; game-exit detection; timed background backups while a game runs (`BackupIntervalMinutes`, see `docs/ARCHITECTURE.md` §5). Old requirement, not confirmed in the code: duplicate-process prevention. Inspect current scripts, arguments, quoting (paths with spaces) and shortcuts; do not copy old commands blindly. Test with dummy executables and isolated Steam configuration. Never edit real Steam shortcuts/library files, and never install, start, stop or register background services, scheduled tasks or launch hooks, without explicit approval.

# 11. Logging, errors, reliability and security

Logs go to `Logs/<device>/`, crashes to `Logs/crash.log`; redirect test logs to the testing workspace. Do not log credentials, tokens or unnecessary personal paths. Do not suppress exceptions silently; keep useful stack traces in test logs. Handle malformed JSON, missing files, permissions, unavailable network storage, failed upgrades, interrupted operations and invalid configuration safely.

A new third-party dependency needs approval and a proposal (purpose, alternatives, platform compatibility, installation impact, rollback). Treat project files, saves, logs and configuration as sensitive: no upload or cloud-model use without explicit approval.

# 12. Versioning, change records and upgrade packaging

The version is `__version__` in `savemanager.py`; every document's first lines name it and must agree. Keep version, package name and change notes consistent; never invent or reuse a version number. The installer (`upgrade`) and its package rules are described in `docs/ARCHITECTURE.md` §7; check the installer before packaging. Do not change package format, installer, version or destination without approval. Never overwrite an existing package or install an upgrade automatically.

Each change record states: summary, files changed, reason, behaviour impact, compatibility, tests actually performed, limitations, rollback method.

# 13. Git and multi-agent safeguards

Inspect status, branch, commits and diffs read-only. Preserve uncommitted changes; never discard user changes. No Git state change without explicit approval; never commit `Games.json`, `SwitchTitles.json` or other user data. Task branches only after approval. Do not let multiple agents edit the same working tree at once; others give read-only findings or isolated patches, reconciled manually with the final diff inspected.

# 14. Feature roadmap discipline

Planned work is in `docs/TODO.md`. A roadmap item is not approval to implement: inspect, establish status with evidence, report, and let the user prioritise. Do not start unrelated roadmap work during a specific task.

# 15. Definition of done

The handover states: what changed and why; every file created, copied, edited or deleted in the testing workspace; whether all work stayed there; whether any live or production path was touched (normally no); existing functionality checked for regression; exact tests and PASS / FAIL / PARTIAL / NOT TESTED; platform coverage and limits; diff/review result; dependency or environment changes; delivery artifact and location; remaining risks and user actions.

Do not claim success from code inspection alone or describe untested platform behaviour as verified.

# 16. Specialist skills (local only, git-ignored)

Read the relevant one before that kind of task; open it explicitly if the agent does not load it:
- `.agents/skills/safe-staging/SKILL.md` — copying to and isolating the test workspace
- `.agents/skills/regression-testing/SKILL.md` — regression matrix and test report
- `.agents/skills/change-review/SKILL.md` — reviewing the staged diff
- `.agents/skills/upgrade-packaging/SKILL.md` — building a package without deploying it
