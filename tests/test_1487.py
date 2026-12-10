"""14.8.7 checks: Status lists games that share a save folder and saves that were never backed up; 'folders' reports
unused and empty backup folders without deleting anything; 'log' shows the problem lines of the program log; the last
automatic RomM sync is recorded and shown; 'romm unlink --gone' unlinks only GONE HERE saves after a yes; the Settings
list keeps its order; an old Python gets one clear line."""
import argparse, builtins, contextlib, io, json, os, shutil, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh
from pathlib import Path
from datetime import datetime
progdir, work = sys.argv[1], sys.argv[2]
fresh(work)
res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {str(detail)[:420]}")
fwd = lambda p: str(p).replace(chr(92), "/")
nas = Path(work) / "nas"; nas.mkdir()
local = Path(work) / "local"; local.mkdir()
d = Path(work) / "PC"; shutil.copytree(progdir, d)
saves = Path(work) / "saves"
outer = saves / "Outer"; (outer / "Inner").mkdir(parents=True)
(outer / "o.sav").write_bytes(b"outer"); (outer / "Inner" / "i.sav").write_bytes(b"inner")
picky = saves / "Outer"                        # same folder, but it picks its files with Include: not reported
lone = saves / "Lone"; lone.mkdir(); (lone / "l.sav").write_bytes(b"lone")
empty = saves / "Empty"; empty.mkdir()
games = [{"Name": "Outer Game", "Source": fwd(outer)}, {"Name": "Inner Game", "Source": fwd(outer / "Inner")},
         {"Name": "Twin Game", "Source": fwd(outer)}, {"Name": "Picky Game", "Source": fwd(picky), "Include": ["*.cfg"]},
         {"Name": "Lone Game", "Source": fwd(lone)}, {"Name": "Empty Game", "Source": fwd(empty)}]
st = {"BackupRoots": {"Windows": fwd(nas)}, "FallbackRoots": {"Windows": fwd(local)}, "DeviceNames": {"Windows": "PC"},
      "SharedConfig": False}
(d / "Games.json").write_text(json.dumps({"Settings": st, "Games": games}, indent=4))
sm = load(d, "t1487"); quiet(sm)
assert str(sm.SCRIPT_DIR).startswith(str(Path(work)))
for game in games:
    assert os.path.abspath(game["Source"]).startswith(os.path.abspath(work))
sm.launched_by_steam = lambda: False
conf = lambda: sm.expand_games(sm.load_config(), "Windows")

def capture(func, *a, answers=()):
    it = iter(answers); builtins.input = lambda p="": next(it)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = func(*a)
    return code, buf.getvalue()

report("1 version 14.8.7 or newer", sm.version_key(sm.__version__) >= sm.version_key("14.8.7"), sm.__version__)

# 2 games sharing a folder
found = sm.overlapping_saves(conf()["Games"], st, "Windows")
text = " | ".join(found)
report("2a inner folder reported", any('"Inner Game" is inside the save folder of' in f for f in found), text)
report("2b same folder reported", any("Twin Game" in f and "same folder" in f for f in found), text)
report("2c Include game and separate games left out", "Picky" not in text and "Lone" not in text and "Empty" not in text, text)

# 3 never backed up
names = sm.never_backed_up(conf()["Games"], st, "Windows", set(), [nas])
report("3a saves with files listed", {"Outer Game", "Lone Game"} <= set(names), names)
report("3b empty save folder and Include with no match not listed", "Empty Game" not in names and "Picky Game" not in names, names)
lone_dir = sm.game_dir(nas, "Lone Game"); lone_dir.mkdir(parents=True)
sm.write_json_atomic(lone_dir / "meta.json", {"game": "Lone Game", "last_backup": datetime.now().isoformat()})
(lone_dir / "Current").mkdir(); (lone_dir / "Current" / "l.sav").write_bytes(b"lone")

# 4 Status shows both and counts them as problems
code, out = capture(sm.cmd_status, argparse.Namespace(problems=True), conf(), "Windows")
report("4a Status lists the shared folder", "share a save folder" in out and "Inner Game" in out, out[-900:])
report("4b Status lists never backed up, not the backed-up one",
       "never backed up" in out and "- Outer Game" in out and "- Lone Game" not in out, out[-900:])
report("4c problems exit code 1", code == 1, code)
report("4d NAS answer time shown", "NAS answer time:" in out and " ms" in out, out[:600])
report("4e answer time of a missing folder is None", sm.nas_answer_ms(Path(work) / "no such folder") is None)

# 5 folders report: unused and empty, nothing deleted
(nas / "Old Removed Game" / "Current").mkdir(parents=True)
(nas / "Old Removed Game" / "Current" / "x.sav").write_bytes(b"x")
empty_dir = sm.game_dir(nas, "Empty Game"); (empty_dir / "Current").mkdir(parents=True)
(nas / "_GameSaveManager").mkdir()
code, out = capture(sm.cmd_folders, argparse.Namespace(), conf(), "Windows")
report("5a unused folder listed", "- Old Removed Game" in out, out)
report("5b empty Current listed", "Empty Game  (empty Current" in out, out)
report("5c backed-up game and program folder not listed", "- Lone Game" not in out and "_GameSaveManager" not in out, out)
report("5d nothing deleted", (nas / "Old Removed Game" / "Current" / "x.sav").is_file() and (empty_dir / "Current").is_dir())

# 6 log command
logdir = d / "Logs" / "PC"; logdir.mkdir(parents=True, exist_ok=True)
logfile = logdir / f"Program-{datetime.now():%Y-%m}.log"
logfile.write_text("09-12-2026 10:00:00  INFO    START v14.8.7\n09-12-2026 10:00:01  WARNING SCREEN upload failed\n"
                   "09-12-2026 10:00:02  INFO    something fine\n", encoding="utf-8")
