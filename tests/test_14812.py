"""14.8.12 checks: a save laid out differently from the shared copy (slot00 a file here, a folder there) is not
written over it - it is kept once as a pinned ConflictCopy in Versions and remembered as needing a choice; a 'both
changed' backup does the same; a good backup forgets it; choose_conflicts settles one; the menus show NEEDS YOU and
Tools headings; gaming mode asks straight after Sync all and offers UPDATE when a newer version is on the NAS."""
import argparse, builtins, contextlib, io, json, os, shutil, sys, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work)
res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {str(detail)[:500]}")
fwd = lambda p: str(p).replace(chr(92), "/")
nas = Path(work) / "nas"; nas.mkdir()
local = Path(work) / "local"; local.mkdir()
d = Path(work) / "PC"; shutil.copytree(progdir, d)
src = Path(work) / "saves" / "Zelda"; src.mkdir(parents=True)
games = [{"Name": "Zelda", "Source": fwd(src)}]
st = {"BackupRoots": {"Windows": fwd(nas)}, "FallbackRoots": {"Windows": fwd(local)}, "DeviceNames": {"Windows": "Deck"},
      "SharedConfig": False}
(d / "Games.json").write_text(json.dumps({"Settings": st, "Games": games}, indent=4))
sm = load(d, "t14812"); quiet(sm)
assert str(sm.SCRIPT_DIR).startswith(str(Path(work)))
assert os.path.abspath(src).startswith(os.path.abspath(work))
sm.launched_by_steam = lambda: False
conf = lambda: sm.expand_games(sm.load_config(), "Windows")
NS = argparse.Namespace

def capture(func, *a, answers=(), **k):
    it = iter(answers); builtins.input = lambda p="": next(it, "")
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = func(*a, **k)
    return code, buf.getvalue()

report("1 version 14.8.12 or newer", sm.version_key(sm.__version__) >= sm.version_key("14.8.12"), sm.__version__)
report("2 layout_clash", sm.layout_clash({"slot00": 1}, {"slot00/file00": 1}) == ["slot00"]
       and sm.layout_clash({"a/b": 1}, {"a/c": 1}) == [])

# the shared copy (as from the PC): slot00 is a folder
folder = sm.game_dir(nas, "Zelda")
(folder / "Current" / "slot00").mkdir(parents=True); (folder / "Current" / "slot00" / "file00").write_text("pc")
sm.write_json_atomic(folder / "meta.json", {"game": "Zelda", "last_device": "PC", "last_backup": "2026-12-06T17:09:11",
                                            "digest": sm.folder_digest(sm.list_files(folder / "Current", [], []))})
sm.set_base("Deck", "Zelda", sm.read_meta(folder)["digest"])     # as on the Deck: it believes it is in step
(src / "slot00").write_text("deck")                                 # the Deck's save: slot00 is a file
game = conf()["Games"][0]
result = sm.backup_game(game, st, "Windows", nas, "Deck", False)
copies = sorted((folder / "Versions").glob("*__Deck__ConflictCopy")) if (folder / "Versions").is_dir() else []
report("3a layout differs: conflict, shared copy untouched, no marker", result == "conflict"
       and (folder / "Current" / "slot00" / "file00").read_text() == "pc" and not (folder / sm.PUSH_MARKER).exists(), result)
report("3b kept once as a pinned ConflictCopy", len(copies) == 1 and (copies[0] / "slot00").read_text() == "deck"
       and sm.is_pinned(copies[0]), copies)
report("3c no ordinary version added", [v.name for v in (folder / "Versions").iterdir()] == [copies[0].name])
sm.backup_game(game, st, "Windows", nas, "Deck", False)
report("3d the same save is not kept twice", len(list((folder / "Versions").glob("*__Deck__ConflictCopy"))) == 1)
report("3e remembered as needing a choice", "Zelda" in sm.load_conflicts("Deck"), sm.load_conflicts("Deck"))

# menus
code, out = capture(sm.tools_menu, conf(), "Windows", answers=["q"])
report("4 Tools menu headings", "Every day" in out and "RomM" in out and "Setup" in out, out[:400])
big_keys = ["pick:MORE  >", "pick:PROGRAM", "back", "back", "back"]
code, out = capture(sm.big_menu, conf(), "Windows", keys=big_keys)
report("5a gaming mode: NEEDS YOU note and up-to-date line", "NEEDS YOU: 1" in out and "PROGRAM IS UP TO DATE" in out, out[:700])

