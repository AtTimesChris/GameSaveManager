"""15.1.0 checks: the PC watcher (pcwatch.py) with an invented program list and clock: a closed program is brought in step and
backed up once, friends and 'launch' are respected, a save still being written waits, an open program only gets a backup, newer
saves are fetched only when nothing is open, problems give one notice; plus search names, launcher recomps and the L tip."""
import argparse, contextlib, io, json, os, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work)
res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {' / '.join(str(detail).split(chr(10)))[:500]}")
fwd = lambda p: str(p).replace(chr(92), "/")
w = Path(work); nas, local = w / "nas", w / "local"; nas.mkdir(); local.mkdir()
d = w / "PC"; shutil.copytree(progdir, d)
T, A = 1_700_000_000, "0400486024DEC000"
prof, recomp, plainsave, flat = w / "lichii", w / "recomp" / "save", w / "steamgame", w / "single"
def put(folder, files, when):
    for name, text in files.items():
        f = Path(folder) / name; f.parent.mkdir(parents=True, exist_ok=True); f.write_text(text); os.utime(f, (when, when))
put(prof / A, {"slot": "start " * 9}, T); put(recomp / "user", {"slot": "start " * 9}, T); put(plainsave, {"s": "one"}, T); put(flat, {"s": "one"}, T)
st = {"BackupRoots": {"Windows": fwd(nas)}, "FallbackRoots": {"Windows": fwd(local)}, "DeviceNames": {"Windows": "PC"}, "SharedConfig": False, "WaitAfterGameExitSeconds": 5,
      "StepGroups": [{"Name": "Ocarina", "SwitchTitle": A, "Copies": [{"Name": "Lichii", "Path": fwd(prof / A), "Process": ["lichii"]}, {"Name": "Longshot", "Path": fwd(recomp / "user"), "Process": ["Longshot", "LongLauncher"]}]}]}
(d / "Games.json").write_text(json.dumps({"Settings": st, "Games": [{"Name": "zEmu_Switch - Lichii", "SwitchSource": fwd(prof), "Process": "lichii"}, {"Name": "Recomp Ocarina", "Source": fwd(recomp)},
    {"Name": "Steam Game", "Source": fwd(plainsave), "Process": "SteamGame.exe"}, {"Name": "Other", "Source": fwd(flat), "Process": "other"}]}, indent=4)); (d / "SwitchTitles.json").write_text("{}")
