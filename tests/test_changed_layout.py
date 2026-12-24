"""15.9.32 checks: three faults from the logs of 2026-12-23. What and why (made-up devices, saves and NAS in a temporary folder; nothing real is touched):
A game update can turn the file `slot00` into a folder `slot00` with files in it (Zelda Echoes of Wisdom on the Deck). The copying made room for the folder and then "removed the old
file slot00", which is that new folder: the backup stopped halfway and the save was not sent. Each check is done in both directions (file to folder, folder to file).
1     Backup into the local folder: whole at once, no marker of a backup that stopped, the old save in Versions.
2     The same, straight to the NAS.
3     The local backup goes to the NAS with Sync: it arrives, and the next Syncs have nothing to do. (It failed at every Sync and left one more version each time.)
4     The same after a game that ends (push_to_nas).
5     Restore by hand puts the other layout back, with and without "also delete".
6     The other device fetches such a save with Sync all.
7     A power cut at any moment while such a save is put in place: the next start makes it whole.
8     The copies of the other Switch emulators get the new layout too.
9     A file or folder of which only the capitals of the name change (one file to Windows and to a NAS) is not lost: the backup here, on the NAS, and the save itself after a restore or a
      fetch. The new file was written and then removed as "the old one".
10    Restore from the menu of a pinned version, and of a conflict copy, leaves the program's own PINNED.txt out of the save folder, and does not call such a version different for it. When
      the save is one file, that text was written over the save itself.
11    A damaged backup on the NAS that is made right says so before it begins, and goes on saying how far it is (11.5 minutes without a word on 2026-12-23).
12    An error (no power cut) between two files of a restore: the save from before is back, also when a file had become a folder or the reverse.
13    You played after a power cut: a file that is new in the folder that would have to go, or the changed old file, is not removed.
Found by the random days and three attackers in the first form of this change:
14    An empty folder, or half a copy, that a power cut or a lost NAS left under such a name does not stop Sync for ever.
15    A new file that cannot be read now: nothing of the other emulator's save, or of the copy on the NAS, was removed yet.
16    A folder that cannot be removed gets the new capitals, so that the copy fits its record.
17    Files that the Exclude rules leave out, in a folder that has to go: they are kept with the save from before, and a restore that a power cut stopped is still finished.
18    A read-only file in such a folder does not stop a restore.
19    A save that is one file, and a backup of it that is a folder (a PS2 memory card can be both), and the reverse: refused, nothing changed; it said "complete".
20    A game's own file with the name PINNED.txt in a sub folder is restored as any other.
21    Linked programs (keep in step) get such a save too, and when that fails the old one is back.
22    A save from RomM that is laid out differently is refused before anything is written.
23    A disk that tells capitals apart (the Deck) beside a NAS that does not: a restore without "also delete" leaves no second file with other capitals. (Windows only, a folder with that
      property; skipped when Windows refuses it.)
24    A note of a power cut that 15.9.31 wrote and could not finish is finished.
Found by a second attack on the repaired form:
25    One file that cannot be sent at that moment: Sync all still sends the save in the same run, and no marker stays that would hold up the other device for two hours.
26    A game with a save place inside another one (save states in the save folder) can be restored.
27    A file that the Exclude rules leave out, kept in a Pre-restore version, does not go over the one that is here when that version is put back.
28    After a fetch a folder has the capitals that the other device gave it: with the old ones the next backup sent the save back under a name that the Deck's game does not open.
29    Linked programs: left-out files are kept too; when the copying fails the old save is back; one file against a folder is refused before anything goes; a folder that is a link stays one.
30    RomM: an empty folder, or one with only left-out files, where a file comes: refused before anything is written."""
import argparse, contextlib, io, json, os, shutil, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work); w = Path(work).resolve(); nas = w / "nas"; nas.mkdir(); res = []; D = {}
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {' / '.join(str(detail).split(chr(10)))[:900]}")
def check(name, test):
    try: report(name, *test())
    except Exception as error: report(name, False, f"{type(error).__name__}: {error}")
os.environ["GSM_GAME_LISTS"] = os.environ["GSM_SWITCH_GAMES"] = os.pathsep
fwd = lambda p: str(p).replace("\\", "/"); WAYS = ("ToFolder", "ToFile")
NAMES = [a + b for a in ("Local", "Direct", "Sync", "Push", "Hand", "HandKeep", "Fetch", "Cut0", "Cut1", "Cut2", "Cut3", "Cut4", "Copies", "Error", "Played") for b in WAYS] + ["Caps", "CapsNas", "CapsPush", "CapsHand", "CapsFetch", "Empty", "Half", "Unread", "Open", "LeftOut", "LeftCut", "ReadOnly", "CardFile", "CardFolder", "Own", "DeckCaps", "OldNote", "Once", "Nested", "LeftBack", "CapsBack", "LeftRomm", "Pinned", "OneFile", "Damaged"]
for dev, plat in (("PC", "Windows"), ("Deck", "SteamDeck")):
    d = w / dev; shutil.copytree(progdir, d); (w / f"local{dev}").mkdir(); key = "Source" + ("" if plat == "Windows" else plat)
    (d / "Games.json").write_text(json.dumps({"Settings": {"SharedConfig": False, "DeviceName": dev, "KeepInStep": False, "BackupRoots": {plat: fwd(nas)}, "FallbackRoots": {plat: fwd(w / f"local{dev}")}}, "Games": [{"Name": n, key: fwd(w / f"save{dev}" / n) + "/Mcd001.ps2" * (n in ("OneFile", "CardFile", "CardFolder")), "Exclude": ["*.log"] if n.startswith("Left") else [], **({"Locations": [{"Type": "Save", key: fwd(w / f"save{dev}" / n)}, {"Type": "States", key: fwd(w / f"save{dev}" / n / "states")}]} if n == "Nested" else {})} for n in NAMES]}))
    s = load(d, "tlayout" + dev); quiet(s); s.make_windows_shortcut = lambda *a: None; D[dev] = (s, plat)
