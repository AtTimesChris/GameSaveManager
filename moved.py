"""
15.9.0  Moved games (TODO 310): a save folder in Games.json, a copy in keep in step (StepGroups) or the program behind a Steam shortcut
that is gone. The save was silently not backed up any more.
    python savemanager.py moved          what is gone, and where it may be now (changes nothing)
    python savemanager.py moved --fix    asks about each one, then writes your answers to Games.json in one go (a copy is kept)
Only folders that were used on this device count (a backup made here, or a start with the launch option): a game not played here is no
moved game. With only the record of a sync it is not certain; then it is shown when a place that fits is found, and counted when not.
A folder that was gone and was made again by a fetch (Sync all puts the save back in the old place) counts as gone when a place that fits is
found; savemanager.apply_restore notes those in State/<device>-madeagain.json.
Where it looks, cheap knowledge first: how a game you already answered moved, the folders of your other games and links, the Quiver
library, and the names under the part of the old path that still exists. Never through a whole drive: LIMITS ends it, and says so.
A place is only offered when its files look like the last backup, never a whole AppData / home / launcher / drive folder, and never
another game's folder. No save, no backup and no Steam shortcut is changed.
"""
import json, os, re, stat, time
from collections import Counter
from datetime import datetime
from functools import lru_cache
from pathlib import Path

LIMITS = {"seconds": 10, "folders": 4000, "files": 4000}    # for the whole search; files: of one save
SHARES = {"records": 0.3, "folders": 0.75}                  # of the seconds: until when records are read and folders listed; the rest compares
MANY = ("SwitchSource", "SwitchRyujinxSource", "PerGameSource", "PerFileSource")         # one entry = every game of an emulator
EVERYWHERE = {"save", "saves", "savegame", "savegames", "savedata", "saved", "data", "config", "profile", "profiles", "user", "users", "nand",
              "sdmc", "memcards", "memorycards", "app", "apps", "game", "games", "port", "ports", "bin", "files", "remote", "default", "local",
              "roaming", "locallow", "appdata", "documents", "mygames", "steamuser", "pfx", "drivec", "compatdata", "storage", "emulators", "roms",
              "content", "userdata", "udata", "binaries", "win64", "x64", "release", "build"}
NOT_IN = {"$recycle.bin", "system volume information", "windows", "program files", "program files (x86)", "programdata", "node_modules", ".git",
          "cache", "shadercache", "temp", "tmp", "proc", "sys", "dev", "usr", "etc", "var", "steamapps"}


def folder_there(path):
    """is_dir(), but a NAS that is gone is an error, not a "no": Python 3.14 answers no to everything it cannot read."""
    try:
        return stat.S_ISDIR(os.stat(path).st_mode)
    except (FileNotFoundError, NotADirectoryError):
        return False


@lru_cache(maxsize=None)
def squash(text):
    return re.sub(r"[^a-z0-9]", "", str(text).lower())


@lru_cache(maxsize=None)
def shape(name):
    """Numbers and long codes do not count: slot1 = slot2, eden-0.0.3 = eden-0.0.4 (as savemanager.another_games_save)."""
    return re.sub(r"[0-9a-f]{8,}|\d+", "#", str(name).lower())


def foreign(text):
    """The letters squash leaves out: two Japanese titles are not the same because nothing is left of both, nor "Ys (I)" and "Ys (II)" in one sign."""
    return re.sub(r"[\x00-\x7f]|\W", "", str(text).lower())


def key_of(path):
    return os.path.normcase(os.path.normpath(str(path)))


def there(path):
    """Unsure (no right to look) counts as there: only what is certainly gone may be called gone."""
    try:
        return Path(path).exists()
    except OSError:
        return True


@lru_cache(maxsize=None)
def split(text):
    """(the parts as written, the parts to compare with). Kept: with hundreds of games the same paths are compared a million times."""
    parts = Path(text).parts
    return parts, tuple(os.path.normcase(part) for part in parts)


def below(path, folder):
    """The parts of path under folder, () when they are the same, None when it is not inside."""
    (parts, mine), (_, other) = split(str(path)), split(str(folder))
    return parts[len(other):] if mine[:len(other)] == other else None


def touch(a, b):
    return below(a, b) is not None or below(b, a) is not None


def telling(part):
    """Does this folder name say which game or program it is ("saves" does not)?"""
    return squash(part) not in EVERYWHERE and not re.fullmatch(r"\W*|\d{1,3}", part)


def last_telling(path):
    """Position of the deepest folder name that says something (0 = none). A file name (save.srm) says nothing: many games have one."""
    parts, file = Path(path).parts, re.fullmatch(r"\.[A-Za-z]\w{0,7}", Path(path).suffix)
    return next((i for i in range(len(parts) - (2 if file else 1), 0, -1) if telling(parts[i])), 0)


def drive_of(path, platform):
    """What must be connected for this path: a drive letter, a network folder, the Deck's SD card."""
    path = Path(path)
    parts = path.parts

    if platform == "Windows" or len(parts) < 3 or parts[1] not in ("run", "media", "mnt"):
        return Path(path.anchor)

    first = 4 if parts[1] == "run" else 3                   # /run/media/<card>, or /run/media/<user>/<card>
    card = Path(*parts[:first])
    return Path(*parts[:first + 1]) if len(parts) > first and card.is_dir() and not card.is_symlink() and not os.path.ismount(card) else card


def made_again(sm, device):
    """{folder: when}: folders that were gone and were made again by a fetch or restore (written by savemanager.apply_restore)."""
    try:
        data = json.loads((sm.SCRIPT_DIR / "State" / f"{sm.safe_name(device)}-madeagain.json").read_text(encoding="utf-8"))
        return {str(k): str(v) for k, v in data.items()}
    except (OSError, ValueError, AttributeError):
        return {}


class Limit:
    """Ends the search. Listing folders stops first, so that what was found by then is still compared. Waiting for your answer does not count."""
    def __init__(self):
        now = time.monotonic()
        self.until, self.list_until, self.folders, self.hit = now + LIMITS["seconds"], now + LIMITS["seconds"] * SHARES["folders"], LIMITS["folders"], ""

    def ok(self):
        """May one more save be read?"""
        if time.monotonic() > self.until:
            self.hit = self.hit or f"{LIMITS['seconds']} seconds"
            return False

        return True

    def may_list(self):
        """May one more folder be listed?"""
        if self.folders <= 0:
            self.hit = self.hit or f"{LIMITS['folders']} folders"
        elif time.monotonic() > self.list_until:
            self.hit = self.hit or f"{LIMITS['seconds']} seconds"
        else:
            return True

        return False

    def more(self, seconds, waited=0):
        """Time to go on after an answer."""
        self.until = max(self.until + waited, time.monotonic() + seconds)
        self.list_until = max(self.list_until + waited, time.monotonic() + seconds * SHARES["folders"])


class Names:
    """The folder names under some folders: name -> where. Each folder is read once."""
    def __init__(self, limit):
        self.limit, self.where, self.read, self.done = limit, {}, {}, {}

    def children(self, folder):
        key = key_of(folder)

        if key not in self.read:
            if not self.limit.may_list():
                return []

            self.limit.folders -= 1

            try:
                with os.scandir(folder) as entries:
                    self.read[key] = [(Path(e.path), e.is_symlink()) for e in entries if e.is_dir()]
            except OSError:
                self.read[key] = []

            for child, _ in self.read[key]:
                self.where.setdefault(child.name.lower(), []).append(child)

        return self.read[key]

    def add(self, folder, depth):
        if self.done.get(key_of(folder), 0) >= depth:
            return

        self.done[key_of(folder)], level = depth, [Path(folder)]

        for _ in range(depth):
            level = [child for one in level for child, link in self.children(one) if not link and child.name.lower() not in NOT_IN]


