"""16.0 checks: a game that is on a device both in an emulator and as a recomp, and is not linked there, is found and proposed; one yes links it (linking.py; the user's wish: "propose the link, one yes").
What and why (made-up devices, Quiver, Ryujinx folders and cards in temporary folders; nothing real is touched): only the PC's copies were linked. A recomp that is put on the Deck beside its emulator
kept an old save, and nothing said so. A wrong link would copy one game over another, so what is offered as certain must be right, the rest says why, and nothing happens without a yes.
1     The Deck, linked nowhere: a Switch title in Ryujinx's numbered folder and Quiver's port that is made of this title ID, with its save some folders deeper and settings of its own beside it: certain,
      with the program's name on Linux, and those settings stay out. Nothing is changed by looking.
2     Linked on the PC: on the Deck the recomp is found through its own entry (also when the PC's folder is written with %USERPROFILE%) or as the same folder of Quiver's port, the emulator's save through
      the title; it is called Ryujinx there, not the PC's emulator. And the other way round: linked on the Deck, found on the PC.
3     Here in one program only: nothing is proposed and nothing is said. Ocarina on the Deck (only the recomp; the emulator there plays Switch 1 games), a game only in the emulator, a recomp not played yet,
      a folder where an emulator could make a save some day.
4     Never linked, and it says why: a recomp of another title ID with the same name (Switch 1 and Switch 2), a recomp of the N64 game, files that are not alike, two titles with the same name.
      Known by its name only, or a recomp that can be made of either release: shown as not certain.
5     Memory cards: the same disc on both = certain, also when the names differ much; another region, or a card with saves of two games: not linked, and why. A cartridge save: not certain. The whole folder
      of RetroArch is never linked.
6     Enter, a wrong number and "no" to an uncertain one change nothing, byte for byte. Never ask again: noted, and not proposed any more. A = all certain ones in one change of Games.json (one copy
      kept, the # notes and the PC's folders stay), and both saves are in Versions before the first step.
7     The first step: equal saves = in step; one empty = it gets the other one's; different = you are asked with the comparison, nothing is replaced and nothing sent before you chose, also when the notes
      of an earlier link say that one of them is the old one, and whatever their dates are. Your choice goes to both.
8     Gaming mode, controller only: ADD A GAME says "1 to link", the list with marks, yes and the choice; every screen fits 88 x 30.
9     The watcher's look tells it once; the menus read a small file; copies_of (for the panel) says for a game which copies are here, linked or not, the same or not.
10    Ryujinx was installed anew and gave the game another number: the step uses the new folder, never the dead one; a save that is in it already is asked.
11    A recomp without a known program name on the Deck: its save is written only when nothing is open there.
12    A second recomp of a game that is linked already is added to that link; the first two stay as they are. What is switched off or held stays alone.
13    Quiver on the Deck (<card>/Quiver/Apps/Ports): a moved game is found in it, "which program is this game" knows its port, and no folder of Quiver itself is ever taken for a save place.
14    The panel (deckpanel.py) with a real offer: the overview leads to the linked games, "Can be linked" there to the two saves of that game, read at that moment (copies_of); nothing is written and no
      button makes the link. After the link and the choice the same page shows both programs in step and nothing more to link. Many offers: eight lines and how many more there are; as text it fits 84 wide."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from deck_lab import *
import re, struct
ONE, TWO = "0100000000ABC000", "0400000000ABC000"
ENV = {k: os.environ.get(k) for k in ("HOME", "USERPROFILE", "APPDATA", "LOCALAPPDATA", "OneDrive", "XDG_DATA_HOME")}
for k in ("SteamGameId", "SteamAppId", "SteamOverlayGameId", "OneDrive", "XDG_DATA_HOME"): os.environ.pop(k, None)
ZERO = {"a.sav": "zero|a" * 50, "sub/b.sav": "zero|b" * 50}
def put(folder, files, ago=5000):
    for n, t in files.items(): p = Path(folder) / n; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(t if isinstance(t, bytes) else t.encode()); os.utime(p, (time.time() - ago,) * 2)
def got(folder): return {p.relative_to(folder).as_posix(): p.read_bytes().decode("latin-1") for p in sorted(Path(folder).rglob("*")) if p.is_file()} if Path(folder).is_dir() else {}
def st(text): return {n: t.replace("zero", text) for n, t in ZERO.items()}
def ps1(*saves):
    card = bytearray(128 * 1024); card[0:2] = b"MC"; card[127] = 0x0e
    for n, (code, title, data) in enumerate(saves, start=1):
        e = bytearray(128); e[0] = 0x51; struct.pack_into("<I", e, 4, 8192); struct.pack_into("<H", e, 8, 0xffff); e[10:10 + len(code)] = code.encode(); card[n * 128:n * 128 + 128] = e
        b = bytearray(8192); b[0:2] = b"SC"; b[4:4 + len(title)] = title.encode(); b[512:512 + len(data)] = data; card[n * 8192:n * 8192 + 8192] = b
    return bytes(card)
class Rig:
    """One made-up device with an emulator, Quiver and these games. link: its StepGroups."""
    def __init__(self, tag, plat="SteamDeck", games=(), groups=(), titles=None, **settings):
        self.tag, self.plat, self.key = tag, plat, "" if plat == "Windows" else plat; self.home = w / tag / "home"; self.home.mkdir(parents=True)
        self.at_home()
        self.quiver, self.ryu, self.yuzu = self.home / "Quiver", self.home / "Ryujinx/bis/user/save", self.home / "suyu/nand/user/save/0000000000000000" / ("A" * 32); self.ryu.mkdir(parents=True); self.nas, self.local = w / tag / "nas", w / tag / "local"
        emus = [{"Name": "zEmu_Switch - Ryujinx", "Platform": "Emulators", "Process": "ryujinx", "SwitchRyujinxSource" + self.key: fwd(self.ryu)}, {"Name": "zEmu_Switch - Suyu", "Platform": "Emulators", "Process": "suyu", "SwitchSource" + self.key: fwd(self.yuzu)}]
        self.d, self.sm, self.pcwatch = device(tag, [dict(g(self) if callable(g) else g) for g in [*emus, *games]], plat, **{"KeepInStep": True, "SwitchUnify": True, "DeckWatchFetch": False, "StepGroups": [g(self) if callable(g) else g for g in groups], **({"QuiverFolder": fwd(self.quiver)} if plat == "Windows" else {}), **settings})
        for m in ("linking", "newgames", "quiver", "moved", "steamsetup", "healthcheck", "findsaves", "instep", "sendwaiting", "solving"): sys.modules.pop(m, None)
        import linking, instep, newgames, solving, quiver
        assert str(Path(linking.__file__)).startswith(str(self.d)); self.linking, self.instep, self.new, self.solving = linking, instep, newgames, solving; sm = self.sm
        (self.d / "SwitchTitles.json").write_text(json.dumps({t: {"Name": n} for t, n in (titles or {ONE: "Alpha Quest"}).items()})); sm.steam_root = lambda *a: None; self.asked, self.numbers, self.open = [], {}, set(); quiver._folders = lambda top: []
        sm.process_running_any = lambda names: bool({str(n).lower() for n in names} & self.open); self.pcwatch.proc_commands = lambda proc=None: [(5, ["/usr/bin/gamescope-wl", "--steam"])] + [(9, [f"/x/{n}"]) for n in self.open]; self.pcwatch.running_programs = lambda: (set(self.open), {1}); solving.time = time
        sys.modules["pcwatch"] = self.pcwatch
        if os.name != "nt": sm.portable_path = lambda p, _: str(p)
    def at_home(self): os.environ.update(HOME=str(self.home), USERPROFILE=str(self.home), APPDATA=str(self.home / "AppData" / "Roaming"), LOCALAPPDATA=str(self.home / "AppData" / "Local"))
    def ryujinx(self, title, files, number=1, listed=True, ago=5000):
        """Ryujinx's numbered folder of a title, in its own list."""
        folder = self.ryu / f"{number:016x}"; (folder / "0").mkdir(parents=True, exist_ok=True); put(folder / "0", files, ago); self.numbers = {**{t: n for t, n in self.numbers.items() if n != number}, **({title: number} if listed else {})}
        raw = b"IMKV" + bytes(4) + struct.pack("<I", len(self.numbers))
        for t, n in self.numbers.items(): raw += b"IMEN" + struct.pack("<II", 64, 64) + int(t, 16).to_bytes(8, "little") + bytes(24) + bytes([1]) + bytes(31) + n.to_bytes(8, "little") + bytes(56)
        at = self.ryu.parent.parent / "system/save/8000000000000000/0/imkvdb.arc"; at.parent.mkdir(parents=True, exist_ok=True); at.write_bytes(raw); time.sleep(0.02); return folder / "0"
    def port(self, name, ids=(), files=None, below="save", program="alpha-port", system="Switch"):
        at = self.quiver / ("Ports" if self.plat == "Windows" else "Apps/Ports") / system / f"{name}-{name}"; at.mkdir(parents=True, exist_ok=True)
        (at / "recomplauncher.json").write_text(json.dumps({"name": name, "saves": ["{install}/save"], "start": {"program": [program]}, "inputs": [{"check": {"ids": list(ids)}}]})); (at / "save").mkdir(exist_ok=True); put(at / below, files or {}); return at
    def conf(self): self.at_home(); return self.sm.expand_games(self.sm.load_config(), self.plat)
    def find(self): return hush(self.linking.find, self.sm, self.conf(), self.plat)[0]
    def raw(self): return json.loads("\n".join(l for l in (self.d / "Games.json").read_text(encoding="utf-8").splitlines() if not l.startswith("#")))
    def group(self, name): return next((g for g in self.raw()["Settings"].get("StepGroups", []) if g["Name"] == name), None)
    def answer(self, *answers, module=None, **args):
        left = list(answers); self.asked = []; self.sm.ask = lambda q="": self.asked.append(q) or (left.pop(0) if left else "")
        return hush((module or self.instep).run, self.sm, self.conf(), self.plat, argparse.Namespace(**{"link": True, "look": False, "list": False, "preview": False, "yes": False, **args}))[1]
    def versions(self, name): return {p.name.split("__")[-1]: got(p) for root in (self.nas, self.local) for p in sorted((self.sm.game_dir(root, name) / "Versions").glob("*"))}
