"""16.0 checks: every problem of this device can be put right with a button (solving.solve): the icon by the clock, NEEDS YOU in gaming mode, doctor --fix, the Deck's quick menu.
What and why (two made-up devices and a NAS in temporary folders; nothing real is touched): what the watcher or a backup could not do was only a line on a screen, and "take it off this list" the
only thing to press. Now each line has the button that does the work the program had already, or says in words what to do. Nothing may replace a save under an open game, and only a problem that is
really gone counts as solved. Version 15.9.36 has none of this: every check fails there.
1     Each kind, made for real: a session that was not backed up, a failed backup, a program whose games were not looked after: named, solved, gone from the list; the save is untouched and on the NAS.
2     A backup that is only here: sent. Also when the local backup stopped halfway: that one is made again first, never the half one sent. With the NAS away: "offline", and it stays on the list.
3     A damaged backup on the NAS: made right when this device has that very save; with another save here nothing on the NAS changes, and it says so.
4     A newer save that the watcher could not fetch: fetched; never while the game is open, nor when it is started in the middle.
5     Linked programs that could not be brought in step: done; the watcher that stopped: started, never one that is switched off; Games.json that could not be read: read again.
6     A choice between two saves (two devices, two programs, a fetch where both changed) changes nothing without an answer: "asks", byte for byte. With an answer it ends as in the menu; "later" changes nothing.
7     Settled already, a game that is gone, no such kind: no error and nothing changes.
8     Another program holds the turn: "busy", nothing changes.
9     It was tried and it is still so: not called done, and the line stays.
10    The kinds without a button say what to do in words; every kind of problem that the program can note is known here.
11    A watcher that lives does not bring back a problem that was solved here.
12    Something is open: a backup from a button leaves the other emulator's copy alone.
13    Gaming mode: a watcher's line offers its button, TAKE IT OFF THIS LIST and LATER; each does that, and the screen fits 88 x 30.
14    The icon: "Choose: ..." and "Solve: ..." from number 100 on, above the fixed lines, which keep their numbers; at most five; a settled choice is gone at once; a press opens a window with that one.
15    The watcher makes that list again only when something changed, and not from the NAS.
16    doctor --fix offers them with one question, after everything else.
17    With the real program: the list, the solving, and the question in a window (a number, then Enter)."""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from solve_lab import *
def trouble(d, key, text="It did not work"):
    """The watcher notes a problem, as it does itself."""
    hush(d.watcher.problem, key, text)
def start(tag, **k): l = L(tag, **k); put(l.pc, "zero"); l.pc.backup(T); l.deck.syncall(); return l
def solved(l, d, r, key, text, result="done"): return r["ok"] and r["result"] == result and key not in keys(d) and has(d) == text and l.there(T) == text and not d.waits()
def t1():
    out = {}
    l = start("one"); put(l.pc, "played"); (l.pc.dir / "State" / "PC-launch-Tale.lock").write_text("99999999"); named = keys(l.pc); r = solve(l.pc, "session " + T); out["session"] = named == ["session " + T] and solved(l, l.pc, r, "session " + T, "played") and r["sent"], named, r
    l = start("oneb"); put(l.pc, "played"); l.pc.sm.note_trouble("PC", "backup", {T: "the disk is full"}, {T}); trouble(l.pc, "backup " + T); p = problems(l.pc); r = solve(l.pc, "backup " + T); out["backup"] = [e["key"] for e in p] == ["backup " + T] and p[0]["button"] and not p[0]["asks"] and solved(l, l.pc, r, "backup " + T, "played") and r["sent"], p, r
    l = start("onec"); put(l.pc, "played"); trouble(l.pc, "after talegame"); r = solve(l.pc, "after talegame"); out["after"] = solved(l, l.pc, r, "after talegame", "played") and r["sent"], r
    l = start("oned"); trouble(l.pc, "backup " + T); r = solve(l.pc, "backup " + T); out["nothing new"] = solved(l, l.pc, r, "backup " + T, "zero"), r      # an unchanged save is no later backup for the list
    return all(v[0] for v in out.values()), out
