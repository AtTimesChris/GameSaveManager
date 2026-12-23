"""16.0 checks: what is saved on one device is on the other about a minute later (the bell). What and why (made-up games, programs and NAS in temporary folders; nothing real is touched):
The user's evening of 2026-12-23: the Deck looked at the NAS at 18:30, the PC sent a save at 18:35, and the next look was at 19:00. Now every upload writes a small file on the NAS
(settings/<device>/last-upload.json), the watcher of each other device reads that file every minute while nothing is open, and another text there starts the ordinary fetch at once.
1     The user's case: five minutes after a look the PC sends a save; the Deck has it within two minutes. Without a new save the clock of the half hour stays as it was.
2     Each way to the NAS rings, after the upload is complete (no marker, the record is there): a backup straight to the NAS, the upload after a game, Sync for a new and for a changed game, a backup that was
      cut off after its last file and is finished later. Also for a game in a group folder that is two deep, and with the old place of the settings folder. No bell: nothing changed, a local backup, a NAS
      without the program's folder.
3     The PC sends while a game is open on the Deck: during the game nothing is asked and nothing changed; within two minutes after it has ended the save is there. Also for a game that nobody knows.
4     The bell rang and the NAS went away before the fetch: the save is there within two minutes after it is back, and after an hour away within seven. It went away in the middle of the look, so that
      every record read as "nothing there": the same.
5     Just awake without Wi-Fi, the NAS answers after 15 seconds: the save is there within 30.
6     A backup that went only to the local folder is sent within two minutes, also with the Deck's timer switched on, once; the same after launch, and for work that launch handed over.
7     An hour without uploads: the whole look runs two or three times, and in between only the bells are read.
8     Its own bell never rings here. The first reading after a start does not ring. Both devices changed the save: it waits for your choice.
9     The NAS hangs while the bells are read: the look goes on at once, there is one such thread, and the question at the start of a game is still asked.
10    A bell that cannot be written changes nothing: the upload is "pushed", the base is set, no temporary file stays.
11    The other device has an older version, which writes no bell: fetched by the half hour, as before.
12    A Sync all of many games on the other device rings many times: a whole look every two minutes at most, and everything is here at the end.
13    A NAS that answers very slowly stops the look; the rest is fetched some minutes later, not after half an hour.
14    A game that is started just after its save was replaced: you are told. Not when another game was started.
15    Three devices: a bell of either of the two others counts, and a device that is new on the NAS is heard after the next look.
16    The PC hears the Deck's bell as well.
17    Not in Holiday mode, not on the Deck's desktop, not with DeckWatchFetch off: nothing is asked.
18    The Wi-Fi was not there at the first question after a start, and the first look came before the next one: a save that is sent after that look is heard as well (found by the random days, "bells")."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from deck_lab import *
import threading
GAMING = [(5, ["/usr/bin/gamescope-wl", "--steam"])]; UNKNOWN = (77, ["/x/reaper", "SteamLaunch", "AppId=9", "--", "/g/Unknown"])
tick = [0]; NEW = {"s.dat": "from the PC"}; ONE = {"s.dat": "one"}
def two(tag, names=("Eve",), watch="dk", **more):
    """The PC and the Deck with the same saves, all in step; the watcher of one of them with a clock, a list of programs and of command lines of its own."""
    games = [{"Name": n, "Process": n.lower()} for n in names]; both, opened, lines, down, did, told = {}, set(), list(GAMING), [], [], []; nas = w / (tag + "pc") / "nas"
    for dev, plat in (("pc", "Windows"), ("dk", "SteamDeck")):
        d, sm, pcwatch = device(tag + dev, [dict(g, **place(tag + dev, g["Name"])) for g in games], plat, **more); c = json.loads((d / "Games.json").read_text()); c["Settings"]["BackupRoots"] = {q: fwd(nas) for q in ("Windows", "SteamDeck", P)}
        (d / "Games.json").write_text(json.dumps(c)); sm.push_logs = lambda *a: 0; both[dev] = sm
        def stamp(author=None): tick[0] += 1; return time.strftime("%Y-%m-%d__%H-%M-%S", time.localtime(time.time() - 9000 + tick[0])) + "__" + (author or "x")
        sm.make_stamp = stamp
    for q in ("PC", "Deck"): (nas / "_GameSaveManager" / "settings" / q).mkdir(parents=True, exist_ok=True)      # as after the first command of each (version.json)
    age = [90000]
    def play(dev, text, n=names[0]): age[0] -= 100; save(w / (tag + dev) / n / "s.dat", text, age[0])
    def send(dev, text=None, n=names[0]):
        if text: play(dev, text, n)
        return to_nas(both[dev], n, "Windows" if dev == "pc" else "SteamDeck")
    for n in names: play("pc", "one", n); shutil.copytree(w / (tag + "pc") / n, w / (tag + "dk") / n); send("pc", None, n); send("dk", None, n)
    me = both[watch]; real = me.reachable; me.reachable = lambda p, *a: not (down and str(nas) in str(p)) and real(p, *a); now = [time.time()]; plat = "SteamDeck" if watch == "dk" else "Windows"
    x = pcwatch.Watcher(me, plat, running=lambda: (set(opened), {1}), clock=lambda: now[0], command=lambda *a: did.append(a) or 0, notice=lambda a, b: told.append(b), helper=lambda *a: False, files=lambda: [], commands=lambda: list(lines)); x.check_some = lambda *a: None
    looks = []; whole = x.fetch; x.fetch = lambda: looks.append(now[0]) or whole()
    def go(seconds, step=5, until=None):
        begun = now[0]
        while now[0] - begun < seconds and not (until and until()):
            now[0] += step; hush(x.look)
            for t in (getattr(x, "asking", None), getattr(x, "listening", None)): t.join() if t else None
        return now[0] - begun
    here = lambda n=names[0], dev=watch: {p.name: p.read_text() for p in (w / (tag + dev) / n).rglob("*") if p.is_file()}
    bell = lambda dev="PC": (nas / "_GameSaveManager" / "settings" / dev / "last-upload.json")
    e = argparse.Namespace(x=x, pc=both["pc"], dk=both["dk"], me=me, now=now, did=did, told=told, opened=opened, lines=lines, down=down, go=go, here=here, bell=bell, play=play, send=send, nas=nas, looks=looks, tag=tag, watch=pcwatch)
    e.took = lambda limit, n=names[0], text="from the PC", step=5: go(limit, step, lambda: here(n) == {"s.dat": text}) if here(n) != {"s.dat": text} else 0
    return e
def t1():
    e = two("one"); e.go(130); e.looks.clear(); e.x.next_fetch = e.now[0] + 1800; e.go(300); quiet_time = list(e.looks); e.send("pc", "from the PC"); took = e.took(1500); return not quiet_time and e.here() == NEW and took <= 120, (quiet_time, took, e.here())
check("1 the user's case: sent five minutes after a look", t1)
def t2():
    out = {}
    def rung(tag, how, sub="", old=False, hope=True):
        d, sm, pcwatch = device("two" + tag, [{"Name": n, **place("two" + tag, n)} for n in ("Eve", "Emu - Eve")], "Windows"); nas, local = w / ("two" + tag) / "nas", w / ("two" + tag) / "local"; n = "Emu - Eve" if sub else "Eve"
        if sub: (nas / "_GameSaveManager" / "layout.json").write_text(json.dumps({"groups": [["Emu - ", sub]]}))
        if old: shutil.rmtree(nas / "_GameSaveManager"); (nas / "_GameSaveManager settings").mkdir()
        if old is None: shutil.rmtree(nas / "_GameSaveManager")
        f = (nas / "_GameSaveManager settings" if old else nas / "_GameSaveManager" / "settings") / "PC" / "last-upload.json"; seen = []; real = getattr(sm, "tell_others", None); g = sm.game_dir(nas, n)
        def spy(*a): seen.append(((g / sm.PUSH_MARKER).exists(), sm.read_meta(g).get("digest") == a[3] == sm.get_base("PC", n) != None)); return real(*a)
        if real: sm.tell_others = spy
        config = lambda: sm.expand_games(sm.load_config(), "Windows"); G = lambda: next(q for q in config()["Games"] if q["Name"] == n); live = w / ("two" + tag) / n / "s.dat"; before = [None]; read = lambda: f.read_text() if f.is_file() else None
        def play(text, ago): save(live, text, ago)
        near = lambda: hush(sm.backup_game, G(), config()["Settings"], "Windows", local, "PC", False, True)[0]; far = lambda: to_nas(sm, n, "Windows"); push = lambda: hush(sm.push_to_nas, n, sm.game_dir(local, n), g, "PC")[0]; folder = lambda: hush(sm.sync_game_folder, sm.game_dir(local, n), nas, "PC")[0][0]
        seen.clear(); r = how(argparse.Namespace(sm=sm, play=play, near=near, far=far, push=push, folder=folder, g=g, seen=seen, mark=lambda: before.__setitem__(0, read()))); text = read(); data = json.loads(text) if text else {}
        out[tag] = ((text != before[0]) == hope and (not hope or data.get("device") == "PC" and data.get("game") == n and data.get("digest") == sm.read_meta(g).get("digest") and data.get("when") and seen == [(False, True)]), r, seen, data)
    def straight(x): x.play("a", 900); return x.far()
    def again(x): x.play("a", 900); x.far(); x.mark(); x.seen.clear(); x.play("b", 800); return x.far()
    def pushed(x): x.play("a", 900); x.near(); return x.push()
    def pushed2(x): x.play("a", 900); x.near(); x.push(); x.mark(); x.seen.clear(); x.play("b", 800); x.near(); return x.push()
    def synced(x): x.play("a", 900); x.near(); return x.folder()
    def synced2(x): x.play("a", 900); x.near(); x.folder(); x.mark(); x.seen.clear(); x.play("b", 800); time.sleep(1.1); x.near(); return x.folder()
    def finished(x):
        x.play("a", 900); x.far(); x.mark(); x.seen.clear(); x.play("b", 800); real = x.sm.write_json_atomic
        def cut(p, *a, **k):
            if Path(p).name == "meta.json" and "nas" in Path(p).parts: raise KeyboardInterrupt
            return real(p, *a, **k)
        x.sm.write_json_atomic = cut
        try: x.far()
        except KeyboardInterrupt: pass
        x.sm.write_json_atomic = real; half = (x.g / x.sm.PUSH_MARKER).exists(), list(x.seen); return half, x.far()
    def nothing(x): x.play("a", 900); x.far(); x.near(); x.mark(); return x.far(), x.push(), x.folder()
    def local(x): x.play("a", 900); return x.near()
    for tag, how in (("straight", straight), ("again", again), ("pushed", pushed), ("pushed2", pushed2), ("synced", synced), ("synced2", synced2), ("finished", finished)): rung(tag, how)
    for tag, how in (("deepstraight", again), ("deeppushed", pushed2), ("deepsynced", synced)): rung(tag, how, "Emu/Switch")
    rung("oneup", pushed, "Emu"); rung("oldplace", pushed, old=True); rung("nothing", nothing, hope=False); rung("local", local, hope=False); rung("noplace", pushed, old=None, hope=False)
    return all(v[0] for v in out.values()) and not (w / "twonoplace" / "nas" / "_GameSaveManager").exists() and not list(w.glob("two*/nas/Emu/**/last-upload.json")), {k: v for k, v in out.items() if not v[0]}
check("2 every way to the NAS rings, when the upload is complete", t2)
def t3():
    e = two("three"); e.go(130); out = []
    for number, (on, off) in enumerate(((lambda: e.opened.add("eve"), e.opened.clear), (lambda: e.lines.append(UNKNOWN), e.lines.pop))):
        e.go(200); on(); e.go(20); text = f"from the PC {number}"; old = e.here(); e.send("pc", text); asked = []; import otherdevices; real = otherdevices.bells; otherdevices.bells = lambda *a: asked.append(1) or real(*a); e.go(1200); otherdevices.bells = real; during = e.here(); off(); took = e.took(400, text=text); out.append((during == old, len(asked), took))
    return all(a and not b and t <= 120 for a, b, t in out), out
check("3 sent while a game is open", t3)
def t4():
    out = []
    for away, limit in ((240, 120), (3600, 420)):
        e = two(f"four{away}"); e.go(130); e.x.next_fetch = e.now[0] + 1e5; e.send("pc", "from the PC"); real = e.x.fetch
        def gone(): e.down.append(1); e.x.fetch = real; return real()
        e.x.fetch = gone; e.go(130); rang = bool(e.down); e.go(away); a = e.here(); e.down.clear(); out.append((rang, a == ONE, e.took(2000), limit))
    e = two("fourmiddle"); e.go(130); e.x.next_fetch = e.now[0] + 1e5; e.send("pc", "from the PC"); real, newer = e.dk.read_meta, e.x.newer_copy
    def middle(*a): e.down.append(1); e.x.newer_copy = newer; return newer(*a)
    e.dk.read_meta = lambda p, *a: {} if e.down and str(e.nas) in str(p) else real(p, *a); e.x.newer_copy = middle; e.go(130); rang = bool(e.down); e.go(240); a = e.here(); e.down.clear(); out.append((rang, a == ONE, e.took(2000), 120))
    return all(a and b and t <= limit for a, b, t, limit in out), out
check("4 the NAS goes away before the fetch", t4)
def t5():
    e = two("five"); e.go(130); e.send("pc", "from the PC"); e.down.append(1); e.now[0] += 8 * 3600; e.go(15); a = e.here(); e.down.clear(); took = e.took(600); return a == ONE and took <= 15, (a, took)
check("5 just awake, the Wi-Fi comes after 15 seconds", t5)
def t6():
    out = {}
    for tag, how in (("closed", 0), ("launch", 1), ("handed", 2), ("unseen", 3)):
        e = two("six" + tag); dk = e.dk; e.x.timer_sends = lambda: True; e.go(130); e.go(200); did = e.did; late = [None]; first = [None]; rec = e.nas / "Eve" / "meta.json"; m = json.loads(rec.read_text()); m["last_backup"] = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(time.time() - 60)); rec.write_text(json.dumps(m))      # the last backup was a minute ago
        def command(*a, e=e, dk=dk, late=late):
            e.did.append(a)
            if a[0] in ("backup", "launchwatch"): first[0] = first[0] or e.now[0]
            if a[0] == "backup": backed_up(dk, "Eve")
            if a[0] == "launchwatch": backed_up(dk, "Eve"); e.x.launch_file("Eve").with_suffix(".taken").unlink(); e.x.launch_file("Eve").unlink()
            if a[0] == "sync": late[0] = late[0] or e.now[0]; hush(dk.cmd_sync, argparse.Namespace(), dk.expand_games(dk.load_config(), "SteamDeck"), "SteamDeck"); quiet(dk)
            return 0
        e.x.command = command; f = w / f"six{tag}dk" / "Eve" / "s.dat"; lock = e.x.launch_file("Eve"); lock.parent.mkdir(exist_ok=True)
        if how == 1: lock.write_text("1")
        if how == 3: e.lines.append(UNKNOWN)
        else: e.opened.add("eve")
        e.go(30); f.write_text("from the Deck"); os.utime(f, (e.now[0],) * 2)
        if how == 1: backed_up(dk, "Eve"); lock.unlink()
        if how == 2: lock.write_text("99"); lock.with_suffix(".note").write_text(json.dumps({"lock": lock.name, "pid": 99, "game": "Eve", "device": "Deck", "force_nas": False, "started": "x", "closed": "x", "at": e.now[0], "version": "x", "left": []}))
        e.opened.clear(); e.lines[:] = GAMING; begun = e.now[0]; e.go(1500); begun = first[0] or begun; there = [p.read_text() for p in e.nas.glob("Eve/Current/*")]
        out[tag] = (late[0] is not None and late[0] - begun <= 120, there == ["from the Deck"], sum(a[0] == "sync" for a in did) == 1, late[0] and late[0] - begun, there, did[-4:])
    return all(all(v[:3]) for v in out.values()), out
check("6 a backup that stayed here is sent soon, once", t6)
def t7():
    e = two("seven"); e.go(130); e.looks.clear(); import otherdevices; read, count, real = [], [], e.dk.read_meta
    b = otherdevices.bells; otherdevices.bells = lambda *a: read.append(e.now[0]) or b(*a)
    def meta(p, *a):
        if str(e.nas) in str(p): count.append(e.now[0])
        return real(p, *a)
    e.dk.read_meta = meta; e.go(3600); otherdevices.bells = b; return 2 <= len(e.looks) <= 3 and 50 <= len(read) <= 61 and set(count) <= set(e.looks), (len(e.looks), len(read), len(count))
check("7 an hour without uploads", t7)
def t8():
    e = two("eight"); e.go(130); e.go(120); e.looks.clear(); e.send("dk", "from the Deck"); mine = e.bell("Deck").is_file(); e.go(300); own = list(e.looks)
    f = two("eightb"); f.send("pc", "from the PC"); f.x.next_fetch = f.now[0] + 1000; f.go(300); first = list(f.looks); g = two("eightc"); g.go(200); g.play("dk", "from the Deck"); g.send("pc", "from the PC"); g.go(200)
    return mine and not own and not first and f.here() == ONE and g.here() == {"s.dat": "from the Deck"} and list(g.dk.waiting_conflicts("Deck")) == ["Eve"], (mine, own, first, f.here(), g.here(), g.dk.waiting_conflicts("Deck"))
check("8 its own bell, the first reading, both changed", t8)
def t9():
    e = two("nine"); e.go(130); import otherdevices; gate, inside, real = threading.Event(), [], otherdevices.bells
    def hangs(*a): inside.append(1); gate.wait(20); return real(*a)
    otherdevices.bells = hangs; longest = 0
    try:
        for _ in range(60): e.now[0] += 5; t = time.monotonic(); hush(e.x.look); longest = max(longest, time.monotonic() - t)
        many = len(inside); e.send("pc", "from the PC"); e.x.next_fetch = 1e12; e.opened.add("eve"); e.now[0] += 5; hush(e.x.look); e.x.asking.join(10); told = list(e.told)
    finally: gate.set(); otherdevices.bells = real
    return many == 1 and longest < 3 and len(told) == 1 and "newer save" in told[0], (many, longest, told)
check("9 a NAS that hangs at the bells", t9)
def t10():
    out = []
    for tag, how in (("a", "refused"), ("b", "file")):
        e = two("ten" + tag); e.play("pc", "from the PC"); pc = e.pc; import otherdevices; backed_up(pc, "Eve", "Windows"); real = otherdevices.ring if hasattr(otherdevices, "ring") else None
        if how == "refused":
            def broken(*a): raise RuntimeError("no")
            otherdevices.ring = broken
        else: shutil.rmtree(e.nas / "_GameSaveManager" / "settings"); (e.nas / "_GameSaveManager" / "settings").write_text("a file")
        config = pc.load_config(); r = hush(pc.push_to_nas, "Eve", pc.game_dir(pc.get_roots(config["Settings"], "Windows")[1], "Eve"), pc.game_dir(e.nas, "Eve"), "PC")[0]
        if real: otherdevices.ring = real
        out.append((r, pc.get_base("PC", "Eve") == pc.read_meta(e.nas / "Eve")["digest"], (e.nas / "Eve" / "Current" / "s.dat").read_text(), [p.name for p in e.nas.rglob("*.tmp")], bool(real)))
    return all(o == ("pushed", True, "from the PC", [], True) for o in out), out
check("10 a bell that cannot be written", t10)
def t11():
    e = two("eleven"); e.go(130); e.pc.tell_others = lambda *a: None; shutil.rmtree(e.nas / "_GameSaveManager" / "settings" / "PC", ignore_errors=True); e.send("pc", "from the PC"); took = e.took(2400); return 300 < took <= 1900, took
check("11 an older version on the other device", t11)
def t12():
    names = [f"G{n}" for n in range(12)]; e = two("twelve", names); e.go(130); e.go(130); e.looks.clear(); begun = e.now[0]
    for n in names: e.send("pc", "from the PC", n); e.go(30)
    during = len(e.looks); e.go(180); return 2 <= during <= 4 and all(e.here(n) == NEW for n in names), (during, [t - begun for t in e.looks], [n for n in names if e.here(n) != NEW])
check("12 many uploads one after the other", t12)
def t13():
    names = list("abcdef"); e = two("thirteen", names); e.go(130); [e.send("pc", "from the PC", n) for n in names]; e.watch.SLOW = 0.2; real, count = e.dk.read_meta, []
    def slow(p, *a):
        if sys._getframe(1).f_code.co_name == "newer_copy" and threading.current_thread() is threading.main_thread():
            count.append(1)
            if len(count) <= 3: time.sleep(0.3)
        return real(p, *a)
    e.dk.read_meta = slow; e.go(120); some = sum(e.here(n) == NEW for n in names); took = e.go(1500, 5, lambda: all(e.here(n) == NEW for n in names)); return some < 6 and took <= 700, (some, took)
check("13 a slow NAS", t13)
def t14():
    out = []
    for tag, program, hope in (("a", "eve", 1), ("b", None, 1), ("c", "other", 0)):
        e = two("fourteen" + tag, ("Eve", "Other")); e.go(130); real = e.dk.pull_now
        def pull(*a, e=e, program=program):
            text = real(*a)
            if text.startswith("Fetched"): e.opened.add(program) if program else e.lines.append(UNKNOWN)
            return text
        e.dk.pull_now = pull; e.send("pc", "from the PC"); e.go(100); out.append((e.here() == NEW, len(e.told) == hope and all("Eve" in t for t in e.told), e.told))
    return all(a and b for a, b, _ in out), out
check("14 a game that starts right after its save was replaced", t14)
def t15():
    e = two("fifteen"); e.go(130); f = e.bell("Laptop"); f.parent.mkdir(parents=True); e.go(1900); e.looks.clear(); e.x.next_fetch = e.now[0] + 1e5; f.write_text('{"when": 1}'); e.go(130); a = len(e.looks); f.write_text('{"when": 2}'); e.x.next_fetch = e.now[0] + 1e5; e.go(200); b = len(e.looks); e.send("pc", "from the PC"); took = e.took(400)
    return a == 1 and b == 2 and took <= 120, (a, b, took)
check("15 more than one other device", t15)
def t16():
    e = two("sixteen", watch="pc"); e.go(130); e.x.next_fetch = e.now[0] + 1800; e.go(130); e.send("dk", "from the Deck"); took = e.took(1500, text="from the Deck"); return took <= 120, (took, e.here())
check("16 the PC hears the Deck", t16)
def t17():
    out = []; import otherdevices
    for tag, more, lines in (("h", {"HolidayMode": True}, GAMING), ("d", {}, [(5, ["/usr/bin/plasmashell"])]), ("o", {"DeckWatchFetch": False}, GAMING)):
        e = two("seventeen" + tag); asked = []; c = json.loads((e.dk.SCRIPT_DIR / "Games.json").read_text()); c["Settings"].update(more); (e.dk.SCRIPT_DIR / "Games.json").write_text(json.dumps(c)); e.lines[:] = lines; real = getattr(otherdevices, "bells", None); otherdevices.bells = lambda *a: asked.append(1) or {}
        e.go(10); e.send("pc", "from the PC"); e.go(600); otherdevices.bells = real; out.append((len(asked), e.here() == ONE))
    return out == [(0, True)] * 3 and real is not None, out
check("17 when nothing may be fetched, nothing is asked", t17)
def t18():
    e = two("eighteen"); e.x.next_fetch = e.now[0] + 120; e.down.append(1); e.go(10); e.down.clear(); e.go(130); looked = len(e.looks); e.send("pc", "from the PC"); took = e.took(1700); return looked == 1 and took <= 120, (looked, took)
check("18 a start without Wi-Fi", t18)
print("\n".join(res))
