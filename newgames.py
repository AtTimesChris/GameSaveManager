"""
16.0  New games: games on this device that have a save and no place in Games.json yet are found and proposed; your one yes adds them.
    python savemanager.py newgames          looks, shows what was found, and asks (a yes adds the games and makes their first backup)
    python savemanager.py newgames --list   only shows it
    python savemanager.py newgames --cloud  also the games whose save Steam Cloud keeps (16.4: left out otherwise; setting NewGamesSteamCloud)
    python savemanager.py newgames --look   used by the watcher: looks and remembers what was found, asks nothing and changes nothing
Where it looks: only where something is known already, never through a drive, and never on the internet or the NAS:
  1  Quiver Launcher's ports that are in no entry of Games.json (quiver.check)
  2  the ready-made entries of Games.catalogue.json whose save folder is here
  3  games of your list without a save folder on this device: the folder of the other device, in the place where it is on this one (Proton's little
     Windows on the Deck, your user folder on the PC, Steam's userdata)
     16.7: first of all, on the Deck, the emulators of your list where EmuDeck keeps their saves
  4  the games Steam has installed here, by their Steam number: the files that Steam Cloud lists for it, its userdata/<you>/<number>/remote folder, and
     on the Deck the game's own Proton folder
Nothing is added without a yes. "Not certain" is never part of "add all certain ones". "Never ask about it" is remembered for all devices
(Settings.NotProposed). A whole AppData, home, Steam or Quiver folder is never a save place, nor one that touches the save of another game. A game
that has a save on the NAS already gets no first backup: that save is not replaced, you choose.
16.0 also: a game of an emulator that is here as a recomp too, and is not linked (linking.py), is shown after the new games.
What was found is kept in State/<device>-newgames.json, so the menus, the watcher and the Deck's panel only read a small file: seen().
"""
import json, os, re, sys, time
from datetime import datetime
from pathlib import Path

LIMITS = {"seconds": 20, "folders": 4000, "files": 3000, "bytes": 500 * 1024 ** 2}      # the first two: of one look; the others: of one save
AGAIN, SOONER = 20 * 3600, 3600                             # seconds: a look a day, and an hour after the last one when a game was installed or started for the first time
PAGE, BIG_PAGE = 15, 6                                      # games on one screen (gaming mode: with their folders above them, nothing to scroll)
SAVE_EXTS = (".sav", ".dat", ".save", ".sl2", ".bin", ".srm", ".profile")           # findsaves.SAVE_EXTS without what settings are made of as well
WINDOWS_BASES = ("AppData/Local", "AppData/Roaming", "AppData/LocalLow", "Documents", "Documents/My Games", "Saved Games")


def notes_file(sm, device):
    return sm.SCRIPT_DIR / "State" / f"{sm.safe_name(device)}-newgames.json"