# ---------------------------------------------------------------- what Games.json points at
def all_places(sm, data, settings, platform):
    """Every path of this device: [{"kind": save / many / step / folders, "name", "label", "key", "text", "path", "entry", "holder"}]."""
    suffix, found = "" if platform == "Windows" else platform, []

    def add(kind, name, label, holder, key, entry):
        text = holder.get(key)

        if not isinstance(text, str) or not text.strip() or "YOUR_" in text:
            return

        full = sm.expand_path(text, settings, platform)

        if Path(full).is_absolute() and not re.search(r"\{\w+\}|%\w+%", full):         # an ID that is missing: the health check says so
            found.append({"kind": kind, "name": str(name), "label": label, "key": key, "text": text, "path": Path(full), "entry": entry, "holder": holder})

    for game in data.get("Games") or []:
        if not isinstance(game, dict) or not game.get("Name") or platform in (game.get("SkipOn") or []):
            continue

        if isinstance(game.get("Locations"), list) and game["Locations"]:
            for number, one in enumerate(game["Locations"], start=1):                  # the same rule as savemanager.location_path
                key = next((k for k, v in one.items() if isinstance(v, str) and k.endswith("Source" + suffix)), None)

                if key:
                    add("save", game["Name"], sm.safe_name(str(one.get("Type") or one.get("Name") or f"Location {number}")), one, key, game)
        else:
            add("save", game["Name"], "", game, "Source" + suffix, game)

        for key in MANY:
            add("many", game["Name"], "", game, key + suffix, game)

    for group in (settings.get("StepGroups") or []) if settings.get("KeepInStep", True) else []:
        if isinstance(group, dict) and group.get("Name") and not group.get("Off"):
            for copy in group.get("Copies") or []:
                add("folders" if group.get("PerFolder") else "step", group["Name"], str(copy.get("Name") or "copy"), copy, "Path" + suffix, group)

    return found


def games_in(sm, place, folder, titles):
    """{name of the game: its save} for an entry that stands for many games, as savemanager.expand_games names them."""
    entry, found = place["entry"], {}

    try:
        if place["key"].startswith("SwitchRyujinx"):
            subs = {title: folder / sub for title, sub in sm.ryujinx_detect(folder).items()}
        elif place["key"].startswith("Switch"):
            subs = {d.name.upper(): d for d in folder.iterdir() if re.fullmatch(r"[0-9A-Fa-f]{16}", d.name) and d.is_dir()}
        elif place["key"].startswith("PerGame"):
            label, names = entry.get("PerGameLabel") or entry["Name"], sm.load_emulator_titles()
            wanted = [d for d in folder.iterdir() if d.is_dir() and re.fullmatch(entry.get("PerGameFilter") or r".+", d.name)]

            if entry.get("PerGameGroup"):                   # 16.7: a game has several folders here: its files lie in the whole one (see group_start)
                return {f"{label} - {sm.pergame_name(names.get(label, {}), code) or code}": folder for code in {sm.pergame_code(entry["PerGameGroup"], d.name) for d in wanted}}

            return {f"{label} - {sm.pergame_name(names.get(label, {}), d.name) or d.name}": d / (entry.get("PerGameInner") or "") for d in wanted}
        else:
            return {f"{entry.get('PerFileLabel') or entry['Name']} - {name}": p for name, p in sm.perfile_files(entry, folder).items()}

        for title, path in subs.items():
            found[f"Switch - {titles.get(title, {}).get('Name') or title}{entry.get('SwitchNameSuffix', '')}"] = path
    except (OSError, re.error):
        pass

    return found


# ---------------------------------------------------------------- what is known of a save
class Known:
    """This device's records: State, the local backups and the NAS. Reads only."""
    def __init__(self, sm, settings, platform):
        import instep
        self.sm, self.settings, self.platform = sm, settings, platform
        self.device = sm.get_device_name(settings, platform)
        self.state, self.steps, self.titles = sm.read_state(self.device), instep.load_state(sm, self.device), sm.load_switch_titles()
        self.state = self.state if isinstance(self.state, dict) else {}
        primary, fallback = sm.get_roots(settings, platform)
        self.nas_away = bool(primary) and not sm.reachable(primary)
        self.local = fallback
        self.roots = [r for r in (fallback, None if self.nas_away else primary) if r and sm.reachable(r)]
        self.records, self.listed = {}, {}
        self.played = set(sm.load_menu_state(self.device)["played"])                       # started here with the launch option
        self.until, self.cut = time.monotonic() + LIMITS["seconds"] * SHARES["records"], False

    def names(self, root):
        """The game folders of a backup root (one look)."""
        if str(root) not in self.listed:
            try:
                self.listed[str(root)] = {folder.name for folder in self.sm.game_folders(root)}
            except OSError:
                self.listed[str(root)] = set()
                self.nas_away = self.nas_away or root != self.local

        return self.listed[str(root)]

    def record(self, root, name):
        """What a backup root holds of a game: {"folder", "meta", "here": this device made a backup of it, "current"}."""
        if (str(root), name) not in self.records:
            if time.monotonic() > self.until:
                self.cut = True
                return {"folder": None, "meta": {}, "here": False, "current": False}

            found = {"folder": None, "meta": {}, "here": False, "current": False}

            if self.sm.safe_name(name) in self.names(root):
                folder = self.sm.game_dir(root, name)
                meta = self.sm.read_meta(folder)
                here = meta.get("last_device") == self.device

                try:
                    here = here or any(self.sm.version_device(v.name) == self.sm.safe_name(self.device) for v in (folder / "Versions").iterdir())
                except OSError:
                    pass

                try:
                    found = {"folder": folder, "meta": meta, "here": here, "current": folder_there(folder / "Current")}
                except OSError:                             # the NAS went away just now: go on with what the other records say
                    self.nas_away = self.nas_away or root != self.local

            self.records[(str(root), name)] = found

        return self.records[(str(root), name)]

    def read_together(self, names):
        """Several records at a time: on a NAS nearly all of the wait is the NAS answering."""
        from concurrent.futures import ThreadPoolExecutor

        for root in self.roots if names else []:
            self.names(root)

            with ThreadPoolExecutor(max_workers=8) as pool:
                list(pool.map(lambda name: self.record(root, name), names))

    def was_here(self, name):
        """
        True, False, or None = cannot be said. A backup by this device, or a start with the launch option: it was here. A line in
        State/<device>.json alone proves nothing: "Backup all" writes one too for a game that only the other device has (its shared
        copy is fetched into the local backups first). A save that was fetched into the game's folder leaves no other trace, though.
        """
        if name in self.played or any(self.record(root, name)["here"] for root in self.roots):
            return True

        return None if name in self.state or self.cut else False

    def last(self, name):
        """The newest backup there is of a game, or None."""
        found = [r for r in (self.record(root, name) for root in self.roots) if r["current"]]
        return max(found, key=lambda r: str(r["meta"].get("last_backup") or ""), default=None)

    def own_newest(self, name):
        """The date of the newest file this device backed up or fetched last (0 = not known, or another device wrote since)."""
        times = []

        for meta in (self.record(root, name)["meta"] for root in self.roots):
            if meta.get("last_device") == self.device or meta.get("digest") and meta["digest"] == self.state.get(name):
                try:
                    times.append(datetime.fromisoformat(meta["newest_save_time"]).timestamp())
                except (KeyError, ValueError, TypeError):
                    continue

        return max(times, default=0)

    def part_newest(self, name, files):
        """The same for one of several folders of a game: from its files in the local backup (the dates on a NAS are upload times)."""
        last = self.last(name)
        mine = last and last["meta"].get("last_device") == self.device and self.local and below(last["folder"], self.local) is not None
        return max((f.stat().st_mtime for f in files.values()), default=0) if mine else 0

    def older_files(self, name, files, known):
        """The files that are another, older one than in the last backup: one new settings file does not make an old save a new one."""
        if not self.part_newest(name, known):
            return []

        return [n for n, f in files.items() if n in known and f.stat().st_mtime + self.sm.TIME_TOLERANCE_SECONDS < known[n].stat().st_mtime
                and self.sm.files_differ(f, known[n])]

    def many_names(self, place):
        """The games of an emulator entry that this device knows (as folder names)."""
        entry = place["entry"]
        head = "Switch - " if place["key"].startswith("Switch") else f"{entry.get('PerGameLabel') or entry.get('PerFileLabel') or entry['Name']} - "
        names = set(self.state).union(*[self.names(root) for root in self.roots])
        return {self.sm.safe_name(n): n for n in names if self.sm.safe_name(n).startswith(self.sm.safe_name(head + "x")[:-1]) and "other saves" not in n}

    def step_groups(self, place):
        """{group: its record} in State/<device>-instep.json; with a folder per game, one for each."""
        groups = self.steps.get("groups") or {}
        return {n: e for n, e in groups.items() if isinstance(e, dict) and (n == place["name"] or place["kind"] == "folders" and n.startswith(place["name"] + " - "))}


