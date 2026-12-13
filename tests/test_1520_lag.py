"""15.2.0 checks (TODO 185): another device two or more releases behind is named at start, one release behind is not, and
nothing is said when the NAS cannot be reached or in Holiday mode."""
import json, os, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work)
res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {' / '.join(str(detail).split(chr(10)))[-400:]}")
fwd = lambda p: str(p).replace(chr(92), "/")
w = Path(work).resolve(); d = w / "PC"; shutil.copytree(progdir, d); nas = w / "nas"
st = {"BackupRoots": {"Windows": fwd(nas)}, "DeviceNames": {"Windows": "PC"}, "SharedConfig": False}
(d / "Games.json").write_text(json.dumps({"Settings": st, "Games": []}))
sm = load(d, "t1520l"); quiet(sm)
assert str(sm.SCRIPT_DIR).lower().startswith(str(w).lower())
report("1 the NAS cannot be reached: nothing", sm.devices_lagging(st, "Windows") == [])
nas.mkdir()
def deck(version):
    folder = sm.nas_dir(nas, sm.NAS_SETTINGS) / "Deck"; folder.mkdir(parents=True, exist_ok=True)
    (folder / "version.json").write_text(json.dumps({"version": version, "when": "2031-01-01T10:00:00"}))
releases = [v for v in __import__("re").findall(r"^(\d+\.\d+\.\d+)\s*$", (d / "CHANGES.txt").read_text(encoding="utf-8"), __import__("re").M)]
newest = sorted(releases, key=sm.version_key)[-3:]
deck(newest[-2]); one = sm.devices_lagging(st, "Windows")
deck(newest[-3]); two = sm.devices_lagging(st, "Windows")
report("2 one release behind: nothing; two: named with the count", one == [] and two == [("Deck", newest[-3], 2)], (newest, one, two))
report("3 Holiday mode: nothing", sm.devices_lagging(dict(st, HolidayMode=True), "Windows") == [])
from datetime import datetime, timedelta
import logging
lines = []; catch = logging.Handler(); catch.emit = lambda r: lines.append(r.getMessage()); sm.plog.addHandler(catch)
t0 = datetime(2031, 1, 1, 10, 0, 0)
a = sm.record_session("PC", "G", t0, t0 + timedelta(seconds=5)); b = sm.record_session("PC", "G", t0, t0 + timedelta(seconds=30)); c = sm.record_session("PC", "G", t0, t0 + timedelta(seconds=600))
e = sm.load_playtime("PC")["G"]; logged = any("SHORT    G ended 5 s" in l for l in lines)
report("4 a start that ended within 15 s is noted as short and logged; under a minute is not play time; longer is", (a, b, c) == (False, False, True) and e.get("short") == 1 and e["count"] == 1 and e["seconds"] == 600 and logged, (e, logged))
print("\n".join(res))
