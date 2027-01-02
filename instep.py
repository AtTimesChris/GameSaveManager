"""
15.0.0: keeps the save folders of ONE game the same in several programs on this device (an emulator and a recomp, two
emulators, two installations of one emulator), so whichever you open carries on from the last one you played.

Settings in Games.json:
  "KeepInStep": true                         (default; false switches all of it off)
  "StepGroups": [ { "Name": "Xenoblade Chronicles 2",
                    "SwitchTitle": "0100E95004038000",        the Switch game that is backed up after a change (optional)
                    "Exclude": ["sce_sys/*"],                 files that belong to one program only (optional)
                    "PerFolder": true, "Skip": ["..."],       every sub folder is a game of its own (optional)
                    "Form": "...", "Card": true               in a copy: the save in another form (16.6, quiver.FORMS); with PerFolder, a PS2 memory card in one file (16.7)
                    "Copies": [ {"Name": "Lichii", "Path": "D:\\...", "Process": ["lichii"]},
                                {"Name": "XC2 Recomp", "Path": "D:\\...", "PathSteamDeck": "/home/..."} ] } ]
Path is a folder or one file. A copy without a path for this device does not count here. ProcessSteamDeck: what the program is called on that device, beside Process.
Games that are here in two programs and are not linked are found and proposed: linking.py.

The rules (State/<device>-instep.json remembers the save that was the same everywhere, "the base"):
  one copy changed since then        -> the others get it (what they had is kept in Backups/Keep in step)
  two copies changed differently     -> you are asked
  never in step yet and different    -> you are asked
  the changed one looks like a new game (less than half of what there was) -> you are asked
  a program of the group is open     -> left for the next time

16.0: one game can have several entries (the Switch title of the emulator, the recomp's own entry), and each entry has a backup of its own on the
NAS. They go together: see "every entry of a linked game goes together" at the end of this file.
"""
import hashlib, json, os, re, shutil, time
from datetime import datetime
from pathlib import Path

KEEP = 30                                                   # safety copies per game and program
PAST = 10                                                   # 16.0: so many states that were the same everywhere are remembered for each group (see line_goes_on)
WAIT = 180                                                  # 16.0: after a fetch the other device may still be sending the other entry: so long it is left to that one
TRIES = 12                                                  # 16.0: a step or a backup that keeps failing is left to the next play, Backup all and the sender after this
RIVALS = "another device saved both of them, and they are different there"


def state_file(sm, device):
    return sm.state_path("instep.json", device)


def load_state(sm, device):
    try:
        data = json.loads(state_file(sm, device).read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save_state(sm, device, state):
    state_file(sm, device).parent.mkdir(parents=True, exist_ok=True)
    sm.write_json_atomic(state_file(sm, device), state)


RYUJINX = re.compile(r"(?i)[\\/]bis[\\/]user[\\/]save[\\/]([0-9a-f]{16})[\\/]([01])$")
LISTS = {}                                                  # 16.0: {Ryujinx's save folder: (date of its own list, {title ID: its numbered folders})}


def ryujinx_now(sm, title, path):
    """
    16.0: Ryujinx gives a game another numbered folder after a reinstall. The place in a group is that number; Ryujinx's own list says which one it opens now. That one
    is meant, never the dead one: a save written there would be seen by nobody. Any other path is given back as it is.
    """
    number = RYUJINX.search(str(path)) if title else None

    if not number:
        return path

    base = path.parent.parent

    try:
        stamp = max(os.stat(base.parent.parent / "system" / "save" / "8000000000000000" / part / "imkvdb.arc").st_mtime_ns for part in ("0", "1")
                    if os.path.isfile(base.parent.parent / "system" / "save" / "8000000000000000" / part / "imkvdb.arc"))
    except (OSError, ValueError):
        return path                                         # there is no list to ask

    if LISTS.get(str(base), (None,))[0] != stamp:
        found = {}

        for folder, (owner, kind) in sorted((sm.ryujinx_index(base) or {}).items()):
            if kind in (1, 3):                              # a player's save; a save of the whole device
                found.setdefault(owner, []).append(folder.lower())

        LISTS[str(base)] = stamp, found

    listed = LISTS[str(base)][1].get(str(title).upper()) or []
    # Two folders of this game (two players): which one is meant is not known, so the path stays as it is
    return base / listed[0] / number[2] if len(listed) == 1 and number[1].lower() not in listed and (base / listed[0] / number[2]).is_dir() else path


def groups(sm, settings, platform):
    """The groups of this device: [{"name", "title", "exclude", "copies": [{"name", "path", "process"}]}]."""
    suffix = "" if platform == "Windows" else platform
    found, titles = [], None

    for group in settings.get("StepGroups") or []:
        if not isinstance(group, dict) or not group.get("Name") or group.get("Off"):
            continue

        copies = []

        for copy in group.get("Copies") or []:
            text = copy.get("Path" + suffix)

            if text:
                process = [n for key in dict.fromkeys(("Process", "Process" + suffix)) for n in ([copy[key]] if isinstance(copy.get(key), str) else copy.get(key) or [])]
                written = Path(sm.expand_path(text, settings, platform))
                place = ryujinx_now(sm, group.get("SwitchTitle"), written)
                copies.append({"name": str(copy.get("Name") or "copy"), "path": place, "process": process, **({"moved": True} if place != written else {}), **({"form": copy["Form"]} if copy.get("Form") else {}), **({"card": place} if copy.get("Card") and place.is_file() else {})})

        if group.get("PerFolder"):                          # e.g. one folder per 3DS title
            copies = [c for c in copies if c["path"].is_dir() or c.get("card") and on_card(sm, c["card"]) is not None]
            skip = {str(s).lower() for s in group.get("Skip") or []}
            names = sorted({name for c in copies for name in (on_card(sm, c["card"]) if c.get("card") else [d.name for d in c["path"].iterdir() if d.is_dir()]) if name.lower() not in skip})
            own = ["_pcsx2_*"] if any(c.get("card") for c in copies) else []      # 16.7: PCSX2's list of a folder card is no part of the save
            found += [{"name": f"{group['Name']} - {name}", "title": "", "exclude": list(group.get("Exclude") or []) + own,
                       "copies": [dict(c, path=c["path"] / name) for c in copies], "set": str(group["Name"])} for name in names] if len(copies) > 1 else []
            continue

        copies = [c for c in copies if c["path"].exists() or c["path"].parent.is_dir()]      # that program is not here

        if len(copies) > 1 and group.get("SwitchTitle"):    # 16.0: every emulator of this device can have that save open, whatever the group names (Ryujinx on the Deck)
            if titles is None:
                titles = {str(g["SwitchTitleID"]).upper(): g for g in sm.known_games(settings, platform) if g.get("SwitchTitleID")}

            game = titles.get(str(group["SwitchTitle"]).upper())
            spots = [p for p in [game.get("Source" + suffix)] + [c.get("path") for c in game.get("SwitchCopies") or []] if p] if game else []
            places = {path_key(p) for p in spots}

            for copy in copies:
                if path_key(copy["path"]) in places:
                    copy["others"] = [Path(p) for p in spots if path_key(p) != path_key(copy["path"])]      # the emulators' folders of this game that take turns by date
                    known = {plain(p) for p in copy["process"]}
                    copy["process"] += [p for p in sm.process_names(game) if plain(p) not in known]

        if len(copies) > 1:                                 # 16.0: the program in an entry of its own (the recomp's) can have that save open as well; the group named only its launcher
            for place, names in own_programs(sm, settings, platform):
                for copy in copies:
                    if place == path_key(copy["path"]) or place.startswith(path_key(copy["path"]) + os.sep):
                        known = {plain(p) for p in copy["process"]}
                        copy["process"] = copy["process"] + [p for p in names if plain(p) not in known]

            found.append({"name": str(group["Name"]), "title": str(group.get("SwitchTitle") or "").upper(),
                          "exclude": group.get("Exclude") or [], "copies": copies})

    # 16.4: one title of a set (3DS) that has a link of its own, with a recomp: that link keeps its emulators in step as well. Two links for the same folders would work against each other
    own = [path_key(c["path"]) for g in found if not g.get("set") for c in g["copies"]]

    def has_own(group):
        places = [path_key(c["path"]) for c in group["copies"]]
        return sum(any(key == place or key.startswith(place + os.sep) for key in own) for place in places) > 1

    return [g for g in found if not (g.get("set") and has_own(g))]


OWN = {"games": None, "found": []}                           # 16.0: own_programs, for one list of games


def own_programs(sm, settings, platform):
    """16.0: [(key of a save place, the program names)] of the ordinary entries that name their program."""
    games = sm.known_games(settings, platform)

    if OWN["games"] is not games:
        found = []

        for game in games:
            names = [] if game.get("SwitchTitleID") or game.get("SwitchOtherSaves") else sm.process_names(game)
            save_set = sm.get_save_set(game, settings, platform) if names else None
            found += [(path_key(path), names) for _, path in (save_set.locations if save_set else ())]

        OWN.update(games=games, found=found)

    return OWN["found"]


def plain(name):
    return str(name).strip().lower().removesuffix(".exe")


def path_key(path):
    return os.path.normcase(os.path.normpath(str(path)))


# ---------------------------------------------------------------- 16.7: a PS2 memory card in one file as a copy: each save on it against the folder of that name in a card that is a folder
CARDS = {}                                                  # {card: (its date and size, {save: {file: Path}})}: its files, read once for each state of the card
CARD_KEPT, KEEP_CARDS = {}, 10


def on_card(sm, card):
    """{save: {file: a copy of it in a temporary folder}} of a PS2 card in one file; None = it cannot be read now (said once in the log). Everything that reads a copy works on files."""
    import atexit, memcards, struct, tempfile
    stamp = None

    try:
        info = os.stat(card)
        stamp = info.st_mtime_ns, info.st_size

        if CARDS.get(str(card), (None,))[0] == stamp:
            return CARDS[str(card)][1]

        found, games = {}, memcards.Ps2Card(Path(card).read_bytes()).games()

        if "folder" not in CARD_KEPT:
            CARD_KEPT["folder"] = Path(tempfile.mkdtemp(prefix="gsm-card-"))
            atexit.register(shutil.rmtree, CARD_KEPT["folder"], True)

        here = Path(tempfile.mkdtemp(dir=CARD_KEPT["folder"]))

        for name, files in games.items():
            if any(re.search(r'[\\/:*?"<>|\x00-\x1f]|[. ]$', one) for one in (name, *files)):
                continue                                    # a name that no folder can have: that save stays where it is

            found[name] = {}

            for file, (data, when) in files.items():
                path = here / name / file
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)
                os.utime(path, (when or info.st_mtime,) * 2)
                found[name][file] = path
    except (OSError, ValueError, IndexError, KeyError, ArithmeticError, struct.error) as error:
        sm.plog.info("INSTEP   the memory card %s cannot be read: %s", Path(card).name, error)
        found = None

    CARDS[str(card)] = stamp, found
    return found


