"""15.3.0 checks: Switch names from ROM file names (shown in brackets, searched, nothing renamed); Big Picture on Windows opens the
gaming-mode menu; quiver (missing, no program, moved, not played; a whole AppData folder is never a save place; --fix changes only
Games.json); RomM links by itself only certain matches (title ID), never a match by name."""
import argparse, contextlib, io, json, os, shutil, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work)
res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {' / '.join(str(detail).split(chr(10)))[:400]}")
w = Path(work); d = w / "PC"; shutil.copytree(progdir, d)
roms = w / "roms"; roms.mkdir()
for name in ("Kirby and the Forgotten Land [01004D300C5AE000].xci", "DREDGE [01008CD0172D6800][Update 1.3.0].nsp", "Golf Story [0100779004172000][v0].nsp"):
    (roms / name).write_text("x")
os.environ["GSM_SWITCH_GAMES"] = str(roms)
home = w / "home"; (home / "Roaming").mkdir(parents=True); (home / "Local").mkdir()
os.environ.update(APPDATA=str(home / "Roaming"), LOCALAPPDATA=str(home / "Local"), USERPROFILE=str(home), HOME=str(home))
fwd = lambda p: str(p).replace("\\", "/")
(d / "Games.json").write_text(json.dumps({"Settings": {"DeviceNames": {"Windows": "PC"}, "SharedConfig": False}, "Games": []}))
sm = load(d, "t1530"); quiet(sm); sys.path.insert(0, str(d))
for m in ("quiver", "romm"): sys.modules.pop(m, None)
import quiver, romm
assert str(sm.SCRIPT_DIR).startswith(str(w)) and quiver.__file__.startswith(str(d)) and romm.__file__.startswith(str(d))

report("1 version 15.3.0 or newer; quiver.py is a program file; QuiverFolder is a known setting",
       sm.version_key(sm.__version__) >= sm.version_key("15.3.0") and "quiver.py" in sm.PROGRAM_FILES and "QuiverFolder" in sm.KNOWN_SETTING_KEYS)

# ---- Switch names
kirby = {"Name": "Switch - 01004D300C5AE000", "SwitchTitleID": "01004D300C5AE000"}
dredge = {"Name": "Switch - 01008CD0172D6000", "SwitchTitleID": "01008CD0172D6000"}
named = {"Name": "Switch - Golf Story", "SwitchTitleID": "0100779004172000"}
unknown = {"Name": "Switch - 0100FFFFFFFFE000", "SwitchTitleID": "0100FFFFFFFFE000"}
report("2a a game called by its number gets the name of its ROM file", sm.also_known(kirby) == "Kirby and the Forgotten Land", sm.also_known(kirby))
report("2b an update's file names its game (…800 -> …000)", sm.also_known(dredge) == "DREDGE", sm.also_known(dredge))
report("2c a game with a name of its own, or with no ROM file, gets nothing", sm.also_known(named) == "" and sm.also_known(unknown) == "")
report("2d lists show it in brackets; the name itself is not changed", "(Kirby and the Forgotten Land)" in sm.marks({"flags": {}}, kirby) and kirby["Name"] == "Switch - 01004D300C5AE000", sm.marks({"flags": {}}, kirby))
report("2e it is found by that name", [g["Name"] for g in sm.find_games([kirby, dredge, unknown], "forgotten land")] == [kirby["Name"]])
report("2f kept a day in State/switch-names.json", json.loads((d / "State" / "switch-names.json").read_text())["names"].get("01004D300C5AE000") == "Kirby and the Forgotten Land")

# ---- Big Picture
saved = {k: os.environ.pop(k, None) for k in ("SteamTenfoot", "SteamGamepadUI", "SAVEMANAGER_BIG", "GAMESCOPE_WAYLAND_DISPLAY", "XDG_CURRENT_DESKTOP")}
plain = sm.gaming_mode()
os.environ["SteamTenfoot"] = "1"; big = sm.gaming_mode()
os.environ["SAVEMANAGER_BIG"] = "0"; off = sm.gaming_mode()
os.environ.pop("SteamTenfoot"); os.environ.pop("SAVEMANAGER_BIG")
report("3 Big Picture (SteamTenfoot=1) on Windows opens the gaming-mode menu; SAVEMANAGER_BIG=0 still switches it off; otherwise the desktop menu",
       (big is True and off is False and plain is False) if sys.platform.startswith("win") else True, (plain, big, off))

# ---- quiver
Q = w / "Quiver Launcher"
def port(rel, saves=None, exe=None, files=None, when=None):
    p = Q / rel; p.mkdir(parents=True, exist_ok=True)
    if saves is not None:
        (p / "recomplauncher.json").write_text(json.dumps({"name": rel.split("/")[-1].split("-")[0], "saves": saves, "start": {"program": [exe] if exe else []}}))
    else:
        (p / ".quiver-version").write_text("v1")
    for f, text in (files or {}).items():
        x = p / f; x.parent.mkdir(parents=True, exist_ok=True); x.write_text(text)
        if when:
            os.utime(x, (when, when))
    return p
