"""15.2.0 checks (TODO 166): ? on the main menu explains every letter the menu shows, and no letter it does not show; the
lines fit the screen."""
import contextlib, io, json, os, re, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work)
res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {' / '.join(str(detail).split(chr(10)))[-500:]}")
fwd = lambda p: str(p).replace(chr(92), "/")
w = Path(work).resolve(); d = w / "PC"; shutil.copytree(progdir, d); (w / "nas").mkdir()
for osname in ("Windows", "SteamDeck"):
    (d / "Games.json").write_text(json.dumps({"Settings": {"BackupRoots": {osname: fwd(w / "nas")}, "DeviceNames": {osname: "PC"}, "SharedConfig": False}, "Games": []}))
    sm = load(d, "t1520h" + osname); quiet(sm)
    answers, out = ["?", "", "q"], io.StringIO()
    sm.ask = lambda prompt="": answers.pop(0) if answers else "q"
    sm.waiting_conflicts = lambda device: {"Some Game": "both"}
    with contextlib.redirect_stdout(out): sm.service_menu(sm.expand_games(sm.load_config(), osname), osname)
    text = out.getvalue(); parts = text.split("have no save path here)"); screen, helped = parts[0], parts[1]
    letters = set(re.findall(r"(?:: |   )([A-Z?]) [A-Z]", screen.split("-" * 52)[-1]))
    explained = set(re.findall(r"^  ([A-Z?])  ", helped, re.M))
    report(f"1 {osname}: every letter on the screen is explained, and only those", letters and letters == explained, (sorted(letters), sorted(explained)))
    report(f"2 {osname}: the help lines fit (at most 150 characters, wrapped by the window)", all(len(l) <= 150 for l in helped.splitlines()), max(map(len, helped.splitlines())))
answers, out, ran = ["r", "", "z", "", "?", "", "q"], io.StringIO(), []
sm.ask = lambda prompt="": answers.pop(0) if answers else "q"
sm.cmd_recent = lambda *a: ran.append("r") or 0
with contextlib.redirect_stdout(out): sm.service_menu(sm.expand_games(sm.load_config(), osname), osname)
text = out.getvalue()
report("3 Z does the last letter again, and then it is on the screen and in the help", ran == ["r", "r"] and "Z Again (R)" in text and "  Z  Again" in text, (ran, text[-600:]))
print("\n".join(res))
