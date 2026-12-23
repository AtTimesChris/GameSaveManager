"""15.9.22 checks (TODO 275): two devices busy with the same game at the same moment. What and why (made-up devices, saves and NAS in a temporary folder):
found by tools/random_days/together.py, where real processes run side by side. An upload looked whether another device was sending the game, and only then wrote
its own marker: two that looked at the same instant both began, and a version made of two saves was the result. Here the other device acts exactly in between.
1-2   The Deck begins to send between the PC's look and its marker: the PC leaves the NAS alone (the upload after a game, and Sync).
3-4   The Deck has sent a whole save in between: it is not replaced, and the PC's save is not lost.
5     Of many claims at the same instant exactly one succeeds, each time.
6     The plain 'backup' while the Deck is sending: saved in the local folder, the NAS untouched; sent later. 7 Without a local folder: refused, nothing changed.
8     The copy on the NAS changes while it is fetched: nothing is put in place, no folder is left; the next Sync all fetches the new one.
9     A marker of our own from an upload that stopped, and one of another device older than two hours, stop nobody.
10    Windows refuses to remove the marker while the other device reads it: tried again. 11 Refused for good: the upload still counts as sent, the next one removes it."""
import argparse, contextlib, io, json, os, shutil, sys, threading, time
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
fwd = lambda p: str(p).replace("\\", "/"); NAMES = ["Push", "Sync", "PushDone", "SyncDone", "Plain", "Alone", "Fetch", "Own", "Old", "Held", "Stuck"]
for dev, plat in (("PC", "Windows"), ("Deck", "SteamDeck")):
    d = w / dev; shutil.copytree(progdir, d); (w / f"local{dev}").mkdir(); key = "Source" + ("" if plat == "Windows" else plat)
    (d / "Games.json").write_text(json.dumps({"Settings": {"SharedConfig": False, "DeviceName": dev, "KeepInStep": False, "ConflictPolicy": "Ask", "BackupRoots": {plat: fwd(nas)}, "FallbackRoots": {plat: fwd(w / f"local{dev}")}}, "Games": [{"Name": n, key: fwd(w / f"save{dev}" / n)} for n in NAMES]}))
    s = load(d, "tsame" + dev); quiet(s); s.make_windows_shortcut = lambda *a: None; s.nas_state = lambda *a, **k: ("fast", nas, "ok"); D[dev] = (s, plat)
sm, P = D["PC"]; clock = [time.time() - 90000]
def hush(f, *a, **k):
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()): return f(*a, **k)
def play(dev, n, text):
    clock[0] += 100
    for f in ("a.sav", "b.sav"): p = w / f"save{dev}" / n / f; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(f"{text} {f}"); os.utime(p, (clock[0],) * 2)
word = lambda p: (lambda x: x.pop() if len(x) == 1 else sorted(x))({q.read_text().split()[0] for q in Path(p).rglob("*.sav")} if Path(p).exists() else set())
on_nas = lambda n: word(nas / n / "Current"); live = lambda dev, n: word(w / f"save{dev}" / n); versions = lambda n: [word(v) for v in (nas / n / "Versions").iterdir()] if (nas / n / "Versions").is_dir() else []
conf = lambda dev="PC": D[dev][0].load_config(); game = lambda n, dev="PC": next(g for g in conf(dev)["Games"] if g["Name"] == n); marker = lambda n: nas / n / sm.PUSH_MARKER
def after(dev, n): s, p = D[dev]; return hush(s.post_game_backup, game(n, dev), conf(dev)["Settings"], p, dev)
def syncall(dev, n): s, p = D[dev]; hush(s.cmd_syncall, argparse.Namespace(yes=True, only=n, skip="", preview=False), conf(dev), p); quiet(s)
def sync(): hush(sm.cmd_sync, argparse.Namespace(), conf(), P); quiet(sm)
def ready(n):
    """'one' on both devices and the NAS; then both have played, nothing is sent yet. The wait: a plain Sync takes a backup within one second of the NAS's as the same moment."""
    play("PC", n, "one"); after("PC", n); syncall("Deck", n); time.sleep(1.1); play("Deck", n, "deck"); play("PC", n, "pc")
def begins(n):
    """The Deck has written its marker and the first of its two files."""
    marker(n).write_text(json.dumps({"device": "Deck", "started": "2026-12-23T09:00:00"})); (nas / n / "Current" / "a.sav").write_text("deck a.sav")
def between(n, what, run):
    """`what` happens after the PC has looked at the NAS and before it writes (stop_wrong_upload is its last look)."""
    real, once = sm.stop_wrong_upload, []
    def last(*a, **k): x = real(*a, **k); (once.append(1), what()) if a[0] == n and not once else None; return x
    sm.stop_wrong_upload = last
    try: return run(), len(once)
    finally: sm.stop_wrong_upload = real
local_only = lambda n: hush(sm.backup_game, game(n), conf()["Settings"], P, w / "localPC", "PC", False, True)
def half(n, run):
    ready(n); (r, did) = between(n, lambda: begins(n), run); files = {p.name: p.read_text() for p in (nas / n / "Current").iterdir()}
    return did == 1 and files == {"a.sav": "deck a.sav", "b.sav": "one b.sav"} and "Deck" in marker(n).read_text() and not any(isinstance(v, list) for v in versions(n)), (did, r, files, versions(n))