def write_card(sm, copy, files):
    """Puts one save on a PS2 card in one file. The whole card is kept first (Backups/Keep in step/Memory cards), and the new one takes its place in one go."""
    import memcards, struct
    card, name = Path(copy["card"]), copy["path"].name
    raw = card.read_bytes()

    try:
        made = memcards.Ps2Card(raw)
        made.put(name, {file: (path.read_bytes(), path.stat().st_mtime) for file, path in files.items()})      # raises before anything is written
    except (ValueError, IndexError, KeyError, struct.error) as error:
        raise OSError(f"{card.name} cannot be changed ({error})")

    if CARD_KEPT.get(str(card)) != (len(raw), hashlib.sha256(raw).hexdigest()):
        folder = sm.SCRIPT_DIR / "Backups" / "Keep in step" / "Memory cards"
        folder.mkdir(parents=True, exist_ok=True)
        kept, number = folder / f"{datetime.now():%Y-%m-%d__%H-%M-%S}__{card.name}", 1

        while kept.exists():
            number += 1
            kept = folder / f"{datetime.now():%Y-%m-%d__%H-%M-%S}-{number}__{card.name}"

        kept.write_bytes(raw)

        if kept.read_bytes() != raw:
            raise OSError(f"the safety copy of {card.name} is not the same")

        for old in sorted(folder.glob("*__" + card.name))[:-KEEP_CARDS]:
            old.unlink(missing_ok=True)

    if card.read_bytes() != raw:
        raise OSError(f"{card.name} was changed just now")

    half = card.with_name(f"{card.name}.{os.urandom(3).hex()}{sm.COPY_TEMP}")

    try:
        half.write_bytes(made.image())
        sm.copy_atomic(half, card)
    finally:
        half.unlink(missing_ok=True)

    CARDS.pop(str(card), None)
    CARD_KEPT[str(card)] = len(raw), hashlib.sha256(made.image()).hexdigest()      # the next save of this step: that state is ours, the one from before is kept


def files_of(sm, copy, exclude):
    if copy.get("card"):                                    # 16.7
        found = on_card(sm, copy["card"])

        if found is None:
            raise OSError(f"the memory card {copy['card'].name} cannot be read now")

        return {name: path for name, path in found.get(copy["path"].name, {}).items() if sm.is_wanted(name, [], exclude)}

    if copy["path"].is_file():
        return {"": copy["path"]}

    return sm.list_files(copy["path"], [], exclude) if copy["path"].is_dir() else {}


def look(sm, copy, exclude):
    """One copy as it is now: its files, a fingerprint of their contents (None = no save), how much is in it."""
    files, digest, used = files_of(sm, copy, exclude), hashlib.sha256(), 0
    newest = 0

    for name in sorted(files):
        data = contents(files[name], copy.get("form"))
        digest.update(name.encode("utf-8") + b"\0" + hashlib.sha256(data).digest())
        used += len(data) - data.count(0) - data.count(255)
        newest = max(newest, files[name].stat().st_mtime)

    return {"files": files, "digest": digest.hexdigest() if files and used else None, "used": used, "newest": newest}


def contents(path, form=None):
    """16.6: what keep in step compares of a file. form (quiver.FORMS): the save lies inside a bigger file, in another order of bytes; only that part is compared."""
    data = path.read_bytes()

    if not form:
        return data

    import quiver
    if form not in quiver.FORMS:
        raise OSError(f"this version does not know the form '{form}'")

    return quiver.out_of(form, data)


def bring_form(sm, winner, copy, source):
    """16.6: a single file between two programs that write the same save in another form. The rest of the bigger file stays as it was."""
    import quiver
    part, target = contents(source, winner.get("form")), copy["path"]

    if copy.get("form"):
        if not target.is_file():
            raise OSError(f"{copy['name']} has no save of this game yet: save once in it, then it can be put in")

        part = quiver.put_in(copy["form"], target.read_bytes(), part)

    half = target.with_name(f"{target.name}.{os.urandom(3).hex()}{sm.COPY_TEMP}")

    try:
        half.write_bytes(part)
        shutil.copystat(source, half)
        sm.copy_atomic(half, target)
    finally:
        half.unlink(missing_ok=True)


def target_of(path, name):
    return path if name == "" else path / name


def decide(seen, base, came=()):
    """(what to do, name of the copy that wins, why) from {copy name: look()} and the base fingerprint. came (16.0): the copies whose save was fetched, see step_group."""
    real = {n: s for n, s in seen.items() if s["digest"]}

    if not real:
        return "nothing", None, ""

    kinds = {s["digest"] for s in real.values()}

    if len(kinds) == 1:
        name = next(iter(real))
        return ("same" if len(real) == len(seen) else "copy"), name, ""

    if base is None:
        return "ask", None, "these have not been in step before and are different"

    changed = {n: s for n, s in real.items() if s["digest"] != base}

    if len({s["digest"] for s in changed.values()}) > 1:
        return "ask", None, "played in more than one of them since they were the same"

    name = next(iter(changed))
    before = next((s for s in real.values() if s["digest"] == base), None)

    if before and name not in came and (changed[name]["used"] * 2 < before["used"] or len(changed[name]["files"]) * 2 < len(before["files"])):
        return "ask", None, f"the newer save ({name}) is less than half as big as the one before - a new game?"

    return "copy", name, ""


def keep_safe(sm, group, copy, files):
    """What a copy holds goes to Backups/Keep in step/<game>/<date>__<program> before it is replaced."""
    folder = sm.SCRIPT_DIR / "Backups" / "Keep in step" / sm.safe_name(group["name"])
    stamp, number = f"{datetime.now():%Y-%m-%d__%H-%M-%S}", 1
    place = folder / f"{stamp}__{sm.safe_name(copy['name'])}"

    while place.exists():
        number += 1
        place = folder / f"{stamp}-{number}__{sm.safe_name(copy['name'])}"

    for name, path in files.items():
        target = place / (name or path.name)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)

        if target.read_bytes() != path.read_bytes():
            raise OSError(f"the safety copy of {path} is not the same")

    old = sorted(d for d in folder.iterdir() if d.is_dir() and d.name.endswith("__" + sm.safe_name(copy["name"])))

    for extra in old[:-KEEP]:
        shutil.rmtree(extra, ignore_errors=True)

    return place


