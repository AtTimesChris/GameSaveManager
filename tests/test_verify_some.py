"""15.9.10 checks (TODO 19): a few backups on the NAS are read and compared each day. What and why (made-up games and NAS in a temporary folder):
1     Right backups are called right, and it only reads: no file on the NAS changes.
2-3   A file that changed after the backup, and a save that is a zip of itself, are found and named; the exit code says so.
4     Repaired by the next backup: the next look takes it off the list.
5     The ones not looked at for the longest time come first, a few each time, so all of them get their turn; a game that is gone leaves the notes.
6     Nothing is said about a backup that is being sent just now, or about a NAS that is not there.
7     The limits: number, time and size.
8     The watcher: once a day, only while nothing is open; a damaged backup is a problem that stays until it is right again.
9     The health check counts them.
10-12 (15.9.12) A damaged copy is made right. Its record still fits the save, so every comparison said "no changes": three games of the user had an empty folder on the NAS
      for two months. Now a backup, Sync all and the backup after a game put the files back when this device has that very save; what was there goes to Versions.
13    When this device has another save by now, nothing is put back over it: the usual backup replaces the damaged copy, or the usual question comes.
14-16 (15.9.13) No false alarm: files of an older layout beside the folders of a game with two save places, and an old backup that no game uses (three such on the
      user's NAS). A run that is stopped has noted what it had looked at.
17-19 (16.0) A false alarm of the user's log: a copy that held no files was put right the same day, not by this program; the next morning the watcher told the old note as a damage of now, for the run began
      with the ones not looked at for the longest time and never came to it. Now a copy that is noted as not right is read again first in every run, whatever the limits: right = the problem is gone by
      itself, still wrong = told again. When nobody could look (a game was opened at once, an upload is on its way) the old note is no news; it stays until a look finds it right. An empty folder on the NAS
      is still told, and a large damaged copy does not take the turn of the others."""
import argparse, contextlib, io, json, os, shutil, sys, time, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work); w = Path(work).resolve(); nas, local = w / "nas", w / "local"; nas.mkdir(); local.mkdir(); res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {' / '.join(str(detail).split(chr(10)))[:500]}")
def check(name, test):
    try: report(name, *test())
    except Exception as error: report(name, False, f"{type(error).__name__}: {error}")
os.environ["GSM_GAME_LISTS"] = os.environ["GSM_SWITCH_GAMES"] = os.pathsep; os.environ.setdefault("APPDATA", str(w))
fwd = lambda p: str(p).replace("\\", "/"); NAMES = [f"Game {n}" for n in range(6)]; P = "Windows"; d = w / "PC"; shutil.copytree(progdir, d)
(d / "Games.json").write_text(json.dumps({"Settings": {"SharedConfig": False, "DeviceName": "PC", "KeepInStep": False, "PcWatch": True, "BackupRoots": {P: fwd(nas)}, "FallbackRoots": {P: fwd(local)}}, "Games": [{"Name": n, "Source": fwd(w / "s" / n), "Process": n.lower().replace(" ", "")} for n in NAMES]}))
sm = load(d, "tsome"); quiet(sm); sm.make_windows_shortcut = lambda *a: None; sys.path.insert(0, str(d)); sys.modules["savemanager"] = sm; import healthcheck as h, pcwatch
def hush(f, *a, **k):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out): got = f(*a, **k)
    return got, out.getvalue()
c = sm.load_config(); st = c["Settings"]; G = {g["Name"]: g for g in c["Games"]}
def play(n, text): p = w / "s" / n / "slot.sav"; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(text)
back = lambda n: hush(sm.backup_game, G[n], st, P, nas, "PC", False, False)
for n in NAMES: play(n, "one " + n); back(n)
some = lambda **k: hush(h.verify_some, sm, c, P, **dict({"again": 0}, **k)); notes = lambda: h.read_checked(sm, "PC")
def age(n, days): data = notes(); data[n]["when"] = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(time.time() - days * 86400)); h.checked_file(sm, "PC").write_text(json.dumps(data))
tree = lambda: {str(p): (p.read_bytes(), p.stat().st_mtime_ns) for p in nas.rglob("*") if p.is_file()}
def one(): before = tree(); code, text = some(); return code == 0 and "6 backup(s)" in text and "All of them are right" in text and tree() == before and len(notes()) == 6, (code, text)
check("1 right backups: said so, nothing on the NAS changes", one)
def two(): (nas / "Game 1" / "Current" / "slot.sav").write_text("bits that fell over"); code, text = some(); return code == 2 and "Game 1: its files are not the ones" in text and notes()["Game 1"]["bad"] and not notes()["Game 2"]["bad"], text
check("2 a backup whose file changed is found", two)
def three():
    inner = io.BytesIO()
    with zipfile.ZipFile(inner, "w") as z: z.writestr(zipfile.ZipInfo("slot.sav", h.part_of(sm, "romm").ZIP_STAMP), "the save")      # as romm.zip_bytes makes it
    (w / "s" / "Game 3" / "slot.sav").write_bytes(inner.getvalue()); back("Game 3"); code, text = some(); return code == 2 and "Game 3: the save in it is a zip of itself" in text, text
