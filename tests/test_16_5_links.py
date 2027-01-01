"""16.5 checks: links for more systems, the tidier page of the linked games, and EmuDeck's folders on the Deck. Made-up devices, emulators, Quiver and saves in a temporary folder; nothing real is touched.
What and why: only Switch, 3DS and single memory cards could be found for a link by themselves, and the Deck's emulators from EmuDeck had to be written into Games.json by hand. A wrong link or folder would
put one game's save over another's, so an ID must be the same on both sides, and a match by name is never called certain.
1     PS3, PS4, PSP, Wii, Wii U and a PS2 card that is a folder: the same ID in the emulator and the port is offered, certain, with the right folder on both sides. Looking changes nothing.
2     Another region, another slot, or only on one side: nothing.
3     PS3: one yes links them, the set of all titles leaves that folder alone, and a save played in the port goes to the emulators. PS4: the emulator's own sce_sys is not copied.
4     A PS3 port that does not say where it saves: found, as a new game too. A port of another system with such a folder is not searched so.
5     A link made by hand for one folder inside the save: a new port does not join it at another level; it says why.
6     RetroArch: the same name and size is offered as "not certain"; the same content is certain; another size, or a port for the Xbox, is not offered. RetroArch's entry itself is never the game of the link.
7     A PS1 disc in DuckStation and in RetroArch: the card of your list is the one that is offered. Two files of the port can be the save: the one that holds the same save is taken.
8     The system of a linked game, for the list.
9     The Deck: Azahar, RPCS3, Dolphin (GameCube, one entry with a game for each card, and Wii) in EmuDeck's folder are proposed with the same inner folder as on the PC, whatever capitals. An emulator that is not there, or has a place, is not.
10    The yes writes only the Deck's folder; the PC's stays. What the NAS has already is not replaced and waits for your choice, also for a single card; what it does not have is backed up. Nothing is proposed again.
11    On the PC, and on a Deck without EmuDeck, nothing of it is proposed."""
import os, sys
from pathlib import Path
src = (Path(__file__).parent / "test_16_4_links.py").read_text(encoding="utf-8"); exec(src[src.index("import os, sys"):src.index("places = lambda o")])
places = lambda o: {c["name"]: Path(c["path"]) for c in o["copies"]}
SPOTS = {"PS3": ("RPCS3/dev_hdd0/home/00000001/savedata", "BLES01227-DATA", "", "user/dev_hdd0/home/00000001/savedata"), "PS4": ("Shad/user/home/1000", "CUSA00900", "SLOT1", "user/savedata/1"), "PSP": ("PPSSPP/PSP/SAVEDATA", "ULUS10336DATA0", "", "memstick/PSP/SAVEDATA"),
         "Wii": ("Dolphin/Wii/title/00010000", "534d4e45", "data", "user/Wii/title/00010000"), "Wii U": ("Cemu/mlc01/usr/save/00050000", "10143600", "user/80000001", "mlc01/usr/save/00050000"), "PS2": ("PCSX2/Mcd001.ps2", "BASLUS-21386GAME", "", "data/mc0")}
def of(system, tag, port_title=None, emu="a" * 60, port="a" * 60, groups=None, **settings):
    """A device with one emulator of this system and one port that says nothing about its save."""
    spot, title, inner, in_port = SPOTS[system]
    def entry(x): return {"Name": f"zEmu_{system} - Emu", "Platform": "Emulators", "Process": "emu", ("PerGameSource" if system == "PS2" else "Source"): fwd(x.home / spot)}
    x = Rig(tag, entry=False, emus=(), groups=groups, **settings); data = x.raw(); data["Games"].append(entry(x)); (x.d / "Games.json").write_text(json.dumps(data))
    base = x.home / spot / ("savedata" if system == "PS4" else ""); x.mine = base / title / inner; x.port = x.quiver / "Ports" / system / "Hero-HeroPort"; x.theirs = x.port / in_port / (port_title or title) / inner
    save(x.mine / "save0.bin", emu, 9000) if emu else None; save(x.theirs / "save0.bin", port, 7000) if port else None; x.port.mkdir(parents=True, exist_ok=True); (x.port / "Hero.exe").write_text("x")
    return x
