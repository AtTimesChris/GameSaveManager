"""16.0 checks: play time of all devices together, also of games that were opened without the launch option (playtime.py).
What and why (made-up games, devices and a NAS in temporary folders, clocks that the test moves; nothing real is touched): only 'launch' counted, so a game opened in another way had no play
time; a Deck that slept with a game open counted the whole night; the other device's hours came from its daily settings copy, days old, and were gone when the NAS was off.
1     launch and the watcher tell the same game, in both orders: 2 h 01 min once, one session. A launcher that hands over: once. Two real sessions, also seconds apart: two.
2     300 days of random times, told by two in any order and in pieces: always exactly as long as a list of the seconds says, and no order changes it.
3     A list of 15.9.36 is taken along: total, number and sessions stay as they are, a session that is in it already is not counted again; and 15.9.36 can read the new list (pairs).
4     Sleep does not count: 1 hour played and 8 hours asleep is 1 hour, for launch, for its helper on the Deck and for the watcher.
5     Somebody sets the clock during the game, an hour back or a day on: as long as it really was. A clock that is wrong and nobody knows by how much: nothing is counted, nothing breaks.
6     The watcher counts a game opened without launch; closed and opened again while its backup waits: the time between does not count. Under a minute: nothing.
7     An emulator: the one game whose save changed; two or none: nothing is guessed. One that was open for hours before 'launch' started a game in it: only from there on.
8     launch and the watcher see the same game: once, under the game's name. 'launchgroup': the watcher counts the one game.
9     A session that is cut off (power, the watcher was stopped) counts up to its last minute at the next start, once; also when launch had told it already.
10    An error in the counting: the backup is made, and the log says it once.
11    Two programs write at the same moment (real processes, 20 sessions each): all 40 are there.
12    The list reaches the NAS at the end of an ordinary command and when nothing changed it is not written again; three devices see each other at once; each wrote only its own folder.
13    The NAS is off, holiday mode, or it goes away while it is read, or one list cannot be read: the numbers of the last time, with their date.
14    A device with an older version has only its daily copy: it counts. A daily copy and a list together: the one that was played later, never the sum.
15    A new disk, State gone, a damaged list: what the NAS has of this device comes back before the shorter list goes over it. The damaged file is kept. A file that cannot be read now is not replaced.
16    The screens: 'playtime' and --days as before; a linked game (StepGroups) one total and a line for each name, also on a device that has no such link; the details of a game; "Played here 2 times".
17    The notes of the counting are not in the daily settings copy, and the program file is in PROGRAM_FILES."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from deck_lab import *
import random
from datetime import datetime, timedelta
os.environ["SAVEMANAGER_WATCH"] = "0"; os.environ["GSM_NEW_GAMES"] = "0"
for k in ("SteamTenfoot", "SteamGamepadUI", "SteamGameId", "SteamAppId", "SteamOverlayGameId"): os.environ.pop(k, None)
NS, T0, H = argparse.Namespace, datetime(2026, 12, 1, 10, 0, 0), 3600
at = lambda minutes, seconds=0: T0 + timedelta(minutes=minutes, seconds=seconds)
def rig(tag, games=("Alpha",), plat="Windows", **more):
    d, sm, pcwatch = device(tag, [g if isinstance(g, dict) else {"Name": g, "Process": "gsm" + g, **place(tag, "live/" + g)} for g in games], plat, **more)
    sm.notify = lambda *a: None; me = "PC" if plat == "Windows" else "Deck"; (d / "State").mkdir(exist_ok=True)
    return NS(d=d, sm=sm, pcwatch=pcwatch, me=me, plat=plat, nas=w / tag / "nas", conf=lambda: sm.expand_games(sm.load_config(), plat), entry=lambda n="Alpha", who=me: sm.load_playtime(who).get(n, {}))
short = lambda e: (e.get("seconds"), e.get("count"), [s for _, s in e.get("sessions", [])])

one = rig("one"); sm = one.sm; tell = lambda n, a, b, awake=None: sm.record_session("PC", n, a, b, *([awake] if awake is not None else []))
def t1():
    tell("A", at(0), at(120)); tell("A", at(1), at(121)); tell("B", at(1), at(121)); tell("B", at(0), at(120)); tell("C", at(0), at(2)); tell("C", at(0), at(180)); tell("D", at(0), at(60)); tell("D", at(60, -4), at(90)); tell("E", at(0), at(60)); tell("E", at(300), at(330))
    again = tell("A", at(0), at(120)); got = {n: short(one.entry(n)) for n in "ABCDE"}
    return got["A"] == got["B"] == (7260, 1, [7260]) and got["C"] == (3 * H, 1, [3 * H]) and got["D"] == (5400, 2, [3600, 1800]) and got["E"] == (5400, 2, [3600, 1800]) and again is False and one.entry("A")["last"] == "2026-12-01T12:01:00", got
check("1 the same game told by two: once; a launcher that hands over: once; two real sessions: two", t1)
def t2():
    import playtime; r, bad = random.Random(7), []
    for world in range(300):
        real, t = [], 0
        for _ in range(r.randint(1, 5)): t += r.randint(60, 9000); a = t; t += r.randint(120, 9000); real.append((a, t))
        told = [p for p in real for _ in range(2)] + [(a, r.randint(a + 60, b)) for a, b in real] + [(r.randint(a, b - 60), b) for a, b in real]; ends = []
        for _ in range(3):
            r.shuffle(told); e = {}
            for a, b in told: playtime.add(e, T0 + timedelta(seconds=a), T0 + timedelta(seconds=b), b - a)
            ends.append((e["seconds"], sum(s for _, s in e["sessions"])))
        want = sum(b - a for a, b in real)
        if any(x != (want, want) for x in ends): bad.append((world, want, ends))
    return not bad, bad[:3]
check("2 random times, told twice and in pieces, in any order", t2)
def t3():
    old = {"seconds": 40 * H, "count": 55, "last": "2026-12-01T12:00:00", "short": 2, "last_short": "x", "sessions": [["2026-11-%02dT20:00:00" % n, 1800] for n in range(1, 30)] + [["2026-12-01T10:00:00", 7200]]}
    sm.write_json_atomic(sm.playtime_file("PC"), {"Old": old, "Other": old}); tell("Old", at(0, 3), at(120, 2)); a = one.entry("Old"); tell("Old", at(600), at(660)); b = one.entry("Old")
    return a["seconds"] - old["seconds"] <= 2 and a["count"] == 55 and a["sessions"][:29] == old["sessions"][:29] and b["seconds"] == a["seconds"] + H and b["count"] == 56 and len(b["sessions"]) == 30 and b["sessions"][:28] == old["sessions"][1:29] and b["short"] == 2 and one.entry("Other") == old and all(len(s) == 2 for s in b["sessions"]), (short(a), short(b))
check("3 the list of 15.9.36 is taken along, and it can read the new one", t3)

def launched(x, name, before, after):
    """A launch of 0 seconds; the device's own clocks say what they say: (awake, with the sleep)."""
    import playtime; said = [before, after]; real = playtime.clocks; playtime.clocks = lambda: said.pop(0) if len(said) > 1 else said[0]
    try: return hush(x.sm.cmd_launch, NS(game=name, command=["--", sys.executable, "-c", "pass"], force_nas=False), x.conf(), x.plat)[0]
    finally: playtime.clocks = real
