---
paths:
  - "savemanager.py"
  - "solving.py"
  - "sendwaiting.py"
  - "healthcheck.py"
  - "moved.py"
  - "newdevice.py"
---

# Saves, backups and the NAS

For every change to backup, restore, fetch, Sync, conflicts, or anything that reads or writes the NAS. Afterwards: random days and `together.py` (rules file `tests`).

- Conflicts: a save that cannot become the shared copy is kept as `Versions/<date>__<device>__ConflictCopy` and remembered in
  `State/<device>-conflicts.json` (`note_conflict`, `waiting_conflicts`, `keep_mine`, `settle_one`). "Known here" does not mean
  "newer here": every state goes through `analyze_for_pull` (`behind_shared` finds an older save).
- One answer to "which side changed" (16.8): `analyze_for_pull`, and `verdict` for whoever acts on it (Sync all, `pull_now`, the start of a game); nobody compares a base, a marker or a digest beside it. Is an upload running:
  `upload_runs`. A new state or rule gets its line in the table of `tests/test_16_8_verdict.py` first. `note_conflict`, `keep_mine`, `keep_this_save` give False when nothing could be written down: say so (`kept_text`).
- One sender (16.9): a local backup goes to the NAS only through `push_to_nas` (Sync: `sync_game_folder` translates its answer). It alone deals with a failure: nobody else calls `give_up_upload` for it. What a failed upload left
  (`half_there`) is kept with `keep_shared_version(whole=False)` = `NotWhole`. A new state gets its line in `tests/states_lab.py`, which both tables use. An answer of a fetch, choice or restore is read with `did_what`, never by its words.
- The local backup follows the save (15.8.1): Sync sends the local backup folder, not the save. Whatever replaces a save (fetch, restore, choice) ends in
  `renew_local_backup`; before a send `renew_before_sending`; "keep mine" goes through `keep_this_save`, never `keep_mine` alone; Sync all
  sends it in the same run (`keep_and_send`, 15.9.19).
- A backup's record (15.7.0): meta.json's digest is what `check_copies` found in Current, never a fingerprint taken from the save afterwards. Compare a
  record with `record_digest` (records from before 15.0 counted ExtraData0 / 1). Files go into a game's folder only through `copy_atomic`.
- Waiting backups (`sendwaiting.py`, 15.8.0): `waiting()` serves the PC watcher and the Deck's timer (systemd --user, `sendwaiting --install`, run by the
  user). `look()` runs every 15 minutes before anything is loaded: keep it free of the log and, when nothing waits, of the NAS.
- No save leaves the NAS without a version: an upload keeps the copy that is there unless this device holds it (`held_here`), the plain `backup` never lets a newer date win when
  both devices changed a save (15.9.0). Files of an older layout may lie beside the folders of a game with several save places: a list of backup files that is compared with a record or put in place goes through
  `in_its_places` (15.9.15). Whoever writes to a game on the NAS has it through
  `claim_upload` (15.9.22: the marker can be made by one device only, and the copy is still the one that was decided about; None = not now), never `mark_busy` alone; a fetch looks at
  `upload_state` before and after reading. Try a change here with `tools/random_days/together.py`. A record may name places that it does not count (`not_counted`: a card that is out); a fetch takes such a place whole or not at all.
- The daily check (15.9.10): `healthcheck.verify_some` through the watcher's `check_some`, notes in `State/<device>-checked.json`; it only reads, and says nothing certain while an upload
  marker is there. A copy noted as damaged is compared file by file and made right (`known_damaged`, `repair_damaged`, 15.9.12): by its record alone it looks "unchanged" for ever. It is a watcher problem with the key `damaged <game>` until a later check finds it right.
- Questions to the NAS are the time a user waits (15.9.7): list a folder once (`os.scandir`), never ask for each file or version. Sync all's first step skips a game that
  `in_step_already` knows from this device's own files (`State/<device>-versions-sent.json`), because its second step looks at every game; plain Sync skips nothing (the watcher, the timer and the send button skip too: `sync --quick`, `only`, 16.10). Count before and
  after with `tests/test_fewer_questions.py`. Backup all asks ahead (`look_ahead`, 15.9.16): that record only serves "nothing changed"; anything else reads it again at its turn.
- A NAS that goes away (15.9.5): Windows calls it "not found" (codes 53, 67) as well, and Python 3.14 hides every error in `exists()`, `is_dir()`, `rglob()`. So an empty list of
  files is never a save: `apply_restore` refuses it, `nas_copy_complete` wants the record, or for a copy without one a folder that answers. A fetch or restore brings everything to
  this device first (`bring_here`, `gsm-fetch-xxxxxx.gsm-part` beside the save folder), then renames. Try a change here with the random days, option `drops`.
  Between those renames `State/<device>-halfway-<game>.json` stands; `finish_half_way` (15.9.18, at every start) ends what a power cut stopped, only when every file is still the old or already the new one.
