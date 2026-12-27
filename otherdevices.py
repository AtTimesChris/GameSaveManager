"""
15.9.33  Each device shows the other's problems (TODO 349): a save that the Deck could not send was found only because someone read its log.
Every device writes a small list of its own open problems to the NAS, beside version.json (settings/<device>/problems.json); the other one reads it
once at its start, in the background, and shows it in the main menu, gaming mode, Status and the menu of the watcher's icon:
    Deck: Zelda was not sent (its last local backup stopped halfway), since 2 days
The list is made from files of this device only, and goes with the logs at the end of a command (push_logs), when the NAS is known to answer. It is
written again only when it changed, or when it is half a day old. Nothing here ever asks, changes a save or stops anything.
16.0  The bell: settings/<device>/last-upload.json names the last save that this device sent. The watcher of each other device reads it every minute and
looks for newer saves when it is another one than before (pcwatch.Watcher.listen). It decides nothing: a bell that is lost costs a wait until the next half hour.
16.0  own_problems names every problem with a key ("<kind> <game or name>"), so that a button can solve it (solving.py); the list for the NAS holds one for each game,
as before, the newest events (savemanager.note_event) and the copies of the linked games (instep.linked_to_tell). What was read of the others is also kept in State/<device>-others.json, for programs that only look (seen).
"""
import json, os, threading, time
from datetime import datetime

AGAIN = 12 * 3600                                           # an unchanged list gets a new date after this
FORGET = 60                                                 # days: the list of a device that nobody uses any more
GROUPS_DEEP = 6                                             # how far above a game's folder the root of the NAS is looked for
EVENTS = 10                                                 # 16.0: so many of this device's newest events go along
SEEN = {"lists": []}                                        # what the background look found: [(device, data)]


def now_text():
    return datetime.now().isoformat(timespec="seconds")