def was_here(sm, known, place, places, files):
    """Was there ever a save at this path on this device? True, False, or None = cannot be said."""
    if place["kind"] == "save":
        sure = known.was_here(place["name"])

        if not sure or not place["label"]:
            return sure

        mine = (known.last(place["name"]) or {"meta": {}})["meta"].get("last_device") == known.device
        return (True if mine else None) if files(place) else False                      # one of several folders: is it in the backup, and from here?

    if place["kind"] == "many":
        seen = {n: known.was_here(n) for n in known.many_names(place).values()}
        names = [n for n, sure in seen.items() if sure]

        if not names:
            return None if None in seen.values() else False

        if any(below(r["meta"].get("source") or "", place["path"]) for n in names for r in [known.record(root, n) for root in known.roots] if r["here"]):
            return True                                     # the last backup was made from there

        others = [p for p in places if p is not place and p["kind"] == "many" and p["key"].startswith("Switch")]
        return None if place["key"].startswith("Switch") and others else True           # which emulator held it is not written down

    copies = [p for p in places if p["entry"] is place["entry"]]
    done = {n: e for n, e in known.step_groups(place).items() if e.get("digest")}

    if len(copies) == 2 and done:
        return True                                         # two that were the same once: both were there

    kept = sm.SCRIPT_DIR / "Backups" / "Keep in step"
    traces = any(e.get("from") == place["label"] for e in done.values()) or any(
        any((kept / sm.safe_name(n)).glob("*__" + sm.glob_name(sm.safe_name(place["label"])))) for n in done)
    return True if traces else None if done else False


