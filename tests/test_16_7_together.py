"""16.7 checks: a PS2 card in one file in step with a card that is a folder, a backup for each game of PS3, PSP, PS4, Wii and Wii U, names out of the saves, the Deck's emulators, Steam Cloud games of the list, RomM. Made-up devices, cards and saves in a temporary folder; nothing real is touched.
What and why: two PS2 cards held the same games and went apart; one backup for a whole emulator makes a conflict of two games. Writing into a memory card may never harm another game on it, and splitting may not lose, mix or replace a save.
1     A PS2 card in one file: a game is replaced, a new one added, the others stay byte for byte; a second writer finds the same; the sums (ECC) of a page are those of a real card.
2     A full card, a name or a folder that cannot be there, a damaged card: refused, the card is unchanged.
3     Both ways: played on the folder card goes into the file card and back; the whole card is kept first; the other games stay. A game that is on one card only comes onto the other, as with every linked set of emulators.
4     PCSX2 is open: nothing is written. Both cards changed: you are asked, with a comparison, and the choice is put in place.
5     The card cannot be read, or is gone: the folder card stays as it is and nothing is taken for an empty save.
6     newgames --split for the five emulators: one game for each ID, PS3 and PSP folders of one game together, a folder without an ID on its own, PS4's other files too; every file in exactly one backup; the old backups stay; saves untouched; nothing more to do after it.
7     PS3: a new save folder of the game comes into its backup, a deleted one leaves it; a restore puts only this game's folders right, the games beside it stay.
8     PS3: one linked game does not make all PS3 games linked ones; the watcher knows a game by its own folders.
9     Names: out of PARAM.SFO, param.sfo, banner.bin and meta.xml; signs and line breaks go; a broken file gives no name. Yours counts first. The new IDs are understood, the old ones as before.
10    N64 linked with its recomp: the comparison is about the same part of both, and does not say "another game's save?".
11    The Deck: EmuDeck's emulators are found also when every other source is slow. Azahar: the folder that Azahar names; two different folders without a word = not certain.
12    Lichii on the Deck: its player's folder is proposed for the PC's entry, the yes writes the Deck's path only.
13    A game of the list that Steam Cloud keeps is not proposed, with the setting it is; and what is in the list is not called new.
14    RomM: the save that another device sent for the same file links the game; two ROMs with one, another program's save, or a ROM that is linked already: not. Loose .part files: the page says what to do."""
import os, sys
from pathlib import Path
src = (Path(__file__).parent / "test_16_6_pergame.py").read_text(encoding="utf-8"); exec(src[src.index("import os, sys"):src.index("\ndef t1():")])
src = (Path(__file__).parent / "test_1560.py").read_text(encoding="utf-8"); import struct; exec(src[src.index("def ps2(games"):src.index("def icon(")])
GAMES = {"BASLUS-20001HERO": {"BASLUS-20001HERO": b"hero one " * 90, "icon.sys": b"PS2D" + b"i" * 960}, "BESLES-50002STAR": {"data.bin": b"star" * 300, "icon.sys": b"PS2D" + b"s" * 960}, "BASLUS-20003ONLY": {"only": b"o" * 700}}
plain = lambda card: {n: {f: d for f, (d, _) in files.items()} for n, files in card.games().items()}
def t1():
    sys.path.insert(0, str(Rig("lib", entry=False, emus=()).d)); import memcards as m; c = m.Ps2Card(ps2(GAMES)); a = plain(c) == GAMES; new = {"BASLUS-20001HERO": b"hero two " * 400, "more": b"", "icon.sys": b"PS2D"}; when = 1700000000
    c.put("BASLUS-20001HERO", {n: (d, when) for n, d in new.items()}); c.put("BASLUS-20009NEXT", {"x": (b"x" * 5000, when)}); back = m.Ps2Card(c.image()); want = {**GAMES, "BASLUS-20001HERO": new, "BASLUS-20009NEXT": {"x": b"x" * 5000}}; dates = {d for _, d in back.games()["BASLUS-20009NEXT"].values()}
    for n in range(40): back.put("BASLUS-20009NEXT", {"x": (b"y" * (300 * n + 1), when)})      # places are given back: it never gets full of its own leavings
    nine = m.Ps2Card(ps2(GAMES, ecc=False)); nine.put("BASLUS-20003ONLY", {"only": (b"n", when)}); blank = m.ecc(b"\xff" * 512), m.ecc(bytes(512)), m.ecc(b"\x01" + bytes(511))
    return a and plain(m.Ps2Card(c.image())) == want and dates == {when} and plain(back)["BESLES-50002STAR"] == GAMES["BESLES-50002STAR"] and plain(nine)["BASLUS-20003ONLY"] == {"only": b"n"} and all(len(b) == 16 for b in blank) and blank[0][:3] == blank[1][:3] == b"\x77\x7f\x7f" != blank[2][:3], (a, dates, blank)
