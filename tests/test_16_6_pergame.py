"""16.6 checks: a backup for each game of 3DS, RetroArch and the PS2 card, the look inside before linking, N64 saves of another form, Xenia. Made-up devices, emulators and saves in a temporary folder; nothing real is touched.
What and why: one backup for a whole emulator makes a conflict of two games that were played on two devices. Splitting it may not lose or replace a save, and the old backups must stay. A wrong link or a wrong form would spoil a save.
1     newgames --split: shows it and asks; "no" changes nothing, not one byte.
2     The yes: one game for each save of Azahar and RetroArch (two endings of one name apart, a core's folder too, what is left in "other files"), the whole emulators rest, their old backups stay, saves untouched.
3     A second look offers nothing; what was split has every file exactly once.
4     A game that only the NAS has (played on the other device) is in the list with the right place, 3DS and a core's folder too.
5     The Deck: the new entries are proposed in EmuDeck's folder although the whole emulator has it; the whole one rests there after the yes only, and the Deck's different save is not replaced but waits.
6     The PS2 card: the whole memcards folder rests for the folder card that lies in it; the Deck is asked about another card in its slot.
7     The same title ID with files that have nothing in common is not linked; other sizes are a doubt; alike is certain.
8     N64: each kind of memory comes out of RetroArch's file and goes back in without touching the rest; a file of another length is refused.
9     N64 linked: what was played in the recomp is in RetroArch's file and the other way round, the rest of that file stays; not certain before.
10    An N64 save goes into no RetroArch file that is not there: it says so and nothing is changed.
11    3DS names: an ID of eight letters is known as 3DS, and the name comes out of the ROM itself.
12    Xenia: a title with the recomp's ID is offered, not certain while the saves differ; its own profile data is no game.
13    "re:" in Exclude leaves out at the top only, as written."""
import os, sys
from pathlib import Path
src = (Path(__file__).parent / "test_16_5_links.py").read_text(encoding="utf-8"); exec(src[src.index("import os, sys"):src.index("def t1():")])
CARD = f"Nintendo 3DS/{'0' * 32}/{'0' * 32}/title/00040000"
RA = {"Hero (USA).srm": "srm", "Hero (USA).sav": "sav", "mGBA/Hero (USA).srm": "core", "Bros..sav": "dots", "Hero (USA).rtc": "clock", "deep/er/x.srm": "deep"}
def emus(tag, plat="Windows", sets=True, names=("zEmu_3DS - Azahar", "zEmu_3DS - Citra", "zEmu_Retroarch"), **more):
    x = Rig(tag, plat, entry=False, **more); data = x.raw(); ra = x.home / "RetroArch/saves"; data["Games"].append({"Name": "zEmu_Retroarch", "Platform": "Emulators", "Process": "retroarch", "Source" + x.key: fwd(ra)})
    (x.d / "Games.json").write_text(json.dumps(data)); x.ra = ra; [save(ra / n, t * 9, 500) for n, t in RA.items()]
    for e in ("Citra", "Azahar"): save(x.emu(e) / "save0.bin", "majora", 500); save(x.emu(e, TWO) / "save0.bin", "ocarina", 500); save(x.home / e / CARD3 / ONE / "data/00000001.metadata", "meta", 500)
    return x
root = lambda x: Path(x.sm.get_roots(x.conf()["Settings"], x.plat)[0])
def t1():
    x = emus("one"); before, book = got(x.home), (x.d / "Games.json").read_bytes(); said = x.run(x.new, "n", split=True)
    return got(x.home) == before and (x.d / "Games.json").read_bytes() == book and "Nothing was changed" in said and "zEmu_3DS - Azahar games: 2 games" in said, said
check("1 no changes nothing", t1)
def t2():
    global X
    X = x = emus("two"); old = {n: x.sm.game_dir(root(x), n) for n in ("zEmu_Retroarch", "zEmu_3DS - Azahar")}; [save(f / "Current/old.bin", "old", 50) for f in old.values()]; before = got(x.home); said = x.run(x.new, "y", split=True); raw = {g["Name"]: g for g in x.raw()["Games"]}; names = {g["Name"] for g in x.conf()["Games"]}
    want = {"3DS - " + ONE, "3DS - " + TWO, "RetroArch - Hero (USA)", "RetroArch sav - Hero (USA)", "RetroArch - mGBA ~ Hero (USA)", "RetroArch sav - Bros."}; kept = {n: [b for k, b in got(x.sm.game_dir(root(x), n)).items() if k.startswith("Current")] for n in want}
    rest = all("Windows" in raw[n].get("SkipOn", []) for n in ("zEmu_Retroarch", "zEmu_3DS - Azahar", "zEmu_3DS - Citra")); other = sorted(k for k in got(x.sm.game_dir(root(x), "zEmu_Retroarch other files")) if k.startswith("Current"))
    return want <= names and all(kept.values()) and rest and got(x.home) == before and all((f / "Current/old.bin").read_text() == "old" for f in old.values()) and other == ["Current/Hero (USA).rtc", "Current/deep/er/x.srm"] and raw["zEmu_3DS - Azahar games"]["ProcessOther"] == ["citra"], (rest, other, {k: len(v) for k, v in kept.items()}, said[said.find("First backup: 3DS - 00125600"):][:1600])
