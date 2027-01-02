# Making a release

One way only: `tools/release.py --install "D:\Program Files - Mine\GameSaveManager"`, run in the working copy `D:\Program Files - Mine\GameSaveManager-work` (the user, 2027-01-02). It builds the package, runs the whole suite once
on the files of the package, runs the live program's own Upgrade with it and compares every installed file. It stops at the first failure. Never type its steps one by one: that is how 14.8.19 was installed with two failing tests.
It prints one line for each step; the full text is in `last_release.txt` and `tests/last_run.txt`. `tools/build_package.py` is its helper. `--overlay` and the scripts in `Testing/release-help/` are the old way.

1. **Before the first change,** in the live folder: `git status` clean and equal to `origin/main` (marks of `/check-testing` are committed there first). In the working copy: `git merge --ff-only main`. The live program goes on as
   it is: the user can play and the watcher runs. `V14-GUIDE.txt`, `NasMount.sh` and `NasAutoMount.sh` are not in git: copy them from the live folder when they are missing or changed. If the copy itself is gone:
   `git worktree add -B work "D:\Program Files - Mine\GameSaveManager-work" main`.
2. **Build,** in the working copy. The change, its checks, `--only` runs of what changed. Version in `savemanager.py` and in the first line of README, CLAUDE, `docs/TODO.md` and `SessionHandoff.md`;
   `CHANGES.txt`; `docs/COMMANDS.md` by its tool; the screen steps (`docs/TESTING.md`, `docs/testing_checks.json`); the journal entry. A request without a change to a program file goes on at step 5.
3. **Just before the install:** `Backups/Packages` of the live folder holds the package of the installed version (the way back). No game open (`python savemanager.py pcwatch --status` in the live folder); else wait for its end. Stop the
   watcher: write the file `State/<device>-pcwatch.stop` there (its name as in `State/<device>-pcwatch.json`) and wait until `--status` says that it does not run. Not `pcwatch --remove`: that also takes it out of the Windows start.
4. **Test, package, install, share:** `tools/release.py --install "<the live folder>"` (Upgrade asks once: y), then start the watcher again in the live folder, also after a failure: `Start-Process pythonw "savemanager.py pcwatch --auto"`;
   `--status` must say that it runs. Ask first when the install touches another device, changes the user's data or carries a real risk. Installing on the Deck is the user's.
5. **Commit and push.** Commit in the working copy. Then in the live folder: `git add -u` (and `git add` of a new program file: the installed files are there already, the same as in the commit), `git merge --ff-only work`,
   `git push origin main` (never a force push). When git refuses the merge, something else was changed there: look, never overwrite it. Off-screen AutoTester when it has steps for what changed.
6. **GitHub's run:** do not wait for it. Look once at the start of the next chat (`gh run list -L 1`) and read only failures. Wait only when Linux, Deck or installer code changed.

**Back to the version before:** `python savemanager.py upgrade Backups/Packages/GameSaveManager-v<old>.zip`, or git. Not `upgrade --rollback` on this PC: what it kept is the folder as it was just before Upgrade, and that is the
new version already (tried 2027-01-02). On the Deck `--rollback` is right.