# ---------------------------------------------------------------- the search
class Search:
    def __init__(self, sm, data, settings, platform):
        import quiver
        self.sm, self.settings, self.platform, self.quiver = sm, settings, platform, quiver
        self.words = lru_cache(maxsize=None)(quiver.words)
        self.limit, self.known = Limit(), Known(sm, settings, platform)
        self.places = all_places(sm, data, settings, platform)
        self.index, self.rules, self.read, self.unsure, self.ports, self.port_folders = Names(self.limit), [], {}, 0, None, None
        self.connected, self.left, self.programs_gone = {}, {}, []
        self.library = quiver.quiver_folder(settings, platform, data.get("Games", []))      # 16.0: also on the Deck's card
        home, roaming, local = quiver.homes()
        self.broad = [home, roaming, local, local.parent / "LocalLow", home / "Documents", home / "Documents" / "My Games", home / "Saved Games",
                      home / ".config", home / ".local" / "share", home / ".var" / "app", home / "Emulation"]
        self.launcher = [self.library, self.library / "Ports"] + ([self.library.parent] if self.library.name == "Apps" else []) if self.library else []
        self.ours = [Path(r) for r in sm.get_roots(settings, platform) if r] + [Path(sm.SCRIPT_DIR)]
        self.again_at, self.cannot = {t: w for t, w in made_again(sm, self.known.device).items() if Path(t) != drive_of(t, platform)}, {}
        gone = [p for p in self.places if not self.is_there(p["path"]) or self.remade(p["path"])]
        lost = {id(p) for p in gone}
        self.here, self.at, self.inside = [], {}, {}
        self.uses([dict(p, was=None) for p in self.places if id(p) not in lost])
        self.known.read_together(sorted({n for p in gone if p["kind"] in ("save", "many") for n in
                                         ([p["name"]] if p["kind"] == "save" else self.known.many_names(p).values())}))
        self.jobs = self.group(gone)
        self.known.until = float("inf")                     # from here on the limit of the search counts

        if self.known.cut:
            self.limit.hit = "the backups answered slowly, so not every record was read"

    def uses(self, places):
        """Remembers who uses which folder, by the folder itself and by every folder above it."""
        for place in places:
            mine = split(str(place["path"]))[1]
            self.here.append(place)
            self.at.setdefault(mine, []).append(place)

            for n in range(1, len(mine)):
                self.inside.setdefault(mine[:n], []).append(place)

    def users(self, path):
        """The entries and copies whose folder is this one, is in it, or holds it."""
        mine = split(str(path))[1]
        return [p for n in range(1, len(mine) + 1) for p in self.at.get(mine[:n], [])] + self.inside.get(mine, [])

    def is_there(self, path):
        drive = drive_of(path, self.platform)

        if str(drive) not in self.connected:                # a network folder that is away must not hang a thousand looks
            self.connected[str(drive)] = self.sm.reachable(drive)

        return self.connected[str(drive)] and there(path)

    def remade(self, path):
        """When a fetch or restore made this folder again after it was gone ("" = it did not)."""
        return next((when for top, when in self.again_at.items() if below(path, top) is not None), "")

    # ---- what is gone
    def group(self, gone):
        """One job per old path, whoever uses it; without the paths that were never used on this device."""
        jobs = {}

        for place in gone:
            sure = was_here(self.sm, self.known, place, self.places, self.backup_files)
            job = jobs.setdefault(key_of(place["path"]), {"path": place["path"], "places": [], "sure": False, "found": [], "why": ""})
            job["places"].append(place)
            job["sure"] = job["sure"] or sure
            job["maybe"] = job.get("maybe") or sure is not False

        used = {split(str(j["path"]))[1] for j in jobs.values() if j["sure"]}
        above = {path[:n] for path in used for n in range(1, len(path))}

        for job in jobs.values():                           # a copy inside the folder of a game that was played here
            mine = split(str(job["path"]))[1]
            near = mine in above or any(mine[:n] in used for n in range(1, len(mine)))
            job["sure"], job["maybe"] = job["sure"] or near, job["maybe"] or near
            drive = drive_of(job["path"], self.platform)
            job["away"] = "" if self.connected.get(str(drive)) else str(drive)
            job["back"] = self.remade(job["path"]) if self.is_there(job["path"]) else ""

        self.unsure = sum(1 for j in jobs.values() if not j["maybe"] and not j["away"] and not j["back"])
        return sorted((j for j in jobs.values() if j["maybe"]), key=lambda j: (j["places"][0]["kind"] in ("step", "folders"), j["places"][0]["name"].lower()))

    # ---- files
    def files(self, folder, include=(), exclude=(), whole=False):
        """{relative name: Path} like savemanager.list_files, but it stops at LIMITS (None). whole: None too when a part cannot be read."""
        folder, found, level = Path(folder), {}, [Path(folder)]

        try:
            if folder.is_file():
                return {folder.name: folder}
        except OSError:                                     # a NAS that went away: the listing below says so
            pass

        while level:
            if not self.limit.ok():
                return None

            try:
                with os.scandir(level.pop()) as entries:
                    for entry in entries:
                        relative = Path(entry.path).relative_to(folder).as_posix()

                        if entry.is_dir(follow_symlinks=False):
                            level.append(Path(entry.path))
                        elif (entry.is_file() and relative not in self.sm.EMULATOR_RECORDS and not entry.name.endswith(self.sm.COPY_TEMP)
                                and self.sm.is_wanted(relative, include, exclude)):
                            found[relative] = Path(entry.path)
            except OSError:
                if whole:
                    self.cannot[key_of(folder)] = "its backup could not be read just now"
                    return None

                continue

            if len(found) > LIMITS["files"]:
                self.limit.hit = self.limit.hit or f"{LIMITS['files']} files in {folder}"
                self.cannot[key_of(folder)] = f"it has more than {LIMITS['files']} files, too many to compare"
                return None

        return found

    def backup_files(self, place):
        """The names in the last backup of this game (of this one folder, when it has several)."""
        last = self.known.last(place["name"])

        if last is None:
            return {}

        if str(last["folder"]) not in self.read:
            files = self.files(last["folder"] / "Current", whole=True)

            if files is None:                               # stopped half way: not known, and tried again next time
                return {}

            self.read[str(last["folder"])] = files

        head = place["label"] + "/" if place["label"] else ""
        return {n[len(head):]: p for n, p in self.read[str(last["folder"])].items() if n.startswith(head)}

    def no_backup(self, place):
        """Why the last backup of this game could not be compared with ("" = it could, or there is none)."""
        last = self.known.last(place["name"]) if place["kind"] == "save" else None
        return self.cannot.get(key_of(last["folder"] / "Current"), "") if last else ""

    # ---- does it fit?
    def compare(self, files, known):
        """How many of the known files are here too; None when it is not this save (half of the names, without numbers, must be here)."""
        if not files or not known or self.sm.layout_clash(files, known):
            return None

        if not any(f.stat().st_size for f in files.values()) and any(f.stat().st_size for f in known.values()):
            return None                                     # nothing in any of them: a copy that went wrong is no save

        mine, last = Counter(shape(n) for n in files), Counter(shape(n) for n in known)
        return sum(min(many, mine[s]) for s, many in last.items()) if sum(many for s, many in last.items() if s in mine) * 2 >= len(known) else None

    def fits(self, place, path):
        """{"text", "score", "newest", "older"} when the content of path is this save, else None."""
        newest = lambda files: max((f.stat().st_mtime for f in files.values()), default=0)
        when = self.sm.format_time

        try:
            if place["kind"] == "save":
                game, known = place["entry"], self.backup_files(place)
                files = self.files(path, game.get("Include", []), list(self.settings.get("GlobalExclude", [])) + list(game.get("Exclude", [])))
                one_file = set(known) == {place["path"].name}                            # or a folder with a file that is called the same
                hits = self.compare(files, known) if (one_file if path.is_file() else not (one_file and place["path"].suffix)) else None

                if hits is None:
                    return None

                last, mine = self.known.last(place["name"]), newest(files)
                own = self.known.part_newest(place["name"], known) if place["label"] else self.known.own_newest(place["name"])
                late = bool(own) and mine + self.sm.TIME_TOLERANCE_SECONDS < own
                same = ((late or len(self.jobs) <= 50) and not place["label"] and set(files) == set(known) and sum(f.stat().st_size for f in files.values()) < 8 * 1024 * 1024
                        and self.sm.folder_digest(files) == last["meta"].get("digest"))
                behind = [] if late or same else self.known.older_files(place["name"], files, known)
                older = (late or bool(behind)) and not same
                text = f"{hits} of {len(known)} files, newest {when(mine)}" + (", exactly the last backup" if same else "")
                text += f", and {len(files) - hits} others" if len(files) > 2 * len(known) + 10 else ""
                note = f", {len(behind)} of them OLDER than in the last backup" if behind else f", OLDER than the last backup ({when(own)})" if older else ""
                return {"text": text + note, "score": hits / len(known), "newest": mine, "older": older}

            if place["kind"] == "many":
                return self.fits_many(place, path, newest, when)

            return self.fits_step(place, path, newest, when)
        except OSError:
            return None

    def fits_job(self, job, path):
        """The first of the places on this path that has something to compare with decides."""
        for place in job["places"]:
            fit = self.fits(place, path)

            if fit or place["kind"] == "save" and self.backup_files(place):
                return fit

        return None

    def fits_many(self, place, path, newest, when):
        names = self.known.many_names(place)
        inside = games_in(self.sm, place, path, self.known.titles) if path.is_dir() else {}
        both, good, latest, old = [(names[self.sm.safe_name(n)], p) for n, p in inside.items() if self.sm.safe_name(n) in names], 0, 0, 0

        for name, save in both[:40]:
            files = self.files(save) or {}

            if place["entry"].get("PerGameGroup") and place["key"].startswith("PerGame"):      # 16.7: only the folders of this game
                start = name[len(str(place["entry"].get("PerGameLabel") or place["entry"]["Name"])) + 3:].lower()
                files = {n: p for n, p in files.items() if n.lower().startswith(start)}

            mine, own = newest(files), self.known.own_newest(name)
            latest = max(latest, mine)

            known = self.backup_files({"name": name, "label": ""})

            if self.compare(files, known) is not None:
                good += 1
                late = own and mine + self.sm.TIME_TOLERANCE_SECONDS < own
                old += bool(self.sm.folder_digest(files) != self.known.last(name)["meta"].get("digest") if late else self.known.older_files(name, files, known))

        if not good or good * 2 < len(both[:40]):
            return None

        return {"text": f"{good} of {len(both[:40])} games look like their last backup ({len(inside)} in it), newest {when(latest)}"
                + (f", {old} of them OLDER than the last backup" if old else ""), "score": good / len(both[:40]), "newest": latest, "older": bool(old)}

    def fits_step(self, place, path, newest, when):
        """A linked copy: compared with the other copies of the group, else with what was kept of this one."""
        exclude = place["entry"].get("Exclude") or []
        others = [p for p in self.here if p["entry"] is place["entry"]]

        if place["kind"] == "folders":
            skip = {str(s).lower() for s in place["entry"].get("Skip") or []}
            subs = lambda folder: {c.name.lower() for c, _ in self.index.children(folder)} - skip
            known = set().union(*[subs(o["path"]) for o in others]) if others else {n[len(place["name"]) + 3:].lower() for n in self.known.step_groups(place)}
            mine = subs(path) if path.is_dir() else set()
            hits = len(mine & known)
            return {"text": f"{hits} of {len(known)} games are in it", "score": hits / len(known), "newest": 0, "older": False} if hits * 2 >= max(1, min(len(mine), len(known))) else None

        if path.is_file():                                  # one file: its name is all there is to compare
            size, others = path.stat().st_size, [o["path"].stat().st_size for o in others if o["path"].is_file()]
            note = f" (the other copy: {self.sm.human_size(others[0])})" if others else ""
            same = shape(path.name) == shape(place["path"].name) and (not others or min(size, others[0]) * 4 >= max(size, others[0]))
            return {"text": f"the same file name, {self.sm.human_size(size)}{note}, newest {when(path.stat().st_mtime)}", "score": 1,
                    "newest": path.stat().st_mtime, "older": False} if same else None

        known = next((f for o in others if o["path"].is_dir() for f in [self.files(o["path"], [], exclude)] if f), None)

        if known is None:
            kept = sorted((self.sm.SCRIPT_DIR / "Backups" / "Keep in step" / self.sm.safe_name(place["name"])).glob("*__" + self.sm.glob_name(self.sm.safe_name(place["label"]))))
            known = self.files(kept[-1]) if kept else None

        if not known and place["entry"].get("SwitchTitle"):
            title = str(place["entry"]["SwitchTitle"]).upper()
            known = self.backup_files({"name": f"Switch - {self.known.titles.get(title, {}).get('Name') or title}", "label": ""})

        files = self.files(path, [], exclude) if path.is_dir() else None
        hits = self.compare(files, known)
        return {"text": f"{hits} of {len(known)} files, newest {when(newest(files))}", "score": hits / len(known), "newest": newest(files), "older": False} if hits else None

    # ---- may it be offered?
    def same_name(self, mine, other):
        """Are these two called the same?"""
        a, b = (re.sub(r"^(yRecomp_|Switch - |zEmu_)", "", p["name"]) for p in (mine, other))
        title = lambda p: str(p["entry"].get("SwitchTitleID") or p["entry"].get("SwitchTitle") or "").upper()
        return bool(title(mine) and title(mine) == title(other) or foreign(a) == foreign(b) and (squash(a) == squash(b) or (
            self.words(a) and self.words(a) == self.words(b)) or "step" in (mine["kind"], other["kind"]) and self.alike(a, b)))

    def same_game(self, mine, other, path):
        """Is `other` (an entry or copy that uses `path`) the game of `mine`?"""
        if other["was"] is not None and touch(other["was"], mine["path"]):
            return True                                     # they shared the old folder too

        if self.same_name(mine, other):
            return True

        if "step" not in (mine["kind"], other["kind"]):
            return False

        programs = lambda p: {re.sub(r"\.exe$", "", n.lower()) for n in self.sm.process_names(p["holder"])}
        tail = mine["path"].parts[last_telling(mine["path"]):]
        return bool(programs(mine) & programs(other)
                    or (last_telling(mine["path"]) and [os.path.normcase(x) for x in path.parts[-len(tail):]] == [os.path.normcase(x) for x in tail]))

    def share(self, mine, other, path):
        """Two entries with an Include of their own may use one folder, as long as no file is wanted by both."""
        rules = lambda p: (p["entry"].get("Include") or [], list(self.settings.get("GlobalExclude", [])) + list(p["entry"].get("Exclude") or []))

        if not mine["entry"].get("Include") or not other["entry"].get("Include"):
            return False

        for file in (self.files(path, *rules(mine)) or {}).values():
            rest = below(file, other["path"])

            if rest is not None and (not rest or self.sm.is_wanted("/".join(rest), *rules(other))):
                return False

        return True

    def refuse(self, job, path):
        """Why a place may not be offered ("" = it may). Never a whole AppData / home / launcher / drive folder, our own backups, another game's folder."""
        if path in (Path(path.anchor), drive_of(path, self.platform)) or any(below(b, path) is not None for b in self.broad + self.launcher + self.ours) or any(below(path, o) for o in self.ours):
            return "too broad"

        if self.port_folders is None:
            self.port_folders = {split(str(folder))[1] for install, _ in self.quiver_ports() for folder in install.parents}

        if split(str(path))[1] in self.port_folders:        # Ports/N64: a folder full of ports
            return "too broad"

        whole, first = all(p["name"].startswith("zEmu_") for p in job["places"]), job["places"][0]
        real = Path(os.path.realpath(path))                 # a link to the folder of another game is that folder
        users = self.users(path) + (self.users(real) if split(str(real))[1] != split(str(path))[1] else [])

        for other in users:
            emulator = other["name"].startswith("zEmu_")
            exact = split(str(other["path"]))[1] in (split(str(path))[1], split(str(real))[1])

            if any(self.same_game(mine, other, path) for mine in job["places"]):
                continue

            if whole and not (emulator and exact):
                continue                                    # a copy of a whole emulator holds its games

            if emulator and not whole and not (exact and first["kind"] == "save" and not first["entry"].get("Include")):
                continue                                    # the same from the other side; but not the saves of every game for one of them

            if first["kind"] == "many" and other["kind"] in ("step", "folders"):
                continue                                    # a linked copy inside an emulator's folder is normal

            if all(self.share(mine, other, path) for mine in job["places"]):
                continue                                    # these share a folder on purpose

            return f'it is the folder of "{other["name"]}"'

        return ""

    # ---- where can it be?
    def prepare(self):
        """The folder names worth knowing: under what is left of the old paths, the Quiver library, around your other games."""
        def left_of(jobs):
            for job in jobs:
                parent = self.parent_of(job["path"])

                if parent == Path(job["path"].anchor):      # a drive: its folders and what is directly in them, no deeper
                    self.index.add(parent, 2 if self.platform == "Windows" else 1)
                elif parent:
                    wide = parent.name == "compatdata" or any(below(b, parent) is not None for b in self.broad)
                    self.index.add(parent, 2 if parent == self.broad[0] else 1 if wide else 3)

        left_of(self.jobs)

        if self.library:
            self.index.add(self.library, 3)

        self.around, count = {}, {}

        for place in self.here:
            drive = drive_of(place["path"], self.platform)

            for folder in place["path"].parents:
                if below(folder, drive) and not any(below(b, folder) is not None for b in self.broad) and not any(below(folder, o) is not None for o in self.ours):
                    self.around.setdefault(key_of(folder), folder)
                    count[key_of(folder)] = count.get(key_of(folder), 0) + 1

        self.around = [self.around[key] for key in sorted(count, key=lambda f: -count[f])]                  # the folders that hold the most games first

        for folder in self.around:
            self.index.add(folder, 1)

        left_of(self.programs_gone)

    def prepare_more(self):
        """For what was not found near by: one level deeper around your other games, next to where it was, and the top of the drives they are on."""
        for job in self.jobs:
            beside = None if job["found"] else (self.parent_of(job["path"]) or job["path"]).parent

            if beside and below(beside, drive_of(job["path"], self.platform)) and not any(below(b, beside) is not None for b in self.broad):
                self.index.add(beside, 3)

        for folder in self.around:
            self.index.add(folder, 2)

        for drive in {str(drive_of(p["path"], self.platform)) for p in self.here} if self.platform == "Windows" else ():
            self.index.add(Path(drive), 2)

    def parent_of(self, path):
        """The deepest folder of the old path that still exists, or None."""
        if str(path) not in self.left:
            self.left[str(path)] = next((p for p in path.parents if self.is_there(p) and p.is_dir() and not self.remade(p)), None)

        return self.left[str(path)]

    def candidates(self, path, names=()):
        """[(order, path, why)]. names: what the game is called."""
        parts, last, found = path.parts, last_telling(path), []
        last = max(last, len(parts) - 1 if telling(parts[-1]) else 0)                    # Dr.Mario is a folder, not a file
        names = [re.sub(r"^(yRecomp_|Switch - |zEmu_)", "", name) for name in names]
        called = lambda part: any(squash(n) and squash(n) == squash(part) or self.alike(n, part) for n in names)
        own = next((n for n in range(last, 0, -1) if called(parts[n])), 0)                # the folder that is called like the game

        for old, new, name in self.rules:
            rest = below(path, old)

            if rest is not None:
                found.append(((0,), new.joinpath(*rest), f"moved like {name}"))

        for start in range(1, last + 1):                    # the longest end of the old path that exists somewhere else
            for folder in self.index.where.get(parts[start].lower(), []):
                other = own and start > own and not any(called(part) for part in folder.parts)
                found.append(((1, start), folder.joinpath(*parts[start + 1:]), f"it was in {parts[own]}, this is in {folder.parent.name}: is that the same game?" if other else ""))

        for drive in [d for d, on in self.connected.items() if on and self.platform == "Windows"] if last else []:
            found.append(((1, 0), Path(drive).joinpath(*parts[1:]), ""))                 # the same path on another drive

        parent = self.parent_of(path)

        if parent:                                          # the folder was renamed (a new version, a new number)
            missing, rest = parts[len(parent.parts)], parts[len(parent.parts) + 1:]

            for child, _ in self.index.children(parent):
                a, b = squash(child.name), squash(missing)

                if a and b and (shape(child.name) == shape(missing) or a == b or (min(len(a), len(b)) > 2 and (a.startswith(b) or b.startswith(a)))
                                or self.alike(child.name, missing)):
                    found.append(((3,), child.joinpath(*rest), "" if a == b else f"the folder is called {child.name} now: is that the same game?"))

        return found

    def alike(self, a, b):
        """quiver.alike, after a quick look whether it can be."""
        mine, other = self.words(a), self.words(b)
        return (mine <= other or other <= mine) and self.quiver.alike(a, b)

    def quiver_ports(self):
        """[(folder, name)] of the Quiver library, read once."""
        if self.ports is None:
            self.ports, self.by_word = [], {}

            for install in self.quiver.ports(self.library) if self.library else []:
                try:
                    info = json.loads((install / "recomplauncher.json").read_text(encoding="utf-8"))
                    name = str(info.get("name") or "") if isinstance(info, dict) else ""
                except (OSError, ValueError):
                    name = ""

                self.ports.append((install, name or install.name.split("-")[0]))

                for word in self.words(self.ports[-1][1]) | {install.name.lower(), squash(self.ports[-1][1])}:
                    self.by_word.setdefault(word, []).append(self.ports[-1])

        return self.ports

    def ports_like(self, names, folders=()):
        """The ports with one of these names (words of the name: MarioKart64 = Mario Kart 64), or in a folder that is called so."""
        self.quiver_ports()
        keys = {key for name in names for key in self.words(name) | {squash(name)}} | set(folders)
        near = {id(port): port for key in sorted(keys) for port in self.by_word.get(key, [])}
        return [(install, name) for install, name in near.values() if install.name.lower() in folders
                or any(foreign(n) == foreign(name) and (squash(n) == squash(name) or self.alike(n, name)) for n in names)]

    def from_quiver(self, job):
        """What the Quiver library says about a port of this game (its own list of save places)."""
        found, old = [], {part.lower() for part in job["path"].parts[1:] if telling(part)}

        for install, _ in self.ports_like({re.sub(r"^(yRecomp_|Switch - )", "", p["name"]) for p in job["places"]}, old):
            if self.limit.ok():
                try:
                    found += [((2,), place, "") for place, exists, _ in self.quiver.describe(self.library, install, self.platform)["places"] if exists]
                except Exception as problem:                # one port with a damaged list of its own must not stop the others
                    self.sm.plog.info("MOVED    %s: its list of save places cannot be read (%s)", install, problem)

        return found

    def look(self, job):
        """Fills in job["found"], the places that may be offered, the best first; else job["why"]: what was seen and not offered."""
        found, seen, first, last = [], {key_of(job["path"])}, job["places"][0], last_telling(job["path"])
        job["found"], job["why"] = [], ""

        def consider(options):
            tried = 0

            for order, path, why in sorted(options, key=lambda o: o[0]):
                if key_of(path) in seen or tried >= 30 or not self.limit.ok() or not self.is_there(path):
                    continue

                seen.add(key_of(path))
                bar = self.refuse(job, path)
                fit = None if bar else self.fits_job(job, path)
                tried += not bar

                if fit:
                    user = next(iter(self.at.get(split(str(path))[1], [])), None)
                    same = user and any(self.same_name(mine, user) or user["was"] is not None or mine["entry"].get("Include") for mine in job["places"])
                    extra = [x for x in (why, f'also the save folder of "{user["name"]}"' + ("" if same else ": is that the same game?") if user else "") if x]
                    found.append(dict(fit, path=path, order=order, text=fit["text"] + (f"   ({'; '.join(extra)})" if extra else "")))
                elif not job["why"] and bar != "too broad" and order < (3,) and self.limit.ok():
                    job["why"] = f"not offered: {path}, {bar or self.cannot.get(key_of(path)) or self.no_backup(first) or 'its files do not look like the last backup'}"

        if self.limit.ok():
            consider(self.candidates(job["path"], [p["name"] for p in job["places"]]))

        if not any(f["order"] < (3,) for f in found) and first["kind"] in ("save", "step") and self.limit.ok():
            consider(self.from_quiver(job))                 # reads every save backup of Quiver: only when it is needed

        found.sort(key=lambda f: (f["older"], f["order"], -f["score"], -f["newest"]))
        job["found"] = found[:6]

        if not found and not self.limit.ok():
            job["why"] = "not looked at any more (see below)"
        elif not found and not job["why"] and first["kind"] == "save" and not self.backup_files(first):
            job["why"] = self.no_backup(first) or "there is no backup to compare a new place with"
        elif not found and not job["why"] and last and last < len(job["path"].parts) - 1:
            rest = Path(*job["path"].parts[last + 1:])
            empty = next((f for f in self.index.where.get(job["path"].parts[last].lower(), []) if not touch(f, job["path"]) and not there(f / rest)), None)
            job["why"] = f"there is a folder {empty}, but no {rest} in it: does the game keep its saves somewhere else now?" if empty else ""

    def again(self, job):
        """After an answer: what moved the same way comes first, and what is taken now is not offered any more."""
        kept = [f for f in job["found"] if not self.refuse(job, f["path"])]

        if not kept or below(job["path"], self.rules[0][0]) is not None:
            self.look(job)

            if job["found"]:
                return

        job["found"] = kept                                 # also when the search ran into its limit just now

    def learn(self, job, new):
        """You said where one went: what is the same at the end of both paths stays, the part before it is where everything went."""
        old, new = job["path"], Path(new)
        same = 0

        while same < min(len(old.parts), len(new.parts)) - 1 and os.path.normcase(old.parts[-1 - same]) == os.path.normcase(new.parts[-1 - same]):
            same += 1

        a, b = Path(*old.parts[:len(old.parts) - same]), Path(*new.parts[:len(new.parts) - same])
        self.rules.insert(0, (a, b, job["places"][0]["name"]))
        self.limit.more(2)

        for folder in (b, b.parent):                        # the new home of the others
            if folder != Path(folder.anchor) and folder not in self.broad:
                self.index.add(folder, 2)

        self.uses([dict(p, path=new, was=old) for p in job["places"]])

    # ---- Steam
    def steam(self):
        """The Steam shortcuts (profile logged in last) whose program is gone: jobs with "name" and "managed"."""
        try:
            import steamsetup
            files = steamsetup.current_profile_files(steamsetup.shortcut_files(self.sm, self.platform))
        except Exception:
            return []

        found = []

        for file in files:
            try:
                _, shortcuts = steamsetup.field(steamsetup.parse_vdf(Path(file).read_bytes()), "shortcuts")
            except (OSError, ValueError, IndexError):
                continue

            for kind, _, fields in (shortcuts[2] if shortcuts else []):
                if kind != 0x00:
                    continue

                exe, options, managed = steamsetup.get_text(fields, "Exe"), steamsetup.get_text(fields, "LaunchOptions"), False

                if "savemanager.py" in options and " -- " in options:                    # our launch line: the game comes after it
                    tail = options.split(" -- ", 1)[1].strip()
                    managed = not tail.lower().startswith("%command%")
                    exe = tail if managed else exe

                word = re.match(r'^\s*"([^"]+)"', exe) or (re.match(r"^\s*(\S+)", exe) if managed else re.match(r"^\s*(.+?)\s*$", exe))
                path = Path(word.group(1)) if word else None

                if path and path.is_absolute() and not self.is_there(path) and self.connected[str(drive_of(path, self.platform))]:
                    found.append({"name": steamsetup.get_text(fields, "AppName") or path.stem, "path": path, "managed": managed, "new": None})

        return found

    def find_program(self, job):
        old = job["path"]
        options = self.candidates(old, [job["name"]]) + [((2,), install / old.name, "") for install, _ in self.ports_like({job["name"]})]
        found = [(p, "" if o == (0,) else why) for o, p, why in sorted(options, key=lambda o: (o[2] != "" and o[0] != (0,), o[0]))
                 if key_of(p) != key_of(old) and self.is_there(p) and p.is_file()]

        if not found and self.is_there(old.parent):         # Eden-v0.0.3.AppImage became Eden-v0.0.4.AppImage
            try:
                alike = [p for p in old.parent.iterdir() if shape(p.name) == shape(old.name) and p.is_file()]
                found = [(p, "") for p in sorted(alike, key=lambda p: -p.stat().st_mtime)]
            except OSError:
                pass

        job["new"], job["note"] = found[0] if found else (None, "")

    def start(self):
        self.programs_gone = self.steam()

        if self.jobs or self.programs_gone:
            self.prepare()

        for job in self.jobs:
            self.look(job)

        missing = [j for j in self.jobs if not j["found"]]

        if missing:
            self.prepare_more()

            for job in missing:
                self.look(job)

        self.unsure += sum(1 for j in self.jobs if not j["sure"] and not j["found"] and not j["away"] and not j["back"])
        self.jobs = [j for j in self.jobs if j["found"] or j["sure"] and not j["back"]]  # not sure it was ever there: only with a place that fits