sm = load(d, "t1510"); quiet(sm); sys.path.insert(0, str(d))
for m in ("instep", "pcwatch"): sys.modules.pop(m, None)
import pcwatch
assert str(sm.SCRIPT_DIR).startswith(str(w)) and pcwatch.__file__.startswith(str(d))
for p in (prof, recomp, plainsave, nas, local): assert os.path.abspath(p).startswith(os.path.abspath(work))
(d / "State").mkdir(exist_ok=True)
G = "Switch - " + A; names, pids, now, did, notes, codes = set(), {1}, [T + 10_000.0], [], [], {}
def command(*words): did.append(" ".join(words)); return codes.get(words[0], 0)
def make(): return pcwatch.Watcher(sm, "Windows", running=lambda: (set(names), set(pids)), clock=lambda: now[0], command=command, notice=lambda a, b: notes.append(b))
def go(watcher, seconds):
    for _ in range(max(1, seconds // 5)):
        now[0] += 5

        if not watcher.look(): return False
    return True
x = make(); x.next_fetch = 10**12
report("1 version 15.1.0 or newer; the new file is installed with it", sm.version_key(sm.__version__) >= sm.version_key("15.1.0") and "pcwatch.py" in sm.PROGRAM_FILES)
report("2 programs are known: emulator, recomp and its launcher, a plain game (.exe or not)", x.programs.get("lichii") == {G} and x.programs.get("longshot") == {G} and "steamgame" in x.programs and x.friends["lichii"] == {"lichii", "longshot", "longlauncher"}, x.programs)
go(x, 60); report("3 nothing open, nothing done", did == [])
names.add("steamgame"); go(x, 20); put(plainsave, {"s": "two"}, now[0]); go(x, 10); names.clear(); go(x, 60)
report("4a a game opened outside is backed up once after it closed; no step for a game that is not linked", did == ["backup Steam Game"], did)
did.clear(); names.add("other"); go(x, 20); names.clear(); go(x, 60); report("4b nothing saved: nothing done", did == [], did)
# linked: launcher and game
names.update({"longlauncher", "longshot"}); go(x, 20); put(recomp / "user", {"slot": "played " * 9}, now[0]); names.discard("longlauncher"); go(x, 60); a = list(did)
names.clear(); go(x, 60); report("5 a launcher that closes first is not the end; after the last one: in step, then the Switch game", a == [] and did[:2] == ["instep --yes", "backup " + G] and did.count("backup " + G) == 1, did)
# the friend is still open
did.clear(); names.update({"lichii", "longshot"}); go(x, 20); put(recomp / "user", {"slot": "again " * 9}, now[0]); names.discard("longshot"); go(x, 120); a = list(did); names.clear(); go(x, 60)
report("6 the emulator still open: waits until it closes", a == [] and "instep --yes" in did and "backup " + G in did, (a, did))
did.clear(); names.add("lichii"); go(x, 20); names.clear(); go(x, 60); report("6b a linked emulator closed without playing: nothing runs (15.1.1)", did == [], did)
# started through launch
did.clear(); lock = sm.launch_lock_path("PC", "Steam Game"); lock.write_text("77"); pids.add(77); names.add("steamgame"); go(x, 20); put(plainsave, {"s": "three"}, now[0]); names.clear(); go(x, 60)
report("7a started through 'launch': left to it", did == [], did)
pids.discard(77); names.add("steamgame"); go(x, 20); put(plainsave, {"s": "four"}, now[0]); names.clear(); go(x, 60); kept = lock.exists(); lock.unlink(missing_ok=True)
report("7b a launch that ended with the game (its lock is still there): the watcher backs up once and clears the lock (TODO 323)", did == ["backup Steam Game"] and not kept, (did, kept))
# still writing
did.clear(); names.add("steamgame"); go(x, 20); names.clear()
for _ in range(6): put(plainsave, {"s": "w"}, now[0] + 5); go(x, 5)
a = list(did); go(x, 30); report("8 a save still being written waits", a == [] and did == ["backup Steam Game"], (a, did))
# left open
did.clear(); names.add("lichii"); go(x, 20); put(prof / A, {"slot": "in the window " * 9}, now[0]); go(x, 200); a = list(did); go(x, 200); b = list(did); go(x, 600); c = list(did); names.clear(); go(x, 60)
report("9 an emulator left open: one backup when its save rested, no step until it closes", a == [] and b == ["backup " + G] == c and did[1:] == ["instep --yes"], (a, b, did))
# problems
did.clear(); codes["backup"] = 1; names.add("steamgame"); go(x, 20); put(plainsave, {"s": "five"}, now[0]); names.clear(); go(x, 60); names.add("steamgame"); go(x, 20); put(plainsave, {"s": "six"}, now[0]); names.clear(); go(x, 60); codes.clear()
report("10a a failed backup: one notice a day, the others go on", len([n for n in notes if "Steam Game" in n]) == 1 and len(did) == 2, notes)
notes.clear(); sm.note_conflict("PC", "Other", "changed on both devices"); x.needs_you(); x.needs_you(); report("10b a save that needs a choice: one notice", len(notes) == 1 and "press X" in notes[0], notes); sm.note_conflict("PC", "Other", None)
# fetch
def other(game, text, when="2031-01-01T10:00:00"):
    ng = sm.game_dir(nas, game); put(ng / "Current", {"s": text}, T + 50); sm.write_json_atomic(ng / "meta.json", {"game": game, "last_device": "Deck", "last_backup": when, "digest": sm.folder_digest(sm.list_files(ng / "Current", [], []))})
with contextlib.redirect_stdout(io.StringIO()): sm.backup_game(next(g for g in sm.load_config()["Games"] if g["Name"] == "Other"), st, "Windows", nas, "PC", False)
other("Other", "from the deck"); names.add("lichii"); x.next_fetch = 0
with contextlib.redirect_stdout(io.StringIO()): go(x, 120); a = (flat / "s").read_text(); names.clear(); go(x, 180)
report("11a a newer save is fetched only when nothing is open", a == "one" and (flat / "s").read_text() == "from the deck", (a, (flat / "s").read_text()))
put(flat, {"s": "changed here"}, now[0]); other("Other", "changed there as well", "2031-01-02T10:00:00"); x.next_fetch = 0
with contextlib.redirect_stdout(io.StringIO()): go(x, 60)
report("11b changed on both: nothing is copied, NEEDS YOU and a notice", (flat / "s").read_text() == "changed here" and "Other" in sm.waiting_conflicts("PC") and len([n for n in notes if "Other" in n]) == 1, ((flat / "s").read_text(), sm.waiting_conflicts("PC"), notes))
x.next_fetch = 10**12
# settings and versions
data = json.loads((d / "Games.json").read_text()); data["Games"].append({"Name": "New One", "Source": fwd(w / "new"), "Process": "newone"}); (d / "Games.json").write_text(json.dumps(data)); os.utime(d / "Games.json", (T + 5, T + 5)); go(x, 60)
report("12a a changed Games.json is read again", "newone" in x.programs)
(d / "instep.py").touch(); os.utime(d / "instep.py", (T + 7, T + 7)); names.add("other"); early = go(x, 300); names.clear(); last = go(x, 200)
report("12b a new version: ends and starts again, but not while a game is open", early is True and last is False and x.again is True, (early, last))
y = make(); y.next_fetch = 10**12; y.file("stop").write_text("stop"); last = go(y, 60); report("12c --remove ends it", last is False and not getattr(y, "again", False) and not y.file("stop").exists())
report("13 the sign of life is there", (pcwatch.status(sm, "PC")[0] is True or not sys.platform.startswith("win")) and json.loads(x.file("json").read_text())["version"] == sm.__version__, pcwatch.status(sm, "PC"))
real = pcwatch.running_programs() if sys.platform.startswith("win") else ({"python"}, {os.getpid()})
report("14a the real program list works (only read)", os.getpid() in real[1] and any(n.startswith("python") for n in real[0]), len(real[0]))
if sys.platform.startswith("win"):
    one = pcwatch.only_one(d); two = pcwatch.only_one(d); report("14b only one watcher per folder", bool(one) and two is None)
# names and launchers
conf = sm.expand_games(sm.load_config(), "Windows"); found = [g["Name"] for g in sm.find_games(conf["Games"], "ocarina of")]
report("15a a game called by its number is found by name; its name did not change", found == [G], found)
entry = next(g for g in conf["Games"] if g["Name"] == "Recomp Ocarina"); sg = sm.step_switch_game(sm.load_config()["Settings"], "Windows", entry, conf["Games"])
report("15b the recomp's entry points to the shared Switch entry", sg and sg["Name"] == G and sm.step_switch_game(st, "Windows", next(g for g in conf["Games"] if g["Name"] == G), conf["Games"]) is None and sm.step_switch_game(st, "Windows", next(g for g in conf["Games"] if g["Name"] == "Other"), conf["Games"]) is None)
progs = [p for g in sm.step_groups_of(st, "Windows", entry) for c in g["copies"] for p in c["process"]]; report("15c 'launch' also waits for the linked programs", progs == ["lichii", "Longshot", "LongLauncher"], progs)
out = io.StringIO()
with contextlib.redirect_stdout(out): sm.cmd_launchoption(argparse.Namespace(game="Recomp Ocarina"), conf, "Windows")
report("15d L says which entry is better", "TIP" in out.getvalue() and G in out.getvalue(), out.getvalue()[:200])
print("\n".join(res))