def read_notes(sm, device):
    try:
        data = json.loads(notes_file(sm, device).read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def write_notes(sm, device, notes):
    try:
        sm.write_json_atomic(notes_file(sm, device), notes, ensure_ascii=False)
        return True
    except OSError:
        return False


def key_of(path):
    return os.path.normcase(os.path.abspath(str(path))).rstrip("\\/")


def touch(a, b):
    """Two keys: the same folder, or one inside the other."""
    return a == b or a.startswith(b + os.sep) or b.startswith(a + os.sep)


def name_key(name):
    """The words of a name, the same on every device: 'The Witcher III' and 'Witcher 3' are one. What other alphabets write counts as well."""
    import moved, steamsetup
    return " ".join(steamsetup.name_tokens(name) + [moved.foreign(name)]).strip() or str(name).lower()


def refused(settings):
    """The names you said "never ask about it" to (shared by all devices)."""
    return {str(name) for name in settings.get("NotProposed") or ()}


def number_of(game):
    return str(game.get("SteamAppID") or "").strip()


# ---------------------------------------------------------------- the look
class Look:
    """One look. Reads only."""
    def __init__(self, sm, config, platform):
        import healthcheck, moved
        self.sm, self.config, self.platform, self.settings = sm, config, platform, config.get("Settings", {})
        self.key, self.found, self.cut, self.folders = sm.source_key(platform), [], "", LIMITS["folders"]
        self.until = time.monotonic() + LIMITS["seconds"]
        self.short, self.cloud, self.tell = "", [], lambda text: None      # 16.4: a part that was not finished; the games left out because Steam Cloud keeps them; how far it is
        self.raw = [g for g in sm.read_games_json()[0].get("Games") or [] if isinstance(g, dict) and g.get("Name")]
        self.refused, self.stamps = refused(self.settings), {}

        try:
            self.user = healthcheck.steam_user_folder(sm, platform)        # the profile that logged in last, never another one's
        except Exception as error:
            self.user = None
            sm.plog.info("NEWGAMES Steam's folder could not be read (%s)", error)

        self.steam_home = self.user.parents[1] if self.user else None
        roots = [self.settings.get(name, {}).get(platform) for name in ("BackupRoots", "FallbackRoots")]
        self.ours = [key_of(sm.expand_path(text, self.settings, platform)) for text in roots if text] + [key_of(sm.SCRIPT_DIR)]
        self.taken, self.names = {}, set()                  # {place: the game it belongs to}; the names of the backup folders

        for place in moved.all_places(sm, {"Games": self.raw}, self.settings, platform):
            self.take(place["path"], place["name"])

        for game in config.get("Games", []) + self.raw:
            self.names |= {sm.safe_name(str(game[k])).lower() for k in ("Name", "EntryName") if game.get(k)}

            for path in [p for _, p in sm.save_locations(game, self.settings, platform)] + [c["path"] for c in game.get("SwitchCopies") or []]:
                self.take(path, game["Name"])

    def take(self, path, name):
        key = key_of(path)

        if key not in self.taken:
            self.taken[key] = name

            if not any(touch(key, own) for own in self.ours[:1]):      # a place on the NAS is not looked at
                self.taken.setdefault(os.path.normcase(os.path.realpath(key)), name)

    def time_left(self):
        if time.monotonic() > self.until:
            self.cut = self.cut or f"{LIMITS['seconds']} seconds"
        elif self.folders <= 0:
            self.cut = self.cut or f"{LIMITS['folders']} folders"

        return not self.cut

    def entries(self, folder):
        """The names in one folder: [os.DirEntry]; [] when it cannot be read or the look has reached its limit."""
        if not self.time_left():
            return []

        self.folders -= 1

        try:
            with os.scandir(folder) as listing:
                return list(listing)
        except OSError:
            return []

    def measure(self, path):
        """What is in a save place: {"files", "bytes", "newest", "saves": files that are more than settings, "like": files named as saves mostly are}."""
        import quiver
        found, todo = {"files": 0, "bytes": 0, "newest": 0, "saves": 0, "like": 0, "all": True}, [str(path)]

        def count(name, info):
            found["files"] += 1
            found["bytes"] += info.st_size
            found["newest"] = max(found["newest"], info.st_mtime)
            found["saves"] += not quiver.NOISE.search(name)
            found["like"] += name.lower().endswith(SAVE_EXTS)

        try:
            if os.path.isfile(path):
                count(os.path.basename(path), os.stat(path))
                return found
        except OSError:
            return found

        while todo and found["files"] < LIMITS["files"]:
            for entry in self.entries(todo.pop()):
                try:
                    if entry.is_dir(follow_symlinks=False):
                        todo.append(entry.path)
                    elif entry.is_file():
                        count(entry.name, entry.stat())
                except OSError:
                    continue

        found["all"] = not todo and found["files"] <= LIMITS["files"] and not self.cut
        return found

    # ---- may this be proposed?
    def broad(self, path, install=None):
        """A whole home, AppData, Documents, Steam, Quiver or game folder, or anything around one, is never a save place."""
        import quiver
        home, roaming, local = quiver.homes()
        bases = [home / b for b in WINDOWS_BASES] + [home, roaming, local, home / "OneDrive" / "Documents", home / "OneDrive" / "Documents" / "My Games",
                 home / ".config", home / ".local" / "share", home / ".var" / "app", quiver.quiver_folder(self.settings, self.platform, self.raw), self.steam_home, self.steam_home and self.steam_home / "steamapps" / "common", self.user, install]
        inner = re.match(r"(.*[\\/]drive_c)(?:[\\/]|$)", str(path))
        bases += [Path(inner.group(1)) / "users" / "steamuser" / b for b in WINDOWS_BASES] + [Path(inner.group(1)) / "ProgramData"] if inner else []
        mine = {key_of(path), os.path.normcase(os.path.realpath(path))}
        keys = {key for base in bases if base for key in (key_of(base), os.path.normcase(os.path.realpath(base)))}
        return Path(path).parent == Path(path) or any(key == one or key.startswith(one + os.sep) for key in keys for one in mine)

    def fits(self, path, install=None, emulator=False):
        """"" or why this place cannot be the save place of a new game. emulator (16.5): another entry of an emulator may lie in it or around it, as on the PC."""
        keys = {key_of(path), os.path.normcase(os.path.realpath(path))}

        if self.broad(path, install):
            return "a whole folder of many programs"

        if any(touch(key, own) for key in keys for own in self.ours):
            return "a backup folder, or this program's own"

        shared = {g["Name"] for g in self.raw if g.get("Platform") == "Emulators"} if emulator else ()
        owner = next((name for place, name in self.taken.items() if any(touch(key, place) for key in keys) and (name not in shared or place in keys and emulator != "same")), None)
        return f"it belongs to {owner}" if owner else ""

    def offer(self, name, paths, why, fields, sure=True, doubt="", entry=None, install=None, program="", emulator=False):
        """Adds one proposal, when nothing speaks against it."""
        sm, key = self.sm, name_key(entry or name)
        paths = [Path(p) for p in paths]

        if key in self.refused or any(key == p["key"] for p in self.found) or not self.time_left():
            return

        no = next((no for no in (self.fits(p, install, emulator) for p in paths) if no), "")

        if not entry and sm.safe_name(name).lower() in self.names:      # two games with one backup folder
            no = no or "a game with that name is in the list"

        if no:
            sm.plog.info("NEWGAMES %s is not proposed (%s): %s", name, no, paths[0])
            return

        sizes = [self.measure(p) for p in paths]
        files, size = sum(s["files"] for s in sizes), sum(s["bytes"] for s in sizes)

        if not files:
            return                                          # not played yet

        if not all(s["all"] for s in sizes) or size > LIMITS["bytes"]:
            doubt = doubt or f"very large for a save: {sm.human_size(size)}{'' if all(s['all'] for s in sizes) else ' or more'}"
        elif not any(s["saves"] for s in sizes):
            doubt = doubt or "only settings are in it"

        for path in paths:                                  # the next one may not have the same place
            self.take(path, entry or name)

        self.names.add(sm.safe_name(name).lower())
        self.found.append({"key": key, "name": entry or name, "entry": entry, "path": str(paths[0]), "more": [str(p) for p in paths[1:]], "why": why, "sure": sure and not doubt,
                           "doubt": doubt, "files": files, "bytes": size, "newest": max(s["newest"] for s in sizes), "program": program, "fields": fields})

    # ---- what is in your list already
    def place_here(self, game):
        return bool(self.sm.resolve_source(game, self.settings, self.platform)) or any(game.get(k + ("" if self.key == "Source" else self.platform)) for k in (
            "SwitchSource", "SwitchRyujinxSource", "PerGameSource", "PerFileSource"))

    def known(self, name):
        """(the entry of this name, "same" | "like" | "number"): the same words; much like it; much like it, but with another number (a part 2). An emulator
        or a recomp of a game is not the game itself."""
        import moved, steamsetup
        words, best, signs = steamsetup.name_tokens(name), (None, "", (-1, 0)), moved.foreign(name)

        if not hasattr(self, "words"):                      # once: 200 games of Steam against 400 of the list are 80,000 comparisons
            self.words = [(g, steamsetup.name_tokens(g["Name"]), moved.foreign(g["Name"])) for g in self.raw if not (
                steamsetup.recomp_like(g) or g.get("Platform") == "Emulators" or str(g["Name"]).startswith("zEmu_") or g.get("SwitchTitleID"))]

        for game, other, its_signs in self.words:
            if signs != its_signs and not (re.search("[a-z]", " ".join(words)) and re.search("[a-z]", " ".join(other))):
                continue                                    # two Japanese names of which only a number is left

            score, numbers = steamsetup.similarity(words, other), [{w for w in one if w.isdigit()} for one in (words, other)]
            how = "same" if score == 1 else "like" if numbers[0] == numbers[1] else "number"
            rank = (("number", "like", "same").index(how), score)      # an entry that is this game goes before one that is only like it

            if score >= steamsetup.ASK_SCORE and rank > best[2]:
                best = (game, how, rank)

        return best[:2]

    # ---- 1: Quiver
    def quiver(self):
        import quiver
        root = quiver.quiver_folder(self.settings, self.platform, self.raw)

        if not root:
            return

        self.watch(root / "Ports", root, *quiver._folders(root / "Ports"))      # a new port makes a folder in the one of its system

        until = time.monotonic() + LIMITS["seconds"] / 2    # 16.4: it took all the time, and nothing after it was ever looked at

        def go_on(number, of):
            self.tell(f"{number} of {of}") if number % 10 == 0 or number == of else None
            self.short = self.short or ("" if time.monotonic() < until else f"{number - 1} of {of} ports of Quiver")
            return not self.short

        for kind, port, name, _, _ in quiver.check(self.sm, {"Settings": self.settings, "Games": self.raw}, self.platform, root, go_on):
            place = next((p[0] for p in port["places"] if p[1]), None)
            name = f"yRecomp_{port['name']}" if kind == "missing" else name
            entry = self.sm.find_raw_game({"Games": self.raw}, name or "")

            if not place or kind not in ("missing", "moved") or entry and self.place_here(entry) or kind == "moved" and not entry:
                continue

            fields = {} if entry else {"Platform": "Recomp"}
            fields.update({"Process": port["exe"]} if port["exe"] else {})
            doubt = "" if kind == "missing" or port["exe"] and port["exe"].lower() in map(str.lower, self.sm.process_names(entry)) else "is this port the same game?"
            self.offer(name, [place], "Quiver Launcher's port keeps its save there", fields, doubt=doubt, entry=entry and entry["Name"], install=port["install"], program=port["exe"])

    # ---- 2: the catalogue
    def catalogue(self):
        try:
            listed = json.loads(self.sm.CATALOGUE_FILE.read_text(encoding="utf-8-sig"))["Games"]
        except (OSError, ValueError, KeyError, TypeError):
            return

        for game in listed:
            if not isinstance(game, dict) or not game.get("Name") or self.platform in (game.get("SkipOn") or []) or not self.time_left():
                continue

            suffix = "" if self.key == "Source" else self.platform
            texts = [v for one in game.get("Locations") or [game] if isinstance(one, dict) for k, v in one.items() if k.endswith("Source" + suffix)]
            paths = [Path(p) for _, p in self.sm.save_locations(game, self.settings, self.platform)]

            if not paths or self.sm.unresolved_variables(texts, self.settings, self.platform):
                continue

            there = [p for p in paths if p.is_absolute() and p.exists()]
            entry, how = self.known(game["Name"]) if there else (None, "")

            if not there or how == "like" or entry and how == "same" and (self.place_here(entry) or game.get("Locations")):
                continue

            if how == "same":                               # in your list, without a place here
                doubt = "" if str(entry.get("Source", "")).lower() == str(game.get("Source", "")).lower() else "its folder in your list is another one than in the ready-made entry"
                self.offer(entry["Name"], there, "the ready-made entry of this game names this folder", {self.key: game[self.key]}, doubt=doubt, entry=entry["Name"])
            else:
                doubt = f"another part of {entry['Name']}?" if how == "number" else ""
                self.offer(game["Name"], there, "a ready-made entry of the catalogue", {k: v for k, v in game.items() if k != "Name"}, doubt=doubt,
                           program=", ".join(self.sm.process_names(game)[:1]))

    # ---- Steam, for 3 and 4
    def steam(self):
        """{number: {"name", "apps": the steamapps folder, "install"}} of the games Steam has installed here (read once)."""
        if not hasattr(self, "apps"):
            import healthcheck
            from concurrent.futures import ThreadPoolExecutor
            self.apps, self.libraries = {}, []

            if self.user:
                self.listed = {e.name for e in self.entries(self.user) if e.name.isdigit()}
                # The PC: only what Steam keeps files of (a manifest for each of 170 games is a lot to read); the Deck: a game's name may be all that is known
                installed = healthcheck.steam_installed(self.steam_home, self.listed if self.platform == "Windows" else None)
                self.libraries = sorted({apps for apps, _ in installed.values()} | {self.steam_home / "steamapps"})
                numbers = sorted(installed)

                with ThreadPoolExecutor(max_workers=8) as pool:
                    texts = pool.map(lambda n: healthcheck.text_vdf(installed[n][0] / f"appmanifest_{n}.acf"), numbers)
                    names = {n: healthcheck.vdf_part(text, "AppState", "name") for n, text in zip(numbers, texts)}

                self.apps = {n: {"name": names[n], "apps": installed[n][0], "install": installed[n][1] and installed[n][0] / "common" / installed[n][1]}
                             for n in numbers if isinstance(names[n], str) and names[n]}
                self.watch(self.user, *self.libraries, *[apps / "compatdata" for apps in self.libraries])

        return self.apps

    def cloud_list(self, number):
        """The files that Steam Cloud keeps of a game, as its remotecache.vdf names them: {name: its "root" number}."""
        import healthcheck

        if not self.user or number not in self.listed:
            return {}

        cache = next((part for part in healthcheck.text_vdf(self.user / number / "remotecache.vdf").values() if isinstance(part, dict)), {})
        return {name: str(healthcheck.vdf_part(entry, "root") or 0) for name, entry in cache.items()
                if isinstance(entry, dict) and healthcheck.vdf_part(entry, "persiststate") in ({}, "", "0")}

    # ---- 3: in your list, but without a place on this device
    def known_here(self):
        away = self.sm.put_away(self.settings, self.platform)

        for game in self.raw:
            if (self.place_here(game) or game.get("Locations") or game.get("Virtual") or game["Name"] in away or self.platform in (game.get("SkipOn") or [])
                    or not any(isinstance(game.get(k), str) and game[k].strip() for k in ("Source", "SourceSteamDeck", "SourceLinux"))):
                continue

            places, by_name = self.places_of_the_other(game)

            if places:
                fields = {"SteamAppID": int(by_name)} if by_name.isdigit() else {}
                self.offer(game["Name"], places[:1], "in your list already; the folder of your other device, as it is on this one", fields,
                           doubt="" if len(places) == 1 else f"it is in {len(places)} places here", entry=game["Name"])

    def emudeck(self):
        """16.5: the emulators of your list that have no place on this Deck, where EmuDeck keeps their saves: the same folder in them as on the PC. Only what is there."""
        import steamsetup
        home, sm, used = Path.home(), self.sm, set()
        texts = [str(v) for g in self.raw for k, v in g.items() if k.endswith(self.platform) and isinstance(v, str)]
        roots = [Path(m[1]) for m in (re.match(r"(.+/Emulation)(?:/|$)", sm.expand_path(t, self.settings, self.platform).replace("\\", "/")) for t in texts) if m] + [home / "Emulation"]
        roots += [Path(e.path) / "Emulation" for top in EMUDECK_CARDS if os.path.isdir(top) for e in self.entries(top)]
        roots = list(dict.fromkeys(r for r in roots if (r / "saves").is_dir()))
        self.tell_folders(roots, home)
        whole = {name for g in self.raw for name in replaces(g)}      # 16.6: an emulator that has an entry with a game for each save: never as a whole as well
        away = sm.put_away(self.settings, self.platform)

        for game in self.raw if roots else ():
            if game["Name"] in whole or not steamsetup.emulator_entry(game) or game.get("Locations") or self.place_here(game) or self.platform in (game.get("SkipOn") or []) or game["Name"] in away:
                continue

            for kind in ("Source", "PerFileSource", "PerGameSource"):
                theirs, words = str(game.get(kind) or "").replace("\\", "/").rstrip("/"), sm.safe_name(f"{game['Name']} {game.get('Process')}").lower()

                for word, anchor, in_emulation, at_home in EMUDECK:
                    inner = re.search(rf"(?i){anchor}(/.*)?$", theirs) if theirs and word in words else None

                    if not inner:
                        continue

                    places = [self.right_case(base, inner[1] or "") for base in [r / one for r in roots for one in in_emulation] + [home / one for one in at_home] if base.is_dir()]
                    places, unsure = self.azahar_here(places) if word == "azahar" else (places, "")
                    place = next((p for p in places if p and (replaces(game) or os.path.realpath(p) not in used)), None)

                    if place:
                        used.add(os.path.realpath(place))
                        known = len(self.found)
                        self.offer(game["Name"], [place], "the emulator's save folder on this Deck (EmuDeck)", {}, doubt=self.other_card(place) if word == "pcsx2" and kind == "PerGameSource" else unsure, entry=game["Name"],
                                   emulator="same" if replaces(game) else True)

                        if kind != "Source" and len(self.found) > known:
                            self.found[-1].update(place=kind + self.platform, games=games_of(sm, game, place))

                    break

        self.switch_emulators(roots, used)

    def azahar_here(self, places):
        """16.7: (these places with the one that Azahar itself names first, the doubt): EmuDeck's "saves" can be a link to its storage, or an older copy beside it."""
        home, named = Path.home(), []

        for ini in (home / ".config/azahar-emu/qt-config.ini", home / ".var/app/org.azahar_emu.Azahar/config/azahar-emu/qt-config.ini"):
            try:
                text = ini.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue

            own = re.search(r"(?mi)^(?:\w+\\)?sdmc_directory\s*=\s*(.+?)\s*$", text)
            named += [Path(own[1].strip('"'))] if own and re.search(r"(?mi)^(?:\w+\\)?use_custom_storage\s*=\s*true", text) else []

        first = [p for p in places if p and any(str(p).startswith(str(n).rstrip("/") + os.sep) for n in named)]
        places = first + [p for p in places if p and p not in first]
        real = {os.path.realpath(p) for p in places if "azahar" in str(p).lower()}
        return places, "" if len(real) < 2 or first else f"Azahar has {len(real)} folders with saves here: is this the one it plays with"

    def switch_emulators(self, roots, used):
        """16.7: Lichii on this Deck: its folder of a player in EmuDeck's saves, for the entry that your PC has."""
        import copy
        sm, away = self.sm, sm_away(self)

        for game in self.raw:
            words = f"{game['Name']} {game.get('Process')}".lower()
            row = next((places for word, places in SWITCH_DECK if word in words), ())

            if not row or not isinstance(game.get("SwitchSource"), str) or self.place_here(game) or self.platform in (game.get("SkipOn") or []) or game["Name"] in away:
                continue

            players = [Path(e.path) for root in roots for one in row if (root / one).is_dir() for e in self.entries(root / one) if re.fullmatch("[0-9A-Fa-f]{32}", e.name) and e.is_dir()]
            players = [p for p in players if os.path.realpath(p) not in used and any(re.fullmatch("[0-9A-Fa-f]{16}", e.name) for e in self.entries(p))]

            if not players:
                continue

            place = max(players, key=lambda p: self.measure(p)["newest"])
            before = {g["Name"] for g in self.config.get("Games", [])}

            with_it = dict(copy.deepcopy({k: v for k, v in self.config.items() if not k.startswith("_")}), Games=[dict(copy.deepcopy(game), **{"SwitchSource" + self.platform: str(place)})])
            games = [g["Name"] for g in sm.expand_switch(with_it, self.platform)["Games"] if any((place / e).is_dir() for e in [str(g.get("SwitchTitleID") or "-")])]
            shared, known = [n for n in games if n in before], len(self.found)
            doubt = "two players have saves in it: the one that saved last was taken" if len(players) > 1 else (
                f"{len(shared)} of its games are in another Switch emulator here too, and those are kept in step: the newest save goes to both") if shared else ""
            used.add(os.path.realpath(place))
            self.offer(game["Name"], [place], "the emulator's save folder on this Deck (EmuDeck)", {}, doubt=doubt, entry=game["Name"], emulator=True)

            if len(self.found) > known:
                self.found[-1].update(place="SwitchSource" + self.platform, games=[n for n in games if n not in before])

    def other_card(self, place):
        """"" or the doubt: PCSX2 on this Deck plays with another memory card than this folder."""
        home = Path.home()

        for ini in (home / ".config/PCSX2/inis/PCSX2.ini", home / ".var/app/net.pcsx2.PCSX2/config/PCSX2/inis/PCSX2.ini"):
            try:
                slots = re.findall(r"(?m)^Slot[12]_Filename\s*=\s*(.+?)\s*$", ini.read_text(encoding="utf-8", errors="replace"))
            except OSError:
                continue

            return "" if Path(place).name in slots else f"PCSX2 here plays with {' and '.join(slots) or 'another card'}: choose {Path(place).name} in its memory card settings first"

        return "it is not known which memory card PCSX2 here plays with"

    def tell_folders(self, roots, home):
        """16.6: the names of the save folders in the log (never what is in them): the log goes to the NAS, so they can be looked up without going to the Deck."""
        for top in [r / "saves" for r in roots] + [home / "retrodeck" / "saves"] + [r.parent / "retrodeck" / "saves" for r in roots]:
            if top.is_dir():
                inner = {e.name: sorted(x.name for x in self.entries(e.path))[:12] for e in sorted(self.entries(top), key=lambda e: e.name) if e.is_dir()}
                self.sm.plog.info("FOLDERS  %s: %s", top, "; ".join(f"{name} ({', '.join(some)})" for name, some in inner.items())[:3000])

    def places_of_the_other(self, game):
        """([the folder of the other device's entry, where it is on this device], the Steam number when it was found by the name)."""
        sm, found = self.sm, []

        if self.platform == "Windows":
            _, roaming, local = homes = __import__("quiver").homes()

            for other in ("SteamDeck", "Linux"):
                text = sm.expand_path(str(game.get("Source" + other) or ""), {"Variables": {"-": self.settings.get("Variables", {}).get(other, {})}}, "-").replace("\\", "/")
                inner = re.search(r"/compatdata/\d+/pfx/drive_c/(?:users/steamuser/(?P<own>.+)|ProgramData/(?P<data>.+))$", text)

                if inner and inner["own"]:
                    rest = inner["own"]
                    start = next(((b, f) for b, f in (("AppData/Roaming/", roaming), ("AppData/Local/", local)) if rest.startswith(b)), ("", homes[0]))
                    found += [start[1] / rest[len(start[0]):]] + ([homes[0] / "OneDrive" / rest] if rest.startswith("Documents/") else [])
                elif inner:
                    found.append(Path(os.environ.get("ProgramData") or "C:/ProgramData") / inner["data"])

                found += self.in_userdata(text)

            return self.real_ones(found), ""

        text = str(game.get("Source") or "")

        for name, value in {**self.settings.get("Variables", {}).get("Windows", {}), **sm.load_my_ids()}.items():
            text = text.replace("{" + name + "}", str(value))

        for name, value in (("USERPROFILE", ""), ("APPDATA", "/AppData/Roaming"), ("LOCALAPPDATA", "/AppData/Local"), ("PUBLIC", None), ("PROGRAMDATA", None)):
            if value is not None:
                text = re.sub(f"%{name}%", lambda _: "C:/Users/me" + value, text, flags=re.I)

        text = re.sub("%PROGRAMDATA%", "C:/ProgramData", text, flags=re.I).replace("\\", "/")
        found += self.in_userdata(text)
        own = re.match(r"(?i)c:/users/[^/]+/(?:OneDrive/(?=Documents/))?(.+)$", text)
        rest = "users/steamuser/" + own[1] if own else text[3:] if re.match(r"(?i)c:/ProgramData/.", text) else ""
        number, by_name = number_of(game), ""
        self.steam()

        if rest and not number:                             # no number in your list: Steam has a game with exactly these words here
            same = [n for n, app in self.apps.items() if self.known(app["name"]) == (game, "same")]
            number = by_name = same[0] if len(same) == 1 else ""

        found += [self.right_case(apps / "compatdata" / number / "pfx" / "drive_c", rest) for apps in self.libraries] if rest and number else []
        return self.real_ones(found), by_name

    def in_userdata(self, text):
        """The same folder of Steam's userdata on this device: only of the same account."""
        self.steam()
        inside = re.search(r"/userdata/(\d+)/(\d+/.+)$", text)
        return [self.user / inside[2]] if inside and self.user and inside[1] == self.user.name else []

    @staticmethod
    def real_ones(paths):
        """Which of these exist, each once."""
        return [Path(p) for p in {os.path.normcase(os.path.realpath(p)): p for p in paths if p and os.path.exists(p)}.values()]

    def right_case(self, base, rest):
        """A path as Windows writes it, on a disk where capitals count; None when it is not there."""
        here = Path(base)

        for part in [p for p in rest.split("/") if p]:
            here = here / part if (here / part).exists() else next((Path(e.path) for e in self.entries(here) if e.name.lower() == part.lower()), None)

            if here is None:
                return None

        return here

    # ---- 4: the games of Steam
    def steam_games(self):
        numbers = {number_of(g) for g in self.raw}

        for number, app in self.steam().items():
            if number in numbers or not self.time_left():
                continue

            entry, how = self.known(app["name"])

            if how in ("same", "like"):
                continue

            in_cloud = self.cloud_place(number, app)
            place, why, doubt = in_cloud or self.own_prefix(number, app) or (None, "", "")

            if place and (in_cloud or self.cloud_list(number)) and not self.settings.get("NewGamesSteamCloud", False):
                if name_key(app["name"]) not in self.refused:
                    self.cloud.append(app["name"])          # 16.4 (the user's wish): Steam looks after that one

                continue

            if place:
                program = self.program(app)
                self.offer(app["name"], [place], why, {**({"Process": program} if program else {}), "SteamAppID": int(number), "Platform": "Steam"},
                           doubt=f"another part of {entry['Name']}?" if entry else doubt, install=app["install"], program=program)

    def cloud_place(self, number, app):
        """(folder, why, doubt) of what Steam Cloud keeps: the folder that holds all files of Steam's list, or the game's own "remote" folder."""
        import healthcheck
        remote, spots = self.user / number / "remote", set()

        for name, root in self.cloud_list(number).items():
            bases = healthcheck.cloud_places(int(root), self.platform, number, app["apps"], app["install"] and app["install"].name, remote) if root.isdecimal() else []
            here = {os.path.realpath(p) for p in (os.path.normpath(os.path.join(b, *re.split(r"[\\/]+", name.strip("\\/")))) for b in bases) if os.path.isfile(p)}

            if len(here) > 1:                               # the same file in Documents and in OneDrive: which one is it?
                return None

            spots |= here

        if spots:
            try:
                folder = os.path.commonpath([os.path.dirname(spot) for spot in spots])
            except ValueError:                              # on two drives
                return None

            if self.fits(folder, app["install"]) == "":
                return Path(folder), "Steam's own list of this game's saves (Steam Cloud keeps them too)", ""

        return (remote, "Steam keeps this game's save there (Steam Cloud)", "") if number in self.listed and any(e.is_file() or e.is_dir() for e in self.entries(remote)) else None

    def own_prefix(self, number, app):
        """The Deck: the one folder that the game made in its own little Windows."""
        if self.platform == "Windows":
            return None

        import findsaves
        user, holds = app["apps"] / "compatdata" / number / "pfx" / "drive_c" / "users" / "steamuser", []

        for base in WINDOWS_BASES:
            for entry in self.entries(user / base) if (user / base).is_dir() else []:
                if entry.is_dir(follow_symlinks=False) and entry.name.lower() not in findsaves.SKIP_FOLDER_NAMES and not entry.name.startswith("."):
                    folder = self.narrow(Path(entry.path))
                    size = self.measure(folder)
                    holds += [(size["newest"], folder)] if size["like"] else []

        doubt = "" if len(holds) == 1 else f"{len(holds)} folders of this game hold files like a save"
        return (max(holds)[1], "the only folder with saves that this game made on this device" if len(holds) == 1 else "the folder of this game that changed last", doubt) if holds else None

    def narrow(self, folder):
        """From the folder of a studio to the one of the game (as the PC's entry names it): down as long as there is nothing else in it."""
        for _ in range(4):
            inside = self.entries(folder)
            folders = [e for e in inside if e.is_dir(follow_symlinks=False)]
            saves = next((e for e in folders if e.name.lower() == "savegames" and folder.name.lower() == "saved"), None)      # Unreal: beside logs and settings

            if not saves and (len(folders) != 1 or len(inside) != 1):
                break

            folder = Path((saves or folders[0]).path)

        return folder

    def program(self, app):
        """The program of the game, so that the watcher sees it: the one in its own folder that can be it, or ""."""
        try:
            import pcwatch
            found = app["install"] and pcwatch.program_of(app["name"], [app["install"]], min(self.until, time.monotonic() + 2))
            return pcwatch.shown_program(*found) if found else ""
        except Exception:
            return ""

    def watch(self, *folders):
        """Folders that change when a game is installed or started for the first time: due() asks for their dates."""
        for folder in folders:
            try:
                self.stamps[str(folder)] = os.stat(folder).st_mtime_ns
            except OSError:
                pass


def leave_to_steam(look):
    """
    16.4: a new game of another source (the catalogue) whose save Steam Cloud keeps too is left out as well. 16.7 (the user's wish, Halo MCC on the Deck): a game of your list that has no
    folder on this device too. Never an emulator.
    """
    import healthcheck
    emulators = {g["Name"] for g in look.raw if g.get("Platform") == "Emulators"}
    new = [p for p in look.found if p["entry"] not in emulators]

    if look.settings.get("NewGamesSteamCloud", False) or not new or not look.user:
        return

    games = [{"Name": p["key"], look.key: path} for p in new for path in [p["path"], *p["more"]]]
    kept = set(healthcheck.steam_cloud_games(look.sm, {"Settings": look.settings, "Games": games}, look.platform) or ())
    look.cloud += [p["name"] for p in new if p["key"] in kept]
    look.found = [p for p in look.found if p["entry"] in emulators or p["key"] not in kept]


# 16.5: where EmuDeck keeps the saves of an emulator: (a word of the entry, the same folder in the PC's path, places in Emulation, places in the home folder). Azahar, Dolphin, RPCS3, PPSSPP and Cemu
# as EmuDeck's own pages name them (2027-01-01); the others from the emulators. Each is only taken when it is there.
EMUDECK_CARDS = ("/run/media", "/run/media/deck")
EMUDECK = (
    ("azahar", "/sdmc", ("storage/azahar/sdmc", "saves/azahar/saves"), (".local/share/azahar-emu/sdmc", ".var/app/org.azahar_emu.Azahar/data/azahar-emu/sdmc", ".var/app/org.citra_emu.citra/data/citra-emu/sdmc", ".local/share/citra-emu/sdmc")),      # Citra when Azahar has nothing
    ("citra", "/sdmc", ("saves/citra/saves",), (".var/app/org.citra_emu.citra/data/citra-emu/sdmc", ".local/share/citra-emu/sdmc")),
    ("rpcs3", "/dev_hdd0/home/00000001/savedata", ("saves/rpcs3/saves", "storage/rpcs3/dev_hdd0/home/00000001/savedata"),
     (".config/rpcs3/dev_hdd0/home/00000001/savedata", ".var/app/net.rpcs3.RPCS3/config/rpcs3/dev_hdd0/home/00000001/savedata")),
    ("shadps4", "/user/home", (), (".local/share/shadPS4/home", ".var/app/net.shadps4.shadPS4/data/shadPS4/home")),
    ("ppsspp", "/PSP/SAVEDATA", ("saves/ppsspp/saves",), (".var/app/org.ppsspp.PPSSPP/config/ppsspp/PSP/SAVEDATA", ".config/ppsspp/PSP/SAVEDATA")),
    ("dolphin", "/Wii", ("saves/dolphin/Wii",), (".var/app/org.DolphinEmu.dolphin-emu/data/dolphin-emu/Wii", ".local/share/dolphin-emu/Wii")),
    ("dolphin", "/GC", ("saves/dolphin/GC",), (".var/app/org.DolphinEmu.dolphin-emu/data/dolphin-emu/GC", ".local/share/dolphin-emu/GC")),
    ("cemu", "/usr/save", ("saves/Cemu/saves", "saves/cemu/saves", "roms/wiiu/mlc01/usr/save"), (".local/share/Cemu/mlc01/usr/save",)),
    ("duckstation", "/memcards", ("saves/duckstation/saves",), ()),
    ("pcsx2", "/memcards", ("saves/pcsx2/saves",), ()),
    ("retroarch", "/saves", ("saves/retroarch/saves",), ()),
)
SWITCH_DECK = (("lichii", ("saves/switch2/lichii/user/save/0000000000000000", "saves/lichii/saves/0000000000000000")),)      # 16.7: the folder with the players in it


def sm_away(look):
    return look.sm.put_away(look.settings, look.platform)


def find(sm, config, platform, tell=None):
    """(the proposals, the Look itself). Each source on its own: one that cannot be read never hides the others. tell(text) (16.4): what is looked at now."""
    look = Look(sm, config, platform)
    parts = ((look.quiver, "Quiver Launcher's ports"), (look.catalogue, "the ready-made entries"), (look.known_here, "games of your other device"), (look.steam_games, "the games of Steam"))
    parts = (((look.emudeck, "the emulators of EmuDeck"),) if platform != "Windows" else ()) + parts      # 16.7: it came last, and the others had used up the time: no emulator was ever found
    late = []

    for number, (source, what) in enumerate(parts, start=1):
        try:
            if look.folders > 0:
                look.until = time.monotonic() + LIMITS["seconds"] / 2      # 16.7: each source its own time

                if tell:
                    look.tell = lambda more, head=f"{number} of {len(parts) + 1}  {what}": tell(f"{head}{': ' + more if more else ''}")
                    look.tell("")

                source()
        except Exception as error:
            sm.plog.info("NEWGAMES %s could not be looked at (%s: %s)", source.__name__, error.__class__.__name__, error)

        if look.cut and look.folders > 0:
            late.append(what)
            look.cut = ""

    look.cut = look.cut or (f"{LIMITS['seconds'] // 2} seconds for {' and '.join(late)}" if late else "")
    look.until = time.monotonic() + LIMITS["seconds"]

    try:
        leave_to_steam(look)
    except Exception as error:
        sm.plog.info("NEWGAMES what Steam Cloud keeps could not be looked at (%s: %s)", error.__class__.__name__, error)

    look.found.sort(key=lambda p: (not p["sure"], -p["newest"]))
    return look.found, look


def look_and_note(sm, config, platform, tell=None, left=None):
    """Looks, and keeps what was found for seen(), the menus and the watcher."""
    began, device = time.monotonic(), sm.get_device_name(config.get("Settings", {}), platform)
    found, look = find(sm, config, platform, tell)
    tell(f"{'5 of 5' if platform == 'Windows' else '6 of 6'}  games that can be linked") if tell else None
    links = links_here(sm, config, platform)
    cut = " and ".join(text for text in (look.short, look.cut) if text)
    left.extend(look.cloud) if left is not None else None
    notes = read_notes(sm, device)
    write_notes(sm, device, {"when": datetime.now().isoformat(timespec="seconds"), "found": found, "links": links, "told": notes.get("told") or [], "folders": look.stamps})
    sm.plog.info("NEWGAMES %d found, %d certain, %d to link, %d left to Steam Cloud, in %.1f s%s", len(found), sum(p["sure"] for p in found), len(links), len(look.cloud), time.monotonic() - began, f"; stopped at {cut}" if cut else "")
    return found, cut


def progress(sm):
    """16.4: tell() for find: one line on the screen that says what is looked at. Gaming mode makes its choices of the lines, so nothing there; to a file or the log a line for each part."""
    if sm.BIG_STATE.get("ask"):
        return None, lambda: None

    live, last = sys.stdout.isatty(), [0]

    def tell(text):
        if live:
            print("\r  " + text.ljust(last[0]), end="", flush=True)
            last[0] = len(text)
        elif ": " not in text:
            print("  " + text, flush=True)

    return tell, lambda: print("\r" + " " * (last[0] + 2) + "\r", end="", flush=True) if live else None


def links_here(sm, config, platform):
    """The games that could be linked on this device (linking.find). Never raises."""
    try:
        import linking
        return linking.find(sm, config, platform)[0]
    except Exception as error:
        sm.plog.info("NEWGAMES what can be linked could not be looked at (%s: %s)", error.__class__.__name__, error)
        return []


# ---------------------------------------------------------------- for the menus, the watcher and the panel: only a small file is read
def seen(sm, config, platform):
    """
    What the last look found and is still new: {"count", "sure", "names", "text", "when"}; text = "2 new games found: A, B", or "" when there is nothing
    to say. For the menus, the watcher and the Deck's panel. Reads State/<device>-newgames.json only: no save folder, no NAS.
    """
    settings, none = config.get("Settings", {}), {"count": 0, "sure": 0, "names": [], "text": "", "when": ""}

    try:
        notes = read_notes(sm, sm.get_device_name(settings, platform)) if settings.get("FindNewGames", True) else {}
        found = [p for p in notes.get("found") or [] if isinstance(p, dict) and p.get("name")]

        if not found:
            return dict(none, when=str(notes.get("when") or ""))

        here = {str(g.get("Name", "")).lower() for g in config.get("Games", []) if sm.resolve_source(g, settings, platform)}
        here |= {str(g["EntryName"]).lower() for g in config.get("Games", []) if g.get("EntryName") and sm.resolve_source(g, settings, platform)}      # 16.5: an entry of memory cards
        found = [p for p in found if p["name"].lower() not in here and p["key"] not in refused(settings)]
        names = [p["name"] for p in found]
        text = said_of(found)
        return {"count": len(names), "new": sum(not p.get("entry") for p in found), "sure": sum(bool(p.get("sure")) for p in found), "names": names, "text": text, "when": str(notes.get("when") or "")}
    except Exception as error:                              # it only tells something: a menu never stops for it
        sm.plog.info("NEWGAMES what was found could not be shown (%s: %s)", error.__class__.__name__, error)
        return none


def said_of(found):
    """"2 new games found: A, B". 16.7: what is in your list already is not new: "1 game of your list is on this device too: C"."""
    parts = []

    for names, one, more in (([p["name"] for p in found if not p.get("entry")], "new game found", "new games found"),
                             ([p["name"] for p in found if p.get("entry")], "game of your list is on this device too", "games of your list are on this device too")):
        if names:
            parts.append(f"{len(names)} {one if len(names) == 1 else more}: {', '.join(names[:3])}{' ...' if len(names) > 3 else ''}")

    return "; ".join(parts)


def links_seen(sm, config, platform):
    """What the last look found that could be linked here and still is not: {"count", "names", "text"}, as seen(). text = "1 game can be linked: A"."""
    try:
        import linking
        names = [o["group"] for o in linking.noted(sm, config, platform)]
    except Exception as error:
        sm.plog.info("NEWGAMES what can be linked could not be shown (%s: %s)", error.__class__.__name__, error)
        names = []

    text = f"{len(names)} game{'' if len(names) == 1 else 's'} can be linked: {', '.join(names[:3])}{' ...' if len(names) > 3 else ''}" if names else ""
    return {"count": len(names), "names": names, "text": text}


def how_many(sm, config, platform):
    """' (2 new games found, 1 to link)' for a line of a menu, or ''."""
    what, links = seen(sm, config, platform), links_seen(sm, config, platform)["count"]
    count, new = what["count"], what.get("new", what["count"])
    said = [f"{new} new game{'' if new == 1 else 's'} found"] * bool(new) + [f"{count - new} of your list here too"] * bool(count - new) + [f"{links} to link" if count else f"{links} game{'' if links == 1 else 's'} to link"] * bool(links)
    return f" ({', '.join(said)})" if said else ""


def due(sm, device, now):
    """Is it time for the watcher to look: once a day, or sooner when a game was installed or started for the first time since the last look."""
    if os.environ.get("GSM_NEW_GAMES") == "0":              # the tests: the program that a made-up watcher starts would ask the registry for Steam and read the real one
        return False

    notes = read_notes(sm, device)

    try:
        ago = now - datetime.fromisoformat(notes["when"]).timestamp()
    except (KeyError, TypeError, ValueError):
        return True

    if not 0 <= ago < AGAIN:                                # also a date in the future (a clock that was wrong)
        return True

    def changed(folder, stamp):
        try:
            return os.stat(folder).st_mtime_ns != stamp
        except OSError:
            return False                                    # a drive that is not connected

    return ago >= SOONER and any(changed(folder, stamp) for folder, stamp in (notes.get("folders") or {}).items())


def to_tell(sm, config, platform):
    """The certain ones that no notice named yet, noted as told: each game gets one notice, ever."""
    device = sm.get_device_name(config.get("Settings", {}), platform)
    notes, still = read_notes(sm, device), set(seen(sm, config, platform)["names"])
    new = [p for p in notes.get("found") or [] if p.get("sure") and p["name"] in still and p["key"] not in (notes.get("told") or [])]

    # When it cannot be noted, nothing is said either: better no notice than one every day
    return [p["name"] for p in new] if new and write_notes(sm, device, dict(notes, told=(notes.get("told") or []) + [p["key"] for p in new])) else []


def links_to_tell(sm, config, platform):
    """The same for the games that could be linked here."""
    device = sm.get_device_name(config.get("Settings", {}), platform)
    notes, still = read_notes(sm, device), set(links_seen(sm, config, platform)["names"])
    new = [o for o in notes.get("links") or [] if o.get("sure") and o.get("group") in still and o["key"] not in (notes.get("told") or [])]
    return [o["group"] for o in new] if new and write_notes(sm, device, dict(notes, told=(notes.get("told") or []) + [o["key"] for o in new])) else []


# ---------------------------------------------------------------- the screen
def squeeze(text, room):
    """A long path with its middle left out: the start says where, the end which game."""
    text = str(text)
    return text if len(text) <= room else text[:room // 3] + " ... " + text[len(text) - (room - room // 3 - 5):]


def where(sm, platform, path):
    """As it goes into Games.json (%USERPROFILE% for your own folder)."""
    text = sm.portable_path(path, platform)
    return "%USERPROFILE%\\AppData\\LocalLow" + text[17:] if re.match(r"%LOCALAPPDATA%Low(?=[\\/]|$)", text) else text


def facts(sm, one):
    return f"{one['files']} file{'' if one['files'] == 1 else 's'}, {sm.human_size(one['bytes'])}, last changed {sm.day_text(one['newest'])}"


def show(sm, platform, found, first=1, ask=True):
    """The list. In gaming mode a game is one line to mark, and its folder stands above the list."""
    big = ask and sm.BIG_STATE.get("ask")

    if big:
        for one in found:
            print("- " + squeeze(f"{one['name'][:30]}: {where(sm, platform, one['path'])}", 80))      # "- ": "Title: A Sub Title" looked like a choice with the letter A

    for number, one in enumerate(found, start=first):
        doubt = f"   (not certain: {one['doubt']})" if one["doubt"] else ""

        if big:
            print(f" {number}  {one['name'][:34]}, {sm.day_text(one['newest'])}, {one['files']} file(s){doubt}")
            continue

        print(f"\n {number:>2}  {one['name']}{doubt}")

        for path in [one["path"]] + one["more"]:
            print(f"       save: {where(sm, platform, path)}")

        print(f"       {facts(sm, one)}{'; program: ' + one['program'] if one['program'] else ''}")
        print(f"       {one['why']}")


def picked(answer, found, first):
    """The games behind the numbers of an answer."""
    numbers = {int(word) for word in re.split(r"[\s,]+", answer) if word.isdecimal()}
    return [one for number, one in enumerate(found, start=first) if number in numbers]


def ask_about(sm, config, platform, found):
    """Shows what was found, a page at a time, and does what you answer. Enter changes nothing."""
    start, page, said = 0, BIG_PAGE if sm.BIG_STATE.get("ask") else PAGE, ""

    while found:
        start = start if start < len(found) else 0
        shown, first = found[start:start + page], start + 1
        sure, only = [p for p in shown if p["sure"]], len(found) == 1
        print("\n" + "=" * 60)
        new = sum(not p["entry"] for p in found)            # 16.7: what is in your list is not a new game
        head = "New games found on this device" if new == len(found) else "Games of your list that are on this device too" if not new else f"Found on this device ({new} new, {len(found) - new} of your list)"
        print(f" {head}: {len(found)}{f'   ({first} to {start + len(shown)})' if len(found) > len(shown) else ''}")
        print("=" * 60)
        print(said) if said else None
        show(sm, platform, shown, first)
        print("\nWhat you add is backed up at once.")
        every = f"   A = add {'the certain one' if len(sure) == 1 else f'all {len(sure)} certain ones'}{' of this list' if len(found) > len(shown) else ''}" if sure else ""
        more = f"   M = show the other {len(found) - len(shown)}" if len(found) > len(shown) else ""
        answer = sm.ask(f"\nAdd {'it' if only else 'which'}? Enter = later{every}   numbers = add these{more}   N = never ask about {'it' if only else 'some'}: ").strip().lower()

        if not answer:
            print("\nNothing was changed. They stay in this list.")
            return

        if answer == "m" and more:
            start += page
            continue

        if answer == "n":
            gone, said = never(sm, config, shown, first), ""
        elif answer == "a" and sure:
            gone, said = add(sm, config, platform, sure), ""
        else:
            picks = picked(answer, shown, first)

            if not picks:
                said = f"'{answer[:20]}' is no number of this list. Nothing was changed."
                continue

            gone, said = add(sm, config, platform, picks), ""

        found = [p for p in found if p["key"] not in gone]

        if found and gone and answer != "n":                # what was done can be read, and is no part of the next question (gaming mode makes choices of its lines)
            sm.ask("\nPress Enter to go on with the others...")

    print("\nNo new games left.")


def never(sm, config, shown, first):
    """"Never ask about it": one setting for all devices. Returns the keys."""
    picks = shown

    if len(shown) > 1:
        print("\nNever ask again about:")
        print("\n".join(f" {number}  {one['name']}" for number, one in enumerate(shown, start=first)))
        picks = picked(sm.ask("\nWhich ones? numbers = never ask about these   Enter = none: "), shown, first)

    if not picks:
        return []

    if not not_proposed(sm, config, [p["key"] for p in picks]):
        return []

    sm.plog.info("NEWGAMES never ask about: %s", ", ".join(p["name"] for p in picks))
    print(f"\nNoted for all your devices: {', '.join(p['name'] for p in picks)}. To be asked again: take the name out of NotProposed in Games.json (Settings).")
    return [p["key"] for p in picks]


def not_proposed(sm, config, keys):
    """Writes these into Settings.NotProposed (shared by all devices). True = it is written."""
    now = datetime.now().strftime("%Y-%m-%d")

    def change(data):
        listed = data.setdefault("Settings", {}).get("NotProposed")
        data["Settings"]["NotProposed"] = {**(listed if isinstance(listed, dict) else {str(k): now for k in listed or ()}), **{key: now for key in keys}}

    if not sm.edit_games_json(change):
        return False

    config.setdefault("Settings", {})["NotProposed"] = {**{k: now for k in refused(config.get("Settings", {}))}, **{key: now for key in keys}}
    return True


# ---------------------------------------------------------------- your yes
def change_for(sm, picks, platform):
    """change(data) for edit_games_json: all picks in one go. It looks again: what is in the list by now is left alone. change.done = the names it added."""
    key = sm.source_key(platform)

    def change(data):
        change.done = []

        for one in picks:
            field_here = one.get("place") or key            # 16.5: an entry with one game for each file
            fields = {**{field_here: where(sm, platform, one["path"])}, **one["fields"]}
            game = sm.find_raw_game(data, one["name"])

            if one["entry"]:
                if game is None or game.get(field_here) or game.get("Locations"):
                    continue

                for field, value in fields.items():
                    game.setdefault(field, value) if game.get(field) else game.__setitem__(field, value)
            elif any(sm.safe_name(str(g.get("Name", ""))).lower() == sm.safe_name(one["name"]).lower() for g in data["Games"]):
                continue
            else:
                data["Games"].append({"Name": one["name"], **({k: v for k, v in fields.items() if k != key} if fields.get("Locations") else fields)})

            change.done.append(one["name"])

        if change.done:
            rest(sm, data, platform)

        return None if change.done else False

    change.done = []
    return change


def rest(sm, data, platform):
    """16.6: the entry of a whole emulator rests on this device (SkipOn) when everything that takes its place is here. It stays in the list, and so do its backups. True = something was changed."""
    suffix, changed = "" if platform == "Windows" else platform, False

    for name in dict.fromkeys(name for g in data["Games"] for name in replaces(g)):
        old, new = sm.find_raw_game(data, name), [g for g in data["Games"] if name in replaces(g)]

        if old and platform not in (old.get("SkipOn") or []) and all(any(g.get(k + suffix) for k in ("Source", "PerFileSource", "PerGameSource")) for g in new):
            old["SkipOn"], changed = list(old.get("SkipOn") or []) + [platform], True

    return changed


def replaces(game):
    """16.6: the names of the entries of whole emulators in whose place this one is (InsteadOf)."""
    names = game.get("InsteadOf") or []
    return [names] if isinstance(names, str) else [str(n) for n in names]


def games_of(sm, entry, place):
    """The names of the games that an entry with many games has in this folder, as savemanager.expand_games names them."""
    if any(k.startswith("PerFileSource") for k in entry):
        return [f"{entry.get('PerFileLabel') or entry['Name']} - {name}" for name in sm.perfile_files(entry, place)]

    label = entry.get("PerGameLabel") or entry["Name"]
    names, inner = sm.load_emulator_titles().get(label, {}), entry.get("PerGameInner") or ""
    folders = [d.name for d in sorted(Path(place).iterdir()) if (d / inner).is_dir() and re.fullmatch(entry.get("PerGameFilter") or ".+", d.name)]
    folders = list(dict.fromkeys(sm.pergame_code(entry["PerGameGroup"], name) for name in folders)) if entry.get("PerGameGroup") else folders      # 16.7
    return [f"{label} - {sm.pergame_name(names, name) or name}" for name in folders]


# 16.7: emulators with a folder for each game, or for each save of a game: (a word of the entry, label, the folder of the games, as the path of the entry ends or what has to be added to it,
# what the entry gets). A PS3 and a PSP game makes a folder for each save: PerGameGroup makes them one game; any other folder there is a game of its own, so nothing is left out.
BY_ID = r"[A-Z]{4}[0-9]{5}"
SPLITS = (
    ("rpcs3", "PS3", r"(?i)/(savedata|saves)$", "", {"PerGameFilter": "[^.$].*", "PerGameGroup": BY_ID}),
    ("ppsspp", "PSP", r"(?i)/(savedata|saves)$", "", {"PerGameFilter": "[^.$].*", "PerGameGroup": BY_ID}),
    ("shadps4", "PS4", r"(?i)/(user/)?home/[0-9]+$", "savedata", {"PerGameFilter": BY_ID}),
    ("dolphin", "Wii", r"(?i)/title/00010000$", "", {"PerGameFilter": "[0-9a-fA-F]{8}", "PerGameInner": "data"}),
    ("cemu", "Wii U", r"(?i)/save/00050000$|/saves/00050000$", "", {"PerGameFilter": "[0-9a-fA-F]{8}", "PerGameInner": "user"}),
)


def parts_of(sm, config, platform):
    """16.6: [(entry to add, its place here, its games)] for the whole emulators of the list that can have a backup for each game: RetroArch, and the 3DS (Azahar; Citra is kept in step with it).
    16.7: PS3, PS4, PSP, Wii and Wii U too (SPLITS)."""
    found, raw = [], [g for g in sm.read_games_json()[0].get("Games") or [] if isinstance(g, dict) and g.get("Name")]
    settings, done = config.get("Settings", {}), {name for g in raw for name in replaces(g)}
    whole = {g["Name"]: Path(p) for g in raw if g.get("Platform") == "Emulators" and not g.get("Locations") and g["Name"] not in done for p in [sm.resolve_source(g, settings, platform)] if p and Path(p).is_dir()}
    process = lambda name: next(g.get("Process", "") for g in raw if g["Name"] == name)

    def take(name, path, kind, fields, games=()):
        entry = {"Name": name, **fields, "Platform": "Emulators"}
        found.append((entry, path, kind, list(games) or ([name] if kind == "Source" else games_of(sm, {**entry, kind: str(path)}, path))))

    for name, path in whole.items():
        if name.lower().endswith("retroarch"):
            same = {"Process": process(name), "InsteadOf": [name]}

            for label, ending in (("RetroArch", "srm"), ("RetroArch sav", "sav")):
                take(f"{name} {ending} games", path, "PerFileSource", {**same, "PerFileGlob": "*." + ending, "PerFileLabel": label, "PerFileDeep": True})

            take(f"{name} other files", path, "Source", {**same, "Exclude": [r"re:([^/]+/)?[^/]+\.(srm|sav)", "*steam_autocloud.vdf"]})

    both = [n for n in whole if re.search(r"(?i)/title/00040000$", fwd_(whole[n]))]
    main = next((n for n in both if "azahar" in n.lower()), both[0] if both else None)

    if main and not any(g.get("PerGameLabel") == "3DS" for g in raw):
        names = [str(process(n)) for n in sorted(both, key=lambda n: n != main)]
        in_step = [n for n in both if n == main or any(g.get("PerFolder") and not g.get("Off") and {key_of(whole[n]), key_of(whole[main])} <= {key_of(sm.expand_path(c.get("Path", ""), settings, platform)) for c in g.get("Copies") or []}
                                                       for g in settings.get("StepGroups") or [] if isinstance(g, dict))]      # another emulator with saves of its own keeps its backup
        take("zEmu_3DS - Azahar games" if "azahar" in main.lower() else f"{main} games", whole[main], "PerGameSource",
             {"Process": names[0], **({"ProcessOther": names[1:]} if names[1:] else {}), "InsteadOf": in_step, "PerGameLabel": "3DS", "PerGameFilter": "[0-9a-fA-F]{8}", "PerGameInner": "data/00000001"})

    labels = {g.get("PerGameLabel") for g in raw}

    for name, path in whole.items():                        # 16.7
        word, label, like, below, fields = next((row for row in SPLITS if row[0] in f"{name} {process(name)}".lower() and re.search(row[2], fwd_(path))), (None,) * 5)

        if not word or label in labels or not (path / below).is_dir():
            continue

        labels.add(label)
        same = {"Process": process(name), "InsteadOf": [name]}
        take(f"{name} games", path / below, "PerGameSource", {**same, "PerGameLabel": label, **fields})

        if below and found[-1][3]:                          # what lies beside the games (who plays, trophies)
            take(f"{name} other files", path, "Source", {**same, "Exclude": [f"re:{below}/{BY_ID}/.+"]})
        elif found[-1][3]:                                  # a folder that is no save: said, for the old backup had it
            took = {n[len(label) + 3:] for n in found[-1][3]}
            left = [d.name for d in path.iterdir() if d.is_dir() and d.name not in took and not any(d.name.startswith(t) for t in took)]
            sm.plog.info("NEWGAMES %s: no save in %s", label, ", ".join(sorted(left)) or "no other folder") if left else None

    return [one for one in found if one[3]]


def cards_of(sm, config, platform):
    """16.6: [(entry with a game for each folder of a PS2 card, the entry of the whole memcards folder that it lies in)]: both have the same saves, so the whole one can rest."""
    settings, raw = config.get("Settings", {}), [g for g in sm.read_games_json()[0].get("Games") or [] if isinstance(g, dict) and g.get("Name")]
    whole = [(g["Name"], Path(p)) for g in raw if g.get("Platform") == "Emulators" and not g.get("Locations") and platform not in (g.get("SkipOn") or []) for p in [sm.resolve_source(g, settings, platform)] if p]
    return [(g["Name"], name) for g in raw for card in [g.get("PerGameSource" + ("" if platform == "Windows" else platform))] if card and not replaces(g)
            for name, path in whole if key_of(path) == key_of(Path(sm.expand_path(card, settings, platform)).parent)]


def fwd_(path):
    return str(path).replace("\\", "/").rstrip("/")


def split(sm, config, platform):
    """newgames --split: a backup for each game in place of one for the whole emulator. The old backups stay as they are; the old entry rests on this device (SkipOn)."""
    parts, cards = parts_of(sm, config, platform), cards_of(sm, config, platform)

    if not parts and not cards:
        print("Nothing to do: your emulators have a backup for each game already, or are not in your list.")
        return 0

    print("A backup for each game, in place of one for the whole emulator:\n")

    for entry, path, _, games in parts:
        print(f"  {entry['Name']}: {len(games)} game{'' if len(games) == 1 else 's'}\n       {path}")

    for card, whole in cards:
        print(f"  {card}: has a backup for each game already, so {whole} (the same saves as one folder) can rest")

    print("\nThe old backups on the NAS stay. The entries of the whole emulators stay in your list, and rest on this device.")

    if sm.ask("Do it now? [y/N]: ").strip().lower() != "y":
        print("Nothing was changed.")
        return 0

    for root in [r for r in sm.get_roots(config.get("Settings", {}), platform) if r and sm.reachable(r)]:      # the folders of the new games go where those of the other emulators are
        file = sm.layout_file(root)

        try:
            data = json.loads(file.read_text(encoding="utf-8")) if file.is_file() else {}
        except (OSError, ValueError):
            continue

        if data.get("groups"):
            have = {g[0] for g in data["groups"]}
            new = [[label + " - ", "Emu/" + sm.safe_name(label)] for entry, *_ in parts for label in [entry.get("PerGameLabel") or entry.get("PerFileLabel")] if label and label + " - " not in have]
            sm.write_json_atomic(file, dict(data, groups=sorted(data["groups"] + new, key=lambda g: (-len(g[0]), g[0])))) if new else None
            sm.forget_layout(root)

    def note(data):
        for card, whole in cards:
            game = sm.find_raw_game(data, card)

            if game and not replaces(game):
                game["InsteadOf"] = [whole]

        return None if rest(sm, data, platform) or cards else False

    if cards:
        sm.edit_games_json(note)

    if not parts:
        print("Done.")
        return 0

    add(sm, config, platform, [{"key": name_key(entry["Name"]), "name": entry["Name"], "entry": None, "path": str(path), "fields": {k: v for k, v in entry.items() if k != "Name"},
                                **({"place": kind + ("" if platform == "Windows" else platform), "games": games} if kind != "Source" else {})} for entry, path, kind, games in parts])
    return 0


def on_the_nas(sm, config, platform, names):
    """{game: True = the NAS has a save of it, False = not, None = it cannot be asked now}."""
    settings = config.get("Settings", {})
    primary, _ = sm.get_roots(settings, platform)

    if not primary:
        return {name: None if sm.holiday_mode(settings, platform) else False for name in names}      # False: there is no NAS at all

    def one(name):
        try:
            with os.scandir(sm.game_dir(primary, name)) as listing:
                return any(entry.name in ("Current", "meta.json") for entry in listing)
        except FileNotFoundError:
            return False if sm.reachable(primary) else None      # Windows calls a NAS that is gone "not found" as well
        except OSError:
            return None

    return {name: one(name) for name in names} if sm.reachable(primary) else {name: None for name in names}


def add(sm, config, platform, picks):
    """
    Your yes: all entries in one change of Games.json, then the first backup of each. A game that the NAS knows already is not backed up: whatever ConflictPolicy
    says, no save there is replaced because a game was added; it waits for your choice (sm.ADDED_HERE), noted before the entry is there, so that no watcher is
    faster. Returns the keys that are new no more.
    """
    settings, stands = config.get("Settings", {}), {p["name"]: p["games"] if "games" in p else [p["name"]] for p in picks}      # 16.5: an entry of memory cards stands for a game for each
    names = [name for some in stands.values() for name in some]
    device, there = sm.get_device_name(settings, platform), on_the_nas(sm, config, platform, names)
    entries = {g["Name"]: g for g in config.get("Games", [])}
    by_date = {name for p in picks for name in stands[p["name"]] if sm.conflict_policy({**entries.get(p["name"], {}), **p["fields"]}, settings) in ("AutoNewest", "AlwaysLocal")}
    waits = set(sm.load_conflicts(device))
    hold = [n for n in names if (there[n] or there[n] is None and n in by_date) and n not in waits]      # not asked now: the other policies ask by themselves later

    for name in hold:
        sm.note_conflict(device, name, sm.ADDED_HERE)

    change = change_for(sm, picks, platform)
    copy = sm.edit_games_json(change)
    done = change.done if copy else []

    for name in set(hold) - {name for entry in done for name in stands[entry]}:
        sm.note_conflict(device, name, None)

    if not done:
        print("\nNothing was changed: they are in your list by now.")
        return [p["key"] for p in picks]

    sm.plog.info("NEWGAMES added: %s", ", ".join(done))

    for name in done:
        sm.note_event(device, "added", name)
    print(f"\nAdded to your games: {', '.join(done)}   (the old Games.json is kept as {copy.name})")
    fresh = sm.expand_games(sm.load_config(), platform)
    config.clear()
    config.update(fresh)
    saved, failed, games = [], [], {g["Name"]: g for g in config["Games"]}

    added, done = done, [name for entry in done for name in stands[entry]]

    for name in [n for n in done if not there[n]]:
        try:
            print(f"\nFirst backup: {name} ...")
            code = sm.cmd_backup(sm.argparse.Namespace(game=name, skip=[], platform=None, dry_run=False, force_nas=False), config, platform)
            (failed if code else saved).append(name)
        except Exception as error:                          # the game is in the list, so the next Backup all tries it again
            sm.plog.exception("NEWGAMES the first backup of %s failed", name)
            print(f"  {name} could not be backed up now ({error}). The next backup tries it again.")
            failed.append(name)

    waiting = []

    for name in [n for n in done if there[n]]:
        said = sm.settle_one(games[name], config, platform, None) if name in games else ""      # the very same save on both sides: nothing to choose
        (saved if name not in sm.waiting_conflicts(device) else waiting).append(name)
        sm.plog.info("NEWGAMES %s has a save on the NAS already: %s", name, said)

    if any(there[n] is None for n in done):
        print("\nThe NAS cannot be asked now: these backups are on this device, and go there by themselves later.")

    print("\n" + f"Done: {len(added)} added" + (f", {len(saved)} backed up" if saved else "") + (f", {len(failed)} not backed up yet" if failed else "") + (
        f", {len(waiting)} to choose" if waiting else "") + ".")

    if waiting:
        print(f"\nThe NAS has another save already of: {', '.join(waiting)}. Nothing was replaced; you choose which save is the right one.")

        if sm.ask("Choose now? (no = they wait in NEEDS YOU) [y/N]: ").strip().lower() == "y":
            sm.choose_conflicts(config, platform, names=waiting)

    return [p["key"] for p in picks]


def run(sm, config, platform, args):
    """python savemanager.py newgames [--look | --list | --split]"""
    if getattr(args, "split", False):
        return split(sm, config, platform)

    if getattr(args, "look", False):
        look_and_note(sm, config, platform)
        return 0

    if getattr(args, "cloud", False):                       # 16.4: for this look only
        config = dict(config, Settings=dict(config.get("Settings", {}), NewGamesSteamCloud=True))

    print("\nLooking for games that are not in your list yet ...")
    (tell, clear), cloud = progress(sm), []
    found, cut = look_and_note(sm, config, platform, tell, cloud)
    clear()

    if cut:
        print(f"(Stopped after {cut}: there may be more. The next look goes on with what is still new.)")

    if cloud:                                               # 16.4
        print(f"Left out, because Steam Cloud keeps their save already: {len(cloud)} ({', '.join(name[:30] for name in cloud[:2])}{' ...' if len(cloud) > 2 else ''}).")
        print('To see them too: Settings, "Propose games that Steam Cloud keeps too".')

    links = read_notes(sm, sm.get_device_name(config.get("Settings", {}), platform)).get("links") or []

    if not found:
        print("No new games found." if links else "No new games found. A game is found when it has a save here and Steam, Quiver, the catalogue or your other device knows it.\n"
              "Any other game: main menu N, Add a game.")
    elif getattr(args, "list", False):
        show(sm, platform, found, ask=False)
        print("\nNothing was changed.  python savemanager.py newgames  asks which ones to add.")
    else:
        ask_about(sm, config, platform, found)

    if links or found and not getattr(args, "list", False):  # 16.0: a recomp that was added just now may be a game that an emulator here has too
        import linking

        if getattr(args, "list", False):
            print("\nIn an emulator and as a recomp, not linked:")
            linking.show(sm, platform, links, ask=False)
            print("\nNothing was changed.  python savemanager.py instep --link  asks which ones to link.")
        else:
            linking.run(sm, config, platform, quiet_when_none=True)

    return 0