paths = lambda o: {c["name"]: Path(c["path"]) for c in o["copies"]}
def t1():
    x = Rig("one"); emu = x.ryujinx(ONE, st("emu"), 7); at = x.port("Star Alpha", [ONE], {**st("port"), "settings.json": "{}"}, "save/user1"); book, before = (x.d / "Games.json").read_bytes(), got(x.home); offers, no = x.find(); o = offers[0]; adds = {a["copy"]: a for a in o["adds"]}
    return len(offers) == 1 and o["sure"] and o["new"] and o["group"] == "Alpha Quest" and o["title"] == ONE and paths(o) == {"Ryujinx": emu, "Star Alpha": at / "save/user1"} and adds["Star Alpha"]["process"] == ["alpha-port"] and o["exclude"] == ["settings.json"] and o["state"] == "different" and not no and book == (x.d / "Games.json").read_bytes() and before == got(x.home), (offers, no)
check("1 the Deck: Ryujinx's folder and Quiver's port of the same title ID", t1)
PCGROUP = lambda **more: {"Name": "Alpha", "SwitchTitle": ONE, "Copies": [{"Name": "Lichii", "Path": f"C:\\Users\\username\\AppData\\Roaming\\lichii\\nand\\user\\save\\0000000000000000\\{'B' * 32}\\{ONE}", "Process": ["lichii"]}, {"Name": "Alpha Port", "Path": "D:\\Quiver Launcher\\Ports\\Switch\\Alpha-Port\\save\\User1", "Process": ["AlphaPort"], **more}]}
def t2():
    x = Rig("two", groups=[PCGROUP()], games=[lambda s: {"Name": "Alpha (Port Recomp)", "Source": "D:/Quiver Launcher/Ports/Switch/Alpha-Port/save", "SourceSteamDeck": fwd(s.home / "own/save"), "Process": "alphagame"}]); emu = x.ryujinx(ONE, st("emu"), 3); put(x.home / "own/save/user1", st("port")); one = x.find(); o = one[0][0]
    group = PCGROUP(); group["Copies"][1]["Path"] = "C:\\Users\\username\\Saved Games\\AlphaP"; y = Rig("twob", groups=[group], games=[lambda s: {"Name": "Alpha P", "Source": "%USERPROFILE%\\Saved Games\\AlphaP", "SourceSteamDeck": fwd(s.home / "p")}]); y.ryujinx(ONE, st("emu"), 3); put(y.home / "p", st("port")); two = y.find()
    z = Rig("twoc", groups=[PCGROUP()]); z.ryujinx(ONE, st("emu"), 3); at = z.port("Alpha", [], st("port"), "save/user1"); z.port("Beta", [], st("beta"), "save/user1", "beta"); three = z.find()
    deck = {"Name": "Alpha", "SwitchTitle": ONE, "Copies": [{"Name": "Ryujinx", "PathSteamDeck": "/home/somebody/Ryujinx/bis/user/save/0000000000000003/0"}, {"Name": "Port", "PathSteamDeck": "/home/somebody/port/save", "ProcessSteamDeck": ["alphagame"]}]}
    p = Rig("twod", "Windows", groups=[deck], games=[lambda s: {"Name": "Port Recomp", "Source": fwd(s.home / "port"), "SourceSteamDeck": "/home/somebody/port/save"}]); put(p.yuzu / ONE, st("emu")); put(p.home / "port", st("port")); four = p.find()
    return paths(o) == {"Ryujinx": emu, "Alpha Port": x.home / "own/save/user1"} and o["sure"] and not o["new"] and next(a for a in o["adds"] if a["copy"] == "Alpha Port")["process"] == ["alphagame"] and len(two[0]) == 1 and paths(two[0][0])["Alpha Port"] == y.home / "p" and len(three[0]) == 1 and paths(three[0][0])["Alpha Port"] == at / "save/user1" and next(a for a in three[0][0]["adds"] if a["copy"] == "Alpha Port")["process"] == ["alpha-port"] \
        and len(four[0]) == 1 and paths(four[0][0]) == {"Suyu": p.yuzu / ONE, "Port": p.home / "port"}, (one, two, three, four)
