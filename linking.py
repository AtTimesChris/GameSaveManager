"""
16.0  Games that can be linked: a game that is on this device both in an emulator and as a recomp, and is not linked here, is found and proposed; your
one yes links it (Settings.StepGroups, see instep.py), and from then on both keep the same save.
    python savemanager.py instep --link     looks, shows what was found, and asks       (also: after 'newgames', and at the end of 'instep')
Two ways, both only from what is known already (Games.json, the Switch emulators' own lists, Quiver Launcher's ports), never a search over a drive:
  1  the game is linked on another device: the same places on this one (the entry with that folder, the emulators' save of that Switch title, Quiver's port)
  2  it is linked nowhere: a Switch title or a memory card of an emulator, and a recomp of your list or in Quiver
  3  the same, for saves in a folder that is named by the ID of the game: 3DS, PS3, PS4, PSP, Wii, Wii U, and PS2 cards that are folders (quiver.LAYOUTS)
"Certain" = the recomp says itself that it is made of this very title or disc (its ID, or the disc code in both cards), or both hold the same save now. A name
alone is never certain. Not proposed at all, and it says why: another title ID (a Switch 1 and a Switch 2 title), another region, files that are not alike,
a card with saves of more games. A game that is here in one program only is no matter for this list.
Your yes keeps both saves as versions first. When they differ you choose which one goes on: never by date, and never by itself.
"""
import functools, os, re, shutil
from pathlib import Path, PurePosixPath

PAGE, BIG_PAGE = 8, 5                                       # links on one screen
SUFFIXES = ("", "SteamDeck", "Linux")                       # one for each kind of device, as in Path / PathSteamDeck
KEPT_AS = "BeforeLink"                                      # Versions/<date>__<device>__BeforeLink-<program>
TITLE = re.compile(r"0[14][0-9A-F]{14}")
CARTRIDGE = (".srm", ".sav", ".mcd", ".mcr")                # 16.5: RetroArch's saves of a game
CONSOLE = re.compile(r"(?i)\.(gba|gbc?|nes|sfc|smc|n64|z64|nds|md)$")
CARTRIDGES = {"", "gba", "gb", "gbc", "gameboy", "gameboyadvance", "gameboycolor", "nes", "snes", "n64", "nds", "ds", "sega", "genesis", "megadrive", "mastersystem", "ps1", "psx"}


def suffix_of(platform):
    return "" if platform == "Windows" else platform


def text_of(value):
    return [value] if isinstance(value, str) else [v for v in value or [] if isinstance(v, str)]


# ---------------------------------------------------------------- names
@functools.lru_cache(maxsize=4096)
def tokens(name):
    """The words of a name that say which game it is: without 'yRecomp_', 'Recomp', 'PC' and what stands in brackets; CrashTwo = Crash Two."""
    import quiver, steamsetup
    text = re.sub(r"^(?i:[yz]recomp_|zemu_|switch - )", "", str(name))
    text = re.sub(r"(?<=[a-z])(?=[A-Z0-9])", " ", re.sub(r"_\d+$", "", text))
    return {t for t in steamsetup.name_tokens(text) if t not in quiver.FILLER}


def alike(one, other):
    """The same game by its name: the same words, or all the words of one (two or more) in the other and the same numbers (part 2 is not part 3)."""
    a, b = tokens(one), tokens(other)
    numbers = lambda words: {w for w in words if w.isdigit()}
    return bool(a) and (a == b or (a <= b or b <= a) and min(len(a), len(b)) > 1 and numbers(a) == numbers(b))


def any_alike(ones, others):
    return any(alike(a, b) for a in ones for b in others if a and b)


def shown(name):
    """A name for a person and for a copy: 'yRecomp_Star Ship' -> 'Star Ship'."""
    return re.sub(r"^(?i:[yz]recomp_|zemu_)", "", str(name)).strip()