check("1 a game on a card is replaced, the rest stays", t1)
def t2():
    import memcards as m; raw = ps2(GAMES); bad = []
    for name, files in (("BASLUS-20001HERO", {"x": (b"x" * 900000, 5)}), ("B" * 40, {"x": (b"x", 5)}), ("BASLUS-1", {"a/b": (b"x", 5)}), ("BASLUS-1", {"漢": (b"x", 5)}), ("BASLUS-1", {})):
        c = m.Ps2Card(raw)
        try: c.put(name, files); bad.append(name)
        except OSError: pass
    for broken in (b"", b"junk" * 500, raw[:3000]):
        try: m.Ps2Card(broken).games(); bad.append(len(broken))
        except (OSError, ValueError, IndexError, struct.error): pass
    return not bad, bad
check("2 what cannot be there is refused", t2)
def cards(tag, both=True, **more):
    x = Rig(tag, entry=False, emus=(), games=[], **more); x.dir, x.file = x.home / "PCSX2/memcards/Folder.ps2", x.home / "PCSX2/memcards/Mcd001.ps2"; x.dir.mkdir(parents=True); x.file.write_bytes(ps2(GAMES)); os.utime(x.file, (time.time() - 5000,) * 2); data = x.raw()
    for n, files in GAMES.items():
        for f, d in files.items():
            if both and "ONLY" not in n: (x.dir / n).mkdir(exist_ok=True); (x.dir / n / f).write_bytes(d); os.utime(x.dir / n / f, (time.time() - 6000,) * 2)
    (x.dir / "_pcsx2_superblock").write_bytes(b"s"); [(x.dir / n / "_pcsx2_index").write_bytes(b"list") for n in GAMES if (x.dir / n).is_dir()]; data["Games"].append({"Name": "zEmu_PS2 - card", "Platform": "Emulators", "Process": "pcsx2-qt", "PerGameSource": fwd(x.dir), "PerGameLabel": "PS2"})
    data["Settings"]["StepGroups"].append({"Name": "PS2", "PerFolder": True, "Copies": [{"Name": "folder card", "Path": fwd(x.dir), "Process": ["pcsx2-qt"]}, {"Name": "file card", "Path": fwd(x.file), "Card": True, "Process": ["pcsx2-qt"]}]}); (x.d / "Games.json").write_text(json.dumps(data))
    x.step = lambda: hush(x.instep.step_all, x.sm, x.conf()["Settings"], "Windows", "test")[0]; x.card = lambda: plain(__import__("memcards").Ps2Card(x.file.read_bytes())); x.kept = lambda: sorted((x.d / "Backups/Keep in step/Memory cards").glob("*")); return x