check("1 a session, a backup, a program", t1)
def t2():
    out = {}
    for tag in ("plain", "half"):
        l = start("two" + tag); sm = l.pc.sm; l.pc.off = True; put(l.pc, "played"); hush(sm.post_game_backup, l.pc.game(T), l.pc.conf()["Settings"], "Windows", "PC"); folder = sm.game_dir(l.base / "localPC", T)
        if tag == "half": put(l.pc, "played on"); (folder / sm.PUSH_MARKER).write_text("{}"); (folder / "Current" / "a.sav").write_text("played on|a"); sm.note_trouble("PC", "send", {T: "its last local backup stopped halfway"})
        named = keys(l.pc); away = solve(l.pc, "send " + T); stays = keys(l.pc); l.pc.off = False; r = solve(l.pc, "send " + T)
        out[tag] = named == stays == ["send " + T] and away["result"] == "offline" and solved(l, l.pc, r, "send " + T, "played on" if tag == "half" else "played") and r["sent"] and l.whole(T), named, away, r, l.there(T)
    return all(v[0] for v in out.values()), out
check("2 a backup that is only here", t2)
def t3():
    out = {}
    for tag in ("same", "other"):
        l = start("three" + tag); sm = l.pc.sm; folder = sm.game_dir(l.nas, T); (folder / "Current" / "sub" / "b.sav").unlink(); notes = l.pc.dir / "State" / "PC-checked.json"; notes.write_text(json.dumps({T: {"when": "2026-01-01T00:00:00", "bad": "its files are not the ones that were backed up"}})); trouble(l.pc, "damaged " + T)
        if tag == "other": put(l.pc, "another")
        b = {p: p.read_bytes() for p in folder.rglob("*") if p.is_file()}; r = solve(l.pc, "damaged " + T); same = {p: p.read_bytes() for p in folder.rglob("*") if p.is_file()} == b
        out[tag] = (r["ok"] and l.whole(T) and read(folder / "Current") == state_of("zero") and not sm.known_damaged("PC", T) and not keys(l.pc) if tag == "same" else not r["ok"] and same and "does not have that save" in r["text"] and keys(l.pc) == ["damaged " + T] and has(l.pc) == "another"), r, same
    return all(v[0] for v in out.values()), out
check("3 a damaged backup on the NAS", t3)
def newer(tag): l = start(tag); put(l.deck, "newer"); l.deck.backup(T); trouble(l.pc, "fetch " + T); return l
def t4():
    l = newer("four"); l.pc.names.add("talegame"); b = everything(l); a = solve(l.pc, "fetch " + T); one = everything(l) == b and "fetch " + T in keys(l.pc); l.pc.names.clear(); real = l.pc.sm.bring_here
    def comes(*x, **k): r = real(*x, **k); l.pc.names.add("talegame"); return r
    l.pc.sm.bring_here = comes; c = solve(l.pc, "fetch " + T); l.pc.sm.bring_here = real; l.pc.names.clear(); still = has(l.pc), keys(l.pc); r = solve(l.pc, "fetch " + T)
    return a["result"] == c["result"] == "open" and one and still == ("zero", ["fetch " + T]) and solved(l, l.pc, r, "fetch " + T, "newer", "fetched"), (a, one, c, still, r)
check("4 a newer save", t4)
def t5():
    l = L("five", start=True); l.pc.play("port", "port new"); trouble(l.pc, "instep"); r = solve(l.pc, "instep"); one = r["ok"] and l.pc.both() == ["port new"] * 2 and not keys(l.pc)
    import pcwatch; d = l.pc; did, runs = [], [False]; real = pcwatch.start_hidden, pcwatch.lives; pcwatch.start_hidden = lambda sm: did.append(1) or runs.__setitem__(0, True); pcwatch.lives = lambda f: runs[0]
    try:
        trouble(d, "watcher"); book = json.loads((d.dir / "Games.json").read_text()); off, on_ = [(book["Settings"].update(PcWatch=x), (d.dir / "Games.json").write_text(json.dumps(book)), solve(d, "watcher"))[2] for x in (False, True)]
    finally: pcwatch.start_hidden, pcwatch.lives = real
    trouble(d, "settings"); s = solve(d, "settings"); return one and not off["ok"] and "switched off" in off["text"] and on_["ok"] and did == [1] and s["ok"] and not keys(d), (r, l.pc.both(), off, on_, did, s, keys(d))