check("3 a save that is a zip of itself is found", three)
def four(): play("Game 3", "whole again"); back("Game 3"); play("Game 1", "played on"); back("Game 1"); code, text = some(); return code == 0 and not any(e["bad"] for e in notes().values()), (code, text)
check("4 after the next backup it is right again", four)
def five():
    for k, n in enumerate(NAMES): age(n, k + 1)
    some(games=2); fresh_ = {n for n, e in notes().items() if e["when"][:10] == time.strftime("%Y-%m-%d")}; shutil.rmtree(nas / "Game 0"); some(games=2); return fresh_ == {"Game 5", "Game 4"} and "Game 0" not in notes(), (fresh_, notes())
check("5 the longest not looked at first, a few each time; a game that is gone leaves the notes", five)
def six():
    f = nas / "Game 2" / "Current" / "slot.sav"; f.write_text("half"); m = nas / "Game 2" / sm.PUSH_MARKER; m.write_text(json.dumps({"device": "Deck"})); code, text = some(); m.unlink(); f.write_text("one Game 2"); away = w / "away"; nas.rename(away)
    try: gone, said = some()
    finally: away.rename(nas)
    return code == 0 and "Game 2:" not in text and gone == 0 and "not reachable" in said, (text, said)
check("6 nothing is said about one that is being sent, or without the NAS", six)
def seven(): a, b, e = some(games=3)[1], some(seconds=-1)[1], some(size=0)[1]; return "3 backup(s)" in a and "0 backup(s)" in b and "1 backup(s)" in e, (a, b, e)
check("7 number, time and size are limits", seven)
def eight():
    now, ran, said = [time.time()], [], []; h.checked_file(sm, "PC").unlink(missing_ok=True)
    def command(*words): ran.append(words); return some()[0] if words[:1] == ("verify",) else 0
    names = set(); x = pcwatch.Watcher(sm, running=lambda: (set(names), {1}), clock=lambda: now[0], command=command, notice=lambda *a: said.append(a[-1]))
    look = lambda: hush(x.check_some, now[0]); names.add("game1"); hush(x.look); look(); opened = list(ran); names.clear(); x.open.clear(); (nas / "Game 4" / "Current" / "slot.sav").write_text("fell over"); look(); first = list(ran); told = [t for t in said if "Game 4" in t]; kept = "damaged Game 4" in x.troubles
    look(); again = list(ran); play("Game 4", "new"); back("Game 4"); now[0] += 90000; look()
    return opened == [] and first == [("verify", "--some")] == again and told and kept and len(ran) == 2 and "damaged Game 4" not in x.troubles, (opened, first, again, told, kept, ran, list(x.troubles))
check("8 the watcher: once a day, not while a game is open, told and kept until it is right", eight)
def nine(): text = hush(h.check_pending, sm, c, P)[1]; return "were read and compared in the last 30 days, none not right" in " ".join(text.split()), text
check("9 the health check counts them", nine)
cur = lambda n: {p.relative_to(nas / n / "Current").as_posix(): p.read_text() for p in (nas / n / "Current").rglob("*") if p.is_file()}
damage = lambda n: any(k == n and e["bad"] for k, e in notes().items())
def syncall(): hush(sm.cmd_syncall, argparse.Namespace(yes=True, only="", skip="", preview=False), c, P); quiet(sm)
def ten(): n = "Game 2"; back(n); (nas / n / "Current" / "slot.sav").unlink(); before = back(n)[0], cur(n); some(); found = damage(n); got = back(n)[0]; return before == ("unchanged", {}) and found and got == "backed_up" and cur(n) == {"slot.sav": "one Game 2"} and not damage(n) and some()[0] == 0, (before, found, got, cur(n))
check("10 an emptied copy: the next backup fills it again", ten)
def eleven():
    n = "Game 5"; back(n); f = nas / n / "Current" / "slot.sav"; when = f.stat().st_mtime; f.write_text("fell over "); os.utime(f, (when,) * 2); some(); found = damage(n); syncall()
    kept = [q.read_text() for q in (nas / n / "Versions").rglob("slot.sav")] if (nas / n / "Versions").is_dir() else []; return found and cur(n) == {"slot.sav": "one Game 5"} and "fell over " in kept and not damage(n) and not sm.waiting_conflicts("PC"), (found, cur(n), kept)
check("11 a changed copy: Sync all puts it right, what was there is in Versions", eleven)
def twelve():
    n = "Game 4"; hush(sm.post_game_backup, G[n], st, P, "PC"); (nas / n / "Current" / "slot.sav").unlink(); some(); found = damage(n); hush(sm.post_game_backup, G[n], st, P, "PC"); return found and cur(n) == {"slot.sav": (w / "s" / n / "slot.sav").read_text()} and not damage(n), (found, cur(n))
