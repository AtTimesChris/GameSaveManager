---
name: check-testing
description: Check which Game Save Manager test steps are done, using the program logs of the PC and the Steam Deck, then ask the user only about what the logs cannot show. Use when the user says they tested something, asks what is left to test, or types /check-testing.
---

# Check the testing

The script does all log reading. Never read the logs, `docs/TESTING.md` or `docs/testing_checks.json` whole.

1. Run `python -B -I tools/check_testing.py` from the project folder. It ticks off what the logs prove (in
   `docs/TEST_RESULTS.json`) and prints FAILED, ASK THE USER and NOT DONE YET.
   "Newest log line" older than the user's testing: the Deck sends its logs when the program closes. Say so and stop.
2. **FAILED:** for each, run `--show <id>` (at most 12 log lines). Say the cause in one or two sentences, or what is
   missing to know it. Do not write a fix before the user agrees with the cause.
3. **ASK THE USER:** use AskUserQuestion, at most 4 questions per round, one topic at a time, with the options
   "Works", "Does not work" and "Not tried yet". Anything the user already said in this chat counts: do not ask again.
   Record each answer: `--mark <id> pass|fail "<their words, short>"`. "Not tried yet" is not recorded.
4. After "Does not work": ask for one thing that would show it - a screenshot (Deck: Steam + R1), or the words on the
   screen. Gaming mode keeps its last page in `<NAS>/_GameSaveManager/logs/Deck/Gaming-last-result.txt`: read that first.
5. **NOT DONE YET:** offer the next 3 to 5 steps only, for one device, as a short numbered list.
6. Finish with: passed N of M, what failed, what to try next. Put failures (not passes) in `SessionHandoff.md`.

A step that failed is checked again by itself once the logs of a later run prove it. `--table` prints every result;
`--mark <id> reset` forgets one. New feature: add its steps to `docs/testing_checks.json` (one line each: `see` = a log
pattern, `file` = a path, `ask` = a question only the user can answer, `after` = the version it came in).
