"""15.9.27 checks: files that cannot be replaced, and clocks that are hours wrong. What and why (made-up devices, saves and NAS in a temporary folder):
1     A save whose files are read-only is backed up, again after it changed, and also when a file is gone. Before: "Permission denied", no backup at all.
2     A newer save from the other device replaces a read-only one, and it stays read-only. Before: the fetch stopped at every try.
3     (Windows) One file of the save is open in another program while a newer save is fetched: nothing is changed, and the next Sync all brings it. Before: half of each save.
4     A fetch that fails between two files for any other reason: the save from before is put back whole, a new file goes, no temporary folder is left.
5     The clock of this device is 3 hours ahead of the NAS: an upload of the other device that has just begun is respected. Before: "older than 2 hours", both wrote at once.
6     The same for the lock of the shared settings, and an old lock is still taken over when the clock is 3 hours behind.
7     A device that took too long does not remove the lock of the one that took over.
4b    The same at the very first fetch of a game, when there was no save here: what was placed goes again with the folders made for it, an empty folder that was there
      stays, and the next Sync all fetches it all without a question. Before: a part of the save stayed and was called "changed on both devices".
8     Repairing a damaged copy, or one whose upload stopped halfway, has the game to itself: another device that begins now waits. No marker is left behind.
9     (Windows) A place where the read-only mark cannot be taken off: replacing and removing a file there end with an error, never as if it was done."""
import argparse, contextlib, io, json, os, shutil, sys, time, types
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh, next_second
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
def loose(folder): [os.chmod(p, 0o666) for p in Path(folder).rglob("*") if p.is_file() and not os.access(p, os.W_OK)]
if Path(work).exists(): loose(work)
fresh(work); w = Path(work).resolve(); nas = w / "nas"; nas.mkdir(); res = []; D = {}
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {' / '.join(str(detail).split(chr(10)))[:600]}")
def check(name, test):
    try: report(name, *test())
    except Exception as error: report(name, False, f"{type(error).__name__}: {error}")
os.environ["GSM_GAME_LISTS"] = os.environ["GSM_SWITCH_GAMES"] = os.pathsep
fwd = lambda p: str(p).replace("\\", "/"); NAMES = ["ReadOnly", "Fetched", "Open", "Broken", "Clock", "Damaged", "Halfway", "First", "FirstNew"]
for dev, plat in (("PC", "Windows"), ("Deck", "SteamDeck")):
    d = w / dev; d.mkdir(); (w / f"local{dev}").mkdir(); [shutil.copy2(f, d) for f in Path(progdir).iterdir() if f.is_file() and f.name != "Games.json"]; key = "Source" + ("" if plat == "Windows" else plat)
    (d / "Games.json").write_text(json.dumps({"Settings": {"SharedConfig": False, "DeviceName": dev, "KeepInStep": False, "BackupRoots": {plat: fwd(nas)}, "FallbackRoots": {plat: fwd(w / f"local{dev}")}}, "Games": [{"Name": n, key: fwd(w / f"save{dev}" / n)} for n in NAMES]}))
    s = load(d, "tlocked" + dev); quiet(s); s.make_windows_shortcut = lambda *a: None; s.prompt_choice = lambda *a: None; s.ask = lambda *a: ""; D[dev] = (s, plat)
sm, P = D["PC"]; deck = D["Deck"][0]; clock = [time.time() - 90000]
def hush(f, *a, **k):
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()): return f(*a, **k)
def play(dev, n, text, names=("a.sav", "b.sav")):
    clock[0] += 100
    for f in names: p = w / f"save{dev}" / n / f; p.parent.mkdir(parents=True, exist_ok=True); os.path.exists(p) and os.chmod(p, 0o666); p.write_text(f"{text} {f}"); os.utime(p, (clock[0],) * 2)
