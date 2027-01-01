"""
15.3.0: Quiver Launcher's recomps and ports, checked against Games.json.

  python savemanager.py quiver           what is linked, what is missing, what points at an old place (changes nothing)
  python savemanager.py quiver --fix     the same, then asks about each change (add a game, set its program, move its save folder)

Where a port keeps its saves comes from the port itself: its recomplauncher.json ("saves", "start") and Quiver's own save backups
(<Quiver>/Saves/<app>/*.zip, quiver-save.json "places"). Only folders that exist are offered. Nothing is copied or deleted: a
changed save folder only changes where Game Save Manager looks (copy the save into a new port yourself, or use Restore after).
The Quiver folder: setting QuiverFolder, else "Quiver Launcher" at the top of a drive.
"""
import json, os, re, sys, zipfile
from pathlib import Path

NOISE = re.compile(r"trophy|pipelinecache|shader|\.ini$|\.toml$|\.cfg$|\.json$|keybind|input\.|settings|config|account\.uid|ebwebview", re.I)
SAVE_WORDS = re.compile(r"save|memory|card|profile|gamedata|udata|nand|_sd", re.I)
FILLER = {"recomp", "recompiled", "port", "pc", "native", "launcher", "project", "the", "of", "windows", "nativepcport", "and"}


# ---------------------------------------------------------------- where things are
def quiver_folder(settings, platform=None, games=()):
    """
    platform, games (the entries of Games.json), 16.0: on the Deck Quiver is a folder on a card (<card>/Quiver/Apps/Ports/<system>/<port>), and QuiverFolder, one setting for
    all devices, names the PC's. There the folder above "Ports" in a save place that is known already counts too, and Quiver at the top of a card.
    """
    wanted, windows = settings.get("QuiverFolder"), sys.platform.startswith("win") if platform is None else platform == "Windows"

    if windows:
        candidates = [wanted] if wanted else [f"{d}:\\Quiver Launcher" for d in "CDEFGHIJ"]
        return next((Path(c) for c in candidates if c and Path(c).is_dir()), None)

    key, home, candidates = "Source" + (platform or "SteamDeck"), Path.home(), [wanted]

    for game in games:
        above = re.match(r"(?i)(.+?)[\\/]ports[\\/][^\\/]+[\\/][^\\/]+", str(game.get(key) or ""))
        candidates += [os.path.expanduser(above[1])] if above else []

    cards = [p for top in ("/run/media", "/run/media/deck") for p in _folders(top)]
    candidates += [base / name for base in [home, *cards] for name in ("Quiver Launcher", "Quiver")]

    for folder in [Path(c) for c in candidates if c]:
        if folder.is_dir():
            return folder / "Apps" if not (folder / "Ports").is_dir() and (folder / "Apps" / "Ports").is_dir() else folder

    return None


def _folders(top):
    try:
        return sorted(p for p in Path(top).iterdir() if p.is_dir())
    except OSError:
        return []


def ports(root):
    """Installed ports: <Quiver>/Ports/<system>/<port>, <Quiver>/<Game-Port> and any folder with a recomplauncher.json or a
    .quiver-version (up to three levels down). Never inside a port."""
    root, found = Path(root), []

    def is_port(folder, depth):
        return ((folder / "recomplauncher.json").is_file() or (folder / ".quiver-version").is_file()
                or (depth == 1 and "-" in folder.name) or (depth == 3 and folder.parent.parent.name.lower() == "ports"))

    def look(folder, depth):
        try:
            children = [c for c in folder.iterdir() if c.is_dir()]
        except OSError:
            return

        for child in children:
            if child.name.lower() in ("saves", "emulators", "games") and depth == 1:
                continue
            if is_port(child, depth):
                found.append(child)
            elif depth < 3:
                look(child, depth + 1)

    look(root, 1)
    return sorted(found, key=lambda p: p.name.lower())


