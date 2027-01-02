---
paths:
  - "selfupdate.py"
  - "otherdevices.py"
  - "build_package.py"
  - "release.py"
---

# Upgrade, rollback, the other devices

For every change to the installer, or to what one device tells another. Making a release: `docs/RELEASING.md`.

- Upgrade and rollback (15.9.34): program files are written only by `put_program_files` (all or none, `savemanager.py` last). A kept version is whole when `savemanager.py` is in it, because it is copied last.
  `State/upgrade-halfway.txt` names the kept version while files are replaced; when it is still there, the next Upgrade and `--rollback` use that one (`kept_before_cut`). A zip is read with `except Exception`: a damaged one raises more than `BadZipFile`.
  Order: make ready, `keep_package`, keep the old version, install, share on the NAS.
- The other device's problems (15.9.33, `otherdevices.py`): `problems.json` beside `version.json` on the NAS. Made from this device's files only, sent by `push_logs`, read in the background. A new kind of
  failure is told with `note_trouble`; nothing there may wait, ask or stop anything.
- Events: `note_event` / `event_line` / `what_happened` (one list); other devices only through `otherdevices.seen`, always a list, never "the other one": phone emulators may come.
- `selfupdate.py` (Deck, off): `upgrade --auto`; exit 0 installed, 1 failed, 3 does not start and is back, 4 not now, 5 could not be put back. It stays the last block of `every_minute`. `newgames.py`: only known places, never a drive; tests set
  `GSM_NEW_GAMES=0`. `newdevice.py`: a new state of `analyze_for_pull` must be known there too. Play time is written only through `record_play` / `playtime.record`, each device its own file.
