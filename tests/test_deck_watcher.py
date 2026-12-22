"""TODO 322 / 323 checks: the Deck watcher. What and why:
pcwatch.py - a game started without the launch option must be backed up when it closes, on the Deck too. The program list comes from /proc
(a made-up folder here): the program, a Windows program under Proton or a script counts; a folder with the same name, or Steam's line around
our own 'launch', does not, or a game would look open for ever. A 'launch' that Steam ended with the game: exactly one backup, by the helper
(launchwatch) or by the watcher, never by both. One watcher at a time. Its service is the switch, not the shared setting PcWatch; --remove
must not cut off a backup. Problems stay readable, because gaming mode may show no notice. Never a fetch on the Deck.
docs/DECK_WATCHER_PATCH.md - its blocks must still fit, and the changed program must work.
Made up: /proc, the home folder, systemctl, and on Windows also fcntl (through msvcrt). No real Deck, no real service."""
import argparse, contextlib, io, json, os, re, shutil, sys, types
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work); w = Path(work).resolve(); d = w / "Deck"; shutil.copytree(progdir, d); (d / "State").mkdir(exist_ok=True); res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {' / '.join(str(detail).split(chr(10)))[:500]}")
os.environ.pop("APPDATA", None); os.environ["GSM_GAME_LISTS"] = os.environ["GSM_SWITCH_GAMES"] = os.pathsep

# ---- the patch, on this copy only
patch, misfits = Path(__file__).resolve().parent.parent / "docs" / "DECK_WATCHER_PATCH.md", []
if patch.is_file():
    blocks = re.findall(r"^## (.+?)\n\nFile: `(.+?)`.*?\n\nOld:\n```python\n(.*?)\n```\nNew:\n```python\n(.*?)\n```", patch.read_text(encoding="utf-8"), re.S | re.M)
    for title, name, old, new in blocks:
        text = (d / name).read_text(encoding="utf-8")
        if new in text: continue
        if text.count(old) != 1: misfits.append(title); continue
        (d / name).write_text(text.replace(old, new), encoding="utf-8")
    report("1 every block of the patch fits (or is in already)", len(blocks) >= 10 and not misfits, (len(blocks), misfits))

if not sys.platform.startswith("win"): import fcntl
else:
    import msvcrt
    fcntl = types.ModuleType("fcntl"); fcntl.LOCK_EX, fcntl.LOCK_NB = 2, 4
    def flock(number, how): os.lseek(number, 0, 0); msvcrt.locking(number, msvcrt.LK_NBLCK, 1)
    fcntl.flock = flock; sys.modules["fcntl"] = fcntl

T, A = 1_700_000_000, "0100000000000A00"
fwd = lambda p: str(p).replace("\\", "/"); nas, local, saves, home = w / "nas", w / "local", w / "saves", w / "home"
for p in (nas, local, home): p.mkdir()
def put(name, text, when):
    f = saves / name / "slot"; f.parent.mkdir(parents=True, exist_ok=True); f.write_text(text); os.utime(f, (when, when))
games = [{"Name": "Proton Game", "Process": "Great Game.exe"}, {"Name": "Two Step", "Process": ["Starter", "RealGame"]}, {"Name": "Solo", "Process": "solo"},
         {"Name": "Nameless"}, {"Name": "Not Here"}, {"Name": "Linked One", "Process": "linkone"}, {"Name": "Other Side", "Process": "linkone"}]
for g in games:
    g["SourceSteamDeck"] = fwd(saves / g["Name"])
    if g["Name"] != "Not Here": put(g["Name"], "start", T)
put("copy", "start", T)
st = {"DeviceNames": {"SteamDeck": "Deck"}, "SharedConfig": False, "WaitAfterGameExitSeconds": 5, "PcWatch": False,
      "BackupRoots": {"SteamDeck": fwd(nas)}, "FallbackRoots": {"SteamDeck": fwd(local)},
      "StepGroups": [{"Name": "Linked", "Copies": [{"Name": "One", "PathSteamDeck": fwd(saves / "Linked One"), "Path": fwd(saves / "Linked One"), "Process": ["linkone"]},
                                                   {"Name": "Two", "PathSteamDeck": fwd(saves / "copy"), "Path": fwd(saves / "copy"), "Process": ["linktwo"]}]}]}