check("2 linked on one device, found on the other", t2)
def t3():
    group = json.loads(json.dumps(PCGROUP()).replace(ONE, TWO)); x = Rig("three", groups=[group], games=[lambda s: {"Name": "Alpha (Port Recomp)", "Source": "D:/Quiver Launcher/Ports/Switch/Alpha-Port/save/User1", "SourceSteamDeck": fwd(s.home / "own")}], titles={TWO: "Alpha (Switch 2)", ONE: "Beta Quest"})
    put(x.home / "own", st("port")); x.ryujinx(ONE, st("beta"), 2); x.yuzu.mkdir(parents=True); only = x.find()
    y = Rig("threeb"); y.ryujinx(ONE, st("emu"), 2); y.port("Alpha Quest", [ONE]); unplayed = y.find(); z = Rig("threec"); z.port("Alpha Quest", [ONE], st("port")); z.yuzu.mkdir(parents=True); some_day = z.find(); told = x.answer()
    return only == unplayed == some_day == ([], []) and "Nothing to link" in told and not x.asked and x.group("Alpha") == group, (only, unplayed, some_day, told)
check("3 here in one program only: nothing is proposed", t3)
def t4():
    x = Rig("four", titles={ONE: "Alpha Quest"}); x.ryujinx(ONE, st("emu")); x.port("Alpha Quest", [TWO], st("port")); other = x.find()
    y = Rig("fourb"); y.ryujinx(ONE, st("emu")); y.port("Alpha Quest", [], st("port"), system="n64"); n64 = y.find()
    z = Rig("fourc"); z.ryujinx(ONE, st("emu")); z.port("Alpha Quest", [ONE], {"game.eep": "x" * 99, "b/c.bin": "y"}); files = z.find()
    v = Rig("fourd", titles={ONE: "Alpha Quest", TWO: "Alpha Quest (Switch 2)"}); v.ryujinx(ONE, st("emu"), 1); v.ryujinx(TWO, st("emu2"), 2); v.port("Alpha Quest", [], st("port"), system=""); twice = v.find()
    u = Rig("foure"); u.ryujinx(ONE, st("emu")); u.port("Alpha Quest", [], st("port")); name = u.find(); u2 = Rig("fourf"); u2.ryujinx(ONE, st("emu")); u2.port("Alpha Quest 2", [], st("port")); part = u2.find(); u3 = Rig("fourg"); u3.ryujinx(ONE, st("emu")); u3.port("Alpha Quest", [ONE, TWO], st("port")); either = u3.find()
    said = lambda r, text: not r[0] and len(r[1]) == 1 and text in r[1][0]
    return said(other, "another release") and said(n64, "for n64") and said(files, "not one name in common") and said(twice, "more than one save") and len(name[0]) == 1 and not name[0][0]["sure"] and "by its name only" in name[0][0]["doubt"] and part == ([], []) and len(either[0]) == 1 and "2 releases" in either[0][0]["doubt"], (other, n64, files, twice, name, part, either)
