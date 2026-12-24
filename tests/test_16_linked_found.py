"""16.0 checks: what an attack on the linked games and the bell found. What and why (made-up game and devices in temporary folders, tests/linked_lab.py; nothing real is touched):
1     The recomp has no program name anywhere, only its emulator has. The PC cannot see whether it is open, so its watcher does not fetch the recomp's entry (it did, under the open game, which then saved its own
      older game over the fetched one everywhere). When both played, that is asked. The list of games without a program name (pcwatch --names) has it.
2     A new game that you started on purpose and confirmed on the PC, in the emulator or in the recomp: one question, both entries go, and the Deck, where nobody played, takes it without asking "a new game?" again
      (it held the whole game back there). Also when the step on the Deck had to wait for an open program. What the Deck itself plays small is still asked.
3     Exclude: a file that belongs to one program and that the emulator writes at every save. Played on either device, with and without a Switch title, four plays: no question, and every folder gets the save.
4     The same when both devices really played: asked.
5     The group names only the recomp's launcher, the recomp's own entry its real program: while that is open its save is not touched, on the PC and on the Deck; the save of the emulator is kept, and you are asked.
6     The watcher starts 'instep --finish', and in the seconds until it works Steam starts a game that nobody knows: no save folder is written. After the game the step is made.
7     The emulator's save got much smaller, and you chose it in "Keep in step": that is the answer for both entries. It was asked a second time for the emulator's entry, and a third time on the Deck. Choosing the big
      one leaves nothing waiting either.
8     A NAS that answers at the start of each look and not at its end: at most twice as many looks as with a good one (344 against 6 in three hours).
9     A NAS that hangs: a question that never comes back is asked once, not again and again; when it answers again it is asked anew.
10    A device name with square brackets: the notes of the linked games go, a running 'launch' is seen, also by solving and the sender.
11    The clock was two days ahead when the watcher started and is put right: a newer save is there within 40 minutes, and a save of a game that was open meanwhile is backed up."""
import os, sys, threading
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from linked_lab import *
BIG = {"a.sav": "zero|a" + "x" * 90000, "sub/b.sav": "zero|b" + "y" * 90000}
class L(Lab):
    """tweak(settings, device) changes the Games.json of a device."""
    def __init__(self, tag, tweak=None, **k): self.tweak = tweak; super().__init__(tag, **k)
    def book(self, d):
        s = super().book(d)
        if self.tweak: self.tweak(s, d)
        return s
def start(lab, files=None, names=(GAME, PORT)):
    for d in (lab.pc, lab.deck):
        for f in (d.emu, d.port):
            for n, t in (files or state_of("zero")).items(): p = f / n; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(t); os.utime(p, (clock() - 5000,) * 2)
    for d in (lab.pc, lab.deck) * 2: hush(d.sm.step_now, d.conf()["Settings"], d.plat, "start"); [d.backup(n) for n in names]; CLOCK.offset += 60
    lab.quiet_time(120)
def st(text, own): return {**state_of(text), "own.cfg": own}
def noname(s, d):
    for group in s["Settings"].get("StepGroups") or []: group["Copies"][1].pop("Process")
    s["Games"][1].pop("Process", None)
def t1():
    lab = L("one", noname, link=False); lab.quiet_time(60); p, d = lab.pc, lab.deck; d.play("port", "R"); d.command("backup", PORT); p.looks(1900); left = p.both(); p.play("port", "saved on"); p.command("backup", PORT); p.looks(1900); import pcwatch
    return left == ["zero", "zero"] and lab.there(PORT) == "R" and list(p.waits()) == [PORT] and pcwatch.not_watched(p.watcher) == [PORT], (left, lab.now(), pcwatch.not_watched(p.watcher))