check("12 the backup after a game puts it right as well", twelve)
def thirteen():
    n = "Game 1"; back(n); m = sm.read_meta(nas / n); m["last_device"] = "Deck"; sm.write_json_atomic(nas / n / "meta.json", m); f = nas / n / "Current" / "slot.sav"; f.write_text("fell over"); some(); found = damage(n); play(n, "played on"); got = back(n)[0]
    return found and got == "backed_up" and cur(n) == {"slot.sav": "played on"} and not damage(n) and not sm.waiting_conflicts("PC"), (found, got, cur(n), sm.load_conflicts("PC"))
check("13 with a newer save here the usual backup replaces the damaged copy", thirteen)
def fourteen():
    n = "Two places"; g = {"Name": n, "Locations": [{"Type": "Save", "Source": fwd(w / "s" / n / "A")}, {"Type": "State", "Source": fwd(w / "s" / n / "B")}]}; c["Games"].append(g); G[n] = g; [((w / "s" / n / k).mkdir(parents=True), (w / "s" / n / k / "x.sav").write_text(k)) for k in "AB"]
    back(n); (nas / n / "Current" / "old card.mcd").write_text("from an older layout"); code, text = some(); right = not damage(n); (nas / n / "Current" / "State" / "x.sav").write_text("?"); some(); return right and damage(n), text
check("14 files of an older layout beside its save places are no damage, a changed file in them is", fourteen)
def fifteen(): old = nas / "Whole emulator" / "Current"; old.mkdir(parents=True); (old / "a").write_text("a"); (old.parent / "meta.json").write_text(json.dumps({"digest": "0" * 64, "file_count": 9})); some(); return "Whole emulator" not in notes(), notes()
check("15 an old backup that no game uses is left out", fifteen)
def sixteen():
    h.checked_file(sm, "PC").unlink(); real, seen = h.what_is_wrong, []
    def stops(*a, **k):
        seen.append(1)
        if len(seen) == 3: raise KeyboardInterrupt
        return real(*a, **k)
    h.what_is_wrong = stops
    try: some()
    except KeyboardInterrupt: pass
    finally: h.what_is_wrong = real
    return len(notes()) == 2, notes()
check("16 a run that is stopped has noted the games before", sixteen)
def day(x, now, said):
    """The watcher's look of the next day: what it told."""
    now[0] += 90000; del said[:]; os.utime(h.checked_file(sm, "PC"), (now[0] - 90000,) * 2); hush(x.check_some, now[0]); return [t for t in said if "damaged" in t]
def clean():
    (nas / "Two places" / "Current" / "State" / "x.sav").write_text("B"); [(play(n, "fresh " + n), back(n)) for n in NAMES if n != "Game 0"]; h.checked_file(sm, "PC").unlink(missing_ok=True); some(); now, said, how = [time.time()], [], {"games": 1}
    x = pcwatch.Watcher(sm, running=lambda: (set(), {1}), clock=lambda: now[0], command=lambda *words: some(**how)[0] if words[:1] == ("verify",) else 0, notice=lambda *a: said.append(a[-1])); hush(x.look); x.troubles.clear(); return x, now, said, how
def seventeen():
    x, now, said, how = clean(); n = "Game 3"; [age(k, 9) for k in NAMES if k in notes() and k != n]; age(n, 20); f = nas / n / "Current" / "slot.sav"; text = f.read_text(); f.unlink(); first = day(x, now, said); there = "damaged " + n in x.troubles
    again = day(x, now, said); kept = "damaged " + n in x.troubles; f.write_text(text); after = day(x, now, said); return len(first) == 1 and "it holds no files" in first[0] and there and kept and after == [] and not x.troubles and not damage(n), (first, again, after, list(x.troubles))
check("17 a copy that was not right is read again first: on the list while it is so, gone when it is right", seventeen)
def eighteen():
    x, now, said, how = clean(); n = "Game 3"; f = nas / n / "Current" / "slot.sav"; text = f.read_text(); f.unlink(); some(); some(games=0); x.troubles.clear(); how["opened"] = lambda: "a game"; opened = day(x, now, said); kept = damage(n); code, words = some(opened=lambda: "a game"); del how["opened"]
    m = nas / n / sm.PUSH_MARKER; m.write_text(json.dumps({"device": "Deck"})); sending = day(x, now, said); m.unlink(); still = damage(n); told = day(x, now, said); f.write_text(text); gone = day(x, now, said)
    return opened == sending == gone == [] and kept and still and code == 0 and "not looked at now: " + n in words and len(told) == 1 and not damage(n) and not x.troubles, (opened, words, sending, told, gone)
check("18 a copy that nobody could look at now is no news, and is not forgotten", eighteen)
def nineteen():
    clean(); n = "Game 3"; (nas / n / "Current" / "slot.sav").write_bytes(b"x" * 5000); some(); [age(k, 5) for k in notes()]; age(n, 1); a = some(games=2)[1]; b = some(size=100)[1]; old = [e["when"][:10] for k, e in notes().items() if k != n]
    return "3 backup(s)" in a and n + ":" in a and n + ":" in b and "1 backup(s)" not in b and sum(o == time.strftime("%Y-%m-%d") for o in old) >= 3, (a, b, old)
check("19 the others get their turn beside it", nineteen)
print("\n".join(res))
