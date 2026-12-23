"""15.9.1 checks: launch gives its work to the PC watcher (TODO 324), and a device that never had a game in step. What and why (made-up games, saves
and one made-up NAS in a temporary folder; no real save, NAS, Steam or watcher of this computer):
1-23  Steam shows a game as running until 'launch' has made the backup and the upload (30 seconds and more), as if "Exit game" does not work.
      With the setting LaunchHandsOver launch leaves a note and ends as soon as the PC watcher has taken it. What must never happen: that both do
      the work, or nobody. So: the setting is off by default and then nothing changes; no answer, no watcher, an older watcher, a timed backup
      that is still busy or a fault means that launch does it itself, without a wait when that is known at once; the note goes to exactly one of
      the two (300 tries at the same moment); the watcher does all of it (keep in step, backup, RomM, last-run.txt, marker) once, also after a
      restart, a power cut or a backup that stopped halfway; a session that stays unfinished is still listed, and one the watcher works on is
      not; a game that was started again keeps its own lock file. On the Deck the setting does nothing.
24    The same with two real programs: the watcher in its own process, and a launch that ends with the game's exit code.
30-45 A new 1 hour save on a new device went over a 21 hour save on the NAS, because it was newer by date and nothing was in step yet. When the
      progress can be read and the NAS copy is further in anything (also "probably", also one game on a memory card), it must wait for your
      choice, with that reason: before a launch, in Sync and Sync all, in the direct backup, in the upload after a game, and for a device that
      lost its State folder. When nothing can be read, or nothing there is further, the date decides as before; AutoNewest and AlwaysLocal keep
      their meaning; Furthest settles it by itself where the save can be read exactly.
Checks 3, 6-20 and 24 fail on the code before this change because the hand-over does not exist there; 30-39, 42 and 44 because the save was replaced or
the reason was missing."""
import argparse, contextlib, io, json, os, shutil, struct, subprocess, sys, threading, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work); w = Path(work).resolve(); nas = w / "nas"; nas.mkdir(); res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {' / '.join(str(detail).split(chr(10)))[:600]}".encode("ascii", "backslashreplace").decode())
def check(name, test):                                      # a check that crashes on an older version is a failed check, the others go on
    try: report(name, *test())
    except Exception as error: report(name, False, f"{type(error).__name__}: {error}")
os.environ["GSM_GAME_LISTS"] = os.environ["GSM_SWITCH_GAMES"] = os.pathsep; os.environ["SAVEMANAGER_WATCH"] = "0"
for k in ("SteamTenfoot", "SteamGamepadUI", "SteamGameId", "SteamAppId", "SteamOverlayGameId"): os.environ.pop(k, None)
home = w / "home"; (home / "Roaming").mkdir(parents=True); os.environ.update(APPDATA=str(home / "Roaming"), LOCALAPPDATA=str(home / "Local"), USERPROFILE=str(home), HOME=str(home))
fwd = lambda p: str(p).replace("\\", "/")
P, NAMES = "Windows", ["Alpha", "Bravo", "Charlie", "Delta", "Echo", "Foxtrot", "Golf", "Hotel", "India", "Juliet", "Kilo", "Lima", "Mike"]
d, local = w / "PC", w / "local"; shutil.copytree(progdir, d); local.mkdir()
def settings(**more):
    st = {"SharedConfig": False, "DeviceName": "PC", "PcWatchTray": False, "WaitAfterGameExitSeconds": 0, "ShowProgressWindow": False, "LaunchHandsOver": True,
          "BackupRoots": {P: fwd(nas), "SteamDeck": fwd(nas)}, "FallbackRoots": {P: fwd(local), "SteamDeck": fwd(local)}, **more}
    (d / "Games.json").write_text(json.dumps({"Settings": st, "Games": [{"Name": n, "Source": fwd(w / "save" / n), "SourceSteamDeck": fwd(w / "save" / n), "Process": f"gsm{n}"} for n in NAMES]}))
settings(); sm = load(d, "t1594"); quiet(sm); sys.path.insert(0, str(d)); sm.make_windows_shortcut = lambda *a: None
for m in ("pcwatch", "saveread", "memcards", "gameids", "instep", "sendwaiting"): sys.modules.pop(m, None)
sys.modules["savemanager"] = sm
import pcwatch, saveread
assert pcwatch.__file__.startswith(str(d)) and str(sm.SCRIPT_DIR).startswith(str(w))
conf = lambda plat=P: sm.expand_games(sm.load_config(), plat)
game = lambda n: next(g for g in conf()["Games"] if g["Name"] == n)
def hush(f, *a, **k):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out): r = f(*a, **k)
    return r, out.getvalue()
@contextlib.contextmanager
def swapped(thing, **new):
    old = {k: getattr(thing, k, None) for k in new}; [setattr(thing, k, v) for k, v in new.items()]
    try: yield
    finally: [setattr(thing, k, v) for k, v in old.items()]
def rd(p): return {q.relative_to(p).as_posix(): q.read_text() for q in Path(p).rglob("*") if q.is_file()} if Path(p).exists() else {}
cur = lambda n: rd(sm.game_dir(nas, n) / "Current").get("s")
state = d / "State"; state.mkdir(exist_ok=True)
lock = lambda n: sm.launch_lock_path("PC", n)
notes_of = lambda n: sorted(p.suffix for p in state.glob(f"PC-launch-{n}.*"))

