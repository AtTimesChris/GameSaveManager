"""One check per 14.6.2 fix. Run on the old and the new program copy: the old one should show each problem."""
import argparse, json, os, shutil, sys, threading, time
sys.path.insert(0, os.path.dirname(__file__))
from common import load, quiet, fresh, write, read
from pathlib import Path

progdir, work = sys.argv[1], sys.argv[2]
sm = load(progdir, "fixes"); quiet(sm)
fresh(work)
res = []
def report(name, ok, detail): res.append(f"{'FIXED  ' if ok else 'PROBLEM'} {name}: {detail}")

def reset_state(): shutil.rmtree(sm.SCRIPT_DIR / "State", ignore_errors=True)

# ---------- Fix 4: a restore on the PC must not be undone by the Deck
reset_state(); W = f"{work}/f4"; nas, pc, deck = f"{W}/nas", f"{W}/pc", f"{W}/deck"; os.makedirs(nas)
st = {"BackupRoots": {"Linux": nas}}
def g(src): return {"Name": "G4", "SourceLinux": src}
write(pc, "save.dat", "v1", 1_000_000); sm.backup_one_game(g(pc), st, "Linux", Path(nas), "PC", False, quiet=True)
s, d = sm.analyze_for_pull(g(deck), st, "Linux", "Deck", Path(nas)); sm.do_pull(g(deck), st, "Linux", "Deck", d)
write(pc, "save.dat", "v2", 1_000_500); sm.backup_one_game(g(pc), st, "Linux", Path(nas), "PC", False, quiet=True)
s, d = sm.analyze_for_pull(g(deck), st, "Linux", "Deck", Path(nas)); sm.do_pull(g(deck), st, "Linux", "Deck", d)
write(pc, "save.dat", "v1", 1_000_000); sm.backup_one_game(g(pc), st, "Linux", Path(nas), "PC", False, quiet=True)
s, _ = sm.analyze_for_pull(g(deck), st, "Linux", "Deck", Path(nas))
report("4a Deck (unchanged) after PC restored v1", s == "pull", f"sync all says {s}")
r = sm.backup_one_game(g(deck), st, "Linux", Path(nas), "Deck", False, quiet=True)
report("4b Deck backup must not undo the restore", read(f"{nas}/G4/Current") == "v1", f"backup={r}, NAS now {read(f'{nas}/G4/Current')}")
# pre_launch_check path with AutoNewest (would keep the Deck's copy before)
st2 = dict(st, ConflictPolicy="AutoNewest")
sm.pre_launch_check(g(deck), st2, "Linux", "Deck")
report("4c Deck launch check (AutoNewest) fetches the restore", read(deck) == "v1", f"Deck save now {read(deck)}")
# a real both-changed conflict is still a conflict
write(deck, "save.dat", "v9", 1_000_900); write(pc, "save.dat", "v8", 1_000_800)
sm.backup_one_game(g(pc), st, "Linux", Path(nas), "PC", False, quiet=True)
s, _ = sm.analyze_for_pull(g(deck), st, "Linux", "Deck", Path(nas))
report("4d real both-changed case still a conflict", s == "conflict", f"sync all says {s}")

# ---------- Fix 2: interrupted NAS backup
reset_state(); W = f"{work}/f2"; nas, pc = f"{W}/nas", f"{W}/pc"; os.makedirs(nas)
g2 = {"Name": "G2", "SourceLinux": pc}
write(pc, "a.sav", "A-old", 1000); write(pc, "b.sav", "B-old", 1000)
sm.backup_one_game(g2, st, "Linux", Path(nas), "PC", False, quiet=True)
write(pc, "a.sav", "A-new", 2000); write(pc, "b.sav", "B-new", 2000)
real = shutil.copy2; n = {"c": 0}
def flaky(src, dst, **kw):
    n["c"] += 1
    if n["c"] == 3: raise OSError("network dropped")      # 1-2 = version snapshot copies, 3 = second... see below
    return real(src, dst, **kw)
# make the version snapshot not count: patch only during the Current update by counting from the snapshot
n["c"] = 0
def flaky2(src, dst, **kw):
    if "Current" in str(dst) or str(dst).endswith(".part"):
        n["c"] += 1
        if n["c"] >= 2: raise OSError("network dropped")
    return real(src, dst, **kw)
sm.shutil.copy2 = flaky2
try:
    sm.backup_one_game(g2, st, "Linux", Path(nas), "PC", False, quiet=True)
except OSError:
    pass
sm.shutil.copy2 = real
marker = (Path(nas) / "G2" / sm.PUSH_MARKER).exists()
s, _ = sm.analyze_for_pull({"Name": "G2", "SourceLinux": f"{W}/deck"}, st, "Linux", "Deck", Path(nas))
report("2a other device told the upload is unfinished", marker and s == "busy", f"marker={marker}, other device sees {s}")
parts = [p.name for p in (Path(nas) / "G2" / "Current").iterdir() if p.name.endswith(".part")]
r = sm.backup_one_game(g2, st, "Linux", Path(nas), "PC", False, quiet=True)
cur = {p.name: p.read_text() for p in (Path(nas) / "G2" / "Current").iterdir()}
report("2b next backup repairs it and clears the marker", cur == {"a.sav": "A-new", "b.sav": "B-new"} and not (Path(nas) / "G2" / sm.PUSH_MARKER).exists(), f"{r}, Current={cur}")