check("1 a recomp without a program name is not fetched on the PC", t1)
def t2():
    out = []
    for where, program in (("emu", "lichii"), ("port", "alphagame")):
        lab = L("two" + where, start=False); start(lab, BIG); p, d = lab.pc, lab.deck; p.session(program, where, "fresh"); asked = list(p.waits()); hush(p.instep.choose, p.sm, p.conf()["Settings"], p.plat, "Alpha", "Emulator" if where == "emu" else "Recomp"); more = list(p.waits())
        p.syncall(); lab.quiet_time(5400); one = lab.same("fresh"); p.session(program, where, "fresh2"); lab.quiet_time(5400); out.append(("Alpha" in asked, not more, one, lab.same("fresh2"), not d.told, asked, more, lab.now()))
    lab = L("twolater", start=False); start(lab, BIG); p, d = lab.pc, lab.deck; p.session("alphagame", "port", "fresh"); hush(p.instep.choose, p.sm, p.conf()["Settings"], p.plat, "Alpha", "Recomp"); p.syncall(); d.names.add("ryujinx"); hush(d.sm.pull_now, d.game(PORT), d.conf(), d.plat); mid = d.both(), d.notes(); d.names.clear(); lab.quiet_time(5400); late = mid[0] == ["zero", "fresh"] and len(mid[1]) == 1 and lab.same("fresh")
    own = L("twoown", start=False); start(own, BIG); own.deck.session("alphagame", "port", "tiny"); own.quiet_time(1200); asks = bool(own.deck.waits()) and own.now()["nas"] == ["zero", "zero"]
    return all(all(o[:5]) for o in out) and late and asks, (out, mid, lab.now(), own.now())
check("2 a new game that was confirmed on the PC", t2)
def exclude(s, d): s["Settings"]["StepGroups"][0]["Exclude"] = ["own.cfg"]
def two_entries(s, d):
    exclude(s, d); s["Settings"]["StepGroups"][0].pop("SwitchTitle"); places = lambda q: {"Source" + k: fwd(d.lab.base / n / q) for n, k in (("PC", ""), ("Deck", "SteamDeck"))}
    s["Games"] = [{"Name": "Alpha Port", "Process": "alphagame", **places("port/save")}, {"Name": "Zeta Emu", "Process": "lichii", **places(f"emu/{TITLE}")}]
def t3():
    out = []
    for tag, tweak, names, plays in (("a", exclude, (GAME, PORT), (("pc", "emu", "lichii"), ("pc", "emu", "lichii"), ("deck", "emu", "ryujinx"), ("pc", "port", "alphagame"))), ("b", two_entries, ("Alpha Port", "Zeta Emu"), (("pc", "emu", "lichii"), ("pc", "emu", "lichii")))):
        lab = L("three" + tag, tweak, start=False); start(lab, st("zero", "cfg0"), names)
        for n, (dev, where, program) in enumerate(plays): getattr(lab, dev).session(program, where, f"n{n}", files=st(f"n{n}", f"cfg{n}")); lab.quiet_time(3900); now = lab.now(); out.append((now["PC"] + now["Deck"] == [f"n{n}"] * 4, now["waits"] == [{}, {}], not now["notes"], dev, where, now))
    return all(all(o[:3]) for o in out), [o for o in out if not all(o[:3])]
check("3 a file that belongs to one program only", t3)
def t4():
    lab = L("four", exclude, start=False); start(lab, st("zero", "cfg0")); d = lab.deck; d.off = True; d.session("ryujinx", "emu", "D", files=st("D", "cfgD")); lab.pc.session("lichii", "emu", "P", files=st("P", "cfgP")); lab.pc.looks(600); d.off = False; lab.quiet_time(3900); n = lab.now(); return bool(n["waits"][1]) and n["Deck"] == ["D", "D"] and n["PC"] == ["P", "P"], n
check("4 both devices played such a game", t4)
def t5():
    out = []
    for dev, emulator in (("pc", "lichii"), ("deck", "ryujinx")):
        lab = Lab("five" + dev); d = getattr(lab, dev); lab.quiet_time(60); d.names |= {"alphagame", emulator}; d.looks(30); d.play("emu", "E"); d.looks(20); d.names.discard(emulator); d.looks(120); during = d.both(); d.play("port", "played on"); d.looks(20); d.names.clear(); d.looks(120); lab.quiet_time(1200)
        out.append((during == ["E", "zero"], d.both() == ["E", "played on"], list(d.waits()) == ["Alpha"], lab.kept("E"), lab.now()))
    return all(all(o[:4]) for o in out), out
check("5 the recomp is open under the name of its own entry", t5)
def t6():
    lab = Lab("six"); d = lab.deck; lab.quiet_time(120); d.names.add("ryujinx"); d.play("port", "new"); d.command("backup", PORT); one = d.both(), d.notes(); d.names.clear(); d.w = None; CLOCK.offset += 60; real, seen = d.command, []; line = (77, ["/x/reaper", "SteamLaunch", "AppId=9", "--", "/g/Unknown"])
    def command(*words):
        if words[0] == "instep" and not seen: d.lines.append(line); seen.append((words, d.both()))
        return real(*words)
    d.watcher.command = command; d.looks(600); during = d.both(); d.lines.remove(line); lab.quiet_time(1800); return len(one[1]) == 1 and seen == [(("instep", "--finish"), ["zero", "new"])] and during == ["zero", "new"] and lab.same("new"), (one, seen, during, lab.now())