def bring(sm, group, winner, copy, seen, begins=lambda name, place: None):
    """Makes one copy the same as the winner: safety copy, files, check. Puts the old files back when the check fails. begins (16.0): told right before the first file changes."""
    source, old = seen[winner["name"]], seen[copy["name"]]

    # 15.9.32: a memory card that is one file here and a folder there: the old save was removed, and the new one could not be written
    if (source["files"].keys() == {""}) != copy["path"].is_file() and (old["files"] or copy["path"].is_dir()):
        raise OSError("one of the two saves is a single file and the other a folder")

    left_out = sm.left_out_in_the_way(lambda name: target_of(copy["path"], name), source["files"], old["files"]) if copy["path"].is_dir() else {}      # kept as well
    place = keep_safe(sm, group, copy, dict(old["files"], **left_out)) if old["files"] or left_out else None

    if copy.get("card"):                                    # 16.7: written whole or not at all, so there is nothing to put back
        begins(copy["name"], place)
        write_card(sm, copy, source["files"])

        if look(sm, copy, group["exclude"])["digest"] != source["digest"]:
            raise OSError("the save on the memory card is not the same as the original")

        return

    # One of the programs' folders may be chosen by date elsewhere (Switch emulators): the winner must look like the newest.
    touch = source["newest"] <= max([old["newest"]] + [sm.newest_time(place) for place in copy.get("others") or ()])      # 16.0: also newer than an emulator that the group does not name
    begins(copy["name"], place)

    def write(files, convert=False):
        for name in set(files_of(sm, copy, group["exclude"])) - set(files):
            target_of(copy["path"], name).unlink(missing_ok=True)

        for name, path in files.items():
            target = target_of(copy["path"], name)

            if name:                                        # 15.9.32: also when the old files are put back
                sm.make_room(target, copy["path"])

            bring_form(sm, winner, copy, path) if convert else sm.copy_atomic(path, target)

            if touch:
                os.utime(target)

        if copy["path"].is_dir():                           # 15.9.32: Windows keeps the capitals that a folder had
            sm.right_capitals(copy["path"], files)

    try:
        write(source["files"], winner.get("form") != copy.get("form"))

        if look(sm, copy, group["exclude"])["digest"] != source["digest"]:
            raise OSError("the copied save is not the same as the original")
    except OSError:                                         # 15.9.32: also when the copying itself fails
        if place:
            write({("" if copy["path"].is_file() else p.relative_to(place).as_posix()): p for p in place.rglob("*") if p.is_file()})

        raise


def open_programs(sm, group):
    unknown = [c["name"] for c in group["copies"] if not c["process"]]

    # 16.0: a copy whose program nobody knows counted as closed for ever. On the Deck it is written only when nothing at all is open there, and never on the desktop
    if unknown and group.get("of") and group["of"][1] != "Windows":
        import pcwatch, solving
        settings, platform = group["of"]
        seen = solving.something_runs(sm, {"Settings": settings, "Games": sm.known_games(settings, platform)}, platform)

        if seen or pcwatch.desktop_mode(pcwatch.proc_commands()):
            return [f"{unknown[0]}: its program is not known, and {seen or 'this is the desktop'}"]

    return [c["name"] for c in group["copies"] if c["process"] and sm.process_running_any(c["process"])]


def marks_of(files):
    return {name: hashlib.sha256(path.read_bytes()).hexdigest() for name, path in files.items()}


def half_written(files, came, place):
    """16.0: is every file of this copy one of the save that was being copied to it (came: marks_of), or one of the save from before (kept in `place`)? Then a power cut left it so, nobody played."""
    place = Path(place) if place else None

    for name, path in files.items():
        before = place / (name or path.name) if place else None

        if hashlib.sha256(path.read_bytes()).hexdigest() != came.get(name) and not (before and before.is_file() and before.read_bytes() == path.read_bytes()):
            return False

    return True


def step_group(sm, group, state, forced=None, preview=False, restored=None, device=None, fetched=None, rivals=False):
    """
    One game. Returns (what happened, name of the copy that won, why). restored (15.9.14): the copy that you just restored by hand.
    16.0: device = whose notes these are; fetched = the entry whose save was just fetched; rivals = the device that sent it also sent another save of
    this game under the other entry (rivals_of): then no copy wins by itself.
    """
    half = sm.half_copies(group["title"]) if group["title"] and not forced and not restored else {}

    if any(sm.is_half_copy(c["path"], half) for c in group["copies"]):      # 15.9.33: half of a save is no newer work: the emulators are made whole first
        return "nothing", None, ""

    seen = group["seen"] = {c["name"]: look(sm, c, group["exclude"]) for c in group["copies"]}      # "seen": for note_linked
    entry = state.setdefault("groups", {}).setdefault(group["name"], {})
    waiting = state.setdefault("waiting", {})
    note = todo_notes(sm, device, group["name"]) if device else {}

    for n, place in (note.get("half") or {}).items() if not forced else ():      # 16.0: a power cut stopped it between two files: that copy is not "played"
        one = seen.get(n)

        if one and one["digest"] != entry.get("digest") and note.get("from") in seen and half_written(one["files"], note.get("save") or {}, place):
            one["digest"], one["half"] = entry.get("digest"), True

    # 16.0: a new game that you confirmed on the other device: it was asked again here, where nobody played, and held the whole game back
    came = {n for n in entry_copies(sm, group, fetched)} if fetched else {n for n, s in seen.items() if s["digest"] and s["digest"] == note.get("came")}
    base = entry.get("digest")

    for copy in group["copies"]:                            # 16.0: a new folder of Ryujinx with another save in it was never in step with the others
        if copy.get("moved") and seen[copy["name"]]["digest"] not in (None, base) and (entry.get("at") or {}).get(copy["name"]) != str(copy["path"]):
            base = None

    what, name, why = decide(seen, base, came)

    if what in ("same", "copy") and seen[name].get("half") or what == "same" and any(s.get("half") for s in seen.values()):      # the others are the save from before again: the half one is made whole
        what, name = "copy", next(n for n, s in seen.items() if s["digest"] and not s.get("half"))

    differ = len({s["digest"] for s in seen.values() if s["digest"]}) > 1

    if what == "copy" and differ and (rivals or note.get("rivals") or (waiting.get(group["name"]) or {}).get("rivals")):
        what, name, why = "ask", None, RIVALS               # 16.0: and it stays so until you choose, or until they are the same

    if forced and seen.get(forced, {}).get("digest"):
        what, name, why = "copy", forced, "you chose it"

    if restored and what in ("copy", "ask") and seen[restored]["digest"]:       # 15.9.14: a newer save of a linked program took its place again
        what, name, why = "copy", restored, "you restored it"

    if what == "nothing" or preview:
        return what, name, why

    if what == "ask":
        if device:
            forget_todo(sm, device, group["name"])          # 16.0: your choice does the rest

        waiting[group["name"]] = {"why": why, "when": datetime.now().isoformat(timespec="seconds"), **({"rivals": True} if why == RIVALS else {}),
                                  "entries": [n for n, _ in group.get("entries") or ()],
                                  "copies": {n: {"newest": datetime.fromtimestamp(s["newest"]).isoformat(timespec="seconds"),
                                                 "files": len(s["files"]), "used": s["used"]} for n, s in seen.items() if s["digest"]}}
        return what, name, why

    if what == "copy":
        busy = open_programs(sm, group)

        if busy:
            if restored:                                    # they differ now by your own choice: you are asked later, no copy wins by itself
                entry.pop("digest", None)

            if device:                                      # 16.0: nobody did it afterwards; now the watcher, Sync all or the next backup does (finish)
                left_for_later(sm, device, group, "open", came=seen[name]["digest"] if name in came else None)

            return "open", name, ", ".join(busy)

        winner = next(c for c in group["copies"] if c["name"] == name)
        failed = []

        if device:                                          # 16.0: written before the first file, so that a power cut forgets neither the step nor the backups after it
            again = note if note.get("half") and not forced else {}
            note = write_todo(sm, device, group, {"stepped": False, "from": name, "half": {}, "of": fetched or again.get("of"), "send": bool(forced or again.get("send")), "save": marks_of(seen[name]["files"]), "came": seen[name]["digest"] if name in came else None,
                                                  "fetched": datetime.now().timestamp() if fetched else again.get("fetched")})

        def begins(one, place):
            if device:
                note["half"][one] = str(place) if place else ""
                write_todo(sm, device, group, note)

        for copy in group["copies"]:
            if copy["name"] == name or seen[copy["name"]]["digest"] == seen[name]["digest"] and not seen[copy["name"]].get("half"):
                continue

            started = sm.game_opened()                      # 16.0: a game that nobody knows, in the seconds since this command was started: the note stays, and the next one goes on

            if started:
                if restored:
                    entry.pop("digest", None)

                return "open", name, str(started)

            try:
                bring(sm, group, winner, copy, seen, begins)
            except OSError as error:
                failed.append(f"{copy['name']}: {error}")

        if failed:
            return "failed", name, "; ".join(failed)

    waiting.pop(group["name"], None)

    if group.get("entries") and (entry.get("digest") != seen[name]["digest"] or not entry.get("past")):      # 16.0: see line_goes_on
        entry["past"] = (entry.get("past") or [])[1 - PAST:] + [{"digest": seen[name]["digest"], "entries": digests_of(sm, group)}]

    entry.update(digest=seen[name]["digest"], when=datetime.now().isoformat(timespec="seconds"))
    entry["from"] = name
    moved = {c["name"]: str(c["path"]) for c in group["copies"] if c.get("moved")}

    if moved or entry.get("at"):
        entry["at"] = moved

    if device and what == "copy":
        save_state(sm, device, state)                       # 16.0: before the note says that it is done: a power cut between the two made the copies look played apart

    if device:                                              # 16.0: in step; what is left is the backup of each entry (finish)
        if what == "copy" and any(goes for _, goes in group.get("entries") or ()):
            write_todo(sm, device, group, dict(note, stepped=True, half={}, save={}))
        elif what == "copy" or note and not note.get("stepped"):
            if any(goes for _, goes in group.get("entries") or ()):
                write_todo(sm, device, group, dict(note, stepped=True, half={}, rivals=False))
            else:
                forget_todo(sm, device, group["name"])

    return what, name, why