sm, P = D["PC"]; clock = [time.time() - 90000]; tick = [0]
def stamp(author):                                          # each version its own second, without waiting for it
    tick[0] += 1; return time.strftime("%Y-%m-%d__%H-%M-%S", time.localtime(time.time() - 9000 + tick[0])) + "__" + author
for s, _ in D.values(): s.make_stamp = stamp
class Cut(BaseException): pass
FILES = {"slot00": "a", "slot01": "a", "keep.sav": "a"}; FOLDERS = {"slot00/main.bin": "b", "slot00/deep/maps.bin": "b", "slot01/main.bin": "b", "keep.sav": "b"}
SHAPES = {"ToFolder": (FILES, FOLDERS), "ToFile": (FOLDERS, FILES)}
# 16.0: a restore and a choice ask first whether a game is open (solving.something_runs). This Deck's list of programs is made up: only Steam's own screen runs
sys.path.insert(0, str(w / "Deck")); import pcwatch; pcwatch.proc_commands = lambda proc="/proc": [(5, ["/usr/bin/gamescope-wl", "--steam"])]
def hush(f, *a, **k):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out): return f(*a, **k)
def play(dev, n, files):
    clock[0] += 100; p = w / f"save{dev}" / n; shutil.rmtree(p, ignore_errors=True)
    for f, text in files.items(): (p / f).parent.mkdir(parents=True, exist_ok=True); (p / f).write_text(text); os.utime(p / f, (clock[0],) * 2)
rd = lambda p: {q.relative_to(p).as_posix(): q.read_text() for q in sorted(Path(p).rglob("*")) if q.is_file()} if Path(p).exists() else {}
live = lambda n, dev="PC": rd(w / f"save{dev}" / n); place = lambda n, root: sm.game_dir(root, n)
here = w / "localPC"; cur = lambda n, root=nas: rd(place(n, root) / "Current"); mark = lambda n, root=nas: (place(n, root) / sm.PUSH_MARKER).exists()
vers = lambda n, root=nas: [rd(v) for v in sorted((place(n, root) / "Versions").iterdir())] if (place(n, root) / "Versions").is_dir() else []
conf = lambda dev="PC": D[dev][0].load_config(); game = lambda n, dev="PC": next(g for g in conf(dev)["Games"] if g["Name"] == n)
def backup(n, root): return hush(sm.backup_game, game(n), conf()["Settings"], P, root, "PC", False, root == here)
def after(dev, n): s, p = D[dev]; return hush(s.post_game_backup, game(n, dev), conf(dev)["Settings"], p, dev)
def syncall(dev, n): s, p = D[dev]; hush(s.cmd_syncall, argparse.Namespace(yes=True, only=n, skip="", preview=False), conf(dev), p); quiet(s)
def sync():
    code = hush(sm.cmd_sync, argparse.Namespace(), conf(), P); quiet(sm); return code
def both(test): seen = [test(way, *SHAPES[way]) for way in WAYS]; return all(ok for ok, _ in seen), [d for _, d in seen]

def later(n):                                               # instead of waiting: this local backup was made a minute later
    m = place(n, here) / "meta.json"; data = json.loads(m.read_text(encoding="utf-8")); at = time.mktime(time.strptime(data["last_backup"][:19], "%Y-%m-%dT%H:%M:%S")) + 60
    data["last_backup"] = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(at)); m.write_text(json.dumps(data), encoding="utf-8")
def t1(root):
    def one(way, old, new):
        n = ("Local" if root == here else "Direct") + way; play("PC", n, old); first = backup(n, root); play("PC", n, new)
        try: second = backup(n, root)
        except OSError as error: second = type(error).__name__
        return (first, second) == ("backed_up",) * 2 and cur(n, root) == new and old in vers(n, root) and not mark(n, root) and live(n) == new, (way, second, sorted(cur(n, root)), "marker" if mark(n, root) else "")
    return both(one)
check("1 a backup in the local folder", lambda: t1(here))
check("2 a backup straight to the NAS", lambda: t1(nas))

def t3(way, old, new):
    n = "Sync" + way; play("PC", n, old); backup(n, here); sync(); up = cur(n) == old; play("PC", n, new); backup(n, here); later(n)
    codes = [sync()]; count = len(vers(n)); codes += [sync(), sync()]
    return up and codes == [0, 0, 0] and cur(n) == new and old in vers(n) and not mark(n) and len(vers(n)) == count, (way, up, codes, sorted(cur(n)), count, len(vers(n)))