# ---------------------------------------------------------------- A: launch gives its work to the PC watcher
class Quick:                                                # launch waits 10 seconds for a program on the PC: not here
    sleep = staticmethod(lambda s: time.sleep(min(s, 0.05)))
    def __getattr__(self, name): return getattr(time, name)
sm.time = Quick(); sm.process_running_any = lambda names: False; sm.start_launch_watcher = lambda *a, **k: False
names, numbers, did, told = set(), set(), [], []
def job(*words):                                            # the program that the watcher starts, here in this process
    did.append(" ".join(words))
    return hush(sm.handed_to_watcher, int(words[1]), conf(), P)[0] if words[0] == "launchwatch" else 0
def watcher(command=job): x = pcwatch.Watcher(sm, P, running=lambda: (set(names), set(numbers)), command=command, notice=lambda a, b: told.append(b)); x.next_fetch = 1e12; return x
def free():
    if sm.BACKUP_LOCK.locked(): sm.BACKUP_LOCK.release()
def launch(n, text, x=None, plat=P, force=False, code=7):
    """A real 'launch' of a made-up game (a line of python that writes its save), next to a watcher that looks ten times a second. Returns
    (exit code, seconds after the game)."""
    f = w / "save" / n / "s"; f.parent.mkdir(parents=True, exist_ok=True); done = {}
    line = f"import time; open({str(f)!r}, 'w').write({text!r}); raise SystemExit({code})"; ended = []; real = subprocess.run
    def run(*a, **k): r = real(*a, **k); ended.append(time.monotonic()); return r
    def go(): done["code"] = sm.cmd_launch(argparse.Namespace(game=n, command=[sys.executable, "-B", "-c", line], force_nas=force), conf(plat), plat); done["end"] = time.monotonic()
    numbers.add(os.getpid())
    with swapped(sm, subprocess=type("S", (), dict(vars(subprocess), run=staticmethod(run)))), contextlib.redirect_stdout(io.StringIO()):
        t = threading.Thread(target=go, daemon=True); t.start()
        while t.is_alive():
            if x: x.look()
            time.sleep(0.05)
    numbers.discard(os.getpid()); free()
    return done.get("code"), done.get("end", 0) - (ended or [0])[0]
hold = pcwatch.only_one(d)                                  # "a watcher runs": this process holds its name

item = next(i for i in sm.SETTING_ITEMS if i[2] == "LaunchHandsOver")      # 15.9.36: a newer one stands after it
report("1 the setting: after all the others, off until you want it, known, and it says that it does nothing on the Deck",
       item[2] == "LaunchHandsOver" and sm.setting_default(item[4]) is False and "Deck" in item[4] and not hush(sm.config_typos, sm.read_games_json()[0])[0], (item, sm.config_typos(sm.read_games_json()[0])))
def two():
    settings(LaunchHandsOver=False); x = watcher(); x.look(); did.clear(); r = launch("Alpha", "off", x); settings()
    return r[0] == 7 and did == [] and cur("Alpha") == "off" and notes_of("Alpha") == [], (r, did, cur("Alpha"), notes_of("Alpha"))
check("2 the setting is off: launch does everything itself, as before", two)
def three():
    def real(*words):                                       # the real command line, in a program of its own
        did.append(" ".join(words)); return subprocess.run([sys.executable, "-B", str(d / "savemanager.py"), "--os", P, *words], stdin=subprocess.DEVNULL, capture_output=True, timeout=120).returncode
    x = watcher(real); x.look(); did.clear(); ran = sm.after_launch; mine = []
    with swapped(sm, after_launch=lambda *a: mine.append(1) or ran(*a)): r = launch("Bravo", "first", x)
    before = (cur("Bravo"), notes_of("Bravo"), list(did)); (d / "Logs").mkdir(exist_ok=True); [p.unlink() for p in (d / "Logs").rglob("last-run.txt")]
    for _ in range(3): x.look()
    last = [p.read_text(encoding="utf-8") for p in (d / "Logs").rglob("last-run.txt")]
    return (r[0] == 7 and r[1] < 5 and not mine and before == (None, [".lock", ".taken"], []) and cur("Bravo") == "first" and notes_of("Bravo") == []
            and len(did) == 1 and did[0].startswith("launchwatch") and len(last) == 1 and "Game: Bravo" in last[0] and "result: backed_up" in last[0]
            and "Bravo: backed up" in x.last), (r, mine, before, cur("Bravo"), notes_of("Bravo"), did, last, x.last)
check("3 launch ends with the game's exit code before the backup; the watcher makes it, once, with last-run.txt and its line in the log", three)
def four():
    order = []; launched = []
    with swapped(sm, step_now=lambda *a: order.append(("step", a[2])) or [], post_game_backup=lambda g, st, p, dev, force=False: order.append(("backup", g["Name"], force)) or ("backed_up", "pushed"),
                 romm_auto_sync=lambda st, p, g, when="": order.append(("romm", when)), clear_playing_marker=lambda f, dev: order.append(("marker", f.name)), record_session=lambda *a: launched.append(a[1])):
        x = watcher(); x.look(); launch("Charlie", "x", x, force=True); first = list(order); order.clear()
        for _ in range(3): x.look()
    return ("step", "after the game") not in first and launched == ["Charlie"] and order == [("step", "after the game"), ("backup", "Charlie", True), ("romm", "after the game"), ("marker", "Charlie")], (first, order, launched)
