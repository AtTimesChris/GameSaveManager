"""15.1.3 checks: the watcher's 'only one' lock is given back at once, and a refused try does not keep it alive, so the watcher
started after an Upgrade can take over."""
import json, os, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work)
res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {detail}"[:400])
w = Path(work); d = w / "PC"; shutil.copytree(progdir, d)
(d / "Games.json").write_text(json.dumps({"Settings": {"DeviceNames": {"Windows": "PC"}, "SharedConfig": False}, "Games": []}))
sm = load(d, "t1513"); quiet(sm); sys.path.insert(0, str(d)); sys.modules.pop("pcwatch", None)
import pcwatch
assert pcwatch.__file__.startswith(str(d))
report("1 version 15.1.3 or newer", sm.version_key(sm.__version__) >= sm.version_key("15.1.3"))
if sys.platform.startswith("win"):
    old = pcwatch.only_one(d)
    refused = [pcwatch.only_one(d) for _ in range(3)]       # the new watcher trying while the old one runs
    pcwatch.let_go(old)
    new = pcwatch.only_one(d)
    report("2 while one runs, others are refused", bool(old) and refused == [None, None, None], refused)
    report("3 after the old one lets go (and refused tries before it), the new one takes over", bool(new), new)
    pcwatch.let_go(new)
    report("4 a lock for another program folder is separate", bool(pcwatch.only_one(w)))
print("\n".join(res))
