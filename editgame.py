"""
Change one game's entry in Games.json from the menu (15.9.6, TODO 14):  edit "<game>"  or the last line of the game menu.
What can be changed: the save folder of this device, which files count (Include / Exclude), what happens when both devices changed the save,
how many versions are kept, and the program names (for the watcher). Each change shows the old and the new value, says what it means for the
backups that are there, and is written only after a yes, through edit_games_json (a dated copy of the file is kept first).
Nothing here touches a save or a backup.
"""
import os, textwrap
from pathlib import Path

POLICIES = (("Furthest", "the save that is further, when that is certain; else you are asked"), ("Ask", "you are always asked"),
            ("AutoNewest", "the newer date wins by itself"), ("AlwaysLocal", "this device's save always wins"))


def entry_of(data, name):
    """The one entry with this name in the file as it is written, or None (a game that an emulator entry makes has none)."""
    found = [g for g in data.get("Games", []) if isinstance(g, dict) and g.get("Name") == name]
    return found[0] if len(found) == 1 else None


def folder_key(platform):
    return "Source" + ("" if platform == "Windows" else platform)


def whole_place(sm, path, settings, platform):
    """Why this can never be the save folder of one game ("" = it can): a drive, the home folder, AppData, the program or a backup folder."""
    path, home = Path(path), Path(os.environ.get("USERPROFILE") or Path.home())
    same = lambda other: bool(other) and sm.same_path_key(path) == sm.same_path_key(other)

    if path.parent == path or os.path.ismount(path):
        return "that is a whole drive"

    for other, what in ((home, "your whole home folder"), (home / "Documents", "your whole Documents folder"), (os.environ.get("APPDATA"), "the whole AppData folder"),
                        (os.environ.get("LOCALAPPDATA"), "the whole AppData folder"), (home / ".config", "the whole .config folder"),
                        (home / ".local" / "share", "the whole .local/share folder")):
        if same(other) or other and path in Path(other).parents:
            return "that is " + what if same(other) else "your own folders lie in it"

    for root in (*sm.get_roots(settings, platform), sm.SCRIPT_DIR):
        if root and (same(root) or Path(root) in path.parents or path in Path(root).parents):
            return "that is a folder of this program or its backups"

    return ""


def who_uses(sm, config, platform, name, path):
    """The other games of this device whose save folder is this one, lies in it, or holds it."""
    found, settings, mine = [], config.get("Settings", {}), Path(sm.same_path_key(path))

    for game in config.get("Games", []):
        if game["Name"] == name:
            continue

        save_set = sm.get_save_set(game, settings, platform)

        for _, other in save_set.locations if save_set else ():
            other = Path(sm.same_path_key(other))

            if other == mine or other in mine.parents or mine in other.parents:
                found.append(game["Name"])
                break

    return found


def last_backup(sm, game, settings, platform):
    """{file: path} of the newest backup that can be read here (local first: fast)."""
    for root in reversed(sm.get_roots(settings, platform)):
        if root and sm.reachable(root):
            files = sm.list_files(sm.game_dir(root, game["Name"]) / "Current", [], [])

            if files:
                return files

    return {}


def words(text):
    """'a, b' -> ['a', 'b']; '-' or nothing -> []."""
    return [] if text.strip() == "-" else [part.strip().strip('"') for part in text.split(",") if part.strip().strip('"')]


def shown(value):
    return ", ".join(map(str, value)) if isinstance(value, (list, tuple)) and value else "-" if value in (None, "", [], ()) else str(value)


def write(sm, game, title, old, new, notes, change):
    """Old and new next to each other, what it means, then a yes. True = written (and the game in memory changed too)."""
    print(f"\n   {title}\n     now:  {shown(old)}\n     new:  {shown(new)}")

    for note in notes:
        print(textwrap.fill(note, 84, initial_indent="     ! ", subsequent_indent="       "))

    if sm.ask("\nWrite this to Games.json? [y/N]: ").strip().lower() != "y":
        print("Nothing was changed.")
        return False

    done = []

    def edit(data):
        entry = entry_of(data, game["Name"])

        if entry is None:
            return False

        change(entry)
        done.append(True)

    if sm.edit_games_json(edit) is None or not done:
        print("Nothing was changed (the entry was not found in Games.json).")
        return False

    change(game)
    sm.plog.info("EDIT     %s: %s: %s -> %s", game["Name"], title, shown(old), shown(new))
    print("Written. The copy from before is in Backups/Games.json.")
    return True


def set_key(key, value):
    """A change for write(): this key gets the value; an empty one goes (then the setting counts)."""
    def change(entry):
        if value in (None, "", []):
            entry.pop(key, None)
        else:
            entry[key] = value

    return change