check("4 never two different games, and it says why", t4)
CRASH = lambda b, code="BASCUS-9415400219970": (code, "Crash Bandicoot 2", b)
def cards(tag, mine, theirs, name="Crash Bandicoot 2 (USA)_1.mcd", port="Crash2", ids=("SCUS-94154",), at="save/card.mcd", glob="*.mcd", label="DuckStation"):
    x = Rig(tag, games=[lambda s: {"Name": "zEmu_" + label, "Platform": "Emulators", "Process": "duckstation-qt", "PerFileSourceSteamDeck": fwd(s.home / "cards"), "PerFileGlob": glob, "PerFileLabel": label}]); put(x.home / "cards", {name: mine}); x.at = x.port(port, ids, system="psx"); put(x.at, {at: theirs}); return x
def t5():
    x = cards("five", ps1(CRASH(b"one")), ps1(CRASH(b"two"))); same = x.find(); o = (same[0] or [{}])[0]; far = cards("fiveb", ps1(CRASH(b"one")), ps1(CRASH(b"two")), port="Bandi"); named = far.find()
    region = cards("fivec", ps1(CRASH(b"one")), ps1(CRASH(b"two", "BESCES-0096700219970")), ids=()).find(); disc = cards("fived", ps1(CRASH(b"one")), ps1(CRASH(b"two")), ids=("SCES-00967",)).find(); full = cards("fivee", ps1(CRASH(b"one"), ("BASLUS-00067DRAX00", "CASTLEVANIA", b"c")), ps1(CRASH(b"two"))).find()
    cart = cards("fivef", "x" * 8192, "y" * 8192, "Minish Cap (USA).srm", "Minish Cap", (), "save/minish.sav", "*.srm", "RetroArch").find()
    g = {"Name": "Minish Cap", "Copies": [{"Name": "RetroArch", "Path": "D:\\RetroArch\\saves\\Minish Cap.srm"}, {"Name": "Minish Port", "Path": "D:\\Ports\\minish.sav"}]}
    r = Rig("fiveg", groups=[g], games=[lambda s: {"Name": "zEmu_RetroArch", "Platform": "Emulators", "Source": "D:\\RetroArch\\saves", "SourceSteamDeck": fwd(s.home / "ra")}, lambda s: {"Name": "Minish Recomp", "Source": "D:\\Ports\\minish.sav", "SourceSteamDeck": fwd(s.home / "m/minish.sav")}]); put(r.home, {"ra/Minish Cap.srm": "x" * 99, "ra/Other.srm": "y" * 99, "m/minish.sav": "z" * 99}); whole = r.find()
    said = lambda f, text: not f[0] and len(f[1]) == 1 and text in f[1][0]
    return len(same[0]) == 1 and o["sure"] and paths(o) == {"DuckStation": x.home / "cards/Crash Bandicoot 2 (USA)_1.mcd", "Crash2": x.at / "save/card.mcd"} and len(named[0]) == 1 and named[0][0]["sure"] and said(region, "another region") and said(disc, "another region") and said(full, "2 games") and len(cart[0]) == 1 and "region" in cart[0][0]["doubt"] and whole == ([], []), (same, named, region, disc, full, cart, whole)
