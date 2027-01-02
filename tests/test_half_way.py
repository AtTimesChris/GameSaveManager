"""15.9.18 checks (TODO 337): a power cut in the middle of putting a fetched or restored save in place. What and why (made-up devices, saves and NAS in a temporary folder):
all files of it are on this device first (15.9.5), then they are renamed into place one by one and the extra ones removed. A cut between two of them left a save
that is part old, part new; a game could start with that. Found by random days. The cut is played by stopping the program without its tidying up.
1     Cut after each of the files in turn, and before the extra file is removed: the next start makes the save whole, as it is on the NAS; no note, no folder left.
2     The save from before is still in Versions, and the next Sync all has nothing to do and asks nothing.
3     You played after the cut: nothing of it is replaced; the note and the folder go.
4     The files on their way are gone: left as it is, nothing is removed.
5     Another program is putting the files in place at this moment: left alone.
6     A restore by hand that was cut off is finished, and waits for your choice about the other devices: it is not sent by itself.
7     A fetch that ends normally, and one that ends with an error, leave no note.
8     A note that cannot be read stops nothing, and nothing is done without a note.
9     The program itself does it at its start, also before 'launch'.
10    (16.9, found by random days 469, 439 and 1434) Between the cut and the next start the game got another save folder, and you played there. The fetch is finished in the old folder, but the save in
      the new one did not come from it: it was noted as a part of the NAS copy and never sent nor asked about. Another device's save on the NAS: you are asked, whether the cut was before or after the
      local backup followed. This device's own save on the NAS: the newer one is sent."""
import argparse, contextlib, io, json, os, shutil, subprocess, sys, time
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
fwd = lambda p: str(p).replace("\\", "/"); NAMES = ["Cut0", "Cut1", "Cut2", "Cut3", "Played", "Gone", "Busy", "Hand", "Fine", "Error", "Start", "Moved", "Moved late", "Moved own"]
MINE = "Windows" if sys.platform.startswith("win") else "Linux"             # 9 starts the real program: its own platform
for dev, plat in (("PC", MINE), ("Deck", "SteamDeck")):
    d = w / dev; shutil.copytree(progdir, d); (w / f"local{dev}").mkdir(); key = "Source" + ("" if plat == "Windows" else plat)
    (d / "Games.json").write_text(json.dumps({"Settings": {"SharedConfig": False, "DeviceName": dev, "KeepInStep": False, "BackupRoots": {plat: fwd(nas)}, "FallbackRoots": {plat: fwd(w / f"local{dev}")}}, "Games": [{"Name": n, key: fwd(w / f"save{dev}" / n)} for n in NAMES]}))
    s = load(d, "thalf" + dev); quiet(s); s.make_windows_shortcut = lambda *a: None; D[dev] = (s, plat)
sm, P = D["PC"]; clock = [time.time() - 90000]
class Cut(BaseException): pass
def hush(f, *a, **k):
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()): return f(*a, **k)
def play(dev, n, text, names=("a.sav", "b.sav", "sub/c.sav")):
    clock[0] += 100; p = w / f"save{dev}" / n; shutil.rmtree(p, ignore_errors=True)
    for f in names: (p / f).parent.mkdir(parents=True, exist_ok=True); (p / f).write_text(f"{text} {f}"); os.utime(p / f, (clock[0],) * 2)
rd = lambda p: {q.relative_to(p).as_posix(): q.read_text() for q in sorted(Path(p).rglob("*")) if q.is_file()} if Path(p).exists() else {}
live = lambda n: rd(w / "savePC" / n); cur = lambda n: rd(sm.game_dir(nas, n) / "Current")
conf = lambda dev="PC": D[dev][0].load_config(); game = lambda n, dev="PC": next(g for g in conf(dev)["Games"] if g["Name"] == n)
def after(dev, n): s, p = D[dev]; return hush(s.post_game_backup, game(n, dev), conf(dev)["Settings"], p, dev)
def syncall(dev, n): s, p = D[dev]; hush(s.cmd_syncall, argparse.Namespace(yes=True, only=n, skip="", preview=False), conf(dev), p); quiet(s)
notes = lambda: list((sm.SCRIPT_DIR / "State").glob("*-halfway-*")); ways = lambda: [p for p in (w / "savePC").iterdir() if p.name.startswith("gsm-fetch-")]
def ready(n, more=("extra.sav",)):
    """The PC has the old save (with one file more), the NAS the Deck's newer one."""
    play("PC", n, "old", ("a.sav", "b.sav", "sub/c.sav", *more)); after("PC", n); syncall("Deck", n); play("Deck", n, "new"); after("Deck", n); return cur(n)
def cut(n, number, work_=None):
    """Runs the fetch; the program is gone before file `number` is put in place (number 3 = before the extra file is removed)."""
    count, real, tidy, unlink = [0], sm.put_in_place, shutil.rmtree, Path.unlink
    def put(*a):
        if count[0] == number: raise Cut()
        count[0] += 1; return real(*a)
    def gone(p, *a, **k):
        if p.name == "extra.sav": raise Cut()
        return unlink(p, *a, **k)
    sm.put_in_place = put; shutil.rmtree = lambda p, *a, **k: None if "gsm-fetch-" in str(p) else tidy(p, *a, **k); Path.unlink = gone
    try: (work_ or (lambda: syncall("PC", n)))()
    except Cut: return True
    finally:
        sm.put_in_place, shutil.rmtree, Path.unlink = real, tidy, unlink; [t[1].close() for t in sm.TURNS.values()]; sm.TURNS.clear(); quiet(sm)
