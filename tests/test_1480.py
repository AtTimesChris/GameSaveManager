"""14.8.0 checks: grouped backup folders. Nothing changes until a root is grouped; after 'layout --apply' every
feature finds the moved backups (backup, pull, Sync all, local-to-NAS sync, versions, status, dashboard, repair, space);
a half-done move and --undo lose nothing; --apply refuses while another device is on an older version."""
import argparse, builtins, contextlib, io, json, os, shutil, sys, time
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
names = ["Plain Game", "Switch - Metroid", "Switch - Zelda", "DuckStation - Card_1", "zEmu_PS2 - PCSX2", "Switch - Busy", "Other Plain"]
src = {n: Path(work) / "saves" / n.replace(" ", "_") for n in names}
for n in names: write(str(src[n]), "save.dat", n + "-1", 1000)
st = {"BackupRoots": {"Windows": fwd(nas)}, "FallbackRoots": {"Windows": fwd(local)}, "DeviceNames": {"Windows": "PC", "SteamDeck": "Deck"},
      "WaitAfterGameExitSeconds": 0, "ShowProgressWindow": False, "SharedConfig": False}
cfg = {"Settings": st, "Games": [dict({"Name": n, "Source": fwd(src[n])}, **({"Virtual": True} if n.startswith("DuckStation") else {})) for n in names]}
(d / "Games.json").write_text(json.dumps(cfg, indent=4))
sm = load(d, "t1480"); quiet(sm)
assert str(sm.SCRIPT_DIR).startswith(str(Path(work)))
sm.launched_by_steam = lambda: False
sm.LAYOUT_CACHE_SECONDS = 0                       # tests change the layout many times within a second
sys.path.insert(0, str(d)); import healthcheck
conf = lambda: sm.expand_games(sm.load_config(), "Windows")
game = lambda n: [g for g in cfg["Games"] if g["Name"] == n][0]
def run(fn, **kw):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        r = fn(argparse.Namespace(**kw), conf(), "Windows")
    return r, buf.getvalue()
def tree(root):
    return sorted(p.relative_to(root).as_posix() for p in root.rglob("Current") if p.is_dir())
def backup_all(root, is_fallback=False):
    for n in names:
        sm.backup_one_game(game(n), st, "Windows", Path(root), "PC", False, is_fallback, quiet=True)
backup_all(nas); backup_all(local, True)
for n in names:
    s, det = sm.analyze_for_pull(game(n), st, "Windows", "PC", Path(nas))
    if det: sm.set_base("PC", n, det["remote_digest"])
flat = tree(nas)
# ---- 1 nothing changes while a root is not grouped
report("1 not grouped: folders are directly in the root, as always", flat == sorted(n + "/Current" for n in names)
       and sm.game_dir(nas, "Switch - Metroid") == nas / "Switch - Metroid" and sm.backup_groups(nas) == []
       and [e.name for e in sm.game_folders(nas)] == sorted([e.name for e in nas.iterdir()], key=str.lower))
want_groups = [["DuckStation - ", "Emu/DuckStation"], ["Switch - ", "Emu/Switch"], ["zEmu_", "Emu/Whole emulators"]]
report("1b grouping offered: Switch, each per-card emulator, whole emulators; plain games stay", sm.default_groups(cfg) == want_groups, sm.default_groups(cfg))
# ---- 2 preview changes nothing
(nas / "Switch - Busy" / sm.PUSH_MARKER).write_text("{}")
before = tree(nas)
code, text = run(sm.cmd_layout, apply=False, undo=False, no_other_device=False)
report("2 layout without --apply only lists", code == 0 and tree(nas) == before and not (nas / sm.LAYOUT_FILE).exists() and "Nothing was changed" in text
       and "->  Emu/Switch/" in text and "not moved: Switch - Busy (an upload is in progress)" in text, text)
# ---- 3 --apply refuses while the other device is not on 14.8.0
code, text = run(sm.cmd_layout, apply=True, undo=False, no_other_device=False)
report("3 --apply refuses: the Deck has not reported a version", code == 1 and tree(nas) == before and not (nas / sm.LAYOUT_FILE).exists() and "Deck (has not reported a version yet)" in text, text)
(nas / sm.NAS_SETTINGS / "Deck").mkdir(parents=True); (nas / sm.NAS_SETTINGS / "Deck" / "version.json").write_text(json.dumps({"version": "14.7.0"}))
code, text = run(sm.cmd_layout, apply=True, undo=False, no_other_device=False)
report("3b --apply refuses: the Deck runs an older version", code == 1 and tree(nas) == before and "Deck (14.7.0)" in text, text)
(nas / sm.NAS_SETTINGS / "Deck" / "version.json").write_text(json.dumps({"version": "14.8.0"}))
# ---- 4 --apply
contents = {n: read(str(nas / n / "Current")) for n in names}
code, text = run(sm.cmd_layout, apply=True, undo=False, no_other_device=False)
after = tree(nas)
report("4 --apply moves the grouped games, leaves plain ones and the busy one", code == 0 and after == sorted([
       "Plain Game/Current", "Other Plain/Current", "Switch - Busy/Current", "Emu/Switch/Switch - Metroid/Current", "Emu/Switch/Switch - Zelda/Current",
       "Emu/DuckStation/DuckStation - Card_1/Current", "Emu/Whole emulators/zEmu_PS2 - PCSX2/Current"]), f"{after} {text}")