check("5 memory cards: the same disc, another region, a full card, a cartridge", t5)
def t6():
    x = Rig("six", groups=[PCGROUP()], games=[lambda s: {"Name": "Alpha (Port Recomp)", "Source": "D:/Quiver Launcher/Ports/Switch/Alpha-Port/save/User1", "SourceSteamDeck": fwd(s.home / "own"), "Process": "alphagame"}], titles={ONE: "Alpha Quest", "0100000000DEF000": "Gamma"}); f = x.d / "Games.json"; f.write_text("# my note\n" + f.read_text()); was = x.group("Alpha")
    x.ryujinx(ONE, st("same"), 3); put(x.home / "own", st("same")); x.ryujinx("0100000000DEF000", st("gamma"), 4); x.port("Gamma", [], st("gport"), program="gamma"); book, home = f.read_bytes(), got(x.home); seen = [x.answer(a) for a in ("", "9")] + [x.answer("2", "n")]; quiet_ = f.read_bytes() == book and got(x.home) == home and not x.versions("Switch - Alpha Quest")
    gone = x.answer("n", "2"); left = [o["group"] for o in x.find()[0]]; count = len(list((x.d / "Backups/Games.json").glob("*"))); next_second(); said = x.answer("a"); now = x.group("Alpha"); one = len(list((x.d / "Backups/Games.json").glob("*"))) - count; kept = x.versions("Switch - Alpha Quest"); again = x.find()
    return quiet_ and "not certain" in seen[0] and "is no number" in seen[1] and len(x.asked) >= 1 and left == ["Alpha"] and list(x.raw()["Settings"]["NotProposed"]) and one == 1 and f.read_text().startswith("# my note") and now["Copies"][0] == was["Copies"][0] and now["Copies"][1] == {**was["Copies"][1], "PathSteamDeck": fwd(x.home / "own").replace("/", os.sep), "ProcessSteamDeck": ["alphagame"]} and now["Copies"][2]["Name"] == "Ryujinx" and "PathSteamDeck" in now["Copies"][2] \
        and kept.get("BeforeLink-Ryujinx") == got(x.home / "own") and "both hold the same save" in said and again[0] == [], (quiet_, len(x.asked), left, one, x.raw()["Settings"].get("NotProposed"), now, list(kept), again, said)
check("6 nothing without a yes; one yes, one change, both saves kept first", t6)
def linked(tag, emu, port, ago=(5000, 900), **more):
    x = Rig(tag, games=[lambda s: {"Name": "Alpha Quest Recomp", "Source": "D:/x", "SourceSteamDeck": fwd(s.home / "own"), "Process": "alphagame"}], **more); x.emu, x.own = x.ryujinx(ONE, emu, 3, ago=ago[0]), x.home / "own"; x.own.mkdir(); put(x.own, port, ago[1]); return x
def in_port(x):
    """The recomp of `linked` is Quiver's port, made of this title ID: certain."""
    (x.own / "recomplauncher.json").write_text("{}"); at = x.port("Alpha Quest", [ONE], got_files(x.own)); x.own = at / "save"; f = x.d / "Games.json"; b = json.loads(f.read_text()); b["Games"][-1]["SourceSteamDeck"] = fwd(x.own); f.write_text(json.dumps(b)); return x