def t4a():
    x = rig("sleepy", [{"Name": "Alpha", **place("sleepy", "live")}], P if P == "Windows" else "SteamDeck"); launched(x, "Alpha", (100, 100), (100 + H, 100 + 9 * H)); e = x.entry(); began = datetime.fromisoformat(e["spans"][0][0])
    return short(e) == (H, 1, [H]) and abs((datetime.now() - began).total_seconds() - 9 * H) < 60, e
check("4a sleep does not count: launch", t4a)
def t4b():
    x = rig("exit", plat="SteamDeck"); info = {"pid": 4242, "game": "Alpha", "device": "Deck", "group": None, "started": at(0).isoformat(), "ended": at(540).isoformat(), "clocks": [50, 50], "clocks_ended": [50 + H, 50 + 9 * H]}
    hush(x.sm.cmd_launchwatch, NS(pid=4242, info=dict(info)), x.conf(), x.plat); a = short(x.entry()); hush(x.sm.cmd_launchwatch, NS(pid=4242, info={k: v for k, v in dict(info, started=at(1000).isoformat(), ended=at(1060).isoformat()).items() if "clocks" not in k}), x.conf(), x.plat)
    return a == (H, 1, [H]) and short(x.entry()) == (2 * H, 2, [H, H]), (a, x.entry())