def homes():
    home = Path.home()
    roaming = Path(os.environ.get("APPDATA") or home / ".config")
    local = Path(os.environ.get("LOCALAPPDATA") or home / ".local" / "share")
    return home, roaming, local


def expand(template, install):
    """Every path a recomplauncher.json template may stand for ({data} differs per port: each likely place is tried)."""
    home, roaming, local = homes()
    places = {"{install}": [install], "{local}": [local], "{home}": [home], "{config}": [roaming],
              "{data}": [install, roaming, local, home / ".local" / "share"]}
    found = [template]

    for key, options in places.items():
        if any(key in t for t in found):
            found = [t.replace(key, str(o)) for t in found for o in options]

    out = []

    for text in found:
        path = Path(text.replace("/", os.sep))
        out.append(path.parent if "*" in path.name else path)       # quicksave_*.mcd: the folder that holds them

    return out


def saved_apps(root):
    """[(name of the app, its templates)] from Quiver's own newest save backup of each app. 16.4: read once for all ports; it was opened again for each of them."""
    saves, out = Path(root) / "Saves", []
    saves = Path(root).parent / "Saves" if not saves.is_dir() and Path(root).name.lower() == "apps" else saves      # 16.0: the Deck

    if not saves.is_dir():
        return out

    for app in saves.iterdir():
        zips = sorted(app.glob("*.zip")) if app.is_dir() else []

        if not zips:
            continue

        try:
            with zipfile.ZipFile(zips[-1]) as packed:
                info = json.loads(packed.read("quiver-save.json"))
        except (OSError, KeyError, ValueError, zipfile.BadZipFile):
            continue

        out.append((app.name, [p.get("template", "") for p in info.get("places", [])]))

    return out


def zip_places(root, install, name, apps=None):
    """Save places from Quiver's own newest save backup of this app (matched by its app/ files or its name). apps: saved_apps, when it was read already."""
    _, roaming, local = homes()
    out = []

    for app, templates in saved_apps(root) if apps is None else apps:
        here = sum(1 for t in templates if t.startswith("app/") and (install / t[4:]).exists())
        mine = here >= 2 or alike(app.split(" (")[0], name)          # one shared folder name ("etc") is not enough

        if not mine:
            continue

        for t in templates:
            head, _, rest = t.partition("/")
            base = {"app": install, "data": roaming, "localData": local}.get(head)

            if base is not None and rest and SAVE_WORDS.search(rest):     # Quiver also keeps launcher data: only what looks like a save
                out.append(base / rest.replace("/", os.sep))

    return out


TITLES_3DS = re.compile(r"(?i)^(.*[\\/]nintendo 3ds[\\/][0-9a-f]{32}[\\/][0-9a-f]{32}[\\/]title[\\/]00040000)(?:[\\/]([0-9a-f]{8})(?:[\\/]data(?:[\\/]00000001)?)?)?[\\/]*$")


def places_3ds(install):
    """16.4: [<title>/data/00000001] of a port of a 3DS game. Those keep the memory card of Citra in their own folder (user/sdmc/...), mostly without saying so."""
    found = []

    for above in ("", "*/"):
        for card in ("sdmc", "user/sdmc"):
            try:
                found += [p for p in Path(install).glob(f"{above}{card}/Nintendo 3DS/*/*/title/00040000/*/data/00000001") if p.is_dir() and TITLES_3DS.match(str(p))]
            except OSError:
                continue

    return sorted(set(found))


