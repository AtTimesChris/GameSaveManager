"""14.8.11 checks: 'whereis <game>' shows this device's save, the NAS Current copy (who wrote it, same or different),
versions per device and another NAS folder with the same Switch title ID; it changes nothing."""
import argparse, contextlib, io, json, os, shutil, sys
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
src = Path(work) / "saves" / "0100C1F0051B6000"; src.mkdir(parents=True); (src / "save.bin").write_text("pc save")
games = [{"Name": "Switch - DK", "Source": fwd(src)}]
st = {"BackupRoots": {"Windows": fwd(nas)}, "FallbackRoots": {"Windows": fwd(local)}, "DeviceNames": {"Windows": "PC"},
      "SharedConfig": False}
(d / "Games.json").write_text(json.dumps({"Settings": st, "Games": games}, indent=4))
sm = load(d, "t14811"); quiet(sm)
assert str(sm.SCRIPT_DIR).startswith(str(Path(work)))
assert os.path.abspath(src).startswith(os.path.abspath(work))
sm.launched_by_steam = lambda: False
conf = lambda: sm.expand_games(sm.load_config(), "Windows")

def run():
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = sm.cmd_whereis(argparse.Namespace(game="Switch - DK"), conf(), "Windows")
    return code, buf.getvalue()

report("1 version 14.8.11 or newer", sm.version_key(sm.__version__) >= sm.version_key("14.8.11"), sm.__version__)
sm.backup_game(conf()["Games"][0], st, "Windows", nas, "PC", False)
code, out = run()
report("2 same as this device, written by PC", code == 0 and "written by PC" in out and "the SAME as this device" in out, out)
(src / "save.bin").write_text("changed here")
deck_version = sm.game_dir(nas, "Switch - DK") / "Versions" / "2026-12-09__14-27-00__Deck"; deck_version.mkdir(parents=True)
other = nas / "Switch - 0100C1F0051B6000" / "Current"; other.mkdir(parents=True); (other / "save.bin").write_text("deck")
sm.write_json_atomic(other.parent / "meta.json", {"last_device": "Deck", "last_backup": "2026-12-09T14:27:00"})
before = sorted(str(p) for p in Path(work).rglob("*"))
code, out = run()
report("3 different, versions by Deck, other folder with the title ID", "DIFFERENT from this device" in out
       and "versions by Deck: 1" in out and "ALSO on the NAS with the same title ID: Switch - 0100C1F0051B6000" in out
       and "written by Deck" in out, out)
report("4 nothing changed", before == sorted(str(p) for p in Path(work).rglob("*")))
print("\n".join(res))