def after(dev, n): s, p = D[dev]; c = s.load_config(); next_second(); return hush(s.post_game_backup, next(g for g in c["Games"] if g["Name"] == n), c["Settings"], p, dev)
def syncall(dev, n): s, p = D[dev]; hush(s.cmd_syncall, argparse.Namespace(yes=True, only=n, skip="", preview=False), s.load_config(), p); quiet(s)
def lock_files(folder): [os.chmod(p, 0o444) for p in Path(folder).iterdir()]
files = lambda p: {q.relative_to(p).as_posix(): q.read_text().split()[0] for q in Path(p).rglob("*") if q.is_file()}
live = lambda n: files(w / "savePC" / n); on_nas = lambda n: files(nas / n / "Current"); left = lambda: [p.name for p in (w / "savePC").iterdir() if p.name not in NAMES]
def deck_newer(n): play("PC", n, "one"); a = after("PC", n); syncall("Deck", n); play("Deck", n, "two", ("a.sav", "b.sav", "c.sav")); return a, after("Deck", n)
TWO = {"a.sav": "two", "b.sav": "two", "c.sav": "two"}; ONE = {"a.sav": "one", "b.sav": "one"}
def t1():
    here = w / "savePC" / "ReadOnly"; play("PC", "ReadOnly", "one"); lock_files(here); a = after("PC", "ReadOnly"), on_nas("ReadOnly"); play("PC", "ReadOnly", "two"); lock_files(here); b = after("PC", "ReadOnly"), on_nas("ReadOnly")
    play("PC", "ReadOnly", "three", ("a.sav",)); os.chmod(here / "b.sav", 0o666); (here / "b.sav").unlink(); lock_files(here); c = after("PC", "ReadOnly"), on_nas("ReadOnly")
    return (a, b, c) == ((("backed_up", "pushed"), ONE), (("backed_up", "pushed"), {"a.sav": "two", "b.sav": "two"}), (("backed_up", "pushed"), {"a.sav": "three"})), (a, b, c)
check("1 a read-only save is backed up", t1)
def t2(): deck_newer("Fetched"); lock_files(w / "savePC" / "Fetched"); syncall("PC", "Fetched"); return live("Fetched") == TWO and not os.access(w / "savePC" / "Fetched" / "a.sav", os.W_OK) and not left(), (live("Fetched"), left())
check("2 a newer save takes the place of a read-only one", t2)
def t3():
    deck_newer("Open")
    with open(w / "savePC" / "Open" / "b.sav", "r+b"): syncall("PC", "Open"); mid = live("Open"), left()
    syncall("PC", "Open"); return mid == (ONE, []) and live("Open") == TWO and not sm.waiting_conflicts("PC"), (mid, live("Open"))
if os.name == "nt": check("3 a file that is open: nothing changes, later it is fetched", t3)
def t4():
    deck_newer("Broken"); real, count = sm.put_in_place, []
    def put(copy, target):
        count.append(1)
        if len(count) == 3: raise OSError("the drive is gone for a moment")
        return real(copy, target)
    sm.put_in_place = put
    try: syncall("PC", "Broken")
    finally: sm.put_in_place = real
    mid = live("Broken"), left(), len(count); syncall("PC", "Broken"); return mid == (ONE, [], 3) and live("Broken") == TWO, (mid, live("Broken"))
check("4 a fetch that fails between two files is undone", t4)
def t4b():
    out = []
    for n in ("First", "FirstNew"):
        here = w / "savePC" / n; play("Deck", n, "two", ("a.sav", "b.sav", "sub/c.sav")); after("Deck", n); real, count = sm.put_in_place, []
        if n == "First": here.mkdir(parents=True); (here / "empty").mkdir()
        def put(copy, target):
            count.append(1)
            if len(count) == 3: target.parent.mkdir(parents=True, exist_ok=True); raise OSError("the drive is gone for a moment")
            return real(copy, target)
        sm.put_in_place = put
        try: syncall("PC", n)
        finally: sm.put_in_place = real
        mid = len(count), sorted(p.name for p in here.rglob("*")) if here.exists() else None, left(); syncall("PC", n); out.append((mid, live(n), n in sm.waiting_conflicts("PC")))
    whole = {"a.sav": "two", "b.sav": "two", "sub/c.sav": "two"}; return out == [((3, ["empty"], []), whole, False), ((3, None, []), whole, False)], out