# ---------------------------------------------------------------- on the screen
def title_of(place):
    if place["kind"] in ("step", "folders"):
        return f"Keep in step: {place['name']} ({place['label']})"

    return place["name"] + (f" ({place['label']})" if place["label"] else "")


def show(search, job, numbers=False):
    first = job["places"][0]
    last = search.known.last(first["name"]) if first["kind"] == "save" else None
    when = str((last or {"meta": {}})["meta"].get("last_backup") or "")[:16].replace("T", " ")
    print(f"\n   {title_of(first)}" + (f"   last backup {when}" if when else ""))
    print(f"      was:  {job['path']}")

    for place in job["places"][1:]:
        print(f"      also: {title_of(place)}")

    if job["back"]:
        print(f"      note: it was gone, and fetching or restoring a save made the folder again on {job['back'][:16].replace('T', ' ')}.\n"
              "            Do you play this game from there? Then leave this as it is.")

    if job["away"]:
        print(f"      note: {job['away']} is not connected now. If it comes back, leave this as it is.")

    for number, found in enumerate(job["found"], start=1):
        print(f"  {number}  {found['path']}\n         {found['text']}" if numbers else f"      now?  {found['path']}\n            {found['text']}")


def show_rest(search):
    lost, steam = [j for j in search.jobs if not j["found"] and not j["away"]], search.programs_gone
    away = [j for j in search.jobs if not j["found"] and j["away"]]

    for drive in sorted({j["away"] for j in away}):
        names = [title_of(j["places"][0]) for j in away if j["away"] == drive]
        print(f"\n {drive} is not connected now: {len(names)} save folder(s) are on it ({', '.join(names[:5])}{' ...' if len(names) > 5 else ''}).")

    if lost:
        print(f"\n Gone, and no new place was found: {len(lost)} (uninstalled? Then there is nothing to do; the backups stay)")

        for job in lost[:15]:
            print(f"   {title_of(job['places'][0])}:  {job['path']}" + (f"\n        {job['why']}" if job["why"] else ""))

        if len(lost) > 15:
            print(f"   ... and {len(lost) - 15} more")

    if steam:
        known = [j for j in steam if j["new"]]
        print(f"\n Steam shortcuts whose program is gone: {len(steam)}. They are not changed here.")

        for job in known:
            print(f"   {job['name']}{'   (the path is in LAUNCH OPTIONS, after the --)' if job['managed'] else ''}\n      was:  {job['path']}\n      now:  {job['new']}{'   (' + job['note'] + ')' if job['note'] else ''}")

        if known:
            print("   In Steam: right-click the game > Properties, and put the new place in Target and Start In (or in LAUNCH OPTIONS, where it says so).\n"
                  "   After that  python savemanager.py steamsetup  (main menu, O) checks the launch line of this program.")

        if len(known) < len(steam):
            rest = [j["name"] for j in steam if not j["new"]]
            print(f"   No new place found for: {', '.join(rest[:10])}" + (f" ... and {len(rest) - 10} more" if len(rest) > 10 else ""))

    if search.unsure:
        print(f"\n {search.unsure} other path(s) do not exist, and nothing shows for certain that they were ever used on this device: a game that is not played here is no moved game.")

    if search.known.nas_away:
        print(" The NAS is not reachable: what only the NAS knows was left out.")

    if search.limit.hit:
        print(f" The search stopped at its limit ({search.limit.hit}): not every place was looked at.")