def got_files(folder): return {n: t for n, t in got(folder).items() if n != "recomplauncher.json"}
def t7():
    out = []
    x = linked("seven", st("emu"), st("port")); x.instep.save_state(x.sm, "Deck", {"groups": {"Alpha Quest": {"digest": x.instep.look(x.sm, {"path": x.emu}, [])["digest"]}}}); said = x.answer("1", "y", ""); waits = x.sm.step_waiting("Deck"); same = got(x.emu)["a.sav"] == st("emu")["a.sav"] and got(x.own)["a.sav"] == st("port")["a.sav"]; kept = x.versions("Switch - Alpha Quest")
    held = [bool(hush(x.sm.linked_hold, "Deck", n)[0]) for n in ("Switch - Alpha Quest", "Alpha Quest Recomp")]; sent = [p.name for p in x.nas.rglob("Current")]; line = next((l for l in said.splitlines() if "the save of Ryujinx" in l), ""); y = linked("sevenb", st("emu"), st("port")); chosen = y.answer("1", "y", "1"); done = got(y.emu) == got(y.own) == {n: t for n, t in st("emu").items()}; there = [got(y.sm.game_dir(y.nas, n) / "Current") for n in ("Switch - Alpha Quest", "Alpha Quest Recomp")]
    g = PCGROUP(); g["Copies"][1]["Path"] = "D:/x"; z = linked("sevenc", st("emu"), {}, groups=[g]); empty = z.answer("a"); filled = got(z.own) == got(z.emu) == st("emu")
    return list(waits) == ["Alpha Quest"] and same and set(kept) == {"BeforeLink-Ryujinx", "BeforeLink-Alpha Quest Recomp"} and all(held) and not sent and line and "two" not in said.lower()[:0] and done and there == [st("emu"), st("emu")] and not y.sm.step_waiting("Deck") and filled, (said, waits, same, list(kept), held, sent, chosen, done, [list(t) for t in there], empty, filled)
check("7 the first step: you choose, never a date and never an old note", t7)
def screens(x, *keys):
    sm, seen, asked, real = x.sm, [], [], (x.sm.big_choose, x.sm.big_screen_size, x.sm.big_paint); sm.big_screen_size = lambda: (sm.GAMING_COLS, sm.GAMING_ROWS)
    def choose(title, lines, *more, **words): asked.append((title, list(lines))); return real[0](title, lines, *more, **words)
    sm.big_choose, sm.big_paint = choose, lambda text: seen.append((*(asked[-1] if asked else ("", [])), text)); sm.BIG_STATE["places"] = {}
    try: hush(lambda: sm.big_menu(x.conf(), x.plat, keys=list(keys)))
    finally: sm.big_choose, sm.big_screen_size, sm.big_paint = real
    return seen, [(t, len(s.rstrip("\n").splitlines()), max(map(len, s.splitlines()))) for t, _, s in seen if len(s.rstrip("\n").splitlines()) > sm.GAMING_ROWS - 1 or max(map(len, s.splitlines())) > sm.GAMING_COLS or "more below" in s or "more above" in s]
def t8():
    long = lambda n: f"A Very Long Name Of A Game That Goes On, Part {n + 10} of the Longest Series"; ids = {f"01000000{n:04}0000".replace(" ", "0")[:16]: long(n) for n in range(7)}
    x = Rig("eight", titles=ids)
    for n, (t, name) in enumerate(ids.items()): x.ryujinx(t, st(f"e{n}"), n + 1); x.port(re.sub(r"[^\w ]", "", name), [t], st(f"p{n}"), program=f"port{n}")
    hush(x.new.run, x.sm, x.conf(), x.plat, argparse.Namespace(look=True, list=False)); book = (x.d / "Games.json").read_bytes(); x.new.not_proposed(x.sm, x.conf(), []); real = x.new.find; notes = x.new.read_notes(x.sm, "Deck")
    top, bad = screens(x, "back"); first = top[0][1]; x.new.find = lambda *a: ([], argparse.Namespace(cut="", short="", cloud=[], stamps={}))      # the ports would be proposed as new games first: that is test_16_newgames
    seen, bad2 = screens(x, "pick:ADD A GAME", "back", "back", "back"); page = next((s for s in seen if any(l.startswith("GO ON") for l in s[1])), ("", [], "")); none = not x.raw()["Settings"].get("StepGroups")
    seen, bad3 = screens(x, "pick:ADD A GAME", "pick:" + long(0)[:20], "pick:GO ON", "back", "back", "back", "back", "back", "back"); one = x.raw()["Settings"].get("StepGroups", []); need = x.sm.step_waiting("Deck"); x.new.find = real
    return any("ADD A GAME  (7 NEW GAMES FOUND, 7 TO LINK)" in l for l in first) and not (bad + bad2 + bad3) and none and len(page[1]) >= 7 and len(one) == 1 and len(need) == 1, (bad, bad2, bad3, none, len(page[1]), len(one), need, len(notes.get("links") or []), first, page)
