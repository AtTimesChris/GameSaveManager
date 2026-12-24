"""16.0 checks: the shared ground of the panel and of the buttons that solve a problem: every problem has a key, what the other devices told is kept in one file, and one question says
whether something is open. What and why (two made-up devices with one NAS and a clock of their own, see linked_lab.py; nothing real is touched):
1     Every problem of this device has its key "<kind> <name>": a session that was not backed up, a choice, a linked game, a failed backup, one that is only here, and those of the watcher.
      A game with three problems has them all in this list (it showed only the first one); the same key is there once.
2     The list for the NAS is as before: one problem for each game, the most important one, only with "text" and "since", oldest first.
3     State/<device>-others.json: what was read of the other devices, any number of them. A program that only looks reads that (seen), and the NAS is not asked.
4     The NAS goes away while it is read: every device looks as if it had no list; the last answer stays. A device that is really gone goes, and so does a list of 60 days ago.
5     A damaged file, none, or one that cannot be written: nothing is shown and nothing stops.
6     The watcher: a newer save that could not be fetched stays on the list (Status, NEEDS YOU) until it is here, also when Sync all fetched it.
7     Copies of a linked game that wait for a choice are an event, once.
8     Is something open, on the PC: the game itself, its linked program, another emulator that can have the same save; not another game. Without a game: any known program.
9     On the Deck: also a game that nobody knows (Steam's reaper, an emulator, a Windows program); our own menu in gaming mode is none, a launch is one.
10    A launch that runs counts on both; one that ended does not, nor a lock without a number that a power cut left; one that is being written does.
11    The list of programs cannot be read: that counts as open. Nothing raises.
12    solving.py is a program file, and the installer of a device without it takes it from the package."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from linked_lab import *
def tale(d, lab): return {"Name": "Tale", "Process": "tale.exe", "Source" + d.key: fwd(lab.base / d.name / "tale")}
def lab(tag, start=False): return Lab(tag, extra=(tale, {"Name": "Quiet", "Source": "C:/gsm-none/quiet"}), start=start)
def mod(name): __import__(name); return sys.modules[name]
def write(d, text): CLOCK.offset += 70; p = d.lab.base / d.name / "tale" / "s.dat"; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(text); os.utime(p, (clock(),) * 2)
def problems(l):
    """Three problems of Tale, one of each other kind."""
    pc = l.pc; sm, state = pc.sm, pc.dir / "State"; state.mkdir(exist_ok=True); pc.off = True; write(pc, "x"); pc.backup("Tale"); pc.off = False; mod("instep"); mod("pcwatch")
    sm.write_json_atomic(state / "PC-conflicts.json", {"Tale": {"why": "changed on both devices", "when": "2026-12-10T10:00:00"}, PORT: {"why": "you chose this device's save", "keep": "mine", "when": "2026-12-01T10:00:00"}})
    sm.write_json_atomic(state / "PC-instep.json", {"waiting": {"Alpha": {"why": "x", "when": "2026-12-11T10:00:00"}}}); sm.write_json_atomic(state / "PC-trouble.json", {"backup": {PORT: {"why": "in use", "when": "2026-12-12T10:00:00"}}, "send": {"Tale": {"why": "no room", "when": "2026-12-12T11:00:00"}}})
    (state / "PC-launch-Quiet.lock").write_text("999999"); os.utime(state / "PC-launch-Quiet.lock", (clock() - 9e6,) * 2); sm.pid_alive = lambda pid: False
    mod("pcwatch").write_problems(sm, "PC", {"backup " + PORT: {"text": "the same one", "when": "2026-12-12T10:00:01"}, "damaged Tale": {"text": "The backup of Tale is damaged", "when": "2026-12-13T10:00:00"}, "instep": {"text": "Not in step", "when": "2026-12-14T10:00:00"}, "after lichii": {"text": "lichii closed", "when": "2026-12-15T10:00:00"}})
def t1():
    l = lab("one"); problems(l); found = mod("otherdevices").own_problems(l.pc.sm, l.pc.conf(), l.pc.plat); keys = [e["key"] for e in found]
    want = {"choice Tale": "Tale", "linked Alpha": "Alpha", "backup " + PORT: PORT, "send Tale": "Tale", "session Quiet": "Quiet", "damaged Tale": "Tale", "instep": "", "after lichii": ""}
    return {e["key"]: e["game"] for e in found} == want and len(keys) == len(want) and [e["since"] for e in found] == sorted(e["since"] for e in found) and all(set(e) == {"key", "game", "text", "since"} and e["text"] for e in found), found
check("1 every problem has a key", t1)
def t2():
    l = lab("two"); problems(l); od = mod("otherdevices"); sent = od.send_list(l.pc.sm, l.pc.conf(), l.pc.plat, l.nas); data = json.loads((l.nas / "_GameSaveManager" / "settings" / "PC" / "problems.json").read_text(encoding="utf-8")); got = data["problems"]; text = " | ".join(e["text"] for e in got)
    return sent and len(got) == 6 and all(set(e) == {"text", "since"} for e in got) and [e["since"] for e in got] == sorted(e["since"] for e in got) and text.count("Tale") == 1 and "Tale: two different saves" in text and "in use" in text and "the same one" not in text and "Quiet: its last session" in text and "watcher: Not in step" in text, got
check("2 the list for the NAS is as it was", t2)
def put(l, name, texts, when=None): (l.nas / "_GameSaveManager" / "settings" / name).mkdir(parents=True, exist_ok=True); (l.nas / "_GameSaveManager" / "settings" / name / "problems.json").write_text(json.dumps({"device": name, "when": when or dtm.datetime.now().isoformat(timespec="seconds"), "problems": [{"text": t, "since": ""} for t in texts]}))
ask = lambda l: mod("otherdevices").read_others(l.pc.sm, l.pc.conf()["Settings"], l.pc.plat, l.nas); names = lambda lists: {n: [e["text"] for e in d["problems"]] for n, d in lists}
def t3():
    l = lab("three"); od = mod("otherdevices"); none = od.seen(l.pc.sm, "PC"); put(l, "Deck", ["a"]); put(l, "Laptop", []); put(l, "PC", ["my own"]); a = ask(l); hidden = l.nas.with_name("gone"); l.nas.rename(hidden); b = od.seen(l.pc.sm, "PC"); hidden.rename(l.nas)
    l.pc.sm.REACHABLE = getattr(l.pc.sm, "REACHABLE", {}); raw = json.loads((l.pc.dir / "State" / "PC-others.json").read_text(encoding="utf-8")); return none == [] and names(a) == names(b) == {"Deck": ["a"], "Laptop": []} and set(raw) == {"when", "lists"} and od.lines(b) == ["Deck: a"], (none, a, b)
check("3 the other devices, kept in one file", t3)
def t4():
    l = lab("four"); od = mod("otherdevices"); [put(l, n, [n]) for n in ("Deck", "Laptop")]; ask(l); conf = l.pc.conf(); real, listing, asked = od.read_json, od.os.listdir, []; od.read_json = lambda p: asked.append(p) or {} if "settings" in str(p) else real(p)
    def gone(p):                                            # the first listing still worked
        if asked: raise FileNotFoundError(53, "the network path was not found")
        return listing(p)
    od.os.listdir = gone
    try: during = od.read_others(l.pc.sm, conf["Settings"], l.pc.plat, l.nas)
    finally: od.read_json, od.os.listdir = real, listing
    kept = names(od.seen(l.pc.sm, "PC")); shutil.rmtree(l.nas / "_GameSaveManager" / "settings" / "Laptop"); ask(l); less = names(od.seen(l.pc.sm, "PC")); put(l, "Deck", ["old"], (dtm.datetime.now() - dtm.timedelta(days=61)).isoformat()); ask(l); old = od.seen(l.pc.sm, "PC")
    put(l, "Deck", ["z"]); ask(l); f = l.pc.dir / "State" / "PC-others.json"; data = json.loads(f.read_text()); data["lists"][0][1]["when"] = "2020-01-01T10:00:00"; f.write_text(json.dumps(data)); late = od.seen(l.pc.sm, "PC")
    return during == [] and len(asked) == 2 and kept == {"Deck": ["Deck"], "Laptop": ["Laptop"]} and less == {"Deck": ["Deck"]} and old == late == [], (during, kept, less, old, late)
check("4 a NAS that goes away takes nothing away", t4)
def t5():
    l = lab("five"); od = mod("otherdevices"); f = l.pc.dir / "State" / "PC-others.json"; f.parent.mkdir(exist_ok=True); said = []
    for text in ("{half", "[]", '{"lists": 5}', '{"lists": [1, ["Deck"], ["Deck", 5], ["Deck", {"problems": "x"}]]}'): f.write_text(text); said.append((od.seen(l.pc.sm, "PC"), len(l.pc.sm.what_happened(l.pc.conf(), l.pc.plat))))
    f.unlink(); f.mkdir(); put(l, "Deck", ["a"]); r = names(ask(l)); return said == [([], 0)] * 4 and r == {"Deck": ["a"]} and od.seen(l.pc.sm, "PC") == [], (said, r)
check("5 a damaged file stops nothing", t5)
def t6():
    out = []
    for by_watcher in (True, False):
        l = lab(f"six{by_watcher}"); pc, deck = l.pc, l.deck; write(deck, "one"); deck.backup("Tale"); CLOCK.offset += 9; x = pc.watcher; (pc.dir / "State").mkdir(exist_ok=True); bad = l.nas / "Tale" / "Current" / "s.dat"; good = bad.read_text(); bad.write_text("half"); hush(x.fetch)
        a = sorted(mod("pcwatch").problems(pc.sm, "PC")); status = "could not be fetched" in " ".join(e["text"] for e in pc.sm.watcher_problems("PC").values()); bad.write_text(good); x.refused.clear(); x.tried.clear()
        if not by_watcher: pc.syncall()
        hush(x.fetch); out.append((a, status, sorted(mod("pcwatch").problems(pc.sm, "PC")), read(l.base / "PC" / "tale"), [e["what"] for e in pc.sm.load_events("PC")]))
    return all(o[:4] == (["fetch Tale"], True, [], {"s.dat": "one"}) for o in out) and out[0][4] == ["fetched", "problem"], out
check("6 a fetch that failed stays on the list until it is here", t6)
def t7():
    l = lab("seven", True); pc = l.pc; pc.play("emu", "a"); pc.play("port", "b"); [(pc.command("instep"), setattr(CLOCK, "offset", CLOCK.offset + 100)) for _ in range(3)]; found = [(e["what"], e["game"]) for e in pc.sm.load_events("PC") if e["game"] == "Alpha"]; return found == [("conflict", "Alpha")], (found, pc.waits())
check("7 linked copies that wait are an event", t7)
def runs(l, d, names, game=None, commands=None, numbers=(4,)):
    pw = mod("pcwatch"); real = pw.running_programs, pw.proc_commands; pw.running_programs = lambda: (set(names), set(numbers)); pw.proc_commands = lambda *a: [(100 + i, c) for i, c in enumerate(commands or [])] + [(n, ["/usr/bin/x"]) for n in numbers]
    try: conf = d.conf(); return mod("solving").something_runs(d.sm, conf, d.plat, d.game(game, conf) if game else None)
    finally: pw.running_programs, pw.proc_commands = real
def t8():
    l = lab("eight", True); r = lambda names, game=None: runs(l, l.pc, names, game); a = [r({"tale"}, "Tale"), r({"tale"}, PORT), r({"tale"}), r({"explorer"}), r(set(), "Tale")]; b = [r({p}, g) for p in ("alphalauncher", "lichii", "eden", "alphagame") for g in (GAME, PORT)]; c = [r({"tale"}, "Quiet"), r({"eden"}), r({"lichii"}, "Tale")]
    return a == ["tale", "", "tale", "", ""] and b == ["alphalauncher"] * 2 + ["lichii"] * 2 + ["eden"] * 2 + ["alphagame"] * 2 and c == ["", "eden", ""], (a, b, c)
check("8 what is open on the PC", t8)
REAPER = ["/home/deck/reaper", "SteamLaunch", "AppId=7", "--"]
def t9():
    l = lab("nine", True); r = lambda *c, game="Tale": runs(l, l.deck, (), game, c); menu = REAPER + ["/home/deck/GameSaveManager/GameSaveManager.sh"]
    a = [r(["/usr/bin/gamescope"]), r(REAPER + ["/games/unknown"]), r(["/usr/bin/eden"]), r(["/usr/bin/wine", "C:\\games\\Some.exe"]), r(["/games/tale"]), r(["/usr/bin/dolphin"])]
    b = [r(menu), r(menu, REAPER + ["/games/unknown"]), r(['/bin/sh'] + REAPER + ['"/home/deck/GameSaveManager/GameSaveManager.sh"']), r(REAPER + ["python3", "/home/deck/savemanager.py"]), r(REAPER + ["python3", "/home/deck/savemanager.py", "launch", "Tale", "--", "/games/tale"]), r(REAPER + ["/home/deck/GameSaveManager/mygame"])]
    return a == ["", "a game (by Steam)", "eden", "Some.exe", "tale", ""] and b == ["", "a game (by Steam)", "", "", "a game (by Steam)", "a game (by Steam)"], (a, b)
check("9 what is open on the Deck", t9)
def t10():
    l = lab("ten"); seen = []
    for d in (l.pc, l.deck):
        lock = d.dir / "State" / f"{d.name}-launch-Tale.lock"; lock.parent.mkdir(exist_ok=True); r = lambda: runs(l, d, (), "Tale"); lock.write_text("4"); a = r(); lock.write_text("5"); b = r(); lock.write_text(""); os.utime(lock, None); c = r(); os.utime(lock, (time.time() - 900,) * 2); e = r(); lock.unlink(); lock.mkdir(); f = r(); lock.rmdir(); seen.append((a, b, c, e, f.startswith("something ("), r()))
    return seen == [("a game (by launch)", "", "a game (by launch)", "", True, "")] * 2, seen
check("10 a launch that runs", t10)
def t11():
    l = lab("eleven"); pw = mod("pcwatch"); real = pw.running_programs, pw.proc_commands
    def fail(*a): raise OSError("no list")
    pw.running_programs = pw.proc_commands = fail
    try: a = [mod("solving").something_runs(d.sm, d.conf(), d.plat) for d in (l.pc, l.deck)]; pw.proc_commands = lambda *a: []; a.append(mod("solving").something_runs(l.deck.sm, l.deck.conf(), l.deck.plat))
    finally: pw.running_programs, pw.proc_commands = real
    return all(x.startswith("something (") for x in a), a
check("11 not known counts as open", t11)
def t12():
    l = lab("twelve"); sm = l.pc.sm; sm.PROGRAM_FILES = [n for n in sm.PROGRAM_FILES if n != "solving.py"]; names = sm.package_program_files(progdir); every = l.deck.sm.PROGRAM_FILES; return "solving.py" in names and every.index("solving.py") == every.index("otherdevices.py") + 1, names[-7:]
check("12 a new program file", t12)
finish()