report("4b the local folder was grouped too, and every save is where game_dir says", "Emu/Switch/Switch - Zelda/Current" in tree(local)
       and all(read(str(sm.game_dir(nas, n) / "Current")) == contents[n] for n in names)
       and sm.game_dir(nas, "Switch - Busy") == nas / "Switch - Busy" and sm.game_dir(nas, "Switch - New One") == nas / "Emu" / "Switch" / "Switch - New One")
report("4c a walk through the root sees the games, not the group folders", sorted(e.name for e in sm.game_folders(nas) if e.is_dir() and not e.name.startswith("_")) == sorted(names)
       and "Emu" not in [e.name for e in sm.game_folders(nas)])
# ---- 5 everything still works on the grouped root
write(str(src["Switch - Metroid"]), "save.dat", "Metroid-2", 3000)
r = sm.backup_one_game(game("Switch - Metroid"), st, "Windows", Path(nas), "PC", False, quiet=True)
report("5 a backup goes into the moved folder, no new folder in the root", read(str(nas / "Emu" / "Switch" / "Switch - Metroid" / "Current")) == "Metroid-2"
       and not (nas / "Switch - Metroid").exists() and len(list((nas / "Emu" / "Switch" / "Switch - Metroid" / "Versions").iterdir())) >= 1, r)
cur = nas / "Emu" / "Switch" / "Switch - Zelda" / "Current"; write(str(cur), "save.dat", "Zelda-from-deck", 5000)
meta = sm.read_meta(cur.parent); meta["digest"] = sm.folder_digest(sm.list_files(cur, [], [])); meta["last_device"] = "Deck"; meta["last_backup"] = "2099-01-01T00:00:00.000"; sm.write_json_atomic(cur.parent / "meta.json", meta)
write(str(src["Plain Game"]), "save.dat", "Plain-2", 3000)
states = {n: sm.analyze_for_pull(game(n), st, "Windows", "PC", Path(nas))[0] for n in names}
report("5b the check sees each game's state through the grouping", states["Switch - Zelda"] == "pull" and states["Plain Game"] == "local_ahead"
       and states["DuckStation - Card_1"] == "uptodate" and states["zEmu_PS2 - PCSX2"] == "uptodate", states)
os.remove(nas / "Switch - Busy" / sm.PUSH_MARKER)
code, text = run(sm.cmd_syncall, only="", skip="", yes=True)
report("5c Sync all fetches and uploads in the grouped root", read(str(src["Switch - Zelda"])) == "Zelda-from-deck" and read(str(nas / "Plain Game" / "Current")) == "Plain-2"
       and tree(nas) == sorted(after), f"{tree(nas)}")
write(str(src["DuckStation - Card_1"]), "save.dat", "Card-local-only", 6000)
sm.backup_one_game(game("DuckStation - Card_1"), st, "Windows", Path(local), "PC", False, True, quiet=True)
code, text = run(sm.cmd_status)
report("5d Status pairs a grouped local backup with its grouped NAS folder", "DuckStation - Card_1" in text.split("waiting to upload")[1].split("No game")[0]
       and "Switch - Metroid" not in text.split("waiting to upload")[1].split("No game")[0], text)
pending, _ = (healthcheck.pending_uploads(sm, conf(), "Windows"), None)
report("5e the dashboard's list (every local backup that differs) finds them through the grouping", "DuckStation - Card_1" in pending and "Other Plain" not in pending, pending)
with contextlib.redirect_stdout(io.StringIO()):
    sm.cmd_sync(argparse.Namespace(), conf(), "Windows")
said = "".join(" | ".join(l[22:] for l in p.read_text(encoding="utf-8", errors="replace").splitlines() if any(x in l for x in ("] ", "copied to", "finished", "OLDER", "newer save", "CONFLICT", "FAILED", "Error")))[-850:] for p in sorted((d / "Logs").rglob("Sync-*.log"), key=lambda p: p.stat().st_mtime)[-1:])
report("5f sending local backups to the NAS lands in the grouped folder", read(str(nas / "Emu" / "DuckStation" / "DuckStation - Card_1" / "Current")) == "Card-local-only"
       and not (nas / "DuckStation - Card_1").exists(), said)