def restored_copy(sm, group, folders):
    """15.9.14: the name of the copy that lies in one of these save folders (or holds it); None when there is none, or more than one."""
    for folder in folders:
        here = [c["name"] for c in group["copies"] if c["path"] == folder or folder in c["path"].parents or c["path"] in folder.parents]

        if here:
            return here[0] if len(here) == 1 else None

    return None


def step_all(sm, settings, platform, when="", preview=False, restored=(), fetched=None, rivals=()):
    """
    All groups. Returns [(group, what, winner, why)]; only a real change or a problem is logged. restored: folders you just restored by hand.
    fetched (16.0): the entry whose save was just fetched; rivals: the names of the groups for which that is no proof (rivals_of).
    """
    device = sm.get_device_name(settings, platform)
    state, before, results = load_state(sm, device), None, []
    before = json.dumps(state, sort_keys=True)
    here = with_entries(sm, groups(sm, settings, platform), settings, platform)
    waited = set(state.get("waiting") or {})              # 16.0

    if not preview:
        state["entries"] = {g["name"]: names for g in here for names in [[n for n, goes in g["entries"] if goes]] if len(names) > 1}      # 16.0: see holds

    for group in here:
        try:
            what, name, why = step_group(sm, group, state, preview=preview, restored=restored_copy(sm, group, restored), device=None if preview else device,
                                         fetched=fetched if any(n == fetched for n, _ in group["entries"]) else None, rivals=group["name"] in rivals)
        except OSError as error:
            what, name, why = "failed", None, str(error)

        results.append((group, what, name, why))

        if preview:
            continue

        if what == "copy":
            sm.log.info("In step: %s - the save of %s is now in: %s", group["name"], name,
                        ", ".join(c["name"] for c in group["copies"] if c["name"] != name))
            sm.plog.info("INSTEP   %s: %s -> the others (%s)", group["name"], name, when)
            sm.note_event(device, "linked", group["name"], name)      # 16.0
        elif what in ("ask", "open", "failed"):
            text = {"ask": "NEEDS YOU", "open": "waits, this is open", "failed": "could not be copied"}[what]
            sm.log.warning("In step: %s - %s: %s", group["name"], text, why)
            sm.plog.info("INSTEP   %s: %s: %s (%s)", group["name"], what, why, when)

            if what == "ask" and group["name"] not in waited:
                sm.note_event(device, "conflict", group["name"])      # 16.0

    for name in set(state.get("waiting", {})) - {g["name"] for g in here}:
        state["waiting"].pop(name)                          # the game or a program is gone

    for name in set(todo_notes(sm, device)) - {g["name"] for g in here} if not preview else ():
        forget_todo(sm, device, name)

    if not preview and json.dumps(state, sort_keys=True) != before:
        save_state(sm, device, state)

    if not preview:
        note_linked(sm, settings, platform, results)

    return results


def waiting(sm, device):
    return load_state(sm, device).get("waiting") or {}


def choose(sm, settings, platform, group_name, copy_name):
    """You chose the copy that goes to the others."""
    device = sm.get_device_name(settings, platform)
    group = next((g for g in with_entries(sm, groups(sm, settings, platform), settings, platform) if g["name"] == group_name), None)

    if group is None:
        return "That game is not on this device any more."

    with sm.save_turn("instep", 60) as mine:                # 15.1.0
        if not mine:
            return "Not done: another Game Save Manager is bringing the saves in step. Try again in a moment."

        state = load_state(sm, device)
        what, name, why = step_group(sm, group, state, forced=copy_name, device=device)
        save_state(sm, device, state)
        note_linked(sm, settings, platform, [(group, what, name, why)], whole=False)

    if what == "copy":                                      # 16.0: chosen for all its entries: their local backups are that save now, and they are sent (finish)
        chosen_for_all(sm, group, settings, platform, device)
        sm.note_event(device, "linked", group_name, copy_name)

    sm.plog.info("INSTEP   %s: chosen %s: %s %s", group_name, copy_name, what, why)
    return {"copy": sm.Said("kept", f"Done: {group_name} carries on from {copy_name} everywhere. The other save is kept in Backups\\Keep in step."),
            "open": f"Close this first, then choose again: {why}."}.get(what, f"Not done: {why or what}.")


def copies_of(sm, config, platform, name, facts=False):
    """
    16.0, for the panel and other screens: which copies of a game are on this device, are they linked, and are they in step? name: a game of the list or a linked game
    (StepGroups). Only reads this device: no NAS, no other device; nothing is judged here (no "older" or "newer").
      {"name", "group": the linked game or "", "linked": bool, "offered": it could be linked (linking.py found it), "state", "why", "copies": [...], "entries": its games of the list}
      state    same | different | ask (it waits for your choice) | later (a step is still to be made) | empty (no save) | single (one copy here) | none
      copies   [{"name", "path", "programs", "files", "newest" (seconds, 0 = no save), "print": 12 letters of the fingerprint, "" = no save, "facts"}]
    Two copies are in step when their prints are equal; prints are made of names and contents only, so they can be compared between devices too. facts=True: also how far each
    save is ("Hearts 9.5, Play time 12:30 h", "" = cannot be read): that reads the save, so ask it for one game at a time.
    """
    settings, device = config.get("Settings", {}), sm.get_device_name(config.get("Settings", {}), platform)
    game, on = sm.find_raw_game(config, name), settings.get("KeepInStep", True)
    here = with_entries(sm, groups(sm, settings, platform), settings, platform) if on else []
    group = next((g for g in here if g["name"] == name), None) or next((g for g in here if game and name in dict(g["entries"])), None)
    group = group or next(iter(sm.step_groups_of(settings, platform, game)), None) if game or group else None
    said = {"name": name, "group": group["name"] if group else "", "linked": bool(group), "offered": False, "state": "none", "why": "", "copies": [], "entries": []}
    exclude = group["exclude"] if group else []

    if group:
        places, said["entries"] = group["copies"], [n for n, _ in group.get("entries") or ()]
    else:
        import linking
        offer = next((o for o in linking.noted(sm, config, platform) if name == o["group"] or name in (o.get("entries") or ())), None)

        if offer:
            process = {a["copy"]: a.get("process") or [] for a in offer["adds"]}
            places = [{"name": c["name"], "path": Path(c["path"]), "process": process.get(c["name"], []), "form": c.get("form")} for c in offer["copies"]]
            said.update(offered=True, group=offer["group"], entries=list(offer.get("entries") or ()), why=offer["doubt"] or offer["why"])
            exclude = offer.get("exclude") or []
        else:
            save_set = sm.get_save_set(sm.newest_switch_copy(game, platform), settings, platform) if game else None
            places = [{"name": label or game.get("SwitchSourceEmulator") or sm.shown_name(game), "path": path, "process": sm.process_names(game)}
                      for label, path in (save_set.locations if save_set else ()) if path.exists()]
            said["entries"] = [game["Name"]] if game else []

    prints = []

    for place in places:
        try:
            seen = look(sm, place, exclude)
        except OSError:
            seen = {"files": {}, "digest": None, "newest": 0}

        far = ""

        if facts and seen["digest"]:
            try:
                import saveread
                files = readable(sm, place, seen["files"], places)
                about = {"Name": group["name"] if group else name, "SwitchTitleID": group["title"]} if group else game or {"Name": name}
                far = saveread.short(saveread.read_game(sm, about, files), 40)
            except Exception:                               # a save that cannot be read has no facts
                far = ""

        prints.append(seen["digest"])
        said["copies"].append({"name": place["name"], "path": str(place["path"]), "programs": list(place["process"]), "files": len(seen["files"]) if seen["digest"] else 0,
                               "newest": seen["newest"] if seen["digest"] else 0, "print": (seen["digest"] or "")[:12], "facts": far})

    if not places:
        return said

    note = todo_notes(sm, device, group["name"]) if group else {}
    waits = waiting(sm, device).get(group["name"]) if group else None

    if waits:
        said.update(state="ask", why=str(waits.get("why") or ""))
    elif not group and not said["offered"]:
        said["state"] = "single" if any(prints) else "empty"
    elif not any(prints):
        said["state"] = "empty"
    elif len(set(prints)) == 1:
        said["state"] = "same"
    else:
        later = note and not note.get("stepped")
        said.update(state="later" if later else "different", why=str(note.get("left") or "") if later else said["why"])

    return said


