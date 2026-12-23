"""15.9.19 checks: Sync all sends the save that is kept in a conflict in the same run. What and why (made-up devices, saves and NAS in a temporary folder):
both devices changed a save and this device's was kept (by ConflictPolicy, by the reader of "Furthest", or by you). It went to the NAS only at the next backup or
Sync, and until then the other device still got the old one.
1     AutoNewest, the save here is the newest: on the NAS after one Sync all; the other device's save is a version there; nothing waits.
2     The other device fetches it at its next Sync all, without a question.
3     AutoNewest, the one on the NAS is the newest: fetched as before, the one here is a version.
4     Asked, "Keep this device's save": sent at once. 5 "Skip for now": nothing is sent, it goes on waiting.
6     AlwaysLocal: sent at once.
7     The NAS goes away before the upload: the save is still marked as chosen and goes up at the next Sync all.
8     A second Sync all has nothing to do. The one line at the end counts what was sent."""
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
fwd = lambda p: str(p).replace("\\", "/"); GAMES = {"Newest": "AutoNewest", "Older": "AutoNewest", "Mine": "Ask", "Skip": "Ask", "Always": "AlwaysLocal", "Away": "AutoNewest"}
for dev, plat in (("PC", "Windows"), ("Deck", "SteamDeck")):
    d = w / dev; shutil.copytree(progdir, d); (w / f"local{dev}").mkdir(); key = "Source" + ("" if plat == "Windows" else plat)
    (d / "Games.json").write_text(json.dumps({"Settings": {"SharedConfig": False, "DeviceName": dev, "KeepInStep": False, "BackupRoots": {plat: fwd(nas)}, "FallbackRoots": {plat: fwd(w / f"local{dev}")}},
                                             "Games": [{"Name": n, "ConflictPolicy": p, key: fwd(w / f"save{dev}" / n)} for n, p in GAMES.items()]}))
    s = load(d, "tkept" + dev); quiet(s); s.make_windows_shortcut = lambda *a: None; s.launched_by_steam = lambda: False; D[dev] = (s, plat)
sm = D["PC"][0]; clock = [time.time() - 90000]; said = []
def play(dev, n, text):
    clock[0] += 100
    for f in ("a.sav", "sub/b.sav"): p = w / f"save{dev}" / n / f; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(f"{text} {f}"); os.utime(p, (clock[0],) * 2)
def hush(f, *a, **k):
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()): return f(*a, **k)
def after(dev, n): s, p = D[dev]; return hush(s.post_game_backup, next(x for x in s.load_config()["Games"] if x["Name"] == n), s.load_config()["Settings"], p, dev)
def syncall(dev, n, pick=None):
    s, p = D[dev]; asked = []; s.prompt_choice = lambda *a: (asked.append(a[0]), pick)[1]; short = s.syncall_in_short; s.syncall_in_short = lambda *a: (said.append(short(*a)), said[-1])[1]
    try: hush(s.cmd_syncall, argparse.Namespace(yes=pick is None, only=n, skip="", preview=False), s.load_config(), p)
    finally: s.syncall_in_short = short; quiet(s)
    return asked
word = lambda p: (lambda x: x.pop() if len(x) == 1 else x)({q.read_text().split()[0] for q in Path(p).rglob("*.sav")} if Path(p).exists() else set())
on_nas = lambda n: word(sm.game_dir(nas, n) / "Current"); live = lambda dev, n: word(w / f"save{dev}" / n)
versions = lambda n: [word(v) for v in (sm.game_dir(nas, n) / "Versions").iterdir()] if (sm.game_dir(nas, n) / "Versions").is_dir() else []
waits = lambda dev, n: D[dev][0].load_conflicts(dev).get(n)
def both(n, newest="PC"):
    """'one' everywhere, then changed on both devices; the Deck's is on the NAS, the PC's is not sent yet."""
    play("PC", n, "one"); after("PC", n); syncall("Deck", n)
    for dev in ("Deck", "PC") if newest == "PC" else ("PC", "Deck"): play(dev, n, dev.lower())
    after("Deck", n); return on_nas(n) == "deck"
def t1(): ok = both("Newest"); syncall("PC", "Newest"); return ok and on_nas("Newest") == live("PC", "Newest") == "pc" and "deck" in versions("Newest") and not waits("PC", "Newest"), (on_nas("Newest"), versions("Newest"), waits("PC", "Newest"))
check("1 the kept save is on the NAS after one Sync all", t1)
def t2(): asked = syncall("Deck", "Newest", 2); return live("Deck", "Newest") == "pc" and not asked, (live("Deck", "Newest"), asked)
check("2 the other device fetches it without a question", t2)
def t3(): ok = both("Older", "Deck"); syncall("PC", "Older"); kept = [word(v) for r in (nas, w / "localPC") for v in (sm.game_dir(r, "Older") / "Versions").iterdir()]; return ok and live("PC", "Older") == "deck" == on_nas("Older") and "pc" in kept, (live("PC", "Older"), kept)
check("3 the newer one on the NAS is fetched as before", t3)
def t4(): ok = both("Mine"); asked = syncall("PC", "Mine", 1); return ok and len(asked) == 1 and on_nas("Mine") == "pc" and "deck" in versions("Mine") and not waits("PC", "Mine"), (asked, on_nas("Mine"), waits("PC", "Mine"))
check("4 Keep this device's save: sent at once", t4)
def t5(): ok = both("Skip"); syncall("PC", "Skip", 2); return ok and on_nas("Skip") == "deck" and live("PC", "Skip") == "pc" and waits("PC", "Skip") and not waits("PC", "Skip").get("keep"), (on_nas("Skip"), waits("PC", "Skip"))
check("5 Skip for now: nothing is sent", t5)
def t6(): ok = both("Always"); syncall("PC", "Always"); return ok and on_nas("Always") == "pc" and "deck" in versions("Always"), (on_nas("Always"), versions("Always"))
check("6 AlwaysLocal: sent at once", t6)
def t7():
    ok = both("Away"); real = sm.push_game; sm.push_game = lambda *a: (_ for _ in ()).throw(OSError("the NAS went away"))
    try: syncall("PC", "Away")
    finally: sm.push_game = real
    mid, note, line = on_nas("Away"), dict(waits("PC", "Away") or {}), said[-1]; syncall("PC", "Away"); return ok and mid == "deck" and note.get("keep") == "mine" and "still to be uploaded" in line and on_nas("Away") == "pc", (mid, note, line, on_nas("Away"))
check("7 an upload that fails is made up for at the next Sync all", t7)
def t8(): both("Newest"); syncall("PC", "Newest"); first = said[-1]; syncall("PC", "Newest"); return "1 sent" in first and "nothing to do" in said[-1], (first, said[-1])
check("8 the line at the end counts it, the second Sync all does nothing", t8)
print("\n".join(res))
