"""14.6.5 checks: pinned versions never deleted, safety snapshots survive thinning, pin menu, clock check."""
import os, sys, time
sys.path.insert(0, os.path.dirname(__file__))
from common import load, quiet, fresh, write
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
sm = load(progdir, "t1465"); quiet(sm); fresh(work)
res = []
def report(name, ok, detail): res.append(f"{'PASS' if ok else 'FAIL'} {name}: {detail}")
v = Path(work) / "nas" / "G" / "Versions"
def make(name, days_ago):
    f = v / name; f.mkdir(parents=True); (f / "save.dat").write_text(name)
    return f
old = time.mktime(time.strptime(time.strftime("%Y-%m-%d", time.localtime(time.time() - 60 * 86400)) + " 12", "%Y-%m-%d %H"))      # midday: in the evening the three hours below crossed midnight
stamp = lambda d, h, tag: time.strftime("%Y-%m-%d__%H-%M-%S", time.localtime(old - d * 86400 + h * 3600)) + "__" + tag
a = make(stamp(0, 1, "PC"), 0); b = make(stamp(0, 2, "PC__PreRestore"), 0); c = make(stamp(0, 3, "PC"), 0)
p = make(stamp(5, 1, "PC"), 0); (p / sm.PIN_FILE).write_text("final boss\n")
for i in range(5): make(time.strftime("%Y-%m-%d__%H-%M-%S", time.localtime(time.time() - i * 60)) + "__PC", 0)
sm.trim_versions(v, 20, 30)
left = sorted(f.name for f in v.iterdir())
report("thinning keeps the Pre-restore snapshot, drops the duplicate day", b.exists() and not (a.exists() and c.exists()), f"a={a.exists()} b={b.exists()} c={c.exists()}")
report("pinned version survives although over the limit", p.exists(), f"{len(left)} folders left")
sm.trim_versions(v, 1, 0)
report("pinned version survives keep=1 too", p.exists() and sum(1 for f in v.iterdir() if not sm.is_pinned(f)) == 1, sorted(f.name[-14:] for f in v.iterdir()))
# pin menu
answers = iter(["1", "before boss"])
sm.ask = lambda prompt: next(answers)
st = {"BackupRoots": {"Linux": str(Path(work) / "nas")}}
sm.pin_version_menu({"Name": "G"}, {"Settings": st}, "Linux")
newest = sorted(v.iterdir(), key=sm.version_time, reverse=True)[0]
report("pin menu pins the chosen version with its label", sm.is_pinned(newest) and (newest / sm.PIN_FILE).read_text().strip() == "before boss", newest.name)
skew = sm.clock_skew(Path(work))
report("clock check measures about 0 s on the same machine", skew is not None and abs(skew) < 5, f"{skew}")
print("\n".join(res))