check("3 Sync sends it, once", lambda: both(t3))

def t4(way, old, new):
    n = "Push" + way; play("PC", n, old); after("PC", n); up = cur(n) == old; play("PC", n, new); after("PC", n)
    return up and cur(n) == new and old in vers(n) + vers(n, here) and not mark(n), (way, up, sorted(cur(n)), "marker" if mark(n) else "")
check("4 after a game that ends", lambda: both(t4))

def by_hand(n, files, delete):
    """Restore from the menu: the point that holds these files."""
    config = conf(); points = sm.collect_restore_points(next(g for g in config["Games"] if g["Name"] == n), [("Main", nas), ("Local", here)])
    number = next(k for k, p in enumerate(points, 1) if {x: t for x, t in rd(p["path"]).items() if x != sm.PIN_FILE} == files)
    real, sm.ask = sm.ask, lambda q="": str(number) if q.startswith("Choose") else "YES" if "YES" in q else delete if "Also delete" in q else "n"
    try: code = hush(sm.cmd_restore, argparse.Namespace(game=n), config, P)
    finally: sm.ask = real; quiet(sm)
    return code
def t5(way, old, new):
    seen = []
    for n, delete in (("Hand" + way, "y"), ("HandKeep" + way, "n")):
        play("PC", n, old); backup(n, here); play("PC", n, new); backup(n, here); code = by_hand(n, old, delete); got = live(n)
        seen.append(code == 0 and (got == old if delete == "y" else all(got.get(k) == v for k, v in old.items())) and new in vers(n, here) + [cur(n, here)]); seen.append((delete, sorted(got)))
    return seen[0] and seen[2], (way, seen)
check("5 restore by hand", lambda: both(t5))

def ready(n, old, new):
    """The Deck has the old layout, in step with the NAS; the NAS has the PC's newer one."""
    play("Deck", n, old); after("Deck", n); syncall("PC", n); play("PC", n, new); after("PC", n)
    if n not in sm.waiting_conflicts("PC"): return cur(n) == new
    sm.keep_this_save(game(n), conf()["Settings"], P, "PC"); syncall("PC", n); return cur(n) == new      # laid out differently from another device's save: asked first (14.8.12)
def t6(way, old, new):
    n = "Fetch" + way; up = ready(n, old, new); syncall("Deck", n); s = D["Deck"][0]
    return up and live(n, "Deck") == new and cur(n) == new and not mark(n) and not s.waiting_conflicts("Deck").get(n), (way, up, sorted(live(n, "Deck")), s.waiting_conflicts("Deck").get(n))
check("6 the other device fetches it", lambda: both(t6))

def t7(way, old, new):
    s, p = D["Deck"]; seen = []; old = dict(old, **{"old.sav": "a"})      # one that no new file stands on: it goes at the very end
    for k in range(len(new) + 1):
        n = f"Cut{k}{way}"; up = ready(n, old, new); count, real, tidy, unlink = [0], s.put_in_place, shutil.rmtree, Path.unlink
        def put(*a):
            if count[0] == k: raise Cut()
            count[0] += 1; return real(*a)
        def gone(path, *a, **kw):                           # all files are in place, nothing old removed yet
            if path.name == "old.sav" and "saveDeck" in str(path): raise Cut()
            return unlink(path, *a, **kw)
        s.put_in_place = put; shutil.rmtree = lambda f, *a, **kw: None if "gsm-fetch-" in str(f) else tidy(f, *a, **kw)
        if k == len(new): Path.unlink = gone
        try: syncall("Deck", n); was = False
        except Cut: was = True
        finally: s.put_in_place, shutil.rmtree, Path.unlink = real, tidy, unlink; [t[1].close() for t in s.TURNS.values()]; s.TURNS.clear(); quiet(s)
        said = hush(s.finish_half_way, conf("Deck"), p); left = [x.name for x in (s.SCRIPT_DIR / "State").glob("*-halfway-*")]
        seen.append((k, up, was, said == [n], live(n, "Deck") == new, not left))
    return all(all(x[1:]) for x in seen), (way, seen)
check("7 a power cut in the middle", lambda: both(t7))

def t8(way, old, new):
    n = "Copies" + way; play("PC", n, new); other = w / "other" / n
    for f, text in old.items(): (other / f).parent.mkdir(parents=True, exist_ok=True); (other / f).write_text(text); os.utime(other / f, (clock[0] - 500,) * 2)
    g = dict(game(n), SwitchCopies=[{"emulator": "Other", "path": str(other)}]); done = hush(sm.keep_copies_in_step, g, conf()["Settings"], P, "PC", here)
    return done == 1 and rd(other) == new and live(n) == new and old in vers(n, here), (way, done, sorted(rd(other)))
check("8 the copies of the other emulators", lambda: both(t8))

