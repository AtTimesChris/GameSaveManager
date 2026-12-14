"""15.2.1 checks: the merge of the overnight watcher and 15.1.x. A watcher started by a shortcut made by 15.1.x (no --auto, no PcWatch
setting) still starts with Windows; a PcWatch switched off is respected; a manual start in a window is not --auto."""
import argparse, json, os, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work)
res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {detail}"[:400])
w = Path(work); d = w / "PC"; shutil.copytree(progdir, d)
(d / "Games.json").write_text(json.dumps({"Settings": {"DeviceNames": {"Windows": "PC"}, "SharedConfig": False}, "Games": []}))
sm = load(d, "t1521"); quiet(sm); sys.path.insert(0, str(d)); sys.modules.pop("pcwatch", None)
import pcwatch
assert pcwatch.__file__.startswith(str(d))
report("1 version 15.2.1 or newer", sm.version_key(sm.__version__) >= sm.version_key("15.2.1"))
link = w / "Startup" / "watcher.lnk"; link.parent.mkdir()
pcwatch.startup_link = lambda: link                         # never the real Startup folder
started = []
pcwatch.only_one = lambda folder: started.append("watcher") or None     # stop right after the start checks: 'runs already'
args = argparse.Namespace(status=False, install=False, remove=False, auto=False)
real_exe = sys.executable

def start(settings, windowless, has_link):
    started.clear()
    link.unlink(missing_ok=True)
    if has_link: link.write_text("x")
    sys.executable = str(Path(real_exe).with_name("pythonw.exe" if windowless else "python.exe"))
    try:
        pcwatch.time.sleep = lambda s: None
        pcwatch.run(sm, {"Settings": settings, "Games": []}, "Windows", args)
    finally:
        sys.executable = real_exe
    return bool(started)

report("2 a 15.1.x shortcut (pythonw, no --auto, no PcWatch setting): it starts", start({}, True, True))
report("3 PcWatch switched off: Windows' start does not start it", not start({"PcWatch": False}, True, True))
report("4 no shortcut and no setting: Windows' start does not start it", not start({}, True, False))
report("5 started by hand in a window: it runs whatever the setting", start({"PcWatch": False}, False, False))
# 15.2.2: the check every minute agrees with the start
w2 = pcwatch.Watcher(sm, "Windows", running=lambda: (set(), set()), clock=lambda: 1_700_000_000.0, command=lambda *a: 0, notice=lambda a, b: None, auto=True)
w2.next_fetch = 10**12
link.write_text("x"); w2.settings = {}
report("6 15.1.x shortcut, setting never written: the minute check keeps it running", w2.every_minute(1_700_000_000.0) is True)
w2.settings = {"PcWatch": False}
report("7 setting switched off: the minute check ends it", w2.every_minute(1_700_000_100.0) is False)
link.unlink(); w2.settings = {}
report("8 no shortcut, no setting: the minute check ends it", w2.every_minute(1_700_000_200.0) is False)
print("\n".join(res))