a = port("Ports/PS3/AlphaGame-AlphaPort", ["{install}/save"], "alpha.exe", {"save/slot.sav": "a", "alpha.exe": ""})
b = port("BetaGame-BetaPort", ["{install}/saves"], "beta.exe", {"saves/s.dat": "b", "beta.exe": ""})
old = time.time() - 30 * 86400
c_old = port("Ports/GCN/GammaGame-OldPort", ["{install}/saves"], "gold.exe", {"saves/g.dat": "old"}, old)
c_new = port("Ports/GCN/GammaGame-NewPort", ["{install}/save"], "gnew.exe", {"save/g.dat": "new", "gnew.exe": ""})
e = port("Ports/PS1/EpsilonGame-EpsilonPc", ["{data}/memory-cards", "{data}/quicksave_*.mcd"], "eps.exe", {"eps.exe": ""})
z = port("Ports/N64/ZetaGame-ZetaPort", ["{install}/saves"], "zeta.exe", {"zeta.exe": ""})
(home / "Roaming" / "Other PC Game").mkdir(); (home / "Roaming" / "Other PC Game" / "save.dat").write_text("pc")
games = [{"Name": "yRecomp_BetaGame", "Source": str(b / "saves")},
         {"Name": "yRecomp_GammaGame", "Source": str(c_old / "saves"), "Process": "gold"},
         {"Name": "Other PC Game", "Source": str(home / "Roaming" / "Other PC Game"), "Process": "other"}]
(d / "Games.json").write_text(json.dumps({"Settings": {"DeviceNames": {"Windows": "PC"}, "SharedConfig": False, "QuiverFolder": str(Q)}, "Games": games}, indent=2))
config = sm.load_config()
results = {(r[1]["name"], r[0]): r for r in quiver.check(sm, {"Settings": config["Settings"], "Games": games}, "Windows", Q)}
kinds = {k for k in results}
report("4a a played port that is not in Games.json: MISSING, with its save folder and program", ("AlphaGame", "missing") in kinds
       and str(a / "save") in results[("AlphaGame", "missing")][3] and "alpha" in results[("AlphaGame", "missing")][3], sorted(kinds))
report("4b an entry with no program name: NO PROGRAM (the watcher cannot see it)", ("BetaGame", "program") in kinds)
report("4c a newer port of the same game, played more recently: MOVED? to its save folder", ("GammaGame", "moved") in kinds, sorted(kinds))
report("4d a port with no save yet: NOT PLAYED, nothing offered", ("ZetaGame", "unplayed") in kinds and results[("ZetaGame", "unplayed")][4] is None)
report("4e a whole AppData folder is never a save place (a PC game saving there is not taken for this port)",
       not any(r[2] == "Other PC Game" for r in results.values()) and ("EpsilonGame", "unplayed") in kinds, sorted(kinds))
answers = iter(["y", "y", "y", "y", "y"])
sm.ask = lambda prompt: next(answers, "n")
with contextlib.redirect_stdout(io.StringIO()) as out:
    quiver.run(sm, config, "Windows", argparse.Namespace(fix=True, folder=None))
after = {g["Name"]: g for g in json.loads((d / "Games.json").read_text(encoding="utf-8"))["Games"]}
report("5a --fix: the missing port is added with its save folder and program", after.get("yRecomp_AlphaGame", {}).get("Source") == str(a / "save")
       and after["yRecomp_AlphaGame"].get("Process") == "alpha", list(after))
report("5b --fix: the program name is set", after["yRecomp_BetaGame"].get("Process") == "beta")
report("5c --fix: the moved game now uses the new port's save folder; no save was copied or deleted",
       after["yRecomp_GammaGame"]["Source"] == str(c_new / "save") and (c_old / "saves" / "g.dat").read_text() == "old" and (c_new / "save" / "g.dat").read_text() == "new")
report("5d --fix: other games untouched; a dated copy of Games.json was kept", after["Other PC Game"] == games[2] and any((d / "Backups" / "Games.json").glob("*")))

# ---- RomM: only certain matches are linked by itself
class FakeApi:
    def call(self, method, path, query=None, body=None, files=None, raw=False):
        if path == "/api/platforms":
            return [{"id": 1, "slug": "switch"}]
        if path == "/api/roms":
            return {"items": [{"id": 11, "title_id": "01004D300C5AE000", "name": "Kirby", "platform_slug": "switch"},
                              {"id": 12, "title_id": "", "name": "Golf Story", "fs_name": "Golf Story.nsp", "platform_slug": "switch"}]}
        if path == "/api/saves": return [{"id": 1}]      # 16.1: somebody's save of Golf Story is there: then a name alone is not enough
        return {}
data = {"address": "x", "token": "y", "links": {}, "base": {}}
saved_links = []
romm.save = lambda sm_, data_: saved_links.append(dict(data_["links"]))
romm.save_payload = lambda sm_, game, settings, platform, link=None: ({"kind": "folder", "stem": game["Name"]}, None)
sm.available_games = lambda games_, settings, platform: games_
switch_prefix = next((p for p, s in romm.PLATFORM_OF_PREFIX if "switch" in s), None)
golf = {"Name": "Switch - Golf Story", "SwitchTitleID": "0100779004172001"}
linked, maybe = romm.sure_links(sm, FakeApi(), data, [kirby, golf], {}, "Windows")
report("6a RomM: the same Switch title ID is linked by itself", linked == [kirby["Name"]] and data["links"][kirby["Name"]]["rom_id"] == 11 and saved_links, (linked, data["links"]))
report("6b RomM: a match by name only is NOT linked by itself when RomM has a save of it, only counted", golf["Name"] not in data["links"] and maybe == 1, (maybe, switch_prefix))
print("\n".join(res))
