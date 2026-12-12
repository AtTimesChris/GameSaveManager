"""15.0.0 checks: emulator and recomp folders of one game are kept in step (instep.py): only the copy that changed wins, old
copies are kept, a choice when two changed / never the same / a new game, nothing while a program is open, single files, one
folder per title, another device's fetch and a recomp's game reach the rest; off when switched off."""
import argparse, contextlib, io, json, os, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work)
res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {' / '.join(str(detail).split(chr(10)))[:500]}")
fwd = lambda p: str(p).replace(chr(92), "/")
w = Path(work); nas, local = w / "nas", w / "local"; nas.mkdir(); local.mkdir()
d = w / "PC"; shutil.copytree(progdir, d)
T, A = 1_700_000_000, "0100AAAAAAAAA000"
prof, other, recomp = w / "lichii" / "prof", w / "ryu" / "prof", w / "recomp" / "save"
def put(folder, files, when):
    for name, text in files.items():
        f = Path(folder) / name; f.parent.mkdir(parents=True, exist_ok=True); f.write_text(text); os.utime(f, (when, when))
big = "progress " * 20
put(prof / A, {"slot0/main": big + "1", "meta": "index one"}, T); put(other / A, {"slot0/main": big + "1", "meta": "index one"}, T)
put(prof / A, {"ExtraData0": "emulator's own"}, T); recomp.mkdir(parents=True)
put(w / "citra" / "0001" / "data", {"save.bin": "citra save"}, T); (w / "azahar" / "0002" / "data").mkdir(parents=True); put(w / "azahar" / "0002" / "data", {"g.bin": "azahar save"}, T)
put(w / "citra" / "skipme", {"x": "left alone"}, T)
(w / "ra").mkdir(); (w / "tmc").mkdir(); (w / "ra" / "Minish.srm").write_bytes(b"three hearts" * 9); 
put(w / "ps4", {"user0": "blood " * 30, "sce_sys/param.sfo": "its own"}, T); put(w / "bb", {"user0": "blood " * 30}, T)
P = lambda n, p, **k: dict(Name=n, Path=fwd(p), **k)
st = {"BackupRoots": {"Windows": fwd(nas)}, "FallbackRoots": {"Windows": fwd(local)}, "DeviceNames": {"Windows": "PC"}, "SharedConfig": False, "SwitchUnify": True,
      "StepGroups": [{"Name": "Game A", "SwitchTitle": A, "Copies": [P("Lichii", prof / A, Process=["lichii"]), P("Recomp", recomp / "user", Process="recomp-a")]},
                     {"Name": "3DS", "PerFolder": True, "Skip": ["skipme"], "Copies": [P("Citra", w / "citra"), P("Azahar", w / "azahar")]},
                     {"Name": "Minish", "Copies": [P("RetroArch", w / "ra" / "Minish.srm"), P("Picori", w / "tmc" / "tmc.sav")]},
                     {"Name": "Blood", "Exclude": ["sce_sys/*"], "Copies": [P("ShadPS4", w / "ps4"), P("Recomp", w / "bb")]},
                     {"Name": "Not here", "Copies": [P("X", w / "no" / "such" / "place"), P("Y", w / "ps4")]},
                     {"Name": "Other device", "Copies": [P("X", w / "ps4"), {"Name": "Y", "PathSteamDeck": "/home/deck/y"}]}]}
(d / "Games.json").write_text(json.dumps({"Settings": st, "Games": [{"Name": "zEmu_Switch - Lichii", "SwitchSource": fwd(prof)}, {"Name": "zEmu_Switch - Eden", "SwitchSource": fwd(other)},
    {"Name": "Recomp A", "Source": fwd(recomp)}]}, indent=4)); (d / "SwitchTitles.json").write_text("{}")