(d / "Games.json").write_text(json.dumps({"Settings": st, "Games": games}, indent=4)); (d / "SwitchTitles.json").write_text("{}")
sm = load(d, "tdeck"); quiet(sm); sys.path.insert(0, str(d))
for m in ("instep", "pcwatch", "sendwaiting", "healthcheck"): sys.modules.pop(m, None)
import pcwatch, sendwaiting
assert pcwatch.__file__.startswith(str(d)) and str(sm.SCRIPT_DIR).startswith(str(w))
pcwatch.on_windows = lambda: False                          # the Deck's own branches, whatever this test runs on
sendwaiting.unit_folder = lambda: home / "units"
P = "SteamDeck"

# ---- /proc
proc = w / "proc"; proc.mkdir()
def runs(number, *words, raw=None):
    (proc / str(number)).mkdir(exist_ok=True); (proc / str(number) / "cmdline").write_bytes(raw if raw is not None else b"\0".join(x.encode() for x in words) + b"\0")
def ends(*numbers):
    for n in numbers: shutil.rmtree(proc / str(n))
(proc / "self").mkdir(); runs(2, raw=b""); runs(1, "/usr/lib/systemd/systemd", "--user")
names_of = pcwatch.command_names
report("2a the program itself: without its folder and in small letters", names_of(["/tmp/.mount_x/usr/bin/Eden", "-f", "-g", "/roms/Alpha.nsp"]) == {"eden"})
report("2b a folder or file with a program's name is not that program", "eden" not in names_of(["/usr/bin/ls", "/home/deck/eden"]) and "eden" not in names_of(["dolphin", "/home/deck/eden/"]))
got = names_of(["/usr/bin/python3.11", "/steam/Proton 9.0/proton", "waitforexitandrun", "/games/Great Game/Great Game.exe", "-fullscreen"])
report("2c Proton: the Windows program anywhere on the line; the script behind python", got == {"python3.11", "proton", "great game"}, got)
report("2d a Windows path (wine)", names_of(["Z:\\games\\Great Game\\Great Game.EXE", "-x"]) == {"great game"})
report("2e bash with a script, not with a line of code", "start.sh" in names_of(["/bin/bash", "-e", "/games/start.sh", "solo"]) and names_of(["bash", "-c", "solo /x"]) == {"bash"})
report("2f our own lines, and Steam's around them, name the game without being it", names_of(["/steam/reaper", "SteamLaunch", "--", "python3", "/x/savemanager.py", "launch", "Solo", "--", "/games/solo.exe"]) == set())
runs(50, "python3", "/x/savemanager.py", "launch", "Solo", "--", "/g/solo.exe"); names, numbers = pcwatch.proc_programs(proc)
report("2g its number is there all the same; ended and kernel ones are not", "solo" not in names and {1, 50} <= numbers and 2 not in numbers, (names, numbers)); ends(50)
empty = w / "noproc"; empty.mkdir()
try: pcwatch.proc_programs(empty); bad = False
except OSError: bad = True
report("2h an empty list is an error, never 'everything was closed'", bad)
runs(70, "/usr/bin/python3", "/x/savemanager.py", "launchwatch", "600"); a = [pcwatch.launch_helper(n, proc) for n in (600, 60, 70)]; ends(70)
report("2i the helper of a launch is found by its number", a == [True, False, False] and not pcwatch.launch_helper(600, proc), a)

# ---- the watcher
now, did, notes, codes = [T + 10_000.0], [], [], {}
def command(*words): did.append(" ".join(words)); return codes.get(words[0], 0)
def make(**more): return pcwatch.Watcher(sm, P, running=lambda: pcwatch.proc_programs(proc), clock=lambda: now[0], command=command, notice=lambda a, b: notes.append(b),
                                         helper=lambda pid: pcwatch.launch_helper(pid, proc), **more)