check("5 linked programs, the watcher, the settings", t5)
def t6():
    out, asked = {}, []
    later = lambda found, details: asked.append((found["key"], [s["id"] for s in found["sides"]], len(details["saves"]))) or None
    def three():
        l = two_saves("sixa"); yield l, l.pc, "choice " + T
        l = L("sixb", start=True); l.pc.play("port", "port own"); l.pc.play("emu", "emu own"); l.pc.command("instep", "--yes"); yield l, l.pc, "linked Alpha"
        l = newer("sixc"); put(l.pc, "own"); yield l, l.pc, "fetch " + T
    for l, d, key in three():
        b = everything(l); r = solve(d, key); one = everything(l) == b; r2 = solve(d, key, later); two = everything(l) == b; which = "Recomp" if key.startswith("linked") else "theirs"; end = solve(d, key, lambda found, details: which)
        out[key] = (r["result"], r2["result"]) == ("asks", "asks") and one and two and end["ok"] and (d.both() == ["port own"] * 2 if which == "Recomp" else has(d) == ("deck" if key.startswith("choice") else "newer")) and key not in keys(d), r, one, r2, two, end
    return all(v[0] for v in out.values()) and [a[2] for a in asked] == [2, 2, 2], (out, asked)
check("6 a choice is never made by itself", t6)
def t7():
    l = start("seven"); trouble(l.pc, "backup Gone", "Gone could not be backed up"); b = everything(l); r = [solve(l.pc, k) for k in ("choice " + T, "choice Nobody", "linked Nobody", "send " + T, "fetch Nobody", "damaged Nobody", "nonsense x", "")]; same = everything(l) == b; g = solve(l.pc, "backup Gone")
    return [x["result"] for x in r] == ["settled"] * 6 + ["failed"] * 2 and same and not g["ok"] and "not on this device" in g["text"] and keys(l.pc) == ["backup Gone"] and l.there(T) == "zero", (r, same, g)