sm = load(d, "t1500"); quiet(sm); sys.path.insert(0, str(d)); sys.modules.pop("instep", None); import instep
assert str(sm.SCRIPT_DIR).startswith(str(w)) and instep.__file__.startswith(str(d))
for p in (prof, other, recomp, nas, local): assert os.path.abspath(p).startswith(os.path.abspath(work))
running = []; sm.process_running_any = lambda names: any(n in running for n in names)
conf = lambda: sm.expand_games(sm.load_config(), "Windows")
step = lambda: {g["name"]: (what, name) for g, what, name, why in sm.step_now(st, "Windows", "test")}
text = lambda p: Path(p).read_text(); main = lambda root: text(Path(root) / "slot0" / "main"); game = lambda n: next(g for g in conf()["Games"] if g["Name"] == n)
safe = d / "Backups" / "Keep in step"; kept = lambda g: sorted(x.name for x in (safe / g).iterdir()) if (safe / g).is_dir() else []

report("1 version 15.0.0 or newer; the new file is installed with it", sm.version_key(sm.__version__) >= sm.version_key("15.0.0") and "instep.py" in sm.PROGRAM_FILES)
pre = instep.step_all(sm, st, "Windows", "", preview=True)
report("2 preview changes nothing", not (recomp / "user").exists() and not instep.state_file(sm, "PC").exists() and any(w_ == "copy" for _, w_, _, _ in pre))
s = step()
report("3a an empty recomp gets the save; the emulator's ExtraData stays there", main(recomp / "user") == big + "1" and not (recomp / "user" / "ExtraData0").exists() and (prof / A / "ExtraData0").is_file(), s)
report("3b one folder per title, both ways, skipped ones left", text(w / "azahar/0001/data/save.bin") == "citra save" and text(w / "citra/0002/data/g.bin") == "azahar save" and not (w / "azahar" / "skipme").exists())
report("3c a single file", (w / "tmc/tmc.sav").read_bytes() == b"three hearts" * 9)
report("3d a program's own files do not count", s["Blood"] == ("same", "ShadPS4") and not (w / "bb" / "sce_sys").exists(), s["Blood"])
report("3e a copy that is not on this device is left out", "Not here" not in s and "Other device" not in s)
report("4 the second time there is nothing to do", {v[0] for v in step().values()} == {"same"} and kept("Game A") == [])
# only the changed copy wins, whatever the dates say
put(recomp / "user", {"slot0/main": big + "2 played in the recomp"}, T - 5000)
report("5a the copy that changed wins, also with an older date; the old one is kept", step()["Game A"] == ("copy", "Recomp") and main(prof / A) == big + "2 played in the recomp" and len(kept("Game A")) == 1
       and text(safe / "Game A" / kept("Game A")[0] / "slot0" / "main") == big + "1", kept("Game A"))
