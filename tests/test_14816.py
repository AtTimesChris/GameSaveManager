"""14.8.16 checks: every gaming-mode screen fits a 88 x 30 window (nothing wider, nothing to scroll); the text size is
worked out from the measured window and the window is reopened once when it must change; folders hold the desktop
features; long game lists are split A-Z; settings can be changed with the controller; BIGDONE lines in the log."""
import argparse, builtins, contextlib, io, json, os, re, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work)
res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {str(detail)[:500]}")
fwd = lambda p: str(p).replace(chr(92), "/")
w = Path(work)
nas = w / "nas"; nas.mkdir(); (w / "local").mkdir()
d = w / "PC"; shutil.copytree(progdir, d)
names = [f"{letter}ame {n} with a rather long name that would wrap on a small screen, special edition" for letter in "ABCS" for n in range(8)] + ["Solo"]
games = []
for name in names:
    src = w / "saves" / name[:8].strip(); src.mkdir(parents=True, exist_ok=True); (src / "s.dat").write_text(name)
    games.append({"Name": name, "Source": fwd(src), "Category": "RPG" if name[0] == "A" else "Indie"})
st = {"BackupRoots": {"Windows": fwd(nas)}, "FallbackRoots": {"Windows": fwd(w / "local")}, "DeviceNames": {"Windows": "PC"}, "SharedConfig": False}
(d / "Games.json").write_text(json.dumps({"Settings": st, "Games": games}, indent=4))
sm = load(d, "t14816"); quiet(sm)
assert str(sm.SCRIPT_DIR).startswith(str(w))
for game in games:
    assert os.path.abspath(game["Source"]).startswith(os.path.abspath(work))
builtins.input = lambda p="": (_ for _ in ()).throw(AssertionError("the gaming-mode menu asked for typing"))
conf = lambda: sm.expand_games(sm.load_config(), "Windows")
game = conf()["Games"][0]

def menu(keys):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = sm.big_menu(conf(), "Windows", keys=keys)
    return code, buf.getvalue()

report("1 version 14.8.16 or newer", sm.version_key(sm.__version__) >= sm.version_key("14.8.16"), sm.__version__)