def readable(sm, copy, files, copies, same=False):
    """
    16.7: {name: Path} for the comparison. A save in another form (16.6: N64 in RetroArch's bigger file) is taken out of it and gets the name of the other copy: the whole files were
    compared, of other sizes and names, so it said "another game's save?" about the same game. same: single files get one name on all sides, for they are one game.
    """
    if set(files) != {""}:
        return files

    if not any(c.get("form") for c in copies):
        return {(copies[0] if same else copy)["path"].name: files[""]}

    import atexit, tempfile

    if "folder" not in CARD_KEPT:
        CARD_KEPT["folder"] = Path(tempfile.mkdtemp(prefix="gsm-card-"))
        atexit.register(shutil.rmtree, CARD_KEPT["folder"], True)

    name = next((c["path"].name for c in copies if not c.get("form")), copy["path"].name)
    path = Path(tempfile.mkdtemp(dir=CARD_KEPT["folder"])) / name
    path.write_bytes(contents(files[""], copy.get("form")))
    shutil.copystat(files[""], path)
    return {name: path}


def comparison(sm, settings, platform, group_name):
    """15.5.0: the copies of a group that waits for a choice, next to each other (lines; [] = cannot be shown)."""
    group = next((g for g in groups(sm, settings, platform) if g["name"] == group_name), None)
    copies = [c for c in (group or {}).get("copies", []) if c["path"].exists() or c.get("card")]

    if len(copies) < 2:
        return []

    exclude = list(settings.get("GlobalExclude", [])) + list(group["exclude"])

    try:
        files = [readable(sm, c, files_of(sm, c, exclude), group["copies"], same=True) for c in copies]
    except OSError:
        return []

    files = [f for f in files if f] if len(copies) > 2 else files
    game = {"Name": group_name, "SwitchTitleID": group["title"]}

    if len(copies) == 2:
        return sm.compare_lines(game, files[0], files[1], (copies[0]["name"], copies[1]["name"]))

    try:
        import saveread
        return [f"  {c['name']:<22}{saveread.short(saveread.read_game(sm, game, f)) or '(how far cannot be read)'}" for c, f in zip(copies, files)]
    except (ImportError, OSError):
        return []


def reason(sm, device, name, entry):
    """15.9.1 (TODO 292): why a game waits for a choice, from the notes: when its copies were last the same, which program saved when."""
    times = {copy: sm.record_time(info, "newest") for copy, info in (entry.get("copies") or {}).items()}
    known = [(copy, when) for copy, when in times.items() if when]
    before = (load_state(sm, device).get("groups") or {}).get(name) or {}
    same = sm.record_time(before, "when") if before.get("digest") else None
    why = str(entry.get("why") or "two different saves")
    text = why[0].upper() + why[1:] + (f" (last the same on {sm.day_text(same)})" if same else "")
    text += ": " + ", ".join(f"{copy} {sm.day_text(when)}" for copy, when in known) if known else ""
    return text + (f", {sm.apart_text(known[1][1] - known[0][1])} apart." if len(known) == 2 else ".")


def ask_waiting(sm, settings, platform, names=None):
    """Goes through the games that need a choice (typed numbers). names (16.0): only these."""
    import solving
    config = {"Settings": settings, "Games": sm.known_games(settings, platform)}

    for name, entry in sorted(waiting(sm, sm.get_device_name(settings, platform)).items()):
        if names is not None and name not in names:
            continue

        def pick():
            copies = list(entry.get("copies") or {})
            print("\n" + "\n".join(sm.why_lines(f"{name}: {reason(sm, sm.get_device_name(settings, platform), name, entry)}")).lstrip())
            print("\n".join([""] + comparison(sm, settings, platform, name) + [""]))

            for number, copy in enumerate(copies, start=1):
                info = entry["copies"][copy]
                print(f"  {number}  the save of {copy}   (newest file {info['newest'].replace('T', ' ')}, {info['files']} file(s))")

            answer = sm.ask("  Which one goes to the others? (Enter = later): ").strip()
            return copies[int(answer) - 1] if answer.isdigit() and 1 <= int(answer) <= len(copies) else None

        print("  " + solving.copies_on_screen(sm, config, platform, name, pick, solving.typed(sm)))      # 16.0: not while one of its programs is open


def run(sm, config, platform, args):
    """python savemanager.py instep [--preview] [--yes] [--link]"""
    settings = config.get("Settings", {})

    if getattr(args, "link", False):                        # 16.0
        import linking
        return linking.run(sm, config, platform)

    if not settings.get("KeepInStep", True):
        print("Keep in step is switched off (Settings: KeepInStep).")
        return 0

    if getattr(args, "finish", False):                      # 16.0: started by the watcher, seconds ago: right before a save is replaced it is asked again whether something is open
        import solving

        with solving.watch_games(sm, config, platform, ask=lambda: solving.something_runs(sm, config, platform)):
            done = finish(sm, config, platform, played=(), step=not getattr(args, "only_the_save", False))

        print(f"Linked games: {len(done)} backup(s) made.")
        return 0

    preview = getattr(args, "preview", False)

    if preview:
        results = step_all(sm, settings, platform, "by hand", True)
    else:
        with sm.save_turn("instep", 600) as mine:           # 15.1.0: the PC watcher may be at it
            if not mine:
                print("Another Game Save Manager is still bringing the saves in step. Try again in a moment.")
                return 1

            results = step_all(sm, settings, platform, "by hand")

    words = {"same": "in step", "copy": "would be copied from" if preview else "copied from", "nothing": "no save yet",
             "ask": "NEEDS YOU", "open": "waits, open now", "failed": "NOT copied"}
    print(f"\n  Keep in step: {len(results)} game(s) on this device" + ("  (preview, nothing was changed)" if preview else ""))

    for group, what, name, why in results:
        extra = f" {name}" if what == "copy" else f": {why}" if why else ""
        print(f"   {group['name'][:44]:<46}{words[what]}{extra}   [{', '.join(c['name'] for c in group['copies'])}]")

    if not results:
        print("   None set up here (Games.json: Settings > StepGroups).")

    if not preview and not getattr(args, "yes", False):
        ask_waiting(sm, settings, platform)
        import linking

        if linking.noted(sm, config, platform):             # 16.0: the last look found games that could be linked here
            linking.run(sm, config, platform, quiet_when_none=True)

    return 1 if any(what == "failed" for _, what, _, _ in results) else 0


# ---------------------------------------------------------------- 16.0: every entry of a linked game goes together
# An emulator's save and a recomp's save of one game are two entries of Games.json, each with a backup of its own on the NAS. A step brought the newest save
# into both folders here, but only the entry that was played (or fetched) had its backup made and sent. The other device then kept an old save in the other
# program, or played on it. Now:
#   - every step leaves a note (State/<device>-linked-<group>.todo) before its first file, and also when it could not be made; it goes when each entry is backed up (finish)
#   - after a play both entries are sent at once. After a fetch the other device mostly sends the other entry itself: three minutes later is looked again
#   - while the copies here wait for your choice, or one entry waits in NEEDS YOU, nothing of that game is sent or fetched by itself (holds)
#   - a NAS copy that is an earlier save of the same line is no second save (line_goes_on); two saves that another device made apart are asked (rivals_of)
# "The other devices" can be any number of them: nothing here counts to two.
def places_of(sm, settings, platform):
    """[(key of a save place, entry name, does another device have it too?)] of the ordinary entries here."""
    suffix = "" if platform == "Windows" else platform
    found = []

    for game in sm.known_games(settings, platform):
        if game.get("SwitchTitleID") or game.get("SwitchOtherSaves") or platform in game.get("SkipOn", []):
            continue

        save_set = sm.get_save_set(game, settings, platform)

        for path in sm.group_folders(game) or [path for _, path in (save_set.locations if save_set else ())]:      # 16.7: a PS3 game has several folders
            places = [game] + [one for one in game.get("Locations") or [] if isinstance(one, dict)]
            goes = any(key.startswith("Source") and key != "Source" + suffix and key[6:] in ("", "SteamDeck", "Linux") and value for one in places for key, value in one.items())
            found.append((path_key(path), game["Name"], goes))

    return found


