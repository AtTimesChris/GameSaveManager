"""15.1.0 checks, second part: the PC watcher next to 'launch', next to a backup by hand, with a broken Games.json, switched off;
its set-up commands (nothing real is touched: APPDATA is a folder here, the shortcut is only described), and once for real as a
program of its own with an invented game (a copy of Windows' ping) in the work folder."""
import argparse, contextlib, io, json, os, shutil, subprocess, sys, threading, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work)
WIN = sys.platform.startswith("win")
res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {' / '.join(str(detail).split(chr(10)))[:600]}")
fwd = lambda p: str(p).replace(chr(92), "/")
w = Path(work).resolve(); nas, local = w / "nas", w / "local"; nas.mkdir(); local.mkdir(); (w / "appdata").mkdir()
os.environ["APPDATA"] = str(w / "appdata")                  # whatever asks for the Startup folder gets this one
d = w / "PC"; shutil.copytree(progdir, d); (d / "State").mkdir(exist_ok=True)
T, A, B = 1_700_000_000, "0100000000000A00", "0100000000000B00"
prof, recomp, solo, third, noname = w / "emu", w / "recomp" / "save", w / "solo", w / "third", w / "noname"
def put(folder, text, when, name="slot"):
    f = Path(folder) / name; f.parent.mkdir(parents=True, exist_ok=True); f.write_text(text); os.utime(f, (when, when))
for folder in (prof / A, prof / B, recomp / "user", solo, third / "a", third / "b", noname): put(folder, "start " * 9, T)
st = {"BackupRoots": {"Windows": fwd(nas)}, "FallbackRoots": {"Windows": fwd(local)}, "DeviceNames": {"Windows": "PC"}, "SharedConfig": False, "WaitAfterGameExitSeconds": 1,
      "StepGroups": [{"Name": "Alpha", "SwitchTitle": A, "Copies": [{"Name": "Emu", "Path": fwd(prof / A), "Process": ["gsmtestemu"]}, {"Name": "Recomp", "Path": fwd(recomp / "user"), "Process": ["gsmtestrecomp"]}]},
                     {"Name": "Third", "Copies": [{"Name": "One", "Path": fwd(third / "a"), "Process": ["gsmtestone"]}, {"Name": "Two", "Path": fwd(third / "b"), "Process": ["gsmtesttwo"]}]}]}
games = [{"Name": "zEmu_Switch - Emu", "SwitchSource": fwd(prof), "Process": "gsmtestemu"}, {"Name": "Alpha Recomp", "Source": fwd(recomp)}, {"Name": "Solo", "Source": fwd(solo), "Process": "gsmtestgame"},
         {"Name": "Third Game", "Source": fwd(third / "a")}, {"Name": "No Program", "Source": fwd(noname)}, {"Name": "Deck Only", "Source": fwd(solo), "Process": "gsmtestdeck", "SkipOn": ["Windows"]}]
conf = d / "Games.json"
def settings(**more): conf.write_text(json.dumps({"Settings": dict(st, **more), "Games": games}, indent=4))
settings(); (d / "SwitchTitles.json").write_text("{}")
sm = load(d, "t1510m"); quiet(sm); sys.path.insert(0, str(d))
for m in ("instep", "pcwatch"): sys.modules.pop(m, None)
import pcwatch
assert str(sm.SCRIPT_DIR).lower().startswith(str(w).lower()) and str(pcwatch.startup_link()).lower().startswith(str(w).lower())
for p in (prof, recomp, solo, third, noname, nas, local, conf): assert os.path.abspath(p).lower().startswith(str(w).lower())
GA, GB = "Switch - " + A, "Switch - " + B
names, pids, now, did, notes = set(), {1}, [T + 10_000.0], [], []
def command(*words): did.append(" ".join(words)); return 0
def make(**more):
    x = pcwatch.Watcher(sm, "Windows", running=lambda: (set(names), set(pids)), clock=lambda: now[0], command=command, notice=lambda a, b: notes.append(b), **more)
    x.next_fetch = 10**12; return x
