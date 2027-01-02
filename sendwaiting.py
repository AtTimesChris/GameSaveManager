"""
15.8.0  Backups that never reached the NAS (it was away, the Deck went to sleep, a very big save) are sent without anyone thinking of Sync.
On the PC the watcher does it (pcwatch.py asks waiting() below); on the Deck a timer of your own user does:
    python savemanager.py sendwaiting              send them now
    python savemanager.py sendwaiting --status     what waits, and is the timer on?
    python savemanager.py sendwaiting --install    the Deck: look every 15 minutes, also right after waking up
    python savemanager.py sendwaiting --remove     take the timer away
The timer is two small files in ~/.config/systemd/user: no password, nothing of the system changes, a SteamOS update keeps them. Each look
starts with this device's own files: when nothing waits, the NAS is not touched and nothing is logged. Sending is Sync itself, with all its
checks; a save that waits for your choice is never sent.
"""
import argparse, json, os, shutil, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

UNIT = "game-save-manager-send"
AGAIN = 6 * 3600                                            # a backup that could not be sent is tried again after this
TRIES, PAUSE = 4, 20                                        # right after waking up the network needs a moment


def unit_folder():
    return Path.home() / ".config" / "systemd" / "user"


def notes_file(sm, device):
    return sm.state_path("sendwaiting.json", device)


