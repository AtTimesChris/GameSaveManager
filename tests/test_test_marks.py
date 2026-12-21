"""tools/test_marks.py and check_testing.py --mark / --auto: the user's marks written into the documents. Only tagged checkbox
lines change; the words and every note under a line stay."""
import json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import fresh
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work)
res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {'' if ok else ascii(detail)[:500]}")
tools = Path(__file__).resolve().parent.parent / "tools"
sys.path.insert(0, str(tools))
import test_marks as t

doc = ("# T\r\n- [ ] Open it %%t 1%%\r\n- [ ] Two ids %%t 1 2%%\r\n    - my own note\r\n- [x] - ❌ was broken %%t 3%%\r\n"
       "- [ ] auto only %%t 4%%\r\n- [ ] nothing yet %%t 5%%\r\n- [ ] no tag\r\n")
yours = {"1": {"result": "pass", "note": "fits"}, "2": {"result": "fail", "note": "crashed on save"}, "3": {"result": "pass", "note": ""}}
claude = {"4": {"result": "partly", "note": "no test for the empty list"}}
out = t.mark_text(doc, yours, claude).split("\r\n")
report("1 pass, fail with its note under the line, my own note kept", out[1:5] == ["- [x] Open it %%t 1%%", "- [x] - ❌ Two ids %%t 1 2%%", "    - my own note", "    - crashed on save"], out[1:5])
report("2 a later pass clears the cross; Claude's own test gets the robot", out[5:8] == ["- [x] was broken %%t 3%%", "- [~] 🤖 ~ auto only %%t 4%%", "    - 🤖 no test for the empty list"], out[5:8])
report("3 untagged and unknown lines untouched, second run changes nothing", out[8:10] == ["- [ ] nothing yet %%t 5%%", "- [ ] no tag"] and t.mark_text("\r\n".join(out), yours, claude) == "\r\n".join(out), out[8:10])

root = Path(work) / "prog"
(root / "docs").mkdir(parents=True); (root / "Logs" / "PC").mkdir(parents=True)
(root / "savemanager.py").write_text('__version__ = "2.0"\n')
(root / "docs" / "testing_checks.json").write_text(json.dumps([dict(id="q", where="PC", say="Fits", ask="Does it fit?", topic="T"),
                                                               dict(id="r", where="PC", say="Other", ask="?", topic="T")]))
(root / "docs" / "TESTING.md").write_bytes("- [ ] Fits %%t q%%\r\n- [ ] Other %%t r%%\r\n".encode("utf-8"))
run = lambda *a: subprocess.run([sys.executable, "-B", "-I", str(tools / "check_testing.py"), "--root", str(root), "--nas", str(Path(work) / "nas"), *a],
                                capture_output=True, text=True, encoding="utf-8")
first = run("--auto", "q", "ok", "tests pass")
second = run("--mark", "r", "partly", "only the first screen")
text = (root / "docs" / "TESTING.md").read_bytes().decode("utf-8")
auto = json.loads((root / "docs" / "AUTO_RESULTS.json").read_text(encoding="utf-8"))
report("4 --auto and --mark partly write the marks into the document", text == "- [~] 🤖 ✅ Fits %%t q%%\r\n    - 🤖 tests pass\r\n- [~] ~ Other %%t r%%\r\n    - only the first screen\r\n"
       and auto["q"]["version"] == "2.0", (first.stdout + first.stderr + second.stderr + text)[-400:])
bad = run("--auto", "q", "great")
report("5 an unknown --auto result is refused", bad.returncode == 1 and "Use: --auto" in bad.stdout, bad.stdout[-200:])
safe = t.mark_text("- [ ] Fits %%t q%%\r\n", {}, {"q": {"result": "ok", "note": "Log said <device> and `<keep>`"}})
report("6 a <placeholder> in a note is wrapped in backticks (Obsidian hides a bare one); code and a second run stay as they are",
       "Log said `<device>` and `<keep>`" in safe and t.mark_text(safe, {}, {"q": {"result": "ok", "note": "Log said <device> and `<keep>`"}}) == safe, safe)
print("\n".join(res))