def go(x, seconds):
    for _ in range(max(1, seconds // 5)):
        now[0] += 5
        if not x.look(): return False
    return True
x = make()
report("1 a linked save without a Switch title belongs to its own entry; a game skipped on this device is not watched", x.programs.get("gsmtesttwo") == {"Third Game"} and "gsmtestdeck" not in x.programs, x.programs)
# ---- next to 'launch'
lock = sm.launch_lock_path("PC", "Alpha Recomp"); lock.write_text("77"); pids.add(77); names.add("gsmtestrecomp"); go(x, 20); put(recomp / "user", "more " * 9, now[0]); names.clear(); go(x, 60)
report("2 launched through the recomp's own entry: that launch looks after the shared entry too", did == [], did); lock.unlink()
lock = sm.launch_lock_path("PC", GA); lock.write_text("77"); names.add("gsmtestemu"); go(x, 20); put(prof / A, "by launch " * 9, now[0]); go(x, 10); lock.unlink(); pids.discard(77)
go(x, 10); put(prof / B, "in the same window " * 9, now[0]); names.clear(); go(x, 60)
report("3 a second game played in the window that 'launch' opened is backed up, the first one is left to 'launch'", did == ["instep --yes", "backup " + GB], did)
# ---- next to a backup by hand (another program holds the turn)
did.clear()
other = subprocess.Popen([sys.executable, "-B", "-I", "-c", f"import sys, time; sys.path.insert(0, {str(d)!r}); import savemanager as s\nwith s.save_turn('backup') as mine: print(mine, flush=True); sys.stdin.read()"],
                         stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
first = other.stdout.readline().strip(); names.add("gsmtestgame"); go(x, 20); put(solo, "by hand " * 9, now[0]); names.clear(); go(x, 100); held = list(did)
with sm.save_turn("backup") as mine: refused = mine is False
start = time.monotonic(); threading.Timer(1.5, other.stdin.close).start()
with sm.save_turn("backup", 20) as mine: waited = mine is True and time.monotonic() - start > 1
with sm.save_turn("backup") as a, sm.save_turn("backup") as b: nested = a and b
other.wait(20); go(x, 30)
report("4a a backup by hand is running: the watcher waits, then does its work", first == "True" and held == [] and did == ["backup Solo"], (first, held, did))
report("4b the turn is refused, waited for, and the same program may take it twice", refused and waited and nested and not sm.TURNS, (refused, waited, nested, sm.TURNS))
other = subprocess.Popen([sys.executable, "-B", "-I", "-c", f"import sys, time; sys.path.insert(0, {str(d)!r}); import savemanager as s\ns.save_turn('backup').__enter__(); print('on', flush=True); time.sleep(60)"], stdout=subprocess.PIPE, text=True)
other.stdout.readline(); busy = x.busy(); other.kill(); other.wait(20); time.sleep(0.3)
report("4c a program that was killed leaves no turn behind", busy is True and x.busy() is False)
# ---- one game's problem
did.clear(); real = x.changed
def broken(program, since):
    if program == "gsmtestgame": raise OSError("invented")
    return real(program, since)
x.changed = broken; names.update({"gsmtestgame", "gsmtestone"}); go(x, 20); put(third / "a", "third " * 9, now[0]); put(solo, "x " * 9, now[0]); names.clear(); go(x, 60); x.changed = real
report("5 a problem with one game: a notice, and the other game is still looked after", did == ["instep --yes", "backup Third Game"] and any("gsmtestgame" in n for n in notes), (did, notes))
# ---- a save dated in the future (a wrong clock) does not hold it up for ever
did.clear(); names.add("gsmtestgame"); go(x, 20); put(solo, "future " * 9, now[0] + 86400); names.clear(); go(x, 300); early = list(did); go(x, 400)
report("5b a save with a date in the future: backed up after 10 minutes instead of never", early == [] and did == ["backup Solo"], (early, did))
# ---- Games.json half saved
good = conf.read_text(); known = dict(x.programs); notes.clear(); conf.write_text(good[:200]); last = go(x, 200)
bad = [n for n in notes if "Games.json" in n]; conf.write_text(good.replace("No Program", "Renamed Program")); go(x, 120)
report("6 a Games.json with a mistake in it: one notice, the games known before stay, and the repaired file is read", last is True and len(bad) == 1 and x.programs == known and "Renamed Program" in x.games, (last, bad))
conf.write_text(good); go(x, 70)
# ---- fetching
def deck(game, text, when):
    ng = sm.game_dir(nas, game); put(ng / "Current", text, T + 50); sm.write_json_atomic(ng / "meta.json", {"game": game, "last_device": "Deck", "last_backup": when, "digest": sm.folder_digest(sm.list_files(ng / "Current", [], []))})
out = io.StringIO()
with contextlib.redirect_stdout(out):
    for name in ("Solo", "No Program"): sm.backup_game(next(g for g in sm.load_config()["Games"] if g["Name"] == name), st, "Windows", nas, "PC", False); deck(name, "from the deck", "2031-01-01T10:00:00")
    sm.launch_lock_path("PC", "Something").write_text("88"); pids.add(88); x.next_fetch = 0; go(x, 120); a = (solo / "slot").read_text()
    pids.discard(88); sm.launch_lock_path("PC", "Something").unlink(); go(x, 120); b = (solo / "slot").read_text()
report("7a nothing is fetched while any 'launch' is busy, then it is", a != "from the deck" and b == "from the deck", (a, b))
report("7b a game without a program name is not fetched: nobody could tell that it is open", (noname / "slot").read_text() == "start " * 9)
x.next_fetch = 10**12
# ---- the setting
report("8a the setting is at the end (before the icon's, 15.1.2), switched off until you want it", [i[2] for i in sm.SETTING_ITEMS[21:23]] == ["PcWatch", "PcWatchTray"] and sm.setting_default(sm.SETTING_ITEMS[21][4]) is False)
y = make(auto=True); last = go(y, 60); settings(PcWatch=True); z = make(auto=True); ok = go(z, 60); settings(); off = go(z, 120); hand = go(make(), 120)
report("8b started by Windows it ends when the setting is off; started by hand it runs", last is False and not y.again and ok is True and off is False and hand is True, (last, ok, off, hand))
# ---- set-up commands: what they would run is caught
ran, started = [], []
real_hidden, real_start = pcwatch.hidden, pcwatch.start_hidden
def fake(command, **more):
    ran.append(command[-1]); pcwatch.startup_link().parent.mkdir(parents=True, exist_ok=True); pcwatch.startup_link().write_text("link")
pcwatch.hidden, pcwatch.start_hidden = fake, lambda s: started.append(1)
NS = lambda **k: argparse.Namespace(**dict(dict(install=False, remove=False, status=False, auto=False), **k))
def cmd(**k):
    o = io.StringIO()
    with contextlib.redirect_stdout(o): code = pcwatch.run(sm, sm.load_config(), "Windows", NS(**k))
    return code, o.getvalue()
c, t = cmd(install=True); on = json.loads(conf.read_text())["Settings"].get("PcWatch"); stat = cmd(status=True)[1]
report("9a --install: the setting on, a shortcut with pcwatch --auto in the Startup folder, started", c == 0 and on is True and started == [1] and len(ran) == 1 and "pcwatch --auto" in ran[0] and str(pcwatch.startup_link()) in ran[0] and "Starts with Windows: yes" in stat, (c, t, on, ran))
c, t = cmd(remove=True); off = json.loads(conf.read_text())["Settings"].get("PcWatch"); stop = make().file("stop"); there = stop.exists(); stat = cmd(status=True)[1]
report("9b --remove: no shortcut, the setting off, a running one is told to stop", c == 0 and off is False and there and not pcwatch.startup_link().exists() and "Starts with Windows: no" in stat, (c, t, off, stat))
c, t = cmd(auto=True); report("9c started by Windows while switched off: it ends at once", c == 0 and stop.exists()); stop.unlink(missing_ok=True)
o = io.StringIO()
with contextlib.redirect_stdout(o): c = pcwatch.run(sm, sm.load_config(), "SteamDeck", NS(status=True))
report("9d on the Deck --status speaks of the Deck, not of Windows (the rest: test_deck_watcher.py)", c == 0 and "Deck watcher: not running" in o.getvalue() and "Windows" not in o.getvalue(), o.getvalue())
pcwatch.hidden, pcwatch.start_hidden = real_hidden, real_start
# ---- 'launch' waits for a recomp behind a launcher, not for an emulator that was open before
busy, asked, real_any, real_sleep, flag = {"gsmtestemu"}, [], sm.process_running_any, time.sleep, sys.platform
def running_any(n):
    asked.append(list(n))
    if "gsmtestrecomp" in n and len(n) == 1 and len(asked) > 3: busy.discard("gsmtestrecomp")
    return any(v in busy for v in n)
if WIN:
    entry = next(g for g in sm.expand_games(sm.load_config(), "Windows")["Games"] if g["Name"] == "Alpha Recomp")
    real_run, real_post = sm.subprocess.run, sm.post_game_backup
    sm.process_running_any = running_any; sm.time = type("T", (), dict(vars(time), sleep=staticmethod(lambda s: None)))
    sm.subprocess = type("S", (), dict(vars(subprocess), run=staticmethod(lambda *a, **k: (busy.add("gsmtestrecomp"), argparse.Namespace(returncode=0))[1])))
    order = []; sm.post_game_backup = lambda g, *a, **k: (order.append((g["Name"], "gsmtestrecomp" in busy)), ("backed_up", "ok"))[1]
    sm.start_launch_watcher = lambda *a, **k: None; sm.notify = lambda *a, **k: None
    cfg = sm.expand_games(sm.load_config(), "Windows"); cfg["Settings"]["SkipLaunchChecks"] = True
    worker = threading.Thread(target=lambda: sm.cmd_launch(argparse.Namespace(game="Alpha Recomp", command=["x"], force_nas=False), cfg, "Windows"), daemon=True); worker.start(); worker.join(60)
    report("10 'launch' waits for the recomp its launcher started, and not for an emulator that was open already", not worker.is_alive() and order[:1] == [("Alpha Recomp", False)] and all("gsmtestemu" not in n for n in asked if n != ["gsmtestemu"]), (worker.is_alive(), order, asked[:6]))
    sm.process_running_any, sm.time, sm.subprocess, sm.post_game_backup = real_any, time, subprocess, real_post
# ---- load, and once for real
if WIN:
    start, cpu = time.perf_counter(), time.process_time()
    for _ in range(50): pcwatch.running_programs()
    each = (time.process_time() - cpu) / 50
    report("11 one look costs far less than 1 % of a core (every 5 seconds)", each < 0.05, f"{each * 1000:.1f} ms")
    shutil.rmtree(solo); put(solo, "before " * 9, T); settings(PcWatch=True)
    game = w / "gsmtestgame.exe"; shutil.copy2(Path(os.environ["SystemRoot"]) / "System32" / "PING.EXE", game)
    pythonw = pcwatch.python_exe(True); env = dict(os.environ, APPDATA=str(w / "appdata"))
    run = [pythonw, "-B", str(d / "savemanager.py"), "pcwatch", "--auto"]
    one = subprocess.Popen(run, cwd=str(d), env=env, creationflags=subprocess.DETACHED_PROCESS, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True)
    log = lambda: "\n".join(p.read_text(encoding="utf-8", errors="replace") for p in (d / "Logs").rglob("Program-*.log"))
    def until(test, seconds):
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            if test(): return True
            time.sleep(0.5)
        return False
    up = until(lambda: "PCWATCH  started" in log(), 40)
    play = subprocess.Popen([str(game), "-n", "9", "127.0.0.1"], stdout=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)
    time.sleep(6.5); put(solo, "played for real " * 9, time.time()); play.wait(30)
    saved = until(lambda: "gsmtestgame: Solo backed up" in log(), 90)
    copies = [p.read_text() for p in (list(nas.rglob("Current/slot")) + list(local.rglob("Current/slot")))]
    two = subprocess.run(run, cwd=str(d), env=env, timeout=60, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); alive = one.poll() is None
    (d / "State" / "PC-pcwatch.stop").write_text("stop"); gone = until(lambda: one.poll() is not None, 40)
    if one.poll() is None: one.kill()
    report("12a for real, without a window: starts, sees the invented game close and backs its save up", up and saved and any("played for real" in c for c in copies), (up, saved, log()[-700:]))
    report("12b a second one ends by itself, the first stays", two.returncode == 0 and alive, two.returncode)
    report("12c told to stop: ends within seconds, no sign of life left", gone and one.returncode == 0 and not (d / "State" / "PC-pcwatch.json").exists() and not pcwatch.status(sm, "PC")[0], (gone, one.returncode, log()[-300:]))
print("\n".join(res))
