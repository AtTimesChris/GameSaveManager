"""15.9.5 checks (TODO 331): a NAS that goes away in the middle of something. What and why (made-up devices, saves and NAS in a temporary folder):
Windows and Python have several words for a share that is gone; some of them look like "not found" (codes 53 and 67), and Python 3.14 answers "no" to
exists() and "nothing" to rglob() for all of them. The NAS then looked like an empty folder. Found by random days (tools/random_days, option drops):
1-2   Sync all took the empty copy for a newer save without files and removed the save here. Now nothing changes, whichever word is used, and Sync all
      goes on with the other games instead of ending with an error.
3     The same for the check before a game starts.
4-5   A fetch put file after file in place straight from the NAS; when it went away the game had a part of the new save between the old one. Now all of it
      is on this device first. Nothing on the way is left behind, and the next Sync all fetches it.
6     A copy without a record (from before version 14) that can be read is still fetched.
7     A normal fetch: every file, dates included, nothing left on the way; also into a folder that is not there yet.
8     A save folder that is a drive of its own (a rename from outside is refused): copied instead.
9-10  An upload that stopped between the last file and its record: the next backup said "no changes" and never wrote the record, so the other device
      never got that save. Now the record is made, for the first upload of a game and for a later one.
11-12 An upload that stopped halfway leaves a mix of two saves on the NAS. "Use the save on the NAS" (NEEDS YOU, Restore) put that mix in place: now it is
      refused. And the device whose save belongs there said "the same" and left it: now it makes it whole."""
import argparse, contextlib, io, json, os, shutil, stat, sys, time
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
NAMES = ["Alpha", "Bravo", "Charlie", "Delta", "Echo", "Foxtrot", "Golf", "Hotel", "India", "Juliet", "Kilo"]
for dev, plat in (("Deck", "SteamDeck"), ("PC", "Windows")):
    d = w / dev; shutil.copytree(progdir, d); (w / f"local{dev}").mkdir()
    (d / "Games.json").write_text(json.dumps({"Settings": {"SharedConfig": False, "DeviceName": dev, "KeepInStep": False, "BackupRoots": {plat: fwd(nas)}, "FallbackRoots": {plat: fwd(w / f"local{dev}")}},
        "Games": [{"Name": n, "Source": fwd(w / "savePC" / n), "SourceSteamDeck": fwd(w / "saveDeck" / n)} for n in NAMES]}))
    sm = load(d, "tgone" + dev); quiet(sm); sm.make_windows_shortcut = lambda *a: None; c = sm.load_config(); D[dev] = (sm, plat, c, c["Settings"], {g["Name"]: g for g in c["Games"]})
def hush(f, *a, **k):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out): return f(*a, **k)
clock = [time.time() - 100000]
def play(dev, game, text, names=("a.sav", "b.sav", "sub/c.sav")):
    p = w / f"save{dev}" / game; shutil.rmtree(p, ignore_errors=True); clock[0] += 100
    for n in names: (p / n).parent.mkdir(parents=True, exist_ok=True); (p / n).write_text(f"{text} {n}"); os.utime(p / n, (clock[0],) * 2)
rd = lambda p: {q.relative_to(p).as_posix(): q.read_text() for q in sorted(p.rglob("*")) if q.is_file()} if p.exists() else {}
live = lambda dev, g: rd(w / f"save{dev}" / g)
after = lambda dev, g: hush(D[dev][0].post_game_backup, D[dev][4][g], D[dev][3], D[dev][1], dev)
def syncall(dev, g): s, plat, c, st, G = D[dev]; hush(s.cmd_syncall, argparse.Namespace(yes=True, only=g, skip="", preview=False), s.load_config(), plat); quiet(s)
launch = lambda dev, g: hush(D[dev][0].pre_launch_check, D[dev][4][g], D[dev][3], D[dev][1], dev)
def ready(g):
    """The PC has the old save, the NAS a newer one from the Deck."""
    play("PC", g, "old"); after("PC", g); syncall("Deck", g); play("Deck", g, "new"); after("Deck", g); return live("PC", g)

