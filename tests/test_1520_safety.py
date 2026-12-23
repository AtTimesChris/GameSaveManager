"""15.2.0 checks (TODO 260-262): Games.json, SwitchTitles.json and copies of saves are written through a temporary file that is
forced to disk (no half file, no temporary file left behind); a restore waits while another program holds the backup turn and
goes on when it is free."""
import json, os, shutil, subprocess, sys, threading, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); os.environ["GSM_TEST_FSYNC"] = "1"      # 16.0: the other tests write without it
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
save = w / "save"; save.mkdir(); (save / "slot00.part").write_text("the game's own"); (save / "slot01" ).write_text("x"); (save / ("slot02" + sm.COPY_TEMP)).write_text("half")
found = sorted(sm.list_files(save, [], []))
report("4 half a copy of ours is not part of the save; a game's own .part file is", found == ["slot00.part", "slot01"], found)
bk = w / "backup" / "Zelda" / "Current"; bk.mkdir(parents=True); old = time.time() - 3 * 3600
for name in ("slot00.part", "notes.tmp", "a.sav", "a.sav.part", "b.sav" + sm.COPY_TEMP, "meta.json.123-456.tmp", "c.sav" + sm.COPY_TEMP):
    (bk / name).write_text("x"); os.utime(bk / name, (old, old) if name != "c.sav" + sm.COPY_TEMP else (time.time(), time.time()))
removed = sm.remove_leftovers(bk.parent); kept = sorted(p.name for p in bk.iterdir())
report("5 the clean-up keeps a game's own .part / .tmp files and removes only old temporary files of the program", removed == 3 and kept == sorted(["slot00.part", "notes.tmp", "a.sav", "c.sav" + sm.COPY_TEMP]), (removed, kept))
code = f"import sys; sys.path.insert(0, {str(d)!r}); import savemanager as s\ns.edit_games_json(lambda data: data['Settings'].setdefault('Seen', []).append(sys.argv[1]))"
runs = [subprocess.Popen([sys.executable, "-B", "-I", "-c", code, str(n)]) for n in range(4)]
[r.wait(60) for r in runs]; seen = sorted(json.loads((d / "Games.json").read_text())["Settings"].get("Seen", []))
report("6 four programs change Games.json at the same moment: no change is lost", seen == ["0", "1", "2", "3"], seen)
print("\n".join(res))
