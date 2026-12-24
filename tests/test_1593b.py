"""15.9.3 checks. What and why: RESTORE A VERSION and UNDO THE LAST RESTORE in gaming mode put a save back and said nothing about the other
devices (TODO 329): the next backup then sent it or called it "older than the shared copy", depending on dates. The menu is worked with
controller keys on two made-up devices and one made-up NAS.
1     RESTORE, then YES: the restored save goes to the NAS at the next backup, the one that was there to Versions.
2-3   RESTORE, then B or NO: nothing is sent, the game waits in NEEDS YOU.
4     The version that is on the NAS already is restored: no question.
5-6   UNDO: the same question; B is no; YES sends it.
7     UNDO, then B at "Go ahead": nothing is changed.
8     The question is left in the normal menu (Ctrl+C): that is a no as well, the restored save is not sent.
11    LaunchHandsOver: the watcher has the note of a launch, but a virus scanner holds it for a moment. Launch could not read it and did the
      backup too (found by check 10 of test_1594 on a busy PC). It must look again: exactly one of the two does the work.
10    The version is the same as the save that is here (not sent yet): nothing is put back, nothing is asked, the save is sent as always.
9     B at "RESTORE THE VERSION ...?": nothing is restored."""
import argparse, contextlib, io, json, os, shutil, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work); w = Path(work); nas = w / "nas"; nas.mkdir(); res = []; D = {}
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {' / '.join(str(detail).split(chr(10)))[:600]}")
os.environ["GSM_GAME_LISTS"] = os.environ["GSM_SWITCH_GAMES"] = os.pathsep
fwd = lambda p: str(p).replace("\\", "/")
tick = [0]
def stamp(author=None): tick[0] += 1; return time.strftime("%Y-%m-%d__%H-%M-%S", time.localtime(time.time() - 9000 + tick[0])) + "__" + (author or "x")
NAMES = ["Alpha", "Bravo", "Charlie", "Delta", "Echo", "Foxtrot", "Golf", "Hotel", "India", "Juliett"]
for dev, plat in (("Deck", "SteamDeck"), ("PC", "Windows")):
    d = w / dev; shutil.copytree(progdir, d); (w / f"local{dev}").mkdir()
    (d / "Games.json").write_text(json.dumps({"Settings": {"SharedConfig": False, "DeviceName": dev, "KeepInStep": False, "BackupRoots": {plat: fwd(nas)}, "FallbackRoots": {plat: fwd(w / f"local{dev}")}},
        "Games": [{"Name": n, "Source": fwd(w / "savePC" / n), "SourceSteamDeck": fwd(w / "saveDeck" / n)} for n in NAMES]}))
    sm = load(d, "t1593b" + dev); quiet(sm); sm.make_stamp = stamp; sm.make_windows_shortcut = lambda *a: None; c = sm.load_config(); D[dev] = (sm, plat, c, c["Settings"], {g["Name"]: g for g in c["Games"]})
def hush(f, *a, **k):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out): value = f(*a, **k)
    return value, out.getvalue()
clock = [time.time() - 100000]
# 16.0: a restore in gaming mode asks first whether a game is open (solving.something_runs). This Deck's list of programs is made up: only Steam's own screen runs
sys.path.insert(0, str(w / "Deck")); import pcwatch; pcwatch.proc_commands = lambda proc="/proc": [(5, ["/usr/bin/gamescope-wl", "--steam"])]
one = lambda p: (p / "slot.sav").read_text() if (p / "slot.sav").is_file() else None
cur = lambda g: one(nas / g / "Current")
live = lambda g: one(w / "saveDeck" / g)
kept = lambda g: [one(v) for v in (nas / g / "Versions").iterdir()] if (nas / g / "Versions").is_dir() else []
waits = lambda g: g in D["Deck"][0].waiting_conflicts("Deck")
def played(dev, g, text=None):
    s, plat, c, st, G = D[dev]
    if text: p = w / f"save{dev}" / g / "slot.sav"; p.parent.mkdir(parents=True, exist_ok=True); clock[0] += 100; p.write_text(text); os.utime(p, (clock[0],) * 2)
    time.sleep(0.02); return hush(s.post_game_backup, G[g], st, plat, dev)[0]
def three(g):
    """The Deck saves "first" and "second", the PC goes on to "third" and the Deck gets it."""
    s, plat, c, st, G = D["Deck"]; played("Deck", g, "first"); played("Deck", g, "second")
    hush(D["PC"][0].pre_launch_check, G[g], D["PC"][3], "Windows", "PC"); played("PC", g, "third"); hush(s.pre_launch_check, G[g], st, plat, "Deck")
def menu(g, *keys):
    """Gaming mode on the Deck: GAMES > ALL GAMES > the game > these keys, then B until it ends. A question nobody expects ends the test."""
    s, plat, c, st, G = D["Deck"]; real, s.input = getattr(s, "input", None), lambda p="": (_ for _ in ()).throw(EOFError())
    try: return hush(s.big_menu, c, plat, keys=["pick:GAMES  >", "pick:ALL GAMES", f"pick:{g}", *keys])[1]
    finally: del s.input
def row(g, text):
    """How many times "down" from the newest save in the list to the one that holds this text. 16.0: the list is timeline, by when it was played, with the one on the NAS in it."""
    s, plat, c, st, G = D["Deck"]; found = [r for r in s.timeline(G[g], c, plat) if r["kind"] != "now"]
    return ["down"] * next(n for n, r in enumerate(found) if one(Path(r["path"])) == text) + ["select"]