check("4b a first fetch that fails between two files leaves nothing", t4b)
class Shifted:
    """This device's clock is some hours wrong; the files of the NAS keep the NAS's own time."""
    def __init__(self, hours): self.hours = hours
    def __enter__(self): self.t = types.ModuleType("t"); self.t.__dict__.update({k: getattr(time, k) for k in dir(time) if not k.startswith("_")}); self.t.time = lambda: time.time() + self.hours * 3600; sm.time = self.t
    def __exit__(self, *_): sm.time = time
def t5():
    g = nas / "Clock"; play("PC", "Clock", "one"); after("PC", "Clock"); marker = deck.claim_upload(g, "Deck", deck.read_meta(g).get("digest")); known = sm.read_meta(g).get("digest")
    with Shifted(3): ahead = sm.being_uploaded(g, "PC"), sm.claim_upload(g, "PC", known)
    owner = json.loads(marker.read_text())["device"]; os.utime(marker, (time.time() - 3 * 3600,) * 2)
    with Shifted(-3): behind = sm.being_uploaded(g, "PC")
    marker.unlink(); return ahead == (True, None) and owner == "Deck" and not behind and sorted(p.name for p in g.iterdir()) == sorted(p.name for p in g.iterdir() if "clock" not in p.name), (ahead, owner, behind)
check("5 a clock hours ahead: the other device's upload is respected", t5)
def t6():
    shared = w / "shared"; shared.mkdir(); lock = shared / "sharing.lock"; lock.write_text("Deck")
    with Shifted(3):
        with sm.sharing_turn(shared, "PC") as ahead: pass
    there = lock.exists(); lock.write_text("Deck"); os.utime(lock, (time.time() - 600,) * 2)
    with Shifted(-3):
        with sm.sharing_turn(shared, "PC") as behind: pass
    return ahead is False and there and behind is True and not list(shared.iterdir()), (ahead, there, behind, list(shared.iterdir()))
check("6 the same for the lock of the shared settings", t6)
def t7():
    lock = w / "shared" / "sharing.lock"
    with sm.sharing_turn(lock.parent, "PC") as mine: lock.unlink(); lock.write_text("Deck")
    ok = mine and lock.exists() and lock.read_text() == "Deck"; lock.unlink(missing_ok=True); return ok, mine
check("7 the lock of the one that took over stays", t7)
def t8():
    out = []
    for n in ("Damaged", "Halfway"):
        g = nas / n; play("PC", n, "one"); after("PC", n); syncall("Deck", n); play("Deck", n, "two"); c = deck.load_config(); next_second()
        (g / "Current" / "a.sav").write_text("bad a.sav"); real, tried = sm.copy_atomic, []
        if n == "Damaged": sm.write_json_atomic(sm.SCRIPT_DIR / "State" / "PC-checked.json", {n: {"bad": "x", "when": "2026-12-23T00:00:00"}})
        else: (g / sm.PUSH_MARKER).write_text(json.dumps({"device": "PC"}))
        def copy(src, dst):
            if g in Path(dst).parents and not tried: tried.append(1); tried[0] = after("Deck", n)
            return real(src, dst)
        sm.copy_atomic = copy
        try: (sm.repair_damaged if n == "Damaged" else sm.make_whole)(w / "localPC" / n, g, "PC")
        finally: sm.copy_atomic = real
        mid = on_nas(n); marker = (g / sm.PUSH_MARKER).exists(); syncall("Deck", n); out.append((bool(tried) and tried[0][1] != "pushed", mid == ONE, marker, on_nas(n)))
    return out == [(True, True, False, {"a.sav": "two", "b.sav": "two"})] * 2, out
check("8 a repair has the game to itself", t8)
def t9():
    d = w / "marked"; d.mkdir(); src, dst = d / "new", d / "old"; src.write_text("new"); dst.write_text("old"); os.chmod(dst, 0o444); real, said = os.chmod, []
    os.chmod = lambda *a, **k: None
    try:
        for f in (lambda: sm.replace_retry(src, dst, 3), lambda: sm.unlink_retry(dst, True, 3), lambda: sm.unlink_retry(dst, False, 3)):
            try: said.append(f())
            except PermissionError: said.append("error")
    finally: os.chmod = real
    return said == ["error", "error", False] and dst.read_text() == "old", said
if os.name == "nt": check("9 a read-only mark that stays: an error, never 'done'", t9)
print("\n".join(res)); loose(w)