check("4 the watcher does what launch owed: keep in step, the backup (with --force-nas), RomM, the 'playing now' marker; play time is counted once, by launch", four)
def five():
    x = watcher(); x.look(); did.clear()
    with swapped(sm, HANDOVER_SECONDS=1): r = launch("Delta", "no answer")      # the watcher is there, but busy with something long
    a = (cur("Delta"), notes_of("Delta"))
    for _ in range(3): x.look()
    return r[0] == 7 and r[1] >= 1 and a == ("no answer", []) and did == [], (r, a, did)
check("5 no answer: launch takes its note back and does everything itself; the watcher finds nothing later", five)
def six():
    x = watcher(); x.look(); file = x.file("json"); data = json.loads(file.read_text()); old = {k: v for k, v in data.items() if k != "takes"}; took = []
    file.write_text(json.dumps(old)); took.append((pcwatch.takes_launches(sm, "PC"), launch("Echo", "old watcher")[1], cur("Echo")))
    file.write_text(json.dumps(data)); pcwatch.let_go(hold); took.append((pcwatch.takes_launches(sm, "PC"), launch("Echo", "no watcher")[1], cur("Echo"))); globals()["hold"] = pcwatch.only_one(d)
    x.file("stop").write_text("stop"); took.append((pcwatch.takes_launches(sm, "PC"), launch("Echo", "stopping")[1], cur("Echo"))); x.file("stop").unlink()
    return "takes" in data and [t[0] for t in took] == [False] * 3 and all(t[1] < 8 for t in took) and [t[2] for t in took] == ["old watcher", "no watcher", "stopping"], took
check("6 a watcher from before 15.9.1, one that does not run, one that is being stopped: launch does it itself and does not wait", six)
def seven():
    x = watcher(); x.look(); did.clear(); real = sm.write_json_atomic
    def full(path, data, **k):
        if str(path).endswith(".note"): raise OSError("no room")
        return real(path, data, **k)
    with swapped(sm, write_json_atomic=full): r = launch("Foxtrot", "disk full", x)
    return r[0] == 7 and cur("Foxtrot") == "disk full" and notes_of("Foxtrot") == [] and did == [], (r, cur("Foxtrot"), notes_of("Foxtrot"), did)
check("7 the note cannot be written: launch does it itself", seven)
def eight():
    settings(LaunchHandsOver=True); x = watcher(); x.look(); did.clear(); r = launch("Foxtrot", "on the Deck", x, plat="SteamDeck")
    return cur("Foxtrot") == "on the Deck" and did == [], (r, did)
check("8 on the Deck the setting does nothing", eight)
def nine():
    x = watcher(); x.look(); did.clear(); sm.BACKUP_LOCK.acquire(); threading.Timer(3, lambda: sm.BACKUP_LOCK.locked() and sm.BACKUP_LOCK.release()).start(); r = launch("Foxtrot", "timed", x)
    return cur("Foxtrot") == "timed" and did == [] and notes_of("Foxtrot") == [], (r, did)
check("9 a timed backup of launch is still busy: ending now would cut it off, so launch stays", nine)
def ten():
    both = nobody = mine = 0; pace = sys.getswitchinterval(); sys.setswitchinterval(1e-5); one = lock("Race"); note, taken = sm.handed_note(one), sm.handed_note(one, True)
    for n in range(300):
        taken.unlink(missing_ok=True); one.write_text(str(os.getpid())); sm.write_json_atomic(note, {"pid": os.getpid(), "game": "Race", "started": "x", "closed": "x", "at": 1}); go = threading.Barrier(2); won = []
        def take():
            go.wait()
            try: os.replace(note, taken)
            except OSError: pass
        t = threading.Thread(target=take); t.start(); go.wait(); until = time.perf_counter() + n % 30 * 0.0003
        while time.perf_counter() < until: pass             # sometimes one is first, sometimes the other
        if sm.take_back(one): won.append("launch")
        t.join(); won += ["watcher"] if taken.exists() else []      # what counts is the note that is left when both are done (pcwatch.handed_work)
        both += len(won) == 2; nobody += not won; mine += won == ["launch"]
    [p.unlink(missing_ok=True) for p in (one, note, taken)]; sys.setswitchinterval(pace)
    return both == nobody == 0 and 0 < mine < 300, f"both {both}, nobody {nobody}, launch {mine}, watcher {300 - mine}"
check("10 both reach for the note at the same moment, 300 times: always exactly one gets it", ten)

def handed(n, text):
    """A launch that ended after the watcher took its note; the watcher has done nothing yet."""
    x = watcher(); x.look(); told.clear(); launch(n, text, x); did.clear(); taken = sm.handed_note(lock(n), True)
    taken.write_text(json.dumps(dict(json.loads(taken.read_text()), pid=999999999))); lock(n).write_text("999999999"); return x      # a number that no program has: this one still runs