ASKED = "on your other devices too?"
restore = lambda g, text, *keys: menu(g, "pick:RESTORE A VERSION", *row(g, text), "pick:YES", *keys)

three("Alpha"); start = (cur("Alpha"), live("Alpha")); out = restore("Alpha", "first", "pick:YES"); now = live("Alpha"); how = played("Deck", "Alpha")
report("1 RESTORE and YES: asked once, sent at the next backup, the NAS's save is in Versions", start == ("third",) * 2 and now == "first" and ASKED in out and cur("Alpha") == "first" and "third" in kept("Alpha"), (start, now, how, cur("Alpha"), out[-300:]))
three("Bravo"); out = restore("Bravo", "first", "back"); held = waits("Bravo"); how = played("Deck", "Bravo")
report("2 RESTORE and B: it stays here, nothing is sent, it waits in NEEDS YOU", live("Bravo") == "first" and ASKED in out and "NEEDS YOU" in out and held and waits("Bravo") and cur("Bravo") == "third", (held, how, cur("Bravo"), out[-300:]))
three("Charlie"); out = restore("Charlie", "first", "select"); held = waits("Charlie"); played("Deck", "Charlie")
report("3 RESTORE and A at once: it stands on NO", live("Charlie") == "first" and ASKED in out and held and cur("Charlie") == "third", (held, cur("Charlie"), out[-300:]))
three("Delta"); played("PC", "Delta", "fourth"); s, plat, c, st, G = D["Deck"]; hush(s.pre_launch_check, G["Delta"], st, plat, "Deck"); out = restore("Delta", "third", "pick:YES"); played("Deck", "Delta"); mid = cur("Delta"); out = restore("Delta", "fourth", "pick:YES"); played("Deck", "Delta"); played("PC", "Delta"); menu("Delta", "pick:RESTORE A VERSION", *row("Delta", "first"), "pick:YES", "back"); out = menu("Delta", "pick:UNDO THE LAST", "pick:YES", "back")
report("4 the save that comes back is the one on the NAS: no question, nothing waits", mid == "third" and live("Delta") == cur("Delta") == "fourth" and ASKED not in out and "that is on the NAS" in out and not waits("Delta"), (mid, live("Delta"), cur("Delta"), out[-400:]))
def unsent(g): three(g); played_text(g, "work not sent"); restore(g, "first")
def played_text(g, text): p = w / "saveDeck" / g / "slot.sav"; clock[0] += 100; p.write_text(text); os.utime(p, (clock[0],) * 2)
unsent("Echo"); mid = live("Echo"); out = menu("Echo", "pick:UNDO THE LAST", "pick:YES", "back"); held = waits("Echo"); played("Deck", "Echo")
report("5 UNDO and B: the save is back, stays here and waits in NEEDS YOU", mid == "first" and live("Echo") == "work not sent" and ASKED in out and held and cur("Echo") == "third", (mid, live("Echo"), held, cur("Echo"), out[-300:]))
unsent("Foxtrot"); out = menu("Foxtrot", "pick:UNDO THE LAST", "pick:YES", "pick:YES"); how = played("Deck", "Foxtrot")
report("6 UNDO and YES: it goes to the NAS, the save there to Versions", live("Foxtrot") == cur("Foxtrot") == "work not sent" and "third" in kept("Foxtrot") and not waits("Foxtrot"), (how, live("Foxtrot"), cur("Foxtrot"), out[-300:]))
unsent("Golf"); out = menu("Golf", "pick:UNDO THE LAST", "back")
report("7 UNDO and B at the first question: nothing is changed", live("Golf") == "first" and "Nothing changed" in out and ASKED not in out, (live("Golf"), out[-300:]))
three("Hotel"); s, plat, c, st, G = D["Deck"]; path = next(r["path"] for _, r in s.collect_versions(G["Hotel"], st, plat) if one(Path(r["path"])) == "first"); hush(s.restore_version, G["Hotel"], path, c, plat); real = s.ask
def gone(prompt): raise KeyboardInterrupt
s.ask = gone
try: hush(s.choose_after_restore, G["Hotel"], st, plat, "Deck")
except KeyboardInterrupt: pass
finally: s.ask = real
held = waits("Hotel"); how = played("Deck", "Hotel")
report("8 the question is left with Ctrl+C: a no, the game waits in NEEDS YOU", held and cur("Hotel") == "third", (held, how, cur("Hotel")))
three("India"); out = menu("India", "pick:RESTORE A VERSION", *row("India", "first"), "back")
report("9 B before the restore: nothing is restored", live("India") == cur("India") == "third" and ASKED not in out, (live("India"), out[-200:]))
three("Juliett"); played_text("Juliett", "first"); out = restore("Juliett", "first", "back"); held = waits("Juliett"); how = played("Deck", "Juliett")
report("10 the version is the save that is here: no question, and it is sent as always", "Nothing was changed" in out and ASKED not in out and not held and cur("Juliett") == "first", (held, how, cur("Juliett"), out[-200:]))
one_lock = D["PC"][0].SCRIPT_DIR / "State" / "PC-launch-Race.lock"; one_lock.parent.mkdir(exist_ok=True); s = D["PC"][0]; taken = s.handed_note(one_lock, True); real, tries = s.read_note, []
s.write_json_atomic(taken, {"pid": os.getpid(), "game": "Race", "started": "x", "closed": "x", "at": 1}); s.read_note = lambda path: real(path) if tries else tries.append(1)
got = s.take_back(one_lock); s.read_note = real; taken.unlink(); none = s.take_back(one_lock)
report("11 the watcher's note cannot be read for a moment: launch does not do the work as well", got is False and none is True, (got, none))
print("\n".join(res))