low = lambda files: {k.lower(): v for k, v in files.items()}
def t9():
    seen = []; one, two = ({"Save.bin": "a", "Deep/Er.sav": "a", "x.sav": "a"}, {"save.bin": "b", "deep/er.sav": "b", "x.sav": "b"})
    for n, root in (("Caps", here), ("CapsNas", nas)):      # a backup here, and straight to the NAS
        play("PC", n, one); backup(n, root); play("PC", n, two)
        try: code = backup(n, root)
        except OSError as error: code = type(error).__name__
        seen.append((n, code == "backed_up" and cur(n, root) == two and one in vers(n, root) and not mark(n, root), code, cur(n, root)))
    n = "CapsPush"; play("PC", n, one); after("PC", n); play("PC", n, two); after("PC", n); g = place(n, nas); seen.append((n, cur(n) == two and sm.nas_copy_complete(g, sm.list_files(g / "Current", [], [])), cur(n)))
    n = "CapsHand"; play("PC", n, one); backup(n, here); play("PC", n, two); backup(n, here); by_hand(n, one, "y"); seen.append((n, low(live(n)) == low(one) and len(live(n)) == len(one), live(n)))
    n = "CapsFetch"; play("Deck", n, one); after("Deck", n); syncall("PC", n); play("PC", n, two); after("PC", n); syncall("Deck", n); seen.append((n, low(live(n, "Deck")) == low(two) == low(cur(n)) and len(live(n, "Deck")) == len(two), live(n, "Deck"), cur(n)))
    return all(s[1] for s in seen), [s for s in seen if not s[1]]
check("9 only the capitals of a name change", t9)

def t10():
    n = "Pinned"; play("PC", n, {"a.sav": "one"}); backup(n, here); play("PC", n, {"a.sav": "two"}); backup(n, here); version = next((place(n, here) / "Versions").iterdir()); (version / sm.PIN_FILE).write_text("before the boss")
    first = by_hand(n, {"a.sav": "one"}, "y"); a = live(n); again = by_hand(n, {"a.sav": "one"}, "y")      # the same save again: nothing to do
    play("PC", n, {"a.sav": "three"}); kept = sm.keep_conflict_copy(place(n, here), {"a.sav": w / "savePC" / n / "a.sav"}, "Deck", "both changed"); play("PC", n, {"a.sav": "four"})
    second = by_hand(n, {"a.sav": "three"}, "y"); b = live(n)
    return (first, again, second) == (0, 0, 0) and a == {"a.sav": "one"} and b == {"a.sav": "three"} and (version / sm.PIN_FILE).is_file() and (Path(kept) / sm.PIN_FILE).is_file(), (first, again, second, a, b)
def t10b():
    n = "OneFile"; f = w / "savePC" / n / "Mcd001.ps2"
    for text in ("one", "two"): play("PC", n, {"Mcd001.ps2": text}); backup(n, here)
    version = next((place(n, here) / "Versions").iterdir()); (version / sm.PIN_FILE).write_text("before the boss"); by_hand(n, {"Mcd001.ps2": "one"}, "y"); return live(n) == {"Mcd001.ps2": "one"}, live(n)
check("10b nor over a save that is one file", t10b)
check("10 PINNED.txt stays out of the save folder", t10)

def t11():
    n = "Damaged"; many = {f"f{k:02}.sav": "x" * 50 for k in range(30)}; play("PC", n, many); backup(n, here); sync(); folder = place(n, nas); (folder / "Current" / "f03.sav").write_text("?" * 50); (folder / "Current" / "f04.sav").unlink()
    note = sm.SCRIPT_DIR / "State" / "PC-checked.json"; note.write_text(json.dumps({folder.name: {"when": "2026-12-23T01:00:00", "bad": "its files are not the ones that were backed up"}})); said = []
    names = ("info", "warning"); real = {k: getattr(sm.log, k) for k in names}; copy = sm.copy_atomic; now, at = time.time, [0]
    for k in names: setattr(sm.log, k, lambda text, *a, **kw: said.append(text % a if a else text))
    sm.copy_atomic = lambda a, b: (at.__setitem__(0, at[0] + 2), said.append("copy"), copy(a, b))[2] if "Damaged" in str(b) else copy(a, b); time.time = lambda: now() + at[0]      # each file "takes" 2 seconds
    try: hush(sm.repair_damaged, place(n, here), folder, "PC")
    finally: time.time = now; sm.copy_atomic = copy; [setattr(sm.log, k, real[k]) for k in names]
    words = [s for s in said if s != "copy"]; first = said.index("copy") if "copy" in said else 0; steps = [s for s in said[first:] if " of 30" in s]
    return cur(n) == many and not mark(n) and not sm.known_damaged("PC", folder.name) and first > 0 and "30 file" in " ".join(said[:first]) and 3 <= len(steps) <= 10, words
check("11 a repair on the NAS says what it does", t11)
def halfway(n, new, stop, at):
    """A restore of the save `new` over the save that is here, stopped by `stop` before file number `at`."""
    count, real = [0], sm.put_in_place
    def put(*a):
        count[0] += 1
        if count[0] == at: raise stop
        return real(*a)
    sm.put_in_place = put; tidy = shutil.rmtree; shutil.rmtree = lambda f, *a, **k: None if stop.__class__ is Cut and "gsm-fetch-" in str(f) else tidy(f, *a, **k)
    try: by_hand(n, new, "n"); return False
    except (Cut, RuntimeError): return True
    finally: sm.put_in_place = real; shutil.rmtree = tidy; [t[1].close() for t in sm.TURNS.values()]; sm.TURNS.clear(); quiet(sm)