class Gone:
    """Everything under `lost` is gone from question number `start` on. word: 53 looks like "not found". hide: exists() and rglob() answer as Python 3.14 does."""
    def __init__(self, lost, start=0, word=53, hide=True): self.lost, self.left, self.word, self.hide, self.kept = os.path.normcase(str(lost)), start, word, hide, []
    def under(self, p): return isinstance(p, (str, os.PathLike)) and os.path.normcase(os.path.abspath(os.fspath(p))).startswith(self.lost)
    def ask(self, p):
        if self.under(p):
            self.left -= 1
            if self.left < 0: raise OSError(2, "The network path was not found", str(p), 53) if self.word == 53 else OSError(22, "The specified network name is no longer available", str(p), 64)
    def swap(self, owner, name, new): self.kept.append((owner, name, getattr(owner, name))); setattr(owner, name, new)
    def __enter__(self):
        import builtins
        def first(f): return lambda p=".", *a, **k: (self.ask(p), f(p, *a, **k))[1]
        for name in ("stat", "lstat", "scandir", "listdir", "mkdir", "unlink", "rmdir", "utime", "rename", "replace"): self.swap(os, name, first(getattr(os, name)))
        opened = first(io.open); self.swap(io, "open", opened); self.swap(builtins, "open", opened)
        if self.hide:
            def no(test):
                def w_(p, *a, **k):
                    try: return test(os.stat(p).st_mode)
                    except (OSError, ValueError): return False
                return w_
            for owner in (Path, os.path):
                for name, test in (("exists", lambda m: True), ("is_dir" if owner is Path else "isdir", stat.S_ISDIR), ("is_file" if owner is Path else "isfile", stat.S_ISREG)): self.swap(owner, name, no(test))
            def deep(folder):
                try:
                    with os.scandir(folder) as it: here = [(Path(e.path), e.is_dir()) for e in it]
                except OSError: return
                for p, is_dir in here:
                    yield p
                    if is_dir: yield from deep(p)
            self.swap(Path, "rglob", lambda p, pattern: deep(p))
        return self
    def __exit__(self, *problem):
        for owner, name, old in reversed(self.kept): setattr(owner, name, old)
on_the_way = lambda: [str(p) for p in w.rglob("*") if p.name.startswith("gsm-fetch-") or p.name.endswith(".gsm-part") and "nas" not in p.parts]
for s, *_ in D.values(): s.time = type("quick", (), {"__getattr__": lambda self, k: (lambda seconds: None) if k == "sleep" else getattr(time, k)})()

def every_moment(g, word, hide, run, guarded=False):
    """The NAS goes away at question 0, 1, 2 ... of the same step, until the step gets through: what is here must always be the old save or the new one, whole."""
    old = ready(g); new = {n: f"new {n}" for n in old}; bad = []; moments = 0; stopped = []
    for start in range(0, 400, 3):
        with Gone(nas, start, word, hide) as gone:
            try: run("PC", g)
            except OSError as problem:                      # the command may end with an error; the save may not suffer from it
                import traceback; stopped.append([f"{f.name}:{f.lineno}" for f in traceback.extract_tb(problem.__traceback__) if f.filename.endswith("savemanager.py")][-4:])
        now = live("PC", g); moments += 1
        if now not in (old, new): bad.append((start, now)); play("PC", g, "old")
        if now == new and gone.left >= 0: break
    return not bad and live("PC", g) == new and not on_the_way() and (guarded or not stopped), (f"{moments} moments", bad[:3], on_the_way(), "stopped", sorted({" > ".join(x) for x in stopped}))
check("1 Sync all, the lost share looks like \"not found\", at every moment: the save here is whole, old or new", lambda: every_moment("Alpha", 53, True, syncall))
check("2 the same with the other word, and with the errors of Python 3.11", lambda: every_moment("Bravo", 64, False, syncall))
check("3 the check before a game, at every moment", lambda: every_moment("Charlie", 53, True, launch, guarded=True))      # cmd_launch starts the game anyway when this check stops
def four():
    old = ready("Delta"); s = D["PC"][0]; real, n = s.shutil.copy2, [0]
    def half(src, dst, *a, **k):
        if str(nas) in str(src): n[0] += 1
        if n[0] >= 2 and str(nas) in str(src): raise OSError(22, "gone", str(src), 64)
        return real(src, dst, *a, **k)
    s.shutil.copy2 = half
    try: syncall("PC", "Delta")
    finally: s.shutil.copy2 = real
    return live("PC", "Delta") == old and n[0] >= 2 and not on_the_way(), (n, live("PC", "Delta"), on_the_way())
check("4 the NAS goes away after the first file of a fetch: the save here is still the old one, whole", four)
def five(): syncall("PC", "Delta"); return live("PC", "Delta") == {n: f"new {n}" for n in ("a.sav", "b.sav", "sub/c.sav")} and "Delta" not in D["PC"][0].waiting_conflicts("PC"), live("PC", "Delta")
check("5 the next Sync all fetches it, without a question", five)
def six():
    old = ready("Echo"); (nas / "Echo" / "meta.json").unlink(); s = D["PC"][0]; whole = s.nas_copy_complete(nas / "Echo", s.list_files(nas / "Echo" / "Current", [], []))
    return whole is True and s.nas_copy_complete(nas / "Echo", {}) is False, whole
