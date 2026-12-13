"""15.2.0 checks (TODO 146): 'doctor' is health; it names a missing or damaged program file and what to do, says when RomM does
not answer (a made-up address on this computer that nobody listens to), and when the PC watcher is switched on but not running."""
import json, os, shutil, socket, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import fresh
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work)
res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {' / '.join(str(detail).split(chr(10)))[-500:]}")
fwd = lambda p: str(p).replace(chr(92), "/")
w = Path(work).resolve(); d = w / "PC"; shutil.copytree(progdir, d); (w / "local").mkdir()
free = socket.socket(); free.bind(("127.0.0.1", 0)); port = free.getsockname()[1]; free.close()       # nobody listens there
(d / "Games.json").write_text(json.dumps({"Settings": {"FallbackRoots": {"Windows": fwd(w / "local"), "Linux": fwd(w / "local")}, "DeviceNames": {"Windows": "PC", "Linux": "PC"},
                                                       "SharedConfig": False, "PcWatch": True}, "Games": []}))
(d / "RomM.json").write_text(json.dumps({"address": f"http://127.0.0.1:{port}", "token": "made-up"}))
(d / "Categories.json").write_text("{}"); (d / "SwitchTitles.json").write_text("{}")
osname = "Windows" if sys.platform.startswith("win") else "Linux"
def run(*words):
    r = subprocess.run([sys.executable, "-B", "-I", str(d / "savemanager.py"), "--os", osname, *words], capture_output=True, text=True, timeout=180, stdin=subprocess.DEVNULL, cwd=str(d))
    return r.returncode, r.stdout + r.stderr
c, t = run("doctor")
report("1 doctor runs the health check, with the program files, RomM and the watcher", "HEALTH CHECK" in t and "Program files: all there" in t and "RomM does not answer" in t
       and ("PC watcher: not running" in t or osname != "Windows"), t)
(d / "instep.py").write_text("def broken(:\n"); (d / "romm.py").rename(d / "romm.off")
c, t = run("doctor")
report("2 a damaged and a missing program file: a problem, and what to do", c == 1 and "instep.py damaged" in t and "romm.py missing" in t and "Upgrade" in t, (c, t))
print("\n".join(res))
