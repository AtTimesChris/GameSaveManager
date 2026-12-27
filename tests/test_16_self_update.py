"""16.0 checks: the Deck installs a new version by itself (selfupdate.py), when you switched that on. The part that decides, and the settings.
What and why (a made-up Deck, NAS and version 99.0 in temporary folders; the watcher runs in this process with a clock of its own, only the installation is noted, not done; nothing real
is touched): nobody looks when the program that guards the saves is replaced, so it may only happen when you want it, when nothing is open, and with a version that has proved itself.
1     Switched on, the PC runs 99.0 for two days, nothing open: after five minutes exactly one `upgrade --auto <package>`; it is in place, so the watcher ends and is started again.
2     Never: not switched on (the default), Holiday mode, a watcher in a window, the PC.
3     The wait: at once, 1 day (also when nothing was chosen), 3 days, 7 days: just before it nothing, just after it yes.
4     No other device runs it yet, it went back to an older one, or it never said a version: nothing. One of several devices is enough; a device with a newer one counts.
5     A wrong clock: a date from the future or from long ago in the PC's note, or a Deck that is a year ahead: the NAS's own clock decides, never early.
6     While something is open nothing is even asked of the NAS: a game by Steam, an emulator, launch, its helper, a menu, the sender, a backup in another program, a list of programs that is
      empty or cannot be read. When it has closed, the installation comes with the next minute, not half an hour later.
7     "Not now" (code 4), or the NAS went away meanwhile: no problem is shown, half an hour later again. Any other failure: one problem that stays visible, one notice a day, again after six hours.
8     A version that does not start here (code 3): one problem, and in the next three days no second try. 99.1 is tried again. When it runs, the problem is gone.
9     After `upgrade --rollback`, or an older version installed by hand: that version does not come back by itself; a newer one does. Installed by hand, the note is gone; an older one by hand leaves it.
10    The clock is put back a year: the next look is not a year away.
11    The settings menu, gaming mode and the function for the panel show and change both settings, and all three see what another one wrote. 1 day when nothing was chosen. Other values are refused.
12    What was written by hand (2, "2 days", 0, nonsense) is read as meant, else as 1 day; "true" as text does not switch it on.
13    pcwatch --status says what it does and which version waits; the state file has it for the panel."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from update_lab import *
def there(d, version="99.0"):
    """The installation, as far as the watcher can see it."""
    def command(*words): p = d / "savemanager.py"; p.write_text(re.sub(r'__version__ = "[^"]+"', f'__version__ = "{version}"', p.read_text(encoding="utf-8"), count=1), encoding="utf-8"); return 0
    return command
def t1():
    d, nas = deck("one"); x = watcher(d, "one", there(d)); early = x.go(240), len(x.asked()); done = x.go(180)
    return early == (True, 0) and done is False and x.again and x.asked() == [("upgrade", "--auto", str(offered(nas)))] and not x.notices, (early, done, x.again, x.asked(), x.last)
check("1 one installation, then the watcher starts again", t1)
def t2():
    out = {}
    for tag, settings, more in (("off", {"DeckSelfUpdate": False}, {}), ("never", {"DeckSelfUpdate": None}, {}), ("holiday", {"HolidayMode": True}, {}), ("window", {}, {"auto_start": False}), ("pc", {}, {"plat": "Windows"})):
        d, nas = deck("two" + tag, **settings)
        if tag == "never": g = json.loads((d / "Games.json").read_text()); del g["Settings"]["DeckSelfUpdate"]; (d / "Games.json").write_text(json.dumps(g))
        x = watcher(d, "two" + tag, there(d), **more); x.pcwatch.watch_on = lambda *a: True; out[tag] = (x.go(7200), x.asked())
    return all(v == (True, []) for v in out.values()), out
check("2 never when it is off, on holiday, in a window or on the PC", t2)
def t3():
    out = {}
    for n, (value, days) in enumerate((("At once", 0), (None, 1), ("1 day", 1), ("3 days", 3), ("7 days", 7))):
        for ago, wanted in ((days * DAY - HOUR, 0), (days * DAY + HOUR, 1)):
            if ago < 0: ago, wanted = 5, 1
            d, nas = deck(f"three{n}{wanted}{ago}" if not (w / f"three{n}{wanted}{ago}").exists() else f"three{n}x", ago=ago, **({"DeckSelfUpdateAfter": value} if value else {})); x = watcher(d, f"three{n}{wanted}", there(d)); x.go(420); out[value, ago] = (len(x.asked()), wanted, x.update_text)
    return len(out) == 10 and all(a == b and bool(t) == (not b) for a, b, t in out.values()), out
check("3 how long it must be out", t3)
def t4():
    out = {}
    for tag, devices, wanted in (("nobody", [], 0), ("older", [("PC", VERSION, 9 * DAY)], 0), ("back", [("PC", VERSION, 60)], 0), ("one of two", [("Old PC", "15.0", 900 * DAY), ("PC", "99.0", 2 * DAY)], 1), ("newer", [("PC", "99.3", 2 * DAY)], 1),
                                 ("long and short", [("PC", "99.0", 60), ("Phone", "99.0", 3 * DAY)], 1), ("nonsense", [("PC", "?", 9 * DAY)], 0)):
        d, nas = deck("four" + tag, pc=None); [told(nas, *v) for v in devices]; x = watcher(d, "four" + tag.replace(" ", ""), there(d)); x.go(420); out[tag] = (len(x.asked()), wanted, x.update_text)
    return all(a == b for a, b, _ in out.values()) and "until your other device runs it" in out["back"][2], out
check("4 another device has to run it", t4)
def t5():
    out = {}; year = 366 * DAY; at = lambda seconds: dt.datetime.fromtimestamp(time.time() + seconds).isoformat(timespec="seconds")
    for tag, ago, when, ahead, wanted in (("future", 2 * DAY, at(year), 0, 1), ("future, new", HOUR, at(year), 0, 0), ("long ago, new", HOUR, at(-year), 0, 0), ("no date", 2 * DAY, "", 0, 1), ("Deck ahead", HOUR, "same", year, 0), ("Deck behind", 2 * DAY, "same", -year, 1), ("Deck behind, new", HOUR, "same", -year, 0)):
        d, nas = deck("five" + tag, pc=None); told(nas, "PC", "99.0", ago, when); x = watcher(d, "five" + tag.replace(" ", "").replace(",", ""), there(d)); x.now[0] += ahead; x.awake += ahead
        class Clock(dt.datetime):
            @classmethod
            def now(cls, *a): return dt.datetime.fromtimestamp(time.time() + ahead)
        x.selfupdate.datetime = Clock; x.go(420); out[tag] = (len(x.asked()), wanted, x.update_text)
    return all(a == b for a, b, _ in out.values()), out
check("5 a wrong clock makes it never early", t5)
def t6():
    d, nas = deck("six"); x = watcher(d, "six", there(d)); looked = []; real = x.sm.newer_on_nas; x.sm.newer_on_nas = lambda *a: looked.append(1) or real(*a); out = {}; py = "/usr/bin/python3"; me = "/home/deck/gsm/savemanager.py"
    for tag, line in (("steam", ["/home/deck/.steam/reaper", "SteamLaunch", "AppId=5", "--", "x"]), ("emulator", ["/opt/pcsx2-qt"]), ("proton", ["wine64", "Z:\\games\\Great.exe"]), ("launch", [py, me, "launch", "Tale", "--", "x"]), ("helper", [py, me, "launchwatch", "55"]),
                      ("menu", [py, me]), ("sender", [py, me, "sendwaiting", "--auto"])):
        x.procs.append((900, line)); x.go(1200); out[tag] = (len(looked), len(x.asked())); x.procs.pop()
    held = open(d / "State" / "backup.turn", "a+b"); x.sm.save_turn.hold(held); x.go(1200); out["backup"] = (len(looked), len(x.asked())); held.close(); keep = list(x.procs); x.procs.clear(); x.go(1200); out["empty"] = (len(looked), len(x.asked())); x.procs.extend(keep)
    x.now_open = lambda: "something (unreadable)"; x.go(1200); out["unreadable"] = (len(looked), len(x.asked())); del x.now_open; broken = [bool(x.selfupdate.at_work(x.sm, x.config, "SteamDeck", c, set())) for c in (lambda: 1 / 0, lambda: [])]
    return all(v == (0, 0) for v in out.values()) and x.go(60) is False and len(x.asked()) == 1 and broken == [True, True], (out, x.asked(), broken, x.last)
check("6 nothing while something is open, and soon after it", t6)
def t7():
    d, nas = deck("seven"); answer = [4]; x = watcher(d, "seven", lambda *a: answer[0]); x.go(420); one = len(x.asked()), dict(x.troubles); x.go(1800); two = len(x.asked()), dict(x.troubles)
    def leaves(*a): nas.rename(nas.with_name("away")); return 1
    x.command = leaves; x.go(1800); three = dict(x.troubles), x.notices[:]; nas.with_name("away").rename(nas)
    def fails(*a): x.did.append(a); return 1
    x.command = fails; x.did.clear(); x.go(1800); four = len(x.did), problems(d), len(x.notices); x.go(5 * HOUR); five = len(x.did); x.go(2 * HOUR); six = len(x.did), len(x.notices)
    good = one == (1, {}) and two == (2, {}) and three == ({}, []) and four[0] == 1 and "could not be installed" in four[1].get("update", "") and four[2] == 1 and five == 1 and six == (2, 1)
    x.settings["DeckSelfUpdate"] = False; x.go(60); return good and not problems(d), (one, two, three, four, five, six, problems(d))
check("7 not now, the NAS gone, and a real failure", t7)
def t8():
    d, nas = deck("eight"); x = watcher(d, "eight"); real = x.command
    def bad(*words): real(*words); x.sm.skip_version("99.0", "'version' stopped with code 1", failed=True); return 3
    x.command = bad; x.go(3 * DAY, 600); one = len(x.asked()), problems(d), len(x.notices); y = watcher(d, "eightb"); y.go(HOUR); again = len(y.asked()), problems(d), len(y.notices)
    offer(nas, package("99.1-ok")); told(nas, "PC", "99.1", 2 * DAY); y.command = lambda *a: y.did.append(a) or there(d, "99.1")(); done = y.go(HOUR); y.sm.skip_version(""); z = watcher(d, "eightc"); z.go(60)
    return one[0] == 1 and "99.0 does not work on this Deck" in one[1].get("update", "") and one[2] == 1 and again[0] == 0 and again[1] == one[1] and again[2] == 0 and done is False and "v99.1" in y.asked()[-1][2] and not problems(d), (one, again, done, y.asked(), problems(d))
check("8 a version that does not start here is not tried again, a newer one is", t8)
def t9():
    d, nas = deck("nine"); hand = lambda z: run(w / "cut.py", tests, d, z, 0).returncode; a = hand(PACKAGE); r = run(d / "savemanager.py", "upgrade", "--rollback"); b = version(d), state(d, "skipped").get("version"); x = watcher(d, "nine", there(d)); x.go(2 * HOUR); c = len(x.asked()), x.update_text
    e = hand(PACKAGE), version(d), state(d, "skipped"); y = package("98.0-older"); back = hand(y), version(d), state(d, "skipped").get("version"); between = hand(package("98.5-between")), version(d), state(d, "skipped").get("version")
    d2, nas2 = deck("nineb", zipped=package("99.2-new"), pc="99.2"); z = watcher(d2, "nineb", there(d2, "99.2")); z.sm.skip_version("99.0", "x"); f = z.go(420)
    return a == 0 and r.returncode == 0 and b == (VERSION, "99.0") and c[0] == 0 and "went back" in c[1] and e == (0, "99.0", {}) and back == (0, "98.0", "99.0") and between == (0, "98.5", "99.0") and f is False, (a, r.returncode, b, c, e, back, between, f)
check("9 what you went back from does not come back by itself", t9)
def t10():
    d, nas = deck("ten", ago=60); x = watcher(d, "ten", there(d)); x.go(420); told(nas, "PC", "99.0", 2 * DAY); x.now[0] -= 366 * DAY; x.awake = 0
    return len(x.asked()) == 0 and x.go(300) is False and len(x.asked()) == 1, (x.asked(), x.next_update - x.now[0])
check("10 the clock is put back a year", t10)
def t11():
    d, nas = deck("eleven"); g = json.loads((d / "Games.json").read_text()); del g["Settings"]["DeckSelfUpdate"]; (d / "Games.json").write_text(json.dumps(g)); x = watcher(d, "eleven"); sm, su = x.sm, x.selfupdate; now = lambda: tuple(json.loads((d / "Games.json").read_text())["Settings"].get(k, "-") for k in (su.SWITCH, su.AFTER)); shown = lambda: [c.get("on", c.get("value")) for c in su.controls(sm.load_config()["Settings"])]
    keys = [sm.setting_key(i) for i in sm.SETTING_ITEMS]; out = {"first": (now(), shown())}
    def menu(*answers):
        answers = list(answers); real, sm.ask = sm.ask, lambda p="": answers.pop(0) if answers else "0"
        try:
            with contextlib.redirect_stdout(io.StringIO()) as text: sm.cmd_settings(argparse.Namespace(), sm.load_config(), "SteamDeck")
        finally: sm.ask = real
        return text.getvalue()
    def big(*picks):
        seen, size, sm.big_screen_size = [], sm.big_screen_size, lambda: (sm.GAMING_COLS, sm.GAMING_ROWS); real = sm.big_choose; sm.BIG_STATE["places"] = {}
        def choose(title, lines, *more, **words): seen.extend(lines); return real(title, lines, *more, **words)
        sm.big_choose = choose
        try:
            with contextlib.redirect_stdout(io.StringIO()): sm.big_menu(sm.expand_games(sm.load_config(), "SteamDeck"), "SteamDeck", keys=["pick:SETTINGS", *picks, "back", "back"])
        finally: sm.big_choose, sm.big_screen_size = real, size
        return [l for l in seen if l.startswith("Deck: ") and "version" in l or l.endswith("(now)")]
    one, two = str(keys.index(su.SWITCH) + 1), str(keys.index(su.AFTER) + 1); menu(one, "yes"); out["menu on"] = now(), shown(); menu(two, "3"); out["menu 3 days"] = now(), shown()
    lines = big("pick:Deck: how long", "pick:7 days", "select"); out["gaming 7 days"] = now(), shown(); gone = big("pick:Deck: install a new", "select"); out["gaming off"] = now(), shown(); a = su.set_control(sm, su.AFTER, "At once"), su.set_control(sm, su.SWITCH, "on"); out["panel"] = now(), shown(); same = su.set_control(sm, su.SWITCH, True)
    b = [su.set_control(sm, k, v)[0] for k, v in ((su.AFTER, "2 days"), (su.SWITCH, "maybe"), ("ConflictPolicy", "Ask"), (su.AFTER, ""))]; c = su.set_control(sm, su.SWITCH, "off"), now()
    want = {"first": (("-", "-"), [False, "1 day"]), "menu on": ((True, "-"), [True, "1 day"]), "menu 3 days": ((True, "3 days"), [True, "3 days"]), "gaming 7 days": ((True, "7 days"), [True, "7 days"]), "gaming off": ((False, "7 days"), [False, "7 days"]), "panel": ((True, "At once"), [True, "At once"])}
    return out == want and keys.index(su.AFTER) == keys.index(su.SWITCH) + 1 > keys.index("ProveRestores") + 1 and any(l.endswith(": 3 days") for l in lines) and "3 days   (now)" in lines and any(l.endswith(": ON") for l in lines) and a[0][0] and a[1] == (True, "New versions by itself: on, at once after the PC. It looks within a few minutes, while nothing is open, then every half hour.") and same[0] and b == [False] * 4 and c[0][0] and c[1][0] is False and list(su.CHOICES) == list(sm.SETTING_ITEMS[keys.index(su.AFTER)][3]), (out, lines, gone, a, same, b, c)
check("11 the menu, gaming mode and the panel's function", t11)
def t12():
    d, nas = deck("twelve"); x = watcher(d, "twelve"); su = x.selfupdate; got = {repr(v): (su.after({su.AFTER: v}), su.wait_seconds({su.AFTER: v}) // DAY) for v in (2, "2 days", 0, "0", "at once", "1", "7 days", "soon", None, -3, True, [], "99999 days", 1.5)}
    want = {"2": ("2 days", 2), "'2 days'": ("2 days", 2), "0": ("At once", 0), "'0'": ("At once", 0), "'at once'": ("At once", 0), "'7 days'": ("7 days", 7)}
    big = big_note(x.sm); return all(v == want.get(k, ("1 day", 1)) for k, v in got.items()) and not any(su.is_on({su.SWITCH: v}) for v in ("true", 1, "off", None)) and [c["choices"] for c in su.controls({su.AFTER: 2})[1:]] == [[*su.CHOICES, "2 days"]] and big == ("1 day", 30, True, False, "Furthest"), (got, big)
def big_note(sm): return tuple(sm.setting_default(n) for n in (next(i[4] for i in sm.SETTING_ITEMS if sm.setting_key(i) == "DeckSelfUpdateAfter"), "default 30", "default on; x", "default off", "default Furthest: the save"))
check("12 values written by hand", t12)
def t13():
    d, nas = deck("thirteen", ago=HOUR); x = watcher(d, "thirteen", there(d)); x.go(420); r = run(d / "savemanager.py", "--os", "SteamDeck", "pcwatch", "--status").stdout; data = json.loads((d / "State" / "Deck-pcwatch.json").read_text()); g = json.loads((d / "Games.json").read_text()); g["Settings"]["DeckSelfUpdate"] = False; (d / "Games.json").write_text(json.dumps(g)); x.go(120)
    off = run(d / "savemanager.py", "--os", "SteamDeck", "pcwatch", "--status").stdout; said = "99.0 is on the NAS: waits until your other device has run it for 1 day"
    return said in r and data["update"] == said and "you install them" in off and json.loads((d / "State" / "Deck-pcwatch.json").read_text())["update"] == "" and x.sm.plog is not None, (r, data.get("update"), off)
check("13 the status says what waits", t13)
print("\n".join(res))
