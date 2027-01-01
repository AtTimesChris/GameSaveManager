#!/usr/bin/env python3
"""
Game Save Manager 15.4.0: which game is this ID? One place for every system (a file name per system is not needed: the IDs cannot
be mixed up, each system writes them its own way):

    Switch / Switch 2   0100646009FBE000   sixteen letters and digits (a title ID)
    PS1 / PS2           SLUS-21191         a disc code (a PS2 card folder is called BASLUS-21191...)
    GameCube            GZLE               four letters (a .gci save is called 01-GZLE-...)

Where a name comes from, first one that knows it:
    1  GameIDs.json, "Yours": the names you gave        python savemanager.py gameid 0100646009FBE000 "Dead Cells"
    2  NAMES below
    3  the game lists that come with the emulators on this device: PCSX2 (every PS2 disc), DuckStation (PS1), Dolphin (GameCube).
       Names found there are kept in GameIDs.json, "Found", so the other device knows them too. No internet is used.
A Switch game has one more source: the ROM files' names in the emulators' game folders (savemanager.switch_names).

A name is only shown, searched and used to look for a ROM in RomM. Backups keep their folder names.
"""
import json, time
import os
import re
import sys
from pathlib import Path

FILE = "GameIDs.json"
NOTE = ("Names for game IDs, all systems together. Yours: names you gave (python savemanager.py gameid <ID> \"<name>\"). "
        "Found: read from the emulators' own game lists.")

NAMES = {
    # Switch and Switch 2
    "0400486024DEC000": "Zelda Ocarina of Time (Switch 2)", "04007EF01F8AE000": "Fire Emblem Fortune's Weave",
    "0400A3A01EE4C000": "Pokemon Pokopia", "0400C3F00006E000": "Mario Kart World", "01004D300C5AE000": "Kirby and the Forgotten Land",
    "01001F5010DFA000": "Pokemon Legends Arceus", "01004AD014BF0000": "Sonic Frontiers", "0100646009FBE000": "Dead Cells",
    "01004A4010FEA000": "Bayonetta 3", "0100052004384000": "Axiom Verge", "01006FE013472000": "Mario Party Superstars",
    "01003D200BAA2000": "Pokemon Mystery Dungeon Rescue Team DX", "0100410016E82000": "No Place for Bravery",
    "0100538017BAC000": "VARIOUS DAYLIFE", "0100574002AF4000": "One Piece: Unlimited World Red",
    "01005EA01C0FC000": "SONIC X SHADOW GENERATIONS", "01008F701C074000": "Sonic Superstars", "01009FB016286000": "Sonic Origins",
    "0100A70006B8A000": "Never Stop Sneakin'", "0100CC80140F8000": "TRIANGLE STRATEGY", "0100CD801CE5E000": "Balatro",
    # 15.4.1: found by the user
    "010003F003A34000": "Pokemon: Let's Go, Pikachu!", "0100187003A36000": "Pokemon: Let's Go, Eevee!",
    "01002B00111A2000": "Hyrule Warriors: Age of Calamity", "010036E00FB20000": "The Great Ace Attorney Chronicles",
    "010043B013C5C000": "NEO: The World Ends with You", "0100453019AA8000": "Xenoblade Chronicles X: Definitive Edition",
    "01005270232F2000": "Octopath Traveler 0", "0100563010E0C000": "WarioWare: Get It Together!", "010059B017F9E000": "30XX",
    "01006E001823C000": "Sonic Racing: CrossWorlds", "010071F0143EA000": "Fire Emblem Warriors: Three Hopes",
    "01008DB008C2C000": "Pokemon Shield", "0100A14015E88000": "Klonoa Phantasy Reverie Series",
    "0100CC00102B4000": "Tony Hawk's Pro Skater 1 + 2", "0100E21011446000": "Monster Hunter Stories 2: Wings of Ruin",
    "0100F15003E64000": "Fire Emblem Warriors",
    # PS2
    "SLUS-21191": "Crash Tag Team Racing", "SLUS-21361": "Devil May Cry 3 - Dante's Awakening [Special Edition]",
    # GameCube (until 15.3.1 in romm.py). 14.8.6: GKLE is not Pokemon XD (GXXE)
    "GZLE": "The Legend of Zelda: The Wind Waker", "GZLP": "The Legend of Zelda: The Wind Waker",
    "GALE": "Super Smash Bros. Melee", "GALP": "Super Smash Bros. Melee", "GM4E": "Mario Kart: Double Dash!!",
    "GM4P": "Mario Kart: Double Dash!!", "G4QE": "Super Mario Strikers", "G8ME": "Paper Mario: The Thousand-Year Door",
    "GFEE": "Fire Emblem: Path of Radiance", "GMPE": "Mario Party 4", "GSOE": "Sonic Mega Collection",
    "GRSE": "Soulcalibur II", "GM2P": "Super Monkey Ball 2", "GM2E": "Super Monkey Ball 2",
    "G4SE": "The Legend of Zelda: Four Swords Adventures", "GMSE": "Super Mario Sunshine", "GMSP": "Super Mario Sunshine",
    "GM8E": "Metroid Prime", "G2ME": "Metroid Prime 2: Echoes", "GPIE": "Pikmin", "GLME": "Luigi's Mansion",
    "GXSE": "Sonic Adventure DX", "GSNE": "Sonic Adventure 2: Battle", "GKLE": "The Lord of the Rings: The Return of the King"}

