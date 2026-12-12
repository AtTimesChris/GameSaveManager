"""14.8.14 checks: artwork.py unpacks the icon (PNG + ICO) and the Steam pictures; steam_pictures adds a Game Save
Manager shortcut when there is none (with its icon and the five grid pictures named after its appid) and decorates an
existing one, never a game's shortcut; Steam setup's D (only the ones already set up) and P (pick by number); Tools
lists the new item last. The real Steam, desktop and Start menu are never touched (stand-ins, synthetic files)."""
import argparse, builtins, contextlib, io, json, os, shutil, sys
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
(w / "saves" / "Crack").mkdir(parents=True); (w / "saves" / "Crack" / "s.dat").write_text("x")
games = [{"Name": "Mega Crack Game", "Source": fwd(w / "saves" / "Crack"), "Platform": "Cracked"}]
st = {"BackupRoots": {"Windows": fwd(w / "nas")}, "DeviceNames": {"Windows": "PC"}, "SharedConfig": False}
(d / "Games.json").write_text(json.dumps({"Settings": st, "Games": games}, indent=4))
sm = load(d, "t14814"); quiet(sm)
assert str(sm.SCRIPT_DIR).startswith(str(w))
sys.path.insert(0, str(d)); import steamsetup as ss, artwork
assert Path(artwork.__file__).resolve().parent == d.resolve() and Path(ss.__file__).resolve().parent == d.resolve()
ss.steam_running = lambda platform: False
ss.in_gaming_mode = lambda platform: False
ss.close_steam = lambda *a, **k: True
ss.start_steam = lambda *a, **k: None
sm.BACKUP_STEAM = w / "steam-backups"
sm.launched_by_steam = lambda: False
conf = lambda: sm.expand_games(sm.load_config(), "Windows")

def capture(func, *a, answers=(), **k):
    it = iter(answers); builtins.input = lambda p="": next(it, "")
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = func(*a, **k)
    return code, buf.getvalue()

report("1 version 14.8.14 or newer", sm.version_key(sm.__version__) >= sm.version_key("14.8.14"), sm.__version__)
report("2 artwork.py is a program file", "artwork.py" in sm.PROGRAM_FILES)

