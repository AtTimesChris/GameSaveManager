"""15.2.0 checks (TODO 172): --safe uses no NAS, no RomM and no shared settings for that one run, backs up to the local folder,
and changes nothing in Games.json; without it everything is as before."""
import json, os, shutil, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work)
res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {' / '.join(str(detail).split(chr(10)))[-500:]}")
fwd = lambda p: str(p).replace(chr(92), "/")
w = Path(work).resolve(); d = w / "PC"; shutil.copytree(progdir, d); nas, local, src = w / "nas", w / "local", w / "save"
for f in (nas, local, src): f.mkdir()
(src / "s").write_text("x")
osname = "Windows" if sys.platform.startswith("win") else "Linux"
conf = json.dumps({"Settings": {"BackupRoots": {osname: fwd(nas)}, "FallbackRoots": {osname: fwd(local)}, "DeviceNames": {osname: "PC"}, "SharedConfig": True, "RommAutoSync": True},
                   "Games": [{"Name": "One", "Source": fwd(src), "SourceLinux": fwd(src)}]}, indent=4)
(d / "Games.json").write_text(conf)
for p in (nas, local, src, d): assert str(p).lower().startswith(str(w).lower())
def run(*words):
    r = subprocess.run([sys.executable, "-B", "-I", str(d / "savemanager.py"), "--os", osname, *words], capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL, cwd=str(d))
    return r.returncode, r.stdout + r.stderr
c, t = run("--safe", "backup", "One")
report("1 --safe: the backup goes to the local folder, nothing to the NAS, no shared folder", c == 0 and "SAFE START" in t and list(nas.rglob("*")) == [] and (local / "One" / "Current" / "s").is_file(), (c, t[-400:], list(nas.rglob("*"))[:5]))
report("2 Games.json is unchanged", (d / "Games.json").read_text() == conf)
c, t = run("backup", "One")
report("3 without --safe the NAS is used as before", c == 0 and "SAFE" not in t and (nas / "One" / "Current" / "s").is_file(), t[-300:])
c, t = run("--timing", "--safe", "version")
report("4 --timing names each start step and the total, and logs it", c == 0 and "How long the start took" in t and "Games.json and the save folders" in t and "together" in t
       and "TIMING" in "".join(p.read_text(encoding="utf-8", errors="replace") for p in (d / "Logs").rglob("Program-*.log")), t[-500:])
c, t = run("version"); report("5 without --timing nothing extra", c == 0 and "How long" not in t, t[-200:])
print("\n".join(res))