SYSTEMS = {"switch": "Switch", "disc": "PS1 / PS2", "gc": "GameCube", "3ds": "3DS"}
STATE = {"lists": None, "file": None, "new": {}}              # read once per run


def clean_id(text):
    """(system, ID in its usual form) of something typed: 'slus_211.91' -> ('disc', 'SLUS-21191'); (None, '') = not an ID."""
    text = str(text or "").strip().upper()

    if re.fullmatch(r"0[14][0-9A-F]{14}", text):
        return "switch", text

    if re.fullmatch(r"(?:00040000)?[0-9A-F]{8}", text):      # 16.6: as the emulators name the folder, or whole
        return "3ds", "00040000" + text[-8:]

    disc = re.fullmatch(r"(?:B[A-Z])?([A-Z]{4})[-_ ]?(\d{3})\.?(\d{2})", text)

    if disc:
        return "disc", f"{disc.group(1)}-{disc.group(2)}{disc.group(3)}"

    if re.fullmatch(r"[A-Z][0-9A-Z]{3}(?:[0-9A-Z]{2})?", text):
        return "gc", text[:4]

    return None, ""


def id_of(game):
    """(system, ID) of a game in the program that is called by its ID, else (None, '')."""
    name, title = str(game.get("Name", "")), str(game.get("SwitchTitleID", "")).upper()

    if title:
        return ("switch", title) if title in name.upper() else (None, "")

    card = re.match(r"^PS2 - B[A-Z]([A-Z]{4}-\d{5})", name) or re.match(r"^DuckStation - ([A-Z]{4}-\d{5})(?:_\d+)?$", name)

    if card:
        return "disc", card.group(1)

    title = re.match(r"^3DS - ([0-9A-Fa-f]{8})$", name)

    if title:
        return "3ds", "00040000" + title.group(1).upper()

    gci = re.match(r"^Dolphin GC \w+ - [0-9A-Za-z]{2}-([0-9A-Z]{4})-", name)
    return ("gc", gci.group(1)) if gci else (None, "")


# ---------------------------------------------------------------- the emulators' own lists
def installed_folders():
    """Where Windows says PCSX2, DuckStation and Dolphin were installed (reads the uninstall list only)."""
    found = []

    try:
        import winreg
    except ImportError:
        return found

    for root in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        for where in (r"Software\Microsoft\Windows\CurrentVersion\Uninstall", r"Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall"):
            try:
                with winreg.OpenKey(root, where) as listing:
                    for number in range(winreg.QueryInfoKey(listing)[0]):
                        try:
                            with winreg.OpenKey(listing, winreg.EnumKey(listing, number)) as entry:
                                if re.search(r"pcsx2|duckstation|dolphin", str(winreg.QueryValueEx(entry, "DisplayName")[0]), re.I):
                                    found.append(Path(str(winreg.QueryValueEx(entry, "InstallLocation")[0])))
                        except OSError:
                            continue
            except OSError:
                continue

    return [p for p in found if str(p).strip(". ") and len(p.parts) > 1]