def eleven():
    handed("Golf", "restart"); a = notes_of("Golf"); y = watcher(); y.look(); y.look(); z = watcher(); z.look()
    return a == [".lock", ".taken"] and len(did) == 1 and cur("Golf") == "restart" and notes_of("Golf") == [], (a, did, notes_of("Golf"))
check("11 the watcher is restarted (Upgrade, new month) between the answer and the work: the next one does it, once", eleven)
def twelve():
    x = handed("Golf", "note left"); x.look(); did.clear(); lock("Golf").write_text("999999999")      # the PC went off while launch waited: nobody took the note
    sm.write_json_atomic(sm.handed_note(lock("Golf")), {"pid": 999999999, "game": "Golf", "device": "PC", "started": "2026-01-01T10:00:00", "closed": "2026-01-01T11:00:00", "at": 1.0}); (w / "save" / "Golf" / "s").write_text("after the power cut")
    y = watcher(); y.look(); y.look(); return len(did) == 1 and cur("Golf") == "after the power cut" and notes_of("Golf") == [], (did, notes_of("Golf"))
check("12 the PC went off before the watcher answered: found at its next start", twelve)
def thirteen():
    global hold
    handed("Hotel", "menu"); busy = [g["Name"] for g, _ in sm.unfinished_sessions("PC", conf()["Games"])]; pcwatch.let_go(hold); left = sm.unfinished_sessions("PC", conf()["Games"]); [p.unlink() for p in (d / "Logs").rglob("last-run.txt")]
    r = hush(sm.back_up_unfinished, *left[0], conf(), P)[0] if left else None; hold = pcwatch.only_one(d); last = [p.read_text(encoding="utf-8") for p in (d / "Logs").rglob("last-run.txt")]; x = watcher(); x.look()
    return busy == [] and [g["Name"] for g, _ in left] == ["Hotel"] and r == ("backed_up", "pushed") and cur("Hotel") == "menu" and notes_of("Hotel") == [] and did == [] and len(last) == 1, (busy, left, r, last, did)
check("13 the menu: nothing to ask while the watcher works on it; without a watcher the session is listed, and Y does everything that was left", thirteen)
def fourteen():
    x = handed("Hotel", "asked not to"); lock("Hotel").unlink(); x.look(); return did == [] and notes_of("Hotel") == [], (did, notes_of("Hotel"))
check("14 settled in the menu meanwhile (D = do not ask again): the watcher leaves it", fourteen)
def fifteen():
    x = handed("India", "cut off"); real = x.command; tries = []
    def killed(*words): tries.append(words); x.hung = True; return -1
    x.command = killed; x.look(); a = (notes_of("India"), len(told)); x.command = real; x.look(); b = (cur("India"), notes_of("India"), "backup India" in x.troubles)
    x = handed("India", "always cut off"); x.command = killed; tries.clear(); [x.look() for _ in range(8)]; listed = [g["Name"] for g, _ in sm.unfinished_sessions("PC", conf()["Games"])]; c = (len(tries), notes_of("India"), listed); lock("India").unlink()
    return a == ([".lock", ".taken"], 1) and b == ("cut off", [], False) and c == (3, [".lock"], ["India"]), (a, b, c, told)
check("15 the backup is stopped halfway: a notice, and done again at the next look; three times: given up, and the session stays listed", fifteen)
def sixteen():
    x = handed("India", "fails")
    with swapped(sm, post_game_backup=lambda *a, **k: ("failed", "none")): x.look(); x.look()
    r = (len(did), len(told), "backup India" in pcwatch.problems(sm, "PC"), notes_of("India"), [g["Name"] for g, _ in sm.unfinished_sessions("PC", conf()["Games"])]); lock("India").unlink(); x.solved("backup India")
    return r == (1, 1, True, [".lock"], ["India"]), (r, told)
check("16 the backup fails: one notice, kept for Status and NEEDS YOU, and the session stays listed", sixteen)
def seventeen():
    x = handed("Juliet", "first session"); lock("Juliet").write_text("4242"); calls = []
    with swapped(sm, step_now=lambda *a: calls.append("step") or [], romm_auto_sync=lambda *a: calls.append("romm"), clear_playing_marker=lambda *a: calls.append("marker")): x.look()
    r = (cur("Juliet"), calls, notes_of("Juliet"), lock("Juliet").read_text()); lock("Juliet").unlink(); return r == ("first session", [], [".lock"], "4242"), r
check("17 the game was started again before the watcher began: only the backup is made, the lock file and the marker of the new launch stay", seventeen)
def eighteen():
    x = watcher(); x.settings["WaitAfterGameExitSeconds"] = 0; x.look(); did.clear(); names.add("gsmkilo"); x.look(); launch("Kilo", "seen by the watcher too", x); names.discard("gsmkilo"); old = time.time() - 60; os.utime(w / "save" / "Kilo" / "s", (old, old))
    for _ in range(4): x.look()
    return len(did) == 1 and did[0].startswith("launchwatch") and not x.closed and cur("Kilo") == "seen by the watcher too", (did, x.closed, x.history)
