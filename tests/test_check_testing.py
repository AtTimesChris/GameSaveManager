"""tools/check_testing.py on made-up logs: a step proved by the log is ticked off, a launch that never finished is a
failure (not one stopped at a question), older versions do not count, questions wait until the thing was opened, the
user's own answers are kept, and a failed step is cleared by a later good run. The logs themselves are never written."""
import json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import fresh
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work)
res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {' / '.join(str(detail).split(chr(10)))[:500]}")
tool = Path(__file__).resolve().parent.parent / "tools" / "check_testing.py"
root, nas = Path(work) / "prog", Path(work) / "nas"
(root / "docs").mkdir(parents=True); (root / "Logs" / "PC").mkdir(parents=True); deck = nas / "_GameSaveManager" / "logs" / "Deck"; deck.mkdir(parents=True)
(root / "savemanager.py").write_text('__version__ = "2.0"\n')
checks = [dict(id="a", where="PC", say="Status", see="BIGDONE  STATUS: ok", after="2.0"), dict(id="old", where="PC", say="Old", see="BIGMENU  OLD", after="2.0"),
          dict(id="play", where="Deck", say="Play", see="START .*Steam", then="END ", skip="Playing on both", bad="never finished"),
          dict(id="all", where="Deck", say="Folders", see=["BIGMENU  ONE", "BIGMENU  TWO"]), dict(id="boom", where="PC", say="Boom", see="BIGMENU  BOOM"),
          dict(id="eye", where="Deck", say="Fits", ask="Does it fit?", topic="T", needs="SCREENSIZE"), dict(id="eye2", where="PC", say="Later", ask="?", topic="T", needs="NEVER"),
          dict(id="file", where="PC", say="File", file="{nas}/here*.txt")]
(root / "docs" / "testing_checks.json").write_text(json.dumps(checks))
(nas / "here1.txt").write_text("x")
pc, dk = root / "Logs" / "PC" / "Program-2026-12.log", deck / "Program-2026-12.log"
pc.write_text("01-12-2026 10:00:00  INFO    START    v1.0  PC  command: menu\n01-12-2026 10:00:01  INFO    BIGMENU  OLD\n"
              "02-12-2026 10:00:00  INFO    START    v2.0  PC  command: menu\n02-12-2026 10:00:02  INFO    BIGDONE  STATUS: ok\n"
              "02-12-2026 10:00:03  INFO    BIGMENU  BOOM\n02-12-2026 10:00:04  ERROR   BIGMENU  'BOOM' stopped with an error\nTraceback (most recent call last):\n", encoding="utf-8")
dk.write_text("02-12-2026 11:00:00  INFO    START    v2.0  Deck  command: SteamLaunch\n02-12-2026 11:30:00  INFO    START    v2.0  Deck  command: menu\n"
              "02-12-2026 11:30:01  INFO    SCREENSIZE  90 columns\n02-12-2026 11:30:02  INFO    BIGMENU  ONE\n", encoding="utf-8")
before = (pc.read_bytes(), dk.read_bytes())
def run(*args):
    done = subprocess.run([sys.executable, "-B", "-I", str(tool), "--root", str(root), "--nas", str(nas), *args], capture_output=True, text=True, encoding="utf-8")
    return done.stdout + done.stderr
results = lambda: json.loads((root / "docs" / "TEST_RESULTS.json").read_text(encoding="utf-8"))
run("--dry")
report("1 --dry writes nothing", not (root / "docs" / "TEST_RESULTS.json").exists())
out = run(); r = results()
report("2 proved by the log / a file: ticked off; an older version does not count", r.get("a", {}).get("result") == "pass" and r.get("file", {}).get("result") == "pass" and "old" not in r, out)
report("3 a launch that never finished and an action with an error are failures", r["play"]["result"] == "fail" and r["boom"]["result"] == "fail" and "never finished" in out, out)
report("4 a step in parts says how far it is", "Folders (1 of 2 parts done)" in out, out)
report("5 a question is asked once its screen was opened, not before", "eye  Does it fit?" in out and "eye2  ?" not in out and "eye2 Later" in out, out)
run("--mark", "eye", "fail", "too", "big"); out = run()
report("6 the user's answer is kept and not asked again for this version", "you said" in out and "too big" in out and "ASK THE USER" not in out, out)
(root / "savemanager.py").write_text('__version__ = "2.1"\n')
report("6b asked again after an update", "ask again" in run())
with open(dk, "a", encoding="utf-8") as f:
    f.write("03-12-2026 09:00:00  INFO    START    v2.1  Deck  command: SteamLaunch\n03-12-2026 09:20:00  INFO    END      x  code 0\n"
            "03-12-2026 09:30:00  INFO    START    v2.1  Deck  command: SteamLaunch\n03-12-2026 09:30:01  WARNING SCREEN   Playing on both at once\n03-12-2026 09:31:00  INFO    START    v2.1  Deck  command: menu\n")
out = run()
report("7 a later good run clears the failure; a launch stopped at a question does not count", results()["play"]["result"] == "pass" and "failed before, works now" in out, out)
report("8 a wrong id is refused; --show is short", "Known ids" in run("--mark", "nope", "pass") and len(run("--show", "play").splitlines()) <= 12)
report("9 the PC log was never written to", pc.read_bytes() == before[0])
real = json.loads((tool.parent.parent / "docs" / "testing_checks.json").read_text(encoding="utf-8"))
import re
bad = []
for c in real:
    for pattern in [c.get("needs"), c.get("then"), c.get("bad_see"), c.get("skip")] + (c["see"] if isinstance(c.get("see"), list) else [c.get("see")]):
        try: re.compile(pattern or "")
        except re.error as error: bad.append((c["id"], str(error)))
report("10 the real list: unique ids, valid patterns, one kind each", len({c["id"] for c in real}) == len(real) and not bad and all(sum(k in c for k in ("see", "file", "ask")) == 1 for c in real), bad)
print("\n".join(res))