def with_entries(sm, here, settings, platform):
    """
    Each group with its "entries": [(name, does it go along with the others?)]. The Switch title, and the entries whose save folder is a
    copy or lies in one. Not an entry that holds the copy among other games (all of RetroArch): that one goes when it is played, as always.
    """
    places = places_of(sm, settings, platform) if here else []
    titles = {}

    for game in sm.known_games(settings, platform) if here else ():
        if game.get("SwitchTitleID") and platform not in game.get("SkipOn", []):
            titles.setdefault(str(game["SwitchTitleID"]).upper(), []).append(game["Name"])

    for group in here:
        copies = [path_key(c["path"]) for c in group["copies"]]
        found = {name: True for name in titles.get(group["title"], ())} if group["title"] else {}

        for key, name, goes in places:
            if any(key == copy or key.startswith(copy + os.sep) for copy in copies):
                found[name] = goes or found.get(name, False)

        group["entries"], group["of"] = list(found.items()), (settings, platform)

    return here


def linked_entries(sm, game, settings, platform):
    """The other entries of the same game here that go along with this one, as they are now ([] = none, or this one is a whole emulator)."""
    names = []

    for group in with_entries(sm, sm.step_groups_of(settings, platform, game), settings, platform):
        if game["Name"] in dict(group["entries"]):
            names += [name for name, goes in group["entries"] if goes and name != game["Name"] and name not in names]

    return [sm.newest_switch_copy(g, platform) for name in names for g in sm.known_games(settings, platform) if g["Name"] == name]


def entry_copies(sm, group, name):
    """16.0: the names of the copies of this group that are the save of this entry."""
    settings, platform = group["of"]
    game = next((g for g in sm.known_games(settings, platform) if g["Name"] == name), None)
    save_set = sm.get_save_set(sm.newest_switch_copy(game, platform), settings, platform) if game else None
    places = {path_key(path) for _, path in save_set.locations} if save_set else set()
    return [c["name"] for c in group["copies"] if any(place == path_key(c["path"]) or place.startswith(path_key(c["path"]) + os.sep) for place in places)]


def came_digest(sm, group, name):
    """The fingerprint of the copy that this entry's save was just fetched into; None = it is no copy of the group."""
    return next((look(sm, c, group["exclude"])["digest"] for c in group["copies"] if c["name"] in entry_copies(sm, group, name)), None)


def digests_of(sm, group):
    """{entry: the fingerprint of its save as a backup of it would have it now}."""
    settings, platform = group["of"]
    by_name = {g["Name"]: g for g in sm.known_games(settings, platform)}
    return {name: sm.save_digest(sm.newest_switch_copy(by_name[name], platform), settings, platform) for name, goes in group["entries"] if goes and name in by_name}


# ---- the notes
def todo_file(sm, device, name):
    return sm.state_path(f"linked-{sm.safe_name(name)}.todo", device)


def todo_notes(sm, device, name=None):
    """{group: its note}; with a name the note of that group ({} = none)."""
    found = {}

    try:
        files = [todo_file(sm, device, name)] if name else sorted(sm.state_files("linked-*.todo", device))
    except OSError:
        files = []

    for file in files:
        try:
            data = json.loads(file.read_text(encoding="utf-8"))
            found[data["group"]] = data
        except (OSError, ValueError, KeyError, TypeError):
            continue

    return found.get(name, {}) if name else found


def write_todo(sm, device, group, note):
    """Never raises: without the note the step is made as always, and the backups follow at the next Backup all or Sync all."""
    note = dict(note, group=group["name"], entries=[name for name, goes in group.get("entries") or () if goes])

    try:
        todo_file(sm, device, group["name"]).parent.mkdir(parents=True, exist_ok=True)
        sm.write_json_atomic(todo_file(sm, device, group["name"]), note, ensure_ascii=False)
    except OSError as error:
        sm.plog.warning("INSTEP   %s: its note could not be written (%s)", group["name"], error)

    return note


def write_again(sm, device, note):
    return write_todo(sm, device, {"name": note["group"], "entries": [(name, True) for name in note.get("entries") or ()]}, note)


def forget_todo(sm, device, name):
    try:
        todo_file(sm, device, name).unlink(missing_ok=True)
    except OSError:
        pass


def left_for_later(sm, device, group, why, rivals=False, came=None):
    """A step that could not be made now. What an earlier note says (half a copy, rivals) stays in it. came: the fingerprint of a save that was fetched, not played."""
    note = todo_notes(sm, device, group["name"])
    write_todo(sm, device, group, dict(note, stepped=False, left=why, rivals=bool(rivals or note.get("rivals")), came=came or note.get("came")))


def pending(sm, device):
    """The entries whose save here only came from a step after a fetch, a moment ago: the device that sent the one mostly sends the other itself."""
    return {name for note in todo_notes(sm, device).values() if note.get("fetched") and not note.get("tries") for name in note.get("entries") or () if name != note.get("of")}


def due(sm, device, now):
    """{group: its note} of what can be done now."""
    return {name: note for name, note in todo_notes(sm, device).items() if not note.get("fetched") or not 0 <= now - note["fetched"] < WAIT}


# ---- what may go now
def holds(sm, device):
    """{entry: why nothing of it is sent or fetched by itself now}. Two small files of this device."""
    state, found = load_state(sm, device), {}

    for name, entry in (state.get("waiting") or {}).items():
        for one in entry.get("entries") or ():
            found[one] = f"the save folders of {name} on this device hold two different saves: choose first (NEEDS YOU)"

    if state.get("entries"):
        asks = sm.waiting_conflicts(device)
        chosen = set(sm.load_conflicts(device)) - set(asks)

        for names in state["entries"].values() if asks else ():
            waits = [n for n in names if n in asks]

            for one in names if waits else ():
                if one not in waits and one not in chosen:
                    found.setdefault(one, f"{waits[0]} is the same game and waits for your choice first (NEEDS YOU)")

    return found


def forget_choices(sm, device):
    """Keep in step is switched off, or has no games any more: nothing waits here for it, and it holds up nothing."""
    state = load_state(sm, device)

    if state.get("waiting") or state.get("entries"):
        save_state(sm, device, {**state, "waiting": {}, "entries": {}})


def in_one_line(sm, game, settings, platform):
    """
    For the record of a backup ("linked"): this game has more than one place on this device, and no two of them were played apart from each other. The device that fetches
    this save may bring it into its other programs without a question.
    """
    device = sm.get_device_name(settings, platform)
    state, found = load_state(sm, device), False

    for group in with_entries(sm, sm.step_groups_of(settings, platform, game), settings, platform):
        if game["Name"] not in dict(group["entries"]):
            continue

        what, _, _ = decide({c["name"]: look(sm, c, group["exclude"]) for c in group["copies"]}, (state.get("groups") or {}).get(group["name"], {}).get("digest"))

        if group["name"] in (state.get("waiting") or {}) or what not in ("same", "copy"):
            return False

        found = True

    return found


def rivals_of(sm, game, settings, platform, primary, record):
    """
    The names of the groups for which a save that is fetched now is no proof: the device that sent it does not say that its programs are linked, and the NAS copy of the
    other entry is its own work too, and another save. Then it was played in both programs apart, and nobody ever chose. Not when this save was made on top of the one that
    both entries had when they were last the same here.
    """
    device, sender = sm.get_device_name(settings, platform), record.get("last_device")

    if sender in (None, device) or record.get("linked"):
        return []

    found, state = [], load_state(sm, device)

    for group in with_entries(sm, sm.step_groups_of(settings, platform, game), settings, platform):
        if game["Name"] not in dict(group["entries"]):
            continue

        last = ((state.get("groups") or {}).get(group["name"], {}).get("past") or [{}])[-1].get("entries") or {}

        for name, _ in group["entries"]:
            folder = sm.game_dir(primary, name)
            other = sm.read_meta(folder) if name != game["Name"] else {}

            if other.get("last_device") != sender or not other.get("digest") or other["digest"] == record.get("digest"):
                continue

            if last.get(name) == other["digest"] and last.get(game["Name"]) == sm.get_base(device, game["Name"]) is not None:
                continue

            if not same_save(sm, sm.game_dir(primary, game["Name"]), folder, group["exclude"]):
                found.append(group["name"])
                break

    return found


def same_save(sm, one, two, exclude=()):
    """Do these two backups hold the same save (names and contents), whatever their records say?"""
    a, b = (sm.list_files(folder / "Current", [], list(exclude)) for folder in (one, two))
    return bool(a) and set(a) == set(b) and sm.folder_digest(a) == sm.folder_digest(b)