# settle it: keep this device's save -> forgotten and sent at once (16.0; it waited for the next backup, so "keep" was remembered here and the backup said "backed_up")
code, out = capture(sm.choose_conflicts, conf(), "Windows", None, lambda g, det: "mine")
report("6a keep mine: no longer waiting, and sent at once", "Zelda" not in sm.waiting_conflicts("Deck") and "It is on the NAS now" in out
       and (folder / "Current" / "slot00").is_file() and (folder / "Current" / "slot00").read_text() == "deck", out[-300:])
result = sm.backup_game(game, st, "Windows", nas, "Deck", False)
report("6b the shared copy is replaced (folder became a file), PC copy in Versions, settled; the next backup has nothing to do",
       result == "unchanged" and (folder / "Current" / "slot00").is_file() and (folder / "Current" / "slot00").read_text() == "deck"
       and any((v / "slot00" / "file00").is_file() for v in (folder / "Versions").iterdir()) and "Zelda" not in sm.load_conflicts("Deck"), result)
# the other way round on the PC: use the shared copy -> restore puts a file where its folder was
pc_src = Path(work) / "saves" / "ZeldaPC"; (pc_src / "slot00").mkdir(parents=True); (pc_src / "slot00" / "file00").write_text("pc")
pc_game = dict(game, Source=fwd(pc_src))
sm.note_conflict("PC", "Zelda", "laid out differently from the shared copy")
pc_conf = conf(); pc_conf["Settings"] = dict(st, DeviceNames={"Windows": "PC"})
pc_conf["Games"] = [pc_game]
code, out = capture(sm.settle_one, pc_game, pc_conf, "Windows", lambda g, det: "nas")
report("6c use the shared copy: the folder becomes the file, settled", (pc_src / "slot00").is_file()
       and (pc_src / "slot00").read_text() == "deck" and "Zelda" not in sm.load_conflicts("PC"), (code, out[-300:]))

# a good backup also forgets a remembered conflict
sm.note_conflict("Deck", "Zelda", "test")
shutil.rmtree(folder / "Current"); (folder / "Current").mkdir()
(folder / "Current" / "slot00").write_text("deck")
sm.write_json_atomic(folder / "meta.json", {"game": "Zelda", "last_device": "Deck", "last_backup": "2026-12-06T17:09:11",
                                            "digest": "x"})
sm.set_base("Deck", "Zelda", "x")                                   # 16.0: this device sent that one itself, as the record says
(src / "slot00").write_text("deck newer")
result = sm.backup_game(game, st, "Windows", nas, "Deck", False)
report("7 a good backup forgets it", result == "backed_up" and "Zelda" not in sm.load_conflicts("Deck"), result)

# gaming mode: conflicts straight after Sync all; UPDATE item
calls = []
real_sync, real_pull = sm.cmd_syncall, sm.pull_now
sm.cmd_syncall = lambda a, c, p: sm.LAST_SYNC.__setitem__("conflicts", ["Zelda"]) or 0
sm.pull_now = lambda g, c, p, choose=None, only_choice=False: calls.append(g["Name"]) or "chosen"
code, out = capture(sm.big_menu, conf(), "Windows", keys=["pick:SYNC ALL", "select", "select", "back"])
sm.cmd_syncall, sm.pull_now = real_sync, real_pull
report("8 gaming mode asks straight after Sync all", calls == ["Zelda"], (calls, out[-300:]))
updates = sm.nas_dir(nas, sm.NAS_UPDATES); updates.mkdir(parents=True, exist_ok=True)
text = (d / "savemanager.py").read_text(encoding="utf-8").replace(f'__version__ = "{sm.__version__}"', '__version__ = "99.0.0"')
with zipfile.ZipFile(updates / "GameSaveManager-v99.0.0.zip", "w") as z:
    z.writestr("savemanager.py", text)
got = []
real_up = sm.cmd_upgrade
sm.cmd_upgrade = lambda a, c, p: got.append((a.source, a.yes)) or 0
cfg = conf()
n = len([1 for _ in range(1)])
code, out = capture(sm.big_menu, cfg, "Windows", keys=["pick:UPDATE TO", "pick:YES", "select", "back"])
sm.cmd_upgrade = real_up
report("9 UPDATE item installs after YES (no typed question)", "UPDATE TO 99.0.0" in out and got and got[0][1] is True
       and got[0][0].endswith("GameSaveManager-v99.0.0.zip"), (got, out[-400:]))
print("\n".join(res))