sm.plog.handlers.clear()
code, out = capture(sm.cmd_log, argparse.Namespace(all=False, count=30), conf(), "Windows")
report("6a problem lines only", "upload failed" in out and "something fine" not in out, out)
code, out = capture(sm.cmd_log, argparse.Namespace(all=True, count=2), conf(), "Windows")
report("6b --all and --count", "something fine" in out and "START" not in out, out)

# 7 automatic RomM sync recorded and shown
sys.path.insert(0, str(d)); import romm
(d / "RomM.json").write_text(json.dumps({"address": "http://127.0.0.1:9", "token": "t", "base": {}, "links": {}}))
original = romm.auto_sync
romm.auto_sync = lambda *a, **k: "1 sent"
st_on = dict(st, RommAutoSync=True)
result = sm.romm_auto_sync(st_on, "Windows", [], "after Sync all")
record = json.loads(sm.romm_auto_file().read_text()) if sm.romm_auto_file().is_file() else {}
report("7a result recorded", result == "1 sent" and record.get("result") == "1 sent" and record.get("at") == "after Sync all", record)
config = conf(); config["Settings"]["RommAutoSync"] = True
code, out = capture(sm.cmd_status, argparse.Namespace(problems=False), config, "Windows")
report("7b Status shows the last run", "RomM automatic sync (on): last ran" in out and "1 sent" in out, out[-400:])
sm.romm_auto_file().unlink()
romm.auto_sync = lambda *a, **k: None
sm.romm_auto_sync(st, "Windows", [], "x")
report("7c off: nothing recorded", not sm.romm_auto_file().exists())
romm.auto_sync = original

# 8 romm unlink --gone
data = {"address": "http://127.0.0.1:9", "token": "t", "base": {"Lone Game": "a", "Outer Game": "b"},
        "links": {"Lone Game": {"rom_id": 1, "rom_name": "Lone"}, "Outer Game": {"rom_id": 2, "rom_name": "Outer"}}}
romm.save(sm, data)
original_plan = romm.plan_one
romm.plan_one = lambda sm_, api, data_, game, s, p: (("gone", "gone", {}) if game["Name"] == "Lone Game" else ("same", "", {"local": "b"}))
by_name = {g["Name"]: g for g in conf()["Games"]}
code, out = capture(romm.unlink_gone, sm, None, romm.load(sm), by_name, st, "Windows", answers=["n"])
report("8a no: nothing unlinked", code == 1 and "Lone Game" in romm.load(sm)["links"], out)
code, out = capture(romm.unlink_gone, sm, None, romm.load(sm), by_name, st, "Windows", answers=["y"])
after = romm.load(sm)
report("8b yes: only the GONE HERE save unlinked", code == 0 and "Lone Game" not in after["links"]
       and "Outer Game" in after["links"] and "Lone Game" not in after["base"], (out, after["links"]))
code, out = capture(romm.unlink_gone, sm, None, romm.load(sm), by_name, st, "Windows")
report("8c nothing gone: nothing asked", code == 0 and "No linked save is GONE HERE" in out, out)
romm.plan_one = original_plan

# 9 Settings list keeps its order (append new items at the end, never insert)
expected = ["BackupIntervalMinutes", "VersionCount", "VersionThinAfterDays", "NasPushSeconds", "SlowNasSeconds",
            "NasReachableSeconds", "ConflictPolicy", "WaitAfterGameExitSeconds", "ShowProgressWindow", "StaleBackupDays",
            "DeviceNames", "BackupRoots", "FallbackRoots", "ProgressAfterSeconds", "KeepLogDays", "PlayingWarning",
            "HolidayMode", "SharedConfig", "RommAutoSync"]
keys = [item[2] or item[1] for item in sm.SETTING_ITEMS]
report("9 Settings order kept", keys[:len(expected)] == expected, keys)

# 10 an old Python gets one line
real = sm.sys.version_info
try:
    sm.sys.version_info = (3, 6, 0)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        try:
            sm.main(); exit_code = None
        except SystemExit as stop:
            exit_code = stop.code
finally:
    sm.sys.version_info = real
report("10 old Python: clear message, exit 1", exit_code == 1 and "needs Python 3.8 or newer" in buf.getvalue(), buf.getvalue())

# 12 version.json goes to _GameSaveManager/settings when the program folders are together
(nas / "_GameSaveManager" / "shared").mkdir(parents=True, exist_ok=True)
(nas / "_GameSaveManager" / "settings").mkdir(parents=True, exist_ok=True)
st_shared = dict(st, SharedConfig=True)
folder = sm.shared_folder(st_shared, "Windows")
sm.share_settings(st_shared, "Windows", quiet=True)
right = nas / "_GameSaveManager" / "settings" / "PC" / "version.json"
wrong = nas / "_GameSaveManager" / "_GameSaveManager settings"
report("12 version.json in _GameSaveManager/settings, no extra folder", folder == nas / "_GameSaveManager" / "shared"
       and right.is_file() and not wrong.exists(), (folder, right.is_file(), wrong.exists()))

# 11 the new commands answer -h
for command in ("folders", "log"):
    run = subprocess.run([sys.executable, "-B", "-I", str(d / "savemanager.py"), command, "-h"], capture_output=True,
                         text=True, timeout=60, stdin=subprocess.DEVNULL, cwd=str(d))
    report(f"11 {command} -h", run.returncode == 0 and "usage" in run.stdout, run.stdout[-200:] + run.stderr[-300:])

print("\n".join(res))