def go(x, seconds):
    for _ in range(max(1, seconds // 5)):
        now[0] += 5
        if not x.look(): return False
    return True
fetched = []; pcwatch.Watcher.fetch = lambda self: fetched.append(1)
x = make(); before = sorted(d.rglob("*")); go(x, 60); report("3 nothing open, nothing done", did == [])
exe = "/g/Great Game.exe"; runs(100, "/steam/reaper", "SteamLaunch", "--", exe); runs(101, "python3", "/p/proton", "waitforexitandrun", exe); runs(102, "Z:\\g\\Great Game.exe")
go(x, 20); put("Proton Game", "played", now[0]); ends(102); go(x, 60); a = list(did); ends(100, 101); go(x, 60)
report("4 Proton: one backup, after Steam's last program of the game is gone", a == [] and did == ["backup Proton Game"], (a, did))
did.clear(); runs(110, "/g/Starter"); go(x, 20); runs(111, "/g/RealGame"); ends(110); go(x, 60); put("Two Step", "played", now[0]); go(x, 10); a = list(did); ends(111); go(x, 60)
report("5 a launcher that hands over to a second program: one backup, after the second", a == [] and did == ["backup Two Step"], (a, did))

# ---- next to 'launch'
def launch(name, pid, helper=None):
    lock = sm.launch_lock_path("Deck", name); lock.write_text(str(pid)); runs(pid, "python3", "/x/savemanager.py", "launch", name)
    if helper: runs(helper, "python3", "/x/savemanager.py", "launchwatch", str(pid))
    return lock
did.clear(); lock = launch("Solo", 200, 201); runs(202, "/g/solo"); go(x, 20); put("Solo", "a", now[0]); ends(202); go(x, 30); lock.unlink(); ends(200, 201); go(x, 60)
report("6a 'launch' ends by itself: nothing to do", did == [] and "nothing to do" in x.last, (did, x.last))
lock = launch("Solo", 210); runs(212, "/g/solo"); go(x, 20); put("Solo", "b", now[0]); ends(212, 210); go(x, 60)
report("6b Steam ended 'launch' with the game, no helper: one backup, and its lock is cleared (TODO 323)", did == ["backup Solo"] and not lock.exists(), (did, lock.exists()))
did.clear(); lock = launch("Solo", 220, 221); runs(222, "/g/solo"); go(x, 20); put("Solo", "c", now[0]); ends(222, 220); go(x, 120); a = list(did); lock.unlink(); ends(221); go(x, 60)
report("6c the same with a helper that works: only the helper, also when it takes long", a == [] and did == [], (a, did))
lock = launch("Solo", 230, 231); runs(232, "/g/solo"); go(x, 20); put("Solo", "d", now[0]); ends(232, 230); go(x, 60); a = list(did); ends(231); go(x, 60)
report("6d the helper ended without a backup (its lock stays): then the watcher", a == [] and did == ["backup Solo"] and not lock.exists(), (a, did))
did.clear(); codes["backup"] = 1; lock = launch("Solo", 240); runs(242, "/g/solo"); go(x, 20); put("Solo", "e", now[0]); ends(242, 240); go(x, 60); codes.clear()
report("6e that backup failed: the lock stays, so the game is still listed as not saved", did == ["backup Solo"] and lock.exists(), did); lock.unlink()
did.clear(); lock = launch("Two Step", 250); runs(251, "/g/Starter"); runs(252, "/g/RealGame"); go(x, 20); ends(251); go(x, 10); lock.unlink(); ends(250); go(x, 60); put("Two Step", "after launch", now[0]); go(x, 10); ends(252); go(x, 60)
report("6f 'launch' ended with the launcher while the game went on: its later save is backed up", did == ["backup Two Step"], did)
did.clear(); lock = launch("Solo", 260); runs(262, "/g/solo"); go(x, 20); put("Solo", "f", now[0]); go(x, 15); ends(262, 260); lock.write_text("261"); go(x, 15); a = lock.exists(); runs(261, "python3", "/x/savemanager.py", "launch", "Solo"); go(x, 60)
report("6g a new launch took the lock over in that moment: left to it, its lock is not touched", did == [] and a and lock.read_text() == "261", did); lock.unlink(); ends(261); go(x, 60)

did.clear(); lock = launch("Linked One", 270); runs(271, "/g/linkone"); go(x, 20); put("Linked One", "g", now[0]); put("Other Side", "g", now[0]); ends(271); go(x, 60); a = list(did); lock.unlink(); ends(270); go(x, 60)
report("7 another game of the same program does not wait for a 'launch' that is still saving, and is saved once", a == ["instep --yes", "backup Other Side"] and [c for c in did if c.startswith("backup")] == ["backup Other Side"], (a, did))
did.clear(); runs(280, "/g/linktwo"); runs(281, "/g/linkone"); go(x, 20); put("copy", "h", now[0]); put("Other Side", "h", now[0]); ends(280, 281); go(x, 60)
report("8 two linked programs that close together: in step first, then the games of both", did[:1] == ["instep --yes"] and "backup Other Side" in did, did)
report("9 never a fetch on the Deck", not fetched and go(x, 4000) and not fetched)

# ---- problems stay readable
notes.clear(); x.told.clear(); codes["backup"] = 1; runs(300, "/g/solo"); go(x, 20); put("Solo", "i", now[0]); ends(300); go(x, 60); codes.clear()
kept = pcwatch.problems(sm, "Deck"); go(x, 60); told = json.loads(x.file("json").read_text())["problems"]
report("10a a failed backup: a notice, and it stays in a file and in the status file", len(notes) == 1 and "backup Solo" in kept and any("Solo" in t for t in told), (notes, kept, told))
y = make(); report("10b also after a restart of the watcher", "backup Solo" in y.troubles)
need = sm.watcher_problems("Deck") if hasattr(sm, "watcher_problems") else kept; report("10c NEEDS YOU gets it", "backup Solo" in need, need)
runs(301, "/g/solo"); go(x, 20); put("Solo", "j", now[0]); ends(301); go(x, 60); report("10d gone after a backup that worked", pcwatch.problems(sm, "Deck") == {} and not pcwatch.problems_file(sm, "Deck").exists())
x.problem("backup Solo", "Solo could not be backed up"); sm.note_recent("Deck", "Solo", "Deck", when="2099-01-01T00:00:00"); a = pcwatch.problems(sm, "Deck"); x.solved("backup Solo")
report("10e or after a backup by hand", a == {}, a)

# ---- one at a time
one = pcwatch.only_one(d); two = pcwatch.only_one(d); alive = pcwatch.lives(d); st1 = pcwatch.status(sm, "Deck"); pcwatch.let_go(one); dead = pcwatch.lives(d); three = pcwatch.only_one(d); pcwatch.let_go(three)
report("11a two watchers: the second is refused, and free again after the first", bool(one) and two is None and alive is True and dead is False and bool(three), (one, two, alive, dead))
data = json.loads(x.file("json").read_text()); data["beat"] = "2020-01-01T00:00:00"; data["pid"] = 999_999_999; x.file("json").write_text(json.dumps(data))
one = pcwatch.only_one(d); a = pcwatch.status(sm, "Deck")[0]; pcwatch.let_go(one); b = pcwatch.status(sm, "Deck")[0]
report("11b after a night asleep the old sign does not say 'stopped' while it runs; without its lock it does", a is True and b is False, (a, b))

# ---- the service
calls, stop = [], x.file("stop"); link = home / "units" / "default.target.wants" / pcwatch.UNIT; fail = []
def systemctl(*words):
    calls.append((words, stop.exists()))
    if words[0] in fail: return 1, "made-up refusal"
    if words[0] == "enable": link.parent.mkdir(parents=True, exist_ok=True); link.write_text("link")
    if words[0] == "disable": link.unlink(missing_ok=True)
    return (3, "inactive") if words[0] == "is-active" else (0, "")
sendwaiting.systemctl = systemctl; pcwatch.shutil = types.SimpleNamespace(which=lambda n: "/usr/bin/" + n)
def cmd(**k):
    o = io.StringIO()
    with contextlib.redirect_stdout(o): code = pcwatch.run(sm, sm.expand_games(sm.load_config(), P), P, argparse.Namespace(**dict(dict(install=False, remove=False, status=False, auto=False), **k)))
    return code, o.getvalue()
config = (d / "Games.json").read_bytes(); stop.write_text("old"); c, t = cmd(install=True); unit = home / "units" / pcwatch.UNIT; text = unit.read_text(); words = [x[0] for x in calls]
report("12a --install: unit written, enabled and started; an old .stop is gone; the shared Games.json is not touched", c == 0 and words[-3:] == [("daemon-reload",), ("enable", pcwatch.UNIT), ("start", pcwatch.UNIT)] and not stop.exists() and (d / "Games.json").read_bytes() == config, (c, t, words))
report("12b the unit: after an Upgrade and faults it starts again, not endlessly; a backup may finish", all(v in text for v in ("pcwatch --auto", "Restart=on-failure", "StartLimitBurst=5", "KillMode=mixed", "WantedBy=default.target")) and "\r" not in unit.read_bytes().decode())
report("12c the service is the switch; PcWatch (off here) and APPDATA are not asked", pcwatch.watch_on({"PcWatch": False}, P) is True and pcwatch.watch_on({"PcWatch": True}) is True and pcwatch.watch_on({}) is False)
c, t = cmd(status=True)
report("13 --status: the games that cannot be watched, only those with a save here", c == 0 and "Starts with the Deck: yes" in t and "Nameless" in t and "Not Here" not in t and "Proton Game" not in t and "Windows" not in t, t)
hold = pcwatch.only_one(d); calls.clear(); c, t = cmd(remove=True); pcwatch.let_go(hold); off = next(x for x in calls if x[0][0] == "disable")
report("14a --remove while it runs: .stop first, then disabled without ending it", c == 0 and off == (("disable", pcwatch.UNIT), True) and not unit.exists() and not link.exists() and stop.exists(), (calls, t))
stop.unlink(); calls.clear(); cmd(remove=True); report("14b none runs: systemd also drops a start that was waiting", ("disable", "--now", pcwatch.UNIT) in [x[0] for x in calls], calls); stop.unlink()
fail.append("enable"); c, t = cmd(install=True); fail.clear(); report("14c a refusal by systemd is said", c == 1 and "made-up refusal" in t, t); cmd(remove=True); stop.unlink()

# ---- the command itself: its end codes are what systemd acts on
real, real_time = pcwatch.Watcher, pcwatch.time; pcwatch.time = types.SimpleNamespace(time=real_time.time, sleep=lambda s: None)
import signal; old_signal = signal.getsignal(signal.SIGTERM)
class Fake(real):
    end = "stop"
    def look(self):
        if self.end == "fault": raise RuntimeError("made up")
        self.again = self.end == "again"; return False
pcwatch.Watcher = Fake; c0 = cmd(auto=True)[0]; cmd(install=True); ended = {}
for Fake.end in ("stop", "again", "fault"): ended[Fake.end] = cmd(auto=True)[0]
report("15a not enabled: ends at once with 0", c0 == 0)
report("15b told to stop: 0; a new version: its own code; too many faults: 1", ended == {"stop": 0, "again": pcwatch.AGAIN_CODE, "fault": 1}, ended)
hold = pcwatch.only_one(d); c, t = cmd(auto=True); pcwatch.let_go(hold); report("15c a second one ends by itself", c == 0 and "runs already" in t, t)
pcwatch.Watcher, pcwatch.time = real, real_time; signal.signal(signal.SIGTERM, old_signal)
z = make(auto=True); on = go(z, 120); link.unlink(); off = go(z, 120); report("15d disabled by hand (systemctl): it ends within a minute, and does not start again", on is True and off is False and z.again is False, (on, off))

# ---- what the patch changes elsewhere
if patch.is_file() and not misfits:
    real = pcwatch.proc_programs; pcwatch.proc_programs = lambda proc_=None: real(proc); runs(400, "/usr/bin/ls", "/home/deck/eden")
    a = sm.linux_process_running(["eden"]); runs(401, "/apps/eden"); b = sm.linux_process_running(["eden.exe"]); ends(400, 401); pcwatch.proc_programs = real
    report("16a keep in step: a folder called eden is not the open program eden", a is False and b is True, (a, b))
    labels = [label for label, _ in sm.tools_items(sm.load_config(), P)]; pc = [label for label, _ in sm.tools_items(sm.load_config(), "Windows")]
    report("16b More tools: the last line on the Deck, not on the PC", labels[-1].startswith("Deck watcher") and not any(n.startswith("Deck watcher") for n in pc), labels[-2:])
    import healthcheck; said = []; healthcheck.say = lambda *a: said.append(a); link.write_text("link")
    with contextlib.redirect_stdout(io.StringIO()): healthcheck.check_extras(sm, sm.load_config(), P)
    link.unlink(); report("16c the health check says that it is set up and not running", any(s[0] == "warn" and s[1].startswith("Deck watcher: not running") for s in said), said)
print("\n".join(res))
