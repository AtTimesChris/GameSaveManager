"""14.6.9 checks: status shows waiting uploads, a game played elsewhere and an unfinished upload; changes nothing."""
import io, json, os, sys, time, argparse, contextlib
sys.path.insert(0, os.path.dirname(__file__))
from common import load, quiet, fresh
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
sm = load(progdir, "t1469"); quiet(sm); fresh(work)
nas, loc = Path(work) / "nas", Path(work) / "loc"
for g in ("A", "B", "C"): (nas / g).mkdir(parents=True)
(loc / "A").mkdir(parents=True)
(loc / "A" / "meta.json").write_text(json.dumps({"last_backup": "2026-12-06T12:00:00"}))
(nas / "A" / "meta.json").write_text(json.dumps({"last_backup": "2026-12-01T12:00:00"}))
(nas / "B" / sm.PLAYING_MARKER).write_text(json.dumps({"device": "Deck", "started": "14:00"}))
(nas / "C" / sm.PUSH_MARKER).write_text("{}")
sm.get_roots = lambda s, p: (nas, loc)
sm.newer_on_nas = lambda c, p: None
before = sorted(str(p) for p in Path(work).rglob("*"))
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    rc = sm.cmd_status(argparse.Namespace(), {"Settings": {"DeviceNames": {sm.detect_platform() if hasattr(sm, "detect_platform") else "Windows": "PC"}}}, "Windows")
out = buf.getvalue(); after = sorted(str(p) for p in Path(work).rglob("*"))
res = []
def report(name, ok): res.append(f"{'PASS' if ok else 'FAIL'} {name}")
report("waiting upload listed", "waiting to upload (1)" in out and "- A" in out)
report("played elsewhere listed", "B (on Deck" in out)
report("unfinished upload listed", "Unfinished uploads" in out and "- C" in out)
report("changes nothing", before == after and rc == 0)
print(out); print("\n".join(res))
# what's new
import shutil as _sh
d = Path(work) / "prog"; d.mkdir()
_sh.copy(Path(progdir) / "savemanager.py", d)
(d / "CHANGES.txt").write_text("14.6.9: status command\n")
sm2 = load(d, "t1469b")
b1, b2, b3 = io.StringIO(), io.StringIO(), io.StringIO()
with contextlib.redirect_stdout(b1): sm2.show_whats_new()          # first ever start: nothing shown, version saved
(d / "State" / "last-seen-version.txt").write_text("14.6.8")
with contextlib.redirect_stdout(b2): sm2.show_whats_new()          # after an upgrade: shown
with contextlib.redirect_stdout(b3): sm2.show_whats_new()          # next start: not again
ok = b1.getvalue() == "" and "status command" in b2.getvalue() and b3.getvalue() == ""
print(f"{'PASS' if ok else 'FAIL'} what's new shown once after an upgrade only")
