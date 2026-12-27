"""16.1 checks: the panel in a window on the PC (pcpanel.py, deckpanel.py) and what the user's test of 16.0 found. Made-up devices, games and NAS in a temporary folder; nothing real is touched.
What and why:
1   lines_of, what the window draws, with the samples of the Deck's page: every row, button, table, switch and choice is there in order; unknown kinds, levels and values of a wrong type are passed over
2   Parity: the pages of the same made-up set hold the same rows, buttons and switches for the Deck and the PC, but for the words "Press A" / "Click" and each device's own switches
3   No row of a problem shows a path or an error of Windows (seen on the user's screen on 2026-12-27); the reason stands in words under it, and the plain ones are told apart
4   Two presses at the same moment are one action; a look from before the end of an action is thrown away; an action writes to a file, so it ends also when the window is gone
5   A look that hangs (the NAS) ends after its time with a sentence; the window itself never waits
6   The icon: a left click starts the panel, and the menu when no window can be shown; the numbers 1 to 5 and 100 and up are the old ones, 6 is new
7   A game without a program name cannot be seen on the PC: a choice that replaces its save asks "is it closed?" first and changes nothing; with the yes it is done; a game with a program is not asked about; the Deck never
8   A real window, never shown (skipped without a screen): the words are on it, Enter presses, Esc goes back and closes, the arrows reach everything that can be pressed
9   The settings: "Try out the backups" can be set on the PC only
10  A backup to the NAS that fails leaves its marker. The next Sync all sends the save (16.0 passed the game over for two hours, without a word); a marker of a program that works still counts as busy, and is said
11  Sync all names what its first step sent, does not call "same" an upload, says a renewed second backup in one line, and calls a Switch game by its name
12  A copy that was made right takes its line out of NEEDS YOU at once
13  X in the menu shows the other problems with a number and does what the button does; Enter leaves
14  RomM: linked by itself only when the whole name is the same, the ROM the only one, not taken, of no other region and without any save in RomM
15  The end of the menu in gaming mode: what is left at the end is done, then the program goes at once, also when that hangs; a window that stays open is closed (made-up programs)"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from solve_lab import *
import queue, threading
sys.path.insert(0, str(progdir)); import deckpanel as dp, pcpanel as pp, pcwatch as pw, otherdevices as od, romm as rm
def page(d, key=""): return d.asks_here(lambda: hush(dp.look, d.sm, d.plat, key))
def press(d, *words): return d.asks_here(lambda: hush(dp.do, d.sm, d.conf(), d.plat, list(words)))
def row(data, text): return next((r for r in data["rows"] if text in str(r.get("text", ""))), {})
def said(data): return json.dumps(data["rows"])
def types(lines): return [one["type"] for one in lines]
def kinds():
    src = (Path(__file__).parent / "test_16_panel.py").read_text(encoding="utf-8"); space = {}; exec(src[src.index("dim = lambda"):src.index("\nd, sm, _ = device")], space); return space["SAMPLES"]
S = kinds()
def t1():
    a, c, l, e, x = pp.lines_of(S["overview"]), pp.lines_of(S["choice"], "choice Ocarina"), pp.lines_of(S["linked"], "linked"), pp.lines_of(S["error"]), pp.lines_of(S["later"], "x")
    first = types(a)[:4] == ["title", "small", "button", "button"] and a[2]["press"] == ("do", ["backup"], "Back up now") and types(a)[-1] == "button" and a[-1]["press"] == ("open",)
    rows = {r["text"]: r for r in a if r["type"] == "row"}; good = rows["Ocarina of Time: two different saves"]["press"] == ("page", "choice Ocarina of Time") and rows["Three Houses: not on the NAS yet"]["press"][1] == ["solve", "send Three Houses"] and rows["Metroid Prime 4"]["press"] is None
    sw = [s for s in a if s["type"] == "switch"]; ch = next(s for s in a if s["type"] == "choice"); sets = sw[0]["press"] == ("set", "DeckWatchFetch", "off", "Fetch newer saves by itself") and len(ch["values"]) == 5 and ch["values"][0][2] is None and ch["values"][1][2] == ("set", "DeckSelfUpdate", "0", "Update this Deck by itself")
    t = next(s for s in c if s["type"] == "table"); tab = len(t["lines"]) == 6 and t["lines"][2]["cells"][2] == ("7 h 45 m", "ok") and types(c)[-3:] == ["button"] * 3 and c[-1]["text"] == "Back, decide later" and c[-1]["press"] == ("back",) and types(l).count("table") == 2
    busy = pp.lines_of(S["overview"], busy="Sync all", said={"ok": True, "text": "Done"}); grey = all(b["off"] and not b["press"] for b in busy if b["type"] == "button" and b["text"] != "Open Game Save Manager") and [b["text"] for b in busy if b["type"] == "note"] == ["Busy: Sync all ...", "Done"]
    words = json.dumps(x); odd = "NOT DRAWN" not in words and "Still here" in words and "Later button" in words and "Last row" in words
    junk = all(isinstance(pp.lines_of(v, p), list) for v in (None, {}, [], 5, {"rows": 5, "buttons": {}, "switches": [None, {"key": 5}]}, {"rows": [{"kind": "cells", "cells": [None, True]}]}) for p in ("", "x"))
    return first and good and sets and tab and grey and odd and junk and any(n["level"] == "fail" for n in e if n["type"] == "note"), (first, good, sets, tab, grey, odd, junk)
check("1 what the window draws", t1)
def t2():
    l = L("two", settings={"ConflictPolicy": "Ask"}, start=True); put(l.pc, "zero"); l.pc.backup(T); l.deck.syncall(); d = l.pc; bad = []
    dev = d.sm.get_device_name(d.conf()["Settings"], d.plat)
    pw.write_problems(d.sm, dev, {"backup " + T: {"text": "x", "when": "2030-01-01T10:00:00"}, "fetch " + T: {"text": "Tale: could not be fetched", "when": "2030-01-01T11:00:00"}})
    real = d.sm.get_device_name; d.sm.get_device_name = lambda *a: dev; now, runs = dp.programs_now, mod("solving").something_runs; dp.programs_now = lambda p: []; mod("solving").something_runs = lambda *a, **k: ""; seen = dp.watcher_row; dp.watcher_row = lambda now: {"text": "Watcher"}
    conf = d.sm.expand_games
    try:
        for key in ("", "linked", "events", "problems"):
            one, other = (hush(dp.look, d.sm, p, key) for p in ("Windows", "SteamDeck")); same = lambda t: json.loads(dp.clicked(json.dumps(t)).replace("this Deck", "this PC").replace("This Deck", "This PC"))
            a, b = ([{k: v for k, v in r.items()} for r in same(x.get("rows")) if r.get("do") != ["update"]] for x in (one, other)); other["buttons"] = [x for x in other["buttons"] if x["do"][0] not in ("syncsleep", "update")];  heads = [[r["text"] for r in x if r.get("kind") == "head"] for x in (a, b)]; texts = [sorted({k for r in x for k in r}) for x in (a, b)]
            if one.get("error") or other.get("error") or heads[0] != heads[1] or len(a) != len(b) or texts[0] != texts[1] or [x["text"] for x in one["buttons"]] != [x["text"] for x in other["buttons"]] or "Press A" in json.dumps(one) or "Click" in json.dumps(other): bad.append((key, a, b))
        s = [[x["key"] for x in hush(dp.look, d.sm, p, "")["switches"]] for p in ("Windows", "SteamDeck")]
    finally: d.sm.get_device_name, dp.programs_now, mod("solving").something_runs, dp.watcher_row = real, now, runs, seen
    return not bad and s == [["HolidayMode", "FindNewGames", "ProveRestores"], ["DeckWatchFetch", "HolidayMode", "FindNewGames", "DeckSelfUpdate", "DeckSelfUpdateDays"]] or not bad and s[0] == ["HolidayMode", "FindNewGames", "ProveRestores"] and set(s[1]) >= {"DeckWatchFetch", "HolidayMode", "FindNewGames"} and "ProveRestores" not in s[1], (bad, s)
check("2 the same lines as on the Deck", t2)
def t3():
    l = L("three"); d = l.pc; put(d, "zero"); d.backup(T); dev = d.sm.get_device_name(d.conf()["Settings"], d.plat)
    why = r"[WinError 5] Access is denied: 'V:\\Saves\\Tale\\Versions\\x.partial' -> 'V:\\Saves\\Tale\\Versions\\x'"; CLOCK.offset += 60; od.note(d.sm, dev, "backup", {T: why}, {T}); data = page(d); r = row(data, T); words = said(data)
    each = [od.plain_why(x) for x in (why, "[WinError 112] There is not enough space on the disk", "[WinError 53] The network path was not found", r"ValueError: C:\a\b", "another device is uploading")]
    return r.get("text") == "Tale could not be backed up" and "in use for a moment" in r["small"] and ("Click" in r["small"]) and "WinError" not in words and "V:" not in words and len(set(each)) == 5 and each[4] == "another device is uploading" and "disk" in each[1] and "NAS" in each[2] and "WinError 5" in json.dumps(od.read_trouble(d.sm, dev)), (r, each)
check("3 a problem in plain words", t3)
FAKE = "import sys, time, json; time.sleep(float(sys.argv[1])); print('noise'); print(json.dumps({'ok': True, 'text': sys.argv[2], 'rows': []}))"
def fake(seconds, log):
    def start(words, out): log.append(words); return subprocess.Popen([sys.executable, "-c", FAKE, str(seconds[0] if words[0] != "--json" else seconds[1]), words[0]], stdout=out, stderr=subprocess.DEVNULL)
    return start
def t4():
    log, at = [], w / "four"; (at).mkdir(); wk = pp.Work(at / "savemanager.py", fake((1.0, 0.4), log)); wk.look(""); time.sleep(0.05); got = []
    ts = [threading.Thread(target=lambda: got.append(wk.act(["--do", "backup"], "Back up now"))) for _ in range(6)]; [t.start() for t in ts]; [t.join() for t in ts]
    busy = wk.busy; first = wk.found.get(timeout=20); done = [x for x in log if x[0] == "--do"]; wk.look("p"); wk.look("p"); second = wk.found.get(timeout=20)
    limits = [pp.words_of(x) for x in ([], ["-x"], ["a"] * 9, ["a\n"], "a", [1], ["a" * 301])]
    # the window goes away while an action runs: the program behind it goes on to its end
    mark = at / "ended"; code = f"import sys; sys.path.insert(0, {str(progdir)!r}); import pcpanel as p, subprocess, os, time\ndef s(w, out): return subprocess.Popen([sys.executable, '-c', 'import time, pathlib; [print(\"x\" * 9999) for _ in range(50)]; time.sleep(1); print(\"end\"); pathlib.Path(\"ended\").write_text(\"y\")'], stdout=out, cwd={str(at)!r})\nk = p.Work({str(at / 'savemanager.py')!r}, s); k.act(['--do', 'sync'], 'x'); time.sleep(0.5); os._exit(0)"
    subprocess.run([sys.executable, "-c", code], timeout=30); early = mark.exists(); end = time.time() + 20
    while not mark.exists() and time.time() < end: time.sleep(0.05)
    return sorted(got) == [False] * 5 + [True] and busy == "Back up now" and first[0] == "done" and first[1]["ok"] and len(done) == 1 and second[:2] == ("look", "p") and wk.found.empty() and sum(x == ["--json", "--page=p"] for x in log) == 1 and limits == [None] * 7 and mark.exists() and not early, (got, busy, first, second, limits, early, log)
check("4 one action at a time, and it ends without the window", t4)
def t5():
    log = []; wk = pp.Work(w / "five" / "savemanager.py", fake((0, 60), log), look_seconds=1); began = time.time(); wk.look(""); quick = time.time() - began; kind, p, answer = wk.found.get(timeout=20)
    return quick < 0.5 and "No answer in 1 seconds" in answer["error"] and time.time() - began < 15, (quick, answer)
check("5 a look that hangs", t5)
def t6():
    l = L("six"); sm = l.pc.sm; started, real = [], pp.start
    class Child:
        def __init__(self, code): self.code = code
        def wait(self, timeout=None): return self.code
    tray = pw.Tray(sm, "PC"); pp.start = lambda s: (started.append(1) or Child(0), "")
    try:
        ok = tray.show_panel(); tray.choose(6); pp.start = lambda s: (None, "no tkinter"); none = tray.show_panel(); again = tray.show_panel(); bad = pw.Tray(sm, "PC"); pp.start = lambda s: (Child(3), ""); hush(bad.show_panel); end = time.time() + 5
        while not bad.no_panel and time.time() < end: time.sleep(0.02)
    finally: pp.start = real
    lines = tray.menu_lines("x"); text = (progdir / "pcwatch.py").read_text(encoding="utf-8")
    return ok and len(started) == 2 and not none and not again and bad.no_panel and [n for n, _ in lines if n] == [1, 2, 3, 4, 5, 6] and "Stop the watcher" in tray.ITEMS[3] and "== 0x0205 or not self.show_panel()" in text, (ok, started, none, bad.no_panel, lines)
check("6 the icon", t6)
def t7():
    out = []
    for tag, process, plat in (("blind", "", "PC"), ("seen", "talegame", "PC")):
        l = two_saves("seven" + tag, settings={"ConflictPolicy": "Ask"}, extra=(lambda d, lab: {k: v for k, v in tale(d, lab).items() if k != "Process" or process},)); d = l.pc; key = "choice " + T
        buttons = {b["do"][2]: b["do"] for b in page(d, key)["buttons"]}; before = everything(l, ".json", ".jsonl"); a = press(d, *buttons["theirs"]); still = has(d); mine = dp.is_it_closed(d.sm, d.conf(), "Windows", buttons["mine"]); deck = dp.is_it_closed(d.sm, d.conf(), "SteamDeck", buttons["theirs"])
        if process: out.append(a["ok"] and "then" not in a and has(d) == "deck" and mine is None and deck is None); continue
        same = everything(l, ".json", ".jsonl") == before; go = a["then"]["buttons"][0]["do"]; b = press(d, *go); out.append((not a["ok"], a["result"] == "closed?", still == "pc", same, go == [*buttons["theirs"], "closed"], b["ok"], has(d) == "deck", mine is None, deck is None, "Is Tale closed?" == a["then"]["title"]))
    return all(out[0]) and out[1] is True, out
check("7 a game that cannot be seen", t7) if os.name == "nt" else None
def t8():
    try: import tkinter; root = tkinter.Tk()
    except Exception as error: return True, f"skipped: no screen here ({error})"
    class Still:
        busy = others = ""; far = None
        def read_far(self): return False
        def __init__(self): self.found, self.did, self.looks = queue.Queue(), [], []
        def look(self, p): self.looks.append(p)
        def act(self, words, text): self.did.append(words); return True
    root.withdraw(); k = Still(); p = pp.Panel(root, k, lambda: k.did.append("open"), (0, 0, 1000, 900)); p.take("", S["overview"]); p.draw()
    def words(x): return ([x["text"]] if isinstance(x, tkinter.Label) else []) + [t for c in x.winfo_children() for t in words(c)]
    on = words(p.body); all_there = all(t in on for t in ("Game Save Manager", "Back up now", "Needs you", "Ocarina of Time: two different saves", "Press A to compare and choose", "All linked programs are in step", "Settings", "Holiday mode on this Deck (no NAS)", "Open Game Save Manager"))
    count = len(p.press_at); wanted = sum(1 for one in p.drawn[1] if one.get("press")) + 5 - 1      # the choice of five values: the one that counts cannot be pressed
    focus = [box for box in p.press_at if str(box["takefocus"]) == "1"]; p.press(("do", ["backup"], "Back up now")); p.press(("page", "choice Ocarina of Time")); wait = "Looking ..." in words(p.body); p.take("choice Ocarina of Time", S["choice"]); p.draw(); table_ = "7 h 45 m" in words(p.body)
    p.finished({"ok": False, "text": "x", "then": {"title": "Is it closed?", "rows": [], "buttons": [{"do": ["a"], "text": "Yes"}], "back": "No"}}); p.draw(); asks = "Is it closed?" in words(p.body) and p.page.startswith("then "); n = len(k.looks); p.look(); no_look = len(k.looks) == n
    p.finished({"ok": True, "text": "Done"}); p.draw(); returned = p.page == "choice Ocarina of Time" and "Done" in words(p.body); p.back(); home = p.page == ""; p.take("", {"error": "gone"}); p.draw(); kept = "gone" in words(p.body) and "Metroid Prime 4" in words(p.body)
    low = p.canvas.winfo_reqheight() <= 0.8 * 900; p.back()
    try: closed = not root.winfo_exists()
    except tkinter.TclError: closed = True
    got = dict(all_there=all_there, count=count >= wanted - 1, focus=len(focus) == count, did=k.did == [["--do", "backup"]], wait=wait, table=table_, asks=asks, no_look=no_look, returned=returned, home=home, kept=kept, low=low, closed=closed)
    return all(got.values()), (got, count, wanted, k.did)
check("8 a real window", t8)
def t9():
    l = L("nine"); d = l.pc; a = hush(dp.set_switch, d.sm, "Windows", "ProveRestores", "off"); a = a[0] if isinstance(a, tuple) and isinstance(a[0], tuple) else a; now = json.loads((d.dir / "Games.json").read_text())["Settings"].get("ProveRestores"); b = hush(dp.set_switch, d.sm, "SteamDeck", "ProveRestores", "on"); b = b[0] if isinstance(b[0], tuple) else b
    return a[0] is True and now is False and b[0] is False, (a, now, b)
check("9 the setting of the PC", t9)
def nas(l, name=T): return l.pc.sm.game_dir(l.nas, name)
def t10():
    l = L("ten"); d = l.pc; put(d, "zero"); d.backup(T); d.syncall(); put(d, "played"); sm = d.sm; real = sm.rename_version
    def no(*a): raise PermissionError(5, "Access is denied")
    sm.rename_version = no
    try: d.backup(T)
    except Exception: pass
    finally: sm.rename_version = real
    marker = nas(l) / sm.PUSH_MARKER; note = json.loads(marker.read_text()) if marker.exists() else {}; dev = sm.get_device_name(d.conf()["Settings"], d.plat); left = sm.left_behind(marker, dev); d.syncall(); sent = read(nas(l) / "Current").get("a.sav", "").split("|")[0]
    put(d, "more"); sm.mark_busy(nas(l), dev); lives = sm.left_behind(marker, dev); waits = sm.analyze_for_pull(next(g for g in d.conf()["Games"] if g["Name"] == T), d.conf()["Settings"], d.plat, dev, l.nas)[0]; marker.write_text(json.dumps({"device": dev, "pid": 99999999})); dead = sm.left_behind(marker, dev); marker.write_text(json.dumps({"device": "Deck", "pid": 99999999, "failed": True})); other = sm.left_behind(marker, dev); marker.write_text(json.dumps({"device": dev})); old = sm.left_behind(marker, dev)
    return note.get("failed") and left and sent == "played" and not lives and waits == "busy" and dead and not other and not old, (note, left, sent, lives, waits, dead, other, old)
check("10 a backup that failed is sent by the next Sync all", t10)
def t11():
    l = L("eleven"); d = l.pc; sm = d.sm; put(d, "zero"); d.backup(T); d.syncall(); d.syncall(); sm.LAST_SYNC["names"] = []
    names = [sm.said_name("Switch - 0400486024DEC000"), sm.said_name("Tale"), sm.named_ids("longshot: Switch - 0400486024DEC000 in step")]
    text = (progdir / "savemanager.py").read_text(encoding="utf-8"); first = "first_step + " in text or "for name in first_step if name not in uploaded" in text
    # a backup straight to the NAS, with an older one in the local folder: Sync only renews that one, in a line
    out = []; h = logging.Handler(); h.emit = lambda r: out.append(r.getMessage()); put(d, "one"); d.backup(T); fall = sm.get_roots(d.conf()["Settings"], d.plat)[1]; put(d, "local"); sm.backup_game(next(g for g in d.conf()["Games"] if g["Name"] == T), d.conf()["Settings"], d.plat, fall, "PC", False, True, quiet=True); put(d, "one"); real = sm.setup_logging; level = sm.log.level; sm.log.setLevel(logging.INFO)
    def setup(*a, **k): r = real(*a, **k); sm.log.addHandler(h); return r
    sm.setup_logging = setup
    try: d.syncall()
    finally: sm.setup_logging = real; sm.log.removeHandler(h); sm.log.setLevel(level)
    return names[0].startswith("Zelda Ocarina of Time") and "[Switch - 0400486024DEC000]" in names[0] and names[1] == "Tale" and names[2] == "longshot: Zelda Ocarina of Time (Switch 2) in step" and first and sum("copying" in o or "Changes detected" in o for o in out) == 0, (names, first, out[:30])
check("11 what Sync all says", t11)
def t12():
    l = L("twelve"); d = l.pc; sm = d.sm; dev = sm.get_device_name(d.conf()["Settings"], d.plat); folder = sm.safe_name(T); pw.write_problems(sm, dev, {f"damaged {folder}": {"text": "x", "when": "2026-12-27T10:00:00"}, "fetch B": {"text": "y", "when": "2026-12-27T10:00:00"}})
    sm.write_json_atomic(sm.SCRIPT_DIR / "State" / f"{sm.safe_name(dev)}-checked.json", {folder: {"when": "2026-12-27T10:00:00", "bad": "it holds no files"}}); hush(sm.damage_repaired, dev, folder); left = pw.read_problems(sm, dev)
    return list(left) == ["fetch B"], left
check("12 a repaired copy leaves the list", t12)
def t13():
    l = L("thirteen"); d = l.pc; sm = d.sm; so = mod("solving"); put(d, "zero"); d.backup(T); dev = sm.get_device_name(d.conf()["Settings"], d.plat); put(d, "new"); CLOCK.offset += 60; od.note(sm, dev, "backup", {T: "[WinError 5] x"}, {T}); pw.write_problems(sm, dev, {"update": {"text": "Version 99 could not be installed", "when": "2026-12-27T10:00:00"}})
    asked, answers = [], iter(["2", "1", "", ""]); real = sm.ask
    def ask(text): asked.append(text); return next(answers, "")
    sm.ask = ask
    try: n = len(so.with_a_number(sm, d.conf(), d.plat)); order = [p["key"] for p in so.with_a_number(sm, d.conf(), d.plat)]; answers = iter([str(order.index("backup " + T) + 1), "1", ""]); _, out = d.asks_here(lambda: [None, None] and hush(so.one_by_one, sm, d.conf(), d.plat) and (None, "")) or (None, "")
    finally: sm.ask = real
    left = so.with_a_number(sm, d.conf(), d.plat); return n == 2 and not left and read(nas(l) / "Current").get("a.sav", "").startswith("new") and any("Enter = back" in a for a in asked), (n, order, left, asked, read(nas(l) / "Current"))
check("13 X shows every problem", t13)
def t14():
    class Api:
        def __init__(self, saves): self.saves = saves
        def call(self, method, path, query=None): return self.saves
    sm = L("fourteen").pc.sm; rom = {"id": 5, "name": "Mario Kart World", "fs_name": "Mario Kart World Experimental Build"}; game = {"Name": "Switch - 0400C3F00006E000", "SwitchTitleID": "0400C3F00006E000"}; card = {"Name": "PS2 - BASLUS-21191-C1"}; real = rm.known_name; rm.known_name = lambda s, g: "Mario Kart World"
    go = lambda g=game, r=rom, roms=None, saves=(), links=None: rm.sure_by_name(sm, Api(list(saves)), {"links": links or {}}, g, r, roms or [r])
    try: a = [go(), go(r=dict(rom, name="Mario Kart World Deluxe")), go(roms=[rom, dict(rom, id=6)]), go(saves=[{"id": 1}]), go(links={"x": {"rom_id": 5}}), go(g=card, r=dict(rom, fs_name="Mario Kart World (USA).chd")), go(g=card, r=dict(rom, fs_name="Mario Kart World (Europe).7z"))]
    finally: rm.known_name = real
    return [not x for x in a] == [True, False, False, False, False, True, False], a
check("14 RomM links by itself what cannot go wrong", t14)
def t15():
    head_ = f"import sys, os, time, atexit; sys.path.insert(0, {str(progdir)!r}); import savemanager as sm, pathlib; sm.left_file = lambda: pathlib.Path({str(w)!r}) / 'left.txt'; os.environ['SAVEMANAGER_LEFT'] = 'me'\n"
    run = lambda code: subprocess.run([sys.executable, "-B", "-c", head_ + code], capture_output=True, text=True, timeout=60)
    began = time.time(); a = run("import threading; threading.Thread(target=lambda: time.sleep(40)).start(); atexit.register(lambda: print('sent', flush=True)); sm.leave_now(0)"); quick = time.time() - began; note = (w / "left.txt").read_text()
    began = time.time(); b = run("sm.LEAVE_SECONDS = 1; atexit.register(lambda: time.sleep(40)); sm.leave_now(3)"); hung = time.time() - began
    window = [sys.executable, "-c", f"import time, pathlib; pathlib.Path({str(w / 'left.txt')!r}).write_text('me'); time.sleep(40)"]; code = f"began = time.time(); sm.window_until_left({window!r}, dict(os.environ), 1.0); print('closed', time.time() - began < 20)"; c = run(code); d_ = run(f"began = time.time(); sm.window_until_left([sys.executable, '-c', 'pass'], dict(os.environ), 1.0); print('closed', time.time() - began < 20)")
    return a.returncode == 0 and "sent" in a.stdout and quick < 25 and note == "me" and b.returncode == 3 and hung < 25 and "closed True" in c.stdout and "closed True" in d_.stdout, (a, quick, b, hung, c, d_)
check("15 the end in gaming mode", t15)
print("\n".join(res))