# ---------------------------------------------------------------- the change
def spelled(sm, settings, old_text, new, platform):
    """The new path the way the old one was written: {Name} or %APPDATA% in front, the same slashes."""
    text, name = sm.portable_path(new, platform), re.match(r"^\{\w+\}", old_text)
    rest = below(new, sm.expand_path(name.group(0), settings, platform)) if name else None

    if rest:
        text = os.sep.join([name.group(0), *rest])

    return text.replace(os.sep, "/") if "/" in old_text and "\\" not in old_text else text


def put_in(data, place, text):
    """Changes one path in Games.json, only where it still says what it said when we looked."""
    if place["kind"] in ("step", "folders"):
        holders = [c for g in (data.get("Settings") or {}).get("StepGroups") or [] if isinstance(g, dict) and g.get("Name") == place["name"] for c in g.get("Copies") or []]
    else:
        games = [g for g in data.get("Games") or [] if isinstance(g, dict) and str(g.get("Name")) == place["name"]]
        holders = [one for g in games for one in (g["Locations"] if place["label"] and isinstance(g.get("Locations"), list) else [g])]

    for holder in holders:
        if holder.get(place["key"]) == place["text"]:
            holder[place["key"]] = text
            return True

    return False


def write(sm, search, picks):
    """All answers in one change of Games.json. Returns (the copy from before or None, the places changed, groups that will ask)."""
    changed, settings, platform = [], search.settings, search.platform

    def change(data):
        changed.clear()                                     # called once, but never count twice
        changed.extend((place, new) for place, new in picks if put_in(data, place, spelled(sm, settings, place["text"], new, platform)))
        return None if changed else False

    if not any(place["kind"] in ("step", "folders") for place, _ in picks):
        return sm.edit_games_json(change), changed, []

    with sm.save_turn("instep", 60) as mine:                # the watcher may not bring them in step between the two halves of this
        if not mine:
            print("Not done: another Game Save Manager is bringing the saves in step. Try again in a moment.")
            return None, [], []

        before = steps_now(sm, settings, platform)
        copy = sm.edit_games_json(change)
        return copy, changed, ask_again(sm, search, before, changed) if copy else []