HERO = "BASLUS-20001HERO"
def t3():
    x = cards("three"); first = x.step(); a = x.card() == GAMES and not x.kept(); old = x.file.read_bytes(); (x.dir / HERO / HERO).write_bytes(b"folder played " * 80); r = x.step(); b = x.card() == {**GAMES, HERO: {**GAMES[HERO], HERO: b"folder played " * 80}} and [k.read_bytes() for k in x.kept()] == [old]
    import memcards as m; c = m.Ps2Card(x.file.read_bytes()); c.put(HERO, {HERO: (b"card played " * 200, time.time())}); x.file.write_bytes(c.image()); r2 = x.step(); files = got(x.dir / HERO); own = files.pop("_pcsx2_index", b"") == b"list"; star = own and got(x.dir / "BESLES-50002STAR") == {**GAMES["BESLES-50002STAR"], "_pcsx2_index": b"list"}
    return a and b and files == {HERO: b"card played " * 200} and star and (x.dir / "_pcsx2_superblock").read_bytes() == b"s" and got(x.dir / "BASLUS-20003ONLY") == GAMES["BASLUS-20003ONLY"] and not list(x.home.rglob("*.gsm-part")), (a, b, [(i[0]["name"], i[1], i[3]) for i in first + r + r2], list(files))
check("3 both ways, the card kept first", t3)
def t4():
    x = cards("four"); x.step(); raw = x.file.read_bytes(); (x.dir / HERO / HERO).write_bytes(b"folder " * 90); x.open.add("pcsx2-qt"); shut = x.step(); a = x.file.read_bytes() == raw; x.open.clear()
    import memcards as m; c = m.Ps2Card(raw); c.put(HERO, {HERO: (b"card " * 90, time.time())}); x.file.write_bytes(c.image()); ask = x.step(); mid = x.file.read_bytes() == c.image() and (x.dir / HERO / HERO).read_bytes() == b"folder " * 90; name = next(i[0]["name"] for i in ask if i[1] == "ask"); lines = hush(x.instep.comparison, x.sm, x.conf()["Settings"], "Windows", name)[0]
    said = hush(x.instep.choose, x.sm, x.conf()["Settings"], "Windows", name, "folder card")[0]; return a and mid and lines and {**x.card()[HERO], "_pcsx2_index": b"list"} == got(x.dir / HERO) and x.card()[HERO][HERO] == b"folder " * 90 and not any(i[1] == "ask" for i in x.step()), ([i[1] for i in shut], a, mid, name, lines, said)
check("4 open, and both changed", t4)
def t5():
    x = cards("five"); x.step(); before = got(x.dir); x.file.write_bytes(b"Sony PS2 Memory Card Format " + b"\x01" * 9000); r = x.step(); a = got(x.dir) == before and x.file.stat().st_size == 9028; x.file.unlink(); r2 = x.step(); return a and got(x.dir) == before and not x.file.exists(), [(i[1], i[3]) for i in r + r2]
check("5 a card that cannot be read", t5)
def sfo(**texts):
    keys = b"".join(k.encode() + b"\0" for k in texts); rows, data, at = b"", b"", 0
    for k, t in texts.items(): raw = t.encode() + b"\0"; rows += struct.pack("<HHIII", at, 0x204, len(raw), len(raw), len(data)); data += raw; at += len(k) + 1
    start = 20 + len(rows); return struct.pack("<4sIIII", b"\0PSF", 0x101, start, start + len(keys), len(texts)) + rows + keys + data
