"""15.8.0 checks. What and why:
sendwaiting.py - a backup that never reached the NAS must get there by itself, through Sync's own checks, and nothing else may: an older
backup, or a save that waits for a choice, stays. The timer looks every 15 minutes, so a look with nothing waiting must be free: no NAS, no
log, no shared settings. Not while a game runs, not in Holiday mode; a NAS that needs a moment after waking up gets it. The timer's files
must survive odd folder names, and a refusal by systemd must be said. No real timer is made here: systemctl and the home folder are made up."""
import contextlib, io, json, os, shutil, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work); w = Path(work); d = w / "Deck"; shutil.copytree(progdir, d); res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {' / '.join(str(detail).split(chr(10)))[:500]}")
os.environ["GSM_GAME_LISTS"] = os.environ["GSM_SWITCH_GAMES"] = os.pathsep
nas, local, home = w / "nas", w / "local", w / "save"; nas.mkdir(); local.mkdir(); fwd = lambda p: str(p).replace("\\", "/")
both = lambda p: {k: fwd(p) for k in ("Windows", "SteamDeck", "Linux")}
base = {"Settings": {"SharedConfig": False, "DeviceName": "Deck", "KeepInStep": False, "BackupRoots": both(nas), "FallbackRoots": both(local)},
        "Games": [{"Name": n, "Source": fwd(home / n), "SourceSteamDeck": fwd(home / n)} for n in ("Alpha", "Beta", "Gamma")]}
(d / "Games.json").write_text(json.dumps(base))
sm = load(d, "t1580"); quiet(sm); sys.path.insert(0, str(d)); sys.modules["savemanager"] = sm; sys.modules.pop("sendwaiting", None)
import sendwaiting as s
assert s.__file__.startswith(str(d))
config = sm.load_config(); st = config["Settings"]; games = {g["Name"]: g for g in config["Games"]}; P = "SteamDeck"
def hush(f, *a, **k):
    out = io.StringIO()
    with contextlib.redirect_stdout(out): r = f(*a, **k)
    return r, out.getvalue()
def back(name, text, root, when):
    p = home / name / "s"; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(text)
    hush(sm.backup_one_game, games[name], st, P, root, "Deck", False, root == local)
    m = sm.game_dir(root, name) / "meta.json"; data = json.loads(m.read_text()); data["last_backup"] = when; m.write_text(json.dumps(data))
on_nas = lambda name: (sm.game_dir(nas, name) / "Current" / "s").read_text()
report("1 version 15.8.0 or newer, sendwaiting.py is installed", sm.version_key(sm.__version__) >= sm.version_key("15.8.0") and "sendwaiting.py" in sm.PROGRAM_FILES)
slept = []; look = lambda c=config: s.look(sm, c, P, wait=slept.append)

asked, real = [], sm.reachable
def watch(path, timeout=None): asked.append(str(path)); return real(path, timeout)
sm.reachable = watch
back("Alpha", "one", nas, "2030-01-01T10:00:00"); a = look()
report("2 nothing waits: the NAS is not even asked", a == {} and not any("nas" in Path(p).name for p in asked), asked)
back("Alpha", "two, without the NAS", local, "2030-01-02T10:00:00"); back("Beta", "older", local, "2020-01-01T10:00:00"); back("Gamma", "a choice waits", local, "2030-01-02T10:00:00")
for name in ("Beta", "Gamma"):
    g = sm.game_dir(nas, name); shutil.copytree(sm.game_dir(local, name), g); (g / "Current" / "s").write_text("newer, of the PC"); sm.write_json_atomic(g / "meta.json", {"game": name, "last_device": "PC", "last_backup": "2030-01-01T10:00:00", "digest": sm.folder_digest(sm.list_files(g / "Current", [], []))})
sm.note_conflict("Deck", "Gamma", "changed on both devices"); found = look()
report("3 only the backup that is newer than the NAS counts", list(found) == ["Alpha"], found)
report("4 an older one is remembered, so it does not wake the NAS each time", s.read_notes(sm, "Deck").get("Beta", {}).get("old") is True and "Alpha" not in s.read_notes(sm, "Deck"))
report("5a not in Holiday mode", look({**config, "Settings": {**st, "HolidayMode": True}}) == {})
lock = sm.launch_lock_path("Deck", "Alpha"); lock.write_text(str(os.getpid())); a = look(); lock.write_text("999999999"); b = look(); lock.unlink()
report("5b not while a game runs; a lock left by a crash does not count", a == {} and list(b) == ["Alpha"], (a, b))
nas.rename(w / "away"); slept.clear(); a = look(); n = len(slept); left = [3]
def comes(path, timeout=None):
    if Path(path) == nas and left[0]: left[0] -= 1; return False
    if Path(path) == nas and not nas.exists(): (w / "away").rename(nas)
    return real(path, timeout)