def t12(way, old, new):
    n = "Error" + way; play("PC", n, new); backup(n, here); play("PC", n, old); backup(n, here); seen = [(halfway(n, new, RuntimeError("made up"), k), live(n) == old, sorted(live(n))) for k in range(1, len(new) + 1)]
    return all(a and b for a, b, _ in seen), (way, seen)
check("12 an error between two files: the old save is back", lambda: both(t12))
def t13(way, old, new):
    n = "Played" + way; keep = dict(new, **{"zz.sav": "c"}); play("PC", n, keep); backup(n, here); play("PC", n, old); backup(n, here); count, real = [0], sm.put_in_place
    def first(*a): raise Cut()
    sm.put_in_place = first; tidy = shutil.rmtree; shutil.rmtree = lambda f, *a, **k: None if "gsm-fetch-" in str(f) else tidy(f, *a, **k)
    try: by_hand(n, keep, "n"); was = False
    except Cut: was = True
    finally: sm.put_in_place = real; shutil.rmtree = tidy; [t[1].close() for t in sm.TURNS.values()]; sm.TURNS.clear(); quiet(sm)
    mine = w / "savePC" / n / ("slot00" if way == "ToFolder" else "slot00/new.bin"); ok = mine.parent.is_dir()
    if ok and not mine.is_dir(): mine.write_text("played after the cut")
    hush(sm.finish_half_way, conf(), P); return was and ok and mine.is_file() and mine.read_text() == "played after the cut" and not list((sm.SCRIPT_DIR / "State").glob("*-halfway-*")), (way, was, live(n))
check("13 what you played after a power cut stays", lambda: both(t13))
def t14():
    n = "Empty"; play("PC", n, {"a.sav": "1"}); backup(n, here); sync(); c = place(n, nas) / "Current"; (c / "slot00" / "deep").mkdir(parents=True); play("PC", n, {"a.sav": "2", "slot00": "2"}); backup(n, here); later(n); one = [sync(), cur(n) == live(n), mark(n)]
    n = "Half"; play("PC", n, {"slot00/main.bin": "1", "a.sav": "1"}); backup(n, here); sync(); c = place(n, nas) / "Current"; (c / "slot00" / ("main.bin.a1b2c3" + sm.COPY_TEMP)).write_text("half")
    play("PC", n, {"a.sav": "2", "slot00": "2"}); backup(n, here); later(n); two = [sync(), cur(n)["slot00"] == "2" if "slot00" in cur(n) else None, mark(n), len(vers(n)), sync(), len(vers(n))]
    return one == [0, True, False] and two[:3] == [0, True, False] and two[3] == two[5], (one, two, cur("Half"))
check("14 what a cut-off copy left is not in the way", t14)
def t15():
    n = "Unread"; other = w / "other" / n; seen = []
    for old, new in (SHAPES["ToFolder"], SHAPES["ToFile"], ({"Save.bin": "a", "x": "a"}, {"save.bin": "b", "x": "b"})):
        shutil.rmtree(other, ignore_errors=True); play("PC", n, new); real, bad = sm.copy_whole, sorted(new)[-1]
        for f, text in old.items(): (other / f).parent.mkdir(parents=True, exist_ok=True); (other / f).write_text(text); os.utime(other / f, (clock[0] - 500,) * 2)
        def cannot(src, temp):
            if str(src).replace("\\", "/").endswith(bad): raise PermissionError("made up: open in another program")
            return real(src, temp)
        sm.copy_whole = cannot
        try: sm.mirror_folder(w / "savePC" / n, other); seen.append("no error")
        except PermissionError: seen.append((rd(other) == old, not [p for p in other.rglob("*") if p.name.endswith(sm.COPY_TEMP)]))
        finally: sm.copy_whole = real
    return all(s == (True, True) for s in seen), seen
check("15 a file that cannot be read: nothing was removed yet", t15)
def t16():
    n = "Open"; seen = []; one, two = {"Slot/a.sav": "a", "x": "a"}, {"slot/a.sav": "b", "x": "b"}; play("PC", n, one); backup(n, here); sync(); play("PC", n, two); real = Path.rmdir
    def open_(p):
        if p.name.lower() == "slot": raise PermissionError("made up: open in Explorer")
        return real(p)
    Path.rmdir = open_
    try: backup(n, here); later(n); code = sync()
    finally: Path.rmdir = real
    for root in (here, nas): g = place(n, root); seen.append((cur(n, root), sm.nas_copy_complete(g, sm.list_files(g / "Current", [], [])), mark(n, root)))
    return code == 0 and all(c == two and fits and not m for c, fits, m in seen), (code, seen)
