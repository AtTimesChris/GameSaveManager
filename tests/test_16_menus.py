"""16.0 checks: a shorter main menu and a first page in More tools. The main menu showed 23 letters in four rows and More tools forty lines at once; the log of the PC shows that ten letters do nearly everything.
What and why (made-up games in a temporary folder; the actions are stand-ins that only note that they were started):
1     The first screen shows the ten letters Y B E X S N G T U D, and V, Q, ? (and Z after the first one). X and Y only when they apply. V shows all the others, I only on the Deck; together every letter that is explained.
2     Every letter does the same typed on the first screen and typed after V, also the ones that V does not show: nobody has to learn anything again.
3     V, then Enter, Q or V: back, nothing started. ? there explains exactly the letters of that page. A letter that does not exist asks again. Z repeats the letter that was chosen behind V.
4     A waiting choice, a newer version and new games are said on the first screen with the words of before.
5     More tools from the main menu: the ten most used with the numbers they always had, then a letter for each heading; the headings together hold every tool once, W shows them all.
6     Any number works on every page, one word or a letter too; Enter goes back one step, then leaves. A letter of a heading goes there from every page.
7     The command 'tools' and gaming mode's MORE TOOLS have every line at once, as before.
8     What came with 16.0 stands under a heading that fits and is found by the words one would type: timeline, solve, linked games, new games, what happened, new device.
9     Versions of one game: asks which game, then the same list as line 11 of the game menu.
10    With the controller (FULL MENU): the two pages and More tools are lines to choose, B on V goes back to the main menu, B on a heading to the first page of More tools.
11    With one pinned, two favourite and five recent games both pages of the main menu fit a window of 120 x 30, and no line is longer than 110, also with a choice that waits and new games."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from deck_lab import *
import re
GAMES = [f"Game {n}" for n in range(1, 21)]
d, sm, _ = device("menus", [{"Name": g, **place("menus", g)} for g in GAMES], "Windows")
data = json.loads((d / "Games.json").read_text()); data["Settings"]["BackupRoots"]["SteamDeck"] = data["Settings"]["BackupRoots"]["Windows"]; (d / "Games.json").write_text(json.dumps(data))
for g in GAMES: save(w / "menus" / g / "s.dat", g, 90000)
os.environ.pop("SteamGameId", None); TEN, ALWAYS, W, D = set("ybexsngtud"), set("vq?"), "Windows", "SteamDeck"
sm.newer_on_nas = lambda *a, **k: None
conf = lambda plat=W: sm.expand_games(sm.load_config(), plat)
ran = []
def noted(name, result=None): return lambda *a, **k: ran.append(name) or result
REAL = {name: getattr(sm, name) for name in ("cmd_syncall", "cmd_backup", "cmd_restore", "cmd_recent", "cmd_settings", "cmd_upgrade", "cmd_ids", "cmd_launchoption", "cmd_desktopicon", "add_game_menu", "choose_game", "pick_game", "choose_conflicts", "tools_menu", "waiting_conflicts", "new_games", "tools_items", "ask", "game_menu", "cmd_versions")}
def stand_ins():
    for name in REAL:
        if name not in ("waiting_conflicts", "new_games", "tools_items", "ask"): setattr(sm, name, noted(name))
    sm.pick_game = lambda title, *a, **k: ran.append(f"list {title}")
def put_back():
    for name, real in REAL.items(): setattr(sm, name, real)
import healthcheck, steamsetup
healthcheck.dashboard, healthcheck.health, steamsetup.run = noted("dashboard"), noted("health"), noted("steamsetup")
def pages(f, *typed):
    """Runs a menu with typed answers: [the text shown before each question], the questions. After the last answer: q."""
    screens, asked, out, left = [], [], io.StringIO(), list(typed)
    def ask(q=""):
        screens.append(out.getvalue()); out.seek(0); out.truncate(); asked.append(q)
        return left.pop(0) if left else "1" if "a category" in q else ("" if "Press Enter" in q or " = " in q else "q")
    real, sm.ask = sm.ask, ask
    try:
        with contextlib.redirect_stdout(out): f()
    finally: sm.ask = real
    return screens, asked
def menu(*typed, plat=W): ran.clear(); sm.LEAVING["asked"] = True; return pages(lambda: sm.service_menu(conf(plat), plat), *typed)
def letters(text): return {l.lower() for row in re.findall(r"^ [A-Z][a-z ]+: (.*)$", text, re.M) for l in re.findall(r"(?:^|   )([A-Z?]) [A-Z]", row)}
explained = lambda text: {l.lower() for l in re.findall(r"^  ([A-Z?])  ", text, re.M)}
def t1():
    stand_ins(); bad = []
    try:
        for plat in (W, D):
            for waits in (False, True):
                for nas in (True, False):
                    sm.waiting_conflicts = lambda device, waits=waits: {"Game 1": "both"} if waits else {}; roots, sm.get_roots = sm.get_roots, (lambda *a, nas=nas: (w / "menus" / "nas" if nas else None, w / "menus" / "local"))
                    try: s, _ = menu("v", plat=plat)
                    finally: sm.get_roots = roots
                    one, two = letters(s[0]), letters(s[1]); want = (TEN | ALWAYS) - (set() if waits else {"x"}) - (set() if nas else {"y"})
                    if one != want or two != set("acrpfhmolkq?") | ({"i"} if plat == D else set()) or (TEN | ALWAYS | two | {"i", "z"}) != set(sm.MENU_HELP): bad.append((plat, waits, nas, sorted(one), sorted(two)))
    finally: put_back()
    return not bad, bad
check("1 ten letters on the first screen, the others behind V, together every letter", t1)
def t2():
    stand_ins(); sm.waiting_conflicts = lambda device: {"Game 1": "both"}; bad = []
    try:
        for plat in (W, D):
            for letter in sm.MENU_HELP:
                if letter in "qzv?" or (letter == "i" and plat == W): continue
                menu(letter, plat=plat); one = list(ran); menu("v", letter, plat=plat)
                if one != ran or len(one) != 1: bad.append((plat, letter, one, list(ran)))
    finally: put_back()
    return not bad, bad
check("2 every letter does the same on both pages", t2)
def t3():
    stand_ins()
    try:
        back = [(menu("v", x)[1], list(ran)) for x in ("", "q", "V")]; s, asked = menu("v", "?", "", "w", "k", "", "z"); again = list(ran); home = "\nSelect (number or letter): "; there = "\nSelect a letter: "
        one, two = [explained(menu(*typed)[0][at]) for typed, at in ((("?",), 1), (("v", "?"), 2))]
    finally: put_back()
    return (all(a == [home, there, home] and not r for a, r in back) and asked[:5] == [home, there, "\nPress Enter to continue...", there, there] and explained(s[2]) == letters(s[1]) and "Again (K)" in s[6] and again == ["health"] * 2 and "z" not in two
            and one == letters(s[0]) and two == letters(s[1]) and "Back to the main menu" in s[2]), (back, asked, again, one, two)
check("3 V and back, its own help, an unknown letter, Z", t3)
def t4():
    stand_ins(); sm.waiting_conflicts = lambda device: {"Game 1": "both"}; sm.new_games = lambda *a: "   (2 new games found)"; sm.NEWER_PROGRAM["version"] = "99.1.0"
    try: text = menu()[0][0]
    finally: put_back(); sm.NEWER_PROGRAM["version"] = None
    return "version 99.1.0 is on the NAS (U installs it)" in text and "1 save to choose (X)" in text and "   X Choose (both changed)" in text and "N Add a game   (2 new games found)" in text and "U Upgrade" in text, text
check("4 what needs the user is said as before", t4)
rows = lambda text: [(int(a), b) for a, b in re.findall(r"^ {1,2}(\d+)  (.+)$", text, re.M)]
def tools(*typed, plat=W, short=True):
    ran.clear(); real = REAL["tools_items"](conf(plat), plat); sm.tools_items = lambda *a: [(label, noted(n)) for n, (label, _) in enumerate(real, start=1)]
    try: return pages(lambda: sm.tools_menu(conf(plat), plat, short=True) if short else sm.tools_menu(conf(plat), plat), *typed), [label for label, _ in real]
    finally: sm.tools_items = REAL["tools_items"]
def t5():
    bad = []
    for plat in (W, D):
        (s, _), names = tools("e", "", "h", "", "r", "", "c", "", "s", "", "w", plat=plat); first = rows(s[0]); every = [r for page in (1, 3, 5, 7, 9) for r in rows(s[page])]; said = [int(n) for n in re.findall(r"^  [EHRCS]  .+\((\d+)\)$", s[0], re.M)]
        ok = (len(first) == 10 and all(names[n - 1] == label for n, label in first + every + rows(s[11])) and sorted(n for n, _ in every) == list(range(1, len(names) + 1)) == sorted(n for n, _ in rows(s[11])) and said == [len(rows(s[page])) for page in (1, 3, 5, 7, 9)]
              and [next(x for x in names if x.startswith(start)) for start in sm.TOOLS_FIRST] and s[0].index("Most used") < s[0].index("  E  Every day") and set(sm.TOOLS_LETTERS) == {h for h, _ in sm.TOOLS_SECTIONS} and len(s[0].splitlines()) <= 28)
        if not ok: bad.append((plat, first, said, s[0]))
    return not bad, bad
check("5 More tools: the ten most used, the headings, the whole list, every number as it was", t5)
def t6():
    names = tools()[1]; far = names.index(next(n for n in names if n.startswith("Games.json key"))) + 1; got = []
    for typed in ((str(far),), ("e", str(far)), ("w", str(far)), ("schema", str(far))): tools(*typed); got.append(list(ran))
    (s, asked), _ = tools("e", "s", "romm", "", ""); (none, _), _ = tools("xyzzy")
    return got == [[far]] * 4 and "\n Setup" in s[2] and "\n Every day" not in s[2] and all("RomM" in b for _, b in rows(s[3])) and "Most used" in s[4] and len(asked) == 5 and "  Q  Back" in s[1] and "  Q  Quit" in s[0] and "No tool has 'xyzzy'" in none[1], (got, asked, s[2][:200])
check("6 a number, a letter and a word on every page; Enter one step back", t6)
def t7():
    (s, asked), names = tools("e", short=False); real, seen = sm.big_choose, {}
    def choose(title, lines, *more, **words): seen[title] = list(lines); return real(title, lines, *more, **words)
    sm.big_choose = choose
    try: hush(lambda: sm.big_menu(conf(), W, keys=["pick:MORE  >", "pick:MORE TOOLS"] + [k for h, _ in sm.TOOLS_SECTIONS for k in (f"pick:{h.upper()}", "back")] + ["back"] * 3))
    finally: sm.big_choose = real
    big = [x for title, lines in seen.items() if title.startswith("MORE TOOLS: ") for x in lines[:-1]]
    return len(rows(s[0])) == len(names) and "Most used" not in s[0] and "or a word" in asked[0] and len(rows(s[1])) > 10 and sorted(big) == sorted(names), (len(rows(s[0])), asked, len(big), len(names))
check("7 the command 'tools' and gaming mode as before", t7)
def t8():
    bad = []
    for plat in (W, D):
        names = tools(plat=plat)[1]; items = [(n, None) for n in names]; under = {names[n - 1]: heading for heading, numbers in sm.tools_by_heading(items) for n in numbers}
        for words, start, heading in (("timeline", "Versions of one game", "Restore and history"), ("versions", "Versions of one game", "Restore and history"), ("solve", "Put right what", "Checks and space"), ("problems", "Put right what", "Checks and space"), ("two different", "Put right what", "Checks and space"),
                                      ("linked games", "Keep emulators", "Every day"), ("linked", "New games found", "Setup"), ("new games", "New games found", "Setup"), ("happened", "What happened", "Every day"), ("events", "What happened", "Every day"), ("new device", "Set up this device", "Setup"), ("set up device", "Set up this device", "Setup")):
            found = [names[n - 1] for n in sm.tools_like(items, words)]
            if not any(f.startswith(start) and under[f] == heading for f in found) or len(found) > 5: bad.append((plat, words, found))
        if not names[-1].startswith("Versions of one game"): bad.append(names[-1])
    return not bad, bad
check("8 the new lines of 16.0 under a heading that fits, and found by a word", t8)
def t9():
    seen = []; sm.choose_game = lambda games, *a: games[2]; sm.cmd_versions = lambda args, *a: seen.append((args.game, getattr(args, "compare", None))) or 0
    try:
        action = next(a for label, a in sm.tools_items(conf(), W) if label.startswith("Versions of one game")); pages(action, "2 1"); pages(lambda: REAL["game_menu"](conf()["Games"][2], conf(), W), "11", "2 1", "", "0"); sm.choose_game = lambda *a: None; pages(action)
    finally: put_back()
    return seen == [("Game 3", None), ("Game 3", ["2", "1"])] * 2, seen
check("9 Versions of one game: the list of game menu 11", t9)
def big(*keys):
    seen, real = [], sm.big_choose
    def choose(title, lines, *more, **words): seen.append((title, list(lines))); return real(title, lines, *more, **words)
    sm.big_choose = choose; sm.BIG_STATE["places"] = {}
    try: hush(lambda: sm.big_menu(conf(), W, keys=["pick:MORE  >", "pick:FULL MENU", *keys]))
    finally: sm.big_choose = real
    return seen[2:]
def t10():
    ran.clear(); real, sm.cmd_ids = sm.cmd_ids, noted("cmd_ids")
    try: seen = big("pick:Everything else", "back", "pick:Everything else", "pick:My IDs", "pick:More tools", "pick:Setup", "back", "back", "back", "back", "back")
    finally: sm.cmd_ids = real
    titles = [t for t, _ in seen]; first, behind, short, setup = seen[0][1], seen[1][1], seen[5][1], seen[6][1]; home = titles[0]
    wanted = [home, "EVERYTHING ELSE (EACH LETTER WORKS IN THE MAIN MENU TOO)", home, titles[1], home, titles[5], titles[5], titles[5], home]
    return ([" ".join(t.split()) for t in titles[:9]] == [" ".join(t.split()) for t in wanted] and ran == ["cmd_ids"] and "Everything else" in first and "Health check" in behind and "Health check" not in first and "Backup all games" in short and any(l.startswith("Every day") for l in short) and "Most used" not in short + setup
            and any(l.startswith("Set up this device") for l in setup) and seen[7][1] == short), (titles, ran, first, behind, short[:12], setup[:4])
check("10 with the controller", t10)
def t11():
    state = sm.load_menu_state("PC"); marks_ = conf()["Games"]
    sm.set_flag("PC", marks_[0], "Pinned", True)
    for g in marks_[3:5]: sm.set_flag("PC", g, "Favourite", True)
    real = sm.load_menu_state; sm.load_menu_state = lambda device: {**real(device), "played": {g["Name"]: f"2026-12-{n:02d} 10:00" for n, g in enumerate(marks_, start=1)}}
    stand_ins(); sm.waiting_conflicts = lambda device: {"Game 1": "both"}; sm.new_games = lambda *a: "   (85 new games found)"
    try: s = menu("v")[0]
    finally: put_back(); sm.load_menu_state = real
    sizes = [(len(x.splitlines()), max(map(len, x.splitlines()))) for x in s[:2]]
    return "Recent" in s[0] and "Favourites\n" in s[0] and all(tall <= 28 for tall, _ in sizes) and all(wide <= 110 for _, wide in sizes), (sizes, s[0])
check("11 both pages fit the window", t11)
print("\n".join(res))