def t1():
    bad = []
    for s in SPOTS:
        x = of(s, "one" + s.replace(" ", "")); before = got(x.home); o = x.find(); unit = Path("data") if s == "Wii" else Path("user") if s == "Wii U" else Path(); up = lambda p: p.parent if s in ("PS4", "Wii U") else p
        if not (len(o) == 1 and o[0]["sure"] and o[0]["state"] == "same" and sorted(places(o[0]).values()) == sorted([up(x.mine), up(x.theirs)]) and o[0]["adds"][-1]["process"] == ["Hero"] and before == got(x.home)): bad.append((s, o))
    return not bad, bad
check("1 the same ID in an emulator and a port, six systems", t1)
def t2():
    other = {"PS3": "BLUS30721-DATA", "PS4": "CUSA00207", "PSP": "ULES00044DATA0", "Wii": "534d4e50", "Wii U": "10143500", "PS2": "BESLES-21386GAME"}; seen = {s: [of(s, f"two{n}{k}", *a).find() for k, a in enumerate(((other[s],), (None, "a" * 60, ""), (None, "", "a" * 60)))] for n, s in enumerate(SPOTS)}
    slot = of("PS3", "twoslot", "BLES01227-OTHER").find(); return all(v == [[], [], []] for v in seen.values()) and slot == [], (seen, slot)
check("2 another region, another slot, one side only", t2)
def t3():
    x = of("PS3", "three", groups=[lambda x: {"Name": "PS3", "PerFolder": True, "Copies": [{"Name": "RPCS3", "Path": fwd(x.home / SPOTS["PS3"][0]), "Process": ["rpcs3"]}, {"Name": "Second", "Path": fwd(x.home / "B/dev_hdd0/home/00000001/savedata"), "Process": ["rpcs3b"]}]}])
    two = x.home / "B/dev_hdd0/home/00000001/savedata"; save(two / SPOTS["PS3"][1] / "save0.bin", "a" * 60, 8000); [save(f / "BCES00052_SAVE_1/save0.bin", "z" * 40, 500) for f in (x.mine.parent, two)]; first = x.names(); o = x.find(); x.run(x.instep, "1"); after = x.names()
    save(x.theirs / "save0.bin", "played in the port " * 5, 10); hush(x.instep.step_all, x.sm, x.conf()["Settings"], "Windows", "test"); texts = {(f / "save0.bin").read_text() for f in (x.mine, two / SPOTS["PS3"][1], x.theirs)}
    y = of("PS4", "threeb"); [save(f.parent / "sce_sys/param.sfo", t, 50) for f, t in ((y.mine, "emulator's own"), (y.theirs, "port's own"))]; y.run(y.instep, "1"); save(y.theirs / "save0.bin", "played " * 20, 10); hush(y.instep.step_all, y.sm, y.conf()["Settings"], "Windows", "test")
    return len(o) == 1 and len(places(o[0])) == 3 and "PS3 - BLES01227-DATA" in first and set(after) == {"PS3 - BCES00052_SAVE_1", "Hero"} and texts == {"played in the port " * 5} and not x.find() and (y.mine / "save0.bin").read_text() == "played " * 20 and (y.mine.parent / "sce_sys/param.sfo").read_text() == "emulator's own", (o, first, after, texts)
check("3 linked: played in the port, and the set leaves it alone", t3)
def t4():
    x = of("PS3", "four"); new = hush(x.new.find, x.sm, x.conf(), "Windows")[0][0]; other = x.quiver / "Ports/X360/Thing-Port"; save(other / "dev_hdd0/home/00000001/savedata/BLES01227-DATA/a.bin", "x", 5); d = x.qv.describe(x.quiver, other, "Windows")
    return [(n["name"], Path(n["path"])) for n in new] == [("yRecomp_Hero", x.theirs.parent)] and d["places"] == [], (new, d)
