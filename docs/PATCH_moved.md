# Patch blocks for `moved.py` (15.9.0, TODO 310: find and fix moved games)

`moved.py` itself, its line in `FILES` (tests/run_all.py) and `tests/test_1593.py` are in this branch. These are the hooks in files that another
chat had open. `tests/test_1593.py` puts them into its own copy and skips the ones that are in already. After they are in:

- run `python -B -I tools/commands_doc.py`: there is a new command, and `test_repo_docs.py` check 3 asks for it in docs/COMMANDS.md;
- `CHANGES.txt`, docs/TESTING.md, docs/testing_checks.json, docs/ARCHITECTURE.md and CLAUDE.md know nothing of it yet, and there is no AutoTester step.

Seen, not changed: `ensure_helpers` (savemanager.py) makes "<game> - Original Save.lnk" in the backup folder only when it is not there yet, so
after a changed save folder that shortcut still opens the old place.

## 1. A program file

File: `savemanager.py`. The installer and the health check must know the new file.

Old:
```python
"quiver.py", "gameids.py",
```
New:
```python
"quiver.py", "moved.py", "gameids.py",
```

## 2. The command

File: `savemanager.py`. `moved` looks, `moved --fix` asks.

Old:
```python
    p_step = sub.add_parser("instep",
```
New:
```python
    p_mv = sub.add_parser("moved", help="save folders that are gone because a game or launcher was moved: where are they now? (changes nothing)")
    p_mv.add_argument("--fix", action="store_true", help="ask about each one, then change Games.json (a copy is kept)")
    p_mv.set_defaults(func=lambda a, c, p: run_module("moved", c, p, a) or 0)

    p_step = sub.add_parser("instep",
```

## 3. More tools

File: `savemanager.py`. A line at the end, on every device, so no number changes.

Old:
```python
    return items


def tools_menu(config, platform):
```
New:
```python
    items.append(("Find moved games: save folders that are gone, and where they are now (asks before each change)",          # 15.9.0
                  lambda: run_module("moved", config, platform, argparse.Namespace(fix=True))))
    return items


def tools_menu(config, platform):
```

## 4. The health check names it

File: `healthcheck.py`. The line about save folders that do not exist says what to do when a game was moved.

Old:
```python
do not exist on this device yet (normal for games not played here)"
```
New:
```python
do not exist on this device yet (normal for games not played here; one was moved? More tools: Find moved games)"
```

## 5. A fetch into a folder that is gone: which part was gone?

File: `savemanager.py`. "Sync all" and a start with the launch option put the save from the NAS in the old folder when that is gone: the folder is there again, and nothing shows any more that the game was moved.

Old:
```python
    copied = 0

    for change in changes:
        if change["action"] not in ("ADD", "REPLACE"):
```
New:
```python
    copied = 0
    gone = [next(p for p in [*reversed(path.parents), path] if not p.exists()) for _, path in save_set.locations if not path.exists()]      # 15.9.0

    for change in changes:
        if change["action"] not in ("ADD", "REPLACE"):
```

## 6. ... and it is remembered for `moved`

File: `savemanager.py`. Written after the copy worked, so never for a drive that is not connected; only for a game that was here before.

Old:
```python
        flog.info("COPIED %s -> %s", path, target)

    if remove_extra:
```
New:
```python
        flog.info("COPIED %s -> %s", path, target)

    if gone and copied and get_base(device_name, game["Name"]):      # 15.9.0: it was here before, so was the game moved? "moved" still asks
        try:
            note = SCRIPT_DIR / "State" / f"{safe_name(device_name)}-madeagain.json"
            known = json.loads(note.read_text(encoding="utf-8")) if note.exists() else {}
            known.update({str(folder): datetime.now().isoformat(timespec="seconds") for folder in gone if folder.exists()})
            write_json_atomic(note, known, ensure_ascii=False)
        except (OSError, ValueError, AttributeError):
            plog.debug("the note of a folder made again was not written", exc_info=True)

    if remove_extra:
```