def list_files():
    """
    The game lists on this device: PCSX2 GameIndex.yaml, DuckStation gamedb.yaml, Dolphin wiitdb-en.txt. GSM_GAME_LISTS (files split
    by the path separator) replaces them; empty = none (the tests).
    """
    if os.environ.get("GSM_GAME_LISTS") is not None:
        return [Path(p) for p in os.environ["GSM_GAME_LISTS"].split(os.pathsep) if p]

    places = []

    if sys.platform.startswith("win"):
        folders = installed_folders() + [Path(os.environ[k]) / n for k in ("ProgramFiles", "LOCALAPPDATA") if os.environ.get(k)
                                         for n in ("PCSX2", "DuckStation", "Dolphin", "Dolphin-x64")]

        # A portable emulator is not in Windows' list, but usually lies next to one that is (Emulators\Dolphin, Emulators\PS1 - ...)
        for folder in list(folders):
            for parent in list(folder.parents)[:2]:
                if len(parent.parts) > 1 and "emul" in parent.name.lower():
                    try:
                        folders += [p for p in parent.iterdir() if p.is_dir()]
                    except OSError:
                        pass

        for folder in folders:
            places += [folder, folder.parent]
    else:
        apps = [Path("/var/lib/flatpak/app"), Path.home() / ".local/share/flatpak/app"]
        places = [base / app / "current/active/files" / rest for base in apps for app, rest in (
            ("net.pcsx2.PCSX2", "bin"), ("org.duckstation.DuckStation", "bin"), ("org.DolphinEmu.dolphin-emu", "share/dolphin-emu"))]

    files = []

    for place in places:
        for rest in ("resources/GameIndex.yaml", "resources/gamedb.yaml", "Sys/wiitdb-en.txt", "sys/wiitdb-en.txt"):
            path = place / rest

            try:
                if path.is_file() and not any(path.samefile(f) for f in files):
                    files.append(path)
            except OSError:
                continue

    return files


def read_list(path):
    """{ID: name} of one emulator list."""
    try:
        text = Path(path).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return {}

    names = {}

    if Path(path).suffix.lower() == ".txt":                  # Dolphin: GZLE01 = The Legend of Zelda: The Wind Waker
        for code, name in re.findall(r"^([GD][0-9A-Z]{3})[0-9A-Z]{2} = (.+?)\s*$", text, re.M):
            names.setdefault(code, name)

        return names

    for code, name in re.findall(r"^([A-Z]{4}-\d{5}):[^\n]*\n\s+name:\s*(.+?)\s*$", text, re.M):      # PCSX2 and DuckStation
        if len(name) > 1 and name[0] == name[-1] and name[0] in "\"'":
            name = name[1:-1].replace('\\"', '"').replace("''", "'")

        names.setdefault(code, name)

    return names


def emulator_names():
    """Every name the emulators on this device know (some 20,000). Read once per run, and only when a name is asked for."""
    if STATE["lists"] is None:
        names = {}

        for path in list_files():
            for code, name in read_list(path).items():
                names.setdefault(code, name)

        names.update(roms_3ds() if os.environ.get("GSM_GAME_LISTS") is None else {})
        STATE["lists"] = names

    return STATE["lists"]


def roms_3ds(homes=None):
    """
    16.6: {ID: name} of the 3DS games in the game folders of Citra and Azahar, and of EmuDeck: the ID stands in the file itself, so nobody has to fill it in. The name is the one of the file,
    without what stands in brackets. Packed files (.zip, .7z, .cia) are not opened.
    """
    home, folders, names, until = Path.home(), [], {}, time.monotonic() + 5
    places = homes or [Path(os.environ.get("APPDATA") or home / ".config") / name / "config" for name in ("Azahar", "Citra")] + [
        home / rest for rest in (".config/azahar-emu", ".config/citra-emu", ".var/app/org.azahar_emu.Azahar/config/azahar-emu", ".var/app/org.citra_emu.citra/config/citra-emu")]

    for place in places:
        try:
            text = (place / "qt-config.ini").read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue

        folders += [Path(one.strip().strip('"').replace("\\\\", "/")) for one in re.findall(r"gamedirs\\\d+\\path=(.+)", text)]

    for folder in dict.fromkeys(f for f in folders if f.is_absolute()):
        for here, dirs, files in os.walk(folder):
            dirs[:] = [] if len(Path(here).parts) - len(folder.parts) >= 2 or time.monotonic() > until else dirs

            for file in files:
                if not file.lower().endswith((".3ds", ".cci", ".cxi", ".app")):
                    continue

                try:
                    with open(os.path.join(here, file), "rb") as rom:
                        head = rom.read(0x200)
                except OSError:
                    continue

                at = {b"NCSD": 0x108, b"NCCH": 0x118}.get(head[0x100:0x104])
                code, name = head[at:at + 8][::-1].hex().upper() if at else "", re.sub(r"\s*[\[(].*", "", Path(file).stem).strip()

                if code.startswith("00040000") and name:
                    names.setdefault(code, name)

    return names