sm.reachable = comes; b = look(); sm.reachable = real
report("6 the NAS away: a few tries, then the next look; there after a moment: found", a == {} and n == s.TRIES - 1 and list(b) == ["Alpha"], (a, n, b))
sync = sm.cmd_sync; sm.cmd_sync = lambda *x: 0; r, out = hush(s.send, sm, config, P, look()); sm.cmd_sync = sync
report("7 one that cannot be sent is said, and not tried again at every look", r == 1 and "Still only on this device: Alpha" in out and look() == {}, out)
data = s.read_notes(sm, "Deck"); data["Alpha"]["when"] -= s.AGAIN + 1; sm.write_json_atomic(s.notes_file(sm, "Deck"), data)
r, out = hush(s.run, sm, config, P, type("A", (), {"auto": True})())
report("8 hours later it is tried again and sent; the others are left alone", r == 0 and on_nas("Alpha") == "two, without the NAS" and on_nas("Beta") == "newer, of the PC" and on_nas("Gamma") == "newer, of the PC" and look() == {}, (r, out[-200:]))

# ---- the real program, as the timer starts it
shutil.rmtree(d / "Logs", ignore_errors=True); env = dict(os.environ)
go = lambda *x: subprocess.run([sys.executable, "-B", str(d / "savemanager.py"), "--os", P, *x], capture_output=True, text=True, stdin=subprocess.DEVNULL, env=env, timeout=120, cwd=str(d))
had = set((d / "Logs").rglob("*.log")); one = go("sendwaiting", "--auto"); logs = set((d / "Logs").rglob("*.log")) - had
report("9a --auto with nothing to do: ends at once, no word, no log", one.returncode == 0 and not one.stdout and not one.stderr and not logs, (one, logs))
back("Alpha", "three", local, "2030-01-03T10:00:00"); one = go("sendwaiting", "--auto"); text = "".join(p.read_text(encoding="utf-8", errors="replace") for p in (d / "Logs").rglob("Program-*.log"))
report("9b --auto with a waiting backup: sent, and in the log", one.returncode == 0 and on_nas("Alpha") == "three" and "SENDER   1 waiting backup(s) sent" in text, (one.returncode, one.stdout[-200:], one.stderr[-200:]))
(d / "Games.json").write_text("{ half"); one = go("sendwaiting", "--auto"); (d / "Games.json").write_text(json.dumps(base))
report("9c Games.json is just being written: quietly the next time", one.returncode == 0 and not (d / "Logs" / "crash.log").exists(), one)

# ---- the timer (made up)
calls, codes = [], {}
s.systemctl = lambda *x: (calls.append(x), (codes.get(x[0], 0), "active" if x[0] == "is-active" else "no bus"))[1]
units = w / "home" / "systemd"; s.unit_folder = lambda: units; s.shutil = type("S", (), {"which": staticmethod(lambda n: "/usr/bin/" + n)})
act = lambda platform=P, **k: hush(s.run, sm, config, platform, type("A", (), k)())
r, out = act(install=True); service, timer = ((units / f"{s.UNIT}.{x}").read_text(encoding="utf-8") for x in ("service", "timer"))
report("10a install: both files, then switched on", r == 0 and calls == [("daemon-reload",), ("enable", "--now", f"{s.UNIT}.timer")] and "sendwaiting --auto" in service and "WantedBy=timers.target" in timer, (r, calls, out))
report("10b a clock time, so that a look missed in sleep comes after waking up", "OnCalendar=*:0/15" in timer and "Persistent=true" in timer and b"\r" not in (units / f"{s.UNIT}.timer").read_bytes())
report("10c a folder with spaces and signs is one word for systemd", s.quoted('/home/deck/My "Save" 100% $x\\y') == '"/home/deck/My \\"Save\\" 100%% $$x\\\\y"', s.quoted('a b'))
report("10d --status says it is on", "on, a look every 15 minutes" in act(status=True)[1])
codes["is-active"] = 3; report("10e and when it stopped", s.timer_state()[0] is False and "not running" in s.timer_state()[1]); codes.clear()
sm.ask = lambda q: (qs.append(q), "")[1]; qs = []; calls.clear(); act(ask=True); report("10f the menu line asks; Enter changes nothing", len(qs) == 1 and "Switch the timer off" in qs[0] and not [c for c in calls if c[0] != "is-active"], (qs, calls))
r, out = act(remove=True); report("10g remove: switched off, both files gone", r == 0 and list(units.iterdir()) == [] and calls[-2][0] == "disable" and s.timer_state() == (False, "off"), calls)
codes["enable"] = 1; r, out = act(install=True); report("10h systemd refuses: said, with the way back", r == 1 and "no bus" in out and "--remove" in out, out)
r, out = act("Windows", install=True); report("10i on the PC: it is the watcher's job", r == 1 and "pcwatch" in out, out)
labels = lambda p: [x[0] for x in sm.tools_items(config, p)]
report("11 More tools: after the older lines on the Deck, not on the PC", (lambda at: at("Furthest save of one") < at("Send waiting") < at("Find moved"))(lambda word: next((n for n, x in enumerate(labels(P)) if x.startswith(word)), -1)) and not any(x.startswith("Send waiting") for x in labels("Windows")))
print("\n".join(res))
