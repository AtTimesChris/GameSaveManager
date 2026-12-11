"""14.8.2 checks: a program file that is new in a version gets installed - by the installer reading the new version's
own file list, and, after an upgrade done by an older installer, by the program restoring it from its kept package."""
import argparse, builtins, contextlib, io, json, os, shutil, subprocess, sys, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work)
res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {str(detail)[:400]}")
nas = Path(work) / "nas"; nas.mkdir()
d = Path(work) / "PC"; shutil.copytree(progdir, d)
(d / "Games.json").write_text(json.dumps({"Settings": {"BackupRoots": {"Windows": str(nas).replace(chr(92), "/")}, "SharedConfig": False}, "Games": []}))
sm = load(d, "t1482"); quiet(sm)
assert str(sm.SCRIPT_DIR).startswith(str(Path(work)))
sm.launched_by_steam = lambda: False
source = (d / "savemanager.py").read_text(encoding="utf-8")
# ---- 1 the installer takes a file that only the NEW version lists
pkg = Path(work) / "pkg" / "GameSaveManager-v99.0.0"; pkg.mkdir(parents=True)
new_source = source.replace(f'__version__ = "{sm.__version__}"', '__version__ = "99.0.0"').replace('"CHANGES.txt", "romm.py"', '"CHANGES.txt", "romm.py", "brandnew.py", "../evil.py"', 1)   # 14.8.14: whatever follows
(pkg / "savemanager.py").write_text(new_source, encoding="utf-8", newline="")
(pkg / "brandnew.py").write_text("VALUE = 1\n"); (pkg / "notlisted.py").write_text("VALUE = 2\n")
report("1 the package's own list is read (only real, plain file names)", "brandnew.py" in sm.package_program_files(pkg) and "../evil.py" not in sm.package_program_files(pkg)
       and "notlisted.py" not in sm.package_program_files(pkg))
keep = (d / "savemanager.py").read_bytes()
builtins.input = lambda p="": "y"
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    code = sm.cmd_upgrade(argparse.Namespace(source=str(pkg.parent), rollback=False), sm.load_config(), "Windows")
report("1b Upgrade installs the new file and says so before asking", code == 0 and (d / "brandnew.py").read_text() == "VALUE = 1\n" and "New: brandnew.py" in buf.getvalue()
       and not (d / "notlisted.py").exists() and not (d.parent / "evil.py").exists(), buf.getvalue()[-400:])
(d / "savemanager.py").write_bytes(keep); (d / "brandnew.py").unlink()
# ---- 2 after an upgrade by an older installer: the file is missing, the kept package has it
(d / "romm.py").rename(d / "romm.py.away")
packages = d / "Backups" / "Packages"; packages.mkdir(parents=True, exist_ok=True)
def make_zip(name, version, romm_text):
    with zipfile.ZipFile(packages / name, "w") as z:
        z.writestr(f"x/savemanager.py", f'__version__ = "{version}"\n'); z.writestr("x/romm.py", romm_text)
make_zip("GameSaveManager-v1.0.0.zip", "1.0.0", "WRONG_VERSION = True\n")
report("2 a package of another version is not used", sm.restore_missing_program_files() == [] and not (d / "romm.py").exists())
make_zip("damaged.zip", sm.__version__, "def broken(:\n")
report("2b a file that does not compile is not restored", sm.restore_missing_program_files() == [] and not (d / "romm.py").exists())
(packages / "damaged.zip").unlink()
make_zip(f"GameSaveManager-v{sm.__version__}.zip", sm.__version__, (d / "romm.py.away").read_text(encoding="utf-8"))
report("2c this version's package gives the file back", sm.restore_missing_program_files() == ["romm.py"] and (d / "romm.py").read_bytes() == (d / "romm.py.away").read_bytes().replace(b"\r\n", b"\n") or (d / "romm.py").exists())
report("2d nothing to do when every file is there", sm.restore_missing_program_files() == [])
(d / "romm.py").unlink()
r = subprocess.run([sys.executable, "-B", str(d / "savemanager.py"), "--os", "Windows", "romm", "status"], capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL)
report("2e the whole program: starting any command brings the file back and the command works", (d / "romm.py").exists() and "Added the program file(s)" in r.stdout
       and "RomM is not set up on this device" in r.stdout, (r.stdout + r.stderr)[-300:])
print("\n".join(res))