check("8 gaming mode: seen, marked and linked with the controller only", t8)
def t9():
    x = in_port(linked("nine", st("emu"), st("port"))); before = x.new.how_many(x.sm, x.conf(), x.plat); c = lambda n, **k: hush(lambda: x.instep.copies_of(x.sm, x.conf(), x.plat, n, **k))[0]
    alone = c("Alpha Quest Recomp"); os.environ.pop("GSM_NEW_GAMES", None); now, told = [time.time()], []
    def command(*words): return hush(x.new.run, x.sm, x.conf(), x.plat, argparse.Namespace(look=True, list=False))[0] if words == ("newgames", "--look") else 0
    v = x.pcwatch.Watcher(x.sm, x.plat, running=lambda: (set(), {1}), clock=lambda: now[0], command=command, notice=lambda a, b: told.append(b), helper=lambda *a: False, files=lambda: [], commands=lambda: [(5, ["/usr/bin/gamescope-wl", "--steam"])]); v.next_tell = 1e12; hush(v.look_for_games, now[0]); first = list(told); f = x.new.notes_file(x.sm, "Deck")
    n = json.loads(f.read_text()); f.write_text(json.dumps(dict(n, when="2020-01-01T00:00:00"))); hush(v.look_for_games, now[0]); offer = c("Alpha Quest Recomp"); after = x.new.how_many(x.sm, x.conf(), x.plat); x.answer("1", ""); asks = c("Switch - Alpha Quest", facts=True); hush(x.instep.choose, x.sm, x.conf()["Settings"], x.plat, "Alpha Quest", "Ryujinx"); same = c("Alpha Quest Recomp"); by_group = c("Alpha Quest"); put(x.own, st("later"), 1); differs = c("Alpha Quest"); none = c("No Such Game")
    links = [t for t in told if "as a recomp" in t]; brief = lambda s: (s["group"], s["linked"], s["offered"], s["state"], len(s["copies"]))
    return before == "" and links == [first[-1]] and "Alpha Quest" in links[0] and after == " (1 game to link)" and brief(alone) == ("", False, False, "single", 1) and brief(offer) == ("Alpha Quest", False, True, "different", 2) and brief(asks) == ("Alpha Quest", True, False, "ask", 2) and brief(same) == brief(by_group) == ("Alpha Quest", True, False, "same", 2) and same["copies"][0]["print"] == same["copies"][1]["print"] != "" and differs["state"] == "different" and none["state"] == "none" and sorted(same["entries"]) == ["Alpha Quest Recomp", "Switch - Alpha Quest"] and json.dumps(asks), (before, after, told, brief(alone), brief(offer), brief(asks), brief(same), brief(differs), none)
check("9 the watcher's one notice, the menus, and what the panel can ask", t9)
def t10():
    x = linked("ten", st("one"), st("one")); x.answer("a"); steps = lambda: hush(x.sm.step_now, x.conf()["Settings"], x.plat, "test")[0]; new = x.ryujinx(ONE, {}, 9); put(x.own, st("two"), 10); steps(); fresh_ = got(new) == st("two") and got(x.emu) == st("one"); again = [r[1] for r in steps()]; put(new, st("three"), 5); steps(); carries = got(x.own) == st("three")
    y = linked("tenb", st("one"), st("one")); y.answer("a"); other = y.ryujinx(ONE, st("played there"), 9, ago=5); asked = [r[1] for r in hush(y.sm.step_now, y.conf()["Settings"], y.plat, "test")[0]]
    return fresh_ and again == ["same"] and carries and asked == ["ask"] and got(y.own) == st("one") and got(other) == st("played there"), (fresh_, again, carries, asked, got(new).get("a.sav", "")[:20], got(x.emu).get("a.sav", "")[:20])
check("10 Ryujinx gave the game another number", t10)
def t11():
    x = Rig("eleven"); emu = x.ryujinx(ONE, st("one"), 3); at = x.port("Alpha Quest", [ONE], st("one"), program="{install}/?"); said = x.answer("a"); port = at / "save"; names = x.group("Alpha Quest")["Copies"][1]; put(emu, st("two"), 5); step = lambda: [r[1] for r in hush(x.sm.step_now, x.conf()["Settings"], x.plat, "test")[0]]
    x.open = {"some-native-game"}; x.pcwatch.proc_commands = lambda proc=None: [(5, ["/usr/bin/gamescope-wl", "--steam"]), (6, ["/x/reaper", "SteamLaunch", "AppId=5", "--", "/x/some-native-game"])]; one = step(); left = got(port) == st("one"); x.pcwatch.proc_commands = lambda proc=None: [(5, ["/usr/bin/plasmashell"])]; desk = step(); x.pcwatch.proc_commands = lambda proc=None: [(5, ["/usr/bin/gamescope-wl", "--steam"])]; last = step()
    return "not known" in said and "Process" not in names and "ProcessSteamDeck" not in names and one == desk == ["open"] and left and last == ["copy"] and got(port) == st("two"), (said, names, one, desk, last)
check("11 a program that nobody knows: written only when nothing is open", t11)
def t12():
    x = linked("twelve", st("one"), st("one")); x.answer("a"); at = x.port("Alpha Quest Two Ports", [ONE], st("old one"), program="second"); offers, _ = x.find(); o = (offers or [{"adds": []}])[0]; x.answer("a", ""); now = x.group("Alpha Quest"); same = got(x.own) == got(x.emu) == st("one") and got(at / "save") == st("old one"); waits = list(x.sm.step_waiting("Deck"))
    y = linked("twelveb", st("one"), st("two"), groups=[{"Name": "Mine", "SwitchTitle": ONE, "Off": True, "Copies": []}]); off = y.find(); z = linked("twelvec", st("one"), st("two"), SwitchUnifyHold=[ONE]); held = z.find(); v = linked("twelved", st("one"), st("two"), KeepInStep=False); never = v.find()
    return [a["copy"] for a in o["adds"]] == ["Alpha Quest Two Ports"] and o["sure"] and [c["Name"] for c in now["Copies"]] == ["Ryujinx", "Alpha Quest Recomp", "Alpha Quest Two Ports"] and same and waits == ["Alpha Quest"] and off[0] == held[0] == never[0] == [], (o, now, same, waits, off, held, never)