check("7 settled already, gone, unknown", t7)
def t8():
    l = start("eight"); put(l.pc, "played"); trouble(l.pc, "backup " + T); solving = mod("solving"); wait, solving.WAIT = solving.WAIT, 1
    p = subprocess.Popen([sys.executable, "-B", "-c", "import sys; sys.path.insert(0, sys.argv[1]); import savemanager as s\nwith s.save_turn('backup', 5) as m: print(m, flush=True); sys.stdin.read()", str(l.pc.dir)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    try: held = p.stdout.readline().strip(); b = everything(l, ".log"); r = solve(l.pc, "backup " + T); same = everything(l, ".log") == b
    finally: p.stdin.close(); p.wait(); p.stdout.close(); solving.WAIT = wait
    return held == "True" and r["result"] == "busy" and same and solve(l.pc, "backup " + T)["ok"], (held, r, same)
check("8 another program has the turn", t8)
def t9():
    l = start("nine"); put(l.pc, "played"); (l.pc.dir / "State" / "PC-launch-Tale.lock").write_text("99999999"); real = l.pc.sm.post_game_backup; l.pc.sm.post_game_backup = lambda *a, **k: ("failed", "none"); a = solve(l.pc, "session " + T); l.pc.sm.post_game_backup = lambda *a, **k: 1 / 0; c = solve(l.pc, "session " + T); l.pc.sm.post_game_backup = real
    return a["result"] == c["result"] == "failed" and "error" in c["text"] and keys(l.pc) == ["session " + T] and l.pc.sm.GAME_OPENED["ask"] is None and not l.pc.sm.ONLY_THE_SAVE["on"], (a, c, keys(l.pc))
check("9 tried, and still so", t9)
def t10():
    solving = mod("solving"); l = start("ten"); [trouble(l.pc, k) for k in ("restore " + T, "update", "profile zEmu", "damaged Old game", "after nobody")]; b = everything(l); p = problems(l.pc); r = [solve(l.pc, e["key"]) for e in p]
    used = {m for f in Path(progdir).glob("*.py") if f.name != "savemanager.py" for m in re.findall(r'\.problem\(\s*f?"(\w+)', f.read_text(encoding="utf-8"))}; own = set(re.findall(r'add\("(\w+)"', (Path(progdir) / "otherdevices.py").read_text(encoding="utf-8")))
    return len(p) == 5 and all(not e["button"] and len(e["do"]) > 20 for e in p) and all(not x["ok"] and x["text"] == e["do"] for x, e in zip(r, p)) and everything(l) == b and len(used) > 8 and not (used | own | set(mod("pcwatch").KEPT)) - set(solving.KINDS) and all(w or d for w, d in solving.KINDS.values()) and {k for k, (w, _) in solving.KINDS.items() if w} == set(solving.WORK) | set(solving.ASKS), (p, r, used, own)
check("10 without a button the words say what to do", t10)
def t11():
    l = start("eleven"); put(l.pc, "played"); trouble(l.pc, "backup " + T); trouble(l.pc, "after nobody"); r = solve(l.pc, "backup " + T); trouble(l.pc, "restore " + T); k = keys(l.pc); return r["ok"] and sorted(k) == ["after nobody", "restore " + T], (r, k)
check("11 the watcher does not bring it back", t11)
def t12():
    out = []
    for name in ("", "lichii"):
        second = lambda d, lab: {"Name": "Switch - Beta", "SwitchTitleID": "0100000000BBB000", "Process": "lichii", "Source": fwd(lab.base / "PC" / "beta"), "SourceSteamDeck": fwd(lab.base / "Deck" / "beta"), "SwitchCopies": [{"path": fwd(lab.base / d.name / "beta two"), "emulator": "Second"}]}
        l = L("twelve" + name, extra=(second,)); one, two = l.base / "PC" / "beta", l.base / "PC" / "beta two"
        for f, text in ((two, "old"), (one, "new")): f.mkdir(parents=True); (f / "s.dat").write_text(text); CLOCK.offset += 60; os.utime(f / "s.dat", (clock(),) * 2)
        trouble(l.pc, "backup Switch - Beta"); l.pc.names |= {name} - {""}; r = solve(l.pc, "backup Switch - Beta"); out.append((r["ok"], (two / "s.dat").read_text(), (one / "s.dat").read_text()))
    return out == [(True, "new", "new"), (True, "old", "new")], out
check("12 no emulator's copy under an open emulator", t12)
def t13():
    l = start("thirteen"); d = l.pc; d.sm.big_screen_size = lambda: (88, 30); put(d, "played"); shown = []; frame = d.sm.big_frame
    def menu(*picks):
        o = io.StringIO()
        def f():
            with contextlib.redirect_stdout(o), contextlib.redirect_stderr(io.StringIO()): d.sm.big_menu(d.conf(), d.plat, keys=["pick:NEEDS YOU", *picks, *["back"] * 8])
        d.asks_here(f); return re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", o.getvalue().replace("\x1b[H", "\n"))
    trouble(d, "backup " + T, "Tale could not be backed up (see the log)."); a = menu("pick:WATCHER", "pick:LATER"); one = keys(d); c = menu("pick:WATCHER", "pick:TRY THE BACKUP AGAIN"); two = keys(d), l.there(T)
    trouble(d, "restore " + T, "A test restore of Tale did not give the same files."); e = menu("pick:WATCHER", "pick:TAKE IT OFF"); three = keys(d); wide = max(len(x) for x in (a + c + e).splitlines() if "Taken off this list" not in x)      # that one is printed as the result, before the page that wraps it
    order = [a.find("TRY THE BACKUP AGAIN"), a.find("TAKE IT OFF THIS LIST"), a.find("LATER")]
    return one == ["backup " + T] and two == ([], "played") and three == [] and order == sorted(order) and -1 not in order and "other device" in e and "TRY THE" not in e and wide <= 88, (one, two, three, order, wide, a[-900:])
check("13 NEEDS YOU in gaming mode", t13)
def t14():
    l = two_saves("fourteen", start=True); d = l.pc; import pcwatch; [trouble(d, f"after prog{n}") for n in range(2)]; put(d, "x"); [trouble(d, "backup " + n) for n in (GAME, PORT)]; trouble(d, "settings"); trouble(d, "watcher"); trouble(d, "fetch " + PORT); d.watcher.to_solve(clock()); tray = pcwatch.Tray(d.sm, "PC"); plain = tray.menu_lines("x"); tray.problems = d.w.can_solve; lines = tray.menu_lines("x"); number = [n for n, _ in lines]
    did = []; real = pcwatch.subprocess.Popen; pcwatch.subprocess.Popen = lambda *a, **k: did.append(a[0])
    try: tray.choose(100); tray.choose(999); tray.choose(1)
    finally: pcwatch.subprocess.Popen = real
    under = [n for k, (n, _) in enumerate(lines) if pcwatch.line_under(lines, k)]; first = lines[number.index(100)][1]; choose(d, "theirs"); after = tray.menu_lines("x")
    return ([n for n in number if n] == [100, 101, 102, 103, 104, 1, 2, 3, 4, 5, 6] and [n for n, _ in plain if n] == [1, 2, 3, 4, 5, 6] and any("and 1 more" in t for n, t in lines if not n) and first.startswith("Choose: Tale: two different saves") and all(t.startswith("Solve: ") for n, t in lines if n > 100)
            and did[0][2:] == ["solve", "choice " + T, "--wait"] and did[1][-1].endswith("savemanager.py") and len(did) == 2 and under == [0, 0, 0, 2, 4] and not any("Choose:" in t for _, t in after) and not tray.stop), (lines, did, under, after)
check("14 the icon by the clock", t14)
def t15():
    l = start("fifteen"); d = l.pc; solving = mod("solving"); count, real, _ = [], solving.problems_here, d.watcher; solving.problems_here = lambda *a: count.append(1) or real(*a); reach = d.sm.reachable; d.sm.reachable = lambda p, *a: count.append("NAS") if str(l.nas) in str(p) else reach(p, *a)
    try: now = clock(); [d.watcher.to_solve(now + n * 60) for n in range(5)]; one = list(count); d.sm.note_conflict("PC", T, "both changed"); d.w.to_solve(now + 330); two = list(count), [e["key"] for e in d.w.can_solve]; d.w.to_solve(now + 1000); three = list(count)
    finally: solving.problems_here, d.sm.reachable = real, reach
    looked = []; d.w.to_solve = lambda now: looked.append(now); d.looks(130); l.deck.watcher.to_solve = lambda now: looked.append("Deck"); l.deck.looks(130)
    return one == [1] and two == ([1, 1], ["choice " + T]) and three == [1, 1, 1] and looked and "Deck" not in looked, (one, two, three, looked)
check("15 the watcher looks only when something changed", t15)
def t16():
    l = start("sixteen"); d = l.pc; put(d, "played"); trouble(d, "backup " + T, "Tale could not be backed up (see the log)."); trouble(d, "restore " + T); import healthcheck; asked = []; d.sm.find_repairs = lambda *a: []; other, healthcheck.other_copies = healthcheck.other_copies, lambda *a: ([], [])
    def doctor(reply):
        o = io.StringIO(); d.sm.ask = lambda q: asked.append(q) or reply
        def f():
            with contextlib.redirect_stdout(o), contextlib.redirect_stderr(io.StringIO()): return healthcheck.fix(d.sm, d.conf(), d.plat)
        try: return d.asks_here(f), o.getvalue()
        finally: d.sm.ask = lambda *a: ""
    try: no = doctor(""); one = keys(d); yes = doctor("y"); two = keys(d); again = doctor("y")
    finally: healthcheck.other_copies = other
    return no[0] == 1 and "backup " + T in one and yes[0] == 0 and two == ["restore " + T] and l.there(T) == "played" and len(asked) == 2 and "solve them" in asked[0] and "Nothing." in again[1], (no, one, yes, two, asked, again)
check("16 doctor --fix", t16)
def t17():
    l = start("seventeen"); put(l.pc, "played"); l.pc.sm.note_trouble("PC", "backup", {T: "the disk is full"}, {T}); a = program(l.pc, "solve", "--list", "--json"); c = program(l.pc, "solve", "backup " + T, "--json"); e = program(l.pc, "solve", "--json"); there = l.there(T)
    l.deck.syncall(); put(l.deck, "deck two"); l.deck.backup(T); put(l.pc, "own"); l.pc.backup(T); home = l.base / "home"
    r = subprocess.run([sys.executable, "-B", "-I", str(l.pc.dir / "savemanager.py"), "--os", "Windows", "choose", T, "--wait"], input="2\n\n", capture_output=True, text=True, timeout=110, encoding="utf-8", errors="replace", env=dict(os.environ, HOME=str(home), USERPROFILE=str(home), GSM_NEW_GAMES="0", GSM_GAME_LISTS=os.pathsep, GSM_SWITCH_GAMES=os.pathsep))
    said = r.stdout; return a[0] == 0 and [p["key"] for p in a[1]["problems"]] == ["backup " + T] and c[0] == 0 and c[1]["ok"] and there == "played" and e[1]["problems"] == [] and r.returncode == 0 and has(l.pc) == "deck two" and "1  Use the save of this PC" in said and "Press Enter to close" in said and "THIS PC" in said, (a[1], c[1], e[1], there, r.returncode, said[-1200:], r.stderr[-300:])
check("17 with the real program", t17)
finish()
