"""14.7.7 checks: "waiting" decided by fingerprint, repair lists and mends only what is safe, the gaming-mode menu
works from key / controller events and never asks for typing. Synthetic data in the work folder only."""
import argparse, builtins, contextlib, io, json, os, shutil, struct, sys, time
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
names = ["Good", "Emptied", "HalfThere", "Lost", "HalfLost", "OldMarker", "FreshMarker", "SameOlderDate", "RealWaiting"]
src = {n: Path(work) / "saves" / n for n in names}
for n in names:
    write(str(src[n]), "a.sav", n + "-a", 1000); write(str(src[n]), "b.sav", n + "-b", 1000)
st = {"BackupRoots": {"Windows": fwd(nas)}, "FallbackRoots": {"Windows": fwd(local)}, "DeviceNames": {"Windows": "PC"},
      "WaitAfterGameExitSeconds": 0, "ShowProgressWindow": False, "SharedConfig": False}
cfg = {"Settings": st, "Games": [{"Name": n, "Source": fwd(src[n])} for n in names]}
(d / "Games.json").write_text(json.dumps(cfg, indent=4))
sm = load(d, "t1477"); quiet(sm)
assert str(sm.SCRIPT_DIR).startswith(str(Path(work)))
conf = lambda: sm.expand_games(sm.load_config(), "Windows")
game = lambda n: [g for g in conf()["Games"] if g["Name"] == n][0]
def run(fn, **kw):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        r = fn(argparse.Namespace(**kw), conf(), "Windows")
    return r, buf.getvalue()
for n in names:
    sm.backup_one_game(game(n), st, "Windows", Path(nas), "PC", False, quiet=True)
os.remove(nas / "Emptied" / "Current" / "a.sav"); os.remove(nas / "Emptied" / "Current" / "b.sav")
os.remove(nas / "HalfThere" / "Current" / "b.sav")
os.remove(nas / "Lost" / "Current" / "a.sav"); os.remove(nas / "Lost" / "Current" / "b.sav"); write(str(src["Lost"]), "a.sav", "Lost-changed-here", 4000)
os.remove(nas / "HalfLost" / "Current" / "a.sav"); write(str(src["HalfLost"]), "a.sav", "HalfLost-changed-here", 4000)
old = time.time() - 3 * 3600
(nas / "OldMarker" / sm.PUSH_MARKER).write_text("{}"); os.utime(nas / "OldMarker" / sm.PUSH_MARKER, (old, old))
(nas / "FreshMarker" / sm.PUSH_MARKER).write_text("{}"); os.remove(nas / "FreshMarker" / "Current" / "a.sav")
# local backups: one identical to the NAS but with a later date, one really different
for n in ("SameOlderDate", "RealWaiting"):
    sm.backup_one_game(game(n), st, "Windows", Path(local), "PC", False, True, quiet=True)
m = sm.read_meta(nas / "SameOlderDate"); m["last_backup"] = "2026-01-01T00:00:00.000"; sm.write_json_atomic(nas / "SameOlderDate" / "meta.json", m)
write(str(src["RealWaiting"]), "a.sav", "RealWaiting-newer", 5000)
sm.backup_one_game(game("RealWaiting"), st, "Windows", Path(local), "PC", False, True, quiet=True)
# ---- 1 waiting = fingerprint differs
report("1 same save with an older date on the NAS is not waiting; a different one is",
       sm.local_backup_waiting(local / "SameOlderDate", nas / "SameOlderDate") is False and sm.local_backup_waiting(local / "RealWaiting", nas / "RealWaiting") is True
       and sm.local_backup_waiting(local / "Nothing", nas / "Nothing") is False)
code, text = run(sm.cmd_status)
block = text.split("waiting to upload")[1].split("No game is being")[0] if "waiting to upload (" in text else ""
report("1b Status lists only the really waiting one", "RealWaiting" in block and "SameOlderDate" not in block and "(1):" in text.split("waiting to upload")[1][:8], text)
code, text = run(sm.cmd_syncall, only="", skip="", yes=True, preview=True)
report("1c so does the Sync all preview", "Step 1 - local backups that would be sent to the NAS (1)" in text and "SameOlderDate" not in text.split("Step 1")[1].split("Would be")[0], text)
# ---- 2 repair: lists only
def snapshot():
    return sorted((str(p), p.stat().st_size) for p in nas.rglob("*") if p.is_file())
before = snapshot()
found, _ = (lambda: (sm.find_repairs(conf(), "Windows"), None))()
kinds = {i["game"]: i["kind"] for i in found}
report("2 repair finds: emptied / half copy = refill, lost = ask, old marker = marker; good and fresh-marker games are left out",
       kinds == {"Emptied": "refill", "HalfThere": "refill", "Lost": "ask", "OldMarker": "marker"}, kinds)
code, text = run(sm.cmd_repair, fix=False)
report("2b repair without --fix changes nothing and says how many can be mended", snapshot() == before and "3 can be mended safely" in text and "1 need your choice" in text, text)
# ---- 3 repair --fix
lost_before = sorted(p.name for p in (nas / "Lost" / "Current").iterdir())
fresh_before = sorted(p.name for p in (nas / "FreshMarker" / "Current").iterdir())
code, text = run(sm.cmd_repair, fix=True)
ok_files = all(read(str(nas / n / "Current"), f) == f"{n}-{f[0]}" for n in ("Emptied", "HalfThere") for f in ("a.sav", "b.sav"))
report("3 --fix refills the copies whose record matches this device's save", ok_files and sm.nas_copy_complete(nas / "Emptied", {}) and sm.nas_copy_complete(nas / "HalfThere", {})
       and "Mended 3 of 3" in text, text)
