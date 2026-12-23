"""15.9.26 checks (TODO 293, 297). What and why (made-up games, no NAS): "?" in the game menu says what each line does; a game list opens on the page where you were.
1     "?" has a text for every number of the menu and for no other, and starts nothing. 2 The texts fit a window of 88 columns.
3     After choosing a game on the third page the same list opens there again, the game under the same number.
4     Another list, and a new start of the program, begin at page 1. 5 A list that became shorter, or without that game: page 1, no error.
6     Leaving with Enter remembers nothing new. 7 Gaming mode gets the same first question on page 1."""
import contextlib, io, json, os, re, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work); w = Path(work).resolve(); (w / "local").mkdir(); d = w / "PC"; shutil.copytree(progdir, d); res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {' / '.join(str(detail).split(chr(10)))[:500]}")
games = [{"Name": f"Game {n:02}", "Source": str(w / "s").replace("\\", "/")} for n in range(40)]
(d / "Games.json").write_text(json.dumps({"Settings": {"SharedConfig": False, "DeviceName": "PC", "FallbackRoots": {"Windows": str(w / "local").replace("\\", "/")}}, "Games": games}))
sm = load(d, "tghelp"); quiet(sm); conf = sm.load_config(); state = sm.load_menu_state("PC")
def screens(run, *typed):
    """What stood on the screen before each question; what the function returned."""
    answers, seen, out = iter(typed), [], io.StringIO()
    def ask(q=""): seen.append(out.getvalue()); out.seek(0); out.truncate(); return next(answers)
    sm.ask = ask
    with contextlib.redirect_stdout(out): x = run()
    return seen, x
started = []; sm.monitor_game = sm.cmd_backup = sm.cmd_restore = lambda *a: started.append(1)
seen, _ = screens(lambda: sm.game_menu(conf["Games"][0], conf, "Windows"), "?", "", "0")
numbers = lambda text, end: [int(m) for m in re.findall(rf"^ {{0,2}}(\d+){end}", text, re.M)]
report("1 a text for every line of the menu, nothing started", sorted(numbers(seen[0], "  ")) == sorted(numbers(seen[1], ": ")) == list(range(16)) and " ?  What" in seen[0] and not started, (numbers(seen[0], "  "), numbers(seen[1], ": ")))
report("2 it fits the window", max(map(len, seen[1].splitlines())) <= 88 and len(seen[1].splitlines()) <= 30, len(seen[1].splitlines()))
pick = lambda title, games, *typed: screens(lambda: sm.pick_game(title, games, state), *typed)
_, g = pick("All games", games, "n", "n", "3"); seen, again = pick("All games", games, "3")
report("3 the list opens where you were", g["Name"] == again["Name"] == "Game 26" and "(page 3/4" in seen[0], (g["Name"], seen[0][:60]))
seen, _ = pick("Favourites", games, "0"); keep = dict(sm.LAST_PICKED); fresh_one = load(d, "tghelp2"); report("4 another list and a new start: page 1", "(page 1/4" in seen[0] and fresh_one.LAST_PICKED == {}, seen[0][:60])
a, _ = pick("All games", games[:5], "0"); b, _ = pick("All games", games[:26] + games[27:], "0"); report("5 that game is no longer in it: page 1", "(page 1/1" in a[0] and "(page 1/4" in b[0], (a[0][:50], b[0][:50]))
report("6 leaving remembers nothing new", sm.LAST_PICKED == keep, sm.LAST_PICKED)
sm.LAST_PICKED.clear(); seen, _ = pick("All games", games, "0"); q = sm.read_question("Select: ", seen[0]); report("7 gaming mode: twelve games to choose from", sum("Game " in str(x) for x in q["options"]) == 12, q["options"][:2])
print("\n".join(res))
