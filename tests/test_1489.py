"""14.8.9 checks: the layout file may live in _GameSaveManager/layout.json; RomM syncs by itself after a backup; logs
are copied to <NAS>/_GameSaveManager/logs/<device>/; gaming mode: restore a version, undo with a yes/no screen, the
new menu items (all games, switches), redraw with a window for long lists, summary + pager after an action."""
import argparse, builtins, contextlib, io, json, os, shutil, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work)
res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {str(detail)[:400]}")
fwd = lambda p: str(p).replace(chr(92), "/")
nas = Path(work) / "nas"; nas.mkdir()
local = Path(work) / "local"; local.mkdir()
d = Path(work) / "PC"; shutil.copytree(progdir, d)
saves = Path(work) / "saves"; (saves / "One").mkdir(parents=True); (saves / "One" / "save.dat").write_text("first")
games = [{"Name": "One Game", "Source": fwd(saves / "One")}, {"Name": "Switch - Zelda", "Source": fwd(saves / "Zelda")}]
st = {"BackupRoots": {"Windows": fwd(nas)}, "FallbackRoots": {"Windows": fwd(local)}, "DeviceNames": {"Windows": "PC"},
      "SharedConfig": False}
(d / "Games.json").write_text(json.dumps({"Settings": st, "Games": games}, indent=4))
sm = load(d, "t1489"); quiet(sm)
assert str(sm.SCRIPT_DIR).startswith(str(Path(work)))
for game in games:
    assert os.path.abspath(game["Source"]).startswith(os.path.abspath(work))
sm.launched_by_steam = lambda: False
conf = lambda: sm.expand_games(sm.load_config(), "Windows")
NS = argparse.Namespace

def capture(func, *a, answers=(), **k):
    it = iter(answers); builtins.input = lambda p="": next(it)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = func(*a, **k)
    return code, buf.getvalue()

report("1 version 14.8.9 or newer", sm.version_key(sm.__version__) >= sm.version_key("14.8.9"), sm.__version__)

# 2 layout file
layout = {"version": 1, "groups": [["Switch - ", "Emu/Switch"]]}
report("2a no program folder: old root file", sm.layout_file(nas) == nas / sm.LAYOUT_FILE)
(nas / "_GameSaveManager").mkdir()
report("2b program folder: new place", sm.layout_file(nas) == nas / "_GameSaveManager" / "layout.json")
(nas / "_GameSaveManager" / "layout.json").write_text(json.dumps(layout)); sm._LAYOUT_CACHE.clear()
report("2c groups read from _GameSaveManager/layout.json", sm.game_dir(nas, "Switch - Zelda") == nas / "Emu" / "Switch" / "Switch - Zelda",
       sm.game_dir(nas, "Switch - Zelda"))
(local / sm.LAYOUT_FILE).write_text(json.dumps(layout)); sm._LAYOUT_CACHE.clear()
report("2d a root file is still read (local folder)", sm.game_dir(local, "Switch - Zelda") == local / "Emu" / "Switch" / "Switch - Zelda")

# 3 RomM after a backup
calls = []
real_auto = sm.romm_auto_sync
sm.romm_auto_sync = lambda s_, p_, g_, when="": calls.append(([g["Name"] for g in g_], when)) or "1 sent"
code, out = capture(sm.cmd_backup, NS(game="One Game", skip=[], platform=None, dry_run=False, force_nas=False), conf(), "Windows")
sm.romm_auto_sync = real_auto
report("3 RomM sync after a backup, for the game backed up", calls == [(["One Game"], "after a backup")], calls)

# 4 restore a version, then undo with a yes/no
(saves / "One" / "save.dat").write_text("second")
capture(sm.cmd_backup, NS(game="One Game", skip=[], platform=None, dry_run=False, force_nas=False), conf(), "Windows")
game = conf()["Games"][0]
versions = sm.collect_versions(game, st, "Windows")
oldest = versions[-1][1]["path"]
(saves / "One" / "save.dat").write_text("third")
code, out = capture(sm.restore_version, game, oldest, conf(), "Windows")
report("4a restore a version", (saves / "One" / "save.dat").read_text() == "first" and "restored" in str(code), (code, out[-200:]))
code, out = capture(sm.undo_last_restore, game, conf(), "Windows", lambda q: False)
report("4b undo answered NO changes nothing", code == 1 and (saves / "One" / "save.dat").read_text() == "first", out[-200:])
code, out = capture(sm.undo_last_restore, game, conf(), "Windows", lambda q: True, answers=("",))
report("4c undo answered YES puts the save back", code == 0 and (saves / "One" / "save.dat").read_text() == "third", out[-200:])

# 5 logs to the NAS
logs = d / "Logs" / "PC"; logs.mkdir(parents=True, exist_ok=True); (logs / "Backup-test.log").write_text("hello")
n1 = sm.push_logs(st, "Windows"); n2 = sm.push_logs(st, "Windows")
report("5a logs copied once", n1 >= 1 and n2 == 0 and (nas / "_GameSaveManager" / "logs" / "PC" / "Backup-test.log").is_file(), (n1, n2))
report("5b no copy in Holiday mode", sm.push_logs(dict(st, HolidayMode=True), "Windows") == 0)
other = Path(work) / "plain"; other.mkdir()
report("5c no copy without a _GameSaveManager folder", sm.push_logs(dict(st, BackupRoots={"Windows": fwd(other)}), "Windows") == 0
       and not (other / "_GameSaveManager").exists())

# 6 summary
summary = sm.big_summary("line one\nSUMMARY: backed_up=2\nWARNING: something odd\nnoise\n", 0)
report("6 summary: problems first, then the rest", summary[0].startswith("WARNING") and "SUMMARY: backed_up=2" in summary
       and summary[-1] == "Finished without problems.", summary)

# 7 gaming mode: new items appended, all games -> restore list -> NO; switch RomM by itself on
keys = ["pick:GAMES  >", "pick:ALL GAMES", "pick:One Game", "pick:RESTORE A VERSION", "select", "pick:NO", "back", "back", "back", "back"]
code, out = capture(sm.big_menu, conf(), "Windows", keys=keys)
report("7a ALL GAMES and RESTORE screens", "ALL GAMES" in out and "RESTORE: ONE GAME" in out and "Newest first" in out, out[-600:])
keys = ["pick:MORE  >", "pick:ROMM", "pick:BY ITSELF", "select", "back", "back", "back"]
code, out = capture(sm.big_menu, conf(), "Windows", keys=keys)
data = json.loads((d / "Games.json").read_text())
report("7b switch RomM sync by itself", data["Settings"].get("RommAutoSync") is True and "is now ON" in out, out[-300:])
keys = ["up", "select"]
code, out = capture(sm.big_menu, conf(), "Windows", keys=keys)
report("7c QUIT is still last", code == 0, code)

# 8 redraw: window for long lists, pager after an action (as on a real screen)
real_size = sm.big_screen_size
sm.big_screen_size = lambda: (80, 16)
lines = [f"Game {n}" for n in range(30)]
picked, out = capture(sm.big_choose, "LIST", lines, iter(["down", "down", "select"]).__next__)
report("8a long list shows a window", picked == 2 and "more below (3 of 30)" in out and "Game 29" not in out and ("\x1b[2J" in out or "\x1b[H" in out), out[-300:])   # 15.3.1: drawn over, not wiped
code, out = capture(sm.big_menu, conf(), "Windows", keys=["pick:CHECKS", "pick:STATUS", "down", "select", "back", "back"])
report("8b pager after an action", "SUMMARY:" in out and "Up / down: read" in out, out[-400:])
sm.big_screen_size = real_size

print("\n".join(res))
