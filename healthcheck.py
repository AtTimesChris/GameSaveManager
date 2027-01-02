#!/usr/bin/env python3
"""
healthcheck.py - Health check, dashboard and verify for Game Save Manager (v14)
==============================================================================
Started from the manager's menu (K = Health check, D = Dashboard) or:
    python savemanager.py health | dashboard | verify
It only LOOKS (the one write is a tiny test file that is deleted at once).
"""

import bisect
import importlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import types
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

GB = 1024 ** 3
COUNTS = {"ok": 0, "warn": 0, "fail": 0}


COLOURS = {"ok": "32", "warn": "33", "fail": "31"}          # 15.2.0 (TODO 205): green, yellow, red


def colour_on():
    """Only on a real screen (never in a file, a log, a pipe or gaming mode's copy), and not with NO_COLOR set."""
    try:
        if os.environ.get("NO_COLOR") or not sys.stdout.isatty():
            return False
    except (AttributeError, ValueError):
        return False

    if sys.platform.startswith("win") and not COLOURS.get("ready"):
        os.system("")                                       # lets Windows' console understand the colour codes
        COLOURS["ready"] = "1"

    return True


def say(level, text, detail=""):
    tag = {"ok": "[ OK ]", "warn": "[WARN]", "fail": "[FAIL]", "info": "[info]"}[level]

    if level in COLOURS and colour_on():
        tag = f"\033[{COLOURS[level]}m{tag}\033[0m"

    if level in COUNTS:
        COUNTS[level] += 1

    print(f"  {tag}  {text}")

    if detail:
        print(f"          {detail}")


def human(num):
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if num < 1024 or unit == "TB":
            return f"{num:.0f} {unit}" if unit == "B" else f"{num:.1f} {unit}"

        num /= 1024


def title(text):
    print()
    print(text)
    print("-" * len(text))


def some(names, most=6):
    """15.9.0: the first few names, and "..." when there are more."""
    return ", ".join(names[:most]) + (" ..." if len(names) > most else "")


def read_meta(sm, folder):
    return sm.read_meta(folder)


class _NoProgress:
    """Silent stand-in when an older savemanager.py (without Progress) loads this file."""

    def __init__(self, *args, **kwargs):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def step(self, detail=""):
        pass

    def set(self, count=None, detail=None, total=None):
        pass


def progress(sm, label, total=None):
    """The manager's progress line (it only shows when a step is slow)."""
    return getattr(sm, "Progress", _NoProgress)(label, total=total)


# ----------------------------------------------------------------------
# HEALTH CHECK
# ----------------------------------------------------------------------
def check_games(sm, config, platform):
    title("Games.json")
    settings = config.get("Settings", {})

    try:
        raw, had_notes = sm.read_games_json()
    except Exception as error:
        say("fail", "Games.json cannot be read", str(error))
        return

    games = raw.get("Games", [])
    say("ok", f"Games.json is valid ({len(games)} entries)")

    if had_notes:
        say("info", "It has # note lines (fine for this program, but other tools may complain)")

    names = [str(g.get("Name", "")) for g in games]

    if any(not n for n in names):
        say("fail", "Some entries have no Name")

    duplicates = sorted({n for n in names if n and names.count(n) > 1})

    if duplicates:
        say("warn", f"{len(duplicates)} name(s) used more than once", ", ".join(duplicates[:5]))
    else:
        say("ok", "No duplicate game names")

    typos = [g["Name"] for g in games if "Catagory" in g]

    if typos:
        say("warn", f"{len(typos)} entries use the misspelled key 'Catagory' (it still works)", ", ".join(typos[:4]))

    # a program name that belongs to a different emulator entry
    mixed = []

    for game in games:
        for process in sm.process_names(game):
            own = set(re.findall(r"[a-z0-9]{4,}", str(game.get("Name", "")).lower()))

            for other in games:
                if other is game:
                    continue

                tokens = set(re.findall(r"[a-z0-9]{4,}", str(other.get("Name", "")).lower())) - own

                if any(t in process.lower() for t in tokens if t not in ("emu", "recomp", "save", "states", "full")):
                    mixed.append(f"{game['Name']}: '{process}'")
                    break

    if mixed:
        say("warn", "A Process name looks like it belongs to another entry", "; ".join(sorted(set(mixed))[:3]))

    here = [g for g in config["Games"] if sm.resolve_source(g, settings, platform)]
    say("info", f"{len(here)} games have a save path on this device, {len(config['Games']) - len(here)} do not")

    placeholders = []
    missing_folder = []
    seen = {}

    for game in here:
        needed = sm.unresolved_variables(game, settings, platform)

        if needed:
            placeholders.append(f"{game['Name']} ({', '.join(needed)})")

        save_set = sm.get_save_set(game, settings, platform)

        if save_set and not save_set.exists() and not game.get("Virtual"):
            missing_folder.append(game["Name"])

        if save_set and not game.get("Virtual"):
            seen.setdefault(save_set.describe().lower(), []).append(game["Name"])

    if placeholders:
        say("warn", f"{len(placeholders)} game(s) still need one of your IDs (menu M)", "; ".join(placeholders[:4]))
    else:
        say("ok", "No unresolved {placeholders}")

    if missing_folder:
        say("info", f"{len(missing_folder)} save folder(s) do not exist on this device yet (normal for games not played here; one was moved? More tools: Find moved games)",
            ", ".join(missing_folder[:6]) + (" ..." if len(missing_folder) > 6 else ""))

    shared = [names for names in seen.values() if len(names) > 1]

    if shared:
        say("warn", "Two entries point at the same folder (backed up twice)", " + ".join(shared[0]))


def check_settings(sm, config, platform):
    title("Settings")
    settings = config.get("Settings", {})
    primary, fallback = sm.get_roots(settings, platform)
    say("ok" if primary else "warn", f"NAS backup folder: {primary or 'not set for ' + platform}")
    say("ok" if fallback else "warn", f"Local backup folder: {fallback or 'not set for ' + platform}")
    say("info", f"This device is called '{sm.get_device_name(settings, platform)}'")

    for key in ("VersionCount", "BackupIntervalMinutes", "NasPushSeconds"):
        value = settings.get(key)

        if value is not None and (not isinstance(value, (int, float)) or value < 0):
            say("warn", f"{key} should be a number of 0 or more (it is {value!r})")