# ---------- Fix 3: lock released by the wrong thread (timeouts shortened for the test)
class ShortLock:
    def __init__(self): self.l = threading.Lock()
    def acquire(self, blocking=True, timeout=-1): return self.l.acquire(timeout=min(timeout, 0.5) if timeout and timeout > 0 else -1)
    def release(self): self.l.release()
    def locked(self): return self.l.locked()
    def __enter__(self): self.l.acquire(); return self
    def __exit__(self, *a): self.l.release()
sm.BACKUP_LOCK = ShortLock()
errors = []
def timed_backup():
    try:
        with sm.BACKUP_LOCK:
            time.sleep(2)
    except RuntimeError as e:
        errors.append(str(e))
t = threading.Thread(target=timed_backup); t.start(); time.sleep(0.1)
W = f"{work}/f3"; os.makedirs(f"{W}/nas"); write(f"{W}/pc", "save.dat", "x", 1000)
cfg = {"Settings": {"BackupRoots": {"Linux": f"{W}/nas"}, "DeviceNames": {"Linux": "PC"}, "WaitAfterGameExitSeconds": 0,
                    "SkipLaunchChecks": True, "ShowProgressWindow": False},
       "Games": [{"Name": "G3", "SourceLinux": f"{W}/pc"}]}
sm.cmd_launch(argparse.Namespace(game="G3", command=["--", sys.executable, "-c", "pass"], force_nas=False), cfg, "Linux")
t.join()
report("3 timed backup keeps its own lock", not errors, f"timer thread errors: {errors or 'none'}")

# ---------- Fix 1: the game must not start while you are being asked
def launch_case(label, slow_check, answer_delay):
    reset_state(); W = f"{work}/f1-{label}"; nas, pc, deck = f"{W}/nas", f"{W}/pc", f"{W}/deck"; os.makedirs(nas)
    gp, gd = {"Name": "G1", "SourceLinux": pc}, {"Name": "G1", "SourceLinux": deck}
    write(pc, "save.dat", "pc-old", 1_000_000); sm.backup_one_game(gp, st, "Linux", Path(nas), "PC", False, quiet=True)
    write(pc, "save.dat", "pc-changed", 1_000_100)
    write(deck, "save.dat", "deck-new", 1_000_200); sm.backup_one_game(gd, st, "Linux", Path(nas), "Deck", False, quiet=True)
    asked = []
    def fake_prompt(title, message, labels):
        asked.append(time.time()); time.sleep(answer_delay); return 0            # "Use the cloud save"
    sm.prompt_choice = fake_prompt
    real_state = sm.nas_state
    def slow_state(*a, **k):
        time.sleep(slow_check); return real_state(*a, **k)
    sm.nas_state = slow_state
    saw = f"{W}/game-saw.txt"
    game_cmd = f"import shutil,time; shutil.copy({pc + '/save.dat'!r}, {saw!r}); time.sleep(2.5)"
    cfg = {"Settings": {"BackupRoots": {"Linux": nas}, "DeviceNames": {"Linux": "PC"}, "WaitAfterGameExitSeconds": 0,
                        "PreLaunchMaxSeconds": 1, "ShowProgressWindow": False},
           "Games": [gp]}
    sm.BACKUP_LOCK = threading.Lock()
    sm.cmd_launch(argparse.Namespace(game="G1", command=["--", sys.executable, "-c", game_cmd], force_nas=False), cfg, "Linux")
    time.sleep(0.5)
    sm.nas_state = real_state
    return read(W, "game-saw.txt"), asked

saw, asked = launch_case("slow-answer", 0, 3)
report("1a slow answer: game starts with the save you picked", saw == "deck-new", f"game started with '{saw}'")
saw, asked = launch_case("slow-nas", 2, 0)
report("1b checks too slow: no question once the game runs", not asked and saw == "pc-changed", f"asked={bool(asked)}, game started with '{saw}'")

# ---------- Fix 5: State and meta.json written safely, same content
reset_state()
sm.set_base("PC", "Game X", "abc")
real_dump = json.dump
def broken_dump(obj, f, **kw):
    f.write('{"half": '); raise OSError("disk full")
sm.json.dump = broken_dump
try:
    sm.set_base("PC", "Game Y", "def")
except OSError:
    pass
sm.json.dump = real_dump
state = sm.read_state("PC")
left = [p.name for p in (sm.SCRIPT_DIR / "State").iterdir() if p.name.endswith(".tmp")]
report("5 crash while saving State keeps the old history", state == {"Game X": "abc"} and not left, f"State now {state}, temp files {left}")
print("\n".join(res))
