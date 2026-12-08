"""14.7.2 checks: pasted Windows paths repaired, status notes / --problems, versions, bundle, upgrade change list,
what's new since the version you had, low-space warning, holiday hint. Synthetic data in the work folder only."""
import io, json, os, shutil, sys, contextlib, argparse, builtins, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work)
res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {str(detail)[:300]}")
nas = Path(work) / "nas"; nas.mkdir(); local = Path(work) / "local"; local.mkdir()
d = Path(work) / "PC"; shutil.copytree(progdir, d)
BS = chr(92)
nasj, localj = str(nas).replace(BS, "/"), str(local).replace(BS, "/")
good = ('{\r\n    "Settings": {"BackupRoots": {"Windows": "%s"}, "FallbackRoots": {"Windows": "%s"}},\r\n    "Games": [\r\n'
        '        {\r\n            "Name": "Alpha",\r\n            "Source": "C:\\\\Saves\\\\Alpha"\r\n        }\r\n    ]\r\n}\r\n' % (nasj, localj))
(d / "Games.json").write_bytes(good.encode())
sm = load(d, "t1472"); quiet(sm)
assert str(sm.SCRIPT_DIR).startswith(str(Path(work)))
sm.launched_by_steam = lambda: False
def out_of(fn, *a):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        r = fn(*a)
    return r, buf.getvalue()
gj = d / "Games.json"
# 1 a correct file is never touched
before = gj.read_bytes()
n, text = out_of(sm.repair_pasted_paths)
report("1 correct file untouched", n == 0 and gj.read_bytes() == before and text == "")
# 2 pasted paths of every kind
fx = sm._fix_pasted_path
cases = {r"C:\Users\me\Saves": r"C:\\Users\\me\\Saves", r"C:\temp\new\bin\folder\rom": r"C:\\temp\\new\\bin\\folder\\rom",
         r"D:\Quiver Launcher\Ports\Switch 2\PokopiaRecomp\save\account": r"D:\\Quiver Launcher\\Ports\\Switch 2\\PokopiaRecomp\\save\\account",
         r"C:\\Users\\me": r"C:\\Users\\me", r"C:\\Users\new": r"C:\\Users\\new", "C:" + BS + "dir" + BS: r"C:\\dir\\",
         r"%APPDATA%\GSE Saves\1\remote": r"%APPDATA%\\GSE Saves\\1\\remote", r"\\nas\share\dir": r"\\\\nas\\share\\dir",
         r"\\\\nas\\share": r"\\\\nas\\share", "C:/Users/me": "C:/Users/me", "/home/deck/x": "/home/deck/x",
         r"save\slot": r"save\slot", r"*.sav": r"*.sav"}
bad = {k: fx(k) for k, v in cases.items() if fx(k) != v}
report("2 each kind of pasted path becomes the right JSON text", not bad, bad)
# 3 whole file: pasted lines fixed, everything else byte for byte, backup kept, loads with the real paths
pasted = ('# my note\r\n{\r\n    "Settings": {"BackupRoots": {"Windows": "%s"}, "FallbackRoots": {"Windows": "%s"}},\r\n    "Games": [\r\n'
          '        {\r\n            "Name": "Alpha: The \\"Game\\"",\r\n            "Source": "C:\\\\Saves\\\\Alpha",\r\n            "Exclude": ["*.tmp", "cache\\\\*"]\r\n        },\r\n'
          '        {\r\n            "Name": "Pokopia",\r\n            "Source": "D:\\Quiver Launcher\\Ports\\Switch 2\\PokopiaRecomp\\save\\account",\r\n'
          '            "Locations": [\r\n                "C:\\temp\\new",\r\n                "D:\\Games\\"\r\n            ],\r\n            "Process": "Recompia"\r\n        }\r\n    ]\r\n}\r\n' % (nasj, localj))
gj.write_bytes(pasted.encode())
cfg, text = out_of(sm.load_config)
after = gj.read_bytes().decode()
pk = [g for g in cfg["Games"] if g["Name"] == "Pokopia"][0]
report("3 pasted file loads with the real paths", pk["Source"] == r"D:\Quiver Launcher\Ports\Switch 2\PokopiaRecomp\save\account"
       and pk["Locations"] == [r"C:\temp\new", "D:" + BS + "Games" + BS] and cfg["Games"][0]["Source"] == r"C:\Saves\Alpha", text)
same = [a for a, b in zip(pasted.split("\r\n"), after.split("\r\n")) if a == b]
report("3b only the 3 pasted lines changed, note and line ends kept", len(pasted.split("\r\n")) == len(after.split("\r\n")) and len(same) == len(pasted.split("\r\n")) - 3
       and after.startswith("# my note\r\n"), len(same))
