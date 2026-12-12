"""14.8.17 checks: a launch that is killed together with its game (Steam's Exit game) is still backed up, by the watcher
it started: for real with separate processes (the launch is killed, the save must reach the NAS folder); a launch that
ends normally leaves nothing for the watcher; a game started again is left alone; the watcher waits for the game itself
and recognises it; it is handed to systemd-run on the Deck, without Steam's variables."""
import argparse, builtins, contextlib, io, json, os, shutil, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work)
res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {' / '.join(str(detail).split(chr(10)))[:600]}")
fwd = lambda p: str(p).replace(chr(92), "/")
w = Path(work)
nas, src = w / "nas", w / "saves" / "Kong"
(nas / "_GameSaveManager").mkdir(parents=True); src.mkdir(parents=True); (w / "local").mkdir(); (src / "save.bin").write_text("before")
d = w / "Deck"; shutil.copytree(progdir, d)
here = "Windows" if sys.platform.startswith("win") else "Linux"
key = "Source" if here == "Windows" else "SourceLinux"
st = {"BackupRoots": {here: fwd(nas)}, "FallbackRoots": {here: fwd(w / "local")}, "DeviceNames": {here: "Deck"}, "SharedConfig": False,
      "WaitAfterGameExitSeconds": 0, "ShowProgressWindow": False, "PreLaunchMaxSeconds": 20}
(d / "Games.json").write_text(json.dumps({"Settings": st, "Games": [{"Name": "Kong", key: fwd(src)}]}, indent=4))
sm = load(d, "t14817"); quiet(sm)
assert str(sm.SCRIPT_DIR).startswith(str(w)) and os.path.abspath(src).startswith(os.path.abspath(work))
report("1 version 14.8.17 or newer", sm.version_key(sm.__version__) >= sm.version_key("14.8.17"), sm.__version__)
lock = sm.launch_lock_path("Deck", "Kong")
current = nas / "Kong" / "Current" / "save.bin"
marker = nas / "Kong" / sm.PLAYING_MARKER
plog = lambda: "".join(p.read_text(encoding="utf-8", errors="replace") for p in (d / "Logs" / "Deck").glob("Program-*.log"))
notes = lambda: list((d / "State").glob("launch-watch-*.json"))
env = {k: v for k, v in os.environ.items() if not k.startswith("SteamGame")}
env.update(SAVEMANAGER_WATCH="1")

def until(test, seconds=60):
    end = time.time() + seconds
    while time.time() < end:
        if test():
            return True
        time.sleep(0.3)
    return False

def launch(code):
    return subprocess.Popen([sys.executable, "-B", "-I", str(d / "savemanager.py"), "launch", "Kong", "--", sys.executable, "-c", code],
                            env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, cwd=str(d))

# 2 for real: the launch is killed while the game runs, after the game has saved
game_pid = w / "game.pid"
run = launch(f"import os, time; open({fwd(game_pid)!r}, 'w').write(str(os.getpid())); open({fwd(src / 'save.bin')!r}, 'w').write('played'); time.sleep(120)")
started = until(lambda: game_pid.exists() and game_pid.read_text() and notes())
playing = marker.exists()
run.kill(); run.wait()                                      # what Steam does: the launch and the game, no goodbye
try: os.kill(int(game_pid.read_text()), 9)
except (OSError, ValueError): pass
saved = until(lambda: current.is_file() and current.read_text() == "played" and "WATCHED  Kong" in plog())
until(lambda: not lock.exists(), 10)
text = plog()
report("2a a killed launch: the save still reaches the NAS", started and saved, text[-500:])
report("2b the 'playing' flag and the lock are cleared, nothing is left to recover", playing and not marker.exists() and not lock.exists()
       and not notes() and sm.unfinished_sessions("Deck", [{"Name": "Kong"}]) == [], (playing, marker.exists(), lock.exists(), notes()))
report("2c the log says so, and the watcher is no START / END of its own", "WATCHED  Kong: backed_up" in text and "WATCHER" in text
       and text.count("START ") == 1 and "END " not in text, text[-600:])
report("2d the logs reach the NAS", until(lambda: "WATCHED  Kong" in "".join(p.read_text(encoding="utf-8", errors="replace") for p in (nas / "_GameSaveManager" / "logs" / "Deck").glob("Program-*.log")), 15))

# 3 for real: a launch that ends by itself
time.sleep(1.1)
run = launch(f"open({fwd(src / 'save.bin')!r}, 'w').write('played twice')")
code = run.wait(timeout=90)
done = until(lambda: not notes(), 30); time.sleep(1.5)
report("3 a normal end: backed up once by the launch, the watcher does nothing", code == 0 and done and current.read_text() == "played twice"
       and plog().count("WATCHED  ") == 1 and not lock.exists(), (code, plog()[-300:]))