# ---------------------------------------------------------------- GameIDs.json
def load(sm):
    if STATE["file"] is None:
        try:
            data = json.loads((Path(sm.SCRIPT_DIR) / FILE).read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            data = {}

        data = data if isinstance(data, dict) else {}
        STATE["file"] = {"_note": NOTE, "Yours": dict(data.get("Yours") or {}), "Found": dict(data.get("Found") or {})}

    return STATE["file"]


def save(sm, change):
    """change(data) on GameIDs.json as it is on the disk now. A file with a mistake in it is left alone."""
    path = Path(sm.SCRIPT_DIR) / FILE

    if path.is_file():
        try:
            json.loads(path.read_text(encoding="utf-8-sig"))
        except ValueError:
            return False

    STATE["file"] = None
    data = load(sm)
    change(data)
    sm.write_json_atomic(path, data, ensure_ascii=False)
    return True


def keep_found(sm):
    """Writes the names found in the emulators' lists in this run (once, when the program ends)."""
    new, STATE["new"] = STATE["new"], {}

    if new:
        try:
            save(sm, lambda data: data["Found"].update(new))
        except OSError:
            pass


def name_of(sm, code):
    """(name, where it comes from) for an ID, or ('', '')."""
    data = load(sm)

    for source, names in (("yours", data["Yours"]), ("built in", NAMES), ("emulator list", data["Found"])):
        if names.get(code):
            return str(names[code]), source

    if code[:2] in ("01", "04") and len(code) == 16:
        return "", ""                                       # no emulator has a list of Switch games

    name = emulator_names().get(code, "")

    if name:
        if not STATE["new"]:
            import atexit
            atexit.register(keep_found, sm)

        STATE["new"][code] = data["Found"][code] = name

    return name, "emulator list" if name else ""


# ---------------------------------------------------------------- command
def rows_of(sm, config, platform):
    """[(system, ID, name, source)] of every game on this device that is called by its ID."""
    rows = {}

    for game in sm.available_games(config["Games"], config.get("Settings", {}), platform):
        system, code = id_of(game)

        if code and code not in rows:
            name, source = name_of(sm, code)

            if not name and system == "switch":
                name, source = sm.switch_names().get(code, ""), "ROM file"

            rows[code] = (system, code, name, source if name else "")

    return sorted(rows.values(), key=lambda row: (row[0], not row[2], row[2].lower(), row[1]))


def give(sm, typed, name):
    system, code = clean_id(typed)

    if not code:
        print(f"'{typed}' is not a game ID. Examples: 0100646009FBE000 (Switch), SLUS-21191 (PS1 / PS2), GZLE (GameCube).")
        return 1

    if not name:
        found, source = name_of(sm, code)
        print(f"{code} ({SYSTEMS[system]}): " + (f"{found}   ({source})" if found else "no name known."))
        return 0 if found else 1

    if not save(sm, lambda data: data["Yours"].__setitem__(code, name)):
        print(f"{FILE} has a mistake in it (not valid JSON) and was left alone.")
        return 1

    sm.plog.info("GAMEID   %s = %s", code, name)
    print(f"Saved: {code} ({SYSTEMS[system]}) = {name}. It is shown in brackets; the backups keep their folder names.")
    return 0


def run(sm, config, platform, args):
    """python savemanager.py gameid [<ID> ["<name>"]]"""
    if getattr(args, "id", None):
        return give(sm, args.id, (getattr(args, "name", None) or "").strip())

    while True:
        rows, nameless = rows_of(sm, config, platform), []

        for system, title in SYSTEMS.items():
            mine = [row for row in rows if row[0] == system]

            if mine:
                print(f"\n{title}")

            for _, code, name, source in mine:
                if name:
                    print(f"      {code:<17} {name}   ({source})")
                else:
                    nameless.append(code)

        if not rows:
            print("\nNo game on this device is called by its ID.")
            return 0

        print(f"\n{len(rows)} game(s) are called by their ID, {len(nameless)} without a name.")

        for number, code in enumerate(nameless, start=1):
            print(f"  {number:>2}  {code}")

        if not getattr(args, "ask", False):
            return 0

        pick = sm.ask("\nName which one? (number, or type any ID, Enter = back): ").strip()

        if not pick:
            return 0

        code = nameless[int(pick) - 1] if pick.isdigit() and 1 <= int(pick) <= len(nameless) else pick
        name = sm.ask(f"Name of {code} (Enter = cancel): ").strip()

        if name:
            give(sm, code, name)
