# Making a release

One way only: `tools/release.py --install`, in the main folder, where the work was done (the user, 2027-01-02). It builds the package, runs the whole suite once on the files of the package, runs the program's own Upgrade and
compares every installed file. It stops at the first failure. Never type its steps one by one: that is how 14.8.19 was installed with two failing tests. `tools/build_package.py` is its helper. `--overlay` and the scripts
in `Testing/release-help/` are the old way.

1. **Before the first change.** `git status` clean and equal to `origin/main`; `Backups/Packages` holds the package of the installed version (the way back). Stop the watcher: write the file `State/<device>-pcwatch.stop`
   (its name as in `State/<device>-pcwatch.json`) and wait until `python savemanager.py pcwatch --status` says that it does not run. Not `pcwatch --remove`: that also takes it out of the Windows start.
   Tell the user not to start games until it is done: Steam starts the program from this folder.
2. **Build.** The change, its checks, `--only` runs of what changed. No file may stand that does not compile. Version in `savemanager.py` and in the first line of README, CLAUDE, `docs/TODO.md` and `SessionHandoff.md`;
   `CHANGES.txt`; `docs/COMMANDS.md` by its tool; the screen steps (`docs/TESTING.md`, `docs/testing_checks.json`).
3. **Test, package, share:** `python -B -I tools/release.py --install` (Upgrade asks once: y). It says "Changes: none", because the files are here already; what it adds is the kept package and the copy on the NAS for the Deck.
   Ask first when the install touches another device, changes the user's data or carries a real risk. Installing on the Deck is the user's.
4. **Start the watcher again:** `Start-Process pythonw "savemanager.py pcwatch --auto"`; `pcwatch --status` must say that it runs. Also when the work is broken off: first back to the last commit, then the watcher.
5. **Commit and push** (never a force push), and look at GitHub's run (`gh run list`). Off-screen AutoTester when it has steps for what changed. Then the journal entry.

**Back to the version before:** `python savemanager.py upgrade Backups/Packages/GameSaveManager-v<old>.zip`, or git. Not `upgrade --rollback` on this PC: what it kept is the folder as it was just before Upgrade, and that is the
new version already (tried 2027-01-02). On the Deck `--rollback` is right.