check("2 the yes splits, old backups stay", t2)
def t3():
    x = X; c = x.conf(); s = c["Settings"]; seen = []
    for g in c["Games"]:
        if "RetroArch" in g["Name"] or "other files" in g["Name"]: seen += [str(p) for p in x.sm.get_save_set(g, s, "Windows").files(g.get("Include", []), g.get("Exclude", [])).values()]
    return "Nothing to do" in x.run(x.new, "y", split=True) and sorted(map(x.instep.path_key, seen)) == sorted(x.instep.path_key(x.ra / n) for n in RA), seen
check("3 every file once, and nothing more to do", t3)
def t4():
    x = X; r = root(x); import time; [save(x.sm.game_dir(r, n) / "Current/a.bin", "x", 5) for n in ("3DS - 00033700", "RetroArch - Snes9x ~ Other")]; x.sm.forget_layout(r); g = {g["Name"]: g for g in x.conf()["Games"]}
    return all(n in g for n in ("3DS - 00033700", "RetroArch - Snes9x ~ Other")) and Path(g["3DS - 00033700"]["Source"]) == x.home / "Azahar" / CARD3 / "00033700" / IN and Path(g["RetroArch - Snes9x ~ Other"]["Source"]) == x.ra / "Snes9x/Other.srm" and sum(n.startswith("RetroArch sav - Bros") for n in g) == 1, sorted(g)
check("4 a game that only the NAS has", t4)
def t5():
    pc = {g["Name"]: g for g in X.raw()["Games"]}; games = [pc[n] for n in pc if n.startswith("zEmu_")]; x = Rig("five", "SteamDeck", entry=False, emus=(), games=games); em = x.home / "card1/Emulation"; x.new.EMUDECK_CARDS = (str(x.home),); data = x.raw(); ra = em / "saves/retroarch/saves"
    for g in data["Games"]:
        if g["Name"] == "zEmu_Retroarch": g["SourceSteamDeck"] = fwd(ra) + "/"
        for k in ("Source", "PerFileSource", "PerGameSource"):
            if g.get(k): g[k] = ("C:/RetroArch/saves" if "etro" in g["Name"] else "C:/Azahar/" + CARD3)
    (x.d / "Games.json").write_text(json.dumps(data)); save(ra / "Hero (USA).srm", "the Deck's", 50); save(ra / "Hero (USA).rtc", "c", 50); save(ra / "New.sav", "new", 50); save(em / "saves/azahar/saves" / CARD / ONE / IN / "save0.bin", "deck", 50)
    nas = x.sm.game_dir(root(x), "RetroArch - Hero (USA)"); save(nas / "Current/Hero (USA).srm", "the PC's", 9000); picks = hush(x.new.find, x.sm, x.conf(), "SteamDeck")[0][0]; names = {p["name"] for p in picks}; before = [g.get("SkipOn") for g in x.raw()["Games"] if g["Name"] == "zEmu_Retroarch"][0]
    x.sm.ask = lambda q="": ""; said = hush(x.new.add, x.sm, x.conf(), "SteamDeck", picks)[1]; now = {g["Name"]: g for g in x.raw()["Games"]}; waits = set(x.sm.load_conflicts(x.sm.get_device_name(x.conf()["Settings"], "SteamDeck")))
    return names == {"zEmu_Retroarch srm games", "zEmu_Retroarch sav games", "zEmu_Retroarch other files", "zEmu_3DS - Azahar games"} and "SteamDeck" not in (before or []) and "SteamDeck" in now["zEmu_Retroarch"]["SkipOn"] and (ra / "Hero (USA).srm").read_text() == "the Deck's" and (nas / "Current/Hero (USA).srm").read_text() == "the PC's" and waits == {"RetroArch - Hero (USA)"}, (names, before, now["zEmu_Retroarch"], waits, said[-500:])