HOMES = {"PS3": ("rpcs3", "RPCS3/dev_hdd0/home/00000001/savedata"), "PSP": ("PPSSPPWindows64", "PPSSPP/PSP/SAVEDATA"), "PS4": ("shadPS4", "Shad/user/home/1000"), "Wii": ("Dolphin", "Dolphin/Wii/title/00010000"), "WiiU": ("Cemu", "Cemu/mlc01/usr/save/00050000")}
def five(tag):
    x = Rig(tag, entry=False, emus=(), games=[{"Name": f"zEmu_{s} - {p[0].replace('Windows64', '')}", "Platform": "Emulators", "Process": p[0], "Source": fwd(w / tag / "home" / p[1])} for s, p in HOMES.items()]); x.at = {s: x.home / p[1] for s, p in HOMES.items()}; put = lambda p, b, ago=900: (p.parent.mkdir(parents=True, exist_ok=True), p.write_bytes(b), os.utime(p, (time.time() - ago,) * 2)); x.put = put
    for d in ("BLUS30903-SYS", "BLUS30903-001", "BLUS30903-002", "BLES00760_PROFILE", "HOMEBREW [x]"): put(x.at["PS3"] / d / "DATA.BIN", d.encode()); put(x.at["PS3"] / d / "PARAM.SFO", sfo(SUB_TITLE="no", TITLE="Tales of\nTests™ f" if "30903" in d else "Skate Test"))
    for d in ("ULUS10336DATA00", "ULUS10336DATA01", "UCES00044S"): put(x.at["PSP"] / d / "D.BIN", d.encode())
    put(x.at["PS4"] / "savedata/CUSA00900/SLOT/u.dat", b"blood"); put(x.at["PS4"] / "savedata/CUSA00900/SLOT/sce_sys/param.sfo", sfo(MAINTITLE="Blood Test SaveData")); put(x.at["PS4"] / "trophy/t.xml", b"t"); put(x.at["PS4"] / "savedata/note.txt", b"n")
    put(x.at["Wii"] / "534d4e45/data/w.bin", b"wii"); put(x.at["Wii"] / "534d4e45/data/banner.bin", b"WIBN" + bytes(28) + "Mario Test".encode("utf-16-be").ljust(64, b"\0") + b"more"); (x.at["Wii"] / "48414745/content").mkdir(parents=True)
    put(x.at["WiiU"] / "10143600/user/80000001/s.dat", b"ww"); put(x.at["WiiU"] / "10143600/meta/meta.xml", '<menu><longname_en type="string">THE LEGEND\nThe Wind &amp; Waker</longname_en></menu>'.encode()); return x
WANT = {"PS3 - BLUS30903", "PS3 - BLES00760", "PS3 - HOMEBREW [x]", "PSP - ULUS10336", "PSP - UCES00044", "PS4 - CUSA00900", "Wii - 534d4e45", "Wii U - 10143600"}
def t6():
    global F
    F = x = five("six"); olds = [x.sm.game_dir(root(x), g["Name"]) for g in x.raw()["Games"]]; [save(f / "Current/old.bin", "old", 50) for f in olds]; before = got(x.home); said = x.run(x.new, "y", split=True); raw = {g["Name"]: g for g in x.raw()["Games"]}; c = x.conf(); names = {g["Name"] for g in c["Games"]}
    kept = {n: sorted(k[8:] for k in got(x.sm.game_dir(root(x), n)) if k.startswith("Current/")) for n in WANT}; seen = []
    for g in c["Games"]:
        if g["Name"] in WANT or "other files" in g["Name"]: seen += [str(p) for p in x.sm.get_save_set(g, c["Settings"], "Windows").files(g.get("Include", []), g.get("Exclude", [])).values()]
    every = [str(p) for p in x.home.rglob("*") if p.is_file() and "meta.xml" not in p.name and ".json" not in p.suffix and any(str(p).startswith(str(a)) for a in x.at.values())]; rest = all("Windows" in raw[g].get("SkipOn", []) for g in raw if raw[g].get("Source") and "other files" not in g)
    once = sorted(map(x.instep.path_key, seen)) == sorted(map(x.instep.path_key, every)); return WANT <= names and kept["PS3 - BLUS30903"] == sorted(f"BLUS30903-{s}/{f}" for s in ("SYS", "001", "002") for f in ("DATA.BIN", "PARAM.SFO")) and kept["PS3 - HOMEBREW [x]"] and all(kept.values()) and once and rest and got(x.home) == before and all((f / "Current/old.bin").exists() for f in olds) and "Nothing to do" in x.run(x.new, "y", split=True), (sorted(names), kept, once, rest, set(every) ^ set(seen), said[-700:])