check("1 the Deck begins at that moment: the upload after a game leaves the NAS alone", lambda: half("Push", lambda: after("PC", "Push")))
def t2(): ready("Sync"); local_only("Sync"); return half_sync("Sync")
def half_sync(n):
    (r, did) = between(n, lambda: begins(n), sync); files = {p.name: p.read_text() for p in (nas / n / "Current").iterdir()}
    return did == 1 and files == {"a.sav": "deck a.sav", "b.sav": "one b.sav"} and not any(isinstance(v, list) for v in versions(n)), (did, files, versions(n))
check("2 the same for Sync", t2)
def whole(n, run):
    r, did = between(n, lambda: after("Deck", n), run); return did == 1 and on_nas(n) == "deck" and sm.read_meta(nas / n)["last_device"] == "Deck" and live("PC", n) == "pc" and word(w / "localPC" / n / "Current") == "pc", (did, r, on_nas(n), versions(n))
def t3(): ready("PushDone"); return whole("PushDone", lambda: after("PC", "PushDone"))
check("3 the Deck has sent a whole save at that moment: it is not replaced", t3)
def t4(): ready("SyncDone"); local_only("SyncDone"); return whole("SyncDone", sync)
check("4 the same for Sync", t4)
def t5():
    won = []
    for k in range(40):
        folder, gate, got = nas / f"claim{k}", threading.Barrier(2), []
        def one(dev): gate.wait(); got.append(D[dev][0].claim_upload(folder, dev, None))
        ts = [threading.Thread(target=one, args=(dev,)) for dev in ("PC", "Deck")]; [t.start() for t in ts]; [t.join() for t in ts]; won.append(sum(g is not None for g in got)); shutil.rmtree(folder)
    return won == [1] * 40, won
check("5 of two claims at the same instant one succeeds", t5)
def plain(n): r = hush(sm.cmd_backup, argparse.Namespace(game=n, skip=[], platform=None, dry_run=False, force_nas=True), conf(), P); quiet(sm); return r
def t6():
    n = "Plain"; play("PC", n, "one"); after("PC", n); time.sleep(1.1); play("PC", n, "pc"); marker(n).write_text(json.dumps({"device": "Deck"})); plain(n); a = on_nas(n), word(w / "localPC" / n / "Current"); marker(n).unlink(); sync()
    return a == ("one", "pc") and on_nas(n) == "pc", (a, on_nas(n))
check("6 plain backup while the Deck is sending: saved here, sent later", t6)
def t7():
    n = "Alone"; play("PC", n, "one"); after("PC", n); play("PC", n, "pc"); marker(n).write_text(json.dumps({"device": "Deck"})); st = dict(conf()["Settings"], FallbackRoots={}); r = hush(sm.backup_game, game(n), st, P, nas, "PC", False); marker(n).unlink()
    return r == "refused" and on_nas(n) == "one", (r, on_nas(n))
check("7 without a local folder: refused", t7)
def t8():
    n = "Fetch"; play("PC", n, "one"); after("PC", n); syncall("Deck", n); play("Deck", n, "deck"); after("Deck", n); real, once = sm.bring_here, []
    def bring(wanted, *a):
        x = real(wanted, *a)
        if not once: once.append(1); next_second(); play("Deck", n, "deck2"); after("Deck", n)
        return x
    sm.bring_here = bring
    try: syncall("PC", n)
    finally: sm.bring_here = real
    a, left = live("PC", n), [p.name for p in (w / "savePC").iterdir() if p.name.startswith("gsm-fetch")]; syncall("PC", n); return bool(once) and a == "one" and not left and live("PC", n) == "deck2", (a, left, live("PC", n))
check("8 a copy that changes while it is fetched is not put in place", t8)
def t9():
    seen = []
    for n, who, age in (("Own", "PC", 0), ("Old", "Deck", 9000)): play("PC", n, "one"); after("PC", n); next_second(); play("PC", n, "pc"); marker(n).write_text(json.dumps({"device": who})); os.utime(marker(n), (time.time() - age,) * 2); after("PC", n); seen.append((on_nas(n), marker(n).exists()))
    return seen == [("pc", False)] * 2, seen
check("9 old markers stop nobody", t9)
def refused(n, times):
    play("PC", n, "one"); after("PC", n); next_second(); play("PC", n, "pc"); real, count, nap = Path.unlink, [0], sm.time
    def unlink(self, *a, **k):
        if self.name == sm.PUSH_MARKER and nas in self.parents and count[0] < times: count[0] += 1; raise PermissionError(13, "used by another process")
        return real(self, *a, **k)
    Path.unlink = unlink
    try: return after("PC", n)
    except PermissionError as error: return repr(error)
    finally: Path.unlink = real
def t10(): r = refused("Held", 2); return r == ("backed_up", "pushed") and on_nas("Held") == "pc" and not marker("Held").exists(), r
check("10 a marker that is being read is removed a moment later", t10)
def t11(): r = refused("Stuck", 99); a = on_nas("Stuck"); next_second(); play("PC", "Stuck", "next"); b = after("PC", "Stuck"); return r == ("backed_up", "pushed") and a == "pc" and b == ("backed_up", "pushed") and on_nas("Stuck") == "next" and not marker("Stuck").exists(), (r, a, b)
check("11 refused for good: sent all the same, the next upload removes it", t11)
print("\n".join(res))