class Layout:
    """
    16.5: how the emulators of one system, and the recomps made with them, name the folder of a save: <base>/<title>[/<inner>]. The title holds the ID of the game, which is another one for
    each region, so the same title on both sides is the same game. below: where the base lies under a folder that is known; tails: where it lies in a port; exclude: what is not the save.
    """
    def __init__(self, system, base, title, inner="", below=(), tails=(), exclude=()):
        self.system, self.inner, self.below, self.tails, self.exclude = system, inner, below, tails or below, list(exclude)
        self.base_like, self.title_like = re.compile(f"(?i){base}"), re.compile(f"(?i){title}")
        self.unit_like = re.compile(f"(?i)({base})/({title})(?:/(.*))?")

    def unit_of(self, path):
        """(base, title, what follows) of a path as any device writes it, or None."""
        found = self.unit_like.fullmatch(str(path).replace("\\", "/").rstrip("/"))
        return (found[1], found[2], (found[3] or "").strip("/")) if found else None

    def titles(self, base):
        """[the title folders in a base that hold a save folder]"""
        try:
            return sorted(d for d in Path(base).iterdir() if self.title_like.fullmatch(d.name) and (d / self.inner).is_dir())
        except OSError:
            return []

    def bases(self, place, tails=None):
        """The bases at or below a folder that have a title in them. EmuDeck's folders are links with other names: the real path counts as well."""
        found = {}

        for pattern in ("", *(self.below if tails is None else tails)):
            try:
                for path in sorted(Path(place).glob(pattern)) if pattern else [Path(place)]:
                    if path.is_dir() and any(self.base_like.fullmatch(str(p).replace("\\", "/")) for p in (path, os.path.realpath(path))) and self.titles(path):
                        found.setdefault(os.path.normcase(os.path.realpath(path)), path)
            except (OSError, ValueError):
                continue

        return list(found.values())

    def in_port(self, install):
        return self.bases(install, [above + tail for above in ("", "*/", "*/*/") for tail in self.tails])


LAYOUTS = (
    Layout("3DS", r".*/nintendo 3ds/[0-9a-f]{32}/[0-9a-f]{32}/title/00040000", r"[0-9a-f]{8}", "data/00000001", ("Nintendo 3DS/*/*/title/00040000",), ("sdmc/Nintendo 3DS/*/*/title/00040000",)),
    Layout("PS3", r".*/dev_hdd0/home/[0-9]{8}/savedata", r"[A-Z]{4}[0-9]{5}[^/]*", "", ("savedata", "dev_hdd0/home/*/savedata"), ("dev_hdd0/home/*/savedata",)),
    Layout("PS4", r".*/savedata(?:/[0-9]+)?", r"CUSA[0-9]{5}", "", ("savedata", "[0-9]*", "savedata/[0-9]*"), ("savedata", "savedata/[0-9]*", "user/home/*/savedata"), ("sce_sys/*", "*/sce_sys/*")),
    Layout("PSP", r".*/psp/savedata", r"[A-Z]{4}[0-9]{5}[^/]*", "", ("SAVEDATA", "PSP/SAVEDATA"), ("PSP/SAVEDATA",)),
    Layout("Wii", r".*/title/00010000", r"[0-9a-f]{8}", "data", ("00010000", "title/00010000"), ("title/00010000",)),
    Layout("Wii U", r".*/save/00050000", r"[0-9a-f]{8}", "user", ("00050000", "save/00050000"), ("save/00050000", "mlc01/usr/save/00050000")),
    Layout("PS2", r".*", r"B[A-Z]S[CL][A-Z]{2}-[0-9]{5}[^/]*", "", ("mc[01]", "*.ps2"), ("mc[01]", "*.ps2", "memcards"), ("_pcsx2_*",)),      # a card that is a folder
)


# 16.6: RetroArch keeps all kinds of N64 save memory in one file of this size (Mupen64Plus-Next, ParaLLEl); a recomp has only the kind of its game, as the console wrote it.
# {form: (where in RetroArch's file, how long, are the four bytes of each word turned round?)}. Compared on a real save of Majora's Mask: the same text at the same place.
N64_FILE = 296960
FORMS = {"n64 eeprom 4": (0, 0x200, False), "n64 eeprom 16": (0, 0x800, False), "n64 sram": (0x20800, 0x8000, True), "n64 flash": (0x28800, 0x20000, True)}
N64_NAMES = {"mm": "The Legend of Zelda Majora's Mask", "bk": "Banjo-Kazooie"}      # N64Recomp names the save by the game: mm.n64.us.1.0.bin