finish = lambda: hush(sm.finish_half_way, conf(), P)
def t1():
    seen = []
    for k in range(4): n = f"Cut{k}"; new = ready(n); was = cut(n, k); mix = live(n); said = finish(); seen.append((was, mix != new, said == [n], live(n) == new, not notes(), not ways()))
    return all(all(s) for s in seen), seen
check("1 the next start makes the save whole, wherever the cut was", t1)
def t2():
    n = "Cut2"; asked = []; sm.prompt_choice = lambda *a: asked.append(a); before = cur(n); syncall("PC", n); vs = [rd(v) for r in (nas, w / "localPC") for v in (sm.game_dir(r, n) / "Versions").iterdir()]
    return any("extra.sav" in v and v["a.sav"].startswith("old") for v in vs) and cur(n) == before == live(n) and not asked and not sm.load_conflicts("PC").get(n), (sm.load_conflicts("PC").get(n), len(vs))
check("2 the save from before is kept, and nothing is asked", t2)
def t3():
    n = "Played"; ready(n); cut(n, 2); f = w / "savePC" / n / "a.sav"; f.write_text("played after the cut"); now = live(n); said = finish(); return said == [] and live(n) == now and not notes() and not ways(), (said, live(n) == now, notes(), ways())
check("3 what you played after the cut stays", t3)
def t4(): n = "Gone"; ready(n); cut(n, 1); [shutil.rmtree(p) for p in ways()]; now = live(n); said = finish(); return said == [] and live(n) == now and "extra.sav" in now and not notes(), (said, now)
check("4 without the files on their way nothing is changed", t4)
def t5():
    n = "Busy"; new = ready(n); cut(n, 1); now = live(n); real = sm.save_turn.__dict__["hold"]; sm.save_turn.hold = staticmethod(lambda f: (_ for _ in ()).throw(OSError("held")))
    try: said = finish()
    finally: sm.save_turn.hold = real
    return said == [] and live(n) == now and len(notes()) == 1 and finish() == [n] and live(n) == new, (said, live(n))
check("5 the turn of another program is not taken", t5)
def t6():
    n = "Hand"; play("PC", n, "one"); after("PC", n); one = live(n); play("PC", n, "two"); after("PC", n); version = next(v for v in (sm.game_dir(nas, n) / "Versions").iterdir() if rd(v) == one)
    cut(n, 1, lambda: hush(sm.restore_version, game(n), version, conf(), P)); said = finish(); there = cur(n); syncall("PC", n); return said == [n] and live(n) == one and cur(n) == there != one and n in sm.waiting_conflicts("PC"), (said, live(n), sm.load_conflicts("PC").get(n))
check("6 a restore by hand is finished and waits for your choice", t6)
def t7():
    new = ready("Fine"); syncall("PC", "Fine"); a = live("Fine") == new and not notes(); ready("Error"); real = sm.put_in_place; sm.put_in_place = lambda *x: (_ for _ in ()).throw(OSError("disk full"))
    try: syncall("PC", "Error")
    finally: sm.put_in_place = real
    return a and not notes() and not ways(), (a, notes(), ways())
check("7 no note is left by a normal end or an error", t7)
def t8(): f = sm.SCRIPT_DIR / "State" / "PC-halfway-x.json"; f.write_text("{"); a = finish(); f.unlink(); return a == [] and finish() == [], a
check("8 a note that cannot be read stops nothing", t8)
def t9():
    n = "Start"; new = ready(n); cut(n, 1); r = subprocess.run([sys.executable, "-B", "-I", str(sm.SCRIPT_DIR / "savemanager.py"), "list"], capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL)
    return live(n) == new and not notes(), (live(n), (r.stdout + r.stderr)[-200:])
check("9 the program does it when it starts", t9)
def t10():
    out = {}; real = sm.write_json_atomic
    def late(path, data, *a, **k):
        if Path(path).name == "meta.json" and data.get("of_fetch") and not data.get("seeded"): raise Cut()
        return real(path, data, *a, **k)
    def fetch_late():
        sm.write_json_atomic = late
        try: syncall("PC", "Moved late")
        finally: sm.write_json_atomic = real
    for n in ("Moved", "Moved late", "Moved own"):
        if n == "Moved own": play("PC", n, "own"); after("PC", n); new = cur(n); shutil.rmtree(w / "savePC" / n); was = cut(n, 1)
        else: new = ready(n, ()) if n == "Moved late" else ready(n); was = cut(n, 99, fetch_late) if n == "Moved late" else cut(n, 1)
        record = sm.game_dir(w / "localPC", n) / "meta.json"; n == "Moved late" and record.write_text(json.dumps(json.loads(record.read_text()) | {"last_device": "Deck"}))      # as in world 1434: this backup was first made from the copy on the NAS
        left = len(notes()); play("PC", n + " there", "elsewhere"); clock[0] += 100; path = sm.SCRIPT_DIR / "Games.json"; text = path.read_text(); old = json.dumps(fwd(w / "savePC" / n)); assert old in text
        path.write_text(text.replace(old, json.dumps(fwd(w / "savePC" / (n + " there"))))); finish(); syncall("PC", n); mine = live(n + " there"); waits = n in sm.load_conflicts("PC")
        out[n] = (was, left == 1, not notes(), live(n) == new, mine["a.sav"].startswith("elsewhere"), (cur(n) == mine and not waits) if n == "Moved own" else (cur(n) == new and waits))
    return all(all(v) for v in out.values()), out
check("10 the game has another save folder since the cut", t10)
print("\n".join(res))
