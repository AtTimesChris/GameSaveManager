"""15.2.0 checks (TODO 163): typing part of a name in a desktop game list jumps to its page; letters that are keys keep their
meaning; a name nobody has says so; numbers still choose."""
import contextlib, io, json, os, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work)
res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {' / '.join(str(detail).split(chr(10)))[-400:]}")
w = Path(work).resolve(); d = w / "PC"; shutil.copytree(progdir, d)
(d / "Games.json").write_text(json.dumps({"Settings": {"SharedConfig": False}, "Games": []}))
sm = load(d, "t1520j"); quiet(sm)
games = [{"Name": f"Game {n:02d}"} for n in range(30)] + [{"Name": "Zelda Echoes"}, {"Name": "Switch - 0400486024DEC000", "SwitchTitleID": "0400486024DEC000"}]
state = {"flags": {}, "played": {}, "categories": {}}
def pick(*typed):
    answers = list(typed); out = io.StringIO()
    sm.ask = lambda prompt="": answers.pop(0) if answers else "0"
    sm.marks = lambda s, g: ""
    getattr(sm, "LAST_PICKED", {}).clear()                  # 15.9.26: else the list opens where the check before it chose
    with contextlib.redirect_stdout(out): got = sm.pick_game("All", games, state, page_size=12)
    return got, out.getvalue()
got, text = pick("zel", "1"); report("1 a name's start jumps to its page", got and got["Name"] == "Zelda Echoes", got)
got, text = pick("ocarina", "1"); report("2 the search name of a game called by its number works too", got and got["Name"].startswith("Switch - 04004"), got)
got, text = pick("n", "1"); report("3 n is still the next page", got and got["Name"] == "Game 12", got)
got, text = pick("ocarina"); report("2b the page number stays within the pages", "page 3/3" in text, text[:200])
got, text = pick("qqq"); report("4 a name nobody has: it says so", got is None and "No game here has 'qqq'" in text, text)
got, text = pick("5"); report("5 a number still chooses", got and got["Name"] == "Game 04", got)
import importlib; sm2 = load(d, "t1520j2"); quiet(sm2)
sm2.MENU_NEEDS.update({"Zelda Echoes"}); text = sm2.marks(state, {"Name": "Zelda Echoes"}) + "|" + sm2.marks(state, {"Name": "Game 01"})
report("6 a game that needs a choice is marked in the lists, the others are not", text == " [NEEDS YOU]|", text)
print("\n".join(res))