def read_notes(sm, device):
    """{game: {"digest", "when", "old"}}: what was looked at before. old = the NAS had this or a newer save, so it is never sent."""
    try:
        data = json.loads(notes_file(sm, device).read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def not_synced(sm, settings, platform, device):
    """{game: (folder, fingerprint)} of the local backups that are not what this device last had in step. Reads only this device."""
    _, fallback = sm.get_roots(settings, platform)
    found = {}

    if not fallback or not sm.reachable(fallback):
        return found

    synced, asks = sm.read_state(device), sm.waiting_conflicts(device)      # 15.9.0: not the ones where you chose "keep mine"
    asks = {**asks, **sm.linked_known(device)[0]}           # 16.0: nor a linked game that waits for a choice under its other name
    folders = list(sm.game_folders(fallback))

    record = lambda folder: sm.read_meta(folder) if (folder / "Current").is_dir() else {}

    try:
        with ThreadPoolExecutor(max_workers=8) as pool:     # 15.9.1: the main menu asks this too: 400 records in 0.07 instead of 0.4 seconds
            records = list(pool.map(record, folders))
    except RuntimeError:                                    # 15.9.33: asked while the program ends (otherdevices.py): Python starts no threads any more
        records = [record(folder) for folder in folders]

    for folder, mine in zip(folders, records):
        name = mine.get("game") or folder.name

        if mine.get("digest") and mine["digest"] != synced.get(name) and name not in asks:
            found[name] = (folder, mine["digest"])

    return found


def kept_mine(sm, device):
    """The games where you chose "keep this device's save" and it was not sent yet."""
    return set(sm.load_conflicts(device)) - set(sm.waiting_conflicts(device))


def waiting(sm, settings, platform, device, primary, local=None):
    """{game: fingerprint} of the backups that are only on this device and newer than the NAS copy, or that you chose over it. The NAS
    must be reachable."""
    local = not_synced(sm, settings, platform, device) if local is None else local
    mine = kept_mine(sm, device)
    return {name: digest for name, (folder, digest) in local.items() for there in [sm.game_dir(primary, folder.name)]
            if sm.local_backup_waiting(folder, there) or name in mine and sm.read_meta(there).get("digest") != digest}


def note_old(sm, device, names):
    """15.9.1: remembers of these local backups {game: fingerprint} that the NAS had the same save or a newer one: they wait for nothing."""
    notes, mine = read_notes(sm, device), kept_mine(sm, device)
    new = {n: {"digest": d, "when": time.time(), "old": True, "mine": n in mine} for n, d in names.items()
           if d and not (notes.get(n, {}).get("old") and notes[n].get("digest") == d and bool(notes[n].get("mine")) == (n in mine))}

    if new:
        sm.write_json_atomic(notes_file(sm, device), {**notes, **new})


def here_only(sm, config, platform):
    """
    15.9.1: {game: (folder, fingerprint)} of the backups that, as far as this device knows, still have to go to the NAS. For the main menu:
    reads only files of this device. Left out is what the NAS is known to have, or to have newer: as a look at the NAS noted (note_old), and
    when this device remembers a later save of the game (State/<device>-recent.json).
    """
    settings = config.get("Settings", {})
    device = sm.get_device_name(settings, platform)
    primary, _ = sm.get_roots(settings, platform)

    if not primary or sm.holiday_mode(settings, platform):
        return {}

    notes, synced, mine = read_notes(sm, device), sm.read_state(device), kept_mine(sm, device)
    later = {name: sm.backup_time({"last_backup": when}) or 0 for when, name, _ in sm.load_recent(device)}
    names, found = {game["Name"] for game in config.get("Games", [])}, {}

    for name, (folder, digest) in not_synced(sm, settings, platform, device).items():
        record, note = sm.read_meta(folder), notes.get(name, {})
        made = sm.backup_time(record)
        old = note.get("old") and note.get("digest") == digest and bool(note.get("mine")) == (name in mine)

        if name not in names or old or made is None or record.get("seeded") or record.get("part_of") and record["part_of"] == synced.get(name):
            continue

        if name in mine or later.get(name, 0) <= made + 60:  # a minute: the backup itself is noted a moment after it was made
            found[name] = (folder, digest)

    return found


def not_sent(sm, settings, platform, device, primary, names):
    """15.9.0, after a Sync: (still only here, refused because you have to choose) of these games. All others are on the NAS."""
    asks = sorted(set(names) & set(sm.waiting_conflicts(device)))

    if not sm.reachable(primary):
        return sorted(set(names) - set(asks)), asks

    return [n for n in waiting(sm, settings, platform, device, primary) if n in names and n not in asks], asks


def game_runs(sm, device):
    for lock in sm.state_files("launch-*.lock", device):
        try:
            if sm.pid_alive(lock.read_text(encoding="utf-8").strip()):
                return True
        except OSError:
            continue

    return False


def look(sm, config, platform, wait=time.sleep):
    """The timer's look: what should be sent now ({} = nothing). Never logs, never asks."""
    settings = config.get("Settings", {})
    device = sm.get_device_name(settings, platform)
    primary, _ = sm.get_roots(settings, platform)

    if not primary or sm.holiday_mode(settings, platform) or game_runs(sm, device):
        return {}

    notes, now, mine = read_notes(sm, device), time.time(), kept_mine(sm, device)
    known = lambda name, digest: notes.get(name, {}).get("digest") == digest and bool(notes[name].get("mine")) == (name in mine) and (
        notes[name].get("old") or 0 <= now - notes[name].get("when", 0) < AGAIN)      # 15.9.0: a choice made since then counts at once
    local = {n: v for n, v in not_synced(sm, settings, platform, device).items() if not known(n, v[1])}

    if not local:
        return {}

    for attempt in range(TRIES):
        if sm.reachable(primary):
            break

        if attempt == TRIES - 1:
            return {}

        wait(PAUSE)

    found = waiting(sm, settings, platform, device, primary, local)

    if not sm.reachable(primary):                           # went away while looking: nothing is known for sure
        return {}

    old = {n: {"digest": v[1], "when": now, "old": True, "mine": n in mine} for n, v in local.items() if n not in found}

    if old:
        sm.write_json_atomic(notes_file(sm, device), {**notes, **old})

    return found


def send(sm, config, platform, found, say=print, only=False):
    """
    Sync, then says what is still here. Returns an exit code. 16.10: games that were in step at the last look are passed over, as in Sync all; only: nothing but these games
    (a button: the user waits for it).
    """
    settings = config.get("Settings", {})
    device = sm.get_device_name(settings, platform)
    primary, _ = sm.get_roots(settings, platform)
    sm.plog.info("SENDER   %d backup(s) are only on this device: %s", len(found), ", ".join(sorted(found)[:5]))
    # 15.9.0: noted before Sync: systemd stops a send after 45 minutes, and it then began again at every look
    mine = kept_mine(sm, device)
    tried = {n: {"digest": d, "when": time.time(), "mine": n in mine} for n, d in found.items()}
    sm.write_json_atomic(notes_file(sm, device), {**read_notes(sm, device), **tried})
    code = sm.cmd_sync(argparse.Namespace(quick=True, alone=True, only=set(found) if only else None), config, platform)
    left, asks = not_sent(sm, settings, platform, device, primary, found)
    sent = len(found) - len(left) - len(asks)
    sm.write_json_atomic(notes_file(sm, device), {n: e for n, e in read_notes(sm, device).items() if n not in found or n in left or n in asks})

    if sent:
        sm.plog.info("SENDER   %d waiting backup(s) sent to the NAS", sent)
        say(f"{sent} waiting backup(s) sent to the NAS.")

    if asks:                                                # 15.9.0: was counted as sent
        sm.plog.warning("SENDER   not sent, waits for your choice: %s", ", ".join(asks[:5]))
        say(f"Not sent, two different saves: {', '.join(asks[:5])}. Choose under NEEDS YOU.")

    if left:
        sm.plog.warning("SENDER   still only on this device: %s", ", ".join(left[:5]))
        say(f"Still only on this device: {', '.join(left[:5])}. Status or Sync all shows why.")

    return 1 if left or asks else code


# ---------------------------------------------------------------- the timer
def systemctl(*words):
    """systemctl --user ...  -> (exit code, text). Steam's own libraries are left out, as for the launch watcher."""
    env = {k: v for k, v in os.environ.items() if k not in ("LD_LIBRARY_PATH", "LD_PRELOAD")}

    try:
        done = subprocess.run(["systemctl", "--user", *words], capture_output=True, text=True, timeout=30, stdin=subprocess.DEVNULL, env=env)
        return done.returncode, (done.stdout + done.stderr).strip()
    except (OSError, subprocess.TimeoutExpired) as error:
        return 1, str(error)


def quoted(text):
    """One word of an ExecStart line: systemd reads \\, ", % and $ itself."""
    return '"' + str(text).replace("\\", "\\\\").replace('"', '\\"').replace("%", "%%").replace("$", "$$") + '"'


def unit_texts(python, script):
    service = ("[Unit]\nDescription=Game Save Manager: send backups that never reached the NAS\n\n"
               f"[Service]\nType=oneshot\nExecStart={quoted(python)} {quoted(script)} sendwaiting --auto\n"
               "Nice=10\nIOSchedulingClass=idle\nTimeoutStartSec=45min\n")
    # a clock time, not "15 minutes after the last one": a time that passed while the Deck slept fires when it wakes up
    timer = ("[Unit]\nDescription=Game Save Manager: look for waiting backups every 15 minutes\n\n"
             "[Timer]\nOnCalendar=*:0/15\nPersistent=true\nAccuracySec=1min\n\n[Install]\nWantedBy=timers.target\n")
    return {f"{UNIT}.service": service, f"{UNIT}.timer": timer}


def timer_state():
    """(is it on?, text)"""
    if not (unit_folder() / f"{UNIT}.timer").is_file():
        return False, "off"

    code, text = systemctl("is-active", f"{UNIT}.timer")
    return (True, "on, a look every 15 minutes") if code == 0 else (False, f"set up, but not running ({text or 'no answer'})")


def install(sm):
    folder, script = unit_folder(), sm.SCRIPT_DIR / "savemanager.py"

    try:
        folder.mkdir(parents=True, exist_ok=True)

        for name, text in unit_texts(sys.executable or "/usr/bin/python3", script).items():
            (folder / name).write_text(text, encoding="utf-8", newline="\n") if sys.version_info >= (3, 10) else (folder / name).write_text(text, encoding="utf-8")
    except OSError as error:
        print(f"The timer could not be written: {error}")
        return 1

    for words in (("daemon-reload",), ("enable", "--now", f"{UNIT}.timer")):
        code, text = systemctl(*words)

        if code:
            print(f"systemd did not take it ({' '.join(words)}): {text}\nNothing runs. Take the files away with: sendwaiting --remove")
            return 1

    sm.plog.info("SENDER   timer switched on")
    print("Done: every 15 minutes, and after waking up, backups that never reached the NAS are sent. Not while a game runs.\n"
          "Switch it off with: sendwaiting --remove")
    return 0


def remove(sm):
    systemctl("disable", "--now", f"{UNIT}.timer")

    for name in (f"{UNIT}.timer", f"{UNIT}.service"):
        (unit_folder() / name).unlink(missing_ok=True)

    systemctl("daemon-reload")
    sm.plog.info("SENDER   timer switched off")
    print("Done: the timer is gone. Waiting backups are sent by Sync all, as before.")
    return 0


def run(sm, config, platform, args):
    settings = config.get("Settings", {})
    device = sm.get_device_name(settings, platform)
    primary, _ = sm.get_roots(settings, platform)
    menu = getattr(args, "ask", False)

    if getattr(args, "auto", False):
        found = look(sm, config, platform)
        return send(sm, config, platform, found) if found else 0

    if getattr(args, "install", False) or getattr(args, "remove", False):
        if platform == "Windows":
            print("On the PC the watcher sends them: python savemanager.py pcwatch --install")
            return 1

        if not shutil.which("systemctl"):
            print("This system has no systemd, so there is no timer.")
            return 1

        return install(sm) if getattr(args, "install", False) else remove(sm)

    if sm.holiday_mode(settings, platform):
        print("Holiday mode is on: backups stay on this device until you switch it off (Settings).")
        return 0

    if not primary or not sm.reachable(primary):
        print("The NAS is not reachable. " + (f"{len(not_synced(sm, settings, platform, device))} local backup(s) may be waiting." if primary else ""))
        found = {}
    else:
        found = waiting(sm, settings, platform, device, primary)
        asks = sorted(sm.waiting_conflicts(device))         # 15.9.0
        print(f"Only on this device: {', '.join(sorted(found))}" if found else
              "Nothing waits to be sent." if asks else "Nothing waits: every backup is on the NAS.")

        if asks:
            print(f"Not sent before you choose (NEEDS YOU): {', '.join(asks)}")

    if platform != "Windows":
        on, text = timer_state()
        print(f"The timer: {text}")

        if menu and shutil.which("systemctl"):
            if sm.ask(f"{'Switch the timer off' if on else 'Send waiting backups by itself, every 15 minutes'}? [y/N]: ").strip().lower() == "y":
                return remove(sm) if on else install(sm)

            return 0

    return send(sm, config, platform, found) if found and not getattr(args, "status", False) and not menu else 0