check("18 the watcher saw the program close as well: one backup, not two", eighteen)
def nineteen():
    x = watcher(); x.look(); did.clear()
    with swapped(x, busy=lambda: True): r = launch("Lima", "waits", x); x.look(); a = (notes_of("Lima"), list(did), bool(x.handing)); stamp = x.files_stamp; x.next_minute = 0; x.changing = [1, 2, 3]
    x.busy = lambda: True; x.files_stamp = lambda: stamp()[:2] + [1, 2, 3]; stays = x.look(); x.busy = lambda: False; x.look(); x.next_minute = 0; restarts = x.look(); del x.busy
    return r[1] < 5 and a == ([".lock", ".taken"], [], True) and stays is True and cur("Lima") == "waits" and restarts is False and x.again, (r, a, stays, restarts, did)
check("19 another backup is running: the answer comes at once, the work waits for its turn, and an Upgrade waits for the work", nineteen)
def twenty():
    save = w / "save" / "Mike" / "s"; save.parent.mkdir(parents=True, exist_ok=True); save.write_text("PC 1"); hush(sm.post_game_backup, game("Mike"), conf()["Settings"], P, "PC"); there = sm.game_dir(nas, "Mike")
    x = watcher(); x.look(); told.clear(); launch("Mike", "PC 2", x); (there / "Current" / "s").write_text("Deck 2"); m = json.loads((there / "meta.json").read_text()); files = sm.list_files(there / "Current", [], [])
    (there / "meta.json").write_text(json.dumps(dict(m, digest=sm.folder_digest(files), last_device="Deck"))); sm.note_conflict("PC", "Mike", "changed on both devices"); x.look()
    r = (cur("Mike"), any("waits for your choice" in t for t in x.history), any("two different saves" in t for t in told), notes_of("Mike")); sm.note_conflict("PC", "Mike"); return r == ("Deck 2", True, True, []), (r, x.last, told)
check("20 the other device saved too: nothing is replaced, a notice, and it waits in NEEDS YOU", twenty)
def twenty1():
    x = watcher(); (state / "PC-launch-Broken.taken").write_text("{half"); (state / "PC-launch-Broken.lock").write_text("999999999"); did.clear(); x.look(); a = notes_of("Broken"); (state / "PC-launch-Broken.lock").unlink(); x.look()
    return did == [] and a == [".lock", ".taken"] and notes_of("Broken") == [], (did, a, notes_of("Broken"))
check("21 a note that cannot be read (power cut): nothing is guessed, and it goes away with its lock file", twenty1)
check("22 nothing is left in State, and the note never goes to the NAS with the State files (*.json)", lambda: (not list(state.glob("*.note")) + list(state.glob("*.taken")) and sm.handed_note(lock("A.b c")).name == "PC-launch-A.b c.note", [p.name for p in state.iterdir()]))
r = subprocess.run([sys.executable, "-B", str(d / "savemanager.py"), "--os", P, "launchwatch", "1", "--handed"], stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=120)
report("23 the command without a note ends quietly", r.returncode == 0 and not r.stderr, (r.returncode, r.stderr[-300:]))
pcwatch.let_go(hold); [p.unlink() for p in state.glob("PC-pcwatch*") if p.suffix == ".json"]

def twenty4():
    """Two real programs, as on the PC. The watcher is started by hand (no setting, no shortcut, no icon) and ended with its own stop file."""
    book = json.loads((d / "Games.json").read_text()); [g.pop("Process") for g in book["Games"] if g["Name"] == "Alpha"]; (d / "Games.json").write_text(json.dumps(book))      # no program name: no wait of 10 seconds
    run = [sys.executable, "-B", str(d / "savemanager.py"), "--os", P]; quietly = dict(stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); two = subprocess.Popen(run + ["pcwatch"], **quietly)
    try:
        until = time.time() + 60
        while time.time() < until and not pcwatch.takes_launches(sm, "PC"): time.sleep(0.3)
        ready = pcwatch.takes_launches(sm, "PC"); f = w / "save" / "Alpha" / "s"; mark = w / "closed.txt"
        line = f"import time; open({str(f)!r}, 'w').write('two programs'); open({str(mark)!r}, 'w').write(str(time.time())); raise SystemExit(5)"
        code = subprocess.run(run + ["launch", "Alpha", "--", sys.executable, "-B", "-c", line], timeout=120, **quietly).returncode; after = time.time() - float(mark.read_text()); at_the_end = notes_of("Alpha")
        until = time.time() + 60
        said = lambda: sum("Alpha: backed up (handed over by 'launch')" in line for p in (d / "Logs").rglob("Program-*.log") for line in p.read_text(encoding="utf-8").splitlines())
        while time.time() < until and (notes_of("Alpha") or not said()): time.sleep(0.3)
        time.sleep(1)
    finally:
        (state / "PC-pcwatch.stop").write_text("stop")
        try: two.wait(60)
        except subprocess.TimeoutExpired: two.kill()
    return ready and code == 5 and after < 13 and at_the_end != [] and notes_of("Alpha") == [] and cur("Alpha") == "two programs" and said() == 1, (ready, code, round(after, 1), at_the_end, notes_of("Alpha"), cur("Alpha"), said())
