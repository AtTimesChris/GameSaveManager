"""15.9.23 checks: the save folder of an entry changes (a moved game, Edit, or Games.json by hand). What and why (made-up devices, saves and NAS in a temporary folder):
the game is moved on the PC; Sync all finds the old folder gone and fetches the Deck's newer save into it, made anew. Then the entry is pointed at the new place, where
the PC's older save still is. The program compared it with the save it had just fetched, called it "changed here", and sent the older save over the Deck's newer one.
1-3   Then it is not sent, whichever way comes first: Sync all, the backup after a game, plain Sync after a local backup. It waits in NEEDS YOU, both saves are kept.
4     "Keep this device's save" sends it, and it is not asked again when you play on. 5 "Use the save on the NAS" puts that one in the new place; playing on is sent as usual.
6     A new place that holds a save that was backed up before and replaced since (an old copy of the folder): the same.
7     An ordinary move: the folder with the save went along, you play on: sent without a question.
8     Moved and played before anything was fetched: sent without a question.
9     The two emulators of a Switch game take turns as the place of the save: never a question.
10    (15.9.27) The same as 1 on a device that only ever fetched this game, so that it has no backup of its own: found by the random days (seed 6831)."""
import argparse, contextlib, io, json, os, shutil, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh, next_second
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work); w = Path(work).resolve(); nas = w / "nas"; nas.mkdir(); res = []; D = {}
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {' / '.join(str(detail).split(chr(10)))[:500]}")
def check(name, test):
    try: report(name, *test())
    except Exception as error: report(name, False, f"{type(error).__name__}: {error}")
os.environ["GSM_GAME_LISTS"] = os.environ["GSM_SWITCH_GAMES"] = os.pathsep
fwd = lambda p: str(p).replace("\\", "/"); NAMES = ["All", "After", "Sync", "Nas", "Copy", "Plain", "Early", "Emus", "Never"]
for dev, plat in (("PC", "Windows"), ("Deck", "SteamDeck")):
    d = w / dev; shutil.copytree(progdir, d); (w / f"local{dev}").mkdir(); key = "Source" + ("" if plat == "Windows" else plat)
    book = {"Settings": {"SharedConfig": False, "DeviceName": dev, "KeepInStep": False, "ConflictPolicy": "Ask", "BackupRoots": {plat: fwd(nas)}, "FallbackRoots": {plat: fwd(w / f"local{dev}")}}, "Games": [{"Name": n, key: fwd(w / f"save{dev}" / n)} for n in NAMES]}
    if dev == "PC": book["Games"][7].update(SwitchTitleID="0100000000FA2000", SwitchCopies=[{"path": fwd(w / "savePC" / "Emus second"), "emulator": "Second"}])
    (d / "Games.json").write_text(json.dumps(book)); s = load(d, "tplace" + dev); quiet(s); s.make_windows_shortcut = lambda *a: None; D[dev] = (s, plat)
sm, P = D["PC"]; clock = [time.time() - 90000]
def hush(f, *a, **k):
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()): return f(*a, **k)
def write(folder, text):
    clock[0] += 100
    for f in ("a.sav", "b.sav"): p = Path(folder) / f; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(f"{text} {f}"); os.utime(p, (clock[0],) * 2)
conf = lambda dev="PC": D[dev][0].load_config(); game = lambda n, dev="PC": D[dev][0].newest_switch_copy(next(g for g in conf(dev)["Games"] if g["Name"] == n), D[dev][1])
place = lambda n, dev="PC": Path(game(n, dev)["Source" if dev == "PC" else "SourceSteamDeck"])
def play(dev, n, text): write(place(n, dev), text)
word = lambda p: (lambda x: x.pop() if len(x) == 1 else sorted(x))({q.read_text().split()[0] for q in Path(p).rglob("*.sav")} if Path(p).exists() else set())
on_nas = lambda n: word(nas / n / "Current"); live = lambda n, dev="PC": word(place(n, dev)); waits = lambda n: n in sm.waiting_conflicts("PC")
everywhere = lambda n: [word(v) for r in (nas, w / "localPC") for v in ([r / n / "Current"] + (list((r / n / "Versions").iterdir()) if (r / n / "Versions").is_dir() else []))]
def after(dev, n): s, p = D[dev]; next_second(); return hush(s.post_game_backup, game(n, dev), conf(dev)["Settings"], p, dev)
def syncall(dev, n): s, p = D[dev]; c = conf(dev); c["Games"] = [game(g["Name"], dev) for g in c["Games"]]; hush(s.cmd_syncall, argparse.Namespace(yes=True, only=n, skip="", preview=False), c, p); quiet(s)
def sync(): hush(sm.cmd_sync, argparse.Namespace(), conf(), P); quiet(sm)
def point(n, folder):
    """As Edit, moved --fix, or you in Games.json."""
    f = sm.SCRIPT_DIR / "Games.json"; b = json.loads(f.read_text()); next(g for g in b["Games"] if g["Name"] == n)["Source"] = fwd(folder); f.write_text(json.dumps(b))
