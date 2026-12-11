"""14.7.3 checks: versions compare / extract, export, testrules, space, schema, other device's version, multi-value
pasted paths, rollback message, menus keep their numbers. Synthetic data in the work folder only."""
import io, json, os, shutil, sys, contextlib, argparse, builtins, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work)
res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {str(detail)[:300]}")
BS = chr(92)
nas = Path(work) / "nas"; nas.mkdir(); local = Path(work) / "local"; local.mkdir(); src = Path(work) / "saves" / "Alpha"; src.mkdir(parents=True)
for name, text in (("slot1.sav", "one"), ("slot2.sav", "two"), ("cache/tmp.bin", "x"), ("config.ini", "c")):
    (src / name).parent.mkdir(parents=True, exist_ok=True); (src / name).write_text(text)
d = Path(work) / "PC"; shutil.copytree(progdir, d)
fwd = lambda p: str(p).replace(BS, "/")
cfg = {"Settings": {"BackupRoots": {"Windows": fwd(nas)}, "FallbackRoots": {"Windows": fwd(local)}, "DeviceNames": {"Windows": "PC"}},
       "Games": [{"Name": "Alpha", "Source": fwd(src), "Exclude": ["cache/*"]}, {"Name": "Beta", "Source": fwd(Path(work) / "none")}]}
(d / "Games.json").write_text(json.dumps(cfg, indent=4))
sm = load(d, "t1473"); quiet(sm)
assert str(sm.SCRIPT_DIR).startswith(str(Path(work)))
sm.launched_by_steam = lambda: False
def run(fn, **kw):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        r = fn(argparse.Namespace(**kw), sm.expand_games(sm.load_config(), "Windows"), "Windows")
    return r, buf.getvalue()
V = nas / "Alpha" / "Versions"
for name, files in (("2026-12-01__10-00-00__PC", {"slot1.sav": "one", "slot2.sav": "two"}),
                    ("2026-12-05__10-00-00__Deck", {"slot1.sav": "ONE!", "slot3.sav": "three"})):
    for f, t in files.items(): (V / name).mkdir(parents=True, exist_ok=True); (V / name / f).write_text(t)
(V / "2026-12-01__10-00-00__PC" / "PINNED.txt").write_text("boss")
# 1 numbered list + compare
code, text = run(sm.cmd_versions, game="Alpha")
report("1 versions are numbered, newest first", code == 0 and "  1  2026-12-05" in text and "  2  2026-12-01" in text and "--compare" in text, text)
code, text = run(sm.cmd_versions, game="Alpha", compare=["2", "1"])
report("1b compare: added / removed / changed / same", code == 0 and "Added (1):" in text and "slot3.sav" in text and "Removed (1):" in text
       and "slot2.sav" in text and "Changed (1):" in text and "The same: 0" in text and "PINNED" not in text, text)
