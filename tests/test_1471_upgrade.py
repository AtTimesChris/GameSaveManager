"""14.7.1 Upgrade checks: damaged zip refused, broken program file refused, older package says so, good one installs."""
import io, json, os, shutil, sys, contextlib, builtins, argparse, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work)
res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {detail}")
nas = Path(work) / "nas"; nas.mkdir()
d = Path(work) / "PC"; shutil.copytree(progdir, d)
(d / "Games.json").write_text(json.dumps({"Settings": {"BackupRoots": {"Windows": str(nas)}}, "Games": []}))
sm = load(d, "t1471u"); quiet(sm)
assert str(sm.SCRIPT_DIR).startswith(str(Path(work)))
sm.launched_by_steam = lambda: False
def upgrade(source, answer="y"):
    builtins.input = lambda p="": answer
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = sm.cmd_upgrade(argparse.Namespace(source=str(source), rollback=False), sm.load_config(), "Windows")
    return code, buf.getvalue()
before = (d / "savemanager.py").read_bytes()
def package(name, version, body=None):
    folder = Path(work) / name; folder.mkdir()
    text = before.decode("utf-8").replace(f'__version__ = "{sm.__version__}"', f'__version__ = "{version}"')
    (folder / "savemanager.py").write_text(body if body is not None else text, encoding="utf-8", newline="")
    z = Path(work) / (name + ".zip")
    with zipfile.ZipFile(z, "w") as a: a.write(folder / "savemanager.py", f"{name}/savemanager.py")
    return z
bad = Path(work) / "bad.zip"; bad.write_bytes(b"PK\x03\x04 this is not a zip")
code, text = upgrade(bad)
report("1 damaged zip refused, nothing changed", code == 1 and "damaged" in text and (d / "savemanager.py").read_bytes() == before, text[-200:])
code, text = upgrade(package("broken", "99.0.0", "def broken(:\n"))
report("2 program file that cannot start refused", code == 1 and "damaged" in text and (d / "savemanager.py").read_bytes() == before, text[-200:])
code, text = upgrade(package("older", "1.0.0"), answer="n")
report("3 older package says so before asking", "OLDER" in text and code == 1 and (d / "savemanager.py").read_bytes() == before, text[-200:])
code, text = upgrade(package("newer", "99.1.0"))
report("4 good newer package installs", code == 0 and b'"99.1.0"' in (d / "savemanager.py").read_bytes() and "OLDER" not in text, text[-300:])
print("\n".join(res))