def moved(n):
    """'one' on the PC, its folder moved; the Deck's 'two' was fetched into the old place, made anew; then the entry points at the new place with 'one'."""
    play("PC", n, "one"); after("PC", n); syncall("Deck", n); new = w / "moved" / n; new.parent.mkdir(exist_ok=True); place(n).rename(new); play("Deck", n, "two"); after("Deck", n); syncall("PC", n)
    ok = live(n) == "two" == on_nas(n); point(n, new); return ok and live(n) == "one"
stays = lambda n: (on_nas(n) == "two" and waits(n) and live(n) == "one" and {"one", "two"} <= set(map(str, everywhere(n))), (on_nas(n), sm.load_conflicts("PC").get(n), live(n), everywhere(n)))
def t1(): ok = moved("All"); syncall("PC", "All"); a = stays("All"); syncall("PC", "All"); b = stays("All"); return ok and a[0] and b[0], (ok, a, b)
check("1 Sync all does not send the older save of the new place", t1)
def t2(): ok = moved("After"); after("PC", "After"); a = stays("After"); sync(); b = stays("After"); return ok and a[0] and b[0], (ok, a, b)
check("2 nor does the backup after a game", t2)
def t3(): ok = moved("Sync"); hush(sm.backup_game, game("Sync"), conf()["Settings"], P, w / "localPC", "PC", False, True); sync(); a = stays("Sync"); return ok and a[0], a
check("3 nor plain Sync after a local backup", t3)
def settle(n, pick): return hush(sm.settle_one, game(n), conf(), P, lambda *a: pick)
def t4(): settle("All", "mine"); syncall("PC", "All"); a = on_nas("All"), waits("All"); play("PC", "All", "three"); r = after("PC", "All"); return a == ("one", False) and on_nas("All") == "three" and not waits("All"), (a, r, on_nas("All"))
check("4 kept by you: sent, and playing on asks nothing", t4)
def t5(): settle("After", "nas"); a = live("After"), waits("After"); play("PC", "After", "three"); r = after("PC", "After"); return a == ("two", False) and on_nas("After") == "three" and not waits("After"), (a, r, on_nas("After"))
check("5 the save of the NAS: in the new place, and playing on is sent", t5)
def t6():
    n = "Copy"; play("PC", n, "one"); after("PC", n); old = w / "copies" / n; shutil.copytree(place(n), old); play("PC", n, "two"); after("PC", n); point(n, old); syncall("PC", n); return stays(n)
check("6 an old copy of the folder", t6)
def t7(): n = "Plain"; play("PC", n, "one"); after("PC", n); new = w / "moved" / n; place(n).rename(new); point(n, new); syncall("PC", n); a = waits(n); play("PC", n, "two"); r = after("PC", n); return not a and on_nas(n) == "two" and not waits(n), (a, r)
check("7 an ordinary move asks nothing", t7)
def t8(): n = "Early"; play("PC", n, "one"); after("PC", n); syncall("Deck", n); play("Deck", n, "two"); after("Deck", n); syncall("PC", n); new = w / "moved" / n; place(n).rename(new); write(new, "three"); point(n, new); syncall("PC", n); return on_nas(n) == "three" and not waits(n), (on_nas(n), sm.load_conflicts("PC").get(n))
check("8 moved with a fetched save and played on: sent", t8)
def t9():
    seen = []
    for k, folder in enumerate(("Emus", "Emus second", "Emus")): write(w / "savePC" / folder, f"n{k}"); after("PC", "Emus"); seen.append((on_nas("Emus"), waits("Emus")))
    return seen == [("n0", False), ("n1", False), ("n2", False)], seen
check("9 two emulators in turn ask nothing", t9)
def t10():
    n = "Never"; play("Deck", n, "one"); after("Deck", n); syncall("PC", n); none = not (w / "localPC" / n).exists(); new = w / "moved" / n; new.parent.mkdir(exist_ok=True); place(n).rename(new)
    play("Deck", n, "two"); after("Deck", n); syncall("PC", n); ok = live(n) == "two"; write(new, "three"); point(n, new); syncall("PC", n); return none and ok and on_nas(n) == "two" and waits(n) and live(n) == "three", (none, ok, on_nas(n), live(n), sm.load_conflicts("PC").get(n))
check("10 a device that has no backup of its own", t10)
print("\n".join(res))