def only_left_out(sm, game, settings, platform, nas_game):
    """
    16.0: a file that belongs to one program (Exclude) is not brought into the other one. So after a fetch and a step the emulator's save here was the one on the NAS except for
    that file, which its emulator writes at every save on the other device; that was called "changed on both devices", at every play. True: nothing else differs, and that file
    here is still the one of the last backup or fetch: nobody played. Then the NAS copy is fetched.
    """
    groups_here = [g for g in sm.step_groups_of(settings, platform, game) if g["exclude"]]

    if not groups_here:
        return False

    save_set, exclude = sm.get_save_set(sm.newest_switch_copy(game, platform), settings, platform), list(settings.get("GlobalExclude", [])) + list(game.get("Exclude", []))
    here = save_set.files(game.get("Include", []), exclude) if save_set and not save_set.labelled else {}
    there = sm.list_files(nas_game / "Current", game.get("Include", []), exclude)
    _, fallback = sm.get_roots(settings, platform)
    own = sm.list_files(sm.game_dir(fallback, game["Name"]) / "Current", [], []) if fallback else {}

    for group in {tuple(g["exclude"]): g for g in groups_here}.values():      # 16.11: a memory card stands in a link for each of its games, all with the same rule: the whole card was read 13 times
        shared = [{n: p for n, p in files.items() if sm.is_wanted(n, [], group["exclude"])} for files in (here, there)]
        mine = {n: p for n, p in here.items() if n not in shared[0]}

        if shared[0] and shared[0].keys() == shared[1].keys() and (not own or all(n in own and not sm.files_differ(p, own[n]) for n, p in mine.items())) and all_the_same(sm, *shared):
            return True

    return False


def all_the_same(sm, here, there):
    """16.11: the same files in both (the names are the same)? What was written last here is looked at first, so two different saves are known after a file or two, not after the whole card."""
    names = sorted(here, key=lambda n: here[n].stat().st_mtime, reverse=True)
    differ = lambda n: sm.files_differ(here[n], there[n])
    return not any(map(differ, names[:4])) and not any(sm.several_at_a_time(differ, names[4:]))


def line_goes_on(sm, game, settings, platform, shared):
    """
    The NAS has another save of this entry than the one last in step, so it looks changed on both devices. But is it only an earlier save of the same line? Both entries of a
    linked game do not go up at one moment: the other device sent its copy of a save that this device had in both programs, and went on from. Sure only when that save was the
    same everywhere here, after the one last in step with the NAS (else somebody put an old save back on purpose), and nothing of the game waits for a choice.
    """
    device, name, digest = sm.get_device_name(settings, platform), game["Name"], shared.get("digest")
    base, state = sm.get_base(device, name), load_state(sm, device)

    if not digest or not base or digest == base or name not in {n for names in (state.get("entries") or {}).values() for n in names} or name in holds(sm, device):
        return False

    notes = sm.load_conflicts(device)

    for group, names in state["entries"].items():
        if name not in names:
            continue

        if any(isinstance(notes.get(n), dict) and (notes[n].get("keep") or "changed on both" not in str(notes[n].get("why")) and "both changed" not in str(notes[n].get("why")))
               for n in names if n in notes):
            return False

        past = [one.get("entries", {}).get(name) for one in (state.get("groups") or {}).get(group, {}).get("past") or ()]
        last = lambda one: max((i for i, d in enumerate(past) if d == one), default=-1)

        if 0 <= last(base) < last(digest):
            return True

    return False


# ---- the rest of a step
def chosen_for_all(sm, group, settings, platform, device):
    by_name = {g["Name"]: g for g in sm.known_games(settings, platform)}

    for name, goes in group["entries"]:
        if goes and name in by_name:
            try:
                game = sm.newest_switch_copy(by_name[name], platform)

                if sm.shrunk(device, name) and sm.save_digest(game, settings, platform) != sm.get_base(device, name):
                    sm.keep_this_save(game, settings, platform, device)      # 16.0: you have just answered that: it was asked a second time, and nothing was sent before
                    continue

                if sm.shrunk(device, name):                 # the save that is on the NAS
                    sm.note_conflict(device, name, None)

                sm.renew_local_backup(game, settings, platform, device)
            except Exception:
                sm.log.exception("%s: its local backup could not be brought up to date", name)


def finish(sm, config, platform, played=None, step=True, now=None):
    """
    What the steps left to do: a step that could not be made is made when nothing is open, then every entry whose save is not the backed-up one is backed up and sent.
    played: names of the games that were just played or backed up here: theirs go at once; of the others only what may go by now (WAIT). None = all at once (Sync all).
    step=False: an unknown program may be open, so nothing is written into a save folder. Returns the names of the backups it made. Never raises.
    """
    settings, done = config.get("Settings", {}), []
    device = sm.get_device_name(settings, platform)
    now = datetime.now().timestamp() if now is None else now
    notes = todo_notes(sm, device)

    if not notes:
        return done

    if not settings.get("KeepInStep", True) or not settings.get("StepGroups"):
        for name in notes:
            forget_todo(sm, device, name)

        return done

    if step and not all(note.get("stepped") for note in notes.values()):
        tried = {name: note.get("tries", 0) + 1 for name, note in notes.items() if not note.get("stepped")}
        sm.step_now(settings, platform, "what was left for later")
        notes = todo_notes(sm, device)

        for name in [n for n, note in notes.items() if not note.get("stepped") and n in tried]:      # open still, or it cannot be copied: not every five minutes for ever
            if tried[name] < TRIES:
                notes[name] = write_again(sm, device, dict(notes[name], tries=tried[name]))
            else:
                forget_todo(sm, device, name)
                notes.pop(name)

    ready = notes if played is None else {**{n: note for n, note in notes.items() if set(note.get("entries") or ()) & set(played)}, **due(sm, device, now)}
    by_name = {g["Name"]: g for g in sm.known_games(settings, platform)}
    solving, before = sm.own_part("solving"), sm.ONLY_THE_SAVE["on"]
    solving.only_the_save(sm, before or not step)

    try:
        for group, note in ready.items():
            left = away = False

            for name in note.get("entries") or () if note.get("stepped") else ():
                if name in by_name:
                    try:
                        said = finish_entry(sm, sm.newest_switch_copy(by_name[name], platform), settings, platform, device, note)
                        done += [name] if said == "made" else []
                        left, away = left or said == "later", away or said == "away"
                    except Exception:
                        sm.log.exception("%s: the backup of a linked game failed", name)
                        left = True

            if todo_notes(sm, device, group) != note or not note.get("stepped"):
                continue                                    # another step was made meanwhile: that note is a new one

            if away:                                        # the NAS does not answer: that is no try
                pass
            elif left and note.get("tries", 0) < TRIES:
                write_again(sm, device, dict(note, tries=note.get("tries", 0) + 1))
            else:
                forget_todo(sm, device, group)
    finally:
        solving.only_the_save(sm, before)

    if done:
        sm.plog.info("INSTEP   backed up with their linked game: %s", ", ".join(done))

    return done


def finish_entry(sm, game, settings, platform, device, note):
    """One entry after a step: "" = nothing to do, "made" = backed up, "later", "away" = when the NAS is there again."""
    primary, fallback = sm.get_roots(settings, platform)

    if game.get("SwitchCopies") and not sm.ONLY_THE_SAVE["on"] and not sm.process_running_any(sm.process_names(game)):
        sm.keep_copies_in_step(game, settings, platform, device)      # the step reached one emulator: the others of this device too

    name, digest, base = game["Name"], sm.save_digest(game, settings, platform), sm.get_base(device, game["Name"])
    own = sm.read_meta(sm.game_dir(fallback, name)).get("digest") if fallback else None

    if not digest or digest == base:
        return ""

    if digest == own and (not note.get("fetched") and not note.get("send") or sm.linked_hold(device, name)):
        return ""                                           # the backup is there: sending is the sender's work, and one that waits for a choice is not sent

    if (note.get("fetched") or note.get("send")) and not sm.linked_hold(device, name):
        if primary and not sm.holiday_mode(settings, platform) and not sm.reachable(primary):
            return "away" if note.get("fetched") else ""    # the save itself is safe: it is the backup of the entry that was fetched

        if primary and sm.reachable(primary):
            state, details = sm.analyze_for_pull(game, settings, platform, device, primary)

            if state == "uptodate":                         # the other device sent it too
                sm.set_base(device, name, details["remote_digest"])
                sm.note_conflict(device, name, None)
                sm.renew_local_backup(game, settings, platform, device, sm.read_meta(details["game_folder"]))
                return ""

            if state == "pull":
                return ""

            if state == "busy" or state == "conflict" and note.get("fetched") and not note.get("tries") and not sm.follow_line(game, settings, platform, device):
                return "later"                              # it may be on its way: asked only when it is still so at the next look

        sm.renew_local_backup(game, settings, platform, device)      # nobody played this one: hold_smaller has nothing to ask

    result, status = sm.post_game_backup(game, settings, platform, device)
    return "made" if result in ("backed_up", "unchanged") else "later" if result == "failed" else ""


def same_here(sm, game, settings, platform):
    """Do all places of this linked game on this device hold one save now?"""
    looks = [{look(sm, c, g["exclude"])["digest"] for c in g["copies"]} for g in sm.step_groups_of(settings, platform, game)]
    return bool(looks) and all(len(one) == 1 and None not in one for one in looks)


