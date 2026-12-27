"""14.8.15 checks: only the Steam profile logged in last is used (not copies like 'Res2 Backup'); the .ico has 16/32/48
BMP images and the 256 PNG; the Game Save Manager shortcut can be taken out of the other profiles; gaming-mode font size
(automatic or GamingTextSize) is passed to Konsole; lists drop blank lines to fit; the last gaming-mode result is kept
and shown again; an "Updated" note after an update restart. Steam and the real desktop are never touched."""
import argparse, builtins, contextlib, io, json, os, shutil, struct, sys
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
(w / "saves" / "A").mkdir(parents=True); (w / "saves" / "A" / "s.dat").write_text("x")
st = {"BackupRoots": {"Windows": fwd(w / "nas")}, "DeviceNames": {"Windows": "PC"}, "SharedConfig": False}
(d / "Games.json").write_text(json.dumps({"Settings": st, "Games": [{"Name": "A Game", "Source": fwd(w / "saves" / "A")}]}, indent=4))
sm = load(d, "t14815"); quiet(sm)
assert str(sm.SCRIPT_DIR).startswith(str(w))
sys.path.insert(0, str(d)); import steamsetup as ss, artwork
assert Path(ss.__file__).resolve().parent == d.resolve()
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

report("1 version 14.8.15 or newer", sm.version_key(sm.__version__) >= sm.version_key("14.8.15"), sm.__version__)

# a pretend Steam with two real profiles and a copied folder
steam = w / "Steam"
def entry(number, name, exe, appid):
    return (0x00, str(number), [(0x02, "appid", appid), (0x01, "AppName", name), (0x01, "Exe", exe),
                                (0x01, "StartDir", ""), (0x01, "LaunchOptions", "")])
vdfs = {}
for folder, entries in (("111", [entry(0, "Game Save Manager", '"D:/x/GameSaveManager.bat"', 3000000011),
                                 entry(1, "Some Game", '"D:/games/some.exe"', 3000000012)]),
                        ("222", [entry(0, "Game Save Manager", '"D:/x/GameSaveManager.bat"', 3000000021)]),
                        ("Res2 Backup", [entry(0, "Game Save Manager", '"D:/x/GameSaveManager.bat"', 3000000031)])):
    cfg = steam / "userdata" / folder / "config"; (cfg / "grid").mkdir(parents=True)
    (cfg / "shortcuts.vdf").write_bytes(ss.dump_vdf([(0x00, "shortcuts", entries)]))
    vdfs[folder] = str(cfg / "shortcuts.vdf")
(steam / "config").mkdir()
login = steam / "config" / "loginusers.vdf"
base = 76561197960265728
login.write_text('"users"\n{\n\t"%d"\n\t{\n\t\t"timestamp"\t\t"100"\n\t}\n\t"%d"\n\t{\n\t\t"timestamp"\t\t"200"\n\t}\n}\n' % (base + 111, base + 222))
allv = list(vdfs.values())
report("2a newest timestamp wins, the copied folder is never used", ss.current_profile_files(allv) == [vdfs["222"]], ss.current_profile_files(allv))
login.write_text(login.read_text().replace('"timestamp"\t\t"100"', '"timestamp"\t\t"100"\n\t\t"MostRecent"\t\t"1"'))
report("2b MostRecent wins over the timestamp", ss.current_profile_files(allv) == [vdfs["111"]], ss.current_profile_files(allv))
report("2c all users = every real profile", sorted(ss.current_profile_files(allv, True)) == sorted([vdfs["111"], vdfs["222"]]))

# the icon file
ico = artwork.ico_from_png(artwork.picture("icon"))
count = struct.unpack("<HHH", ico[:6])[2]
sizes = [ico[6 + 16 * i] or 256 for i in range(count)]
first = struct.unpack("<I", ico[6 + 12:6 + 16])[0]
report("3 .ico: 16, 32, 48 (BMP) and 256 (PNG)", sizes == [16, 32, 48, 256] and ico[first:first + 4] == struct.pack("<I", 40), sizes)

