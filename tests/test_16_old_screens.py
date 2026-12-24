"""16.0 checks: the screens that had a choice or a restore before 16.0 are as careful as the new buttons: X in the menu, NEEDS YOU in gaming mode, "get the other device's save", the typed Restore, Undo,
furthest, Keep in step's question and Sync all's.
What and why (two made-up devices and a NAS in temporary folders; nothing real is touched): the new buttons never put a save under an open game, for the game writes its old save over it when it closes; and a
save that you keep goes to the NAS at once. The screens from before did neither: only a file that was held open stopped them, and "keep mine" waited for the next backup, so the other device went on with the
save you had not chosen. On the PC a program that nobody knows must not lock you out for ever: then you are asked.
1     X, "N" (the other save) while the game is open: refused with the reason, byte for byte nothing changes and it still waits; closed: done. The same when the game starts after the answer.
2     X, "M" (keep mine): on the NAS at once, the other one is in Versions there; also while the game is open, for nothing is replaced here.
3     Another save comes to the NAS while the question stands: nothing is done, and it says so. Enter = later: nothing changes.
4     Only the other device played: X and "get the other device's save" fetch it as before, but not under the open game.
5     Gaming mode, NEEDS YOU: the same refusal and the same sending, on 88 x 30; a session that was not backed up is backed up and sent.
6     A linked game, typed and in gaming mode: refused while one of its programs is open; the choice then sends both entries at once.
7     The typed Restore and Undo: refused before the questions, and when the game starts while "Type YES" stands; closed: done.
8     furthest: the same, for a version and for the save of a linked program.
9     The PC, something unknown is open (a launch of another game, a list of programs that cannot be read): you are asked; no = nothing, yes = done. The launch of this very game is refused without a question,
      and a known program too, with how to go on when it is not the game. The Deck never asks: there everything open counts.
10    Sync all's own question: "Use the NAS save" is refused under the open game and the choice stays.
11    A game with many versions on a slow NAS: "Reading the versions ..." is on the screen before the first version is read, in Restore, in the list of versions and in gaming mode."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from solve_lab import *
def screen(d, f, *answers, keys=()):
    """A screen of the program with typed answers: what it said, and the questions it asked."""
    said, asked, left, real = io.StringIO(), [], list(answers), d.sm.ask
    def ask(text=""): asked.append(text); a = left.pop(0) if left else ""; return a() if callable(a) else a
    d.sm.ask = ask
    try:
        with contextlib.redirect_stdout(said), contextlib.redirect_stderr(io.StringIO()): d.asks_here(f)
    finally: d.sm.ask = real
    return said.getvalue() + " ".join(asked), asked
def x(d, *answers): return screen(d, lambda: d.sm.choose_conflicts(d.conf(), d.plat), *answers)
SHOWN = []                                                  # every screen of gaming mode as it was drawn, on a window of 88 x 30
def big(d, *keys):
    frame = d.sm.big_frame; d.sm.big_screen_size = lambda: (88, 30)
    def drawn(draw, size):
        out = io.StringIO()
        with contextlib.redirect_stdout(out): draw()
        SHOWN.append(out.getvalue()); return frame(draw, size)
    d.sm.big_frame = drawn
    try: return big_menu(d, *keys)
    finally: d.sm.big_frame = frame
def big_menu(d, *keys): return screen(d, lambda: d.sm.big_menu(d.conf(), d.plat, keys=[*keys, *["back"] * 8]))[0]
def starts(d, what, name="talegame"):
    """The game is started while this function of the program works."""
    real = getattr(d.sm, what)
    def late(*a, **k): r = real(*a, **k); d.names.add(name); return r
    setattr(d.sm, what, late); return lambda: (setattr(d.sm, what, real), d.names.clear())
def saves(l): return {p: t for p, t in everything(l).items() if "/State/" not in p}
def played(lab, *texts):
    """The PC has these saves one after the other: the last one is here, the others are versions."""
    for t in texts: put(lab.pc, t); lab.pc.backup(T); CLOCK.offset += 5
    return lab
def t1():
    l = two_saves("one"); d = l.pc; d.names.add("talegame"); b = saves(l); a, _ = x(d, "n"); same = saves(l) == b; still = T in d.waits(); d.names.clear()
    undo = starts(d, "bring_here"); c, _ = x(d, "n"); undo(); mid = has(d), T in d.waits(); e, _ = x(d, "n")
    return same and still and "talegame is open" in a and "Close it first" in a and mid == ("pc", True) and "talegame is open" in c and has(d) == "deck" and not d.waits() and "pc" in versions(l.nas) + versions(l.base / "localPC"), (a[-400:], same, still, mid, c[-300:], e[-300:])
check("1 X: the other save, never under the open game", t1)
def t2():
    out = {}
    for tag in ("closed", "open"):
        l = two_saves("two" + tag); d = l.pc; d.names |= {"talegame"} if tag == "open" else set(); a, _ = x(d, "m"); out[tag] = (l.there(T), has(d), d.waits(), "deck" in versions(l.nas), "is on the NAS now" in a, l.whole(T)), a[-300:]
    return all(v[0] == ("pc", "pc", {}, True, True, True) for v in out.values()), out
check("2 X: my save is sent at once", t2)
def t3():
    l = two_saves("three"); d = l.pc; b = saves(l); later, _ = x(d, ""); one = saves(l) == b and T in d.waits()
    def other(): put(l.deck, "deck two"); l.deck.backup(T); return "n"
    a, _ = x(d, other); two = has(d), l.there(T), T in d.waits(); m, _ = x(d, lambda: (put(l.deck, "deck three"), l.deck.backup(T), "m")[2]); three = has(d), l.there(T), T in d.waits()
    return one and "later" in later and two == ("pc", "deck two", True) and "another one than you were shown" in a and three == ("pc", "deck three", True) and "another one than you were shown" in m, (one, later[-200:], two, a[-300:], three, m[-300:])
check("3 X: a save that comes meanwhile, and later", t3)
def t4():
    out = {}
    for tag in ("x", "get"):
        l = L("four" + tag); d = l.pc; put(d, "zero"); d.backup(T); l.deck.syncall(); put(l.deck, "newer"); l.deck.backup(T)
        go = (lambda: screen(d, lambda: d.sm.choose_conflicts(d.conf(), d.plat, [T]))[0]) if tag == "x" else (lambda: big(d, "pick:GAMES  >", "pick:ALL GAMES", f"pick:{T}", "pick:GET THE OTHER"))
        d.names.add("talegame"); a = go(); one = has(d); d.names.clear(); undo = starts(d, "bring_here"); go(); two = has(d); undo(); c = go(); out[tag] = (one, two, has(d), "talegame is open" in a, "zero" in versions(l.base / "localPC") + versions(l.nas)), a[-300:], c[-300:]
    return all(v[0] == ("zero", "zero", "newer", True, True) for v in out.values()), out
check("4 only the other device played", t4)
def t5():
    out = {}; l = two_saves("five"); d = l.pc; d.names.add("talegame"); a = big(d, "pick:NEEDS YOU", f"pick:CHOOSE: {T}", "pick:USE THE SAVE FROM"); out["open"] = (has(d), T in d.waits(), "talegame is open" in a) == ("pc", True, True), a[-300:]
    d.names.clear(); c = big(d, "pick:NEEDS YOU", f"pick:CHOOSE: {T}", "pick:USE THE SAVE FROM"); out["closed"] = (has(d), d.waits()) == ("deck", {}), c[-300:]
    l = two_saves("fiveb"); d = l.pc; m = big(d, "pick:NEEDS YOU", f"pick:CHOOSE: {T}", "pick:KEEP THIS"); out["mine"] = (l.there(T), has(d), d.waits()) == ("pc", "pc", {}), m[-300:]
    l = L("fivec"); d = l.pc; put(d, "zero"); d.backup(T); put(d, "played"); (d.dir / "State" / "PC-launch-Tale.lock").write_text("99999999"); s = big(d, "pick:NEEDS YOU", "pick:BACK UP"); out["session"] = l.there(T) == "played" and not list((d.dir / "State").glob("*-launch-*.lock")), s[-300:]
    wide = [line for text in SHOWN for line in text.splitlines() if len(line) > 88 or text.count("\n") > 30]; out["width"] = len(SHOWN) > 8 and any("talegame is open" in text for text in SHOWN) and not wide, len(SHOWN), wide[:3]
    return all(v[0] for v in out.values()), {k: v for k, v in out.items() if not v[0]}
check("5 NEEDS YOU in gaming mode", t5)
def apart(tag):
    """Both programs of the linked game were played on the PC, apart from each other."""
    l = L(tag, start=True); d = l.pc; d.play("emu", "emu"); d.play("port", "port"); hush(d.sm.step_now, d.conf()["Settings"], d.plat, "test"); return l, d
def t6():
    out = {}
    for tag in ("typed", "gaming"):
        l, d = apart("six" + tag); waits = sorted(d.sm.step_waiting("PC"))
        go = (lambda: screen(d, lambda: d.instep.ask_waiting(d.sm, d.conf()["Settings"], d.plat), "1")[0]) if tag == "typed" else (lambda: big(d, "pick:NEEDS YOU", "pick:CHOOSE: Alpha", "pick:USE THE SAVE OF EMULATOR"))
        d.names.add("alphagame"); a = go(); one = d.both(); d.names.clear(); c = go()
        out[tag] = (waits, one, d.both(), l.there(GAME), l.there(PORT), d.waits(), "alphagame is open" in a) == (["Alpha"], ["emu", "port"], ["emu", "emu"], "emu", "emu", {}, True) and l.kept("port"), (waits, one, d.both(), l.now(), a[-300:], c[-300:])
    return all(v[0] for v in out.values()), out
check("6 the programs of a linked game", t6)
def t7():
    out = {}; l = played(L("seven"), "one", "two", "three"); d = l.pc
    restore = lambda *a: screen(d, lambda: d.sm.cmd_restore(ns(game=T), d.conf(), d.plat), *a)
    number = lambda: next(str(n) for n, p in enumerate(d.sm.collect_restore_points(d.game(T), [("Main", l.nas), ("Local", l.base / "localPC")]), start=1) if read(p["path"]).get("a.sav") == "one|a")
    d.names.add("talegame"); b = saves(l); a, asked = restore(number(), "YES"); out["open"] = saves(l) == b and "talegame is open" in a and not any("YES" in q for q in asked), a[-300:]
    d.names.clear(); c, _ = restore(number(), lambda: d.names.add("talegame") or "YES"); out["started"] = has(d) == "three" and "complete" not in c, c[-300:]
    d.names.clear(); e, _ = restore(number(), "YES", "n"); out["closed"] = has(d) == "one" and "Restore complete" in e, e[-300:]
    undo = lambda *a: screen(d, lambda: d.sm.undo_last_restore(d.game(T), d.conf(), d.plat), *a)[0]
    d.names.add("talegame"); a = undo("y"); out["undo open"] = has(d) == "one" and "talegame is open" in a, a[-300:]; d.names.clear(); a = undo(lambda: d.names.add("talegame") or "y"); out["undo started"] = has(d) == "one", a[-300:]; d.names.clear(); a = undo("y"); out["undo"] = has(d) == "three", a[-300:]
    return all(v[0] for v in out.values()), out
check("7 the typed Restore and Undo", t7)
def far(hours): return {"a.sav": '{"playTime": %d, "x": "|a"}' % (hours * 3600), "sub/b.sav": "b"}
def t8():
    out = {}; l = L("eight"); d = l.pc
    for h in (9, 2): put(d, "", files=far(h)); d.backup(T); CLOCK.offset += 5
    now = lambda: read(where(d))["a.sav"]; go = lambda *a: screen(d, lambda: d.sm.run_module("saveread", d.conf(), d.plat, ns(game=T, look=False)), *a)[0]
    d.names.add("talegame"); a = go("2", "y"); out["open"] = "7200" in now() and "talegame is open" in a, a[-300:]; d.names.clear(); a = go("2", lambda: d.names.add("talegame") or "y"); out["started"] = "7200" in now(), a[-300:]; d.names.clear(); a = go("2", "y", "n"); out["closed"] = "32400" in now(), a[-300:]
    l, d = apart("eightb"); real = mod("saveread").gather; found = lambda: real(d.sm, d.game(GAME), d.conf()["Settings"], d.plat, [("NAS", l.nas)], versions=True); n = next((str(i) for i, c in enumerate(found(), start=1) if c["use"][0] == "step"), "0")
    link = lambda: screen(d, lambda: d.sm.run_module("saveread", d.conf(), d.plat, ns(game=GAME, look=False)), n, "y")[0]
    d.names.add("alphagame"); a = link(); one = d.both(); d.names.clear(); c = link(); out["linked"] = n != "0" and one == ["emu", "port"] and "alphagame is open" in a and d.both() == ["port", "port"] and [l.there(GAME), l.there(PORT)] == ["port", "port"], (n, one, d.both(), l.now(), a[-300:], c[-300:])
    return all(v[0] for v in out.values()), out
check("8 furthest", t8)
def t9():
    out = {}; solving = mod("solving"); lock = lambda d, name: d.dir / "State" / f"{d.name}-launch-{name}.lock"
    l = two_saves("nine"); d = l.pc; lock(d, "Other Game").write_text("1"); a, asked = x(d, "n", "n"); one = has(d), T in d.waits(), sum("closed?" in q for q in asked); a, asked = x(d, "n", "y"); out["other launch"] = one == ("pc", True, 1) and has(d) == "deck" and not d.waits(), (one, has(d), a[-300:])
    out["over"] = solving.SAID_CLOSED["on"] is False, solving.SAID_CLOSED
    l = two_saves("nineb"); d = l.pc; lock(d, T).write_text("1"); a, asked = x(d, "n", "y"); out["its launch"] = has(d) == "pc" and not any("closed?" in q for q in asked) and "by launch" in a, a[-300:]
    l = two_saves("ninec"); d = l.pc; d.names.add("talegame"); lock(d, "Other Game").write_text("1"); a, asked = x(d, "n", "y"); out["its program"] = has(d) == "pc" and not any("closed?" in q for q in asked) and "correct the program name" in a, a[-300:]
    import pcwatch
    def unreadable(d, f):
        real = d.asks_here
        def broken(g):
            keep = pcwatch.running_programs, pcwatch.proc_commands; pcwatch.running_programs = lambda: 1 / 0; pcwatch.proc_commands = lambda: []
            try: return g()
            finally: pcwatch.running_programs, pcwatch.proc_commands = keep
        d.asks_here = broken
        try: return f()
        finally: d.asks_here = real
    l = two_saves("nined"); d = l.pc; a, asked = unreadable(d, lambda: x(d, "n", "")); one = has(d); a, asked = unreadable(d, lambda: x(d, "n", "y")); out["no list"] = one == "pc" and has(d) == "deck", (one, a[-300:])
    l = two_saves("ninee"); d = l.pc; lock(d, "Other Game").write_text("1"); a = big(d, "pick:NEEDS YOU", f"pick:CHOOSE: {T}", "pick:USE THE SAVE FROM", "pick:NO, "); one = has(d); a = big(d, "pick:NEEDS YOU", f"pick:CHOOSE: {T}", "pick:USE THE SAVE FROM", "pick:YES, "); out["gaming"] = one == "pc" and has(d) == "deck", (one, a[-400:])
    l = L("ninef"); d = l.deck; put(d, "zero"); d.backup(T); l.pc.syncall(); put(l.pc, "pc"); put(d, "deck"); l.pc.backup(T); d.backup(T); a, asked = unreadable(d, lambda: x(d, "n", "y")); out["deck"] = has(d) == "deck" and T in d.waits() and not any("closed?" in q for q in asked), a[-300:]
    return all(v[0] for v in out.values()), out
check("9 something unknown is open", t9)
def t10():
    out = {}
    for tag in ("open", "closed"):
        l = two_saves("ten" + tag); d = l.pc; d.names |= {"talegame"} if tag == "open" else set(); d.sm.prompt_choice = lambda *a: 0; d.asks_here(lambda: d.syncall(yes=False)); out[tag] = has(d), T in d.waits()
    return out == {"open": ("pc", True), "closed": ("deck", False)}, out
check("10 the question of Sync all", t10)
def t11():
    l = played(L("eleven"), "one", "two", "three"); d = l.pc; out = {}
    def before(what, f):
        """What stood on the screen when this function was called for the first time."""
        real, seen = getattr(d.sm, what), []
        def first(*a, **k): seen.append(sys.stdout.getvalue() if hasattr(sys.stdout, "getvalue") else "".join(sys.stdout.parts)); return real(*a, **k)
        setattr(d.sm, what, first)
        try: f()
        finally: setattr(d.sm, what, real)
        return bool(seen) and "Reading the versions ..." in seen[0], seen[:1] and seen[0][-200:]
    out["restore"] = before("collect_restore_points", lambda: screen(d, lambda: d.sm.cmd_restore(ns(game=T), d.conf(), d.plat), "0")); out["list"] = before("collect_versions", lambda: screen(d, lambda: d.sm.cmd_versions(ns(game=T), d.conf(), d.plat)))
    out["gaming"] = before("timeline", lambda: big(d, "pick:GAMES  >", "pick:ALL GAMES", f"pick:{T}", "pick:RESTORE A VERSION")); wide = [line for text in SHOWN for line in text.splitlines() if len(line) > 88]
    return all(v[0] for v in out.values()) and not wide, (out, wide[:3])
check("11 something is on the screen while the versions are read", t11)
finish()