baks = list((d / "Backups" / "Games.json").glob("Games.json.bak-*-pasted-paths"))
report("3c copy from before kept and said so", len(baks) == 1 and baks[0].read_bytes().decode() == pasted and "fixed on 3 line(s)" in text, text)
n, text = out_of(sm.repair_pasted_paths)
report("3d second start changes nothing", n == 0 and gj.read_bytes().decode() == after)
# 4 another mistake in the file as well: nothing is saved
broken = pasted.replace('"Process": "Recompia"', '"Process": "Recompia",,')
gj.write_bytes(broken.encode())
n, text = out_of(sm.repair_pasted_paths)
report("4 file with another mistake is left exactly as it is", n == 0 and gj.read_bytes().decode() == broken)
# 5 status notes + --problems
cfg = {"Settings": {"BackupRoots": {"Windows": nasj}, "FallbackRoots": {"Windows": localj}},
       "Games": [{"Name": "Dup", "Source": "C:/a"}, {"Name": "dup", "Source": "C:/b"}, {"Name": "Tab", "Source": "C:\temp"},
                 {"Name": "Place", "SourceSteamDeck": "/home/deck/YOUR_GAME"}, {"Name": "Num", "Source": 5},
                 {"Name": "Emu", "SwitchSource": "C:/s", "Source": "C:/s", "SourceSteamDeck": "/s"},
                 {"Name": "Cat", "Source": "C:/c", "Category": "X", "Catagory": "X"}, {"Name": "Fine", "Source": "C:/f", "OGSource": "C:/old"}]}
notes = sm.config_notes(cfg); joined = " | ".join(notes)
report("5 notes: twice, tab, placeholder, not text, old keys, both spellings", len(notes) == 6 and all(w in joined for w in
       ("2 times", "tab or line break", "YOUR_ placeholder", "is not text", "left beside SwitchSource", "old spelling")) and "Fine" not in joined, joined)
report("5b odd data does not crash", sm.config_notes({"Games": ["x", 3], "Settings": []}) == [] and sm.config_notes({}) == [])
gj.write_text(json.dumps(cfg, indent=4))
code, text = out_of(sm.cmd_status, argparse.Namespace(problems=True), sm.expand_games(sm.load_config(), "Windows"), "Windows")
tabgame = [g for g in sm.load_config()["Games"] if g["Name"] == "Tab"][0]
report("5c status --problems: listed, counted, exit code 1 (the tab path was repaired at load, so 5)", code == 1 and "worth a look (5)" in text
       and "Problems: 5" in text and tabgame["Source"] == "C:" + BS + "temp", text[-120:])
clean = {"Settings": cfg["Settings"], "Games": [{"Name": "Alpha", "Source": "C:/a"}]}
gj.write_text(json.dumps(clean, indent=4))
code, text = out_of(sm.cmd_status, argparse.Namespace(problems=True), sm.expand_games(sm.load_config(), "Windows"), "Windows")
report("5d clean setup: Problems: 0, exit code 0", code == 0 and "Problems: 0" in text and "worth a look" not in text, text[-200:])
code, text2 = out_of(sm.cmd_status, argparse.Namespace(), sm.expand_games(sm.load_config(), "Windows"), "Windows")
report("5e plain status unchanged (no count line, code 0)", code == 0 and "Problems:" not in text2)
# 6 versions list
for root, names in ((nas, ["2026-12-01__10-00-00__PC", "2026-12-03__09-30-00__Deck__PreRestore"]), (local, ["2026-12-03__09-30-00__Deck__PreRestore", "2026-12-05__08-00-00__PC"])):
    for nm in names:
        v = root / "Alpha" / "Versions" / nm; v.mkdir(parents=True); (v / "save.dat").write_text("x" * 2048)
(nas / "Alpha" / "Versions" / "2026-12-01__10-00-00__PC" / "PINNED.txt").write_text("before boss")
(nas / "Alpha" / "Versions" / "2026-12-09__10-00-00__PC.partial").mkdir()
snap = sorted(str(p) for p in Path(work).rglob("*") if "Versions" in str(p))
code, text = out_of(sm.cmd_versions, argparse.Namespace(game="Alpha"), sm.expand_games(sm.load_config(), "Windows"), "Windows")
rows = [l for l in text.splitlines() if "file(s)" in l]
report("6 versions: 3 rows newest first, both places, pin, reason", code == 0 and len(rows) == 3 and "2026-12-05" in rows[0] and "NAS+local" in rows[1]
       and "PreRestore" in rows[1] and "PINNED" in rows[2] and "2.0 KB" in rows[2] and ".partial" not in text, text)