if sys.platform.startswith("win"): check("24 two real programs: launch ends with exit code 5 within the time the watcher needs to look, the backup follows", twenty4)
if "--only-a" in sys.argv: print("\n".join(res)); sys.exit()

# ---------------------------------------------------------------- B: a device that never had the game in step (two devices, one NAS)
H, D, nas2 = 3600, {}, w / "nas2"; nas2.mkdir(); tick = [0]
def stamp(author=None): tick[0] += 1; return time.strftime("%Y-%m-%d__%H-%M-%S", time.localtime(time.time() - 9000 + tick[0])) + "__" + (author or "x")
GAMES = ["Asks", "Later", "Sync", "Direct", "Card", "Lost State", "Unreadable", "Here Further", "Newest", "Mine", "Exact", "Guess", "Choose Mine", "Choose NAS", "Watcher", "Group", "Preview", "Cancel"]
for dev, plat in (("PC", "Windows"), ("Deck", "SteamDeck")):
    f = w / f"two{dev}"; shutil.copytree(progdir, f); (w / f"two-local{dev}").mkdir()
    (f / "Games.json").write_text(json.dumps({"Settings": {"SharedConfig": False, "DeviceName": dev, "KeepInStep": False, "ShowProgressWindow": False, "BackupRoots": {plat: fwd(nas2)}, "FallbackRoots": {plat: fwd(w / f"two-local{dev}")}},
        "Games": [{"Name": n, "Source": fwd(w / "savePC" / n), "SourceSteamDeck": fwd(w / "saveDeck" / n), **({"SwitchTitleID": "0100F2C0115B6000"} if n in ("Exact",) else {})} for n in GAMES]}))
    s = load(f, "t1594" + dev); quiet(s); s.make_stamp = stamp; s.make_windows_shortcut = lambda *a: None; c = s.load_config(); D[dev] = (s, plat, c, c["Settings"], {g["Name"]: g for g in c["Games"]})
deck, dplat, dconf, dst, games = D["Deck"]
timed = lambda hours: {"save.json": json.dumps({"totalPlayTime": hours * H}).encode()}
def table(seconds, life=24): b = bytearray(0x28 + 4 * 8); b[:4] = b"\4\3\2\1"; struct.pack_into("<I", b, 8, len(b)); struct.pack_into("<8I", b, 0x28, 1, 2, 0xE573F564, int(seconds), 0xFBE01DA1, life, 7, 0xffffffff); return bytes(b)
def card(*saves):                                           # a PS1 card: (code, title) of each save, one block each
    b = bytearray(131072); b[:2] = b"MC"; b[127] = 0x0e
    for n in range(1, 16): b[n * 128] = 0xa0
    for n, (code, title) in enumerate(saves, start=1):
        e = n * 128; b[e] = 0x51; b[e + 8:e + 10] = b"\xff\xff"; b[e + 10:e + 10 + len(code)] = code.encode(); b[n * 8192:n * 8192 + 2] = b"SC"; b[n * 8192 + 4:n * 8192 + 4 + len(title)] = title.encode()
    return {"card.mcd": bytes(b)}
clock = [time.time() - 100000]
def save(dev, n, files):
    p = w / f"save{dev}" / n; shutil.rmtree(p, ignore_errors=True); clock[0] += 100
    for name, data in files.items(): (p / name).parent.mkdir(parents=True, exist_ok=True); (p / name).write_bytes(data); os.utime(p / name, (clock[0], clock[0]))
raw = lambda p: {q.relative_to(p).as_posix(): q.read_bytes() for q in p.rglob("*") if q.is_file()} if p.exists() else {}
live = lambda n, dev="Deck": raw(w / f"save{dev}" / n)
shared = lambda n: raw(deck.game_dir(nas2, n) / "Current")
def kept(n, root=None):                                     # every version, without the label of a pinned one
    folder = deck.game_dir(root or nas2, n) / "Versions"
    return [{k: v for k, v in raw(one).items() if k != deck.PIN_FILE} for one in folder.iterdir()] if folder.is_dir() else []
played = lambda dev, n: hush(D[dev][0].post_game_backup, D[dev][4][n], D[dev][3], D[dev][1], dev)[0]
def new_device(n, there, here):                             # the PC played on for days; then the game is started for the first time on the Deck
    save("PC", n, there); played("PC", n); save("Deck", n, here); assert shared(n) == there and deck.get_base("Deck", n) is None
def before_launch(n, answer=None, **policy):
    asked = []
    with swapped(deck, prompt_choice=lambda title, text, labels: asked.append(text) or answer): r = hush(deck.pre_launch_check, dict(games[n], **policy), dst, dplat, "Deck")[0]
    return r, asked
why = lambda n: str((deck.load_conflicts("Deck").get(n) or {}).get("why", ""))
def syncall(preview=False, only="", **st):
    said = []; real = {k: getattr(deck.log, k) for k in ("info", "warning")}; c = deck.load_config(); c["Settings"].update(st)
    for k in real: setattr(deck.log, k, lambda t, *a, **x: said.append(t % a if a else t))
    try: out = hush(deck.cmd_syncall, argparse.Namespace(yes=True, only=only, skip="", preview=preview), c, dplat)[1]
    finally: [setattr(deck.log, k, v) for k, v in real.items()]
    return out + "\n".join(said)

