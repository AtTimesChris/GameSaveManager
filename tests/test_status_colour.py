"""15.9.18 checks (TODO 294): colour in Status. What and why (a made-up game, a NAS that is away): Status is a long list and the lines that matter looked like the others.
1     On a screen: what is wrong is yellow or red as in the health check, what is right has no colour.
2     Without the colours the text is, letter for letter, what it was: in a file or a pipe, in gaming mode, with NO_COLOR.
3     status --json has no colour codes, also on a screen."""
import argparse, contextlib, io, json, os, re, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work); w = Path(work).resolve(); (w / "local").mkdir(); d = w / "PC"; shutil.copytree(progdir, d); res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {' / '.join(str(detail).split(chr(10)))[:600]}".replace(chr(27), "<ESC>"))
os.environ["GSM_GAME_LISTS"] = os.environ["GSM_SWITCH_GAMES"] = os.pathsep; os.environ.pop("NO_COLOR", None)
fwd = lambda p: str(p).replace("\\", "/")
(d / "Games.json").write_text(json.dumps({"Settings": {"SharedConfig": False, "DeviceName": "PC", "BackupRoots": {"Windows": fwd(w / "nas")}, "FallbackRoots": {"Windows": fwd(w / "local")}}, "Games": [{"Name": "A", "Source": fwd(w / "a"), "VersionCont": 5}]}))
sm = load(d, "tcol"); quiet(sm); room = shutil.disk_usage(w); sm.shutil.disk_usage = lambda *a: room      # other tests write at the same time: the free space changed between two looks
sys.path.insert(0, str(d))
class Screen(io.StringIO):
    def __init__(self, tty): super().__init__(); self.tty = tty
    def isatty(self): return self.tty
def status(tty=True, **words):
    out = Screen(tty)
    with contextlib.redirect_stdout(out): sm.cmd_status(argparse.Namespace(**dict(dict(json=False, problems=True), **words)), sm.load_config(), "Windows")
    return out.getvalue()
seen, plain, bare = status(), status(False), lambda t: re.sub(r"\033\[\d+m", "", t); line = lambda t, word: next((l for l in t.splitlines() if word in l), "")
report("1 what is wrong has a colour, what is right has none", "\033[31mNOT reachable" in line(seen, "NAS folder") and "\033[33m" in line(seen, "mistyped") and "\033" not in line(seen, "Local fallback") + line(seen, "Game Save Manager") and "\033[33m" in line(seen, "Problems:"), seen)
os.environ["NO_COLOR"] = "1"; off = status(); os.environ.pop("NO_COLOR")
report("2 without colours the same text", "\033" not in plain + off and bare(seen) == plain == off and "NOT reachable" in plain, plain)
report("3 no colour codes in --json", "\033" not in status(json=True) and json.loads(status(json=True))["nas"]["reachable"] is False)
print("\n".join(res))