def read_json(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


# ---------------------------------------------------------------- what went wrong here, remembered
def trouble_file(sm, device):
    return sm.SCRIPT_DIR / "State" / f"{sm.safe_name(device)}-trouble.json"


def read_trouble(sm, device):
    """{"backup" / "send": {game: {"why", "when"}}, "synced": time of the last Sync without a problem}"""
    return read_json(trouble_file(sm, device))


def note(sm, device, kind, why, only=None, went=None):
    """
    Remembers what went wrong: why = {game: reason}. The time of the first time stays. only: the games that were looked at (None = all): the
    others keep their note. Never raises. went (16.0): the games of which the save is on the NAS now (None = not known): one that could not be sent is an event then.
    """
    try:
        data = read_trouble(sm, device)
        old = data.get(kind) if isinstance(data.get(kind), dict) else {}
        new = {} if only is None else {n: e for n, e in old.items() if n not in only}
        new.update({n: {"why": str(text)[:200], "when": (old.get(n) or {}).get("when") or now_text()} for n, text in why.items()})

        if kind == "send" and only is None and not why:
            data["synced"] = now_text()
        elif new == old:
            return

        data[kind] = new
        sm.write_json_atomic(trouble_file(sm, device), data, ensure_ascii=False)

        for name, entry in new.items():                     # 16.0: only what is new, or has another reason
            if entry["why"] != (old.get(name) or {}).get("why"):
                sm.note_event(device, "failed" if kind == "backup" else "notsent", name, entry["why"])

        for name in old if kind == "send" else ():
            if name not in new and name in (went or ()):
                sm.note_event(device, "sent", name)
    except Exception:
        sm.plog.debug("the problems of this device were not noted", exc_info=True)


# ---------------------------------------------------------------- this device's list
def plain_why(why):
    """16.1: the reason in words. A row showed the whole error of Windows, with two paths in it; the log has it."""
    low = str(why).lower()

    for marks, said in ((("winerror 5]", "winerror 32]", "permission", "being used"), "a file or folder was in use for a moment"),
                        (("winerror 112]", "winerror 39]", "errno 28]", "no space", "not enough"), "the disk is full"),
                        (("winerror 53]", "winerror 59]", "winerror 64]", "winerror 67]", "winerror 121]", "errno 112]", "errno 113]", "errno 5]"), "the NAS did not answer")):
        if any(mark in low for mark in marks):
            return said

    return "the log says why" if "error" in low or "errno" in low or "\\" in low or "/" in low else str(why)


def found_here(sm, config, platform, late=None):
    """[{"key", "game", "text", "since"}], each key once, what counts most for a game first. Reads only this device."""
    import sendwaiting
    settings = config.get("Settings", {})
    device = sm.get_device_name(settings, platform)
    _, fallback = sm.get_roots(settings, platform)
    by_name = {g["Name"]: g for g in config.get("Games", [])}
    trouble, synced, found = read_trouble(sm, device), sm.read_state(device), {}
    shown = lambda name: sm.name_shown(name, by_name.values())

    def add(kind, name, text, since):
        key = f"{kind} {name}"
        found.setdefault(key, {"key": key, "game": name, "text": text, "since": str(since or "")[:19]})

    for kind, waits in (("choice", sm.waiting_conflicts(device)), ("linked", sm.step_waiting(device))):
        for name, entry in waits.items():
            less = sm.shrunk(device, name) if kind == "choice" else {}      # 16.0
            add(kind, name, f"{shown(name)} {sm.holds_less(less)}: not sent, waits for your choice there" if less else f"{shown(name)}: two different saves, waits for your choice there", entry.get("when") if isinstance(entry, dict) else "")

    later = {name: when for when, name, where in reversed(sm.load_recent(device)) if where == device}

    for name, entry in (trouble.get("backup") or {}).items():
        if str(later.get(name, "")) <= entry["when"]:       # a later backup settled it
            add("backup", name, f"{shown(name)} could not be backed up ({plain_why(entry['why'])})", entry["when"])

    for name, entry in (trouble.get("send") or {}).items():
        folder = sm.game_dir(fallback, name) if fallback else None
        digest = sm.read_meta(folder).get("digest") if folder else None

        if not digest or digest != synced.get(name) or (folder / sm.PUSH_MARKER).exists():      # else it went up since
            add("send", name, f"{shown(name)} was not sent ({plain_why(entry['why'])})", entry["when"])

    for game, lock in sm.unfinished_sessions(device, config.get("Games", [])):
        add("session", game["Name"], f"{shown(game['Name'])}: its last session was not backed up", datetime.fromtimestamp(lock.stat().st_mtime).isoformat(timespec="seconds"))

    for name, (folder, _) in (sendwaiting.here_only(sm, config, platform) if late is None else late).items():
        add("send", name, f"{shown(name)}: its last backup is only on that device", sm.read_meta(folder).get("last_backup"))

    folders = {sm.safe_name(name): name for name in by_name}

    for key, entry in sm.watcher_problems(device).items():      # 16.0: its keys have this form already; a damaged backup is known by its folder's name
        name = key.partition(" ")[2]
        found.setdefault(key, {"key": key, "game": name if name in by_name else folders.get(name, ""), "text": f"watcher: {entry['text']}", "since": str(entry["when"])[:19]})

    return list(found.values())


def own_problems(sm, config, platform, late=None):
    """
    16.0: every open problem of this device, oldest first: [{"key", "game", "text", "since"}]. key = "<kind> <game or name>" (split it with key.partition(" ")). Kinds: session,
    choice, linked, backup, send, and those of the watcher: damaged, restore, fetch, instep, after, watcher, settings, update, profile. game: "" when it is about no single game;
    for linked it is the name of the linked game (StepGroups).
    """
    return sorted(found_here(sm, config, platform, late), key=lambda e: e["since"] or "9")


def one_for_each(problems):
    """What the NAS gets of found_here: one problem for each game, without the key, as other versions know it."""
    found = {}

    for entry in problems:
        found.setdefault(entry["key"].partition(" ")[2] or entry["key"], {"text": entry["text"], "since": entry["since"]})

    return sorted(found.values(), key=lambda e: e["since"] or "9")


def linked_here(sm, settings, device):
    """16.0: {linked game: [{"name", "print", "newest", "facts"}]}: which programs have a copy here and which save it is (instep.note_linked)."""
    if not settings.get("StepGroups") or not settings.get("KeepInStep", True):
        return {}

    import instep
    return instep.linked_to_tell(sm, device)


def send_list(sm, config, platform, primary):
    """Writes this device's list to the NAS (which answers) when it is another one than last time. Returns True when it was written. Never raises."""
    try:
        settings = config.get("Settings", {})
        device = sm.safe_name(sm.get_device_name(settings, platform))
        mine = {"problems": one_for_each(found_here(sm, config, platform)), "last_sync": read_trouble(sm, device).get("synced", ""), "events": sm.load_events(device, EVENTS), "linked": linked_here(sm, settings, device)}
        note_file = sm.SCRIPT_DIR / "State" / f"{device}-problems-sent.json"
        before = read_json(note_file)

        if before.get("problems") == mine["problems"] and (before.get("events") or []) == mine["events"] and (before.get("linked") or {}) == mine["linked"] and 0 <= time.time() - (before.get("at") or 0) < AGAIN:
            return False

        data = {"device": device, "platform": platform, "when": now_text(), **mine}
        sm.write_json_atomic(sm.nas_dir(primary, sm.NAS_SETTINGS) / device / "problems.json", data, ensure_ascii=False)
        sm.write_json_atomic(note_file, {**data, "at": time.time()}, ensure_ascii=False)
        return True
    except Exception:
        sm.plog.debug("the problems of this device were not sent", exc_info=True)
        return False


# ---------------------------------------------------------------- 16.0: the bell
BELL = "last-upload.json"


def ring(sm, nas_game, device, game, digest):
    """This device just sent a save of this game (its folder on the NAS is nas_game). Always the whole file, never read first: only the last one counts."""
    for root in list(nas_game.parents)[:GROUPS_DEEP]:       # a game may lie in a group folder: Emu/Switch/<game>
        if (root / sm.NAS_PROGRAM_DIR).is_dir() or (root / sm.NAS_SETTINGS).is_dir():
            sm.write_json_atomic(sm.nas_dir(root, sm.NAS_SETTINGS) / sm.safe_name(device) / BELL,
                                 {"device": device, "game": game, "digest": digest, "when": datetime.now().isoformat(timespec="milliseconds")}, ensure_ascii=False)
            return True

    return False                                            # a folder without the program's own one: nobody listens there


def bell_names(sm, settings, platform, primary):
    """The folders of the other devices on the NAS. An error when the NAS does not answer."""
    me = sm.safe_name(sm.get_device_name(settings, platform))
    folder = sm.nas_dir(primary, sm.NAS_SETTINGS)
    return sorted(name for name in os.listdir(folder) if name != me) if folder.is_dir() else []


def bells(sm, settings, platform, primary, names):
    """{device: the text of its bell}; a device without one (an older version) is left out."""
    folder, found = sm.nas_dir(primary, sm.NAS_SETTINGS), {}

    for name in names:
        try:
            found[name] = (folder / name / BELL).read_text(encoding="utf-8")
        except (OSError, ValueError):
            continue

    return found


# ---------------------------------------------------------------- the other devices' lists
def others_file(sm, device):
    return sm.SCRIPT_DIR / "State" / f"{sm.safe_name(device)}-others.json"


def usable(data):
    return isinstance(data, dict) and isinstance(data.get("problems"), list) and (days_ago(data.get("when")) or 0) < FORGET


def seen(sm, device):
    """16.0: [(device, data)] of the other devices as this one last read them (read_others). One small file here, never the NAS: for a program that only looks."""
    lists = read_json(others_file(sm, device)).get("lists")
    return [(str(entry[0]), entry[1]) for entry in lists if isinstance(entry, list) and len(entry) == 2 and usable(entry[1])] if isinstance(lists, list) else []


def others_events(lists):
    """16.0: the events in these lists, each with the name of its device ("device"). An older version sends none."""
    return [dict(event, device=device) for device, data in lists for event in (data.get("events") if isinstance(data.get("events"), list) else ())
            if isinstance(event, dict) and all(isinstance(event.get(key), str) for key in ("when", "what"))]


def keep_seen(sm, device, folder, found):
    """Writes what was read into State/<device>-others.json. A NAS that went away in the middle looks like devices without a list: then the last answer stays."""
    try:
        if {name for name, _ in seen(sm, device)} - {name for name, _ in found}:
            os.listdir(folder)

        sm.write_json_atomic(others_file(sm, device), {"when": now_text(), "lists": [[name, data] for name, data in found]}, ensure_ascii=False)
    except Exception:
        sm.plog.debug("the other devices' lists were not kept", exc_info=True)


def read_others(sm, settings, platform, primary):
    """[(device, data)] of the other devices, from the NAS (which answers). One listing and one small file for each device. 16.0: also kept for seen()."""
    me, found = sm.safe_name(sm.get_device_name(settings, platform)), []

    try:
        place = sm.nas_dir(primary, sm.NAS_SETTINGS)
        folders = sorted(place.iterdir())
    except OSError:
        return found

    for folder in folders:
        data = read_json(folder / "problems.json") if folder.name != me else {}

        if usable(data):
            found.append((folder.name, data))

    keep_seen(sm, me, place, found)
    return found


def look_at_others(sm, config, platform):
    """At the start of a menu: reads the lists in the background, so nothing waits for it. The menu shows them as soon as they are here."""
    settings = config.get("Settings", {})
    primary, _ = sm.get_roots(settings, platform)

    if not primary or sm.holiday_mode(settings, platform):
        return None

    def work():
        try:
            SEEN["lists"] = read_others(sm, settings, platform, primary) if sm.reachable(primary) else []
        except Exception:
            sm.plog.debug("the other devices' problems are not known", exc_info=True)

    thread = threading.Thread(target=work, daemon=True)
    thread.start()
    return thread


def days_ago(when):
    try:
        return max(0, (datetime.now() - datetime.fromisoformat(str(when))).total_seconds() / 86400)
    except ValueError:
        return None


def since(when):
    """", since 2 days" / ", since 3 hours" / "" """
    days = days_ago(when)

    if days is None:
        return ""

    hours = int(days * 24)
    return (f", since {int(days)} days" if days >= 2 else f", since {hours} hours" if hours >= 2 else ", just now" if days * 1440 < 5 else ", since today")


def lines(lists=None, most=4):
    """The sentences to show, at most `most` for each device; [] when the other devices have no problem."""
    found = []

    for device, data in SEEN["lists"] if lists is None else lists:
        entries = [e for e in data["problems"] if isinstance(e, dict) and e.get("text")]
        old = days_ago(data.get("when"))
        found += [f"{device}: {e['text']}{since(e.get('since'))}" for e in entries[:most]]
        found += [f"{device}: and {len(entries) - most} more"] if len(entries) > most else []
        found += [f"{device}: this is from {int(old)} days ago, when it last reached the NAS"] if entries and old and old >= 2 else []

    return found


def in_short(lists=None):
    """"Deck: 2 problems" for the one line that gaming mode has; "" when there are none."""
    counted = [(device, len([e for e in data["problems"] if isinstance(e, dict) and e.get("text")])) for device, data in (SEEN["lists"] if lists is None else lists)]
    return ", ".join(f"{device}: {number} problem{'' if number == 1 else 's'}" for device, number in counted if number)