code, text = run(sm.cmd_versions, game="Alpha", compare=["9", "1"])
report("1c compare with a wrong number says so", code == 1 and "Pick two versions" in text)
# 2 extract
out = Path(work) / "look"
snap = sorted((str(p), p.stat().st_mtime) for p in V.rglob("*"))
code, text = run(sm.cmd_versions, game="Alpha", extract=["2", str(out)])
report("2 extract copies one version (without PINNED.txt)", code == 0 and sorted(p.name for p in out.iterdir()) == ["slot1.sav", "slot2.sav"], text)
code, text = run(sm.cmd_versions, game="Alpha", extract=["1", str(out)])
report("2b extract into a non-empty folder is refused", code == 1 and "not empty" in text and sorted(p.name for p in out.iterdir()) == ["slot1.sav", "slot2.sav"])
report("2c backups untouched", snap == sorted((str(p), p.stat().st_mtime) for p in V.rglob("*")))
# 3 export
before = sorted((str(p), p.stat().st_mtime) for p in src.rglob("*"))
code, text = run(sm.cmd_export, game="Alpha", to=None)
zips = list((d / "Backups" / "Exports").glob("Alpha-*.zip"))
names = sorted(zipfile.ZipFile(zips[0]).namelist()) if zips else []
report("3 export zips the save with the game's rules", code == 0 and names == ["config.ini", "slot1.sav", "slot2.sav"], f"{names} {text}")
report("3b export leaves the save alone", before == sorted((str(p), p.stat().st_mtime) for p in src.rglob("*")))
code, text = run(sm.cmd_export, game="Beta", to=None)
report("3c no save folder: says so", code == 1 and "no save folder" in text)
code, text = run(sm.cmd_export, game="Nothing", to=None)
report("3d unknown game: says so", code == 1 and "No game matched" in text)
# 4 testrules
code, text = run(sm.cmd_testrules, game="Alpha", include=None, exclude=None)
report("4 testrules: counted now / left out", code == 0 and "Counted now: 3" in text and "left out: cache/tmp.bin" in text, text)
code, text = run(sm.cmd_testrules, game="Alpha", include=["*.sav"], exclude=None)
report("4b trial include: would be left out listed", code == 0 and "would be left out (1)" in text and "config.ini" in text and "Nothing was changed" in text, text)
code, text = run(sm.cmd_testrules, game="Alpha", include=None, exclude=[])
report("4c trial with no exclude: cache file would be added", code == 0 and "would be added (1)" in text and "cache/tmp.bin" in text, text)
report("4d Games.json unchanged", json.loads((d / "Games.json").read_text()) == cfg)
# 5 space
(nas / "Alpha" / "Current").mkdir(); (nas / "Alpha" / "Current" / "slot1.sav").write_text("x" * 5000)
(nas / "Small" / "Current").mkdir(parents=True); (nas / "Small" / "Current" / "a").write_text("y")
(nas / "_GameSaveManager shared").mkdir()
code, text = run(sm.cmd_space, local=False, top=15)
lines = [l for l in text.splitlines() if l.strip().endswith(("Alpha", "Small"))]
report("5 space: biggest first, versions apart, kept count, shared folder skipped", code == 0 and len(lines) == 2 and lines[0].endswith("Alpha")
       and "2 game folder(s)" in text and "_GameSaveManager" not in text and "     2  Alpha" in lines[0], text)
# 6 schema
code, text = run(sm.cmd_schema)
schema = json.loads((d / "Games.schema.json").read_text(encoding="utf-8"))
props = schema["properties"]["Games"]["items"]["properties"]
report("6 schema written with game and setting keys", code == 0 and "SourceSteamDeck" in props and "Process" in props and "PerFileSource" in props
       and "VersionCount" in schema["properties"]["Settings"]["properties"] and "HolidayMode" in schema["properties"]["Settings"]["properties"])
g = json.loads((d / "Games.json").read_text()); g = {"$schema": "./Games.schema.json", **g}; (d / "Games.json").write_text(json.dumps(g, indent=4))
code, text = run(sm.cmd_status)
report("6b a $schema line in Games.json does no harm", code == 0 and sm.config_typos(sm.read_games_json()[0]) == [] and sm.config_notes(sm.read_games_json()[0]) == [], text[-200:])
(d / "Games.json").write_text(json.dumps(cfg, indent=4))
# 7 versions of the other device
sm.note_version_on_nas(cfg["Settings"], "Windows")
mine = json.loads((nas / sm.NAS_SETTINGS / "PC" / "version.json").read_text())
(nas / sm.NAS_SETTINGS / "Deck").mkdir(parents=True); (nas / sm.NAS_SETTINGS / "Deck" / "version.json").write_text(json.dumps({"version": "14.7.0", "when": "2026-12-06T20:28:35"}))
code, text = run(sm.cmd_status)
report("7 status: the other device's older version is named", mine["version"] == sm.__version__ and "Deck runs 14.7.0" in text and "older" in text and "PC runs" not in text, text)
(nas / sm.NAS_SETTINGS / "Deck" / "version.json").write_text(json.dumps({"version": sm.__version__}))
code, text = run(sm.cmd_status)
report("7b same version: said so", "Deck runs the same version" in text)
# 8 pasted paths, several on one line
gj = d / "Games.json"
raw = ('{\r\n    "Settings": {"BackupRoots": {"Windows": "%s"}},\r\n    "Games": [\r\n        {"Name": "Alpha", "Source": "C:\\Saves\\A", "Process": "a"},\r\n'
       '        {"Name": "Beta", "Locations": ["C:\\temp\\new", "%%APPDATA%%\\b"], "Note": "say \\"hi\\""}\r\n    ]\r\n}\r\n') % fwd(nas)
