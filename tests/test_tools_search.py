"""15.9.21 checks (TODO 296): typing a word in More tools. What and why (made-up settings, no NAS): the list has about forty lines.
1     A word shows only the lines that hold it, under their headings and with the numbers they always have.
2     Several words, any order and capitals: all of them must be in the line. 3 A number starts that tool, also from the short list, and only once.
4     Enter or Q in the short list goes back to the whole list; there it closes the menu. A search never starts anything.
5     Nothing found: it says so and shows the whole list.
6     Gaming mode asks as before (its lines are chosen, not typed)."""
import contextlib, io, json, os, re, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work); w = Path(work).resolve(); (w / "local").mkdir(); d = w / "PC"; shutil.copytree(progdir, d); res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {' / '.join(str(detail).split(chr(10)))[:500]}")
(d / "Games.json").write_text(json.dumps({"Settings": {"SharedConfig": False, "DeviceName": "PC", "FallbackRoots": {"Windows": str(w / "local").replace("\\", "/")}}, "Games": []}))
sm = load(d, "ttools"); quiet(sm); conf = sm.load_config(); real = sm.tools_items(conf, "Windows"); ran = []
sm.tools_items = lambda c, p: [(label, lambda n=n: ran.append(n)) for n, (label, _) in enumerate(real, start=1)]
def menu(*typed):
    """[the text shown before each question], and the questions themselves"""
    ran.clear(); answers, screens, asked, out = iter(typed), [], [], io.StringIO()
    def ask(q=""):
        if "Press Enter" in q: return ""
        screens.append(out.getvalue()); out.seek(0); out.truncate(); asked.append(q); return next(answers)
    sm.ask = ask
    with contextlib.redirect_stdout(out): code = sm.tools_menu(conf, "Windows")
    return screens, asked, code
lines = lambda text: [int(m.group(1)) for m in re.finditer(r"^ {0,2}(\d+)  \S", text, re.M)]
number = lambda word: [n for n, (label, _) in enumerate(real, start=1) if word in label.lower()]
s, _, _ = menu("romm", "", "")
report("1 only the lines with that word, their own numbers and heading", sorted(lines(s[1])) == number("romm") and len(number("romm")) > 2 and "\n RomM" in s[1] and "Every day" not in s[1], s[1])
s, _, _ = menu("SYNC romm", "q", "q")
report("2 every word, in any order", sorted(lines(s[1])) == [n for n in number("romm") if n in number("sync")] != [], lines(s[1]))
wanted = number("moved games")[0]; menu("moved", str(wanted), "", ""); one = list(ran); menu("2", "")
report("3 a number starts that tool, once", one == [wanted] and ran == [2], (one, ran))
s, asked, code = menu("moved", "", "")
report("4 Enter goes back to the whole list, then closes; nothing was started", sorted(lines(s[2])) == list(range(1, len(real) + 1)) and code == 0 and len(asked) == 3 and not ran, (len(asked), ran))
s, _, _ = menu("xyzzy", "")
report("5 nothing found: said, and the whole list", "No tool has 'xyzzy'" in s[1] and len(lines(s[1])) == len(real), s[1][:200])
sm.BIG_STATE["ask"] = True; _, asked, _ = menu(""); sm.BIG_STATE.pop("ask", None); _, desk, _ = menu("")
report("6 gaming mode is asked as before", asked == ["\nSelect: "] and "word" in desk[0], (asked, desk))
print("\n".join(res))