check("6 a backup for each game of five emulators", t6)
def t7():
    import shutil; x = F; name = "PS3 - BLUS30903"; game = lambda: next(g for g in x.conf()["Games"] if g["Name"] == name); nas = x.sm.game_dir(root(x), name); back = lambda: hush(lambda: x.sm.backup_one_game(game(), x.conf()["Settings"], "Windows", root(x), "PC", False, by_itself=False))
    x.put(x.at["PS3"] / "BLUS30903-003/DATA.BIN", b"new slot", 5); shutil.rmtree(x.at["PS3"] / "BLUS30903-001"); beside = {k: v for k, v in got(x.at["PS3"]).items() if "30903" not in k}; back(); now = {k.split("/")[1] for k in got(nas) if k.startswith("Current/")}; old = next(v for v in sorted((nas / "Versions").iterdir()) if (v / "BLUS30903-001").is_dir())
    x.sm.ask = lambda q="": "y"; said = hush(x.sm.restore_version, game(), old, x.conf(), "Windows"); after = {d.name for d in x.at["PS3"].iterdir() if d.name.startswith("BLUS30903")}
    return now == {"BLUS30903-SYS", "BLUS30903-002", "BLUS30903-003"} and after == {"BLUS30903-SYS", "BLUS30903-001", "BLUS30903-002"} and {k: v for k, v in got(x.at["PS3"]).items() if "30903" not in k} == beside, (now, after, said[1][-800:])
check("7 PS3: new, deleted, restored", t7)
def t8():
    x = F; data = x.raw(); port = x.home / "port/BLES00760_PROFILE"; x.put(port / "DATA.BIN", b"BLES00760_PROFILE"); data["Settings"]["StepGroups"].append({"Name": "Skate", "Copies": [{"Name": "RPCS3", "Path": fwd(x.at["PS3"] / "BLES00760_PROFILE"), "Process": ["rpcs3"]}, {"Name": "port", "Path": fwd(port), "Process": ["skate"]}]}); (x.d / "Games.json").write_text(json.dumps(data)); c = x.conf()
    mine = {g["Name"] for g in c["Games"] if x.sm.step_groups_of(c["Settings"], "Windows", g)}; entries = {n for g in x.instep.with_entries(x.sm, x.instep.groups(x.sm, c["Settings"], "Windows"), c["Settings"], "Windows") for n, _ in g["entries"]}
    folders = {n: [p.name for p in x.sm.group_folders(g)] for g in c["Games"] for n in [g["Name"]] if n in ("PS3 - BLES00760", "PS3 - HOMEBREW [x]", "PSP - UCES00044")}; return {n for n in mine if n in WANT} == {n for n in entries if n in WANT} == {"PS3 - BLES00760"} and folders == {"PS3 - BLES00760": ["BLES00760_PROFILE"], "PS3 - HOMEBREW [x]": ["HOMEBREW [x]"], "PSP - UCES00044": ["UCES00044S"]}, (mine, entries, folders)
