"""14.7.0 checks: shared Games.json / MyIDs.json / title lists through <NAS>/_GameSaveManager shared."""
import io, json, os, shutil, subprocess, sys, contextlib, builtins
sys.path.insert(0, os.path.dirname(__file__))
from common import load, quiet, fresh
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work)
res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {detail}")
nas = Path(work) / "nas"; nas.mkdir()
settings = {"BackupRoots": {"Windows": str(nas), "SteamDeck": str(nas)},
            "DeviceNames": {"Windows": "PC", "SteamDeck": "Deck"}, "VersionCount": 15}
def make(dev, games, ids=None, extra=None):
    d = Path(work) / dev; shutil.copytree(progdir, d, ignore=shutil.ignore_patterns("Logs", "State", "__pycache__", "Backups"))
    s = json.loads(json.dumps(settings)); s.update(extra or {})
    (d / "Games.json").write_text(json.dumps({"Settings": s, "Games": games}, indent=4))
    if ids is not None: (d / "MyIDs.json").write_text(json.dumps(ids))
    sm = load(d, "t1470" + dev); quiet(sm); return d, sm
def games(d): return json.loads("\n".join(l for l in (d / "Games.json").read_text().splitlines() if not l.startswith("#")))
def names(d): return [g["Name"] for g in games(d)["Games"]]
def share(sm, plat, answers=None, interactive=False):
    cfg = sm.load_config()
    if answers is not None:
        it = iter(answers); builtins.input = lambda p="": next(it)
    sm.launched_by_steam = lambda: False
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        out = sm.share_settings(cfg["Settings"], plat, interactive=interactive)
    return out, buf.getvalue()
pc, smp = make("PC", [{"Name": "Alpha", "Source": "C:/a"}, {"Name": "Beta", "Source": "C:/b"}], {"SteamUserID": "111"},
               {"DeviceName": "MyPC"})
deck, smd = make("Deck", [{"Name": "Alpha", "Source": "C:/a", "SourceSteamDeck": "/deck/a"}, {"Name": "Gamma", "Source": "C:/g"},
                          {"Name": "Beta", "Source": "C:/b-old"}])
# 1 first device seeds the NAS; local-only setting stays home
share(smp, "Windows")
shared = json.loads((nas / "_GameSaveManager shared" / "Games.json").read_text())
report("1 first device puts its files on the NAS", names(pc) == ["Alpha", "Beta"] and [g["Name"] for g in shared["Games"]] == ["Alpha", "Beta"]
       and (nas / "_GameSaveManager shared" / "MyIDs.json").exists())
report("1b DeviceName (local-only) not shared", "DeviceName" not in shared["Settings"])
# 2 second device, different file: not interactive -> waits
out, _ = share(smd, "SteamDeck")
report("2 first share on 2nd device waits for the menu when copies differ", names(deck) == ["Alpha", "Gamma", "Beta"] and "Games.json" not in out)
# 2b interactive, pick S (shared wins disagreements), union kept
out, text = share(smd, "SteamDeck", answers=["s", "k"], interactive=True)      # 14.7.6: K = keep the settings only one side has
gd = {g["Name"]: g for g in games(deck)["Games"]}
report("2b union kept, shared copy wins disagreements", set(gd) == {"Alpha", "Beta", "Gamma"} and gd["Beta"]["Source"] == "C:/b"
       and gd["Alpha"].get("SourceSteamDeck") == "/deck/a", text[-300:])
report("2c Deck got PC's MyIDs.json", json.loads((deck / "MyIDs.json").read_text()).get("SteamUserID") == "111")
# 3 PC picks up the merge
share(smp, "Windows")
gp = {g["Name"]: g for g in games(pc)["Games"]}
report("3 PC gets Gamma and Alpha's Deck path", "Gamma" in gp and gp["Alpha"].get("SourceSteamDeck") == "/deck/a")
report("3b PC kept its DeviceName", games(pc)["Settings"].get("DeviceName") == "MyPC")
# 4 different changes on each device both kept
g = games(pc); g["Games"].append({"Name": "Delta", "Source": "C:/d"}); (pc / "Games.json").write_text(json.dumps(g))
g = games(deck); g["Settings"]["VersionCount"] = 30; (deck / "Games.json").write_text(json.dumps(g))
share(smp, "Windows"); share(smd, "SteamDeck"); share(smp, "Windows")
report("4 PC's new game and Deck's new setting both end up on both", "Delta" in names(deck) and games(pc)["Settings"]["VersionCount"] == 30
       and games(deck)["Settings"]["VersionCount"] == 30)