check("4 a PS3 port that does not say where it saves", t4)
def t5():
    x = of("PS4", "five", groups=[lambda x: {"Name": "By hand", "Copies": [{"Name": "ShadPS4", "Path": fwd(x.home / "Shad/user/home/1000/savedata/CUSA00900/SLOT1")}, {"Name": "First port", "Path": fwd(x.home / "first/savedata/1/CUSA00900/SLOT1")}]}]); save(x.home / "first/savedata/1/CUSA00900/SLOT1/save0.bin", "a" * 60, 5)
    offers, no = hush(x.linking.find, x.sm, x.conf(), "Windows")[0]; return offers == [] and any("By hand" in n and "Hero cannot join" in n for n in no), (offers, no)
check("5 a link made by hand for one folder in the save", t5)
def arch(tag, system="GBA", mine="m" * 8192, port="p" * 8192, rom="Hero Quest (USA)", folder="HeroQuest-Port", extra=()):
    x = Rig(tag, entry=False, emus=(), games=[]); data = x.raw(); ra = x.home / "RetroArch/saves"; data["Games"] += [{"Name": "zEmu_Retroarch", "Platform": "Emulators", "Process": "retroarch", "Source": fwd(ra)}, {"Name": "yRecomp_Hero Quest", "Process": "hq", "Source": fwd(x.quiver / "Ports" / system / folder / "saves")}]; data["Games"] += list(extra)
    (x.d / "Games.json").write_text(json.dumps(data)); x.card = ra / f"{rom}.srm"; x.port = x.quiver / "Ports" / system / folder / "saves/hq.sav"; save(x.card, mine, 900); save(x.port, port, 90); return x
def t6():
    x = arch("six"); o = x.find(); said = x.run(x.instep, "a"); nothing = x.raw()["Settings"]["StepGroups"]; same = arch("sixb", port="m" * 8192).find(); size = arch("sixc", port="p" * 512).find(); xbox = arch("sixd", system="X360").find(); part = arch("sixe", rom="Hero Quest 2 (USA)").find()
    return len(o) == 1 and not o[0]["sure"] and "name only" in o[0]["doubt"] and o[0]["state"] == "different" and set(places(o[0]).values()) == {x.card, x.port} and "zEmu_Retroarch" not in o[0]["entries"] and len(nothing) == 1 and same[0]["sure"] and size == xbox == part == [], (o, same, size, xbox, part, said[-300:])
check("6 RetroArch: by name, never certain", t6)
def t7():
    x = arch("seven", port="m" * 8192); save(x.port.with_name("hq_old.sav"), "q" * 8192, 5000); o = x.find(); y = arch("sevenb"); save(y.port.with_name("hq_old.sav"), "q" * 8192, 5000); none = y.find()
    look = x.linking.Finder(x.sm, x.conf(), "Windows"); fake = lambda listed: {"game": {"entry": "E", "kind": "card", "title": "", "names": ["Hero"], "game": {}, **({} if listed else {"listed": None})}, "place": x.card, "path": x.port, "own": [], "label": "L", "how": "", "doubt": ""}; took = []
    look.emulated = lambda: [dict(entry="A"), dict(entry="B")]; look.recomps = lambda: [{"name": "Hero", "places": [x.port]}]; look.same_game = lambda g, r: ("how", "", ""); look.fit = lambda g, r, h, d: fake(g["entry"] == "A"); look.offer_pair = lambda f, r: took.append("listed" not in f["game"]); look.new_ones()
    return len(o) == 1 and places(o[0]).get("RetroArch") == x.card and x.port in places(o[0]).values() and none == [] and took == [True], (o, none, took)
