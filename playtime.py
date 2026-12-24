"""
16.0  Play time of all devices together. Until now only the launch option counted, and a device that slept with a game open counted the whole night.
Who counts: 'launch', its helper on the Deck (launchwatch), and now the watcher too (Counter), for games that were opened without the launch option.
  - Twice is not possible: a time that overlaps one that is known of the same game only adds what is new (add). So nobody has to know of the others, and the order does
    not matter. State/<device>-playtime.json keeps "spans" for it: [start, end, seconds counted in it], beside the list "sessions" that older versions read.
  - Sleep does not count, and a clock that is set does not either (clocks, played).
  - Each device writes only its own list to the NAS, settings/<device>/playtime.json, at the end of a command and every half hour by the watcher (send). Any number of
    devices; one with an older version, or put back by rollback, is read from its daily settings copy as before (others). What was read stays in
    State/<device>-playtime.others for when the NAS does not answer. (These notes end in no .json: they do not belong in the settings copy.)
  - A game that is linked (StepGroups: an emulator and a recomp) has one total and a line for each name (linked, families). Each device sends along which names belong
    together: the other ones may not have that link, or not even that game.
Nothing here asks, touches a save or stops anything.
"""
import json, os, sys, threading, time
from datetime import datetime, timedelta

LOCK = threading.Lock()                                     # the watcher counts while its other thread sends
KEEP = 30                                                   # so many times of each game, as "sessions"
SEAM = 10                                                   # seconds: two times that only touch are two: closed, and started again at once
SLACK = 5                                                   # seconds between two clocks that still mean the same
AGAIN = 12 * 3600                                           # an unchanged list is written to the NAS again after this
COUNTS = 60                                                 # shorter is not counted, as record_session does


