---
paths:
  - "tests/**"
  - "AutoTester/**"
  - "tools/random_days/**"
  - "test_notes.json"
  - "testing_checks.json"
---

# Tests

- The suite: `tests/run_all.py` copies the program files only (no Games.json, State, Logs, Backups) to a temporary folder, and `common.py` refuses to load the live folder.
  Never give a test the live folder as its program folder. New checks go in `tests/test_<version>.py` (or a file named after the subject).
- While building: `--only word,word` for what changed. The whole suite once, at the end, by `tools/release.py`; again only after a fix. It prints the failures and one total line; every file, its whole text and the slowest files: `tests/last_run.txt`. Random days the same: `last_run.txt` and
  `last_run_together.txt` beside them. Search those files, do not print them.
- GitHub Actions (`.github/workflows/tests.yml`) runs them at every push of `main` or `ci/**` on Windows and on Linux (Python 3.14 there), and `tests/deck_real.py` with real services as a user
  `deck`: looked at once, at the start of the next chat (CLAUDE.md). A check must pass there too: log files and version folders are named by the second, and on a fast machine two steps share one.
- **Test notes are always complete (the user, 2026-12-15):** every test says what is tested, why, what should happen and what did happen; a new test file says it at its top. They are made, not typed, where
  possible: an AutoTester step has its texts in `docs/test_notes.json` (seen in a picture or checked by hand: `"seen"`), and `python -B -I tools/test_notes.py` writes `docs/TEST_NOTES.md` (the AutoTester runs it too).
- **The AutoTester** (`AutoTester/`, from `D:\Program Files - Mine\zzz AutoTester`; never change its shared files) runs steps from `AutoTester/autotest_project.py` on a copy of the program in
  `AutoTester/sandbox` (made-up games, NAS and home folders, proven before every step). A feature gets a step there, with its TESTING id, when the AutoTester can really check it; no step only to have one
  (the user, 2027-01-02). On-screen steps take the mouse and keyboard: only with the user's yes. A run with `--only` rewrites `docs/TEST_NOTES.md` with those steps alone: put the file back.
- The panel's window (16.11): a step gives `play_panel` a route (a list: press, wait, gone, back; `AutoTester/panel_hands.py`), played off screen, or with the real mouse in the on-screen tester. The made-up NAS there
  answers as slowly as the real one (`SLOW_NAS`), so a slow page fails. On screen it takes the display that nobody watches something on (`display.py`, the same file as SesshKeeper's). A step also reads the program's log (`log_since`). `tools/slow_pages.py`, in the live folder: how long the panel needs on the real saves, only reading; run it after a change to reading or comparing.
- After a change to backup, fetch, Sync, launch or keep in step: random days and two programs at the same moment.
  `tools/random_days/many.py 10 120 1 new,new 1 direct` (about a minute; its options stand at its top, also steps, switch, watch, sender, upgrade, drops, moves, shapes, bells, shrinks, forget, twins, apart,
  late, press, onelist) and `tools/random_days/together.py 25 2 1` (real processes, half a minute; words: steps, switch, kill).
- What the user must see on the screen: a step in `docs/TESTING.md` and a line in `docs/testing_checks.json`, both with the id.
- A test that restores or chooses as the Deck on Windows gives `pcwatch.proc_commands` a made-up list. `GSM_ONLY=3,7` runs single checks of the 16.0 files; random days: also `bells`, `shrinks`, `forget`, `twins`, `apart`, `late`, `press`, `onelist`.
