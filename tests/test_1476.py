"""14.7.6 checks: fast dashboard reads each record once, pending uploads unchanged in meaning, folder size, packages
not opened needlessly, side-by-side game check equals the one-by-one check, empty-folder refusal no longer stops a
backup, play time, first share shows one-sided settings, progress redraws kept out of the program log."""
import argparse, builtins, contextlib, io, json, logging, os, shutil, sys, zipfile
from datetime import datetime, timedelta
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh, write, read
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work)
res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {str(detail)[:400]}")
fwd = lambda p: str(p).replace(chr(92), "/")
nas = Path(work) / "nas"; nas.mkdir(); local = Path(work) / "local"; local.mkdir()
d = Path(work) / "PC"; shutil.copytree(progdir, d)
names = ["Same", "LocalNewer", "OtherNewer", "Both", "Never"]
src = {n: Path(work) / "saves" / n for n in names}
for n in names: write(str(src[n]), "save.dat", n + "-1", 1000)
st = {"BackupRoots": {"Windows": fwd(nas)}, "FallbackRoots": {"Windows": fwd(local)}, "DeviceNames": {"Windows": "PC"},
      "WaitAfterGameExitSeconds": 0, "ShowProgressWindow": False, "SkipLaunchChecks": True, "SharedConfig": False}
cfg = {"Settings": st, "Games": [{"Name": n, "Source": fwd(src[n])} for n in names]}
(d / "Games.json").write_text(json.dumps(cfg, indent=4))
sm = load(d, "t1476"); quiet(sm)
assert str(sm.SCRIPT_DIR).startswith(str(Path(work)))
sm.launched_by_steam = lambda: False
sys.path.insert(0, str(d)); import healthcheck
conf = lambda: sm.expand_games(sm.load_config(), "Windows")
game = lambda n: [g for g in conf()["Games"] if g["Name"] == n][0]
def out_of(fn, *a, **k):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        r = fn(*a, **k)
    return r, buf.getvalue()
for n in names:
    if n != "Never":
        sm.backup_one_game(game(n), st, "Windows", Path(nas), "PC", False, quiet=True)
        s, det = sm.analyze_for_pull(game(n), st, "Windows", "PC", Path(nas))
        if det: sm.set_base("PC", n, det["remote_digest"])
def other_device_saves(n, text):
    cur = nas / n / "Current"; write(str(cur), "save.dat", text, 5000)
    meta = sm.read_meta(nas / n); meta["digest"] = sm.folder_digest(sm.list_files(cur, [], [])); meta["last_device"] = "Deck"
    sm.write_json_atomic(nas / n / "meta.json", meta)
write(str(src["LocalNewer"]), "save.dat", "LocalNewer-2", 3000)
other_device_saves("OtherNewer", "OtherNewer-deck")
write(str(src["Both"]), "save.dat", "Both-pc", 3000); other_device_saves("Both", "Both-deck")
# ---- 1 side-by-side check gives the same answers as one by one
serial = {n: sm.analyze_for_pull(game(n), st, "Windows", "PC", Path(nas))[0] for n in names}
quick, _ = out_of(sm.analyze_many, [game(n) for n in names], st, "Windows", "PC", Path(nas), "checking")
report("1 side-by-side check = one-by-one check", {n: quick[n][0] for n in names} == serial and serial["Both"] == "conflict", serial)
one, _ = out_of(sm.analyze_many, [game(n) for n in names], dict(st, CheckThreads=1), "Windows", "PC", Path(nas), "checking")
report("1b CheckThreads 1 (and a wrong value) still work", {n: one[n][0] for n in names} == serial
       and len(out_of(sm.analyze_many, [game("Same")], dict(st, CheckThreads="x"), "Windows", "PC", Path(nas), "c")[0]) == 1)
real_analyze = sm.analyze_for_pull
def flaky(g, *a, **k):
    if g["Name"] == "Same": raise OSError("NAS hiccup")
    return real_analyze(g, *a, **k)
sm.analyze_for_pull = flaky
part, _ = out_of(sm.analyze_many, [game(n) for n in names], st, "Windows", "PC", Path(nas), "checking")
sm.analyze_for_pull = real_analyze
report("1c a game whose check fails is left for the caller, the rest are answered", "Same" not in part and len(part) == 4)
# ---- 2 local backups for the dashboard / pending list
for n in ("Same", "LocalNewer"):
    sm.backup_one_game(game(n), st, "Windows", Path(local), "PC", False, True, quiet=True)
