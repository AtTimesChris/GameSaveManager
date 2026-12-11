"""14.8.13 checks: steamsetup can set up one group of shortcuts - by Platform (Cracked, Recomp, Emulators), by emulator
(Ryujinx) or by category - from --group or the first question (Enter = all, G = a group, S = one game); the other
shortcuts are left alone. Steam itself is never touched here (steam_running / close / start are stand-ins)."""
import builtins, contextlib, io, json, os, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work)
res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {str(detail)[:500]}")
fwd = lambda p: str(p).replace(chr(92), "/")
w = Path(work)
d = w / "PC"; shutil.copytree(progdir, d)
saves = w / "saves"
for n in ("Crack", "Recomp", "Zelda"):
    (saves / n).mkdir(parents=True); (saves / n / "s.dat").write_text(n)
games = [{"Name": "Mega Crack Game", "Source": fwd(saves / "Crack"), "Platform": "Cracked", "Category": "RPG"},
         {"Name": "Sonic Recomp", "Source": fwd(saves / "Recomp"), "Platform": "Recomp"},
         {"Name": "Zelda Breath", "Source": fwd(saves / "Zelda"), "Platform": "Emulators"}]
st = {"BackupRoots": {"Windows": fwd(w / "nas")}, "DeviceNames": {"Windows": "PC"}, "SharedConfig": False}
(d / "Games.json").write_text(json.dumps({"Settings": st, "Games": games}, indent=4))
sm = load(d, "t14813"); quiet(sm)
assert str(sm.SCRIPT_DIR).startswith(str(w))
sys.path.insert(0, str(d)); import steamsetup as ss
assert Path(ss.__file__).resolve().parent == d.resolve()
ss.steam_running = lambda platform: False                # never look at, close or start the real Steam
ss.close_steam = lambda *a, **k: True
ss.start_steam = lambda *a, **k: None
sm.launched_by_steam = lambda: False
conf = lambda: sm.expand_games(sm.load_config(), "Windows")

def shortcut(number, name, exe, options=""):
    return (0x00, str(number), [(0x02, "appid", 1000 + number), (0x01, "AppName", name), (0x01, "Exe", exe),
                                (0x01, "StartDir", ""), (0x01, "LaunchOptions", options)])

vdf = w / "shortcuts.vdf"
def write_vdf():
    vdf.write_bytes(ss.dump_vdf([(0x00, "shortcuts", [
        shortcut(0, "Mega Crack Game", f'"{w / "games" / "MegaCrack.exe"}"'),
        shortcut(1, "Sonic Recomp", f'"{w / "games" / "SonicRecomp.exe"}"'),
        shortcut(2, "Zelda Breath", f'"{w / "emu" / "Ryujinx.exe"}"', f'"{w / "roms" / "Switch" / "Zelda Breath.nsp"}"')])]))

ZELDA_OPTIONS = f'"{w / "roms" / "Switch" / "Zelda Breath.nsp"}"'


def options_now():
    root = ss.parse_vdf(vdf.read_bytes())
    return {ss.get_text(e[2], "AppName"): ss.get_text(e[2], "LaunchOptions") for e in ss.field(root, "shortcuts")[1][2]}

def run(answers=(), **k):
    it = iter(answers); builtins.input = lambda p="": next(it, "")
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = ss.run(sm, conf(), "Windows", files=[str(vdf)], **k)
    return code, buf.getvalue()

report("1 version 14.8.13 or newer", sm.version_key(sm.__version__) >= sm.version_key("14.8.13"), sm.__version__)

write_vdf()
code, out = run(yes=True, group="Cracked")
now = options_now()
report("2 --group Cracked: only the cracked game", "Mega Crack Game" in now["Mega Crack Game"] and now["Sonic Recomp"] == ""
       and now["Zelda Breath"] == ZELDA_OPTIONS, (now, out[-400:]))

write_vdf()
code, out = run(yes=True, group="ryujinx")
now = options_now()
report("3 --group ryujinx: only the emulator shortcut", now["Mega Crack Game"] == "" and now["Sonic Recomp"] == ""
       and "Zelda Breath" in now["Zelda Breath"], (now, out[-400:]))

write_vdf()
rows_out = []
code, out = run(answers=["g"] + [""] * 0)                   # see the group list, then cancel
report("4 G lists groups with counts", "Platform: Cracked   (1 shortcut(s))" in out and "Platform: Recomp" in out
       and "Emulator: Ryujinx   (1 shortcut(s))" in out and "Category: RPG" in out
       and code == 1, out[-700:])
pick = None
for line in out.splitlines():
    if "Platform: Recomp" in line:
        pick = line.split()[0]
write_vdf()
code, out = run(answers=["g", pick, "", "y"])
now = options_now()
report("5 G + Recomp, then Go ahead: only the recomp", "Sonic Recomp" in now["Sonic Recomp"] and now["Mega Crack Game"] == ""
       and now["Zelda Breath"] == ZELDA_OPTIONS, (now, out[-500:]))
write_vdf()
code, out = run(answers=["", "", "n"])                     # Enter = all, keep all, then answer no
report("6 Enter = all shortcuts listed (nothing changed on no)", out.count("-> uses:") == 2 and "Zelda Breath   [" in out
       and options_now()["Mega Crack Game"] == "", out[-500:])
print("\n".join(res))
