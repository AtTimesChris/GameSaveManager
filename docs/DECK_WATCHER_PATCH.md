# Patch for the Deck watcher (TODO 322, 323)

What `pcwatch.py` of the branch `claude/deck-watcher-d954e1` needs in the files another chat works on. Apply it when the branches are joined.
Each "Old" text is in its file exactly once (at 84e50c9); replace it by "New". `tests/test_deck_watcher.py` applies the same blocks to its own copy,
skips what is in already, and says which one does not fit any more. `sendwaiting.py` needs nothing: `systemctl`, `quoted` and `unit_folder` are used as they are.

Without this patch the watcher itself works; missing are the menus, the health check and the stricter program check in keep in step.

Look at when joining:
- Block 1 is stricter on purpose. A `Process` name that is only an argument, such as a flatpak's id behind `flatpak run`, does not count any more; the
  name must be the program's own (`dolphin-emu`, not `org.DolphinEmu.dolphin-emu`).
- After it: `python -B -I tools/commands_doc.py`, one line in `CHANGES.txt`, `pcwatch.py` in `docs/ARCHITECTURE.md` (no longer PC only), and the
  README line about the watcher. This file can go once everything is in.

## 1. The same strict program list for `instep`, `launch` and the service menu

File: `savemanager.py`. Today any argument counts: a folder called `eden` on a command line is taken for the open program eden, and keep in step waits for nothing. `pcwatch.proc_programs` is the one parser.

Old:
```python
    """Looks through /proc for a program whose command line contains one of the names as a file name."""
    wanted = set()

    for name in names:
        base = name.lower()
        wanted.add(base)
        wanted.add(base[:-4] if base.endswith(".exe") else base + ".exe")

    me = os.getpid()

    for entry in os.scandir("/proc"):
        if not entry.name.isdigit() or int(entry.name) == me:
            continue

        try:
            with open(f"/proc/{entry.name}/cmdline", "rb") as f:
                data = f.read()
        except OSError:
            continue

        for part in data.split(b"\0"):
            base = part.decode("utf-8", "ignore").replace("\\", "/").rsplit("/", 1)[-1].lower()

            if base in wanted:
                return True

    return False
```
New:
```python
    """Is one of these programs open? The Deck watcher's own list: the program itself, a Windows program under Proton or the script
    behind an interpreter; never a folder or another word that only has the same name, and never this program's own command lines."""
    sys.path.insert(0, str(SCRIPT_DIR))
    import pcwatch
    running, _ = pcwatch.proc_programs()
    return any(pcwatch.plain(name) in running for name in names)
```

## 2. Status names the watcher on the Deck, once it is set up

File: `savemanager.py`. `service_on()` only looks for one link in the home folder.

Old:
```python
    if platform == "Windows":                               # 15.1.0
        try:
            sys.path.insert(0, str(SCRIPT_DIR))
            import pcwatch
            running, text = pcwatch.status(sys.modules[__name__], device_name)
            facts["pc_watcher"] = {"running": running, "text": text}
            print("  PC watcher: " + text)
        except Exception:
            pass
```
New:
```python
    try:                                                    # 15.1.0; the Deck: only when it is set up there
        sys.path.insert(0, str(SCRIPT_DIR))
        import pcwatch

        if platform == "Windows" or pcwatch.service_on():
            running, text = pcwatch.status(sys.modules[__name__], device_name)
            troubles = [t["text"] for t in pcwatch.problems(sys.modules[__name__], device_name).values()]
            facts["pc_watcher" if platform == "Windows" else "deck_watcher"] = {"running": running, "text": text, "problems": troubles}
            print(f"  {'PC' if platform == 'Windows' else 'Deck'} watcher: {text}" + "".join(f"\n    not solved yet: {t}" for t in troubles))
    except Exception:
        pass
```

## 3. More tools: the last line on the Deck

File: `savemanager.py`. At the end of the list, so no number changes.

Old:
```python
                      lambda: run_module("sendwaiting", config, platform, argparse.Namespace(ask=True))))
```
New:
```python
                      lambda: run_module("sendwaiting", config, platform, argparse.Namespace(ask=True))))
        items.append(("Deck watcher: back up games started without the launch option (on or off)",
                      lambda: run_module("pcwatch", config, platform, argparse.Namespace(ask=True))))
```

## 4. Its heading in More tools

File: `savemanager.py`

Old:
```python
"PC watcher", "Send waiting")),
```
New:
```python
"PC watcher", "Send waiting", "Deck watcher")),
```

