"""15.9.14 checks (TODO 336): saves that are kept the same in two programs of one device. What and why (made-up devices, saves and NAS in a temporary folder):
found by random days with linked copies (StepGroups) and with two Switch emulators (tools/random_days, options steps and switch).
1-3   You restore a version by hand while the linked program holds a newer save: that save took the place of the restored one at once. Now the restored
      one goes to both, what the other held is kept in Backups/Keep in step, and the next look at them changes nothing.
4-5   The same while the linked program is open: nothing is copied into an open program, and later you are asked; no copy wins by itself.
6     Undo the last restore: the save from before is back in both.
7-8   A fetch while the linked program has newer work: that work is this device's save then. The backup was noted as "a part of the NAS copy", so it never
      went up and nothing said so. Now Sync all sends it, and the copy that was on the NAS stays in Versions.
9     An ordinary fetch still reaches the linked program.
10    Two Switch emulators after "keep this device's save": Sync all sent it, but the other emulator kept its old save. Now both have it.
11    Emulators that are kept apart (SwitchUnifyHold) stay apart.
12    A power cut left half a copy (.gsm-part, dated now) in one emulator's folder: that old save counted as the newest one. Now it does not."""
import argparse, contextlib, io, json, os, shutil, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work); w = Path(work).resolve(); nas = w / "nas"; nas.mkdir(); res = []; D = {}
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {' / '.join(str(detail).split(chr(10)))[:500]}")
def check(name, test):
    try: report(name, *test())
    except Exception as error: report(name, False, f"{type(error).__name__}: {error}")
os.environ["GSM_GAME_LISTS"] = os.environ["GSM_SWITCH_GAMES"] = os.pathsep
fwd = lambda p: str(p).replace("\\", "/")
LINKED, SWITCH = ["Alpha", "Bravo", "Charlie", "Delta"], ["Echo", "Foxtrot", "Golf"]
first = lambda dev, g: w / f"first{dev}" / g / "save"
second = lambda dev, g: w / f"second{dev}" / g / "save"
title = lambda g: f"01000000000{SWITCH.index(g)}A000"
for dev, plat in (("PC", "Windows"), ("Deck", "SteamDeck")):
    d = w / dev; shutil.copytree(progdir, d); (w / f"local{dev}").mkdir(); key = "" if plat == "Windows" else plat
    for g in LINKED + SWITCH: first(dev, g).parent.mkdir(parents=True); second(dev, g).parent.mkdir(parents=True)
    groups = [{"Name": g, "Copies": [{"Name": "First", "Path" + key: fwd(first(dev, g)), "Process": ["fzfirst"]}, {"Name": "Second", "Path" + key: fwd(second(dev, g)), "Process": ["fzsecond"]}]} for g in LINKED]
    games = [{"Name": g, "Source" + key: fwd(first(dev, g))} for g in LINKED]
    games += [{"Name": g, "Source" + key: fwd(first(dev, g)), "SwitchTitleID": title(g), "SwitchCopies": [{"path": fwd(second(dev, g)), "emulator": "Second"}]} for g in SWITCH]
    conf = {"Settings": {"SharedConfig": False, "DeviceName": dev, "BackupRoots": {plat: fwd(nas)}, "FallbackRoots": {plat: fwd(w / f"local{dev}")}, "StepGroups": groups, "SwitchUnifyHold": [title("Foxtrot")]}, "Games": games}
    (d / "Games.json").write_text(json.dumps(conf)); sm = load(d, "tlink" + dev); quiet(sm); sm.make_windows_shortcut = lambda *a: None
    sm.running = set(); sm.process_running_any = lambda names, sm=sm: bool(set(names) & sm.running); D[dev] = (sm, plat, conf["Settings"])
sys.path.insert(0, str(w / "PC")); import instep
def hush(f, *a, **k):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out): return f(*a, **k)
clock = [time.time() - 100000]
def play(folder, text):
    shutil.rmtree(folder, ignore_errors=True); clock[0] += 100
    for n in ("a.sav", "sub/b.sav"): (folder / n).parent.mkdir(parents=True, exist_ok=True); (folder / n).write_text(f"{text} {n}"); os.utime(folder / n, (clock[0],) * 2)
def rd(p):
    texts = {q.relative_to(p).as_posix(): q.read_text() for q in sorted(p.rglob("*")) if q.is_file() and not q.name.endswith(".gsm-part")} if p.exists() else {}
    words = {t.split()[0] for t in texts.values()}
    return words.pop() if len(words) == 1 and len(texts) == 2 else texts
both = lambda dev, g: (rd(first(dev, g)), rd(second(dev, g)))
def game(dev, g):
    sm, plat, _ = D[dev]; return sm.newest_switch_copy(next(x for x in sm.load_config()["Games"] if x["Name"] == g), plat)
def after(dev, g):
    sm, plat, st = D[dev]; sm.step_now(st, plat, "test"); return hush(sm.post_game_backup, game(dev, g), st, plat, dev)
def syncall(dev, g):
    sm, plat, _ = D[dev]; conf = sm.load_config(); conf["Games"] = [game(dev, x["Name"]) for x in conf["Games"]]
    hush(sm.cmd_syncall, argparse.Namespace(yes=True, only=g, skip="", preview=False), conf, plat); quiet(sm)