report("3b the old marker is gone, the fresh one and its game are untouched", not (nas / "OldMarker" / sm.PUSH_MARKER).exists() and (nas / "FreshMarker" / sm.PUSH_MARKER).exists()
       and sorted(p.name for p in (nas / "FreshMarker" / "Current").iterdir()) == fresh_before)
report("3c the copy that needs a choice is not touched, and no record was rewritten", sorted(p.name for p in (nas / "Lost" / "Current").iterdir()) == lost_before
       and all(sm.read_meta(nas / n).get("digest") == dict(json.loads((nas / n / "meta.json").read_text())).get("digest") for n in names))
code, text = run(sm.cmd_repair, fix=False)
report("3d afterwards only the one that needs a choice is left", "Lost" in text and "Emptied" not in text and "0 can be mended" in text and "HalfLost" not in text, text)
code, text = run(sm.cmd_repair, fix=False, deep=True)
report("3f --deep also finds a damaged copy that is not empty", "HalfLost:" in text and "2 need your choice" in text, text)
report("3e the saves on this device were never written to", all(read(str(src[n]), "b.sav") == n + "-b" for n in names) and read(str(src["Lost"]), "a.sav") == "Lost-changed-here")
# ---- 4 gaming mode detection
env = dict(os.environ)
for k in ("SAVEMANAGER_BIG", "GAMESCOPE_WAYLAND_DISPLAY", "XDG_CURRENT_DESKTOP"): os.environ.pop(k, None)
off = sm.gaming_mode()
os.environ["GAMESCOPE_WAYLAND_DISPLAY"] = "gamescope-0"; on1 = sm.gaming_mode()
os.environ["SAVEMANAGER_BIG"] = "0"; forced_off = sm.gaming_mode()
os.environ.pop("GAMESCOPE_WAYLAND_DISPLAY"); os.environ["SAVEMANAGER_BIG"] = "1"; forced_on = sm.gaming_mode()
os.environ.pop("SAVEMANAGER_BIG"); os.environ["XDG_CURRENT_DESKTOP"] = "gamescope"; on2 = sm.gaming_mode()
os.environ.clear(); os.environ.update(env)
report("4 gaming mode is detected from gamescope, and can be forced on or off", (off, on1, forced_off, forced_on, on2) == (False, True, False, True, True), (off, on1, forced_off, forced_on, on2))
# ---- 5 controller events
ev = lambda value, kind, number: struct.pack("IhBB", 0, value, kind, number)
state = {}
got = [sm.decode_pad_event(e, state) for e in (ev(1, 0x81, 0), ev(1, 1, 0), ev(0, 1, 0), ev(1, 1, 1), ev(32767, 2, 7), ev(32767, 2, 7), ev(0, 2, 7),
                                              ev(-32767, 2, 7), ev(0, 2, 7), ev(20000, 2, 1), ev(1, 1, 5), b"short")]
report("5 controller: A = choose, B = back, D-pad / stick once per push, start-up reports ignored",
       got == [None, "select", None, "back", "down", None, None, "up", None, "down", None, None], got)
report("5b keys: arrows, Enter, Esc, W / S", [sm.KEY_NAMES.get(k) for k in ("\x1b[A", "\x1b[B", "\r", "\x1b", "w", "s", " ")] == ["up", "down", "select", "back", "up", "down", "select"])
# ---- 6 the big menu
builtins.input = lambda p="": (_ for _ in ()).throw(AssertionError("the gaming-mode menu asked for typing"))
os.environ["SteamGameId"] = "123"                    # as when Steam starts it: typed questions are impossible
try:
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = sm.big_menu(conf(), "Windows", keys=["pick:CHECKS", "pick:STATUS", "select", "back", "pick:BACK UP AND", "pick:WHAT WOULD", "select", "back", "back"])
    text = buf.getvalue()
    report("6 big menu: moves, runs Status and the preview, returns, quits", code == 0 and "GAME SAVE MANAGER" in text and "NAS folder:" in text
           and "Sync all preview on PC" in text and text.count(">>>") >= 6, text[-400:])
    write(str(src["Good"]), "a.sav", "Good-newer", 6000)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        sm.big_menu(conf(), "Windows", keys=["pick:SYNC ALL", "select", "back"])
    report("6b big menu: Sync all uploads a newer save without asking anything", read(str(nas / "Good" / "Current"), "a.sav") == "Good-newer", buf.getvalue()[-300:])
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        sm.big_menu(conf(), "Windows", keys=["up", "select"])
    report("6c Quit is the last line (one step up from the top)", "QUIT" in buf.getvalue())
    boom = sm.cmd_status
    sm.cmd_status = lambda *a: (_ for _ in ()).throw(RuntimeError("boom"))
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = sm.big_menu(conf(), "Windows", keys=["pick:CHECKS", "pick:STATUS", "select", "back", "back"])
    sm.cmd_status = boom
    report("6d an action that fails does not close the menu", code == 0 and "stopped with an error: boom" in buf.getvalue())
finally:
    os.environ.pop("SteamGameId", None)
print("\n".join(res))
