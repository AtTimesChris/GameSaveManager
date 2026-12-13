"""15.2.0 checks (TODO 260-262): Games.json, SwitchTitles.json and copies of saves are written through a temporary file that is
forced to disk (no half file, no temporary file left behind); a restore waits while another program holds the backup turn and
goes on when it is free."""
import json, os, shutil, subprocess, sys, threading, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work)
res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {' / '.join(str(detail).split(chr(10)))[-400:]}")
w = Path(work).resolve(); d = w / "PC"; shutil.copytree(progdir, d)
(d / "Games.json").write_text(json.dumps({"Settings": {"SharedConfig": False}, "Games": []}))
sm = load(d, "t1520sf"); quiet(sm)
assert str(sm.CONFIG_PATH).lower().startswith(str(w).lower()) and str(sm.SWITCH_TITLES_FILE).lower().startswith(str(w).lower())
synced = []
real_fsync = os.fsync
def counting(fd): synced.append(fd); return real_fsync(fd)
sm.os.fsync = counting
sm.edit_games_json(lambda data: data["Settings"].update(X=1)); a = len(synced)
sm.write_switch_titles({"0100": {"Name": "Made Up"}}); b = len(synced)
src = w / "src.bin"; src.write_bytes(b"x" * 1000); sm.copy_atomic(src, w / "out" / "dst.bin"); c = len(synced)
sm.os.fsync = real_fsync
left = [p.name for p in w.rglob("*") if p.name.endswith((".tmp", ".part"))]
report("1 Games.json, SwitchTitles.json and a copied save are each forced to disk once", (a, b - a, c - b) == (1, 1, 1)
       and json.loads((d / "Games.json").read_text())["Settings"]["X"] == 1 and json.loads(sm.SWITCH_TITLES_FILE.read_text())["0100"]["Name"] == "Made Up"
       and (w / "out" / "dst.bin").read_bytes() == src.read_bytes(), (a, b, c))
report("2 no temporary file is left", left == [], left)
other = subprocess.Popen([sys.executable, "-B", "-I", "-c", f"import sys; sys.path.insert(0, {str(d)!r}); import savemanager as s\nwith s.save_turn('backup'): print('on', flush=True); sys.stdin.read()"],
                         stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
other.stdout.readline(); ran = []
real = sm.apply_restore.__wrapped__
worker = threading.Thread(target=lambda: ran.append(sm.in_turn(lambda *a: time.monotonic())("game"))); start = time.monotonic(); worker.start()
time.sleep(1.5); waiting = not ran; other.stdin.close(); other.wait(20); worker.join(30)
report("3 a restore waits while another program backs up, then goes on", waiting and ran and ran[0] - start >= 1.4 and hasattr(sm.apply_restore, "__wrapped__") and hasattr(sm.post_game_backup, "__wrapped__"), (waiting, ran))
print("\n".join(res))