def edit_folder(sm, game, config, platform):
    settings, key = config.get("Settings", {}), folder_key(platform)
    places = [p for p in game.get("Locations") or [] if isinstance(p, dict)]
    place = game

    if places:
        print("\n   This game has several save places:")

        for number, one in enumerate(places, start=1):
            print(f" {number}  {sm.location_label(one, number)}: {one.get(key) or '-'}")

        pick = sm.ask("Which one? (number, Enter = cancel): ").strip()

        if not (pick.isdigit() and 1 <= int(pick) <= len(places)):
            return

        place = places[int(pick) - 1]

    old = place.get(key, "")
    print("\n   The save folder on this device: type it or drag it in; - = none here.")
    text = sm.ask("Which folder? (Enter = cancel): ").strip().strip('"')

    if not text:
        return

    notes, new = [], ""

    if text == "-":
        notes.append("This device then no longer backs up or fetches this game. Its backups stay.")
    else:
        path = sm.expand_path(text, settings, platform)
        bad = "a full path is needed (it must start with a drive or /)" if not Path(path).is_absolute() else whole_place(sm, path, settings, platform)

        if bad:
            print(f"Not possible: {bad}.\nNothing was changed.")
            return

        new, there = sm.portable_path(path, platform), Path(path)
        files = sm.list_files(there, game.get("Include", []), list(settings.get("GlobalExclude", [])) + list(game.get("Exclude", []))) if there.exists() else {}
        others = who_uses(sm, config, platform, game["Name"], there)

        if not there.exists():
            notes.append("This folder is not there (yet). Until it is, nothing is backed up.")
        elif not files:
            notes.append("There are no files in it that count (see Include / Exclude).")
        else:
            notes.append(f"{len(files)} file(s) in it count, newest {sm.format_time(max(p.stat().st_mtime for p in files.values()))}.")
            kept = {} if places else last_backup(sm, game, settings, platform)

            if kept and not set(files) & set(kept):
                notes.append("None of them has a name that is in the last backup: is this really the same game?")

        if others:
            notes.append("Another game uses this place too: " + ", ".join(others[:4]) + ". One save would be backed up twice.")

    if sm.same_path_key(old or ".") == sm.same_path_key(new or "."):
        print("That is the folder it has already.")
        return

    number = places.index(place) if places else None

    def change(entry):
        target = entry["Locations"][number] if number is not None else entry

        if new:
            target[key] = new
        else:
            target.pop(key, None)

    write(sm, game, "Save folder on this device" + (f" ({sm.location_label(place, number + 1)})" if places else ""), old, new, notes, change)


def edit_files(sm, game, config, platform, key):
    """Include (only these) or Exclude (not these), with what it means for the files that are there now."""
    settings, old = config.get("Settings", {}), list(game.get(key, []))
    print(f"\n   {'Only these files' if key == 'Include' else 'Files to leave out'}, with commas (e.g. *.sav, slot1/*); - = {'every file' if key == 'Include' else 'none'}.")
    text = sm.ask("Which files? (Enter = cancel): ")

    if not text.strip():
        return

    new, notes = words(text), ["This counts on all your devices."]
    save_set = sm.get_save_set(game, settings, platform)

    if save_set and save_set.exists():
        rules = {"Include": list(game.get("Include", [])), "Exclude": list(game.get("Exclude", []))}
        count = lambda r: save_set.files(r["Include"], list(settings.get("GlobalExclude", [])) + r["Exclude"])
        before, after = count(rules), count(dict(rules, **{key: new}))
        gone = sorted(set(before) - set(after))
        notes.append(f"Files that are backed up here: {len(before)} now, {len(after)} then.")

        if gone:
            notes.append("No longer backed up: " + ", ".join(gone[:5]) + (f" ... and {len(gone) - 5} more" if len(gone) > 5 else "") + ". Older versions keep them.")

        if before and not after:
            print("Not possible: no file would be left to back up. Nothing was changed.")
            return

    if new == old:
        print("That is what it has already.")
        return

    write(sm, game, "Only these files (Include)" if key == "Include" else "Left out (Exclude)", old, new, notes, set_key(key, new))


def edit_policy(sm, game, config, platform):
    now = game.get("ConflictPolicy")
    print("\n   When both devices changed this save:\n 1  The setting for all games")

    for number, (name, text) in enumerate(POLICIES, start=2):
        print(f" {number}  {name}: {text}")

    pick = sm.ask("Which one? (number, Enter = cancel): ").strip()

    if not (pick.isdigit() and 1 <= int(pick) <= len(POLICIES) + 1):
        return

    new = None if pick == "1" else POLICIES[int(pick) - 2][0]

    if new == now:
        print("That is what it has already.")
        return

    write(sm, game, "When both devices changed it (ConflictPolicy)", now or "the setting", new or "the setting", ["The save that is not used always goes to Versions."],
          set_key("ConflictPolicy", new))