check("6 a game that is being started while the step begins", t6)
def t7():
    out = []
    for pick, won in (("Emulator", "tiny"), ("Recomp", "big")):
        lab = Lab("seven" + pick); p = lab.pc; p.session("lichii", "emu", "big", files={"a.sav": "big|a" + "B" * 100000, "sub/b.sav": "big|b"}); lab.quiet_time(900); p.session("lichii", "emu", "tiny"); lab.quiet_time(600); two = sorted(p.waits()); hush(p.instep.choose, p.sm, p.conf()["Settings"], p.plat, "Alpha", pick)
        left = list(p.waits()); lab.quiet_time(3000); out.append((two == ["Alpha", GAME], not left, lab.same(won), lab.kept("big"), two, lab.now()))
    return all(all(o[:4]) for o in out), out
check("7 one answer for both entries", t7)
def t8():
    out = {}
    for tag in ("end", "fine"):
        lab = Lab("eight" + tag); d = lab.pc; lab.quiet_time(120); real, whole, looks, inside, count = d.sm.reachable, type(d.w).fetch, [], [False], [0]
        def fetch(w=d.w):
            looks.append(clock()); inside[0] = True
            try: return whole(w)
            finally: inside[0] = False
        def reach(p, *a):
            if str(lab.nas) in str(p) and inside[0] and tag == "end" and sys._getframe(1).f_code.co_name == "fetch":
                count[0] += 1
                if count[0] % 2 == 0: return False
            return real(p, *a)
        d.sm.reachable, d.w.fetch = reach, fetch; lab.deck.session("alphagame", "port", "x"); d.looks(3 * 3600); out[tag] = len(looks), d.both()
    return out["end"][0] <= 2 * out["fine"][0] and out["end"][1] == out["fine"][1] == ["x", "x"], out
check("8 a NAS that is slow at the end of each look", t8)
def t9():
    lab = Lab("nine", start=False); sm, real, gate, where = lab.pc.sm, Path.exists, threading.Event(), w / "hangs"; where.mkdir()
    def exists(self, *a, **k): return (gate.wait() or real(self)) if self == where and not gate.is_set() else real(self, *a, **k)
    Path.exists = exists; before = threading.active_count()
    try: said = [sm.reachable(where, 0.02) for _ in range(40)]; hang = threading.active_count() - before
    finally: gate.set(); Path.exists = real
    time.sleep(0.1); return not any(said) and hang <= 1 and sm.reachable(where) and not sm.reachable(w / "nothing"), (hang, any(said))
check("9 a NAS that hangs", t9)
def brackets(s, d): s["Settings"]["DeviceName"] = {"PC": "PC [work]", "Deck": "Deck [oled]"}[d.name]
def t10():
    lab = L("ten", brackets, start=False); start(lab); lab.pc.session("lichii", "emu", "new"); lab.quiet_time(1800); n = lab.now(); d = lab.pc; (d.dir / "State" / "PC [work]-launch-x.lock").write_text("1"); import solving, sendwaiting
    seen = d.w.launched({1}), solving.by_launch(d.sm, "PC [work]", {1}); return n["PC"] == n["Deck"] == ["new", "new"] == n["nas"] and not n["notes"] and seen == ({"x"}, True), (n, seen)
check("10 a device name with brackets", t10)
def t11():
    lab = Lab("eleven"); d = lab.deck; lab.quiet_time(120); real = clock; d.w.clock = lambda: real() + 172800; d.looks(200); d.names.add("alphagame"); d.looks(30); d.w.clock = real; d.looks(60); d.play("port", "played"); d.looks(20); d.names.clear(); d.looks(120); mine = lab.there(PORT); lab.pc.looks(2400); lab.pc.session("lichii", "emu", "new"); took = 0
    while d.both() != ["new", "new"] and took < 7200: d.looks(600); took += 600
    return mine == "played" and took <= 2400, (mine, took, lab.now())
check("11 the clock was ahead and is put right", t11)
finish()