check("16 a folder that stays gets the new capitals", t16)
def t17():
    n = "LeftOut"; play("PC", n, {"slot00": "1", "a.sav": "1", "z.sav": "1"}); backup(n, here); play("PC", n, {"slot00/main.bin": "2", "slot00/mine.log": "mine", "a.sav": "2", "z.sav": "2"}); backup(n, here)
    by_hand(n, {"slot00": "1", "a.sav": "1", "z.sav": "1"}, "n"); one = live(n) == {"slot00": "1", "a.sav": "1", "z.sav": "1"}; kept = any(v.get("slot00/mine.log") == "mine" and v.get("slot00/main.bin") == "2" for v in vers(n, here) + vers(n))
    n = "LeftCut"; play("PC", n, {"slot00": "1", "a.sav": "1", "z.sav": "1"}); backup(n, here); play("PC", n, {"slot00/main.bin": "2", "slot00/mine.log": "mine", "a.sav": "2", "z.sav": "2"}); backup(n, here)
    was = halfway(n, {"slot00": "1", "a.sav": "1", "z.sav": "1"}, Cut(), 2); hush(sm.finish_half_way, conf(), P); kept2 = any(v.get("slot00/mine.log") == "mine" for v in vers(n, here) + vers(n))
    return one and kept and was and live(n) == {"slot00": "1", "a.sav": "1", "z.sav": "1"} and kept2, (one, kept, was, live(n), kept2)
check("17 files that the rules leave out are kept", t17)
def t18():
    n = "ReadOnly"; one = {"slot00": "1", "a.sav": "1"}; play("PC", n, one); backup(n, here); play("PC", n, {"slot00/main.bin": "2", "slot00/b.bin": "2", "a.sav": "2"}); backup(n, here); f = w / "savePC" / n / "slot00" / "b.bin"; os.chmod(f, 0o444)
    try: by_hand(n, one, "y"); return live(n) == one, live(n)
    finally: [os.chmod(q, 0o666) for q in w.rglob("b.bin")]     # or the next run cannot empty this folder
check("18 a read-only file in the folder that goes", t18)
def t19():
    seen = []
    for n, first, second in (("CardFile", {"Mcd001.ps2/main": "1", "Mcd001.ps2/maps": "1"}, {"Mcd001.ps2": "2"}), ("CardFolder", {"Mcd001.ps2": "1"}, {"Mcd001.ps2/main": "2", "Mcd001.ps2/maps": "2"})):
        play("PC", n, first); backup(n, here); play("PC", n, second); backup(n, here); code = by_hand(n, {k.partition("/")[2] or k: v for k, v in first.items()}, "y"); seen.append((n, code, live(n) == second, live(n)))
    return all(code == 1 and same for _, code, same, _ in seen), seen
check("19 a save that is one file, a backup that is a folder", t19)
def t20():
    n = "Own"; one = {"a.sav": "1", "notes/PINNED.txt": "the game's own"}; play("PC", n, one); backup(n, here); play("PC", n, {"a.sav": "2", "notes/PINNED.txt": "newer"}); backup(n, here);
    points = sm.collect_restore_points(game(n), [("Main", nas), ("Local", here)]); k = next(i for i, p in enumerate(points, 1) if (Path(p["path"]) / "a.sav").read_text() == "1"); real, sm.ask = sm.ask, lambda q="": str(k) if q.startswith("Choose") else "YES" if "YES" in q else "y"
    try: hush(sm.cmd_restore, argparse.Namespace(game=n), conf(), P)
    finally: sm.ask = real; quiet(sm)
    f = w / "savePC" / n / "notes" / "PINNED.txt"; return f.is_file() and f.read_text() == "the game's own", f.exists()
check("20 a game's own PINNED.txt", t20)
def t21():
    import instep
    seen = []
    for k, (old, new) in enumerate((SHAPES["ToFolder"], SHAPES["ToFile"], ({"Deep/Er.sav": "a", "x": "a"}, {"deep/er.sav": "b", "x": "b"}), (dict(FILES, **{"Deep/Er.sav": "a"}), dict(FOLDERS, **{"deep/er.sav": "b"})))):
        for fail in (False, True):
            a, b = w / "step" / f"{k}{fail}a", w / "step" / f"{k}{fail}b"
            for folder, files, age in ((a, new, 0), (b, old, 500)):
                for f, text in files.items(): (folder / f).parent.mkdir(parents=True, exist_ok=True); (folder / f).write_text(text); os.utime(folder / f, (clock[0] - age,) * 2)
            group = {"name": f"G{k}{fail}", "title": "", "exclude": [], "copies": [{"name": "a", "path": a, "process": []}, {"name": "b", "path": b, "process": []}]}; see = {c["name"]: instep.look(sm, c, []) for c in group["copies"]}
            real, calls = instep.look, [0]
            if fail: instep.look = lambda *x: dict(real(*x), digest="made up")      # the check after the copying says no: the old files must come back
            try: hush(instep.bring, sm, group, group["copies"][0], group["copies"][1], see); done = "copied"
            except OSError: done = "put back"
            finally: instep.look = real
            seen.append((k, fail, done, rd(b) == (old if fail else new) and done == ("put back" if fail else "copied")))
    return all(s[3] for s in seen), seen