check("8 one linked PS3 game is one", t8)
def t9():
    import gameids as g; x = F; c = x.conf(); called = {n["Name"]: x.sm.also_known(n) for n in c["Games"] if n["Name"] in WANT}; (x.at["PSP"] / "UCES00044S/PARAM.SFO").write_bytes(b"\0PSF" + b"\xff" * 30); broken = g.name_in_save({"Name": "PSP - UCES00044", "PerGameLabel": "PSP", "PerGameBase": "x"}, x.at["PSP"])
    ids = [g.clean_id(t) for t in ("BLUS30903", "blus-30903", "CUSA00900", "00050000101C4D00", "0001000052464545", "SLUS-21191", "BASLUS-21386", "0100646009FBE000", "00125600", "GZLE", "Dead Cells")]; new = g.NAMES.get("00040000001B5100")
    good = {"PS3 - BLUS30903": "Tales of Tests f", "PS3 - BLES00760": "Skate Test", "PS4 - CUSA00900": "Blood Test", "Wii - 534d4e45": "Mario Test", "Wii U - 10143600": "THE LEGEND The Wind & Waker"}
    return all(t in str(called[n]) for n, t in good.items()) and broken == "" and [i[0] for i in ids] == ["sony", "sony", "sony", "wiiu", "wii", "disc", "disc", "switch", "3ds", "gc", None] and ids[1][1] == "BLUS30903" and new == "Pokemon Ultra Moon", (called, broken, ids)
check("9 names out of the saves", t9)
src = (Path(__file__).parent / "test_16_6_pergame.py").read_text(encoding="utf-8"); exec(src[src.index("def n64("):src.index("def t9():")])
def t10():
    x = n64("ten7"); x.run(x.instep, "1"); two, three = (b"ZELDA3 day %s  ".replace(b"%s", n).ljust(0x20000, b"\xff") for n in (b"two", b"six")); hush(x.instep.step_all, x.sm, x.conf()["Settings"], "Windows", "test"); x.put(x.rec, two, 20); x.put(x.card, x.q.put_in("n64 flash", x.card.read_bytes(), three), 10); r = hush(x.instep.step_all, x.sm, x.conf()["Settings"], "Windows", "test")[0]
    name = next(i[0]["name"] for i in r if i[1] == "ask"); lines = hush(x.instep.comparison, x.sm, x.conf()["Settings"], "Windows", name)[0]; return bool(lines) and "another game" not in " ".join(map(str, lines)).lower(), (lines, [i[1:] for i in r])
check("10 N64 compared in one form", t10)
src = (Path(__file__).parent / "test_16_5_links.py").read_text(encoding="utf-8"); exec(src[src.index('CARD = f"Nin'):src.index("def t9():")])
def t11():
    x = deck("eleven7"); real = x.new.Look.quiver
    def slow(self): self.until = time.monotonic() - 1; self.time_left()      # the time is up here, not after a real second: on a slow machine the emulators took longer than that
    x.new.Look.quiver = x.new.Look.catalogue = slow; found = {p["name"]: p for p in hush(x.new.find, x.sm, x.conf(), "SteamDeck")[0][0]}; x.new.LIMITS["seconds"] = 20; az = found.get("zEmu_3DS - Azahar") or {}; store = x.em / "storage/azahar/sdmc" / CARD; save(store / ONE / IN / "save0.bin", "another one", 50)
    y = lambda: next(p for p in hush(x.new.find, x.sm, x.conf(), "SteamDeck")[0][0] if p["name"] == "zEmu_3DS - Azahar"); two = y(); ini = x.home / ".config/azahar-emu/qt-config.ini"; save(ini, "[Data%20Storage]\nuse_custom_storage=true\nsdmc_directory=" + fwd(x.em / "saves/azahar/saves") + "/\n", 5); said = y(); same = lambda a, b: os.path.normcase(os.path.realpath(a)).lower() == os.path.normcase(os.path.realpath(b)).lower()
    return len(found) == 5 and az.get("sure") and same(two["path"], store) and not two["sure"] and "2 folders" in two["doubt"] and same(said["path"], x.em / "saves/azahar/saves" / CARD) and said["sure"], (sorted(found), two, said)
