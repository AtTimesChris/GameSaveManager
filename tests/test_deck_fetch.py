"""15.9.36 checks: the Deck fetches newer saves by itself (TODO 358, the user's wish of 2026-12-23). What and why (made-up games, programs and NAS in a temporary folder; nothing real is touched):
Until now the Deck's watcher only backed up: a game started without the launch option used the Deck's own save, also when you were further on the PC. The danger of a fetch there is a game that is
open and that nobody knows: its save would be replaced under it. So the watcher must be sure that nothing is open.
1     What counts as an open game: everything Steam started (its reaper), also a game that nobody knows, an emulator by any of its names, a Windows program under Proton. Not: Wine's own
      services, the desktop's file manager, this program's own command lines, Steam itself.
2     Nothing is open and the PC sent a newer save: it is fetched, the save from before is in Versions, once.
3     A game that Steam started and nobody knows is open: nothing is fetched for an hour; soon after it has ended it is.
4     The game is started while the newer save is on its way: nothing of the save is changed, no half save, and it is fetched after the game has ended (the copy is not called bad).
5     The Deck wakes up and the Wi-Fi is not there yet: the NAS is asked every minute, and the save is there a minute after it answers. Without waking up it is asked every half hour.
6     Both devices changed the save: nothing is replaced, it waits for your choice.
7     On the desktop nothing is fetched by itself: a game can be open there under a name that nobody knows (a native Linux game whose entry holds the PC's name). In gaming mode, where Steam
      starts everything, also a game without a program name. A gamescope on the desktop (Lutris) is no gaming mode.
8     A save that Steam Cloud brings as well is left to Steam.
9     A game is opened while a newer save is on the NAS: you are told at once, with the game's name. Not when there is none, and not when launch looks after the game.
10    The setting DeckWatchFetch switched off: never a fetch. The PC does it whatever that setting says.
11    A backup that was made without the NAS is sent by the watcher too, unless the Deck's timer is on, which does that.
12    The PC: a game opened while a save is on its way is safe there too, and an ordinary fetch works as before.
13    A Switch game that is called by its code (the user's Pokemon game, TODO 361): NEEDS YOU in gaming mode, its page WHY DO THESE WAIT, the question itself and the watcher's notice show its real name.
14    The first screen of gaming mode says which save was the last one and whether it is on the NAS (TODO 9): on the NAS, not there yet, fetched from the other device, waits for you, only here (Holiday
      mode). The screen still fits, also with a long name.
Found by the attacker in the first form of this change:
15    A fetch or backup that takes longer than a minute is not taken for sleep: it began again and again, also on the PC. Real sleep is still noticed.
16    The Wi-Fi goes away while a save is on its way: tried again a minute after it is back, without a notice. It was called a bad copy until the watcher started again. A copy that really is damaged is
      told once and not tried again.
17    A save that you restored here and did not choose for the other devices keeps its protection when the PC sends a newer one: it still waits, also with ConflictPolicy AutoNewest.
18    What check 9 says is true: after closing the game the newer save is there within two minutes; when nothing will be fetched it says Sync all; a save that waits for your choice is not named.
19    An emulator is started right after the last question: the other emulator's copy is not written, its old copy never counts as the newest save, and it is brought in step at the next backup.
20    The list of programs cannot be read in the middle of a fetch: nothing is changed, no temporary folder stays, and it is fetched later.
21    A NAS that hangs at each file: the round stops at the second one. One slow answer (disks that were asleep) does not stop it.
22    Two saves of one GameCube game in NEEDS YOU: the end of its code stands before the name, so you can tell them apart.
23    A game that nobody knows (its name in Games.json is another one) is played in gaming mode: backed up within two minutes after Steam's game has ended, not after 5 to 15 (the user's question). Not while it
      is open and its save is still changing."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from deck_lab import *
import threading
def t1():
    d, sm, pcwatch = device("one", []); wrong = {}
    for words, hope in ((["/home/deck/.local/share/Steam/ubuntu12_32/reaper", "SteamLaunch", "AppId=12", "--", "/g/Unknown"], True), (["/x/reaper", "SteamLaunch", "AppId=3", "--", "python3", "/x/savemanager.py", "launch", "Eve", "--", "x"], True),
                        (["/tmp/.mount_x/usr/bin/duckstation-qt"], True), (["/bin/bash", "/e/launchers/ryujinx.sh"], True), (["python3", "/p/proton", "waitforexitandrun", "/g/Game.exe"], True), (["Z:\\g\\Game.exe"], True),
                        (["C:\\windows\\system32\\services.exe"], False), (["/usr/bin/dolphin", "/home"], False), (["python3", "/x/savemanager.py", "pcwatch", "--auto"], False), (["/home/deck/.local/share/Steam/ubuntu12_32/steam", "-gamepadui"], False), ([], False), (["/usr/bin/konsole"], False)):
        got = pcwatch.open_game([(1, ["/sbin/init"]), (2, words)])
        if bool(got) != hope: wrong[" ".join(words)[:60]] = got
    return not wrong and pcwatch.desktop_mode([(1, ["/usr/bin/plasmashell"])]) and not pcwatch.desktop_mode([(1, ["/usr/bin/gamescope-wl", "x"])]) and not pcwatch.desktop_mode([(1, ["/x/ubuntu12_32/steam", "-steamdeck", "-gamepadui"])]) and pcwatch.desktop_mode([(1, ["/x/steam", "-gamepadui"]), (2, ["/usr/bin/plasmashell"])]) and pcwatch.desktop_mode([(1, ["/x/steam"])]), wrong
check("1 what counts as an open game", t1)
GAMING = [(5, ["/usr/bin/gamescope-wl", "--steam"])]; UNKNOWN = (77, ["/x/reaper", "SteamLaunch", "AppId=9", "--", "/g/Unknown"])
def two(tag, games=None, **settings):
    """The PC and the Deck with the same save, then a newer one from the PC on the NAS; the Deck's watcher with a clock, a list of programs and of command lines of its own."""
    names, lines, down = set(), list(GAMING), []; games = games or [{"Name": "Eve", "Process": "eve"}]; both = []
    for dev, plat in (("pc", "Windows"), ("dk", "SteamDeck")):
        d, sm, pcwatch = device(tag + dev, [dict(g, **place(tag + dev, g["Name"])) for g in games], plat, **settings); c = json.loads((d / "Games.json").read_text()); c["Settings"]["BackupRoots"] = {q: fwd(w / (tag + "pc") / "nas") for q in ("Windows", "SteamDeck", P)}
        (d / "Games.json").write_text(json.dumps(c)); both.append((d, sm, pcwatch))
    (d1, pc, _), (d2, dk, watch) = both; now = [time.time()]; did, told = [], []
    for g in games: save(w / (tag + "pc") / g["Name"] / "s.dat", "one", 90000); to_nas(pc, g["Name"], "Windows"); save(w / (tag + "dk") / g["Name"] / "s.dat", "one", 90000); to_nas(dk, g["Name"])
    for g in games: save(w / (tag + "pc") / g["Name"] / "s.dat", "two, from the PC", 3000); to_nas(pc, g["Name"], "Windows")
    real = dk.reachable; dk.reachable = lambda p, *a: not down and real(p, *a); dk.push_logs = lambda *a: 0
    x = watch.Watcher(dk, "SteamDeck", running=lambda: (set(names), {1}), clock=lambda: now[0], command=lambda *a: did.append(a) or 0, notice=lambda a, b: told.append(b), helper=lambda *a: False, files=lambda: [], commands=lambda: list(lines))
    def go(seconds, step=20):
        for _ in range(int(seconds // step)):
            now[0] += step; hush(x.look)
            for t in (getattr(x, "asking", None), getattr(x, "listening", None)): t.join() if t else None      # 16.0: listen
    here = lambda n="Eve": {p.name: p.read_text() for p in (w / (tag + "dk") / n).rglob("*") if p.is_file()}
    old = lambda n="Eve": [p.read_text() for r in ((tag + "dk") + "/local", (tag + "pc") + "/nas") for f in (w / r).rglob(n) for p in f.glob("Versions/*/s.dat")]
    return dict(x=x, dk=dk, pc=pc, watch=watch, now=now, did=did, told=told, names=names, lines=lines, down=down, go=go, here=here, old=old, tag=tag)
def t2():
    e = two("two"); before = e["here"](); e["go"](100); return before == {"s.dat": "one"} and e["here"]() == {"s.dat": "two, from the PC"} and "one" in e["old"]() and not e["dk"].waiting_conflicts("Deck") and "Fetched" in " ".join(e["x"].history + [e["x"].last]), (e["here"](), e["x"].history, e["x"].last)
check("2 a newer save is fetched while nothing is open", t2)
def t3():
    e = two("three"); e["lines"].append(UNKNOWN); e["go"](3600); a = e["here"](); e["lines"].pop(); e["go"](120); return a == {"s.dat": "one"} and e["here"]() == {"s.dat": "two, from the PC"}, (a, e["here"]())
check("3 a game that nobody knows is open", t3)
def t4():
    e = two("four"); real = e["dk"].bring_here
    def slow(*a): e["lines"].append(UNKNOWN); return real(*a)
    e["dk"].bring_here = slow; e["go"](100); a, refused, busy = e["here"](), dict(e["x"].refused), list((w / "fourdk").rglob("*.gsm-part")); e["dk"].bring_here = real; e["lines"].pop(); e["go"](120)
    return a == {"s.dat": "one"} and not refused and not busy and not e["x"].troubles and e["here"]() == {"s.dat": "two, from the PC"}, (a, refused, busy, e["here"](), e["x"].last)
check("4 a game is started while the save is on its way", t4)
def t5():
    e = two("five"); e["down"].append(1); e["go"](100); e["now"][0] += 8 * 3600; asked = []; real = e["x"].fetch; e["x"].fetch = lambda: asked.append(e["now"][0]) or real(); e["go"](300); woke = len(asked); e["down"].clear(); e["go"](70); a = e["here"](); asked.clear(); e["go"](7200); return woke >= 4 and a == {"s.dat": "two, from the PC"} and 3 <= len(asked) <= 5, (woke, a, len(asked))
check("5 waking up without Wi-Fi", t5)
def t6():
    e = two("six"); save(w / "sixdk" / "Eve" / "s.dat", "two, from the Deck", 2000); e["go"](200); return e["here"]() == {"s.dat": "two, from the Deck"} and list(e["dk"].waiting_conflicts("Deck")) == ["Eve"], (e["here"](), e["dk"].waiting_conflicts("Deck"))
check("6 both changed: your choice", t6)
def t7():
    e = two("seven", [{"Name": "Eve"}, {"Name": "Hollow", "Process": "Hollow_Knight.exe"}]); native = (8, ["/home/deck/Games/Heroic/HK/hollow_knight.x86_64"]); said = []
    for lines in ([(5, ["/usr/bin/plasmashell"]), native], [(5, ["/usr/bin/plasmashell"]), (6, ["/usr/bin/gamescope", "-W", "1280", "--", "/g/Eve"]), (7, ["/g/Eve"])], [native]): e["lines"][:] = lines; e["go"](2400); said.append((e["here"](), e["here"]("Hollow")))
    e["lines"][:] = [(4, ["/bin/bash", "/usr/bin/gamescope-session"]), *GAMING]; e["go"](200); new = {"s.dat": "two, from the PC"}
    return all(x == ({"s.dat": "one"}, {"s.dat": "one"}) for x in said) and e["here"]() == new and e["here"]("Hollow") == new, (said, e["here"](), e["here"]("Hollow"))
check("7 gaming mode only", t7)
def t8():
    e = two("eight"); import healthcheck; real = healthcheck.steam_cloud_games; healthcheck.steam_cloud_games = lambda *a: ["Eve"]
    try: e["go"](4000)
    finally: healthcheck.steam_cloud_games = real
    return e["here"]() == {"s.dat": "one"} and "Steam" in " ".join(e["x"].history + [e["x"].last]) or e["here"]() == {"s.dat": "one"} and "Eve" in e["x"].refused, (e["here"](), e["x"].refused)
check("8 a save that Steam Cloud keeps too", t8)
def t9():
    e = two("nine", [{"Name": "Eve", "Process": "eve"}, {"Name": "Other", "Process": "other"}]); hush(e["dk"].pull_now, e["dk"].load_config()["Games"][1], e["dk"].load_config(), "SteamDeck"); e["x"].next_fetch = 1e12; e["go"](20)
    e["names"].add("other"); e["go"](40); a = list(e["told"]); e["names"].clear(); e["go"](60); lock = e["x"].launch_file("Eve"); lock.parent.mkdir(exist_ok=True); lock.write_text("1"); e["names"].add("eve"); e["go"](40); b = list(e["told"]); e["names"].clear(); e["go"](60); lock.unlink(missing_ok=True); e["go"](40); e["told"].clear(); e["names"].add("eve"); e["go"](40)
    return not a and not b and len(e["told"]) == 1 and "Eve" in e["told"][0] and "newer save" in e["told"][0], (a, b, e["told"])
check("9 a game is opened while a newer save is on the NAS", t9)
def t10():
    e = two("ten", DeckWatchFetch=False); e["go"](4000); assert not e["x"].desktop; a = e["here"](); y = e["watch"].Watcher(e["pc"], "Windows", running=lambda: (set(), {1}), command=lambda *a: 0, notice=lambda *a: None); return a == {"s.dat": "one"} and y.may_fetch() and not e["x"].may_fetch() and "DeckWatchFetch" in e["dk"].KNOWN_SETTING_KEYS and any(i[2] == "DeckWatchFetch" for i in e["dk"].SETTING_ITEMS), a
check("10 switched off", t10)
def t11():
    said = []
    for on in (False, True):
        e = two(f"eleven{int(on)}"); save(w / f"eleven{int(on)}dk" / "Eve" / "s.dat", "two, from the PC", 3000); hush(e["dk"].pull_now, e["dk"].load_config()["Games"][0], e["dk"].load_config(), "SteamDeck"); save(w / f"eleven{int(on)}dk" / "Eve" / "s.dat", "three", 1000); r = backed_up(e["dk"], "Eve"); e["x"].timer_sends = lambda on=on: on; e["go"](100); said.append((r, ("sync", "--quick") in e["did"]))
    return said == [("backed_up", True), ("backed_up", False)], said
check("11 backups made without the NAS", t11)
def t12():
    e = two("twelve"); pc, dk = e["pc"], e["dk"]; hush(dk.pull_now, dk.load_config()["Games"][0], dk.load_config(), "SteamDeck"); save(w / "twelvedk" / "Eve" / "s.dat", "three, from the Deck", 1000); to_nas(dk, "Eve"); names, told = set(), []; now = [time.time()]
    y = e["watch"].Watcher(pc, "Windows", running=lambda: (set(names), {1}), clock=lambda: now[0], command=lambda *a: 0, notice=lambda a, b: told.append(b), files=lambda: []); y.check_some = lambda *a: None; pc.push_logs = lambda *a: 0; real = pc.bring_here
    def slow(*a): names.add("eve"); return real(*a)
    live = w / "twelvepc" / "Eve" / "s.dat"; pc.bring_here = slow; hush(y.look); now[0] += 61; hush(y.look); a = live.read_text(); pc.bring_here = real; names.clear()
    for _ in range(12): now[0] += 20; hush(y.look)
    return a == "two, from the PC" and live.read_text() == "three, from the Deck" and not told, (a, live.read_text(), told, y.last)
check("12 the PC", t12)
def t13():
    code = "Switch - 01003D200BAA2000"; base = w / "thirteen" / "nand"; save(base / "01003D200BAA2000" / "s", "a", 9000)
    d, sm, pcwatch = device("thirteen", [{"Name": "zEmu_Switch - Eden", "Platform": "Emulators", "Process": "eden", **{"SwitchSource" + q: fwd(base) for q in ("", "SteamDeck", "Linux")}}], P); config = sm.expand_games(sm.load_config(), P); game = next(g for g in config["Games"] if g["Name"] == code)
    primary = sm.get_roots(config["Settings"], P)[0]; hush(sm.backup_game, game, config["Settings"], P, primary, "Other", False); dev = sm.get_device_name(config["Settings"], P); sm.note_conflict(dev, code, "both changed")
    out = hush(lambda: sm.big_menu(config, P, keys=["pick:NEEDS YOU", "pick:WHY DO THESE", "back", "back", "back"]))[1]; told = []
    x = pcwatch.Watcher(sm, P, running=lambda: (set(), {1}), command=lambda *a: 0, notice=lambda a, b: told.append(b)); hush(x.needs_you); text = sm.conflict_text(game, {}, dev); name = "Pokemon Mystery Dungeon"
    return f"CHOOSE: {name}" in out and "CHOOSE: Switch - 0100" not in out and name in text and len(told) == 1 and name in told[0] and code not in told[0], (told, text[:120], [l.strip()[:90] for l in out.splitlines() if "CHOOSE" in l or "Pokemon" in l][:6])
check("13 names instead of codes in NEEDS YOU", t13)
def t14():
    long = "A game with a very long name that would not fit on a line of the Deck"; e = two("fourteen", [{"Name": "Eve", "Process": "eve"}, {"Name": long}]); dk = e["dk"]; c = lambda: dk.expand_games(dk.load_config(), "SteamDeck"); said = []
    row = lambda: said.append(dk.last_save_line(c(), "SteamDeck")); later = iter(range(1, 99)); stamp = lambda: time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(time.time() + 60 * next(later)))
    dk.note_recent("Deck", "Eve", "Deck", stamp()); row(); e["go"](100); dk.note_recent("Deck", "Eve", "PC", stamp()); row(); dk.note_recent("Deck", "Eve", "Deck", stamp()); dk.note_conflict("Deck", "Eve", "both changed"); row(); dk.note_conflict("Deck", "Eve", None)
    save(w / "fourteendk" / long / "s.dat", "three", 10); r = backed_up(dk, long); dk.note_recent("Deck", long, "Deck", time.strftime("%Y-%m-%dT%H:%M:%S")); dk.recent_file("Deck").write_text(json.dumps({long: {"when": time.strftime("%Y-%m-%dT%H:%M:%S"), "device": "Deck"}})); row(); real = dk.holiday_mode; dk.holiday_mode = lambda *a: True; row(); dk.holiday_mode = real
    out = hush(lambda: dk.big_menu(c(), "SteamDeck", keys=["back"]))[1]; ends = ("on the NAS.", "fetched from PC.", "waits for your choice (NEEDS YOU).", "not on the NAS yet.", "only on this device.")
    return len(said) == 5 and all(s.startswith("Last save: ") and s.endswith(x) for s, x in zip(said, ends)) and "not" not in said[0] and "Last save: A game with" in out and all(len(s) < 90 for s in said), (said, r, out[:200])
check("14 the last save on the first screen", t14)
def t15():
    e = two("fifteen"); x, now, asked = e["x"], e["now"], []
    def long(): asked.append(now[0]); now[0] += 65; return True
    x.fetch = long; e["go"](7200); a = len(asked); now[0] += 5000; asked.clear(); e["go"](80); b = len(asked)
    y = e["watch"].Watcher(e["pc"], "Windows", running=lambda: (set(), {1}), clock=lambda: now[0], command=lambda *a: 0, notice=lambda *a: None, files=lambda: []); y.fetch = long; y.check_some = lambda *a: None; e["pc"].push_logs = lambda *a: 0; asked.clear()
    for _ in range(360): now[0] += 20; y.look()
    return 3 <= a <= 5 and b == 1 and 3 <= len(asked) <= 5, (a, b, len(asked))
check("15 its own work is no sleep", t15)
def t16():
    e = two("sixteen"); real = e["dk"].bring_here
    def gone(*a): e["down"].append(1); raise OSError("the network name is no longer available")
    e["dk"].bring_here = gone; e["go"](100); a = (e["here"](), dict(e["x"].refused), list(e["told"])); e["dk"].bring_here = real; e["go"](200); e["down"].clear(); e["go"](1900); b = e["here"]()
    f = two("sixteenb"); q = next((w / "sixteenbpc" / "nas").rglob("Eve")) / "Current" / "s.dat"; q.write_text("damaged"); f["dk"]._HASH_CACHE.clear(); f["go"](9000); return a == ({"s.dat": "one"}, {}, []) and b == {"s.dat": "two, from the PC"} and f["here"]() == {"s.dat": "one"} and len(f["told"]) == 1 and "Eve" in f["x"].refused, (a, b, f["here"](), f["told"], f["x"].refused)
check("16 the Wi-Fi goes away in the middle; a damaged copy", t16)
def t17():
    e = two("seventeen"); dk = e["dk"]; dk.note_conflict("Deck", "Eve", dk.RESTORED_HERE); save(w / "seventeendk" / "Eve" / "s.dat", "zero, restored", 80000); e["go"](200); why = dk.load_conflicts("Deck")["Eve"]["why"]; dk.note_conflict("Deck", "Eve", "both changed (PC and this device)")
    return e["here"]() == {"s.dat": "zero, restored"} and why == dk.RESTORED_HERE and dk.never_by_date("Deck", "Eve"), (e["here"](), why, dk.load_conflicts("Deck"))
check("17 a save that you restored", t17)
def t18():
    e = two("eighteen"); e["x"].next_fetch = 1e12; e["go"](20); e["names"].add("eve"); e["lines"].append(UNKNOWN); e["go"](60); told = list(e["told"]); e["names"].clear(); e["lines"].pop(); e["go"](120); a = e["here"]()
    f = two("eighteenb", DeckWatchFetch=False); f["names"].add("eve"); f["go"](60); g = two("eighteenc"); g["dk"].note_conflict("Deck", "Eve", "both changed"); g["x"].waiting = {"Eve"}; g["x"].next_fetch = 1e12; g["names"].add("eve"); g["go"](60)
    return len(told) == 1 and "two minutes" in told[0] and a == {"s.dat": "two, from the PC"} and len(f["told"]) == 1 and "use Sync all" in f["told"][0] and not g["told"], (told, a, f["told"], g["told"])
check("18 the advice is true", t18)
def t19():
    i = "0100C1F0051B6000"; name = "Switch - " + i; base = w / "nineteen"; [save(base / q / i / "s.bin", "old", 9000) for q in ("eden", "citron")]
    d, sm, pcwatch = device("nineteen", [{"Name": f"zEmu_Switch - {n}", "Platform": "Emulators", "Process": n.lower(), **{"SwitchSource" + q: fwd(base / n.lower()) for q in ("", "SteamDeck", "Linux")}} for n in ("Eden", "Citron")], SwitchUnify=True)
    config = sm.expand_games(sm.load_config(), "SteamDeck"); game = next(g for g in config["Games"] if g["Name"] == name); save(base / "eden" / i / "s.bin", "fetched", 9500); f = lambda q: (base / q / i / "s.bin").read_text(); sm.GAME_OPENED["ask"] = lambda: "citron"
    try: hush(sm.keep_copies_in_step, dict(game, SourceSteamDeck=fwd(base / "eden" / i), SwitchCopies=[{"path": fwd(base / "citron" / i), "emulator": "Citron"}]), config["Settings"], "SteamDeck", "Deck", None, True)
    finally: sm.GAME_OPENED["ask"] = None
    a = f("citron"); game = next(g for g in sm.expand_games(sm.load_config(), "SteamDeck")["Games"] if g["Name"] == name); first = Path(sm.newest_switch_copy(game, "SteamDeck")["SourceSteamDeck"]).parent.name; to_nas(sm, name); return a == "old" and first == "eden" and f("citron") == "fetched" and "fetched" in str(current_nas("nineteen", name)), (a, first, f("citron"), current_nas("nineteen", name))
def current_nas(tag, name): return [p.read_text() for p in (next((w / tag / "nas").rglob(name)) / "Current").rglob("*") if p.is_file()]
check("19 an emulator started after the last question", t19)
def t20():
    e = two("twenty"); real, bring = e["x"].commands, e["dk"].bring_here
    def broken(): raise OSError("/proc cannot be read")
    def then(*a): e["x"].commands = broken; return bring(*a)
    e["dk"].bring_here = then; e["go"](62); a = e["here"](); left = [p.name for p in (w / "twentydk").rglob("*.gsm-part")]; e["x"].commands, e["dk"].bring_here = real, bring; e["go"](200); return a == {"s.dat": "one"} and not left and e["here"]() == {"s.dat": "two, from the PC"}, (a, left, e["here"](), e["x"].last)
check("20 the programs cannot be read", t20)
def t21():
    said = []
    for many in (3, 1):
        e = two(f"twentyone{many}", [{"Name": n, "Process": n} for n in "abcdef"]); e["watch"].SLOW = 0.2; real, count = e["dk"].read_meta, []
        def slow(p, *a):
            if threading.current_thread() is threading.main_thread() and "nas" in str(p) and sys._getframe(1).f_code.co_name == "newer_copy":
                count.append(1)
                if len(count) <= many: time.sleep(0.3)
            return real(p, *a)
        e["dk"].read_meta = slow; e["go"](70); said.append((len(count), sum(e["here"](n) == {"s.dat": "two, from the PC"} for n in "abcdef")))
    return said[0][0] == 2 and said[0][1] < 6 and said[1] == (6, 6), said
check("21 a NAS that hangs at each file", t21)
def t22():
    d, sm, pcwatch = device("twentytwo", []); a, b = ("Dolphin GC USA - 01-GZLE-gczelda", "Dolphin GC USA - 01-GZLE-gczelda2"); config = {"Settings": sm.load_config()["Settings"], "Games": [{"Name": n, **place("twentytwo", n)} for n in (a, b)]}; dev = sm.get_device_name(config["Settings"], P)
    for n in (a, b): save(w / "twentytwo" / n / "s", n, 900); sm.note_conflict(dev, n, "both changed")
    out = hush(lambda: sm.big_menu(config, P, keys=["pick:NEEDS YOU", "back", "back"]))[1]; rows = {l.strip(" >|") for l in out.splitlines() if "CHOOSE:" in l}; return len(rows) == 2 and all("Wind Waker" in r for r in rows), rows
check("22 two saves with one name", t22)
def t23():
    e = two("twentythree", [{"Name": "Eve", "Process": "another name"}]); e["go"](700); e["did"].clear(); e["lines"].append(UNKNOWN); e["go"](120); f = w / "twentythreedk" / "Eve" / "s.dat"
    for _ in range(12): f.write_text(f"played {_}"); os.utime(f, (e["now"][0],) * 2); e["go"](60)
    a = list(e["did"]); e["lines"].pop(); begun = e["now"][0]; took = None
    while took is None and e["now"][0] - begun < 1200:
        e["go"](20); took = e["now"][0] - begun if any(d[0] == "backup" for d in e["did"]) else None
    return not a and took is not None and took <= 120 and [d for d in e["did"] if d[0] == "backup"] == [("backup", "--only-the-save", "Eve")], (a, took, e["did"])
check("23 an unknown game is backed up soon after it has ended", t23)
print("\n".join(res))
