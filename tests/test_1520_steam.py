"""15.2.0 checks (TODO 152): the health check says when Steam is logged in with another account than MyIDs' SteamUserID, and
not when it is the same; the shortcuts of the account logged in last are still the ones used (14.8.15). Made-up Steam folder."""
import contextlib, io, json, os, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work)
res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {' / '.join(str(detail).split(chr(10)))[-400:]}")
w = Path(work).resolve(); d = w / "PC"; shutil.copytree(progdir, d); steam = w / "Steam"
(d / "Games.json").write_text(json.dumps({"Settings": {"SharedConfig": False}, "Games": []}))
paths = []
for account in ("111", "222"):
    f = steam / "userdata" / account / "config" / "shortcuts.vdf"; f.parent.mkdir(parents=True); f.write_bytes(b"\x00shortcuts\x00\x08\x08"); paths.append(str(f))
(steam / "config").mkdir(); base = 76561197960265728
(steam / "config" / "loginusers.vdf").write_text('"users"\n{\n "%d"\n {\n  "MostRecent" "0"\n  "Timestamp" "5"\n }\n "%d"\n {\n  "MostRecent" "1"\n  "Timestamp" "4"\n }\n}\n' % (base + 111, base + 222))
sm = load(d, "t1520st"); quiet(sm); sys.path.insert(0, str(d))
for m in ("steamsetup", "healthcheck"): sys.modules.pop(m, None)
import steamsetup, healthcheck
assert steamsetup.__file__.lower().startswith(str(w).lower())
steamsetup.shortcut_files = lambda s, p: list(paths)
def check(mine):
    (d / "MyIDs.json").write_text(json.dumps({"SteamUserID": mine})); sm._MYIDS_CACHE.clear(); out = io.StringIO()
    with contextlib.redirect_stdout(out): healthcheck.check_steam(sm, {"Settings": {}}, "Windows")
    return out.getvalue()
a, b = check("111"), check("222")
report("1 another account logged in: said, with what to do", "logged in with account 222, but your save paths use account 111" in a and "My IDs" in a, a)
report("2 the same account: ok", "the account your save paths use" in b and "but your" not in b, b)
report("3 the shortcuts of the account logged in last are still the ones used", steamsetup.current_profile_files(paths) == [paths[1]], steamsetup.current_profile_files(paths))
class Screen(io.StringIO):
    def isatty(self): return True
os.environ.pop("NO_COLOR", None); s = Screen()
with contextlib.redirect_stdout(s): healthcheck.say("fail", "x"); healthcheck.say("info", "y")
p = io.StringIO()
with contextlib.redirect_stdout(p): healthcheck.say("fail", "x")
os.environ["NO_COLOR"] = "1"; n = Screen()
with contextlib.redirect_stdout(n): healthcheck.say("fail", "x")
report("4 colour on a screen only: red FAIL, plain info; plain into a file or with NO_COLOR", "\033[31m[FAIL]\033[0m" in s.getvalue() and "\033" not in s.getvalue().split("\n")[1]
       and "\033" not in p.getvalue() and "\033" not in n.getvalue(), repr(s.getvalue()))
print("\n".join(res))