def thirty():
    new_device("Asks", timed(21), timed(1)); r, asked = before_launch("Asks"); after = played("Deck", "Asks")
    return r is True and len(asked) == 1 and "21:00 h against 1:00 h here" in asked[0] and "probably further" in asked[0] and shared("Asks") == timed(21) and live("Asks") == timed(1) and "21:00 h" in why("Asks"), (r, asked, after, why("Asks"))
check("30 before a launch: 1 hour here (newer), 21 hours on the NAS: asked with the reason; without an answer nothing is replaced and it waits", thirty)
def thirty1():
    new_device("Later", timed(21), timed(1)); r, asked = before_launch("Later", 0); return live("Later") == timed(21) and shared("Later") == timed(21) and why("Later") == "" and played("Deck", "Later")[1] == "same", (r, asked, live("Later"))
check("31 answered with the cloud save: it is fetched", thirty1)
def thirty2():
    new_device("Sync", timed(21), timed(1)); played("Deck", "Sync"); a = why("Sync"); deck.note_conflict("Deck", "Sync"); hush(deck.cmd_sync, None, dconf, dplat); b = why("Sync"); deck.note_conflict("Deck", "Sync"); text = syncall(only="sync")
    return all("21:00 h" in t for t in (a, b, why("Sync"))) and shared("Sync") == timed(21) and "NEEDS YOUR DECISION" in text and "21:00 h against 1:00 h" in text, (a, b, why("Sync"), text[-900:])
check("32 the upload after a game, Sync and Sync all: it waits in NEEDS YOU with that reason, each of them alone", thirty2)
def thirty3():
    new_device("Direct", timed(21), timed(1)); r = hush(deck.backup_game, games["Direct"], dst, dplat, nas2, "Deck", False)[0]
    return r == "conflict" and shared("Direct") == timed(21) and timed(1) in kept("Direct") and "21:00 h" in why("Direct"), (r, shared("Direct"), why("Direct"))
check("33 a backup straight to the NAS: not replaced, this device's save is kept in Versions", thirty3)
def thirty4():
    new_device("Card", card(("BASLUS-00067A", "ONE 21:00"), ("BASLUS-00068A", "TWO 02:00")), card(("BASLUS-00067A", "ONE 22:00"), ("BASLUS-00068A", "TWO 01:00"))); r, asked = before_launch("Card")
    text = saveread.further_there(deck, games["Card"], deck.list_files(w / "saveDeck" / "Card", [], []), deck.list_files(w / "savePC" / "Card", [], []))
    return len(asked) == 1 and "TWO 02:00 against TWO 01:00 here" in asked[0] and "ONE" not in asked[0].split("cloud save from")[0].split("further")[1].split(")")[0] and "probably" in text, (asked, text)
check("34 a memory card: one game on it is further on the NAS, another one here: asked, with the name of that game", thirty4)
def thirty5():
    pc, plat, conf_, st, g = D["PC"]; save("PC", "Lost State", timed(21)); played("PC", "Lost State"); state_ = pc.read_state("PC"); state_.pop("Lost State"); pc.write_json_atomic(pc.state_file("PC"), state_)      # Windows new, the same device name
    record = pc.game_dir(nas2, "Lost State") / "meta.json"; record.write_text(json.dumps(dict(json.loads(record.read_text()), last_backup="2026-01-01T10:00:00")))
    shutil.rmtree(pc.game_dir(w / "two-localPC", "Lost State")); save("PC", "Lost State", timed(1)); r = played("PC", "Lost State"); a = shared("Lost State"); r2 = hush(pc.backup_game, g["Lost State"], st, plat, nas2, "PC", False)[0]
    return a == timed(21) and r[1] == "nas_changed" and r2 == "conflict" and shared("Lost State") == timed(21), (r, r2, a, shared("Lost State"))
check("35 a device that was set up again (its own save is on the NAS, State is gone): the upload and the direct backup stop too", thirty5)
def thirty6():
    a, b = {"s": b"21 hours, but who can read it"}, {"s": b"new"}; new_device("Unreadable", a, b); r, asked = before_launch("Unreadable"); played("Deck", "Unreadable"); first = shared("Unreadable") == a and why("Unreadable") != ""      # 16.0: was "the newer one wins, no question"
    r, again = before_launch("Unreadable", 1); played("Deck", "Unreadable"); return len(asked) == len(again) == 1 and first and shared("Unreadable") == b and a in kept("Unreadable") and why("Unreadable") == "", (asked, first, shared("Unreadable"), why("Unreadable"))
check("36 nothing can be read: asked (16.0; the newer date decided); no answer = not replaced, this device's save = sent and the other one goes to Versions", thirty6)
def thirty7():
    new_device("Here Further", timed(1), timed(21)); r, asked = before_launch("Here Further"); played("Deck", "Here Further"); return asked == [] and shared("Here Further") == timed(21) and why("Here Further") == "", (asked, shared("Here Further"))
