"""
Switch: one save per game for every emulator           python savemanager.py switchunify [--yes]
                                                        (menu: T More tools > Switch: one save for all emulators)

Part 1 - converting old whole-folder entries
    Entries such as  "zEmu_Switch - Eden"  back up a whole emulator save folder. Two of them can hold the
    same game, restoring one can overwrite another game's progress, and the Deck and the PC never share
    a game's save. This turns them into SWITCH SOURCES:
        Source            ->  SwitchSource             (yuzu / Eden / Suyu / Citron profile folder)
        Source            ->  SwitchRyujinxSource      (Ryujinx's bis/user/save folder)
        SourceSteamDeck   ->  SwitchSourceSteamDeck ... (same for every device)
    and adds  "SwitchEmulator": "Eden".  The program then makes ONE game per Switch title
    ("Switch - Metroid Dread"), shared by all emulators and all devices.
    A copy of Games.json is kept in Backups/Games.json first. Your old whole-folder backups on the NAS
    are not touched; they stay in their folders (e.g. "zEmu_Switch - Eden") as a frozen safety copy.

Part 2 - bringing every emulator's copy in step
    For each Switch game it lists which emulators hold an older copy than the newest one, and (after you
    say yes) copies the newest over them. Each replaced copy is saved first in that game's Versions as
    '<date>__<device>__Unify-<emulator>'. From then on this happens by itself after every backup, restore
    and before every launch (setting SwitchUnify, default on).

Run it on every device (each device's Games.json is converted for its own paths).
"""

import re
from pathlib import Path

YUZU_PROFILE = re.compile(r"[\\/]nand[\\/]user[\\/]save[\\/][0-9A-Fa-f]{16}[\\/][0-9A-Fa-f]{32}[\\/]?$")
RYUJINX_SAVES = re.compile(r"[\\/]bis[\\/]user[\\/]save[\\/]?$")


def path_kind(text):
    """'yuzu' for a yuzu-family profile folder, 'ryujinx' for Ryujinx's save folder, else None."""
    text = str(text or "").strip()

    if YUZU_PROFILE.search(text):
        return "yuzu"

    if RYUJINX_SAVES.search(text):
        return "ryujinx"

    return None


def is_switch_source(game):
    return any(key.startswith("SwitchSource") or key.startswith("SwitchRyujinxSource") for key in game)


def emulator_label(game, kind):
    name = str(game.get("Name", ""))
    tail = name.rsplit(" - ", 1)[-1].strip() if " - " in name else ""

    if tail:
        return tail

    return "Ryujinx" if kind == "ryujinx" else "Switch"


def old_entries(data):
    """
    Whole-folder entries that are really a Switch emulator's save folder:
    [(entry, {source key: kind})]. An entry needs at least one Source* path that looks like a
    yuzu-type profile folder or Ryujinx's save folder.
    """
    found = []

    for game in data.get("Games", []):
        if is_switch_source(game) or game.get("Locations"):
            continue

        kinds = {key: path_kind(value) for key, value in game.items()
                 if key.startswith("Source") and isinstance(value, str) and value.strip()}

        if any(kinds.values()):
            found.append((game, {key: kind for key, kind in kinds.items() if kind}))

    return found


def convert_entry(game, kinds):
    """Renames the Source keys of one whole-folder entry into Switch source keys (in place)."""
    first_kind = next(iter(kinds.values()))
    game["SwitchEmulator"] = emulator_label(game, first_kind)

    for key, kind in kinds.items():
        new_key = ("SwitchRyujinx" if kind == "ryujinx" else "Switch") + key     # SourceSteamDeck -> SwitchSourceSteamDeck
        game[new_key] = game.pop(key)

    # Source keys that do NOT look like Switch folders (rare) are left alone, but an entry that is now a
    # Switch source is never backed up as a game itself, so say so.
    leftovers = [key for key in game if key.startswith("Source")]
    return leftovers


def describe_device(sm, config, platform):
    """The Switch games on this device: [(game, [other emulators' copies])]."""
    rows = []

    for game in config["Games"]:
        if not game.get("SwitchTitleID"):
            continue

        rows.append((game, game.get("SwitchCopies") or []))

    return rows


def copies_out_of_step(sm, game, platform):
    """[(emulator, path, reason)] for every copy that differs from the newest save."""
    suffix = "" if platform == "Windows" else platform
    source_files = sm.list_files(Path(game.get("Source" + suffix, "")), [], [])
    result = []

    if not source_files:
        return result

    for copy in game.get("SwitchCopies") or []:
        target_files = sm.list_files(Path(copy["path"]), [], [])

        if not target_files:
            result.append((copy.get("emulator", "?"), copy["path"], "has no save yet"))
        elif set(target_files) != set(source_files) or not all(
                sm.quick_same(source_files[r], target_files[r]) for r in source_files):
            result.append((copy.get("emulator", "?"), copy["path"], "older / different"))

    return result


