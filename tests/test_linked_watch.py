"""15.9.25 checks: the watcher and games that are linked in two programs (StepGroups) without a Switch title. What and why (made-up game, programs and NAS in a temporary
folder): you play in the linked program (a recomp); the watcher brought its save into the emulator's folder, said "no save changed", and made no backup: the newest
save was only on this device until the next Backup all or Sync all. Found by random days (options watch steps launches).
1     Played in the linked program: in step and backed up. 2 Played in the first program: as before.
3     The linked program was open, but nothing was saved: no step, no backup.
4     The linked program stays open and its save rests: backed up as well, as for any other game.
5     Two entries, one for each of the folders: both are backed up. 6 A folder per game (PerFolder): the entry of the whole emulator is backed up.
7     The entry's program names and the folder that is backed up are what they were: only the look for changes knows the other folder."""
import contextlib, io, json, os, shutil, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work); w = Path(work).resolve(); (w / "nas").mkdir(); (w / "local").mkdir(); d = w / "PC"; shutil.copytree(progdir, d); res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {' / '.join(str(detail).split(chr(10)))[:500]}")
os.environ["GSM_GAME_LISTS"] = os.environ["GSM_SWITCH_GAMES"] = os.pathsep
fwd = lambda p: str(p).replace("\\", "/"); f = lambda *x: w.joinpath("saves", *x)
def put(folder, text, when): folder.mkdir(parents=True, exist_ok=True); (folder / "a.sav").write_text(text); os.utime(folder / "a.sav", (when, when))
now = [time.time() - 50000]
for p in (("emu", "One"), ("port", "One"), ("emu", "Two"), ("port", "Two"), ("citra", "0001"), ("azahar", "0001")): put(f(*p), "old", now[0] - 9000)
copy = lambda n, p, exe: {"Name": n, "Path": fwd(p), "Process": [exe]}
st = {"SharedConfig": False, "DeviceName": "PC", "BackupRoots": {"Windows": fwd(w / "nas")}, "FallbackRoots": {"Windows": fwd(w / "local")}, "WaitAfterGameExitSeconds": 1, "StepGroups": [
    {"Name": "One", "Copies": [copy("Emu", f("emu", "One"), "emuone"), copy("Port", f("port", "One"), "portone")]}, {"Name": "Two", "Copies": [copy("Emu", f("emu", "Two"), "emutwo"), copy("Port", f("port", "Two"), "porttwo")]},
    {"Name": "3DS", "PerFolder": True, "Copies": [copy("Citra", f("citra"), "citra"), copy("Azahar", f("azahar"), "azahar")]}]}
(d / "Games.json").write_text(json.dumps({"Settings": st, "Games": [{"Name": "One", "Source": fwd(f("emu", "One")), "Process": "emuone"}, {"Name": "Two emu", "Source": fwd(f("emu", "Two"))}, {"Name": "Two port", "Source": fwd(f("port", "Two"))},
                                                                    {"Name": "All of Citra", "Source": fwd(f("citra"))}]}))
sm = load(d, "tlwatch"); quiet(sm); sys.path.insert(0, str(d)); import pcwatch
sm.process_running_any = lambda names: False
with contextlib.redirect_stdout(io.StringIO()): sm.step_now(st, "Windows", "the first time: all are the same")
open_now, did = set(), []
def command(*words):
    did.append(words)
    if words[0] == "instep":
        with contextlib.redirect_stdout(io.StringIO()): sm.step_now(st, "Windows", "watcher")
    return 0
watcher = pcwatch.Watcher(sm, "Windows", running=lambda: (set(open_now), set()), clock=lambda: now[0], command=command, notice=lambda *a: None, helper=lambda *a: None, files=lambda *a: {}); watcher.next_fetch = float("inf")
def looks(n, pause=6):
    for _ in range(n): watcher.look(); now[0] += pause
def session(program, folder=None, stays=False):
    """The program opens, saves, and closes (or stays open for a quarter of an hour). What the watcher started, without the order of the games."""
    did.clear(); open_now.add(program); looks(2); now[0] += 60
    if folder: put(folder, f"new {now[0]}", now[0])
    if stays: looks(10, 90); x = sorted(did); open_now.clear(); looks(8); return x
    open_now.clear(); looks(8); return sorted(did)
text = lambda *p: (f(*p) / "a.sav").read_text(); STEP = ("instep", "--yes")
a = session("portone", f("port", "One")); report("1 played in the linked program: in step, then backed up", a == [("backup", "One"), STEP] and text("emu", "One") == text("port", "One") != "old", (a, text("emu", "One")))
a = session("emuone", f("emu", "One")); report("2 played in the first one: as before", a == [("backup", "One"), STEP] and text("emu", "One") == text("port", "One"), a)
a = session("portone"); report("3 nothing saved: nothing to do", a == [], a)
a = session("portone", f("port", "One"), True); report("4 still open, its save rests: backed up", ("backup", "One") in a, a)
a = session("porttwo", f("port", "Two")); report("5 an entry for each folder: both are backed up", a == [("backup", "Two emu"), ("backup", "Two port"), STEP], a)
a = session("azahar", f("azahar", "0001")); report("6 a folder per game: the whole emulator's entry", a == [("backup", "All of Citra"), STEP] and text("citra", "0001") == text("azahar", "0001"), a)
g = watcher.games["One"]; report("7 the entry itself is as it was", sm.process_names(g) == ["emuone"] and str(sm.resolve_source(g, st, "Windows")).replace("\\", "/") == fwd(f("emu", "One")) and watcher.paths["One"][0] == f("emu", "One"), watcher.paths["One"])
print("\n".join(res))
