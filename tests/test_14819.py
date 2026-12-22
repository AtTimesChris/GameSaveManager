"""14.8.19 checks: another game's save never goes over the shared copy (direct backup, waiting local backup, Sync); all
Switch emulators in step: playing in any of them updates the others, each old copy kept; ExtraData is left alone; a
fetched save wins over an old copy with a newer date; a held game and another game's folder are not touched."""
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
A, B, C = "0100AAAAAAAAA000", "0100BBBBBBBBB000", "0100CCCCCCCCC000"
eden, lichii, ryu = w / "eden" / "prof", w / "lichii" / "prof", w / "ryu"
def put(folder, files, when):
    for name, text in files.items():
        f = Path(folder) / name; f.parent.mkdir(parents=True, exist_ok=True); f.write_text(text); os.utime(f, (when, when))
def folder_for(number, title):
    (ryu / number / "0").mkdir(parents=True); (ryu / number / "ExtraData0").write_bytes(int(title, 16).to_bytes(8, "little") + bytes(24) + b"\1" + bytes(40))
    return ryu / number / "0"
ra, rb, rc = folder_for("0000000000000001", A), folder_for("0000000000000002", B), folder_for("0000000000000003", C)
T = 1_700_000_000
put(ra, {"save.bin": "old"}, T); put(eden / A, {"save.bin": "old"}, T); put(lichii / A, {"save.bin": "older"}, T - 500)
put(lichii / A, {"ExtraData0": "emulator's own"}, T + 99_999)
put(eden / B, {"slot1/main": "b"}, T); put(rb, {"slot1/main": "b"}, T); put(lichii / B, {"kart.dat": "another game"}, T - 5)
put(eden / C, {"c.dat": "eden c"}, T); put(rc, {"c.dat": "ryu c"}, T + 10)
st = {"BackupRoots": {"Windows": fwd(nas)}, "FallbackRoots": {"Windows": fwd(local)}, "DeviceNames": {"Windows": "PC"}, "SharedConfig": False,
      "SwitchUnify": True, "SwitchUnifyHold": [C.lower()]}
games = [{"Name": "zEmu_Switch - Ryujinx", "SwitchRyujinxSource": fwd(ryu)}, {"Name": "zEmu_Switch - Eden", "SwitchSource": fwd(eden)}, {"Name": "zEmu_Switch - Lichii", "SwitchSource": fwd(lichii)}]
(d / "Games.json").write_text(json.dumps({"Settings": st, "Games": games}, indent=4)); (d / "SwitchTitles.json").write_text("{}")
sm = load(d, "t14819"); quiet(sm)
assert str(sm.SCRIPT_DIR).startswith(str(w))
for p in (eden, lichii, ryu, nas, local): assert os.path.abspath(p).startswith(os.path.abspath(work))
conf = lambda: sm.expand_games(sm.load_config(), "Windows")
game = lambda title: next(g for g in conf()["Games"] if g["Name"] == "Switch - " + title)
back = lambda title, **k: sm.backup_game(game(title), st, "Windows", nas, "PC", False, **k)
text = lambda p: Path(p).read_text()
versions = lambda title: sorted(v.name for v in (sm.game_dir(nas, "Switch - " + title) / "Versions").iterdir()) if (sm.game_dir(nas, "Switch - " + title) / "Versions").is_dir() else []

report("1 version 14.8.19 or newer", sm.version_key(sm.__version__) >= sm.version_key("14.8.19"), sm.__version__)
# 2 played in Lichii: every emulator carries on from there
old_copies = {text(ra / "save.bin"), text(eden / A / "save.bin")}
put(lichii / A, {"save.bin": "played in lichii"}, T + 1000)
r = back(A)
report("2a playing in one emulator brings the others in step", r == "backed_up" and text(ra / "save.bin") == text(eden / A / "save.bin") == "played in lichii", r)
held = {(sm.game_dir(nas, "Switch - " + A) / "Versions" / v / "save.bin").read_text() for v in versions(A) if "Unify-" in v}
report("2b the old copies are kept (15.9.0: two that are the same, once)", held == old_copies and sum("Unify-" in v for v in versions(A)) == len(old_copies), (versions(A), held, old_copies))
report("2c ExtraData: not in the backup, not copied, not deleted, its date does not count", (lichii / A / "ExtraData0").is_file() and not (ra / "ExtraData0").exists()
       and not (eden / A / "ExtraData0").exists() and not (sm.game_dir(nas, "Switch - " + A) / "Current" / "ExtraData0").exists())