check("37 this device is newer and further: no question", thirty7)
def thirty8():
    out = {}
    for n, policy in (("Newest", "AutoNewest"), ("Mine", "AlwaysLocal")): new_device(n, timed(21), timed(1)); games[n]["ConflictPolicy"] = policy; r, asked = before_launch(n); played("Deck", n); out[n] = (asked, shared(n) == timed(1), timed(21) in kept(n))
    return all(v == ([], True, True) for v in out.values()), out
check("38 AutoNewest and AlwaysLocal keep their meaning: no question, this device's save, the other one in Versions", thirty8)
def thirty9():
    zelda = lambda hours, life=24: {"slot_00/progress.sav": table(hours * H, life)}; new_device("Exact", zelda(21, 40), zelda(15)); r, asked = before_launch("Exact", ConflictPolicy="Furthest"); a = live("Exact")
    new_device("Guess", timed(21), timed(1)); r2, asked2 = before_launch("Guess", ConflictPolicy="Furthest"); save("Deck", "Exact", zelda(16)); deck.state_file("Deck").write_text("{}"); text = syncall(only="exact", ConflictPolicy="Furthest")
    return asked == [] and a == zelda(21, 40) and len(asked2) == 1 and "Not certain which save is further" in asked2[0] and "21:00 h" in asked2[0] and live("Exact") == zelda(21, 40) and zelda(16) in kept("Exact") + kept("Exact", w / "two-localDeck"), (asked, a == zelda(21, 40), asked2, live("Exact") == zelda(21, 40), text[-600:])
check("39 Furthest: read exactly, the save on the NAS is taken by itself (launch and Sync all, yours in Versions); a guess is asked", thirty9)
def forty():
    out = []
    for n, pick, want in (("Choose Mine", "mine", timed(1)), ("Choose NAS", "nas", timed(21))):
        new_device(n, timed(21), timed(1)); played("Deck", n); noted = why(n); seen = []; said = hush(deck.settle_one, games[n], dconf, dplat, lambda g, det: seen.append(deck.conflict_text(g, det, "Deck")) or pick)[0]; syncall(only="choose"); out.append(("21:00 h" in noted, "21:00 h against 1:00 h" in seen[0], shared(n) == want, live(n) == want, why(n)))
    return out == [(True, True, True, True, "")] * 2, out
check("40 choosing in NEEDS YOU works both ways and settles it", forty)
def forty1():
    new_device("Watcher", timed(21), timed(1)); said = hush(deck.pull_now, games["Watcher"], dconf, dplat)[0]; return "21:00 h" in said and not said.startswith("Both devices") and "21:00 h" in why("Watcher") and live("Watcher") == timed(1), (said, why("Watcher"))
check("41 the watcher's fetch and 'get the other device's save now': nothing changed, noted with the reason", forty1)
def forty2():
    new_device("Group", timed(21), timed(1)); r = hush(deck.backup_group, [games["Group"]], dst, dplat, "Deck")[0]; return shared("Group") == timed(21) and "21:00 h" in why("Group"), (r, why("Group"))
check("42 the backup after a whole group (launchgroup)", forty2)
def forty3():
    before = {k: v.read_bytes() for k, v in deck.list_files(w / "twoDeck" / "State", [], []).items() if k.endswith(".json")}; new_device("Preview", timed(21), timed(1)); text = syncall(True, "preview"); same = before == {k: v.read_bytes() for k, v in deck.list_files(w / "twoDeck" / "State", [], []).items() if k.endswith(".json")}
    return "21:00 h against 1:00 h here" in text and "you are asked" in text and "would be uploaded" not in text.lower() and same, (same, text)
check("43 the preview of Sync all says it and changes nothing", forty3)
def forty4():
    f = saveread.further_there; files = lambda named, at: (save("Deck", at, named), deck.list_files(w / "saveDeck" / at, [], []))[1]; g = {"Name": "Card"}
    empty = f(deck, g, files(card(), "r1"), files(card(("BASLUS-00067A", "ONE 21:00")), "r2")); kinds = f(deck, g, files(card(("BASLUS-00067A", "ONE 50%")), "r3"), files(card(("BASLUS-00067A", "ONE 21:00")), "r4"))
    other = f(deck, g, files({"a.json": timed(1)["save.json"]}, "r5"), files({"b.json": timed(21)["save.json"]}, "r6")); one_side = f(deck, g, files({"save.json": b"{}"}, "r7"), files(timed(21), "r8")); alike = f(deck, g, files(timed(21), "r9"), files(timed(21), "r10"))
    return "is only there" in empty and kinds == other == one_side == alike == "", (empty, kinds, other, one_side, alike)
check("44 an empty card against one with a save counts; a play time against a percent, another game's files, one side unreadable, the same: nothing is claimed", forty4)
def forty5():
    new_device("Cancel", timed(21), timed(1)); r, asked = before_launch("Cancel", 1); played("Deck", "Cancel"); syncall(only="cancel"); return shared("Cancel") == timed(1) and timed(21) in kept("Cancel") and why("Cancel") == "", (r, shared("Cancel"), why("Cancel"))
check("45 answered with 'keep this device's save': it is sent, the 21 hours are in Versions", forty5)
print("\n".join(res))
