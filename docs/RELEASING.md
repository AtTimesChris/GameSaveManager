# Making a release

One way only: `tools/release.py`. It builds the package, runs the whole suite once on the files of the package, and with `--install` runs the program's own Upgrade and compares every installed file.
It stops at the first failure. Never type its steps one by one: that is how 14.8.19 was installed with two failing tests. `tools/build_package.py` is its helper, not a second way.
The scripts in `Testing/release-help/` (not tracked) are the old way and are not used any more.

1. **Worktree.** The main folder clean and equal to `origin/main`, then `git worktree add -b next/<version> Testing/wt-<version> main`. Program files are changed there, never in the main folder.
2. **Build.** The change, `tests/test_<version>.py`, `--only` runs of what changed. Version in `savemanager.py` and in the first line of README, CLAUDE, `docs/TODO.md` and `SessionHandoff.md`; `CHANGES.txt`;
   `docs/COMMANDS.md` by its tool; the screen steps (`docs/TESTING.md`, `docs/testing_checks.json`). Commit on the branch.
3. **Hand over.** Copy the changed program files and the whole `tests` folder to `Testing/<version>/`. That folder is only what the package is made from: nothing is edited there. It is needed because a worktree
   lacks three files that are not in git (the guide and the two NAS scripts).
4. **Test, package, install**, in the main folder: `python -B -I tools/release.py --overlay Testing/<version> --install`. A game may be open, a backup may not run. Ask first when the install touches
   another device, changes the user's data or carries a real risk. The package goes to the NAS for the Deck by itself; installing on the Deck is the user's.
   If `tools/` itself changed in this version, run the worktree's tests of it first: the main folder still has the old tool.
5. **Move `main`.** In the main folder: `git merge-base --is-ancestor main next/<version>` must succeed and nothing but the installed program files may be changed there. Then `git reset --mixed next/<version>` and
   `git restore -- docs tests tools AutoTester .claude/rules .claude/skills .github README.md CLAUDE.md SessionHandoff.md`. `git status` must be clean.
6. **Push** (never a force push) and look at GitHub's run (`gh run list`).
7. Off-screen AutoTester when it has steps for what changed. Then the journal entry, and remove the worktree and its branch.

Back to the version before: `python savemanager.py upgrade --rollback`.