# ---------------------------------------------------------------- the look
class Finder:
    """One look at what can be linked on this device. Reads only."""
    def __init__(self, sm, config, platform):
        import instep
        self.sm, self.config, self.platform, self.settings = sm, config, platform, config.get("Settings", {})
        self.suffix, self.step = suffix_of(platform), instep
        self.raw = [g for g in sm.read_games_json()[0].get("Games") or [] if isinstance(g, dict) and g.get("Name")]
        self.away = sm.put_away(self.settings, platform)
        self.groups = [g for g in self.settings.get("StepGroups") or [] if isinstance(g, dict) and g.get("Name")]
        self.offers, self.no, self.looks, self.cards = [], [], {}, {}
        self.linked = {}                                    # {name of a group: [(copy, its key)]} of the places on this device

        for group in self.groups:
            for copy in group.get("Copies") or []:
                if isinstance(copy, dict) and copy.get("Path" + self.suffix):
                    place = Path(sm.expand_path(copy["Path" + self.suffix], self.settings, platform))
                    self.linked.setdefault(group["Name"], []).append((str(copy.get("Name") or "copy"), instep.ryujinx_now(sm, group.get("SwitchTitle"), place)))

        import quiver
        self.inside, self.held_titles = quiver.Inside(), set()      # 16.4
        self.titles = {}                                    # {title ID: its games here}

        for game in config.get("Games", []):
            if game.get("SwitchTitleID") and not game.get("SwitchOtherSaves") and platform not in (game.get("SkipOn") or []):
                self.titles.setdefault(str(game["SwitchTitleID"]).upper(), []).append(game)

    # ---- small questions
    def touches(self, one, other):
        a, b = self.step.path_key(one), self.step.path_key(other)
        return a == b or a.startswith(b + os.sep) or b.startswith(a + os.sep)

    def look(self, path, exclude=(), form=None):
        """What a place holds now, as keep in step sees it; "digest" None = no save."""
        key = str(path), tuple(exclude), form

        if key not in self.looks:
            self.looks[key] = self.step.look(self.sm, {"path": Path(path), "form": form}, list(exclude))

        return self.looks[key]

    def right_case(self, base, rest):
        """base / rest as the disk writes it (Windows does not mind capitals, the Deck does); None = not there."""
        here = Path(base)

        for part in [p for p in PurePosixPath(str(rest).replace("\\", "/")).parts if p not in ("", ".")]:
            try:
                here = here / part if (here / part).exists() else next(e for e in here.iterdir() if e.name.lower() == part.lower())
            except (OSError, StopIteration):
                return None

        return here if here.exists() else None

    def never(self, name, why):
        if (name, why) not in self.no:
            self.no.append((name, why))

    # ---- the save of an emulator
    def switch_place(self, title):
        """
        (game, emulator, folder) of the save of a Switch title in this device's emulators, or None. Only a folder that is there: a place where an emulator could make
        one some day is no copy. One with a save goes before an empty one that an emulator made; of several the newest whole one, as everywhere (the others follow it).
        """
        if title in {str(t).upper() for t in self.settings.get("SwitchUnifyHold") or []}:
            return None

        found, half = [], self.sm.half_copies(title)

        for game in self.titles.get(title, []):
            if game["Name"] in self.away:
                continue

            spots = [(game.get("SwitchSourceEmulator"), game.get("Source" + self.suffix))] + [(c.get("emulator"), c.get("path")) for c in game.get("SwitchCopies") or []]
            found += [((self.look(path)["digest"] is not None, *self.sm.copy_age(Path(path), half)), -n, game, str(label or "Emulator"), Path(path))
                      for n, (label, path) in enumerate(spots) if path and Path(path).is_dir()]

        return max(found, key=lambda one: one[:2])[2:] if found else None

    def emulated(self):
        """The games of the emulators that a recomp can be a copy of: a Switch title, or one memory card that is a file of its own."""
        import steamsetup
        found = []

        for title, games in self.titles.items():
            for game in games[:1]:
                if any(path and Path(path).is_dir() for path in [game.get("Source" + self.suffix)] + [c.get("path") for c in game.get("SwitchCopies") or []]):
                    names = [game["Name"][9:] if game["Name"].startswith("Switch - ") else game["Name"], self.sm.also_known(game)]
                    found.append({"kind": "switch", "title": title, "names": [n for n in names if n and not TITLE.fullmatch(n)], "entry": game["Name"], "game": game})

        for game in self.config.get("Games", []):
            if game.get("PerGameLabel") == "X360" and game["Name"] not in self.away:      # 16.6: Xenia: <title>/00000001/<save>/...
                source = self.sm.resolve_source(game, self.settings, self.platform)

                if source and (Path(source) / "00000001").is_dir():
                    found.append({"kind": "folder", "title": "", "id": Path(source).name.upper(), "names": [self.sm.also_known(game) or game["Name"]], "entry": game["Name"], "listed": None, "game": {k: v for k, v in game.items() if k.startswith("Process")},
                                  "place": Path(source) / "00000001", "label": "Xenia"})

                continue

            source = self.sm.resolve_source(game, self.settings, self.platform) if game.get("PerFileLabel") and game["Name"] not in self.away else None

            if source and Path(source).is_file():
                label = str(game["PerFileLabel"])
                names = [game["Name"][len(label) + 3:] if game["Name"].startswith(label + " - ") else game["Name"], self.sm.also_known(game)]
                found.append({"kind": "card", "title": "", "names": [n for n in names if n], "entry": game["Name"], "game": game, "place": Path(source), "label": shown(label)})

                if label.lower().startswith("retroarch"):   # 16.6: an entry with a game for each file
                    found[-1].update(names=[re.sub(CONSOLE, "", n.rpartition(" ~ ")[2]) for n in found[-1]["names"]], label="RetroArch", systems=CARTRIDGES)

        listed = {self.step.path_key(one["place"]) for one in found if one["kind"] == "card"}

        for game in self.raw:                               # 16.5: RetroArch has a file for each game, named as the ROM
            source = self.sm.resolve_source(game, self.settings, self.platform) if "retroarch" in f"{game['Name']} {game.get('Process')}".lower() and steamsetup.emulator_entry(game) else None

            if not source or game["Name"] in self.away or self.platform in (game.get("SkipOn") or []) or not Path(source).is_dir():
                continue

            for path in sorted([*Path(source).glob("*.*"), *Path(source).glob("*/*.*")]):      # the second: sorted by core
                if path.suffix.lower() in CARTRIDGE and path.is_file() and self.step.path_key(path) not in listed:
                    found.append({"kind": "card", "title": "", "names": [re.sub(CONSOLE, "", path.stem)], "entry": f"RetroArch: {path.stem}", "listed": None,
                                  "game": {k: v for k, v in game.items() if k.startswith("Process")}, "place": path, "label": "RetroArch", "systems": CARTRIDGES})

        return found

    # ---- the recomps
    def ports(self):
        """Quiver's ports on this device, read once."""
        if not hasattr(self, "known_ports"):
            import quiver
            self.known_ports, root = [], quiver.quiver_folder(self.settings, self.platform, self.raw)

            try:
                apps = quiver.saved_apps(root) if root else []      # 16.4: once

                for install in quiver.ports(root) if root else []:
                    port = quiver.describe(root, install, self.platform, apps)
                    folders = [p.name for p in install.parents]
                    port["system"] = install.parent.name if len(folders) > 1 and folders[1].lower() == "ports" else ""
                    port["names"] = [port["name"], install.name.split("-")[0]]
                    port["names"] += n64_names([p[0] for p in port["places"] if p[1]])
                    self.known_ports.append(port)
            except OSError as error:
                self.sm.plog.info("LINKS    Quiver's ports could not be read (%s)", error)

        return self.known_ports

    def port_of(self, path):
        """The port that has this save place, or None."""
        return next((p for p in self.ports() if self.inside(path, p["install"]) or any(self.touches(path, q[0]) for q in p["places"])), None)

    def programs(self, path, entry=None):
        """The program names that are known for a save place: those of its entry, and Quiver's."""
        port, names = self.port_of(path), self.sm.process_names(entry) if entry else []
        return list(dict.fromkeys(names + ([port["exe"]] if port and port["exe"] and port["exe"].lower() not in map(str.lower, names) else [])))

    def recomps(self):
        """The recomps that have a save place here: those of your list, then Quiver's ports that no entry has."""
        import quiver, steamsetup
        found, seen = [], []

        for game in self.raw:
            if (not steamsetup.recomp_like(game) or steamsetup.emulator_entry(game) or game.get("Locations") or game["Name"] in self.away or self.platform in (game.get("SkipOn") or [])
                    or any(k.startswith(("Switch", "PerGame", "PerFile")) for k in game)):
                continue

            source = self.sm.resolve_source(game, self.settings, self.platform)

            if source and Path(source).exists():
                port = self.port_of(source) or {}
                seen.append(port.get("install"))
                found.append({"name": shown(game["Name"]), "names": [game["Name"], *port.get("names", []), *n64_names([Path(source)])], "ids": port.get("ids") or set(), "system": port.get("system", ""),
                              "places": [Path(source)], "entry": game["Name"], "process": self.programs(source, game)})

        for port in self.ports():
            places = [p[0] for p in port["places"] if p[1]]

            if places and port["install"] not in seen:
                found.append({"name": shown(port["name"]), "names": port["names"], "ids": port["ids"], "system": port["system"], "places": places, "entry": None,
                              "process": [port["exe"]] if port["exe"] else []})

        return found

    # ---- are these two the same game?
    def same_game(self, emulated, recomp):
        """(how, doubt, no): how "" = they have nothing to do with each other; no = they look alike, and why they are not linked."""
        if "systems" in emulated and re.sub(r"[^a-z0-9]", "", recomp["system"].lower()).replace("nintendo", "") not in emulated["systems"]:
            return "", "", ""                               # 16.5: a game of that name for the Xbox is not the one in RetroArch

        name = f"{emulated['names'][0] if emulated['names'] else emulated['entry']} and {recomp['name']}"
        by_name = any_alike(emulated["names"], recomp["names"])

        if emulated["kind"] == "folder":                    # 16.6: nobody has tried a save of Xenia in a recomp yet, so it is never called certain
            return ("the recomp is made of this very title", "a save of Xenia in a recomp was not tried before", "") if emulated["id"] in {str(i).upper() for i in recomp["ids"]} else ("", "", "")

        if emulated["kind"] == "switch":
            ids = {str(i).upper() for i in recomp["ids"] if TITLE.fullmatch(str(i).upper())}
            new = emulated["title"].startswith("04")

            if emulated["title"] in ids:                    # some take more than one release, and which one it was made of is not known then
                return "the recomp is made of this very title", f"the recomp can be made of {len(ids)} releases ({', '.join(sorted(ids))})" if len(ids) > 1 else "", ""

            if not by_name:
                return "", "", ""

            if ids:
                return "", "", f"{name}: the recomp is made of another release ({', '.join(sorted(ids))}), the emulator has {emulated['title']}"

            system = re.sub(r"[^a-z0-9]", "", recomp["system"].lower()).replace("nintendo", "")

            if system and system not in (("switch2", "nx2", "ns2") if new else ("switch", "switch1", "nx", "ns")):
                return "", "", f"{name}: the emulator has the Switch {'2' if new else '1'} game, the recomp is one for {recomp['system']}"

            return "they have the same name", f"known by its name only{', and the emulator has the Switch 2 game' if new else ''}", ""

        return ("they have the same name", "known by its name only", "") if by_name or recomp["ids"] else ("", "", "")

    def codes(self, path):
        """The games on a memory card ({"SLUS-12345"}); None = it is no card that can be read (a save of a cartridge)."""
        import memcards

        if str(path) not in self.cards:
            try:
                found = memcards.saves({Path(path).name: Path(path)})
            except Exception:
                found = None

            self.cards[str(path)] = None if found is None else {memcards.game_id(system, code) for system, code, *_ in found if code[2:] != "DATA-SYSTEM"}

        return self.cards[str(path)]

    def card_fit(self, emulated, recomp):
        """(file, how, doubt, no) of the recomp's card that is a copy of the emulator's card."""
        import gameids, quiver
        card, by_name = emulated["place"], any_alike(emulated["names"], recomp["names"])
        self.form = None
        name, size, mine = f"{emulated['names'][0]} and {recomp['name']}", card.stat().st_size, self.codes(card)
        ids = {code for system, code in map(gameids.clean_id, recomp["ids"]) if system == "disc"}
        related = by_name or bool(mine and ids & mine)
        files = [f for place in recomp["places"] for f in ([place] if place.is_file() else self.sm.list_files(place, [], []).values()) if related or mine]
        forms = {length: form for form, (_, length, _) in quiver.FORMS.items()} if size == quiver.N64_FILE and by_name else {}
        inside = [(f, forms[f.stat().st_size]) for f in files if f.stat().st_size in forms and f.suffix.lower() != ".bak" and not self.touches(f, card)]
        inside = [(f, form) for f, form in inside if self.look(card, (), form)["digest"]]      # 16.6: that kind of memory is used in RetroArch's file

        if len(inside) == 1:
            self.form = inside[0][1]
            return inside[0][0], "they have the same name", "" if self.look(card, (), self.form)["digest"] == self.look(inside[0][0])["digest"] else "known by its name only; the save is put in the other one's form", ""

        files = [f for f in files if f.stat().st_size == size and (mine is None or self.codes(f) is not None) and not self.touches(f, card)]
        exact = [f for f in files if mine and self.codes(f) == mine]
        no = lambda why: (None, "", "", f"{name}: {why}" if related else "")

        if not related and not exact or not self.look(card)["digest"] or mine is not None and not mine:
            return None, "", "", ""                         # another game, or no save in it yet

        if mine and len(mine) > 1:
            return no(f"the emulator's card holds saves of {len(mine)} games, the recomp's only its own") if related else (None, "", "", "")

        if mine and ids and not ids & mine:
            return no(f"the save is of {', '.join(sorted(mine))}, the recomp is made of {', '.join(sorted(ids))}: another region or another game")

        if mine and files and not exact:
            other = set().union(*(self.codes(f) or set() for f in files))
            return no(f"one card has saves of {', '.join(sorted(mine))}, the other of {', '.join(sorted(other))}: another region or another game") if other else (None, "", "", "")

        files = exact or [f for f in files if self.look(f)["digest"]]
        twin = [f for f in files if self.look(f)["digest"] == self.look(card)["digest"]] if len(files) > 1 else []
        files = twin if len(twin) == 1 else files           # 16.5: of several, the one that is the very same save

        if len(files) != 1:
            return no(f"{len(files)} files of the recomp can be this save") if files else (None, "", "", "")

        return files[0], "both cards hold saves of the same disc" if exact else "they have the same name", "" if exact else "known by its name only, and its region cannot be seen", ""

    def folder_fit(self, emulated, recomp, folder):
        """
        (folder, files that belong to the recomp only, doubt, no): the folder of the recomp that has the layout of the emulator's save. A recomp may keep it some folders
        deeper (save/<user>/...), and settings of its own beside it: those stay where they are (Exclude).
        """
        import quiver
        there, best = self.look(folder)["files"], None
        shape = lambda names: {re.sub(r"\d+", "#", n).lower() for n in names}

        for place in recomp["places"]:
            if not place.is_dir() or self.touches(place, folder):
                continue

            hits = {}

            for name in self.sm.list_files(place, [], []):
                for wanted in there:
                    if name == wanted or name.endswith("/" + wanted):
                        hits.setdefault(name[:len(name) - len(wanted)].rstrip("/"), set()).add(wanted)

            for below, names in hits.items():
                rank = len(names), -below.count("/") - bool(below)

                if best is None or rank > best[0]:
                    best = rank, place / below if below else place, False
                elif rank == best[0]:
                    best = rank, best[1], True

        if best is None:
            return None, [], "", "their files have not one name in common"

        if best[2]:
            return None, [], "", "more than one folder of the recomp looks like this save"

        here = self.look(best[1])["files"]
        own = sorted(n for n in here if n not in there and quiver.NOISE.search(n.rsplit("/", 1)[-1]) and not shape([n]) & shape(there))
        ones, others = shape(there), shape(n for n in here if n not in own)

        if len(ones & others) * 2 < min(len(ones), len(others)):
            return None, [], "", "their files are not alike"

        odd = sorted(others - ones)
        return best[1], own, f"the recomp keeps other files in it too ({', '.join(odd[:2])})" if odd else "", ""

    # ---- an offer
    def add(self, name, title, new, here, adds, doubt, why, entry, exclude=()):
        """Adds one offer, when nothing speaks against it. here: [(copy, path)] that are linked here already; adds: [{"copy", "new", "path", "process", "entry"}]."""
        places = [(n, Path(p)) for n, p in here if Path(p).exists()] + [(a["copy"], Path(a["path"])) for a in adds]
        key = " ".join(["link", self.name_key(name)] + sorted(self.name_key(a["copy"]) for a in adds))

        if len(places) < 2 or key in self.refused() or any(o["group"] == name for o in self.offers):
            return False

        if len({path.is_file() for _, path in places}) > 1:
            self.never(name, f"{name}: one of the saves is a single file and the other a folder")
            return False

        forms = {a["copy"]: a["form"] for a in adds if a.get("form")} | {str(c.get("Name") or "copy"): c["Form"] for g in self.groups if g["Name"] == name for c in g.get("Copies") or [] if isinstance(c, dict) and c.get("Form")}
        looks = {n: self.look(path, exclude, forms.get(n)) for n, path in places}
        saves = [s for s in looks.values() if s["digest"]]

        if not saves:
            return False

        same = len({s["digest"] for s in saves}) == 1

        if len(saves) == len(places) and same:              # the very same save in both: no better proof
            doubt = ""

        self.offers.append({"key": key, "group": name, "title": title, "new": new, "exclude": list(exclude), "adds": adds, "sure": not doubt, "doubt": doubt, "why": why, "entry": entry,
                            "entries": sorted({a["entry"] for a in adds if a.get("entry")} | ({entry} if entry else set())),
                            "copies": [{"name": n, "path": str(path), **({"form": forms[n]} if n in forms else {}), "files": len(looks[n]["files"]) if looks[n]["digest"] else 0, "newest": looks[n]["newest"]} for n, path in places],
                            "state": "same" if same and len(saves) == len(places) else "empty" if same else "different"})
        return True

    def name_key(self, name):
        import newgames
        return newgames.name_key(name)

    def refused(self):
        import newgames
        return newgames.refused(self.settings)

    # ---- 1: linked on another device
    def like_the_others(self):
        for group in self.groups:
            if group.get("Off") or group.get("PerFolder"):
                continue

            name, title = str(group["Name"]), str(group.get("SwitchTitle") or "").upper()
            here, adds, doubts = list(self.linked.get(name, [])), [], []

            for copy in group.get("Copies") or []:
                if not isinstance(copy, dict) or copy.get("Path" + self.suffix):
                    continue

                found = self.place_here(group, copy, title)

                if not found or any(self.touches(found["path"], p) for _, p in here) or any(self.touches(found["path"], a["path"]) for a in adds):
                    continue

                if any(self.touches(found["path"], p) for other, places in self.linked.items() if other != name for _, p in places):
                    continue                                # it is linked to something else here

                doubts += [found.pop("doubt")]
                taken = {n for n, _ in here} | {a["copy"] for a in adds}
                adds.append(dict(found, copy=self.free_name(found["copy"], group, taken), path=str(found["path"])))

            if not adds or len(here) + len(adds) < 2:
                continue                                    # here in one program only: nothing to link

            entry = next((g["Name"] for g in self.titles.get(title, [])[:1]), None) if title else None
            entry = entry or next((a["entry"] for a in adds if a.get("entry")), None)
            exclude, seen = group.get("Exclude") or [], [Path(p) for _, p in here] + [Path(a["path"]) for a in adds]
            shapes = [{re.sub(r"\d+", "#", n).lower() for n in self.look(p, exclude)["files"]} for p in seen if self.look(p, exclude)["digest"]]

            if any(not shapes[0] & other for other in shapes[1:]):
                self.never(name, f"{name}: linked on another device, but the saves here have not one file name in common")
                continue

            self.add(name, title, False, here, adds, next((d for d in doubts if d), ""), "linked on another device already", entry, exclude)

    def free_name(self, wanted, group, taken=()):
        """A name for a copy that means only this one: another copy of that name may be another device's emulator."""
        used, name, number = {str(c.get("Name") or "copy") for c in group.get("Copies") or [] if isinstance(c, dict)}, wanted, 1

        if wanted in used and not taken & {wanted} and any(str(c.get("Name")) == wanted and not c.get("Path" + self.suffix) for c in group.get("Copies") or [] if isinstance(c, dict)):
            return wanted                                   # that copy, which has no place here yet

        while name in used | set(taken):
            number += 1
            name = f"{wanted} {number}"

        return name

    def place_here(self, group, copy, title):
        """Where a copy of another device is on this one: {"copy", "path", "process", "entry", "doubt"} or None."""
        name = str(copy.get("Name") or "copy")
        texts = [(s, copy["Path" + s]) for s in SUFFIXES if s != self.suffix and isinstance(copy.get("Path" + s), str)]

        for suffix, text in texts:
            entry, path = self.by_entry(suffix, text)

            if path:
                return {"copy": name, "path": path, "process": self.programs(path, entry), "entry": entry["Name"], "doubt": ""}

        if title and any(self.emulators_place(text, title) for _, text in texts):
            found = self.switch_place(title)

            if found:                                       # called by the emulator that has it here: "Lichii" would be the PC's
                game, label, path = found
                return {"copy": label, "path": path, "process": self.sm.process_names(game), "entry": game["Name"], "doubt": ""}

            return None

        for suffix, text in texts:
            found = self.by_port(text, [name, str(group["Name"])], title)

            if found:
                return dict(found, copy=name)

        return None

    @staticmethod
    def emulators_place(text, title):
        """Is this the save folder of a Switch emulator: a yuzu-type one for this title, or one of Ryujinx's numbered folders?"""
        text = text.replace("\\", "/").rstrip("/")
        return text.upper().endswith("/" + title) or bool(re.search(r"(?i)/bis/user/save/[0-9a-f]{16}/[01]$", text))

    def plain_path(self, suffix, text):
        """A path of another device as one text, however its user folder is written there."""
        platform, sm = suffix or "Windows", self.sm

        for name, value in {**self.settings.get("Variables", {}).get(platform, {}), **sm.load_my_ids()}.items():
            text = text.replace("{" + name + "}", str(value))

        text = text.replace("\\", "/").rstrip("/")

        for name, value in (("USERPROFILE", "~"), ("APPDATA", "~/AppData/Roaming"), ("LOCALAPPDATA", "~/AppData/Local")):
            text = re.sub(f"%{name}%", lambda _: value, text, flags=re.I)

        return re.sub(r"^(?:(?i:[a-z]:/users/[^/]+)|/home/[^/]+)(?=/|$)", "~", text)

    def by_entry(self, suffix, text):
        """(entry, path here) of the entry of Games.json that has this folder of the other device, and a place on this one."""
        import steamsetup
        wanted = self.plain_path(suffix, text)

        for game in self.raw:
            if game.get("Locations") or self.platform in (game.get("SkipOn") or []) or game["Name"] in self.away:
                continue

            for kind in ("Source", "PerFileSource"):
                theirs, mine = game.get(kind + suffix), game.get(kind + self.suffix)

                if not isinstance(theirs, str) or not isinstance(mine, str) or not theirs.strip() or not mine.strip():
                    continue

                above = self.plain_path(suffix, theirs)

                if wanted.lower() != above.lower() and not wanted.lower().startswith(above.lower() + "/"):
                    continue

                rest = wanted[len(above):].strip("/")

                if kind == "Source" and rest and steamsetup.emulator_entry(game):
                    continue                                # one entry for all games of an emulator: a change in another game would hold up this one

                path = self.right_case(Path(self.sm.expand_path(mine, self.settings, self.platform)), rest)

                if path:
                    return game, path

        return None, None

    def by_port(self, text, names, title):
        """The same folder of the same port, in the Quiver of this device. The port must be the one of this game: 'save' is a folder of many."""
        inside = re.search(r"(?i)/ports/[^/]+/([^/]+)/(.+)$", text.replace("\\", "/")) or re.search(r"(?i)/quiver[^/]*/([^/]+-[^/]+)/(.+)$", text.replace("\\", "/"))

        if not inside:
            return None

        names, found = names + [inside[1].split("-")[0]], []

        for port in self.ports():
            by_id = bool(title and title in {str(i).upper() for i in port["ids"]})
            path = self.right_case(port["install"], inside[2]) if by_id or any_alike(names, port["names"]) else None

            if path:
                ids = {i for i in map(str.upper, map(str, port["ids"])) if TITLE.fullmatch(i)}

                if title and ids and not by_id:
                    self.never(names[1], f"{names[1]}: the recomp here is made of another release ({', '.join(sorted(ids))}) than {title}")
                    continue

                found.append((by_id or port["install"].name.lower() == inside[1].lower(), port, path))

        found = [one for one in found if one[0]] or found

        if len(found) != 1:
            return None

        by_id, port, path = found[0]
        return {"path": path, "process": [port["exe"]] if port["exe"] else [], "entry": None, "doubt": "" if by_id else "found in Quiver by its name only"}

    # ---- 2: linked nowhere, or without this recomp
    def new_ones(self):
        import quiver
        games, recomps = self.emulated(), [r for r in self.recomps() if not all(quiver.TITLES_3DS.match(str(p)) for p in r["places"])]      # 16.4: those of a 3DS game: of_titles

        for recomp in recomps:
            if any(self.touches(place, p) for places in self.linked.values() for _, p in places for place in recomp["places"]):
                continue                                    # linked here already

            sure, maybe = [], []

            for game in games:
                how, doubt, no = self.same_game(game, recomp)

                if no:
                    self.never(game["entry"], no)
                elif how:
                    (maybe if doubt else sure).append((game, how, doubt))

            fits = [one for one in (self.fit(game, recomp, how, doubt) for game, how, doubt in sure or maybe) if one]

            if len(fits) > 1:                               # two games of one name, or two cards of one game: only the one that holds the very same save
                fits = [f for f in fits if self.look(f["place"], f["own"], f.get("form"))["digest"] == self.look(f["path"], f["own"])["digest"]] or fits

            if len(fits) > 1:                               # 16.5: a card of your list goes before the same disc in RetroArch
                fits = [f for f in fits if f["game"].get("listed", True)] or fits

            if len(fits) > 1:
                self.never(recomp["name"], f"{recomp['name']}: more than one save of the emulators here can be the same game ({', '.join(f['game']['entry'] for f in fits[:3])})")
            elif fits:
                self.offer_pair(fits[0], recomp)

    # ---- 3 (16.4 for the 3DS, 16.5 for the others): systems whose saves lie in a folder named by the ID of the game (quiver.LAYOUTS)
    def title_emulators(self, layout):
        """[(name, its folder of titles, its programs)] of the emulators of this system here: those of a set that is kept in step, and the emulators of your list."""
        import steamsetup
        found, seen = [], set()
        spots = [(str(c.get("Name") or "copy"), c["Path" + self.suffix], text_of(c.get("Process")) + (text_of(c.get("Process" + self.suffix)) if self.suffix else []))
                 for g in self.groups if g.get("PerFolder") and not g.get("Off") for c in g.get("Copies") or [] if isinstance(c, dict) and isinstance(c.get("Path" + self.suffix), str)]
        spots += [(shown(g["Name"]).rsplit(" - ", 1)[-1], g[kind + self.suffix], self.sm.process_names(g)) for kind in ("Source", "PerGameSource") for g in self.raw
                  if steamsetup.emulator_entry(g) and isinstance(g.get(kind + self.suffix), str) and g["Name"] not in self.away and self.platform not in (g.get("SkipOn") or [])]

        for name, text, process in spots:
            for path in layout.bases(Path(self.sm.expand_path(text, self.settings, self.platform))):
                if self.step.path_key(path) not in seen:
                    seen.add(self.step.path_key(path))
                    found.append((name if name not in {f[0] for f in found} else f"{name} {len(found) + 1}", path, process))

        return found

    def title_recomps(self, layout):
        """[{"name", "title", "path", "process", "entry"}]: the saves of this system that are in no emulator: of your list, then of Quiver's ports."""
        import steamsetup
        found = []

        def take(name, place, process, entry, deep):
            one = layout.unit_of(place)
            units = [Path(one[0]) / one[1]] if one else [t for base in layout.bases(place) for t in layout.titles(base)] if deep else []

            for unit in units:
                path = unit / layout.inner

                if path.is_dir() and not any(self.touches(path, f["path"]) for f in found):
                    found.append({"name": shown(name), "title": unit.name.lower(), "path": path, "process": process, "entry": entry})

        for game in self.raw:
            if steamsetup.emulator_entry(game) or game.get("Locations") or game["Name"] in self.away or self.platform in (game.get("SkipOn") or []):
                continue

            source = self.sm.resolve_source(game, self.settings, self.platform)
            port = re.search(r"(?i)/ports/([^/]+)/", str(source or "").replace("\\", "/"))
            deep = port[1].lower() == layout.system.lower() if port else steamsetup.recomp_like(game)

            if source and (deep or layout.unit_of(source)):
                take(game["Name"], source, self.programs(source, game), game["Name"], deep)

        for port in self.ports():
            for place, there, _ in port["places"]:
                if there:
                    take(port["name"], place, [port["exe"]] if port["exe"] else [], None, port["system"].lower() == layout.system.lower())

        return found

    def other_kind(self, layout, mine, theirs):
        """"" = the recomp's files are named and sized as the emulator's; "no" = they have no name in common; else the doubt. A side without a save says nothing."""
        ones = next((f for p in mine for f in [self.look(p, layout.exclude)] if f["digest"]), None)
        other = self.look(theirs, layout.exclude)

        if not ones or not other["digest"] or ones["digest"] == other["digest"]:
            return ""

        shape = lambda name: re.sub(r"\d+", "#", name).lower()
        sizes = lambda look: {(shape(n), p.stat().st_size) for n, p in look["files"].items()}
        a, b = sizes(ones), sizes(other)

        if not {n for n, _ in a} & {n for n, _ in b}:
            return "no"

        return "" if a & b else "the files have the same names but other sizes: another version of the game, or another kind of save"

    def of_titles(self):
        import quiver

        for layout in quiver.LAYOUTS:
            self.of_system(layout)

    def of_system(self, layout):
        recomps = self.title_recomps(layout)
        emulators = self.title_emulators(layout) if recomps else []

        for recomp in recomps if emulators else ():
            title, held = recomp["title"], (layout.system, recomp["title"])
            mine = [(name, unit / layout.inner, process) for name, base, process in emulators for unit in layout.titles(base) if unit.name.lower() == title]

            if (not mine or held in self.held_titles or any(self.touches(recomp["path"], p) for _, p, _ in mine)
                    or any(self.touches(recomp["path"], p) for places in self.linked.values() for _, p in places)):
                continue                                    # not in an emulator here, linked already, or the second recomp of one game: that one at the next look

            odd = self.other_kind(layout, [p for _, p, _ in mine], recomp["path"])      # 16.6: the same ID, but does it hold the same kind of files?

            if odd == "no":
                self.never(recomp["name"], f"{recomp['name']}: the same {layout.system} title as in {mine[0][0]}, but its files are not alike")
                continue

            # The link of this game, also when only another device has places in it; never the set of all titles
            group, rest = next(((g, one[2]) for g in self.groups if not g.get("PerFolder") for c in g.get("Copies") or [] for key, text in (c.items() if isinstance(c, dict) else ())
                                if key.startswith("Path") and isinstance(text, str) for one in [layout.unit_of(text)] if one and one[1].lower() == title), (None, ""))

            if group and group.get("Off"):
                continue

            if group and rest.lower() != layout.inner:      # made by hand, for one folder in the save: another level would mix them up
                self.never(str(group["Name"]), f"{group['Name']}: linked for one folder of that save only, so {recomp['name']} cannot join by itself")
                continue

            here = list(self.linked.get(group["Name"], [])) if group else []
            adds = [{"copy": name, "path": str(path), "process": process, "entry": None} for name, path, process in mine if not any(self.touches(path, p) for _, p in here)]
            second = {"copy": recomp["name"], "path": str(recomp["path"]), "process": recomp["process"], "entry": recomp["entry"]}
            second["copy"] += " (recomp)" if second["copy"].lower() in {name.lower() for name, _, _ in mine} else ""
            adds.append(second)

            if group:
                taken = {n for n, _ in here}
                waiting = next((c for c in group.get("Copies") or [] if isinstance(c, dict) and not c.get("Path" + self.suffix) and alike(c.get("Name"), second["copy"])), None)
                second["copy"] = str(waiting["Name"]) if waiting else second["copy"]

                for one in adds:
                    one["copy"] = self.free_name(one["copy"], group, taken)
                    taken.add(one["copy"])

            name = str(group["Name"]) if group else self.group_name({"names": [recomp["name"]]}, recomp)

            if self.add(name, "", group is None, here, adds, odd, f"the same {layout.system} title ({title.upper()})", recomp["entry"],
                        (group.get("Exclude") or []) if group else layout.exclude):
                self.held_titles.add(held)

    def fit(self, game, recomp, how, doubt):
        """The two places, when their saves are of one kind: {"game", "label", "place", "path", "own", "how", "doubt"}."""
        no = ""

        if game["kind"] == "switch":
            found = self.switch_place(game["title"])

            if not found or not self.look(found[2])["digest"]:
                return None                                 # that emulator has no save of it: here in one program only

            label, place = found[1:]
            path, own, more, no = self.folder_fit(game, recomp, place)
            name = f"{game['names'][0] if game['names'] else game['entry']} and {recomp['name']}: "

            if path is None and not any(self.look(p)["digest"] for p in recomp["places"]):
                return None                                 # the recomp was not played yet: which folder it will use is not known
        else:
            label, place, own = game["label"], game["place"], []
            name, form = "", None

            if game["kind"] == "folder":
                path, own, more, no = self.folder_fit(game, recomp, place) if self.look(place)["digest"] else (None, [], "", "")
            else:
                path, how, more, no = self.card_fit(game, recomp)
                doubt, form = "", self.form

            if path is not None:
                return {"game": game, "label": label, "place": place, "path": path, "own": own, "how": how, "form": form, "doubt": "; ".join(d for d in (doubt, more) if d)}

        if path is None:
            self.never(game["entry"], name + no) if no else None
            return None

        return {"game": game, "label": label, "place": place, "path": path, "own": own, "how": how, "doubt": "; ".join(d for d in (doubt, more) if d)}

    def offer_pair(self, fit, recomp):
        game, sm = fit["game"], self.sm
        spots = [fit["place"]] + [Path(p) for p in [game["game"].get("Source" + self.suffix)] + [c.get("path") for c in game["game"].get("SwitchCopies") or []] if p]
        group = next((g for g in self.groups if game["title"] and str(g.get("SwitchTitle") or "").upper() == game["title"]
                      or any(self.touches(p, spot) for _, p in self.linked.get(g["Name"], []) for spot in spots)), None)
        listed = game.get("listed", game["entry"]) or recomp["entry"]      # 16.5: RetroArch is one entry for all its games, which is not this game
        emulator = {"copy": fit["label"], "path": str(fit["place"]), "process": sm.process_names(game["game"]), "entry": game.get("listed", game["entry"]), **({"form": fit["form"]} if fit.get("form") else {})}
        second = {"copy": recomp["name"], "path": str(fit["path"]), "process": recomp["process"], "entry": recomp["entry"]}

        if group is None:
            name = self.group_name(game, recomp)
            second["copy"] += " (recomp)" if second["copy"].lower() == fit["label"].lower() else ""
            self.add(name, game["title"], True, [], [emulator, second], fit["doubt"], fit["how"], listed, fit["own"])
            return

        if group.get("Off") or group.get("PerFolder") or any(o["group"] == group["Name"] for o in self.offers):
            return                                          # you switched it off; or offered already: the rest at the next look

        here, adds = list(self.linked.get(group["Name"], [])), []

        if not any(self.touches(p, spot) for _, p in here for spot in spots):
            adds.append(emulator)

        waiting = next((c for c in group.get("Copies") or [] if isinstance(c, dict) and not c.get("Path" + self.suffix) and alike(c.get("Name"), second["copy"])), None)
        second["copy"] = str(waiting["Name"]) if waiting else second["copy"]
        adds.append(second)
        taken = {n for n, _ in here}

        for one in adds:
            one["copy"] = self.free_name(one["copy"], group, taken)
            taken.add(one["copy"])

        exclude = group.get("Exclude") or []
        left = [n for n in fit["own"] if sm.is_wanted(n, [], exclude)]
        doubt = "; ".join(d for d in (fit["doubt"], f"the recomp keeps files of its own in it ({', '.join(left[:2])})" if left else "") if d)
        self.add(str(group["Name"]), game["title"], False, here, adds, doubt, fit["how"], listed, exclude)

    def group_name(self, game, recomp):
        used, base = {str(g["Name"]).lower() for g in self.groups} | {o["group"].lower() for o in self.offers}, re.sub(r"_\d+$", "", game["names"][0]) if game["names"] else recomp["name"]
        return next(n for n in [base] + [f"{base} {number}" for number in range(2, 99)] if n.lower() not in used)