put(prof / A, {"slot0/main": big + "3 emulator", "slot1/main": "extra"}, T + 10); step(); (prof / A / "slot1" / "main").unlink(); step()
report("5b and back again, files that went are gone", main(recomp / "user") == big + "3 emulator" and not (recomp / "user" / "slot1" / "main").exists())
# 6 open program
running.append("recomp-a"); put(prof / A, {"slot0/main": big + "4"}, T + 20); a = step()["Game A"]; b = main(recomp / "user"); running.clear(); c = step()["Game A"]
report("6 nothing is copied while a program is open, later it is", a[0] == "open" and b == big + "3 emulator" and c == ("copy", "Lichii") and main(recomp / "user") == big + "4", (a, c))
# 7 both changed
put(prof / A, {"slot0/main": big + "5 A"}, T + 30); put(recomp / "user", {"slot0/main": big + "5 B"}, T + 40); a = step()["Game A"]
report("7a two changed: nothing is copied, it waits", a[0] == "ask" and main(prof / A) == big + "5 A" and main(recomp / "user") == big + "5 B" and "Game A" in sm.step_waiting("PC"), a)
m = instep.choose(sm, st, "Windows", "Game A", "Lichii")
report("7b your choice goes to the other, which is kept", main(recomp / "user") == big + "5 A" and "Game A" not in sm.step_waiting("PC") and any(text(safe / "Game A" / k / "slot0/main") == big + "5 B" for k in kept("Game A")), m)
# 8 a new game
for f in ("slot0/main", "meta"): (recomp / "user" / f).unlink()
put(recomp / "user", {"slot0/main": "new game"}, T + 99_999)
report("8 a new game never goes over the old progress by itself", step()["Game A"][0] == "ask" and main(prof / A) == big + "5 A", sm.step_waiting("PC"))
instep.choose(sm, st, "Windows", "Game A", "Lichii")
# 9 never in step and different
put(w / "citra" / "0003" / "data", {"s": "one"}, T); put(w / "azahar" / "0003" / "data", {"s": "two"}, T)
report("9 different from the start: asked", step()["3DS - 0003"][0] == "ask" and text(w / "citra/0003/data/s") == "one")
# 10 the whole chain: played in the recomp -> emulators -> NAS
bk = argparse.Namespace(game="Recomp A", skip=[], platform=None, dry_run=False, force_nas=True)
with contextlib.redirect_stdout(io.StringIO()): sm.cmd_backup(argparse.Namespace(**dict(vars(bk), game=None)), conf(), "Windows")
put(recomp / "user", {"slot0/main": big + "6 recomp again"}, T + 50)
with contextlib.redirect_stdout(io.StringIO()): sm.cmd_backup(bk, conf(), "Windows")
cur = sm.game_dir(nas, "Switch - " + A) / "Current" / "slot0" / "main"
report("10 backing up the recomp also backs up its Switch game and the other emulators get it", cur.is_file() and text(cur) == big + "6 recomp again" and main(other / A) == big + "6 recomp again", text(cur)[-16:] if cur.is_file() else "none")
# 11 a save fetched from another device reaches the recomp
ng = sm.game_dir(nas, "Switch - " + A); put(ng / "Current", {"slot0/main": big + "7 from the deck"}, T + 60)
sm.write_json_atomic(ng / "meta.json", {"game": "Switch - " + A, "last_device": "Deck", "last_backup": "2031-01-01T10:00:00", "digest": sm.folder_digest(sm.list_files(ng / "Current", [], []))})
with contextlib.redirect_stdout(io.StringIO()): sm.cmd_syncall(argparse.Namespace(only=None, skip=None, yes=True, preview=False), conf(), "Windows")
report("11 fetched from the other device: every emulator and the recomp have it", {main(prof / A), main(other / A), main(recomp / "user")} == {big + "7 from the deck"}, [main(x)[-16:] for x in (prof / A, other / A, recomp / "user")])
# 12 a failed copy leaves the old save
real = sm.copy_atomic
def broken(a, b): real(a, b); Path(b).write_text("cut off") if "recomp" in str(b) and "Keep in step" not in str(a) else None
put(prof / A, {"slot0/main": big + "8"}, T + 70); sm.copy_atomic = broken; a = step()["Game A"]; sm.copy_atomic = real
report("12 a copy that goes wrong: the old save is put back, tried again later", a[0] == "failed" and main(recomp / "user") == big + "7 from the deck" and step()["Game A"] == ("copy", "Lichii") and main(recomp / "user") == big + "8", (a, main(recomp / "user")[-16:]))
# 13 switched off
put(prof / A, {"slot0/main": big + "9"}, T + 80); st["KeepInStep"] = False
report("13 KeepInStep off: nothing happens", step() == {} and main(recomp / "user") == big + "8")
st["KeepInStep"] = True
out = io.StringIO()
with contextlib.redirect_stdout(out): code = instep.run(sm, {"Settings": st}, "Windows", argparse.Namespace(preview=False, yes=True))
report("14 the command lists every game", code == 0 and "Game A" in out.getvalue() and "NEEDS YOU" in out.getvalue(), out.getvalue()[:300])
print("\n".join(res))