check("5 the Deck takes them over, nothing replaced", t5)
def t6():
    games = lambda h, k="": [{"Name": "zEmu_PS2 - PCSX2", "Platform": "Emulators", "Process": "pcsx2-qt", "Source" + k: fwd(h)}, {"Name": "zEmu_PS2 - card", "Platform": "Emulators", "Process": "pcsx2-qt", "PerGameSource" + k: fwd(h / "Main.ps2"), "PerGameLabel": "PS2"}]
    x = Rig("six", entry=False, emus=(), games=games(w / "six/home/PCSX2/memcards")); save(x.home / "PCSX2/memcards/Main.ps2/BASLUS-21386A/a.bin", "x", 50); said = x.run(x.new, "y", split=True); raw = {g["Name"]: g for g in x.raw()["Games"]}; again = x.run(x.new, "y", split=True)
    seen = []
    for n, slot in enumerate(("Mcd001.ps2", "Main.ps2")):
        y = Rig(f"six{n}", "SteamDeck", entry=False, emus=(), games=[dict(raw["zEmu_PS2 - PCSX2"], Source="C:/PCSX2/memcards", SourceSteamDeck=fwd(w / f"six{n}/home/c/Emulation/saves/pcsx2/saves")), dict(raw["zEmu_PS2 - card"], PerGameSource="C:/PCSX2/memcards/Main.ps2")]); y.new.EMUDECK_CARDS = (str(y.home),)
        save(y.home / "c/Emulation/saves/pcsx2/saves/Main.ps2/BASLUS-21386A/a.bin", "x", 50); save(y.home / ".config/PCSX2/inis/PCSX2.ini", f"[MemoryCards]\nSlot1_Filename = {slot}\n", 50); seen.append([(p["name"], p["sure"], p["doubt"], p["games"]) for p in hush(y.new.find, y.sm, y.conf(), "SteamDeck")[0][0]])
    return raw["zEmu_PS2 - PCSX2"]["SkipOn"] == ["Windows"] and raw["zEmu_PS2 - card"]["InsteadOf"] == ["zEmu_PS2 - PCSX2"] and "Nothing to do" in again and [s[0][:2] for s in seen] == [("zEmu_PS2 - card", False), ("zEmu_PS2 - card", True)] and "Mcd001.ps2" in seen[0][0][2], (said, raw, seen)
check("6 the PS2 card", t6)
def t7():
    x = of("PS3", "seven"); (x.theirs / "save0.bin").rename(x.theirs / "OTHER.DAT"); no = hush(x.linking.find, x.sm, x.conf(), "Windows")[0]; y = of("PS3", "sevenb", port="p" * 90).find(); z = of("PS3", "sevenc", port="p" * 60).find()
    return no[0] == [] and any("not alike" in n for n in no[1]) and [o["sure"] for o in y] == [False] and "other sizes" in y[0]["doubt"] and [o["sure"] for o in z] == [True], (no, y, z)
