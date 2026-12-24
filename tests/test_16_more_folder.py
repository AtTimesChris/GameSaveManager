"""16.0 checks: room on the screens for the new settings. Gaming mode's first screen had 14 lines and QUIT, and its SETTINGS on Windows was exactly full; one more setting would have had to be scrolled to.
What and why (made-up games in a temporary folder, screens drawn in memory as the Deck's window of 88 x 30; lines are picked by name):
1     The first screen has at most ten lines when nothing waits (with a blank line between them), ROMM, MORE TOOLS, SET UP, PROGRAM and FULL MENU stand in MORE.
2     Every line of the old first screen can still be opened, and B goes back one step at a time. FULL MENU is the last line of MORE (the AutoTester's keys go there without its name).
3     NEEDS YOU, THE OTHER DEVICE and UPDATE TO stay on the first screen, and all of it still fits with every one of them there.
4     SETTINGS and RARELY NEEDED together hold every setting of that device exactly once, on Windows and on the Deck, also one that is new and in no list.
5     Every screen fits with four more settings, nothing to scroll; a setting in RARELY NEEDED can be changed there.
6     The normal settings menu: the most used on the first page, R shows the rest (all of them on one page were 70 lines: the most used had scrolled away), each with its own number, 1 to n each once. Number k
      changes SETTING_ITEMS[k - 1] on both pages, 0 goes back one page. Each page fits a window of 30 lines.
7     The same pages in gaming mode's FULL MENU: every setting a line, the headings no line of their own, B = Back."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from deck_lab import *
import re
d, sm, _ = device("menus", [{"Name": g, **place("menus", g)} for g in ("Alpha", "Beta")], "Windows")
for g in ("Alpha", "Beta"): save(w / "menus" / g / "s.dat", g, 90000)
os.environ.pop("SteamGameId", None); OLD = ["SYNC ALL", "RECENT GAMES", "LATEST SAVE CHANGES", "FAVOURITES AND PINNED", "GAMES  >", "BACK UP AND RESTORE  >", "CHECKS  >", "ROMM  >", "MORE TOOLS  >", "SET UP  >", "SETTINGS  >", "PROGRAM  >", "FULL MENU"]
IN_MORE = ["ROMM  >", "MORE TOOLS  >", "SET UP  >", "PROGRAM  >", "FULL MENU"]
def screens(*keys, plat="Windows"):
    """The screens that were drawn for these keys: [(title, lines to choose, the whole text)]."""
    seen, asked, real = [], [], (sm.big_choose, sm.big_screen_size, sm.big_paint); sm.big_screen_size = lambda: (sm.GAMING_COLS, sm.GAMING_ROWS)
    def choose(title, lines, *more, **words): asked.append((title, list(lines))); return real[0](title, lines, *more, **words)
    def paint(text): seen.append((*asked[-1], text)) if asked and f"   {asked[-1][0][:40]}" in text else seen.append(("", [], text))
    sm.big_choose, sm.big_paint = choose, paint; sm.BIG_STATE["places"] = {}
    try: hush(lambda: sm.big_menu(sm.expand_games(sm.load_config(), plat), plat, keys=list(keys)))
    finally: sm.big_choose, sm.big_screen_size, sm.big_paint = real
    return seen
def misfits(seen): return [(t, len(x.rstrip("\n").splitlines()), max(map(len, x.splitlines()))) for t, _, x in seen if len(x.rstrip("\n").splitlines()) > sm.GAMING_ROWS - 1 or max(map(len, x.splitlines())) > sm.GAMING_COLS or "more below" in x or "more above" in x]
names = lambda title, seen: next((l for t, l, _ in seen if t == title), None)
def t1():
    first = screens("back")[0]; lines = first[1][:-1]; body = first[2].splitlines(); at = [n for n, l in enumerate(body) if any(l[8:].startswith(x) for x in first[1])]
    return first[1][-1] == "QUIT" and len(lines) <= 10 and all(b - a == 2 for a, b in zip(at, at[1:])) and len(at) == len(first[1]) and "MORE  >" in lines and not any(l.startswith(x) for l in lines for x in IN_MORE), first[1]
check("1 the first screen: at most ten lines, a blank line between them", t1)
def t2():
    first = screens("back")[0][1]; seen = screens("pick:MORE  >", "back"); more = names("MORE", seen); lost = [x for x in OLD if not any(l.startswith(x) for l in first + (more or []))]
    steps = {}
    for x in IN_MORE[:-1]: steps[x] = [t for t, *_ in screens("pick:MORE  >", "pick:" + x, "back", "back")]; head = steps[x][0]
    whole = [t for t, *_ in screens("up", "up", "select", "up", "up", "select", "back", "back")]; whole = [t for n, t in enumerate(whole) if not n or t != whole[n - 1]]      # a move draws the screen again
    right = all(s == [head, "MORE", x.rstrip(" >"), "MORE", head] for x, s in steps.items())
    return not lost and more[-2].startswith("FULL MENU") and more[-1] == "BACK" and right and whole == [head, "MORE", whole[2], "MORE", head] and whole[2] not in (head, "MORE"), (lost, more, steps, whole)
check("2 every line of the old first screen can be reached, B goes back one step", t2)
def t3():
    real = sm.newer_on_nas, sm.other_device_problems; sm.newer_on_nas = lambda *a, **k: ("99.1.0", d / "x.zip"); sm.other_device_problems = lambda *a, **k: "Deck: 2 problems" if k.get("short") else ["Deck: x"]; sm.note_conflict("PC", "Alpha", "changed on both devices")
    try: seen = screens("pick:MORE  >", "back", "back")
    finally: sm.newer_on_nas, sm.other_device_problems = real; sm.note_conflict("PC", "Alpha", None)
    first = seen[0][1]
    return first[0].startswith("NEEDS YOU") and any(l.startswith("THE OTHER DEVICE") for l in first) and any(l.startswith("UPDATE TO 99.1.0") for l in first) and first[-1] == "QUIT" and not misfits(seen), (first, misfits(seen))
check("3 what needs the user stays on the first screen", t3)
NEW = [(f"A new setting number {n}", None, f"MadeUp{n}", "bool", "default on") for n in range(4)]
def with_new(count, look):
    real = sm.SETTING_ITEMS; sm.SETTING_ITEMS = real + NEW[:count]
    try: return look()
    finally: sm.SETTING_ITEMS = real
def held(plat, count):
    def look():
        seen = screens("pick:SETTINGS", "pick:RARELY NEEDED", "back", "back", "back", plat=plat); a, b = names("SETTINGS", seen), names("RARELY NEEDED", seen)
        other = ("Deck:", ) if plat == "Windows" else ("PC:", "PC watcher"); want = sorted(i[0] for i in sm.SETTING_ITEMS if not i[0].startswith(other) and not (plat == "Windows" and i[0].endswith("(Deck)")))
        got = sorted(t for l in a[:-1] + b[:-1] for t in [i[0] for i in sm.SETTING_ITEMS] if l.startswith(t + ": "))
        return got == want and len(a) + len(b) - 3 == len(want) and a[-2:] == ["RARELY NEEDED  >", "BACK"] and all(any(l.startswith(i[0]) for l in a) for i in NEW[:count]) and not misfits(seen), (plat, count, a, b, misfits(seen))
    return with_new(count, look)
def t4():
    got = [held(p, n) for p in ("Windows", "SteamDeck") for n in (0, 1)]; return all(ok for ok, _ in got), [x for ok, x in got if not ok]
check("4 SETTINGS and RARELY NEEDED: every setting of the device once", t4)
def t5():
    got = [held(p, 4) for p in ("Windows", "SteamDeck")]; screens("pick:SETTINGS", "pick:RARELY NEEDED", "pick:Seconds to wait for the NAS to answer", "pick:15", "select", "back", "back", "back"); now = json.loads((d / "Games.json").read_text())["Settings"].get("NasReachableSeconds")
    return all(ok for ok, _ in got) and now == 15, (now, [x for ok, x in got if not ok])
check("5 four more settings fit as well, and one in RARELY NEEDED is changed there", t5)
def shown(*answers):
    said, answers = [], list(answers); real, sm.ask = sm.ask, lambda p="": answers.pop(0) if answers else "0"
    try: return hush(sm.cmd_settings, argparse.Namespace(), sm.load_config(), "Windows")[1]
    finally: sm.ask = real
def t6():
    text = with_new(1, lambda: shown("r")); n = len(sm.SETTING_ITEMS) + 1; rest = text.index("\n The rest\n"); parts = [text[:rest], text[rest:text.index("\n Most used\n", rest)]]; first, others = [[(int(a), b) for a, b in re.findall(r"^ {1,2}(\d+)  (.+)$", part, re.M) if a != "0"] for part in parts]
    keys = [i[2] or i[1] for i in sm.SETTING_ITEMS]; top = [a for a, _ in first]; rows = first + [(a, b.rsplit(": ", 1)[0]) for a, b in others]; tall = [len(part.splitlines()) + 1 for part in re.split(r"\n=+\n Settings", text)[1:3]]
    right = sorted(a for a, _ in rows) == list(range(1, n + 1)) and all(b == (sm.SETTING_ITEMS + NEW)[a - 1][0] for a, b in rows) and [keys[a - 1] for a in top] == list(sm.SETTINGS_FIRST) and len(top) == 10 and max(tall) <= 29 and "\n  R  The rest   (" in parts[0]
    shown(str(keys.index("PlayingWarning") + 1), "no", str(keys.index("KeepLogDays") + 1), "90"); shown("r", str(keys.index("KeepLogDays") + 1), "80", str(keys.index("VersionCount") + 1), "60"); now = json.loads((d / "Games.json").read_text())["Settings"]
    return right and set(sm.SETTINGS_FIRST) | set(sm.SETTINGS_RARE) <= set(keys) and not set(sm.SETTINGS_FIRST) & set(sm.SETTINGS_RARE) and (now.get("PlayingWarning"), now.get("KeepLogDays"), now.get("VersionCount")) == (False, 80, 60), (top, tall, rows, now)
check("6 the normal settings menu: the most used first, each with its own number", t6)
def t7():
    text = shown("r"); rest = text.index("\n====", text.index("\n Most used\n")); one, two = [sm.read_question("Change which one?", part) for part in (text[:rest], text[rest:text.index("\n====", text.index("\n The rest\n"))])]; keys = [[k for k, _ in q["options"]] for q in (one, two)]
    return sorted(int(k) for k in keys[0] + keys[1] if k not in ("r", "0")) == list(range(1, len(sm.SETTING_ITEMS) + 1)) and "r" in keys[0] and "0" in keys[0] and "0" in keys[1] and one["back"] == two["back"] == "0" and not [l for q in (one, two) for l in q["lines"] if l.strip()] and all("now: " in what for k, what in one["options"] if k not in ("r", "0")), (keys, one["lines"], two["lines"])
check("7 the same list as lines for the controller", t7)
print("\n".join(res))