SYSTEMS = {"gcn": "GameCube", "nds": "DS", "x360": "Xbox 360", "gameboy": "Game Boy"}      # Quiver's names of the folders


def n64_names(places):
    """16.6: the game that a recomp names its N64 save by: one program can hold more than one game (Zelda64Recompiled: mm.n64.us.1.0.bin)."""
    import quiver
    found = [re.match(r"(?i)([a-z0-9]+)\.n64\.", f.name) for p in places for f in ([p] if p.is_file() else p.glob("*.n64.*") if p.is_dir() else [])]
    return list(dict.fromkeys(quiver.N64_NAMES[m[1].lower()] for m in found if m and m[1].lower() in quiver.N64_NAMES))


def system_of(group):
    """16.5: the system of a linked game, for a list: by its Switch title, Quiver's folder of a port, or the emulator's folder. "" = not known."""
    import quiver
    title = str(group.get("SwitchTitle") or "")

    if title:
        return "Switch 2" if title.startswith("04") else "Switch"

    texts = [text.replace("\\", "/") for c in group.get("Copies") or [] if isinstance(c, dict) for key, text in c.items() if key.startswith("Path") and isinstance(text, str)]
    port = next((found[1] for found in (re.search(r"(?i)/ports/([^/]+)/", text) for text in texts) if found), "")
    return SYSTEMS.get(port.lower(), port) or next((one.system for one in quiver.LAYOUTS for text in texts if one.unit_of(text)), "") or (
        "GameCube" if any(re.search(r"(?i)/gc/[a-z]{3}/card [ab]", text) for text in texts) else "")