check("7 more than one file can be the save", t7)
def t8():
    import linking as l; f = lambda *p, **k: l.system_of({"Copies": [{"Name": "a", "Path": t} for t in p], **k})
    r = [f(SwitchTitle="0400D75043018000"), f(SwitchTitle="01008CF01BAAC000"), f("D:\\Quiver Launcher\\Ports\\GCN\\M-P\\x"), f("C:\\x\\dev_hdd0\\home\\00000001\\savedata\\BLES01227-D"), f("C:\\D\\GC\\USA\\Card A\\x.gci"), f("C:\\other"), l.system_of({"Copies": [None, {"PathSteamDeck": "/a/Ports/SNES/M/x"}]})]
    return r == ["Switch 2", "Switch", "GameCube", "PS3", "GameCube", "", "SNES"], r
check("8 the system of a linked game", t8)
CARD = f"Nintendo 3DS/{'0' * 32}/{'0' * 32}/title/00040000"
def deck(tag, emudeck=True):
    pc = "C:\\Users\\me\\"; e = lambda n, p, k="Source", **m: {"Name": n, "Platform": "Emulators", "Process": p[0], k: pc + p[1].replace("/", "\\"), **m}
    games = [e("zEmu_3DS - Azahar", ("azahar", "AppData/Roaming/Azahar/sdmc/" + CARD)), e("zEmu_3DS - Citra", ("citra-qt", "AppData/Roaming/Citra/sdmc/" + CARD)), e("zEmu_PS3 - RPCS3", ("rpcs3", "RPCS3/dev_hdd0/home/00000001/savedata")), e("zEmu_Wii - Dolphin", ("Dolphin", "Documents/Dolphin Emulator/Wii/title/00010000")),
             e("zEmu_GC - Dolphin", ("Dolphin", "Documents/Dolphin Emulator/GC"), Exclude=["USA/Card A/*"]), e("zEmu_GC - Dolphin USA cards", ("Dolphin", "Documents/Dolphin Emulator/GC/USA/Card A"), "PerFileSource", PerFileGlob="*.gci", PerFileLabel="Dolphin GC USA"),
             e("zEmu_PS1 - Duckstation", ("duckstation", "Documents/DuckStation/memcards"), "PerFileSource", PerFileGlob="*.mcd", PerFileLabel="DuckStation", PerFileSourceSteamDeck="/somewhere/else")]
    x = Rig(tag, "SteamDeck", entry=False, emus=(), games=games); x.em = x.home / "card1/Emulation"; x.new.EMUDECK_CARDS = (str(x.home),)
    if emudeck:
        save(x.em / "saves/azahar/saves" / CARD.replace("Nintendo 3DS", "nintendo 3ds" if os.name != "nt" else "Nintendo 3DS") / ONE / IN / "save0.bin", "deck", 50); save(x.em / "saves/dolphin/Wii/title/00010000/534d4e45/data/w.bin", "wii", 50); save(x.em / "saves/dolphin/GC/USA/Card A/01-GALE-x.gci", "melee on the deck", 50)
        save(x.em / "saves/dolphin/GC/USA/Card A/01-GZ2E-y.gci", "zelda on the deck", 50); save(x.em / "saves/dolphin/GC/SRAM.raw", "sram", 50); real = x.em / "storage/rpcs3/dev_hdd0/home/00000001/savedata"; save(real / "BLES01227-DATA/a.bin", "ps3", 50); (x.em / "saves/duckstation/saves").mkdir(parents=True)
        if os.name != "nt": (x.em / "saves/rpcs3").mkdir(parents=True); os.symlink(real, x.em / "saves/rpcs3/saves")
    return x