check("7 a look inside before linking", t7)
def t8():
    import quiver as q; full = bytes((i * 7 + i // 256) % 251 for i in range(q.N64_FILE)); bad = []
    for form, (at, size, turn) in q.FORMS.items():
        part = q.out_of(form, full); new = bytes(reversed(part)); now = q.put_in(form, full, new)
        if not (len(part) == size and q.out_of(form, now) == new and now[:at] == full[:at] and now[at + size:] == full[at + size:] and q.put_in(form, full, part) == full and (part != full[at:at + size]) == turn): bad.append(form)
    for f in (lambda: q.out_of("n64 sram", full[:-1]), lambda: q.put_in("n64 sram", full, b"x")):
        try: f(); bad.append("taken")
        except OSError: pass
    return not bad and q.turned(b"ABCDEFGH") == b"DCBAHGFE", bad
check("8 N64 in and out", t8)
def n64(tag, other=True):
    x = Rig(tag, entry=False, emus=()); import quiver as q; x.q = q; data = x.raw(); ra = x.home / "RetroArch/saves"; x.rec = x.home / "Zelda64Recompiled/saves/mm.n64.us.1.0.bin"; x.card = ra / "Legend of Zelda, The - Majora's Mask (U).srm"
    data["Games"] += [{"Name": "zEmu_Retroarch", "Platform": "Emulators", "Process": "retroarch", "Source": fwd(ra)}, {"Name": "yRecomp_Zelda64Recompiled", "Process": "Zelda64Recompiled", "Source": fwd(x.rec.parent)}]; (x.d / "Games.json").write_text(json.dumps(data)); put = lambda p, b, ago: (save(p, "", ago), p.write_bytes(b), os.utime(p, (time.time() - ago,) * 2)); x.put = put
    blank = bytes([7]) * 0x28800 + b"\xff" * 0x20000; x.one = b"ZELDA3 day one  ".ljust(0x20000, b"\xff"); put(x.card, q.put_in("n64 flash", blank, x.one), 900); put(x.rec, x.one, 800); put(x.rec.with_name(x.rec.name + ".bak"), x.one, 950); return x
def t9():
    x = n64("nine"); o = x.find(); ok = len(o) == 1 and {Path(c["path"]) for c in o[0]["copies"]} == {x.card, x.rec}; x.run(x.instep, "1"); g = x.raw()["Settings"]["StepGroups"]; step = lambda: hush(x.instep.step_all, x.sm, x.conf()["Settings"], "Windows", "test")[0]
    two = b"ZELDA3 day two  ".ljust(0x20000, b"\xff"); x.put(x.rec, two, 20); step(); there = x.card.read_bytes(); a = x.q.out_of("n64 flash", there) == two and there[:0x28800] == bytes([7]) * 0x28800; three = b"ZELDA3 day three".ljust(0x20000, b"\xff"); x.put(x.card, x.q.put_in("n64 flash", there, three), 2); r = step(); b = x.rec.read_bytes() == three
    y = n64("nineb"); y.put(y.rec, two, 20); d = y.find(); return ok and a and b and "n64 flash" in json.dumps(g) and not d[0]["sure"] and not list(x.home.rglob("*.gsm-part")), (o, a, b, g, [(i[1], i[3]) for i in r], d)
check("9 N64 linked, both ways", t9)
def t10():
    x = n64("ten"); x.run(x.instep, "1"); x.card.unlink(); before = got(x.home); r = hush(x.instep.step_all, x.sm, x.conf()["Settings"], "Windows", "test")[0]; return got(x.home) == before and not any(i[1] == "copy" for i in r), [i[1:] for i in r]
check("10 no RetroArch file yet", t10)
def t11():
    import gameids as g; rom = w / "roms3"; rom.mkdir(); head = lambda magic, at: (bytearray(0x200)); h = head(0, 0); h[0x100:0x104] = b"NCSD"; h[0x108:0x110] = bytes.fromhex("0004000000125600")[::-1]; (rom / "Majora's Mask 3D (Europe) [x].3ds").write_bytes(h); (rom / "bad.cci").write_bytes(b"x")
    conf = w / "conf3"; conf.mkdir(); (conf / "qt-config.ini").write_text("Paths\\gamedirs\\1\\path=INSTALLED\nPaths\\gamedirs\\3\\path=" + fwd(rom) + "\n"); names = g.roms_3ds([conf])
    return names == {"0004000000125600": "Majora's Mask 3D"} and g.id_of({"Name": "3DS - 00125600"}) == ("3ds", "0004000000125600") and g.clean_id("SLUS-21191")[0] == "disc" and g.clean_id("0100646009FBE000")[0] == "switch" and g.clean_id("GZLE")[0] == "gc", names
check("11 3DS names", t11)
def t12():
    x = Rig("twelve", entry=False, emus=()); data = x.raw(); con = x.home / "Xenia/content/E0300000"; data["Games"].append({"Name": "zEmu_X360 - Xenia", "Platform": "Emulators", "Process": "xenia_canary", "PerGameSource": fwd(con), "PerGameLabel": "X360", "PerGameFilter": "(?!FFFE)[0-9A-F]{8}"}); (x.d / "Games.json").write_text(json.dumps(data))
    save(con / "4D5307F1/00000001/Slot/save.dat", "x" * 40, 50); save(con / "FFFE07D1/00010000/p.gpd", "x", 50); port = x.quiver / "Ports/X360/Fable-Port"; save(port / "saves/Slot/save.dat", "y" * 40, 40)
    look = x.linking.Finder(x.sm, x.conf(), "Windows"); look.ports = lambda: [{"name": "Fable", "names": ["Fable"], "ids": {"4D5307F1"}, "system": "X360", "install": port, "exe": "fable", "places": [(port / "saves", True, "")]}]; em = [e for e in look.emulated() if e["kind"] == "folder"]; look.new_ones(); o = look.offers
    return {g["Name"] for g in x.conf()["Games"] if g["Name"].startswith("X360")} == {"X360 - 4D5307F1"} and len(em) == 1 and len(o) == 1 and not o[0]["sure"] and set(places(o[0]).values()) == {con / "4D5307F1/00000001", port / "saves"}, (o[0]["sure"], places(o[0]))
check("12 Xenia", t12)
def t13():
    f = lambda n, p: not X.sm.is_wanted(n, [], p); p = [r"re:([^/]+/)?[^/]+\.(srm|sav)", "*.tmp"]; return [bool(f(n, p)) for n in ("a.srm", "x/a.SAV", "x/y/a.srm", "a.rtc", "b.tmp")] == [True, True, False, False, True], ""
check("13 re: in Exclude", t13)
for k, v in ENV.items(): os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
print("\n".join(res))