def turned(data):
    """The four bytes of each word in the other order."""
    out = bytearray(len(data))

    for n in range(4):
        out[n::4] = data[3 - n::4]

    return bytes(out)


def out_of(form, data):
    """The save of a recomp that is inside RetroArch's file."""
    at, size, turn = FORMS[form]

    if len(data) != N64_FILE:
        raise OSError(f"RetroArch's N64 save has {len(data)} bytes, {N64_FILE} are right")

    return turned(data[at:at + size]) if turn else data[at:at + size]


def put_in(form, data, part):
    """RetroArch's file with this save in it; everything else in it stays."""
    at, size, turn = FORMS[form]

    if len(data) != N64_FILE or len(part) != size:
        raise OSError(f"this save does not fit in RetroArch's N64 save ({len(part)} bytes, {size} are right)")

    return data[:at] + (turned(part) if turn else part) + data[at + size:]


def layout_of(system):
    return next((one for one in LAYOUTS if one.system.lower() == str(system).lower()), None)


def too_broad(path, install, root):
    """A whole home / AppData / Quiver / port folder is never a save place (it would hold every other game too)."""
    home, roaming, local = homes()
    broad = [home, roaming, local, home / ".local" / "share", home / "Documents", Path(root), Path(install), Path(install).parent]
    try:
        p = Path(path).resolve()
        return any(p == b.resolve() or b.resolve().is_relative_to(p) for b in broad)
    except OSError:
        return True


def words(text):
    return {w for w in re.findall(r"[a-z0-9]+", re.sub(r"([a-z])([A-Z])", r"\1 \2", str(text)).lower()) if w not in FILLER}


def alike(a, b):
    """The same game by name: all the words of one are in the other, and the numbers are the same (MW2 is not MW4)."""
    wa, wb = words(a), words(b)
    numbers = lambda w: {x for x in w if x.isdigit()}
    return bool(wa and wb and (wa <= wb or wb <= wa) and numbers(wa) == numbers(wb) and len(wa | wb) > 1)


def newest(path):
    try:
        if path.is_file():
            return path.stat().st_mtime
        return max((f.stat().st_mtime for f in path.rglob("*") if f.is_file()), default=0)
    except OSError:
        return 0


