"""14.7.1 checks: missing local shared file is fetched again, NAS copy changed mid-merge is left alone, what's new not logged as problems."""
import io, json, os, shutil, sys, contextlib, logging, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work)
res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {detail}")
nas = Path(work) / "nas"; nas.mkdir()
d = Path(work) / "PC"; shutil.copytree(progdir, d)
(d / "Games.json").write_text(json.dumps({"Settings": {"BackupRoots": {"Windows": str(nas)}}, "Games": [{"Name": "Alpha", "Source": "C:/a"}]}))
(d / "EmulatorTitles.json").write_text(json.dumps({"x": "y"}))
sm = load(d, "t1471"); quiet(sm)
assert str(sm.SCRIPT_DIR).startswith(str(Path(work))), "not inside the work folder"
def share():
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        out = sm.share_settings(sm.load_config()["Settings"], "Windows")
    return out, buf.getvalue()
share()
sh = nas / "_GameSaveManager shared"
def hist(n): return len(list((sh / "history").glob(n + "*"))) if (sh / "history").exists() else 0
# 1 local file deleted after the first share
(d / "EmulatorTitles.json").unlink()
out, text = share()
report("1 deleted local file is fetched again", out == ["EmulatorTitles.json"] and json.loads((d / "EmulatorTitles.json").read_text()) == {"x": "y"}, text)
report("1b no error text, NAS copy untouched, no history copy", "not shared" not in text and json.loads((sh / "EmulatorTitles.json").read_text()) == {"x": "y"} and hist("EmulatorTitles") == 0)
out, text = share()
report("1c next run: nothing to do", out == [] and text == "" and hist("EmulatorTitles") == 0)
# 2 the other device saves the NAS copy while this one is merging
g = json.loads((d / "Games.json").read_text()); g["Games"].append({"Name": "Beta", "Source": "C:/b"}); (d / "Games.json").write_text(json.dumps(g))
other = {"Settings": {"BackupRoots": {"Windows": str(nas)}}, "Games": [{"Name": "Alpha", "Source": "C:/a"}, {"Name": "Gamma", "Source": "C:/g"}]}
real = sm.merge3
fired = []
def racing(*a, **k):
    if a[3] == [] and not fired:                       # first top-level call (Games.json): the "other device" writes now
        fired.append(1)
        (sh / "Games.json").write_text(json.dumps(other))
    return real(*a, **k)
sm.merge3 = racing
out, text = share()
sm.merge3 = real
report("2 NAS copy changed mid-merge: not saved over", json.loads((sh / "Games.json").read_text()) == other and out == [])
out, text = share()
names = sorted(x["Name"] for x in json.loads((sh / "Games.json").read_text())["Games"])
mine = sorted(x["Name"] for x in json.loads((d / "Games.json").read_text())["Games"])
report("2b next run merges both (Beta and Gamma kept on both sides)", names == ["Alpha", "Beta", "Gamma"] == mine, f"{names} {mine}")
# 3 what's new is not logged as problem lines; a real problem line still is
class Catch(logging.Handler):
    def __init__(self): super().__init__(); self.lines = []
    def emit(self, r): self.lines.append(r.getMessage())
catch = Catch(); sm.plog.addHandler(catch)
(d / "State").mkdir(exist_ok=True); (d / "State" / "last-seen-version.txt").write_text("14.7.0")
tee = sm._ProgramLogTee(io.StringIO())
with contextlib.redirect_stdout(tee):
    sm.show_whats_new()
    print("Backup failed: NAS not reachable")
screen = [l for l in catch.lines if l.startswith("SCREEN")]
report("3 what's new shown, not logged as problems", "What's new in " + sm.__version__ in tee._stream.getvalue() and not any("FIXED" in l or "pushed" in l for l in screen), str(screen))
report("3b a real problem line is still logged", any("Backup failed" in l for l in screen))
report("3c shown once", (d / "State" / "last-seen-version.txt").read_text() == sm.__version__)
# 4 two games with the same name: no per-name merge, nothing dropped, reported
c = []
a = [{"Name": "X", "Source": "1"}, {"Name": "x", "Source": "2"}, {"Name": "Y", "Source": "3"}]
b = [{"Name": "X", "Source": "1"}, {"Name": "Z", "Source": "4"}]
m = sm.merge3([{"Name": "X", "Source": "0"}], a, b, ["Games"], c)
report("4 duplicate names: this device's list kept whole and reported", m == a and len(c) == 1, str(c))
c = []
m = sm.merge3([{"Name": "X", "Source": "1"}], [{"Name": "X", "Source": "1"}, {"Name": "Y", "Source": "3"}], [{"Name": "X", "Source": "1"}], ["Games"], c)
report("4b only this side changed: kept", [x["Name"] for x in m] == ["X", "Y"] and c == [])
c = []
m = sm.merge3([{"Name": "X", "Source": "1"}], [{"Name": "X", "Source": "9"}, {"Name": "Y", "Source": "3"}], b, ["Games"], c)
report("4c both changed: union by name", sorted(x["Name"] for x in m) == ["X", "Y", "Z"] and m[0]["Source"] == "9" and c == [], str(m))
print("\n".join(res))
