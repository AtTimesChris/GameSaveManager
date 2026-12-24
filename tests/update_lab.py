"""What the test_16_self_update files share: a made-up Deck with this version, a NAS with version 99.0 on it that the PC already runs, `upgrade --auto` as a process of its
own (with a made-up list of programs, and cut off when that is asked), and a watcher with a clock of its own."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from upgrade_lab import *
import datetime as dt, importlib, re, time
AUTO = r'''
import argparse, builtins, os, shutil, sys, zipfile
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from common import load, quiet
d, package, how, last = Path(sys.argv[2]), sys.argv[3], sys.argv[4].split("+"), int(sys.argv[5])
sm = load(d, "auto"); quiet(sm); sys.path.insert(0, str(d)); import pcwatch, selfupdate
GAME = [(77, ["/home/deck/reaper", "SteamLaunch", "AppId=1", "--", "game"])]; ME = [(os.getpid(), ["python", "savemanager.py", "upgrade", "--auto"]), (os.getppid(), ["python", "savemanager.py", "pcwatch", "--auto"])]
pcwatch.proc_commands = lambda *a: ME + (GAME if "game" in how else [(78, ["python3", "/x/savemanager.py"])] if "menu" in how else [])
def asked(p=""): print("ASKED", p); raise SystemExit(99)
builtins.input = asked
if "untried" in how: selfupdate.starts = lambda *a: ("", False)
if "quick" in how: selfupdate.TRY_SECONDS = 8
if "dies" in how: selfupdate.starts = (lambda real, n: lambda sm, folder, *a: os._exit(9) if folder == sm.SCRIPT_DIR else ("", False))(selfupdate.starts, 0)
if "gone" in how: zipfile.ZipFile.testzip = lambda self: (_ for _ in ()).throw(OSError(53, "The network path was not found"))
if "hangs" in how:
    import time; selfupdate.READY_SECONDS = 3; zipfile.ZipFile.testzip = lambda self: time.sleep(60)
if "leaves" in how:
    keep = sm.keep_package
    def leaves(source): Path(source).parent.rename(Path(source).parent.with_name("away")); return keep(source)
    sm.keep_package = leaves
if "stuck" in how: sm.roll_back = lambda *a: 1
count, replace, copy2 = [0], os.replace, shutil.copy2
def inside(p): return d.resolve() in Path(p).resolve().parents and "Logs" not in Path(p).parts and not str(p).endswith(".turn")
def cut_replace(a, b, **k):
    if inside(b):
        count[0] += 1
        if count[0] == last: os._exit(9)
        if "after" in how and Path(b).resolve() == d.resolve() / "savemanager.py": replace(a, b, **k); os._exit(9)      # everything is in place, and nothing after it was done
    return replace(a, b, **k)
def cut_copy(a, b, **k):
    if inside(b):
        count[0] += 1
        if count[0] == last: data = Path(a).read_bytes(); Path(b).write_bytes(data[:len(data) // 2]); os._exit(9)
    return copy2(a, b, **k)
os.replace, shutil.copy2 = cut_replace, cut_copy
code = sm.cmd_upgrade(argparse.Namespace(source=package, rollback=False, check=False, auto=True), sm.load_config(), "SteamDeck")
print("WRITES", count[0]); sys.stdout.flush(); sys.exit(code)
'''
(w / "auto.py").write_text(AUTO, encoding="utf-8")
fwd = lambda p: str(p).replace("\\", "/"); HOUR, DAY = 3600, 86400
os.environ["HOME"] = os.environ["USERPROFILE"] = env["HOME"] = env["USERPROFILE"] = str(w / "home"); (w / "home").mkdir()
def package(name, **change):
    """A package of version 99.x: change = {file (dots as _): function text -> text}."""
    number = name.split("-")[0]; folder = w / "make" / name; shutil.copytree(new, folder); main = folder / "savemanager.py"; main.write_text(main.read_text(encoding="utf-8").replace('__version__ = "99.0"', f'__version__ = "{number}"'), encoding="utf-8")
    for file, do in change.items(): p = folder / (file + ".py"); p.write_text(do(p.read_text(encoding="utf-8")), encoding="utf-8")
    z = w / "make" / name / f"GameSaveManager-v{number}.zip"; files = [p for p in sorted(folder.iterdir()) if p != z]
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as a:
        for p in files: a.write(p, f"{z.stem}/{p.name}")
    return z
def told(nas, name, version, ago, when="same"):
    """What another device wrote about itself on the NAS: which version it runs, and since when."""
    p = nas / "_GameSaveManager" / "settings" / name / "version.json"; p.parent.mkdir(parents=True, exist_ok=True); t = time.time() - ago
    p.write_text(json.dumps({"version": version, "platform": "Windows", "when": dt.datetime.fromtimestamp(t).isoformat(timespec="seconds") if when == "same" else when})); os.utime(p, (t, t))
def deck(name, zipped=PACKAGE, pc="99.0", ago=2 * DAY, **settings):
    d = w / name / "prog"; shutil.copytree(progdir, d); nas = w / name / "nas"; (nas / "_GameSaveManager" / "updates").mkdir(parents=True); (w / name / "local").mkdir()
    roots = lambda p: {q: fwd(p) for q in ("Windows", "SteamDeck", "Linux")}
    (d / "Games.json").write_text(json.dumps({"Settings": {"SharedConfig": False, "KeepInStep": False, "SwitchUnify": False, "DeviceNames": roots("Deck"), "BackupRoots": roots(nas), "FallbackRoots": roots(w / name / "local"),
                                                           **{"DeckSelfUpdate": True, **settings}}, "Games": [{"Name": "Tale", **{"Source" + q: fwd(w / name / "live") for q in ("", "SteamDeck", "Linux")}}]}))
    (d / "NasMount.sh").write_text(SETTINGS % ("1.2.3.4", "mine", "old"), newline="\n")
    if zipped: offer(nas, zipped)
    if pc: told(nas, "PC", pc, ago)
    return d, nas
def offer(nas, zipped): shutil.copy2(zipped, nas / "_GameSaveManager" / "updates" / zipped.name)
def offered(nas): return max((nas / "_GameSaveManager" / "updates").glob("*.zip"), key=lambda p: p.name)
def auto(d, zipped, how="free", last=0): return run(w / "auto.py", tests, d, zipped, how, last)
def begin(d):
    """The service starts the watcher: a real process. Its service is not enabled in this made-up home folder, so it ends by itself when everything is loaded: code 0."""
    return run(d / "savemanager.py", "--os", "SteamDeck", "pcwatch", "--auto")
def state(d, name):
    try: return json.loads((d / "State" / f"upgrade-{name}.json").read_text())
    except OSError: return {}
def kept(d): return sorted(p.name for p in (d / "Backups" / "Program versions").glob("*")) if (d / "Backups" / "Program versions").is_dir() else []
OWN = ("Games.json", "NasMount.sh")
def files(d): return {p.name: p.read_bytes() for p in d.iterdir() if p.is_file() and p.name not in OWN}
def watcher(d, tag, command=None, commands=None, plat="SteamDeck", auto_start=True):
    """In this process, with a clock of its own; the first look is one minute before the question is due."""
    sm = load(d, "su" + tag); quiet(sm)
    for name in ("pcwatch", "selfupdate", "sendwaiting", "otherdevices", "healthcheck"): sys.modules.pop(name, None)
    sys.path.insert(0, str(d)); import pcwatch, selfupdate; sys.path.remove(str(d)); pcwatch.service_on = lambda: True; pcwatch.startup_link = lambda: w / "none"; did, notices, now, procs = [], [], [time.time()], [(5, ["plasmashell"])]
    def order(*words): did.append(words); return command(*words) if command else 0
    x = pcwatch.Watcher(sm, plat, running=lambda: (set(), {1}), clock=lambda: now[0], command=order, notice=lambda *a: notices.append(a[1]), helper=lambda *a: False, files=lambda: [], commands=commands or (lambda: list(procs)), auto=auto_start)
    x.next_tell = x.next_fetch = x.next_listen = x.next_unseen = 1e12; x.did, x.notices, x.now, x.procs, x.asked = did, notices, now, procs, lambda: [c for c in did if c[0] == "upgrade"]; x.selfupdate = selfupdate; x.pcwatch = pcwatch
    def go(seconds, step=60):
        """False: the watcher ended."""
        for _ in range(int(seconds // step)):
            now[0] += step; x.looked_at = now[0]             # no sleep: that starts the five minutes again
            if not x.every_minute(now[0]): return False
        return True
    x.go = go; return x
def problems(d): return {k: v["text"] for k, v in json.loads((d / "State" / "Deck-pcwatch-problems.json").read_text()).items()} if (d / "State" / "Deck-pcwatch-problems.json").is_file() else {}