code, text = run(sm.cmd_versions, game="Switch - Metroid")
report("5g versions are listed from the grouped folder", code == 0 and "version(s)" in text and "0 version(s)" not in text, text)
os.remove(nas / "Emu" / "Whole emulators" / "zEmu_PS2 - PCSX2" / "Current" / "save.dat")
found = sm.find_repairs(conf(), "Windows")
report("5h repair looks in the grouped folder", [i["game"] + ":" + i["kind"] for i in found] == ["zEmu_PS2 - PCSX2:refill"], found)
run(sm.cmd_repair, fix=True)
code, text = run(sm.cmd_space, local=False, top=20)
report("5i repair mends there; space counts the games, not 'Emu'", read(str(nas / "Emu" / "Whole emulators" / "zEmu_PS2 - PCSX2" / "Current")) == "zEmu_PS2 - PCSX2-1"
       and "7 game folder(s)" in text and "Switch - Zelda" in text and "  Emu\n" not in text, text)
code, text = (lambda: (None, None))()
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    healthcheck.dashboard(sm, conf(), "Windows")
report("5j dashboard reads the grouped records", "7 games have a backup record" in buf.getvalue(), buf.getvalue()[-200:])
cfg["Games"].append({"Name": "Switch - Brand New", "Source": fwd(src["Other Plain"])}); (d / "Games.json").write_text(json.dumps(cfg, indent=4))
sm.backup_one_game(game("Switch - Brand New"), st, "Windows", Path(nas), "PC", False, quiet=True)
report("5k a brand new Switch game is created inside the group folder", (nas / "Emu" / "Switch" / "Switch - Brand New" / "Current").is_dir() and not (nas / "Switch - Brand New").exists())
# ---- 6 the game left in the root is still used, and a second --apply moves it
write(str(src["Switch - Busy"]), "save.dat", "Busy-2", 3000)
sm.backup_one_game(game("Switch - Busy"), st, "Windows", Path(nas), "PC", False, quiet=True)
report("6 a game not moved yet keeps being used where it is", read(str(nas / "Switch - Busy" / "Current")) == "Busy-2" and not (nas / "Emu" / "Switch" / "Switch - Busy").exists())
code, text = run(sm.cmd_layout, apply=True, undo=False, no_other_device=False)
report("6b running --apply again moves what was left", (nas / "Emu" / "Switch" / "Switch - Busy" / "Current").is_dir() and not (nas / "Switch - Busy").exists()
       and read(str(sm.game_dir(nas, "Switch - Busy") / "Current")) == "Busy-2", text)
# ---- 7 undo
all_saves = {n: read(str(sm.game_dir(nas, n) / "Current")) for n in names + ["Switch - Brand New"]}
code, text = run(sm.cmd_layout, apply=False, undo=True, no_other_device=False)
report("7 --undo puts every folder back and the grouping is off", code == 0 and not (nas / sm.LAYOUT_FILE).exists() and not (nas / "Emu").exists()
       and all(read(str(nas / n / "Current")) == v for n, v in all_saves.items()) and not (local / "Emu").exists(), f"{tree(nas)} {text}")
states = {n: sm.analyze_for_pull(game(n), st, "Windows", "PC", Path(nas))[0] for n in names}
report("7b and everything is found again in the root", set(states.values()) <= {"uptodate", "local_ahead"} and states["Switch - Zelda"] == "uptodate", states)
# ---- 8 a root grouped by the other device (only the NAS, not this device's local folder) works too
sm.write_json_atomic(nas / sm.LAYOUT_FILE, {"version": 1, "groups": want_groups})
os.makedirs(nas / "Emu" / "Switch"); os.rename(nas / "Switch - Zelda", nas / "Emu" / "Switch" / "Switch - Zelda")
m = sm.read_meta(nas / "Emu" / "Switch" / "Switch - Zelda"); m["last_backup"] = "2020-01-01T00:00:00.000"; sm.write_json_atomic(nas / "Emu" / "Switch" / "Switch - Zelda" / "meta.json", m)
write(str(src["Switch - Zelda"]), "save.dat", "Zelda-3", 7000)
sm.backup_one_game(game("Switch - Zelda"), st, "Windows", Path(local), "PC", False, True, quiet=True)
with contextlib.redirect_stdout(io.StringIO()):
    sm.cmd_sync(argparse.Namespace(), conf(), "Windows")
report("8 local folder not grouped, NAS grouped: the backup still reaches the right NAS folder", read(str(nas / "Emu" / "Switch" / "Switch - Zelda" / "Current")) == "Zelda-3"
       and not (nas / "Switch - Zelda").exists() and (local / "Switch - Zelda" / "Current").is_dir())
(nas / sm.LAYOUT_FILE).write_text("{ broken")
report("8b a damaged layout file means 'not grouped', not a crash", sm.backup_groups(nas) == [] and sm.game_dir(nas, "Plain Game") == nas / "Plain Game")
print("\n".join(res))
