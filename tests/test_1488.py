"""14.8.8 checks: NAS write test (Sync all stops once, Status says so); crash hint once; 'save suddenly much bigger'
warning; a restore that would not fit is refused; upgrade --check installs nothing; testrules suggests Exclude
patterns; space --versions; playtime --days; search, devices, pinned, idle, drill; RomM.json kept in Backups/RomM when
links change; RomM age note; romm link --all "<words>" filter; every command answers -h."""
import argparse, builtins, contextlib, io, json, logging, os, re, shutil, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh
from pathlib import Path
from datetime import datetime, timedelta
progdir, work = sys.argv[1], sys.argv[2]
fresh(work)
res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {str(detail)[:400]}")
fwd = lambda p: str(p).replace(chr(92), "/")
nas = Path(work) / "nas"; nas.mkdir()
local = Path(work) / "local"; local.mkdir()
d = Path(work) / "PC"; shutil.copytree(progdir, d)
saves = Path(work) / "saves"
big = saves / "Big"; big.mkdir(parents=True); (big / "save.dat").write_bytes(b"x" * 70000)
messy = saves / "Messy"; (messy / "Screenshots").mkdir(parents=True)
(messy / "save.dat").write_bytes(b"s"); (messy / "debug.log").write_bytes(b"l" * 100); (messy / "Screenshots" / "shot.png").write_bytes(b"p")
games = [{"Name": "Big Game", "Source": fwd(big)}, {"Name": "Messy Game", "Source": fwd(messy)},
         {"Name": "Code Game", "Source": fwd(saves / "0100ABCD00000000")}]
st = {"BackupRoots": {"Windows": fwd(nas)}, "FallbackRoots": {"Windows": fwd(local)}, "DeviceNames": {"Windows": "PC"},
      "SharedConfig": False}
(d / "Games.json").write_text(json.dumps({"Settings": st, "Games": games}, indent=4))
sm = load(d, "t1488"); quiet(sm)
assert str(sm.SCRIPT_DIR).startswith(str(Path(work)))
for game in games:
    assert os.path.abspath(game["Source"]).startswith(os.path.abspath(work))
sm.launched_by_steam = lambda: False
conf = lambda: sm.expand_games(sm.load_config(), "Windows")
NS = argparse.Namespace

def capture(func, *a, answers=()):
    it = iter(answers); builtins.input = lambda p="": next(it)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = func(*a)
    return code, buf.getvalue()

class Catch(logging.Handler):
    def __init__(self): super().__init__(); self.lines = []
    def emit(self, record): self.lines.append(record.getMessage())

report("1 version 14.8.8 or newer", sm.version_key(sm.__version__) >= sm.version_key("14.8.8"), sm.__version__)

# 2 NAS write test
report("2a writable folder", sm.nas_writable(nas) and not list(nas.glob(".gsm-write-test-*")))
report("2b missing folder not writable", not sm.nas_writable(Path(work) / "nope"))
real_writable = sm.nas_writable
sm.nas_writable = lambda p: False
catch = Catch()
original_setup = sm.setup_logging
sm.setup_logging = lambda *a, **k: (original_setup(*a, **k), sm.log.addHandler(catch))[0]
code, out = capture(sm.cmd_syncall, NS(preview=False, only="", skip="", yes=True), conf(), "Windows")
report("2c Sync all stops once on a read-only NAS", code == 1 and any("cannot be written" in l for l in catch.lines), catch.lines[-3:])
code, out = capture(sm.cmd_status, NS(problems=True), conf(), "Windows")
report("2d Status no longer makes the slow write test (14.8.10; Sync all does)", "CANNOT BE WRITTEN" not in out, out[:500])
sm.nas_writable = real_writable
sm.setup_logging = original_setup
quiet(sm)

# 3 crash hint once
(d / "Logs").mkdir(exist_ok=True); (d / "Logs" / "crash.log").write_text("boom")
code1, out1 = capture(sm.crash_hint); code2, out2 = capture(sm.crash_hint)
report("3 crash hint once", code1 is True and "crash.log" in out1 and code2 is False and out2 == "", (out1, out2))