def step(dev, g): sm, plat, st = D[dev]; return next(what for group, what, _, _ in sm.step_now(st, plat, "test") if group["name"] == g)
def versions(root, g): folder = D["PC"][0].game_dir(root, g) / "Versions"; return [rd(v) for v in folder.iterdir()] if folder.is_dir() else []
on_nas = lambda g: rd(D["PC"][0].game_dir(nas, g) / "Current")
def restore(dev, g, word):
    sm, plat, st = D[dev]; folder = sm.game_dir(nas, g) / "Versions"; return hush(sm.restore_version, game(dev, g), next(v for v in folder.iterdir() if rd(v) == word), sm.load_config(), plat)
kept = lambda dev, g: [rd(p) for p in (D[dev][0].SCRIPT_DIR / "Backups" / "Keep in step" / g).iterdir()]
def history(g):
    """'one' and then 'two' on the PC, both sent: 'one' is a version, and both programs hold 'two'."""
    play(first("PC", g), "one"); after("PC", g); play(first("PC", g), "two"); after("PC", g); return both("PC", g) == ("two", "two") and on_nas(g) == "two"

def t1():
    ok = history("Alpha"); play(second("PC", "Alpha"), "newer"); said = restore("PC", "Alpha", "one"); return ok and both("PC", "Alpha") == ("one", "one"), (ok, said, both("PC", "Alpha"))
check("1 a version restored by hand stays, also when the linked program had a newer save", t1)
check("2 what the linked program held is kept", lambda: ("newer" in kept("PC", "Alpha"), kept("PC", "Alpha")))
check("3 the next look changes nothing", lambda: (step("PC", "Alpha") == "same" and both("PC", "Alpha") == ("one", "one"), both("PC", "Alpha")))
def t4():
    ok = history("Bravo"); play(second("PC", "Bravo"), "newer"); D["PC"][0].running.add("fzsecond"); restore("PC", "Bravo", "one"); D["PC"][0].running.clear(); return ok and both("PC", "Bravo") == ("one", "newer"), both("PC", "Bravo")
check("4 nothing is copied into a program that is open", t4)
check("5 and later you are asked, no copy wins by itself", lambda: (step("PC", "Bravo") == "ask" and both("PC", "Bravo") == ("one", "newer") and "Bravo" in instep.waiting(D["PC"][0], "PC"), both("PC", "Bravo")))
def t6():
    ok = history("Charlie"); restore("PC", "Charlie", "one"); mid = both("PC", "Charlie"); sm, plat, _ = D["PC"]
    hush(sm.undo_last_restore, game("PC", "Charlie"), sm.load_config(), plat, lambda *a: True); return ok and mid == ("one", "one") and both("PC", "Charlie") == ("two", "two"), (mid, both("PC", "Charlie"))
check("6 undo puts the save from before back in both", t6)
def t7():
    ok = history("Delta"); syncall("Deck", "Delta"); a = both("Deck", "Delta"); play(first("Deck", "Delta"), "deck"); after("Deck", "Delta"); syncall("PC", "Delta"); b = both("PC", "Delta")
    play(first("PC", "Delta"), "three"); play(second("PC", "Delta"), "four"); step("PC", "Delta")                      # two changed: you are asked
    sm, plat, st = D["PC"]; shutil.rmtree(first("PC", "Delta")); clock[0] += 50; shutil.copytree(sm.game_dir(nas, "Delta") / "Current", first("PC", "Delta"))      # First is as before
    play(first("Deck", "Delta"), "five"); after("Deck", "Delta"); instep_state = instep.load_state(sm, "PC"); instep_state["groups"]["Delta"]["digest"] = sm_digest = instep.look(sm, {"path": first("Deck", "Delta")}, [])["digest"]; instep.save_state(sm, "PC", instep_state)
    syncall("PC", "Delta"); c = both("PC", "Delta"); syncall("PC", "Delta"); syncall("PC", "Delta"); return ok and a == ("two", "two") and b == ("deck", "deck") and c == ("four", "four") and on_nas("Delta") == "four", (a, b, c, on_nas("Delta"))
check("7 newer work of the linked program goes to the NAS after a fetch", t7)
check("8 the copy that was there stays in Versions", lambda: ("five" in versions(nas, "Delta"), versions(nas, "Delta")))
def t9(): syncall("Deck", "Delta"); return both("Deck", "Delta") == ("four", "four"), both("Deck", "Delta")
check("9 an ordinary fetch reaches the linked program", t9)
def mine(g):
    sm, plat, st = D["PC"]; play(first("PC", g), "one"); after("PC", g); syncall("Deck", g); play(first("Deck", g), "deck"); after("Deck", g); play(first("PC", g), "pc"); syncall("PC", g); waits = g in sm.waiting_conflicts("PC")
    hush(sm.settle_one, game("PC", g), sm.load_config(), plat, lambda *a: "mine"); syncall("PC", g); syncall("PC", g); return waits and on_nas(g) == "pc"
check("10 after keep mine the other emulator has the save too", lambda: (mine("Echo") and both("PC", "Echo") == ("pc", "pc"), both("PC", "Echo")))
check("11 emulators that are kept apart stay apart", lambda: (mine("Foxtrot") and both("PC", "Foxtrot")[0] == "pc" and both("PC", "Foxtrot")[1] != "pc", both("PC", "Foxtrot")))
def t12():
    play(first("PC", "Golf"), "one"); after("PC", "Golf"); play(second("PC", "Golf"), "newer"); (first("PC", "Golf") / "a.sav.12ab34.gsm-part").write_text("half"); after("PC", "Golf")
    return both("PC", "Golf") == ("newer", "newer") and on_nas("Golf") == "newer", (both("PC", "Golf"), on_nas("Golf"))
check("12 half a copy left by a power cut never makes an old save the newest", t12)
print("\n".join(res))