(local / "NoCurrent").mkdir(); (local / "NoCurrent" / "meta.json").write_text(json.dumps({"digest": "x"}))
(local / "OnlyLocal" / "Current").mkdir(parents=True); (local / "OnlyLocal" / "Current" / "a").write_text("a")
(local / "OnlyLocal" / "meta.json").write_text(json.dumps({"digest": "only", "last_backup": "2026-12-01T10:00:00", "last_device": "PC"}))
(nas / "MetaNoCurrent").mkdir(); (nas / "MetaNoCurrent" / "meta.json").write_text(json.dumps({"digest": "m"}))
(local / "MetaNoCurrent" / "Current").mkdir(parents=True); (local / "MetaNoCurrent" / "meta.json").write_text(json.dumps({"digest": "m"}))
(local / "stray.txt").write_text("not a folder")
def old_pending():                                  # the 14.7.5 logic, word for word, as the reference
    pending = []
    for folder in sorted(Path(local).iterdir()):
        if not (folder / "Current").exists(): continue
        l = sm.read_meta(folder).get("digest")
        r = sm.read_meta(Path(nas) / folder.name).get("digest") if (Path(nas) / folder.name / "Current").exists() else None
        if l != r: pending.append(folder.name)
    return pending
want = old_pending()
got, _ = out_of(healthcheck.pending_uploads, sm, conf(), "Windows")
report("2 uploads waiting: same list as the old one-by-one logic", got == want and "OnlyLocal" in got and "MetaNoCurrent" in got and "Same" not in got and "NoCurrent" not in got, f"{got} vs {want}")
calls = []
real_meta = sm.read_meta
sm.read_meta = lambda folder: (calls.append(str(folder)), real_meta(folder))[1]
code, text = out_of(healthcheck.dashboard, sm, conf(), "Windows")
sm.read_meta = real_meta
folders = len([p for p in nas.iterdir() if p.is_dir()]) + len([p for p in local.iterdir() if p.is_dir()])
report("2b dashboard reads every record once", code == 0 and len(calls) == folders and len(set(calls)) == folders, f"{len(calls)} reads for {folders} folders")
report("2c dashboard still shows the same things", "NEVER been backed up" in text and "Never" in text and "OnlyLocal is saved locally but not on the NAS yet" in text
       and "Most recent backups" in text and "Local backups use" in text and "games have a backup record" in text, text[-600:])
size_want = sum(p.stat().st_size for p in local.rglob("*") if p.is_file())
report("2d folder size is right", healthcheck.folder_size(local) == (size_want, True), f"{healthcheck.folder_size(local)} vs {size_want}")
# ---- 3 packages on the NAS: only opened when the name does not rule them out
up = nas / sm.NAS_UPDATES; up.mkdir()
(up / "GameSaveManager-v1.0.0.zip").write_bytes(b"not a zip at all")
for ver, fname in (("99.6.10", "GameSaveManager-v99.6.10.zip"), ("99.9.9", "my own name.zip"), ("0.0.1", "old own name.zip")):
    with zipfile.ZipFile(up / fname, "w") as z: z.writestr(f"x/savemanager.py", f'__version__ = "{ver}"\n')
opened = []
real_zip = zipfile.ZipFile
class Spy(real_zip):
    def __init__(self, f, *a, **k): opened.append(Path(f).name); super().__init__(f, *a, **k)
zipfile.ZipFile = Spy
found = sm.newer_on_nas({"Settings": st}, "Windows")
zipfile.ZipFile = real_zip
report("3 newest package found, older-named one not opened", found and found[0] == "99.9.9" and "GameSaveManager-v1.0.0.zip" not in opened
       and "my own name.zip" in opened and "GameSaveManager-v99.6.10.zip" in opened, f"{found} {opened}")
# ---- 4 an empty folder Windows will not remove yet does not stop the backup
g4 = Path(work) / "saves" / "Folders"; write(str(g4 / "sub"), "a.sav", "A", 1000); write(str(g4), "b.sav", "B", 1000)
cfg["Games"].append({"Name": "Folders", "Source": fwd(g4)}); (d / "Games.json").write_text(json.dumps(cfg, indent=4))
sm.backup_one_game(game("Folders"), st, "Windows", Path(nas), "PC", False, quiet=True)
os.remove(g4 / "sub" / "a.sav"); os.rmdir(g4 / "sub"); write(str(g4), "b.sav", "B2", 2000)
real_rmdir = Path.rmdir
def refuse(self):
    if self.name == "sub": raise PermissionError(5, "Access is denied", str(self))
    return real_rmdir(self)