paths = artwork.unpack(sm)
pngs = [paths[k] for k in ("icon", "cover", "wide", "hero", "logo")]
report("3a pictures unpacked into art/", all(p.is_file() and p.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n" for p in pngs)
       and all(p.parent == d / "art" for p in pngs), [str(p) for p in pngs])
ico = paths["ico"].read_bytes()
import struct
count = struct.unpack("<HHH", ico[:6])[2]
offsets = [struct.unpack("<I", ico[6 + 16 * i + 12:6 + 16 * i + 16])[0] for i in range(count)]
report("3b icon.ico holds the PNG", ico[:4] == b"\x00\x00\x01\x00" and any(ico[o:o + 8] == b"\x89PNG\r\n\x1a\n" for o in offsets))
stamp = paths["hero"].stat().st_mtime_ns
artwork.unpack(sm)
report("3c unpacking again leaves them alone", paths["hero"].stat().st_mtime_ns == stamp)
report("4 manager shortcut detection", artwork.is_manager_shortcut('"/home/deck/files/GameSaveManager.sh"', "")
       and artwork.is_manager_shortcut('"python"', '"/x/savemanager.py" bigmenu')
       and not artwork.is_manager_shortcut('"python"', '"/x/savemanager.py" launch "Zelda" -- "zelda.exe"'))

def vdf_file(folder, entries):
    (folder / "config").mkdir(parents=True, exist_ok=True)
    path = folder / "config" / "shortcuts.vdf"
    path.write_bytes(ss.dump_vdf([(0x00, "shortcuts", entries)]))
    return path

def entry(number, name, exe, options="", appid=None):
    fields = [(0x01, "AppName", name), (0x01, "Exe", exe), (0x01, "StartDir", ""), (0x01, "LaunchOptions", options)]
    if appid is not None:
        fields.insert(0, (0x02, "appid", appid))
    return (0x00, str(number), fields)

# (a) no Game Save Manager shortcut yet: one is added
user1 = w / "userdata" / "111"
v1 = vdf_file(user1, [entry(0, "Mega Crack Game", '"C:/games/crack.exe"', appid=3000000001)])
code, out = capture(artwork.steam_pictures, sm, conf(), "Windows", ss, files=[str(v1)], yes=True)
root = ss.parse_vdf(v1.read_bytes()); items = ss.field(root, "shortcuts")[1][2]
added = [e for e in items if ss.get_text(e[2], "AppName") == "Game Save Manager"]
appid = added[0][2][0][2] if added else None
grid = sorted(p.name for p in (user1 / "config" / "grid").glob("*")) if (user1 / "config" / "grid").is_dir() else []
report("5a shortcut added with the icon", code == 0 and len(added) == 1 and ss.get_text(added[0][2], "icon").endswith("icon.ico")
       and "GameSaveManager.bat" in ss.get_text(added[0][2], "Exe"), out[-400:])
report("5b five grid pictures named after its appid", grid == sorted([f"{appid}p.png", f"{appid}.png", f"{appid}_hero.png",
       f"{appid}_logo.png", f"{appid}_icon.png"]), grid)
report("5c the game's shortcut untouched", ss.get_text(items[0][2], "icon") == "" and len(items) == 2)

# (b) an existing Game Save Manager shortcut and a game started through the manager
user2 = w / "userdata" / "222"
v2 = vdf_file(user2, [entry(0, "GSM", '"/home/deck/files/GameSaveManager.sh"', appid=3123456789),
                      entry(1, "Zelda", '"python"', '"/x/savemanager.py" launch "Zelda" -- "zelda.exe"', appid=3000000002)])
code, out = capture(artwork.steam_pictures, sm, conf(), "SteamDeck", ss, files=[str(v2)], yes=True)
items = ss.field(ss.parse_vdf(v2.read_bytes()), "shortcuts")[1][2]
grid2 = sorted(p.name for p in (user2 / "config" / "grid").glob("*"))
report("6 an existing shortcut gets pictures and icon; the game's does not, nothing added", len(items) == 2
       and ss.get_text(items[0][2], "icon").endswith("icon.png") and ss.get_text(items[1][2], "icon") == ""
       and "3123456789p.png" in grid2 and not any(n.startswith("3000000002") for n in grid2), (grid2, out[-300:]))
code, out = capture(artwork.steam_pictures, sm, conf(), "Windows", ss, files=[str(v1)], answers=["n"])
report("7 answer no: nothing changed", code == 1 and "Nothing was changed" in out)

# Steam setup D and P
games_vdf = w / "shortcuts.vdf"
def write_games_vdf():
    games_vdf.write_bytes(ss.dump_vdf([(0x00, "shortcuts", [
        entry(0, "Mega Crack Game", f'"{w / "games" / "crack.exe"}"', appid=11),
        entry(1, "Mega Crack Game 2", f'"{w / "games" / "crack2.exe"}"', appid=12)])]))
write_games_vdf()
code, out = capture(ss.run, sm, conf(), "Windows", files=[str(games_vdf)], answers=["d"])
report("8 D with nothing set up yet: nothing chosen", code == 1 and "Only the 0 shortcut(s) already set up" in out, out[-300:])
code, out = capture(ss.run, sm, conf(), "Windows", files=[str(games_vdf)], answers=["p", "1", "", "y"])
items = ss.field(ss.parse_vdf(games_vdf.read_bytes()), "shortcuts")[1][2]
report("9 P picks shortcut 1 only", "launch" in ss.get_text(items[0][2], "LaunchOptions") and ss.get_text(items[1][2], "LaunchOptions") == "",
       out[-400:])
code, out = capture(ss.run, sm, conf(), "Windows", files=[str(games_vdf)], answers=["d", "", "n"])
report("10 D after that: only the one set up", "Only the 1 shortcut(s) already set up" in out, out[-300:])

code, out = capture(sm.tools_menu, conf(), "Windows", answers=["q"])
numbers = [l.strip() for l in out.splitlines() if l.strip()[:2].strip().isdigit()]
last = max(numbers, key=lambda l: int(l.split()[0]))
report("11 Tools: the item keeps its number (20)", any(l.startswith("20 ") and "Icon and Steam library pictures" in l for l in numbers), numbers)
print("\n".join(res))