def find(sm, config, platform):
    """
    (offers, [why something that looks alike is not offered]). Reads only. An offer: {"key", "group", "title", "new", "exclude", "adds", "copies": all places here with
    how much is in them, "entries", "state": same | empty (one has no save yet) | different, "sure", "doubt", "why"}.
    """
    settings = config.get("Settings", {})

    if not settings.get("KeepInStep", True):
        return [], []

    look = Finder(sm, config, platform)

    for part in (look.like_the_others, look.new_ones, look.of_titles):
        try:
            part()
        except Exception as error:                          # it only proposes something: never a reason to stop
            sm.plog.info("LINKS    %s could not be looked at (%s: %s)", part.__name__, error.__class__.__name__, error, exc_info=True)

    look.offers.sort(key=lambda o: (not o["sure"], o["group"].lower()))
    offered = {o["group"] for o in look.offers}
    return look.offers, [why for name, why in look.no if name not in offered]


# ---------------------------------------------------------------- the screen
def show(sm, platform, offers, first=1, ask=True):
    """The list. In gaming mode a link is one line to mark, and what it links stands above the list."""
    import newgames
    says = {"same": "Both hold the same save now.", "empty": "One of them has no save yet: it gets the other one's.", "different": "The saves are different: you choose which one goes on."}
    big = ask and sm.BIG_STATE.get("ask")

    if big:
        for one in offers:
            last = ", ".join(f"{c['name'][:18]} {sm.day_text(c['newest']) if c['files'] else 'no save yet'}" for c in one["copies"])
            print("- " + newgames.squeeze(f"{one['group'][:24]}: {last}", 80))

    for number, one in enumerate(offers, start=first):
        doubt = f"   (not certain: {one['doubt']})" if one["doubt"] else ""
        names = " + ".join(c["name"] for c in one["copies"])

        if big:
            print(newgames.squeeze(f" {number}  {one['group'][:36]}: {names[:28]}{'   (not certain)' if doubt else ''}", 82))
            continue

        print(f"\n {number:>2}  {one['group']}: {names}{doubt}")

        for copy in one["copies"]:
            added = next((a for a in one["adds"] if a["copy"] == copy["name"]), None)
            saved = f"{copy['files']} file{'' if copy['files'] == 1 else 's'}, last changed {sm.day_text(copy['newest'])}" if copy["files"] else "no save yet"
            print(f"       {copy['name']}: {saved}" + (f"; program: {', '.join(added['process'][:3]) or 'not known'}" if added else "; linked already"))
            print(f"            {newgames.where(sm, platform, copy['path'])}")

        print(f"       {one['why'][:1].upper() + one['why'][1:]}. {says[one['state']]}")