Path.rmdir = refuse
try:
    failed = None
    try: result = sm.backup_one_game(game("Folders"), st, "Windows", Path(nas), "PC", False, quiet=True)
    except Exception as error: failed, result = error, None
finally:
    Path.rmdir = real_rmdir
meta = sm.read_meta(nas / "Folders")
report("4 backup finishes and writes its record although the empty folder stayed", failed is None and read(str(nas / "Folders" / "Current"), "b.sav") == "B2"
       and meta.get("digest") == sm.folder_digest(sm.list_files(g4, [], [])) and (nas / "Folders" / "Current" / "sub").is_dir(), f"{failed} {result}")
sm.remove_empty_folders(nas / "Folders" / "Current")
report("4b the folder goes the next time", not (nas / "Folders" / "Current" / "sub").exists())
# ---- 5 play time
t0 = datetime(2026, 12, 1, 20, 0, 0)
report("5 a session under a minute is not counted", sm.record_session("PC", "Same", t0, t0 + timedelta(seconds=30)) is False and sm.load_playtime("PC") == {})
sm.record_session("PC", "Same", t0, t0 + timedelta(minutes=90)); sm.record_session("PC", "Same", t0 + timedelta(days=1), t0 + timedelta(days=1, minutes=45))
pt = sm.load_playtime("PC")["Same"]
report("5b sessions add up", pt["seconds"] == 135 * 60 and pt["count"] == 2 and len(pt["sessions"]) == 2 and sm.human_duration(pt["seconds"]) == "2 h 15 min", pt)
(nas / sm.NAS_SETTINGS / "Deck" / "2026-12-02" / "State").mkdir(parents=True)
(nas / sm.NAS_SETTINGS / "Deck" / "2026-12-02" / "State" / "Deck-playtime.json").write_text(json.dumps({"Same": {"seconds": 3600, "count": 1, "last": "2026-12-02T22:00:00", "sessions": [["2026-12-02T21:00:00", 3600]]}}))
code, text = out_of(sm.cmd_playtime, argparse.Namespace(game=None), conf(), "Windows")
report("5c playtime adds both devices", code == 0 and "Same:  3 h 15 min" in text and "Deck 1 h 00 min" in text and "PC 2 h 15 min" in text, text)
code, text = out_of(sm.cmd_playtime, argparse.Namespace(game="same"), conf(), "Windows")
report("5d one game: its sessions are listed", text.count("2026-12-0") >= 4 and "Deck" in text, text)
state = sm.load_menu_state("PC")
now = datetime.now()
report("5e status from the last play date", sm.play_status(state, "X", (now - timedelta(days=3)).isoformat()) == "Playing"
       and sm.play_status(state, "X", (now - timedelta(days=40)).isoformat()) == "Not played for 40 days"
       and sm.play_status(state, "X", (now - timedelta(days=200)).isoformat()).startswith("On hold") and sm.play_status(state, "X", None) == "Not played yet")
answers = iter(["13", "f", "4", "", "0"]); builtins.input = lambda p="": next(answers, "0")
_, text = out_of(sm.game_menu, game("Same"), conf(), "Windows")
report("5f game menu 13 sets Finished; Details shows play time and status", sm.play_status(sm.load_menu_state("PC"), "Same", None) == "Finished"
       and "Play time here   : 2 h 15 min in 2 session(s)" in text and "Status           : Finished" in text and "13  Status:" in text, text[-500:])
got_sessions = []
real_record = sm.record_session
sm.record_session = lambda dev, name, a, b, *rest: (got_sessions.append((dev, name, a, b)), False)[1]
ran = Path(work) / "ran.txt"
sm.cmd_launch(argparse.Namespace(game="Same", command=["--", sys.executable, "-c", f"open({str(ran)!r},'w').write('ran')"], force_nas=False), conf(), "Windows")
sm.record_session = real_record
report("5g the launch wrapper times the game", ran.exists() and len(got_sessions) == 1 and got_sessions[0][:2] == ("PC", "Same") and got_sessions[0][2] <= got_sessions[0][3], got_sessions)
# ---- 6 first share: settings that only one side has
nas2 = Path(work) / "nas2"; nas2.mkdir()
def device(tag, games, extra=None):
    folder = Path(work) / tag; shutil.copytree(progdir, folder)
    s = {"BackupRoots": {"Windows": fwd(nas2), "SteamDeck": fwd(nas2)}, "DeviceNames": {"Windows": "PC", "SteamDeck": "Deck"}}; s.update(extra or {})
    (folder / "Games.json").write_text(json.dumps({"Settings": s, "Games": games}, indent=4))
    m = load(folder, "t1476" + tag); quiet(m); m.launched_by_steam = lambda: False
    return folder, m