check("21 linked programs", t21)
def t22():
    import romm, zipfile
    n = "LeftOut"; seen = []
    for old, new in SHAPES.values():
        play("PC", n, old); blob = io.BytesIO()
        with zipfile.ZipFile(blob, "w") as z: [z.writestr(f, text) for f, text in new.items()]
        g = game(n); save_set = sm.get_save_set(g, conf()["Settings"], P); files = save_set.files([], []); api = argparse.Namespace(call=lambda *a, **k: blob.getvalue())
        said = hush(romm.do_download, sm, api, {"links": {n: {}}, "base": {}}, g, {"remote": {"id": 1}, "path": w / "savePC" / n, "payload": {"kind": "zip", "files": files, "save_set": save_set, "stem": n}}, conf()["Settings"], P, "PC")
        seen.append((said, live(n) == old))
    return all(said.startswith("NOT fetched") and "laid out differently" in said and same for said, same in seen), seen
check("22 a save from RomM with another layout", t22)
def t23():
    import subprocess
    if os.name != "nt": return True, "every folder here tells capitals apart: check 9 does it"
    n = "DeckCaps"; folder = w / "saveDeck" / n; folder.mkdir(parents=True)
    if subprocess.run(["fsutil", "file", "setCaseSensitiveInfo", str(folder), "enable"], capture_output=True).returncode: return True, "skipped: Windows refuses such a folder here"
    s, p = D["Deck"]; t = time.time() - 5000
    def save(files):
        for f in list(folder.iterdir()): f.unlink()
        for f, text in files.items(): (folder / f).write_text(text); os.utime(folder / f, (t + 100 * int(text),) * 2)
    bk = lambda: hush(s.backup_game, game(n, "Deck"), conf("Deck")["Settings"], p, w / "localDeck", "Deck", False, True)
    save({"Save.bin": "1", "x": "1"}); bk(); save({"save.bin": "2", "x": "2"}); bk(); points = s.collect_restore_points(game(n, "Deck"), [("Main", nas), ("Local", w / "localDeck")])
    k = next(i for i, q in enumerate(points, 1) if rd(q["path"]).get("x") == "1"); real, s.ask = s.ask, lambda q="": str(k) if q.startswith("Choose") else "YES" if "YES" in q else "n"
    try: hush(s.cmd_restore, argparse.Namespace(game=n), conf("Deck"), p)
    finally: s.ask = real; quiet(s)
    names = sorted(os.listdir(folder)); return names == ["Save.bin", "x"] and live(n, "Deck") == {"Save.bin": "1", "x": "1"}, names      # Path.rglob would hide the second name here
check("23 the Deck's disk tells capitals apart", t23)
def t24():
    n = "OldNote"; old, new = {"a.sav": "2", "slot00/main.bin": "2", "z.sav": "2"}, {"a.sav": "1", "slot00": "1", "z.sav": "1"}; play("PC", n, new); backup(n, here); play("PC", n, old); backup(n, here); was = halfway(n, new, Cut(), 1)
    note = next((sm.SCRIPT_DIR / "State").glob("*-halfway-*")); info = json.loads(note.read_text(encoding="utf-8")); folder = w / "savePC" / n / "slot00"; seen = folder.stat()
    for f in info["files"]:
        if Path(f[1]) == folder: f[2] = [seen.st_size, seen.st_mtime]         # as 15.9.31 noted a folder
    note.write_text(json.dumps(info), encoding="utf-8"); hush(sm.finish_half_way, conf(), P); return was and live(n) == new and not note.exists(), (was, live(n))
check("24 a note of 15.9.31", t24)
def t25():
    n = "Once"; play("PC", n, {"a.sav": "1", "b.sav": "1"}); after("PC", n); syncall("Deck", n); play("PC", n, {"a.sav": "2", "b.sav": "2"}); backup(n, here); later(n); real, left = sm.copy_whole, [1]
    def once(src, temp):
        if left[0] and str(src).endswith("b.sav") and "nas" in str(temp): left[0] = 0; raise PermissionError("made up: the NAS refuses it once")
        return real(src, temp)
    sm.copy_whole = once
    try: syncall("PC", n)
    finally: sm.copy_whole = real
    first = cur(n) == live(n) and not mark(n); syncall("Deck", n); return left == [0] and first and live(n, "Deck") == live(n), (left, first, cur(n), mark(n), live(n, "Deck"))
check("25 one file that cannot be sent at that moment", t25)
def t26():
    n = "Nested"; one, two = {"a.sav": "1", "states/s1": "1"}, {"a.sav": "2", "states/s1": "2"}; play("PC", n, one); backup(n, here); play("PC", n, two); backup(n, here)
    points = sm.collect_restore_points(game(n), [("Main", nas), ("Local", here)]); point = next(q for q in points if (Path(q["path"]) / "Save" / "a.sav").read_text() == "1"); said = hush(sm.restore_version, game(n), point["path"], conf(), P); return live(n) == one, (said, live(n))
check("26 a save place inside another one", t26)
def t27():
    n = "LeftBack"; one, two = {"slot00": "1", "a.sav": "1"}, {"slot00/main.bin": "2", "slot00/mine.log": "old", "a.sav": "2"}; play("PC", n, one); backup(n, here); play("PC", n, two); backup(n, here); by_hand(n, one, "y")
    snap = next(v for root in (nas, here) if (place(n, root) / "Versions").is_dir() for v in (place(n, root) / "Versions").iterdir() if "PreRestore" in v.name); kept = "slot00/mine.log" in rd(snap)
    play("PC", n, {"slot00/main.bin": "3", "slot00/mine.log": "NEW", "a.sav": "3"}); backup(n, here); hush(sm.restore_version, game(n), snap, conf(), P); return kept and live(n) == dict(two, **{"slot00/mine.log": "NEW"}), (kept, live(n))