check("12 a second recomp joins the link; what is off or held stays alone", t12)
def t13():
    x = Rig("thirteen", games=[lambda r: {"Name": "yRecomp_Alpha Quest", "Platform": "Recomp", "SourceSteamDeck": fwd(r.home / "old" / "Alpha Quest" / "save")}, lambda r: {"Name": "Beta Quest", "SourceSteamDeck": fwd(r.quiver / "Apps/Ports/N64/Beta Quest-Beta Quest/save")}])
    at = x.port("Alpha Quest", [ONE], st("one")); beta = x.port("Beta Quest", (), st("beta"), program="beta-port", system="N64"); import moved; data = x.raw()
    search = moved.Search(x.sm, data, data["Settings"], x.plat); found = search.from_quiver({"path": x.home / "old/Alpha Quest/save", "places": [p for p in search.places if "Alpha" in p["name"]]}); ports = search.library, len(search.quiver_ports()); own = [p for p in (x.quiver, x.quiver / "Apps", x.quiver / "Apps/Ports") if not search.refuse({"path": x.home / "old/Alpha Quest/save", "places": search.places[:1]}, p)]
    programs = [(g, p) for g, p, *_ in x.pcwatch.quiver_programs(x.sm, x.conf(), x.plat, data)]
    return ports == (x.quiver / "Apps", 2) and at / "save" in [Path(f[1]) for f in found] and programs == [("Beta Quest", "beta-port")] and own == [], (ports, found, programs, own)
check("13 Quiver on the Deck's card, for moved games and program names", t13)
def t14():
    x = in_port(linked("fourteen", st("emu"), st("port"))); [sys.modules.pop(m, None) for m in ("deckpanel", "otherdevices", "playtime", "selfupdate")]; import deckpanel as dp; assert str(Path(dp.__file__)).startswith(str(x.d))
    page = lambda key="": (x.at_home(), hush(dp.look, x.sm, x.plat, key)[0])[1]; row = lambda data, text: next((r for r in data["rows"] if text in str(r.get("text", ""))), {}); heads = lambda data: [r["text"] for r in data["rows"] if r.get("kind") == "head"]
    none = page("copies Alpha Quest"); hush(x.new.run, x.sm, x.conf(), x.plat, argparse.Namespace(look=True, list=False)); before = got(x.d), got(x.home); first, listed, two = page(), page("linked"), page("copies Alpha Quest"); quiet_ = before == (got(x.d), got(x.home)); text = dp.as_text(listed) + dp.as_text(two)
    put(x.own, st("emu"), 1); equal = page("copies Alpha Quest"); put(x.own, st("port"), 1); x.answer("1", "", "1"); hush(x.instep.choose, x.sm, x.conf()["Settings"], x.plat, "Alpha Quest", "Ryujinx"); hush(x.sm.step_now, x.conf()["Settings"], x.plat, "test"); after, there = page("linked"), page("copies Alpha Quest")
    real = x.new.links_seen; x.new.links_seen = lambda *a: {"count": 11, "text": "11 games can be linked", "names": [f"Game {n}" for n in range(11)]}
    try: many = page("linked")
    finally: x.new.links_seen = real
    ok = {"none": "not linked" in json.dumps(none["rows"]), "overview": row(first, "1 game can be linked: Alpha Quest").get("page") == "linked", "listed": "Can be linked" in heads(listed) and row(listed, "Alpha Quest").get("page") == "copies Alpha Quest",
          "two": [r["text"] for r in two["rows"]] == ["Ryujinx (Deck)", "Alpha Quest Recomp (Deck)", "Two different saves, not linked yet"] and not two["buttons"], "equal": bool(row(equal, "The same save in both, not linked yet")), "quiet": quiet_, "after": "Can be linked" not in heads(after) and "in step" in json.dumps(after["rows"]) and not row(page(), "can be linked"),
          "there": bool(row(there, "All the same save")) and "ADD A GAME" not in json.dumps(there), "many": len([r for r in many["rows"] if str(r.get("page", "")).startswith("copies Game")]) == 8 and "... and 3 more" in json.dumps(many["rows"]), "text": all(len(l) <= 84 for l in text) and not any("Press A" in l or "NEEDS YOU" in l for l in text) and any("ADD A GAME" in l for l in text)}
    return all(ok.values()), ([k for k, v in ok.items() if not v], [r["text"] for r in two["rows"]], listed["rows"], after["rows"], there["rows"], text)
check("14 the panel shows what can be linked, and both saves", t14)
for k, v in ENV.items(): os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
print("\n".join(res))