def edit_versions(sm, game, config, platform):
    settings, old = config.get("Settings", {}), game.get("VersionCount")
    standard = settings.get("VersionCount", sm.DEFAULT_VERSION_COUNT)
    print(f"\n   How many versions to keep: a number from 1; 0 = the setting ({standard} now).")
    text = sm.ask("How many? (Enter = cancel): ").strip()

    if not text.isdigit():
        return

    new, notes = int(text) or None, []

    if new == old:
        print("That is what it has already.")
        return

    for root, where in zip(sm.get_roots(settings, platform), ("on the NAS", "on this device")):
        folder = sm.game_dir(root, game["Name"]) / "Versions" if root and sm.reachable(root) else None

        if folder and folder.is_dir():
            there = [p for p in folder.iterdir() if p.is_dir() and not p.name.endswith(".partial") and not sm.is_pinned(p)]
            more = len(there) - int(new or standard)

            if more > 0:
                notes.append(f"{len(there)} versions are kept {where} now: the next backup DELETES the {more} oldest there (pinned ones stay).")

    write(sm, game, "Versions to keep (VersionCount)", old or f"the setting ({standard})", new or f"the setting ({standard})", notes, set_key("VersionCount", new))


def edit_programs(sm, game, config, platform):
    old = sm.process_names(game)
    print("\n   The program names of the game, with commas (e.g. game.exe); - = none.")
    text = sm.ask("Which programs? (Enter = cancel): ")

    if not text.strip():
        return

    new = [Path(word.replace("\\", "/")).name for word in words(text)]

    if new == old:
        print("That is what it has already.")
        return

    plain = lambda n: n.lower()[:-4] if n.lower().endswith(".exe") else n.lower()
    others = [g["Name"] for g in config.get("Games", []) if g["Name"] != game["Name"] and {plain(n) for n in sm.process_names(g)} & {plain(n) for n in new}]
    notes = ["The watcher and launch know by it when the game is closed."] if new else ["Without it the watcher cannot see this game; the launch option still works."]

    if others:
        notes.append("Another game has this name too: " + ", ".join(others[:4]) + ". When it closes, each of them is looked at.")

    def change(entry):
        for key in [k for k in entry if k.lower().startswith("process")]:       # Process, ProcessDX12 ...: one list from now on
            del entry[key]

        if new:
            entry["Process"] = new[0] if len(new) == 1 else new

    write(sm, game, "Program names (Process)", old, new, notes, change)


def run(sm, config, platform, args):
    game = getattr(args, "entry", None) or sm.choose_game(config["Games"], args.game)

    if game is None:
        return 1

    settings, key = config.get("Settings", {}), folder_key(platform)

    if game.get("Virtual") or entry_of(sm.read_games_json()[0], game["Name"]) is None:
        print("\n" + textwrap.fill(f"{game['Name']} has no entry of its own in Games.json: an emulator's entry makes it from its save folder, and the settings of that "
                                   "entry count for all its games. Change that entry instead (it has the emulator's name, often with zEmu_ in front).", 84))
        return 1

    while True:
        places = [p for p in game.get("Locations") or [] if isinstance(p, dict)]
        folder = f"{len(places)} places" if places else shown(game.get(key))
        print(f"\n   EDIT: {game['Name']}   ({sm.get_device_name(settings, platform)})\n")
        print(f" 1  Save folder on this device: {folder}")
        print(f" 2  Only these files: {shown(game.get('Include')) if game.get('Include') else 'every file'}")
        print(f" 3  Left out: {shown(game.get('Exclude'))}")
        print(f" 4  When both devices changed it: {game.get('ConflictPolicy') or 'the setting'}")
        print(f" 5  Versions to keep: {game.get('VersionCount') or 'the setting'}")
        print(f" 6  Program names: {shown(sm.process_names(game))}")
        pick = sm.ask("\nChange which one? (number, Enter = back): ").strip()

        if pick == "1":
            edit_folder(sm, game, config, platform)
        elif pick in ("2", "3"):
            edit_files(sm, game, config, platform, "Include" if pick == "2" else "Exclude")
        elif pick == "4":
            edit_policy(sm, game, config, platform)
        elif pick == "5":
            edit_versions(sm, game, config, platform)
        elif pick == "6":
            edit_programs(sm, game, config, platform)
        else:
            return 0