report("6b versions changes nothing", snap == sorted(str(p) for p in Path(work).rglob("*") if "Versions" in str(p)))
code, text = out_of(sm.cmd_versions, argparse.Namespace(game="Nope"), sm.expand_games(sm.load_config(), "Windows"), "Windows")
report("6c unknown game says so", code == 1 and "No game matched" in text)
# 7 bundle
user = Path.home().name
(d / "Logs" / "PC").mkdir(parents=True, exist_ok=True)
gj.write_text(json.dumps({"Settings": dict(cfg["Settings"], Note="//192.168.1.50/share and C:/Users/%s/x and \\\\\\\\mynas\\\\share" % user), "Games": clean["Games"]}, indent=4))
code, text = out_of(sm.cmd_bundle, argparse.Namespace(), sm.load_config(), "Windows")
zips = list((d / "Backups" / "Support").glob("*.zip"))
inside = zipfile.ZipFile(zips[0]).read("Games.json.txt").decode() if zips else ""
names_in = zipfile.ZipFile(zips[0]).namelist() if zips else []
report("7 bundle written, names and addresses blanked, no MyIDs", code == 0 and len(zips) == 1 and "192.168.1.50" not in inside and "mynas" not in inside
       and (len(user) <= 2 or user.lower() not in inside.lower()) and "<ip>" in inside and "<server>" in inside and not any("MyIDs" in n for n in names_in), inside[-200:])
gj.write_text(json.dumps(clean, indent=4))
# 8 upgrade lists what changes
pkg = Path(work) / "pkg" / "GameSaveManager-v99"; pkg.mkdir(parents=True)
src = (d / "savemanager.py").read_text(encoding="utf-8")
(pkg / "savemanager.py").write_text(src.replace('__version__ = "%s"' % sm.__version__, '__version__ = "99.0.0"'), encoding="utf-8", newline="")
shutil.copy2(d / "healthcheck.py", pkg / "healthcheck.py")
builtins.input = lambda p="": "n"
code, text = out_of(sm.cmd_upgrade, argparse.Namespace(source=str(pkg.parent), rollback=False), sm.load_config(), "Windows")
report("8 upgrade says what changes before asking", "Changes: savemanager.py" in text and "(1 file(s) the same as installed)" in text and code == 1, text[-300:])
# 9 what's new: every version newer than the one you had
(d / "CHANGES.txt").write_text("GAME SAVE MANAGER - CHANGES\n\n%s\n  NEW     top thing\n\n14.7.1\n  FIXED   middle thing\n\n14.7.0\n  NEW     old thing\n\n14.6.10\n  NEW     older\n" % sm.__version__)
(d / "State").mkdir(exist_ok=True); (d / "State" / "last-seen-version.txt").write_text("14.7.0")
_, text = out_of(sm.show_whats_new)
report("9 what's new shows the versions after the one you had, not older ones", "top thing" in text and "middle thing" in text and "old thing" not in text and "older" not in text, text)
_, text = out_of(sm.show_whats_new)
report("9b shown once", text == "")
(d / "State" / "last-seen-version.txt").write_text("99.9.9")
_, text = out_of(sm.show_whats_new)
report("9c after a downgrade it still shows the top of the list", "top thing" in text)
# 10 low-space warning and holiday hint
_, text = out_of(sm.warn_low_space, clean["Settings"], "Windows")
report("10 enough space: no warning", text == "")
keep = sm.LOW_SPACE_BYTES; sm.LOW_SPACE_BYTES = 10 ** 18
_, text = out_of(sm.warn_low_space, clean["Settings"], "Windows")
report("10b low space: both folders warned", text.count("WARNING: only") == 2, text)
sm.LOW_SPACE_BYTES = keep
hol = dict(clean["Settings"], HolidayMode=True)
gj.write_text(json.dumps({"Settings": hol, "Games": clean["Games"]}, indent=4))
code, text = out_of(sm.cmd_status, argparse.Namespace(), sm.expand_games(sm.load_config(), "Windows"), "Windows")
report("10c holiday mode with the NAS answering: reminder shown", code == 0 and "HOLIDAY MODE is on" in text and "The NAS answers" in text, text[:300])
hol["BackupRoots"] = {"Windows": str(Path(work) / "gone")}
gj.write_text(json.dumps({"Settings": hol, "Games": clean["Games"]}, indent=4))
code, text = out_of(sm.cmd_status, argparse.Namespace(), sm.expand_games(sm.load_config(), "Windows"), "Windows")
report("10d holiday mode away from home: no reminder", code == 0 and "The NAS answers" not in text)
print("\n".join(res))
