"""16.4 checks: what the user met on 2027-01-01 with a new 3DS recomp (Majora ReMasked). Made-up devices, emulators, Quiver, Steam and saves in a temporary folder; nothing real is touched.
What and why: the recomp could not be linked with Citra and Azahar (the finder knew Switch titles and memory cards only), and "New games found" took a minute and a half without a word and then
looked at nothing but Quiver. A wrong link would copy one game over another, so only the same title ID is offered.
1     The recomp of the list, found by its save folder, with both emulators: certain, all three places and their programs. Looking changes nothing.
2     The yes links the three; the set of all 3DS titles leaves that title alone from then on (and no other one); a save played in the recomp goes to both emulators; nothing more is offered.
3     Three different saves: nothing is replaced, all are kept first, you are asked.
4     Another region (another title ID), only in the recomp, or only in the emulators: nothing is offered.
5     Quiver's port that does not say where it saves: its folder is found, as a new game and for a link, also one folder deeper. A port of another system is not searched so.
6     Linked on the PC: on the Deck the same link gets the Deck's places, no second link. A link that is switched off stays so. Two recomps of one game: one link, and the second one joins at the next look.
7     A title that is in one emulator only is linked with that one; the set still brings it to the other emulator.
8     quiver.check gives the same answers as the slow question did, asks the disk for each path once and opens each backup of Quiver once.
9     Quiver takes too long: the other places are looked at all the same, and it says what was not finished.
10    Steam Cloud: a game of Steam and a ready-made entry that Steam keeps are left out and counted; with the setting or --cloud they are proposed. 16.7 (the user: Halo MCC on the Deck): a game of the list that only the other device has a folder of is left out too.
11    The screen says what is looked at; gaming mode gets none of those lines."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from deck_lab import *
import zipfile
ENV = {k: os.environ.get(k) for k in ("HOME", "USERPROFILE", "APPDATA", "LOCALAPPDATA", "OneDrive", "XDG_DATA_HOME")}
for k in ("SteamGameId", "SteamAppId", "SteamOverlayGameId", "OneDrive", "XDG_DATA_HOME"): os.environ.pop(k, None)
CARD3, ONE, TWO, ME = f"sdmc/Nintendo 3DS/{'0' * 32}/{'0' * 32}/title/00040000", "00125600", "00033600", "4711"
IN = "data/00000001"
def got(folder): return {p.relative_to(folder).as_posix(): p.read_bytes() for p in sorted(Path(folder).rglob("*")) if p.is_file()} if Path(folder).is_dir() else {}
class Rig:
    def __init__(self, tag, plat="Windows", games=(), groups=None, catalogue=(), entry=True, emus=("Citra", "Azahar"), **settings):
        self.plat, self.key, self.home = plat, "" if plat == "Windows" else plat, w / tag / "home"; (self.home / "AppData/Roaming").mkdir(parents=True); (self.home / "AppData/Local").mkdir(parents=True); self.at_home()
        self.quiver = self.home / "Quiver"; self.own = self.quiver / "Ports/3DS/Majora-ReMasked/EUR/user" / CARD3 / ONE / IN; self.emu = lambda name, title=ONE: self.home / name / CARD3 / title / IN
        for e in emus: (self.home / e / CARD3).mkdir(parents=True)
        every = [{"Name": "zEmu_3DS - " + e, "Platform": "Emulators", "Process": e.lower(), "Source" + self.key: fwd(self.home / e / CARD3)} for e in emus] + ([{"Name": "Majora ReMasked", "Process": "remasked", "Source" + self.key: fwd(self.own)}] if entry else []) + list(games)
        sets = [{"Name": "3DS", "PerFolder": True, "Copies": [{"Name": e, "Path" + self.key: fwd(self.home / e / CARD3), "Process": [e.lower()]} for e in emus]}]
        self.d, self.sm, self.pcwatch = device(tag, every, plat, **{"KeepInStep": True, "DeckWatchFetch": False, "QuiverFolder": fwd(self.quiver), "StepGroups": sets + [g(self) for g in groups or ()], **settings})
        for m in ("linking", "newgames", "quiver", "moved", "steamsetup", "healthcheck", "findsaves", "instep", "sendwaiting", "solving"): sys.modules.pop(m, None)
        import linking, instep, newgames, quiver, solving, healthcheck
        assert str(Path(linking.__file__)).startswith(str(self.d)); self.linking, self.instep, self.new, self.qv, self.health = linking, instep, newgames, quiver, healthcheck
        sm = self.sm; self.steam = self.home / "Steam"; sm.steam_root = lambda *a: None; self.open, self.asked = set(), []; sm.process_running_any = lambda names: bool({str(n).lower() for n in names} & self.open)
        self.pcwatch.proc_commands = lambda proc=None: [(5, ["/usr/bin/gamescope-wl", "--steam"])]; self.pcwatch.running_programs = lambda: (set(self.open), {1}); sys.modules["pcwatch"] = self.pcwatch
        if os.name != "nt": sm.portable_path = lambda p, _: str(p)
        if catalogue: (self.d / "Games.catalogue.json").write_text(json.dumps({"Games": [c(self) for c in catalogue]}))
    def at_home(self): os.environ.update(HOME=str(self.home), USERPROFILE=str(self.home), APPDATA=str(self.home / "AppData" / "Roaming"), LOCALAPPDATA=str(self.home / "AppData" / "Local"))
    def conf(self): self.at_home(); return self.sm.expand_games(self.sm.load_config(), self.plat)
    def find(self): return hush(self.linking.find, self.sm, self.conf(), self.plat)[0][0]
    def raw(self): return json.loads((self.d / "Games.json").read_text(encoding="utf-8"))
    def group(self, name): return next((g for g in self.raw()["Settings"]["StepGroups"] if g["Name"] == name), None)
    def names(self): return {g["name"]: [c["name"] for c in g["copies"]] for g in self.instep.groups(self.sm, self.conf()["Settings"], self.plat)}
    def run(self, module, *answers, **args):
        left = list(answers); self.asked = []; self.sm.ask = lambda q="": self.asked.append(q) or (left.pop(0) if left else "")
        return hush(module.run, self.sm, self.conf(), self.plat, argparse.Namespace(**{"link": True, "look": False, "list": False, "cloud": False, "preview": False, "yes": False, **args}))[1]
    def saves(self, citra="a" * 60, azahar="a" * 60, own="a" * 60):
        for path, text, ago in ((self.emu("Citra"), citra, 9000), (self.emu("Azahar"), azahar, 8000), (self.own, own, 7000)): save(path / "save0.bin", text, ago) if text else None
        return self
    def steam_on(self, *apps):
        """Steam with these games: (number, name, files in Steam Cloud below AppData/Roaming)."""
        s = self.steam; self.sm.steam_root = lambda *a: s; (s / "userdata" / ME / "config").mkdir(parents=True); (s / "steamapps").mkdir(); (s / "config").mkdir(); (s / "userdata" / ME / "config/shortcuts.vdf").write_bytes(b"\0shortcuts\0\x08\x08")
        (s / "config/loginusers.vdf").write_text('"users"\n{\n"%d"\n{\n"MostRecent" "1"\n"Timestamp" "5"\n}\n}\n' % (76561197960265728 + int(ME)))
        for n, name, files in apps:
            (s / "steamapps" / f"appmanifest_{n}.acf").write_text(f'"AppState"\n{{\n"appid" "{n}"\n"name" "{name}"\n"installdir" "{name}"\n}}\n'); (s / "steamapps/common" / name).mkdir(parents=True); at = s / "userdata" / ME / str(n); at.mkdir()
            (at / "remotecache.vdf").write_text('"%s"\n{\n"ChangeNumber" "1"\n' % n + "".join('"%s"\n{\n"root" "4"\n"persiststate" "0"\n}\n' % f for f in files) + "}\n")
places = lambda o: {c["name"]: Path(c["path"]) for c in o["copies"]}
text_in = lambda x: [(p / "save0.bin").read_text() for p in (x.emu("Citra"), x.emu("Azahar"), x.own)]
def t1():
    x = Rig("one").saves(); before, book = got(x.home), (x.d / "Games.json").read_bytes(); o = x.find(); a = {i["copy"]: i["process"] for i in o[0]["adds"]}
    return len(o) == 1 and o[0]["sure"] and o[0]["new"] and o[0]["state"] == "same" and places(o[0]) == {"Citra": x.emu("Citra"), "Azahar": x.emu("Azahar"), "Majora ReMasked": x.own} and a["Citra"] == ["citra"] and a["Majora ReMasked"][0] == "remasked" and before == got(x.home) and book == (x.d / "Games.json").read_bytes(), o
check("1 the same title in two emulators and a recomp", t1)
def t2():
    x = Rig("two").saves(); [save(x.emu(e, TWO) / "save0.bin", "b" * 50, 900) for e in ("Citra", "Azahar")]; first = x.names(); said = x.run(x.instep, "1"); after = x.names(); g = x.group("Majora ReMasked"); save(x.own / "save0.bin", "played in the recomp " * 5, 10)
    r = hush(x.instep.step_all, x.sm, x.conf()["Settings"], "Windows", "test")[0]; again = x.find(); notes = [n for n, *_ in [(i[0]["name"], i[1]) for i in r]]
    return set(first) == {"3DS - " + ONE, "3DS - " + TWO} and set(after) == {"3DS - " + TWO, "Majora ReMasked"} and len(g["Copies"]) == 3 and set(text_in(x)) == {"played in the recomp " * 5} and not again and "Linked: Majora ReMasked" in said and sorted(notes) == sorted(after), (first, after, text_in(x), again, said[-400:])
check("2 one yes links the three, and the set leaves that title to it", t2)
def t3():
    x = Rig("three").saves("c" * 60, "d" * 60, "e" * 60); o = x.find()[0]; before = text_in(x); said = x.run(x.instep, "1", "", ""); kept = [p for root in (w / "three/nas", w / "three/local") for p in root.rglob("*BeforeLink*") if p.is_dir()]
    return o["state"] == "different" and text_in(x) == before and len(kept) == 3 and "Nothing was replaced" in said and "Majora ReMasked" in x.instep.waiting(x.sm, "PC"), (kept, said[-500:])
check("3 different saves: kept, and you are asked", t3)
def t4():
    x = Rig("four"); save(x.own / "save0.bin", "x" * 50, 90); save(x.emu("Citra", TWO) / "save0.bin", "x" * 50, 90); region = x.find(); y = Rig("fourb"); save(y.emu("Citra") / "save0.bin", "x" * 50, 90); save(y.emu("Azahar") / "save0.bin", "x" * 50, 90); return region == [] == y.find(), region
check("4 another region, or on one side only: nothing", t4)
def t5():
    x = Rig("five", entry=False).saves(); (x.quiver / "Ports/3DS/Majora-ReMasked/Majora.exe").write_text("x"); port = x.quiver / "Ports/3DS/Majora-ReMasked"; o = x.find(); new = hush(x.new.find, x.sm, x.conf(), "Windows")[0][0]
    other = x.quiver / "Ports/wii/Thing-Port"; save(other / "user" / CARD3 / TWO / IN / "save0.bin", "x", 5); d = x.qv.describe(x.quiver, other, "Windows")
    return len(o) == 1 and places(o[0])["Majora"] == x.own and o[0]["adds"][-1]["process"] == ["Majora"] and [(n["name"], Path(n["path"]), n["sure"]) for n in new] == [("yRecomp_Majora", x.own, True)] and d["places"] == [] and [p[0] for p in x.qv.describe(x.quiver, port, "Windows")["places"]] == [x.own], (o, new, d)
check("5 a 3DS port that does not say where it saves", t5)
PC = lambda x: {"Name": "Majora", "Copies": [{"Name": "Citra", "Path": "%APPDATA%\\Citra\\" + (CARD3 + f"/{ONE}/{IN}").replace("/", "\\"), "Process": ["citra"]}, {"Name": "Majora ReMasked", "Path": "D:\\Quiver Launcher\\Ports\\3DS\\M-R\\user\\" + (CARD3 + f"/{ONE}/{IN}").replace("/", "\\"), "Process": ["R"]}]}
def t6():
    x = Rig("six", "SteamDeck", groups=[PC]).saves(); o = x.find(); x.run(x.instep, "1"); g = x.group("Majora"); only = [i["Name"] for i in x.raw()["Settings"]["StepGroups"]]; here = {c["Name"]: c.get("PathSteamDeck") for c in g["Copies"]}; old = {c["Name"]: c.get("Path") for c in g["Copies"] if c.get("Path")}
    off = Rig("sixb", "SteamDeck", groups=[lambda x: dict(PC(x), Off=True)]).saves().find(); z = Rig("sixc").saves(); b = z.quiver / "Ports/3DS/Other-Majora/user" / CARD3 / ONE / IN; save(b / "save0.bin", "a" * 60, 10); first = z.find(); z.run(z.instep, "a"); g2 = [i["Name"] for i in z.raw()["Settings"]["StepGroups"]]; n = len(z.group("Majora ReMasked")["Copies"]); end = z.find()
    return len(o) == 1 and not o[0]["new"] and o[0]["group"] == "Majora" and only == ["3DS", "Majora"] and all(here[n] for n in ("Citra", "Azahar", "Majora ReMasked")) and old == {c["Name"]: c["Path"] for c in PC(x)["Copies"]} and off == [] and len(first) == 1 and g2 == ["3DS", "Majora ReMasked"] and n >= 3 and (n == 4 and not end or len(end) == 1 and not end[0]["new"] and end[0]["group"] == "Majora ReMasked"), (o, only, here, off, first, g2, n, end)
check("6 linked on another device, switched off, two recomps of one game", t6)
def t7():
    x = Rig("seven").saves(azahar=""); save(x.emu("Citra").parent / "00000001.metadata", "m", 9000); o = x.find(); x.run(x.instep, "1"); n = x.names(); hush(x.instep.step_all, x.sm, x.conf()["Settings"], "Windows", "t"); return list(places(o[0])) == ["Citra", "Majora ReMasked"] and set(n) == {"3DS - " + ONE, "Majora ReMasked"} and len(set(text_in(x))) == 1, (o, n)
check("7 in one emulator only: the set still serves the other", t7)
def t8():
    x = Rig("eight", games=[{"Name": f"G{n}", "Source": "C:/none/%d" % n if n % 2 else fwd(w / "eight/home/Quiver/Ports/n64" / f"P{n}-Port/saves")} for n in range(30)]).saves(); q = x.qv
    for n in range(0, 40): at = x.quiver / "Ports/n64" / f"P{n}-Port"; save(at / "saves/a.sav", "x", 50); (at / "recomplauncher.json").write_text(json.dumps({"name": f"P{n}", "saves": ["{install}/saves"], "start": {"program": [f"p{n}.exe"]}}))
    for n in range(5): z = x.quiver / f"Saves/P{n} (x)/1.zip"; z.parent.mkdir(parents=True); f = zipfile.ZipFile(z, "w"); f.writestr("quiver-save.json", json.dumps({"places": [{"template": "app/saves"}]})); f.close()
    short = lambda rows: [(k, p["name"], e, t) for k, p, e, t, _ in rows]; raw = x.raw(); opened, paths = [], []; real, res_, slow, cls = zipfile.ZipFile.__init__, Path.resolve, q.inside, q.Inside
    def opening(self, f, *a, **k): opened.append(str(f)); return real(self, f, *a, **k)
    def resolving(self, *a, **k): paths.append(str(self)); return res_(self, *a, **k)
    zipfile.ZipFile.__init__, Path.resolve = opening, resolving
    try: fast = short(q.check(x.sm, raw, "Windows", x.quiver))
    finally: zipfile.ZipFile.__init__, Path.resolve = real, res_
    q.Inside = lambda: slow
    try: old = short(q.check(x.sm, raw, "Windows", x.quiver))
    finally: q.Inside = cls
    i = cls(); a = w / "eight"; pairs = [(a / "x", a), (a, a), (w / "eightb", a), (a, a / "x"), (str(a).upper(), a), ("", a)]; same = all(i(*p) == slow(*p) for p in pairs); sources = [p for p in paths if "none" in p]
    return fast == old and len(fast) == 41 and len(opened) == 5 and same and len(sources) == len(set(sources)) == 15, (len(fast), len(opened), same, len(sources), [(f, o) for f, o in zip(fast, old) if f != o][:2])
check("8 the quick look at Quiver says the same", t8)
def cloudy(tag, **more):
    x = Rig(tag, entry=False, catalogue=[lambda s: {"Name": "Hollow Plum", "Source": fwd(s.home / "AppData/Roaming/Plum")}, lambda s: {"Name": "No Cloud", "Source": fwd(s.home / "AppData/Roaming/NoCloud")}], games=[{"Name": "Of The Deck", "SourceSteamDeck": "/home/deck/.local/share/Steam/steamapps/compatdata/9/pfx/drive_c/users/steamuser/AppData/Roaming/Deck"}], **more)
    for f in ("Runner", "Plum", "NoCloud", "Deck"): save(x.home / "AppData/Roaming" / f / "a.sav", "x", 500)
    x.steam_on((501, "Cloud Runner", ["Runner/a.sav"]), (502, "Hollow Plum", ["Plum/a.sav"]), (503, "Of Deck", ["Deck/a.sav"])); return x
def t9():
    x = cloudy("nine"); real = x.qv.describe
    for n in range(30): (x.quiver / "Ports/n64" / f"P{n}-Port").mkdir(parents=True)
    def slow(*a, **k): time.sleep(0.05); return real(*a, **k)
    x.qv.describe = slow; x.new.LIMITS["seconds"] = 1; x.linking.find = lambda *a: ([], [])
    try: said = x.run(x.new)
    finally: x.qv.describe = real; x.new.LIMITS["seconds"] = 20
    return "No Cloud" in said and "of 30 ports of Quiver" in said and "Stopped after" in said, said
check("9 a slow Quiver does not hide the rest", t9)
def t10():
    x = cloudy("ten"); names = lambda c: {p["name"] for p in hush(x.new.find, x.sm, c, "Windows")[0][0]}; c = x.conf(); off = names(c); said = x.run(x.new); more = x.run(x.new, cloud=True); on = names(dict(c, Settings=dict(c["Settings"], NewGamesSteamCloud=True))); book = x.raw()["Settings"]
    return off == {"No Cloud"} and on == off | {"Cloud Runner", "Hollow Plum", "Of The Deck"} and "keeps their save already: 3 (" in said and "Cloud Runner" in more and "Left out" not in more and "NewGamesSteamCloud" not in book and any(i[2] == "NewGamesSteamCloud" for i in x.sm.SETTING_ITEMS) and "NewGamesSteamCloud" in x.sm.KNOWN_SETTING_KEYS, (off, on, said)
check("10 what Steam Cloud keeps is left to Steam", t10)
def t11():
    x = cloudy("eleven"); said = x.run(x.new); x.sm.BIG_STATE["ask"] = lambda *a, **k: ""
    try: big = x.run(x.new)
    finally: x.sm.BIG_STATE["ask"] = None
    return all(f"{n} of 5  " in said for n in range(1, 6)) and " of 5" not in big and "Looking for games" in big, (said[:600], big[:300])
check("11 it says what it looks at", t11)
for k, v in ENV.items(): os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
print("\n".join(res))
