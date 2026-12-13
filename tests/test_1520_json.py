"""15.2.0 checks (TODO 168): 'status --json' prints one JSON object and nothing else, with the facts of the Status screen (a waiting
upload, the NAS out of reach); with --problems its exit code says whether anything needs you; plain 'status' is unchanged."""
import json, os, shutil, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work)
res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {' / '.join(str(detail).split(chr(10)))[-500:]}")
fwd = lambda p: str(p).replace(chr(92), "/")
w = Path(work).resolve(); d = w / "PC"; shutil.copytree(progdir, d); local, src = w / "local", w / "save"; local.mkdir(); src.mkdir(); (src / "s").write_text("x")
osname = "Windows" if sys.platform.startswith("win") else "Linux"
(d / "Games.json").write_text(json.dumps({"Settings": {"BackupRoots": {osname: fwd(w / "nas-not-there")}, "FallbackRoots": {osname: fwd(local)}, "DeviceNames": {osname: "PC"}, "SharedConfig": False},
                                          "Games": [{"Name": "One", "Source": fwd(src), "SourceLinux": fwd(src)}]}))
sm = load(d, "t1520s"); quiet(sm)
import contextlib, io
with contextlib.redirect_stdout(io.StringIO()): sm.backup_game(sm.load_config()["Games"][0], sm.load_config()["Settings"], osname, local, "PC", False, True)
def run(*words):
    r = subprocess.run([sys.executable, "-B", "-I", str(d / "savemanager.py"), "--os", osname, "status", *words], capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL, cwd=str(d))
    return r.returncode, r.stdout, r.stderr
c, out, err = run("--json")
try: facts = json.loads(out)
except ValueError: facts = None
report("1 only JSON is printed", facts is not None and c == 0, (c, out[:300], err[-300:]))
facts = facts or {}
report("2 the facts of the screen are in it", facts.get("version") == sm.__version__ and facts.get("device") == "PC" and facts.get("nas", {}).get("reachable") is False
       and facts.get("waiting_uploads") == ["One"] and facts.get("problems", 0) >= 2 and facts.get("needs_you") == [], facts)
c2, _, _ = run("--json", "--problems"); report("3 with --problems the exit code says that something needs you", c2 == 1, c2)
c3, text, _ = run(); report("4 plain status is the screen as before", c3 == 0 and "Local backups waiting to upload (1)" in text and "{" not in text, text[-400:])
print("\n".join(res))
# 15.2.0 (TODO 206): Status from the menu offers to send the waiting backup; Enter leaves it
(w / "nas-not-there").mkdir(); asked, synced = [], []
sm.ask = lambda prompt="": (asked.append(prompt), answer[0])[1]
real_sync = sm.cmd_sync; sm.cmd_sync = lambda *a: synced.append(1) or 0
for answer in ([""], ["y"]):
    with contextlib.redirect_stdout(io.StringIO()): sm.cmd_status(sm.argparse.Namespace(fix=True), sm.expand_games(sm.load_config(), osname), osname)
with contextlib.redirect_stdout(io.StringIO()): sm.cmd_status(sm.argparse.Namespace(), sm.expand_games(sm.load_config(), osname), osname)
print(f"{'PASS' if len(asked) == 2 and 'Send the 1 waiting' in asked[0] and synced == [1] else 'FAIL'} 5 Status from the menu offers to send the waiting backup; Enter leaves it; the command asks nothing {asked} {synced}")
