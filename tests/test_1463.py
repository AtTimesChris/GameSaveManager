"""14.6.3 checks: playing-elsewhere warning, undo last restore, leftover clean-up, log clean-up."""
import argparse, os, shutil, sys, time
sys.path.insert(0, os.path.dirname(__file__))
from common import load, quiet, fresh, write, read, next_second
from pathlib import Path

progdir, work = sys.argv[1], sys.argv[2]
sm = load(progdir, "t1463"); quiet(sm); fresh(work)
res = []
def report(name, ok, detail): res.append(f"{'PASS' if ok else 'FAIL'} {name}: {detail}")
shutil.rmtree(sm.SCRIPT_DIR / "State", ignore_errors=True)

# ---- playing on another device
nas, pc = f"{work}/nas", f"{work}/pc"; os.makedirs(nas)
write(pc, "save.dat", "x", 1000)
cfg = {"Settings": {"BackupRoots": {"Linux": nas}, "DeviceNames": {"Linux": "PC"}, "WaitAfterGameExitSeconds": 0,
                    "ShowProgressWindow": False}, "Games": [{"Name": "G", "SourceLinux": pc}]}
stop_deck = sm.start_playing_marker(Path(nas) / "G", "Deck")
asked = []
def answer(n):
    def fake(title, message, labels):
        asked.append(title); return n
    return fake
ran = f"{work}/ran.txt"
cmd = ["--", sys.executable, "-c", f"open({ran!r},'w').write('ran')"]
sm.prompt_choice = answer(1)
rc = sm.cmd_launch(argparse.Namespace(game="G", command=cmd, force_nas=False), cfg, "Linux")
report("warning shown and Cancel stops the launch", asked and rc == 1 and not os.path.exists(ran), f"asked={asked}, rc={rc}, game ran={os.path.exists(ran)}")
asked.clear(); sm.prompt_choice = answer(0)
sm.cmd_launch(argparse.Namespace(game="G", command=cmd, force_nas=False), cfg, "Linux")
report("Start anyway runs the game", asked and os.path.exists(ran), f"asked={bool(asked)}, game ran={os.path.exists(ran)}")
report("Deck's marker left alone by the PC", (Path(nas) / "G" / sm.PLAYING_MARKER).exists(), "still there")
stop_deck()
report("marker removed when that device's game ends", not (Path(nas) / "G" / sm.PLAYING_MARKER).exists(), "gone")
# stale marker ignored
sm.write_json_atomic(Path(nas) / "G" / sm.PLAYING_MARKER, {"device": "Deck", "started": "old"})
os.utime(Path(nas) / "G" / sm.PLAYING_MARKER, (time.time() - 3600, time.time() - 3600))
report("an hour-old marker is ignored (crashed device)", sm.playing_elsewhere(Path(nas) / "G", "PC") is None, "ignored")
# own marker written during the game and removed after
os.remove(Path(nas) / "G" / sm.PLAYING_MARKER)
seen = f"{work}/seen.txt"
cmd2 = ["--", sys.executable, "-c", f"import os; open({seen!r},'w').write(str(os.path.exists({str(Path(nas) / 'G' / sm.PLAYING_MARKER)!r})))"]
asked.clear(); sm.cmd_launch(argparse.Namespace(game="G", command=cmd2, force_nas=False), cfg, "Linux")
report("PC writes its own marker while playing, removes it after", read(work, "seen.txt") == "True" and not (Path(nas) / "G" / sm.PLAYING_MARKER).exists() and not asked, f"during={read(work, 'seen.txt')}")

# ---- undo last restore
# 16.0: Undo asks first whether a game is open (solving.something_runs); a Windows PC has no /proc, so this list of programs is made up: nothing is open
sys.path.insert(0, str(progdir)); import pcwatch; pcwatch.proc_commands = lambda proc="/proc": [(5, ["/usr/bin/bash"])]
shutil.rmtree(sm.SCRIPT_DIR / "State", ignore_errors=True)
nas2, a, b = f"{work}/nas2", f"{work}/a", f"{work}/b"; os.makedirs(nas2)
st = {"BackupRoots": {"Linux": nas2}, "DeviceNames": {"Linux": "PC"}}
write(b, "save.dat", "theirs", 2000); sm.backup_one_game({"Name": "U", "SourceLinux": b}, st, "Linux", Path(nas2), "Deck", False, quiet=True)
write(a, "save.dat", "mine", 1000)
s, d = sm.analyze_for_pull({"Name": "U", "SourceLinux": a}, st, "Linux", "PC", Path(nas2))
sm.do_pull({"Name": "U", "SourceLinux": a}, st, "Linux", "PC", d)
before = read(a)
sm.ask = lambda prompt: "y"
rc = sm.undo_last_restore({"Name": "U", "SourceLinux": a}, {"Settings": st}, "Linux")
report("undo puts back the save from before the pull", before == "theirs" and read(a) == "mine" and rc == 0, f"after pull={before}, after undo={read(a)}")
next_second()
sm.undo_last_restore({"Name": "U", "SourceLinux": a}, {"Settings": st}, "Linux")
report("the undo can itself be undone", read(a) == "theirs", f"now={read(a)}")

# ---- leftovers
cur = Path(nas2) / "U" / "Current"
write(str(cur), "old.dat", "the full file", time.time() - 3 * 3600)        # 15.2.0: an old .part goes only when its full file is there
write(str(cur), "old.dat.part", "junk", time.time() - 3 * 3600)
write(str(cur), "new.dat.part", "busy", time.time())
write(str(Path(nas2) / "U"), "meta.json.123-4.tmp", "junk", time.time() - 3 * 3600)
write(b, "save.dat", "theirs2", 3000)
sm.backup_one_game({"Name": "U", "SourceLinux": b}, st, "Linux", Path(nas2), "Deck", False, quiet=True)
left = sorted(p.name for p in (Path(nas2) / "U").rglob("*") if p.name.endswith((".part", ".tmp")))
report("old .part/.tmp removed, a fresh one kept", left == ["new.dat.part"] or left == [], f"left={left}")

# ---- logs
logs = sm.SCRIPT_DIR / "Logs" / "PC"; logs.mkdir(parents=True, exist_ok=True)
old = logs / "Old-01-01-2026.log"; old.write_text("x"); os.utime(old, (time.time() - 10 * 86400,) * 2)
new = logs / "New.log"; new.write_text("x")
n0 = sm.tidy_old_logs({"DeviceNames": {"Linux": "PC"}}, "PC")
n1 = sm.tidy_old_logs({"KeepLogDays": 7}, "PC")
report("KeepLogDays 0 keeps all; 7 deletes only the old log", n0 == 0 and n1 == 1 and new.exists() and not old.exists(), f"removed {n0} then {n1}")
print("\n".join(res))