gj.write_bytes(raw.encode())
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    loaded = sm.load_config()
games = {x["Name"]: x for x in loaded["Games"]}
report("8 several pasted paths on one line are fixed, other text kept", games["Alpha"]["Source"] == "C:" + BS + "Saves" + BS + "A"
       and games["Beta"]["Locations"] == ["C:" + BS + "temp" + BS + "new", "%APPDATA%" + BS + "b"] and games["Beta"]["Note"] == 'say "hi"'
       and "fixed on 2 line(s)" in buf.getvalue(), buf.getvalue())
gj.write_text(json.dumps(cfg, indent=4))
# 9 rollback says what it puts back
ub = sm.UPGRADE_BACKUPS / "v14.7.0_20261207-000000"; ub.mkdir(parents=True)
(ub / "savemanager.py").write_text('__version__ = "14.7.0"\n')
keep = (d / "savemanager.py").read_bytes()
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    sm.cmd_upgrade(argparse.Namespace(rollback=True, source=None), sm.load_config(), "Windows")
report("9 rollback names the version it puts back", "Putting back version 14.7.0" in buf.getvalue(), buf.getvalue())
(d / "savemanager.py").write_bytes(keep)
# 10 menus: old numbers unchanged, new items at the end
answers = iter(["", ""]); builtins.input = lambda p="": next(answers, "")
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    sm.tools_menu(sm.expand_games(sm.load_config(), "Windows"), "Windows")
menu = [l.strip() for l in buf.getvalue().splitlines() if l.strip()[:2].strip().isdigit()]
number_of = {l.split(None, 1)[1]: int(l.split(None, 1)[0]) for l in menu if l.split(None, 1)[0].isdigit()}   # 14.8.12: headings
key = lambda start: next((v for k, v in number_of.items() if k.startswith(start)), None)
new3 = [key("Space used"), key("Support bundle"), key("Games.json key")]
old = [key("Status (is everything OK?)"), key("Show the Steam launch option")]
report("10 Tools menu: the 14.7.3 items numbered after every older item, in order (shown under headings)",
       None not in new3 + old and new3 == [new3[0], new3[0] + 1, new3[0] + 2] and max(old) < new3[0]
       and sorted(number_of.values()) == list(range(1, len(number_of) + 1)), number_of)
answers = iter(["0"]); builtins.input = lambda p="": next(answers, "0")
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    sm.game_menu(sm.expand_games(sm.load_config(), "Windows")["Games"][0], sm.expand_games(sm.load_config(), "Windows"), "Windows")
gm = buf.getvalue()
report("10b game menu: 1-10 as before, 11 and 12 added", " 9  Undo the last restore" in gm and "10  Pin / unpin a version" in gm and "11  List versions" in gm and "12  Export" in gm)
print("\n".join(res))
# 11 (14.7.4) old day-month-year version names sort by their real date
res.clear()
(V / "27-09-2026__20-25-24__966").mkdir(); (V / "27-09-2026__20-25-24__966" / "slot1.sav").write_text("old")
code, text = run(sm.cmd_versions, game="Alpha")
rows = [l for l in text.splitlines() if "file(s)" in l]
report("11 old day-month-year folder is listed last, date shown year first", len(rows) == 3 and "2026-12-05" in rows[0] and "2026-12-01" in rows[1]
       and "2026-09-27 20:25:24" in rows[2], text)
print("\n".join(res))