def step_list(sm, settings, platform):
    """instep.groups, one entry at a time: a folder that cannot be read does not stop the others."""
    import instep
    found = []

    for group in settings.get("StepGroups") or []:
        try:
            found += instep.groups(sm, dict(settings, StepGroups=[group]), platform)
        except OSError as problem:
            sm.plog.info("MOVED    keep in step: %s", problem)

    return found


def steps_now(sm, settings, platform):
    """The groups that keep in step brought in step until now: those with two copies or more that exist."""
    return {g["name"] for g in step_list(sm, settings, platform) if sum(1 for c in g["copies"] if c["path"].exists()) > 1}


def ask_again(sm, search, before, changed):
    """
    Keep in step copies the one save that differs from the last common one over the others. That is wrong for a copy that comes back after
    the others went on without it, and for one that is older than the last time, or of which a part is: it would bring back an old save. For those the record
    of the last common save is forgotten, so keep in step asks which one goes on (instep: "not in step before and different").
    """
    import instep
    settings = sm.read_games_json()[0].get("Settings", {})
    new = {key_of(path) for place, path in changed if place["kind"] in ("step", "folders")}
    state, asks = instep.load_state(sm, search.known.device), []

    for group in step_list(sm, settings, search.platform):
        entry = (state.get("groups") or {}).get(group["name"]) or {}

        for copy in group["copies"] if entry.get("digest") else []:
            if key_of(copy["path"]) not in new and key_of(copy["path"].parent) not in new:
                continue

            try:
                seen, last = instep.look(sm, copy, group["exclude"]), datetime.fromisoformat(entry["when"]).timestamp()
                others = [instep.files_of(sm, c, group["exclude"]) for c in group["copies"] if c is not copy] if seen["digest"] not in (None, entry["digest"]) else []
                stale = any(n in other and f.stat().st_mtime <= last and sm.files_differ(f, other[n]) for other in others for n, f in seen["files"].items())
            except (OSError, KeyError, ValueError, TypeError):
                seen, last, stale = {"digest": "?", "newest": 0}, 0, True

            if seen["digest"] not in (None, entry["digest"]) and (group["name"] in before or stale or seen["newest"] <= last or not last):
                entry.pop("digest")
                asks.append(group["name"])
                break

    if asks:
        instep.save_state(sm, search.known.device, state)

    return asks