def show_no(no):
    if no:
        print("\nNot proposed, because they are not the same save:")
        print("\n".join(f"  {why}" for why in no[:6]) + (f"\n  ... and {len(no) - 6} more" if len(no) > 6 else ""))


def ask_about(sm, config, platform, offers):
    """Shows what can be linked, a page at a time, and does what you answer. Enter changes nothing."""
    import newgames
    start, page, said, seen = 0, BIG_PAGE if sm.BIG_STATE.get("ask") else PAGE, "", set()

    while offers:
        start = start if start < len(offers) else 0
        shown_now, first = offers[start:start + page], start + 1
        sure, only = [o for o in shown_now if o["sure"]], len(offers) == 1
        print("\n" + "=" * 60)
        print(f" Games in an emulator and as a recomp: {len(offers)} not linked")
        print("=" * 60)
        print(said) if said else None
        show(sm, platform, shown_now, first)
        print("\nLinked = both programs carry on with the same save. Both saves are kept first.")
        every = f"   A = link {'the certain one' if len(sure) == 1 else f'all {len(sure)} certain ones'}" if sure else ""
        more = f"   M = show the other {len(offers) - len(shown_now)}" if len(offers) > len(shown_now) else ""
        answer = sm.ask(f"\nLink {'it' if only else 'which'}? Enter = later{every}   numbers = link these{more}   N = never ask about {'it' if only else 'some'}: ").strip().lower()

        if not answer:
            print("\nNothing was linked. They stay in this list.")
            return

        if answer == "m" and more:
            start += page
            continue

        if answer == "n":
            gone, said = never(sm, config, shown_now, first), ""
        else:
            picks = sure if answer == "a" and sure else newgames.picked(answer, shown_now, first)

            if not picks:
                said = f"'{answer[:20]}' is no number of this list. Nothing was changed."
                continue

            picks = [one for one in picks if one["sure"] or sm.ask(
                f"\n{one['group']} is not certain: {one['doubt']}.\nAre {' and '.join(c['name'] for c in one['copies'])} the same game, of the same region? [y/N]: ").strip().lower() == "y"]
            gone, said = link(sm, config, platform, picks) if picks else [], ""

            if not picks:
                said = "Nothing was linked."

        seen |= set(gone)
        offers = [o for o in (find(sm, config, platform)[0] if gone else offers) if o["key"] not in seen]

        if offers and gone and answer != "n":
            sm.ask("\nPress Enter to go on with the others...")

    remember(sm, config, platform, [])
    print("\nNothing is left to link here.")