def check_network(sm, config, platform):
    title("Tailscale and the NAS")
    settings = config.get("Settings", {})
    exe = shutil.which("tailscale")

    if not exe and platform != "Windows":
        for candidate in ("/opt/tailscale/tailscale", "/usr/bin/tailscale"):
            if Path(candidate).exists():
                exe = candidate

    if exe:
        try:
            result = subprocess.run([exe, "status"], capture_output=True, text=True, timeout=8, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            say("ok" if result.returncode == 0 else "warn", "Tailscale is running" if result.returncode == 0
                else "Tailscale is installed but not connected", (result.stderr or result.stdout).strip().splitlines()[0][:100]
                if result.returncode != 0 and (result.stderr or result.stdout).strip() else "")
        except (OSError, subprocess.TimeoutExpired):
            say("warn", "Tailscale did not answer")
    else:
        say("info", "Tailscale is not installed here (fine if you only use the NAS at home)")

    primary, fallback = sm.get_roots(settings, platform)

    if not primary:
        return

    if not sm.reachable(primary):
        say("fail", f"The NAS folder is not reachable: {primary}", "Is the NAS mounted / connected? (Deck: NasMount.sh)")
    else:
        say("ok", "The NAS folder is reachable")
        probe = sm.probe_nas(primary)

        if probe is None:
            say("warn", "The NAS did not finish a small write test (very slow or read-only)")
        else:
            delay, kbps = probe
            say("ok" if kbps > 300 else "warn", f"NAS speed about {kbps:.0f} KB/s", "" if kbps > 300 else "Slow: uploads will be left for later")

        test = Path(primary) / f".health-{os.getpid()}.tmp"

        try:
            test.write_text("x", encoding="utf-8")
            skew = abs(time.time() - test.stat().st_mtime)
            test.unlink()
            say("ok", "You can write to the NAS folder")
            say("ok" if skew < 120 else "warn", f"Clock difference with the NAS: about {skew:.0f} seconds",
                "" if skew < 120 else "Time zones do not matter, but a wrong clock can mix up which save is newer. Turn on automatic time.")
        except OSError as error:
            say("fail", "Cannot write to the NAS folder", str(error)[:100])

        try:
            free = shutil.disk_usage(primary).free
            say("ok" if free > 5 * GB else "warn", f"NAS free space: {human(free)}")
        except OSError:
            pass

    if fallback:
        try:
            if sm.reachable(fallback):
                test = Path(fallback) / f".health-{os.getpid()}.tmp"
                test.write_text("x", encoding="utf-8")
                test.unlink()
                free = shutil.disk_usage(fallback).free
                say("ok" if free > 2 * GB else "warn", f"Local backup folder is writable, free space {human(free)}")
            else:
                say("warn", f"The local backup folder does not exist: {fallback}")
        except OSError as error:
            say("fail", "Cannot write to the local backup folder", str(error)[:100])

    if platform == "SteamDeck" and primary:
        try:
            fstab = Path("/etc/fstab").read_text(encoding="utf-8")
            ours = "game-save-manager" in fstab
        except OSError:
            ours = False

        say("ok" if ours else "info", "The NAS mounts automatically at boot" if ours
            else "The NAS does not mount by itself after a restart (optional: run NasAutoMount.sh)")


def part_of(sm, name):
    """15.9.0: another program file of this folder (sendwaiting, steamsetup ...)."""
    if str(sm.SCRIPT_DIR) not in sys.path:
        sys.path.insert(0, str(sm.SCRIPT_DIR))

    return importlib.import_module(name)


def look_into(sm, root, label, records=True):
    """
    15.9.0: {folder name: (meta.json, has it a Current folder?, time of an upload marker or None)} for every game folder in a backup
    folder, in the folder's own order; None when the backup folder itself cannot be read.
    ONE listing per folder answers "is it a folder", "is there a Current" and "is there a marker", 8 folders at a time: on a NAS nearly all
    of the wait is the NAS answering, and the first and the last question used to be asked folder after folder. has Current = None: this
    folder could not be read, so nothing is known about it. records=False: meta.json is not read (then {}).
    During one health check a backup folder is looked into once (LOOKED).
    """
    if not records and str(root) in (LOOKED or {}):
        return LOOKED[str(root)]

    try:                                                    # 14.8.0: grouped backup folders are looked into
        folders = list(sm.game_folders(root)) if hasattr(sm, "game_folders") else sorted(Path(root).iterdir())
    except OSError:
        return None

    def one(folder):
        try:
            with os.scandir(folder) as entries:
                inside = {entry.name: entry for entry in entries}
        except OSError:                                     # a loose file is no backup; a folder that was listed a moment ago is unknown, not gone
            return None if os.path.isfile(folder) else ({}, None, None)

        try:
            marker = inside[sm.PUSH_MARKER].stat().st_mtime if sm.PUSH_MARKER in inside else None
        except OSError:                                     # the upload has just finished
            marker = None

        return sm.read_meta(folder) if records else {}, "Current" in inside, marker

    found = {}

    with progress(sm, label, total=len(folders)) as bar:
        with ThreadPoolExecutor(max_workers=8) as pool:
            for folder, facts in zip(folders, pool.map(one, folders)):
                bar.step(folder.name)

                if facts and not (folder.name in found and found[folder.name][1]):       # a half-moved game: the place that holds it
                    found[folder.name] = facts

    if LOOKED is not None:
        LOOKED[str(root)] = found

    return found


LOOKED = None                                               # a dict while a health check runs


def not_read(seen):
    """15.9.0: the backup folders in a look_into() that did not open. The folders a NAS or Windows keeps for itself do not count."""
    return [name for name, facts in seen.items() if facts[1] is None and name[:1] not in "_.#@$"
            and name.lower() not in ("system volume information", "lost+found")]


def read_records(sm, root, label):
    """14.7.6: {folder name: (meta.json, True if it has a Current folder)} for every game folder in a backup folder (the dashboard)."""
    return {name: facts[:2] for name, facts in (look_into(sm, root, label) or {}).items()}


def with_records(sm, read):
    """
    15.9.0: the program, but its read_meta answers from records that were read a moment ago; read = [(backup folder, {name: (meta.json, ..)})].
    For the dashboard, which reads every record once: the rule for "waiting" stays in the program, and local_backup_waiting is that same
    code, run with this read_meta. Nothing of the real program changes; a record that was not read yet is read as always.
    """
    read = sorted(((Path(root), records) for root, records in read), key=lambda each: -len(str(each[0])))

    def read_meta(folder):
        folder = Path(folder)
        records = next((records for root, records in read if root in folder.parents), {})
        return records[folder.name][0] if folder.name in records else sm.read_meta(folder)

    names = dict(vars(sm), read_meta=read_meta)
    names["local_backup_waiting"] = types.FunctionType(sm.local_backup_waiting.__code__, names, argdefs=sm.local_backup_waiting.__defaults__)
    return types.SimpleNamespace(**names)


def pending_uploads(sm, config, platform, records=None):
    """
    The games whose newest backup is only on this device; None = it could not be checked.
    15.9.0: sendwaiting.py decides, as for the PC watcher and the Deck's timer. Here every difference counted, so a local backup that was
    only OLDER than the NAS copy (the last backup went straight to the NAS) was called "not on the NAS yet" while nothing waited.
    Added to that rule, because Sync sends them as well: a backup the NAS does not hold at all, and a save you chose with "keep mine".
    """
    settings = config.get("Settings", {})
    primary, fallback = sm.get_roots(settings, platform)

    if not (primary and fallback and sm.reachable(primary) and sm.reachable(fallback)):
        return None

    sending = part_of(sm, "sendwaiting")
    device = sm.get_device_name(settings, platform)
    seen = (records or {}).get("NAS") or look_into(sm, primary, "Comparing local backups with the NAS", records=False)

    if seen is None:
        return None

    if records:                                             # the dashboard has read them all: not one of them again
        sm = with_records(sm, [(root, records[where]) for where, root in (("NAS", primary), ("Local", fallback)) if where in records])

    there = {name.lower(): facts[1] for name, facts in seen.items()}
    on_nas = lambda folder: there.get(folder.name.lower(), False)                       # True, False, or None = unknown
    found = {sm.read_meta(folder).get("game") or folder.name for folder in sm.game_folders(fallback)
             if on_nas(folder) is False and (folder / "Current").is_dir()}
    differ = [{name: each} for name, each in sending.not_synced(sm, settings, platform, device).items() if on_nas(each[0])]

    for name in set(sm.load_conflicts(device)) - set(sm.waiting_conflicts(device)):    # you chose this device's save: Sync sends it
        folder = sm.game_dir(fallback, name)
        mine = sm.read_meta(folder).get("digest") if on_nas(folder) and (folder / "Current").is_dir() else None

        if mine and mine != sm.read_meta(sm.game_dir(primary, name)).get("digest"):
            found.add(name)

    with ThreadPoolExecutor(max_workers=8) as pool:         # only the records of these few are needed from the NAS
        for part in pool.map(lambda one: sending.waiting(sm, settings, platform, device, primary, one), differ):
            found.update(part)

    if (found or None in there.values()) and not sm.reachable(primary):       # it went away while looking: nothing is known for sure
        return None

    return sorted(found, key=str.lower)


def gone_back(sm, config, platform, seen):
    """
    15.9.0: the saves this device had in step with the NAS while the NAS holds an OLDER one now (its folder was put back by hand or from a
    snapshot). Nothing waits then, yet the newest save is only here, and Sync all would fetch the old one. Older by both dates, the backup's
    and the save's own: a save the other device made without the NAS has an old backup date as well.
    """
    settings = config.get("Settings", {})
    primary, fallback = sm.get_roots(settings, platform)
    device = sm.get_device_name(settings, platform)
    synced, asks = sm.read_state(device), sm.load_conflicts(device)
    there = {name.lower() for name, facts in seen.items() if facts[1]}
    saved = lambda record: sm.backup_time({"last_backup": record.get("newest_save_time")}) or 0

    def one(folder):
        mine = sm.read_meta(folder) if folder.name.lower() in there and (folder / "Current").is_dir() else {}
        name = mine.get("game") or folder.name

        if not mine.get("digest") or mine["digest"] != synced.get(name) or name in asks:
            return None

        shared = sm.game_dir(primary, folder.name)
        return name if sm.local_backup_waiting(folder, shared) and 0 < saved(sm.read_meta(shared)) < saved(mine) else None

    with ThreadPoolExecutor(max_workers=8) as pool:
        return sorted(filter(None, pool.map(one, sm.game_folders(fallback))), key=str.lower)


def check_pending(sm, config, platform):
    title("Uploads and markers")
    settings = config.get("Settings", {})
    pending = pending_uploads(sm, config, platform)
    primary, _ = sm.get_roots(settings, platform)
    seen = (look_into(sm, primary, "Looking for upload markers", records=False) or {}) if primary and sm.reachable(primary) else {}
    unread = not_read(seen)
    older = [] if pending is None else gone_back(sm, config, platform, seen)

    if pending is None:
        say("info", "Pending uploads could not be checked (the NAS or the local folder is not reachable)")
    elif pending:
        say("warn", f"{len(pending)} game(s) saved locally are not on the NAS yet", ", ".join(pending[:6]) + " (menu Y or the next launch sends them)")
    elif not unread and not older:                          # 15.9.0: only when every folder answered
        say("ok", "Everything saved locally is on the NAS")

    checked = read_checked(sm, sm.get_device_name(settings, platform))      # 15.9.10

    if checked:
        bad, month = [n for n, entry in checked.items() if entry.get("bad")], f"{datetime.fromtimestamp(time.time() - 30 * 86400):%Y-%m-%d}"
        say("warn" if bad else "ok", f"{sum(1 for entry in checked.values() if str(entry.get('when')) >= month)} backup(s) on the NAS were read and compared in the last "
            f"30 days, {len(bad) or 'none'} not right", "; ".join(f"{n}: {checked[n]['bad']}" for n in bad[:4]) + (". Sync all or a backup puts it right on the device that still has that save; else restore an older version" if bad else ""))

    line = proof_line(sm, sm.get_device_name(settings, platform), settings)      # 16.0

    if line:
        say("warn" if "NOT right" in line else "ok", line)

    if older:
        say("warn", f"{len(older)} save(s) on the NAS are older than what this device had sent before", some(older) + ". Was the NAS put back to an "
            "older state? Sync all and the next launch fetch that older save; the one here is then kept as a Pre-restore copy (Restore, game menu 3).")

    choice = sorted(sm.waiting_conflicts(sm.get_device_name(settings, platform)), key=str.lower)

    if choice:                                              # 15.9.0: these were counted as "not on the NAS yet", but Sync does not send them
        less = [name for name in choice if sm.shrunk(sm.get_device_name(settings, platform), name)]      # 16.0
        both = [name for name in choice if name not in less]

        if both:
            say("info", f"{len(both)} save(s) changed in two places and wait for your choice (NEEDS YOU, main menu X)", some(both))

        if less:
            say("info", f"{len(less)} save(s) hold much less than before: not sent, they wait for your choice (NEEDS YOU, main menu X)", some(less))

    markers = {name: marker for name, (_, _, marker) in seen.items() if marker is not None}
    now = sm.clock_there(primary) if markers else 0         # 16.9: the clock of the NAS, asked once for all of them
    stuck = [name for name, marker in markers.items() if now - marker > 7200]

    if stuck:
        say("warn", f"{len(stuck)} upload(s) look stuck (marker older than 2 hours)", ", ".join(stuck[:4]))

    if unread:
        say("warn", f"{len(unread)} backup folder(s) on the NAS could not be read, so nothing is known about them", some(unread))


def check_switch(sm, config, platform):
    title("Switch and categories")

    try:
        import switchunify
        raw = sm.load_config()
    except (ImportError, OSError, ValueError):
        say("info", "switchunify.py is missing next to savemanager.py")
        return

    old = switchunify.old_entries(raw)

    if old:
        say("warn", f"{len(old)} whole-folder Switch emulator entr{'y' if len(old) == 1 else 'ies'}: "
                    + ", ".join(g["Name"] for g, _ in old),
            "each holds every game; restoring one can overwrite another game's progress")
        say("info", "Fix: T More tools > Switch: one save for all emulators (or: python savemanager.py switchunify)")

    for found in switchunify.other_profiles(sm, raw, platform):      # 15.9.11
        say("warn", switchunify.other_profile_text(sm, found), "Change SwitchSource of that entry in Games.json to this folder (or choose the old profile in the emulator); "
            "the saves of both stay where they are")

    stale = 0

    for game in config["Games"]:
        if game.get("SwitchCopies"):
            try:
                import switchunify as su
                stale += 1 if su.copies_out_of_step(sm, game, platform) else 0
            except OSError:
                pass

    switch_games = [g for g in config["Games"] if g.get("SwitchTitleID")]

    if switch_games:
        if stale:
            say("info", f"{stale} Switch game(s) have an emulator with an older copy (updated at the next backup or launch)")
        else:
            say("ok", f"{len(switch_games)} Switch game(s); every emulator has the newest save")

    misspelt = [g["Name"] for g in raw.get("Games", []) if "Catagory" in g]

    if misspelt:
        say("info", f"{len(misspelt)} game(s) use the spelling 'Catagory'", "T More tools > Auto-assign categories fixes it")

    state = sm.load_menu_state(sm.get_device_name(config.get("Settings", {}), platform))
    plain = [g["Name"] for g in config["Games"]
             if [c.lower() for c in sm.game_categories(g, state)] == [str(g.get("Platform", "")).strip().lower()]]

    if plain:
        say("info", f"{len(plain)} game(s) only show under their Platform (no genres)",
            "T More tools > Auto-assign categories")


def other_copies(sm, platform):
    """(how many shortcuts have the manager's launch line, [(name, the program it starts)] of those that start another copy of it)."""
    steamsetup, total, wrong = part_of(sm, "steamsetup"), 0, []
    here = os.path.normcase(os.path.normpath(str(Path(sm.__file__).resolve())))

    for path in steamsetup.shortcut_files(sm, platform):
        for name, script in steamsetup.managed_scripts(path):
            total += 1

            if os.path.normcase(os.path.normpath(script)) != here:
                wrong.append((name, script))

    return total, wrong


def check_steam(sm, config, platform):
    title("Steam shortcuts")

    try:
        import steamsetup
    except ImportError:
        say("info", "steamsetup.py is missing next to savemanager.py")
        return

    paths = steamsetup.shortcut_files(sm, platform)

    if not paths:
        say("info", "No non-Steam shortcuts file found (fine if you do not use Steam shortcuts on this device)")
        return

    account, mine = steamsetup.logged_in_account(paths), str(sm.load_my_ids().get("SteamUserID", ""))      # 15.2.0 (TODO 152)

    if account and mine and account != mine:
        say("warn", f"Steam is logged in with account {account}, but your save paths use account {mine} (MyIDs.json)",
            "Saves of Steam games are looked for in the other account's folder. Logged in with the wrong account? Log in with yours. "
            "A new account for good? Menu M (My IDs) finds the new number.")
    elif account and mine:
        say("ok", "Steam is logged in with the account your save paths use")

    total, wrong = other_copies(sm, platform)
    wrong = [f"{name} -> {script}" for name, script in wrong]

    if not total:
        say("info", "No shortcut has the manager's launch line yet (menu O sets it up)")
    elif wrong:
        say("warn", f"{len(wrong)} of {total} shortcut(s) start a DIFFERENT copy of the program", "; ".join(wrong[:3]) + (" ..." if len(wrong) > 3 else ""))
        say("info", "Fix: menu O, then 4 (relink). Do this whenever the program folder moves.")
    else:
        say("ok", f"All {total} shortcut(s) with the manager's launch line start this program")


# ---------------------------------------------------------------- 15.9.0 (TODO 32): saves that Steam Cloud keeps as well
# Steam's own numbers for the place of a file (the "root" of an entry in remotecache.vdf). A number that is not here is not guessed.
IN_PROFILE = {2: ("Documents",), 3: ("AppData/Local",), 4: ("AppData/Roaming",), 9: ("Saved Games",), 12: ("AppData/LocalLow",)}


def text_vdf(path):
    """One of Steam's text files as {key: text or {...}}; {} when it cannot be read. (steamsetup.parse_vdf reads the binary kind.)"""
    try:
        text = Path(path).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return {}

    levels, key = [{}], None

    for word, brace in re.findall(r'"((?:\\.|[^"\\])*)"|([{}])', text):
        if brace == "{":
            key = key or ""                                 # a damaged file: a part without a name
            levels.append(levels[-1].setdefault(key, {}) if isinstance(levels[-1].get(key, {}), dict) else {})
            key = None
        elif brace == "}":
            levels[1:] = levels[1:-1]
            key = None
        else:
            word = re.sub(r'\\(["\\])', r"\1", word)

            if key is None:
                key = word
            else:
                levels[-1][key], key = word, None

    return levels[0]


def vdf_part(data, *keys):
    """The part of a text_vdf() behind these keys, without caring about capitals; {} when it is not there."""
    for wanted in keys:
        data = next((value for key, value in data.items() if key.lower() == wanted.lower()), {}) if isinstance(data, dict) else {}

    return data


def steam_user_folder(sm, platform):
    """userdata/<account> of the Steam profile logged in last on this device, or None. Never another profile's."""
    steam = part_of(sm, "steamsetup")
    paths = [Path(p) for p in steam.shortcut_files(sm, platform)]
    account = steam.logged_in_account([str(p) for p in paths])

    if account:
        folders = [p.parents[2] / account for p in paths if (p.parents[3] / "config" / "loginusers.vdf").is_file()][:1]
    else:
        folders = sorted({Path(p).parents[1] for p in steam.current_profile_files([str(p) for p in paths])})

    return folders[0] if len(folders) == 1 and folders[0].is_dir() else None


def steam_installed(steam, wanted=None):
    """{app id: (steamapps folder, folder name of the game)} of the games Steam has installed on this device (wanted: only these ids)."""
    found, places = {}, {os.path.normcase(steam): steam}

    for name in ("steamapps/libraryfolders.vdf", "config/libraryfolders.vdf"):
        listed = vdf_part(text_vdf(steam / name), "libraryfolders")

        for key, value in listed.items() if isinstance(listed, dict) else ():
            where = vdf_part(value, "path") if isinstance(value, dict) else value if key.isdigit() else ""       # before 2021: only the path

            if where and isinstance(where, str):
                places.setdefault(os.path.normcase(Path(where)), Path(where))

    for place in places.values():
        try:
            manifests = [(m.stem.split("_", 1)[1], m) for m in (place / "steamapps").glob("appmanifest_*.acf")]
        except OSError:                                     # a drive that is not connected
            continue

        manifests = [(appid, m) for appid, m in manifests if appid not in found and (wanted is None or appid in wanted)]

        with ThreadPoolExecutor(max_workers=8) as pool:     # 15.9.1: one by one 174 of them took 11 seconds
            for (appid, _), data in zip(manifests, pool.map(text_vdf, [m for _, m in manifests])):
                folder = vdf_part(data, "AppState", "installdir")
                found.setdefault(appid, (place / "steamapps", folder if isinstance(folder, str) else ""))

    return found


def cloud_places(number, platform, appid, apps, installdir, remote):
    """The folder(s) a "root" number of remotecache.vdf stands for on this device; [] = not known, so nothing is said."""
    if number == 0:
        return [remote]

    if number == 1:
        return [apps / "common" / installdir] if installdir else []

    home = Path.home()

    if platform == "Windows":
        home, own = Path(os.environ.get("USERPROFILE") or home), {3: "LOCALAPPDATA", 4: "APPDATA", 10: "ProgramData"}

        if number in own and os.environ.get(own[number]):
            return [Path(os.environ[own[number]])]

        cloud = [Path(p) / "Documents" for p in (os.environ.get("OneDrive"), home / "OneDrive") if p] if number == 2 else []
        return [home / part for part in IN_PROFILE.get(number, ())] + cloud

    linux = {14: home, 15: os.environ.get("XDG_DATA_HOME") or home / ".local" / "share", 16: os.environ.get("XDG_CONFIG_HOME") or home / ".config"}

    if number in linux:
        return [Path(linux[number])]

    drive = apps / "compatdata" / appid / "pfx" / "drive_c"       # a Windows game on the Deck: its own little Windows
    return [drive / "ProgramData"] if number == 10 else [drive / "users" / "steamuser" / part for part in IN_PROFILE.get(number, ())]


def cloud_files(user, platform):
    """
    What Steam Cloud keeps on this device: ([(path to compare, path, [every place it could be])], [remote folders in use]).
    From remotecache.vdf, Steam's own list per game. Left out: games that are not installed (Steam does not sync them), games with the
    cloud switched off, files Steam has let go of.
    """
    folders = sorted(user.iterdir())
    installed, files, remotes, off = steam_installed(user.parents[1], {f.name for f in folders}), [], [], set()

    for name in ("7/remote/sharedconfig.vdf", "config/localconfig.vdf"):
        for data in text_vdf(user / name).values():
            ours = vdf_part(data, "Software", "Valve", "Steam")
            apps = vdf_part(ours, "apps")
            off |= {"all"} if vdf_part(ours, "cloudenabled") == "0" else set()
            off |= {appid for appid, value in apps.items() if vdf_part(value, "cloudenabled") == "0"} if isinstance(apps, dict) else set()

    folders = [f for f in folders if f.name in installed and f.name not in off] if "all" not in off else []

    with ThreadPoolExecutor(max_workers=8) as pool:
        caches = list(pool.map(lambda folder: text_vdf(folder / "remotecache.vdf"), folders))

    for folder, cache in zip(folders, caches):
        listed = next((part for part in cache.values() if isinstance(part, dict)), {})
        listed = {name: entry for name, entry in listed.items() if isinstance(entry, dict) and vdf_part(entry, "persiststate") in ({}, "", "0")}
        remote, places = folder / "remote", {}

        if listed:
            remotes.append(os.path.normcase(os.path.realpath(remote)))

        for name, entry in listed.items():
            number = str(vdf_part(entry, "root") or 0)

            if number not in places:
                known = cloud_places(int(number), platform, folder.name, *installed[folder.name], remote) if number.isdecimal() else []
                places[number] = list({os.path.normcase(os.path.realpath(p)): os.path.realpath(p) for p in known}.values())

            spots = [os.path.normpath(os.path.join(base, *re.split(r"[\\/]+", name.strip("\\/")))) for base in places[number]]
            files += [(os.path.normcase(spot), spot, spots) for spot in spots]

    return sorted(files, key=lambda each: each[0]), remotes


def steam_cloud_games(sm, config, platform):
    """
    15.9.0 (TODO 32): the names of the games whose save on this device Steam Cloud keeps too; None = Steam's files are not here.
    Only what is certain: a file that Steam lists is really there, in one place only, and this program backs it up.
    """
    settings = config.get("Settings", {})
    user = steam_user_folder(sm, platform)

    if not user:
        return None

    files, remotes = cloud_files(user, platform)
    keys, names = [each[0] for each in files], []

    def kept_by_both(game, path):
        place = os.path.normcase(os.path.realpath(path)).rstrip("\\/")
        include, exclude = game.get("Include", []), list(settings.get("GlobalExclude", [])) + list(game.get("Exclude", []))

        if any(place == remote or place.startswith(remote + os.sep) for remote in remotes):
            return bool(sm.list_files(path, include, exclude))                          # the folder Steam made for its cloud

        for key, spot, spots in files[bisect.bisect_left(keys, place):]:
            if not key.startswith(place):
                return False

            inside = spot[len(place) + 1:].replace("\\", "/")

            if (key == place or key[len(place)] == os.sep and sm.is_wanted(inside, include, exclude)) \
                    and [s for s in spots if os.path.isfile(s)] == [spot]:
                return True

        return False

    for game in config.get("Games", []) if files or remotes else ():
        save_set = sm.get_save_set(game, settings, platform)

        if save_set and any(kept_by_both(game, path) for _, path in save_set.locations):
            names.append(game["Name"])

    return names


def check_steam_cloud(sm, config, platform):
    names = steam_cloud_games(sm, config, platform)

    if names is None:
        return

    title("Steam Cloud")

    if not names:
        say("info", "No save was found that Steam Cloud keeps as well")
        return

    say("info", f"{len(names)} game(s) have a save that Steam Cloud keeps as well", some(names))
    say("info", "That is not an error, and nothing was changed: both programs keep a copy",
        "If Steam asks which save to use, take the newest. To leave a save to this program only: in Steam, right-click the game, "
        "Properties, General, and switch Steam Cloud off there.")


# ---------------------------------------------------------------- 15.9.0 (TODO 180, 183): two devices, two kinds of memory card
REGION = r"USA|EUR|JAP|JPN"


def last_kinds(rows):
    """
    {device: (kind, when)}: the kind each device used last. rows = [(kind, who wrote Current, when the game saved it, when it was backed up,
    [(who, when) of the kept versions])]. The backup's time says little: one "Back up all" sends today's card and one of years ago together.
    A kept version is dated by when it was REPLACED, not made: it can only take the certainty away. Not certain = not in the answer.
    """
    sure, maybe = {}, {}

    for kind, device, saved, sent, versions in rows:
        for who, at, box in [(device, saved, sure), (device, saved or sent, maybe)] + [(who, at, maybe) for who, at in versions]:
            if who and at:
                box[(who, kind)] = max(at, box.get((who, kind), 0))

    return {who: (kind, at) for (who, kind), at in sure.items()
            if all(at > other for (name, thing), other in maybe.items() if name == who and thing != kind)}


def region_in(text, form):
    found = re.search(form, str(text or ""), re.I)
    return found.group(1).upper() if found else ""


def card_entries(sm, games):
    """From Games.json: ([entries with another region on the other device], [how PS1 card names start], {how GameCube save names start: region})."""
    in_path = rf"[\\/]GC[\\/]({REGION})(?=[\\/]|$)"       # Dolphin's own folders: .../GC/USA/Card A
    crossed, cards, cubes = [], [], {}

    for entry in games:
        for key in ("PerFileSource", "Source"):
            here, deck = region_in(entry.get(key), in_path), region_in(entry.get(key + "SteamDeck"), in_path)

            if here and deck and here != deck:
                crossed.append(f"{entry.get('Name')} (Windows: {here}, Steam Deck: {deck})")

        files, label = str(entry.get("PerFileGlob") or "").lower(), str(entry.get("PerFileLabel") or entry.get("Name") or "")
        start = sm.safe_name(label + " - x")[:-1]           # "DuckStation - "

        if not any(key.startswith("PerFileSource") for key in entry):
            continue

        if files.endswith(".mcd"):
            cards.append(start)
        elif files.endswith(".gci"):
            cubes[start] = (region_in(entry.get("PerFileSource") or entry.get("PerFileSourceSteamDeck"), in_path)
                            or region_in(label, rf"\b({REGION})\b"))

    return crossed, cards, cubes


def who_wrote(sm, primary, name):
    """(who wrote the NAS copy, when the game saved it, when it was backed up, [(who, until when) of the kept versions]); None = not readable."""
    folder = sm.game_dir(primary, name)
    meta, versions = sm.read_meta(folder), []
    saved, sent = (sm.backup_time({"last_backup": meta.get(key)}) for key in ("newest_save_time", "last_backup"))

    if not meta.get("last_device") or not sent:
        return None

    try:
        with os.scandir(folder / "Versions") as kept:       # 2026-12-01__10-00-00__Deck; snapshots have a fourth part
            versions = [(sm.version_device(v.name), sm.version_time(Path(v.path))) for v in kept if len(v.name.split("__")) == 3]
    except FileNotFoundError:                               # never replaced yet
        pass
    except OSError:
        return None

    return sm.safe_name(str(meta["last_device"])), saved, sent, versions


def check_cards(sm, config, platform):
    """
    A device that saves PS1 games on one card per game while the other uses the shared card (TODO 180), and one GameCube game that is saved
    under USA on one device and under EUR on the other (TODO 183): progress then never reaches the other device, and no conflict shows it.
    From Games.json, the names of the NAS folders and who wrote which copy last. The emulators' settings on the other device cannot be
    seen from here, so a doubt says nothing.
    """
    crossed, cards, cubes = card_entries(sm, sm.read_games_json()[0].get("Games", []))

    if not (crossed or cards or cubes):
        return

    title("Memory cards")

    if crossed:
        say("warn", "The save path is for another region on the other device", some(crossed, 3) + ". A USA game and a European one do not "
            "share saves: correct the path in Games.json.")

    primary, _ = sm.get_roots(config.get("Settings", {}), platform)
    names = look_into(sm, primary, "Reading the names of the backups", records=False) if primary and sm.reachable(primary) else None

    if names is None:
        say("info", "The other device's cards could not be compared (the NAS is not reachable)")
        return

    groups, codes = {}, {}                                  # {one card slot or one game: {kind: [NAS folder names]}}
    ours = {sm.safe_name(str(name)) for name in (config.get("Settings", {}).get("DeviceNames") or {}).values()}

    for name in (name for name, facts in names.items() if facts[1] is not False):       # an empty folder is no backup
        for start in cards:
            slot = re.search(r"_([12])$", name)

            if name.startswith(start) and slot:
                kind = "shared" if name[len(start):].lower().startswith("shared_card") else "own"
                groups.setdefault(("PS1", start, slot.group(1)), {}).setdefault(kind, []).append(name)

        for start, region in cubes.items():
            save = re.match(r"[0-9A-Za-z]{2}-([0-9A-Z]{4})-", name[len(start):])          # 01-GZLE-gczelda: the fourth letter is the region

            if name.startswith(start) and save and region:
                key = ("GC", save.group(1)[:3], "")
                codes.setdefault(key, save.group(1))
                groups.setdefault(key, {}).setdefault(region, []).append(name)

    groups = {key: kinds for key, kinds in groups.items() if len(kinds) > 1}
    wanted = sorted({name for kinds in groups.values() for found in kinds.values() for name in found})

    with ThreadPoolExecutor(max_workers=8) as pool:         # only the backups that could be such a pair
        facts = dict(zip(wanted, pool.map(lambda name: who_wrote(sm, primary, name), wanted)))

    split_games, split_cards, doubt = [], 0, 0

    for key, kinds in sorted(groups.items()):
        if None in [facts[name] for found in kinds.values() for name in found]:         # the one that cannot be read may be the newest
            doubt += 1
            continue

        last = last_kinds([(kind, *facts[name]) for kind, found in kinds.items() for name in found])
        last = {who: kind for who, kind in last.items() if who in ours or len(ours) < 2}       # not a computer you no longer have
        newest = max((at for _, at in last.values()), default=0)       # half a year older says nothing about today: the versions since are thinned out
        last = {who: (kind, at) for who, (kind, at) in last.items() if newest - at < 183 * 86400}

        if len({kind for kind, _ in last.values()}) < 2:
            continue

        if key[0] == "GC":
            table, code = part_of(sm, "gameids"), codes[key]
            known = table.load(sm)                          # not name_of(): that may write down a new name, and this only looks
            called = known["Yours"].get(code) or table.NAMES.get(code) or known["Found"].get(code) or code
            split_games.append(f"{called} ({', '.join(f'{who}: {kind}' for who, (kind, _) in sorted(last.items()))})")
            continue

        split_cards += 1
        users = {kind: " and ".join(f"{who} (last save {datetime.fromtimestamp(at):%d/%m/%y})" for who, (k, at) in sorted(last.items()) if k == kind)
                 for kind in ("own", "shared")}
        say("warn", f"PS1 memory card {key[2]}: a card per game on {users['own']}, the shared card on {users['shared']}",
            "A save made on one does not reach the other. In DuckStation on both: Settings, Memory Cards, the same card type. Changed already? "
            "This goes by the last backups: the line is gone after the next one.")

    if split_games:
        say("warn", f"{len(split_games)} GameCube game(s) saved under another region on the other device", some(split_games) +
            ". A save made on one does not reach the other: play the same version of the game (USA or EUR) on both.")

    if doubt:
        say("info", "Not every memory card could be compared (a record on the NAS could not be read)")
    elif not (crossed or split_cards or split_games):
        say("ok", "PS1 and GameCube saves: no difference seen between your devices")


def check_program(sm):
    title("The program")
    old = sys.version_info < getattr(sm, "MIN_PYTHON", (3, 8))
    say("fail" if old else "info", f"Version {sm.__version__}, Python {sys.version.split()[0]}",
        "Install a newer Python (Windows: python.org)" if old else "")
    optional = {"V14-GUIDE.txt", "NasMount.sh", "NasAutoMount.sh", "GameSaveManager.sh", "GameSaveManager.bat"}
    missing, broken = [], []

    for name in list(getattr(sm, "PROGRAM_FILES", [])) + ["Categories.json", "SwitchTitles.json"]:      # 15.2.0: the real list
        path = sm.SCRIPT_DIR / name

        if not path.is_file():
            missing += [] if name in optional else [name]
        elif name.endswith(".py"):
            try:
                compile(path.read_text(encoding="utf-8-sig"), name, "exec")
            except (SyntaxError, ValueError, OSError):
                broken.append(name)

    say("fail" if missing or broken else "ok", "Program files: " + ("all there" if not missing and not broken else
        ", ".join([f"{n} missing" for n in missing] + [f"{n} damaged" for n in broken])),
        "Install the newest package again with Upgrade (U), or: python savemanager.py upgrade --rollback" if missing or broken else "")


def check_damage(sm, config, platform):
    """15.8.1: two faults found by hand on 2026-12-22: a save that is a zip of itself (RomM, 15.4.1 to 15.8.0), a path under the wrong device's key."""
    settings = config.get("Settings", {})
    linked = sm.romm_links()

    for game in config.get("Games", []):
        for key, value in game.items():
            if key.endswith(("SteamDeck", "Linux")) and isinstance(value, str) and value[1:3] in (":\\", ":/"):
                say("warn", f"{game.get('Name')}: {key} is a Windows path", "The Deck cannot use it, and the game may be left out of the backups here too. "
                    "Correct the entry in Games.json; older copies are in Backups/Games.json.")

        if game.get("Name") not in linked:
            continue

        try:
            sys.path.insert(0, str(sm.SCRIPT_DIR))
            import romm
            source = sm.resolve_source(game, settings, platform)
            damaged = romm.wrapped_saves(source) if source and sm.Path(source).is_dir() else []
        except Exception:
            sm.passed_over("the save could not be looked at for damage")
            continue

        if damaged:
            say("fail", f"{game['Name']}: {damaged[0].name} is not a save but a zip of it", "RomM's zip was written as the save (15.4.1 to 15.8.0). "
                "The real save is inside, and in Versions: Restore the newest version from before that. Do not start the game first.")


def check_extras(sm, config, platform):
    """15.2.0 (TODO 146): the PC watcher and RomM, when they are set up."""
    title("PC watcher and RomM")
    settings = config.get("Settings", {})

    if platform != "Windows":                               # 15.8.0: said only when it is set up and does not run
        try:
            sys.path.insert(0, str(sm.SCRIPT_DIR))
            import sendwaiting
            on, text = sendwaiting.timer_state()

            if on or text != "off":
                say("ok" if on else "warn", "Timer for waiting backups: " + text, "" if on else "Set it up again: python savemanager.py sendwaiting --install")
        except Exception as error:
            say("warn", "The timer for waiting backups could not be checked", repr(error)[:100])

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
            say("ok" if running else "warn", "PC watcher: " + text, "" if running else "Start it again: python savemanager.py pcwatch --install")
        except Exception as error:
            say("warn", "PC watcher could not be checked", repr(error)[:100])

    try:
        sys.path.insert(0, str(sm.SCRIPT_DIR))
        import romm
        data = romm.load(sm)
    except Exception:
        return

    if not data.get("address"):
        say("info", "RomM is not set up (fine if you do not use it)")
        return

    try:
        romm.Api(data["address"], data.get("token", ""), timeout=5).call("GET", "/api/heartbeat")
        say("ok", f"RomM answers ({len(data.get('links') or {})} linked games)")
    except Exception as error:
        say("warn", "RomM does not answer", f"Is it running, and is the address in RomM.json still right? ({type(error).__name__})")


def fix(sm, config, platform):
    """
    15.9.17 (TODO 288) 'doctor --fix': what the program can put right itself, one question for each kind; Enter = no. Every answer goes to the
    command that did it before, with the questions of its own, so nothing here decides about a save. In this order: a save is backed up
    before it is compared, chosen before it is sent, and the copies on the NAS are looked at last. Returns 0 when nothing is left to do.
    """
    settings = config.get("Settings", {})
    device, (primary, _) = sm.get_device_name(settings, platform), sm.get_roots(settings, platform)
    nas = bool(primary) and not sm.holiday_mode(settings, platform) and sm.reachable(primary)
    names = {g["Name"]: g for g in config.get("Games", [])}

    def sessions():
        found = sm.unfinished_sessions(device, config["Games"])

        def work():
            for game, lock in found:
                result, there = sm.back_up_unfinished(game, lock, config, platform)
                print(f"  {game['Name']}: {result}, NAS {there}")

        return [game["Name"] for game, _ in found], work

    def linked():
        return sorted(sm.step_waiting(device)), lambda: part_of(sm, "instep").ask_waiting(sm, settings, platform)

    def choices():
        found = sorted(set(sm.waiting_conflicts(device)) & set(names)) if nas else []
        return found, lambda: sm.choose_conflicts(config, platform, found)

    def waiting():
        sender = part_of(sm, "sendwaiting")
        found = sender.waiting(sm, settings, platform, device, primary) if nas else {}
        return sorted(found), lambda: sender.send(sm, config, platform, found)

    def copies():
        found = [i["game"] for i in sm.find_repairs(config, platform) or [] if i["kind"] in ("refill", "marker")] if nas else []
        return found, lambda: sm.cmd_repair(types.SimpleNamespace(fix=True, deep=False), config, platform)

    def moved():
        module, data = part_of(sm, "moved"), sm.read_games_json()[0]
        search = module.Search(sm, data, data.get("Settings", {}), platform)
        search.start()
        return [j["places"][0]["path"] for j in search.jobs if j["found"]], lambda: module.fix(sm, config, search)

    def shortcuts():
        return [name for name, _ in other_copies(sm, platform)[1]], lambda: part_of(sm, "steamsetup").run(sm, config, platform, relink=True)

    def problems():                                         # 16.0: what the steps above do not look at, each with its own button elsewhere (solving.py)
        solving = part_of(sm, "solving")
        found = [p for p in solving.problems_here(sm, config, platform) if p["button"] and not p["asks"] and p["key"].partition(" ")[0] not in ("session", "send")]

        def work():
            for problem in found:
                print(f"  {problem['text']}\n    {solving.solve(sm, config, platform, problem['key'])['text']}")

        return [f"{p['text'][:90]}" for p in found], work

    steps = ((sessions, "were not backed up after the last time you played", "Back them up now?"),
             (linked, "have a different save in two linked programs", "Choose one by one?"),
             (choices, "changed on two devices", "Choose one by one?"),
             (waiting, "are backed up on this device only", "Send them to the NAS now?"),
             (copies, "have a copy on the NAS with files missing, while this device has that very save", "Copy the missing files in again?"),
             (moved, "save folder(s) are gone and may be somewhere else now", "Look at them one by one?"),
             (shortcuts, "Steam shortcut(s) start another copy of the program", "Point them at this one? (Steam is closed for it, you are asked first)"),
             (problems, "problem(s) that the watcher or a backup could not solve", "Try to solve them now?"))
    offered = left = 0
    print("\nWhat can be put right here (Enter = leave it as it is):")

    if not nas:
        print("  The NAS is not used or not reachable now: what needs it is left out.")

    for look, what, question in steps:
        before = offered

        try:
            found, work = look()

            if not found:
                continue

            offered += 1
            print(f"\n  {len(found)} {what if look in (moved, shortcuts, problems) else 'game(s) ' + what}: {some(found)}")

            if sm.ask(f"  {question} [y/N]: ").strip().lower() != "y":
                left += 1
                continue

            sm.plog.info("DOCTOR   %s: %s", look.__name__, ", ".join(map(str, found[:8])))
            work()
            left += bool(look()[0])                         # looked at again: what is still there is not called done
        except Exception as error:
            offered, left = before + 1, left + 1
            sm.plog.exception("DOCTOR   %s stopped", look.__name__)
            print(f"  This could not be looked at or put right: {error}")

    if not offered:
        print("  Nothing. What the health check names besides this needs you: it says what to do.")
    else:
        print(f"\n{offered - left} of {offered} put right" + (f", {left} left as it is." if left else "."))

    return 1 if left else 0


def health(sm, config, platform):
    global LOOKED

    LOOKED = {}                                             # 15.9.0: the NAS folders are looked into once for all checks

    try:
        return run_checks(sm, config, platform)
    finally:
        LOOKED = None


def run_checks(sm, config, platform):
    COUNTS.update(ok=0, warn=0, fail=0)
    print()
    print("=" * 56)
    print(f" HEALTH CHECK   {sm.get_device_name(config.get('Settings', {}), platform)} ({platform})")
    print("=" * 56)

    labels = {check_extras: "Checking the PC watcher and RomM", check_damage: "Checking for damaged saves", check_games: "Checking Games.json and save paths", check_settings: "Checking settings",
              check_network: "Checking the network and the NAS", check_pending: "Checking uploads",
              check_steam: "Checking Steam shortcuts", check_steam_cloud: "Comparing with Steam Cloud",
              check_switch: "Checking Switch games and categories", check_cards: "Checking memory cards"}

    for check in (check_games, check_settings, check_network, check_pending, check_steam, check_steam_cloud, check_switch, check_cards, check_damage,
                  check_extras):
        try:
            with progress(sm, labels[check]):
                check(sm, config, platform)
        except Exception as error:
            say("fail", f"{check.__name__} crashed", repr(error)[:120])

    check_program(sm)
    print()
    print(f"Result: {COUNTS['ok']} ok, {COUNTS['warn']} warnings, {COUNTS['fail']} problems")
    return 0 if COUNTS["fail"] == 0 else 1


# ----------------------------------------------------------------------
# DASHBOARD
# ----------------------------------------------------------------------
def folder_size(path, limit_seconds=15, bar=None):
    """Total size of the files under path. 14.7.6: the folder listing already holds each size, so it is not asked twice."""
    total = 0
    started = time.time()
    count = 0
    waiting = [str(path)]

    while waiting:
        folder = waiting.pop()

        try:
            with os.scandir(folder) as entries:
                for entry in entries:
                    try:
                        if entry.is_dir(follow_symlinks=False):
                            waiting.append(entry.path)
                        elif entry.is_file(follow_symlinks=False):
                            total += entry.stat(follow_symlinks=False).st_size
                            count += 1
                    except OSError:
                        pass
        except OSError:
            continue

        if bar is not None:
            bar.set(count, f"{human(total)} so far")

        if time.time() - started > limit_seconds:
            return total, False

    return total, True


def dashboard(sm, config, platform):
    settings = config.get("Settings", {})
    days = int(settings.get("StaleBackupDays", 14))
    primary, fallback = sm.get_roots(settings, platform)
    print()
    print("=" * 56)
    print(f" DASHBOARD   {sm.get_device_name(settings, platform)} ({platform})")
    print("=" * 56)
    metas = {}
    records = {}                       # 14.7.6: every record is read once and used for both lists below

    for where, root in (("NAS", primary), ("Local", fallback)):
        if not root or not sm.reachable(root):
            continue

        records[where] = read_records(sm, root, f"Reading the {where} backup records")

        for folder_name, (meta, _) in records[where].items():
            if meta.get("last_backup"):
                name = meta.get("game") or folder_name
                stamp = datetime.fromisoformat(meta["last_backup"])

                if name not in metas or stamp > metas[name][0]:
                    metas[name] = (stamp, meta.get("last_device", "?"), where)

    here, away = [], sm.put_away(settings, platform)        # 15.9.30

    with progress(sm, "Finding the games that are on this device", total=len(config["Games"])) as bar:
        for game in config["Games"]:
            bar.step(game.get("Name", ""))

            if sm.resolve_source(game, settings, platform) and not game.get("Hidden") and game["Name"] not in away:
                here.append(game)

    title("Not backed up for more than %d days (games that exist on this device)" % days)
    now = datetime.now()
    stale = []
    never = []

    with progress(sm, "Checking save folders", total=len(here)) as bar:
        for game in here:
            bar.step(game["Name"])
            save_set = sm.get_save_set(game, settings, platform)

            if not save_set or not save_set.exists():
                continue

            if game["Name"] not in metas:
                never.append(game["Name"])
            elif (now - metas[game["Name"]][0]).days >= days:
                stale.append((metas[game["Name"]][0], game["Name"]))

    if never:
        say("warn", f"{len(never)} game(s) have a save here but have NEVER been backed up", ", ".join(never[:8]) + (" ..." if len(never) > 8 else ""))

    for stamp, name in sorted(stale)[:15]:
        say("warn", f"{name}: last backup {stamp:%d/%m/%y} ({(now - stamp).days} days ago)")

    if not never and not stale:
        say("ok", "Every game that has a save here was backed up recently")

    title("Uploads still waiting")
    pending = pending_uploads(sm, config, platform, records)

    if pending is None:
        say("info", "Not checked (NAS or local folder not reachable)")
    elif pending:
        for name in pending[:15]:
            say("warn", f"{name} is saved locally but not on the NAS yet")
    elif not_read(records.get("NAS", {})):                  # 15.9.0
        say("warn", "Nothing waiting, as far as could be seen: these folders on the NAS could not be read", some(not_read(records["NAS"])))
    else:
        say("ok", "Nothing waiting")

    title("Most recent backups")

    for name, (stamp, device, where) in sorted(metas.items(), key=lambda item: item[1][0], reverse=True)[:6]:
        print(f"  {stamp:%d/%m/%y %H:%M}  {name}   (by {device}, {where})")

    title("Storage")

    if fallback and sm.reachable(fallback):
        with progress(sm, "Adding up the size of the local backups (files)") as bar:
            size, complete = folder_size(fallback, bar=bar)

        say("info", f"Local backups use {human(size)}" + ("" if complete else " (at least - stopped counting)"))
        try:
            say("info", f"Free space there: {human(shutil.disk_usage(fallback).free)}")
        except OSError:
            pass

    if primary and sm.reachable(primary):
        try:
            say("info", f"NAS free space: {human(shutil.disk_usage(primary).free)}")
        except OSError:
            pass

    say("info", f"{len(metas)} games have a backup record")
    return 0


# ----------------------------------------------------------------------
# VERIFY
# ----------------------------------------------------------------------
def checked_file(sm, device):
    return sm.state_path("checked.json", device)


def read_checked(sm, device):
    """15.9.10: {game folder on the NAS: {"when", "bad": "" or what is wrong}} of verify_some."""
    try:
        data = json.loads(checked_file(sm, device).read_text(encoding="utf-8"))
        return {name: entry for name, entry in data.items() if isinstance(entry, dict)} if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def what_is_wrong(sm, folder, save_set=None):
    """
    Reads the shared copy of one game whole: "" = it is what its record says, None = cannot be said now, else what is wrong with it. Only reads.
    save_set (15.9.13): of a game with several save places. Files of an older layout may lie beside its folders; no backup counts them.
    """
    try:
        if (folder / sm.PUSH_MARKER).exists():
            return None                                     # somebody is sending it, or an upload that stopped: Sync looks after that

        meta = sm.read_meta(folder)

        if not meta.get("digest"):
            return None

        files = sm.list_files(folder / "Current", [], [])

        if save_set and save_set.labelled:
            files = {name: path for name, path in files.items() if save_set.owns(name)} or files

        if not files:
            return "it holds no files" if meta.get("file_count") else None

        if sm.folder_digest(files) != meta["digest"] and not sm.nas_copy_complete(folder, files):
            return "its files are not the ones that were backed up"

        return "the save in it is a zip of itself (RomM, before 15.8.1)" if part_of(sm, "romm").wrapped_saves(folder / "Current") else ""
    except OSError:
        return None


# ---------------------------------------------------------------- 16.0: does a backup come back? Tried in a test folder, once a month for each game
PROVE_EVERY = 30                                            # days
PROOF_FOLDER, PROOF_MARK = "gsm-proof-", ".gsm-proof"       # <temporary folder>/gsm-proof-xxxxxxxx, with this file in it: only such a folder is ever removed


class GameStarted(OSError):
    """A game was started: the trial stops at the next file. (An OSError: bring_here then takes its half away and raises it.)"""


def a_game_is_open(sm, config, platform):
    """
    The question "is a game open now?" for the daily look and for newdevice, programs of their own beside the watcher: solving.something_runs.
    Returns a function that gives a name or None; what cannot be answered counts as yes.
    """
    return lambda: part_of(sm, "solving").something_runs(sm, config, platform) or None


def remove_proof(sm, folder):
    """Takes one of our own test folders away: directly in the temporary folder, with our name and our mark. Anything else stays."""
    folder = Path(folder)

    if (folder.parent != Path(tempfile.gettempdir()) or not re.fullmatch(re.escape(PROOF_FOLDER) + r"[A-Za-z0-9_]+", folder.name)
            or folder.is_symlink() or not (folder / PROOF_MARK).is_file()):
        return False

    for above, _, names in os.walk(folder):                 # Windows does not remove a read-only file
        for name in names:
            sm.writable(Path(above) / name)

    mark = folder / PROOF_MARK

    for inside in list(folder.iterdir()):                   # the mark goes last: a removal that is cut off is still known as ours
        if inside != mark:
            shutil.rmtree(inside, ignore_errors=True) if inside.is_dir() else inside.unlink()

    mark.unlink()
    folder.rmdir()
    return True


def proof_folder(sm):
    """A new empty test folder. One that a power cut left there goes first, when it is ours and older than a day."""
    home = Path(tempfile.gettempdir())

    for old in home.glob(PROOF_FOLDER + "*"):
        try:
            if time.time() - old.stat().st_mtime > 86400:
                remove_proof(sm, old)
        except OSError:
            continue

    folder = Path(tempfile.mkdtemp(prefix=PROOF_FOLDER, dir=home))
    (folder / PROOF_MARK).write_text("A test folder of Game Save Manager: a backup is tried out here. It is removed by itself.", encoding="utf-8")
    return folder


def prove(sm, folder, game=None, opened=None, keep_out=()):
    """
    16.0: a real restore of the shared copy of one game, into a test folder: the two halves of a restore (bring_here, put_in_place) and SaveSet's choice
    of the place for each file, then every file there is read and compared. ("right" | "wrong" | "unsure", why). It gets no settings and no save
    folder, and everything that is not certain is "unsure": a false alarm is worse than none. Not apply_restore: that writes notes, versions and backups.
    opened: the question "is a game open?", asked before each file. keep_out: the save places; a test folder is never made inside one.
    """
    test = None

    def started():
        name = opened() if opened else None

        if name:
            raise GameStarted(f"{name} was started")

    def one_by_one(wanted):
        for number, one in enumerate(wanted):
            started() if number % every == 0 else None
            yield one

    try:
        digest = sm.read_meta(folder).get("digest")

        if not digest or (folder / sm.PUSH_MARKER).exists():
            return "unsure", "it has no record, or it is being sent now"

        files = sm.in_its_places(game, sm.list_files(folder / "Current", [], []))
        size = sum(path.stat().st_size for path in files.values())
        home = Path(tempfile.gettempdir()).resolve()

        if not files:
            return "unsure", "it holds no files"

        if size > sm.DRILL_MAX_BYTES:
            return "unsure", f"too big ({human(size)})"

        if size + sm.RESTORE_SPARE_BYTES > shutil.disk_usage(home).free:
            return "unsure", f"no room for {human(size)} in the temporary folder"

        if any(place == home or place in home.parents for place in map(Path, keep_out)):
            return "unsure", "the temporary folder lies in a save folder"

        every = 1 + len(files) // 50                        # the question takes a fiftieth of a second on Windows: a save of thousands of files would take minutes
        started()
        test = proof_folder(sm)
        base, only = test / "save", next(iter(files))
        base.mkdir()

        if (game or {}).get("Locations") and all("/" in name for name in files):
            places = [(label, base / label) for label in sorted({name.split("/", 1)[0] for name in files})]
        elif len(files) == 1 and "/" not in only and Path(only).suffix:
            places = [("", base / only)]                    # a memory card: the save place is the file itself
        else:
            places = [("", base)]

        save_set = sm.SaveSet(places)
        wanted = [(name, path, save_set.target(name)) for name, path in files.items()]

        if any(target is None or test.resolve() not in target.resolve().parents for _, _, target in wanted):
            return "wrong", "a file in it has a name that leads out of the save folder"

        ready, on_the_way = sm.bring_here(one_by_one(wanted), save_set)

        for _, target, copy in ready:
            sm.put_in_place(copy, target)

        for one in on_the_way:
            shutil.rmtree(one, ignore_errors=True)

        back, bad = save_set.files([], []), []

        for number, (name, path) in enumerate(files.items()):
            started() if number % every == 0 else None

            if name not in back or sm.file_hash(back[name]) != sm.file_hash(path):
                bad.append(name)

        bad += [name for name in back if name not in files]

        if not bad:
            return "right", ""

        if sm.read_meta(folder).get("digest") != digest or (folder / sm.PUSH_MARKER).exists() or what_is_wrong(sm, folder, None if places[0][0] == "" else save_set) != "":
            return "unsure", "it changed while it was tried"

        return "wrong", f"{len(bad)} of {len(files)} file(s) did not arrive as they are in the backup: {some(sorted(bad), 3)}"
    except OSError as error:                                # the Wi-Fi, the disk, a path that is too long, a game that was started
        return "unsure", str(error)
    finally:
        if test:
            try:
                remove_proof(sm, test)
            except OSError as error:                        # an antivirus reads it: a later trial removes it
                sm.plog.info("PROOF    %s stays for a day (%s)", test, error)


def note_checked(sm, device, name, same_day=False, **what):
    """
    Writes down what was found about one game folder. The notes are read again each time: another program may have repaired a copy meanwhile (damage_repaired).
    same_day: the file keeps its date, by which the watcher knows when its own daily look was.
    """
    file, notes = checked_file(sm, device), read_checked(sm, device)

    try:
        when = file.stat().st_mtime
    except OSError:
        when = 0

    notes[name] = dict(notes.get(name, {}), **what)
    sm.write_json_atomic(file, notes, ensure_ascii=False)

    if same_day:
        os.utime(file, (when, when))


def tried_long_ago(entry):
    return str(entry.get("proved") or "") < f"{datetime.fromtimestamp(time.time() - PROVE_EVERY * 86400).isoformat(timespec='seconds')}"


def proof_summary(sm, device):
    """(how many backups came back right in the last 30 days, of how many, {game folder: why not tried}, {game folder: what went wrong}). From the notes here, not the NAS."""
    notes = {name: entry for name, entry in read_checked(sm, device).items() if entry.get("when")}
    good = [name for name, entry in notes.items() if not tried_long_ago(entry) and not entry.get("unproved")]
    wrong = {name: entry["unproved"] for name, entry in notes.items() if entry.get("unproved")}
    return len(good), len(notes), {name: entry.get("untried") or "not its turn yet" for name, entry in notes.items() if name not in good and name not in wrong}, wrong


def proof_line(sm, device, settings):
    """One line for Status, the health check and the month; "" while nothing was tried (always so on the Deck) and when it is switched off."""
    if not settings.get("ProveRestores", True):
        return ""

    good, every, untried, wrong = proof_summary(sm, device)

    if not good and not wrong:
        return ""

    big = [name for name, why in untried.items() if why.startswith("too big")]
    return (f"{good} of {every} backups were put back in a test folder in the last {PROVE_EVERY} days and were right" + (f". NOT right: {some(sorted(wrong), 4)}" if wrong else "")
            + (f". Not tried yet: {len(untried)}" + (f" (too big: {some(sorted(big), 4)})" if big else "") if untried else "") + ".")


def once_a_month(sm, device, settings):
    """The first daily look of a month says in the log how it stands. The first one ever only begins to count. Returns the text or ""."""
    file, month = sm.state_path("proof.json", device), f"{datetime.now():%Y-%m}"

    try:
        before = str(json.loads(file.read_text(encoding="utf-8"))["month"])
    except (OSError, ValueError, KeyError, TypeError):
        before = ""

    if before == month:
        return ""

    text = proof_line(sm, device, settings) if before else ""
    sm.write_json_atomic(file, {"month": month})

    if text:
        good, every, untried, wrong = proof_summary(sm, device)
        sm.plog.info("PROOF    %s", text)
        sm.note_event(device, "proof", text=f"{good} of {every} backups were put back in a test folder and were right" + (f", {len(wrong)} not" if wrong else "")
                      + (f"; {len(untried)} not tried" if untried else ""))

    return text


def verify_some(sm, config, platform, games=20, seconds=90, size=200 * 1024 * 1024, again=3, opened=None):
    """
    15.9.10 (TODO 19): the watcher runs this once a day while no game is open: the backups on the NAS that were not looked at for the longest time are
    read whole and compared with their records, within these limits. So each one is looked at every few weeks, and a damaged one is known before it is
    needed. Only reads; what is wrong is noted and said. Returns 2 when something is wrong, else 0.
    One that is noted as not right is read again first, in every run and besides the limits (16.0: it came last, so a copy that was right again was told as damaged for days).
    16.0 (setting ProveRestores): one that is right and was not tried for a month is also put back in a test folder (prove). opened: "is a game open?"; then it stops.
    """
    settings = config.get("Settings", {})
    device = sm.get_device_name(settings, platform)
    primary, _ = sm.get_roots(settings, platform)

    if not primary or sm.holiday_mode(settings, platform) or not sm.reachable(primary):
        print("The NAS is not reachable, so nothing was checked.")
        return 0

    notes = read_checked(sm, device)
    used = {sm.game_dir(primary, g["Name"]).name: g for g in config.get("Games", [])}      # 15.9.13: an old backup that no game uses cannot be made right
    folders = [f for f in sm.game_folders(primary) if f.name in used]
    notes = {name: entry for name, entry in notes.items() if name in {f.name for f in folders}}
    until, done, read, found = time.time() + seconds, 0, 0, []      # found: not right in this very run
    trying, tried, opened = settings.get("ProveRestores", True) and platform == "Windows", 0, opened or a_game_is_open(sm, config, platform)
    places = [path for g in config.get("Games", []) for _, path in sm.save_locations(g, settings, platform)] if trying else []
    sm._HASH_CACHE.clear()                                  # really read them: a fingerprint is remembered by size and date

    for folder in sorted(folders, key=lambda f: (not notes.get(f.name, {}).get("bad"), str(notes.get(f.name, {}).get("when") or ""))):
        noted, begun = bool(notes.get(folder.name, {}).get("bad")), time.time()

        if not noted and (done >= games or time.time() > until or read > size):
            break

        started = opened()                                  # 16.0

        if started:
            print(f"{started} was started: the rest another day.")
            break

        save_set = sm.get_save_set(used[folder.name], settings, platform)
        wrong = what_is_wrong(sm, folder, save_set)

        if wrong:                                           # another device may have been writing it just now
            time.sleep(again)
            wrong = what_is_wrong(sm, folder, save_set)

        if wrong is not None:
            done += 1
            whole = sum(p.stat().st_size for p in sm.list_files(folder / "Current", [], []).values())
            read += whole

        if noted:                                           # 16.0: the others get their turn all the same, also when a damaged one is large
            games, size, until = games + (wrong is not None), size + (whole if wrong is not None else 0), until + time.time() - begun

        # 15.9.13: at once, or a run that is stopped begins with the same ones. 16.0: only this entry
        note_checked(sm, device, folder.name, when=datetime.now().isoformat(timespec="seconds"),
                     **({} if wrong is None else {"bad": wrong, "found": datetime.now().isoformat() if wrong else ""}))      # found (16.0): the watcher tells only what was found just now

        if wrong == "" and trying and tried_long_ago(notes.get(folder.name, {})):
            state, why = prove(sm, folder, used[folder.name], opened, places)
            read, tried = read + whole, tried + (state == "right")
            note_checked(sm, device, folder.name, **{"right": {"proved": datetime.now().isoformat(timespec="seconds"), "unproved": "", "untried": ""},
                                                     "wrong": {"unproved": why, "untried": ""}, "unsure": {"untried": why}}[state])      # never in "bad": that rewrites the copy on the NAS
            (sm.plog.warning if state == "wrong" else sm.plog.info)("PROOF    %s: %s", folder.name, {"right": "put back in a test folder, every file is right"}.get(state) or f"{state}: {why}")

            if state == "wrong":
                print(f"  {folder.name}: a test restore did not give the same files: {why}")

        if wrong:
            found.append(folder.name)
            print(f"  {folder.name}: {wrong}")
            sm.plog.warning("CHECKED  %s: %s", folder.name, wrong)

    names = {f.name for f in folders}
    notes = {name: entry for name, entry in read_checked(sm, device).items() if name in names}      # a game that is gone leaves them
    sm.write_json_atomic(checked_file(sm, device), notes, ensure_ascii=False)
    once_a_month(sm, device, settings) if trying else None
    unseen = [name for name, entry in notes.items() if entry.get("bad") and name not in found]
    print(f"{done} backup(s) on the NAS were read and compared with their records{f', {tried} of them put back in a test folder and compared' if tried else ''}.{' Not right: ' + ', '.join(found[:8]) if found else ' All of them are right.' if done else ''}"
          + (f" Not right at an earlier look, and not looked at now: {', '.join(unseen[:8])}." if unseen else ""))
    sm.plog.info("CHECKED  %d backup(s) on the NAS, %d not right", done, len(found))
    return 2 if found else 0


def verify(sm, config, platform):
    """Re-reads every Current backup and checks it still matches the fingerprint written when it was backed up."""
    settings = config.get("Settings", {})
    primary, fallback = sm.get_roots(settings, platform)
    root = primary if primary and sm.reachable(primary) else fallback

    if not root or not sm.reachable(root):
        print("No backup folder is reachable.")
        return 1

    only = sm.ask("Check only games containing this text (Enter = all): ").strip().lower()
    listed = sm.game_folders(root) if hasattr(sm, "game_folders") else sorted(Path(root).iterdir())
    listed = [f for f in listed if only in f.name.lower()]

    with ThreadPoolExecutor(max_workers=8) as pool:         # 15.9.0: several at a time, and only the games you asked for
        folders = [f for f, there in zip(listed, pool.map(lambda f: (f / "Current").exists(), listed)) if there]

    used = {sm.game_dir(root, g["Name"]).name: g for g in config.get("Games", []) if g.get("Locations")}      # 15.9.15: files of an older layout beside its folders
    print(f"\nChecking {len(folders)} backup(s) in {root} (reads every file, so it can take a while) ...")
    bad = []
    unknown = 0

    with progress(sm, "Checking backups", total=len(folders)) as bar:
        for number, folder in enumerate(folders, start=1):
            bar.step(folder.name)
            meta = sm.read_meta(folder)

            if not meta.get("digest"):
                unknown += 1
                continue

            try:
                files = sm.in_its_places(used.get(folder.name), sm.list_files(folder / "Current", [], []))
                digest = sm.folder_digest(files)
            except OSError as error:
                bad.append((folder.name, f"cannot read: {error}"))
                continue

            if digest != meta["digest"] and not sm.nas_copy_complete(folder, files):      # 15.9.0: also a record that leaves a place out
                bad.append((folder.name, "files differ from the fingerprint"))

            if number % 10 == 0:
                print(f"  ...{number} of {len(folders)}")

    print()

    if bad:
        for name, why in bad:
            say("warn", f"{name}: {why}", "Its saved copy changed after it was backed up (or the previous upload was cut off). Back it up again.")
    else:
        say("ok", f"All {len(folders) - unknown} checked backups match their fingerprints")

    if unknown:
        say("info", f"{unknown} older backup(s) have no fingerprint yet (they get one at their next backup or sync)")

    return 1 if bad else 0