def fix(sm, config, search):
    """One question per folder that is gone. Nothing is written before the last answer."""
    picks, waiting, chosen = [], [j for j in search.jobs], set()

    while True:
        job = next((j for j in waiting if j["found"]), None)

        if job is None:
            break

        waiting.remove(job)
        show(search, job, numbers=True)
        asked = time.monotonic()
        pick = sm.ask("\n  Which one is it now? (number, Enter = leave it as it is): ").strip()
        found = job["found"][int(pick) - 1] if pick.isdecimal() and 1 <= int(pick) <= len(job["found"]) else None

        if found and found["older"] and sm.ask("  What is in it is OLDER than your last backup. The next backup would put it in the place of the newer one\n"
                                               "  (which stays in Versions; Restore brings it back). Use this folder all the same? [y/N]: ").strip().lower() != "y":
            found = None

        search.limit.more(0, time.monotonic() - asked)

        if not found:
            print("  Left as it is.")
            continue

        if found["older"]:
            chosen |= {place["name"] for place in job["places"] if place["kind"] == "save"}

        picks += [(place, found["path"]) for place in job["places"]]
        search.learn(job, found["path"])

        for other in waiting:                               # what moved the same way, and what is taken now
            search.again(other)

    search.jobs = [j for j in search.jobs if not any(p is q for q, _ in picks for p in j["places"])]

    if not picks:
        return 0

    copy, changed, asks = write(sm, search, picks)

    if copy is None:
        print("\nNothing was changed.")
        return 1

    print(f"\nGames.json: {len(changed)} path(s) changed (copy from before: {copy}).")

    for place, new in changed:
        sm.plog.info("MOVED    %s: %s -> %s", title_of(place), place["path"], new)

    if len(changed) < len(picks):
        print(f"{len(picks) - len(changed)} path(s) were changed by someone else meanwhile and left alone. Run it again.")

    print("No save and no backup was touched: the next backup reads the new place, and what was backed up before stays in Versions.")

    if asks:
        print(f"Keep in step will ask you which save goes on for: {', '.join(asks)} (More tools: Keep emulators and recomps in step).")

    fresh = sm.expand_games(sm.load_config(), search.platform)                           # the menu goes on with the new places
    config.clear()
    config.update(fresh)

    for game in config["Games"]:                            # 15.9.23: you said yes to the older save: that is the choice, it is not asked again
        if game["Name"] in chosen & {place["name"] for place, _ in changed}:
            sm.keep_this_save(game, config.get("Settings", {}), search.platform, search.known.device)

    return 0


def run(sm, config, platform, args):
    """python savemanager.py moved [--fix]"""
    data = sm.read_games_json()[0]
    print("\nLooking for save folders that are gone ...")
    search = Search(sm, data, data.get("Settings", {}), platform)
    search.start()
    found = [j for j in search.jobs if j["found"]]

    for job in search.programs_gone:
        search.find_program(job)

    sm.plog.info("MOVED    gone %d, with a new place %d, Steam programs gone %d%s", len(search.jobs), len(found), len(search.programs_gone),
                 f", stopped at {search.limit.hit}" if search.limit.hit else "")
    code = 0

    if not search.jobs and not search.programs_gone:
        print(" No save folder is known to be gone, but not everything could be looked at:" if search.known.nas_away or search.limit.hit
              else " Every save folder that was used on this device is still there.")
    elif found:
        print(f"\n {len(found)} of the {len(search.jobs)} folder(s) that are gone may be somewhere else now:")

        if getattr(args, "fix", False):
            code = fix(sm, config, search)

            for job in search.programs_gone:                # your answers may show where the programs went
                search.find_program(job) if not job["new"] else None
        else:
            for job in found:
                show(search, job)

            print("\n Nothing was changed.  python savemanager.py moved --fix  asks about each one.")

    show_rest(search)
    return code