put(ra, {"save.bin": "then in ryujinx"}, T + 2000); back(A)
report("2d and back again from another one; ExtraData still there", text(lichii / A / "save.bin") == text(eden / A / "save.bin") == "then in ryujinx" and (lichii / A / "ExtraData0").is_file())
back(B); back(C)
report("2e another game's folder is left alone", text(lichii / B / "kart.dat") == "another game" and not (lichii / B / "slot1").exists())
report("2f a held game is left alone", text(eden / C / "c.dat") == "eden c" and text(rc / "c.dat") == "ryu c")
# 3 another game's save does not go up: direct
put(rb, {"savedata0.bin": "wrong"}, T + 5000); (rb / "slot1" / "main").unlink(); (rb / "slot1").rmdir()
r = back(B); cur = sm.game_dir(nas, "Switch - " + B) / "Current"
report("3a direct backup: refused, kept aside, remembered", r == "conflict" and text(cur / "slot1" / "main") == "b" and not (cur / "savedata0.bin").exists()
       and any("ConflictCopy" in v for v in versions(B)) and "Switch - " + B in sm.waiting_conflicts("PC"), (r, versions(B)))
# 3b a local backup on its way to the NAS (the hole of 14.8.12)
lg = sm.game_dir(local, "Switch - " + B); put(lg / "Current", {"savedata0.bin": "wrong"}, T + 5000)
sm.write_json_atomic(lg / "meta.json", {"game": "Switch - " + B, "last_device": "PC", "last_backup": "2030-01-01T10:00:00", "digest": sm.folder_digest(sm.list_files(lg / "Current", [], []))})
ng = sm.game_dir(nas, "Switch - " + B); sm.set_base("PC", "Switch - " + B, sm.read_meta(ng)["digest"])
one = sm.push_to_nas("Switch - " + B, lg, ng, "PC"); two = sm.sync_game_folder(lg, nas, "PC")[0]
report("3b waiting local backup and Sync: refused too, no marker left", one == "nas_changed" and two == "conflict" and text(cur / "slot1" / "main") == "b"
       and not (cur / "savedata0.bin").exists() and not (ng / sm.PUSH_MARKER).exists(), (one, two))
sm.keep_mine("PC", "Switch - " + B)
report("3c after 'keep mine' it goes up", sm.push_to_nas("Switch - " + B, lg, ng, "PC") == "pushed" and (cur / "savedata0.bin").is_file())
report("3d only for Switch games, numbers do not count", not sm.another_games_save("PC game", ["a"], ["b"]) and not sm.another_games_save("Switch - X", ["SMR_0011002"], ["SMR_0011005"])
       and sm.another_games_save("Switch - X", ["savedata0.bin"], ["SMR_0011005"]))
# 4 a fetched save wins over an old copy with a newer date
put(eden / A, {"save.bin": "junk with a new date"}, T + 90_000)
g = dict(game(A)); g["Source"] = str(ra); g["SwitchCopies"] = [{"path": str(eden / A), "emulator": "Eden"}, {"path": str(lichii / A), "emulator": "Lichii"}]
new = w / "new"; put(new, {"save.bin": "from the deck"}, T + 3000)
files = {"save.bin": new / "save.bin"}; ss = sm.get_save_set(g, st, "Windows")
with contextlib.redirect_stdout(io.StringIO()):
    sm.apply_restore(g, st, "Windows", "PC", ss, files, ss.files([], []), sm.describe_restore(files, ss.files([], [])), True)
report("4 a fetched save reaches every emulator", {text(x / "save.bin") for x in (ra, eden / A, lichii / A)} == {"from the deck"}, [text(x / "save.bin") for x in (ra, eden / A, lichii / A)])
# 5 after a fetch the older local backup must not go back up; newer local work must
name = "Switch - " + A; lg, ng = sm.game_dir(local, name), sm.game_dir(nas, name)
put(lg / "Current", {"save.bin": "older local backup"}, T); shutil.rmtree(ng / "Current"); put(ng / "Current", {"save.bin": "fetched"}, T + 1)
meta = lambda folder, when, who: sm.write_json_atomic(folder / "meta.json", {"game": name, "last_device": who, "last_backup": when, "digest": sm.folder_digest(sm.list_files(folder / "Current", [], []))})
meta(lg, "2026-01-01T10:00:00", "PC"); meta(ng, "2026-01-02T10:00:00", "Deck"); sm.set_base("PC", name, sm.read_meta(ng)["digest"])
first = sm.push_to_nas(name, lg, ng, "PC"); kept = text(ng / "Current" / "save.bin")
meta(lg, "2026-01-03T10:00:00", "PC"); second = sm.push_to_nas(name, lg, ng, "PC")
report("5 after a fetch: the older local backup stays here, newer work goes up", (first, kept, second, text(ng / "Current" / "save.bin")) == ("stale_local", "fetched", "pushed", "older local backup"), (first, kept, second))
print("\n".join(res))
