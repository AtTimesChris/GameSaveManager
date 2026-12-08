"""14.6.7 checks: a second launch of the same game skips its own sync; a stale lock is ignored; shrink warning."""
import argparse, os, sys, logging
sys.path.insert(0, os.path.dirname(__file__))
from common import load, quiet, fresh, write, read
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
sm = load(progdir, "t1467"); quiet(sm); fresh(work)
res = []
def report(name, ok, detail): res.append(f"{'PASS' if ok else 'FAIL'} {name}: {detail}")
nas, pc = f"{work}/nas", f"{work}/pc"; os.makedirs(nas); write(pc, "save.dat", "x" * 10, 1000)
cfg = {"Settings": {"BackupRoots": {"Linux": nas}, "DeviceNames": {"Linux": "PC"}, "WaitAfterGameExitSeconds": 0,
                    "ShowProgressWindow": False, "SkipLaunchChecks": True}, "Games": [{"Name": "L", "SourceLinux": pc}]}
lock = sm.SCRIPT_DIR / "State" / "PC-launch-L.lock"; lock.parent.mkdir(parents=True, exist_ok=True)
lock.write_text(str(os.getpid()))           # "another launch" = this test process, alive
calls = []
real = sm.post_game_backup
sm.post_game_backup = lambda *a, **k: (calls.append(1), real(*a, **k))[1]
ran = f"{work}/ran.txt"; cmd = ["--", sys.executable, "-c", f"open({ran!r},'w').write('ran')"]
sm.cmd_launch(argparse.Namespace(game="L", command=cmd, force_nas=False), cfg, "Linux")
report("second launch runs the game without its own backup", os.path.exists(ran) and not calls and lock.exists(), f"backups={len(calls)}")
lock.write_text("999999")                    # stale: that process is gone
os.remove(ran)
sm.cmd_launch(argparse.Namespace(game="L", command=cmd, force_nas=False), cfg, "Linux")
report("stale lock ignored: normal launch with backup, lock removed after", os.path.exists(ran) and calls and not lock.exists(), f"backups={len(calls)}")
# shrink warning
records = []
h = logging.Handler(); h.emit = lambda r: records.append(r.getMessage()); sm.log.addHandler(h)
st = {"BackupRoots": {"Linux": nas}}
write(pc, "big.dat", "y" * 200000, 2000); sm.backup_one_game({"Name": "S", "SourceLinux": pc}, st, "Linux", Path(nas), "PC", False, quiet=True)
os.remove(f"{pc}/big.dat"); write(pc, "save.dat", "z" * 10, 3000)
sm.backup_one_game({"Name": "S", "SourceLinux": pc}, st, "Linux", Path(nas), "PC", False, quiet=True)
report("shrink warning logged", any("much smaller" in m for m in records), "warned")
print("\n".join(res))