def share(m, plat, answers=None, interactive=False):
    it = iter(answers or []); builtins.input = lambda p="": next(it)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        out = m.share_settings(m.load_config()["Settings"], plat, interactive=interactive)
    return out, buf.getvalue()
gjson = lambda folder: json.loads((folder / "Games.json").read_text())
pcf, pcm = device("P2", [{"Name": "Emu", "SwitchSource": "C:/switch"}, {"Name": "Plain", "Source": "C:/p"}])
share(pcm, "Windows")
deck_games = [{"Name": "Emu", "SwitchSource": "C:/switch", "Source": "C:/old", "SourceSteamDeck": "/deck/old"}, {"Name": "Plain", "Source": "C:/p"}, {"Name": "DeckOnly", "Source": "C:/d"}]
dkf, dkm = device("D2", deck_games, {"VersionCount": 30})
before = (dkf / "Games.json").read_bytes(); nas_before = (nas2 / "_GameSaveManager shared" / "Games.json").read_bytes()
report("6 one_sided lists settings inside shared games only", sorted(" > ".join(p) + ":" + s for p, s, _ in dkm.one_sided(gjson(dkf), gjson(pcf)))
       == ["Games > Emu > Source:here", "Games > Emu > SourceSteamDeck:here", "Settings > VersionCount:here"], dkm.one_sided(gjson(dkf), gjson(pcf)))
out, text = share(dkm, "SteamDeck")
report("6b outside the menu the first share waits", out == [] and (dkf / "Games.json").read_bytes() == before and (nas2 / "_GameSaveManager shared" / "Games.json").read_bytes() == nas_before)
out, text = share(dkm, "SteamDeck", answers=[""], interactive=True)
report("6c Enter = decide later: nothing saved, the settings were shown", (nas2 / "_GameSaveManager shared" / "Games.json").read_bytes() == nas_before
       and "Games > Emu > Source" in text and "would be added to the shared copy" in text, text)
out, text = share(dkm, "SteamDeck", answers=["r", "y", "n", "y"], interactive=True)
shared = json.loads((nas2 / "_GameSaveManager shared" / "Games.json").read_text())
emu = {g["Name"]: g for g in shared["Games"]}["Emu"]
report("6d R: the one refused is left out, the others and the Deck-only game are shared", "Source" not in emu and emu.get("SourceSteamDeck") == "/deck/old"
       and shared["Settings"].get("VersionCount") == 30 and "DeckOnly" in [g["Name"] for g in shared["Games"]], f"{emu} {text[-200:]}")
share(pcm, "Windows")
pemu = {g["Name"]: g for g in gjson(pcf)["Games"]}["Emu"]
report("6e the other device gets exactly that (no old key comes back)", "Source" not in pemu and pemu.get("SourceSteamDeck") == "/deck/old" and "DeckOnly" in [g["Name"] for g in gjson(pcf)["Games"]], pemu)
dk3f, dk3m = device("D3", deck_games)
nas3_before = (nas2 / "_GameSaveManager shared" / "Games.json").read_bytes()
out, text = share(dk3m, "SteamDeck", answers=["k"], interactive=True)
emu = {g["Name"]: g for g in json.loads((nas2 / "_GameSaveManager shared" / "Games.json").read_text())["Games"]}["Emu"]
report("6f K keeps them all (the behaviour before 14.7.6)", emu.get("Source") == "C:/old" and "would be ADDED here" in text, emu)
# ---- 7 program log: progress redraws are not problem lines
class Catch(logging.Handler):
    def __init__(self): super().__init__(); self.lines = []
    def emit(self, r): self.lines.append(r.getMessage())
catch = Catch(); sm.plog.addHandler(catch)
tee = sm._ProgramLogTee(io.StringIO())
tee.write("\r/  Sending  36/218  Deus Ex The Missing Link  (4s)\r-  Sending  37/218  Crash 2  (4s)\r" + " " * 40 + "\rNothing to send.\n")
tee.write("\r|  Checking  3/9  Crash 1\r" + " " * 30 + "\rBackup failed: NAS not reachable\n")
tee.write("Could not copy file\r\n")
screen = [l for l in catch.lines if l.startswith("SCREEN")]
report("7 only real problem lines reach the program log", screen == ["SCREEN   Backup failed: NAS not reachable", "SCREEN   Could not copy file"], screen)
print("\n".join(res))