def never(sm, config, offers, first):
    """"Never ask about it": one setting for all devices, the one of the new games. Returns the keys."""
    import newgames
    picks = offers

    if len(offers) > 1:
        print("\nNever ask again about linking:")
        print("\n".join(f" {number}  {one['group'][:28]}: {' + '.join(c['name'] for c in one['copies'])[:36]}" for number, one in enumerate(offers, start=first)))
        picks = newgames.picked(sm.ask("\nWhich ones? numbers = never ask about these   Enter = none: "), offers, first)

    if not picks or not newgames.not_proposed(sm, config, [p["key"] for p in picks]):
        return []

    sm.plog.info("LINKS    never ask about: %s", ", ".join(p["group"] for p in picks))
    print(f"\nNoted for all your devices: {', '.join(p['group'] for p in picks)}. To be asked again: take the line out of NotProposed in Games.json (Settings).")
    return [p["key"] for p in picks]


# ---------------------------------------------------------------- your yes
def change_for(sm, picks, platform):
    """change(data) for edit_games_json: all links in one go. It looks again: a place that is there by now is left alone. change.done = the groups it linked."""
    import newgames
    key = "Path" + suffix_of(platform)
    process = "Process" + suffix_of(platform)

    def change(data):
        change.done, groups = [], data.setdefault("Settings", {}).setdefault("StepGroups", [])

        for one in picks:
            group = next((g for g in groups if isinstance(g, dict) and str(g.get("Name")).lower() == one["group"].lower()), None)

            if one["new"]:
                if group is not None or one["title"] and any(str(g.get("SwitchTitle") or "").upper() == one["title"] for g in groups if isinstance(g, dict)):
                    continue                                # another device linked it meanwhile: the next look knows that

                group = {"Name": one["group"], **({"SwitchTitle": one["title"]} if one["title"] else {}), **({"Exclude": one["exclude"]} if one["exclude"] else {}), "Copies": []}
            elif group is None or group.get("Off"):
                continue

            copies = group.setdefault("Copies", [])
            named = {str(c.get("Name")): c for c in copies if isinstance(c, dict)}

            if any(named.get(a["copy"], {}).get(key) for a in one["adds"]):
                continue

            for add in one["adds"]:
                copy = named.get(add["copy"])

                if copy is None:
                    copy = {"Name": add["copy"]}
                    copies.append(copy)

                copy[key] = newgames.where(sm, platform, add["path"])
                copy.update({"Form": add["form"]} if add.get("form") else {})
                known = {str(n).lower().removesuffix(".exe") for n in text_of(copy.get("Process")) + text_of(copy.get(process))}
                extra = [n for n in add["process"] if n.lower().removesuffix(".exe") not in known]

                if extra:
                    copy[process] = text_of(copy.get(process)) + extra

            if one["new"]:
                groups.append(group)

            change.done.append(one["group"])

        if not change.done and not groups:
            data["Settings"].pop("StepGroups")

        return None if change.done else False

    change.done = []
    return change


