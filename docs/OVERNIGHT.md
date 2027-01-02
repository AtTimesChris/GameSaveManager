# Working overnight

Only when the user starts a run by pasting the brief from `D:\Program Files - Mine\zz Overnight prompts for Projects\next-week\prompt-GameSaveManager.md`. For that run only, the brief replaces "cause first" and
"ask before committing".

- Work only in a git worktree `Testing/overnight-<date>` on its own branch: nobody is watching, and the main folder is the live program.
- Status file `Testing/OVERNIGHT_STATUS.md` (not committed). Questions go there; never wait for an answer.
- No install, package, push or merge: those are for the user in the morning. Never run the installed program or the watcher on real games.
- The queue is `docs/TODO.md`: items marked **[overnight]** first, then the open items from 260 on. Nothing that needs the user's screen, emulators, the Deck or an answer.
- In the morning the user reads the report, then says whether to merge the branch into `main` and install it.
