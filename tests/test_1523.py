"""15.2.3 checks: a printed log line (the 'log' command) is not copied into the program log again; a real problem line still is."""
import io, json, logging, os, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work)
res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {detail}"[:400])
w = Path(work); d = w / "PC"; shutil.copytree(progdir, d)
(d / "Games.json").write_text(json.dumps({"Settings": {"DeviceNames": {"Windows": "PC"}, "SharedConfig": False}, "Games": []}))
sm = load(d, "t1523"); quiet(sm)
got = []
class Keep(logging.Handler):
    def emit(self, record): got.append(record.getMessage())
sm.plog.addHandler(Keep()); sm.plog.setLevel(logging.INFO)
report("1 version 15.2.3 or newer", sm.version_key(sm.__version__) >= sm.version_key("15.2.3"))
tee = sm._ProgramLogTee(io.StringIO())
tee.write("  14-12-2026 14:42:02  WARNING SHORT    Fake Game ended 7 s after it started: did it crash or not start?\n")
tee.write("14-12-2026 14:42:24  WARNING SCREEN   copy failed\n")
report("2 printed log lines are not logged again", not any(m.startswith("SCREEN") for m in got), got)
tee.write("Backup FAILED: Alpha (the NAS is missing)\n")
report("3 a real problem line on screen is still logged", any(m.startswith("SCREEN") and "FAILED" in m for m in got), got)
print("\n".join(res))