def describe(root, install, platform=None, apps=None):
    """{name, install, exe, ids, places: [(path, exists, newest)] best first}. platform (16.0): a port for Linux has a program without .exe."""
    try:
        info = json.loads((install / "recomplauncher.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        info = {}

    name = info.get("name") or install.name.split("-")[0]
    program = (info.get("start") or {}).get("program") or []
    program = [program] if isinstance(program, str) else program
    exe = next((Path(p).stem for p in program if p.lower().endswith(".exe")), "")

    if not exe:
        exes = [e.stem for e in install.glob("*.exe") if not re.search(r"unins|setup|crash|install", e.stem, re.I)]
        exe = exes[0] if len(exes) == 1 else ""

    if not exe and platform not in (None, "Windows"):       # 16.0: it was empty, and the port counted as closed for ever
        exe = next((n for n in (str(p).replace("\\", "/").rsplit("/", 1)[-1] for p in program) if re.fullmatch(r"[\w .+-]+", n)), "")

    ids = {i.upper() for x in info.get("inputs") or [] for i in ((x.get("check") or {}).get("ids") or [])}
    candidates = [p for t in (info.get("saves") or []) for p in expand(t, install)] + zip_places(root, install, name, apps)
    places, seen = [], set()

    for path in candidates:
        key = str(path).lower()

        if key in seen or NOISE.search(path.name) or too_broad(path, install, root):
            continue

        seen.add(key)
        places.append((path, path.exists(), newest(path) if path.exists() else 0))

    if install.parent.name.lower() == "3ds" and not any(p[1] for p in places):      # 16.4
        places += [(path, True, newest(path)) for path in places_3ds(install) if str(path).lower() not in seen]
    elif layout_of(install.parent.name) and not any(p[1] for p in places):      # 16.5: the other systems; the folder of all its saves, as it has one for each slot
        places += [(path, True, newest(path)) for path in layout_of(install.parent.name).in_port(install) if str(path).lower() not in seen]

    places.sort(key=lambda p: (not p[1], not SAVE_WORDS.search(str(p[0])), -p[2]))
    return {"name": name, "install": install, "exe": exe, "ids": ids, "places": places}


# ---------------------------------------------------------------- against Games.json
def inside(path, folder):
    try:
        Path(path).resolve().relative_to(Path(folder).resolve())
        return True
    except (ValueError, OSError):
        return False


class Inside:
    """16.4: inside() for many questions in one go: each path is asked of the disk once. 129 ports against 340 games took a minute and a half. Keep it for one look only."""
    def __init__(self):
        self.keys = {}

    def key(self, path):
        text = str(path)

        if text not in self.keys:
            try:
                self.keys[text] = os.path.normcase(str(Path(path).resolve()))
            except (ValueError, OSError):
                self.keys[text] = None

        return self.keys[text]

    def __call__(self, path, folder):
        one, other = self.key(path), self.key(folder)
        return one is not None and other is not None and (one == other or one.startswith(other.rstrip(os.sep) + os.sep))


def check(sm, config, platform, root, go_on=None):
    """
    [(kind, port, entry name or None, text, change)] - change(data) edits Games.json, or None.
    go_on(number, of how many) (16.4): asked before each port; False ends the look there.
    """
    settings = config.get("Settings", {})
    key = "Source" if platform == "Windows" else "Source" + platform
    entries = [g for g in config["Games"] if g.get(key) or g.get("Source")]
    suffix = "" if platform == "Windows" else platform
    grouped = [(gr.get("Name", ""), [c.get("Path" + suffix) or c.get("Path", "") for c in gr.get("Copies", [])]) for gr in settings.get("StepGroups") or []]
    out, inside, apps, installs = [], Inside(), saved_apps(root), ports(root)

    for number, install in enumerate(installs, start=1):
        if go_on and not go_on(number, len(installs)):
            break

        port = describe(root, install, platform, apps)
        known = [p for p in port["places"] if p[1]]
        best = known[0][0] if known else None
        mine = [g for g in entries if inside(g.get(key) or g.get("Source"), install)
                or any(inside(g.get(key) or g.get("Source"), p[0]) or str(g.get(key) or g.get("Source")).lower() == str(p[0]).lower()
                       for p in port["places"])
                or (port["exe"] and str(g.get("Process", "")).lower() == port["exe"].lower())]
        group = next((n for n, paths in grouped if any(inside(p, install) for p in paths)), None)

        if group and not mine:
            out.append(("linked", port, None, f"kept in step with its emulator (group {group})", None))
            continue

        if not mine:
            twin = next((g for g in entries if g.get("SwitchTitleID", "").upper() in port["ids"] or alike(g["Name"].replace("yRecomp_", ""), port["name"])), None)

            old = Path(twin.get(key) or twin.get("Source")) if twin else None
            newer = bool(old and best and (not old.exists() or newest(best) > newest(old)))

            if twin and best and newer:                     # a newer port of a game: you played it after the old one
                out.append(("moved", port, twin["Name"], f"the same game as \"{twin['Name']}\" (saves in {old}), played here more "
                            f"recently: use this port's save folder {best} instead?", make_move(twin["Name"], key, best, port["exe"])))
            elif twin and best:
                out.append(("same", port, twin["Name"], f"the same game as \"{twin['Name']}\"? Its save there is newer than this "
                            f"port's ({best}): nothing offered", None))
            elif best:
                name = f"yRecomp_{port['name']}"
                out.append(("missing", port, None, f"not in Games.json; saves in {best}" + (f", program {port['exe']}" if port["exe"] else ""),
                            make_add(name, key, best, port["exe"])))
            else:
                out.append(("unplayed", port, None, "no save found yet (not played, or it saves somewhere this check does not know)", None))
            continue

        for g in mine:
            source = Path(g.get(key) or g.get("Source"))

            if best and not source.exists():
                out.append(("moved", port, g["Name"], f"its save folder {source} is gone; Quiver's port saves in {best}: use that?",
                            make_move(g["Name"], key, best, None)))
            elif port["exe"] and not g.get("Process"):
                out.append(("program", port, g["Name"], f"no program name: the PC watcher cannot see it. Set it to {port['exe']}?",
                            make_process(g["Name"], port["exe"])))
            else:
                out.append(("ok", port, g["Name"], f"saves in {source}" + (f", program {g.get('Process')}" if g.get("Process") else ""), None))

    return out


def make_add(name, key, path, exe):
    def change(data):
        if any(g["Name"] == name for g in data["Games"]):
            return False
        entry = {"Name": name, key: str(path), "Pinned": False, "Hidden": False, "Platform": "Recomp", "Favourite": False}
        if exe:
            entry["Process"] = exe
        data["Games"].append(entry)
    return change


def make_move(name, key, path, exe):
    def change(data):
        game = next((g for g in data["Games"] if g["Name"] == name), None)
        if game is None:
            return False
        game[key] = str(path)
        if exe:
            game["Process"] = exe
    return change


def make_process(name, exe):
    def change(data):
        game = next((g for g in data["Games"] if g["Name"] == name), None)
        if game is None or game.get("Process"):
            return False
        game["Process"] = exe
    return change


# ---------------------------------------------------------------- the command
LABEL = {"ok": "OK", "linked": "LINKED", "program": "NO PROGRAM", "moved": "MOVED?", "missing": "MISSING", "same": "SAME GAME?",
         "unplayed": "NOT PLAYED"}


def run(sm, config, platform, args):
    settings = config.get("Settings", {})
    root = Path(args.folder) if getattr(args, "folder", None) else quiver_folder(settings, platform, config.get("Games", []))

    if root is None or not root.is_dir():
        print("No Quiver Launcher folder found. Tell the program where it is:  quiver --folder \"D:\\Quiver Launcher\"  "
              "(or the setting QuiverFolder in Games.json).")
        return 1

    raw = sm.read_games_json()[0] if hasattr(sm, "read_games_json") else config
    results = check(sm, {"Settings": settings, "Games": raw.get("Games", [])}, platform, root)
    print(f"\nQuiver Launcher: {root}   ({len(results)} ports)\n")

    for kind in ("missing", "moved", "program", "same", "ok", "linked", "unplayed"):
        for _, port, entry, text, _ in [r for r in results if r[0] == kind]:
            print(f"  {LABEL[kind]:<11} {port['name'][:38]:<38} {entry or ''}")
            print(f"              {text}")

    todo = [r for r in results if r[4]]
    counts = {k: sum(1 for r in results if r[0] == k) for k in LABEL}
    print("\n  " + ", ".join(f"{LABEL[k].lower()}: {n}" for k, n in counts.items() if n))
    sm.plog.info("QUIVER   %s", ", ".join(f"{k} {n}" for k, n in counts.items() if n))

    if not todo:
        print("  Nothing to change.")
        return 0

    if not getattr(args, "fix", False):
        print(f"  {len(todo)} change(s) offered: run  quiver --fix  (asks about each one). Nothing was changed.")
        return 0

    done = 0

    for kind, port, entry, text, change in todo:
        answer = sm.ask(f"\n{LABEL[kind]}: {port['name']} - {text}\n  Change Games.json? [y/N]: ").strip().lower()

        if answer == "y":
            copy = sm.edit_games_json(change)

            if copy:
                done += 1
                sm.plog.info("QUIVER   %s: %s (%s)", LABEL[kind], port["name"], entry or "new entry")
                print(f"  Done (copy from before: {copy}).")

    print(f"\n{done} change(s) made to Games.json." + (" The PC watcher reads them by itself." if done else ""))
    return 0