## 5. NEEDS YOU in gaming mode

File: `savemanager.py`. A notice may not be shown there. Choosing the line shows the whole text and takes it off the list; the watcher puts it back when it happens again.

Old:
```python
        return items + [(f"CHOOSE: {name}  (emulator or recomp)", "do", (lambda n=name, e=entry: pick_step(n, e)))      # 15.0.0
                        for name, entry in sorted(step_waiting(device_name).items())]
```
New:
```python
        items += [(f"CHOOSE: {name}  (emulator or recomp)", "do", (lambda n=name, e=entry: pick_step(n, e)))      # 15.0.0
                  for name, entry in sorted(step_waiting(device_name).items())]
        return items + [(f"WATCHER: {entry['text']}"[:80], "do", (lambda k=key, e=entry: watcher_seen(k, e)))
                        for key, entry in sorted(watcher_problems(device_name).items())]

    def watcher_seen(key, entry):
        import pcwatch
        pcwatch.forget_problem(sys.modules[__name__], device_name, key)
        return f"{entry['text']}  ({short_stamp(entry['when'])})  Taken off this list; back up or Sync all does it by hand."
```

## 6. What the watcher could not do, for the two menus

File: `savemanager.py`

Old:
```python
def step_groups_of(settings, platform, game):
```
New:
```python
def watcher_problems(device_name):
    """{key: {"text", "when"}} of the watcher (PC and Deck) that are not solved yet. Reads one small file here."""
    try:
        sys.path.insert(0, str(SCRIPT_DIR))
        import pcwatch
        return pcwatch.problems(sys.modules[__name__], device_name)
    except Exception:
        return {}


def step_groups_of(settings, platform, game):
```

## 7. The normal menu

File: `savemanager.py`

Old:
```python
            print(f"\n NEEDS YOU: {len(waiting_choice)} save(s) changed in two places - X to choose: {names}")
```
New:
```python
            print(f"\n NEEDS YOU: {len(waiting_choice)} save(s) changed in two places - X to choose: {names}")

        for entry in watcher_problems(device_name).values():
            print(f"\n The watcher could not do this: {entry['text']}  ({short_stamp(entry['when'])})")
```

## 8a. Help texts

File: `savemanager.py`. Afterwards run `tools/commands_doc.py`.

Old:
```python
"PC: notice games that were opened outside this program, back them up when they close"
```
New:
```python
"notice games that were opened outside this program, back them up when they close (PC and Deck)"
```

## 8b. Help texts

File: `savemanager.py`

Old:
```python
"start it with Windows, and now"
```
New:
```python
"start it with Windows / with the Deck, and now"
```

## 8c. Help texts

File: `savemanager.py`

Old:
```python
"do not start it with Windows any more, and stop it"
```
New:
```python
"do not start it by itself any more, and stop it"
```

## 8d. Help texts

File: `savemanager.py`

Old:
```python
p_pc.add_argument("--status", action="store_true", help="is it running?")
```
New:
```python
p_pc.add_argument("--status", action="store_true", help="is it running? On the Deck also: which games it cannot see")
```

## 8e. Help texts

File: `savemanager.py`

Old:
```python
"how Windows starts it: no window, and only while the setting PcWatch is on"
```
New:
```python
"how Windows (while the setting PcWatch is on) and the Deck's service start it: no window"
```

## 9. Health check on the Deck

File: `healthcheck.py`. Said only when it is set up, like the timer above it.

Old:
```python
    if platform == "Windows" and settings.get("PcWatch"):
        try:
            sys.path.insert(0, str(sm.SCRIPT_DIR))
            import pcwatch
            running, text = pcwatch.status(sm, sm.get_device_name(settings, platform))
```
New:
```python
    if platform != "Windows":
        try:
            sys.path.insert(0, str(sm.SCRIPT_DIR))
            import pcwatch

            if pcwatch.service_on():
                running, text = pcwatch.status(sm, sm.get_device_name(settings, platform))
                say("ok" if running else "warn", "Deck watcher: " + text, "" if running else "Start it again: python savemanager.py pcwatch --install")
        except Exception as error:
            say("warn", "The Deck watcher could not be checked", repr(error)[:100])

    if platform == "Windows" and settings.get("PcWatch"):
        try:
            sys.path.insert(0, str(sm.SCRIPT_DIR))
            import pcwatch
            running, text = pcwatch.status(sm, sm.get_device_name(settings, platform))
```
