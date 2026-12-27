"""15.2.0 checks: a 'launchgroup' that is killed together with its program (Steam's Exit game) is still backed up by the watcher it
started, for real with separate processes; one that ends normally does it itself and leaves nothing; a second launch of the group
starts without a second sync; linked saves are brought in step; the PC watcher leaves the group to its launch."""
import argparse, contextlib, io, json, os, shutil, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work)
res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {' / '.join(str(detail).split(chr(10)))[:600]}")
fwd = lambda p: str(p).replace(chr(92), "/")
w = Path(work).resolve(); nas, a, b, c = w / "nas", w / "saves" / "a", w / "saves" / "b", w / "saves" / "c"
for folder in (nas, a, b, c, w / "local"): folder.mkdir(parents=True)
for folder in (a, b, c): (folder / "save").write_text("start " * 9)
d = w / "Deck"; shutil.copytree(progdir, d)
here = "Windows" if sys.platform.startswith("win") else "Linux"; s = "" if here == "Windows" else "Linux"
# the copies have program names: without one, 16.0 writes no copy on a Linux desktop (instep.open_programs; test_16_linking 11), and GitHub's Linux is one
st = {"BackupRoots": {here: fwd(nas)}, "FallbackRoots": {here: fwd(w / "local")}, "DeviceNames": {here: "Deck"}, "SharedConfig": False, "WaitAfterGameExitSeconds": 0, "ShowProgressWindow": False,
      "StepGroups": [{"Name": "Linked", "Copies": [{"Name": "One", "Path" + s: fwd(b), "Process": "gsmprogramone"}, {"Name": "Two", "Path" + s: fwd(w / "saves" / "b2"), "Process": "gsmprogramtwo"}]}]}
(d / "Games.json").write_text(json.dumps({"Settings": st, "Games": [{"Name": n, "Source" + s: fwd(p), "Platform": k, "Process": "gsmtestgroup"} for n, p, k in (("Ape", a, "Retro"), ("Bee", b, "Retro"), ("Cat", c, "Other"))]}, indent=4))
sm = load(d, "t1520"); quiet(sm)
for p in (sm.SCRIPT_DIR, nas, a, b, c): assert os.path.abspath(p).lower().startswith(str(w).lower())
lock = sm.launch_lock_path("Deck", sm.group_lock_name("Retro"))
current = lambda n: (nas / n / "Current" / "save").read_text() if (nas / n / "Current" / "save").is_file() else None
plog = lambda: "".join(p.read_text(encoding="utf-8", errors="replace") for p in (d / "Logs" / "Deck").glob("Program-*.log"))
notes = lambda: list((d / "State").glob("launch-watch-*.json"))
env = dict({k: v for k, v in os.environ.items() if not k.startswith("SteamGame")}, SAVEMANAGER_WATCH="1")
def until(test, seconds=60):
    end = time.time() + seconds
    while time.time() < end:
        if test(): return True
        time.sleep(0.3)
    return False
def launch(code):
    return subprocess.Popen([sys.executable, "-B", "-I", str(d / "savemanager.py"), "launchgroup", "Retro", "--", sys.executable, "-c", code],
                            env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, cwd=str(d))
pid = w / "game.pid"
run = launch(f"import os, time; open({fwd(a / 'save')!r}, 'w').write('played ' * 9); open({fwd(pid)!r}, 'w').write(str(os.getpid())); time.sleep(120)")
started = until(lambda: pid.exists() and pid.read_text() and notes()); held = lock.exists()
second = launch("print(1)").wait(60); still = lock.exists() and lock.read_text().strip() == str(run.pid); before = current("Ape")
import importlib; sys.path.insert(0, str(d)); sys.modules.pop("pcwatch", None); pcwatch = importlib.import_module("pcwatch")
assert pcwatch.__file__.lower().startswith(str(w).lower())
if here == "Windows":
    x = pcwatch.Watcher(sm, here, running=lambda: ({"gsmtestgroup"}, {run.pid}), clock=time.time, command=lambda *a: 0, notice=lambda *a: None)
    report("1 the PC watcher leaves the games of the group to it, and only those", x.owned_by_launch("gsmtestgroup", x.launched({run.pid})) == {"Ape", "Bee"}, x.launched({run.pid}))
run.kill(); run.wait()
try: os.kill(int(pid.read_text()), 9)
except (OSError, ValueError): pass
saved = until(lambda: "WATCHED  Group - Retro" in plog()); until(lambda: not lock.exists(), 10)
report("2a killed with its program: the watcher backs the group up", started and held and saved and (before or "").startswith("played") is False and (current("Ape") or "").startswith("played"), (started, held, saved, before, plog()[-600:]))
report("2b only the games of the group; the lock and the notes are gone", current("Cat") is None and current("Bee") is not None and not lock.exists() and not notes(), (current("Cat"), lock.exists(), notes()))
report("3 a second launch of the same group runs without taking over", second == 0 and still, (second, still))
text = plog(); code = launch(f"open({fwd(b / 'save')!r}, 'w').write('second ' * 9)").wait(90)
quietly = until(lambda: not notes(), 30); new = plog()[len(text):]
report("4 ends normally: backed up by itself, linked copy in step, nothing left for the watcher", code == 0 and (current("Bee") or "").startswith("second") and (w / "saves" / "b2" / "save").read_text().startswith("second")
       and quietly and "WATCHED" not in new and not lock.exists(), (code, current("Bee"), new[-400:]))
print("\n".join(res))