# take the shortcut out of the other profiles (111 is current now)
for folder in ("111", "222"):
    (Path(vdfs[folder]).parent / "grid" / f"{3000000011 if folder == '111' else 3000000021}p.png").write_bytes(b"x")
code, out = capture(artwork.remove_from_other_profiles, sm, "Windows", ss, files=allv, yes=True)
names = lambda v: [ss.get_text(e[2], "AppName") for e in ss.field(ss.parse_vdf(Path(v).read_bytes()), "shortcuts")[1][2]]
report("4a removed from the other profile with its pictures", names(vdfs["222"]) == [] and not (Path(vdfs["222"]).parent / "grid" / "3000000021p.png").exists(), out[-300:])
report("4b yours untouched; the copied folder cleaned too (14.8.14 had added it there)", names(vdfs["111"]) == ["Game Save Manager", "Some Game"]
       and names(vdfs["Res2 Backup"]) == [] and (Path(vdfs["111"]).parent / "grid" / "3000000011p.png").exists())

# gaming mode font
report("5 font: 10 before the window was measured, the setting wins", sm.gaming_font_points({}) == 10 and sm.gaming_font_points({"GamingTextSize": 14}) == 14
       and sm.gaming_font_points({"GamingTextSize": "x"}) == 10, sm.gaming_font_points({}))
calls = []
real = (sm.sys.platform, sm.shutil.which, sm.gaming_mode, sm.window_until_left, sm.sys.stdin)
class NoTty:
    def isatty(self): return False
try:
    sm.sys.platform = "linux"; sm.shutil.which = lambda n: "/usr/bin/konsole"; sm.gaming_mode = lambda: True
    sm.window_until_left = lambda cmd, env: calls.append(cmd); sm.sys.stdin = NoTty()
    os.environ.pop("SAVEMANAGER_TERM", None)
    started = sm.relaunch_in_terminal([], {"GamingTextSize": 19})
finally:
    sm.sys.platform, sm.shutil.which, sm.gaming_mode, sm.window_until_left, sm.sys.stdin = real
report("6 Konsole gets the font size in gaming mode", started and calls and "-p" in calls[0] and "Font=Monospace,19" in calls[0], calls)

# compact list on a small screen
real_size = sm.big_screen_size
sm.big_screen_size = lambda: (80, 20)
picked, out = capture(sm.big_choose, "LIST", [f"Item {n}" for n in range(8)], iter(["select"]).__next__)
sm.big_screen_size = real_size
report("7 no blank lines when they would not fit: all 8 shown", "Item 7" in out and "more below" not in out, out[-300:])

# last result kept and shown again; updated note
capture(sm.big_menu, conf(), "Windows", keys=["pick:CHECKS", "pick:STATUS", "select", "back", "back"])
last = d / "Logs" / "PC" / "Gaming-last-result.txt"
report("8a the last result is kept", last.is_file() and "STATUS" in last.read_text(encoding="utf-8").upper(), last)
code, out = capture(sm.big_menu, conf(), "Windows", keys=["pick:MORE  >", "pick:PROGRAM", "pick:LAST RESULT", "select", "back", "back", "back"])
report("8b LAST RESULT shows it again", "SUMMARY:" in out and "LAST RESULT" in out, out[-400:])
os.environ["SAVEMANAGER_UPDATED"] = "14.8.14 -> 14.8.15"
code, out = capture(sm.big_menu, conf(), "Windows", keys=["back"])
report("9 'Updated' note once after an update", "Updated 14.8.14 -> 14.8.15" in out and "SAVEMANAGER_UPDATED" not in os.environ, out[:600])
report("10 Settings item 22 appended", sm.SETTING_ITEMS[19][2] == "GamingTextSize")
print("\n".join(res))
