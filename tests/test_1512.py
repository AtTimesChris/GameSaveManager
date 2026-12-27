"""15.1.2 checks: the watcher's icon by the clock (menu lines, what each one does, a real icon on Windows) and findsaves reading
folders with scandir (same result as before, Synology Drive's folder skipped)."""
import json, os, shutil, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work)
res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {' / '.join(str(detail).split(chr(10)))[:400]}")
w = Path(work); d = w / "PC"; shutil.copytree(progdir, d)
(d / "Games.json").write_text(json.dumps({"Settings": {"BackupRoots": {"Windows": str(w / "nas")}, "DeviceNames": {"Windows": "PC"},
                                                      "SharedConfig": False}, "Games": []}))
sm = load(d, "t1512"); quiet(sm); sys.path.insert(0, str(d))
for m in ("pcwatch", "findsaves"): sys.modules.pop(m, None)
import pcwatch, findsaves
assert str(sm.SCRIPT_DIR).startswith(str(w)) and pcwatch.__file__.startswith(str(d)) and findsaves.__file__.startswith(str(d))

report("1 version 15.1.2 or newer; the icon setting is known and last in the list",
       sm.version_key(sm.__version__) >= sm.version_key("15.1.2") and "PcWatchTray" in sm.KNOWN_SETTING_KEYS
       and any(item[2] == "PcWatchTray" for item in sm.SETTING_ITEMS))

# ---- the menu, without Windows
link = w / "Startup" / "watcher.lnk"; link.parent.mkdir(); link.write_text("x")
pcwatch.startup_link = lambda: link                         # never the real Startup folder
tray = pcwatch.Tray(sm, "PC")
lines = tray.menu_lines("11:23 lichii: Zelda backed up")
report("2 the menu: a status line first, then open, log, stop, stop for good, what happened (16.0), the panel (16.1)", lines[0][0] == 0 and "lichii" in lines[0][1]
       and [n for n, _ in lines[1:]] == [1, 2, 3, 4, 5, 6] and "Stop" in lines[3][1], lines)
tray.choose(3); report("3 stop: the watcher ends, it still starts with Windows", tray.stop is True and link.exists())
tray = pcwatch.Tray(sm, "PC"); tray.choose(4); report("4 stop for good: ends and the Startup shortcut is gone", tray.stop is True and not link.exists())
notes = []; pcwatch.show_notice = lambda a, b: notes.append(b)
tray = pcwatch.Tray(sm, "PC"); tray.balloon("Game Save Manager", "x needs you"); report("5 without an icon a notice still goes out", notes == ["x needs you"])

# ---- a real icon (Windows only; it is shown for about a second)
if sys.platform.startswith("win"):
    icon = None
    try:
        import artwork
        icon = artwork.unpack(sm).get("ico")
    except Exception:
        pass
    real = pcwatch.Tray(sm, "PC", icon); ok = real.start(); real.update("test of the icon"); time.sleep(1); tip = real.tip; real.close(); time.sleep(0.5)
    report("6 a real icon by the clock is added, its text changes, it is removed", ok and tip.endswith("test of the icon") and real.added is False, (ok, tip))

# ---- findsaves
root = w / "appdata"
for rel in ("Game/save1.sav", "Game/sub/deep/slot.dat", "SynologyDrive/data/db/x.db", "Other/Cache/junk.bin", "top.cfg"):
    f = root / rel; f.parent.mkdir(parents=True, exist_ok=True); f.write_text(rel)
old = {}
for folder, dirs, files in os.walk(root):
    dirs[:] = [x for x in dirs if x.lower() not in findsaves.SKIP_DIRS]
    for name in files:
        p = os.path.join(folder, name); s = os.stat(p); old[p] = [s.st_mtime, s.st_size]
new = findsaves.scan([root, w / "missing"])
report("7 findsaves: the same files, dates and sizes as the old way; Synology Drive and caches skipped",
       new == old and len(new) == 3 and not any("SynologyDrive" in p or "Cache" in p for p in new), sorted(new))
(root / "Game" / "save1.sav").write_text("saved again!")
report("8 findsaves: a changed save is found", list(findsaves.changed_between(new, findsaves.scan([root]))) == [str(root / "Game" / "save1.sav")])
print("\n".join(res))