- Another save folder for an entry (15.9.23): `from_new_place` compares the save there with the last backup here (`source` and `of_fetch` in its record, the folders made anew by a fetch, the versions); not newer work
  on that one = `NEW_PLACE` in NEEDS YOU, on every way to the NAS. Random days: option `moves`.
- The age of a marker or lock on the NAS is asked with `age_there` or `old_marker` (the NAS's own clock, 15.9.27; for many at once `clock_there`, asked once), never `time.time()` minus its date. A fetch or restore looks first whether a program holds a file
  open (`held_open`) and puts the old save back when it fails between two files (`put_back`).
- A save can change its layout (15.9.32: a file becomes a folder, or only capitals change, which is one file to Windows and a NAS, two to the Deck). In a backup folder the names in the way go first
  (`remove_first`, `make_room`, `right_capitals`); in a live save `what_goes` says what goes, `left_out_in_the_way` what must be kept besides the counted files. Never "copy, then remove the old names".
  Try a change here with the random days, option `shapes`. On Windows `Path.rglob` hides a second name that differs in capitals: use `os.scandir` / `os.listdir`.
- Shared settings are written only inside `sharing_turn` (a lock file on the NAS, two minutes) and `save_turn("settings")`, after `_as_read` says that both copies are still what was merged (15.9.24).
- Moved games (`moved.py`, 15.9.0): only paths this device used before, candidates from what is known (never a search over a drive), compared with the last backup, written after a
  yes. Python 3.14 answers no to `exists()` / `is_dir()` when a NAS is gone: decide about a NAS folder as `folder_there` does.
- `healthcheck.look_into` lists every NAS folder once for all checks; what waits for the NAS is decided by `sendwaiting` alone (`waiting`, `not_synced`; `here_only` for the menu).
- **16.0, both devices look after themselves** (reports and designs: SessionHandoff 16.0). Who makes a new shared save calls `tell_others` last (the bell, `last-upload.json`; the watchers `listen` each minute).
  Any way to or from the NAS asks `linked_hold` first: every entry of a linked game goes together (`linked_after_game`, note `State/<device>-linked-<group>.todo`, `finish_linked`). `linking.py` finds links:
  certain only by title ID, disc code, the same save now or a link on another device, never by a name; nothing is linked without a yes, both saves are kept first (`BeforeLink`).
- `hold_smaller` / `holds_less_there` (16.0): a save that lost much is not sent before a choice; it goes by itself only on proof. A new way to put a save in place calls `renew_local_backup(look=False)`.
- `solving.py` (16.0): `look` gives a token for exactly the saves shown, `choose` does nothing with another one; every button and screen goes through it (`choice_on_screen`, `replacing`), never `settle_one` / `pull_now`
  directly. Whatever replaces a save asks `something_runs` before and during the work. `apply_restore(seen=)` = the NAS state from before the look. A new watcher problem needs a line in `solving.KINDS`.
- A marker of an upload that this device left behind (`left_behind`: "failed" or its program is gone) is no "busy" (16.1); who catches an error of an upload calls `give_up_upload`. Reasons for the user go through
  `otherdevices.plain_why`, names through `said_name` / `named_ids`. The end of gaming mode is `leave_now` (os._exit); what must happen at the end is an `atexit`.
- Backups during play (16.3): `every_minute` takes a save that rested (`QUIET_OPEN`) or at the latest after `OPEN_MOST`; `kept_open` = which save of a game was taken (two programs of one game). `session["saved"]` is the time
  from before the backup. Versions: `trim_versions(days=)` / `one_a_day`; whoever trims passes `version_days`.
- Many questions to the NAS of one kind go through `several_at_a_time` (16.11: `list_files`, `folder_digest` do it; it notices by itself that a place is slow). Two saves beside each other are read from a copy near by
- `save-files.json` next to a large backup (16.12, `note_files`, `files_noted`): each file's fingerprint and the files that say how far the game is. Only to show something (`solving.seen_here`); what replaces a save reads the files
  (`nas_copy_complete`, the token in `choose`). Never part of `meta.json`: a list that comes late would put an old record over a new one. It counts only while it fits the record. `SeenFile` is for one look, never kept.
  (`solving.reading_room`, `nearby`), only for showing and reading: who replaces something works with the files on the NAS. Nothing is compared again for each link of a card (`instep.only_left_out`).
- A version or snapshot is copied with `copy_folder` / `copy_files` (16.10: big files by Windows itself, which lets the NAS do it; from eight files on four at a time), never with a loop of `copy2`. Not for a live save or Current: those go file by file through `copy_atomic`.
- The last save changes: `State/<device>-recent.json` (`note_recent`, read by the watcher's icon; never read the NAS from that menu).