check("4b sleep does not count: launch's helper on the Deck; a note from before 16.0 has no clocks", t4b)

class Look:
    """A watcher whose clock the test moves. sleep: the device sleeps; set_clock: somebody sets the clock on the wall."""
    def __init__(self, x):
        self.x, self.names, self.pids, self.did, self.now, self.off = x, set(), set(), [], [time.time() - 5 * 86400], {"sleep": 0, "set": 0}; self.start()
    def start(self):
        self.w = self.x.pcwatch.Watcher(self.x.sm, self.x.plat, running=lambda: (set(self.names), set(self.pids)), clock=lambda: self.now[0], command=lambda *a: self.did.append(a) or 0, notice=lambda *a: None, helper=lambda *a: False, files=lambda: [])
        self.w.next_tell = self.w.next_fetch = self.w.next_games = 1e12
        if hasattr(self.w, "play"): self.w.play.clocks = lambda: (self.now[0] - self.off["set"] - self.off["sleep"], self.now[0] - self.off["set"])
        return self
    def go(self, minutes, step=20):
        for _ in range(int(minutes * 60 // step)): self.now[0] += step; self.w.look()
        return self
    def open(self, *names): self.names.update(names); return self.go(1 / 3)
    def close(self, *names): self.names.difference_update(names); return self.go(1 / 3)
    def sleep(self, hours): self.now[0] += hours * H; self.off["sleep"] += hours * H; return self
    def set_clock(self, hours): self.now[0] += hours * H; self.off["set"] += hours * H; return self
    def save(self, name): p = w / self.x.tag / "live" / name / "s.dat"; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(str(self.now[0])); os.utime(p, (self.now[0],) * 2); return self
    def lock(self, name, pid): self.x.sm.launch_lock_path(self.x.me, name).write_text(str(pid)); self.pids.add(pid); return self
    def ended(self, name, pid): self.x.sm.launch_lock_path(self.x.me, name).unlink(); self.pids.discard(pid); return self
def look(tag, *a, **k): x = rig(tag, *a, **k); x.tag = tag; return Look(x)
near = lambda got, want: got is not None and abs(got - want) <= 60
sec = lambda l, n="Alpha": l.x.entry(n).get("seconds")
def t4c():
    l = look("nap").go(1); l.open("gsmalpha").go(30).save("Alpha").sleep(8).go(30).close("gsmalpha").go(2); e = l.x.entry()
    return near(sec(l), H) and e["count"] == 1 and near((datetime.fromisoformat(e["spans"][0][1]) - datetime.fromisoformat(e["spans"][0][0])).total_seconds(), 9 * H), e
check("4c sleep does not count: the watcher, the PC slept in the middle of a game", t4c)
def t5():
    out = {}
    for hours in (-1, 24, -24): l = look(f"set{hours}").go(1); l.open("gsmalpha").go(30).set_clock(hours).go(30).save("Alpha").close("gsmalpha").go(3); out[hours] = (sec(l), l.x.entry().get("count"))
    x = rig("setl", [{"Name": "Alpha", **place("setl", "live")}], P if P == "Windows" else "SteamDeck"); launched(x, "Alpha", (9, 9), (9 + 2 * H, 9 + 2 * H)); out["launch"] = short(x.entry())
    wrong = x.sm.record_session(x.me, "Alpha", at(60), at(0)); return all(near(s, H) and c == 1 for s, c in list(out.values())[:3]) and out["launch"] == (2 * H, 1, [2 * H]) and wrong is False and short(x.entry()) == out["launch"] and not x.entry().get("short"), out
check("5 a clock that is set during the game", t5)
def t6():
    l = look("free", ("Alpha", "Bravo")).go(1); l.open("gsmalpha").go(60).save("Alpha").close("gsmalpha").go(2); a = short(l.x.entry()); l.open("gsmbravo").go(30).save("Bravo").w.settings["WaitAfterGameExitSeconds"] = 600; l.close("gsmbravo").go(5).open("gsmbravo").go(30).close("gsmbravo").go(15)
    b = l.x.entry("Bravo"); l.w.settings["WaitAfterGameExitSeconds"] = 0; l.open("gsmalpha").close("gsmalpha").go(2)
    return near(a[0], H) and a[1] == 1 and near(b.get("seconds"), H) and b["count"] == 2 and short(l.x.entry()) == a and [c[:2] for c in l.did][:1] == [("backup", "Alpha")], (a, b, l.did)
check("6 a game opened without launch", t6)
def t7():
    l = look("emu", [{"Name": n, "Process": "duckstation-qt", **place("emu", "live/" + n)} for n in ("Alpha", "Bravo")]).go(1); emu = "duckstation-qt"
    l.open(emu).go(60).save("Alpha").close(emu).go(2); a = short(l.x.entry()); l.open(emu).go(60).save("Alpha").save("Bravo").close(emu).go(2).open(emu).go(60).close(emu).go(2); b = short(l.x.entry()) == a and not l.x.entry("Bravo")
    l.open(emu).go(120).lock("Bravo", 77).go(60).save("Bravo").close(emu).ended("Bravo", 77).go(3); return near(a[0], H) and b and near(sec(l, "Bravo"), H) and short(l.x.entry()) == a, (a, b, l.x.entry("Bravo"))
check("7 an emulator: the one game that was saved, never a guess", t7)
def t8():
    l = look("both", ("Alpha", "Bravo")).go(1); l.lock("Alpha", 5); start = l.now[0]; l.open("gsmalpha").go(60).save("Alpha").close("gsmalpha")
    l.x.sm.record_session("PC", "Alpha", datetime.fromtimestamp(start), datetime.fromtimestamp(l.now[0] - 15)); l.ended("Alpha", 5).go(3); a = l.x.entry()
    group = l.x.sm.group_lock_name("Mine"); l.lock(group, 6).open("gsmbravo").go(60).save("Bravo").close("gsmbravo").ended(group, 6).go(3); return near(a["seconds"], H) and a["count"] == 1 and len(a["sessions"]) == 1 and near(sec(l, "Bravo"), H) and l.x.entry("Bravo")["count"] == 1 and set(l.x.sm.load_playtime("PC")) == {"Alpha", "Bravo"}, l.x.sm.load_playtime("PC")
check("8 launch and the watcher see the same game: once", t8)
def t9():
    l = look("cut", ("Alpha", "Bravo")).go(1); l.open("gsmalpha").go(45).save("Alpha"); l.names.clear(); l.now[0] += 5 * H; l.start().go(3); a = short(l.x.entry()); l.start().go(3); same = short(l.x.entry()) == a
    begun = l.now[0]; l.lock("Bravo", 9).open("gsmbravo").go(45).save("Bravo"); l.x.sm.record_session("PC", "Bravo", datetime.fromtimestamp(begun), datetime.fromtimestamp(l.now[0])); l.names.clear(); l.ended("Bravo", 9); l.now[0] += 5 * H; l.start().go(3); b = l.x.entry("Bravo")
    l.open("gsmalpha").go(30); l.start().go(30).save("Alpha").close("gsmalpha").go(3); c = l.x.entry(); (l.x.d / "State" / "PC-playing.now").write_text('{"open": [{"program": 5}, "x", {"pro'); l.start().go(3)
    return near(a[0], 45 * 60) and a[1] == 1 and same and near(b["seconds"], 45 * 60) and b["count"] == 1 and near(c["seconds"] - a[0], H) and l.x.entry() == c and not list((l.x.d / "State").glob("*playing.now")), (a, same, b, c)
check("9 a session that is cut off counts up to its last minute, once", t9)
def t10():
    l = look("bad").go(1); said = []; l.x.sm.plog.info = lambda text, *a: said.append(str(text) % a if a else str(text)); l.w.play.game_of = lambda *a: 1 / 0; l.w.play.length = lambda *a: 1 / 0
    l.open("gsmalpha").go(10).save("Alpha").close("gsmalpha").go(2); keep = l.x.sm.load_playtime; l.x.sm.load_playtime = lambda *a: 1 / 0; quiet_ = l.x.sm.record_session("PC", "Alpha", at(0), at(9)); l.x.sm.load_playtime = keep
    return [c[:2] for c in l.did] == [("backup", "Alpha")] and sum("play time could not" in s for s in said) in (1, 2) and quiet_ in (True, False), (l.did, said)
check("10 an error in the counting never holds up the backup", t10)
def t11():
    x = rig("race"); code = ("import sys; sys.path.insert(0, sys.argv[1]); sys.argv = sys.argv[1:]; import savemanager as s, datetime as D; n = int(sys.argv[1])\n"
                             "for i in range(20): s.record_session('PC', 'Alpha', D.datetime(2026, 1 + n, 1 + i, 10), D.datetime(2026, 1 + n, 1 + i, 11))")
    done = [subprocess.Popen([sys.executable, "-B", "-c", code, str(x.d), str(n)], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=dict(os.environ, HOME=str(w), USERPROFILE=str(w))) for n in (1, 2)]; said = [p.communicate(timeout=100)[0][-300:] for p in done]
    return x.entry().get("seconds") == 40 * H and x.entry()["count"] == 40, (short(x.entry()), said)
check("11 two programs write at the same moment", t11)

three = {}
for tag, name in (("pc3", "PC"), ("deck3", "Deck"), ("sofa3", "Sofa PC")):
    x = rig(tag, ("Alpha", "Bravo")); g = json.loads((x.d / "Games.json").read_text()); g["Settings"].update(DeviceNames={q: name for q in ("Windows", "SteamDeck", "Linux")}, BackupRoots={q: fwd(w / "nas3") for q in ("Windows", "SteamDeck", P)}); (x.d / "Games.json").write_text(json.dumps(g)); x.me = name; three[name] = x
(w / "nas3" / "_GameSaveManager").mkdir(parents=True); shared = three["PC"].sm.nas_dir(w / "nas3", three["PC"].sm.NAS_SETTINGS)
push = lambda x: hush(x.sm.push_logs, x.conf()["Settings"], x.plat, x.conf())
screen = lambda x, game=None, **k: hush(x.sm.cmd_playtime, NS(game=game, **k), x.conf(), x.plat)[1]
def t12():
    for (n, x), hours in zip(three.items(), (1, 2, 4)): x.sm.record_session(n, "Alpha", at(0), at(60 * hours)); push(x)
    f = shared / "PC" / "playtime.json"; first = f.stat().st_mtime_ns; push(three["PC"]); same = f.stat().st_mtime_ns == first; texts = [screen(x) for x in three.values()]; seen = json.loads(f.read_text())
    three["Deck"].sm.record_session("Deck", "Bravo", at(500), at(530)); push(three["Deck"])
    return same and all("Alpha:  7 h 00 min  (Deck 2 h 00 min, PC 1 h 00 min, Sofa PC 4 h 00 min)" in t for t in texts) and "Bravo:  30 min  (Deck 30 min)" in screen(three["PC"]) and seen["device"] == "PC" and "spans" not in seen["games"]["Alpha"] and list(seen["games"]) == ["Alpha"], (same, texts, seen)
check("12 three devices, each writes its own list, all see it at once", t12)
def t13():
    x = three["PC"]; before = screen(x).splitlines(); gone = w / "gone3"; (w / "nas3").rename(gone); getattr(x.sm, "REACHABLE", {}).clear(); off = screen(x); gone.rename(w / "nas3"); getattr(x.sm, "REACHABLE", {}).clear()
    import playtime; real, n = playtime.of_device, [0]
    def drops(folder): n[0] += 1; return real(folder) if n[0] == 1 else (_ for _ in ()).throw(OSError(53, "gone"))
    playtime.of_device = drops
    try: middle = screen(x)
    finally: playtime.of_device = real
    g = json.loads((x.d / "Games.json").read_text()); g["Settings"]["HolidayMode"] = True; (x.d / "Games.json").write_text(json.dumps(g)); away_ = screen(x); g["Settings"]["HolidayMode"] = False; (x.d / "Games.json").write_text(json.dumps(g))
    f = shared / "Deck" / "playtime.json"; keep = f.read_bytes(); f.write_bytes(b"{"); torn = screen(x).splitlines(); f.write_bytes(keep.replace(b'"when": "20', b'"when": "19')); older = screen(x).splitlines(); f.write_bytes(keep)
    day = f"{datetime.now().day} {datetime.now():%b}"; return torn == older == before and all([l for l in t.splitlines() if "NAS" not in l] == before and f"The NAS does not answer. Deck: as of {day}" in t for t in (off, middle, away_)) and "NAS" not in "".join(before), (before, off, middle, away_)
check("13 without the NAS: the numbers of the last time, with their date", t13)
def t14():
    entry = lambda hours, last: {"Alpha": {"seconds": hours * H, "count": 1, "last": last, "sessions": [[last, hours * H]]}}; f = lambda dev, day: shared / dev / day / "State" / f"{dev}-playtime.json"
    for dev, day, data in (("Old", "2026-12-03", entry(8, "2026-12-03T10:00:00")), ("Old", "2026-12-02", entry(5, "2026-12-02T10:00:00")), ("Sofa PC", "2099-01-01", entry(16, "2026-12-09T10:00:00")), ("Deck", "2099-01-01", entry(1, "2026-11-09T10:00:00"))): f(dev, day).parent.mkdir(parents=True); f(dev, day).write_text(json.dumps(data))
    text = screen(three["PC"]); return "Alpha:  27 h 00 min  (Deck 2 h 00 min, Old 8 h 00 min, PC 1 h 00 min, Sofa PC 16 h 00 min)" in text, text
check("14 an older version's daily copy counts; of two the later one, never the sum", t14)
def t15():
    x = three["Deck"]; s = x.sm; f = s.playtime_file("Deck"); [p.unlink() for p in (x.d / "State").glob("Deck-play*")]; s.record_session("Deck", "Alpha", at(900), at(960)); push(x); a = {n: short(e) for n, e in s.load_playtime("Deck").items()}
    f.write_bytes(b"\0" * 300); s.record_session("Deck", "Bravo", at(1000), at(1060)); aside = list(f.parent.glob("*.damaged")); push(x); b = {n: short(e) for n, e in s.load_playtime("Deck").items()}; there = {n: short(e) for n, e in json.loads((shared / "Deck" / "playtime.json").read_text())["games"].items()}
    before = f.read_bytes(); real = Path.read_text
    def locked(self, *a_, **k): return (_ for _ in ()).throw(PermissionError(13, "in use")) if self == f else real(self, *a_, **k)
    Path.read_text = locked
    try: said = s.record_session("Deck", "Alpha", at(2000), at(2060)); 
    finally: Path.read_text = real
    return a == {"Alpha": (3 * H, 2, [2 * H, H]), "Bravo": (1800, 1, [1800])} and b == {"Alpha": a["Alpha"], "Bravo": (1800 + H, 2, [1800, H])} == there and len(aside) == 1 and aside[0].read_bytes() == b"\0" * 300 and said is False and f.read_bytes() == before, (a, b, there, aside, said)
check("15 what the NAS has of this device comes back before a shorter list goes over it", t15)

def t16a():
    x = rig("link", [{"Name": "Tale Switch", "SwitchTitleID": "0100AAAA00000000", **place("link", "live/switch")}, {"Name": "Tale Recomp", **place("link", "live/recomp")}, {"Name": "Plain", **place("link", "live/plain")}],
            StepGroups=[{"Name": "Tale", "SwitchTitle": "0100AAAA00000000", "Copies": [{"Name": "Emulator", "Path": fwd(w / "link/live/switch")}, {"Name": "Recomp", "Path": fwd(w / "link/live/recomp")}]}])
    s = x.sm; now = datetime.now().replace(microsecond=0); [s.record_session("PC", n, now - timedelta(hours=a), now - timedelta(hours=b)) for n, a, b in (("Tale Switch", 30, 27), ("Tale Recomp", 26, 25), ("Plain", 24, 23), ("Tale Recomp", 24 * 20, 24 * 20 - 1))]
    text, one_, week = screen(x), screen(x, "recomp"), screen(x, days=7); push(x)
    y = rig("unlinked", ("Plain",), "SteamDeck"); g = json.loads((y.d / "Games.json").read_text()); g["Settings"]["BackupRoots"] = {q: fwd(x.nas) for q in ("SteamDeck", P)}; (y.d / "Games.json").write_text(json.dumps(g)); y.sm.record_session("Deck", "Tale Recomp", now - timedelta(hours=10), now - timedelta(hours=8)); other = screen(y); push(y)
    s.play_time().others(s, x.conf()["Settings"], x.plat); details = {n: hush(s.show_details, next(g_ for g_ in x.conf()["Games"] if g_["Name"] == n), x.conf()["Settings"], x.plat, "PC", s.load_menu_state("PC"))[1] for n in ("Tale Switch", "Plain")}
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    return (lines[0].startswith("Plain:  1 h 00 min  (PC 1 h 00 min)   last ") and lines[1].startswith("Tale Switch + Tale Recomp:  5 h 00 min  (PC 5 h 00 min)") and lines[2:] == ["Tale Switch: 3 h 00 min  (PC 3 h 00 min)", "Tale Recomp: 2 h 00 min  (PC 2 h 00 min)"]
            and "Plain" not in one_ and one_.count("Tale Recomp") >= 3 and "5 h 00 min in all" in week and "4 h 00 min  Tale Switch + Tale Recomp  (PC 4 h 00 min)" in week and "Tale Recomp + Tale Switch:  7 h 00 min  (Deck 2 h 00 min, PC 5 h 00 min)" in other
            and "Play time here   : 3 h 00 min in 1 session(s)" in details["Tale Switch"] and "Play time together : 7 h 00 min (Deck 2 h 00 min, PC 5 h 00 min)" in details["Tale Switch"] and "as Tale Recomp : 4 h 00 min" in details["Tale Switch"] and "together" not in details["Plain"] and "launch option only" not in details["Plain"]), (text, one_, week, other, details)
check("16 a linked game: one total, both names, on every device; the screens", t16a)
def t16b():
    l = look("steps", [{"Name": "Tale Switch", "SwitchTitleID": "0100AAAA00000000", "Process": "ryujinx", **place("steps", "live/switch")}, {"Name": "Tale Recomp", **place("steps", "live/recomp")}], KeepInStep=True,
             StepGroups=[{"Name": "Tale", "SwitchTitle": "0100AAAA00000000", "Copies": [{"Name": "Emulator", "Path": fwd(w / "steps/live/switch"), "Process": ["ryujinx"]}, {"Name": "Recomp", "Path": fwd(w / "steps/live/recomp"), "Process": ["talerecomp"]}]}])
    l.save("switch").save("recomp").start().go(1); l.open("ryujinx").open("talerecomp").go(60).save("recomp").close("talerecomp").go(2).close("ryujinx").go(3); a = {n: round(e["seconds"] / 600) for n, e in l.x.sm.load_playtime("PC").items()}
    l.open("ryujinx").go(60).save("switch").close("ryujinx").go(3); b = {n: round(e["seconds"] / 600) for n, e in l.x.sm.load_playtime("PC").items()}; return sum(a.values()) == 6 and sum(b.values()) == 12 and b.get("Tale Switch", 0) >= 6, (a, b)
check("16b an emulator window beside the linked recomp: one hour, not two", t16b)
def t17():
    x = three["PC"]; hush(x.sm.backup_settings_to_nas, x.conf()["Settings"], x.plat); names = {p.name for p in shared.rglob("State/*")}; return "PC-playtime.json" in names and not [n for n in names if n.endswith((".others", ".sent", ".now", ".damaged"))] and "playtime.py" in x.sm.PROGRAM_FILES, names
check("17 the notes are not in the settings copy", t17)
print("\n".join(res).encode("ascii", "backslashreplace").decode())
