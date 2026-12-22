#!/usr/bin/env python3
"""
healthcheck.py - Health check, dashboard and verify for Game Save Manager (v14)
==============================================================================
Started from the manager's menu (K = Health check, D = Dashboard) or:
    python savemanager.py health | dashboard | verify
It only LOOKS (the one write is a tiny test file that is deleted at once).
"""

import os
import re
import shutil
import subprocess
import sys
import time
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
        say("info", f"{len(missing_folder)} save folder(s) do not exist on this device yet (normal for games not played here)",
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
            result = subprocess.run([exe, "status"], capture_output=True, text=True, timeout=8)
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


def read_records(sm, root, label):
    """
    14.7.6: {folder name: (meta.json, True if it has a Current folder)} for every game folder in a backup folder,
    in the folder's own order. The records are read several at a time: on a NAS nearly all of the wait is the NAS
    answering, and the dashboard used to read each one two or three times, one after the other.
    """
    from concurrent.futures import ThreadPoolExecutor

    try:
        if hasattr(sm, "game_folders"):                 # 14.8.0: grouped backup folders are looked into
            where = {entry.name: entry for entry in sm.game_folders(root) if entry.is_dir()}
        else:
            where = {entry.name: Path(entry.path) for entry in os.scandir(root) if entry.is_dir()}
    except OSError:
        return {}

    names = list(where)

    def one(name):
        folder = where[name]
        return name, sm.read_meta(folder), (folder / "Current").exists()

    records = {}

    with progress(sm, label, total=len(names)) as bar:
        with ThreadPoolExecutor(max_workers=8) as pool:
            for name, meta, has_current in pool.map(one, names):
                bar.step(name)
                records[name] = (meta, has_current)

    return records


def pending_uploads(sm, config, platform, records=None):
    """Games saved locally whose copy on the NAS is missing or different."""
    settings = config.get("Settings", {})
    primary, fallback = sm.get_roots(settings, platform)

    if not (primary and fallback and sm.reachable(primary) and sm.reachable(fallback)):
        return None

    records = records or {}
    local = records["Local"] if "Local" in records else read_records(sm, fallback, "Reading the local backup records")
    remote = records["NAS"] if "NAS" in records else read_records(sm, primary, "Comparing local backups with the NAS")
    pending = []

    for name in sorted(local, key=lambda n: Path(n)):
        meta, has_current = local[name]

        if not has_current:
            continue

        remote_meta, remote_current = remote.get(name, ({}, False))

        if meta.get("digest") != (remote_meta.get("digest") if remote_current else None):
            pending.append(name)

    return pending


def check_pending(sm, config, platform):
    title("Uploads and markers")
    pending = pending_uploads(sm, config, platform)

    if pending is None:
        say("info", "Pending uploads could not be checked (the NAS or the local folder is not reachable)")
    elif pending:
        say("warn", f"{len(pending)} game(s) saved locally are not on the NAS yet", ", ".join(pending[:6]) + " (menu Y or the next launch sends them)")
    else:
        say("ok", "Everything saved locally is on the NAS")

    primary, _ = sm.get_roots(config.get("Settings", {}), platform)

    if primary and sm.reachable(primary):
        stuck = []

        for folder in (sm.game_folders(primary) if hasattr(sm, "game_folders") else Path(primary).iterdir()):
            marker = folder / sm.PUSH_MARKER

            if marker.exists() and time.time() - marker.stat().st_mtime > 7200:
                stuck.append(folder.name)

        if stuck:
            say("warn", f"{len(stuck)} upload(s) look stuck (marker older than 2 hours)", ", ".join(stuck[:4]))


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

    here = os.path.normcase(os.path.normpath(str(Path(sm.__file__).resolve())))
    total = 0
    wrong = []

    for path in paths:
        for name, script in steamsetup.managed_scripts(path):
            total += 1

            if os.path.normcase(os.path.normpath(script)) != here:
                wrong.append(f"{name} -> {script}")

    if not total:
        say("info", "No shortcut has the manager's launch line yet (menu O sets it up)")
    elif wrong:
        say("warn", f"{len(wrong)} of {total} shortcut(s) start a DIFFERENT copy of the program", "; ".join(wrong[:3]) + (" ..." if len(wrong) > 3 else ""))
        say("info", "Fix: menu O, then 4 (relink). Do this whenever the program folder moves.")
    else:
        say("ok", f"All {total} shortcut(s) with the manager's launch line start this program")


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


def health(sm, config, platform):
    COUNTS.update(ok=0, warn=0, fail=0)
    print()
    print("=" * 56)
    print(f" HEALTH CHECK   {sm.get_device_name(config.get('Settings', {}), platform)} ({platform})")
    print("=" * 56)

    labels = {check_extras: "Checking the PC watcher and RomM", check_damage: "Checking for damaged saves", check_games: "Checking Games.json and save paths", check_settings: "Checking settings",
              check_network: "Checking the network and the NAS", check_pending: "Checking uploads",
              check_steam: "Checking Steam shortcuts", check_switch: "Checking Switch games and categories"}

    for check in (check_games, check_settings, check_network, check_pending, check_steam, check_switch, check_damage, check_extras):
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

    here = []

    with progress(sm, "Finding the games that are on this device", total=len(config["Games"])) as bar:
        for game in config["Games"]:
            bar.step(game.get("Name", ""))

            if sm.resolve_source(game, settings, platform) and not game.get("Hidden"):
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
    folders = [f for f in listed if (f / "Current").exists() and only in f.name.lower()]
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
                digest = sm.folder_digest(sm.list_files(folder / "Current", [], []))
            except OSError as error:
                bad.append((folder.name, f"cannot read: {error}"))
                continue

            if digest != meta["digest"] and not sm.nas_copy_complete(folder, {}):      # 15.9.0: also a record that leaves a place out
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
