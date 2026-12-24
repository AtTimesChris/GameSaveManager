"""16.0 checks: two different saves are settled from a button (the icon by the clock, the Deck's quick menu): "choose" looks at both, gives a token for exactly these two, and does what was chosen.
What and why (two made-up devices and a NAS in temporary folders; nothing real is touched): an old screen could do the opposite of what stands on its button ("keep mine" fetched the other save,
when that was the thing to do by then), and the Deck's quick menu opens over a running game, where a save must never be replaced. Version 15.9.36 has no such command: every check fails there.
1     The list and the pair as a program prints them: one line of JSON, the last one; also without a NAS ("offline"); a comparison with a side for each save.
2     Looking changes nothing (State, backups, saves, NAS, byte for byte) and gives the same token twice; a new date alone gives the same token too.
3     "mine": this save is on the NAS at once, the one that was there is in its Versions, the note is gone, and the other device fetches it.
4     "theirs": the save of the NAS is here, mine is in Versions, the note is gone, nothing is sent.
5     This save, or the one on the NAS, is another one since the look: "changed", and nothing at all is touched.
6     The trap: since the look this save went back to the last common one, so an ordinary "get the other device's save" would fetch. "mine" does not.
7     Something is open: a launch that lives, the game itself, on the Deck any game: "theirs" gives "open" and changes nothing; its button says why. "mine" still works.
8     A game that starts in the middle of "theirs", right before the files are replaced: nothing is replaced.
9     Every reason a save can wait for: both changed, older than the shared copy, restored here, another folder, laid out differently, much smaller, a place that came back: both answers settle it.
10    The save that is much smaller and was played without the NAS has a third side, the save from before: put back and sent.
11    Another program holds the turn: "busy" within its time, nothing touched. Another device sends this game: "busy".
12    The NAS is away, and holiday mode: "offline". It goes away while the save is sent: chosen, "sent" is false, and it goes up later.
13    A linked game, two programs with different saves: a side is a program; a wrong token and an open program are refused; the choice is in both programs, on the NAS under both names, and on the other device.
14    A linked game where the other device changed it too: one choice settles both entries.
15    No token, half a name, a side that is not there, an unknown game, a game that does not wait: refused, nothing touched.
16    Both sides became the same save: settled without a question, nothing replaced.
17    pull_now and settle_one with only_choice do nothing in any state that is no choice; without it they are as before.
18    With a real program: "mine" with the token of the look; the same token again afterwards is refused.
19    The other device sends another save (with a file more) after this one was looked at and before it is put in place: by a button, by the menu's question (YES typed meanwhile), by a version
      that is put back, by the question before a game, by Sync all. Its new record fits, so half of the new save was put here and called complete (random days, world 91002). Now nothing is changed."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from solve_lab import *
import threading
K = "choice " + T
def t1():
    l = two_saves("one"); code, data, _ = program(l.pc, "choose", "--json"); code2, pair, said = program(l.pc, "choose", T, "--json"); l.nas.rename(l.base / "away"); code3, away, _ = program(l.pc, "choose", T, "--json"); code4, still, _ = program(l.pc, "choose", "--json")
    sides = [s["title"] for s in (pair or {}).get("compare", {}).get("sides", [])]
    return code == code2 == code3 == code4 == 0 and [e["key"] for e in data["waiting"]] == [K] == [e["key"] for e in still["waiting"]] and pair["state"] == "choose" and len(pair["token"]) == 24 and [s["id"] for s in pair["sides"]] == ["mine", "theirs"] and sides == ["This PC", "Deck"] and away["state"] == "offline" and not away["token"], (data, pair, away, said[-300:])
check("1 the list and the pair as one line of JSON", t1)
def t2():
    l = two_saves("two"); before = everything(l); a, b = look(l.pc), look(l.pc); same = everything(l) == before
    for p in where(l.pc).rglob("*"): os.utime(p, (clock() + 500,) * 2)
    c = look(l.pc); return a == b and same and c["token"] == a["token"] and a["state"] == "choose" and "Deck" in a["why"], (a, b, same, c["token"], [k for k, v in everything(l).items() if before.get(k) != v])
check("2 looking changes nothing", t2)
def t3():
    l = two_saves("three"); r = choose(l.pc, "mine"); there, note = l.there(T), l.pc.waits(); kept = "deck" in versions(l.nas); l.deck.syncall()
    return r["ok"] and r["result"] == "kept" and r["sent"] and there == "pc" == has(l.pc) == has(l.deck) and not note and kept and not l.deck.waits(), (r, there, note, kept, has(l.deck))
check("3 mine is on the NAS at once", t3)
def t4():
    l = two_saves("four"); shared = lambda: {p: p.read_bytes() for p in l.nas.rglob("*") if p.is_file() and T in p.parts}; nas = shared(); r = choose(l.pc, "theirs"); return (r["ok"], r["result"], r["sent"]) == (True, "fetched", False) and has(l.pc) == "deck" == l.there(T) and not l.pc.waits() and "pc" in versions(l.base) and shared() == nas, ([(p.relative_to(l.nas), p in nas) for p in {**nas, **shared()} if nas.get(p) != shared().get(p)], r, has(l.pc), versions(l.base))
check("4 theirs is here, mine is kept", t4)
def t5():
    out = {}
    for n, side in enumerate(("mine", "theirs")):
        l = two_saves(f"five{n}"); t = look(l.pc)["token"]; put(l.pc, "newer"); b = everything(l); r = choose(l.pc, side, t); out[side, "here"] = r["result"] == "changed" and not r["ok"] and everything(l) == b and has(l.pc) == "newer"
        l = two_saves(f"fiveb{n}"); t = look(l.pc)["token"]; put(l.deck, "deck two"); l.deck.backup(T); b = everything(l); r = choose(l.pc, side, t); out[side, "there"] = r["result"] == "changed" and everything(l) == b and l.there(T) == "deck two" and has(l.pc) == "pc" and T in l.pc.waits()
    return all(out.values()), out
check("5 another save than the one that was shown", t5)
def t6():
    l = two_saves("six"); t = look(l.pc)["token"]; put(l.pc, "zero"); b = everything(l); r = choose(l.pc, "mine", t); one = has(l.pc) == "zero" and everything(l) == b
    s = look(l.pc); again = hush(l.pc.sm.pull_now, l.pc.game(T), l.pc.conf(), l.pc.plat, lambda *a: "mine")      # the ordinary command does fetch here: that is right there, and the trap here
    return r["result"] == "changed" and one and s["state"] == "other" and again.startswith("Fetched") and has(l.pc) == "deck", (r, one, s, again)
check("6 an old screen never does the opposite", t6)
def t7():
    out = {}
    for n, d in enumerate(("pc", "deck")):
        def pair(tag):
            l = L(tag); a, b = (l.pc, l.deck) if d == "pc" else (l.deck, l.pc); put(l.pc, "zero"); l.pc.backup(T); l.deck.syncall(); put(b, "other"); put(a, "own"); b.backup(T); a.backup(T); return l, a
        l, a = pair(f"seven{n}"); t = look(a)["token"]; b = everything(l); a.names.add("talegame"); v = look(a); r = choose(a, "theirs", t); out[d, "game"] = r["result"] == "open" and "talegame" in r["text"] and everything(l) == b and [bool(s["off"]) for s in v["sides"]] == [False, True] and v["token"] == t; a.names.clear()
        lock = a.dir / "State" / f"{a.name}-launch-Other.lock"; lock.write_text("1" if d == "pc" else "905"); a.lines += [(905, ["/usr/bin/python3", "/x/savemanager.py", "launch", "Other"])]; r = choose(a, "theirs", t); out[d, "launch"] = r["result"] == "open" and has(a) == "own"; lock.unlink(); a.lines.pop()
        a.lines += [(906, ["/home/deck/reaper", "SteamLaunch", "AppId=1", "--", "/x/unknown"])] if d == "deck" else []; a.names |= {"othergame"}; r = choose(a, "theirs", t); out[d, "another"] = (r["result"] == "open") == (d == "deck") and has(a) == ("own" if d == "deck" else "other"); a.names.clear()
        l, a = pair(f"sevenb{n}"); a.names.add("talegame"); r = choose(a, "mine"); out[d, "mine"] = r["result"] == "kept" and r["sent"] and l.there(T) == "own" == has(a)
    return all(out.values()), out
check("7 never under a game that is open", t7)
def t8():
    out = []
    for d in ("pc", "deck"):
        l = L(f"eight{d}"); a, b = (l.pc, l.deck) if d == "pc" else (l.deck, l.pc); put(l.pc, "zero"); l.pc.backup(T); l.deck.syncall(); put(b, "other"); put(a, "own"); b.backup(T); a.backup(T); t = look(a)["token"]; real = a.sm.bring_here
        def comes(*x, **k): r = real(*x, **k); a.names.add("talegame"); return r      # it is started while the save is on its way here
        def lines(): return list(a.lines) + [(900, ["/usr/bin/talegame"])] * bool(a.names)
        a.sm.bring_here = comes; r = choose(a, "theirs", t); a.sm.bring_here = real; a.names.clear(); out.append((r["result"], has(a), T in a.waits(), a.sm.GAME_OPENED["ask"], a.sm.ONLY_THE_SAVE["on"], [p.name for p in l.base.rglob("*.gsm-part")])); r = choose(a, "theirs"); out.append((r["result"], has(a)))
    return out == [("open", "own", True, None, False, []), ("fetched", "other")] * 2, out
check("8 a game that starts in the middle", t8)
BIG, SMALL = {"a.sav": "big|a" + "x" * 90000, "sub/b.sav": "big|b"}, {"a.sav": "small|a", "sub/b.sav": "small|b"}
def waits_for(tag, why):
    """A save on the PC that waits for this reason. (the lab, what the NAS has, what the PC has)."""
    l = L(tag); sm = l.pc.sm; first = BIG if why == "much smaller" else state_of("zero"); put(l.pc, "", files=first); l.pc.backup(T); l.deck.syncall()
    if why == "much smaller": put(l.pc, "", files=SMALL); l.pc.backup(T)
    elif why == "laid out": put(l.deck, "", files={"a.sav/in.bin": "deck|a"}); l.deck.backup(T); put(l.pc, "pc"); hush(sm.note_conflict, "PC", T, "laid out differently: a.sav is a file on one side and a folder on the other")
    else:
        put(l.deck, "deck"); l.deck.backup(T)
        if why == "both": put(l.pc, "pc"); l.pc.backup(T)
        else: l.pc.syncall(); put(l.pc, "pc"); hush(sm.note_conflict, "PC", T, {"older": sm.OLDER_THAN_SHARED, "restored": sm.RESTORED_HERE, "place": sm.NEW_PLACE, "came back": sm.PLACE_CAME_BACK}[why])
    return l
def t9():
    out = {}
    for n, why in enumerate(("both", "older", "restored", "place", "came back", "laid out", "much smaller")):
        for side in ("mine", "theirs"):
            l = waits_for(f"nine{n}{side}", why); v = look(l.pc); mine, nas = read(where(l.pc)), read(l.pc.sm.game_dir(l.nas, T) / "Current"); r = choose(l.pc, side, v["token"]); want = mine if side == "mine" else nas
            now = read(where(l.pc)), read(l.pc.sm.game_dir(l.nas, T) / "Current"); lost = [x for x in (mine, nas) if not any(read(v_) == x for v_ in [where(l.pc), *l.base.glob("nas/**/Current"), *l.base.glob("nas/**/Versions/*"), *l.base.glob("localPC/**/Versions/*"), *l.base.glob("localPC/**/Current")])]
            out[why, side] = "" if v["state"] == "choose" and mine != nas and r["ok"] and now == (want, want) and not l.pc.waits() and not lost and r["sent"] == (side == "mine") else (v["state"], v["why"], r, now, l.pc.waits(), lost)
    return not any(out.values()), {k: v for k, v in out.items() if v}
check("9 every reason, both answers", t9)
def t10():
    l = L("ten"); put(l.pc, "zero"); l.pc.backup(T); l.pc.off = True; put(l.pc, "", files=BIG); l.pc.sm.post_game_backup and l.pc.asks_here(lambda: hush(l.pc.sm.post_game_backup, l.pc.game(T), l.pc.conf()["Settings"], "Windows", "PC")); put(l.pc, "", files=SMALL); hush(l.pc.sm.post_game_backup, l.pc.game(T), l.pc.conf()["Settings"], "Windows", "PC"); l.pc.off = False
    v = look(l.pc); l.pc.names.add("talegame"); no = choose(l.pc, "before"); l.pc.names.clear(); r = choose(l.pc, "before"); return [s["id"] for s in v["sides"]] == ["mine", "theirs", "before"] and v["sides"][1]["button"] == "Use the save on the NAS" and len(v["compare"]["sides"]) == 3 and no["result"] == "open" and r["ok"] and r["sent"] and has(l.pc) == "big" == l.there(T) and not l.pc.waits() and l.kept("small"), (v["sides"], v["why"], no, r, has(l.pc), l.there(T), l.pc.waits())
check("10 the save from before is a third side", t10)
def t11():
    l = two_saves("eleven"); t = look(l.pc)["token"]; solving = mod("solving"); wait, solving.WAIT = solving.WAIT, 1; ready, end = threading.Event(), threading.Event()
    code = f"import sys,time; sys.path.insert(0, sys.argv[1]); import savemanager as s\nwith s.save_turn('backup', 5) as m: print(m, flush=True); sys.stdin.read()"
    p = subprocess.Popen([sys.executable, "-B", "-c", code, str(l.pc.dir)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    try: held = p.stdout.readline().strip(); b = everything(l, ".log"); began = time.time(); r = choose(l.pc, "theirs", t); took = time.time() - began; one = everything(l, ".log") == b
    finally: p.stdin.close(); p.wait(); p.stdout.close(); solving.WAIT = wait
    m = hush(l.pc.sm.mark_busy, l.pc.sm.game_dir(l.nas, T), "Deck"); v = look(l.pc); r2 = choose(l.pc, "theirs", t); m.unlink(); r3 = choose(l.pc, "theirs", t)
    return held == "True" and r["result"] == "busy" and one and took < 60 and v["state"] == "busy" and r2["result"] == "busy" and has(l.pc) == "deck" and r3["result"] == "fetched", (held, r, one, took, v, r2, r3)
check("11 somebody else is busy", t11)
def t12():
    l = two_saves("twelve"); t = look(l.pc)["token"]; l.pc.off = True; a, r = look(l.pc), choose(l.pc, "mine", t); l.pc.off = False; one = T in l.pc.waits() and l.there(T) == "deck"
    book = json.loads((l.pc.dir / "Games.json").read_text()); book["Settings"]["HolidayMode"] = True; (l.pc.dir / "Games.json").write_text(json.dumps(book)); h, r1 = look(l.pc), choose(l.pc, "theirs", t); book["Settings"].pop("HolidayMode"); (l.pc.dir / "Games.json").write_text(json.dumps(book))
    real = l.pc.sm.post_game_backup
    def gone(*x, **k): l.pc.off = True; return real(*x, **k)
    l.pc.sm.post_game_backup = gone; r2 = choose(l.pc, "mine", t); l.pc.sm.post_game_backup = real; l.pc.off = False; later = l.there(T); l.pc.syncall()
    return a["state"] == h["state"] == "offline" and r["result"] == r1["result"] == "offline" and one and r2["ok"] and not r2["sent"] and "not on the NAS yet" in r2["text"] and later == "deck" and l.there(T) == "pc" == has(l.pc), (a["why"], h["why"], r, r1, r2, later, l.there(T))
check("12 the NAS is away", t12)
def t13():
    l = L("thirteen", start=True); d = l.deck; d.names |= {"alphagame", "ryujinx"}; d.play("port", "port own"); d.play("emu", "emu own"); d.names.clear(); d.command("instep", "--yes"); v = look(d, "linked Alpha"); bad = choose(d, "Recomp", "0" * 24, "linked Alpha"); d.names.add("ryujinx"); no, w = choose(d, "Recomp", v["token"], "linked Alpha"), look(d, "linked Alpha"); d.names.clear(); still = d.both()
    b = everything(l); same = look(d, "linked Alpha") == v and everything(l) == b; r = choose(d, "Recomp", v["token"], "linked Alpha"); there = l.there(GAME), l.there(PORT); l.quiet_time(1200)
    return (v["state"] == "choose" and [s["id"] for s in v["sides"]] == ["Emulator", "Recomp"] and len(v["compare"]["sides"]) == 2 and bad["result"] == "changed" and no["result"] == "open" and all(s["off"] for s in w["sides"]) and still == ["emu own", "port own"] and same
            and r["ok"] and r["result"] == "settled" and r["sent"] and there == ("port own",) * 2 and l.same("port own") and l.kept("emu own")), (v["state"], v["why"], v["sides"], bad, no, w["sides"], still, same, r, there, l.now())
check("13 two programs of one game", t13)
def t14():
    out = {}
    for side in ("mine", "theirs"):
        l = L("fourteen" + side, start=True); l.pc.play("emu", "pc own"); l.deck.play("port", "deck own"); l.deck.command("instep", "--yes"); [l.deck.backup(n) for n in (GAME, PORT)]; l.pc.command("instep", "--yes"); [l.pc.backup(n) for n in (GAME, PORT)]; names = [k for k in keys(l.pc) if k.startswith("choice")]; first = look(l.pc, names[0]); r = choose(l.pc, side, first["token"], names[0]); waits, both = l.pc.waits(), l.pc.both(); l.quiet_time(1500); want = "pc own" if side == "mine" else "deck own"
        out[side] = (r["ok"], waits == {}, both == [want] * 2, l.same(want), l.kept("pc own") and l.kept("deck own"), r["text"], l.now())
    return all(all(v[:5]) for v in out.values()), out
check("14 one answer for both entries of a linked game", t14)
def t15():
    l = two_saves("fifteen"); t = look(l.pc)["token"]; b = everything(l); out = {}
    for tag, words in (("no token", (T, "theirs")), ("half a name", ("Tal", "theirs", "--token", t)), ("side", (T, "nothing", "--token", t)), ("unknown", ("Nobody", "theirs", "--token", t)), ("half, looked at", ("Tal",))): code, data, said = program(l.pc, "choose", *words, "--json"); out[tag] = code == 1 and data and not data["ok"] and data["result"] == "failed"
    out["nothing touched"] = [k for k, v in {**b, **everything(l)}.items() if (T in k or "tale" in k) and b.get(k) != v] == [] and T in l.pc.waits()
    m = L("fifteenb"); put(m.pc, "zero"); m.pc.backup(T); b = everything(m); v = look(m.pc); r = choose(m.pc, "theirs", "x" * 24); gone = look(m.pc, "choice Nobody"), look(m.pc, "linked Nobody"), look(m.pc, "backup " + T); out["does not wait"] = v["state"] == "same" and r["result"] in ("settled", "changed") and has(m.pc) == "zero" and [g["state"] for g in gone] == ["gone", "gone", "other"]
    return all(out.values()), (out, v, r, gone)
check("15 refused, and nothing touched", t15)
def t16():
    l = two_saves("sixteen"); t = look(l.pc)["token"]; kept = versions(l.nas); shutil.rmtree(where(l.pc)); shutil.copytree(where(l.deck), where(l.pc)); v = look(l.pc); r = choose(l.pc, "mine", t); return v["state"] == "same" and r["ok"] and r["result"] == "settled" and not l.pc.waits() and has(l.pc) == "deck" == l.there(T) and versions(l.nas) == kept, (v, r, l.pc.waits(), versions(l.nas))
check("16 both became the same", t16)
def t17():
    out = {}
    for tag, make in (("pull", lambda l: (put(l.deck, "deck"), l.deck.backup(T))), ("ahead", lambda l: put(l.pc, "pc")), ("none", lambda l: shutil.rmtree(l.pc.sm.game_dir(l.nas, T)))):
        l = L("seventeen" + tag); put(l.pc, "zero"); l.pc.backup(T); l.deck.syncall(); make(l); sm = l.pc.sm; b = everything(l); asked = []; pick = lambda *a: asked.append(1) or "mine"
        r = [hush(f, l.pc.game(T), l.pc.conf(), l.pc.plat, pick, only_choice=True) for f in (sm.pull_now, sm.settle_one)]; out[tag] = r == [sm.CHANGED] * 2 and not asked and everything(l) == b, r
    l.pc.sm.set_base("PC", T, "x"); return all(v[0] for v in out.values()), out
check("17 only_choice", t17)
def t18():
    l = two_saves("eighteen"); _, v, _ = program(l.pc, "choose", T, "--json"); code, r, said = program(l.pc, "choose", K, "mine", "--token", v["token"], "--json"); code2, r2, _ = program(l.pc, "choose", K, "theirs", "--token", v["token"], "--json")
    return code == 0 and r["ok"] and r["sent"] and l.there(T) == "pc" and code2 == 1 and not r2["ok"] or r2["result"] == "settled" and has(l.pc) == "pc", (r, r2, said[-600:])
check("18 with the real program", t18)
def t19():
    out = {}
    def rig(tag):
        l = L("nineteen" + tag); put(l.pc, "zero", files={"a.sav": "zero|a"}); l.pc.backup(T); l.deck.syncall(); put(l.deck, "deck", files={"a.sav": "deck|a"}); l.deck.backup(T); put(l.pc, "pc", files={"a.sav": "pc|a"}); l.pc.backup(T); return l
    for tag in ("button", "yes", "version", "launch", "sync all"):
        l = rig(tag); sm = l.pc.sm; real, sent = sm.apply_restore, []; asked = []
        def meanwhile(): sent.append(1); put(l.deck, "", files={"a.sav": "deck two|a", "sub/b.sav": "deck two|b"}); l.deck.backup(T)
        def late(*a, **k): meanwhile() if not sent else None; return real(*a, **k)
        def answers(q):
            asked.append(q)
            if q.startswith("Choose restore"): return str(1 + next(n for n, p in enumerate(sm.collect_restore_points(l.pc.game(T), [("Main", l.nas), ("Local", l.base / "localPC")])) if Path(p["path"]) == sm.game_dir(l.nas, T) / "Current"))
            if q.startswith("Also delete"): return "n"
            if q.startswith("Type YES"): meanwhile(); return "YES"
            return ""
        if tag != "yes": sm.apply_restore = late
        try:
            if tag == "button": r = choose(l.pc, "theirs")["result"]
            elif tag == "yes": sm.ask = answers; r = hush(sm.cmd_restore, ns(game=T), l.pc.conf(), l.pc.plat)
            elif tag == "version": r = hush(sm.restore_version, l.pc.game(T), sm.game_dir(l.nas, T) / "Current", l.pc.conf(), l.pc.plat)
            elif tag == "launch": sm.LAUNCH_GATE.update(busy=False, abandoned=False); sm.prompt_choice = lambda *a: 0; r = hush(sm.pre_launch_check, l.pc.game(T), l.pc.conf()["Settings"], l.pc.plat, "PC")
            else: sm.prompt_choice = lambda *a: 0; r = l.pc.syncall(yes=False)
        finally: sm.apply_restore, sm.ask, sm.prompt_choice = real, lambda *a: "", lambda *a: None
        out[tag] = bool(sent) and read(where(l.pc)) == {"a.sav": "pc|a"} and l.there(T) == "deck two" and not list(l.base.rglob("*.gsm-part")), r, len(sent), read(where(l.pc)), l.there(T)
    return all(v[0] for v in out.values()) and out["button"][1] == "changed", out
check("19 another save on the NAS in the last moment", t19)
finish()