def settle_with(sm, game, side, settings, platform, device):
    """
    You chose a side for one entry of a linked game: that counts for its other entries too, when they hold the same two saves. What is not sure stays a question.
    side: "mine" (this device's save) or "nas".
    """
    primary, _ = sm.get_roots(settings, platform)

    if not primary or not sm.reachable(primary) or not sm.step_groups_of(settings, platform, game) or not same_here(sm, game, settings, platform):
        return

    for other in linked_entries(sm, game, settings, platform):
        name = other["Name"]

        try:
            state, details = sm.analyze_for_pull(other, settings, platform, device, primary, gate=False)
            remote, waits = details.get("remote_digest"), name in sm.waiting_conflicts(device)

            if state == "uptodate":
                sm.set_base(device, name, remote)
                sm.note_conflict(device, name, None)
                sm.renew_local_backup(other, settings, platform, device, sm.read_meta(details["game_folder"]))
            elif side == "mine" and remote and (state == "conflict" or waits):      # its NAS copy is the one you decided about, or (shrunk) the one last in step here
                if sm.shrunk(device, name) or same_save(sm, sm.game_dir(primary, game["Name"]), sm.game_dir(primary, name)):
                    sm.set_base(device, name, remote)
                    sm.keep_this_save(other, settings, platform, device)
            elif side == "nas" and state in ("conflict", "local_ahead") and remote == sm.get_base(device, name):
                chosen, there = (sm.read_meta(sm.game_dir(primary, n)) for n in (game["Name"], name))
                apart = there.get("last_device") == chosen.get("last_device") and rivals_of(sm, game, settings, platform, primary, chosen)

                if apart or (sm.backup_time(there) or 0) > (sm.backup_time(chosen) or 0):      # the copy under its other name came later, or was played apart from this one: nobody showed you that save
                    sm.note_conflict(device, name, sm.RESTORED_HERE) if not waits else None
                elif waits:
                    sm.note_conflict(device, name, None)    # it holds the save you chose now, on top of an older one: it goes up
                    sm.renew_local_backup(other, settings, platform, device)
        except Exception:
            sm.log.exception("%s: your choice could not be used for this one as well", name)


# ---------------------------------------------------------------- 16.0: how the linked games are now, for a page that only shows it
# State/<device>-linked.json: {"games": {name: {"state", "why", "title", "copies": [{"name", "print", "newest"}], "set"}}, "facts": {print: [[label, value], ...]}}. A step reads every
# copy anyway, so it writes down what it saw; the page (deckpanel.linked_games) then opens no save. print = 12 letters of the fingerprint: made of names and contents only, so it can be
# compared between devices, and the same print has the same facts. The other devices get the list with this device's problems (otherdevices.send_list).
# state: same | ask (waits for your choice) | later (a step is still to be made, why = what is open) | failed | empty (no save) | single (one of its programs is here).
STATES = {"same": "same", "copy": "same", "ask": "ask", "open": "later", "failed": "failed", "nothing": "empty"}
FACTS_AT_ONCE = 4                                           # saves to read at the end of one command


def linked_file(sm, device):
    return sm.state_path("linked.json", device)


def read_linked(sm, device):
    try:
        data = json.loads(linked_file(sm, device).read_text(encoding="utf-8"))
        return {key: data[key] if isinstance(data.get(key), dict) else {} for key in ("games", "facts")}
    except (OSError, ValueError, AttributeError):
        return {"games": {}, "facts": {}}


def write_linked(sm, device, before, games, facts):
    used = {copy["print"] for one in games.values() for copy in one.get("copies") or ()}
    now = {"games": games, "facts": {one: found for one, found in facts.items() if one in used}}

    if now != before:
        linked_file(sm, device).parent.mkdir(parents=True, exist_ok=True)
        sm.write_json_atomic(linked_file(sm, device), now, ensure_ascii=False)


def note_linked(sm, settings, platform, results, whole=True):
    """results: of step_all, or of one group (whole=False). Never raises: it is only for a screen."""
    try:
        device = sm.get_device_name(settings, platform)
        before = read_linked(sm, device)
        games = {name: one for name, one in before["games"].items() if one.get("state") == "single" or not whole}

        for group, what, winner, why in results:
            name, seen = group["name"], group.get("seen")

            if seen is None:                                # it was not looked at now (half a copy): as it was
                games.update({name: before["games"][name]} if name in before["games"] else {})
                continue

            copies = [seen[winner] if what == "copy" else seen[c["name"]] for c in group["copies"]]
            one = {"state": STATES[what], **({"why": str(why)} if what in ("open", "ask", "failed") else {}), **({"set": group["set"]} if group.get("set") else {"title": group["title"]})}

            if one["state"] != "same" or not group.get("set"):      # forty folders of an emulator in step: one line on the page
                one["copies"] = [{"name": c["name"], "print": (s["digest"] or "")[:12], "newest": int(s["newest"]) if s["digest"] else 0} for c, s in zip(group["copies"], copies)]

            games[name] = one

        write_linked(sm, device, before, games, before["facts"])
    except Exception:
        sm.plog.debug("how the linked games are was not noted", exc_info=True)


def only_here(sm, settings, platform):
    """The linked games of which one program only is on this device, in the form of groups()."""
    suffix, here, found = "" if platform == "Windows" else platform, {g["name"] for g in groups(sm, settings, platform)}, []

    for group in settings.get("StepGroups") or []:
        if isinstance(group, dict) and group.get("Name") and not group.get("Off") and not group.get("PerFolder") and group["Name"] not in here:
            copies = [{"name": str(c.get("Name") or "copy"), "path": Path(sm.expand_path(c["Path" + suffix], settings, platform))} for c in group.get("Copies") or [] if c.get("Path" + suffix)]
            copies = [c for c in copies if c["path"].exists()]
            found += [{"name": str(group["Name"]), "title": str(group.get("SwitchTitle") or "").upper(), "exclude": group.get("Exclude") or [], "copies": copies}] if len(copies) == 1 else []

    return found


def note_facts(sm, settings, platform, most=FACTS_AT_ONCE):
    """How far the noted copies are (hearts, play time), as saveread reads it: only a save that is new in the list, a few at a time. And the games with one program here, which no step sees."""
    device = sm.get_device_name(settings, platform)
    before = read_linked(sm, device)
    games, facts = {name: one for name, one in before["games"].items() if one.get("state") != "single"}, dict(before["facts"])
    alone = only_here(sm, settings, platform)

    for group in alone:
        copy = group["copies"][0]
        known = ((before["games"].get(group["name"]) or {}).get("copies") or [{}])[0]

        if not known.get("print") or known.get("name") != copy["name"] or known.get("newest") != int(sm.newest_time(copy["path"])):
            seen = look(sm, copy, group["exclude"])
            known = {"name": copy["name"], "print": (seen["digest"] or "")[:12], "newest": int(seen["newest"]) if seen["digest"] else 0}

        if known["print"]:
            games[group["name"]] = {"state": "single", "title": group["title"], "copies": [known]}

    wanted = [(name, copy) for name, one in games.items() if not one.get("set") for copy in one.get("copies") or () if copy["print"] and copy["print"] not in facts]
    places = {(g["name"], c["name"]): (g, c) for g in groups(sm, settings, platform) + alone for c in g["copies"]} if wanted else {}

    for name, copy in wanted[:most]:
        group, place = places.get((name, copy["name"]), (None, None))
        seen = look(sm, place, group["exclude"]) if group else {"digest": None}

        if (seen["digest"] or "")[:12] == copy["print"]:     # else it was played since: the next step tells
            try:
                import saveread
                files = readable(sm, place, seen["files"], group["copies"])
                found = saveread.read_game(sm, {"Name": name, "SwitchTitleID": group["title"]}, files) or {}
                facts[copy["print"]] = [[fact["label"].split(" [")[0], str(fact["shown"])[:40]] for fact in found.get("facts", [])[:3]]
            except Exception:                               # it cannot be read: not tried again
                facts[copy["print"]] = []

    now = read_linked(sm, device)                           # a step of another program may have written it meanwhile: its games count
    games = {**{name: one for name, one in now["games"].items() if one.get("state") != "single"}, **{name: one for name, one in games.items() if one["state"] == "single" and
             (now["games"].get(name) or {}).get("state") in (None, "single")}}
    write_linked(sm, device, now, games, {**now["facts"], **facts})


def linked_to_tell(sm, device):
    """For the other devices: the games with their copies, each with its facts. Not the many folders of one emulator, and no path."""
    data = read_linked(sm, device)
    return {name: [dict(copy, facts=data["facts"].get(copy["print"], [])) for copy in one.get("copies") or () if copy["print"]]
            for name, one in data["games"].items() if not one.get("set") and any(copy["print"] for copy in one.get("copies") or ())}
