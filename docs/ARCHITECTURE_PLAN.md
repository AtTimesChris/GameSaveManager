# Plan: the architecture (asked for by the user on 2027-01-02)

Three versions, in this order, each tested and released by itself (`docs/RELEASING.md`), best in a new chat each. Nothing the user sees changes: every command, menu number, setting, State file name and log line stays.
Source: the review of 2026-12-31 (`architecture-review-20261231-145048.html`, only on this PC, made from 16.3: look again at each place), looked at again in 16.7 on 2027-01-02.

## 1. One answer to "which save is newer" (review 1 and 4): built in 16.8

`analyze_for_pull` / `verdict`, `upload_runs`, `waits_by_date`; the two switches only through `solving.watch_games` / `only_the_save`. What differed and what was decided: `docs/ARCHITECTURE.md`, "One verdict"; every state: `tests/test_16_8_verdict.py`.
Which save is further, when both changed, stays a question of its own (`saveread.settles`, different for each game).

## 2. Sending and settling (review 2, 3, 5)

- One sender of a local backup instead of `push_to_nas` and `sync_game_folder`, with one rule for a failure: today one leaves the marker and the other removes it.
- A fetch or choice gives back an outcome beside its sentence. Today `pcwatch`, `newdevice` and `solving` read the first words of the text ("Fetched", "Both devices", "This device already").
- **A half upload becomes an ordinary version (found 2027-01-02, in 16.7 as well, by `together.py` under a heavy load; shown by a made-up failure at the second file):** the copy on the NAS then holds files of two saves, and the next
  upload of this device keeps it in Versions as if it were whole (`keep_shared_version` in `push_to_nas` and `sync_game_folder`; `backup_one_game` calls such a one `NotWhole`). The half copy is never fetched (`nas_copy_complete`), and both real saves are
  kept; but Restore shows a version that is none. Goes with the one rule for a failure.
- `keep_mine` and `note_conflict` are done (16.8). The other names in `HIDES` of `tests/test_rules.py`, one by one.
- Four places still ask the age of a marker by this device's clock (`layout_moves`, two in `repair`, `healthcheck`): `age_there`, never `time.time()`.
- One place for the names of the State files (TODO 308).

## 3. savemanager.py in parts, program files in sub folders

**What an installed 16.6 does with a package that has a file in a sub folder (tried 2027-01-02 on a made-up copy on Windows, `romm.py` moved):** Upgrade says it went well, but leaves the file out without a word
(`package_program_files` takes plain names only), the old `romm.py` of 16.6 stays beside the new program, and the first start does not repair it. `--rollback` to 16.6 works. So the moved version must be able to put itself right:
- `savemanager.py` in the root is a small start: standard library only, before any other import and for **every** command (also `launch`, `panel`, `upgrade`): are all parts there and of this version? If not, take them from this version's
  own package in `Backups/Packages`, which the old installer keeps (as `restore_missing_program_files` does today, but that one knows plain names only, runs late and skips those commands). All or nothing; if it cannot, say how to go back and change nothing.
- Then it does not matter which version a device comes from. Try it from 16.6, 16.7 and the version before, by Upgrade, by the Decky button (`upgrade --auto`: `selfupdate.tried` copies plain names into its test folder and may refuse) and after a cut.
- Old flat files left in the root must never be imported instead of the new ones; they are removed only when they are exactly a file of an older version, kept in `Backups/Program versions`. `--rollback` must bring the flat version back.
- In the root stay: `savemanager.py`, `GameSaveManager.bat`, `GameSaveManager.sh`, the two NAS scripts, `CHANGES.txt`, the guide (Steam shortcuts, the watcher, the Deck's service and the Decky plugin start from there).
- Also know sub folders: `PROGRAM_FILES`, `put_program_files`, `roll_back`, `kept_before_cut`, `release.py` (`iterdir`), `build_package.py`, `tests/run_all.py`, `common.py`, the AutoTester, `load_parts`, the watcher's list of files that make it restart, `healthcheck`.
- **The trap of splitting:** the modules get the main module as `sm`, and the tests replace functions on `sm`. A function that moved and calls its neighbour directly no longer sees such a replacement. Move one subject at a time (screens, launch, upgrade, NAS,
  backup), keep every name reachable as `sm.<name>`, no logic changed in the same commit, suite after each subject.
- Parts by subject as in `.claude/rules/`, so that a rule file is meant for its own part and loads only then. Files of at most about 2,000 lines.

Gain in tokens: some, not large. A third of what the tools brought into the chats of this project came from looks into `savemanager.py`, but those are already pieces of about 6,400 characters. Smaller files mean fewer searches and only the rules of one subject.