# 4 the parts on their own
proc = w / "proc"
def process(pid, words, stamp="500", state="S"):
    (proc / str(pid)).mkdir(parents=True, exist_ok=True)
    (proc / str(pid) / "cmdline").write_bytes(b"\0".join(x.encode() for x in words))
    (proc / str(pid) / "stat").write_text(f"{pid} (a b) c) {state} " + " ".join(["0"] * 18) + f" {stamp} 0")
rom = w / "roms" / "Kong.nsp"; rom.parent.mkdir(); rom.write_text("x"); emulator = w / "Ryujinx.sh"; emulator.write_text("x")
process(10, ["/bin/sh", fwd(emulator), fwd(rom)]); process(11, ["steam"], "7", "Z")
report("4a the game is recognised by its rom, after Steam's own wrappers", sm.game_needle(["/steam-launch-wrapper", "--", "/reaper", "SteamLaunch", "AppId=1", "--", fwd(emulator), fwd(rom)]) == fwd(rom)
       and sm.game_needle([fwd(emulator), "--fullscreen"]) == fwd(emulator) and sm.game_needle(["flatpak", "run", "x"]) is None)
report("4b still running / gone", sm.game_still_running(fwd(rom), proc) and not sm.game_still_running(fwd(w / "other"), proc) and not sm.game_still_running(None, proc))
report("4c a process is known by its start time; a dead one waiting to be collected is gone", sm.process_stamp(10, proc) == "500" and sm.process_stamp(11, proc) == "" and sm.process_stamp(99, proc) == "")
info = {"pid": 10, "stamp": "500", "game": "Kong", "device": "Deck", "needle": fwd(rom), "started": "2026-12-12T10:00:00"}
lock.parent.mkdir(exist_ok=True)
real = (sm.pid_alive, sm.time.sleep)
steps = []
def nap(seconds):                                           # first the launch dies, some naps later the game itself
    steps.append(sm.game_still_running(fwd(rom), proc))
    if len(steps) == 2: process(10, ["/bin/sh", fwd(emulator), fwd(rom)], "999")
    if len(steps) == 5: shutil.rmtree(proc / "10")
try:
    sm.pid_alive, sm.time.sleep = (lambda pid: True), nap
    lock.write_text("10"); sm.write_json_atomic(sm.watch_file(10), info)
    found = sm.watch_launch(10, proc=proc)
    report("4d waits for the launch (a new process with the same number is not it), then for the game", found is not None and len(steps) == 5 and "ended" in found, (steps, found))
    sm.write_json_atomic(sm.watch_file(10), info); lock.write_text("777")
    report("4e the game was started again: the old watcher leaves it alone", sm.watch_launch(10, proc=proc) is None and lock.read_text() == "777")
finally:
    sm.pid_alive, sm.time.sleep = real
lock.unlink()

# 5 how it is started on the Deck
calls = []
keep = (sm.sys.platform, sm.shutil.which, sm.subprocess.run, sm.subprocess.Popen, dict(os.environ))
class Done: returncode = 0
try:
    os.environ.pop("SAVEMANAGER_WATCH", None); os.environ.update(SteamGameId="5", LD_PRELOAD="x")
    sm.sys.platform = "linux"; sm.shutil.which = lambda n: "/usr/bin/" + n
    sm.subprocess.run = lambda c, **k: calls.append((c, k["env"])) or Done(); sm.subprocess.Popen = lambda c, **k: calls.append((c, k))
    one = sm.start_launch_watcher("Kong", [fwd(rom)], "Deck")
    Done.returncode = 1; two = sm.start_launch_watcher("Kong", [fwd(rom)], "Deck")
    os.environ.pop("SteamGameId"); Done.returncode = 0; count = len(calls)
    three = sm.start_launch_watcher("Kong", [fwd(rom)], "Deck") and len(calls) == count + 1
    sm.sys.platform = "win32"; four = sm.start_launch_watcher("Kong", [fwd(rom)], "Deck")
finally:
    sm.sys.platform, sm.shutil.which, sm.subprocess.run, sm.subprocess.Popen = keep[:4]
    os.environ.clear(); os.environ.update(keep[4])
report("5a handed to systemd-run, without Steam's variables", one and calls[0][0][:3] == ["/usr/bin/systemd-run", "--user", "--collect"] and "launchwatch" in calls[0][0]
       and "SteamGameId" not in calls[0][1] and "LD_PRELOAD" not in calls[0][1], calls[0][0])
report("5b systemd-run refuses: a session of its own", two and any(isinstance(c[1], dict) and c[1].get("start_new_session") is True for c in calls), len(calls))
report("5c without Steam's variables it starts too (the Deck, 2026-12-12); on Windows it does not", three and four is False, (three, four))
for left in notes(): left.unlink()
print("\n".join(res))