def t9():
    x = deck("nine"); before = got(x.home); f = {p["name"]: p for p in hush(x.new.find, x.sm, x.conf(), "SteamDeck")[0][0]}; same = lambda n, p: os.path.normcase(os.path.realpath(f[n]["path"])).lower() == os.path.normcase(os.path.realpath(p)).lower()
    return (set(f) == {"zEmu_3DS - Azahar", "zEmu_PS3 - RPCS3", "zEmu_Wii - Dolphin", "zEmu_GC - Dolphin", "zEmu_GC - Dolphin USA cards"} and same("zEmu_3DS - Azahar", x.em / "saves/azahar/saves" / (CARD if os.name == "nt" else CARD.replace("Nintendo 3DS", "nintendo 3ds"))) and same("zEmu_PS3 - RPCS3", x.em / "storage/rpcs3/dev_hdd0/home/00000001/savedata")
            and same("zEmu_Wii - Dolphin", x.em / "saves/dolphin/Wii/title/00010000") and same("zEmu_GC - Dolphin", x.em / "saves/dolphin/GC") and same("zEmu_GC - Dolphin USA cards", x.em / "saves/dolphin/GC/USA/Card A") and before == got(x.home)), f
check("9 EmuDeck's folders on the Deck", t9)
def t10():
    x = deck("ten"); nas = w / "ten/nas"; root = Path(x.sm.get_roots(x.conf()["Settings"], "SteamDeck")[0]); there = {n: x.sm.game_dir(root, n) for n in ("zEmu_3DS - Azahar", "Dolphin GC USA - 01-GALE-x")}
    for n, f in there.items(): save(f / "Current" / (f"{ONE}/{IN}/save0.bin" if "3DS" in n else "01-GALE-x.gci"), "the PC's", 9000)
    old = {n: got(f) for n, f in there.items()}; pc = {g["Name"]: {k: v for k, v in g.items() if "SteamDeck" not in k} for g in x.raw()["Games"]}; picks = hush(x.new.find, x.sm, x.conf(), "SteamDeck")[0][0]; c = x.conf(); x.sm.ask = lambda q="": ""; said = hush(x.new.add, x.sm, c, "SteamDeck", picks)[1]
    now = {g["Name"]: g for g in x.raw()["Games"]}; waits = set(x.sm.load_conflicts(x.sm.get_device_name(c["Settings"], "SteamDeck"))); new = {n: {k: v for k, v in g.items() if "SteamDeck" not in k} for n, g in now.items()}; kept = all(got(f).get(k) == v for n, f in there.items() for k, v in old[n].items() if k.startswith("Current/"))
    zelda = any(b"zelda on the deck" in v for v in got(x.sm.game_dir(root, "Dolphin GC USA - 01-GZ2E-y")).values()); again = hush(x.new.find, x.sm, x.conf(), "SteamDeck")[0][0]; hush(x.new.look_and_note, x.sm, x.conf(), "SteamDeck")
    return new == pc and now["zEmu_GC - Dolphin USA cards"].get("PerFileSourceSteamDeck") and "SourceSteamDeck" not in now["zEmu_GC - Dolphin USA cards"] and now["zEmu_3DS - Azahar"].get("SourceSteamDeck") and kept and waits == set(there) and zelda and again == [] and "Done: 5 added" in said, (waits, kept, zelda, again, said[-900:])
check("10 the yes: only the Deck's folder, and the NAS keeps its save", t10)
def t11():
    x = deck("eleven", emudeck=False); none = hush(x.new.find, x.sm, x.conf(), "SteamDeck")[0][0]; y = Rig("elevenb", entry=False, emus=(), games=[{"Name": "zEmu_PS3 - RPCS3", "Platform": "Emulators", "SourceSteamDeck": "/x/dev_hdd0/home/00000001/savedata"}]); save(y.home / "Emulation/saves/rpcs3/saves/BLES01227-DATA/a.bin", "x", 5); return none == [] == hush(y.new.find, y.sm, y.conf(), "Windows")[0][0], none
check("11 no EmuDeck, or the PC", t11)
for k, v in ENV.items(): os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
print("\n".join(res))