def run(sm, config, platform, args):
    yes = bool(getattr(args, "yes", False))
    settings = config.get("Settings", {})
    device_name = sm.get_device_name(settings, platform)

    print()
    print("=" * 62)
    print(" Switch: one save per game for every emulator")
    print("=" * 62)

    # ---------------------------------------------------------------- part 1: convert
    raw = sm.load_config()
    found = old_entries(raw)

    if found:
        print("\nThese whole-folder entries hold a Switch emulator's saves:\n")

        for game, kinds in found:
            print(f"  {game['Name']}")

            for key, kind in kinds.items():
                where = key[len("Source"):] or "Windows"
                print(f"      {where:<10} {'Ryujinx save folder' if kind == 'ryujinx' else 'yuzu-type profile'}:  {game[key]}")

        paths = {}

        for game, kinds in found:
            for key in kinds:
                paths.setdefault((key, sm.same_path_key(game[key])), []).append(game["Name"])

        shared = [names for names in paths.values() if len(names) > 1]

        for names in shared:
            print(f"\n  Note: {' and '.join(names)} use the same folder - it becomes one copy, not two.")

        print("\nThey will become Switch sources: ONE game per Switch title for all of them")
        print("(e.g. 'Switch - Metroid Dread'), shared between emulators and devices.")
        print("  - Your old whole-folder backups on the NAS stay as they are (a frozen safety copy).")
        print("  - Ryujinx folders not linked to a title yet are still backed up, as")
        print(f"    'Switch - Ryujinx other saves ({device_name})'. Link them with:  python savemanager.py switch")
        print("  - Steam shortcuts that name an old entry keep working when the rom's file name")
        print("    holds the title ID; otherwise run Steam setup (O) again afterwards.")
        print("  - Run this on the other device too (it converts that device's paths).")

        if not yes and sm.ask("\nConvert them now? A copy of Games.json is kept first. [y/N]: ").strip().lower() != "y":
            print("Nothing changed.")
            return 1

        notes = []

        def change(data):
            names = {game["Name"] for game, _ in found}

            for game in data["Games"]:
                if game.get("Name") in names:
                    kinds = {key: path_kind(value) for key, value in game.items()
                             if key.startswith("Source") and isinstance(value, str) and path_kind(value)}

                    if kinds:
                        leftovers = convert_entry(game, kinds)

                        if leftovers:
                            notes.append(f"{game['Name']}: {', '.join(leftovers)} did not look like a Switch "
                                         "folder and was left as it is (not used any more).")

        backup = sm.edit_games_json(change)

        if backup is None:
            print("Nothing changed.")
            return 1

        print(f"\nGames.json converted (the old one is kept as {backup.name}).")

        for note in notes:
            print("  " + note)

        config = sm.expand_games(sm.load_config(), platform)        # read it again with the new layout
    else:
        bases = [g for g in raw.get("Games", []) if is_switch_source(g)]

        if not bases:
            print("\nNo Switch emulator folders in Games.json yet (no whole-folder entries and no SwitchSource).")
            print("Add your emulators first (menu N), or add for example:")
            print('  { "Name": "zEmu_Switch - Eden", "SwitchEmulator": "Eden", "Platform": "Emulators",')
            print('    "SwitchSource": "C:\\\\Users\\\\<you>\\\\AppData\\\\Roaming\\\\eden\\\\nand\\\\user\\\\save\\\\0000000000000000\\\\<profile>",')
            print('    "Process": "eden" }')
            return 0

        print(f"\nAlready set up: {len(bases)} Switch source(s) - "
              + ", ".join(sorted({str(b.get('SwitchEmulator') or b.get('Name')) for b in bases})))

    # ---------------------------------------------------------------- part 2: copies in step
    rows = describe_device(sm, config, platform)

    if not rows:
        print("\nNo Switch saves found on this device yet.")
        return 0

    print(f"\nSwitch games on this device ({device_name}): {len(rows)}\n")
    todo = []

    for game, copies in sorted(rows, key=lambda r: r[0]["Name"].lower()):
        emulators = ", ".join(game.get("SwitchEmulators") or [])
        stale = copies_out_of_step(sm, game, platform)
        mark = f"{len(stale)} cop{'y' if len(stale) == 1 else 'ies'} to update" if stale else "in step"
        print(f"  {game['Name'][:44]:<44}  [{emulators}]  {mark}")

        for emulator, path, reason in stale:
            print(f"        {emulator}: {reason}")

        if stale:
            todo.append(game)

    others = [g for g in config["Games"] if g.get("SwitchOtherSaves")]

    for game in others:
        print(f"\n  {game['Name']}: Ryujinx saves not linked to a title yet (backed up as one folder).")

    if not todo:
        print("\nEvery emulator already has the newest save of every game.")
        return 0

    if not settings.get("SwitchUnify", True):
        print("\nSwitchUnify is false in Settings, so copies are not updated automatically.")

    print(f"\n{len(todo)} game(s) have an emulator with an older copy. The newest save is copied over them;")
    print("each copy that is replaced is kept first in that game's Versions ('...__Unify-<emulator>').")
    print("Tip: if you are unsure about Ryujinx, try it with one game first (Restore can undo it).")

    if not yes and sm.ask("\nUpdate those copies now? [y/N]: ").strip().lower() != "y":
        print("Copies left as they are.")
        return 0

    backup_root, _ = sm.choose_backup_root(settings, platform)
    updated = 0

    for game in todo:
        updated += sm.keep_copies_in_step(game, dict(settings, SwitchUnify=True), platform, device_name, backup_root)

    print(f"\nUpdated {updated} emulator cop{'y' if updated == 1 else 'ies'}. Safety copies are in each game's Versions.")
    return 0