# 2 every screen fits the window it is drawn for
def split_screens(text):    # 15.3.1: a screen starts with the old wipe or the new draw-over (big_paint); screen codes taken out
    return [re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", part) for part in re.split(r"\x1b\[2J\x1b\[3J\x1b\[H|\x1b\[\?25l\x1b\[H", text)[1:]]
real_size = sm.big_screen_size
sm.big_screen_size = lambda: (sm.GAMING_COLS, sm.GAMING_ROWS)
sm.note_conflict("PC", "Solo", "changed on both devices")
keys = ["pick:NEEDS YOU", "back", "pick:GAMES  >", "pick:ALL GAMES", "pick:A", "pick:Aame 0", "back", "back", "back", "pick:CATEGORIES", "back", "back",
        "pick:BACK UP AND", "back", "pick:CHECKS", "back", "pick:MORE  >", "pick:ROMM", "back", "back", "pick:SETTINGS", "pick:RARELY NEEDED", "back", "back", "pick:MORE  >", "pick:PROGRAM", "back", "back", "back"]
code, out = menu(keys)
screens = split_screens(out)
too_tall = [(len(s.rstrip("\n").splitlines()), s.splitlines()[1]) for s in screens if len(s.rstrip("\n").splitlines()) > sm.GAMING_ROWS - 1]
too_wide = [l for s in screens for l in s.splitlines() if len(l) > sm.GAMING_COLS]
report("2a no screen is taller than the window", len(screens) >= 20 and not too_tall, (len(screens), too_tall))
report("2b no line is wider than the window", not too_wide, too_wide[:3])
report("2c nothing to scroll on any of them", "more below" not in out and "more above" not in out)
code, out = menu(["pick:CHECKS", "pick:STATUS", "down", "up", "select", "back", "back"])
screens = split_screens(out)
pages = [s for s in screens if "A / B: back" in s]
report("2d results: the summary fits one page, Down reads the rest", len(pages) == 3 and "Down: read everything" in pages[0] and "Up / down: read" in pages[1]
       and all(len(s.rstrip("\n").splitlines()) < sm.GAMING_ROWS for s in pages), [len(s.splitlines()) for s in pages])
picked, out = None, io.StringIO()
with contextlib.redirect_stdout(out):
    picked = sm.big_choose("LONG", [f"Line {n}" for n in range(100)], iter(["right", "right", "left", "select"]).__next__)
report("2e left / right move a page in a long list", picked is not None and 15 < picked < 40, picked)
sm.big_screen_size = real_size
sm.note_conflict("PC", "Solo", None)

# 3 A-Z groups
groups = sm.letter_groups(games)
report("3 A-Z groups of at most 18, every game once", all(len(g) <= 18 for _, g in groups) and sum(len(g) for _, g in groups) == len(games) and len(groups) >= 2,
       [label for label, _ in groups])
many = sm.letter_groups([{"Name": f"S game {n:02d}"} for n in range(40)])
report("3b one letter with too many games is split", len(many) == 3 and sum(len(g) for _, g in many) == 40, [l for l, _ in many])

# 4 text size
report("4a the size that shows 30 x 88", sm.gaming_font_points({}, {"points": 10, "rows": 45, "cols": 160}) == 15
       and sm.gaming_font_points({}, {"points": 17, "rows": 18, "cols": 60}) == 10 and sm.gaming_font_points({"GamingTextSize": 12}, {"points": 17, "rows": 18, "cols": 60}) == 12)
env = dict(os.environ); pause = sm.time.sleep; sm.time.sleep = lambda s: None
try:
    sm.big_screen_size = lambda: (60, 18)
    os.environ.update(SAVEMANAGER_FONT_PT="17", SAVEMANAGER_FONT_TRY="0")
    first = sm.gaming_screen_check({}); kept = sm.read_gaming_screen()
    sm.big_screen_size = lambda: (102, 31)
    os.environ.update(SAVEMANAGER_FONT_PT="10", SAVEMANAGER_FONT_TRY="1")
    second = sm.gaming_screen_check({}); after = sm.read_gaming_screen()
finally:
    os.environ.clear(); os.environ.update(env); sm.time.sleep = pause; sm.big_screen_size = real_size
report("4b too big: asks to reopen at 10; then it fits and stays", first is True and kept["again"] == 10 and second is False and after["again"] == 0, (kept, after))
calls = []
real = (sm.sys.platform, sm.shutil.which, sm.gaming_mode, sm.window_until_left, sm.sys.stdin)
class NoTty:
    def isatty(self): return False
def konsole(cmd, env):
    font = next(c for c in cmd if str(c).startswith("Font=")); calls.append(font)
    sm.write_json_atomic(sm.gaming_screen_file(), {"points": 10, "rows": 45, "cols": 160, "again": 15 if len(calls) == 1 else 0})
try:
    sm.gaming_screen_file().unlink()
    sm.sys.platform = "linux"; sm.shutil.which = lambda n: "/usr/bin/konsole"; sm.gaming_mode = lambda: True
    sm.window_until_left = konsole; sm.sys.stdin = NoTty(); os.environ.pop("SAVEMANAGER_TERM", None)
    started = sm.relaunch_in_terminal([], {})
finally:
    sm.sys.platform, sm.shutil.which, sm.gaming_mode, sm.window_until_left, sm.sys.stdin = real
report("4c the window is opened again once with the better size", started and calls == ["Font=Monospace,10", "Font=Monospace,15"], calls)

# 5 features and settings
code, out = menu(["pick:GAMES  >", "pick:ALL GAMES", "pick:S", "pick:Solo", "pick:ADD TO FAVOURITES", "pick:WHERE IS", "select", "pick:DETAILS", "select", "pick:EXPORT", "select", "back", "back", "back", "back", "back"])
report("5a favourites, where is this save, details, export", sm.game_flag(sm.load_menu_state("PC"), {"Name": "Solo"}, "Favourite")
       and "Nothing was changed." in out and "Categories" in out and any((d / "Backups").rglob("*.zip")), out[-300:])
code, out = menu(["pick:SETTINGS", "pick:Versions to keep", "pick:50", "select", "pick:Warn if the other", "select", "pick:This device's name", "type:PC", "select", "back", "back"])
now = json.loads((d / "Games.json").read_text())["Settings"]
report("5b settings: a number, a switch (default on -> off), a text one is typed (15.4.0; the same name = not changed)", now.get("VersionCount") == 50 and now.get("PlayingWarning") is False
       and "not changed" in out, (now, out[-200:]))
code, out = menu(["pick:CHECKS", "pick:HEALTH", "select", "pick:DASHBOARD", "select", "pick:DEVICES", "select", "pick:FOLDERS", "select", "pick:SPACE", "select", "pick:NO BACKUP FOR", "select",
                  "pick:PROBLEM LINES", "select", "pick:CHECK THE NAS", "select", "back", "pick:MORE  >", "pick:PROGRAM", "pick:WHAT'S NEW", "select", "pick:SUPPORT", "select", "back", "back",
                  "pick:BACK UP AND", "pick:RECENT BACKUPS", "select", "pick:PINNED VERSIONS", "select", "pick:SEND WAITING", "select", "back", "back"])
report("5c every other folder item runs without an error or a typed question", "stopped with an error" not in out, re.findall(r".*stopped with an error.*", out))

# 6 the log shows what was done; a conflict is not "without problems"
handler = sm.logging.StreamHandler(io.StringIO()); sm.plog.addHandler(handler); sm.plog.setLevel("INFO")
menu(["pick:CHECKS", "pick:STATUS", "select", "back", "back"])
report("6a BIGDONE line in the log", "BIGDONE  STATUS  (is everything OK?): ok" in handler.stream.getvalue(), handler.stream.getvalue()[-300:])
sm.plog.removeHandler(handler)
report("6b a conflict is said in the summary", "needs your choice" in sm.big_summary("CONFLICT: x\nSUMMARY: conflict=1", 0)[-1])
print("\n".join(res))