# 4 save suddenly much bigger
catch = Catch(); sm.log.addHandler(catch)
sm.backup_game(conf()["Games"][0], st, "Windows", nas, "PC", False)
(big / "dump.bin").write_bytes(b"\0" * (55 * 1024 * 1024))
sm.backup_game(conf()["Games"][0], st, "Windows", nas, "PC", False)
report("4 grew warning", any("suddenly much bigger" in l for l in catch.lines), catch.lines[-4:])
(big / "dump.bin").unlink()
sm.log.removeHandler(catch)

# 5 restore that would not fit
dest = saves / "Dest"; dest.mkdir()
source_file = saves / "restore.sav"; source_file.write_bytes(b"r" * 1000)
real_usage = sm.shutil.disk_usage
sm.shutil.disk_usage = lambda p: real_usage(p)._replace(free=10)
try:
    code, out = capture(sm.apply_restore, games[0], st, "Windows", "PC", sm.SaveSet([("", dest)]),
                        {"restore.sav": source_file}, {}, [{"action": "ADD", "file": "restore.sav"}], False)
finally:
    sm.shutil.disk_usage = real_usage
report("5 restore refused when it would not fit", code is None and "Not enough room" in out and not (dest / "restore.sav").exists(), out)

# 6 upgrade --check
newer = Path(work) / "newer"; shutil.copytree(d, newer, ignore=shutil.ignore_patterns("Games.json", "State", "Logs", "Backups"))
text = (newer / "savemanager.py").read_text(encoding="utf-8").replace(f'__version__ = "{sm.__version__}"', '__version__ = "99.0.0"')
(newer / "savemanager.py").write_text(text, encoding="utf-8")
code, out = capture(sm.cmd_upgrade, NS(source=str(newer), rollback=False, check=True), conf(), "Windows")
report("6 upgrade --check installs nothing", code == 0 and "nothing was installed" in out
       and f'__version__ = "{sm.__version__}"' in (d / "savemanager.py").read_text(encoding="utf-8"), out[-300:])

# 7 testrules suggestions
code, out = capture(sm.cmd_testrules, NS(game="Messy Game", include=None, exclude=None), conf(), "Windows")
report("7 Exclude suggestions", "look like logs" in out and '"*.log"' in out and "shot.png" in out and "save.dat" not in out.split("look like")[1], out)

# 8 space --versions
code, out = capture(sm.cmd_space, NS(local=False, top=5, versions=True), conf(), "Windows")
report("8 space --versions", "biggest versions" in out and "Big Game  /" in out, out[-400:])

# 9 playtime --days
now = datetime.now()
sm.playtime_file("PC").parent.mkdir(parents=True, exist_ok=True)
sm.playtime_file("PC").write_text(json.dumps({"Big Game": {"seconds": 7200, "last": now.isoformat(), "sessions": [
    [(now - timedelta(days=40)).isoformat(timespec="seconds"), 3600], [(now - timedelta(days=2)).isoformat(timespec="seconds"), 1800]]}}))
code, out = capture(sm.cmd_playtime, NS(game=None, days=7), conf(), "Windows")
report("9 playtime --days counts only the period", "last 7 day(s): " + sm.human_duration(1800) in out
       and sm.human_duration(1800) + "  Big Game" in out.replace(" " * 3, " ").replace(" " * 2, "  ") or
       ("last 7 day(s): " + sm.human_duration(1800) in out and sm.human_duration(5400) not in out), out)

# 10 search
code, out = capture(sm.cmd_search, NS(text="0100abcd"), conf(), "Windows")
report("10a search finds a code in a path", "Game: Code Game" in out, out)
code, out = capture(sm.cmd_search, NS(text="big"), conf(), "Windows")
report("10b search finds name and backup folder", "Game: Big Game" in out and "NAS backup folder: Big Game" in out, out)

# 11 devices
other = sm.nas_dir(nas, sm.NAS_SETTINGS) / "Deck"; other.mkdir(parents=True)
(other / "version.json").write_text(json.dumps({"version": "14.8.6", "platform": "SteamDeck", "when": now.isoformat()}))
st_two = dict(st, DeviceNames={"Windows": "PC", "SteamDeck": "Deck"})
code, out = capture(sm.cmd_devices, NS(), {"Settings": st_two, "Games": []}, "Windows")
report("11 devices", "Deck: 14.8.6" in out and "older" in out and "PC: " in out.split("Last backup")[1], out)