def read_json(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


# ---------------------------------------------------------------- how long
def clocks():
    """(seconds awake, seconds with the sleep) since this device started, the same for every program on it and never set by anyone. None: the system does not say."""
    try:
        if sys.platform.startswith("win"):
            import ctypes
            system, awake = ctypes.WinDLL("kernel32"), ctypes.c_ulonglong()
            system.GetTickCount64.restype = ctypes.c_ulonglong

            if not system.QueryUnbiasedInterruptTime(ctypes.byref(awake)):
                return None

            return awake.value / 10_000_000, system.GetTickCount64() / 1000

        return time.clock_gettime(time.CLOCK_MONOTONIC), time.clock_gettime(time.CLOCK_BOOTTIME)
    except Exception:
        return None


def played(before, after, started, ended):
    """
    (start, seconds played) of a time: before and after are clocks() at both ends. Without them, or when the device was started again in between: what the clock
    on the wall says. The start is moved when somebody set that clock: the end is right by then.
    """
    wall = (ended - started).total_seconds()

    try:
        awake, real = after[0] - before[0], after[1] - before[1]
    except (TypeError, IndexError, KeyError):
        return started, wall

    if awake < 0 or real < 0:
        return started, wall

    if abs(real - wall) > SLACK:
        started, wall = ended - timedelta(seconds=real), real

    return started, awake if wall - awake > SLACK else wall


# ---------------------------------------------------------------- never twice
def times_of(entry):
    """[[start, end, seconds]] known of one game, oldest first: its spans, and the sessions that lie in none (from before 16.0, or by an older version since)."""
    found = []

    for kind in ("spans", "sessions"):
        for one in entry.get(kind) if isinstance(entry.get(kind), list) else ():
            try:
                start, seconds = datetime.fromisoformat(str(one[0])), int(one[-1])
                end = datetime.fromisoformat(str(one[1])) if kind == "spans" else start + timedelta(seconds=seconds)
            except (ValueError, TypeError, IndexError, OverflowError, KeyError):
                continue

            if kind == "spans" or not any(a <= start <= b for a, b, _ in found):
                found.append([start, end, seconds])

    return sorted(found, key=lambda one: one[0])


def in_both(a, b, c, d):
    """Seconds that a..b and c..d share."""
    return max(0.0, (min(b, d) - max(a, c)).total_seconds())


def is_known(entry, started, ended):
    return any(in_both(started, ended, a, b) > 0 for a, b, _ in times_of(entry))


def add(entry, started, ended, seconds):
    """
    Adds a time to the entry of one game. What is known already is not counted again, whoever told it: then the session that is there gets longer. Returns the
    seconds that were new.
    """
    started, ended, known = started.replace(microsecond=0), ended.replace(microsecond=0), times_of(entry)

    for a, b, _ in known:                                   # they only touch: the watcher sees an end up to five seconds late
        if 0 < in_both(started, ended, a, b) <= SEAM < min((ended - started).total_seconds(), (b - a).total_seconds()):
            started, ended = (b, ended) if a <= started else (started, a)
            seconds = min(seconds, (ended - started).total_seconds())

    same = [one for one in known if in_both(started, ended, one[0], one[1]) > 0]
    new, at = 0.0, started

    for a, b, counted in same:                              # what is outside all of them, and at most what they have not counted (a night of sleep is outside too)
        new, at = new + max(0.0, (a - at).total_seconds()), max(at, b)
        seconds -= max(0.0, counted - ((b - a).total_seconds() - in_both(started, ended, a, b)))

    seconds = max(0, int(min(seconds, new + max(0.0, (ended - at).total_seconds())))) if same else int(seconds)
    sessions = list(entry.get("sessions") or [])
    text = lambda when: when.isoformat(timespec="seconds")
    began = lambda one: str(one[0]) if isinstance(one, list) and one else ""

    if not same:
        sessions.append([text(started), seconds])
        entry["count"] = int(entry.get("count", 0)) + 1
    elif not seconds:
        return 0
    else:
        first, last = min(started, same[0][0]), max(ended, *(one[1] for one in same))
        mine = [n for n, one in enumerate(sessions) if any(text(a) <= began(one) <= text(b) for a, b, _ in same)]

        if mine:
            start, length = sessions[mine[-1]]
            sessions[mine[-1]] = [min(str(start), text(started)) if len(mine) == 1 else start, int(length) + seconds]

        known = [one for one in known if one not in same]
        started, ended = first, last

    known.append([started, ended, seconds + sum(one[2] for one in same)])
    entry["seconds"] = int(entry.get("seconds", 0)) + seconds
    before, now = str(entry.get("last") or ""), text(datetime.now())
    entry["last"] = max(before if before <= now else "", text(ended))
    entry["sessions"] = sorted(sessions, key=began)[-KEEP:]
    entry["spans"] = [[text(a), text(b), int(s)] for a, b, s in sorted(known, key=lambda one: one[0])[-KEEP:]]
    return seconds


def own_list(sm, device):
    """
    This device's list, to change it. An error when it is there and cannot be read now: a new list would take the place of the old one. A damaged one is kept
    beside it, and what the NAS has of it comes back at the next send.
    """
    file = sm.playtime_file(device)

    for tries in range(5):
        try:
            data = json.loads(file.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except FileNotFoundError:
            return {}
        except ValueError:
            aside = file.with_name(f"{file.stem}-{datetime.now():%Y-%m-%d__%H-%M-%S}.damaged")
            sm.copy_atomic(file, aside)
            sm.plog.warning("PLAYTIME the list was damaged: kept as %s, a new one is begun", aside.name)
            return {}
        except OSError:
            if tries == 4:
                raise

            time.sleep(0.2)


def record(sm, device, name, started, ended, awake=None):
    """What record_session does. awake: the seconds of it that were played (without the sleep)."""
    length = (ended - started).total_seconds()
    seconds = int(length if awake is None else min(length, awake))

    if length < 0 or length >= sm.SHORT_SESSION and seconds < COUNTS:
        return False                                        # too short to count, or the clock was set back and nobody knows how long it was

    with LOCK, sm.save_turn("playtime", 5, say=False):      # no turn in 5 seconds: carry on
        data = own_list(sm, device)
        entry = data[name] if isinstance(data.get(name), dict) else {"seconds": 0, "count": 0, "sessions": []}
        data[name] = entry

        if length < sm.SHORT_SESSION:                       # 15.2.0 (TODO 155): it probably did not start, or crashed
            if is_known(entry, started, ended):
                return False

            entry["short"] = int(entry.get("short", 0)) + 1
            entry["last_short"] = ended.isoformat(timespec="seconds")
            sm.plog.warning("SHORT    %s ended %d s after it started: did it crash or not start?", name, length)
        elif not add(entry, started, ended, seconds):
            return False

        sm.write_json_atomic(sm.playtime_file(device), data, ensure_ascii=False)
        return length >= sm.SHORT_SESSION


# ---------------------------------------------------------------- one game, two names
def linked(sm, config, platform):
    """[[names]] that are one game: the entries of each StepGroup, found by the Switch title and by the save folder on any kind of device. It does not matter whether they are there."""
    settings, found = config.get("Settings", {}), []
    groups = [g for g in settings.get("StepGroups") or [] if isinstance(g, dict) and not g.get("PerFolder")]

    if not groups:
        return []

    key = lambda path: str(path).replace("\\", "/").rstrip("/").lower()
    kinds = list(dict.fromkeys(["Windows", "SteamDeck", "Linux", platform]))
    places = [(kind, key(path), game["Name"]) for game in config.get("Games", []) for kind in kinds for path in [quietly(sm.resolve_source, game, settings, kind)] if path]

    for group in groups:
        title = str(group.get("SwitchTitle") or "").upper()
        names = [g["Name"] for g in config.get("Games", []) if title and str(g.get("SwitchTitleID", "")).upper() == title]

        for copy in group.get("Copies") or []:
            for kind in kinds:
                text = copy.get("Path" + ("" if kind == "Windows" else kind)) if isinstance(copy, dict) else None
                folder = key(quietly(sm.expand_path, text, settings, kind) or "") if text else ""
                names += [name for k, path, name in places if folder and k == kind and (path == folder or path.startswith(folder + "/"))]

        if len(set(names)) > 1:
            found.append(sorted(set(names)))

    return found


def quietly(work, *args):
    try:
        return work(*args)
    except Exception:
        return None


def families(names, lists):
    """names in groups: those that any of the lists calls one game together. [[name, ...]], each name once."""
    of = {name: {name} for name in names}

    for one in lists:
        mine = [name for name in one if name in of]
        whole = set().union(*(of[name] for name in mine)) if mine else set()
        of.update({name: whole for name in whole})

    return [sorted(one) for one in {id(one): one for one in of.values()}.values()]


# ---------------------------------------------------------------- the watcher counts too
class Counter:
    """
    How long the programs that the watcher knows are open. It counts a time when the watcher has done its work for that program, for the game it was: the one that
    'launch' started, else the one game of that program, else (an emulator) the one game whose save changed. Not clear which: not counted, never guessed.
    """
    def __init__(self, watcher):
        self.w, self.times, self.first, self.trouble = watcher, {}, True, None      # times: program -> [{"start", "end", "seconds", "clock", "launched": {name in the lock file: first seen}}]
        self.clocks = clocks if watcher.clock is time.time else lambda: (watcher.clock(), watcher.clock())

    def file(self):
        return self.w.sm.SCRIPT_DIR / "State" / f"{self.w.sm.safe_name(self.w.device)}-playing.now"

    def careful(self, work, *args):
        """An error in the counting never holds up a backup."""
        try:
            return work(*args)
        except Exception as error:
            if self.trouble != str(error):                  # it looks every five seconds
                self.trouble = str(error)
                self.w.sm.plog.info("PCWATCH  play time could not be counted (%s: %s)", type(error).__name__, error)

    def look(self, now):
        self.careful(self.see, now)

    def done(self, programs):
        self.careful(self.count, {p: self.times.pop(p) for p in list(programs) if p in self.times})

    def note(self, now):
        self.careful(self.write, now)

    def length(self, one, end):
        start, seconds = played(one["clock"], self.clocks(), datetime.fromtimestamp(one["start"]), datetime.fromtimestamp(end))
        return start.timestamp(), seconds

    def see(self, now):
        """At every look, after the watcher knows what is open and what has just closed."""
        if self.first:
            self.first = False
            self.left_over()

        for program, session in self.w.open.items():
            mine = self.times.setdefault(program, [])

            if not mine or mine[-1]["end"] is not None:
                mine.append({"start": now, "end": None, "seconds": 0, "clock": self.clocks(), "launched": {}})

            group = self.w.sm.safe_name(self.w.sm.group_lock_name("x"))[:-1]

            for own in session["ours"].values():
                if not own["leaf"].startswith(group):
                    mine[-1]["launched"].setdefault(own["leaf"], now)

        for program, session in self.w.closed.items():
            for one in self.times.get(program, [])[-1:]:
                if one["end"] is None:
                    one["start"], one["seconds"] = self.length(one, session["at"])
                    one["end"] = session["at"]

    def game_of(self, program, one, until=None):
        """(game or None, is it certain, since when)"""
        import pcwatch
        w, sm = self.w, self.w.sm

        if one["launched"]:
            leaf, seen = next(iter(one["launched"].items()))
            name = next((n for n in w.games if sm.safe_name(n) == leaf), None) if len(one["launched"]) == 1 else None
            # an emulator that was open for hours before this launch: the time before it belongs to another game
            return name, True, one["start"] if seen - one["start"] <= 3 * pcwatch.LOOK else seen

        own = [n for n, game in w.games.items() if program in map(pcwatch.plain, sm.process_names(game))]
        all_of_it = own or sorted(w.programs.get(program, ()))

        if not pcwatch.emulator_of(program):
            all_of_it = self.one_name(all_of_it, False)

            if len(all_of_it) == 1:
                return all_of_it[0], True, one["start"]

        changed = [n for n in w.changed(program, one["start"]) if until is None or w.newest(n) <= until]
        changed = self.one_name([n for n in changed if n in own] or changed, True)      # a linked recomp has the same save and an entry of its own
        return changed[0] if len(changed) == 1 else None, False, one["start"]

    def one_name(self, names, emulator):
        """Several names of one linked game: the Switch entry for an emulator, the other one for a recomp."""
        if len(names) < 2 or len(families(names, linked(self.w.sm, self.w.config, self.w.platform))) > 1:
            return names

        return [n for n in names if bool(self.w.games.get(n, {}).get("SwitchTitleID")) == emulator] or names

    def count(self, times, until=None):
        """times = {program: [...]} that closed together: a launcher and its game, or two linked programs."""
        found = [(self.game_of(program, one, until), one) for program, ones in times.items() for one in ones if one["end"] is not None]
        certain = [one for (name, sure, _), one in found if name and sure]

        for (name, sure, start), one in found:
            length = one["end"] - one["start"]
            seconds = min(one["seconds"], one["end"] - start)

            if not name or length <= 0 or seconds < COUNTS:
                continue

            if not sure and any(c["start"] < one["end"] and one["start"] < c["end"] for c in certain):
                continue                                    # an emulator window beside the linked recomp that was played: the same game under two names

            new = self.w.sm.record_session(self.w.device, name, datetime.fromtimestamp(start), datetime.fromtimestamp(one["end"]), seconds)

            if new and not one["launched"]:
                self.w.sm.plog.info("PCWATCH  %s: %s played", name, self.w.sm.human_duration(seconds))

        if times:
            self.write(None)

    def write(self, now):
        """Once a minute while something is open: a power cut, or a watcher that is stopped, loses one minute and not the evening. now None: only what closed goes."""
        rows, file = [], self.file()

        for program, ones in self.times.items():
            for one in ones:
                if one["end"] is None and now is None:
                    continue

                start, seconds = (one["start"], one["seconds"]) if one["end"] is not None else self.length(one, now)
                rows.append({"program": program, "start": start, "end": now if one["end"] is None else one["end"], "seconds": seconds, "launched": one["launched"]})

        if now is None and any(one["end"] is None for ones in self.times.values() for one in ones):
            return                                          # another program is still open: its line stays, and the joining takes care of the rest

        if rows:
            self.w.sm.write_json_atomic(file, {"open": rows}, ensure_ascii=False)
        elif file.exists():
            file.unlink(missing_ok=True)

    def left_over(self):
        """The first look: what was open when the last watcher ended without counting it. Up to its last note, never up to now."""
        rows, times = read_json(self.file()).get("open"), {}

        for row in rows if isinstance(rows, list) else ():
            try:
                one = {"start": float(row["start"]), "end": float(row["end"]), "seconds": float(row["seconds"]), "launched": dict(row["launched"])}
                times.setdefault(str(row["program"]), []).append(one)
            except (KeyError, TypeError, ValueError):
                continue

        for program, ones in times.items():
            for one in ones:                                # a save that changed later was not played then
                self.count({program: [one]}, one["end"] + 2 * COUNTS)

        self.file().unlink(missing_ok=True)


# ---------------------------------------------------------------- the other devices
def clean(games):
    """What can be shown of a list: another version, or a damaged file, must not stop the screen."""
    found = {}

    for name, entry in games.items() if isinstance(games, dict) else ():
        try:
            sessions = [[str(one[0]), int(one[1])] for one in entry.get("sessions") or [] if isinstance(one, list) and len(one) > 1]
            found[str(name)] = dict(entry, seconds=int(entry.get("seconds") or 0), sessions=sessions)
        except (AttributeError, TypeError, ValueError):
            continue

    return found


def send(sm, config, platform, primary):
    """This device's list goes to the NAS (which answers) when it is another one than last time. Returns True when it was written. Never raises."""
    try:
        device = sm.safe_name(sm.get_device_name(config.get("Settings", {}), platform))
        file, note = sm.playtime_file(device), sm.SCRIPT_DIR / "State" / f"{device}-playtime.sent"
        target = sm.nas_dir(primary, sm.NAS_SETTINGS) / device / "playtime.json"
        before, same = read_json(note), linked(sm, config, platform)
        state = lambda: [f"{file.stat().st_mtime_ns} {file.stat().st_size} {target}" if file.is_file() else "", same]

        if before.get("state") == state() and 0 <= time.time() - (before.get("at") or 0) < AGAIN:
            return False

        get_back(sm, device, target.parent, not before)
        now = state()                                       # before it is read: a change after that goes along the next time
        games = {name: {k: v for k, v in entry.items() if k != "spans"} for name, entry in clean(sm.load_playtime(device)).items()}

        if not games:                                       # nothing yet, or not readable now
            sm.write_json_atomic(note, {"state": now, "at": time.time()}, ensure_ascii=False) if not file.is_file() else None
            return False

        sm.write_json_atomic(target, {"device": device, "when": datetime.now().isoformat(timespec="seconds"), "games": games, "linked": same}, ensure_ascii=False)
        sm.write_json_atomic(note, {"state": now, "at": time.time()}, ensure_ascii=False)
        return True
    except Exception:
        sm.plog.debug("the play time of this device was not sent", exc_info=True)
        return False


def get_back(sm, device, folder, days):
    """
    The NAS knows more of this device's own play time than its list here: a new disk, a State folder that is gone, a damaged file. It is taken back before the
    shorter list would go over it. days: also from the daily settings copies (the first time).
    """
    if not folder.is_dir():
        return

    there = of_device(folder)["games"] if days else clean(read_json(folder / "playtime.json").get("games"))

    def less(mine, name):
        """Fewer hours here, or a list that is not full yet lacks a session."""
        entry = mine.get(name) or {"seconds": 0, "sessions": []}
        known = times_of(entry)
        return entry["seconds"] < there[name]["seconds"] or len(entry["sessions"]) < KEEP and any(
            not any(in_both(a, b, c, d) > 0 for c, d, _ in known) for a, b, _ in times_of(there[name]))

    if not any(less(clean(sm.load_playtime(device)), name) for name in there):
        return

    with LOCK, sm.save_turn("playtime", 5, say=False):
        mine, back = own_list(sm, device), []

        for name in there:
            if less(clean(mine), name):
                whole = dict(there[name])

                for start, end, seconds in times_of(clean(mine).get(name, {})):
                    add(whole, start, end, seconds)

                if whole["seconds"] > clean(mine).get(name, whole | {"seconds": -1})["seconds"]:       # never fewer than now
                    mine[name] = whole
                    back.append(name)

        if back:
            sm.write_json_atomic(sm.playtime_file(device), mine, ensure_ascii=False)
            sm.plog.info("PLAYTIME taken back from the NAS, this device had less of it: %s", ", ".join(back[:5]) + (" ..." if len(back) > 5 else ""))


def name_lists(data):
    return [[str(name) for name in one] for one in data if isinstance(one, list)] if isinstance(data, list) else []


def of_device(folder):
    """{"when", "games", "linked", "own": its own list was read} of one device's folder on the NAS: its own list and the newest daily copy; of each game the one that was played later, never the sum."""
    own = read_json(folder / "playtime.json")
    found = {"when": str(own.get("when") or ""), "games": clean(own.get("games")), "linked": name_lists(own.get("linked")), "own": bool(own)}
    days = sorted((name for name in os.listdir(folder) if name[:2] == "20" and len(name) == 10), reverse=True)

    for day in days if not found["games"] or days and days[0] >= found["when"][:10] else ():
        copy = folder / day / "State" / f"{folder.name}-playtime.json"

        if copy.is_file():
            for name, entry in clean(read_json(copy)).items():
                key = lambda e: (str(e.get("last") or ""), e["seconds"])

                if name not in found["games"] or key(entry) > key(found["games"][name]):
                    found["games"][name] = entry
                    found["when"] = max(found["when"], day)

            break

    return found


def others_file(sm, device):
    return sm.SCRIPT_DIR / "State" / f"{sm.safe_name(device)}-playtime.others"


def remembered(sm, device):
    """{device: {"when", "games", "linked"}} as last read from the NAS. One small file of this device."""
    data = read_json(others_file(sm, device)).get("devices")
    return {str(name): {"when": str(one.get("when") or ""), "games": clean(one.get("games")), "linked": name_lists(one.get("linked"))} for name, one in (data.items() if isinstance(data, dict) else ()) if isinstance(one, dict)}


def others(sm, settings, platform):
    """({device: {"when", "games", "linked"}} of the other devices, does the NAS answer). Without the NAS: as last read."""
    device = sm.get_device_name(settings, platform)
    before, found = remembered(sm, device), {}

    try:
        primary, _ = sm.get_roots(settings, platform)

        if not primary or sm.holiday_mode(settings, platform) or not sm.reachable(primary):
            return before, False

        place = sm.nas_dir(primary, sm.NAS_SETTINGS)

        with os.scandir(place) as listing:
            names = sorted(entry.name for entry in listing if entry.is_dir() and entry.name != sm.safe_name(device))

        for name in names:
            one, last = of_device(place / name), before.get(name)
            whole = one.pop("own") or not last or len(last["when"]) <= 10       # else its own list was there the last time and cannot be read now

            if one["games"] and whole or last:
                found[name] = one if one["games"] and whole else last
    except OSError:                                         # it went away in the middle
        return {**before, **found}, False

    if found != before:
        try:
            sm.write_json_atomic(others_file(sm, device), {"devices": found}, ensure_ascii=False)
        except OSError:
            pass

    return found, True


def as_of(found):
    """"Deck: as of 21 Dec 18:05" for each device, when the NAS does not answer."""
    lines = []

    for name, one in sorted(found.items()):
        try:
            when = datetime.fromisoformat(one["when"])
            lines.append(f"{name}: as of {when.day} {when:%b}" + (f" {when:%H:%M}" if len(one["when"]) > 10 else ""))
        except ValueError:
            lines.append(f"{name}: as last seen")

    return lines


def together(sm, device, name, same=()):
    """({device: seconds}, {name: seconds}) of one game with its linked names, from the files of this device only (it never waits)."""
    lists = {device: {"games": clean(sm.load_playtime(device)), "linked": []}, **remembered(sm, device)}
    every = {name}.union(*(one["games"] for one in lists.values()))
    names = next(one for one in families(every, [*same, *(group for one in lists.values() for group in one["linked"])]) if name in one)
    played_on = {other: sum(one["games"].get(n, {}).get("seconds", 0) for n in names) for other, one in lists.items()}
    played_as = {n: sum(one["games"].get(n, {}).get("seconds", 0) for one in lists.values()) for n in names}
    return {other: s for other, s in played_on.items() if s}, {n: s for n, s in played_as.items() if s}


def look_ahead(sm, settings, platform):
    """At the start of a menu, in the background: what the game's details show of the other devices is fresh, and nothing waits for it."""
    def work():
        try:
            others(sm, settings, platform)
        except Exception:
            sm.plog.debug("the play time of the other devices is not known", exc_info=True)

    thread = threading.Thread(target=work, daemon=True)
    thread.start()
    return thread