check("27 a left-out file of an older time does not go over the new one", t27)
def t28():
    n = "CapsBack"; play("Deck", n, {"Slot/a.sav": "1", "x": "1"}); after("Deck", n); syncall("PC", n); play("Deck", n, {"slot/a.sav": "2", "x": "2"}); after("Deck", n); syncall("PC", n); names = os.listdir(w / "savePC" / n); return live(n) == {"slot/a.sav": "2", "x": "2"} and "slot" in names, (names, live(n))
check("28 the capitals of a folder after a fetch", t28)
def t29():
    import instep, subprocess
    seen = {}
    def two(name, a_files, b_files, exclude=(), change=None):
        a, b = w / "step2" / (name + "a"), w / "step2" / (name + "b")
        for folder, files, age in ((a, a_files, 0), (b, b_files, 500)):
            if isinstance(files, str): folder.parent.mkdir(parents=True, exist_ok=True); folder.write_text(files); os.utime(folder, (clock[0] - age,) * 2); continue
            for f, text in files.items(): (folder / f).parent.mkdir(parents=True, exist_ok=True); (folder / f).write_text(text); os.utime(folder / f, (clock[0] - age,) * 2)
        if change: change(b)
        group = {"name": name, "title": "", "exclude": list(exclude), "copies": [{"name": k, "path": q, "process": []} for k, q in (("a", a), ("b", b))]}; see = {c["name"]: instep.look(sm, c, group["exclude"]) for c in group["copies"]}
        try: hush(instep.bring, sm, group, group["copies"][0], group["copies"][1], see); done = "copied"
        except OSError as error: done = "refused" if "single file" in str(error) else "failed"
        return done, b.read_text() if b.is_file() else rd(b), rd(sm.SCRIPT_DIR / "Backups" / "Keep in step" / sm.safe_name(name))
    done, got, kept = two("excl", {"slot00": "2", "k": "2"}, {"slot00/main.bin": "1", "slot00/mine.log": "mine", "k": "1"}, ["*.log"]); seen["left out"] = done == "copied" and got == {"slot00": "2", "k": "2"} and "mine" in kept.values()
    done, got, kept = two("excl2", {"slot00/main.bin": "2", "k": "2"}, {"slot00": "mine", "k": "1"}, ["slot00"]); seen["left out 2"] = done == "copied" and "mine" in kept.values()
    done, got, _ = two("card", "one file", {"main": "1", "maps": "1"}); seen["card"] = done == "refused" and got == {"main": "1", "maps": "1"}
    done, got, _ = two("card2", {"main": "1", "maps": "1"}, "one file"); seen["card 2"] = done == "refused" and got == "one file"
    real, left = sm.copy_atomic, [1]
    def fails(src, dst):
        if left[0] and Path(dst).name == "z": left[0] = 0; raise PermissionError("made up: open")
        return real(src, dst)
    sm.copy_atomic = fails
    try: done, got, _ = two("open", {"n": "2", "z": "2"}, {"o": "1", "z": "1"})
    finally: sm.copy_atomic = real
    seen["open"] = done == "failed" and got == {"o": "1", "z": "1"}
    if os.name == "nt":
        away = w / "step2" / "away"; away.mkdir(parents=True); (away / "old.sav").write_text("1"); (away / "mine.log").write_text("mine")
        link = lambda b: subprocess.run(["cmd", "/c", "mklink", "/J", str(b / "slot"), str(away)], capture_output=True)
        done, got, _ = two("link", {"slot/new.sav": "2", "k": "2"}, {"k": "1"}, ["*.log"], link); seen["link"] = done == "copied" and sorted(os.listdir(away)) == ["mine.log", "new.sav"]
    return all(seen.values()), seen
check("29 linked programs, more ways", t29)
def t30():
    import romm, zipfile
    n = "LeftRomm"; seen = []
    for what in ("empty folder", "left out"):
        play("PC", n, {"a.sav": "1"}); (w / "savePC" / n / "slot00").mkdir(); 
        if what == "left out": (w / "savePC" / n / "slot00" / "mine.log").write_text("mine")
        before = live(n); blob = io.BytesIO()
        with zipfile.ZipFile(blob, "w") as z: z.writestr("a.sav", "2"); z.writestr("slot00", "2")
        g = game(n); save_set = sm.get_save_set(g, conf()["Settings"], P); files = save_set.files([], ["*.log"]); api = argparse.Namespace(call=lambda *a, **k: blob.getvalue())
        said = hush(romm.do_download, sm, api, {"links": {n: {}}, "base": {}}, g, {"remote": {"id": 1}, "path": w / "savePC" / n, "payload": {"kind": "zip", "files": files, "save_set": save_set, "stem": n}}, conf()["Settings"], P, "PC"); seen.append((what, said[:60], live(n) == before))
    return all(said.startswith("NOT fetched") and same for _, said, same in seen), seen
check("30 RomM and a folder that no list names", t30)
print("\n".join(res)); sys.stdout.flush()