def keep_first(sm, settings, platform, device, one):
    """
    Before the first step of a new link: every save it is about, as a version of the game: Versions/<date>__<device>__BeforeLink-<program> (a card under the name of
    the entry's own file, so that it can be put back). Raises OSError when a copy is not whole; nothing is linked then.
    """
    import instep
    root, _ = sm.choose_backup_root(settings, platform)
    game = next((g for g in sm.known_games(settings, platform) if g["Name"] == one["entry"]), None)
    source = sm.resolve_source(game, settings, platform) if game else None
    above = Path(source) if source and not one["title"] and Path(source).is_dir() else None      # the entry's folder may lie some folders above the save
    below = next((Path(c["path"]).relative_to(above).as_posix() + "/" for c in one["copies"] if above and above in Path(c["path"]).parents), "")

    for copy in one["copies"]:
        path = Path(copy["path"])
        files = instep.files_of(sm, {"path": path}, one["exclude"])

        if not files:
            continue

        if not (root and game):                             # no entry, so no versions: beside the other safety copies of keep in step
            instep.keep_safe(sm, {"name": one["group"]}, {"name": copy["name"]}, files)
            continue

        versions = sm.game_dir(root, game["Name"]) / "Versions"
        files = {below + name if name else Path(source or path).name: file for name, file in files.items()}

        if sm.kept_already(versions, files, game, settings):
            continue

        target = versions / sm.make_stamp(f"{sm.safe_name(device)}__{KEPT_AS}-{sm.safe_name(copy['name'])}")
        half, number = target.with_name(target.name + ".partial"), 1

        while target.exists() or half.exists():
            number += 1
            target = versions / sm.make_stamp(f"{sm.safe_name(device)}__{KEPT_AS}-{sm.safe_name(copy['name'])}-{number}")
            half = target.with_name(target.name + ".partial")

        try:
            for name, file in files.items():
                (half / name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(file, half / name)

            if not sm.same_files(files, sm.list_files(half, [], [])):
                raise OSError(f"the copy of the save of {copy['name']} is not the same as the save. Is the game open?")

            sm.rename_version(half, target)
        except OSError:
            shutil.rmtree(half, ignore_errors=True)
            raise


def link(sm, config, platform, picks):
    """
    Your yes: both saves of each are kept, all links in one change of Games.json, then a first step. Two saves that differ are never decided here: you choose, with the
    comparison, now or later in NEEDS YOU (nothing of that game is sent or fetched until then). Returns the keys that are offers no more.
    """
    import instep
    settings = config.get("Settings", {})
    device, good = sm.get_device_name(settings, platform), []

    with sm.save_turn("backup", 60) as one_turn, sm.save_turn("instep", 60) as mine:      # the watcher may not make a step between these
        if not one_turn or not mine:
            print("\nNot done: another Game Save Manager is busy with the saves. Try again in a moment.")
            return []

        for one in picks:
            try:
                keep_first(sm, settings, platform, device, one)
                good.append(one)
            except OSError as error:
                sm.plog.warning("LINKS    %s: not linked, its saves could not be kept first (%s)", one["group"], error)
                print(f"\n{one['group']}: not linked, because its saves could not be kept first ({error}).")

        if not good:
            return []

        state = instep.load_state(sm, device)               # from another life of this link: "the same as then" would let one of them win without a question

        for one in good:
            (state.get("groups") or {}).get(one["group"], {}).pop("digest", None)

        instep.save_state(sm, device, state)
        change = change_for(sm, good, platform)
        copy = sm.edit_games_json(change)
        done = change.done if copy else []

        if not done:
            print("\nNothing was changed: they are linked by now, or could not be written.")
            return [one["key"] for one in good]

        sm.plog.info("LINKS    linked on this device: %s", ", ".join(done))

        for one in good:
            if one["group"] in done:
                sm.note_event(device, "joined", one["group"], "linked on this device: " + ", ".join(c["name"] for c in one["copies"]))

        print(f"\nLinked: {', '.join(done)}   (the old Games.json is kept as {copy.name})")
        fresh = sm.expand_games(sm.load_config(), platform)
        config.clear()
        config.update(fresh)
        settings = config.get("Settings", {})
        results = {group["name"]: (what, name, why) for group, what, name, why in sm.step_now(settings, platform, "a new link")}

    for name in done:
        what, winner, why = results.get(name, ("later", None, ""))
        print("  " + name + ": " + {"same": "both hold the same save.", "copy": f"the save of {winner} is in both now.", "ask": "the saves are different.",
                                    "open": f"brought in step later, something is open ({why}).", "failed": f"could not be copied: {why}"}.get(what, "brought in step later."))

    asks = [name for name in done if results.get(name, ("",))[0] == "ask"]

    if asks:
        print("\nNothing was replaced. Which save goes on? (Enter = it waits in NEEDS YOU, and nothing of that game is sent until then)")
        instep.ask_waiting(sm, settings, platform, asks)

    sm.finish_linked(config, platform)                      # both entries get the save that they hold now
    return [one["key"] for one in good]


# ---------------------------------------------------------------- what the last look found (State/<device>-newgames.json, with the new games)
def remember(sm, config, platform, offers):
    """Keeps the offers for the menus, the watcher and the panel. Never raises."""
    import newgames
    device = sm.get_device_name(config.get("Settings", {}), platform)
    notes = newgames.read_notes(sm, device)

    if notes.get("links") != offers and (offers or notes.get("links")):
        newgames.write_notes(sm, device, dict(notes, links=offers))


def noted(sm, config, platform):
    """The offers of the last look that are still open: one small file is read."""
    import newgames
    settings = config.get("Settings", {})

    if not settings.get("FindNewGames", True) or not settings.get("KeepInStep", True):
        return []

    gone, key = newgames.refused(settings), "Path" + suffix_of(platform)
    here = {(str(g.get("Name")), str(c.get("Name"))) for g in settings.get("StepGroups") or [] if isinstance(g, dict) for c in g.get("Copies") or [] if isinstance(c, dict) and c.get(key)}
    return [o for o in newgames.read_notes(sm, sm.get_device_name(settings, platform)).get("links") or [] if isinstance(o, dict) and o.get("group") and o.get("adds")
            and o.get("key") not in gone and not all((o["group"], a.get("copy")) in here for a in o["adds"])]


def run(sm, config, platform, quiet_when_none=False):
    """Looks and asks (instep --link)."""
    if not config.get("Settings", {}).get("KeepInStep", True):
        print("Keep in step is switched off (Settings: KeepInStep), so nothing can be linked.")
        return 0

    offers, no = find(sm, config, platform)
    remember(sm, config, platform, offers)

    if offers:
        ask_about(sm, config, platform, offers)
    elif not quiet_when_none:
        print("\nNothing to link: no game is on this device both in an emulator and as a recomp without being linked.")

    if not quiet_when_none:
        show_no(no)

    return 0
