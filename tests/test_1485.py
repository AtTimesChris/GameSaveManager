"""14.8.5 checks: Upgrade's package list shows each version once (the copy on this device first), one line by default,
every version under A; the NAS updates folder keeps the newest three and moves older ones to 'older'."""
import argparse, builtins, contextlib, io, json, os, shutil, sys, time, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work)
res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {str(detail)[:420]}")
nas = Path(work) / "nas"; nas.mkdir()
d = Path(work) / "PC"; shutil.copytree(progdir, d)
(d / "Games.json").write_text(json.dumps({"Settings": {"BackupRoots": {"Windows": str(nas).replace(chr(92), "/")}, "SharedConfig": False}, "Games": []}))
sm = load(d, "t1485"); quiet(sm)
assert str(sm.SCRIPT_DIR).startswith(str(Path(work)))
sm.launched_by_steam = lambda: False
home = Path(work) / "home"; (home / "Downloads").mkdir(parents=True)
sm.Path.home = classmethod(lambda cls: home)        # never look in the real Downloads
packages = d / "Backups" / "Packages"; packages.mkdir(parents=True, exist_ok=True)
updates = nas / sm.NAS_UPDATES; updates.mkdir()
def make(folder, version, name=None):
    path = folder / (name or f"GameSaveManager-v{version}.zip")
    with zipfile.ZipFile(path, "w") as z:
        z.writestr(f"GameSaveManager-v{version}/savemanager.py", f'__version__ = "{version}"\n' if version else "# no version\n")
    return path
for v in ("14.7.0", "14.8.0", sm.__version__):
    make(packages, v); make(updates, v)
newer = make(updates, "99.1.0")
older_only = make(packages, "14.0.1")
with zipfile.ZipFile(packages / "parts.zip", "w") as z: z.writestr("x/healthcheck.py", "# part\n")
found = sm.package_versions({"Settings": {"BackupRoots": {"Windows": str(nas)}}}, "Windows")
versions = [v for v, p in found]
report("1 each version once, newest first, the part package last", versions == ["99.1.0", sm.__version__, "14.8.0", "14.7.0", "14.0.1", None], versions)
paths = dict(found[:-1])
report("1b a version on this device and on the NAS: this device's copy is used", paths[sm.__version__].parent == packages and paths["99.1.0"].parent == updates)
def upgrade(answers):
    it = iter(answers); builtins.input = lambda p="": next(it, "")
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = sm.cmd_upgrade(argparse.Namespace(source=None, rollback=False), sm.load_config(), "Windows")
    return code, buf.getvalue()
code, text = upgrade([""])
report("2 default: one line for the newer version and the A line, nothing else", "1  Install 99.1.0 (newer)" in text and "A  Every version, one each (6)" in text
       and "14.7.0" not in text and code == 1, text)
code, text = upgrade(["a", ""])
import re
rows = [l for l in text.splitlines() if re.match(r"^\s+\d+\s+\S+\s+(newer|installed now|older|only some files)", l)]
report("2b A: every version once, marked newer / installed now / older", len(rows) == 6 and "newer" in rows[0] and "installed now" in rows[1] and "older" in rows[2]
       and "only some files" in rows[-1], rows)
keep = (d / "savemanager.py").read_bytes()
code, text = upgrade(["1", "n"])
report("2c 1 picks the newer package (then the usual question)", f"New version:       99.1.0" in text and (d / "savemanager.py").read_bytes() == keep, text[-300:])
newer.unlink()
code, text = upgrade([""])
report("2d nothing newer: says so, A still offered", "You have the newest version that was found" in text and "1  Install" not in text and "A  Every version" in text, text)
# ---- 3 the NAS updates folder keeps the newest three
for v in ("14.6.10", "14.7.5", "14.7.6"):
    make(updates, v)
sm.tidy_nas_updates(updates)
main = sorted(p.name for p in updates.glob("*.zip")); older = sorted(p.name for p in (updates / "older").glob("*.zip"))
report("3 newest three stay, the rest move to older (nothing deleted)", main == sorted(f"GameSaveManager-v{v}.zip" for v in (sm.__version__, "14.8.0", "14.7.6"))
       and len(older) == 3 and "GameSaveManager-v14.6.10.zip" in older, f"{main} {older}")
found = sm.package_versions({"Settings": {"BackupRoots": {"Windows": str(nas)}}}, "Windows")
report("3b packages moved to older are still listed under A", "14.6.10" in [v for v, p in found] and "14.7.5" in [v for v, p in found])
report("3c the start-up 'newer on the NAS' check still only looks at the main folder and finds nothing newer", sm.newer_on_nas({"Settings": {"BackupRoots": {"Windows": str(nas)}}}, "Windows") is None)
print("\n".join(res))