check("6 a copy without a record that can be read counts, an empty one never", six)
def seven():
    ready("Foxtrot"); shutil.rmtree(w / "savePC" / "Foxtrot"); s, plat, c, st, G = D["PC"]; (w / "PC" / "State" / "PC.json").unlink(); syncall("PC", "Foxtrot"); there = nas / "Foxtrot" / "Current"
    same = all(abs((w / "savePC" / "Foxtrot" / n).stat().st_mtime - (there / n).stat().st_mtime) < 0.01 for n in rd(there))
    return live("PC", "Foxtrot") == rd(there) != {} and same and not on_the_way(), (live("PC", "Foxtrot"), on_the_way())
check("7 into a folder that is not there yet: every file with its date, nothing left on the way", seven)
def eight():
    ready("Golf"); s = D["PC"][0]; real = s.replace_retry
    def other_drive(src, dst, *a, **k):
        if "gsm-fetch-" in str(src): raise OSError(18, "Invalid cross-device link", str(src))
        return real(src, dst, *a, **k)
    s.replace_retry = other_drive
    try: syncall("PC", "Golf")
    finally: s.replace_retry = real
    return live("PC", "Golf") == {n: f"new {n}" for n in ("a.sav", "b.sav", "sub/c.sav")} and not on_the_way(), (live("PC", "Golf"), on_the_way())
check("8 a save folder that is a drive of its own", eight)
def stopped_before_the_record(g, first):
    s, plat, c, st, G = D["PC"]; direct = lambda: hush(s.backup_game, G[g], st, plat, nas, "PC", False, False)
    if not first: play("PC", g, "one"); direct(); syncall("Deck", g)
    play("PC", g, "two"); real = s.write_json_atomic
    def cut(path, data, **k):
        if Path(path).name == "meta.json" and str(nas) in str(path): raise OSError(22, "gone", str(path), 64)
        return real(path, data, **k)
    s.write_json_atomic = cut
    try: direct()
    except OSError: pass
    finally: s.write_json_atomic = real
    left = (nas / g / s.PUSH_MARKER).exists(); direct(); syncall("Deck", g)
    return left and not (nas / g / s.PUSH_MARKER).exists() and s.read_meta(nas / g).get("digest") == s.get_base("PC", g) and live("Deck", g) == live("PC", g) != {}, (left, s.read_meta(nas / g), live("Deck", g))
check("9 the first upload stopped before its record: the next backup makes the record, the other device gets the save", lambda: stopped_before_the_record("Hotel", True))
check("10 the same for a later upload", lambda: stopped_before_the_record("India", False))
def half_on_the_nas(g):
    """The PC's save is on the NAS; the Deck's own one stopped after its first file."""
    play("PC", g, "pc"); after("PC", g); play("Deck", g, "deck"); there = nas / g; (there / "Current" / "a.sav").write_text("deck a.sav")
    marker = there / D["PC"][0].PUSH_MARKER; marker.write_text(json.dumps({"device": "Deck"})); os.utime(marker, (time.time() - 9000,) * 2); return there, marker
def eleven():
    there, marker = half_on_the_nas("Juliet"); s, plat, c, st, G = D["Deck"]; said = hush(s.restore_version, G["Juliet"], there / "Current", s.load_config(), plat)
    return "not whole" in said and live("Deck", "Juliet") == {n: f"deck {n}" for n in ("a.sav", "b.sav", "sub/c.sav")}, said
check("11 a copy with an upload that stopped halfway is not put in place when you choose it", eleven)
def twelve():
    there, marker = half_on_the_nas("Kilo"); s, plat, c, st, G = D["PC"]; got = after("PC", "Kilo"); one = rd(there / "Current") == live("PC", "Kilo") and not marker.exists()
    marker.write_text(json.dumps({"device": "Deck"})); (there / "Current" / "a.sav").write_text("deck a.sav"); hush(s.cmd_sync, None, s.load_config(), plat); quiet(s); busy = marker.exists() and rd(there / "Current")["a.sav"] == "deck a.sav"
    os.utime(marker, (time.time() - 9000,) * 2); hush(s.cmd_sync, None, s.load_config(), plat); quiet(s)
    return one and busy and rd(there / "Current") == live("PC", "Kilo") and not marker.exists(), (got, one, busy)
check("12 the device whose save it is makes it whole after a game and in Sync, but not while the other one is still sending", twelve)
print("\n".join(res))