# 5 same field changed on both: each keeps its own on that run, logged, history kept
g = games(pc); [x.update(Source="C:/pc-new") for x in g["Games"] if x["Name"] == "Gamma"]; (pc / "Games.json").write_text(json.dumps(g))
g = games(deck); [x.update(Source="C:/deck-new") for x in g["Games"] if x["Name"] == "Gamma"]; (deck / "Games.json").write_text(json.dumps(g))
share(smp, "Windows"); out, text = share(smd, "SteamDeck")
src = {x["Name"]: x for x in games(deck)["Games"]}["Gamma"]["Source"]
hist = list((nas / "_GameSaveManager shared" / "history").glob("Games.json.*.json"))
report("5 both changed same setting: this device's kept, listed, older copy in history", src == "C:/deck-new" and "both devices changed" in text and hist)
share(smp, "Windows")
report("5b after that the PC follows the shared value (no ping-pong)", {x["Name"]: x for x in games(pc)["Games"]}["Gamma"]["Source"] == "C:/deck-new")
# 6 deletion on one side, other unchanged
g = games(pc); g["Games"] = [x for x in g["Games"] if x["Name"] != "Delta"]; (pc / "Games.json").write_text(json.dumps(g))
share(smp, "Windows"); share(smd, "SteamDeck")
report("6 game removed on PC is removed on Deck", "Delta" not in names(deck))
# 7 NAS unreachable / holiday / off
saved = (deck / "Games.json").read_text()
cfg = games(deck); cfg["Settings"]["HolidayMode"] = True
report("7 holiday mode: nothing shared", smd.share_settings(cfg["Settings"], "SteamDeck") == [] and (deck / "Games.json").read_text() == saved)
cfg = games(deck); cfg["Settings"]["SharedConfig"] = {"SteamDeck": False}
report("7b SharedConfig off for the Deck: nothing shared", smd.shared_folder(cfg["Settings"], "SteamDeck") is None)
cfg = games(deck); cfg["Settings"]["BackupRoots"]["SteamDeck"] = str(Path(work) / "gone")
report("7c NAS not reachable: nothing shared", smd.share_settings(cfg["Settings"], "SteamDeck") == [])
# 8 damaged NAS copy left alone
sp = nas / "_GameSaveManager shared" / "Categories.json"; sp.write_text("{ broken")
(pc / "Categories.json").write_text(json.dumps({"Alpha": "RPG"}))
out, text = share(smp, "Windows")
report("8 damaged NAS file left alone, said so", sp.read_text() == "{ broken" and "damaged" in text)
sp.unlink()
# 9 notes lines in Games.json: since 15.9.28 they stay whoever saves it (tests/test_notes_kept.py)
g = games(pc); g["Games"].append({"Name": "Epsilon", "Source": "C:/e"}); (pc / "Games.json").write_text(json.dumps(g))
share(smp, "Windows")
raw = (deck / "Games.json").read_text(); (deck / "Games.json").write_text("# my note\n" + raw)
share(smd, "SteamDeck")
report("9 Games.json with # notes: they stay outside the menu", (deck / "Games.json").read_text().startswith("# my note"))
share(smd, "SteamDeck", answers=["y"], interactive=True)
report("9b and in the menu it is updated (backup kept)", "Epsilon" in names(deck) and any((deck / "Backups" / "Games.json").glob("Games.json.bak-*")))
# 10 whole program: 'share' and 'status' commands, and edit_games_json shares at once
r = subprocess.run([sys.executable, str(pc / "savemanager.py"), "--os", "Windows", "share"], capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL)
report("10 'share' command runs", r.returncode == 0 and "Everything is in step" in r.stdout, (r.stdout + r.stderr)[-400:])
r = subprocess.run([sys.executable, str(pc / "savemanager.py"), "--os", "Windows", "status"], capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL)
report("10b status shows shared settings", "Shared settings: on" in r.stdout, (r.stdout + r.stderr)[-400:])
smp.SHARED["platform"] = "Windows"
smp.edit_games_json(lambda d: d["Games"].append({"Name": "Zeta", "Source": "C:/z"}))
shared = json.loads((nas / "_GameSaveManager shared" / "Games.json").read_text())
report("10c adding a game shares it straight away", any(x["Name"] == "Zeta" for x in shared["Games"]))
print("\n".join(res))
