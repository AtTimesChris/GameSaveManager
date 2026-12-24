"""16.0 checks: what the pieces that were built apart need from each other (monthly proof, newdevice, the Deck's own update, the panel's file, new games, What happened, solving.something_runs).
What and why (made-up devices, games and NAS in a temporary folder; nothing real is touched): each piece passed its own tests; what lies between them was in no branch.
1     The lists have the agreed order: settings, program files, More tools (the panel's line only on the Deck), and each setting is known. "PC:" / "Deck:" stands before what one device only has.
2     In a round of the watcher the look for new games comes before the update, the update is the last thing before the round counts as good, and it ends the watcher when it installed something.
3     What happened tells when the Deck updated itself, once a month how the test restores went, and which games were added; each in a sentence that is whole, also on the other device.
4     A test restore that failed (the watcher's key "restore <folder>") is in the list of problems with the name of its game, and stays there when the watcher starts again.
5     The list of found new games is only kept to be quick: it does not go to the NAS with the settings. The notes of the test restores do.
6     One question "is something open?" for all: the monthly proof, newdevice, the look for new games and the Deck's update. A launch, a game of Steam, an emulator, a program of Games.json, and a list of
      programs that cannot be read: each says yes to all four. Our own menu, which Steam started: no for a look, yes for an update (its files would be replaced under it).
7     A save of many files does not ask that question for each file; it still stops when a game is started.
8     newdevice with a linked game (emulator and recomp). Both saves on the NAS are the same: all is fetched, nothing waits.
9     The linked programs here hold two different saves already (both were started anew): the list says so instead of "every save is here", the choice is offered, nothing is fetched over them or sent before."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from linked_lab import *
def book(tag, plat, games=1, **settings):
    """A device with its own program folder and a NAS, without anything of a linked game."""
    base = w / tag; d = base / "prog"; shutil.copytree(progdir, d); (base / "nas" / "_GameSaveManager" / "settings").mkdir(parents=True); (base / "local").mkdir(); key = "" if plat == "Windows" else plat; q = "PC" if plat == "Windows" else "Deck"
    (d / "Games.json").write_text(json.dumps({"Settings": {"SharedConfig": False, "KeepInStep": False, "SwitchUnify": False, "DeviceNames": {plat: q}, "BackupRoots": {plat: fwd(base / "nas")}, "FallbackRoots": {plat: fwd(base / "local")}, **settings},
                                              "Games": [{"Name": f"Tale: {n}", "Process": f"tale{n}", "Source" + key: fwd(base / "live" / str(n))} for n in range(games)]}))
    sm = load(d, "tj" + tag); quiet(sm); sys.modules["savemanager"] = sm
    for name in ("pcwatch", "solving", "healthcheck", "selfupdate", "newgames", "newdevice", "otherdevices", "sendwaiting", "steamsetup", "instep", "moved"): sys.modules.pop(name, None)
    sys.path[:] = [p for p in sys.path if not (Path(p) / "savemanager.py").is_file()]; sys.path.insert(0, str(d)); import pcwatch, solving, healthcheck, selfupdate, newgames
    return types.SimpleNamespace(sm=sm, d=d, base=base, me=q, plat=plat, config=lambda: sm.expand_games(sm.load_config(), plat), pcwatch=pcwatch, solving=solving, hc=healthcheck, su=selfupdate, ng=newgames)
def watcher(x, **more):
    y = x.pcwatch.Watcher(x.sm, x.plat, **{**dict(running=lambda: (set(), {1}), clock=time.time, command=lambda *a: 0, notice=lambda *a: None, helper=lambda *a: False, files=lambda: [], commands=lambda: list(GAMING)), **more})
    y.next_tell = y.next_fetch = y.next_listen = y.next_unseen = y.next_linked = 1e12; return y
def t1():
    x, y = book("onepc", "Windows"), book("onedeck", "SteamDeck"); sm = x.sm; keys = [sm.setting_key(i) for i in sm.SETTING_ITEMS]; new = ["HoldSmallerSave", "ProveRestores", "DeckSelfUpdate", "DeckSelfUpdateAfter", "FindNewGames"]; title = {k: i[0] for k, i in zip(keys, sm.SETTING_ITEMS)}
    files = ["otherdevices.py", "solving.py", "deckpanel.py", "newgames.py", "newdevice.py", "selfupdate.py"]; line = lambda z: [next((s for s in ("What happened", "Panel for", "New games found", "Set up this device") if l.startswith(s)), l) for l, _ in z.sm.tools_items(z.config(), z.plat)]
    after = lambda l: l[l.index("What happened"):]; pc, deck = after(line(x)), after(line(y)); begins = {k: title[k].split(":")[0] for k in new}
    return keys[keys.index(new[0]):][:5] == new and set(new) <= set(sm.KNOWN_SETTING_KEYS) and sm.PROGRAM_FILES[sm.PROGRAM_FILES.index(files[0]):][:6] == files and pc[:3] == ["What happened", "New games found", "Set up this device"] and deck[:4] == ["What happened", "Panel for", "New games found", "Set up this device"] \
        and begins["ProveRestores"] == "PC" and begins["DeckSelfUpdate"] == begins["DeckSelfUpdateAfter"] == "Deck", (keys[-6:], sm.PROGRAM_FILES[-7:], pc, deck, begins)
check("1 the order of settings, files and menu lines", t1)
def t2():
    x = book("two", "SteamDeck"); x.pcwatch.watch_on = lambda *a: True; out = {}
    for new in (False, True):
        y, did = watcher(x, auto=True), []; y.next_games = 0; y.look_for_games = lambda now: did.append("games"); y.new_version = lambda now: did.append("update") or new; solved = y.solved
        y.solved = lambda key: did.append(key) or solved(key); out[new] = (y.every_minute(time.time()), did[did.index("games"):], y.again)
    return out == {False: (True, ["games", "update", "watcher"], False), True: (False, ["games", "update"], True)}, out
check("2 the order of a round of the watcher", t2)
def t3():
    x = book("three", "SteamDeck"); sm = x.sm; y = watcher(x); sm.write_upgrade_note("trial", version=sm.__version__, kept="v1", starts=0); x.su.proved(y); lines = lambda: [e["line"].split("  ", 1)[1] for e in sm.what_happened(x.config(), x.plat)]; one = lines(); x.su.proved(y); same = lines() == one
    p = book("threepc", "Windows", games=3); note = {f"Tale {n}": e for n, e in enumerate(({"proved": "2999-01-01"}, {"unproved": "1 of 2"}, {"untried": "too big (1 GB)"}))}; f = p.hc.checked_file(p.sm, "PC"); f.parent.mkdir(exist_ok=True); f.write_text(json.dumps({k: dict(e, when="2999-01-01") for k, e in note.items()}))
    p.hc.once_a_month(p.sm, "PC", {}); none = p.sm.load_events("PC"); (p.d / "State" / "PC-proof.json").write_text('{"month": "2020-01"}'); p.hc.once_a_month(p.sm, "PC", {}); p.hc.once_a_month(p.sm, "PC", {}); two = [e["line"].split("  ", 1)[1] for e in p.sm.what_happened(p.config(), "Windows")]
    pick = {"name": "Tale: 9", "key": "k", "fields": {"Source": fwd(p.base / "live" / "9")}, "sure": True}; save_ = p.base / "live" / "9" / "a.sav"; save_.parent.mkdir(parents=True); save_.write_text("x"); done = types.SimpleNamespace(done=["Tale: 9"])
    p.ng.change_for = lambda *a: type("C", (), {"done": ["Tale: 9"], "__call__": lambda self, data: data["Games"].append({"Name": "Tale: 9", "Source": fwd(save_.parent)}) or True})(); p.ng.on_the_nas = lambda *a: {"Tale: 9": None}; hush(p.ng.add, p.sm, p.config(), "Windows", [pick]); three = [e["line"].split("  ", 1)[1] for e in p.sm.what_happened(p.config(), "Windows")]
    far = p.sm.event_line({"when": "2026-12-24T10:00:00", "what": "updated", "game": "", "by": "", "text": sm.load_events("Deck")[0]["text"], "device": "Deck"}, here="PC")
    return one == [f"Game Save Manager was updated to {sm.__version__} by itself"] and same and none == [] and two == ["1 of 3 backups were put back in a test folder and were right, 1 not; 1 not tried"] and "Tale: 9: added to your games" in three and far.endswith(f"Deck: Game Save Manager was updated to {sm.__version__} by itself"), (one, same, none, two, three, far)
check("3 What happened: updated, test restores, added games", t3)
def t4():
    x = book("four", "Windows"); y = watcher(x); y.problem("restore " + x.sm.safe_name("Tale: 0"), "A test restore of Tale: 0 did not give the same files."); import otherdevices; mine = [e for e in otherdevices.own_problems(x.sm, x.config(), x.plat) if e["key"].startswith("restore ")]; again = watcher(x); return len(mine) == 1 and mine[0]["game"] == "Tale: 0" and "test restore" in mine[0]["text"] and any(k.startswith("restore ") for k in again.troubles), (mine, again.troubles)
check("4 a failed test restore has its game in the list of problems", t4)
def t5():
    x = book("five", "Windows"); (x.d / "State").mkdir(exist_ok=True); [(x.d / "State" / f"PC-{n}.json").write_text("{}") for n in ("newgames", "checked", "proof")]; target = x.sm.backup_settings_to_nas(x.config()["Settings"], x.plat); names = sorted(p.name for p in (target / "State").iterdir()) if target else None
    return names is not None and "PC-newgames.json" not in names and {"PC-checked.json", "PC-proof.json"} <= set(names), names
check("5 the list of new games stays here", t5)
def t6():
    out = {}; me = [(os.getpid(), ["python3", "/x/savemanager.py", "pcwatch", "--auto"])]; steam = ["/home/deck/.steam/reaper", "SteamLaunch", "AppId=5", "--"]
    cases = {"nothing": [], "a game of Steam": [(90, [*steam, "/games/other"])], "an emulator": [(90, ["/opt/pcsx2-qt"])], "a known program": [(90, ["/home/deck/tale0"])], "our menu": [(90, [*steam, "/x/GameSaveManager.sh"])], "unreadable": None, "a launch": [(4242, ["python3", "/x/savemanager.py", "launch", "Tale"])]}
    for tag, lines in cases.items():
        x = book("six" + tag.replace(" ", ""), "SteamDeck"); commands = (lambda: 1 / 0) if lines is None else (lambda: GAMING + me + lines); x.pcwatch.proc_commands = lambda *a: commands(); (x.d / "State").mkdir(exist_ok=True)
        if tag == "a launch": (x.d / "State" / "Deck-launch-Tale.lock").write_text("4242")
        asked = []; y = watcher(x, commands=commands, command=lambda *a: asked.append(a) or 1); x.ng.due = lambda *a: True; y.look_for_games(time.time())
        out[tag] = (bool(x.hc.a_game_is_open(x.sm, x.config(), x.plat)()), not asked, bool(x.su.at_work(x.sm, x.config(), x.plat, commands, {os.getpid()})))
    p = book("sixpc", "Windows"); names = {"tale0"}; p.pcwatch.running_programs = lambda: (names, {1}); known = p.hc.a_game_is_open(p.sm, p.config(), "Windows")(); names = {"other"}; other = p.hc.a_game_is_open(p.sm, p.config(), "Windows")()
    return all(v == {"nothing": (False, False, False), "our menu": (False, False, True)}.get(k, (True, True, True)) for k, v in out.items()) and known == "tale0" and other is None, (out, known, other)
check("6 one question for what is open", t6)
def t7():
    x = book("seven", "Windows"); live = x.base / "live" / "0"; live.mkdir(parents=True); [(live / f"{n}.sav").write_text(str(n)) for n in range(400)]; g = x.config()["Games"][0]; hush(x.sm.backup_one_game, g, x.config()["Settings"], x.plat, x.base / "nas", "PC", False, False); folder = x.sm.game_dir(x.base / "nas", g["Name"]); asked = []
    whole = x.hc.prove(x.sm, folder, g, opened=lambda: asked.append(1)); many = len(asked); asked.clear(); cut = x.hc.prove(x.sm, folder, g, opened=lambda: asked.append(1) or ("tale0" if len(asked) > 20 else None)); return whole == ("right", "") and 20 < many < 120 and cut[0] == "unsure" and "tale0" in cut[1], (whole, many, cut)
check("7 a save of many files", t7)
def lost(l, d):
    """This device has a new disk; its settings are here again, nothing else is."""
    name = d.name; [h.close() for g in (d.sm.log, d.sm.flog, d.sm.plog) for h in list(g.handlers)]; [shutil.rmtree(p) for p in (d.dir, l.base / f"local{name}", l.base / name)]
    new = Device(l, name, d.plat); l.pc = new; return new
def wizard(d, answers):
    [sys.modules.pop(m, None) for m in ("newdevice", "healthcheck", "steamsetup", "moved", "solving", "pcwatch", "sendwaiting")]; d.instep; import newdevice, healthcheck, steamsetup, pcwatch
    pcwatch.startup_link = lambda: w / "none"; healthcheck.a_game_is_open = lambda *a: lambda: None; steamsetup.shortcut_files = lambda *a: []; asked, out = [], io.StringIO(); d.sm.nas_writable, d.sm.clock_skew = lambda p: True, lambda p: 0
    def ask(q=""): asked.append(q.strip()); return next((v for k, v in answers.items() if k in q), "")
    d.sm.ask = ask
    with contextlib.redirect_stdout(out): code = newdevice.run(d.sm, d.conf(), d.plat, ns(nas=None, check=False))
    d.sm.ask = lambda *a: ""; return code, out.getvalue(), asked
def t8():
    l = Lab("eight"); l.pc.session("lichii", "emu", "one"); l.quiet_time(600); before = l.same("one"); d = lost(l, l.pc); code, said, _ = wizard(d, {"Fetch the saves": "y"}); now = d.both(), d.waits(); l.quiet_time(900)
    return before and code == 0 and now == (["one", "one"], {}) and "every save of the NAS that belongs here is here" in said and l.same("one"), (before, code, now, said[-700:], l.now())
check("8 newdevice with a linked game", t8)
def t9():
    l = Lab("nine"); l.pc.session("lichii", "emu", "one"); l.quiet_time(600); d = lost(l, l.pc); d.play("port", "new"); d.play("emu", "other"); hush(d.sm.step_now, d.conf()["Settings"], d.plat, "x"); waits = list(d.waits()); code, said, asked = wizard(d, {"Fetch the saves": "y"}); kept = d.both(), l.now()["nas"]
    code2, said2, asked2 = wizard(d, {"Fetch the saves": "y", "Look at them now": "y", "Which one goes": "1"}); then = d.both(), l.now()["nas"], l.kept("new"), l.kept("other"); return waits == ["Alpha"] and code == 0 and "hold different saves" in said and "every save of the NAS that belongs here is here" not in said and any("NEEDS YOU" in q and "Alpha" in q for q in asked) and kept == (["other", "new"], ["one", "one"]) \
        and code2 == 0 and any("Which one goes" in q for q in asked2) and then == (["other", "other"], ["one", "one"], True, True), (waits, code, said[-900:], asked, kept, code2, said2[-900:], asked2, then)
check("9 newdevice when the linked programs hold different saves", t9)
finish()