# 12 pinned / 13 idle
versions = sm.game_dir(nas, "Big Game") / "Versions"
first = sorted(v for v in versions.iterdir() if v.is_dir())[0]
(first / sm.PIN_FILE).write_text("before the boss", encoding="utf-8")
code, out = capture(sm.cmd_pinned, NS(), conf(), "Windows")
report("12 pinned", "Big Game  /  " + first.name in out and "before the boss" in out, out)
old_dir = nas / "Old Game"; (old_dir / "Current").mkdir(parents=True)
sm.write_json_atomic(old_dir / "meta.json", {"game": "Old Game", "last_backup": "2024-01-01T10:00:00"})
code, out = capture(sm.cmd_idle, NS(days=365), conf(), "Windows")
report("13 idle", "2024-01-01  Old Game" in out and "Big Game" not in out, out)

# 14 drill
code, out = capture(sm.cmd_drill, NS(game="Big Game", count=1), conf(), "Windows")
report("14a drill passes on a good copy", code == 0 and "PASS  Big Game" in out, out)
current = sm.game_dir(nas, "Big Game") / "Current" / "save.dat"
keep = current.read_bytes(); current.write_bytes(b"damaged")
code, out = capture(sm.cmd_drill, NS(game="Big Game", count=1), conf(), "Windows")
report("14b drill fails on a damaged copy", code == 1 and "FAIL  Big Game" in out, out)
current.write_bytes(keep)

# 15-17 RomM
sys.path.insert(0, str(d)); import romm
romm.save(sm, {"address": "a", "token": "t", "links": {}, "base": {}})
romm.save(sm, {"address": "a", "token": "t", "links": {"Big Game": {"rom_id": 1}}, "base": {}})
romm.save(sm, {"address": "a", "token": "t", "links": {"Big Game": {"rom_id": 1}}, "base": {"Big Game": "x"}})
copies = sorted((d / "Backups" / "RomM").glob("RomM.json.bak-*")) if (d / "Backups" / "RomM").is_dir() else []
report("15 RomM.json kept once when links change (not for a base change)", len(copies) == 1
       and json.loads(copies[0].read_text())["links"] == {}, copies)
local_file = saves / "card.mcd"; local_file.write_bytes(b"c")
note = romm.age_note("download", {"path": local_file, "remote": {"updated_at": (now - timedelta(days=3)).isoformat() + "Z"}})
report("16 age note warns when the file here is newer", "RomM copy" in note and "day(s) newer" in note, note)
seen = []
real_payload = romm.save_payload
romm.save_payload = lambda sm_, game, *a, **k: (seen.append(game["Name"]), (None, "x"))[1]
code, out = capture(romm.link_all, sm, None, romm.load(sm), conf(), st, "Windows", "messy")
romm.save_payload = real_payload
report("17 link --all filter", seen == ["Messy Game"], seen)

# 18 every command answers -h
top = subprocess.run([sys.executable, "-B", "-I", str(d / "savemanager.py"), "-h"], capture_output=True, text=True,
                     timeout=60, stdin=subprocess.DEVNULL, cwd=str(d))
found = re.search(r"\{([a-z0-9,_-]+)\}", top.stdout)
commands = found.group(1).split(",") if found else []
bad = []
def help_here(command):
    """16.0: in this process, as argparse answers -h before anything is loaded (a program started for each command took most of this file's time)."""
    text, real = io.StringIO(), sys.argv
    sys.argv = [str(d / "savemanager.py"), command, "-h"]
    try:
        with contextlib.redirect_stdout(text): sm.run()
    except SystemExit as end: return end.code or 0, text.getvalue()
    except Exception as error: return repr(error), text.getvalue()      # a "%" in a help text
    finally: sys.argv = real
    return "it went on after -h", text.getvalue()
def help_apart(command):
    run = subprocess.run([sys.executable, "-B", "-I", str(d / "savemanager.py"), command, "-h"], capture_output=True,
                         text=True, timeout=60, stdin=subprocess.DEVNULL, cwd=str(d))
    return run.returncode, run.stdout
for command in commands:
    code, text = (help_apart if command == commands[0] else help_here)(command)
    if code != 0 or "usage" not in text or command not in text:
        bad.append(command)
report("18 every command answers -h", len(commands) > 40 and not bad, (len(commands), bad))

print("\n".join(res))