check("11 the Deck's emulators come first", t11)
def t12():
    user, title = "00112233445566778899AABBCCDDEEFF", "0400D75043018000"; pc = {"Name": "zEmu_Switch - Lichii", "Platform": "Emulators", "Process": "lichii", "SwitchSource": "C:/Lichii/user/save/0000000000000000/" + user}; x = Rig("twelve7", "SteamDeck", entry=False, emus=(), games=[pc]); x.new.EMUDECK_CARDS = (str(x.home),); place = x.home / "card1/Emulation/saves/switch2/lichii/user/save/0000000000000000" / user
    save(place / title / "save.bin", "lichii", 50); before = got(x.home); picks = hush(x.new.find, x.sm, x.conf(), "SteamDeck")[0][0]; same = before == got(x.home); x.sm.ask = lambda q="": ""; said = hush(x.new.add, x.sm, x.conf(), "SteamDeck", picks)[1]; now = next(g for g in x.raw()["Games"] if g["Name"] == pc["Name"]); games = [g["Name"] for g in x.conf()["Games"] if g.get("SwitchTitleID") == title]
    return [p["name"] for p in picks] == [pc["Name"]] and same and now["SwitchSource"] == pc["SwitchSource"] and os.path.realpath(now.get("SwitchSourceSteamDeck", "")) == os.path.realpath(place) and len(games) == 1 and hush(x.new.find, x.sm, x.conf(), "SteamDeck")[0][0] == [], (picks, now, games, said[-500:])
check("12 Lichii on the Deck", t12)
src = (Path(__file__).parent / "test_16_4_links.py").read_text(encoding="utf-8"); exec(src[src.index("def cloudy("):src.index("def t9():")])
def t13():
    x = cloudy("thirteen7"); find = lambda c: hush(x.new.find, x.sm, c, "Windows")[0][0]; c = x.conf(); off = {p["name"] for p in find(c)}; on = find(dict(c, Settings=dict(c["Settings"], NewGamesSteamCloud=True))); new, mine = [p for p in on if not p["entry"]], [p for p in on if p["entry"]]; say = x.new.said_of
    return off == {"No Cloud"} and "Of The Deck" in {p["name"] for p in mine} and "new" in say(new) and "of your list" not in say(new) and say(mine) == "1 game of your list is on this device too: Of The Deck", (off, say(new), say(mine))
check("13 Steam Cloud keeps a game of the list", t13)
def t14():
    x = Rig("fourteen7", entry=False, emus=()); import romm, deckpanel; roms = [{"id": 11, "name": "Odd Name", "fs_name": "odd.chd", "platform_slug": "ps"}, {"id": 12, "name": "Other", "fs_name": "other.chd", "platform_slug": "ps"}]; s = lambda rom, stem="Hero (USA)_1", **m: {"id": rom, "rom_id": rom, "slot": romm.SLOT, "emulator": romm.SLOT, "file_name": stem + " [2026-12-01_10-00-00].mcd", **m}
    class Api:
        def __init__(self, saves): self.all_saves = saves
    f = lambda saves, links=None: romm.linked_by_another(Api(saves), {"links": links or {}}, {"kind": "file", "stem": "Hero (USA)_1", "path": Path("x/Hero (USA)_1.mcd")}, roms); bare = s(11); bare["file_name"] = "Hero (USA)_1.mcd"
    good = f([s(11)]), f([s(11), s(11), s(12, "Else")]), f([bare]), f([s(11, slot=romm.SLOT + " - Hero (USA)_1")]); no = f([s(11), s(12)]), f([s(11, emulator="duckstation")]), f([s(11, slot="mine")]), f([s(11, missing_from_fs=True)]), f([s(99)]), f([]), f([s(11)], {"G": {"rom_id": 11}})
    (x.d / "State").mkdir(exist_ok=True); (x.d / "State/romm-maybe.json").write_text(json.dumps({"games": ["Loose", "Ask Me"], "parts": ["Loose"]})); text = (x.d / "deckpanel.py").read_text(encoding="utf-8"); return all(g and g["rom_id"] == 11 for g in good) and no == (None,) * 7 and "only in loose parts" in text, (good, no)
check("14 RomM: linked as on the other device", t14)
for k, v in ENV.items(): os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
print("\n".join(res))
